# Kubernetes v1.34：可快照的 API server 缓存

> 原文标题：Kubernetes v1.34: Snapshottable API server cache
> 原文链接：https://kubernetes.io/blog/2025/09/09/kubernetes-v1-34-snapshottable-api-server-cache/
> 发布日期：2025-09-09

---

## 核心要点

- 可快照的 API server 缓存在 Kubernetes v1.34 晋级 Beta，`SnapshottableCache` 特性门控**默认开启**，不需要任何配置动作就能受益。
- 它补上了最后一块缺口：带历史 `resourceVersion` 的 LIST（分页读取旧数据）过去必须绕过缓存直连 etcd，现在可以直接由内存快照服务。
- 快照是"懒拷贝"：每次更新只生成一份存指针的轻量快照，不复制对象，因此每个版本的内存开销都很小。
- 配合 v1.31 的一致性读缓存与 v1.33 的流式编码器，"从哪取数据"和"怎么发数据"两段的内存成本都变得可预测，etcd 负载显著下降。
- 三点合力之后，读操作的资源开销基本可预测，控制面对请求量尖峰的抵抗力也更强。

## 导读

etcd 承受的压力里，很大一部分来自 API server 的 list 请求；而 list 里最难缠的是"带历史版本号的分页读取"，因为它天然绕不过缓存。v1.34 的可快照缓存把这个口子堵上了：为 watch cache 的每个版本生成只存指针的懒拷贝快照，历史 LIST 也能在内存里答完。文章把这条演进线按 v1.31、v1.33、v1.34 三个阶段串起来，解释了每一块拼图各自解决了什么，最后给出"读请求几乎完全离开 etcd"的合成效果。读完你能判断：这次升级不需要你做任何动作，但你的容量规划假设可以跟着改。

---

多年来，Kubernetes 社区一直致力于提升 API server 的稳定性与性能可预测性。这项工作的一个主要焦点是驯服 **list** 请求——长期以来，它们是内存占用高、`etcd` 负载重的首要来源。每个版本我们都在一点点啃掉这个问题，今天我们很高兴宣布这个拼图的最后一块。

**可快照的 API server 缓存**（snapshottable API server cache）这项特性已在 Kubernetes v1.34 晋级 **Beta**，这是跨越多个版本、让几乎所有读请求都能直接由 API server 缓存服务的努力的收官。

## 为性能与稳定性演进缓存

走到今天这一步，经历了最近几个版本中的若干关键增强。

{{< figure src="/images/posts/kubernetes/668-kubernetes-v1-34-snapshottable-api-server-cache/02-cache-timeline.svg"
    caption="三个版本各补一块：v1.31 让一致性读走缓存，v1.33 让响应边读边发，v1.34 让历史版本也能从缓存读。" >}}

### 从缓存做一致性读（v1.31 Beta）

API server 使用缓存来提升性能已经很久了，但一个关键里程碑是保证能从缓存里读到**最新数据且保持一致**。这项 v1.31 的增强让 watch cache 首次可以服务强一致读请求，收益巨大：它让**过滤型集合**（例如"绑定到某个节点上的 Pod 列表"）可以安全地由缓存服务而不是 etcd，从而大幅降低常见工作负载对 etcd 的压力。

### 用流式传输驯服大响应（v1.33 Beta）

另一项关键改进是解决传输大响应时的内存尖峰。v1.33 引入的流式编码器让 API server 可以逐条发送列表项，而不是把整个数 GB 的响应缓冲在内存里。这让发送响应的内存成本变得可预测，且与响应大小无关。

### 缺失的那一块

尽管有这些巨大改进，仍留着一个关键缺口。任何针对历史 `LIST` 的请求——最常见于对大型结果集分页——仍然必须绕过缓存，直接查询 `etcd`。这意味着**取回**数据的成本依旧不可预测，并可能给 API server 带来显著的内存压力。

## Kubernetes 1.34：快照补齐了整张图

**可快照的 API server 缓存**解决了拼图的最后一块。这项特性增强了 watch cache，使它能够为自己的状态生成高效的时间点（point-in-time）快照。

它的工作方式是这样：每次更新时，缓存都会创建一份轻量快照。这些快照是"懒拷贝"（lazy copies），即它们并不复制对象，只是保存指针，因此内存效率极高。

当一个针对历史 `resourceVersion` 的 **list** 请求到达时，API server 现在会找到对应的快照，直接从内存返回响应。这就补上了最后一个主要缺口，让分页请求可以完全由缓存服务。

{{< figure src="/images/posts/kubernetes/668-kubernetes-v1-34-snapshottable-api-server-cache/01-snapshot-list.svg"
    caption="历史版本 LIST 的读取路径：按 resourceVersion 定位到懒拷贝快照，再由流式编码器逐条发出，全程不回源 etcd。" >}}

> 💡 **译注**：为什么"每个更新一份快照"还能把内存控制住？因为 watch cache 里的对象是不可变的——更新不是原地改字段，而是用新对象替换旧对象。于是快照不必复制数据，只要记下"这个版本里各个对象指针指向谁"；只要还有快照引用着某个旧对象，它就不会被回收。所以快照的成本大致相当于一份指针索引，而不是一份全量数据副本。

## API Server 性能的新纪元 🚀

随着最后一块拼图落位，这三项特性的协同把 API server 的可预测性与性能带进一个新阶段：

1. **从缓存取数据**：**一致性读**与**可快照缓存**配合，确保几乎所有读请求——无论要最新数据还是历史快照——都由 API server 的内存服务。
2. **通过流发送数据**：**流式列表响应**确保把这些数据发给客户端时，内存占用最小且恒定。

最终得到的系统里，读操作的资源开销几乎完全可预测，对请求负载尖峰的抵抗力也强得多。这意味着内存压力大幅降低、`etcd` 负载更轻，所有 Kubernetes 集群都能拥有更稳定、更可扩展、更可靠的控制面。

## 如何开始使用

随着晋级 Beta，`SnapshottableCache` 特性门控在 Kubernetes v1.34 中**默认启用**。你不需要做任何操作，就能开始享受这些性能与稳定性改进。

## 致谢

特别感谢以下各位在设计、实现与评审这些关键特性上的贡献：

- **Ahmad Zolfaghari**（[@ah8ad3](https://github.com/ah8ad3)）
- **Ben Luddy**（[@benluddy](https://github.com/benluddy)）—— *Red Hat*
- **Chen Chen**（[@z1cheng](https://github.com/z1cheng)）—— *Microsoft*
- **Davanum Srinivas**（[@dims](https://github.com/dims)）—— *Nvidia*
- **David Eads**（[@deads2k](https://github.com/deads2k)）—— *Red Hat*
- **Han Kang**（[@logicalhan](https://github.com/logicalhan)）—— *CoreWeave*
- **haosdent**（[@haosdent](https://github.com/haosdent)）—— *Shopee*
- **Joe Betz**（[@jpbetz](https://github.com/jpbetz)）—— *Google*
- **Jordan Liggitt**（[@liggitt](https://github.com/liggitt)）—— *Google*
- **Łukasz Szaszkiewicz**（[@p0lyn0mial](https://github.com/p0lyn0mial)）—— *Red Hat*
- **Maciej Borsz**（[@mborsz](https://github.com/mborsz)）—— *Google*
- **Madhav Jivrajani**（[@MadhavJivrajani](https://github.com/MadhavJivrajani)）—— *UIUC*
- **Marek Siarkowicz**（[@serathius](https://github.com/serathius)）—— *Google*
- **NKeert**（[@NKeert](https://github.com/NKeert)）
- **Tim Bannister**（[@lmktfy](https://github.com/lmktfy)）
- **Wei Fu**（[@fuweid](https://github.com/fuweid)）—— *Microsoft*
- **Wojtek Tyczyński**（[@wojtek-t](https://github.com/wojtek-t)）—— *Google*

……以及 SIG API Machinery 里的许多其他人。这个里程碑是社区致力于构建更可扩展、更健壮的 Kubernetes 的证明。

## 总结

- **变化是什么**：watch cache 多了"按版本做懒拷贝快照"的能力，历史 `resourceVersion` 的 LIST 从此由内存直接服务。
- **代价是什么**：默认开启，不需要操作；但要意识到旧版本对象会因为快照引用而更久驻留内存，这是用可控的缓存占用换掉不可控的 etcd 查询。
- **为什么能便宜**：对象不可变 + 只存指针，使快照成本近似为一份索引，而不是一份数据副本。
- **三件事要一起看**：一致性读（v1.31）解决"敢不敢从缓存读"，流式编码（v1.33）解决"发出去贵不贵"，快照（v1.34）解决"历史版本读不读得到"。
- **容易混淆的点**：这项特性优化的是**读**路径的内存与时延，不改变写入与 etcd 持久化语义；etcd 依然是最新数据的唯一真相来源。

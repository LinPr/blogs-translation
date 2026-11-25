# 1000 节点及更远：Kubernetes 1.2 的性能与可扩展性进展

> 原文标题：1000 nodes and beyond: updates to Kubernetes performance and scalability in 1.2
> 原文链接：https://kubernetes.io/blog/2016/03/1000-nodes-and-beyond-updates-to-kubernetes-performance-and-scalability-in-12/
> 发布日期：2016-03-28
> 原文作者：Wojciech Tyczynski（Google）

---

## 核心要点

- Kubernetes 1.2 把单集群规模推到 1000 节点，同时大多数 API 操作的 P99 尾延迟下降 80%——六个月里规模涨 10 倍，体验没退。
- 判定「能撑多少节点」的硬标准只有两条 SLO：99% 的 API 调用 1 秒内返回，99% 的 Pod（镜像已预拉取）5 秒内启动。
- 1000 节点集群上，Pod 启动 P99 < 3 秒，多数 API 操作是几十毫秒，只有 LIST 在大集群里要几百毫秒。
- 关键优化是 apiserver 读缓存（读不再穿透 etcd）、Kubelet 的 PLEG（单点轮询取代每 Pod 各自轮询，稳态 CPU 降 4 倍，单节点 Pod 密度从 30 提到 100）。
- 1.2 里调度 30000 个 Pod 的总耗时被社区改进了近 1400%，JSON 编解码换生成式序列化器后提速 200%。

## 导读

这篇文章回答的是一个很具体的问题：Kubernetes 到底能撑多大，以及凭什么说能撑这么大。作者没有只报数字，而是先定义了度量方法——两条 SLO、两套 e2e 测试（`load.go` 与 `density.go`），再给结果，最后逐条解释每个优化为什么有效。这使它在多年后仍然可读：数字会过时，但「怎么定义可扩展性」和「瓶颈为什么在 apiserver」这两件事不会。读完你能理解为什么大集群的性能问题几乎总是序列化和轮询问题，也能看懂 1.3 为什么会去做 protobuf。

---

***编者按：**这是[深入解读 Kubernetes 1.2 新特性系列](/blog/2016/03/five-days-of-kubernetes-12)的第一篇。*

我们很高兴地宣布，随着 [1.2 版本的发布](https://kubernetes.io/blog/2016/03/kubernetes-1-2-even-more-performance-upgrades-plus-easier-application-deployment-and-management)，Kubernetes 现在支持 1000 节点的集群，并且大多数 API 操作的 99 分位尾延迟降低了 80%。这意味着仅用六个月，我们把整体规模提升了 10 倍，同时保持了良好的用户体验——99 分位的 Pod 启动时间小于 3 秒，大多数 API 操作的 99 分位延迟是几十毫秒（例外是 LIST 操作，在超大集群里需要几百毫秒）。

说得再好也不如演示有说服力，看这个：

在上面的视频里，你可以看到集群在 1000 多个节点上扩展到每秒 1000 万次查询（QPS），中间还做了一次滚动更新，全程零停机、尾延迟不受影响。这个量级已经足以进入全球流量前 100 的网站之列。

这篇博文会讲我们为达成这个结果做了哪些工作，以及未来继续往上扩的计划。

### 度量方法

我们用下面这组 Service Level Objective（SLO）来基准测试 Kubernetes 的可扩展性：

1. **API 响应性** [1](https://www.blogger.com/blogger.g?blogID=112706738355446097#1)：99% 的 API 调用在 1 秒内返回。
2. **Pod 启动时间**：99% 的 Pod 及其容器（镜像已预拉取）在 5 秒内启动。

只有这两条 SLO 同时满足，我们才会说 Kubernetes 能扩展到某个节点数。我们持续采集并公布上述度量，作为项目测试框架的一部分。这组测试分为两部分：API 响应性和 Pod 启动时间。

### 面向用户级抽象对象的 API 响应性[2](https://www.blogger.com/blogger.g?blogID=112706738355446097#2)

Kubernetes 为用户提供高层抽象来表达他们的应用。例如 ReplicationController 就是「一组 [pod](/docs/user-guide/pods/)」的抽象。列出所有 ReplicationController，或者列出某个 ReplicationController 下的所有 pod，是非常常见的用法。反过来，几乎没有人会想列出系统里所有 pod——举例来说，30000 个 pod（1000 节点、每节点 30 个 pod）大约对应 150MB 数据（约 5kB/pod × 30k pods）。所以这项测试使用 ReplicationController。

对这项测试（假设 N 是集群节点数），我们会：

1. 创建约 3xN 个不同规模的 ReplicationController（副本数分别为 5、30、250），它们合计有 30xN 个副本。创建过程分散在一段时间内（也就是不会一次性全部发起），然后等待它们全部处于运行状态。
2. 对每个 ReplicationController 执行少量操作（扩容、列出它的所有实例等），同样分散在一段时间内，并测量每个操作的延迟。这与真实用户在常规集群运维中会做的事类似。
3. 停止并删除系统里所有 ReplicationController。

测试结果见下文「来自 Kubernetes 1.2 的指标」一节。

在 v1.3 版本中，我们计划扩展这项测试，把创建 Service、Deployment、DaemonSet 以及其他 API 对象也纳入进来。

### Pod 启动的端到端延迟[3](https://www.blogger.com/blogger.g?blogID=112706738355446097#3)

用户同样非常关心 Kubernetes 调度并启动一个 pod 需要多久。这不只体现在首次创建时，也体现在某个节点故障后 ReplicationController 需要创建替代 pod 来接管时。

我们（假设 N 是集群节点数）会：

1. 创建一个副本数为 30xN 的 ReplicationController，等待全部运行。我们也会跑高密度测试，副本数 100xN，但集群节点数更少。
2. 连续创建一批单 pod 的 ReplicationController——每 200ms 一个。对每一个，我们测量「端到端总启动时间」（定义见下）。
3. 停止并删除系统里所有 pod 和 replication controller。

我们把「端到端总启动时间」定义为：从客户端向 API server 发出「创建 ReplicationController」请求的那一刻起，到「running & ready」的 pod 状态通过 watch 返回给客户端的那一刻止。也就是说，「pod 启动时间」包含了：ReplicationController 被创建并进而创建出 pod、调度器调度该 pod、Kubernetes 搭建 pod 内网络、启动容器、等待 pod 成功响应健康检查，最后等待 pod 把状态上报回 API server、API server 再通过 watch 通知客户端。

我们本可以通过排除「等待经 watch 上报」这一步、或者直接创建 pod 而不经过 ReplicationController 来显著压低「pod 启动时间」，但我们认为一个贴合最真实用例的宽泛定义，才最有利于真实用户理解他们能从系统里期待什么样的性能。

### 来自 Kubernetes 1.2 的指标

结果如何？我们在 Google Compute Engine 上跑测试，并根据 Kubernetes 集群规模设定 master VM 的规格。具体来说，对 1000 节点集群，master 使用 n1-standard-32（32 核、120GB 内存）。

#### API 响应性

下面两张图对比了 Kubernetes 1.2 与 1.0 在 100 节点集群上的 99 分位 API 调用延迟。（柱子越短越好）

LIST 操作我们单独呈现，因为这类延迟明显更高。注意这期间我们小幅修改过测试，所以用当前测试去跑 v1.0 会得到比当年更高的延迟。

我们也把这些测试跑在了 1000 节点集群上。注意：GKE 当时不支持超过 100 节点的集群，所以这些结果没有可对比的参照。不过客户自 Kubernetes 1.0 起就报告过在 1000+ 节点集群上运行。

由于 LIST 操作的数据量明显更大，我们同样单独呈现：两种集群规模下，所有延迟都稳稳落在我们 1 秒的 SLO 之内。

### Pod 启动的端到端延迟

「pod 启动延迟」（定义见「Pod 启动的端到端延迟」一节）的结果如下图所示。作为参照，图的第一部分也给出了 v1.0 在 100 节点集群上的结果。

可以看到，我们大幅降低了 100 节点集群的尾延迟，并且在我们测过的最大集群规模上也能交付很低的 pod 启动延迟。值得一提的是，1000 节点集群在 API 延迟和 pod 启动延迟两项上的指标，普遍优于仅仅六个月前 100 节点集群的报告值！

### 我们是怎么做到的？

过去六个月里，为了在规模和性能上取得这些显著收益，我们对整个系统做了一系列改进。其中最重要的几项列在下面。

下图示意读缓存带来的变化——读请求不再穿透到 etcd：

{{< figure src="/images/posts/kubernetes/056-1000-nodes-and-beyond-updates-to-kubernetes-performance-and-scalability-in-12/01-read-cache.svg" caption="1.2 在 apiserver 内部加了一层内存读缓存，缓存由后台 watch etcd 持续刷新；能容忍数十毫秒滞后的读请求全部由缓存服务，etcd 的负载随之下降。" >}}

- \_ **在 API server 层引入「读缓存」** \_
  （<https://github.com/kubernetes/kubernetes/issues/15945> ）

由于大多数 Kubernetes 控制逻辑操作的是「由 etcd watch（经由 API server）保持最新的一份有序、一致的快照」，这份数据到达稍晚一点并不会影响集群的正确运行。这些彼此独立的 controller 循环本就为系统可扩展性而设计成分布式的，它们很乐意用一点点延迟换取整体吞吐的提升。

在 Kubernetes 1.2 中，我们利用这一点加了一层 API server 读缓存，以改善性能和可扩展性。有了这个改动，API server 的客户端可以从 API server 的内存缓存读数据，而不必从 etcd 读。缓存由后台通过 watch 直接从 etcd 更新。那些能容忍取数延迟的客户端（通常是几十毫秒量级的缓存滞后）可以完全由缓存服务，从而降低 etcd 负载、提高 server 吞吐。这是 v1.1 中开始的一项优化的延续——当时我们支持了 watch 直接由 API server 提供而不必走 etcd：<https://github.com/kubernetes/kubernetes/blob/master/docs/proposals/apiserver-watch.md>。

感谢 Google 的 Wojciech Tyczynski，以及 Red Hat 的 Clayton Coleman 和 Timothy St. Clair 的贡献，我们得以把细致的系统设计与 etcd 的独特优势结合起来，改善 Kubernetes 的可扩展性和性能。

- **在 Kubelet 中引入「Pod Lifecycle Event Generator」（PLEG）**（<https://github.com/kubernetes/kubernetes/blob/master/docs/proposals/pod-lifecycle-event-generator.md>）

Kubernetes 1.2 还从「每节点 pod 数」这个角度提升了密度——针对 v1.2，我们测试并对外宣称单节点最多支持 100 个 pod（1.1 版本是 30 个）。这一改进得益于 Kubernetes 社区通过实现 Pod Lifecycle Event Generator（PLEG）所做的扎实工作。

Kubelet（Kubernetes 的节点代理）为每个 pod 维护一个 worker 线程，负责管理该 pod 的生命周期。在更早的版本中，每个 worker 会周期性轮询底层容器运行时（Docker）以检测状态变化，并执行必要的动作让节点状态与期望状态一致（例如启停容器）。随着 pod 密度提高，来自每个 worker 的并发轮询会压垮 Docker 运行时，导致严重的可靠性与性能问题（其中还包括额外的 CPU 开销，这是当时限制扩容的因素之一）。

为解决这个问题，我们引入了一个新的 Kubelet 子组件——PLEG——来集中做状态变化检测，并为各 worker 生成生命周期事件。并发轮询被消除后，我们把 Kubelet 与容器运行时的稳态 CPU 占用降低了 4 倍。这也让我们可以采用更短的轮询周期，从而更快地检测和响应变化。

下图示意轮询被收敛成单点之后的数据流：

{{< figure src="/images/posts/kubernetes/056-1000-nodes-and-beyond-updates-to-kubernetes-performance-and-scalability-in-12/02-pleg.svg" caption="1.1 之前每个 pod worker 各自轮询 Docker，密度一高就把运行时打爆；PLEG 把轮询收敛到单一组件，再以事件形式广播给各 worker。" >}}

- **提升调度器吞吐**：来自 CoreOS 的社区成员 Hongchao Deng 和 Xiang Li 深入 Kubernetes 调度器，在不牺牲准确性或灵活性的前提下大幅提升吞吐——他们把调度 30000 个 pod 的总耗时缩短了近 1400%！他们如何切入这个问题，可以看这篇很棒的博文：<https://coreos.com/blog/improving-kubernetes-scheduler-performance.html>
- **更高效的 JSON 解析器**：Go 标准库自带一个灵活易用的 JSON 解析器，能借助反射 API 编解码任意 Go struct。但这份灵活性有代价——反射会分配大量小对象，需要运行时跟踪并做垃圾回收。我们的 profiling 证实了这一点：客户端和服务端都有相当大比例的时间花在序列化上。考虑到我们的类型并不频繁变化，我们怀疑其中很大一部分反射可以被代码生成绕开。

在考察了 Go 的 JSON 生态并做了初步测试之后，我们发现 [ugorji codec](https://github.com/ugorji/go) 库带来的加速最显著——使用生成的序列化器后 JSON 编解码提升 200%，同时对象分配大幅减少。在向上游库提交修复以处理我们一些复杂结构之后，我们把 Kubernetes 和 go-etcd 客户端库都切了过去。再加上 JSON 上下层的一些其他重要优化，我们砍掉了几乎所有 API 操作的 CPU 时间成本，尤其是读操作。

- 其他值得注意的改动也带来了明显收益，包括：

  - 减少异常的 TCP 连接断开——它们会导致不必要的 TLS 会话重建：<https://github.com/kubernetes/kubernetes/issues/15664>

- 改善大集群中 ReplicationController 的性能：<https://github.com/kubernetes/kubernetes/issues/21672>

这两处的问题都是由 Kubernetes 社区成员定位并修复的，包括 Red Hat 的 Andy Goldstein、Jordan Liggitt，以及网易的 Liang Mingqiang。

### Kubernetes 1.3 及以后

当然，我们的工作还没结束。我们会继续投入改善 Kubernetes 性能，希望它能扩展到数千个节点，就像 Google 的 [Borg](http://static.googleusercontent.com/media/research.google.com/en//pubs/archive/43438.pdf) 那样。得益于我们在测试基础设施上的投入，以及我们对团队如何在生产中使用容器的关注，我们已经明确了继续提升规模的下一步。

Kubernetes 1.3 排上日程的事项：

1. 我们主要的瓶颈仍然是 API server——它大部分时间都花在 JSON 对象的 marshal 和 unmarshal 上。我们计划[为 API 增加 protocol buffers 支持](https://github.com/kubernetes/kubernetes/pull/22600)，作为组件间通信和对象存入 etcd 的可选路径。用户仍然可以用 JSON 与 API server 通信，但既然 Kubernetes 的通信大部分发生在集群内部（API server 到节点、调度器到 API server 等），我们预期 master 上的 CPU 和内存占用会显著下降。
2. Kubernetes 用 label 来标识对象集合；例如要确定哪些 pod 属于某个 ReplicationController，需要遍历某个 namespace 下的所有 pod，挑出匹配该 controller label selector 的那些。为 label 增加一个高效索引器、并利用现有的 API 对象缓存，就能快速找到匹配某个 label selector 的对象，使这个非常常见的操作快很多。
3. 调度决策基于多个不同因素，包括按请求的资源分散 pod、把具有相同 selector 的 pod 分散开（例如来自同一个 Service、ReplicationController、Job 等）、节点上是否已存在所需的容器镜像，等等。这些计算——尤其是 selector 分散——有很多改进空间：<https://github.com/kubernetes/kubernetes/issues/22262> 只是其中一项建议改动。
4. 我们也对即将发布的 etcd v3.0 感到兴奋，它是带着 Kubernetes 的使用场景设计的——既能提升性能，也会带来新特性。来自 CoreOS 的贡献者已经开始为把 Kubernetes 迁到 etcd v3.0 打地基（见 <https://github.com/kubernetes/kubernetes/pull/22604>）。

   这份清单并不能涵盖所有性能方面的工作，但我们乐观地认为，能取得与从 Kubernetes 1.0 到 1.2 同等量级的性能提升。

### 结论

过去六个月我们显著改善了 Kubernetes 的可扩展性，使 v1.2 能在 1000 节点集群上提供与过去只有小得多的集群才能达到的同等响应性（以我们的 SLO 衡量）。但这还不够——我们想把 Kubernetes 推得更远、更快。Kubernetes v1.3 会进一步提升系统的可扩展性和响应性，同时继续增加特性，让人们更容易构建和运行最苛刻的容器化应用。

请加入我们的社区，一起构建 Kubernetes 的未来！参与方式有很多。如果你对可扩展性特别感兴趣，会想关注：

- 我们的[可扩展性 slack 频道](https://kubernetes.slack.com/messages/sig-scale/)
- 可扩展性「Special Interest Group」，每周四太平洋时间上午 9 点在 [SIG-Scale hangout](https://plus.google.com/hangouts/_/google.com/k8scale-hangout) 开会

  当然，关于项目的更多信息，请访问 [www.kubernetes.io](http://www.kubernetes.io/)

---

[**1**](https://www.blogger.com/null) 我们排除对「events」的操作，因为它们更像系统日志，并不是系统正常运行所必需的。
[**2**](https://www.blogger.com/null) 即 Kubernetes github 仓库中的 test/e2e/load.go。
[**3**](https://www.blogger.com/null) 即 Kubernetes github 仓库中的 test/e2e/density.go 测试。
[**4**](https://www.blogger.com/null) 我们正在研究在下一个版本中优化这一点，但就目前而言，使用更小的 master 可能导致显著的（一个数量级）性能退化。我们建议任何对 Kubernetes 做基准测试、或试图复现这些结果的人使用规格相近的 master，否则性能会受影响。

> 💡 **译注**：为什么大集群的瓶颈总落在 apiserver 上？因为 Kubernetes 的架构是「所有组件都只跟 apiserver 说话，apiserver 再跟 etcd 说话」。每一次 Pod 状态变化都要先被序列化成 JSON、放进 watch 通道、再被每个关注者反序列化一遍——节点数翻 10 倍，这条路径上的对象数和 watch 连接数也翻 10 倍，而 CPU 成本随 JSON 对象体量线性增长。所以 1.2 的三板斧（读缓存、PLEG、生成式序列化）本质上都在做同一件事：把「O(节点数 × 对象数) 的重复工作」压成一次。这也解释了 1.3 为什么直接上 protocol buffers——既然瓶颈是格式本身，就换掉格式。

## 总结

- 可扩展性必须先有可度量的定义：两条 SLO（99% API < 1s、99% Pod 启动 < 5s）加上两套可复跑的 e2e 测试，才让「支持 1000 节点」这句话可验证、可回归。
- 三个优化分别打在链路的三个位置：读缓存削掉 etcd 的读放大，PLEG 削掉对容器运行时的轮询放大，生成式 JSON 序列化削掉 CPU 上的编解码成本。
- PLEG 的连带收益容易被忽略：稳态 CPU 降 4 倍之后才敢把单节点 pod 密度从 30 提到 100，也就是说「密度」这个指标其实是 CPU 预算的函数。
- 读缓存的正确性前提是「controller 能容忍数十毫秒的滞后」——如果你的自定义 controller 要求读到绝对最新的数据，绕过缓存是必须的。
- 复现这些数字时 master 规格不能省：文中脚注明确说用小 master 会造成数量级的性能退化，拿小机器测出来的「Kubernetes 撑不住」多半是测法问题。

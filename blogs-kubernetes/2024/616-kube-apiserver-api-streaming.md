# 用 API Streaming 提升 Kubernetes API Server 的效率

> 原文标题：Enhancing Kubernetes API Server Efficiency with API Streaming
> 原文链接：https://kubernetes.io/blog/2024/12/17/kube-apiserver-api-streaming/
> 发布日期：2024-12-17
> 原文作者：Stefan Schimanski (Upbound), Wojciech Tyczynski (Google), Lukasz Szaszkiewicz (Red Hat)

---

## 核心要点

- Kubernetes 1.32 把 *watch list* 特性推进到 **beta**：client-go 用户在显式打开 `WatchListClient` 特性门控后，可以把 **list** 换成一种特殊的 **watch**，由服务端逐条流式返回。
- 旧实现必须在发送第一个字节之前把整个响应在内存里组装完：取数、反序列化、转换成客户端请求的格式并序列化，期间临时内存随对象数量与体积增长且无上限。
- 内存之所以可怕，是因为 CPU 消耗在任何时刻都有常数上限，而内存不可压缩、与处理对象数成正比；API Priority and Fairness 对 CPU 保护有效，对内存几乎无效。
- 压测对比：400 个各含 1 MB 数据的 Secret，仅 16 个 informer 就把测试服务器打 OOM；自动化测试中同场景下内存从约 **20 GB** 降到约 **2 GB**，相差 **10 倍**。
- 流式路径跑在 *watch cache* 上，内存开销只取决于 etcd 允许的单个对象最大体积；前提是 etcd 版本 3.4.31+ 或 3.5.13+。
- Kubernetes 1.32 里 kube-controller-manager 已默认启用；1.33 引入了 `StreamingCollectionEncodingToJSON` / `StreamingCollectionEncodingToProtobuf`，对**现有 list 编码逐位兼容**、客户端代码零改动，且 `WatchList` 门控在 1.33 默认关闭。

## 导读

大集群里最容易被低估的开销，是 **list** 请求的内存。kube-apiserver 的老实现必须先把整个响应在内存中拼好才发第一个字节，几百 MB 的响应、同时涌入的几十个 informer，就足以在几秒内把控制面打 OOM——而 API Priority and Fairness 擅长保护 CPU，对内存基本无能为力。1.32 的 *watch list* 换了个做法：从内存中的 watch cache 逐条读、逐条序列化、逐条发送，内存上限退化为「单个对象的最大体积」。文章给出了复现实验、10 倍的量化收益，以及为什么 1.33 的 *streaming collection encoding* 才是更彻底的解法。

---

高效地管理 Kubernetes 集群至关重要，尤其是在集群规模不断增长的今天。大集群的一个显著挑战，是 **list** 请求带来的内存开销。

在现有实现中，kube-apiserver 处理 **list** 请求时，会先在内存中组装出完整响应，然后才向客户端发送任何数据。可如果响应体很大呢，比如几百 MB？再想象一下多个 **list** 请求同时涌入的场景，比如一次短暂网络中断之后。虽然 [API Priority and Fairness](https://kubernetes.io/docs/concepts/cluster-administration/flow-control/) 已被证明能较好地保护 kube-apiserver 免于 CPU 过载，但它对内存的保护作用明显小得多。原因在于单个 API 请求消耗资源的性质不同：CPU 用量在任意时刻都有一个常数上限，而内存不可压缩，会随被处理对象的数量成比例增长，而且没有上限。这种局面是真实存在的风险——它可能在几秒内就让任意一个 kube-apiserver 因内存不足（OOM）而崩溃。

原文此处配有一张合成测试中 kube-apiserver 的内存占用曲线图（测试细节见下文[合成测试](#合成测试)一节）。结果清楚地表明，informer 数量增加会显著抬高服务器的内存消耗。尤其值得注意的是，在大约 16:40 时，服务器仅仅在服务 16 个 informer 的情况下就崩溃了。

下图对比了两种路径的内存行为：

![list 路径在首字节发出前物化整个集合，峰值随对象数与体积线性增长；watch list 逐条流式发送，峰值只取决于单个对象的最大体积。](/images/posts/kubernetes/616-kube-apiserver-api-streaming/01-list-vs-watchlist.svg)

## 为什么 kube-apiserver 为 list 请求分配这么多内存？

我们的调查显示，之所以会分配如此大量的内存，是因为服务器在向客户端发送第一个字节之前必须：

- 从数据库取数据，
- 把数据从其存储格式反序列化，
- 最后通过转换并序列化成客户端请求的格式来构造最终响应

这一串动作带来了可观的临时内存消耗。实际用量取决于多个因素，例如分页大小、生效的过滤器（如 label selector）、查询参数，以及单个对象的大小。

遗憾的是，在这种条件下，无论是 [API Priority and Fairness](https://kubernetes.io/docs/concepts/cluster-administration/flow-control/) 还是 Golang 的垃圾回收或 Golang 的内存限制，都无法阻止系统耗尽内存。内存是在极短时间内被突然分配的，少数几个请求就能迅速吃光可用内存，导致资源枯竭。

取决于 API server 在节点上的运行方式，它要么在这些不受控的内存尖峰超过所配置的内存限制时被内核 OOM 杀死，要么在未配置限制时对控制面节点造成更严重的影响。更糟的是，在 HA 部署中，第一次 API server 故障之后，同样的请求很可能会打到另一个控制面节点，并造成大致相同的冲击。这可能是很难诊断、也很难恢复的局面。

## 流式 list 请求

今天，我们很高兴宣布一项重大改进。随着 *watch list* 特性在 Kubernetes 1.32 中晋升为 beta，client-go 用户可以选择启用（在显式打开 `WatchListClient` 特性门控之后），通过把 **list** 换成（一种特殊的）**watch** 请求来获得流式 list 能力。

**Watch** 请求由 *watch cache* 提供服务，这是一个为提升读操作可扩展性而设计的内存缓存。新方法逐条流式返回每个 item，而不是返回整个集合，因此内存开销保持恒定。API server 的内存占用被限制在 etcd 允许的单个对象最大体积加上少量额外分配之内。与传统的 **list** 请求相比，这种方式大幅降低了临时内存用量，让系统更高效、更稳定——在某一类型的对象数量庞大、或平均对象体积很大（尽管做了分页，内存消耗依然很高）的集群中尤其如此。

下图展示了改造后请求的数据路径：

![客户端把 list 换成 watch 之后，数据由 watch cache 增量读出、逐条序列化写出，服务端不再需要为整个集合预留内存。](/images/posts/kubernetes/616-kube-apiserver-api-streaming/02-streaming-path.svg)

基于从合成测试（见[合成测试](#合成测试)一节）中获得的洞察，我们开发了一个自动化性能测试，用来系统性地评估 *watch list* 特性的影响。该测试复现了同样的场景：生成大量携带大 payload 的 Secret，并扩大 informer 数量以模拟高强度的 **list** 请求模式。该自动化测试会周期性运行，对比特性开启与关闭时的服务器内存占用。

结果显示，启用 *watch list* 特性后改善显著。特性开启时，kube-apiserver 的内存消耗稳定在约 **2 GB**；相比之下，特性关闭时内存占用上升到约 **20 GB**，相差 **10 倍**！这些结果证实了新的流式 API 的有效性——它降低了临时内存占用。

> 💡 **译注**：为什么流式能省下这么多内存？关键在于「谁持有整个集合」。list 的语义要求响应是一个完整集合，所以服务端必须先把它构造出来，才能确定 `Content-Length`、处理序列化错误、填充分页字段；这笔内存必须活到「整段写完」。watch 的语义天然是增量流，每个事件对象序列化完就能丢掉，全程只需要一个对象大小的缓冲区。代价是把「一次性一致性快照」换成了「按资源版本连续读」，这也是为什么流式 list 需要 watch cache 支持、同时对 etcd 版本有要求。

## 为你的组件启用 API Streaming

升级到 Kubernetes 1.32。确保集群使用的 etcd 版本为 3.4.31+ 或 3.5.13+。修改客户端软件以使用 watch list。如果你的客户端代码是 Golang 写的，需要在 client-go 中启用 `WatchListClient`。关于如何启用该特性的细节，请阅读 [Introducing Feature Gates to Client-Go: Enhancing Flexibility and Control](https://kubernetes.io/blog/2024/08/12/feature-gates-in-client-go)。

## 下一步

在 Kubernetes 1.32 中，尽管该特性仍处于 beta，kube-controller-manager 中已默认启用它。这一默认设置最终会扩展到 kube-scheduler 或 kubelet 等其他核心组件——只要该特性成为一般可用（GA），甚至更早。我们鼓励其他第三方组件在 beta 阶段就主动选择启用，尤其是那些有风险访问大量资源、或访问可能具有很大对象体积的类型的组件。

目前，[API Priority and Fairness](https://kubernetes.io/docs/concepts/cluster-administration/flow-control/) 为 **list** 请求分配的成本值偏小。这是必要的——为了让平均情况下（此时 **list** 请求足够便宜）有足够的并行度。但它与「对象既多又大」这种尖峰异常情形并不匹配。一旦 Kubernetes 生态中的大多数组件都切换到 *watch list*，**list** 的成本估算就可以调高，而不必冒平均情况性能退化的风险，从而在未来对这类仍可能打到 API server 的请求提供更强的保护。

## 合成测试

为了复现该问题，我们做了一次手工测试，以理解 **list** 请求对 kube-apiserver 内存占用的影响。测试中我们创建了 400 个 Secret，每个包含 1 MB 数据，并使用 informer 读取全部 Secret。

结果令人警惕：仅需 16 个 informer 就让测试服务器耗尽内存并崩溃，这说明在这种条件下内存消耗增长得有多快。

特别感谢 [@deads2k](https://github.com/deads2k) 在塑造该特性过程中提供的帮助。

## Kubernetes 1.33 更新

自该特性启动以来，[Marek Siarkowicz](https://github.com/serathius) 为 Kubernetes API server 集成了一项新技术：*streaming collection encoding*。Kubernetes v1.33 引入了两个相关特性门控：`StreamingCollectionEncodingToJSON` 与 `StreamingCollectionEncodingToProtobuf`。这些特性的编码通过流来进行，避免一次性分配全部内存。该功能与现有的 **list** 编码逐位兼容，在服务端带来更大的内存节省，并且不需要对客户端代码做任何修改。在 1.33 中，`WatchList` 特性门控默认关闭。

---

## 总结

- **问题本质**：list 是「要么全有要么全无」的响应，服务端必须在首字节前物化整个集合；内存随对象数量与体积线性增长，且 APF 的限流保护不了它。
- **解法**：把 list 换成 watch，由 watch cache 逐条读取、逐条序列化，服务端峰值内存回落到单个对象的量级。
- **收益是量化的**：400 个 1 MB Secret + 16 个 informer 的场景，内存从约 20 GB 降到约 2 GB，约 10 倍；合成测试里 16 个 informer 就足以打崩一个 kube-apiserver。
- **启用条件**：Kubernetes 1.32、etcd 3.4.31+ 或 3.5.13+、客户端侧显式打开 `WatchListClient`；kube-controller-manager 在 1.32 已默认使用。
- **1.33 才是更彻底的解法**：`StreamingCollectionEncodingToJSON` / `StreamingCollectionEncodingToProtobuf` 让 **原生 list 编码也变成流式**，逐位兼容、客户端零改动，同时 `WatchList` 门控在 1.33 默认关闭——这意味着大多数用户最终不需要改客户端就能拿到收益。
- **落地提醒**：如果暂时无法升级客户端，至少要清楚集群里有多少组件在做大对象的全量 list，这些就是下一次 OOM 的候选者。
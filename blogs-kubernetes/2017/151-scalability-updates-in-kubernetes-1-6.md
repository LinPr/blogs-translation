# Kubernetes 1.6 的可伸缩性进展：5,000 节点、150,000 Pod 的集群

> 原文标题：Scalability updates in Kubernetes 1.6: 5,000 node and 150,000 pod clusters
> 原文链接：https://kubernetes.io/blog/2017/03/scalability-updates-in-kubernetes-1-6/
> 发布日期：2017-03-30
> 原文作者：Wojciech Tyczyński（Google）

---

## 核心要点

- Kubernetes 1.6 的受支持规模从 2,000 节点提升到 **5,000 节点、最多 150,000 个 Pod**，且端到端 Pod 启动延迟不升反降。
- 两条性能 SLO 保持不变：99% 的 API 调用在 1 秒内返回；99% 的 Pod 及其容器（镜像已预拉取）在 5 秒内启动。
- 换掉 etcd v2 的直接动因是 watch：5,000 节点集群要求单个 watcher 每秒至少能收到 500 个 watch 事件，这在 etcd v2 上做不到。
- 存储格式从 JSON 切到 protobuf，必须在 etcd v3 之后才能做，因为 etcd v2 只能存文本、二进制要走 base64。
- 过去三个版本累积的优化还包括：调度器吞吐提升 5–10 倍、所有控制器改用 shared informer、API server 的转换/深拷贝/patch 与内存分配优化。
- 下一阶段不打算继续冲更大规模，5,000 节点以上建议用 Federation 聚合多集群；工作重心转向细化并新增 SLO（例如覆盖网络）。

## 导读

这篇文章回答一个具体问题：说「支持 X 节点集群」到底承诺了什么。作者先交代两条量化 SLO——API 响应 1 秒、Pod 启动 5 秒，再给出 1.6 版本在 2,000 与 5,000 节点下的实测曲线：规模翻倍以上，启动延迟反而比 1.3 的 2,000 节点更低，各百分位 API 延迟都在 500ms 以内。随后复盘达成路径，重点讲了两处结构性改动——默认存储后端从 etcd v2 换成 etcd v3，以及 etcd 里的数据格式从 JSON 换成 protobuf，并解释了这两件事为什么必须按这个顺序做。最后给出边界：短期内不再往上加规模，需要更大集群就用 Federation，同时把「支持」的定义本身做得更细。读完你能判断自己那套集群是否落在 SLO 覆盖范围内，以及规模上不去时该先动哪一层。

---

**编者按**：本文是介绍 Kubernetes 1.6 新特性的[系列深度文章](https://kubernetes.io/blog/2017/03/five-days-of-kubernetes-1-6)之一。

去年夏天我们[分享](https://kubernetes.io/blog/2016/07/update-on-kubernetes-for-windows-server-containers/)过 Kubernetes 可伸缩性的进展，此后我们一直在努力，现在很自豪地宣布 [Kubernetes 1.6](https://kubernetes.io/blog/2017/03/kubernetes-1-6-multi-user-multi-workloads-at-scale) 可以支撑 5,000 节点的集群、最多 150,000 个 Pod。更重要的是，这些集群的端到端 Pod 启动时间甚至优于 1.3 版本里 2,000 节点的集群；API 调用的延迟也都在 1 秒的 SLO 之内。

本文回顾我们在测试中监控哪些指标、介绍 Kubernetes 1.6 的性能结果，讨论我们为取得这些改进做了哪些改动，以及未来几个版本在系统可伸缩性方面的计划。

**X 节点集群——到底意味着什么？**

既然 Kubernetes 1.6 已经发布，正好可以重新审视一下我们说「支持」X 节点集群时到底在承诺什么。如[之前的博客文章](https://kubernetes.io/blog/2016/03/1000-nodes-and-beyond-updates-to-Kubernetes-performance-and-scalability-in-12)所述，我们目前有两条与性能相关的[服务等级目标（SLO）](https://en.wikipedia.org/wiki/Service_level_objective)：

- **API 响应性**：99% 的 API 调用在 1 秒内返回。
- **Pod 启动时间**：99% 的 Pod 及其容器（镜像已预拉取）在 5 秒内启动。

和以前一样，跑比宣称支持的 5,000 节点更大的部署是可能的（也确实有用户在这么做），但性能可能下降，并且可能达不到上面定义的严格 SLO。

我们清楚这两条 SLO 的覆盖范围有限，系统里还有很多方面它们没有触及。例如，我们并不测量一个属于某个 Service 的新 Pod 启动之后，多久能通过 Service IP 被访问到。如果你正在考虑使用大规模 Kubernetes 集群，并且有 SLO 未覆盖的性能要求，请联系 Kubernetes [Scalability SIG](https://github.com/kubernetes/community/blob/master/sig-scalability/README.md)，我们可以帮你判断 Kubernetes 现在是否已经准备好承接你的负载。

未来几个版本在可伸缩性上的首要任务，是通过以下方式加强「支持 X 节点集群」这个定义本身：

- 细化现有的 SLO
- 增加更多 SLO（覆盖 Kubernetes 的各个领域，包括网络）

**Kubernetes 1.6 在大规模下的性能指标**

那么 Kubernetes 1.6 在大集群里的性能到底如何？原文随附的折线图给出了 2,000 与 5,000 节点集群的端到端 Pod 启动延迟。作为对比，图里还画出了 Kubernetes 1.3 的同一指标——那是我们在上一篇讲 2,000 节点支持的博客里发布的。可以看到，Kubernetes 1.6 在 2,000 和 5,000 节点下的 Pod 启动延迟都优于 Kubernetes 1.3 在 2,000 节点下的表现 [1]。

第二张图是 5,000 节点 Kubernetes 1.6 集群的 API 响应延迟。所有百分位的延迟都小于 500ms，即使 90 分位也只有 100ms 左右。

**我们是怎么做到的？**

在过去九个月里（自上一篇可伸缩性博客以来），Kubernetes 中发生了大量与性能和可伸缩性相关的改动。本文聚焦其中最大的两项，另外简要列举几项。

**etcd v3**  
在 Kubernetes 1.6 中，我们把默认存储后端（保存整个集群状态的键值存储）从 etcd v2 换成了 [etcd v3](https://coreos.com/etcd/docs/3.0.17/index.html)。这项工作最早在 1.3 的发布周期里就启动了。你可能会问，既然：

- 第一个支持 v3 API 的 etcd 稳定版在 2016 年 6 月 30 日[就已宣布](https://coreos.com/blog/etcd3-a-new-etcd.html)
- 新 API 是和 Kubernetes 团队一起设计的，专门为满足我们的需求（功能和可伸缩性两方面）
- etcd v3 宣布时，etcd v3 与 Kubernetes 的集成大部分已经完成（事实上 CoreOS 就是把 Kubernetes 当作新 etcd v3 API 的概念验证）

为什么我们还拖了这么久？事实证明原因很多，下面讲最重要的几个。

- 以不向后兼容的方式更换存储（etcd v2 迁到 v3 正是如此）是件大事，需要足够强的理由。我们在 9 月找到了这个理由：当时我们确定，如果继续用 etcd v2，就不可能扩到 5,000 节点集群（[kubernetes/32361](https://github.com/kubernetes/kubernetes/issues/32361) 里有相关讨论）。具体来说，瓶颈是 etcd v2 的 watch 实现——在 5,000 节点集群中，我们需要能向单个 watcher 每秒至少发送 500 个 watch 事件，这在 etcd v2 里做不到。
- 一旦有了升级 etcd v3 的强动机，我们就开始彻底测试它。和预想的一样，也发现了一些问题：Kubernetes 里有若干小 bug；此外我们要求 etcd v3 的 watch 实现做性能改进（watch 正是 etcd v2 里的主要瓶颈）。这促成了 3.0.10 这个 etcd 补丁版本。
- 这些改动完成后，我们确信**新建**的 Kubernetes 集群可以跑在 etcd v3 上。但真正的大挑战还在：迁移**已有**集群。为此我们需要把迁移过程自动化、彻底测试底层的 CoreOS etcd 升级工具，并想清楚从 v3 回滚到 v2 的应急方案。

最终，我们确信这套流程可以工作。

**把存储数据格式换成 protobuf**  
在 Kubernetes 1.3 中，我们让 Kubernetes 各组件与 API server 通信时可以使用 [protobuf](https://developers.google.com/protocol-buffers/)（同时继续支持 JSON），这带来了巨大的性能提升。

不过，存进 etcd 的数据格式仍然是 JSON，尽管技术上我们早已具备切换条件。推迟这次迁移的原因与迁移到 etcd v3 的计划有关。你可能想知道这两件事为什么耦合：原因是 etcd v2 无法真正以二进制格式存储数据（我们的绕法是对数据额外做一次 base64 编码），而在 etcd v3 上这件事天然可行。为了简化向 etcd v3 的过渡、避免迁移期间对 etcd 中已有数据做那些棘手的转换，我们决定等存储后端迁到 etcd v3 之后，再切换存储数据格式到 protobuf。

两项改动分别落在链路的哪一段，可以对照下图：

{{< figure src="/images/posts/kubernetes/151-scalability-updates-in-kubernetes-1-6/01-storage-path.svg"
    caption="两项结构性改动的位置：通信格式在 1.3 已换成 protobuf，落盘格式到 1.6 才换，前提是存储后端先迁到 etcd v3。" >}}

> 💡 **译注**：为什么 watch 会成为 etcd v2 的硬瓶颈？Kubernetes 的控制器模式是「watch + 本地缓存」——每个控制器对关心的一类资源开一条长连接，靠增量事件维护内存里的 informer 缓存，而不是反复 list。集群越大，单个 watcher 需要接收的事件流越密（5,000 节点时要求每秒 500+ 条），etcd v2 的 watch 实现无法在这个量级上稳定推送，控制器就会落后于真实状态，表现为调度和调谐变慢。这也是为什么换存储后端是「能不能上 5,000 节点」的前提，而不是单纯存得下存不下的问题。

**其他优化**  
过去三个版本里我们对 Kubernetes 代码库做了几十项优化，其中包括：

- 优化调度器（调度吞吐提升 5–10 倍）
- 把所有控制器切换到推荐的新设计——使用 shared informer，降低了 controller-manager 的资源消耗（参考[这份文档](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-api-machinery/controllers.md)）
- 优化 API server 中的单项操作（conversion、deep-copy、patch）
- 降低 API server 的内存分配（它对 API 调用延迟影响显著）

我们想强调：过去几个版本（事实上是整个项目历史）中的这些优化工作，是来自整个 Kubernetes 社区的不同公司和个人的共同努力。

**下一步是什么？**

人们常问我们打算把 Kubernetes 的可伸缩性推进到多远。目前，我们**没有**计划在接下来几个版本里把（SLO 范围内的）可伸缩性提高到 5,000 节点以上。如果你需要超过 5,000 节点的集群，我们建议用 [Federation](/docs/concepts/cluster-administration/federation/) 把多个 Kubernetes 集群聚合起来。

但这不代表我们会停下可伸缩性和性能方面的工作。正如本文开头所说，我们的首要任务是细化现有的两条 SLO，并引入覆盖系统更多部分（例如网络）的新 SLO。这项工作已经在 Scalability SIG 内启动，对于如何定义性能 SLO 我们已经取得显著进展，应该会在接下来一个月内完成。

**加入这项工作**

如果你对可伸缩性和性能感兴趣，欢迎加入社区，和我们一起塑造 Kubernetes。参与方式有很多，包括：

- 在 Kubernetes Slack 的 [scalability 频道](https://kubernetes.slack.com/messages/sig-scale/)和我们聊
- 加入我们的特别兴趣小组 [SIG-Scalability](https://github.com/kubernetes/community/blob/master/sig-scalability/README.md)，每周四太平洋时间上午 9:00 开会

感谢大家的支持与贡献！关于 Kubernetes 1.6 新特性的更多深度文章见[这里](https://kubernetes.io/blog/2017/03/five-days-of-kubernetes-1-6)。

[1] 我们正在调查为什么 5,000 节点集群的启动时间反而优于 2,000 节点集群。目前的推测是：5,000 节点的实验用的是 64 核 master，而 2,000 节点的实验用的是 32 核 master。

---

## 总结

- **规模与指标是新契约，不是新上限。** 1.6 把「支持」写死为 5,000 节点 / 150,000 Pod，同时用两条 SLO 兜底：99% API 调用 <1s，99% Pod 启动 <5s。超出这个范围的集群能跑，但性能不再受承诺保护——这一点常被误读成「1.6 只能跑 5,000 节点」。

- **瓶颈定位决定了改哪一层。** 上不去 5,000 节点的根因不在 API server，而在 etcd v2 的 watch 实现：单 watcher 每秒 500 事件的吞吐达不到。所以先换存储后端，再谈其他。

- **两项改动的顺序是被约束死的。** etcd v2 只能存文本，二进制必须 base64 绕行，所以 protobuf 存储必须等 etcd v3 落地；反过来先换格式，就得在迁移时对存量数据做一次非平凡的转换。

- **性能提升是长期累积的结果。** 除了 etcd v3 和 protobuf，还有调度器 5–10 倍吞吐、控制器改用 shared informer、API server 的转换/深拷贝/patch 与内存分配优化。单点优化看不到这样的曲线。

- **下一步是把 SLO 做细，而不是把规模做大。** 现有两条 SLO 不覆盖「Pod 启动后多久能通过 Service IP 访问到」这类真实体验，补齐指标比刷新节点数上限更有价值。需要更大规模时，官方的答案是 Federation 聚合多集群。

一句话：1.6 的可伸缩性故事是「先用 etcd v3 拆掉天花板，再用 protobuf 和一堆优化把延迟压回去，然后用更严格的 SLO 定义把承诺说清楚」。

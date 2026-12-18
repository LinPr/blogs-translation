# Kubernetes v1.12：认识 RuntimeClass

> 原文标题：Kubernetes v1.12: Introducing RuntimeClass
> 原文链接：https://kubernetes.io/blog/2018/10/10/kubernetes-v1.12-introducing-runtimeclass/
> 发布日期：2018-10-10

---

## 核心要点

- RuntimeClass 在 **Kubernetes 1.12** 作为 alpha 特性引入，解决的是「一个集群里混用多种容器运行时」的选型与调度问题。
- 初版只做了一件最小的事：提供运行时**选择 API**。`RuntimeClassSpec` 里只有一个字段 `RuntimeHandler`，由节点上的 CRI 实现自行解释。
- Pod 侧对应新增 `RuntimeClassName` 字段，用来指定这个 Pod 用哪个 RuntimeClass 跑。
- 之所以是**Pod 级**而不是容器级：Pod 内容器共享网络等资源，跨 VM 边界（强隔离运行时）支持 loopback 等模型极其困难。
- 后续方向：给 RuntimeClass 加 `NodeAffinity` 以便调度到支持该运行时的节点、结合 Pod Overhead 计算运行时额外开销、运行时能力发现与动态注册。
- 官方明确：RuntimeClass 至少在 2019 全年持续开发。

## 导读

这是一篇「特性宣告」性质的短文，回答的是 Kubernetes 支持 Docker、rkt、Kata Containers、gVisor、Windows 等一大堆运行时之后产生的新问题：用户怎么知道集群里有哪些运行时可用、怎么给 Pod 选一个、怎么保证 Pod 被调度到支持该运行时的节点上、运行时额外的资源开销怎么算。1.12 的 alpha 只回答了第一个问题的前半截——加了一个 `RuntimeClassName` 字段和一层间接寻址。读这篇的意义在于理解「为什么只做这么一点」：RuntimeClass 被设计成一个后续可以往上挂 NodeAffinity、Overhead、能力发现的挂载点，而不是一次性把混部难题解决掉。

---

Kubernetes 最初发布时，只支持在 Linux 主机上运行原生应用的 Docker 容器。从 Kubernetes 1.3 引入 [rkt](https://kubernetes.io/blog/2016/07/rktnetes-brings-rkt-container-engine-to-kubernetes/) 开始，更多运行时陆续加入，这促成了 [Container Runtime Interface](https://kubernetes.io/blog/2016/12/container-runtime-interface-cri-in-kubernetes/)（CRI）的发展。此后，备选运行时的集合只增不减：Kata Containers、gVisor 等项目为更强的工作负载隔离而生，Kubernetes 的 Windows 支持也在[稳步推进](https://kubernetes.io/blog/2018/01/kubernetes-v19-beta-windows-support/)。

当运行时面向如此多不同的使用场景时，集群内混用多种运行时的需求就明确出现了。但这些各不相同的容器运行方式也带来了一组新的问题：

- 用户如何知道有哪些运行时可用，并为自己工作负载选择运行时？
- 我们如何确保 Pod 被调度到支持所需运行时的节点上？
- 哪些运行时支持哪些特性，我们又该如何把不兼容的情况呈现给用户？
- 我们如何处理各运行时不同的资源开销？

**RuntimeClass** 正是为了这些（待）解决的问题而生。

## Kubernetes 1.12 中的 RuntimeClass

RuntimeClass 最近作为 alpha 特性在 Kubernetes 1.12 中引入。初版实现聚焦于提供一套运行时选择 API，并为解决其余开放问题铺路。

RuntimeClass 资源代表 Kubernetes 集群中受支持的一种容器运行时。集群供给者负责搭建、配置并定义支撑该 RuntimeClass 的具体运行时。在当前形态下，`RuntimeClassSpec` 只包含一个字段——**RuntimeHandler**。RuntimeHandler 由节点上运行的 CRI 实现来解释，并映射到实际的运行时配置。与此同时，PodSpec 扩展了一个新字段 **RuntimeClassName**，用于指明应该用哪个 RuntimeClass 来运行该 Pod。

为什么 RuntimeClass 是 Pod 级的概念？Kubernetes 的资源模型期望某些资源可以在 Pod 内的容器之间共享。如果 Pod 由资源模型可能各不相同的容器组成，要支持所需程度的资源共享就会非常困难。例如，跨 VM 边界支持 loopback（localhost）接口是极其困难的，而这恰恰是 Pod 内两个容器之间通信的常见模型。

> 💡 **译注**：这里的「跨 VM 边界」是整段的关键。Kata Containers、gVisor 这类强隔离运行时的代价是把容器塞进一个轻量 VM，Pod 内的容器就不再共享同一个网络命名空间了——而 Kubernetes 的 Pod 语义（同一个 IP、可以用 localhost 互通、可以共用 emptyDir 卷）恰恰建立在「共享命名空间」之上。所以「运行时」这个属性必须绑定在整个 Pod 上，否则 Pod 的语义会直接破碎。这不是实现上的偷懒，而是模型约束。

## 下一步是什么？

RuntimeClass 资源是把运行时属性呈现给控制平面的重要基础。例如，要为支持不同运行时的异构节点集群实现调度器支持，我们可能会在 RuntimeClass 定义中加上 [NodeAffinity](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/#affinity-and-anti-affinity) 条目。另一个要处理的领域是管理运行不同运行时 Pod 所需的可变资源开销。[Pod Overhead 提案](https://docs.google.com/document/d/1EJKT4gyl58-kzt2bnwkv08MIUZ6lkDpXcxkHqCvvAp4/preview)是对此的早期尝试，它与 RuntimeClass 的设计契合得很好，可能会进一步推进。

许多其他 RuntimeClass 扩展也已被提出，将随着特性的持续开发和成熟重新讨论。正在考虑的另外一些扩展包括：

- 把运行时支持的可选特性呈现出来，并对因特性不兼容导致的错误提供更好的可见性。
- 运行时或特性的自动发现，以支持无需手工配置的调度决策。
- 标准化或符合一致性要求的 RuntimeClass 名称，用来定义「同名 RuntimeClass 在不同集群上应该支持的那组属性」。
- 动态注册额外的运行时，使用户可以在现有集群上安装新运行时且无需停机。
- 把 RuntimeClass「匹配」到 Pod 的需求上。例如，指定所需的运行时属性、让系统去匹配一个合适的 RuntimeClass，而不是按名字显式指定 RuntimeClass。

RuntimeClass 至少在 2019 年全年都会处于活跃开发中，我们很期待看到这个特性的成形——从 Kubernetes 1.12 中的 RuntimeClass alpha 开始。

下图是这套间接寻址的关系：

![RuntimeClass 只做一层名字到 handler 的映射；handler 具体对应哪个运行时由节点上的 CRI 实现决定，调度器则要靠节点标签或未来的 NodeAffinity 才能把 Pod 送到对的节点。](/images/posts/kubernetes/245-kubernetes-v1.12-introducing-runtimeclass/01-runtimeclass-select.svg)

## 了解更多

- 动手试试！作为一个 alpha 特性，使用 RuntimeClass 需要一些额外的设置步骤。参考 [RuntimeClass 文档](https://kubernetes.io/docs/concepts/containers/runtime-class/#runtime-class)了解如何把它跑起来。
- 查看 [RuntimeClass Kubernetes Enhancement Proposal](https://github.com/kubernetes/enhancements/blob/master/keps/sig-node/runtime-class.md) 获取更底层、更细节的设计信息。
- [Sandbox Isolation Level Decision](https://docs.google.com/document/d/1fe7lQUjYKR0cijRmSbH_y0_l3CYPkwtQa5ViywuNo8Q/preview) 记录了最初把 RuntimeClass 做成 Pod 级选择时的思考过程。
- 加入 [SIG-Node 社区](https://github.com/kubernetes/community/tree/master/sig-node)的讨论，一起塑造 RuntimeClass 的未来。

## 总结

- **1.12 的 RuntimeClass 只是一个「名字 → handler」的映射层**，不含节点亲和、不含开销计算、不含能力声明。别指望它能直接解决混部调度，它解决的是「用户怎么表达我要哪个运行时」。
- **handler 的解释权在节点侧**：同一个 `runtimeClassName` 在不同节点上对应什么都不由 Kubernetes 保证。异构集群里要自己用节点标签 + `nodeSelector` 保证 Pod 落到真的装了该运行时的节点上——这也是后续要加 NodeAffinity 的原因。
- **Pod 级粒度是模型约束而非取舍**：强隔离运行时切断了 Pod 内容器共享命名空间的前提，若允许按容器选不同运行时，localhost 通信与卷共享这些 Pod 语义会失效。
- **与 Pod Overhead 是一对**：Kata/gVisor 这类运行时会给每个 Pod 增加固定的内存与 CPU 开销，调度器若按容器 request 计算就会超卖。RuntimeClass 提供「标识」，Pod Overhead 提供「代价」，两者合起来才能算准入控制。
- 一句话：RuntimeClass 是给未来的混部能力预留的插座——1.12 只把插座装上了，还没通电。

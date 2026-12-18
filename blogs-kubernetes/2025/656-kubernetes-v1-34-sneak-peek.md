# Kubernetes v1.34 抢先看

> 原文标题：Kubernetes v1.34 Sneak Peek
> 原文链接：https://kubernetes.io/blog/2025/07/28/kubernetes-v1-34-sneak-peek/
> 发布日期：2025-07-28
> 原文作者：Agustina Barbetta、Alejandro Josue Leon Bellido、Graziano Casto、Melony Qin、Dipesh Rawat

---

## 核心要点

- v1.34 计划于 2025 年 8 月 27 日（周三）发布，本周期**没有任何特性被移除或弃用**，但增强数量相当可观。
- DRA（Dynamic Resource Allocation）核心瞄准 stable，`resource.k8s.io/v1` 将默认可用，配套 `ResourceClaim`、`DeviceClass`、`ResourceClaimTemplate`、`ResourceSlice` 与 Pod 的 `resourceClaims` 字段。
- `kubelet` 凭据提供者支持 ServiceAccount token 拉取镜像（KEP-4412）预计进入 beta 并默认启用，用按 Pod 作用域、自动轮换的短期 token 取代长期 image pull Secret。
- Deployment 新增 `.spec.podReplacementPolicy`（KEP-3973，alpha）：`TerminationStarted` 更快但更耗资源，`TerminationComplete` 更慢但资源可控。
- `kubelet` 与 API server 的 OpenTelemetry 追踪（KEP-2831 / KEP-647）双双瞄准 stable，trace context 会随 CRI 请求传入容器运行时，把控制面到节点的链路串成一条。
- Service 的 `PreferClose` 被弃用，改为 `PreferSameZone` 与 `PreferSameNode`；HPA 支持按单个 HPA 配置 `tolerance`（KEP-4951，beta），打破全局 10% 的粗粒度；`kubectl` 预计支持 KYAML 输出。

## 导读

这是 v1.34 的发布前预览，列了七项作者们最兴奋的增强：DRA 核心转 stable、ServiceAccount token 拉镜像、Deployment Pod 替换策略、kubelet/API server 追踪转 GA、Service 流量分布的新枚举值、KYAML 输出格式，以及 HPA 可配置容忍度。文章本身也强调这些内容反映的是开发中的状态，发布前仍可能变化。适合用来提前规划升级与验证清单，不适合当作最终 API 契约。

---

Kubernetes v1.34 将于 2025 年 8 月底到来。这个版本不包含任何移除或弃用，但塞进了数量惊人的增强。以下是本周期里我们最兴奋的一些特性！

请注意，本文信息反映的是 v1.34 开发的当前状态，发布前仍可能变化。

## Kubernetes v1.34 的重点增强

下面的列表重点介绍了可能包含在 v1.34 发布中的一些值得注意的增强，但它并不是所有计划改动的完整清单。这不是承诺，发布内容仍可能调整。

### DRA 核心瞄准 stable

[Dynamic Resource Allocation](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/)（DRA）提供了一种灵活的方式，用于在 Kubernetes 集群中对 GPU 或自定义硬件这类设备进行分类、申请和使用。

自 v1.30 发布以来，DRA 一直基于**结构化参数**（structured parameters）来申请设备，而这些参数对 Kubernetes 核心是不透明的。相关增强提案 [KEP-4381](https://kep.k8s.io/4381) 的灵感来自存储卷的动态供给。带结构化参数的 DRA 依赖一组支撑性的 API 类型：`resource.k8s.io` 下的 ResourceClaim、DeviceClass、ResourceClaimTemplate 与 ResourceSlice，同时为 Pod 的 `.spec` 扩展了一个新字段 `resourceClaims`。DRA 核心正瞄准在 Kubernetes v1.34 中晋级为 stable。

在 DRA 下，设备驱动与集群管理员定义可供使用的设备类。工作负载可以在设备请求中从某个设备类申请设备。Kubernetes 把匹配的设备分配给具体的 claim，并把相应的 Pod 调度到能访问这些已分配设备的节点上。这个框架带来了用 CEL 做灵活的设备过滤、集中化的设备分类、简化的 Pod 请求等好处。

一旦该特性晋级，`resource.k8s.io/v1` API 将默认可用。

> 💡 **译注**：DRA 凭什么能取代 device plugin？device plugin 模型里，GPU 只是「一个整数」（`nvidia.com/gpu: 1`），调度器无法表达「我要两块通过 NVLink 互联的 A100」这类约束；DRA 把设备变成可被 CEL 过滤、可被结构化描述的资源，把「哪些设备可以用」和「谁申请到了哪块」拆成 `DeviceClass` 与 `ResourceClaim` 两层。风险也随之转移：**厂商驱动的正确性**变成了调度成败的关键，设备驱动出问题会直接表现为 Pod 一直 Pending。

### 用 ServiceAccount token 做镜像拉取认证

`kubelet` 凭据提供者对 [ServiceAccount](https://kubernetes.io/docs/concepts/security/service-accounts/) token 的集成，很可能在 Kubernetes v1.34 中进入 beta 并默认启用。这让 `kubelet` 在从需要认证的镜像仓库拉取容器镜像时，可以使用这些 token。

该支持已以 alpha 形式存在，跟踪于 [KEP-4412](https://kep.k8s.io/4412)。

现有的 alpha 集成允许 `kubelet` 使用短期、自动轮换的 ServiceAccount token（遵循符合 OIDC 的语义）向容器镜像仓库完成认证。每个 token 都限定在一个关联的 Pod 上；这套机制整体上取代了对长期 image pull Secret 的需求。

采用这个新方法能降低安全风险、支持工作负载级身份，并有助于削减运维开销。它让镜像拉取认证更接近现代的身份感知良好实践。

### Deployment 的 Pod 替换策略

对 [Deployment](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) 做一次改动之后，正在终止的 Pod 可能还会存活相当长一段时间，并可能额外消耗资源。作为 [KEP-3973](https://kep.k8s.io/3973) 的一部分，Deployment 将引入 `.spec.podReplacementPolicy` 字段（alpha）。

如果你的集群启用了该特性，你将能在两种策略中选择一种：

`TerminationStarted`
:   老 Pod 一开始终止就创建新 Pod，换来更快的滚动更新，代价是可能更高的资源消耗。

`TerminationComplete`
:   等老 Pod 完全终止后再创建新 Pod，换来更慢的滚动更新，但资源消耗可控。

这个特性让你可以决定在更新或扩缩期间何时创建新 Pod，从而让 Deployment 的行为更可预测。当你在资源紧张的集群中工作，或工作负载的终止期很长时，它会很有帮助。

它预计以 alpha 特性形式提供，可以在 API server 与 kube-controller-manager 中通过 `DeploymentPodReplacementPolicy` 与 `DeploymentReplicaSetTerminatingReplicas` 特性门控启用。

### 面向 `kubelet` 与 API Server 的生产级追踪

为了应对长期存在的难题——只能靠串联互不相关的日志来排查节点级问题——[KEP-2831](https://kep.k8s.io/2831) 为 `kubelet` 提供了深入的、带上下文的洞察。

该特性用厂商中立的 OpenTelemetry 标准对 `kubelet` 的关键操作做了插桩，尤其是它对容器运行时接口（CRI）的 gRPC 调用。它让运维人员可以可视化事件的完整生命周期（例如一次 Pod 启动），从而精确定位延迟与错误的来源。它最强大的地方是 trace context 的传播：`kubelet` 会把 trace ID 随请求传给容器运行时，使运行时能够关联上自己的 span。

这项努力由一项并行的增强作为补充——[KEP-647](https://kep.k8s.io/647)，它把同样的追踪能力带到了 Kubernetes API server。两项增强合起来，提供了更统一、端到端的事件视图，简化了从控制面一直定位到节点上延迟与错误的过程。这些特性走过了 Kubernetes 官方的发布流程。[KEP-2831](https://kep.k8s.io/2831) 在 v1.25 作为 alpha 引入，而 [KEP-647](https://kep.k8s.io/647) 在 v1.22 首次以 alpha 出现。两项增强在 v1.27 版本中一起晋级为 beta。展望未来，kubelet 追踪（[KEP-2831](https://kep.k8s.io/2831)）与 API server 追踪（[KEP-647](https://kep.k8s.io/647)）现在正瞄准在即将到来的 v1.34 中晋级为 stable。

### Service 的 `PreferSameZone` 与 `PreferSameNode` 流量分布

Kubernetes [Service](https://kubernetes.io/docs/concepts/services-networking/service/) 中的 `spec.trafficDistribution` 字段，让用户可以表达流量应如何路由到 Service 端点的偏好。

[KEP-3015](https://kep.k8s.io/3015) 弃用了 `PreferClose`，并引入两个新值：`PreferSameZone` 与 `PreferSameNode`。`PreferSameZone` 等价于当前的 `PreferClose`。`PreferSameNode` 则优先把流量发给与客户端在同一节点上的端点。

该特性在 v1.33 中引入，位于 `PreferSameTrafficDistribution` 特性门控之后。它正瞄准在 v1.34 中晋级为 beta，特性门控默认启用。

### 支持 KYAML：YAML 的 Kubernetes 方言

KYAML 的目标是成为更安全、歧义更少的 YAML 子集，并且是专门为 Kubernetes 设计的。无论你使用哪个版本的 Kubernetes，你都可以用 KYAML 编写 manifest 和/或 Helm chart。你可以编写 KYAML 并把它作为**任何**版本 `kubectl` 的输入，因为所有 KYAML 文件同时都是合法的 YAML。在 kubectl v1.34 中，我们预期你还能向 `kubectl` 请求 KYAML 输出（例如 `kubectl get -o kyaml …`）。如果你愿意，仍然可以请求 JSON 或 YAML 格式的输出。

KYAML 针对 YAML 与 JSON 各自的具体痛点做了处理。YAML 对空白敏感，需要小心处理缩进与嵌套；而它可选的字符串加引号机制可能导致意料之外的类型强制转换（例如 [「挪威 bug」](https://hitchdev.com/strictyaml/why/implicit-typing-removed/)）。同时，JSON 不支持注释，并且对尾随逗号与键必须加引号有严格要求。

[KEP-5295](https://kep.k8s.io/5295) 引入了 KYAML，它试图通过以下方式解决最突出的问题：

- 值字符串一律使用双引号
- 键不加引号，除非存在潜在歧义
- 映射（关联数组）一律使用 `{}`
- 列表一律使用 `[]`

这听起来很像 JSON，因为它确实像！但与 JSON 不同，KYAML 支持注释、允许尾随逗号，且不要求键加引号。

我们希望看到 KYAML 作为 `kubectl` v1.34 的新输出格式引入。与所有这些特性一样，没有任何改动是 100% 确认的；请持续关注。

作为一种格式，KYAML 现在是、将来也仍然是 **YAML 的严格子集**，这保证了任何合规的 YAML 解析器都能解析 KYAML 文档。Kubernetes 不要求你专门以 KYAML 格式提供输入，我们也没有改变这一点的计划。

> 💡 **译注**：为什么要造一个「像 JSON 的 YAML」？真实事故大多不是语法错误，而是**类型猜测**：`version: 1.10` 被解析成浮点数 `1.1`、`country: NO` 变成布尔 `false`，这些都是 YAML 1.1 隐式类型的副作用。KYAML 的取舍是「牺牲少打字，换确定性」——值一律加引号，键和结构符号保留人类可读性。注意它只是 `kubectl` 的**输出**选项，不改变 API 接受 `application/yaml` 这一事实，因此不会引入新的服务端格式。

### 用 HPA 可配置容忍度实现更细粒度的自动扩缩控制

[KEP-4951](https://kep.k8s.io/4951) 引入了一个新特性，允许用户按单个 HPA 配置自动扩缩容忍度，从而覆盖集群级默认的 10% 容忍度——对于多样化的工作负载而言，这个默认值往往过于粗粒度。该增强为 HPA 的 `spec.behavior.scaleUp` 与 `spec.behavior.scaleDown` 段增加了一个可选的 `tolerance` 字段，使扩容与缩容可以使用不同的容忍度值。这一点尤其有价值，因为面对流量高峰时，扩容的响应速度通常比缩容速度更关键。

该特性在 Kubernetes v1.33 中作为 alpha 发布，位于 `HPAConfigurableTolerance` 特性门控之后，预计在 v1.34 晋级为 beta。这项改进有助于解决大型 Deployment 的扩缩难题：在缩容场景下，10% 的容忍度可能意味着放任数百个无用的 Pod 继续运行。采用这个更灵活的新方法，可以为工作负载分别优化「灵敏」与「保守」两种扩缩行为。

## 想了解更多？

新特性与弃用信息也会在 Kubernetes 发布说明中公布。我们会在 [Kubernetes v1.34](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.34.md) 的 CHANGELOG 中正式公布有哪些新内容。

Kubernetes v1.34 计划于 **2025 年 8 月 27 日（周三）** 发布。敬请关注后续更新！

## 参与进来

参与 Kubernetes 最简单的方式，是加入与你兴趣相符的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）之一。有什么想向 Kubernetes 社区广播的？在我们的每周[社区会议](https://github.com/kubernetes/community/tree/master/communication)以及下面的渠道分享你的声音。感谢你一直以来的反馈与支持。

- 在 Bluesky 上关注 [@kubernetes.io](https://bsky.app/profile/kubernetes.io) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 上加入社区讨论
- 在 [Slack](http://slack.k8s.io/) 上加入社区
- 在 [Server Fault](https://serverfault.com/questions/tagged/kubernetes) 或 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)
- 在[博客](https://kubernetes.io/blog/)上了解更多 Kubernetes 正在发生的事情
- 进一步了解 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)

---

## 总结

- **这一版的关键词是「毕业」而不是「新增」。** DRA、kubelet 追踪、API server 追踪、HPA 可配置容忍度都是已有 KEP 走到 GA/beta，这意味着它们大多已在 alpha/beta 中存在了一到三个版本，升级风险主要是行为默认值变化。
- **DRA 转 stable 是影响面最大的一项。** `resource.k8s.io/v1` 默认可用后，`DeviceClass`/`ResourceClaim` 从可选实验变成一等 API，GPU 调度与设备共享的写法会随之稳定；但驱动侧（厂商 device driver）必须同步跟上。
- **安全侧的两条线都指向「去掉长期凭据」。** ServiceAccount token 拉镜像取代长期 image pull Secret，本质是把凭据生命周期缩到 Pod 生命周期、并按 Pod 限权。
- **可观测性终于能跨组件串起来。** kubelet 把 trace ID 传给 CRI，运行时可以接着记自己的 span，于是「Pod 启动慢」可以从 API server 一路追到容器运行时。
- **KYAML 只影响输出，不影响输入。** 它是 YAML 的严格子集，任何 YAML 解析器都能读；`-o kyaml` 是给你看和写 manifest 用的，不会改变集群接受什么。
- **发布前请以降级心态阅读。** 文中反复强调「可能变化」，实际 GA/beta 名单与门控名称请以发布当天的 CHANGELOG 与文档为准。

一句话概括：v1.34 是一个「把实验性能力收口成稳定接口」的版本，重点在 DRA 与追踪，而不是又抛出新的概念。

# Kubernetes rightsizing：省钱的同时提升性能

> 原文标题：Kubernetes rightsizing: save money and improve performance
> 原文链接：https://www.cncf.io/blog/2023/12/28/kubernetes-rightsizing-save-money-and-improve-performance/
> 发布日期：2023-12-28
> 原文作者：Andy Suderman

---

## 核心要点

- rightsizing 要同时回答「给多少」和「给谁」：过量配置烧钱，配置不足则表现为响应变慢、错误变多，极端情况直接故障。
- Gartner 预测到 2027 年超过 **70%** 的企业会使用行业云平台（作者把它理解为内部开发者平台），而 2023 年这个比例还不到 **15%**——这意味着未来几年容器与 Kubernetes 的采用会快速增长。
- 判断依据来自五类数据：资源用量指标、工作负载需求、集群容量、流量模式，以及成本/SLA/风险容忍度。
- 推荐的工具链是 Goldilocks + Metrics Server + Prometheus + Grafana + Cluster Autoscaler + Kube-State-Metrics。
- Goldilocks 的做法很具体：在命名空间里为每个工作负载创建 VPA（recommendation 模式），再查询 VPA 给出的 request 建议。
- 三条落地原则：从小处开始、持续迭代、先非生产环境压测再上生产；Polaris 用策略引擎把「必须配置 request/limit」变成可校验的规范。

## 导读

这篇文章讨论的是 Kubernetes 成本治理里最基础也最容易做错的一件事：容器该申请多少 CPU 和内存。作者的立场很明确——rightsizing 不是「把数字调小省钱」，而是在成本与稳定性之间找到每个工作负载的真实需求点。文章先解释为什么这件事在 2023 年之后会更紧迫（云原生采用率将快速上升），再列出做决策需要哪些数据、有哪些开源工具可以采集，最后给出一套可执行的起步方法：用 Goldilocks 找几个明显超配/欠配的工作负载，改、测试、观察，如此循环。

---

Kubernetes rightsizing 是指你用来确保 Kubernetes 集群拥有合适数量的资源、以便高效运行工作负载的那套流程。K8s rightsizing 涵盖 CPU、内存与存储，把这件事做对很重要。运行 Kubernetes 可能很贵，所以你必须确认自己没有过度配置资源（那是在浪费钱）。反过来，如果 K8s 集群资源不足，工作负载就会受罪，表现为更长的响应时间和更多错误；它甚至可能导致应用与服务故障停机，这不会让你的最终用户高兴。

Gartner 预测，到 2027 年，超过 [70% 的企业会使用行业云平台（ICP）](https://www.gartner.com/en/newsroom/press-releases/2023-10-16-gartner-identifies-the-top-10-strategic-technology-trends-for-2024)来加速其业务举措（我们通常称之为内部开发者平台）。2023 年这个比例还不到 15%，因此在未来几年，包括容器与 Kubernetes 在内的云原生技术的采用会非常迅速地增长。现在就该搞懂 Kubernetes rightsizing，而不是等到已经过度配置、超支之后。

## 如何把 Kubernetes rightsizing 做对

要把 [Kubernetes rightsizing](https://www.fairwinds.com/rightsize-kubernetes) 做对，你需要理解几个关键点：

- **工作负载**：你在 Kubernetes 上跑哪些工作负载？它们的资源需求是什么？性能和可靠性要求是什么？
- **Kubernetes 自动伸缩**：你的集群是否在按需扩容？有哪些资源可用？
- **监控与日志**：你如何[监控和记录](https://www.fairwinds.com/blog/building-a-kubernetes-platform-what-you-need-to-monitor-and-why) Kubernetes 集群与工作负载？这些数据对于帮你识别 rightsizing 机会至关重要。

要真正理解你的工作负载，你需要正确的数据。理想情况下，应在合适的时间跨度内采集指标，以便做出有依据的决策。以下是你需要的一部分数据：

### 资源用量指标

- CPU 用量
- 内存用量
- 存储用量
- 网络用量
- Pod 重启次数

### 工作负载需求

- 最小资源需求（CPU、内存、存储）
- 最大资源需求（CPU、内存、存储）
- 启动时间
- 运行时特征
- 依赖关系

### 集群容量

- 节点类型与能力
- 自动伸缩的最小值与最大值

### 流量模式

- 峰值流量
- 平均流量
- 流量尖峰
- 流量在节点与工作负载之间的分布

### 其他数据

- 运行集群的成本
- 工作负载的 SLA
- 风险容忍度

你可以用各种工具采集这些信息，下面这几个能帮上忙：

- [Goldilocks](https://www.fairwinds.com/goldilocks)（一个开源工具，帮你找到设置 resource request 与 limit 的起点）
- [Kubernetes Metrics Server](https://kubernetes-sigs.github.io/metrics-server/)（为 Kubernetes metrics API 提供容器资源指标）
- [Prometheus](https://prometheus.io/)（开源监控与告警工具包）
- [Grafana](https://grafana.com/)（开源分析与交互式可视化）
- [Cluster Autoscaler](https://github.com/kubernetes/autoscaler)（按你的需求自动调整集群中 Kubernetes 节点的数量）
- [Kube-State-Metrics](https://github.com/kubernetes/kube-state-metrics)（一个生成并暴露集群级指标的 agent）

> 💡 **译注**：为什么 `requests` 和 `limits` 必须分开看？`requests` 是调度器的记账依据，它决定 pod 能否被放到某个节点上，同时也决定了 pod 的 QoS 等级（Guaranteed / Burstable / BestEffort），进而影响节点内存紧张时谁先被驱逐；`limits` 则是运行时的硬顶，CPU 超了被 cgroup 限流（表现为延迟升高），内存超了会被 OOMKill。所以「rightsize」不是把两个数字一起调小，而是要分别回答「调度时该预留多少」和「运行时允许冲到多少」。

## 识别 rightsizing 机会

云支出对许多组织来说是一项显著成本，因此确保资源被尽可能高效地分配是合理的。然而，要拿到做出有依据决策所需的全部数据仍然很困难。在这个粒度上获得对 Kubernetes 环境的可见性通常是真正的挑战，尤其当你涉及多个团队、多个集群、多个云的时候。这就是我们做 [Goldilocks](https://goldilocks.docs.fairwinds.com/) 的原因。它提供一个 dashboard：以 recommendation 模式使用 Kubernetes [vertical-pod-autoscaler](https://github.com/kubernetes/autoscaler/tree/master/vertical-pod-autoscaler)，通过为命名空间中的每个工作负载创建 VPA，再查询这些 VPA 获取信息，从而为你的每个应用给出 resource request 的建议。

[resource request 与 limit](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) 让你可以指定工作负载能申请的资源最小值与最大值，这有助于你避免过度配置，同时确保工作负载拥有高效运行所需的资源。你还应当持续使用监控工具跟踪资源用量随时间的变化，从而找出过度配置或配置不足的工作负载。把它与集群自动伸缩结合起来，按需自动扩容或缩容 Kubernetes 集群，这样你只在需要时使用资源。

## 开始做 Kubernetes rightsizing

有一点需要注意——Goldilocks 通常是设置 resource request 与 limit 的好起点，但每个环境都不一样，你仍然**一定**需要针对自己的具体用例对应用做微调。以下是如何起步：

- **从小处开始。** 不要试图一次就把整个 Kubernetes 环境里的每个应用或服务都 rightsize。先用 Goldilocks 找出几个过度配置或配置不足的工作负载，按建议把它们 rightsize 之后，先对它们做微调，再处理下一批。
- **保持迭代。** Rightsizing 不是一次性的过程。你的工作负载和集群会变化，随着变化，你需要重新审视之前的 rightsizing 决策。监控你的资源用量，按需调整 resource limit 与 request。
- **做测试。** 确保在把改动推到生产之前，先在非生产环境里充分测试。在非生产环境做负载测试，也能帮你在上线前就把规格调对。

下图是这套方法的形状：它是一个闭环，而不是一条流水线。

{{< figure src="/images/posts/cncf/655-kubernetes-rightsizing-save-money-and-improve-performance/01-rightsize-loop.svg"
    caption="rightsizing 的迭代闭环：采集用量 → 识别超配/欠配 → 调整 request 与 limit → 监控验证，然后回到第一步，因为负载与集群一直在变。" >}}

## 自动化策略管理与 Kubernetes rightsizing

因为 rightsizing 对 Kubernetes 基础设施如此重要，为所有容器配置 resource request 与 limit 被视为最佳实践。[Polaris](https://www.fairwinds.com/polaris) 是一个开源策略引擎，帮助你校验并修复 Kubernetes 部署，确保配置最佳实践被遵循。否则，有人部署一个在可靠性、成本效率与安全性上都不符合最佳实践的应用实在太容易了。

自动化策略管理方案可以分析你的工作负载与集群数据，找出过度配置或配置不足的工作负载。把识别 rightsizing 机会的过程自动化，能帮你节省时间与资源。当工作负载过度配置时，Kubernetes 可能会扩得比实际需要更多；而配置不足的工作负载则会内存耗尽或受 CPU 限制（导致性能退化、错误增加、吞吐下降或故障）。你还可以持续监控资源用量，并按要求调整 rightsizing 策略。这能帮助你的 Kubernetes 工作负载即使在变化之中也持续保持合适的规格。

## 用 rightsizing 省钱并提升性能

Kubernetes 的计算成本可能相当可观，对于那些把多个集群部署到生产环境的组织尤其如此。[Rightsizing](https://www.fairwinds.com/kubernetes-cost-optimization) 能通过确保每个工作负载只拿到它需要的资源（而不是更多）来降低这些成本。Rightsizing 也能通过确保每个工作负载拥有高效运行所需的资源来提升性能，让你的应用与服务顺畅运转。

---

## 总结

- **rightsizing 的目标不是「小」，而是「准」**：既包括把超配的降下来，也包括把欠配的补上去。只降不升，最终会以响应时间、错误率和故障的形式把钱省回来。
- **数据比直觉可靠**：资源用量、工作负载需求、集群容量、流量模式、成本/SLA/风险——缺了流量模式，你会把周期性尖峰误判成超配。
- **工具链的分工要清楚**：Metrics Server 供数、Prometheus 存数、Grafana 看数、Goldilocks（基于 VPA recommendation）给建议、Cluster Autoscaler 调节点数、Kube-State-Metrics 补集群对象状态。
- **落地节奏**：先挑几个明显异常的工作负载，改完在非生产环境压测，再上生产并持续观察；把「必须设置 request/limit」交给 Polaris 这类策略引擎守住下限。
- **最容易踩的坑**：把 Goldilocks 的建议值直接抄进生产。它是起点而非答案——副本数、HPA 行为、节点机型、JVM/运行时堆设置都会让同一份建议在不同环境里表现不同。

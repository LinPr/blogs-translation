# Kubernetes 监控指南：容器时代要重新想清楚的四层监控

> 原文标题：Kubernetes: a monitoring guide
> 原文链接：https://kubernetes.io/blog/2017/05/kubernetes-monitoring-guide/
> 发布日期：2017-05-19
> 原文作者：Jean-Mathieu Saponaro（Datadog）

---

## 核心要点

- 监控对象从传统的 2 层（应用 + 宿主机）变成 4 层：应用、容器、Kubernetes 自身、宿主机，采集面翻了一倍。
- 标签（label）成为唯一的交互面：Pod 和容器都由 Kubernetes 调度，所有指标与事件只能靠 label 切片，label 体系设计错了，后面全错。
- 应用一直在动：调度策略决定 Pod 落在哪，监控工具必须内置服务发现，否则采集目标一漂移就断档。
- 联邦能力意味着指标要在多个数据中心、甚至不同云厂商之间采集并聚合，不能假设只有一个采集边界。
- 必看指标四类：Running Pod 及其 Deployment、CPU/内存/磁盘 I/O 等资源指标、容器原生指标、需要服务发现才能拿到的应用指标。
- 这些指标都要用 Kubernetes label 聚合，并与 Kubernetes 与容器技术产生的事件做关联，才具备排障价值。

## 导读

这篇是 Datadog 在 Kubernetes 博客上的一篇客座文章，本质是三篇系列长文的导读与摘要。它要回答的问题是：为什么把应用搬到 Kubernetes 之后，原来那套主机监控思路就不够用了。作者把原因归结为四点——监控层次从 2 层变 4 层、标签成为唯一抓手、应用位置不断变化、集群可能横跨多个数据中心。随后给出应当重点采集的四类指标，以及「用 Heapster 自己拼」与「用集成式监控工具」两条采集路线。读完你能拿到一份 2017 年的 Kubernetes 监控检查清单，也能理解为什么服务发现在容器监控里从「加分项」变成了「必需品」。

---

容器技术正在席卷整个基础设施世界。容器确实解决或简化了基础设施管理流程，但它们也在编排层面引入了相当大的复杂度。这正是 Kubernetes 出手相救的地方。就像指挥家指挥一支管弦乐队，[Kubernetes](https://kubernetes.io/docs/concepts/overview/what-is-kubernetes/) 统管我们这一整组容器——自动启动、停止、创建、销毁它们，让应用始终顺畅运行。

Kubernetes 通过引入 [pod](https://kubernetes.io/docs/concepts/workloads/pods/pod/) 和 [service](https://kubernetes.io/docs/concepts/services-networking/service/) 这样的抽象层级，让容器化基础设施的管理容易得多。我们不再需要操心应用跑在哪、资源够不够用。但这并不改变一个事实：为了保证良好性能，我们仍然必须监控应用、跑应用的容器，以及 Kubernetes 本身。

**重新思考 Kubernetes 时代的监控**

就像容器彻底改变了我们对「在虚拟机上跑服务」的理解，Kubernetes 也改变了我们与容器打交道的方式。好消息是，只要监控到位，Kubernetes 自带的抽象层级就能给你一份完整的基础设施视图——即便容器和应用一直在移动。但 Kubernetes 监控要求我们重新思考和调整策略，因为它在几个方面都与监控传统主机（虚拟机或物理机）不同。

**标签与 label 变得至关重要**
当容器及其编排完全交给 Kubernetes 管理之后，label 就成了我们与 Pod、容器交互的唯一方式。正因如此，label 对监控来说极其关键：所有指标和事件都会按基础设施各层的 [label](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/) 被切片、被切分。用一套有逻辑、易理解的 schema 来定义 label 是必须的，这样你的指标才能尽可能有用。

**需要监控的组件变多了**

[](https://lh5.googleusercontent.com/tN8tzKcXWAFWF0TD9u9UkTFJakHsrdjtRx56WiF75UYwMKu8teFyr6LpLGjpuOWSr52M-l3do5r3a6VWi6VwhRWuaquCpGty8ksI585D9YuCL3t7DAcItJUwW6mlrM2jUw_jVq6A)

在以主机为中心的传统基础设施里，我们习惯了只监控两层：应用，以及跑应用的宿主机。现在容器夹在中间，Kubernetes 自身也需要被监控，于是有了四种不同的组件需要监控并采集指标。

> 💡 **译注**：这四层的关系不是并列而是层层包裹——应用跑在容器里，容器被 Pod 调度到节点上，节点由 Kubernetes 控制面管理。出问题时，同一现象可能在不同层有不同表现（比如「接口变慢」可能是应用线程池满、容器被 CPU 限流、节点磁盘 I/O 打满，或 kubelet 驱逐 Pod）。分四层采集的意义就在于：把「哪一层先坏」这件事变成可以逐层下钻排除的问题。

下图是这四层的包裹关系，以及每层各自能回答的问题：

![Kubernetes 监控的四个对象层：自上而下是「跑在」的包裹关系——应用跑在容器里，容器被调度到节点上，节点由 Kubernetes 控制面管理；排障时自下而上逐层排除。](/images/posts/kubernetes/156-kubernetes-monitoring-guide/01-four-layers.svg)

**应用一直在移动**
Kubernetes 依据调度策略动态调度应用，所以你不会总知道应用跑在哪。但它们依然需要被监控。这就是为什么必须选用带服务发现能力的监控系统或工具：它会自动跟随移动的容器调整指标采集，让应用在不停机的情况下被持续监控。

**为分布式集群做好准备**

Kubernetes 具备[这种能力](https://kubernetes.io/docs/tasks/federation/federation-service-discovery/#hybrid-cloud-capabilities)：把容器化应用分布到多个数据中心，甚至可能分布到不同的云厂商。这意味着指标必须在这些不同来源之间被采集并聚合。

关于 Kubernetes 固有的这些新监控挑战，以及如何应对它们，我们最近发布了一份[深入的 Kubernetes 监控指南](https://www.datadoghq.com/blog/monitoring-kubernetes-era/)。该系列的第一部分讲如何把监控策略调整到 Kubernetes 时代。

**要监控哪些指标**

无论你用的是 [Heapster](https://github.com/kubernetes/heapster) 的数据，还是与 Kubernetes 及其各类 API 集成的监控工具，有几类关键指标需要被密切关注：

- **正在运行的 Pod** 及其 **Deployment**
- **CPU、内存使用率、磁盘 I/O** 等常规**资源指标**
- **容器原生的[指标](https://www.datadoghq.com/blog/monitoring-kubernetes-performance-metrics/)**
- **应用指标**——这类指标必须有监控工具的服务发现能力才能拿到

所有这些指标都应当用 Kubernetes 的 label 聚合，并与 Kubernetes 和容器技术产生的事件做关联。

我们这套 Kubernetes 监控系列的第二篇（[Part 2](https://www.datadoghq.com/blog/monitoring-kubernetes-performance-metrics/)）会带你梳理需要采集和跟踪的全部数据。

**如何采集这些指标**

无论你是想用 Heapster、一个存储后端加一个绘图层来拼出这些关键性能指标，还是想用监控工具与基础设施的各个组件集成，第三篇关于 Kubernetes 指标采集的 [Part 3](https://www.datadoghq.com/blog/monitoring-kubernetes-with-datadog/) 都覆盖了这些内容。

**解缆起航！**

使用 Kubernetes 会大幅简化容器管理。但它要求我们在多个方面重新思考监控策略，并确保来自各组件的关键指标都被正确采集、聚合和跟踪。希望我们的监控指南能帮你有效地监控 Kubernetes 集群。非常欢迎你提出[反馈与建议](https://github.com/DataDog/the-monitor)。

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 加入面向布道者的社区门户 [K8sPort](http://k8sport.org/)
- 关注 Twitter [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目

---

## 总结

- 这篇文章的定位是「导读」而不是「教程」：它给出的是为什么需要换监控思路，以及该采哪些指标，具体到怎么采分布在三篇系列长文里。
- 「四层」这个框架是全文最有复用价值的部分：它解释了为什么容器监控的采集量比主机监控大一个量级，也解释了为什么排障必须能跨层关联。
- label 与事件关联被作者反复强调，实际含义是：指标告诉你「坏了」，label 与事件的关联才能告诉你「因为哪次发布、哪个节点、哪个租户」。
- 服务发现从「锦上添花」变成「前提条件」，这是容器化带来最直接的工具选型约束——采集目标由静态 IP 列表变成了动态查询。
- 2017 年的技术栈（Heapster、kubelet 内置 cAdvisor、federation）今天大多已被 metrics-server、Prometheus/kube-state-metrics 与多集群方案取代，但「按层采集、按 label 聚合」的方法论没有变。

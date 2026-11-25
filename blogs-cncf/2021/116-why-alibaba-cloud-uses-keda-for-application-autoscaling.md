# 为什么阿里云选择 KEDA 做应用弹性伸缩

> 原文标题：Why Alibaba Cloud uses KEDA for application autoscaling
> 原文链接：https://www.cncf.io/blog/2021/03/30/why-alibaba-cloud-uses-keda-for-application-autoscaling/
> 发布日期：2021-03-30
> 原文作者：Yan Xun、Andy Shi、Tom Kerkhove

---

## 核心要点

- EDAS 早期只用 upstream HPA 按 CPU/内存伸缩，撞上三堵墙：**应用级细粒度指标**（RT、QPS）支持不足、**不支持 scale-to-zero**、**不支持定时伸缩**。
- KEDA 不重复造轮子：它自己创建 HPA，并用自带的 metrics adapter 顶替集群里唯一可用的 metrics server，从而绕过「一个集群只能有一个 metrics server」的限制。
- EDAS 给 KEDA 加了 **ARMS Scaler**，并修了三处问题：多 Trigger 取值改为求和、HPA 名称截断到 63 字符、Trigger 可以禁用（v1 里禁不了，生产上会出事）。
- 2020 年初 EDAS 用 **OAM** 重写应用模型（落地为 KubeVela），弹性伸缩被抽象成可插拔的 autoscaling trait；KEDA 单一职责的设计正好能塞进这个 trait。
- 选型标准只有三条：原子能力、指标可插拔、开箱即用的 scale-to-zero——KEDA 三条全中。
- 下一步是让 KEDA trait 由 AIOps 驱动，用应用 QoS 与数据库指标做智能伸缩决策。

## 导读

这篇是阿里云 EDAS 团队与 KEDA maintainer 合写的选型复盘，回答一个具体问题：HPA 已经能扩缩容了，为什么还要引入 KEDA？答案不在「KEDA 功能更多」，而在 HPA 的三个结构性缺口——指标只能来自集群内唯一的 metrics server、没有缩到零、没有定时策略。文章把 EDAS 在 KEDA v1 上踩的坑（多 Trigger 求和、名称超 63 字符、Trigger 无法禁用）逐条列了出来，这些细节对准备自建事件驱动伸缩的人最有用。读完你能判断自己的负载该不该用 KEDA、以及接入时哪些地方必须打补丁。

---

在 Kubernetes 里做伸缩时，脑子里会冒出好几个方向；如果你刚接触 Kubernetes，这种复杂度可能会让人有点招架不住。

这篇博客会简要说明需要考虑的几个方面、KEDA 如何让应用自动伸缩变简单，以及为什么阿里云的[企业级分布式应用服务 EDAS](https://www.alibabacloud.com/product/edas) 全面标准化在 KEDA 上。

## Kubernetes 伸缩入门

管理 Kubernetes 集群与应用时，需要仔细盯住几类东西：

- **集群容量** —— 我们还有足够资源跑下工作负载吗？
- **应用负载** —— 应用拿到的资源够用吗？它跟得上待处理的工作吗（比如队列深度）？

要自动化这件事，通常会配置告警来收到通知，甚至直接用自动伸缩。Kubernetes 是个很好的平台，开箱就帮你做了这些。

**伸缩集群**可以简单地用 [Cluster Autoscaler](https://github.com/kubernetes/autoscaler/tree/master/cluster-autoscaler) 组件完成：它监控集群里因资源不足而无法被调度的 Pod，据此增删节点。

由于 Cluster Autoscaler 只在 Pod 已经调度不上去时才介入，你的工作负载可能会有一段「没跑起来」的时间空窗。

CNCF sandbox 项目 **Virtual Kubelet** 在这里帮助很大：它允许你给 Kubernetes 集群加一个「虚拟节点」，Pod 可以调度到上面。

借此，平台提供方（比如阿里云、Azure、HashiCorp 以及[其它厂商](https://github.com/virtual-kubelet/virtual-kubelet#providers)）可以**把待调度的 Pod 溢出到集群之外，直到集群腾出所需容量**，从而缓解上述空窗。

除了伸缩集群，Kubernetes 也让你能方便地**伸缩应用**：

- Horizontal Pod Autoscaler（[HPA](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)）通过增删副本让你扩缩容；
- Vertical Pod Autoscaler（[VPA](https://github.com/kubernetes/autoscaler/tree/master/vertical-pod-autoscaler)）通过增删 Pod 的 CPU / 内存让你升配降配。

这些组合起来，是一个很好的伸缩起点。

## Horizontal Pod Autoscaler（HPA）的局限

HPA 是个不错的起点，但它主要关注 Pod 自身的指标，也就是让你按 CPU 和内存伸缩。话虽如此，你完全可以配置它该怎么伸缩，这让它相当强大。

对某些工作负载来说这已经理想了，但你通常想按别处产生的指标来伸缩，比如 Prometheus、Kafka、云厂商或者其它事件源。

借助 external metrics 支持，用户可以安装 metric adapter，把外部服务的各种指标暴露出来，通过 metric server 供自动伸缩使用。

不过有一个前提：**一个集群里只能运行一个 metric server**，这意味着你得选定自定义指标从哪来。

你可以用 Prometheus，再借助 Promitor 这类工具把其它来源的指标汇进来，当作伸缩的单一数据源；但这需要大量管道与额外工作。

一定有更简单的办法……有的，用 Kubernetes Event-Driven Autoscaling（KEDA）！

## 什么是 Kubernetes Event-Driven Autoscaling（KEDA）？

Kubernetes Event-Driven Autoscaling（KEDA）是一个单一职责的事件驱动伸缩器，可以很容易地加到现有 Kubernetes 集群里，为应用做伸缩。

它的目标是让应用自动伸缩简单到极致，并通过支持 scale-to-zero 来优化成本。

KEDA 把伸缩所需的基础设施全都接过去替你管理，让你能按 30 多种系统伸缩，或者用自己写的 scaler 扩展。

用户只需要创建一个 ScaledObject 或 ScaledJob，声明「伸缩什么」和「用什么 trigger」；剩下的交给 KEDA。

而且你几乎什么都能伸缩——哪怕是别的工具定义的 CRD，只要它实现了 `/scale` 子资源即可。

那么 KEDA 是在重复造轮子吗？并不是。它扩展 Kubernetes 的方式是在底层使用 HPA，而这些 HPA 消费的是 KEDA 自己的 metrics adapter 提供的 external metrics——那个 adapter 会替换掉其它所有 adapter。

去年 KEDA 以 CNCF Sandbox 项目身份加入 CNCF，并计划在今年晚些时候提议晋级 Incubation。

下图是这条伸缩链路的关键一环：

{{< figure src="/images/posts/cncf/116-why-alibaba-cloud-uses-keda-for-application-autoscaling/01-keda-chain.svg"
    caption="KEDA 只负责把外部事件转成 external metrics 并创建 HPA，真正的副本数计算仍由 HPA 完成。" >}}

> 💡 **译注**：为什么 KEDA 要复用 HPA 而不是自己写一个伸缩控制器？因为 HPA 已经是 `kube-controller-manager` 里跑了很多年的控制循环，扩缩容速率限制、Pod 就绪判定、`status` 上报这些行为都被生态（kubectl、监控、运维手册）依赖了。KEDA 若另起一套，集群里就会出现两种语义不同的伸缩行为。复用 HPA 后，KEDA 的额外工作只剩两件：把事件源抽象成 trigger，把指标通过 metrics adapter 暴露出去——这也是它能替换掉集群里唯一 metrics server 的资本。

## 介绍阿里基于 OAM/KubeVela 与 KEDA 的实践

作为阿里云上主要的企业级 PaaS 产品，[企业级分布式应用服务 EDAS](https://www.alibabacloud.com/product/edas) 多年来在公有云上以超大规模服务了无数开发者。从架构上看，EDAS 建立在 [KubeVela 项目](https://kubevela.io/)之上，整体架构大致如下。

在生产环境中，EDAS 集成了阿里云 ARMS 监控服务，为应用提供监控与细粒度指标。EDAS 团队给 KEDA 项目加了一个 ARMS Scaler 来做自动伸缩。他们还加了若干特性、修了一些 bug（基于 KEDA v1 版本），包括：

- 存在多个 Trigger 时，取值应当**求和**，而不是各自保留为独立的值。
- 创建 KEDA 的 HPA 时，名称长度限制在 **63 个字符**以内，避免触发 DNS 相关的报错。
- Trigger 无法被禁用，这在生产上可能带来麻烦。

EDAS 团队正在积极把这些修复推回 KEDA 上游，其中一些已经进入 V2 版本。

> 💡 **译注**：63 字符不是随手定的数字，而是 DNS label 的长度上限。KEDA 用 ScaledObject 的名字派生 HPA 名，超长时生成的 Service / 对象名会被 kube-apiserver 或 DNS 拒绝；而在超长应用名很常见的企业 PaaS 里，这个报错会直接卡住伸缩对象创建，所以必须主动截断。

## 为什么阿里云把 KEDA 标准化为应用伸缩器

在自动伸缩能力上，EDAS 最初用的是 upstream HPA，指标只有 CPU 和 Memory 两个。但随着用户规模增长、需求多样化，EDAS 团队很快发现了 upstream HPA 的局限：

1. **对自定义指标、尤其是应用级细粒度指标支持有限**。upstream HPA 关注容器级指标（CPU、Memory），对应用来说太粗；能反映应用负载的指标如 RT、QPS 并不开箱支持。是的，HPA 可以扩展，但这个能力在应用级指标上很有限。EDAS 团队在引入细粒度应用指标时，常常被迫 fork 代码。
2. **不支持 scale-to-zero**。很多用户希望在微服务无人调用时缩到零，这个需求并不限于 FaaS/Serverless 负载——它对所有用户都能省钱省资源。目前 upstream HPA 不支持。
3. **不支持定时伸缩**。EDAS 用户另一个强需求是定时伸缩，upstream HPA 同样没有，EDAS 团队需要另找不带厂商锁定的替代方案。

基于这些需求，EDAS 团队开始规划新版 EDAS 自动伸缩能力。与此同时，EDAS 在 2020 年初引入 OAM，对底层核心组件做了一次重构。OAM 为 EDAS 提供了标准化、可插拔的应用定义，替代其自研的 Kubernetes Application CRD；这个模型的可扩展性让 EDAS 能轻松对接 Kubernetes 社区的任何新能力。在这一背景下，EDAS 团队把「为 EDAS 新增自动伸缩特性」与「为 OAM 的 autoscaling trait 寻找标准实现」这两件事合到了一起。

基于这些用例，EDAS 团队总结出三条标准：

1. 自动伸缩能力应当以简单的原子能力呈现，不绑定任何复杂方案。
2. 指标必须可插拔，这样 EDAS 团队可以自定义、并在其上构建各种需求。
3. 必须开箱支持 scale-to-zero。

经过详细评估，EDAS 团队选定了 KEDA——它由 Microsoft 与 Red Hat 开源并已捐赠给 CNCF。KEDA 自带若干有用的 scaler，开箱支持 scale-to-zero，为应用提供细粒度自动伸缩；它有 Scaler 与 Metrics adapter 的概念，在提供统一 API 层的同时实现了强大的插件架构。最重要的是，KEDA 的设计只聚焦自动伸缩，因此能轻松作为 OAM trait 集成。总体而言，KEDA 很适合 EDAS。

## 展望

下一步，阿里正在积极让 KEDA trait 由 AIOps 驱动，目标是把智能决策引入伸缩行为。借助阿里 KEDA 组件里新实现的应用 QoS trigger、数据库指标 trigger 等，伸缩决策将能基于专家系统与历史数据分析。因此，我们可以期待一个更强大、更智能、更稳定的 KEDA 自动伸缩能力很快在 KEDA 中交付。

## 总结

- **HPA 的缺口是结构性的，不是配置问题**：一个集群只能有一个 metrics server，这条限制决定了想同时按 Prometheus、Kafka、云监控伸缩，必须有人做统一的 adapter——KEDA 就是这个「统一层」，它替换而非并存。
- **scale-to-zero 与定时伸缩是企业 PaaS 的硬需求**，也是 EDAS 放弃 upstream HPA 的直接原因；选型时先确认这两项，再谈 scaler 数量。
- **多 Trigger 求和的语义要提前确认**：v1 让各 Trigger 各自给出期望副本数，实际效果并不是你以为的「叠加」；EDAS 的修复正是改成了求和。
- **集成方式决定长期成本**：KEDA 只做伸缩、其余交给 HPA，所以它能作为 OAM trait 挂进 KubeVela 的应用模型；如果它顺带管了监控和发布，就挂不进去了。
- 一句话：KEDA 的价值不是「功能更多」，而是把事件驱动的伸缩收敛成一个可插拔的原子能力。

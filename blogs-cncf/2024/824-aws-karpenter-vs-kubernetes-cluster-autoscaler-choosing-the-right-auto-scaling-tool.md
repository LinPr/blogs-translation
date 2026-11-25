# AWS Karpenter vs Kubernetes Cluster Autoscaler：如何选对自动伸缩工具

> 原文标题：AWS Karpenter vs Kubernetes Cluster Autoscaler: choosing the right auto-scaling tool
> 原文链接：https://www.cncf.io/blog/2024/05/22/aws-karpenter-vs-kubernetes-cluster-autoscaler-choosing-the-right-auto-scaling-tool/
> 发布日期：2024-05-22
> 原文作者：Prakarsh

---

## 核心要点

- Karpenter 直接调用 EC2 接口创建实例，**跳过 ASG（Auto Scaling Group）这一层**，因此新节点能更快进入可调度状态。
- 换机型时 Karpenter 不需要改基础设施：往集群里新建 provisioner / NodePool / NodeClass 即可；Cluster Autoscaler 得走 Terraform、eksctl 或 CloudFormation。
- Karpenter 的短板在**控制力**：缺 AZ 再平衡（rebalance），CloudWatch 上没有 ASG 指标，且目前只支持 AWS。
- Cluster Autoscaler 的强项正是这些：多云与自建集群通吃、可按 AZ 与实例类型细粒度控制、ASG 指标可观测。
- 选型判据其实只有两条：**是否只跑在 AWS 上**，以及**是否需要按 AZ / 实例类型做精细调度**。

## 导读

这是一篇纯选型文，作者把 AWS Karpenter 和 Kubernetes Cluster Autoscaler 放在速度、控制力、兼容性三个维度上逐项对照，最后给出一张特性对照表和一份「五个问题决定选谁」的决策清单。结论并不新奇但很实用：只在 AWS 上、追求扩容速度和机型灵活性的，选 Karpenter；要跨云、自建、或者需要按 AZ 做精细调度的，选 Cluster Autoscaler。文中还点出了 Karpenter 一个容易踩的坑——在 Spot 场景下，它的 `price-capacity-optimized` 策略可能持续从同一个 AZ 拉实例，而 ASG 本来有 AZ 再平衡能力可以兜住这件事。读完你应该能对着自己的集群直接做出判断。

---

TL;DR：了解 AWS Karpenter 与 Kubernetes Cluster Autoscaler 之间的关键差异，为你的基础设施挑对自动伸缩工具。

**在 Kubernetes 自动伸缩的世界里，挑到完美的工具本质上是一场速度、控制力与兼容性之间的平衡术。这个领域里两位主要的竞争者分别是 AWS Karpenter 和 Kubernetes Cluster Autoscaler，它们各自有一套独特的优势与局限。**

**你正在为基础设施的自动伸缩在 AWS Karpenter 和 Kubernetes Cluster Autoscaler 之间犹豫吗？不用再纠结了！本文会拆解这两个流行工具的差异，帮你按自己的具体需求做出选择。**

### AWS Karpenter：快的那一个

**优点：**

1. **实例周转极快：** Karpenter 在启动新实例上的速度相当可观，扩容因此非常迅速。它绕过了 autoscaling group 这层云侧抽象，直接去 provision 实例，于是实例能更快地进入可调度状态。
2. **机型支持广泛：** 它支持多种实例类型，而且不需要改动基础设施，弹性很好。只要在目标 Kubernetes 集群里创建一个 provisioner / nodepool / nodeclass，就能添加不同规格的新节点。

> 💡 **译注**：这里的差别不只是「快一点」。Cluster Autoscaler 的模型是「我把 ASG 的期望容量从 N 改成 N+1」，实际建机器的是 ASG 背后的 EC2 扩容流程，中间隔着 ASG 的冷却时间、实例预热、生命周期钩子；Karpenter 则是自己 watch 那些因资源不足而 Pending 的 Pod，算出需要什么规格的机器，然后直接调用 `CreateFleet` 之类的 API。路径短了，所以快；但也意味着 ASG 那层「可观测、可调参」的中间环节没了——这正是下面几条缺点（无 AZ 再平衡、无 ASG 指标）的来源。

**缺点：**

1. **缺少 AZ 再平衡控制：** 用户对实例落在哪个 AZ 的控制很有限，ASG 那套 AZ rebalance 之类的特性它没有。这在用 Spot 实例时会变成问题：由于默认采用 price-capacity-optimized 的 Spot 分配策略，Karpenter 会持续从同一个可用区拉 Spot 实例——因为那个 AZ 的可用性最高、价格最低，于是节点就一直是单 AZ 的。
2. **CloudWatch 上没有 ASG 指标：** 缺了 CloudWatch 上的 ASG 指标，全面监控会受影响。要知道节点组的容量与实例上限，你只能转而依赖外部指标。
3. **集群规模管理有挑战：** 在一个集群里处理大量不同规格的实例会带来复杂度和管理负担，尤其是在跑多个 DaemonSet 的时候。
4. **兼容性会卡壳：** 使用 build k8s driver 时出现过一些被反馈的问题，影响操作的顺畅程度。
5. **支持范围受限：** Karpenter 目前并不原生支持托管在其他云厂商上的 K8s 集群，也不支持自建部署。
6. **对 consolidation 的控制较弱：** AWS Karpenter 支持两种 consolidation 策略：`whenUnderutilized` 和 `whenEmpty`。这两个策略规定了 Karpenter 应该在什么条件下伸缩资源——分别是利用率偏低时和节点为空时。这为伸缩决策提供了一个基础框架，但对中间地带的场景缺乏细粒度控制。

### Kubernetes Cluster Autoscaler：控制力优先

**优点：**

1. **对实例和 AZ 的控制更强：** 对实例类型及其所属 AZ 提供了更细粒度的控制。
2. **回收（deprovisioning）控制精细：** 对 deprovisioning 过程有更强的掌控，有助于资源优化。
3. **多云兼容：** 在多个云厂商上都能稳定工作，适用面更广。
4. **可获取 ASG 指标：** 用户能拿到 ASG 指标，监控和洞察更完整。
5. **兼容 AWS 托管节点组：** 与 AWS managed node groups 兼容，在 AWS 环境里运行更顺。

**缺点：**

1. **扩容略慢：** 与 Karpenter 相比，Kubernetes Cluster Autoscaler 扩容和添加新节点要慢一些。
2. **需要改动基础设施：** 引入新的节点类型必须通过 Terraform、EKSCTL 或 CloudFormation 之类的工具触发基础设施变更。

| 特性 | Karpenter | Cluster Autoscaler |
| --- | --- | --- |
| 安装方式 | Helm chart | Helm chart（部分托管服务自带） |
| Provisioning 速度 | 更快 | 更慢 |
| 成熟度 | 较新 | 稳定 |
| 实例类型丰富度 | 高（无需改基础设施） | 高（需要改基础设施） |
| AZ 再平衡控制 | 有限 | 强 |
| CloudWatch 上的 ASG 指标 | 无 | 有 |
| 集群规模管理 | 规格多时可能复杂 | 更简单 |
| 兼容性 | 有限（仅 AWS，不支持自建） | 更广（多云、自建） |
| Deprovisioning 控制 | 有限 | 控制更强 |
| 云厂商支持 | 有限（AWS） | 更广 |
| AWS 托管节点组 | 不支持 | 支持 |
| 修复（remediation）控制 | 基础（underutilized / empty） | 更细粒度 |

两者的实质差别在于自动伸缩决策发生在哪一层：

{{< figure src="/images/posts/cncf/824-aws-karpenter-vs-kubernetes-cluster-autoscaler-choosing-the-right-auto-scaling-tool/01-compare.svg" caption="Karpenter 直连 EC2 API 建实例，跳过了 ASG 这一层；Cluster Autoscaler 通过调整 ASG 期望容量间接扩容。速度快与控制力强，本质上是这条路径长短的取舍。" >}}

### 做出选择

AWS Karpenter 在速度和灵活性上占优，Kubernetes Cluster Autoscaler 则在跨云环境的控制力和兼容性上更出色。最终答案取决于你基础设施的具体需求。

如果你的组织希望在 AWS 环境里获得快速扩容和简单的部署体验，Karpenter 可能是理想选择。反过来说，如果优先考虑细粒度控制、多云兼容性和更细致的监控，Kubernetes Cluster Autoscaler 会更贴合。

理解每个工具的细微差别、长处与局限，是做出与基础设施目标和运维偏好相一致决策的关键。两者各自带来不同的优势，服务于不断演进的 Kubernetes 生态里多样化的需求。

### 还是拿不定主意？这样来选

> Kubernetes Cluster Autoscaler 在 AWS 之外的环境里明显是赢家。但如果你的基础设施就在 AWS 上，那就有必要先回答下面几个问题。

这份速查指南可以帮你按具体需求在 Karpenter 和 Cluster Autoscaler 之间做决定：

**你需要在 AWS 上优先获得快速扩容和灵活的实例类型？**

- **选 Karpenter：** 它擅长在不改动基础设施的前提下，快速拉起各种配置的实例。

**你在 AWS 上管理着一个机型很多的复杂集群，而且不想动基础设施？**

- **考虑 Karpenter：** 它对实例类型/规格差异的处理方式更简单，可能更合你意。

**你需要对节点扩容和放置做细粒度控制？**

- **选 Cluster Autoscaler：** 它对实例类型、放置可用区（AZ）以及 deprovisioning 策略提供更精确的控制。

**你在跑多云或自建的 Kubernetes 环境？**

- **选 Cluster Autoscaler：** 它支持多种云厂商和自建部署，而 Karpenter 目前专注在 AWS。

**你想要基于 ASG 指标的全面监控？**

- **选 Cluster Autoscaler：** 它提供 CloudWatch 上详细的 ASG 指标，监控更到位。

**TL;DR**

- **Karpenter** 扩容更快、实例类型更灵活，但对放置和 deprovisioning 的控制更少。
- **Cluster Autoscaler** 提供更细粒度的控制和更广的云支持，代价是扩容略慢。

*如果你有任何疑问，或者想进一步讨论，欢迎到我们活跃的 [Discord 社区](https://rebrand.ly/Devtron-Discord?ref=devtron.ai) 找我们。*

---

## 总结

1. **两者的差异不在「谁功能多」，而在控制点放在哪一层**：Karpenter 把决策做在实例创建这一层（直连 EC2 API），Cluster Autoscaler 把决策做在 ASG 期望容量这一层。前者的路径更短，所以更快；后者的路径上有 ASG 这个「可观测、可调参」的中间层，所以可控。
2. **Spot + 单 AZ 是 Karpenter 最容易踩的坑**。默认的 `price-capacity-optimized` 会一直挑最便宜、可用性最高的那个 AZ，节点于是集中在一个可用区；需要多 AZ 打散时，要么用 NodePool 的拓扑约束把 AZ 摊开，要么接受这件事并自己去巡检。
3. **「换机型」的成本差异被低估了**。Karpenter 只是往集群里加一个 CR；Cluster Autoscaler 要改 Terraform / eksctl / CloudFormation，意味着换机型这件事被绑进了 IaC 流程和变更审批，这正是很多团队扩容慢的真实原因。
4. **监控栈需要跟着工具换**。以 ASG 指标为核心搭的告警和看板，切到 Karpenter 之后会直接失效，得改成基于 `NodeClaim` / 节点对象和外部指标来观测容量。
5. **一句话**：只在 AWS、追求速度和机型灵活 → Karpenter；跨云 / 自建 / 需要 AZ 级精细控制 → Cluster Autoscaler。

# Grafana Labs 如何切换到 Karpenter，降低 Amazon EKS 的成本与复杂度

> 原文标题：How Grafana Labs switched to Karpenter to reduce costs and complexities in Amazon EKS
> 原文链接：https://grafana.com/blog/how-grafana-labs-switched-to-karpenter-to-reduce-costs-and-complexities-in-amazon-eks/
> 发布日期：2023-11-10

---


## 核心要点

- 降到 15%，虽然不是所有集群都达到了，但这仅仅是迁移本身的结果
- 这意味着我们在烧钱，其中一些集群的空闲率甚至超过 40%！
- %3Aquality(90)%2F&w=3840&q=75)
- 举个通俗的例子，与其让一个组同时包含 m5.2xlarge 与 m5.4xlarge 实例，你可以定义两个独立节点组，各用一种规格，然后让 CA 干活
- 假设你需要的容量刚好能填满三台 m5.2xlarge

## 导读

在 Grafana Labs，我们在用户所在的地方与他们相遇。我们把服务运行在每一个主流云厂商上，这样用户就能在需要的地方拿到需要的东西。但当然，不同厂商提供不同服务 —— 也带来不同挑战。（全文分 5 个小节展开。）

---

2022 年我们首次落地 AWS 并开始使用 Amazon Elastic Kubernetes Service（Amazon EKS）时，我们选择了 [Cluster Autoscaler](https://github.com/kubernetes/autoscaler/tree/master/cluster-autoscaler)（CA）作为自动扩缩工具。它开放、简单，在我们之前已被无数人验证过。然而没过多久我们就意识到，它不是适合我们的工具。

本文我们将深入探讨为什么 CA 不是长期答案、我们考虑过哪些替代方案，以及为什么最终选择了 [Karpenter](https://karpenter.sh/)。我们还会看看相关的取舍与经验教训，以及 Karpenter 如何帮我们降低成本与复杂度，进而让我们为 AWS 上的用户提供更好的服务。

> *免责声明：本文使用 Karpenter v1alpha5 API 规范。[该项目最近在 v1beta1 规范中引入了一些破坏性变更，并重命名了核心组件](https://karpenter.sh/docs/upgrading/v1beta1-migration/#release-upgrade-notes)。例如 Provisioner 被重命名为 NodePool。为保持一致性，我们决定沿用 v1alpha5 的命名，因为那是我们运行中、并且有实际经验的版本。*

## 我们使用 Cluster Autoscaler 时面临的挑战

开始使用 CA 后，我们很快就撞上一系列障碍，它们限制了我们 EKS 集群的效率与灵活性。在进入「我们如何通过切换到 Karpenter 解决其中许多问题」之前，先看看是什么把我们带到了那一步。

### 申请的容量 vs. 实际得到的容量

CA 通过扩缩 Kubernetes 节点组来工作。它监视无法装进现有节点的 pending pod，然后按节点组定义及其底层的 [Auto Scaling Group](https://docs.aws.amazon.com/autoscaling/ec2/userguide/auto-scaling-groups.html) 为它们开通新节点。

%3Aquality(90)%2F&w=3840&q=75)

AWS 允许你为节点组定义多种实例类型。然而，如果你在组里列了多个类型，CA 只会用其中一种来做计算以决定需要扩几个节点。然后它会向 AWS 申请那么多个实例，但你无法控制实际拿到哪些实例类型。你可能得到与实际需求不匹配的容量，从而导致更多反复调整。

为绕过这一点，CA 建议你在定义节点组时坚持使用规格相近的实例。这是个足够简单的方案。举个通俗的例子，与其让一个组同时包含 [m5.2xlarge 与 m5.4xlarge 实例](https://aws.amazon.com/ec2/instance-types/m5/)，你可以定义两个独立节点组，各用一种规格，然后让 CA 干活。它就会选其中之一并按该规格做计算。

这种做法的缺点是 CA 选择最优实例的余地有限。你最终得到的是两个节点组之间的随机决策，可能导致节点利用不足，进而导致频繁震荡（churn）。假设你需要的容量刚好能填满三台 m5.2xlarge。如果 CA 选了 m5.2xlarge 组，它会算出还需要三个实例并申请。但如果它选了 m5.4xlarge 组，它会申请两个实例，而其中至少一个会处于利用不足。根据你设定的阈值，它随后可能把其中一个节点标记为待删除，因为它低于利用率阈值。

### 基础设施复杂度与僵化程度上升

上一点的后果是，为了满足工作负载需求，我们的节点组定义变得越来越专门化。这反过来让开发者更难实验自己的工作负载在不同实例类型上的表现，因为每次实验都意味着新建一个节点组并下线旧的。

### 没有软约束，没有回退

这一点在我们尝试使用 [AWS 的 Spot Instance](https://aws.amazon.com/ec2/spot/) 时伤到了我们。我们想利用这种高度波动、便宜到离谱的计算选项，又不让它压过我们常规的 on-demand 扩容计划。然而 CA 在选择节点组时[不考虑「软」约束](https://github.com/kubernetes/autoscaler/blob/master/cluster-autoscaler/FAQ.md#does-ca-respect-node-affinity-when-selecting-node-groups-to-scale-up:~:text=CA%20does%20not%20consider%20%22soft%22%20constraints%20like%20preferredDuringSchedulingIgnoredDuringExecution%20when%20selecting%20node%20groups.)，比如 [`preferredDuringSchedulingIgnoredDuringExecution`](https://github.com/kubernetes/autoscaler/blob/master/cluster-autoscaler/FAQ.md#does-ca-respect-node-affinity-when-selecting-node-groups-to-scale-up:~:text=CA%20does%20not%20consider%20%22soft%22%20constraints%20like%20preferredDuringSchedulingIgnoredDuringExecution%20when%20selecting%20node%20groups.)。如果某个工作负载偏好 spot 节点且有空间容纳它，Kubernetes 调度器会尝试把它放上去。但如果没有空间，CA 在决定扩哪个组时不会考虑这一点。在我们的情形里，这意味着唯一能拿到 spot 节点的办法，是工作负载改用硬性要求，即设置 [`requiredDuringSchedulingIgnoredDuringExecution`](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/#node-affinity) 属性。

于是我们面临一个非常严重的稀缺问题 —— 使用 required spot 节点时众所周知的挑战。这是因为 CA 只会向 AWS 申请扩容，却不检查可用性。如果 Spot Instance 不可用，我们没有办法让 CA 回退到 On-Demand Instance，结果我们卡在几个循环里。如果工作负载只是*偏好* Spot Instance，这不会成为问题；但如果工作负载*要求*它们，我们就可能陷入稀缺场景。这个问题本应被可靠的平台透明地解决，却渗入了开发者的世界，若他们想允许使用 Spot Instance，就得把配置搞得复杂。

### 不太理想的装箱效果与可靠性问题

这是压垮我们的最后一根稻草。我们在跟踪各集群整体内存与 CPU 的利用率比值，而我们 AWS 集群的表现远远落后于我们在其他云厂商上运行的集群。这意味着我们在烧钱，其中一些集群的空闲率甚至超过 40%！

%3Aquality(90)%2F&w=3840&q=75)

除此之外，我们还撞上了 Amazon EKS 的 pod 数量上限问题。对于那些必须同置又不需要太多资源的工作负载，当节点达到允许的 pod 数量上限时，我们 barely 用了节点一半的容量。一度 CA 正在主动缩容某个组（因为它认为节点利用不足），而 pod 却卡在不可调度状态（因为没有足够的 IP 让它们落到别处）。

所以我们开始寻找解决方案。

## 评估自动扩缩选项

我们研究了 CA 的配置项。也许我们没按它的本意使用这个工具？然而可用的旋钮与杠杆不足以解决我们的问题。它似乎就是不适合我们需求的工具。

那么我们的需求真的与别人差别那么大吗？也许我们该跑自己的自定义调度器？我们在这上面花了些时间，很快意识到这个工程的规模会过于昂贵，而且肯定无法帮我们标准化任何东西。如果有更好的替代方案，我们不想选这条路。

### Karpenter：它真能像听起来那么好？

我们听说过 Karpenter。虽然它主要由 AWS 出品，但它是开源的，这与我们的核心价值观之一相符（[OSS 在我们的 DNA 里](https://grafana.com/blog/2020/12/09/the-7-cultural-values-that-drive-grafana-labs/?pg=how-grafana-labs-switched-to-karpenter-to-reduce-costs-and-complexities-in-amazon-eks&plcmt=in-text#3-oss-is-in-our-dna)）。它还有强大的社区支持，[甚至已申请成为 CNCF 项目](https://github.com/kubernetes/org/issues/4258)。

Karpenter 是一次巨大的范式转变。它*恰好在需要时*（just in time）拉起节点，用的是所谓的 provisioner 与 node template。它抛弃了预定义节点组（我们曾用 Terraform 代码编写）的思路，改用 Kubernetes 的构造。其理念是：Karpenter 的 [provisioner](https://karpenter.sh/docs/concepts/provisioners/) 充当节点需满足的一组要求。不可调度的工作负载随后与这些 provisioner 匹配，由后者为它们挑选最优节点并拉起。

%3Aquality(90)%2F&w=3840&q=75)

用 Kubernetes 原生资源做这种智能容量管理，不只意味着更灵活，也意味着对开发者更好用。他们可以用已熟悉的形式把资源调整成所需的样子，让实验更容易。此外，文档说它能让我们的集群运行在恰好需要的资源上 —— 不多不少，这有望把空闲率重新控制住。

它还宣称可通过 capacity type 选择实现从 Spot 到 On-Demand 的原生回退，并且可以给 provisioner 加权重，从而让我们对自己的回退选项有更精细的控制。另外，Karpenter 直接与 AWS 的 EC2 API 通信，这意味着它能对稀缺情况做出反应，立刻回退到其他已定义的选项。

它看起来满足了我们需要的所有条件，但它也与先前的搭建有深刻差异。于是我们开始动手验证它是否真能满足我们的需求。

## 在不打扰用户的情况下迁移到 Karpenter

我们在 Grafana Labs 把 Karpenter 实现为一个用 Jsonnet 配置的 deployment，其支撑设施（如 IAM 角色、SQS 队列）用 Terraform 定义。Karpenter 控制器不应运行在由 Karpenter 开通的节点上，否则它有把自己驱逐掉、无法再起来的风险。在我们的情形里，我们只为静态的关键集群组件跑一个专用节点组，但如果真想把节点组全部消灭，也可以让它跑在 AWS Fargate 上。

在验证了 Karpenter 可用之后，我们还必须弄清如何完成切换。如前所述，我们的搭建相当复杂。我们需要一种切换自动扩缩工具而不对用户造成任何干扰的方式。我们也不能同时运行两者，因为它们会在相同职责上冲突。

我们需要造出一条让 Karpenter 接管 CA 工作的路径。挠了一阵头之后，我们想出了一个可行方案。关键是把事情按正确顺序做。

Karpenter 在没有 provisioner 时什么都不做。只有当 pod 被 Kubernetes 调度器标记为不可调度、*并且*它能把这个 pod 匹配到自己的某个 provisioner 时，它才会拉起节点。这意味着你可以先部署 Karpenter 控制器本身而不带 provisioner，它不会干扰 CA。然后你在关掉 CA 的同时把 provisioner 与 node template 交给它，它就能接管。到那时剩下的就只是排空旧 CA 管理的节点组，让 Karpenter 干活。等所有工作负载都迁到 Karpenter 开通的节点上，你就可以把旧节点组永久去掉。

用这个策略加一些自研工具，我们透明地在生产环境迁移了这个核心基础设施组件，对开发者与终端用户都是如此。今天，我们所有 AWS 集群里只保留一个节点组，仅用于关键集群组件，并用 taint 保护，而 Karpenter 处理所有常规业务工作负载。

## Cluster Autoscaler vs. Karpenter：结果

我们期待很高，而结果没有让我们失望。

### 空闲率与总成本下降

空闲率平均下降 50%。我们给自己设了个挑战性目标：降到 15%，虽然不是所有集群都达到了，但这仅仅是迁移本身的结果。我们还没把所有可调的旋钮都摸清。

%3Aquality(90)%2F&w=3840&q=75)

仅这一点就意味着相应的成本下降；更好的利用率意味着不必为那么多空闲容量付费。但除此之外，Karpenter 最强的卖点之一是[整合（consolidation）](https://karpenter.sh/preview/concepts/deprovisioning/#consolidation)。

Karpenter 会持续计算集群工作负载的整体需求，以及当前运行它们的基础设施。如果它判断存在更便宜的节点配置、且同时满足其 provisioner 的约束与工作负载的需求，它就会逐步下线并替换节点，直到集群成本被优化。

你给 Karpenter 的选项越多（实例类型、家族、规格等），它就越能基于 AWS 在任一时刻的可用性来优化你的成本。而且由于它替你承担了重活，你其实不必花太多精力决定哪些实例类型最适合集群；它能自己搞定。在我们的情形里，它最终偏爱了某个我们几个月来一直忽略的实例类型。

与 CA 不同，Karpenter 能执行复杂计算并申请混合实例类型来精确响应你的需求，因为它持续与 EC2 API 对话、恰好在需要时开通节点，且不受定义得很死的池子限制。

*注意：请注意整合只适用于 On-Demand Instance。Karpenter 对 Spot Instance 采用略有不同的方式。*

我们最大集群工作负载的利用率与分布从这样：

%3Aquality(90)%2F&w=3840&q=75)

变成了这样：

%3Aquality(90)%2F&w=3840&q=75)

这个可视化展示内存与 CPU 的利用率比值。我们力求两者都尽量接近 1（右上角），那意味着完全利用。但由于 CPU 是我们主要的成本驱动因素，我们用点的大小来一眼表示这些节点的核数。点的颜色代表价格 —— 绿色更便宜，直到红色更昂贵。

如前所述，CPU 是主要成本驱动因素，意味着大小在某种程度上与价格相关：点越大，多数情况下越贵。这意味着我们最关心最大、最红的点，也更关心把它们推到右侧（最大化 CPU 利用率），而不是推到图顶部（最大化内存利用率）。

在这里，我们最相关的节点从顶部中央移到了右上，并且在右上更密集地聚集。成功！

### 可靠性提升

如果某项改动帮你省钱，那多半要靠可靠性受损来还。然而在这个案例里，我们发现恰恰相反。

[Karpenter 原生支持指定 capacity type](https://karpenter.sh/preview/concepts/nodepools/#capacity-type)，并且优先使用 Spot Instance 而不是 On-Demand Instance。如果没有可用的 Spot Instance，它开箱即提供回退到 On-Demand 的能力。

此外，它解决了我们长期以来的心腹之患：Karpenter 在决定能否删除节点时会考虑最大 pod 数量，检查的不只是资源，还有被驱逐 pod 可用的 IP。

它只是通过换掉一个工具，就解决了我们面对的两个最棘手的可靠性问题。

### 那 Savings Plan 怎么办？

我们在这里撞上一个没预料到的坎。Karpenter 是你给的选项越多表现越好。但在 AWS 中，只有 [Compute Savings Plan](https://aws.amazon.com/savingsplans/compute-pricing/) 才能给你这种灵活性。我们被一些既有的 EC2 Instance Savings Plan 锁住，得先履行完它们，跳到完全灵活的车上才划算。

Karpenter 恰好有我们所需的东西。我们通过使用 provisioner 的两个特性绕过这点：[weight](https://karpenter.sh/docs/concepts/provisioners/#specweight) 与 [limits](https://karpenter.sh/docs/concepts/provisioners/#speclimitsresources)。我们算出履行 EC2 Savings Plan 承诺需要多少 CPU，创建一个高权重的 provisioner，并把它的 CPU 限制在那一数量。

一旦该 provisioner 按上限处理了尽可能多的 CPU，Karpenter 就转向第二个权重更低的 provisioner，它充分发挥 AWS 提供的全部灵活性。再由一些在此时生效的 Compute Savings Plan 来收尾。这让我们既履行了合同义务，又仍能利用 Karpenter 的优化潜力。

### 更好的开发者体验

由于 provisioner 是 Kubernetes 对象，且 Karpenter 能应对任意 provisioner 拥有极其多样的实例类型，开发者现在做实验的苦活少得多。他们只需配好一个匹配自己工作负载的 provisioner，然后随便折腾。

要看到 provisioner 的变更生效，有若干替代方式。由于我们的集群相当动态，如果改的是现有 provisioner，常规的整合周期通常就足以让变更生效。旧节点被下线，新节点带着新配置起来。但在早期实验阶段，通常发生的是开发者只是排空旧节点，或拉起更多副本，从而起一批按新配置开通的节点。

不过要善意提醒：删除一个 provisioner 会删除它管理的所有节点。所以要让开发者知道风险，之后他们想怎么玩都行。

### 灾难恢复

Karpenter 的即时节点开通让它在灾难恢复场景中格外理想。我们依赖唯一一个静态节点池 —— 跑 Karpenter 自身以及集群能运行所必需的全部关键组件的那一个。在灾难情形下，这意味着我们可能需要人工干预重建的组件数量极少。与我们 AWS 集群先前基于节点组的方式相比，这让我们更快、需要更少人工介入、也更不容易出错 —— 尤其在需要匆忙重建整个集群时。

### 简化基础设施：简化 Kubernetes 升级

这又是 Karpenter 设计带来的一个直接结果。provisioner 的变更以及控制面的变更会通过常规集群流程自然传播。这意味着控制面升级完成后，Karpenter 开通的所有新节点都会带着新的 Kubernetes 版本起来。不必新建节点组、给旧节点打 taint。理论上，你只需让它自然跑完。

为了保留更精细的控制，我们用自研内部工具触发对全部旧节点的受控排空，但这完全是可选的。我们还让 Karpenter 对节点设置 30 天 TTL，确保没有节点被遗留太久。超过该时间后，Karpenter 会把那些节点标记为过期并优雅地下线它们。这样我们确保底层基础设施永远不会偏离代码定义太远。

### 取舍

尽管对结果很兴奋，但每个决定都有取舍。在我们的情形里，采用 Karpenter 意味着放弃一个「跨我们使用的所有云厂商统一扩缩方案」的愿景。虽然 Karpenter 是开源项目，但眼下它只支持 AWS，其他厂商是否会加入只能交给时间。但就目前而言，我们只为自己其中一个云厂商拥有了独特而专属的扩缩方案。

虽然它已被证明是非常健壮的方案，Karpenter 仍处于非常活跃的开发中；它离成熟项目还有一段路。整合是它最重要的特性之一，却尚不适用于 Spot Instance，也看不到简单的解决方案。这是个困难的设计问题，项目还没有攻克。

最后，我们很期待后续的一些特性，比如更完善的取消开通（deprovisioning）控制，以便对 Karpenter 的下线决策有更精细的控制。这些特性已在路线图上，我们期待 v1 发布！

下图对比两种扩缩模型的工作方式：

```
  Cluster Autoscaler（基于预定义节点组）
  ┌────────────────────────────────────────────────────┐
  │  pending pod                                       │
  │      │                                             │
  │      ▼                                             │
  │  节点组定义（Terraform 写死，规格尽量单一）           │
  │  ├─ group-a: m5.2xlarge                            │
  │  └─ group-b: m5.4xlarge                            │
  │      │  只按其中一种规格算数量                       │
  │      ▼                                             │
  │  Auto Scaling Group → 向 AWS 申请 N 台（类型不可控）  │
  │  ✗ 不看软约束      ✗ 不检查 Spot 可用性              │
  │  ✗ 不看 pod/IP 上限 ✗ 长尾规格导致装箱浪费           │
  └────────────────────────────────────────────────────┘

  Karpenter（Provisioner 作为约束 + 即时开通）
  ┌────────────────────────────────────────────────────┐
  │  pending pod                                       │
  │      │                                             │
  │      ▼                                             │
  │  匹配 Provisioner（K8s 对象，可带 weight/limits）    │
  │  ├─ 实例类型池极大（family / size / capacity type）  │
  │  ├─ 直接调用 EC2 API → 实时感知可用性与价格          │
  │  └─ Spot 不可用 → 自动回退 On-Demand                │
  │      │                                             │
  │      ▼                                             │
  │  即时开通「恰好够用」的混合实例                       │
  │      │                                             │
  │      ▼  持续评估                                     │
  │  Consolidation：发现更便宜组合 → 渐进替换旧节点       │
  └────────────────────────────────────────────────────┘
```

差别不在「扩不扩」，而在「向谁申请、以多大粒度申请、以及是否持续自我优化」。

> 💡 **译注**：Kubernetes 里节点的 pod 数量上限（EKS 上通常由 ENI 与 IP 数量决定，例如 m5.large 约 29 个）往往先于 CPU/内存耗尽，这会造成「指标上还很空闲、实际却调度不进去」的假象。CA 只看资源请求量，因此会误判节点空闲而缩容；Karpenter 把 pod/IP 上限纳入计算，才避免了这种自相矛盾的扩缩行为。

## 收尾

从 Cluster Autoscaler 切换到 Karpenter 对我们是一次巨大成功。Karpenter 的搭建比 CA 稍复杂，但结果压倒性地正面，而且它实际上简化了我们的基础设施。对更大、更复杂的 EKS 集群来说，它似乎就是那个对的工具。

作为一家公司，Grafana Labs 一向注重成本，因此空闲率是我们始终放在心上的指标之一，这样我们才能充分利用手头资源并提供最好的服务。这次改动大幅降低了我们 AWS 集群内的空闲率，让我们效率高得多。

挑选可用 AWS 实例、在实例类型之间回退的敏捷性，不只让我们成本更高效，也提升了服务的可靠性。作为额外收益，它还改善了我们在潜在灾难恢复场景中的处境，所以万一发生，我们能更快反应并恢复正常运营。

迁移本身也相当直接，我们没有遇到重大磕碰。它可以做到零停机，节奏快慢由你决定。

迁移完成后，剩下的就是让信息扩散开来，并让开发者熟悉新范式。在我们的情形里，最初对改变的抵触很快被易用性与可实验性打消了。

我们很兴奋看到这个工具演进，并随它成长使用更多特性！

---

## 总结

**关键结论**

- 降到 15%，虽然不是所有集群都达到了，但这仅仅是迁移本身的结果
- 这意味着我们在烧钱，其中一些集群的空闲率甚至超过 40%！
- %3Aquality(90)%2F&w=3840&q=75)

**行文脉络**

- 我们使用 Cluster Autoscaler 时面临的挑战
- 评估自动扩缩选项
- 在不打扰用户的情况下迁移到 Karpenter
- Cluster Autoscaler vs. Karpenter：结果
- 收尾

*（本段由正文结构与核心要点自动整理。）*

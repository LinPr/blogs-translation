# LitmusChaos 入门

> 原文标题：Introduction to LitmusChaos
> 原文链接：https://www.cncf.io/blog/2020/08/28/introduction-to-litmuschaos/
> 发布日期：2020-08-28
> 原文作者：Uma Mukkara（LitmusChaos 项目 Maintainer、MayaData COO）

---

## 核心要点

- LitmusChaos 是 CNCF 沙箱项目，目标是用一套完整的混沌工程框架加现成实验，帮 Kubernetes SRE 和开发者在平台层与应用层找出弱点。
- 弹性的定义是「故障发生时系统仍能维持稳态假设」，但它**依赖上下文**：Pod 被驱逐后能重新调度，说明 Kubernetes 弹性好；依赖它的服务跟着挂掉，说明那个服务弹性差。
- 应用弹性更多取决于它下面的栈而不是应用本身——作者给出的判断是，应用稳定之后，服务弹性有 90% 以上的时间取决于其他组件与基础设施。
- 三个核心 CRD 各司其职：ChaosEngine 把目标应用与 ChaosExperiment 绑在一起，ChaosResult 存结果，实验本身以 CR 形式从公开的 ChaosHub 拉取。
- 安全默认开在应用级 Annotation（要求目标打上 `chaos=true`）与逐实验的 ServiceAccount/RBAC 上；Admin 模式只建议用于学习或纯开发环境，staging 与生产应使用 namespace 模式。
- 当时 ChaosHub 约有 32 个实验，覆盖节点优雅/非优雅失联、磁盘丢失、DNS 中断、Pod Kill、Container Kill、网络故障、资源耗尽、磁盘填满等；同一实验可换用 Native-Litmus、PowerfulSeal、ChaosToolkit 等不同混沌库执行。

## 导读

这篇是 LitmusChaos 项目维护者写的入门介绍，回答两个问题：为什么 Kubernetes 上的弹性必须持续验证，以及怎么用 Litmus 做到。作者先给出弹性的定义与「弹性是实践而非任务清单」的判断，再拆解 Litmus 的组件（Chaos Operator、三个 CRD、ChaosHub、scheduler、两类 exporter、Portal）、架构、安全配置、实验解剖与使用场景。读完你能判断混沌工程该从哪个阶段切入，也能知道 Litmus 的声明式模型长什么样、生产环境该用哪种权限模式。

---

*LitmusChaos* 是一个 CNCF 沙箱项目。它的使命是为 *Kubernetes SRE* 和开发者提供一个完整的*混沌工程*框架及配套混沌实验，帮助他们找出 Kubernetes 平台与运行其上的应用中的弱点。本文讨论：

- 为什么弹性对 Kubernetes 如此重要？
- 如何用 Litmus 实现它？

## Kubernetes 的现状

多亏了 Kubernetes 和 CNCF 构建的生态，面向微服务编排的通用 API 对开发者而言已成现实。业界普遍认为 Kubernetes 已经跨过了技术采用曲线上的那道鸿沟。随着采用度继续上升，我们需要更多工具来保证 Kubernetes 的采用过程顺畅而稳定。Kubernetes 开发者与 SRE 需要重点关注的领域之一就是弹性：作为 SRE，我怎么确保自己的应用能抵御可能的故障？我该按什么流程去攻克弹性？这些问题就是本文试图回答的。

**Kubernetes 需要工具与基础设施，来验证平台本身以及运行于其上的应用的弹性。**

### 弹性的定义

弹性是系统在故障发生时仍能「浮在水面」的能力。不同人在不同情境下对「浮在水面」的理解并不相同。关注弹性的人，通常会为自己的系统设定一个稳态假设（steady-state hypothesis）。如果故障发生后系统重新回到那个稳态，就说系统对该故障具有弹性。现实中缺陷种类繁多，且可能以任意顺序出现。虽然你希望系统对每一种故障、以及它们的任意组合都始终具备弹性，但实际一点看，这是很奢侈的期待。**没有系统是 100% 有弹性的。**

在 Kubernetes 语境下，弹性更加重要，因为 Kubernetes 的架构建立在「向期望状态收敛」这一原则之上。Kubernetes 里一个资源的状态，可能被 Kubernetes 自身改变，也可能被外部手段改变。

下面列出 Kubernetes 上一些常见故障。Pod 驱逐、节点进入 “not-ready” 状态在 Kubernetes 环境里并不罕见，但稳态假设的判定会因你观察 Kubernetes 的哪一层而差别很大。如果一个 Pod 被驱逐、并很快在另一个节点上被重新调度，那么 Kubernetes 是有弹性的。但如果依赖这个 Pod 的服务随之宕机或变慢，那么那个服务对「Pod 驱逐」这类故障就不具弹性。总之，**弹性是上下文敏感的**，改进它应当被视为一项持续实践，而不是一组具体任务。

> 💡 **译注**：为什么强调「上下文敏感」？因为「弹性」这个词没有绝对标尺，只有相对参照系。同一个事件（Pod 被驱逐）在平台视角下是「自愈成功」，在业务视角下可能是「P99 延迟飙到 3 秒」。混沌实验的价值就在于它把两个视角对齐：你声明一个稳态假设（比如「错误率 < 1% 且 P99 < 200ms」），然后注入故障，由实验去判定假设是否成立——判定标准必须来自业务指标，而不是「Pod 是否 Running」。这也是 Litmus 把 `ChaosResult` 做成 CR 的原因：结论要能被机器读取，才能进流水线做门禁。

### 弹性的重要性

下图展示的是应用弹性的依赖栈：

```
     ┌──────────────────────────────────────┐
     │  业务应用（容器内）                    │  ← 故障在这里表现为用户可见的失败
     ├──────────────────────────────────────┤
     │  CoreDNS / Envoy / Istio / Prometheus │  ← 季度级升级
     │  数据库 / 中间件                       │
     ├──────────────────────────────────────┤
     │  Kubernetes 控制面与节点               │  ← 至少每季度一次升级
     ├──────────────────────────────────────┤
     │  物理基础设施：VM / 裸金属 / 混合      │  ← 故障的根源层
     └──────────────────────────────────────┘
```

（原文此处配图未随正文转载，上图按其描述重绘。）

在这个依赖栈的最底部是物理基础设施。Kubernetes 可以运行在多种基础设施之上，从虚拟机到裸金属，以及它们的组合。平台在物理层面的特性，会成为运行于容器内的应用的故障来源——也就是上面这张图最顶端的位置。下一层依赖是 Kubernetes 本身。像 Linux 这类平台软件一年才变一次的时代已经过去了，至少在接下来几年里，你得预期 Kubernetes 每季度都有升级。每一次升级都必须仔细测试，确保升级后的软件解决了预期问题、且没有引入任何破坏性场景。在 Kubernetes 之上，还有 CoreDNS、Envoy、Istio、Prometheus、数据库、中间件等云原生环境运转所必需的服务，它们同样会经历频繁升级。

看上述事实你会发现：**应用的弹性其实更多取决于它底下的栈，而不是应用自身**。有可能出现的情况是，一旦应用稳定下来，这个跑在 Kubernetes 上的服务的弹性，有 90% 以上的时间取决于其他组件与基础设施。

因此，只要底层栈发生了变化，就值得验证一次应用弹性。**「持续验证」是关键。** 升级前的充分测试并不够，主要原因是你不可能在升级测试中考虑到所有类型的故障。这就引出了混沌工程的概念：**「持续验证服务是否对故障具有弹性」的过程，就叫混沌工程。** 基于上述理由，必须追求整个栈的弹性，也必须针对整个栈实践混沌工程。

### 在 Kubernetes 上实现弹性

实现弹性需要实践混沌工程。SRE 团队在迁移到 Kubernetes 的早期阶段就把混沌工程列为优先事项，这也被 Adrian Cockcroft 称为「Chaos First」原则。

混沌工程更像一种实践与信仰，而不是几个任务或步骤。但其基础构件仍然是下面这些。

如果这项实践要成为 Kubernetes 上 SRE 的自然选择，它就必须以云原生方式来做。云原生的基本原则是**声明式**。公开地、声明式地做混沌工程，并始终把社区放在心上，是「云原生混沌工程」的若干原则之一。

总之，在云原生混沌工程里，你会有一组混沌 CRD，混沌实验以自定义资源（custom resource）的形式提供，混沌通过众所周知的声明式 API 来管理。

## Litmus 项目介绍

Litmus 是面向 Kubernetes 的混沌工程框架。它提供 Kubernetes 开发者与 SRE 所需的一整套工具，让他们能以 Kubernetes 原生方式轻松开展混沌测试。项目把「声明式混沌」（Declarative Chaos）作为基础设计目标，并始终以社区为中心来扩充混沌实验。

Litmus 包含以下组件：

**Chaos Operator**
这个 operator 基于 Operator SDK 框架构建，负责管理混沌实验的生命周期。

**Chaos CRD**
主要有三个混沌 CRD——ChaosEngine、ChaosExperiment 与 ChaosResult。混沌的构建、运行与管理都通过上述 CRD 完成。ChaosEngine CRD 把目标应用与 ChaosExperiment CR 关联起来。由 operator 执行后，结果会存入 ChaosResult CR。

**混沌实验，即 ChaosHub**
混沌实验是 Kubernetes 上的自定义资源，这些自定义资源的 YAML 定义托管在公开的 ChaosHub（[https://hub.litmuschaos.io](https://hub.litmuschaos.io/)）上。

**Chaos Scheduler**
Chaos scheduler 支持对混沌实验做细粒度调度。

**Chaos metrics exporter**
这是一个 Prometheus metrics exporter。混沌指标——例如实验的数量、类型及其结果——会被导出到 Prometheus。这些指标与目标应用的指标结合，可以绘制出混沌对应用服务或性能所造成影响的图表。

**Chaos events exporter**
Litmus 对它采取的每一个混沌动作都会生成一条混沌事件。这些混沌事件存储在 etcd 中，之后被导出到事件接收端，用于关联分析或调试受混沌注入影响的服务。

**Portal**
Litmus Portal 是一个集中式 Web 门户，用于创建、调度与监控混沌工作流。一个混沌工作流就是一组混沌实验。混沌工作流可以从门户调度到远程 Kubernetes 集群上执行。SRE 团队可以共享这个门户，并通过它管理混沌。
注意：Litmus Portal 目前仍在开发中。

下图示意一次混沌实验的声明式执行链路：

{{< figure src="/images/posts/cncf/078-introduction-to-litmuschaos/01-flow.svg" caption="用户只声明 ChaosEngine，Operator 负责把 ChaosExperiment 变成实际的 Job 并并行执行，结果写回 ChaosResult CR；metrics 与 events 两个 exporter 分别把结论和过程送进 Prometheus 与 etcd，因此实验状态始终可从 API 读回，不依赖谁去盯着日志。" >}}

### Litmus 的使用场景

混沌测试可以在 DevOps 周期的任何位置进行，其范围从 CI 流水线一直到生产环境。在开发流水线里，你可能只跑针对正在开发的应用的混沌测试。随着向运维或生产推进，你会预期大量需要抵御的失败场景，因此混沌测试的数量会显著增长。

Litmus 的典型使用场景包括：CI 流水线中的故障/混沌测试，staging 与生产环境中更多的混沌测试，Kubernetes 升级认证，升级后的服务验证，以及弹性基准评估等。

我们不断从 SRE 那里听到，引入混沌时往往会遭遇来自开发者和管理层的不少阻力。在混沌工程的实践中，从小规模的混沌测试开始，把收益展示给开发者和管理层，能建立起最初所需的信任。随着时间推移，测试数量与相应弹性也会增长。

混沌工程是一种实践。如上所述，随着时间推移，管理层的认可与 SRE 的信心都会提升，他们会把混沌测试推进到生产。这个过程也会提升弹性指标。

### Litmus 架构

Litmus 的架构把「声明式混沌」与「混沌的可伸缩性」作为两个重要设计目标。Chaos Operator 监听 ChaosEngine CR 的变化，并针对目标上的每个实验启动一个混沌实验 Job。多个混沌 Job 可以并行运行。结果以 CR 的形式被方便地存储起来，因此你不必操心去追踪某个实验的结果——它们始终在 Kubernetes 的 etcd 数据库中可查。Chaos metrics scraper 也是一个 deployment，它从 etcd 数据库中的 ChaosEngine 与 ChaosResult CR 抓取混沌指标。以上描述的是 Litmus 在单个集群内执行混沌的情形。

为了可伸缩性与更深的混沌，一组混沌实验会被组合成一个工作流，通过 argo workflow 执行。混沌工作流的构建与管理在 Litmus portal 上完成，在目标 Kubernetes 集群上运行。Portal 还包含直观的混沌分析能力。同时，Portal 通过一个名为 myhub 的私有 chaoshub，为团队提供便捷的新混沌实验开发体验。

### 安全考量

混沌在设计上就是破坏性的。必须小心谁能引入混沌、以及在哪里引入。Litmus 提供多种配置来通过策略控制混沌，其中一些是：

- **Annotations**：可以在应用级别启用。启用时（这也是默认设置），目标应用需要被打上 “chaos=true” 注解。
- **ServiceAccounts**：RBAC 可以在每个实验级别配置。每个实验可能需要不同的权限，取决于引入的混沌类型。

不过，Litmus 也可以在 Admin 模式下运行：混沌实验本身在 Litmus 命名空间中运行，并且有一个具备 admin 权限的 service account 绑定到 litmus 上。只有在你为了学习目的或纯开发环境使用 Litmus 时，才推荐这个模式。在 staging 与生产环境，建议以 namespace 模式运行 Litmus。

> 💡 **译注**：为什么 Admin 模式危险？因为混沌实验的本质是「以集群身份执行破坏性动作」——删 Pod、kill 容器、填满磁盘、切断网络。如果它持有 cluster-admin，那么任何能创建 ChaosEngine 的人（包括一个被投毒的 CI job、或一个模板写错的 Helm release）就等价于获得了集群管理员权限；一个 `target: namespace` 填错，伤害面就从单个命名空间扩到全集群。namespace 模式下实验被限制在自己的命名空间内，RBAC 也按实验粒度授予，于是「谁能引入混沌、能弄坏什么」变成了可审计的边界。

### 混沌实验的解剖

Litmus 中的混沌实验在设计上追求灵活与可扩展。一些可调项包括：

- 混沌参数，例如混沌间隔、频率。
- 混沌库本身。有时不同的混沌库都能完成某个特定混沌动作，这时你可以选择自己偏好的库。例如，Litmus 支持用 Native-Litmus、PowerfulSeal 和 ChaosToolkit 来执行 pod-delete。这个模型允许你在已经使用某些混沌工具的情况下继续沿用 Litmus 框架，并把它们原样利用起来。

Litmus 实验还包含稳态检查与混沌后检查，它们可以在实施混沌时按你的需求调整。

### LitmusChaos 实验

混沌实验是 Litmus 的核心部分。我们预期这些实验会被持续调优，并通过 ChaosHub 增加新的实验。

有一组实验被归类为**通用（generic）**实验，覆盖任何通用 Kubernetes 资源或物理组件的混沌。
另一组称为**应用专属（application-specific）**混沌实验，覆盖与具体应用逻辑相关的混沌。我们鼓励云原生应用的维护者与开发者把他们自己的失效路径测试分享到 ChaosHub，这样他们的用户就能通过 Litmus 在生产或 staging 中运行同样的实验。

Hub 目前大约有 32 个实验。其中一些重要的实验是：

| 实验名称 | 说明 |
| --- | --- |
| 节点优雅丢失/维护（drain、通过 taint 驱逐） | 通过优雅驱逐把 K8s 节点强制置为 NotReady 状态 |
| 节点资源耗尽（CPU、Memory Hog） | 压满 K8s 节点的 CPU 与内存 |
| 节点非优雅丢失（kill kubelet、docker 服务） | 因服务丢失导致的非优雅驱逐，把 K8s 节点强制置为 NotReady 状态 |
| 磁盘丢失（EBS、GPD） | 卸载 EBS/GPD PV 或其承载存储 |
| DNS 服务中断 | kill DNS Pod，或删除集群 DNS Service |
| Pod Kill | 随机删除属于某个应用的 Pod |
| Container Kill | 对应用 Pod 的容器发送 SIGKILL |
| Pod 网络故障（延迟、丢包、损坏、重复） | 导致微服务访问出现丢包的网络包故障 |
| Pod 资源故障（CPU、Memory hog） | 模拟应用 Pod 内资源使用量尖峰 |
| 磁盘填满（临时盘、持久盘） | 填满临时或持久存储的磁盘空间 |
| OpenEBS | 对 OpenEBS（面向 K8s 的容器化存储方案）控制面与数据面组件施加混沌 |

### 创建你自己的实验

ChaosHub 提供可即用、并可按需调优的实验。这些实验能覆盖你最初的混沌工程需求，帮你入门这项实践。很快你就会需要开发针对自己应用的 LitmusChaos 实验，而 Litmus 为此提供了易用的 SDK。Litmus SDK 支持 GO、Python 和 Ansible。使用该 SDK，你可以通过几步创建新实验的骨架，然后开始添加自己的混沌逻辑。加入混沌逻辑以及实验前/实验后检查，你的实验就完整了，可以在 Litmus 基础设施上使用。

### 监控混沌

仍在开发中的 Litmus Portal 正在增加许多图表，用于监控混沌实验、工作流并解读其结果。目前你可以使用导出到 Prometheus 的混沌指标，把混沌事件直接画到你现有的应用监控图表上。下图是一个把混沌注入微服务演示应用 “sock-shop” 的示例，红色区域表示混沌注入。

### 如何开始？

三步就能创建你的第一个混沌实验。

1. 通过 helm 安装 Litmus
2. 从 ChaosHub 选择你的应用与混沌实验（例如一个 pod-delete 实验）
3. 创建一个 ChaosEngine manifest 并运行它

可以读这篇博客，它给出了在一个演示应用上体验 Litmus 的快速入门指南：<https://dev.to/uditgaurav/get-started-with-litmuschaos-in-minutes-4ke1>

### 路线图

Litmus 项目的路线图汇总在 <https://github.com/litmuschaos/litmus/blob/master/ROADMAP.md>。

每月的社区会议用来收集社区反馈，并据此为下个月或下个季度的路线图排优先级。混沌工作流的管理与监控是当前正在积极开发的功能之一。Litmus 的长期路线图是把应用专属实验加入 Hub，以覆盖 CNCF 全景的整个谱系。

### 参与 LitmusChaos

贡献指南在这里：<https://github.com/litmuschaos/litmus/blob/master/CONTRIBUTING.md>

Litmus portal 正在积极开发中，大量新的混沌实验也是如此。浏览我们的路线图或 issue，看看有没有与你兴趣相符的内容。如果没有，没问题——加入 Kubernetes slack 上的 #litmus 频道，打个招呼就行。

### 社区

- 每月同步会安排在每月第三个周三。参加这个会议可以在线与维护者交流，也可以讨论你的贡献能怎么帮上忙，或为某个 issue、功能请求争取优先级。
- 项目鼓励开放沟通与开放治理。我们设立了特别兴趣小组（SIG），让贡献者可以在自己感兴趣的领域参与。见 <https://github.com/orgs/litmuschaos/teams?query=SIG>
- 社区交流发生在 Kubernetes slack 的 #litmus 频道。加入方式：[https://slack.litmuschaos.io](https://slack.litmuschaos.io/)
- 贡献者交流发生在 Kubernetes slack 的 #litmus-dev 频道。加入方式：[https://slack.litmuschaos.io](https://slack.litmuschaos.io/)

## 结论

Kubernetes SRE 可以借助 `Chaos-First` 原则与云原生混沌工程原则，逐步获得弹性的提升。Litmus 是一套框架与工具集，帮你起步并一路完成这项使命。

## 总结

- 混沌工程的核心不是「制造故障」，而是「持续验证稳态假设」；没有明确的稳态假设，实验就退化成随机破坏。
- 弹性的最大杠杆在应用下面的栈：Kubernetes 每季度升级、周边组件频繁升级，因此「升级前后各验证一次」比「一次性充分测试」更现实。
- 声明式模型是关键取舍：ChaosEngine/ChaosExperiment/ChaosResult 三个 CRD 让实验可复用、结果可机读，这也是它能进 CI 做门禁的前提。
- 生产环境务必用 namespace 模式而非 Admin 模式，并把 Annotation 门禁（`chaos=true`）保留默认开启，避免误伤未标记的目标。
- 准入顺序建议由小到大：先在 CI/开发环境跑单个 pod-delete，有了可信度再进 staging 做网络与资源类故障，最后才考虑生产与 argo 工作流。
- 容易踩的坑：把 ChaosHub 的实验当成「装好就能跑」。每个实验的可调参数（间隔、频率、稳态检查、混沌后检查）都需要按目标应用调整，否则你可能在验证一个与应用无关的假设。

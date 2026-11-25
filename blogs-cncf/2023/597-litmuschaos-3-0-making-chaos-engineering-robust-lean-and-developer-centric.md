# LitmusChaos 3.0：让混沌工程更健壮、更精简、更开发者友好

> 原文标题：LitmusChaos 3.0: making chaos engineering robust, lean, and developer-centric
> 原文链接：https://www.cncf.io/blog/2023/11/07/litmuschaos-3-0-making-chaos-engineering-robust-lean-and-developer-centric/
> 发布日期：2023-11-07

---

## 核心要点

- LitmusChaos **3.0 正式 GA**，兑现了「在 KubeCon Chicago 2023 前后发布」的承诺；该项目于 2022 年 Detroit 的 KubeCon 上宣布这次重构，历时约一年。**不支持向后兼容**，需按新文档重装。
- **术语全面重命名**：Chaos Agents/Delegates → **Chaos Infrastructures**，Chaos Scenarios/Workflows → **Chaos Experiments**，原 Chaos Experiments → **Chaos Faults**；这是升级时最容易踩的坑。
- **UI 从 Material UI 换到 Harness UIcore**，新增 Environments 分组、Chaos Studio（可视化构建器 + 基于 Monaco Editor 的 YAML 编辑器），实验创建固定为「创建 → 调度 → 运行」三步。
- **韧性探针（Resilience Probe）升为一等公民**，支持 Http、CMD、K8s、Prom 四种类型，一次定义、多处复用，并成为创建实验的**必填**步骤。
- **per-node helper 替代 per-pod helper**：同一节点上的多个目标 Pod 共用一个临时特权 Pod 注入故障，显著降低多目标实验的资源开销。
- 能力边界向两端延伸：内置 **MongoDB Replica Set** 支持（Bitnami Mongo Helm chart，代码库得以使用事务），并首次引入 **ALFI 应用级故障注入**（Spring Boot 的延迟、异常、CPU/内存压力、应用终止，已上架 ChaosHub）。

## 导读

LitmusChaos 3.0 是这个项目加入 CNCF 之后最大的一次重构，它改的不只是功能，还有概念命名和整个执行面（execution plane）的部署方式——这也解释了为什么它不支持向后兼容。这篇文章是维护者自己写的发布说明，逐项列了 UX、探针、MongoDB 高可用、per-node helper、sidecar 注入、Spring Boot 应用级混沌、SDK 增强等改动。对已经用 2.x 的团队来说，最该先看的是「术语变更」和「per-node helper」两节：前者会让你现有的脚本和 YAML 全部失效，后者决定你多目标实验的成本曲线。读完你能判断该不该现在升、升级要改哪些东西。

---

作为社区来构建 LitmusChaos 3.0，背后的想法是做一个更健壮、更精简、更以开发者为中心的混沌工程平台，去贴合今天这个生态对「韧性」的理解。

在 KubeCon + CloudNativeCon North America（Detroit）2022 上，维护者宣布了一段历时约一年的旅程，目标是让混沌工程更具包容性、更有效。社区当时承诺要在 KubeCon Chicago 2023 之前让 3.0 GA 上线，而现在 11 月，3.0 已经上线，并且受到所有 LitmusChaos 社区成员的热情接纳。

在今年 10 月初宣布 LitmusChaos 3.0 之后，这篇博客将详细介绍 LitmusChaos 3.0，并说明社区接下来要做什么。

LitmusChaos 3.0 的发布是混沌工程社区珍视的一个里程碑，标志着这个项目自成为 CNCF 项目以来一次显著的进步。这个版本塞满了令人兴奋的新特性与增强，将帮助用户把混沌实验提升到新的水平。

下面我们深入看看 LitmusChaos 3.0 带来了什么。

## 快速上手

Litmus 3.0 引入了大量新特性与改进，这同时也意味着它不再支持与旧版本的向后兼容。要开始使用 Litmus 3.0，你有两种安装方式。第一种是通过 Helm，完整安装指引见 [Litmus 文档](https://docs.litmuschaos.io/docs/getting-started/installation)。另一种是直接在 Kubernetes 上安装，按 [readme](https://github.com/litmuschaos/litmus/tree/master/chaoscenter#installation-steps-for-litmus-300) 中的步骤操作。

成功安装 Chaoscenter 之后，下一个关键步骤是配置你的 Chaos Infrastructure，才能开始做混沌实验。你可以选择以 Cluster-wide 模式或 Namespaced 作用域来部署 Chaos Infrastructure。两种方式的详细说明见 [Litmus 文档](https://docs.litmuschaos.io/docs/user-guides/create-infrastructure)。

## 全新的用户体验

在 LitmusChaos 3.0 中，我们花了额外功夫把用户界面（UX）彻底重做了一遍。我们的目标是给用户一个更顺滑、更直观的体验，为此做了一个不小的动作：从传统的 Material UI 迁移到更现代的 [Harness UIcore 库](https://uicore.harness.io/)。采用 Harness UIcore 带来了一系列好处，其中包括更顺畅的用户旅程。此外它还提供了一大批有用组件，用户可以开箱即用地接入，比如 Step Wizard 和 Pipeline Studio。这些组件不仅增强了混沌实验的可视化效果，也让整体体验明显更好。

## 用 Environments 组织 Chaos Infrastructure

管理 Chaos Infrastructure 是一件挺让人头疼的事，尤其是当你需要跨不同集群和环境跑混沌实验的时候。LitmusChaos 3.0 引入了一个突破性的特性——Environments。这个特性让用户能更有效地梳理和组织自己的混沌基础设施。无论是生产环境还是非生产环境，Environments 都简化了整个流程，确保你对混沌实验有一个清晰、结构化的视图。跟混乱的基础设施堆放说再见，迎接有序的混沌工程。

下图是 Litmus 上的 Chaos Infrastructures 页面：

![Litmus 上的 Chaos Infrastructures 页面截图](https://www.cncf.io/wp-content/uploads/2023/11/image-20.png)

## Chaos Studio：简化实验调优

LitmusChaos 3.0 自豪地推出 Chaos Studio，这个强大的工具简化了微调混沌实验的过程。Chaos Studio 让用户可以轻松调整混沌参数与配置。它是一站式方案，同时提供可视化实验构建器和基于 Monaco Editor 的强大 YAML 编辑器。这种双形态让你能按自己希望的方式精确构造实验。Chaos Studio 的一个突出能力是可以在 UI 里直接挂上韧性探针（resilience probe）以及故障配置。Chaos Studio 遵循简单的三步流程来创建、调度、运行混沌实验。是时候告别繁琐的配置流程，拥抱精简的混沌工程了。

## 韧性探针成为一等公民

认识到韧性探针在混沌工程中的关键作用，LitmusChaos 3.0 把它们提升为「一等公民」。这一增强让韧性探针支持插件式架构——用户可以定义一次，然后在多个实验里复用。这套完整支持面向稳态（steady-state）校验，提升系统韧性。目前 Litmus 3.0 支持四种韧性探针：Http、CMD、K8s 和 Prom Probe。用户可以多次配置这些探针，保证灵活性与健壮性。更棒的是，用户可以方便地追踪这些探针被哪些故障引用、怎么被使用。韧性探针的加入已成为实验创建流程中的必填步骤，这意味着 Chaos Engineering 正式转向以韧性为驱动的做法。

> 💡 **译注**：为什么把探针「升为一等公民」比它听起来重要？混沌实验的本质是一个假设检验：「注入这个故障后，系统是否仍然满足稳态」。没有探针，实验的结论只能靠人肉看监控、凭感觉判断成功失败；有了探针，实验才能自动给出客观判据。Litmus 把探针做成可复用的独立资源，并且让 ChaosResult 记录每个探针的 verdict，等于把「实验是否通过」从主观观察变成了可集成的信号——这也是它能接进 CI/CD 做门禁的前提。

## 支持 MongoDB 高可用

LitmusChaos 3.0 的一大亮点是开箱即用的 MongoDB Replica 支持。用户现在可以通过 Bitnami Mongo 用 Helm 安装 MongoDB Replica，把混沌工程无缝集成到自己的 MongoDB 基础设施中。这项支持让代码库可以使用事务，从而消除不一致，并确保 MongoDB 的高可用。混沌工程的覆盖面现在延伸到了 MongoDB，把韧性放在最前面。

## 术语变更

我们相信清晰与一致很重要。在这个版本里，我们调整了术语，让命名更好地反映功能：

- **Chaos Agents/Delegates** 现在称为 **Chaos Infrastructures**。
- **Chaos Scenarios/Workflows** 现在称为 **Chaos Experiments**。
- **Chaos Experiments** 改名为 **Chaos Faults**。

下图示意 3.0 的术语层次与各层职责，升级时对照它改脚本最省事：

{{< figure src="/images/posts/cncf/597-litmuschaos-3-0-making-chaos-engineering-robust-lean-and-developer-centric/01-terminology.svg"
    caption="LitmusChaos 3.0 的四层结构：ChaosCenter 是控制面，Chaos Infrastructure 是被托管的执行面，Chaos Experiment 是把多个 Chaos Fault 串起来的编排，Chaos Fault 才是一次具体的故障注入。" >}}

## API 重构与代码架构改进

在幕后，我们投入了大量资源来改善开发者体验。大规模的 API 重构、后端单元测试的补充、以及代码架构的增强，让开发者更容易为 LitmusChaos 生态做贡献。我们邀请开发者和混沌工程爱好者来看看这些改动，加入我们这个不断演进的社区。

## Chaos Agent（Delegate）的 Helm Chart

这是 Litmus 社区里被广泛要求的一个特性：Chaos Agent 的 Helm chart 简化了执行面的搭建，大幅缩短了开始跑实验前的准备时间。对于正在自动化测试环境配置、或者在构建自助服务平台的人来说，这一点尤其有用——用户和开发者可以用这个 chart 创建自己的可用混沌实例。

## 用即时（Just-In-Time）per-node helper 扩展实验规模

Litmus 的独特之处在于它能即时启动并限制特权 Pod 的执行，这些 Pod 在 Litmus 社区里通常被称为「helper」。在混沌执行期间，这些 helper 负责诸如操纵 cgroups、注入网络规则之类的动作。过去，每个目标 Pod 都要启动一个 helper Pod，这会导致资源消耗上升，尤其是在同时针对多个目标做混沌实验时。为了优化这一点，Litmus 引入了 per-node helper 模型，可以对给定节点内的所有 Pod 执行故障注入，同时依然保持它的临时性。

下图对比两种 helper 模型在同一节点上的开销差异：

{{< figure src="/images/posts/cncf/597-litmuschaos-3-0-making-chaos-engineering-robust-lean-and-developer-centric/02-helper-model.svg"
    caption="同一节点 3 个目标 Pod 的场景：2.x 的 per-pod 模型需要 3 个特权 helper Pod，3.0 的 per-node 模型只需 1 个，注入动作从该 helper 下发到节点上的全部目标。" >}}

## 更强的调试能力：错误输出与探针 verdict

社区反馈显示，解读实验结果带有主观性，而且常常塞不进 ChaosResult 状态资源所提供的二元 pass/fail 分类。用户发现 verdict 这个属性更适合放在探针上——探针可以给出二元结果：证实或证伪一个假设。因此，每个探针的状态需要提供更多关于失败的信息，让人不必翻日志就能理解 verdict。用户经常需要把这部分信息提取出来、在别处展示。这促成了 ChaosResult 资源的增强，尤其是 probe schema，现在它提供了更好的调试能力，也更好地支持解读与集成。

## 实验 Pod 支持 Sidecar

LitmusChaos 平台的高级用户要求能在实验 Pod 资源里加入 sidecar，主要目的是把日志转发到自定义的 sink。ChaosEngine schema 已经增强，允许用户向 chaos-runner、experiment 和 helper Pod 注入 sidecar。这个特性包含了必要的保护措施，防止容器启动与终止期间出现竞态条件。

## 面向 Spring Boot 的应用级混沌实验

LitmusChaos 传统上聚焦于基础设施混沌（这仍然是至关重要的一类混沌），但平台内对 ALFI（Application Level Fault Injection，应用级故障注入）支持的需求一直在增长。为回应这一需求，Litmus 朝这个方向迈出了第一步：引入对 Spring Boot 混沌的支持，覆盖延迟、异常、CPU/内存压力和应用终止。这些新特性现在已上架 ChaosHub，把平台能力扩展到了应用级混沌。

## Litmus SDK 的增强

Litmus 3.0 带来了增强的软件开发工具包（SDK），用于简化集成、支持无缝的自定义实验构建。这个 SDK 让用户可以按需创建、修改、定制自己的混沌实验，进一步扩展了平台的通用性。此外，Litmus 3.0 对在多种平台上引导（bootstrap）实验提供了广泛支持，包括 Azure、GCP、AWS 和 VMware。这种多平台兼容性确保用户能在多样化的环境中开展混沌工程实践，使其更易获取、更能适配各自独特的基础设施要求。

## 未来路线图

我们坚持每月发布一次的节奏，因此在接下来的更新里，会带来一系列改进、缺陷修复和令人兴奋的新特性。下面是你可以期待的预览：

1. **停止混沌实验运行**：3.0 发布后我们收到了社区的宝贵反馈，建议增加一个选项来停止正在运行的实验。对于持续时间较长的实验，这个特性尤其有用，能给用户更大的控制权和灵活性。
2. **切换 Cron 实验**：另一个来自用户的需求是能够启用/禁用基于 cron 的实验。这个特性源于社区反馈，将并入「停止实验」功能，使其更完整、更易用。
3. **加强代码库稳定性**：我们认识到确保代码稳定的重要性，为此将为后端和前端组件引入一系列单元测试。具体来说，我们会重点加强认证模块与前端的单元测试，提升代码库的可靠性。
4. 除了上述特性，你还可以期待在后续版本中看到大量其他增强与缺陷修复。我们致力于为你提供一个健壮、持续演进的混沌工程平台。敬请期待更多更新！

我们迫不及待想看到这个版本会激发怎样精彩的实验与创新。感谢你成为 LitmusChaos 社区的一员！

对即将到来的特性感到兴奋吗？

加入 [Litmus 社区](https://kubernetes.slack.com/messages/CNXNB0ZTN)（Kubernetes Slack 上的 #litmus 频道），把你的想法告诉我们！

发布说明：<https://github.com/litmuschaos/litmus/releases/tag/3.0.0>

---

## 总结

- 这是一次**语义层的重命名**，不只是加功能：Infrastructure（执行面）、Experiment（编排）、Fault（单次注入）三层被明确切开。升级前先按新术语重写 YAML 和 API 调用，否则会卡在命名不匹配上。
- **不向后兼容**是刻意的取舍。好处是概念模型干净了、UI 换了 UIcore、API 也重构过；代价是不能原地滚动升级，需要重装并按文档重新建 Chaos Infrastructure。
- **per-node helper** 是本次最有实际收益的运行时改动：多目标实验从「N 个特权 Pod」变成「每节点 1 个」，节点上的资源占用与准入压力都随之下降，但要注意 helper 是按节点共享的，故障注入的作用域判断要跟着调整。
- **韧性探针成为必填项**，意味着实验从「注入即结束」变成「注入 + 稳态校验」。这是把混沌实验接入 CI/CD 门禁的前置条件，也要求你提前想清楚每个实验的稳态指标。
- 体系上的两条延伸线：纵向到应用层（Spring Boot 的 ALFI，延迟/异常/CPU/内存/终止），横向到数据层（MongoDB Replica Set 高可用）。它们让 Litmus 的覆盖面不再局限于 Kubernetes 资源本身。
- 一句话概括：3.0 把 Litmus 从「一堆能注入故障的 YAML」重构成一个有明确分层、可复用探针、省资源的混沌工程平台。

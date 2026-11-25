# 2024 年的 LitmusChaos 混沌工程

> 原文标题：Chaos engineering in 2024 with LitmusChaos
> 原文链接：https://www.cncf.io/blog/2024/03/19/chaos-engineering-in-2024-with-litmuschaos/
> 发布日期：2024-03-19

---

## 核心要点

- LitmusChaos 的 operator 在 DockerHub 上总拉取量已突破 3000 万次，目前有 500 多家公司在使用或试用这个项目。
- 从 3.0.0 到 3.4.0 的四个版本里，最值得关注的功能是 3.1.0 引入的 **Stop Experiment**——可以中途叫停正在运行的混沌实验。
- 3.4.0 接入 OSS-Fuzz 做持续模糊测试，把安全侧的自动化引入了混沌平台自身的代码库。
- `litmusctl` 随 3.0.0 对齐了命令，并引入 promptUI 改善交互，同时补上了 environment 的 CRUD 能力。
- 两个真实用户案例都落在**预发环境**：Flipkart 用它验证故障切换与 runbook，Ericsson 用它做上线前的韧性测试。
- 项目自 2021 年起参与 LFX Mentorship，持续把学生贡献者引入 CNCF 生态。

## 导读

这篇是 LitmusChaos 的项目进展汇报，但里面有几个能直接拿来判断的信噪比很高的细节：版本区间（3.0.0 → 3.4.0）、两个大厂用户的实际用法（都在预发而非生产）、以及 `litmusctl` 从「能跑」到「好用」的改动。文章没有讲混沌工程的理论，讲的是这套工具在过去一年补了哪些洞——尤其是「实验跑飞了怎么停」这个长期痛点。如果你正在给 Kubernetes 平台选混沌工具，或者已经在用 Litmus 但没跟上版本，这篇能帮你快速对齐现状。

---

*本文为项目投稿，作者为 LitmusChaos 社区负责人 Prithvi Raj 与维护者 Saranya Jena。*

随着云原生社区采用越来越多的服务与部署，可靠性的理念已经演变为：把混沌工程视为一门必修课。

混沌工程已经成为实现韧性目标的首选路径。随着超过 96% 的组织采用 Kubernetes，LitmusChaos（一个最初为在 Kubernetes 环境中注入混沌而生的项目）的采用率也大幅增长。该项目的 operator 在 DockerHub 上的拉取量已超过 3000 万次，如今有 500 多家公司在使用或试用它。

LitmusChaos 维护者 Uma Mukkara 撰写的《[混沌工程成熟度模型](https://assets-global.website-files.com/6222ca42ea87e1bd1aa1d10c/635175610370b701afc5af86_Harness_Chaos_Engineering_Maturity_Model_ebook.pdf)》一书，阐述了混沌工程如何走向成熟，以及它今天在 DevOps 的鸿沟中处于什么位置。

在不断演进的混沌工程版图中，LitmusChaos 已成为向 Kubernetes 环境注入混沌的有力工具，让开发者得以发现应用的薄弱点、提升韧性。每一次发布，LitmusChaos 都在演进，引入新特性、修复缺陷、增强能力，进一步赋能在可靠性之路上前行的工程师。下面我们来看最新的用户故事、3.0.0 到最新版本之间的重要变化，回顾推动 LitmusChaos 前进的改进，以及一些以学生贡献者身份加入社区的 mentee 故事。

> “在云原生世界里，混沌工程正变得越来越民主化。所有人都在关注它。它不再是多年前由 Netflix 开创时那种封闭的、特定领域的实践。它已经超出了 SRE 的范畴。DevOps 工程师、软件开发人员、QA 从业者、云工程师，人人都在关注它，并试图把它变成一个日常实践。”
>
> —— Karthik S，LitmusChaos 维护者、Harness 首席软件工程师

## 最新的用户故事

### Flipkart

[Flipkart](https://github.com/litmuschaos/litmus/issues/www.flipkart.com) 是 Litmus Chaos 的使用者。除了使用核心功能，我们还基于 Litmus 构建了一个 VM 混沌平台。细节见我们在 Chaos Carnival 2024 上的演讲——[用开源工具为虚拟机构建混沌平台](https://www.youtube.com/watch?v=HteWci1RhTo)。

- 被 Litmus 施加混沌的应用／工作负载或基础设施
  - 运行在我们 Kubernetes 基础设施上的无状态服务
  - 运行有状态工作负载的虚拟机（使用基于 Litmus 构建的 VM 混沌平台）
- 为什么选择 Litmus，它如何帮到我们（用例简述）
  - 我们基于多种场景对主流开源混沌工具做了详尽分析，Litmus Chaos 在以下几点上胜出：
    - 良好的用户体验与界面
    - 稳定且安全的混沌基础设施
    - 详尽的文档与活跃的开源社区
    - 代码易于修改（我们为适配自身需求同时修改了后端与前端）
    - 开箱即用的 Kubernetes 原生实验
  - Litmus 帮助我们测试各种失败场景——这既有助于验证我们基础设施的故障切换能力假设，也有助于验证 runbook 与故障恢复流程
- 你是把它用在开发测试、CI/CD、预发／生产还是其他环节
  - 目前我们用在预发（pre-prod）基础设施上。
- 如果你希望把自己的名字（作为独立用户）或组织名加入 Adopters.md，请提供一个首选的联系方式，如 GitHub ID、Twitter ID、LinkedIn ID、网站等。
  - [www.flipkart.com](https://github.com/litmuschaos/litmus/issues/www.flipkart.com)
  - <https://github.com/Flipkart>

### Ericsson

- “我们在 Ericsson 使用 LitmusChaos 对应用做韧性测试，并借此了解它们在故障场景下的表现。
- 我们在预生产的 CI 测试阶段使用 LitmusChaos。
- LitmusChaos 易于使用，内置的故障场景提供了很好的功能覆盖；同时其架构允许在需要时轻松部署自定义故障。
- 它提供了便捷的手段去测试那些原本难以测试的场景。”

## 项目更新

从 3.0.0 到 3.4.0，每个版本基本对应一个具体痛点：

{{< figure src="/images/posts/cncf/765-chaos-engineering-in-2024-with-litmuschaos/01-release-timeline.svg"
    caption="LitmusChaos 3.0.0 → 3.4.0 的能力演进：主版本对齐命令行，随后依次补上实验可中止、测试覆盖与模糊测试。" >}}

### 修复缺陷

任何软件开发过程的首要关注点之一都是修 bug。LitmusChaos 带来了一系列缺陷修复，处理社区报告的问题，确保更顺畅的用户体验。这些修复增强了平台的稳定性与可靠性，让用户能够放心地执行混沌实验。

### 增加单元测试

健壮的测试是维持任何软件项目质量与可靠性的必要组成部分。在最近几个版本中，LitmusChaos 引入了一整套单元测试。这些测试验证各个组件的功能，在开发周期早期捕获潜在问题。有了新增的单元测试，LitmusChaos 得以继续维持高标准的代码质量与可靠性。

### Stop Experiment 功能

在混沌工程的实践中，控制混沌实验的能力至关重要。随着 LitmusChaos 3.1.0 引入 Stop Experiment 功能，用户对混沌注入获得了更强的控制力。该功能使用户能够中止正在进行的实验，提供了一种缓解意外后果、保障 Kubernetes 环境安全的机制。

> 💡 **译注**：这一点值得单独说。混沌实验的失败模式里最危险的不是「没注入成功」，而是「注入了但撤不回来」——比如网络延迟规则已经生效、Pod 一直在重启，而流量高峰来了。早期实践通常靠「设定实验时长，等它自己结束」，粒度粗而且不能应急。Stop Experiment 把终止权交给操作者，把实验从「一次性投放」变成「可中途收回」，这才是它能进入预发以外环境的先决条件。

### Litmus Chaos 集成 OSS-Fuzz

在软件工程世界里，安全与可靠性是相辅相成的。LitmusChaos 3.4.0 通过与 OSS-Fuzz 集成，在增强安全性方面迈出了重要一步。这一集成支持持续的模糊测试，识别代码库中的漏洞与弱点。通过主动应对潜在的安全威胁，LitmusChaos 强化了 Kubernetes 环境抵御未知挑战的韧性。

## LitmusCtl 的重要变化

### 面向 Litmus 3.0.0 更新的命令

随着 LitmusChaos 推进到 3.0.0 这个主版本，litmusctl 也调整了命令，以适配这一里程碑版本引入的变化与增强。这些更新确保了混沌实验平台与其命令行界面之间的无缝集成，使用户能够轻松用上新特性与新功能。

### 借助 promptui 库改善 UX

用户体验（UX）对任何命令行工具的采用与可用性都起着关键作用。在最近几个版本中，litmusctl 通过集成 promptUI 库经历了显著的 UX 提升。这一集成给用户带来更直观、更具交互性的体验，让命令行界面内的导航与操作更顺畅。

### 环境的 CRUD 操作

为回应用户反馈与不断演进的需求，litmusctl 为 environment 引入了 CRUD（创建、读取、更新、删除）操作。这一新增能力使用户可以直接从命令行管理混沌工程环境，简化了环境配置与维护的流程。

总之，从 LitmusChaos 3.0.0 到 3.4.0 的历程体现了对创新、可靠性与社区驱动开发的坚持。有了上述增强，LitmusChaos 继续赋能在追求韧性、容错系统的路上的工程师。随着混沌工程版图的演进，LitmusChaos 依然站在前沿，帮助组织拥抱混沌，并比以往更强地走出来。

### LFX Mentee 故事

LitmusChaos 自 2021 年起就是 LFX Mentorship 计划的一部分，帮助引导并吸引众多学生加入 CNCF 生态，不仅为 LitmusChaos，也为更广泛的项目做贡献。

LitmusChaos 的维护者与贡献者一直在持续投入，指导学生为 LitmusChaos 的各个子仓库做贡献。

下面是几个成功的 LitmusChaos LFX Mentee 故事的抢先看：

- <https://www.cncf.io/blog/2023/12/27/embarking-on-a-professional-growth-adventure-insights-from-my-lfx-mentorship-program-with-litmuschaos/>
- <https://www.cncf.io/blog/2023/09/08/discovering-chaos-my-lfx-mentorship-journey-with-litmuschaos/>
- <https://dev.to/namkyu1999/my-lfx-mentorship-journey-the-best-starting-point-for-contributing-to-open-source-4f35>

## 与 LitmusChaos 建立连接

如果你无法参加 KubeCon EU 2024，或者还没能与 LitmusChaos 社区建立联系，可以进一步了解 LitmusChaos 社区。

看看 [LitmusChaos 官网](https://litmuschaos.io/)。

LitmusChaos 社区在来自社区的出色贡献（issue、建议、PR）中持续成长，并期待更多成员加入、为项目的成长做出贡献。

加入 [**Kubernetes Slack**](https://slack.k8s.io/) 的 #litmus 频道，成为社区的一部分。通过参与社区来学习、提问和贡献。

查看 [**贡献指南**](https://github.com/litmuschaos/litmus/blob/master/CONTRIBUTING.md) 开始你的贡献之路。

## 总结

- **版本主线是 3.0.0 → 3.4.0**，四个小版本的分工很清晰：3.1.0 补「可中止」（Stop Experiment），3.4.0 补「安全左移」（OSS-Fuzz 集成），中间版本以缺陷修复与单元测试为主。
- **两个大厂案例都停在预发环境**，这是判断当前混沌工程落地水位最实在的参照：先在预发验证故障切换假设和 runbook，再谈生产。
- **Stop Experiment 是可用性分水岭**：没有它，实验只能靠预设时长自然结束；有了它，实验才具备在异常时被立即收回的能力。
- **`litmusctl` 的改进偏工程体验**：命令随 3.0.0 对齐、promptUI 提升交互、environment 支持 CRUD，目标是让环境管理不必再回到 Web 控制台。
- **provider 生态与人才培养并行**：LFX Mentorship 自 2021 年持续运转，社区贡献者的补充是这个项目能维持发布节奏的原因之一。

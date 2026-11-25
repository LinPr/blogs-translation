# 大规模把遗留应用现代化到 Kubernetes

> 原文标题：Modernize legacy applications to Kubernetes at scale
> 原文链接：https://www.cncf.io/blog/2023/05/23/modernize-legacy-applications-to-kubernetes-at-scale/
> 发布日期：2023-05-23
> 原文作者：Savitha Raghunathan（Red Hat 高级软件工程师）、John Matthews（Red Hat 高级首席软件工程师）

---

## 核心要点

- Konveyor 0.1 发布，目标是帮助把遗留 Java 应用现代化到 Kubernetes，首发功能包括静态代码分析、应用评估和迁移规划。
- 它的核心体验是「先看全景再下钻」：架构师能在整个应用组合层面看趋势，也能钻到某个应用的具体技术问题，看到受影响的源码行。
- 项目沉淀了一套经多年咨询项目验证的[方法论](https://github.com/konveyor/methodology)，与工具本身解耦，可单独使用。
- **Konveyor 不会自动重构你的代码**：v0.1 的定位是辅助 Migrator，未来才逐步扩展到生成 Kubernetes manifest、创建单元测试、探索单体拆分策略。
- 通过 Operator Hub 上的 Konveyor Operator 加 OLM 即可安装，可在任何 Kubernetes 集群（含 minikube）上做本地评估。

## 导读

这是一篇 v0.1 版本发布公告，但它值得一读的地方在于它划清了「工具能做什么」和「工具不能做什么」的边界。Konveyor 面向的是大批量遗留应用迁移这个具体场景：Enterprise Architect 需要知道整个应用组合里哪些应用最该先动，Migrator 需要知道某个应用具体哪几行代码在 Kubernetes 上会出问题。v0.1 只解决「看清楚」这一层，重构仍然要靠人。文章同时给出了安装路径、示例应用和参与社区的入口，适合正在评估迁移工具链的团队作为起点。

---

Konveyor 0.1 现已可用，用于帮助把遗留 Java 应用现代化到 Kubernetes。

Konveyor 团队很高兴宣布 Konveyor 0.1 的首个版本。这个版本包含静态代码分析、应用评估和迁移规划等令人期待的功能。想看看 Konveyor 的实际效果，可以看我们的 v0.1 概览视频：<https://youtu.be/2g5hLvRDA5Y>

## Konveyor 概览

[Konveyor](https://www.konveyor.io/) 是一个开源的应用程序现代化平台，帮助组织安全、可预期地把应用现代化到新技术上，初期聚焦于加速遗留应用向 Kubernetes 的迁移。

Konveyor v0.1 让企业架构师能够看清整个应用组合的高层趋势，然后下钻到某个应用的特定技术问题，并看到涉及的确切源码行。

Konveyor 的后续版本将不止于呈现信息，而会覆盖现代化旅程的各个方面，包括生成 Kubernetes manifest、创建单元测试，以及探索单体拆分的策略。

## 方法论

该项目的设计融入了多年咨询项目经验——这些项目成功帮助大量公司把既有应用迁移到 Kubernetes 等新技术上。那些带来成功、可预期、安全的现代化项目的模式与流程，被提炼成了[我们的方法论](https://github.com/konveyor/methodology)。使用 Konveyor 并不要求必须采用这套方法论，但它仍然公开可用，用来指引那些没有偏好方法论、正要踏上自己现代化旅程的人。

## 统一体验

该方案提供了一个[统一体验（Unified Experience）](https://github.com/konveyor/enhancements/tree/master/enhancements/unified_experience)，服务于多种角色：管理现代化项目的企业架构师，以及执行具体重构开发工作的迁移者（Migrator，即开发者）。

这套体验围绕四点展开：

1. 在**呈现信息**方面覆盖整个应用组合，既能看高层趋势，也能深入具体技术问题并查看受影响的源码
2. 帮助企业架构师就现代化项目做出**更明智的决策**
3. 通过与外部工具集成来**规划和管理工作**，支持任务创建与自定义的进度视图
4. **执行现代化工作**，辅助负责重构的 Migrator。Konveyor 不会是那种自动重构源码的魔法方案，但它会通过自动化 Dockerfile 生成、Kubernetes Manifest 生成、单元测试生成，以及在可能时执行重构 recipe，来帮助 Migrator 完成现代化工作

下图是这四点串起来的关系：

{{< figure src="/images/posts/cncf/407-modernize-legacy-applications-to-kubernetes-at-scale/01-unified-experience.svg"
    caption="Konveyor 的 Unified Experience：先在整个应用组合上呈现事实，据此决策与规划，最后由 Migrator 执行重构；v0.1 主要落在前两段，执行阶段的自动化是后续版本的方向。" >}}

关于统一体验的更多信息，可以在上游仓库中找到：

<https://github.com/konveyor/enhancements/tree/master/enhancements/unified_experience>

## 快速上手

我们把 [Konveyor Operator](https://operatorhub.io/operator/konveyor-operator) 发布在 <https://operatorhub.io/> 上，用来帮助管理和发现 Konveyor 的安装，它可以通过 [Operator Lifecycle Manager](https://olm.operatorframework.io/docs/getting-started/) 安装到任何 Kubernetes 集群。

我们提供了如何在本地用 minikube 安装以进行评估的说明：

1. 按以下说明准备好 minikube 并安装 Konveyor
   1. <https://github.com/konveyor/tackle2-operator#installing-olm-support>
2. 走一遍对一个 Java 应用执行分析的引导示例
   1. <https://github.com/konveyor/example-applications/tree/main/example-1>

如果你遇到问题或有功能需求，请在[这里](https://github.com/konveyor/tackle2-operator/issues/new)提 issue。你的反馈和贡献对改进 Konveyor 很有价值。

## 参与进来

我们正在组建一个[由领域专家组成的用户组](https://github.com/konveyor/community/tree/main/ug-migration-experience)，用来分享现代化项目的用例与经验，以改进 Konveyor 及其[规则](https://github.com/konveyor/analyzer-lsp/blob/main/docs/rules.md)。如果你愿意分享自己的用例和项目反馈，欢迎加入。

> 💡 **译注**：这里的「规则（Rules）」是 Konveyor 分析引擎的核心资产，本质是一组「代码模式 → 问题 → 建议改法」的匹配规则。之所以把它单独放在一个仓库里、并邀请用户组共建，是因为迁移知识高度依赖具体技术栈和企业实践——工具厂商无法穷举，只有真正做过迁移的人才知道哪条规则该长什么样。这也是它和「通用 linter」的根本区别。

- <https://github.com/konveyor/community/tree/main/ug-migration-experience>

想了解 Konveyor 的最新消息，可以参加我们的[社区会议](https://github.com/konveyor/community#konveyor-community-meetings)，在那里你能了解即将推出的功能并分享自己的见解。此外，你还可以订阅我们的[邮件列表](https://groups.google.com/g/konveyorio)获取最新动态，或者在 [kubernetes.slack.com](https://kubernetes.slack.com/) 的 [#konveyor](https://kubernetes.slack.com/archives/CR85S82A2) 频道找到我们。

我们要向贡献者致谢——是你们的辛勤工作和投入让这个版本得以发布。感谢你们的支持与贡献！

---

## 总结

- **v0.1 解决的是「看清楚」，不是「改好」。** 静态分析、评估、规划三件事让团队知道该动哪些应用、哪些代码行会出问题，重构本身仍然是人来做。
- **双角色设计是它的关键取舍。** 架构师需要组合级视图，Migrator 需要源码级细节，同一个界面服务两种粒度，这是 Konveyor 与传统代码扫描工具的区别。
- **方法论与工具解耦。** 项目把多年咨询经验沉淀成公开的方法论文档，即使不用 Konveyor 也能照着走，这降低了采纳门槛。
- **规则库是长期价值所在。** 迁移知识依赖具体技术栈与企业实践，因此项目用用户组共建规则，而不是由厂商闭门维护。
- **安装路径标准化。** 通过 Operator Hub + OLM 分发，配合 minikube 本地评估，意味着可以低成本先验证再推广。

一句话概括：Konveyor 把「大规模迁移遗留应用」这件靠人肉经验的事，拆成了可呈现、可规划、可协作的工作流，但最后一公里的代码重构仍属于工程师。

# Headlamp 2025 年度回顾：项目亮点

> 原文标题：Headlamp in 2025: Project Highlights
> 原文链接：https://kubernetes.io/blog/2026/01/22/headlamp-in-2025-project-highlights/
> 发布日期：2026-01-22
> 原文作者：Evangelos Skopelitis（Microsoft）

---

## 核心要点

- Headlamp 在 2025 年正式加入 Kubernetes SIG UI，路线图与设计讨论并入核心社区流程。
- Linux Foundation 导师计划的 7 名学员交付了 KEDA 与 Karpenter 插件、Gateway API 资源关系图、集群内插件管理、Kubernetes API 后端缓存等能力。
- 新增多集群视图、Projects（跨 namespace 甚至跨集群的应用视图）、任务栏 Activities、Advanced Search 与更丰富的资源地图。
- 桌面端启动速度最高提升 60%，并补齐 OIDC PKCE、Helm chart 安全上下文加固、内置 AI Assistant 与插件目录。
- 插件生态新增 Minikube、Karpenter、KEDA，以及社区维护的 Gatekeeper 与 KAITO 插件；同时提供 i18n 文档与 4 个示例插件。

## 导读

Headlamp 是 Kubernetes 官方社区里的可扩展 UI 项目，2025 年对它是「从可用工具走向平台」的一年：治理上并入 SIG UI，功能上补齐多集群、Projects、Activities 这类面向真实运维工作流的视图，工程上把桌面启动、可访问性与插件开发体验都推了一轮。这篇回顾按「里程碑 → 新功能 → 插件生态 → 安全」的顺序盘点全年变化，并在最后给出参与方式。如果你正在为团队挑选或自建 Kubernetes 控制台，这份清单可以直接当功能对照表用。

---

Headlamp 在 2025 年走了很远。项目持续成长——覆盖到更多平台上的团队，通过插件支撑起新的工作流与集成，也迎来了更广泛的社区协作。

我们想借这个机会分享一些进展，回顾 Headlamp 在过去一年里的演进。

> 💡 **译注**：为什么「加入 SIG UI」值得单独拿出来讲？Kubernetes 的 UI 长期是分裂的：官方 dashboard 功能有限，各家发行版自带一套自研控制台，社区插件散落在不同仓库。Headlamp 并入 SIG UI 意味着它的 API、插件模型与路线图要接受社区治理流程的约束——好处是「中立的可扩展 UI」这个定位更可信，插件作者不必担心被单一厂商绑定；代价是迭代速度受治理节奏影响。这也解释了后文为什么把大量篇幅花在插件开发文档和 i18n 上：SIG 项目必须让外部贡献者能低成本上手。

## 更新

### 加入 Kubernetes SIG UI

今年是项目的一个重要里程碑：Headlamp 现在正式成为 Kubernetes [SIG UI](https://github.com/kubernetes/community/blob/master/sig-ui/README.md) 的一部分。这一举措让路线图与设计讨论更贴近 Kubernetes 核心社区，也强化了 Headlamp 作为该项目「现代化、可扩展 UI」的角色。

作为其中的一部分，我们也一直在分享如何让 Kubernetes 对更广泛的受众更易上手，包括做客 [Enlightening with Whitney Lee](https://www.youtube.com/watch?v=VFOSyKVOPxs)，以及在 [KCD New York 2025 上的演讲](https://www.youtube.com/watch?v=Q7cbT2UBfE0)。

### Linux Foundation 导师计划

今年我们很高兴通过 Linux Foundation 的导师计划与多位学生合作，而我们的学员已经在 Headlamp 上留下了可见的印记：

- [**Adwait Godbole**](https://github.com/adwait-godbole) 构建了 KEDA 插件，在 Headlamp 中增加了一个界面，用于查看和管理 ScaledObjects、ScaledJobs 等 KEDA 资源。
- [**Dhairya Majmudar**](https://github.com/DhairyaMajmudar) 为 Headlamp 搭建了一套基于 OpenTelemetry 的可观测性栈，把 metrics、logs 与 traces 串起来，让项目更容易监控和排障。
- [**Aishwarya Ghatole**](https://www.linkedin.com/in/aishwarya-ghatole-506745231/) 主导了 Headlamp 插件的 UX 审计，识别出可用性问题，并针对插件用户提出了设计改进建议与用户画像。
- [**Anirban Singha**](https://github.com/SinghaAnirban005) 开发了 Karpenter 插件，为 Headlamp 提供一个专注于 Karpenter 自动扩缩资源与决策的视图。
- [**Aditya Chaudhary**](https://github.com/useradityaa) 改进了 Gateway API 支持，现在你可以在资源地图上看到网络关系，同时改进了对许多新 Gateway API 资源的支持。
- [**Faakhir Zahid**](https://github.com/Faakhir30) 完成了在集群内部署 Headlamp 时[管理插件安装](https://headlamp.dev/docs/latest/installation/in-cluster/#plugin-management)的便捷方式。
- [**Saurav Upadhyay**](https://github.com/upsaurav12) 为 Kubernetes API 调用做了后端缓存，降低 API server 的负载并提升 Headlamp 的性能。

## 新变化

### 多集群视图

管理多个集群并不容易：团队往往要在不同工具之间来回切换，想看「什么跑在哪里」时就丢失了上下文。Headlamp 用一个统一视图并排对比各集群来解决这个问题。这样更容易理解跨环境的工作负载，也减少了到处找资源的时间。

### Projects

Kubernetes 应用常常横跨多个 namespace 和多种资源类型，排障就像在拼一幅拼图。我们新增了 **Projects**，提供一个以应用为中心的视图，把跨多个 namespace——甚至跨集群——的关联资源聚合在一起。这样你可以收敛资源散落的问题、更快排障，并直接协作，而不必翻 YAML 或集群级的资源列表。

变化：

- 新增 "Projects" 功能，可把 namespace 归组成以应用或团队为中心的项目
- 可扩展的 Projects 详情视图，插件可以用自己的 tab 和操作来自定义

下图把这些新视图放在一起看，它们其实构成了从「一次任务」到「API 调用」的层次：

{{< figure src="/images/posts/kubernetes/703-headlamp-in-2025-project-highlights/01-view-layers.svg"
    caption="Headlamp 2025 的视图分层：Activities 承载「一次任务」，Projects 把跨 namespace/跨集群的资源归组为应用，地图层与多集群视图提供横向关联，插件层在核心 UI 之上叠加能力。" >}}

### 导航与 Activities

Kubernetes 的日常运维往往意味着在多个集群之间来回应付 logs、终端、YAML 和 dashboard。我们重新设计了 Headlamp 的导航，把这些当作一等公民的 "activities" 对待：可以一直开着，随时回来，而不是一点开别处就丢失的一次性视图。

变化：

- 新的任务栏/activities 模型，可以把 logs、exec 会话和详情固定为持续存在的活动
- 活动总览，带 "Close all" 操作和集群信息
- 表格支持多选与全局过滤

感谢 [Jan Jansen](https://github.com/farodin91) 和 [Aditya Chaudhary](https://github.com/useradityaa)。

### 搜索与资源地图

生产环境出问题时，通常头两个问题是「它在哪？」和「它连着什么？」。我们升级了搜索和地图视图，让你能更快地从高层症状定位到正确的对象集合。

变化：

- 新增 Advanced Search 视图，支持对 Kubernetes 对象做丰富的、基于表达式的查询
- 改进全局搜索：能理解 label 与多个搜索项，甚至能根据搜索结果切换当前 namespace
- Network 部分支持 EndpointSlice
- 更丰富的资源地图，现在包含 Custom Resource 与 Gateway API 对象

感谢 [Fabian](https://github.com/faebr)、来自 Swisscom 的 [Alexander North](https://github.com/alexandernorth) 和 [Victor Marcolino](https://github.com/victormarcolino)，以及 [Aditya Chaudhary](https://github.com/useradityaa)。

### OIDC 与认证

我们在让 OIDC 配置更清晰、更健壮上投入了实打实的工作，尤其是针对集群内部署的场景。

变化：

- 通过 OIDC 认证的用户，其用户信息显示在顶栏
- 支持 PKCE，认证流程更安全；同时加固了 token 刷新处理
- 补充了使用 `-oidc-use-access-token=true` 的 access token 文档
- 改进对 AKS、EKS 等公共 OIDC client 的支持
- 新增指南：[在 AKS 上用 OAuth2Proxy 配合 Azure Entra-ID 部署 Headlamp](https://headlamp.dev/docs/latest/installation/in-cluster/aks-cluster-oauth/)

感谢 [David Dobmeier](https://github.com/daviddob) 和 [Harsh Srivastava](https://github.com/HarshSrivastava275)。

### App Catalog 与 Helm

我们拓宽了通过 Headlamp 部署和获取应用的途径，特别是支持 vanilla Helm 仓库。

变化：

- 能力更强的 Helm chart：可选的后端 TLS 终止、PodDisruptionBudget、自定义 pod label 等
- 改进格式，并补上 Helm chart 中缺失的 access token 参数
- 新增集群内 Helm 支持，带 `--enable-helm` 标志和一个 service proxy

感谢来自 Oracle 的 [Vrushali Shah](https://github.com/shahvrushali22) 和 [Murali Annamneni](https://github.com/muraliinformal)，以及 [Pat Riehecky](https://github.com/jcpunk)、[Joshua Akers](https://github.com/jda258)、[Rostislav Stříbrný](https://github.com/rstribrn)、[Rick L](https://github.com/rickliujh) 和 [Victor](https://github.com/vnea)。

### 性能、可访问性与 UX

最后，我们在那些每天都感受到、却通常上不了头条的地方花了很多时间：启动时间、列表视图、日志查看器、可访问性，以及网络方面一些细小的 UX 细节。持续的可访问性自审也帮助我们找出关键问题，让 Headlamp 对所有人都更好用。

变化：

- 桌面端显著改进：应用加载最高快 60%，贡献者的 dev-mode 重载也快得多
- 大量表格与日志查看器打磨：排序顺序可持久化、行操作一致、复制名称按钮、更好的 tooltip，以及更宽容的日志输入
- 可访问性与本地化改进：修复缩放相关的布局问题、改善颜色对比、改进屏幕阅读器支持、扩展语言覆盖
- 对资源的控制更强：pod 的实时 CPU/内存 metrics、更丰富的 pod 详情，以及 secret 与 CRD 字段的行内编辑
- 文档与插件上手体验焕新，包括 "Learn" 板块和插件展示页
- 更完整的 NetworkPolicy UI 与网络相关的细节打磨
- 提供 nightly 构建，方便提前测试

感谢 [Jaehan Byun](https://github.com/jaehanbyun) 和 [Jan Jansen](https://github.com/farodin91)。

## 插件与可扩展性

现在发现插件更简单了——不必再在 Artifact Hub 和一堆 GitHub 仓库之间来回跳。访问我们专门的[插件页面](https://headlamp.dev/plugins)，那里有 Headlamp 认可插件的精选目录，以及精选插件的展示。

### Headlamp AI Assistant

管理 Kubernetes 往往意味着要记住大量命令、在多个工具间周旋。Headlamp 新的 AI Assistant 改变了这一点：它在 UI 里内置了一个自然语言界面。现在你不必再敲 `kubectl` 或翻 YAML，可以直接问「我的应用健康吗？」或「显示这个 deployment 的日志」，然后在上下文中拿到答案，从而加快排障、让新用户更快上手。更多信息见[这里](https://headlamp.dev/blog/2025/08/07/introducing-the-headlamp-ai-assistant/)。

### 新增插件

除了新的 AI Assistant，我们也在扩大 Headlamp 的插件生态，让你把更多工作流带进同一个 UI，集成包括 Minikube、Karpenter 等。

最新插件版本中的亮点：

- Minikube 插件，提供一个本地存储的单节点 Minikube 集群
- Karpenter 插件，支持 Azure Node Auto-Provisioning（NAP）
- KEDA 插件，更多信息见[这里](https://headlamp.dev/blog/2025/07/25/enabling-event-driven-autoscaling-with-the-new-keda-plugin-for-headlamp/)
- 社区维护的 [Gatekeeper](https://github.com/sozercan/gatekeeper-headlamp-plugin) 与 [KAITO](https://github.com/kaito-project/headlamp-kaito) 插件

感谢来自 Oracle 的 [Vrushali Shah](https://github.com/shahvrushali22) 和 [Murali Annamneni](https://github.com/muraliinformal)，以及 [Anirban Singha](https://github.com/SinghaAnirban005)、[Adwait Godbole](https://github.com/adwait-godbole)、[Sertaç Özercan](https://github.com/sozercan)、[Ernest Wong](https://github.com/chewong) 和 [Chloe Lim](https://github.com/chloe608)。

### 其他插件更新

除了新增插件，我们也花时间打磨大家已经在用的插件，重点是更顺畅的工作流以及与核心 UI 更好的集成。

变化：

- **Flux 插件**：适配 Flux v2.7，支持更新的 CRD，修复导航问题，使其在近期集群上顺畅工作
- **App Catalog**：除 Artifact Hub 外现在还支持 Helm 仓库，可通过 `/serviceproxy` 在集群内运行，并同时显示当前版本与最新版本
- **Plugin Catalog**：改进卡片布局与可访问性，并更新依赖与 Storybook 测试
- **Backstage 插件**：依赖与构建更新，更多信息见[这里](https://headlamp.dev/blog/2025/11/05/strengthening-backstage-and-headlamp-integration/)

### 插件开发

我们专注于让构建、测试、发布 Headlamp 插件更快更清晰，背后是更好的文档和更轻的工具链。

变化：

- 新增并扩充了[插件架构](https://headlamp.dev/docs/latest/development/architecture#plugins)与[开发](https://headlamp.dev/docs/latest/development/plugins/getting-started)指南，包括如何发布和交付插件
- 增加 [i18n 支持文档](https://headlamp.dev/docs/latest/development/plugins/i18n)，让插件可以被翻译和本地化
- 增加示例插件：[ui-panels](https://github.com/kubernetes-sigs/headlamp/tree/main/plugins/examples/ui-panels)、[resource-charts](https://github.com/kubernetes-sigs/headlamp/tree/main/plugins/examples/resource-charts)、[custom-theme](https://github.com/kubernetes-sigs/headlamp/tree/main/plugins/examples/custom-theme) 和 [projects](https://github.com/kubernetes-sigs/headlamp/tree/main/plugins/examples/projects)
- 改进 Headlamp API 的类型检查，恢复用于组件测试的 Storybook 支持，并减少依赖以加快安装、减少更新
- 记录了插件安装位置、Plugin Settings 中的 UI 标识，以及区分内置、UI 安装和 dev-mode 插件的 label

## 安全升级

我们也在持续投入以保持 Headlamp 的安全——既收紧认证的工作方式，也跟进上游漏洞与工具链。

更新：

- 我们持续跟进安全更新，定期更新依赖并处理上游安全问题。
- 我们收紧了 Helm chart 默认的安全上下文，并修复了一个破坏 plugin manager 的回归问题。
- 我们通过支持 PKCE 改进了 OIDC 安全，帮助在集群内部署 Headlamp 时打通更安全、更符合标准的 OIDC 配置。

## 结语

感谢今年为 Headlamp 做出贡献的每一个人——无论是通过 pull request、插件，还是仅仅分享你在如何使用这个项目。看到不同团队采用和扩展这个项目的方式，是我们不断前进的重要动力。如果你的组织正在使用 Headlamp，欢迎把它加到我们的 [adopters 列表](https://github.com/kubernetes-sigs/headlamp/blob/main/ADOPTERS.md)。

如果你最近还没试过 Headlamp，所有这些更新今天就可以用。看看最新的 Headlamp 版本，探索新的视图、插件和文档，并通过 Slack 或 GitHub 把反馈告诉我们——你的反馈会塑造 Headlamp 接下来的方向。

---

## 总结

- **治理层面**：并入 SIG UI 是全年最重要的一步，它把 Headlamp 从「社区项目」变成受 Kubernetes 治理约束的官方 UI 方向，也决定了后续在插件文档、i18n、示例工程上的投入。
- **功能主线**：多集群视图 → Projects → Activities → Advanced Search，四件事都在解决同一个问题——把散落在多个 namespace、多个集群里的资源按「应用」和「任务」重新组织，而不是让用户面对一堆列表。
- **性能与体验**：桌面端启动最高快 60%，配合表格、日志查看器的持续打磨与可访问性自审，属于「不上头条但每天都能感知」的改进。
- **安全**：PKCE、token 刷新加固、Helm chart 安全上下文收紧是三条主线；其中 PKCE 对集群内 OIDC 部署尤其关键，它避免了授权码在回调环节被截获后直接换到 token。
- **扩展性**：插件目录、i18n、示例插件与更轻的依赖，共同降低了写插件的门槛；AI Assistant 本身也是以插件形态叠加在核心 UI 之上。
- 一句话：2025 年的 Headlamp 完成了从「能用」到「可被团队长期维护和扩展」的转身，接下来的看点是把 Projects 这类应用中心视图继续做深。

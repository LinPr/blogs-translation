# 重新认识 kpt：面向基础设施自动化的工具链

> 原文标题：(re)introducing kpt: Your toolchain for infrastructure automation
> 原文链接：https://www.cncf.io/blog/2026/07/02/reintroducing-kpt-your-toolchain-for-infrastructure-automation/
> 发布日期：2026-07-02
> 原文作者：Ciaran Johnston（Ericsson）

---

## 核心要点

- kpt 是**以包为中心（package-centric）**的 KRM 工具链，一个包就是一组声明式 YAML 资源，可以是本地目录、zip 包，通常则是 git 仓库或子目录。
- 它的「WYSIWYG」指文件里写的内容就是最终进集群的内容——不像 Kustomize 那样在 render/apply 时才叠加 patch 生成最终 manifest。
- 「配置即数据（Configuration as Data）」把意图放在纯 KRM 数据里、把逻辑放在 KRM 函数里，因此可以 diff、lint、review、按 schema 校验，而不必执行任何代码。
- kpt 已正式成为 CNCF **sandbox** 项目；当前要务是稳定 API 并发布 v1，让使用者对包的稳定性有信心。
- 路线图上的高需求项是 secrets 处理、多集群支持与 Helm 支持，同时还要改管道执行方式以提升性能、支持可选步骤与外部连接。
- 最复杂的生产用例在 [Nephio](https://nephio.org/) 项目里：kpt 是端到端工具链的关键一环，用来定义并特化 Kubernetes 之上的开源 RAN 与核心网部署。

## 导读

这篇文章是 kpt 项目维护者写的一篇「正名」式介绍：先把官方那句被咨询腔包裹的 tagline 拆成五个短语逐条解释，再回答「已有 Kustomize、Helm、ArgoCD，为什么还要 kpt」。核心论点是两个设计选择——**原地（in-place）更新**和**配置即数据**——带来的可审计性与确定性。文章最后交代了项目刚进入 CNCF sandbox 的现状、v1 计划，以及 Ericsson 在 Nephio 里的真实用法。如果你在做多站点、多环境的 Kubernetes 平台交付，这篇能帮你判断 kpt 该放在工具链的哪一层。

---

## kpt 是什么？

kpt 文档开篇的 tagline 是这样写的：

*"… a package-centric toolchain that enables a WYSIWYG configuration authoring, automation, and delivery experience, which simplifies managing Kubernetes platforms and KRM-driven infrastructure at scale by manipulating declarative Configuration as Data."*

（一个以包为中心的工具链，提供所见即所得的配置编写、自动化与交付体验，通过操纵声明式的「配置即数据」来简化大规模 Kubernetes 平台与 KRM 驱动基础设施的管理。）

这是对 kpt 简洁而完整的描述，但有时候读起来像是律师写的，或者像咨询顾问按行业热词逐条签下的合同。我们把它拆开来看。

### 以包为中心（package-centric）

kpt 操作的单位是**包（package）**——具体来说，是一组 Kubernetes Resource Model（KRM）文件的集合，也就是声明式 YAML manifest，用来定义集群资源的期望状态，交给 Kubernetes（或 Kubernetes Operator 扩展）持续调谐。这些包很轻量：可以是本机的一个目录、一个 zip 文件，或者（考虑到 kpt 的 GitOps 属性，最常见的情况）一个 git 仓库或仓库子目录的内容。

### 工具链（toolchain）

kpt 是一个 CLI，同时也提供了一批工具——validators 和 mutators——它们可以在 kpt pipeline 中执行，用来校验和/或修改 kpt 包的内容。

### 所见即所得（WYSIWYG）

What You See Is What You Get 通常跟图形编辑工具或打印友好型编辑器联系在一起。在这里，它指的是：你在任意时刻手里的 kpt 文件内容，就是最终会进入集群的那些资源——它们在去往集群的路上不会被带外修改，也不依赖外部模板或元模型。

> 💡 **译注**：这一点是 kpt 与 Kustomize / Helm 最本质的分歧，值得说清「为什么」。渲染式工具的最终 manifest 只存在于内存或临时目录，集群里跑的和你仓库里存的并不是同一份文件——排查线上问题时，你必须重跑一遍渲染、并假设渲染器版本、CRD schema、甚至 patch 顺序都没变，才能复现「集群里到底是什么」。kpt 把特化结果写回文件本身，于是「集群里跑的是什么」这个问题变成 `git show` 一条命令就能回答，也让 PR review 能真正看到将要生效的 YAML，而不是看到模板加变量。

### 配置的编写、自动化与交付

kpt 支持一个 Kubernetes 资源描述符包的完整生命周期。CLI 支持用基础内容与配置模板引导出一个新包，而 kpt pipeline 提供了把那些模板特化成站点专属参数化包的自动化机制——可能覆盖上百个不同站点。kpt 也支持在应用到现网之前必须完成的包评审与校验流程，以确保配置正确。最后，kpt 还能把包部署到实际环境，并在部署过程中监控其调谐状态。

下图是这条生命周期里「特化」这一步的位置——注意最终产物是磁盘上的纯 YAML，而不是渲染过程中的中间态：

{{< figure src="/images/posts/cncf/1525-reintroducing-kpt-your-toolchain-for-infrastructure-automation/01-package-lifecycle.svg"
    caption="kpt 把「基础包 → 函数串联特化 → 站点专属包 → 应用」串成一条链：pipeline 里的 validators / mutators 把上游 KRM 模板原地改写成目标站的纯 YAML，因此进入集群的正是文件系统里那一份。" >}}

不过 kpt 是模块化的，可以集成进任何已有的以 Kubernetes 为中心的工具链，只提供其中一部分或全部自动化能力。

### 管理 Kubernetes 平台与 KRM 驱动的基础设施

kpt 存在的首要理由是管理 Kubernetes 原生构造——操纵 KRM 文件，让 Kubernetes 工具链能够稳健、自主地部署集群、把工作负载供给到集群里，甚至管理这些工作负载的日常配置。只要能描述成 KRM，就能用 kpt 打包并自动化。

### 操纵声明式的「配置即数据」

Configuration as Data 是一种做法：把系统与应用配置当作**纯数据**来存储、管理和版本化，而不是嵌在必须执行才能被理解的代码里。

这种做法的主要好处包括：

- **可审计（Auditability）**：因为配置是纯结构化数据，你可以在不运行任何东西的情况下对它做 diff、lint 和 review。一次 diff 会精确告诉你系统状态的两个版本之间改了什么，而且是在应用到集群之前。
- **关注点分离（Separation of concerns）**：逻辑住在函数/控制器里，意图住在数据里。这让两者都能被独立推理。你可以按 schema 校验数据，而不触发任何业务逻辑。
- **可组合（Composability）**：不同工具可以读取、变换、校验同一套数据模型，从而支持函数串联，以及可独立测试的变更阶段。

### 为什么需要它？

基础设施编排与配置管理工具已经泛滥，所以问一句「为什么是 kpt」很合理。我们认为 kpt 项目在 Kubernetes 自动化生态里有独特价值，原因有几个。

第一，kpt 的「原地（in-place）」更新范式与 Kustomize 这类工具不同——后者在 render/apply 阶段通过把 patch 叠加到基础配置上，动态生成最终 manifest。我们的观点是：如果能在应用之前审查、并可选地批准最终配置，排障与故障定位会简单得多。这就是我们所说的「WYSIWYG」。

第二，「配置即数据」范式与许多其他工具采用的「配置即代码」有本质区别。把包里的配置（纯 KRM 模型）与变换它们的业务逻辑（KRM 函数）清楚分开，就得到了干净的关注点分离。数据文件精确描述期望状态，原生工具链可以处理并校验它们。这减少了副作用、漂移和复杂度。与「原地」范式结合，意味着那份精确描述期望状态的纯配置数据随时可用于审计和验证，降低运维风险、让部署更确定。

最后，kpt 不试图解决所有问题。它是一个核心能力有限的简单工具，靠可扩展的函数库支撑常见需求，并允许用户带入自己的业务逻辑。它能很好地与其他 GitOps 工具集成——ArgoCD、Flux、Helm、Porch 等等——从而在更广的 Kubernetes 生态里良好共存。

### kpt 的用例

kpt 仓库里提供了一套示例，包括用 WordPress、nginx 等的基础示例。「kpt-samples」仓库里新增了一个使用 [Headlamp](https://headlamp.dev/) 项目的示例，我们希望不久的将来能加上更多这类现成工具的示例——它们都能从 kpt 打包中获益。

最健壮、最复杂的一套 kpt 用例在 [Nephio](https://nephio.org/) 项目里，kpt 在其中构成端到端工具链的关键一环，用来定义并特化 Kubernetes 之上开源 RAN 与核心网的部署。

最后，我们希望在今年夏天之内拿出一个更复杂的工作示例：用 kpt 做多站点、多服务的部署，负载是更典型的 IT 工作负载。敬请关注，如果你在自己的工具链里用了 kpt，请告诉我们！

### 现状与计划

kpt 项目最近已完全加入 CNCF，成为 **sandbox** 项目。我们希望它的使用量增长、建成更大的用户社区。「征服世界」的计划包括：修改 pipeline 的执行方式以提升性能、支持可选步骤、打通外部连接，以及改进文档等等。我们会做一次显著的文档重构，提升可读性并对齐行业最佳实践。Secrets 处理、多集群支持和 Helm 支持是经常被要求的功能，目标是把 kpt API 稳定下来并发布 v1，让最终用户对自己的包有稳定的信心。

### 加入我们！

kpt 项目每周开会，时间是周三 14:00 CET。我们用 [GitHub](https://github.com/kptdev/) 协作处理 [issue](https://github.com/kptdev/kpt/issues) 和 [discussion](https://github.com/kptdev/kpt/discussions)，日常沟通则在 Kubernetes slack 的 [kpt 频道](https://kubernetes.slack.com/archives/C0155NSPJSZ)。

如果你对看到的内容感兴趣、想了解更多，请联系我们。如果你已经在用 kpt 并希望有新功能，或者想帮忙改进它，也请联系我们——我们会很高兴见到你！

---

## 总结

- **kpt 的差异点是「原地更新」而非「渲染时叠加」**：Kustomize 风格的工具在你 apply 的瞬间才生成最终 manifest，出问题时很难说清集群里跑的到底是哪份 YAML；kpt 让最终文件在 apply 之前就存在于磁盘上、可 diff、可 review、可提交。
- **「配置即数据」的真正收益在校验环节**：把意图和逻辑拆开之后，配置可以按 schema 静态校验、可以 lint、可以被任何工具读取，而不需要跑一遍渲染器才知道结果对不对。
- **它与既有 GitOps 生态是互补而非替代**：文章明确说 kpt 能与 ArgoCD、Flux、Helm、Porch 共存，定位是可插拔的一层——这也是判断要不要引入它的关键：看你缺的是「包的编写与特化」还是「持续同步」。
- **模块化是有代价的**：正因为「不试图解决所有问题」，secrets 管理、多集群、Helm 支持都还在路线图上，API 也尚未到 v1。打算上生产的话，需要接受 API 可能变动的风险。
- **Nephio 是最好的参考案例**：上百个站点、各自需要特化参数的 RAN/核心网部署，正是 kpt pipeline 设计要解决的场景；如果你的场景也是「一份基础包 + 大量站点差异」，值得照它的模式看一遍。
- **项目刚进 CNCF sandbox**，这意味着现在参与社区、影响 API 设计的时间窗口是打开的。

一句话概括：kpt 把「配置包」当成可以像代码一样 review、像数据一样校验的一等产物，代价是你要接受它只做这一层、其余交给生态。

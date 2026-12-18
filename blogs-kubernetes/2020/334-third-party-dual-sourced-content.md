# 文档如何处理第三方内容与双源内容

> 原文标题：How Docs Handle Third Party and Dual Sourced Content
> 原文链接：https://kubernetes.io/blog/2020/05/third-party-dual-sourced-content/
> 发布日期：2020-05-06
> 原文作者：Zach Corleissen（Cloud Native Computing Foundation）

---

## 核心要点

- SIG Docs 用了五个月走完 KEP 评审，SIG Architecture 批准了新的内容指南：文档只能链接到 Kubernetes 项目内的活跃内容，或 Kubernetes 运行**必需**的第三方开源软件（如 containerd、CRI-O、Docker、CNI 插件、Ingress controller、日志方案）。
- 判定标准是「且」而不是「或」：第三方内容必须同时满足「不在 Kubernetes 项目内」和「Kubernetes 运行必需」两个条件中的后者，否则就要移出文档。
- 给利益相关方的重新安置窗口截止到 **2020 年 7 月 9 日**（1.19 发布的文档截止日），此后会被移除。
- 同时收紧「双源内容」（dual-sourced content）：凡是能在别处发布的内容，文档改为链接到规范来源，而不是在 Kubernetes 站点上再养一份副本。
- 动机很直接：文档里逐渐出现厂商专属实现和「伪装成文档的广告」，厂商内容会稀释文档的准确性与可信度。

## 导读

一个开源项目的官方文档，边界在哪里？Kubernetes 的文档曾经长期容纳大量厂商内容——有些是确实必要的实现说明（容器运行时、CNI、Ingress），有些则是薄薄一层功能描述包装起来的广告。SIG Docs 在 2019 年夏天启动了一场社区讨论，最终沉淀成一份 KEP 和一份内容指南，用一条清晰可判定的规则把边界划了出来。这篇文章说明规则的原文、给出五个月的评审过程与 7 月 9 日的迁移期限，也交代了「双源内容」这个更少被讨论但同样影响搜索与维护成本的问题。它本质上是一份文档治理的案例记录。

---

去年夏天快结束时，SIG Docs 发起了一场关于 Kubernetes 文档中第三方内容的社区讨论。这场讨论变成了一个 [Kubernetes Enhancement Proposal](https://github.com/kubernetes/enhancements/pull/1327)（KEP），经过五个月的评审与意见征集，SIG Architecture 批准该 KEP 成为 Kubernetes 文档的[内容指南](https://kubernetes.io/docs/contribute/style/content-guide/)。

以下是 Kubernetes 文档现在处理第三方内容的方式：

> 指向 Kubernetes 项目内活跃内容（`kubernetes` 与 `kubernetes-sigs` 两个 GitHub 组织下的项目）的链接始终是允许的。
>
> Kubernetes 需要一些第三方内容才能运作，例如容器运行时（containerd、CRI-O、Docker）、网络策略（CNI 插件）、Ingress controller 和日志。
>
> 如果第三方开源软件（OSS）是 Kubernetes 运行所必需的，文档可以链接到 Kubernetes 项目之外的这类软件。

这些基于常识的准则确保了 Kubernetes 文档只记录 Kubernetes。

## 让文档保持聚焦

我们的目标是让 Kubernetes 文档成为一份值得信赖的、介绍 Kubernetes 特性的指南。为了实现这个目标，SIG Docs 正在[追踪第三方内容](https://github.com/kubernetes/website/issues/20232)，并移除任何既不属 Kubernetes 项目、又非 Kubernetes 运行所必需的第三方内容。

### 重新安置内容

有些被移除的内容读者可能觉得有用。为了确保读者能持续获取信息，我们给利益相关方留出了时间，截止到[ 1.19 发布的文档截止日](https://github.com/kubernetes/sig-release/tree/master/releases/release-1.19)，即 **2020 年 7 月 9 日**，把任何计划移除的内容重新安置到别处。

在接下来的几个月里，随着贡献者提交 PR 移除内容，你会在文档中看到越来越少的第三方内容。

## 背景

随着时间推移，SIG Docs 观察到文档里的厂商内容越来越多。有些内容是以厂商专属实现的形式出现的，而这些实现并非 Kubernetes 在项目内运行所必需；另一些内容则是几乎没有功能描述的、伪装拙劣的广告。有些厂商内容是新增的，另一些则已经在文档里待了好几年。很明显，文档需要一套清晰、边界明确的准则，来说明什么样的第三方内容允许、什么样的不允许。这份[内容指南](https://kubernetes.io/docs/contribute/content-guide/)正是在社区长时间的评审与意见征集之后诞生的。

文档只有在准确、有用、可信并且始终聚焦于特性时才最有效。根据我们的经验，厂商内容会稀释可信度与准确性。

简单说：特性文档不是厂商投放广告的地方。我们的内容政策让文档持续聚焦于帮助开发者和集群管理员，而不是营销。

## 双源内容

影响没那么大但同样重要的，是 Kubernetes 文档如何处理*双源内容*（dual-sourced content）。双源内容是指在多个位置发布、或来自非规范来源的内容。

摘自 [Kubernetes 内容指南](https://kubernetes.io/docs/contribute/style/content-guide/#dual-sourced-content)：

> 只要有可能，Kubernetes 文档就应链接到规范来源，而不是自己托管双源内容。

尽量减少双源内容可以让文档更精简，也让 Web 上各处的相关内容更容易被搜索到。我们也在着手整合并重定向 Kubernetes 文档中的双源内容。

> 💡 **译注**：为什么「链接到规范来源」比「在本地再写一份」更值得坚持？因为文档站一旦托管副本，就产生了第二个需要同步维护的事实源：上游改了、这里没改，读者看到的就是过期信息；而搜索引也会同时命中两份内容，读者无法判断哪份权威。把副本改成链接，本质上是把「维护成本」和「事实一致性」这两件事都交还给上游——代价只是多一次跳转。

## 如何参与

我们正在 Kubernetes 网站仓库的一个 [issue](https://github.com/kubernetes/website/issues/20232) 中追踪第三方内容。如果你看到不属于项目、也非 Kubernetes 运行所必需的第三方内容，请在该追踪 issue 下留言。

一旦你确认了不符合规范的内容，欢迎直接开 PR 把它删掉！

## 想了解更多？

更多信息请阅读[追踪第三方内容](https://github.com/kubernetes/website/issues/20232)的 issue 描述。

---

## 总结

- **规则的关键在连接词。** 允许的只有两类：Kubernetes 项目内的活跃内容，以及「Kubernetes 运行必需」的第三方 OSS。前者无条件允许，后者需要论证必要性——这就是把「厂商想写」和「用户需要」区分开的判定点。
- **先给窗口，再动刀。** 内容不是立刻删除，而是留到 2020 年 7 月 9 日（1.19 文档截止日）让利益相关方自行迁移。这个缓冲期既减少了反对声，也避免读者突然失去文档。
- **双源内容是另一半问题。** 第三方内容讲的是「谁的内容」，双源内容讲的是「内容放在哪」。前者关乎中立性，后者关乎维护成本与事实一致性；后者的正确做法是链接规范来源而非托管副本。
- **代价要承认：** 一些读者觉得有用的内容会被移除或变成外链。文档换来的是一份可判定、可维护的边界——判断「这段该不该在 Kubernetes 文档里」不再依赖个案讨论。

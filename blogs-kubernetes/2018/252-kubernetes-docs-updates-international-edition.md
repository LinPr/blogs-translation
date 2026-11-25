# Kubernetes 文档更新：国际化版

> 原文标题：Kubernetes Docs Updates, International Edition
> 原文链接：https://kubernetes.io/blog/2018/11/08/kubernetes-docs-updates-international-edition/
> 发布日期：2018-11-08
> 原文作者：Zach Corleissen（Linux Foundation）

---

## 核心要点

- SIG Docs 已经把本地化（l10n）收敛成一套完整成熟的流程：所有语言的内容统一在 [kubernetes/website](https://github.com/kubernetes/website) 仓库里维护。
- Prow 会按文件路径自动打语言标签，贡献者也可以在 PR/issue 评论里用 `/language ko` 这样的命令手动打标，方便按语言筛选 PR 与 issue。
- 本地化团队现在可以通过在自己的子目录里放 `OWNERS` 文件，获得**自行评审与批准**本语言 PR 的权限，不再需要一位不懂该语言的评审者盖章。
- 语言标签、团队级所有权、统一工作流这三项改动，让 l10n 具备可扩展性——能承载不断增加的本地化团队。
- 一年前还要单独托管中文团队独立产出的文档，如今已并入主仓库；中文、日文、韩文团队是当前推进最快的几支。
- 下一步是 2018 上海 KubeCon 的 doc sprint 为中文团队提供支持，同时继续扶持日文与韩文团队。

## 导读

这是一篇 SIG Docs 的阶段性汇报，而不是技术方案文。作者的身份是 SIG Docs 联合主席，要回答的问题是：Kubernetes 文档的本地化到底能不能规模化地做下去？他的结论是能——因为在过去一年里，社区把分散的本地化工作收进了同一个仓库，用 Prow 自动化了语言标签，并把评审权限下放给了各语言团队自己的 `OWNERS` 文件。这三件事看起来都是小改进，但组合起来解决的是本地化最大的组织瓶颈：谁来批准一份自己读不懂的翻译。读完之后，你会知道想给自己语言做 Kubernetes 文档该从哪里入手、需要哪些权限、以及社区现在推行到哪一步了。

---

作为 SIG Docs 的联合主席，我很高兴地告诉大家：Kubernetes 文档已经有了一套完全成熟的本地化（l10n）工作流。

## 缩写满天飞

L10n 是 *localization*（本地化）的缩写。

I18n 是 *internationalization*（国际化）的缩写。

I18n 是[你为了让 l10n 更容易而做的事](https://www.w3.org/International/questions/qa-i18n)。L10n 是比翻译（*t9n*）更完整、更综合的一个过程。

> 💡 **译注**：为什么这几个词一定要区分开？因为「翻译」只处理文本替换，而「本地化」还要处理语言标签、目录结构、评审归属、缩写约定、链接有效性这些工程问题。Kubernetes 文档站有 10 多种语言，如果只做 t9n，每个语言团队都得自己解决一遍仓库分叉、CI 校验、权限审批——这正是这篇博文里三项改动要消灭的重复劳动。i18n 则是把「可被翻译」这件事做进工具链（比如 Hugo 的多语言目录），一次投入，所有语言受益。

## 本地化为什么重要

SIG Docs 的目标是让尽可能多的人更容易用上 Kubernetes。

一年前，我们在评估一件事：能不能把一支中国团队独立翻译 Kubernetes 文档的产出托管起来。经过许多轮讨论（包括 OpenStack 本地化方面的专家）、[大量改造](https://kubernetes.io/blog/2018/05/05/hugo-migration/)以及[对「让本地化更容易」这一承诺的重新确认](https://github.com/kubernetes/website/pull/10485)，我们意识到：开源文档和开源软件一样，是一项持续在可能性边缘上试探的工作。

统一工作流、语言标签和团队级所有权，看起来都只是简单的改进，但正是这些特性让 l10n 能扩展到越来越多的本地化团队。SIG Docs 仍在持续迭代改进，不过我们已经还掉了相当一部分技术债，并把 l10n 收敛进单一工作流。这对现在和将来都是好事。

## 统一后的工作流

本地化工作现在统一收拢在 [kubernetes/website](https://github.com/kubernetes/website) 仓库里。我们配置了 Kubernetes 的 CI/CD 系统 [Prow](https://github.com/kubernetes/test-infra/tree/master/prow)，由它负责自动分配语言标签，以及团队级的 PR 评审与批准。

下图是这套流程的完整链路：

{{< figure src="/images/posts/kubernetes/252-kubernetes-docs-updates-international-edition/01-l10n-workflow.svg"
    caption="语言标签由路径自动产生，评审权由 OWNERS 文件下放到各语言团队，两者串起来才让本地化 PR 不必再等一位读不懂该语言的评审者。" >}}

### 语言标签

Prow 会根据文件路径自动打上语言标签。感谢 SIG Docs 贡献者 [June Yi](https://github.com/kubernetes/test-infra/pull/9835)，大家也可以在 PR 评论里手动指定语言标签。例如，在 issue 或 PR 下留这样一条评论，就会打上 `language/ko`（韩语）标签：

```
/language ko
```

这些仓库标签让评审者可以按语言筛选 PR 和 issue。比如你现在可以在 kubernetes/website 的看板上筛选出[带中文内容的 PR](https://github.com/kubernetes/website/pulls?utf8=%E2%9C%93&q=is%3Aopen+is%3Apr+label%3Alanguage%2Fzh)。

### 团队评审

本地化团队现在可以评审并批准自己语言的 PR。例如，英语的评审与批准权限就是通过[放在英语内容顶层子目录下的 OWNERS 文件](https://github.com/kubernetes/website/blob/main/content/en/OWNERS)来分配的。

把 `OWNERS` 文件放进各个子目录，本地化团队就能自行评审和批准改动，不再需要一位可能并不精通该语言的评审者来盖橡皮图章。

## 下一步

我们期待[上海的 doc sprint](https://kccncchina2018english.sched.com/event/HVb2/contributor-summit-doc-sprint-additional-registration-required) 能为中文本地化团队提供资源支持。

我们也很高兴继续支持日文与韩文的本地化团队，他们目前进展非常出色。

如果你有兴趣为自己的语言或地区本地化 Kubernetes，请阅读我们的 [Kubernetes 文档本地化指南](/docs/contribute/localization/)，并联系一位 [SIG Docs 主席](https://github.com/kubernetes/community/tree/master/sig-docs#leadership)获取支持。

### 参与 SIG Docs

如果你对 Kubernetes 文档感兴趣，欢迎参加 SIG Docs 的[每周例会](https://github.com/kubernetes/community/tree/master/sig-docs#meetings)，或加入 Kubernetes Slack 的 [#sig-docs 频道](https://kubernetes.slack.com/messages/C1J0BPD2M/details/)。

---

## 总结

- **这次更新的实质是「把权限还给懂语言的人」。** 在此之前，本地化 PR 的最终批准权集中在少数不懂各语言的评审者手里，这是本地化规模化的真正瓶颈；`OWNERS` 文件把这个瓶颈拆掉了。
- **自动化只做了一件事，但很关键：让语言可见。** Prow 按路径自动打 `language/*` 标签，等于给多语言仓库建立了可查询的维度，评审排期、issue 归类、贡献者找活都因此可行。
- **工作流的收敛比工具本身更重要。** 中国团队一年前还是独立托管、独立发布，现在并入 `kubernetes/website` 主仓库，意味着内容、链接、CI 校验、发布节奏全部统一——这是可维护性的前提。
- **`/language <code>` 是社区贡献者最实用的一招。** 遇到 Prow 因为路径判断不出的情况（比如跨语言改动），一条评论就能修正标签，不必等维护者介入。
- **适用范围要说清：** 这篇文章讲的是流程与组织，不涉及任何 Kubernetes 运行时特性；它对你的集群没有任何行为影响，但对你「怎么参与文档贡献」有直接影响。

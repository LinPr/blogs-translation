# Grafana Labs 作者工具包：此乃正道

> 原文标题：Grafana Labs Writers’ Toolkit: This is the way
> 原文链接：https://grafana.com/blog/grafana-labs-writers-toolkit-this-is-the-way/
> 发布日期：2022-11-05

---

## 核心要点

- Grafana Labs 文档与技术写作团队发布首个 **Writers' Toolkit**，面向内部员工与全球开源贡献者，目标是让「非专业写作者也能产出合格技术文档」。
- 以 [Google 开发者文档风格指南](https://developers.google.com/style)为基线，叠加 Grafana Labs 自己的 voice & tone（声音与语气）与包容性写作规范。
- 工具包由三部分组成：**风格指南**、**写作指南**、**concept / task / reference 三类 Markdown 模板**。
- 文档按 **concepts（概念）/ tasks（任务）/ references（参考）** 三层信息架构组织，读者知道去哪找答案，贡献者知道该写什么。
- 官方给出的收益是四条：减少摩擦、保证协作、支撑规模化、降低技术债。
- 一年多时间里文档团队规模扩大到原来的三倍以上，并仍在持续招聘。

## 导读

这是一篇产品公告，但它真正透露的是 Grafana Labs 对「文档」这件事的组织安排：用一份公开的工具包，把外部的开源贡献者和内部的开发者拉到同一条写作规范上，从而把技术写作团队从「逐字改稿」变成「协作兜底」。工具包本身只有三块内容——风格指南、写作指南、模板——但底下的信息架构（concepts / tasks / references）才是关键，它规定了「什么内容该写在哪种题材里」。对想给 Grafana 生态提文档 PR 的人来说，读完能直接知道该挑哪个模板、该守哪些语气规则，以及提完之后技术上会发生什么。

---

在 Grafana Labs，我们深知清晰、信息充分的技术文档对用户的成功至关重要——无论他们是刚刚上手，还是正赶着排查某个问题。正因如此，Grafana Labs 的文档与技术写作团队很高兴宣布：我们发布了第一个、完完全全属于自己的作者工具包。

[Grafana Labs Writers' Toolkit](https://grafana.com/docs/writers-toolkit?pg=blog&plcmt=body-txt) 的目标是让每个人都能为 Grafana Labs 的文档做贡献，不论其职能或角色。所以，无论你是在 Grafana Labs 工作，还是来自世界各地、为我们贡献代码的开源贡献者之一，我们都想帮你写出尽可能好的文档。

在 Grafana Labs，[开源写在我们 DNA 里](https://grafana.com/oss/?pg=grafana-labs-writers-toolkit-this-is-the-way&plcmt=in-text)。因此我们希望让贡献文档变得更容易。但我们也清楚，并非人人都是专业的技术写作者。工具包提供写作指导与模板，把技术文档的门槛降下来。你提交贡献之后，接手的会是技术写作团队，他们会和你协作，重点始终是帮用户最好地拿到自己需要的信息。这样一来，开发者的时间就被释放出来，可以专注于打造那些解决有趣问题的出色技术。

我们把 [Google 的开发者文档风格指南](https://developers.google.com/style)作为主要规范，因为说实话，他们这块做得非常出色，没有理由把轮子重新发明一遍。

Writers' Toolkit 在这套基线之上，提供了一套独特的风格与写作指南，并加入我们自己的品牌、声音与语气。它将让我们产出一致、拥有统一外观与体验、并且易于客户消化吸收的文档。

除了是优质文档的拥趸，我们也同样是《星球大战》的死忠粉。所以，向那个遥远的星系致个意之后，让我们深入看看关于 Writers' Toolkit 你需要知道些什么。

## Writers' Toolkit 里有什么？

Writers' Toolkit 由三个主要部分组成：

- **风格指南。** 除了采用 Google 开发者文档风格指南作为编辑规范的主要来源，我们[还加入了 Grafana Labs 自己的专题内容](https://grafana.com/docs/writers-toolkit/style-guide/?pg=grafana-labs-writers-toolkit-this-is-the-way&plcmt=in-text)，包括声音与语气，以及包容性写作指南。
- **写作指南。** [写作指南](https://grafana.com/docs/writers-toolkit/writing-guide/?pg=grafana-labs-writers-toolkit-this-is-the-way&plcmt=in-text)的主要目标是帮你规划、撰写并发布技术内容。在这份指南里，你能找到上手所需的各种信息，包括 Markdown 规范、各类题材的写法指南、信息架构指南等等。
- **模板。** 我们提供了 [concept](https://github.com/grafana/writers-toolkit/blob/main/docs/static/templates/concept-template.md)、[task](https://github.com/grafana/writers-toolkit/blob/main/docs/static/templates/task-template.md) 与 [reference](https://github.com/grafana/writers-toolkit/blob/main/docs/static/templates/reference-template.md) 三种题材模板，让你直接进入写作状态。复制一份模板 Markdown 文件、加进你的分支，就可以开工了！

## 扩大规模，支撑交付速度

在 Grafana Labs 这个节奏飞快、变化剧烈的世界里，有趣又创新的想法演化得极快。我们希望这些创新想法能开花结果，而要做到这一点，好的技术文档不可或缺。Writers' Toolkit 让开发团队有能力写出与用户目标一致、风格统一的技术文档——即便专业写作者一时还无法完整参与项目。

凭我们在技术写作上的丰富经验，把已知的东西分享给内部与外部的贡献者，是再自然不过的事。Writers' Toolkit：

- **减少摩擦**，让贡献者避开那些会让别人难以找到技术答案的常见坑
- **确保协作**，把「最懂这个功能的人」和「最懂怎么呈现信息的人」拉到一起
- **支撑规模化**，帮贡献者规划并落地技术文档项目
- **降低技术债**，因为草稿内容会更贴近技术写作的最佳实践

当然，Writers' Toolkit 并不能覆盖构建技术文档的每一个方面，但它确实有力地推动了我们先走一步。内部对首轮培训的反馈极为正面，而且要求更多培训的声音一直没断过。我们还会把这项培训纳入新 Grafanista 的入职流程。

## 建立坚实的文档基线

我们用一套简单、可重复的信息架构来组织技术文档，既保证用户能找到自己要找的东西，也保证贡献者知道自己该写什么。这套架构刻意保持简单、以用户为中心、正确、及时、一致，结构清晰，让读者在寻找答案时能顺利抵达。为此，我们把 Writers' Toolkit 设计成遵循下面这套组织方式：

- **Concepts（概念）**：通过概述各个 [Grafana Labs OSS 项目](https://grafana.com/oss/?pg=grafana-labs-writers-toolkit-this-is-the-way&plcmt=in-text)相关的功能与概念，帮读者建立理解。
- **Tasks（任务）**：通过具体的操作指引，帮读者动手做、动手学。
- **References（参考）**：帮那些想完整了解所有选项的读者掌握全貌。

Writers' Toolkit 对这三类内容都提供支撑。通过帮贡献者理解「我们需要什么」以及「该怎么写出来」，我们得以保证文档全面、准确，从而建立起坚实的基线。

我们致力于产出并维护尽可能最好的技术文档。在过去一年多的时间里，我们的文档团队规模扩大到了原来的三倍以上，并且[还在继续招人](https://grafana.com/about/careers/open-positions/?pg=grafana-labs-writers-toolkit-this-is-the-way&plcmt=in-text)。Writers' Toolkit 是这份承诺的一部分，希望你觉得它有用。我们期待你用起来，也期待你告诉我们怎样才能把它做得更好！

*从今天就开始帮忙吧——为* *[Loki](https://grafana.com/docs/loki/latest/?pg=grafana-labs-writers-toolkit-this-is-the-way&plcmt=in-text)**、* *[Grafana](https://grafana.com/docs/grafana/latest/?pg=grafana-labs-writers-toolkit-this-is-the-way&plcmt=in-text)**、* *[Tempo](https://grafana.com/docs/tempo/latest/?pg=grafana-labs-writers-toolkit-this-is-the-way&plcmt=in-text)** 或* *[Mimir](https://grafana.com/docs/mimir/latest/?pg=grafana-labs-writers-toolkit-this-is-the-way&plcmt=in-text)** 贡献内容！* *[Writers' Toolkit](https://github.com/grafana/writers-toolkit)* *面向所有想为 Grafana Labs 文档做贡献、想理解我们如何构建文档，或者想用自己的技术文档解决一个有趣问题的人。*

> 💡 **译注**：这篇公告最容易被读成「又发了一份风格指南」，但真正值得注意的是它背后的分工模式。技术写作团队并没有试图拦截所有贡献，而是把规范前置成模板和指南，让工程师先写出一份「结构上已经合格」的草稿，再由写作团队做协作式兜底。这么做的原因很实际：Grafana 生态的文档面（Loki、Tempo、Mimir、Grafana、Alloy 等）扩张速度远快于专职写作者的招聘速度，靠人力线性增长是追不上的。也正因如此，文中才会强调 concepts / tasks / references 这套三层架构——它不是排版偏好，而是把「读者意图」映射成「文档类型」的契约，让非专业写作者也能一次选对题材，从而把技术债挡在提交之前。

---

## 总结

- **这是一次「规范前置」的组织动作，不是一份排版手册。** 工具包把写作规则、模板与信息架构公开出来，让外部贡献者与内部工程师在同一套约束下产出内容。
- **三层架构是关键约束。** concepts 讲「是什么」、tasks 讲「怎么做」、references 讲「全部选项」，选题材时先判断读者意图，再套模板，基本不会写歪。
- **风格基线是 Google，而非自造。** 只在这套基线上叠加 Grafana Labs 自己的 voice & tone 与包容性写作要求，这降低了贡献者的学习成本。
- **协作模式是「先写后合」。** 你提交的草稿会由技术写作团队接手协作，所以不必因为自己不是专业写作者而不敢提 PR。
- **适用边界**：工具包解决的是结构与语气的一致性，解决不了内容本身是否准确——技术正确性仍然依赖提交者对功能的了解。

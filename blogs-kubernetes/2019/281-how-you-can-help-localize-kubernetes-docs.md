# 你可以如何帮助本地化 Kubernetes 文档

> 原文标题：How You Can Help Localize Kubernetes Docs
> 原文链接：https://kubernetes.io/blog/2019/04/26/how-you-can-help-localize-kubernetes-docs/
> 发布日期：2019-04-26

---

## 核心要点

- 截至 2019 年 4 月，Kubernetes 文档已有 **9 种语言**的部分本地化版本，其中 **6 种是 2019 年新增**的。
- 本地化（localization）不只是翻译：除了文字与语义，还包括流程与设计——站点导航按钮的文案集中放在 [i18n 目录](https://github.com/kubernetes/website/tree/master/i18n)下的单个文件里，新建本地化必须提供该文件的对应语言版本。
- 本地化团队**最少 2 人**，因为没有贡献者可以批准自己的 PR；规模上限则很宽，中文团队有数十名贡献者。
- 工作流由各团队自定：有人全手工翻译，有人用带翻译插件的编辑器 + 人工校对机翻结果。SIG Docs 只关注产出标准，不指定工具。
- 想参与已有本地化，最直接的方式是加入对应的 Slack 频道（中文为 `#kubernetes-docs-zh`）并自我介绍。
- 下一步的方向是把本地化从文档扩展到 Kubernetes 组件，这需要走 KEP（Kubernetes Enhancement Proposal）流程。

## 导读

这篇是 SIG Docs 前主席写给潜在贡献者的入门指引，回答的是「我想帮 Kubernetes 文档做本地化，该从哪里开始、需要什么条件」。它会先厘清本地化与翻译的差别（前者还要管流程和设计），再交代组织结构（团队最小规模、各队自治的工作流、SIG Docs 只管标准），最后落到行动：新建本地化看贡献指南，加入现有本地化就去对应 Slack 频道自我介绍。读完你能判断自己适合参与哪种语言的本地化，也知道第一次接触该说什么、该去哪个频道。

---

去年我们对 Kubernetes 网站做了优化，以[支持多语言内容](https://kubernetes.io/blog/2018/11/08/kubernetes-docs-updates-international-edition/)。贡献者们用新增多个本地化作为回应：截至 2019 年 4 月，Kubernetes 文档已部分提供九种不同的语言版本，其中六种是 2019 年当年新增的。你可以在每页顶部的语言选择器里看到可用语言列表。

所谓*部分提供*，是指这些本地化都是进行中的项目。它们的完成度跨度很大，从基本完成（例如 [1.12 的中文文档](https://v1-12.docs.kubernetes.io/zh-cn/)）到全新起步（例如 [1.14 的葡萄牙语文档](https://kubernetes.io/pt/)）。如果你有兴趣帮助某个已有本地化，请继续往下读！

## 什么是本地化？

翻译关乎文字与含义。本地化则关乎文字、含义、流程与设计。

本地化像翻译，但更彻底。它不只是翻译文字，而是为「书写与发布文字」优化整个框架。举例来说，kubernetes.io 上的大部分站点导航特性（按钮文案）都是存放在[单个文件](https://github.com/kubernetes/website/tree/master/i18n)里的字符串。创建一套新本地化的工作之一，就是添加该文件的语言特定版本，并翻译其中的字符串。

本地化很重要，因为它降低了采用与支持的门槛。当我们能用母语阅读 Kubernetes 文档时，上手使用 Kubernetes、参与其开发都会更容易。

> 💡 **译注**：为什么把按钮文案单独抽成 i18n 文件，而不是散落在各页面里？因为这个文件同时充当「这套语言是否已存在」的开关：没有该语言的字符串文件，站点就不会把它列进语言选择器。把「有没有这门语言」变成一次文件级判断，贡献者就只需要翻译一堆 key-value，而不必改动模板或构建逻辑。

## 本地化是如何发生的？

文档以不同语言提供是一项特性——和所有 Kubernetes 特性一样，贡献者在某个 SIG 里开发本地化文档，提交评审，然后合并进项目。

贡献者以团队形式协作完成本地化。由于任何人不能批准自己的 PR，本地化团队的最小规模是两人——例如意大利语本地化就只有两名贡献者。团队也可以相当大：中文团队有数十名贡献者。

每个团队有自己的工作流。有些团队手工翻译全部内容；另一些则使用带翻译插件的编辑器，并对机器产出做准确性校对。SIG Docs 关注的是产出的标准；这让各个团队可以自由采用最适合自己的工作流。即便如此，团队之间经常就最佳实践互相协作，分享之风正是 Kubernetes 社区最好的精神所在。

## 参与本地化

如果你有兴趣为 Kubernetes 文档开启一套新的本地化，[Kubernetes 贡献指南](https://kubernetes.io/docs/contribute/localization/)会告诉你怎么做。

已有的本地化同样需要帮助。如果你想为某个已有项目做贡献，请加入该本地化团队的 Slack 频道并做个自我介绍。团队里的人会帮你上手。

| 本地化 | Slack 频道 |
| --- | --- |
| Chinese (中文) | [#kubernetes-docs-zh](https://kubernetes.slack.com/messages/CE3LNFYJ1/) |
| English | [#sig-docs](https://kubernetes.slack.com/messages/C1J0BPD2M/) |
| French (Français) | [#kubernetes-docs-fr](https://kubernetes.slack.com/messages/CG838BFT9/) |
| German (Deutsch) | [#kubernetes-docs-de](https://kubernetes.slack.com/messages/CH4UJ2BAL/) |
| Hindi | [#kubernetes-docs-hi](https://kubernetes.slack.com/messages/CJ14B9BDJ/) |
| Indonesian | [#kubernetes-docs-id](https://kubernetes.slack.com/messages/CJ1LUCUHM/) |
| Italian | [#kubernetes-docs-it](https://kubernetes.slack.com/messages/CGB1MCK7X/) |
| Japanese (日本語) | [#kubernetes-docs-ja](https://kubernetes.slack.com/messages/CAG2M83S8/) |
| Korean (한국어) | [#kubernetes-docs-ko](https://kubernetes.slack.com/messages/CA1MMR86S/) |
| Portuguese (Português) | [#kubernetes-docs-pt](https://kubernetes.slack.com/messages/CJ21AS0NA/) |
| Spanish (Español) | [#kubernetes-docs-es](https://kubernetes.slack.com/messages/CH7GB2E3B/) |

## 接下来做什么？

一套新的[印地语本地化](https://kubernetes.slack.com/messages/CJ14B9BDJ/)正在启动。何不把你的语言也加上？

作为 SIG Docs 的主席，我很希望看到本地化走出文档、进入 Kubernetes 的各个组件。有没有哪个 Kubernetes 组件是你希望支持别的语言的？可以考虑提一份 [Kubernetes Enhancement Proposal](https://github.com/kubernetes/enhancements/tree/master/keps) 来推动这个变化。

---

## 总结

- **本地化是系统工程，不是文本替换**：i18n 字符串文件负责「这门语言存不存在」，内容翻译负责「这门语言好不好用」，两者缺一不可。
- **最小团队两人是硬约束**，源自 GitHub 的 PR 审批机制，而不是组织偏好；单人无法自我批准，因此单人本地化在流程上无法合并。
- **工作流自由、标准统一**：SIG Docs 不管你是手工译还是机翻 + 校对，只管最终产出质量。这条边界是小语种团队能以极低成本活下去的关键。
- 容易踩的坑：只翻译正文而漏掉 i18n 文件，站点上语言选择器根本不会出现这门语言；反之只做 i18n 而没有内容，语言会出现但页面是空的。
- 适用边界：这套流程面向「长期维护的一手文档」，需要持续跟进上游变更；一次性翻译的文档很快会与英文版脱节。

# 如何为 OpenTelemetry 做贡献

> 原文标题：How to Contribute to OpenTelemetry
> 原文链接：https://opentelemetry.io/blog/2025/contribute-to-otel/
> 发布日期：2025

---

## 核心要点

- 核心观点是：开源贡献不同于传统工作，没有人会分配任务给你，你需要主动识别需要帮助的领域并采取行动
- 对于大型贡献，应先与相关 SIG 的维护者沟通
- 记住：文档贡献与代码贡献同样重要

## 导读

你可能听说过 OpenTelemetry，觉得它很有趣并想参与其中，但贡献的路径并不立即清晰。你可能会开始给人们发消息，要求被分配 issue，或大喊“我在这里帮忙，尽管告诉我”，但永远得不到回应。那么你究竟该如何开始为 OpenTelemetry 做贡献呢？（全文分 4 个小节展开。）

---

开源靠社区、相互支持和协作开发创新技术而繁荣。它也伴随着挑战，尤其对刚进入这一生态的人。

## 开源贡献的动态

在开源中，你是自己贡献旅程的架构师。没有人会分配任务或规定你的每一步。相反，你需要主动，识别需要帮助的领域，并主动开展工作。

理解开源贡献与经理或技术主管分配任务的传统工作不同至关重要。在开源中，做什么由你决定。

## 确定你的贡献领域

你可能因不同原因想贡献：开发组织所需的功能；修复你正在使用的组件中的 bug；获取新技能并扩展知识；成为活跃、协作社区的一员；扩展技术行业内的职业人脉等。

首先，探索 OpenTelemetry 中与你现有专长一致或激发你好奇心的领域。OpenTelemetry 是一个庞大的项目，涵盖众多组件、多样的编程语言以及跨各种复杂度级别的功能。考虑什么最与你共鸣。

此页面列出了所有现有 SIG 及其各自的 Slack 频道和会议时间：[SIGs][sigs]。你还可以订阅 OpenTelemetry 日历并查看你感兴趣的会议：[Calendar][calendar]。

虽然选择非常活跃的仓库可能很诱人——因为你的 PR 和问题可能更快得到反馈——但不要忽视不太活跃的仓库，因为它们真的会因人们帮忙而受益。如果你的长期目标是达到“Approver”或“Maintainer”这样的状态，为不太活跃的仓库做贡献可以加速这一进程，因为你的贡献影响力更大。在此了解更多关于成员资格状态：[Membership][membership]。

> 💡 **译注**：这不是鸡汤而是评审机制的直接后果：晋升 Approver/Maintainer 看的是「在某个范围内的持续判断力」，而活跃仓库里 PR 排着队、每个决定都被几位维护者反复审视，单个人的判断很难被单独看见。冷门仓库的维护者往往只有一两人，你的评审意见、triage 判断会真正决定代码走向，证据链因此形成得更快。

对于新人，在这些仓库中查找标记为“good first issue”的 issue 是一个很好的策略。这些 issue 通常设计得对新人友好，提供进入项目的可管理入口。

如果你不确定从哪里开始，文档是一个很好的起点，因为它直接惠及广泛的受众。你可以在这里看到更多关于如何贡献文档的详情：[Contributing][contrib]，其中包括[本地化][localization]工作。

另一个好的起点是加入 OpenTelemetry 内的特别兴趣小组（SIG）。这些小组专注于项目的特定领域。通过深入一个 SIG，你将了解他们当前的优先级并识别相关任务。不要觉得必须立刻在那些会议上发言，没有压力！如果你愿意可以自我介绍，但通常你可以直接加入、旁听，确定该领域是否吸引你。如果是，你就可以开始参与讨论或提出自己的话题。

## 实质性贡献

如果你考虑更实质性或新颖的贡献，建议先咨询相关 SIG 的维护者。他们可以提供有价值的意见，帮助判断你提出的任务是否与当前项目目标一致，以及在那个特定时刻是否适合你承担。

所有 OpenTelemetry 仓库可在 [OTel Repositories][repos] 找到。此页面提供每个仓库的概述，包括所用编程语言和简要描述。

大多数 OpenTelemetry 仓库包含一个“contributing”标签。此标签提供仓库特定的指南，涵盖依赖项、本地运行测试的说明以及其他设置流程。如果在这些贡献文档中发现信息缺失，不要犹豫，在相应的 [Slack 频道][slack]提问。

在贡献过程中，你可能会发现现有贡献文档中的空白或改进领域。这是一个有价值的贡献机会，可以通过创建 pull request 来添加缺失信息。这样做不仅为项目做贡献，还能显著帮助可能有类似问题的未来贡献者。文档贡献与代码贡献同等重要。

## 最后的想法

一旦决定要做什么，随时可以寻求帮助，记住 OpenTelemetry 社区是一个强大的资源，有很多人愿意提供指导。

如果你对改进 OpenTelemetry 贡献者整体体验有想法，我们鼓励你在 Slack 频道 `#otel-contributor-experience` 分享。你的建议备受重视，可以帮助塑造一个对所有人都更受欢迎、更高效的环境！

祝编码愉快！

[sigs]:
  https://github.com/open-telemetry/community?tab=readme-ov-file#special-interest-groups
[calendar]:
  https://github.com/open-telemetry/community?tab=readme-ov-file#calendar
[membership]:
  https://github.com/open-telemetry/community/blob/25f027532a6e9b503d6eb4dd3db0a98eb3b5f1cb/guides/contributor/membership.md?from_branch=main
[contrib]: /docs/contributing
[localization]: /docs/contributing/localization/
[repos]: https://github.com/orgs/open-telemetry/repositories
[slack]: /community/end-user/#slack

---

## 总结

**关键结论**

- 核心观点是：开源贡献不同于传统工作，没有人会分配任务给你，你需要主动识别需要帮助的领域并采取行动
- 对于大型贡献，应先与相关 SIG 的维护者沟通
- 记住：文档贡献与代码贡献同样重要

**行文脉络**

- 开源贡献的动态
- 确定你的贡献领域
- 实质性贡献
- 最后的想法

*（本段由正文结构与核心要点自动整理。）*

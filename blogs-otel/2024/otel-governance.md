# OpenTelemetry 治理委员会幕后

> 原文标题：Behind the scenes of the OpenTelemetry Governance Committee
> 原文链接：<https://opentelemetry.io/blog/2024/otel-governance/>
> 发布日期：文中未注明

---

## 核心要点

- 赞助 SIG：为新的特别兴趣小组提供支持和指导
- 代表项目：参加会议演讲、播客、审阅博客，从多角度理解 OpenTelemetry
- 审阅政策：更新项目政策，维护社区价值观和命名规范
- 定期沟通：与 SIG 维护者月度检查，了解需求和问题
- 冲突调解：调解社区争议，促进开放沟通文化

## 导读

作为 Grafana Labs 的首席工程师，我的工作重心在 OpenTelemetry：编写代码或维护 OTel Collector 组件与工具、协助近期的安全审计，以及在志同道合的人之间搭建桥梁——所有这些的最终目标都是帮助 OTel 社区作为一个整体取得成功。（全文分 7 个小节展开。）

---

近三年来，我也是 [OpenTelemetry 治理委员会（GC）](https://github.com/open-telemetry/community/blob/b35f0f6c9801bfbe894211fb3d95afa3157662ec/community-members.md?from_branch=main#governance-committee)的成员。我最初于 2021 年 10 月当选，随后在 2023 年 10 月再次当选，任期两年。OpenTelemetry 的 GC 成员与[技术委员会（TC）](https://github.com/open-telemetry/community/blob/b35f0f6c9801bfbe894211fb3d95afa3157662ec/community-members.md?from_branch=main#technical-committee)共同担任项目在 CNCF 视角下的官方维护者。

> 💡 **译注**：OpenTelemetry 治理委员会（GC）与技术委员会（TC）分工不同：TC 聚焦技术决策（如规范变更、代码捐赠、技术争议裁决），GC 承担战略角色（如项目路线图、社区治理）。GC 成员由社区选举产生。

TC [聚焦技术事务](https://github.com/open-telemetry/community/blob/a1cf837e5516294ce1b5023095467b24a7ff6f44/tech-committee-charter.md?from_branch=main)——例如确定规范可接受的变更、决定代码捐赠、解决技术分歧——而 GC [承担更具战略性的角色](https://github.com/open-telemetry/community/blob/614ece1538e6697842bc25d436d8d70ab6175808/governance-charter.md?from_branch=main)，包括定义项目整体路线图，并从各方面确保项目的持续成功，包括我们提供厂商中立的插桩与采集框架这一最初目标。

我认为基于个人经验分享 GC 成员角色与职责的一瞥会很有价值。我希望这能帮助在即将到来的选举中挑选候选人，也为潜在候选人提供更多对角色的洞察。需要指出的是，其他 GC 成员有不同的经验和职责。虽然这里列出的每项任务或职责并非每日都会发生，但在过去三年中每项至少发生过一次。

## 代表 OpenTelemetry 项目

我经常出席并在[会议上演讲](https://github.com/jpkrohling/talks)、参与播客、审阅博客文章，并与来自不同公司的个人交流。这帮助我从不同视角理解 OpenTelemetry——用户、库开发者、潜在贡献者以及新项目领域的倡导者。代表项目需要对项目方向有良好把握，并在考虑项目最佳利益的同时帮助他人。

担任代表是一个多面性的角色。它不仅涉及公开演讲和写作，还包括通过一对一对话了解社区的需求和关切。这个角色让我有机会与行业领袖建立联系、了解新兴趋势，并倡导 OpenTelemetry 的采用和发展。

有时我需要停下来思考自己在某件事上代表的是哪方利益。我必须在对话中明确：我是以 Grafana Labs 员工身份、OpenTelemetry Collector 负责人身份、更广泛的开源可观测性生态代表身份，还是 GC 成员身份发言。不同的角色自然会有不同视角，但在任何讨论中明确自己"戴着哪顶帽子"、并确保观点与该角色一致至关重要。

## 审阅项目政策

OpenTelemetry 项目像一个生命体，每天都在成长。作为 GC 成员，我的职责之一是审阅和更新项目政策，确保它们保持相关性和有效性。这包括识别当前政策的空白、在必要时起草新政策，以及更新现有政策以反映项目不断演变的需求。

我着力推进的两个关键领域是我们的[社区价值观](https://github.com/open-telemetry/community/blob/e9411eec532047b73e68acb492ff7dd3e2b91256/mission-vision-values.md?from_branch=main)以及针对外部项目和组件的命名政策建议。审阅价值观确保我们鼓励积极行为、遏制消极行为，营造协作与尊重的环境。此外，我们为生态系统中的项目和组件制定命名政策建议，以避免最终用户混淆并确保术语清晰。这有助于维护 OpenTelemetry 项目的完整性和一致性。

## 赞助 SIG

[任何人都可以提议](https://github.com/open-telemetry/community/blob/d90e0a58c738b3287f11aeb738b49eb2d63b6047/project-management.md?from_branch=main)在 OpenTelemetry 中成立新的 [SIG（Special Interest Group，特别兴趣组）](https://github.com/open-telemetry/community/blob/eee7126994dd85e1257f663969e8a84f8bd4a8f4/README.md?from_branch=main#special-interest-groups)。这些小组致力于推进 OTel 项目的某个特定部分，如新信号、语言 SDK/API 或语义约定。提案需要两位赞助人：一位来自 TC，一位来自 GC。作为 GC 成员意味着要了解当前和拟议中的 SIG，并对项目未来至关重要的倡议给予赞助。赞助不仅是形式，还包括积极参与 SIG 会议和讨论，理想情况下还通过编码、文档或 issue 分流做出贡献。

赞助 SIG 是一种有回报的体验。它让我能够培育创新想法并帮助它们成长为 OTel 项目不可或缺的部分。从 Profiling、Security 和 Contributor Experience 等 SIG 成立之初就参与，也让我对新倡议的挑战与成就有了独特视角。有些 SIG 只需少量审阅和社区导航建议，另一些则需要在招募团队成员或实施方面做更多工作。

## 与 SIG 维护者的沟通

OpenTelemetry 社区中一个相对较新的流程是 GC 与 SIG 维护者的[月度沟通](https://github.com/open-telemetry/community/blob/fe12ecb89802550b4d3daa9a30646157c540b391/gc-check-ins.md?from_branch=main)。每位 GC 成员被要求选择约 4 个 SIG，担任这些 SIG 与 GC 之间的联络人。每月一次，我会向 Collector、Operator、Security 和 Go Autoinstrumentation 的 SIG 维护者提问，例如：

1. 你的 SIG 中是否有需要 GC 介入的具体问题？
2. 你对当前贡献者/分流者/批准者/维护者的平衡是否满意？
3. GC 能做哪一件事来让你的工作更轻松？

这些回复是保密的，维护者知道他们可以带着任何问题找到我，比如社区成员之间出现冲突时。虽然我不能承诺解决每个问题，但我会致力于推动解决。这些沟通提供了一种结构化的方式来确保每个 SIG 都被倾听和支持，也有助于识别可能需要 GC 更广泛关注的模式或反复出现的问题。

## GC 会议

GC 成员参加[每周电话会议](https://docs.google.com/document/d/1-23Sf7-xZK3OL5Ogv2pK0NP9YotlSa0PKU9bvvtQwp8)，也可选择参加年度面对面领导力峰会。我们在不同时间举行规范和项目分流会议，以照顾不同时区。

这些会议对协调工作和做出战略决策至关重要。尽管时区带来挑战，GC 成员的投入确保我们维持一个有凝聚力且高效的治理结构。年度领导力峰会虽是可选项，但为深入讨论和团队建设提供了宝贵机会。

## 冲突调解

每个社区都有其挑战，OpenTelemetry 也不例外。来自不同背景、有不同个人和职业利益的人一起工作，冲突不可避免。作为 GC 成员，我积极调解社区冲突，倾听多方观点，在会议中做记录，并起草文件总结我对情况的理解。

虽然冲突调解不是我最喜欢的任务，但处理这些问题对项目的未来至关重要。指望冲突自行消失不是选项。调解不仅涉及解决争端，还涉及培育开放沟通和相互尊重的文化。通过这样做，我们确保社区始终是对所有贡献者友好且高效的环境。

## 对角色的反思

在过去三年中，我有幸在 OpenTelemetry GC 任职。我很幸运能为一家支持这一角色的公司工作，使我能够全身心投入 OpenTelemetry。这让我能够将这些任务作为日常工作的一部分来执行。

不过我也曾有过个人纠结。有几次我考虑不再寻求连任，以便把更多精力放在对项目的工程贡献上。我必须承认，我至今仍在努力寻找 GC 职责与工程工作之间的平衡。然而，过去三年中有一件事变得非常清晰：比我的个人贡献更重要的是确保我的努力能够扩展。这意味着指导 OpenTelemetry 社区中下一代潜在领导者，并充分记录我的活动以便他人接手这些任务。

通过分享我的经验，我希望潜在候选人能更好地理解 GC 角色，并能够回答一位前 GC 同事提出的关键问题："你期望在 GC 上做什么作为普通贡献者无法做的事？"虽然这个角色看似要求很高，但我们需要来自生态系统各领域、致力于项目成功的个人，即使他们每周只能投入几个小时。我确实认为成为 GC 的一部分应该是你日常工作的一部分，但它当然不需要是你的全职工作。

我也希望这篇文章为选民提供了在下次 GC 选举中应寻找候选人哪些品质的洞察。选择合适的候选人对 OpenTelemetry 的持续成功和增长至关重要。寻找那些不仅技术过硬，还展现出领导力、同理心和对社区承诺的个人。

---

## 总结

**关键结论**

- 赞助 SIG：为新的特别兴趣小组提供支持和指导
- 代表项目：参加会议演讲、播客、审阅博客，从多角度理解 OpenTelemetry
- 审阅政策：更新项目政策，维护社区价值观和命名规范

**行文脉络**

- 代表 OpenTelemetry 项目
- 审阅项目政策
- 赞助 SIG
- 与 SIG 维护者的沟通
- GC 会议
- 冲突调解
- 对角色的反思

*（本段由正文结构与核心要点自动整理。）*

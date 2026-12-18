# 来自 OpenTelemetry 贡献者体验调查的洞察

> 原文标题：Insights from the OpenTelemetry Contributor Experience Survey
> 原文链接：<https://opentelemetry.io/blog/2025/contribex-survey-results/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry 贡献者体验 SIG 对社区进行了调查，了解贡献体验并寻找改进方向
- 调查发现，参加 SIG 会议的贡献者（82% 认为会议有用）更有可能知道如何开始贡献、哪些提案会被接受以及如何解决问题
- 维护者报告拥有高度自治权（89% 评分 4-5 分），但只有不到一半了解领导委员会的优先级

## 导读

OpenTelemetry 贡献者体验 SIG（Contributor Experience SIG） [近期调查了](../contribex-survey/) 社区，了解为项目贡献是什么体验，以及我们如何改善贡献者体验。贡献者体验调查征集了贡献者对项目组织、SIG 贡献、与领导委员会互动以及活动参与等方面的看法。我们收到 120 份 [回复](https://github.com/open-telemetry/sig-end-user/tree/01bdcafbc787c0aa0b076ecd85432c24d50e62ac/end-user-surveys/contributor-experience?from_branch=main)，并听到了来自全部 47 个特别兴趣小组（SIG）的声音。我们将利用这些反馈让为 OpenTelemetry 贡献变得更轻松、更有收获。衷心感谢每一位参与调查的人！下面我们来回顾结果。（全文分 4 个小节展开。）

---

OpenTelemetry 贡献者体验 SIG（Contributor Experience SIG）
[近期调查了](../contribex-survey/) 社区，了解为项目贡献是什么体验，以及我们如何改善贡献者体验。贡献者体验调查征集了贡献者对项目组织、SIG 贡献、与领导委员会互动以及活动参与等方面的看法。我们收到 120 份
[回复](https://github.com/open-telemetry/sig-end-user/tree/01bdcafbc787c0aa0b076ecd85432c24d50e62ac/end-user-surveys/contributor-experience?from_branch=main)，并听到了来自全部 47 个特别兴趣小组（SIG）的声音。我们将利用这些反馈让为 OpenTelemetry 贡献变得更轻松、更有收获。衷心感谢每一位参与调查的人！下面我们来回顾结果。

## 关键要点

我们开展这项调查是为了了解项目可以在哪些方面做得更好。以下是我们学到的主要事项，以及我们可以为贡献者改进的领域：

- **入门**：48% 的新贡献者并不能自信地知道如何入门。SIG 内部和 SIG 之间的沟通、以及贡献指南需要改进。
- **SIG 会议**：82% 的贡献者认为 SIG 会议有用。参会与对在项目中导航和贡献的认知程度相关，但有些人不喜欢会议所要求的同步性。
- **工作流**：超过一半的贡献者无法及时获得对其贡献的反馈。他们还会遇到项目工具方面的头疼问题和把关瓶颈。
- **项目与子项目优先级**：不到一半的维护者能自信地说他们了解 OpenTelemetry 领导委员会的优先级。贡献者还表示子项目的优先级难以获知。
- **活动**：贡献者希望有更多以协作为导向而非以演讲为导向的线下活动。

## 详细洞察

本次调查共 42 个问题，覆盖了 OpenTelemetry 贡献者体验的方方面面。在本节中，我们对回复进行分析并总结所学。

某些分类的样本量较小，因此误差范围较高。我们在可能之处都附上了回复数量。

在我们的分析中，我们将自报数据视为真实，并将"同意"与"非常同意"合并，将"不同意"与"非常不同意"合并。因此，举例来说，当我们说"参加 SIG 会议的贡献者更可能知道如何开始在任何 SIG 中贡献"，我们的意思是那些_同意或非常同意_自己定期参加 SIG 会议的贡献者，更可能_同意或非常同意_自己知道如何开始贡献。

> 💡 **译注**：把「同意」与「非常同意」合并、并在每个结论旁标注回复数，是因为 42 道题摊到 120 位受访者后，很多细分格子只剩十来人：拆开 5 点量表看，几票之差就足以让结论翻转。也正因如此，文中「参会者更可能知道如何入门」是相关性而非因果——愿意来开会的人本就可能更投入，这个样本量撑不起因果推断。

### 关于受访者

我们听到了 120 位贡献者的声音，其中包括 45 位维护者，以及每个 SIG 至少一位贡献者。更多关于受访者的信息：

- 63% 任职于可观测性厂商。
- 20% 贡献时间不足六个月。
- 86% 居住在北美（45%）或
  [EMEA](https://en.wikipedia.org/wiki/Europe,_the_Middle_East_and_Africa)（41%）。这些数字与我们把
  [devstats 国家统计](https://opentelemetry.devstats.cncf.io/d/50/countries-statistics-in-repository-groups?orgId=1)
  按地区归类后算出的 39% 和 43% 大致吻合。
- 43% 用个人时间贡献。
- 71% 是 OpenTelemetry 组织的成员。

### 项目组织

我们请贡献者谈谈他们对 OpenTelemetry 项目在组织和运营方面的感受。他们是否知道如何入门？能否自行解决问题？SIG 会议是否有用？

在像 OpenTelemetry 这样的大型开源项目中知道如何入门颇具挑战。我们聚焦于最新贡献者——参与项目不足两年的人——以了解项目的入门引导流程表现如何。在这一类别的 56 位受访者中，略超半数知道如何在任何 OpenTelemetry SIG 中入门。但这仍意味着 48% 的新贡献者不能自信地知道如何入门。改进各项目的
[贡献指南](https://github.com/open-telemetry/sig-contributor-experience/issues/31)
的工作正在进行中，但 OpenTelemetry 的贡献者入门体验显然还有改进空间。

![一张 100% 堆叠条形图，展示知道如何入门的新贡献者比例](<https://opentelemetry.io/blog/2025/contribex-survey-results/chart-1-get-started.png)

改善入门体验的潜在方式之一是鼓励新贡献者参加 SIG 会议。在回答了该问题的受访者中，**82% 认为 SIG 会议有用**。进一步的调查分析证实了会议的有用性。

例如，我们发现定期参加 SIG 会议的贡献者更可能知道如何开始在任何 SIG 中贡献。

![一张堆叠条形图，展示参会者中知道如何入门的比例](<https://opentelemetry.io/blog/2025/contribex-survey-results/chart-2-meeting-attendance-get-started.png)

参加 SIG 会议可能还有其他益处。参会者更可能知道哪些提案更有可能被接受，以及如何贡献自己想贡献的内容。

![一张柱状图，展示参会者与非参会者中知道哪些提案会被接受、如何贡献自己想要的内容以及能够解决问题的比例](<https://opentelemetry.io/blog/2025/contribex-survey-results/chart-3-meeting-attendance-other-knowledge.png)

### 为 SIG 贡献

为像 OpenTelemetry 这样的开源项目贡献需要时间——既来自贡献者，也来自评审人。为了评估项目在提供及时反馈方面的表现，我们询问了受访者关于其体验的问题。回答者中不到一半（98 份回复中的 48 份，即 49%）能获得及时反馈。当我们把这些答案与贡献者对项目决策周密程度的看法进行比较时，得到下面的热力图。我们可以粗略得出结论：当贡献者获得及时反馈时，他们更可能认为决策足够周密。但分析这些数据也引出一个重要问题：我们不知道开源项目中及时反馈的合理基线是什么。我们鼓励其他开源项目也开展贡献者调查，以便把它们的贡献者体验与 OpenTelemetry 贡献者的体验进行比较。

![一张热力表，对比及时反馈问题与决策过程周密程度问题的回答](<https://opentelemetry.io/blog/2025/contribex-survey-results/chart-4-timely-feedback.png)

调查还询问贡献者最终是否能够为自己和用户解决问题。我们把这些答案与贡献者的资历做了比较。结果显示，更大比例的新贡献者——资历不足两年者——能够解决问题：新贡献者为 77%，而有经验的贡献者为 65%。

![一张堆叠条形图，展示新贡献者与有经验贡献者中能解决问题的比例](<https://opentelemetry.io/blog/2025/contribex-survey-results/chart-5-solve-problems.png)

我们的开放式问题收到了
[许多深思熟虑的回复](https://github.com/open-telemetry/sig-end-user/blob/5960784a7e300dc23cbde4fba1bf391180a9e79f/end-user-surveys/contributor-experience/otel-contributor-experience-survey-free-form-questions.csv?from_branch=main)：

> "关于项目组织或你的贡献体验，你还有其他意见吗？关于 OTel 贡献者体验，你希望看到什么被添加或改变？"

答案大致分为四类：工具、沟通与文档、会议和工作流。

#### 工具

- 仓库需要更多自动化。
- 构建流程应在各 SIG 和仓库之间保持一致。
- 某些仓库的 CI 流程令人痛苦，审批缓慢时需要反复运行。
- 需要一个用于跟踪代码变更的单一信息源，而不是翻阅发布说明。

#### 沟通与文档

- 所有 SIG 应与 SIG Comms 对齐，让官方文档成为所有参考资料和教学材料的首选去处。
- 大多数贡献指南需要改进。
- 缺少为 Collector 贡献组件的优质"入门"材料。
- 新贡献者不清楚如何帮忙、如何创造价值，因为子项目优先级不清，仓库 issue 数量众多且难以查找和理解。有些贡献者选择 fork 而非向上游贡献。
- 不清楚应向哪个 SIG 提交提案，导致贡献者在 SIG 之间被推来推去。

#### 会议

- 有些人无法参加或不便参加 SIG 会议。
- 对于简单的 issue 或 PR，不应要求开会才能推进，但往往似乎这是唯一推进工作的方式。
- 对偏好异步工作的人来说，会议驱动的决策是个问题。

#### 工作流

- 负担过重的子项目或组件应增加维护者。把贡献体验做得尽可能积极、友好，是招募新项目负责人的好办法。
- 负担过重的仓库应考虑调整写权限。
- 评审和讨论极其缓慢，或许过于周密。
- 少数 SIG 领导者的把关使进展缓慢。

### 维护者、技术委员会与治理委员会

OpenTelemetry 维护者占调查受访者的 37.5%。我们请他们就担任领导角色的贡献体验进行反馈。他们感到多大自主性？为使 SIG 符合规范需要做多少工作？是否得到技术委员会和治理委员会的支持？

维护者表示感受到高度的自主性。在 1（低）到 5（高）的量表上，没有人把自主性评为低于 3，89% 把自主性评为 4 或 5。

![一张柱状图，展示维护者对项目自主性感受的 3、4、5 评分数量](<https://opentelemetry.io/blog/2025/contribex-survey-results/chart-6-autonomy.png)

在 43 位就其 SIG 是否符合 OpenTelemetry 规范作答的维护者中，16 位表示其 SIG 尚未实现规范。其余 27 位将其 SIG 评为基本符合、主要符合或完全符合。近 50% 表示其项目主要符合。

![一张柱状图，展示声称其项目远未符合、主要符合或完全符合项目规范的维护者数量](<https://opentelemetry.io/blog/2025/contribex-survey-results/chart-7-spec-compliance.png)

三分之二的维护者受访者（44 人中的 29 人）与技术委员会或治理委员会有过互动，但其中不到一半知道领导委员会的优先级。

![一张 100% 堆叠条形图，展示维护者是否知道领导层优先级各回答的百分比](<https://opentelemetry.io/blog/2025/contribex-survey-results/chart-8-leadership-priorities.png)

与技术委员会和治理委员会相关的其他问题的回复正在另行整理和分析，与本文分开。我们计划在不久的将来在公开渠道向 OpenTelemetry 维护者和委员会呈现结果。

### 活动

我们请受访者用自己的话说明哪种活动对项目发展有用。32 位贡献者作了回答，几乎所有人都表示希望有更多线下活动。许多人还明确表示，他们更希望把时间花在彼此协作上而不是听演讲。我们把回复粗略分为六个类别。有些回复落入多个类别。

![一张柱状图，展示落入每种活动类别的回复数量](<https://opentelemetry.io/blog/2025/contribex-survey-results/chart-9-event-categories.png)

我们还询问贡献者过去和未来参加
[KubeCon + CloudNativeCon](https://www.cncf.io/kubecon-cloudnativecon-events/)——云原生技术旗舰大会——的情况。随着首届
[KubeCon Japan](../kubecon-japan/) 于 2025 年 6 月举办，目前共有 5 场 KubeCon 大会：中国、欧洲、印度、日本和北美。以下是我们了解到的关于 OpenTelemetry 贡献者参加 KubeCon 活动的情况。

世界各区域超过一半的受访者过去曾参加或计划未来参加 KubeCon。

> **过去曾参加或计划参加任意 KubeCon 活动的受访者百分比**<br>_按居住地区_
>
> | 亚洲、太平洋岛屿、澳大利亚和新西兰（14） | 中美洲、加勒比和南美洲（7） | 欧洲、非洲和中东（65） | 北美（56） |
> | :---------------------------------------------------: | :--------------------------------------------------: | :-------------------------------------: | :----------------: |
> |                          71%                          |                         57%                          |                   71%                   |        64%         |

我们很想知道哪些 KubeCon 大会能吸引更多来自大会举办地区以外的 OTel 参会者。来自印度和日本的 KubeCon 大会的受访者总共只有 5 位报告参会，因此我们未将它们纳入以下比较。但值得注意的是，这 5 位受访者全部来自 APAC 以外的地区。在其余 3 场大会中，KubeCon 北美吸引了最大比例来自其他地区的 OpenTelemetry 贡献者。

![一张柱状图，展示来自大会同一地区和其他地区的参会者比例](<https://opentelemetry.io/blog/2025/contribex-survey-results/chart-10-kubecon-regions.png)

在那些曾参加或计划未来参加 KubeCon 的受访者中，绝大多数对自己地区举办一场独立的、仅供 OpenTelemetry 贡献者参加的活动感兴趣：73 人中的 63 人（86%）会参加。相比之下，那些未曾也不打算参加 KubeCon 的受访者，对自己地区举办一场专门贡献者活动的兴趣略低：46 人中的 34 人（74%）表示会参加。

我们分析了最后一个活动问题：如果你曾参加过 KubeCon + CloudNativeCon，你是否参与过 OpenTelemetry 相关活动，包括 OpenTelemetry Observatory、Contribfest 或维护者议题？在 73 位曾参加或将要参加会议的受访者中，53 人（73%）表示也至少参加过一次 OTel 专属活动。

![一张柱状图，展示也至少参加过一次 OTel 专属活动的参会者数量](<https://opentelemetry.io/blog/2025/contribex-survey-results/chart-11-kubecon-activities.png)

### 调查反馈

最后，我们请受访者就调查本身给出反馈。多次出现的回答之一是：受访者希望有就特定子项目回答问题或反馈的途径。我们将研究在未来的调查中提供此类方式。

## 了解更多

详细结果请见匿名化的
[调查回复](https://github.com/open-telemetry/sig-end-user/tree/01bdcafbc787c0aa0b076ecd85432c24d50e62ac/end-user-surveys/contributor-experience?from_branch=main)。

## 你的反馈至关重要

再次感谢每一位参与调查的人！你的反馈对引导 OpenTelemetry 未来的发展、确保它持续满足你不断演进的需求至关重要。请通过以下渠道保持联系并了解即将到来的调查：

- [#otel-contributor-experience Slack 频道](https://cloud-native.slack.com/archives/C06TMJ2R0SK)
- [#otel-sig-end-user Slack 频道](https://cloud-native.slack.com/archives/C01RT3MSWGZ)
- [终端用户资源页面](https://opentelemetry.io/community/end-user/)

---

## 总结

**关键结论**

- OpenTelemetry 贡献者体验 SIG 对社区进行了调查，了解贡献体验并寻找改进方向
- 调查发现，参加 SIG 会议的贡献者（82% 认为会议有用）更有可能知道如何开始贡献、哪些提案会被接受以及如何解决问题
- 维护者报告拥有高度自治权（89% 评分 4-5 分），但只有不到一半了解领导委员会的优先级

**行文脉络**

- 关键要点
- 详细洞察
- 了解更多
- 你的反馈至关重要

*（本段由正文结构与核心要点自动整理。）*

# 云原生十年：TOC 重构技术小组

> 原文标题：10 Years in Cloud Native: TOC Restructures Technical Groups
> 原文链接：https://www.cncf.io/blog/2025/05/07/10-years-in-cloud-native-toc-restructures-technical-groups/
> 发布日期：2025-05-07

---

## 核心要点

- CNCF TOC 批准重构技术咨询小组（TAG）体系：项目数从 2015 年建会时的 4 个涨到如今的 223 个（其中 16 个已归档），2019 年 6 月为 37 个，原有的 TAG 结构已经撑不住这个规模。
- 新结构只保留四种组织单元：Technical Advisory Group（长期、有 lead、有 charter）、Subproject（长期、需持续运营）、Initiative（轻量、时间受限）、Technical Community Group（无主席、类似 BoF，在 TOC 结构之外）。
- TAG 从原来的若干小组收敛为 5 个：Developer Experience、Infrastructure、Operational Resilience、Security and Compliance、Workloads Foundation，每个 TAG 由 3 名 Chair 和 5 名 Technical Lead 领导。
- TOC 直属层面保留 1 个 Initiative（Artificial Intelligence）和 3 个 Subproject（Contributor Strategy and Advocacy、Mentoring、Project Reviews）。
- 时间线很紧：Chair 与首批 Technical Lead 提名 5 月 19 日截止，新领导层 6 月 2 日就位，五个 TAG 从 6 月 9 日那一周开始开会。
- 除 `#cncf-mentoring` 与 `#maintainer-circle` 外，现有 TAG 及 TAG 工作组的 Slack 频道将于 2025 年 6 月 24 日归档，社区成员会被迁移到新频道。

## 导读

管理 223 个项目不能靠一套 2019 年为 37 个项目设计的组织结构。这篇公告说明了 CNCF TOC 如何把技术小组体系重构成四类边界清晰的单元，并把松散的 TAG 收敛成五个按问题域划分的常设小组。文章给出完整的组织单元定义表、新任 TAG 的职责范围、关键时间节点和迁移安排。读完之后你能对上「老 TAG / 工作组」到「新 TAG / Subproject / Initiative」的映射关系，也知道作为社区成员该往哪个频道和会议去。

---

CNCF Technical Oversight Committee（TOC）是负责维护 CNCF 技术愿景的技术治理机构。CNCF 于 2015 年成立时，以及到 2016 年，只有四个[贡献给基金会并被接受的项目](https://www.cncf.io/project-metrics/)。到 2019 年 6 月，这个数字增长到 37 个，[TOC 批准设立 SIG](https://www.cncf.io/blog/2019/06/24/toc-approves-cncf-sigs-and-creates-security-and-storage-sigs/)，后来改名为 Technical Advisory Group。截至目前，共有 223 个项目贡献给 CNCF，其中 16 个已归档。

为了与生态一同成长，TOC 批准了[技术咨询小组的重构方案](https://docs.google.com/presentation/d/1yXHP0tPiAS8Mnzo0K2ntHGn3Y2TwzYkYYT0BGUWry-k/edit?usp=sharing)，以及直接隶属于 TOC 结构的其他技术小组的调整。这些技术小组的使命是支撑 CNCF 项目，定义并推进与云原生系统、应用、架构各技术领域内项目相关的实践、标准与评估，为社区和项目采用者创造价值。这通过解决采用者面临的关键问题、构建健壮的云原生生态，来支撑 CNCF 的技术愿景。

重构目前正在进行中！关于旧 TAG 与工作组到新 TAG、Subproject、Initiative 的映射，请参阅 [2025 年 3 月 18 日的 TOC 更新](https://docs.google.com/presentation/d/150xeiMIMCqewMq6Q1KUwLmPF8HbzUQwecWVIbH6yefk/edit?slide=id.g3413bee9567_0_0#slide=id.g3413bee9567_0_0)。

TOC 感谢众多出色的 TAG 与工作组主席、技术负责人和社区成员，是你们让最初的十年取得成功。过去两年，TOC 一直与现有 TAG 合作，识别 TAG 结构中这些可改进之处，并真诚感谢各位的耐心、意见与支持，使这次重构得以成行。我们期待继续与大家一同工作、一同扩展。

***按照[重构时间线](https://github.com/cncf/toc/issues/1636)，领导岗位的[提名现已开放](https://github.com/cncf/toc/issues?q=is%3Aissue%20state%3Aopen%20nomination)。Chair 与首轮 Technical Lead 的提名于 5 月 19 日截止，新领导层将于 6 月 2 日就位。新 TAG 的 DRAFT Charter 已可查阅——新领导层就位后将参与 Charter 的最终定稿。***

请参加 [5 月 20 日的 TOC 公开会议](https://github.com/cncf/toc/issues/1614)，了解下一次 TOC 重构进展，并听取当前 Initiative 与 Subproject 申请的评审。

## 新 TOC 技术小组结构

TOC 是最高层治理机构，负责维护 CNCF 的技术愿景、批准与归档项目、推动 CNCF 项目间的通用实践。为了与生态一同扩展，TOC 批准设立以下组织单元。

| 类型 | 说明 | 特征 |
| --- | --- | --- |
| **Technical Advisory Group（TAG）** | TOC 之下的主要组织单元，对齐某个行业问题域，或服务于各 TAG 与 CNCF 项目共同需求的团队。 | 长期存在，设有 lead，有明确的 charter，向项目、其他 TAG 或 TOC 提供服务，并向 TOC 汇报。 |
| **Subproject** | 作为某个 TAG 一部分、或直接隶属 TOC 的持续性或「永久性」项目/计划。 | 长期存在，设有 lead，是需要持续运营的服务或事物，有定义范围的 charter，向父级小组（TAG 或 TOC）汇报。 |
| **Initiative** | 用于 TAG 或 TOC 工作的轻量组织单元，范围收紧、有明确时限。 | 短期存在，目标导向，由 Technical Lead 或 TOC 成员领导并汇报，向父级小组汇报，范围非常窄且明确。 |
| **Technical Community Group** | 面向某个主题或领域的团队，作为社区成员讨论、分享知识、协调潜在未来计划的聚集点。 | 没有 Chair 或 Technical Lead，类似 BoF 或讨论组，[在 TOC 直接结构之外](https://github.com/cncf/communitygroups/)。 |

> 💡 **译注**：为什么要把「Subproject」和「Initiative」拆开？2019 年那套 TAG 只有一种长期形态，任何想做的事都得先申请成为一个常设小组，于是「验证一个想法值不值得做」和「长期运营一项服务」用了同一套门槛。结果是轻量的事被重流程拖慢，重的事又缺少 charter 与持续投入的约束。拆开之后，Initiative 有明确结束时间、只要求一位 Technical Lead 负责，适合先跑三五个月看结论；Subproject 则必须长期有人运营、有 charter 定义范围。判断标准很简单：这件事做完就结束了，还是需要一直有人管。

## 公布：新的 TOC 技术小组

在 TOC 层面，Initiative 与 Subproject 由 TOC 会同 CNCF Projects Team 领导。TAG 由三名 Chair 和五名 Technical Lead 领导，他们由 TOC 新近选出——提名正在进行中。

| 名称 | 说明 / 范围 | 会议 |
| --- | --- | --- |
| **TOC Initiatives** | | |
| Artificial Intelligence | TOC 批准的、与人工智能和机器学习相关的 Initiative。[#toc-artificial-intelligence-initiatives](https://cloud-native.slack.com/archives/C08K71W9HAS) | 开始：[2025 年 5 月 16 日 7:00 am PT](https://zoom-lfx.platform.linuxfoundation.org/meeting/96058530101?password=1b424910-5d44-493f-b3ef-0c7ccd8de312) |
| **TOC Subprojects** | | |
| Contributor Strategy and Advocacy | 为项目维护者提供建设社区、融入更大生态的指导，以及在技术领域做布道的指导。[#maintainers-circle](https://cloud-native.slack.com/archives/C014YQ8CDCG) | 开始：[2025 年 5 月 20 日](https://zoom-lfx.platform.linuxfoundation.org/meetings/toc-contributor-strategy-subproject?view=list) [11:00 am PT](https://zoom-lfx.platform.linuxfoundation.org/meetings/toc-contributor-strategy-subproject?view=list) |
| Mentoring | CNCF 参与多种导师计划。CNCF 是学习、写代码、写文档、参与和贡献的好地方。本 Subproject 聚焦导师计划，把导师与学员配对。[#cncf-mentoring](https://cloud-native.slack.com/archives/CGPK98JNQ) | 下一次：[2025 年 5 月 15 日 10:00 am PT](https://zoom-lfx.platform.linuxfoundation.org/meetings/toc-mentoring-subproject?view=list) |
| Project Reviews | 对项目进行治理与技术评审。[#cncf-project-reviews](https://cloud-native.slack.com/archives/C08M8L74NAJ) | 开始：[2025 年 5 月 13 日](https://zoom-lfx.platform.linuxfoundation.org/meetings/toc-project-reviews-subproject?view=list) [5:00am PT / 2:00pm CEST](https://zoom-lfx.platform.linuxfoundation.org/meetings/toc-project-reviews-subproject?view=list) |
| **Technical Advisory Groups** | | |
| Developer Experience | 数据库、微服务、流处理、消息、API 管理、开发者框架、开发者体验。[#tag-developer-experience](https://cloud-native.slack.com/archives/C08KGCXB458) | 开始：[2025 年 6 月 9 日当周](https://zoom-lfx.platform.linuxfoundation.org/meetings/tag-developer-experience?view=list) |
| Infrastructure | 数据、存储、网络、DNS、计算、服务网格、Infrastructure-as-Code、边缘、主权、负载均衡。[#tag-infrastructure](https://cloud-native.slack.com/archives/C08KBH3RA1K) | 开始：[2025 年 6 月 9 日当周](https://zoom-lfx.platform.linuxfoundation.org/meetings/tag-infrastructure?view=list) |
| Operational Resilience | 可观测性、管理、业务连续性、资源优化、成本效率、能耗、性能、故障排查、测试、可靠性、Day 2 Ops、Chaos Engineering。[#tag-operational-resilience](https://cloud-native.slack.com/archives/C08KGDENK34) | 开始：[2025 年 6 月 9 日当周](https://zoom-lfx.platform.linuxfoundation.org/meetings/tag-operational-resilience?view=list) |
| Security and Compliance | 安全卫生、Policy-as-code、合规、审计、威胁建模、安全软件供应链、风险管理。[#tag-security-compliance](https://cloud-native.slack.com/archives/C08JZ9YLAA3) | 开始：[2025 年 6 月 9 日当周](https://zoom-lfx.platform.linuxfoundation.org/meetings/tag-security-and-compliance?view=list) |
| Workloads Foundation | 容器、操作系统、运行时、虚拟机、Serverless、Web Assembly、批处理、调度器、编排器、部署、动态扩缩、CI/CD。[#tag-workloads-foundation](https://cloud-native.slack.com/archives/C08K71W9HAS) | 开始：[2025 年 6 月 9 日当周](https://zoom-lfx.platform.linuxfoundation.org/meetings/tag-workloads-foundation?view=list) |

## 如何参与

1. TAG Chair 与 Technical Lead 的[提名现已开放](https://github.com/cncf/toc/issues?q=is%3Aissue%20state%3Aopen%20nomination)。
   - DRAFT TAG Charter 已可查阅。
   - TAG 领导层将于 6 月 2 日就位，并开始定稿新的 TAG Charter。

2. 有想法帮助项目、维护者或云原生生态？
   - [请在 TOC 仓库提交新的 Initiative 请求 Issue。](https://github.com/cncf/toc/issues)
   - 任何个人或团队都可以在新结构下申请 Initiative。TOC 或 TAG 领导层会提供监督，推动 Initiative 走向完成。
   - [TOC 将在 5 月 20 日的公开会议上评审 Initiative。](https://github.com/cncf/toc/issues/1614)

3. 随着新结构铺开，请加入新的 CNCF Slack 频道。除 `#cncf-mentoring` 与 `#maintainer-circle` 外，当前所有 TAG 及 TAG 工作组的 Slack 频道将于 2025 年 6 月 24 日归档。社区成员可能会被迁移到新频道。
   - [#toc-artificial-intelligence-initiatives](https://cloud-native.slack.com/archives/C08K71W9HAS)
   - [#cncf-mentoring](https://cloud-native.slack.com/archives/CGPK98JNQ)
   - [#cncf-project-reviews](https://cloud-native.slack.com/archives/C08M8L74NAJ)
   - [#maintainers-circle](https://cloud-native.slack.com/archives/C014YQ8CDCG)
   - [#tag-developer-experience](https://cloud-native.slack.com/archives/C08KGCXB458)
   - [#tag-infrastructure](https://cloud-native.slack.com/archives/C08KBH3RA1K)
   - [#tag-operational-resilience](https://cloud-native.slack.com/archives/C08KGDENK34)
   - [#tag-security-compliance](https://cloud-native.slack.com/archives/C08JZ9YLAA3)
   - [#tag-workloads-foundation](https://cloud-native.slack.com/archives/C08K71W9HAS)

---

## 总结

- **重构的直接诱因是数量级变化**：项目从 4 个到 223 个，2019 年那套按技术领域切分的 TAG 在数量和边界上都失配，于是把「长期常设」与「短期任务」明确分成两类组织单元。
- **TAG 的边界从技术栈转向问题域**。五个新 TAG 里，只有 Infrastructure 和 Workloads Foundation 还接近原来的技术分层，而 Developer Experience、Operational Resilience、Security and Compliance 是按「采用者要解决的问题」切的，这正是公告说的「为采用者解决关键问题」。
- **Initiative 是这次结构里最值得注意的新单元**。它不需要常设团队，任何人或团队都可以在 TOC 仓库提 Issue 申请，由 TOC 或 TAG 领导层提供监督——这降低了发起跨项目工作的门槛，但也意味着它的产出依赖发起人的持续投入。
- **落地节奏很紧**：提名 5 月 19 日截止、领导层 6 月 2 日就位、TAG 会议 6 月 9 日当周开始、旧 Slack 频道 6 月 24 日归档。如果你在某个 TAG 的工作组里有活跃讨论，需要在这之前把上下文迁到新频道，否则历史记录会随归档一并沉底。
- **注意 Charter 还是 DRAFT**。新 TAG 的实际职责边界要等领导层就位后定稿才能确定，现在按 Charter 草稿去判断某个议题归哪个 TAG，可能会有偏差。

# VictoriaMetrics 2025 开发者体验：年度回顾

> 原文标题：VictoriaMetrics 2025 Developer Experience: A Year in Review
> 原文链接：https://victoriametrics.com/blog/victoriametrics-2025-developer-experience-a-year-in-review/
> 发布日期：2025-12-19

---


## 核心要点

- 2025 年对 VictoriaMetrics 而言是里程碑式的一年——不仅体现在产品改进、新能力与更广泛的采用上，也体现在我们在全球开源与云原生生态中强大而持续的存在感
- 2026 年有望成为技术不仅能力增长、思考也更成熟的一年
- 下图示意我们 2025 年在生态中的参与层次
- 就个人而言，2025 年对我也是意义非凡的一年
- 我有幸获得更广泛开源社区的认可，荣获 OpenTelemetry Contributor 2025 Award

## 导读

2025 年对 **VictoriaMetrics** 而言是里程碑式的一年——不仅体现在产品改进、新能力与更广泛的采用上，也体现在我们在全球开源与云原生生态中强大而持续的存在感。（全文分 9 个小节展开。）

---

我们的使命始终清晰：**为 metrics、logs 与 traces 打造简单、可靠、高效的开源监控与可观测性方案。** 今年，我们通过对社区、协作与开放标准的深度投入强化了这一使命——从会议讲台与代码评审，到 SIG 会议、unconference 环节，以及无数走廊里的对话。

## 2025 年关键亮点

今年的演讲与讨论清晰地展现了云原生社区把精力投向何处。OpenTelemetry 与可观测性是反复出现的主题，涵盖遥测数据的扩展、对日益复杂系统的监控，以及把机器学习应用于异常检测与排障工作流等话题。

安全仍是核心关切，policy-as-code、软件供应链安全与系统性问题的早期发现受到高度关注。可持续性与成本效率持续升温，不仅是基础设施挑战，也成为设计原则。

最引人注目的是对真实用户体验的强调。在各类会议与 meetup 上，从业者分享了团队如何处理故障、响应事件、改进自动化——无论是通过负责任的 AI 工作流、更聪明的遥测策略，还是降低能耗。

整个生态中一个尤其醒目的主题，是直面「房间里的大象」：我们真正需要监控与摄入多少数据？如何在高效扩展的同时最大化遥测数据的价值？我们是否真正充分利用了已经收集到的数据？

> 💡 **译注**：这里的「吃多少数据」本质上是遥测治理问题——采样、聚合、降精度、按信号分层存储，都是把「摄入量」与「保留价值」解耦的手段；VictoriaMetrics 的 downsampling 与 retention filter 正是这一思路的产品化。

## 遍布云原生版图的全球存在

与其简单列出我们参加过的活动，不如强调我们参与的广度与影响。作为 **CNCF Silver 赞助商**，VictoriaMetrics 不仅通过参与活动支持云原生生态，还向 CNCF 博客贡献技术内容，与更广泛的社区分享实践经验、最佳实践与教训。

在整个 2025 年，VictoriaMetrics 在欧洲、北美与拉美保持持续存在——在每一层级与生态互动，从 **KubeCon + CloudNativeCon London** 与 **Atlanta** 这样的行业大型会议，到**欧洲各地 Cloud Native Days** 这类更偏社区驱动的聚会。

我们在其中许多活动上登台，分享经验、最佳实践与深度技术洞见，主题包括：

- 高基数指标，以及缓解基数压力的实用策略
- 高效且可持续的可观测性架构
- 可扩展、低延迟的日志摄入与查询管道
- 在多样环境中实施 OpenTelemetry 插桩的最佳实践
- 设计自我观测（self-observing）的监控系统并消除可见性盲区
- 面向大规模 Kubernetes 的高成本效益监控模式
- 在保持性能与可靠性的前提下扩展时间序列摄入
- AI 辅助监控与 MCP 生态的未来

这种全球性的演讲存在并不只是为了曝光。它关乎教育、知识分享，以及强化那些重视开放、厂商中立工程的社区。

我们自豪地参与了 **FOSDEM**、**OSMC**、**FrOSCon** 与 **Linux Foundation Member Summit** 等重要开源活动。我们的参与也延伸到专业领域——SRE、大数据、开发者生态与 OSS 倡导——通过 **SREDay**、**Devoxx Poland**、**Big Data Europe**、**DevFest** 与 **DevConf.CZ** 等会议。这种跨学科的参与，帮助把可观测性带到每一类构建者身边，从后端开发者与 SRE 到数据工程师与平台团队。

下图示意我们 2025 年在生态中的参与层次：

```
   ┌────────────────────────────────────────────────────────────┐
   │  大会层：KubeCon EU / NA、Observability Day、PromCon EU    │
   ├────────────────────────────────────────────────────────────┤
   │  区域层：Cloud Native Days（欧洲多站）、KCD Warsaw 等      │
   ├────────────────────────────────────────────────────────────┤
   │  专业领域：SREDay、Devoxx、Big Data Europe、DevFest、      │
   │            DevConf.CZ、FOSDEM、OSMC、FrOSCon               │
   ├────────────────────────────────────────────────────────────┤
   │  社区层：Merge-Forward、Neurodiversity、CNCF 博客投稿      │
   └────────────────────────────────────────────────────────────┘
        ▲                                      │
        └──── 赞助（KubeCon、Observability Day、OSMC…）◀──┘
```

## 特别认可：OpenTelemetry Contributor 2025 奖

就个人而言，2025 年对我也是意义非凡的一年。我有幸获得更广泛开源社区的认可，荣获 [OpenTelemetry Contributor 2025 Award](https://opentelemetry.io/blog/2025/community-awards-winners/)。

在与 OpenTelemetry 社区的合作中，我们在 KubeCon 亚特兰大录制了一期特别的现场版 [Humans in OTel](https://www.youtube.com/watch?v=NzbDui8hDdo)，回顾这一年的贡献与协作。我还在博客[文章](https://medium.com/@dianatodea/the-unofficial-guide-to-contributing-to-opentelemetry-where-to-look-and-who-to-talk-to-9de04ae75fe0)中分享了自己的 OpenTelemetry 之旅，为刚进入云原生生态的开发者提供指引、技巧与资源。

我尤其感谢 VictoriaMetrics 在这段旅程中持续的支持。他们的鼓励给了我贡献、试验并与更广泛社区分享所学所得的空间。

## 赞助生态

除代码贡献与会议演讲之外，我们持续赞助重要的社区聚会，包括：**KubeCon + CloudNativeCon EU & US**、**Observability Day EU & US**、**PromCon EU**、**OSMC**、**Cloud Native Valencia**。

这些赞助体现了我们的长期信念：可持续的生态需要共同承担责任，而强大而包容的社区会让所有人受益。

我们在 2025 年的影响，不只来自台上的演讲者，也来自整个 VictoriaMetrics 团队在多个战线上的工作。团队成员与线上及异步社区互动，提供技术指导与支持，贡献市场素材与推广，并帮助建立有意义的伙伴关系。无论是在现场还是远程参与，他们的努力确保每一次互动都带来真实价值，并强化我们对开源与开发者友好可观测性的承诺。

## 幕后

会议讲台是最显眼的部分，但我们许多影响发生在幕后。赞助与演讲最重要的意义，是有机会见到我们的用户——回答他们的问题、演示我们的产品、认真倾听他们的反馈。

这些对话不仅宝贵，它们正是我们塑造、验证与改进产品与服务的核心。

我尤其享受参与 CNCF [Merge-Forward](https://community.cncf.io/merge-forward/) 社区，它致力于为科技领域中代表性不足的群体营造安全与支持性的空间。[Catherine Paganini](https://www.linkedin.com/in/catherinepaganini/) 在建设这个友好社区中发挥了关键作用，我也很高兴作为联合负责人之一加入 [Neurodiversity](https://community.cncf.io/neurodiversity/) 倡议。

在 KubeCon 亚特兰大上，**Merge-Forward** 各工作组首次面对面会面，讨论包容性、可访问性与社区支持方面的最佳实践。我们在 **theCUBE** 的包容性与可访问性[访谈](https://siliconangle.com/2025/11/13/accessibility-meets-open-source-collaboration-kubeconna/)，帮助这些对话进一步传播，让我们触达更广泛的受众，并鼓励未来的盟友参与进来。

## 展望 2026

展望 2026 年，我预期社区会更加重视包容性与可访问性，凸显工程与技术中「人」的一面。团队会越来越多地考虑系统能做什么之外的问题——它们服务于谁，以及多元视角如何带来更好的方案。

AI 会继续演进，但会以更有意识、更成熟的方式，在创新与责任、伦理、可持续性之间取得平衡。可持续性本身仍将是核心，其影响不仅在于基础设施选择，也在于我们如何设计工作流、流程与日常工程实践。

随着系统复杂度增长，可能会出现新的初级任务，而创造性与战略性工作会变得更细腻——需要技术能力、批判性思维与更广的系统意识的融合。2026 年有望成为技术不仅能力增长、思考也更成熟的一年。

## 感谢

2025 年之所以非凡，是因为你们——我们的贡献者、用户、伙伴、客户与社区成员。你们的反馈、pull request、issue 报告、会议对话与持续支持，驱动着我们做的一切。让我们共同迎接一个更具协作性、更开放、更可持续的 2026。

## VictoriaMetrics 2025 年 12 月虚拟 Meetup

错过了直播？你现在可以回顾我们在[今年最后一场虚拟 meetup](https://www.youtube.com/watch?v=yuZ_JkOx1uo) 中的全部 VictoriaMetrics 更新。

## 2025 年精选演讲

1. [FOSDEM 2025: Roman Khavronenko - ”How to monitor the monitoring”](https://archive.fosdem.org/2025/schedule/event/fosdem-2025-5388-how-to-monitor-the-monitoring/)
2. [KCD Warsaw 2025: Aliaksandr Valialkin - “Cost-Effective Monitoring in Kubernetes”](https://youtu.be/VLBoL5mdHVs?si=thClmf6Pyx6m_OG9)
3. [FroSCon 2025: Jose Gómez-Sellés - “Scale Your Monitoring Solution With the VictoriaMetrics Ecosystem”](https://youtu.be/KiyzGDH_tho?si=h3-hM9B6adTihrAG)
4. [DevConf.CZ 2025: Aliaksandr Valialkin - “How to Efficiently Manage Logs in Large-Scale Kubernetes Clusters”](https://youtu.be/Kmm5HmSLiyM?si=jygEPZfdpZ_vBVwU)
5. [Cloud Native Bergen 2025: Diana Todea - “Beyond Prometheus: pushing the boundaries of scalable monitoring with VictoriaMetrics”](https://youtu.be/eVDBqKcDXpU)
6. [Cloud Native Rejekts Atlanta 2025: Mathias Palmersheim - “How to Use an AI Assistant with Your Monitoring System”](https://youtu.be/9YJhBSCnyWI?si=q2sEOcrhXJQs6JYX)

---

## 总结

**关键结论**

- 2025 年对 VictoriaMetrics 而言是里程碑式的一年——不仅体现在产品改进、新能力与更广泛的采用上，也体现在我们在全球开源与云原生生态中强大而持续的存在感
- 2026 年有望成为技术不仅能力增长、思考也更成熟的一年
- 下图示意我们 2025 年在生态中的参与层次

**行文脉络**

- 2025 年关键亮点
- 遍布云原生版图的全球存在
- 特别认可：OpenTelemetry Contributor 2025 奖
- 赞助生态
- 幕后
- 展望 2026
- 感谢
- VictoriaMetrics 2025 年 12 月虚拟 Meetup

*（本段由正文结构与核心要点自动整理。）*

# 产品团队如何用 Grafana、Prometheus 和 Oracle 指标管理自身绩效

> 原文标题：How product teams can manage their performance using Grafana, Prometheus, and Oracle metrics
> 原文链接：https://grafana.com/blog/how-product-teams-can-manage-their-performance-using-grafana-prometheus-and-oracle-metrics/
> 发布日期：2021-12-24

---

## 核心要点

- Dell 产品设计师 Walter Ritzel Paixão Côrtes 在 ObservabilityCON 2021 上介绍了内部方案 Product Team Observability，用 Grafana + Prometheus + Oracle 把「团队绩效」变成可查询的指标。
- 背景是从项目制转向产品制：产品经理除了排期与 backlog，还要看指标 backlog、用户指标、应用指标、调研反馈、DevOps 指标，靠人脑已经处理不过来。
- 实现方式是一条 ETL：经 API 从各处抽取数据落库，时序数据经 API 写入 Grafana Enterprise Metrics，非时序数据直接进 Grafana，约 15 个指标汇入一块主看板。
- 主看板左侧是 backlog 指标（Stories Ratio、Cycle Time、velocity、volatility），右侧是合规与验证指标（产品成熟度评分、客户满意度）。
- 效果：五个被监控产品年初成熟度约 15%，到第三季度末有四个达到 70% 的目标；产品经理每周省下 6 小时，团队效率提升约 10%。
- 最大变化是文化层面——管理层不再用「好/坏」评判指标，而是把指标当作规划变更与改进的驱动。

## 导读

这篇文章回答一个不那么典型的问题：能不能像监控服务那样监控「一个产品团队干得好不好」。Dell 的答案是搭一套 Product Team Observability，把 backlog、用户、应用、DevOps、调研等异构数据用一条 ETL 收进数据库，再按时序/非时序分两路喂给 Grafana 系列组件，最后合成一块主看板。读完你可以拿到它选哪些指标、数据怎么流、以及量化收益（6 小时/周、效率 +10%、成熟度 15%→70%），也能看清这套做法的前提与陷阱。

---

你有没有遇到过这样的项目经理：认为某个任务只要几分钟，实际上要几小时？有一家公司开发了一个有用的监控工具，不仅帮助项目经理做出更现实的估算，还帮助产品团队节省时间、提升效率、改善整体绩效。

在 [ObservabilityCON 2021](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 上，Dell 的产品设计师 Walter Ritzel Paixão Côrtes 做了一场[演讲](https://grafana.com/go/observabilitycon/2021/product-team-performance-metrics/?pg=blog&plcmt=in-text)，介绍他团队开发的一套数据驱动方案，名为 Product Team Observability。它使用 [Grafana](https://grafana.com/grafana/?pg=blog&plcmt=in-text)、[Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=in-text) 和 Oracle，用指标来监控绩效并追踪目标。

随着 Dell 踏上数字化转型之旅，Ritzel 的团队最近开始从以*项目*为中心的方式转向以*产品*为中心的方式。「我们注意到最不同的一点是，我们对产品拥有极大的所有权，」他说。因此，团队正在学习使用一套新工具，做以前没做过的事情。

过去，产品经理依靠一份最新的排期和一份良好的 backlog 来监控团队绩效、判断交付是否能按期达成目标。在新的产品模型下，他们还要考虑指标 backlog、用户指标、应用指标、调研反馈、DevOps 指标等等。「除非你的产品经理能长出好几条胳膊来处理这一切，否则我们就得找到一种更聪明的方式来收集这些信息，」他说。

> 💡 **译注**：这里的转变不只是工具换代，而是「谁是绩效的责任主体」变了。项目制下，绩效由排期与交付对齐度衡量，责任在项目经理；产品制下，产品经理要对用户价值、应用健康、团队节奏同时负责，这些维度原本分散在不同系统里。所以这套方案真正要解决的不是「没有数据」，而是「数据分散且语义不统一」——ETL 把口径统一到一个数据库，比多做几块面板重要得多。

## 「对团队所做的事情有一个完整视图」

Product Team Observability 建立在可观测性三大支柱之上：指标（用户、业务、干系人 KPI 这类数据）、追踪（用于成熟度等级推进和合规报告）、以及日志（关注点包括流水线日志和漏洞日志）。Ritzel 解释说，他们构建了一条 ETL 流程，从不同的地方抽取信息，主要使用 API。

存放在数据库中那些关键信息，之后通过两种方式被查询。时序数据经 API 送入 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=blog&plcmt=in-text)，其他非时序数据则直接送入 Grafana。

下图示意这条数据流：

![一条 ETL 统一抽取并落库，再按数据形态分流：时序指标走 Prometheus 兼容的 Grafana Enterprise Metrics，非时序的成熟度评分与调研结果直接查库，最终在同一块主看板汇合。](/images/posts/grafana/822-how-product-teams-can-manage-their-performance-using-grafana-prometheus-and-oracle-metrics/01-data-flow.svg)

大约 15 个不同的指标在这块主看板上被监控：

左侧主要是 backlog 指标，包括 Stories Ratio（向团队展示有多少工作是直接为最终用户创造价值的）和 Cycle Time（完成一个 story 的整体投入）。它还展示 velocity 与 volatility 指标。Ritzel 称之为「史上最招人恨的 backlog 指标」，但他表示这些指标有助于团队设定节奏、保持可预测性。

右侧则是合规指标与验证，例如产品成熟度评分和客户满意度指标。

「我们对团队正在做什么、以及我们在每个方面的表现如何，有一个完整的视图，」Ritzel 说。

年初时，五个用 Product Team Observability 监控的产品，产品成熟度评分约为 15%。得益于强烈的数据驱动思维，到第三季度末，五个产品中有四个达到了 70% 的目标。

根据 Ritzel 的说法，这种数据驱动的产品可观测性方法在几个方面带来了回报：

- 为产品经理每周节省六个小时，他现在有更多时间与干系人和最终用户沟通，从而提升团队理解并解决问题的能力
- 团队效率提升约 10%
- 提供可直接使用的度量，提升团队在制定行动项时评估绩效的能力
- 在组织中带来文化变革。「高管和其他团队开始以不同的方式看待指标，」他说。他们不再把指标看作「好」或「坏」，而是可以让指标「成为规划变更与规划改进的驱动力」。

*想了解更多关于管理和改进产品团队绩效的内容，请查看完整的 [ObservabilityCON 场次](https://grafana.com/go/observabilitycon/2021/product-team-performance-metrics/?pg=blog&plcmt=in-text)。我们在 [ObservabilityCON 2021](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 上的所有场次现在都可以点播观看。*

*如果你想进一步了解或试用 Grafana Enterprise Metrics，[请联系我们](https://grafana.com/contact?about=grafana-enterprise-metrics&pg=blog&plcmt=in-text)！*

## 总结

- **可迁移的做法是「一条 ETL + 分形态查询」**：先用一条 ETL 把散落在各系统（主要靠 API）的团队数据统一落库，再按时序/非时序分流到 Grafana Enterprise Metrics 与 Grafana，口径统一是前提。
- **指标选择有明确分工**：左侧 backlog 指标管「节奏与可预测性」（Stories Ratio、Cycle Time、velocity、volatility），右侧合规与验证指标管「成熟度与满意度」，两类指标回答的问题不同，不能混在一个分数里。
- **量化结果值得作为基准参考**：成熟度 15% → 四分之三产品达到 70%，同时产品经理每周省 6 小时、效率 +10%。注意这是单一组织内部的自评数据。
- **最容易踩的坑是指标沦为考核工具**：作者强调文化变化的方向是把指标当作「规划改进的驱动」，一旦被读成个人绩效打分，数据就会被粉饰，方案随即失效。
- **适用边界**：这套方案依赖产品制转型与稳定的数据来源（Dell 用的是 Oracle 等既有系统），并需要自建 ETL 与数据库；纯项目制团队照搬会缺少可比口径。

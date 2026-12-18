# Grafana Alerting 如何支撑 Torqata 的数据健康记分卡系统

> 原文标题：How Grafana Alerting powers Torqata’s data health scorecard system
> 原文链接：https://grafana.com/blog/how-grafana-alerting-powers-torqatas-data-health-scorecard-system/
> 发布日期：2022-12-22

---

## 核心要点

- Torqata 用 Grafana Alerting 的**多维规则**搭出可自助扩展的客户接入记分卡：一条带通配符的查询自动覆盖平台内所有门店，新客户接入时无需再注册或绑定告警。
- 生产环境已运行一年以上，**每几分钟处理数十万条告警**（hundreds of thousands of alerts every few minutes）无异常。
- 客户接入流程耗时**降低一个数量级**（reduced by an order of magnitude），这是 Torqata 数据工程负责人给出的量化收益。
- 数据处理链路分四段：Google Cloud 上的入站摄取层 → ETL 微服务层 → 持久层（data lake 或 data warehouse）→ BigQuery 分析，结果统一在 Grafana 呈现。
- 告警判定结果以**单条记录**存储，通过自定义 webhook 经 notification channel 与 policy 提取后落库，团队再按需扩展检查项与条件。
- 记分卡由三部分构成：Rule type（规则类型与分组命名）、Query and conditions（多维查询加通配符）、Details（按渠道自动下发必要信息）。

## 导读

轮胎销售行业由数百套 POS 系统和数千家汽修店、零售商拼成，厂商和分销商几乎看不到产品最终怎么卖出去——Torqata 想用数据平台补上这段可见性。它的做法是：把客户门店的数据接进 Google Cloud 上的摄取与 ETL 链路，用 BigQuery 分析，再用 Grafana 既做快照也做深挖。真正关键的一步是把「客户接入是否合格」这件事做成可自动扩展的记分卡，而实现手段是 Grafana Alerting 的多维规则：写一次查询，随客户规模一起长。读完之后你能理解多维告警为什么适合「对象数量持续增长」的巡检场景，以及怎样用 webhook 把告警判定结果反写成业务记录。

---

轮胎销售行业是数百套销售点（point of sale）系统与数千家汽修店、零售商拼凑起来的碎片化集合。结果就是，制造商和分销商对这些产品到底怎么卖出去，缺乏关键的可见性。

SaaS 创业公司 [Torqata](https://torqata.com/) 想做的是把这件事修好。

「关于轮胎行业——可以说整个汽车行业——你需要知道的是，它在如何思考数据的用途、如何用数据洞察驱动更高效更好的决策上，还相当陈旧，」Torqata CTO AJ Pryor 说。他在 GrafanaCONline 2022 上做了一场题为「[How Grafana Unified Alerting powers Torqata's data health scorecard system](https://grafana.com/go/grafanaconline/2022/torqata-pos-unified-alerting-use-case/?pg=blog&plcmt=body-txt)」的演讲。

但要让它成真，Torqata 需要用自己的流式数据摄取平台把来自几十个来源的数据聚合起来。而要让这套系统可扩展，它还得能轻松接入新零售商，让对方快速开始共享数据、做出更好的决策。Grafana 正是在这里发挥作用。

> 说明：[Grafana Alerting](https://grafana.com/products/alerting/?pg=blog&plcmt=body-txt)（此前称为 Unified Alerting）已随 Grafana 9 的发布完成更新。想全面了解新的告警体验，请看 [Grafana Alerting 文档](https://grafana.com/docs/grafana/latest/alerting/?pg=how-grafana-alerting-powers-torqatas-data-health-scorecard-system&plcmt=in-text)以及这篇[介绍最新变化的 Grafana Alerting 博客](https://grafana.com/blog/2022/06/14/grafana-alerting-explore-our-latest-updates-in-grafana-9/?pg=how-grafana-alerting-powers-torqatas-data-health-scorecard-system&plcmt=in-text)。

## 用 Grafana 告警加速客户接入

Torqata 建了一套告警系统，为自己和客户的顺利运行提供保障。它的数据处理系统托管在 Google Cloud 上，分为入站数据摄取层、负责 ETL 的微服务层，以及存储全部数据的持久层（按需求不同，可能是 data lake，也可能是 data warehouse）。数据每天至少到达一次，公司用 BigQuery 做数据分析。所有这些数据最终都在 Grafana 里呈现，既用于快速快照，也用于深入分析。

下图是这条链路的数据流向：门店数据每天至少上报一次，经摄取层与 ETL 微服务落到持久层，再由 BigQuery 分析，最终在 Grafana 里既做快照也做深挖。

![Torqata 数据链路：POS 与门店数据进入 Google Cloud 上的摄取层，经 ETL 写入 data lake / warehouse，BigQuery 完成分析后统一在 Grafana 呈现。](/images/posts/grafana/1082-how-grafana-alerting-powers-torqatas-data-health-scorecard-system/01-data-pipeline.svg)

最终目标是把数据暴露给终端客户：这些数据通过一个 Angular Web 应用交付，零售商可以用它获取定价洞察和备货建议。新加入的门店需要让自身的数据采集满足若干标准，才能享受这套分析，因此公司建了一个可扩展、可延展的记分卡系统——它既能读懂已有的数据源，也能在接入过程中发现新的数据源。

他们用 Grafana Alerting 和多维规则做到这一点：一个通过/不通过（pass-fail）开关，用单条查询把 Grafana 里的一组属性聚合起来，判定整个系统的健康度。

「如果有新的数据源进来，它会自然而然地被这套多维告警创建出来，」Pryor 说。「我不想干的事是：每接一个新客户，还得专门进去注册，然后再把告警挂上去。我希望写一次，然后它永远有效，并且随着客户规模一起扩展。」

> 💡 **译注**：这里的关键在于多维告警的求值模型——规则本身只写一次，由标签（label）决定求值实例数，每个标签组合产出独立的告警实例。所以「新客户」不是一条新规则，而是多出来的一组时间序列；只要查询里用通配符匹配标签，新门店上线后就会自动被纳入巡检，这正是 Torqata 能免掉逐客户注册的原因。

下图是这套机制的求值结构：规则只有一条，实例按标签组合展开，新门店上线不需要新规则。

![多维告警的求值扇出：一条带通配符的规则为每个门店标签组合生成独立告警实例，实例数随客户规模增长而规则数量不变。](/images/posts/grafana/1082-how-grafana-alerting-powers-torqatas-data-health-scorecard-system/02-multidim-fanout.svg)

这些属性被存为一条单独记录，他们用一个自定义 webhook，通过 notification channel 和 policy 串起来，把这些记录提取出来并存进数据库。之后团队可以把它扩展到多个检查项，并按需添加条件。举例来说，如果他们想知道某个数据源是不是已经断供，可以写一条查询打到多个数据源——通过 [Grafana 插件](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)接入的 Graphite、PostgreSQL 或 Prometheus——算出距最后一次收到文件已经过了多少天。

Torqata 自托管 Grafana OSS，这套系统在生产环境已经用了一年多。他们现在每几分钟就要管理数十万条告警，没有出现任何问题。

## 记分卡的解剖

Customer Integrations and Engagement 团队负责维护并扩展 Torqata 客户接入记分卡的初始架构。记分卡在 Grafana 里由两个面板查看：一个提供由告警条件推导出的高层聚合性能仪表（gauge），另一个用于下钻到具体门店的性能指标。

「Grafana Alerting 让我们团队建起了这套自动化的接入参照系统，可以随业务增长而扩展，并把客户接入流程缩短了一个数量级，」Lead Data Engineer Marie-Claire Kore 说。「我们连接并查询多个数据源的能力，带来了对应用数据层的整体视角，也提供了关键的可观测性——不只是数据是否可用，还包括它在我们应用里会有怎样的表现。」

这套系统的设计目标是：同时发出数据质量问题的信号，并把管理员引向最高效的补救动作。这有助于消除停机，在问题到达终端用户之前就修掉。它由三部分组成：

- **Rule type（规则类型）。** 分组和命名让人一眼看出告警与自己的相关性，并帮助划定优先级。
- **Query and conditions（查询与条件）。** 多维查询加上通配符写法，让团队能把一条查询参数化，并把告警条件应用到 Torqata 平台内的所有门店位置。
- **Details（详情）。** 告警可以定制，把必要信息自动发送到指定渠道。

最终，这帮助 Kore 和她的团队自动化了客户接入、排定了该优先干预的位置，并衡量过往动作的成效。这样看来，Grafana 帮的不只是调试；它成了 Torqata 服务能力的延伸，帮助公司主动沟通，并为终端用户量身定制体验。

「我们更懂客户、也更懂数据，这让我们更有创造力，并把这种优势交给内部相关方，再延伸到客户身上，」Kore 说。

*[观看完整演讲](https://grafana.com/go/grafanaconline/2022/torqata-pos-unified-alerting-use-case/?pg=blog&plcmt=body-txt)，了解更多用 Grafana 搭建的 Torqata 告警系统，包括实施过程中的经验教训。也欢迎查看 [GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt) 的全部场次，现已可点播。*

---

## 总结

- **多维规则替代逐客户配置。** 一条带通配符的查询覆盖所有门店，新客户上线即被纳入巡检；这是 Torqata 能把接入流程缩短一个数量级的结构性原因，而不是靠流程优化。
- **规模证据在数字里。** 自托管 Grafana OSS、生产运行一年多、每几分钟数十万条告警——说明多维求值在 Grafana 9 这一代已经能扛住「对象数持续增长」的巡检负载。
- **告警要能回写业务系统。** 判定结果被压成单条记录，经自定义 webhook 与 notification policy 落库，记分卡和后续报表都读这份记录；只把告警发到聊天工具，价值会小得多。
- **评估标准要落在三件事上。** Rule type 决定可读性与优先级，Query and conditions 决定覆盖面，Details 决定告警送到人手上时是否可执行。缺任何一块，接入记分卡都会退化成噪音。
- **适用边界。** 这套模式假设同类对象共享同一套指标语义（每个门店都上报同一组数据）；如果每个客户的数据模型差异极大，仍需人工定义检查项。

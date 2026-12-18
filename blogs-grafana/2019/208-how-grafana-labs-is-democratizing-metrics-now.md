# Grafana Labs 正在如何把 metrics 民主化

> 原文标题：How Grafana Labs is Democratizing Metrics Now
> 原文链接：https://grafana.com/blog/how-grafana-labs-is-democratizing-metrics-now/
> 发布日期：2019-06-18

---

## 核心要点

- 「metrics 民主化」的核心是三个问题的答案换人：**谁能存数据、为什么存、存了能做什么**，从「求一个人帮忙」变成自助。
- Grafana 当时有接近 **25 万**活跃安装，用户从财富 500 强企业到小微企业，甚至家用自动化爱好者都在用 dashboard 记录用电和温控。
- 第一条路径是**降低访问门槛**：query editor 是「点选式」的，不懂查询语言的人也能看懂一个面板在查什么，从而不必再去问当初做这个 dashboard 的人。
- 第二条路径是**补上下文**：企业里常见「Yet Another Portal」综合征，多个团队各看各的门户；Grafana 通过变量（variables）、下钻、缩放把上下文收敛到一处，并且能同时接 Prometheus 这类 metrics 后端、Elasticsearch、Splunk 这类日志系统和 Web API。
- 第三条路径是**让人能改进产品**：社区有 **600+** 开发者，问题提到 GitHub 的 grafana 仓库、参与开源社区是推动产品最快的途径。

## 导读

这篇是 Grafana 时任 VP of Experience 的一次分享整理，回答的是「民主化 metrics 到底指什么」这个听起来很虚的问题。作者给了三条可以具体检验的路径：访问门槛、上下文、参与改进，每条都落到一个可操作的产品能力上，而不是停在口号层面。读完你能拿到的是一个判断标准——当你评估一个可观测性平台「是否民主化」时，该看它能不能让非专家自己取数、自己追问、自己改。文章不涉及具体版本或配置，属于观点与方法论。

---

Metrics for all——以及 all for metrics。

在 Grafana，我们不仅努力为人们提供一个统一可观测性 metrics 的「single pane of glass」（单一视图）。从一开始，我们的使命就是倡导 metrics 的民主化——这个理念是说，范式需要在「谁能存数据」、「为什么需要存」以及最终「能用它做什么」之间发生转移。

Grafana 用户是数据访问需求既庞杂又多样化的一个绝佳例子。Grafana 有接近 25 万个活跃安装，实施方从[财富 500 强企业](https://grafana.com/blog/2019/05/20/how-verizon-achieved-automation-and-self-service-with-grafana/)到[小微企业](https://grafana.com/blog/2019/05/13/using-grafana-to-monitor-ems-ambulance-service-operations/)。就连对家用自动化感兴趣的个人，也会搭 dashboard 来跟踪用电量或温控之类的指标。

看到「人们觉得自己有能力可视化数据」和「人们对使用时间序列与测量数据感到兴奋」这两件事汇合在一起，真的很令人激动。但在过去，信息并没有这么容易获取。

如果你需要任何 metrics，通常得去麻烦某个人，说：「嘿，我真的很想存这类数据。」然后你还得说服他这件事值得花时间，也许几天（或几周）之后，你可能会拿到一张看起来还不错的图。但如果你之后想改数据或者改可视化，又得去敲同一扇门，重复同一个流程。

随着 Prometheus、InfluxDB、Graphite 这类开源时间序列项目的兴起，再加上 Grafana，一种**自助式 metrics 模型**出现了：存储和使用 metrics 的能力落到了跑这些项目的团队自己手里。

于是，分享信息的标准演变得更统一、更集中，也因此更民主。在最近 Time Series Data Virtual Summit 的一次演讲中，我概括了 Grafana Labs 通过自己的工作倡导数据民主化的三种方式。

（完整演讲请注册 [Time Series Data Virtual Summit](https://timeseriessummit.com/?utm_campaign=timeseriesdata&utm_source=influxdata) 观看。）

## 1. 让 metrics 易于访问

Grafana 一直允许任何人开箱即用地、高效地在已存储的 metrics 中动态筛选——但同时保留了「护栏」，以防重复建设和无序扩张。

所以现在，当一个可视化并没有真正回答问题，或者你不太确定发生了什么、甚至不确定它是怎么构造出来的，用户不需要拿起电话、也不需要给「你以为是做这个 dashboard 的人」发邮件，而是可以在 Grafana 里轻松地继续往下走，看看这个查询到底在做什么。

即使你不懂查询语言本身，Grafana 的 query editor 也是按「点选式」设计的，很直观。这一切让工程师能够把数据部署出来、分享给整个组织里那些可能并不熟悉具体做法的人。

举个例子：如果你的团队在存 CPU 和服务器 metrics，而你想把这些分享给外面的人，你可以做出可交互的 dashboard，别人不需要自己翻找或挖掘数据。dashboard 能提供一个「三万英尺高空」的概览，跨团队、沿着汇报链条向上，说明什么做得好、什么没做好。

## 2. 为决策提供更好的上下文

作为 Grafana 的 VP of Experience，我进到企业里经常看到的场景，是我们称之为「Yet Another Portal」（又一个门户）综合征的东西。

有一堆共享团队，他们各自在看不同的门户、登录不同的地方。存在大量彼此割裂的上下文：某个团队可能清楚自己在做什么，但共享信息并不存在于一个集中的地方。于是当问题发生、需要排查时，场面很快就变得像那些侦探剧——红色线索绳被拉向四面八方。

有了 Grafana，易用性从核心可观测性组织向外扩散，更多人对自己操作 dashboard 有了信心。你可以下钻、放大、缩小，并且随时以动态方式与数据交互。用户可以直接操作变量（variables），把上下文收窄到对自己重要的信息上，尽可能快地拿到结果。

目标始终是帮人高效地做出最好的决策，让消费者不需要做很多工作就能拿到价值——工程师也一样。

虽然 Grafana 最初通常和 metrics 后端搭配，它也能连接 Elasticsearch、Splunk 这类日志系统，以及 Web API。作为一个开源项目，当你不想重写数据、或者不想为长期保留而单独存一份 metrics 时，是否接入其他可以在 Grafana 中利用的服务，决定权在你手里。你甚至可以连到 Stackdriver 或 Azure，把它们的指标叠在其他 metrics 之上，对你的组织做出更细致、更有依据的分析。

## 3. 让人有能力改进产品

Grafana 的另一个核心理念是「built better together」（一起才能做得更好）。这个理念是说，我们把这个东西放到世界上，而它继续往前推进的唯一方式，是每天解决问题的人与推动项目的核心团队之间的协作。

[Grafana 社区](https://community.grafana.com/)包含全球 600 多名开发者。这种协作正是「橡胶落地」的地方，也是为什么产品会变成企业可观测性的核心部分，而不只是角落里的小项目。

我们有一些资源，可以展示人们如何使用 Grafana，以及他们自己做出的一些有意思的可视化。在 [Grafana.com](https://grafana.com) 上，你可以在 [Dashboards 板块](https://grafana.com/dashboards)里找到社区驱动的 dashboard 和 plugin。你可以按数据源筛选，看看别人发布出来、并且乐于分享的 dashboard 合集。你会看到配置 template variables 的技巧，比如重复面板（repeating panels）之类你可能根本没想到要试的招数。你可以把这些 dashboard 重新混搭（remix），用到自己的场景里。

当然，我们的核心之一就是我们是开源项目，所以你有能力塑造 Grafana 的未来。遇到问题时，[GitHub 上的 Grafana 仓库](https://github.com/grafana/grafana)是你提 issue 的主要入口。核心开发团队在那里非常活跃。推动 Grafana 前进、让它变成你想要的样子，最快的方式就是参与开源社区。

最终，Grafana 真正擅长的地方，是缩短「解决问题」与「在组织范围内轻松分享结果」之间的时间。我们鼓励你继续帮助自己的团队和其他团队可视化 metrics、创建告警、记录可立即行动的数据，并把信息广泛分享出去。而我们认为 Grafana 加 Influx 是一个很好的起点。

> 💡 **译注**：「民主化 metrics」在这里不是修辞。在旧模式里，「能不能存这份数据」是一道审批：你要说服某个拥有 metrics 基础设施的人，而那个人往往是瓶颈。开源时间序列数据库（Prometheus、InfluxDB、Graphite）加上 Grafana，把这道审批换成了自助操作，代价是治理责任转移给了使用方——所以第一条路径里特意强调「仍然有护栏，以防重复建设和无序扩张」。换句话说，民主化省掉的是排队，不是纪律；如果没有命名规范、保留策略和 dashboard 评审，同一批数据很快会以十种互相矛盾的查询方式散落在组织里，这恰好是「Yet Another Portal」综合征的另一面。

## 总结

- 民主化可以拆成三条可检验的路径：降低取数门槛、补齐决策上下文、让人能参与改进产品。
- 判断一个平台是否真的「自助」，关键看非专家能否自己看懂并修改一个查询，而不是只看数据源接得多不多。
- 「Yet Another Portal」综合征的根因是上下文分散，不是工具缺失；变量、下钻、统一数据源接入解决的是同一个问题。
- 开源是这套模型的前提：能提 issue、能提 PR，产品演进方向才不完全由厂商决定。
- 容易被忽略的边界：自助不等于无治理。护栏（命名、保留、去重）必须随自助一起交付，否则可观测性成本会以重复采集的形式膨胀。

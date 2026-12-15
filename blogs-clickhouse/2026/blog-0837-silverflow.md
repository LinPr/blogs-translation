# Silverflow 如何用 ClickHouse Cloud 简化数据平台，把端到端延迟降低 95%

> 原文标题：How Silverflow simplified its data platform and cut end-to-end latency by 95% with ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/silverflow
> 发布日期：2026-02-04
> 原文作者：ClickHouse

---

## 核心要点

- 全球支付平台 Silverflow 把事件从 Kinesis 直接流进 ClickHouse Cloud，原本要 **20 分钟**才出现在 Grafana 里的指标，现在端到端约 **65 秒**到达，数据新鲜度延迟下降 **95%**。
- 原先每条事件类型、每个版本都要单独维护一条 ETL 链路，六条产品线快节奏迭代把数据工程团队压到了极限；换成 ClickHouse 的**动态 JSON 摄取**后，几十条 pipeline 收敛成一张表。
- 查询同样受益于列式存储：Silverflow 的事件「很宽」，只读查询涉及的列能把 I/O 大幅压下来；旧架构上要 **10–20 秒**才跑完的交互式查询，现在几乎即时。
- Grafana 与 SQL 工具链全部保留：ClickHouse 在 Roberta 口中是查询层的「drop-in replacement」，分析师不必学新栈。
- 数据仍然经 Kinesis 落地，只是改由 **ClickPipes** 直连 ClickHouse，中间的多级缓冲与转换层被整段删掉。
- 下一步是迁更多负载、让非技术用户也能看历史事件、最终下线遗留 ETL，并为美国的数据驻留要求准备区域部署与跨集群查询。

## 导读

这是一篇客户案例，主角是荷兰支付公司 Silverflow：它的旧数据平台由「中央事件总线 + 定时 ETL + S3 数据湖 + Athena + Grafana」拼成，能跑，但数据要 20 分钟才可查、交互式查询动辄十几秒、而且每加一种事件类型就要多养一条 pipeline。文章讲清了他们为什么在 2025 年初的数据创新峰会上被「ClickHouse 对 JSON 的新做法」吸引，以及落地后延迟和工程成本分别降到了什么水平。读完你会看到一条很具体的判据：当「事件种类多、结构多变、又要求近实时」时，把 schema 的维护责任从 ETL 代码挪到数据库的动态 JSON 类型上，能同时省掉延迟和人力。

---

[Silverflow](https://www.silverflow.com/) 创立时的目标很明确：用一套云原生平台取代遗留的卡处理基础设施，让客户通过单一、统一的 API 直连卡组织。自 2019 年上线以来，这个承诺把公司带到了阿姆斯特丹之外很远的地方。今天，Silverflow 的业务覆盖欧洲、美国和亚太，在伦敦和纽约设有办公室，全球客户名单还在增长。

但这种增长也带来挑战：每新增一个区域、一个功能、一个客户，都会给流经平台的事件增加体量、种类和紧迫性。「快速增长意味着数据量和复杂度都涨得相当多，」Silverflow 的软件工程师 Roberta Gismondi 说。「而在我们现在这个阶段，能从这些数据里拿到优化和扩张所需的洞察，是至关重要的。」

Roberta 在我们[阿姆斯特丹的 Open House 2025 路演](https://clickhouse.com/openhouse/amsterdam)上分享了 Silverflow 如何在 [ClickHouse Cloud](https://clickhouse.com/cloud) 上重建数据平台——换来更快的分析、更低的工程开销，并把支付数据变成团队可以依赖的东西：实时 dashboard、告警和日常决策。

## 旧系统的瓶颈

随着 Silverflow 成长并进入新区域，它也在拓宽产品线、快速发布新功能。「这意味着我们有很多系统、很多组件、很多由功能团队发出的事件类型，」Roberta 说。「这还没算上系统事件。」

有一段时间，Silverflow 最初的数据架构完成了它该完成的事。事件被发布到中央总线、归档，然后通过定时 ETL 任务处理。数据随后落到由 S3 支撑的数据湖里，可以用 Athena 查询，dashboard 建在 Grafana 和其他 BI 工具上。

「这套东西对我们挺管用，」Roberta 说。「但随着规模上去，我们碰到了几个瓶颈，主要集中在延迟，以及维护这一切的工程成本上。」

数据新鲜度是个大问题——更准确地说，是新鲜度的缺失。Silverflow 一些最重要的运营数据，要最多 20 分钟才变得可查询。等它可查了，交互式查询光启动就要好几秒，跑完要 10 到 20 秒。「当数据本该用来支撑对时间敏感的决定——比如异常检测、监控、告警——这显然远不理想，」Roberta 说。

与此同时，维护系统的成本持续上升。「我们的 ETL pipeline 很笨重，需要大量维护，反过来对工程师来说就变得相当昂贵，」Roberta 解释道。每种事件类型和版本都需要自己的摄取逻辑，而这些 pipeline 随着平台演进而被不断改写。Silverflow 的六个功能团队跑得很快，事件变化得一样快，数据工程团队承受的压力也随之增长。「我们真的很难跟上所有这些变化，」她说。

## 对待事件的新思路

2025 年初，Silverflow 的几位成员——包括数据工程师 David Forbes（Roberta 称他是「我们数据平台背后的主要大脑」）——去了斯德哥尔摩的 Data Innovation Summit。他们带着几页笔记回到阿姆斯特丹，其中有一个想法被圈在了最上面：*ClickHouse 对 JSON 的新做法*。

「在 Silverflow，我们对标题是很保守的，」Roberta 开玩笑说。「所以我确实被勾起了兴趣。」

几个月内，团队就搭起了第一个 ClickHouse 集群。他们没有一次性重构所有东西，而是先把 [ClickHouse Cloud](https://clickhouse.com/cloud) 直接接进现有的事件架构。功能团队发布的事件仍然经过 Kinesis，但不再被扇出到几十条 pipeline，而是用 [ClickPipes](https://clickhouse.com/cloud/clickpipes)——这个数据库原生的摄取服务——直接流进 ClickHouse。

所有事件现在都落到一张动态类型的表里。团队在这张表之上维护少量 [materialized view](https://clickhouse.com/docs/materialized-views)，用来加速最重要的查询和聚合。Dashboard 仍然在 Grafana 里，但支撑它的数据、以及数据到达的速度，已经彻底变了。

> 💡 **译注**：这里的关键不是「用了一个新数据库」，而是把「结构演进」的成本从 ETL 代码搬到了存储层。旧模型下，每个事件版本都要有人改摄取逻辑、发版、回填；换成动态 JSON 类型后，新增字段不需要改 pipeline，等查询侧真的要用某个字段时再把它声明成具体类型即可——延迟与工程成本其实是被同一个决定一起降下来的。

## 打破延迟墙

ClickHouse 立刻解决了 Silverflow 的延迟瓶颈。作为为分析负载设计的[列式数据库](https://clickhouse.com/resources/engineering/what-is-columnar-database)，它只读取每条查询真正需要的数据。「事实证明，列式存储在查东西的时候确实很方便，」Roberta 说。「我们的事件很宽，所以能把它裁下来、把 I/O 降下去，对性能提升很大。这对分析负载至关重要。」

摄取路径的收益同样巨大。把事件从 Kinesis 直接流进 ClickHouse，删掉了多级缓冲与转换步骤。「这意味着事件查询起来更快，但它们能更早地被查到这件事同样重要，」Roberta 说。曾经要 20 分钟才出现在 Grafana 里的洞察，现在端到端一分钟多一点就能到达——数据新鲜度延迟下降约 95%。

这个变化几乎一夜之间打开了新用例。实时 dashboard 成为现实，告警变得及时而不是事后复盘，产品和客户团队可以依赖反映*当下*的数据，而不是半小时前的数据。「这让很多非工程岗的同事非常开心，」Roberta 说，「他们能这么轻松地拿到这些洞察。」

## 更少的 pipeline，更少的摩擦

第二个收益同样重要，尽管它在 dashboard 上没那么显眼。

得益于 [ClickHouse 能直接处理半结构化 JSON](https://clickhouse.com/docs/integrations/data-formats/json/overview)，Silverflow 把整个摄取层折叠成了一个简单得多的模型。现在不需要为每种事件类型和版本维护一条 pipeline，一切都流进同一张表。优化交给 materialized view 去做，而不是靠定制的 ETL 代码。

「这基本上替掉了我们整个摄取 pipeline，」Roberta 说。对数据团队来说，这意味着要维护的部件更少，与功能团队的协调开销也低得多。对公司里的分析师和工程师来说，意味着他们可以继续用熟悉的 SQL 工具，不必再学一套新栈。

用 Roberta 的话说，ClickHouse 成了现有查询层很大一部分的「drop-in replacement」，只是更快、更简单、更好运维。结果是基础设施复杂度大幅下降，团队与数据打交道的方式也发生了根本变化。

## 与 ClickHouse 一起向前看

Silverflow 迁到 ClickHouse 的过程仍在进行。短期内，团队计划把更多负载搬到新平台，并让非技术用户也能更容易地探索历史事件。随着时间推移，他们期望完全下线遗留的 ETL pipeline，把 ClickHouse 标准化为分析栈的基础。

战略层面的考量也在地平线上。美国的数据驻留要求让团队开始考虑[区域部署](https://clickhouse.com/docs/cloud/reference/supported-regions)和[跨集群查询](https://clickhouse.com/docs/engines/table-engines/special/distributed)，这些能力天然贴合 ClickHouse 的架构。

对 Roberta 来说，走到现在这一段，与其说是某一次技术选型，不如说是消除摩擦、重新找回节奏。「对这次实验来说，结果很不错，」她说。「而且我们还想做更多实验。」

在一家为快速行动而生的公司里，「看得清、看得快」本身已经成为竞争优势。借助 ClickHouse Cloud，Silverflow 把不断增长的支付事件流变成了某种接近实时理解的东西，并为接下来要发生的一切打下了扎实的地基。

---

## Looking to scale your team's data operations?

想看看 ClickHouse 在你自己的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[Sign up](https://console.clickhouse.cloud/signUp?loc=blog-cta-52-looking-to-scale-your-team-s-data-operations-sign-up&utm_blogctaid=52)

---

## 总结

- **先量出瓶颈，再选技术。** Silverflow 的两个痛点是可度量的：数据可查延迟 20 分钟、交互式查询 10–20 秒、以及每类事件一条 pipeline 的维护成本。换栈之后对应的是 65 秒、几乎即时、以及一张表，收益可以直接对着旧指标核账。
- **动态 JSON 的真正价值是「把结构变化变成非事件」。** 六个功能团队持续发新事件版本，旧模型下每次都要改 ETL；新模型下新增字段不触发任何 pipeline 变更，只有查询侧需要某个字段时才声明类型。这是延迟和工程成本同时下降的共同原因。
- **列式存储的收益与事件宽度成正比。** Silverflow 的事件很宽、查询只碰其中少数列，所以裁剪带来的 I/O 下降特别明显；如果负载是全列扫描或点查为主，同样的迁移未必有这个幅度。
- **别把「保留 Grafana 和 SQL」当成小事。** 分析师不用学新栈、dashboard 不用重写，是把迁移阻力压下去的关键；ClickHouse 在这里扮演的是查询层替换，而不是一次 BI 重构。
- **容易踩的坑：** Kinesis 仍在链路上，删掉的是中间的缓冲与转换层而不是消息队列；另外区域合规（美国数据驻留）要提前规划，regional deployment 与 cross-cluster query 都属于部署形态决定的事，不是事后补丁。
- 一句话概括：当事件种类比事件量增长得更快时，应该先修 schema 的维护方式，再谈换引擎——Silverflow 恰好用一次换引擎同时做到了这两件事。

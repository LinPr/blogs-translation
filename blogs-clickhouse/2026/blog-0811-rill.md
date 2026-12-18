# Rill 与 ClickHouse：为「万物皆计量」的世界做实时运营 BI

> 原文标题：Rill and ClickHouse: real-time operational BI for a metered world
> 原文链接：https://clickhouse.com/blog/rill
> 发布日期：2026-04-01

---

## 核心要点

- Rill 每天处理**超过 1000 亿个事件**、服务数千名用户，客户包括 Bloomberg、Comcast、AT&T 以及一批金融科技与电商公司。
- 它的架构分四层且全部以代码定义：用 **dlt** 做声明式摄取、ClickHouse 做大规模聚合、SQL 表达式的 **metrics 层**、以及在其上生成的运营 BI 层。
- 核心立场是 **BI-as-code 而非 BI-as-clicks**：数据源、转换、业务逻辑都写进 SQL 与 YAML，用 Git 管版本、用 Cursor 这类工具开发。
- 因为底层是 ClickHouse，Rill 敢让仪表盘被「点上千次」——不需要靠缓存规避重查询，下钻、切片、对话式分析都直接跑在实时数据上。
- 对话式 BI 真正落地的两个前提：**text-to-SQL 在表多的时候会迷路**（所以要先有语义层），以及**后端必须够快**（作者称换到 Snowflake、Redshift 或 BigQuery 上答案会等到天荒地老）。
- 可信度来自可追溯性：Rill 里每条生成的洞察都能链回底层仪表盘与查询结果，用户能自己核对，而不是把 AI 输出当黑盒。

## 导读

这篇是 Rill 联合创始人兼 CEO Mike Driscoll 在 2025 年 12 月旧金山 ClickHouse meetup 上的分享整理。它回答的问题是：当云账单按操作计费、支付按交易计费、AI 按 token 计费，整个业务都变成一条事件流之后，BI 该长什么样？Mike 的答案是把它做成代码——声明式摄取、指标先行的语义层、以及由指标自动生成的仪表盘。文章里最值得读的两处，一是他对「为什么对话式 BI 大多不能真用」的两条限制（表一多 agent 就迷路、后端一慢体验就崩），二是他把每个 AI 结论都链回可核对的查询结果这一设计选择。读完你能判断自己该不该把 BI 从「点出来的」改成「写出来的」。

---

现代商业正变得越来越细粒度。云厂商把用量记到单次操作，支付平台实时追踪交易，AI 系统计量 token、请求与算力消耗。最初只存在于 IT 系统内部的可观测性已经外溢，把商业的其他部分也变成了一条活的事件流。

「我们有一个镜像的数字宇宙，我们做的每件事都是一个事件，」[Rill](https://www.rilldata.com/) 联合创始人兼 CEO Mike Driscoll 说。Rill 是一款「运营 BI 即代码」（operational BI-as-code）工具，专注于[实时分析](https://clickhouse.com/resources/engineering/what-is-real-time-analytics)。「而当我们有了这些数据，我们就想搞明白它的含义。」

用 Mike 的话说，挑战与其说是收集数据，不如说是理解这些数据如何拼在一起。一家公司可能在 AWS 或 Google Cloud 上看到云成本、在 Stripe 上看到收入、在产品使用情况上又是完全另一个系统在记录，但这些系统没有一个能解释整体业务到底怎么样。「你不能靠别家公司的仪表盘来理解自己的生意，」他说。「归根结底，这些数据你得自己整合。」

Rill 这样的 BI 工具正是为弥合这道缝隙而出现的：把运营数据与财务数据放在一起，让团队明白自己在花什么钱、为什么花。但这种做法要求分析系统能又快又省地聚合海量数据。「ClickHouse 在大规模聚合上非常出色，」Mike 说。

在[2025 年 12 月旧金山的一场 ClickHouse meetup](https://clickhouse.com/videos/meetupsf_dec_20253) 上，Mike 分享了 Rill 如何把 dlt 的声明式摄取、ClickHouse 的高性能聚合、以及指标先行的运营 BI 层组合成一个系统，用来理解这个万物皆计量的世界。

<iframe width="768" height="432" src="https://www.youtube.com/embed/ejOKXO2159M" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe>

## 为实时数据库打造的快速 BI 工具

Rill 的分析路线，源自十多年在规模化实时事件数据上的积累。2010 年，Mike 联合创立了 Metamarkets——Apache Druid 背后的公司，也是最早为流式数据上的交互式分析而构建的数据库之一。2017 年 Metamarkets 被 Snap 收购后，Mike 与 Nishant Bangarwa 于 2020 年创立了 Rill，把构建分析基础设施时学到的东西用来重新思考实时世界里的 BI。

今天，Rill 每天处理超过 1000 亿个事件、服务数千名用户，客户涵盖 Bloomberg、Comcast 这样的数字媒体巨头，AT&T 这样的大型企业，以及越来越多的金融科技与电商公司。「我们的很多客户，看起来就是那种热爱并使用 ClickHouse 的客户，」Mike 说。「所以我们把 ClickHouse 用作数据库并找到极佳的契合点，绝非偶然。」

Rill 采取的是 BI 即代码、对开发者友好、agent 优先的路线。数据源、转换与业务逻辑都以代码定义，让团队能用 Cursor 这类现代工具开发、用 Git 管理变更、并以交付软件的方式部署分析。「我们确实是这套声明式数据栈的拥护者，」Mike 说。「在 SQL 与 YAML 之间，你 build 出来的是[数据应用](https://clickhouse.com/resources/engineering/data-application)，而不只是仪表盘。」

这种理念延伸到 Rill 指标先行的设计。团队用 SQL 表达式声明指标，创建出一层共享的语义层，仪表盘由它**生成**，而不是手工搭建。Mike 说，随着 AI 与对话式分析进入工作流，这一点变得越来越重要。「SQL 很有价值，」他解释说，「但事实证明，agent 在拿到类似语义层这样的东西可以交互时，表现要好得多。」

支撑这一切的是实时性能。传统 BI 工具常把重查询当成要躲避的东西，靠缓存来维持仪表盘响应。「但当你用 ClickHouse 这样的东西时，」Mike 说，「就完全没必要避免把仪表盘点上成百上千次。」对 Rill 的客户来说，这意味着即时的下钻与切片，以及直接跑在实时数据上的、响应快速的对话式 agent。

用 Mike 的话说：「因为我们构建在 ClickHouse 这样的实时数据库之上，我们能做别的仪表盘连尝试都不会尝试的事情。」

> 💡 **译注**：传统 BI 的缓存策略本质上是在「迁就后端慢」。一旦缓存成为正确性的一部分，就会出现两类麻烦：数据新鲜度受刷新周期限制，以及下钻到缓存未覆盖的维度时突然变慢——用户感知到的是「点一下有时候快有时候卡」。当聚合能在几百毫秒内直接跑在原始事件上，缓存就从必需品降级为纯优化项，交互模型也随之改变：可以允许用户任意切片、让 agent 现场试错。

## Rill 基于 ClickHouse 的架构内部

![Rill 的分析链路：声明式摄入 → 高性能聚合 → 指标优先的运维 BI](/images/posts/clickhouse/blog-0811-rill/01-flow.svg)


Rill 的架构让分析靠近数据库，同时把其他一切定义成代码。它不在摄取、建模与分析之间引入新层次，而是把它们连成一条围绕声明式配置构建的单一工作流。

![](https://clickhouse.com/uploads/Rill_User_Story_Issue_1250_0_7064f28ae6.png)

*Rill 的架构：声明式数据摄取、由 ClickHouse 驱动的聚合、以及运营 BI。*

数据摄取由 dlt（data load tool）这类软件编排——一个用于声明式数据加载的开源 Python 框架。运营数据库、对象存储、数据湖与数据仓库通过可复用的连接器抽取，转换逻辑与源凭证用 SQL 和 YAML 定义。团队不必维护自定义管道，只需描述数据应该如何流动，dlt 就会自动完成抽取并加载进 ClickHouse。

数据加载完成后，ClickHouse 作为[分析引擎](https://clickhouse.com/resources/engineering/what-is-columnar-database)，查询直接对大规模事件数据执行。业务逻辑通过 measure 表达式与维度元数据表达，被编译成在查询时驱动聚合的 SQL 模型。这些定义构成共享的指标层，确保仪表盘、API 与程序化访问都依赖同一套逻辑。

在这层基础之上是 Rill 的运营 BI 层，其中基于角色的安全策略与仪表盘配置同样以代码定义。因为仪表盘是由指标定义生成的，而不是手工搭建的，分析应用因此保持为轻量的界面，实时查询 ClickHouse。

最终得到的是一个可组合的系统：数据从源系统流入 ClickHouse，为产品、运营与财务团队，以及外部合作伙伴提供交互式分析，而不必在各工具之间复制业务逻辑。

## BI 即代码在实践中如何运作

在旧金山的 meetup 上，Mike 打开笔记本走了一遍现场 demo。「我们受到在本地机器上启动 ClickHouse 有多容易的启发，」他说，并指出与 ClickHouse 类似，Rill 允许开发者启动一个跑在浏览器里的本地实例，连接到本地 ClickHouse 数据库或 [ClickHouse Cloud](https://clickhouse.com/cloud)。

demo 围绕 Rill 内部的三个核心构件展开：sources、metrics 与 dashboards。Mike 先从一份 Parquet 文件加载了约一百万行 Google Cloud 用量数据，然后用一个 agent 辅助的工作流生成了把这份数据集摄取进 ClickHouse 所需的 YAML 配置。

连上之后，Rill 分析了表结构，并自动生成指标定义与仪表盘。几秒钟内，他就能探索云支出趋势——下钻到具体服务、在时间范围上缩放、按维度切分成本——背后全是 ClickHouse 查询。「最棒的是它有多容易、多快，」Mike 说。

有了 Rill，开发者可以用 AI 辅助的编码工具把配置写成代码。在 demo 里，Mike 用 Cursor 生成摄取语法、调整格式、修改仪表盘。过去需要在 UI 里大量配置才能完成的事，比如在所有仪表盘上改货币格式，现在几秒钟就能做完。「这就是 BI-as-clicks 与 BI-as-code 的差别，」他说。

正如 Mike 所解释的，开发先在本地发生。团队针对小份数据分区迭代、验证指标、把变更提交到 Git，然后再部署到云端。一旦部署，同一批定义就驱动叠加在数据之上的对话式分析。

Mike 通过询问各云厂商成本上涨的自然语言问题演示了这一点。他指出，对话式 BI 已经相对普遍（「所有人都看过某个聊天机器人套在数据上的 demo」），但他强调有两条约束决定了它在实践中是否真的能用。

第一，text-to-SQL 的做法在真实生产环境里并不总能扩展。「如果你手上有几百张表，你就只能看着 agent 迷路，」Mike 说。「这就像把一个数据工程师扔到问题上，跟他说『嘿，搞清楚我们云成本为什么涨了』。」

第二，交互速度与正确性同等重要。「你的后端必须高性能，」他说。「如果你把 Rill 扔到 [Snowflake、Redshift 或 BigQuery](https://clickhouse.com/resources/engineering/top-5-cloud-data-warehouses) 上，答案会等到天荒地老才回来。」

归根结底，信任既来自智能，也来自可追溯性。在 Rill 里，每一条生成的洞察都能链回底层仪表盘与查询结果，让用户可以自己去验证结论，而不是把 AI 的回答当成不透明的输出。「你必须拿到可信的结果，」Mike 说。「你必须具备可验证性。」

## 为完全计量的世界做分析

想象一下 Mike 描述的工作流在一个真实组织里持续运转：云账单导出落到对象存储，运营数据从 API 流入，声明式管道把一切送进 ClickHouse，聚合实时发生。指标只定义一次就自动变成仪表盘，产品、运营与财务团队通过同一层共享分析探索同一份底层数据。

过去需要由 ETL 作业、语义层与仪表盘工具拼凑起来的东西，收敛成一条统一的工作流，并且主要以代码的方式定义与维护。

![](https://clickhouse.com/uploads/Rill_User_Story_Issue_1250_1_59c5095254.png)

*实践中的 FinOps：声明式摄取、实时聚合，以及 Rill 中的运营 BI。*

把两者放在一起看，Rill 与 ClickHouse 指向一种新的分析模式——它为「每一个业务流程都产生事件」的世界而设计。团队可以查询实时系统掌握运营状况、在本地迭代、并以交付软件的方式部署分析逻辑。

随着组织被越来越实时地度量，分析也从回顾式报表转向运营决策。声明式的数据流转、高性能聚合与指标先行的设计，让分析不再是单独的一个目的地，而是与业务并行的基础设施。

---

## Get started today

想看看 ClickHouse 在你自己的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[Sign up](https://console.clickhouse.cloud/signUp?loc=blog-cta-297-get-started-today-sign-up&utm_blogctaid=297)

---

## 总结

- **「计量化」把 BI 的输入从报表变成了事件流**：云按操作计费、支付按交易计费、AI 按 token 计费，财务与运营数据的分界线消失，于是需要一套能同时聚合两类数据、且速度够快的引擎——这是 ClickHouse 在这套架构里的位置。
- **指标先行（metrics-first）是让「生成」成为可能的前提**：业务逻辑写成 measure 表达式与维度元数据，仪表盘、API、程序化访问都由同一份定义派生。手工搭的仪表盘无法被自动生成，这是 BI-as-clicks 与 BI-as-code 的根本差别。
- **对话式 BI 的两条硬约束值得记住**：表一多，text-to-SQL 的 agent 就会迷路，所以必须先有语义层收敛搜索空间；后端一慢，正确性再高也没人用。这两条是评估任何「AI 问数」方案时的最低门槛。
- **可验证性优先于智能**：Rill 把每条 AI 结论链回底层仪表盘与查询结果，让用户能核对。这与「模型准确率还不够高时先交付可核对性」是同一种工程取向。
- **声明式摄取换来的是可版本化**：dlt 让团队只描述数据怎么流动，提取与加载交给框架；配合 Git 管理配置，分析逻辑就能像软件一样 review、回滚、部署。
- **实时性能改变的是交互模型，不只是延迟**：当重查询不再需要规避时，仪表盘可以被反复下钻、agent 可以现场试错，缓存从「正确性的一部分」退回为纯优化项。

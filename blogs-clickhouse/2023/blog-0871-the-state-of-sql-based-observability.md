# 基于 SQL 的可观测性现状

> 原文标题：The State of SQL-based Observability
> 原文链接：https://clickhouse.com/blog/the-state-of-sql-based-observability
> 发布日期：2023-12-06
> 原文作者：Ryadh Dahimene

---

## 核心要点

- SQL 即将迎来 **50 周年**，在 2023 年 StackOverflow 开发者调查中排**第 3 受欢迎的语言**，67,000 名职业开发者中超过一半在用。
- 可观测性的概念比 SQL 更老：控制论里的 observability 出自 1960 年代，而集中式日志的核心工具 **syslog** 出自 1980 年代。
- 2013 年 Twitter 那篇《Observability at Twitter》已经定下了「采集 → 存储 → 可视化 → 告警」四段式管线，十年后结构没变，变的是每一环都有了 SQL 替代方案。
- ClickHouse 自建的日志平台 **LogHouse** 管理超过 **10 PB** 遥测数据、压缩后仅 **600 TB**（**16 倍**压缩比），与某头部商业 SaaS 可观测性厂商相比成本低 **300 倍**。
- 三个支柱里 **Logging 与 Traces 最适合用 SQL 方案承接**；Metrics 仍由 Prometheus 的维度模型与 PromQL 主导，ClickHouse 正在补 PromQL 支持。
- 适用边界明确：数据量 **小于约 150 GiB** 且不预期增长、想要开箱即用、或指标为主且必须用 PromQL 的团队，不适合走这条路。

## 导读

这是一篇立场清晰的技术评估文章，写于 2023 年 12 月，回答一个很具体的问题：把可观测性数据放进 SQL 数据库（具体说就是 ClickHouse）这条路，现在成熟到什么程度、适合谁。作者把 SQL 与可观测性两条平行历史摆在一起，说明它们在 2020 年代如何汇合：OTel 让采集端标准化，开源 OLAP 让存储端便宜到可以随便留数据。读完能拿到一套判断清单——六个"适合你"的条件和五个"可能不适合"的条件，以及 LogHouse 的真实规模数字。

---

![1375 年加泰罗尼亚地图集中的地中海地图。Lingua Franca 是地中海商人在八个多世纪里使用的中世纪通用语。](https://clickhouse.com/uploads/hero_1515705ca4.png)

> "未来已经到来——只是分布得还不均匀。"
> The Economist, 2003 - William Gibson

工程与计算机科学中许多成功的范式，都是两种不同路径相撞的结果，碰撞之后引出更宽广、更强大的应用。

以 AI 为例：自动驾驶汽车的普及直接受益于深度学习与计算机视觉的进展；类似地，强化学习与机器人的结合推动了机器人自主控制系统的进步。另一个近例是机器学习与自然语言处理的结合，它带来了会话式聊天机器人的出现——这些机器人能以更自然、更像人的方式理解和回应用户的提问。

在下面这篇文章里，我们会看看两个成熟范式各自的背景：SQL 与[可观测性](https://clickhouse.com/resources/engineering/what-is-observability)。我们会解释它们如何相撞，并共同在可观测性领域创造出一批新的机会。最后，我们会给读者提供必要的材料，来回答这个问题：**基于 SQL 的可观测性适用于我的场景吗？**

如果你没时间读完全文（约 10 分钟），主要结论在[总结](/blog/the-state-of-sql-based-observability#is-sql-based-observability-applicable-to-my-use-case)一节。

## 通用语（Lingua Franca）

明年将是 SQL（Structured Query Language）的[50 周年](https://en.wikipedia.org/wiki/SQL)。如果你的工作或兴趣与技术、数据、软件相关，那么你很可能已经和 SQL 打过交道。[2023 年 StackOverflow 开发者调查](https://survey.stackoverflow.co/2023/#most-popular-technologies-language-prof)把 SQL 排在第 3 受欢迎的编程语言，在受访的 67,000 名职业开发者中，超过一半在使用它（有人会说它不是真正的编程语言，[是吗？](https://wiki.postgresql.org/index.php?title=Cyclic_Tag_System&oldid=15106)）。也要注意，这些数字在设计上偏向软件开发者，只部分包含了同样热衷 SQL 的分析师或数据工程师/科学家。

![img01.png](https://clickhouse.com/uploads/img01_96941667e7.png)

> 在这个快节奏的数字时代，SQL 的长寿与流行是个例外，也是它优雅的简洁性与适应力的证明

上面这张前 5 名编程语言图里还有一点很有意思：除 SQL 之外，其余被提到的语言都诞生于 1990 年代或更晚，平均"年龄"约 25 岁。在这个快节奏的数字时代，SQL 的长寿与流行是个例外，也是它优雅的简洁性与适应力的证明。

不过半个世纪里也并非一帆风顺。这些年出现了许多语言，宣称自己在处理数据方面更优越。很多人还记得 NoSQL 时代：廉价算力与存储的可得性，让 NoSQL 运动得以撼动 SQL 长期以来的统治。然而十多年后，数据领域大体上回到了 SQL——这又一次承认了它持久的优势。

## OLAP 的民主化与实时分析的出现

多年来，SQL 被针对不同应用建模和改造，大体分成两类：[OLTP 与 OLAP](https://aws.amazon.com/compare/the-difference-between-olap-and-oltp/)（在线事务处理与在线分析处理）。OLTP 数据库几乎从第一天起就被广泛采用，先是 IBM Db2、Oracle 这样的专有系统，然后是 MySQL、Postgres 这样的开源对应物。驱动力在于，这些系统几乎是任何应用的后端与真值来源，扮演着关键角色。

有意思的是，OLAP 这个术语由 E. F. Codd 在[差不多整整 30 年前](https://web.archive.org/web/20170808214004/https://www.minet.uni-jena.de/dbis/lehre/ss2005/sem_dwh/lit/Cod93.pdf)首次提出（尽管类似 OLAP 的系统出现得更早）。OLAP 的采用故事与 OLTP 不同，因为分析系统并不总被视为"必需品"，而且取决于数据集体量与业务需求的性质，一些中等程度的分析需求用 OLTP 系统就能满足。这意味着早期只有大型组织才采用 OLAP 系统，它们才有能力为 Essbase、Microsoft SSAS 这样的早期专有方案，或较近期的 SAP Hana、Vertica 投入。

十多年前，OLAP 被广泛采用的一个重要催化剂是基于云的数据仓库的兴起，由三驾马车引领：Snowflake、Google BigQuery 和 Amazon Redshift。开源阵营里也开始出现替代品：Apache Druid（2011）、Apache Pinot（2013）和 ClickHouse（2009 年启动，2016 年开源）。开源 OLAP 数据库的出现降低了准入门槛、提供了高性价比的选择，并让组织能围绕实时分析按需定制方案。我们在[之前一篇文章](https://clickhouse.com/blog/the-unbundling-of-the-cloud-data-warehouse)里详述过开源 OLAP 系统如何实际上促成了实时数据仓库。

由于可观测性是一项面向实时分析的任务，本文中我们使用 SQL 这个缩写时，既指查询语言本身，也指它在 OLAP 场景中的应用。

## 从动态系统到 syslog，再到……Twitter

出人意料的是，可观测性的根源比 SQL 还要古老。工程师 Rudolf E. Kálmán 在 1960 年代[第一个](https://en.wikipedia.org/wiki/Observability)使用了这个词，用来衡量「一个系统的内部状态能在多大程度上从它的外部输出推断出来」。计算机与 IT 系统的到来，随后带来了监控与日志方法的激增。我认为另一个重要里程碑发生在 1980 年代，随着"syslog"的出现——它由 Eric Allman 作为 Sendmail 项目的一部分开发。1998 年，Joshua Weinberg 描述了如何[借助几个 Perl 脚本](https://www.google.com/url?q=https://webcache.googleusercontent.com/search?q%3Dcache:VpVagABdgJQJ:mkweb.bcgsc.ca/intranet/sapj/html/v07/i10/a2.htm%26hl%3Den%26gl%3Des&sa=D&source=docs&ust=1701440627069514&usg=AOvVaw2aNqIveewPyIl_2WH9QrJ_)用 syslog 把异构系统的日志集中起来，以帮助系统管理员完成日常工作。于是集中式日志的想法诞生了，它后来成为可观测性的第一根支柱。值得注意的是，这个早期方法更多关注「在 IT 网络里搬运日志」的机制，并没有解决存储问题——它把日志当成普通文件。

![img02.png](https://clickhouse.com/uploads/img02_973757f66b.png)

快进到 2013 年，Twitter 的快速增长带来了前所未有的可扩展性挑战。这迫使它的工程团队快速行动，从单体架构转向大规模分布式系统，同时还要保持服务持续在线。Twitter 当时把那套做法写进了那篇影响深远的博客文章[《Observability at Twitter》](https://blog.twitter.com/engineering/en_us/a/2013/observability-at-twitter.html)：

> _"可观测性团队的使命是用我们统一的平台来收集、存储并展示指标，从而分析这类问题……随着 Twitter 持续增长，它变得越来越复杂，服务也越来越多。成千上万的服务实例、数百万的数据点，需要高性能的可视化和自动化，才能智能地把有趣的或异常的信号呈现给用户。"_

![From: https://blog.twitter.com/engineering/en_us/a/2013/observability-at-twitter](https://clickhouse.com/uploads/img03_3abd8f5cd7.png)

作为一家技术驱动的公司，而且当时没有开箱即用的可观测性方案，Twitter 工程师把满足这些需求的大部分组件都自建了，其中包括一个建在 Apache Cassandra（当时领先的 NoSQL 存储）之上的自研时序数据库。与此同时，在无数其他组织里，人们也注意到像 Elasticsearch 这样的全文搜索引擎同样可以用来存储日志和遥测数据。这条路径，加上 ELK 技术栈的出现，或者 Splunk 这样的专有方案，把其他 NoSQL 存储推成了事实上的可观测性存储。

从那以后，世界[追上来了](https://www.futuremarketinsights.com/reports/observability-platform-market)，每个组织都比以往更技术驱动。于是很自然地，可观测性领域涌现出大量工具和厂商，提供开箱即用的本地部署或 SaaS 方案，让公司不必像 2013 年的 Twitter 那样自己造。由此形成的可观测性格局，是 NoSQL 存储与开箱即用 SaaS 方案的混合体，而后者往往用 NoSQL 存储做后端。这也导致"可观测性"这个词的定义被"拉长"，涵盖了让组织能有效监控和运营其资产的一整套工具与实践。

## 路径相撞：可观测性只是另一个数据问题

上面引用的 2013 年那篇 Twitter 文章，已经给出了标准的可观测性管线，它由采集、存储、可视化与告警构成（注意 Twitter 把告警称作"监控"）。

![img04.png](https://clickhouse.com/uploads/img04_170dd626cf.png)

### 那么 10 年间变了什么？

这条管线的结构基本没变；许多可观测性厂商提供端到端体验的所有组件，从采集 agent、数据聚合器，到存储层和呈现 GUI。然而在管线的每一个环节，都出现了新的想法和项目，提供替代方案，实际上把 SQL 重新带回了可观测性的赛场。那我们逐段来看。

> 在管线的每一个环节，都出现了新的想法和项目，提供替代方案，实际上把 SQL 重新带回了可观测性的赛场

### 采集

开源在数据采集这一步发挥了它的魔力，社区创建了 [OpenTelemetry](https://opentelemetry.io/)（简称 OTel）这样的项目，专门解决可观测性采集问题。OpenTelemetry 是一个 CNCF 孵化项目，提供一整套厂商中立的 API、SDK 和工具，用于插桩、生成、采集和导出 traces、metrics、logs 等遥测数据。重要的是，OTel 正在缓慢但确定地确立为**行业标准**。这种标准化让对接不同存储层和前端变得容易得多，也让人得以脱离被锁定的环境。

![From: https://opentelemetry.io/docs/](https://clickhouse.com/uploads/img05_c6281e2ef5.png)

### 存储

存储层是可观测性栈的引擎，需要能实时摄入并暴露不断增长的数据量。作为列式 OLAP 存储，ClickHouse 适用于几乎任何数据量，并且具备一些特性，使它特别适合可观测性数据。

##### "实时"的速度

ClickHouse 在毫秒级运行，会充分使用所有可用的系统资源，尽可能快地处理每条分析查询。摄入速度也是如此，达到每秒数百万行并不罕见。这得益于磁盘上数据的列式结构，以及对底层实现的关注（例如向量化查询引擎）——这些是实现[最快的 OLAP 数据库](https://benchmark.clickhouse.com/)所必需的。

##### 压缩

把相似数据按列分组不仅有利于分析查询，还能最大化同质列文件的压缩率，受益于排序带来的局部性效应。与之对比，基于索引的 NoSQL 存储的主要挑战之一，就是数据在磁盘上的占用膨胀。

ClickHouse 自带压缩算法，能在摄入与查询时即时处理数据。这对预期存在大量冗余的可观测性数据尤其有效。例如在最近一项[研究](https://clickhouse.com/blog/cost-predictable-logging-with-clickhouse-vs-datadog-elastic-stack)中，我们发现 ClickHouse 管理的日志数据上获得的 14 倍压缩率，仍然足以在极小的硬件占用上取得出色性能。

##### 无底存储

ClickHouse 可以部署在 shared-nothing 架构上（每个节点管理自己的存储与计算）。这对很多用例有效，但缺点是引入刚性的伸缩模型和一些脆弱性，因为磁盘往往昂贵且不可靠。

数据存储的另一个转变来自"存储与计算分离"。用[对象存储](https://clickhouse.com/docs/en/operations/storing-data)来支撑 ClickHouse 节点、而不是用磁盘，这种"共享存储"方式往往更有吸引力。ClickHouse Cloud 更进一步，在["shared everything"](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates) 架构里实现了存储与计算的完全分离。S3 支撑的架构还简化了数据管理：不需要预先规划集群/存储规模，甚至不需要分片。

这是用一部分查询性能换取更低的运维复杂度（例如比较 SSD NVMe 与 S3 支撑的系统）。不过，[我们在 ClickHouse Cloud 规模上的测试](https://benchmark.clickhouse.com/)表明收益要大得多，这让它对数据负载持续增长的可观测性工作负载特别有吸引力。

> 💡 **译注**：原文此处的链接把基准页上四十多个系统的过滤条件全部序列化进了 URL，长达三千多字符，抓取时被截断，因此这里指回基准测试首页。想复现「S3 支撑 vs. 本地 NVMe」的差距，在基准页把存储与云相关的过滤条件打开即可；结论通常是拿延迟换成本，而不是拿吞吐换成本。

##### 互操作性

有了[支持的 99 种数据格式](https://sql.clickhouse.com?query_id=9WOMEAY1CFZUVQN6DZXRY7)、[20 多个内置集成引擎](https://sql.clickhouse.com?query_id=MNVFKT7APRSXKVDVQYM5JB)，以及数百个[第三方集成](https://clickhouse.com/docs/en/integrations)，它们构成一个更宽广、更有活力的[开源集成生态](https://github.com/search?q=clickhouse&type=repositories)——互操作性对 ClickHouse 来说不是事后补充，而是主要特征。这让它易于接入几乎任何现有技术栈，降低复杂度和部署时间。这也意味着数据永远不会被锁死在平台里，可以方便地复制、搬移，或者干脆用不同方式就地查询。

例如，你可以决定把大量遥测数据以 Parquet 格式存放在远程对象存储桶里用于归档，借助 S3 表函数，这实际上扩展了你的保留能力（比如为了合规要求），同时仍然能够[远程查询这些数据](https://www.youtube.com/watch?v=nnvtLLFy8fc)。

##### 无与伦比的表达力

ClickHouse SQL 支持 1474 个以上的聚合与分析[函数](https://sql.clickhouse.com?query_id=IQPQW45RJGWDCV66FT4D6T)，让实时数据探索既简单又强大。物化视图（Materialized Views）这类特性常被用来在插入时转换数据，从而支持「从非结构化日志里提取结构」这样的常见任务，并与分区、TTL 管理、[动态列选择](https://www.youtube.com/watch?v=moabRqqHNo4)、物化列等组合使用。由 [dbt](https://github.com/ClickHouse/dbt-clickhouse)（Data Build Tool）这类工具驱动的服务端数据转换，也让 ClickHouse 成为一款强大的数据存储，能简化和组织数据转换工作流。

此外，对[分位数](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/quantile)、[uniq](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/uniq#agg_function-uniq)、[采样](https://clickhouse.com/docs/en/sql-reference/statements/select/sample)、[LTTB](https://www.youtube.com/watch?v=wMhVb3sl6yQ)以及[许多其他](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference)的高效近似算法，对跨大时间跨度的高速查询来说具有颠覆性意义。

##### TCO（总拥有成本）

上面这些因素叠加起来，使基于 ClickHouse 的平台整体 TCO 更低，同时释放出数据的全部潜力。我们最近在一个最小规模的 ClickHouse Cloud 配置上做实验，显示你可以在每月仅 300 美元的成本下，为[多达 14 TiB 的日志](https://clickhouse.com/blog/cost-predictable-logging-with-clickhouse-vs-datadog-elastic-stack)取得出色性能。数据加得越多，这个对比越有意思——它清楚表明，不同平台上成本与数据量的增长速率并不相同。

![img06.png](https://clickhouse.com/uploads/img06_48f35a2b21.png)

### 可视化与告警

数据的呈现层可以有多种形态。在这个空间里，ClickHouse 受益于一个活跃的集成生态。

作为可观测性可视化能力的领先提供者，我们与 Grafana Labs 紧密合作开发 [clickhouse-datasource](https://github.com/grafana/clickhouse-datasource)，以确保用户体验顺滑，并充分利用 ClickHouse 的相关能力。Grafana 还提供内置告警能力，以及一个庞大的连接器目录，让你在同一批仪表盘里组合多种数据源。

我们的一些[用户也发现](https://zerodha.tech/blog/logging-at-zerodha/)，用 Metabase 这类替代性开源可视化与 BI 工具做日志同样可行；另一些人则构建了[自研的前端](https://github.com/metrico/qryn-view)。这说明开放的生态能让创新的应用蓬勃生长。

把可观测性数据暴露在 ClickHouse 这样的 SQL 数据库里，还有一个重要方面：几乎任何兼容 SQL 的客户端都可以通过支持的接口（Native、HTTP、ODBC、JDBC、MySQL）与它交互，从 SQL 客户端到数据可视化与 BI 工具，再到各语言客户端。这扩展了实现「替代那些被锁定的体验」的可能性。

最后，即便 SQL 的学习曲线通常很短，生成式 AI 在代码生成上的普及，让[直接从自然语言生成 SQL 查询](https://clickhouse.com/blog/announcing-genai-powered-query-suggestions-clickhouse-cloud)比以往更容易，而不必手写。这让"SQL 学习曲线"这个论据变得不那么相关。ClickHouse Cloud 的用户已经可以把查询写成自然语言问题，让控制台根据可用表的上下文把它转成 SQL；同样的方法也被用来自动修复用户查询。

![img07.gif](https://clickhouse.com/uploads/img07_184c41aba9.gif)

### 基于 SQL 的可观测性管线

前面讨论的 SQL 与可观测性两条平行时间线表明，就技术而言，从诞生到全球采用与民主化，路径可以有多种形态。

我们认为，当下高效实时 OLAP 存储的可获得性，加上开源可观测性标准的成熟度，使得把久经验证的 SQL 原则应用到可观测性场景成为可能。更进一步，把可观测性当作又一个数据用例来看待，会推动它的商品化，加速它的全球普及。

![img08.png](https://clickhouse.com/uploads/img08_9763861f2e.png)

由此得到的基于 SQL 的可观测性栈简单且不预设立场，给用户留了很多选择去个性化、适配并集成进现有 IT 环境。例如有些架构会引入消息队列（如 Apache Kafka）来帮助在数据摄入 ClickHouse 之前收集和缓冲（我们在[最近的一个示例](https://clickhouse.com/blog/cost-predictable-logging-with-clickhouse-vs-datadog-elastic-stack#why-clickhouse)里用 WarpStream 展示了这样的架构）。另一些示例可能部署不止一个可视化工具，在经典仪表盘之外再提供自助式可视化能力。

![img09.png](https://clickhouse.com/uploads/img09_4566662115.png)

> 我们最近估算，LogHouse 相比某头部商业 SaaS 可观测性厂商的成本节省倍数为 300 倍

我们在 ClickHouse 内部部署了上面这套栈，作为 ClickHouse Cloud 的集中式日志平台，代号"LogHouse"。它是一个多区域的 ClickHouse Cloud 部署，采集用 OpenTelemetry 的 Kubernetes 集成，存储用 ClickHouse Cloud，仪表盘与日志探索用 Grafana。它目前管理着超过 10 PB 的遥测数据，压缩后在 ClickHouse 里只有 600 TB（16 倍压缩比！），并成功为我们管理的所有服务满足了日志需求。我们最近估算，LogHouse 相比某头部商业 SaaS 可观测性厂商的成本节省倍数为 300 倍。

{{< figure src="/images/posts/clickhouse/blog-0871-the-state-of-sql-based-observability/01-flow.svg" caption="LogHouse 的四段式管线：OpenTelemetry 在 Kubernetes 侧采集，ClickHouse Cloud 承接存储与压缩，Grafana 负责仪表盘与日志探索，告警由 Grafana 内置能力发出。" >}}

同样地，许多运行大规模用例的用户已经成功落地了基于 SQL 的可观测性管线。例子包括：

- [OLAP for Monitoring with ClickHouse on Kubernetes](https://innovation.ebayinc.com/tech/engineering/ou-online-analytical-processing/)，在 eBay
- [HTTP Analytics for 6M requests per second using ClickHouse](https://blog.cloudflare.com/http-analytics-for-6m-requests-per-second-using-clickhouse/?utm_source=linkedin&utm_medium=social&utm_campaign=blog)，在 Cloudflare
- [A cost-effective logging platform using Clickhouse for petabyte scale](https://blog.zomato.com/building-a-cost-effective-logging-platform-using-clickhouse-for-petabyte-scale)，在 Zomato
- [Fast and Reliable Schema-Agnostic Log Analytics Platform](https://www.uber.com/en-ES/blog/logging/)，在 Uber
- [ClickHouse for Observability](https://about.gitlab.com/handbook/engineering/development/ops/monitor/observability/#clickhouse-datastore)，在 Gitlab
- [LLM Monitoring](https://clickhouse.com/blog/helicones-migration-from-postgres-to-clickhouse-for-advanced-llm-monitoring)，在 Helicone
- [ClickHouse for OpenTelemetry Traces](https://clickhouse.com/blog/how-we-used-clickhouse-to-store-opentelemetry-traces)，在 Resmo

ClickHouse 也被一些最流行的[可观测性 SaaS 厂商](https://clickhouse.com/use-cases/logging-and-metrics)用作后端，包括：

- [Signoz.io](https://clickhouse.com/blog/signoz-observability-solution-with-clickhouse-and-open-telemetry)
- [Highlight.io](https://clickhouse.com/blog/overview-of-highlightio)
- [Qryn](https://qryn.metrico.in/#/)
- [BetterStack](https://betterstack.com/)

## 好吧，问题在哪？

尽管上一节详细列出了这些优势，准备走 SQL 可观测性之路的用户仍然必须了解当前的局限，才能做出有依据的决定（截至 2023 年 12 月）。

可观测性传统上被组织成三个支柱：Logging、Metrics 和 Traces。基于我们自己以及客户在生产规模上运行 ClickHouse 做可观测性的经验，我们认为在当前生态成熟度下，Logging 与 Traces 是最好处理的两个支柱。我们在前两篇文章里详细记录了这两个用例：[日志](https://clickhouse.com/blog/storing-log-data-in-clickhouse-fluent-bit-vector-open-telemetry)与 [traces](https://clickhouse.com/blog/storing-traces-and-spans-open-telemetry-in-clickhouse)。

另一方面，Metrics 用例目前由 Prometheus 主导，既作为维度数据模型，也作为查询语言。虽然我们看到许多用例成功地用 ClickHouse 处理指标，但我们认为开箱即用的指标体验会受益于 ClickHouse 中的 PromQL 支持。因此，[我们已决定在这个方向投入](https://github.com/ClickHouse/ClickHouse/issues/57545)。

最后，考虑基于 SQL 的可观测性的用户还需要考虑采用问题，即评估内部团队/用户的技能与画像。即便 SQL 是数据操作的通用语、也能借助 AI 辅助轻松生成，可观测性用户仍可能来自不同背景（SRE、分析师、DevOps 或系统管理员），取决于你想为他们创造什么样的体验（自助式 vs. 预制好的仪表盘与告警），SQL 的学习曲线是否划算需要单独评估。

## 基于 SQL 的可观测性适用于我的场景吗？

下面是一份摘要清单，列出如果你考虑为你的场景采用基于 SQL 的可观测性时需要知道的事（我保证它不是靠让 ChatGPT 总结本文生成的）：

**以下情况适合你：**

- 你或你的团队熟悉 SQL（或者愿意学）。
- 你倾向于遵循 OpenTelemetry 这样的开放标准，以避免锁定并实现可扩展性。
- 你愿意运行一套由开源创新驱动的生态，从采集到存储再到可视化。
- 你预期可观测性数据会增长到中等或大规模（甚至超大规模）。
- 你希望自己掌控 [TCO（总拥有成本），避免可观测性成本失控](https://clickhouse.com/resources/engineering/observability-tco-cost-reduction)——这在许多顶级基础设施监控工具里很常见。
- 你不能或不愿为了控制成本而把可观测性数据的保留期压得很短。

**以下情况可能不适合你：**

- 学习（或生成！）SQL 对你或你的团队没有吸引力。
- 你在找一个打包好的、端到端的可观测性体验。
- 你的可观测性数据量太小，做这件事没有什么显著差别（例如小于 150 GiB），并且不预期增长。
- 你的用例以指标为主且需要 PromQL。这种情况下你仍可以用 ClickHouse 做日志与 tracing，指标交给 Prometheus，最后在呈现层用 Grafana 统一起来。
- 你倾向于等生态进一步成熟、基于 SQL 的可观测性更开箱即用。

> 💡 **译注**：这条"小于约 150 GiB 就别折腾"的界线值得展开。它的分母不是数据量本身，而是「自建栈的运维成本 ÷ 省下来的 SaaS 费用」。数据量小时，SaaS 账单本来就不高，而采集 agent、表 schema、TTL、分区、Grafana 仪表盘这些一次性投入并不会随之变小，于是比值反而更差。这也解释了为什么文中反复强调"预期增长"——这个方案的经济性来自规模。

## 结语与展望

通过这篇文章，我们尽力给出对基于 SQL 的可观测性现状的诚实评估。它基于我们对这个用例的了解、我们在现场每天看到的趋势，以及我们自己运行可观测性管线的经验。我们希望这些材料能帮助你自行判断，就是否采用基于 SQL 的可观测性做出有依据的决定。

另外，本文代表的是写作时（2023 年 12 月）这个领域的状况。这个空间正在高速改进和扩张，不断挑战我们上面讨论的一些核心前提。例如 ClickHouse 最近对[倒排索引](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/invertedindexes)的支持，如今对日志探索与搜索更相关了。语言支持也在快速演进：ClickHouse [最近新增](https://github.com/ClickHouse/ClickHouse/pull/42510)了 Kusto Query Language（KQL），这是一种管道式查询语言，特别适合遥测数据分析，在安全分析社区很流行。最后，如前面所讨论的，生成式 AI 在代码生成上的跃升，让用户只需用自然英语（或你偏好的语言）与可观测性数据交互，就能降低入门门槛。

希望这些改进，加上开源技术栈的成熟，会叠加起来加快可观测性的商品化进程，帮助它在组织中被更广泛地采用，并让几乎所有人因更可靠的最终方案而受益。

## 总结

- **SQL 与可观测性的汇合点不是语言，而是经济性。** 开源列式 OLAP 把"留多久数据"从一个预算决策变成一个技术决策，LogHouse 用 10 PB 原始数据、600 TB 落盘、300 倍成本差说明了这一点。
- **三个支柱的成熟度并不一致。** Logging 与 Traces 天然是"宽表 + 时间过滤 + 聚合"，与列存契合；Metrics 的核心资产是 Prometheus 的维度模型和 PromQL，缺了这层兼容就以生态位换性能，未必划算。这是 2023 年的判断，也是 ClickHouse 后续补 PromQL 的原因。
- **管线的四段结构十年没变，变的是每一段都有开放替代品。** 采集端的 OTel、存储端的开源 OLAP、呈现端的 Grafana 加 SQL 客户端，三段都能独立替换——这种可替换性才是"不锁定"的实质。
- **压缩比是这套方案的成本杠杆。** 日志数据高度冗余，列式加排序局部性带来的 14–16 倍压缩，直接把存储与 IO 成本按同样倍数压低；这也是它在数据量增长时比 SaaS 更划算的根因。
- **判断自己是否适用，看三件事：** 团队会不会写 SQL、数据量会不会长得足够大、指标是否必须用 PromQL。三条里只要有两条不成立，留在 SaaS 或等生态再成熟一些都是合理选择。

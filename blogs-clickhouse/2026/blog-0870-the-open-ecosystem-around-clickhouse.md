# ClickHouse 周边的开放生态

> 原文标题：The open ecosystem around ClickHouse
> 原文链接：https://clickhouse.com/blog/the-open-ecosystem-around-clickhouse
> 发布日期：2026-06-17
> 原文作者：Al Brown

---

## 核心要点

- ClickHouse 已有 **2,600+ 贡献者、24 万+ commit、数亿次下载**，围绕它的客户端、仪表盘、管线与上层项目构成了这个生态。
- 连接外部世界时一律优先**开放标准**：可观测性走 OpenTelemetry、AI 走 Model Context Protocol、湖仓走 Iceberg / Delta / Paimon。
- 除 Iceberg REST catalog 之外，ClickHouse 还支持 **Apache Polaris** 与 **Unity Catalog**；catalog API 是标准而非产品，因此可以随时换。
- 官方客户端覆盖 **7 种语言**（Go、Java、JS/Node.js、Python、C++、.NET、Rust），Python 客户端 clickhouse-connect 已到 **v1.0 GA**，.NET 客户端到 **v1.2.0**。
- 运维侧 2026 年 1 月发布了官方 **Apache 2.0 Kubernetes operator**；Airflow 的官方 hook 与 operator 已进 **upstream**（PR #67080）。
- 生态里已有 **200+ 集成**；chDB 在 2026 年 6 月前后累计约 **2400 万次** PyPI 下载，月均约 **230 万次**。

## 导读

这是一篇生态盘点兼观点文章，回答的问题是：ClickHouse 在从数据库长成一个平台的过程中，靠什么方式与外部世界对接。答案不是"什么都自己做"，而是主动接入由各自社区驱动的开放标准——OpenTelemetry、MCP、Iceberg、Iceberg REST catalog——并把社区长出来的项目（ClickStack、chDB、Langfuse、LibreChat、clickhouse-rs）逐步收编为一方开源项目。读者可以从中拿到一份 2026 年中的生态地图：哪些集成刚刚 GA、哪些还在 alpha、哪些是从社区项目变成官方组件的。

---

围绕任何一款好的数据库，都会聚集起这些东西：你 import 的客户端、团队共享的仪表盘、喂养它的管线、建在它之上的项目，以及如今查询它的那些 agent。如果没有围绕 ClickHouse 繁茂生长起来的生态，就不会有 [2,600+ 贡献者、24 万+ commit 和数亿次下载](https://clickhouse.com/blog/what-a-difference-10-years-of-open-source-makes)。

## 建立在开放标准之上

ClickHouse 是开源的，由用户社区共同构建。这决定了它在连接外部世界时会去找什么。ClickHouse 倾向于那些本身也由各自社区驱动的开放标准，多年来已经在各种用例中采纳了它们：可观测性里的 OpenTelemetry、AI 里的 Model Context Protocol、湖仓里的 Iceberg 与 Delta。就像 ClickHouse 本身是开放的一样，它接入的也是一个开放的生态——你的数据和你的工具始终属于你，如何把它们接线在一起，你拥有完全的自由。

### 可观测性

OpenTelemetry 是给软件做插桩的开放标准，一套 SDK、一个线上协议，覆盖 metrics、logs 和 traces。你只插桩一次，遥测数据就能去任何地方，也就是说你的插桩属于你自己。

随着 ClickHouse 迅速成为可观测性的首选数据库，它需要一等公民级别的 OTel 支持。ClickHouse exporter 就住在 OpenTelemetry Collector 的 contrib 仓库上游；而 OpenTelemetry 也是 [ClickStack](https://clickhouse.com/blog/clickstack-a-high-performance-oss-observability-stack-on-clickhouse) 的脊梁——那是面向 ClickHouse 的开源可观测性栈。

ClickHouse 也在学着说 Prometheus 的语言，[PromQL 支持已经实验性可用](https://clickhouse.com/blog/open-house-2026-day-1#promql-support)，现有的 Prometheus 查询和肌肉记忆可以平移过来。

### AI

agent 出现之后，需要一个标准方式去够到工具和数据，Model Context Protocol 就成了那个标准：任何模型或框架都能实现的开放协议。[ClickHouse MCP server](https://github.com/ClickHouse/mcp-clickhouse) 是开源的，而因为 MCP 是开放协议，它能插进你已经在用的任何 agent 框架。已经演示过[与 Agno、DSPy、LangChain、LlamaIndex 和 PydanticAI 协同工作](https://clickhouse.com/blog/integrating-clickhouse-mcp)，而且这个名单还在变长。任何会说 MCP 的 agent 都能探索你的表、写查询、读回结果，不需要任何人先做一套定制集成。

### 开放表格式与 catalog

Iceberg、Delta Lake 这类开放表格式让数据集住在对象存储里，不被单一引擎绑定。

ClickHouse [完整读取 Iceberg v2](https://clickhouse.com/blog/climbing-the-iceberg-with-clickhouse)，支持 schema 演进与 time travel，写入能力在 25.8 落地。Delta Lake 支持[建立在 Delta Kernel 之上](https://clickhouse.com/blog/clickhouse-is-data-lake-ready)，Apache Paimon 在 [25.10](https://clickhouse.com/blog/clickhouse-2025-roundup) 到来。

表格式还需要一个 catalog 来追踪「哪些文件组成一张表」，并把这部分元数据交给来问的引擎。这里 ClickHouse 同样倚靠开放实现：它支持 [Iceberg REST catalog](https://clickhouse.com/docs/use-cases/data-lake/rest-catalog) 规范、[Apache Polaris](https://clickhouse.com/docs/use-cases/data-lake/polaris-catalog) 和 [Unity Catalog](https://clickhouse.com/docs/use-cases/data-lake/unity-catalog)，每一个都是拥有自己社区的开放项目。因为 catalog API 是标准而不是某个产品，你可以挑适合自己技术栈的那一个，日后想换也不必把数据重新平台化。

> 💡 **译注**：这条"catalog 是标准而非产品"的差别在实际迁移时非常关键。如果 catalog 绑定在某个厂商的私有实现上，换 catalog 等于把所有表的元数据重建一遍；而当引擎说 REST 规范、Polaris、Unity 三种都能连时，换的只是连接串和凭证，数据文件与表定义不动。

## 开放、统一的数据栈

Postgres 是另一款出色的开源数据库。它有另一份职责，但同一种精神。它为事务型的 OLTP 负载立下标准，并且是在开放环境下、由社区引导着做到的。ClickHouse 在分析领域做同样的事。把它们并排放在一起，你找不到比这更显然的[组合](https://clickhouse.com/blog/postgres-managed-by-clickhouse-beta)。GitLab [两年前写过这套配置](https://about.gitlab.com/blog/two-sizes-fit-most-postgresql-and-clickhouse/)，如今它已经普遍到这种组合本身正在变成一种标准。

现在有几款开源工具把这两个数据库拉得更近：

* [PeerDB](https://clickhouse.com/blog/postgres-cdc-year-in-review-2025) 是开源的 Postgres CDC 项目，已成为把事务数据搬进分析表的那台引擎。
* [pg\_clickhouse](https://clickhouse.com/blog/introducing-pg_clickhouse) 是一个开源 Postgres 扩展，让标准 Postgres 能查询 ClickHouse 的表，过滤、投影、聚合都会透明下推。只要一个工具会说 Postgres，它现在也就会说 ClickHouse。
* [pg\_stat\_ch](https://github.com/ClickHouse/pg_stat_ch) 是一个开源 Postgres 扩展，把每次查询执行变成一条紧凑的事件并流进 ClickHouse，在那里你可以像用 APM 一样，按几个月的历史去切分查询延迟、错误与行为。

## 建在 ClickHouse 之上

生态里最有意思的一些东西并不只是集成，而是整个项目选择 ClickHouse 作为引擎，然后从那里生长起来。其中几个后来已经成为与 ClickHouse 并肩的一方开源项目。加在一起，它们意味着 ClickHouse 能不止是一个数据库：一整套可观测性栈，或者一个 LLM 工程平台，全都不用离开开源。

[ClickStack](https://clickhouse.com/blog/clickstack-a-high-performance-oss-observability-stack-on-clickhouse) 是一套完整的开源可观测性栈，ClickHouse 负责存储，OpenTelemetry Collector 负责摄入，最上面是 HyperDX 的 UI，2025 年 5 月发布。到[一周年](https://clickhouse.com/blog/clickstack-a-year-in-review-2025)时，它已经成为社区里最活跃的角落之一。

[chDB](https://github.com/chdb-io/chdb) 起步时是一个社区项目，把 ClickHouse 以进程内方式嵌进 Python，后来在 [2024 年归入家族](https://clickhouse.com/blog/chdb-joins-clickhouse-family)。它仍然是 Apache 2.0，截至 2026 年 6 月累计约 2400 万次 PyPI 下载，月均约 230 万次。2026 年 3 月发布的 [chDB v4](https://clickhouse.com/blog/chdb.4-0-pandas-hex) 加了 DataStore API，让你写 pandas 兼容的代码、惰性编译成 ClickHouse 引擎上经优化的 SQL，而 ClickHouse 做不了的运算会自动回落到真正的 pandas。[Hex 宣布了合作](https://hex.tech/blog/announcing-clickhouse-partnership/)，在每个 Hex notebook 里预装 chDB，并提供一键连接 ClickHouse。

[Langfuse](https://clickhouse.com/blog/open-house-2026-day-1) 是开源的 LLM 可观测性与工程平台，为基于模型构建的团队提供 tracing、evals 和 prompt 管理。它的团队在 2026 年 1 月加入 ClickHouse，Langfuse 保持开源、OpenTelemetry 原生、可自托管。

[LibreChat](https://clickhouse.com/blog/open-house-2026-day-2) 是开源的 agent 与 chat 平台。它在 2025 年 10 月加入 ClickHouse，继续作为活跃的开源项目，每隔几周就发布新版本。

## 用 ClickHouse 构建

每个官方客户端都是开源的，它们合起来覆盖你最可能使用的语言：

- [Go](https://github.com/ClickHouse/clickhouse-go)
- [Java](https://github.com/ClickHouse/clickhouse-java)
- [JavaScript 与 Node.js](https://github.com/ClickHouse/clickhouse-js)
- [Python](https://github.com/ClickHouse/clickhouse-connect)
- [C++](https://github.com/ClickHouse/clickhouse-cpp)
- [.NET](https://github.com/ClickHouse/clickhouse-cs)
- [Rust](https://github.com/ClickHouse/clickhouse-rs)

官方 Rust 客户端 [clickhouse-rs](https://github.com/ClickHouse/clickhouse-rs) 一开始根本不是官方的。Paul Loyd 作为社区项目构建并维护了它好几年，之后它才成为官方客户端。有人因为自己需要而造了它，社区聚拢过来，最终它成了家族的一部分。

客户端们度过了忙碌的一年，其中很多是在 [Open House](https://clickhouse.com/blog/open-house-2026-day-2) 上发布的。Python 客户端 clickhouse-connect 达到 v1.0 GA，带原生 async 且与同步路径完全对等、冷启动快 4 倍，并对 numpy、pandas、pyarrow、polars 提供一等公民支持，还带一个支持 Alembic 迁移的 SQLAlchemy dialect。.NET 客户端到达 v1.2.0，带 Entity Framework Core、Serilog sink，以及 NuGet 上的 Aspire 与 Semantic Kernel 包。PHP 这一侧则有了带 Eloquent 模型与 artisan 迁移的 Laravel driver。

而且不只是客户端。对在 Kubernetes 上跑 ClickHouse 的团队，现在有了[官方 Apache 2.0 开源 Kubernetes operator](https://clickhouse.com/blog/clickhouse-kubernetes-operator)，2026 年 1 月发布。它把生产集群里那些琐碎的部分自动化了：分片、复制、扩缩容，以及安全的滚动版本升级，全部通过 Kubernetes 自定义资源驱动。

## 合作伙伴与集成

[Apache Airflow](https://clickhouse.com/blog/open-house-2026-day-2#apache-airflow-native-provider) 是编排数据管线的开源标准，那个跑着给分析表供数的作业的调度器，所以一个一等公民的 ClickHouse provider 能触达大量团队。ClickHouse 现在正在[上游 Airflow](https://github.com/apache/airflow/pull/67080) 里获得官方 hook 与 operator；走上游而不是活在一个旁挂插件里，意味着任何人装上 Airflow 就自带 ClickHouse 支持。但这个官方 provider 并非凭空出现。多年来，社区成员 Ivan Klimenko 和 Anton Bryzgalov 自己构建并维护着 ClickHouse provider，累计下载数十万次，在官方支持出现之前很久就让团队不被卡住。

[dbt](https://www.getdbt.com/) 是分析工程师用来在数仓里做数据转换的开源工具，写的是普通 SQL select 语句，而 ClickHouse adapter 本身[也是社区送出的礼物](https://clickhouse.com/blog/clickhouse-dbt-project-introduction-and-webinar)。ClickHouse 现在是第一个共同开发 [dbt Fusion 引擎 adapter](https://clickhouse.com/blog/open-house-2026-day-2#dbt-clickhouse-fusion-adapter) 的合作伙伴，目前处于 alpha。

> "ClickHouse 已经成为 dbt 社区中增长最快的数据库之一" —— Hope Watson，dbt Labs。

[Grafana](https://grafana.com/) 是开源仪表盘工具，很大一部分工程团队本就把它开在第二块显示器上，因此它的插件是多数人看到 ClickHouse 数据的最常见方式之一。它也是所有集成里运行时间最长的之一，双方团队还发表了[关于后续方向的共同愿景](https://clickhouse.com/blog/grafana-plugin-vision)。

[Fivetran 的 ClickHouse Cloud destination 已 GA](https://clickhouse.com/blog/open-house-2026-day-2#fivetran-generally-available)，打开了 500 多个数据源。[Sigma Computing 的 connector 进入公测](https://clickhouse.com/blog/open-house-2026-day-2#sigma-computing-connector-in-public-beta)，Notion 构建了原生 ClickHouse MCP connector，Google Cloud 为 Pub/Sub 发布了 GA 的 Dataflow 模板。Artie、Dreambase、Tavily 和 Hightouch 各自也发布了集成。

## 敬下一个 10 年

这个开放生态已经生长、繁茂了 10 年。

ClickHouse 正在成为 AI 原生公司、基础模型实验室以及它们所构建的 agent 的默认选择。你可以在本文里看到它串起来的样子：MCP server、查询 ClickStack 的 agent、给 agent 递上 pandas 接口的 chDB，以及 [ClickHouse Agent Skills](https://clickhouse.com/blog/introducing-clickhouse-agent-skills)。考虑到那个领域移动得有多快，这里肯定只是触及了"与之集成会是什么样"的一点表面。

开放生态就是这样：没人能给它写剧本。ClickHouse 的故事一直是由使用它的人写下的。200+ 集成、数亿次下载，出自维护者、合作伙伴，以及一个不停发版的社区。如果你构建过什么能和 ClickHouse 对话的东西，你就是这个故事的一部分。

我们不知道 ClickHouse 生态的下一个十年会是什么样。我们等不及想知道。

## 总结

- **开放标准的价值在于可替换性，而不在于免费。** OTel、MCP、Iceberg、REST catalog 之所以被选中，是因为它们让你能换掉链路上的任何一环而不动数据；catalog 是标准而非产品，这一点在迁移时差别最大。
- **生态的上游化是一条清晰路线。** clickhouse-rs、Airflow provider、dbt adapter 都是先在社区里长了好几年，然后才进官方或上游。对使用者来说，这意味着"官方支持"往往来得比社区方案晚，早期项目不必等。
- **收编不是吞并。** ClickStack、chDB、Langfuse、LibreChat 加入 ClickHouse 之后仍保持各自的开源许可与独立发布节奏（chDB 仍是 Apache 2.0、Langfuse 仍可自托管），这是这份生态名单能持续变长的前提。
- **Postgres + ClickHouse 正在从"一种搭配"变成"一种标准"。** PeerDB、pg\_clickhouse、pg\_stat\_ch 三件工具分别解决了数据搬迁、跨库查询、查询可观测性三个具体问题，让这个组合有了完整的工具面。
- **这份盘点是 2026 年中的快照。** 文中多处写明 alpha / beta / 实验性（dbt Fusion adapter、PromQL、Sigma connector），版本号也集中在 25.8–26.x 区间，读者据此判断哪些能力可以直接上生产。

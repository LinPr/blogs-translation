# 圆满收官：首届用户大会 Open House 亮点回顾

> 原文标题：That’s a wrap: highlights from Open House, our first user conference
> 原文链接：https://clickhouse.com/blog/highlights-from-open-house-our-first-user-conference
> 发布日期：2025-06-03
> 原文作者：ClickHouse

---

## 核心要点

- 首届用户大会 Open House 在旧金山举办，同场宣布了 **Series C 融资**（3.5 亿美元）。
- ClickPipes 的 **Postgres CDC 连接器正式 GA**：每月已复制 100 TB 以上数据、服务数百家客户，同步速度提升 **10 倍**，延迟低至**数秒**，支持自动 schema 变更。
- 推出 **Lightweight Updates**：以"补丁"方式表示更新，不再重写整个 data part，基准测试显示性能提升**数个数量级**，将在 **ClickHouse Cloud（7 月中旬）与开源 25.7+** 提供。
- 发布 **ClickStack**——基于 ClickHouse 的开源可观测性栈，覆盖 logs / metrics / traces 三个支柱，内置 OpenTelemetry 与 HyperDX UI。
- **join 重写带来 TPC-H 上 20 倍加速**（SF=100，32 核 / 64 GB），已在 **ClickHouse 25.5** 可用；全局 join 重排内部测试最高 **45 倍**。
- Data Lake / Lakehouse 方向：支持 Iceberg v2 大部分特性、对接 Unity / AWS Glue / Polaris / Hive Metastore，路线图上有 **Distributed Cache** 与 **Stateless Workers** 两项大功能。

## 导读

这是 ClickHouse 首届用户大会 Open House 的产品公告汇总，按"实时分析 / 可观测性 / 数据仓库 / AI·ML"四条主线逐项复盘台上发布的内容。文章要回答的是：ClickHouse 在 2025 年年中把力气投在了哪里——答案是 Postgres 集成、更新语义、开箱即用的可观测性栈、湖仓互操作与 join 性能。对正在选型或已经在用 ClickHouse 的团队，这份清单可以直接当作"接下来半年该关注哪些能力"的路线图来读。

---

上周，我们举办了 Open House——ClickHouse 的第一届用户大会，地点在旧金山。这一天塞满了产品更新、demo、客户故事和技术深潜。但这还不是全部——我们还宣布了 [Series C 融资](https://clickhouse.com/blog/clickhouse-raises-350-million-series-c-to-power-analytics-for-ai-era)。

想了解各项公告的更多细节，或者想回看现场演讲视频，可以访问我们的 [Open House 活动页](https://clickhouse.com/openhouse)。

在这篇博客里，我们按要点梳理在 Open House 台上分享的产品公告。

![IMG_6370.jpg](https://cms.clickhouse-dev.com:1337/uploads/IMG_6370_28527e27d5.jpg)

## ClickHouse 用于实时分析

### ClickPipes 的 Postgres CDC 连接器

过去几年，各个行业的公司——从 GitLab 到 Cloudflare 到 Instacart——都浮现出同一个模式：把 Postgres 和 ClickHouse 搭配使用，来解决自己的数据难题。

在这种架构里，Postgres 充当事务负载的 system of record，而 ClickHouse 同时承担实时与历史分析。

![unnamed (12).png](https://cms.clickhouse-dev.com:1337/uploads/unnamed_12_d06dac44f0.png)

在 AI 时代，这个模式只会加速。LangChain、LangFuse、Vapi 等公司都在采用同样的 Postgres + ClickHouse 架构。

> 我们相信 Postgres + ClickHouse 正在成为现代企业的默认数据栈。

而且我们致力于让这个集成变得无缝。Postgres CDC 连接器就是第一个关键步骤。**在 Open House 上，我们很高兴宣布 ClickPipes 中的 Postgres CDC 连接器已在 ClickHouse Cloud 正式 GA**。只需点几下，你就能复制 Postgres 数据库，并在 ClickHouse Cloud 里解锁极速的实时分析。

这个连接器每月已在复制 100 TB 以上的数据、服务数百家客户——包括 Ashby、Seemplicity 和 AutoNation——它带来 **10 倍**更快的同步、低至数秒的延迟、自动的 schema 变更、完全安全的连接等等。

阅读关于 [Postgres CDC GA 公告](https://clickhouse.com/blog/postgres-cdc-connector-clickpipes-ga)的完整博客，并用我们的[快速上手指南](https://clickhouse.com/docs/integrations/clickpipes/postgres)亲自试一下。

### Lightweight Updates

即便对 OLAP 负载来说，数据的可变更性也越来越是一项关键需求。ClickHouse 已经支持更新和删除，但"传统"基于 mutation 的方式要求 ClickHouse 重写整个 data part——哪怕只是很小的改动——因此既耗费资源，又引入不可预测的延迟。

为了解决这些问题，我们很高兴推出一种新的"轻量"更新与删除方式——这个功能就叫 Lightweight Updates。它把更新表示为"补丁"，只包含发生变化的行和列，外加用于定位的系统列，从而避免重写整个 data part。这些补丁在 `SELECT` 查询期间被应用，并最终在后台合并进普通的 data part，让更新快得多，也降低了延迟的波动性。

我们的基准测试表明，这种新的 Lightweight Updates 把性能提升了数个数量级（取决于数据量、数据在 part 之间的分布等因素），而对 `SELECT` 查询性能只有名义上的影响。

> 💡 **译注**：为什么"重写整个 part"如此昂贵？ClickHouse 的 mutation 是异步的，一条 `ALTER TABLE ... UPDATE` 会把命中的每个 part 整体读出、改写、再写回，代价与 part 的大小成正比而不是与命中行数成正比——所以改一行和改一百万行的成本可能一样。Lightweight Updates 把"改"变成"追加一条补丁记录"，把写放大压到与变更量成正比；代价转移到读路径上：查询时要把补丁叠加到原数据上，这也是官方只说"对 SELECT 有名义影响"的原因。换句话说，这是拿读侧的一点开销换写侧的成数量级改善。

Lightweight Updates 将于 7 月中旬在 ClickHouse Cloud 提供，并在开源版 25.7+ 中提供，使频繁的更新和删除只需付出极小的性能代价。

想了解更多这类更新？在此订阅我们的[新闻邮件](https://discover.clickhouse.com/newsletter.html)和版本发布网络研讨会。

## ClickStack：面向可观测性的 ClickHouse

在 Open House 上，我们发布了 ClickStack——一个基于 ClickHouse 构建的全新开源可观测性栈。ClickStack 为日志、指标和链路追踪提供完整的开箱即用体验——动力来自 ClickHouse 的性能与效率，但被设计成一个完整、开放、可及、人人可用的可观测性栈。

![clickstack_simple.png](https://cms.clickhouse-dev.com:1337/uploads/clickstack_simple_6ae8ee85d0.png)

ClickStack 汇集了我们多年来用 ClickHouse 支撑大规模可观测性所积累的一切，打包成一个任何人都能用的方案。从对 wide events 和 JSON 的原生支持，到与 OpenTelemetry 和 HyperDX UI 的紧密集成，ClickStack 消除了过去那种运维开销与碎片化——那种让可观测性成为一堆妥协、需要为 logs、traces、metrics 每个支柱各配一个存储的局面。它快、可扩展、成本高效——是自底向上为高基数、高吞吐负载设计的。

ClickStack 不只一个技术栈，它是一份声明：世界级的可观测性工具不该只留给预算最深的团队或庞大的平台工程团队。凭借模块化设计、有主见的默认配置，以及对自定义 schema、类 Lucene 查询（以及原生 SQL）的完整支持，ClickStack 让各种规模的团队都能更快排障、用更少的钱存更多的数据，并在没有锁定的前提下拥有自己的遥测数据。ClickHouse 驱动的可观测性，终于人人可用。

想了解更多？阅读我们的[公告博客](https://clickhouse.com/blog/clickstack-a-high-performance-oss-observability-stack-on-clickhouse)，或用[上手指南](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started)试一试。

## ClickHouse 用于数据仓库

### ClickHouse、Data Lake 与 Lakehouse 架构

Open House 上分享的一批重要更新，围绕 ClickHouse 如何与 Data Lake 和 Lakehouse 架构集成。公告包括用户体验增强、性能改进、对 Iceberg 与 Delta Lake 更广的兼容性，以及路线图上的一系列强大新功能。

#### 用户体验

借助与 Unity、AWS Glue、Polaris 和 Hive Metastore 这类数据目录的集成，ClickHouse 在这类架构下变得越来越好用。用户可以直连 ClickHouse 查询 Iceberg、Delta Lake 和 Uniform 表。

此外，借助对 time travel 这类特性以及 `iceberg_history` 等系统函数的支持，用户可以在 ClickHouse 里原生利用 Iceberg 表的完整能力。

#### 性能改进

ClickHouse 的性能在三个关键方向上持续改进：

* 对 Iceberg 和 Delta Lake 表的**分区与裁剪（partitioning and pruning）**支持。
* **改进的缓存**，带来更好的缓存局部性，并扩展了元数据缓存。
* **基于统计信息的裁剪**，避免不必要的文件读取，降低查询延迟。

#### 与 Iceberg 和 Delta Lake 的兼容性

ClickHouse 现在支持 Iceberg v2 的大部分特性，并集成 Delta Kernel 以改善 Delta Lake 兼容性。这些增强确保在处理现代开放表格式时行为更一致、更健壮。

#### Data Lake 与 Lakehouse 集成的下一步

ClickHouse 正在积极推进两项大功能，以加强对 Data Lake 与 Lakehouse 环境的支持，包括：

##### Distributed Cache

这一新的缓存机制在所有计算节点之上提供统一的缓存层。它改善了：

* 缓存命中率
* 可扩展性（水平和垂直两个方向）
* 跨节点的一致性——新节点可以访问共享的、已预热好的缓存

你现在就可以在 ClickHouse Cloud 中[加入私有预览等候名单](https://clickhouse.com/cloud/distributed-cache-waitlist)来试用。想深入了解，可以看这篇博客：[为 S3 构建分布式缓存](https://clickhouse.com/blog/building-a-distributed-cache-for-s3)

#### Stateless Workers

Iceberg 和 Delta Lake 的关键优势之一是它们的无状态架构。为了与之呼应，我们引入了把查询执行卸载到临时计算节点的能力，采用全新的 **stateless workers** 设计。该设计使用**数据 shuffle**，把负载高效地分发到一组临时节点上。

*数据 shuffle 之前：*

![unnamed (13).png](https://cms.clickhouse-dev.com:1337/uploads/unnamed_13_9b28eeb3c5.png)

*数据 shuffle 之后：*

![unnamed (14).png](https://cms.clickhouse-dev.com:1337/uploads/unnamed_14_626186cd1e.png)

数据 shuffle 目前仍处于原型阶段，预计今年晚些时候可供用户测试。

这些功能和改进只是冰山一角。还有更多工作在让 ClickHouse 在你的 Data Lake 与 Lakehouse 负载上更具互操作性、更高效、更健壮。

想了解更多？[加入等候名单](https://clickhouse.com/cloud/data-lakehouse-waitlist)，获取 ClickHouse 的 lakehouse 能力。

### SQL Join 性能与相关子查询

在 Open House 上，我们还宣布了 join 的重大性能改进，为真实世界的分析负载带来显著提速。

这些增强现在已在 **ClickHouse 25.5** 中可用，未来版本还会有更多优化。

过去六个月里，我们重新设计了 ClickHouse join 实现的关键部分，在 TPC-H 基准（*）上带来 **20 倍**的性能提升。改进包括：

* 完全并行的 hash join，让 build 阶段和 probe 阶段都能跨多个 CPU 核运行。
* 根据表大小自动切换 build 侧与 probe 侧，优化 hash join 以获得更好的缓存效率。
* 更聪明的查询规划：更激进的谓词下推、更少的锁，以及在可能时直接消除 join。

而这只是开始。全局 join 重排（global join reordering）的实现正在路上，内部测试中显示出最高 **45 倍**的加速。

一篇详细的技术博客即将发布。在此之前，如果你想自己跑跑基准，可以先看我们的 [TPC-H 文档](https://clickhouse.com/docs/getting-started/example-datasets/tpch)。

（*）TPC-H 测试使用 scale factor 100，运行在 32 核、64 GB 主存的服务器上。

## ClickHouse 用于 AI/ML

ClickHouse 支撑完整的 AI/ML 生命周期，从数据探索到生产环境的模型服务。在探索与准备阶段，[clickhouse-local](https://clickhouse.com/docs/operations/utilities/clickhouse-local)、[chDB](https://clickhouse.com/chdb)（ClickHouse 的进程内嵌入式版本）或 ClickHouse 服务器本身，都能让开发者和数据科学家以交互方式高效处理不断增长的数据。无论是跑临时查询、清洗数据集，还是做特征工程，ClickHouse 都提供了一个快速、灵活的环境来做迭代式的数据工作。

![unnamed (15).png](https://cms.clickhouse-dev.com:1337/uploads/unnamed_15_6a95d4af9e.png)

当模型进入训练与推理阶段，ClickHouse 可以同时充当特征存储和向量存储，支持对结构化与非结构化数据的实时检索。例如，我们最近宣布新的向量相似度索引进入 beta，提供 HNSW 索引，支持 BFloat16（默认）和 int8 量化。

![unnamed (16).png](https://cms.clickhouse-dev.com:1337/uploads/unnamed_16_a557c8a8c1.png)

最后，借助用户自定义函数（UDF），用户可以用自定义逻辑扩展 ClickHouse，实现更高级的转换和针对具体模型的操作。这让 ClickHouse 可以直接接入 ML 管线——不只是作为分析的后端，而是作为 AI/ML 栈的一个组件。

### 面向 Agent 的分析

今年二月，我们提出了[面向 Agent 的分析（agent-facing analytics）](https://clickhouse.com/blog/agent-facing-analytics)：一类新的分析负载，服务对象不只是普通用户，还包括 AI agent。随着 copilot、聊天机器人和半自治系统带来的 agentic 负载越来越成为工作流的核心，它们需要及时、结构化地访问分析数据才能有效运转。最近的两项功能——ClickHouse Cloud 中的 "Ask AI" 和 ClickHouse Cloud 引入的远程 Model Context Protocol（MCP）服务器——正是朝这个方向迈出的步子。

#### ClickHouse Cloud 中的 Ask AI

"Ask AI" 功能是一种开箱即用的体验，让用户针对托管在自己 ClickHouse Cloud 服务里的数据触发复杂分析任务。用户不必写 SQL 或在仪表盘之间穿梭，可以用自然语言描述自己在找什么。助手会以生成的查询、可视化或摘要作答，并且能引入当前打开的标签页、已保存的查询、schema 细节和仪表盘等上下文来提升准确性。它被设计成一个嵌入式助手，帮助用户更快地从问题走到洞察，从 prompt 走到可用的仪表盘或 API。

![ask_ai (1).gif](https://cms.clickhouse-dev.com:1337/uploads/ask_ai_1_30e3816c96.gif)

#### 远程 MCP 服务器集成

不过，并非所有用户都通过 Cloud 控制台与 ClickHouse 交互。例如，许多开发者直接在自己的 IDE 里工作，或通过自定义环境连接数据库，也有不少人主要依赖 Claude 这类通用 AI 助手做探索。这些用户，以及代表他们行动的 agentic 负载，需要一种无需复杂配置或自定义基础设施就能安全访问和查询 ClickHouse Cloud 的方式。

ClickHouse Cloud 新的远程 MCP 服务器能力正是为此：它暴露一个标准接口，供外部 agent 获取分析上下文。MCP（Model Context Protocol）是供由 LLM 驱动的 AI 应用进行结构化数据访问的标准。通过这个集成，外部 agent 可以列出数据库和表、查看 schema，并执行有范围限制的只读 `SELECT` 查询。认证通过 OAuth 处理，服务器在 ClickHouse Cloud 上完全托管，无需任何配置或维护。

这让 agentic 工具更容易接入 ClickHouse 并取到需要的数据，无论是用于分析、摘要、代码生成还是数据探索。

![mcp_cursor.gif](https://cms.clickhouse-dev.com:1337/uploads/mcp_cursor_f91238167a.gif)

注意，这些功能将以私有预览的形式逐步推出，并会随着早期使用者的反馈持续演进。你可以在 [clickhouse.ai](https://clickhouse.ai) 加入等候名单，了解更多并申请访问。

## 结语

Open House 是 ClickHouse 的一个重要里程碑，我们感谢所有演讲者——包括来自 Weights & Biases、Open AI、Exabeam、Sierra、Tesla、Anthropic 和 Lyft 的工程师带来的精彩客户故事——以及让这场活动如此成功的参会者。

如果你错过了活动，或者想重温各场演讲，我们会在接下来几周把全部演讲与 demo 的录像发布到 [YouTube 频道](https://www.youtube.com/c/clickhousedb)——你也可以在 Open House [活动页](https://clickhouse.com/openhouse)找到所有公告的详细信息。活动的实时报道见我们的 [X 帖子串](https://x.com/ClickHouseDB/status/1928124914311053680)。

准备好亲自体验这些进展了吗？ClickHouse Cloud 是上手的最佳方式。[立即注册](https://auth.clickhouse.cloud/u/signup/identifier?state=hKFo2SA4REFUUGhYTTFYVEt2MW5LaXV1bmdiajZ5WVkwTXJIVaFur3VuaXZlcnNhbC1sb2dpbqN0aWTZIGFYaHI5bGJUb2NRWVU5eGRfR2xBNXBKbFpIMk5McFVvo2NpZNkgSVBwSDRSTkQwcU5YSFZheWVwZmZnc0dwYlhRbUZpa3I)，并获得 300 美元免费试用额度。

## 总结

- **本次大会的主线是"把 ClickHouse 从分析引擎扩成数据平台"**：向上补可观测性（ClickStack）、AI/ML（向量索引、UDF、MCP），向外补生态（Postgres CDC、Iceberg/Delta Lake）。
- **Postgres CDC GA 是最具落地价值的一条**：每月 100 TB+ 的实际复制量说明它不是演示品，10 倍同步速度和数秒延迟让"Postgres 做 OLTP、ClickHouse 做 OLAP"成为可运维的默认组合。
- **Lightweight Updates 改变的是更新语义的成本结构**：补丁只含变更行列、在 `SELECT` 时应用、后台合并，因此快照式的更新不再等于"重写整个 part"；代价是读路径上多了一次补丁应用。
- **join 的 20 倍（TPC-H SF=100）来自工程重写而非单点技巧**：并行化 build/probe、按表大小自动换边、更激进的谓词下推与 join 消除，且已在 25.5 可用；45 倍的全局 join 重排尚在路上。
- **湖仓部分要区分"已可用"和"路线图"**：Iceberg v2 支持、目录集成、分区裁剪与统计裁剪是当下就能用的；Distributed Cache 和 Stateless Workers 还在预览/原型阶段。
- 一句话：这是一份按能力域组织的中期路线图，读它的正确方式是先挑出与自己负载相关的一两项，再去看对应的专题博客。

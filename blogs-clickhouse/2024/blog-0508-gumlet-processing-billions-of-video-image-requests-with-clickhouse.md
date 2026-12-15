# ClickHouse Cloud：Gumlet 每天处理数十亿视频与图片请求的关键

> 原文标题：ClickHouse Cloud: Gumlet's key to processing billions of video and image requests daily
> 原文链接：https://clickhouse.com/blog/gumlet-processing-billions-of-video-image-requests-with-clickhouse
> 发布日期：2024-12-18
> 原文作者：ClickHouse

---

## 核心要点

- Gumlet 每天处理 **20 亿+** 视频与图片请求、服务 **1 亿+** 日活用户，迁移前分析数据已达 **9000 亿行**。
- 离开 BigQuery 的三个原因：按摄取与按查询计费的成本失控、**100 个并发查询上限**导致客户请求排队失败、按逻辑大小计费的存储成本（一个 `200 OK` 状态码记 32 字节）。
- 迁移后成本可预测——计算费用固定、只有存储随用量变化；公司只有 **12 名工程师**、没有 SRE/DevOps 团队，因此托管服务是硬需求。
- 摄取侧改用 Golang 服务做自定义管线，按 ClickHouse 偏好**每次写入 20,000 行**批量插入；S3 上的 CDN 与内部服务日志通过 S3 集成直接导入，省掉复杂 ETL。
- 查询侧用[物化视图](https://clickhouse.com/docs/en/materialized-view)预聚合播放与重缓冲指标；并发不再受限，一次跑 **500 条查询**也能在 2–3 秒内返回。
- 踩过的坑：BI 工具要从 Google Data Studio 换到 Metabase；主键**改不了、只能删表重建**；`DateTime64` 改为 `DateTime` 换取大库上的性能。

## 导读

这是一篇客户案例，但技术细节比一般的案例文厚：Gumlet 的 CEO 把「为什么离开 BigQuery、为什么选 ClickHouse Cloud、架构怎么重画、哪些地方踩了坑」讲得相当具体。文章的价值在于对照——同一套视频分析负载，在按查询计费的数仓和按计算实例计费的 ClickHouse 上，成本结构与并发能力完全不同。读者能从中拿到三样东西：一份选型判据（可扩展存储、固定计算成本、好文档、免运维），一张重画后的摄取管线草图，以及一份「迁移后才知道」的注意事项清单。

---

> 视频：[Gumlet 在 ClickHouse meetup 上的分享](https://www.youtube.com/watch?v=EU66rE1wOzM)

## 引言

每天，[Gumlet](https://www.gumlet.com/)——一站式媒体托管与流媒体解决方案——要为印度最大的新闻机构、电商公司和社交媒体平台处理超过 **20 亿**次视频与图片请求。该平台每天服务超过 **1 亿**用户，其构建目标就是流畅、可靠、以闪电速度交付内容。

但快速交付只是故事的一半。Gumlet 还会跟踪播放时长、重缓冲率、带宽用量等多种指标，帮客户微调性能、留住用户。与简单的 Web 流量指标不同，视频分析有其独特的复杂性：它需要实时捕获并处理时序数据，才能反映暂停、快进、缓冲这类行为。随着 Gumlet 规模扩大，在 **9000 亿行**数据上管理洞察变得越来越贵、越来越复杂。

在 [2024 年 9 月班加罗尔的 ClickHouse meetup](https://clickhouse.com/videos/tracking-1-billions-video-views-using-clickhouse)上，Gumlet 联合创始人兼 CEO Aditya Patadia 分享了迁移到 [ClickHouse Cloud](https://clickhouse.com/cloud) 如何帮团队克服这些挑战，并改造其分析管线以支撑未来增长。

## BigQuery 的挑战

最初，Aditya 和团队依赖 BigQuery 管理分析。通过与 CDN 服务商 Fastly 的直接集成，公司无需任何额外工具就能摄取和查询数据。然而，当 Gumlet 的业务扩展到每天数十亿行时，系统开始出现裂缝。

Aditya 说，最紧迫的问题是成本失控。BigQuery 的定价模型基于摄取量和按查询收费，变得昂贵到难以承受。「BigQuery 在实时同步数据时有摄取成本，而每一次查询都会增加开销」，Aditya 解释道。「任何用过 BigQuery 的人都知道，取决于你发出的查询类型和数据量，这些成本累积得有多快。」

另一个问题是 BigQuery 对 **100 个并发查询**的限制，这给 Gumlet 的客户造成了瓶颈。「如果我们的客户需要发出超过这个数量的分析 API 请求，它们就会失败或进入队列」，Aditya 说。「我们本可以切换到 BigQuery 的专用套餐，但那会带来它自己的一堆问题。」

存储成本又增加了一层复杂性。BigQuery 按逻辑存储计费，也就是按数据的理论大小而非物理占用来收费，这意味着 Gumlet 要为每个数据点的完整大小付费，即使数据很小或高度重复。例如，一个简单的 HTTP 状态码「200 OK」表示请求成功，会被按 32 字节计费。「当你要存储数十亿条这样的记录时，成本很快就会失控」，Aditya 说。

## 更好的数据方案

意识到 BigQuery 的局限后，Aditya 和团队开始评估能更好满足数据需求的替代方案。他们的标准很直白：可扩展的存储、固定的计算成本、出色的文档，最好还免运维。「我们是一支相对精简的远程团队，只有 12 名工程师，没有 SRE 或 DevOps 团队」，Aditya 说。「我们想要一个拿来就能飞、完全不用我们管的东西。」

他们看了几个选项，包括 Athena、Redshift、Snowflake 和 ClickHouse。Athena 因查询速度慢被早早排除；Redshift 性能更好，但存储与计算成本更高；而 Snowflake「极其昂贵」的定价，对 Gumlet 的规模来说根本不予考虑。「我们对 Snowflake 做了一点测试，但以我们的数据量级，价格高到没法继续探索」，Aditya 说。

最终，ClickHouse 成为最贴合 Gumlet 需求的选择。它提供可扩展存储、可预测的成本和出色的性能。此外，它的文档让 Aditya 和团队容易上手，没有陡峭的学习曲线。

在评估了开源版与托管版之后，他们选择了 [ClickHouse Cloud](https://clickhouse.com/cloud)。「ClickHouse Cloud 刚发布时，我们就是早期客户之一」，Aditya 说。「它是自助式的，很容易搭建。我们就这么用了下去，再没回头。」

## Gumlet 的新数据架构

迁移到 ClickHouse 并不只是把 A 数据库换成 B 数据库。它要求 Aditya 和团队重新思考整条数据管线。

第一步是重新设计摄取流程。此前，Gumlet 依赖 CDN 服务商 Fastly 把数据直接推入 BigQuery。转向 ClickHouse 后，他们用基于 Golang 的服务实现了自定义摄取管线，先把数据处理并攒批，再写入数据库。ClickHouse 最适合[大批量插入](https://clickhouse.com/docs/en/optimize/bulk-inserts)，因此他们优化管线以**每次写入 20,000 行**。「这让我们在保持插入频率足够高、能满足实时分析的同时，拿到最好的性能」，Aditya 说。

![Blog_Gumlet_202411_FNL.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Gumlet_202411_FNL_eb416eade7.png)

*Gumlet 新的基于 ClickHouse 的分析管线*

他们还利用 ClickHouse 的内置集成来简化工作流的其他部分。例如，存放在 AWS S3 上的 CDN 与内部服务日志，可以通过 [S3 导入功能](https://clickhouse.com/docs/en/integrations/s3)直接摄取进 ClickHouse。这消除了对复杂 ETL 管线的需求，也让分析数十亿行日志数据变得更容易。

查询性能是另一个重点。团队用 ClickHouse 的[物化视图](https://clickhouse.com/docs/en/materialized-view)为常见分析请求预聚合数据，例如播放指标和重缓冲率。正如 Aditya 所解释的，物化视图让他们能预先算好结果，在不增加延迟的前提下支撑实时仪表盘。

> 💡 **译注**：物化视图在这里的作用不只是「快」，而是把成本从「查询次数」挪到了「写入次数」。Gumlet 的播放与重缓冲指标会被成千上万个客户仪表盘反复查询，如果每次都现场聚合，成本与查询量成正比；物化视图在插入时就把聚合做完，于是查询退化成一次小范围扫描。这与 BigQuery 的按查询计费正好相反——后者在查询越多时账单越高，而前者无论被查多少次，增量成本都接近于零。

## ClickHouse 带来的收益

对 Aditya 和 Gumlet 团队来说，迁移到 ClickHouse 带来了从成本到性能、可扩展性的一系列大幅改善。

其中最重要的收获之一是成本可预测性。与 BigQuery 可变的按查询定价模型不同，ClickHouse Cloud 提供固定的计算成本，只有存储成本随使用量变化。「我们每个月都知道计算部分要被收多少钱，这非常重要，因为贵的是计算，不是存储」，Aditya 说。

另一个重要收益是摄取速度的提升。通过高效地处理批量插入并利用 ClickHouse 的 S3 集成，他们消除了对复杂 ETL 流程的需求。「迁到 ClickHouse 之后，我们就把所有东西都扔给它，它能在两分钟内全部处理完」，Aditya 说。

Aditya 还强调了切换新系统后快速的响应时间，对并发查询数量没有任何限制。「我们可以一口气跑 500 条查询，它处理得非常快——两三秒，不是几分钟」，他说。「这是世界上最快的数据库。这一点无可争辩。」

最后，作为托管服务，ClickHouse Cloud 简化了 Gumlet 的运维，帮他们把扩缩容、复制、备份等工作外包出去。这释放出宝贵的工程资源，让团队能完全专注于改进产品。

## 经验教训

尽管 Gumlet 迁到 ClickHouse 是成功的，但和任何重大变更一样，也带来了一些经验，Aditya 分享给了所有考虑迁移到 ClickHouse 的人。

其中一条是需要调整工具与工作流以适配新系统。例如，Gumlet 决定改用 Metabase 满足其商业智能（BI）需求，因为 ClickHouse 对他们原先的 BI 工具 Google Data Studio 没有原生支持。同样，目前并非所有 ETL 工具都支持 ClickHouse，团队不得不选择与其数据处理需求兼容的替代品。

这次迁移还凸显了 schema 设计的重要性。「ClickHouse 需要前期仔细规划，尤其是主键」，Aditya 说。「之后改主键意味着删表重建，所以第一次就要做对。」他还强调了 [LowCardinality](https://clickhouse.com/docs/en/sql-reference/data-types/lowcardinality) 和 [Delta 压缩](https://clickhouse.com/docs/en/data-compression/compression-in-clickhouse#choosing-the-right-column-compression-codec)等 ClickHouse 特性的价值——它们能提升查询性能、降低存储成本。

最后，团队还识别出一些技术层面的考量，例如为了在大数据库上获得更好性能，把 `DateTime64` 换成标准的 `DateTime`。这些调整需要一些前期投入，但它们促成了一条更高效、更具成本效益的数据管线。

## 不受限制的视频分析

Gumlet 走向 ClickHouse 的旅程是变革性的，它帮助公司扩展了分析能力，同时保持了成本效率、可预测性与性能。

通过重新构想数据架构并利用 ClickHouse Cloud 的进阶特性，Aditya 和团队构建出一条能每天处理数十亿行数据的管线。从更快的摄取到闪电般的查询响应，这次迁移意味着 Gumlet 能交付可落地的实时洞察，帮助客户优化性能。

有了 ClickHouse 为其分析提供动力，Gumlet 拥有了持续增长所需的灵活性与性能，同时忠于其使命：为印度各地的客户提供最快、最可靠的视频托管与流媒体服务。

想进一步了解 ClickHouse 并探索它如何改造你公司的数据运营，[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/blog/clickhouse-cloud-generally-available)。

---

## 总结

- **计费模型比性能数字更能决定一个团队的去留。** Gumlet 的痛点不是 BigQuery 算得慢，而是按摄取 + 按查询 + 按逻辑存储的三重计费在数十亿行规模上失控；ClickHouse Cloud 的「固定计算 + 按量存储」让每月账单可预测，这对预算敏感的小团队是关键。
- **并发上限会直接变成产品缺陷。** BigQuery 的 100 并发查询限制被 Gumlet 的客户感知为「请求失败或排队」；迁移后他们一次跑 500 条查询也能在 2–3 秒内返回，这属于竞品能力的结构性差异。
- **摄取侧必须按 ClickHouse 的偏好重写。** 不要沿用「CDN 直接推数仓」的路径：改为 Golang 服务攒批、每次写 20,000 行，把 S3 上的日志用 S3 集成直接导入，用物化视图把聚合成本从读侧挪到写侧。
- **主键要一次做对。** ClickHouse 不支持原地改主键，改主键 = 删表重建。规划 schema 时就该把 `LowCardinality`、Delta 压缩、`DateTime`（而非 `DateTime64`）这些选择一并定下来。
- **工具链会有缺口。** BI 与 ETL 生态对 ClickHouse 的支持不如对 BigQuery 完整，迁移前应先确认现有工具是否可用，或准备好替代品（本例中 BI 从 Google Data Studio 换到 Metabase）。

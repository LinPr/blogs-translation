# Respan 如何用 ClickHouse Cloud 扛住每天 5000 万事件的 LLM 可观测性

> 原文标题：How Respan is scaling LLM observability with ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/respan-ai-llm-observability
> 发布日期：2026-04-06

---

## 核心要点

- Respan（原 Keywords AI）每天处理约 **5000 万个事件**，为自家 AI gateway 提供高吞吐的 LLM 可观测性。
- 流量从每天几百个请求涨到**约每天 3000 万请求**（接近每月 10 亿）；除实时 LLM 调用外，被缓存的请求也会生产可观测数据。
- Postgres 在 **50–100 写/秒**这个区间开始出现事务争用，迁移到 ClickHouse Cloud 后解决了摄取与分析两层的问题。
- 日志表只存会被查询或聚合的字段，prompt 输入与模型输出在入库前**主动截断**——用小行宽换取高摄取率。
- 增量物化视图先把原始日志按分钟窗口、按组织聚合，再级联成小时级汇总；与用户元数据相关的那一层改用**可刷新物化视图**，演示里每 10 分钟刷新一次。
- trace 写入不要求顺序，父子关系在查询时解析；聚合刻意避开 `FINAL`，改用 `argMax` 取最新值，避免查询期的大范围重算与合并。

## 导读

这是一篇客户案例，但它把「为什么换引擎」讲得比大多数案例更具体：Respan 的后端最初就是 Django + Postgres、一个请求一行地记日志，在每秒几十个事件时完全够用，可一旦爬到 50–100 写/秒，事务就开始互相排队，问题从「慢」变成「堆积」。文章随后拆解了迁移后的三处设计取舍——schema 只留会被查的列、按分钟到小时的物化视图级联、以及把实时指标和用户元数据分层。读完你能拿到一套可直接对照的模板：当一个写多读多的事件表开始逼停 OLTP 数据库时，列式引擎要配什么样的数据模型才真的跑得起来。

---

## 摘要

- Respan 用 ClickHouse Cloud 支撑每天 5000 万事件的高吞吐 LLM 可观测性。
- 在 50–100 写/秒把 Postgres 用到极限之后，团队把摄取与分析都迁到了 ClickHouse Cloud。
- 增量物化视图与 trace 聚合让仪表盘在数据量涨到数十亿行时依然保持快速。

[Respan](https://www.respan.ai/)（原 Keywords AI）正在构建一个内建可观测性的 AI gateway。这个平台面向跑在生产环境中的 LLM 应用，在多个模型与供应商之间路由请求，同时让团队看清性能、评测（evaluations）与 prompt 管理。

作为 YC W24 批次的一员，这家公司凭借数千名开发者迅速起量，流量从每天几百个请求涨到每天约 3000 万个请求，也就是接近每月 10 亿个请求。除了实时的 LLM 调用，被缓存的请求同样会产生可观测数据，把整体事件量推得更高。

如今 Respan 每天处理约 5000 万个事件。在这个量级上，活动是持续不断的。「就在我们说话这会儿，就有成千上万个事件流过我们的管道，」联合创始人兼 CTO Raymond Huang 在 [2025 年 12 月旧金山的一场 meetup](https://clickhouse.com/videos/meetupsf_dec_20251) 上说。

在那场 meetup 上，Raymond 用一次现场 demo 演示了 Respan 的后端如何从一个简单的、基于 Postgres 的架构演进到 [ClickHouse Cloud](https://clickhouse.com/cloud)——后者如今支撑着高吞吐摄取、快速分析，以及生产级的 LLM 可观测性。

## 从 Postgres 到 ClickHouse

Respan 是一支精简的团队，带着十足的创业公司气质。「我们动作快，build 也快，」Raymond 说。早期这个平台的后端确实反映了这种草莽心态：一个跑在 Postgres 上的 Django 应用，请求一到就记一条日志。「一个请求进来，写进 Postgres，我们就把它存下来，」Raymond 解释说。「就这么简单。」

在低流量下，这个做法是成立的。系统毫无压力地处理每秒几十个事件，心智模型也容易推理。但当工作负载爬进 50 到 100 请求/秒的区间，事务开始互相争抢。

Postgres 的表现完全正常：它把工作串行化以保证正确性；但在持续的写入压力下，每个 insert 都必须完成自己的事务并记入 write-ahead log（预写日志），后续写入才能继续。用 Raymond 的话说：「东西开始堆积，然后很快就失控了。」

> 💡 **译注**：这里的瓶颈不是 CPU 也不是磁盘不够快，而是 OLTP 数据库的**事务契约**。每一条 INSERT 都要在 WAL 上 fsync 一次才能返回，写入路径因此被串行化；行数一多，B-tree 索引的随机更新又会互相锁住。可观测性数据恰恰是「只追加、不更新、按时间范围整段读」的形态，天生不需要这套契约，却被迫付了它的代价——这正是列式引擎能一把拆掉的那堵墙。

Postgres 的事务模型与规模化实时可观测性的需求之间存在明显的错配。在现有配置上再榨也榨不出什么了，于是团队决定去找更好的方案。他们在 ClickHouse Cloud 上找到了。

「我们决定迁到 ClickHouse，」Raymond 说。「这带来了显著改善。以前扛不住的规模，现在轻松扛住。」

## 为持续摄取设计日志表

开始迁移时，团队把重点放在把 schema 设计对。他们知道 ClickHouse 能扛住这个写入量，但前提是数据模型配得上。

日志被设计得紧凑且结构化，只存那些真正会被查询或聚合的字段。指标与元数据——延迟、吞吐、路由耗时、成本——都写成针对分析型负载优化的强类型列。

更大的文本字段，比如 prompt 输入和模型输出，在入库前被刻意截断。目标不是保存完整对话记录，而是在不让行宽无节制膨胀的前提下，保留足够调试与分析用的上下文。

「我们不在 ClickHouse 里存大数据，因为内存效率很重要，」Raymond 说。「我们只存最少的信息，这样每条消息都能保持很小，摄取速率才能尽可能高。」

---

## Get started today

想看看 ClickHouse 在你自己的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[Sign up](https://console.clickhouse.cloud/signUp?loc=blog-cta-329-get-started-today-sign-up&utm_blogctaid=329)

---

## 用物化视图构建快速分析

大规模摄取只有在分析层跟得上时才有意义。Respan 的客户期待仪表盘能快速加载，并且能无延迟地支持常见的数据切片。为了做到这点，团队重度依赖[增量物化视图](https://clickhouse.com/docs/materialized-view/incremental-materialized-view)。

原始日志首先被聚合成分钟级窗口，按组织分区，然后级联成小时级汇总。每张物化视图面向一个特定维度——组织与 API key、客户标识、环境、部署或模型——这样仪表盘查询的是预聚合数据，而不是扫描原始日志。

「这样一来，我们不必重新计算所有聚合，」Raymond 说。「这给我们省下大量查询算力。」

通过提早聚合、限制重复计算，团队让查询成本保持可预测，并在数据集增长时避免全表扫描。「有了这层拆分，我们能轻松取到数据，并且拿到最优性能，」Raymond 补充说。

## 把实时指标和用户元数据分开

并不是每个查询都需要实时。有些仪表盘需要把聚合指标与用户级元数据——客户 ID、姓名、邮箱地址——一起排序和 join。按每一个元数据列做 GROUP BY 会让查询更重、更贵，尤其是在行数不断增长的时候。

于是团队对这一层分析改用[可刷新物化视图（refreshable materialized views）](https://clickhouse.com/docs/materialized-view/refreshable-materialized-view)。这些视图聚合必要的字段，并按固定节奏刷新——在 Raymond 的 demo 里是每 10 分钟一次——而不是每次 insert 都更新。

「用户数据不必是实时的，」Raymond 解释说。把高频指标和略有延迟的元数据分开之后，系统就避开了很宽的 [GROUP BY](https://clickhouse.com/docs/sql-reference/statements/select/group-by) 子句，join 也保持高效。

所有数据都写进按时间分区的 [MergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree) 表，因此查询可以在 join 之前就激进地过滤。结果是：即使要把行为指标和用户属性组合起来，仪表盘依然快速且可排序。

## 不需要昂贵对齐的 trace

要理解复杂的 LLM 工作流，光有日志是不够的。Respan 同样支持 tracing，用来展示单个请求如何在系统中穿行。每条 trace 由若干 span 组成，而这些 span 在分布式环境中可能乱序到达。

系统不去强制摄取顺序，而是把关系直接编码进数据里。span 引用自己的 parent，这些关系在查询时被解析。「只要它们最终在数据库里彼此遇见，一切都可以是异步的，」Raymond 说。通过在写入时不做协调，整条管道保持完全异步。

构建 trace 聚合时，团队同样刻意。他们避免使用 [FINAL](https://clickhouse.com/docs/sql-reference/statements/select/from#final-modifier) 修饰符——它可能迫使 ClickHouse 在查询时重算并合并表中很大一部分数据。取而代之，span 数量、token 用量、成本、错误率这些 trace 指标都用聚合函数算出。像 [argMax](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/argmax) 这样的函数让系统能选出最新的时点值，而不触发昂贵的全表处理。结果是：随着 span 量增长，trace 分析依然可预测、内存友好。

## 一个在规模化时更好运维的系统

随着 Respan 的系统扩张，运维上的简洁性变得越来越重要。Raymond 说，ClickHouse 最大的优势之一就是其[索引模型](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes)的简洁，这减少了工程师日常要操心的事情。

「这让我能很快地排序，而不用去担心索引树结构，」他说。「我只需要关心分区对不对、查询的数据能不能装进内存。装不下，我就扩实例——就这么简单。」

这种可预测性也延伸到日志搜索这样的日常操作。即便不依赖高级全文检索能力，朴素的字符串查询也能在亚秒级扫描数千万行。正如 Raymond 所说：「这相当惊人。」

如今，ClickHouse 支撑着 Respan 可观测性栈从摄取到面向客户的分析的全部环节。最重要的是，它提供了一个随产品一起扩展的稳固基础，不必随着用量增长而不断改架构。

「大大感谢 ClickHouse 团队，」Raymond 说。「我们做出了 LLM 可观测性领域最好的产品之一——没有 ClickHouse 的支持，这不可能实现。」

## 总结

- **触发迁移的是「排队」，不是「变慢」**：Postgres 在 50–100 写/秒开始事务争用，每笔 insert 都要等 WAL 落盘，问题因此从延迟恶化成堆积；这类只追加的事件流一旦到了这个拐点，调参和竖向扩容都救不回来。
- **换引擎必须同时换数据模型**：Respan 的收益有一半来自 schema——只保留会被查询或聚合的列、把 prompt 与输出截断入库。行宽变小直接换成更高的摄取速率和更好的内存效率。
- **两层聚合各有分工**：分钟级 + 组织分区再级联小时汇总的增量物化视图，负责高频指标；需要和客户姓名、邮箱之类元数据 join 的视图改用可刷新物化视图（演示里 10 分钟一次），用「可接受的延迟」换掉宽 GROUP BY 的开销。
- **trace 用「最终相遇」替代写入期协调**：span 只记 parent 引用，关系查询时解析，管道保持全异步；代价是任何依赖顺序的语义都要在查询侧用聚合函数表达。
- **避开 `FINAL` 是个可迁移的习惯**：用 `argMax` 之类聚合函数取最新值，比查询期合并整表更省内存、更可预测——数据量越大，这个差别越明显。

# 查询快 98%、云成本降 50%：Verihubs 从 Postgres 迁到 ClickHouse 的历程

> 原文标题：98% faster queries, 50% lower cloud costs: Verihubs’ journey from Postgres to ClickHouse
> 原文链接：https://clickhouse.com/blog/verihubs-data-warehouse
> 发布日期：2026-07-06
> 原文作者：ClickHouse

---

## 核心要点

- 印尼 AI 身份基础设施公司 Verihubs 把数据仓库从 Postgres 重建到 ClickHouse，支撑流量分析、对账、性能报表与开票。
- 用 Kafka + Kafka Connect + Debezium 做流式接入，配合 ClickHouse 的 MergeTree / ReplacingMergeTree，替掉了每天早上的 Postgres 批量抽取。
- 迁移后查询最快提升 **98%**：原本要 **20–30 分钟**的查询现在 **2–3 秒**完成，即使扫描 **1800 万行**也是如此。
- 云基础设施成本最多降低 **50%**，同时把「看数」从每日批处理变成实时 OLAP 交互。
- 整场改造在约 **6 个月**内完成，规模背景是每月约 **5000 万次 API 调用**。
- 四条经验：schema 与排序键的设计是核心、表引擎选型是长期承诺、mutation 是渐进的（不是即时生效）、物化视图不会自动回填。

## 导读

这是一篇客户案例，讲的是 Verihubs——一家给印尼大银行、fintech 和数字应用提供人脸识别、deepfake 检测、eKYC 和 WhatsApp OTP 的 AI 公司——如何把跑在 Postgres 上的数据仓库换成 ClickHouse。它的价值不在于「又一家公司变快了」，而在于把 Postgres 做 OLAP 的具体病理讲清楚了：每天固定窗口批量抽数、上游回调晚到 20 天、回填时把 OLTP 库拖垮。文章后半段的四条踩坑经验（尤其是「物化视图不会自动回填」和「mutation 是渐进的」）对任何准备从 Postgres 迁到 ClickHouse 的团队都直接可用。读完你能拿到一套可复用的接入架构与迁移检查清单。

---

[Verihubs](https://verihubs.com/en/) 是一家 AI 公司，做人脸识别、deepfake 检测、活体检测、eKYC 流程和 WhatsApp OTP 这类身份基础设施，客户包括印尼最大的几家银行、fintech 和数字应用。

「我们管理的数据重要且敏感，」软件工程负责人 Ray Antonius 说。公司规模也不小：「我们每天处理大量交易——所有服务加起来每月大约 5000 万次 API 调用。」

这些 API 调用背后是一个数据仓库，它帮 Verihubs 看清流量、核对用量、衡量客户表现并生成发票。仓库本身不存敏感数据，但仍必须准确、快速、可靠——尤其是在财务和运营要关账或排查差异的时候。

在[我们 2025 年 12 月的雅加达 meetup](https://clickhouse.com/videos/jakarta-meetup-verihubs-09dec25)上，Ray 分享了 Verihubs 如何围绕 ClickHouse 重建整个数仓栈。团队用了大约六个月，从一套重度依赖批处理的 Postgres 架构，搬到更快、更便宜、实时的 OLAP 架构。

<iframe width="768" height="432" src="https://www.youtube.com/embed/Kl5mZASUzcQ" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe>

## Postgres 的痛

Ray 在 2022 年加入 Verihubs 时，接手的是围绕 Postgres 搭起来的数据仓库流水线。一个跑在 Docker 里的服务连到数据库，Airflow 每天早上去抽一批数据。数据被加载进仓库，需要时再用额外的 Airflow 作业做加工，最后通过 Metabase 展示出来。

![Verihub Diagram_2.png](https://clickhouse.com/uploads/Verihub_Diagram_2_881d1a0d7e.png)

*Verihubs 的旧架构：每天从 Postgres 批量抽取数据进数据仓库。*

「主要问题是，」Ray 说，「几乎*所有东西*都有问题。」

第一个瓶颈在于选择：在 Postgres 上跑分析，而且是通过反复从 OLTP 系统批量抽数的方式来做。用 Ray 的话说：「Postgres 一开始很快，但到某个点就变得非常慢。」单个服务处理数据可能要两到六小时。「有时候进程会超时、失败、需要重跑，财务团队就一直在后面追我们，」他补充道。

更糟的是，数据并不总能落在流水线假设的时间窗口内。Verihubs 的供应商会发回调，告知一条短信或 WhatsApp 消息是送达了还是失败了。「有时候数据过了 20 天才到，而它本该在 24 小时内可用，」Ray 解释。「还有些时候，我们已经抽完数据、开完发票、处理完毕，结果发现数据是错的，得替换掉。这又要花更多时间。」

回填能修正记录，但也会把 Postgres 拖垮。「因为 Postgres 在回填期间的工作方式，查询会变得极慢，」Ray 说。结果是团队一直收到同样的来自业务方的问题：*我什么时候能拿到最新数据？这个数字为什么看起来不一样？这个查询为什么这么慢？*

## 基于 ClickHouse 的新架构

Ray 和团队给新架构定了三个目标：速度、成本、用户体验。他们围绕 ClickHouse 重建了数仓，把设计拆成两个阶段：接入（ingestion）与后处理（post-processing）。

![](https://clickhouse.com/uploads/Verihub_Diagram_1_2b8f79e8b1.png)

*Verihubs 的新架构：拆成实时数据接入与 ClickHouse 内的后处理。*

## 数据接入

在接入侧，最大的转变是从每日拉取改成流式。「我们现在是实时接入数据，」Ray 说。不再是每天早上从 OLTP 抽取，Verihubs 改为把数据推给 Kafka，用 Kafka Connect 做流式传输，并在行需要后续更新时用 Debezium 做变更数据捕获（CDC）。

Ray 提到 ClickHouse 通过 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 提供了更简单的 Kafka 集成，但 Verihubs 还没采用。Kafka 还给了他们旧系统没有的东西：内建的重试机制。与其直写 ClickHouse 再处理超时和写入失败，他们用 Kafka 做缓冲，让接入能优雅恢复。

接下来，Verihubs 按数据的更新模式把数据路由到 ClickHouse。只追加（append-only）的交易日志进入为快速插入和分析扫描优化的 [MergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree) 表。通过 CDC 捕获的可更新数据集进入 [ReplacingMergeTree](https://clickhouse.com/docs/guides/replacing-merge-tree) 表，让仓库能随时间对修正过的行做对账，而不必把整条流水线退回批处理模式。

> 💡 **译注**：这里的关键设计是「按更新模式分表」，而不是把所有数据塞进一种引擎。MergeTree 按 ORDER BY 排序存储，插入是顺序追加、极快，但改一行要重写整个 part，所以只适合 append-only 数据；ReplacingMergeTree 则给每行带上版本（通常是 `ver` 列），后台 merge 时保留版本最大的那行，从而在没有 UPDATE 语义的前提下实现「最终一致的行级更正」。把「日志」和「状态」分开落表，正是流式数仓最常见也最容易做错的一步：一旦把需要频繁更正的数据放进普通 MergeTree，就只能靠 mutation 去改，而 mutation 是异步的，对账场景下会出现「已通知财务、但数字还没变」的尴尬（见后文 Ray 的第 3 条经验）。

## 数据后处理

数据进入 ClickHouse 之后，后处理变成两部分：库内加工，以及针对最复杂逻辑的外部编排。团队用[物化视图](https://clickhouse.com/docs/materialized-views)把高流量表预聚合成日级、月级汇总，用[projection](https://clickhouse.com/docs/sql-reference/statements/alter/projection)加速业务方查询——而且不需要改动他们已经在查的表。

当转换逻辑变得过于复杂，或任务开始更像「检测」而不是「聚合」时，团队改用 Dagster，用流水线标记可疑行为模式（比如跨越不同手机号的连续短信轰炸），并触发 Slack 通知。

![](https://clickhouse.com/uploads/Verihub_Diagram_3_6e24e64085.png)

*Kafka 把事件流进 ClickHouse，物化视图在此构建日级/月级交易表与 COGS 表。*

在演讲里，Ray 分享了 Verihubs 对账路径的例子。ClickHouse 接入流式交易数据，通过 CDC 拉入相关参考数据，再用物化视图产出下游表（例如日级 COGS），供财务做对账和开票。

## 从 20–30 分钟到 2–3 秒

对那些习惯了又慢又容易超时的看板的业务方来说，Ray 说，「结果非常显著。」

迁到 ClickHouse 后，Verihubs 的查询速度最多提升了 98%。原本要 20 到 30 分钟的查询，现在两三秒就能完成，即使扫描的数据集大到 1800 万行。

性能提升也改变了团队日常使用仓库的方式。「我们现在有了一个实时的 OLAP 分析数据库，」Ray 说。这意味着业务方能更快拿到最新的流量和对账数据，不用等每日批处理跑完。

速度也不是唯一的收获。Ray 说，靠这套新架构，Verihubs 还降低了云支出，最多省下 50% 的基础设施成本。

## 迁移的四条经验

Ray 分享了 Verihubs 从 Postgres 迁到 ClickHouse 时学到的几点经验。

「第一，」他说，「数据库设计至关重要。」在 ClickHouse 里，schema 和表布局承担了大量工作。Verihubs 的重点是让 schema 尽可能规范化、把下游查询的 join 降到最少、并谨慎选择[排序键](https://clickhouse.com/docs/integrations/clickpipes/postgres/ordering_keys)。Ray 提醒，这些决定如果早期做错，最后可能要删表重建来修。

表引擎的选择同样重要。选对[MergeTree 家族引擎](https://clickhouse.com/docs/engines/table-engines/mergetree-family)是一项长期承诺，它决定了你之后如何回填、查询和插入数据。

接下来，Ray 强调 ClickHouse 的性能画像在各类写操作之间并不对称。插入很快，但更新和删除的行为不同。ClickHouse 是渐进地应用 mutation 的，这对从 Postgres 过来的人可能很意外。Verihubs 就遇到过这样的时刻：他们已经执行了更新、通知了财务，然后不得不解释为什么数字还没变——因为 mutation 还没完全生效。

虽然 ClickHouse 的 SQL 会让 Postgres 用户觉得熟悉，但它「和 Postgres 里的 SQL 并不完全一样」，Ray 说。语法和行为上都有差异，尤其是在 [JOIN](https://clickhouse.com/docs/guides/joining-tables) 和 [ORDER BY](https://clickhouse.com/docs/sql-reference/statements/select/order-by) 上。ClickHouse 还自带一大批用于时间分桶和转换的内建函数。「有很多函数可以用来加速查询，」他补充。

最后，Ray 提醒回填需要事先规划，尤其是当物化视图依赖其他表时。与 projection 不同，物化视图不会从源表自动回填。「创建级联物化视图之前要想清楚，」他说，「因为你会不得不反复回填。」

> 💡 **译注**：物化视图（materialized view）在 ClickHouse 里本质是一个「插入触发器」：它只处理此后写入源表的新数据块，历史数据它一概不知道。所以新建一个 MV 之后，必须先 `INSERT INTO ... SELECT` 把历史数据补一遍，否则 MV 里的结果只是「从今天起」的部分数据。级联 MV（MV 的源是另一个 MV）会把这个问题放大成链式回填：上游补完，下游还得再补一遍，顺序错一步就全错。而 projection 是表本身的一部分，`ALTER TABLE ... MATERIALIZE PROJECTION` 一条命令就能补齐，这是两者最容易混淆的地方。

## 更快、更省的分析

Verihubs 的迁移故事印证了很多团队吃过大亏才明白的道理：一个起初感觉「简单又便宜」的数据库，一旦分析成为核心运营流程，就会变成隐性税负。「时间一长，它就一点都不便宜了，」Ray 说。「最终，托管成本、人力投入和心智负担都会越来越贵。」

「ClickHouse 让你能在保持成本效益的同时，为速度重新设计架构，」他补充。用 Kafka 做流式取代了脆弱的每日抽数；选对 MergeTree 引擎让仓库贴合数据的变更方式；物化视图和 projection 把原始的高流量表变成对业务方友好的快速数据集，让对账和开票都不必再把系统拖到爬行。

有了 ClickHouse，对 Verihubs 最重要的三件事——速度、成本、用户体验——不再互相争抢优先级，而是彼此加强。业务方拿到更新鲜的数据和更快的答案，财务能放心地对账和开票，Ray 的团队则可以专注于构建和交付新能力。

---

## 即刻开始

想看看 ClickHouse 在你的数据上跑得怎么样？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1212-get-started-today-sign-up&utm_blogctaid=1212)

---

## 总结

- **Postgres 做 OLAP 的病理是「批量抽取 + 固定窗口」**：单服务处理 2–6 小时、超时要重跑、上游回调晚到 20 天、回填期间查询被拖垮，这四件事会互相放大，最终表现为业务方对数字失去信任。
- **接入侧换成 Kafka 拿到的是「重试能力」而不只是「实时」**：直写 ClickHouse 遇到超时和失败插入只能靠调用方兜；经过 Kafka 缓冲，失败可以在消费侧重放，接入链路才真正具备可恢复性。
- **按更新模式分表是这套架构的核心决策**：append-only 日志进 MergeTree，可更正数据经 CDC 进 ReplacingMergeTree，避免让对账场景依赖异步 mutation。
- **性能与成本可以同时改善**：查询从 20–30 分钟降到 2–3 秒（最快提升 98%、扫描 1800 万行），基础设施成本最多降 50%——因为省掉的正是反复全量重算和回填的开销。
- **表引擎与排序键是早期一次性决策，代价极高**：选错往往要删表重建；schema 应尽量规范化并减少下游 join。
- **两个最容易踩的坑**：mutation 是渐进的（更新完数字不会立刻变），物化视图不会自动回填（级联 MV 需要反复回填，projection 才是一条命令搞定）。

一句话概括：Verihubs 换的不只是一个更快的数据库，而是把「每天早上一批」的假设换成了「数据随到随算」。

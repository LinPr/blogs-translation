# Pump 如何用 ClickHouse Cloud 把云成本看得清清楚楚

> 原文标题：How Pump uses ClickHouse Cloud to bring cloud costs into focus
> 原文链接：https://clickhouse.com/blog/pump
> 发布日期：2025-12-02

---

## 核心要点

- Pump 的成本可视化产品 Pump View 每天摄取约 **50 亿条**账单记录、约 **5 TB** 未压缩数据、约 **600 次**摄取事件，单次约 **40 秒**；主成本表已超 **550 亿行**，每条记录平均约 **990 字节**，全部由 [s3 table function](https://clickhouse.com/docs/sql-reference/table-functions/s3) 直接从 S3 上的 Parquet 文件流式写入。
- 选型没有走 Postgres：Pump 本来就重度使用 Postgres，但每天数十亿行的摄取量让它「很难做到」，最终 ClickHouse 承担摄取与聚合，Postgres 只负责维护「live」快照。
- 四个真实难题分别是半稀疏记录、摄取量、原子更新、区间查询；其中半稀疏记录用 hash 分桶到 8 个 string 列 + 8 个 float 列，把 I/O footprint 压到约 **1/8**。
- 原子更新的解法是把 mutation ID 存在 Postgres 里，ClickHouse 查询时按这些 ID 过滤——ReplacingMergeTree 面向单行而非整批，而分区原子交换在已超过 **5,000** 个分区时不现实。
- 区间查询的解法是在摄取时归一化：把长周期记录切成按天切片、把小时级记录汇总成日粒度，让聚合表每行恰好代表一天，`ORDER BY` 也直接落在 begin date 上。
- 下一步是把原本留在 Postgres 的文本搜索与自动补全（如输入 `us w…` 联想 `us-west-2`）搬进 ClickHouse，并接入 Azure。

## 导读

这是一篇 FinOps 产品的架构访谈。Pump 要做的是把 AWS、GCP 的账单导出变成可以按区域、服务、标签自由切分的可视化，难点不在看图，而在每天几十亿条半结构化记录怎么存、怎么原子替换、怎么在「有些记录是 1 小时、有些是 3 年储蓄计划」这种区间语义上做排序。文章按四个挑战逐条给出了取舍过程，包括哪些 ClickHouse 现成能力被评估后放弃——这比单纯的成功叙事更有参考价值。读完你能看清「ClickHouse + Postgres 分工」这类组合的实际边界。

---

两年前，*Forbes* 把 [Pump](http://pump.co) 称作[「云计算的 Costco」](https://www.forbes.com/sites/davidprosser/2023/10/05/how-pump-promises-to-slash-your-runaway-cloud-computing-costs/)。这个类比相当贴切：就像 Costco 靠批量采购把折扣让给会员，Pump 把客户的云用量聚合起来，去跟 AWS 这类供应商谈更便宜的承诺用量。平台分析历史消费模式，代表用户购买 reserved instance 和 savings plan，再把省下的钱分摊到整个群体。

但省下来的钱如果没有可见性，作用也就有限。FinOps 分析师或工程师可能仍在盯着 AWS Cost Explorer，想不通账单为什么突然跳涨 20%，或者哪个团队偷偷起了一个没打标签的集群。「Cost Explorer 不错，但还不够好，」Pump 创始软件工程师 Joel Walker 说，「它没法给你高粒度的洞察，看清成本到底断在哪里。」

这个缺口促成了 Pump View 的诞生——今年早些时候上线的成本可视化中心。它让团队按区域、用量类型、团队甚至自定义标签来切分云账单。表面上它看起来只是个简单看板，但底层系统每天要处理数十亿条账单记录，统一来自多家供应商的格式，还要保持一切一致。「这一切都由 ClickHouse 驱动。」Joel 说。

在 [2025 年 8 月旧金山的 ClickHouse meetup](https://clickhouse.com/jp/videos/meetupsf_august_2025_1) 上，Joel 完整讲了团队为什么决定用 [ClickHouse Cloud](https://clickhouse.com/cloud) 来做 Pump View、架构怎么运转，以及一路上解决的技术难题。

## Pump 基于 ClickHouse 的架构

Pump 开始做 Pump View 时，「逻辑上」的选择是围绕 Postgres 来建。公司已经大量使用这个数据库，Joel 和团队也很清楚它的强项。但项目的规模让这个选项不现实。「我们每天摄取数十亿条记录，」他说，「这是 Postgres 很难承受的。」

按 Joel 的解释，Postgres 是「为事务型数据优化的——它在任意时间点都能给你一致的数据视图」。相比之下，ClickHouse 擅长批量插入和分析查询。它最大的优势之一是读写解耦。「插入数据时不应该拖慢查询，查询时也不应该拖慢插入，」Joel 说，「而且 ClickHouse 的扩展性好得多。」

![Pump User Story Issue 1206 (1).jpg](https://clickhouse.com/uploads/Pump_User_Story_Issue_1206_1_0923558cde.jpg)

Pump View 的架构：AWS 和 GCP 的云账单导出流入 ClickHouse。

Pump 的管道从云厂商交付数据的地方开始。AWS 每八小时发布一次详细的成本与用量数据，以 Parquet 文件形式投递到 S3。这些导出文件一到，Pump 就启动任务，转换数据并通过 [s3 table function](https://clickhouse.com/docs/sql-reference/table-functions/s3) 插入 ClickHouse。Google Cloud 的数据走类似路径，Azure 很快也会加入。

查询模式正是 ClickHouse 被造出来要做的事：从一张巨大的表里汇总成本，按公司 ID 和日期范围过滤，再按区域、服务或用量类型加过滤条件，最后分组。客户可以下钻到 `us-west-2` 的支出，按 EC2 与 S3 拆开，再放大到某个打了标签的负载均衡器。

虽然 ClickHouse 承担了规模化的摄取与查询，Postgres 仍然扮演重要的辅助角色。Pump 用它来追踪哪些版本的数据是「live」的，确保即使云厂商重新发布账单导出，客户看到的视图也始终一致。「即使我们正在插入数据或清理旧数据，它也能让我们呈现统一的数据视图。」Joel 说。

> 💡 **译注**：为什么这里必须放一个 Postgres？因为「原子替换一批记录」本质是一个事务需求：删旧批和写新批之间不能有可见的空窗，否则客户会看到成本忽高忽低。ClickHouse 擅长的是扫描与聚合，不适合当作这种批级可见性的仲裁者；而用一个行数很少的 Postgres 表持有「当前 live 的 mutation ID」，就让一致性判断变成一次小查询，再把过滤条件下推到 ClickHouse 的大表扫描里。分工的关键不是谁更强，而是谁更适合承担「裁决」，谁更适合承担「吞吐」。

## 一路踩过的四个坑

Pump 的架构表面上看起来简单，但要让它规模化运转，必须解决四个大问题：半稀疏记录、摄取量、原子更新、区间查询。

### 挑战 #1：半稀疏记录

云账单导出很脏。每个 line item 的字段集合都可能不同，用户标签是任意键值对。「AWS 的字段和 GCP 差别非常大，」Joel 说。AWS 可能给一个 EC2 实例打上 `team=backend`，GCP 加的东西又完全不同。硬要映射进一个固定 schema 会很痛苦。

ClickHouse 确实提供 [Map(K, V)](https://clickhouse.com/docs/sql-reference/data-types/map) 类型，可以把标签存成键值块。但这样一来每次查询都要扫描整个 map 列，性能会掉下来。

Joel 和团队想出了一个巧妙的变通：把 key 做 hash，分散到八个 string 列，再配一组对应的 float 列存数值。一个简单快速的 hash 函数，在 Python 和 ClickHouse 两边都实现，就能精确告诉他们某个 key 该去哪一列查。这把 I/O footprint 压低了约 8 倍。

这套方案效果不错——不过 Joel 也承认，如果今天从零开始，他们大概会直接用 [ClickHouse 的 JSON 数据类型](https://clickhouse.com/docs/sql-reference/data-types/newjson)，它是在他们建好系统之后不久才发布的。「JSON 在这里真的是答案，尤其是对我们这种场景，」他说，「因为很多字段是相同的，它们天然适合各占一列。」

### 挑战 #2：摄取量

摄取规模很大：每天约 50 亿条记录，约 5 TB 未压缩数据。每条记录平均约 990 字节，每天约有 600 次摄取事件。即便到这个量级，Joel 说，「在 ClickHouse 里这其实非常直接。」借助 [s3 table function](https://clickhouse.com/docs/sql-reference/table-functions/s3)，Pump 只需做一点转换就能把 Parquet 文件直接流进表里。

「ClickHouse 非常快，」Joel 说。每次摄取大约 40 秒，主成本表已经存了超过 550 亿行。「这不是 Cloudflare 的量级，」他开玩笑说，指的是当晚早些时候 Jamie Herre 的分享，「但也算有点东西了。」

### 挑战 #3：原子更新

云账单不是静态的。每个月 AWS 都会重新发布成本导出，有时会相对上一版增加或删除记录。「这就带来一个问题：你怎么摄取？」Joel 问。先插后删，总额会偏高；先删后插，总额会偏低。

ClickHouse 提供了 [ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree) 和[表分区](https://clickhouse.com/docs/partitions)等能力，但两者都不适合这个具体场景。ReplacingMergeTree 是为单行设计的，不是为整批设计的。分区支持原子交换，但 Pump 已经有超过 5,000 个分区——「而且随着我们接入更多客户，这个数字只会继续涨，」Joel 说。

他们的解法是依靠 Postgres。Pump 把「live」的 mutation ID 存在 Postgres 里，然后在 ClickHouse 查询时按这些 ID 过滤。Postgres 保证事务一致性，ClickHouse 承担扫描与聚合的重活。两者合起来，让数字保持一致。

### 挑战 #4：区间查询

最大的挑战来自数据本身的形状。「区间查询很难，」Joel 说。有些账单记录表示的是一小时的使用费用，另一些覆盖三年的 savings plan。要回答某个日期范围的查询，就得同时检查起始和结束两个字段。这让存储和排序的优化变得困难。用 Joel 的话说，「有点怪。」

解法是在摄取时把记录归一化。长周期记录被切成按天切片，小时级记录被汇总成日粒度总量。这样聚合表里每一行恰好代表一天。查询不再需要推理重叠区间，只需按记录开始日期过滤，而这正好也是 [ORDER BY](https://clickhouse.com/docs/sql-reference/statements/select/order-by) 用的列。「这减少了必须被搜索的数据量，」Joel 说，「而且它给了我们一致的区间，查询只需要看记录的开始日期。」

## Pump 和 ClickHouse 的下一步

尽管已经取得这些进展，Joel 说「还有更多工作要做」。一个优先级是把 Pump View 扩展到 AWS 和 GCP 之外，把 Azure 作为下一个成本数据来源加进来。

他们还想把更多功能搬进 ClickHouse 本身。今天，文本搜索和自动补全这类能力仍然留在 Postgres 里。举例来说，如果用户开始输入 `us w…`，Postgres 会建议 `us-west-2` 这个区域筛选。 「我们想把这个搬进 ClickHouse，」Joel 说，「它是我们最大的 Postgres 表之一，而 ClickHouse 会快不少。」

他们还在重新思考聚合的运行方式。目前这些任务更像「gather」操作，要扫描数月甚至数年的原始记录来生成按天切片。而 scatter 式的做法会翻转这个模型：数据一进来就切片，减少后续沉重的回填。

上线六个月后，Pump View 每天已经能摄取数十亿条记录，并为跨多家供应商的客户驱动看板。对这些团队来说，可见性正是让节省真正兑现的那块缺失拼图。而底层有 ClickHouse，Pump 拥有继续在这个基础上构建所需的规模与速度。

---

## 立即上手

想看看 ClickHouse 在你的数据上如何工作？几分钟就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-19-get-started-today-sign-up&utm_blogctaid=19)

---

## 总结

- **Postgres 负责裁决，ClickHouse 负责吞吐。** 读写解耦让「插入不拖慢查询、查询不拖慢插入」成立，而批级可见性这类事务语义仍留给行数很少的 Postgres 表，两者边界清晰。
- **半稀疏 schema 有三代解法，别急着自造。** Pump 的 hash 分八列方案把 I/O 压到约 1/8，但作者本人承认今天会直接用 JSON 类型；新项目应先评估 JSON，再考虑手写分桶。
- **原子替换要按「批」的粒度设计。** ReplacingMergeTree 面向单行、分区交换面向有限分区数，当分区规模上到几千个时两者都不合用，「外部记录 live 版本 ID + 查询时过滤」是更可扩展的模式。
- **区间语义要在摄取时消灭，而不是在查询时处理。** 把长周期记录切日、把小时级记录汇总成日，代价是一次写入侧的计算，换来的是 `ORDER BY` 与过滤条件天然对齐、无需处理区间重叠。
- **摄取成本很低，瓶颈通常在格式与语义。** 每天 50 亿行、5 TB、600 次摄取、单次约 40 秒——数字说明 `s3()` 直读 Parquet 已经足够，真正的工程量花在 schema 设计与归一化上。
- **能力迁移会持续发生。** 文本搜索与自动补全这类「本该在 Postgres」的功能，在数据规模把 Postgres 表撑大之后，搬进 ClickHouse 反而更快，这是架构演进中的正常回流。

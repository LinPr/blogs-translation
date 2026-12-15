# Lago：用 ClickHouse 扩展事件引擎

> 原文标题：Lago - Using ClickHouse to Scale an Events Engine
> 原文链接：https://clickhouse.com/blog/lago-using-clickhouse-to-scale-an-events-engine
> 发布日期：2024-05-29
> 原文作者：Mathew Pregasen

---

## 核心要点

- Lago 是一个开源按量计费平台，流行起来后每分钟摄取数百万事件，纯 Postgres 栈扛不住，查询重、拖慢整个应用。
- 解决方案是**混合栈**：只把流式事件放进分布式 ClickHouse，其余业务数据继续留在 Postgres（作为 primary 数据库，由 Rails + Active Record 管理）。
- ClickHouse 侧只建了 **两张表 + 一个物化视图**：`raw_events_queue`（Kafka 表引擎）→ `events_raw_mv` → `raw_events`（MergeTree）；不存任何与分析查询无关的「业务关键」数据。
- `raw_events` 主键是 `organization_id`、`external_subscription_id`、`code` 加上时间戳的元组，利用 ClickHouse 的[稀疏主索引](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)快速定位行。
- 换栈之后核心聚合查询提速**至少 18 倍、最高 137 倍**：加权求和从 **6.6 秒降到 48 毫秒**，count & sum 从 **6.5 秒降到 350 毫秒**。
- 关键认知是 OLTP 与 OLAP 的物理布局相反：OLTP 按行存、OLAP 按列存，聚合时只需顺序读取相关列，所以快得离谱。

## 导读

这篇文章是一个开源项目回顾自己「中途换数据库」的决策过程：为什么一个跑在 Postgres 上的计费平台，会在事件量涨到每分钟数百万之后不得不引入 OLAP 数据库，以及引入之后具体怎么分工、ClickHouse 侧到底建了什么。作者没有停留在「ClickHouse 很快」这个结论上，而是把 OLTP 与 OLAP 的设计目标差异、ClickHouse 的三个关键特性（动态物化视图、专用引擎、向量化执行）、以及迁移后具体的建表与主键选择都写清楚了，最后还诚实地说「不是每个团队一开始就需要 OLTP + OLAP 双栈」——只是要在时机到来时准备好。读完你能拿到一份判断「什么时候该拆、拆完怎么分工」的参考。

---

> 本周我们欢迎来自 Lago 的一篇客座文章，讲他们如何用 ClickHouse 扩展事件引擎，并在此过程中把查询速度提升了最高 137 倍！本文的原始版本[发布在 GitHub 上](https://github.com/getlago/lago/wiki/Using-Clickhouse-to-scale-an-events-engine)。

## 引言

和很多公司一样，我们在扩展核心产品 Lago（一个开源按量计费平台）的过程中不得不中途更换数据库栈。随着我们越来越受欢迎，我们开始每分钟摄取数百万事件。我们那套简陋的、只用 Postgres 的栈——在早期服务得很好——开始不够用了。我们承受着严重的加载时间，影响了整个应用的性能。

经过一番探索，我们决定用一个分布式 ClickHouse 实例专门承载流式事件。我们的分析服务现在可以直接查询 ClickHouse 这个 OLAP 数据库。至于其他所有数据需求，我们保留 Postgres。

这个策略成功了。重构之后，我们再没回头。

今天，我们就来探讨这个混合数据库栈的决定，更具体地说，是我们为什么选择 ClickHouse。

## OLTP 与 OLAP 数据库

大多数开发者，包括初级开发者，都有使用 Postgres 这类 OLTP（在线事务处理）数据库的经验。顾名思义，OLTP 数据库是为处理*事务*而设计的。一个事务就是一次工作单元，可以包含 `(i)` 读、`(ii)` 插、`(iii)` 更新、`(iv)` 删这些动作。

OLTP 数据库通常是通用数据库。因为它们支持所有类型的数据处理，所以在一定限度内可以用于任何数据问题。而且即便在大规模下，OLTP 数据库对于需要以下特性的软件也非常出色：

* 原子事务，即一组被归并的事务要么全部发生，要么全都不发生
* 一致性，即写入与更新之间的查询结果是确定的、可预期的

对大多数问题来说，这些都是重要的品质。对某些问题，它们绝对关键。银行应用在账户之间转账时不能出现不一致。对这类问题，就需要 OLTP 数据库来保证到分级（cents）的精确。

今天，我们仍然把 Postgres 当作*主*数据库，[通过 database.yml 文件](https://github.com/getlago/lago-api/blob/e0da0a0b136577bffe5a1b8dac8747c913f7cdf1/config/database.yml#L5)进行配置。而且由于我们用 Ruby on Rails，我们的 [Postgres schema](https://github.com/getlago/lago-api/blob/e0da0a0b136577bffe5a1b8dac8747c913f7cdf1/db/schema.rb) 是由 Rails 的 [Active Record](https://guides.rubyonrails.org/active_record_basics.html) 自动生成的——这个 ORM 管理着我们的各种模型，比如 [charges](https://github.com/getlago/lago-api/blob/e0da0a0b136577bffe5a1b8dac8747c913f7cdf1/spec/models/charge_spec.rb)、[credit notes](https://github.com/getlago/lago-api/blob/e0da0a0b136577bffe5a1b8dac8747c913f7cdf1/spec/models/credit_note_spec.rb)、[invoices](https://github.com/getlago/lago-api/blob/e0da0a0b136577bffe5a1b8dac8747c913f7cdf1/spec/models/invoice_spec.rb)、[invites](https://github.com/getlago/lago-api/blob/e0da0a0b136577bffe5a1b8dac8747c913f7cdf1/spec/models/invite_spec.rb)、[fees](https://github.com/getlago/lago-api/blob/e0da0a0b136577bffe5a1b8dac8747c913f7cdf1/spec/models/fee_spec.rb)、[coupons](https://github.com/getlago/lago-api/blob/e0da0a0b136577bffe5a1b8dac8747c913f7cdf1/spec/models/coupon_spec.rb) 以及[更多更多](https://github.com/getlago/lago-api/tree/e0da0a0b136577bffe5a1b8dac8747c913f7cdf1/spec/models)。我们会写一些自定义查询（考虑到[ORM 的性能限制](https://github.com/getlago/lago/wiki/Is-ORM-still-an-%27anti-pattern%27%3F)），但除此之外大多数事务都重度依赖 Active Record。

那么 ClickHouse 这样的 OLAP（在线分析处理）数据库从何介入？Postgres 被设计成严格原子且一致的，这两个属性要求数据在可能处理它的任何查询运行之前就被完整摄取。对那些每分钟插入数百万行的表（例如可计费事件，尤其是托管服务器这类基础设施服务的计费事件）来说，这会造成问题。具体来说，问题不在于插入数据，而在于同时在不会把队列堵死的前提下处理昂贵的分析查询。这些数据汇总类的问题正是 ClickHouse 这类 OLAP 数据库闪耀的场合。

OLAP 数据库是为两个主要问题而设计的：`(i)` 以近似精度高效回答复杂的读查询，以及 `(ii)` 批量处理大量写查询。不过 OLAP 数据库历史上并不擅长修改数据（往往需要重写整个数据库）或删除数据。

不同的 OLAP 方案（例如 ClickHouse、QuestDB、Druid）各有强弱，下一节我们会深入讲那些让 ClickHouse 成为赢家的具体特性组合。但所有 OLAP 方案都有一个共同点——数据相对于 Postgres 这类 OLTP 数据库是*倒置*布局的。

![lago_row_vs_column.png](https://clickhouse.com/uploads/lago_row_vs_column_26a87d4548.png)

现在，从用户角度看，表的列和行仍然只是列和行。但在内存和磁盘上，数据实际是按列扫描的，而不是按行。这让聚合——比如把某个字段的所有值加起来——变得非常非常快，因为相关数据是被顺序读取的。

{{< figure src="/images/posts/clickhouse/blog-0613-lago-using-clickhouse-to-scale-an-events-engine/01-flow.svg" caption="Lago 的混合栈分工：事务型数据（订阅、发票、优惠券）留在行式存储的 Postgres，只增不改的可计费事件经 Kafka 与物化视图落进列式存储的 ClickHouse，聚合查询只在后者上跑。" >}}

## 登场，我们选中的 OLAP 方案 ClickHouse

[ClickHouse](https://github.com/ClickHouse/ClickHouse?utm_source=clickhouse&utm_medium=website&utm_campaign=website-nav) 于 2016 年开源，如今以 [serverless 云服务](https://clickhouse.com/)的形式在 AWS 和 GCP 上提供。它是最被广泛采用的 OLAP 数据库之一。

ClickHouse 有三个显著特性，使它成为满足我们需求的分析利器：`(i)` 动态物化视图、`(ii)` 专用引擎、`(iii)` 向量化查询执行。

逐一简述：

* **动态物化视图（Dynamic Materialized Views）。** 物化视图是从底层表的原始数据生成的可查询视图。虽然很多数据库（包括 Postgres）都支持物化视图，但 ClickHouse 的物化视图是特殊的触发器，在数据被插入时对数据执行查询。查询结果随即被派发到目标表，在那里被合并和更新。这让工作从查询时转移到了插入时：因为目标表通常更小，结果查询也更简单。这些与传统物化视图形成对比——传统物化视图只是某个时间点的快照，刷新起来非常昂贵（ClickHouse 也支持这类，叫作「Refreshable Materialized Views」）。
* **专用引擎（Specialized Engines）。** 很多数据库只有单一引擎来利用硬件处理查询/事务。而 ClickHouse 有针对数学函数的专用引擎，比如对数字求和或求平均。
* **向量化查询执行（Vectorized Query Execution）。** ClickHouse 的专用引擎利用向量化查询执行，即硬件并行使用多个单元来达成一个共同结果（即 SIMD——单指令多数据）。

结合其列式存储，这些特性让 ClickHouse 能轻松地对数据库中的值做求和、求平均和通用的聚合。

需要说明的是，Postgres 并非完全做不到类似结果，只不过要靠一大堆优化堆出来。比如有第三方为 Postgres 设计的[向量化执行器](https://github.com/citusdata/postgres_vectorization_test)，模仿了 ClickHouse 的原生支持。还有一个[快速刷新模块](https://aws.amazon.com/blogs/database/building-fast-refresh-capability-in-amazon-rds-for-postgresql/)利用 Postgres 的日志来动态更新物化视图。配合 Postgres 的触发器，开发者可以拼出一个类 ClickHouse 的配置。但所有这些技术都需要**大量**的搭建工作和额外列，才能达到与 ClickHouse 可比的效果。

![clickhouse_meme.png](https://clickhouse.com/uploads/clickhouse_meme_a339c26c4e.png)
_一张相关的[meme](https://posthog.com/blog/clickhouse-vs-postgres)，出自我为 PostHog 写的 Postgres vs ClickHouse 指南_

当然，把分析流程迁到 ClickHouse 只是战斗的一半。下一步是把 ClickHouse 真正部署到生产——这里有几种策略可选。

## 我们如何使用 ClickHouse

讨论我们的 ClickHouse 实现时，从根本上说是两个不同的话题：`(i)` 我们用 ClickHouse 做什么，以及 `(ii)` 我们的 ClickHouse 实例如何部署和维护。

### 我们用 ClickHouse 查询什么

我们的 ClickHouse 实例[摄取用户派发的原始可计费事件](https://github.com/getlago/lago-api/blob/e0da0a0b136577bffe5a1b8dac8747c913f7cdf1/app/models/clickhouse/events_raw.rb#L3)。虽然我们不自己写 ClickHouse schema（它由 Active Record 自动生成），但它会写到一个[在我们的开源仓库里可查看](https://github.com/getlago/lago-api/blob/e0da0a0b136577bffe5a1b8dac8747c913f7cdf1/db/clickhouse_schema.rb#L4)的文件里。我们的 ClickHouse 实例只有两张表——`raw_events` 和 `raw_events_queue`——外加一个物化视图 `events_raw_mv`。就这样。我们不在 ClickHouse 里存任何与分析查询无关的「业务关键」数据。

![lago_data_model.png](https://clickhouse.com/uploads/lago_data_model_19569c7ff6.png)

具体来说，我们的 [raw_events_queue](https://github.com/getlago/lago-api/blob/e0da0a0b136577bffe5a1b8dac8747c913f7cdf1/db/clickhouse_migrate/20231026124912_create_events_raw_queue.rb) 表使用 Kafka 表引擎从 [Apache Kafka](https://kafka.apache.org/) 这个开源事件流软件读取行。[events_raw_mv](https://github.com/getlago/lago-api/blob/e0da0a0b136577bffe5a1b8dac8747c913f7cdf1/db/clickhouse_migrate/20231030163703_create_events_raw_mv.rb) 在 raw_events_queue 表收到插入时被触发，把事件的元数据从 JSON blob 映射成字符串数组，并将这些数据推送到 [raw_events](https://github.com/getlago/lago-api/blob/e0da0a0b136577bffe5a1b8dac8747c913f7cdf1/db/clickhouse_migrate/20231024084411_create_events_raw.rb) 表。这是一张为大量写入而设计的 [MergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree) 表。raw_events 就是 Lago 主体的代码库通过我们的 [ClickHouseStores](https://github.com/getlago/lago-api/blob/e0da0a0b136577bffe5a1b8dac8747c913f7cdf1/app/services/events/stores/clickhouse_store.rb#L14) 类对接的对象，这个类在[聚合可计费指标](https://github.com/getlago/lago-api/blob/e0da0a0b136577bffe5a1b8dac8747c913f7cdf1/app/services/billable_metrics/aggregation_factory.rb#L18)时被调用。raw_events 用 organization_id、external_subscription_id、code 的元组加上时间戳作为主键；得益于 ClickHouse 对[主键元组的精细支持](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)，这让 ClickHouse 能非常快地定位行。

### 我们如何部署 ClickHouse

因为 ClickHouse 是开源数据库，它可以自托管在任何普通 Linux 服务器上。然而，很多公司信任托管数据库方案，因为它们 `(i)` 通常降低总体成本、`(ii)` 让数据库更容易扩展、`(iii)` 负责安全的复制与备份。

今天，我们使用 ClickHouse Cloud——ClickHouse Inc. 提供的一套托管方案，部署计算与存储分离的 serverless ClickHouse 实例。ClickHouse Cloud 让我们更容易成长，而不用操心扩展问题。

## ClickHouse 与 Postgres 的性能对比

下面我们对比几个关键聚合在 Postgres 和 ClickHouse 上的性能：

### 加权求和聚合

**Postgres：6.6 秒**

![weight_sum_postgres.png](https://clickhouse.com/uploads/weight_sum_postgres_f660a124df.png)

**ClickHouse：48 毫秒**

![weighted_sum_clickhouse.png](https://clickhouse.com/uploads/weighted_sum_clickhouse_ef76720311.png)

### Count & Sum 聚合

**Postgres：6.5 秒**

![postgres_count_sum.png](https://clickhouse.com/uploads/postgres_count_sum_6a3cd7def7.png)

**ClickHouse：350 毫秒**

![count_sum_clickhouse.png](https://clickhouse.com/uploads/count_sum_clickhouse_514906192a.png)

如上所示，迁到 ClickHouse 后，我们主要查询的性能提升了至少 18 倍，最高 137 倍！

## 其他值得注意的使用 ClickHouse 的开源项目

我们不是唯一使用 ClickHouse 的开源项目。事实上，我们甚至不是唯一从 Postgres 迁移到 ClickHouse 的开源项目。另一个值得注意的例子是 [PostHog](https://posthog.com/)，这个开源分析套件因为每秒要处理的海量 Web 事件而从 [Postgres 切换到 ClickHouse](https://posthog.com/blog/clickhouse-announcement)。

另一个好例子是 GitLab，它在[其可观测性套件](https://docs.gitlab.com/ee/architecture/blueprints/clickhouse_usage/)中用 ClickHouse 存储流式事件的数据。总体而言，开源公司（以及闭源项目）在开始规模化时发现 Postgres 或 MySQL 这类通用数据库不再合适，是很常见的事。

甚至连 HTTP 数据流产品 Tinybird 这样的一些闭源方案，也因为对 ClickHouse 的依赖而做出了[对 ClickHouse 的开源贡献](https://www.tinybird.co/blog-posts/we-launched-an-open-source-clickhouse-knowledge-base)。慢慢地，ClickHouse 正在 OLAP 领域建立起 Postgres 在 OLTP 领域所取得的那种成功。

## 结语

由于倒置表布局带来的硬件层优化，随着应用规模化，不存在放之四海而皆准的数据库。考虑到我们产品事件密集的特性，我们在旅程中相当早就撞上了这个问题。不过，这并不意味着每个团队一开始就得搭 OLTP + OLAP 双栈——只是要在那个时刻到来时准备好。

> 💡 **译注**：为什么「按列存」能让聚合快上百倍？以加权求和为例，一张事件表可能有几十列，但聚合只用到「订阅 ID」和「数量」两列。行式存储必须把每行的所有列（包括那些上百字节的 JSON 元数据、字符串标签）都读进内存才能拿到这两列，绝大部分 IO 是浪费；列式存储则把同一列的值连续堆放，读取时只碰这两列，顺序 IO 友好，还能顺便做向量化和列级压缩。137 倍这个数字里，一部分来自少读的列，一部分来自 SIMD 批处理，一部分来自压缩后更少的数据量。

## 总结

- **迁移的触发条件是「写与读互相堵」**：Postgres 要求数据完整摄取后才可查，当插入量到每分钟数百万行时，插入本身没问题，问题是不阻塞队列地并发跑昂贵分析查询。
- **混合栈的分界线是「事务 vs 分析」**：订阅、发票、优惠券这类需要原子性与一致性的数据留在 Postgres；只增不改的流式可计费事件进 ClickHouse。
- **ClickHouse 侧保持极简**：两张表加一个物化视图，只有 `raw_events` 存业务数据，不往 ClickHouse 里塞与聚合无关的东西。
- **主键元组选得对，扫描就省得多**：`(organization_id, external_subscription_id, code)` 加时间戳正好对应「按客户、按订阅、按指标、按时间窗」查聚合的路径。
- **性能收益有具体数字支撑**：加权求和 6.6 s → 48 ms（约 137×），count & sum 6.5 s → 350 ms（约 18×）。
- **落地建议是「准备好，而不是提前上」**：不必一开始就搭双栈，但要知道什么时候必须拆；OLAP 在更新和删除上的短板要提前接受。

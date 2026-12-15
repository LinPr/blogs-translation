# ClickHouse Fivetran Destination 进入 Beta

> 原文标题：ClickHouse Fivetran Destination moves to Beta
> 原文链接：https://clickhouse.com/blog/fivetran-connector-beta
> 发布日期：2026-02-20
> 原文作者：Luke Gannon

---

## 核心要点

- ClickHouse Cloud 的 Fivetran destination 从 public preview 进入 **Beta**，同时带来一个重量级能力：**History Mode**（与 Fivetran 工程团队联合开发）。
- History Mode 实现 **SCD Type 2**：数据变化时不再覆盖行，而是插入新行，并自动加三列——`_fivetran_active`、`_fivetran_start`、`_fivetran_end`，从而支持时点快照、变更次数统计与审计追踪。
- Beta 版还支持 **compute-compute separation（Warehouses）**，可以把 Fivetran 的写入负载与其他分析负载隔离。
- 选型边界很清楚：SaaS 应用（Salesforce、HubSpot、Stripe、Zendesk）走 Fivetran；TB/PB 级流式数据（Kafka、Kinesis、对象存储）走 **ClickPipes**。
- 性能优化有三条路：**skip index**（granule 级跳过，成本最低）、**projection**（另一份排序，自动维护）、**物化视图**（插入时转换到独立目标表，完全可控但要自己管 schema）。三者都列了代码示例。
- 文中提示了一个真实的坑：给 **SharedReplacingMergeTree** 加 projection 时默认会报错，必须先把 `deduplicate_merge_projection_mode` 设为 `drop` 或 `rebuild`。

## 导读

这是一篇产品公告，但信息密度高于一般的「我们上线了」。它回答两个具体问题：Fivetran 到 ClickHouse 这条链路在 Beta 里多了什么，以及进去之后怎么不被「非主键列过滤」拖垮。前者是 History Mode——用 SCD Type 2 换掉覆盖写，代价是表变大、查询要带过滤条件；后者是三条优化路径的取舍：skip index 便宜但适用面窄，projection 自动但占存储，物化视图最灵活但要自己维护 schema。文章还给出了何时该用 Fivetran、何时该用 ClickPipes 的判断标准，以及 Medallion 分层和 Warehouses 隔离这两个结构性建议。如果你正要把 SaaS 数据同步进 ClickHouse，这篇基本就是决策清单。

---

ClickHouse Cloud 的 Fivetran destination 现在进入 beta 阶段了！

它还带来一个重要的新能力：**History Mode**。这个功能与 Fivetran 工程团队联合开发，为连接器带来渐变维度（Slowly Changing Dimension，SCD）Type 2 支持，让你能追踪数据的每一个版本，用于审计追踪、时点分析和趋势报表。

很多用户已经在从 [Salesforce](https://fivetran.com/docs/connectors/applications/salesforce)、[Segment](https://fivetran.com/docs/connectors/applications/segment) 和 [Stripe](https://fivetran.com/docs/connectors/applications/stripe) 这类源同步数据。对于希望把业务数据集中到 ClickHouse、又不想写自定义集成代码的团队，Fivetran 连接器已经成为首选方案。

## Beta 版的新东西

History Mode 是这次发布的主角。它是一种同步模式，会保留源系统中每条记录的每一个版本。数据变化时，它不覆盖原有行，而是为每次变更插入一行新数据，给你一条完整的审计轨迹，看清数据是如何演变的。启用后，Fivetran 会往你的表里加三个系统列：

| 系统列 | 含义 |
| :---- | :---- |
| `_fivetran_active` | 如果这是该记录的当前版本，则为 `TRUE` |
| `_fivetran_start` | 该版本记录开始生效的时间戳 |
| `_fivetran_end` | 该记录被取代的时间戳 |

使用 History Mode 可以写出这类很有价值的分析查询：

* 时点快照：「2025 年 1 月我们的客户数据长什么样？」
* 变更追踪：「上个季度这个账户的状态改过多少次？」
* 审计追踪：「谁在什么时候修改了这条记录？」

我们还加了对 [compute-compute separation](https://clickhouse.com/blog/introducing-warehouses-compute-compute-separation-in-clickhouse-cloud) 的支持，于是你现在可以用 ClickHouse Cloud 的这套架构，把 Fivetran 的摄入负载与其他负载隔离开。

## 连接器的理想场景

ClickHouse 的 Fivetran destination 非常适合把 Salesforce、HubSpot、Stripe、Zendesk 这类 SaaS 应用里的业务数据搬过来——这些应用的 API 很复杂，直接集成要投入大量工程。Fivetran 负责处理 API、schema 和增量同步。你只要把它指向 ClickHouse，数据加载完就能开始查询。

![](https://clickhouse.com/uploads/fivetran_feb2026_image4_5801363aaf.png)

[Fivetran 的 Salesforce ERD](https://fivetran.com/docs/connectors/applications/salesforce#schema)

对于来自 Kafka、Kinesis 或对象存储的高吞吐流式数据（TB/PB 级），你可以考虑用 [ClickPipes](https://clickhouse.com/cloud/clickpipes)——ClickHouse Cloud 的原生摄入服务，专门针对来自对象存储、消息队列和数据库的持续高吞吐负载做了优化。

| 数据源 | 可选方案 |
| :---- | :---- |
| SaaS 应用（例如 Salesforce） | Fivetran |
| 对象存储（例如 S3 或 GCS） | ClickPipes 或 Fivetran |
| 消息队列（例如 Kafka 或 Kinesis） | ClickPipes 或 Fivetran |
| 支持 CDC 的数据库（例如 Postgres 或 MySQL） | ClickPipes 或 Fivetran |

> 如果你的团队没有专职的数据工程人力，Fivetran 和 ClickPipes 的无代码体验一定能帮到你——从数据源到 ClickHouse 只要几分钟。

## Fivetran 连接器怎么工作

这个 destination 是专门为 ClickHouse 设计的，能高效处理 insert、update 和 delete。

### 建表与主键

当 Fivetran 创建一个 connection 时，连接器会自动建一张 ClickHouse 表，并用源端的 primary key 作为 `ORDER BY`。如果源端没有主键，Fivetran 会生成 `_fivetran_id` 作为唯一标识，并把它当作表的排序键。

### 性能考量

当从[没有名义主键的数据源](https://fivetran.com/docs/destinations/clickhouse#destinationtables)（比如 Google Sheet 或 SaaS API）同步时，Fivetran 可能会用行标识或生成一个 ID 作为排序键。这意味着按 `customer_name` 或 `status` 这类业务列过滤的查询，可能触发全表扫描。

#### 优化查询性能

有几种思路可以用来优化读查询性能：

| 方案 | 最适合 | 代价 |
| :---- | :---- | :---- |
| Skip indexes | 范围过滤 | 只能支持有限的查询类型 |
| Projections | 为多变的查询模式提供另一种排序 | 额外存储，但自动维护 |
| Materialised Views | Schema 变更与重复的查询模式 | 需要自行管理一张独立表，并有额外存储开销 |

##### 方案 1：Skip Indexes

[Skip indexes](https://clickhouse.com/docs/optimize/skipping-indexes) 工作在 granule 级别，让 ClickHouse 跳过不匹配过滤条件的数据块。当你需要时点快照（「2025 年 1 月我们的客户数据长什么样」）或范围过滤（「把两个日期之间修改过的记录给我看」）时，skip index 最有效。它通过跳过无关 granule 加快查询、存储开销很小、加到已有表上也很简单。但它只在数据在 granule 内存在某种自然顺序或聚集时才有用，且只限于 min/max 范围、set 和 bloom filter 这几类场景。

```sql
-- Add minmax index for date based filtering
ALTER TABLE my_schema.fivetran_table
ADD INDEX customer_idx (customer_idx) TYPE minmax GRANULARITY 4;

-- Add bloom filter for string lookups
ALTER TABLE my_schema.fivetran_table
ADD INDEX customer_name (customer_name) TYPE bloom_filter GRANULARITY 4;

-- index existing data
ALTER TABLE my_schema.fivetran_table MATERIALIZE INDEX synced_idx;
ALTER TABLE my_schema.fivetran_table MATERIALIZE INDEX customer_name;
```

在我们 ClickHouse 文档里有一整节讲 skip index 的[最佳实践](https://clickhouse.com/docs/optimize/skipping-indexes#skip-best-practices)，可以用来判断这条路是否适合你。

##### 方案 2.1：Projections

[Projections](https://clickhouse.com/docs/sql-reference/statements/alter/projection) 会用另一种排序方式为数据再存一份副本。查询时 ClickHouse 会自动选出最优的 projection，因此它非常适合时点分析、变更追踪（「上个季度这个账户的状态改过多少次？」）和审计追踪（「谁在什么时候修改了这条记录？」）。

projection 的主要优势是：无需查询另一张表，就能让针对非主键列的查询显著变快。你也可以给已有表加 projection，而不用重写原始数据。代价是每个 projection 都要额外存储，具体增加多少取决于数据在新排序下的压缩效果。另外写入也有一些开销，因为数据要同时写进主表和 projection。

```sql
-- Add a projection for customer based queries
ALTER TABLE my_schema.fivetran_table_name
ADD PROJECTION customer_projection (
	SELECT * ORDER BY customer_name
);

ALTER TABLE my_schema.fivetran_table_name MATERIALIZE PRORJECTION customer_projection;
```

##### 方案 2.2：把 Projections 当二级索引

更轻量的做法是把 [Projections 当二级索引用](https://clickhouse.com/blog/projections-secondary-indices)。这时不存所有列，只存排序列加上 `_part_offset`——一个表示该行在 part 内位置的虚拟列。这样既降低了存储，又保住了快速过滤能力，适合「既要过滤性能、又想压缩存储」的场景。

```sql
-- Projection as a secondary index
ALTER TABLE my_schema.fivetran_table_name
ADD PROJECTION customer_idx_projection (
	SELECT customer_name, _part_offset ORDER BY customer_name
);

ALTER TABLE my_schema.fivetran_table_name MATERIALIZE PROJECTION customer_idx_projection;
```

修改表以添加 projection 时，默认会抛出下面这个异常：

```shell
ADD PROJECTION is not supported in SharedReplacingMergeTree with deduplicate_merge_projection_mode = throw. Please set setting 'deduplicate_merge_projection_mode' to 'drop' or 'rebuild'.
```

正如错误信息所说，我们需要把 [`deduplicate_merge_projection_mode`](https://clickhouse.com/docs/sql-reference/statements/alter/projection#control-projections-merges) 配置成合适的值。更多内容可以读 [24.8 版本发布博客里「控制 merge 期间的 projection」](https://clickhouse.com/blog/clickhouse-release-24-08#control-of-projections-during-merges)那一节。

> 💡 **译注**：为什么 SharedReplacingMergeTree 默认不肯让你加 projection？因为 Replacing 引擎靠 merge 时去重，而 projection 是另一份独立排序的数据，merge 时到底该按主表还是按 projection 去重会直接改变查询结果。`throw` 是让用户显式表态：`drop` 表示 merge 后直接丢掉 projection 里的旧数据（省事但投影可能短暂不一致），`rebuild` 表示按主表的去重逻辑重建 projection（更正确但更慢）。默认不是不能做，而是不想替你猜。

想看到多个 projection 索引组合使用的更多例子，可以看 Tom 这篇[《Projections as secondary indices》](https://clickhouse.com/blog/projections-secondary-indices#example-combining-multiple-projection-indexes)，以及 Mark 讲解用法的视频。

原文此处嵌入了一段 YouTube 视频：[Projections as secondary indices](https://www.youtube.com/watch?v=Fe6DqnWBs1I)。

##### 方案 3：物化视图

[物化视图](https://clickhouse.com/docs/materialized-view/incremental-materialized-view) 在插入时转换数据，并写入一张独立的目标表。你可以在摄入过程中转换、过滤或聚合数据，从而得到一张完全针对特定查询模式优化的表。这样你就完全掌控了目标表的 schema、主键和排序键，以及额外的优化手段。

```sql
-- Create an optimised target table
CREATE TABLE my_schema.my_optimised_table (
<columns you wish to be used or transformed>
)
PRIMARY KEY <primary keys that make sense to your ordering>
ORDER BY <order by keys that make sense to your queries>;

-- Create materialised view
CREATE MATERIALIZED VIEW my_schema.my_table_mv
TO my_schema.my_optimised_table
AS SELECT <columns you wish to be used or transformed> FROM my_schema.fivetran_table_name
```

代价是所有数据都存两份，而且源表的 schema 变更不会自动反映到目标表，需要手工管理。更多信息可以看 ClickHouse 文档里[物化视图与 projection 的对比](https://clickhouse.com/docs/managing-data/materialized-views-versus-projections)。

#### 考虑 Medallion 架构

由于表建好之后无法再改主键，所以有几种策略可以优化查询性能。可以考虑实现 Medallion 架构：Fivetran 把原始数据落到「bronze」层，再由你把它转换成按查询模式配好主键与排序键的「silver」和「gold」表。

![](https://clickhouse.com/uploads/fivetran_feb2026_image5_f073b52273.png)

[博客文章：用 ClickHouse 构建 Medallion 架构](https://clickhouse.com/blog/building-a-medallion-architecture-with-clickhouse)

借助 ClickHouse 物化视图，你可以在 Fivetran 同步的数据到达时自动做转换。去重记录、关联维表、构建聚合，都不需要外部工具。这样原始数据保持完整，便于调试或重处理，同时又能给最终用户提供干净、高性能的数据集。

#### 考虑用 Warehouses 隔离负载

如果你在跑重的分析查询，同时又有 Fivetran 摄入，可以考虑用 [ClickHouse Cloud 的 Warehouses](https://clickhouse.com/blog/introducing-warehouses-compute-compute-separation-in-clickhouse-cloud)，也就是我们的 compute-compute separation 架构。这个特性允许你创建多个共享同一份底层数据的计算服务，于是你可以拿一个服务专门承接 Fivetran 写入，另一个服务对外提供分析查询。

有了 Warehouses，你的 Fivetran 同步任务不会和仪表盘或临时查询抢资源；你还能为每个服务配置不同的扩缩容与空闲策略，比如让摄入服务保持小而常开，让分析服务在高峰时段自动扩容。

![](https://clickhouse.com/uploads/fivetran_feb2026_image9_36c5a276ec.png)

要配置 Warehouses，进入 ClickHouse Cloud 控制台，给现有 warehouse 添加一个 secondary service。然后你可以把 Fivetran destination 配到专用的写入服务上，同时让 [Hex](https://hex.tech/product/integrations/clickhouse/) 或 [Microsoft Power BI](https://learn.microsoft.com/en-us/power-query/connectors/clickhouse) 这类分析工具连到读服务。分步操作见 ClickHouse Cloud 的 [Warehouses 文档](https://clickhouse.com/docs/cloud/reference/warehouses#what-is-compute-compute-separation)。

## 理解 History Mode

[History Mode](https://www.fivetran.com/blog/history-mode-for-databases) 实现了渐变维度（SCD）Type 2——一种允许保留记录完整历史的数据仓库模式。它不就地更新行，而是每次变更都新建一行，给你一条完整轨迹，看清数据是如何演变的。

History Mode 最适合这些情况：

* 出于合规或调试需要审计追踪
* 想分析随时间变化的趋势
* 需要时点快照来做历史报表
* 业务需要比较记录变化前后的状态

### 示例：追踪客户状态变化

假设我们正在从某个 CRM 同步 `customer` 表。某客户的状态随时间从 `trial` → `active` → `churned` 变化。用 History Mode，我们会捕获每一个状态。

| id | name | status | _fivetran_active | _fivetran_start | _fivetran_end |
| :---- | :---- | :---- | :---- | :---- | :---- |
| 1 | Acme Corp | trial | FALSE | 2025-01-30 | 2025-02-14 |
| 1 | Acme Corp | active | FALSE | 2025-02-15 | 2025-12-24 |
| 1 | Acme Corp | churned | TRUE | 2025-12-25 | 9999-12-31 |

如果想查所有记录的最新状态，只要过滤出处于 active 的记录即可。

```sql
SELECT
	*
FROM
	customer_tbl
WHERE
	_fivetran_active = true
```

或者想拿到 2025 年 3 月 1 日那天的时点快照：

```sql
SELECT
	*
FROM
	customer_tbl
WHERE
	_fivetran_start <= '2025-03-01'
AND
	_fivetran_end > '2025-03-01'
```

或者拿到某个客户的全部变更：

```sql
SELECT
	*
FROM
	customer_tbl
WHERE
	id = 1
ORDER BY
	_fivetran_start
```

## 开始使用

### 前置条件

在配置 Fivetran destination 之前，你需要：

* 一个已创建的 ClickHouse Cloud 服务
* 一个拥有添加 destination 权限的 Fivetran 账户

### 创建专用用户（推荐）

建议为 Fivetran 创建一个专用账户。连上你的 ClickHouse Cloud 服务并执行。下面示例创建一个用户，并把所有权限授予该用户：

```sql
CREATE USER my_fivetran_user IDENTIFIED BY 'aPASSWORD123';

GRANT CURRENT GRANTS ON *.* TO fivetran_user;
```

如果需要，你也可以限制对特定数据库的访问。下面示例撤销对 `default` 数据库的访问：

```sql
REVOKE ALL ON default.* FROM fivetran_user;
```

### 连接信息

来收集 ClickHouse 服务的连接信息。在 ClickHouse Cloud 里点击 `Connect` 按钮就能看到。

![](https://clickhouse.com/uploads/fivetran_feb2026_image6_5c72a250a6.png)

把下面这些 host 记下来，下一步会用到。

![](https://clickhouse.com/uploads/fivetran_feb2026_image8_3ba7a82755.png)

### 配置 Destination

登录 Fivetran 之后，我们需要配置一个 destination。在左侧边栏里能找到 destinations 图标。在 destinations 视图里，你会看到已经建立的 connection。视图右上角有添加 destination 的按钮。

![](https://clickhouse.com/uploads/fivetran_feb2026_image2_0f1154a3c6.png)

找到 ClickHouse destination

最快的方式是在搜索框里输入 ClickHouse，然后选中该 destination。系统会让你给它起个名字，之后可以改。

最好配置一个专用用户，而不是用 `default` 用户。前置条件一节讲了如何创建用户并授权。如果你想创建一个名为 `fivetran_user`、拥有 `default` 用户的全部权限（[GRANT CURRENT GRANTS](https://clickhouse.com/docs/sql-reference/statements/grant#grant-current-grants-syntax)）并能访问所有数据库的用户，可以在 ClickHouse Cloud 控制台里执行下面的 SQL：

```sql

CREATE USER fivetran_user IDENTIFIED BY '<password>'; -- use a secure password generator

GRANT CURRENT GRANTS ON *.* TO fivetran_user;
```

用服务的 connect 弹窗里的 host 信息时，需要提供不带协议的 URI。如果连的是 ClickHouse Cloud，端口保持默认的 `9440`。

![](https://clickhouse.com/uploads/fivetran_feb2026_image7_81193bdc1f.png)

填写 ClickHouse Cloud 服务信息

### 配置 Connection

现在 ClickHouse destination 已经准备好接收数据，我们需要把源系统接入连接器，也就是建一个 Connection。从左侧边栏进入 Connections，用左上角的 add connection 按钮，就可以选择要写入 ClickHouse 实例的源系统。

![](https://clickhouse.com/uploads/fivetran_feb2026_image1_ea2e093109.png)

Fivetran 里可用的源连接

这个例子里，我打算把 Fivetran Log 数据加载进 ClickHouse，不过下面的表单展示了从 Salesforce 认证取数并写入 ClickHouse 的配置有多简单。

![](https://clickhouse.com/uploads/fivetran_feb2026_image3_edfe6526fe.png)

把 Salesforce 配成写入 ClickHouse 的源系统

保存并测试连接之后，你会进入 connection 页面，那里显示连接器的运行历史，以及包含运行详情的元数据（例如加载行数和性能耗时）。

![](https://clickhouse.com/uploads/fivetran_feb2026_image10_78d7c035e3.png)

连接器同步成功

## 即将推出：Schema 迁移与 GA

我们会继续与 Fivetran 团队合作，持续投入 ClickHouse Cloud 的 Fivetran destination，把连接器推进到 General Availability。我们准备实现一组操作，用来支持由 Fivetran connection 触发的高级 schema 变更。有了这些操作，你就能在 Fivetran 仪表盘里直接切换同步模式、修改 schema，而不需要对 destination 表做任何手工干预。

有功能需求？[在 GitHub 上提 issue](https://github.com/ClickHouse/clickhouse-fivetran-destination/issues)；我们很想知道什么能让这个连接器对你的场景更有价值。

## 准备好开始了吗？

ClickHouse Cloud 的 Fivetran destination 现已提供 Beta 版。要开始同步数据，这里还有一些资源可以看。

Fivetran 文档：

* [ClickHouse Destination](https://fivetran.com/docs/destinations/clickhouse)
* [ClickHouse Destination Setup Guide](https://fivetran.com/docs/destinations/clickhouse/setup-guide)
* [History Mode explained](https://fivetran.com/docs/core-concepts/sync-modes/history-mode)

---

## 立即上手

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 $300 免费额度。

[立即注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-74-get-started-today-sign-up&utm_blogctaid=74)

---

如果你有任何反馈、功能需求或问题，欢迎在 [Fivetran Destination for ClickHouse Cloud](https://github.com/ClickHouse/clickhouse-fivetran-destination) 仓库里[提 issue](https://github.com/ClickHouse/clickhouse-fivetran-destination/issues)。也别忘了在 [ClickHouse 社区 Slack](https://clickhousedb.slack.com/join/shared_invite/zt-2nvsplppi-I7FnTTjR9zCLAbOZnyqb4g) 里和大家分享你的实验和用例！

## 总结

- **History Mode 是这次 Beta 的核心**：用 SCD Type 2 换掉覆盖写，三列系统字段足以支撑时点快照、变更次数与审计三类查询；代价是表随变更次数增长，且查最新状态必须带 `_fivetran_active = true` 这类过滤条件。
- **性能的真正瓶颈在排序键**：源端没有主键时 Fivetran 只能用行 ID 或生成的 ID 作 `ORDER BY`，于是按业务列过滤会全表扫描。三条补救路径的成本顺序大致是 skip index < projection < 物化视图，但适用面正好相反。
- **projection 那条报错值得记住**：Replacing 系引擎加 projection 涉及 merge 时怎么去重，`deduplicate_merge_projection_mode` 的 `drop` 与 `rebuild` 是两种不同的正确性/性能取舍，不是随便挑一个。
- **结构化建议比调参更重要**：主键建表后不可改，所以 Medallion 分层（bronze 原样落、silver/gold 重建排序键）和 Warehouses 隔离写入与分析，往往比事后加索引更省事。
- **选型边界**：SaaS 应用用 Fivetran，TB/PB 级流式与对象存储用 ClickPipes；两者都不需要自建管道时，无代码体验的价值才真正体现。
- **还没到 GA**：schema 迁移与从仪表盘直接切换同步模式仍在开发中，目前改 schema 还需要在 destination 表上手工处理。

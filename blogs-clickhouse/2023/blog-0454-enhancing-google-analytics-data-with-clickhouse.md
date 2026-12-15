# 用 ClickHouse 增强 Google Analytics 数据

> 原文标题：Enhancing Google Analytics Data with ClickHouse
> 原文链接：https://clickhouse.com/blog/enhancing-google-analytics-data-with-clickhouse
> 发布日期：2023-11-15
> 原文作者：Dale McDiarmid

---

## 核心要点

- GA4 在四个维度上卡住了内容运营：**灵活性**（界面无法表达复杂问题）、**性能**（查询长期迟滞）、**采样**（大维度/长时间跨度查询返回抽样数据）、**数据保留**（默认 2 个月，最长 14 个月，再长需要每年 15 万美元的 360 版本）。
- 解法是把 GA4 数据经 **BigQuery 导出到 GCS 的 Parquet**，再用 `gcs()` 表函数或 **S3Queue** 表引擎导入 ClickHouse 的 `MergeTree` 表，查询与报表交给 **Superset**。
- 数据量其实很小：clickhouse.com 每日约 **13.6 万事件**，42 天未压缩数据约 **4.6 GiB**，ClickHouse 压到 **525 MiB**，压缩比 **8.88 倍**。
- 五个核心指标（总用户、活跃用户、新用户、回访用户、总会话）用 SQL 复刻后，与 GA4 的偏差在 **-0.84% 到 +1.03%** 之间，可接受。
- 所有查询在 **0.5 秒内**返回，处理约 **400 万行**；成本约 **每月 16.50 美元**（按每天活跃 2 小时、100 GiB 存储计算）。
- 按此压缩率外推，一个比 clickhouse.com 大 **100 倍**的站点也能在单个 Development Tier 实例里存下 **10 年**数据。

## 导读

本文回答一个很具体的问题：一家把 Google Analytics 当报表工具的公司，怎么在不想自己写 JS 埋点的前提下，把 GA4 的数据搬进 ClickHouse，做出又快又能无限保留的分析。作者的出发点很朴素——每月第二个周一要出博客内容报表，而 GA4 给不出「每篇博客自发布日起的阅读量分布」这种问题，还附带采样和 2 个月保留期。文章的结论不是「GA4 不好」，而是「采集留在 Google，查询和存储换掉」，并且给出了可复制的 SQL、schema 与成本核算。读完你能拿到一条完整的链路、五个对齐 GA4 指标的查询，以及一张低于 20 美元的账单。

---

![enhancing_google_analytics.png](https://clickhouse.com/uploads/enhancing_google_analytics_2fdabf3af3.png)

## 引言

Google Analytics 无处不在，而且是大多数市场部门做统计报表时的关键依赖。我加入 ClickHouse 时没有任何营销分析的经验，只是碰巧要定期写博客文章，所以长期以来都以为 Google Analytics（GA4）提供了一种快速、无缝的网站度量方式。因此，当被安排去汇报我们内容策略的成效——目的是确保我们生产的内容与你们这些用户相关——GA4 看起来是显然的起点。

带着一种天真的热情，我列了一组自认为在 GA4 里很好回答的问题，比如「每篇博客自发布之日起的阅读量分布是什么样」。我们的市场运营负责人 Adrian 用一种「客气」的方式告诉我：这个得花点时间才能做出来。意识到我们要每月汇报一次，而他又被更重要的事情占满，我主动提出用自己的时间来帮忙。

给博客表现做报表很快就成了我每个月最害怕的那一天。Google Analytics 有它的长处，尤其是集成和使用的简便性，但它在几个关键方面明显受限：数据保留、采样、性能和灵活性。与其在 GA4 里苦熬、继续害怕每个月的第二个周一，我们干脆立项，把全部 Google Analytics 数据搬到 ClickHouse，目标是做到灵活、快速、且可无限保留的分析。

在这篇文章里，我们会介绍自己的架构，希望同样受此折磨的同行能只用 ClickHouse 加几行 SQL，搭出自己「加强版」的 Google Analytics。最重要的是，用 ClickHouse Cloud 做到这一切每月花费不到 20 美元！

## GA4 的挑战

**灵活性。** Google Analytics 的强项是接入网站简单、查询界面简单。这种简单是有代价的，主要代价就是灵活性。界面好用但约束很强，限制了用户回答更复杂问题的能力，比如「博客按发布后天数的阅读量分布是什么」。我们的很多问题还需要外部数据集，比如阅读时长和博客主题。虽然我们常常能靠导出数据并用 [clickhouse local](https://clickhouse.com/blog/extracting-converting-querying-local-files-with-sql-clickhouse-local) 查询文件、或者用 GA4 的[数据导入功能](https://support.google.com/analytics/answer/3191589?hl=en#zippy=%2Cin-this-article)绕过去，但过程缓慢又费时。作为一个自认「半技术」的人，我渴望 SQL 的那种灵活性。

**性能。** clickhouse.com 流量很高——每天数万次访问。这个量看起来不少，但对我们在 ClickHouse 习惯的数据规模来说其实非常小。尽管如此，GA4 的界面总是迟滞，查询要等很久才加载出来。这让反复迭代查询变成一种极其折磨的体验。而作为一家习惯对数据做实时分析、响应时间以闪电计的公司，这种性能往好里说是令人沮丧，往坏里说会让我们不敢再对数据提新的问题。

**采样与即席查询。** 考虑到数据量相对很低，Google Analytics 里的查询经常提示数据被采样，这很令人意外。对我们来说，它表现为发起使用大量维度或跨越长时间范围的即席查询时（报表看起来更可靠）出现采样。GA4 提供了[绕开它的办法](https://support.google.com/analytics/answer/13331292?sjid=3850789083668214302-EU)，包括升级到 Google Analytics 360（每年 15 万美元！），或者干脆长时间等待结果。这两者我们都无法接受；而结果不可靠带来的挫败感尤其强烈——毕竟我们是 ClickHouse 用户，习惯了快速、精确的响应。

![ga_sampling.png](https://clickhouse.com/uploads/ga_sampling_7990a06a46.png)

**数据保留。** 默认情况下 GA4 只保留两个月数据。可以[延长到 14 个月](https://support.google.com/analytics/answer/7667196?hl=en)，更长周期则需要 360（同样是每年 15 万美元）。虽然我们目前还没有多年的数据，但希望能用两个以上的数据点来识别随时间变化的模式，比如季节性趋势。

![ga_data_retention.png](https://clickhouse.com/uploads/ga_data_retention_cccdce7754.png)

## 为什么用 ClickHouse 处理 Google Analytics 数据

虽然对我们来说 ClickHouse 是显然的选择（也是一次 dogfooding 演练），但它同时是 Web 分析事实上的数据库——「Click」这个字就来自 Click analytics，也就是这个数据库最初为之开发的那个类似 Google Analytics 的用例。

作为一个支持 SQL 的实时数据仓库，ClickHouse 提供了我们需要的查询灵活性。几乎我们所有的查询都能轻易表达成 SQL。ClickHouse 的字典（dictionary）也为整合外部数据源提供了完美方案，比如博客主题和阅读时长。

这些查询大多由聚合构成，而 ClickHouse 作为列式数据库正是为聚合优化的，能在数千亿行上提供亚秒级响应、且**不做**采样——远远超出我们在 GA4 见到的规模。

ClickHouse 支持大量集成，让报表生成更简单。除了[支持 MySQL 接口](https://clickhouse.com/blog/clickhouse-cloud-compatible-with-mysql)、从而可以使用 [Looker](https://clickhouse.com/docs/en/integrations/looker)、[Tableau](https://clickhouse.com/docs/en/integrations/tableau-online) 和 [QuickSight](https://clickhouse.com/docs/en/integrations/quicksight) 这类工具，对 Superset 和 Grafana 等工具的原生支持也提供了开源 BI 的体验。最后，我们相信原始数据会被 ClickHouse 很好地压缩，从而可能以极低成本无限期保留——尤其是 ClickHouse Cloud 使用对象存储。

## 内部数据仓库

到这一步就很明显了：我们能解决的不只是博客报表。我们的市场团队在汇报更广泛的站点指标时，也在遭受上面那些同样的挑战。

作为一家以数据驱动决策为傲的公司，我们本来就有一个[专门负责内部数据仓库的团队](https://clickhouse.com/blog/building-a-data-warehouse-with-clickhouse)。如果我们能找到一个简单的方式把数据暴露出去、并把大部分需要的查询提供出来，就可以复用他们现有的加载、管理和可视化技术。

> 虽然 ClickHouse 会是 Web 分析数据的理想存储，我们仍然想保留 GA4 与 Google Tag Manager 的数据采集能力。我们没兴趣自己写一套负责会话跟踪和数据采集的 JavaScript 库。理想情况下，我们只需要确保数据以合理的频率导出到 ClickHouse。

## 把数据从 GA4 拿出来

我们相信上面遇到的痛苦不是独有的，于是开始探索从 Google Analytics 导出数据的方式。Google 提供了[多种做法](https://analyticscanvas.com/4-ways-to-export-ga4-data/)，大多各有限制。看起来最好的方案是把数据导出到 BigQuery。相比 Data API 等其他方案，它有几个优势：

* 这样导出的原始数据不带采样。
* Google 允许每天最多导出 [100 万个事件](https://support.google.com/analytics/answer/9823238?sjid=16140205916940793336-EU#limits&zippy=%2Cin-this-article)，以[批处理方式写入每日表](https://support.google.com/analytics/answer/9823238?sjid=16140205916940793336-EU#step3&zippy=%2Cin-this-article)。这对我们够用，也低于我们当前的阈值。将来可能需要请 Google 提高上限。
* 数据除了每日导出，还可以[以流式模式写入 intraday 表](https://support.google.com/analytics/answer/9358801?sjid=16140205916940793336-EU#streaming)。intraday「实时」表通常比真实时间滞后几分钟。最重要的是，这个导出没有限制！不过它并不包含全部同样的事件（尽管遵循相同 schema）——某些查询因此无法在实时数据上执行。有趣的是，这反而打开了做实时看板的可能！

> 流式导出大约每 GB 数据 0.05 美元。1 GB 约等于 60 万个 Google Analytics 事件。对多数用户来说这应该微不足道。

这个连接的配置很简单且[文档完善](https://support.google.com/analytics/answer/9823238#zippy=%2Cin-this-article)，前提是你的 Google Cloud 账号已启用 BigQuery。

![big_query_ga.png](https://clickhouse.com/uploads/big_query_ga_e21dd2aa51.png)

那么显而易见的问题大概是：「为什么不直接用 BigQuery 做分析？」

**成本与性能。** 我们希望定期跑查询、做实时看板，尤其是能访问实时数据。BigQuery 很适合对复杂查询做即席分析，但它按扫描的数据量计费，成本不可预测。相反，ClickHouse Cloud 用一个小集群（例如 Development Tier 服务，每月不到 200 美元）以固定成本服务这些查询。此外，BigQuery 的查询通常有最低延迟。我们知道 ClickHouse 能提供毫秒级响应，也更适合这里的扁平 schema（只有两张表）和聚合密集的查询。关于 BigQuery 与 ClickHouse 差异的更多细节见[这里](https://clickhouse.com/blog/clickhouse-bigquery-migrating-data-for-realtime-queries)。

## 从 BigQuery 到 ClickHouse

数据如何在 BigQuery 与 ClickHouse 之间迁移，细节见我们的文档[这里](https://clickhouse.com/docs/en/migrations/bigquery)。概括来说，我们依赖两个调度查询把数据以 Parquet 导出到一个 GCS bucket：一个针对每日表（格式 `events_YYYYMMDD`），一个针对实时 intraday 表（格式 `events_intraday_YYYYMMDD`）。Parquet 是我们首选的导出格式，因为它压缩好、schema 结构化，并且 [ClickHouse 对其快速读取的支持极佳](https://clickhouse.com/blog/clickhouse-release-23-08)。之后用户可以用 cron 服务配合 [`gcs` 表函数](https://clickhouse.com/docs/en/sql-reference/table-functions/gcs)执行调度的 `INSERT INTO SELECT`，或者用最近发布的 [S3Queue](https://clickhouse.com/docs/en/engines/table-engines/integrations/s3queue) 把数据导入 ClickHouse。

![arch_bigquery_to_clickhouse.png](https://clickhouse.com/uploads/arch_bigquery_to_clickhouse_35fa7faa16.png)

{{< figure src="/images/posts/clickhouse/blog-0454-enhancing-google-analytics-data-with-clickhouse/01-flow.svg" caption="从 GA4 到 ClickHouse 的完整链路：Google 侧保留采集能力，BigQuery 负责按天落成事件表，Parquet 导出到 GCS 后由 gcs() 或 S3Queue 灌进 MergeTree，Superset 直接查表出看板。" >}}

我们下面给出这个架构的更多细节。

### BigQuery 导出

为了从 BigQuery 导出数据，我们依赖[调度查询](https://cloud.google.com/bigquery/docs/scheduling-queries)及其[导出到 GCS](https://cloud.google.com/bigquery/docs/exporting-data)的能力。

我们发现每日表大约在 GMT 下午 4 点才为前一天建好。这意味着一整天的数据至少 16 小时不可用。而整天的数据是一次性出现的，所以这一天最早的事件滞后可达 40 小时！这让 intraday 数据更加重要。为稳妥起见，我们在下午 6 点用下面这个 BigQuery 调度查询执行导出。BigQuery 的导出每天 50 TiB 以内免费，存储只有少量成本。

```sql
DECLARE export_path string;
DECLARE export_day DATE;
SET export_day = DATE_SUB(@run_date, INTERVAL 1 DAY);
SET export_path = CONCAT('gs://clickhouse-website/daily/', FORMAT_DATE('%Y%m%d', export_day),'-*.parquet');

EXECUTE IMMEDIATE format('EXPORT DATA OPTIONS ( uri = \'%s\', format = \'PARQUET\', overwrite = true) AS (SELECT * FROM `<cloud_project>.<dataset>.events_%s` ORDER BY event_timestamp ASC)', export_path,  FORMAT_DATE('%Y%m%d', export_day));
```

实时数据从 intraday 表的导出可以更频繁。目前我们把导出调度为每小时一次，每次导出最近 60 分钟的数据。不过我们把这个窗口做了偏移，以容忍事件延迟出现在 BigQuery 中的可能。虽然这个延迟通常不超过 4 分钟，为稳妥我们留了 15 分钟。因此每次导出实际导出的是 `now-75mins` 到 `now-15mins` 之间的全部行。下图是可视化示意：

![bigquery_export.png](https://clickhouse.com/uploads/bigquery_export_406c121cdb.png)

这个调度查询如下。

```sql
DECLARE
export_time_lower TIMESTAMP DEFAULT TIMESTAMP_SUB(@run_time, INTERVAL 75 MINUTE);
DECLARE
export_time_upper TIMESTAMP DEFAULT TIMESTAMP_SUB(@run_time, INTERVAL 15 MINUTE);

CREATE TEMP TABLE ga_temp AS
SELECT *
FROM `<cloud_project>.<dataset>.events_intraday_*` WHERE TIMESTAMP_MICROS(event_timestamp) > export_time_lower
  AND TIMESTAMP_MICROS(event_timestamp) <= export_time_upper;

EXPORT DATA
OPTIONS ( uri = CONCAT('gs://clickhouse-website/ga-', FORMAT_TIMESTAMP("%Y%m%d%H%M%S",TIMESTAMP_TRUNC(TIMESTAMP_SUB(CURRENT_TIMESTAMP(),INTERVAL 1 HOUR), HOUR), "UTC"), '_*.parquet'),
  format = 'PARQUET', overwrite = true) AS (


SELECT * FROM ga_temp ORDER BY event_timestamp ASC);
```

> 💡 **译注**：这里把导出窗口设成「75 分钟前到 15 分钟前」而不是「最近 60 分钟」，是为了对抗事件入库延迟——GA4 的事件落到 BigQuery 有几分钟的抖动，如果按整点切窗口，边界上的事件可能在两次导出之间被漏掉，于是宁可让窗口多覆盖 15 分钟。代价是相邻两次导出会有重叠行，落库后出现重复事件；本文用的是普通 `MergeTree`，并没有做去重，所以真正依赖精确行数时，要在查询侧（或换成去重引擎）自己处理，这也是文中指标用 `uniqExact` 做去重计数、并存在千分位误差的原因之一。

### Schema

每日表与 intraday 表的 schema 完全相同，文档见[这里](https://support.google.com/analytics/answer/7029846?hl=en&ref_topic=9359001&sjid=16140205916940793336-EU)。上面导出过程生成的 Parquet 文件 schema 可参考[这里](https://gist.github.com/gingerwizard/ef79bea99b6018ba0e1f70c0c117ed95)。我们把这个 schema 映射成下面这个 ClickHouse schema：

```sql
CREATE OR REPLACE TABLE default.ga_daily
(
	`event_date` Date,
	`event_timestamp` DateTime64(3),
	`event_name` String,
	`event_params` Map(String, String),
	`ga_session_number` MATERIALIZED CAST(event_params['ga_session_number'], 'Int64'),
	`ga_session_id` MATERIALIZED CAST(event_params['ga_session_id'], 'String'),
	`page_location` MATERIALIZED CAST(event_params['page_location'], 'String'),
	`page_title` MATERIALIZED CAST(event_params['page_title'], 'String'),
	`page_referrer`  MATERIALIZED CAST(event_params['page_referrer'], 'String'),
	`event_previous_timestamp` DateTime64(3),
	`event_bundle_sequence_id` Nullable(Int64),
	`event_server_timestamp_offset` Nullable(Int64),
	`user_id` Nullable(String),
	`user_pseudo_id` Nullable(String),
	`privacy_info` Tuple(analytics_storage Nullable(String), ads_storage Nullable(String), uses_transient_token Nullable(String)),
	`user_first_touch_timestamp` DateTime64(3),
	`device` Tuple(category Nullable(String), mobile_brand_name Nullable(String), mobile_model_name Nullable(String), mobile_marketing_name Nullable(String), mobile_os_hardware_model Nullable(String), operating_system Nullable(String), operating_system_version Nullable(String), vendor_id Nullable(String), advertising_id Nullable(String), language Nullable(String), is_limited_ad_tracking Nullable(String), time_zone_offset_seconds Nullable(Int64), browser Nullable(String), browser_version Nullable(String), web_info Tuple(browser Nullable(String), browser_version Nullable(String), hostname Nullable(String))),
	`geo` Tuple(city Nullable(String), country Nullable(String), continent Nullable(String), region Nullable(String), sub_continent Nullable(String), metro Nullable(String)),
	`app_info` Tuple(id Nullable(String), version Nullable(String), install_store Nullable(String), firebase_app_id Nullable(String), install_source Nullable(String)),
	`traffic_source` Tuple(name Nullable(String), medium Nullable(String), source Nullable(String)),
	`stream_id` Nullable(String),
	`platform` Nullable(String),
	`event_dimensions` Tuple(hostname Nullable(String)),
	`collected_traffic_source` Tuple(manual_campaign_id Nullable(String), manual_campaign_name Nullable(String), manual_source Nullable(String), manual_medium Nullable(String), manual_term Nullable(String), manual_content Nullable(String), gclid Nullable(String), dclid Nullable(String), srsltid Nullable(String)),
	`is_active_user` Nullable(Bool)
)
ENGINE = MergeTree
ORDER BY (event_timestamp, event_name, ga_session_id)
```

这个 schema 是我们的初始版本，用户可能想自行调整。通常用户会希望把这批数据以视图的形式呈现给业务用户以便消费，或者物化特定列，让访问在语法上更简单（也更快）——比如上面我们物化了 `ga_session_id`、`page_location`、`page_title` 和 `page_referrer` 这几列。

我们的排序键是按自己的访问模式、并结合[下面这些查询](https://docs.google.com/document/d/1qL6oif0NC3b7fs9YuzmoTc_maiwV05jMNL68R2AKtsw/edit#heading=h.7m4ejl5rqmsc)选定的。

> 有经验的 ClickHouse 用户会注意到这里用了 `Nullable`，而在 ClickHouse 里这通常是表示空值的低效方式。我们目前保留它们，是因为把 `event_params` 转换成更易访问的 `Map(String,String)` 时需要用到。将来我们计划[为 Parquet 文件增加 schema 提示](https://github.com/ClickHouse/ClickHouse/issues/56271)，从而可以关闭 Parquet 列默认可为空的行为，即 `schema_inference_make_columns_nullable = 0`。不过考虑到 ClickHouse 这边的数据量很小，我们预计 `Nullable` 的开销微乎其微。

我们可以用 `gcs` 函数配合下面的 `INSERT INTO SELECT`，把 Parquet 文件里的数据插入这个 schema。这个语句对两张表都一样。

```sql
INSERT INTO ga_daily SELECT
  event_date::Date as event_date,
  fromUnixTimestamp64Micro(event_timestamp) as event_timestamp,
  ifNull(event_name, '') as event_name,
  mapFromArrays(
	arrayMap(x -> x.1::String, event_params),
	arrayMap(x -> arrayFilter(val -> isNotNull(val),array(untuple(x.2:: Tuple(string_value Nullable(String), int_value Nullable(String), float_value Nullable(String), double_value Nullable(String))))::Array(Nullable(String)))[1], event_params)
  )::Map(String, String) as event_params,
  fromUnixTimestamp64Micro(ifNull(event_previous_timestamp,0)) as event_previous_timestamp,
  event_bundle_sequence_id,
  event_server_timestamp_offset,
  user_id,
  user_pseudo_id,
  privacy_info,
  fromUnixTimestamp64Micro(ifNull(user_first_touch_timestamp,0)) as user_first_touch_timestamp,
  device,
  geo,
  app_info,
  traffic_source,
  stream_id,
  platform,
  event_dimensions,
  collected_traffic_source,
  is_active_user
FROM  gcs('https://storage.googleapis.com/clickhouse-website/ga-*.parquet','<key>','<secret>')
```

这里大部分列都是直接映射。不过我们把 `event_params` 列从 `Array(Tuple(key Nullable(String), value Tuple(string_value Nullable(String), int_value Nullable(Int64), float_value Nullable(Float64), double_value Nullable(Float64))))` 这个格式转换成了 `Map(String,String)`，让查询在语法上更简单。

### 从 GCS 到 ClickHouse

我们的内部数据仓库[有自己的定制加载机制](https://clickhouse.com/blog/building-a-data-warehouse-with-clickhouse)，而 ClickHouse 用户可以用调度的 `INSERT INTO SELECT`（例如[用简单的 cron](https://clickhouse.com/blog/clickhouse-bigquery-migrating-data-for-realtime-queries#scheduling-data-import) 或 [Cloud Scheduler](https://cloud.google.com/scheduler)），或者用最近[发布的 S3Queue 表引擎](https://clickhouse.com/docs/en/engines/table-engines/integrations/s3queue)来复现上面的架构。我们在下面演示：

```sql
CREATE TABLE ga_queue
ENGINE = S3Queue('https://storage.googleapis.com/clickhouse-website/daily/*.parquet', '<key>', '<secret>', 'Parquet')
SETTINGS mode = 'unordered', s3queue_enable_logging_to_s3queue_log=1, s3queue_tracked_files_limit=10000

CREATE MATERIALIZED VIEW ga_mv TO ga_daily AS
SELECT
  event_date::Date as event_date,
  fromUnixTimestamp64Micro(event_timestamp) as event_timestamp,
  ifNull(event_name, '') as event_name,
  mapFromArrays(
	arrayMap(x -> x.1::String, event_params),
	arrayMap(x -> arrayFilter(val -> isNotNull(val),array(untuple(x.2:: Tuple(string_value Nullable(String), int_value Nullable(String), float_value Nullable(String), double_value Nullable(String))))::Array(Nullable(String)))[1], event_params)
  )::Map(String, String) as event_params,
  fromUnixTimestamp64Micro(ifNull(event_previous_timestamp,0)) as event_previous_timestamp,
  event_bundle_sequence_id,
  event_server_timestamp_offset,
  user_id,
  user_pseudo_id,
  privacy_info,
  fromUnixTimestamp64Micro(ifNull(user_first_touch_timestamp,0)) as user_first_touch_timestamp,
  device,
  geo,
  app_info,
  traffic_source,
  stream_id,
  platform,
  event_dimensions,
  collected_traffic_source,
  is_active_user
FROM ga_queue
```

关于这个能力的更多示例见[这里](https://clickhouse.com/blog/clickhouse-release-23-08#streaming-consumption-from-s3-sergei-katkovskiy-kseniia-sumarokova)。

将来我们还计划支持用 [ClickPipes](https://clickhouse.com/blog/clickpipes-is-generally-available?loc=eyebrow) 从对象存储增量加载数据：这是 ClickHouse Cloud 的原生数据摄入服务引擎，让加载数据简单到只需点几下按钮。

## 查询

把全部数据搬到 ClickHouse 的主要顾虑之一，是能不能用 Google 在导出里提供的原始数据复刻出 Google Analytics 给出的指标。虽然 Google [记录了一些查询](https://support.google.com/analytics/answer/9037342?hl=en&ref_topic=9359001&sjid=16140205916940793336-EU#zippy=%2Cin-this-article)，但并没有给出标准报表概念（新用户、活跃用户、总用户、回访用户、总会话）的等价查询。要让市场团队用上 ClickHouse 方案，我们需要能给出与历史报表可比数字的查询。

下面的查询展示了我们目前使用的写法，以及它们相对 GA4 报告数字的误差。这个差异是在一个月周期上算出来的。注意并非所有查询都能在实时 intraday 数据上运行，因为某些需要的列没有提供。我们在下面做了标注。

| **指标** | **ClickHouse 查询** | **与 GA4 的差异** | **intraday 是否支持** |
|----------|---------------------|-------------------|-----------------------|
| 总用户 | `SELECT event_date, uniqExact(user_pseudo_id) AS total_users FROM ga_daily WHERE event_name = 'session_start' GROUP BY event_date ORDER BY event_date ASC` | -0.71% | 是 |
| 活跃用户 | `SELECT event_date, uniqExact(user_pseudo_id) AS active_users FROM ga_daily WHERE ((event_name = 'session_start') AND is_active_user) OR (event_name = 'first_visit') GROUP BY event_date ORDER BY event_date ASC` | -0.84% | 否，`is_active_user` 无值 |
| 新用户 | `SELECT event_date, count() AS new_users FROM ga_daily WHERE event_name = 'first_visit' GROUP BY event_date ORDER BY event_date ASC` | 0% | 是 |
| 回访用户 | `SELECT event_date, uniqExact(user_pseudo_id) AS returning_users FROM ga_daily WHERE (event_name = 'session_start') AND is_active_user AND (ga_session_number > 1 OR user_first_touch_timestamp < event_date) GROUP BY event_date ORDER BY event_date ASC` | +1.03% | 否，`is_active_user` 无值 |
| 总会话 | `SELECT event_date, uniqExact(ga_session_id, '_', user_pseudo_id) AS session_id FROM ga_daily GROUP BY event_date ORDER BY event_date ASC` | -0.56% | 是 |

我们会继续尝试缩小上面这些差异，但在推进后续报表时，这些差异已被认为可以接受。也欢迎大家对上述查询提出改进。

## 验证这套方案

我们的数据被加载进内部数据仓库，那里托管着许多数据集并拥有可观资源，因此很难精确评估运行这套 ClickHouse 增强版 GA 方案的成本。不过我们的初始测试是在一个 ClickHouse Cloud Development tier 服务上完成的。这个服务存储上限 1 TiB，两个节点合计 4 vCPU 和 16 GiB RAM，对多数组织而言运行上面这套方案绰绰有余。

下面我们基于这个服务给出运行该方案可能的成本，并评估能够存储多少 GA4 数据。我们也会展示查询性能依然非常快。我们的样本数据覆盖 42 天。

### 压缩

```sql
SELECT
	table,
	formatReadableQuantity(sum(rows)) AS total_rows,
	round(sum(rows) / 42) AS events_per_day,
	formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
	formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
	round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.parts
WHERE (table LIKE 'ga_daily') AND active
GROUP BY table
ORDER BY sum(rows) ASC

┌─table────┬─total_rows───┬─events_per_day─┬─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ ga_daily │ 5.75 million │      	136832 │ 525.34 MiB  	│ 4.56 GiB      	│  8.88 │
└──────────┴──────────────┴────────────────┴─────────────────┴───────────────────┴───────┘

1 row in set. Elapsed: 0.008 sec.
```

上面显示 42 天的数据未压缩约 4.6 GiB，每天约 13.5 万个事件。但磁盘上的空间被压缩到只有 525 MiB。我们假设 intraday 表占用类似的空间。这样推算，一个 Development Tier 服务理论上能存 `(1048576/(525*2)) * 421` = 420429 天，也就是 1100 年的 GA4 数据。对我们这个用例大概是足够了！*

**用户可以根据每天的事件数自行外推上面的结论。即使是一个比 clickhouse.com 大 100 倍的站点，也应该能在单个 Development Tier 实例里托管 10 年的数据。**

_*这是在进一步做 schema 优化（例如去掉 `Nullable`）之前的数字。_

### 查询性能

GA4 的 BigQuery 导出服务不支持历史数据导出。这使我们在现阶段无法做大规模的查询测试（后续会基于真实使用情况分享），下面这些查询因此被限制在 42 天（也就是我们开始把数据从 BigQuery 搬到 ClickHouse 以来的时间）。这对我们够用，因为大部分查询覆盖一个月，分析历史趋势的查询比较少见。下面的查询针对网站 `blog` 区域、2023 年 10 月的总用户、回访用户和新用户，按天分组。

**总用户**

```sql
SELECT
	event_date,
	uniqExact(user_pseudo_id) AS total_users
FROM ga_daily
WHERE (event_name = 'session_start') AND ((event_timestamp >= '2023-10-01') AND (event_timestamp <= '2023-10-31')) AND (page_location LIKE '%/blog/%')
GROUP BY event_date
ORDER BY event_date ASC

31 rows in set. Elapsed: 0.354 sec. Processed 4.05 million rows, 535.37 MB (11.43 million rows/s., 1.51 GB/s.)
Peak memory usage: 110.98 MiB.
```

**回访用户**

```sql
SELECT event_date, uniqExact(user_pseudo_id) AS returning_users
FROM ga_daily
WHERE (event_name = 'session_start') AND is_active_user AND (ga_session_number > 1 OR user_first_touch_timestamp < event_date) AND ((event_timestamp >= '2023-10-01') AND (event_timestamp <= '2023-10-31')) AND (page_location LIKE '%/blog/%')
GROUP BY event_date
ORDER BY event_date ASC

31 rows in set. Elapsed: 0.536 sec. Processed 4.05 million rows, 608.24 MB (7.55 million rows/s., 1.13 GB/s.)
Peak memory usage: 155.48 MiB.
```

**新用户**

```sql
SELECT event_date, count() AS new_users
FROM ga_daily
WHERE event_name = 'first_visit' AND ((event_timestamp >= '2023-10-01') AND (event_timestamp <= '2023-10-31')) AND (page_location LIKE '%/blog/%')
GROUP BY event_date
ORDER BY event_date ASC

31 rows in set. Elapsed: 0.320 sec. Processed 4.05 million rows, 411.97 MB (12.66 million rows/s., 1.29 GB/s.)
Peak memory usage: 100.78 MiB.
```

上面显示所有查询都在 0.5 秒内返回。我们表的排序键还可以进一步优化，用户也可以自由使用[物化视图](https://youtu.be/QUigKP7iy7Y?si=LOixamLYk93k1Yh6)和[投影](https://clickhouse.com/blog/clickhouse-faster-queries-with-projections-and-primary-indexes)等特性，在需要时进一步提升性能。

### 成本

在下面的报价中，我们假设使用约 100 GiB 存储，即容量的 10%。这实际上相当于 clickhouse.com 约 110 年的数据、10 倍规模站点 10 年的数据，或者 100 倍规模站点 1 年的保留期。现实中，如前面所示，由于 ClickHouse Cloud 使用对象存储，存储只占总成本中可以忽略的一小部分，更大的站点也能轻松存多年、总额仍低于 20 美元。

我们假设集群每天总共活跃 2 小时。这应该足够每小时加载一次 intraday 数据、做每日导出，再加上好奇的市场部门做的即席查询。如下所示，较大的每日导出可以在 5 秒内插入完成。

注意如果用到全部 1 TiB 存储，每月最高花费 193 美元。现实中集群不使用时就会闲置（只产生存储费用），从而降低成本。

```sql
INSERT INTO ga_daily SELECT
	...
FROM gcs('https://storage.googleapis.com/clickhouse-website/daily/20231009-000000000000.parquet', '<key>', '<secret>')

0 rows in set. Elapsed: 5.747 sec. Processed 174.94 thousand rows, 15.32 MB (30.44 thousand rows/s., 2.67 MB/s.)
```

**每小时计算成本：** 0.2160 美元
**每月存储成本：** 35.33 美元 * 0.1 = 3.53 美元
**每天活跃小时数：** 2

**总成本：**（每天 2 小时 * 0.2160 * 30 天）+ 3.53 = 16.50 美元

**也就是说，用 ClickHouse 跑增强版 Google Analytics 每天只要 16 美元！**

（注：原文此处写 "That's $16 a day"，但按上文算式其实应为每月 16.50 美元，属原文笔误，此处如实保留原文表述。）

这里还有一些额外成本，我们认为可以忽略不计，包括：

* 从 GA4 导出到 BigQuery 的费用。每 GB 数据 0.05 美元。1 GB 约等于 60 万个 Google Analytics 事件，即上面样本数据的 5 倍。因此我们认为可以忽略，即使是 10 倍规模的站点也不到 1 美元。
* 数据在 BigQuery 中的存储。前 [1 TiB 每月免费](https://cloud.google.com/bigquery/pricing)，之后按需定价约每 TiB 6 美元。按上述数据量，用户不应产生这项费用；如果担心，可以[让 BigQuery 在 N 天后过期数据](https://cloud.google.com/bigquery/docs/managing-tables#updating_a_tables_expiration_time)。

## 可视化

ClickHouse 支持从 Tableau 到 QuickSight 的大量可视化工具。对我们的内部数据仓库，我们使用 Superset 和[官方 ClickHouse 连接器](https://clickhouse.com/docs/en/integrations/superset)。凭借种类繁多的可视化选项，我们发现这是一个优秀的方案，完全够用。我们确实建议把表暴露为[物理数据集（physical dataset）](https://preset.io/blog/understanding-superset-semantic-layer/#physical-vs-virtual-datasets)，这样查询可以由 Superset 组合，并在看板上对 schema 里的所有列加筛选。下面是我们展示的几个可视化示例。

**总览看板**

![overview_dashboard_ga_clickhouse.png](https://clickhouse.com/uploads/overview_dashboard_ga_clickhouse_1b6df5f6ff.png)

**最受欢迎的博客文章随时间的变化**

![top_blogs_over_time_ga_clickhouse.png](https://clickhouse.com/uploads/top_blogs_over_time_ga_clickhouse_f5d2e2f864.png)

**主要流量来源**

![top_traffic_sources_ga_clickhouse.png](https://clickhouse.com/uploads/top_traffic_sources_ga_clickhouse_1e2be9d79f.png)

## 下一步

我们剩下的工作主要是确保内部数据仓库里有可用于丰富分析的数据集。比如很多页面被归了主题，我们就可以基于这份数据做使用情况分析。这类数据很小，主要在查询时做查找。等我们能在 CMS 里优雅地暴露它之后，计划用字典（dictionary）来管理。

> 字典为我们提供了一种内存中的键值对表示，针对低延迟查找查询做了优化。我们可以用这种结构普遍提升查询性能，尤其是 JOIN——当 JOIN 的一侧是能放进内存的查找表时收益最大。更多细节见[这里](https://clickhouse.com/blog/faster-queries-dictionaries-clickhouse)。

最后，考虑到不是所有人都习惯 SQL，也本着「一切都要变成生成式 AI 才算酷、才值得做」的精神，我决定开个副业项目，看看能不能用自然语言回答 Google Analytics 的问题。想象一个世界：你只要输入「给我看看过去一年里关于 X 的页面的新用户趋势」，就魔法般地出现一张图。是的，很野心勃勃，也许像童话。敬请期待。

## 结论

我们展示了一种简单的方式，用 ClickHouse 增强 Google Analytics 数据，从而以每月不到 20 美元的成本获得灵活、快速、可无限保留的分析能力。

---

## 总结

- **分工要划清**：GA4 与 Google Tag Manager 继续负责采集（自研 JS 埋点没有意义），ClickHouse 接手存储与查询。这条边界的价值在于「不重复造轮子」，也意味着前端零改动。
- **BigQuery 是中转站而非终点**：导出到 GCS 的 Parquet 才是稳定的中间格式——压缩好、schema 结构化、ClickHouse 读得快；`gcs()` 表函数适合定时批导，S3Queue 适合持续增量。
- **两个导出任务要区别对待**：每日表滞后约 16 小时（最坏事件滞后 40 小时），intraday 表延迟几分钟且无条数上限，但缺列（如 `is_active_user`），所以实时看板能覆盖的指标是每日表的子集。
- **schema 设计上做了两处取舍**：把 `event_params` 从嵌套 Tuple 数组压成 `Map(String,String)` 换取查询简洁；物化 `ga_session_id`、`page_location`、`page_title` 等高频列换取更快访问。代价是 `Nullable` 较多——数据量小的时候可以接受，数据涨起来要记得关掉 `schema_inference_make_columns_nullable`。
- **复刻指标必然有误差**：五个核心指标与 GA4 的偏差在 -0.84% 到 +1.03%，来源是会话切分与 `is_active_user` 的判定差异。做报表时要先确认这个误差落在业务可接受区间，而不是默认一致。
- **成本模型的关键是「闲置」**：ClickHouse Cloud 按活跃时长计费，集群不用时会闲置（只剩存储费），所以每月 16.50 美元的估算成立的前提是每天只活跃 2 小时——把定时的导出任务排在一起，别让它 24 小时常开。

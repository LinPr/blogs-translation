# ClickPy 的行数突破一万亿

> 原文标题：ClickPy reaches one trillion rows
> 原文链接：https://clickhouse.com/blog/clickpy-one-trillion-rows
> 发布日期：2024-08-27
> 原文作者：ClickHouse

---

## 核心要点

- ClickPy 的主表行数突破 **1 万亿**，对应 PyPI 上 1 万亿次包下载；此时这个服务上线约 **9 个月**。
- 建库只做三张基础表：`countries`、`projects`、`pypi`。明细只写进 `pypi`，常见查询模式各落一张下游表，由物化视图在插入时自动聚合填充。
- 首次导入的 **6000 亿**行来自 BigQuery 导出的 GCS Parquet 文件，用 `s3()` 表函数一条 `INSERT INTO ... SELECT` 灌进来；之后每小时有 cron 做增量导出，再由 ClickLoad 的 worker 写入。
- 只读 `play` 用户可直连 `clickpy-clickhouse.clickhouse.com`，但单次查询有 **100 亿行**读取上限——所以别直接查 `pypi` 原表。
- 达成 1 万亿里程碑之后，又有 **360 亿**行被灌入，数据还在持续增长。

## 导读

这篇是 ClickPy 的阶段性战报，也是一份「如何在 ClickHouse 上搭一个面向公众的万亿行实时分析服务」的工程笔记。作者从建模、导入、前端、查询四层讲清了关键取舍：原始明细表只负责写入和聚合源头，检索靠物化视图预先算好的下游表，国家名这类查表数据交给字典，前端每个图表都能一键跳回带参数的 Play UI 看它背后的 SQL。读完可以拿到一套可复用的分层建模范式，以及「为什么不该让用户直接扫明细表」的具体数字依据。

---

[PyPi](https://pypi.org/)（Python Package Index）是 Python 语言的软件仓库。它处在整个 Python 生态的中心，各种库每天被下载接近 20 亿次。

这些下载的元数据可以在 BigQuery 里访问。做临时分析没问题，但我们想做一个面向用户的服务，让用户自己探索关注的包。

于是有了 [ClickPy](https://clickpy.clickhouse.com/)：一个构建在 ClickHouse 之上的免费服务，让你对 PyPI 包下载做实时分析。代码同样开源，[在 GitHub 上](https://github.com/ClickHouse/clickpy)可以拿到，你可以把整个服务跑在本地。

![ClickPy 首页](https://clickhouse.com/uploads/0_Google_Keep_1_fa9128f2fa.png)

ClickPy 已经上线约 9 个月，几周前数据库里的主表超过了 **1 万亿行**，代表各种库总共被下载了 1 万亿次。

这篇文章会讲我们怎么把这个应用搭起来，以及怎么处理这么大的数据集。

## 数据建模

这个项目包含三大类实体的数据：

* Countries —— 国家名与国家代码。
* Projects —— 每个 PyPI 项目的元数据。
* Downloads —— 每次项目安装的元数据。

我们为每一类数据建一张表，分别叫 `countries`、`projects` 和 `pypi`。

`pypi` 的数据量最大，因为每一次下载就是一行，而行数非常庞大！因此我们会针对常见查询模式建下游表，并配上对应的物化视图来填充这些表。下图是我们会创建的所有表：

![ClickPy 表结构](https://clickhouse.com/uploads/Click_Py_1_Trillion_Rows_Banner_1_f5d4a623f9.png)

ClickHouse 还支持字典（dictionary），这是存在内存里的键值对，适合放参考数据。我们会为国家建一个字典，把国家代码映射到国家名；再为项目建一个字典，把项目名映射到最后更新时间。

## 数据导入

项目和下载的底层数据都在 BigQuery 里。但导出这批数据要花好几个小时，所以我们先把数据导出成 Parquet 文件放到 Google Cloud Storage bucket 里。[导出用的查询](https://github.com/ClickHouse/clickpy?tab=readme-ov-file#exporting-data)在 ClickPy 的 GitHub 仓库里可以找到。

然后我们把数据导入两张表：`projects` 和 `pypi`。这里不展开建表的查询，你可以在[这个文件里找到它们](https://github.com/ClickHouse/clickpy/blob/a2d71004cb30e67c703741e50ccb6d8b1d0a0066/ClickHouse.md?plain=1#L471)。

导入项目数据用下面这条查询：


```sql
INSERT INTO projects
SELECT *
FROM s3(
'https://storage.googleapis.com/clickhouse_public_datasets/pypi/packages/packages-*.parquet'
)
```

导入下载数据用下面这条：

```sql
INSERT INTO pypi
SELECT timestamp::Date as date, country_code, project, file.type as type,
       installer.name as installer,
       arrayStringConcat(arraySlice(splitByChar('.', python), 1, 2), '.') as python_minor,
       system.name as system, file.version as version
FROM s3(
  'https://<bucket>/file_downloads-00000000001*.parquet',
  'Parquet',
  'timestamp DateTime64(6), country_code LowCardinality(String), url String, project String, `file.filename` String, `file.project` String, `file.version` String, `file.type` String, `installer.name` String, `installer.version` String, python String, `implementation.name` String, `implementation.version` String, `distro.name` String, `distro.version` String, `distro.id` String, `distro.libc.lib` String, `distro.libc.version` String, `system.name` String, `system.release` String, cpu String, openssl_version String, setuptools_version String, rustc_version String,tls_protocol String, tls_cipher String')
WHERE python_minor != '' AND system != ''
SETTINGS input_format_null_as_default = 1,
         input_format_parquet_import_nested = 1

```

前 6000 亿行就是用这个脚本灌进去的。之后我们有一个[每小时运行的 cron 任务](https://github.com/ClickHouse/ClickLoad#running)，把上次运行以来新增的行抽出来，同样导出成 Parquet 文件。然后有一些 worker 接住这些 Parquet 文件并写入 ClickHouse。做这件事的工具叫 ClickLoad，细节可以看[这篇博客](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part3)。

![ClickPy 导入流程](https://clickhouse.com/uploads/Click_Py_1_Trillion_Rows_Banner_af6fbffea7.png)

最后，国家数据来自一个 CSV 文件，用下面这条查询导入：

```sql
INSERT INTO pypi.countries
SELECT name,  `alpha-2` AS code
FROM url(
'https://gist.githubusercontent.com/gingerwizard/963e2aa7b0f65a3e8761ce2d413ba02c/raw/4b09800f48d932890eedd3ec5f7de380f2067947/country_codes.csv'
)
```

再看一个物化视图，它负责把数据填进下游表之一。在 ClickHouse 里，物化视图就是一段 SQL，每当有行插入上游表时执行。

```sql
CREATE MATERIALIZED VIEW pypi.pypi_downloads_per_day_by_version_by_system_mv
TO pypi.pypi_downloads_per_day_by_version_by_system (
  `date` Date,
  `project` String,
  `version` String,
  `system` String,
  `count` Int64
) AS
SELECT date, project, version, system, count() AS count
FROM pypi.pypi
GROUP BY date, project, version, system
```

上面建模一节里提到的每一张下游表，都配一个这样的物化视图。

> 💡 **译注**：为什么明细表之外还要再铺一层物化视图？因为 `pypi` 是按「一次下载一行」存的，任何带聚合的查询都要扫过巨量行，而公开服务的预算里根本扫不起。物化视图把 `count()` 这类聚合挪到了插入那一刻——写入时多算一点，换查询时少扫几个数量级。代价是维度只能按预先定义好的组合固定下来，用户一旦换个分组维度，查询还是得回落到明细表。这也是为什么后面 `SHOW TABLES` 里会出现那么多张 `pypi_downloads_per_day_by_version_by_*` 表：维度组合是穷举出来的，不是运行时算出来的。

{{< figure src="/images/posts/clickhouse/blog-0398-clickpy-one-trillion-rows/01-flow.svg" caption="ClickPy 的写入与预聚合链路：BigQuery 导出成 GCS 上的 Parquet，用 s3() 表函数灌进 pypi 明细表，物化视图在插入时就把聚合结果写进各下游表。" >}}

## ClickPy 的前端

ClickPy 的前端用 Next.JS 和 React 写。应用代码[同样在 GitHub 仓库里](https://github.com/ClickHouse/clickpy/tree/main/src)。

首页给出所有页面的概览，展示新兴的仓库、很久没更新但依然热门的仓库、最近的发布等等。你可以点进任何一个被链接的项目：

![项目浏览](https://clickhouse.com/uploads/1_browser_projects_d0c5e7bb1f.png)

或者直接在搜索框里搜你关心的项目。

![搜索](https://clickhouse.com/uploads/2_Google_Keep_2_d6964cc26a.png)

来看 [openai](https://clickpy.clickhouse.com/dashboard/openai) 这个库，它用来调用 OpenAI 的 API。搜 `openai` 并点第一个结果，会看到这样一个页面：

![openai 面板](https://clickhouse.com/uploads/3_Google_Keep_3_77f7387d6b.png)

页面顶部是从 GitHub 拉来的一些数据，下面就是下载统计。每个组件上都有个箭头按钮，点了会打开 Play UI，并把这个组件背后的查询预填好。

比如点「Top Versions」那张图上的按钮，会看到[这条查询](https://clickpy-clickhouse.clickhouse.com/play?user=play&url=https://clickpy-clickhouse.clickhouse.com?param_package_name%3Dopenai%26param_min_date%3D2011-01-01%26param_max_date%3D2024-08-20#U0VMRUNUCiAgICAgICAgICAgIHZlcnNpb24gQVMgbmFtZSwKICAgICAgICAgICAgc3VtKGNvdW50KSBBUyB2YWx1ZQogICAgICAgIEZST00gcHlwaS5weXBpX2Rvd25sb2Fkc19wZXJfZGF5X2J5X3ZlcnNpb24KICAgICAgICBXSEVSRSAoZGF0ZSA+PSB7bWluX2RhdGU6U3RyaW5nfTo6RGF0ZTMyKSBBTkQgKGRhdGUgPCB7bWF4X2RhdGU6U3RyaW5nfTo6RGF0ZTMyKSBBTkQgKHByb2plY3QgPSB7cGFja2FnZV9uYW1lOlN0cmluZ30pIAogICAgICAgICAgICBBTkQgMT0xIEFORCAxPTEgQU5EIDE9MQogICAgICAgIEdST1VQIEJZIHZlcnNpb24gT1JERVIgQlkgdmFsdWUgREVTQyBMSU1JVCA2)：

![Top Versions 对应的查询](https://clickhouse.com/uploads/4_Google_Keep_4_f1f0dd500f.png)


截至本文写作时，OpenAI 库的最新版本是 1.41.0，但下载量最高的却是 2023 年 9 月首次发布的某个版本。

## 查询数据

除了用 Play UI，如果你想直接查数据，可以用只读的 `play` 用户通过 ClickHouse Client 连上来：

```sql
./clickhouse client \
  -h clickpy-clickhouse.clickhouse.com \
  --user play --secure \
  --database pypi
```

执行下面这条可以看到可查询的表清单：

```sql
SHOW TABLES

┌─name─────────────────────────────────────────────────────────────────┐
│ countries                                                            │
│ countries_dict                                                       │
│ last_updated_dict                                                    │
│ projects                                                             │
│ pypi                                                                 │
│ pypi_downloads                                                       │
│ pypi_downloads_by_version                                            │
│ pypi_downloads_by_version_mv                                         │
│ pypi_downloads_max_min                                               │
│ pypi_downloads_max_min_mv                                            │
│ pypi_downloads_mv                                                    │
│ pypi_downloads_per_day                                               │
│ pypi_downloads_per_day_by_version                                    │
│ pypi_downloads_per_day_by_version_by_country                         │
│ pypi_downloads_per_day_by_version_by_country_mv                      │
│ pypi_downloads_per_day_by_version_by_file_type                       │
│ pypi_downloads_per_day_by_version_by_file_type_mv                    │
│ pypi_downloads_per_day_by_version_by_installer_by_type               │
│ pypi_downloads_per_day_by_version_by_installer_by_type_by_country    │
│ pypi_downloads_per_day_by_version_by_installer_by_type_by_country_mv │
│ pypi_downloads_per_day_by_version_by_installer_by_type_mv            │
│ pypi_downloads_per_day_by_version_by_python                          │
│ pypi_downloads_per_day_by_version_by_python_by_country               │
│ pypi_downloads_per_day_by_version_by_python_by_country_mv            │
│ pypi_downloads_per_day_by_version_by_python_mv                       │
│ pypi_downloads_per_day_by_version_by_system                          │
│ pypi_downloads_per_day_by_version_by_system_by_country               │
│ pypi_downloads_per_day_by_version_by_system_by_country_mv            │
│ pypi_downloads_per_day_by_version_by_system_mv                       │
│ pypi_downloads_per_day_by_version_mv                                 │
│ pypi_downloads_per_day_mv                                            │
│ pypi_downloads_per_month                                             │
│ pypi_downloads_per_month_mv                                          │
└──────────────────────────────────────────────────────────────────────┘
```

单次查询的读取上限是 100 亿行，所以大概不该去查 `pypi` 表——很容易就超了。

其他表的行数少得多，比如我们可以写这样一条查询，算 pandas 最近 10 天的下载量，顺便画个小柱状图：

```sql
WITH downloadsPerDay AS (
   SELECT date, sum(count) AS count
   FROM pypi.pypi_downloads_per_day
   WHERE (date >= (now() - (((10 * 24) * 60) * 60))) AND (project = 'pandas')
   GROUP BY ALL
)

SELECT date, count,
    formatReadableQuantity(count) AS readableSize,
    bar(count, 0, (SELECT max(count) FROM downloadsPerDay), 10) AS bar
FROM downloadsPerDay

GROUP BY ALL
ORDER BY date ASC

┌───────date─┬───count─┬─readableSize─┬─bar────────┐
│ 2024-08-12 │ 9787106 │ 9.79 million │ █████████▉ │
│ 2024-08-13 │ 9727401 │ 9.73 million │ █████████▉ │
│ 2024-08-14 │ 9309011 │ 9.31 million │ █████████▍ │
│ 2024-08-15 │ 8825396 │ 8.83 million │ ████████▉  │
│ 2024-08-16 │ 9428220 │ 9.43 million │ █████████▌ │
│ 2024-08-17 │ 5915869 │ 5.92 million │ ██████     │
│ 2024-08-18 │ 5955829 │ 5.96 million │ ██████     │
│ 2024-08-19 │ 9118143 │ 9.12 million │ █████████▎ │
│ 2024-08-20 │ 9846985 │ 9.85 million │ ██████████ │
└────────────┴─────────┴──────────────┴────────────┘
```

可以看到周末有个明显的凹陷，其他时间基本稳定在每天 900 万次下载左右。

## 下一步

还会有更多数据灌进来！自从发现 1 万亿这个里程碑达成，又有 360 亿行被写入。

我们很希望你能参与 ClickPy 项目。如果发现问题，或者有改进这个应用的想法，欢迎到[项目的 issue 页面](https://github.com/ClickHouse/clickpy/issues/58)告诉我们。

如果你在这批数据上做了工具或应用，在 Twitter 上 [@clickhousedb,](https://x.com/@clickhousedb) 召唤我们，我们会帮忙推广。

---

## 总结

- **建模的核心取舍是「明细窄、聚合宽」**：`pypi` 只承担写入与聚合源头，用户能查到的都是物化视图预聚合好的下游表；维度组合是写死的，换维度就得回明细表，这是拿灵活性换查询成本。
- **导入走对象存储而不是直连源库**：BigQuery 导出要几小时，所以落成 GCS 上的 Parquet，再用 `s3()` 表函数一条 `INSERT ... SELECT` 全量灌入，随后切成每小时增量。
- **参考数据用字典而非 JOIN**：国家代码到国家名的映射、项目到最后更新时间的映射都放进内存字典，避免每张下游表都去关联一遍小维表。
- **公开服务必须设读取护栏**：单次查询 100 亿行上限既是保护共享集群，也是产品设计的一部分——把用户自然地引导到预聚合表上。
- **可观测的功能就是可解释的功能**：每个图表都能跳到带参数的 Play UI 看底层 SQL，用户既能验证数字，也能顺手学走一条查询写法。

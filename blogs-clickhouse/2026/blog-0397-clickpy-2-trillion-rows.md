# ClickPy 达到 2 万亿行：重构摄取链路，并修好历史数据

> 原文标题：ClickPy at 2 Trillion rows: Scaling ingestion and fixing the past
> 原文链接：https://clickhouse.com/blog/clickpy-2-trillion-rows
> 发布日期：2026-01-21
> 原文作者：Lionel Palacin

---

## 核心要点

- [ClickPy](https://clickpy.clickhouse.com/) 的主数据集已超过 **2 万亿行**（`count()` 返回 2,214,017,475,506，即 2.21 万亿），每行代表一次 Python 包下载，历史数据可追溯到 **2011 年**。
- 迁移前的链路是 cron + 自定义脚本（图中标注为 ClickLoad）：BigQuery 定时导出到 GCS，再由脚本每天执行一条 `INSERT ... FROM` GCS。改用 **ClickPipes** 后，重试、退避、失败处理、进度可见性都变成内建能力。
- 换链路的做法是「热切换」：先把全部表与物化视图克隆到 `pypi_clickpipes` 库隔离验证，目标表用 `Null` 引擎 + 物化视图直接写 `pypi.pypi`，并行跑数天比对每日行数一致后才切。
- ClickPipes 不支持从任意时间点开始摄取，所以改用**新的 GCS 桶**承载迁移点之后的新数据，避免重灌全量历史。
- 校验新链路时发现**历史日期存在数据缺口**；修复靠 ClickHouse 的[轻量级 delete / update](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines)，对单日做「删掉 + 重灌」，并区分「按天聚合表」与「非按天聚合表」两种处理路径。

## 导读

一个免费的 Python 包下载统计站点，数据量到了 2 万亿行这个量级，会同时暴露两件平时看不见的事：原来的摄取脚本撑不住了，以及过去几年里其实一直有零星的数据没进来。这篇文章就是这两件事的处理记录。作者先讲怎么把 cron 脚本换成 ClickPipes、又怎么在不碰生产数据的前提下完成热切换，再讲怎么在不停机、不重灌全量的情况下把历史缺口补上。读完你能拿到一套在万亿行级别上改摄取链路的可复制方法——尤其是「隔离库验证 → 并行比对 → 切 MV 目标」这个顺序，以及补历史数据时必须区分「按天聚合」和「非按天聚合」的原因。

---

[ClickPy 是一个免费的 Python 下载量分析平台](https://clickpy.clickhouse.com/)，最近跨过了一个令人瞩目的里程碑：主数据集现在包含超过 2 万亿行。这个数据集里的每一行代表一次 Python 包下载，历史数据可以追溯到 2011 年。

```sql
SELECT count() FROM pypi.pypi

┌───────count()─┐
│ 2214017475506 │ -- 2.21 trillion
└───────────────┘
```

ClickHouse 是为 ClickPy 提供动力的分析数据库，让 Python 爱好者可以查看自己喜欢的 Python 包的流行度，或理解 Python 生态中的新趋势。

以极少的日常维护达到这个规模，正好说明为什么 ClickHouse 适合作为高容量分析数据的长期存储。而跨过 2 万亿行这个门槛，也给了我们一个理由去复查摄取管道并让它更健壮。

在这个规模上演进一条数据摄取管道绝非小事。系统必须保持可用、摄取不能中断、变更必须谨慎引入。作为这项工作的一部分，我们还更仔细地检查了历史数据，结果发现了一些不一致。

本文接下来会说明我们如何重新设计摄取管道，以及随后如何在不中断 ClickPy 运行的前提下修好历史数据。

## 替换旧的摄取管道

最初的管道建成时 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 还不存在，因此需要相当多的脚本。我们在[这篇博客](https://clickhouse.com/blog/clickpy-one-trillion-rows#ingesting-the-data)里描述过最初的摄取管道。

PyPI 下载统计[公开可用](https://packaging.python.org/en/latest/guides/analyzing-pypi-package-downloads/#public-dataset)，存放在一张 BigQuery 表里，我们有一个自动化的 BigQuery 任务把每天的数据导出到 Google Cloud Storage 桶。最后，一个自定义脚本每天运行一条 ClickHouse insert 语句，直接从 GCS 桶把数据摄取进 ClickPy 的主表 `pypi`。

![clickpy-2-trillion-rows-1.jpg](https://clickhouse.com/uploads/clickpy_2_trillion_rows_1_2167e28828.jpg)

这个方式能用，但在这样的规模下仍有改进空间。最主要的机会是把那个自定义摄取脚本——图中标注为 ClickLoad——替换成 ClickPipes。

改用 ClickPipes 消除了 cron 脚本带来的若干运维约束：

-   重试、退避与失败处理是内建的，而不是手写的
-   管道状态与进度可见，因此更容易发现停滞或部分完成的摄取
-   把摄取管道的维护交给 ClickHouse 团队
-   修改摄取逻辑需要的活动部件更少、自定义代码更少

ClickPipes 就位之后，摄取成为系统的一等公民，而不再是一个需要被同时监控和维护的独立流程。

![clickpy-2-trillion-rows-2.jpg](https://clickhouse.com/uploads/clickpy_2_trillion_rows_2_e9e6d6b383.jpg)

用 ClickPipes 替换自定义脚本的难点在于我们运行所处的规模。我们不能承担数据被破坏的代价。主表 `pypi` 包含超过 2 万亿行，而且我们还有若干基于 `pypi` 表构建的物化视图，这使得「从头重新摄取」根本不是一个选项。

## 在规模上做 ClickPipes 热切换

我们采用分阶段的方式，在把风险保持低位的同时用 ClickPipes 替换自定义摄取脚本。

第一步是把新管道与生产隔离。我们把所有表 schema 与物化视图从 `pypi` 库克隆到一个独立的库 `pypi_clickpipes`。这样我们就能验证摄取、转换与聚合，而不影响现有的查询或 dashboard。

```sql
-- 创建数据库
CREATE DATABASE pypi_clickpipes;

-- 克隆表 schema
CREATE TABLE pypi_clickpipes.pypi AS pypi.pypi;
CREATE TABLE pypi_clickpipes.pypi_downloads AS pypi.pypi_downloads;
CREATE TABLE pypi_clickpipes.pypi_downloads_by_version AS pypi.pypi_downloads_by_version;
CREATE TABLE pypi_clickpipes.pypi_downloads_max_min AS pypi.pypi_downloads_max_min;
CREATE TABLE pypi_clickpipes.pypi_downloads_per_day AS pypi.pypi_downloads_per_day;
CREATE TABLE pypi_clickpipes.pypi_downloads_per_day_by_installer AS pypi.pypi_downloads_per_day_by_installer;
CREATE TABLE pypi_clickpipes.pypi_downloads_per_day_by_version AS pypi.pypi_downloads_per_day_by_version;
CREATE TABLE pypi_clickpipes.pypi_downloads_per_day_by_version_by_country AS pypi.pypi_downloads_per_day_by_version_by_country;
CREATE TABLE pypi_clickpipes.pypi_downloads_per_day_by_version_by_file_type AS pypi.pypi_downloads_per_day_by_version_by_file_type;
CREATE TABLE pypi_clickpipes.pypi_downloads_per_day_by_version_by_installer_by_type AS pypi.pypi_downloads_per_day_by_version_by_installer_by_type;
CREATE TABLE pypi_clickpipes.pypi_downloads_per_day_by_version_by_installer_by_type_by_country AS pypi.pypi_downloads_per_day_by_version_by_installer_by_type_by_country;
CREATE TABLE pypi_clickpipes.pypi_downloads_per_day_by_version_by_python AS pypi.pypi_downloads_per_day_by_version_by_python;
CREATE TABLE pypi_clickpipes.pypi_downloads_per_day_by_version_by_python_by_country AS pypi.pypi_downloads_per_day_by_version_by_python_by_country;
CREATE TABLE pypi_clickpipes.pypi_downloads_per_day_by_version_by_system AS pypi.pypi_downloads_per_day_by_version_by_system;
CREATE TABLE pypi_clickpipes.pypi_downloads_per_day_by_version_by_system_by_country;
CREATE TABLE pypi_clickpipes.pypi_downloads_per_month AS pypi.pypi_downloads_per_day_by_version_by_system_by_country;
```

克隆表就位之后，我们配置 ClickPipes 把数据从 GCS 摄取到新的目标表 `pypi_raw`。ClickPipes 会在第一次摄取时自动创建表并推断 schema。这张表充当一个瞬态的暂存层。

![CleanShot 2026-01-21 at 11.54.40.png](https://clickhouse.com/uploads/Clean_Shot_2026_01_21_at_11_54_40_4c69f7d87b.png)

在配置中，我们有意把目标表的引擎设为 `Null`。我们不需要在 ClickHouse 里持久化原始行。取而代之，由一个物化视图完成转换并直接写入 `pypi` 表——也就是包含主数据集的那张表。

> 原文此处嵌入了一段 YouTube 视频（`https://www.youtube.com/embed/r-QQ4VEJN68`），演示切换过程，可回到原文页面查看。

一个新的物化视图封装了此前存在于自定义脚本里的全部转换逻辑：字段归一化、类型转换与 schema 对齐。把这部分逻辑搬进 ClickHouse，让它更容易被推理，也更容易随时间演进。

```sql
CREATE MATERIALIZED VIEW pypi_clickpipes.pypi_mv TO pypi.pypi
(
    `date` Date,
    `country_code` LowCardinality(String),
    `project` String,
    `type` LowCardinality(String),
    `installer` LowCardinality(String),
    `python_minor` LowCardinality(String),
    `system` LowCardinality(String),
    `version` String,
    `ci` Enum8('false' = 0, 'true' = 1, 'unknown' = 2),
    `filename` String,
    `libc` Tuple(
        lib LowCardinality(String),
        version LowCardinality(String))
)
AS SELECT
    toDate(timestamp) AS date,
    ifNull(country_code, '') AS country_code,
    ifNull(project, '') AS project,
    ifNull(tupleElement(file, 'type'), '') AS type,
    ifNull(tupleElement(installer, 'name'), '') AS installer,
    arrayStringConcat(arraySlice(splitByChar('.', ifNull(python, '')), 1, 2), '.') AS python_minor,
    ifNull(tupleElement(system, 'name'), '') AS system,
    ifNull(tupleElement(file, 'version'), '') AS version,
    CAST(ifNull(ci, 0), 'Enum8(\'false\' = 0, \'true\' = 1, \'unknown\' = 2)') AS ci,
    ifNull(tupleElement(file, 'filename'), '') AS filename,
    tuple(ifNull(tupleElement(tupleElement(distro, 'libc'), 'lib'), ''), ifNull(tupleElement(tupleElement(distro, 'libc'), 'version'), '')) AS libc
FROM pypi_clickpipes.pypi_raw
```

下面是用 ClickPipes 从 BigQuery 到 ClickHouse 的数据流高层视图。

![clickpy-2-trillion-rows-3.jpg](https://clickhouse.com/uploads/clickpy_2_trillion_rows_3_59c2c805bb.jpg)

在重做摄取管道的同时，我们也借机为数据集扩展了一些新字段，以回应社区近期的特性请求（[1](https://github.com/ClickHouse/clickpy/issues/136)、[2](https://github.com/ClickHouse/clickpy/issues/140)）。

{{< figure src="/images/posts/clickhouse/blog-0397-clickpy-2-trillion-rows/01-flow.svg" caption="重构后的摄取链路：ClickPipes 从新的 GCS 桶持续摄取，落地到 Null 引擎的 pypi_raw 即丢弃，物化视图承担全部字段归一与类型转换，直接写入 2.21 万亿行的 pypi 主表。" >}}

暂存表与物化视图就位之后，配置 ClickPipes 就很直接了。ClickPipes 支持[持续摄取](https://clickhouse.com/docs/integrations/clickpipes/object-storage/gcs/overview#continuous-ingestion-lexicographical-order)并记录哪些文件已经被处理，但它不支持从任意时间点开始摄取。为了避免重新摄取全部历史数据，我们改造了 BigQuery 导出任务，让它把新数据写到一个全新的 GCS 桶。随后 ClickPipes 被配置为从这个新位置读取，让新管道从迁移点开始。

我们让新的摄取管道并行运行了数天，并逐日比较生产库 `pypi` 与暂存库 `pypi_clickpipes` 的行数。数据一致之后，切换就很简单了：我们停掉运行自定义脚本的 cron 任务，并把物化视图改为直接写入 `pypi.pypi`。

切换之后，我们删除了 `pypi_clickpipes` 库里的克隆表，只保留 `pypi_raw`、`pypi_mv` 以及由 ClickPipes 创建和管理的表。这带来了清晰的关注点分离：`pypi` 库继续服务 ClickPy，而 `pypi_clickpipes` 专用于摄取与转换逻辑。

> 💡 **译注**：为什么这里用 `Null` 引擎而不是直接写 `pypi`？因为原始行本身毫无价值——字段是 BigQuery 导出的嵌套 tuple，真正要用的是归一化之后的那份。用 `Null` 引擎意味着 ClickPipes 写进来的数据块在转换完成后立刻被丢弃，既不占磁盘也不进 merge 队列；同时它又保留了「一次写入触发一次物化视图」的语义。这是 ClickHouse 里做「纯转换管道」的标准手法：把落地层做成无状态的，转换逻辑全部放进 MV。

## 发现历史摄取缺口

在验证新摄取管道的过程中，我们注意到 BigQuery（数据源）与 ClickHouse 之间存在不一致。比较每日行数时，ClickHouse 里的一些历史日期存在数据缺失。

在这样的规模下，这类问题很容易被忽略。查询继续能跑，dashboard 也照常渲染，但结果在悄悄地不正确。一旦定位到问题，挑战就变成了如何在不重建全量数据集、也不中断正在进行摄取的前提下修正数据。

## 修好过去

修复历史数据最直接的办法是删掉受影响的日子再从源头重新摄取。然而列式数据库是为快速插入与分析查询优化的，而不是为了修改已有数据。ClickHouse 也不例外。话虽如此，ClickHouse 最近引入了[轻量级 delete 与 update 操作](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines)，这使得即使在万亿行级别的表上也能安全地删除大范围数据。

要修复单日数据，我们按以下顺序操作：

1.  从所有按天聚合数据的表中删除受影响的那一天。
2.  从主表 `pypi` 中删除受影响的那一天。
3.  临时删除不按天聚合的物化视图。
4.  把受影响那天的源数据重新摄取进 `pypi` 表。
5.  重新创建那些不按天聚合的物化视图。
6.  重建由这些物化视图填充的表。

「按天聚合」与「非按天聚合」的区分很重要。对于按天分组数据的表，例如 `pypi_downloads_per_day`，我们可以删掉某个具体日期，并依靠物化视图在重新摄取时把它重新填充起来。

对于不按天分组的表，例如按月聚合的表，无法把属于某一天的行单独隔离出来。在这种情况下，必须在重新摄取前删除物化视图以避免重复数据，然后在回填完成后重新创建并重建这些表。

这一过程使用的完整脚本可以在[这里](https://github.com/ClickHouse/clickpy/blob/main/scripts/day-fix.sh)找到。

## ClickPy 现在的位置

[ClickPy](https://clickpy.clickhouse.com/) 达到 2 万亿行不只是一个数字上的里程碑。它既反映了 Python 生态日益增长的活动量，也反映了 ClickHouse 在这个规模上支撑分析工作负载的能力。我们把 ClickPy 作为一个免费的开源服务提供，因为我们喜欢在大型数据集之上构建应用、想支持开源社区，而且多亏 ClickHouse，我们即使在数万亿行的规模上也能[以高成本效率](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison)地运行它。

本文描述的工作——把摄取管道迁移到 ClickPipes 以及修正历史数据——是我们持续努力的一部分，为的是让平台在成长过程中保持健康与相关。社区参与在塑造 ClickPy 方面扮演着重要角色，我们鼓励提交[特性请求与 issue](https://github.com/ClickHouse/clickpy/issues) 报告，因为它们直接驱动改进。最近的一个例子是通过 Metabase 导出图表的能力。

这些改动就位之后，ClickPy 更准确、更容易运维，也为继续增长做好了准备。

## 总结

- **规模会先惩罚自定义脚本**：cron + 每日一条 `INSERT` 在 2 万亿行上留下的不只是维护负担，还有「失败后无迹可循」的问题；ClickPipes 带来的首要收益其实是重试、退避与进度可见性，而非吞吐。
- **热切换的正确顺序是隔离 → 并行 → 换目标**：先克隆 schema 到 `pypi_clickpipes`，新链路只写克隆库；跨天比对每日行数一致后再把 MV 的目标改成 `pypi.pypi`。全程生产查询不受影响。
- **`Null` 引擎 + 物化视图是「纯转换管道」的标准写法**：落地层无状态、不占磁盘，转换逻辑集中在一处，也便于日后演进。
- **ClickPipes 不从任意时间点起读**：所以要用新的导出桶来界定迁移点，否则就得重灌全量历史——在 2 万亿行 + 多个 MV 的情况下代价不可接受。
- **补历史必须区分聚合粒度**：按天聚合的表可以「删日期 → 重灌」靠 MV 自动补；按月聚合的表无法隔离单日，必须先删 MV 再重灌，否则会写入重复数据。
- **静默的数据缺口比报错更贵**：查询能跑、dashboard 能渲染，但结果悄悄错了。这次是因为有了第二条链路做对比才被发现——这本身就是迁移带来的额外收益。

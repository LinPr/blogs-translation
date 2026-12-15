# HIFI 从 BigQuery 迁移到 ClickHouse 的历程

> 原文标题：HIFI’s migration from BigQuery to ClickHouse
> 原文链接：https://clickhouse.com/blog/hifis-migration-from-bigquery-to-clickhouse
> 发布日期：2023-01-09
> 原文作者：HIFI

---

## 核心要点

- 迁移前用 BigQuery，单个 HIFI Enterprise 账户的版税数据就可能达到 **0.5 GB、超过 2500 万行**，加载最长要 **30 秒**且时常超时。
- 迁移后即使**关掉缓存**，最大的数据集也能在**几秒内**加载完成。
- 放弃 BigQuery 的主要原因不是性能而是**计价模型**：按查询量计费会抑制数据使用，与「数据驱动」的公司价值观冲突；而预留 BQ slot 对周周变化的创业公司不现实。
- 在 ClickHouse 里更新数据不靠「两表 join 后 update」，而是先用 `Engine = Join(ANY, LEFT, resourceFileName)` 建一张 join 引擎表，再用 `joinGet()` 做 `ALTER TABLE ... UPDATE`。
- `LEFT JOIN` 的方向决定是否会 OOM：把 ClickHouse 大表放在右侧会被整表流进内存，改成子查询里先 `GROUP BY jobId` 再 join，查询从「内存超限」变成 **1 秒内**完成。
- Node.js 客户端库的 `insert` 方法会把 `NULL` 写成空字符串（`query` 方法正常），作者给出了一行修复——这属于库的 bug，不是 ClickHouse 的问题。

## 导读

这是一篇来自音乐版税数据平台 HIFI 的客座文章，回答「为什么把分析负载从 BigQuery 挪到 ClickHouse」。两位作者（CTO John Funge 与 Principal Full Stack Engineer Akash Saha）没有停在「快了多少」的宣传语上，而是具体交代了三个从传统关系型数据库转过来的人一定会撞上的坑：ClickHouse 里怎么做更新、跨 ClickHouse 与 PostgreSQL 的 join 怎么写才不会爆内存、以及第三方驱动的 NULL 处理。每个坑都配了可运行的 SQL 与前后对比，最后还说明了自己为什么不自建集群而选择 ClickHouse Cloud。

---

_我们欢迎 HIFI 做客我们的博客。请听 [John Funge](https://www.linkedin.com/in/funge/)（CTO）和 [Akash Saha](https://www.linkedin.com/in/akash-saha-118975139/)（首席全栈工程师）讲述他们为什么从 BigQuery 切换到 ClickHouse，来聚合来自众多分散收入来源的版税数据。_

音乐版税流经几十个不透明且碎片化的来源，让艺术家很难追踪和管理自己的收入。这种透明度的缺失，为音乐创作者制造了困惑与幻灭的环境。HIFI 正在构建创新技术，为会员提供关键的财务与商业洞察，帮助他们做出更好的决策，推动职业生涯向前。

我们提供的产品之一是 HIFI Enterprise，它为大规模处理音乐版税数据的成熟企业带来智能化的收入处理能力，包括收购音乐版权的公司和基金，以及为全球最知名艺人服务的商务经理。具体一点，下面是 HIFI Enterprise 中一个版税面板的截图：

![hifi_dashboard.png](https://clickhouse.com/uploads/hifi_dashboard_a2577c71aa.png)

在 HIFI 的后台，我们摄入大量版税数据。举例来说，一个 HIFI Enterprise 账户很容易关联到半个 GB 的版税数据，代表超过 2500 万行流媒体及其他交易数据。客户登录后，所有这些版税数据都要尽快加载进 UI，而且显然会有多个客户同时登录。过去，加载数据最长可能要 30 秒，有时还会因为超时而完全加载不出来。大约一年前，我们开始使用 ClickHouse 来帮助存储和整理版税数据。给不了解的人介绍一下：ClickHouse 是一个快速的开源列式数据库管理系统，允许用 SQL 查询实时生成分析数据报表。按官网的说法：

>ClickHouse 的性能超过所有其他列式数据库管理系统。它每台服务器每秒可处理数十亿行、数十 GB 数据。

从我们实际看到的情况来说，它确实快得惊人！现在，即使关掉缓存，我们最大的数据集也能在几秒内加载完成。客户对使用体验非常满意，我们也对随着客户增加和新产品发布而扩展的能力有信心。

在计算内部指标时，ClickHouse 的速度同样是巨大优势，比如系统里的版税总额，以及「去年已支付版税总额」这类指标。不过，如果你有传统关系型数据库管理系统的背景，ClickHouse 的速度会带来一些意外！像 join 这样的操作，未必按你预期的方式工作。如果你正是这种情况，或者只是想更一般地了解 ClickHouse，这篇文章就是为你写的。

## 在 ClickHouse 之前

在切换到 ClickHouse 之前，我们把版税数据存在 Google Cloud（GCP）的 [BigQuery](https://cloud.google.com/bigquery)（BQ）里。BQ 最大的挑战是它的计价结构。这篇 [Quora](https://www.quora.com/Is-Googles-BigQuery-expensive) 上的回答把问题说得很清楚：

>它［BQ］抑制了数据的使用。你不是在鼓励分析师用任何能想到的方式查询数据库，而是最终担心需要限制他们，并想出控制数据使用量的流程。作为一家数据驱动的公司，这个观念与我们的公司价值观相矛盾。

Google 对这个问题的解法是提前购买 BQ slot（一个专用资源池），这样你就不用担心 BQ 消费带来的成本上升。对于使用模式明确可预测的大型成熟公司，这很合理。但对创业公司来说，模式可能一周一变。我们实在不想为「该买多少个 BQ slot」提前操心——多头疼啊！

我们考虑过的另一个选项，是把版税数据放进 GCP 里用于 PostgreSQL（PG）的 [Cloud SQL](https://cloud.google.com/sql/postgresql)。但那并不是 PG 被设计来做的事，从我们的测试看它也不像可行的长期方案。我们也看过 [AlloyDB for PostgreSQL](https://cloud.google.com/blog/products/databases/alloydb-for-postgresql-columnar-engine) 这类较新的发展，看起来挺有意思，但我们不想被 GCP 的专有技术绑定。

## ClickHouse 中的 join

ClickHouse 是一项独特的技术，工作方式与其他数据库不同。如果你来自更传统的 OLTP 世界，为了获得最佳体验，需要留意这些差异。我们遇到的第一个挑战是：要让 join 跑得好，需要对 ClickHouse 的工作方式多一分理解。在展开细节之前，先说背景。我们把艺人版税报表里的音乐版税数据存在一张名为 `normalized` 的 ClickHouse 表中。每条报表行在表里存为一行，`timesStatement` 列表示报表日期，`resourceFileName` 表示报表文件名。有时特定报表的日期是错的，我们想手动修正。

由于每份报表包含数千行（有些情况下是数十万行），我们希望能简单地用一个只含两列的表——`statementDate`（正确日期）和 `resourceFileName`（需要更新日期的文件名）——来 join，从而更新 `timesStatement` 列。在传统关系型数据库中，你会直接 join 两张表，并用 table2 的数据更新 table1。在 ClickHouse 里这虽然也能做到，但我们发现用 join 引擎表能获得更好的性能。下面是我们更新 `normalized` 表 `timesStatement` 列的做法：

1. 把带新报表日期的数据导入一张新表 `temp_statementDates`
2. 创建 join 引擎表
```
CREATE TABLE statementDates_join as temp_statementDates Engine = Join(ANY, LEFT, resourceFileName);
```
3. 填充 join 引擎表
```
INSERT INTO statementDates_join
SELECT *
from temp_statementDates;
```
4. 用 join 引擎表更新 `normalized`
```
ALTER TABLE normalized
UPDATE timesStatement = joinGet('statementDates_join', 'statementDate', resourceFileName)
WHERE jobId = '055c45fb-6251-4050-b699-4223efae5a14'
```
5. 清理临时表
```
DROP TABLE statementDates_join
DROP TABLE temp_statementDates
```

通过使用 ClickHouse 特有的做法，我们能更高效地更新记录。

> 💡 **译注**：为什么这里要绕一圈用 `Join` 引擎表，而不是直接 `UPDATE ... FROM`？ClickHouse 的 `ALTER TABLE ... UPDATE` 本质是「mutation」——重写受影响的 data part，它的表达式里只能引用本表的列，不能像 PostgreSQL 那样在 `UPDATE` 里引用另一张表。`Join` 引擎表的作用是把「另一张表」变成一个可以按键查值的内存字典，`joinGet()` 就是查这个字典的函数，于是「跨表更新」被表达成「对单表列做纯函数变换」。代价是这张字典表要显式建、显式填、用完显式删——这也解释了作者第 5 步为什么要收拾临时表。

## 连接 ClickHouse 与 PostgreSQL 的数据

我们仍然用 PG 存放非版税数据，比如客户账户数据和元数据。幸运的是，ClickHouse 让[连接](https://clickhouse.com/blog/migrating-data-between-clickhouse-postgres) PG 数据库相对容易。但如果你试图从 PG 数据 LEFT join 到一张 ClickHouse 大表，而查询构造得不小心，就可能会遇到内存超限异常。举例来说，我们在 PG 里有一张名为 `vendor_job` 的表，包含我们运行的数据供应商任务清单及其关联元数据。ClickHouse 里的 `normalized` 表有一列 `jobId`，指向 PG 中 `vendor_job` 表的 id。要找出 PG 里哪些 `vendor_job` 在 ClickHouse 表中没有对应记录，我们可能会这样写：

```
SELECT COUNT(vj.id) AS no_of_vendor_jobs
FROM hifi.vendor_job AS vj
LEFT JOIN normalized AS n ON toUUID(vj.id) = n.jobId
WHERE n.jobId IS NULL
SETTINGS join_use_nulls = 1
```

但这个查询很慢，而且很容易得到内存超限错误。原因是 join 右侧会被流式加载进内存（默认的 hash join 算法）——在这个例子里，就是整张 ClickHouse 表。如果不了解 ClickHouse 内部机制，很容易写出这样天真的查询：

![HIFI_query.png](https://clickhouse.com/uploads/HIFI_query_5ecef24eb5.png)

在不提高内存上限的前提下，更高效地做同一类查询的方式如下：

```
SELECT COUNT(vj.id) AS no_of_vendor_jobs
FROM hifi.vendor_job AS vj
LEFT JOIN
(
  SELECT
    jobId
  FROM normalized
  GROUP BY jobId
) AS n ON toUUID(vj.id) = n.jobId
WHERE n.jobId IS NULL
SETTINGS join_use_nulls = 1
```

这把右侧限制为 job id 列表，从而避免了大量内存占用，并在 1 秒内完成！

![HIFI_vendor_jobs.png](https://clickhouse.com/uploads/HIFI_vendor_jobs_1c427f689b.png)

需要注意的是，ClickHouse 近期发布了更新的 JOIN 算法来帮助处理内存密集的 join。例如新加入的 [Grace Hash join](https://clickhouse.com/blog/clickhouse-release-22-12) 有可能让最初那个查询在耗尽内存之前完成。不过优化后的查询仍然可能是更高效的方案。

{{< figure src="/images/posts/clickhouse/blog-0513-hifis-migration-from-bigquery-to-clickhouse/01-flow.svg" caption="LEFT JOIN 的内存行为由右侧决定：默认 hash join 把右表整体流进内存，右侧若是 ClickHouse 大表就会内存超限；把右侧换成对 jobId 做 GROUP BY 后的去重字典，数据量从数千万行缩到与 job 数量同级。" >}}

## 库的问题

我们遇到的另一个挑战不在 ClickHouse 本身，而在各种编程语言的库支持上。我们开发期间，刚发布的[官方 Node.js 库](https://github.com/ClickHouse/clickhouse-js)还用不上。所以我们用了流行的 [NodeJS ClickHouse 客户端](https://github.com/TimonKK/clickhouse)，但很快发现即使传给库的原始值是 `NULL`，它也会往表里插入空字符串。这个库还提供了 `query` 方法，用它可以按预期插入 `NULL`。所以这个 bug 只出现在库的 `insert` 方法里。

深入这个库的源码后，bug 看起来就在库的 `insert` 方法中。具体来说，我们定位到了库源码里把 `NULL` 值替换成空字符串的那一行：

![hifi_js.png](https://clickhouse.com/uploads/hifi_js_0b41d65a1d.png)

把代码按下面这样改（我们计划以 PR 形式回馈给原库），我们就能按预期把 `NULL` 存进 `normalized` 表了：

```
static mapRowAsObject(fieldList, row) {
    return fieldList
      .map(f => {
        return encodeValue(false, row[f] != null ? row[f] : null, 'TabSeparated');
      })
      .join('\t');
```

在我们使用的一些第三方工具里，围绕 ClickHouse 支持还有几个小挑战。例如 [Appsmith](https://www.appsmith.com/) 有一个尚待解决的[需求](https://github.com/appsmithorg/appsmith/issues/12153)，要加上原生 ClickHouse 支持，目前的绕行方案是使用 [ClickHouse HTTP 接口](https://clickhouse.com/docs/en/interfaces/http/)。

除此之外，我们还需要考虑：当准备部署自己的 [ClickHouse 集群](https://clickhouse.com/docs/ru/getting-started/tutorial/#cluster-deployment)时该怎么办。运行集群看起来需要承担的 DevOps 工作超出我们意愿，所以我们决定，一旦加上对 GCP 的支持，就切换到 [ClickHouse Cloud](https://clickhouse.cloud/) 托管版本。计价结构最近已简化为只为计算和存储付费，这让从自托管方案切换过去成为无需犹豫的选择，我们再也不必操心扩容、备份、升级之类的事。

## 关于 HIFI

[HiFi](https://hi.fi) 由全球顶级风投和榜首创作者支持，是一支由先行技术专家与领域专家组成的团队，正在为音乐行业构建版权财务组织。

## 总结

- **BigQuery 出局的原因是可预期性，不是速度**：按查询计费抑制数据使用，预留 slot 又要求使用模式可预测——这对周周变化的创业公司是结构性矛盾。
- **ClickHouse 的「快」会打破关系型直觉**：`UPDATE` 不能跨表引用、`LEFT JOIN` 的右侧会被整体加载进内存。这两处如果不改写，得到的是「报错」而不是「慢」。
- **可复用的两个模式**：跨表更新用 `Join` 引擎表 + `joinGet()`；从大表 join 时先把大表一侧 `GROUP BY` 去重成小字典再 join，实测从内存超限降到 1 秒内。
- **区分「数据库问题」与「驱动问题」**：Node.js 客户端把 `NULL` 写成空字符串是库的 bug，`query` 方法正常、只有 `insert` 受影响；遇到这类现象先看驱动版本。
- **自建集群的隐性成本会被低估**：作者明确说「跑集群的 DevOps 工作量超出意愿」，于是宁可等 GCP 支持也不自建——这是很多团队在迁移评估里漏算的一项。
- 一句话概括：从 BigQuery 迁到 ClickHouse，省下的主要是成本模型上的不确定性，付出的主要是「重学 join 与更新怎么写」。

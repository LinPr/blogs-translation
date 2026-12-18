# 如何用 Grafana 可视化来自 SQL 数据库的时序数据

> 原文标题：How to visualize time series from SQL databases with Grafana
> 原文链接：https://grafana.com/blog/how-to-visualize-time-series-from-sql-databases-with-grafana/
> 发布日期：2023-07-08

---


## 核心要点

- 你可以快速改变聚合粒度（比如从 1h 改成 2h），而不必动查询的大部分内容
- 这个宏为该列加一个别名，并把时间值聚合成一小时（1h）的块
- 如果你用的是 MySQL 之外的 SQL 数据库，像 PostgreSQL 和 Oracle 也支持大部分相同的宏
- 这是一条相当直白的 SQL 查询，只从表里取出 payment_date 和 amount，它们将分别成为时序的 X 轴与 Y 轴
- 这个宏实现了整个仪表盘的日期范围

## 导读

MySQL、PostgreSQL、Oracle 等关系型数据库里，锁着大量时序数据。这些数据常常可以用来丰富可观测性仪表盘，或跟踪重要的应用指标，比如有多少用户注册了某项服务。（全文分 6 个小节展开。）

---

本文中，我们将演示如何用 time series 可视化面板，把任意 SQL 数据库中的任意时序数据可视化到 Grafana 里。过程中你还会了解到：time series 面板能可视化什么样的数据，以及如何在 Grafana 中使用 SQL 宏（macro）。

我们将构建下面这个成品可视化。这个示例是真实的、正在运行的。你可以在 [Grafana Play 上亲自查看](https://play.grafana.org/d/f9Oiow97k/mysql-8-sakila-video-store-dummy-data?orgId=1?pg=blog&plcmt=body-txt)——那是一个示例 Grafana 实例，我们在上面分享示例仪表盘、帮助人们理解它们是怎么工作的。

## 从数据开始

让我们从一个视频服务的简单支付数据开始，数据存放在 MySQL 里。下面的截图里，我们只是执行 `SELECT * FROM sakila.payment`。这份数据要注意的地方是：它有一个 `amount` 字段，这是我们想在时序里看到的指标；它还有一个 `payment_date`，是我们想用的日期时间字段。总的来说，time series 面板会寻找日期/时间类型的列，或者看起来像 [UNIX 时间](https://www.unixtimestamp.com/)（自 epoch 起的秒数）的列。

你可以用自己任意一份 SQL 数据集来跟着我们的通用示例做，只要它有某种数值/指标字段（比如 amount）和一个日期时间字段（比如 payment\_date）。

就本例而言，我们可能不想看每一时刻的每一笔支付——那粒度太细了。相反，我们可以把这些支付聚合成一小时的块，这样对仪表盘来说数据量仍然足够。

## 用宏来写查询

写 SQL 查询很重复，尤其是当你需要为仪表盘的许多面板写很多查询时。而在 Grafana 仪表盘的语境下，你还得考虑仪表盘覆盖的时间窗口（比如是最近五分钟还是过去两年）。

让我们先看一条[用上所有合适宏](https://grafana.com/docs/grafana/latest/datasources/mysql/?pg=blog&plcmt=body-txt#macros)的完整 SQL 查询，然后再逐步拆解它在做什么、怎么工作。如果你用的是 MySQL 之外的 SQL 数据库，像 [PostgreSQL](https://grafana.com/docs/grafana/latest/datasources/postgres/?pg=blog&plcmt=body-txt#macros) 和 [Oracle](https://grafana.com/docs/plugins/grafana-oracle-datasource/latest/?pg=blog&plcmt=body-txt#macros) 也支持大部分相同的宏。请查阅你所使用数据库数据源的文档中的宏章节。

```
SELECT
$__timeGroupAlias(payment_date, 1h),
sum(amount) AS "amount"
FROM payment
WHERE
$__timeFilter(payment_date)
GROUP BY 1
ORDER BY $__timeGroup(payment_date, 1h)
```

这是一条相当直白的 SQL 查询，只从表里取出 `payment_date` 和 `amount`，它们将分别成为时序的 X 轴与 Y 轴。魔法发生在宏上，我们在这里逐块解释。

**SELECT $\_\_timeGroupAlias(payment\_date, 1h)**

这个宏为该列加一个别名，并把时间值聚合成一小时（1h）的块。它会被展开成类似这样的东西：

```
UNIX_TIMESTAMP(payment_date) DIV 3600 * 3600 AS "time"
```

注意 `payment_date` 列被起了别名「time」。因为值被转成了自 UNIX epoch 起的毫秒数，只要除以一小时的毫秒数，就能按小时分组。

**WHERE $\_\_timeFilter(payment\_date)**

这个宏实现了整个仪表盘的日期范围。在 Grafana 仪表盘中，右上角有一个时间选择器，控制仪表盘上所有面板展示的时间切片。这个时间切片就通过该宏传进你的 SQL 查询。运行时它会展开成类似这样：

```
payment_date BETWEEN FROM_UNIXTIME(1116957786) AND FROM_UNIXTIME(1117563747)
```

那些长长的 UNIX 时间数字来自你的仪表盘设置，数据库会自动把结果裁剪到只保留相关的时间过滤范围。

**ORDER BY $\_\_timeGroup(payment\_date, 1h)**

这一句只是确保数据以正确的顺序返回——用与 SELECT 语句中相同的分组方式排序。运行时它会展开成类似这样：

```
ORDER BY UNIX_TIMESTAMP(payment_date) DIV 3600 * 3600
```

这与 SELECT 子句非常相似。它不包含别名列名，但概念相同。

把这些片段拼起来，所有宏展开后的完整 SQL 查询如下：

```
SELECT
UNIX_TIMESTAMP(payment_date) DIV 3600 * 3600 AS "time",
sum(amount) AS "amount"
FROM payment
WHERE
payment_date BETWEEN FROM_UNIXTIME(1116957786) AND FROM_UNIXTIME(1117563747)
GROUP BY 1
ORDER BY UNIX_TIMESTAMP(payment_date) DIV 3600 * 3600
```

这些宏有两个有用的好处：

- 你永远不必操心仪表盘上的时间范围，它会自动更新。
- 你可以快速改变聚合粒度（比如从 1h 改成 2h），而不必动查询的大部分内容。

> 💡 **译注**：SQL 宏是 Grafana 数据源插件在**把查询发给数据库之前**做的一次字符串替换，本身并不是 SQL 语法。理解这一点很重要，因为它决定了两件事：
>
> - **宏写错时，报错来自数据库而不是 Grafana**。数据库看到的是展开后的字符串，它并不知道「宏」的存在，所以错误信息只会告诉你「`AS thisWontWork` 附近有语法错误」，不会说「宏用法不对」。这正是下文要用 Query Inspector 看展开结果的原因。
> - **宏里不能塞任意 SQL 片段**。比如 `$__timeGroup(payment_date, 1h)` 的第二个参数只能是时间间隔字面量，不能写成子查询或列引用，因为它是被拼接进字符串里的。
>
> 另外要注意 `1h` 这种写法：Grafana 会把它翻译成秒数，所以在 MySQL 的展开式里看到的是 `DIV 3600 * 3600`。这里的思路是「先整除到小时边界，再乘回去」，也就是把落入同一小时的任意时间戳都归一到该小时的起始时刻——这是 SQL 里实现时间分桶的经典手法，等价于 `date_trunc('hour', payment_date)`。

## 用宏调试你的查询

当你开始写自己的查询时，有时会在宏上犯错。下面的截图里，我故意犯了个错，尝试把列起别名写成 `AS thisWontWork`。

果不其然，它不工作；运行这条查询失败，报错信息是：

```
db query error: Error 1064: You have an error in your SQL syntax; check the manual that corresponds to your MySQL server version for the right syntax to use near 'AS thisWontWork, sum(amount) AS "amount" FROM payment WHERE payment_date BET' at line 2
```

要继续，我们点击右上角的 **Query Inspector**。它向我们展示 SQL 查询完整展开后的样子：

```
SELECT
  UNIX_TIMESTAMP(payment_date) DIV 3600 * 3600 AS "time" AS thisWontWork,
  sum(amount) AS "amount"
```

果不其然，这样不行，因为你能看到我给列做了两次别名；宏自带的别名和我手写的别名冲突了。这让人很容易看出查询在哪里出错、该在哪里修。

宏与手写 SQL 混合使用时，一个常见的坑就在这种「位置重叠」上：

```
你写的查询
  ┌──────────────────────────────────────────────┐
  │ $__timeGroupAlias(payment_date, 1h) AS x     │
  └───────────────────┬──────────────────────────┘
                      │ 宏展开
                      ▼
  ┌──────────────────────────────────────────────┐
  │ ... DIV 3600 * 3600 AS "time"  AS x          │
  │                     ▲           ▲            │
  │                     │           └─ 你的别名   │
  │                     └─ 宏自带的别名           │
  └───────────────────┬──────────────────────────┘
                      │
                      ▼
              两个 AS 连续 → 语法错误
```

结论：用 `$__timeGroupAlias` 时**不要再自己加 `AS`**；如果只想分组不想起别名，就用 `$__timeGroup`。

## 可视化时序

Grafana 的 [time series 可视化面板文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/time-series/?pg=blog&plcmt=body-txt)包含你可以使用的所有选项。

在我们一开始的支付数据例子中，我们用了默认选项，只有两处例外——为了视觉美观和更明确，我们配置了面板标题：

并让图例（legend）可见：

## 常见错误与排查

构建这类可视化时最常见的错误，是查询没正确运行、没能返回数据。有时这可能是 SQL 里一个很细微的错误，通常你会在运行窗口底部看到一个 `db error`，而可视化里完全不显示数据。

下面的截图里，SQL 中犯了一个细微的错误，导致执行直接失败却没有给出好的错误信息。为了清理你的查询、回到正轨，可以试着调整查询，或者在 Explore 模式下运行它，看看实际执行的到底是什么。你也可以用前面提到的 Query Inspector 功能来[帮助理解和排查](https://grafana.com/docs/grafana/latest/explore/explore-inspector/?pg=blog&plcmt=body-txt)你的查询。

另一个常见错误是返回太多数据，或者返回了多余的列。这里我生成了些随机数字，只是为了给查询加点「噪声」。你会注意到 time series 可视化已经尽力去理解这些数据了，但看起来就是一团乱；而且随机数字和美元金额并不是同一种指标。

最好让你的 `SELECT` 子句非常紧凑、切中要点。你要做的是同类项对比，不要混用数据类型，这样可视化才容易读懂。

## 把这个例子适配到其他场景

因为 Grafana 自带[仪表盘、插件、查询与转换这一灵活架构](https://grafana.com/docs/grafana/latest/fundamentals/dashboards-overview/?pg=blog&plcmt=body-txt)，你可以用本文覆盖的这些选项，做出任何你能想象到的时序可视化。一切始于一条简单的 SQL 查询，以及使用一些宏——它们确保你的查询性能良好，并贴合仪表盘指定的时间范围。

同样的基本技巧适用于所有 SQL 数据库，所以无论你用的是 MySQL、PostgreSQL 还是任何其他关系型数据库，都可以[在 Grafana Play 上查看这个示例](https://play.grafana.org/d/f9Oiow97k/mysql-8-sakila-video-store-dummy-data?orgId=1?pg=blog&plcmt=body-txt)，在你构建下一条查询时把它当作参照。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 与仪表盘的最简单方式。我们近期为慷慨的永久免费额度新增了特性，包括三个用户可使用全部企业级插件。而且有适合各种使用场景的方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 你可以快速改变聚合粒度（比如从 1h 改成 2h），而不必动查询的大部分内容
- 这个宏为该列加一个别名，并把时间值聚合成一小时（1h）的块
- 如果你用的是 MySQL 之外的 SQL 数据库，像 PostgreSQL 和 Oracle 也支持大部分相同的宏

**行文脉络**

- 从数据开始
- 用宏来写查询
- 用宏调试你的查询
- 可视化时序
- 常见错误与排查
- 把这个例子适配到其他场景

*（本段由正文结构与核心要点自动整理。）*

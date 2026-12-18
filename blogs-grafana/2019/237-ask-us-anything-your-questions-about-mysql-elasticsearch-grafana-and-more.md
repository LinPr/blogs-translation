# 有问必答：关于 MySQL、Elasticsearch、Grafana 的社区提问

> 原文标题：Ask Us Anything: Your Questions about MySQL, Elasticsearch, Grafana, and More
> 原文链接：https://grafana.com/blog/ask-us-anything-your-questions-about-mysql-elasticsearch-grafana-and-more/
> 发布日期：2019-08-08

---

## 核心要点

- MySQL 数据源想画图，关键不是 SQL 写得多漂亮，而是把结果摆成 Grafana 认的「长表」形状：一列 `time_sec`（`UNIX_TIMESTAMP()` 后的秒级时间戳）、一列 `value`、一列 `metric`（series 名）。原文给出的模板是 `SELECT UNIX_TIMESTAMP(date_insert) as time_sec, temperature as value, 'temperature' as metric FROM meteo WHERE $__timeFilter(date_insert)`。
- 时间范围不要手写 `WHERE`，用内置变量 `$__timeFilter(列名)`，Grafana 会把面板右上角的时间选择器翻译成实际条件。
- 按时间分桶（每小时、每天聚合）可以用 `$interval` 模板变量配合 `date_format()` 分组，配一个 `union select` 的变量查询让用户在 minute/hour/day/month 之间切换。
- 重命名图例（series 名）每种数据源做法不同，没有统一入口：Graphite 用 `alias` / `aliasByNode`，Prometheus 用 metric 页签的 `Legend format`，InfluxDB 用 `Alias By`。这类函数是数据源自己实现的，新数据源要么自己实现，要么没有。
- 在 Elasticsearch 里查「字段为 null」的文档，要用 `_exists_` 伪字段配合 `NOT`：`status:running AND NOT _exists_:name`。
- 2019 年 8 月时，Grafana 从 v5.4 起已经有 MySQL query builder，多数场景可以不手写 SQL。

## 导读

这是「Ask Us Anything」系列的一篇，把 Grafana 社区论坛上点击量最高的三个提问和官方回答整理出来。三个问题分别踩在三个不同的痛点上：MySQL 里明明有数据、Grafana 却画不出时间序列；想给指标换个好看的名字却不知道在哪配；Elasticsearch 里想查「某个字段没值」的文档，Lucene 语法似乎不支持。答案都不长，但都指向同一个事实——Grafana 本身不懂 SQL 也不懂 Lucene，它只认「时间戳 + 值 + 名字」这个输出契约，剩下的事情要么由数据源插件翻译，要么由你自己在查询里摆平。读完你能拿到三段可以直接改用的查询模板，以及一个判断「某个需求该由 Grafana 做还是由数据源做」的思路。

---

[Grafana Labs 社区](https://community.grafana.com/?pg=ask-us-anything-your-questions-about-mysql-elasticsearch-grafana-and-more&plcmt=in-text)有 600 多位来自世界各地的开发者，为我们的开源项目做贡献。他们时不时也会提出一些非常好的问题，涉及怎么上手 Grafana、[怎么解决某个具体问题](https://grafana.com/blog/2019/05/07/ask-us-anything-should-i-run-prometheus-in-a-container/?pg=ask-us-anything-your-questions-about-mysql-elasticsearch-grafana-and-more&plcmt=in-text)，或者各类功能的最佳实践怎么写。

下面是 Grafana [社区论坛](https://community.grafana.com/?pg=ask-us-anything-your-questions-about-mysql-elasticsearch-grafana-and-more&plcmt=in-text)上点击量最高的三个问题，以及 Grafana Labs 软件工程总监 Daniel Lee 给出的回答。

## [问题 #1](https://community.grafana.com/t/how-to-add-time-series-queries-with-grafana-and-mysql/3170?pg=ask-us-anything-your-questions-about-mysql-elasticsearch-grafana-and-more&plcmt=in-text)

你好，我是 Grafana 新手，正在试用它，看能不能满足我们研究实验室的需求。我用的是 grafana-server 4.5.2 版（commit: ec2b0fe），已经成功添加了一个 MySQL 数据源。

mysql > DESC meteo;

| Field | Type | Null | Key | Default | Extra |
| --- | --- | --- | --- | --- | --- |
| id | int (100) | NO | PRI | NULL | auto_increment |
| date_insert | datetime | NO | | NULL | |
| temperature | float | NO | | NULL | |

按照文档，我加了一个 Table 面板，查询是这样写的……

```
SELECT
  date_insert as 'Date',
  temperature as 'Temperature'
FROM meteo
```

……然后选了「Format as Table」。结果没问题，你也能看到：

*（图：原文此处有一张截图，是查询结果渲染成的表格面板）*

现在我想得到这样一张图：

*（图：原文此处有一张截图，是期望中的时间序列折线图）*

用我这个数据库要怎么做到？——@zigobs

## 回答

MySQL 的[文档页面](https://grafana.com/docs/features/datasources/mysql/?pg=ask-us-anything-your-questions-about-mysql-elasticsearch-grafana-and-more&plcmt=in-text#using-mysql-in-grafana)上有很多例子。

下面这条查询会返回原始的时间序列数据（时间序列就是一串「时间 + 值」的组合）：

```
SELECT
   UNIX_TIMESTAMP(date_insert) as time_sec,
   temperature as value,
   'temperature' as metric
FROM meteo
WHERE $__timeFilter(date_insert)
ORDER BY date_insert ASC
```

如果你想按时间分组（比如按小时或按天），这里有其中一种写法。（文档里还有另一个用 `DIV` 的例子。）

```
SELECT
  MIN(UNIX_TIMESTAMPE(date_insert)) as time_sec,
  avg(temperature) as value
FROM meteo
GROUP BY date_format(date_insert, $interval)
ORDER BY date_format(date_insert, $interval) ASC
```

`$interval` 是一个模板变量，让你能在按分钟、按小时等等之间切换分组粒度，它长这样：

*（图：原文此处有一张截图，是 Grafana 里 `$interval` 模板变量的配置界面）*

上面截图里用的变量查询是：

```
select 'minute'  AS __text,  '%Y%m%d%H%i'  as __value
 union select  'hour'  AS  __text,  '%Ym%d%H'  as  __value
 union select  'day'  AS  __text,  '%Y%m%d'  as  __value
 union select  'month'  AS __text,  '%Y%m'  as  __value
```

**注意：** 上面这个回答给出之后，Grafana 又发过好几个稳定版本。在去年发布的 [v5.4](https://grafana.com/docs/guides/whats-new-in-v5-4/?pg=ask-us-anything-your-questions-about-mysql-elasticsearch-grafana-and-more&plcmt=in-text) 里，我们加了 MySQL 查询构建器（query builder），也就是说大多数情况下你可以不写 SQL 就把查询搭出来。详见[这里](https://grafana.com/docs/features/datasources/mysql/?pg=ask-us-anything-your-questions-about-mysql-elasticsearch-grafana-and-more&plcmt=in-text)。

![同一个 MySQL 表，表格面板吃「宽表」，时间序列面板吃「长表」：把指标名从列名挪到一列数据里，Grafana 才能把它识别成 series。](/images/posts/grafana/237-ask-us-anything-your-questions-about-mysql-elasticsearch-grafana-and-more/01-compare.svg)

> 💡 **译注**：为什么同一条 SQL 在 Table 面板里显示正常，换成 Graph 面板就是空白？因为 Grafana 的时间序列模型要求「每一行 = 某一时刻某一个指标的一个采样点」，也就是三列：时间戳、数值、series 名（即 long format）。而 `SELECT date_insert, temperature` 返回的是「一行 = 一个时刻，多列 = 多个指标」的宽表（wide format），时间序列面板拿不到「这一列叫什么指标」，于是无从画起。`'temperature' as metric` 这个常量列就是在补上 series 名，`UNIX_TIMESTAMP()` 则是把 `datetime` 换成 Grafana 要的 epoch 秒。顺带一提，原文第二条 SQL 里的 `UNIX_TIMESTAMPE` 是笔误（多了一个 E），照抄会报错。

## [问题 #2](https://community.grafana.com/t/how-to-override-metric-name/4388/4?pg=ask-us-anything-your-questions-about-mysql-elasticsearch-grafana-and-more&plcmt=in-text)

能不能给 graph 面板里的指标设置替代名字？默认情况下，指标名是数据源响应里带回来的。比如我想用「My alternative metric #1」代替「metric_1」，用「My alternative metric #2」代替「metric_2」。——@jiltsovs

## 回答

不同数据源的做法不一样：

- Graphite：用 `alias` 或 `aliasByNode` 函数
- Prometheus：metric 页签上的 `Legend format` 字段
- InfluxDB：metric 页签上的 `Alias By` 字段

这些函数是各数据库专属的。所以如果你想让自己的数据源支持这个特性，就得自己去实现。这是我给 [Azure Monitor 数据源](https://github.com/grafana/azure-monitor-datasource/blob/master/src/azure_monitor/response_parser.ts#L33-L54)实现时的做法。

> 💡 **译注**：「重命名图例」看起来是个 UI 小事，为什么会被做进数据源里？因为图例名的来源完全取决于数据源的查询语言：Prometheus 里 series 名就是 `__name__` 标签，改图例本质上是在改标签的展示方式，所以 `Legend format` 是前端对查询结果做的一次模板替换；Graphite 的 `alias()` 则是纯后端函数，服务端算完就把名字改好了；InfluxDB 的 `Alias By` 又是另一套。Grafana 早期没有统一的数据模型抽象，所以这类「看起来通用」的能力只能各数据源各做一遍——这也解释了原文为什么把它当成「想加就得自己写」的插件责任，而不是核心功能。

## [问题 #3](https://community.grafana.com/t/how-to-query-for-null-values/799?pg=ask-us-anything-your-questions-about-mysql-elasticsearch-grafana-and-more&plcmt=in-text)

我有一些任务数据存在 Elasticsearch 里，大概长这样：

```
{
  name : (optional)
  status : [running/waiting]
  @timestamp : ...
}
```

我可以用 `status:running` 查出所有 running 任务的数量；用 `status:running and name:*` 查出所有「有名字的」running 任务数量。那我要怎么查出所有「没给名字」的 running 任务数量？——@spacemoose

## 回答

我们建议你先读一读 [Elasticsearch query string 语法](https://www.elastic.co/guide/en/elasticsearch/reference/current/query-dsl-query-string-query.html#query-string-syntax)。提问者后来发现，可以用一个叫 `_exists_` 的特殊字段名来筛选「任意非空值」。把 `NOT` 布尔运算符和 `_exists_` 组合起来，就能筛选空值。供参考：下面第一条查询会筛出 `name` 字段有值的所有文档，第二条查询会筛出 `name` 字段没有值的所有文档。

*（图：原文此处有两张截图，分别是第一条与第二条查询在 Grafana 里的写法）*

**Grafana Labs 的核心信条之一是** **[built better together（一起构建更好）](https://grafana.com/blog/2019/06/17/how-grafana-labs-is-democratizing-metrics-now/?pg=ask-us-anything-your-questions-about-mysql-elasticsearch-grafana-and-more&plcmt=in-text)****。现在你也可以加入讨论，或者在 Grafana** **[社区论坛](https://community.grafana.com/?pg=ask-us-anything-your-questions-about-mysql-elasticsearch-grafana-and-more&plcmt=in-text)****上提问。**

> 💡 **译注**：为什么 `name:*` 查不出「name 缺失」的文档？因为在 Lucene 的 query string 语法里，`field:value` 这个形式要求字段「存在且值匹配」，一个根本不存在的字段不会匹配任何 `field:*` 模式；而 `name:*` 匹配的是「字段存在、值为任意」，它和「值为 null」并不是互补关系。`_exists_` 是 Elasticsearch 提供的元字段（metadata field），专门用来判断「这个字段有没有值」，`NOT _exists_:name` 才是「字段缺失或为 null」的正解。另外要注意这跟 Grafana 无关——Grafana 只是把查询字符串原样转发给 Elasticsearch，组装 `_exists_` 这件事是在 Elasticsearch 侧完成的。

## 总结

- Grafana 的时间序列面板只认 long format：时间戳列 + 数值列 + 指标名列。SQL 里补一个常量列当 series 名，往往就是「有数据但画不出图」的解法。
- 时间范围与聚合粒度都交给内置变量（`$__timeFilter`、`$interval`），比自己拼 `WHERE` 和 `GROUP BY` 更稳妥，也能让面板跟随右上角的时间选择器联动。
- 图例重命名、指标函数这类能力由数据源插件提供，不同数据源入口和语义都不同；遇到「Grafana 不支持」时，先确认是不是该数据源没实现。
- Elasticsearch 里判断字段为空要用 `NOT _exists_:字段名`，这属于 Elasticsearch 的查询语法，不是 Grafana 的特性。
- 这几条回答都产自 2019 年中期，MySQL query builder、日志查询等后续版本已改变部分用法；照抄 SQL 前先核对当前版本的文档。

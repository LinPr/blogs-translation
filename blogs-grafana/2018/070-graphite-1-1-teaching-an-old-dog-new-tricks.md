# Graphite 1.1：教老狗学新把戏

> 原文标题：Graphite 1.1: Teaching an Old Dog New Tricks
> 原文链接：https://grafana.com/blog/graphite-1-1-teaching-an-old-dog-new-tricks/
> 发布日期：2018-01-12

---

## 核心要点

- Graphite 1.1 最大的改动是**引入 tag 支持**：series 可以用 `name;tag1=value1;tag2=value2` 定义，查询也从「按层级位置拼 glob」变成「按 tag 表达式匹配」，思路与 Prometheus 一致。
- tag 索引不是扫描出来的，而是**独立的 TagDB**：carbon 在写入时自动维护索引，可插拔选型包括 graphite-web 内部库、redis、或实现 Graphite tagging HTTP API 的外部系统；查询入口是新增的 `seriesByTag` 函数。
- **管道语法**让查询从「层层包裹」变成「从左到右」：`sumSeries(...)|scaleToSeconds(60)|movingAverage(30)|alias('api.avg')` 与嵌套写法等价。
- 聚合方式被统一：所有做聚合的函数都支持 `average`/`median`/`sum`/`min`/`max`/`diff`/`stddev`/`count`/`range`/`multiply`/`last`；`sumSeries`、`averageSeries`、`stddevSeries` 等老函数如今都只是 `aggregate` 的别名。
- **1.1.1 重写了集群下的请求路径**：render 请求统一走同一条内部路径，每个后端节点单独成为一个 finder、只需一次内部请求应答，remote 与 local 数据并行取回。
- 另外两个长期影响更大的点：**Python 3.x 全面支持**（2.7 / 3.4 / 3.5 / 3.6 / PyPy）与 **Django 1.8–1.11 支持**；以及自定义函数插件（放进 `functions/custom` 即自动加载，并经 Function API 暴露给 Grafana）。

## 导读

这是 Graphite 维护者写的一篇 1.1 版本巡礼，回答的是「一个 2006 年起步的时序数据库，在 Prometheus 已经赢下新项目的情况下，靠什么继续活着」。答案不是追新，而是补上三块历史欠账：tag（让指标能表达更丰富的维度，也让 Graphite 能当 Prometheus 的长期存储）、管道语法（让查询可组合）、统一聚合（让 API 内部不再各写一套）。技术含量最高的其实是第四节——1.1.1 把集群下的 finder 机制整个换掉，把「前端节点两次往返 + 两套代码」压成「每个后端一次并行请求」。读完你会理解 Graphite 的 tag 模型与 Prometheus 的异同、为什么管道语法是给 Grafana 这类工具铺路，以及为什么 Python 3 移植对这类老项目是生死问题。

---

## 通往 Graphite 1.1

我开始参与 Graphite 是一年多以前的事，当时 [@obfuscurity](https://twitter.com/obfuscurity) 让我帮忙处理几个卡住 Graphite 1.0 发布的问题。那时我完全没想到，一年之后这会变成 262 个提交（还在增加），也没想到在其他 Graphite 维护者（尤其是 [@deniszh](https://twitter.com/deniszh)、[@iksaif](https://twitter.com/iksaif) 和 [@cbowman0](https://twitter.com/cbowman0)）的帮助下，我们给 Graphite 加了这么多新功能。

这个版本里的新增与更新非常多，本文只挑几处重点走一遍：tag 支持、语法与函数更新、自定义函数插件，以及 Python 3.x 支持。

下面这张图把 1.1 的四层改动叠在一起看，四层都指向同一个目标：让查询可组合。

{{< figure src="/images/posts/grafana/070-graphite-1-1-teaching-an-old-dog-new-tricks/03-layers.svg" caption="从存储层到函数层：每一层的改动都在减少「想表达的意思」与「能写出来的查询」之间的落差。" >}}

## Tagging！

这个版本里单项最大的特性就是 tag 支持，它让指标可以被描述得更丰富，也让查询能写得更灵活、更有表达力。

传统上，Graphite 里的 series 是用一套层级命名方案来标识的，靠点号分隔的段（node）组成。这套方案很好用，也很容易映射到 whisper 那样的层级文件树；但它要求用户知道每一段代表什么，而且因为一切都建立在段在层级中的位置之上，想修改或扩展命名方案就非常困难。

tag 系统让用户可以把 series 的信息编码成一组 `tag=value` 对，这些对与 series 名称一起唯一标识一条 series；查询时也不再需要根据特定段的位置去拼 glob 选择器，而是直接写基于 tag 的匹配表达式。这与 [Prometheus](https://prometheus.io/) 用的体系大体相似，也意味着可以让 Graphite 充当 [Prometheus](/oss/prometheus/?pg=graphite-1-1-teaching-an-old-dog-new-tricks&plcmt=in-text) 采集指标的长期存储后端，并且完整支持 tag。

使用 tag 时，series 名称用新的 tagged carbon 格式书写：`name;tag1=value1;tag2=value2`。这个格式对大多数现有 carbon 工具向后兼容，只要改一下指标名就能让既有工具产出 tagged 指标。[OpenMetrics 格式](https://github.com/RichiH/OpenMetrics/blob/master/metric_exposition_format.md)也支持写入，内部会被归一化成标准的 Graphite 格式。

下图示意 tag 的写入与查询两条路径：

{{< figure src="/images/posts/grafana/070-graphite-1-1-teaching-an-old-dog-new-tricks/01-flow.svg" caption="写入时 carbon 维护 TagDB 索引，查询时 seriesByTag 先查索引拿到 series 列表再取数——两条路径在索引处分开，所以查询不必遍历指标树。" >}}

关键在于两边是分开的：数据仍然按名字落在 whisper 里，tag 只活在索引中。

就核心实现而言，tag 系统是一张与指标并存的 tag 数据库（TagDB），让指标能被按单个 tag 值高效检索。索引内部存储在若干可插拔的 tag 数据库之一，目前支持的选项有 graphite-web 内部数据库、redis，或者实现了 Graphite tagging HTTP API 的外部系统。carbon 会自动把见到的任何 tagged series 同步进索引。

新增的 `seriesByTag` 函数用于查询 TagDB，返回所有匹配传入表达式的 series 列表。`seriesByTag` 同时支持精确匹配和正则匹配，可以出现在以前写指标名或 glob 表达式的任何位置。

还有一些新函数专门按 tag 做分组与别名（`groupByTags` 和 `aliasByTags`）；在标准 Graphite 函数里，比如 `aliasByNode`、`groupByNodes`、`asPercent`、`mapSeries` 等，tag 也可以和 node 编号互换使用。

> 💡 **译注**：这里的关键差别是**标识方式**。层级命名把维度编码进位置（`servers.web01.cpu.user`），要加一个新维度就得插进层级，所有既有查询、所有写入端、所有 dashboard 全得跟着改；tag 把维度编码进键值对，加维度只是多一个 tag，位置语义不再存在。代价是失去了「目录树」的天然组织性——你得靠 tag 约定和 `groupByTags` 自己维持秩序，这也是为什么 Prometheus 生态强调命名规范（SemConv 之类）的原因。

## 管道语法与函数更新

Graphite render API 的一大优势是能把多个函数串联起来处理数据；但到目前为止（除非你在用 Grafana 这类工具），写链式查询挺痛苦，因为每个函数都得包在前一个外面。这个版本之后，可以把一个处理函数的输出「管道」给下一个，也可以混用管道和嵌套写法。

比如：

```
alias(movingAverage(scaleToSeconds(sumSeries(stats_global.production.counters.api.requests.*.count),60),30),'api.avg')
```

现在可以写成：

```
sumSeries(stats_global.production.counters.api.requests.*.count)|scaleToSeconds(60)|movingAverage(30)|alias('api.avg')

或

stats_global.production.counters.api.requests.*.count|sumSeries()|scaleToSeconds(60)|movingAverage(30)|alias('api.avg')
```

旧函数 API 另一个让人恼火的地方是聚合实现不一致：API 的不同部分用了不同的函数，还有些聚合干脆哪个函数都不支持。在 1.1 里，所有执行聚合的函数（无论跨 series 还是跨时间区间）现在都支持同一套聚合方式：`average`、`median`、`sum`、`min`、`max`、`diff`、`stddev`、`count`、`range`、`multiply` 和 `last`。这是实现函数的新思路的一部分——强调复用共享积木，以保证 API 的一致性，并解决「某个函数不支持当前任务所需聚合」的问题。

为此新增了一批函数，每个都覆盖了原先一整族「老」函数的功能：`aggregate`、`aggregateWithWildcards`、`movingWindow`、`filterSeries`、`highest`、`lowest` 和 `sortBy`。

每个这类函数都接受一个聚合方法参数，例如 `aggregate(some.metric.*, 'sum')` 与 `sumSeries(some.metric.*)` 功能相同。

换不同的聚合方法，它也能替代 `averageSeries`、`stddevSeries`、`multiplySeries`、`diffSeries`、`rangeOfSeries`、`minSeries`、`maxSeries` 和 `countSeries`。这些函数现在都实现为 `aggregate` 的别名，而且它支持以前缺失的 `median` 和 `last` 聚合。

其他函数同理：`summarize`、`smartSummarize`、`groupByNode`、`groupByNodes` 以及新增的 `groupByTags` 现在都支持这套标准聚合。怀念 `sortByMedian` 或 `highestRange` 的日子过去了。

关于可用函数的更多信息，见[函数文档](http://graphite.readthedocs.io/en/1.1.1/functions.html#module-graphite.render.functions)。

> 💡 **译注**：管道语法看起来只是「语法糖」，但它改变的是**查询的构造方式**。嵌套写法必须从最内层往外读，改中间一步就要重排括号；管道写法是从左到右的数据流，中间插一步、去掉一步都不影响其他部分。对 Grafana 这类要程序化生成查询的工具更关键——生成管道只需要按顺序 push，生成嵌套则要维护一个越来越深的包裹结构。这也是为什么同期 Grafana 侧在推查询编辑器的「可视化拼装」能力。

## 自定义函数

无论内置函数有多少，总会存在特定用例：要么需要自定义函数去做本来做不到的分析，要么需要一个方便的别名来封装一条复杂函数链或一组特定参数。

在 Graphite 1.1 里，我们支持了轻松添加一次性自定义函数，也支持创建和分享可提供一个或多个函数的插件。

每个函数插件打包成一个简单的 Python 模块，放进 `functions/custom` 目录后就会被 Graphite 自动加载。

下面这个简单插件会把传给它的每条 series 名称转成大写：

```python
from graphite.functions.params import Param, ParamTypes

def toUpperCase(requestContext, seriesList):
  """Custom function that changes series names to UPPERCASE"""
  for series in seriesList:
    series.name = series.name.upper()
  return seriesList

toUpperCase.group = 'Custom'
toUpperCase.params = [
  Param('seriesList', ParamTypes.seriesList, required=True),
]

SeriesFunctions = {
  'upper': toUpperCase,
}
```

安装之后，这个函数不仅能直接在 Graphite 里用，还会通过新的 Function API 暴露出来——它允许 Grafana 这类工具自动加载函数定义和文档。也就是说，用户能像使用内置函数一样选择和调用这个新函数。

关于编写和使用自定义函数的更多信息，见[文档](http://graphite.readthedocs.io/en/1.1.1/functions.html#function-plugins)。

## 集群相关更新

从 0.9 到 1.0 最大的改动之一是重写集群代码，而在 1.1.1 里这一过程又往前走了一步，目标是优化 Graphite 在集群部署下的性能。过去很常见的情况是：一个请求要求前端节点多次向后端节点发请求，先找出匹配的 series，再去取数据；而处理 remote 与 local series 的代码也过于复杂。1.1.1 换了新做法：所有 render 数据请求在内部走同一条路径，多个后端节点各自单独处理，而不再被归并成一个 finder。这大幅简化了代码库，更容易理解和推理，同时让 finder 的设计灵活得多。这些改动之后，render 请求现在对每个后端节点只需一次内部请求就能应答，并且 remote 与 local 数据的请求全部并行执行。

{{< figure src="/images/posts/grafana/070-graphite-1-1-teaching-an-old-dog-new-tricks/02-compare.svg" caption="1.0 的分组 finder 需要前端节点两次往返，1.1.1 把每个后端节点拆成独立 finder 并并行取数。" >}}

为了保持 Graphite 横向扩展的能力，tag 系统在集群环境下也能无缝工作：每个节点负责自己上面存的那些 series。通过 `seriesByTag` 加载 tagged series 的调用会被扇出到各后端节点，结果在查询节点上合并——与非 tagged series 的流程完全一致。

## Python 3 与 Django 1.11 支持

Graphite 1.1 终于带来了 Python 3.x 支持，graphite-web 和 carbon 现在都针对 Python 2.7、3.4、3.5、3.6 和 PyPy 做了测试。Django 1.8 到 1.11 也都支持。把 Python 2.x 与 3.x 之间的兼容问题理清楚，工作量相当大，但对项目的长期支持来说是一大步。新的 Django 2.x 系列只支持 Python 3.x，我们之后需要评估对 Python 2.x 的长期支持策略，好在 Django 1.11 系列支持到 2020 年，有时间考虑各种选项。

> 💡 **译注**：为什么 Python 3 移植对 Graphite 是生死问题，而不是「顺手升级」？因为这个项目的核心是**插件生态**（数据源、函数、存储后端）和**嵌入场景**（很多发行版和监控系统把它当库用）。当发行版开始默认只带 Python 3、当 Django 2.x 只支持 Python 3 时，一个停留在 2.x 的项目会从「能装」变成「装不上」，插件作者也会先跑掉。1.1.1 把 2.7/3.4/3.5/3.6/PyPy 全部纳入测试矩阵，实际是在保住生态的入口。

## 留意这个领域

让生态里的其他工具支持这些新功能的工作正在进行：添加 [collectd 的 tagging 支持](https://github.com/collectd/collectd/pull/2631)、[带 tags 的 Prometheus remote read/write](https://github.com/prometheus/prometheus/pull/3533)（以及 [Graphite 原生支持 Prometheus remote read/write](https://github.com/graphite-project/graphite-web/pull/2195)），最后但同样重要的是 [Grafana 里的 Graphite tag 支持](https://github.com/grafana/grafana/pull/10139)。

1.1.x 的新能力打开了很多可能性，我们很期待看到社区怎么把它们用起来。

下载 1.1.1 版本，[这里](https://graphite.readthedocs.io/en/latest/releases/1_1_1.html)是 release notes。

---

## 总结

- **tag 不是「给指标加标签」，而是换掉标识模型**：从「层级位置」变成「键值对集合」，加维度不再需要改层级，代价是失去目录树的天然秩序，得靠约定和 `groupByTags` 维持。
- **TagDB 是可插拔的独立索引，与数据分开存**：默认是 graphite-web 内部库，也可换 redis 或外部 HTTP API；carbon 负责写入时同步索引，`seriesByTag` 负责查询。这意味着索引损坏与数据损坏是两类不同的故障。
- **管道语法的真正收益在工具侧**：人工写查询只是顺手，程序化生成查询（Grafana 的查询编辑器、dashboard as code）才是刚需，因为管道是线性的、可增量构造的。
- **统一聚合解决了「函数与聚合的组合爆炸」**：把 N 个函数 × M 种聚合收敛成「`aggregate` + 聚合方法参数」，老函数退化为别名，缺的 `median`/`last` 也补上了。
- **1.1.1 的集群改动是性能与可维护性的双重修复**：每个后端节点独立成 finder、一次内部请求应答、remote/local 并行，把原先「两次往返 + 两套代码」的结构拆掉了。
- **Python 3 支持的真实意义是保住生态入口**：Django 2.x 只支持 Python 3，发行版也在迁移；测试矩阵覆盖 2.7/3.4/3.5/3.6/PyPy，插件作者才不会因运行时版本而放弃。顺带一个坑：`functions/custom` 里的自定义函数会被自动加载执行，该目录的写权限应按代码仓库而非配置目录来管。

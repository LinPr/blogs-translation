# Loki 2.0 发布：在查询日志的同时转换日志，并在 Loki 内部直接配置告警

> 原文标题：Loki 2.0 released: Transform logs as you’re querying them, and set up alerts within Loki
> 原文链接：https://grafana.com/blog/loki-2-0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki/
> 发布日期：2020-10-29

---

## 核心要点

- Loki 2.0 的核心变化是把「解析」从写入期搬到查询期：parser 阶段（logfmt / json / regex）可以把日志正文里的字段变成标签，随后用 `|=`、`!=`、`|~`、`!~` 之外的字段条件过滤。
- `unwrap` 阶段把抽出的字段转成时间序列样本，交给 `sum_over_time`、`avg_over_time`、`stddev_over_time`、`stdvar_over_time`、`max_over_time`、`min_over_time`、`quantile_over_time` 七个聚合函数使用——这是 Loki 第一次能对高基数数据做聚合。
- 解析失败不会静默：Loki 会给该行打上 `__error__` 标签，可以用它挑出失败行定位原因，再反向排除这些行。
- `label_format` 与 `line_format` 基于 Go 模板语法，可以在展示层重写日志行、纵向对齐或截断内容。
- 告警不再依赖 Grafana：Loki 内置了分布式规则评估引擎，用 Prometheus 规则语法写任意 LogQL 查询，结果直接发给现成的 Prometheus Alertmanager。
- `boltdb-shipper` 摘掉了 experimental 标记，Loki 从此只需要一个对象存储（S3、GCS、文件系统等），不再需要 DynamoDB、Bigtable、Cassandra 这类独立索引库。

## 导读

这篇是 Loki 2.0 的发布公告，回答的是一个很具体的矛盾：Loki 靠「小索引 + 小 labelset」换来了低成本，但这个设计同时限制了查询能力——写入时没进索引的字段，查询时基本用不上。2.0 的答案是把这些能力后移到查询期：先 parse 出标签，再 filter、format，最后用 `unwrap` 把字段变成样本做聚合，甚至直接在 Loki 里跑告警规则。读完你会知道 LogQL 2.0 的四个新阶段各自解决什么、`__error__` 标签怎么用来排错，以及为什么「去掉独立索引库」对运维成本的影响可能比新语法更大。

---

距离 [Loki 1.0 GA 发布](https://grafana.com/blog/2019/11/20/loki-reaches-ga-with-v1.0.0-release/?pg=loki-2-0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki&plcmt=in-text)差不多一年了。这段时间里我们看到了采用率的明显上扬：Grofers、Paytm Insider 这样的企业，在 Grafana 的托管服务上和自建环境里都在用 Loki。这一年里，我们通过[并行化](https://grafana.com/blog/2020/02/05/new-feature-in-loki-v1.3-the-query-frontend/?pg=loki-2-0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki&plcmt=in-text)和[查询优化](https://grafana.com/blog/2020/06/08/how-a-regex-simplification-in-loki-increased-performance-by-up-to-300x/?pg=loki-2-0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki&plcmt=in-text)在性能上取得了很大进展。在[上一个版本 1.6.0](https://grafana.com/blog/2020/08/13/loki-1.6.0-released-metric-query-performance-up-to-10x-faster-push-logs-from-any-client-to-promtail-query-language-and-logcli-enhancements-and-more/?pg=loki-2-0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki&plcmt=in-text) 中，我们继续为提升性能重构代码，同时给查询语言加了几个小特性，比如二元运算。

Loki 小索引带来的运维收益是巨大的。任何用过 Loki 的人都会很快意识到它带来的优势。但是，这个对 Loki 性能至关重要的小索引与小标签集，也限制了查询能做什么，而我们不喜欢限制。

这就是我们决定对 Loki 做一次大幅度改进的原因，也是我们非常激动地宣布 Loki 2.0 发布的原因。在 Loki 2.0 中，我们解锁了一整套全新的查询语言特性，让标签可以在查询时抽取，从而消除了此前的限制。

现在我们能同时拿到两个世界的好处：写入期只用一小批标签来索引日志，再配上一门完整的查询语言，让你在查询时抽取更多标签——查询的可能性只受你的想象力限制。

下面直接进入新特性！

## 在查询时从日志行中抽取标签

先看看 2.0 新增的查询语言能力。

用 `|=`、`!=`、`|~`、`!~` 对日志内容做过滤，以及用 `rate`、`count_over_time` 把日志转成指标——这些在 Loki 1.x 里就有了。接下来要讲的 parser、`label_format`、`line_format`、`unwrap` 以及新增的聚合函数，才是 2.0 新增的部分。我觉得最好用例子来讲清楚它们怎么工作，那我们开始。

### Parse（解析）

一切从这里开始：如何在查询时抽取标签。举个例子，看一条 Loki distributor 的日志。

> 💡 **译注**：原文从这一段起配了一串 Grafana Explore 的截图，用来对比「同一条查询在加上 parser 阶段之后，返回的标签多了哪些」。截图在抓取时没能随正文保留，所以下面几段读起来像是在描述你看不到的画面——它们说的其实是同一件事：先不加 parser 查一次，标签只有 `job`、`pod` 这几个；查询末尾加上一个 `| logfmt`，日志行里的每个 key=value 就都变成标签了。同理，`| json` 和 `| regexp "..."` 各自对应一种日志格式的解析方式。

然后再看它返回的标签。

现在，我们对这条查日志的查询做一个简单的改动。

但这次再看标签……

就这样，这条 [logfmt](https://brandur.org/logfmt) 格式日志里的每一个 key=value 对都变成了标签！

你没用 logfmt？没关系，我们也覆盖到了。

Regex（正则）：

JSON：

> **注意**：对 JSON，我们用下划线把嵌套对象的元素拼接起来做扁平化——比如 `response` 对象里的字段会变成 `response_status` 这样的键。我们计划在未来进一步扩展 JSON 处理能力，但那需要引入一门自己的语言，所以目前采用的是一种更简单的做法。

这就是第一步：把日志内容抽成查询期标签。接下来看看这带来了什么。

> 💡 **译注**：为什么是查询期而不是写入期？因为 Loki 的成本模型几乎全部押在索引上——索引越大，你要跑的存储、要付的钱、要做的 compaction 全都跟着涨。写入期抽取意味着每条日志都要被 parse 一遍、每个新字段都要进索引，高基数字段（比如 `request_id`）会直接把索引撑爆。查询期抽取把这份代价限定在「真正查这几小时数据」的那次查询上，而且可以只为这一次查询临时引入字段，用完即弃。这也是它与 Elasticsearch 那种「索引所有字段」思路最本质的分歧。

### Filter（过滤）

Loki 2.0 带来了强大得多的过滤能力。在已有过滤表达式的基础上，你现在可以按 parser 阶段抽出来的内容做过滤。看个例子：只保留抽出的 `duration` 大于 1s、且 `query_type=filter` 的日志行。

注意这里 Loki 会智能地推断某些内容的类型，在这个例子里它按 Golang 风格把 *1s* 解析成了时长。

在这些新特性里，过滤器同时也是错误处理的重要一环。如果某一行的处理出了问题，Loki 会给它打上一个名为 `__error__` 的新标签，值为错误名称。你可以用它挑出出错的日志来弄清原因。

在这个例子里，这些行不是 JSON，所以在 `json` 阶段解析失败了。一旦你知道问题所在，也就可以同样轻松地把这些行排除掉。

### Format（格式化）

减轻看日志的人的负担也变容易了。Loki 2.0 允许你在日志展示时重写日志行，能把长这样的日志：

变成这样：

`label_format` 和 `line_format` 借助 Go 的模板语法，让你挑选要展示的日志行。它还带来额外好处，比如把日志内容纵向对齐或截断。

### Graph（画图）

也许比新的过滤能力更令人兴奋的，是你能怎样把日志当指标来可视化。许多新的指标聚合函数可以利用 `unwrap` 阶段——它把抽出的标签变成一个时间序列样本，从而能在以下任意函数中使用：

- sum\_over\_time
- avg\_over\_time
- stddev\_over\_time
- stdvar\_over\_time
- max\_over\_time
- min\_over\_time
- quantile\_over\_time

看个例子：从 NGINX access 日志里画出 `request_time` 的 99 分位，按目标服务器聚合。

再想象一下，把同一条查询改成按客户端请求 IP 聚合。

你能看到我们正在解锁一件新鲜而令人兴奋的事：对高基数数据做聚合的能力。

再给几个例子。

最后一个例子里还出现了另一个东西：`duration(duration)`。这是在告诉 Loki 把 `duration` 标签的值按 Golang duration 解析（带时间单位，比如 *ms* 或 *s*）。对更多类型的支持（例如 kb 和 mb）很快就会到来。

![LogQL 2.0 的处理阶段：索引里仍只有少量标签，parser 在查询时把正文解析成标签，filter/format 在标签上筛选与重写，最后 unwrap 把字段变成样本交给聚合函数。](/images/posts/grafana/533-loki-2-0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki/01-query-pipeline.svg)

## 从任意查询生成告警

这些新查询特性非常令人兴奋，尤其是与 Loki 2.0 的另一个重大改进结合时：直接把 Loki 里的日志生成告警，并发送给 [Prometheus](https://grafana.com/oss/prometheus/?pg=loki-2-0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki&plcmt=in-text) Alertmanager。

以前，要用 Loki 做告警，你得把 Loki 配成一个 Prometheus 数据源，再让 Grafana 用它来生成 Grafana 告警。在 Loki 2.0 中，我们集成了一个分布式的规则评估引擎，你可以用熟悉的 Prometheus 规则语法写任意 Loki 2.0 查询来生成告警语句。告警随后发给开箱即用的 Prometheus Alertmanager，生成和发送告警变得非常容易。

> 💡 **译注**：这一条的意义不只是「少配一个组件」。此前 Loki 的告警必须绕道 Grafana，意味着告警规则的求值、去重、静默全都由 Grafana 负责，Loki 只是个数据源；一旦 Grafana 挂了或者网络断了，日志类告警就跟着哑掉。把 ruler 放进 Loki 之后，告警链路与日志存储同生共死，规则也终于可以像 Prometheus 那样随集群一起版本化和分发。

## 不再需要独立的索引存储

Loki 2.0 最后一条真正令人兴奋的消息是：`boltdb-shipper` 索引类型摘掉了 *experimental* 标记。

在 [Loki v1.5.0 中，我们引入了一个新的索引选项 boltdb-shipper](https://grafana.com/blog/2020/05/20/loki-v1.5.0-released-with-no-more-dependency-on-a-separate-index-store/?pg=loki-2-0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki&plcmt=in-text)。这个新索引让你只用一个对象存储（S3、GCS、Filesystem 等）就能跑 Loki；你不再需要单独搭一套专用索引库（DynamoDB、Bigtable、Cassandra 等），也不再需要承担随之而来的额外成本！在 2.0 里，它已经是生产可用的了。在 Grafana Labs 内部，我们眼下就在把集群往这个方向迁移——或者说，正在敲着键盘迁。

![存储拓扑的变化：1.x 的 chunk 与 index 分居两套系统，boltdb-shipper 把索引也写成对象存储里的 boltdb 文件，于是「一个桶」就是 Loki 的全部状态。](/images/posts/grafana/533-loki-2-0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki/02-single-store.svg)

## 更多信息

今天请收看我们的 ObservabilityCON 场次[用日志与 Grafana 做可观测性](https://grafana.com/go/observabilitycon/2020/observability-with-logs-grafana/?pg=loki-2-0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki&plcmt=in-text)。最后会有现场 Q&A！

不想自己运维 Loki，或者只是想试试这些新东西？[注册 Grafana Cloud 的 30 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=loki-2-0)。开箱你就会得到一个接好 Grafana 的 Loki 实例，以及一个带全新告警规则 UI 的 Alertmanager——几分钟内就能开始写入日志、生成告警。

前往[发布页面](https://github.com/grafana/loki/releases/tag/v2.0.0)开始使用。

升级 Loki 集群需要注意什么，完整细节见[升级指南](https://grafana.com/docs/loki/latest/upgrading/?pg=loki-2-0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki&plcmt=in-text#200)。这里面有几处你应当留意的地方！

可以看 Ward Bekker 这段很棒的视频，进一步探索和解释 2.0 的新特性。

查看新的 [LogQL 文档](https://grafana.com/docs/loki/latest/logql/?pg=loki-2-0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki&plcmt=in-text)。

了解 [Single Store Loki（boltdb-shipper）](https://grafana.com/docs/loki/latest/operations/storage/boltdb-shipper/?pg=loki-2-0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki&plcmt=in-text)的更多内容。

---

## 总结

- **限制来自设计取舍，不来自实现偷懒**：Loki 的小索引是为了便宜，代价是查询只能用写入期定好的标签；2.0 没有破坏这个前提，而是把解析挪到查询期。
- **能力边界要按「查询期算力」重新估**：`unwrap` 让 `quantile_over_time` 能作用在抽出的字段上，等于可以对高基数数据做分位数聚合，这是 1.x 完全做不到的事。
- **排错要先看 `__error__`**：parse 失败的行不会消失，而是带上 `__error__` 标签；先把它选出来看原因，再决定是修格式还是排除。
- **升级前必读 upgrade guide**：2.0 涉及查询语言和索引配置的变化，公告明确提醒「有几处需要留意的地方」，不要直接替换二进制了事。
- **成本收益最大的一条可能不是语法**：`boltdb-shipper` 转正意味着不必再为 Loki 单独运维 DynamoDB / Bigtable / Cassandra，这套索引库的容量规划与账单一起消失。
- 一句话：2.0 把 Loki 从「便宜的日志检索」推进到「能在日志上做指标级分析、并自己发告警」。

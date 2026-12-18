# 如何用 Loki 的 LogQL 写出快速查询，几秒钟过滤 TB 级日志

> 原文标题：How to create fast queries with Loki’s LogQL to filter terabytes of logs in seconds
> 原文链接：https://grafana.com/blog/how-to-create-fast-queries-with-lokis-logql-to-filter-terabytes-of-logs-in-seconds/
> 发布日期：2020-12-09

---

## 核心要点

- LogQL 的过滤分三层，性能依次下降：label matchers（走索引）→ line filters（逐行字符串）→ label filters（解析后比较），顺序写反就是白白扫数据。
- 一条查询**至少要有一个等值匹配**（如 `{cluster="us-central1"}`），否则 Loki 得扫全部索引数据；唯一例外是含字面量的单条正则，如 `{container=~"promtail|agent"}`。
- 反面写法是纯否定或纯通配：`{job=~".*/queue"}`、`{namespace!~"dev-.*"}` 都会退化成全量扫描。
- line filters 的链式顺序极重要：先放能砍掉最多行的条件，`|= "err" != "timeout"` 这类等值/不等值可以跑在百万行上，而 `|~` RE2 正则不行。
- `|~ "error|fatal"` 会被 Loki 优化掉，当作 `error` 或 `fatal` 处理，不真正执行正则。
- 解析器里 `| json`、`| logfmt` 很快，`| regex` 很慢；作者的惯用法是先用 line filter 把行数压下来，再解析、再用 label filter 做数值比较。

## 导读

这篇回答的是「为什么同样查 Loki，别人的查询几秒出结果，我的要跑几分钟」。答案不在机器规格，而在过滤器的排列顺序：LogQL 的三层过滤是按代价递增的，把便宜的先跑、贵的后跑，就能把 TB 级扫描压到 MB 级。读完你会拿到一套可操作的规则——怎么写 label matchers 才走索引、line filter 怎么排序、什么时候该把字段提升成 label、以及 `| logfmt` 前面为什么必须垫一个 line filter。文中所有反例都是作者从真实 Loki 运维里挑出来的。

---

LogQL 是 [Loki](https://grafana.com/oss/loki/?pg=how-to-create-fast-queries-with-lokis-logql-to-filter-terabytes-of-logs-in-seconds&plcmt=in-text) 的查询语言，它大量借鉴了 Prometheus 的 PromQL。但到了过滤日志、从草堆里找针这件事上，这门查询语言又非常 Loki 专属。本文给你全部技巧，用来写出能在几秒内过滤 TB 级数据的快速过滤查询。

在 Loki 里，你可以用三种类型的过滤器：

![LogQL 的三层过滤：label matchers 走索引、line filters 逐行匹配、label filters 要解析再比较，代价依次上升，顺序决定了整条查询的成本。](/images/posts/grafana/554-how-to-create-fast-queries-with-lokis-logql-to-filter-terabytes-of-logs-in-seconds/01-filter-pipeline.svg)

## Label matchers

[Label matchers](https://prometheus.io/docs/prometheus/latest/querying/basics/#instant-vector-selectors) 是你的第一道防线，也是大幅削减待搜索日志量（比如从 100TB 降到 1TB）的最佳手段。当然，这意味着你的 agent 端要有[良好的 label 规范](https://grafana.com/blog/2020/08/27/the-concise-guide-to-labels-in-loki/?pg=how-to-create-fast-queries-with-lokis-logql-to-filter-terabytes-of-logs-in-seconds&plcmt=in-text)：基本上，label 应该定义你的工作负载（cluster、namespace、container 这几个就很好），让你能在多个维度上切分数据。例如：

- 我的应用，跨所有集群
- 我的应用，在 dev namespace 下，跨所有集群
- 我的 prod namespace
- 等等

经验法则是：**你至少需要一个等值匹配**（例如 `{cluster="us-central1"}`）。否则你就得把整个索引数据都拉出来。不过有一个例外：你可以只用一条正则匹配，前提是它包含一个或多个字面量，比如 `{container=~"promtail|agent"}`，因为 Loki 能把这种情况优化掉。下面是一些好例子和坏例子：

好：

`{cluster="us-central1"}`

`{container="istio"}`

`{cluster="us-central1", container=~"agent|promtail"}`

坏：

`{job=~".*/queue"}`

`{namespace!~"dev-.*"}`

> 💡 **译注**：为什么纯否定匹配会退化成全量扫描？因为 Loki 的索引是按「label 组合 → chunk 列表」建的倒排结构，`!~` 无法从倒排里直接定位到一个有限集合，只能枚举所有流再逐个排除。同理，`.*` 这类前缀通配也让索引前缀查找失效。Loki 的优化器能识别「正则里含字面量」的情况（`promtail|agent` 会被拆成两个等值查询再合并），这才是那个例外的由来。

## Line filters

Line filters 是你的第二好友，因为它们非常快。它们可以过滤出包含（`|=`）或不包含（`!=`）某段字符串的日志，也可以用 RE2 正则匹配（`|~`）或不匹配（`!~`）某个模式。它不是必须的，但你应该把它紧跟在 [label matchers](#label-matchers) 之后。

你可以串联多个这样的过滤器，但要注意顺序在这里影响极大。你想让过滤掉最多行的那些排在前面，然后再用正则——正则比等值/不等值慢，但此时它要处理的行已经少得多了。在百万行上跑等值和不等值是完全可以接受的，但用正则就很可能会慢。

这里同样有个例外：`|~ "error|fatal"` 会被 Loki 优化掉，实际上等同于 `error` 或 `fatal`，不会执行任何正则。

一个好的做法是：先加一个匹配你目标内容的过滤器，比如 `|= "err"`，执行一次，然后不断加不等值条件把不想要的排除掉，直到写成类似 `|= "err" != "timeout" != "cancelled" |~ "failed.*" != "memcached"` 这样。这时如果你发现大部分 error 其实来自 memcached，就把它挪到第一位：`!= "memcached" |= "err" != "timeout" != "cancelled" |~ "failed.*"`。这样后续的过滤器需要执行的次数就更少。

Line filters 也很适合用来找 IP、trace ID，或者任何标识符。所以 `{namespace="prod"} |= "traceID=2e2er8923100"` 是一条好查询。当然，如果你想要这条 trace 里所有匹配某个正则的日志，就把 `|~ "/api/v.+/query"` 加在 ID 过滤之后，这样它就不必对 prod namespace 里的每一行都执行。

## Label filters

Label filters 提供更复杂的比较（时长、数值等），但它们通常需要先提取 label，再把 label 值转成另一种类型。这意味着它们通常最慢，所以应该放在最后用。

> 好，这里透露个小秘密：其实你可以在不提取 label 的情况下使用 label filters（配合 `| json` 或 `| logfmt` 这类解析器）。Label filters 也能作用在索引 label 上。所以比如 `{job="ingress/nginx"} | status_code >= 400 and cluster="us-central2"` 是能正常工作的，但你真正该问自己的是：这个 `status_code` 是不是真的需要作为索引 label？一般来说不需要，不过如果是为了把高流量 stream（每秒超过一千行）拆成多个 stream，你可以考虑把 `status_code` 提取成 label。

虽然 `| json` 和 `| logfmt` 解析器很快，但 `| regex` 那个相当慢。这也是为什么我在用解析器时，总会在它前面垫一个 line filter。比如在我的 Go 应用里（包括 Loki），所有日志都带上了文件名和行号（这里的 `caller=metrics.go:83`）：

```
level=info ts=2020-12-07T21:03:22.885781801Z caller=metrics.go:83 org_id=29 traceID=4078dafcbc079822 latency=slow query="{cluster=\"ops-tools1\",job=\"loki-ops/querier\"} != \"logging.go\" != \"metrics.go\" |= \"recover\"" query_type=filter range_type=range length=168h0m1s step=5m0s duration=54.82511258s status=200 throughput=8.3GB total_bytes=454GB
```

所以当我想过滤慢请求时，我会把打印延迟的那行日志的文件与行号当作 line filter，然后再解析、再用 label filter 比较。

```
{namespace="loki-ops",container="query-frontend"} |= "caller=metrics.go:83" | logfmt | throughput > 1GB and duration > 10s and org_id=29
```

> 💡 **译注**：这条查询的结构值得记下来——`|= "caller=metrics.go:83"` 之所以有效，是因为它在日志行里做**字面子串**匹配，能把「只由 query-frontend 打印的慢查询汇总行」从同一 namespace 的所有日志里挑出来，可能只占千分之一。之后 `| logfmt` 只对这千分之一的行做解析，`throughput > 1GB` 的比较才负担得起。反过来写（先 `| logfmt` 全量解析再筛）在 TB 级数据上基本等同于不可用。这就是「三层过滤」的实质：**不是语法问题，是把计算量按代价从小到大重新排序**。

## 结论

这三种过滤器（label matchers、line filters、label filters）就像一条流水线，逐步处理你的日志。你应该尽量在每一步就削减尽可能多的数据，因为后续每一步对每一行的处理都更可能更慢。

希望你喜欢我这些在 Loki 里写快速过滤查询的技巧。记得去读我们网站上的完整 [LogQL 文档](https://grafana.com/docs/loki/latest/logql/?pg=how-to-create-fast-queries-with-lokis-logql-to-filter-terabytes-of-logs-in-seconds&plcmt=in-text)，也告诉我你接下来想让我写哪些 how-to！

你可以[自己安装 Loki](https://grafana.com/docs/loki/latest/installation/?pg=how-to-create-fast-queries-with-lokis-logql-to-filter-terabytes-of-logs-in-seconds&plcmt=in-text) 来试用，或者用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-create-fast-queries-with-lokis-logql-to-filter-terabytes-of-logs-in-seconds&plcmt=in-text) 几分钟内上手。我们刚刚发布了新的免费和付费 Grafana Cloud 套餐，覆盖各种使用场景——[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

---

## 总结

- **过滤器的顺序就是性能**：同样的条件换个顺序，可能从秒级变成分钟级；规则永远是「能砍最多行的排最前」。
- **一条等值 matcher 是硬门槛**：没有它 Loki 只能拉全量索引；含字面量的单条正则是唯一的例外，纯否定、纯通配都不算。
- **正则一律往后放**：`|~` 慢于 `|=` 和 `!=`，唯一可以放心用的是含字面量、会被 Loki 优化掉的形态（`"error|fatal"`、`"promtail|agent"`）。
- **解析器前必垫 line filter**：`| regex` 尤其慢，`| logfmt` / `| json` 也需要先靠子串匹配把行数压下来。
- **别急着把字段提升成索引 label**：`status_code` 这类高基数字段进索引会把流炸开；只有在单流每秒上千行、确实需要拆分时才值得。
- 一句话：LogQL 写得快不快，取决于你把昂贵的操作留给了多小的数据集。

> 原文作者：Cyril Tovena

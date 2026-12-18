# 如何用 Elasticsearch 和 Grafana 在 Tempo 里找 trace

> 原文标题：How to find traces in Tempo with Elasticsearch and Grafana
> 原文链接：https://grafana.com/blog/how-to-find-traces-in-tempo-with-elasticsearch-and-grafana/
> 发布日期：2020-12-08

---

## 核心要点

- Tempo 本身不提供 trace 检索：它只负责海量 trace 的写入、落到对象存储、以及按 ID 取回，找 trace 这件事必须借外部数据源。
- 把 Elasticsearch 接到 Tempo 的方法是在 Elasticsearch 数据源里配一条 **data link**，让 Grafana 在日志字段里找名为 `traceID` 的字段，命中就拼出跳转链接。
- 配好之后在 Explore 里就能从一行日志直接跳到对应的 Tempo trace，等于把 Elasticsearch 的全部查询能力变成了 trace 发现入口。
- Elasticsearch 生态默认面向 JSON 日志，而 Grafana Labs 内部偏好 logfmt，所以要先用 Filebeat 的自定义 pipeline processor 把 logfmt 的 key/value 拆成独立字段。
- 作者自承不是 Elasticsearch 专家（Grafana Labs 内部用 Loki），示例仓库因此欢迎 PR 修正；它面向的是「日志已经在 Elastic 里、又想用 Tempo」的人。

## 导读

这篇要解决的问题很具体：刚发布的 Tempo 只按 trace ID 取数据，那第一条 trace ID 从哪来？答案是日志。文章给出了一条可复制的路径——把 trace ID 作为字段写进 Elasticsearch 日志，再用 Grafana 的 data link 把它变成跳转入口。读完你会知道 data link 需要什么样的字段名、logfmt 日志怎么变成可链接的字段、以及为什么这条链路只在「日志里已经带了 traceID」时才成立。附带一个可用示例仓库，可以直接照着跑。

---

[Grafana Tempo](https://grafana.com/oss/tempo/?pg=how-to-find-traces-in-tempo-with-elasticsearch-and-grafana&plcmt=in-text) 是[刚刚发布](https://grafana.com/blog/2020/10/27/announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system/?pg=how-to-find-traces-in-tempo-with-elasticsearch-and-grafana&plcmt=in-text)的分布式追踪后端，它的 trace 发现能力依赖与其他数据源的集成。Tempo 的职责是存下海量 trace、把它们放进对象存储、并按 ID 检索。日志和其他数据源则让用户能比以往更快、更强地直接跳到 trace 上。

之前我们研究过用 [Loki 和 exemplar](https://grafana.com/blog/2020/11/09/trace-discovery-in-grafana-tempo-using-prometheus-exemplars-loki-2.0-queries-and-more/?pg=how-to-find-traces-in-tempo-with-elasticsearch-and-grafana&plcmt=in-text) 来发现 trace。这篇文章我们换一个日志方案——Elasticsearch，配合 Grafana，把日志直接连到 trace。

## 开始动手

我们用一个[示例仓库](https://github.com/joe-elliott/tempo-elastic-example)，带你搭起 Elasticsearch 和 Tempo，分别存日志和 trace。此外我们会用 Grafana 可视化这些数据源，并提供一套从日志发现 trace 的简单机制。如果你想自己动手试，主 readme 里有逐步说明。

还要说明一点：我离 Elasticsearch 专家差得很远，Grafana Labs 内部用的是 [Loki](https://grafana.com/oss/loki/?pg=how-to-find-traces-in-tempo-with-elasticsearch-and-grafana&plcmt=in-text)。如果你发现明显问题，欢迎直接给示例提 PR。

## Elasticsearch 的 data link

把 Elasticsearch 链接到 Tempo 的诀窍是使用 [data link](https://grafana.com/docs/grafana/latest/datasources/elasticsearch/?pg=how-to-find-traces-in-tempo-with-elasticsearch-and-grafana&plcmt=in-text#data-links)。在 Elasticsearch 数据源配置里，它长这样：

*（原文此处是一张截图：Elasticsearch 数据源配置页里的 Data Links 设置界面。）*

配置好之后，Grafana 会去找一个名为 `traceID` 的 Elasticsearch 字段。一旦找到，Grafana 就用这个 ID 拼出一条指向 Tempo 数据源的链接。

data link 配好之后，在 Explore 里就能从日志直接跳到 trace：

*（原文此处是一张截图：Explore 里 Logs 面板的某一行日志旁边出现了指向 Tempo 的链接。）*

![从 Elasticsearch 日志跳到 Tempo trace 的链路：日志里的 traceID 字段被 data link 捕获，再按 ID 向 Tempo 取回整条 trace——Tempo 全程不建索引。](/images/posts/grafana/553-how-to-find-traces-in-tempo-with-elasticsearch-and-grafana/01-trace-discovery.svg)

这样一来，你 Elasticsearch 日志后端的全部能力，都能用来找 trace 了。

> 💡 **译注**：这里的关键设计取舍是「Tempo 不做索引」。Jaeger、Zipkin 会把 tag、service、operation 全建成索引，查询灵活但存储成本极高（索引往往比 trace 本体还大）。Tempo 只把 trace 按 ID 写进对象存储，成本低到可以「全量留」，代价是必须先知道 ID。所以 data link 不是一个便利功能，而是 Tempo 架构的必要补丁：**trace 发现的入口必须由已经有索引的系统提供**，日志就是最自然的那个。

## 关于 logfmt 的说明

Elasticsearch 生态看起来主要是围绕 JSON 日志构建的，但在 Grafana Labs，日志首选的格式是 [logfmt](https://brandur.org/logfmt)。为了让链接能从 Elasticsearch 字段上生效，我们需要把 logfmt 的 key/value 对提取出来，作为 Elasticsearch 字段插入。

我们用了 Filebeat 加一个[自定义 pipeline processor](https://github.com/joe-elliott/tempo-elastic-example/blob/master/pipeline.json) 来实现，不过看起来 logstash 加[第三方 processor](https://github.com/wheely/logstash-filter-logfmt) 也许是更好的路子。

按上面的配置，下面这行日志……

```
level=info msg="HTTP client success" status=200 url=http://tns-db duration=2.213011ms traceID=2bd4c457541a72fa
```

……会被解析成 Elasticsearch 里的这些字段：

*（原文此处是一张截图：Kibana / Elasticsearch 文档详情里展开的字段列表，包括 `level`、`status`、`url`、`duration`、`traceID`。）*

显然，如果你本来就用 Elasticsearch 做日志后端，那你大概早就解决了「怎么从日志里抽值、变成字段」这件事。用你现有的方案就行。

## 最后几点想法

Tempo 是一个做海量 trace 摄入的出色新工具，但它的 trace 发现依赖外部数据源。之前的文章里我们看过用 Loki 和 exemplar 的做法，同时我们也清楚 Elasticsearch 是极其常见的日志后端。

希望偏爱用 Elastic 存日志的人，能用这个[示例](https://github.com/joe-elliott/tempo-elastic-example)和本文的信息搭起自己的「日志到 trace」流程，开始发现 trace。

你可以在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-find-traces-in-tempo-with-elasticsearch-and-grafana&plcmt=in-text) 上免费使用 Tempo 的 open beta。我们新推出了免费和付费的 Grafana Cloud 套餐，覆盖各种使用场景——[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

欢迎在 [Grafana Slack](http://grafana.slack.com/) 的 #tempo 频道或 tempo-users Google group 里反馈，也告诉我们你还想看到哪些 Tempo 的 how-to 或教程。想深入了解 Tempo，别错过我们[按需回放的 ObservabilityCon 议题「Tracing made simple with Grafana」](https://grafana.com/go/observabilitycon/2020/tracing-made-simple-with-grafana/?pg=blog&plcmt=body-txt)。

---

## 总结

- **Tempo 不是「查 trace 的系统」，是「存 trace 的系统」**：它的成本优势来自不建索引，所以任何「按 service 名搜 trace」的需求都得由别的数据源满足。
- **data link 的契约只有一条：字段名叫 `traceID`**：只要日志后端能把这个值暴露成一个字段，Loki、Elasticsearch，甚至关系库都能接成 trace 入口。
- **字段抽取是真正的成本所在**：Elasticsearch 生态默认 JSON，logfmt 需要额外 pipeline；这一层没配好，链接永远不会出现。
- **这条路径有前提**：应用日志必须已经埋了 trace ID。没有 trace ID 的旧日志，再怎么配 data link 也无从跳转。
- 一句话：Tempo 把存储成本降下来了，代价是把「怎么找到第一条 trace ID」这件事交给了日志生态。

> 原文作者：Joe Elliott

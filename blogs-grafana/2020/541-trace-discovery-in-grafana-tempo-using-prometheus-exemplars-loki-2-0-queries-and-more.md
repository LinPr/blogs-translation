# 用 Prometheus exemplars 和 Loki 2.0 查询在 Grafana Tempo 中发现 trace

> 原文标题：Trace discovery in Grafana Tempo using Prometheus exemplars, Loki 2.0 queries, and more
> 原文链接：https://grafana.com/blog/trace-discovery-in-grafana-tempo-using-prometheus-exemplars-loki-2-0-queries-and-more/
> 发布日期：2020-11-10

---

## 核心要点

- Tempo 的设计前提是「不做原生搜索」：它只负责海量存 trace、落到对象存储、按 traceID 取回，所以「怎么找到 trace」必须靠 Loki 日志和 Prometheus exemplars 这类外部信号。
- Loki 2.0 的 `| logfmt` 管道把日志行解析成字段，从而能写 `{job="tns/app", level="info"} | logfmt | status >= 500 and status <= 599 and duration > 50ms`，用状态码和耗时筛出日志、再跳转到 trace，取代了 1.x 时代脆弱的正则。
- 让日志里的 traceID 可点击，只需要在 Loki 数据源里配一个 Derived Field，不需要改应用。
- exemplar 是挂在 latency histogram 样本点上的 traceID：在 Explore 里对 `histogram_quantile(.99, ...)` 的结果悬停点击即可跳到对应 trace；加上 `status_code="500"` 后，图上只剩失败请求对应的 exemplar。
- 原文成文时 Grafana 侧的 exemplar 支持预计在 7.3.x，Prometheus 侧尚未发布，示例用的是特性分支构建的镜像。

## 导读

这篇要回答的是「一个不支持搜索的 tracing 后端，怎么让用户找得到想看的 trace」。Tempo 只做存储与按 ID 取回，把「发现」（discovery）这件事交给已有的 Loki 与 Prometheus——日志里本来就有 traceID，指标点上也能挂 exemplar。读完你会拿到两条可直接照抄的查询：一条用 Loki 2.0 的 `logfmt` 按状态码与耗时筛选日志再跳 trace，一条用 PromQL 从 p99 直方图上点 exemplar 跳到具体失败的请求；同时也会知道这套玩法在当时还需要等哪些版本落地。

---

Grafana Tempo 这个[刚刚发布](https://grafana.com/blog/2020/10/27/announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system/)的分布式追踪后端，依赖与其他数据源的集成来完成 trace 发现。Tempo 的职责是存储海量 trace、把它们放进对象存储、并按 ID 取回。日志和 exemplar 让用户能比以往更快、更强地直接跳到 trace。

让我们用一个可以上手玩的 playground 来深入看几个例子！

## TNS Demo

[TNS demo](https://github.com/grafana/tns/) 是一个常用的 playground/示例应用，用来测试和演示 [Grafana](https://grafana.com/oss/grafana/)、[Loki](https://grafana.com/oss/loki/)、[Prometheus](https://grafana.com/oss/prometheus/) 与 [Tempo](https://grafana.com/oss/tempo/) 的基础功能。我们就用它来走一遍几个例子。按主 README 安装[前置条件](https://github.com/grafana/tns/#prerequisites)，然后[搭起集群](https://github.com/grafana/tns/#instructions)。之后访问 <http://localhost:8080>，点「Grafana」链接，我们就可以开始了。

## Loki 2.0

### 示例

Loki 2.0 有一些[非常棒的新查询能力](https://grafana.com/blog/2020/11/04/video-top-three-features-of-the-new-loki-2.0/)，很值得一试。这些改进本身就很强，但它们对用 Tempo 做 trace 搜索同样有巨大的意义。

在 TNS Demo 的 Grafana 里进入 Explore，选择 Loki 作为数据源。我们先从一个简单查询开始：`{job="tns/app", level="info"}`。它会返回一批这样的日志行：

```
2020-11-06T15:02:10.261121224Z stdout F level=info msg="HTTP client success" status=200 url=http://db duration=1.03636ms traceID=fb0fbe73200e474
2020-11-06T15:02:10.014657751Z stdout F level=info msg="HTTP client success" status=200 url=http://db duration=2.116557ms traceID=2c963a78f1ee0c78
2020-11-06T15:02:09.98055353Z stdout F level=info msg="HTTP client success" status=200 url=http://db duration=2.24091ms traceID=7efd169fbc41ff4a
```

接着我们就可以点击这些 trace id 直接跳到 Tempo。

但如果我们只想看失败的 trace 呢？或者只看某个延迟区间的？这在 Loki 1.x 里也能做到，但通常要写又绕又脆的正则搜索。看看在 Loki 2.0 里有多简单：

`{job="tns/app", level="info"} | logfmt | status >= 500 and status <= 599 and duration > 50ms`

`logfmt` 管道算子会解析 [formatted line](https://brandur.org/logfmt)，并允许我们按字段的值来搜索。是不是很酷！你现在可以在日志里把任意值跟 trace id 一起打出来，并用它来为你的 trace 建索引。

> 💡 **译注**：Loki 1.x 里的过滤发生在「整行文本」层面，要判断 `status=500` 只能用正则去匹配行内容，日志格式一变就失效，而且没法对 `duration` 做数值比较（`> 50ms` 这种语义用正则根本表达不出来）。`| logfmt` 的意义是把日志行当成结构化记录来解析：字段变成可比较的值，于是「状态码在 5xx 之间且耗时超过 50ms」这种条件才能被下推成真正的过滤。这也解释了为什么 Tempo 敢不做搜索——只要日志里带 traceID，Loki 的查询语言就是它的索引。

### 配置

上面所有功能在当前的 Grafana、Loki 和 Tempo 构建里都可用。唯一还值得说明的配置，是在 Loki 数据源里设置一个 [Loki Derived Field](https://grafana.com/docs/grafana/latest/datasources/loki/#derived-fields)，用来从 Trace ID 创建链接。示例里的数据源配置可以看到它。

## Exemplars

### 示例

Exemplar 相关的工作正在进行中。Grafana 侧的支持预计在 7.3.x，Prometheus 侧的支持也快了。注意这个例子用的是基于特性分支构建的自定义镜像，预计很快会进 master！

在 TNS Demo 的 Grafana 里进入 Explore，选择 prometheus-exemplars 数据源。我们试试这个查询：

`histogram_quantile(.99, sum(rate(tns_request_duration_seconds_bucket{}[1m])) by (le))`

执行后应该会显示这个直方图的 p99，以及一些 exemplar：

我们可以把鼠标悬停在任意一个点上并点击，从这条指标直接跳到一条 trace。如果我们只关心失败的请求，可以试：

`histogram_quantile(.99, sum(rate(tns_request_duration_seconds_bucket{status_code="500"}[1m])) by (le))`

现在每个 exemplar 都只对应被聚合进这条指标的请求；也就是说，它们全是失败请求。注意目前 exemplar 只为延迟直方图启用，所以你只会在 `tns_request_duration_seconds_bucket` 上看到它们。

> 💡 **译注**：exemplar 是「样本的样本」——每个 histogram bucket 里除了累计计数，还额外记一个示例的 label 组合和它对应的 traceID。它之所以必需，是因为聚合本身会销毁身份：p99 告诉你「慢」，但慢的那条请求叫什么、traceID 是多少，在你把 `by (le)` 打上去的那一刻就没了。exemplar 把这条线索留在了时间序列里，于是「指标发现异常 → 点一下 → 看具体那条 trace」可以在同一个 Explore 面板里完成。也正因为它是挂在 histogram 上的，原文才强调当前只有延迟直方图有。

### 配置

Exemplar 确实需要一些尚未发布的功能。注意 Prometheus 和 Grafana 的镜像并非来自 master。此外，还存在下面这份 exemplar 关联配置：

不过也别太担心这一点！示例已经帮你把这些都配好了！这些功能很快会出现在这些开源应用中。

## Trace 发现

不知怎么的，尽管 Tempo 并不支持原生搜索，trace 发现却比以往更强大、更容易了！用日志为你关心的字段和值打造一个完美贴合的、指向 trace 的索引；在排查现场用 exemplar 即席点击，一步跳到与当前问题直接相关的 trace。

{{< figure src="/images/posts/grafana/541-trace-discovery-in-grafana-tempo-using-prometheus-exemplars-loki-2-0-queries-and-more/01-discovery-paths.svg" caption="Tempo 的两条 trace 发现路径：Loki 日志与 Prometheus exemplar 各自把 traceID 送到用户眼前，Tempo 只负责按 ID 从对象存储取回整条链路。" >}}

如果这些想法让你兴奋，来 [Grafana 公共 Slack](http://grafana.slack.com/) 的 #tempo 频道找我们，或者到[仓库](https://github.com/grafana/tempo)上告诉我们你的想法！想更深入，可以点播我们在 [ObservabilityCon 上的 session「Tracing made simple with Grafana」](https://grafana.com/go/observabilitycon/2020/tracing-made-simple-with-grafana/)。

你可以在 [Grafana Cloud](https://grafana.com/products/cloud/) 上免费获取 Tempo 的 open-beta 访问权限。我们有新的免费和付费 Grafana Cloud 套餐来适配各种场景——[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

## 总结

- **Tempo 的能力边界要认清**：它不做索引、不支持按属性搜索，只按 traceID 取回。所有「怎么找到那条 trace」的体验都由 Loki 和 Prometheus 承担，这不是缺陷而是架构取舍——存储成本与写入吞吐换掉了查询自由度。
- **日志字段化是 trace 发现的前提**：应用必须把 traceID 打进日志，Loki 2.0 的 `logfmt` 才能把 `status`、`duration` 变成可比较的字段。日志格式不规范，这条路就走不通。
- **exemplar 解决的是「聚合之后身份丢失」**：它把 traceID 挂在 histogram bucket 上，让 p99 这种聚合视图重新拥有下钻能力；代价是采样，不是每条请求都有。
- **原文落笔时部分能力尚未发布**：Grafana 侧预计 7.3.x、Prometheus 侧「快了」，示例跑在特性分支镜像上。照抄配置前先确认版本。
- 一句话：Tempo 把「搜索」外包给其他信号，换来的是可线性扩展的廉价存储；代价是你得先把可搜索性设计进日志和指标里。

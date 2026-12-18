# 如何可视化 k6 测试结果：挑选合适指标的实用指南

> 原文标题：How to visualize k6 results: guidelines for choosing the right metrics
> 原文链接：https://grafana.com/blog/how-to-visualize-load-testing-results/
> 发布日期：2023-04-12

---

## 核心要点

- k6 默认就会产出大量指标，指标越多越容易找到并关联性能劣化，但也越容易被淹没——可视化是唯一能同时容纳「多」和「可读」的手段
- 不知道该看什么时，先用 RED 方法的三件套：`http_reqs`（请求量）、`http_req_failed`（错误率）、`http_req_duration`（请求耗时），对应流量、可用性、延迟
- 健康的性能曲线长得「平」：吞吐上涨时错误率应保持水平线；一旦系统在某个负载点后陡降，那个拐点就是所谓 knee
- k6 的输出分两档：`--out` 输出的细粒度结果（CSV/JSON/Prometheus remote-write/StatsD/xk6-dashboard）可以看趋势，`handleSummary()` 的终态汇总只能看全貌
- `--out` 参数可叠加多个输出，例如同时写 JSON 文件并推到 InfluxDB，一条命令喂给多个后端
- 官方图表齐全的现成后端有 4 个：Amazon Timestream、InfluxDB、Prometheus remote-write、TimescaleDB，配套 Grafana 面板开箱可用

## 导读

k6 跑完一轮压测能吐出成千上万条时序指标，问题不在于有没有数据，而在于从哪条线开始看。这篇文章把「可视化」拆成两条决策：先决定看哪些指标（RED 三件套 + 自定义 check/metric），再决定数据从 k6 流到哪里（本地 CSV/JSON、实时 Prometheus remote-write、StatsD 系后端，或 `xk6-dashboard` 的本地网页）。文中给出了每种输出的确切换命令与适用场景，并说明终态汇总为什么无法回答「随时间怎么变」。读完可以按自己的工具链挑一条最短路径，而不必把 k6 的十几种输出全试一遍。

---

一次 k6 测试可以产生大量指标。指标越多，可供分析的数据越多，发现并关联性能劣化的机会也越多。但数据一多，也很容易让人不知所措。

当测试指标的量很大时，可视化是性能测试分析中最有价值的工具之一。幸运的是，Grafana k6 除了能输出大量指标，还支持多种输出格式。这些输出可以成为不同存储后端与可视化工具的输入。

k6 允许你以最贴合测试目标与工作环境的方式来呈现数据。最省事的一档，是把测试结束时的结果变成一张图形概览，或者用电子表格打开 CSV 输出。再往上，你可以用某种结构化格式（例如 Prometheus remote-write）流式输出结果，并在某个前端工具（例如 Grafana）里可视化这条流。k6 还是可扩展的：如果内置输出都不合用，你可以自己开发一个输出扩展。

可视化 k6 测试结果的方式有很多。

## 可视化性能测试结果的指导原则

如果你是可视化或性能测试（包括其子集，例如 [负载测试](https://grafana.com/load-testing/) 或合成监控）的新手，本节会说明哪些是关键指标，并就「系统性能在图上长什么样」给出一些通用建议。

### 值得可视化的关键指标

往下读之前，先问自己：这次测试的目标是什么？每个指标提供的是性能的一个不同侧面，所以最适合你分析的指标取决于你的目标。

不过，如果你不确定该聚焦哪些指标，一个好的起点是衡量请求、错误和耗时的指标（也就是 [RED 方法](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/) 的三个判据）。

- `http_reqs`，衡量请求量
- `http_req_failed`，衡量错误率
- `req_duration,`，衡量耗时

> 注：换一套术语，这些指标分别衡量流量（以请求数计）、可用性（以错误率计）和延迟（以请求耗时计）。SRE 可能会认出它们是[四个黄金信号](https://sre.google/sre-book/monitoring-distributed-systems/#xref_monitoring_golden-signals)中的三个。

除了这些内置指标，你多半还想可视化自己的 checks 和自定义指标。如果测试结果里没有这些内容，就该想想它们对你的脚本是否必要。

> 💡 **译注**：这里原文把耗时指标写成了 `req_duration`，k6 实际的指标名是 `http_req_duration`（单位是毫秒），`http_req_waiting`、`http_req_connecting` 等是它的子项。之所以强调「选指标」，是因为这三个指标构成一个闭环判据：只有吞吐上去了、错误率没动、耗时没崩，才能说「系统扛住了」。缺任何一个，你都可能把「系统已经把请求大量拒掉、所以延迟看起来很好」误读成性能良好。

### 健康的性能通常看起来「很平」

健康的性能总体上是稳定的。在图表上，稳定表现为一条水平直线。

一种常见的对比，是把吞吐量与请求耗时或错误率画在一起。举例来说，如果系统在负载上升时仍保持可用，那么即使每秒请求数（RPS）在增长，错误率也应保持水平趋势。反之，如果系统在负载下失去可用性，错误率就会随 RPS 一起上升。

系统往往在某个负载点之前保持可用性与延迟稳定，之后急剧劣化。这种劣化在图上表现为陡然向上的趋势。在一些性能测试文献里，这个模式被称为 *knee*（拐点）。

## 可视化测试结束时的汇总

在讨论如何可视化细粒度结果之前，先注意 k6 也会在测试结束时给出聚合统计。借助 `handleSummary()` 函数，你可以[自定义这份汇总](https://grafana.com/docs/k6/latest/results-output/end-of-test/custom-summary/)。

如果你只需要一个粗略的性能概览，可以用 `handleSummary` 生成图形化结果概览。例如社区项目 [k6-reporter](https://github.com/benc-uk/k6-reporter) 会在测试结束时生成一份 HTML 报告。

不过，终态汇总对深入分析用处有限。它把整个测试期间的数据聚合在一起，因此无法说明指标随时间的趋势。要做趋势分析，你需要细粒度输出。

## 细粒度输出格式与可视化

在测试的每一个时间点上，k6 都会发出带取值和时间戳的指标。k6 可以把这些输出组织成多种格式，既可以流式发送给某个服务，也可以写入文件，或两者并行。

于是，你可以挑选契合自己工作流的结构与前端。例如下图的通用工作流：

1. k6 以某种格式输出指标，并把指标发送给能接收该格式的 agent。
2. 该 agent 把指标转发出去，存进数据库。
3. 前端查询数据库并可视化输出。

![k6 结果落地的通用三段式：k6 只负责按某种格式吐出指标，中间的 agent 承担协议转换与转发，最后由时序库存储、前端查询。换后端时通常只需改 agent 与输出格式这一环。](/images/posts/grafana/1159-how-to-visualize-load-testing-results/01-output-pipeline.svg)

## 语法

把 k6 的输出与目的地作为 `k6 run` 命令 `--out` 参数的实参来设置。实参形式是 `<key>=<value>`，其中 key 是某种输出类型，value 是文件路径或远程目的地。一个脚本里可以传多个输出。

例如，下面的命令既把结果以 JSON 输出写入 `test.json`，又以 InfluxDB 的格式发送到 `localhost` 的某个端口。

```
k6 run script.js \
--out json=test.json \
--out influxdb=http://localhost:8086/k6
```

## 本地文件

CSV 和 JSON 是兼容工具面最广的两种输出。很多库和工具都能从 JSON、CSV 里取数绘图，因此把这两种输出变成你想要的可视化，自由度很大。

### CSV

要把 k6 结果输出为 CSV，用 CSV 作为参数 key，文件路径作为参数 value：

```
k6 run --out CSV=file.csv script.js
```

把 CSV 文件可视化的选项极多：电子表格、Tableau，或者任意数量的开源可视化工具都行，GNUplot 只是其中一例。

CSV 输出的结构参见文档中的 [CSV output](https://grafana.com/docs/k6/latest/results-output/real-time/csv/)。

### JSON

要把 k6 结果输出为 JSON，用 JSON 作为参数 key，文件路径作为参数 value：

```
k6 run --out json=file.json script.js
```

和 CSV 一样，把 JSON 文件可视化的选项很多。例如 [ChartJS](https://www.chartjs.org/) 是一个流行的 JavaScript 可视化库；或者，如果你的主力语言是 Python，[pandas](https://pandas.pydata.org/) 是另一个热门选择。

JSON 输出的结构参见文档中的 [JSON output](https://grafana.com/docs/k6/latest/results-output/real-time/json/)。

## 用 xk6-dashboard 实现的服务端推送

第一种可视化方案，我们要重点提一个很棒的社区项目 `xk6-dashboard`。这个 dashboard 会跑一个本地 Web 服务器，在测试运行过程中实时可视化指标。

用法和其他扩展一样：

1. 下载 xk6：

   go install [go.k6.io/xk6/cmd/xk6@latest](http://go.k6.io/xk6/cmd/xk6@latest)
2. 构建二进制：

   xk6 build --with [github.com/szkiba/xk6-dashboard@latest](http://github.com/szkiba/xk6-dashboard@latest)
3. 用这个自定义二进制跑测试，把 dashboard 作为 `--out` 的实参。

   ./k6 run --out dashboard script.js
4. 在本地浏览器访问 dashboard，边跑边看结果。默认地址是 `http://127.0.0.1:5665/`

最新的操作说明见 [`xk6-dashboard` 仓库](https://github.com/szkiba/xk6-dashboard)。如果你想自己做可视化工具，`xk6-dashboard` 的源码可以作为参考。

## 通用输出

k6 也能以多种输出结构近乎实时地发送指标。这样你既可以边跑边监控测试，也可以先把结果存起来，等到方便的时候再可视化。

### PrometheusRW

k6 内置支持以 Prometheus remote-write 协议输出结果。这就打开了[远程端点与存储的众多选项](https://prometheus.io/docs/operating/integrations/#remote-endpoints-and-storage)。

可视化方面，一个选择是用 Grafana——Grafana Cloud 或自建实例都行。

关于以 remote-write 发送指标并可视化的详细步骤，参见 k6 文档中关于 [Prometheus remote-write](https://grafana.com/docs/k6/latest/results-output/real-time/prometheus-remote-write/) 的内容。

### StatsD

k6 也可以充当 [statsD](https://github.com/statsd/statsd) daemon 的客户端。k6 提供了使用 statsD 输出把指标发往多种服务的操作文档，包括：

#### [Datadog](https://grafana.com/docs/k6/latest/results-output/real-time/datadog/)

#### [Amazon CloudWatch](https://grafana.com/docs/k6/latest/results-output/real-time/amazon-cloudwatch/)

#### [New Relic](https://grafana.com/docs/k6/latest/results-output/real-time/new-relic/)

#### [Netdata](https://grafana.com/docs/k6/latest/results-output/real-time/netdata/)

statsD 专属选项参见 k6 文档中的 [StatsD](https://grafana.com/docs/k6/latest/results-output/real-time/statsd/)。

### 其他面向特定工具的输出

k6 也有若干输出或输出扩展，可以把结果发往特定的 agent 或数据库。可选的有以下几类：

- [Apache Kafka](https://grafana.com/docs/k6/latest/results-output/real-time/apache-kafka/)
- [Dynatrace](https://grafana.com/docs/k6/latest/results-output/real-time/dynatrace/)
- [Elasticsearch](https://grafana.com/docs/k6/latest/results-output/real-time/elasticsearch/)
- [InfluxDB](https://grafana.com/docs/k6/latest/results-output/real-time/influxdb/)
- [TimescaleDB](https://grafana.com/docs/k6/latest/results-output/real-time/timescaledb/)

## Grafana 面板

除了 Prometheus remote-write，k6 还能输出其他可在 Grafana 中查询的结果。用 Grafana，你可以建面板按自己的想法可视化结果，再从任意后端查询数据。

已经有大量[社区构建的面板](https://grafana.com/grafana/dashboards/?search=k6)可用。此外，下列输出自带面向其存储的 [Grafana 面板](https://grafana.com/docs/k6/latest/results-output/grafana-dashboards/)：

- [Amazon Timestream](https://github.com/leonyork/xk6-output-timestream)
- [InfluxDB](https://github.com/grafana/xk6-output-influxdb)
- [Prometheus remote-write](https://github.com/grafana/xk6-output-prometheus-remote)
- [TimescaleDB](https://grafana.com/docs/k6/latest/results-output/real-time/timescaledb/)

## Grafana Cloud k6：托管式性能测试方案

市面上有大量[负载测试工具](https://grafana.com/load-testing/load-testing-tools/)和其他可用于跟踪性能的产品。当然，我们必须提一下随 Grafana Cloud 一起提供的自家托管服务。用 Grafana Cloud k6 应用，你可以在自己的电脑上跑 k6 脚本，然后在 Grafana Cloud 实例里把结果和所有其他数据放在一起可视化。

除了灵活，Grafana Cloud k6 还为关键指标提供了默认视图。更进一步，你可以把这些结果和其他面板组合起来，这意味着你可以[把测试结果与其他可观测性数据关联分析](https://grafana.com/docs/grafana-cloud/k6/analyze-results/correlate-results-in-grafana/)。

想了解更多，请阅读 [Grafana Cloud k6](https://grafana.com/docs/grafana-cloud/k6/) 的文档。

## 一次测试，多种输出

k6 是可扩展的，你可以用多种格式投递指标。有了这些结果存储，你可以自己开发可视化，也可以直接使用现成的可视化工具。如果找不到需要的输出，你还可以[自己写一个输出扩展](https://grafana.com/docs/k6/latest/extensions/create/output-extensions/)。

## 延伸阅读

- [结果输出文档](https://grafana.com/docs/k6/latest/results-output/)
- [k6 指标](https://grafana.com/docs/k6/latest/using-k6/metrics/)
- [k6 扩展](https://grafana.com/docs/k6/latest/extensions/)

---

## 总结

- **先定目标，再定指标。** 指标本身没有优劣，只有「对不对得上这次测试想验证的假设」。拿不准就用 RED 三件套 `http_reqs` / `http_req_failed` / `http_req_duration` 起步，它对应流量、可用性、延迟三个正交维度。
- **终态汇总与细粒度输出解决的是两类问题。** `handleSummary()` 只回答「整体怎样」，因为它把整个测试期压成了一组数；要回答「什么时候变坏的」，必须走细粒度 `--out`。
- **`--out` 可以叠加。** 一条 `k6 run` 同时写文件、推 remote-write、开 dashboard 完全可行，代价只是多一份 I/O 与网络开销。
- **看曲线形状比看绝对值更快定位问题。** 水平线代表健康；随 RPS 抬升的错误率代表容量耗尽；斜率突变的 knee 就是扩容或优化应该瞄准的位置。
- **别忽视 check 与自定义指标。** 内置指标只能说明 HTTP 层面发生了什么，业务语义（例如「下单成功」）必须自己埋 `check` 或 `Trend`/`Counter`，否则压测通过了也说明不了业务可用。
- 一句话：k6 不缺数据，缺的是你事先想清楚「这条曲线变坏时我该做什么」。

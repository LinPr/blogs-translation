# Grafana Agent 0.29.0 发布：新增 OpenTelemetry 组件

> 原文标题：Grafana Agent 0.29.0 release: New OpenTelemetry components
> 原文链接：https://grafana.com/blog/grafana-agent-0-29-0-release-new-opentelemetry-components/
> 发布日期：2022-11-10

---

## 核心要点

- Grafana Agent **v0.29.0** 引入 **11 个新的 Flow 组件**，全部围绕 OpenTelemetry（OTel）构建，覆盖 traces / metrics / logs 三种信号。
- 收发链路成型：`otelcol.receiver.otlp` 接收信号，经 `otelcol.exporter.otlp` 或 `otelcol.exporter.otlphttp` 发往兼容端点。
- 关键新能力是**格式互转**：`otelcol.receiver.otlp` 收到的 OTel 指标可由 `otelcol.exporter.prometheus` 转成 Prometheus 格式，再走 `prometheus.remote_write` 写入。
- 转换后即可复用 Prometheus 的 relabel 规则与整个生态，OTel 数据不必为了用 Prometheus 特性而重新埋点。
- 官方明确 Grafana Agent 的未来是 Flow：**v0.30.0 起 Flow 从 experimental 进入 beta**。
- 组件开发成本被压低——新组件只需声明输入与输出，组件的生命周期与数据搬运由 Flow 子系统负责。

## 导读

Grafana Agent 在 2022 年 9 月推出 Flow（基于组件的动态配置运行时），两个月后这批 OTel 组件是它第一次大规模兑现「大帐篷（big tent）」的承诺：不管信号来自 OTel SDK 还是 Prometheus 生态，Agent 都能收、能转、能发。这篇发布公告的技术含量集中在两点——一是 `otelcol.*` 这组组件把 OTel Collector 的 receiver / exporter 模型搬进了 Flow 的配置语言，二是 `otelcol.exporter.prometheus` 让 OTel 指标落进 Prometheus 体系时可以继续享用 relabel 等既有能力。如果你正在纠结「该用 OTel 原生后端还是 Prometheus 兼容后端」，这篇给的是一个折中路径：两个都要，由 Agent 转换。

---

今天，Grafana Agent 团队很高兴宣布 Grafana Agent [v0.29.0](https://github.com/grafana/agent/releases/tag/v0.29.0) 发布。今年 9 月，我们[介绍](https://grafana.com/blog/2022/09/29/introducing-programmable-pipelines-with-grafana-agent-flow/?pg=grafana-agent-0-29-0-release-new-opentelemetry-components&plcmt=in-text)了一种更轻松地运行与配置 Grafana Agent 的新方式——[Grafana Agent Flow](https://grafana.com/docs/agent/latest/flow/?pg=grafana-agent-0-29-0-release-new-opentelemetry-components&plcmt=in-text)，这是我们基于组件构建的新动态配置运行时。

在 Flow 之中，我们也践行 Grafana Labs 的大帐篷（big tent）理念，在 Agent v0.29.0 中为 traces、metrics 与 logs 引入了 [OpenTelemetry（OTel）Collector](https://opentelemetry.io/docs/collector/) 组件与转换器。

## 用 Flow 与 OpenTelemetry 规模化落地大帐篷战略

怀着[大帐篷](https://grafana.com/blog/2022/11/01/watch-grafana-labs-ceo-co-founder-raj-dutt-discuss-why-companies-need-observability/?pg=grafana-agent-0-29-0-release-new-opentelemetry-components&plcmt=in-text)理念，我们的底层目标是让 Grafana Agent 成为处理来自各种来源与远端端点的遥测信号的最佳工具。过去，要给 Grafana Agent 增加新的 exporter 与 receiver，需要深入理解它的代码库才能开发和测试该功能。有了这个新版本，我们可以展示「新增组件、在格式之间互转」有多容易。Flow 与 OpenTelemetry 组件让我们以前所未有的速度与规模去迭代、打磨并采纳这种大帐篷思维。本次发布包含 11 个新的 Flow 组件，全部围绕 OTel 构建。

Flow 组件让开发者能以很低的摩擦为信号做转换、导出与接收。想创建新组件的开发者可以拿一个现有组件当模板，只需定义该组件接收什么数据、导出什么数据。把数据搬进搬出组件、何时实例化、何时更新，都由组件子系统处理。这套机制在此前的[《Introducing programmable pipelines with Grafana Agent Flow》](https://grafana.com/blog/2022/09/29/introducing-programmable-pipelines-with-grafana-agent-flow/?pg=grafana-agent-0-29-0-release-new-opentelemetry-components&plcmt=in-text)中已经介绍过。

## Grafana Agent Flow 中新的 OpenTelemetry 组件

新的 OTel 组件可以接收 traces、logs 与 metrics。这些信号可以通过 `otelcol.receiver.otlp` 接收，然后经由 `otelcol.exporter.otlp` 或 `otelcol.exporter.otlphttp` 发送到兼容端点。

![Flow 中的 OTLP 收发链路：receiver 的输出接到 exporter 的输入，中间不落地，三种信号共用同一条 OTLP 通道。](/images/posts/grafana/1052-grafana-agent-0-29-0-release-new-opentelemetry-components/01-otlp-pipeline.svg)

```
otelcol.receiver.otlp "otel" {
    output {
           metrics = [otelcol.exporter.otlp.default.input]
    }
}

otelcol.exporter.otlp "default" {
  client {
    endpoint = env("OTLP_ENDPOINT")
  }
}
```

## OTel 指标转换为 Prometheus 指标

Flow 带来的一个重要新特性是能在格式之间转换信号，这样你就可以为自己的需求选用最合适的工具。

借助 [otelcol.receiver.otlp](https://grafana.com/docs/agent/next/flow/reference/components/otelcol.receiver.otlp/?pg=grafana-agent-0-29-0-release-new-opentelemetry-components&plcmt=in-text)，Grafana Agent 可以接收指标，并用 [otelcol.exporter.prometheus](https://grafana.com/docs/agent/next/flow/reference/components/otelcol.exporter.prometheus/?pg=grafana-agent-0-29-0-release-new-opentelemetry-components&plcmt=in-text) 完成转换。下面的流程说明了这一过程。

![OTel 指标到 Prometheus 指标的转换路径：exporter 负责格式转换，remote_write 负责写入，转换后即可套用 Prometheus 的 relabel 规则。](/images/posts/grafana/1052-grafana-agent-0-29-0-release-new-opentelemetry-components/02-otel-to-prom.svg)

下面的 Flow 配置展示了这个新特性。

```
otelcol.receiver.prometheus "otel" {
    output {
           metrics = [otelcol.exporter.prometheus.default.input]
    }
}
otelcol.exporter.prometheus "default" {
    forward_to = [prometheus.remote_write.default]
}

prometheus.remote_write "default" {
    endpoint {
            url = "http://localhost:9009/api/prom/push"
    }
}
```

在这个例子中，Grafana Agent 创建了一个用于指标的 OTel receiver，把 OTel 的指标序列转换成 Prometheus 格式，然后把这些指标发往 remote\_write。这种方式的威力在于，它让你能对来自 OTel 的指标使用 [Prometheus relabel 规则](https://grafana.com/blog/2022/03/21/how-relabeling-in-prometheus-works/?pg=grafana-agent-0-29-0-release-new-opentelemetry-components&plcmt=in-text)以及任何其它 Prometheus 特性。这个联合体把 Prometheus 与 OTel 久经考验的代码结合起来，无论指标源自何处。

> 💡 **译注**：注意示例配置里的 receiver 标签是 `otelcol.receiver.prometheus`，而上一段正文举的例子是 `otelcol.receiver.otlp`——两者都能产出 OTel 指标，只是入口不同：前者从 Prometheus 抓取源取数，后者接收 OTLP 推送。原文这段代码与叙述并不严格对应，配置按原文照录，实际使用时按你的数据入口选对应 receiver 即可。另外值得知道的是，这个转换是有损的：OTel 的指标模型带 Resource、属性、exponential histogram 等概念，与 Prometheus 的「label set + 时间序列」并不一一对应，属性通常会被摊平成 label，高基数风险也随之转移过来，所以能转不等于该无脑转。

## Grafana Agent 的未来

我们相信 Grafana Agent 的未来是 Flow，并且很高兴地宣布：在 v0.30.0 中，Flow 将从 experimental 迁移到 beta。

大帐篷范式加上 Grafana Agent Flow 组件，使 Grafana Agent 能够成为你可观测性数据的代理与转换器。你不必为了写入一个新端点去改动现有应用，只要把 Grafana Agent 作为中间层加进去，就能透明地转换数据。

当前这些组件只是开始。我们需要社区的帮助。请告诉我们你想看到什么、哪些功能是必需的。我们鼓励任何有兴趣增加更多功能的人提交新组件，或在我们[Grafana Agent 的 GitHub board](https://github.com/grafana/agent/issues)上创建 issue。我们也非常欢迎你来 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=grafana-agent-0-29-0-release-new-opentelemetry-components&plcmt=in-text) 的 #agent 频道，或参加我们 11 月 23 日的[社区电话会议](https://docs.google.com/document/d/1TqaZD1JPfNadZ4V81OCBPCG_TksDYGlNlGdMnTWUSpo/edit)。

---

## 总结

- **这批组件的意义在「可组合」，不在数量。** 11 个 OTel 组件让 Flow 第一次能原生收发 OTLP，并且把 receiver 与 exporter 解耦成可自由拼接的节点。
- **格式转换是真正的卖点。** OTel 指标转成 Prometheus 格式后，relabel、remote_write 以及围绕 Prometheus 建的告警与查询全部可用，迁移不必二选一。
- **转换不是无损的。** Resource 与属性会映射为 label，维度膨胀与高基数风险会跟着搬过去，上线前要评估 label 规模。
- **Flow 的状态在变。** v0.29.0 时 Flow 仍是 experimental，v0.30.0 进入 beta——生产环境采用前请确认你用的版本处于哪个阶段。
- **适用于「不想改应用」的场景。** 把 Agent 当中间层，可以在应用与后端之间透明换协议、换端点、换格式，代价是多一跳部署与运维。

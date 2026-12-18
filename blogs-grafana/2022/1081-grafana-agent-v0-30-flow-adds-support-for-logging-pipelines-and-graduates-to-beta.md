# Grafana Agent v0.30：Flow 支持日志流水线，并晋级 Beta

> 原文标题：Grafana Agent v0.30: Flow adds support for logging pipelines and graduates to beta
> 原文链接：https://grafana.com/blog/grafana-agent-v0-30-flow-adds-support-for-logging-pipelines-and-graduates-to-beta/
> 发布日期：2022-12-21

---

## 核心要点

- Grafana Agent v0.30 为 Flow 模式补齐日志能力：`discovery.file` 发现文件、`loki.source.file` 采集、`loki.relabel` / `loki.process` 变换、`loki.write` 写出，四类组件覆盖从磁盘到 Loki 的完整链路。
- Flow 模式从 Experimental **晋级 Beta**：用 `AGENT_MODE=flow` 启用，默认仍是 static；`EXPERIMENTAL_ENABLE_FLOW` 环境变量被标记为废弃，将在 **v0.32** 移除。
- 加上 logs 之后，Flow 已能处理 static 模式支持的全部遥测信号（metrics、traces、logs），离功能对等只剩组件覆盖度与性能稳定性的差距。
- 该版本同时带来 Grafana Agent Operator 增强、integrations 的 bug 修复，以及对 Prometheus **native histograms**（原生直方图）的支持。
- 官方路线图已明确下一步：增加 Loki 日志与 OpenTelemetry logs 之间互相转换的组件。

## 导读

Grafana Agent 的 Flow 模式把遥测管道从「写 YAML 配置块」变成「声明式组件 + 引用连接」：每个组件有输入输出，`forward_to` 决定数据往哪流。v0.30 是这套模型补上第三种信号的关键版本——此前只有 metrics 和 traces，日志缺席。这篇文章除了列出新增的四类 Loki 组件并给出一段可直接跑的配置，还宣布了 Flow 晋级 Beta 与对应的启用方式变更（旧的实验性开关即将被移除）。如果你正在评估「用 static 模式还是 Flow 模式」，这个版本是可以开始动手的时间点。

---

[Grafana Agent v0.30](https://github.com/grafana/agent/releases/tag/v0.30.0) 来了！

过去几个 Grafana Agent 版本对我们来说都相当激动人心。我们推出了 [Agent Flow](https://grafana.com/blog/2022/09/29/introducing-programmable-pipelines-with-grafana-agent-flow/)，作为一种配置、运行和调试遥测管道的新方式。我们还宣布了 [OpenTelemetry Collector 组件](https://grafana.com/blog/2022/11/09/grafana-agent-0.29.0-release-new-opentelemetry-components/)，以扩展我们的 [Big Tent](https://grafana.com/blog/2022/11/01/watch-grafana-labs-ceo-co-founder-raj-dutt-discuss-why-companies-need-observability/) 理念，让用户能在 Prometheus 与 OTel 两个生态之间无缝切换。

最新的这个版本延续了这股势头：引入用于构建日志流水线的 Loki 组件，并宣布 Flow 模式进入 Beta！

这个版本还包含 Grafana Agent Operator 的增强、integrations 的 bug 修复，以及对一个令人兴奋的 Prometheus 新特性的支持——[native histograms](https://promcon.io/2022-munich/talks/native-histograms-in-prometheus/)。想更详细地了解 v0.30 的功能与更新，请看我们的 [release notes](https://github.com/grafana/agent/releases/tag/v0.30.0)。

## Loki 组件

在 Agent Flow 支持了 metrics 和 traces 之后，该轮到 logs 登场了。v0.30 引入了一组新组件来支持日志流水线。这让 Flow 离「与 static Agent 功能对等」更近一步，也能处理 static Agent 模式所支持的全部遥测信号。

Agent Flow 的 `discovery.file` 组件可以让你把磁盘上的日志文件暴露为 target，再喂给 `loki.source.file` 组件去 tail。

你可以用 `loki.relabel` 或 `loki.process` 来变换日志条目及其标签，而把条目发送到 Loki 实例则由 `loki.write` 负责。

下面这条 Flow 流水线用 glob 模式发现磁盘上的文件、读取它们，并发送到本地 Loki 实例：

```hcl
discovery.file "varlog" {
    path_targets = [
        {__path__ = "/var/log/nginx/**", srv = "nginx"},
        {__path__ = "/var/log/httpd/*.log", srv = "https"},
        {__path__ = "/var/log/mysql/mysql_error.log", srv = "mysql"},
    ]
}

loki.source.file "httpd" {
    targets    = discovery.file.varlog.targets
    forward_to = [loki.write.onprem.receiver]
}

loki.write "onprem" {
    endpoint {
        url = "http://loki:3100"
    }
}
```

下图是这段配置对应的数据流：

![组件通过引用串联：discovery.file 输出 targets，loki.source.file 读取后交给 loki.write 的 receiver；变换环节（loki.relabel / loki.process）插在这条链路的中间。](/images/posts/grafana/1081-grafana-agent-v0-30-flow-adds-support-for-logging-pipelines-and-graduates-to-beta/01-logging-pipeline.svg)

我们已经计划增加用于在 Loki 日志与 OpenTelemetry logs 之间互相转换的组件，敬请期待后续消息。

## Flow 现在是 Beta

v0.30 还把 Flow 模式从 Experimental 晋级到了 Beta！

要使用 Flow，把 `AGENT_MODE` 环境变量设为 `flow`。Agent 的模式默认仍然是 static。`EXPERIMENTAL_ENABLE_FLOW` 环境变量已被标记为废弃，并将在 v0.32 中移除。

> 💡 **译注**：为什么「晋级 Beta」值得单独写一节？因为 Flow 的启用方式变了，而这类变更最容易在升级时静默出问题：v0.30 之前靠 `EXPERIMENTAL_ENABLE_FLOW` 打开 Flow，之后应改用 `AGENT_MODE=flow`。如果你只在旧变量上做文章，到 v0.32 该变量被移除时，Agent 会安静地回落到 static 模式——配置文件里的 `loki.*` 组件根本不会被加载，日志却还在以别的方式或者在别的地方消失。

我们会继续迭代现有的组件集，同时引入新组件，以达到与 static 模式和 OTel Collector 的完全功能对等，并改善性能与稳定性。

我们一直很感激社区的意见和帮助。请告诉我们 Flow 用起来怎么样、你希望接下来看到哪些功能。有任何问题也欢迎发到我们的[专门的 GitHub discussion](https://github.com/grafana/agent/discussions/1969)、Grafana Labs 社区 Slack，或者直接提到 [Agent 仓库](https://github.com/grafana/agent)。我们期待听到你的反馈！

---

## 总结

- **Flow 补齐了第三种信号**：`discovery.file` → `loki.source.file` → `loki.process` / `loki.relabel` → `loki.write` 这条链让日志和 metrics、traces 用同一套「组件 + 引用」模型表达，不必再维护两套配置范式。
- **启用方式必须同步升级**：`AGENT_MODE=flow` 是唯一入口，`EXPERIMENTAL_ENABLE_FLOW` 已废弃且将在 v0.32 移除；只改一半会得到「配置没生效但不报错」的结果。
- **Beta 的含义是接口趋稳而非功能齐全**：官方仍在补组件覆盖率（与 static 模式、OTel Collector 对齐）并优化性能，因此生产上应把「组件是否已存在」当作选型前置检查，而不是假设 Flow 能等价替代 static。
- **日志管道的表达力来自 `forward_to`**：组件的输出是「receiver」，由下游显式引用，这让分支（一份日志同时写本地 Loki 和云端）和中间变换都变成配置层面的组合，不需要额外的路由语法。
- **下一步是 Loki 与 OTel logs 的双向转换组件**：一旦落地，同一条日志管道就能在两个生态间迁移，这也是 Big Tent 理念在日志信号上的具体兑现。

# Grafana Agent v0.33 发布：可复用流水线、监控 Kubernetes Pod 等

> 原文标题：Grafana Agent v0.33 release: reusable pipelines, monitoring Kubernetes pods, and more
> 原文链接：https://grafana.com/blog/grafana-agent-v0-33-release-reusable-pipelines-monitoring-kubernetes-pods-and-more/
> 发布日期：2023-05-04

---


## 核心要点

- 最重要的变化是：由于 Go 编译器问题，在可预见的未来将不再支持 32 位 ARM 构建
- 一旦 Go 编译器问题解决且 32 位 ARM 构建稳定，我们会考虑恢复支持
- 最后，实验性的 Dynamic Configuration 功能将在即将发布的 v0.34 中移除
- discovery.ec2
- otelcol.auth.oauth2 为基于 HTTP 与 gRPC 的 OpenTelemetry exporter 执行 OAuth 2.0 认证

## 导读

[Grafana Agent v0.33](https://github.com/grafana/agent/releases/tag/v0.33.0) 来了！（全文分 4 个小节展开。）

---

这个新版本包含很多令人兴奋的特性，比如用 Flow Module 配置 Grafana Agent 的强大方式，以及用 Operator Flow 组件监控集群中的 Kubernetes Pod。我们还新增了大量 Flow 组件，让 Flow 生态更加壮大！

> 💡 **译注**：Grafana Agent 是 Grafana 的采集器，有两种配置模式：静态模式（static）与 Flow 模式。Flow 模式基于 River 配置语言，以「组件 + 引用」的方式描述流水线——组件声明输入与输出，通过表达式引用彼此，形成有向图。这套组件模型后来演进为 Grafana Alloy。

## Flow Module：如何构建可复用流水线

[Module](https://grafana.com/docs/agent/latest/flow/concepts/modules/?pg=blog&plcmt=body-txt)是一种创建 Grafana Agent Flow 配置的新方式，配置本身可以被当作组件加载。Module 也是为配置设定参数、构建可复用流水线的好方法。

我们来看一个用 [module.file](https://grafana.com/docs/agent/latest/flow/reference/components/module.file/?pg=blog&plcmt=body-txt) 模块加载器创建 Module 的例子。在这个例子中，我们把凭证从父配置传给一个 Module，该 Module 加载了一个 [prometheus.remote_write](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.remote_write/?pg=blog&plcmt=body-txt) 组件。`prometheus.remote_write` 组件的导出会暴露给父配置，从而允许父配置把指标传给它。

父配置：

```hcl
module.file "metrics" {
    filename = "/path/to/prometheus_remote_write_module.river"

    arguments {
     username = env("PROMETHEUS_USERNAME")
     password = env("PROMETHEUS_PASSWORD")
    }
}

prometheus.exporter.unix { }

prometheus.scrape "local_agent" {
    targets         = prometheus.exporter.unix.targets
    forward_to      = [module.file.metrics.exports.prometheus_remote_write.receiver]
    scrape_interval = "10s"
}
```

Module 配置（`prometheus_remote_write_module.river`）：

```hcl
argument "username" { }

argument "password" { }

export "prometheus_remote_write" {
    value = prometheus.remote_write.grafana_cloud
}

prometheus.remote_write "grafana_cloud" {
    endpoint {
     url = "https://prometheus-us-central1.grafana.net/api/prom/push"

     basic_auth {
         username = argument.username.value
         password = argument.password.value
     }
    }
}
```

你也可以使用其他模块加载器，比如 [module.string](https://grafana.com/docs/agent/latest/flow/reference/components/module.string/?pg=blog&plcmt=body-txt)（可通过 HTTP 调用或 Amazon S3 bucket 加载模块）或 [module.git](https://grafana.com/docs/agent/latest/flow/reference/components/module.git/?pg=blog&plcmt=body-txt)。

下图示意 Module 如何把父配置与子配置的组件连接起来：

```
   父配置（parent）                          Module（子配置）
  ┌────────────────────────────┐          ┌────────────────────────────┐
  │ prometheus.exporter.unix   │          │ argument "username"        │
  │        │ targets           │          │ argument "password"        │
  │        ▼                   │          │        │                   │
  │ prometheus.scrape          │ arguments│        ▼                   │
  │  forward_to ───────────────┼─────────▶│ prometheus.remote_write    │
  │        ▲                   │          │  (Grafana Cloud endpoint)  │
  │        │ exports.receiver  │◀─────────┼── export "prometheus_...   │
  └────────────────────────────┘  exports └────────────────────────────┘
```

父配置只依赖 Module 暴露出来的参数与导出，内部实现可以独立复用与替换。

## 用 Flow 监控 Kubernetes Pod

本次发布中，我们很高兴加入了一个新的 Beta 阶段 Flow 组件来监控 Kubernetes Pod：[prometheus.operator.podmonitors](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.operator.podmonitors/?pg=grafana-agent-v0-33-release-reusable-pipelines-monitoring-kubernetes-pods-and-more&plcmt=in-text)。该组件会发现 Kubernetes 集群中的 [PodMonitor](https://prometheus-operator.dev/docs/operator/api/#monitoring.coreos.com/v1.PodMonitor) 资源，并抓取它们所引用的目标。

我们来看一个例子，配置 Flow 发现集群中所有 PodMonitor，并把采集到的指标转发给 `prometheus.remote_write` 组件。

```hcl
prometheus.remote_write "staging" {
    // Send metrics to a locally running Mimir.
    endpoint {
     url = "http://mimir:9009/api/v1/push"

     basic_auth {
         username = "example-user"
         password = "example-password"
     }
    }
}

prometheus.operator.podmonitors "pods" {
    forward_to = [prometheus.remote_write.staging.receiver]
    namespaces = ["my-app"]

    selector {
     match_expression {
         key    = "team"
         operator = "In"
         values   = ["ops"]
     }
    }
}
```

这个例子会把发现的 `PodMonitor` 限制在特定命名空间 `my-app` 中，且带有 `team=ops` 标签的那些。

## 新增 Flow 组件

在本次发布中，我们还为 Grafana Agent 增加了许多针对 Prometheus exporter 的新 Flow 组件：

- [prometheus.exporter.windows](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.windows/?pg=blog&plcmt=body-txt)
- [prometheus.exporter.mysql](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.mysql/?pg=blog&plcmt=body-txt)
- [prometheus.exporter.postgres](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.postgres/?pg=blog&plcmt=body-txt)
- [prometheus.exporter.blackbox](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.blackbox/?pg=blog&plcmt=body-txt)
- [prometheus.exporter.snmp](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.snmp/?pg=blog&plcmt=body-txt)
- [prometheus.exporter.statsd](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.statsd/?pg=blog&plcmt=body-txt)
- [prometheus.exporter.memcached](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.memcached/?pg=blog&plcmt=body-txt)

我们还加入了第一批服务发现 Flow 组件：

- [discovery.dns](https://grafana.com/docs/agent/latest/flow/reference/components/discovery.dns/?pg=blog&plcmt=body-txt)
- [discovery.ec2](https://grafana.com/docs/agent/latest/flow/reference/components/discovery.ec2/?pg=blog&plcmt=body-txt)
- [discovery.lightsail](https://grafana.com/docs/agent/latest/flow/reference/components/discovery.lightsail/?pg=blog&plcmt=body-txt)
- [discovery.gce](https://grafana.com/docs/agent/latest/flow/reference/components/discovery.gce/?pg=blog&plcmt=body-txt)
- [discovery.digitalocean](https://grafana.com/docs/agent/latest/flow/reference/components/discovery.digitalocean/?pg=blog&plcmt=body-txt)
- [discovery.consul](https://grafana.com/docs/agent/latest/flow/reference/components/discovery.consul/?pg=blog&plcmt=body-txt)
- [discovery.azure](https://grafana.com/docs/agent/latest/flow/reference/components/discovery.azure/?pg=blog&plcmt=body-txt)

最后，为了继续把 Grafana Agent 打造成厂商中立的方案，我们在 Flow 中加入了更多 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 组件。一些例子：

- [otelcol.auth.oauth2](https://grafana.com/docs/agent/latest/flow/reference/components/otelcol.auth.oauth2/?pg=blog&plcmt=body-txt) 为基于 HTTP 与 gRPC 的 OpenTelemetry exporter 执行 OAuth 2.0 认证。
- [otelcol.exporter.logging](https://grafana.com/docs/agent/latest/flow/reference/components/otelcol.exporter.logging/?pg=blog&plcmt=body-txt) 接收来自其他 `otelcol` 组件的 OpenTelemetry 数据并输出到控制台。
- [otelcol.extension.jaeger_remote_sampling](https://grafana.com/docs/agent/latest/flow/reference/components/otelcol.extension.jaeger_remote_sampling/?pg=blog&plcmt=body-txt)
- [otelcol.auth.sigv4](https://grafana.com/docs/agent/latest/flow/reference/components/otelcol.auth.sigv4/?pg=blog&plcmt=body-txt)

## 进一步了解 Grafana Agent

关于最新版本的更多信息，请参阅 [Grafana Agent 文档](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt)或查看 [Grafana Agent 升级指南](https://grafana.com/docs/agent/latest/static/upgrade-guide/?pg=blog&plcmt=body-txt)。

请注意本次发布中的一些[破坏性变更](https://github.com/grafana/agent/blob/v0.33.0/CHANGELOG.md#breaking-changes)。最重要的变化是：由于 [Go 编译器问题](https://github.com/golang/go/issues/58425)，在可预见的未来将不再支持 32 位 ARM 构建。一旦 Go 编译器问题解决且 32 位 ARM 构建稳定，我们会考虑恢复支持。

最后，实验性的 [Dynamic Configuration](https://grafana.com/docs/agent/latest/cookbook/dynamic-configuration/?pg=grafana-agent-v0-33-release-reusable-pipelines-monitoring-kubernetes-pods-and-more&plcmt=in-text) 功能将在即将发布的 v0.34 中移除。

一如既往，我们很想听到你的声音，欢迎来 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=grafana-agent-v0-33-release-reusable-pipelines-monitoring-kubernetes-pods-and-more&plcmt=in-text)，或直接查看 [Grafana Agent 仓库](https://github.com/grafana/agent)。期待你的评论与反馈！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces 与仪表盘最便捷的方式。我们提供慷慨的永久免费额度，并为各种使用场景准备了方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 最重要的变化是：由于 Go 编译器问题，在可预见的未来将不再支持 32 位 ARM 构建
- 一旦 Go 编译器问题解决且 32 位 ARM 构建稳定，我们会考虑恢复支持
- 最后，实验性的 Dynamic Configuration 功能将在即将发布的 v0.34 中移除

**行文脉络**

- Flow Module：如何构建可复用流水线
- 用 Flow 监控 Kubernetes Pod
- 新增 Flow 组件
- 进一步了解 Grafana Agent

*（本段由正文结构与核心要点自动整理。）*

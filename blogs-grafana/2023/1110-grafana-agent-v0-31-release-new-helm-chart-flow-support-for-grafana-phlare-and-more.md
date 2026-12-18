# Grafana Agent v0.31 发布：全新的 Helm Chart、Flow 对 Grafana Phlare 的支持等

> 原文标题：Grafana Agent v0.31 release: new Helm chart, Flow support for Grafana Phlare, and more
> 原文链接：https://grafana.com/blog/grafana-agent-v0-31-release-new-helm-chart-flow-support-for-grafana-phlare-and-more/
> 发布日期：2023-02-02

---

## 核心要点

- Grafana Agent v0.31 提供官方 Helm Chart 与官方 Windows Docker 镜像，Kubernetes 与 Windows 容器部署不再依赖第三方打包。
- 新增 `phlare.scrape` / `phlare.write` 两个 Flow 组件，Agent 可直接抓取 pprof 格式 profile 并写入 Grafana Phlare，且 Agent 将成为 Phlare 的默认采集端。
- 新增 `mimir.rules.kubernetes` 组件，从 Prometheus Operator 的 PrometheusRule CRD 自动发现规则并加载进 Grafana Mimir。
- `otelcol.exporter.loki` 与 `otelcol.receiver.loki` 两个组件让 OpenTelemetry 与 Loki 两种日志格式可以双向转换。
- Flow 配置模式此时仍处于 beta，稳定（非 Flow）的静态配置路径继续可用，升级入口是官方升级指南。

## 导读

v0.31 是一次「扩接入面」的发布：把 Agent 能采集的信号从 metrics、logs、traces 扩到 profiles，同时补齐了 Kubernetes 与 Windows 容器两条安装路径。文章按功能逐个过了一遍：官方 Helm Chart、Windows 镜像、Phlare 的持续性能分析采集、Mimir 的规则加载，以及 OTel 与 Loki 日志格式的双向桥接。每个功能都配了可直接抄用的 Flow 配置片段，读者读完就能判断自己该不该升级、该怎么写配置。

---

在 Grafana Labs，我们的目标是打造与开放标准良好集成、并且在哪里都容易安装的产品。今天我们很高兴地宣布 [Grafana Agent v0.31](https://github.com/grafana/agent/releases/tag/v0.31.0) 发布，它让你能够接入更多类型的可观测性信号，抓取（scrape）和远程写入（remote write）都覆盖。为了帮你更轻松地安装 Agent，我们现在还提供了官方 Windows Docker 镜像和官方 Helm Chart。

以下是 Grafana Agent v0.31 最新特性与升级的逐项说明。

## 用官方 Helm Chart 在 Kubernetes 中部署 Grafana Agent

如果 Agent 需要跑在 Kubernetes 集群里，现在可以通过官方支持的 Helm Chart 轻松安装，Chart 发布在 [ArtifactHub](https://artifacthub.io/packages/helm/grafana/grafana-agent) 上。如果你想贡献代码，或者只是想审阅一下，它的源码放在我们的 [GitHub 仓库](https://github.com/grafana/agent/tree/main/operations/helm)。

```
helm repo add grafana https://grafana.github.io/helm-charts
helm install grafana-agent grafana/grafana-agent
```

## 通过新的 Docker 镜像在 Windows 容器中安装 Grafana Agent

现在也可以通过 [DockerHub](https://hub.docker.com/r/grafana/agent) 上的官方镜像，把 Agent 装进 Windows 容器。在 cmd.exe 里执行下面这样的命令即可安装：

```
docker run ^
  -v c:\grafana-agent-data:c:\etc\grafana-agent\data ^
  -v c:\workspace\config\grafana-agent:c:\etc\grafana-agent ^
  grafana/agent:v0.31.0-windows
```

关于容器部署的更多信息，请参考我们的 [Grafana Agent 文档](https://grafana.com/docs/agent/v0.31/set-up/install-agent-docker/?pg=blog&plcmt=body-txt/#run-agent-in-a-windows-container)。

## 为 Grafana Phlare 采集 profiling 数据

[Grafana Phlare](https://grafana.com/oss/phlare/?pg=blog&plcmt=body-txt) 是 Grafana Labs 新推出的[开源项目](https://github.com/grafana/phlare)，用于持续性能分析（continuous profiling）。现在你可以用 Grafana Agent 从抓取目标拉取 Google [pprof](https://github.com/google/pprof/blob/main/doc/README.md) 格式的数据，发到 Phlare 数据库里存储。配置可以简单到只用两个新的 [Grafana Agent Flow](https://grafana.com/docs/agent/v0.31/flow/?pg=grafana-agent-v0-31-release-new-helm-chart-flow-support-for-grafana-phlare-and-more&plcmt=in-text) 组件——[phlare.scrape](https://grafana.com/docs/agent/v0.31/flow/reference/components/phlare.scrape/?pg=grafana-agent-v0-31-release-new-helm-chart-flow-support-for-grafana-phlare-and-more&plcmt=in-text) 和 [phlare.write](https://grafana.com/docs/agent/v0.31/flow/reference/components/phlare.write/?pg=grafana-agent-v0-31-release-new-helm-chart-flow-support-for-grafana-phlare-and-more&plcmt=in-text)。

> 💡 **译注**：Flow 是 Agent 的新配置模式，用「组件 + 引用」取代旧版静态配置里一堆平铺的段。每个组件有输入和输出，`forward_to = [phlare.write.staging.receiver]` 这类写法把组件连成一张依赖图，Agent 据此决定启动顺序和并发——这也是它能用两三个组件就拼出一条采集链路的原因。旧版静态配置在 v0.31 仍然可用，两条路径并存是 Flow 迁回期的基本设定。

```
phlare.scrape "default" {
  // Scrape two local applications - the Agent itself and Phlare
  targets = [
    {"__address__" = "phlare:4100", "app"="phlare"},
    {"__address__" = "agent:12345", "app"="agent"},
  ]

  // Send the scraped data to the phlare.write component
  forward_to = [phlare.write.staging.receiver]
}

phlare.write "staging" {
  // Send profiles to a locally running Phlare instance.
  endpoint {
    url = "http://phlare:4100"

    // Headers to include in the HTTP request to Phlare
    headers = {
      "X-Scope-Org-ID" = "squad-1",
    }
  }

  // Labels to add to the profiles which Agent is sending to Phlare
  external_labels = {
    "env" = "staging",
  }
}
```

你也可以借助 Flow 组件 [discovery.kubernetes](https://grafana.com/docs/agent/v0.31/flow/reference/components/discovery.kubernetes/?pg=blog&plcmt=body-txt) 和 [discovery.relabel](https://grafana.com/docs/agent/v0.31/flow/reference/components/discovery.relabel/?pg=blog&plcmt=body-txt)，自动发现并抓取 Kubernetes Pod 的 profiles。

```
discovery.kubernetes "phlare_kubernetes" {
  role = "pod"
}

discovery.relabel "phlare_relabel" {
  rule {
    action = "labelmap"
    regex = "__meta_kubernetes_pod_label_(.+)"
  }
  rule {
    action = "replace"
    source_labels = ["__meta_kubernetes_namespace"]
    target_label = "namespace"
  }
  rule {
    action = "replace"
    source_labels = ["__meta_kubernetes_pod_name"]
    target_label = "pod"
  }
  rule {
    action = "replace"
    source_labels = ["__meta_kubernetes_pod_container_name"]
    target_label = "container"
  }
  targets = concat(discovery.kubernetes.phlare_kubernetes.targets)
}

phlare.scrape "default" {
  forward_to = [phlare.write.staging.receiver]
  targets = discovery.relabel.phlare_relabel.output
}
```

今后 Grafana Agent 将成为 Grafana Phlare 的默认 agent，我们也计划在未来实现更多 profiling 特性。

想开始用持续性能分析，可以看我们[最近关于 Grafana Phlare 的博客文章](https://grafana.com/blog/2022/11/14/watch-how-to-get-started-with-grafana-phlare-for-continuous-profiling/?pg=grafana-agent-v0-31-release-new-helm-chart-flow-support-for-grafana-phlare-and-more&plcmt=in-text)！

## 用 PrometheusRule CRD 配置 Grafana Mimir

多亏了新的 [mimir.rules.kubernetes](https://grafana.com/docs/agent/v0.31/flow/reference/components/mimir.rules.kubernetes/?pg=blog&plcmt=body-txt) Flow 组件，Grafana Agent 现在可以从 Prometheus Operator 的 [PrometheusRule CRD](https://prometheus-operator.dev/docs/operator/design/#prometheusrule) 自动发现 Kubernetes 资源，并把它们加载进 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 实例。一个 Agent 配置示例是这样的：

```
mimir.rules.kubernetes "local" {
    address = "mimir:8080"
    tenant_id = "team-a"

    // Only rules and namespaces with the “agent” label set to “yes” are included.
    rule_namespace_selector {
        match_labels = {
            agent = "yes",
        }
    }
    rule_selector {
        match_labels = {
            agent = "yes",
        }
    }
}
```

[Prometheus Rules](https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/#recording-rules) 允许用户预计算频繁需要、或者计算代价高昂的表达式，并把结果保存成一组新的时间序列。Grafana Mimir 在其 [ruler](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/ruler/?pg=blog&plcmt=body-txt) 组件里支持这种 Rule 格式。这些规则随后既可以用于[告警](https://grafana.com/blog/2022/06/14/grafana-alerting-explore-our-latest-updates-in-grafana-9/?pg=grafana-agent-v0-31-release-new-helm-chart-flow-support-for-grafana-phlare-and-more&plcmt=in-text)，也可以用来改善 [PromQL 查询](https://grafana.com/blog/2020/02/04/introduction-to-promql-the-prometheus-query-language/?pg=grafana-agent-v0-31-release-new-helm-chart-flow-support-for-grafana-phlare-and-more&plcmt=in-text)的查询耗时。

## 把 OpenTelemetry 格式的日志转换成 Grafana Loki 格式

想通过 gRPC 接收 OpenTelemetry 日志数据，再把它送到 Loki 吗？随着 Grafana Agent v0.31 发布，这已经成为可能：新的 [otelcol.exporter.loki](https://grafana.com/docs/agent/v0.31/flow/reference/components/otelcol.exporter.loki/?pg=grafana-agent-v0-31-release-new-helm-chart-flow-support-for-grafana-phlare-and-more&plcmt=in-text) 组件可以把任意 OpenTelemetry 格式的日志转换成 Grafana Loki 格式，这样 Agent 就能把它们发给 Loki 实例，像这样：

```
otelcol.receiver.otlp "default" {
  grpc {
        endpoint = "0.0.0.0:4317"
  }

  output {
    logs = [otelcol.exporter.loki.default.input]
  }
}

otelcol.exporter.loki "default" {
  forward_to = [loki.write.local.receiver]
}

loki.write "local" {
    endpoint {
        url = "loki:3100"
    }
}
```

上面这个 Agent 示例在 `0.0.0.0:4317` 地址上接收 OpenTelemetry 日志，再把它们转发到位于 `loki:3100` 的 Loki 实例。

上面两条链路的组件连接关系如下：

![Agent Flow 里的两条链路：上面是把 pprof profile 从 Kubernetes Pod 送进 Phlare，下面是把 OTLP 日志转成 Loki 格式写出；组件之间靠 forward_to / output 引用连线。](/images/posts/grafana/1110-grafana-agent-v0-31-release-new-helm-chart-flow-support-for-grafana-phlare-and-more/01-flow-graph.svg)

## 把 Grafana Loki 格式的日志转换成 OpenTelemetry 格式

反方向的转换——从 Grafana Loki 格式转成 OpenTelemetry 格式——现在可以通过 [otelcol.receiver.loki](https://grafana.com/docs/agent/v0.31/flow/reference/components/otelcol.receiver.loki/?pg=blog&plcmt=body-txt) 组件实现。这样一来，你可以先通过我们的任意 [loki.source.](https://grafana.com/docs/agent/v0.31/flow/reference/components/?pg=blog&plcmt=body-txt) 组件摄取日志，再用 [loki.process](https://grafana.com/docs/agent/v0.31/flow/reference/components/loki.process/?pg=blog&plcmt=body-txt) 处理，最后把它们发往 Grafana Loki 数据库、发往 OpenTelemetry 兼容的端点，或者两边都发。

## 如何升级或开始使用 Grafana Agent

如果你是 Grafana Agent 的新用户，有两种上手方式：

1. Agent 的未来是 Grafana Agent Flow。它目前处于 beta，如果你想试试，可以先从 [Flow 文档](https://grafana.com/docs/agent/v0.31/flow/getting_started/?pg=blog&plcmt=body-txt)开始，然后进入[教程](https://grafana.com/docs/agent/v0.31/flow/tutorials/?pg=blog&plcmt=body-txt)。
2. 想从 Agent 稳定（非 Flow）的部分开始，请看我们的[快速入门指南](https://grafana.com/docs/agent/v0.31/set-up/quick-starts/?pg=blog&plcmt=body-txt)。

v0.31.0 的完整新特性列表见 GitHub 上的[发布说明](https://github.com/grafana/agent/releases/tag/v0.31.0-rc.0)。已废弃特性和破坏性变更的清单，可以直接看文档里的 [Agent 升级指南](https://grafana.com/docs/agent/v0.31/upgrade-guide/?pg=grafana-agent-v0-31-release-new-helm-chart-flow-support-for-grafana-phlare-and-more&plcmt=in-text)。

我们随时乐意与社区交流！可以通过以下任一渠道联系我们：

- [Grafana Labs Community Slack](https://slack.grafana.com/?pg=grafana-agent-v0-31-release-new-helm-chart-flow-support-for-grafana-phlare-and-more&plcmt=in-text) 的 #agent 频道
- 下一次在 Google Meet 上举行的[社区电话会议](https://docs.google.com/document/d/1TqaZD1JPfNadZ4V81OCBPCG_TksDYGlNlGdMnTWUSpo/edit)
- 我们 GitHub 仓库的 [issues](https://github.com/grafana/agent/issues) 或 [discussions](https://github.com/grafana/agent/discussions) 区

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 与仪表盘最便捷的方式。我们提供慷慨的永久免费额度，并为各种使用场景准备了方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **v0.31 的重点是「扩接入面」**：profiles 成为 Agent 的第四类信号，安装侧补上 Helm Chart 与 Windows 镜像，两个方向都在降低接入成本。
- **Phlare 与 Agent 是绑定关系**：Agent 将成为 Phlare 的默认采集端，这意味着 profile 采集会复用你已有的 Agent 部署，不需要再引入一套独立 agent。
- **mimir.rules.kubernetes 把规则管理也纳入了采集端**：规则不再靠人工同步到 Mimir，而是从 PrometheusRule CRD 自动发现，并可用标签选择器按团队/命名空间切分。
- **OTel ↔ Loki 的双向桥接解决了格式壁垒**：`otelcol.exporter.loki` 负责把 OTLP 日志写进 Loki，`otelcol.receiver.loki` 负责把 Loki 数据转成 OTel 格式再发往任意 OTel 兼容后端，中间还能用 `loki.process` 处理。
- **迁移要留意 Flow 的 beta 状态**：文中所有新能力都只在 Flow 配置下提供，稳定的静态配置无法使用；升级前先看升级指南，评估破坏性变更。
- 一句话：v0.31 把 Agent 从「metrics/logs/traces 采集器」推进成「可观测性信号的统一入口」，代价是配置范式正在向 Flow 迁移。

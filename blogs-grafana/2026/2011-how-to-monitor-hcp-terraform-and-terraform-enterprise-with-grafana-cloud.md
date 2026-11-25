# 如何用 Grafana Cloud 监控 HCP Terraform 与 Terraform Enterprise

> 原文标题：How to monitor HCP Terraform and Terraform Enterprise with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-monitor-hcp-terraform-and-terraform-enterprise-with-grafana-cloud/
> 发布日期：2026-08-05

---

## 核心要点

- `tfc-agent` 原生支持 OTLP/gRPC（`:4317`）推送 traces 与 metrics，但发出的 metrics 是 **delta** temporality，Grafana Cloud 只接受 **cumulative**，必须加 `otelcol.processor.deltatocumulative` 做转换。
- 该 processor 仍是 **Experimental** 组件，Alloy 必须以 `--stability.level=experimental` 启动，否则配置直接加载失败。
- Agent 的 stdout/stderr 通过 `loki.source.docker` + `otelcol.receiver.loki` 桥接进 OTLP 管线，让 logs 与 traces/metrics 共用同一套 `transform → batch → exporter`。
- 关联日志与链路的前提是 `transform.logs` 里手动 `set(resource.attributes["service.name"], "tfc-agent")`；Docker 日志本身没有这个字段，漏掉就永远关联不上。
- `discovery.relabel` 用 `__meta_docker_container_name` 匹配 `.*tfc-agent.*` 做 keep 过滤，生产环境必须写，否则会把宿主机全部容器日志收进来。

## 导读

`tfc-agent` 原生支持 OTLP/gRPC（`:4317`）推送 traces 与 metrics，但发出的 metrics 是 **delta** temporality，Grafana Cloud 只接受 **cumulative**，必须加 `otelcol.processor.deltatocumulative` 做转换；该 processor 仍是 **Experimental** 组件，Alloy 必须以 `--stability.level=experimental` 启动，否则配置直接加载失败；Agent 的 stdout/stderr 通过 `loki.source.docker` + `otelcol.receiver.loki` 桥接进 OTLP 管线，让 logs 与 traces/metrics 共用同一套 `transform → batch → exporter`。

---

```
// tfc-agent pushes traces + metrics here (OTLP gRPC).
otelcol.receiver.otlp "default" {
 grpc {
   endpoint = "0.0.0.0:4317"
 }
 output {
   metrics = [otelcol.processor.deltatocumulative.default.input]
   traces  = [otelcol.processor.batch.default.input]
 }
}

// Agent stdout/stderr: read directly from the Docker Engine API.
// discovery.docker lists all containers; discovery.relabel keeps only the agent
discovery.docker "containers" {
 host = "unix:///var/run/docker.sock"
}

discovery.relabel "tfc_agent" {
 targets = discovery.docker.containers.targets
 rule {
   source_labels = ["__meta_docker_container_name"]
   regex         = ".*tfc-agent.*"
   action        = "keep"
 }
}

loki.source.docker "tfc_agent" {
 host       = "unix:///var/run/docker.sock"
 targets    = discovery.relabel.tfc_agent.output
 forward_to = [otelcol.receiver.loki.default.receiver]
}

// Bridge Loki-native log entries into the OTLP pipeline so logs share the same
// transform/batch/exporter path as traces and metrics.
otelcol.receiver.loki "default" {
 output {
   logs = [otelcol.processor.transform.logs.input]
 }
}

// tfc-agent emits delta-temporality metrics; Grafana Cloud (Prometheus/Mimir) only accepts cumulative. (Experimental component -> needs --stability.level=experimental.)
otelcol.processor.deltatocumulative "default" {
 output {
   metrics = [otelcol.processor.batch.default.input]
 }
}

// update the service.name to tfc-agent in logs so that traces and logs are correlated
otelcol.processor.transform "logs" {
 error_mode = "ignore"
 log_statements {
   context = "resource"
   statements = [
     `set(resource.attributes["service.name"], "tfc-agent")`,
   ]
 }
 output {
   logs = [otelcol.processor.batch.default.input]
 }
}

otelcol.processor.batch "default" {
 output {
   metrics = [otelcol.exporter.otlphttp.grafana.input, otelcol.exporter.debug.default.input]
   traces  = [otelcol.exporter.otlphttp.grafana.input, otelcol.exporter.debug.default.input]
   logs    = [otelcol.exporter.otlphttp.grafana.input, otelcol.exporter.debug.default.input]
 }
}

otelcol.auth.basic "grafana" {
 username = sys.env("GRAFANA_CLOUD_INSTANCE_ID")
 password = sys.env("GRAFANA_CLOUD_TOKEN")
}

otelcol.exporter.otlphttp "grafana" {
 client {
   endpoint = sys.env("GRAFANA_CLOUD_URL")
   auth     = otelcol.auth.basic.grafana.handler
 }
}

otelcol.exporter.debug "default" {
 verbosity = "detailed"
}
```

下图示意这段 Alloy 配置的三个数据入口与统一出口：

```
   ┌────────────────────┐        ┌────────────────────┐
   │ tfc-agent          │        │ Docker Engine API  │
   │ 推 OTLP/gRPC :4317 │        │ unix:///var/run/   │
   │  traces + metrics  │        │ docker.sock        │
   └─────────┬──────────┘        └─────────┬──────────┘
             │                             │
             │                    ┌────────▼─────────┐
             │                    │ discovery.docker │
             │                    │ + relabel 只留   │
             │                    │ .*tfc-agent.*    │
             │                    └────────┬─────────┘
             │                             │
             │                    ┌────────▼─────────┐
             │                    │ loki.source.     │
             │                    │ docker（stdout/  │
             │                    │ stderr）         │
             │                    └────────┬─────────┘
             │                             │
    ┌────────▼─────────┐          ┌────────▼─────────┐
    │ metrics:         │          │ otelcol.receiver.│
    │ deltatocumulative│          │ loki（桥接）     │
    │ （delta→cumul.）  │          └────────┬─────────┘
    └────────┬─────────┘                   │
             │                    ┌────────▼─────────┐
             │                    │ transform.logs   │
    ┌────────▼─────────┐          │ service.name=    │
    │ traces 直入 batch│          │ tfc-agent        │
    │                  │          └────────┬─────────┘
    └────────┬─────────┘                   │
             └───────────┬─────────────────┘
                         ▼
              ┌───────────────────────┐
              │ otelcol.processor.    │
              │ batch（统一批处理）   │
              └──────────┬────────────┘
                         ▼
         ┌───────────────┴────────────────┐
         ▼                                ▼
 ┌───────────────────┐          ┌──────────────────┐
 │ otlphttp "grafana"│          │ debug（detailed）│
 │ basic auth:       │          │ 本地排查输出     │
 │ INSTANCE_ID/TOKEN │          └──────────────────┘
 └───────────────────┘
```

> 💡 **译注**：这篇的抓取内容只包含 Alloy 配置文件本体（原文的正文说明部分未包含在内），所以下面把配置里几个**容易踩坑**的技术点讲清楚。① **temporality 转换是必须的**：`tfc-agent` 发出的 metrics 是 **delta** temporality（每个间隔的增量），而 Grafana Cloud 的 Prometheus/Mimir 只接受 **cumulative**（累计）。所以必须加 `otelcol.processor.deltatocumulative`，否则指标发上去会显示异常或直接报错。注意这个组件还是 **Experimental**，必须以 `--stability.level=experimental` 启动 Alloy 才能用。② **日志走的是"绕道"路径**：tfc-agent 的 stdout/stderr 先被 `loki.source.docker` 读成 Loki 格式的日志条目，再通过 `otelcol.receiver.loki` 桥接进 OTLP 管线。这样做的好处是 logs 与 traces/metrics 走同一套 `transform → batch → exporter`，配置只维护一份；代价是多了一次格式转换。③ **`service.name` 对齐是关联的前提**：traces 里 tfc-agent 的 service.name 天然是 `tfc-agent`，但 Docker 日志没有这个字段，所以 `transform.logs` 里显式 `set(resource.attributes["service.name"], "tfc-agent")`。**没有这一步，logs 和 traces 在 Grafana 里就关联不上**——这是接 Docker 日志时最常见的遗漏。④ `discovery.relabel` 用 `__meta_docker_container_name` 匹配 `.*tfc-agent.*` 做 `keep`，这是为了避免把宿主机上所有容器的日志都收进来（生产环境里这个过滤必须写，否则日志量会失控）。⑤ 双出口 `otlphttp "grafana"` + `debug "detailed"` 是调试期的好习惯：数据同时发往云端和本地标准输出，出问题时能立刻看到真实 payload。

---

## 总结

**关键结论**

- `tfc-agent` 原生支持 OTLP/gRPC（`:4317`）推送 traces 与 metrics，但发出的 metrics 是 **delta** temporality，Grafana Cloud 只接受 **cumulative**，必须加 `otelcol.processor.deltatocumulative` 做转换
- 该 processor 仍是 **Experimental** 组件，Alloy 必须以 `--stability.level=experimental` 启动，否则配置直接加载失败
- Agent 的 stdout/stderr 通过 `loki.source.docker` + `otelcol.receiver.loki` 桥接进 OTLP 管线，让 logs 与 traces/metrics 共用同一套 `transform → batch → exporter`

*（本段由正文结构与核心要点自动整理。）*

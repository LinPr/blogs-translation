# Grafana Agent v0.35 发布：水平自动扩缩容、轻松的 Flow 模式迁移，以及更多

> 原文标题：Grafana Agent v0.35 release: horizontal auto scaling, easy Flow mode migration, and more
> 原文链接：https://grafana.com/blog/grafana-agent-v0-35-release-horizontal-auto-scaling-easy-flow-mode-migration-and-more/
> 发布日期：2023-07-19

---


## 核心要点

- Grafana Agent v0.35 来了！
- 在 v0.35 版本中，参与聚类的 agent 可以自动分配 Prometheus 与 Pyroscope 抓取目标
- 本着这一理念，我们引入了一种方式，可以把 Prometheus 或 Prometheus Agent 配置转换成 Flow 配置
- 通过添加新的 clustering 块，可以在以下组件中启用该能力
- 最新版本的 Grafana Agent 带来了大量新特性与增强

## 导读

[Grafana Agent v0.35](https://github.com/grafana/agent/releases/tag/v0.35.0) 来了！（全文分 4 个小节展开。）

---

最新版本的 Grafana Agent 带来了大量新特性与增强。今天我们重点介绍我们在水平可扩展性上的工作，以及让上手使用 Agent 变得前所未有的简单。我们来看看吧！

## 轻松迁移到 Grafana Agent Flow 模式

我们希望让开始使用 [Flow 模式](https://grafana.com/docs/agent/latest/flow/?pg=blog&plcmt=body-txt)下的 Grafana Agent 尽可能简单——Flow 模式是 Grafana Agent 的一个基于组件的版本，灵活且易用。本着这一理念，我们引入了一种方式，可以把 [Prometheus 或 Prometheus Agent](https://prometheus.io/docs/prometheus/latest/configuration/configuration/) 配置[转换](https://grafana.com/docs/agent/latest/flow/reference/cli/convert/?pg=blog&plcmt=body-txt)成 Flow 配置。我们看一个例子：从一个 `prometheus.yaml` 配置出发，生成等价的 `flow.river` 配置：

```
grafana-agent convert --format=prometheus --output=OUTPUT_CONFIG_PATH INPUT_CONFIG_PATH
```

例如，给定这样一份已有的 Prometheus 配置：

```
global:
    scrape_timeout: 45s

scrape_configs:
    - job_name: "prometheus"
      static_configs:
          - targets: ["localhost:12345"]

remote_write:
    - name: "grafana-cloud"
      url: "https://prometheus-us-central1.grafana.net/api/prom/push"
      basic_auth:
          username: USERNAME
          password: PASSWORD
```

`grafana-agent convert` 命令会产出这样一份 Flow 模式配置：

```
prometheus.scrape "prometheus" {
    targets = [{
        __address__ = "localhost:12345",
    }]
    forward_to     = [prometheus.remote_write.default.receiver]
    job_name       = "prometheus"
    scrape_timeout = "45s"
}

prometheus.remote_write "default" {
    endpoint {
        name = "grafana-cloud"
        url  = "https://prometheus-us-central1.grafana.net/api/prom/push"

        basic_auth {
            username = "USERNAME"
            password = "PASSWORD"
        }

        queue_config {
            capacity             = 2500
            max_shards           = 200
            max_samples_per_send = 500
        }

        metadata_config {
            max_samples_per_send = 500
        }
    }
}
```

如果你还没准备切换到 Flow 配置，也可以在不把它存成 Flow 配置的情况下[运行](https://grafana.com/docs/agent/latest/flow/reference/cli/run/?pg=blog&plcmt=body-txt#configuration-conversion-beta)这份 Prometheus 配置。这样你就能在不改动现有 Prometheus 配置基础设施的情况下试用 Flow 模式。下面的例子里，我们用上面那份同样的 Prometheus 配置启动 Agent，并查看、操作 Flow 模式的 UI：

```
grafana-agent run --config.format=prometheus /path/to/prometheus.yaml
```

在后续版本中，你将能够把更多格式转换成 Flow 配置，包括：

- [Grafana Agent 的 static 模式](https://grafana.com/docs/agent/latest/static/configuration/?pg=blog&plcmt=body-txt)
- [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/configuration/)
- [Promtail](https://grafana.com/docs/loki/latest/clients/promtail/configuration/?pg=blog&plcmt=body-txt)

> 💡 **译注**：要理解 `convert` 为什么可行，得先明白 Flow 模式与 static 模式的根本差别：
>
> | 方面 | static 模式 | Flow 模式 |
> |------|------------|-----------|
> | 配置格式 | YAML（与 Prometheus 同构） | River（HCL 风格） |
> | 组织方式 | 一堆预先定义好的 YAML 段落（`scrape_configs`、`remote_write`…） | 可组合的**组件**（`prometheus.scrape`、`prometheus.remote_write`…） |
> | 数据流向 | 隐式的——由 YAML 所在的位置决定 | **显式的**——`forward_to` 指向下一个组件的 `receiver` |
>
> 上面例子中最值得留意的一行是 `forward_to = [prometheus.remote_write.default.receiver]`：它把「抓取」与「写入」两件事用一根显式的边连起来了。在 YAML 里，这两者的关联靠的是 `remote_write` 与 `scrape_configs` 同处一个配置文件的**隐式约定**；在 River 里它变成了一段可以 grep、可以静态检查的引用。这正是「基于组件」的含义，也是它更容易做自动扩缩容与目标分配的基础——组件之间有了明确边界，才能被独立的 agent 实例分别负责。

## 自动扩缩容你的 Grafana Agent 部署

[聚类（clustering）](https://grafana.com/docs/agent/latest/flow/concepts/clustering/?pg=blog&plcmt=body-txt)目前处于 beta 阶段，它让 Flow 模式能够轻松协调一组协同工作的 agent，用于负载分发与高可用。

有了聚类，你就可以在 Kubernetes 上使用 [HorizontalPodAutoscaler](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)，根据内存或 CPU 负载动态增减 agent 数量。

在 v0.35 版本中，参与聚类的 agent 可以自动分配 Prometheus 与 Pyroscope 抓取目标。通过添加新的 `clustering` 块，可以在以下组件中启用该能力：

- [prometheus.scrape](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.operator.servicemonitors/?pg=blog&plcmt=body-txt#clustering-beta)
- [pyroscope.scrape](https://grafana.com/docs/agent/latest/flow/reference/components/pyroscope.scrape?pg=blog&plcmt=body-txt/#clustering-experimental)
- [prometheus.operator.podmonitors](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.operator.podmonitors/?pg=blog&plcmt=body-txt#clustering-experimental)
- [prometheus.operator.servicemonitors](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.operator.servicemonitors/?pg=blog&plcmt=body-txt#clustering-experimental)

我们会持续扩展聚类能力，敬请期待后续消息！

目标在多个 agent 之间是这样被分掉的：

```
           ┌─────────────────────────────────────┐
           │  Kubernetes (HPA 依据 CPU/内存扩缩) │
           └──────────────────┬──────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
  ┌───────────┐         ┌───────────┐         ┌───────────┐
  │  agent-0  │◀───────▶│  agent-1  │◀───────▶│  agent-2  │
  │ (cluster) │  一致性   │ (cluster) │  哈希环  │ (cluster) │
  └─────┬─────┘  哈希环   └─────┬─────┘         └─────┬─────┘
        │                       │                     │
   target 1,4,7            target 2,5,8          target 3,6,9

  · 每个 agent 只抓自己那一份，避免重复抓取
  · agent 少于目标数时，单实例会接管多个目标
  · 某个 agent 挂掉 → 哈希环重算 → 它那份被别的实例接走
```

## 监控更多生产环境

我们为 Flow 模式新增了若干 Prometheus exporter 组件，让你监控生产环境前所未有的简单：

- [prometheus.exporter.cloudwatch](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.cloudwatch/?pg=blog&plcmt=body-txt)
- [prometheus.exporter.kafka](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.kafka/?pg=blog&plcmt=body-txt)
- [prometheus.exporter.elasticsearch](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.elasticsearch?pg=blog&plcmt=body-txt)
- [prometheus.exporter.squid](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.squid/?pg=blog&plcmt=body-txt)
- [prometheus.exporter.mongodb](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.mongodb/?pg=blog&plcmt=body-txt)

我们要感谢 [Percona](https://www.percona.com/) 的伙伴们，他们迅速解决了某个问题，使我们得以构建 [prometheus.exporter.mongodb](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.mongodb/?pg=blog&plcmt=body-txt)。

## 进一步了解 Grafana Agent

关于最新版本的更多信息，请参考我们的 [Grafana Agent 文档](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt)，或者查看我们的 [Grafana Agent 升级指南](https://grafana.com/docs/agent/latest/static/upgrade-guide/?pg=blog&plcmt=body-txt)。

一如既往，我们很想听到你的声音，欢迎来我们的 [Grafana Labs 社区 Slack](https://slack.grafana.com/?pg=grafana-agent-v0-35-release-horizontal-auto-scaling-easy-flow-mode-migration-and-more&plcmt=in-text) 工作区，或者直接看 [Grafana Agent 仓库](https://github.com/grafana/agent)。期待你的评论与反馈！

---

## 总结

**关键结论**

- Grafana Agent v0.35 来了！
- 在 v0.35 版本中，参与聚类的 agent 可以自动分配 Prometheus 与 Pyroscope 抓取目标
- 本着这一理念，我们引入了一种方式，可以把 Prometheus 或 Prometheus Agent 配置转换成 Flow 配置

**行文脉络**

- 轻松迁移到 Grafana Agent Flow 模式
- 自动扩缩容你的 Grafana Agent 部署
- 监控更多生产环境
- 进一步了解 Grafana Agent

*（本段由正文结构与核心要点自动整理。）*

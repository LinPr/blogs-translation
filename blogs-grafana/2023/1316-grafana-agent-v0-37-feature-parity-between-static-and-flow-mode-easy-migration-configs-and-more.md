# Grafana Agent v0.37：Static 与 Flow 模式功能对齐、便捷的迁移配置等

> 原文标题：Grafana Agent v0.37: Feature parity between Static and Flow mode, easy migration configs, and more
> 原文链接：https://grafana.com/blog/grafana-agent-v0-37-feature-parity-between-static-and-flow-mode-easy-migration-configs-and-more/
> 发布日期：2023-10-11

---


## 核心要点

- otelcol.processor.k8sattributes 把 Kubernetes 元数据作为 resource 属性添加到 span、日志与指标上
- 在 Grafana Agent v0.33 中，我们引入了模块（modules）来创建可复用的 pipeline
- Grafana Agent v0.37 来了！
- 让从 Static 到 Flow 的迁移更轻松，并新增了把 Flow 配置拆分为多个文件的能力
- 为了提供额外的分离度，本版本新增了把 Flow 配置拆分为多个文件的能力

## 导读

[Grafana Agent v0.37](https://github.com/grafana/agent/releases/tag/v0.37.1) 来了！（全文分 4 个小节展开。）

---

这个新版本带来了许多令人兴奋的新特性，也标志着为期一年的努力达到顶点 —— 我们实现了 [Grafana Agent Flow 模式](https://grafana.com/docs/agent/v0.37/flow/?pg=blog&plcmt=body-txt)与 [Grafana Agent Static 模式](https://grafana.com/docs/agent/v0.37/static/?pg=blog&plcmt=body-txt)之间的功能对齐。我们还扩展了配置转换器，让从 Static 到 Flow 的迁移更轻松，并新增了把 Flow 配置拆分为多个文件的能力。

请注意本版本中有一些[破坏性变更](https://github.com/grafana/agent/blob/v0.37.0/CHANGELOG.md#breaking-changes)。

> ## 什么是 Grafana Agent Flow？
>
> Grafana Agent Flow 是 Grafana Agent 的组件化版本，着重于易用性、可调试性以及对高级用户需求的适应能力。它包含一种名为 [River](https://grafana.com/docs/agent/v0.37/flow/config-language/?pg=blog&plcmt=body-txt) 的自定义配置语言，用于动态配置与连接组件。数据随后流经这些组件，形成 pipeline。Flow 很快将成为 Grafana Agent 的未来，取代 Static 成为默认模式。
>
> 想了解更多，请看我们的[介绍 Grafana Agent Flow](https://grafana.com/blog/2022/09/29/introducing-programmable-pipelines-with-grafana-agent-flow/?pg=blog&plcmt=body-txt) 博客。我们还准备了一批 [Grafana Agent Flow 教程](https://grafana.com/docs/agent/latest/flow/tutorials/?pg=blog&plcmt=body-txt)以及详尽的 [Grafana Agent Flow 文档](https://grafana.com/docs/agent/next/flow/?pg=blog&plcmt=body-txt)。另外还有 River 的[配置语言参考](https://grafana.com/docs/agent/latest/flow/config-language/?pg=blog&plcmt=body-txt)帮你上手。

## Grafana Agent Static 模式与 Grafana Agent Flow 模式：功能对齐

在[近几个版本](https://grafana.com/tags/grafana-agent/?pg=blog&plcmt=body-txt)中，我们为 Flow 模式增加了大量组件，目标是和 Static 模式功能对齐。我们很高兴地宣布：从本版本起，你可以在所有 Static 模式用例中改用 Flow 组件。这次变化带来了一大批新组件：

- [discovery.consulagent](https://grafana.com/docs/agent/v0.37/flow/reference/components/discovery.consulagent/?pg=blog&plcmt=body-txt) 从 Consul Agent 发现抓取目标
- [discovery.kuma](https://grafana.com/docs/agent/v0.37/flow/reference/components/discovery.kuma/?pg=blog&plcmt=body-txt) 从 Kuma 控制平面发现抓取目标
- [discovery.linode](https://grafana.com/docs/agent/v0.37/flow/reference/components/discovery.linode/?pg=blog&plcmt=body-txt) 从 Linode API 发现抓取目标
- [discovery.marathon](https://grafana.com/docs/agent/v0.37/flow/reference/components/discovery.marathon/?pg=blog&plcmt=body-txt) 从 Marathon 服务器发现抓取目标
- [discovery.ionos](https://grafana.com/docs/agent/v0.37/flow/reference/components/discovery.ionos/?pg=blog&plcmt=body-txt) 从 IONOS Cloud API 发现抓取目标
- [discovery.triton](https://grafana.com/docs/agent/v0.37/flow/reference/components/discovery.triton/?pg=blog&plcmt=body-txt) 从 Triton Container Monitor 发现抓取目标
- [discovery.nerve](https://grafana.com/docs/agent/v0.37/flow/reference/components/discovery.nerve/?pg=blog&plcmt=body-txt) 从 AirBnB 的 Nerve 发现抓取目标
- [discovery.serverset](https://grafana.com/docs/agent/v0.37/flow/reference/components/discovery.serverset/?pg=blog&plcmt=body-txt) 发现存储在 Zookeeper 中的 Serverset
- [discovery.scaleway](https://grafana.com/docs/agent/v0.37/flow/reference/components/discovery.scaleway/?pg=blog&plcmt=body-txt) 从 Scaleway 虚拟机与裸机发现抓取目标
- [discovery.dockerswarm](https://grafana.com/docs/agent/v0.37/flow/reference/components/discovery.dockerswarm/?pg=blog&plcmt=body-txt) 从 Docker Swarm 发现抓取目标
- [faro.receiver](https://grafana.com/docs/agent/v0.37/flow/reference/components/faro.receiver/?pg=blog&plcmt=body-txt) 从网络接收 Grafana Faro 格式的遥测数据并转发给其他组件
- [otelcol.connector.servicegraph](https://grafana.com/docs/agent/v0.37/flow/reference/components/otelcol.connector.servicegraph/?pg=blog&plcmt=body-txt) 从 span 生成服务图（service graph）指标。它对应 Static 模式中的 service_graphs processor
- [otelcol.connector.spanlogs](https://grafana.com/docs/agent/v0.37/flow/reference/components/otelcol.connector.spanlogs/?pg=blog&plcmt=body-txt) 从 span 生成日志。它对应 Static 模式中的 automatic_logging processor
- [otelcol.processor.k8sattributes](https://grafana.com/docs/agent/v0.37/flow/reference/components/otelcol.processor.k8sattributes/?pg=blog&plcmt=body-txt) 把 Kubernetes 元数据作为 resource 属性添加到 span、日志与指标上
- [otelcol.processor.probabilistic_sampler](https://grafana.com/docs/agent/v0.37/flow/reference/components/otelcol.processor.probabilistic_sampler/?pg=blog&plcmt=body-txt) 按配置选项对日志与 trace 采样
- [otelcol.processor.transform](https://grafana.com/docs/agent/v0.37/flow/reference/components/otelcol.processor.transform/?pg=blog&plcmt=body-txt) 使用 OpenTelemetry Transformation Language (OTTL) 转换 OTLP 遥测数据。最常用于属性转换
- [remote.kubernetes.configmap](https://grafana.com/docs/agent/v0.37/flow/reference/components/remote.kubernetes.configmap/?pg=blog&plcmt=body-txt) 加载 configmap 数据供其他组件使用
- [remote.kubernetes.secret](https://grafana.com/docs/agent/v0.37/flow/reference/components/remote.kubernetes.secret/?pg=blog&plcmt=body-txt) 加载 secret 数据供其他组件使用
- [prometheus.exporter.agent](https://grafana.com/docs/agent/v0.37/flow/reference/components/prometheus.exporter.agent/?pg=blog&plcmt=body-txt) 暴露 agent 自身的内部指标
- [prometheus.exporter.azure](https://grafana.com/docs/agent/v0.37/flow/reference/components/prometheus.exporter.azure/?pg=blog&plcmt=body-txt) 从 Azure 采集指标
- [prometheus.exporter.cadvisor](https://grafana.com/docs/agent/v0.37/flow/reference/components/prometheus.exporter.cadvisor/?pg=blog&plcmt=body-txt) 暴露 cAdvisor 指标
- [prometheus.exporter.vsphere](https://grafana.com/docs/agent/v0.37/flow/reference/components/prometheus.exporter.vsphere/?pg=blog&plcmt=body-txt) 暴露 vmware vsphere 指标

## 用一条命令从 Static 迁移到 Flow 模式

在之前的版本中，我们推出了配置转换器，帮助用户从 Prometheus 与 Promtail 迁移到 Flow。本次发布中我们增强了转换器，现在你可以轻松把 Static 配置转换到 Flow 配置。

我们写了用户指南，帮你完成迁移到 Grafana Agent Flow 的过程：

- [从 Prometheus 迁移](https://grafana.com/docs/agent/v0.37/flow/getting-started/migrating-from-prometheus/?pg=blog&plcmt=body-txt)
- [从 Promtail 迁移](https://grafana.com/docs/agent/v0.37/flow/getting-started/migrating-from-promtail/?pg=blog&plcmt=body-txt)
- [从 Static 模式迁移](https://grafana.com/docs/agent/v0.37/flow/getting-started/migrating-from-static/?pg=blog&plcmt=body-txt)

我们来看一个例子：从 `static.yaml` 配置出发，生成等价的 `flow.river` 配置：


```bash
grafana-agent convert --source-format=static --output=flow.river static.yaml
```

给定如下已有的 static 配置：


```yaml
metrics:
  global:
    scrape_interval: 15s
    remote_write:
      - url: https://prometheus-us-central1.grafana.net/api/prom/push
        basic_auth:
          username: USERNAME
          password: PASSWORD
  configs:
    - name: test
      host_filter: false
      scrape_configs:
        - job_name: local-agent
          static_configs:
            - targets: ['127.0.0.1:12345']
              labels:
                cluster: 'localhost'

logs:
  positions_directory: /var/lib/agent/data-agent
  configs:
    - name: varlogs
      scrape_configs:
        - job_name: varlogs
          static_configs:
            - targets:
              - localhost
              labels:
                job: varlogs
                host: mylocalhost
                __path__: /var/log/*.log

integrations:
  mongodb_exporter:
    enabled: true
    mongodb_uri: mongodb://mongodb-a:27017
    relabel_configs:
    - source_labels: [__address__]
      target_label: mongodb_cluster
      replacement: 'prod-cluster'
```

`grafana-agent convert` 命令会生成这样的 Flow 模式配置：


```hcl
prometheus.scrape "metrics_test_local_agent" {
    targets = [{
        __address__ = "127.0.0.1:12345",
        cluster     = "localhost",
    }]
    forward_to      = [prometheus.remote_write.metrics_test.receiver]
    job_name        = "local-agent"
    scrape_interval = "15s"
}

prometheus.remote_write "metrics_test" {
    endpoint {
        name = "test-3a2a1b"
        url  = "https://prometheus-us-central1.grafana.net/api/prom/push"

        basic_auth {
            username = "USERNAME"
            password = "PASSWORD"
        }

        queue_config { }

        metadata_config { }
    }
}

local.file_match "logs_varlogs_varlogs" {
    path_targets = [{
        __address__ = "localhost",
        __path__    = "/var/log/*.log",
        host        = "mylocalhost",
        job         = "varlogs",
    }]
}

loki.source.file "logs_varlogs_varlogs" {
    targets    = local.file_match.logs_varlogs_varlogs.targets
    forward_to = []
}

prometheus.exporter.mongodb "integrations_mongodb_exporter" {
    mongodb_uri    = "mongodb://mongodb-a:27017"
    direct_connect = true
}

discovery.relabel "integrations_mongodb_exporter" {
    targets = prometheus.exporter.mongodb.integrations_mongodb_exporter.targets

    rule {
        source_labels = ["__address__"]
        target_label  = "mongodb_cluster"
        replacement   = "prod-cluster"
    }
}

prometheus.scrape "integrations_mongodb_exporter" {
    targets         = discovery.relabel.integrations_mongodb_exporter.output
    forward_to      = [prometheus.remote_write.integrations.receiver]
    job_name        = "integrations/mongodb_exporter"
    scrape_interval = "15s"
}

prometheus.remote_write "integrations" {
    endpoint {
        name = "test-3a2a1b"
        url  = "https://prometheus-us-central1.grafana.net/api/prom/push"

        basic_auth {
            username = "USERNAME"
            password = "PASSWORD"
        }

        queue_config { }

        metadata_config { }
    }
}
```

如果你还没准备好切换到 Flow 配置，也可以[直接运行 Static 配置](https://grafana.com/docs/agent/v0.37/flow/reference/cli/run/?pg=blog&plcmt=body-txt#configuration-conversion-beta)，而不必把它保存为 Flow 配置。这让你无需改动现有的 Static 配置基础设施就能试用 Flow 模式。

配置转换是尽力而为的。在无法转换的地方，Agent 会产生警告或错误。配置转换完成后，我们建议你先审阅 Flow 模式配置文件，确认无误再在生产环境使用。

有些选项尚不支持转换为 Flow 模式：[Integrations next](https://grafana.com/docs/agent/v0.37/static/configuration/integrations/integrations-next/?pg=blog&plcmt=body-txt)、[Traces](https://grafana.com/docs/agent/v0.37/static/configuration/traces-config/?pg=blog&plcmt=body-txt) 与 [Agent Management](https://grafana.com/docs/agent/v0.37/static/configuration/agent-management/?pg=blog&plcmt=body-txt)。

我们很想知道你使用转换器的体验。欢迎在 [Grafana Labs Community Slack](https://grafana.slack.com/channels/agent) 分享反馈。

## 用多个配置文件运行 Flow 模式的 Grafana Agent

维护冗长的配置文件是个挑战。滚动浏览很烦，处理 Git 冲突更痛苦。在 Grafana Agent v0.33 中，我们引入了[模块（modules）](https://grafana.com/docs/agent/v0.37/flow/concepts/modules/?pg=blog&plcmt=body-txt)来创建可复用的 pipeline。

为了提供额外的分离度，本版本新增了把 Flow 配置拆分为多个文件的能力。现在你可以给 [run 命令](https://grafana.com/docs/agent/v0.37/flow/reference/cli/run/?pg=blog&plcmt=body-txt)传一个目录路径作为参数。Agent 会把指定目录下所有 `*.river` 文件合并为一个单元（不会递归搜索子目录做进一步合并）。

用目录路径运行 agent 与用单个 river 文件路径一样简单：


```bash
grafana-agent run path/to/directory
```

非常感谢社区成员 [Hainenber](https://github.com/hainenber) 贡献了这一新特性！

下图示意转换与拆分两条路径：

```
                 ┌─────────────────────────┐
   static.yaml ─▶│ grafana-agent convert   │──▶ flow.river（单文件）
                 │ --source-format=static  │
                 └─────────────────────────┘
                            │
                            ▼  人工审阅（尽力而为转换，可能有警告）
                 ┌─────────────────────────┐
   目录/        ─▶│ grafana-agent run dir/  │──▶ 合并 dir/*.river
   a.river      │ （不递归子目录）        │     为一个单元运行
   b.river      └─────────────────────────┘
```

转换器负责「搬过来」，多文件负责「拆得开」，两者配合才能把大配置逐步迁到 Flow。

> 💡 **译注**：Flow 模式的配置语言 River 是 HCL 风格（类似 Terraform），组件通过 `forward_to` 这类引用互相连成 pipeline，因此转换器必须把 Static 里命令式的 `remote_write`、`relabel_configs` 拆解成独立的 `prometheus.remote_write`、`discovery.relabel` 组件再引用起来 —— 这就是转换结果比原配置长很多的原因。

## 进一步了解 Grafana Agent

想了解最新版本的其他特性，请参考 [Grafana Agent 文档](https://grafana.com/docs/agent/v0.37/?pg=blog&plcmt=body-txt)或查看 [Grafana Agent 升级指南](https://grafana.com/docs/agent/v0.37/static/upgrade-guide/?pg=blog&plcmt=body-txt)。

一如往常，我们很想听到你的声音，欢迎来 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=grafana-agent-v0-37-feature-parity-between-static-and-flow-mode-easy-migration-configs-and-more&plcmt=in-text) 或直接看 [Grafana Agent 仓库](https://github.com/grafana/agent)。期待你的评论与反馈！

*如果你还没用 Grafana Cloud —— 上手可观测性最省事的方式 —— [现在就注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)，享受不限量的指标、日志、trace 与用户数、长期保留以及全部 Enterprise 插件。*

---

## 总结

**关键结论**

- otelcol.processor.k8sattributes 把 Kubernetes 元数据作为 resource 属性添加到 span、日志与指标上
- 在 Grafana Agent v0.33 中，我们引入了模块（modules）来创建可复用的 pipeline
- Grafana Agent v0.37 来了！

**行文脉络**

- Grafana Agent Static 模式与 Grafana Agent Flow 模式：功能对齐
- 用一条命令从 Static 迁移到 Flow 模式
- 用多个配置文件运行 Flow 模式的 Grafana Agent
- 进一步了解 Grafana Agent

*（本段由正文结构与核心要点自动整理。）*

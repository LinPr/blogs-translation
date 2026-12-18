# Grafana Agent v0.34 发布：扩展 Kubernetes 监控、支持 HashiCorp Vault 等

> 原文标题：Grafana Agent v0.34 release: Extended Kubernetes monitoring, support for HashiCorp Vault, and more
> 原文链接：https://grafana.com/blog/grafana-agent-v0-34-release-extended-kubernetes-monitoring-support-for-hashicorp-vault-and-more/
> 发布日期：2023-06-09

---


## 核心要点

- v0.34 通过新增若干 exporter，继续推进 Grafana Agent Flow 与 Grafana Agent static 模式之间的功能对齐
- v0.34 新增组件包括
- Grafana Agent v0.34 现已可用！
- v0.34 版本包含远程机密（remote secrets）、更好的 Kubernetes 集成等特性，而最重要的是，更多社区参与
- 本次发布还包含一个令人兴奋的新组件 remote.vault，它让 Grafana Agent 得以避免内嵌机密或其他类型的敏感数据

## 导读

[Grafana Agent v0.34](https://github.com/grafana/agent/releases/tag/v0.34.0) 现已可用！（全文分 5 个小节展开。）

---

v0.34 版本包含远程机密（remote secrets）、更好的 Kubernetes 集成等特性，而最重要的是，更多社区参与。Grafana Agent 团队也很高兴继续推动 [Grafana Agent Flow](https://grafana.com/docs/agent/latest/flow/?pg=blog&plcmt=body-tx) 的成长——这是一种让 Grafana Agent 更易用、更强大的配置模式。

我们的「大帐篷」与厂商中立路线，让 Agent 能用你已经在用的协议与格式来满足需求，而不是要求你改造应用去适配它。

> 💡 **译注**：Grafana Agent 有两套**并存的配置模式**：**static mode**（早期方式，一份 YAML 分 `metrics`/`logs`/`traces` 等段落，能力固定）与 **Flow mode**（用 River 语言把采集链路写成一组可组合的**组件**，例如 `prometheus.exporter.snowflake` → `prometheus.remote_write`，各组件通过 `forward_to` 等引用来连线）。这个版本的主线就是「把 static mode 已有的能力一个个搬成 Flow 组件」，也就是文中所说的 *feature parity*。理解这一点，才能明白为什么版本说明里反复出现「新增某某组件」。

下图示意 Flow 模式的组件连线方式（以 Vault 为例）：

```
   ┌──────────────────────┐
   │ local.file           │  读取 /var/data/vault_token
   │ "vault_token"        │  is_secret = true
   └──────────┬───────────┘
              │ .content（token）
              ▼
   ┌──────────────────────────────┐        ┌────────────────────┐
   │ remote.vault "remote_write"  │───────▶│ HashiCorp Vault    │
   │ server = https://prod-vault… │  拉取  │ secret/prometheus/ │
   │ path = secret/prometheus/…   │◀───────│ remote_write       │
   └──────────┬───────────────────┘  凭据  └────────────────────┘
              │ .data.username / .data.password
              ▼
   ┌──────────────────────────────┐
   │ metrics.remote_write "prod"  │──▶ https://onprem-mimir:9009
   └──────────────────────────────┘     （basic_auth 用上面的凭据）
```

关键在于**凭据不落在配置文件里**：配置文件只持有「去哪里取」和「用哪把钥匙开 Vault」，真正的用户名密码在运行时才被取用。

## Grafana Agent Flow 新组件

v0.34 通过新增若干 exporter，继续推进 Grafana Agent Flow 与 [Grafana Agent static 模式](https://grafana.com/docs/agent/latest/static/?pg=blog&plcmt=body-txt)之间的功能对齐。本次发布还包含一个令人兴奋的新组件 [remote.vault](https://grafana.com/docs/agent/next/flow/reference/components/remote.vault/?pg=blog&plcmt=body-txt)，它让 Grafana Agent 得以避免内嵌机密或其他类型的敏感数据。

v0.34 新增组件包括：

- [loki.source.api](https://grafana.com/docs/agent/next/flow/reference/components/loki.source.api/?pg=blog&plcmt=body-txt)：通过 HTTP 接收 [Loki](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=body-txt) 日志
- [loki.source.awsfirehose](https://grafana.com/docs/agent/next/flow/reference/components/loki.source.awsfirehose/?pg=blog&plcmt=body-txt)：接收来自 Amazon Kinesis Data Firehose 的日志条目
- [prometheus.exporter.snowflake](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.snowflake/?pg=blog&plcmt=body-txt)：监控 Snowflake
- [prometheus.exporter.mssql](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.mssql/?pg=blog&plcmt=body-txt)：监控 Microsoft SQL Server
- [prometheus.exporter.dnsmasq](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.dnsmasq/?pg=blog&plcmt=body-txt)：监控 DNS 信息
- [prometheus.operator.servicemonitors](https://grafana.com/docs/agent/next/flow/reference/components/prometheus.operator.servicemonitors/?pg=blog&plcmt=body-txt)：监控 Kubernetes 内的 ServiceMonitor
- [prometheus.receive\_http](https://grafana.com/docs/agent/next/flow/reference/components/prometheus.receive_http/?pg=blog&plcmt=body-txt)：通过 remote\_write 接收 Prometheus 指标
- [remote.vault](https://grafana.com/docs/agent/next/flow/reference/components/remote.vault/?pg=blog&plcmt=body-txt)：把存放在 HashiCorp Vault 中的机密作为机密供其他组件使用

## Kubernetes 监控：ServiceMonitor

Grafana Agent Flow 持续引入[监控 Kubernetes 集群](https://grafana.com/blog/2023/05/03/grafana-agent-v0.33-release-reusable-pipelines-monitoring-kubernetes-pods-and-more/?pg=blog&plcmt=body-txt)的能力。[prometheus.operator.servicemonitors](https://grafana.com/docs/agent/next/flow/reference/components/prometheus.operator.servicemonitors/?pg=blog&plcmt=body-txt)组件在 [prometheus.operator.podmonitors](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.operator.podmonitors/?pg=blog&plcmt=body-txt) 的基础上继续推进 Flow 的 Kubernetes 路径，让你能够发现并抓取 ServiceMonitor。

下面的示例把发现的 ServiceMonitor 限定为特定命名空间 `my-app` 中、带标签 `team=ops` 的那些：

```hcl
prometheus.operator.servicemonitors "services" {
    forward_to = [prometheus.remote_write.staging.receiver]
    namespaces = ["my-app"]
    selector {
        match_expression {
            key = "team"
            operator = "In"
            values = ["ops"]
        }
    }
}
```

## 支持 HashiCorp Vault

Agent 现在通过新的 [remote.vault](https://grafana.com/docs/agent/next/flow/reference/components/remote.vault/?pg=blog&plcmt=body-txt) 组件支持 [Vault](https://www.hashicorp.com/products/vault)。这让你可以把机密存放在安全的集中位置，并在需要时把它们传给任何受信任的 Flow 组件。

下面的示例从 Vault 读取，并用 Vault 中的机密作为用户名与密码。

```hcl
local.file "vault_token" {
  filename  = "/var/data/vault_token"
  is_secret = true
}

remote.vault "remote_write" {
  server = "https://prod-vault.corporate.internal"
  path   = "secret/prometheus/remote_write"

  auth.token {
    token = local.file.vault_token.content
  }
}

metrics.remote_write "prod" {
  remote_write {
    url = "https://onprem-mimir:9009/api/v1/push"
    basic_auth {
      username = remote.vault.remote_write.data.username
      password = remote.vault.remote_write.data.password
    }
  }
}
```

## 感谢社区！

Grafana Agent v0.34 包含来自 Grafana Labs 之外的重要贡献。社区成员贡献了 exporter、在 issue 上提供了帮助，并活跃于 Agent 的 Slack 频道。

我们要特别感谢 [Jan-Otto Kröpke](https://github.com/jkroepke/)。Jan 在 Grafana Agent Slack 频道里持续发声，也是代码库的贡献者。这包括以下贡献：

- 新增 [prometheus.exporter.windows](https://grafana.com/docs/agent/next/flow/reference/components/prometheus.exporter.windows/?pg=blog&plcmt=body-txt) 并将其更新到最新版本
- 为 /debug/pprof 增加开关
- 为 River 标准库新增 [coalesce](https://grafana.com/docs/agent/next/flow/reference/stdlib/coalesce/?pg=blog&plcmt=body-txt)

## 进一步了解 Grafana Agent

关于最新版本的更多信息，请参阅我们的 [Grafana Agent 文档](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt)，或查看 [Grafana Agent 升级指南](https://grafana.com/docs/agent/latest/static/upgrade-guide/?pg=blog&plcmt=body-txt)。

一如既往，我们很希望听到你的声音，欢迎来我们的 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=grafana-agent-v0-34-release-extended-kubernetes-monitoring-support-for-hashicorp-vault-and-more&plcmt=in-text) 工作区，或直接查看 [Grafana Agent 仓库](https://github.com/grafana/agent)。期待你的评论与反馈！

---

## 总结

**关键结论**

- v0.34 通过新增若干 exporter，继续推进 Grafana Agent Flow 与 Grafana Agent static 模式之间的功能对齐
- v0.34 新增组件包括
- Grafana Agent v0.34 现已可用！

**行文脉络**

- Grafana Agent Flow 新组件
- Kubernetes 监控：ServiceMonitor
- 支持 HashiCorp Vault
- 感谢社区！
- 进一步了解 Grafana Agent

*（本段由正文结构与核心要点自动整理。）*

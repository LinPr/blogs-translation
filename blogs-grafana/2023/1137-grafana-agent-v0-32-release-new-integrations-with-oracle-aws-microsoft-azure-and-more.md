# Grafana Agent v0.32 发布：新增 Oracle、AWS、Microsoft Azure 等集成

> 原文标题：Grafana Agent v0.32 release: New integrations with Oracle, AWS, Microsoft Azure, and more
> 原文链接：https://grafana.com/blog/grafana-agent-v0-32-release-new-integrations-with-oracle-aws-microsoft-azure-and-more/
> 发布日期：2023-03-14

---

## 核心要点

- Grafana Agent v0.32 发布，新增 Oracle Database、MS SQL Server、AWS CloudWatch Metrics、Azure Monitor Metrics、GCP Cloud Monitoring Metrics 五类集成。
- 更关键的信号是 Flow 正式脱离 beta：这个 2022 年秋季引入的配置模式，在 v0.32 中达到 100% OpenTelemetry 兼容，并可通过 OTLP 驱动应用的 metrics、logs、traces。
- 一批已有 exporter 也补齐了 Flow 组件形态：apache、consul、github、process、redis 共 5 个 `prometheus.exporter.*` 组件。
- 破坏性变更集中在命名和入口：`EXPERIMENTAL_ENABLE_FLOW` 被移除，改用 `AGENT_MODE=flow agent run <river 配置路径>`；`prometheus.integration.*` 统一改名为 `prometheus.exporter.*`，并去掉了 `_exporter` 后缀。
- 32 位 ARMv6 构建的 Flow UI 支持被临时移除，计划在下个版本恢复。

## 导读

这是一篇发布说明，但真正值得关注的是 Flow 的状态变化：它从「实验性的可选配置模式」变成「正式可用的、与 OTel 完全兼容的配置模式」。文章用清单的方式列出了 v0.32 新增的集成、新增的 Flow 组件，以及一节破坏性变更——对已经在用 Agent 的团队来说，最后一节才是升级前必须读的部分。文末的 Firefox 进程监控示例则演示了 Flow 用引用串联组件的写法。

---

[Grafana Agent v0.32](https://github.com/grafana/agent/releases/tag/v0.32.0) 现已发布！

这个版本为 Grafana Agent 带来了一批新的集成，以及面向 Grafana Agent Flow 的新组件，让你能轻松监控关键基础设施。

我们也很高兴地宣布，Flow 不再处于 beta 阶段。Flow [于去年秋天推出](https://grafana.com/blog/2022/09/29/introducing-programmable-pipelines-with-grafana-agent-flow/?pg=grafana-agent-v0-32-release-new-integrations-with-oracle-aws-microsoft-azure-and-more&plcmt=in-text)，是一种新的配置模式，让 Grafana Agent 更易用、也更强。在本次发布中，Flow 让 Grafana Agent 与 [OpenTelemetry](https://grafana.com/oss/opentelemetry/?pg=blog&plcmt=body-txt)（OTel）100% 兼容，从而支持由 OTel 的 metrics、logs、traces 驱动、由 OpenTelemetry Protocol（OTLP）传输的应用可观测性。

本文会深入介绍 Grafana Agent v0.32 里的所有最新变化。

> 💡 **译注**：Flow 的配置语言叫 River，用「组件 + 引用」组装流水线，写法和 OTel Collector 的 pipeline 概念相近但语法更接近 HCL。Agent 此前有静态 YAML 和 Flow 两套配置模式，Flow 转正意味着官方推荐的写法从「照着 YAML 抄示例」转向「声明组件、用引用连线」，也让 Collector 生态的 receiver / processor / exporter 心智可以平移过来。

## 新增集成

本次发布新增了若干集成。现在你可以监控：

- Oracle Database：使用内置的 [oracledb\_exporter](https://grafana.com/docs/agent/latest/configuration/integrations/oracledb-config/?pg=blog&plcmt=body-txt)
- MS SQL Server：使用 [mssql 集成](https://grafana.com/docs/agent/latest/configuration/integrations/mssql-config/?pg=blog&plcmt=body-txt)
- AWS CloudWatch Metrics：使用 [cloudwatch\_exporter](https://grafana.com/docs/agent/latest/configuration/integrations/cloudwatch-exporter-config/?pg=blog&plcmt=body-txt)
- Azure Monitor Metrics：使用 [azure\_exporter](https://grafana.com/docs/agent/latest/configuration/integrations/azure-exporter-config/?pg=blog&plcmt=body-txt)
- GCP Cloud Monitoring Metrics：使用 [gcp\_exporter](https://grafana.com/docs/agent/latest/configuration/integrations/gcp-exporter-config/?pg=blog&plcmt=body-txt)

## 新增 Flow 组件

除了上面这些新集成，Grafana Agent v0.32 还为已有的 exporter 增加了一批 Flow 组件：

- [prometheus.exporter.apache](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.apache/?pg=blog&plcmt=body-txt)
- [prometheus.exporter.consul](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.consul/?pg=blog&plcmt=body-txt)
- [prometheus.exporter.github](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.github/?pg=blog&plcmt=body-txt)
- [prometheus.exporter.process](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.process/?pg=blog&plcmt=body-txt)
- [prometheus.exporter.redis](https://grafana.com/docs/agent/latest/flow/reference/components/prometheus.exporter.redis/?pg=blog&plcmt=body-txt)

近期我们还会加入更多 Flow 组件，敬请期待！在那之前，可以在[文档](https://grafana.com/docs/agent/latest/flow/reference/components/?pg=grafana-agent-v0-32-release-new-integrations-with-oracle-aws-microsoft-azure-and-more&plcmt=in-text)中了解 Grafana Agent Flow 现有的组件。

我们还准备了一批 [Grafana Agent Flow 教程](https://grafana.com/docs/agent/latest/flow/tutorials/?pg=grafana-agent-v0-32-release-new-integrations-with-oracle-aws-microsoft-azure-and-more&plcmt=in-text)供参考。你也可以看看 [Grafana Agent Flow 文档](https://grafana.com/docs/agent/next/flow/?pg=grafana-agent-v0-32-release-new-integrations-with-oracle-aws-microsoft-azure-and-more&plcmt=in-text)，或直接读[配置语言参考](https://grafana.com/docs/agent/latest/flow/config-language/?pg=grafana-agent-v0-32-release-new-integrations-with-oracle-aws-microsoft-azure-and-more&plcmt=in-text)，对它有更完整的认识。

## 用 Flow 监控 Firefox 的系统占用

借助 `prometheus.exporter.process` 组件，我们可以监控 Firefox 占用了多少系统资源（以及什么时候该放手、干脆把那些标签页关掉）。

下面这个 Flow 管道先把 `prometheus.exporter.process` 组件配置起来，再把数据送到 Grafana Cloud。

*注意：`prometheus.exporter.process` 组件只能在支持 procfs 的系统上运行，也就是类 Unix 操作系统。*

```
// contains the api key to write to Grafana Cloud
local.file "metrics_writer_key" {
  filename  = "<file>"
  is_secret = true
}

prometheus.exporter.process "example" {
  matcher {
    comm = ["firefox-bin"]
  }
  track_threads  = false
}

prometheus.scrape "default" {
  targets     = prometheus.exporter.process.example.targets
  forward_to = [prometheus.remote_write.default.receiver]
}

prometheus.remote_write "default" {
  endpoint {
    url = "<url>"

    basic_auth {
      username = "<user>"
      password = local.file.metrics_writer_key.content
    }
  }
}
```

各组件按引用串成一条管道：

![Flow 管道：exporter 暴露 targets，scrape 抓取后通过 forward_to 交给 remote_write，最后用 basic_auth 授权写入 Grafana Cloud；箭头上的标注就是连接两端的字段名。](/images/posts/grafana/1137-grafana-agent-v0-32-release-new-integrations-with-oracle-aws-microsoft-azure-and-more/01-flow-pipeline.svg)

> 💡 **译注**：这段配置最能说明 Flow 的「引用」模型——`prometheus.scrape` 的 `targets` 直接指向 `prometheus.exporter.process.example.targets`，`forward_to` 指向 remote_write 的 receiver，组件之间靠表达式引用连成有向图，而不是靠顺序或全局变量。所以改采集目标只需要改引用的一端，不会像静态 YAML 那样在几处重复同一份地址。

## 进一步了解 Grafana Agent

关于本次发布的更多信息，请参阅 [Grafana Agent 文档](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt)，或查看 [Grafana Agent 升级指南](https://grafana.com/docs/agent/v0.32/upgrade-guide/?pg=blog&plcmt=body-txt)。

请注意本次发布中的一些[破坏性变更](https://github.com/grafana/agent/blob/v0.32.0/CHANGELOG.md#breaking-changes)，包括：

- 用于以 Flow 模式运行 Agent 的 `EXPERIMENTAL_ENABLE_FLOW` 已被移除（v0.30 中已预告）。请改用 `AGENT_MODE=flow agent run <path to river config>`。
- 部分 Flow 组件已与其父级块合并，以减少块的嵌套层级。
- 此前以 `prometheus.integration.*` 为前缀的 Flow 组件已重命名为 `prometheus.exporter.*`。为了去掉冗余，这些组件同时去掉了 `_exporter` 后缀。例如，内嵌 `apache_exporter` 的组件现在叫 `prometheus.exporter.apache`。
- 32 位 ARMv6 构建的 Flow UI 支持已被临时移除。这些产物预计在下个版本重新支持。

更多信息请参阅 [Grafana Agent 文档](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt)。

和往常一样，我们很乐意听到你的反馈，欢迎来 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=grafana-agent-v0-32-release-new-integrations-with-oracle-aws-microsoft-azure-and-more&plcmt=in-text) 聊聊，或直接看 [Agent 仓库](https://github.com/grafana/agent)。期待你的评论与建议！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 和 dashboard 最省事的方式。我们提供慷慨的永久免费额度，以及适配各种场景的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- v0.32 的定位是「Flow 转正」：新增的 5 个集成、5 个 Flow 组件都是配套动作，真正的分水岭是 Flow 不再是 beta。
- 100% OTel 兼容意味着 Agent 可以当作 Collector 用，OTLP 成为一等公民；这对已经在写 OTel pipeline 的团队最有吸引力。
- 升级前先读破坏性变更：`EXPERIMENTAL_ENABLE_FLOW` 已删除，启动方式改成 `AGENT_MODE=flow`；组件前缀从 `prometheus.integration.` 迁到 `prometheus.exporter.`，并去掉 `_exporter` 后缀，旧配置需要逐条改。
- `prometheus.exporter.process` 依赖 procfs，只适用于类 Unix 系统，跨平台部署时要提前排除。
- 32 位 ARMv6 上暂时没有 Flow UI，但采集能力本身不受影响。
- 一句话：这是一次「换默认写法」的发布，功能增量温和，迁移成本集中在配置。

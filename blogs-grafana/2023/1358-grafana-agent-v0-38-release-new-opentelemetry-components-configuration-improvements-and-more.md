# Grafana Agent v0.38 发布：新的 OpenTelemetry 组件、配置改进等等

> 原文标题：Grafana Agent v0.38 release: new OpenTelemetry components, configuration improvements, and more
> 原文链接：https://grafana.com/blog/grafana-agent-v0-38-release-new-opentelemetry-components-configuration-improvements-and-more/
> 发布日期：2023-11-30

---


## 核心要点

- Grafana Agent v0.38 赶在假日季之前上架了！
- Grafana Labs 的精灵们一直在悄悄打磨 Grafana Agent，带来 50 多项更新供全体 SRE 与开发者使用 —— 无论你在这份名单上是好孩子还是坏孩子
- v0.38 为 Flow 模式下的日志收集带来改进
- 此外，我们改进了 loki.write 组件中 Write-Ahead Log（WAL）的实现，增加了在崩溃或重启时重放未发送数据的支持，并启用了 WAL 压缩
- 其中包括新特性、改进、bug 修复，以及若干显著的易用性变化

## 导读

[Grafana Agent v0.38](https://github.com/grafana/agent/releases/tag/v0.38.0) 赶在假日季之前上架了！🧑‍🎄（全文分 5 个小节展开。）

---

Grafana Labs 的精灵们一直在悄悄打磨 Grafana Agent，带来 50 多项更新供全体 SRE 与开发者使用 —— 无论你在这份名单上是好孩子还是坏孩子。其中包括新特性、改进、bug 修复，以及若干显著的易用性变化。

你可以查看 [CHANGELOG](https://github.com/grafana/agent/blob/v0.38.0/CHANGELOG.md) 获取完整变更列表，以及我们的[升级指南](https://grafana.com/docs/agent/v0.38/flow/release-notes/?pg=grafana-agent-v0-38-release-new-opentelemetry-components-configuration-improvements-and-more&plcmt=in-text)了解破坏性变更，不过这里先说几个亮点。

## 新的 OpenTelemetry 组件等等

在最新版本中，我们很高兴为 Grafana Agent Flow 模式引入新的 OpenTelemetry 组件。

在这个版本里，你现在可以用 `otelcol.processor.filter` 通过 OpenTelemetry Transformation Language（OTTL）过滤 OTLP 数据，也可以用 `otelcol.receiver.vcenter` 接收来自 VMware vCenter 的遥测数据。

此外，你可以用 `pyroscope.ebpf` 组件对 Python 应用做 profiling，而 `loki.write` 带来了新的基于队列的客户端，能把日志发送到多个 Grafana Loki 实例而不产生任何阻塞行为。

## 配置改进

Grafana Agent v0.38 还包含两项对 Grafana Agent Flow 配置的改进。

River —— Grafana Agent Flow 模式使用的[配置语言](https://grafana.com/docs/agent/latest/flow/config-language/?pg=grafana-agent-v0-38-release-new-opentelemetry-components-configuration-improvements-and-more&plcmt=in-text) —— 现在支持用反引号（`）书写的 Go 风格[原始字符串](https://grafana.com/docs/agent/latest/flow/config-language/expressions/types_and_values/?pg=grafana-agent-v0-38-release-new-opentelemetry-components-configuration-improvements-and-more&plcmt=in-text#raw-strings)。再也不用猜那个恶心正则过滤器需要多少个反斜杠来[转义](https://grafana.com/docs/agent/latest/flow/config-language/expressions/types_and_values/?pg=grafana-agent-v0-38-release-new-opentelemetry-components-configuration-improvements-and-more&plcmt=in-text#strings)了！


```
//  before
stage.match {
    selector = "{app=\"my-app\"} |~ \"name=(\\\\w+)\\\\s\""
    …
}

// after
stage.match {
    selector = `{app="my-app"} |~ "name=(\w+)\s"`
    …
}
```

另外，用 `[]` 访问对象中不存在的键现在会返回 null 值，而不是产生错误。配合 coalesce 函数，你可以用这一点构建更健壮的 pipeline。

下面的例子展示了这个新功能，以及如何用 `remote.kubernetes.secret` 组件在 secret 不存在时回落到另一组凭据。


```
remote.kubernetes.secret "credentials" {
    name      = "prometheus"
    namespace = "grafana-agent"
}

prometheus.remote_write "default" {
    endpoint {
        url = "https://prometheus-prod-01-eu-west-0.grafana.net/api/prom/push"

        basic_auth {
            username = coalesce(nonsensitive(remote.kubernetes.secret.credentials.data["username"]), env("PROM_USERNAME"))
            password = coalesce(remote.kubernetes.secret.credentials.data["password"], "defaultpassword")
        }
    }
}
```

## 更好的日志收集

v0.38 为 Flow 模式下的日志收集带来改进。

我们改进了 `loki.source.kubernetes` 与 `loki.source.podlogs` 对滚动日志文件的检测。我们还为这两个实验性组件启用了集群化，让你直接通过 Kubernetes API 获得更简单、更可扩展的日志收集体验。

此外，我们改进了 `loki.write` 组件中 Write-Ahead Log（WAL）的实现，增加了在崩溃或重启时重放未发送数据的支持，并启用了 WAL 压缩。

## 可扩展的 Flow 图

最后，最新版本通过提升慢组件存在时图求值（graph evaluation）的韧性，改进了 Grafana Agent Flow 的大规模部署。

拥有缓慢的服务发现端点，或多个抓取目标周期性超时，将不再影响其他并行运行的 pipeline。

## 进一步了解 Grafana Agent

本次发布就到这里！来自 Grafana Labs 的 Grafana Agent 团队祝假日季愉快，敬请期待更多消息！

想进一步了解最新版本中的其他特性，请参考我们的 [Grafana Agent 文档](https://grafana.com/docs/agent/v0.37/?pg=blog&plcmt=body-txt)或查看 [Grafana Agent 升级指南](https://grafana.com/docs/agent/v0.37/static/upgrade-guide/?pg=blog&plcmt=body-txt)。

一如既往，我们很想听到你的声音，欢迎来我们的 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=grafana-agent-v0-38-release-new-opentelemetry-components-configuration-improvements-and-more&plcmt=in-text) 逛逛，或直接看 [Grafana Agent 仓库](https://github.com/grafana/agent)。期待你的评论与反馈！

下图示意本次发布在 Flow 图求值上的韧性改进：

```
  改进前：慢组件阻塞整张图
  ┌──────────────────────────────────────────────────────┐
  │  graph evaluation（串行推进，互相等待）                 │
  │                                                      │
  │  discovery.http ──▶ scrape ──▶ remote_write          │
  │       (超时 60s)      │             │                │
  │                       │             │                │
  │  discovery.dns  ──────┘             │                │
  │       (响应慢)                      ▼                │
  │                          其他并行 pipeline 也被拖慢   │
  └──────────────────────────────────────────────────────┘

  改进后：慢组件只影响自身分支
  ┌──────────────────────────────────────────────────────┐
  │                                                      │
  │  discovery.http ──✗ 超时 ──▶（仅此分支延迟）           │
  │                                                      │
  │  discovery.dns  ──▶ scrape ──▶ remote_write   ✓ 正常  │
  │                                                      │
  │  其他 pipeline ────────────────────────────── ✓ 正常  │
  └──────────────────────────────────────────────────────┘
```

对于有数百个抓取目标的环境，单个慢端点导致全局卡顿是常见故障模式，这次改动正是针对它。

> 💡 **译注**：River 中的「原始字符串」（raw string，用反引号包裹）与 Go 语言的同名概念一致：反斜杠不再具有转义含义，因此正则里的 `\w`、`\s` 可以原样书写。这对 LogQL 的 `|~` 正则过滤尤其重要，因为过去每层引号都要翻倍转义，写法既易错又难读。注意反引号内不能包含反引号字符本身。

*如果你还没用 Grafana Cloud —— 上手可观测性最省事的方式 —— [现在就注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)，享受不限量的指标、日志、trace 与用户、长期保留，以及全部 Enterprise 插件。*

---

## 总结

**关键结论**

- Grafana Agent v0.38 赶在假日季之前上架了！
- Grafana Labs 的精灵们一直在悄悄打磨 Grafana Agent，带来 50 多项更新供全体 SRE 与开发者使用 —— 无论你在这份名单上是好孩子还是坏孩子
- v0.38 为 Flow 模式下的日志收集带来改进

**行文脉络**

- 新的 OpenTelemetry 组件等等
- 配置改进
- 更好的日志收集
- 可扩展的 Flow 图
- 进一步了解 Grafana Agent

*（本段由正文结构与核心要点自动整理。）*

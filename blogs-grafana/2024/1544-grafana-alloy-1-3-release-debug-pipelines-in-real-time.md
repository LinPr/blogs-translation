# Grafana Alloy 1.3 发布：实时调试数据管道

> 原文标题：Grafana Alloy 1.3 release: Debug pipelines in real time
> 原文链接：https://grafana.com/blog/grafana-alloy-1-3-release-debug-pipelines-in-real-time/
> 发布日期：2024-08-06

---


## 核心要点

- Grafana Alloy 1.3 来了！
- 访问 <http://localhost:12345/ 打开 UI
- 它内置支持 OpenTelemetry 与 Prometheus 两种遥测格式的原生管道，并沿用此前在 Grafana Agent Flow 中引入的组件、代码与概念
- 这个新版本引入了实时调试（live debugging），增强了关键组件（Alloy 的构建块）上的调试能力
- 该特性允许你实时监控数据管道，从而快速

## 导读

[Grafana Alloy 1.3](https://github.com/grafana/alloy/releases/tag/v1.3.0) 来了！（全文分 3 个小节展开。）

---

Alloy [今年早些时候](https://grafana.com/blog/2024/04/09/grafana-alloy-opentelemetry-collector-with-prometheus-pipelines/?pg=grafana-alloy-1-3-release-debug-pipelines-in-real-time&plcmt=in-text)首次推出，它是我们的 OpenTelemetry Collector 开源发行版。它内置支持 OpenTelemetry 与 Prometheus 两种遥测格式的原生管道，并沿用此前在 Grafana Agent Flow 中引入的组件、代码与概念。

这个新版本引入了[实时调试（live debugging）](https://grafana.com/docs/alloy/v1.3/troubleshoot/debug/?pg=grafana-alloy-1-3-release-debug-pipelines-in-real-time&plcmt=in-text)，增强了关键[组件](https://grafana.com/docs/alloy/latest/get-started/components/?pg=grafana-alloy-1-3-release-debug-pipelines-in-real-time&plcmt=in-text)（Alloy 的构建块）上的调试能力。该特性允许你实时监控数据管道，从而快速：

- 可视化数据转换过程
- 识别并隔离错误
- 分析管道行为

实时调试让排障更高效，并对数据流提供更深入的洞察，从而帮你简化开发与优化流程。

## 配置实时调试

实时调试默认关闭，以免意外展示敏感的遥测数据。你可以通过把[实时调试](https://grafana.com/docs/alloy/v1.3/reference/config-blocks/livedebugging/?pg=grafana-alloy-1-3-release-debug-pipelines-in-real-time&plcmt=in-text)配置块加入配置来启用它：

```alloy
livedebugging {
  enabled = true
}
```

由于该特性属于实验性功能，你需要把稳定性级别设为 `experimental`：

```bash
alloy run config.alloy --stability.level experimental
```

访问 <http://localhost:12345/> 打开 UI。在某个组件页面上点击 **Live Debugging** 按钮即可为该组件开启一个会话。

你可以滚动浏览、过滤并对数据采样。也可以用暂停/恢复功能以及 **Clear** 按钮来管理数据流。

本版本中支持实时调试的组件有：

- `loki.process`
- `loki.relabel`
- `otelcol.processor`
- `otelcol.receiver`
- `prometheus.relabel`

> **注意：** `otelcol.processor` 与 `otelcol.receiver` 都包含所有对应的组件。

## 逐步构建你的管道

在上一版 Alloy 中，你必须把整条管道都建好、再去查数据库，期望遥测数据以预期的格式送达。但有了实时调试，你可以增量添加组件，并在把数据发往云端之前先验证它是否符合预期。

观看下面的视频，进一步了解如何借助实时调试构建管道。第一个视频演示如何用 Alloy 把 Prometheus 指标发送到 Grafana Cloud。

而如果你使用 OpenTelemetry，第二个视频将展示如何从应用接收 OpenTelemetry Protocol（OTLP）指标，并借助实时调试把它们发送到 Grafana Cloud。

## 进一步了解 Grafana Alloy

想了解最新版本中其他特性的更多内容，请参考我们的 [Grafana Alloy 文档](https://grafana.com/docs/alloy/v1.3/?pg=grafana-alloy-1-3-release-debug-pipelines-in-real-time&plcmt=in-text)。

一如既往，我们很乐意听到你的声音，欢迎来我们的 [Grafana Labs 社区 Slack](https://slack.grafana.com/?pg=grafana-alloy-1-3-release-debug-pipelines-in-real-time&plcmt=in-text)，或直接查看 [Alloy 仓库](https://github.com/grafana/alloy)。期待你的评论与反馈！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、追踪、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

下图示意实时调试在管道中的插入位置，以及它如何替代「整条建完再查库」的旧流程：

```
  旧流程（Alloy 1.2 及更早）：只能端到端猜
  ┌────────┐   ┌────────┐   ┌────────┐   ┌────────┐   ┌──────────┐
  │ 全部   │──▶│ 全部   │──▶│ 全部   │──▶│ 全部   │──▶│ 查数据库 │
  │ 组件   │   │ 组件   │   │ 组件   │   │ 组件   │   │ 数据对不对？│
  └────────┘   └────────┘   └────────┘   └────────┘   └──────────┘
        ▲                                                    │
        └──────────── 不对 → 全量重来，无法定位是哪一步 ──────┘

  新流程（Alloy 1.3 实时调试）：逐段验证
  ┌────────┐   ┌────────────┐   ┌────────┐   ┌────────┐
  │ 组件 A │──▶│ 组件 B     │──▶│ 组件 C │──▶│ 发云端 │
  └────────┘   │ Live Debug │   └────────┘   └────────┘
               │ ▸ 暂停/恢复│
               │ ▸ 过滤     │  ← 在此观察数据形态
               │ ▸ 采样     │
               │ ▸ Clear    │
               └────────────┘
                     ▲
                     │  仅在这些组件页可用（1.3）
   ┌─────────────────┴──────────────────────────────────┐
   │ loki.process   loki.relabel   prometheus.relabel   │
   │ otelcol.processor（含全部子组件）                  │
   │ otelcol.receiver （含全部子组件）                  │
   └────────────────────────────────────────────────────┘
```

> 💡 **译注**：两点值得留意。其一，实时调试**默认关闭**并非因为它是实验特性（实验性另有 `--stability.level experimental` 控制），而是因为它会把真实的遥测数据——可能含敏感信息——直接呈现在浏览器 UI 里。生产环境若要开启，应配合 `--server.http.listen-addr` 绑定到 localhost 或加访问控制。其二，Alloy 的「实验性」是**分级门控**的：配置块写了 `enabled = true` 还不够，启动时还得显式传 `--stability.level experimental`，这是 Alloy 有意设计的双保险，防止实验特性悄悄进入生产。

---

## 总结

**关键结论**

- Grafana Alloy 1.3 来了！
- 访问 <http://localhost:12345/ 打开 UI
- 它内置支持 OpenTelemetry 与 Prometheus 两种遥测格式的原生管道，并沿用此前在 Grafana Agent Flow 中引入的组件、代码与概念

**行文脉络**

- 配置实时调试
- 逐步构建你的管道
- 进一步了解 Grafana Alloy

*（本段由正文结构与核心要点自动整理。）*

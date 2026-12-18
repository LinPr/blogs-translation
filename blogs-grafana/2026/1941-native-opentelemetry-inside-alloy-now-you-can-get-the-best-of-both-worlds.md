# Alloy 内建原生 OpenTelemetry：现在你可以两全其美

> 原文标题：Native OpenTelemetry inside Alloy: Now you can get the best of both worlds
> 原文链接：https://grafana.com/blog/native-opentelemetry-inside-alloy-now-you-can-get-the-best-of-both-worlds/
> 发布日期：2026-03-12

---


## 核心要点

- 它已经迅速成为交付 metrics、logs、traces 乃至 profiles 的新统一标准
- 在后续迭代中，我们会把打磨两个引擎之间的运营一致性（operational parity）作为优先事项，以便提供清晰的迁移路径
- 而如果你在用 Alloy 处理 Prometheus metrics，默认引擎里的一流支持依然可以继续使用
- 作为这次更新的一部分，我们在今后把 Alloy 称为 collector 时引入了一些新术语
- 自从我们将近两年前推出 Alloy 以来，它就把 Prometheus 原生能力与对 OpenTelemetry 生态不断增长的支持结合了起来

## 导读

我们是 OpenTelemetry 的坚定支持者，它已经迅速成为交付 metrics、logs、traces 乃至 profiles 的新统一标准。它是 [Alloy](https://grafana.com/docs/alloy/latest/?pg=native-opentelemetry-inside-alloy-now-you-can-get-the-best-of-both-worlds&plcmt=in-text) 的关键组成部分——我们广受欢迎的遥测 agent——但我们也清楚，有些用户更希望获得更"原味"（vanilla）的 OpenTelemetry 体验。（全文分 5 个小节展开。）

---

这就是为什么从 [v1.14.0](https://github.com/grafana/alloy/releases/tag/v1.14.0) 开始，Alloy 内含了一个实验性的 OpenTelemetry 引擎，让你可以用标准的上游 collector YAML 配置 Alloy，并运行我们内嵌的 collector 发行版。该功能需要主动开启（opt-in）且完全向后兼容，因此除非你启用 OpenTelemetry 引擎，否则现有的 Alloy 配置不会发生任何变化。

这是我们让 Alloy 更 OpenTelemetry 原生（OpenTelemetry-native）的众多步骤中的第一步，确保用户既能获得 OpenTelemetry 标准的收益与可靠性，也能[享受 Alloy 已有的优势](https://grafana.com/blog/alloy-one-year/?pg=native-opentelemetry-inside-alloy-now-you-can-get-the-best-of-both-worlds&plcmt=in-text)。

## 关于术语的说明

作为这次更新的一部分，我们在今后把 Alloy 称为 collector 时引入了一些新术语。以下是本文中会出现的一些术语与定义：

- **Engine（引擎）**：实例化组件与 pipeline 的运行时。Alloy 现在提供两个引擎：默认（既有）引擎与 OpenTelemetry 引擎。
- **Alloy config syntax（Alloy 配置语法）**：既有的 Alloy 原生配置格式（许多 Alloy 用户已经熟悉）。
- **Collector YAML**：上游 OpenTelemetry Collector 使用的配置格式，由 OpenTelemetry 引擎使用。
- **Alloy engine extension（Alloy 引擎扩展）**：一个自定义扩展，让 Alloy 组件在 OpenTelemetry 运行时下可用。

## 为什么这很重要

自从我们将近两年前[推出 Alloy](https://grafana.com/blog/grafana-alloy-opentelemetry-collector-with-prometheus-pipelines/?pg=native-opentelemetry-inside-alloy-now-you-can-get-the-best-of-both-worlds&plcmt=in-text) 以来，它就把 Prometheus 原生能力与对 OpenTelemetry 生态不断增长的支持结合了起来。Alloy 构建在久经考验的 Prometheus 工作流之上，提供[精选组件](https://grafana.com/docs/alloy/latest/reference/components/?pg=native-opentelemetry-inside-alloy-now-you-can-get-the-best-of-both-worlds&plcmt=in-text)，这些组件包含性能优化，并与 Grafana 的可观测性栈紧密集成。

今天，Alloy 已经把大量上游 [OpenTelemetry Collector 组件](https://grafana.com/docs/alloy/latest/reference/components/otelcol/?pg=native-opentelemetry-inside-alloy-now-you-can-get-the-best-of-both-worlds&plcmt=in-text)与它自己的 Prometheus 原生组件一起打包和封装，提供一个把开放标准与面向生产的增强融合起来的精选发行版。

OpenTelemetry 引擎在此基础上进一步扩展，解锁更广泛的上游 OpenTelemetry Collector 组件，并让 Alloy 能够端到端运行原生 OpenTelemetry pipeline。

有了这个新引擎，pipeline 用标准的 OpenTelemetry Collector YAML 定义，让团队可以用与上游 collector 相同的格式和语义配置 Alloy。这使复用既有配置、跨环境保持可移植性变得更容易，同时仍能利用 Alloy 的运营优势和它与 Grafana Cloud 的集成。

而且，你可以在不对现有 Alloy 配置做任何改动的情况下试用这个新引擎。

## 本次发布包含什么

实验性的 OpenTelemetry 引擎通过 Alloy CLI 中新增的 `otel` 子命令呈现，让你直接调用新引擎。我们在首个版本中也一并提供了 Alloy 引擎扩展。

该扩展让你可以在定义 OpenTelemetry 引擎 pipeline 的 collector YAML 之外，再用 Alloy 配置语法指定一个默认引擎 pipeline。这样一来，你可以在单个 Alloy 实例中并行运行两条彼此独立的 pipeline。于是，你无需拆除或迁移现有工作负载就能试用 OpenTelemetry 引擎的特性——两个引擎可以并排运行。

这个初始实验版本聚焦于交付 OpenTelemetry 运行时体验与核心扩展功能。在后续迭代中，我们会把打磨两个引擎之间的运营一致性（operational parity）作为优先事项，以便提供清晰的迁移路径。

## 这对现有 Alloy 用户意味着什么

除非你主动开启，否则什么都不会变！

你当前的 Alloy 部署与工作流完全保持现状。如果你想试验，可以在[这里](https://grafana.com/docs/alloy/latest/set-up/otel_engine/?pg=native-opentelemetry-inside-alloy-now-you-can-get-the-best-of-both-worlds&plcmt=in-text)找到一些上手示例。如果你已经在跑默认引擎工作负载，也可以利用 Alloy 引擎扩展，让基于 OpenTelemetry 引擎的 pipeline 与基于默认引擎的 pipeline 并行运行。

而如果你在用 Alloy 处理 Prometheus metrics，默认引擎里的一流支持依然可以继续使用。

> 注意：在我们持续统一格式与行为的过程中，两个引擎的默认端口与日志格式可能略有差异。

## 路线图与预期

我们正在努力缩小两个引擎在能力与稳定性上的差距——包括 [Fleet Management](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/?pg=native-opentelemetry-inside-alloy-now-you-can-get-the-best-of-both-worlds&plcmt=in-text) 与支持类辅助工具等方向——以便客户无论选择哪个引擎都能获得一致的运营体验。

我们欢迎早期用户就生产可用性所需的组件与行为提出反馈；你的输入会帮助塑造前进路径。如果遇到问题或有疑问，请在 [Alloy 仓库](https://github.com/grafana/alloy)提交 issue，并打上 `opentelemetry engine` 标签。

把这项能力交到客户手中、并跟随你们的反馈迭代，让我们非常兴奋。试一试，告诉我们你需要什么，帮我们把这个引擎做到生产可用！

下图示意单个 Alloy 实例内两个引擎并行的结构：

```
                    ┌─────────────────── Alloy 实例 ───────────────────┐
                    │                                                 │
   Alloy config     │   ┌──────────────────┐                          │
   syntax ─────────▶│   │ 默认引擎         │  Prometheus 原生组件     │
                    │   │ (default engine) │  + 精选 otelcol 组件     │
                    │   └────────┬─────────┘                          │
                    │            │                                    │
                    │            │  Alloy engine extension            │
                    │            │  （把 Alloy 组件暴露给 OTEL 运行时）│
                    │            ▼                                    │
   Collector YAML   │   ┌──────────────────┐                          │
   ────────────────▶│   │ OpenTelemetry    │  上游 OTEL Collector     │
   （otel 子命令）  │   │ 引擎             │  组件全集                │
                    │   └──────────────────┘                          │
                    └─────────────────────────────────────────────────┘
```

> 💡 **译注**：这次改动本质上是**把一个 agent 拆成"运行时 + 配置方言"两层**。过去 Alloy 只有一种运行时和一种配置语法，OpenTelemetry 组件是以 `otelcol.*` 形式被"包装"进 Alloy 的组件模型里；现在多了一个真正的 OTEL 运行时，可以直接吃上游 collector YAML。值得注意的是"并行运行"（side-by-side）这个设计：它把迁移成本降到了最低——不需要拆掉现有工作负载，就能在同一个进程里试跑原生 pipeline，这对已经在生产上跑 Alloy 的团队尤其重要。代价也很明确：两个引擎在默认端口与日志格式上暂时不一致，说明"运营一致性"还没完成，实验阶段不宜直接承载关键路径。社区反馈要用 `opentelemetry engine` 标签，也说明维护者希望把这类问题集中收敛。

---

## 总结

**关键结论**

- 它已经迅速成为交付 metrics、logs、traces 乃至 profiles 的新统一标准
- 在后续迭代中，我们会把打磨两个引擎之间的运营一致性（operational parity）作为优先事项，以便提供清晰的迁移路径
- 而如果你在用 Alloy 处理 Prometheus metrics，默认引擎里的一流支持依然可以继续使用

**行文脉络**

- 关于术语的说明
- 为什么这很重要
- 本次发布包含什么
- 这对现有 Alloy 用户意味着什么
- 路线图与预期

*（本段由正文结构与核心要点自动整理。）*

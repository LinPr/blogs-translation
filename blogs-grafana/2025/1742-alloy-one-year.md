# Grafana Alloy 一周年：我们的 OpenTelemetry Collector 发行版有哪些新东西、未来还有什么

> 原文标题：Grafana Alloy at 1: What's new and what's next for our OpenTelemetry Collector distribution
> 原文链接：https://grafana.com/blog/alloy-one-year/
> 发布日期：2025-05-09

---


## 核心要点

- 500 个组织在发布两周内采用了 Alloy，四个月后 Alloy 的采用量超过了 Grafana Agent（Static 与 Flow 模式）
- 使总数超过 50 个。其中包括我们前两个由社区成员实现并维护的社区组件：Datadog Exporter 与 Splunk HEC exporter
- 今天，Grafana Cloud 上使用 Alloy 的组织数量比使用 Agent Static 的约多 3 倍
- 在正式可用不到两个月后，各组织目前用 Fleet Management 远程管理着约 30000 个 Collector
- 在 Alloy 1.3 版本中我们加入了实时调试，支持对数据 pipeline 做实时监控

## 导读

[发布至今已有一年](https://grafana.com/blog/2024/04/09/grafana-alloy-opentelemetry-collector-with-prometheus-pipelines/?pg=alloy-one-year&plcmt=in-text)——Grafana Alloy，我们的 OpenTelemetry Collector 发行版，内置 Prometheus pipeline，并支持指标、日志、Trace 与 profile。（全文分 2 个小节展开。）

---

OpenTelemetry 正迅速成为遥测数据采集、处理与投递的行业标准，而我们致力于让 Alloy 成为最好的遥测数据 Collector，无论你是否搭配 Grafana Cloud 使用。

事实上，我们非常高兴地看到，在近期 OpenTelemetry 社区的一次 [DevEx 调研](https://opentelemetry.io/blog/2025/devex-survey/)中，Alloy 成为使用量仅次于上游 OpenTelemetry Collector 的 Collector 发行版！

我们也直接听到了用户的成功故事。

“OpenTelemetry 是我们可观测性战略的核心，而 Alloy 是我们遥测的一站式商店，”Tarbell Management Group 的 IT 系统工程师 Brian Gates 说，“我们把它部署在从收银机到 Kubernetes 环境的每一处，确保各平台的可靠性。”

但我们绝没有躺在功劳簿上。本文中，我们将回顾发布以来一直在做的事，并预览路线图上一些令人兴奋的更新。那我们开始吧！

## 回顾：我们迄今达成了什么

Alloy 是我们“大帐篷（big tent）”理念付诸实践的绝佳例子——它被设计为支持来自不同供应商、跨越广泛行业与用例的异构数据源。它把我们十年来通过 Grafana Agent（Alloy 的前身）支持 Prometheus 兼容指标的经验，与一个为支撑最新开放标准而构建的、基于 OpenTelemetry 的框架结合起来。

结果是一个易用、且足够灵活以满足你当下与未来需求的 Collector。无论你在观测基础设施、应用还是两者兼有，Alloy 都能随你一起扩展，你也可以随需求变化把技术栈中的其它部分接进来。此外，它还开箱即带企业级特性，例如面向大规模生产的原生集群能力，以及内置的 Vault 支持以增强安全性。

初始发布一年后，以下只是我们达成的一部分里程碑：

- 500 个组织在发布两周内采用了 Alloy，四个月后 Alloy 的采用量超过了 Grafana Agent（Static 与 Flow 模式）。
- 今天，Grafana Cloud 上使用 Alloy 的组织数量比使用 Agent Static 的约多 3 倍。
- 目前全球有超过 525000 个活跃 Alloy 实例——而且还在增长。
- 我们为 Alloy 新增了 18 个 [OTel 组件](https://grafana.com/docs/alloy/latest/reference/components/otelcol/?pg=blog&plcmt=body-txt)，使总数超过 50 个。其中包括我们前两个由社区成员实现并维护的[社区组件](https://grafana.com/docs/alloy/latest/get-started/community_components/?pg=blog&plcmt=body-txt)：Datadog Exporter 与 Splunk HEC exporter。
- 我们为 Alloy 做了八次小版本发布。得益于向后兼容保证，用户能够放心升级，从 v1.0 到 v1.8 使用同一份配置
- 在 [/opentelemetry-collector](https://github.com/open-telemetry/opentelemetry-collector) 与 [/opentelemetry-collector-contrib](https://github.com/open-telemetry/opentelemetry-collector-contrib) 仓库中，Grafana Labs 员工总共做出超过 3100 次贡献。其中包括我们在上游 [Datadog receiver](https://grafana.com/blog/2024/06/18/translate-datadog-metrics-into-otlp-with-the-opentelemetry-collector-and-grafana-alloy/?pg=alloy-one-year&plcmt=in-text) 上的工作，我们随即把它引入到 Alloy 中。

接下来，我们看看你今天就能在 Alloy 中使用的一些独特能力。

### OpenTelemetry 与 Prometheus 的原生 pipeline

根据我们的[第三届年度可观测性调研](https://grafana.com/blog/2025/03/25/observability-survey-takeaways/?pg=blog&plcmt=body-txt#the-growing-ubiquity-of-prometheus-and-opentelemetry)，如今近四分之三的组织在某种程度上同时使用 Prometheus 与 OpenTelemetry，而且大多数都在增加对两个项目的投入。显然，需要一个能同时服务 Prometheus 与 OpenTelemetry 两个社区的 Collector，而 Alloy 正是为此设计。

例如，你可以用 [OpenTelemetry 配置](https://grafana.com/docs/alloy/latest/set-up/migrate/from-otelcol/?pg=blog&plcmt=body-txt#run-an-opentelemetry-collector-configuration)与 [OpenTelemetry 组件](https://github.com/grafana/alloy/blob/main/docs/developer/add-otel-component.md)搭配 [OpenTelemetry pipeline](https://grafana.com/docs/grafana-cloud/send-data/alloy/collect/opentelemetry-data/?pg=blog&plcmt=body-txt)，把 Alloy 当作 OpenTelemetry Collector 运行。或者，你也可以用 [Prometheus pipeline](https://grafana.com/docs/grafana-cloud/send-data/alloy/collect/prometheus-metrics/?pg=blog&plcmt=body-txt)运行 Alloy。Alloy 还包含在两种信号类型之间转换的组件，既可为了合规，也可帮你利用两个生态各自的独特优势。

*组件（Component）*是 Alloy 的构建块，每个组件只执行单一任务，例如获取密钥或抓取 Prometheus 指标。最广泛使用的 Alloy 组件横跨 Prometheus、OpenTelemetry 与 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)。不断丰富的组件意味着更大的灵活性。例如，随着最近在 Alloy 中加入 [OpenTelemetry filelog receiver](https://grafana.com/docs/alloy/latest/reference/components/otelcol/otelcol.receiver.filelog/?pg=blog&plcmt=body-txt)，你现在可以按自己偏好的方式，构建 Loki 风格的日志 pipeline，也可以构建 OpenTelemetry 原生的日志 pipeline。

### 从其它 OpenTelemetry Collector 发行版迁移到 Alloy

找到合适的工具来采集、处理与导出遥测数据并不容易。每个人需求不同，而这些需求会随着可观测性策略变化而改变。这常常导致组织运行多个 Collector，增加复杂度并提高出错概率。

所以，如果你还没准备好完全切换到 Alloy，或者担心再引入一个工具，我们让[从其它 OpenTelemetry Collector 发行版迁移](https://grafana.com/docs/alloy/latest/set-up/migrate/from-otelcol/?pg=blog&plcmt=body-txt#run-an-opentelemetry-collector-configuration)变得更容易。你可以直接使用现有的 OpenTelemetry Collector 配置，无需任何修改就能试用 Alloy。

我们让 Alloy 跟进 OpenTelemetry Collector 的发布，但并非所有可用的 OpenTelemetry 组件都已打包进 Alloy（原因很充分——上游有 200 多个 receiver、exporter、connector 与 extension）。如果你发现现有 OpenTelemetry 配置中有元素默认不在 Alloy 中，你可以[添加任何组件](https://github.com/grafana/alloy/blob/main/docs/developer/add-otel-component.md)，只要它存在于上游 OpenTelemetry Collector 仓库。

### 用 Alloy 做调试

遥测是可观测性的命脉，但如果数据不能准确、及时地送达，又有什么用？在 Alloy 1.3 版本中我们[加入了实时调试](https://grafana.com/blog/2024/08/05/grafana-alloy-1.3-release-debug-pipelines-in-real-time/?pg=alloy-one-year&plcmt=in-text)，支持对数据 pipeline 做实时监控。这有助于可视化数据转换、识别与隔离错误、分析 pipeline 行为，从而更轻松地排障并简化开发与优化流程。

1.8 版本中新增的 live graph 进一步增强了这一点，让你以动态方式看到遥测数据在组件之间的流动。

另一项进展是 Alloy 1.5 中加入的[支持包（support bundle）](https://grafana.com/docs/alloy/latest/troubleshoot/support_bundle/?pg=blog&plcmt=body-txt)。支持包是一个压缩文件，包含运行中 Alloy 实例的信息，可作为排障时的基础信息。这对气隙（airgapped）环境尤其有帮助——此类环境在提支持工单时很难提供诊断信息。

### 在 Grafana Cloud 中远程管理 Alloy

规模化运营可观测性是真挑战，尤其当你要跨不同部门与环境管理数百甚至数千个遥测 Collector 时。我们构建了 [Fleet Management](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/introduction/?pg=blog&plcmt=body-txt)，为你提供一个集中式界面，监控所有 Collector 的健康状况、按属性分配配置 pipeline，并在整个 fleet 中远程更新配置。

实践中，这意味着不再需要逐台登录机器，也不需为每个环境维护巨型配置文件；对 Grafana Cloud 用户来说，Fleet Management 把一切收拢到一处。在[正式可用](https://grafana.com/blog/2025/03/12/telemetry-pipeline-management-at-any-scale-fleet-management-in-grafana-cloud-is-generally-available/?pg=alloy-one-year&plcmt=in-text)不到两个月后，各组织目前用 Fleet Management 远程管理着约 30000 个 Collector。

## 展望：未来一年及以后我们兴奋的事

我们很期待你试用那些让 Alloy 脱颖而出的较新特性，但我们还没做完。下面快速看看接下来的方向。

### 与 OpenTelemetry 进一步对齐

今年早些时候，OpenTelemetry 社区共同定义了"什么是 OpenTelemetry Collector 发行版"，目标是确保各组织能根据不同需求轻松从一个发行版切换到另一个。该定义的核心是**能运行 OpenTelemetry 配置文件**，以及**让用户能添加额外兼容组件**的方式。

作为 OpenTelemetry 的活跃贡献者与支持者，我们承诺与这一定义对齐。虽然 Alloy 有自己的强大配置语法，但我们正投入改进转换器的性能——这些转换器让你能直接运行 OpenTelemetry Collector 的 YAML 文件，从而在既有配置上构建（而且如果你决定切换，这些投入也能随你走）。我们会继续努力，确保这条路径可用于生产，包括完善文档。

### 改进调试与配置体验

为运维者提供出色的调试体验是 Alloy UI 的核心，我们未来计划扩展可用工具，帮你排障并改进配置，这让我们很兴奋。

一项即将到来的增强是**诊断（diagnosis）**特性，它会分析你的 pipeline，识别错误与警告，并基于最佳实践给出优化配置的建议。随着你的 Alloy 配置演进、在 pipeline 中用上更多组件与能力，你可以用这个特性检查某组件基于其连接关系是否配置错误、识别是否缺少推荐组件，或快速看出数据是否没有按预期从某个组件流出。

我们还计划把 Alloy 的 live graph 体验带到 Fleet Management 用户界面。这意味着当前只能从本地服务器访问的 Alloy 高级调试特性将可在 Grafana Cloud 中使用，助力规模化的 pipeline 排障。

### Fleet Management

说到 Fleet Management，我们还有一些令人兴奋的更新在路上，帮助 Grafana Cloud 用户更轻松、更大规模地管理 Collector。新特性包括回滚、可复用的配置块与 pipeline、基于 Git 的工作流，以及面向子组的 RBAC 支持。

我们还在探索早期支持 [Open Agent Management Protocol（OpAMP）](https://opentelemetry.io/docs/specs/opamp/)，这可能让你在 Fleet Management 中管理其它类型的 OpenTelemetry Collector。

### Grafana Agent 生命周期终止

正如我们在发布 Alloy 时宣布的，Grafana Agent 将于 2025 年 11 月 1 日生命周期终止（EOL）。距今约六个月，现在正是迁移到 Alloy、享受过去一年所有改进的好时机。如果你不确定从哪开始，请看我们详细的[迁移指南](https://grafana.com/docs/alloy/latest/set-up/migrate/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册！*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)

---

下图示意 Alloy 的组件化 pipeline 结构与迁移路径：

```
 输入的三种形态                     统一为「组件 + pipeline」
 ┌──────────────────┐                    ┌─────────────────────────┐
 │ OTel Collector   │── 直接复用 YAML ──▶│  otelcol.* 组件         │
 │   YAML 配置      │                    │  （receiver / processor │
 └──────────────────┘                    │   / exporter）          │
 ┌──────────────────┐                    │          │              │
 │ Prometheus       │── prometheus.* ───▶│          ▼              │
 │   scrape 配置    │                    │  转换组件（信号互转）   │
 └──────────────────┘                    │          │              │
 ┌──────────────────┐                    │          ▼              │
 │ Loki 风格日志    │── loki.* / filelog▶│   导出到目标后端        │
 └──────────────────┘                    └─────────────────────────┘
                                                  │
                   ┌──────────────────────────────┴───────────┐
                   ▼                                          ▼
          Grafana Cloud Fleet Management              自建后端
          （按属性下发配置、远程更新、回滚）
```

> 💡 **译注**："大帐篷（big tent）"是 Grafana 对 Alloy 定位的一句总结：它不想在 Prometheus 与 OpenTelemetry 之间选边，而是**同时**提供两套原生 pipeline，并提供组件做信号互转。这在现实中很有用——很多组织既有 Prometheus 抓取的存量指标，又有新接入的 OTLP 数据，中间需要 prometheus → otlp 之类的转换来统一后端存储。

> 💡 **译注**：`support bundle` 这个设计值得单独点出。气隙环境（airgapped）里机器不联网，运维无法把日志上传到云端，但又确实需要官方支持——于是把所有诊断需要的信息（配置、版本、组件状态、缓冲区情况）打包成一个离线文件。这类"为不可联网环境设计的可诊断性"在企业软件里常被忽略，这里是一个正面例子。

> 💡 **译注**：`OpAMP`（Open Agent Management Protocol）是 OpenTelemetry 正在标准化的"管理面协议"，用来远程下发配置、控制 agent 生命周期、收集其健康状态——相当于把 Fleet Management 这类功能标准化。若 Alloy 支持它，意味着 Fleet Management 有机会从"只能管 Alloy"扩展成"能管任何说 OpAMP 的 Collector"，这对混合使用多个发行版的组织价值很大。

---

## 总结

**关键结论**

- 500 个组织在发布两周内采用了 Alloy，四个月后 Alloy 的采用量超过了 Grafana Agent（Static 与 Flow 模式）
- 使总数超过 50 个。其中包括我们前两个由社区成员实现并维护的社区组件：Datadog Exporter 与 Splunk HEC exporter
- 今天，Grafana Cloud 上使用 Alloy 的组织数量比使用 Agent Static 的约多 3 倍

**行文脉络**

- 回顾：我们迄今达成了什么
- 展望：未来一年及以后我们兴奋的事

*（本段由正文结构与核心要点自动整理。）*

# VictoriaMetrics 异常检测（Anomaly Detection）2025 年有什么新东西

> 原文标题：What’s new in VictoriaMetrics Anomaly Detection (2025)
> 原文链接：https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2025/
> 发布日期：2026-02-03

---


## 核心要点

- 除了 bug 修复与性能提升之外，下面是 2025 年完成的清单
- Stateful 模式通过在配置中设置 restore_state 配置项启用（该配置项最早在 v1.24.0 引入）
- 上一篇：H2’24 更新
- 2025 年更新 —— 你正在读这篇
- 下一篇：Q1’26 更新

## 导读

距离上一期「What's New」系列已经有一段时间了，所以我尽量写得简短但信息密度高一些。

---

敬请期待后续关于[异常检测](https://victoriametrics.com/tags/anomaly-detection/)的内容。

**系列文章：**

- 上一篇：[H2’24 更新](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2024-q3/)
- **2025 年更新 —— 你正在读这篇**
- 下一篇：[Q1’26 更新](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2026-q1/)

### 引言

先给不熟悉的朋友做个介绍：[VictoriaMetrics Anomaly Detection（vmanomaly）](https://victoriametrics.com/products/enterprise/anomaly-detection/) 是我们面向企业客户提供的异常检测产品。它帮助团队从 [VictoriaMetrics](https://docs.victoriametrics.com/victoriametrics/)、[VictoriaLogs](http://docs.victoriametrics.com/victorialogs/) 或 [VictoriaTraces](https://docs.victoriametrics.com/victoriatraces/) 中获取的类时序数据（纯指标，或从消息派生的指标）里，发现行为上的意外变化，从而简化告警规则的编写与维护、提升信号可靠性并降低运维开销。[更多 vmanomaly 介绍见文档](https://docs.victoriametrics.com/anomaly-detection/)。

VictoriaMetrics Anomaly Detection 这一年相当高产，大量用户反馈对产品演进的走向产生了重要影响。**所以首先：衷心感谢所有提供反馈的用户！**

我们在方方面面都做了改进：核心功能、易用性、性能、可视化，以及 AI 集成。除了 bug 修复与性能提升之外，下面是 2025 年完成的清单。

你也可以查看我们的[社区 Meetup 中关于 vmanomaly 2025 更新的章节](https://www.youtube.com/watch?v=yuZ_JkOx1uo&t=3523s)，那里有对关键特性与改进的视频总览，重点覆盖 [UI](#ui)、[MCP server](#mcp-server) 以及其他重要更新。

### Stateful 模式

引入 [Stateful 模式](https://docs.victoriametrics.com/anomaly-detection/components/settings/#state-restoration)的目的是**保障运行连续性并优化资源使用**。这意味着如果发生中断，`vmanomaly` 可以通过持久化并恢复自身状态（包括异常检测模型实例与训练数据）在多次运行之间快速「接上之前发生的事」，从而避免必须从头重新训练模型。Stateful 部署还可以配合[配置热重载](https://docs.victoriametrics.com/anomaly-detection/components/#hot-reload)使用，这样你就可以修改 scheduler、model 或数据，并**在不中断服务的情况下看到效果** —— 能复用的会复用，改动的会生效。

Stateful 模式通过在配置中设置 `restore_state` [配置项](https://docs.victoriametrics.com/anomaly-detection/components/settings/#state-restoration)启用（该配置项最早在 [v1.24.0](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1240) 引入）。

**典型使用场景**：

- 规模较大的异常检测部署，需要在重启前后保持状态与持久化，可靠性与连续性至关重要，而从头重新拟合模型代价高昂。
- 需要为[在线（online）](https://docs.victoriametrics.com/anomaly-detection/faq/#online-models)（增量更新）模型保持连续性的场景，避免在累积状态中丢失已学习到的模式。

在 Kubernetes 上通过 [VictoriaMetrics Operator](https://docs.victoriametrics.com/operator/resources/vmanomaly/) 部署时，如果配置了持久化存储与高可用，operator 会为 `vmanomaly` 使用 StatefulSet。

最佳实践方面，升级时请务必参考[兼容性矩阵](https://docs.victoriametrics.com/anomaly-detection/migration/#compatibility-matrix)与 [changelog](https://docs.victoriametrics.com/anomaly-detection/changelog/)，以免发生意外的数据丢失。

> 💡 **译注**：**Stateful 模式** 的核心是「把模型实例与训练数据落盘」。异常检测模型（尤其 online 类型）依赖历史累积的状态来判断「现在是否异常」，如果进程重启后状态清零，就会有一段「冷启动」期只能重新训练或给出不可靠结果。`restore_state` 让进程重启等价于「暂停后继续」，而不是「重来一遍」。

### 热重载（Hot Reloading）

如上所述，[热重载](https://docs.victoriametrics.com/anomaly-detection/components/#hot-reload)让你无需重启服务就能修改配置。这对停机代价高或不可接受的大型部署尤其有用。同时还有一个不错的副作用：你可以顺手覆盖[日志级别](https://docs.victoriametrics.com/anomaly-detection/components/settings/#logger-levels)，把某些组件（如 service、scheduler 或 reader）的日志量压下来，在不重启服务的情况下排障。

修改日志级别会触发一次短路检查（short-circuit check），因此新日志级别几乎立即生效。此外，热重载在无状态（stateless）与有状态（stateful）两种模式下都可用，但**生产环境推荐使用 [stateful 模式](https://docs.victoriametrics.com/anomaly-detection/components/settings/#state-restoration)**，因为它带来连续性、资源优化等一系列好处。

下图示意热重载时的配置生效路径：

```
┌────────────────────────────────┐
│ config 文件发生变化            │
│  · 监听器检测到变更            │
│  · 解析 + 校验新配置           │
│  · 校验通过：应用变更（不重启）│
│  · 校验失败：保留旧配置并报错  │
│ 可复用：模型实例保持不动       │
│ 需重建：scheduler / reader     │
│ 顺带生效：日志级别立即调整     │
└────────────────────────────────┘
```

### 迁移

随着 `vmanomaly` 部署不断演进、变得更复杂并开始支持状态，我们新增了[专门页面](https://docs.victoriametrics.com/anomaly-detection/migration/)，用于迁移到最新版本的 `vmanomaly`。页面涵盖关键变更、兼容性注意事项，以及确保平滑过渡的最佳实践，并分别针对[有状态](https://docs.victoriametrics.com/anomaly-detection/migration/#stateful-mode)与[无状态](https://docs.victoriametrics.com/anomaly-detection/migration/#stateless-mode)运行模式给出[兼容性矩阵](https://docs.victoriametrics.com/anomaly-detection/migration/#compatibility-matrix)和不兼容变更（breaking changes）清单。

作为迁移流程的一部分，我们加入了 [dry-run 模式](https://docs.victoriametrics.com/anomaly-detection/migration/#dry-run)，方便校验配置。现在你可以在不真正应用变更的前提下，检查迁移或升级到更新版本时哪些模型会丢失。这对大型部署尤其有用，因为你希望确保升级或改配置时不发生非预期变化。

你也可以借助 [MCP server](https://github.com/VictoriaMetrics-Community/mcp-vmanomaly) 获取迁移相关问题的答案，它可以分析你的配置并给出迁移建议。详见[下文](#mcp-server)。

### 高可用与可扩展性

为了保障持续运行与容错，`vmanomaly` 现在支持[高可用（HA）部署](https://docs.victoriametrics.com/anomaly-detection/scaling-vmanomaly/#high-availability)与[水平扩展（HS）](https://docs.victoriametrics.com/anomaly-detection/scaling-vmanomaly/#horizontal-scalability)策略，其基础是把[全局配置](https://docs.victoriametrics.com/anomaly-detection/scaling-vmanomaly/#global-configuration)按分片（sharding）拆成[子配置](https://docs.victoriametrics.com/anomaly-detection/scaling-vmanomaly/#sub-configuration)。这样多个 `vmanomaly` 实例可以接收同一份全局配置，但各自只处理数据、模型或 scheduler 的一个子集，从而提升容错能力与负载分布。

在 [Docker](https://docs.victoriametrics.com/anomaly-detection/scaling-vmanomaly/#docker)、[Docker Compose](https://docs.victoriametrics.com/anomaly-detection/scaling-vmanomaly/#docker-compose) 或 [Kubernetes helm chart](https://docs.victoriametrics.com/anomaly-detection/scaling-vmanomaly/#helm-charts) 上搭建 HA 与 HS 部署的细节，请参考[部署选项设置](https://docs.victoriametrics.com/anomaly-detection/scaling-vmanomaly/#deployment-options)。

相应的[自监控指标](https://docs.victoriametrics.com/anomaly-detection/components/monitoring/#startup-metrics)通过 `vmanomaly_config_entities` 指标提供，`scope` label 可取 `shard` 或 `total`，便于追踪每个分片的负载与整体容量。

```
┌──────────────────────────────┐
│ 全局 config                  │
│  · 所有实例同一份            │
│  · 按子配置（sub-config）分片│
└──────┬───────────────────────┘
       ▼
┌──────────────────────────────┐
│ shard 1  ...  shard N        │
│ vmanomaly     vmanomaly      │
│ 各自处理数据子集             │
└──────┬───────────────────────┘
       ▼
┌──────────────────────────────┐
│ vmanomaly_config_entities    │
│  scope=shard / scope=total   │
└──────────────────────────────┘
```

### 新数据源

`vmanomaly` 现在通过 `VictoriaLogs` [reader](https://docs.victoriametrics.com/anomaly-detection/components/reader/#victorialogs-reader) 支持更多异常检测输入数据源，让用户可以监控日志派生（log-derived）与 trace 派生（traces-derived）的指标。这扩展了适用范围，使其能处理超出 `VictoriaMetrics` 或 `Prometheus` 时序指标之外的更广泛数据源，包括 VictoriaLogs 与 VictoriaTraces。

在实现上，它利用 `VictoriaLogs` / `VictoriaTraces` 的 `/select/stats_query_range` 端点拉取 Prometheus 兼容的指标，再交给异常检测使用。

切换到日志派生指标非常简单，只需在[服务配置](https://docs.victoriametrics.com/anomaly-detection/components/)里改 `reader` 类型，并把查询语言相应地换成 `LogsQL`：

```
# other config settings, like schedulers, models, etc.
reader:
  type: vlogs
  queries:
    # good baseline series to detect drops/spikes without depending on any schema
    ingestion_volume:
      expr: * | stats count() as logs
      step: 5m
    ingestion_rate:
      expr: * | stats rate() as logs_per_sec
      step: 5m
    # catches “new sources exploded”/“sources disappeared”.
    active_streams:
      expr: * | stats count_uniq(_stream) as active_streams
      step: 3m
    # other LogsQL | stats pipe queries ...
  # other vm-like reader settings
```

可以在我们的公开 playground 上用演示用的日志派生指标数据试用这个新数据源：<https://play-vmanomaly.victoriametrics.com/logs/>。

### 可视化

为了改善用户体验、让异常检测配置与结果更容易管理，我们引入了若干可视化工具：

#### UI

我们发布了 [UI](https://docs.victoriametrics.com/anomaly-detection/ui/)，帮助用户更高效地可视化与管理异常检测配置与结果。UI 提供直观的界面，可浏览已检测到的异常、以向导式引导配置模型、做回测（backtesting），并把生成的配置与告警规则复制到生产环境。

使用示例见[相关文档](https://docs.victoriametrics.com/anomaly-detection/ui/#example-usage)，详细指南见[此处](https://docs.victoriametrics.com/anomaly-detection/ui/)。

UI 未来还会加入更多功能，例如在 UI 内直接与 [MCP server](#mcp-server) 做对话式交互，用 AI 辅助生成配置并管理 UI 状态，敬请期待 2026 年的更新！

可在公开 playground 用演示数据访问 UI：<https://play-vmanomaly.victoriametrics.com/metrics/>；或按照[访问指南](https://docs.victoriametrics.com/anomaly-detection/ui/#accessing-the-ui)访问运行中 vmanomaly 实例的 `/vmui/` 端点。

#### 异常分数仪表盘（Anomaly Score Dashboard）

除了已有的、把 `vmanomaly` 当服务观测的[自监控仪表盘](https://docs.victoriametrics.com/anomaly-detection/self-monitoring/#grafana-dashboard)，我们还发布了一个用于探索异常的 Grafana 仪表盘，并附上[相应使用说明](https://docs.victoriametrics.com/anomaly-detection/presets/#grafana-dashboard)。现在新部署可以直接用一个现成的仪表盘来观察全局与单指标的异常统计，也可以把它作为按需改造的基础。

你可以[从 Grafana Cloud 下载该仪表盘](https://grafana.com/grafana/dashboards/22922-victoriametrics-vmanomaly-anomaly-statistics/)，或在 Grafana 中直接通过 ID `22922` 导入。

### 公开 Playground

由于 `vmanomaly` 是纯企业版产品，我们希望给用户一条更省事的试用路径，不需要先拿到 license、再搭一整套企业环境。因此我们上线了[公开 playground](https://play-vmanomaly.victoriametrics.com/)，用户可以用演示数据体验 `vmanomaly`，这些数据分别取自我们自己的 metrics、logs 与 traces playground。这样用户可以动手探索 `vmanomaly` 的绝大多数特性与能力。

这些 playground 已经预填了 [UI 默认状态](https://docs.victoriametrics.com/anomaly-detection/ui/#default-state)，方便直接开始探索。模型参数、数据范围、输入查询都已设好，作为实验的起点。点「Execute Query」即可看输入，点「Detect Anomalies」即可看结果。

Playground 链接（区别只在 `/metrics/`、`/logs/`、`/traces/` 路径）：

- Metrics playground - <https://play-vmanomaly.victoriametrics.com/metrics/>
- Logs playground - <https://play-vmanomaly.victoriametrics.com/logs/>
- Traces playground - <https://play-vmanomaly.victoriametrics.com/traces/>

### MCP Server

在 VictoriaMetrics 与 MCP 成功集成的基础上，我们发布了[面向 vmanomaly 的 MCP server](https://github.com/VictoriaMetrics-Community/mcp-vmanomaly)，为用户提供 **AI 辅助交互**能力。它可以帮助完成与 `vmanomaly` 相关的多种任务，包括但不限于：

- **配置生成**：根据用户需求与最佳实践生成初始配置文件。同时，借助配置校验工具，它还可以用来修复粘贴进来的配置中的问题。
- **告警规则建议**：根据用户定义的条件建议并校验告警规则。
- **迁移辅助**：分析现有配置，并给出迁移到更新版本 `vmanomaly` 的建议。
- **服务健康检查**：基于 `vmanomaly` 实例的指标诊断常见问题并给出修复建议。
- **文档与学习**：回答关于 `vmanomaly` 特性、用法与最佳实践（例如如何融入领域知识）的问题，并对集成的官方文档做全文检索。
- **所用版本**：只需向 MCP server 提问，就能知道你的环境里使用的 `vmanomaly` 及其 [UI](https://docs.victoriametrics.com/anomaly-detection/ui/) 是哪个[版本](https://docs.victoriametrics.com/anomaly-detection/changelog/)。

MCP server 可以用二进制、源码构建或 Docker 轻松部署。安装说明见[安装指南](https://github.com/VictoriaMetrics-Community/mcp-vmanomaly?tab=readme-ov-file#installation)，与 VS Code、JetBrains 等客户端集成的[配置说明见此处](https://github.com/VictoriaMetrics-Community/mcp-vmanomaly?tab=readme-ov-file#setup-in-clients)。

下面是与 MCP server 交互、根据用户需求给出配置建议的一个示例输出：

MCP server 后续会逐步获得更多功能与改进，敬请期待 2026 年的更新！

### 预测模式（Forecasting Mode）

好，这确实是收尾与未来计划之前的最后一点 —— 我们加入了[预测模式](https://docs.victoriametrics.com/anomaly-detection/faq/#forecasting)，作为现有异常检测模型的补充。它允许用户基于历史行为在**当前**时间戳上生成**未来的数据点**，可用于容量规划、趋势分析与主动式监控，其中告警规则可以用预测指标来丰富上下文。

> 💡 **译注**：「在当前时间戳生成未来的数据点」听起来有点反直觉，实际含义是把预测结果**右对齐到未来时间点**输出：查询 `now()` 就能拿到 `now()+1h`、`now()+1d` 的预测值。这样预测序列可以和真实序列画在同一张图上做对比，也便于用 `predict_linear` 之类的思路做容量预警。

### 接下来

2026 年我们有很多计划，包括但不限于：

- UI 内与 MCP server 的对话式交互，用于 AI 辅助的配置生成与管理。
- 新的异常检测模型，并改进现有模型以提升准确度与性能。
- 简化异常检测部署的上手、管理与维护。
- **动态** [preset](https://docs.victoriametrics.com/anomaly-detection/presets/)，支持指标子集发现（如 Kubernetes、VictoriaMetrics、node-exporter），以及 AI 辅助的智能化产物生成（配置、告警规则等）。
- [根因分析（Root-cause analysis）](https://en.wikipedia.org/wiki/Root-cause_analysis)，辅助做因果式的事件下钻。
- 与 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 集成，提供无缝的「异常检测即服务」体验。

敬请期待！

---

*我是 Fred Navruzov，此前在 Competera、Rozetka、TiltingPoint 等乌克兰及国际公司担任 Data Science Lead。自 2023 年起，我在 VictoriaMetrics 带领 Anomaly Detection 团队。*

---

## 总结

**关键结论**

- 除了 bug 修复与性能提升之外，下面是 2025 年完成的清单
- Stateful 模式通过在配置中设置 restore_state 配置项启用（该配置项最早在 v1.24.0 引入）
- 上一篇：H2’24 更新

*（本段由正文结构与核心要点自动整理。）*

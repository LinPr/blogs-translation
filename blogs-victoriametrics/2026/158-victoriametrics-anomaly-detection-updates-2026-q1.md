# VictoriaMetrics 异常检测有哪些新东西（2026 Q1）

> 原文标题：What's new in VictoriaMetrics Anomaly Detection (Q1 2026)
> 原文链接：https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2026-q1/
> 发布日期：2026-04-23

---


## 核心要点

- 8 个服务版本发布，从 v1.28.4 到 v1.29.3
- 7 次 UI 迭代，从 v1.4.1 到 v1.6.1，包含新特性、更简单的认证流程和 bug 修复
- 简单说，Q1'26 的发布也包含一大批针对模型、writer 吞吐以及 UI/server 组件的 bug 修复与资源优化
- Q1'26 更新 —— 你正在读这篇
- 下一篇：Q2'26 更新

## 导读

**摘要**：在 2026 Q1 这次更新里，VictoriaMetrics Anomaly Detection 与 vmanomaly 从一组强大的能力，演进成了一条对真实用户更顺滑的端到端工作流。本季度包含 8 个服务版本发布、7 次异常检测 UI 迭代、UI 内的 AI copilot 集成、面向 traces 的新公共 playground、更好的业务参数可视化、对降低误报的更强支持，以及一大批 bug 修复与资源优化。我们也会重点说明文档与配置方面的改进，让 vmanomaly 更容易被内部团队采用，并预告即将到来的 agentic skills、online 模型、根因分析、动态预设以及与 VictoriaMetrics Cloud 的集成。总体而言，这些异常检测更新聚焦于让跨 metrics、logs 和 traces 的异常检测更容易试用、调优、运维与改进。

---

接续我们的 [2025 更新](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2025/)，这里回顾 VictoriaMetrics Anomaly Detection 在 2026 Q1 的演进。

敬请期待关于[异常检测](https://victoriametrics.com/tags/anomaly-detection/)的后续内容。

**系列文章：**

- 上一篇：[2025 更新](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2025/)
- **Q1'26 更新 —— 你正在读这篇**
- 下一篇：[Q2'26 更新](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2026-q2/)

### 引言

给可能还不熟悉的朋友：[VictoriaMetrics Anomaly Detection（vmanomaly）](https://victoriametrics.com/products/enterprise/anomaly-detection/) 是我们面向企业客户提供的异常检测产品。它帮助团队发现类时间序列数据中的意外变化，无论这些数据来自 metrics、由 logs 派生的 metrics，还是由 traces 派生的 metrics。目标是简化告警、降低维护开销，并提升整个可观测性栈的信号质量。[从文档了解更多](https://docs.victoriametrics.com/anomaly-detection/)。

总体来看，2026 Q1 的重点不是某个单一的基础性发布，而是改进 [2025 回顾](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2025/) 中勾勒的整个 `vmanomaly` 工作流：更简单的产品上手、更好的 UI 人体工学、UI 内直接的 AI 辅助、更广的 playground 覆盖，以及更多与模型无关的工具来降低生产环境的误报。

> 💡 **译注**：vmanomaly 的工作方式是「**离线训练 + 在线打分**」：它按 scheduler 周期性地对每个 query 跑 ML 模型，产出一条条 `anomaly_score`，再把分数写回 VictoriaMetrics，与原始指标一起做 dashboard 和告警。因此它不改变原始数据，只是**在旁边多生成一条信号**——这也是后文说「异常检测提升的是信号质量，而不是清洗数据」的原因。

### Q1 亮点

本季度延续了 [2025 年](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2025/)确立的方向：

**让异常检测更容易试用、更容易运维，也更容易贴合真实场景——从 PoC 到生产**。

在 Q1'26，`vmanomaly` 交付了：

- 8 个服务版本发布，从 [`v1.28.4`](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1284) 到 [`v1.29.3`](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1293)
- 7 次 [UI](https://docs.victoriametrics.com/anomaly-detection/ui/) 迭代，从 [`v1.4.1`](https://docs.victoriametrics.com/anomaly-detection/ui/#v141) 到 [`v1.6.1`](https://docs.victoriametrics.com/anomaly-detection/ui/#v161)，包含新特性、更简单的认证流程和 bug 修复。
- [UI 内的 AI copilot 集成](#ui-内的-ai-辅助)，让助手能看到并操作当前 UI 状态，从而给出更好的建议与引导
- 第三个公共 [playground](https://docs.victoriametrics.com/anomaly-detection/ui/#playgrounds)，面向 **traces**，与此前已有的 metrics 与 logs playground 并列
- 一个**与模型无关**的新参数，用于通过[相对期望值的偏差](https://docs.victoriametrics.com/anomaly-detection/components/models/#minimal-relative-deviation-from-expected)降低误报
- 围绕配置中 `server` [部分](https://docs.victoriametrics.com/anomaly-detection/components/server/)的文档更新，用于为内部用户微调 UI 外观
- 一大批针对模型、writer 以及 UI/server 组件的 bug 修复与资源优化

更多细节可以看我们 [Q1'26 meetup](https://youtu.be/Q76cd8gUtvY?t=4920) 的视频回顾。

### UI 改进

[UI](https://docs.victoriametrics.com/anomaly-detection/ui/) 在 Q1'26 持续获得稳定改进。这一阶段的主线，是让回测（backtesting）与配置微调在日常使用中更顺滑：

- 对「Execute Query」与「Detect Anomalies」返回的 series 支持排序与过滤（点击图例里的「Table View」开关，或者把 `&legend_view=table` 加到 UI 的[默认状态](https://docs.victoriametrics.com/anomaly-detection/ui/#default-state)里）

- 异常连片（连续异常）现在被画成线段而不是离散点，让较长时间跨度的模式更容易被肉眼识别

- UI 现在支持使用 reader 侧的设置（凭证、TLS 等）去连接数据源，而此前这会导致必须在 UI 和数据源前面都部署 vmauth，只为让 UI 能连上它们。细节见[认证](https://docs.victoriametrics.com/anomaly-detection/ui/#authentication)章节。配置示例如下：

  ```
  server:
    path_prefix: '/vmanomaly'  # optional path prefix for all HTTP routes

    # see https://docs.victoriametrics.com/anomaly-detection/ui/#default-state section for details on constructing the value from UI state
    ui_default_state: '#/?anomaly_threshold=1.0&anomaly_consecutive=true&fit_window=3d'  # optional default UI state opened on /vmui/
    max_concurrent_tasks: 4  # maximum number of concurrent anomaly detection tasks processed by backend

    use_reader_connection_settings: true  # if set to true, UI will use connection settings from reader configuration below when connecting to data sources, allowing it to connect with the same credentials, TLS settings, etc. without requiring having vmauth in front of both UI and data sources.

  # other vmanomaly configuration sections, like reader, scheduler, models, etc.
  reader:
    datasource_url: %{DS_URL}
    user: %{DS_USER}
    password: %{DS_PASSWORD}
    # or
    # bearer_token: %{DS_BEARER_TOKEN}
    verify_tls: false
    # other reader settings
  ```

- 更好地可视化业务参数以及它们如何影响异常检测行为，例如检测方向（向上/向下的蓝色区域）、期望值，以及偏差阈值（期望值周围的黄色边界）。打开方式是在图例里切换「Business Arguments」选项，或者把 `&show_business_boundaries=true` 加到 UI 的[默认状态](https://docs.victoriametrics.com/anomaly-detection/ui/#default-state)里。

这延续了 [Q4'2025 引入的 UI 工作](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2025/#ui)，但重心从「UI 存在了」转向「基于真实用户的反馈，UI 正在变成一个更实用的日常工作流工具」。

### UI 内的 AI 辅助

Q1'26 最值得注意的新增之一，是 **[UI 内的 AI copilot](https://docs.victoriametrics.com/anomaly-detection/ui/#ai-assistance)**。从 [v1.29.3](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1293) 开始，copilot 能看到并操作当前 UI 状态，因此可以给出**在上下文中更合适**的建议：

- 模型及其超参数
- 用于回测的数据范围与 step 大小
- 调度设置
- 查询配置（使用最新的 MetricsQL 与 LogsQL 语法）

在做这些的同时，它还能提供完整的文档问答，包括 UI 元素与配置选项。

当连接到 [vmanomaly MCP server](https://github.com/VictoriaMetrics-Community/mcp-vmanomaly) 时，助手还可以使用[工具集](https://github.com/VictoriaMetrics/mcp-vmanomaly#toolset)，例如配置校验、文档问答，以及告警规则生成。

这是把 MCP 集成从独立的「高级用户工具」变成主产品工作流一部分的重要一步，**让所有用户都能受益于 AI 辅助，而不必在多个界面之间来回切换**。

下面是一个快速演示，展示它在按请求调整状态时，如何把 server 配置和当前 UI 状态都纳入考虑：

下图示意 copilot 在 UI 与 MCP server 之间如何取得上下文并回写配置：

```
  ┌──────────────────────────────────────────────────┐
  │ 用户：把 fit_window 改成 7d，异常阈值降到 0.8    │
  └──────────────────────────────────────────────────┘
                            │ 当前 UI 状态 + server 配置
                            ▼
  ┌──────────────────────────────────────────────────┐
  │ UI 内 copilot（AI assistant）                    │
  │   ├ 读取当前 state / 默认 state                  │
  │   └ 按需调用 MCP server 工具                     │
  └──────────────────────────────────────────────────┘
                            │ 生成建议 / 校验后的配置
                            ▼
  ┌──────────────────────────────────────────────────┐
  │ model 选择 · 回测区间与 step                     │
  │ 调度参数 · MetricsQL / LogsQL 查询               │
  └──────────────────────────────────────────────────┘
                            │ 应用
                            ▼
  ┌──────────────────────────────────────────────────┐
  │ UI 状态更新，图表与回测同步重算                  │
  └──────────────────────────────────────────────────┘
```

### 进一步降低误报

Q1'26 的另一个方向，是用简单的业务感知控制进一步降低误报。服务新增了一个[与模型无关的参数](https://docs.victoriametrics.com/anomaly-detection/components/models/#minimal-relative-deviation-from-expected)，用于处理**相对期望值的偏差**，与更宏观的努力相配合，让异常检测的判定更贴近业务意义，而不只是原始统计距离。对于**返回指标量级事先未知、即使很小的绝对偏差也可能很显著**的查询，以及机器学习部分产出的置信区间可能无法完整刻画指标预期波动的情形，这个参数尤其好用。

**示例用法（展开查看细节）**

**示例**：设想监控网站入向流量的场景，流量通常是*事先未知*的（从每秒几十到几千访客）。

- 用 `min_dev_from_expected` 设置*绝对*偏差阈值，在降低误报上效果可能不好：对低流量网站它要么太高，以致无法完全隐藏那些绝对数值小（但相对变化大）的偏差；要么太低，以致无法为高流量网站避免误报。
- 反过来，用 `min_rel_dev_from_expected` 设置*相对*阈值，例如 (20, 40) —— 就能确保流量变化不超过 20% 下降或 40% 上升时不被视为异常，即使它们超出了置信区间；从而减少那些「绝对偏差小但相对显著」的误报。

最小相对与绝对偏差阈值**可以组合使用以获得更好效果，也可以分别为向上与向下两个方向单独设置**。例如把 `min_dev_from_expected` 设为 (100, 0)、`min_rel_dev_from_expected` 设为 (20, 0)，就能确保在向下方向，偏差必须同时超过绝对 100 且相对 20% 才会被判为异常；而在向上方向没有设置最小偏差阈值，意味着任何超出机器学习模型上置信区间的增长都会被视为异常。

```
# other components like writer, schedulers, monitoring ...
reader:
  # ...
  queries:
    # the usage of min_rel_dev should reduce false positives here
    need_to_include_min_rel_dev: 
      expr: small_abs_values_metricsql_expression
    # min_rel_dev is not really needed here
    normal_behavior: 
      expr: no_need_to_exclude_small_deviations_metricsql_expression
models:
  zscore_with_min_rel_dev:
    class: 'zscore_online'
    z_threshold: 3
    min_rel_dev_from_expected: [10, 20]  # set different thresholds for both directions, meaning that relative deviations less than 10% when y < yhat and less than 20% when y > yhat won't be considered anomalous, even if they exceed confidence intervals, thus, reducing false positives for small absolute deviations that are relatively significant
    queries: ['need_to_include_min_rel_dev']  # use such models on queries where domain experience confirm usefulness
  zscore_wo_min_rel_dev:
    class: 'zscore_online'
    z_threshold: 3
    # if not set, equals to setting min_rel_dev_from_expected == 0 (meaning no filtering is applied)
    # min_rel_dev_from_expected: [0, 0]
    queries: ['normal_behavior']  # use the default where it's not needed
```

### 面向 Traces 的公共 Playground

在 [2025 年](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2025/#public-playground)，我们上线了公共 playground，让用户不必部署完整的企业版就能试用 `vmanomaly`。Q1'26 用第三个 playground 做了扩展，这次聚焦于由 traces 派生的 metrics。

公共 playground 现在覆盖：

- Metrics：<https://play-vmanomaly.victoriametrics.com/metrics/vmui/>
- Logs：<https://play-vmanomaly.victoriametrics.com/logs/vmui/>
- Traces：<https://play-vmanomaly.victoriametrics.com/traces/vmui/>

三者都暴露一个[预填好的默认 UI 状态](https://docs.victoriametrics.com/anomaly-detection/ui/#default-state)，让你打开 playground 就能立刻探索异常检测在示例数据上的表现。

访问新的 [playground 总览页](https://docs.victoriametrics.com/playgrounds/)，在一处查看 VictoriaMetrics 生态的所有 playground。

### 文档与配置打磨

Q1'26 也包含围绕配置中 `server` [部分](https://docs.victoriametrics.com/anomaly-detection/components/server/)的文档更新。现在为内部用户微调 UI 外观与相关行为更容易了。这对那些想用 `vmanomaly` 作为内部工具探索异常、却不一定要把所有细节暴露给最终用户的团队尤其有帮助——通过调整默认 UI 状态、设置合适的认证流程、路径前缀等等。

### Bug 修复与优化

并不是每项有用的季度改动都值得一个闪亮的大标题。简单说，Q1'26 的发布也包含一大批针对模型、writer 吞吐以及 UI/server 组件的 bug 修复与资源优化。

### 进行中的工作

我们有好几项在进行中的工作，预计将在接下来几周内发布，包括：

- `vmanomaly` 的 agentic skills，将成为[公共 skills 仓库](https://github.com/VictoriaMetrics/skills)的一部分

  在[这里](https://docs.victoriametrics.com/ai-tools/)可以看到 VictoriaMetrics 生态的 AI 工具实际清单
- 在让所有模型都变为 [online](https://docs.victoriametrics.com/anomaly-detection/components/models/#online-models)——即能从流式数据中学习、无需反复重训——的路上，一个兼具灵活性与更好资源效率的 online Prophet 类模型正在开发中，预计几周内发布，用来在配置中替换[离线 Prophet](https://docs.victoriametrics.com/anomaly-detection/components/models/#prophet)。这将让你**用单个模型覆盖更广的用例**，不必再在 Prophet 的灵活性与更基础的 online 模型的效率之间做选择。

### 接下来

2026 Q2–Q4 的路线图方向包括：

- 更新 `vmanomaly` MCP server 与 skills（一旦发布），以便更轻松的产品上手与跨产品交互
- 面向 Kubernetes、VictoriaMetrics、`node-exporter` 等数据源的动态预设，带 metric 子集发现能力，让你为常见用例（配置、告警规则等）在最重要的信号上点几下就搭好异常检测
- 根因分析，结合 logs、traces 与 metrics 辅助因果下钻
- 与 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 集成

敬请期待！

### 常见问题

**2026 Q1 VictoriaMetrics Anomaly Detection 的主要更新有哪些？** 在 2026 Q1，VictoriaMetrics Anomaly Detection 聚焦于让 vmanomaly 更容易试用、调优、运维并推进到生产。关键更新包括 8 个服务版本发布、7 次异常检测 UI 迭代、UI 内的 AI copilot 集成、面向 traces 的新公共 playground、用于降低误报的新控制项、文档改进，以及跨模型、writer、UI 与 server 组件的资源优化。

**vmanomaly 是什么？** vmanomaly 是 VictoriaMetrics 的异常检测服务。它用于扫描来自 VictoriaMetrics、VictoriaLogs 或 VictoriaTraces 的时间序列数据，并基于期望行为生成异常分数。这些异常分数随后可以存回 VictoriaMetrics，用于 dashboard、告警和下游可观测性工作流。目标是减少手工阈值调整，同时提升异常检测的可靠性。

**什么是异常检测机器学习？** 异常检测机器学习使用模型从时间序列数据中学习期望行为，然后识别偏离该预期模式的数据点。在 VictoriaMetrics Anomaly Detection 中，vmanomaly 持续对 metrics、由 logs 派生的 metrics 或由 traces 派生的 metrics 应用机器学习模型，并产出可用于告警、可视化与分析异常分数。这帮助团队超越静态阈值，更可靠地检测系统的异常行为。

**异常检测如何改善数据质量？** 异常检测通过让异常、意外或可能错误的模式更容易被识别来改善数据质量。在可观测性工作流中，这并不必然意味着原始数据被修改或「清洗」。相反，VictoriaMetrics Anomaly Detection 通过检测对期望行为的偏离、减少告警噪音，让团队更容易区分有意义的异常与正常的波动、季节性变化或趋势变化，从而提升信号质量。

**异常检测 UI 如何帮助团队在生产前调优模型？** 异常检测 UI 帮助团队探索输入数据、配置模型、可视化预测与异常分数，并在把这些配置部署到生产之前测试模型设置如何影响结果。在 2026 Q1，VictoriaMetrics 继续改进 UI，包括更好的查询结果处理、业务参数可视化、AI 辅助，以及调优误报行为的工具。这让团队更容易验证模型、应用领域知识，并更有信心地生成可上生产的配置。

---

*我是 Fred Navruzov，此前曾在 Competera、Rozetka、TiltingPoint 等乌克兰及国际公司担任数据科学负责人。自 2023 年起，我在 VictoriaMetrics 领导异常检测团队。*

---

## 总结

**关键结论**

- 8 个服务版本发布，从 v1.28.4 到 v1.29.3
- 7 次 UI 迭代，从 v1.4.1 到 v1.6.1，包含新特性、更简单的认证流程和 bug 修复
- 简单说，Q1'26 的发布也包含一大批针对模型、writer 吞吐以及 UI/server 组件的 bug 修复与资源优化

*（本段由正文结构与核心要点自动整理。）*

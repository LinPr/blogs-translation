# 可观测性的第六感：让异常检测落地到现实

> 原文标题：Observability's Sixth Sense: Grounding Anomaly Detection in Reality
> 原文链接：https://victoriametrics.com/blog/observabilitys-sixth-sense-grounding-anomaly-detection-in-reality/
> 发布日期：2026-08-12

---


## 核心要点

- 如果你画一条 150ms 的静态阈值线
- 2. 漏报： 在高峰时段真正严重的 180ms 延迟尖峰会被完全错过，因为基线本来就高，告警根本不会触发（或触发后被忽略）
- 用户可以验证业务约束是否被遵守、异常率是否在配置的上限之内——示例中是 0.2%，远低于 2% 的门槛
- 0 到 1 之间： 表示与模型期望相符的正常波动。如果实际值完全吻合，分数恰好为零
- 接近 1： 行为正在逼近期望范围的边界

## 导读

**摘要：** 基于机器学习的异常检测通过「学习系统的正常行为」来提升可观测性，而不是只依赖静态阈值。本文介绍 vmanomaly、它的 MCP server、专门打造的 skills，以及由 LLM 驱动的 UI copilot，如何帮助工程师用自然语言探索遥测数据、调查异常、构造 MetricsQL 查询、挑选合适的模型、施加业务约束，并对配置完成验证。这些 AI 辅助的工作流降低了配置成本、支持主动发现问题，同时把验证与上线生产的控制权留在工程师手里。（全文分 9 个小节展开。）

---

现代生产系统噪声极大。我们正在采集[比以往任何时候都多的 metrics、logs 与分布式 trace](https://medium.com/@dianatodea/observability-has-a-data-hoarding-problem-70df85c88b9f)，但当真正的生产事故发生时，排查依然完全是「被动、缓慢、手工」的：你要在一大堆自建 dashboard 里翻找，与静态阈值带来的告警疲劳搏斗，等问题已经影响到用户之后再去救火。

在最近的 [JNation](https://www.youtube.com/watch?v=yK_KQHdD7po)、[Berlin Buzzwords](https://www.youtube.com/watch?v=K1Fg6CpRKzc) 与 [DevConf.cz](https://youtu.be/lmbCRSEATGQ?si=aj4cIqz_7U9fTPhx) 大会上，我们探讨了一条更好的路径：把异常检测看作监控工作流的核心延伸，帮助开发者在关键的基础设施信号升级为故障**之前**就把它暴露出来。

把异常检测融入日常工作流，会从根本上改变工程团队与生产系统的交互方式：

- **对开发者：** 减少追查误报的时间。通过自动暴露真正的异常，开发者可以少花时间在嘈杂、反复发生的故障上，多花时间交付新功能。
- **对 SRE：** 让运维从被动转向主动。不必再手工维护成千上万条在集群自动扩缩容时就会失效的静态 Prometheus Alertmanager 阈值，你得到的是一套动态框架，可以降低平均恢复时间（MTTR）。

## 1. 重新思考基线：正常与异常

在 time-series 数据里，异常（anomaly）是指显著偏离系统期望行为的单个数据点或整段模式。这些偏离通常表现为意料之外的尖峰、突然的下坠，或者标准基线波动无法解释的怪异周期性结构位移。在工程生态里，它们常常来自代码 bug、客户负载的意外变化、基础设施资源耗尽、数据采集错误，或者罕见的下游依赖故障。

### 通用信号：异常分数

异常检测平台如何系统性地捕捉这些模式，又不至于用误报把 on-call 团队淹掉？关键在于**把原始遥测翻译成一个标准化的异常分数（anomaly score）**。

模型为每个时间戳产出**一个数字**来衡量数据有多「正常」：

- **0 到 1 之间：** 表示与模型期望相符的正常波动。如果实际值完全吻合，分数恰好为零。
- **接近 1：** 行为正在逼近期望范围的边界。
- **大于 1：** 真实值已经越过了学习到的历史边界，正式属于异常。

[anomaly score](https://docs.victoriametrics.com/anomaly-detection/faq/#what-is-anomaly-score) 经过去趋势、去季节性与去量纲处理，成为一个通用信号，其大小与「值偏离期望走廊多远」成正比。这意味着 1.5 是轻度异常，而 5 表示确实有大问题。anomaly score 可以跨 CPU、延迟、错误率或请求量无缝工作，无论量纲如何，因此团队可以直观地路由告警——比如 1 时 warning、3 时 page。

> 💡 **译注**：这里的「期望走廊（expected corridor / prediction interval）」指模型为每个时间点算出的一个上下界区间。vmanomaly 输出的是 `anomaly_score` 指标，可以用 MetricsQL 直接查询；因此告警规则里通常写 `anomaly_score > 1` 之类，而不是对原始指标写阈值。分数去掉了量纲和季节性，所以同一个数值在不同指标上等价，这正是它能做「统一路由」的原因。

下图示意「原始曲线 → 期望走廊 → anomaly score」的转换关系：

```
   原始 time series                      期望走廊（模型学习得到）
   ▲                                      ▲
   │        ╱╲                            │        ┌─ ─ ─ ─ ─ ┐  上界
   │   ╱╲  ╱  ╲                           │   ╱╲  ╱          ╲
   │  ╱  ╲╱    ╲  ╱                       │  ╱  ╲╱            ╲
   │ ╱          ╲╱                        │ ╱                  ╲
   └────────────────────────▶ 时间        └────────────────────────▶ 时间
                                          │        └─ ─ ─ ─ ─ ┘  下界

                │                                    │
                └──────────────┬─────────────────────┘
                               ▼
                     ┌───────────────────┐
                     │  anomaly score    │
                     └───────────────────┘
   ▲ score
   │              ╱╲                      score > 1  → 越过学习到的边界
   │             ╱  ╲                     score ≈ 1  → 逼近边界
   │  ──────────╱────╲─────────  score=1  score ≈ 0  → 完全符合期望
   │ ╱                ╲
   └────────────────────────▶ 时间
```

分数是「去趋势、去季节性、去量纲」后的产物，所以 CPU、延迟、错误率可以共用同一把尺子。

## 2. 阈值告警的核心问题

当软件系统不断演进时，静态阈值就会失效——因为单一、扁平的数字无法适配所有运维情境，也无法描述真正的「正常」。与此同时，阈值驱动的告警疲劳正在杀死可观测性：当一个团队每周收到五十条误报，他们就会干脆不再相信这套系统。

设想一个具有明显每日模式的延迟指标：夜里低，工作时段高。

如果你画一条 150ms 的静态阈值线：

1. **误报：** 在早上流量自然爬升的正常时段，你会触发不该有的告警。
2. **漏报：** 在高峰时段真正严重的 180ms 延迟尖峰会被完全错过，因为基线本来就高，告警根本不会触发（或触发后被忽略）。

相比之下，模型会在历史数据上训练，学习趋势、每日模式与每周周期。它会动态构建一条期望走廊（「周五凌晨 3:00 和下午 2:00 分别应该是什么样」）。任何落在走廊之外的点都会被标记为异常——不是因为它越过了某个死板的数字，而是因为模型认出「在那个具体时间、那种具体条件下，这种表现从未发生过」。

下图对比静态阈值与学习到的期望走廊：

```
  静态阈值（150ms）
  延迟
   ▲
   │                    ╱╲     ← 高峰期的 180ms 尖峰：基线本来就高
   │       ╱╲   ╱╲    ╱  ╲       静态线判不出来 → 漏报
   │  ────╱──╲─╱──╲──╱────╲─── 150ms 阈值线
   │ ╱   ╱    ╲    ╲╱      ╲      ← 早晨爬升期越线 → 误报
   └──────────────────────────────▶ 时间

  学习到的期望走廊
  延迟
   ▲
   │         ┌─ ─ ─ ─ ─ ┐        ← 走廊随时间带宽变化
   │      ╱╲ │ ╱╲      ╲│ ╱╲
   │ ────╱──╲│╱──╲──────╲╱  ╲──── 走廊中心（期望值）
   │╱    ╲  │    ╲          ╲
   └──────────────────────────────▶ 时间
         ▲         ▲
         │         └── 指望走廊外的点 = 异常（不需要固定数字）
         └── 早晨爬升落在走廊内 = 正常
```

## 3. 让异常检测适配不同工程团队

把动态异常检测融入日常工作流，会从根本上改变不同工程团队与生产软件的交互方式。

### 对开发者与后端工程师

- **运维收益：** 减少追查误报和给遗留基础设施救火的时间，把宝贵时间释放出来专注于交付核心功能。
- **典型场景：** 在滚动发布之后立刻定位代码回归或「无声的后台劣化」。例如，抓住某个细微 bug 让服务陷入无限重试循环，或发现跨依赖延迟出现的突然结构性位移。

### 对站点可靠性工程师（SRE）

- **运维收益：** 把团队姿态从被动救火转为主动缓解。它降低了手工维护成千上万条静态 Prometheus Alertmanager 阈值的开销——这些阈值在集群自动扩缩容时必然失效。
- **典型场景：** 捕捉稀疏而突然的基础设施尖峰或资源饱和异常。SRE 可以跟踪容器重启次数的变化量，或者在动态 namespace 之间评估实时的 CPU / 内存 request 与 limit 合规比例，避免它们级联成整个集群的大面积故障。

### 对可观测性与平台实践者

- **运维收益：** 通过把孤立、原始的指标转换成有上下文的结构化信号，提升平台效率。
- **典型场景：** 实现跨指标的多变量关联。与其堆上几百个不必要的单指标 dashboard，平台工程师可以跑多变量模型，发现那些「每个指标单看都在正常技术边界内、但它们的联合交互已经说明系统性健康问题」的复杂回归。

## 4. 让模型落地到现实：为什么业务上下文重要

纯机器学习算法对真实世界的业务意图完全无感。系统错误数暴涨显然是运维故障，但一个分析任意查询曲线的算法模型，同样可能把「错误数突然掉到零」判为异常——仅仅因为它偏离了嘈杂的历史基线。

### 扩展业务参数

我们可以用若干设置来约束模型行为：

- **`detection_direction: "above_expected"`：** 直接阻止模型仅仅因为错误率降到绝对零就在凌晨 3:00 把人叫醒。它告诉算法：统计偏离只有在朝**破坏性方向**（错误或延迟向上）变化时才危险。
- **`min_dev_from_expected: 1`：** 相当于一个自动噪声抑制器。如果底层指标只有轻微、无害的波动，这个参数会压制低幅方差，确保只有真正有运维分量的偏离才会被路由成告警。
- **`data_range: [0, .inf]`：** 通过钳制边界，确保数学模型锚定在活跃架构的物理边界内，忽略那些数学上合法、但结构上无关的取值范围。

### 代码优先的上下文配置

下面这个配置示例展示了如何把运维参数直接作用到异常检测引擎上，让模型对齐真实的业务意图。

在下面的示例中，`detection_direction` 是模型级参数，而 `min_dev_from_expected` 被用作错误计数的下限：

```
models:
  api_latency_model_spikes:
    class: prophet
    interval_width: 0.95
    args:
      # some model args override, if needed
    detection_direction: above_expected # let us focus on spikes
    min_dev_from_expected: 1 # if we track error count, this is absolute scale guard
```

在下面的示例中，`data_range` 既可以是 reader 级参数，也可以是 query 级参数：

```
reader:
  class: vm
  datasource_url: xxx
  queries:
    api_errors:
      expr: "your_metricsql_expression"
      data_range: [0, '.inf'] # as error cnt is unbounded
```

## 5. 降低上手门槛：自然语言探索

即使没有专用 UI，也可以通过 [MCP](https://github.com/VictoriaMetrics/mcp-vmanomaly/) 与专门打造的 [skills](https://github.com/VictoriaMetrics/skills) 取得类似效果，例如在 agentic 可观测性工作流中启动新的异常检测部署或验证已有部署。开发者可以用自然语言请求调查异常行为、查询异常分数、检查告警规则、复核正在触发的告警，而不必手工拼出每一个 MetricsQL 表达式和对应的 API 请求。MCP server 提供集成层，AI 客户端提供对话界面。

开发者用自然语言描述监控目标——不需要事先具备 ML 专业知识，也不需要深入理解产品。AI 助手通过 MCP 与服务端点交互，检查现有的生产查询、查阅文档、列出可用模型，并构造正确的 MetricsQL 查询。

随后它分析返回的 time series，识别趋势、change point、季节性与噪声，推荐合适的模型类别，施加检测方向等业务约束，并调优超参数，让异常率低于 2%，同时要求至少连续三个异常点才算一次异常。

接着，助手验证生成的配置，并通过 [AG-UI](https://docs.ag-ui.com/introduction) 这类交互协议提出相应的 UI 变更，同时解释选择与动机。

用户确认、修改或拒绝这些建议之后，被接受的改动会自动应用，更新 UI 状态，大幅减少手工操作。

剩下的唯一步骤就是点「Detect anomalies」并查看结果。用户可以验证业务约束是否被遵守、异常率是否在配置的上限之内——示例中是 0.2%，远低于 2% 的门槛。

当实验得出满意结果后，生成的 `vmanomaly` 服务配置以及配套的、基于 `anomaly_score` 的 `vmalert` 规则，可以直接复制进生产作业。

下图示意这套「自然语言 + MCP」闭环中各角色的分工：

```
   开发者（自然语言描述意图）
            │
            ▼
   ┌──────────────────────┐        ┌──────────────────────────────┐
   │   AI 客户端（对话层）│◀──────▶│  MCP server（集成层）        │
   │   LLM + skills       │        │  健康/schema/查询/模型验证   │
   └──────────────────────┘        │  时序分析/autotune/文档/生成 │
            │                      └──────────────────────────────┘
            │                                      │
            │                                      ▼
            │                      ┌──────────────────────────────┐
            │                      │   vmanomaly 运行实例         │
            │                      │  已调度查询 / 配置 / 状态    │
            │                      └──────────────────────────────┘
            ▼
   ┌──────────────────────┐        ┌──────────────────────────────┐
   │ 提出可复核 UI 变更   │───────▶│ 用户批准 → 应用 → 跑检测     │
   │ （AG-UI 协议）       │        │ → 导出 YAML + vmalert 规则   │
   └──────────────────────┘        └──────────────────────────────┘
```

## 想进一步探索？

你可以用下面这些公开的开发者环境，直接体验在线运行的自动化 tracing 与 metrics 组合：

- **Metrics Sandbox UI：** 在[纯 time-series 数据](https://play-vmanomaly.victoriametrics.com/metrics/vmui)上体验异常检测。
- **Distributed Traces Sandbox UI：** 在 [traces-to-metrics 数据](https://play-vmanomaly.victoriametrics.com/traces/vmui)上操作，为 metrics 补充上下文。
- **MCP GitHub 仓库：** 查看底层运维代码，或访问官方 [mcp-vmanomaly GitHub 仓库](https://github.com/VictoriaMetrics/mcp-vmanomaly)快速跑一个容器化的概念验证。
- [为你的 LLM 配备 VictoriaMetrics skills](https://github.com/VictoriaMetrics/skills)，让它在自动化日常可观测性工作流的同时，还能检测、调查并响应异常。
- **VictoriaMetrics 的 OpenTelemetry 与异常检测工作坊：** 通过一个[动手工作坊](https://github.com/jgomezselles/cnd-workshop-2026/tree/main/anomaly-detection)来探索 OpenTelemetry 与异常检测，其中包含实际示例、Grafana dashboard 与分步搭建材料。

## 结论

请始终记住：异常检测并不是标准告警、dashboard 或服务等级目标（SLO）的替代品，它是与这些手段并存的工具。让机器学习模型去学习你独有的代码路径与工作流里「正常」长什么样，同时注入清晰的领域期望，你就能削掉噪声，把工程时间重新拿回来，用于构建功能而不是为故障救火。

## 参考资料

1. 申请免费的 vmanomaly [试用许可证](https://victoriametrics.com/products/enterprise/trial)。
2. [Time Series 数据的异常检测：入门（第 1 部分）](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/)。
3. [Time Series 数据的异常检测：异常类型（第 2 部分）](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-2/)。
4. [Time Series 数据的异常检测：技术与模型（第 3 部分）](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-3/)。
5. VictoriaMetrics 关于异常检测的[新闻与更新](https://victoriametrics.com/tags/anomaly-detection/)。
6. 阅读 vmanomaly [文档](https://docs.victoriametrics.com/anomaly-detection/)。
7. 试用 [vmanomaly MCP server](https://github.com/VictoriaMetrics/mcp-vmanomaly)。
8. [为你的 LLM 配备 VictoriaMetrics skills](https://github.com/VictoriaMetrics/skills)。

  
## 常见问题

**VictoriaMetrics skills 如何帮助工程师处理可观测性数据？** VictoriaMetrics skills 为异常检测与可观测性任务提供可复用的指令与工作流。它们帮助工程师调查遥测数据、生成合适的查询、审查告警规则、验证配置，并更一致地遵循常见运维流程。

**MCP 在 AI 驱动的可观测性中扮演什么角色？** Model Context Protocol（MCP）在 AI 客户端与可观测性服务之间提供标准化的集成层。它通过统一接口，让你可以访问生产查询、文档、模型信息、time-series 数据、告警规则与服务端点。

**AI 能自动配置异常检测模型吗？** 可以。AI 可以分析历史遥测、推荐合适的模型类别、施加业务相关的约束（例如检测方向与异常阈值）、调优超参数、验证配置，甚至在部署前提出相应的 UI 变更。但在改动被应用之前，仍然需要人工批准。

**自然语言工作流如何降低上手门槛？** 开发者可以用日常语言描述监控目标，而不需要深入的机器学习专业知识、细致的产品知识，也不必手写复杂的查询与 API 请求。AI 助手把这些目标翻译成查询、模型建议与经验证的配置，从而让异常检测更容易被采纳。

**AI 会取代传统监控与告警吗？** 不会。AI 驱动的异常检测是对现有 dashboard、告警与 SLO 的补充，而不是替代。机器学习帮助更智能地识别异常行为，而传统监控对完整的可观测性依然不可或缺。

- [anomaly detection](https://victoriametrics.com/blog/tags/anomaly-detection/)
- [observability](https://victoriametrics.com/blog/tags/observability/)
- [vmanomaly](https://victoriametrics.com/blog/tags/vmanomaly/)
- [machine learning](https://victoriametrics.com/blog/tags/machine-learning/)
- [MCP](https://victoriametrics.com/blog/tags/mcp/)
- [AI agents](https://victoriametrics.com/blog/tags/ai-agents/)

---

## 总结

**关键结论**

- 如果你画一条 150ms 的静态阈值线
- 2. 漏报： 在高峰时段真正严重的 180ms 延迟尖峰会被完全错过，因为基线本来就高，告警根本不会触发（或触发后被忽略）
- 用户可以验证业务约束是否被遵守、异常率是否在配置的上限之内——示例中是 0.2%，远低于 2% 的门槛

**行文脉络**

- 1. 重新思考基线：正常与异常
- 2. 阈值告警的核心问题
- 3. 让异常检测适配不同工程团队
- 4. 让模型落地到现实：为什么业务上下文重要
- 5. 降低上手门槛：自然语言探索
- 想进一步探索？
- 结论
- 参考资料

*（本段由正文结构与核心要点自动整理。）*

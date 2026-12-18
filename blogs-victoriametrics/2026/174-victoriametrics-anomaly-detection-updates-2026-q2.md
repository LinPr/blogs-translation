# VictoriaMetrics 异常检测新进展（2026 Q2）

> 原文标题：What's new in VictoriaMetrics Anomaly Detection (Q2 2026)
> 原文链接：https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2026-q2/
> 发布日期：2026-08-11

---


## 核心要点

- 6 个服务版本，从 v1.29.4 到 v1.30.1
- 5 个 UI 版本，从 v1.7.0 到 v1.8.1
- 关键在于中间那一列——无论拟合历史是 2000 个点还是 5000 个点，序列化后的状态大小都一样，因而不需要为「看得更久」付出线性增长的存储与加载成本
- 当拟合历史从 2,000 点增长到 5,000 点，Prophet 的持久化状态增长了 2.39 倍，而 Temporal Envelope 保持了完全相同的字节大小
- 多变量对比使用单 CPU、2,000 个拟合点、10 个输入通道，以及同样的 5 点推理窗口

## 导读

**摘要：** 2026 年第二季度的开发周期，让 VictoriaMetrics Anomaly Detection 朝着「一套更简单、可连续自适应的工作流」前进了一大步。最核心的新增能力是 [Temporal Envelope](https://docs.victoriametrics.com/anomaly-detection/components/models/#temporal-envelope)，这是一个[在线模型（online model）](https://docs.victoriametrics.com/anomaly-detection/components/models/#online-models)，能够同时处理趋势、多种日历周期模式、节假日、持续性变化、预测，以及可选的[多变量（multivariate）](https://docs.victoriametrics.com/anomaly-detection/components/models/#multivariate-models)上下文，而且**不需要保留完整的历史拟合记录**。除此之外，我们重新设计了 UI，让在线模型实验与定时执行都更快；并把 UI Copilot、[vmanomaly MCP server](https://github.com/VictoriaMetrics/mcp-vmanomaly) 以及 [VictoriaMetrics skills](https://github.com/VictoriaMetrics/skills) 接到了同一条「以证据为依据」的工作流上：**检查数据、调优、验证、建议、部署**。本文覆盖从 [`v1.29.4`](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1294) 到 [`v1.30.1`](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1301) 的六个服务版本，其中也包含收尾并稳定 Q2 成果的后续版本。

---

继上一季的 [2026 Q1 更新](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2026-q1/)之后，本文说明这些改动如何互相配合，以及对于「从监控想法走向生产级异常告警」的团队意味着什么。

**系列文章：**

- 上一篇：[Q1'26 更新](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2026-q1/)
- **Q2'26 更新 —— 就是本文**
- 下一篇：[Q3'26 更新](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2026-q3/)

### 引言

[VictoriaMetrics Anomaly Detection（vmanomaly）](https://victoriametrics.com/products/enterprise/anomaly-detection/)是我们面向企业客户提供的异常检测产品。它帮助团队发现 timeseries 类数据中的意外变化——无论数据来自 metrics、由日志派生出的 metrics，还是由 trace 派生出的 metrics。目标是简化告警、降低维护开销，并提升整套可观测性栈的信号质量。详见[官方文档](https://docs.victoriametrics.com/anomaly-detection/)。

Q1 的重点是让异常检测「更容易探索」。到了 Q2，我们沿着这条工作流继续推进：**从探索，走向一份可以持续在生产中运行的配置**。

这需要在多个层面同步取得进展。模型要能覆盖更多真实数据形态，同时不必强迫用户去管理一大堆专门的设置项。UI 回测阶段产生的预测，必须与同一个模型持续运行时的预测一致，否则实验结果就无法代表生产表现。UI 要让「改了什么」「结果已过期」这件事一目了然。而 AI 辅助要真正有用，就必须拿到真实数据、schema、验证手段以及长时间运行任务的 API——光有文档和通用建议是不够的。

### Q2 亮点

从 5 月到 [`v1.30.1`](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1301) 后续版本，`vmanomaly` 交付了：

- 6 个服务版本，从 [`v1.29.4`](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1294) 到 [`v1.30.1`](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1301)
- 5 个 [UI](https://docs.victoriametrics.com/anomaly-detection/ui/) 版本，从 [`v1.7.0`](https://docs.victoriametrics.com/anomaly-detection/ui/#v170) 到 [`v1.8.1`](https://docs.victoriametrics.com/anomaly-detection/ui/#v181)
- [Temporal Envelope](#one-online-model-for-complex-time-series)：一个快速且灵活的[在线模型](https://docs.victoriametrics.com/anomaly-detection/components/models/#online-models)，提供[单变量](https://docs.victoriametrics.com/anomaly-detection/components/models/#univariate-models)与[多变量](https://docs.victoriametrics.com/anomaly-detection/components/models/#multivariate-models)两种形态
- 在具有代表性的 UI 负载下，在线模型的**精确**回测速度提升 2 – 200 倍（取决于模型与配置）
- 更快的在线执行：在具有代表性的 Z-score、MAD、STD、Seasonal Quantile 与 Rolling Quantile 负载下，[`v1.30.1`](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1301) 带来 1.7 – 2.3 倍推理加速与 1.5 – 2.6 倍拟合加速。这既缩短了实验时间，也让定时执行实例在相同 CPU 预算下处理更多 series。
- 新增 [time series 特征分析与异步共享 autotune API](#letting-data-guide-the-configuration)
- 重新设计的 UI 与更可靠的 [AI Copilot](#lowering-the-onboarding-barrier-natural-language-explorations)
- 公开的 `vmanomaly` [MCP](#the-same-workflow-through-mcp-and-skills) 与专门打造的 skills，把同一套工作流变成可复用的 agent 自动化
- 针对 scheduler、datasource 限制、精确因果推断、hot reload 与状态恢复的进一步生产化加固

更多细节见 [Q2'26 演示幻灯片](https://bit.ly/45aSmty)以及我们 [Q2'26 meetup](https://youtu.be/E9DauzMUSO8?t=4448) 的视频回顾。

### 一个在线模型，应对复杂 time series

真实的基础设施与业务指标，很少乖乖待在某个整齐的类别里。一条查询可能返回几百个 series：有些是平坦的，有些带趋势，有些跟随每日或每周流量节奏，还有些受节假日或发布导致的水平位移影响。

过去，这通常意味着要在轻量级[在线模型](https://docs.victoriametrics.com/anomaly-detection/components/models/#online-models)与较重的[离线预测模型](https://docs.victoriametrics.com/anomaly-detection/components/models/#offline-models)（例如 Prophet）或[多变量模型](https://docs.victoriametrics.com/anomaly-detection/components/models/#multivariate-models)（例如 Isolation Forest）之间做选择。同时还意味着要维护不同的拟合计划与参数集，而且在定期重拟合取数时会给 datasource 带来大得多的压力。

> 💡 **译注**：vmanomaly 里「在线（online）」与「离线（offline）」指的是**模型如何学习**，而不是数据在不在线。在线模型每来一个点就增量更新内部状态，无需保存完整历史、也无需定期重拟合；离线模型（如 Prophet）则要定期拿一段历史数据重新训练一次，因此拟合周期、参数集与取数压力都要单独管理。这里的「有界状态（bounded state）」正是指在线的关键收益：内存与序列化体积不随历史长度增长。

[Temporal Envelope](https://docs.victoriametrics.com/anomaly-detection/components/models/#temporal-envelope) 的目的就是把这个选择变简单——它在处理复杂 time series 时依然高效。它结合了：

- 稳健的因果水平与趋势跟踪；
- 对持续性变化的适配，而不会把每个短暂尖峰都当成新常态；
- 面向每日、每周、工作日/周末、每月、节假日与已知事件行为的紧凑预设；
- 残差预测区间与可选的预测（forecast）；
- **有界的在线状态**，不随拟合历史增长；
- 可选的多变量形态，能学习跨 series 的依赖关系变化，并输出单一的联合异常分数。

实际收益是：一份配置即可覆盖混合的查询结果，并且在稀疏的重拟合之间持续学习。瞬时故障对后续预测的影响是有界的，而持续性变化则可以成为新的期望状态。当团队希望用**一个**在线模型去应对复杂或混合形态，而不是维护多个专门的离线模型时，这一点尤其有用。Temporal Envelope 需要足够的历史数据，才能观察到配置的日历周期。

它不是所有模型的通用替代品。对于那些没有明显趋势与季节性的简单平稳信号，[online MAD](https://docs.victoriametrics.com/anomaly-detection/components/models/#online-mad) 或 [online Z-score](https://docs.victoriametrics.com/anomaly-detection/components/models/#online-z-score) 仍然更小、也更容易推理。

下图示意 Temporal Envelope 的在线状态更新与出分路径：

```
          输入 time series（一条查询，多个 series）
                        │
                        ▼
        ┌───────────────────────────────────┐
        │  水平 / 趋势跟踪（因果、鲁棒）    │
        └───────────────────────────────────┘
                        │
                        ▼
        ┌───────────────────────────────────┐
        │  日历模式（日 / 周 / 周末 / 月）  │
        │  + 节假日 / 已知事件预设          │
        └───────────────────────────────────┘
                        │
                        ▼
        ┌───────────────────────────────────┐
        │  持续性变化判定（vs 瞬时尖峰）    │
        └───────────────────────────────────┘
                        │
              ┌─────────┴─────────┐
              ▼                   ▼
    ┌──────────────────┐  ┌──────────────────┐
    │ 有界在线状态     │  │ 残差预测区间     │
    │ （不随历史增长） │  │ + 可选 forecast  │
    └──────────────────┘  └──────────────────┘
              │                   │
              └─────────┬─────────┘
                        ▼
        ┌───────────────────────────────────┐
        │  anomaly_score（可选：多变量联合）│
        └───────────────────────────────────┘
```

关键在于中间那一列——无论拟合历史是 2000 个点还是 5000 个点，序列化后的状态大小都一样，因而不需要为「看得更久」付出线性增长的存储与加载成本。

#### Temporal Envelope 与 Prophet、Isolation Forest 的对比

下面这些单 CPU 测量数据来自我们 [Q2'26 meetup](https://youtu.be/E9DauzMUSO8?t=4448) 中给出的受控基准测试。它们比较了同等条件下的每日与每周行为，以及一个 5 点的推理窗口。耗时列是多次基准运行得到的算术平均值，而持久化大小是完整序列化后的模型产物（包含序列化元数据）。在所有成本列上，更小更快都更好。绝对数值会随硬件与配置变化；真正重要的结论是**成本随拟合历史增长时的形状**。

| [单变量模型](https://docs.victoriametrics.com/anomaly-detection/components/models/#univariate-models) | 拟合点数 | 持久化大小 | 平均拟合耗时 | 平均推理耗时（5 点） |
| --- | --- | --- | --- | --- |
| Prophet | 2,000 | 59.0 KiB | 91 ms | 35 ms |
| **Temporal Envelope** | **2,000** | **7.27 KiB（小 8.1 倍）** | **44 ms（快 2.1 倍）** | **7 ms（快 4.9 倍）** |
| Prophet | 5,000 | 140.7 KiB | 186 ms | 34 ms |
| **Temporal Envelope** | **5,000** | **7.27 KiB（小 19 倍）** | **74 ms（快 2.5 倍）** | **7 ms（快 5.1 倍）** |

当拟合历史从 2,000 点增长到 5,000 点，Prophet 的持久化状态增长了 2.39 倍，*而 Temporal Envelope 保持了完全相同的字节大小*。这种有界占用让用户可以放心加大拟合窗口换取稳定性，而不必按比例增加每个模型的存储，也不必增加加载状态做推理的成本——在运维大量 series 时这尤其重要。

多变量对比使用单 CPU、2,000 个拟合点、10 个输入通道，以及同样的 5 点推理窗口：

| [多变量模型](https://docs.victoriametrics.com/anomaly-detection/components/models/#multivariate-models) | 持久化大小 | 平均拟合耗时 | 平均推理耗时（5 点） |
| --- | --- | --- | --- |
| Isolation Forest，100 个 estimator | 1.15 MiB | 128 ms | 16 ms |
| **Temporal Envelope，dependency rank 8** | **41.6 KiB（小 29 倍）** | **63 ms（快 2.0 倍）** | **8 ms（快 2.0 倍）** |

Temporal Envelope 在输出联合分数的同时，还在更新自身的在线状态，并计算每个通道的期望值与边界。这些基准并不意味着它在所有负载上都会胜出，但也解释了为什么它现在是我们面对复杂新配置时的首选起点，也是未来计划弃用的、受支持的[离线模型](https://docs.victoriametrics.com/anomaly-detection/components/models/#offline-models)的迁移目标。

稍微剧透一下接下来的方向：我们正在开发 `/capacity-estimation` 端点，把基准测试的方法论变成面向具体负载的容量建议。给定模型类别、预期 series 数量与执行画像，它会估算 CPU、RAM、持久化状态与磁盘需求，以及拟合与推理耗时——这让部署规划比「从一台参考机器上外推」有用得多。

### 为完整工作流重新设计的 UI

从 [`v1.7.0`](https://docs.victoriametrics.com/anomaly-detection/ui/#v170) 到 [`v1.8.1`](https://docs.victoriametrics.com/anomaly-detection/ui/#v181) 的 UI 版本，让界面不再像一堆互不相干的表单，而更像一个统一的实验工作台。

主要变化包括：

- 基于 shadcn 的全新设计，查询与模型配置更清晰；
- 可以搜索并直接使用运行中服务已调度的查询与模型；
- 内联配置预览与直接导出 YAML；
- 图表全屏控制与更顺滑的时间范围导航；
- 查询美化（prettify）与平台感知的键盘快捷键；
- 当查询、范围或模型变化后，明确展示「结果已过期」的行为；
- Copilot 对查询、模型与异常设置的联动建议；
- 重复工具调用的紧凑展示，以及调用被取消或不完整后的干净恢复；
- 大量 bug 修复与性能改进。

UI 仍然支持在每一步手动实验。AI 辅助只是多了一个入口，它并不取代模型编辑器、图表、生成的 YAML，也不取代最终由用户完成的复核。

### 降低上手门槛：用自然语言探索

重新设计的 [AI Copilot](https://docs.victoriametrics.com/anomaly-detection/ui/#ai-assistance) 展示了这些新部件如何协同工作。用户不必从模型类别和超参数开始，而可以直接从运维意图出发：

> 按 service 和 mode 跟踪 CPU 使用率的尖峰，排除 idle CPU。只有当尖峰持续至少三个点时才算可执行信号，并调优模型，让检测到的异常保持在观测点数的 2% 以下。

从这段提示出发，助手会沿着一条「有据可依」的流程推进：

1. 构造或复用 MetricsQL 查询，并放入 UI。
2. 检查返回的 time series，识别趋势、日历季节性、changepoint、数据空洞，以及尖峰型或间歇型行为。
3. 选择高效的模型类别与合适的拟合窗口，然后在返回 series 的有界样本上共享调优一份配置。

4. 施加业务约束，例如检测方向、最小偏差、异常数量上限、连续异常点数。
5. 针对正在运行的 `vmanomaly` 实例，验证生成的模型与服务配置。
6. 通过 [AG-UI](https://docs.ag-ui.com/introduction) 这类交互协议，把查询、模型与异常设置作为**可复核的** UI 变更提交出来。

7. 用户批准后应用变更、执行异常检测，并解释结果是否满足最初的意图。

8. 导出经过测试的 `vmanomaly` YAML，以及配套的、基于 `anomaly_score` 的 [vmalert](https://docs.victoriametrics.com/victoriametrics/vmalert/) 规则用于生产。

控制权始终在用户手里：每一条建议都可以被接受、修改或拒绝。在演示中，最终异常率为 0.2%，低于所要求的 2% 上限，而 UI 让最终的预测边界与检测出的连续异常段可以直接复核。

目标不是把异常检测藏进一个聊天框里。目标是减少开发者在验证一个监控想法之前所必须掌握的产品专属知识与 ML 专属知识，同时让最终的查询、参数、证据与告警规则都保持可见。

下图示意从自然语言意图到生产告警规则的闭环：

```
   自然语言意图
        │
        ▼
 ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
 │ 构造 MetricsQL│──▶│ 特征分析      │──▶│ 选模型 + 调优 │
 │ 查询          │   │（趋势/季节/   │   │（共享 autotune│
 └──────────────┘   │  changepoint）│   │  有界样本）    │
                    └──────────────┘   └──────────────┘
                                              │
                                              ▼
                    ┌──────────────┐   ┌──────────────┐
                    │ 用户复核/批准 │◀──│ 施加业务约束  │
                    │  （UI 图表）  │   │ + 实例验证    │
                    └──────────────┘   └──────────────┘
                            │
                            ▼
                    ┌────────────────────────────────┐
                    │ 导出 vmanomaly YAML            │
                    │  + anomaly_score → vmalert 规则│
                    └────────────────────────────────┘
```

### 让数据来决定配置

当两条查询的 time series 行为可能完全不同时，通用建议是不够的。从 [`v1.30.0`](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1300) 开始，UI、Copilot、MCP server 与外部 agent 都可以使用同一套有界分析与调优 API：

- `GET /api/v1/timeseries/characteristics` 对给定查询采样，并总结趋势、日历季节性、changepoint、空洞，以及间歇或尖峰行为。
- `POST /api/v1/autotune/tasks` 启动一个异步搜索，为采样到的 series 找出**一份共享**的模型配置。
- `GET /api/v1/autotune/tasks/{task_id}` 报告进度，并返回通过验证的配置。
- `DELETE /api/v1/autotune/tasks/{task_id}` 以协作方式取消任务，避免一段对话被长时间优化阻塞到无法继续。

共享 autotune 现在会根据每个模型的能力调整评估方式：

- [在线模型](https://docs.victoriametrics.com/anomaly-detection/components/models/#online-models)可以以**精确模式**做因果评估，因此选出的参数反映的是模型在生产中真正的学习方式，而不是更快但不等价的批处理近似。
- 只有会输出预测的模型才评估预测质量，这让「只输出异常分数」的检测器之间的比较依然公平。
- [检测方向](https://docs.victoriametrics.com/anomaly-detection/components/models/#detection-direction)等业务选择可以被冻结，防止优化过程悄悄改变告警意图。
- 当两份配置表现接近时，一个**有界的状态复杂度项**会偏向更简单的那份，从而减少不必要的模型状态与计算量。

这让每个客户端都拥有同一套工作流——**检查 → 调优 → 验证 → 建议**——而不必在 UI、MCP prompt 与自动化脚本里各维护一套推荐逻辑。

### 通过 MCP 与 skills 复用同一套工作流

即使没有专用 UI，也可以通过 [vmanomaly MCP server](https://github.com/VictoriaMetrics/mcp-vmanomaly/) 与专门打造的 [VictoriaMetrics skills](https://github.com/VictoriaMetrics/skills) 获得类似结果。这对「agentic 可观测性」工作流很有用：启动新的异常检测实例、排查已有实例，或持续审查配置。

MCP server 是集成层。它把运行中服务的健康状态、schema、已调度查询、模型验证、time series 分析、autotune 任务、文档搜索、配置生成与告警规则生成能力暴露给兼容的 AI 客户端。客户端负责提供对话界面，并决定如何组合这些工具。

三个 `vmanomaly` skills 把这层接口封装成可重复执行的工作流：

- **`vmanomaly-query` —— 检查与操作**：面向运行中的实例，处理健康状态、schema、真实查询、验证、profiling、autotune 与检测任务。
- **`vmanomaly-config` —— 构建与验证**：剖析信号，在静态告警与 ML 之间做选择，挑选并调优模型，完成验证，产出可直接部署的配置与告警规则。
- **`vmanomaly-review` —— 审计与改进**：审查已有模型、scheduler 设置、模型与数据的匹配度、误报情况与资源效率，然后用「改动前 / 改动后」的证据重新测试建议的变更。

它们合在一起，让 agent 能走完 **意图 → 真实数据分析 → 经验证的配置 → 持续质量审查**。开发者可以用自然语言询问异常行为、异常分数、告警规则或正在触发的告警，而不必手工拼出每一个 MetricsQL 表达式和 API 请求。

[`v0.3.0`](https://github.com/VictoriaMetrics/mcp-vmanomaly/releases/tag/v0.3.0) 版本的 MCP 新增了 time series 特征分析与共享 autotune；[`v0.3.1`](https://github.com/VictoriaMetrics/mcp-vmanomaly/releases/tag/v0.3.1) 刷新了内嵌的 `vmanomaly v1.30.1` 文档，并加固了工具发现、密钥处理、日志、容器与发布产物。

### 更快的实验，更好的生产吞吐

只有当用户能快速迭代、且同一份配置在生产中依然高效时，这套工作流才算真正顺手。

[`v1.29.4`](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1294) 让在线模型的精确回测在具有代表性的 UI 负载下快了 2 – 200 倍（取决于模型与配置）。UI 也新增了分阶段进度显示，长任务运行时可以看出它当前是在取数、拟合还是推理。

后续版本同样改进了生产路径：

- 高基数的周期性推理可以把模型任务分散（scatter）开来，并批量处理读侧的 series；
- 在线预测区间改用开销更低的数组运算；
- 处理作业使用有界批处理，以摊薄多进程与 IPC 成本；
- 磁盘上的模型操作更高效地复用已打开的产物；
- [`v1.30.1`](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1301) 在 Z-score、MAD、STD、Seasonal Quantile 与 Rolling Quantile 上，把具有代表性的服务阶段拟合提速 1.5 – 2.6 倍、推理提速 1.7 – 2.3 倍（取决于模型、状态模式与数据规模）；
- Seasonal Quantile 具有代表性的每周形态磁盘推理提升 1.8 倍；
- 多核 Temporal Envelope 推理提升约 2 倍。

我们还让精确周期性推理与精确回测保持一致，修复了跨拟合周期的预测缺失或重复问题，并恢复了向后兼容的回测节奏。这些细节很重要：只有部署后的 scheduler 遵循完全相同的因果更新顺序，「看起来不错」的回测才有意义。

### 运行可靠性与护栏

Q2 还带来了一些不太显眼、但能让长期运行部署更值得信任的改动：

- 独立的 datasource 取数超时与处理超时；
- 可选的按查询 series 上限与 stale series 回溯上限；
- 对失败的周期性 scheduler worker 提供有界重启尝试次数与健康指标；
- 基于内容的 hot reload，适用于 Kubernetes ConfigMap 轮转及类似文件系统；
- 更清晰的 datasource 错误，而不是误导性的「空结果」提示；
- 对已有在线状态与 autotune 状态的向后兼容恢复；
- 修正写入器计时与已接受数据点的自监控指标；
- 对瞬时查询任务凭据的更安全处理。

这些改动刻意都不是独立的新工作流。同一份在 UI 或 agent 中验证过的配置，应该能被 scheduler 直接使用、能通过服务指标与日志观测、并且能在重启后恢复。

### 下一步

下一步的方向是：在单个模型之外，继续减少环境搭建的工作量：

- 动态构建器：为 Kubernetes、VictoriaMetrics 与 `node_exporter` 等常见数据源自动发现元数据与重要信号子集，然后产出经过测试的 `vmanomaly`、`vmalert` 以及可选的 dashboard 配置；
- 跨 metrics、logs 与 traces 的辅助根因分析工作流；
- 用于 `vmanomaly` 容量规划与扩缩容的上下文感知容量计算器；
- 与 VictoriaMetrics Cloud 更深度集成；
- 完成向[在线模型](https://docs.victoriametrics.com/anomaly-detection/components/models/#online-models)的迁移，弃用[离线模型](https://docs.victoriametrics.com/anomaly-detection/components/models/#offline-models)；
- 以及 MCP / skills 的进一步改进。

### 常见问题

**2026 年 Q2 的 VictoriaMetrics Anomaly Detection 主要更新了什么？** 主要更新包括：在线 Temporal Envelope 模型、重新设计的 UI、在具有代表性的配置下精确在线模型回测提速 2 – 200 倍、更快的定时在线推理、time series 特征分析与异步共享 autotune API，以及在 UI Copilot、MCP 与 VictoriaMetrics skills 之间共通的一套 AI 辅助工作流。本次回顾也包含收尾并稳定 Q2 成果的 `v1.30.1` 后续版本。

**什么是 Temporal Envelope？** Temporal Envelope 是一个**有界状态**的[在线模型](https://docs.victoriametrics.com/anomaly-detection/components/models/#online-models)，适用于带趋势、changepoint、一种或多种日历模式、节假日以及可选预测的 time series。它的[多变量形态](https://docs.victoriametrics.com/anomaly-detection/components/models/#multivariate-models)还能识别由多个输入 series 之间关系变化引起的异常。它是复杂新配置的首选起点，而 MAD 或 Z-score 对简单平稳信号依然适用。

**Temporal Envelope 会取代 Prophet 和 Isolation Forest 吗？** 对于大多数新的「类 Prophet 预测」与「类 Isolation Forest 多变量」异常检测配置，它是推荐的迁移目标，尤其是在持续[在线自适应](https://docs.victoriametrics.com/anomaly-detection/components/models/#online-models)与有界状态很重要的场景下。已有的[离线模型](https://docs.victoriametrics.com/anomaly-detection/components/models/#offline-models)在弃用期内仍然受支持，而模型选择始终应该在具有代表性的数据上做验证。

**AI Copilot 如何生成生产配置？** 它把自然语言描述的监控目标翻译成查询，检查采样得到的 time series 特征，选择并可选地调优模型，施加业务约束，针对运行中的服务验证结果，并提出可复核的 UI 变更。用户在图表上验证之后，UI 可以同时导出 `vmanomaly` YAML 与基于 anomaly score 的 `vmalert` 规则。

**MCP 与 vmanomaly skills 有什么区别？** MCP 提供的是一层标准化的集成接口，AI 客户端可以通过它调用 `vmanomaly` 的工具、读取产品文档。Skills 描述的则是可重复执行的工作流——例如构建、运维或审查一份异常检测配置——它把这些工具按可靠的顺序组合起来。

**一定要用 AI Copilot 吗？** 不需要。每一条查询、每一项模型设置、每一个验证结果、生成的配置与告警规则，都仍然可以通过 UI 与 API 获得。MCP 与 skills 也支持用兼容的外部 AI 客户端走同一套工作流。

**vmanomaly 能为许多 time series 只调优一个模型吗？** 可以。共享异步 autotune 会对一组有界的 series 采样，并搜索出一份经过验证的模型配置。它可以利用 time series 特征缩小搜索范围、对在线模型使用精确因果验证、施加最大异常数量等业务约束，并把模型状态复杂度作为平局判据。

---

*我是 Fred Navruzov，此前曾在 Competera、Rozetka、TiltingPoint 等乌克兰及国际公司担任 Data Science Lead。自 2023 年起，我在 VictoriaMetrics 带领 Anomaly Detection 团队。*

- [anomaly detection](https://victoriametrics.com/blog/tags/anomaly-detection/)
- [vmanomaly](https://victoriametrics.com/blog/tags/vmanomaly/)
- [observability](https://victoriametrics.com/blog/tags/observability/)
- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [artificial intelligence](https://victoriametrics.com/blog/tags/artificial-intelligence/)

---

## 总结

**关键结论**

- 6 个服务版本，从 v1.29.4 到 v1.30.1
- 5 个 UI 版本，从 v1.7.0 到 v1.8.1
- 关键在于中间那一列——无论拟合历史是 2000 个点还是 5000 个点，序列化后的状态大小都一样，因而不需要为「看得更久」付出线性增长的存储与加载成本

*（本段由正文结构与核心要点自动整理。）*

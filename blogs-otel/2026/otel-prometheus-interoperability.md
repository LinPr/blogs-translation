# 2026 年 Prometheus 与 OpenTelemetry 的互操作性：调研结果

> 原文标题：Prometheus and OpenTelemetry interoperability in 2026: Survey results
> 原文链接：<https://opentelemetry.io/blog/2026/otel-prometheus-interoperability/>
> 发布日期：2026-09-22

---

## 核心要点

- OpenTelemetry 与 Prometheus 社区联合做了一次调研，询问用户如何采集、处理和存储 metrics，目的是用真实用量数据而非假设来判断互操作性的进展
- 共 186 人回应，其中 81 人通过筛选（活跃的 OTel-for-metrics 用户 + 使用与 Prometheus 相邻的后端），并剔除了可观测性厂商员工
- 这正是 49% 受访者「混用」的原因
- 这种划分揭示了用户是在两套体系间迁移，还是长期并存

## 导读

我们做了一次调研，询问 OpenTelemetry 和 Prometheus 的用户如何采集、处理和存储 metrics。目的是用真实的用量数据而不是假设，来理解生态走到了哪一步，以及互操作性是否仍在制造摩擦。（全文分 9 个小节展开。）

---

## 关键结论

1. 自[2024 年调研](https://opentelemetry.io/blog/2024/prometheus-compatibility-survey/)以来，互操作性已有可度量的改善：易用性平均评分从 3.1 升至 3.6，相当于每两位受访者中就有一位把评价提升了一整个档位；认为两者一起使用很困难的受访者比例从 29% 降到 10%。
2. 在基础设施插桩方面，Prometheus exporter 仍是最常用的方式（72%），OTel receiver 紧随其后（57%），近一半受访者同时运行两者，而不是从一种迁移到另一种。
3. 在应用插桩方面，OTel SDK 以 65% 位居最常用，Prometheus SDK 为 52%，41% 的受访者只用 OTel 风格的应用插桩。
4. Prometheus relabeling 规则（54%）与开源 OTel Collector（53%）是最常见的两个处理环节，65% 的受访者运行「原味栈（vanilla stack）」——只用其中之一或两者兼有，管道中没有任何厂商转换或自建 Collector。

## 受访者构成

186 人回应，其中 81 人通过了我们的筛选条件——是活跃的 OpenTelemetry-for-metrics 用户，且使用与 Prometheus 相邻的后端。我们还剔除了可观测性厂商员工，以聚焦终端用户。在分析样本中：

- 所有受访者都是活跃的 OpenTelemetry 用户。
- 所有受访者都使用某种形式的 Prometheus——Prometheus 本体（46%）、Thanos / Cortex / Grafana Mimir 这类开源 Prometheus 兼容后端（42%），或兼容 PromQL 的厂商产品（12%）。
- 受访者的可观测性成熟度很高。48% 认为其组织「已有成熟的可观测性实践」（Expert），41% 正在「建立可观测性实践」（Intermediate），只有 11% 认为自己在可观测性方面是初学者。
- 组织规模偏大。42% 有 1,000 名以上员工，31% 有 100–999 名，15% 有 50–99 名，12% 少于 50 名。

## 易用性随时间的变化

**把 OpenTelemetry 和 Prometheus 一起使用有多容易或多困难？**

今年我们问了与 2024 年那次类似调研相同的问题，看终端用户是否感知到了互操作性的进步。

平均评分上升 0.5 分，从 3.1 到 3.6——就好像每隔一位受访者就往上跳了一整个档位。最明显的变化在「困难」一端：认为两者一起使用很困难的受访者比例降到了 2024 年水平的三分之一左右。而且今年没有人选择「非常困难」。

两年的互操作性工作正在见效。同时，由于最大的单一群体仍落在「既不容易也不困难」，这个领域仍有大量工作要做。

<div style="display: flex; flex-wrap: wrap; gap: 1rem;
            width: 100%; max-width: 100%;">
  <img src="ease-of-use-breakdown.png" alt="分组柱状图，对比 2024 与 2026 年的易用性评分：非常困难 7% → 0%，有些困难 22% → 10%，中立 37% → 40%，有些容易 26% → 33%，非常容易 8% → 17%"
       style="flex: 1 1 45%; min-width: 17rem;">
  <img src="ease-of-use-average.png" alt="柱状图：易用性平均评分，2024 年为 3.1，2026 年为 3.6（五分制）"
       style="flex: 1 1 45%; min-width: 17rem;">
</div>

_**说明**：2024 年的调研没有询问受访者是否就职于可观测性厂商，因此这并不是完全同口径的人群对比。不过，如果把厂商员工放回 2026 年样本（n = 108），易用性评分的结果几乎不变（0%, 10%, 40%, 33%, 17% → 0%, 10%, 41%, 33%, 16%）。为了让今年的结果保持一致口径，我们决定仍然剔除厂商员工。_

## 基础设施 metrics

**你如何做基础设施 metrics 的插桩采集？**

Prometheus exporter 是基础设施 metrics 最常用的单一插桩方式，但 OTel receiver 紧随其后。再往后是内置的 `/metrics` 端点、内置 OTLP push，以及 OpenTelemetry eBPF Instrumentation（OBI）。

看这些方式如何组合，图景显然偏混合，而不是二选一。近一半受访者在基础设施 metrics 上同时混用 Prometheus 与 OTel 两种插桩风格，而不是做彻底迁移。在只使用单一插桩风格的受访者中，纯 Prometheus 风格的使用率是纯 OTel 风格的两倍。

<div style="display: flex; flex-wrap: wrap; gap: 1rem;
            width: 100%; max-width: 100%;">
  <img src="infrastructure-instrumentation-methods.png" alt="柱状图：基础设施插桩方式，Prometheus exporter 72%，OTel receiver 57%，内置 /metrics 端点 43%，内置 OTLP push 26%，OBI 12%，其他 5%，不采集 2%"
       style="flex: 1 1 45%; min-width: 17rem;">
  <img src="infrastructure-instrumentation-styles.png" alt="饼图：基础设施插桩风格，混用 49.4%，仅 Prometheus 风格 30.4%，仅 OTel 风格 15.2%，其他 5.1%"
       style="flex: 1 1 45%; min-width: 17rem;">
</div>

_**说明**：「插桩风格」描述的是受访者只使用某个项目原生的方式，还是两者混用。OTel 风格包括使用 OTel receiver、内置 OTLP push 或 OpenTelemetry eBPF Instrumentation（OBI）。Prometheus 风格包括 Prometheus exporter 或内置 `/metrics` 端点（无 exporter）。4 个「其他」回答是自由填写：Zabbix、Heorku Telemetry（很可能是「Heroku Telemetry」）、textfile collector、Telegraf。这 4 位受访者同时也选择了一个真实的 Prometheus/OTel 方式，但在上面的风格图中，只要填写了自由文本，受访者就会被归入「其他」，无论他还选了什么。_

_**进行中的工作**：Prometheus 与 OTel 社区正在推进让 Prometheus exporter 作为 OTel Collector 发行版运行。讨论仍在进行中，可在[这个 issue](https://github.com/open-telemetry/opentelemetry-collector-releases/issues/1618) 中查看。_

## 应用 metrics

**你如何做应用 metrics 的插桩采集？**

应用插桩的偏好正好相反。OTel SDK 位居首位，Prometheus SDK 紧随其后。OBI 的份额与基础设施插桩大致相同。

插桩风格也发生了偏移。最大的一块（41%）只使用 OTel 风格插桩，几乎是纯 Prometheus 风格的两倍。混用风格者不到三分之一。

<div style="display: flex; flex-wrap: wrap; gap: 1rem;
            width: 100%; max-width: 100%;">
  <img src="application-instrumentation-methods.png" alt="柱状图：应用插桩方式，OTel SDK 65%，Prometheus SDK 52%，OBI 12%，其他 5%，不采集 6%"
       style="flex: 1 1 45%; min-width: 17rem;">
  <img src="application-instrumentation-styles.png" alt="饼图：应用插桩风格，仅 OTel 风格 41.3%，混用 30.7%，仅 Prometheus 风格 22.7%，其他 5.3%"
       style="flex: 1 1 45%; min-width: 17rem;">
</div>

<!-- prettier-ignore-start -->
<!-- 保留下面引文中受访者原本的 "OTEl" 拼写。 -->

_**说明**：在应用插桩中，OTel 风格包括使用 OTel SDK 或 OpenTelemetry eBPF Instrumentation（OBI）。Prometheus 风格包括 Prometheus SDK。同样有 4 个自由填写被我们归入「其他」：already built exporters、Micrometer、textfile collector、jvm-exporter。这 4 个中有 3 个同时也选择了真实的 Prometheus/OTel 方式。有一位受访者原本填写的「Self instrumentation」和「manual instrumentation for OTEl」被重新编码为普通 OTel SDK。_

<!-- prettier-ignore-end -->

## 数据转换

**在把 metrics 送到存储之前，你用什么来处理或转换它们？**

Prometheus relabeling 规则与开源 OTel Collector 是最常见的两个处理环节，两者之间没有明显的领先者。

多数受访者运行原味栈：只用 Prometheus relabeling 规则和/或朴素的 OTel Collector，管道中既无厂商发行版，也无自建 Collector。三种原味模式的比例接近均分。

<div style="display: flex; flex-wrap: wrap; gap: 1rem;
            width: 100%; max-width: 100%;">
  <img src="metrics-transformation-tools.png" alt="柱状图：metrics 转换工具，Prometheus relabeling 与 recording 规则 54%，开源 OTel Collector 53%，Collector 的厂商发行版 11%，自建 Collector 10%，不做任何处理 15%"
       style="flex: 1 1 45%; min-width: 17rem;">
  <img src="vanilla-stack-breakdown.png" alt="饼图：原味栈模式，其他 34.6%，混用 23.5%，仅开源 Collector 22.2%，仅 Prometheus relabeling 与 recording 规则 19.8%"
       style="flex: 1 1 45%; min-width: 17rem;">
</div>

_**说明**：「其他」合并了完全不做转换的受访者（15%，n=12）与使用厂商发行版或自建 Collector 的受访者（20%，n=16）。_

> 💡 **译注**：Prometheus 的 relabeling 发生在**采集时**（`scrape_configs` 的 `relabel_configs` 改写 target 标签，`metric_relabel_configs` 改写样本标签），而 OTel Collector 的转换发生在**数据进入管道之后**（processor 链，如 `transform`、`filter`、`metricstransform`）。前者是拉取模型下「抓之前/抓之后」的标签手术，后者是对已标准化的 OTLP 数据做处理。两者能并存，正是因为如今 Collector 的 `prometheusreceiver` 可以直接拉取 `/metrics` 端点——数据先从 Prometheus 世界进来，再被翻译成 OTel 数据模型。这也是为什么 49% 的受访者「混用」而非迁移。

## 从业者希望改进什么

**你希望我们改进什么，让 OpenTelemetry 和 Prometheus 更好地协同工作？**

我们收到了 19 份开放式回答，提出改进建议。数据中浮现出三个主题：统一 Prometheus 与 OTel 的数据模型（attributes/labels）、更好地处理 resource 属性与元数据、以及命名与格式化的摩擦。此外还有一些个别诉求。Prometheus 维护者 [György "Krajo" Krajcsovits](https://github.com/krajorama) 与 [Arthur Sens](https://github.com/ArthurSens) 逐一过了一遍这些回答，并在下面逐个回应：

- 统一 Prometheus 与 OTel 的数据模型（attributes/labels）
  - 这是一个合理的诉求，我们认可。我们会把它提到 10 月的 Prometheus Dev summit 上讨论。
- Resource 属性与元数据的缺口
  - 这应该由 [native metadata 设计文档](https://docs.google.com/document/d/1yYnyD7oJDvJhzFaigdniq6y302Mvp9gDcJUeAj3pJ0s/edit?tab=t.0#heading=h.5prvoamow70t)来解决。我们必须等待的一件事是完成 OTel Entities 规范。
- 命名与格式化的摩擦
  - 相关的很多东西其实已经存在——[OpenMetrics 2.0 exposition 格式](https://prometheus.io/docs/specs/om/open_metrics_spec_2_0/)允许在代码中直接使用 OTel 风格的名称，PromQL 已支持 UTF-8 metric 名称，Prometheus 的 OTLP receiver 有[可配置的转换策略](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#configuration-file)。这些零件都在，只是还不是默认。这部分我们需要推动。
- 在 Collector 中使用 Prometheus 原生 recording 规则
  - 有一个开放的 [Prometheus 提案](https://github.com/prometheus/proposals/pull/67)和[概念验证 PR](https://github.com/prometheus/prometheus/pull/10529)，用于**采集时（scrape-time）recording 规则**，它不像今天的 recording 规则那样需要一整个 TSDB。由于 OpenTelemetry Collector 的 Prometheus Receiver 把 Prometheus 当作 Go Library 使用，这个提案也会让 Collector 受益。
- 支持 MCP 或 agentic AI 工作流
  - Prometheus 刚把 [Prometheus MCP](https://github.com/prometheus/prometheus-mcp) 项目仓库纳入其 GitHub 组织。这应该能为 Prometheus 启用 MCP 工作流。Prometheus 社区非常希望看到大家开始使用并给出反馈。另外，[native metadata 设计文档](https://docs.google.com/document/d/1yYnyD7oJDvJhzFaigdniq6y302Mvp9gDcJUeAj3pJ0s/edit?tab=t.0#heading=h.5prvoamow70t)也说明了我们计划如何在 Prometheus 中让 agentic AI 工作流变得更好。

## 有趣的观察

### 中型组织可能最深地走向 OTel-native 工具

在我们的数据中，100–999 名员工的组织在应用 metrics 的 OTel SDK 采用率和基础设施 metrics 的 OTel receiver 采用率上都最高。基于 eBPF 的插桩（OBI）并不遵循同样的规律——在这方面，是 1,000+ 的组织明显区别于所有更小的区间。

按组织规模的采用率：

| 组织规模       | OTel SDK<br>（应用） | OTel receiver<br>（基础设施） | eBPF / OBI<br>（基础设施） |
| -------------- | -------------------- | ----------------------------- | -------------------------- |
| 1–49（n = 10） | 40%                  | 20%                           | 20%                        |
| 50–99（n = 12）| 58%                  | 58%                           | 17%                        |
| 100–999（n = 25）| 84%                | 76%                           | 20%                        |
| 1,000+（n = 34）| 62%                 | 53%                           | 3%                         |

我们的假设是：中型组织——大到有专门的平台投入，小到不需要多年迁移计划就能转身——可能正最深地推进到较新的 OTel-native 工具中。

_**说明**：这是一个有趣的观察和一个假设，不是确认的结论：每个区间只有 10–34 位受访者，这些差距都还不足以让这个规模的调研给出确认。_

### 团队类型与后端选择相关

Platform Engineering 与 SRE 团队明显偏向开源 Prometheus 兼容后端（Thanos、Cortex、Mimir），而 Dev 团队偏向另一边，即裸 Prometheus。

这里的分界线看起来是运维归属而非偏好。为整个组织运行 metrics 的团队最终会超出单个 Prometheus 部署的容量，而为自家服务做插桩的团队通常不会。

按团队类型的后端选择——开源 Prometheus 兼容（n = 30）、Prometheus（n = 35）、兼容 PromQL 的厂商产品（n = 8）：

| 团队类型             | 开源 Prometheus 兼容 | Prometheus | 兼容 PromQL 的厂商产品 |
| -------------------- | -------------------- | ---------- | ---------------------- |
| Dev                  | 24%                  | 71%        | 6%                     |
| DevOps               | 23%                  | 62%        | 15%                    |
| Observability        | 29%                  | 41%        | 29%                    |
| Platform Engineering | 69%                  | 31%        | 0%                     |
| SRE                  | 69%                  | 31%        | 0%                     |

_**说明**：Sysadmin（n = 6）与 Operations（n = 2）的受访者已从此表剔除——这两个群体都太小，无法解读——因此表中是 81 位受访者中的 73 位。与前面的细分一样，这里每个区间的数字（8 到 35）都太小，无法得出确定结论。_

## 参与进来

互操作性比两年前明显更容易了，但开放式回答指出了具体的缺口——数据模型差异、resource 属性与元数据的缺口、命名与格式化的摩擦。OpenTelemetry 和 Prometheus 两侧都还有大量工作要做。

欢迎所有人参与贡献。讨论发生在 CNCF Slack 的 [#otel-prometheus](https://cloud-native.slack.com/archives/C01LSCJBXDZ) 频道。

下图概括这份调研给出的整体图景：

```
                   2024               2026
                ┌─────────┐        ┌─────────┐
  易用性均分    │   3.1   │ ──────▶│   3.6   │  +0.5
                └─────────┘        └─────────┘

                ┌─────────┐        ┌─────────┐
  认为「困难」  │   29%   │ ──────▶│   10%   │  约降至 1/3
                └─────────┘        └─────────┘

  最大的单一群体仍是「既不容易也不困难」：40%
  基础设施侧：49% 混用两种风格，30% 仅 Prometheus 风格，15% 仅 OTel 风格
```

---

## 总结

**关键结论**

- OpenTelemetry 与 Prometheus 社区联合做了一次调研，询问用户如何采集、处理和存储 metrics，目的是用真实用量数据而非假设来判断互操作性的进展
- 共 186 人回应，其中 81 人通过筛选（活跃的 OTel-for-metrics 用户 + 使用与 Prometheus 相邻的后端），并剔除了可观测性厂商员工
- 这正是 49% 受访者「混用」的原因

**行文脉络**

- 关键结论
- 受访者构成
- 易用性随时间的变化
- 基础设施 metrics
- 应用 metrics
- 数据转换
- 从业者希望改进什么
- 有趣的观察

*（本段由正文结构与核心要点自动整理。）*

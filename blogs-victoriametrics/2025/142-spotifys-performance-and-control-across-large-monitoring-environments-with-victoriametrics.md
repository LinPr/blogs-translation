# Spotify 借助 VictoriaMetrics 在大规模监控环境中获得性能与掌控力

> 原文标题：Spotify's performance & control across large monitoring environments with VictoriaMetrics
> 原文链接：https://victoriametrics.com/blog/spotifys-performance-and-control-across-large-monitoring-environments-with-victoriametrics/
> 发布日期：2025-12-16

---


## 核心要点

- 如果你想进一步了解 Spotify 的可观测性之旅，欢迎参加我们 2025 年 12 月 18 日的季度 meetup
- 同时支持云与自托管部署，提供很高的运维可见性
- 原有内部 TSDB 存在稳定性与性能限制，导致查询延迟与超时
- 一套定制的、闭源架构，限制了社区支持与可维护性
- 数据摄入与查询性能显著提升

## 导读

当你的活跃时间序列达到数十亿条、需要监控的数据点总数达到数十万亿时，你需要一个既高性能、又运维简单（operational simplicity）的可观测性方案。（全文分 2 个小节展开。）

---

流媒体巨头 Spotify 正是这样的案例。他们的可观测性团队选择了 VictoriaMetrics，作为市场上最快的监控与可观测性方案。

## Spotify 的挑战

> 💡 **译注**：高基数（high cardinality）指某个 label 的取值数量极其庞大（如 `user_id`、`request_id`），它会让索引与内存开销呈爆炸式增长，是时间序列数据库最容易踩到的性能瓶颈之一；VictoriaMetrics 的应对思路是自研索引结构与按需加载的 inverted index。

Spotify 需要替换其陈旧的内部时间序列数据库（Heroic），该数据库已变得过时、难以维护，在大规模下效率低下。

目标是实现一个现代化的时间序列数据库（TSDB），能够高效处理大规模指标摄入与查询、提升仪表盘与告警性能、降低运维开销，并与 Prometheus、OTel、Grafana 等开放可观测性标准对齐。

Spotify 可观测性团队面临的困难：

- 原有内部 TSDB 存在**稳定性与性能限制**，导致查询延迟与超时
- 与现代可观测性系统相比**功能对等性有限**
- 一套定制的、**闭源架构**，限制了社区支持与可维护性
- 随着团队对遗留系统熟悉度下降，**维护开销不断增长**
- 现有告警引擎存在**延迟问题**
- 指标模型不一致，且**难以处理高基数数据**
- 与 Prometheus 及相关开放标准的**兼容性有限**

Spotify 在选定 VictoriaMetrics 之前评估了多家厂商与技术。

他们在评估阶段测试的替代系统，在可扩展性、与现有工具的兼容性以及部署模型灵活性等方面都表现出局限。

*VictoriaMetrics 是「一个健壮、高效且灵活的平台，与 Spotify 的运营与架构要求相符」*

Lauren Roshore，可观测性工程经理

Spotify 可观测性团队有几条评估标准：

- 性能（数据摄入与查询速度）
- 面向大规模分布式负载的可扩展性
- 成本效益（存储、许可）
- 在自管理与托管部署模型之间的灵活性
- 与开源标准的兼容性
- 告警基础设施兼容性
- 运维可维护性

在市场上众多可观测性方案中，VictoriaMetrics 脱颖而出，支撑起 Spotify 的可扩展性与性能目标。

下图示意 Spotify 从 Heroic 迁移到 VictoriaMetrics 的路径与收益：

```
  迁移前                                 迁移后
  ┌──────────────────────────┐          ┌──────────────────────────┐
  │ 自研 TSDB：Heroic        │          │ VictoriaMetrics          │
  │  ├─ 闭源、定制架构       │          │  ├─ Prometheus 兼容 API  │
  │  ├─ 查询延迟 / 超时      │  迁移    │  ├─ 更快的摄入与查询     │
  │  ├─ 告警引擎延迟         │ ───────▶ │  ├─ 可扩展的告警基础设施 │
  │  ├─ 维护开销上升         │          │  ├─ downsampling 控成本  │
  │  └─ 高基数处理困难       │          │  └─ 云 / 自托管灵活选择  │
  └──────────────────────────┘          └──────────────────────────┘
        运维负担重、扩展受限                  运维简化、扩展顺畅
```

## 采用 VictoriaMetrics 的成果

*「Spotify 迁移到 VictoriaMetrics 之后，其监控栈在性能上取得了显著提升，工程运维效率更高，可扩展性也得到增强，足以支撑未来增长。」*

Lauren Roshore，可观测性工程经理

该方案提供了一个健壮、高效且灵活的平台，与团队的运营与架构要求相符。

VictoriaMetrics 现在为 Spotify 可观测性带来的关键收益包括：

- 数据摄入与查询性能显著提升
- Prometheus 兼容的 API 与查询语言
- 架构简化，部署与管理更容易
- 通过 downsampling 与相关控制能力增强数据保留与成本效益
- 同时支持云与自托管部署，提供很高的运维可见性
- 可扩展、高性能的告警基础设施
- 可预期且透明的许可模式
- 仪表盘响应速度与告警评估时间有可见改善

Spotify 在未来数月与数年里不会止步于此，他们会继续在 VictoriaMetrics 与整体可观测性上投入。他们的计划包括：改善 UX 与告警 annotation，以获得更好的值班体验；对时间序列数据做异常检测以支持高级分析；采用 OTel；以及加强可靠性工具（SLO）与 VictoriaMetrics/Grafana 之间的集成。

如果你想进一步了解 Spotify 的可观测性之旅，欢迎[参加我们 2025 年 12 月 18 日的季度 meetup](https://www.youtube.com/watch?v=yuZ_JkOx1uo)。届时 Spotify 的可观测性工程经理 Lauren Roshore 将讲解「How & why we use VictoriaMetrics」。

---

## 总结

**关键结论**

- 如果你想进一步了解 Spotify 的可观测性之旅，欢迎参加我们 2025 年 12 月 18 日的季度 meetup
- 同时支持云与自托管部署，提供很高的运维可见性
- 原有内部 TSDB 存在稳定性与性能限制，导致查询延迟与超时

**行文脉络**

- Spotify 的挑战
- 采用 VictoriaMetrics 的成果

*（本段由正文结构与核心要点自动整理。）*

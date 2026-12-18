# 宣布下载量突破 10 亿，以及围绕 Logs、Traces、Metrics 的产品演进

> 原文标题：Announcing 1B+ Downloads & Product Development With Logs, Traces, Metrics
> 原文链接：https://victoriametrics.com/blog/announcing-1b-downloads-and-product-development-with-logs-traces-metrics/
> 发布日期：2025-11-13

---


## 核心要点

- 相比原有方案，内存占用降低 80%
- 扩展到 7600 万条活跃时间序列
- 为了跟上对时间序列数据、日志与 trace 方案飞速增长的需求，我们把团队扩大了 50%
- VictoriaMetrics 仓库的 PR 数突破 10,000：感谢所有用户！
- udNativeCon North America 2025，这是个与社区交流、分享今年进展的好机会

## 导读

我们此刻正在亚特兰大参加 KubeCon + CloudNativeCon North America 2025，这是个与社区交流、分享今年进展的好机会。（全文分 5 个小节展开。）

---

这是一段忙碌的时期：开发、新版本发布与社区活动不断，而这一切都由我们「交付简单、可靠、高效的监控与可观测性方案」的专注所指引。

## 新产品与以客户为中心的策略推动采用与扩张：下载量突破 10 亿

今年我们在 [Docker Hub](https://hub.docker.com/u/victoriametrics) 上的下载量突破 10 亿大关。这个采用度指标很好地体现了开发者社区与企业社区对我们可观测性平台的信任。

以下是今年的一些主要亮点：

- Docker Hub 上软件下载量突破 10 亿
- 发布了呼声很高的 [VictoriaLogs 集群版](https://docs.victoriametrics.com/victorialogs/cluster/)
- 推出了我们新的开源 trace 数据库 [VictoriaTraces](https://docs.victoriametrics.com/victoriatraces/)
- [VictoriaMetrics 仓库](https://github.com/VictoriaMetrics/VictoriaMetrics/pulls)的 PR 数突破 10,000：感谢所有用户！
- 全球员工规模扩大 50%
- 来自 [Spotify R&D](https://www.youtube.com/watch?v=87koDlpKDR4)、[Prezi](https://www.infoq.com/news/2025/02/prezi-prometheus-victoriametrics/)、[Dreamhost](https://victoriametrics.com/blog/dreamhost-case-study/)、[Hudson River Trading](https://www.hudsonrivertrading.com/hrtbeat/heraclesql-a-python-dsl-for-writing-alerts/) 等的新客户与用户故事……

> 💡 **译注**：可观测性中的 Signal（信号）指 traces、metrics、logs、profiles 这几类遥测数据；同一份请求在不同信号里留下不同形态的记录，只有三类信号并置才能完整回答「出了什么问题」。

下图示意 VictoriaMetrics Stack 今年在三种信号上的产品布局：

```
                        VictoriaMetrics Stack
  ┌───────────────────────────────────────────────────────────────┐
  │                                                               │
  │   Metrics              Logs                  Traces           │
  │   ───────              ────                  ──────           │
  │  VictoriaMetrics     VictoriaLogs         VictoriaTraces      │
  │  ├─ single-node      ├─ single-node       ├─ 新增产品         │
  │  ├─ cluster          └─ cluster（今年新增）└─ OTLP/gRPC 接入  │
  │  └─ Enterprise/FIPS                                           │
  │                                                               │
  │   统一入口：VictoriaMetrics Cloud（新增 ap-southeast-1）      │
  │   辅助：MCP Server、Grafana 专用数据源、AI 文档助手           │
  └───────────────────────────────────────────────────────────────┘
```

## 当用户与客户谈论我们的方案时

**Spotify R&D** [成功迁移](https://www.youtube.com/watch?v=87koDlpKDR4)了他们内部的观测系统 Heroic，改为使用 VictoriaMetrics。这带来了显著的成本节省与更好的用户体验。

今年我们看到了可观的采用增长，而我们衡量成功的标准，是用户真正解决了哪些现实问题。

另一个不错的例子是我们最近的 [**DreamHost**](https://victoriametrics.com/blog/dreamhost-case-study/) 案例研究：当他们迁移到 VictoriaMetrics 时，目标是解决扩展性与资源消耗的挑战。

结果证明了我们产品的效率：

- 相比原有方案，内存占用降低 80%
- 扩展到 7600 万条活跃时间序列
- 每秒处理超过 45 万个数据点的摄入

正如 DreamHost 的 Distinguished Engineer Jordan Tardif 所说，VictoriaMetrics 是「Prometheus, that scales with way less effort & resources.」

我们的联合创始人兼 CEO Artem Navoiev 表示：「今年对公司而言是重要的一步。得益于出色的客户，我们保持自筹资金运营，并持续专注于为工程师打造简单而高效的产品。2026 年我们决心走得更远：三倍投入开源，进一步改进 metrics、logging 与 tracing 方案，并坚守解决核心可观测性问题的承诺。」

## 更多产品开发与重要版本

我们的工程投入既聚焦于长期稳定性，也聚焦于新能力的整合。

以下是今年另外几项重要的产品相关公告：

- [**新的 LTS 版本**](https://victoriametrics.com/blog/victoriametrics-long-term-support-h2-2025-update/)：我们交付了新的长期支持（LTS）版本，为许多企业在关键生产负载上所需的稳定性提供保障。
- [**VictoriaMetrics Cloud 扩张**](https://victoriametrics.com/blog/q3-2025-whats-new-victoriametrics-cloud/)：为服务全球用户，我们的云平台已扩展到新区域，包括在亚洲（ap-southeast-1）的新部署。VictoriaMetrics Cloud 可轻松扩展，同时把监控成本降低 5 倍。
- **面向 AI 集成的 MCP Server**：我们发布了新的 VictoriaMetrics MCP server。该工具使用 Model Context Protocol，让 AI 与 LLM 工具把你的 VictoriaMetrics 部署作为数据源，从而用自然语言查询可观测性数据。
- [**AI 驱动的文档**](https://docs.victoriametrics.com/)：为改善用户体验，我们在官方文档中集成了一个新聊天机器人，帮助用户更快找到技术答案、更高效地浏览资源。
- **专为** [**VictoriaMetrics**](https://grafana.com/grafana/plugins/victoriametrics-metrics-datasource/) **与** [**VictoriaLogs**](https://grafana.com/grafana/plugins/victoriametrics-logs-datasource/) **打造的 Grafana 数据源**：这些新数据源提供无缝集成与更强的监控能力，让工程师在用上 VictoriaMetrics 与 VictoriaLogs 的效率与可靠性的同时，享受 Grafana 的强大特性。

## 欢迎新人才，推动创新

为了跟上对时间序列数据、日志与 trace 方案飞速增长的需求，我们把团队扩大了 50%。新增同事分布在 Customer Success、Developer Advocacy，以及为开源与企业版提供支持的工程岗位。这一战略性增长，体现了我们为不断扩大的多元客户群提供一流支持与创新方案的决心。

## 社区与活动

与开源社区保持连接始终是优先事项。今年我们的团队参与了大量活动，包括 LinuxFest Northwest、KubeCon Europe、SREday Cologne、PromCon EU，以及许多 KubeCon CloudNativeDay（KCD）聚会。

我们在本周举行的 KubeCon 亚特兰大延续了这一传统。我们在现场讨论高基数（high-cardinality）、多租户（multi-tenancy）与长期存储相关的技术挑战，或演示 VictoriaMetrics 如何帮你简化可观测性 stack。

下周我们将带着四场演讲，前往德国纽伦堡参加 [Open Source Monitoring Conference（OSMC）](https://osmc.de/)。我们在会议现场也会设有展台，欢迎前来！我们很乐意与你交流，并帮助解答任何与开源监控和可观测性相关的问题。到时见！

---

## 总结

**关键结论**

- 相比原有方案，内存占用降低 80%
- 扩展到 7600 万条活跃时间序列
- 为了跟上对时间序列数据、日志与 trace 方案飞速增长的需求，我们把团队扩大了 50%

**行文脉络**

- 新产品与以客户为中心的策略推动采用与扩张：下载量突破 10 亿
- 当用户与客户谈论我们的方案时
- 更多产品开发与重要版本
- 欢迎新人才，推动创新
- 社区与活动

*（本段由正文结构与核心要点自动整理。）*

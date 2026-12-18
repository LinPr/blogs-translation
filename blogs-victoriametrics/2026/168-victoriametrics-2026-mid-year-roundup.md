# VictoriaMetrics 2026 年中回顾

> 原文标题：VictoriaMetrics 2026 Mid Year Roundup
> 原文链接：https://victoriametrics.com/blog/victoriametrics-2026-mid-year-roundup/
> 发布日期：2026-07-13

---


## 核心要点

- VictoriaTraces 在 2026 年开发非常活跃，发布了 10 个新版本（还在继续）
- 在运维侧，VictoriaMetrics Kubernetes Operator 引入了长期支持（LTS）线（v0.68.x），具备明确的支持窗口，并新增了 dry-run 模式
- 从 GitHub 下载 4,476,294 次
- 从 Docker Hub 与 Quay 下载 32,670,000 次
- 2026 年上半年，我们在 metrics、logs、traces、cloud 与 Kubernetes operator 各个方向上都交付了大量改进

## 导读

2026 年上半年，我们在 metrics、logs、traces、cloud 与 Kubernetes operator 各个方向上都交付了大量改进。 无论在开源组件还是企业版方案上，我们的主要关注点都是性能、稳定性，以及让可观测性在日常使用中更容易采纳、 更容易运维。（全文分 5 个小节展开。）

---

2026 年上半年，我们在 metrics、logs、traces、cloud 与 Kubernetes operator 各个方向上都交付了大量改进。
无论在开源组件还是企业版方案上，我们的主要关注点都是性能、稳定性，以及让可观测性在日常使用中更容易采纳、
更容易运维。

本次回顾汇总了迄今为止最重要的变更，同时也简要回望 2025 年那些如今开始产生收益的关键异常检测改进。

## VictoriaMetrics 可观测性栈的关键数字

在所有 VictoriaMetrics OSS 产品上，我们目前统计到……

- GitHub 新增 3300+ star（全部仓库合计突破 21,000 ⭐️）。
- 从 GitHub 下载 4,476,294 次。
- 从 Docker Hub 与 Quay 下载 32,670,000 次。
- 发布 70+ 个版本。
- 30+ 位活跃的第三方贡献者。
- 关闭 622 个 issue。
- 合并 1,715 个 PR（不含 bot）。

下图示意 2026 上半年各产品线的演进方向：

```
                   2026 H1 演进主线
┌──────────────┬──────────────┬──────────────┬──────────────┐
│ VictoriaMetrics │ VictoriaLogs │ VictoriaTraces │ Operator     │
├──────────────┼──────────────┼──────────────┼──────────────┤
│ 代理支持      │ Splunk HEC   │ API 兼容性    │ LTS v0.68.x  │
│ VMUI 增强     │ CSV 导出     │ Tempo 查询    │ 1 年支持窗口 │
│ 后端路由安全  │ K8s 采集     │ 摄入可靠性    │ dry-run 模式 │
│ CORS 行为     │ LogsQL 新算子 │ pipeline 自观测│              │
│ 原生 histogram│ 新 Web UI    │ → 进入 Cloud  │              │
└──────────────┴──────────────┴──────────────┴──────────────┘
        │              │              │               │
        └──────────────┴──────┬───────┴───────────────┘
                              ▼
              ┌───────────────────────────────────┐
              │ 企业版 / Cloud / vmanomaly        │
              │ LTS v1.136.x · VictoriaLogs GA    │
              │ MCP Server · PrivateLink · AI 助手│
              └───────────────────────────────────┘
```

值得注意的是，这一时期的变更几乎都围绕同一个取舍：**在不牺牲性能的前提下，把三类信号（metrics / logs /
traces）逐步收敛到同一套运维模型上**。

> 💡 **译注**：`staleness_interval` 是 stream aggregation 中的一个概念——当一个聚合窗口内没有收到新样本时，
> 多久之后把上一轮聚合结果标记为「过期」并重新输出。原来取 `2 * interval` 意味着至少要等两个周期才会 flushed，
> 在 scrape 有间隙的场景下会导致曲线出现虚假的尖峰/跌落；改成 `1 * interval` 后聚合结果与原始采样节奏更贴近。

## 2026 上半年回顾

### 开源项目

VictoriaMetrics 获得了多项改进，包括更好的代理支持、VMUI 增强、更安全的后端路由、改进的 CORS 行为、
对 Prometheus 原生 histogram 摄入的支持，以及针对摄入卡顿与启动 panic 的修复。

VictoriaLogs 持续演进，带来了 [Splunk HEC 支持](https://victoriametrics.com/blog/victoriametrics-april-2026-ecosystem-updates/)、
CSV 导出、更懂 Kubernetes 的采集改进、新的 LogsQL 操作符，以及更强大的探索用 Web UI。

VictoriaTraces 在 2026 年开发非常活跃，发布了 10 个新版本（还在继续）。主要主题是 API 兼容性、
[Tempo 查询支持](https://docs.victoriametrics.com/victoriatraces/querying/grafana/#grafana-tempo-datasource)、
摄入可靠性，以及 tracing pipeline 自身的可观测性。这些变更落地的同时，把 VictoriaTraces 引入
VictoriaMetrics Cloud 的工作也刚刚启动。

在运维侧，VictoriaMetrics Kubernetes Operator
[引入了长期支持（LTS）线（v0.68.x）](https://victoriametrics.com/blog/operator-lts/)，具备明确的支持窗口，并新增了 dry-run 模式。

### 企业版与 Cloud

2026 年，VictoriaMetrics 引入了新的 LTS 线
（[v1.136.x](https://docs.victoriametrics.com/victoriametrics/changelog/#v113612)），在摄入与查询两侧带来多项
性能与稳定性改进，并修复了 OpenTelemetry 摄入与查询求值优先级方面的重要 bug。

[VictoriaLogs 在 VictoriaMetrics Cloud 中正式 GA](https://victoriametrics.com/blog/q1-2026-whats-new-victoriametrics-cloud/)，
为 Cloud 用户带来完全托管的日志方案。VictoriaMetrics Cloud 还新增了
[托管 MCP Server](https://victoriametrics.com/blog/q1-2026-whats-new-victoriametrics-cloud/)、带更丰富预设目录的新规则编辑器、
更透明的 token 限额、所有区域的 PrivateLink，以及增量备份。

VictoriaMetrics Anomaly Detection（vmanomaly）在 2025 年的基础上继续建设，带来了新的 UI 交互设计、
[内置于 UI 的 AI copilot](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2026-q1/)、更多 playground，
以及减少误报的模型无关控制项。

## 发布 VictoriaMetrics v1.146.0

六月迎来了 [VictoriaMetrics](https://docs.victoriametrics.com/victoriametrics/) 的新版本。1.146.0 引入以下变更：

- Stream Aggregation：使用聚合规则 interval 作为[默认 staleness\_interval](https://docs.victoriametrics.com/victoriametrics/stream-aggregation/configuration/#stream-aggregation-config)，
  而不是 `2 * interval`，从而减少样本之间存在间隙时产生的尖峰。
- vmagent：新增
  [-remoteWrite.inmemoryQueues 参数](https://docs.victoriametrics.com/victoriametrics/vmagent/#on-disk-persistence-and-data-processing-order)，
  让最近摄入的数据优先于存放在基于文件的持久队列中的历史数据，从而在磁盘队列变得过大、需要数小时（甚至数天）
  才能排空时，实时 metrics 仍然可见；这有助于用户在积压期间恢复可观测性，但可能会给仍在队列中的旧数据
  引入间隙或乱序样本。
- vmagent：新增 [-promscrape.cluster.shardByLabels 参数](../shardbylabels)，用于选择 cluster 模式下在多个
  vmagent 实例之间对抓取目标做分片时依据的 target label。这支持「先按 service name 分片、再在同一个 vmagent
  中用 stream aggregation 丢弃 instance label」这类部署形态。
- vmstorage：避免更多在基于 NFS 的挂载点上删除目录时发生的 panic 场景。
- Metrics metadata：修复 metadata 解析与暴露中的若干问题。

阅读[完整 changelog](https://docs.victoriametrics.com/victoriametrics/changelog/#v11460)。

## 社区、Airbnb、OpenAI 与会议

社区使用量持续增长，其中有两个值得关注的高层级用例涉及 VictoriaMetrics OSS。

四月，[Airbnb 介绍了其高吞吐 metrics pipeline 的迁移](https://victoriametrics.com/blog/how-airbnb-built-a-high-volume-metrics-pipeline-with-opentelemetry-and-vmagent/)：
从 StatsD 与 Veneur 迁移到 OpenTelemetry 与 vmagent。他们的部署在单个生产集群中每秒处理 1 亿个样本。

二月，[OpenAI Harness 实验使用了 VictoriaMetrics 栈](https://victoriametrics.com/blog/observability-lessons-from-openai/)
（VictoriaMetrics、VictoriaLogs 与 VictoriaTraces）作为编码循环的可观测性层，为 Codex 提供 metrics、logs
与 traces，把统一可观测性带到了 AI 驱动的工作流中。对于类似部署，Alexander 那份关于
[如何观测 AI agent](https://victoriametrics.com/blog/ai-agents-observability/index.html) 的指南（使用 OpenTelemetry 与
VictoriaMetrics）提供了实用参考。

在活动方面，团队参加了 [KubeCon Amsterdam 与 CloudNativeCon Europe](https://victoriametrics.com/blog/victoriametrics-at-kubecon-amsterdam/)，
以及区域会议，包括 LinuxFest Northwest、StackConf、Observability Summit North America 与 Linux NorthWest Fest。
演讲主题集中在降低可观测性成本、设计多层级架构，以及大规模地用 VictoriaMetrics 运维 OpenTelemetry。
我们也通过 meetup 与 AMA 收集用户反馈，用来规划路线图。

## 下一步

展望 2026 年余下的时间，重点仍然是加深 metrics、logs、traces、异常检测与托管云平台之间的集成，同时继续
把性能和可运维性放在首位。在云侧，这意味着把 VictoriaTraces 带到 VictoriaMetrics Cloud、完成 SOC 2 认证、
简化私有连接，并让 cluster 定价向基于算力的模型演进，同时对消费量提供更清晰的可见性。

- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [victorialogs](https://victoriametrics.com/blog/tags/victorialogs/)
- [victoriatraces](https://victoriametrics.com/blog/tags/victoriatraces/)
- [observability](https://victoriametrics.com/blog/tags/observability/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [new features](https://victoriametrics.com/blog/tags/new-features/)
- [community](https://victoriametrics.com/blog/tags/community/)
- [talks](https://victoriametrics.com/blog/tags/talks/)

---

## 总结

**关键结论**

- VictoriaTraces 在 2026 年开发非常活跃，发布了 10 个新版本（还在继续）
- 在运维侧，VictoriaMetrics Kubernetes Operator 引入了长期支持（LTS）线（v0.68.x），具备明确的支持窗口，并新增了 dry-run 模式
- 从 GitHub 下载 4,476,294 次

**行文脉络**

- VictoriaMetrics 可观测性栈的关键数字
- 2026 上半年回顾
- 发布 VictoriaMetrics v1.146.0
- 社区、Airbnb、OpenAI 与会议
- 下一步

*（本段由正文结构与核心要点自动整理。）*

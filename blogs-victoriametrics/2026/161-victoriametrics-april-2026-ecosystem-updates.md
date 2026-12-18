# VictoriaMetrics 2026 年 4 月生态更新

> 原文标题：VictoriaMetrics April 2026 Ecosystem Updates
> 原文链接：https://victoriametrics.com/blog/victoriametrics-april-2026-ecosystem-updates/
> 发布日期：2026-05-06

---


## 核心要点

- Airbnb 目前处理的量已达 每秒 1 亿个 sample
- 增强的条件统计：stats pipe 中新增 switch(case ..., default ...)，简化 2xx、4xx、5xx 这类分组计数
- 其他方面，4 月整个 VictoriaMetrics Observability Stack 都有新版本发布
- 该 bug 于 v1.132.0 引入
- 在 v1.140.0、v1.136.4 和 v1.122.19 中存在一个已知的严重问题：二元运算优先级可能被错误求值，导致查询结果不符合预期

## 导读

我们非常高兴地得知，[vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 帮助 Airbnb 将其高吞吐 metrics pipeline 从 StatsD 和 Veneur 迁移到了 OpenTelemetry。Airbnb 目前处理的量已达 **每秒 1 亿个 sample**。关于这次迁移的更多细节，可以阅读以下文章：（全文分 5 个小节展开。）

---

> 💡 **译注**：sample 是 metrics 数据的最小单位，指「某个 time series 在某个时间点上的一个数值」。一个 sample 由 metric name、一组 label，以及 (timestamp, value) 唯一确定。因此「每秒 1 亿个 sample」描述的是写入吞吐，而不是「1 亿个不同的 time series」——后者是 cardinality 的范畴，两者相差可能几个数量级。

- The Airbnb Tech Blog：[Building a high-volume metrics pipeline with OpenTelemetry and vmagent](https://medium.com/airbnb-engineering/building-a-high-volume-metrics-pipeline-with-opentelemetry-and-vmagent-c714d6910b45)
- InfoQ：[Airbnb Migrates High-Volume Metrics Pipeline to OpenTelemetry](https://www.infoq.com/news/2026/04/airbnd-opentelemetry-vmagent/)

其他方面，4 月整个 VictoriaMetrics Observability Stack 都有新版本发布。我们为 **VictoriaMetrics 发布了若干重要 bugfix**，并为 VictoriaLogs 带来了许多新特性。

本期发布综述涵盖以下组件的更新：

- [VictoriaMetrics](#vm)
- [VictoriaLogs](#vl)

## VictoriaMetrics v1.141.0 与 v1.142.0 提供重要 bugfix

这两个版本主要聚焦于 bug 修复，其中包括两个严重问题。用户应避免使用受影响的版本，或升级到最新版本。

### 严重问题

**OpenTelemetry ingestion 问题**

在启用 [`-opentelemetry.usePrometheusNaming` flag](https://docs.victoriametrics.com/victoriametrics/integrations/opentelemetry/#label-sanitization) 时，[OpenTelemetry ingestion](https://docs.victoriametrics.com/victoriametrics/integrations/opentelemetry/) 存在一个 bug：metric name 可能会根据「上一次处理的 metric」被错误修改。例如，如果 metric `http_requests` 带有 `Unit: seconds`，而下一个 metric 没有 unit（例如 `cpu_usage`），那么后者可能被错误地按上一个 unit 写入（例如变成 `cpu_usage_seconds`）。更多信息见 [#10889](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/10889)。

Bugfixes

该 bug 于 [v1.132.0](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2025/#v11320) 引入。从 v1.132.0 起的所有版本（包括 LTS v1.136.0-v1.136.6）均受影响。LTS v1.122.x 不受此 bug 影响。

如果你正在运行上述任一版本、使用了 OpenTelemetry 且设置了该 flag，请升级到已修复的版本：

- [v1.142.0](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11420)
- [v1.136.8](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11368)

**二元运算优先级错误**

在 **v1.140.0、v1.136.4 和 v1.122.19** 中存在一个已知的严重问题：二元运算优先级可能被错误求值，导致查询结果不符合预期。例如，形如 `10 - (3 + 3 + 4)` 的表达式会被求值为 `10 - 3 + 3 + 4`。

**请勿在生产环境升级或使用这些版本**。请改用已修复的版本，例如 [v1.136.8](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11368) 或 [v1.142.0](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11420)。

更多细节请阅读 GitHub 上的 [#10856](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/10856)。

### v1.141.0 与 v1.142.0 中的重要改进

- 可配置的未来 sample retention：[新增 `-futureRetention` flag](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#retention)。此前，日期在未来的 sample 最多只保留 2 天；现在这个窗口可配置。这对写入预测、预报类数据的工作负载很有用。
- VMUI 中更准确的 alert 调试：在 Alert 视图点击 **Run Query** 并跳转到 Query 执行 tab 时，UI 现在会保留 alert 参数（例如 group `interval`、`evaluationTime`）。这让 Query tab 的行为更接近真实的 alert 求值，减少困惑。
- cluster Grafana dashboard 中的 metadata 可见性：Metadata ingestion [现在会体现在 cluster dashboard 上](https://github.com/VictoriaMetrics/VictoriaMetrics/blob/master/dashboards/victoriametrics-cluster.json)。由于 metadata 处理可能消耗相当多的资源，这一信息让你能在影响集群之前就发现潜在问题。
- metadata 的租户归属修正：通过多租户端点写入、或用 `__tenant_id__` 抓取到的 metadata，现在会正确关联到对应 tenant。

阅读 changelog：

- [v1.141.0](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11410)
- [v1.142.0](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11420)

## VictoriaLogs v1.50.0 现已支持 Splunk Ingestion

- Splunk HEC ingestion：VictoriaLogs 支持兼容 Splunk HEC 的端点，例如 `/services/collector/event` 与 `/insert/splunk/services/collector/event`，从而让 Splunk HEC 客户端（例如 [Docker 的 Splunk logging driver](https://docs.docker.com/engine/logging/drivers/splunk/)）能够[以最小的改造把日志发送到 VictoriaLogs](https://docs.victoriametrics.com/victorialogs/data-ingestion/splunk/)。
- vlagent 中基于文件的采集：[vlagent](https://docs.victoriametrics.com/victorialogs/vlagent/) 可以采集 `-fileCollector.glob` 匹配到的文件中的日志，保存读取 checkpoint，附加 `file` 与 `hostname` 字段，并支持常见的 create/rename 日志轮转策略，因此可以从 `/var/log/nginx/*.log` 这类路径方便地采集应用日志，无需额外的日志 shipper。
- 多字段 LogsQL 搜索：[LogsQL](https://docs.victoriametrics.com/victorialogs/logsql/) 现在支持字段前缀过滤，例如 `kubernetes.*:nginx` 与 `*:error`，在动态或嵌套字段组上搜索时无需枚举每个字段名；同时在性能敏感场景仍可使用精确的字段过滤。
- Loki JSON message 字段前缀：[Loki ingestion](https://docs.victoriametrics.com/victorialogs/data-ingestion/promtail/#parsing-log-message) 支持 `-loki.messageFieldsPrefix` 与查询参数 `message_fields_prefix`；从日志 message 中提取的 JSON 字段可以用诸如 `msg.` 的前缀存储，减少与 stream label 或既有字段的命名冲突。
- 原生 Datadog Agent 路径：除了 `/insert/datadog/…`，VictoriaLogs 还直接接受 Datadog 默认的 `/api/v2/logs` 与 `/api/v1/validate` 路径，这简化了 [Datadog Agent 与 serverless Datadog 的部署](https://docs.victoriametrics.com/victorialogs/data-ingestion/datadog-agent/)，不再需要通过 vmauth 改写路径。

[阅读 changelog](https://docs.victoriametrics.com/victorialogs/changelog/#v1500)

## VictoriaLogs v1.49.0 亮点

- CSV 导出：`/select/logsql/query` 返回的日志[现在可以输出为 CSV 格式](https://docs.victoriametrics.com/victorialogs/querying/#querying-logs-in-csv-format)，[Web UI](https://docs.victoriametrics.com/victorialogs/querying/#web-ui) 也支持把日志下载为 CSV，便于在 Excel、Google Sheets 中使用、与团队共享，或作为工单附件。
- 更好的 `_stream` ingestion：VictoriaLogs 可以[写入](https://docs.victoriametrics.com/victorialogs/data-ingestion/)带有预格式化 `_stream` 字段的日志，让重新导入类任务更容易。此外，VictoriaLogs 现在会校验 `_stream` 与行字段是否匹配，以便尽早发现错误的 metadata。
- 新的多租户原生端点：新增 `/insert/multitenant/native`，用于从 [vlagent 以原生格式发送混合 tenant 的日志](https://docs.victoriametrics.com/victorialogs/vlagent/#multitenancy)；推荐用它替代 `/internal/insert`。
- 全局过滤传播：`options(global_filter=(...))` 可以定义一个在[子查询](https://docs.victoriametrics.com/victorialogs/logsql/#subqueries)中通用的过滤条件，减少 join、union 与嵌套查询里的重复书写。
- 增强的条件统计：[stats pipe](https://docs.victoriametrics.com/victorialogs/logsql/#stats-pipe) 中新增 `switch(case ..., default ...)`，简化 2xx、4xx、5xx 这类分组计数。
- 支持标准差：引入 [`stddev(...)` stats 函数](https://docs.victoriametrics.com/victorialogs/logsql/#stddev-stats)，用于分析 latency 或 payload size 等数值的波动程度。
- LogsQL 中的静态数据：查询现在可以用 `join by (...) rows(...)` 为[日志补全](https://docs.victoriametrics.com/victorialogs/logsql/#enriching-logs-with-static-fields)预定义的静态字段，或用 `union rows(...)` [追加静态行](https://docs.victoriametrics.com/victorialogs/logsql/#adding-static-logs)。对于少量 lookup 数据、标签或快速对比很有用，无需在 VictoriaLogs 之外准备额外数据。
- 字段发现改进：`field_names` 与 `field_values` pipe [现在支持子串过滤](https://docs.victoriametrics.com/victorialogs/querying/#querying-stream-field-names)，字段/stream 发现的 HTTP API 也支持 filter 查询参数。
- Web UI 中更方便的过滤：在日志详情里，你现在可以直接从 UI 中纳入或排除某个字段值。这样调查时无需为每一次小的下钻手动改写查询，节省时间。
- Web UI 中的 LogsQL 示例：新增了带分类的查询示例弹窗，初学者可以挑一个模式立刻运行。

  下图示意 VictoriaLogs 的写入与查询端点，以及新增的查询示例入口：

```
        日志来源                     VictoriaLogs                   用户
  ┌──────────────────┐        ┌──────────────────────┐      ┌──────────────┐
  │ Splunk HEC client │──┐     │  ingestion 端点      │      │  Web UI      │
  │ Docker log driver │  │     │  /services/collector │      │  ┌────────┐  │
  └──────────────────┘  │     │  /insert/splunk/...  │      │  │ 示例   │  │
  ┌──────────────────┐  ├────▶│  /api/v2/logs        │      │  │ 查询   │  │
  │ Datadog Agent    │  │     │  /api/v1/validate    │      │  └────────┘  │
  └──────────────────┘  │     │  /insert/multitenant │      │  ┌────────┐  │
  ┌──────────────────┐  │     │    /native           │      │  │ CSV    │  │
  │ vlagent          │──┘     └──────────┬───────────┘      │  │ 导出   │  │
  │ -fileCollector   │                   │                  │  └────────┘  │
  │  .glob           │                   ▼                  └──────┬───────┘
  └──────────────────┘        ┌──────────────────────┐             │
                              │  storage             │◀────────────┘
                              │  LogsQL 查询          │   /select/logsql/query
                              │  field_names / values │
                              └──────────────────────┘
```

  VictoriaLogs VMUI 中新增的查询示例弹窗
- hits 图也得到改进：点击图例项现在会聚焦某个 series 或显示全部 series，Cmd/Ctrl-click 则切换隐藏/显示。其他操作移到了 hover 菜单中。

[阅读 changelog](https://docs.victoriametrics.com/victorialogs/changelog/#v1490)

## Changelog

- [VictoriaMetrics v1.142.0](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11420)
- [VictoriaMetrics v1.141.0](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11410)
- [VictoriaLogs v1.50.0](https://docs.victoriametrics.com/victorialogs/changelog/#v1500)
- [VictoriaLogs v1.49.0](https://docs.victoriametrics.com/victorialogs/changelog/#v1490)

## 社区亮点

4 月期间，VictoriaMetrics 参与了多场社区活动：

- KubeCon + CloudNativeCon Europe Amsterdam：这些活动汇聚了 13,500 名参会者，是有史以来规模最大的一届。我们很高兴在展台与用户交流、做演讲并参与 panel 讨论。
  - 我们还举办了有史以来第一场 after party：「After Deploy」。演讲与照片见[我们的博客](https://victoriametrics.com/blog/victoriametrics-at-kubecon-amsterdam/)。
  - Roman 与 Jiekun 在 KubeCon 上关于[如何在 OpenTelemetry 中削减 90% 分布式追踪带宽](https://www.youtube.com/watch?v=ehKzt_kGEeM)的演讲已整理成博文。在这里阅读：[Optimizing Tail Sampling in OpenTelemetry with Retroactive Sampling](https://victoriametrics.com/blog/kubecon-eu-2026-sampling/)。
- VictoriaMetrics Virtual Meetup：今年的 Virtual Meetup 于 4 月举行。我们介绍了 Q1 的 roadmap 更新、Anomaly Detection 的进展、VictoriaMetrics Cloud 与 VictoriaLogs 的更新，甚至还留出了 AMA 时间。[在 YouTube 上观看录像](https://www.youtube.com/watch?v=v5VT0hthH7I)。
- LinuxFest Northwest（4 月 24–26 日，Bellingham）：作为 Gold sponsor，我们做了多场演讲，涵盖在 SIEM 系统中使用 VictoriaMetrics 做可观测性、homelab 监控搭建、智能路由优化，以及成本优化的 Kubernetes 可观测性。
- StackConf（4 月 28–29 日，慕尼黑）：VictoriaMetrics 是 Bronze sponsor，带来了关于「在传输过程中聚合 metrics 以降低 cardinality」以及「用 VictoriaMetrics 结合 OpenTelemetry Collector 构建全 OSS 可观测性栈」的分享。

以上就是 4 月的全部内容。期待 5 月有更多进展与精彩活动。感谢阅读！

---

## 总结

**关键结论**

- Airbnb 目前处理的量已达 每秒 1 亿个 sample
- 增强的条件统计：stats pipe 中新增 switch(case ..., default ...)，简化 2xx、4xx、5xx 这类分组计数
- 其他方面，4 月整个 VictoriaMetrics Observability Stack 都有新版本发布

**行文脉络**

- VictoriaMetrics v1.141.0 与 v1.142.0 提供重要 bugfix
- VictoriaLogs v1.50.0 现已支持 Splunk Ingestion
- VictoriaLogs v1.49.0 亮点
- Changelog
- 社区亮点

*（本段由正文结构与核心要点自动整理。）*

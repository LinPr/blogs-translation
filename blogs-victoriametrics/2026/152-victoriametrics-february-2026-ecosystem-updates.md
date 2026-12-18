# VictoriaMetrics 2026 年 2 月生态更新

> 原文标题：VictoriaMetrics February 2026 Ecosystem Updates
> 原文链接：https://victoriametrics.com/blog/victoriametrics-february-2026-ecosystem-updates/
> 发布日期：2026-02-25

---


## 核心要点

- 数据丢失前的提前预警：新增的 vmagent 告警会在持久队列空间用尽前 12 小时和 4 小时通知你，让你有时间在指标开始被丢弃之前做出反应
- 新的 LTS 线：v1.136 LTS 发布，同时 v1.110 LTS 结束支持
- 新的 LTS 线 v1.136 已启动：这意味着 v1.110 LTS 已到生命周期终点，不再受到支持
- pt-index 稳定性改进：与 v1.133.0 引入的 partition index 相关的所有已知问题都已修复
- VictoriaLogs：v1.46.0、v1.45.0、v1.44.0

## 导读

这个月让我们非常兴奋的是，[OpenAI 在内部使用了 VictoriaMetrics Stack](https://openai.com/index/harness-engineering/) —— 包括 VictoriaMetrics、VictoriaLogs 与 VictoriaTraces —— 在他们的 Harness 工程实验中，这一点在他们的架构图里可以看到。（全文分 3 个小节展开。）

---

这是把可观测性与 AI agent 结合的一个很好的方式。那篇文章值得一读，简而言之：他们搭建了一套临时、隔离的可观测性栈，为 Codex 提供 metrics、logs 与 traces，帮助 AI 获得更多上下文，从而为它的编码循环补充有价值的信息。统一的栈带来了这类「短生命周期、AI 优先」工作流所需的可扩展性，OpenAI 的场景正是如此。

如果你想复刻他们的搭建方式，Alexander 那篇[用 OpenTelemetry 与 VictoriaMetrics 观测 AI agent](https://victoriametrics.com/blog/ai-agents-observability/index.html) 的完整指南是最好的起点。

本轮更新覆盖以下产品的发布：

- [VictoriaMetrics](#vm)
- [VictoriaLogs](#vl)

## VictoriaMetrics v1.136.0 与 v1.135.0

VictoriaMetrics 有什么新东西？

- 新的 LTS 线：v1.136 LTS 发布，同时 v1.110 LTS 结束支持。
- 可靠性与稳定性提升：修复所有已知的 partition index 问题，并改进对「慢速或不可靠客户端」的写入处理。
- VMUI 可见性增强：新增*按内存占用排列的 Top Queries*、上下文感知的 label 自动补全，以及改进的 drilldown 面板（可直接跳到相关源码）。
- vmagent 与 vmauth 配置更灵活：包括按后端独立的写入队列、带缓冲的代理，以及队列空间不足的主动告警。
- 性能与易用性优化：更智能的 OpenTelemetry 流式解析、支持代理环境变量，以及从 Grafana 仪表盘直接跳转到源码。

**VictoriaMetrics [v1.136.0](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11360) 已发布**

- **新的 LTS 线 v1.136** 已启动：这意味着 v1.110 LTS 已到生命周期终点，不再受到支持。
- pt-index 稳定性改进：与 [v1.133.0](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11330) 引入的 partition index 相关的所有已知问题都已修复。
- VMUI 中按内存占用排列的 Top queries：[Top Queries](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#top-queries) 页面现在会列出平均内存占用最高的查询，为查询分析增加了「内存」这一维度。
- VMUI 中的上下文感知建议：label 自动补全现在会考虑已经选中的 label filter，从而在 high cardinality 环境中减少噪音。
- 流式 OpenTelemetry 写入：较大的 OpenTelemetry 请求现在以流式方式处理，并正确复用与重置 buffer，降低内存峰值。
- 支持代理环境变量：所有组件现在都正确处理标准的代理变量 `HTTP_PROXY`、`HTTPS_PROXY` 与 `NO_PROXY`。
- 在 Logging rate 面板中查看相关源码：Grafana 仪表盘里的 `Logging rate` drilldown 面板可以直接链接到相应源码。
- VictoriaMetrics 各组件多项 bug 修复与稳定性改进：包括升级到 Go 1.26.0 与基础 Alpine 镜像的安全更新。

logging rate 面板展示相关源码

所有变更请看完整 [changelog](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11360)。

**[v1.135.0](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11350) 的亮点**

- 对慢速或外部客户端的写入更可靠：vmauth 现在可以在向上游转发前缓冲请求体（buffer request body）。这避免了慢速客户端（例如弱网环境下的 IoT 设备）占满并发上限、即使后端还有余量也导致写入被丢弃。
- 混合后端的 vmagent 配置更简单：vmagent 现在支持为每个 remote write URL 设置不同的 [`-remoteWrite.queues`](https://docs.victoriametrics.com/victoriametrics/vmagent/#common-flags) 值。你可以安全地用同一个 vmagent 实例同时服务「严格要求顺序」的后端（如 Mimir）与 VictoriaMetrics。以前用户需要多个 agent 才能达到同样效果。
- 数据丢失前的提前预警：新增的 vmagent 告警会在持久队列空间用尽前 12 小时和 4 小时通知你，让你有时间在指标开始被丢弃之前做出反应。
- 正确的 scrape 大小限制：[`-promscrape.maxScrapeSize`](https://docs.victoriametrics.com/victoriametrics/vmagent/#common-flags) 现在作用于解压后的数据。这让 scrape 大小限制变得可预测，也避免超大 payload 借压缩「偷渡」进来。
- scrape 间隔变化时 `changes()` 行为正确：[MetricsQL 的 `changes()`](https://docs.victoriametrics.com/victoriametrics/metricsql/#changes) 函数在 scrape 间隔变大时（例如从 30s 变成 60s）现在行为正确，避免在值其实没有变化时产生误报。这对用于判断重启的查询很重要。
- 其他稳定性与正确性改进。

完整列表见 [changelog](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11350)。

> 💡 **译注**：`-promscrape.maxScrapeSize` 作用于「解压后」数据这一点很关键。Prometheus 生态的 scrape 响应通常带 gzip，若按压缩后大小限流，攻击性或异常的大 payload 可以轻松绕过限制并消耗后端内存；改到解压后判定，限制才真正对应「你能给后端造成多少压力」。

下图示意 vmauth 缓冲请求体如何保护后端并发：

```
┌──────────────────────────────────┐
│ 慢速客户端（弱网 IoT）           │
│  · 上传请求体很慢                │
└──────────────────────────────────┘
    ▼
┌──────────────────────────────────┐
│ vmauth                           │
│  · 先把请求体完整收下（缓冲）    │
│  · 只有完整请求才占用并发槽位    │
└──────────────────────────────────┘
    ▼
┌──────────────────────────────────┐
│ 后端（vminsert 等）              │
│  · 并发上限不再被慢客户端长期霸占│
│  · 只要有余量就能继续写入        │
└──────────────────────────────────┘
```

## VictoriaLogs v1.46.0、v1.45.0 与 v1.44.0

VictoriaLogs 有什么新东西？

- 写入可扩展性更好：在多核服务器上，写入吞吐的扩展效率更高。
- Kubernetes Collector 的 stream 调优：新增选项（`-kubernetesCollector.streamFields`）可以自定义默认的 `_stream` 字段构成，让运维者直接控制繁忙集群中的日志 stream cardinality 与分组方式。
- 查询与 API 稳定性：字段现在默认按字母序排序，输出更可预测。
- 快照管理与自动过期：新增 `/internal/partition/snapshot/delete` 与 `/internal/partition/snapshot/delete_stale?max_age=<d>` 端点，可以删除单个 partition 快照，也可以按时间批量清理陈旧快照。新增 `-snapshotsMaxAge` 参数可启用快照自动过期。
- Web UI：Table View 增强（列可调整宽度、可拖动排序）、Group View 改进、group-by 切换会清除分组、hits 图表默认不分组。
- JSON 嵌套对象：JSON 写入现在可以通过 `preserve_json_keys=...`（查询参数）或 `VL-Preserve-JSON-Keys: ...`（HTTP header）保留指定的嵌套对象，避免动态 key 被扁平化从而推高 cardinality。

**VictoriaLogs [v1.46.0](https://docs.victoriametrics.com/victorialogs/changelog/) 的亮点**

- 查询字段顺序：除非你显式定义输出顺序（例如通过 `fields` 或 `stats`），查询响应现在默认按稳定的字母序返回字段，使 API 输出对脚本、仪表盘与 CLI 使用更加可预测。
- vlagent 的 JSON Lines 输出：vlagent 现在支持按远端目的地以 jsonline 格式投递日志（`-remoteWrite.format=jsonline`），从而更容易通过 HTTP 直接转发到 Vector、Fluent Bit 或 ClickHouse 这类系统。
- Web UI 表格视图：Web UI 中的表格视图现在支持列宽调整与拖拽排序，并会持久化列布局偏好，运维者可以在多次会话之间保持实用的表格布局。
- Web UI 分组视图：Web UI 中的分组视图交互更打磨，并使用斑马纹（zebra-row）样式，让密集的分组列表更易扫读，视觉负担更小。
- Web UI hits 图表：hits 图表默认不分组，因此初始视图显示总命中量，只有在你显式选择时才展示按字段拆分。
- Web UI group-by 行为：点击一个已经激活的 group-by 字段现在会清除分组，而不是重置为 `_stream`，这更符合反复迭代的调查流程。
- Web UI Log Context 弹窗改进：Log Context 弹窗现在包含 stream 字段的 chips（小标签），因此 `stream_context` 查询返回的相邻行会一并展示相关的 stream 元数据，便于看清上下文。

完整细节请看 [changelog](https://docs.victoriametrics.com/victorialogs/changelog/)。

**[v1.45.0](https://docs.victoriametrics.com/victorialogs/changelog/#v1450) 的亮点**

- Grafana 仪表盘中的源码链接：`VictoriaLogs internal logging` 面板可以让你直接跳到打印该日志的代码位置。
- Grafana 仪表盘的易用性改进：描述更清晰、与 Prometheus datasource 配合更好，并新增一个 cluster 变量，方便一次选中集群里的所有组件。
- LogsQL 新增 [`ipv6_range` filter](https://docs.victoriametrics.com/victorialogs/logsql/#ipv6-range-filter)：可以用范围或 CIDR [按 IPv6 过滤日志](https://docs.victoriametrics.com/victorialogs/logsql/#ipv6-range-filter)（例如 `client_ip:ipv6_range("2001:db8::/112")`）。
- 新的时区偏移选项：[`/select/logsql/stats_query_range` API](https://docs.victoriametrics.com/victorialogs/querying/#querying-log-range-stats) 现在接受可选的 `offset`（时区偏移）。这让「按时间桶分组统计」与你的时区对齐。
- 多核硬件上的写入更好：在多核大服务器上写入扩展更好，高吞吐管道可以在负载下写入更多日志。
- [Web UI](https://docs.victoriametrics.com/victorialogs/querying/#web-ui) 中显示 offset：UI 现在在柱状图数据里展示 offset，柱子因此与选中的时区对齐。
- 新的键盘快捷键：Web UI 查询编辑器支持 `Ctrl/Cmd` + `/` 来注释或取消注释整行。

更多信息见 [changelog](https://docs.victoriametrics.com/victorialogs/changelog/#v1450)。

**[VictoriaLogs v1.44.0](https://docs.victoriametrics.com/victorialogs/changelog/#v1440) 的改进**

- 删除 partition 快照：[新增 `/internal/partition/snapshot/delete?path=<snapshot-path>` 端点](https://docs.victoriametrics.com/victorialogs/#partitions-lifecycle)用于删除特定的 partition 快照，让清理已完成的备份、回收磁盘空间更容易。
- 批量清理陈旧快照：[新增 `/internal/partition/snapshot/delete_stale?max_age=<d>` 端点](https://docs.victoriametrics.com/victorialogs/#partitions-lifecycle)按时间批量删除旧快照（例如 `max_age=1d`），适合定时清理任务，避免快照堆积。
- 快照自动过期：`-snapshotsMaxAge` 启用周期性自动删除快照，让长时间运行的环境存储占用保持可预测，无需外部 cron 任务。
- 增强快照创建：[`/internal/partition/snapshot/create` API](https://docs.victoriametrics.com/victorialogs/#partitions-lifecycle) 现在支持 `partition_prefix` 以匹配多个按日 partition（例如 `partition_prefix=202601`），简化月度或年度备份流程。
- Journald 远端 IP 支持：`-journald.useRemoteIP` 会把发送方 IP 记录到 `remote_ip` 字段，便于审计、事件响应，以及区分来自不同主机或转发器的日志。
- JSON 嵌套对象：JSON 写入可通过 `preserve_json_keys=...`（查询参数）或 `VL-Preserve-JSON-Keys: ...`（HTTP header）保留指定的嵌套对象，这对本来会推高 cardinality 的动态 key 很有用。
- 新增 Grafana 仪表盘：在[仓库里的 `victorialogs-internal.json` 文件](https://github.com/VictoriaMetrics/VictoriaLogs/blob/master/dashboards/victorialogs-internal.json) 中新增了 [VictoriaLogs - Logging State](https://grafana.com/grafana/dashboards/24585-victorialogs-internal-state/) 仪表盘，用于监控 stream、字段与写入行为。
- [LogsQL pattern 匹配](https://docs.victoriametrics.com/victorialogs/logsql/#pattern-match-filter)：新增 `pattern_match_prefix("...")` 与 `pattern_match_suffix("...")`，把匹配锚定到字段值的开头与结尾，提升分类与检测的精度。
- vlagent 的 Kubernetes stream 调优：Kubernetes Collector 支持 `-kubernetesCollector.streamFields` 自定义默认 `_stream` 构成，控制繁忙集群中的 cardinality 与分组。
- 纳秒级查询 step 精度：HTTP API 在 `/select/logsql/hits` 与 `/select/logsql/stats_query_range` 上接受纳秒级 `step`，支持亚毫秒级分桶。
- Web UI 自动补全改进：现在会展示 pipe 名称并附 LogsQL 文档链接，加快查询编写与上手。
- Web UI hits 柱状图累积视图：新增累积 hits 视图选项，便于发现爬升趋势与时间段内的总量。
- Web UI 可配置柱数：hits 图表允许配置柱数，按时间窗口在细节与可读性之间取得平衡。

所有细节见 [changelog](https://docs.victoriametrics.com/victorialogs/changelog/#v1440)。

下图示意 VictoriaLogs 快照的生命周期与本次新增的三种清理方式：

```
┌────────────────────────────────────┐
│ /internal/partition/snapshot/create│
│  · 可加 partition_prefix 批量创建  │
└────────────────────────────────────┘
    ▼
┌────────────────────────────────────┐
│ partition 快照（snapshot）         │
│  · 独立目录，可安全复制/备份       │
└────────────────────────────────────┘
    ▼
┌────────────────────────────────────┐
│ 三种清理方式                       │
│  · delete：按 path 删单个快照      │
│  · delete_stale：按 max_age 批量删 │
│  · -snapshotsMaxAge：周期性自动过期│
└────────────────────────────────────┘
```

## 完整 Changelog

每个版本的完整细节，请看 changelog：

- VictoriaMetrics：[v1.36.0](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11360)、[v1.35.0](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11350)
- VictoriaLogs：[v1.46.0](https://docs.victoriametrics.com/victorialogs/changelog/)、[v1.45.0](https://docs.victoriametrics.com/victorialogs/changelog/#v1450)、[v1.44.0](https://docs.victoriametrics.com/victorialogs/changelog/#v1440)

感谢使用 VictoriaMetrics —— [敬请期待更多更新](https://victoriametrics.com/contact-us/#communities)。

---

## 总结

**关键结论**

- 数据丢失前的提前预警：新增的 vmagent 告警会在持久队列空间用尽前 12 小时和 4 小时通知你，让你有时间在指标开始被丢弃之前做出反应
- 新的 LTS 线：v1.136 LTS 发布，同时 v1.110 LTS 结束支持
- 新的 LTS 线 v1.136 已启动：这意味着 v1.110 LTS 已到生命周期终点，不再受到支持

**行文脉络**

- VictoriaMetrics v1.136.0 与 v1.135.0
- VictoriaLogs v1.46.0、v1.45.0 与 v1.44.0
- 完整 Changelog

*（本段由正文结构与核心要点自动整理。）*

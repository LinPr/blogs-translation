# VictoriaMetrics 2026 年 1 月生态更新

> 原文标题：VictoriaMetrics January 2026 Ecosystem Updates
> 原文链接：https://victoriametrics.com/blog/victoriametrics-january-2026-ecosystem-updates/
> 发布日期：2026-01-26

---


## 核心要点

- 的解析速度提升最多 10 倍（例如 CPU 占用最多降低 10 倍）
- 写入性能：写入 Influx line protocol（含转义字符）与 OpenTelemetry 指标时的 CPU 占用降低（4-6 倍）
- 多级 vmselect 查询执行更快。内部测试显示延迟降低 30%
- 从 Kubernetes Pod 采集日志时，OpenTelemetry 解析速度提升 10 倍
- CPU 占用降低 30%（相比 v0.5.1 及更早版本）

## 导读

1 月已经过去，VictoriaMetrics 各团队一直忙于发布新版本，覆盖整个 VictoriaMetrics 可观测性栈（VictoriaMetrics Observability Stack），让这套方案跑得更快、在大规模下更容易运维，也更深度地集成进现代云原生技术栈。（全文分 6 个小节展开。）

---

本轮更新覆盖以下产品的发布：

- [VictoriaMetrics](#vm)
- [VictoriaLogs](#vl)
- [VictoriaTraces](#vt)
- [VictoriaMetrics Cloud](#cloud)
- [VictoriaMetrics Kubernetes Operator](#operator)

## VictoriaMetrics v1.131.0 到 v1.134.0 —— 引入 partition index、仪表盘改进，以及写入/查询优化

本月 [VictoriaMetrics](https://docs.victoriametrics.com/victoriametrics/) 发布了四个新版本。亮点如下：

- 当 partition 超出 retention 范围时，partition index 会自动删除，降低存储维护开销。
- 仪表盘的面板更大、分组更清晰，队列可见性更好。
- 新增指标用于追踪 rollup cache 命中效率、客户端取消请求（client cancellation）以及持久队列容量；retention 现在支持以月（`M`）为单位。
- 多级查询（multi-level query）执行更快，写入侧 CPU 占用更低，集群重路由更智能，对并发请求短时尖峰的处理更平滑。
- 写入、查询、存储与 UI 全面修复与优化，降低索引创建开销、提升稳定性。

**[v1.134.0](https://docs.victoriametrics.com/victoriametrics/changelog/#v11340) 的改进**

- 单机版仪表盘更好用：顶部的统计面板更大，并与集群版仪表盘保持一致。排障（Troubleshooting）面板经过重新梳理，现在按 `job` 分组；Drilldown 面板按 `job` 与 `instance` 分组。完整改动列表见 [#10187-comment](https://github.com/VictoriaMetrics/VictoriaMetrics/pull/10187#issuecomment-3696769466) 与 [#10260](https://github.com/VictoriaMetrics/VictoriaMetrics/pull/10260)。
- 新增 Rollup cache 指标：我们在 `vmsingle` 与 `vmselect` 中加入了 `vm_rollup_result_cache_requests_total` 指标，便于分析 rollup cache 的效率。集群版仪表盘新增了 `Rollup result cache miss ratio` 面板。
- vmauth 中客户端取消的请求更可见：vmauth 现在会暴露 `vmauth_http_request_errors_total{reason="client_canceled"}`，让客户端侧取消（超时、关闭浏览器标签页）在指标中可见。这有助于解释以前完全看不见的、用户侧观测到的错误。
- 显式的「按月」retention 配置：[`-retentionPeriod`](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#retention) 参数现在支持用 `M` 作为单位表示月。例如 `3M` 表示三个月（93 天）。
- Bug 修复：本次发布在写入、查询、存储与 UI 组件中包含多项稳定性与正确性修复。值得注意的改进包括降低每日索引创建期间的 CPU 尖峰。

**[v1.133.0](https://docs.victoriametrics.com/victoriametrics/changelog/#v11330) 的亮点**

- partition index 由 **Artem Fetishev**（[@rtm0](https://github.com/rtm0)）与团队改进。当某个 partition 落到 retention 窗口之外时，对应的 [IndexDB](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#indexdb) 现在会被删除。该特性的动机见 [#7599](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/7599)，后续计划见 [#8134](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/8134)。
- `vmauth` 现在会先等待 [`-maxQueueDuration`](https://docs.victoriametrics.com/victoriametrics/vmauth/#concurrency-limiting) 再返回 429（Too many requests），从而在流量短时尖峰期间减少错误响应。
- `vmauth` 与请求相关的指标已修复；现在能更准确地反映请求生命周期。

**VictoriaMetrics [v1.132.0](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2025/#v11320) 的亮点**

- 仪表盘：多个仪表盘新增了面板与诊断信息，包括「Memory usage」细分、「Major page fault rates」，以及更好的 flag/配置可见性。此外还增加了社区与商业支持的链接，并改进了排障文档与说明文档。
- 写入性能：写入 [Influx line protocol](https://docs.victoriametrics.com/victoriametrics/integrations/influxdb/)（含转义字符）与 [OpenTelemetry](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#sending-data-via-opentelemetry) 指标时的 CPU 占用降低（[4-6 倍](https://github.com/VictoriaMetrics/VictoriaMetrics/commit/293d80910ce14c247e943c63cd19467df5767c3c)）。
- 集群稳定性：改进了 `vminsert` 中基于「慢节点」的重路由（slowness-based rerouting）。重路由现在只指向最慢的那个存储节点，且仅在集群有余量时才启用，从而避免重路由风暴（rerouting storm）。
- 新增对 [Zabbix Connector](https://docs.victoriametrics.com/victoriametrics/integrations/zabbixconnector/) 写入的支持。

**[v1.131.0](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2025/#v11310) 的主要改进**

- 多级 vmselect 查询执行更快。内部测试显示延迟降低 30%。
- 备份打标签（backup tagging）支持。新增 `-backupTypeTagName` 参数，为每个备份对象附加一个表示备份类型的标签（hourly、daily、weekly、monthly、latest）。这让通过 S3 lifecycle policy 做自动化清理变得简单。
- [VMUI](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#vmui) 中的 `Raw Query` 面板做了优化：移除了 step 选择器，数据点以独立样本（distinct sample）的形式展示，密集区域做聚合（clustering）。这一改动简化了样本查看，也降低了去重问题的风险。

> 💡 **译注**：**partition index** 是 VictoriaMetrics 里为每个时间 partition 维护的索引，用于快速定位某个时间范围内有哪些 series 存在。历史上即使 partition 的数据已被 retention 删除，索引也可能残留，长期运行会累积存储与维护开销。v1.133.0 让索引跟随 partition 生命周期自动回收，属于典型的「存储成本随生命周期自愈」的设计。

## VictoriaLogs v1.40.0 到 v1.43.0 —— Kubernetes 采集器改进，OpenTelemetry 解析提速 10 倍

1 月 [VictoriaLogs](https://github.com/VictoriaMetrics/VictoriaLogs) 发布了四个新版本。关键改进如下：

- 从 Kubernetes Pod 采集日志时，OpenTelemetry 解析速度提升 10 倍。
- 告警中可携带示例日志（sample log），tenant 自动同步，让 on-call 工程师立刻看到完整上下文，并查询到正确的环境。
- 把 Kubernetes 系统日志解析成结构化字段，查询、分组与排障都更快。
- `histogram()` 统计结果以 VictoriaMetrics 风格的 bucket 返回，可直接用于告警规则与 Grafana heatmap，无需手工转换。
- 可以选择性地附加 Pod/Node 元数据，并用 LogsQL 提前过滤日志，从而缩小日志体积、降低 API server 压力，并阻止噪声或敏感数据被发送出去。

**[v1.42.0](https://docs.victoriametrics.com/victorialogs/changelog/#v1420) 与 [v1.43.0](https://docs.victoriametrics.com/victorialogs/changelog/#v1430) 中针对 Kubernetes 的多项改进**

- Kubernetes Collector：现在可以通过 `-kubernetesCollector.includePodLabels`、`-kubernetesCollector.includePodAnnotations`、`-kubernetesCollector.includeNodeLabels`、`-kubernetesCollector.includeNodeAnnotations` 等新参数，选择是否把 Pod/Node 的 label 与 annotation 附加到每条日志上，使日志更小更干净。该特性让你既能避免发送噪声或敏感元数据，又仍然可以按这些元数据过滤。
- Kubernetes Collector：新增 `-kubernetesCollector.excludeFilter`，可以用普通的 LogsQL filter 作用于 Kubernetes 元数据（namespace、pod/container 名、label/annotation 等）来提前丢弃日志，于是不需要的工作负载根本不会被从磁盘读出，也不会被发往下游。
- Kubernetes Collector：Pod 监听（pod watching）现在使用 Kubernetes 的 `resourceVersion`，在 watch 连接断开后从最后见到的版本续接，因此重连不再触发完整的「重新 list 全部对象」，在大集群中 API server 压力显著降低。
- Kubernetes Collector：Klog 格式的 Kubernetes「系统日志」会被自动解析成结构化字段（例如 `level`、`thread_id`、`source_line`，以及各类 key/value 对），而不是一条原始文本消息，查询与分组因此更容易。
- HTTP 查询 API：`/select/logsql/stats_query` 与 `/select/logsql/stats_query_range` 现在把 `histogram()` 统计结果以 VictoriaMetrics 风格的 [histogram bucket](https://victoriametrics.com/blog/prometheus-monitoring-metrics-counters-gauges-histogram-summaries/) 返回（带 `vmrange` label 的 `*_bucket` series），因此可以直接在 vmalert recording rule 与 Grafana heatmap 中使用 histogram 统计结果。

以下示意图展示 Kubernetes Collector 的日志采集路径与两处「提前过滤/按需附加元数据」的位置：

```
┌─────────────────────────────────────────┐
│ Kubernetes 节点                         │
│  · Pod A / Pod B / Pod C 写容器日志     │
│  · vlagent（K8s Collector）读取         │
│  · ① -kubernetesCollector.excludeFilter │
│    在读盘之前就丢弃不要的日志           │
│  · ② 可选附加 Pod/Node label、annotation│
│    避免日志膨胀与敏感元数据外泄         │
│  · Klog 系统日志解析为结构化字段        │
└───────────┬─────────────────────────────┘
            │ 只发送过滤后需要的日志
            ▼
┌─────────────────────────────────────────┐
│ VictoriaLogs（storage）                 │
│  · 接收、存储，按 tenant 隔离           │
│  · 可用 /select/logsql/* 查询与聚合     │
└─────────────────────────────────────────┘
```

① 在读取阶段就丢掉不要的日志；② 只把需要的元数据带上，避免日志膨胀。

**[v1.40.0](https://docs.victoriametrics.com/victorialogs/changelog/#v1400) 中 VictoriaLogs 的亮点**

- [vlagent](https://docs.victoriametrics.com/victorialogs/vlagent/) 现在可以直接从 Kubernetes Pod 读取日志。这为你提供了一个快速、轻量的 Kubernetes 日志采集器，既能配合 VictoriaLogs 使用，也能配合其他日志后端。此外，由于它与 VictoriaLogs 由同一个日志团队构建和维护，未来会持续获得针对 VictoriaLogs 的一等优化。
- 我们把通过 OpenTelemetry 协议写入日志的解析速度提升最多 10 倍（例如 CPU 占用最多降低 10 倍）。
- 日志统计 API 现在可以连同计数一起返回一条示例日志。当告警触发时，你可以把一条真实的示例日志消息放进告警里，让 on-call 工程师立刻看到具体上下文，而不是只看到一个数字。
- Web 界面现在会显示当前 VictoriaLogs 版本。这让协调升级、对比环境以及与支持团队沟通都更容易，无需再猜部署的是哪个版本。
- UI 会自动把选中的 tenant 与服务端返回的 account 与 project 信息保持同步。这降低了误查错 tenant 的风险，也避免了「明明有数据却显示没有数据」这种其实只是上下文选错了的困惑。
- VictoriaLogs 现在运行在最新版本的 Go 上，包含上游的安全与稳定性修复。实践意义上，这意味着更少的运行时层漏洞与崩溃，也更少需要紧急打补丁。

## VictoriaTraces v0.7.0 发布 —— CPU 占用降低 30%，准确度提升

[v0.7.0](https://docs.victoriametrics.com/victoriatraces/changelog/#v070) 版本为 service graph 后台任务新增了健康指标（`vt_servicegraph_task_duration_seconds`）。

此外，最近两个版本我们主要在做的性能优化包括：

- CPU 占用降低 30%（相比 [v0.5.1](https://docs.victoriametrics.com/victoriatraces/changelog/changelog_2025/#v051) 及更早版本）。
- TraceID 索引增强、准确度提升，使按 trace ID 查询更快。

VictoriaTraces v0.7.0 与 v0.5.1 的 CPU 占用对比

> 💡 **译注**：**service graph**（服务拓扑图）是 VictoriaTraces 基于已采集的 span 关系离线推导出的「服务 → 服务」调用图，它需要后台任务周期性扫描与聚合，因此用 `vt_servicegraph_task_duration_seconds` 这类任务耗时指标来观测该任务自身的健康状况，是「可观测性系统自我观测（self-observability）」的典型做法。

## VictoriaMetrics Cloud —— 新容量档位、多区域支持与 IaC 管理

Cloud 团队在 2025 年第四季度交付了很多内容。亮点如下：

- Single 实例新增容量档位，算力与成本呈线性递进，随着可观测性需求增长提供更灵活的伸缩空间。
- AWS us-east-1（N. Virginia）区域现已可用，支持 PrivateLink，可观测性数据延迟更低。
- 通知分组（Notification Groups）让团队可以按关注类别、在组织或用户级别自定义通知，减少告警疲劳。
- Terraform provider 支持用 Infrastructure as Code 管理部署、access token、规则与区域，无需手工调用 API。
- 来自 Awesome Prometheus Alerts 的 9 个新告警规则集成，为常见故障场景提供开箱即用的规则。
- 数据读取速率（data read rate）指标展示单位时间内的扫描量，帮助你判断何时该升级档位。
- VictoriaLogs 将在 2026 年 2 月登陆 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/)，备份与档位定义已确定。

阅读完整博文：[What’s New in VictoriaMetrics Cloud Q4 2025? New tiers, more deployment options, IaC, and alerting rules](https://victoriametrics.com/blog/q4-2025-whats-new-victoriametrics-cloud/)。

下图示意本轮 Cloud 更新的四条主线及其关系：

```
┌──────────────────────────────────────────────────┐
│ VictoriaMetrics Cloud — 2025 Q4 更新             │
├──────────────────────────────────────────────────┤
│ 容量档位      · 算力与成本线性递进，便于按需升级 │
│ 新区域        · AWS us-east-1，支持 PrivateLink  │
│ 通知分组      · 按关注类别订阅，降低告警疲劳     │
│ Terraform     · IaC 管理部署、token、规则、区域  │
│ 告警规则      · 新增 9 个 Awesome Prometheus 规则│
│ 数据读取速率  · 判断何时该升级容量档位           │
│ VictoriaLogs  · 2026 年 2 月上线，含备份与档位   │
└──────────────────────────────────────────────────┘
```

## VictoriaMetrics Kubernetes Operator 升级到 v0.67.0 —— 配置更简单、选项更多

**[v0.67.0](https://docs.victoriametrics.com/operator/changelog/#v0670) 到 [v0.66.0](https://docs.victoriametrics.com/operator/changelog/#v0660) 的亮点**

- 我们简化了 vmsingle、vlsingle、vtsingle 的 PVC 存储配置。
- vlagent：`VLAgent` 现在支持 daemonset 模式，可以直接在节点上采集 Kubernetes 日志。
- vlagent：collector 支持更多选项，便于灵活配置日志采集。
- vmoperator：无效对象现在统一通过 `operator_bad_objects_total` 指标计量（覆盖所有对象类型），取代已废弃的 `operator_alertmanager_bad_objects_count` 与 `operator_vmalert_bad_objects_count`。废弃指标将在下个版本移除。
- vmoperator：所有集群版存储组件现在都可以用 HPA 做扩缩容。
- vmagent：scrape target 现在可以限制 `sampleLimit`。

## 下一步

每个版本的完整细节与升级说明，请看 changelog：

- VictoriaMetrics：[1.134.0](https://docs.victoriametrics.com/victoriametrics/changelog/#v11340)、[1.133.0](https://docs.victoriametrics.com/victoriametrics/changelog/#v11330)、[1.132.0](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2025/#v11320) 与 [1.131.0](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2025/#v11310)。
- VictoriaLogs：[1.43.0](https://docs.victoriametrics.com/victorialogs/changelog/#v1430)、[1.42.0](https://docs.victoriametrics.com/victorialogs/changelog/#v1420)、[1.41.0](https://docs.victoriametrics.com/victorialogs/changelog/#v1411) 与 [1.40.0](https://docs.victoriametrics.com/victorialogs/changelog/#v1400)。
- VictoriaTraces：[0.7.0](https://docs.victoriametrics.com/victoriatraces/changelog/#v070)。
- VictoriaMetrics Operator：[0.67.0](https://docs.victoriametrics.com/operator/changelog/#v0670)、[0.66.1](https://docs.victoriametrics.com/operator/changelog/#v0661) 与 [0.66.0](https://docs.victoriametrics.com/operator/changelog/#v0660)。

在整个 VictoriaMetrics 生态中，我们会继续投入性能改进、更好的云原生集成、大规模下的运维简洁性，以及可靠性。

感谢使用 VictoriaMetrics —— [敬请期待更多更新](https://victoriametrics.com/contact-us/#communities)。

---

## 总结

**关键结论**

- 的解析速度提升最多 10 倍（例如 CPU 占用最多降低 10 倍）
- 写入性能：写入 Influx line protocol（含转义字符）与 OpenTelemetry 指标时的 CPU 占用降低（4-6 倍）
- 多级 vmselect 查询执行更快。内部测试显示延迟降低 30%

**行文脉络**

- VictoriaMetrics v1.131.0 到 v1.134.0 —— 引入 partition index、仪表盘改进，以及写入/查询优化
- VictoriaLogs v1.40.0 到 v1.43.0 —— Kubernetes 采集器改进，OpenTelemetry 解析提速 10 倍
- VictoriaTraces v0.7.0 发布 —— CPU 占用降低 30%，准确度提升
- VictoriaMetrics Cloud —— 新容量档位、多区域支持与 IaC 管理
- VictoriaMetrics Kubernetes Operator 升级到 v0.67.0 —— 配置更简单、选项更多
- 下一步

*（本段由正文结构与核心要点自动整理。）*

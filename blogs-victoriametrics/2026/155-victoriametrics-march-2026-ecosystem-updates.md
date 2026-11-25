# VictoriaMetrics 2026 年 3 月生态更新

> 原文标题：VictoriaMetrics March 2026 Ecosystem Updates
> 原文链接：https://victoriametrics.com/blog/victoriametrics-march-2026-ecosystem-updates/
> 发布日期：2026-04-05

---


## 核心要点

- 基于 vmbackup 的跨后端备份：备份现在可以在不同存储后端之间复制，例如从 S3 到本地磁盘，或从 GCS 到 S3
- VictoriaMetrics：v1.139.0、v1.138.0 和 v1.137.0
- VictoriaLogs：v1.48.0 和 v1.47.0
- vmauth 访问日志：新增 access_log 选项，可以把按用户维度的请求打到 stdout，并支持按 HTTP 状态码过滤，便于排查异常流量和请求来源
- vmauth 中的 JWT 认证：新增 JWT 认证，支持基于 claim 的路由

## 导读

欢迎阅读 VictoriaMetrics Stack 三月的发布汇总，本期涵盖 VictoriaMetrics 与 VictoriaLogs 的关键增强。这些更新带来了更好的 UI 可扩展性、更灵活的认证方式、更快的查询性能，以及能简化生产环境可观测性工作流的日志工具。（全文分 3 个小节展开。）

---

本期汇总覆盖以下组件的发布：

- [VictoriaMetrics](#vm)
- [VictoriaLogs](#vl)

下图示意本月两个组件的版本推进情况：

```
    ┌──────────────────────────────────────────────────────────────┐
    │                       VictoriaMetrics                        │
    │ v1.137.0  跨后端备份 / JWT 认证 / macOS 进程指标             │
    │ v1.138.0  vmauth access_log  / JWT match_claims              │
    │ v1.139.0  Grafana Cardinality Explorer / VMUI 分页           │
    └──────────────────────────────────────────────────────────────┘

    ┌──────────────────────────────────────────────────────────────┐
    │                         VictoriaLogs                         │
    │ v1.47.0   json_array_contains_any / total_stats              │
    │ v1.48.0   Web UI 侧边栏 / CSV 导出 / maxQueryLen             │
    └──────────────────────────────────────────────────────────────┘
```

## VictoriaMetrics v1.139.0、v1.138.0 和 v1.137.0

**VictoriaMetrics [v1.139.0](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11390) 发布亮点**

- Grafana 中的 Cardinality Explorer：新增一个实验性 dashboard，可以直接在 Grafana 里[探索指标基数](https://docs.victoriametrics.com/victoriametrics/#cardinality-explorer)。
- 改进 VMUI 的可扩展性：在 [VMUI](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#vmui) 中为 alerts 和 rules 增加了分页，当条目有数千条时 UI 依然好用。
- [`vmauth`](https://docs.victoriametrics.com/victoriametrics/vmauth/) 改进：[JWT 处理](https://docs.victoriametrics.com/victoriametrics/vmauth/#jwt-token-auth-proxy)现在更灵活、更符合标准，basic auth 也不再强制要求用户名。
- 更好的 OpenTelemetry 兼容性：支持 [exponential histogram](https://opentelemetry.io/docs/specs/otel/metrics/data-model/#exponentialhistogram) 中的负 bucket。
- 更快的恢复：[`vmrestore`](https://docs.victoriametrics.com/victoriametrics/vmrestore/) 在 Linux 上现在可以显著更快——当网络不是瓶颈时，它优化了写入路径并做了文件预分配。
- 更健壮的集群行为：改进了 [`vmselect`](https://docs.victoriametrics.com/victoriametrics/quick-start/#installing-vmselect) 对失效连接的处理，减少 `vmstorage` 重启后的查询失败。
- 改进 NFS 稳定性：修复了在 NFS 挂载上删除目录时可能出现的 panic。

和往常一样，这次发布也包含若干 bugfix 和小幅体验改进。

**VictoriaMetrics [v1.138.0](https://docs.victoriametrics.com/victoriametrics/changelog/#v11380) 新特性**

- [vmauth](https://docs.victoriametrics.com/victoriametrics/vmauth/) 访问日志：新增 [`access_log`](https://docs.victoriametrics.com/victoriametrics/vmauth/#access-log) 选项，可以把按用户维度的请求打到 stdout，并支持按 HTTP 状态码过滤，便于排查异常流量和请求来源。
- `vmauth` 中的 JWT 认证：扩展了 [JWT token 特性](https://docs.victoriametrics.com/victoriametrics/vmauth/#jwt-token-auth-proxy)。现在可以用 [`match_claims`](https://docs.victoriametrics.com/victoriametrics/vmauth/#jwt-claim-matching) 做基于 JWT 的请求路由，同时支持[基于 claim 的请求模板化](https://docs.victoriametrics.com/victoriametrics/vmauth/#jwt-claim-based-request-templating)，以及 [OIDC Discovery](https://docs.victoriametrics.com/victoriametrics/vmauth/#oidc-discovery)（自动拉取并轮换公钥）。
- 新增与更新的 JWT 指南：扩展了 JWT 流程，补充了 [Grafana + VictoriaMetrics](https://docs.victoriametrics.com/guides/grafana-vmauth-openid-configuration/) 数据源配置指南、`vmagent` [为 `remoteWrite` 获取 JWT token](https://docs.victoriametrics.com/guides/vmagent-openid-configuration/) 的指南，以及 [`vmgateway` 迁移到 `vmauth`](https://docs.victoriametrics.com/victoriametrics/vmgateway/#access-control-migration-to-vmauth) 的指南。
- Bug 修复：还附带若干修复，包括正确路由到 `default_url`、改进 histogram 元数据处理，以及 vmauth dashboard 内存面板的修复。

**VictoriaMetrics [v1.137.0](https://docs.victoriametrics.com/victoriametrics/changelog/#v11370) 发布亮点**

VictoriaMetrics cluster 中的 `vmstorage` 存在一个影响 `/select/multitenant/*` API 的 bug，可能因 tenant 搜索问题返回错误结果。
受影响版本与修复版本对应如下：

- v1.135.0 -> v1.137.0
- v1.136.0 -> v1.136.1
- v1.122.14 -> v1.122.16
- v1.110.29 -> v1.110.31

如果你在使用[多租户与 `/select/multitenant/*`](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#multitenancy)，建议跳过这些受影响版本。

- 基于 [`vmbackup`](https://docs.victoriametrics.com/victoriametrics/vmbackup/) 的跨后端备份：备份现在可以在不同存储后端之间复制，例如从 S3 到本地磁盘，或从 GCS 到 S3。
- `vmauth` 中的 JWT 认证：新增 [JWT 认证](https://docs.victoriametrics.com/victoriametrics/vmauth/#jwt-token-auth-proxy)，支持基于 claim 的路由。
- macOS 进程指标：所有组件现在都在 macOS 上暴露进程级指标，包括 `process_cpu_seconds_total` 和 `process_resident_memory_bytes`。
- 恢复 [`vmagent`](https://docs.victoriametrics.com/victoriametrics/vmagent/) 默认的 debug UI：`-promscrape.dropOriginalLabels` 现在默认为 `false`，重新带回 **Discovered targets** 界面，且不产生额外的 CPU 或内存开销。
- 默认启用元数据摄取：指标元数据摄取与内存存储现在默认启用，可[通过 `-enableMetadata=false` 关闭](https://docs.victoriametrics.com/victoriametrics/vmagent/#metric-metadata)。
- 新增 [`histogram_fraction` 函数](https://docs.victoriametrics.com/victoriametrics/metricsql/#histogram_fraction)：新增一个 MetricsQL 函数，用于计算两个边界之间的 bucket 占比，提升与 SLO / SLI 工具链的兼容性。
- 容器镜像的 SBOM 证明（attestation）：Docker 镜像现在会发布 [SPDX 格式](https://spdx.dev/)的软件物料清单（SBOM）证明，提升供应链透明度与合规性。

> 💡 **译注**：SBOM（Software Bill of Materials，软件物料清单）是一份列出镜像内所有软件组件及其版本的清单；attestation 是由构建系统签发的、可与镜像 digest 绑定的签名声明。二者结合后，使用者可以验证「我拉的这个镜像里到底包含哪些依赖、有没有已知漏洞」，而无需解包镜像。这里的重点不是功能变化，而是供应链可追溯性——这也是很多合规审计的硬要求。

## VictoriaLogs v1.48.0 和 v1.47.0

**VictoriaLogs [v1.48.0](https://docs.victoriametrics.com/victorialogs/changelog/#v1480) 发布亮点**

- Web UI 侧边栏：内置 web UI 现在带一个侧边栏，可以按日志流字段及其取值快速过滤。这让我们不必再从零手写每个过滤器，就能更快地把嘈杂的结果集收窄。（感谢 [@hagen1778](https://github.com/hagen1778) 和 [@Loori-R](https://github.com/loori-r) 力推并实现了这个特性！）

- `ignore_pipes` 支持：为了支撑这个新侧边栏，HTTP 查询端点现在支持在查询参数里传 [`ignore_pipes=1`](https://docs.victoriametrics.com/victorialogs/querying/#querying-hits-stats) 来忽略管道。实际效果是：即使当前查询里含有 transformation pipe，那些用于获取 stream 字段与取值的辅助请求依然能工作，于是 UI 可以持续提供过滤选项，而不会被查询后段的管道搞乱。
- CSV 导出：`/select/logsql/query` 的查询结果现在可以通过[加上 `format=csv`](https://docs.victoriametrics.com/victorialogs/querying/#querying-logs-in-csv-format) 查询参数以 CSV 返回。这让导出数据到电子表格、报表流程和外部工具变得更容易，也让 web UI 的 CSV 下载更干净。
- Kubernetes Namespace 元数据：[`vlagent`](https://docs.victoriametrics.com/victorialogs/vlagent/) 现在可以把 Namespace 的 labels 与 annotations 带入 Kubernetes 日志条目。即使你选择不在每条日志里存储这些元数据，同样的元数据对 `-kubernetesCollector.excludeFilter` 依然可用，因此不想要的日志仍然可以在流水线更早的阶段被过滤掉。
- `total_stats` 中的 offset：LogsQL 现在支持 [在 `total_stats` 里的 `first(...)` 和 `last(...)`](https://docs.victoriametrics.com/victorialogs/logsql/#total_stats-pipe-functions) 使用 offset 修饰符。这让序列分析更实用——你不再局限于最早或最晚的那个事件，还可以查看有序集合里的第二个、第三个或更早的条目。
- `running_stats` 中的 `last()`：[`running_stats` 现在支持 `last(...)`](https://docs.victoriametrics.com/victorialogs/logsql/#running_stats-pipe-functions)，可用于把每条记录与上一次见到的值做比较。这对发现连续事件之间的变化很有用，比如状态跃迁、上一个时间戳或先前的字段值。
- `maxQueryLen` 限制：用户现在可以用 `-search.maxQueryLen` 限制可接受的查询大小。这为超长查询提供了一道直截了当的护栏——否则这类查询在解析和执行阶段会额外消耗 CPU 与内存。
- 摄取时的 stream 跳过：摄取期间，包含 `_stream` 或 `_stream_id` 的日志现在会被跳过，并为每个受影响的条目输出一条 warning。这避免了用户提供的字段与内部生成的 stream 元数据发生冲突，使摄取行为更安全，在输入数据格式错误时也更容易排查。
- 容器镜像的 SBOM 证明：容器镜像现在会发布 [SPDX 格式](https://spdx.dev/)的 Docker 镜像软件物料清单（SBOM）证明，提升供应链透明度与合规性。

**VictoriaLogs [v1.47.0](https://docs.victoriametrics.com/victorialogs/changelog/#v1470) 发布亮点**

- `json_array_contains_any` 过滤器：[新增的 `json_array_contains_any(...)` 过滤器](https://docs.victoriametrics.com/victorialogs/logsql/#json_array_contains_any-filter)让你可以按 JSON 数组内的取值过滤日志，例如 `tags=["prod","canary"]`，无需先把数据 reshape 一遍就能处理结构化 JSON 日志，方便很多。
- `total_stats` 中的 first/last：[`total_stats` 现在有了 `first(...)` 和 `last(...)`](https://docs.victoriametrics.com/victorialogs/logsql/#total_stats-pipe-functions)，因此你可以取出某个时间范围内最早和最晚的字段值，更直接地分析事件序列。
- 新的 stats pipe 函数：[stats pipe](https://docs.victoriametrics.com/victorialogs/logsql/#stats-pipe-functions) 新增了 `any(...)`、`field_max(...)` 和 `field_min(...)`，这样返回一个样本字段值，或者返回最高/最低点所附带的字段值都更简单，不用再像老写法那样额外 unpack。
- 嵌套的 `total_stats` labels：`stats_query` 与 `stats_query_range` 现在[允许 `total_stats by (...)`](https://docs.victoriametrics.com/victorialogs/logsql/#total_stats-by-fields) 使用比前面 stats 的 `by (...)` 更小的 label 集合，当你希望把分组结果汇总成更干净的总计、用于 dashboard、告警或后续分析时，这很有帮助。
- 区间选择器 UI：web UI 在 hits 图表上用 Interval 选择器替换了旧的 Bars 控件，选择图表分辨率更直观，也与正在排查的时间范围更贴合。
- 改进的 hits 图表：hits 图表现在更容易下钻。点击某个 bar 会把时间范围精确设为该 bucket，同时缩放需要满足最小拖拽距离，减少探索过程中的误选。

## 完整 Changelog

今天就升级，用上这些增强，并查阅完整 changelog 了解实现细节。

- VictoriaMetrics：[v1.139.0](https://docs.victoriametrics.com/victoriametrics/changelog/changelog_2026/#v11390)、[v1.138.0](https://docs.victoriametrics.com/victoriametrics/changelog/#v11380) 和 [v1.137.0](https://docs.victoriametrics.com/victoriametrics/changelog/#v11370)
- VictoriaLogs：[v1.48.0](https://docs.victoriametrics.com/victorialogs/changelog/#v1480) 和 [v1.47.0](https://docs.victoriametrics.com/victorialogs/changelog/#v1470)

敬请期待 VictoriaMetrics 团队更多的生态更新。感谢阅读！

---

## 总结

**关键结论**

- 基于 vmbackup 的跨后端备份：备份现在可以在不同存储后端之间复制，例如从 S3 到本地磁盘，或从 GCS 到 S3
- VictoriaMetrics：v1.139.0、v1.138.0 和 v1.137.0
- VictoriaLogs：v1.48.0 和 v1.47.0

**行文脉络**

- VictoriaMetrics v1.139.0、v1.138.0 和 v1.137.0
- VictoriaLogs v1.48.0 和 v1.47.0
- 完整 Changelog

*（本段由正文结构与核心要点自动整理。）*

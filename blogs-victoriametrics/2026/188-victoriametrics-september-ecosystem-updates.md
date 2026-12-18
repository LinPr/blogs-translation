# VictoriaMetrics 2026 年 9 月生态更新

> 原文标题：VictoriaMetrics September 2026 Ecosystem Updates
> 原文链接：https://victoriametrics.com/blog/victoriametrics-september-ecosystem-updates/
> 发布日期：2026-10-12

---


## 核心要点

- 这是VictoriaLogs 的首个 LTS 版本，为企业版用户带来 12 个月支持
- 更准确的告警规则：从 UI 生成的告警规则现在使用严格的异常分数阈值（默认从 = 1 改为 1），因此分数恰好等于阈值时不再触发。Preset 的版本后缀现在也会保留在指标选择器中
- 这为 VictoriaLogs 企业版用户带来 12 个月的稳定性保障
- 如果你在跑 v1.52.0，我们建议升级，因为该版本在写入时遇到重名 stream field 的日志可能 panic 或丢日志，而在查询由更早版本写入的这类日志时会 panic
- 更新 AI 辅助调查的文档：MCP server v0.4.2 打包了 v1.30.7 的文档，并新增了用 AI 助手调查已保存事故结果的指引

## 导读

又一个月呼啸而过，带来一连串更新：3 个 vmanomaly 与 2 个 VictoriaMetrics 版本，以及 vmestimator、VictoriaTraces 的新版本，还有 VictoriaLogs 有史以来第一个 LTS 版本。这为 VictoriaLogs 企业版用户带来 12 个月的稳定性保障。（全文分 10 个小节展开。）

---

但最大的一件事是 [VictoriaTraces 在 VictoriaMetrics Cloud 上线](https://victoriametrics.com/blog/announcing-victoriatraces-in-cloud/)。终于，我们可以提供一套完整的托管可观测性栈：metrics、logs 与 traces。我们运维，你使用。

本次生态更新包括：

- VictoriaMetrics [1.153.0](#vm11530) 与 [1.152.0](#vm11520) 两个版本
- [vmestimator 0.1.16](#vmestimator)、[VictoriaLogs 1.53.0](#vl1530)、[VictoriaLogs LTS 1.52.1](#vl1521) 与 [VictoriaTraces 0.12.0](#vt0120) 的更新
- vmanomaly [1.30.7](#vmanomaly1307)、[1.30.6](#vmanomaly1306)、[1.30.5](#vmanomaly1305) 三个版本

下图示意这个月「功能线」与「LTS 稳定线」的并行关系，以及三个信号在 Cloud 上的会合点：

```
                     2026 年 9 月发布列车
     ┌──────────┬──────────┬──────────┬──────────┬──────────┐
     │  TSDB    │   Logs   │  Traces  │ vmanomaly│  估算器  │
     ├──────────┼──────────┼──────────┼──────────┼──────────┤
功能 │ 1.152.0  │ 1.53.0   │ 0.12.0   │ 1.30.5   │ 0.1.16   │
线   │ 1.153.0  │          │          │ 1.30.6   │          │
     │          │          │          │ 1.30.7   │          │
     ├──────────┼──────────┼──────────┼──────────┼──────────┤
LTS  │    —     │ 1.52.1   │    —     │    —     │    —     │
线   │          │ (12 个月) │          │          │          │
     └──────────┴──────────┴──────────┴──────────┴──────────┘
          │          │           │          │          │
          └──────────┴─────┬─────┴──────────┴──────────┘
                           ▼
              ┌────────────────────────────┐
              │  VictoriaMetrics Cloud     │
              │  metrics + logs + traces   │
              │  （本月打通最后一个信号）  │
              └────────────────────────────┘
```


## VictoriaMetrics 1.153.0 发布：vmauth 支持 OIDC 单点登录

**注意：** vmauth SSO 的一个[已知 bug](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/10278#issuecomment-5862232663)在版本截止之后才[修好](https://github.com/VictoriaMetrics/VictoriaMetrics/pull/11656)。我们建议等下一个版本再在生产中使用 SSO。

- vmauth 新增基于 OIDC 的单点登录：[vmauth](https://docs.victoriametrics.com/victoriametrics/vmauth/) 现在支持通过 OpenID Connect 实现[单点登录（SSO）](https://docs.victoriametrics.com/victoriametrics/vmauth/#single-sign-on-sso)。
- vmalert 重启时跳过 pending 状态：[vmalert](https://docs.victoriametrics.com/victoriametrics/vmalert/) 在重启后[状态可恢复](https://docs.victoriametrics.com/victoriametrics/vmalert/#alerts-state-on-restarts)的告警现在会直接进入 firing，而不再先经历一段不必要的 pending 阶段。
- 提升存储的 page cache 效率：[vmsingle](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/) 与 vmstorage 现在支持为数据 part 文件选择性开启 `FADV_RANDOM` 与 `MADV_RANDOM` 提示。我们*认为*这个设置能提升查询性能。如果你有兴趣测试，请开启 `-fs.disableAdviseRandomRead=false` 标志；如果确实有效，欢迎在 [issue #11461](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/11461) 分享结果与反馈。谢谢！
- vmauth 访问日志中的 HTTP header：vmauth 现在可以在[访问日志](https://docs.victoriametrics.com/victoriametrics/vmauth/#access-log)中打印选定的 HTTP header。只有 `access_log.headers` 设置里列出的 header 会被记录，这让依赖 HTTP header 的管道更容易排查。
- 包含 11 项 bug 修复与 3 项安全修复

[阅读 changelog](https://docs.victoriametrics.com/victoriametrics/changelog/#v11530)

## VictoriaMetrics 1.152.0 发布：集群模式下更准确的未使用指标报告

- 未使用指标报告修复：在 [VictoriaMetrics 集群](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/)中，vmselect 现在会在合并所有 vmstorage 节点的请求计数**之后**，才对 `/api/v1/status/metric_names_stats` 端点应用 `le` 过滤。此前，当某个节点的本地请求计数为零时，该端点可能错误地把正在被查询的指标报告为未使用。感谢 [@missusk](https://github.com/missusk) 的贡献。

[阅读 changelog](https://docs.victoriametrics.com/victoriametrics/changelog/#v11520)

## vmestimator 0.1.16 发布：churn 比率估算

- 新增 churn 比率指标：vmestimator 现在除了 cardinality 之外还能估算 [churn](https://docs.victoriametrics.com/victoriametrics/vmestimator/#churn-calculation)。在 [stream](https://docs.victoriametrics.com/victoriametrics/vmestimator/#configuration) 上设置新的 `churn_interval` 选项，vmestimator 就会按 group 暴露一个 `cardinality_churn_ratio` 指标，取值从 `0`（序列集合稳定）到 `1`（序列被完全替换）。这让找出那些给存储的索引造成[高 churn](https://docs.victoriametrics.com/victoriametrics/faq/#what-is-high-churn-rate)压力的 job 变得更容易。
- 改进 Cardinality Estimations 仪表盘：[VictoriaMetrics - Cardinality Estimations](https://play-grafana.victoriametrics.com/d/mktd5g9/victoriametrics-cardinality-estimations) 已在我们 Grafana playground 上可用，现在除了 cardinality 估算外还展示 churn。细节见[仪表盘文档](https://docs.victoriametrics.com/victoriametrics/vmestimator/#dashboards)。

vmestimator 现在可以估算 churn 率。

[阅读 changelog](https://github.com/VictoriaMetrics/vmestimator/blob/main/docs/vmestimator/CHANGELOG.md#v0116)

## VictoriaLogs 1.53.0 发布：集群模式下最新日志查询更快

**注意：** 如果你在跑 v1.52.0，我们建议升级，因为该版本在写入时遇到重名 [stream field](https://docs.victoriametrics.com/victorialogs/keyconcepts/#stream-fields) 的日志可能 panic 或丢日志，而在查询由更早版本写入的这类日志时会 panic。

**端点变更**：本次发布有两项与安全相关的变更，可能破坏现有脚本或自动化。

- `/internal/force_merge`、`/internal/force_flush`、`/internal/log_new_streams` 与 `/internal/partition/*` 这些 HTTP 端点现在只接受 POST 方法。请更新所有用 GET 调用它们的脚本。
- 请求 `/select/vmalert/*` 下以 `/config` 或 `/reload` 结尾的路径现在需要 `-httpAuth.*` 凭据。

- 集群模式下**最新日志**查询更快：返回最新 N 条日志的查询（[Web UI](https://docs.victoriametrics.com/victorialogs/querying/#web-ui) 默认就会这么查）现在直接在每个 `vlstorage` 节点上执行，而不再经 `vlselect` 来回转发。[集群](https://docs.victoriametrics.com/victorialogs/cluster/)用户在大时间范围下能感受到明显更快的结果。
- 日志删除使用独立的 key：新的 `-deleteAuthKey` 标志用自己独立的 key 保护[删除 API](https://docs.victoriametrics.com/victorialogs/#how-to-delete-logs)的 `/delete/*` 端点，与 `-httpAuth.*` 互不相干。
- 慢查询日志中的等待时间：根据 `-search.logSlowQueryDuration` 输出的每条慢查询日志现在包含 `waitDuration`。它能区分一条查询是在队列里等空闲并发槽位，还是本身执行昂贵，于是你知道该加容量还是该改查询。
- vlstorage 节点也输出慢查询日志：`-search.logSlowQueryDuration` 现在同样作用于 vlstorage 节点。在[集群](https://docs.victoriametrics.com/victorialogs/cluster/)里，你能看出是哪个存储节点慢，而不只是整体查询慢。
- 新增 Unix domain socket 监听：VictoriaLogs 现在可以用 `-httpListenAddr=unix:/path/to/socket` 在本地 socket 上接受 HTTP 请求。同机上的 sidecar 与反向代理无需 TCP 端口即可访问，访问控制由文件权限决定。见 [Unix domain socket 文档](https://docs.victoriametrics.com/victorialogs/security-and-lb/#unix-domain-socket)。
- 新增 fsync 延迟面板：[单机](https://grafana.com/grafana/dashboards/22084)、[集群](https://grafana.com/grafana/dashboards/23274) 与 [vlagent](https://grafana.com/grafana/dashboards/24513) 的 Grafana 仪表盘在 Troubleshooting 区域新增 `Fsync avg duration` 面板。拖慢写入的慢盘会在造成写入问题之前先在这里显形。
- 新增压缩比随时间变化面板：单机与集群仪表盘现在展示压缩比随时间的变化。你可以看到新增一个 [stream field](https://docs.victoriametrics.com/victorialogs/keyconcepts/#stream-fields)、或在写入时做日志解析这类改动，如何影响磁盘占用。
- Logchef 集成：你现在可以把 [Logchef](https://docs.victoriametrics.com/victorialogs/integrations/logchef/) 作为另一个 UI 来查询与探索 VictoriaLogs 数据。
- Web UI 改进
  - 命中图表渐进加载：对慢查询，[Web UI](https://docs.victoriametrics.com/victorialogs/querying/#web-ui) 会逐步加载 hits 图表并展示进度指示。数据一开始出现你就能收窄时间范围，而不必等整条查询结束。
  - 更好的 stream fields 侧栏：`Stream fields` 侧栏现在支持搜索字段名与字段值、按命中数或名称排序，并提供 `Any value` 选项。选中的条目会固定在顶部。在大型部署里找到正确的 [stream](https://docs.victoriametrics.com/victorialogs/keyconcepts/#stream-fields) 快得多。
  - 更快的字段操作：在展开的日志条目里，`Exclude` 现在紧挨着字段值，收窄噪音日志所需的点击更少。Stream fields 也有视觉标记，对它们的 include／exclude 操作会自动使用 [stream filter](https://docs.victoriametrics.com/victorialogs/logsql/#stream-filter)。
  - Group 视图中的字段名：每个值前面现在都带字段名（`_msg` 除外），字段多的行更易读。
  - 命中图表的返回按钮：缩放或平移 hits 图表之后，一次点击即可回到上一个时间范围。
  - 自动刷新移到 Execute 按钮：自动刷新设置现在在 Execute 按钮的下拉菜单里，紧邻它所影响的操作。这为顶栏腾出空间。
  - 自定义 favicon 颜色：在设置里可以为浏览器标签页图标选颜色。这让 prod、staging、test 的标签页一眼可辨。
  - 更清爽的命中图表控件：当 `Group by` 设为 `none` 时，`Stacked` 开关会被隐藏，因为此时它没有作用。

[阅读 changelog](https://docs.victoriametrics.com/victorialogs/changelog/#v1530)

## VictoriaLogs v1.52.1：VictoriaLogs 首个 LTS 版本

这是**VictoriaLogs 的首个 LTS 版本**，为企业版用户带来 12 个月支持。

- 如果你在跑 v1.52.0，我们建议升级，因为该版本在写入时遇到重名 [stream field](https://docs.victoriametrics.com/victorialogs/keyconcepts/#stream-fields) 的日志可能 panic 或丢日志，而在查询由更早版本写入的这类日志时会 panic。
- 拼错的 `vl_udp_reqests_total` 指标已重命名为 [`vl_udp_requests_total`](https://docs.victoriametrics.com/victorialogs/metrics/#vl_udp_requests_total)。请更新使用旧名的仪表盘与告警。

以下是亮点：

- 更安全的日志删除：[删除 API](https://docs.victoriametrics.com/victorialogs/#how-to-delete-logs)的 `/delete/run_task` 端点现在只接受 `POST` 请求，这挡掉了一些基于 [SSRF](https://en.wikipedia.org/wiki/Server-side_request_forgery) 的删除攻击。Go 构建器也升级到 Go 1.26.8，以吸收上游安全修复。
- vlinsert 关停不再丢日志：在[集群](https://docs.victoriametrics.com/victorialogs/cluster/)模式下，`vlinsert` 在优雅关停时现在会把缓冲的日志排空到 `vlstorage` 节点，而不是直接丢弃。新的 `-insert.drainTimeout` 标志（默认 `5s`）限制它等待多久。
- 存储节点不可用时负载更均匀：从不可用的 `vlstorage` 节点改道的数据现在会均匀分摊到健康节点上。此前，`-storageNode` 列表里紧邻故障节点的那些节点可能拿到远多于其他的数据。
- 被取消的查询真的会停：当一条查询在 `vlselect` 上被取消或超时，`vlstorage` 上对应的工作现在也会停止，而不再白烧 CPU 与磁盘 I/O。
- 「最新日志」查询排序正确：像 `| sort by (_time desc) limit N` 这类查询，在其他 pipe 重写了 `_time` 时（例如 `math`、`replace`、`extract` 或 `unpack_json`）现在返回正确结果。此前它们可能报 `missing _time field` 错误，或返回乱序的日志。
- vlagent 文件采集修复：[File Collector](https://docs.victoriametrics.com/victorialogs/vlagent/#collect-logs-from-files) 在日志文件被删除时不再 panic，在无法读取相邻文件时也不再启动失败。配合 `-fileCollector.extraFields` 能正确设置 `file` 字段。不完整的最后一行会被丢弃并给出警告，而不是被拼到轮转后文件的第一行上。

[阅读发布说明](https://github.com/VictoriaMetrics/VictoriaLogs/releases/tag/v1.52.1)

## VictoriaTraces 0.12.0 发布：全新的内置 trace 探索 UI

- 这个版本引入了新的内置 UI（VTUI）用于探索 trace。你现在可以找到一条 trace、下钻到它的 span、看清是什么在拖慢你的应用，而不依赖任何外部可视化平台。

  自己到 playground 试试：<https://play-vtraces.victoriametrics.com/select/vmui/>
- 本次发布还包含 2 项 bug 修复与 2 项安全变更。

VictoriaTraces 现在自带内置的 Trace Explorer UI

[阅读 changelog](https://docs.victoriametrics.com/victoriatraces/changelog/#v0120)

## vmanomaly 1.30.7 发布：从 firing 告警直接跳到它的异常检测结果

在有状态升级或回滚之前，请检查[方向性兼容矩阵](https://docs.victoriametrics.com/anomaly-detection/migration/#compatibility-matrix)并运行 [`--dryRun`](https://docs.victoriametrics.com/anomaly-detection/migration/#dry-run)，预览持久化的模型状态与磁盘产物将如何迁移。

- 从 firing 告警直达数据：在你的 [vmalert](https://docs.victoriametrics.com/victoriametrics/vmalert/) 规则里加入[调查链接（investigation link）](https://docs.victoriametrics.com/anomaly-detection/ui/#investigate-a-firing-alert)，即可打开 UI 中已持久化的异常检测结果，模型、查询与事故时间范围都已预先选好。
- UI 中更简洁的模型选择：用 [`server.ui_allowed_models`](https://docs.victoriametrics.com/anomaly-detection/components/server/#parameters) 参数决定哪些模型出现在 UI 的模型选择器与自动调优目标里。这只影响 UI 展示，不限制通过 API 执行哪些模型。
- 活动与 AI 用量一眼可见：[自监控仪表盘](https://docs.victoriametrics.com/anomaly-detection/self-monitoring/#grafana-dashboard)（[Grafana ID 22337](https://grafana.com/grafana/dashboards/22337)）Revision 10 新增成功运行次数、被纠正的查询、按模型的视图，以及按实例的 [AI Copilot](https://docs.victoriametrics.com/anomaly-detection/ui/#ai-assistance) 用量，包括 token 与估算成本。缺失的遥测显示为 Unknown，成本估算不包含无定价的响应以及工具／服务器算力。
- 降低 reader 开销：[reader](https://docs.victoriametrics.com/anomaly-detection/components/reader/) 在解析数据点、准备列与加载单 chunk Parquet 数据时做的工作更少。
- 更准确的告警规则：从 UI 生成的告警规则现在使用严格的异常分数阈值（默认从 `>= 1` 改为 `> 1`），因此分数恰好等于阈值时不再触发。[Preset](https://docs.victoriametrics.com/anomaly-detection/presets/) 的版本后缀现在也会保留在指标选择器中。
- 更新 AI 辅助调查的文档：[MCP server v0.4.2](https://github.com/VictoriaMetrics/mcp-vmanomaly/releases/tag/v0.4.2) 打包了 v1.30.7 的文档，并新增了用 AI 助手调查已保存事故结果的指引。

[阅读 changelog](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1307)

## vmanomaly 1.30.6 发布：UI 中可搜索的 server 查询，以及实验性加固镜像

- 更轻松地查找与管理 server 查询：内置 [vmanomaly UI](https://docs.victoriametrics.com/anomaly-detection/ui/)从 [v1.9.0](https://docs.victoriametrics.com/anomaly-detection/ui/#v190) 升级到 [v1.9.1](https://docs.victoriametrics.com/anomaly-detection/ui/#v191)。Queries 表格中的 Server 标签页现在提供带模型过滤的可搜索列表、模型徽章，以及对单个或选中查询的一致操作。即使当前过滤器会把选中的查询隐藏，选择状态也会保留，UI 帮助里还列出了键盘快捷键。
- 试用实验性加固镜像：[Docker Hardened Images](https://docs.victoriametrics.com/anomaly-detection/quickstart/#experimental-hardened-image) 现已在 Docker Hub 与 Quay 上以 `v1.30.6-dhi` 与 `v1.30.6-enterprise-dhi` 标签提供，覆盖 amd64 与 arm64。两个标签指向同一个镜像，它减少 OS 包、且不含运行时 shell 或包管理器。标准标签（含 `latest`）保持原有基础镜像。感谢 Zakhar 与 Andrew Chubatiuk 的贡献。

加固镜像以非 root 用户运行，没有运行时 shell 与包管理器。切换之前，请检查挂载文件（例如配置与 license 文件）的权限，并确认容器用户能写入用于[状态恢复](https://docs.victoriametrics.com/anomaly-detection/components/settings/#state-restoration)的状态目录。

- 间歇性数据的估算更稳定：单变量 [Temporal Envelope](https://docs.victoriametrics.com/anomaly-detection/components/models/#temporal-envelope) 模型在间歇性数据上不再于批量学习与流式学习中产出不合理的当前时刻估算。这类情况下，只要存在有效观测，预测就回退到学到的中位数。显式的未来预测仍保持其外推行为，已有的模型状态依然可加载。
- 跨容器的调度一致：[周期调度器](https://docs.victoriametrics.com/anomaly-detection/components/scheduler/#periodic-scheduler)现在对区间触发、以及不带偏移量的 ISO `start_from` 值，一致地使用其配置的时区（默认 UTC）。带显式偏移的 ISO `start_from` 保留其确切时刻，于是调度不再依赖容器的本地时区。
- 更新 AI 辅助调查的文档：[MCP server v0.4.1](https://github.com/VictoriaMetrics/mcp-vmanomaly/releases/tag/v0.4.1) 现在包含 v1.30.6 的文档，AI 助手在帮你配置与调查 vmanomaly 时能拿到最新的指引。

[阅读 changelog](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1306)

## vmanomaly 1.30.5 发布：UI 中的多变量调查与按查询的业务策略

你是否在 v1.30.2-v1.30.4 上、且 `settings.n_workers` > 1 的情况下使用按查询的业务设置？**请升级到本版本或更高版本。**
本次发布修复了在[多进程模式](https://docs.victoriametrics.com/anomaly-detection/components/settings/#parallelization)下应用查询级数据范围、检测方向与最小偏离的方式。显式的查询设置现在会一致地优先于模型默认值。

- 修复多进程模式下的按查询业务设置：当 `settings.n_workers` > 1 时，查询级的 [`data_range`、`detection_direction`、`min_dev_from_expected` 与 `min_rel_dev_from_expected`](https://docs.victoriametrics.com/anomaly-detection/components/reader/#per-query-parameters) 现在一致生效。显式的查询策略优先于模型级回退值，而超出配置范围的观测保留其[越界异常分数](https://docs.victoriametrics.com/anomaly-detection/components/settings/#anomaly-score-outside-data-range)。
- 把相关信号放在一起调查：内置 [UI v1.9.0](https://docs.victoriametrics.com/anomaly-detection/ui/#v190) 为[多变量模型](https://docs.victoriametrics.com/anomaly-detection/components/models/#multivariate-models)新增了一个**实验性**的[多变量调查工作区](https://docs.victoriametrics.com/anomaly-detection/ui/#multivariate-investigation)。你可以对比对齐后的信号、检查单个通道、并看到每个 group 的联合异常分数，例如按服务或实例分组的 CPU 与内存。

  

  新的多变量调查 UI。
- 让查询与业务意图待在一起：你现在可以给查询命名、管理可复用的查询集合，并给每条查询它自己的数据范围、检测方向与最小偏离。继承控制让「哪些值来自模型默认」一目了然。见[查询浏览器（query explorer）](https://docs.victoriametrics.com/anomaly-detection/ui/#query-explorer)文档，或到 [playgrounds](https://docs.victoriametrics.com/anomaly-detection/ui/#playgrounds) 试试新交互。

  

  用于管理并保存查询的新 UI。
- 用 AI Copilot 减少手工配置：[AI Copilot](https://docs.victoriametrics.com/anomaly-detection/ui/#ai-assistance) 现在可以提出完整的命名查询集合及其策略，供你审阅批准。
- 跨查询共享自动调优：[共享自动调优（shared autotune）](https://docs.victoriametrics.com/anomaly-detection/components/server/#time-series-analysis-and-autotune-api)接受命名查询，在单次研究中评估多条查询与对齐后的多变量 group，返回一份共享模型配置。
- 更好地看清 AI 用量：Copilot 现在展示上报的 token、所用模型，以及在有定价时给出近似成本。重复上下文被减少，上下文与输出预算可配置，新的 [AI Copilot 自监控指标](https://docs.victoriametrics.com/anomaly-detection/components/monitoring/#ai-copilot-metrics)跟踪请求大小、上报 token、结束原因与本地预算拒绝。
- 随附配套工具更新：[vmanomaly MCP server v0.4.0](https://github.com/VictoriaMetrics/mcp-vmanomaly/releases/tag/v0.4.0) 与 [vmanomaly skills 插件 v1.1.0](https://github.com/VictoriaMetrics/skills/tree/main/plugins/vmanomaly)随本版本一同发布。

[阅读 changelog](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1305)

## 下个月见

忙碌的一个月，但也是好一个月：工具更趁手、查询更快、调查更容易，traces 也进了云。希望这次更新里有什么能让你的可观测性搭建顺手一点。下次见。

> 💡 **译注**：文中「LTS 版本」在 VictoriaLogs 这类自研存储上的含义，与一般软件不同：它承诺的不仅是 patch 修复，还包括**数据格式与 API 的稳定窗口**——企业版用户在 12 个月内可以放心升级而无需担心存储格式迁移或 LogsQL 行为变化。这也是为什么本文特意把 v1.52.1 与 v1.53.0 分开发布：前者进 LTS 分支只收安全与关键修复，后者继续吸收新特性。规划升级路径时，把「功能跟进线」与「LTS 稳定线」当成两条并行轨道会更清晰。

- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [vmestimator](https://victoriametrics.com/blog/tags/vmestimator/)
- [victorialogs](https://victoriametrics.com/blog/tags/victorialogs/)
- [victoriatraces](https://victoriametrics.com/blog/tags/victoriatraces/)
- [vmanomaly](https://victoriametrics.com/blog/tags/vmanomaly/)
- [observability](https://victoriametrics.com/blog/tags/observability/)
- [new features](https://victoriametrics.com/blog/tags/new-features/)

---

## 总结

**关键结论**

- 这是VictoriaLogs 的首个 LTS 版本，为企业版用户带来 12 个月支持
- 更准确的告警规则：从 UI 生成的告警规则现在使用严格的异常分数阈值（默认从 = 1 改为 1），因此分数恰好等于阈值时不再触发。Preset 的版本后缀现在也会保留在指标选择器中
- 这为 VictoriaLogs 企业版用户带来 12 个月的稳定性保障

**行文脉络**

- VictoriaMetrics 1.153.0 发布：vmauth 支持 OIDC 单点登录
- VictoriaMetrics 1.152.0 发布：集群模式下更准确的未使用指标报告
- vmestimator 0.1.16 发布：churn 比率估算
- VictoriaLogs 1.53.0 发布：集群模式下最新日志查询更快
- VictoriaLogs v1.52.1：VictoriaLogs 首个 LTS 版本
- VictoriaTraces 0.12.0 发布：全新的内置 trace 探索 UI
- vmanomaly 1.30.7 发布：从 firing 告警直接跳到它的异常检测结果
- vmanomaly 1.30.6 发布：UI 中可搜索的 server 查询，以及实验性加固镜像

*（本段由正文结构与核心要点自动整理。）*

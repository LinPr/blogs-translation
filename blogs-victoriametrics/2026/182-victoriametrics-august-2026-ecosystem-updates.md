# VictoriaMetrics 2026 年 8 月生态更新

> 原文标题：VictoriaMetrics August 2026 Ecosystem Updates
> 原文链接：https://victoriametrics.com/blog/victoriametrics-august-2026-ecosystem-updates/
> 发布日期：2026-09-08

---


## 核心要点

- 更快的 relabeling：使用多个精确指标名匹配器的 relabeling 规则最多快 30%
- Jesus Espino 发布了 Go v1.27 的交互式漫游，讲这门语言最新版本的主要特性与变化
- vmselect 并发度自动伸缩：-search.maxConcurrentRequests 现在随可用 CPU 核数伸缩，而不再停在固定的 16 上限
- v1.136.16 及更低版本（含已 EOL 的 LTS v1.122）
- v1.137.0 到 v1.148.2

## 导读

八月通常是安静下来的月份。但在 VictoriaMetrics，我们保持了节奏。这个月发布了两个 VictoriaMetrics 版本、一批 vmanomaly 更新、一期新的 Tech Talk，以及若干你可能错过的团队好文章：（全文分 5 个小节展开。）

---

- Jean-Jerome Schmidt-Soisson [论证了开源本身就是一种好的营销策略](https://victoriametrics.com/blog/open-source-is-good-marketing/)。
- Phuong Lee 延续 Go 并发系列，[写了 sync.Map 与它的 hash trie 设计](https://victoriametrics.com/blog/go-sync-map-hash-trie/)。
- Diana Todea 观察了 vmanomaly 搭配 MCP 与自然语言 AI skills 之后，如何[让工程师用大白话描述监控目标，并拿回一份经过校验的异常检测配置](https://victoriametrics.com/blog/observabilitys-sixth-sense-grounding-anomaly-detection-in-reality/)。
- Jesus Espino 发布了 [Go v1.27 的交互式漫游](https://victoriametrics.com/blog/go-1-27/)，讲这门语言最新版本的主要特性与变化。

## VictoriaMetrics 1.151.0 发布：修复关键的 HTTP Basic Auth 绕过漏洞

这个版本处理了五个安全公告。如果你正在运行受影响的版本，我们建议升级，尤其是使用 `-httpAuth.username` 与 `-httpAuth.password` 标志做访问控制的部署。

受影响的版本包括：

- v1.136.16 及更低版本（含已 EOL 的 LTS v1.122）
- v1.137.0 到 v1.148.2
- v1.149.0 到 v1.150.0

下图示意版本区间与安全版本的关系，对照自己正在运行的 patch 号即可判断是否受影响：

```
 版本轴 →
 ├──────────────┼──────────────┼──────────────┼───────────────┤
 v1.122   …   v1.136.16      v1.137.0       v1.148.2       v1.150.0
   │             │              │              │              │
   ▼             ▼              ▼              ▼              ▼
 ┌─────────────────────┐  ┌──────────────────────────┐  ┌────────────┐
 │  受影响（含 EOL LTS）│  │        受影响             │  │  受影响     │
 └─────────────────────┘  └──────────────────────────┘  └────────────┘
                                                             │
                    安全版本 ←───────────────────────────────┘
                     v1.136.17   v1.148.3   v1.151.0
```


- 修复 HTTP Basic Auth 绕过：该漏洞影响由 `-httpAuth.username` 与 `-httpAuth.password` 标志控制的认证。v1.151.0、v1.148.3 与 v1.136.17 **不受该漏洞影响**。
- 避免 vmselect 在磁盘空间不足时 panic：当没有足够磁盘空间存放临时搜索结果时，vmselect 现在会让查询请求失败（而不再像以前那样 panic）。
- 新增干净关停指标：新的 `vm_app_prev_shutdown_unclean` 指标报告上一次关停是否干净。它由 vmsingle、vmstorage、vmselect 与 vmagent 暴露，便于发现崩溃或强制重启。
- 改进 Kafka consumer 的排障能力：vmagent Kafka consumer 新增若干指标，帮助判断变慢的根源是 Kafka broker 还是 vmagent consumer 自身。详见 [Kafka 消费缓慢文档](https://docs.victoriametrics.com/victoriametrics/integrations/kafka/#slow-consumption)。
- 修复指标元数据分布不均：元数据现在会更均匀地分布到各存储节点，解决了用户可能看到意外的不完整元数据结果的问题。

[阅读 changelog](https://docs.victoriametrics.com/victoriametrics/changelog/#v11510)

## VictoriaMetrics 1.150.0 发布：默认开启多租户、更快的 relabeling

该版本受 HTTP Basic Auth 绕过漏洞影响。我们建议升级到 v1.151.0。

- 通过 header 的多租户默认开启：[`--enableMultitenancyViaHeaders`](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#multitenancy-via-headers)。VictoriaMetrics 现在无需额外配置即可通过 HTTP header 接受租户 ID，多租户配置方式与 VictoriaLogs、VictoriaTraces 保持一致。
- 更快的 relabeling：使用多个精确指标名匹配器的 relabeling 规则最多快 30%。
- vmselect 并发度自动伸缩：`-search.maxConcurrentRequests` 现在随可用 CPU 核数伸缩，而不再停在固定的 16 上限。
- 非法查询的错误码统一：`/api/v1/query` 与 `/api/v1/query_range` 对非法参数返回 400 Bad Request 而非 422，与 Prometheus 行为一致。
- 关停期间更高效的缓存：避免在重启前刚好发生轮转时存储从冷态启动，省掉不必要的缓存重建。
- vmagent 支持 Linode：vmagent 现在支持将 Linode 作为服务发现来源，用户可以自动发现并 scrape 运行在 Linode 基础设施上的目标。

[阅读 changelog](https://docs.victoriametrics.com/victoriametrics/changelog/#v11500)

## vmanomaly v1.30.3-v1.30.4 发布：分片更稳定、模型状态恢复更可靠

这次 vmanomaly 发布建立在[2026 年第二季度交付的新特性](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2026-q2/)之上。

我们建议直接升级到 [v1.30.4](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1304)，因为 v1.30.3 对 v1.130.0 到 v1.30.2 创建的 Temporal Envelope checkpoint 可能出现推理失败。vmanomaly v1.30.4 修复了所有多变量 Temporal Envelope checkpoint 的兼容性问题。在有状态滚动升级之前，请先运行 `--dryRun`，或使用 [MCP/skills 兼容性检查](https://docs.victoriametrics.com/ai-tools/)提前发现问题。细节见[迁移指南](https://docs.victoriametrics.com/anomaly-detection/migration/)。

**v1.30.4 修复了 v1.30.3 的两处回归**

- 空闲实例保持存活：没有分配到工作的分片依然存活且可观测，而不会关停。开启热重载时，它们无需重启就能接手新分配的工作。
- Temporal Envelope checkpoint 可正常恢复：v1.30.0-v1.30.2 写出的多变量 Temporal Envelope checkpoint 又能正确加载，因此升级不会丢掉已训练的模型状态。

**v1.30.3 亮点**

- 配置变更影响更小：当你修改某个分片的配置时，rendezvous sharding 会让不相关的工作负载留在当前分片上，随配置演进平滑迁移。修改分片数量仍然可能搬动工作负载。[进一步了解水平扩展](https://docs.victoriametrics.com/anomaly-detection/scaling-vmanomaly/#horizontal-scalability)。
- 更稳定的 Temporal Envelope 基线：当配置的季节性日历覆盖了数据中实际存在的模式的一个超集时，[Temporal Envelope](https://docs.victoriametrics.com/anomaly-detection/components/models/#temporal-envelope) 模型能产出更可靠的基线。Temporal Envelope 现在更可靠地处理部分出现的季节模式，冷启动与从历史数据初始化之间的行为也更一致。
- 更高效的高基数输出：[VM writer](https://docs.victoriametrics.com/anomaly-detection/components/writer/#vm-writer) 现在支持 `batch_max_series` 与 `batch_max_bytes`，用于切分大量预测输出，降低 HTTP 与序列化开销。
- 迭代更快：Temporal Envelope 现在是新调查的默认起点，在线模型在模型列表中排在前面，AI 建议的业务设置与模型向导及生成的配置保持同步。
- 故障场景下 UI 更健壮：一个非法的临时请求或一个不可达的数据源现在只会让对应任务失败，而不会让 `/vmui`、`/metrics` 与其他查询服务端点一起挂掉。

**自定义模型用户**：自动兼容性检查不覆盖自定义 Python 代码、依赖或序列化状态。如果你维护的自定义 many-to-one 模型仅依赖 `is_multivariate = True`，现在需要显式声明 `topology = ModelTopology.MANY_TO_ONE`。内置多变量模型无需改动，保持兼容。

## vmanomaly 1.30.2 发布：按查询配置策略、更轻量的多变量模型

如果你运行的是 v1.29.1 或更新版本，可以直接升级。更旧的版本请参考[迁移指南](https://docs.victoriametrics.com/anomaly-detection/migration/)并先跑一次 [dry run](https://docs.victoriametrics.com/anomaly-detection/migration/#dry-run)，或者让 [skills](https://docs.victoriametrics.com/ai-tools/#agent-skills) 与 [MCP server](https://docs.victoriametrics.com/ai-tools/#vmanomaly-mcp-server) 自动完成向后兼容性检查。

- VMUI 多租户改进：[VMUI v1.8.2](https://docs.victoriametrics.com/anomaly-detection/ui/#v182) 让多租户场景下的租户发现与切换更容易。
- 按查询配置异常策略：检测方向与偏离阈值现在可以在 [reader 配置](https://docs.victoriametrics.com/anomaly-detection/components/reader/#per-query-parameters)中按查询设定，于是每个 KPI 的策略可以跨模型保持一致，而不必重复配置（[模型到查询的示例](https://docs.victoriametrics.com/anomaly-detection/components/reader/#per-query-config-example)）。
- 新增 reader 并发控制：[`reader.workers` 设置](https://docs.victoriametrics.com/anomaly-detection/components/reader/#config-parameters)让数据读取阶段的资源使用更可预测。
- worker 的原生线程控制：[`settings.native_threads_per_worker` 设置](https://docs.victoriametrics.com/anomaly-detection/components/settings/#parallelization)降低 CPU 争抢、内存压力与拟合延迟。
- 自动清理拟合数据：当所有依赖模型完成并提交后，拟合数据会立即被清理。这对[在线模型](https://docs.victoriametrics.com/anomaly-detection/components/models/#online-models)的调度尤为有利，拟合数据不再一直等到下一个遥远的 `fit_every` 周期。
- 更高效的分组处理：基于磁盘的[分组（group-by）](https://docs.victoriametrics.com/anomaly-detection/components/models/#group-by)多变量工作负载现在运行时所需内存显著减少。只要通道集合不变，拟合好的模型现在可以接受顺序被打乱的输入通道。
- Temporal Envelope 的分通道护栏：多变量 [Temporal Envelope](https://docs.victoriametrics.com/anomaly-detection/components/models/#temporal-envelope) 模型可以按通道分别应用方向、数据范围与偏离护栏。例如瞄准 GPU 降频这一模式：温度上升、功耗上升、而时钟频率下降。
- 拟合更快、重复磁盘 I/O 更少：在不需要季节性特征或节假日特征时，Temporal Envelope 的开销更低。此外，vmanomaly 在拟合期间会跨模型复用磁盘查询结果。

**提前说明 vmoperator 兼容性**：下一个 vmoperator 版本将加入带类型的 `spec.reader.workers` 支持，并在 [VMAnomalyConfig](https://docs.victoriametrics.com/operator/resources/vmanomalyconfig/) 中识别查询级别的检测方向与偏离护栏。注意 `settings.native_threads_per_worker` 仍属于 vmanomaly 的原始配置，不会以带类型的 operator 字段形式暴露。

## 社区动态

八月，Tech Talk 以一个 AI 辅助的故障排查 demo 回归。这次 Palmersheim 与联合创始人 Roman Khavronenko 使用 VictoriaMetrics 的 [Agent Skills](https://docs.victoriametrics.com/ai-tools/#agent-skills) 与 [MCP servers](https://docs.victoriametrics.com/ai-tools/#mcp-servers)，在 VictoriaMetrics、VictoriaLogs、VictoriaTraces 与 vmanomaly 上运行 AI agent 排查事故。

JetBrains 为 Go v1.27 举办了发布派对，Jesus Espino 受邀讲了 Go Select Statement。错过的话可以看下面的录播。

> 💡 **译注**：这里的「两个版本」指的是 v1.149/1.150 与 1.151 这一串发布，其中 1.150 带漏洞、1.151 为修复版。VictoriaMetrics 的版本号采用 `major.minor.patch` 三段式，但对单机版与集群版是同一套编号；判断自己是否受影响只需看 patch 号是否落在文中的区间里。另外文中反复出现的「checkpoint」指的是模型状态快照，升级 vmanomaly 时这类快照的格式兼容性往往是最容易被忽略的破坏点。

八月的更新就到这里，下个月继续。

- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [vmanomaly](https://victoriametrics.com/blog/tags/vmanomaly/)
- [observability](https://victoriametrics.com/blog/tags/observability/)
- [new features](https://victoriametrics.com/blog/tags/new-features/)

---

## 总结

**关键结论**

- 更快的 relabeling：使用多个精确指标名匹配器的 relabeling 规则最多快 30%
- Jesus Espino 发布了 Go v1.27 的交互式漫游，讲这门语言最新版本的主要特性与变化
- vmselect 并发度自动伸缩：-search.maxConcurrentRequests 现在随可用 CPU 核数伸缩，而不再停在固定的 16 上限

**行文脉络**

- VictoriaMetrics 1.151.0 发布：修复关键的 HTTP Basic Auth 绕过漏洞
- VictoriaMetrics 1.150.0 发布：默认开启多租户、更快的 relabeling
- vmanomaly v1.30.3-v1.30.4 发布：分片更稳定、模型状态恢复更可靠
- vmanomaly 1.30.2 发布：按查询配置策略、更轻量的多变量模型
- 社区动态

*（本段由正文结构与核心要点自动整理。）*

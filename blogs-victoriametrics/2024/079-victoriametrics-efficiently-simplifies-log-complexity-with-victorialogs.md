# VictoriaMetrics 用 VictoriaLogs 高效简化日志的复杂性

> 原文标题：VictoriaMetrics Efficiently Simplifies Log Complexity with VictoriaLogs
> 原文链接：https://victoriametrics.com/blog/victoriametrics-efficiently-simplifies-log-complexity-with-victorialogs/
> 发布日期：2024-11-13

---


## 核心要点

- 把 haystack 检索的查询性能提升最多 1000 倍
- 相比同类方案，RAM 用量最多省 30 倍、磁盘空间最多省 15 倍
- 即将发布预览版，完整版本计划于 2025 年推出
- VictoriaLogs 对 Syslog 写入有強力支持，允许不经中间件直接通过 Syslog 写入
- 支持通过 Syslog 协议直接写入，无需代理与转换器

## 导读

把 haystack 检索的查询性能提升最多 1000 倍；相比同类方案，RAM 用量最多省 30 倍、磁盘空间最多省 15 倍；即将发布预览版，完整版本计划于 2025 年推出。

---

# VictoriaLogs 正式发布：带来无与伦比的性能与可扩展性

**犹他州盐湖城，2024 年 11 月 13 日**——今天我们非常高兴地宣布，我们的创新日志方案 [VictoriaLogs](https://victoriametrics.com/products/victorialogs/) 正式 GA 发布。

这是我们易用、开源的日志管理方案，它把强大的查询语言（便于日志检索）与极低的资源需求结合在一起。它非常适合管理和分析海量日志数据，尤其是在 Kubernetes 这类容器化环境中。

我们还宣布 VictoriaLogs Cluster 即将发布预览版，完整版本计划于 2025 年推出。

继续阅读完整公告以了解全部细节！

**VictoriaLogs——关键亮点：**

- 把 haystack 检索的查询性能提升最多 1000 倍
- 相比同类方案，RAM 用量最多省 30 倍、磁盘空间最多省 15 倍
- 可接收来自主流日志采集器的日志，包括 OpenTelemetry Collector、Vector、Fluentd、Logstash、Syslog、Rsyslog 与 Syslog-ng、Filebeat、Fluentbit、Fluentd、Logstash、Promtail、Telegraf、Journald 以及 DataDog
- 支持通过 Syslog 协议直接写入，无需代理与转换器

*「VictoriaLogs 解决了传统日志管理工具的主要难题。它显著降低内存占用与基础设施成本，对那些被海量日志中缓慢搜索折磨的人来说是个改变游戏规则的产品。VictoriaLogs 通过使用 bloom filter 加速 haystack 检索时间、快速定位相关数据，使查询速度比同类 Grafana Loki 快最多 1,000 倍。即便是 VictoriaLogs 的单机版本，也能替代最多 30 个节点的 Elasticsearch 集群。它是一个简化日志管理的高性能工具。」*

- Aliaksandr Valialkin，VictoriaMetrics 联合创始人兼 CTO。

**无缝集成，实现完整可观测性**
VictoriaLogs 与更广泛的可观测性生态无缝集成。它允许用户把日志与指标关联起来，从而提供系统性能与行为的整体视图。对 Vector、Fluentd、Logstash 这类流行日志投递器的支持，让采用变得容易，且不打断现有日志工作流。这种集成方式不仅简化了可观测性栈，还通过让用户在相关日志与指标之间快速切换，增强了故障排查能力。

**效率的新纪元**
VictoriaLogs 与竞争者的差异在于它使用自动调整的 bloom filter 而不是倒排索引，从而能给出准确的是/否答案的词语搜索。通过尽量减少花在解包、解析与读取日志上的 CPU 时间与磁盘读 IO，VictoriaLogs 在大规模场景下显著节省计算资源。

VictoriaLogs 对 Syslog 写入有強力支持，允许不经中间件直接通过 Syslog 写入。虽然 Syslog 仍是广泛使用的标准，但许多现有方案需要额外的代理或转换器，使写入流程复杂化。用户只需更新现有日志投递器的地址或 URL 就能轻松迁移到 VictoriaLogs，确保过渡顺畅。

*「VictoriaLogs 为日志管理性能树立了新标准，回应了当今数据密集型环境的需求。举例来说，Grafana Loki 在某个细节（比如 IP 地址或用户 ID）变化时就创建新的 log stream，而 VictoriaLogs 把这些细节当作每条日志记录中的普通信息——从而产生更少的 log stream，改善系统性能与资源利用率。VictoriaLogs 在做到这一切的同时，相比 Elasticsearch 最多节省 30 倍 RAM 与 15 倍磁盘空间，是处理海量日志量组织的理想选择。」*

- Aliaksandr Valialkin，VictoriaMetrics 联合创始人兼 CTO。

**为 wide events 而设计**
VictoriaLogs 针对高效存储与查询包含数百个字段的 wide events 做了优化，能接受字段集合各不相同的 wide events 而无需配置。该方案的 LogsQL 查询语言让高速查询 wide events 的统计信息变得简单。

**面向高性价比运维的智能架构**
VictoriaLogs 高效的数据管理还体现在磁盘 I/O 性能上，这解决了日志分析中的关键瓶颈。由于所需磁盘空间大幅减少，该方案在资源密集的查询中读取的数据量也显著下降。行业测试表明，这种方式能把查询性能提升最多两个数量级，重度查询在同等方案上的执行速度快最多 100 倍。

试用并告诉我们你的反馈：[https://victoriametrics.com/products/victorialogs/](https://victoriametrics.com/products/victorialogs/)

```
   VictoriaLogs 与 Loki 的 log stream 差异

   Loki：每个标签组合 = 一个 stream
   ┌──────────────────────────────────────────────────────┐
   │ stream{app="api", ip="10.0.0.1", user="u1"}  ─┐      │
   │ stream{app="api", ip="10.0.0.2", user="u1"}  ─┼─ 爆炸 │
   │ stream{app="api", ip="10.0.0.1", user="u2"}  ─┤      │
   │ ...                                          ─┘      │
   │ 高基数标签 → stream 数量爆炸 → 索引与内存压力           │
   └──────────────────────────────────────────────────────┘

   VictoriaLogs：细节只是字段
   ┌──────────────────────────────────────────────────────┐
   │ 一条日志记录 = 一组字段                                │
   │ {_time, _msg, app, ip, user, trace_id, ...}          │
   │ ip/user 变化不新增 stream，只新增一条记录              │
   │ 检索靠自动调整的 bloom filter（是/否判定，不误判）      │
   └──────────────────────────────────────────────────────┘
```

上图对应文中「Grafana Loki 在细节变化时创建新 stream，VictoriaLogs 把细节当作记录内的普通字段」这一点——这是两者在高基数场景下资源占用差异的根源。

> 💡 **译注**：文中的 "haystack search" 指「在一大堆数据里找一根针」式的大范围检索，对应 LogsQL 里的 `*` 全字段搜索与 `_msg:"..."` 过滤，其加速依赖 bloom filter 的「肯定不存在」判定：过滤器说没有就一定没有，说可能有才去解包读取。另外要注意，bloom filter 有假阳性（false positive）但没有假阴性（false negative），这正是它能在日志检索中安全使用的原因。

- [victorialogs](https://victoriametrics.com/blog/tags/victorialogs/)
- [log management](https://victoriametrics.com/blog/tags/log-management/)
- [kubernetes](https://victoriametrics.com/blog/tags/kubernetes/)
- [elastic](https://victoriametrics.com/blog/tags/elastic/)
- [grafana](https://victoriametrics.com/blog/tags/grafana/)
- [loki](https://victoriametrics.com/blog/tags/loki/)
- [wide events](https://victoriametrics.com/blog/tags/wide-events/)
- [syslog](https://victoriametrics.com/blog/tags/syslog/)
- [log collector](https://victoriametrics.com/blog/tags/log-collector/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [observability](https://victoriametrics.com/blog/tags/observability/)

---

## 总结

**关键结论**

- 把 haystack 检索的查询性能提升最多 1000 倍
- 相比同类方案，RAM 用量最多省 30 倍、磁盘空间最多省 15 倍
- 即将发布预览版，完整版本计划于 2025 年推出

*（本段由正文结构与核心要点自动整理。）*

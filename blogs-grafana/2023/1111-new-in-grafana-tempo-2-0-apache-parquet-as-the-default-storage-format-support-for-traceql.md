# Grafana Tempo 2.0 新特性：Apache Parquet 成为默认存储格式，支持 TraceQL

> 原文标题：New in Grafana Tempo 2.0: Apache Parquet as the default storage format, support for TraceQL
> 原文链接：https://grafana.com/blog/new-in-grafana-tempo-2-0-apache-parquet-as-the-default-storage-format-support-for-traceql/
> 发布日期：2023-02-02

---

## 核心要点

- Tempo 2.0 同时交付两个大特性：TraceQL 查询语言，以及 Apache Parquet 作为默认 trace 存储后端。
- 换用 Parquet 的代价是资源开销上升，运维者应按「至少 1.5 倍资源」来规划 Tempo 2.0 集群。
- 仍需要极致 trace-by-ID 性能的用户可以关掉 Parquet、继续跑旧的 v2 block 格式，官方文档给了开关。
- TraceQL 的最佳体验在 Grafana 9.4；9.3 已有可用的 TraceQL 编辑器，但结果可能不稳。
- 2.0 是一次带着破坏性变更的大版本：`search_enabled`、`metrics_generator_enabled` 等配置被移除或改名，升级前须过一遍发布说明。
- 有一处已知风险：加载 Tempo 1.5 实验性 Parquet block 时 compactor 可能报错甚至 panic。

## 导读

Tempo 2.0 是一次「重写后端 + 造一门新查询语言」的双重重构，因此延迟交付也在意料之中。文章先讲 TraceQL 能做什么（三个真实查询例子），再解释为什么要把默认存储从自研的 v2 格式换成开放的 Apache Parquet——换来的可组合性，代价是至少 1.5 倍资源。最后列出破坏性变更与已知问题。想升级的运维者最该关注的是资源配置和配置项改名这两件事。

---

[Grafana Tempo 2.0](https://github.com/grafana/tempo/releases/tag/v2.0.0) 终于来了，这次发布带来两个重要的新特性。

这个版本比我们希望的要慢，但事实证明，重写后端**同时**造一门新的查询语言确实相当困难。在团队的通力协作下，我们很自豪地发布支持 [TraceQL](https://grafana.com/docs/tempo/latest/traceql/?pg=blog&plcmt=body-txt)、并以 Apache Parquet 作为默认后端存储格式的 Tempo。

继续往下读，快速了解这个庞大的版本。如果你想看更深入的内容，别犹豫，直接去看 [changelog](https://github.com/grafana/tempo/blob/main/CHANGELOG.md#v200--2023-01-31)、[发布说明](https://grafana.com/docs/tempo/latest/release-notes/v2-0/?pg=blog&plcmt=body-txt)或[升级指南](https://grafana.com/docs/tempo/latest/setup/upgrade/?pg=blog&plcmt=body-txt)。

*在 ObservabilityCON 2022 的这段视频里，Grafana Labs 预告了 Tempo 2.0。*

## Grafana Tempo 2.0 的新特性

### TraceQL

TraceQL 是一门从零开始、专为「发现 trace」而设计的语言。它受 LogQL 与 PromQL 启发，因此我们预计用户会觉得学习曲线很平缓。**TraceQL 赋予了 Tempo 其他任何开源 tracing 方案都不具备的能力**，让它成为从 trace 中精确取出你想要的内容的最快方式。

长期愿景见[核心概念文档](https://github.com/grafana/tempo/blob/main/docs/design-proposals/2022-04%20TraceQL%20Concepts.md)，当前功能集合见 [TraceQL](https://grafana.com/docs/tempo/latest/traceql/?pg=blog&plcmt=body-txt) 文档。这里只举几个我们在内部用得很兴奋的例子。

用 TraceQL，你可以轻松搜索所有成功的 HTTP 状态码，并直接跳到匹配问题的 span：

`{ span.http.status_code >= 200 && span.http.status_code < 300 }`

另外，最近用 TraceQL 探索我们的数据时，我们通过平均聚合器发现了内部某些集群里 memcached 超时的问题：

`{ name="memcache.get" } | avg(duration) > 100ms`

我们还用 count 定位并清除了低价值的 trace：

`{ } | count() < 3`

TraceQL 才刚刚起步。我们还有大量功能在路上，而它已经为我们带来了很大价值。最好的 [TraceQL 体验](https://grafana.com/docs/tempo/latest/traceql/query-editor/?pg=blog&plcmt=body-txt)在 Grafana 9.4 里。Grafana 9.3 也有可用的 TraceQL 编辑器，但结果可能不稳定。

接下来的几个版本会持续增加能力。如果你有兴趣参与路线图优先级排序，欢迎参加我们的[月度社区电话会议](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit#)！

> 💡 **译注**：TraceQL 的查询形状是 `{ span 属性过滤 } | 管道阶段`。`{ }` 里按 span 的属性筛选，`|` 之后做聚合过滤（avg、count、sum 等）。它和 PromQL 的关键差别在于查询对象：PromQL 在时间序列上算，TraceQL 在单个 trace 的 span 集合上算，所以 `avg(duration) > 100ms` 表达的是「这个 trace 里匹配 span 的平均耗时超过 100ms」，而不是跨时间的平均值。

### Apache Parquet

Tempo 2.0 里我们兴奋的第二个大特性是 [Apache Parquet](https://parquet.apache.org/) trace 存储后端。新的默认后端会把你的 trace 数据以开放、易于消费的格式存储起来。

围绕 Parquet 格式，存在着一整个由数据库、批/流处理、查询引擎构成的生态，它们可以直接处理 Parquet 数据。通过 Tempo，我们努力构建一个全面的分布式 tracing 数据库，但我们也希望你能构建自己的工具、获得对你有用的洞察。**有了 Tempo 2.0，你的 tracing 数据不再被锁在专有格式里，也不再藏在厂商的后端之中。** 拿你的 tracing 数据去做点厉害的东西吧！

Tempo 之前的版本使用一种我们称为 v2 的格式，它在按 ID 存取 trace 上效率极高。Parquet 的代价更高，因为要多做构建列式块的工作，运维者在运行 Tempo 2.0 集群时应当预期资源需求至少增加 1.5 倍。

对大多数用户来说，与 TraceQL 的额外能力和用开放格式存储 trace 所带来的收益相比，这些额外资源微不足道。不过，Tempo 仍然坚守其最初的愿景：做一个高效的 trace-by-ID 存储。如果这正是你的需求，请查看[文档](https://grafana.com/docs/tempo/latest/configuration/parquet/?pg=new-in-grafana-tempo-2-0-apache-parquet-as-the-default-storage-format-support-for-traceql&plcmt=in-text#disable-parquet?pg=blog&plcmt=body-txt)了解如何继续运行 v2。

请注意：加载 Tempo 1.5 的实验性 Parquet 存储块存在潜在问题。你可能会在 compactor 里看到报错甚至 panic。我们只能在 1.5 与 2.0 之间的中间提交上复现这个问题，但如果你遇到任何问题，请[上报](https://github.com/grafana/tempo/issues/new?assignees=&labels=&template=bug_report.md&title=)，以便我们定位并修复。

存储路径的差异可以这样理解：

![Tempo 2.0 的两种存储路径：默认走 Parquet 列式块以支持 TraceQL 的扫描式查询；关掉 Parquet 则继续用 v2 的 trace-by-ID 布局，按 ID 取 trace 更快但无法做属性扫描。](/images/posts/grafana/1111-new-in-grafana-tempo-2-0-apache-parquet-as-the-default-storage-format-support-for-traceql/01-storage-choice.svg)

## 缺陷修复

我们可能在 Tempo 2.0 里修了一些 bug。

- [PR 1887](https://github.com/grafana/tempo/pull/1887) OTel receiver 出现致命错误时停止 distributor
- [PR 1700](https://github.com/grafana/tempo/pull/1700) 针对 NTFS 文件系统新增 WAL 文件分隔符 `+`，同时向后兼容旧分隔符 `:`
- [PR 1781](https://github.com/grafana/tempo/pull/1781) 让多租户在 HTTP 下正常工作
- [PR 1799](https://github.com/grafana/tempo/pull/1799) 修复 Parquet 搜索在 `http.status_code` 上的 bug，该 bug 可能导致返回错误结果
- [PR 1920](https://github.com/grafana/tempo/pull/1920) 修复 docker-compose 示例在 Apple M1 硬件上无法运行的问题
- [PR 1947](https://github.com/grafana/tempo/pull/1947) ingester 不再持久化没有 block 的租户
- [PR 2003](https://github.com/grafana/tempo/pull/2003) 通过合并部分 trace 返回更一致的搜索结果

## 破坏性变更

Tempo 2.0 相对 v1.5 有若干破坏性变更。我们借这次主版本号升级的机会对配置做了一些清理。此外，我们调整了一批配置项的默认值，以便更好地配合 Apache Parquet。为了让这篇博客不至于篇幅爆炸，这里只列出被改名的配置项。完整清单请参考[发布说明](https://grafana.com/docs/tempo/latest/release-notes/v2-0/?pg=blog&plcmt=body-txt)。

```
search_enabled:         // removed and defaults to true
metrics_generator_enabled:      // removed and defaults to true
query_frontend:
  query_shards:                  // removed. use trace_by_id.query_shards
querier:
  query_timeout:                 // removed. use trace_by_id.query_timeout
compactor:
  compaction:
    chunk_size_bytes:            // renamed to v2_in_buffer_bytes
    flush_size_bytes:            // renamed to v2_out_buffer_bytes
    iterator_buffer_size:        // renamed to v2_prefetch_traces_count
ingester:
  use_flatbuffer_search:         // removed. automatically set based on block type
storage:
  traces:
    wal:
      encoding:                  // renamed to v2_encoding
    block:
      index_downsample_bytes:    // renamed to v2_index_downsample_bytes
      index_page_size_bytes:     // renamed to v2_index_page_size_bytes
      encoding:                  // renamed to v2_encoding
      row_group_size_bytes:      // renamed to parquet_row_group_size_bytes
storage:
  trace:
    azure:
      storage_account_name:      // all fields set to snake_case
      storage_account_key:
      container_name:
```

## Grafana Tempo 的下一步

TraceQL，天天都是 TraceQL。我们有一大堆即将推出的特性，团队也很兴奋能在这门新语言上继续成长。此外，对于那些在数百 MB/s 量级上运行的运维者，我们很可能会继续推进性能改进与扩展选项。

随着 2.0 的发布，感觉 Tempo 正步入佳境。一个支持出色新查询语言的 Apache Parquet 后端，**或者**一个为需要海量 trace 仓库的人准备的高性能 trace-by-ID 后端。随你挑！你的 trace 归你。

Happy tracing！

如果你有兴趣了解更多 Grafana Tempo 动态或搜索方面的进展，欢迎加入 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=new-in-grafana-tempo-2-0-apache-parquet-as-the-default-storage-format-support-for-traceql&plcmt=in-text) 的 #tempo 频道，在[我们的社区论坛](https://community.grafana.com/c/grafana-tempo/40?pg=blog&plcmt=body-txt)提问，在 [Twitter](https://twitter.com/actually_chores) 上联系我们，或参加我们的[月度社区电话会议](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit#)。到时见！

如果你想更贴近「魔法发生的地方」，为什么不看看 Grafana Labs 的[开放职位](https://grafana.com/about/careers/?pg=blog&plcmt=body-txt)呢？

*上手 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 最便捷的方式是使用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)，我们的永久免费方案现在包含 50GB traces、50GB logs 与 10K series metrics。你可以[免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)！*

---

## 总结

- **2.0 的本质是换后端**：Parquet 让 trace 变成开放列式数据，于是 TraceQL 这类「扫属性」的查询才有可能；这是特性之间的因果，不是两件独立的事。
- **资源规划要一次到位**：官方给出的口径是「至少 1.5 倍资源」，原因在于写入时要额外构建列式块，不是调参能绕过的开销。
- **不想付这个代价也有退路**：关掉 Parquet 继续跑 v2 格式，适合只按 trace ID 查询、追求极致存取效率的场景。
- **升级是硬切换**：`search_enabled`、`metrics_generator_enabled` 被移除，`query_shards`、`query_timeout` 移到 `trace_by_id` 下，`*_bytes` 一批配置被加上 `v2_` 或 `parquet_` 前缀，配置不改直接起会失败。
- **有一个坑要提前查**：如果你在 1.5 里试过实验性 Parquet，升级到 2.0 后 compactor 可能报错甚至 panic，建议先确认存量 block 的情况。
- 一句话：Tempo 2.0 用 1.5 倍的资源，把「trace 仓库」换成了「可查询的开放数据集」。

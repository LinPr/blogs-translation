# Tempo 3.1 发布：Kafka 新特性、TraceQL metrics 更新、trace 脱敏等

> 原文标题：Tempo 3.1 release: new features for Kafka, TraceQL metrics updates, trace redaction, and more
> 原文链接：https://grafana.com/blog/tempo-3-1-release-all-the-latest-features/
> 发布日期：2026-09-30

---


## 核心要点

- 在上面的例子里，你拿回 2 个 span 而不是 101 个，响应也相应更小
- 5 作为可选格式引入，而在 3.1 中它成为默认
- pan-only 取数路径，现在对 vParquet5 block 默认开启，而 vParquet5 正是 Tempo 3.1 写入的格式
- 这里介绍 Tempo 3.1 中包含的一些 metrics-generator 改进，但完整清单请参考 changelog 与发布说明
- 但只有 vParquet5 支持，所以在此之前你必须主动选择 vParquet5 才能用它

## 导读

如果你对查询做分组，两条 series 只有在标签集完全匹配时才会合并，而一侧没有标签时会被广播到另一侧的每条 series 上。（全文分 5 个小节展开。）

---

你可以把 `with(extrapolate=true)` 与算术运算结合使用。写在表达式末尾的一个 hint 会同时作用于两个子查询：


```
({ status = error } | rate()) / ({ } | rate()) with(extrapolate=true)
```

hint 必须放在末尾。把 `with(...)` 放进子查询里是语法错误。

想进一步了解，请看算术运算的 [PR](https://github.com/grafana/tempo/pull/6866)、标量的 [PR](https://github.com/grafana/tempo/pull/7199)，以及[算术表达式](https://grafana.com/docs/tempo/latest/metrics-from-traces/metrics-queries/functions/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text#arithmetic-expressions)文档，还有[七月社区电话会](https://www.youtube.com/live/n9mBEd00D1s?si=Kzdrc8VHhA9jgQ_O)。

### 默认更快的 metrics 查询

Metrics 查询也更快了：我们看到简单查询的耗时接近缩短一半。我们在 Tempo 3.0 中以实验性形式引入的 span-only 取数路径，现在对 vParquet5 block 默认开启，而 vParquet5 正是 Tempo 3.1 写入的格式。

不需要完整 trace 结构的查询，现在处理单个 span 而不是整条 trace，这降低了延迟与内存占用。在一个预热过的测试里，`{ } |` `rate()` 在开启 span-only 时完成耗时略超过关闭时的一半。你不需要改动查询就能用上它，必要时可以按租户或按查询退出（opt out）。

想进一步了解，请看 [PR](https://github.com/grafana/tempo/pull/7179)与[更快的读取路径](https://grafana.com/docs/tempo/latest/metrics-from-traces/metrics-queries/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text#faster-read-path)文档。

## metrics-generator 的增强

[Metrics-generator](https://grafana.com/docs/tempo/latest/metrics-from-traces/metrics-generator/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text) 是一个可选的 Tempo 组件，从摄入的 span 中派生 metrics，为你提供 RED（Rate/Error/Duration）指标与 service graph（展示服务之间的关系）。这里介绍 Tempo 3.1 中包含的一些 metrics-generator 改进，但完整清单请参考 [changelog](https://github.com/grafana/tempo/releases#release-v3.1.0) 与[发布说明](https://grafana.com/docs/tempo/latest/release-notes/v3-1/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text)。

### 看清你的服务图为什么缺边

Tempo 通过把一次连接的 client span 与 server span 配对来构建 service graph 的边。当某一侧始终不到达时，这条边会过期，在你的图上留下一个洞，而你无法分辨"这条连接不存在"和"Tempo 没能匹配上"。

在 Tempo 3.1 中，我们给过期边计数器加了一个 `unmatched_span_kind` 标签，让你看到是哪一侧丢了。例如大量过期的边被标为 `SPAN_KIND_SERVER`，就说明存在 server-to-server 的插桩，它永远无法解析成一个节点。

想进一步了解，请看 [PR](https://github.com/grafana/tempo/pull/7709)、[service graph](https://grafana.com/docs/tempo/latest/metrics-from-traces/service_graphs/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text) 文档，以及[过期边（expired edges）](https://grafana.com/docs/tempo/latest/troubleshooting/metrics-generator/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text#expired-edges)排障文档。

### 识别更新后的 OTel 语义约定中的 `db.system.name`

OpenTelemetry [语义约定](https://opentelemetry.io/docs/specs/otel/semantic-conventions/) v1.30.0 把 `db.system` 属性重命名为 `db.system.name`。只发出新名字的插桩不再被识别为数据库调用，于是这些节点在一次 SDK 升级之后从你的服务图上消失，而且没有任何报错告诉你发生了什么。

Tempo 3.1 同时接受这两个属性来识别数据库请求与命名虚拟节点。当一个 span 同时携带两者时，`db.system` 优先，所以升级 SDK 不会重命名你 dashboard 与告警已经指向的节点。

感谢 [@iamrajiv](https://github.com/iamrajiv) 的这项贡献。想进一步了解，请看 [PR](https://github.com/grafana/tempo/pull/7697)与[数据库名属性](https://grafana.com/docs/tempo/latest/metrics-from-traces/service_graphs/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text#database-name-attributes)文档。

### 降低 metrics-generator 的每 span 成本

生成器会处理你摄入的每一个 span，所以每 span 的工作量决定了它运行成本的下限。构建标签集占了这份工作的相当大一部分。

span-metrics 与 service-graphs 处理器现在从 registry 借用池化的 label buffer，而不是每次都分配新的，我们稳态的 service-graphs 基准报告每次操作**零分配**。metric 名、标签与值都没变，所以你在 dashboard 上看不出差别，只是不再需要为那些 generator CPU 与内存做 provisioning 了。

想进一步了解，请看 [span metrics PR](https://github.com/grafana/tempo/pull/7498)与 [service graph PR](https://github.com/grafana/tempo/pull/7587)。

## 用 span pruning 让大 trace 更易读

单个用户请求可能产生许多 span。如果你的应用在那个请求背后跑了 100 个几乎相同的数据库查询，每一个都会成为独立的 span，你最终得到 1 个 root span 和 100 个看起来一模一样的数据库 span。这样的 trace 更难读，而请求发出的查询越多，情况越糟。

在 Tempo 3.1 中，trace-by-ID v2 端点会把每一组相似的叶子 span 折叠成一个汇总 span，它携带 `aggregation.span_count` 以及被替换掉的 span 的最小、最大、平均与总耗时。在上面的例子里，你拿回 2 个 span 而不是 101 个，响应也相应更小。span 只有在名称、kind、状态与父名称都匹配时才会归组，所以错误永远不会被折叠进成功里。这是在读取时发生的，不会有任何东西离开存储。

按查询请求它：


```
GET /api/v2/traces/<traceID>?span_pruning=true
```

在 Tempo 配置中把 `span_pruning_enabled_by_default` 设为 `true`，你就不必在每个请求上带 `span_pruning`：


```
query_frontend:
  trace_by_id:
    span_pruning_enabled_by_default: true
```

这同时也覆盖了 Grafana UI 与 Tempo MCP server 的 `get-trace` 工具——这两者目前都还不会发送该参数。请求中显式的 `span_pruning` 仍然优先，所以需要完整 trace 的调用方总能要求它。你也可以按租户设置这个默认值。

我们还给 trace-by-ID v2 端点加上了 TraceQL 过滤支持。它在 `q` 参数上接受单个 spanset 过滤器，所以你可以取一条 trace，但只拿回匹配的 span 而不是全部。默认这些 span 会自己返回；加上 `keep_hierarchy=true`，你就还能得到每个匹配项通向 root 的祖先路径。


```
GET /api/v2/traces/<traceID>?q={ span.http.status_code = 500 }&keep_hierarchy=true
```

`gcx` CLI [正在被更新以在](https://github.com/grafana/gcx/pull/1250) `gcx traces get` 上同时暴露这两者：`--prune` 用于 pruning，`--filter` 用于查询。

**注意：** Span pruning 是实验性功能。`span_pruning` 参数、其行为与响应格式在后续版本中可能变化。

想进一步了解，请看 trace pruning 的 [PR](https://github.com/grafana/tempo/pull/7566)、过滤器的 [PR](https://github.com/grafana/tempo/pull/7483)、[Query V2](https://grafana.com/docs/tempo/latest/api_docs/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text#query-v2) API 文档中的请求参数、[query-frontend](https://grafana.com/docs/tempo/latest/configuration/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text) 配置文档，以及[八月社区电话会](https://www.youtube.com/watch?v=FGpuZ4ul2hQ&list=PLDGkOdUX1Ujqe8WZ8T1h2pNjpll0t-KLw&index=1)。

## 让 trace 对比更快、对 AI 更高效

有时你想比较两条 trace：一个端点在部署后变慢了，而你手上有部署前的一条和部署后的一条；或者同一个请求对一个调用方成功、对另一个失败。无论哪种情况，手工比较都意味着翻遍两条 trace 去找那个变化了、出现或消失了的 span。

在 Tempo 3.1 中，你可以用 traces diff 把两个 trace ID 发给 query-frontend，直接拿回变化了什么，而不是把两条 trace 都拉过来自己比较。这也为 LLM 创造了一个小得多的上下文窗口，让 AI 驱动的调查更快、更便宜：


```
POST /api/v2/traces/diff
```


```
{
  "base": { "traceId": "<BASE_TRACE_ID>" },
  "compare": { "traceId": "<COMPARE_TRACE_ID>" }
}
```

默认情况下，你拿到一份 span 级的 patch，列出每个被新增、删除或修改的 span。不完整的 trace 会被拒绝，因为不完整 trace 里缺失的 span 看起来会像"被删除的 span"。

你也可以要求一份 summary 而不是 patch。它会报告 trace 延迟、错误与 span 数量是上升还是下降、结构是否变化、涉及哪些服务，以及发生变化的那些服务的毫秒级差值。它告诉你每个数字移动的方向，而不判断这是不是回归。一条变快的 trace 也可能只是失败得更早了。

summary 还能捕捉 patch 过滤掉的漂移。当一个服务里每个 span 都稍微变慢时，没有任何单个 span 越过每 span 容差，但该服务的 span 总耗时越过了，所以这个服务仍会作为"已变化"出现。

有多种工具可以拿到 traces diff。[gcx CLI](https://github.com/grafana/gcx) 以一个实验性的 `gcx traces diff` 封装了该 API，所以你能从终端比较两个 ID 而不必自己取任何一条 trace：


```
gcx traces diff --context prod -d <DATASOURCE_UID> <BASE_TRACE_ID> <COMPARE_TRACE_ID>
```

`tempo-cli experimental traces-diff` 则是对两个本地 trace JSON 文件做 diff，在你已经导出它们时很方便。它默认输出 patch，你可以用 `--format` 拿到 summary。我们在 2.9 中加入的 [Tempo MCP server](https://grafana.com/blog/grafana-tempo-2-9-release-mcp-server-support-traceql-metrics-sampling-and-more/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text#analyze-tracing-data-with-llms-mcp-server-support) 现在包含一个 `traces-diff` 工具，它优先返回 summary，所以连接到 Tempo 的 AI assistant 能得到可用答案，而不必总是拉回一份巨大的 patch。

**注意：** 这个端点是实验性的。请求与响应格式在后续版本中可能变化。

想进一步了解，请看 [API PR](https://github.com/grafana/tempo/pull/7523)、[CLI PR](https://github.com/grafana/tempo/pull/7468)、[MCP PR](https://github.com/grafana/tempo/pull/7785)、[traces diff](https://grafana.com/docs/tempo/latest/api_docs/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text#traces-diff) API 文档、[实验性 traces diff](https://grafana.com/docs/tempo/latest/operations/tempo_cli/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text#experimental-traces-diff) Tempo CLI 文档、[gcx traces diff](https://github.com/grafana/gcx/blob/main/docs/reference/cli/gcx_traces_diff.md) 参考，以及[比较 trace](https://grafana.com/docs/tempo/latest/api_docs/mcp-server/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text#compare-traces) 的 Tempo MCP 文档。

## 更好的查询性能与更低内存占用：vParquet5 成为默认 block 格式

Tempo 用 Apache Parquet 列式 block 格式存储 trace，并持续迭代其布局以获得更好的性能与效率。我们在 Tempo 2.10 中把 vParquet5 作为可选格式[引入](https://grafana.com/blog/tempo-2-10-release-all-the-latest-features/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text#v-parquet5-brings-new-features-to-tempo)，而在 3.1 中它成为默认。

本文前面提到的更快的 metrics 读取路径就是这个新默认值的一项回报。它只针对 vParquet5 实现，Tempo 对旧格式的 block 会回落到标准路径，所以你的 metrics 查询会随着新 block 的积累而变快。另一项回报是新写入的 block 支持 `span:childCount` intrinsic。我们在 2.10 中加入了它，但只有 vParquet5 支持，所以在此之前你必须主动选择 vParquet5 才能用它。

vParquet5 还为 Parquet 列的配置方式提供了更多自定义空间。现在你可以在 resource、span 与 event 三个层级各自拥有两倍数量的 string 专用列，并支持 integer 以及非常长或高基数的 string（也就是 "blob"）。利用这一点的最佳方式是使用新的 `tempo-cli` 命令 `suggest columns`。它会分析你的数据并告诉最优布局，还让你能轻松把输出复制粘贴进 Tempo 配置。

想进一步了解 vParquet5 带来的特性，请看[专用列（dedicated columns）](https://grafana.com/docs/tempo/latest/operations/dedicated_columns/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text)文档与 Tempo 2.10 发布博客的 [vParquet5 一节](https://grafana.com/blog/tempo-2-10-release-all-the-latest-features/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text#v-parquet5-brings-new-features-to-tempo)。你也可以看 [PR](https://github.com/grafana/tempo/pull/7775)与[Apache Parquet block 格式](https://grafana.com/docs/tempo/latest/configuration/parquet/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text)文档。

## 如何进一步了解

要查看 Tempo 3.1 中改进、bug 修复与破坏性变更的完整清单，请参考[发布说明](https://grafana.com/docs/tempo/latest/release-notes/v3-1/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text)与 [changelog](https://github.com/grafana/tempo/releases#release-v3.1.0)。升级之前，请阅读[升级你的 Tempo 安装](https://grafana.com/docs/tempo/latest/set-up-for-tracing/setup-tempo/upgrade/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text)，了解需要采取行动的变化。

如果你有兴趣听到更多 Tempo 消息，请在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text) 的 #tempo 频道加入我们，在我们的[社区论坛](https://community.grafana.com/c/grafana-tempo/?pg=tempo-3-1-release-all-the-latest-features&plcmt=in-text)提问，或参加我们每月的 [Tempo 社区电话会](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit#)。到时候见！

下图示意 Tempo 3.1 中几项关键改动的数据通路位置：

```
   ┌──────────────────────────────────────────────────────────────┐
   │ 写入侧                                                       │
   │   SDK/Agent ──OTLP──▶ Tempo distributor ──▶ ingester         │
   │                                              │               │
   │                                              ▼               │
   │                                       vParquet5 block        │
   │                                       （3.1 起为默认格式）   │
   │                                              │               │
   │                                              ▼               │
   │                              metrics-generator（可选组件）   │
   │                              ├─ span-metrics → RED 指标      │
   │                              └─ service-graphs → 服务图      │
   │                                 3.1 改进：                   │
   │                                 · 池化 label buffer，零分配  │
   │                                 · 过期边加 unmatched_span_kind│
   │                                 · 兼容 db.system.name        │
   └──────────────────────────────────────────────────────────────┘
                              │
                              ▼
   ┌──────────────────────────────────────────────────────────────┐
   │ 读取侧                                                       │
   │   TraceQL metrics 查询                                       │
   │     · span-only 取数默认开启（仅 vParquet5）→ 约 2x 更快     │
   │     · 算术表达式 + with(extrapolate=true)（hint 放末尾）     │
   │                                                              │
   │   trace-by-ID v2                                             │
   │     · span_pruning=true → 相似叶子 span 折叠为 1 个汇总 span │
   │       （101 span → 2 span，携带 span_count 与 min/max/avg/∑）│
   │     · q={...} + keep_hierarchy=true → 只取匹配 span + 祖先   │
   │                                                              │
   │   POST /api/v2/traces/diff                                   │
   │     · 默认返回 span 级 patch（added / removed / modified）   │
   │     · summary：延迟/错误/span 数方向 + 结构变化 + 涉及服务   │
   │     · 为 LLM 缩小上下文窗口 → AI 调查更快更便宜              │
   └──────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这篇发布说明里最值得关注的是**"为 AI 消费而降噪"这条暗线**，它出现在三个不同的改动里，但很容易被当成互不相关的独立功能。① **span pruning**：101 个相同 span 折叠成 2 个——这表面是"让人读得懂"，实质是**减少 token**。而且它明确保证"错误不会被折叠进成功里"（按 name/kind/status/parent name 分组），这一点非常关键，否则聚合会把异常吞掉。② **traces diff**：文中直接说了"creates a much smaller context window for an LLM"，把两条 GB 级 trace 的比较压缩成一份 patch 或 summary。更精妙的是 summary 里那个"**漂移捕捉**"逻辑——当每个 span 都只慢一点点时，per-span 容差抓不住，但服务级总耗时能抓住。这说明设计者考虑的不是"精确 diff"，而是"人类/AI 真正能察觉到什么"。③ **`unmatched_span_kind` 标签**同样是为可诊断性：服务图缺边时，以前你只能看到"图上有洞"，现在能看到"是 server 侧没来"，直接指向 server-to-server 插桩这个根因。④ 技术上还有一个容易忽略的兼容性细节：**`db.system` → `db.system.name` 的重命名**。OTel SemConv v1.30.0 的这个改动属于"静默破坏"类型——不报错、不告警，只是节点从服务图上消失了。Tempo 选择同时接受两者、且旧名优先，这个优先级顺序很有讲究：它保证了**现有 dashboard 和告警指向的节点名不会变**，避免升级 SDK 导致告警失联。⑤ **零分配（zero allocations）** 这个优化目标值得单独说：metrics-generator 处理每个 span，所以任何 per-span 的堆分配都会被 span 速率放大。用池化 label buffer 替代每次新建，在稳态下做到零分配，等于把 GC 压力从"随流量线性增长"变成"常数"。这类优化在高吞吐组件里收益极大，而且因为没有改变任何指标名/标签/值，属于完全无感升级。⑥ 最后提醒：**span pruning 与 traces diff 都是 experimental**，参数与响应格式都可能变，生产使用要有心理准备。

---

## 总结

**关键结论**

- 在上面的例子里，你拿回 2 个 span 而不是 101 个，响应也相应更小
- 5 作为可选格式引入，而在 3.1 中它成为默认
- pan-only 取数路径，现在对 vParquet5 block 默认开启，而 vParquet5 正是 Tempo 3.1 写入的格式

**行文脉络**

- metrics-generator 的增强
- 用 span pruning 让大 trace 更易读
- 让 trace 对比更快、对 AI 更高效
- 更好的查询性能与更低内存占用：vParquet5 成为默认 block 格式
- 如何进一步了解

*（本段由正文结构与核心要点自动整理。）*

# Tempo 3.0 发布：面向规模与更低 TCO 的新架构、TraceQL metrics 正式可用等

> 原文标题：Tempo 3.0 release: a  new architecture for scale and lower TCO, TraceQL metrics GA, and more
> 原文链接：https://grafana.com/blog/tempo-3-0-release-all-the-latest-features/
> 发布日期：2026-06-01

---


## 核心要点

- 如果你使用复杂的 TraceQL 查询，在迁移到 Tempo 3.0 之前请查阅升级说明
- 由于 Tempo 3.0 包含重大架构变更，我们编写了一份迁移指南，帮你把 Tempo 2.x 配置迁移到 3.0
- 另外，在升级到 Tempo 3.0 之前，也请参见升级你的 Tempo 安装了解破坏性变更与迁移指引
- Tempo 3.0 在 vParquet5 与 TraceQL 执行两方面都带来了大幅查询性能改进
- 详情（包括限制与破坏性变更）请参见 PR 6353 与 PR 7012

## 导读

关于配置与更多信息，请参见 [PR](https://github.com/grafana/tempo/pull/6392) 与[文档](https://grafana.com/docs/tempo/latest/metrics-from-traces/span-metrics/span-metrics-metrics-generator/?pg=tempo-3-0-release-all-the-latest-features&plcmt=in-text#filtering)。（全文分 4 个小节展开。）

---

### **用 probability sampling state 做采样补偿**

对使用[头部采样（head-based sampling）](https://grafana.com/docs/tempo/latest/set-up-for-tracing/instrument-send/set-up-collector/tail-sampling/?pg=tempo-3-0-release-all-the-latest-features&plcmt=in-text#head-and-tail-sampling)的环境，生成的 metrics 可能会低估真实流量，除非 processor 知道如何根据被采样的 span 把 metrics 按比例还原。

Tempo 支持 `span_multiplier_key` 配置，用来指定一个携带采样比例的 span 或 resource attribute，从而按比例放大 metrics。例如，如果 span 带有属性 `X-SampleRatio=0.1`（10% 采样），设置 `span_multiplier_key: "X-SampleRatio"` 就会让每个 span 计为 10 个请求。

3.0 的新增内容：我们还在 span metrics 与 service graph 上加了 `enable_tracestate_span_multiplier` 配置，提供另一种方式——从 W3C tracestate header 中提取乘数，使用 [OpenTelemetry probability sampling threshold](https://opentelemetry.io/docs/specs/otel/trace/tracestate-probability-sampling/)。

启用时，`enable_tracestate_span_multiplier` 优先于 `span_multiplier_key`。

更多信息请参见 [PR](https://github.com/grafana/tempo/pull/6684) 与[文档](https://grafana.com/docs/tempo/latest/metrics-from-traces/span-metrics/span-metrics-metrics-generator/?pg=tempo-3-0-release-all-the-latest-features&plcmt=in-text#handling-sampled-traces)。

## 用 trace 脱敏保护敏感数据

trace 数据可能包含敏感信息，包括个人可识别信息（PII）。本次发布包含新的脱敏能力，帮助运维人员在需要时移除 trace 数据。

新的 `tempo-cli redact` 命令通过 gRPC 向后端 scheduler 提交脱敏任务。运维人员提供一个租户与一个或多个 trace ID，Tempo 创建后端任务，重写对象存储中受影响的 block，移除匹配的 trace 数据。


```
tempo-cli redact \
  --tenant=STRING \
  --trace-id=TRACE-ID,... \
  <scheduler-addr>
```

更多信息请参见 [PR](https://github.com/grafana/tempo/pull/6832) 与[文档](https://grafana.com/docs/tempo/latest/operations/tempo_cli/?pg=tempo-3-0-release-all-the-latest-features&plcmt=in-text#redact-traces)。

## 查询性能改进

Tempo 3.0 在 vParquet5 与 TraceQL 执行两方面都带来了大幅查询性能改进。

### **vParquet5**

Tempo 使用 [Apache Parquet 列式 block 格式](https://grafana.com/docs/tempo/latest/configuration/parquet/?pg=blog&plcmt=body-txt/#apache-parquet-block-format)存储 trace，TraceQL 查询就在这些 Parquet block 中存储的 trace 上执行。

vParquet5 是 Tempo 中基于 Parquet 的列式 block 格式的最新迭代，现在每类 scope（span、resource 与 event）最多支持 20 个专用 string 列（从 10 个翻倍），以及最多 5 个 integer 列。它还是动态做到的，从而把开销压到只剩你真正用到的部分。

专用列能提升查询性能，因为它把常用或被频繁查询的属性存在自己的列里，实现同类数据就近存放以获得最佳效率，并在查询时做定向读取。Tempo CLI 的 analysis 与 suggestion 命令也做了更新，帮助判断为你的数据该把哪些属性设为专用列。更多不一定更好，你的最优配置可能不需要用满所有可用列。

详情请参见 [PR](https://github.com/grafana/tempo/pull/6282)。

### **TraceQL AST 优化**

Tempo 现在会自动把同一属性上受支持的重复条件重写为更快的内部数组操作，加速查询执行。例如，像 `{ resource.service.name="frontend" || resource.service.name="backend" || resource.service.name="api" }` 这样的查询，可以在执行前被内部重写，用户无需任何改动。

这是一个破坏性变更。操作符 `!=` 与 `!~` 的隐式数组匹配语义已经改变：`!=` 现在表示 `NOT IN`，`!~` 现在表示 `MATCH NONE`。正则操作数现在必须是字符串或字符串数组；此前因为能被转换为正则字符串而被接受的值，现在可能被拒绝。如果你使用复杂的 TraceQL 查询，在迁移到 Tempo 3.0 之前请查阅[升级说明](https://grafana.com/docs/tempo/v3.0.x/set-up-for-tracing/setup-tempo/upgrade/?pg=tempo-3-0-release-all-the-latest-features&plcmt=in-text#traceql-array-matching-changes)。

TraceQL AST（Abstract Syntax Tree，抽象语法树）优化可以通过在 query frontend 配置中设置 `skip_ast_transformations=all` 来关闭。你也可以用 hint `skip_ast_transformations=all` 针对单个查询退出优化。

详情（包括限制与破坏性变更）请参见 [PR #6353](https://github.com/grafana/tempo/pull/6353) 与 [PR #7012](https://github.com/grafana/tempo/pull/7012)。

## 启用 Tempo MCP server 的新方式

在 Tempo 2.9 中，我们[引入了 MCP server 支持](https://grafana.com/blog/grafana-tempo-2-9-release-mcp-server-support-traceql-metrics-sampling-and-more/?pg=tempo-3-0-release-all-the-latest-features&plcmt=in-text#analyze-tracing-data-with-llms-mcp-server-support)，作为 LLM 与 AI agent 通过 TraceQL 等 endpoint 查询和分析 Tempo 数据的实验性方式。除了通过配置启用该特性之外，你现在还可以[使用一个专用 flag](https://github.com/grafana/tempo/releases/tag/v2.10.4) 来启用：


```
--query-frontend.mcp-server.enabled=true
```

详情请参见 [PR](https://github.com/grafana/tempo/pull/6903) 与[文档](https://grafana.com/docs/tempo/latest/api_docs/mcp-server/?pg=tempo-3-0-release-all-the-latest-features&plcmt=in-text)。

## 迁移到 Tempo 3.0

由于 Tempo 3.0 包含重大架构变更，我们编写了一份[迁移指南](https://grafana.com/docs/tempo/latest/set-up-for-tracing/setup-tempo/migrate-to-3/?pg=tempo-3-0-release-all-the-latest-features&plcmt=in-text)，帮你把 Tempo 2.x 配置迁移到 3.0。另外，在升级到 Tempo 3.0 之前，也请参见[升级你的 Tempo 安装](https://grafana.com/docs/tempo/latest/set-up-for-tracing/setup-tempo/upgrade/?pg=tempo-3-0-release-all-the-latest-features&plcmt=in-text)了解破坏性变更与迁移指引。

我们还为 [Tempo CLI](https://grafana.com/docs/tempo/latest/operations/tempo_cli/?pg=tempo-3-0-release-all-the-latest-features&plcmt=in-text) 增加了一个新的迁移命令。

对单体部署，我们建议使用：


```
tempo-cli migrate config old-config.yaml > new-config.yaml
```

下图示意本次三个主线变更的作用位置：

```
   ① 采样补偿（metrics 由 span 生成时）
      spans（已采样，携带比例）
        └─▶ span metrics / service graph processor
               · span_multiplier_key（从属性取比例）
               · enable_tracestate_span_multiplier（从 tracestate 取，优先）
                    └─▶ metrics 按比例还原 ≈ 真实流量

   ② trace 脱敏（数据已在对象存储里）
      tempo-cli redact --tenant --trace-id ...  <scheduler-addr>
        └─ gRPC ─▶ 后端 scheduler ─▶ 后台 job 重写 Parquet block
                    （移除指定 trace）

   ③ 查询性能
      vParquet5：每 scope 最多 20 string 列 + 5 int 列（动态按需）
      TraceQL AST：重复同属性条件 → 内部数组操作
                   ⚠ 破坏性：!= 变 NOT IN，!~ 变 MATCH NONE
```

> 💡 **译注**：三个变更里，最该在升级前仔细核对的是 **TraceQL 的语义变更**——`!=` 从"不相等"变成 `NOT IN`、`!~` 变成 `MATCH NONE`，这是**语法没变、含义变了**的类型，最容易在无声无息中产出错误结果（比如原本"这个属性不匹配某正则"的过滤，现在可能匹配到空值或数组元素上的不同语义）。这类变更比"报错"危险得多，因为查询照样返回、只是结果集变了。文中给的逃生口很实用：`skip_ast_transformations=all` 可以全局关掉，也能按查询用 hint 关掉，迁移期可以先用它保命。第二点是采样补偿的两条路径差异：`span_multiplier_key` 依赖你**自己在 span 上打一个采样比例属性**（要埋点配合），而 `enable_tracestate_span_multiplier` 直接从 W3C tracestate 里读 OTel 的 probability sampling threshold——后者不需要额外埋点，只要用支持该规范的 sampler 就自动有值，所以它优先是对的。第三点是 `tempo-cli redact` 的重要性：trace 里经常夹着 PII（URL 参数、用户 ID、错误信息里的邮箱），GDPR 的"被遗忘权"要求你**能真删**，而列式存储里数据被打包进 Parquet block，删一条 trace 意味着重写整个 block——所以它做成了异步的后端 job，而不是同步删除。

---

## 总结

**关键结论**

- 如果你使用复杂的 TraceQL 查询，在迁移到 Tempo 3.0 之前请查阅升级说明
- 由于 Tempo 3.0 包含重大架构变更，我们编写了一份迁移指南，帮你把 Tempo 2.x 配置迁移到 3.0
- 另外，在升级到 Tempo 3.0 之前，也请参见升级你的 Tempo 安装了解破坏性变更与迁移指引

**行文脉络**

- 用 trace 脱敏保护敏感数据
- 查询性能改进
- 启用 Tempo MCP server 的新方式
- 迁移到 Tempo 3.0

*（本段由正文结构与核心要点自动整理。）*

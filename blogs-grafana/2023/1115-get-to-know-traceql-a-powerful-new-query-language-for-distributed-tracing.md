# 认识 TraceQL：为分布式追踪打造的全新查询语言

> 原文标题：Get to know TraceQL: A powerful new query language for distributed tracing
> 原文链接：https://grafana.com/blog/get-to-know-traceql-a-powerful-new-query-language-for-distributed-tracing/
> 发布日期：2023-02-08

---

## 核心要点

- TraceQL 随 Grafana Tempo 2.0 一同发布，是专为 trace 从零设计的查询语言，语法借鉴 PromQL / LogQL。
- 查询以 `{ }` 包裹条件、逐 span 求值：语法区分不带点的 intrinsics（`name`、`duration`、`status`）与带点的 attributes（`.http.status_code`）。
- 支持字符串、数值、duration、bool、status 五种类型，以及 `=~` 正则；但**不做类型转换**，`{ .userID = 1000 }` 与 `{ .userID = "1000" }` 是两次不同的查询。
- 作用域可指定 `resource.` / `span.`，遵循 OpenTelemetry 语义约定时用更窄的作用域能让 Tempo 只读必要的 Parquet 列，查询效率显著更高。
- 管道用 `|` 串联，`count()`、`avg()` 等阶段可在返回前做聚合过滤，例如 `{ .service.name = "db" } | count() > 10 | avg(duration) > 10ms`。
- 结构化查询 `{ } > { }`（直接子 span）与 `{ } >> { }`（任意下游）已在规划中；新查询 UI 需 Grafana 9.3+。

## 导读

Tempo 2.0 带来了一个明显缺失的拼图：光有 trace 存储还不够，你还得能问出好问题。TraceQL 就是为此而生的查询语言——它不满足于「找到某个 span」，而是想表达「trace 里是否存在这样一段事件顺序」。这篇文章解释为什么现有工具（service graph、exemplar）不够用、TraceQL 的语法与类型系统长什么样、作用域如何影响性能，并预告了结构查询与管道聚合。读完你能直接上手写查询，也知道哪些写法会让 Tempo 少读一大半数据。

---

在 Grafana Labs，我们热爱 tracing，所以我们一直在埋头打磨 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)——一个开源、可高度扩展的分布式追踪后端。

Tempo 刚刚发布了 [2.0 版本](https://github.com/grafana/tempo/releases/tag/v2.0.0)。配合这次发布，我们很高兴展示 TraceQL——一门为分布式追踪设计的强大新查询语言。本文会讲清楚我们为什么创造 TraceQL、它如何工作、你今天就能怎么用，以及后续迭代的计划。

## 为什么要加 TraceQL？

分布式 trace 里蕴藏着海量信息，而自动插桩之类的工具让采集数据变得很容易。但从 trace 中提取价值要难得多。比如，Tempo 的 [metrics-generator](https://grafana.com/docs/tempo/latest/metrics-generator/?pg=blog&plcmt=body-txt) 能把 trace 聚合成 service graph 和 span metrics，[exemplar](https://grafana.com/docs/grafana/latest/fundamentals/exemplars/?pg=blog&plcmt=body-txt) 则让你从 API 延迟的尖峰跳转到造成这次尖峰的那条 trace。但 trace 能做的远不止这些。

trace 是事件在你的组件之间流动的轨迹。它具有树结构——有根、有分支、有叶子——任意位置都可以挂任意键值数据，当然还有时间戳。于是我们想探索：借助这种结构，能提出哪些新的问题？除了找出孤立的事件，我们能不能找出**事件的序列**？

我们意识到，需要一门新语言来表达这些问题——一门[为与 trace 配合而从头设计](https://vimeo.com/773194063)的语言。同时，从 PromQL 和 LogQL 中汲取灵感，我们希望它的语法既熟悉又灵活。

## TraceQL 基础

先回顾一下 trace 的结构。如下图所示，这是一条来自标准三层应用的 trace，包含负载均衡器（lb）、app 和数据库。左侧的树是从根上的负载均衡器开始、到调用数据库结束的事件序列。我展开了 app 中主 API 调用的详情，并标注了几个数据点。

![三层应用的 trace 树：根 span 在 lb，中间是 app 的 API 调用，叶子是若干次数据库访问；每个 span 都带 span name、service name、duration 与一组属性。](/images/posts/grafana/1115-get-to-know-traceql-a-powerful-new-query-language-for-distributed-tracing/01-trace-tree.svg)

1. **Span name**：这个事件的唯一文本，如 `HTTP GET - root`。
2. **Service name**：创建这个 span 的组件名，如 `app`。在左侧树里可以看到好几个 span 都来自 `app`。
3. **Duration**：这一次请求耗时 1.72ms。
4. **Attributes**：附加在 span 上的元数据，是一组键值对，可以承载海量信息。值可以是任何你想要的东西，但有一些[业界约定](https://github.com/open-telemetry/opentelemetry-specification/tree/main/specification/resource/semantic_conventions)能提升互操作性，很多插桩库也会自动往这里填数据。

TraceQL 的核心是**找到 span**。让我们拿几个查询在这条 trace 上跑一下，看看各自的效果。

最简单的查询长这样：

`{ }`

花括号里的条件会作用到每个 span 上；命中就返回。这里没有任何条件，所以匹配一切。这在排查问题时很有用，但让我们看一个更真实的例子。下面这个查询会找到截图中展开的那个主应用 API 请求：

`{ .service.name = "app" && name = "HTTP GET - root" }`

拆开看：第一部分检查 service name，第二部分检查 span name。`&&` 表示两个条件都必须为真（逻辑与）。

我们也可以按 duration 以及区域内标注的任意属性做过滤：

`{ duration > 1ms && .http.method = "GET" && .http.status_code = 200 }`

还能用复杂的布尔逻辑。下面这个查询会找出 app 中所有慢的或失败的 API 请求：

`{ .service.name = "app" && (duration > 10s || .http.status_code >= 500 ) }`

你可以在 [Grafana](https://grafana.com/grafana/?pg=blog&plcmt=body-txt) 中 Tempo 数据源的全新使用体验里使用 TraceQL。TraceQL 查询编辑器带自动补全，结果以表格形式返回。每条命中的 trace 都会返回，并附带一个可展开的预览，展示这条 trace 中命中你查询的 span。

![TraceQL 的执行路径：花括号条件先决定读哪些 Parquet 列，再逐 span 求值过滤，之后可串联管道阶段做聚合，最后返回命中的 trace。](/images/posts/grafana/1115-get-to-know-traceql-a-powerful-new-query-language-for-distributed-tracing/02-query-pipeline.svg)

在结果表格里，span ID 是新的深链，点开会打开对应 trace 并滚动到该 span。表格右侧那些会随查询变化的数据列，取决于查询里用到的过滤条件。这里我们按 service name、HTTP method 和 URL 搜索，所以这几列会带着命中的值出现。

### 语法

再仔细看语法。眼尖的读者可能已经注意到，上面有些条件以点（`.`）开头，有些则没有。这是因为 TraceQL 区分两类数据：一类是 span 的基础字段，我们称之为 *intrinsics*；另一类是其余部分，即可自定义的键值对，称为 *attributes*。

下面是 intrinsics 列表。这些是保留字，使用时**不带**点：

1. `name`
2. `duration`
3. `status`

其他所有数据点都存放在 span 的 attributes 里，完全可自定义。它们以点（`.`）寻址，点后面的就是名字。例如：

- `.http.status_code`
- `.service.name`
- `.foo`
- `.bar`

### 数据类型

TraceQL 完全感知数据类型，对文本、数值和 duration 运算都有完善支持。有些字段的类型永远固定（比如 intrinsics 里的 **name** 和 **duration**）；其他 attribute 可以是任意支持类型，也就是任意一种 [OpenTelemetry 数据类型](https://github.com/open-telemetry/opentelemetry-proto/blob/main/opentelemetry/proto/common/v1/common.proto#L31)。

- **String**：高效的大小写敏感匹配与正则表达式
- **Numeric**：基本的比较运算：`=`、`!=`、`>`、`>=` 等
- **Duration**：支持 `10ms`、`15.5s` 这类易读写法，以及 `=`、`<`、`<=` 等比较
- **Bool**：布尔值可与内建关键字 **true** 和 **false** 比较
- **Status**：span status 可与内建关键字 **ok**、**error**、**unset** 比较

举例：

- `{ .http.url =~ "/api/v2/.*" }`
- `{ .http.status_code >= 500 }`
- `{ duration > 10ms }`
- `{ .bool = true }`
- `{ status = error }`

有时同一份数据里同一个 attribute 会存在不同类型，比如 `userID` 既可能是字符串也可能是整数。TraceQL **不做类型转换**，它只检查与你查询中推导出的类型相同的值：

`{ .userID = 1000 }`    // 只看整数

`{ .userID = "1000" }`  // 只看字符串

> 💡 **译注**：不做隐式类型转换是有意的设计取舍。如果允许 `"1000"` 和 `1000` 互相匹配，那么查询结果就依赖于底层存储的编码细节——同一份数据在 Parquet 里是 int64 还是 byte array，会静默地改变命中集合，排查问题时极难解释。代价是写查询的人必须知道自己字段的真实类型，这也是为什么要先遵循 Semantic Conventions 再写查询。

### 作用域

TraceQL 原生支持 OpenTelemetry 的 resource 级与 span 级作用域属性。对 [resource](https://opentelemetry.io/docs/reference/specification/resource/semantic_conventions/) 和 [span](https://opentelemetry.io/docs/reference/specification/trace/semantic_conventions/) 都使用语义约定是最佳实践：它能在整个组织内形成共同语境、让工作流与查询可复用，并通过减少重复来提升效率。使用作用域语法时，我们可以只针对 resource 级属性、只针对 span 级属性，或者两者都看。

```
[resource.service.name]   // 只检查 resource 级属性
[span.service.name]       // 只检查 span 级属性
.service.name             // 两者都检查
```

### 管道

TraceQL 有即时执行的管道，可以在返回结果前做额外的聚合与过滤。管道用 `|`（竖线）创建，并且可以串联。下面这个查询会找出那些对数据库发起了 10 次以上调用、且这些数据库调用的平均耗时超过 10ms 的 trace：

`{ .service.name = "db" } | count() > 10 | avg(duration) > 10ms`

### 列式读取

TraceQL 由 Tempo 新的 [Parquet 列式格式](https://grafana.com/blog/2023/02/01/new-in-grafana-tempo-2.0-apache-parquet-as-the-default-storage-format-support-for-traceql/?pg=get-to-know-traceql-a-powerful-new-query-language-for-distributed-tracing&plcmt=in-text)驱动。它让 Tempo 只访问满足查询所需的数据。例如，如果你搜索 `{ .http.status_code >= 500 }`，Tempo 可以只加载 HTTP status code 相关的列，快速找出值匹配的 trace。这对性能有很有意思的含义：通过调整查询、在可能时收窄属性作用域，你能精确控制会访问哪些列，从而提升搜索速度、降低 Tempo 的资源消耗。如果你遵循 OpenTelemetry 的语义约定，下面两个查询等价，但第一个跑起来会高效得多：

`{ resource.service.name = "api" && span.http.url = "/method" }`

`{ .service.name = "api" && .http.url = "/method" }`

## 接下来做什么

TraceQL 才刚刚开始。我们已经讲了如何用一门表达力极强的语言去找 span。但我在开头提到的那些问题呢？我们能提出哪些新问题，又该如何找出事件的序列？事实上，关于在 TraceQL 里怎么做到这些，我们已经有了宏大的计划。下面是即将到来的高级能力预览。

### 结构查询

分布式追踪真正大放异彩的地方，是众多服务彼此通信的微服务环境。我们将能写出在 trace 内查找事件序列的查询：

- **子节点操作符 `{ } > { }`**：该操作符查找的是——第二个过滤器中匹配的 span，是第一个过滤器中匹配 span 的**直接子节点**。例如，下面这个查询找出 service A 直接调用了 service B 的 trace：

`{ .service.name = "A" } > { .service.name = "B" }`

- **后代操作符 `{ } >> { }`**：该操作符查找的是——第二个过滤器中匹配的 span，出现在第一个过滤器匹配 span 的**任意下游**。例如，下面这个查询找出 dev 集群里发生的某件事导致 prod 集群中发生了某件事的 trace：

`{ .cluster = "dev" } >> { .cluster = "prod" }`

### 更多管道处理

管道是一项非常强大的能力，我们等不及想看它会催生哪些创造性的工作流。我们正在添加新的阶段与聚合：

- **`by(.attribute)`**：把 trace 拆成若干组 span，同组共享该 attribute 的相同取值，然后把这些组传给管道中的下一阶段。
- **`coalesce()`**：`by()` 的逆操作，把多个 span 组合并回来。
- **`min` / `max` / `sum`**：在 `avg` 和 `count` 之外新增的聚合函数。

### 什么时候可用？

TraceQL 的第一阶段现在已经可以在 [Tempo 2.0](https://grafana.com/blog/2023/02/01/new-in-grafana-tempo-2.0-apache-parquet-as-the-default-storage-format-support-for-traceql/?pg=blog&plcmt=body-txt) 中使用。新的查询体验可以在 [Grafana 9.3+ 中预览](https://grafana.com/docs/tempo/latest/traceql/query-editor/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 和 dashboard 最省事的方式。我们提供慷慨的永久免费额度，以及适配各种场景的套餐。[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **定位**：TraceQL 不是「Tempo 版的 LogQL」，而是围绕 span 树结构设计的查询语言；它的第一等公民是 span，而不是时间序列或日志行。
- **两类数据必须分清**：`name`、`duration`、`status` 是保留字 intrinsics，不带点；其余全部是带点的 attributes。写错前缀会得到空结果而不是报错，这是最常见的踩坑点。
- **类型不做转换**：字段的存储类型决定命中集合，写查询前先确认 attribute 的真实类型，否则会以为「数据没上报」。
- **性能靠作用域**：`resource.` / `span.` 前缀能收窄 Parquet 列读取范围，等价查询在效率上可能差一个数量级；配合 OpenTelemetry 语义约定效果最好。
- **能力边界**：当前版本的核心是「逐 span 过滤 + 管道聚合」；跨 span 的时序关系（`>`、`>>`）与 `by()` / `coalesce()` 属于下一阶段，规划中而非已可用。
- 一句话：TraceQL 把「trace 里有没有这样一段事」变成了可查询的对象，前提是你接受它的类型与作用域纪律。

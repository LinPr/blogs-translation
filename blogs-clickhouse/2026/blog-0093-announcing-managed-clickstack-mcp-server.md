# 宣布托管版 ClickStack MCP Server

> 原文标题：Announcing the Managed ClickStack MCP Server
> 原文链接：https://clickhouse.com/blog/announcing-managed-clickstack-mcp-server
> 发布日期：2026-06-26

---

## 核心要点

- 上个月 Open House 上发布的 ClickStack MCP Server 现已登陆 ClickHouse Cloud 的 Managed ClickStack，托管端点 `https://mcp.clickhouse.cloud/clickstack`，认证走 OAuth 2.0。
- 与通用 ClickHouse MCP Server 不同，它暴露的是面向可观测性的**语义化排查工具**（事件模式、属性与离群值关联、慢 trace 分析等），底层仍执行优化过的 ClickHouse 查询。
- 内部基准显示：相比标准 ClickHouse MCP，用这套工具完成一次排查的 tool call 少 **25%**，一致性提升 **2.5 倍**，评测分数提升近 **20%**。
- 事件模式工具采用「轻量查询 + Drain3 聚类 + 计数外推」的路径，查询开销是固定的，不像手写正则聚合那样随数据量线性增长、并撞上高基数输出。
- Agent 负载可跑在独立算力上，与写入、面向用户的负载隔离；compute-compute separation、notebooks、dashboard、协作排查流程都照常可用。
- 工具不止于「排查」：它还能创建 dashboard、持久化查询、管理告警，把一次调查变成可共享的运维产物。

## 导读

这篇文章回答的是：当一个 MCP server 已经能连上 ClickHouse，为什么还要专门为可观测性再造一个。ClickHouse 团队在构建 AI Notebooks 时反复发现，可观测性工作流和通用 BI 负载的行为完全不同——让模型每次现写 SQL 去还原查询模式，等于把上下文预算耗在查询机制而不是问题本身上。于是他们把「找日志模式、关联属性与离群值、看慢 trace、在多信号间流转」这些固定套路封装成稳定的工具，底层依然是 ClickHouse。文章用事件模式工具做例子，讲清「固定开销 + 采样聚类」如何避免正则聚合的基数爆炸，随后说明托管版在此基础上额外提供了全保真数据的长时间保留和独立算力。读完你能判断什么时候该用结构化工具、什么时候该退回原生 SQL，以及如何把 agent 的调查结果落到 ClickStack 里给团队复用。

---

## 把 ClickStack MCP Server 带到云端

上个月在 Open House 上，我们介绍了 ClickStack MCP server，把驱动 ClickStack 的那套可观测性排查能力开放给外部 agent 和 AI 工作流。它最初作为开源 ClickStack 的一部分发布，让用户可以把 Claude、Cursor、Codex 这类工具直接连到自己的可观测性数据上——通过一组专门为 logs、metrics 和 traces 设计的排查原语。

今天，我们把同样的能力带到了 ClickHouse Cloud 上的 Managed ClickStack。

对 Managed ClickStack 用户来说，这意味着 agent 现在可以使用同一批专用的可观测性工具，同时享受 ClickStack 底层架构带来的好处：团队可以更长时间地保留更多遥测数据，以低成本存储未采样的 logs、metrics 和 traces，并避免其他地方常用来控制可观测性开销的 rollup。

这些能力让 agent 拿到明显更多的上下文。它们可以跨越更长的历史窗口做推理，识别随时间浮现的趋势，并用完整的遥测数据而非采样或聚合后的视图来排查底层系统。

MCP server 同样受益于 ClickStack Cloud 的整体架构。Agent 工作负载可以跑在专用计算资源上，独立于写入负载和面向用户的负载；同时 compute-compute separation、notebooks、dashboard 以及协作式排查工作流依然可用。结果是：把 AI agent 引入生产可观测性，不必再多运维一套系统。

> 如果你想用 ClickStack MCP server，请看[完整的安装与配置指南](https://clickhouse.com/docs/use-cases/observability/clickstack/mcp#managed-clickstack)。

## 为什么需要一个专用的可观测性 MCP？

现在已经有通用的 ClickHouse MCP server，它在宽泛的分析任务和以 SQL 驱动的探索上表现不错。但在构建 AI Notebooks 的过程中，我们反复发现：可观测性工作流的行为和一般 BI 负载并不一样。当模型面对的是结构化的排查工具、而不是反复生成原始 SQL 查询时，表现要好得多。

![clickstack_mcp.png](https://clickhouse.com/uploads/clickstack_mcp_95a62233a7.png)

原始 SQL 很强大，但很多可观测性调查很难表达成一次性的查询。像挖掘重复出现的日志模式、跨时间窗口比较行为、定位 trace 离群值的根因、或者沿着 logs→metrics→traces 追踪一次调查，都需要多步分析和领域特有的逻辑。把这些全部留给模型，就意味着它每次都要从头重建所需的查询模式和分析逻辑，把上下文花在查询机制上，而不是问题本身。

ClickStack MCP server 给 agent 提供的是更高层的语义工具。它不只暴露原始 SQL 接口，而是提供一组稳定的工具：在日志模式中找趋势、把属性与离群值关联起来、检查慢 trace、用可重复的工作流推进一次调查。在底层，这些工具执行仍然是优化过的 ClickHouse 查询，但 agent 交互的是「意图级」操作，而不必每次手工拼装复杂的分析。

这些工具带来的结果，是我们的内部基准显示：相比标准的 ClickHouse MCP，完成一次排查的 tool call 少 **25%**，一致性提升 **2.5 倍**，评测分数提升近 **20%**。其中很大一部分来自给模型提供了高杠杆的语义化排查工具，而不是逼它只靠原始 SQL 生成每一个工作流。

> 💡 **译注**：这里的「语义工具胜过原始 SQL」不是模型能力问题，而是上下文经济学问题。一条手写的事件模式查询往往长达几十行（正则归一化 + 分组 + 计数 + 时间分桶），模型要在每次调用里重复生成这段逻辑，一次生成错一个括号就得整段重来；而工具调用只需要一个 `event_patterns(time_range=...)` 的参数，语法空间小得多，可重复、可缓存、也可做确定性校验。代价是灵活性：工具覆盖不到的路径，就必须留一条直通 SQL 的退路——这也是下文专门讨论「保持灵活性」的原因。

---

## 今天就开始用

想看看 MCP server 在你自己数据上怎么工作？几分钟内就能启用 Managed ClickStack，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=o11y&loc=blog-cta-1110-get-started-today-sign-up&utm_blogctaid=1110)

---

### 工具示例：事件模式

以事件模式（event patterns）工具为例。

ClickStack 中的事件模式用于处理海量 logs 或 traces：把相似事件聚类到一起，从而让人看得懂。

![event_patterns.png](https://clickhouse.com/uploads/event_patterns_47b3286fb2.png)

用户不必在数百万行日志里滚动，而是拿到一小组有意义的分类，看清哪些错误在反复出现、哪些是新出现的、哪些正在推动事件量的变化。

在原始 SQL 里，这件事很难高效表达。模型通常需要生成一条先把事件体归一化的查询——往往用正则表达式——再按产生的模式分组，并按时间统计出现次数。在大的数据集上，这种做法的开销随扫描数据量增长，而且很快就会撞上高基数输出、超长查询时间或不必要的服务器压力。配额和查询复杂度限制可以兜住最糟的情况，但用户往往还是得先缩窄时间范围、或者调整底层数据模型，问题才能被回答。

ClickStack MCP server 走的是另一条路。对事件模式，它可以跑少量更轻的查询：一次是对匹配事件做随机采样，一次是统计结果集的总量。采样结果随后在 MCP 层用 Drain3 算法处理以识别模式，最终计数经过外推和排序后返回给 agent。

![event_patterns_mcp.png](https://clickhouse.com/uploads/event_patterns_mcp_dfc443cb77.png)

{{< figure src="/images/posts/clickhouse/blog-0093-announcing-managed-clickstack-mcp-server/01-flow.svg"
    caption="事件模式工具的调用路径：库内只跑随机采样和总量计数两条轻量查询，Drain3 聚类在 MCP 层完成，计数按采样比例外推后返回。" >}}

这给模型提供了一个好得多的原语。查询开销是固定的，而不是随完整数据集线性增长；原始输出的基数低得多；即便底层事件体高度多变，工具依然能良好工作。

> 💡 **译注**：关键在于「谁来承担基数」。正则分组把基数压力留在数据库侧——每种不同的日志模板都是一条新分组，模板越碎结果集越大，最后要么被 `max_result_rows` 截断，要么把内存打满。改成先采样、再在 MCP 层聚类，基数问题就变成了「样本里有多少种模板」这个可控的小问题，再按采样比例把计数放大回去。代价是结果是估计值而非精确值，这也是为什么该工具必须先拿到全量计数（第二条查询）再做外推。

### 复用工具

这些工具同样被用在 ClickStack AI Notebooks 内部。模型并不是在排查的每一步手工拼接大段 SQL，而是面对已经理解底层可观测性工作流和 ClickStack 优化的专用工具。

（原文此处嵌入一段演示视频：[ai_notebook 演示](https://clickhouse.com/uploads/ai_notebook_6446f8392a.mp4)。）

### 保持灵活性

与此同时，我们并不认为结构化排查工具应当完全取代直接访问 SQL。

ClickHouse 在 agent 负载和可观测性上表现如此之好的原因之一，是 SQL 依然是一门极其强大的探索性语言。有时一次事故调查终究会走到一个节点：再没有更高层的抽象能帮上忙，你就是需要直接访问底层数据。结构化工具高效地处理了许多重复的、常见的排查路径，但当工程师或 agent 需要更深入、需要验证不寻常的假设、或者要回答系统从未被显式设计去回答的问题时，SQL 始终是那个逃生通道。

在实践中，两种工作流会相当自然地互补：用优化过的排查原语完成调查的大多数环节，然后在情况需要时切到原生查询。

### 不只是排查，还有编排

虽然有些工程师很乐意直接在终端或 Claude Code 这类 agent harness 里工作，但调查最终总要分享给别人。SRE 需要协作、保留上下文，并在得出结论后呈现证据。

这就是为什么我们认为可观测性 MCP server 不应该只暴露排查原语。真实的运维工作流还需要编排原语：创建 dashboard、持久化搜索、管理告警、在团队之间分享结论。

这对本地 agent 工作流尤其重要。如果 agent 在本地调查一起事故，产出的证据需要被持久化到某个地方，好让更大的团队分享和复核。把原始聊天输出复制进文档、或者生成静态报告，在真实事故中很快会失效，并导致前后不一致。

因此，ClickStack MCP server 直接在 ClickStack 内部暴露了双向的管理工具。Agent 不只是能排查事故，还能创建 dashboard、持久化搜索，并验证产出的工件确实包含了所需的证据和可视化。

在实践中，调查会自然而然地演化为持久的运维工件，而不是一次性丢弃的聊天记录。

## 具备完整上下文与专用算力的 MCP server

随着可观测性日益由 agent 驱动，我们预期查询数量和被分析的数据量都会显著增长。与传统 dashboard 不同，agent 天生是探索性的：反复迭代地探查系统、验证假设，在 logs、metrics 和 traces 之间来回穿行。

与此同时，这些调查的质量严重依赖上下文。Agent 需要更长的保留窗口来做历史分析和趋势发现，也需要未采样的遥测数据才能看清全貌。缺少这些上下文时，一次调查很容易沿着一条看起来有希望的路走下去，最后才发现相关数据已经被采样掉、聚合掉，或者根本不再保留。

综合起来，这些趋势对底层可观测性平台提出了新要求：它需要以低成本长期保留全保真遥测数据，同时支撑显著更高的查询量——因为 agent 会持续探索、调查和验证假设。

（原文此处嵌入一张 ClickStack 与传统可观测性方案的交互对比图。）

Managed ClickStack 正是为这类负载设计的。它构建在 ClickHouse Cloud 之上，让团队以低成本保留大量 logs、metrics 和 traces，同时避免为了控制可观测性成本而常被采用的采样和 rollup。

![agentic_compute_pool.png](https://clickhouse.com/uploads/agentic_compute_pool_89a959a591.png)

同样重要的是，agent 负载可以通过专用计算资源与写入负载、面向用户的负载隔离开。这让团队能够独立扩展 agent 驱动的排查，同时确保生产 dashboard、告警和写入管道不受影响。

## 在 Managed ClickStack 中连接 MCP Server

上手 Managed ClickStack MCP server 很直接。ClickHouse Cloud 上的 ClickStack 暴露了一个托管 MCP 端点 `https://mcp.clickhouse.cloud/clickstack`，并使用 OAuth 2.0 做认证。

连接之前，请确认你有一个已启用 ClickStack 的 ClickHouse Cloud service。MCP 访问可以在 Cloud console 中开启：选择 **Connect → Connect with MCP**，打开 MCP 支持开关。

![MCP server 配置界面](https://clickhouse.com/uploads/mcp_server_config_b3a6e59515.png)

启用之后，进入该 service 的 ClickStack，选择 **Team Settings → API & Agents**。在这里，ClickStack 为常见 MCP 客户端（包括 Claude Code、Cursor 和 Codex CLI）提供了预配置好的连接串。

![mcp_config.png](https://clickhouse.com/uploads/mcp_config_39f8cffa61.png)

配置完成后还需要完成认证。例如，假设你复制了给 Claude 用的 MCP 连接串：

```sh
claude mcp add clickstack --transport http https://mcp.clickhouse.cloud/clickstack --header "x-service-id: 11e1031f-9a13-4cac-9bc7-d4ec9286ec17"
```

这时启动 Claude Code，运行 `/mcp`，然后选择 clickstack-cloud 走完 OAuth 流程。

> 有个重要细节：生成的连接串里包含 ClickHouse Cloud 的 service ID，它决定了由哪个 ClickHouse service 执行底层查询。如果你希望 agent 负载跑在专用算力上、与其他负载隔离，可以创建一个[子 service](https://clickhouse.com/docs/cloud/reference/warehouses)，并从该 service 启动 ClickStack。这样生成的 MCP 配置会自动指向合适的 service，让 agent 驱动的排查能够独立于写入负载和面向用户的负载进行扩展。

连接成功后，agent 就可以直接与 ClickStack 的可观测性原语交互。例如，你可以这样提问：

*"给我看过去 24 小时错误率最高的 service"*

![simple_mcp_call.png](https://clickhouse.com/uploads/simple_mcp_call_3e12c36cd2.png)

在底层，MCP server 会把这些请求路由到 AI Notebooks 所用的同一批优化过的排查工具，而不是完全依赖临时生成的 SQL。

假设我们排查支付 service 的延迟升高问题，并通过 Claude 最终判定根因是缓存驱逐（cache eviction）问题。

![investigate_issues.png](https://clickhouse.com/uploads/investigate_issues_5f73fb12c2.png)

到这一步，我们需要一种持久化并分享这次调查的方式。我们可以把 Claude 的原始输出复制到文档里，或者让模型生成一份静态 HTML 报告，但两种流程都算不上自然。

下面我们用 MCP server 生成一个汇总此次调查的 dashboard，并把结论直接持久化到 ClickStack 中，同时有一个校验步骤确认该 dashboard 呈现了所需的证据。

![create_dashboard.png](https://clickhouse.com/uploads/create_dashboard_80c18cbec3.png)

![generated_dashboards.png](https://clickhouse.com/uploads/generated_dashboards_4fbf21a8f9.png)

最终得到的 dashboard 是一个持久化的工件，既汇总了事故，也为任何 RCA 文档提供了证据呈现。

> 如果你想用 ClickStack MCP server，请看[完整的安装与配置指南](https://clickhouse.com/docs/use-cases/observability/clickstack/mcp#managed-clickstack)。

## 结论

我们相信可观测性正日益由 agent 驱动，但要让 agent 真正有效，只给它们原始数据的访问权限是不够的。它们需要专用的排查工具、长期上下文、全保真遥测数据，以及在大规模下运行的能力。借助 Managed ClickStack

（原文在此处即结束，末句似被截断。）

## 总结

- **托管版的增量是「上下文 + 隔离」，不是新工具**。语义化排查工具在开源 ClickStack 里已经有了；Managed 版补的是更长的保留窗口、未采样的全保真遥测，以及独立算力池。
- **判断该用工具还是 SQL，看的是问题是否可复用**。重复出现的路径（事件模式、慢 trace、跨窗口比较）交给工具，一次性的、假设验证型的问题退回 SQL，文章明确把 SQL 定位成「逃生通道」而非被替代品。
- **事件模式工具的固定开销来自「采样在库外聚类」**。库内只做一条采样查询和一条计数查询，Drain3 聚类在 MCP 层完成，结果再按比例外推；因此换来的是估计值，而不是精确计数。
- **agent 负载要单独切算力**。探索式查询的并发与总量都远超 dashboard，不隔离就会和写入、面向用户的查询抢资源。
- **配置时注意连接串里的 service ID**：它决定查询在哪个 service 上执行；要隔离就去创建子 service，再从子 service 启动 ClickStack。
- 一句话：MCP server 的价值不是「多一个能跑 SQL 的模型入口」，而是把可观测性排查的领域逻辑从每次生成中固化下来，同时保留随时退回原生 SQL 的能力。

# Open House 可观测性发布：MCP Server、AI Notebooks 与 ClickStack Cloud

> 原文标题：Open House observability announcements: MCP server, AI Notebooks, and ClickStack Cloud
> 原文链接：https://clickhouse.com/blog/observability-mcp-server-ai-notebooks
> 发布日期：2026-05-27

---

## 核心要点

- Open House 上可观测性方向一共发了三件事：**ClickStack Cloud** 进入私有预览、**AI Notebooks** 进入 beta、以及**全新的 ClickStack MCP Server**。
- ClickStack Cloud 是全托管、serverless 的可观测性平台：用户只把 OpenTelemetry 数据发到一个托管端点，不用管 collector、容量规划、扩缩容策略和 schema 调优。
- 原有的 **Managed ClickStack 正式 GA**，定位与 Cloud 相反：保留对摄取管道、算力规格、工作负载隔离、schema 设计与存储调优的直接控制权。
- AI Notebooks 把「会话式聊天」换成持久化的排查工作区：查询、图表、推理步骤、结论全程可见可编辑，并且能从任意节点分叉出并行假设。
- ClickStack MCP Server 面向「Bring your own agents」：给出语义化的排查工具而非裸 SQL，内部基准中工具调用次数少 **25%**、一致性提升 **2.5 倍**、评测分数提高近 **20%**。
- MCP 同时暴露编排类工具（建看板、持久化搜索、校验产物），让本地 agent 的排查结果能落成团队可复用的运营资产，而不是一次性聊天记录。

## 导读

这是 ClickHouse 在 Open House 大会上可观测性三条产品线的发布汇总。文章不只是罗列新功能，而是把三个发布串成一条逻辑：Cloud 降低运维负担、Notebooks 让排查过程可沉淀、MCP Server 把这套能力开放给用户自己的 agent。它回答的核心问题是：当所有可观测性平台都在加 AI 聊天框时，为什么 ClickHouse 认为「聊天」这个交互形态本身就不对。读完之后，你会清楚 ClickStack Cloud 与 Managed ClickStack 的适用边界，也会明白为什么一个「专用 MCP」比通用的 ClickHouse MCP 在排查场景里更有效。

---

Open House 把 ClickHouse 社区聚在一起三天：工作坊、技术深潜、产品发布、demo，以及关于实时数据下一步走向的交流。整个活动期间，我们很高兴见到了这么多用户、客户和可观测性社区的成员。

对于没能到现场的朋友，这里是我们于 Open House 分享的可观测性发布汇总。

我们一共发布了 ClickStack 与可观测性方向的三个重要更新：ClickStack Cloud、进入 beta 的 AI Notebooks，以及全新的 ClickStack MCP server。

## ClickStack Cloud {#clickstack-cloud}

最大的一项发布——并且它值得单独[一篇博客](https://clickhouse.com/blog/clickstack-cloud-private-preview)——是 ClickStack Cloud 以私有预览形式推出。

ClickStack Cloud 是一个全托管、serverless 的可观测性平台，构建在 ClickHouse 之上。用户不需要直接管理 collector、基础设施规格、扩缩容策略或 schema 调优，只要把 OpenTelemetry 数据发到一个托管端点，就能立刻通过 ClickStack UI 探索日志、指标和 trace。

ClickStack Cloud 的目标是减少这些运维工作，同时保留大家喜欢 ClickHouse 的那些性能特性。

更多细节，推荐阅读[这篇专门的文章](https://clickhouse.com/blog/clickstack-cloud-private-preview)。

### Managed ClickStack 正式 GA {#managed-clickstack-is-generally-available}

除了 ClickStack Cloud 进入私有预览之外，我们已有的 Managed ClickStack 方案现在正式 GA。

Managed ClickStack 面向那些希望对可观测性栈保留直接运维控制权的团队，包括摄取管道、算力规格、工作负载隔离、schema 设计和数据存储调优。用户自己管理 OpenTelemetry collector 与摄取架构，同时把 ClickHouse Cloud 作为底层的可观测性数据存储。对许多大规模部署来说，这种控制权对于优化性能、达到市场上领先的成本效率是必需的。

Managed ClickStack 与 ClickStack Cloud 面向不同的运维模型。

如上所述，ClickStack Cloud 提供的是一种全托管、serverless 的可观测性体验：团队把遥测发到托管端点，就能立刻开始探索日志、指标和 trace，无需直接管理基础设施。反过来，Managed ClickStack 面向那些希望对扩缩容策略、摄取架构和工作负载优化保留更深控制力、同时仍然跑在 ClickHouse Cloud 基础设施上的组织。两者合在一起，给团队一个选择：要么是开箱即用的可观测性体验，要么是更适合大规模运营可观测性的、可配置性更强的平台。

![](https://clickhouse.com/uploads/clickstack_cloud_may2026_image4_d8d0f91b43.png)

## AI Notebooks（Beta） {#ai-notebooks-in-beta}

我们还宣布 AI Notebooks 针对 Managed ClickStack 进入 beta。

过去一年，几乎所有可观测性平台都加了某种形式的 AI 聊天体验，但我们越来越觉得，光有聊天并不符合真实故障排查的展开方式。生产环境排障是混乱的：工程师在日志、trace、看板、部署记录和各种假设之间来回跳。他们会回头修正，会拆出并行的排查线，也会随着新信号出现而重新审视早先的判断。事故很少是单线程的对话，所以我们不希望界面上强迫它变成一条线。

![](https://clickhouse.com/uploads/clickstack_cloud_may2026_image5_4095d770f0.png)

> 排查很少是单线程的。SRE 往往需要在得出结论之前，探索多条分叉的假设。

AI Notebooks 被设计成一个持久化的排查工作区，而不是一次性的聊天会话。每一次排查都变成一段结构化的序列——prompt、查询、图表、推理步骤、结论——并在整个过程中保持可见、可编辑。

工程师可以从 notebook 的任意节点分叉，去验证替代性的猜想，而不会丢掉之前的工作和上下文。在实践中，这种工作流更像一次协作式调试。

[观看 AI Notebooks 演示视频](https://clickhouse.com/uploads/AI_Notebooks_Take3_1080p_26e5921ef2.mp4)

在构建过程中，我们对「透明」这一点也相当有主见。在生产事故里，工程师需要理解系统究竟在做什么——尤其当 AI 参与排查环路时。每一条查询、每一张图表、每一个推理步骤和中间结果都在 notebook 里可见。你可以手动改查询、插入自己的搜索，或者完全忽略建议的路径、把排查带到别处去。我们希望 AI 更像坐在工程师旁边的协作者，而不是在后台产出黑箱结论的系统。

![](https://clickhouse.com/uploads/clickstack_cloud_may2026_image6_02f1301f8d.png)

在界面之下，Notebooks 直接构建在 ClickStack 的可观测性原语和优化过的 ClickHouse 工作流之上。这套系统不是简单地把一个 LLM 挂到 SQL 控制台上。模型操作的是那些已经在驱动 ClickStack 本身的结构化排查工具，因此它能执行优化过的搜索、聚合和可视化，同时仍然把生成的查询暴露出来供检查与改写。Notebook 还可以跨团队共享，于是排查过程变成持久的协作资产，而不是事故结束后就消失的一次性聊天记录。

对已经在运行 Managed ClickStack 的用户，AI Notebooks 现在可以直接从 ClickStack UI 左侧导航栏进入。

![](https://clickhouse.com/uploads/clickstack_cloud_may2026_image7_ae16f00c1f.png)

最后，Notebook 这套体验也自然引出了我们在 Open House 的第三个可观测性发布。在 ClickStack 内部构建结构化排查工作流的过程中，我们还推出了新的 ClickStack MCP server，让外部 AI 系统与 agent 可以直接接入与 Notebooks 内部相同的那些可观测性原语。

## ClickStack MCP Server {#clickstack-mcp-server}

除了 Notebooks，我们在 Open House 也花时间讨论了一个我们认为正在发生的更大转变：AI 与可观测性工具的方向。

ClickStack 内部的 AI 辅助排查固然重要，但我们认为团队会希望在自己写的 agent 里也用上 ClickStack 内部的这些强力工具。越来越多的用户正围绕可观测性数据构建自己的 agent、prompt、工作流和自动化。有人是在 Cursor 或 Claude Code 里做，有人把 SDK 拼起来、在本地对内部系统跑 agent。很多情况下，构建这些工作流的团队已经把很强的运维经验固化在他们的排障方式里，他们希望工具能反映这一点。

我们的观点是：可观测性平台应该去用户已经在工作的地方找他们，而不是把他们塞进某一个统一的 AI 体验里。我们想按「Bring your own agents（自带 agent）」这个原则来做。

第一步，就是把驱动 ClickStack Notebooks 内部的那些排查积木暴露出来，让外部 agent 和工作流也能用。为此，我们很高兴地宣布：在开源版 ClickStack 里提供 ClickStack MCP server。

### 为什么需要一个专门的 ClickStack MCP？ {#why-a-specialized-clickstack-mcp}

现在已经有一个通用的 ClickHouse MCP server，它在宽泛的分析任务和 SQL 驱动的探索上表现不错。但在构建 AI Notebooks 的过程中，我们反复发现可观测性的工作流与通用 BI 负载表现很不一样。当模型操作的是结构化的排查工具、而不是一遍又一遍地生成裸 SQL 时，表现要好得多。

![](https://clickhouse.com/uploads/clickstack_cloud_may2026_image8_e7cbc93a2a.png)

> 基于 ClickHouse 的可观测性 AI，结合了协作式 notebook 体验与通过 ClickStack 提供的 MCP 工具、与 Claude 和 Codex 这类外部 agent 的集成，以及作为高性能分析引擎的 ClickHouse——后者支撑起全保真排查，具备亚秒级查询性能与大规模高并发。

裸 SQL 很强大，但很多可观测性排查很难用一次性查询表达。像挖掘重复出现的日志模式、对比不同时间窗口的行为、定位 trace 离群点的根因，或者沿着日志、指标和 trace 追踪一次排查，都需要多步分析和领域特定逻辑。把这些全留给模型，就意味着它每次都要从零重建所需的查询模式和分析逻辑，把上下文花在查询机制上，而不是问题本身。

ClickStack MCP server 给 agent 提供的是更高层的、可观测性语义工具。它不只暴露一个裸 SQL 接口，而是提供稳定的工具来：发现日志模式中的趋势、把属性与离群点关联起来、检查慢 trace，以及用可重复的工作流推进一次排查。底层这些工具执行的仍然是优化过的 ClickHouse 查询，但 agent 交互的是意图级别的操作，而不是每次手工拼装复杂分析。

这与 AI Notebooks 内部用的是同一套方法。模型并不是为排查的每一步手工拼出大段 SQL，而是在理解底层可观测性工作流与 ClickStack 优化的专用工具上工作。

在我们内部的基准测试中，与标准的 ClickHouse MCP 相比，用这种方式完成的排查工具调用次数少 **25%**，一致性提升 **2.5 倍**，评测分数提高近 **20%**。这在很大程度上来自给模型提供了高杠杆的语义化排查工具，而不是逼它只用裸 SQL 生成每一个工作流。

### 保留灵活性 {#retaining-flexibility}

同时，我们并不认为结构化排查工具应该完全取代直接访问 SQL。

ClickHouse 之所以在 agentic 负载和可观测性上都表现出色，原因之一就是 SQL 仍然是一门极其强大的探索语言。有时一次排查最终会走到一个点：再高层的抽象都帮不上忙了，你就是需要直接访问底层数据。结构化工具高效地覆盖了许多重复、常见的排查路径，但当工程师或 agent 需要更深地挖掘、验证不寻常的假设、或者回答系统本来没被设计来回答的问题时，SQL 仍然是那个逃生口。

在实践中，这些工作流最终会相当自然地互补：绝大多数排查用优化过的排查原语完成，需要时再下到原生查询。

### 不只是排查，还有编排 {#orchestration-not-just-investigation}

虽然有些工程师很乐意直接在终端里、或者在 Claude Code 这类 agent harness 里工作，但排查最终需要分享给别人。SRE 需要协作、保留上下文，并在得出结论后把证据呈现出来。

这就是为什么我们认为可观测性 MCP server 不该只暴露排查原语。真实的运维工作流还需要编排原语：创建看板、持久化搜索、管理告警，以及跨团队共享结论。

这对本地 agent 工作流尤其重要。如果 agent 在本地排查了一次事故，产生的证据需要被持久化到某处，以便更大范围的团队共享和复核。把聊天原始输出复制进文档、或者生成静态报告，在真实事故中很快就会失效，导致前后不一致。

为此，ClickStack MCP server 直接在 ClickStack 内部暴露了双向管理工具。agent 不仅能排查事故，还能创建看板、持久化搜索，并校验生成的产物确实包含所需的证据与可视化。

在实践中，排查会自然演化为持久的运营资产，而不是一次性的聊天记录。

### 使用 MCP {#using-the-mcp}

上手 ClickStack MCP server 很直接。想在本地试整套栈，最方便的是[使用 ClickStack all-in-one 容器](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started/oss)，它包含 ClickHouse、ClickStack UI（HyperDX）、一个 OpenTelemetry 摄取端点，以及 MCP server。

```bash
docker run --name clickstack \
  -p 8123:8123 \
  -p 8080:8080 \
  -p 4317:4317 \
  -p 4318:4318 \
  clickhouse/clickstack-all-in-one:latest \
  clickstack
```

容器跑起来后，ClickStack UI 会在 [http://localhost:8080](http://localhost:8080) 可用。创建一个用户并登录。

至于示例数据集，你可以按[这份指南](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started/remote-demo-data#connect-to-the-demo-server)里的步骤 (1) 和 (2)，把本地数据源指向我们的 demo server。

要使用 MCP server，你还需要一个 Personal API Access Key。在 ClickStack UI 里依次进入：`Team Settings` → `Integrations` → `API Keys` → `Personal API Access Key`。

![](https://clickhouse.com/uploads/clickstack_cloud_may2026_image9_be45abcb79.png)

MCP 端点在 [http://localhost:8080/api/mcp](http://localhost:8080/api/mcp)。

从这里，你可以接入任何你已经在用的、兼容 MCP 的客户端或 agent 框架。

例如，要接入 Claude Code：

```bash
claude mcp add --transport http clickstack http://localhost:8080/api/mcp \
  --header "Authorization: Bearer <your-api-key>"
```

```shell
Added HTTP MCP server clickstack with URL: http://localhost:8080/api/mcp to local config
Headers: {
  "Authorization": "Bearer <your-api-key>"
}
File modified: /Users/demo_user/.claude.json [project: /Users/demo_user]
```

接入之后，agent 就可以直接与 ClickStack 的可观测性原语交互。比如你可以问：

「帮我看看过去一小时错误率最高的服务是哪些」

![](https://clickhouse.com/uploads/clickstack_cloud_may2026_image10_ad26cd5f59.png)

在底层，MCP server 会把这些请求路由到 AI Notebooks 使用的同一批优化过的排查工具上，而不是完全依赖临时的 SQL 生成。

假设我们排查一个支付服务的延迟升高，并最终通过 Claude 判定根因是缓存淘汰问题。

![](https://clickhouse.com/uploads/clickstack_cloud_may2026_image11_d6a8f4ef67.png)

这时，我们需要一个办法把这次排查持久化并分享出去。我们可以把 Claude 的原始输出复制进文档，或者让模型生成一份静态 HTML 报告，但这两个工作流都不太自然。

下面我们用 MCP server 生成一个汇总本次排查的看板，并把结论直接持久化在 ClickStack 里，同时加一个校验步骤确认看板确实呈现了所需的证据。

![](https://clickhouse.com/uploads/clickstack_cloud_may2026_image12_68ca0875fc.png)

![](https://clickhouse.com/uploads/clickstack_cloud_may2026_image13_a6ed816b79.png)

最终得到的看板就是一个持久化的产物：它汇总了这次事故，并呈现出任何 RCA 文档都需要的证据。

> 💡 **译注**：为什么「专用 MCP」比「通用 SQL MCP」更值得做？因为 MCP 的每次工具调用都要把工具描述和返回结果塞进模型的上下文窗口，而裸 SQL 模式下模型必须自己完成「猜 schema → 拼查询 → 读结果 → 判断是否要改」的整个闭环，一次排查下来调用次数和上下文消耗都成倍增长。把「找日志模式」「关联离群属性」「看慢 trace」这些领域动作固化成工具，等于把领域知识从每次推理里挪进工具定义里——这就是文中 25% 更少调用、2.5 倍一致性的来源；一致性提升往往比速度更关键，因为它意味着同样的问法不会随机走出完全不同的排查路径。

## 结语 {#conclusion}

这些发布都指向同一个更大的方向：可观测性工具应该帮助工程师排查系统，而不是把他们锁进预设的工作流里。ClickStack Cloud 减少了大量运维负担，AI Notebooks 让排查更容易记录和分享，MCP server 让团队把这套能力接进自己的 agent 和内部工具。我们仍处在这场转变的开端，但我们预期可观测性系统会变得远比多数团队今天依赖的工具更具协作性、更可编程。

## 总结

- **Cloud 与 Managed 是两种运维模型，不是两档价格**：Cloud 让你连 collector 都不用管，Managed 让你保留摄取架构与容量策略的控制权；大规模团队为了成本效率往往反而需要后者。
- **AI Notebooks 的关键设计是「持久化 + 可编辑」**：把排查过程变成可分支、可回溯、可共享的结构化序列，直指聊天式界面无法表达并行假设的缺陷。
- **MCP 的定位是「自带 agent」**：不强制用户进入 ClickStack 的 AI 界面，而是把同一套排查原语开放给 Claude Code、Cursor 或自研 agent。
- **语义工具优先、SQL 作逃生口**：常见路径用意图级工具覆盖以省调用和上下文，罕见假设再下到原生查询——两者是互补而非替代。
- **编排工具同样重要**：只暴露排查原语会让结论停留在终端里；能建看板、持久化搜索、校验产物，排查结果才可能成为团队资产。
- **容易踩的坑**：`/api/mcp` 需要 Personal API Access Key，接入时用 `Authorization: Bearer` 头；本地试跑用 all-in-one 容器时，示例数据需要手动把数据源指向 demo server。

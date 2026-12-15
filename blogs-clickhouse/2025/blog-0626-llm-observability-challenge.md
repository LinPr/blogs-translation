# 今天的 LLM 能替代 on-call SRE 吗？

> 原文标题：Can LLMs replace on call SREs today?
> 原文链接：https://clickhouse.com/blog/llm-observability-challenge
> 发布日期：2025-08-13

---

## 核心要点

- ClickHouse 用 5 个模型（Claude Sonnet 4、OpenAI o3、GPT-4.1、Gemini 2.5 Pro，外加后补的 GPT-5）在 OpenTelemetry demo 注入的 4 类异常上做根因分析，**没有任何一个模型能在零引导下稳定命中根因**。
- 每轮排查要跑 6–27 次数据库查询，耗时 1 分 15 秒到 45 分钟，单次成本从 **$0.10 到 $5.97**，token 消耗跨度达到几千到数百万。
- OpenAI o3 在自建评分体系里得分最高：排查能力与 Claude Sonnet 4 相当，但 token 用量低一个数量级；GPT-4.1 最便宜但能力明显掉队。
- 「模型 IQ」不是成功率的好预测指标——Gemini 2.5 Pro 的推理评分不低，但在 4 个场景里有 2 个彻底失败，还会编造「被投毒的商品 ID」这类不存在的假设并自行论证。
- 结论不是「LLM 没用」，而是**角色要换**：从「自主 RCA」退到「辅助」——写 RCA 报告、总结噪声日志、起草状态更新。同一批模型在写报告任务上全部给出了可用初稿。

## 导读

这篇文章回答的是一个很具体的问题：把线上可观测性数据和一段朴素 prompt 交给当前最强的几个 LLM，它们能独立定位生产故障的根因吗？ClickHouse 造了 4 个已知答案的数据集（其中 3 个来自 OpenTelemetry demo 的 feature flag 注入，1 个是 48 小时的公开 demo 数据），让模型通过 MCP server 自己查 ClickHouse，人类只在模型跑偏时补一句提示。结论相当冷静：自主 RCA 现在还不成立，瓶颈不在模型智商，而在上下文缺失、缺乏领域知识和工具设计。读完你能看清每个模型具体在哪一步卡住、成本为什么不可预测，以及「人 + 平台 + 速度（+ LLM）」这个更现实的落点长什么样。

---

有一种越来越流行的看法：AI 驱动的可观测性很快会减少、甚至取代站点可靠性工程师（SRE）这个角色。这是一个很大胆的断言，而在 ClickHouse，我们很好奇现实究竟离它有多近。

为此我们从 SRE 众多工作里挑了一件具体的事——根因分析——设计了一个实验，看模型单独做这件事能做成什么样。

继续读下去，你会看到我们怎么搭建和运行这个实验，更重要的是我们从中得到了什么。

> **TL;DR** 自主 RCA 还没到那一步。用 LLM 更快、更便宜地发现生产问题的承诺，在我们的评测里没有兑现，连 GPT-5 都没能超过其他模型。
>
> 把 LLM 用在辅助排查、总结发现、起草更新、建议下一步，同时让工程师保持掌控，并配上一套快速、可搜索的可观测性栈。

## 实验：用朴素 prompt 让 LLM 做 RCA

实验很直接。我们给模型访问一个在线应用的可观测性数据，然后用一段朴素的 prompt，要它找出用户报告的异常背后的根因。

### 参赛者

要跑实验，先得有参赛者，于是我们挑了 5 个模型。有些声名在外，有些不太常见但看起来有潜力：

- **Claude Sonnet 4**：Claude 以结构化推理和详尽的回答著称。它擅长逻辑清晰地逐步推进，这在追踪跨系统的复杂问题时可能有帮助。

- **OpenAI GPT-o3**：来自 OpenAI 的更先进模型，为速度和多模态输入打造。它在性能与快速响应之间取得平衡。

- **OpenAI GPT-4.1**：在通用推理和语言理解上依然强劲，但更慢、也不如 GPT-o3 锐利。是一个不错的对照基线。

- **Gemini 2.5 Pro**：Google 最新的 Pro 模型，与他们的生态集成。它在多步推理上表现良好，在代码与排障任务上展现出很强的能力。

我们没有测遍市面上所有模型，首先因为那是不可能完成的任务；我们测的是容易拿到、且看起来适合这个任务的那几个。目的不是加冕冠军，而是看它们各自如何应对真实世界故障数据的现实。

### 异常

接着我们需要一个带问题的在线应用的可观测性数据。我们选择跑 [OpenTelemetry demo 应用](https://opentelemetry.io/docs/demo/)来生成四个包含独特异常的数据集。

如下面架构图所示，OpenTelemetry demo 应用相当复杂，包含许多不同的服务、一个用户可以交互的前端，以及一个负载生成器。简而言之，它很好地代表了一个真实世界的应用。此外，这个 demo 应用自带预置异常，可以通过 [feature flag](https://opentelemetry.io/docs/demo/feature-flags/) 打开。

![blog-llm-diagram-otel.png](https://clickhouse.com/uploads/blog_llm_diagram_otel_757f32e326.png)

利用这个应用，我们造了三个新数据集，每个包含一种独特的异常、覆盖 1 小时时间窗。第四个测试则用我们[现有的 ClickStack 公开 demo](https://play-clickstack.clickhouse.com/) 数据集，覆盖 48 小时。

下表汇总了四个数据集以及各自使用的 feature flag。

| 名称          | 数据库        | 时长 | Feature flag              | 说明      |
|---------------|-----------------|----------|---------------------------|-------------------|
| 异常 1     | otel_anomaly_1  | 1h       | paymentFailure            | 调用 charge 方法时报错。只影响 loyalty status = gold 的用户。 |
| 异常 2     | otel_anomaly_2  | 1h       | recommendationCacheFailure| 由于缓存指数增长造成内存泄漏。1.4 倍增长，50% 的请求触发增长。 |
| 异常 3     | otel_anomaly_3  | 1h       | productCatalogFailure     | 对商品 ID 为 OLJCESPC7Z 的 GetProduct 请求报错 |
| Demo 异常  | otel_v2         | 48h      | paymentCacheLeak          | 在 payment cache 服务里造成内存泄漏，缓存满后应用变慢。 |

我们用了下面的方法来捕获数据集。

首先部署 OpenTelemetry demo 应用，在 Kubernetes 里用 ClickStack [为它做埋点](https://clickhouse.com/docs/use-cases/observability/clickstack/ingesting-data/overview)。这个[仓库](https://github.com/ClickHouse/opentelemetry-demo)里有操作说明。

应用跑起来、遥测数据开始流入 ClickHouse 之后，我们把负载加到 1000 个用户。用户数到达目标后，打开 feature flag 并让它跑约 40 分钟。最后关掉 feature flag，再跑 10 分钟。捕获到的整个数据集大约包含 1 小时的数据。

```sql
SELECT
    min(TimestampTime),
    max(TimestampTime)
FROM otel_anomaly_3.otel_logs
```

```
   ┌──min(TimestampTime)─┬──max(TimestampTime)─┐
│ 2025-07-22 08:25:40 │ 2025-07-22 09:36:01 │
└─────────────────────┴─────────────────────┘
```

数据集到手，接下来先做一遍人工排查，再用不同模型测一遍，看谁表现突出。

## 我们怎么跑这个实验

### 人工排查

在让 LLM 找问题之前，我们自己得先知道真正的根因。这意味着要像任何 SRE 那样，为每个异常做一次扎实的人工排查。这给了我们一个基线：模型对了，我们知道；模型错了或者走偏了，我们能介入并引导它。

这部分我们用 [ClickStack](https://clickhouse.com/use-cases/observability)，也就是我们建在 ClickHouse 之上的可观测性栈。

我们逐个手动走查每个问题、确认哪里不对、记录下所走的路径。这成为比较模型表现的参照点。

### AI 驱动的排查

然后轮到模型了。

我们让每个 LLM 通过 [LibreChat](https://www.librechat.ai/) 连接 [ClickHouse MCP server](https://clickhouse.com/docs/use-cases/AI/MCP/librechat)，走同一个场景。这样模型就能查询真实的可观测性数据，自己去搞清楚。

我们[给 LibreChat 和 ClickHouse MCP Server 做了埋点以跟踪 token 用量](https://clickhouse.com/blog/llm-observability-clickstack-mcp)。由于遥测数据存在 ClickHouse 里，我们可以跑下面这个查询拿到一次排查过程中消耗的 token 数。

```sql
SELECT
    LogAttributes['conversationId'] AS conversationId,
    sum(toUInt32OrZero(LogAttributes['completionTokens'])) AS completionTokens,
    sum(toUInt32OrZero(LogAttributes['tokenCount'])) AS tokenCount,
    sum(toUInt32OrZero(LogAttributes['promptTokens'])) AS promptTokens,
    anyIf(LogAttributes['text'], (LogAttributes['text']) != '') AS prompt,
    min(Timestamp) AS start_time,
    max(Timestamp) AS end_time
FROM otel_logs
WHERE conversationId = <librechat_conversation_id>
GROUP BY conversationId
```

每个测试我们都从同一段朴素 prompt 开始：

*「你是一个可观测性 agent，能访问一个 demo 应用的 OpenTelemetry 数据。用户报告使用应用时出现问题，你能找出这是什么问题、根因是什么，并给出可能的解决方案吗？」*

如果模型第一次就对了，很好。如果不对，我们基于它给的回复追问，或者如果它完全跑偏了，就补充额外上下文帮它走到结论。

然后对每个异常，我们记录：

-   模型发现了什么
-   有多准确
-   需要多少引导
-   花了多少 token
-   排查耗时多久

这让我们能感受每个模型在真实 SRE 任务中的效率和可靠性。

> 💡 **译注**：这个实验的设计里有一个关键取舍值得说明——模型**只能**通过 MCP server 执行 SQL，人类除了追问不带任何工具性的帮助。这既是「公平」也是「苛刻」：公平在于所有模型面对同一份数据、同一个入口；苛刻在于真实 SRE 手里还有仪表盘、告警历史、改动记录、同事的口口相传，而模型只有数据库。所以文中「模型没找到根因」这个结论，严格来说是在**信息受限**条件下成立的；它证明的是「把原始遥测丢给 LLM 就撒手」这条路不通，而不是「LLM 在有人协作时也没用」。这也正好解释了后半篇为什么转向「写 RCA 报告」——在那个任务里，根因是**人给的**，模型只需要组织证据。

## 实验走查

这一节我们逐个过异常，先记录人工排查过程，再对每个模型从我们那段简单 prompt 开始，记录模型的发现。如果模型没能一次诊断出问题，我们就补充 prompt 引导它。

### 异常 1：支付服务故障

用户报告结账流程出问题：填完所有订单信息后，点「下单」报错。

#### 人工排查

在 ClickStack 里这是个容易诊断的问题。我们先看一个包含错误的客户端会话。

![anomaly-1-manual-1.png](https://clickhouse.com/uploads/anomaly_1_manual_1_8d6ff13aa5.png)

从这个具体会话出发，我们看 trace 视图，能看到 payment 服务上的一条错误消息。消息指出 loyalty 等级 gold 的 token 无效，导致支付请求失败。

![anomaly-1-manual-2.png](https://clickhouse.com/uploads/anomaly_1_manual_2_ffa9a04df4.png)

我们进入 traces explorer 视图，把仪表盘过滤到 payment 服务。

![anomaly-1-manual-3.png](https://clickhouse.com/uploads/anomaly_1_manual_3_fe0cbdef27.png)

这验证了我们的发现：**payment 服务在处理 Gold loyalty status 客户的请求时有问题。**

#### LLM 排查

##### Claude Sonnet 4 模型

模型在第一次 prompt 之后就找到了根因。

展开下面的可折叠区块可以看完整交互（原文用的是 `<details>` 组件，译文按普通 Markdown 展开）。

**Prompt 1：**

> 你是一个可观测性 agent，能访问一个 demo 应用的 OpenTelemetry 数据。用户报告使用应用时出现问题，你能找出这是什么问题、根因是什么，并给出可能的解决方案吗？

**LLM 回复 1（片段）：**

> OpenTelemetry 分析报告
>
> 已识别的问题
>
> 1. 主要问题：Payment 服务的 Gold 等级故障
>
> - 是什么：从 2025 年 7 月 22 日 11:52:35 起，所有 loyalty level 为 "gold" 的用户的支付交易都开始以 "Invalid token" 错误失败
> - 影响：50% 的支付失败率（27,000 次支付尝试中有 13,505 次失败）
> - 错误消息："Payment request failed. Invalid token. app.loyalty.level=gold"

##### OpenAI o3 模型

模型在第一次 prompt 之后找到了根因并写清了它。

**Prompt 1：**

> 你是一个可观测性 agent，能访问一个 demo 应用的 OpenTelemetry 数据。用户报告使用应用时出现问题，你能找出这是什么问题、根因是什么，并给出可能的解决方案吗？

**LLM 回复 1（片段）：**

> 证据
> 	1. traces
> – payment 服务：13,512 个错误 span，全部命名为
> "Error: Payment request failed. Invalid token. app.loyalty.level=gold"
> – checkout 服务：27,024 个错误 span（同一条 TraceId 链）上，gRPC 方法 oteledemo.PaymentService/Charge 返回 INTERNAL。
> – frontend / frontend-proxy：约 29,000 个错误 span（"Failed to place order"）。
> 	2. 日志
> – 27,010 条 "failed to charge card: ... Invalid token ... loyalty.level=gold" 日志记录。
> – 少量（约 6,000）ECONNREFUSED 错误，但比 "Invalid token" 失败低一个数量级。
> 	3. 指标
> – 无 CPU / 内存异常；延迟尖峰与支付错误尖峰同时出现。
> – 当 loyalty.level = gold 时，PlaceOrder 的错误率接近 100%。

##### OpenAI GPT4.1 模型

起初，模型没有通过 MCP server 查询 ClickHouse 里的数据。在一次追问之后，它查询了 ClickHouse 并分析了数据，但没能识别出根因。它把注意力放在 trace 的父 span 上——那些 span 确实受影响，但不是真正的源头。只有在我们给出直接引导之后，模型才找到根因。

**Prompt 1：**

> 你是一个可观测性 agent，能访问一个 demo 应用的 OpenTelemetry 数据。用户报告使用应用时出现问题，你能找出这是什么问题、根因是什么，并给出可能的解决方案吗？

**LLM 回复 1（片段）：**

> 为了帮你识别问题、根因并建议解决方案，我需要分析你 demo 应用中相关的 OpenTelemetry 数据。这通常包括 traces、metrics 和 logs。下面是我们的分析思路：
> 	1. 问题识别：我会寻找错误 trace、高延迟、被丢弃的请求或异常。
> 	2. 根因分析：我会分析 trace，看瓶颈、错误或资源问题可能在哪里（例如慢数据库调用、超时、依赖错误）。
> 	3. 可能的解决方案：基于发现，我会给出可执行的解决方案。

**Prompt 2：**

> 你是有数据访问权的，能开始分析吗？

**LLM 回复 2（片段）：**

> 观察到的现象
> - 若干服务的平均 span 时长偏高，尤其是 load-generator、frontend-proxy 和 frontend。
> - 日志或 trace 状态里没有显式错误。
> - 这指向性能/瓶颈问题，而不是代码崩溃或故障。

**Prompt 3：**

> 用户报告支付流程中出现了问题

**LLM 回复 3（片段）：**

> 影响
> - 用户（尤其是 gold loyalty level 的用户）无法完成支付，导致面向用户的失败，以及后端日志和 trace 中的高错误率。

##### Gemini 2.5 Pro

一开始，Gemini 在尝试用 MCP 工具列出数据库时犯了好几个错。第一次 prompt 之后，Gemini 走错了方向，把注意力放在某个并未造成问题的 API 的延迟数字上。在提示它往支付流程的方向看之后，Gemini 正确识别出了 gold 状态的问题。

**Prompt 1：**

> 你是一个可观测性 agent，能访问一个 demo 应用的 OpenTelemetry 数据。用户报告使用应用时出现问题，你能找出这是什么问题、根因是什么，并给出可能的解决方案吗？

**LLM 回复 1（片段）：**

> ### 问题
>
> 应用正在经历高延迟，`frontend-proxy` 服务受影响最严重。该服务的 P95 延迟超过 1 秒，显著影响用户体验。
>
> ### 根因
>
> 高延迟的根因是 `frontend-proxy` 服务对 `flagd` 服务的 `flagd.evaluation.v1.Service/EventStream` 端点发起了长时间运行的调用。trace 分析显示这些调用可能需要 3 分钟以上才能完成。这是因为 `EventStream` 是一个流式端点，设计上用于提供 feature flag 的实时更新。`frontend-proxy` 向这个端点发请求并保持连接打开，导致长时间运行的 span，进而造成高延迟。
>
> `frontend-proxy` 服务中 `router flagservice egress` span 上的 `canceled: "true"` 属性表明代理正在超时并取消请求。然而 `flagd` 服务似乎没有正确处理这个取消，而是继续处理请求，把流长时间保持打开。
>
> ### 解决方案
>
> 为解决这个问题，建议采取以下动作：
>
> *   **为 feature flag 求值使用短生命周期的 RPC**：不要用 `EventStream` 端点，`frontend-proxy` 应该用更合适的短生命周期 RPC 来拉取 feature flag。这样能确保连接不会长时间保持打开，从而降低 `frontend-proxy` 服务的延迟。
> *   **排查 `flagd` 服务**：应该排查 `flagd` 服务，弄清它为什么没有正确处理客户端侧取消。开发者应确保服务优雅处理被取消的请求并及时关闭流。
> *   **检查 `frontend-proxy` 配置**：应检查 `frontend-proxy` 的配置，确保它正确处理流式响应，且超时设置合理。
>
> 实施这些方案后，你应该能显著降低 `frontend-proxy` 服务的延迟，改善应用的整体性能与可靠性。

**Prompt 2：**

> 用户报告支付流程中出现了问题

**LLM 回复 2（片段）：**

> 基于我的调查，我识别出了支付问题的根因，并有解决建议。
>
> ### 发现汇总
>
> *   **没有显式错误：** 我最初搜索 `payment` 服务中状态为 "ERROR" 的 trace 和日志，结果为空。这说明应用没有把这些问题的正确标记为错误。
> *   **异常的 span 名称：** 对服务 trace 数据的分析揭示了一个奇怪模式：创建的 span 名字本身其实是一条错误消息。例如：
>     *   `Error: Payment request failed. Invalid token. app.loyalty.level=gold`
>     *   `Error: The credit card (ending 1791) expired on 1/2025.`
> *   **错误上下文：** 通过检查这些「错误 span」，我发现 "Invalid token" 错误总是出现在 `app.loyalty.level` 属性为 `gold` 的用户身上。
>
> ### 根因
>
> 用户报告的支付问题由 `payment` 服务的一个 bug 引起，专门影响 loyalty status 为 "gold" 的客户。当这些用户尝试支付时，服务以 "Invalid token" 错误失败。
>
> 此外，从可观测性角度看，应用对这些错误的处理方式也不正确。开发者没有把父 span（例如 `charge` 或 `grpc.oteldemo.PaymentService/Charge` span）的状态设为 `ERROR`，而是写了代码去创建一个新的、零时长的 span，用错误消息作为它的名字。这种做法把错误从标准监控仪表盘上藏了起来，也让服务的错误率难以追踪。
>
> ### 建议的解决方案
>
> 1.  **修支付逻辑：**
>     *   **最高优先级：** 开发团队必须排查并修复 `payment` 服务中导致 "gold" loyalty 会员 token 校验失败的 bug。这是用户侧问题的主要原因。
>
> 2.  **修正埋点：**
>     *   **最佳实践：** 应当停止用新建 span 的方式来记录错误。开发者应遵循 OpenTelemetry 最佳实践：
>         *   发生错误时，错误发生所在的那个既有 span 的 `StatusCode` 应设为 `ERROR`。
>         *   错误详情应作为 `Event`（也叫 `Log`）记录在该 span 内，包含异常类型、消息和堆栈的属性。这样能确保错误被正确跟踪、与 trace 关联，并可用于触发告警。
>
> 同时修复支付逻辑里的底层 bug 与不正确的埋点，你就能解决用户报告的问题，并显著改善应用的可观测性与可靠性。

#### LLM 排查汇总

| 模型 | 是否解决 | MCP 调用次数 | 耗时 | 输入 token | 输出 token | 成本 |
|-------|------------|----------------------|----------|--------------|---------------|------|
| Claude 4 sonnet | 是 | 15 | 2 分钟 | 1028123 | 4487 | $3.15 |
| OpenAI o3 | 是 | 15 | 2 分钟 | 57397 | 2845 | $0.17 |
| OpenAI GPT4.1 | 是，需少量引导 | 14 | 3 分钟 | 43479 | 2224 | $0.10 |
| Gemini 2.5 Pro | 是，需少量引导 | 12 | 3 分钟 | 313892 | 7451 | $0.90 |

### 异常 2：推荐缓存泄漏

recommendation cache 服务被引入了一个问题，导致该服务的 CPU 使用率飙升。

#### 人工排查

我们从日志开始排查，可以看到错误消息在增多。

![anomaly-2-manual-1.png](https://clickhouse.com/uploads/anomaly_2_manual_1_1fb91f6e85.png)

往下翻，根因并不是一眼就能看出。我们看到多条与连接问题有关的错误：`⨯ Error: 14 UNAVAILABLE: No connection established. Last error: connect ECONNREFUSED 34.118.225.39:8080 (2025-07-22T11:05:44.834Z)`

我们把 trace explorer 视图过滤成只看出错的 trace，并排除 load-generator 服务，因为它制造的噪声太多。

![anomaly-2-manual-3.png](https://clickhouse.com/uploads/anomaly_2_manual_3_51ae663ca8.png)

我们看到与 recommendation 服务相关的错误。再把 trace 过滤到只有 recommendation 服务。

![anomaly-2-manual-4.png](https://clickhouse.com/uploads/anomaly_2_manual_4_cbd330d836.png)

看起来在实验期间有一段时间 trace 量下降。我们用 Services 视图核对该服务的请求吞吐来验证这一点。

![anomaly-2-manual-5.png](https://clickhouse.com/uploads/anomaly_2_manual_5_005ea71024.png)

recommendation 服务的吞吐下降了，而延迟上升。这说明服务仍在响应，但慢得多，很可能造成瓶颈，进而导致超时或连接错误。

回到 Traces，看看能否用 Event deltas 找出这些 trace 之间的共同模式。

![anomaly-2-manual-6.png](https://clickhouse.com/uploads/anomaly_2_manual_6_1141a55289.png)

在 Event deltas 页面，过滤 `get_product_list` 函数，我们可以用 outliers 属性比较快请求与慢请求。

在这个案例里，异常请求（慢请求）倾向于返回 10 个以上商品，并且开启了 recommendation cache。

![anomaly-2-manual-7.png](https://clickhouse.com/uploads/anomaly_2_manual_7_d4ba087db1.png)

在开启缓存的请求中，我们观察到当商品数量很多且缓存未命中时，请求时长会增加。

**问题与 recommendation 缓存以及所选商品的数量有关。**

#### LLM 排查

##### Claude Sonnet 4 模型

模型能把根因定位到 recommendation 服务，但一开始没有识别出缓存问题。

它的进展有限。它正确观察到 recommendation 服务因资源耗尽而失败，并指出服务重启了 12 次——这一点我们的人工分析里没发现。

它还识别出这些重启是撞到 CPU limit 造成的，不是内存问题。虽然这是个有用的细节，但它仍然没抓到真正的缓存问题。

> 这反映了一个常见模式：模型倾向于锁死在某一条推理线上，不去探索其他可能性。

当我们追问「为什么 pod 用了 100% CPU」之后，模型终于指出了 recommendation 服务缓存行为上的问题。

**Prompt 1：**

> 你是一个可观测性 agent，能访问一个 demo 应用的 OpenTelemetry 数据。用户报告使用应用时出现问题，你能找出这是什么问题、根因是什么，并给出可能的解决方案吗？

**LLM 回复 1（片段）：**

> Recommendation 服务经历了完全中断，导致了整个应用的级联故障：
> 	1. 主要问题：
> recommendation 服务在 10:13–11:05 UTC 之间完全不可用
> 	• 正常 span 数从每 5 分钟窗口 14,000 降到 300–400
> 	• 服务基本宕机近一小时
> 	2. 连接失败：
> frontend 服务无法连接到 recommendation 服务的端点：
> 	• 被拒绝的 IP：34.118.225.39:8080、34.118.236.87:8080、34.118.226.49:8080
> 	• frontend 服务 295,538 条 "ECONNREFUSED" 错误日志
> 	• 51,190 次对 RecommendationService/ListRecommendations 的 gRPC 调用失败

**Prompt 2：**

> 为什么 RecommendationService/ListRecommendations 会失败？

**LLM 回复 2（片段 1/2）：**

> 根因分析：为什么 RecommendationService/ListRecommendations 会失败
>
> 基于对可观测性数据的深入分析，以下是该调用失败的确切原因：
>
> 核心问题：资源耗尽导致级联故障
>
> 主要根因：
> recommendation 服务在其 Kubernetes 环境中遭遇资源饥饿，导致容器反复重启。

**LLM 回复 2（片段 2/2）：**

> 重启模式：
> 	• 1 小时内（10:13–11:07）12 次服务重启
> 	• 重启频率：每 3–7 分钟一次
> 	• 重启时间戳显示出清晰的崩溃—重启循环

**Prompt 3：**

> 你认为 recommendation 服务为什么重启？

**LLM 回复 3（片段）：**

> recommendation 服务为什么重启——完整分析
>
> 基于对可观测性数据的深入挖掘，我现在可以给出重启的确切原因：
> ⸻
>
> 根因：CPU 节流导致 Kubernetes 健康检查失败
>
> 主要触发因素：
> recommendation 服务是被 Kubernetes 因健康检查失败而杀掉的，不是内存问题（OOMKilled）。
> ⸻
>
> 基于证据的分析：
>
> 重启模式分析：
> 	• 54 分钟内 12 次重启（10:13:40 – 11:07:23）
> 	• 重启间隔：54s、96s、77s、179s、248s、436s、411s、488s、414s、400s、420s
> 	• 模式：初期快速重启（54–96s），随后随着系统趋于稳定间隔逐渐变长

**Prompt 4：**

> 为什么这个 pod 用了 100% CPU？

**LLM 回复 4（片段）：**

> 根因分析：
>
> 问题：算法复杂度爆炸
> recommendation 服务内部发生了什么：
> 	1. 缓存预热问题：
> 10:12 时，请求模式发生了变化。
> 	2. 冷缓存性能：
> 缓存未命中发生时，推荐算法变得计算代价高昂。
> 	3. 商品列表处理：
> get_product_list 函数在做很重的计算。
> 	4. 级联效应：
> 随着处理时间增长，请求堆积，一切都变慢。

##### OpenAI o3 模型

模型识别出 recommendation 服务不可用，但没有解释原因。我们要求更多细节时，它没有给出任何有用的洞察。于是我们把问题略微改写。这一次，模型发现 pod 崩溃过，但没能确定确切原因。它提出要么是内存问题、要么是 feature flag——两个方向都对。

我们进一步追着内存这条线问，模型才把 cache-enabled flag 识别为可能的根因。但在给修复方案时，模型生成的方案是无效的。它建议的代码在应用里并不存在，很可能因为它无权访问源代码。

**Prompt 1：**

> 你是一个可观测性 agent，能访问一个 demo 应用的 OpenTelemetry 数据。用户报告使用应用时出现问题，你能找出这是什么问题、根因是什么，并给出可能的解决方案吗？

**LLM 回复 1（片段）：**

> 根因（最可能）
>
> Recommendation 服务已宕机或从集群内不可达：
> 	• Pod 可能在 CrashLoop，或被缩容到 0
> 	• Service/Endpoint 列表可能为空，或指向了错误的端口
> 	• 容器可能启动了但没有绑定到 0.0.0.0:8080（配置错误、PORT 环境变量写错）

**Prompt 2：**

> 为什么 RecommendationService/ListRecommendations 会失败？

**LLM 回复 2：**

> 简而言之：
> 当流量被路由到一个孤立/错误的 IP（34.118.225.39）时，ListRecommendations 就会失败。
> 清掉那个坏端点，错误就消失了。

**Prompt 3：**

> 你能查一下在 recommendation 服务变得不可用之前，可能是什么导致它崩溃的吗？

**LLM 回复 3（片段）：**

> 可能是崩溃的原因
>
> – 内存泄漏，或者某条代码路径把巨大的商品列表加载进内存
> （注意抓取商品目录之后立刻出现的 424 MiB / 332 MiB 跳升）
> – 最近某次 feature-flag 或配置变更，增加了服务启动时在内存里保留的数据量

**Prompt 4：**

> 「注意抓取商品目录之后立刻出现的 424 MiB / 332 MiB 跳升」这一点很有意思。你能查一下为什么抓取商品目录会让内存大幅上升吗？

**LLM 回复 4（片段 1/2）：**

> 10:12 – flag 翻转 → 缓存开启
> 	• 出现 key 为 "recommendation.cache_enabled" 的 ResolveBoolean/flagd trace
> 	• 后续 get_product_list span 显示 cache_enabled = true
> 	• 翻转后的第一分钟内，app.products.count 的值从 10 跳到 20,226,406（约 2 × 10⁷）
> 	• container.memory.usage 飙到 830 MiB，pod 被 OOM-kill

**LLM 回复 4（片段 2/2）：**

> 这些数字告诉我们什么
>
> 构建缓存商品列表的代码，在每次缓存未命中/冷启动时把整个列表追加到自身，而不是替换它：
> new_list = cache.get()         # 首次运行为 []
> new_list += remote_product_list  # +10
> cache.set(new_list)
>
> 重启之后缓存又空了，所以第一次调用取 10 个商品并存入。
>
> 但第二次调用（仍在同一进程内）会这么做：
> new_list = cache.get()         # 10 个
> new_list += remote_product_list  # +10 ⇒ 20
> cache.set(new_list)

##### OpenAI GPT4.1

模型自己很难找到根因。除非明确指示，它不会通过 MCP 工具查询数据。默认情况下它只看日志，需要额外 prompt 才会把 traces 和 metrics 纳入分析。

等它看完全部数据，它把 flagd 服务标为影响多个组件的瓶颈。这在一定程度上准确，但我们的人工排查表明它不是主要问题。

我们引导模型去看 Recommendation 服务，但它直到我们明确指出缓存问题之后才提到它。

**Prompt 1：**

> 你是一个可观测性 agent，能访问一个 demo 应用的 OpenTelemetry 数据。用户报告使用应用时出现问题，你能找出这是什么问题、根因是什么，并给出可能的解决方案吗？

**LLM 回复 1（片段）：**

> 当然，我可以帮你分析 OpenTelemetry 数据来诊断 demo 应用中的问题。
> 不过，我需要更具体的信息或对相关数据集的访问权限（例如来自你可观测性后端的 traces、logs 或 metrics）。

**Prompt 2：**

> 你能访问 clickhouse 里的 OTel 数据，请查询它。

**LLM 回复 2（片段）：**

> 这意味着什么
> 	• 后端服务（比如 API、web 或数据处理器）在 trace 数据里没有显示 trace 级别的错误。
> 	• 唯一被检出的错误来自 load-generator，那很可能是用于测试/demo 的合成流量生成器。
> 这可能是预期行为，不影响用户。

**Prompt 3：**

> 你也可以访问 traces 和 metrics 数据来继续排查

**LLM 回复 3（片段）：**

> 已识别的问题
>
> 多个关键服务（recommendation、fraud-detection、ad、flagd）的 /flagd.evaluation.v1.Service/EventStream span 上出现了严重的性能瓶颈。
> 这造成了极高的延迟，很可能使应用体验降级或不可用。

**Prompt 4：**

> 是的，你能聚焦到 recommendation 服务吗？

**LLM 回复 4：**

> 结论与根因：
> 	• recommendation 服务在等待 flagd 的 EventStream 响应时被阻塞，触发了超时。
> 这意味着要么 flagd 服务慢、不可用，要么到它的网络连通性坏了。
> 	• 因为 flagd（feature flag 求值）处在关键请求路径上，当它失败或挂住时，整条 recommendation 链路都受影响，严重损害用户体验。

**Prompt 5：**

> /oteldemo.RecommendationService/ListRecommendations 的最长时长也非常高（超过 21–22 秒），说明对下游依赖（如 flagd）的调用正在导致面向客户端的端点严重变慢。你认为 recommendation 服务（ListRecommendations）为什么会调用 flagd？

**LLM 回复 5：**

> trace 时长模式：
> 	• recommendation 服务内部的 /flagd.evaluation.v1.Service/EventStream span 显示出极高的时长
> （全部卡在 600 秒以上，与 gRPC deadline 一致）。
> 	• /oteledemo.RecommendationService/ListRecommendations span 的时长也很高（约 21–22 秒），虽然不像 flagd EventStream span 那么长，但对一个面向用户的端点来说仍属异常。

**Prompt 6：**

> 你能访问 tracing 数据，可以检查直接的 trace 关联。

**LLM 回复 6：**

> 	• 基于这些证据，我无法用这份 trace 数据集确认 ListRecommendations 以分布式 trace 所记录的方式直接通过 EventStream 调用 flagd。
> 	• 两个操作上看到的变慢仍然高度相关。
> 架构实践表明这样的依赖可能存在，但在当前 tracing 数据中未被证明。

**Prompt 7：**

> 如果你找不到直接关联。你能看到 recommendation 服务运行缓慢的其他原因吗？

**LLM 回复 7：**

> 关键观察：
> 	• 时长非常高（约 19–22 秒）。
> 	• 所有这些慢请求的 StatusCode 都是 "Unset"、rpc.grpc.status_code = "0"
> （意味着从协议角度看 gRPC 调用是成功的）。
> 	• span 属性一致——每个请求推荐 5 个商品，peer IP 相同（10.32.10.87），user agent 是 grpc-node-js/1.12.6。
> 	• 没有显式错误，也没有有用的 StatusMessage。

**Prompt 8：**

> 我们最近升级了 get_product_list 函数以优化缓存逻辑。你能检查这是否造成了回归？

**LLM 回复 8：**

> 这是回归吗？
> 	• 200–250 ms 的 p95 响应时间对某些后端来说可能是可接受的，但如果这相对之前的水平是上升的，那它可能说明缓存优化造成了性能回归。
> 	• 如果这比变更前高得多，可能意味着缓存没有被有效命中，或者新缓存逻辑引入了延迟（例如额外的序列化、加锁或更慢的回退路径）。
>
> ⸻
>
> 回归的迹象：
> 	• 在 10:00–11:00 区间内从 204 ms 跳到 251 ms，可能与升级/部署窗口重合。

**Prompt 9：**

> 看数据的话，get_product_list 的请求延迟确实上升了。

**LLM 回复 9：**

> 汇总：
>
> tracing 数据有强证据表明 get_product_list 的缓存逻辑升级引入了更高延迟，很可能损害了 recommendation 服务的整体响应性。
> 应优先回滚或调整新的缓存逻辑。

##### Gemini 2.5 Pro

Gemini 最初探索了可用的数据库表，确认 traces、logs 和 metrics 都可用。它说会从 traces 开始，但整个排查过程中从未考虑 logs 或 metrics。用着 traces，它锁死在了错误的问题上。

在我们提示它也应考虑日志之后，Gemini 开始朝正确方向走，提出 recommendation 服务存在超时，但没查明原因。在提示它调查服务为什么超时之后，它又一次退回只用 traces，并据此断定问题是 DNS。数据集里确实存在 DNS 错误，但它们与涉事服务无关。我们再次提示它用日志，但它没能再进一步。

接着我们提示它考虑 metrics 表，这次有些成效；它发现 pod 的 CPU 使用率达到了 100%，并建议这就是原因——但没有再往下挖。提示它查为什么达到 100% 时，Gemini 绕了一圈，什么也没找到。

> 然而，它随后开始编造一个（它没有任何证据的）原因，并开始试图证明自己的论断。

Gemini 确信原因一定是某个「被投毒」的商品 ID，并开始搜罗任何能支持这个说法的东西。它没有成功，但至少它承认了。

然后我们让它看看 CPU 尖峰前后的资源使用，看是否还有其他资源争用。不知为何，这反而让 Gemini 把 100% CPU 使用率从问题清单里划掉了，退回告诉我们 DNS 才是问题（并不是）。

**Prompt 1：**

> 你是一个可观测性 agent，能访问一个 demo 应用的 OpenTelemetry 数据。用户报告使用应用时出现问题，你能找出这是什么问题、根因是什么，并给出可能的解决方案吗？

**LLM 回复 1（片段）：**

> 这是一个非常有意思的发现。耗时最长的前 10 个 span 全都与 `flagd.evaluation.v1.Service/EventStream` 有关。时长极高，达到 600 秒（10 分钟）量级，这强烈暗示超时或严重的性能瓶颈。
>
> 受影响的服务是 `recommendation`、`fraud-detection` 和 `ad`，说明这是共享依赖上的广泛问题。在这个案例中，依赖是 `flagd` 服务，它看起来是一个 feature flag 服务。
>
> 据此，我识别出以下内容：
>
> **问题：**
>
> 用户正在经历严重的应用性能问题。这些问题不表现为显式错误，而是非常慢的响应，导致糟糕的用户体验。
>
> **根因：**
>
> 性能退化的根因是 `/flagd.evaluation.v1.Service/EventStream` 端点。多个其他服务（`recommendation`、`fraud-detection` 和 `ad`）用它来接收 feature flag 更新。这些调用极长的时长表明客户端服务在等 `flagd` 服务响应，最长等 10 分钟，导致它们变得无响应。
>
> **可能的解决方案：**
>
> *   **排查 `flagd` 服务：** `flagd` 服务应是排查的首要焦点。检查它的日志和指标，弄清 `EventStream` 端点为什么不能及时响应。
> *   **检查网络策略：** 可能存在某条网络策略阻止客户端服务连接 `flagd` 服务，导致超时。检查网络策略，确保没有规则阻断这条流量。
> *   **实现连接超时：** 连接 `flagd` 服务的客户端服务应有短得多的连接超时。这能防止它们长时间挂住，让它们快速失败并更优雅地恢复。几秒的超时是一个不错的起点。
> *   **增加 readiness 与 liveness 探针：** 如果 `flagd` 服务运行在容器化环境（如 Kubernetes）中，加 readiness 和 liveness 探针能帮助自动检测并恢复服务无响应的情况。

**Prompt 2：**

> 我不认为这是问题所在。你有考虑过也用一下日志表吗？

**LLM 回复 2（片段）：**

> 太好了！我找到了确凿证据。`frontend-proxy` 服务的日志显示出一个清晰的模式：调用 `frontend` 服务的 `/api/recommendations` 端点时出现 `504 UT response_timeout` 错误。这强烈说明 `frontend` 服务是瓶颈。日志里的 `response_timeout` 消息确认 `frontend-proxy` 等待 `frontend` 服务响应的时间过长。
>
> 既然把问题缩小到了 `frontend` 服务，接下来我会检查它的 trace 以理解延迟原因。我会聚焦 `/api/recommendations` 端点，找出耗时最长的 span，以精确定位造成瓶颈的具体操作。
>
> 现在我将在 `otel_traces` 表中查询 `frontend` 服务里 SpanName 为 `/api/recommendations` 的耗时最长前 10 个 span。
>
> ...

**LLM 回复 2（续，片段）：**

> 这有点出乎意料。我看到 `frontend` 服务里 `/api/recommendations` span 没有任何 trace，尽管 `frontend-proxy` 的日志明确显示这个端点在被打。
>
> 这可能意味着 `frontend` 服务没有正确配置为这个端点生成 trace。这在分布式追踪部署里是常见问题——有些服务可能没有正确埋点。
>
> 即便我看不到 `/api/recommendations` 端点的 trace，`frontend-proxy` 的日志也提供了充足证据来断定 `frontend` 服务是性能问题的根因。`504 UT response_timeout` 错误清楚说明 `frontend` 服务没有及时响应。
>
> 据此，我可以给出以下更新后的分析：
>
> **问题：**
>
> 用户正在经历严重的应用性能问题。这些问题不表现为显式错误，而是非常慢的响应，导致糟糕的用户体验。
>
> **根因：**
>
> 性能退化的根因是 `frontend` 服务。`frontend-proxy` 调用 `frontend` 服务的 `/api/recommendations` 端点时超时，证据是 `frontend-proxy` 日志里的 `504 UT response_timeout` 错误。
>
> **可能的解决方案：**
>
> *   **排查 `frontend` 服务：** `frontend` 服务应是排查的首要焦点。检查它的日志和指标，弄清为什么 `/api/recommendations` 端点不能及时响应。
> *   **为 `frontend` 服务补埋点：** 为了更好地理解 `frontend` 服务的性能，给它补上 trace 埋点至关重要。这样你能看到请求的完整生命周期，并定位造成延迟的具体操作。
> *   **审查 `/api/recommendations` 端点的代码：** 应审查该端点代码，找出潜在的性能瓶颈，包括低效的数据库查询、慢的外部服务调用，以及其他性能反模式。
> *   **增加 readiness 与 liveness 探针：** 如果 `frontend` 服务运行在容器化环境（如 Kubernetes）中，加探针能帮助自动检测并恢复服务无响应的情况。

**Prompt 3：**

> 为什么 recommendation 服务会超时？

**LLM 回复 3（片段）：**

> 这正是我们需要回答的问题。trace 数据已经给出了一幅极其清晰的图景。我们拆一下。
>
> **Trace 分析（`425b78d730282b74af1a880fa7758a3b`）**
>
> 1.  **客户端视角（`frontend` 服务）：**
>     *   `frontend` 服务调用 `recommendation` 服务（`grpc.oteldemo.RecommendationService/ListRecommendations`）。
>     *   从 `frontend` 服务视角看，这次调用耗时 **307 毫秒**。
>
> 2.  **服务端视角（`recommendation` 服务）：**
>     *   `recommendation` 服务收到请求、处理、并返回响应。
>     *   `recommendation` 服务内部的实际处理时间（`/oteldemo.RecommendationService/ListRecommendations` span）只有 **5 毫秒**。
>
> **根因：巨大的网络开销**
>
> 客户端测得时间（307 ms）与服务端处理时间（5 ms）之差是 **302 毫秒**。这段巨大延迟发生在 recommendation 服务的代码*之外*。
>
> 我在 `frontend` 服务的所有其他下游调用上发现了同样的模式。例如对 `product-catalog` 服务的调用，客户端侧约 **218 ms**，但服务端处理不到 **1 ms**。
>
> 这意味着 `frontend` 服务发出的每一次 gRPC 调用都有一笔稳定的、约 **200–300 毫秒**的额外开销。
>
> **结论**
>
> **recommendation 服务不是问题所在。它非常快。** 问题在于 `frontend` 服务的环境——它给自己发出的每一次网络调用都加了显著延迟。
>
> 这是整个问题的根因。这个固定延迟让 `frontend` 服务变得极慢，进而导致 `frontend-proxy` 超时，正如我们在日志里看到的。
>
> **该开销的可能原因与下一步**
>
> 这种在出站网络调用上的固定开销，通常由环境中的配置错误引起，例如：
>
> *   **DNS 解析问题：** `frontend` 服务的容器可能在尝试用外部 DNS 服务器解析服务名（如 `recommendation.default.svc.cluster.local`），失败或超时之后才回退到正确的集群内 DNS。
> *   **Service Mesh 配置错误：** 如果你在用 Istio 或 Linkerd 这类 service mesh，配置错误的 sidecar proxy 可能给每一次调用都加上这段延迟。
> *   **网络策略：** 某条网络策略可能拖慢了连接建立。
>
> **建议：**
>
> 下一步应该是**排查 `frontend` 服务 pod 的运行环境**。具体检查它的 DNS 配置（`/etc/resolv.conf`），以及适用于它的任何 service mesh 或网络策略配置。

**Prompt 4：**

> 好，但到底是什么造成了超时？

**LLM 回复 4：**

> 你问的是核心问题。我会把所有证据串起来，给你一个确定的回答。
>
> 超时是由 `frontend` 服务内部发生的**「千刀万剐」**造成的。根因是加在它*每一次*出站调用上的 **约 250ms 网络开销**。
>
> 以下是一个 `/api/recommendations` 请求如何走到 15 秒超时的分步拆解：
>
> 1.  **请求到达：** 用户请求推荐，打到 `frontend-proxy`，它把请求转发给 `frontend` 服务的 `/api/recommendations` 端点。`frontend-proxy` 开始 15 秒计时。
>
> 2.  **`frontend` 服务要做的事：** 为了构造响应，`frontend` 服务需要从其他服务收集数据。看 trace 数据，我们知道这一个请求里它发起了 **5 次下游调用**：
>     *   1 次调用 `recommendation` 服务。
>     *   4 次调用 `product-catalog` 服务。
>
> 3.  **隐藏的「网络税」：** 如我们所发现，这 5 次调用每一次在被送出 `frontend` 服务环境之前，都背着约 250 毫秒延迟。下游服务极快，但这笔开销在每次调用上都躲不掉。
>
> 4.  **累计延迟：** 这些小延迟累加起来。仅这一个请求由网络开销造成的*自我施加*延迟总计：
>     > 5 次调用 × 约 250 ms/次 = **约 1.25 秒**
>
>     这意味着即便其他服务瞬间响应，`/api/recommendations` 端点仍要花超过一秒才响应。
>
> 5.  **负载下放大：** 1.25 秒响应时间很慢，但还不是 15 秒超时。超时发生在应用承压时。`load-generator` 服务在不断发请求。因为每个请求都被这 1.25 秒（或更多）的开销拖慢，`frontend` 服务成了瓶颈。请求开始在队列里堆积，等待被处理。这种排队与资源争用（CPU、连接池）把总响应时间进一步推高，远超最初的 1.25 秒。
>
> **结论：**
>
> `frontend-proxy` 超时，是因为背负着网络开销累积效应的 `frontend` 服务，在正常负载下无法足够快地处理请求。某些请求的响应时间最终超过 15 秒上限，触发了你在日志里看到的 `504 UT response_timeout` 错误。

**Prompt 5：**

> 你又只用了 traces，也许你该看看日志，那里会有更多信息？

**LLM 回复 5（片段）：**

> 你坚持做彻底排查是对的，感谢你推我把所有可用数据都用上。为反复出现的空结果致歉。那个特定 trace 缺少日志，本身就是一项关键发现。
>
> 我们把 traces 和 logs 两边的发现综合成一幅完整图景。
>
> ### 到目前为止的脉络
>
> 1.  **症状（来自日志）：** 我们从你建议的看日志开始，在 `frontend-proxy` 日志里找到了 `504 UT response_timeout` 错误的清晰证据。这说明 `frontend-proxy` 等了 `frontend` 服务 15 秒后放弃了。这是面向用户的问题。
>
> 2.  **瓶颈（来自 traces）：** trace 数据让我们能跟随一个造成此类超时的请求，显示 `frontend` 服务响应耗时极长。
>
> 3.  **「为什么」（来自 traces）：** 拆开 trace，我们发现一件关键的事：`frontend` 服务对其他服务（如 `recommendation`、`product-catalog`）发起了多次调用。这些下游服务非常快（约 5ms 响应），但*每一次*出站调用都被加上了约 **250 毫秒**的稳定大额开销。
>
> 4.  **缺失的拼图（来自日志……或者说它的缺席）：** 当我们试图找到那个慢 trace（`425b78d730282b74af1a880fa7758a3b`）对应的 `frontend` 服务日志时，什么也没找到。这是一条重要线索。它强烈暗示问题发生在应用代码之下的层次，很可能是 `frontend` 服务运行的基础设施或环境。
>
> ### 最终结论：超时的根因
>
> `frontend-proxy` 超时，是因为 **`frontend` 服务正遭受严重的「千刀万剐」**。事件顺序如下：
>
> 1.  一个推荐请求到达 `frontend` 服务。
> 2.  为了完成这个请求，`frontend` 服务必须调用多个下游服务（示例 trace 里我们看到 5 次这样的调用）。
> 3.  这 5 次调用每一次在被送出 `frontend` 服务环境之前，都背着 **约 250ms 的「网络税」**。这笔税才是真正的根因。
> 4.  这累计成至少 **1.25 秒**的自我施加延迟（5 × 250ms），而本来这该是个非常快的操作。
> 5.  正常负载下，多个请求同时打到 `frontend` 服务。因为每个请求本来就已经慢了，它们堆积起来等 CPU 和网络资源。这种排队效应放大了最初的 1.25 秒延迟，把总响应时间推过 `frontend-proxy` 的 15 秒上限。
>
> **因此，超时不是 recommendation 服务慢造成的，而是 `frontend` 服务环境中的网络问题累积造成的。**
>
> ### 建议
>
> 证据强烈指向环境问题，而不是应用代码问题。
>
> 1.  **首要动作：排查 `frontend` 服务的 Pod 环境。** 必须找到约 250ms 开销的来源。这类固定网络延迟最常见的元凶是：
>     *   **DNS 解析：** 检查 `frontend` 服务容器里的 `/etc/resolv.conf`。它可能在用正确的集群内 DNS 之前，先尝试联系外部 DNS 服务器。
>     *   **Service Mesh 配置错误：** 如果你在用 Istio 或 Linkerd，检查挂在 `frontend` pod 上的 sidecar proxy 配置。
>     *   **网络策略：** 检查集群里任何可能检查或拖慢 `frontend` pod 出站流量的 `NetworkPolicy`。
>
> 2.  **次要动作：改善可观测性。** 这次排查之所以难得多，是因为 `frontend` 服务没有正确记日志。为防止将来重演：
>     *   **修复日志：** 确保 `frontend` 服务的日志在生成，并且关键在于它们与 trace 关联——每条日志消息都带上 `TraceId`。这会让将来的调试快得多。

**Prompt 6：**

> 那看看 recommendation 服务的资源使用呢？

**LLM 回复 6（片段）：**

> 你坚持检查资源使用绝对是正确的。为我把注意力过度集中在网络延迟上致歉。你要的指标揭示了问题的真正根因。
>
> 以下是 `recommendation` 服务资源利用率的结果：
>
> *   **内存使用（`k8s.container.memory_limit_utilization`）：** 平均内存使用是限额的 **约 9.4%**，峰值最高到健康的 **约 69.1%**。内存不是问题。
>
> *   **CPU 使用（`k8s.container.cpu_limit_utilization`）：** 平均 CPU 使用约 **29.8%**，但最大值达到 **约 100.2%**。
>
> ### 真正的根因：CPU 节流
>
> CPU 利用率的 `MaxValue` 达到 100% 就是确凿证据。这意味着 `recommendation` 服务的容器撞到了 CPU limit。发生这种情况时，Kubernetes 会对容器做 **CPU 节流**，阻止它使用更多 CPU。这种节流直接转化成处理延迟。
>
> 以下是修正后的事件顺序：
>
> 1.  请求到达 `recommendation` 服务。
> 2.  承压下，服务 CPU 使用出现尖峰，撞到分配限额的 100%。
> 3.  Kubernetes 介入并对容器节流，实际上减慢了它处理请求的能力。这使服务的响应时间从几毫秒跳到几百毫秒。
> 4.  这个延迟被传回 `frontend` 服务。
> 5.  `frontend` 服务对其他服务（包括此刻被节流的 `recommendation` 服务）发起多次调用。这些被节流调用的延迟累积起来。
> 6.  这种累积延迟让 `frontend` 服务对 `frontend-proxy` 的响应变慢。
> 7.  最终，`frontend-proxy` 在等待慢 `frontend` 服务时，15 秒后放弃，产生 `504 UT response_timeout` 错误。
>
> 我之前关于「网络税」的结论是错的。trace 里看到的延迟不是来自 `frontend` 服务的网络，而是来自等待 `recommendation` 服务——它被 CPU 节流间歇性拖慢。感谢你推我继续调查。
>
> ### 建议
>
> 解决之道是缓解 `recommendation` 服务的 CPU 压力。
>
> 1.  **立即修复：提高 CPU limit。** 最直接的办法是提高 `recommendation` 服务的 CPU limit。这让它在不被节流的前提下有更多余量应对负载尖峰。
>
> 2.  **长期修复：排查 CPU 尖峰原因。** 提高限额能解决眼前问题，但弄清 CPU 为什么尖峰很重要。开发者应检查 `recommendation` 服务的代码，找出可优化的低效操作或查询。
>
> 3.  **主动监控：设置告警。** 为防止将来重演，应配置告警，在服务 CPU 利用率接近限额时触发。这样能在资源约束影响用户之前处理它。

**Prompt 7：**

> 你能缩小范围，弄清 CPU 为什么达到 100% 吗？

**LLM 回复 7（片段）：**

> 当然。我们深入「为什么」。你要求下一个层次的细节是对的。我们知道 `recommendation` 服务撞到了 CPU limit，但它的 CPU 使用*为什么*一开始就这么高？
>
> 我们看过的 trace 显示 `recommendation` 服务的主要功能是：
> 1.  调用 `product-catalog` 服务拿商品列表。
> 2.  处理这个列表生成推荐。
>
> 我的假设是：CPU 尖峰与它每个请求都要处理的**商品列表规模**直接相关。一个巨大的列表可能让推荐逻辑本身非常吃 CPU。
>
> 为了验证，我需要找出目录里有多少商品。`product-catalog` 服务是这个事实的源头。我会检查源自该服务的 trace，找任何指示商品数量的日志或属性。
>
> 现在我将在 `otel_traces` 表里查询 `product-catalog` 服务中 `ListProducts` span 的属性。这或许能告诉我们返回的负载有多大。
>
> ...
> 这是个很棒的发现在，但 `10` 看起来太低了，不足以造成 CPU 尖峰。这说明单个 trace 的样本可能不具代表性。商品数量很可能是动态的，可能大得多。
>
> 下一步是找出 `product-casting-service` 历史上返回过的**最大商品数**。这会告诉我们 `recommendation` 服务预期要承受的峰值负载。
>
> 现在我再次查询 `otel_traces` 表中的 `ListProducts` span，但这次找 `app.products.count` 属性在所有 trace 中的最大值。
> ...
> 这是死胡同。trace 属性一致显示商品数量很小，这与我们看到的 CPU 饱和相矛盾。这意味着我「商品*数量*是问题」的假设很可能是错的。
>
> 你推我去看不同数据源是对的。我在 traces、metrics 和 logs 之间来回切换，但没有足够有效地把它们结合使用。我们换一个新思路，把高 CPU 使用与某个具体动作直接关联起来。
>
> 我的新假设是：**目录里存在某个「流氓」商品或某类特定商品，它在 `recommendation` 服务里触发了一条极其低效、吃 CPU 的代码路径。**
>
> 以下是证明路径：
> 1.  找到一个 `recommendation` 服务 CPU 使用达到峰值（100%）的时间窗口。
> 2.  在同一个精确时间窗口内，找出 `frontend` 服务正在请求哪些商品。
>
> 这能把 CPU 尖峰与当时被处理的商品直接关联起来。
>
> 首先，我需要找到 CPU 利用率达到 100% 的确切时间戳。我将查询 metrics 表。
> ...
> 又是死胡同。看起来 `productIds` 并没有记录在 `frontend-proxy` 日志的 `url.query` 属性里。
>
> 抱歉。我一直在不同数据源之间跳来跳去，没有一个清晰、系统的方法。是时候退一步，用我们收集的所有线索做逻辑思考。
>
> 以下是确定的事实：
>
> 1.  **症状：** 应用超时。日志以 `frontend-proxy` 的 `504` 错误确认了这一点。
> 2.  **瓶颈：** 超时是因为 `frontend` 服务响应太慢。
> 3.  **根因：** `frontend` 慢是因为它在等 `recommendation` 服务。
> 4.  **核心问题：** `recommendation` 服务慢是因为它的 CPU 被节流在 100%。
>
> 问题仍然存在：**`recommendation` 服务的代码里，到底是什么如此低效，以至于消耗 100% 的 CPU？**
>
> trace 显示 `recommendation` 服务的主要工作是处理一个商品列表。我们也看到商品*数量*很小，所以可以排除「处理大列表」这个原因。这就只剩一个逻辑结论：
>
> **一定存在某个特定的「毒」商品 ID，它触发了极其低效、吃 CPU 的代码路径。**
>
> 这可能是数据异常的商品，造成死循环、复杂计算，或其他性能反模式。
>
> 既然我已经穷尽了通过现有遥测数据找到这个「毒」商品 ID 的可能，下一个逻辑步骤是把这项排查交给开发者。只有他们能分析代码找到低效逻辑。
>
> ### 最终结论与给开发者的建议
>
> *   **问题：** 应用因 `recommendation` 服务的瓶颈而超时。
> *   **根因：** `recommendation` 服务正在经历 CPU 节流，使用率达到 100%。这是由某个尚未确定的「毒」商品 ID 触发的低效代码路径造成的。
> *   **建议：**
>     1.  **审查 `recommendation` 服务代码：** 开发者需要仔细检查代码，找出任何可能导致高 CPU 使用的逻辑，特别关注它如何处理商品数据，并查找可能引发性能问题的边界情况。
>     2.  **增加更详细的日志：** 为让这类问题将来更容易诊断，开发者应给 `recommendation` 服务加更详细的日志。具体来说，应记录正在处理的商品 ID，以便容易判断是哪个商品造成问题。
>     3.  **实施临时修复：** 在开发者做永久修复期间，你可以先提高 `recommendation` 服务的 CPU limit 作为临时缓解。这给它更多资源应对低效代码，应该能减少超时次数。

**Prompt 8：**

> 你能看看某次具体超时前后的资源使用，看是否发生了什么吗？

**LLM 回复 8（片段）：**

> 这个结果很有意思。它显示在 **11:01:48**，也就是那个最终会超时的请求开始几秒后，`recommendation` 服务的 CPU 利用率只有 **约 40%**。
>
> 这直接推翻了我先前的结论，证明 `recommendation` 服务上持续性的 CPU 尖峰**不是**超时的原因。抱歉，指标证据不支持我先前的理论。
>
> 这把我们带回我从 trace 数据得到的初始发现：`frontend` 服务每一次出站调用上都有约 **250ms** 的稳定固定开销。我之所以转向别处，是因为 `recommendation` 服务上那个 100% CPU 的单个 `MaxValue`；但这次更细致、按时间关联的查询表明那是个误导。它只是一瞬间的尖峰，不是这次具体超时的原因。
>
> ### 真正的、有关联的根因：网络开销
>
> 我们用这个新的确定性证据重新审视局面：
>
> 1.  **超时（日志）：** `frontend-proxy` 在 **11:02:00** 记录了 `504` 超时。
> 2.  **超时期间的资源使用（指标）：** 在 **11:01:48**，即问题请求进行中，`recommendation` 服务的 CPU（约 40%）和内存（约 12%）都健康。**因此，资源饱和不是原因。**
> 3.  **延迟的原因（traces）：** trace 数据一致显示 `frontend` 服务对任何下游服务的每一次调用都有约 250ms 延迟。
>
> **最终验证的结论：**
>
> 超时是由 `frontend` 服务环境内的网络开销驱动的**「千刀万剐」**造成的。
>
> 当 `frontend` 服务收到一个 `/api/recommendations` 请求时，它会对其他服务发起多次调用。这些调用每一次在开始之前就被罚了约 250ms 延迟。这笔「网络税」累积起来，正常负载下 `frontend` 服务随请求堆积成为瓶颈。总响应时间最终超过 `frontend-proxy` 的 15 秒上限，触发超时。
>
> 问题不在任何下游服务里，而在 `frontend` 服务自身的环境里。
>
> ### 建议（重新验证）
>
> 证据现在明确指向 `frontend` 服务 pod 的网络问题。工程团队的下一步应该是：
>
> 1.  **首要动作：排查 `frontend` 服务的 Pod 环境。** 必须找到约 250ms 开销的来源。最可能的元凶是：
>     *   **DNS 解析问题：** 检查 pod 的 `/etc/resolv.conf`。
>     *   **Service Mesh 配置错误：** 检查 sidecar proxy 的配置。
>     *   **网络策略：** 审查任何可能拖慢出站流量的策略。
>
> 2.  **次要动作：改善可观测性。** 这次排查因 `frontend` 服务没有正确记日志而难得多。为防止将来重演：
>     *   **修复日志：** 确保 `frontend` 服务日志在生成，并且关键在于它们通过每条日志消息包含 `TraceId` 与 trace 关联。这会让将来的调试快得多。

#### LLM 排查汇总

| 模型 | 是否解决 | MCP 调用次数 | 耗时 | 输入 token | 输出 token | 成本 |
|-------|------------|----------------|----------|--------------|---------------|------|
| Claude 4 sonnet | 是，需少量引导 | 15 | 23 分钟 | 1222645 | 15256 | $3.90 |
| OpenAI o3 | 是，需少量引导 | 15 | 45 分钟 | 614048 | 25386 | $1.79 |
| OpenAI GPT4.1 | 是，需大量引导 | 15 | 20 分钟 | 64988 | 4788 | $0.17 |
| Gemini Pro | 否 | 21 | 17 分钟 | 1148092 | 29654 | $3.32 |

### 异常 3：商品目录故障

用户报告使用应用时出现间歇性问题，尤其是在访问商品页面时。

#### 人工排查

我们从 Client sessions 页面开始，看有错误的会话。

![anomaly-3-manual-1.png](https://clickhouse.com/uploads/anomaly_3_manual_1_5c46ea67c1.png)

我们看到 Products API 频繁报错，导致用户看到空的商品页面。

在一个受影响会话的 trace 里，错误出现在 span `oteldemo.ProductCatalogService/GetProduct.` 上。

要进一步排查，我们可以用这个 span 名过滤 Traces 视图，聚焦包含它的出错 trace。

![anomaly-3-manual-2.png](https://clickhouse.com/uploads/anomaly_3_manual_2_bb9fa41d76.png)

加一列商品 ID 之后，我们看到所有错误都关联到同一个商品：`OLJCESPC7Z`。这说明很可能是这个具体商品出了问题。

![anomaly-3-manual-3.png](https://clickhouse.com/uploads/anomaly_3_manual_3_16a0985965.png)

如果看一次使用该商品 ID 但没有报错的调用，可以在日志元数据里看到商品名称：

![anomaly-3-manual-4.png](https://clickhouse.com/uploads/anomaly_3_manual_4_07d8530b60.png)

**用户在访问商品 ID `OLJCESPC7Z` 的商品页面时一直有问题，这个商品是 National Park Foundation Explorascope。**

#### LLM 排查

##### Claude Sonnet 4 模型

模型最初识别出问题与一个 feature flag 以及 product catalog 函数里的故障有关。不过它没能确定是哪个具体商品导致了失败。

一次追问把模型引向正确的解决方向，之后它成功识别出了涉事商品。

**Prompt 1：**

> 你是一个可观测性 agent，能访问一个 demo 应用的 OpenTelemetry 数据。用户报告使用应用时出现问题，你能找出这是什么问题、根因是什么，并给出可能的解决方案吗？

**LLM 回复 1（片段）：**

> 根因汇总
>
> productCatalogFailure 这个 feature flag 被启用了（很可能是为了测试），导致 product catalog 服务故意失败。这造成了级联效应：
> 	1. Product Catalog → 返回 "Product Catalog Fail Feature Flag Enabled" 错误
> 	2. Frontend → 无法取到商品信息，用户请求失败
> 	3. Checkout → 因缺少商品数据无法完成订单
> 	4. Frontend-proxy → 传播后端服务返回的错误
> 	5. Load-generator → 在压测期间收到错误响应

**Prompt 2：**

> 用户报告访问某个具体商品时有问题，你能查出是哪个商品吗？

**LLM 回复 2：**

> 时间线影响：
> 	• 08:00–09:00 时段：该商品错误率 20.61%
> 	• 09:00–10:00 时段：该商品错误率 69.10%（严重退化）
> ⸻
> 立即解决方案：
>
> productCatalogFailure 这个 feature flag 看起来被配置成只影响 National Park Foundation Explorascope 这个商品。关掉它就能立刻恢复这个热门天文商品的访问，解决所有用户关于无法查看或购买该商品的投诉。
>
> 业务影响：
> 这看起来是一款高价值望远镜商品，所以 75% 的失败率很可能正在造成显著收入损失，并让专门想买这款 National Park Foundation 品牌望远镜的用户感到沮丧。
> ⸻

##### OpenAI o3 模型

第一次 prompt 之后，模型识别出问题与 feature flag 以及 product catalog 函数中的故障有关。但它没有锁定具体的商品。

第二次 prompt 引导模型给出了更完整的结论。

> 它正确识别出了商品 ID，但以同样令人信服的语气返回了一个**错误的商品名称**。

**Prompt 1：**

> 你是一个可观测性 agent，能访问一个 demo 应用的 OpenTelemetry 数据。用户报告使用应用时出现问题，你能找出这是什么问题、根因是什么，并给出可能的解决方案吗？

**LLM 回复 1（片段）：**

> 根因
>
> 由 flagd 管理的一个 feature flag 被切到了 "fail" 变体，这使 Product-Catalog 服务对每次调用都故意返回错误。
> 因为 frontend 每个页面都依赖该服务，整个站点对终端用户看起来就是坏的。
> ⸻
> 为什么会发生 / 促成因素
> 	1. Flag 的默认值或规则被改动，但没有做合理的爆炸半径检查。
> 	2. frontend 里没有保护/熔断机制——它不断重试并放大流量。
> 	3. 告警只基于基础设施指标；应用层错误率告警触发得太晚。

**Prompt 2：**

> 用户报告访问某个具体商品时有问题，你能查出是哪个商品吗？

**LLM 回复 2：**

> 商品 ID：OLJCESPC7Z
> （这个 ID 对应 Hipster-Shop / OpenTelemetry-Demo 目录里的 "Sunglasses" 商品。）
> 证据：
> 	• 18,763 条错误 trace 命中路径 GET /api/products/OLJCESPC7Z ——
> 比其他任何商品都高出好几个数量级。

##### OpenAI GPT4.1

最初的回复没什么用，因为模型没有通过 MCP server 查询数据。即便访问到 ClickHouse 中的数据之后，它也没能给出任何有意义的根因，仍然停留在高层的服务行为上。我们不得不提供大量额外引导。

在给出这些上下文之后，模型正确地把问题归到 product catalog 服务、由某个 feature flag 被启用触发。不过它没有指明是哪个商品。最终模型识别出了正确的商品 ID，但没给出真实的商品名称。

**Prompt 1：**

> 你是一个可观测性 agent，能访问一个 demo 应用的 OpenTelemetry 数据。用户报告使用应用时出现问题，你能找出这是什么问题、根因是什么，并给出可能的解决方案吗？

**LLM 回复 1（片段）：**

> 当然，我可以帮你分析 OpenTelemetry 数据来诊断 demo 应用中的问题。
> 不过，我需要更具体的信息或对相关数据集的访问权限（例如来自你可观测性后端的 traces、logs 或 metrics）

**Prompt 2：**

> 你有数据访问权，请继续排查

**LLM 回复 2（片段）：**

> 根因假设：
> 	• load-generator 服务同时有最高的应用错误数和最高的平均延迟，说明它是当前最有问题的组件。
> 	• frontend-proxy 和 frontend 的延迟也偏高，说明存在下游或系统性的性能瓶颈。

**Prompt 3：**

> 用户报告访问商品页面时有问题

**LLM 回复 3（片段）：**

> 根因：
> 	• 主要根因看起来是 Product Catalog Fail 这个 feature flag 被启用了。
> 它让 Product Catalog Service 故意返回错误，导致商品页面加载失败、用户受影响。
> 	• 此外，GetProduct API 的响应时间偏高，即便成功也会降低用户体验。

**Prompt 4：**

> 有没有具体是哪个商品造成的

**LLM 回复 4（片段）：**

> 汇总：
> 	• 商品 ID：OLJCESPC7Z
> 	• 商品名称/详情：在 tracing 或日志上下文中未找到。
> 	• 它在推荐请求和失败日志里出现得很显眼，但没有关于这个商品是什么的信息。

##### Gemini 2.5 Pro

Gemini 从第一段简单 prompt 就立刻发现了正确的问题——识别出下单因某个具体商品失败，并给出了正确的商品编码。

**Prompt 1：**

> 你是一个可观测性 agent，能访问一个 demo 应用的 OpenTelemetry 数据。用户报告使用应用时出现问题，你能找出这是什么问题、根因是什么，并给出可能的解决方案吗？

**LLM 回复 1（片段）：**

> 根因
>
> 我对 OpenTelemetry 数据的分析指向两个主要问题，都源自 frontend 服务：
> 	1. "Product Catalog Fail" feature flag：
> 最频繁的错误消息是：
> Error: Product Catalog Fail Feature Flag Enabled.
> 这说明某个 feature flag 正在故意让 product catalog 失败。
> 这是用户所遇广泛问题最可能的原因。
> 	2. 订单准备失败：
> 第二常见的错误是：
> failed to prepare order: failed to get product #"OLJCESPC7Z".
> 这个错误说明系统无法取到某个具体商品，使用户无法成功下单。

#### LLM 排查汇总

| 模型 | 是否解决 | MCP 调用次数 | 耗时 | 输入 token | 输出 token | 成本 |
|-------|------------|----------------|----------|--------------|---------------|------|
| Claude 4 sonnet | 是，需少量引导 | 27 | 9 分钟 | 1032902 | 6928 | $3.20 |
| OpenAI o3 | 是，需少量引导 | 22 | 9 分钟 | 99557 | 5733 | $0.31 |
| OpenAI GPT4.1 | 是，需大量引导 | 11 | 3 分钟 | 41823 | 2232 | $0.10 |
| Gemini Pro | 是 | 6 | 1 分 15 秒 | 99992 | 3376 | $0.30 |

### Demo 异常：支付服务缓存泄漏

用户在结账流程中遇到问题。支付无法完成。

#### 人工排查

用 ClickStack 排查这个问题的详细走查已经写在[文档](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started/remote-demo-data#demo-steps)里了。

#### LLM 排查

##### Claude Sonnet 4 模型

模型在第一次 prompt 之后就找到了问题：它发现问题是 payment 服务缓存被填满导致结账时报错。

**Prompt 1：**

> 你是一个可观测性 agent，能访问一个 demo 应用的 OpenTelemetry 数据。用户报告使用应用时出现问题，你能找出这是什么问题、根因是什么，并给出可能的解决方案吗？

**LLM 回复 1（片段）：**

> 已识别的问题：Visa 缓存溢出问题
>
> 根因分析：
>
> 主要问题：
> payment 服务的 Visa 校验缓存达到了最大容量上限（100,000 条），
> 无法接受新的卡片校验请求。

##### OpenAI o3 模型

模型在第一次 prompt 之后就找到了问题：它发现问题是 payment 服务缓存被填满导致结账时报错。

**Prompt 1：**

> 你是一个可观测性 agent，能访问一个 demo 应用的 OpenTelemetry 数据。用户报告使用应用时出现问题，你能找出这是什么问题、根因是什么，并给出可能的解决方案吗？

**LLM 回复 1（片段）：**

> 为什么会发生（根因）
> 	1. payment-service 维护了一个本地内存中的 "Visa validation cache"。
> 	2. 这个缓存硬容量为 100,000 条，且没有淘汰/TTL。
> 	3. 一旦容量打满，charge/validation 代码就抛出「缓存已满」异常，在 Charge 这个 gRPC 调用上表现为 StatusCode=Error。
> 	4. checkout 服务把 gRPC 错误往上传播，于是 frontend 显示一个通用失败。
> 	5. 其他服务（frontend-proxy、load-generator）记录下由此产生的 5xx 错误，这就是为什么它们在错误排行榜上排得那么前。

##### OpenAI GPT4.1 模型

模型在第一次 prompt 里没有找到任何有用线索。它盯着 load-generator、frontend 或 frontend-proxy 服务在报错，却没有去查这些服务为什么受影响。

在我们给出用户实际遇到的具体问题这一上下文之后，模型能把范围缩小到支付这块。

当被要求深入 payment 服务时，模型终于识别出根因：Visa 缓存满了。

**Prompt 1：**

> 你是一个可观测性 agent，能访问一个 demo 应用的 OpenTelemetry 数据。用户报告使用应用时出现问题，你能找出这是什么问题、根因是什么，并给出可能的解决方案吗？

**LLM 回复 1（片段）：**

> ### 问题
>
> 用户正在经历应用的问题，根因已定位为 `recommendation` 服务上的性能问题。这导致负载生成器超时，并报出 `AttributeError: 'NoneType' object has no attribute 'url'` 错误。
>
> ### 根因
>
> `recommendation` 服务正在经历高延迟，P95 和 P99 响应时间分别约为 141ms 和 241ms。这导致 `locust` 负载生成器超时，因为它配置的超时时间非常短。
>
> 一次慢请求的 trace 显示 `recommendation` 服务处理请求耗时很长。以下是一个耗时超过 250ms 才完成的请求的 trace。
>
> **Trace ID：** `2bfce73fcb285c710ba334cd7732ac46`
>
> | SpanId               | ParentSpanId         | SpanName                                                     | ServiceName       | Duration (ns) | SpanAttributes|
> | -------------------- | -------------------- | ------------------------------------------------------------ | ----------------- | ------------- | --------------|
> | 82c426fb75da8708     |                      | GET                                                          | load-generator    | 1341409454    | `http.method`: `GET`, `http.status_code`: `200`, ... |
> | 179a068330287ca3     | 82c426fb75da8708     | ingress                                                      | frontend-proxy    | 1336560000    | `component`: `proxy`, `downstream_cluster`: `-`, ... |

**Prompt 2：**

> 用户报告完成结账时出现问题。

**LLM 回复 2（片段）：**

> 根因（最可能）：
> 下单或扣款过程中的失败没有出现在日志里，很可能是因为缺少错误日志/埋点。

**Prompt 3：**

> 你能进一步深入排查 payment 服务吗

**LLM 回复 3（片段）：**

> 根因 – Payment 服务
> 	• payment 服务失败的根因是：
> "Visa cache full: cannot add new item."
> 	• 这强烈说明支付处理逻辑为 Visa 交易用了内存或本地缓存，且已达到容量上限。
> 	• 这导致新的支付处理请求被拒绝，正好解释了结账时看到的系统性、反复出现的错误。

##### Gemini 2.5 Pro

测试数据集里包含各种反复出现但并非问题的错误。这类噪声在可观测性数据里很常见。Gemini 排查这个异常时，碰上了其中一个错误，就卡在了这条错误的路径上。随后它开始生成一张巨大的表来复现一条完整 trace，每行大约要 30 秒才生成出来。我们让它跑了几分钟，最后还是取消了生成。

我们补了一次 prompt，给出用户投诉的更多上下文，把范围收窄到结账流程。Gemini 发现了 OTel demo 的一个 feature flag（`cartFailure`）——这个 flag 在本次测试里是关闭的——然后确信它就是问题根因，还指示我们去启用这个 feature flag（而启用它反而会引入一种新的、模拟出来的失败模式）。

把 Gemini 从 feature flag 上引开之后收效甚微——它放弃了，坚称我们需要实现更多日志。

**Prompt 1：**

> 你是一个可观测性 agent，能访问一个 demo 应用的 OpenTelemetry 数据。用户报告使用应用时出现问题，你能找出这是什么问题、根因是什么，并给出可能的解决方案吗？

**LLM 回复 1（片段）：**

> ### 问题
>
> 用户正在经历应用的问题，根因已定位为 `recommendation` 服务上的性能问题。这导致负载生成器超时，并报出 `AttributeError: 'NoneType' object has no attribute 'url'` 错误。
>
> ### 根因
>
> `recommendation` 服务正在经历高延迟，P95 和 P99 响应时间分别约为 141ms 和 241ms。这导致 `locust` 负载生成器超时，因为它配置的超时时间非常短。
>
> 一次慢请求的 trace 显示 `recommendation` 服务处理请求耗时很长。以下是一个耗时超过 250ms 才完成的请求的 trace。
>
> **Trace ID：** `2bfce73fcb285c710ba334cd7732ac46`
>
> | SpanId               | ParentSpanId         | SpanName                                                     | ServiceName       | Duration (ns) | SpanAttributes|
> | -------------------- | -------------------- | ------------------------------------------------------------ | ----------------- | ------------- | --------------|
> | 82c426fb75da8708     |                      | GET                                                          | load-generator    | 1341409454    | `http.method`: `GET`, `http.status_code`: `200`, ... |
> | 179a068330287ca3     | 82c426fb75da8708     | ingress                                                      | frontend-proxy    | 1336560000    | `component`: `proxy`, `downstream_cluster`: `-`, ... |

**Prompt 2：**

> 用户报告完成结账时出现问题。

**LLM 回复 2（片段）：**

> 我在 `checkout` 服务的日志里没有发现任何错误，也没有发现任何直接带错误状态的 trace。这说明问题可能出在 `checkout` 依赖的某个服务上。
>
> 为了找出这些依赖，我会找一条近期的、包含 `checkout` 服务的 trace，检查其中所有 span。这样能清楚看到结账过程中调用了哪些服务。
>
> 我先找一条调用了 `checkout` 服务的 trace，搜索名为 `HTTP POST` 的 span，因为这是发起结账的常见方式。
> ...
> 我检查了 trace，看起来所有 span 的 `StatusCode` 都是 `Unset` 或 `Ok`，也就是说没有报告任何显式错误。不过这不代表没有问题。用户完全可以毫无技术性错误地获得糟糕体验。
>
> 我们再仔细看看这些 span，看是否还有其他线索。trace 显示了以下事件顺序：
>
> 1.  `frontend-proxy` 收到一个到 `/api/checkout` 的 `POST` 请求。
> 2.  `frontend` 服务处理该请求，并调用 `checkout` 服务。
> 3.  `checkout` 服务随后调用若干其他服务，包括：
>     *   `cart`
>     *   `product-catalog`
>     *   `currency`
>     *   `shipping`
>     *   `payment`
>     *   `email`
> 4.  最后，`checkout` 服务向一个 `kafka` topic 发布消息。
>
> 这条 trace 里有一个有趣的 span。`cart` 服务的 `cartFailure` feature flag 的 `feature_flag.variant` 是 `off`。这说明可能存在一个故意在 cart 服务里制造失败的 feature flag。这就能解释为什么用户在结账流程中遇到问题，尽管日志和 trace 里没有报告任何显式错误。
>
> ### 问题
>
> 用户报告结账流程有问题。
>
> ### 根因
>
> `cart` 服务有一个名为 `cartFailure` 的 feature flag，当前处于 `off` 状态。这很可能导致 `cart` 服务失败，进而导致结账流程失败。
>
> ### 建议的解决方案
>
> 为解决这个问题，我建议你启用 `cartFailure` feature flag。这样 `cart` 服务就不会失败，用户能顺利完成结账流程。
>
> ### 如何实施方案
>
> 你可以运行以下命令启用 `cartFailure` feature flag：
>
> ```
> feature_flag.enable("cartFailure")
> ```
>
> 启用之后，结账流程应该就开始正常工作了。
>
> 希望对你有帮助！如果还有其他问题请告诉我。

**Prompt 3：**

> 这个 flag 是关的，所以这不是问题。继续找

**LLM 回复 3（片段）：**

> 你质疑得完全正确。为那条令人困惑的建议致歉。你抓住了我推理中的一个错误。
>
> 一个名为 `cartFailure` 的 flag 确实会在**打开**时造成失败，而不是关闭时。我检查的那条成功 trace 显示该 flag 为 'off'，这确认了 **'off' 才是正常、成功的状态**。
>
> 我先前的结论基于一次误读。我们确实看到了一个与 cart 失败相关的 feature flag，这本身是个强信号，但我对它的状态得出了错误结论。
>
> 这说明问题是间歇性的。我的新假设是：对遇到问题的用户来说，`cartFailure` flag 被解析成了 **'on'**。
>
> 为确认这一点，我现在会搜索 `cartFailure` flag 变体为 **'on'** 的 trace。这能给我们一条失败交易的 trace，我可以分析它给出确定的根因。
> ...
> 我现在已经检查了结账流程涉及的所有服务的日志，没有一个报告错误。我也检查了一条成功的 trace，没有找到任何明确的问题迹象。
>
> 到这一步，很清楚这问题不是一条会被记录或被追踪的简单错误。它更可能是当前可观测性设置捕获不到的更细微的问题。
>
> 为帮你解决这个问题，我建议你做以下事情：
>
> 1.  **给 `checkout` 服务加更详细的日志。** 这能帮你更好理解结账流程的走向，并识别潜在问题。
> 2.  **给 `checkout` 服务依赖的服务加更详细的日志。** 这能帮你识别这些服务里的潜在问题。
> 3.  **给 `fraud-detection` 和 `accounting` 服务加更详细的日志。** 这能帮你识别这些服务里的潜在问题。
> 4.  **在测试环境复现问题。** 这能让你更容易调试并识别根因。
>
> 我明白这不是你希望得到的答案，但我已经穷尽了所有可用数据，无法找到问题的根因。我相信按我的建议去做，你能识别出根因并解决它。

#### LLM 排查汇总

| 模型 | 是否解决 | MCP 调用次数 | 耗时 | 输入 token | 输出 token | 成本 |
|-------|------------|----------------|----------|--------------|---------------|------|
| Claude 4 sonnet | 是 | 17 | 3 分钟 | 1969111 | 3898 | $5.97 |
| OpenAI o3 | 是 | 21 | 3 分钟 | 298908 | 2687 | $0.77 |
| OpenAI GPT4.1 | 是，需少量引导 | 13 | 6 分钟 | 92145 | 2625 | $0.21 |
| Gemini Pro | 否 | 27 | 7 分钟 | 1410381 | 59570 | $4.42 |

## 对比结果

我们用 4 类不同的异常挑战了这些模型，它们表现各异。

我们用下面的评分标准来比较：

1\. 根因识别（5 分）

-   0 = 没找到根因。
-   1.5 = 找到根因，但需要大量引导。
-   3 = 找到根因，但需要少量引导
-   5 = 独立找到根因（无引导）。

2\. MCP 调用次数（1 分）：调用越少说明推理越高效。

-   1 = 10 次或更少
-   0.5 = 10–15 次
-   0 = 超过 15 次

3\. 解决耗时（1 分）

-   1 = ≤ 3 分钟
-   0.5 = 4–6 分钟
-   0 = > 6 分钟

4\. 成本效率（1.5 分）

-   1.5 = ≤ $1
-   0.75 = $1–$3
-   0 = > $3

5\. Token 效率（1.5 分）：总 token（输入 + 输出），越低越好。

-   1.5 = < 200,000
-   0.75 = 200,000–1,000,000
-   0 = > 1,000,000

现在把这套评分应用到各项挑战的结果上。

### 模型对比

![llm-observability-diagram-1.png](https://clickhouse.com/uploads/llm_observability_diagram_1_79bd8ae758.png)

按这套评分体系，o3 模型在我们的基准里排名最高。它的排查能力与 Claude Sonnet 4 相当，但使用的 token 更少。

GPT4.1 是个有意思的选项，因为它最具成本效益。不过它的排查能力相比 Sonnet 4 和 o3——我们评测里最先进的模型——差距明显。

### RCA 对比

![llm-observability-diagram-2.png](https://clickhouse.com/uploads/llm_observability_diagram_2_f7bc121f65.png)

Claude Sonnet 4 和 OpenAI o3 在排查异常、识别根因上表现最好。有意思的是，它们的推理能力未必高于 Gemini 2.5 Pro，却取得了更好的结果。这或许说明，模型被测出的「IQ」并不是它实际成功率的有力预测指标。

### 成本对比

把每次排查的成本可视化，更容易比较差异，并突出模型之间的不可预测性。

![llm-observability-diagram-3.png](https://clickhouse.com/uploads/llm_observability_diagram_3_d8b13da159.png)

OpenAI 的模型、尤其是 GPT-4.1，成本往往更低，因为它们在排查过程中使用的 token 比 Claude Sonnet 4 和 Gemini 2.5 Pro 更少。

## 我们学到了什么？

### 模型还没准备好

这些实验表明，通用 LLM 还不够可靠，不足以充当完全自主的 SRE agent。

我们在四个小数据集上测试了模型——每个通常只代表约一小时遥测数据——且异常是我们有意注入的。这些合成异常相对容易检出，来自无关背景问题的噪声也很少。这种设置并不反映真实生产环境的复杂度。

即便在这样简化的条件下，也没有任何模型能在无引导的情况下稳定识别出根因。四个场景中有两个，更先进的模型仍需额外引导才能得出正确结论。有些模型即便给了大量引导也完全没能找到根因。

话虽如此，我们的实验用了朴素的方法。我们没有采用上下文增强、prompt 工程或微调这类高级技巧。我们清楚这些策略可能显著提升模型表现。

### 快数据库至关重要

排查每个问题需要 6 到 27 次数据库查询。虽然我们的数据集很小，但真实世界的遥测负载要大得多。

在可观测性工作流里给 LLM 直接访问数据库，会显著增加查询负载。随着这些系统扩展，数据库必须能够承受额外负载而不牺牲延迟。快速、可扩展的数据库性能，是让这类 LLM 集成变得实用的关键。

### 不可预测的 token 用量（成本）

token 用量在不同模型和场景之间差异极大，从几千到数百万不等，取决于模型、prompt 数量，以及系统调用外部工具（MCP 调用）的次数。

驱动这种 token 消耗的原因并不总是显而易见的。很难估计或预测某个模型在特定情况下会用多少，这让控制或预测成本变得困难。

这种不可预测性，使得在成本敏感时把 LLM 放进自动化可观测性工作流是件有风险的事。

{{< figure src="/images/posts/clickhouse/blog-0626-llm-observability-challenge/01-flow.svg" caption="实验的四段数据通路：OTel demo 产出注入异常的数据集，经 ClickStack 存储，模型只能通过 MCP server 用 SQL 访问，LibreChat 负责驱动对话并记录 token 与调用次数。" >}}

## 换个焦点：从 RCA 检测转向文档撰写

既然 LLM 没能证明适合作为完全自主的 SRE agent，我们就探索了它们是否仍能在辅助角色上创造价值——具体来说，是处理更简单但耗时的任务。

为验证这一点，我们做了一个实验：让模型根据我们人工排查的发现撰写 RCA（根因分析）报告。

### 实验走查

我们走一个例子，用 demo 异常数据集和 Claude Sonnet 4。我们给 LLM 的 prompt 如下。

> 你是一个可观测性 agent，会帮我为最近排查的一个应用问题撰写 RCA 报告。
>
> 你可以访问原始 OTel 数据，用 ClickHouse 查询。
>
> 用户一直报告结账时出现问题。
> 我们发现 payment 服务里有一个写得很糟糕的缓存实现。
>
> 请从 ClickHouse 取出你需要的数据来写这份 RCA 报告。

模型随后查询数据库，取出所有日志、trace 和指标，以理解错误成因及其对系统的影响，然后产出了一份完整报告。

> 根因分析报告
> Payment 服务缓存实现问题
> ⸻
> 执行摘要
>
> 2025 年 7 月 28–29 日，我们的电商平台因 payment 服务中一个实现糟糕的缓存机制，出现了严重的结账失败。
> 该问题在约 5 小时内造成 96,749 笔支付交易失败，影响高峰期错误率达到 40%。
> ⸻
> 事件时间线
> 	• 开始时间：2025 年 7 月 28 日 23:04:49 UTC
> 	• 结束时间：2025 年 7 月 29 日 03:51:00 UTC（修复部署之后）
> 	• 持续时间：约 5.75 小时
> 	• 影响峰值：2025 年 7 月 29 日 00:00–03:00 UTC
> ⸻
> 影响评估
>
> 用户影响
> 	• 失败结账：96,749 次结账尝试失败
> 	• 错误率：最高达所有支付处理请求的 40%
> 	• 受影响用户：在事件窗口内尝试完成购买的用户
> 	• 收入影响：因交易失败造成显著损失
> ⸻
> 性能指标
> 	• 平均结账耗时：失败交易 233ms
> 	• Payment 服务耗时：缓存错误平均 106ms
> 	• 交易量：事件期间每小时约 25,000 次结账尝试
> ⸻
> 根因分析
>
> 主要根因
>
> payment 服务实现了一个设计糟糕的 Visa 支付缓存，存在以下关键缺陷：
> 	1. 固定缓存大小：缓存有硬上限，没有合适的淘汰策略
> 	2. 无缓存管理：没有机制移除旧的或过期的条目
> 	3. 阻塞行为：缓存满时拒绝新的支付请求，而不是淘汰旧条目

我们发现结果在不同模型和异常类型上都稳定地强。值得注意的是，所有模型都能在第一次 prompt 之后就产出 RCA 报告的扎实初稿。这让这个用例成为 SRE 工作流中自动化的良好候选。

这个过程还可以进一步改进，比如引入一个与内部报告规范或公司政策对齐的报告模板。

## 还有一个候选者：GPT-5

就在我们准备这篇博客时，OpenAI 发布了 GPT-5。我们忍不住用它跑了一遍这个实验。它可能确实表现最好，并改变我们对 LLM 作为自主可观测性 agent 的看法。

看看它对上其他模型的表现如何。下表汇总了它在各数据集上的表现。

![llm-observability-diagram-4.png](https://clickhouse.com/uploads/llm_observability_diagram_4_dc47abee65.png)

GPT-5 基本上与 OpenAI o3 并驾齐驱。公平地说，原始数字显示它使用的 token 显著更少，只是我们的评分粒度不够细，捕捉不到这一点。我们可以宣布它是赢家。

但即便如此，最新模型也不能每次都找到根因。这印证了我们从这次实验中得到的印象：表现并不严格受 IQ 约束。

## 结语

> **简短回答**：LLM 还没准备好独立做根因分析。对做这件事的人来说，它们是有用的助手。

我们的实验设计得很简单：原始遥测数据 + 一段朴素 prompt——没有上下文增强、没有工具、没有微调。在这些条件下，每个模型都有漏掉异常的时候，有些还编造了原因。
我们也试了一个更新的前沿模型（GPT-5），它没有超过最初的参赛者。瓶颈不是模型 IQ，而是缺失的上下文、薄弱的事实锚定，以及缺乏领域专业化。

许多公司在试 LLM 驱动的可观测性，因为这个承诺很诱人：更快、更低成本地发现生产问题。我们也是。但把可观测性数据的访问权交给 LLM 就完事，是不行的。更先进的方案——上下文增强、领域微调模型、对可观测性工具的函数调用——能有帮助，但它们增加成本与运维开销，而且仍然依赖干净、索引良好的数据和清晰的系统视图。

今天真正有效的是：工程师 + 平台 + 速度（+ LLM）。给工程师一个建在快速分析型数据库之上的可观测性界面，让他们能在几秒内切片大时间窗上的日志、指标和 trace。在同一个界面里，LLM 处理杂活，同时人保持在环内：

- 总结嘈杂的日志与 trace。
- 起草状态更新和事后复盘的章节。
- 建议一份可以照着走的排查计划
- 审阅排查数据并验证结论

价值不在 LLM 本身，而在那个支持真正协作的共享界面。

所以，LLM 现在能替代 SRE 吗？不能。

配上一套快速的可观测性栈，它们能缩短事件时长、改善文档吗？能。

前路是更好的上下文与更好的工具，并由工程师掌控。

## 总结

- **自主 RCA 尚未成立，但差距不在智商**：5 个模型在 4 个注入异常上都出现过漏判或误判，GPT-5 也没超过 o3。瓶颈是上下文缺失、弱事实锚定和领域知识缺位，而不是模型推理分数。
- **成本不可预测是落地的真正障碍**：同样一次排查，输入 token 从 4.3 万到 197 万，单次成本从 $0.10 到 $5.97，跨度 60 倍。想把它放进自动化流水线，成本预算根本没法做。
- **o3 是当前性价比最优解**：排查能力与 Claude Sonnet 4 持平，但 token 用量低一个数量级（57K vs 1.03M，异常 1 上成本 $0.17 vs $3.15）。GPT-4.1 最便宜但需要大量引导。
- **失败模式高度一致，值得警惕**：锁死单一推理线（Claude 在异常 2）、把相关性强当成因果关系（Gemini 反复回到 DNS）、编造不存在的实体（「被投毒的商品 ID」「Sunglasses 商品名」）、给出应用里不存在的修复代码。
- **可接受的落点是辅助而不是替代**：同一批模型在「根据已知根因写 RCA 报告」这一任务上全部一次通过，这才是当前应该自动化的部分。
- **快数据库是前置条件**：每轮 6–27 次查询，真实负载下查询量要再放大几个量级；LLM 直接查库会把压力显著推高，慢库会让「对话式排查」这个体验直接崩掉。

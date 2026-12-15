# LangChain 为什么选择 ClickHouse 支撑 LangSmith

> 原文标题：LangChain - Why we Choose ClickHouse to Power LangSmith
> 原文链接：https://clickhouse.com/blog/langchain-why-we-choose-clickhouse-to-power-langchain
> 发布日期：2024-04-22
> 原文作者：Ankush Gola, co-founder of LangChain

---

## 核心要点

- LangSmith 起初是 100% 跑在 Postgres 上的单容器架构；当用户开始把生产环境的绝大部分数据都写进来后，写入吞吐与图表下钻的过滤延迟双双撞墙。
- LangChain 明确的选型清单是：高吞吐摄入 + 低延迟分析查询 + 能在本地跑（开发与 CI/CD）+ 可自托管 + 有托管云版本——前两条直接把传统闭源云数仓排除在外。
- 他们对比过 Druid 与 Pinot，但这两者需要为摄入单独起服务、接 Kafka 之类的队列，而不是直接接受 `INSERT`；LangChain 不愿为此增加架构复杂度。
- Postgres 时代靠「预先物化统计」缓解分析压力，但用户只能按预定义的物化切片看数据，且物化任务在大数据量下吃掉大量算力，写请求一多还会锁争用。
- 最终方案是**用 materialized view 当倒排索引**：主表的排序键里没有 trace ID，于是另建一张以 `trace_id` / `run_id` 为排序键的物化表，先查出主表排序键的值，再用它去查主表，避免全表扫描。
- 需要定期更新数据的部分用了 `ReplacingMergeTree`；Ankush 建议新用户重点关注排序键与引擎的选择，并学会用 `EXPLAIN` 看执行计划。

## 导读

这是一篇客户访谈，主角是 LangChain 联合创始人 Ankush Gola，讲的是 LangSmith——一个 LLM 应用的观测与评估平台——为什么从 Postgres 换到 ClickHouse、以及换的过程里踩到了什么。真正有技术价值的是最后关于「点查」的那段：LLM 追踪系统必须能按单条 `trace_id` 取出几行数据，而 `trace_id` 不在排序键里，直接查就是全表扫描；LangChain 的解法是用物化视图把 `trace_id` 映射回主表的排序键，相当于自己搭了一个倒排索引。读完你能拿到一套 LLM 观测产品的存储架构参考，以及几个具体的 ClickHouse 使用建议。

---

> "我们对 ClickHouse 的体验是正面的。它让我们把 LangSmith 扩展到生产负载，并提供让用户记录全部数据的服务。没有 ClickHouse，我们做不到这一点。"
>
> —— Ankush Gola，LangChain 联合创始人

> 原文此处嵌入了一段 YouTube 视频：[https://www.youtube.com/watch?v=cbngQUnZoog](https://www.youtube.com/watch?v=cbngQUnZoog)

## 引言

我们越来越多地看到公司在用 ClickHouse 构建可观测性方案，受益于它同时能扛住高插入负载、又能满足这类场景常见的低延迟分析查询需求。更令人兴奋的是看到创新的、面向特定领域的方案，它们有可能开启新的范式与新的开发者生产力水平。LangChain 就做出了这样的方案——LangSmith，一个统一的 LLM 应用观测与评估开发者平台。LangSmith 覆盖 AI 产品开发生命周期的每一个环节，并用 ClickHouse 支撑关键的用户体验。

随着[近期宣布](https://blog.langchain.dev/langsmith-ga/) LangSmith 正式 GA，我们有幸采访了 [LangChain 联合创始人 Ankush Gola](https://www.linkedin.com/in/ankush-gola-77255866/)。他解释了 LangSmith 对 LLM 应用开发者的价值，以及为什么选择 ClickHouse 作为支撑用户体验的数据库、选择 ClickHouse Cloud 作为其托管服务背后的基础设施。

## LangSmith 解决什么问题？

LangSmith 聚焦于用户开发 LLM 应用时遇到的两个主要挑战：观测与评估。

### 观测

处理 LLM 应用时，链式 API 调用与决策流必然带来大量活动部件。这让人很难理解底层到底发生了什么——用户需要调试无穷无尽的 agent 循环，或者 token 被过度消耗的情况。LangSmith 看到了这里的明确需求，最初就作为一款观测工具起步，通过在 LLM 序列的每一步提供清晰的可见性与调试信息，帮助开发者诊断并解决这些问题。

![observability_langchain_1d1bb59f36.gif](https://clickhouse.com/uploads/observability_langchain_1d1bb59f36_41d2ebc906.gif)

_检查一次 LLM 应用运行的 trace——由 ClickHouse 驱动_
_图片来源：LangChain_

### 评估

后来他们发现，开发 LLM 应用时用户还要做更广泛的一类事情，它们都归在「评估」这个伞下：衡量 prompt 与模型改动带来的影响、为基准测试与微调构建数据集、做 A/B 测试、做在线评估。LangSmith 因此从观测工具演化成一个覆盖 LLM 应用生命周期每一步的全能开发者平台。

![compare_tests_langchain.gif](https://clickhouse.com/uploads/compare_tests_langchain_34c7266fee.gif)
_并排查看测试运行——由 ClickHouse 驱动_
_图片来源：LangChain_

## LangSmith 与现有工具有何不同？

Ankush 解释说，LLM 应用的构建带来了一个非常独特的新开发生命周期，值得为它配一套专门的工具箱。虽然已经有很多工具覆盖更广义的观测场景，但 LLM 应用有其独特的挑战，需要针对用户使用数据的方式专门设计工作流。LangSmith 通过识别 LLM 应用开发周期中的常见步骤，并为常见难题提供工具，从而提供这种聚焦的体验。

![langsmith_workflow.png](https://clickhouse.com/uploads/langsmith_workflow_f1fd21a193.png)

_LangSmith 在 LLM 应用生命周期各阶段支持的工作流_
_图片来源：LangChain_

## 你们为 LangSmith 选数据库时有哪些要求？

LangChain 刚推出 LangSmith 时，后端 100% 是 Postgres。这是把应用快速搭起来、尽快交到用户手里的最快路径。而且当时他们也不完全确定用户会怎么用、负载会长成什么样——比如用户会不会只是拿它评估 LLM 工作流，因而记录得很稀疏？

他们很快发现，用户希望把生产数据的很大一部分都记录进来，以便执行追踪、构建数据集、跑评估作业、做 A/B 测试、监控性能等具体动作。这意味着既要支持高吞吐摄入，又要支持 UI 里图表下钻所需的快速过滤。例如用户可以过滤监控图表，这些图表跟踪随时间变化的关键指标。到这时，LangChain 团队明显感到 Postgres 越来越难以满足要求。

![langsmith_choosing_db.gif](https://clickhouse.com/uploads/langsmith_choosing_db_d02b640c69.gif)

_查看监控图表并按 LLM 类型分组——由 ClickHouse 驱动_
_图片来源：LangChain_

## 你们在 Postgres 上遇到了什么挑战？

Postgres 在最初把应用搭起来时很有效，但随着 LangChain 规模扩张，他们遇到了摄入能力上的挑战——它无法以生产所需的数据量摄入。此外，它也难以高效处理他们需要支撑的分析负载。他们试过预先物化统计信息，但这往往不能给用户最好的体验：用户只能按预定义的物化结果切数据。这些物化任务按间隔运行，在所需数据规模下还会消耗巨量算力。当发往 Postgres 的请求数量上升时，锁争用问题也开始出现。

> "最终我们很清楚：需要再加一个数据库来配合 Postgres，才能支撑我们的场景，并为用户解锁实时洞察。"
>
> **Ankush Gola，LangChain 联合创始人**

## 具体是什么让你们选择了 ClickHouse？

> "我们在 Postgres 上的经历让我们明确了需求：高吞吐摄入，加上来自图表与统计展示的低延迟分析查询。这自然让我们相信，我们需要一个 OLAP / 实时分析型数据库。"
>
> **Ankush Gola，LangChain 联合创始人**

![LLM_Latency.png](https://clickhouse.com/uploads/LLM_Latency_e9c89c6305.png)

LangChain 还确定了另一个需求：所选数据库必须能本地运行以支持开发与 CI/CD，同时也能以自管理架构部署，并有基于云的方案。前两条把许多传统闭源云方案排除在外，不可避免地指向开源方案。

> "我们想要的是架构上部署简单、不会让基础设施更复杂的东西。我们看过 Druid 和 Pinot，但它们需要为摄入单独起服务、连接 Kafka 之类的队列服务，而不是直接接受 INSERT 语句。我们很想避免这种架构复杂度，尤其是考虑到我们还有自管理的要求。"
>
> **Ankush Gola，LangChain 联合创始人**

一些简单测试显示，ClickHouse 既能满足他们的性能要求，架构又简单，还与他们所有的部署形态兼容。正是这些要求最终让 LangChain 选择了 ClickHouse。

## 你是怎么知道 ClickHouse 的？

> "只要你在数据库这个圈子里，就很难不听到 ClickHouse！"
>
> **Ankush Gola，LangChain 联合创始人**

Ankush 知道 ClickHouse 正在为 Cloudflare 等公司的一批高吞吐负载提供支撑。

## 使用 ClickHouse 时你们遇到了哪些挑战？

Ankush 强调，用户千万不要把 ClickHouse 当成 Postgres 这类其他数据库系统，甚至也不要当成 BigQuery 这类数仓方案。它极其强大且灵活，但用户必须关注自己的排序键与引擎选择。

对 LangChain 来说，重要的配置工作就是确保他们理解并正确利用排序键，使 ClickHouse 能针对他们预期的所有查询方式都得到优化。由于他们需要支持定期更新，这还促使他们使用了 `ReplacingMergeTree` 引擎。

Ankush 观察到，ClickHouse 的查询规划能力不如 Postgres 那么先进，用户需要对内部机制与查询执行有更深的理解才能优化查询。他建议用户熟悉 [`EXPLAIN`](https://clickhouse.com/docs/en/sql-reference/statements/explain)，这是理解一条查询将如何执行的重要工具。LangChain 也在期待新的 analyzer，希望它能解决许多需要手工优化查询的问题。

## 对 ClickHouse 新用户有什么建议？

LangSmith 的界面大部分由指标与日志之上的图表和统计构成，但它同时也收集并展示大量 trace 数据。LangSmith 用户希望能可视化单条 trace 及其全部 span。因此底层数据存储还必须支持一次只查几行的能力。具体来说，常见工作流包括按排序键里的某个维度过滤 trace——比如按用户反馈分、按特定租户与会话过滤。定位到关心的 trace 子集后，用户再用详细的 trace 视图下钻到有问题的点。

![chat-langchain.gif](https://clickhouse.com/uploads/chat_langchain_2c6acd68fa.gif)

_记录一次来自 ChatLangChain 的 trace 与反馈分，并在 LangSmith 中查看结果_
_图片来源：LangChain_

最后这一步需要按 trace ID 查找，而 trace ID 不在排序键里（至少不在前几个位置）。在这里做查找，通常会导致全表扫描。

为避免这一点，LangChain 使用了一个 materialized view：其目标表把 trace ID 与 run ID 作为排序键的一部分。这些表里存的行，其列正是主表的排序键。这让 LangChain 能把这类视图当成近似倒排索引来用：先按 trace ID 或 run ID 查出主表排序键的值，最终发往主表的查询就带上了一个能最大限度减少扫描行数的过滤条件。

LangChain 找到的这个方案，用下图最能说明：

![langsmith_mvs.png](https://clickhouse.com/uploads/langsmith_mvs_e7edb2594d.png)

这个方案让 LangChain 能高效处理单行查找，而且比使用二级索引与 Bloom filter 更容易搭建。

> LangChain 在这里采用的做法，与 OpenTelemetry 的 ClickHouse 集成为了实现高效 trace 查找所用的做法是同一个。

> 💡 **译注**：为什么不能直接给 `trace_id` 建二级索引？ClickHouse 的 data-skipping 索引是**块级**的——它只能告诉你「这个 granule 里可能有你要的值」，不能给出确切行位置，最终还是要扫过这些块再逐行过滤。而排序键是**物理顺序**，命中后是连续的区间读。所以当点查键不在排序键里时，把「键 → 排序键」的映射单独物化成一张表，比让引擎去猜哪几个块里有数据要可靠得多；代价是写入放大一倍，且两份数据的一致性要靠你自己的写入顺序来保证。

{{< figure src="/images/posts/clickhouse/blog-0615-langchain-why-we-choose-clickhouse-to-power-langchain/01-trace-lookup.svg" caption="按 trace_id 点查的两跳路径：物化视图先把 trace_id 映射回主表排序键，再带着排序键去主表取行，避开全表扫描。" >}}

## 对 LangSmith 的云服务，选择 ClickHouse Cloud 而非自管理的关键考虑是什么？

> "我们不想自己管一个 ClickHouse 集群。能在我们选的 GCP region 里开一个云服务非常轻松，成本上也是不用犹豫的选择。"
>
> **Ankush Gola，LangChain 联合创始人**

## 除了 ClickHouse，你们架构里还有哪些关键组件？

LangChain 仍然用 Postgres 管理一部分应用状态。这与 ClickHouse 配合得很好，因为应用有些部分需要事务能力。

Redis 也贯穿 LangSmith 使用，既作缓存，也用来支撑异步任务队列。

随着团队试验涉及图像的多模态模型，云对象存储作为这类内容的主要存储变得愈发重要。

## ClickHouse Cloud 的路线图上，你们特别期待什么？

Ankush 表示对倒排索引的正式可用（目前是实验特性）感兴趣，那会带来更快的全文搜索能力。目前 LangChain 使用 data-skipping 索引来加速文本搜索，但觉得这里还有改进空间。

## 展望未来，LangSmith + ClickHouse 的下一步是什么？

我们最初采访 Ankush 时，他解释了团队正在改进的几个产品方向，包括：

* 改进对回归测试的支持：让用户提交改动（例如对 prompt、代码或模型的改动），然后跟踪他们关心的指标。这应当让用户基于某些评判 LLM 回复、且对其组织重要的标准（例如重复度与简洁度），对应用在真实场景下的表现形成直觉。
* 引入在生产数据样本上运行自动评估器、然后查看回复的能力。
* 当前展示 trace 的方式不利于理解 LLM 与用户之间的对话历史。数据其实都在，只是他们承认需要在可视化上改进。

> 几周之后，这些功能就已经发布并可用了！🚀 🤯

所有这些功能都需要 ClickHouse 来做分析查询。此外，虽然不是新功能，LangChain 最近也改进了用户的过滤选项，尤其是全文搜索。最后，随着企业客户群增长，他们预计需要支持 RBAC 与 SSO 之类的功能，这必然要求与 ClickHouse 更紧密地集成。

## 总结

- **换库的触发点不是「ClickHouse 更快」，而是负载形态变了**：用户从「稀疏记录」变成「把生产数据大部分都写进来」，于是同时需要高吞吐摄入与图表下钻的低延迟过滤，Postgres 在两个维度上同时撑不住。
- **选型清单值得抄**：高吞吐摄入、低延迟分析、本地可跑（开发 + CI/CD）、可自托管、有托管云、开源。前两条筛掉闭源云数仓，后三条筛掉必须依赖 Kafka 摄入链路的 Druid / Pinot。
- **物化视图当倒排索引是本篇最实用的技巧**：当高频点查的键不在排序键里时，不要指望二级索引或 Bloom filter，而是另建一张以该键为排序键的表，把「查主表排序键」这件事变成一个两跳查询。
- **`ReplacingMergeTree` 不是免费的**：它能支撑定期更新，但代价是读取时要处理重复数据的去重语义，写入侧的排序键设计必须提前想清楚。
- **ClickHouse 的调优门槛高于 Postgres**：查询规划不如 Postgres 成熟，`EXPLAIN` 基本是必修课；排序键与引擎的选择比索引调优更决定性能上限。

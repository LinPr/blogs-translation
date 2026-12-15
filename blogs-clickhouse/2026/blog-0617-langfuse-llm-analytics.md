# Langfuse 如何用 ClickHouse Cloud 为 Agent 时代的 LLM 可观测性扩容

> 原文标题：How Langfuse is scaling LLM observability for the agentic era with ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/langfuse-llm-analytics
> 发布日期：2026-02-02
> 原文作者：ClickHouse

---

## 核心要点

- Langfuse 用 ClickHouse Cloud 为复杂的 agent 式 LLM 应用提供实时观测与分析；从 Postgres 迁到 ClickHouse Cloud 后，查询延迟从**分钟级降到近实时**，同时扛住快速增长的摄入量。
- 即将落地的「不可变宽表」建模把 trace 与 span 数据压成一张表，实测**内存占用降到约 1/3、分析查询快最多 20 倍**。
- 规模化的经验是：性能不停在数据库边界上——把主键（尤其是时间戳）透传到前端状态里，让每一条打到 ClickHouse 的查询尽可能有选择性，与数据库本身跑多快同等重要。
- 他们的做法是「在生产中测试」：对同一份真实生产数据并行跑多套数据模型，用独立的 ClickHouse 服务并排比较，因为基数与分布因用户而异，「对一个用户有效的对另一个不一定」。
- compute-compute separation 让工作负载隔离：一个集群被打爆时另一个仍然空闲，可以继续为用户的 UI 提供查询，保护交互式查询不被摄入尖峰拖累。
- 最深的一课来自「可变性」——最初每个 span 允许多次事件写入、靠 `ReplacingMergeTree` 去重，精确数据要求读取时去重，加上巨表 join，共同推高了延迟；于是转向不可变模型。

## 导读

这篇文章是 Langfuse 从 Postgres 迁到 ClickHouse 一年后的「现场报告」，重点不在迁移本身，而在迁移之后才暴露出来的那类问题：当吞吐不再是瓶颈，瓶颈就转移到数据模型与访问模式的交互上。作者记录了三个具体教训——把主键透传到前端、用真实生产数据并行试新模型、用计算隔离保护交互式查询——以及一次从可变表到不可变宽表的返工。读完你能理解为什么「换一个更快的数据库」只解决了前半段问题，后半段要靠重新设计数据模型。

---

## 摘要

Langfuse 使用 ClickHouse Cloud，为规模化的、复杂的 agent 式 LLM 应用提供实时观测与分析。从 Postgres 迁移到 ClickHouse Cloud 后，查询延迟从分钟级降到近实时，同时支撑了快速增长的摄入量。即将完成的、向不可变宽表建模的转变，把内存占用降到约三分之一，并带来最多 20 倍的分析查询提速。

当 [Langfuse](https://langfuse.com/) 在 2025 年 3 月首次分享其[从 Postgres 到 ClickHouse 的历程](https://clickhouse.com/blog/langfuse-and-clickhouse-a-new-data-stack-for-modern-llm-applications)时，挑战是明确的。他们那个开源 LLM 工程平台已经超出了简单、对开发者友好的架构所能承载的范围，团队需要一个新的数据地基来跟上快速扩张的使用量。ClickHouse 成为了这个地基，让 Langfuse 能在不牺牲性能与灵活性的前提下，摄入和分析高出几个数量级的数据。

到了十月，在我们于阿姆斯特丹举办的 [Open House 路演](https://clickhouse.com/openhouse/amsterdam)上，焦点自然地转移了。[ClickHouse Cloud](https://clickhouse.com/cloud) 已经在生产环境运行，问题不再是「选哪个数据库」，而是 LLM 应用本身的形态正在如何变化，以及当那些曾经处理数百万条记录的系统突然要每月处理数十亿条时，什么东西会先崩。随着团队从相对简单的 RAG 工作流走向复杂的 agent 式系统，可观测性也必须同步演进。最要紧的瓶颈不再是那些显而易见的瓶颈。

接下来的内容是一份来自前线的现场报告，追踪 Langfuse 的数据模型、摄入模式、乃至 SDK 设计，是如何随着 LLM 应用不断成熟而被迫调整的。正如 Langfuse 联合创始人兼 CTO Max Deichmann 所说：「我们建造的，是给那些在做最复杂、最先进 agent 系统的工程团队用的可观测性。」

## 当 LLM 变复杂之后

在生产级 LLM 应用的早期，架构相对直白。用户查询进入检索系统，拿回几份文档，再把这些文档交给模型生成回复。这些 RAG 工作流简单到容易推理，也简单到容易观测。

但这份简单没维持多久。「人们意识到这不够，」Max 说。如果你想要更好的答案、更高的可靠性、或更丰富的行为，系统就必须做更多事。

随着团队追求更高质量的输出，他们走出了单次 prompt 的模式，转向会规划、迭代、并与外部工具交互的 agent 式系统。现在，一个 agent 可能会调用搜索 API、查询数据库、调用内部服务、重新评估自己的计划，然后在给出答案前把这个过程重复若干次。

一旦应用跨过这条线，可观测性就变成了另一回事。工程师不再只是问一个请求有没有成功。他们想知道 agent 是否调用了正确的工具、传了正确的参数、规划了正确的下一步。而且正如 Max 所说，「LLM 没有可预测的结果」，同样的输入可能导向不同的执行路径。

Langfuse 正是围绕这一现实构建的。「追踪是我们的核心，」Max 说。平台从大家熟悉的 trace 树起步，后来扩展到图视图——展示 agent 如何随时间在多个轮次与工具调用中推进——以及针对[大 prompt](https://langfuse.com/docs/prompt-management/overview)、completion 与业务级元数据的专门渲染。

从那里，Langfuse 又从单条 trace 走向了分析。团队想理解延迟、成本与质量在数千次乃至数百万次运行中如何演变。他们想比较 agent 的不同版本、用生产数据测试改动、观察行为随时间的变化。这就是 Langfuse 加入 datasets 这类工具的原因——它让用户把真实 trace 当作集成测试，并[并排评估不同 agent 版本](https://langfuse.com/docs/evaluation/overview)。

过去两年里，这个产品长成了一个完整的数据平台，并且从设计上就是开放的——有[公开 API](https://langfuse.com/docs/api-and-data-platform/features/public-api) 与导出路径，支撑起一个不断壮大的、构建越来越复杂 LLM 系统的团队生态。而所有这些活动都流经同一个地方：数据库。

## 从 Postgres 到 ClickHouse

Langfuse 之前的架构是刻意做简单的：JavaScript 与 Python SDK 把事件送进一个由 Postgres 支撑的单一容器。自托管很容易，团队也能在没有太多运维负担的情况下快速推进。即便如此，他们很清楚总有一天会长出这套配置。「我们一直知道这会发生，」Max 说。

到 2024 年 6 月，摄入量「暴涨」，IOPS 成本也跟着涨。团队跑着当时能拿到的最大实例，仍然不够。分析查询超时。摄入 API 慢到用户抱怨他们的 SDK 无法可靠地上报数据。作为单节点数据库，Postgres 还是一个可用性风险。「我们意识到必须换掉 Postgres，」他说，「或者至少把追踪数据搬到别的地方去。」

团队列了一张需求清单：用于分析查询的[列式存储](https://clickhouse.com/docs/faq/general/columnar-database)、极高的[插入吞吐](https://clickhouse.com/docs/best-practices/selecting-an-insert-strategy)、[多个读写节点](https://clickhouse.com/docs/academic_overview)，以及 [SQL](https://clickhouse.com/docs/sql-reference)，让用户能低延迟地自由切分数据。由于 Langfuse 是开源的、且被广泛自托管，数据库还必须能在任何地方以 OSS 许可证部署。ClickHouse 满足了所有这些条件。

他们用 [SDK](https://langfuse.com/docs/observability/sdk/overview) 与 [OTel endpoint](https://langfuse.com/integrations/native/opentelemetry) 把事件送进 Redis 队列和 S3，由异步 worker 处理这些事件，ClickHouse 居中作为分析引擎，搭出了新的管道。「它在极高流量下表现得出乎意料地好，」Max 说。

![Langfuse Issue 1225.jpg](https://clickhouse.com/uploads/Langfuse_Issue_1225_f20eeb99d8.jpg)

Langfuse 的摄入管道：SDK 事件经队列与存储流入 ClickHouse。

转折点来得很安静。「某个周六下午，我决定扳一下开关，开始从 ClickHouse 读数据，」Max 回忆道。效果立竿见影。「在 Postgres 上是分钟级，我一扳过去，延迟立刻就掉下来了。」团队就那次架构转变写了一篇详尽的[博客文章](https://langfuse.com/blog/2024-12-langfuse-v3-infrastructure-evolution)。

接下来的一年里，系统随着采用量增长继续扩展。那些曾经显示出巨大摄入尖峰的图表，现在几乎看不出波动。「当时很大的量，现在显得很小，」Max 说。「ClickHouse 一直服务得非常好。」

当数据库不再是瓶颈，新问题就冒出来了：「我们的下一步是什么？」Max 问。「今天看到的瓶颈在哪里？」

## 规模化之后学到的

正如 Max 在 Open House 分享的，在 ClickHouse 上运行 Langfuse 暴露出一类新问题：它们与原始吞吐关系不大，更多关乎数据模型和访问模式如何与真实使用方式相互作用。

早期的教训之一是，性能不会停在数据库边界上。团队认识到把[主键](https://clickhouse.com/docs/best-practices/choosing-a-primary-key)——尤其是时间戳——透传到前端状态里的重要性，从而确保每一条打到 ClickHouse 的查询都尽可能有选择性。查询在形状上的小选择，往往和数据库本身跑多快一样重要。

> 💡 **译注**：为什么 ClickHouse 里「时间戳透传到前端」这么关键？因为主键（排序键）决定数据在磁盘上的物理顺序，而 ClickHouse 的稀疏索引只记录每个 granule 的第一行。查询里带上时间范围，引擎就能把读取范围收窄到少数几个 granule；如果前端翻页时把时间上下文丢了、只按 `trace_id` 或偏移量翻页，同样的界面动作就会变成在整个时间轴上全量扫描。换句话说，分页与筛选条件的设计直接决定了索引能不能用上——这不是数据库调优，而是 API 与前端状态设计的约束。

另一个教训是保持怀疑。Langfuse 不再假设一套数据模型能适用于所有人，而是在独立的 ClickHouse 服务里起替代模型，用真实生产数据并排测试。由于用户可以摄入几乎任何东西，基数与分布差异极大。「在生产中测试，」Max 建议道。「对一个用户有效的，对另一个不一定。」

他们还认识到了隔离工作负载的价值。「[compute-compute separation](https://clickhouse.com/blog/introducing-warehouses-compute-compute-separation-in-clickhouse-cloud) 对我们非常有用，」Max 说。「如果一个 ClickHouse 集群被压得很惨，另一个还是轻松的，可以继续为用户提供 UI。」这种隔离让性能更可预测，也帮助交互式查询免受摄入尖峰的冲击。

不过，最难的教训来自可变性与 join。Langfuse 最初的设计允许 SDK 对同一个 span 发出多次事件：一次立即记录模型与输入，另一次稍后带着输出与成本到达。这种行为符合用户对 LLM 系统的预期——调用可能耗时，团队希望事情一发生就能看到——但它把 Langfuse 推向了可变表与频繁去重。

Max 说，[ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree) 对此可以是个「很棒」的方案，但有取舍。「如果你想要非常精确的数据，就必须在每次读取数据时去重。」同时，在庞大的 trace 表与 span 表之间频繁 join 也带来了自身压力，随着用量增长不断推高查询复杂度与延迟。

所有这些让 Max 退后一步发问：「我们为什么会有可变数据？我们为什么要更新？因为传统可观测性系统里，人们是不更新的。」这些问题成了一个转折点，重塑了 Langfuse 在规模化下对 agent 行为与可观测性的建模方式。

{{< figure src="/images/posts/clickhouse/blog-0617-langfuse-llm-analytics/01-mutable-to-immutable.svg" caption="从可变到不可变：旧模型按 span 多次写入、靠读取时去重并与巨表 join；新模型把 trace 与 span 压进一张不可变宽表，元数据直接内联，用冗余换取无 join 读取。" >}}

## 唯一的不可变之路

对 Langfuse 来说，答案在于用户预期的变化。虽然局部更新曾经重要，「现在人们更关心 agent 的整体表现，而不是单次调用」，Max 说。这一转变让新模型成为可能。

今天，Langfuse 正在转向一张宽而不可变的 observations 表（称为「Events」表），把 trace 级与 span 级的数据收拢进同一个结构。像 user ID、session ID 这类元数据被直接传播进这张表，使查询不必 join 就容易得多。

按照 Max 先前的建议，团队没有把这当成理论上的改进。「我们在生产里测试了这张新表，」他说。与旧方案相比，新模型带来了约三倍的内存占用下降，以及最多 20 倍的查询提速。

现在的问题是，Max 说，「我们怎么走到那一步？」数千个部署仍依赖每次 span 发多个事件的旧 SDK。Langfuse 不能强迫所有人升级。于是团队在跑后台任务，把历史数据回填进新 schema，而较新的 SDK 则直接写入不可变表。

这是一次渐进式过渡，但也是刻意的。「这会帮我们的用户在 UI 和 API 上都获得非常低的延迟，」Max 说。

一年前，ClickHouse 帮 Langfuse 摆脱了单节点数据库的限制。接下来发生的事更微妙：去掉数据模型里隐藏的税费、让摄入方式与用户理解 agent 的方式对齐、并在 LLM 应用演进的同时持续重塑系统。

正如 Max 在阿姆斯特丹所表明的，扩容与其说是一个目的地，不如说是一个移动的靶子。有了 ClickHouse Cloud，Langfuse 有了随这个靶子一起移动的数据地基。

## Langfuse 加入 ClickHouse

在这篇故事起草之后，[我们宣布 ClickHouse 已收购 Langfuse](https://clickhouse.com/blog/clickhouse-acquires-langfuse-open-source-llm-observability)，进一步加深了 Langfuse 的 LLM 可观测性平台与 ClickHouse 分析能力之间的集成。

为 agent 式系统扩容可观测性的故事还在继续——现在是在同一个屋檐下了。

---

## 想让团队的数据运营也扩起来？

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-51-looking-to-scale-your-team-s-data-operations-sign-up&utm_blogctaid=51)

---

## 总结

- **换数据库只解决前半段问题**：Postgres 时代的瓶颈是吞吐与超时，ClickHouse 让延迟「一扳开关就掉下来」；但一年后新的瓶颈变成了数据模型与访问模式的交互——这部分只能靠重新建模解决。
- **「在生产中测试」是应对基数不确定的务实手段**：LLM 遥测的 key 分布因用户而异，无法靠离线基准选对模型；起独立的 ClickHouse 服务、用真实数据并排跑，是唯一可靠的验证方式。
- **去重的成本被低估了**：`ReplacingMergeTree` 让「可变」看起来免费，但精确性要求每次读取都去重，再叠加 trace 表与 span 表的巨表 join，延迟会随用量增长复利上升。
- **不可变宽表是用冗余换读取路径**：把 trace 与 span 收拢成一张表、把 user/session ID 直接内联，等于放弃了规范化，换来「无需 join」——实测内存降到 1/3、查询快最多 20 倍。
- **渐进式迁移是这类改造的默认答案**：数千个部署跑着旧 SDK，不能强推升级，只能让新 SDK 直写新表、后台任务回填历史数据，两条路径并行一段时间。
- **计算隔离是保护交互式查询的低成本手段**：一个集群被摄入压满时，另一个仍能服务 UI；这类隔离不提升峰值性能，但显著改善延迟的可预测性。

# AI 生成的 ClickHouse schema 并不总是完美（暂时还不）

> 原文标题：AI doesn’t always generate perfect ClickHouse schemas (yet)
> 原文链接：https://clickhouse.com/blog/ai-generated-clickhouse-schemas-mistakes-and-advice
> 发布日期：2026-03-08
> 原文作者：Al Brown

---

## 核心要点

- LLM 生成的 ClickHouse DDL 通常**语法全对、也能跑**，但会默认给你一堆提前预支的复杂度：自定义分区、每列套 CODEC、一上来就加 PROJECTION。
- 最常见的识别特征是**自定义分区**——在 ClickHouse 里分区首先是**数据管理**特性，不是查询优化特性，为查询加速而分区通常是错的。
- `OPTIMIZE TABLE ... FINAL` 会绕过正常的 part 大小限制（OSS 与 Cloud 都一样），产出可能是 TB 级的超大 part，**不可逆**，并会让后续 mutation（加列、加索引）失败。
- 增量物化视图在源表**每次插入时**都会触发，MV 的数量直接叠在写入路径上：从 5 个涨到 15 个之后，瓶颈会从读端转移到写端。
- Projections 在几百 GB 规模很舒服，但表涨到 **5–10 TB 以上**后，查询期对所有 projection 做 mark count 评估本身要花 **1–2 秒**，无论最终是否用到那个 projection。
- 动态键路径的数据应该把 `max_dynamic_paths` 设为 **0**（退化成桶化 map），而不是把它抬到几千几万；半结构化数据才该用 JSON 类型并点名物理子列。

## 导读

这篇文章回答一个很实际的问题：让 LLM 帮你设计 ClickHouse 表，它会给出什么，你该信到什么程度。作者 Al Brown 来自 ClickHouse 的 Solutions Architecture 团队，把几十个客户现场反复出现的五类错误摊开讲：为查询速度分区、用 `OPTIMIZE ... FINAL` 强推去重、物化视图泛滥、JSON 列配置不当、以及在小规模验证过就上生产结果不 scale 的投影。每一类都给了「场景 → 为什么错 → 该怎么办」的三段式，并且明确指出这些选择本身都不是错的，错在**在没看到真实负载之前就做了**。文章后半段解释了这种现象的成因——LLM 偏好确定性而非权衡——并给出了一套可操作的协作方式。读完你应该能判断：手上这份 AI 生成的 DDL 里，哪几行是可以先删掉的。

---

问任何一个 LLM 为实时事件分析设计一张 ClickHouse 表，你经常会得到类似这样的东西：

```sql
CREATE TABLE events
(
    event_id UUID,
    user_id UInt64 CODEC(Delta, ZSTD(3)),
    event_type LowCardinality(String),
    timestamp DateTime64(3) CODEC(DoubleDelta, ZSTD(1)),
    properties JSON,
    session_id String CODEC(ZSTD(3)),
    page_url String CODEC(ZSTD(5)),
    duration_ms UInt32 CODEC(T64, ZSTD(3))
)
ENGINE = ReplacingMergeTree(timestamp)
PARTITION BY toYYYYMM(timestamp)
ORDER BY (event_type, user_id, timestamp)
SETTINGS index_granularity = 4096

-- Projection for user-level queries
ALTER TABLE events ADD PROJECTION user_events
(
    SELECT * ORDER BY (user_id, timestamp)
);
```

乍看之下挺合理。语法正确，用上了 ClickHouse 特有的功能。你*完全可以*把它直接丢进生产。

但这份 schema 里有很多选择可能并不适合你：

* **自定义分区**。这是 AI 生成 schema 最常见、也最明显的信号。ClickHouse 里的分区主要是一个数据管理特性，不是查询优化特性。
* **给每一列都套自定义 codec**。ClickHouse 的默认压缩已经很好了，对大多数用户来说就是最合适的。列级 codec 调优是那种「等你确定真的需要」时才做的事。
* **一个复制了整张表大部分内容的 projection**。Projection 是个强大的特性，但在规模上它带着真实成本，我们后面会讲。在上线第一天、还没见过生产查询模式之前就加一个，是典型的过度优化。

这些选择本身没有一个是错的，你最终可能*在某个时刻*会用到它们。但你也很可能*永远*不需要。而这正是 LLM 会把你带偏的地方。它们很聪明，但有时候会想*太聪明*。

正确的做法几乎总是相反的：从一张基础表、一个合理的 `ORDER BY`、默认压缩、不分区、不加 projection 开始。跑你真实的工作负载。测量。然后在数据告诉你需要的地方再加复杂度。[ClickHouse Agent Skills](https://github.com/ClickHouse/agent-skills) 可以在确实需要的时候，帮 LLM 做对选择。

这篇文章梳理我们在 AI 生成 ClickHouse schema 时见到的常见陷阱，素材来自与 Solutions Architecture 团队的真实对话，以及几十个客户项目中的模式。

{{< figure src="/images/posts/clickhouse/blog-0067-ai-generated-clickhouse-schemas-mistakes-and-advice/01-compare.svg" caption="同一个需求，左边是 LLM 偏好的「全都加上」，右边是官方推荐的「先留白」：分区的职责是数据生命周期管理，codec 和 projection 是测量之后的优化手段，动态键路径则应该主动关掉物理子列。" >}}

## 常见错误

### 1. 为查询速度而分区

**场景：** 用户问自己的 LLM「怎么让这条查询更快」，LLM 建议按一个常被过滤的列做分区。

除非是小众场景或极端规模，这通常是错的。

ClickHouse 里的分区被设计成一个数据管理特性。如果你非常小心地分区，它*确实能*加速查询，但这不是它的主要用途，而且收益也不是免费的。

在少数情况下，按某个维度字段分区对性能是有意义的，ClickHouse 的 Solutions Architects 偶尔也会向用户推荐。但他们这么做的时候，会把所有权衡都摆出来：

* 你需要更关注插入数据的方式，确保插入与分区策略对齐——可能要在插入前预排序，或者攒更大的批次。
* 它会影响其他操作：你怎么处理 TTL、怎么考虑 merge、怎么监控 part 数量
* 如果你[按高基数字段分区](https://clickhouse.com/docs/best-practices/choosing-a-partitioning-key)，可能撞上 part 数量爆炸，让整体性能全面下降。

> 我最近帮一个客户把端用户查询延迟降 200 毫秒。他们的查询很复杂、规模极大。我们已经调过 `ORDER BY`、查询和数据类型，分区是最后一张牌。我不得不解释：「这会彻底改变你管理这张表的方式。但如果你确实需要那额外的 200 毫秒，这就是代价。」我只在别的路都走完之后才提这个建议。——Jack Borthwick，Solutions Architect

**该怎么做：**[先优化你的 `ORDER BY` 键](https://clickhouse.com/docs/best-practices/choosing-a-primary-key)。ClickHouse 里大部分查询性能都来自这里。分区应该由数据生命周期需求驱动（丢弃旧数据、管理保留期），而不是查询速度。

### 2. OPTIMIZE TABLE ... FINAL

**场景：** 用户用 `ReplacingMergeTree` 处理去重。插入数据后发现查询结果里还有重复。这是预期行为，因为 ClickHouse 是在后台 merge 时去重，而不是插入时。于是他们问 LLM：「怎么在 ClickHouse 里强制去重？」

LLM 回答：跑 `OPTIMIZE TABLE ... FINAL`。

这会强制 ClickHouse 尽可能激进地把某个分区里的所有 part 合并下去。它**绕过正常的 part 大小限制**，包括你在服务或集群上设置的限制。OSS 和 Cloud 都是如此。

结果是，你最终可能得到体积极其夸张的 part，甚至可能是 TB 级。这是不可逆的，你没办法把那些 part 再拆回去。

下游的后果可能比原问题更糟：它会让后续 mutation 失败。如果你之后想加一列或加一个索引，ClickHouse 需要重写那些超大 part，而那些操作可能会挂掉。

**该怎么做：** 如果你需要在 merge 完成之前读到去重后的数据，[在 `SELECT` 查询里用 `FINAL` 关键字](https://clickhouse.com/docs/guides/replacing-merge-tree)。要理解：物化去重在设计上就是最终一致的，ClickHouse 会在后台 merge 并去重。

> 💡 **译注**：`OPTIMIZE ... FINAL` 之所以危险，是因为它把「合并」这个后台异步、按大小限制渐进收敛的机制，改成了「立刻、越界、不可回退」的一次性动作。常规 merge 会把大 part 控制在 `max_bytes_to_merge_at_max_space_in_pool` 之类限制之内，保证单次 merge 的内存与 IO 可控；`FINAL` 则刻意跳过这些保护，好让单个分区被彻底合并成一个 part。问题在于 part 一旦变成几 TB，后续任何需要重写它的操作（`ALTER TABLE ... ADD COLUMN`、加跳过索引、mutation）都得在这个巨大的粒度上做，很容易超时或 OOM，而且没有「往回拆」的路径。所以遇到重复行的正确直觉是：读路径加 `FINAL`，或者查询时用 `argMax` 去重，而不是在写路径上强推物理合并。

### 3. 物化视图泛滥

**场景：** 用户有五种慢查询形态。他们让 LLM 逐个优化。LLM 为每一个创建一个增量物化视图。于是用户有了五个 MV。一个月后，他们有了十五个。最终，写入端付出代价，变得太慢。

物化视图是优化查询的强大方式，但它们不是免费的。每一个增量物化视图都会在源表的**每一次插入**时触发，也就是说 MV 越多，ClickHouse 在一次插入中要做的工作就越多。

我们经常看到用户最终陷入一大堆互相缠绕的表：不同的引擎、物化视图、可刷新物化视图，以及互不兼容的下游特性——因为 LLM 试图孤立地解决每一个问题，却不理解整体架构。

通常这套东西乱到连用户自己都看不懂。第一步永远是同一个：把每一张表、每一个视图、每一条依赖都画出来，搞清楚每一块到底在干什么。我们经常发现整条流水线里有些分支要么坏了，要么是冗余的。

**该怎么做：** 从零个物化视图开始。对着基表跑你的查询。Profile 它们。当你发现某种查询形态确实无法从基表以可接受的延迟被服务时，加**一个** MV，并测量它对写入的影响。把每个 MV 都当成你在每次插入时要付的一笔成本。

### 4. JSON 列配置不当

**场景：** 用户的数据完全非结构化，键是动态的。LLM 建议用 ClickHouse 的 JSON 类型。用户插入的数据变异性无界，结果产生了成千上万个唯一的键路径。

[ClickHouse 的 JSON 类型很强大，能让你在半结构化数据上构建高性能分析](https://clickhouse.com/blog/json-data-type-gets-even-better)，即使你的数据有成千上万个键路径。但是，它必须按数据的性质来恰当使用。

在底层，ClickHouse 会为你的键路径创建物理子列，上限由一个设定控制（`max_dynamic_paths`，默认 = 1000）。当这些键路径很常见、你很可能会在分析里用到那些列时，用物理子列是合理的。

但是，如果你的数据是真的动态——用户自定义属性、变动的 schema、不可预测的字段——你就可能造出几百个持久列，它们大多是空的、从来没被查询过。或者更糟：为了容纳它们而把 `max_dynamic_paths` 抬到几万。

JSON 类型在两种情况下都能有效使用，但用法必须不同。我们看到 LLM 很少为任一场景应用恰当的设置。

**该怎么做：** 如果你的数据高度动态、键路径不可预测，把 `max_dynamic_paths` 设为 0。这样你得到的是一个桶化的 map 类型、没有持久子列，对于不需要按键做列式访问的数据来说效果很好。**不要**把 `max_dynamic_paths` 抬到几千的量级。

如果你的数据是半结构化的、常用键路径的数量可控，那就用 JSON 类型，并点名哪些特定字段应该被存成物理子列。如果你的数据是半结构化的、但确实有成千上万个常用键路径，去看看 [JSON 类型里的**高级序列化格式**](https://clickhouse.com/blog/json-data-type-gets-even-better#advanced-shared-data)。注意不同的序列化格式各有自己的权衡，尤其是在写入性能方面。

### 5. 不 scale 的 projections

**场景：** 用户需要以不同的排序需求服务查询。LLM 建议加 projections。在开发规模下——也许几百 GB——这工作得很漂亮。但当表增长到 5–10+ TB 时，延迟会飙升。

在查询时，ClickHouse 会评估所有 projection 上的 mark count，以选出对这条查询最优的那一个。随着数据增长，这个评估本身变得昂贵。一个在小规模帮你省了时间的 projection，在大规模下可能给**每一条查询**增加一到两秒的延迟，无论那个 projection 最终是否被用到。

**该怎么做：** Projection 在合适的规模、合适的用例下是个很好的特性。如果你处理的是几 TB 以下的数据，并且有明确定义的替代查询形态，它们是个好选择。如果你的数据正在往 5–10 TB 增长或已经超过，那在用它们之前，先用生产规模的数据显式测一下 projection 的性能。

## 优化需要分寸感

当一位有经验的工程师面对一个复杂的数据问题——比如说，从 Postgres 反规范化数据，同时处理去重和跨表 join——他们很少给你「那个答案」。他们给你三四个选项，每个都有自己的权衡。也许选项 A 给你更快的查询但更慢的写入。选项 B 简化了流水线但需要更多硬件。选项 C 解耦了系统但增加了运维复杂度。他们把选项摆出来，然后说：挑那个适合你业务的。

LLM 偏爱确定性胜过分寸感。它们很少说「看情况」，也很少把权衡摆出来。

每一个被广泛采用的系统都有这个难题：外面有大量内容覆盖基础——教程、入门指南、最佳实践。也有覆盖高级主题的内容，但通常更少。LLM 在这些内容上训练，把基础部分基本搞对了。但在「广泛适用的最佳实践内容」和「适用于你具体场景的特定高级指导」之间，存在一个陡峭的断崖。于是 LLM 只能做它唯一能做的事：把通用建议套到你的处境上，而不知道这到底对不对。

存在一条前沿，越过之后 LLM 实际上就是在猜，而它永远不会告诉你自己什么时候越过去了。

## 我们对你 LLM 工作流的建议

这些都不意味着你应该停止用 LLM 处理 ClickHouse。对于起步、写查询、理解基本概念，它们是真心的加速器。以下是如何充分利用它们，又不至于掉进上面描述的那些处境。

**从简单开始，用复杂度换来的东西得自己挣。** 你最初的 schema 应该是无聊的：一个 `MergeTree`（如果需要去重就是 `ReplacingMergeTree`）、一个选得好的 `ORDER BY`、默认压缩、不分区、不加 projection、不加 MV。只在你测量过真实工作负载、并定位到具体瓶颈之后，才加复杂度。

**和你的 LLM 一起理解它的选择。** 如果 LLM 生成的 schema 里有些细节你不能立刻判断对错，就问它为什么这么选。这一举两得：它能在问题到生产之前把问题截住，同时也在建立你自己对这套即将上线的系统的理解。把 LLM 当成一个可以反复诘问的陪练，直到你理解 DDL 里的每一个决定。

**知道什么时候该找人类。** 如果你在从 Postgres 反规范化数据、处理复杂的去重、在写入时 join 表，或者在多 TB 规模上工作——停下来，找专家意见。互联网上还没有足够的模式让 LLM 可靠地解决这类问题。这不是在贬低这项技术，这只是训练数据的现状。

---

## 今天就开始

ClickHouse Cloud 用户可以接触到 ClickHouse 专家团队，包括 ClickHouse 的原始作者。用 AI 来提速，在需要时依靠 ClickHouse 的支持。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-93-get-started-today-sign-up&utm_blogctaid=93)

---

## 未来是协作的

我们预计会有越来越多的工程师使用 AI agent 来设计和运维他们的数据库。这是个不可避免的趋势，总体而言也是好事。LLM 会变得更强。会有更多 ClickHouse 相关的内容供它们训练。它们能可靠处理的前沿会不断向前推进。

但在今天，此刻，在 LLM 能自信生成的东西与在生产规模下真正能跑的东西之间，存在一道有意义的鸿沟。本文里的那些坑就住在这道鸿沟里。在它合拢之前，人类仍然需要在验证 AI 输出上扮演关键角色——尤其是那些复杂的、高风险的、依赖规模的决策，它们决定你的产品能跑起来还是会垮掉。

用 AI 来提速。用人类判断来走对方向。

## 总结

- **先删再谈**：拿到一份 AI 生成的 ClickHouse DDL，第一件事是把自定义分区、逐列 codec、以及第一天上线的 projection 删掉，跑一遍真实负载再决定要不要加回来。这三样加起来通常正是「看起来专业」与「实际划算」分岔的地方。
- **分区的职责要摆正**：它是数据生命周期管理（丢旧数据、管保留期）的工具，不是查询加速器。真要靠分区省 200 毫秒，代价是插入方式、TTL、merge 和 part 数监控全部跟着变复杂。
- **`OPTIMIZE ... FINAL` 属于不可逆操作**：它绕过 part 大小限制，能造出 TB 级、拆不回去的 part，并连带让后续 `ALTER` 失败。需要去重读就用 `SELECT ... FINAL`，接受最终一致的语义。
- **物化视图按「写入税」计价**：每个增量 MV 都在源表每次插入时触发，MV 数量最终会反噬写入。改成「零 MV → profile 基表 → 只加那一个确实需要的」。
- **JSON 的两种形态别用反**：真动态、键路径不可预测 → `max_dynamic_paths = 0`（桶化 map，无持久子列）；半结构化且常用键有限 → 保留 JSON 类型并点名物理子列。把上限抬到几万是最坏的做法。
- **规模是唯一可信的裁判**：projection 在几百 GB 下很甜，到 5–10 TB 之后光是查询期评估 mark count 就要 1–2 秒。凡是依赖规模的决策，都必须用生产规模数据先验证。

# 你的 AI SRE 需要的是更好的可观测性，而不是更大的模型

> 原文标题：Your AI SRE needs better observability, not bigger models.
> 原文链接：https://clickhouse.com/blog/ai-sre-observability-architecture
> 发布日期：2026-07-14
> 原文作者：Manveer Chawla

---

## 核心要点

- AI SRE 失败的原因是**缺数据**，而不是缺智商：多数 copilot 基于保留期只有 7–14 天、丢掉了高基数维度、查询要几秒到几分钟的老式可观测性栈，因此定位不了根因。
- 一次事故调查里，模型平均要跑 **6–27 条 SQL**；如果每条查询耗时 20–30 秒，反馈回路直接崩掉——基于 per-query 计费的平台还会让成本失控。
- ClickHouse 的三个特性把这个问题从根上解决：列存压缩带来 **10–15 倍**存储节省（换更长保留期）、稀疏主键容忍十亿级唯一值、向量化执行把十亿行扫描压到亚秒级，并且只用标准 SQL。
- 一个可用的 AI SRE = **LLM + SQL + 可观测性数据基座 + 上下文层**；上下文层包括部署记录、服务拓扑、事故历史与散落在 Slack 里的「部落知识」。
- 定位是「AI 负责搜，人负责决定」（Human-in-the-Loop）：AI 把调查从第 1 页推进到第 5 页，避免自动修复带来的风险。
- 同一份数据基座还能向前延伸：合并前风险分析、主动模式检测、按客户真实痛感排序可靠性工作，让组织从「救火更快」走向「火更少」。

## 导读

文章从一个凌晨 2:13 的误判开场：copilot 信誓旦旦说「checkout 错误率上升是因为 Payment 变慢」，二十分钟后才发现真正的元凶是一个坏的 feature flag。作者做过 Confluent 的平台与存储团队，把可用性 SLA 从 99.9% 推到 99.95%，他的观察是：**修复动作往往只要几分钟，难的是搞清根因**。他据此论证，AI SRE 真正的瓶颈不是模型能力，而是它脚下的数据基座——保留期太短、维度被裁、查询太慢、按查询计费。文章给出了一套以 ClickHouse 为核心的参考架构和上下文层设计，并区分了「摄入」与「联邦」两种上下文获取方式。读完你能判断自己的 AI SRE 项目卡在哪一层，以及该先换模型还是先换数据库。

---

凌晨 2:13。

你的 AI SRE copilot 给出了一个很有把握的答案：「checkout 的错误率上升，是因为 Payment 服务变慢。」

二十分钟后，你发现真正的原因是某个 feature flag 的灰度发布出了问题。这个「copilot」只是在给你的仪表盘做旁白。那不叫 copilot，那是给你的图表套了个聊天界面。

AI SRE 工具曾承诺要彻底改变事故响应。然而大多数实现令人失望。它们都是把 LLM 指向可观测性数据，然后试图解释什么坏了、为什么坏。这条路走不通。

当年我在 Confluent 带领平台与存储团队、把[可用性 SLA 从 99.9% 推到 99.95%](https://www.confluent.io/blog/making-apache-kafka-10x-more-reliable/) 时，对事故学到了一些反直觉的东西。绝大部分事故最终都归结为三种粗糙的修正动作之一：回滚一个坏变更、重启一个不健康的组件、或者扩容以吸收负载。

执行修复通常只需几分钟。难的是弄清根因。

问题究竟是一个坏配置、一个吵闹的邻居、一次控制面死锁，还是一次隐蔽的存储回归？回答这个问题需要一次真正的调查，而不只是照着 runbook 走。

很多 AI SRE 工具在这里就不行了。它们偏向自动修复，或者把自己包装成自愈系统——这在大多数真实环境里既冒险又没必要。另一些工具则更侧重关联、摘要和告警降噪。

这两条路线都撞上同一个约束：它们试图在一个并非为 AI 优先调查而设计的可观测性基座之上做规模化推理。结果就是大多数 AI SRE 产品表现平平。

说实话，目标并不是造一个帮你重启数据库的机器人。AI SRE 是一个调查者，它分析数据，让值班的人类来做决定。

> AI 负责搜索，人负责决定。

这种人机协同（Human-in-the-Loop）的做法解决了真正的瓶颈——理解耗时（Mean Time to Understand，MTTU）——同时避开了自动修复的风险。

ClickHouse 工程团队最近测试了前沿模型能否从真实可观测性数据中[自主定位根因](https://clickhouse.com/blog/llm-observability-challenge)。结论既让人不舒服也有用：即使能访问详细的遥测数据，连 GPT-5 也无法可靠做到。真正的约束是：

> 「瓶颈不在模型智商，而在于缺失的上下文、薄弱的依据，以及没有领域专精。」

限制因素是数据基座，不是 LLM。模型能读日志和指标，但它们看到的是很短的保留窗口、残缺的维度、碎片化的上下文。它们是在部分信息上做推理。

我现在把这个问题的思考分成两层。第一层，搭建一个真正能捕获 AI 调查者所需信息的可观测性基座，且经济性和查询画像要合适。第二层，把 AI 用在它擅长的地方：减少关联、模式匹配和叙述上的耗时，而把动作的控制权留给工程师。

本文说明如何填补这个缺口：在一个[扎实的可观测性基座](https://clickhouse.com/resources/engineering/best-open-source-observability-solutions)之上，为值班工程师构建一个 AI SRE copilot。

## AI SRE 工具在生产环境失败的四个原因

很多 AI SRE 产品只是在更老的可观测性平台之上加的一层薄壳。它们继承了那些系统的经济性与架构约束，于是以三种可预测的方式撞上同一块天花板。

### 问题 1：保留期问题

大多数围绕「搜索优先、倒排索引」架构成长起来的传统可观测性平台，主要按摄入量计费。在规模化场景下，这种定价模型把团队逼向激进的短保留期。团队通常只保留 7 到 14 天日志，粗粒度指标稍长一些。虽然他们可能在「冷层」里保留更老的数据，但这些冷层很少能提供 agent 式分析所需的查询访问时间。

对一个 AI SRE copilot 来说，短保留期等于抹掉了历史记忆。一个模型在调查今天的 checkout 故障时，看不到六周前一次类似部署后出现过同样的模式，因为那些日志已经不存在了。

季节性规律、罕见边界情况、长尾事故，全都变成看不见的东西。

从可靠性角度看，每一起事故都像第一次发生。模型无法从组织自身的历史里学习，而再多的 prompt engineering 也修不好缺失的数据。

> 如果你的日志记不住两周以前的事，你的 AI SRE 也记不住。

### 问题 2：[基数问题](https://clickhouse.com/resources/engineering/high-cardinality-slow-observability-challenge)

为了在搜索优先的系统里控制成本和性能，团队通常会丢掉高基数维度。用户 ID、会话 ID、请求 ID、细粒度错误码、精细标签，往往被删除，因为在倒排索引引擎里它们会撑大索引、拖慢查询。

而这些字段恰恰是 AI SRE 做事件关联时最需要的。

黄金信号——延迟、流量、错误、饱和度——给了 SRE 一个起点，但根因分析需要更深入。它通常要把症状关联到特定的用户子集、区域、部署或 feature flag。如果这些维度没被存下来，模型只能看到聚合曲线和笼统的错误消息。它能说出错误率上升了，但答不出是哪些客户、哪次变更、沿哪条路径。

#### 全栈盲区

在 Confluent，基数问题叠加栈的复杂度，演变成一种更痛苦的模式。我们的架构里有数据面、控制面，以及底下的云基础设施层。极少数工程师——可能全公司就那么几个人——对「一次磁盘延迟抖动如何一路波及数据层的持久性」有完整的心智模型。这正是数据库 SRE 这个角色变得关键的地方：他既懂基础设施层又懂数据层，能在事故横跨两层时把缺口补上。

事故响应常常变成一个人类协调问题。我们经常为了还原一幅完整图景，把五个不同团队拉进同一个电话。每个团队在自己的工具里看到的都只是指标和日志的一个切片，真正的诊断发生在人们脑子里和临时对话中。

只有当所有层的数据都放在同一个地方，AI SRE 才能弥合这个缺口。

当控制面、数据面、云指标和应用遥测全部落在 ClickHouse 里，copilot 就没有团队边界了。它能让一个请求从负载均衡器穿过 API 层一路追到磁盘，跨过人类在紧张故障期间很难跨越的可见性缺口。

### 问题 3：查询速度问题

在 ClickHouse 的[实验](https://clickhouse.com/blog/llm-observability-challenge)里，团队量化了 AI agent 在事故期间的真实行为。AI SRE 是在一个循环里工作的：形成假设、查询数据、修正理解、再查询。随着模型迭代，每次调查涉及 **6 到 27 条**数据库查询。

一个现实的工作流长这样：

1. 查看受影响服务近期的错误。
2. 按版本和区域拆解错误。
3. 与部署记录和 feature flag 交叉比对。
4. 拉取最慢端点的 trace。
5. 与客户影响或业务指标做 join。

如果每条查询在老式可观测性平台上要 20 到 30 秒，反馈回路就崩了。当每一步都要等几分钟拿数据时，AI 驱动的工作流会慢得令人痛苦。运维工程师用原生仪表盘永远更快。

### 问题 4：按查询收费的税

人类分析师和 AI agent 的调查方式完全不同。人类写一条或几条查询，等结果，然后审视数据。

AI agent 进入「思维链」循环，短时间内最多打出 27 条查询，用来梳理依赖、检查离群点、验证假设。

如果你的可观测性数据放在按查询计费的方案或数据库里（比如 [New Relic](https://clickhouse.com/resources/engineering/new-relic-alternatives#what-are-the-hidden-costs-of-new-relics-walled-garden) 或 [BigQuery](https://cloud.google.com/bigquery/pricing?hl=en)），你的 AI agent 会把预算烧穿。如果你用的是有严格并发限制的传统数据库，agent 花在查询队列里等待的时间会多于真正解决问题的时间。

这就引出核心限制：很多 AI SRE 工具试图在并非为「高吞吐、高基数、长保留期分析查询」设计的平台之上做规模化推理。没有任何 prompt 或微调能完全弥补一个存不下、也供不上 copilot 真正所需数据的存储层。

> 你没法靠「上 AI」来绕过存储与查询问题。

---

## 立即上手

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 $300 免费额度。

[立即注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1305-get-started-today-sign-up&utm_blogctaid=1305)

---

## 为什么 ClickHouse 是构建 AI SRE Copilot 的正确数据库

ClickHouse 从根上解决三个问题：存储成本、高基数性能、查询延迟。

在可观测性负载上，以 ClickHouse 为核心数据引擎的现代可观测性方案（例如 [ClickStack](https://clickhouse.com/cloud/clickstack)）相比基于倒排索引的传统可观测性平台，通常能做到数量级的提升。

从高层看，差异是这样的：

| 数据问题 | 基于倒排索引的传统可观测性栈 | 基于 ClickHouse 的可观测性 |
|:---:|:---:|:---:|
| 保留期 | 完整日志 7–14 天，之后激进采样或 rollup | 在 PB 级规模下保留数月的全保真日志、指标和 trace |
| 基数 | 为控制索引大小而丢弃或预聚合高基数维度 | 原生支持十亿级唯一值，靠稀疏索引与压缩 |
| 查询速度 | 多维聚合需要几秒到几分钟 | 典型事故查询在十亿行上做亚秒级扫描与聚合 |
| LLM 兼容性 | 专有 DSL 需要 few-shot 提示或微调 | 标准 SQL，零样本即可用 |

经济性来自架构，而不是营销话术。

**列存与压缩 = 更长的记忆。** 机器生成的日志和指标按列存储时压缩率极高。真实部署中，相同的原始遥测体量，相比倒排索引引擎常见能省下 [10 到 15 倍存储](https://clickhouse.com/use-cases/observability)。这个差额直接转化为更长的保留窗口、更多可供 copilot 使用的历史。关于原始事件存储与预聚合指标在可观测性中的对比，参见[指标的时代结束了吗？](https://clickhouse.com/blog/is-it-over-for-metrics-in-observability)。

**面向分析查询的向量化执行 = copilot 的反馈回路保持交互性。** 事故查询依赖聚合、过滤和时间范围。ClickHouse 在[压缩数据上以紧凑的向量化循环](https://clickhouse.com/docs/academic_overview)执行这些操作。在现代硬件上，它能在几毫秒内扫描并聚合十亿行，即使模型连打几十条查询，AI 反馈回路依然保持交互式。

**稀疏主键而非全局倒排索引 = 高基数字段可以留着。** ClickHouse 的 [MergeTree 表](https://clickhouse.com/docs/engines/table-engines/mergetree-family)使用有序主键和轻量索引，而不是沉重的逐字段倒排索引。这种设计容忍 schema 里存在高基数维度，比如请求 ID 和用户 ID，而不会造成索引的灾难性膨胀。

**标准 SQL = 零样本流畅度。** LLM 是在整个互联网的 SQL 上训练的。它们对付专有查询语言——比如 SPL、KQL、PromQL——很吃力。当你用 ClickHouse 这样 SQL 原生的数据库时，就不必浪费上下文窗口去教模型一门新语言，也不必拿自定义语法做微调。模型的上下文聚焦在数据上，而不是**语法**上。

当这样的存储引擎驱动一个现代可观测性方案时，AI SRE copilot 脚下的地基就完全不同了。保留期以月计而非以天计。维度原样保留。查询快到模型可以负担得起反复迭代。这个基座给了 AI 穿越整个技术栈所需要的面包屑。

### 用 SQL 解决上下文窗口问题

常见的问题是：「一个 AI agent 怎么可能用 128k token 的限制去读几个月的日志？」

它不需要。数据库负责压缩数据。agent 用 SQL 扫描 PB 级历史，只把相关的洞察（几 KB）返回给上下文窗口。

传统可观测性工具通常只提供两种模式：「搜索」（罗列日志）和「聚合」（给折线图用的时间序列指标）。ClickHouse 提供完整的 SQL。

完整的 SQL 让 agent 能在数据库层内部执行复杂逻辑（join、窗口函数、子查询），从噪声中筛出信号。这样就不会把数据转储灌进上下文窗口。

注意：你完全可以在没有 ClickHouse 的情况下构建 AI SRE copilot。任何能提供类似经济性和查询画像的数据库都可以。我们有偏见，因为我们见过 [ClickHouse 在 PB 级规模上处理这类负载](https://clickhouse.com/resources/engineering/managing-petabyte-scale-logs-without-sampling)，但架构模式本身比具体选型更重要。

## 参考可观测性架构：面向 SRE 的 AI copilot

数据基座就位之后，AI SRE copilot 就成为一个可以被精确描述的架构模式。

高层看：

![ai-copilot-clickhouse.png](https://clickhouse.com/uploads/ai_copilot_clickhouse_d7d9a8ef2c.png)

关键组件是：

1. **OpenTelemetry collector** 把应用、基础设施和服务的日志、指标、trace 送进 ClickHouse。不同的摄入工具，比如 Fluent Bit、Vector 和 OpenTelemetry Collector，都可以汇聚到同一个数据库。
2. **ClickHouse 与可观测性层**
    * 日志存在 MergeTree 表里，带时间、服务、环境，以及 `user_id`、`request_id` 这类高基数字段。
    * 指标以原始事件形式存储以保完整保真度，物化视图只用于加速常见查询和仪表盘。这意味着你随时可以按新维度重新聚合，而不像那些强制预聚合的系统。
    * trace 以 span 树的形式存储，带 `trace_id`、`span_id`、`parent_span_id`、`service_name` 和属性。
    * 上下文表：部署、feature flag、事故、客户信号。
3. 一张简单的日志表可能长这样：

```sql
CREATE TABLE otel_logs
(
    Timestamp            DateTime64(9),
    ObservedTimestamp    DateTime64(9),
    -- Trace context
    TraceId              FixedString(32),
    SpanId               FixedString(16),
    TraceFlags           UInt8,
    -- Severity
    SeverityText         LowCardinality(String),
    SeverityNumber       UInt8,

    -- Body
    Body                 String,
    -- Common resource attributes
    ServiceName          LowCardinality(String),
    ServiceNamespace     LowCardinality(String),
    DeploymentEnvironment LowCardinality(String),

    -- Remaining resource attributes
    ResourceAttributes   Map(String, String),
    -- Log attributes
    LogAttributes        Map(String, String),
    -- Scope
    ScopeName            String,
    ScopeVersion         String
)
ENGINE = MergeTree
PARTITION BY toDate(Timestamp)
ORDER BY (ServiceName, Timestamp);
```

4. **ClickHouse MCP server。** [MCP server](https://clickhouse.com/blog/the-agentic-data-stack)把 ClickHouse 暴露给 LLM。模型拿不到原始凭据，它拿到的是一份目录、一个受限的 SQL 面和通过代理通道发起查询的能力。

   在 ClickHouse 的实验中，模型每次事故调查发起 6 到 27 条 SQL 查询。这种模式之所以可行，只因为 ClickHouse 能在不超时的前提下扛住这个量级的、跨十亿行的交互式查询。

5. **AI copilot 层。** copilot 把自然语言问题翻译成结构化工作流。最简单的情况下，它就是 LLM 加 SQL。更先进的方案会加上检索增强生成和 agent 路由，但核心不变：模型迭代查询 ClickHouse，审视结果，修正假设。同一个 ClickHouse 集群还能支撑 [LLM 可观测性](https://clickhouse.com/resources/engineering/llm-observability)——监控 AI agent 自身的延迟、token 用量和幻觉率。

![AI SRE copilot 的参考架构：OpenTelemetry Collector 汇入 ClickHouse，MCP server 把受限的 SQL 面暴露给模型，copilot 迭代查询后把证据和建议交给值班工程师，动作始终由人执行。](/images/posts/clickhouse/blog-0069-ai-sre-observability-architecture/01-flow.svg)

例如，值班工程师可能问：

> 「为什么 us-east-1 的 checkout 错误率在过去 20 分钟里飙升了？」

传统工具可能只给你看最近一小时。ClickHouse 驱动的 copilot 能生成一条扫描数月历史的查询，来确认这是不是一次回归：

```sql
SELECT
    min(Timestamp) 	AS first_seen,
    max(Timestamp) 	AS last_seen,
    count() 		AS errors
FROM otel_logs
WHERE
    Timestamp >= now() - INTERVAL 30 DAY
    AND ServiceName = 'checkout'
    AND SeverityText = 'ERROR'
    AND body ILIKE '%PaymentTimeout%'
    AND ResourceAttributes['cloud.region'] = 'us-east-1'
```

如果结果显示 `first_seen` 是 10 分钟前，AI 就知道这是由近期变更触发的新回归。如果 `first_seen` 是 20 天前，它就把调查引向别处。这只有在数据库能亚秒级扫描 30 天日志时才可能。

快速执行加上丰富的 schema，让这个循环变得可行。

> 💡 **译注**：这里的 `WHERE` 子句形状值得注意——`ServiceName`、`SeverityText` 都是 `LowCardinality(String)`，`Timestamp` 是分区键 `toDate(Timestamp)` 和主键的第二列，所以这条件能靠分区裁剪 + 主键索引把扫描范围压得很小；而 `ResourceAttributes['cloud.region']` 是 `Map` 里的一个键，只有在读 `Map` 子列时才付出代价，不参与索引裁剪。换句话说，**schema 的设计决定了「扫 30 天日志」到底是几十毫秒还是几十秒**，而这个决定在写数据时就已经做完了，copilot 上线之后再调 prompt 是补不回来的。

## 如何构建提升根因准确率的上下文层

> *TL;DR：LLM 需要的不是更多「感觉」，而是资深 SRE 会亲手去收集的同一套上下文。*

在那次 ClickHouse 实验里，工程团队有意使用简单朴素的 prompt，只为回答一个窄问题：大模型能否直接从今天大多数组织存储的那类遥测数据中推断根因？目标是逼近多数 AI SRE 集成开箱即用的真实水平，而不是展示一个精心调优、自带自定义检索层的理想系统。

这个基线很重要。更好的 prompt 和更精密的编排确实有帮助，任何严肃的部署都应该用上它们。但它们修不好短保留期、被丢弃的维度、缺失的上下文。如果数据库从来没有存下相关的历史或拓扑，任何 prompt 都检索不出来。

| 上下文类型 | 回答的关键问题 | ClickHouse 中存储的示例数据 |
|:---:|:---:|:---:|
| 部署上下文 | 「系统里刚有什么变了？」 | 一张 `deployments` 表，含 `commit_sha`、`version`、`author`、`timestamp`。 |
| 服务拓扑 | 「我们的系统之间怎么关联？」 | 定义服务依赖图、SLO 和团队归属的表。* |
| 事故历史 | 「我们以前见过这个吗？」 | 历史事故、RCA 和已知失效模式的归档，可用 SQL 检索。 |
| 部落知识 | 「我们的资深专家知道什么？」 | 复盘文档、wiki 页面、关键 Slack 对话的向量化嵌入，用于语义搜索。 |

**你可以从 ClickHouse 的 trace 数据动态生成服务地图，但生产级 copilot 不应只依赖遥测。在真实故障中，遥测常常会坏掉或出现缺口。一份拓扑的「真相源」能让 AI 在 trace 流中断时保持方向感。**

在真实系统和生产经验里，当模型拿到结构化上下文、且这些上下文与人类 SRE 的思考方式一致时，它会明显更可靠。这些上下文可以、也应该和遥测一起放在 ClickHouse 里。

### 部署上下文：刚有什么变了？

copilot 需要知道什么变了。

* 最近的 commit 与作者
* 每个服务、每个环境的部署事件
* feature flag 变更与灰度状态
* 配置更新

部署表可能长这样：

```sql
CREATE TABLE deployments
(
    Timestamp             DateTime64(9),
    -- Service identification (matching otel_logs)
    ServiceName           LowCardinality(String),
    ServiceNamespace      LowCardinality(String),
    ServiceVersion        String,

    -- Deployment context
    DeploymentEnvironment LowCardinality(String),
    DeploymentName        String,
    -- VCS/Git information
    VcsRepositoryUrl      String,
    VcsCommitSha          String,
    VcsCommitAuthor       String,
    VcsCommitMessage      String,
    VcsBranch             String,
    -- Deployment metadata
    ChangeType            LowCardinality(String),  -- e.g., 'rollout', 'rollback', 'hotfix'
    DeploymentStatus      LowCardinality(String),  -- e.g., 'success', 'failed', 'in_progress'
    -- Additional attributes
    DeploymentAttributes  Map(String, String)
)
ENGINE = MergeTree
PARTITION BY toDate(Timestamp)
ORDER BY (ServiceName, Timestamp);
```

有了它，copilot 就能把错误尖峰关联到具体的版本和作者。

### 服务拓扑与归属：系统之间怎么关联？

拓扑与归属对于避免「拓扑盲」至关重要——否则 agent 会盯着本地出故障的服务，而错过真正挂掉的上游依赖。

* 服务依赖图，比如调用方、被调用方、协议
* 服务到团队或值班组的归属映射
* 每个服务、每个端点的 SLA/SLO 定义

在 ClickHouse 里，用简单的关系表就能表示这些数据，并在需要多跳上下文时，对 trace 数据使用[递归 CTE](https://clickhouse.com/docs/sql-reference/statements/select/with) 来遍历。

### 历史模式与事故：我们以前见过这个吗？

大模型在拿到代表性样例时非常擅长模式识别。

* 指标与日志签名相似的过往事故
* 每个服务的已知失效模式与 playbook 片段
* 从根因到修复步骤的映射

这些都可以按 `service_name` 和标签建索引，然后在模型生成摘要或建议之前通过 SQL 检索。

### trace 与仪表盘之外的上下文：我们的专家知道什么？

在 Confluent 处理真实事故时，我们并不只依赖仪表盘。我们会不断在 Slack 和其他系统里搜寻软信号。

典型问题是：

* 以前发生过吗？
* 谁最后动过这个服务？
* 上季度类似故障的复盘文档在哪？

我们高度依赖过往的事故日志、部署公告，以及记录在聊天里的其他进行中的事故。这些部落知识非常关键，而它们散落在各种工具的非结构化文本里。

对 AI SRE 来说，ClickHouse 里的上下文层不是可选项。只存日志和指标是不够的。你还需要摄入：

* 用 commit 消息和发布说明充实过的部署历史
* 事故归档与复盘文档
* Slack 线程或事故频道的摘要

### 实现说明：摄入 vs 联邦（MCP）

你不必把所有东西都 ETL 进 ClickHouse。你可以用 [Model Context Protocol](https://modelcontextprotocol.io/docs/getting-started/intro)（MCP）让 agent 直接查询外部工具（比如 ArgoCD、GitHub 或 Incident.io）。

这种联邦式做法适合权限复杂的数据（比如 Slack 历史）或持续变化的数据（比如「现在谁在值班？」）。

对于核心关联回路（把指标尖峰连接到部署时间戳），把数据共置在 ClickHouse 里能提升性能。模型可以跑一条 SQL，把数百万行日志与部署事件 join 起来，而不是对五个不同工具发慢速 API 调用，再试图在上下文窗口里做关联。

**理想的组合？** 「软」上下文（Slack、文档、PagerDuty 状态）走 MCP，「硬」上下文（日志、指标、部署事件）走 ClickHouse，后者需要高性能 join。

有了这些上下文，AI SRE 开始表现得像那位记得半年前那次诡异存储回归的资深工程师。copilot 把部落知识的检索自动化了——而这些知识本会随着人员轮换消失。

### 丰富的上下文如何产生准确的洞察

没有上下文时，一条事故查询是这样的：

「用户在报 checkout 失败。找出根因。」

有效的 AI SRE 不只是把一段原始文本丢给模型。首先，编排层会去 ClickHouse 查询最近的部署、依赖健康度和历史相似案例。然后它构建一个「有据可依的 prompt」——一组数据丰富的指令，把 LLM 准确回答所需的全部信息交给它，零样本完成：

编排器合成的有据 prompt：「用户在报 checkout 失败。Payment 服务 47 分钟前有过一次部署，commit 为 abc123、作者是工程师 X、版本 2.3.7、区域 us-east-1。Payment 服务依赖 fraud 服务，后者在过去 50 分钟内延迟升高。2025-03-15 有一起相似事故，错误码 PAYMENT_TIMEOUT，根因是 fraud 服务里的缓存饱和。请调查最可能的根因。」

差别不在文风。第二条 prompt 编码了来自 ClickHouse 各表的具体事实：部署、trace、事故、指标。模型依据的是资深 SRE 会手动收集的同一批信息，这大幅提高了给出正确解释的概率。

## 值班工程师的工作流：有 AI SRE 之前 vs 之后

这套系统不取代值班工程师。它是在工程师凌晨 2 点被呼机叫醒时支持他。

![traditional_ai_copilot.png](https://cms.clickhouse-dev.com:1337/uploads/traditional_ai_copilot_317a27be7c.png)

### 事后：把 RCA 与知识共享自动化

可靠性工作并不在火灭了之后就结束。在 Confluent，值班团队相当一部分时间花在事后：写根因分析文档、整理时间线、确保经验能在一个大范围的共享值班轮转里传播开来。

这些工作重要，但也很重复。工程师要翻 shell 历史、查询历史、Slack 频道和仪表盘，去还原到底发生了什么。

用 ClickHouse 驱动的 copilot，系统已经握有其中大部分信息。

* 它知道事故期间跑了哪些查询、以什么顺序跑。
* 它看得到哪些服务、区域、客户受到了影响。
* 它能把缓解动作与指标恢复正常的时刻关联起来。

因为 copilot 实时跟踪调查过程，它可以为你起草 RCA。工程师不必花两小时还原事故，copilot 能生成一份结构化报告，含时间线、成因、影响分析和相关数据链接。

值班工程师只需在草稿上审阅和修正，而不是从白纸开始。

这还顺带解决了我反复见到的一个传播问题。经验在工程师之间扩散得很差，尤其当存在共享值班轮转、一线防守团队随着时间换人时。

当每起事故都产出一份一致的、机器可读的 RCA 并存进 ClickHouse，整个组织就变得更容易检索、更容易教学。下一位值班的人可以问 copilot：「我们以前见过类似的事吗？」然后立刻拿回过去的事故、时间线和修复方法。

针对生产系统的独立研究，比如[微软的 RCACopilot](https://dl.acm.org/doi/10.1145/3627703.3629553)，已经证明：当检索层设计良好且以当前遥测为依据时，这种模式能显著提升根因准确率、缩短调查时间。

我的看法与这些结果一致。用大语言模型辅助调查、总结发现、起草更新、建议下一步，而工程师通过一个快速、可搜索的可观测性栈保持控制权。

数据库负责让实时和历史数据随时可用。copilot 负责关联与叙述。人做最终决定。

**copilot 不取代值班的人，它只是让人从第 5 页开始，而不是从第 1 页。**

### 向上游走：从更快的 RCA 到更少的事故

一旦日志、指标、trace、部署上下文、拓扑和客户信号都住进同一个快速、可查询的层，某件本质的事情就会改变。驱动 AI SRE copilot 做事故响应的同一套数据基座，也支撑上游的可靠性工作。

若干能力随之变得可行。

**合并前风险分析。** 通过把过往事故与特定代码模式、服务、部署特征关联起来，团队可以构建在 PR 合并前就标记风险的模型。这个信号直接从 ClickHouse 里存的生产历史学出来，而不是来自通用启发式规则。

**主动模式检测。** 现在只在事故期间跑的查询，可以持续在后台运行。当某个历史上曾导致故障的模式再次出现时，系统能在事故发生前通知工程师，给他们留出行动时间。

**以客户为中心的可靠性。** 因为客户与业务影响和遥测在同一个数据库里，可靠性工作可以按真实的用户痛感排序，而不是按笼统的错误计数。copilot 能回答诸如「本季度哪些可靠性问题影响了我们的前十大客户？」或「哪些服务产生的支持工单最多？」这样的问题。

这个上游视角也正是今天许多 AI SRE 产品所缺的。如果唯一的杠杆是事故响应，系统就永远是被动反应。当可观测性基座本身就是 AI 原生的、ClickHouse 作为核心认知基础设施时，组织就能开始减少事故总量，而不只是更快地解决事故。

## 结论：先建基座，才能掌握运维的未来

模式很清楚。

1. 在 ClickHouse 上建一个成本高效、高保真的可观测性存储。
2. 加上丰富的上下文层：部署、拓扑、事故、客户，包括那些目前只活在 Slack 和文档里的软信号。
3. 通过 MCP 和谨慎约束的 SQL，把这个基座暴露给 LLM copilot。
4. 从值班辅助起步，再把这些能力延伸到代码评审、测试和规划。

完成这次架构转变的团队，得到的不仅是更好的 AI SRE 工具。他们会获得一种完全不同的可靠性姿态——事故响应变成兜底手段，而不是默认运行模式。

如果你的 AI SRE 项目卡住了，不要从换模型开始。[从换数据库开始](https://console.clickhouse.cloud/signUp)。一旦可观测性变得便宜、高保真、可查询，copilot 终于有了可以聪明起来的对象。

## 总结

- **瓶颈在数据基座，不在模型。** 保留期短、维度被裁、查询慢、按查询计费——这四件事是结构性的，prompt 工程和微调都补不上；先修数据层，再谈智能。
- **AI SRE 是一个迭代查询循环，不是一次问答。** 每次调查 6–27 条 SQL，意味着查询延迟要按「毫秒级」而不是「几十秒」来要求，否则人用仪表盘永远更快。
- **列存 + 稀疏索引 + 标准 SQL 是这套模式的三个支点。** 压缩换来更长的记忆，稀疏主键保住了 `user_id` / `request_id` 这类关联必需的高基数字段，SQL 原生让模型零样本就能干活。
- **上下文层和遥测同等重要。** 部署记录、服务拓扑、事故历史、部落知识缺一不可；软上下文走 MCP 联邦，硬上下文共置在 ClickHouse 里做高性能 join。
- **边界要守住：AI 搜索，人决定。** 自动修复在多数真实环境中既冒险又没必要；真正的收益是把 MTTU 压下来，把 RCA 起草和知识传播自动化。
- **同一基座能向上游延伸。** 合并前风险分析、主动模式检测、按客户影响排序可靠性工作——这些才是从「救火更快」走向「火更少」的路径。

一句话概括：想让 copilot 聪明，先让它脚下有足够多、足够久、足够快就能查到的数据。

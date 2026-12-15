# Laminar 如何用 ClickHouse 重新定义 AI 浏览器 agent 的可观测性

> 原文标题：How Laminar is using ClickHouse to reimagine observability for AI browser agents
> 原文链接：https://clickhouse.com/blog/how-laminar-reimagined-observability-for-ai-browser-agents
> 发布日期：2025-08-22
> 原文作者：ClickHouse

---

## 核心要点

- Laminar 用 **RRWeb 采集 DOM diff** 替代真录屏，把浏览器 agent 的每一步还原成可回放的「类视频」会话——真录屏因为太慢，被创始人 Robert Kim 直接否掉。
- 每天接收 **50 万以上**浏览器事件；上线以来累计写入超过 **10 亿**事件、读取超过 **500 亿**（主要因为开发者调试时反复回放 trace）。
- 延迟指标：写入 **P90 150 ms**，查询 **P90 60 ms**；一次 agent 会话可能长达 30 分钟、产生数十万个 DOM diff 事件，但 trace 打开近乎瞬时。
- 数据库选型没有纠结：团队在之前的创业公司就用过 ClickHouse，「**根本没考虑其他方案**」；先试过 Postgres 一类方案，「慢得离谱」。
- 直接上 **ClickHouse Cloud** 而非自建：SDK 里一个 bug 单日打爆 **10 亿次**写入时，平台自动扩了算力，团队没有介入。
- 存储不是瓶颈，因为存的是纯 DOM diff 而非原始视频——「全是 div、div、div」，列式压缩再收一层。

## 导读

这是一篇客户访谈，主角是开源的 LLM 应用观测与评估平台 Laminar（2024 年成立，Y Combinator S24），以及它为什么把实时数仓压在 ClickHouse Cloud 上。文章回答的问题是：当「被观测对象」从文本变成会点按钮、会跳页面的浏览器 agent 时，观测数据从「日志 + trace」变成「DOM 变更流」，这对存储和读取意味着什么。结论是这类工作负载的形状恰好是列式库擅长的——写入量巨大但结构规整、读取远多于写入、且要求秒开。读完能拿到的是：DOM diff 回放这条技术路线的取舍、P90 60 ms 查询背后的表与分区设计思路，以及「一次 SDK bug 打出十倍流量」这类场景下云端自动扩缩的实际价值。

---

今天的 AI agent 不只是生成文本。它们在浏览网页、点击按钮、自主完成任务。对做浏览器端 AI 应用的开发者来说，只追踪 agent **说了什么**已经不够了——你必须**看到它看到了什么**。

「这类 AI agent 需要一种全新的可观测性，」[Laminar](https://www.lmnr.ai/) 的联合创始人兼 CEO Robert Kim 说。Laminar 是一个用于追踪和评估 AI 应用的开源平台。「我们把它叫作浏览器 agent 可观测性。」

Laminar 让开发者能录制浏览器窗口的视频，并与 agent 的 trace 同步，几乎就像给 AI 装了个飞行记录仪。「他们可以监督浏览器 agent，精确地看到 agent 当时看到的东西——浏览器怎么表现、弹窗、网络错误等等，」Robert 说。

Laminar 的平台每天接收数十万个浏览器会话事件，并把它们重建成类视频的会话。支撑这种体验，需要一个快、灵活且可靠的数据库。「ClickHouse 就是让我们能做成这一切的东西，」Robert 说。

我们和 Robert 聊了聊 Laminar 如何在 agentic AI 时代重新思考可观测性，以及他们为什么选择 [ClickHouse Cloud](https://clickhouse.com/cloud) 作为实时数仓。

![Robert Kim，Laminar 联合创始人兼 CEO](https://cms.clickhouse-dev.com:1337/uploads/unnamed_1_21a151f667.jpg)

## 透过 agent 的眼睛看

Robert 和联合创始人 Din Mailibay 于 2024 年创立 Laminar，加入 Y Combinator 2024 夏季批次。Laminar 的内核是一个面向 LLM 应用的一体化开源可观测性与评估平台。但团队很快发现了一个机会：成为某个快速崛起品类——基于浏览器的 AI agent——的默认可观测层。

「我们和很多做浏览器 agent 的公司聊过，发现他们最大的痛点是调试，」Robert 说。「他们只能靠不同步骤、不同窗口下零散的截图，很难拼出一幅完整的画面来说明到底发生了什么。那时我们想，为什么不把整个会话录成视频，让用户精确看到 agent 看到的和做过的事情？」

但真去录视频，Robert 说，「太慢了，用户体验上无法接受」。于是 Laminar 改用 RRWeb 采集 **DOM diff**——这是一个跟踪页面结构变化的浏览器录制工具。他们改造了 Playwright 框架，向浏览器注入事件监听器，再用自家 SDK 把这些事件流回后端。整条流水线（用 Rust 写）针对高吞吐处理和快速检索做了优化。

结果是 agent 会话的完整可视化 trace。「这就是 agent 看到的东西，被渲染成视频，」Robert 说。「想象你在 YouTube 上打开一个 30 分钟的视频，它是瞬间加载好的。我们的用户就是这种体验。」

目前，Laminar 的可观测性栈支撑着许多 agentic 公司，尤其是在浏览器 agent 领域。Laminar 是流行的浏览器自动化框架 Browser Use 的[默认可观测平台](https://docs.browser-use.com/development/observability)。这里有一个带会话录制的 trace [示例](https://www.lmnr.ai/shared/traces/98b1e47c-2b8a-64f5-9ab2-7189521e314b)。

## 「ClickHouse 是显而易见的选择」

> 「一旦我们换到 ClickHouse，一切就都跑通了。它快得难以置信。」

Robert 和团队在做 Laminar 时，并没有在数据库选型上纠结太久。他们在之前的创业公司里用过 ClickHouse，知道它快、灵活，而且强到足以扛住「难以想象的流量」。

「说实话我们根本没考虑其他方案，」Robert 说。「ClickHouse 是显而易见的选择。」

乍看之下，Laminar 的场景似乎并不是天然的契合。ClickHouse 传统上用于分析，而不是类视频的 trace 回放。但团队清楚它能做什么，也看到了把它推得更远的机会。「我们非常喜欢它的快写和快读，」Robert 说。「我们需要一个能扛高吞吐写入、同时又不会增加延迟或拖慢应用核心逻辑的数据库。」

这种信心此前的试验也验证过。在统一到 ClickHouse 之前，团队试过用别的数据库支撑搜索功能。「第一版是类 Postgres 的方案，慢得离谱，」Robert 说。「然后我们试了另一个开源数据库，也不太管用。一换到 ClickHouse，一切就都跑通了。它快得难以置信。」

团队欣赏 ClickHouse 的开源根基（「我们整个技术栈都是开源的，」Robert 提到），但最终选择了跑 [ClickHouse Cloud](https://clickhouse.com/cloud)。「虽然我们喜欢自己管基础设施，但没必要再多管一样东西，」他说。「作为一个小团队，ClickHouse Cloud 让我们能专注在自己在意的事情上，把数据库运维交给最擅长的人。而且价格也很合适。」

## 快得像魔法一样的性能

今天，Laminar 的系统每天接收超过 **50 万**个浏览器事件。Robert 说，因为有 ClickHouse，这点负载「对我们的基础设施毫无影响。就是这么顺滑」。自上线以来，平台已记录超过 **10 亿**事件、读取超过 **500 亿**（主要是因为开发者调试时会反复回放 trace）。

agent 会话可能持续 30 分钟甚至更久，产生数十万个 DOM diff 事件。但用户加载 trace 时，它几乎瞬间打开。「这是因为我们围绕高度优化的[表和分区](https://clickhouse.com/docs/partitions)做了一些 ClickHouse 魔法，」Robert 说。

数据能佐证。Laminar 看到插入延迟 **P90 为 150 毫秒**，查询延迟 **P90 仅 60 毫秒**。在他们的工作负载里读取远超写入，这种响应速度意义重大。「我们的写入超级超级快，但更重要的是读取超级超级快，」Robert 说。「正因为如此，我们才有了出色的用户体验。」

存储也不是瓶颈。因为 Laminar 记录的是轻量的 DOM diff 而不是原始视频，数据本身就紧凑。「全是 div、div、div，」Robert 说。剩下的交给 ClickHouse 的[列式压缩](https://clickhouse.com/docs/data-compression/compression-in-clickhouse)，在不牺牲性能的前提下把体积再压下去。

这种速度与可靠性的组合，印证了 Laminar 选择 ClickHouse Cloud 的决定。当他们的可观测性 SDK 里一个「讨厌的 bug」在单日内触发了超过 **10 亿次**写入时，平台自动扩了容。「那一刻我们意识到，ClickHouse 就是需要更多算力时会自己去要，」Robert 说。「我们很庆幸当初直接上了 ClickHouse Cloud，没有去折腾自建。」

> 💡 **译注**：为什么「读 500 亿 vs 写 10 亿」这种读写比会直接决定选型？浏览器 agent 的调试是典型的「写一次、读很多次」：一条会话只产生一次事件流，但开发者会反复打开、拖动时间轴、跳转到某一步，每次都是一个新查询。也就是说，写入侧只要扛住突发吞吐（顺序追加、批量提交即可），而读取侧需要在大表上按 `session_id` + 时间范围做点查并秒开——这正是 `MergeTree` 主键稀疏索引 + 分区裁剪的强项。反过来，如果按「写多读少」去设计（例如行存 + 二级索引维护），读写任何一侧都会成为瓶颈。

## agentic AI 时代的可观测性

随着基于浏览器的 agent 在 AI 和自动化工作流中越来越普遍，Laminar 看到了一个增长中的机会：成为站在这个新疆界上的开发者的默认可观测层。

「我们想尽可能支持更多正在构建和观测浏览器 agent、computer-using agent 以及各种长跑 agent 的用户，」Robert 说。

这意味着不仅要处理更多数据，还要持续提供亚秒级读取、高吞吐写入和即时回放。有了 ClickHouse Cloud，Robert 和团队相信他们已经有了为新 agentic AI 时代扩展可观测性的基础。他们已经把所有核心 trace、数据集和评估数据迁到 ClickHouse，每天接收数百 GB 数据（数百万条 trace）——靠的是 ClickHouse 的可扩展性和他们极快的 Rust 后端。

ClickHouse Cloud 能改变你的数据操作吗？[免费试用 30 天。](https://clickhouse.com/cloud)

## 总结

- **被观测对象的形状变了，存储选型才跟着变**。文本时代观测的是日志与 span；浏览器 agent 时代观测的是 DOM 变更流——结构规整、量极大、读取远多于写入，正好落在列式库的强项上。
- **用 DOM diff 换掉录屏是核心取舍**。真录屏吞吐太低、体验不可接受，改用 RRWeb 采集结构变化，再由前端重放成「类视频」，数据量小了几个数量级，还顺带让压缩更有效。
- **P90 60 ms 的查询靠的是表设计与分区，不是堆硬件**。原文只说「围绕表和分区做了优化」——方向是让一次回放变成一个按 `session_id` 和时间范围裁剪的点查，而不是扫全表。
- **托管服务在这类团队身上的真实价值是「不被 SDK bug 搞死」**。一个 SDK bug 单日打出 10 亿次写入，平台自动扩算力；自建集群在这种量级的突增下通常要先人工介入。
- **适用边界**：这套方案成立的前提是「回放只要求近似视觉还原，不要求像素级精确」。凡是需要保真画面（合规取证、UI 像素回归）的场景，DOM diff 方案不适用。
- 一句话概括：**把「录结果」换成「录变化」，存储和带宽的压力就同时降下来了。**

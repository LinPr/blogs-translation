# Modal 如何用 ClickHouse 支撑 AI 负载的实时可观测性

> 原文标题：How Modal uses ClickHouse to power real-time observability for AI workloads
> 原文链接：https://clickhouse.com/blog/modal-real-time-observability-ai-workloads
> 发布日期：2026-07-28
> 原文作者：ClickHouse

---

## 核心要点

- Modal 用 ClickHouse Cloud 为跑在数千块 GPU 与容器上的 AI 负载做实时可观测性：**单张 ClickHouse 表每分钟摄入 100–200 万个事件**，存储约 **5000 亿条日志**，查询仍在亚秒级。
- 之前自研的可观测系统在写入和读取上都撞到扩展瓶颈，团队一度考虑自造新系统，恰逢 ClickHouse Cloud 发布，试用后直接采用。
- 三个实时看板——Function Page、Function Call Timeline、Performance Metrics——**全部由同一张表驱动**，用最小运维面换开发速度。
- 表引擎用 **ReplacingMergeTree**，主键是 `function_id`、`function_call_id`、`event_at` 的复合键；ULID 的字典序可排序特性让范围查询能直接走主键。
- 用 `GROUP BY function_call_id` 重建单次调用的完整生命周期，用 **`argMaxIf`** 只取最新状态；P50/P90/P99 延迟分位数也在 ClickHouse 内直接算。
- 目前刻意保持简单：**不用索引、不用 projection、不用物化视图**，先把延迟优化和边界场景留到下一阶段。

## 导读

这是一篇来自 ClickHouse Open House 纽约站的技术分享整理，讲 Modal 这家 GPU 基础设施平台如何把「每次函数调用发生了什么」变成可查、可看、可报警的数据。文章的看点在于极简架构与真实规模的反差：一张表、一个 ReplacingMergeTree 引擎、不用物化视图、不用 projection，就能扛住每分钟两百万事件和五千亿级日志，靠的是主键设计（ULID 可排序）、事件模型（部分行 + 合并去重）和查询侧的组合技巧（`argMaxIf`、分位数聚合）。读者能拿到一套可复用的设计取舍：什么该在写入时做、什么留给查询时做，以及「先简单、后优化」在什么条件下成立。

---

## 摘要

Modal 用 ClickHouse Cloud 为散落在数千块 GPU 和容器上的 AI 负载提供实时可观测性看板。在写入与读取双双遇到扩展瓶颈之后，团队迁移到 ClickHouse Cloud 以获得更好的性能与扩展性。今天，单张 ClickHouse 表每分钟摄入 100–200 万个事件、存储约 5000 亿条日志，仍能提供亚秒级查询。

规模化运行 AI 负载时，有两件事很重要：底下究竟在发生什么，以及是不是有什么即将出错。

[Modal](https://modal.com/) 是一个基础设施平台，让 AI 与 ML 团队能在生产环境中运行大规模 GPU 负载——训练、批处理和低延迟推理。开发者只需几行 Python 就能部署负载，重活全由 Modal 承担。

这种抽象让 Modal 在用户眼里快速且无缝，但它在幕后也制造了复杂度。每次函数运行，Modal 都需要记录发生了什么、什么时候发生、耗时多久、是否成功。这意味着每分钟要摄入数百万事件，并实时把它们变成可行动的信息。

在最近于纽约举办的 [Open House Roadshow](https://clickhouse.com/blog/open-house-roadshow-nyc-videos) 上，Modal 工程师 Ro Arepally 分享了单张 ClickHouse 表如何支撑数千亿条日志与多个实时看板，以及团队接下来打算怎么让它更快。

<iframe width="768" height="432" src="https://www.youtube.com/embed/1LXK-mgdKCg?si=EApkUbI7NhfDTpFM" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

## 开发者喜欢的 AI 基础设施

从高层看，Modal 提供的正是团队运行大规模 AI 负载所需要的基础设施：推理、训练、批处理和沙箱。平台提供 queue、volume、dictionary 这类原语，跑在一套自研容器运行时上，专为跨数千个 CPU 与 GPU 的低延迟执行而设计。一切都通过 Python SDK 访问，让启动和扩展负载感觉就像在本地跑代码。

在 Open House 上，Ro 分享了一个用 OpenAI Whisper 模型做语音转文字的示例。用户定义一个函数、指定 GPU（这里是 NVIDIA L40）、用所需依赖库搭好镜像，然后 `modal run` 一下就跑了。几秒之内容器启动、处理音频、输出转写结果（用的是马丁·路德·金那篇「I Have a Dream」演讲）。

在幕后，Modal 跨多个云编排容器与算力。但从开发者视角看，它就是 Python。这种无缝抽象正是 Scale、Meta、Mistral AI、Harvey、Ramp、Lovable、Quora、Substack、Cartesia 等公司的团队选择 Modal 跑 AI 负载的重要原因。

## Modal 为什么选 ClickHouse

但让基础设施「消失」只是工作的一半。用 Ro 的话说：「Modal 让你在云上跑代码非常容易——但代码跑起来之后，我们很多用户在意的是它跑得怎么样。有没有问题？有没有需要调试的地方？」

「作为一家公司，我们非常在意客户的可观测性，」他补充道。「这需要我们把集成日志做出来，并且对每个函数、容器和工作负载都有完整的可见性。」

他们最早做的可观测性功能之一是实时日志视图，让用户在函数运行时就能查看输出。但随着用户增多、负载变大，这套系统开始撑不住。「我们在写入和读取上都开始遇到扩展问题，」Ro 说。「于是我们坐下来问：好吧，现在怎么办？」

他们考虑过自研一套。但几乎同时，[ClickHouse Cloud](https://clickhouse.com/cloud) 发布了。「我们听到了非常好的评价，」Ro 说。「就决定试一试。」

早期的回报很有说服力。「结果 ClickHouse 非常快——我们所有人都印象深刻，」他说。在 Open House 上，他分享了一个生产日志表的例子：扫描超过 1 亿行，找出包含 *error* 字符串的行。「这我们能在 4 秒内做完，」他解释道。

这种速度打开了一些新功能的大门，比如 instant search——一个让用户实时过滤日志的前端界面。「说个好玩的，」Ro 说，「两年前我刚加入 Modal 时，这是我做的第一个功能——也是我第一次接触 ClickHouse。体验非常好。」

## 一张 ClickHouse 表驱动的三个看板

在 Open House 上，Ro 带大家过了一遍三个实时看板，每一个都由 ClickHouse 驱动，让 Modal 的客户看清自己的代码在云上跑得怎么样。

第一个是 Function Page，展示某个函数随时间的扩展情况。工程师能看到调用何时开始、耗时多久、是否成功完成。

第二个是 Function Call Timeline，追踪单次函数调用的生命周期。它把过程拆成三个阶段：调用在队列里等了多久、容器冷启动花了多久、函数本身运行了多久。

第三个是 Performance Metrics，展示跨多次调用的高层延迟趋势。「我们的客户非常在意他们的函数在生产环境中的表现，」Ro 说。用户可以查看执行时间、排队时间和端到端延迟，并跟踪分位数曲线（例如 P50、P90、P99），从而理解负载变化时性能如何波动。

![image2.png](https://clickhouse.com/uploads/image2_99545d1402.png)

Modal 的性能看板，展示执行时间、排队时间与端到端延迟的分位数。

而用 Ro 的话说，最大的「揭晓」是什么？这三个看板全部由**同一张 ClickHouse 表**驱动。「这对我们来说真的很有说服力，」他说，「因为我们在 Modal 尽量让运维保持简单。我们想跑得快，但同时对可靠性也非常在意。」

> 💡 **译注**：三个形态完全不同的看板共用一张表，前提是「事件的原始形态已经足够通用」——每次函数调用只产生 queued / executing / finished 三类部分行，其余全是查询侧视角的差异。这样做省掉的不只是存储，更是「多套派生数据之间对不齐」这一类事故：分位数、生命周期、单次调用详情都从同一个事实源算出来，不会出现看板之间数字互相打架。代价是查询要扛更多计算，所以亚秒延迟不是锦上添花，而是这个架构能否成立的前提。

## ClickHouse 底层

Modal 的 ClickHouse 管道从事件开始——每分钟 100 万到 200 万个。

每次函数调用会发出一串事件，包括 queued 事件、executing 事件和 finished 事件。这些「部分行」经 Kafka 流式传输，由 [ClickPipes](https://clickhouse.com/cloud/clickpipes)（ClickHouse Cloud 的原生摄取引擎）整形后写入 ClickHouse。

![GitHub Image.jpg](https://clickhouse.com/uploads/Git_Hub_Image_abd0e52b6c.jpg)

Modal 的事件架构：数据经 Kafka 与 ClickPipes 流向 ClickHouse 看板。

表本身用的是 ClickHouse 的 [ReplacingMergeTree 引擎](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree)，Ro 形容它「对流式架构非常方便」。每一行以 `function_id`、`function_call_id`、`event_at` 组成的复合[主键](https://clickhouse.com/docs/best-practices/choosing-a-primary-key)为键。

为了高效查询，Modal 使用 ULID——全局唯一、且按字典序可排序的标识符。「这意味着 ID 是有序的，」Ro 解释，「所以你可以用这张表的主键做范围查询。这带来高效的查询，因为我们可以传单个 function call ID，也可以传一个区间。」

要重建一次函数的完整生命周期，他们用 `GROUP BY function_call_id`。要只展示最新状态，他们用 [argMaxIf](https://clickhouse.com/docs/examples/aggregate-function-combinators/argMaxIf)，Ro 称之为「对事件类负载非常趁手」。它让用户按条件和时间戳过滤后取某字段的最新值，所以如果一个函数先失败后成功，看板只显示最终结果。

就连延迟分位数指标也直接在 ClickHouse 里算。对于排队时间，Modal 用 `started_at` 减去 `enqueued_at`，再用 [avg](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/avg) 和 [quantile](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/quantile) 这类聚合函数计算 P50、P90、P99。

## 扩展——以及往后看

在演讲接近尾声时，Ro 放了一页带有一些漂亮数字的幻灯片——摄入 19 TB 事件、每分钟 100 万事件、P90 约 420 毫秒——但他不得不当场修正。「我今天实际查了一下，是每分钟 200 万事件，」他澄清道。「所以我们增长得相当快。」

即便用量在扩展，Modal 仍然保持简单。「我们没用[索引](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes)，没用 [projection](https://clickhouse.com/docs/sql-reference/statements/alter/projection)，也没用[物化视图](https://clickhouse.com/docs/materialized-views)，」Ro 说。「现在我们开始做一些优化，为客户争取更好的延迟。也有一些边界场景我们想改进。」

往前看，团队正在探索若干新功能与改进。按 Ro 的说法，其中包括一个计费 API，让用户能回答「这个函数、这一天、这个范围的函数调用——花了我多少钱？」这类问题。他们还在做一个可视化的函数调用图、加强对批处理作业的支持，并持续提升实时查询的性能。

「我们的重点是让客户非常容易地理解自己的代码在云上跑得怎么样，」Ro 说。有了 ClickHouse Cloud，他们正好处在能做到这件事的位置上。

---

## 开始使用 ClickStack

几秒钟内体验世界上最快的、可扩展性最好的开源可观测性栈。

[立即试用](https://clickhouse.com/o11y?loc=blog-cta-1424-get-started-with-clickstack-try-now&utm_blogctaid=1424)

---

## 总结

- **规模与简单可以并存**：单表、单引擎、无物化视图、无 projection、无二级索引，仍然扛住每分钟 200 万事件与约 5000 亿条日志，亚秒级查询。省下来的运维复杂度直接换成了开发速度。
- **主键设计是这套架构的地基**：复合主键 `(function_id, function_call_id, event_at)` 加上 ULID 的字典序可排序特性，让「按单次调用查」和「按调用区间查」都能走主键范围扫描，而不是全表过滤。
- **事件建模选择「部分行 + 合并」**：每次调用写 queued / executing / finished 多行，交给 ReplacingMergeTree 异步去重；代价是查询侧通常要配 `FINAL` 或 `GROUP BY` 才能看到唯一结果。
- **`argMaxIf` 是事件类负载的关键技巧**：按条件 + 时间戳取最新值，天然解决「先失败后成功」这类状态覆盖问题，不必自己维护一张状态表。
- **分位数不要外移**：`quantile` 直接在 ClickHouse 里算 P50/P90/P99，避免把原始延迟数据搬到外部再聚合，也就避免了两套数字对不上。
- **适用边界**：这套「先简单、后优化」的路线成立的前提是写入侧已经足够规整（事件模型稳定、主键选对）。一旦查询形态开始发散，索引或 projection 迟早要补上——Modal 自己也已经把这一点列入下一步。

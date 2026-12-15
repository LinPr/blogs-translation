# Mintlify 基于 ClickHouse Cloud 做实时分析：NPS 提升 30%，成本省下 60%

> 原文标题：Mintlify boosts NPS 30% and saves 60% with real-time analytics on ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/mintlify
> 发布日期：2026-04-14
> 原文作者：ClickHouse

---

## 核心要点

- Mintlify 用 ClickHouse Cloud 替代 PostHog 做面向客户的产品分析：仪表盘加载时间从**几十秒降到 1 秒以内**，NPS 因此提升约 **30%**。
- 关键缺口是 **incremental materialized view（增量物化视图）**：PostHog 不支持，导致每次看板查询都直接扫原始全量数据，既慢又频繁撞上 rate limit，看板直接报错打不开。
- 迁移只花约 **两周**（2025 年秋季）：先双写事件到 PostHog 和 ClickHouse，并行跑查询比对结果，并**在 ClickHouse 里一对一复刻 PostHog 的 event schema**，API 与集成几乎不用改。
- 现在全部事件经 **MSK（Amazon 托管 Kafka）→ ClickPipes → ClickHouse** 单链路入库；按同样负载算，成本比 PostHog 低约 **60%**，且运维投入几乎为零（Nick 估计平均每周 0 小时）。
- 工程建议有三条：高事件量场景用 ClickPipes 读 MSK 而不是直接写；**先建一张统一 events 大表再在上面建物化视图**；迁移用现成工具，别自己造。

## 导读

这是一篇客户案例，讲位于旧金山的文档平台 Mintlify 为什么把产品分析从 PostHog 换成 ClickHouse Cloud，以及换完之后在延迟、成本、运维三方面各拿到了什么。文章的价值在两处细节：一是它把「为什么慢」定位得很清楚——不是数据量问题，而是缺少增量物化视图，导致每次看板访问都退化成全量扫描并撞 rate limit；二是迁移手法克制——双写、并行比对、复刻原 schema，两周完成，客户侧无感。读者还能拿到一组可对照的规模数字（数万家企业、每月数千万开发者、NPS +30%、成本 −60%、每周 0 运维工时）。文末 Nick 的三条经验对新上 ClickHouse 的团队尤其有参考价值。

---

## 摘要

Mintlify 用 ClickHouse Cloud 让数万家企业实时看清数千万开发者如何与他们的内容互动。把 PostHog 换成 ClickHouse 之后，仪表盘加载时间从几十秒降到不足 1 秒，据估算带来约 30% 的 NPS 提升。ClickHouse Cloud 无需任何持续运维，运行成本比 PostHog 低 60%，其架构也足以支撑远超 Mintlify 当前规模的负载。

[Mintlify](https://www.mintlify.com/) 是一个智能知识平台，为 Anthropic、Microsoft、Coinbase、Perplexity 等公司提供帮助中心、支持中心与开发者文档站点，每月服务数千万开发者。

过去一年里，这家公司注意到「谁在读这些文档」发生了重大变化——或者说「什么在读」。流量结构原本是 90% 人类、10% AI 爬虫，如今已是五五开；Mintlify 预计到 2026 年底，AI agent 将占全部流量的 90%。

随着 ChatGPT、Claude、Cursor 这类工具越来越依赖文档，Mintlify 的客户需要快速、可靠地了解人类和 agent 各自如何在消费他们的内容，才能对「该改进什么」做出有依据的判断。但随用量增长，快速且可靠地交付这些数据，比预想的要难得多。

「在用 ClickHouse 之前，打开 Mintlify 仪表盘里的分析页面要加载几十秒，」工程经理 Nicholas Khami 说。「用了 ClickHouse 之后，我们把延迟压到了 1 秒以内——几乎是瞬间打开。」

我们和 Nick 聊了聊：Mintlify 为什么从 PostHog 迁走、为什么选 [ClickHouse Cloud](https://clickhouse.com/cloud)，以及这套东西如何帮他们撑起一个由 AI agent 主导的未来。

## PostHog 不再够用

迁移到 ClickHouse 之前，Mintlify 一开始用 PostHog 做产品分析，把它嵌进自家仪表盘给客户用，当时的改造成本相当低。这套方案起初运行良好，但随着客户基数增长，局限开始显现。

核心问题在架构层面。「PostHog 是个很棒的产品，」Nick 说，「但它不支持[增量物化视图](https://clickhouse.com/docs/materialized-view/incremental-materialized-view)，这导致了极高的延迟。」对 Mintlify 这样多租户的 SaaS 平台而言，数万家企业各自查询自己那份流量分析，这个问题相当严重。

没有增量物化视图，每一次看板访问都会针对全量数据发起原始查询，结果是加载缓慢，还有 rate limit 报错直接把看板打到打不开。「它非常慢，而且会因为那些 rate limit 直接报错，」Nick 说。

在最糟糕的时候，现有分析方案的局限越来越清楚：看板的性能与可靠性问题已经开始显著影响客户体验，并且需要工程团队持续投入精力。团队知道，是时候换一个更能扩展的方案了。

> 💡 **译注**：这里说的不是「PostHog 不够快」，而是「PostHog 的计算位置不对」。没有增量物化视图，聚合只能发生在查询时，于是每个租户的每次看板访问都要重算一遍全量事件的聚合；而当聚合被物化到插入时，查询只剩一次「按键取值」，代价从 O(全量) 降到 O(命中行数)。这也解释了为什么问题在多租户场景下被放大：租户数越多，同一份原始数据被重复扫描的次数就越多，rate limit 只是把这个乘积关系暴露成了显式报错。

## 选择 ClickHouse Cloud

Nick 并非从零开始接触 ClickHouse。加入 Mintlify 之前，他联合创办了搜索 API 创业公司 [Trieve](https://www.trieve.ai/)，那家公司用 ClickHouse 支撑每秒 100 次以上请求的搜索分析。2025 年 Mintlify 收购 Trieve 之后，Nick——以及 ClickHouse——一起加入了 Mintlify，实际上也支撑着 Mintlify 自己的搜索分析。所以当团队开始评估 PostHog 的替代品时，这段亲身经历给了他很扎实的起点。

尽管如此，团队还是做了尽职调查，另外考虑了两种方案。「DuckDB 满足不了我们的需求，我们需要能随客户基数横向扩展的实时分析，」Nick 说。「而 BigQuery 相比 ClickHouse 非常贵，上手也更困难。」

最终，Nick 和团队对 ClickHouse 的熟悉、它易用的程度、活跃的开源社区，以及大量真实世界的实践案例，让这个决定变得很轻松。

接下来的问题是自建还是用 [ClickHouse Cloud](https://clickhouse.com/cloud)。Nick 在 Trieve 是自建过的，清楚那意味着什么。对 Mintlify 来说，有三点把天平推向了托管服务。第一是 ClickHouse Cloud 的 [Query Insights](https://clickhouse.com/docs/cloud/get-started/query-insights)。「你能把一条查询丢进 ClickHouse Cloud，它会告诉你这条查询是不是最优的，这对我们团队来说太重要了，」Nick 说。「它真的替我们扛下了很多负担。」

第二，团队想用 MSK——Amazon 的托管 Kafka 服务——来做数据摄取。以 Mintlify 的数据量，Nick 说，「ClickHouse Cloud 把 MSK 加 VPC peering 配起来，比我们在自己的基础设施上做要容易得多。」

第三，Mintlify 用的是 ECS 而不是 Kubernetes，所以在 EKS 上自建会给自己的部署管理带来可观额外开销。「结果就是，」Nick 说，「用云产品明显更合理。」

## 两周完成迁移

迁移发生在 2025 年秋季，前后大约两周。

团队没有一次性切换，而是把事件**同时双写**到 ClickHouse 和 PostHog，并行查询两边做结果比对。为了把扰动降到最低，他们**在 ClickHouse 里直接复刻了 PostHog 的 event schema**，把相同的处理函数和 API 面一一映射过去。「这让迁移非常顺滑，」Nick 说。「我们几乎不用改 API 接口和集成。」

今天，Mintlify 的所有事件都只走一条链路：经 MSK 通过 [ClickPipes](https://clickhouse.com/cloud/clickpipes)（ClickHouse 原生的摄取服务）进入 ClickHouse。PostHog 上不具备的[增量物化视图](https://clickhouse.com/docs/materialized-view/incremental-materialized-view)如今是 Mintlify 对客户交付分析数据的核心机制，它撑起实时看板，不再需要对全量数据做昂贵的原始查询。

除了面向客户的分析，这些数据还驱动一个内部的 AI Slack bot，让 Mintlify 的 go-to-market 团队以只读方式访问客户数据，帮他们识别高增长客户、做出更有依据的产品决策。「ClickHouse 做这个很合适，」Nick 说。「这些查询跑得比我们之前的方案快得多——之前我们老是撞 rate limit。」

## 分析更快，客户更满意

对 Mintlify 的客户来说，ClickHouse 带来的好处是立刻可见的。在 PostHog 上要加载几十秒的看板，现在不到一秒就返回结果。「迁到 ClickHouse 之后延迟下来了，那些 rate limit 也全没了，」Nick 说。「现在我们的分析每次都能正确、快速地展示给客户——这对提升满意度意义巨大。」

这种满意度体现在 NPS 上，Nick 估计提升了大约 30%。「我们从每周约有 10% 的客户反馈分析有问题，变成了每周零条分析 bug 报告，」他说。「我们不再收到『它不工作』的客户支持消息，这是最好的结果。」

从运维角度看，可能同样有冲击力的是：ClickHouse Cloud 不需要 Mintlify 工程团队做任何持续维护。「我们把它配好，它就一直跑着，」Nick 说。「没有人全职管它。平均下来真的是每周零小时工作。这就是用 ClickHouse Cloud 的好处。」

成本成了一个意外之喜。Nick 估计，在同样的负载下，ClickHouse Cloud 的花费比 Mintlify 之前投在 PostHog 上的少大约 60%——不过他很快补充，成本从来不是驱动因素。「我们真正想要的是产品质量优先于一切，」他说。「省下的钱只是附带收益。」

## 一路上的经验

算上 Trieve 和现在的 Mintlify，Nick 已经落地 ClickHouse 两次，他对考虑做类似迁移的团队有几条建议。

第一，如果你要处理高事件量，用 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 读 MSK。「它比直接写数据高效得多，ClickHouse Cloud 配 ClickPipes 运行得很好，扩展也更平滑，」Nick 说。这条是吃过亏才学到的——Trieve 当时没用 MSK，到 Mintlify 之后这是他最先改掉的事情之一。

第二，**先建一张单一的 events 表，再在它上面建[物化视图](https://clickhouse.com/docs/materialized-views)**。Nick 解释说，物化视图在 ClickHouse 里是一等公民——本质上就是表——所以维护一堆分散的表没什么好处。「如果你为所有事件建一张大表，再在它上面建物化视图，后面会轻松得多，」Nick 说。

最后，他建议使用现成的迁移工具，而不是自己造。「把迁移当作代码来管理很重要，ClickHouse 最近在这方面投入了更多工具，这非常好。」他补充说，从零自己写不值得。

## 面向 agent 时代的扩展

对 Nick 和团队来说，迁到 ClickHouse 完全达成了他们最初的目标。「现在有数千家公司能够每个月查看数千万开发者的流量统计，弄清产品里什么做得好、什么让人困惑、该在哪里打磨或投入时间改进文档，」他说。「作为一名开发者，我为此非常自豪。」

管理层也认同。「我们的 CTO 和 CEO 非常在意客户体验，」Nick 补充道。「我可以告诉你，他们很满意，也信任 ClickHouse 来支撑我们的增长。」

往前看，挑战——也是机会——只会更大。随着 AI agent 流量指数级增长，Mintlify 正大力投入，确保 agent 的体验和人类一样好。这意味着分析只会更重要，而不是更不重要。「我认为使用 Mintlify 的企业会需要非常快、非常可靠的分析，来看清 agent 是怎么用他们产品的、和人类有何不同，」Nick 说。「等我们想清楚哪些洞察最有价值，我们会继续用 ClickHouse 把它们方便地交付出去。」

有了 ClickHouse Cloud，Mintlify 的基础设施是为增长而建的。「我们把架构做了面向未来的设计，足以支撑很多年的扩展，远超我们现在的规模，」Nick 说。「我们增长得非常快，而它离我们看到的性能上限还差得很远。」

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-358-get-started-today-sign-up&utm_blogctaid=358)

---

## 总结

- **换掉 PostHog 的直接触发点是架构缺口，不是功能缺失**：PostHog 不支持增量物化视图，导致每次看板访问都要扫全量数据，在多租户场景下退化为「租户数 × 全量扫描」，最终表现为高延迟和 rate limit 报错。ClickHouse 把聚合从查询时搬到插入时，延迟从几十秒降到 1 秒以内。
- **迁移策略值得抄**：两周内完成，做法是双写 + 并行比对 + 在 ClickHouse 里一对一复刻原 event schema、映射同样的处理函数与 API 面。这样客户侧无感，工程侧回滚成本也低。
- **收益是可量化的三件事**：NPS 约 +30%（每周 10% 客户投诉分析问题 → 零条）、成本约 −60%（同负载对比 PostHog）、运维约每周 0 小时。注意成本节省是附带结果，不是选型驱动力。
- **选型对比的边界**：DuckDB 卡在横向扩展，BigQuery 卡在成本与上手难度。真正让 Mintlify 选托管版而非自建的是 Query Insights、MSK + VPC peering 的易配置，以及团队本身是 ECS 而非 K8s 栈。
- **容易踩的坑**：不要为每条事件流建一堆小表，应该一张 events 大表 + 物化视图；高事件量走 ClickPipes 读 MSK 而不是直接写；迁移用现成工具而不是自研。
- **一句话**：这是「把计算位置从查询时挪到插入时」换来延迟、成本和运维三重收益的典型案例，前提是业务本身是多租户、高事件量、实时看板驱动。

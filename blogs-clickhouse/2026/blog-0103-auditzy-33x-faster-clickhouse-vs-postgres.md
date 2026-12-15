# “如昼与夜之别”：Auditzy 从 Postgres 换到 ClickHouse，查询快了 33 倍

> 原文标题：“Like night and day”: How Auditzy made queries 33x faster by switching from Postgres to ClickHouse
> 原文链接：https://clickhouse.com/blog/auditzy-33x-faster-clickhouse-vs-postgres
> 发布日期：2026-04-17
> 原文作者：Mayank Joshi, Co-Founder and CTO, Auditzy

---

## 核心要点

- 总部在孟买的 Auditzy 把网站体验分析从 Azure 上的 Postgres 迁到 ClickHouse，中位查询从约 **10 秒**降到 **300 毫秒**，约 **33 倍**提速。
- 最复杂的查询也从一整分钟降到约 **15 秒**；20 亿行数据从 **2.5 TB** 压到 **250 GB**，压缩比 **10 倍**。
- 迁移起点是 2023 年 Mayank 读到的 Zerodha 日志架构博客；他先导入 **3 亿行**做 POC，跑团队在 Postgres 上最吃力的那些查询。
- 旧架构是「轻量脚本 → Golang 后端 → AWS Kinesis → Azure 上的 Postgres 集群」；新架构表面上没变，只把落库那一环换成 ClickHouse。
- ClickHouse 的 SQL 兼容性让迁移不必重写查询；团队用 `DoubleDelta`、LZ4、ZSTD 等 codec 进一步压低存储成本。
- 之后推出的 Auditzy Copilot 用 **ClickHouse MCP server** 把自然语言问题翻成数据库查询，让非技术角色也能自助取数。

## 导读

这是一篇客户案例，但讲的重点不是「ClickHouse 有多快」，而是一个实时分析产品在数据量涨上来之后，旧架构是怎么一寸寸拖死团队的：查询要几分钟、批量写入在流量高峰退化成爬行、缓存与物化视图堆出一身技术债，再加上 Postgres 的 index bloat 与 vacuum 需要日常照看。Auditzy 的做法是先拿 3 亿行做 POC 验证，再整个换掉存储，然后才敢在它之上做 Copilot 这类新产品。读完你能拿到几组可直接对标的数字（10s→300ms、2.5TB→250GB），也能看清「换库」这笔账里真正贵的是哪一部分。

---

每一次点击、滚动和页面加载，都在讲述用户如何体验一个网站的故事。Auditzy 于 2022 年成立于印度孟买，它的使命就是捕获这些信号，并把它们变成企业内部不同团队真正用得上的洞察。

「我们把网站速度与业务结果之间的点连起来，」联合创始人兼 CTO Mayank Joshi 说。「一句话概括，Auditzy 帮助品牌监控并优化性能，同时帮他们理解这种性能对业务的影响。」

Auditzy 追踪的信号范围很广。加载时间、视觉稳定性、可交互性这类性能指标，反映一个站点响应得有多快、多流畅；访客画像数据补上浏览器、网络、操作系统、地理位置等上下文；事件追踪则把用户旅程串起来，比如加购、支付、滚动深度与停留时间。

这些洞察的价值取决于谁在看。「技术团队用它们定位性能瓶颈，比如某张图加载太慢、某个布局视觉不稳定，」Mayank 解释，「业务负责人用它们看清网站速度对业务的实际影响，市场与 SEO 团队则用它们跟竞品对比，明确自己所处的位置。」

要在规模上交付并支撑这套愿景，需要一套为速度、韧性和增长而建的现代数据架构。在 [2025 年 7 月孟买的一场 ClickHouse meetup](https://clickhouse.com/videos/mumbai-meetup-auditzy-12jul25) 上，Mayank 讲述了 Auditzy 在 Postgres 上遇到的挑战、为什么决定迁到 ClickHouse，以及如今这套超快、可扩展的架构是什么样子。

原文此处嵌入了一段 YouTube 演示视频：[Auditzy 在孟买 meetup 的分享](https://www.youtube.com/watch?v=7jG8C8lXkpM)。

## Postgres 的痛

Auditzy 最初的架构其实相当简单。数据从网站经一段轻量脚本流进 Golang 后端，后端把事件做转换，再通过 AWS Kinesis 推入位于 Azure 上的 Postgres 集群。

「在数据量还小的时候，这套东西跑得不错，」Mayank 说，「但随着我们开始增长、开始扩容，裂缝就露出来了。」

Auditzy 旧有的、基于 Postgres 的架构：迟缓、脆弱、超负荷运转：

![495743692-3d1f8dca-1c10-4a53-9eac-959666f29300.png](https://cms.clickhouse-dev.com:1337/uploads/495743692_3d1f8dca_1c10_4a53_9eac_959666f29300_56f7ae6437.png)

最大的问题之一是查询延迟，数据量一大就尤其明显。「只要是在一两亿行的数据集上跑查询，耗的就不是几秒，而是几分钟，」他说，「对一个主打实时洞察的产品来说，这显然不理想。」

写入侧也没好到哪里去。流量高峰时批量插入慢得像爬行，而每一次尝试修复——缓存机制、分区、物化视图，甚至自研聚合系统——都只是增加复杂度。「这些绕行方案全都变成了技术债，为了保住性能，我们不得不写大量代码，」Mayank 说。

在此之上还有日复一日的维护琐事。Postgres 需要定期照看，处理索引膨胀（index bloat）和 vacuum 操作。结果是新功能开发被拖慢，卡在漫长的测试周期和无休止的性能调优里。

「挑战越来越多，我们的精力基本都花在维护侧，而不是做产品本身，」Mayank 说。他很清楚自己需要更好的数据库——一个[专为速度、规模和实时分析而造](https://clickhouse.com/resources/engineering/how-to-choose-a-database-for-real-time-analytics-in-2026)的数据库。

## ClickHouse 登场，恰好合身

Auditzy 走向 ClickHouse 的起点是 2023 年，Mayank 偶然读到 [Zerodha 的一篇博客](https://zerodha.tech/blog/logging-at-zerodha/)。这家交易平台把自己的日志基础设施从基于 ELK 的栈迁到 ClickHouse，报告了速度与效率上的巨大收益。「这确实勾起了我的兴趣，」他回忆。等到 Auditzy 自己撞上扩展问题，他决定试试 ClickHouse 是不是答案。

第一步是概念验证。他往 ClickHouse 里导了 3 亿行数据，然后跑团队在 Postgres 上一直很吃力的那些查询。「查询时间的差距就像昼与夜，」他说，「谁会不喜欢飞快的速度呢？」

ClickHouse 在成本上同样划算——「不只是算力，存储侧也一样，这要归功于它的压缩能力」。他特别提到[高级 codec](https://clickhouse.com/docs/data-compression/compression-in-clickhouse)，比如日期时间字段用 `DoubleDelta`，其他类型用 LZ4 和 ZSTD。

> 💡 **译注**：`DoubleDelta` 这类 codec 之所以对时间戳特别有效，是因为它不存绝对值，而是存「相邻增量」再对增量做二次差分——监控、事件类数据的时间戳通常等间隔递增，两次差分后几乎全是 0，压缩比自然高一个量级。反过来说，别把它套在随机跳动的列上，那只会让压缩率变差。选 codec 的原则是「按列的数据形态选」，不是「选最强的那一个」。

得益于 ClickHouse 的 [SQL 兼容性](https://clickhouse.com/docs/sql-reference)，从 Postgres 迁过来比预想的顺。「我们不用从头重写查询，」Mayank 说，「只在各处微调一下，就都跑通了。」数据库的开源模式、强大的社区支持、灵活的托管选项，再加上极少的维护量，让他们更有信心。「它就像钟表一样自己走着，」他补充。

最终，Auditzy 在 ClickHouse 上的体验与 Mayank 从其他用户那里读到的一切吻合：久经实战、为实时分析场景而生，「而且已经被处理万亿行、PB 级数据的品牌在大规模使用，」他说，「Auditzy 和 ClickHouse 配在一起，再合适不过。」

## 新架构，惊人的结果

今天，Auditzy 的架构表面上看起来和过去几乎一样。数据依然从客户端设备进入 Golang 后端，经过 AWS Kinesis，最终落到数据库里。但从 Postgres 换到 ClickHouse，用 Mayank 的话说，「带来了巨大的影响」。

{{< figure src="/images/posts/clickhouse/blog-0103-auditzy-33x-faster-clickhouse-vs-postgres/01-flow.svg" caption="迁移前后唯一改变的环节是最后的落库：采集脚本、Golang 后端、Kinesis 削峰这段链路原样保留，这让迁移的工程量集中在查询与表设计，而不是重写整条管道。" >}}

Auditzy 新的、基于 ClickHouse 的架构：快、可扩展、可靠：

![495743694-a7fa2698-896f-4e35-8d5a-bd518436e0f2.png](https://cms.clickhouse-dev.com:1337/uploads/495743694_a7fa2698_896f_4e35_8d5a_bd518436e0f2_4ed2057f75.png)

最大也最直观的收益是查询速度。在 Postgres 上中位查询大约要 10 秒，如今只要 300 毫秒——33 倍的提升。连过去要拖满一分钟的最复杂查询，现在也大约 15 秒就能完成。「而且我们还在持续把它压下去，」Mayank 说。

存储效率同样亮眼。一份在 Postgres 里占 2.5 TB 的 20 亿行数据，在 ClickHouse 里缩到 250 GB，压缩率 10 倍。「这大幅降低了我们的存储成本，」他说。

用了 ClickHouse，技术债几乎消失了。「以前那些绕行方案——我们全删了，」Mayank 说。从维护中解放出来后，团队能走得更快。「以前我们一个月能发一两个功能。现在我们可以直接查原始数据，随时新建看板或分析。」

## 面向未来的「游戏规则改变者」

Mayank 和团队并没有停在迁移成功这一步。「有了 ClickHouse 带来的性能和底座之后，我们开始问自己：怎么让这些性能数据更容易被理解、更容易被客户用起来？」他说。

答案是 Auditzy Copilot，一个对话式助手，目标是让组织里每个人都能用上实时分析。用户不必在固定看板间翻找，也不用等预制报表，直接用自然语言提问——某个商品详情页为什么比平时慢、结账流程在某个浏览器里表现如何、哪类访客画像转化最好——就能立刻得到答案。

在幕后，ClickHouse 提供速度，LLM 提供智能，[ClickHouse MCP server](https://clickhouse.com/blog/integrating-clickhouse-mcp) 则是两者之间的桥：把自然语言提示翻成数据库查询，并实时返回结果。这个设想是让分析变得更动态、更可及、更协作。开发者仍然可以深入细节，而市场、产品经理和业务负责人可以自己产出洞察，不必排队等分析师或工程师。

对 Mayank 和 Auditzy 团队来说，迁到 ClickHouse 从来不只是为了解决眼下的瓶颈，而是为未来打地基。

「ClickHouse 对我们来说是游戏规则的改变者，」他说，「不只是看板的用户体验，也包括开发者体验。它让我们可以按实时的方式思考，把注意力放回做产品，而不是照看基础设施。」

准备好改造你团队的数据作业方式了吗？[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

## 总结

- **量级参考**：中位查询 10 秒 → 300 毫秒（33 倍），最复杂查询 60 秒 → 约 15 秒，20 亿行 2.5 TB → 250 GB（10 倍压缩）。这些是同一份数据、同类查询的前后对比，比基准测试更能说明「换库」的实际收益。
- **先 POC 再迁移**：3 亿行、跑真实痛点查询，是这个案例里最值得抄的一步——它把「要不要迁」从架构辩论变成了可测量的结果。
- **Postgres 的真正瓶颈常在维护，而非查询**：index bloat、vacuum、缓存与物化视图的绕行方案，形成的是持续消耗研发产能的隐性成本，这部分往往比延迟更贵。
- **迁移成本低的前提是 SQL 兼容**：查询不用重写、只做微调，才让「表面架构不变、只换落库那一环」成为可行方案。
- **适用边界**：这是面向实时分析（高写入、大范围扫描、聚合）的负载；如果你的事务型工作负载需要强一致的多行更新与点查，ClickHouse 并不是 Postgres 的替代品，两者并存更常见。

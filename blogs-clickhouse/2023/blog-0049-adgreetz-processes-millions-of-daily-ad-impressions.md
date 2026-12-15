# AdGreetz 如何用 ClickHouse Cloud 处理每天数百万次广告曝光

> 原文标题：How AdGreetz Processes Millions of Daily Ad Impressions with ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/adgreetz-processes-millions-of-daily-ad-impressions
> 发布日期：2023-04-26
> 原文作者：Elissa Weve

---

## 核心要点

- AdGreetz 的日广告曝光事件为 **500–600 万**，峰值期达到 **2000–3000 万**，全部经 Cloudflare Workers 异步处理并写入 ClickHouse。
- 数据栈经历了 **AWS Athena → Snowflake（试了约一个月）→ ClickHouse** 的迁移；放弃 Snowflake 的直接原因是成本——标准计划、小规格算力，价格接近 ClickHouse Cloud 的 **6 倍**。
- 换到 ClickHouse Cloud 生产实例后，查询时间从**数秒降到亚秒**，同时才拿到 **materialized views**（Snowflake 的标准计划里没有）。
- Worker 只支持 HTTP、不支持 TCP，而 ClickHouse 的 [HTTP/REST 接口](https://clickhouse.com/docs/en/interfaces/http)可以直接接收 JSON 并写入，因此**不需要 Kafka 这类聚合组件**，架构被显著简化。
- 当前存量约 **12.5 亿行**，靠 ClickHouse 的压缩能力控制存储开销；聚合用 materialized views，按时间分区，看板用 Metabase 输出给合作伙伴。
- 多租户隔离不靠分表，靠 **view 按 customer 过滤**，在共享表之上加一层安全边界。

## 导读

这是一篇客户案例，讲一家 AdTech/MarTech 公司怎么把自己从「买得起的数据库跑不动、跑得动的买不起」的困境里解出来。AdGreetz 的业务特点是写入极碎——每次曝光一个事件、由全球边缘的 Cloudflare Worker 异步投递；读取则要求亚秒级聚合，而且要按客户隔离后直接对外给合作伙伴看。文章给出的答案是把这两件事交给 ClickHouse：HTTP 接口吞掉碎写入、materialized views 承接聚合、view 做租户隔离。价值不在于「ClickHouse 很快」这句结论，而在于它说明了巨型 AdTech 之外的中小团队怎样用尽量少的组件把这条链路搭起来。

---

[AdGreetz](https://www.adgreetz.com/) 是业界领先的 AdTech 与 MarTech 个性化平台，专注于创建和分发数百万条智能、数据驱动、超个性化的广告与消息。其触达覆盖 26 个渠道，包括 email、app、Meta、Google/YouTube、TikTok、CTV/OTT 以及程序化平台——AdGreetz 每天要处理数百万次广告曝光。当 AdGreetz 需要一个高性能、高性价比的方案来满足数据存储与分析需求时，ClickHouse Cloud 成为理想选择：查询速度令人满意、客户支持出色、价格可负担。

## AdGreetz 的数据处理历程：从 AWS Athena 到 Snowflake，最终到 ClickHouse

最初，AdGreetz 用 AWS Athena 满足数据处理需求，但它难以应对不断增长的性能与数据要求。随后他们转向 Snowflake，试验了大约一个月，但以他们的数据量和查询性能需求来看，成本高得无法承受。AdGreetz 高级软件工程师 Noor Thabit 解释说：「作为一家 AdTech 公司，数据自然是我们业务的核心，而我们有很多数据。对一家小型创业公司的预算来说，从 Snowflake 得到的价值并不高。以我们获得的性能和功能而言，它太贵了。所以我们开始寻找替代方案。」

这次寻找把他们带到了 ClickHouse，它以低得多的成本提供了高性能分析。AdGreetz 尤其对查询速度、丰富的功能，以及使用 ClickHouse Cloud 时的性价比印象深刻。Noor 强调：「用 Snowflake 时，我们用的是标准计划、小规格算力，成本却接近 ClickHouse Cloud 的六倍。我们得到的是几秒的查询时间，而且没有 materialized views。用 ClickHouse Cloud 的生产实例，我们拿到的是亚秒级查询时间，还有 materialized views。对我们来说，这个迁移决定根本不需要犹豫。」

Noor 也称赞了客户支持：「除了出色的性能，真正打动我们的是客户支持。他们非常棒。每次我们遇到小问题或一般性疑问，支持团队的回复都很快，而且确实有帮助。如果是事故或重大问题，支持团队会花时间复现问题并给出修复方案。必要时他们还会和我们安排一对一的会议。这一直很令人惊喜，而且至今保持稳定。」

## ClickHouse 与 AdGreetz 的高流量广告曝光技术栈无缝集成

AdGreetz 每天处理 500–600 万次广告曝光事件，繁忙时段峰值可达 2000–3000 万。这些曝光事件来自全球各地的广告投放客户端，因此低延迟架构至关重要。为处理这些事件，他们使用 Cloudflare Workers 逐个异步处理。每个 Worker 一次处理一个事件，先向客户端返回成功响应，同时在后台处理并丰富该事件。完成后，Worker 异步地把数据插入 ClickHouse。目前 Cloudflare Workers 只支持 HTTP 连接，不支持 TCP。而 ClickHouse 恰好适合这一点，因为它接受 HTTP 请求，可以直接插入 JSON 负载，无需转换成 SQL 格式。这种顺畅的兼容性简化了架构，省掉了像 Kafka 这样的聚合组件。此外，能用 TypeScript 通过 HTTP 查询数据库，缩短了上手时间，也让架构保持简单。在存储约 12.5 亿行数据的情况下，ClickHouse 的数据压缩能力有效地控制了存储需求。

![AdGreetz image1v3.png](https://clickhouse.com/uploads/Ad_Greetz_image1v3_b5523899d3.png)

**AdGreetz 广告处理架构概览**
- AdGreetz 每天从大量 tag 投放服务器接收数百万个事件。
- 这些事件被发送到 Cloudflare Workers 处理。
- Cloudflare Workers 解析事件数据、做丰富，然后发送给 ClickHouse。
- ClickHouse 通过 [HTTP/REST 接口](https://clickhouse.com/docs/en/interfaces/http)和[异步插入](https://clickhouse.com/docs/en/optimize/asynchronous-inserts)来处理数据写入。

> 💡 **译注**：为什么「Worker 只支持 HTTP」反而是优势？因为 Kafka 这类组件的存在意义是把「每事件一次写入」聚成「每条消息一次批量写入」，好让数据库少生成 part 文件。ClickHouse 的 HTTP 接口本身能解析 JSONEachRow，配合 async inserts 会在服务端自动攒批，把聚合这件事从架构里挪进了数据库——少一个组件，就少一份运维和一份延迟。

为了优化成本与性能，AdGreetz 在 ClickHouse 里用一张主表加上 [materialized views](https://clickhouse.com/docs/en/guides/developer/cascading-materialized-views)来存聚合结果。他们按时间分区数据，用 Metabase 做看板和报表，再把报表对外提供给合作伙伴——这些合作伙伴是终端客户的中介。他们用 view 按客户过滤数据，确保不同客户的数据之间安全隔离。Noor 强调这层安全的重要性：「我们有一个按客户过滤数据的 view，在客户之间提供了一层安全隔离，而不需要把数据拆进不同的表。」

![Metabase-ss-1.png](https://clickhouse.com/uploads/Metabase_ss_1_8dea9d2a84.png)
![metabase-ss-2.png](https://clickhouse.com/uploads/metabase_ss_2_724f50c6fb.png)
![Screenshot 2023-03-21 at 2.49.55 PM.png](https://clickhouse.com/uploads/Screenshot_2023_03_21_at_2_49_55_PM_397baefd7e.png)
_面向用户、实时的广告表现看板，供 AdGreetz 的合作伙伴查看聚合后的曝光数据_

作为一套高性能、高性价比、可扩展的分析方案，ClickHouse 已被证明是 AdGreetz 技术栈中不可或缺的一环。它让每天数百万次广告曝光得到高效处理，而其可扩展的架构也能适应 AdGreetz 未来的增长和数据量上升。ClickHouse 及其特性的引入，帮助 AdGreetz 交付个性化、数据驱动的广告体验。

访问：[https://www.adgreetz.com/](https://www.adgreetz.com/)

---

## 总结

- **迁移的驱动力是成本单价，不是功能缺失**：Snowflake 标准计划在小规格算力下已经比 ClickHouse Cloud 生产实例贵近 6 倍，而且性能更差（数秒 vs 亚秒）、还缺 materialized views。对小团队来说，这个差价足以决定技术选型。
- **边缘 Worker + HTTP 写入是一条可复制的轻量路径**：Cloudflare Workers 受限于 HTTP 与 TCP 的差别，本来需要中间层，但 ClickHouse 直接吃 JSON 负载、服务端自动攒批，于是 Kafka 被省掉。代价是写入侧的批量控制变弱，需要靠 async inserts 的参数调优。
- **规模定位要清醒**：日事件量 500–600 万、峰值 2000–3000 万，存量 12.5 亿行——这是 ClickHouse 的舒适区，可以单集群跑得很好；这套架构的价值是"少组件"，而不是"极限吞吐"。
- **多租户优先用 view 过滤而非分表**：共享主表 + 按 customer 过滤的 view，省掉了表数量爆炸带来的 part 与 merge 压力，但隔离强度依赖 view 定义的正确性，任何绕过 view 的直连都是漏洞。
- **聚合放在 materialized views、明细留在主表**：按时间分区配合 Metabase 出报表给合作伙伴，是 AdTech 场景里最省事的组合；不过 materialized view 只管新写入的数据，历史回补需要另外安排。

一句话：当写入是「碎而多」、读取是「快而聚合」时，把 Kafka 换成 ClickHouse 的 HTTP + async inserts，往往比加组件更划算。

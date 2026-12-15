# 伦敦 Meetup 回顾：PostHog 如何扩充分析能力，以及 HouseWatch 首次亮相

> 原文标题：London Meetup Report: Scaling Analytics with PostHog and Introducing HouseWatch
> 原文链接：https://clickhouse.com/blog/london-meetup-report-scaling-analytics-with-posthog-and-introducing-housewatch
> 发布日期：2023-06-30
> 原文作者：ClickHouse Editor

---

## 核心要点

- PostHog 已累计追踪超过 500 亿个事件，单是 `events` 表里的一列就有约 62 TB 未压缩数据，查询涉及的未压缩数据总量在数百 TB 量级。
- 最大的性能拐点来自两件事：给 `events` 表加物化列（materialized column），以及用「person overrides」表处理可变的用户 ID——后者让 Y Combinator 的查询从平均 18 秒降到 1 秒，P95 从 60 秒降到 4 秒。
- PostHog 从 Postgres 迁到 ClickHouse 才撑住了增长，但仅靠列式存储并不够，真正决定体感的是数据建模方式。
- 2023 年 5 月 25 日伦敦 Meetup 上，PostHog 联合创始人兼 CTO Tim Glaser 同时发布了 HouseWatch：一个可 Docker 部署的 React 应用，用于监控和管理 ClickHouse。
- HouseWatch 提供长查询 Top 10、schema 统计与磁盘占用分析、查询终止与前后向迁移管理，把日常 DBA 操作收敛到一个界面里。
- 这场分享的核心结论是：ClickHouse 的写入吞吐不是瓶颈，查询慢通常是因为读了很多不需要的列，或者被「去重用户」这类语义需求拖住。

## 导读

这篇是 ClickHouse 伦敦用户组 Meetup 的回顾稿，主角是做开源产品分析平台的 PostHog。文章不铺垫概念，直接讲三个真实问题：读 JSON 字段为什么慢、按唯一用户聚合为什么难、以及怎么在慢查询场景下给用户一个「用精度换速度」的开关。后半段介绍 PostHog 同期开源的 ClickHouse 管理工具 HouseWatch，回答「集群跑起来之后日常怎么盯」这件事。读完你能拿到两份可复用的经验：一份是事件表建模清单，一份是 ClickHouse 运维面板该看哪些指标。

---

<iframe width="764" height="430" src="https://www.youtube.com/embed/9VKfiz-MzvQ" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>

2023 年 5 月 25 日，在伦敦的 ClickHouse Meetup 上，[PostHog](https://posthog.com/) 联合创始人兼 CTO Tim Glaser 介绍了他们的新项目 [HouseWatch](https://posthog.com/blog/introducing-housewatch)——一套用于监控和管理 ClickHouse 的开源工具集。在演讲中，他还分享了 PostHog 如何处理海量分析查询，以及在扩容、优化和运维管理上的策略。

PostHog 是一套开源解决方案，把多种分析工具整合进同一个平台。用户可以在其中执行复杂的漏斗查询、可视化趋势、过滤产品分析数据，从而获得关于用户行为的有效洞察。

PostHog 拥有一个活跃的开发者社区，GitHub star 数超过 10,000。它已追踪超过 500 亿个事件（主要发生在其美国云上），管理的数据量相当可观。仅 `events` 表的一列，就承载了约 62 TB 未压缩数据。查询所涉及的未压缩数据总量在数百 TB 量级。

## PostHog 的功能：会话回放、功能开关与无缝数据集成

PostHog 提供了若干差异化能力，既能简化操作，也能给出关键洞察。会话回放让用户实时观察网站上的真实交互，用于深入分析。功能开关（feature flags）让特定用户群先体验新功能，支撑数据驱动的产品决策。此外，PostHog 的高级事件管道支持把数据无缝传输到其他系统，将生成的洞察有效整合起来。

![posthog_1.png](https://clickhouse.com/uploads/posthog_1_bce1040450.png)

## 借助 ClickHouse 提升可扩展性

PostHog 通过[从 Postgres 迁移到 ClickHouse](https://posthog.com/blog/how-we-turned-clickhouse-into-our-eventmansion) 并借助 AWS 服务器，成功扩充了平台容量，有效承接了不断增长的用量需求。面对慢查询和用户数据聚合问题，PostHog 引入了针对性的优化。

### 挑战一：优化 JSON 字段读取

PostHog 遇到的一个重大挑战，是读取 JSON 字段带来的性能影响。尽管 ClickHouse 处理这类读取已经相当高效，但面对最大客户那种涉及数十亿事件的查询，速度仍然会慢下来。为此，PostHog [给 `events` 表引入了物化列](https://posthog.com/blog/clickhouse-materialized-columns)：先识别出使用频率最高的列，再把它们物化出来。这项优化显著改善了查询性能，缩短了处理时间。

![posthog_2.png](https://clickhouse.com/uploads/posthog_2_b0575d359b.png)

### 挑战二：按唯一用户聚合

在按唯一用户聚合数据这件事上，PostHog 面对的是一个更复杂的问题。用户 ID 是可变的，而且还需要合并来自不同来源的用户数据，传统做法因此效率低下。为了跨过这个障碍，PostHog 实现了一套基于 person override 表的模式：不去直接修改事件数据，而是把新老 person ID 连同版本号存进一张独立的表。这样在需要时把正确的 person ID 关联进来，就能高效地查询和聚合。更具体地说：

1. 新建一张 "person overrides" 表：它与主事件表分离，存储老的 person ID、新的 person ID，以及一个版本标识（用来判断哪个是最新的）。
2. 随事件写入的 person ID 是被认为正确的那个：在约 96% 的情况下它确实正确。但如果发生合并（例如某人登录了，或者一个匿名用户变成了登录用户），就往 person overrides 表里追加一行。
3. 查询时使用 person overrides 表：执行查询时把这张表 join 进来，然后使用被覆盖后的 person ID，或者事件上原本的 person ID。
4. 定期按覆盖表刷新 person ID：为了防止 person overrides 表无限膨胀，他们跑一个作业，按覆盖表更新 person ID，把所有变更折叠回去，从而保持查询速度。

![posthog_3.png](https://clickhouse.com/uploads/posthog_3_d20847a2c5.png)

这些优化对性能的影响非常明显。正如 Tim Glaser 强调的：「Y Combinator 的查询从平均 18 秒降到了 1 秒，P95 查询从 60 秒降到了 4 秒。」性能的提升让数据分析更高效，也就意味着更快的洞察和更好的决策。

### 额外优化：用采样换性能

PostHog 意识到，把查询性能的控制权交给用户是有价值的。为此他们引入了采样功能，让用户在精度和速度之间做取舍。界面上提供一个可调采样率的按钮，用户可以借此加速查询、快速拿到结果——在负载高峰或系统吃紧的时候尤其有用。

> 💡 **译注**：这里的采样为什么能救急？ClickHouse 的查询耗时基本随「要扫描的 granule 数」线性增长，而 `SAMPLE` 子句让引擎只在每个 granule 里挑一部分行来读，扫描量直接按比例下降。代价是聚合结果有统计误差——对「趋势大概怎么走」这类问题可以接受，对「这个月要收多少钱」就绝对不行。所以 PostHog 把开关交给用户，而不是由系统全局降精度：谁承担误差，谁来做决定。

## 介绍 HouseWatch——让 ClickHouse 管理更顺

PostHog 发布了 [HouseWatch](https://posthog.com/blog/introducing-housewatch)，一个可通过 Docker 部署的 React 应用，为 ClickHouse 基础设施提供更强的可见性和控制力。这个工具通过丰富的查询监控和操作管理能力，简化了 ClickHouse 的日常管理。

HouseWatch 支持实时查询监控，给出关键性能指标。用户可以快速判断查询表现、定位潜在瓶颈，从而改进决策过程。

### 监控长查询

HouseWatch 让用户能轻松找出并监控长时间运行的查询。工具会清晰列出执行时间最长的 Top 10 查询，用户可以迅速定位到相关的团队或参数，从而有针对性地优化，提升整体查询性能。

### Schema 统计与磁盘占用分析

借助 HouseWatch，用户可以拿到有价值的 schema 统计信息。工具会给出 ClickHouse 中最大表的概览，便于做磁盘占用分析。进一步下钻到单张表，还能看出最大的列是哪些，从而主动优化存储、提升性能。

### 简化运维与查询控制

HouseWatch 通过提供必要的管理能力来理顺 ClickHouse 运维。用户可以随时终止正在运行的查询，不必再手工介入。此外，HouseWatch 还包含一套迁移管理系统，允许用户创建前向和后向迁移，简化数据库 schema 变更，保证运维流程顺畅。

![posthog_4.png](https://clickhouse.com/uploads/posthog_4_6be1ed1bad.png)

PostHog 的开源产品为用户提供了做产品分析、会话回放、功能开关和实验的强大工具。通过物化列和 person overrides 表这类优化与创新，PostHog 显著提升了查询性能。HouseWatch 的推出则帮助理顺了 ClickHouse 的管理，提供有价值的洞察、查询控制和更简化的运维。正如 Tim 所说：「我们致力于革新数据管理，为 ClickHouse 用户交付非凡的价值。」

### 更多细节

- 这场演讲于 2023 年 5 月 25 日在 [伦敦 ClickHouse Meetup](https://www.meetup.com/clickhouse-london-user-group/events/292892824/) 上进行
- 演示材料已发布在 [GitHub 上](https://github.com/ClickHouse/clickhouse-presentations/blob/master/meetup75/Serving%205m%20analytics%20queries%20a%20month%20with%20ClickHouse%20-%20PostHog.pdf)

---

## 总结

- **迁到列式存储只是起点，建模才是杠杆。** PostHog 从 Postgres 搬到 ClickHouse 解决了吞吐问题，但真正把查询从 18 秒压到 1 秒的，是物化列和 person override 表这两处数据建模决策。
- **物化列解决「读得多、用得上少」。** 事件表里的 JSON 属性字段有几十上百个，查询通常只碰其中几个；把高频字段物化成独立列，等于让引擎只读需要的列，避免解析整块 JSON。
- **可变维度不要在事件行上原地改。** 用户 ID 会因登录、身份合并而变化，直接 UPDATE 事件表在 ClickHouse 里代价极高；用「覆盖表 + 版本号 + 定期折叠」的方式换来的是写入侧只追加、读取侧 join 一次。
- **精度是可以商量的资源。** 采样把「快但可能有误差」变成用户可选的开关，适合探索型查询，不适合计费或对外报表。
- **管理工具要和查询监控一起上。** HouseWatch 的价值不在仪表盘好看，而在能直接看到最慢的 10 条查询、最大表和最大列，并把「终止查询」「迁移管理」这类高频操作集中起来。
- **这类 Meetup 回顾不含架构推导。** 本文是演讲记录，讲的是结论和数字，具体实现细节需回到 PostHog 自己的工程博客和演示 PDF。

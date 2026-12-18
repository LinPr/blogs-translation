# ClickPipes 正式 GA

> 原文标题：ClickPipes is Now Generally Available
> 原文链接：https://clickhouse.com/blog/clickpipes-is-generally-available
> 发布日期：2023-09-26
> 原文作者：Ryadh Dahimene

---

## 核心要点

- ClickPipes——ClickHouse Cloud 的持续数据摄取服务——在 2023 年 9 月 26 日**正式 GA**，距 7 月中旬的 private beta 仅两个多月。
- GA 版本新增 5 项能力：支持 Confluent Cloud schema registry（**JSON_SR**）、支持 **Amazon MSK**、ClickPipes 专属指标、扩展数据类型（`FixedString`、`Date`、`DateTime`、`Tuple`、`Array`、`JSON`）、以及 UI/UX 与可靠性改进。
- 定位是「打开即用的持续摄取」：选数据源与格式、调好 schema、管道就开始跑，无需自己运维采集链路。
- 当时的数据源主线是 Kafka（含 Confluent Cloud 与 Amazon MSK），后续才扩展到对象存储、数据库 CDC 等更多类型。
- 指标面板直接给出已摄取数据的条数与体积，以及错误情况，属于「管道是否健康」的第一现场。

## 导读

ClickPipes 是 ClickHouse Cloud 里负责「把外部数据持续接进来」的那一层。它在 2023 年 7 月以 private beta 亮相，两个月后 GA，这篇文章就是那次 GA 的公告。篇幅不长，价值主要在两张清单：GA 相比 beta 补了什么（schema registry、MSK、指标、数据类型），以及当时官方给 ClickPipes 定的四条产品主张（易上手、持续摄取、为速度与规模设计、解锁实时分析）。把这篇和后来的对象存储、CDC、Pub/Sub 连接器放在一起看，能清楚看到 ClickPipes 从「Kafka 摄取工具」长成「通用摄取层」的路径。

---

为实时分析应用提取有价值的洞察，往往取决于能否拿到新鲜且干净的数据。能顺畅地访问这些数据，对数据驱动的决策来说是决定性的改变。

今天在 ClickHouse，我们非常高兴地[宣布 ClickPipes 正式 GA](https://clickhouse.com/blog/clickhouse-announces-clickpipes?loc=clickpipes-ga-blog)——这是 [ClickHouse Cloud](https://clickhouse.com/cloud?loc=clickpipes-ga-blog) 的持续数据摄取服务。

这对 ClickHouse Cloud 来说是一个重要的里程碑。ClickPipes 在 7 月中旬以 [private beta](https://clickhouse.com/blog/clickhouse-cloud-clickpipes-for-kafka-managed-ingestion-service?loc=clickpipes-ga-blog) 首次发布以来，已被多家组织用来成功落地实时分析场景，让它们能轻松摄取数据，并把精力放在真正重要的部分：借助 ClickHouse 无与伦比的性能提取洞察。

为这次 GA，我们为 ClickPipes 增加了以下功能：

- 支持 Confluent Cloud 的 schema registry（JSON_SR）
- 支持 Amazon MSK
- ClickPipes 专属指标，位于详情面板中，用于展示已摄取数据的条数与体积，以及可能存在的错误
- 支持更多数据类型，包括 `FixedString`、`Date`、`DateTime`、`Tuple`、`Array`、`JSON`
- UI/UX 与可靠性改进

![ClickPipes 一分钟演示](https://clickhouse.com/uploads/clickpipes_1mn_min_0c61fc05dc.gif)

ClickPipes 的关键特性包括：

- **简单直观的数据接入**：搭建一条新的摄取管道只需几步。选择数据源与格式、调整 schema，然后让管道跑起来。
- **为持续摄取而构建**：ClickPipes 替你管理持续摄取管道，你不必自己管。配置好管道，剩下的交给我们。
- **为速度与规模而设计**：ClickPipes 提供应对数据量增长所需的可扩展性，确保你的系统能从容应对未来的需求。
- **释放实时分析能力**：基于我们在实时数据管理系统上的深厚积累，ClickPipes 处理了实时摄取的复杂度，以换取最优性能。

> 💡 **译注**：这次 GA 里最容易被低估的是「专属指标」和「更多数据类型」两项。前者决定了管道出问题时你能不能第一时间看到——没有指标时，摄取停滞只能靠查询结果变少来反推；后者决定了源端的 schema 能不能原样落表，早期不支持 `Tuple`、`Array` 这类嵌套类型时，用户往往得在源端把结构拍平，代价是后续查询要么多写 JOIN 要么丢精度。schema registry 支持同理：它把「schema 演进」这件事从人工同步变成自动跟随，是能否长期运行的关键。

![ClickPipes GA 时的详情面板](https://clickhouse.com/uploads/Screenshot_2023_09_26_at_12_31_29_6f3bdb8962.png)

## 今天就试试 ClickPipes！

你可以在这里找到文档和上手教程：[从这里开始](https://clickhouse.com/docs/en/integrations/clickpipes)。一如既往，我们很乐意听到你的反馈和建议（[联系我们](https://clickhouse.com/company/contact?loc=clickpipes-ga-blog)）。

## 链接：

- [新闻稿](https://clickhouse.com/blog/clickhouse-announces-clickpipes?loc=clickpipes-ga-blog)
- [ClickPipes 网站](https://clickhouse.com/cloud/clickpipes?loc=clickpipes-ga-blog)
- [视频演示](https://clickhouse.com/videos/clickpipes-demo?loc=clickpipes-ga-blog)
- [文档](https://clickhouse.com/docs/en/integrations/clickpipes)

---

## 总结

- **GA 意味着可以上生产**：ClickPipes 在 2023-09-26 从 private beta 转为 GA，此后成为 ClickHouse Cloud 官方推荐的持续摄取路径。
- **GA 补齐的是生产必需项**：Confluent Cloud schema registry（JSON_SR）、Amazon MSK、专属指标、更宽的数据类型覆盖，这四项分别对应 schema 演进、托管 Kafka 兼容、可观测性和落表保真度。
- **产品主张是「免运维」**：用户只负责选源、选格式、调 schema，订阅生命周期与投递由服务侧承担。
- **当时的边界要记清**：这一版的数据源主线仍是 Kafka 生态，对象存储、数据库 CDC、Pub/Sub 等连接器是后续才陆续加入的。
- **看演进更有价值**：把这篇与后续的对象存储 unordered 模式、CDC 连接器、Pub/Sub 连接器对照，可以看出 ClickPipes 的设计一直围绕同一个目标——把「数据怎么进来」这件重复劳动从用户手里拿走。

# 金融科技领军企业 Juspay 用 ClickHouse 实时分析每日 5000 万笔以上支付交易

> 原文标题：Fintech Leader Juspay Analyzes Over 50 Million Daily Payment Transactions in Real-Time with ClickHouse
> 原文链接：https://clickhouse.com/blog/juspay-analyzes-payment-transactions-in-real-time-with-clickhouse
> 发布日期：2023-03-10

---

## 核心要点

- Juspay 每天处理 **5000 万笔以上**支付交易，服务 Amazon、Google、Vodafone 等商户，用 ClickHouse 支撑端到端支付方案的 A/B 测试、监控与实时商户看板。
- A/B 测试要覆盖最近 7 天的交易，**每天约 600 GB、合计约 4 TB**；ClickHouse 能对全部低基数（low cardinality）列做 `GROUP BY`，在每天 5000 万笔交易下可承载**多达 10,000 个维度**。
- 从 BigQuery 迁到 ClickHouse 后，这块负载的运营成本下降 **10 倍**；BigQuery 此前仅数据扫描费用就超过**每天 1000 美元**。
- 技术栈是 **Kafka + ClickHouse + Grafana**：在 Kafka 中做转换，通过 Kafka engine 把队列数据写入 ClickHouse，再用 Grafana 可视化。
- 团队建议不要把 ClickHouse 当黑盒：用 roll-up 与 view 收口对原始数据的访问，避免在高基数字段上随意 join。

## 导读

这是一篇客户案例：一家支付编排（payments orchestration）厂商如何在大促式的高频发布节奏下，既保证每次发布不拖垮线上支付，又把成本压下来。Juspay 的痛点很具体——支付、支付网关、支付方式相关的参数成千上万，新版本的影响面极难评估，而 A/B 测试的数据量又不是传统关系库能扛的。答案是用 Kafka 做转换与缓冲、ClickHouse 做多维聚合与比对、Grafana 做呈现，并借 ClickHouse 的 roll-up 与 view 把「谁能查什么」约束住。读完能拿到一套可直接对照的评估框架：什么负载该留在 BigQuery，什么负载该搬到 ClickHouse。

---

[Juspay](https://juspay.in/) 是一家印度金融科技公司，它用 ClickHouse 为其端到端支付解决方案和实时商户看板提供 A/B 测试与监控能力。Juspay 每天为客户（包括 Amazon、Google 和 Vodafone）处理 5000 万笔以上交易，选择 ClickHouse 正是因为它能处理如此规模的数据量。

Juspay 已在支付行业确立了先驱地位，并持续推动这一领域的创新。Juspay 的使命是简化商户的在线支付流程，它扮演着支付服务提供方与商户系统之间的中间层角色。

为了让企业拥有顺畅的交易环境，Juspay 必须提供监控与分析服务，以确保支付系统按预期运行。Juspay 需要一个能帮助他们做出数据驱动决策的解决方案。

面对形形色色的商户及其不断变化的需求，Juspay 必须跟上频繁的发布节奏——往往是每天多次发布，形式可能是灰度（staggered）也可能是全量。因此，他们需要一个监控方案，既能让团队维持这种快速发布节奏，又能安心确认最新版本没有影响正在运行的支付系统。

## Juspay 借助 ClickHouse 改善 A/B 测试之路

ClickHouse 被选为支撑 Juspay 关键 A/B 测试与监控需求的方案。作为支付编排方，Juspay 拥有数千个与支付、支付网关以及不同支付方式相关的参数。因此，一个新版本在各个维度上可能造成的影响是巨大的。

ClickHouse 让 Juspay 可以比较版本 A 与版本 B 的成功率百分比，并在新版本表现不佳（成功率更低）时做出判断。这种情况下就会执行回滚——在新版本本预期能提升性能、结果却影响了其他服务的场景里，这一点尤其有用。

传统关系型数据库无法完成这一层级的分析，原因是 A/B 测试产生的数据量极其庞大。这些测试覆盖最近七天的交易，每天约 600 GB，合计约 4 TB。借助 ClickHouse，Juspay 可以按低基数字段的全部列做分组——在每天 5000 万笔交易的情况下，这可以达到多达 10,000 个维度。

![Juspay architecture diagram.png](https://clickhouse.com/uploads/Juspay_architecture_diagram_8326aff206.png)
_用 ClickHouse 做 A/B 测试与监控_

在监控与 A/B 测试方面，Juspay 使用 Kafka、ClickHouse 和 Grafana 的组合。他们监控活跃日志并在 Kafka 中执行转换，然后利用 Kafka 队列通过 Kafka engine 把数据传输到 ClickHouse。

![Juspay Grafana dashboard.png](https://clickhouse.com/uploads/Juspay_Grafana_dashboard_bd00127f20.png)
_用 Grafana 对 A/B 测试数据做可视化与分析_

## 用 ClickHouse 打造实时商户看板

Juspay 还需要一个方案，为商户提供实时分析以及对其系统性能的实时视图。借助 ClickHouse，商户可以轻松追踪自己的交易，并实时监控交易的成功或失败状态。

ClickHouse 这套架构中使用了 bash 脚本编写的 CRON job 来执行 ETL（抽取、转换、加载）流程，把数据摄入系统。这些数据随后被用于构建实时分析的自定义看板。

![Juspay merchant dashboard.png](https://clickhouse.com/uploads/Juspay_merchant_dashboard_326880f7ad.png)
_用 ClickHouse 构建的商户实时分析看板_

## 切换到 ClickHouse 后成本下降 10 倍

Juspay 此前一直在用 GCP 上的 BigQuery，但数据扫描的成本很快累积起来，达到每天 1000 美元以上。为了削减开支，他们开始寻找更具成本效益的方案。

把这部分负载切到 ClickHouse 后，他们的运营支出降低了 10 倍。某些类型的查询仍在用 BigQuery，例如需要针对特定 id 出报表、且需要对 id 做 join 的场景。但所有聚合与实时分析都改用 ClickHouse。ClickHouse 不仅以令人印象深刻的效率解决了他们的问题，所需的基础设施投入也显著低于 BigQuery。

> 「ClickHouse 以基础设施成本的一小部分，非常高效地解决了我们大部分问题。在我们的账本上，这是好得多的优势。」——该项目软件开发工程师 Tamil Selvan 表示。

> 💡 **译注**：这个「10 倍」要从两个方向读。一是 BigQuery 按扫描字节计费，而 A/B 测试要反复扫最近 7 天的明细，扫描量随查询次数线性放大，账单自然失控；ClickHouse 是自建/自管资源，成本与查询频次解耦。二是「并非全部搬走」才是真实工程决策——需要按 id join 的点查仍留在 BigQuery，把列存 OLAP 引擎用在聚合与实时分析上，才是成本与能力的平衡点。

## 最大化 ClickHouse 的价值

ClickHouse 是一个高性能数据平台，提供 roll-up 与 view，用于对原始数据实施受控访问。这有助于避免数据使用中的错误，例如对高基数（high cardinality）字段做 join，并能有效管理资源。

> 「ClickHouse 有很多优势；不过我们建议不要把它当成黑盒。虽然你可以运行任何类型的查询并拿到数据，但最好以正确的方式使用 ClickHouse，才能享受到全部优势。照着文档做就不会错。」Selvan 表示。

通过选择 ClickHouse，Juspay 得以降低运营成本，并继续为商户提供尽可能好的体验。ClickHouse 先进的数据处理能力与高效的成本结构，使它成为显而易见的选择。

访问：[https://juspay.in/](https://juspay.in/)

---

## 总结

- **场景定位**：这是「支付编排 + 高频发布」的典型组合。A/B 测试要在 4 TB 级别的近 7 天明细上按上万个低基数维度分组，这类负载正是列存引擎的主场。
- **成本结论**：BigQuery 按扫描量计费，在反复全表扫描的 A/B 场景下成本失控（>1000 美元/天）；迁到 ClickHouse 后运营支出降为原来的 1/10。
- **架构要点**：Kafka 承担缓冲与转换，Kafka engine 把数据推进 ClickHouse，Grafana 负责可视化；商户看板一侧由 CRON 驱动的 ETL 摄入。
- **适用边界**：需要按 id 精确 join 的点查仍留在 BigQuery——把负载按「聚合/实时分析 vs 点查」切开，比整体迁移更现实。
- **踩坑提醒**：作者反复强调不要把它当黑盒。用 roll-up 和 view 限制对原始数据的访问，尤其避免在高基数字段上 join，否则资源会被吃光。


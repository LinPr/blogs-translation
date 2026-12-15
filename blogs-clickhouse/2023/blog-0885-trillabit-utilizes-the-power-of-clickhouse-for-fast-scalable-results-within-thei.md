# Trillabit 借助 ClickHouse，在自助式、搜索驱动的分析产品中实现快速可扩展的结果

> 原文标题：Trillabit Utilizes the Power of ClickHouse for Fast, Scalable Results Within Their Self-Service, Search-Driven Analytics Offering
> 原文链接：https://clickhouse.com/blog/trillabit-utilizes-the-power-of-clickhouse-for-fast-scalable-results-within-their-self-service-search-driven-analytics-offering
> 发布日期：2023-01-29
> 原文作者：Keith Riddolls

---

## 核心要点

- TrillaBit 的 Quick Intelligence 是一个搜索驱动的报表与 BI 平台，最初用 Apache Solr 做数据后端；Solr 作为键值存储，在高吞吐非线性聚合与压缩上力不从心，查询语言也不如 SQL 成熟、不支持 join。
- 放弃 Snowflake 的原因是成本与部署形态：它太贵，且无法满足团队「先在自己环境里做全量 on-prem 实践」的要求。
- 真正被选中的是 ClickHouse 开源社区版：在 AWS 上自建自管，让他们低成本拿到一手经验，然后再交给托管服务。
- 最被看重的是**集成引擎**与**数据管理引擎**两类能力：`MySQL`/`Postgres` 表引擎可直连不动数据做 join，`Kafka` 表引擎承接流式上报，S3 表引擎做装卸载。
- 用 `ReplacingMergeTree` 按主键去重、`AggregatingMergeTree` 承接增量聚合，两者合起来把「处理增量变更」的定制代码量压到很低。
- 随着业务增长，TrillaBit 正迁往 ClickHouse Cloud，把集群管理卸载出去，同时拿到 PCI 与 SOC II 合规带来的安全背书。

## 导读

这是一篇厂商客座文章，讲一家 BI 平台怎么从「搜索驱动就用搜索引擎」的直觉出发、撞上 Solr 的天花板，最后在 ClickHouse 上重建分析后端的经过。它的价值不在性能数字（原文没给），而在一条被完整记录下来的选型逻辑：先排除成本与部署形态都不合适的 Snowflake，再用开源自建换取实践深度，最后才迁到托管。文中列出的几个具体用法——集成引擎直接连 MySQL/Postgres 做 join、`ReplacingMergeTree` 去重、`AggregatingMergeTree` 做增量聚合——对任何要接多源业务数据的分析平台都有参考价值。

---

_我们欢迎 Trillabit 做客我们的博客。下面由 Keith Riddolls（CEO / 创始人）讲述他们为什么选择 ClickHouse 而不是 Apache Solr 和 Snowflake，来驱动他们的报表与商业智能平台。_

TrillaBit Quick Intelligence 是一个面向报表与商业智能的动态 SaaS 平台，借助 ClickHouse 的能力获得快速、可扩展的结果。

Quick Intelligence 不只是一个可视化工具，而是一套完整的端到端、企业级平台。它处理多租户与安全，同时允许对大数据做动态数据探查。无论是嵌入还是独立部署，Quick Intelligence 都能与 ClickHouse 集成——无论 ClickHouse 部署在哪里。

## 与 ClickHouse 协作

最开始，TrillaBit 从 Apache Solr 起步。为什么不呢？TrillaBit 是一个搜索驱动的分析平台，那用一个搜索驱动的数据后端不是很自然吗？Solr 具备一定程度的聚合能力，模型是动态的，索引对搜索场景也很理想。

但我们很快撞上了一连串挑战。Solr 本质是键值存储，它更适合搜索，而不是高吞吐的非线性聚合，也不是为性能而做的数据压缩。它的查询语言不如 SQL 成熟，而且基本不支持 join。

当我们把来自多个数据源的、真实的企业数据接进来时，我们发现不同场景需要更多灵活性。一种是「用尽量少的投入和成本先跑起来」，也就是数据在哪、什么样就先用着；另一种是「我们把它做对」，也就是用星型模型、维度表和事实表把数据仓库建起来，再把数据搬进这些结构。这些场景更需要数据仓库方案，而不是搜索引擎。

### 目标

目标是从一个低成本可管理、且能在我们自己的环境里落地的东西开始，以便获得一手经验与理解。我们想在把它交给托管服务之前，先对这项技术有相当细致的了解。

Snowflake 是热门选项，但它实在太贵，也不允许那种完整的 on-prem 部署。参见：[Why is Snowflake so expensive?](https://blog.devgenius.io/why-is-snowflake-so-expensive-92b67203945)

ClickHouse 是一个出色的替代品：[性能](https://clickhouse.com/docs/en/about-us/performance/#:~:text=Under%20the%20same%20conditions%2C%20ClickHouse,of%20100%20queries%20per%20second.)快、成本低，用的是[开源社区版](https://github.com/ClickHouse/ClickHouse)。在 on-premise / 自管（AWS）环境里搭起 ClickHouse，让我们能快速拿到一手经验，从而最好地理解它如何融入我们的环境。

以下是我们深入摸索后最中意的几项特性：

**集成引擎**

在数据摄取这件事上，ClickHouse 提供了让生活轻松很多的途径。表引擎特性对于「连接到位于不同存储、不同形态的数据」表现出色。

[用于集成的表引擎](https://clickhouse.com/docs/en/engines/table-engines/integrations/)是很棒的特性，它允许直接连到 MySQL 或 Postgres 这类关系型存储。连上就能跑！TrillaBit 产品运行在由关系型存储管理的元数据之上。能够在不搬动数据的前提下连上这些元数据，使得查找、join 和视图都能在 ClickHouse 内部完成，这对集成的速度是巨大的收益。

TrillaBit 有流式端点，供客户上报高频的网络与 IoT 流式数据。它背后是 Kafka。[Kafka 表引擎](https://clickhouse.com/docs/en/integrations/kafka/kafka-table-engine)非常适合高效地通过 ClickHouse 连接并使用这些数据。

虽然 TrillaBit 目前用得较少，但 ClickHouse 确实允许通过 [S3 表引擎](https://clickhouse.com/docs/en/engines/table-engines/integrations/s3/)直接与 S3 集成，用于加载与卸载数据。

**数据管理引擎**

在 ClickHouse 里存储与管理数据时，[MergeTree 家族](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/)有很多有用的特性。TrillaBit 主要使用 [ReplacingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree)，按排序键去除重复。我们经常收到既有记录的增量变更，通过按主键替换，我们可以在几乎零重复、且代码量极小的前提下，轻松保持当前准确的状态。[AggregatingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/aggregatingmergetree)则减少了对持续流动数据做增量聚合的编码与管理工作，同样减少了定制代码与处理。

**AirByte 与 JSON**

对于某些需要搬运数据的客户集成，TrillaBit 会使用 Airbyte。为了快速做 POC，数据以原始 JSON 格式摄入。然后通过视图，用类似下面这样的简单查询把 JSON 结构读出并转成表结构：

```
SELECT 	toInt64(JSON_VALUE(_airbyte_data,'$.id')) AS location_id,
JSON_VALUE(_airbyte_data,'$.name') AS location_name,
JSON_VALUE(_airbyte_data,'$.address') AS address,
JSON_VALUE(_airbyte_data,'$.city') AS city,
JSON_VALUE(_airbyte_data,'$.state') AS state,
JSON_VALUE(_airbyte_data,'$.zip') AS zip,
JSON_VALUE(_airbyte_data,'$.country') AS country,
toDecimal64(nullIf(lower(JSON_VALUE(_airbyte_data,'$.longitude')),'null'),12) AS longitude,
toDecimal64(nullIf(lower(JSON_VALUE(_airbyte_data,'$.latitude')),'null'),12) AS latitude,
FROM mydb._airbyte_raw_stg_Location;
```

这个特性和其他特性一样，把我们的实现与试验时间缩短了几天，甚至几周！

关于与 ClickHouse 协作，最后要提的是[贡献知识的优秀社区](https://www.meetup.com/pro/clickhouse/)。从社区、云厂商支持者和 ClickHouse Inc 那里能找到的关于 ClickHouse 的信息量本身就是宝贵资源。

借助 ClickHouse 与这套[知识库](https://clickhouse.com/docs/en/home/)，TrillaBit 得以从[开源版](https://github.com/ClickHouse/ClickHouse)起步，把一切快速跑起来。

**ClickHouse Cloud**

随着 TrillaBit 成长，我们现在正转向 ClickHouse Cloud。把集群管理卸载到云上，让我们能专注于产品。ClickHouse Cloud 还具备出色的安全资质，通过 PCI 与 SOC II 合规，给客户更多安心。参见 [ClickHouse Trust Center](https://trust.clickhouse.com/)。

## 用 TrillaBit 的 Quick Intelligence 探查你的 ClickHouse 数据

TrillaBit 正在以有成本效益的方式解决 BI 流水线的问题。Quick Intelligence 不只是一个工具，而是一套端到端平台：用户在搜索框里提一个问题，立刻拿到可视化的答案。

之所以用 ClickHouse，是因为它在规模下性能惊人：它找到数据并即时为你绘成图表。可视化之后，你可以轻松下钻到感兴趣的区域，挖掘更多洞察，并随时暴露记录级明细。

一套元数据驱动的系统让业务用户能按自己的方式探查数据，提出新问题并在几秒内得到即时答案。

![TrillaBit_quickintelligence.png](https://clickhouse.com/uploads/Trilla_Bit_quickintelligence_67f118b1a1.png)

**保存与分享**

当用户在数据里发现有趣且有价值的东西时，他们往往想保存下来并与他人分享——无论是在工具内部还是外部。做法有很多种：随手创建看板并分享给个人或群组是其中一种。在 Quick Intelligence 里，这简单到把可视化固定到某个看板，或者几秒内新建一个看板。

![Trillabit_securityvuln.png](https://clickhouse.com/uploads/Trillabit_securityvuln_d90e8e4b60.png)
![Trillabit_sales.png](https://clickhouse.com/uploads/Trillabit_sales_b3237eec74.png)

用户还可以把 KPI 导出为图片，用于 PowerPoint 演示、Word 文档或邮件。你也可以直接下钻到底层原始数据并导出到 Excel，与同事分享。

**嵌入还是不嵌入**

想把这项能力当作自有功能来用的公司，可以选择把 Quick Intelligence 嵌入自己的产品。他们可以让它看起来像自己的品牌，也可以在账号级别让它看起来像任意客户的品牌。
另一些只想内部使用的公司，则可以在独立 UI 里获得全部这些能力。

此外，独立与嵌入可以在同一套实现里同时提供，两全其美。

![Trillabit_dark1.png](https://clickhouse.com/uploads/Trillabit_dark1_65e97b9edc.png)
![Trillabit_dark2.png](https://clickhouse.com/uploads/Trillabit_dark2_d315e0c44e.png)

**安全与规模**

TrillaBit Quick Intelligence 采用 ABAC 策略控制。它支持多租户能力，并能为多个部门保护数据。

后端可扩展性的很大一部分来自 ClickHouse 的高效性能。无论是你自己的 ClickHouse 环境、ClickHouse Cloud，还是让 TrillaBit 全权管理，产品都很灵活，能应对多种配置。

TrillaBit 可扩展到 IoT 与网络级别的数据流量，在提供实时分析的同时轻松处理数万亿行。

> 💡 **译注**：为什么这类平台偏爱集成引擎而不是「先 ETL 进仓」？因为它的元数据（租户、看板定义、权限、数据源映射）本身是运营型数据，改动频繁且要求读到最新值。如果每晚 ETL 一份到分析库，权限变更就要滞后一天——这在多租户 BI 里是不可接受的。直连 + 查询期 join 换来的正是「元数据永远最新」。

## 在 ClickHouse 上开始使用 TrillaBit

TrillaBit 是一套企业级平台。如果你已经有 ClickHouse，TrillaBit 可以连接到它，你很快就能跑起来！

TrillaBit 是元数据驱动的，所以唯一需要的就是数据。

如果你想在 ClickHouse 里跑自己的数据仓库、让 TrillaBit 跑在其上，告诉我们即可。我们会与你的 ClickHouse 部署集成，并带你走完整个流程。

如果你想完全不用操心，TrillaBit 可以为你处理端到端流程。你的业务用户或客户可以直接开始自行探查、收集洞察。

欢迎随时联系我们：[Contactus@Trillabit.com](mailto:Contactus@Trillabit.com)

---

## 总结

- **「搜索驱动」不等于「该用搜索引擎」**：Solr 的长处是检索与动态模型，但键值存储的骨架让它做不了高吞吐非线性聚合与压缩，查询语言也没有 SQL 成熟，join 更是空白。业务形态相似不等于存储引擎匹配。
- **Snowflake 的出局理由是成本 + 部署形态**：既贵，又不能满足「先在自己环境里跑通、把技术吃透」这一步。对需要自托管版本的产品公司来说，能不能 on-prem 实践本身就是一条硬指标。
- **集成引擎的价值在「不搬数据」**：`MySQL`/`Postgres` 表引擎让元数据原地可查、可与 ClickHouse 内的表 join，省掉一条同步管道；`Kafka` 表引擎直接吃流式上报；S3 表引擎负责装卸载。少一条 ETL，就少一处会漂移的状态。
- **`ReplacingMergeTree` + `AggregatingMergeTree` 是两个高频组合**：前者按排序键做「最终一致」的去重，后者在写入侧就完成增量聚合。但要注意 `ReplacingMergeTree` 的去重发生在 merge 时，查询期仍需 `FINAL` 或 `argMax` 兜底。
- **原始 JSON 建视图是一条低成本的 POC 路径**：先用 Airbyte 把数据原样落成 JSON，再用 `JSON_VALUE` 在视图里摊平成列。好处是接入快，代价是每次查询都要解析，规模化后应物化成正式表。
- **自建起步、托管收尾是可复用的节奏**：开源自建换来对技术的理解，规模上来后再把集群运维交给 ClickHouse Cloud，同时用 PCI / SOC II 合规回应客户的安全问询。

一句话概括：TrillaBit 的选型链条是「Solr 不够用 → Snowflake 太贵且不能 on-prem → ClickHouse 开源自建练手 → ClickHouse Cloud 收编运维」，每一步都是被前一步的具体约束推着走的。

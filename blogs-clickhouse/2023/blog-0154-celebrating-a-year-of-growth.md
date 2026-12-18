# 庆祝成长的一年

> 原文标题：Celebrating a Year of Growth
> 原文链接：https://clickhouse.com/blog/celebrating-a-year-of-growth
> 发布日期：2023-12-18

---

## 核心要点

- ClickHouse Cloud 于 2022 年 12 月在 AWS 上线，2023 年 6 月扩展到 Google Cloud 的三个地域，目前跨平台共 **12 个地域**可用，Azure 支持在 2024 年推出。
- 2023 年最重要的引擎变化是 **SharedMergeTree（SMT）**：为共享存储优化，插入吞吐与后台操作性能显著优于其他引擎，是 ClickHouse Cloud 架构的基础。
- 新增 **Dedicated Instances** 服务类型，提供更强隔离、数据保护和可预测性能，并允许自定义升级维护窗口。
- **ClickPipes** 于 9 月正式 GA，作为 ClickHouse Cloud 的托管摄入服务，首发支持 Apache Kafka、Confluent Cloud 与 Amazon MSK。
- 安全侧补齐四块：AWS 上的 CMEK、Private Link（AWS）/ Private Service Connect（GCP）、基于 assumed IAM role 的私有 S3 访问，以及 SOC 2 Type II 与 ISO 27001 认证。
- 客户侧数字：Lyft 每天在 ClickHouse 摄入数千万行、执行数百万次读查询，每月读写 **25 TB 以上**；Clearbit 成本下降 **10 倍**；Vantage 把 Redshift 账单**砍半**。

## 导读

这是 ClickHouse 的 2023 年度回顾，回答的是「过去一年 ClickHouse Cloud 到底把哪些能力补齐了」。文章按平台、性能、分析体验、集成、安全五条线逐项盘点：地域从 AWS 单点扩到跨云 12 个、SharedMergeTree 成为共享存储架构的地基、ClickPipes 把 Kafka 摄入做成开箱即用、合规认证落地。客户引言部分给出了几个可量化的参考值，适合用来判断自己是否处在相似的规模区间。读完能快速建立对 ClickHouse 当前能力边界的整体印象。

---

随着这一年步入尾声，我们想由衷地感谢你参与 ClickHouse Cloud 的旅程。你的支持在塑造这非凡的成长之年中起到了关键作用，我们也乐于借此机会回顾一些让 2023 如此值得铭记的里程碑。

## 发布与平台扩展

我们于 2022 年 12 月在 AWS 上发布 [ClickHouse Cloud](https://clickhouse.com/blog/clickhouse-cloud-generally-available)——距今不过一年多。六个月后的 2023 年 6 月，我们把可用性扩展到 [Google Cloud](https://clickhouse.com/blog/clickhouse-cloud-on-google-cloud-platform-gcp-is-generally-available) 的三个地域，Azure 的支持也在为 2024 年推进中。此后我们持续上线新地域，如今跨平台共有 [12 个可用地域](https://clickhouse.com/docs/en/cloud/reference/supported-regions)。

我们还推出了一种新的服务类型——[Dedicated Instances](https://clickhouse.com/pricing)，面向那些需要更高级别的隔离与数据保护、以及可预测性能的客户。该服务类型在配置上提供最大灵活性，确保环境能贴合你的负载。使用 Dedicated Service 的客户还可以自行定义升级维护窗口。如果你有兴趣了解更多，请[告诉我们](https://clickhouse.com/company/contact)。

![map-regions.png](https://clickhouse.com/uploads/map_regions_a4af1bd92a.png)

## 规模与性能优化

整个 2023 年，我们对 ClickHouse 做了多项性能改进与优化，其中包括引入一个全新的引擎 SharedMergeTree（SMT）。[SharedMergeTree](https://clickhouse.com/docs/en/cloud/reference/shared-merge-tree) 针对共享存储做了优化——而共享存储正是我们 ClickHouse Cloud 架构的基础——相比其他引擎，它显著提升了插入吞吐和后台操作性能。我们也没有忘记扩展算法：在垂直扩展、水平扩展和基于 CPU 的扩展上，我们都做了细致的增强。

> 💡 **译注**：SharedMergeTree 的意义不只是「又一个引擎」。传统 MergeTree 的合并、去重、副本同步都假设数据在本地磁盘上，共享存储下这些假设会退化成大量跨节点 IO；SMT 把元数据与合并调度收归共享的 Keeper 层，计算节点变成无状态，这才使得后面「计算存储分离 + 秒级弹性」成为可能。

## 分析师生产力

我们为 SQL Console 体验引入了多项新能力，让编写和调试查询顺畅许多。

![compressed_cut_rag_c420958463.gif](https://clickhouse.com/uploads/compressed_cut_rag_c420958463.gif)

*基于 AI 的查询建议*

我们还发布了 API 支持，可以用程序化管理 ClickHouse Cloud 的生命周期操作；同时提供了 [Terraform Provider](https://registry.terraform.io/providers/ClickHouse/clickhouse/latest)，以简化部署自动化。

## 集成

在集成方面，这是忙碌的一年。

9 月，我们宣布 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 正式 GA——它是 ClickHouse Cloud 的开箱即用数据摄入服务。最初聚焦流式数据，支持 Apache Kafka、Confluent Cloud 和 Amazon MSK，我们目前正在扩充可用连接器列表，以纳入更多数据源。

2023 年的集成里程碑包括一系列围绕 ClickHouse 生态的发布，例如：

- 官方 [Kafka Connect Sink](https://github.com/ClickHouse/clickhouse-kafka-connect) 正式 GA
- 支持 [ClickHouse Cloud 中的 MySQL 协议](https://clickhouse.com/blog/clickhouse-cloud-compatible-with-mysql)（关于其[幕后历程可读这里](https://clickhouse.com/blog/mysql-support-in-clickhouse-the-journey)）
- [ClickHouse dbt adapter](https://github.com/ClickHouse/dbt-clickhouse) 的改进与升级
- [Python](https://github.com/ClickHouse/clickhouse-connect)、[JS](https://github.com/ClickHouse/clickhouse-js)、[Golang](https://github.com/ClickHouse/clickhouse-go) 和 [Java](https://github.com/ClickHouse/clickhouse-java) 语言客户端的多项增强
- 插件改进，包括 [Grafana](https://clickhouse.com/blog/introduction-to-clickhouse-and-grafana-webinar)、[Metabase](https://clickhouse.com/blog/metabase-clickhouse-plugin-ga-release)、[Superset](https://clickhouse.com/blog/visualizing-data-with-superset)、[PowerBI Desktop（Beta）](https://github.com/ClickHouse/power-bi-clickhouse)等

## 安全

我们对数据隐私与安全的持续承诺贯穿业务的每个环节，并在今年推动了 ClickHouse 的多项里程碑。

**静态数据保护：** 我们引入了对 Customer Managed Encryption Keys（CMEK）的支持，用于自定义静态数据加密与密钥轮换。该能力面向部署在 AWS 的生产服务可用。

**端点安全：** 我们发布了安全端点支持，AWS 上通过 Private Link、GCP 上通过 Private Service Connect。

**S3 访问安全：** 我们通过 AWS assumed IAM roles 实现了对私有 S3 桶的安全访问，进一步增强了安全性。

**合规：** ClickHouse Cloud 已获得 SOC 2 Type II 和 ISO 27001 认证。你可以阅读更多关于我们合规与认证的信息（[见这里](https://clickhouse.com/docs/en/manage/security/compliance-and-certification)），并在我们的 [ClickHouse Trust Center](https://trust.clickhouse.com) 申请获取这些报告。

## 云变更日志

还不止这些！我们还有许多其他发布与改进，你可以在[变更日志](https://clickhouse.com/docs/en/whats-new/cloud)中读到。

## 客户案例聚焦

「在 Lyft，我们每天在 ClickHouse 中摄入数千万行、执行数百万次读查询，数据量还在持续增长。按月计算，这意味着读写超过 25TB 的数据。」进一步了解 Lyft 迁移到 ClickHouse 的[故事](https://eng.lyft.com/druid-deprecation-and-clickhouse-adoption-at-lyft-120af37651fd)。

「我们曾在 BigQuery 上做了原型……但看到的响应时间是 15、20、25 秒。」听听 [Clearbit 如何实现 10 倍成本下降](https://clickhouse.com/videos/clearbit)——他们从 Postgres 迁到 ClickHouse，而把 BigQuery 作为方案的评估结果是两位数秒级的响应时间。

「迁移到 ClickHouse 后，我们基本上把（Redshift 的）账单砍半了。」Vantage 联合创始人兼 CTO Brooke 分享了[转向 ClickHouse](https://clickhouse.com/videos/vantage) 如何不仅优化了 Vantage 的运营，还大幅降低了成本。

## 延伸阅读

- [The Unbundling of the Cloud Data Warehouse](https://clickhouse.com/blog/the-unbundling-of-the-cloud-data-warehouse)
- [The State of SQL-based Observability](https://clickhouse.com/blog/the-state-of-sql-based-observability)
- [Escape from Snowflake's Costs](https://clickhouse.com/blog/escape-rising-costs-of-snowflake-speed-and-cost-savings-clickhouse-cloud)

最后，我们想以最深的谢意收尾，感谢你这一年的支持与同行。我们不可能期待一个更好的社区一起成长。

祝你度过一个美好而愉快的假期季！

**你的 ClickHouse Cloud 试用期已经结束，但还有更多想探索的？[告诉我们](https://clickhouse.com/company/contact?loc=year-in-review-2023)，我们会延长你的免费试用。**

---

## 总结

- 2023 年的主线是「把云产品做完整」：地域、服务类型（Dedicated Instances）、托管摄入（ClickPipes）、程序化 API 与合规认证，四项共同构成企业可采购的门槛。
- **SharedMergeTree 是全年最有技术含量的一项**：它把合并与元数据调度从本地磁盘假设里解耦出来，为后续的计算存储分离铺路。
- 集成面铺得很宽——Kafka Connect Sink、MySQL 协议、dbt、四种语言客户端、多个 BI 插件——说明 ClickHouse 的定位正从「快引擎」转向「数据平台底座」。
- 安全能力的关键词是「可交付给审计」：CMEK、私有网络端点、IAM role 访问 S3、SOC 2 Type II 与 ISO 27001，缺一项都过不了企业采购。
- 客户数字可作为规模参照：Lyft 月读写 25TB+ 属于重负载区间，Clearbit 的 10 倍降本与 Vantage 的账单砍半则偏向「替换既有数仓」场景。
- 这是一篇年度回顾而非技术指南，价值在于能力清单与时间点，具体用法仍需回到文档。

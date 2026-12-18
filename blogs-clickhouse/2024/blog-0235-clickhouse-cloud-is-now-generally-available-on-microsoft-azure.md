# ClickHouse Cloud 在 Microsoft Azure 上正式 GA

> 原文标题：ClickHouse Cloud is now generally available on Microsoft Azure
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-is-now-generally-available-on-microsoft-azure
> 发布日期：2024-06-24
> 原文作者：ClickHouse

---

## 核心要点

- 2024 年 6 月 25 日，ClickHouse Cloud 在 **Microsoft Azure** 上正式 GA；此前 5 月的 Microsoft Build 上刚进入 public beta，间隔约一个月。
- 至此 ClickHouse Cloud 覆盖 **AWS、Google Cloud、Azure** 三大云厂商，Azure 用户也可经 **Azure Marketplace** 订阅并使用既有 Azure 承诺消费额度。
- 与 Azure 生态的开箱集成包括 **Azure Event Hubs、Power BI、Azure Blob Storage** 三项。
- 官方列出的五项收益是：**Simplicity**（一键建服务）、**Speed and Scale**（PB 级自动伸缩）、**Security and Reliability**（默认网络隔离 + 传输加密 + 多可用区复制）、**Efficiency**（共享对象存储 + 计算分离）、**Ecosystem**（精选集成 + 数百个社区集成）。
- 试用政策不变：**30 天**试用、**$300** 免费额度，可直接从 Azure Marketplace 订阅。
- 文末附 Astronomer（CTO Julian LaNeve）与 BaxEnergy（研发负责人 Marco Cecconi）两家客户的引述，均为实时事件分析场景。

## 导读

这是一篇标准的云厂商扩张新闻稿，核心信息只有一条：ClickHouse Cloud 登陆 Azure 并 GA，于是三大云全部齐了。真正值得读的是它对「为什么客户在意多云」的表述——采购走 Azure Marketplace 可以消耗既有承诺额度，数据面则能直接对接 Event Hubs 和 Power BI，省掉自建管道的粘合层。文中的客户引述也不是凑数：Astronomer 与 BaxEnergy 都跑大体量实时事件，正好对应 ClickHouse 的强项。如果你在评估「数据仓库要不要锁定单一云」，这篇给出了 ClickHouse 侧的选择空间边界。

---

[旧金山，2024 年 6 月 25 日]——[实时分析](https://clickhouse.com/resources/engineering/what-is-real-time-analytics)领域的领军者 ClickHouse Inc 宣布将 ClickHouse Cloud 扩展到 Microsoft Azure，为用户部署和管理分析负载提供更多选择。随着这次扩张，ClickHouse Cloud 现已在三大主流云服务商上可用。

想了解我们更多的技术历程，请阅读 [Building ClickHouse Cloud on Microsoft Azure](https://clickhouse.com/blog/clickhouse-cloud-launched-microsoft-launched) 这篇博文。

随着各组织在面向客户的交互式数据驱动应用、以及内部数据仓库和数据科学工作流中越来越多地采用实时分析数据库，ClickHouse Cloud 在 Azure 上的可用性为客户带来了更大的灵活性与选择空间。ClickHouse Cloud 在 Azure Marketplace 上架，让用户能够利用既有的 Azure 投入，并享用与 Azure 专属服务的集成，包括 Microsoft Power BI 和 Azure Event Hubs。

ClickHouse, Inc. 联合创始人兼 CEO Aaron Katz 表示：「各种规模的公司都信任 ClickHouse，在各种用例中从数据里获得有价值的洞察。这次发布再次重申了我们的愿景：无论用户使用哪家云厂商，我们都要把最好的实时数据仓库带给他们。」

微软 Azure 核心产品与设计部门副总裁 Erin Chapple 表示：「随着 ClickHouse Cloud 在 Microsoft Azure 上正式 GA，企业与数字原生公司都能在最开放、最灵活的云平台之一上享用其广泛的用例。共同的客户与合作伙伴现在可以借助实时分析和商业智能方案，以新的方式从数据中获得有价值的洞察。」

ClickHouse Cloud on Azure 的 public beta 于 2024 年 5 月在 [Microsoft Build](https://build.microsoft.com/en-US/sessions/ce3158d0-654b-4848-90d1-ac2ac7dc0e0d?source=sessions) 上[宣布](https://clickhouse.com/blog/clickhouse-cloud-is-now-on-azure-in-public-beta)，目前在希望基于 Azure 构建实时分析应用的组织中获得了强劲的采用。

Astronomer 首席技术官 Julian LaNeve 表示：「我们为 ClickHouse Cloud 登陆 Microsoft Azure 感到兴奋。我们的数据平台要处理海量实时事件，ClickHouse 在提供闪电般的分析能力上起到了关键作用。有了 Azure 上的 ClickHouse Cloud，我们可以无压力地部署和扩展在 Azure 可靠、安全、可伸缩的基础设施之上。」

BaxEnergy 研发负责人 Marco Cecconi 表示：「在 BaxEnergy，我们的使命是让可再生能源更简单、更高效、更经济、更安全。Microsoft Azure 上的 ClickHouse Cloud 支持我们对来自各类可再生能源的大量数据做高级分析。通过生成可执行的洞察、制作详尽的报表、开发定制看板，我们帮助客户实现更好的表现并有效扩展运营。ClickHouse 惊人的速度与灵活性让我们颇为惊喜，他们的团队也为我们提供了卓越的专属支持。」

在 Azure 上使用 ClickHouse Cloud 还有一些额外收益：

**简单（Simplicity）。** 用 ClickHouse Cloud，一键即可创建服务。你不必操心服务器配置与集群拓扑、分片与副本、备份与恢复的管理、持久性与容错、监控或告警这些运维复杂度。它就是能用。

**速度与规模（Speed and Scale）。** ClickHouse Cloud 为在 PB 级数据集上做实时分析而设计。由于自动伸缩，无需手工分片或搬数据。我们的多层缓存与其他云原生性能优化，确保在多种负载下都有出色的查询性能。

**安全与可靠（Security and Reliability）。** ClickHouse Cloud 默认内置安全最佳实践。它配置了网络隔离与流量加密。ClickHouse 的构建版本还针对 ClickHouse Cloud 做了额外的加固、测试与验证。服务会自动跨多个可用区复制以实现高可用。

**效率（Efficiency）。** ClickHouse Cloud 会自我适配你负载的变化特性，按需扩容与缩容。ClickHouse Cloud 还以共享对象存储为主存储，同时分离计算资源。这大幅提升了灵活性与资源效率，交付业界最优的性价比。

**生态（Ecosystem）。** 易用的集成让用户能无缝地灌入数据、并与内部和外部系统对接。除了数百个社区构建的集成，我们还提供一套精选的核心与合作伙伴集成，均已验证可与 ClickHouse Cloud 无缝协作。在 Azure 生态内，ClickHouse Cloud 提供与 Azure Event Hubs、Power BI 和 Azure Blob Storage 的开箱集成。

> 💡 **译注**：文中「共享对象存储作为主存储、计算资源分离」是 ClickHouse Cloud 多云策略能快速复制的关键。真正被抽象掉的是本地 NVMe 上的 MergeTree 数据目录：数据以对象形式落在各家云的对象存储里（S3、GCS、Azure Blob），计算节点只保留缓存。所以新增一朵云的工作量主要落在「对象存储语义对齐 + 元数据服务 + 网络与 IAM」这几块，而不是重写存储引擎。这也是为什么 Azure 从 beta 到 GA 只用了一个月——它复用同一套架构，只换了底层对象存储与身份体系。

ClickHouse Cloud 提供 30 天试用，含 $300 免费使用额度。开始使用请[在此注册](https://azuremarketplace.microsoft.com/en-us/marketplace/apps/clickhouse.clickhouse_cloud?tab=overview)，或从 [Azure Marketplace](https://azuremarketplace.microsoft.com/en-us/marketplace/apps/clickhouse.clickhouse_cloud?tab=overview) 订阅。

**关于 ClickHouse**

ClickHouse 是一个快速的开源列式数据库管理系统，支持实时数据处理与分析。ClickHouse Cloud 为高性能而工程化，交付卓越的查询速度，是处理海量数据的理想方案。ClickHouse Cloud 受到 Lyft、Deutsche Bank 和 LangChain 等领先公司的信任，以可伸缩、高效、健壮的数据基础设施，帮助企业获得关键洞察并驱动决策。更多信息请访问 [clickhouse.com](http://clickhouse.com)。

在 clickhouse.com 了解更多。

---

## 总结

- **里程碑意义在于多云齐备**：Azure GA 之后，ClickHouse Cloud 覆盖 AWS、Google Cloud、Azure，用户可依据既有云承诺与数据位置选择，而不再被单一厂商绑定。
- **Azure 侧的真实落地是三处集成**：Event Hubs 做流式摄取、Blob Storage 做对象存储落盘、Power BI 做可视化，其余能力复用同一套计算与存储分离架构。
- **采购路径决定落地速度**：Azure Marketplace 订阅可消耗既有 Azure 承诺消费额度，这对已经签了年度承诺的企业是最直接的推动力。
- **五项收益里最值得注意的是 Efficiency**：共享对象存储 + 计算分离带来弹性与性价比，但代价是查询要穿透对象存储，冷数据延迟高于本地盘——这正是多层缓存存在的原因。
- 适用边界：需要实时分析且已在 Azure 上沉淀数据的组织收益最大；若工作负载对本地 NVMe 有强依赖、或需要深度定制 server 配置，仍应评估自建或 Dedicated 形态。

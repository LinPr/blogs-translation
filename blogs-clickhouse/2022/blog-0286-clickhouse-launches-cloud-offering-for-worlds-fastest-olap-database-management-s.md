# ClickHouse 发布云服务：全球最快的 OLAP 数据库管理系统

> 原文标题：ClickHouse Launches Cloud Offering For World’s Fastest OLAP Database Management System
> 原文链接：https://clickhouse.com/blog/clickhouse-launches-cloud-offering-for-worlds-fastest-olap-database-management-system
> 发布日期：2022-12-06
> 原文作者：Nick Peart

---

## 核心要点

- ClickHouse Cloud 于 **2022 年 12 月 6 日**正式 GA，架构上**存储与计算分离**、自动伸缩，用户不需要再规划集群规模和调参。
- 产品化的标志是补齐企业级配套：**SOC 2 Type II** 合规、生产负载的可用性 SLA、公开的信任中心与状态页。
- 两个月 beta 期间积累了**超过 100 家付费客户**，另有数千名开发者、数据分析与市场人员作为新用户。
- 公司获得 **Thrive Capital 的 B 轮扩展融资**，并收购了数据库客户端 **Arctype** 的 IP 与团队，据此推出新的 SQL console。
- 除 serverless 生产版外，还提供一档为开发场景优化的低成本层级，用于新功能与新数据产品的快速原型验证。

## 导读

这是一份官方 GA 新闻稿，不是技术长文。它要回答的问题是：ClickHouse 从"一个可以自己搭的开源 OLAP 库"变成"一项可以按需开通的云服务"之后，多了什么、少了什么。答案集中在三点：架构上解耦存储与计算所以不用自己规划容量；合规与 SLA 到位所以敢跑关键业务；工具链（SQL console）与入门档位补齐所以从原型到生产是同一条路。读完后你应该能判断：什么样的团队适合直接用云版，什么样的团队仍然适合自建。

---

*ClickHouse 已被 Cloudflare、Adevinta、Uber 以及数千家其他公司使用，今天起以云服务形式提供——ClickHouse Cloud*

- Thrive Capital 参与 B 轮扩展融资
- ClickHouse Cloud 在正式可用的同时通过 SOC 2 Type II 合规
- ClickHouse 收购 Arctype 的 IP 与团队，据此推出新的 SQL console
- 两个月 beta 期间超过 100 家付费客户采用 ClickHouse Cloud

旧金山 —— 2022 年 12 月 6 日 —— 今日，[ClickHouse, Inc](https://clickhouse.com)（在线分析处理，即 OLAP，数据库管理系统的开发者）宣布其最新产品 ClickHouse Cloud 正式可用。这是一个极快的云端数据库，为现代数字化企业简化并加速洞察与分析。ClickHouse Cloud 的架构无需管理任何基础设施，将存储与计算解耦，并能自动伸缩以适配现代负载，因此用户不必再为达到极快的查询速度而去规划集群规模、反复调优。本次发布还带来一批新产品特性，提升了 ClickHouse Cloud 的安全性、可靠性与易用性。

ClickHouse 技术能让一家公司把数据近乎实时地转化为洞察与创新——无论这家公司是一家试图识别欺诈的银行，还是一个追踪下一部爆款剧集的流媒体服务。当每一个现代企业都依赖海量数据时，从 PB 级数据中在毫秒之间得出结论的能力就变得至关重要。ClickHouse Cloud 的发布，让任何公司第一次可以按需获得这项技术——既可以在 www.clickhouse.com 开通，也可以通过 AWS Marketplace 购买。

ClickHouse Cloud 已可投入生产，并带有一系列新特性，包括 SOC 2 Type II 合规与面向生产负载的可用性 SLA，同时提供公开的信任中心与状态页，让在该服务上构建关键数据应用的客户更安心。在成功收购数据库客户端 Arctype 之后，用户将得到一个全新的 SQL console，可以方便地连接、探索并查询自己的数据库。

> "ClickHouse 的优势在于速度与简洁，ClickHouse Cloud 把这一点提升到了新的层次，让企业能够以远低于市场上其他方案的成本启动服务并分析数据。"ClickHouse CEO Aaron Katz 表示。"仅仅几个月，ClickHouse Cloud 的 beta 就获得了 100 多家客户和数千名新用户，覆盖开发者、数据分析师、市场人员以及其他分析与存储数据的关键业务领域。"

> "ClickHouse Cloud 与我们的愿望一致：让开发者能在几天内把实时分析场景从概念推进到交付，从而大幅加快产品创新周期。在性能、可伸缩性和安全性方面，我们很高兴与 ClickHouse Cloud 合作。"Twilio 首席产品官 Eyal Manor 表示。

在为期两个月的 beta 阶段，已有 100 多家付费客户采用 ClickHouse Cloud，他们体验到的是：可以专注于开发关键业务的数据应用，而不必背负运维资源的负担。

此外，这个 serverless、可直接用于生产的 ClickHouse Cloud 产品还增加了一档为开发场景优化的层级。它针对更小的负载做了调整，也承认了低成本服务在快速原型验证新功能与新数据产品上的重要性。用户现在就可以用 ClickHouse Cloud 做架构设计、数据建模和试验，为完整的生产部署做准备。

除了这些核心产品公告，ClickHouse 也很高兴能在领先技术投资机构 Thrive Capital 的新一轮投资（作为 B 轮的扩展）之后，进一步验证自己的市场机会、团队与商业模式。这笔资金将支持在技术上的进一步投入，并让 ClickHouse 得以继续组建世界级的软件工程团队。

> "ClickHouse 为快速、大规模的分析提供了最高效的数据库。"Thrive Capital 投资人 Avery Kiemmer 表示。"我们长期欣赏这个团队，也很高兴能在他们把 ClickHouse Cloud 推向更广泛受众的过程中成为合作伙伴。"

**完**

**关于 ClickHouse**

ClickHouse 是全球最快、资源效率最高的在线分析列式数据库管理系统。如今它以安全、可伸缩的 serverless 形式在云上提供，ClickHouse Cloud 让任何人都能毫不费力地享受高效的实时分析处理。了解更多请访问 clickhouse.com。

联系方式：

- Nick Peart
- 市场副总裁
- [press@clickhouse.com](mailto:press@clickhouse.com)

## 总结

- **这次发布的实质是"交付形态"的变化，不是引擎的变化**：同一个 ClickHouse，但由厂商负责部署、扩容与运维，用户按用量付费。判断是否采用时，问题不是"ClickHouse 快不快"，而是"我们愿不愿意自己养这套集群"。
- **存储计算分离是"不用调集群"的前提**。自建时容量规划、副本数、分片键都要提前定，负载涨了再改代价很高；解耦之后计算层按查询伸缩，存储层按数据量增长，两者不再互相绑架。
- **SOC 2 Type II 与 SLA 是从"能用"到"敢用"的分水岭**。技术团队评估数据库时常只看性能，但真正决定采购的是合规审计报告和可用性承诺——新闻稿把它放在最前面，说明这是本次 GA 的主线。
- **Arctype 收购与 SQL console 说明工具链也是产品的一部分**。没有好用的查询客户端，用户对"毫秒级"的体感就停留在一行行 CLI 输出上。
- **开发档位的存在降低了试错成本**：先用小规格跑通数据模型与查询，再迁到生产档，避免为了做验证就付生产级费用。

> 💡 **译注**：新闻稿里"serverless"这个词容易被误读成"没有服务器"。ClickHouse Cloud 的 serverless 指的是**用户不面对服务器**——不需要选机型、开节点、配副本，计算资源由平台按需分配并在空闲时回收。它底下仍然是一批真实的 VM 与本地 NVMe 盘。之所以在 2022 年强调这一点，是因为当时主流云数仓（如 Redshift、Snowflake）要么需要用户选集群规格，要么按 warehouse 手动启停；ClickHouse 想说明的是"你不必再做容量规划这件苦差事"。

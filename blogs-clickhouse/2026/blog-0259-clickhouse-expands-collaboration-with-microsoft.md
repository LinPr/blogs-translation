# ClickHouse 扩大与 Microsoft 的合作：Fabric 原生集成、更深的 OneLake 互操作与企业级部署灵活性

> 原文标题：ClickHouse expands collaboration with Microsoft, bringing Fabric integration, deeper OneLake interoperability, and enterprise deployment flexibility
> 原文链接：https://clickhouse.com/blog/clickhouse-expands-collaboration-with-microsoft
> 发布日期：2026-09-29
> 原文作者：Alex Francoeur and Aditya Chidurala

---

## 核心要点

- ClickHouse 与 Microsoft 宣布四项里程碑：Microsoft Fabric 原生 ClickHouse workload（公开预览）、OneLake 读取正式可用（GA）、OneLake 写入公开预览、ClickHouse BYOC 上架 Microsoft Marketplace。
- Fabric 里的 ClickHouse workload 把查询引擎带进 Fabric 体验内部，让 **OneLake 上的查询加速到亚秒级响应**，既不用单独开集群，也不用维护 ETL 管道。
- OneLake 读取走 **OneLake Table APIs**，可直接查询 OneLake 中托管的 **Apache Iceberg** 表，无数据复制、无摄取步骤；写入侧增加**凭据下发（credential vending）**，写回的是任何 Fabric 引擎都能读的开放格式表。
- BYOC 让 ClickHouse Cloud 跑在客户自己的 Azure tenant 里：数据不出客户环境，IAM、网络控制、加密配置都由客户掌握，ClickHouse 只负责开通、升级、监控与扩缩容。
- 两个产品都可通过既有 Microsoft 协议采购，并计入 **Microsoft Azure Consumption Commitments（MACC）**，减少企业采购摩擦。
- 官方口径仍是「4000 多家客户」，包括 DoorDash、Ramp、Meta、Tesla、Cisco、Visa。

## 导读

这是 ClickHouse 在 Microsoft Fabric + SQL 社区大会（巴塞罗那）上的一次联合公告，含四项具体交付物，而不是笼统的「加强合作」。全文的落点是同一件事：让 ClickHouse 的查询引擎待在数据所在的地方——OneLake 里的 Iceberg 表不搬、部署落在客户自己的 Azure tenant 内，采购走客户已有的 Microsoft 协议。对正在评估 Fabric 与外部分析引擎如何共处的团队，这篇给出了「不移动数据」这条路径目前的确切成熟度。

---

**巴塞罗那，2026 年 9 月 29 日 —** 开源实时分析数据库背后的公司 ClickHouse——它已成为 AI 时代的数据层——今日在 The European Microsoft Fabric + SQL Community Conference 上宣布大幅扩展与 Microsoft 的战略合作。此次公告涵盖四项重大里程碑：面向 Microsoft Fabric 的原生 ClickHouse workload 发布、OneLake 读取正式可用、OneLake 写入公开预览，以及 ClickHouse Bring Your Own Cloud（BYOC）在 Microsoft Marketplace 上架。

这次扩展建立在 ClickHouse 于 Microsoft 生态中日益增长的存在之上——在那里，数据密集型组织依赖 [Azure 上的 ClickHouse Cloud](https://marketplace.microsoft.com/en-us/product/saas/clickhouse.clickhouse_cloud?tab=overview) 来支撑规模化下的实时可观测性、商业智能、AI/ML 管道与分析型应用。合作的加深体现了 ClickHouse 与 Microsoft 的共同承诺：为数据团队提供快速、灵活、开放的基础设施，以支撑下一代分析与 AI。

「扩大与 Microsoft 的合作，把 ClickHouse 的性能与部署灵活性带到客户数据越来越集中的地方，」ClickHouse 产品与工程总裁 Yury Izrailevsky 表示。「我们的工程团队紧密协作，让这些能力无缝集成进 Microsoft 数据平台，而不是叠加在它之上；共同的客户不必再在自己已标准化的平台之间做取舍。」

## 用 ClickHouse workload for Microsoft Fabric 实现亚秒级分析 {#clickhouse_workload_for_microsoft_fabric}

面向 Microsoft Fabric 的 ClickHouse workload 现已通过 Fabric workload hub 提供公开预览。它把 ClickHouse 查询引擎直接带入 Fabric 体验内部，数据团队因此能在不离开 Fabric 的情况下，把 OneLake 上的查询加速到亚秒级响应时间。

对共同客户而言，价值很直白：Fabric 提供统一的数据资产、治理与业务用户界面；ClickHouse 提供速度。此前难以直接从 lakehouse 直接服务的高并发 agentic 工作负载、实时交互式看板和可观测性，现在能以用户期待的延迟运行——不必开通独立集群，也不必维护 ETL 管道。

「我们一直相信，用开放、基于标准的格式把数据统一到 OneLake，能让客户更快创新，」Microsoft 的 Microsoft IQ 与 OneLake 副总裁 Dipti Borkar 表示。「随着 ClickHouse workload 在 Fabric 中可用、运行在 OneLake 之上，共同客户有了更多一流分析引擎可选，用来交付分析与 AI，而无需在平台之间搬运或复制数据。这次合作是合作伙伴生态如何扩展团队在单一统一数据资产上所能做之事的有力例证。」

[了解更多](https://clickhouse.com/blog/clickhouse-for-microsoft-fabric?utm_medium=referral&utm_source=press&utm_campaign=microsoft-fabcon-press)

## 从 OneLake 读取 Apache Iceberg 表（GA） {#reading_apache_iceberg_tables_from_onelake}

ClickHouse 通过 OneLake Table APIs 从 OneLake 读取 Iceberg 表的能力现已正式可用。客户可以直接从 ClickHouse 查询 OneLake 中托管的 Iceberg 表，无需复制数据，也无需摄取步骤。

这消除了历史上迫使数据团队在「受治理的 lakehouse」与「快速分析引擎」之间二选一的摩擦。组织可以让 OneLake 继续作为其数据资产的唯一事实来源，同时把 ClickHouse 查询引擎应用于其全部范围。

[了解更多](https://clickhouse.com/blog/clickhouse-integrates-with-microsoft-onelake?utm_medium=referral&utm_source=press&utm_campaign=microsoft-fabcon-press)

## 向 OneLake 写入 Apache Iceberg 表（公开预览） {#writing_apache_iceberg_tables_to_onelake}

ClickHouse 通过 OneLake Table APIs 配合凭据下发（credential vending）向 OneLake 写入 Iceberg 表的能力现处于公开预览。这使 ClickHouse 用户可以把结果写回 OneLake，成为受治理的开放格式表，任何 Fabric 引擎都能读取。

这让数据生命周期形成闭环：数据可以从 OneLake 读取，以 ClickHouse 的速度做转换与聚合，再写回 lakehouse，供 Power BI、notebook 以及 Fabric 生态的其余部分消费。

[了解更多](https://clickhouse.com/blog/clickhouse-now-writes-to-microsoft-onelake?utm_medium=referral&utm_source=press&utm_campaign=microsoft-fabcon-press)

## ClickHouse BYOC 现已上架 Microsoft Marketplace {#clickhouse_byoc_in_microsoft_marketplace}

ClickHouse Bring Your Own Cloud（BYOC）现已通过 Microsoft Marketplace 向 Azure 客户提供。BYOC 让组织在自己的 Azure tenant 内运行 ClickHouse Cloud，从而获得全托管服务的运维简便性，同时不放弃对数据环境的控制权。数据从不离开客户环境；IAM 策略、网络控制与加密配置始终由客户直接拥有，而 ClickHouse 负责开通、升级、监控与扩缩容。对受严格数据驻留、合规或主权要求约束的企业，BYOC 提供了一条无妥协采用 ClickHouse Cloud 的路径。

在 Microsoft Marketplace 上可用意味着两个产品都能通过既有 Microsoft 协议采购，并计入 Microsoft Azure Consumption Commitments（MACC），从而为企业买家消除采购摩擦。

[了解更多](https://marketplace.microsoft.com/en-gb/product/clickhouse.byoc_clickhouse_cloud)

> 💡 **译注**：这里值得留意的是「读取 GA、写入预览」这个不对称。Iceberg 的读只依赖 open table format 与快照元数据，实现相对简单；而写入要处理提交语义、并发冲突与快照管理，还要在这种「引擎在外部、元数据在 OneLake」的架构下做原子提交——所以凭据下发（credential vending）这个细节才是关键：它解决的是跨租户写对象存储时的授权问题。评估时把读写两侧的成熟度分开看，才不会把预览能力当成生产可用。

## 关于 ClickHouse {#about_clickhouse}

ClickHouse, Inc. 是 ClickHouse 背后的公司。ClickHouse 是开源实时分析数据库，已成为 AI 时代的数据层。ClickHouse 为现代应用与 AI agent 所要求的速度、规模与效率而构建，让公司能够运行实时分析、数据仓库、可观测性、AI 与 agent 可观测性，以及事务型工作负载。超过 4000 家客户（包括 DoorDash、Ramp、Meta、Tesla、Cisco 和 Visa）基于 ClickHouse 构建。ClickHouse 总部位于旧金山湾区，在阿姆斯特丹、伦敦、纽约、新加坡、悉尼和东京设有办公室，投资方包括 Dragoneer Investment Group、Khosla Ventures、Coatue、Altimeter Capital、Index Ventures、Benchmark、J.P. Morgan Private Capital、BDT & MSD Partners、Craft Ventures 和 20VC。更多信息见 [clickhouse.com](http://clickhouse.com?utm_medium=referral&utm_source=press&utm_campaign=microsoft-fabcon-press)。

---

## 立即开始

想看看 ClickHouse 在你的数据上如何工作？几分钟内即可上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-2428-get-started-today-sign-up&utm_blogctaid=2428)

---

## 总结

- **一次公告四项交付物，成熟度各不相同**：Fabric workload 是公开预览，OneLake 读取已 GA，OneLake 写入是公开预览，BYOC 已在 Marketplace 上架（可采购）。
- **核心是「不搬数据」**：读侧靠 OneLake Table APIs 直接查 Iceberg，写侧把结果写成开放格式表回湖，Fabric 内各引擎都能接着用。
- **Fabric workload 省掉的是集群与管道**：不需要单独 provision 集群、不需要维护 ETL，换来的是把 OneLake 查询压到亚秒级。
- **BYOC 解决的是控制权而非性能**：数据留在客户 Azure tenant，IAM/网络/加密归客户，ClickHouse 只接管运维层——面向数据驻留与主权合规场景。
- **采购路径被刻意打通**：两个产品都能走既有 Microsoft 协议并计入 MACC，这在企业采购里往往比技术细节更能决定能否落地。

# ClickHouse Cloud 符合 Microsoft Azure Consumption Commitment（MACC）资格

> 原文标题：ClickHouse Cloud is Microsoft Azure Consumption Commitment eligible
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-microsoft-azure-consumption-commitment-eligble
> 发布日期：2025-02-05
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse Cloud 现已具备 **Microsoft Azure Consumption Commitment（MACC）** 资格，客户可用既有的 Azure 承诺支出来覆盖 ClickHouse Cloud 的用量。
- 在 Azure Marketplace 上只有少数服务与解决方案能拿到这一资格，ClickHouse Cloud 是其中之一。
- MACC 资金可覆盖 ClickHouse Cloud 服务成本的 **100%**，并叠加已谈定的折扣。
- 走 Azure Marketplace 采购还能省掉额外的内部预算审批，从而缩短采购周期。
- 与 Azure 生态的集成点包括：`azureBlobStorage` 表函数直接查询 Blob Storage、用 ClickPipes 从 Azure Event Hubs 等源摄取、以及 Microsoft Power BI 官方连接器。

## 导读

这篇公告面向的是已经在 Azure 上有承诺支出的企业客户：ClickHouse Cloud 在 2024 年 6 月于 Azure 上 GA，现在进一步获得 MACC 资格。文章讲清了三件事——MACC 资格带来的两个具体财务与采购收益、ClickHouse Cloud 在 Azure 生态里怎么用数据、以及从哪里开始试用。对采购与架构决策者而言，重点是「钱能复用」和「数据不用搬」这两条。

---

我们很高兴宣布 ClickHouse Cloud 现在具备 Microsoft Azure Consumption Commitment（MACC）项目的资格。这是一项重要进展，因为它让 ClickHouse Cloud 客户可以把既有的 Microsoft Azure 承诺用于其 ClickHouse Cloud 用量。Azure Marketplace 上只有少数精选的服务与解决方案能获得这一权益，而我们进入 MACC 项目，有力证明了 ClickHouse Cloud 为 Azure 客户带来的价值。

通过 Microsoft Azure Marketplace 注册 ClickHouse Cloud，本就已经为 Azure 客户统一并简化了开通与计费流程。MACC 资格更进一步，带来以下关键收益：

* **简化内部采购流程**：通过 Azure Marketplace 采购可精简流程，并帮助整合供应商关系。可以使用预承诺资金，意味着客户采购 ClickHouse Cloud 时无需额外的内部预算审批，从而加快流程。
* **既有的预算利用**：客户可以用 Azure MACC 资金覆盖 ClickHouse Cloud 服务成本的 100%。把 MACC 额度分配到 ClickHouse Cloud 的用量上，能最大化既有 Azure 投资的价值，并借助已谈定的折扣以更具成本效益的方式使用 ClickHouse Cloud。

自 2024 年 6 月[在 Azure 上正式 GA](https://clickhouse.com/blog/clickhouse-cloud-is-now-generally-available-on-microsoft-azure) 以来，ClickHouse Cloud 在各行业的采用迅速增长。客户已在实时分析、数据仓库和可观测性等关键用例上借助其能力。其高性能、高性价比的架构，使它成为希望从海量数据中实时提取洞察的企业的首选。

ClickHouse Cloud 与 Azure 生态无缝集成。客户可以用 [azureBlobStorage 表函数](https://clickhouse.com/docs/en/sql-reference/table-functions/azureBlobStorage)直接查询 Azure Blob Storage 中的数据，也可以通过 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 从受支持的[数据源](https://clickhouse.com/docs/en/integrations/clickpipes/kafka#supported-data-sources)（例如 Azure Events Hubs）把数据摄取进 ClickHouse Cloud。我们最近还[发布了 Microsoft Power BI 连接器](https://clickhouse.com/blog/official-microsoft-power-bi-connector)，让 Azure 客户能在 ClickHouse 中存储的数据之上构建可视化与业务级看板。

> 💡 **译注**：为什么一条「符合 MACC 资格」的公告值得单独发？因为对企业采购而言，云厂商的承诺支出（commitment）本质是「已经预付、但还没花掉的钱」——花不掉是浪费，花到别的供应商那里又不计入承诺。让 ClickHouse Cloud 的消费计入 MACC，等于把一笔原本被锁死的预算变成了可选项，客户的边际决策因此从「要不要新批一笔钱」变成「要不要用已经花掉的额度」。这也是为什么文中把「无需额外内部预算审批」放在收益第一条：省下的主要是组织流程时间，而非折扣本身。

今天就开始使用 [Microsoft Azure Marketplace 上的 ClickHouse Cloud](https://azuremarketplace.microsoft.com/en-us/marketplace/apps/clickhouse.clickhouse_cloud?tab=Overview)！注册免费试用即可获得 300 美元额度，完整体验 ClickHouse Cloud 的能力。试用结束后，可以继续按 pay-as-you-go（PAYG，按量付费）方式使用，或联系我们的销售团队定制适合你需求的方案：[info@clickhouse.com](mailto:info@clickhouse.com)。

## 总结

- **MACC 资格解决的是预算归属问题**：把 ClickHouse Cloud 消费计入既有 Azure 承诺支出，可覆盖 **100%** 成本，还能叠加已谈定折扣。
- **采购路径更短**：走 Azure Marketplace 免去额外的内部预算审批，主要收益是流程时间而非单价。
- **数据不必搬**：`azureBlobStorage` 表函数让 ClickHouse 直接读 Blob Storage，ClickPipes 支持 Azure Event Hubs 等源持续摄取。
- **可视化侧已打通**：Microsoft Power BI 官方连接器让 Azure 客户在 ClickHouse 数据上做业务看板。
- **适用边界**：这些收益只对通过 Azure Marketplace 订阅 ClickHouse Cloud 的客户成立，直接注册的账号不在此列。

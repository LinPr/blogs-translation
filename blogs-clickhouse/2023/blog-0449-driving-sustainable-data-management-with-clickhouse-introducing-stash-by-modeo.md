# 用 ClickHouse 推动可持续的数据管理：Modeo 推出 Stash

> 原文标题：Driving Sustainable Data Management with ClickHouse: Introducing Stash by Modeo
> 原文链接：https://clickhouse.com/blog/driving-sustainable-data-management-with-clickhouse-introducing-stash-by-modeo
> 发布日期：2023-06-27

---

## 核心要点

- 法国数据工程公司 Modeo 把「数据量增长」与「减少环境影响」这对矛盾做成了产品：Stash，用 ClickHouse 承接客户数据平台的元数据与日志。
- Stash 的链路是：所有日志与元数据先落到对象存储（Google Cloud Storage），再加载并压缩进 ClickHouse，以换取高效存储。
- 选型理由是低延迟、高吞吐、高压缩率三者同时成立：Modeo 评估了多个数据仓库方案，认为 ClickHouse 在可扩展性、实时分析、客户满意度三项评测上都领先。
- 客户可以直接看到用量模式、对应成本与由此产生的碳足迹——这正是 Modeo 企业社会责任（CSR）议题中「帮客户监测并优化成本、碳足迹、用量」的落点。
- Goulani 报告称引入 ClickHouse 后成本显著下降、数据采用率提升；Stash 当时正在以 beta 形式铺开。
- 下一步是把实时处理能力用于安全场景，例如及时发现对表、数据库等数据资产的未授权访问。

## 导读

这是一篇 2023 年的客户案例，主角是法国数据工程公司 Modeo 及其产品 Stash。它要回答的问题是：一家咨询型数据公司如何把「客户的平台越来越贵、越来越耗能」这件事，变成一个可持续、可度量、还能卖的产品。答案是把客户数据平台的元数据和日志集中到 ClickHouse，让用量、成本、碳足迹三者在同一处被观察。文章里技术细节不多，值得留意的是架构上「先落对象存储、再压缩进 ClickHouse」这个顺序，以及 Modeo 对「实时」走向安全场景的判断。

---

衡量不断增长的数据量与最小化环境影响的平衡，一直是数据工程中一个复杂的挑战。然而，法国一家颇具开拓性的数据工程公司 [Modeo](https://modeo.ai/) 成功地把这个挑战变成了机会。

Modeo 以其健壮的数据工程基础设施著称，其服务受到 L'Oréal、Silvr 和 ManoMano 等行业领军企业的信任。他们最新的解决方案 Stash 借助 ClickHouse 的可扩展性与存储效率，交付可持续的数据管理。

Modeo 面临的挑战是：在数据量不断增长的同时，准确测量数据使用与存储所产生的实时碳排放。作为聚焦气候变化的企业社会责任（CSR）倡议的一部分，Modeo 的 CTO Ismael Goulani 表示，他们需要一个方案，让客户能够监测并优化其数据平台的成本、碳足迹与用量。

## 介绍由 ClickHouse 驱动的 Stash

Modeo 推出了 [Stash](https://www.getstash.io/)，这个方案把客户数据平台上的元数据与日志同步到 ClickHouse 中。凭借低延迟、高吞吐与高效的存储能力，ClickHouse 让 Stash 得以交付无与伦比的服务。「我们相信，随着数据驱动型企业的增多，数据消费者会出现指数级增长。Stash 通过提供关于数据用量与成本的洞察，帮助客户可持续地管理这种增长，最终带来更好的业务成果与更高的数据采用率，」Goulani 解释道。

![Stash_dashboard.png](https://clickhouse.com/uploads/Stash_dashboard_df3e33fa3a.png)
*这张截图展示了平台上用户活动的计数。「活动」涵盖运行查询、打开看板等各种交互。这项监测让用户能够追踪自己的使用模式、对应成本，以及由此在一段时间内产生的碳足迹。*

## Stash 架构

Stash 与 ClickHouse Cloud 集成。所有日志与元数据先被加载进对象存储（Google Cloud Storage）。随后它们被加载并压缩进 ClickHouse，以实现高效存储。

![Stash_arch_1.png](https://clickhouse.com/uploads/Stash_arch_1_401077c5cd.png)
![Stash_arch_2.png](https://clickhouse.com/uploads/Stash_arch_2_19846b5100.png)

> 💡 **译注**：为什么要把对象存储放在 ClickHouse 前面，而不是让客户端直接写 ClickHouse？因为 Stash 摄取的是客户平台的**元数据与日志**——这类数据来源分散、格式不一、还会被回溯重放。对象存储在这里承担的是「原始落地区」的角色：先无损留存原始字节，再由 ClickHouse 按自己的列式布局压缩入库。这样重复消费、schema 变更、历史重算都不需要回到源头重新采集，而真正被长期查询的，始终是 ClickHouse 里那份压缩过的列式数据。代价是多了一次搬运，所以只有在原始数据需要留存或重放时才划算。

## 为什么选 ClickHouse？理想的数据仓库方案

Modeo 需要一个能快速取回数据、又能高效存储数据的系统。ClickHouse 凭借其独特结构满足了这两点——既能快速访问数据，又有出色的数据压缩以实现高效存储。这些关键特性让 ClickHouse 成为满足 Modeo 严苛要求的首选。

当被问到 Modeo 为何为 Stash 选择 ClickHouse 时，Goulani 说：「我们从可扩展性、实时分析和客户满意度三个方面评估了多个数据仓库方案。ClickHouse 在所有这些参数上都胜过竞争对手。」

Goulani 进一步强调：「ClickHouse 的高可扩展性、处理海量数据的能力以及高效的存储，使它成为我们的理想方案。我们的客户尤其欣赏 ClickHouse 提供的低延迟和实时分析能力。」

除了这些好处，ClickHouse 在他们选型过程中看重的其他方面同样出色。它的成本效益是一大优势，让 Modeo 得以维持一个强健的数据仓库方案，而不必抬高运营开支。它还提供完整的 SQL 支持，使与既有工具的集成为顺畅，也便于他们的开发者操作数据。此外，它直觉化的设计与易用的界面大幅降低了上手难度，缩短了新成员的学习曲线，促进了高效的工作流。借助 ClickHouse，Modeo 找到了一个不仅满足当下需求、也为未来需求保留适应性的方案。

## 看到成果：成本下降与数据采用率提升

ClickHouse 的落地为 Modeo 带来了显著收益。「自从引入 ClickHouse，我们看到了成本的显著下降、数据采用率的提升，以及客户业务成果的改善，」Goulani 报告说。「我们正在以 beta 形式铺开 Stash，并热切期待随着更多客户开始使用，分享更多效果数据。」

## 用 ClickHouse 做可持续且高效的数据管理

ClickHouse 改变了 Modeo 的数据管理方式。正如 Goulani 总结的：「有了 ClickHouse，我们不只是在管理数据；我们是在可持续且高效地管理数据，这带来了更好的业务成果和数据采用率。」

随着各行各业对数据与访问监测的需求激增，Modeo 计划通过其 Stash 平台把 ClickHouse 的能力发挥到最大。一个关键重点是把它的实时处理能力用于一系列新兴应用，尤其是在安全领域。有了 ClickHouse，Modeo 可以构建更成熟的系统，及时发现对数据资产（如表、数据库等）的未授权访问，从而强化平台的防御机制并增进客户信任。这一结合让 Modeo 得以增强其服务，交付一个越来越安全、越来越易用的平台。

## 了解更多

访问：[https://www.getstash.io/](https://www.getstash.io/)

访问：[https://modeo.ai/](https://modeo.ai/)

## 总结

- **Stash 的定位是「把可持续性做成可观测指标」**：它同步客户数据平台的元数据与日志，让用户在同一个界面里看到用量、成本与碳排放三者的对应关系，而不只是账单数字。
- **架构上的关键顺序是先对象存储、再 ClickHouse**：Google Cloud Storage 承担原始落地与重放，ClickHouse 承担压缩后的长期查询；这个选择只在原始数据需要留存或回溯时才是对的。
- **选型逻辑集中在「三件事同时成立」**：低延迟、高吞吐、高压缩率——Modeo 明确表示在可扩展性、实时分析与客户满意度三项评测上 ClickHouse 领先，且成本效益、SQL 支持、上手难度都参与了决策。
- **结论性数字要谨慎对待**：文中「成本显著下降、采用率提升」是客户方的定性表述，没有给出具体幅度，且 Stash 当时仍在 beta 阶段，效果数据尚未完全公开。
- **下一步是安全场景**：Modeo 计划用 ClickHouse 的实时处理能力检测对表、数据库等数据资产的未授权访问，这是这套「先集中元数据与日志」的架构自然延伸出的用法。

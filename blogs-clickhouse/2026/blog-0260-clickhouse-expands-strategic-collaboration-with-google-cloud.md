# ClickHouse 扩大与 Google Cloud 的战略合作：更深集成、云上灵活性，以及新一代性能

> 原文标题：ClickHouse expands strategic collaboration with Google Cloud, bringing deeper integration, cloud flexibility, and next-generation performance
> 原文链接：https://clickhouse.com/blog/clickhouse-expands-strategic-collaboration-with-google-cloud
> 发布日期：2026-04-22
> 原文作者：Tanya Bragin

---

## 核心要点

- ClickHouse 在 Google Next 26 上宣布与 Google Cloud 战略合作扩展，四项里程碑：Google Cloud Lakehouse 原生集成、BYOC 上线 Google Cloud、ClickHouse Cloud 迁移到 Google 自研 Arm 处理器 **Axion**、ClickHouse MCP server 与 **Google Antigravity** 集成。
- Lakehouse 集成让客户能跨数据湖与 ClickHouse 部署无缝查询，无需数据复制、复杂 ETL 管道或额外基础设施开销；查询延迟保持在**亚秒级**。
- BYOC 让 ClickHouse Cloud 跑在客户自己的 **VPC** 内，数据不出客户环境，IAM/网络/加密归客户，ClickHouse 负责开通、升级、监控、扩缩容。
- 迁到 **Axion**（Google 基于 Arm 的自研 CPU）后，吞吐与延迟均有显著改善，且对应用和查询**零改动**，迁移对现有客户**自动进行、无需操作**。
- ClickHouse MCP server 把 ClickHouse 接入 Google Antigravity 这类 AI 原生 IDE。

## 导读

这是 ClickHouse 在 Google Next 26 上的联合公告，四项交付物分别对应四类诉求：分析范围（Lakehouse 集成）、合规与部署（BYOC）、性价比（迁到 Axion）、以及开发体验（MCP + Antigravity）。文中最实的一条是 Axion 迁移——对 ClickHouse Cloud 客户自动发生、应用与查询不用改，这意味着性能收益是「白拿」的，但也意味着你需要关注基准测试所对应的具体负载类型。读完你能判断哪几项现在就能用、哪几项要等。

---

**旧金山，2026 年 4 月 22 日 —** 实时分析、数据仓库、可观测性与 AI/ML 领域的领导者 ClickHouse 今日在 Google Next 26 上宣布大幅扩展与 Google Cloud 的战略合作。此次公告涵盖四项重大里程碑：与 Google Cloud Lakehouse 的原生集成、ClickHouse Bring Your Own Cloud（BYOC）的推出、Google Cloud 上的 ClickHouse Cloud 迁移至 Google 自研的基于 Arm 的 Axion 处理器，以及 ClickHouse MCP server 与 Google Antigravity 之间的新集成。

这些进展在整个数据生态中带来更深的互操作性，为注重安全的企业扩展了部署灵活性，并为全球共同客户在查询性能与成本效率上带来可观的收益。

这次扩展建立在 ClickHouse 于 Google Cloud 生态中日益增长的存在之上——在那里，数以千计的数据密集型组织依赖 ClickHouse Cloud 来支撑规模化下的实时可观测性、商业智能、AI/ML 管道与分析型应用。合作的加深体现了 ClickHouse 与 Google Cloud 的共同承诺：为数据团队提供更快、更灵活、更具成本效益的基础设施，以驱动下一代分析。

## Google Cloud Lakehouse 集成：跨数据湖与 ClickHouse 的统一分析

ClickHouse 现已与 Google Cloud Lakehouse 原生集成，使客户能够跨数据湖与 ClickHouse 部署无缝查询数据，无需数据复制、复杂的 ETL 管道或额外的基础设施开销。数据团队可以在 Lakehouse 托管的表上直接利用 ClickHouse 的亚秒级查询性能，并与现有 ClickHouse 工作负载并存，全部通过单一统一界面完成。

对在 Google Cloud Storage 以及其他 Lakehouse 兼容数据源上管理大量结构化与半结构化数据的组织，这一集成消除了在系统之间搬运数据的摩擦。团队现在可以把 ClickHouse 业界领先的查询引擎应用于其完整数据资产，加快洞察产出，同时降低运维复杂性与基础设施成本。[了解更多](https://clickhouse.com/blog/google-lakehouse-runtime)。

## Google Cloud 上的 Bring Your Own Cloud

ClickHouse 的 Bring Your Own Cloud（BYOC）部署模式现已向 Google Cloud 客户提供。BYOC 使组织能够直接在自己的 Google Cloud Virtual Private Cloud（VPC）内运行 ClickHouse Cloud，从而获得全托管服务的运维简便性，同时不放弃对数据环境的控制权。

借助 Google Cloud 上的 BYOC，数据从不离开客户环境。所有 IAM 策略、网络控制与加密配置始终由客户直接拥有，而 ClickHouse 负责运维层，包括开通、升级、监控与扩缩容。对受严格数据驻留、合规或主权要求约束的企业，BYOC 提供了一条无妥协采用 ClickHouse Cloud 全部能力的路径。[了解更多](https://clickhouse.com/blog/byoc-gcp-ga)。

## 迁移到 Axion：Arm 上更快的查询、更低的成本

Google Cloud 上的 ClickHouse Cloud 正在迁移到 Google Cloud 的 Axion 处理器——这是 Google 自研的、基于 Arm 的 CPU，专为数据密集型、计算密集的工作负载打造。这次迁移在查询吞吐与成本效率两方面都带来显著改善，使客户能够以更低成本处理更多分析工作负载，且无需对应用或查询做任何改动。

早期基准测试显示，实时分析负载在 Axion 上的吞吐与延迟都有可观提升，进一步巩固了 ClickHouse 作为全球最快实时分析数据库的地位。迁移对 Google Cloud 上的 ClickHouse Cloud 客户自动进行，无需任何操作。

转向 Axion 体现了 ClickHouse 的持续承诺：利用最新的基础设施进展，为规模化运行关键任务分析的客户提供一流的性价比。[了解更多](https://clickhouse.com/blog/google-axion)。

## ClickHouse MCP server 与 Google Antigravity

ClickHouse MCP server 让 ClickHouse 能够与 Google Antigravity 这类 AI 原生 IDE 集成。Antigravity 引入了诸如 Comment on Artifacts 之类的创新功能，带来开发者与数据分析师一直期待的工作流改进。[了解更多](https://clickhouse.com/blog/google-antigravity)。

> 💡 **译注**：把「迁移到 Axion」写成「无感升级」容易让人误判风险。CPU 架构切换真正敏感的从来不是 SQL 语义，而是那些隐式依赖指令集或向量化宽度的路径——比如 SIMD 相关的哈希、过滤、聚合实现，以及可选用的压缩编解码库。官方说应用与查询零改动，指的是接口层兼容；如果你的负载对某个特定编码或函数性能极为敏感，仍应重跑自己的基准，而不是直接套用官方结论。

## 关于 ClickHouse

ClickHouse 是最快、最节省资源的实时数据仓库，专为任意规模的分析而打造。ClickHouse 受到全球数千家公司的信赖，支撑着可观测性、商业智能等领域的任务关键型分析工作负载。

---

## 总结

- **四项交付物对应四类诉求**：Lakehouse 集成扩大可查询范围，BYOC 解决数据驻留，Axion 迁移提升性价比，MCP + Antigravity 改善开发体验。
- **Lakehouse 集成的实质是「免搬运」**：直接在 Lakehouse 托管的表上跑 ClickHouse 查询，省掉 ETL 管道与额外基础设施。
- **Axion 迁移是自动的，但基准要自己跑**：官方说零改动、无需操作；对向量化实现或特定编码敏感的负载，仍建议用真实数据复核吞吐与延迟。
- **BYOC 的控制边界要看清**：数据、IAM、网络、加密归客户；ClickHouse 管的是开通、升级、监控与扩缩容这类运维层。
- **公告里没有给出具体数字**：Axion 的「显著改善」未附吞吐倍数或延迟百分比，选型时这类结论必须用自己的 workload 验证。

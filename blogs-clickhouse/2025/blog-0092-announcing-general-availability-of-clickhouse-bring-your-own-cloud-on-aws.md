# ClickHouse BYOC（Bring Your Own Cloud）在 AWS 上正式可用

> 原文标题：Announcing General Availability of ClickHouse BYOC (Bring Your Own Cloud) on AWS
> 原文链接：https://clickhouse.com/blog/announcing-general-availability-of-clickhouse-bring-your-own-cloud-on-aws
> 发布日期：2025-02-19

---

## 核心要点

- ClickHouse BYOC 在 **AWS 上正式 GA**，数据面（存储与计算）完全部署在客户自己的 AWS VPC 内，ClickHouse VPC 只保留管理组织的 Web 与 API 接口。
- 托管在客户 VPC 的不只是磁盘数据，还包括计算节点的内存与本地磁盘缓存、以及**备份数据**；只有最关键的遥测与告警被允许发回用于健康监控。
- 客户能拿到 ClickHouse Cloud 的完整能力：基于 **SharedMergeTree** 的计算存储分离、计算节点纵向与横向无缝扩缩、以及**计算与计算分离**（compute-compute separation）。
- 实际收益包括多租户工作负载的细粒度隔离、更低的单位基础设施成本、以及延续已有的 AWS 承诺用量与折扣；VPC peering 可进一步降低大数据量下的传输费用。
- 该发布是 **2024 年 12 月 10 日**宣布的 ClickHouse 与 AWS **五年战略合作协议**的一环。

## 导读

对银行、医疗、网络安全这类受数据治理与数据驻留强约束的行业，「上 SaaS」往往卡在一条硬性要求上：敏感数据不能离开自己的 VPC。ClickHouse BYOC 想解的就是这个矛盾——把数据面放进客户自己的 AWS 账号，把控制面留在 ClickHouse 侧，于是用户既能拿到全托管 ClickHouse Cloud 的功能，又不用在安全评审上打一场硬仗。这篇发布说明讲清了三件事：架构上数据边界划在哪、客户因此能获得什么、以及这件事在 ClickHouse 与 AWS 的合作里处于什么位置。读完你能判断 BYOC 与普通 ClickHouse Cloud、以及纯自管部署之间的差别在哪。

---

随着企业用云原生架构在 AWS 上现代化，它们既能利用 AWS 全面的安全控制，又能满足各自特定的合规要求与地域法规。AWS Virtual Private Cloud（VPC）为安全的数据库部署提供了基础，而把敏感数据保持在客户自己的 VPC 边界内是一项关键要求。

[ClickHouse BYOC](/cloud/bring-your-own-cloud) 让组织在获得 ClickHouse Cloud 实时分析能力的同时，确保数据完全留在自己的 AWS VPC 环境中，从而简化安全评审与合规流程。在 ClickHouse BYOC 架构中，由存储与计算资源构成的数据面保留在客户自己的 VPC 内，而不会被传输到 ClickHouse VPC；客户可以利用 AWS 丰富的安全控制来满足特定的治理要求。

> **Note**：原文此处是一个跳转至 `/cloud/bring-your-own-cloud` 的「Request access」按钮，BYOC 需联系 ClickHouse 申请开通。

> 「ClickHouse Cloud 的演进受我们与用户紧密合作所获得的洞察影响。我们在银行、医疗和网络安全领域的用户必须遵守数据治理要求。通过 AWS 上的 ClickHouse BYOC，我们把全托管 ClickHouse Cloud 的所有功能，放到客户熟悉且信任的运行环境里……也就是他们自己的 AWS VPC。」
>
> Tanya Bragin，ClickHouse 产品与营销副总裁

采用 ClickHouse BYOC 的客户可以享受完整的计算存储分离（由专有的 [SharedMergeTree 引擎](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates)驱动）、计算节点的无缝纵向与横向扩缩，以及[计算与计算分离](https://clickhouse.com/blog/introducing-warehouses-compute-compute-separation-in-clickhouse-cloud)。这些能力让多租户环境中的工作负载得以细粒度隔离，计算资源能更有针对性、更独立地分配，从而优化计算资源使用、降低基础设施成本。

> 「AWS 上的 ClickHouse BYOC 改变了我们部署和管理 ClickHouse 的方式，让整个过程更精简、更具成本效益。通过迁移到共享存储架构并利用计算与计算分离能力，相比我们自管的 ClickHouse 部署，我们显著优化了基础设施成本。」
>
> Krishna Sai，SolarWinds CTO

## ClickHouse BYOC 架构

在 BYOC 部署模型中，所有客户数据都托管在 AWS 上客户自己的 VPC 内。这包括磁盘上存储的数据、计算节点处理过的数据（含内存与本地磁盘缓存），以及备份数据。唯一托管在 ClickHouse VPC 的组件是用于管理组织和服务的 Web 与 API 接口，负责用户管理、服务启停、扩缩容这类操作。

系统采集的详细日志与指标存储在客户 VPC 内，只有最关键的遥测与告警被允许离开，用于资源利用率与健康状态监控。

![ClickHouse_BYOC_Architecture.png](https://clickhouse.com/uploads/Click_House_BYOC_Architecture_bf220960fd.png)

{{< figure src="/images/posts/clickhouse/blog-0092-announcing-general-availability-of-clickhouse-bring-your-own-cloud-on-aws/01-layers.svg" caption="BYOC 的数据边界：控制面（用户管理、服务启停、扩缩容）留在 ClickHouse VPC，数据面（内存与本地磁盘缓存、SharedMergeTree 共享存储、备份）全部落在客户自己的 AWS VPC 内。" >}}

## ClickHouse BYOC 的收益

AWS 上 ClickHouse BYOC 的发布是我们旅程中的一个关键里程碑——为那些必须遵守最严格数据治理与数据驻留要求的垂直行业和市场，提供灵活、安全、高性能的分析能力，包括网络安全、银行、医疗，以及其他处理敏感 PII 的业务。

企业不再需要在云原生的敏捷性与控制力之间二选一，它们可以同时获得，具体收益如下：

* **数据安全与控制：** BYOC 让客户对数据拥有完全控制，确保符合内部安全策略与监管要求。敏感数据留在客户自己的云环境中，客户对系统访问拥有完整可见性。
* **更高的运维灵活性：** BYOC 提供混合部署模型，客户掌控自己的数据，同时把数据库管理（包括持续的软件升级与补丁）交给 ClickHouse 专家。
* **性能可预测性：** 把 ClickHouse Cloud 数据面部署在专属客户账号中，能确保最优的工作负载隔离，也让客户在选择实例类型以最好地支撑自身工作负载时拥有更大灵活性。
* **云支出优化：** 通过 BYOC，客户可以继续利用已有的云厂商承诺用量与折扣，从而优化云支出。此外，这个模型支持 VPC peering，有助于降低数据传输成本，在大数据量下尤为明显。

> **Note**：原文此处同样是一个「Request access」按钮，指向 `/cloud/bring-your-own-cloud`。

## 更广泛合作的一部分

2024 年 12 月 10 日，ClickHouse, Inc. [宣布](https://clickhouse.com/blog/clickhouse-announces-strategic-collaboration-agreement-with-aws-to-advance-real-time-data-analytics-and-generative-ai-innovation)与 Amazon Web Services（AWS）达成五年战略合作协议，以增强实时数据仓库、可观测性、商业智能、机器学习和生成式 AI 解决方案。这项合作旨在让 ClickHouse Cloud 与 AWS 服务更紧密地集成，促进高性能分析与生成式 AI 应用的开发。今天仅在 AWS 上提供的 ClickHouse BYOC 正式可用，是这段旅程中的一个重要里程碑。

> 💡 **译注**：BYOC 的真正难点不在「把软件装进客户账号」，而在「谁来运维、边界划在哪」。纯自管意味着客户自己负责升级、打补丁、调优，团队成本很高；标准 SaaS 又要求数据进厂商 VPC，过不了安全评审。BYOC 把这两件事拆开：控制面（API、UI、编排）由 ClickHouse 运维，数据面（计算、缓存、存储、备份）留在客户账号。代价是客户仍需提供 AWS 账号、VPC 与网络配置，且目前只在 AWS 上提供——多云部署要到后续版本才可能覆盖。

## 现在就开始

如果 AWS 上的 ClickHouse BYOC 符合你的需求，请[联系我们](https://clickhouse.com/cloud/bring-your-own-cloud)开始使用。

## 总结

- **BYOC 的本质是划一条数据边界**：数据面（存储、计算、内存与本地缓存、备份）全部在客户 AWS VPC 内，ClickHouse VPC 只剩控制面的 Web 与 API。
- **不是「阉割版」**：SharedMergeTree、计算存储分离、纵向与横向扩缩、计算与计算分离这些 ClickHouse Cloud 的核心能力在 BYOC 下同样具备。
- **可观测性数据也留在客户侧**：只有最关键的遥测与告警被允许离开 VPC，这一点是安全评审时最常被追问的细节。
- **成本上有双重空间**：一是共享存储与计算分离降低了单位基础设施开销，二是可以延续已有的 AWS 承诺用量与折扣，VPC peering 还能压掉跨区传输费用。
- **适用边界**：面向需要满足数据驻留与治理强约束的行业（银行、医疗、网络安全等）；目前仅在 AWS 上 GA，且需联系 ClickHouse 申请开通，不是控制台自助功能。

# ClickHouse Cloud 已在 Azure 上进入 Public Beta！

> 原文标题：ClickHouse Cloud is now on Azure in Public Beta!
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-is-now-on-azure-in-public-beta
> 发布日期：2024-05-20
> 原文作者：Krithika Balagurunathan

---

## 核心要点

- 2024 年 5 月，ClickHouse Cloud 在 **Microsoft Azure** 上进入 public beta，此前已在 2022 年 12 月上线 AWS、2023 年 6 月扩展到 Google Cloud。
- Beta 阶段开放**三个区域**：West US 3（亚利桑那）、East US 2（弗吉尼亚）、Germany West Central（法兰克福）。
- 提供两种部署形态：**Production**（不限存储与内存，24GiB 起，可纵向扩到 **1 TiB**、可横向加节点，不使用时自动 idle）与 **Dedicated**（强隔离、性能可预测、配置灵活）。
- 安全能力含四块：**TLS 传输加密 + Azure Blob Storage 静态加密**、**AzureBlobStorage 表引擎**直读、**IP Access List 与 Azure Private Link** 端点管控、**Azure Entra ID SSO**（private preview）。
- 合规方面，Azure 将纳入 **SOC 2 与 ISO 27001** 报告，预计 9 月中旬可用；GA 还将补齐 **Azure Marketplace 订阅**与 **SLA** 两项企业采购要件。
- 配套工具：**Terraform provider** 做服务生命周期自动化，以及重新设计的 Cloud Console。

## 导读

这篇是 Azure 支持的 beta 公告，价值在于它把「一朵新云上到底要补齐什么」列成了清单：区域、部署形态、加密、端点管控、SSO、合规、市场订阅、SLA、集成目录。对使用者来说，最实际的判断依据是同一份功能在 AWS/GCP 与 Azure 上的差异——beta 期缺的正是 Marketplace 订阅与 SLA 这两块，所以只能用于非承诺性负载。文中还点明了 Azure 特有的三条集成路径：Blob Storage（表引擎直读）、Event Hubs（经 ClickPipes）、以及 Power BI Desktop。如果你在为混合云方案做技术选型，这份清单可以直接当 checklist 用。

---

还记得 ClickHouse Cloud 在 2022 年 12 月首次上线，仿佛就在昨天。此后我们经历了一段旋风般的旅程，2023 年 6 月扩展到了 Google Cloud。今天，我们非常激动地宣布 ClickHouse Cloud 已在 Microsoft Azure 上可用！

这次扩张强化了我们的承诺：让 ClickHouse 成为最易获取、最灵活的云分析平台。有了 Azure 上的 ClickHouse Cloud，我们进一步扩大覆盖范围，在最适合你需求的云平台上做大规模数据分析时，提供更大的灵活性与更多选择。

## 几分钟内即可开始

开始使用请[注册](https://clickhouse.cloud/signUp?loc=blog-azure-beta)免费试用，含 $300 额度。服务在三个区域提供：

- 美国：West US 3（亚利桑那）
- 美国：East US 2（弗吉尼亚）
- 欧洲：Germany West Central（法兰克福）

## 契合你需求的部署选项

Azure 上的服务提供两种部署选项：

**Production**：为需要伸缩灵活性、自动伸缩、以及闲置时可 idle 的负载而设计。这个部署选项提供不限量的存储与内存：24GiB 起，可纵向扩展（最高 1 TiB）、也可横向扩展（加节点）。

**Dedicated**：适合需要高级隔离、性能可预测、以及配置上极致灵活性的负载。

关于不同选项的更多信息以及成本估算，请访问我们的[定价页](https://clickhouse.com/pricing?loc=blog-azure-beta)。

![signup.gif](https://cms.clickhouse-dev.com:1337/uploads/signup_bb5396f8e2.gif)

## 特性亮点

我们在 Azure 上的 public beta 提供了健壮的体验，包括：

- **端到端加密**：所有服务都带 TLS 传输加密，以及基于 Azure Blob Storage 的静态加密。
- **Azure Blob Storage 集成**：你可以用 AzureBlobStorage 表引擎从 Azure Blob Storage 无缝把数据搬到 ClickHouse Cloud；细节见[此处](https://clickhouse.com/docs/en/engines/table-engines/integrations/azureBlobStorage)。
- **严格的端点安全**：所有服务都带可配置的端点安全控制，用 IP Access List 限制公网访问；对于想通过私有网络路由流量来实施更强防护的用户，还支持 [Azure Private Link](https://azure.microsoft.com/en-us/products/private-link)。
- **单点登录（SSO）**：与 [Azure Entra ID](https://www.microsoft.com/en-us/security/business/identity-access/microsoft-entra-id)（原 Azure Active Directory）集成做单点登录（private preview）。
- **合规**：我们的合规计划包含 Azure 覆盖，并将纳入 SOC 2 与 ISO 27001 报告，预计 9 月中旬完成。
- **部署与生命周期自动化**：我们的 [Terraform provider](https://registry.terraform.io/providers/ClickHouse/clickhouse/latest) 帮你轻松自动化服务的创建与管理生命周期操作。

此外，我们还有[全新改版的 Cloud Console](https://clickhouse.com/blog/new-clickhouse-cloud-experience)，它用统一的操作面板、无缝的数据加载、即时的数据可视化、深色模式等等，让使用 ClickHouse Cloud 比以往更容易。

> 💡 **译注**：把 Azure 集成写成「表引擎直读 Blob」而不是「先 ETL 搬进来」是刻意的取舍。`AzureBlobStorage` 表引擎让 ClickHouse 在查询时直接列目录、按需读取对象，适合一次性导入或低频冷数据；代价是每次查询都要走对象存储的 HTTP 请求，延迟高、也没有本地排序索引带来的剪枝优势。所以真正持续的实时灌流仍要交给 ClickPipes（Event Hubs），表引擎只作为「零拷贝捞一把历史数据」的补充手段。

## 集成

集成是 ClickHouse 的头等优先事项，我们的 Azure 版本也不例外。有了 Azure 上的 ClickHouse Cloud，你可以借助我们庞大的[集成](https://clickhouse.com/docs/en/integrations)目录，把 ClickHouse Cloud 无缝接入你现有的数据管道。精选亮点包括：

- **数据接入与转换**：Apache Kafka、dbt、[Azure Blob Storage](https://azure.microsoft.com/en-us/products/storage/blobs)、MySQL、PostgreSQL 和 [Azure Event Hub](https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-about)**（由 ClickPipes 驱动）**
- **数据可视化**：Superset、Metabase、Grafana、Deepnote、Tableau 和 [PowerBI Desktop](https://powerbi.microsoft.com/en-us/desktop/)
- **语言客户端**：Python、Golang、Java 和 Node.js
- **SQL 客户端**：Datagrip 和 DBeaver

最后，为了无缝的**托管式摄取管道**体验，我们提供 [ClickPipes](https://clickhouse.com/cloud/clickpipes)，专为持续向 ClickHouse Cloud 摄取数据而构建。

## 即将到来：正式 GA

我们将在未来几周宣布 ClickHouse Cloud 在 Azure 上的 General Availability。届时将包括：

- **Azure Marketplace 订阅**：希望通过 Azure 平台统一账单的用户，可以在 Azure Marketplace 订阅本服务。
- **服务等级协议（SLA）**：为签订承诺消费协议的用户提供 uptime 保障。

无论你是资深的数据从业者，还是刚开始构建第一个分析应用，ClickHouse Cloud 都提供你从数据中即时获得洞察所需的灵活性、安全性与恰当的功能集。[注册](https://clickhouse.cloud/signUp?loc=blog-azure-beta)，我们很期待看到你构建出什么！

---

## 总结

- **beta 的定位是「功能齐、承诺缺」**：区域、加密、端点管控、集成都已到位，但 Azure Marketplace 订阅与 SLA 要等 GA，因此 beta 期不适合承载承诺性生产负载。
- **两种部署形态对应两类需求**：Production 面向需要弹性与闲置 idle 的常规负载（24GiB 起，纵向到 1 TiB、横向加节点）；Dedicated 面向需要强隔离与性能可预测的场景。
- **三处 Azure 专属集成值得记住**：Blob Storage（表引擎直读，适合一次性导入冷数据）、Event Hub（经 ClickPipes 持续摄取）、Power BI Desktop（可视化）。
- **端点安全有两层可选**：IP Access List 限制公网来源，Azure Private Link 走私有网络；后者是合规场景下更彻底的做法。
- 容易踩的坑：`AzureBlobStorage` 表引擎是查询时直读对象，延迟与对象存储请求数挂钩，不要把它当作实时摄取通道；持续灌流应交给 ClickPipes。

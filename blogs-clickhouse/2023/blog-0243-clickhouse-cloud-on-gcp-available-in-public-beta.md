# ClickHouse Cloud 登陆 GCP，进入公开 Beta

> 原文标题：ClickHouse Cloud on GCP Available in Public Beta
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-on-gcp-available-in-public-beta
> 发布日期：2023-05-11

---

## 核心要点

- ClickHouse Cloud 正式在 **Google Cloud Platform（GCP）** 上提供 **Public Beta**，此前它只在 AWS 上可用。
- 三个区域同步开放：AMER 爱荷华 `us-central1`、EMEA 荷兰 `europe-west4`、APAC 新加坡 `asia-southeast1`。
- 两档规格：**Development** 最高 1 TB 存储、16 GiB 内存；**Production** 存储不限、总内存 24 GiB 起。
- Beta 已带的功能包括 **Google Cloud Storage 集成**、TLS 传输加密 + GCS 静态加密、IP Access List 端点访问控制，以及内置 SQL Console。
- GCP 用户现在可以让数据「留在同一个云厂商内」——此前在 BigQuery 之上把 ClickHouse 当「speed layer」的用户，不必再把数据搬出 GCP。
- GA 前还排着五项：灾备（每日备份）、Google Cloud Marketplace 订阅、Private Service Connect、SLA、SOC 2 Type II / ISO 27001 认证。

## 导读

这是 ClickHouse Cloud 从单云走向多云的第一步公告。它要回答的问题很具体：一直用 GCP、并且把 ClickHouse 当作 BigQuery 加速层的团队，能不能不跨云就把实时分析做起来？答案是 Beta 阶段先开放三个区域、两档规格，把存储集成、加密和访问控制都带上。这篇篇幅不长，实质信息集中在区域、规格和 GA 前的能力清单上，读完你能判断自己的工作负载该选哪一档、以及哪些能力还得等。

---

## ClickHouse Cloud 现已在 Google Cloud Platform（GCP）上提供公开 Beta

ClickHouse Cloud 于 2022 年 12 月 6 日发布，让 ClickHouse 用户可以构建实时应用，而无需承担自管理安装的运维负担。

TL;DR —— [现在就开始](https://clickhouse.cloud/signUp?loc=gcp-beta-blog)，几分钟内即可在 GCP 上启动一个服务。

ClickHouse Cloud 的关键优势之一就是上手极其简单。只需点几下就能建好一个服务，并按工作负载的需求自动伸缩，因此永远不必过度预置、也不必为闲置容量付费。我们已经看到不少 ClickHouse 用户把 ClickHouse 当作 BigQuery 之上的[「加速层」（speed layer）](https://clickhouse.com/blog/clickhouse-bigquery-migrating-data-for-realtime-queries?loc=gcp-beta-blog)使用。这次发布让这些用户可以把数据留存在同一个云厂商内。

## 按需选择两种规格

* Development：最适合小型工作负载
    * 存储：最高 1 TB
    * 内存：16 GiB
* Production：为生产环境、以及需要更多存储与内存的工作负载而设计
    * 存储：不限
    * 内存：总内存 24 GiB 起

## 功能亮点

GCP 上的 ClickHouse Cloud 提供以下功能：

* **Google Cloud Storage 集成**：开箱即用的集成，可把数据从云存储搬到 ClickHouse Cloud。此外还有多种集成，帮助你构建端到端方案，详见[这里](https://clickhouse.com/docs/en/integrations?loc=gcp-beta-blog)。
* **端到端加密**：在 ClickHouse，安全是最高优先级。服务提供基于 TLS 的传输加密，以及基于 Google Cloud Storage 加密的静态数据加密。
* **端点安全**：IP Access List 功能让你可以保护端点，使只有指定 IP 能访问数据。
* **内置 SQL Console**，用于数据探索与可视化：
    * 无缝、安全地连接你的数据库
    * 即时探索和查询数据
    * 两三次点击即可基于查询结果构建丰富的可视化
    * 通过共享查询与团队协作

在 GCP 上建立新服务并开始使用只需几分钟。步骤如下：

![Getting Started With GCP Beta](https://clickhouse.com/uploads/gcp_console_2fe9217226.gif)

## 敬请期待 GA 公告，我们还有几项在推进中：

* **灾备（Disaster Recovery）**：Development 与 Production 实例都默认提供每日备份。
* **通过 Google Cloud Marketplace 订阅**：面向希望把账单并入 Google Cloud 的用户。
* **Private Service Connect**：借助 Google Cloud 的私有网络，为传输中的数据提供更强的保护。
* **服务等级协议（SLA）**：面向签署了承诺消费合同的用户。
* **合规认证**：SOC 2 Type II 与 ISO 27001。

## 开始使用

要开始使用，请[在此注册](https://clickhouse.cloud/signUp?loc=gcp-beta-blog)。ClickHouse Cloud 为用户提供 30 天试用，含 300 美元使用额度。服务覆盖三个主要地理区域：

* AMER：爱荷华 – `us-central1`
* EMEA：荷兰 – `europe-west4`
* APAC：新加坡 – `asia-southeast1`

如果你在试用结束后想继续使用该服务，可以添加信用卡，按月度按量付费方案继续，或联系我们洽谈企业版包中的批量折扣。

想了解更多，请[联系我们](https://clickhouse.com/company/contact?loc=gcp-beta-blog)，或访问[定价页面](https://clickhouse.com/pricing?loc=gcp-beta-blog)查看细节。

> 💡 **译注**：公告里「让数据留在同一个云厂商内」这句看着轻描淡写，实际是 Beta 阶段最关键的商业理由。冷数据出云要付出口带宽费、跨云还会拉长链路延迟，而 ClickHouse Cloud 的存储层本来就建立在对象存储上（GCP 上即 GCS），所以换云并不只是「多部署一套」，而是要把整个存储后端与计费路径一起搬过去——这也是为什么 GCS 集成会和 Beta 一起出现，而不是排进 GA 清单。

## 总结

- **范围**：GCP 上的 ClickHouse Cloud 进入 Public Beta，三个区域（爱荷华、荷兰、新加坡）覆盖三大洲，AWS 之外终于有了第二个选择。
- **规格**：Development 上限 1 TB / 16 GiB，适合小负载；Production 存储不限、内存 24 GiB 起，面向生产环境。
- **Beta 已有的能力**：GCS 集成、TLS + GCS 静态加密、IP Access List、内置 SQL Console，安全与集成不再是 GA 的欠账。
- **还缺什么**：每日备份、Marketplace 计费、Private Service Connect、SLA、SOC 2 Type II 与 ISO 27001 都排在 GA 之前——如果这些是你上生产的硬门槛，Beta 阶段就得先等。
- **商务条款**：30 天试用 + 300 美元额度，之后转按量付费，或谈企业版的承诺消费折扣。

# ClickHouse Cloud 进入公开 Beta

> 原文标题：ClickHouse Cloud is now in Public Beta
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-public-beta
> 发布日期：2022-10-04

---

## 核心要点

- ClickHouse Cloud 发布 **Beta**：定位为 serverless 产品，用户不需要管理任何服务器基础设施，注册即可获得 **14 天**免费试用。
- 架构上的四件事：计算与存储**解耦**以支持独立伸缩、以对象存储（S3）作为**主存储**、**多级缓存**削峰降延迟、默认更高的压缩率降成本。
- 计量原则是「只为实际做的工作付费」，不空闲资源付费；服务会按需求自动扩缩容，甚至**暂停**服务。
- 安全采用「默认安全」：自动生成强密码、默认启用 IP 过滤、支持 Google 联邦认证、静态与传输加密、AWS PrivateLink、活动与审计日志；已有 **SOC 2 Type I**，SOC 2 Type II 在进行中，并符合 GDPR 与 CCPA。
- Beta 阶段 Cloud Console 里策展的集成覆盖四类：数据摄取（S3、Kafka、DBT、Airbyte）、可视化（Grafana、HEX、Superset、Deepnote）、语言客户端（Go、Python、Java、Node.js）、SQL 客户端（ClickHouse Client、DataGrip、DBeaver、Arctype）。
- 性能上，用对象存储带来的额外延迟在复杂查询里可忽略，并由多级缓存抵消；官方称在多数查询类型上已接近调优良好的自建 ClickHouse。

## 导读

这是 ClickHouse Cloud 的第一次公开亮相，要回答的问题是「把 ClickHouse 做成 serverless 之后，还算不算 ClickHouse」。官方给的答案分四面：解耦计算与存储换弹性、对象存储换成本与不折腾、多级缓存与压缩守住性能、默认安全与生态集成降低采用门槛。这篇更偏产品定位而非实现细节，但它把后续多年 Cloud 的骨架（存算分离、按用量计费、自动暂停）都摆了出来，读它能理解后面那些 Cloud 特性为什么长成那个样子。

---

![Cloud beta cover - 2 orbits - 5 elements.png](https://clickhouse.com/uploads/Cloud_beta_cover_2_orbits_5_elements_8b925b27e7.png)

自诞生以来，ClickHouse 就一直是大数据集上极速查询的代名词。作为开源 ClickHouse 技术的创造者，我们的目标始终是帮助用户社区以尽可能小的摩擦用上这份能力。正因如此，我们非常激动地宣布 ClickHouse Cloud 的 Beta 版本发布！

我们很自豪能成为增长最快、最受喜爱的开源项目之一，同时我们也看到对 ClickHouse 独特能力的需求持续增长。因此，我们希望通过把这些能力以 serverless 产品的形式提供出来，消除采用路上剩下的所有障碍——用户完全不需要管理服务器基础设施。

**想开始使用，只需[在此注册](https://clickhouse.cloud/signUp)，获得 14 天免费试用。**

## ClickHouse Cloud

为了交付我们关于「云原生、可无缝伸缩、易于使用的分析数据库」的愿景，我们一直在为 ClickHouse Cloud 的体验引入新的创新。举几个例子：

* 通过解耦计算与存储，实现两者的灵活伸缩。
* 以优化过的对象存储作为主存储，免去繁琐的架构改造。
* 用多级缓存提升性能、缓解延迟。
* 默认采用更高的数据压缩率，提升成本效率。

ClickHouse Cloud 大幅简化了开发者、数据工程师和分析师使用 ClickHouse 的方式，让他们无需先规划并扩容集群就能立刻开始构建。他们只需为实际使用的部分付费，同时还能享受业界最佳的价格／性能比。

![cloud.png](https://clickhouse.com/uploads/cloud_d553eb32e5.png)

我们来深入看看 ClickHouse Cloud 几个我们最喜欢的优势。

### 简洁

ClickHouse 自管理版本之所以如此流行，原因之一就是任何人都能极简单、极轻松地上手。下载一个二进制并运行，基本就是使用这款开源软件所需的全部步骤。而且由于它的性能表现，许多用户满足于只跑一台 ClickHouse 服务器。在 ClickHouse Cloud 中，我们延续了对简洁性的承诺，无论用户是运维、开发者还是分析师。

这一切从提供直观的用户界面开始：用户可以在几分钟内开通 ClickHouse Cloud 服务。这种 serverless 形态不需要用户对服务器规格、数量或拓扑做任何输入——这些工作由 ClickHouse Cloud 完成，并对用户抽象掉。

![create_simple_service.gif](https://clickhouse.com/uploads/create_simple_service_191f14bb20.gif)

服务一旦运行起来，升级、负载均衡等管理任务在 ClickHouse Cloud 中都会自动、无感地完成，让管理员的日子更轻松。我们在 ClickHouse Cloud 中创新性地把 S3 对象存储用作主存储，这让扩容时灵活得多。使用 ClickHouse Cloud 后，重新规划服务器规格与部署结构这件事不再必要。

说得再直白一点：**它自己就能跑起来。**

### 效率

绝大多数分析型工作负载的利用率都是波动的：一天中某些时段写入和查询负载很高，其他时段则明显偏低。而需求变化的间隔通常太短，管理员来不及手动调整已预置的服务器。结果就是资源大部分时间闲置，造成不必要的开销。

这就是 ClickHouse Cloud 会按需求自动扩容、缩容甚至暂停服务的原因，从而把资源效率最大化。计算与存储分离意味着我们可以按具体场景预置所需的特定资源，而不必为应对某一方面的需求增长去过度预置一整个服务器。同样值得注意的是，把对象存储用作主存储对服务的成本效率影响很大，尤其在服务大数据集时。

我们的[定价模型](https://clickhouse.com/pricing)也体现了对效率的这一承诺：你只为完成的工作付费，不为闲置资源付费。减少浪费的资源同时也有环境收益，这对我们以及许多希望尽可能降低碳足迹的客户来说，正变得越来越重要。

### 安全

ClickHouse Cloud 以「安全优先」的理念构建，这一理念贯穿整个平台。这种「默认安全」的思路意味着 ClickHouse Cloud 会默认生成安全密码并强制启用 IP 过滤。一支安全团队持续监控和评估安全威胁，致力于保障客户数据的安全与完整性。

此外，平台具备强认证与基于角色的访问控制，包括通过 Google 的联邦认证。它采用强加密保护静态数据和传输中的数据，并提供强网络访问控制（包括对 AWS PrivateLink 的支持），同时提供活动日志与审计日志。

我们已经取得 SOC 2 Type I 等认证，SOC 2 Type II 正在推进中。ClickHouse Cloud 同时符合 GDPR 与 CCPA。

### 生态

ClickHouse Cloud 能够与其他系统无缝交互，比如数据源、用户界面和编程语言，很多时候只需在我们 Cloud Console 里点几下。在坚实的开源基础之上，我们正大力投入开发与维护一组战略性的集成，并与生态内许多关键厂商保持积极合作，帮助他们与我们的平台集成。我们出色的社区里也满是正在开发和发布各自与 ClickHouse 交互方式的组织与个人。

Beta 发布时，我们在 Cloud Console 中策展了一份 ClickHouse 集成清单，包括：

| 数据摄取 | 数据可视化 | 语言客户端 | SQL 客户端 |
|---|---|---|---|
| S3 | Grafana | Go | ClickHouse Client |
| Kafka | HEX | Python | DataGrip |
| DBT | Superset | Java | DBeaver |
| Airbyte | Deepnote | Node.js | Arctype |

关于分类与支持等级的完整清单及更多细节，见[我们的公开文档](https://clickhouse.com/docs/en/integrations/)。

![s3-integration.gif](https://clickhouse.com/uploads/s3_integration_1bb489af2a.gif)

### 速度

ClickHouse 以查询速度著称，尤其是在体量巨大、增长迅速的数据上。因此，即便有上面提到的所有额外好处，ClickHouse Cloud 交付用户所期待的速度对我们来说也极其重要。

我们自己基准测试的早期结果是公开的，可以在[这里](https://benchmark.clickhouse.com/)找到。能够调优和调整云平台的某些环节，意味着 ClickHouse Cloud 在这方面会持续改进；但即便现在，在大多数查询类型上我们已经看到它与调优良好的 ClickHouse 自管理版本接近持平。使用对象存储带来的额外延迟在复杂查询中会变得微不足道，同时还会被 ClickHouse Cloud 内置的先进多级缓存能力所缓解。

我们相信，凭借这些效率提升以及大体保持住的查询与数据加载速度，ClickHouse Cloud 提供了业界最佳的价格性能比。

## 免费试用

**想开始使用，只需[在此注册](https://clickhouse.cloud/signUp)，获得 14 天免费试用。**

## 更多资源

* ClickHouse Cloud [兼容性指南](https://clickhouse.com/docs/en/whats-new/cloud-compatibility)：了解自管理 ClickHouse 与 ClickHouse Cloud 之间的差异
* 与我们联系：在 [Slack](https://clickhousedb.slack.com/join/shared_invite/zt-1gh9ds7f4-PgDhJAaF8ad5RbWBAAjzFg) 加入 ClickHouse 社区

> 💡 **译注**：把对象存储当作「主存储」是这个 Beta 最重要的架构赌注。S3 的吞吐与延迟都远不如本地 NVMe，但它便宜、近乎无限、且不需要在扩容时搬迁数据——所以 ClickHouse 必须靠多级缓存（本地磁盘 + 内存）把这层差距遮住，同时靠默认更高的压缩率减少要读的字节数。这也解释了为什么「计算与存储解耦」和「按用量计费」能同时成立：计算节点闲置即可释放，数据仍然躺在 S3 上，不会因为暂停服务而丢失。

## 总结

- **形态**：ClickHouse Cloud 以 serverless 产品进入 Beta，用户不碰服务器、不规划拓扑，注册后 14 天免费试用。
- **架构三根支柱**：计算与存储解耦（独立伸缩）、对象存储作主存储（省成本、免搬迁）、多级缓存 + 更高默认压缩（兜住性能）。
- **计费**：只按实际工作量付费，不按预置资源付费；负载低谷时服务会自动缩容甚至暂停。
- **安全基线**：默认强密码 + 默认 IP 过滤、RBAC 与 Google 联邦认证、静态/传输加密、AWS PrivateLink、审计日志；SOC 2 Type I 已具备，Type II 在途，GDPR/CCPA 合规。
- **生态**：Beta 时 Console 内策展了 16 个集成，覆盖摄取、可视化、语言客户端与 SQL 客户端四类。
- **要留意的边界**：对象存储带来的延迟靠缓存抵消，「接近持平自建版」说的是大多数查询类型——对延迟极敏感的短查询，仍需按自己的负载实测。

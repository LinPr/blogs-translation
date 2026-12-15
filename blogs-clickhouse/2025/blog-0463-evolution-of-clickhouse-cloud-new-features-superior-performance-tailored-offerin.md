# ClickHouse Cloud 的演进：新能力、更高性能与更贴合的分层

> 原文标题：The evolution of ClickHouse Cloud: new features, superior performance, and tailored offerings
> 原文链接：https://clickhouse.com/blog/evolution-of-clickhouse-cloud-new-features-superior-performance-tailored-offerings
> 发布日期：2025-01-22
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse Cloud 于 **2022 年 12 月**上线，如今已有 **1000+ 家公司**接入，每天合计执行 **55 亿次查询**、扫描 **3500 万亿条记录**、数据总量 **100PB**。
- 两年内覆盖 AWS、GCP、Azure、AliCloud 四大云、共 **25 个区域**，并补齐 ClickPipes、CDC（来自 PeerDB）、SQL Console/查询 API、BYOC 等能力。
- 架构层新增 **compute-compute separation**（多个计算组共享同一份存储）、**make before break（MBB）** 垂直扩缩容，以及更安全的托管升级。
- 同算力下查询性能提升 **1.5–2 倍**，迁到 AWS Graviton 后再带来平均 **25%** 的性能提升。
- 新推出 **Enterprise 层**：TDE/CMEK、HIPAA 合规、定时升级与「slow」发布通道、备份可导出到自有云账号、自定义硬件规格（`HighMem (1:8)`、`HighCPU (1:2)`）、S1 问题 7×24 30 分钟 SLA 与专属 TAM。
- 原有 Development / Production 两层重构为 **Basic**（试用与小项目）与 **Scale**（生产与规模化数据）两种，Basic 基于单副本服务实现。

## 导读

这是一篇产品年度回顾兼分层改版公告。它回答两个问题：过去两年 ClickHouse Cloud 补了哪些短板，以及为什么现在要把套餐从 Development/Production 改成 Basic/Scale/Enterprise。文章的技术含量集中在前半段——compute-compute separation 让读写负载可以各自扩容而不复制数据，MBB 让扩缩容过程不掉容量，SharedMergeTree 加本地缓存预热让升级更平滑。后半段是 Enterprise 层的能力清单，重点在合规、升级节奏控制和灾备。如果你在选型或正在评估要不要从自建搬到托管，这篇能帮你对上号：哪一层对应什么规模、哪些能力只在高阶层有。

---

ClickHouse Cloud 是在[创纪录的时间内建起来的](https://clickhouse.com/blog/building-clickhouse-cloud-from-scratch-in-a-year)，2022 年 12 月推向市场。从那时起，超过一千家公司把工作负载迁进了我们的托管服务；今天，它们每天合计执行 55 亿次查询、扫描 3500 万亿条记录，底层是 100PB 的数据！

过去两年，我们通过与用户紧密合作积累了宝贵的认识。我们持续倾听反馈，并发布新功能来满足他们不断变化的需求。一开始我们专注拓宽部署选择：把支持扩展到所有主流云厂商——AWS、GCP、Azure 和阿里云——并增加更多区域，[目前共支持 25 个区域](https://clickhouse.com/docs/en/cloud/reference/supported-regions)。

我们还增加了不少能力，目标是缩短数据接入、运维控制和分析工具上的价值实现时间。举几个例子，我们：

* 发布了 **ClickPipes**，一个[托管摄取服务](https://clickhouse.com/docs/en/integrations/clickpipes)，最初聚焦 Kafka 兼容服务，后来扩展到 Amazon Kinesis 这类流式服务，并支持[从对象存储持续与批量加载数据](https://clickhouse.com/blog/s3-gcs-clickpipes-beta)。
* 与 PeerDB 联手，把最好的**变更数据捕获（CDC）**技术加进 ClickPipes，最初聚焦 [Postgres](https://clickhouse.com/docs/en/integrations/clickpipes/postgres)，后续会有更多连接器。
* 持续改善分析师体验：与 Arctype 联手，为 ClickHouse Cloud 带来最好的 GenAI 辅助 **SQL Console**，并把能力扩展到[查询 API 端点](https://clickhouse.com/docs/en/get-started/query-endpoints)和[仪表盘](https://clickhouse.com/docs/en/cloud/manage/dashboards)。我们把这些能力[原生集成](https://clickhouse.com/blog/clickhouse-cloud-console-rebuilt)进云控制台，保证体验连贯。
* 继续加固**托管数据库升级**——这是我们云产品最有吸引力的特性之一——在变更管理上投入了大量精力，并引入[发布通道](https://clickhouse.com/docs/en/manage/updates#release-channels-upgrade-schedule)，让用户对升级有更强的控制与灵活性。
* 为 AWS 增加 **Bring-Your-Own-Cloud（BYOC）**部署选项，用户可以继续享受全托管服务的好处，同时[数据留在自己的 VPC 里](https://clickhouse.com/docs/en/cloud/reference/byoc)。

## 既有部署的演进

过去两年构建和运营产品的过程中，我们从用户那里学到了很多关于其工作负载与需求的东西，也一直在努力不只是加功能，而是从根上演进云的底层架构。
进入 2025 年，我们很高兴宣布基于这些认识，对 ClickHouse Cloud 主体产品做出一系列重要改进。

### 计算与计算分离

ClickHouse Cloud 现在支持[计算与计算分离](https://clickhouse.com/docs/en/cloud/reference/warehouses)，多个计算副本可以并发访问同一份底层数据存储。这种架构允许独立扩缩计算资源以应对不同工作负载，而不需要复制数据。

这带来了更好的工作负载隔离，以及每类工作负载更稳定的性能。例如，现在可以把写者与读者、API 用户与人类用户、不同类型的消费者分开，给它们各自的计算组并相应限制计算资源。把计算拆成多个组还能显著省钱：可以为每个组按需定规格，而不是为了峰值性能给整体过度配置（更多细节见这篇[博客](https://clickhouse.com/blog/introducing-warehouses-compute-compute-separation-in-clickhouse-cloud)）。

> 「原来要 8 小时的事，现在 30 分钟以内就能做完，对其他服务也没有可感知的影响。A+ 级功能！」
>
> —— Cypress.io

> 💡 **译注**：计算与计算分离的价值不只是「省机器」。共享存储让同一份数据被多个计算组同时挂载，于是资源的边界可以和数据的边界解耦：报表扫描再重也压不到写入链路，写入高峰也不会让面向人的查询排队。反过来这也解释了为什么分层能成立——分层的本质是让不同客户买到不同强度的隔离与 SLA，而隔离正是靠这套架构提供的。

![warehouses_evolution.png](https://clickhouse.com/uploads/warehouses_evolution_e72e540598.png)

### 自动扩缩容的演进

我们为计算副本的垂直扩缩容引入了一个新机制，称为「make before break」（简称 MBB）。在这个新做法里，扩缩容操作会先加一个目标规格的新副本，再移除旧副本。这样扩缩容过程更平滑、对运行中的工作负载打扰更小，因为整个过程中不损失容量。这一点在扩容时尤其重要——扩容本来就是被高资源利用率触发的，先移除副本只会让情况更糟。因此我们得以推出更敏捷的扩容与缩容策略，帮助突发型工作负载自动获得合适规模的计算资源。

我们还在引入横向扩缩的控制手段，让用户可以通过 API 和 UI 以更多方式调整处理工作负载的副本数量。这样，横向扩缩可以用在更多场景里，在需要更多并行处理时动态扩展算力。

### 托管升级的改进

如前所述，安全托管升级为用户带来了显著价值：数据库不断往前演进、增加新功能，用户却始终能保持较新版本。升级前，我们会用合成负载和真实负载对数据库做充分测试，再谨慎地逐步推进用户群升级，一有性能退化的迹象就回滚。这一轮我们把「make before break」（MBB）思路也用到升级上，进一步降低对运行中工作负载的影响。

### 更多部署形态

我们引入「单副本服务（single-replica service）」这一概念，既可独立提供，也可用在 warehouse 里。作为独立产品，单副本服务有规格上限，面向小型测试负载。对想用更省钱的方式验证新想法的开发者来说这是好消息——我们新的 Basic 层就是基于这个概念做的。

在 warehouse 内，单副本服务可以用更大的规格部署，用于那些在规模化场景下不要求高可用的工作负载，比如可重启的 ETL 任务。同时我们也把双副本服务的可用范围扩展到了任意规格。

### 性能与效率改进

我们的云上持续做性能回归测试，确保在推广新数据库版本时用户体验始终最好。过去两年我们增加了一批能力，**在同等计算单元上让查询执行快了 1.5–2 倍、效率也更高**，为用户省下了可观的成本。

这些改进来自许多数据库优化。最重要的一个是为云环境优化了存储：[SharedMergeTree](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates) 让元数据传播更快、写入速率更高。此外引入了临时的本地文件系统缓存来提升小查询性能，并用缓存预热做了优化——把新数据传播到所有副本，加速那些访问最新数据的查询。异步插入让写入可以更频繁、批次更小，用户不必再在 ClickHouse 之外自己做攒批。最后，我们在数据库层开发了新的「analyzer」，支持更多查询优化，并精简了查询的解析与解释。

另外，我们一直在寻找更好的底层硬件来跑既有工作负载。为此我们把 AWS 上的实例迁到了 Graviton。得益于先进架构和能效更高的 Graviton 实例，我们为用户带来了平均 25% 的性能提升，查询更快、资源利用率更高（更多细节见这篇[博客](https://clickhouse.com/blog/graviton-boosts-clickhouse-cloud-performance)）。

![graviton.png](https://clickhouse.com/uploads/graviton_31b36ccb30.png)

## 推出 Enterprise 层

我们推出新的 Enterprise 层，服务要求最苛刻的客户与工作负载，聚焦行业特定的安全与合规特性、对底层硬件和升级的更强控制，以及高级灾备能力。

### 高级安全与合规

我们正在引入透明数据加密（Transparent Data Encryption，TDE），为对象存储中的数据再加一层保护。客户可以选择更换加密密钥，实现客户自管加密密钥（Customer Managed Encryption Keys，CMEK），获得额外控制权——这对隐私要求最高的组织是必需的。此外，我们支持云控制台的单点登录，以及行业特定的合规选项，先从 HIPAA 开始（PCI 也在计划中）。

### 高级升级控制

在发布通道特性之上，我们推出「定时升级」：用户可以为每个服务设定一周中的某一天和时间窗口来执行升级。我们很快还会上线「slow」发布通道，让用户推迟升级——走「slow」通道的服务会比常规发布晚两周升级，给用户更多时间规划和准备关键升级。

### 高级灾备

默认情况下，任何有两个及以上副本的服务都会跨多个可用区部署，从而能抵御可用区故障。我们正在增加把备份导出到客户自己云账号的能力，让客户可以独立执行自定义灾备策略。路线图上的下一项是跨区域备份，让客户在极端情况下（整个区域故障）能更快恢复。

### 高级硬件与区域配置

目前我们在 Dedicated 服务类型下提供自定义硬件配置。我们正把这一独立概念演进为 Enterprise 层的一个特性，叫「自定义硬件配置」。除了默认提供的 1:4 CPU:内存 通用型算力，我们先上线 `HighMem (1:8)` 与 `HighCPU (1:2)` 两种规格。

我们还把「访问不公开的私有区域」作为 Enterprise 层用户的额外权益。区域申请会通过支持渠道逐案评估。

### 支持服务的演进

最后，我们正在增强支持服务，更好地协助客户。例如在 Enterprise 层为 Severity-1 问题提供 **7×24、30 分钟响应**的 SLA。此外我们很高兴引入专属技术客户经理（Technical Account Manager，TAM）角色，为有需要的客户提供专属顾问式支持，覆盖设计最佳实践、方案架构、迁移，以及持续优化 ClickHouse 部署的指导。

## 下一步

除了上面介绍的 Enterprise 层，我们也在重构现有的 Development 与 Production 层，使其更贴合不断演进的客户群体使用产品的方式——**Basic** 层面向还在验证新想法和新项目的用户，**Scale** 层对应处理生产负载与规模化数据的用户。

想以新客户身份体验这些以及 ClickHouse Cloud 近期推出的其他能力，可以从[这里](https://console.clickhouse.cloud/signUp)开始 300 美元的免费试用。作为既有客户，你可以按产品内提示把现有部署迁移到新的某一层，有任何问题可参考[这份 FAQ](https://clickhouse.com/docs/en/cloud/manage/jan-2025-faq)。

## 总结

- **规模数据是背景板**：1000+ 客户、每天 55 亿次查询、3500 万亿条记录、100PB 数据，说明下面这些架构改动不是实验室里的优化，而是在这个体量上压出来的。
- **计算与计算分离是本次架构上的主线**：多个计算组共享同一份存储，读写、API、不同消费者各占一组，既能隔离又能按需定规格；配套的 MBB 让扩缩容和升级过程都不掉容量。
- **性能提升来自组合拳**：SharedMergeTree（元数据传播与写入速率）、本地缓存与预热（小查询与最新数据）、异步插入（免外部攒批）、新 analyzer（查询优化），合计 1.5–2 倍；换到 Graviton 再叠加约 25%。
- **分层重构的判据是「你要不要 SLA 与合规」**：Basic 基于单副本、面向试验；Scale 面向生产规模化负载；Enterprise 才有 TDE/CMEK、HIPAA、定时升级与 slow 通道、备份导出到自有云账号、自定义硬件规格和 30 分钟 S1 SLA。
- **注意能力边界**：跨区域备份还在路线图里；私有区域要逐案申请；单副本服务有规格上限，不适合要求高可用的工作负载。
- 一句话：这次改版的实质是把「一套通用云服务」拆成三条按运维成熟度定价的路径，架构上的分离能力是分层能成立的前提。

# ClickHouse 在 Google Cloud Next '26

> 原文标题：ClickHouse at Google Cloud Next '26
> 原文链接：https://clickhouse.com/blog/google-next-2026-recap
> 发布日期：2026-04-27
> 原文作者：ClickHouse

---

## 核心要点

- Google Cloud Next '26 上 ClickHouse 不只摆了展台、办了 house party，还发布了一整批产品与集成，并把与 Google Cloud 的合作关系往前推了一大步。
- ClickHouse Cloud 迁移到 Google Axion（C4A 实例族，基于 ARM Neoverse V2）：2026 年 3 月的基准里拿下 [ClickBench](https://benchmark.clickhouse.com/) 全系统排名 **第一**，查询快 **30–55%**，数据加载时间大约减半。
- 通过 `DataLakeCatalog` 引擎、`catalog_type='biglake'` 直接查询 Lakehouse Runtime Catalog 管理的 Iceberg 表：不搬数据、不复制、不用维护 ETL 管道。
- **BYOC（Bring Your Own Cloud）在 Google Cloud Marketplace 上正式 GA**，控制面由 ClickHouse 管、数据面留在客户自己的 GCP 账号，可以把已有的 GCP 承诺消费额度用在这里。
- GCS ClickPipes 上线 **unordered mode**：不再靠每 30 秒轮询桶来按字典序找下一个文件，改为监听 `OBJECT_FINALIZE` 的 Pub/Sub 通知，配合元数据存储保证 exactly-once。
- 路线图上还有五件事：Pub/Sub 到 ClickHouse 的 Dataflow 模板、Dataflow Job Builder 的 ClickHouse Sink、BigQuery CDC ClickPipes、原生 Pub/Sub ClickPipes、ClickPipes 的 Private Service Connect，以及 GCP 上的 Managed Postgres。

## 导读

这篇文章是 ClickHouse 在 Google Cloud Next '26 的发布汇总，主线很清楚：从「在 GCP 上能跑」变成「GCP 生态里的原生一员」。它把五件已经落地的事（Axion、Lakehouse 集成、BYOC GA、Antigravity 支持、GCS unordered mode）和五件在路上的事（Dataflow 双路径、BigQuery CDC、Pub/Sub ClickPipes、Private Service Connect、GCP 版 Managed Postgres）分两段列清楚。读完之后你能拿到一张完整的清单，知道哪些今天就能用、哪些该等，以及每一项在架构上到底解决了什么问题。

Google Cloud Next 是云厂商日历上最重要的几个时刻之一，今年 ClickHouse 在这里掀起了不小的水花。不止是展台、house party 和一些周边礼品，还有一波产品发布、集成，以及与 Google Cloud 不断加深的合作关系。

![ClickHouse 在 Google Cloud Next '26](https://clickhouse.com/uploads/image1_5f14217c2a.jpeg)

这篇文章汇总了我们最大的几项公告和配套发布，它们让 ClickHouse 成为 Google Cloud 生态里更原生的一部分。

## ClickHouse Cloud 跑在 Google Axion 上 {#clickhouse_cloud_on_google_axion}

Google Axion 是 Google 第一款自研 ARM 处理器，基于 ARM Neoverse V2 构建，通过 C4A 实例族提供。它代表 Google 在为云原生负载专门设计的自研芯片上的一次有分量的战略投入，相比同档 x86 产品具备更高的内存带宽和更好的每瓦性能。

ClickHouse 恰好与 Axion 特别合拍。ClickHouse 的设计目标就是把硬件压到极限，而 Axion 实例在这种压力下并不退缩。传统处理器在查询变重、变持续时会降速，Axion 则能全程保持性能一致。结果是提速正好叠加在你最需要的那类负载上。数字也印证了这一点：在 2026 年 3 月的基准测试里，跑在 Axion 上的 ClickHouse Cloud 拿下 [ClickBench](https://benchmark.clickhouse.com/) 全系统、全配置排名的第一。我们看到查询性能提升 30-55%，数据加载时间大约减半——从 64 秒降到 26 秒。

向 Axion 的迁移仍在进行，对既有客户是透明的。完整的技术拆解请看[专门写 Axion 的那篇博客](https://clickhouse.com/blog/google-axion)。

## 从 ClickHouse 直接查询 Google Cloud Lakehouse {#query_google_cloud_lakehouse_directly_from_clickhouse}

Google Next 上的第二项联合公告是我们的 Lakehouse Runtime Catalog 集成。Lakehouse Runtime Catalog 是 Google 为存放在 Google Cloud Storage 里的 Iceberg 表提供的统一元数据层。借助 ClickHouse 的新原生集成，你可以让 ClickHouse 直接指向由 Google Lakehouse Runtime Catalog 管理的 Iceberg 表，像查 ClickHouse 原生表一样查询它们。不搬数据、不复制、不需要维护 ETL 管道。

Google 正在持续投入把 GCS 做成开放数据平台，Iceberg、Dataplex 和 Lakehouse 是叠在它上面的几层。ClickHouse 对这套栈的原生支持意味着你可以让对的工具干对的活：目录管理与治理由 Lakehouse Runtime Catalog 负责，快速实时的分析查询由 ClickHouse 负责。

该集成使用 ClickHouse 的 `DataLakeCatalog` 引擎，配置 `catalog_type='biglake'`。你连上 Lakehouse Runtime Catalog，ClickHouse 会从目录中自动完成 schema 发现。

想了解这个集成的更多细节，请看我们的[专门博客](https://clickhouse.com/blog/google-lakehouse-runtime)。

## BYOC 登陆 Google Cloud Marketplace {#byoc_on_the_google_cloud_marketplace}

对于有特定数据驻留要求、合规约束，或强烈希望把计算留在自己 GCP 账号内的企业团队，Bring Your Own Cloud（BYOC）现已在 Google Cloud Marketplace 上正式可用。

BYOC 让你运行 ClickHouse 的托管服务，同时把数据和计算完全保留在自己的 GCP 账号里。ClickHouse 管理控制面，你拥有数据面。对许多有硬性数据驻留要求的企业客户或组织来说，这是首选的部署方式，而现在它可以从 Marketplace 获取——这意味着你可以把已有的 GCP 承诺消费额度用在 ClickHouse BYOC 上。

如果你的团队一直在评估 GCP 上的 ClickHouse Cloud，但把 BYOC 当作推进的前置条件，那就去 Marketplace 注册，并在我们的[专门博客](https://clickhouse.com/blog/byoc-gcp-ga)里了解这次发布的更多内容。

## ClickHouse 支持 Google Antigravity {#clickhouse_support_for_google_antigravity}

Google Antigravity 是 Google 的 AI 原生 IDE，现在通过它的 MCP server 支持 ClickHouse。这是 ClickHouse 对 [Agentic Data Stack](https://clickhouse.com/ai) 更广泛投入的一部分。

一旦通过 OAuth 连上，你就再也不必在自己的数据里自己找方向了。agent 会自动发现你的组织、服务、数据库和表。你可以对海量数据集提自然语言问题，并以 ClickHouse 的速度拿到答案。agent 把你的意图翻译成 ClickHouse SQL，执行它，并在同一个对话里返回结构化结果。

不止于聊天，Antigravity 还会生成基于 React 的交互式图表作为 Artifact，在 IDE 的集成浏览器里实时渲染。当你想深入看看图里的某个东西时，可以在上面拖一个框、留一条评论，agent 就会响应这份视觉上下文，重新查询 ClickHouse，并原地更新 Artifact。

这个集成让「在你的应用里嵌入一套可伸缩的实时分析方案」变得非常简单。我们很期待看到社区用这个 Antigravity 原生集成做出什么（以及怎么做）。完整走查请看[专门写 Antigravity 的博客](https://clickhouse.com/blog/google-antigravity)。

> 💡 **译注**：为什么「在 IDE 里查库」这件事值得单独发一篇公告？关键不在便利，而在上下文的位置。传统链路是「分析师在 BI 工具里发现问题 → 写工单 → 数据工程师在另一个客户端里复现 SQL → 截图回传」，每一次交接都丢掉一部分上下文（当时的筛选条件、看到的异常点、试过的假设）。Antigravity 的 Comments on Artifacts 把「你正在看的这张图上的这个尖峰」直接变成查询的输入，agent 拿着同一份视觉上下文接着查——省掉的不是打字时间，而是那条最容易失真的信息通道。这也是 ClickHouse 把它归到 Agentic Data Stack 而不是「又一个 IDE 插件」的原因。

## GCS ClickPipes 支持 unordered mode {#gcs_clickpipes_support_for_unordered_mode}

我们最近为在 Google Cloud Storage 上跑大规模数据管道的客户上线了 unordered mode 支持。

我们最初的 GCS ClickPipes 连接器要求文件按字典序到达。如果你做了一次回填、一次重试，或者有延迟到达的数据，其文件名排序早于已处理过的文件，那些文件会被静默跳过。对生产管道来说，这正是会影响数据质量的那类问题。

unordered mode 彻底消除了这个约束。ClickPipes 不再每 30 秒轮询桶、按顺序找下一个文件，而是监听来自 GCS 的 `OBJECT_FINALIZE` Pub/Sub 通知，任何新文件一落地就立刻处理，不管它的名字和顺序如何。通过一个跨系统跟踪处理状态的元数据存储，exactly-once 语义得到保证，所以你也不必担心重复。

关于 GCS unordered mode 的更多内容，请看我们的[专门博客](https://clickhouse.com/blog/clickpipes-gcs-unordered-mode)。

## 接下来还有什么 {#whats_coming_next}

我们才刚开始，与 Google Cloud 的合作只会更强。以下是今年晚些时候你可以期待的。

### Pub/Sub 到 ClickHouse 的 Dataflow 模板

对于已经在跑 Pub/Sub 管道的团队，我们正在敲定一个新的 Dataflow 模板，把 ClickHouse 作为托管流式目标接进来。它与 Google Cloud 团队合作构建，包含灵活的时间窗、双死信路由和可配置的写入调优，确保不会有数据被静默丢弃。这个应该很快可用，敬请关注。

### Dataflow Job Builder 的 ClickHouse Sink

我们正在为 Google 的 Dataflow Job Builder 增加官方 Beam YAML 支持和 ClickHouse sink。一旦可用，你就能在 Dataflow 控制台里可视化地组装管道，并把 ClickHouse 作为目标接到任何你已在用的源上。这包括 BigQuery、GCS、Pub/Sub、Spanner 这类 GCP 原生源，也包括 MySQL、Oracle、Iceberg 这类外部源。查看[受支持源的完整列表](https://beam.apache.org/releases/yamldoc/current/)。

### ClickPipes 的 BigQuery CDC

今年早些时候，我们公布了 [BigQuery ClickPipes 的 Private Preview](https://clickhouse.com/blog/bigquery-clickpipe-private-preview)。需求一直很高，我们打算继续在这个 ClickPipe 上投入，提供到 ClickHouse 的变更数据捕获（CDC）复制。这将是一个完全托管的 ClickPipes，以近实时的方式捕获 BigQuery 表的变更并落到 ClickHouse。我们已经为 Postgres、MySQL 和 MongoDB 提供的那套 CDC 体验，现在延伸到 Google 的旗舰数据仓库。

### Google Cloud Pub/Sub ClickPipes

除了 Dataflow 模板，我们还在 ClickPipes 里直接构建原生 Pub/Sub 连接器。Dataflow 模板和 ClickPipes 面向不同的使用者：Dataflow 让你对时间窗、转换和错误路由有更多控制，而 ClickPipes 连接器则为「想让从 Pub/Sub 摄入像其他 ClickPipes 一样简单」的团队提供更省心、完全托管的体验。

### Google Cloud 上 ClickPipes 的 Private Service Connect

我们的许多客户把整个生产负载跑在 GCP 上。对他们来说，Private Service Connect 一直是呼声很高的方案——用于在 GCP 上托管的数据源与 ClickPipes 之间建立安全、私有的连接。我们很高兴在做这个方案，也迫不及待想让它对我们共同的客户可用。

### GCP 上的 Managed Postgres

今年早些时候，我们围绕一个简单的想法在 private preview 中[发布了托管 Postgres 服务](https://clickhouse.com/blog/postgres-managed-by-clickhouse)：Postgres 和 ClickHouse 放在一起更好用。NVMe 支撑的 Postgres 处理事务，ClickHouse 处理分析，原生 CDC 复制让两者实时同步。我们很高兴分享：我们正在构建相关基础设施，以支持今年晚些时候扩展到 GCP。

## 结语 {#wrap_up}

除了产品公告，今年的 Google Cloud Next 也玩得很开心。和更广大的 Google 社区交流、与客户面对面、在我们的 [House Party with the Chainsmokers](https://clickhouse.com/houseparty/google-next) 上彻底放松，这些都棒极了。如果你在场，你懂的。如果你不在，我们等不及明年见你。

本周在展区里发生的对话，印证了我们一直在构建的方向。随着数据生态的演进，市场对「深度集成进 Google Cloud 生态的快速、开放分析」有真实的需求。

---

## 立即开始使用

想看看 ClickHouse 在你的数据上怎么跑？几分钟内就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-515-get-started-today-sign-up&utm_blogctaid=515)

---

## 总结

- **五件已落地的事可以按「今天能不能用」来分级**：Axion 迁移对客户透明、无需动作；Lakehouse 集成是 26.2 起的 beta；BYOC 已在 Marketplace GA；Antigravity 装上 MCP server 即可；GCS unordered mode 是对既有 ClickPipes 的行为改进。
- **unordered mode 修的是一个静默的数据质量问题**：「按字典序轮询」在回填、重试、延迟到达这三种场景下会悄悄跳过文件，而悄悄跳过比报错危险得多——你只会在下游发现行数少了一点。改成监听 `OBJECT_FINALIZE` 之后，「文件一落地就处理」才是正确的心智模型。
- **Lakehouse 集成的价值在于分工而不是替代**：目录管理与治理留在 Lakehouse Runtime Catalog，查询交给 ClickHouse；两者用 `DataLakeCatalog` + `catalog_type='biglake'` 连接，schema 自动发现，没有 ETL 要维护。
- **BYOC 的那句「可以用已有 GCP 承诺消费额度」是采购层面的关键**：它把「换数据库」从新增预算变成额度重新分配，这往往比技术指标更能推动一个企业客户签约。
- **路线图里最值得注意的是 Dataflow 与 Pub/Sub ClickPipes 的双路径**：同一批用户会被明确分开——要控制时间窗和错误路由的走 Dataflow，要「接了就能用」的走 ClickPipes；两件事都做，说明 ClickHouse 不打算让用户先学 Beam。
- **这篇是发布汇总，不是技术深入**：想落实具体细节，Axion 的迁移方法与测量、Lakehouse 的建库语句与 ADC 认证、Antigravity 的工作流，各自都有专门的博客可以对照阅读。

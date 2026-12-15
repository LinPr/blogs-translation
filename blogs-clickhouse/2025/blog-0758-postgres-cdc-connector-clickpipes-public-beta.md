# ClickPipes 的 Postgres CDC 连接器进入公开测试阶段

> 原文标题：Postgres CDC connector for ClickPipes is now in Public Beta
> 原文链接：https://clickhouse.com/blog/postgres-cdc-connector-clickpipes-public-beta
> 发布日期：2025-02-17
> 原文作者：Sai Srirampur

---

## 核心要点

- ClickPipes 的 Postgres CDC 连接器从私有预览转为**公开测试（Public Beta）**，客户在服务里点开 **Data Source**、选中 Postgres 卡片即可接入。
- 私有预览期间，客户已通过它把**多个 PB 级**数据从 Postgres 复制到 ClickHouse，并跑在生产负载上。
- 性能来自两侧的针对性优化：Postgres 侧**并行快照**让初始加载与回填快 **10 倍**，ClickHouse 侧通过**多副本并行写入**与**可配置 chunking** 控制内存。
- 企业级功能补齐：**用户可见告警**、**源端监控页**（复制槽增长曲线与 wait event）、**Open API**（私有测试中），并计划提供 Terraform 支持。
- 底层引擎 PeerDB 保持[开源](https://github.com/PeerDB-io/peerdb)，两个月内发了 **8 个 minor 与 3 个 major** 版本。
- 公开测试期间连接器**免费**，正式定价将在 GA 阶段公布。

## 导读

这篇公告回答一个问题：ClickHouse Cloud 里有没有官方的、托管的 Postgres 实时同步方案？答案是有了，而且已经过了私有预览的实战检验——多家客户把它跑在生产负载上、累计复制了 PB 级数据。文章的重点不在功能清单，而在「为了上生产还差什么」：告警、源端可观测性、批量管理接口，以及免费换口碑的定价策略。读完你能判断它是否适合你的场景，以及公开测试阶段有哪些能力还缺。

---

今天，我们很高兴宣布 [ClickPipes 中的 Postgres CDC 连接器进入公开测试阶段](https://clickhouse.com/cloud/clickpipes/postgres-cdc-connector)。借助它，客户只需点几下就能把自己的 Postgres 数据库复制到 ClickHouse Cloud。进入服务的 **Data Source** 标签页，选中 Postgres 卡片，跟随几个步骤即可完成 Postgres 数据库的接入。

![在 ClickHouse Cloud 服务中添加 Postgres CDC 数据源](https://clickhouse.com/uploads/Postgres_CDC_Add_Data_Source_e058704d02.gif)

在[与 PeerDB 联手](https://clickhouse.com/blog/clickhouse-welcomes-peerdb-adding-the-fastest-postgres-cdc-to-the-fastest-olap-database)之后——PeerDB 是领先的 Postgres CDC 公司——我们把它原生集成进 ClickHouse Cloud，并[发布](https://clickhouse.com/blog/postgres-cdc-connector-clickpipes-private-preview)了 ClickPipes 中 Postgres CDC 连接器的私有预览版。

私有预览期间的反响远超预期！许多客户测试了该服务、提供了宝贵的反馈、跑了生产负载，从 Postgres 复制到 ClickHouse 的数据量累计达到多个 PB。在进一步打磨体验之后，我们现在准备把 ClickHouse Cloud 里的原生 Postgres CDC 开放给所有人。

## 客户反馈

ClickPipes 的 Postgres CDC 连接器已经在多家组织中使用，包括 [Syntage](https://syntage.com/)、[Neon](https://neon.tech/)、[Blacksmith](https://www.blacksmith.sh/)、[Vapi](https://vapi.ai/)、[Adora](https://adora.so/)、[Daisychain](https://www.daisychain.app/)、[Unify](https://www.unifygtm.com/home-lp)、[Ottimate](https://ottimate.com/) 以及[更多](https://clickhouse.com/cloud/clickpipes/postgres-cdc-connector)。以下是部分参考客户留下的反馈：

_“使用 ClickPipes 的 Postgres CDC 连接器的体验非常好。我们无缝地把 30TB 的 Aurora 数据库迁到了 ClickHouse Cloud，并持续保持同步。考虑到过去一次惨痛的经历，我们本没指望有任何 ETL 工具能扛住我们的负载。但 ClickPipes 的可靠性和性能让我们大为惊喜。”_ —— [Matteus Pedroso](https://www.linkedin.com/in/matheuspedroso/)，[Syntage](https://syntage.com/) 联合创始人兼 CEO

_“ClickPipes for Postgres 让我们极其轻松地把 Postgres 中的账单数据与 ClickHouse 保持同步，以实现高效分析。CDC 的体验非常快，能在数秒内保证数据新鲜度，同时把对生产 Postgres 数据库的压力降到最低。这是把 Postgres 与 ClickHouse 无缝集成的一件无价之宝！”_ —— Mo Abedi，[Neon.tech](https://neon.tech/) 账单团队软件工程师

## 产品增强

[观看该连接器的演示视频](https://www.youtube.com/watch?v=fHuFSmafYUo)

### 为性能而建

Postgres CDC 连接器建立在扎实的基础之上，性能是首要考量。它为 Postgres 与 ClickHouse 专门打造，实现了许多原生优化。在 Postgres 侧，**并行快照**让初始加载与回填快 **10 倍**，使 TB 级迁移在数小时内完成；同时[持续冲刷复制槽](https://clickhouse.com/blog/enhancing-postgres-to-clickhouse-replication-using-peerdb#efficiently-flush-the-replication-slot)到中间阶段，保证数据在数秒内新鲜。在 ClickHouse 侧，通过多个副本并行写入以及[可配置的 chunking](https://clickhouse.com/blog/enhancing-postgres-to-clickhouse-replication-using-peerdb#better-memory-handling-on-clickhouse) 实现更好的内存管理，从而提升性能与可靠性。

在这些基础之上，过去几个月团队又加入了若干功能，以支撑企业级生产负载。以下是亮点。

### 用户可见告警

该功能为 ClickPipe 的失败或潜在问题提供告警。告警通过 ClickHouse Cloud 的 Notifications 中心以及邮件呈现。每条告警都会对问题类型分类——例如复制槽异常增长、物化视图在摄取过程中失败、或者存在连通性问题等——并给出自助缓解步骤，帮助你解决问题。

![配置 ClickPipe 告警通知的界面](https://clickhouse.com/uploads/Postgres_CDC_User_Notifications_cddc06fced.gif)

### 源端监控页

我们还新增了一个页面，让你可以在 CDC 过程中监控源端 Postgres 数据库。该页面提供关键洞察，包括活跃复制槽列表及其状态、复制槽随时间增长的图表，以及 Postgres 中相关的 wait event。这为复制进度提供了细致的可见性，帮助你识别瓶颈并优化性能。

![展示 Postgres 复制槽状态与延迟的界面。](https://clickhouse.com/uploads/Postgres_CDC_Source_Monitoring_852798cd65.png)

### Open API 支持

私有预览期间我们从客户那里收到的一个常见反馈是：当表可能有数百张时，通过 UI 创建和管理 pipe 会变得困难。为此我们加入了 Open API 支持，让你可以以编程方式创建和管理 pipe。目前 Open API 支持处于私有测试阶段。如果你想试用，请联系我们的团队 db-integrations-support@clickhouse.com。这项工作的下一步是为 Postgres CDC 的 ClickPipes 创建与管理增加 Terraform 支持。

### PeerDB 开源侧的增强

该连接器由 PeerDB 驱动——那是我们[开源](https://github.com/PeerDB-io/peerdb/)的 Postgres CDC 代码库。过去两个月里，我们做了若干改进让 PeerDB 具备企业级能力。这两个月共发布了 **8 个 minor 与 3 个 major** [版本](https://github.com/PeerDB-io/peerdb/releases)。值得注意的改进包括：

* [通过使用 ClickHouse 中的多个副本提升摄取性能。](https://github.com/PeerDB-io/peerdb/pull/2256)

* [消除了对复制槽的反复重连，在重负载下获得更好性能。](https://github.com/PeerDB-io/peerdb/pull/2371)

* [重构重试逻辑以过滤误报错误。](https://github.com/PeerDB-io/peerdb/pull/2122)

* 从 Postgres 异步拉取、向 ClickHouse 异步推送，以增强复制槽的冲刷逻辑。


## 定价

在公开测试期间，ClickPipes 的 Postgres CDC 连接器免费。我们计划在下一阶段，即正式可用（GA）时引入定价。确切价格尚未确定，但我们的目标是保持竞争力，以支撑大规模的实时分析场景。

## 结语

希望你喜欢这篇博客。我们的下一阶段是在功能就绪后让 ClickPipes 的 Postgres CDC 正式可用（GA）。在公开测试期间，如果你遇到问题、有疑问，或者想和产品团队聊聊，请通过 [db-integrations-support@clickhouse.com](mailto:db-integrations-support@clickhouse.com) 联系我们。

想试试 ClickHouse Cloud 中的原生 Postgres CDC 能力？看看这些有用的链接：

* [从 Postgres 向 ClickHouse 摄取数据（使用 CDC）](https://clickhouse.com/docs/en/integrations/clickpipes/postgres)

* [ClickPipes for Postgres 常见问题](https://clickhouse.com/docs/en/integrations/clickpipes/postgres/faq)

* [免费试用 ClickHouse Cloud](https://clickhouse.com/docs/en/cloud/get-started/cloud-quick-start)

> 💡 **译注**：为什么一个 CDC 连接器要专门强调「并行快照」和「冲刷复制槽」这两件事？因为逻辑复制里最痛的两个约束都来自复制槽这个单一对象：初始快照必须在一个一致快照上完成，槽位不前进则 Postgres 侧的 WAL 会无限堆积，先撑爆的是源库磁盘。并行快照解决的是「快照阶段太慢」，持续冲刷复制槽解决的是「快照和增量之间那段 WAL 不能一直压着」，两者配合才能做到 TB 级迁移不拖垮源库。README 里的公有云托管方案之所以能让客户直接跑生产，关键也在这里。

## 总结

- **这是一次阶段转换，不是新功能发布**：连接器自 2024 年随 PeerDB 收购而来，走了私有预览，现在进入公开测试；期间累积的数据量是 PB 级，说明它不是纸面能力。
- **适用边界很清晰**：Postgres 是记录系统、分析负载已经在拖慢它、且希望保持应用改动最小的团队。文档里同时给了 CDC 与 ClickPipes 其他数据源的组合路径。
- **性能数字要看口径**：10 倍加速来自并行快照对初始加载和回填的影响，秒级新鲜度来自复制槽的持续冲刷，两者针对的是不同阶段，不能混成一句话。
- **公开测试的短板在运维规模化**：批量建 pipe 只能靠 Open API（且仍是私有测试），Terraform 支持还在规划中；表多到上百张的团队要提前评估这一点。
- **免费只是阶段性的**：公开测试期不收费，GA 时会引入定价且价格未定，做成本模型时别把「免费」当长期假设。

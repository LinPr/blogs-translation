# ClickPipes 的 MySQL CDC 连接器进入公开 Beta

> 原文标题：MySQL CDC connector for ClickPipes is now in Public Beta
> 原文链接：https://clickhouse.com/blog/mysql-cdc-connector-clickpipes-beta
> 发布日期：2025-07-17
> 原文作者：Amogh Bharadwaj

---

## 核心要点

- ClickPipes 的 [MySQL CDC 连接器](https://clickhouse.com/cloud/clickpipes/mysql-cdc-connector)从 2025 年 4 月的 Private Preview 走到 **公开 Beta**：在服务里进入 Data Source 标签选 MySQL CDC，跟随向导几步即可把 MySQL 数据流式写入 ClickHouse Cloud。
- 增量阶段走 MySQL **binary log**，并保持**事务一致性**；会自动检测并传播**新增列**，让 ClickHouse 侧 schema 跟着源端演进。
- 首次全量（snapshot）支持**并行快照**：用你指定的源端列做逻辑分区并行读取。相比单线程，**4 线程约 3 倍**、**16 线程最高 8–10 倍**（配置充裕的机器上）。
- 连接器覆盖 **MySQL 5.7、8.0 与 MariaDB 变体**，并针对各版本在 binlog 格式、[GTID](https://clickhouse.com/docs/integrations/clickpipes/mysql/faq#how-is-replication-managed) 行为、schema 内省上的差异调整校验与复制逻辑。
- 新增**面向用户的告警**：源端连接失败、MySQL 与 ClickHouse 之间的数据类型不匹配、ClickHouse 侧摄取失败都会进 Cloud 通知中心并发邮件，附自我排查步骤。
- 底层是开源 CDC 引擎 **PeerDB**；公开 Beta 期间**免费用**，GA 前会公布计价方案。

## 导读

这是 ClickPipes MySQL CDC 连接器从私有预览转公开 Beta 的公告。文章回答的是「MySQL 里的数据怎么在不用外部 ETL 的前提下持续进 ClickHouse」，答案分两段：全量靠按源端列的并行快照（4 线程 3 倍、16 线程 8–10 倍），增量靠按事务读取 binlog 的 CDC。除了功能清单，它给了两家 Beta 客户的实测口径（BrainRocket 用它替掉 brokered 流式设施、NOCD 说延迟约一分钟），以及三条新增能力：用户可见告警、binlog checkpoint 在空闲期持续前进、PeerDB 侧的指标与根 CA/TLS 支持。想评估「是否值得从外部 ETL 迁到 ClickPipes」的读者，可以把这些数字当准入基线；同时要注意 Beta 阶段免费，GA 计价尚未公布。

---

我们很高兴开放 [ClickPipes 里 MySQL CDC 连接器的公开 Beta](https://clickhouse.com/cloud/clickpipes/mysql-cdc-connector)！只需几次点击，你就可以把 [MySQL](https://clickhouse.com/docs/integrations/clickpipes/mysql/source/generic) 数据直接流式写入 [ClickHouse Cloud](https://clickhouse.cloud/)。在你的服务里进入 Data Source 标签，选择 MySQL CDC，然后跟着引导式配置走完即可。

<iframe width="560" height="315" src="https://www.youtube.com/embed/LcClJOYpUnM?si=y4jaGen-Nl_VkP1Q" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

通往这次发布的旅程开始于今年早些时候。在二月份庆祝了 Postgres CDC 上线之后，我们把注意力转向 MySQL——与早期用户紧密合作来塑造产品体验。到 2025 年 4 月，我们已经有了一个跑在线上 Private Preview。

接下来的事情超出了我们的预期。客户很快接纳了这个连接器，把生产负载压上去，给出很尖锐的反馈，并从 MySQL 往 ClickHouse 同步了海量数据。这些一手输入在打磨产品时极其宝贵——现在，我们准备好把它分享给所有人了。

## 客户反馈

以下是我们一些参考客户的说法：

「以前我们的 CDC 流程依赖一套复杂的、基于 broker 的流式基础设施。这种做法不但资源开销大，还需要可观的运维投入。我们改用 ClickPipes 的 MySQL CDC 连接器之后，影响是颠覆性的。ClickPipes 让我们把数据管道现代化，降低了维护成本，并且可以把精力放在用分析交付价值上，而不是管基础设施。不用再管集群、broker 或自研连接器了——ClickPipes 开箱即用。」—— [BrainRocket](https://www.brainrocket.com/)

「ClickPipes 的 MySQL CDC 连接器是我们把数据流式写入 ClickHouse 的优秀工具。它提供可靠的实时复制，延迟大约一分钟。配置简单、成本可控，历史数据与持续同步都能平滑处理，还支持私有 VPC 网络以保证数据安全。ClickPipes 加上 ClickHouse Cloud，让我们在不需要承担复杂度的前提下拿到真正的实时分析。它就是能用！」—— [NOCD](https://www.treatmyocd.com/)

## 产品增强

<iframe width="560" height="315" src="https://www.youtube.com/embed/nHKuvUXXqEU?si=Hv-CI_Hnspsyl8uk" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

### 为性能而设计

MySQL CDC 连接器在设计时就把广泛兼容与性能放在核心位置。无论你跑的是 MySQL 5.7、8.0 还是 [MariaDB](https://clickhouse.com/docs/integrations/clickpipes/mysql/source/generic_maria) 变体，这个连接器都不止于基础兼容。它深入理解各版本的细节差异——binlog 格式的不同、[GTID](https://clickhouse.com/docs/integrations/clickpipes/mysql/faq#how-is-replication-managed) 行为的不同、schema 内省方式的不同——并据此调整自己的校验与复制逻辑。这让它能在底层行为可能相当不同的各种环境里，交付一致、可靠的复制。

#### 并行快照，让首次加载快得飞起

在首次加载阶段，我们能够通过你提供的一个源端列来对数据做分区，从而实现[性能优化](https://github.com/PeerDB-io/peerdb/pull/2909)：并行读取，加速大规模迁移。与单线程加载相比，我们看到在配置充裕的系统上，**4 个线程时同步时间快 3 倍，16 个线程时最高快 8–10 倍**。这种做法同时提升可靠性：把加载切成更小的块，遇到网络抖动这类可恢复错误时，只需要重试特定分段。它也提升了可观测性，让用户能更细粒度地跟踪进度。

> 💡 **译注**：并行快照之所以「快」不只是多线程搬数据，关键在于分区键把一张大表切成互不重叠、可独立重试的段。这带来两个副作用，也解释了为什么它同时提升可靠性和可观测性：失败时只需重放某个分区而不是整表重来；进度可以按分区而不是按行百分比报。代价是分区键必须**单调、分布均匀、且能被表扫描切分**——如果选了一个倾斜（skew）严重的列，最慢的那个分区会决定整体完成时间，8–10 倍加速根本拿不到。

#### 可靠且智能的变更数据捕获

ClickPipes 里的 MySQL CDC 连接器是为可靠性与易用性打造的。它在读取 binary log 时保持[事务一致性](https://github.com/PeerDB-io/peerdb/pull/2502)，确保复制进 ClickHouse 的数据是准确的。我们会[自动检测并传播新增列](https://github.com/PeerDB-io/peerdb/pull/2557)，所以当源端演进时你的 ClickHouse schema 会保持同步。数据类型支持面很宽——[包括向量类型](https://github.com/PeerDB-io/peerdb/pull/2648)——你可以顺畅复制现代、复杂的负载。即使在空闲期，我们也会[持续前进 binlog 的 checkpoint](https://github.com/PeerDB-io/peerdb/pull/3070)，因此从中断中恢复既快又省。

> 💡 **译注**：binlog checkpoint 在空闲期「持续前进」听上去像是无意义的心跳，其实是避免一类很难查的故障：如果管道长期没有新变更，checkpoint 会停在原地，而 MySQL 的 binlog 仍按 `binlog_expire_logs_seconds` 正常轮转删除。等你恢复业务、需要从旧位置续读时，那段 binlog 可能已经被 purge——此时唯一的出路是**整表重新同步**。让 checkpoint 跟着 binlog 的实际位置走，等于把「续读起点」一直贴着可用区间的前沿。

随着越来越多客户在生产环境里使用这个连接器，我们专注于扩展它的能力，以满足生产级系统的需要。以下是新增的部分：

### 面向用户的告警

这个[特性](https://github.com/PeerDB-io/peerdb/pull/2573)会把 MySQL 源端和 ClickHouse 目标端两侧的失败或潜在问题暴露出来，形成告警。通知会出现在 ClickHouse Cloud 的通知中心，同时通过邮件发送。目前我们针对这些问题生成告警：源端连接失败、MySQL 与 ClickHouse 之间的数据类型不匹配、以及 ClickHouse 侧的摄取失败。每条告警都带有有帮助的上下文，并在适用时给出自我缓解步骤，引导你走向解决。

<iframe width="560" height="315" src="https://www.youtube.com/embed/Uhe1_BMOAxg?si=icPS10OfUJm1pp3F" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

### PeerDB 开源侧的增强

在底层，这个连接器构建在 PeerDB 之上——那是我们的开源 CDC 引擎。过去几个月里，我们对 PeerDB 做了几项关键增强：

* 为 CDC 与首次加载[导出更细粒度的指标](https://github.com/PeerDB-io/peerdb/pull/2687)。
* 一套[完整的错误分类体系](https://github.com/PeerDB-io/peerdb/pull/2494)，用于捕获并暴露那些需要用户介入的错误。
* 通过[根 CA](https://github.com/PeerDB-io/peerdb/pull/2621) 与 TLS 主机名，对到源数据库的安全连接提供广泛支持。

## 计价

MySQL CDC 连接器在 ClickPipes 中于公开 Beta 期间**免费使用**。随着我们走向正式可用（GA），会推出反映我们所提供价值的计价方案——同时保持有竞争力的价格，让大规模实时分析依然可及。计价细节将在 GA 之前公布。

## 结语

感谢阅读！我们现在专注于下一个里程碑：把 ClickPipes 里的 MySQL CDC 带到正式可用。在此期间，我们很希望听到你的声音——不管是问题、反馈，还是只想和产品团队聊聊。欢迎发邮件到 [db-integrations-support@clickhouse.com](mailto:db-integrations-support@clickhouse.com)。

准备好在 ClickHouse Cloud 里用原生 MySQL CDC 上手了吗？下面这些资源可以帮你深入：

* [ClickPipes for MySQL 常见问题](https://clickhouse.com/docs/integrations/clickpipes/mysql/faq)
* [免费试用 ClickHouse Cloud](https://clickhouse.com/docs/getting-started/quick-start/cloud)

---

## 总结

- **能力面覆盖两段链路**：全量靠按源端列并行快照（4 线程约 3 倍、16 线程 8–10 倍），增量靠 binlog CDC 并保证事务一致性，加上自动传播新增列与向量类型支持。
- **兼容性靠「理解版本差异」而不是「声明支持」**：MySQL 5.7、8.0、MariaDB 在 binlog 格式、GTID 行为、schema 内省上各不相同，连接器按差异调整校验与复制逻辑，这才是在异构环境里拿到一致结果的前提。
- **可运维性是这个版本的重点**：用户可见告警覆盖源端连接、类型不匹配、目标端摄取失败三类；空闲期持续推进 binlog checkpoint，避免 binlog 被 purge 后被迫全量重同步。
- **并行快照的收益有前提**：分区键要单调、均匀、可切分；倾斜的分区会让最慢分块成为瓶颈，加速比拿不满。
- **应用边界**：这是公开 Beta，功能与行为仍可能调整；免费仅限 Beta 期，GA 前会公布计价，成本模型需要届时重新核算。
- **底层可自持**：由开源 PeerDB 驱动，除托管体验之外的复制引擎本身可审计、可自建，对在意 lock-in 的团队是可评估的路径。

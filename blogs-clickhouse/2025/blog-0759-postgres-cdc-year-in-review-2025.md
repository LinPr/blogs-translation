# ClickHouse 中的 Postgres CDC：一年回顾

> 原文标题：Postgres CDC in ClickHouse, A year in review
> 原文链接：https://clickhouse.com/blog/postgres-cdc-year-in-review-2025
> 发布日期：2025-12-03
> 原文作者：Sai Srirampur

---

## 核心要点

- PeerDB 于 2024 年 7 月被收购，**四个月**后就完全集成进 ClickHouse Cloud，成为 ClickPipes 中 Postgres CDC 连接器的引擎；如今月复制量超过 **200 TB**。
- 收购后的关键决策是让 PeerDB 保持**免费开源、且作为独立模块**存在，ClickPipes CDC 只是它在云上的托管实现——这个决定保住了迭代速度。
- 用户数从收购前的少数几家涨到 **400 多家**，规模增长近 **100 倍**；使用连接器最多的前 10 家客户半年内数据量平均增长 **超过 1000%**、新增 85 TB 以上。
- 关掉「重连复制槽」这条路是可靠性上最重要的一次修复：重连会让 Postgres 从 `restart_lsn` 重新读 WAL，长事务场景下延迟暴涨。
- 社区贡献的 CTID 分块策略把分区生成从 **7 小时以上降到 1 秒以内**，同一份并行度、零源库压力，出自 Cyera 的 Alon Zeltser。
- 公开的缺口有三块：数据建模开销（去重语义）、平台能力（OpenAPI/Terraform/多云/BYOC）、以及对 Postgres Logical Replication V2 的支持。

## 导读

这是一篇产品负责人写的复盘：一个开源项目被收购、四个月内变成云服务、一年内用户增长百倍，中间哪些决定是对的、哪些坑是踩出来的。文章没有停在成绩单上——它花了近一半篇幅讲「还缺什么」，包括数据建模仍然要几周、`ReplacingMergeTree` 的去重语义对 Postgres 用户仍是认知负担。读完你能看清 Postgres→ClickHouse 这条路现在能走到哪、哪一段还需要人工铺路。

---

距离我们发布 ClickHouse Cloud 中 Postgres CDC 连接器的[私有预览](https://clickhouse.com/blog/postgres-cdc-connector-clickpipes-private-preview)已经大约一年。它是 ClickPipes 的一部分，建立在 PeerDB 的集成之上——我们在 2024 年[收购](https://clickhouse.com/blog/clickhouse-acquires-peerdb-to-boost-real-time-analytics-with-postgres-cdc-integration)了 PeerDB。此后它经历了若干次迭代，走过了[公开测试](https://clickhouse.com/blog/postgres-cdc-connector-clickpipes-public-beta)，并在 5 月达到 [GA](https://clickhouse.com/blog/postgres-cdc-connector-clickpipes-ga)。我想回顾这段旅程：收购后集成一个产品的经验与教训、客户采用如何塑造了这个连接器、我最兴奋的功能、接下来要解决的缺口，以及一路上的关键收获。那我们开始吧。

## 目标

这个连接器的首要目标，是让客户能轻松集成两种开源数据库技术——Postgres 与 ClickHouse，它们各自为特定用例而专门打造。想法很简单：**给客户一条直截了当的路，把事务数据从 Postgres 同步到 ClickHouse**，并把分析负载无缝卸载到 ClickHouse。

## 源头 —— 收购 PeerDB

带着上述目标，ClickHouse 在 2024 年 7 月收购了 [PeerDB](https://github.com/PeerDB-io/peerdb)——一个为 Postgres CDC 专门打造、免费且开源的一流产品。仅仅四个月内，PeerDB 就被完整集成进 ClickHouse Cloud，成为 ClickPipes 中 Postgres CDC 连接器的引擎。

作为收购的一部分，我们做了一个重要决定：不仅让 PeerDB 保持免费开源，还要把它维护成一个独立的、模块化的组件来驱动 ClickPipes。换句话说，你可以把 PeerDB 理解为面向 ClickHouse 的免费开源数据库 CDC 引擎，而 ClickPipes CDC 则是 PeerDB 在 ClickHouse Cloud 中的托管服务实现。*事后看，这个决定对工程速度与管理都至关重要——它让每一块能独立演进又保持协调，同时确保对 ClickPipes 做的所有增强都回流到那个免费开源项目，惠及更广的社区。*

为了验证这个决定对速度的影响，我[拉了一份对比](https://velocity.clickhouse.com/#org=PeerDB-io%2Fpeerdb&metric=all_activity&range=12&grouping=auto&alexey=0&everyone=0&compare=1&compareOrg=debezium%2Fdebezium)，基于 PeerDB 与另一个广为人知的开源 CDC 工具 Debezium 过去一年的 GitHub 活跃度。

![PeerDB 与 Debezium 的 GitHub 活跃度对比](https://clickhouse.com/uploads/image2_0ebe57a89a.png)

### 收购后的客户增长

自收购 PeerDB 以来，从 Postgres 到 ClickHouse 的 CDC 增长了近 **100 倍**。收购前只有少数几家公司在跑 PeerDB，今天通过 ClickPipes 使用它的已超过 **400 家**，每月合计把超过 **200 TB** 的 Postgres 数据复制到 ClickHouse。这其中包括 AutoNation、Seemplicity、Ashby、Vapi、SpotOn 等大规模使用 ClickPipes 的公司。许多开源社区的自然用户也依赖 PeerDB 做 Postgres 到 ClickHouse 的复制，包括大型网络安全公司 **Cyera**、土耳其最大的零售商 [**LC Waikiki**](https://konferans.postgresql.org.tr/sites/default/files/slayts/PeerDB-PostgreSQL_ClickHouse%20-%202025.pdf)，以及另外几家大型企业。

*作为 PeerDB 的创始人，看着过去一年的这种增长，感觉既超现实又令人谦卑。很大程度上归结为两件事：a) Postgres 与 ClickHouse 之间那个真实存在的「合则更强」的故事，以及我们对它的信念；b) 我们的 ClickHouse 团队。经历一次收购、把一个产品集成到一个更大的平台里，我学到了很多——好的很多，难的部分也有 ;)。这部分我会另写一篇博客展开。*

## 使用场景

过去一年里，我们看到了两个重要场景浮现。第一个是**面向客户的实时分析**。许多客户最初用 Postgres 同时承担其实时应用的事务与分析两类用例。但随着业务规模扩大，Postgres 在分析上开始变慢。其中一些人评估了 Postgres 扩展，但很快意识到这些方案在性能和可扩展性上都不够——它们带有若干限制，包括 SQL 覆盖范围有限，无法匹配专用分析数据库的速度与规模（参考：[[1]](https://benchmark.clickhouse.com/#system=+lik|_i|_b|saB&type=-&machine=-ca2l|6t|g4e|6ax|ae-l|6ale|g-l|3al&cluster_size=-&opensource=-&tuned=+n&metric=combined&queries=-) 与 [[2]](https://clickhouse.com/blog/timescale-to-clickhouse-clickpipe-cdc#use-cases)）。

到那个节点，他们转向 ClickHouse——一个为快速高效分析而优化的补充型开源数据库。Postgres CDC 连接器让保持 Postgres 与 ClickHouse 同步变得简单，使团队能用对的工具做对的事：Postgres 管事务，ClickHouse 管分析。

一个有意思的观察是，团队撞上 Postgres 分析极限的时间比过去早得多，很大程度上源于 AI 驱动的负载——数据量与查询频率都在急剧上升。*我的推测是：Postgres 部署长到 TB 级以上所需的时间，已经从好几年缩短到仅仅几个月，而这个趋势只会加速。既然如此，从第一天就为规模与专业化做规划变得越来越重要。*

为验证这个推测，我拉了一张图，展示使用 Postgres CDC 连接器的前 10 家公司的数据增长。曲线是指数的——六个月内它们的数据量平均增长 **超过 1000%**，新增 **85 TB 以上**，而这些公司大多原生就是 AI 公司。

![使用 Postgres CDC 连接器的前 10 家客户的数据增长曲线](https://clickhouse.com/uploads/image3_0aeadd8f60.png)

第二个主要场景是**数据仓库**。我们也看到客户用这个连接器把 Postgres 数据汇聚到 ClickHouse，常常同时结合其他关键数据源——其中一些已经在 ClickPipes 中被[原生支持](https://clickhouse.com/docs/integrations/clickpipes#supported-data-sources)。之后他们用 ClickHouse 支撑面向数据分析师、数据科学家及其他内部干系人的关键内部 BI 与分析需求。

## 我最喜欢的五个功能

既然已经讲完了目标、源头和客户采用，我们来细看功能与缺口。我想重点讲过去一年加到 Postgres CDC 连接器上、我个人最喜欢的五个功能与增强。这并非贬低其他功能的重要性，只是在我看来，这几个影响最大，或者最勾起我的好奇心。

### 避免重连复制连接【可靠性】

这是较早的一个功能，但很重要。在用逻辑复制构建原生 Postgres CDC 时，我们意识到对某些最大客户而言，重连复制连接代价极其高昂——有时要花上几分钟甚至几小时，数据读取才能恢复。我们发现，在重连时 Postgres 会从复制槽 WAL 的 **restart_lsn**——实际上就是起始位置——开始读，而不是从最后处理到的位置继续。对于长时间运行、体量大或交错执行的事务型负载，这意味着不必要地重读大量 WAL，严重拖累复制延迟。

为了解决它，我们做了一项关键的基础设施改动，确保复制连接永远不会被释放，从而避免这些昂贵的重启周期。这大幅减少了最大客户的问题——复制槽的消耗速度回到正常，复制延迟始终在控。

下面这张复制延迟图展示了避免重连前后、长事务期间复制延迟的下降。此前提交延迟偶尔尖峰的那几个场景，现在会陡峭回落。

之前：

![避免重连前的复制延迟](https://clickhouse.com/uploads/image1_9268d0886e.png)

之后：

![避免重连后的复制延迟](https://clickhouse.com/uploads/image4_e57c790300.png)


### 创建前先校验 ClickPipes【易用性】

Postgres CDC 到 ClickPipes 涉及数百个边界情况，用户可能踩进各式各样的坑。过去一年我们大力投入**产品内校验**，在复制管道启动*之前*就把大部分问题暴露出来。这显著改善了体验——客户能提前解决问题，而不用等 pipe 失败。

这些增强包含 **50 多项预检**，例如校验 Postgres 复制是否配置正确、确认表有主键或 replica identity、确认 CDC 角色权限正确、检测 ClickHouse 中是否有重名表、校验 Postgres 版本兼容性、确认 publication 存在、确认能否从 standby 读取等等。[这里](https://github.com/PeerDB-io/peerdb/blob/92cc1a02b1f47d284d8e44392c4c98167804fabf/flow/connectors/postgres/validate.go#L16)是我们校验逻辑的参考。

### 初始加载比以往更快【性能】【社区贡献】

这个产品一直以来的最大优势之一，就是能快速回填数据。我们经常在几小时内而非几周内把几十 TB 数据搬进 ClickHouse，这得益于*并行快照*——它把一张大表在逻辑上切成若干分区并并行处理。

但底下藏着一个架构缺陷：为了算出这些分区，系统要跑重量级的 `COUNT` 和窗口函数查询来生成大小均匀的分区。在多 TB 的表上，这些查询可能要跑几小时，还会给源库带来真实压力。某些情况下，生成分区比实际传输数据还慢。

我们最大的用户之一 [Cyera](https://www.cyera.com/) 做了一项重要贡献，解决了这个问题。他们不再依赖昂贵的分析查询，而是引入了一个简单的启发式方法：在 CTID 列上做基于块的切分。分区生成从 **7 小时以上降到 1 秒以内**。同样的并行度、零数据库压力、启动时间快了几个数量级。特别感谢 **Cyera** 的 [Alon Zeltser](https://github.com/alon-zeltser-cyera) 提出的[设计](https://github.com/PeerDB-io/peerdb/pull/3624)和[最初的 POC](https://github.com/alon-zeltser-cyera/peerdb/commit/a21ee1b4181472070659c706415aa97aeefcd5c9)。

### 分桶的用户可见告警【易用性、可靠性】

这个必须上榜。*我们 Postgres CDC 团队拥抱了「[做那些不可规模化的事](https://paulgraham.com/ds.html)」的心态，这很大程度上源自 PeerDB 的 Y Combinator 基因。我们几乎为每个用户动作和错误都建了内部告警，这样每位工程师都能看到客户究竟怎么用产品、问题出在哪里。在前 100 家客户的过程中，这招效果惊人，产品也突飞猛进。*

但过了那个点，告警量就失控了。值班负担飙升，客户体验开始受损。我们观察到大多数错误与用户相关（比如配置不正确、缺少设置），而且许多本可避免。为此我们引入了通过 Slack 和邮件的用户可见告警。我们把错误归入 **10 多个类别**，给客户清晰、可执行的提示：哪里错了、怎么修、如何升级处理。这些类别包括复制槽大小异常、源数据库不可达、下游物化视图（MV）不兼容等等。

结果是：值班负担下降了几个数量级，客户变得更有掌控感、也更了解产品，能以自助方式排查问题。下图展示了引入用户可见告警前后值班告警数量的下降。

![引入用户可见告警前后的值班告警量对比](https://clickhouse.com/uploads/image4_8fd4baf159.png)

我们贴近客户的信条始终不变。我们会定期审阅这些用户可见告警以指导产品改进，并且任何时候都至少与 10–20 家客户保持紧密沟通，了解他们的问题、收集更深的洞察。

### ClickPipe 可配置性【易用性】

随着我们在数百个客户场景中迭代产品，我们给 Postgres CDC ClickPipes 加了越来越多的可配置项，尽可能把控制权交给客户。这包括上百个选项，例如高级连通性（PrivateLink、SSH 隧道）、数据建模选择（排序键、表引擎、是否支持硬删除）、表级配置（在管道创建前后增删表）、切换连通方式等等。这些增强让整个 ClickPipes 体验更完整、更企业就绪。

> *对我来说一个关键收获是理解了数据搬运 / ETL 系统真正的复杂度。交付稳定、可靠、企业级的 CDC 体验，取决于成百上千个较小的能力与边界情况协同工作。要达到那种可靠性需要持续的迭代与打磨，而且我们仍有许多缺口要补，才能把系统带到下一个层级。*

### 特别提名

还有几个功能我想点一下——虽然没进前五——包括性能增强，比如通过 chunking 与并行副本加速向 ClickHouse 的摄取；易用性改进，比如为原生 Postgres CDC 指标提供 Prometheus/OTEL 端点（包含复制槽增长、提交延迟等）；以及可靠性改进，比如磁盘 spooling 与更好的 Go channel 管理带来的内存处理效率。

## 大缺口 —— 接下来做什么

既然过完了我最喜欢的功能和大量产品改进，我们来说说当前 Postgres CDC / 与 ClickHouse 集成体验里的缺口。我想挑几个在客户中普遍存在的大缺口，以及我们近期打算怎么解决。

### 数据建模仍然是负担

我们在客户中看到的最大缺口，是把分析负载从 PostgreSQL 迁到 ClickHouse 时涉及的数据建模开销。即便这些建模并不特别高级、也算不上深奥，它依然造成摩擦。小客户往往在迁移上花几周；更大、更复杂的部署可能要几个月。我们的目标是把它降到几天。

这些开销大多可以追溯到 ClickHouse 里几个核心的数据建模考量，其中最大的是数据去重。Postgres CDC 使用 `ReplacingMergeTree` 引擎，它把 UPDATE 复制为追加写入、并异步处理去重，以此加速摄取。这意味着客户必须显式处理去重——通常通过 `FINAL` 子句或更高级的模式。这虽然不算特别高级，但对 Postgres 用户来说认知负担是真实的：他们需要理解 `ReplacingMergeTree` 的行为，并相应调整应用查询。

我们正从多个角度缩小这个缺口。我们正在评估在 Postgres CDC 中支持轻量级 UPDATE，由 [ClickHouse 近期在低延迟 UPDATE 上的改进](https://clickhouse.com/blog/updates-in-clickhouse-3-benchmarks)支撑。我们也在积极跟进 `ReplacingMergeTree` 表上的唯一索引支持，以便基于主键/唯一键提供同步去重。

我们还在积极做的其他几项增强，目标是让数据建模尽可能顺滑：一个 Postgres 兼容层/扩展以减少查询迁移工作量；持续改进 JOIN 性能以更好支持关系型/规范化 schema——这一领域过去一年已有重大提升，对数以百计的现有 Postgres CDC 客户至关重要；改进物化视图的上手与可观测性；等等。

### 让平台成熟

有几个重要的平台级功能在客户对话中反复出现，包括对 OpenAPI 与 Terraform 的支持以实现基础设施即代码、把 ClickPipes Postgres CDC 扩展到 GCP 和 Azure 等更多云、BYOC 支持等等。我们在这些方面已有实质进展：OpenAPI 支持目前是 beta；Terraform 支持计划在下一季度；GCP 扩展的工作正在进行；至于 BYOC，我们通过 PeerDB Helm charts 提供了一个临时方案，最终它将支撑 ClickPipes DB BYOC。

我们计划在未来一年大力投入这些能力，确保客户获得真正企业级的 Postgres CDC 体验。

### 减少「脚枪」

过去一年我们看到客户踩进若干「脚枪」，其中许多源自问题本身的固有复杂度。例子包括 schema 变更只被部分支持（我们支持 ADD/DROP COLUMN，但不支持 CHANGE TYPE）、早期在加表时 nullability 变更不传播的 bug（已修复），以及像长时间的表添加无法中断这样的运维问题。

我们跟踪着每一个这样的脚枪，要么已经解决，要么正在积极修复。这是建立在去年数百项迭代改进之上的，我们也始终致力于持续打磨 Postgres CDC 体验。

我们强化了单元测试框架，已接近完整代码覆盖。我们还在评估一项新计划：给客户一个数据一致性视图，让他们完整看到 Postgres CDC 如何转换与复制自己的数据。

### 扩展 Postgres 逻辑复制

我们开始从几家最大的客户那里看到早期信号：随着吞吐与负载复杂度提升，他们需要对 Postgres 逻辑复制做更深的改进。我们认为能实质改善高级用例支持——尤其是涉及大事务或高度交错事务的场景——的一项能力，是在 Postgres CDC 中加入对 [Postgres Logical Replication V2](https://blog.peerdb.io/exploring-versions-of-the-postgres-logical-replication-protocol) 的支持。

逻辑复制 V2 允许在事务提交之前就从复制槽读取变更。这能大幅降低 WAL sender 进程的负载、显著提升吞吐、并改善复制槽的排空。我们计划在未来几个月投入这项能力，确保客户能持续无缝扩展。

我们还会研究在初始快照与重同步运行期间同时消费复制槽，让两个过程并行发生，从而实现更高效的复制槽冲刷。虽然初始快照通常很快，但高数据量负载的客户经常反馈说，在大规模回填期间复制槽会显著增长。

我们还计划加大对上游 Postgres 的贡献。例如去年我们解决了一个与从 standby 复制相关的复杂逻辑复制 bug——这个领域我们打算继续积极参与。

## 结语 —— 一些反思

过去一年里，构建并扩展 Postgres CDC 不断提醒我这个领域的深度有多具欺骗性。从外面看，CDC 似乎很直接——「读 WAL 就行了」——但真实负载暴露的是完全不同的现实：长事务、复制槽背压、schema 变更、网络怪癖，以及那些只有客户在半夜撞上时你才会发现的边界情况。

令人惊讶的不是技术复杂度本身，而是为了让系统感觉*乏味*——好的基础设施本该如此——所需要的大量迭代。可靠、隐形、快速。

过去这一年也印证了我们早期的猜想：Postgres 与 ClickHouse 是构建实时应用的天作之合，尤其在 AI 世界里数据量暴涨的当下。CDC 为这种配对打下了基础，但那只是第一步。长期目标是把这两个出色的数据库统一成单一技术栈里的组件，而不是两个分离的数据库。这意味着更坚实的复制层、少得多的数据建模开销、更顺滑的应用与查询迁移路径，以及更多。我们正朝这个方向走，明年这方面会有一些重要发布。

最后，以下是关于 Postgres CDC 与 ClickPipes 的一些参考链接。

* [ClickPipes 中的 Postgres CDC](https://clickhouse.com/docs/integrations/clickpipes/postgres)
* [PeerDB 免费开源仓库](https://github.com/PeerDB-io/peerdb)
* [ClickPipes 中的其他数据源，如 Kafka、S3](https://clickhouse.com/docs/integrations/clickpipes#supported-data-sources)

---

## 立即开始

把你的外部数据源无缝接入 ClickHouse Cloud——今天就来试试 ClickPipes！

[试用 ClickPipes](https://clickhouse.com/cloud/clickpipes?loc=blog-cta-20-get-started-today-try-out-clickpipes&utm_blogctaid=20)

---

> 💡 **译注**：为什么「避免重连复制连接」这一条比看起来重要得多？因为逻辑复制槽的位置有三套指针：`restart_lsn`（可回溯的最早位置）、`confirmed_flush_lsn`（客户端已确认的位置）和当前读取位置。断连重连时 Postgres 从 `restart_lsn` 重建解码上下文，而这个值只有等所有客户端都确认之后才能前进——所以一次重连会把长事务期间已经解码过的 WAL 全部重读一遍，期间槽位也无法排空，源库的 WAL 积压会同步放大。这也解释了后文为什么还要支持 Logical Replication V2：V2 允许在提交前读取变更，从根本上缓解「大事务卡住槽位」的问题，而不是靠不重连来绕开。

## 总结

- **架构决策比功能清单更能决定速度**：让 PeerDB 保持独立开源模块、ClickPipes 只做托管实现，换来的是社区贡献能直接回流——CTID 分块那个 7 小时到 1 秒的改进就来自客户 Cyera 而不是内部团队。
- **增长数字要连着口径看**：400+ 客户、月复制 200 TB、前 10 大客户半年平均增长 1000%——这批客户多为 AI 原生公司，说明这一增长主要由 AI 负载驱动，不是传统 BI 的平滑外推。
- **最值钱的修复往往在「别做某事」上**：不重连复制连接、不做重量级 COUNT 分区计算，两次收益都来自去掉一个昂贵动作，而不是加一个新特性。
- **告警要从内部转向用户**：把内部分桶告警改造成面向客户的可执行提示（10+ 类别），值班负担下降数量级，同时也完成了客户教育——这是早期 YC 式「做不可规模化的事」不得不退出历史舞台的典型节点。
- **数据建模是真正的门槛，不是复制**：复制本身已相当成熟，剩下的摩擦集中在 `ReplacingMergeTree` 的去重语义上（`FINAL` 或更高级模式），这也是官方给出「几周→几天」目标的唯一一块。
- **下一步不在 CDC 层而在语义层**：轻量级 UPDATE、唯一索引同步去重、Postgres 兼容层、Logical Replication V2，四条线都指向同一件事——让用户不必为「两个数据库」付认知税。

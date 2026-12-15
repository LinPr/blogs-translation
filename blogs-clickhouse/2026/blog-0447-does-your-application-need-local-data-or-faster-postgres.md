# 你的应用需要的是本地数据，还是更快的 Postgres？

> 原文标题：Does your application need local data or faster Postgres?
> 原文链接：https://clickhouse.com/blog/does-your-application-need-local-data-or-faster-postgres
> 发布日期：2026-11-03

---

## 核心要点

- 在给应用加本地副本之前，先问清「为什么慢」：托管 Postgres 普遍把数据放在网络存储上（如 RDS 用 EBS），每次缓存未命中都要跨网络取页。
- 一旦工作负载变成 I/O 受限，加 CPU 不再让数据库变快：读仍要取页，写仍产生 WAL，`VACUUM` 还要抢同一份 I/O 预算，并发一升尾部延迟就涨。
- 本地同步只解决读路径，写仍要回中心 Postgres，于是应用得自己维护乐观状态，并把「自己写入的提交版本」与「别处写入」对账。
- AI agent 让工作集无法预先界定：可选项只有「宽同步（传了可能永远不用的数据）」「渐进加载（同步回到读路径）」「按任务建子集（逐个管子集生命周期）」三种，fan-out 复用的前提被削弱。
- ClickHouse Managed Postgres 把 Postgres 跑在物理挂载的 NVMe 上，笔者的 PostgresBench 显示其查询延迟更低、吞吐高于网络存储方案；读多场景还能加 read replica 横向扩。
- 多可用区持久性靠数据库层复制而非复制磁盘：最多两个 standby，两个时同步复制（故障切换不丢已提交事务），一个时异步；两个同步 standby 下吞吐约为 RDS Multi-AZ 同配置的 4 倍。

## 导读

这篇是一次架构决策的反向推演：当应用变慢时，业界习惯性动作是在数据库前面加一层本地缓存或 sync 引擎，作者却要求先确认瓶颈究竟在不在数据库底下的存储上。文章把「本地同步副本」这条路径的完整代价摊开——子集声明、写路径分裂、乐观状态对账——再指出 AI agent 让工作集从「可预测」变成「移动目标」，fan-out 复用的经济性因此瓦解。结论是分层推进：能直连快的中心库就直连，读多就加 replica，分析负载真的压垮行存引擎时才卸载到 ClickHouse。读完你能拿到一套判断顺序，而不是一个新组件。

---

## 摘要

在给应用加本地副本让它变快之前，先问清它一开始为什么慢。

本地同步会引入复杂度，尤其当 agent 不断改变工作集时。一个跑在 NVMe 上、快而集中的 Postgres 提供了更简单的起点：直接查询，用 replica 扩展读。

应用需要快的读和写，否则就不可用。当主 Postgres 实例无法提供好的性能时，一种既有方案是把工作集的一部分同步到应用附近。读变成本地读，中心数据库的压力变小。这可能不错，但代价是多了一层要管的数据，而写仍然依赖中心 Postgres。

本文会探讨本地数据同步是怎么工作的、为什么 AI agent 让本地工作集更难预测，以及一个更快的中心 Postgres 实例是否从一开始就能简化架构。

## 从数据库瓶颈开始

许多托管 Postgres 服务把数据放在网络附加存储上。例如 [Amazon RDS for PostgreSQL](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/CHAP_Storage.html) 把数据存在通过网络访问的 EBS 卷上，每个卷都有自己的 IOPS 与吞吐上限。另一些服务如 Neon 走得更远，把计算与存储彻底分离。这些设计给你的是：即使计算节点丢失存储依然存活，以及弹性的容量配置——但每一次缓存未命中的读都必须跨网络。

一旦工作负载变成 I/O 受限，这一点就变得重要。此时增加计算并不会让数据库变快。读仍然要把页从存储取上来，写仍然产生 [WAL](https://www.postgresql.org/docs/current/wal-intro.html)，而 [VACUUM](https://www.postgresql.org/docs/current/routine-vacuuming.html) 这类后台工作会争抢同一份 I/O 预算。并发上升时，查询变慢、尾部延迟增长。

这就是为什么跑在托管 Postgres 上的应用经常随着用量增长而变慢，即便 CPU 和内存看起来都很宽裕。在你为了绕开这份延迟而增加一个本地数据层之前，先确认真正的瓶颈是不是数据库底下的那层存储。

{{< figure src="/images/posts/clickhouse/blog-0447-does-your-application-need-local-data-or-faster-postgres/01-compare.svg" caption="两条路的差别不在「快多少」而在「谁负责对账」：本地副本把读变快、把写路径与一致性责任留给应用；本地 NVMe 的 Postgres 让读写仍落在同一个权威源上，却把跨网络的存储访问消掉。" >}}

## 你需要第二份数据吗？

当主数据库变慢，通常的修法是在它前面加一层。多年来这一层是 Redis 或 Valkey 这样的缓存。近些年，sync 引擎把这个思路推得更远：它把应用需要的那部分数据保持一份同步副本，就放在应用内部。同步层订阅数据库的 [logical replication](https://www.postgresql.org/docs/current/logical-replication.html) 流，把变更过滤成一个被声明过的子集，并让这个子集在本地存储中物化。这个本地存储可以在内存里、在客户端的嵌入式数据库里，或者边缘节点上的缓存里。机制是一样的。

开发者需要预先声明子集：哪些表、哪些行（通常是对租户列或用户列的一个过滤条件）、哪些列。在多租户应用里，一个客户端的子集通常就是这个租户的行，别的一概没有。声明同一个子集的每个客户端都会收到同一串变更，所以当很多客户端想要同一份数据时，同步层的成本是被分摊的。

子集一旦就位，落在子集内的读就都是本地读。界面、表单和看板查询本地存储，那些读的链路上不再有往返 Postgres 的那一跳。落在子集之外的读仍然要去数据库，或者必须先扩宽子集。

*（原文此处为一张交互式示意图：选择子集 → 同步 → 本地读取。）*

应用换到的是它自己一部分数据的第二份副本，而这份副本有自己的生命周期。得有人决定什么该进子集、什么时候变、客户端保留多久、schema 变更时怎么办。对于离线工作或网络不可靠的应用，对于许多客户端读同一份稳定工作集的应用，这份代价是值得的。而当唯一的需求只是「在连通性良好的情况下从在线数据库快速读」时，它的必要性就不那么明显了。可预测的查询让子集容易声明，但仅凭这一点，并不意味着你需要一份本地副本。

## 大多数应用还需要写

同步层只处理读路径，所以应用必须另外维护一条写路径到中心 Postgres，通常走它自己的 API。一旦事务提交，变更会通过逻辑复制流回出来，穿过同步层，进入每一个「声明子集包含受影响行」的本地存储。于是，一次写入会在客户端产生两个彼此独立的事件：API 的响应，以及稍后提交后的变更出现在本地数据集里。

为了掩盖这个间隙，应用会保持乐观状态。变更在服务器确认之前就被立刻应用到本地视图。然后应用必须把这份临时状态与从同步流里到达的内容对账——流里既有它自己那次写入的已提交版本，也有其他客户端对同一批行的写入。当自己的写入出现在流里时，临时副本被丢弃。如果写入被拒绝，临时副本必须回滚，视图也要被纠正。

*（原文此处为另一张交互式示意图：写入 Postgres，并对同步出来的本地视图做对账。）*

Postgres 自始至终是权威源，也仍然是[并发写](https://www.postgresql.org/docs/current/transaction-iso.html)通过事务被排序的地方。直接从 Postgres 读已提交状态的应用免费得到这份排序：它从不需要等本地副本追上来，也从不持有同一行的两个版本。本地副本用「应用必须自己负责的对账问题」换取快的读。待同步的本地变更、异步到达的已提交数据、以及用户看到的视图，三者必须一致。

> 💡 **译注**：为什么「只加快读路径」会反过来制造一致性问题？因为读和写走了两条速度不同的通道：写一提交就返回，而镜像这次写入的那条复制流要过一会儿才回到本地。这中间的时间窗里，本地视图是「猜」的。猜对需要应用自己维护版本与顺序，猜错就需要回滚——而回滚的判定依据只能来自流里那条迟到的提交记录。也就是说，同步层并没有消除延迟，它只是把延迟从「用户等待」转成了「应用对账」。这就是文章反复强调「先确认瓶颈是不是存储」的原因：如果换成延迟极低的本地存储，这个时间窗根本不会出现，对账逻辑也就无需存在。

## Agent 让工作集更难预测

传统应用面对的是一个有边界的工作集，因为人是以可预测的模式在其中穿行的。商品页加载商品信息，账单页加载某个具体账户，搜索页查询给定的一组字段。AI agent 的行为不同：它可能加载一个商品、找出买过它的客户、再去找相似商品，这一切都取决于运行时提供的 prompt 与上下文。

范式确实变了。有了 agent，开发者无法总是预测应用的工作集，也无法准确界定它的边界。声明式子集仍然可行，但工作集的边界必须足够宽，才能覆盖 agent 可能的查询路径。按需加载与渐进加载可以避免一开始就同步整个子集，但尚未物化的数据在可本地查询之前，仍然需要一次远程请求。

这带来几个取舍：

- 宽范围同步，传输 agent 可能永远不会用到的数据。
- 渐进加载，于是同步又回到了读路径上。
- 按任务创建子集，并逐个管理它们的生命周期。

一个同步层的 fan-out 效率，在「很多消费者复用同一个子集」时最高。而当 agent 需要的是各不相同、还在变化的数据子集时，本地副本之间的复用变少，摊薄同步成本的机会也就变少。问题于是变成：如果数据集是移动目标、还在持续增长、并且不断要求把新数据同步到本地，这套架构还适用吗？

## 如果 Postgres 本来就够快呢？

[ClickHouse Managed Postgres](https://clickhouse.com/blog/postgres-managed-by-clickhouse-beta) 让 Postgres 跑在物理挂载于数据库计算节点上的 [NVMe 存储](https://clickhouse.com/blog/postgres-on-nvme) 上。与网络附加存储相比，这降低了磁盘延迟，并为读、写、WAL 活动与维护工作提供了明显更多的 IOPS。结果是[比网络附加的 Postgres 方案更低的查询延迟与更高的查询吞吐](https://postgresbench.clickhouse.com/)。

对于一个连通性良好的应用，如果查询一个中心 Postgres 实例已经满足时延与吞吐的要求，那么维护一份同步的本地数据集，带来的复杂度可能超过它带来的性能改善。

这对服务端 agent 同样成立。它们通常跑在后端服务附近，本来就要靠网络访问推理服务或其他工具。它们也可能只为某一个任务而存在，因此很难把一份本地数据集复用够多次，来证明同步它是合理的。当 agent 的工作集一直在动，直接查询一个快的权威数据库可能更简单：

- 通过既有 API 查询任何有权限访问的运维数据
- 对同一个权威系统读写
- 在需要即时一致性时读中心实例
- 避免同步 agent 可能永远不会查询的数据

架构就变成：

*（原文此处为第三张交互式示意图：应用与 agent 查询跑在本地 NVMe 上的 ClickHouse Managed Postgres。）*

ClickHouse Managed Postgres [支持 read replica](https://clickhouse.com/docs/products/managed-postgres/read-replicas)，让读多的 agent 负载可以横向扩展，而不必为每个 agent 建一份本地数据集。

NVMe 并不能解决低效查询。连接池、查询优化、并发控制仍然重要。更快的存储提升了中心数据库的容量，但并没有消除它所有的限制。从架构角度看，好处在于：在不得不做又一层应用级数据副本之前，更多工作可以留在常规的 Postgres 路径上完成。

## 如果你需要多可用区持久性呢？

有一份副本是数据库确实需要的，而且它不是应用层的副本。本地 NVMe 之所以快，是因为它紧挨着计算节点，这也意味着它自身无法在计算节点丢失时存活。ClickHouse Managed Postgres 用 Postgres 一贯的方式来处理：在数据库层做复制，而不是复制磁盘。

一个服务可以运行[最多两个 standby](https://clickhouse.com/docs/products/managed-postgres/high-availability)，分布在不同可用区。有两个 standby 时，复制是同步的：主库在确认一次写入之前，至少要等到一个 standby 确认，所以故障切换不会丢已提交事务。只有一个 standby 时，复制是异步的，用一小段最近事务的窗口换更低的写延迟。两种情况下，故障切换都会自动提升一个 standby。与 standby 无关地，WAL 会被持续归档到对象存储，基础备份支持按时间点恢复。

[PostgresBench 的 HA 那一轮](https://clickhouse.com/blog/postgresbench-ha)测过这些保证的代价。在两个同步 standby 下，ClickHouse Managed Postgres 的吞吐约为一个以同样双 standby quorum 配置运行的 Amazon RDS Multi-AZ 集群的 4 倍，所以持久性并没有把上一节争取到的性能还回去。

对本文要问的那个问题来说，重点在于这些副本住在哪里。它们在数据库底下，由服务管理，应用从来看不到它们，也从不需要对它们做对账。

---

## 从 ClickHouse Managed Postgres 开始

看看你的工作负载在本地 NVMe 上的表现。注册 ClickHouse Cloud，并开通你的第一个托管 Postgres 服务。

[注册](https://console.clickhouse.cloud/signup?intent=PG&loc=blog-cta-2841-start-with-clickhouse-managed-postgres-sign-up&utm_blogctaid=2841)

---

## 把分析能力扩展到 Postgres 之外

随着数据集变大、更多 agent 访问它，工作负载会包含更多历史扫描、聚合，以及涉及大数据的对比。尽管系统有快的 NVMe 存储，Postgres 仍然是行式的事务型数据库，那些查询由 ClickHouse 来满足会更好。

ClickHouse Managed Postgres 把两个引擎合并成一个数据层。[WalShadow](https://clickhouse.com/docs/products/managed-postgres/sync-to-clickhouse/walshadow) 通过物理 WAL 把指定的 Postgres 表直接复制进 ClickHouse。该能力目前处于 private preview，提交到可见的延迟约为 [200 ms，如 ClickHouse 的 benchmark 所示](https://clickhouse.com/blog/introducing-walshadow)。复制过程仍是异步的。

[pg_clickhouse 扩展](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/introduction)让通过 Postgres 访问 ClickHouse 表成为可能，并把受支持的分析查询下推到 ClickHouse。应用和 agent 可以保持到 Postgres 的连接，同时为事务型工作和分析用途使用不同的引擎。要让它工作，必须配置好 foreign table，并且必须支持下推；它并不提供对每条查询的自动路由。

*（原文此处为第四张交互式示意图：用 pg_clickhouse 与 WalShadow 分担事务型与分析型查询。）*

这里仍然有复制，但分析副本在数据层承担了共享负载——把大范围扫描与聚合交给列式引擎。分析容量可以自行扩增，而不需要把那些数据集分发到每个 agent 的运行时里。

## 从最简单的架构开始

当应用需要离线访问、网络受限，或反复读取一份可预测的工作集时，本地同步是一个很好的方案。对于普通应用，第一步是测量中心数据库能否满足所需的时延与吞吐，然后再决定是否引入数据的又一份副本。

AI agent 让这个决定更重要：它们的查询可能随每个任务变化，使本地数据集更难定义。ClickHouse Managed Postgres 为服务这些不断演变的需求提供了基础：把运维读写留在 Postgres，在新鲜度要求允许的地方加 read replica。当应用用量超出 Postgres 的能力时，把分析负载卸载到 ClickHouse。

从 ClickHouse Managed Postgres 简单地开始，用 ClickHouse 成长。

## 总结

- **先量瓶颈，再加组件**：托管 Postgres 的慢常常来自网络附加存储的 IOPS/吞吐上限；I/O 受限时加 CPU 无效，因为读、写、`VACUUM` 共享同一份 I/O 预算。
- **本地同步只买到了读路径**：写仍要回中心库，应用必须自己维护乐观状态、处理「提交变更迟到」的时间窗，并保证待同步变更、已提交数据与用户视图三者一致。
- **fan-out 复用是同步层的经济前提**：多客户端共享同一稳定子集时成本可摊薄；agent 逐个任务换工作集时复用率下降，「宽同步 / 渐进加载 / 按任务建子集」三种方案各有代价，没有一个白拿。
- **换存储比加副本简单**：本地 NVMe 让读写仍落在同一个权威源上，同时消掉跨网络取页；读多场景用 read replica 横向扩，不需要为每个 agent 建一份数据集。
- **持久性不该由应用承担**：多 AZ 靠数据库层复制，两个同步 standby 下故障切换不丢已提交事务，PostgresBench 测得约为 RDS Multi-AZ 同配置的 4 倍吞吐。
- **分层推进**：事务留在 Postgres；分析负载真的超出时用 WalShadow（提交到可见约 200 ms，仍是异步复制）与 `pg_clickhouse`（需配 foreign table 且支持下推，不做自动路由）卸载到 ClickHouse。先简单，再变强。

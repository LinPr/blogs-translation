# PostgresBench：高可用对托管 Postgres 性能的影响有多大

> 原文标题：PostgresBench: Measuring the impact of High Availability on Managed Postgres performance
> 原文链接：https://clickhouse.com/blog/postgresbench-ha
> 发布日期：2026-07-21

---

## 核心要点

- PostgresBench 新增高可用（HA）配置基准，把「高可用」定义为「主节点故障后 2 分钟内恢复 + 零数据丢失」，在每个厂商自己的 HA 配置上做对等比较。
- 同为共享存储架构，ClickHouse Managed Postgres 双同步备库（quorum）在 16 vCPU / 64 GB / 500 GB 场景下跑到 **20,720 TPS**，比 AWS RDS Multi-AZ 双同步副本快约 **4 倍**，p99 延迟低约 **7 倍**（33.49 ms vs 816.63 ms）。
- 共享存储阵营里，ClickHouse Managed Postgres 相对 Aurora 有 **2 倍以上**、相对 Neon 有 **3 倍以上**的吞吐与延迟优势（同为匹配的主节点算力配置）。
- 高可用不是免费的：ClickHouse Managed Postgres 从单节点到 1 异步备库，TPS 降到 **94%**、p99 升到 **183%**；到 2 同步备库（quorum），TPS 降到 **79%**、p99 升到 **254%**。
- Aurora 和 Neon 的「HA」结果基本等于它们的单节点部署（9,520 vs 9,238 TPS），因为共享存储靠多副本写 WAL 而不是靠流复制备库。
- 数据在 PostgresBench 上公开可复现：最大实例（16 vCPU / 64 GB RAM）、最大数据集（500 GB），每个测试跑 10 分钟。

## 导读

几个月前我们发布 PostgresBench 时，收到最多的一条反馈是「为什么没有测高可用配置」。这篇文章补上了这块：在同样几家托管 Postgres 服务上，各自用最接近对等的 HA 配置跑一遍，看为了拿到同等可用性与持久性要付出多少性能代价。结论是架构分野比厂商差异更明显——共享存储（Aurora、Neon）的 HA 几乎不带来额外开销，但绝对值落后；共享无所有（ClickHouse Managed Postgres、RDS、Crunchy Bridge）靠备库复制，代价真实存在但换来了更高的绝对吞吐。需要说明的是，这不是一次完整的高可用横向评比，只测「达到可比可用性水平的性能成本」。

---

几个月前，[我们发布了 PostgresBench](https://clickhouse.com/blog/postgresbench)，这是一个开源基准测试，用[透明、可复现的方法](https://github.com/ClickHouse/PostgresBench/)比较各家托管 Postgres 的性能。它在 [Postgres 社区](https://news.ycombinator.com/item?id=48611942)反响不错，而我们收到最多的一条反馈是：为什么没有对任何高可用配置做基准测试。今天我们补上了这一点，并分享同样这几家厂商在 HA 配置下的结果。

有一点需要澄清：这不是一次覆盖各家厂商的完整高可用对比。它只衡量一件事——在各种托管 Postgres 服务上达到可比水平的可用性与数据持久性，性能代价是多少。

![postgresbench-ha-screenshot.png](https://clickhouse.com/uploads/postgresbench_ha_screenshot_3bcf16f181.png)

---

## 立即上手 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1353-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=1353)

---

## 各家 Postgres 服务的 HA 配置

托管 Postgres 服务通常用两种不同的架构来提供高可用。

**共享无所有（shared-nothing）**服务（ClickHouse Managed Postgres、AWS RDS、Crunchy Bridge）为每个客户实例提供隔离的计算与单租户存储部署，并依赖 PostgreSQL 原生复制：一个或多个物理流复制备库（physical streaming standby），主节点不可用时自动故障转移。

**共享存储（shared-storage）**服务（AWS Aurora 与 Neon，两者都是 Postgres 的分支）把计算与存储分开，靠「在提交路径上把 WAL 的多份副本写入一个已复制的存储层」来获得持久性，并在计算节点故障时替换节点，而不依赖传统的流复制备库。

{{< figure src="/images/posts/clickhouse/blog-0774-postgresbench-ha/01-compare.svg" caption="两种 HA 架构：共享无所有把持久性压在复制协议上，零数据丢失要 3 实例同步 quorum；共享存储在提交路径上就把 WAL 的多副本写进存储层，备库因此对持久性并非必需。" >}}

在本次对比里，我们把高可用定义为：系统宣称能在主节点故障后 **2 分钟内**恢复，并保证零数据丢失。我们为每个托管服务挑选了最接近对等的 HA 配置，尽量让比较公平。下面几节说明我们对每家厂商实际压测的配置。

我们尽量把所有厂商的主节点计算资源（CPU 与内存）对齐，以保证比较公平。对共享存储服务来说，这不是全貌：存储后端的硬件规格与冗余配置并未公开，而它们同样影响系统性能与可靠性。

### ClickHouse Managed Postgres

**ClickHouse Managed Postgres** 是一个基于本地 NVMe 的 Postgres 服务，针对高性能 OLTP 负载做了优化。由于本地 NVMe 存储在计算故障时是临时性的（ephemeral），该服务提供了[多种高可用（HA）配置](https://clickhouse.com/docs/cloud/managed-postgres/high-availability)，对应不同的持久性级别。

单备库配置使用异步复制，适合能容忍很小的恢复点目标（RPO）的负载，也就是可以接受丢失几毫秒的事务。双备库配置使用同步 quorum 复制，提供零数据丢失（RPO = 0）。由于所有持久性与高可用都来自 PostgreSQL 复制与 WAL 上传，而不是来自已复制的磁盘，今天要用跨 AZ 高可用做到零数据丢失，就需要这个 3 实例的 quorum；我们正在做一种不需要第 3 个实例的同等持久性保证。

这是一个有意的设计选择：把选择权与灵活性交给客户，让他们按负载的关键程度自行决定 HA 配置（0、1 或 2 个备库）。两种配置都为快速故障转移设计，热备库会尽量缩短主节点不可用时的恢复时间（RTO）。

### Crunchy Bridge

Crunchy Bridge（Snowflake Postgres）用单个物理流复制备库提供[高可用](https://docs.crunchybridge.com/concepts/high-availability)。默认情况下复制是异步的。我们没能配置成同步复制（调整 `synchronous_commit`），也没有找到能保证零 RPO 的选项。如果我们漏掉了某个受支持的配置或设置，请告诉我们，我们很乐意更新本文。

### AWS RDS Postgres

AWS RDS（以及 Crunchy Bridge）依赖已复制的托管磁盘实现 AZ 内持久性，并依赖热备的 PostgreSQL 实例实现高可用与跨 AZ 持久性。RDS 支持一个或两个备库，两种选项都始终同步复制，所以故障转移时不会丢数据。我们两种都测了：[Multi-AZ DB instance（一个备库）](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZSingleStandby.html)与 [Multi-AZ DB cluster（两个备库，quorum）](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/multi-az-db-clusters-concepts.html)。

### AWS Aurora Postgres

Aurora Postgres 是 AWS 维护的 Postgres 分支，它通过共享存储架构而不是 Postgres 原生流复制来提供高可用。数据被同步复制到跨多个可用区的多个存储节点上，读者实例与写者共享同一个存储卷。共享存储系统里的热备库对持久性并非必需，但仍有利于更快的故障转移或读流量横向扩展；AWS [建议](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Concepts.AuroraHighAvailability.html)至少部署一个 Aurora Replica（读者）来实现高可用。该副本让主实例不可用时能够自动故障转移并快速恢复。我们压测的是一个一写一读者的集群。

### Neon

Neon 同样是 Postgres 的分支，遵循存储与计算分离的架构。读吞吐依赖计算实例上的本地缓存与来自独立分布式系统（通常称作 "page servers"）的远程读的组合。Neon 在平台层面走得更远，做了多租户，包含 serverless 计算集群与连接网关；这些组件在带来灵活性与潜在成本节省的同时，也为业务关键负载引入了额外的取舍（[参考](https://clickhouse.com/blog/socialpruf#addressing-reliability-issues-and-network-costs-with-neon-postgres)）。

Neon 把它的[高可用（HA）](https://neon.com/docs/introduction/high-availability)定位于「不再需要备库节点」：故障转移时快速拉起一个新的计算节点，挂到已有存储上。公司把这包装成成本优势。考虑到 Neon 有[可用性与可靠性问题](https://clickhouse.com/blog/socialpruf#addressing-reliability-issues-and-network-costs-with-neon-postgres)的记录、影响了不少客户，「不需要备库节点」这个说法值得怀疑。不过就本次基准测试而言，我们按其文档描述的架构与定位来评估 Neon 的 HA。

## 基准测试结果

我们在多种数据库实例规格与数据集规模上对每种配置做了压测，所有结果都发布在 [PostgresBench](https://postgresbench.clickhouse.com/) 上。下面给出最大实例规格（16 vCPU、64 GB RAM）与最大数据集（500 GB）的结果，每个测试跑 10 分钟。我们报告平均每秒事务数（TPS）与 p99 事务延迟。

下表还为每家厂商加了一行 **Single node**，即第一轮 PostgresBench 已发布的单节点基线。表中 Aurora 与 Neon 的结果基本上就是它们的单节点部署。

| 厂商 | 配置 | 平均 TPS | TPS vs 自身单节点 | 平均延迟 | 平均延迟 vs 自身单节点 | p99 延迟 | p99 vs 自身单节点 |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| ClickHouse Managed Postgres | 单节点 | 26,328 | 100% | 9.70 ms | 100% | 13.20 ms | 100% |
| ClickHouse Managed Postgres | 1 备库，异步 | 24,667 | 94% | 10.37 ms | 107% | 24.17 ms | 183% |
| ClickHouse Managed Postgres | 2 备库，同步（quorum） | 20,720 | 79% | 12.34 ms | 127% | 33.49 ms | 254% |
| Crunchy Bridge | 单节点 | 11,113 | 100% | 23.00 ms | 100% | 41.68 ms | 100% |
| Crunchy Bridge | HA（1 备库，异步） | 11,135 | 100% | 23.00 ms | 100% | 41.89 ms | 101% |
| RDS by AWS | 单节点 | 4,399 | 100% | 58.14 ms | 100% | 130.15 ms | 100% |
| RDS by AWS | Multi-AZ instance（1 同步） | 4,461 | 101% | 57.35 ms | 99% | 221.69 ms | 170% |
| RDS by AWS | Multi-AZ cluster（2 同步，quorum） | 4,659 | 106% | 54.92 ms | 94% | 816.63 ms | 627% |
| AWS Aurora | 单节点 | 9,238 | 100% | 27.69 ms | 100% | 39.81 ms | 100% |
| AWS Aurora | HA（1 备库，异步） | 9,520 | 103% | 26.87 ms | 97% | 39.92 ms | 100% |
| Neon | 单节点 | 7,802 | 100% | 32.80 ms | 100% | 56.30 ms | 100% |

### 共享无所有架构

对依赖备库副本的厂商，在匹配的算力与可比的持久性级别下比较：

1. **RDS Postgres：** 在零 RPO + 快速故障转移（RTO 从秒级到分钟级）的配置下，ClickHouse Managed Postgres 用 2 个同步备库（quorum），相比 Amazon RDS Multi-AZ 的单副本与双副本版本，TPS 高约 **4 倍**、p50 延迟低约 **3 倍**、p99 延迟低约 **7 倍**。
2. **Crunchy Bridge：** 对比 Crunchy Bridge 最接近对等的 HA 配置（1 个异步备库，快速故障转移但 RPO 非零且较小），ClickHouse Managed Postgres（1 个异步备库）TPS 高约 **2.2 倍**、p50 延迟低约 **3.5 倍**、p99 延迟低约 **1.75 倍**，同时提供更强的持久性保证。

### 共享存储架构

对共享存储服务，在匹配的主节点算力规模下比较：

3. **Aurora Postgres：** 在配置相近的 PostgreSQL 主节点算力、1 个备库的情况下，ClickHouse Postgres 展现出 **2 倍以上**的吞吐与延迟优势。
4. **Neon：** 在配置相近的 PostgreSQL 主节点算力下，ClickHouse Postgres 展现出 **3 倍以上**的吞吐与延迟优势。

> 💡 **译注**：为什么共享存储服务的 HA 几乎不掉 TPS、而共享无所有服务掉得明显？因为两者的耐久性落点完全不同。Aurora/Neon 在**提交路径**上就把 WAL 写进多副本存储层，备库/读者只是读同一份存储，加不加它不影响写路径；而 ClickHouse Managed Postgres 的零数据丢失必须由同步 quorum 复制提供，每次提交都要等两个备库确认，于是网络往返与 p99 长尾直接进到写入延迟里——表里 2 同步备库 p99 从 13.20 ms 涨到 33.49 ms 就是这个代价。所以选配置时真正的问题不是「哪个 HA 更便宜」，而是「你的持久性由存储层还是由复制协议提供」。

## 结论

我们很高兴补上了 HA 支持。它更贴近生产就绪的托管 Postgres 部署，也能帮用户理解不同数据持久性实现的性能影响。

我们还没做完，对 PostgresBench 下一步有很多想法。计划投入的方向包括：接入更多托管 Postgres 厂商、让基准测试时长可配置、引入 TPC-C 与 TPROC-C 等额外负载，以及暴露更多配置项（包括 PostgreSQL 配置参数）。我们还计划分析各家托管 Postgres 的成本性能权衡，类似于我们为 ClickHouse 做的 [CostBench](https://clickhouse.com/blog/costbench-data-warehouse-cost-performance)。你们的反馈会帮助塑造接下来的方向，让我们把 PostgresBench 做成托管 Postgres 服务默认的、完全可复现的基准。

[PostgresBench](https://github.com/ClickHouse/PostgresBench/) 是开源的，在 GitHub 上可用。欢迎审阅方法、复现基准测试，并为更多厂商贡献支持。

---

## 立即上手 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1354-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=1354)

---

## 总结

- **HA 的代价取决于耐久性落在哪一层。** 共享存储（Aurora、Neon）靠多副本 WAL 提供持久性，加读者几乎不掉 TPS；共享无所有（ClickHouse Managed Postgres、RDS、Crunchy Bridge）靠同步复制，每次提交都要等备库确认，代价直接体现在 p99。
- **零数据丢失有明确价格。** ClickHouse Managed Postgres 单节点 26,328 TPS / p99 13.20 ms，1 异步备库降到 24,667 TPS / 24.17 ms，2 同步备库（quorum）降到 20,720 TPS / 33.49 ms——按负载关键程度选 0/1/2 备库，比一刀切更划算。
- **RDS Multi-AZ 的 p99 长尾是这次最刺眼的数据**：双同步副本配置下 p99 达 816.63 ms（自身单节点的 627%），是吞吐之外更该关注的指标。
- **共享存储阵营的短板在绝对值而非 HA 开销。** Aurora HA 9,520 TPS、Neon 只有单节点数据（7,802 TPS）；用匹配算力对比，ClickHouse Postgres 分别有 2 倍+ 与 3 倍+ 优势。
- **口径要看清：** 这不是完整的高可用评比，只测「达成可比可用性水平的性能成本」；共享存储后端的硬件与冗余配置未公开，比较存在盲区。
- **可复现性是这套基准的核心卖点**：代码开源在 GitHub，全部结果（含其他实例规格与数据集规模）公开在 PostgresBench 站点上。

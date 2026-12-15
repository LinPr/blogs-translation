# POSETTE 演讲复盘——不是 Postgres 慢，是你的存储慢

> 原文标题：POSETTE Talk Recap - Postgres Isn't Slow. Your Storage Is
> 原文链接：https://clickhouse.com/blog/posette-talk-recap-postgres-isnt-slow-your-storage-is
> 发布日期：2026-08-20

---

## 核心要点

- 在 33 亿行随机 UPDATE 的同一负载下，本地 NVMe 中位吞吐 **16,030 TPS**，baseline gp3 EBS（3,000 IOPS）为 **1,734 TPS**，相差 **9.24 倍**；中位事务延迟从 **36.9 ms** 降到 **4.0 ms**。
- 差距几乎全部来自等待存储：EBS 上页读取约 **19 ms**（NVMe 0.3 ms）、WAL `fsync` 约 **11 ms**（NVMe 1.5 ms）、锁与调度约 **5 ms**（NVMe 0.2 ms），而两边的 CPU 工作都约 **2 ms**。
- 运行中 `pg_stat_activity` 快照显示，EBS 的 64 个后端里有 **29 个**在等 `IO:DataFileRead`，NVMe 只有 **9 个**（约 45% vs 14%）。
- 同一采集窗口内 NVMe 主机累计 **2,253 CPU-秒**（约 9.4 核忙碌），EBS 主机只有 **251 CPU-秒**（约 1 核忙碌）——CPU 利用率低不是省了活，而是进程都阻塞在 I/O 上。
- NVMe 上 VACUUM 清掉 10 GB bloat 用 **366 秒**（EBS 964 秒），排空 10 GB 逻辑复制积压用 **139 秒**（EBS 238 秒）。
- 生产可用性靠三件事撑住：`ANY 1 (standby1, standby2)` 的 quorum 同步复制、独立对象存储上的基础备份 + WAL 归档、以及按实例类型的 NVMe 容量做容量规划。

## 导读

Postgres 到了几百 GB 到 TB 级、并且真有并发和吞吐之后，会冒出一组「看起来互不相关」的症状：写入变慢、P95 读延迟飘、autovacuum 追不上、checkpoint 造成周期抖动、逻辑复制积压。这场 POSETTE 2026 的演讲押注它们常常是同一个根因——存储带宽/IOPS/队列被打满，以至于客户端查询与后台维护互相排队。文章先用一个只改存储类型的对照基准把「37 ms 里到底花在哪」拆开，再回答 NVMe 的耐久性质疑，最后给出三条可落地的生产模式。读完你能拿到一组可直接对照的症状清单、一份延迟归因表，以及一套「本地 NVMe + 集群级持久性」的架构取舍。

---

在 [POSETTE 2026](https://posetteconf.com/2026/talks/postgres-isn-t-slow-your-storage-is/) 上，Sai Srirampur 做了题为「Postgres Isn't Slow. Your Storage Is.」的演讲，考察存储如何影响规模化 PostgreSQL 的性能。本文复盘那次基准测试、结果揭示了什么，以及在生产环境用本地 NVMe 跑 PostgreSQL 所提出的架构。你可以在下方链接的视频里观看完整演讲。

[在 YouTube 上观看这场演讲](https://www.youtube.com/watch?v=h7by8IKtJG0)

演讲从几个规模化跑 Postgres 的团队都会认得的症状开始：写入变慢、P95 读延迟变得不可预测、autovacuum 落后、checkpoint 与真实工作负载争抢资源，或者逻辑复制不断累积延迟。这些问题并不总是同一个原因，但它们可能有一个容易被忽略的共同原因：存储性能。

为了理解其中缘由，Sai 跑了一个基准测试，在同一份 33 亿行的 PostgreSQL 负载上对比 baseline gp3 EBS 与本地 NVMe。下面我们逐段走一遍实验设置、Sai 分析结果时的发现，最后给出在生产环境用本地 NVMe 跑 Postgres 所提出的模式。

## 五个规模化症状 {#five_scaling_symptoms}

一个 PostgreSQL 负载涨到几百 GB 或 TB 级、并且带着真实并发和吞吐运行时，通常会冒出五个常见问题。

1. **写入变慢。** 首先是那些 UPDATE 和 UPSERT 很重的摄取管道。原本几秒就完成的任务，随着底层数据量增长会拖成几分钟。

2. **读延迟不稳定。** 这个问题出现在这样一类负载上：大多数查询仍然很快，但少数查询变得慢得多。P95 延迟从毫秒级跳到秒级，仪表盘超时，而这种不均匀的变慢让根因更难定位。

3. **VACUUM 落后。** 第三个问题是：随着 UPDATE 与 UPSERT 吞吐上升，autovacuum 跟不上，表膨胀从几 GB 累积到几 TB。

4. **checkpoint 变慢。** checkpoint 也可能耗时更久，并与客户端工作负载争抢 I/O 和 CPU，把原本「无感」的操作变成一个反复出现的延迟尖峰。

5. **逻辑复制延迟。** 最后一个症状出现在 PostgreSQL 数据向 Kafka 或 ClickHouse 等系统流式传输时。WAL 解码可能很慢，而不断增长的 replication slot 会让问题雪上加霜。

## 这些症状与存储有何关系 {#how_do_these_symptoms_connect_to_storage}

当工作集超出 PostgreSQL 可用的内存和操作系统页缓存，更多数据读取就需要真实的物理 I/O。在较慢的存储上，这些读取更高的成本与排队会同时抬高平均延迟和尾延迟。

客户端查询与后台维护还共享同一份存储预算。堆表和索引写入、WAL 同步、checkpoint、VACUUM 以及逻辑解码的溢写，会争抢带宽、IOPS 和队列容量。

一旦存储触到这些上限中的任何一个，各种操作就开始互相拖慢。这就是为什么慢存储会成为若干看似无关的 PostgreSQL 问题的共同根因。

## 换成本地 NVMe 会改变什么 {#what_changes_with_local_nvme}

支持本地 NVMe 的理由不是它能消除 I/O，而是它能大幅降低 I/O 的成本。这个对比把网络附加存储上的毫秒级操作，与本地 NVMe 上可能在几十微秒内完成的操作放在一起看。缓存未命中、WAL 刷盘和维护类 I/O 依然存在，只是它们对整体系统的影响小得多。

## 基准测试：本地 NVMe 对比 EBS {#the_benchmark_local_nvme_vs_ebs}

为了更好地理解为什么会这样，Sai 设计了一个简单实验，在 EBS 与本地 NVMe 上运行的 PostgreSQL 上对比相近的负载。

### 实验设置

为了把存储隔离为唯一变量，基准测试用了八个完全相同的 PostgreSQL 集群：四个使用 instance-store NVMe，四个使用按 3,000 IOPS 配置的 baseline gp3 EBS。每个集群跑在 m6id.4xlarge 实例上，16 vCPU、64 GiB 内存、16 GiB `shared_buffers`。每种存储类型都用了多个实例，以抹平基准运行之间的波动。

实验使用了一个 482 GiB 的 `pgbench_accounts` 堆表，其中包含 33 亿行。随后每个集群都运行同一套高并发随机 UPDATE 负载，持续五分钟，64 个客户端、16 个工作线程：

```sql
\set aid random(1, 3300000000)
UPDATE pgbench_accounts SET abalance = abalance + 1 WHERE aid = :aid;
```

简言之，两组之间唯一的差别就是存储类型。

### 基准测试显示了什么

基准测试给出 NVMe 集群的中位吞吐为 16,030 TPS，而 EBS 为 1,734 TPS——本次测试中相差 9.24 倍。中位事务延迟从 36.9 ms 降到 4.0 ms。

换到其他操作上，NVMe 用 366 秒完成对 10 GB 膨胀的 VACUUM，EBS 则需要 964 秒；排空 10 GB 的逻辑复制积压用 139 秒，而 EBS 需要 238 秒。

有一点限定很重要：这些结果只适用于这个负载和这些存储配置。EBS 一侧用的是按 3,000 IOPS 配置的 baseline gp3，换一种 EBS 配置很可能得到不同的结果。

{{< figure src="/images/posts/clickhouse/blog-0752-posette-talk-recap-postgres-isnt-slow-your-storage-is/01-compare.svg" caption="同一份负载下 37 ms 事务延迟的去向：EBS 多出来的时间几乎全在等待存储（页读取、WAL fsync、锁与调度排队），CPU 工作两边都只有约 2 ms。" >}}

### 解释这个差距

看那 37 ms 的 EBS 事务延迟花在哪儿，就更容易理解吞吐差距的由来。

![EBS 与 NVMe 的延迟归因](https://clickhouse.com/uploads/postgres_ebs_vs_nvme_latency_clickhouse_style_1_1_b2c54fa1db.png)

在这次基准测试中，EBS 上页读取约占 19 ms，NVMe 上则是 0.3 ms。提交时的 WAL `fsync` 在 EBS 上又加上 11 ms，NVMe 上为 1.5 ms；而锁与调度开销约为 5 ms，对比 0.2 ms。CPU 工作本身大致相同——两边都约 2 ms。

换句话说，EBS 多出来的延迟大部分来自等待存储，而不是 PostgreSQL 做了更多 CPU 工作。

运行中取的一份 `pg_stat_activity` 快照从另一个角度展示了同样的模式。64 个后端中，EBS 上有 29 个在等 `IO:DataFileRead`，NVMe 上只有九个——约 45% 对 14%。这是某一时刻的快照而非整轮运行的平均值，但它说明了那一刻有多少 EBS 会话卡在读取上。

![NVMe 与 EBS 的 CPU 剖析 Top 20](https://clickhouse.com/uploads/postgres_nvme_vs_ebs_cpu_profile_top20_blog_1_4ae47e0f49.png)

CPU 剖析随后给出一个反直觉的观察。在约 240 秒的采集窗口内，NVMe 主机累计了 2,253 CPU-秒——约 9.4 个核忙碌——而 EBS 主机只累计 251 CPU-秒，约 1 个核忙碌。某些 PostgreSQL 函数在 EBS 上占比显得更高，但绝对 CPU 时间说明 EBS 上的进程花了多得多的时间离开 CPU 去等存储。

NVMe 主机让更多 CPU 容量忙于有产出的工作。这有助于解释高得多的吞吐：缓存未命中、WAL 刷盘和维护类 I/O 依然发生，但它们完成得更快，于是 PostgreSQL 阻塞在存储上的时间更少。

> 💡 **译注**：这里有个很容易读反的细节——EBS 那台机器「CPU 只用了一个核」，看起来像是负载很轻、资源富余，实际上恰恰相反。PostgreSQL 的后端进程在等 I/O 时是处于 off-CPU 的阻塞态，不消耗 CPU 时间，所以 CPU 利用率低反而是被存储拖住的证据。这也解释了为什么给这类负载加 vCPU 往往无效：瓶颈在队列而不是计算。判断方法是把 `pg_stat_activity` 里 `wait_event_type = 'IO'` 的会话数、以及 iostat 的 `aqu-sz`（平均队列深度）和 `await` 放在一起看；如果 CPU 空闲而 `await` 高、队列深，那多出来的钱应该花在存储上，而不是算力上。

## 耐久性的问题 {#the_durability_question}

讲完性能结果，演讲转向那个显然的反对意见：instance-store NVMe 与机器的生命周期绑定，因此本地数据会随节点一起消失。运维层面的问题是，PostgreSQL 能否把 NVMe 的低延迟与生产级的可用性和恢复能力结合起来。

简短的回答是可以，前提是持久性由集群层面提供，而不是依赖任何单个 Postgres 节点。

## 在生产环境运行基于 NVMe 的 Postgres {#running_nvmebacked_postgres_on_production}

在生产环境用本地 NVMe 跑 PostgreSQL，意味着要围绕「很快但与机器生命周期绑定」的存储来设计。丢一个节点就意味着丢掉它本地的那份数据；instance-store 卷无法通过 EBS API 做快照；可用容量取决于所选的实例类型。

演讲中提出的生产架构通过三项主要要求来应对：复制数据库使服务能在节点丢失后存活，把备份与恢复数据保存在各台机器之外，并按每种实例类型可用的 NVMe 做容量规划。把这些模式合起来，才有可能在生产环境放心运行基于 NVMe 的 PostgreSQL。

### 用两个 standby 做高可用

第一个模式是基于 quorum 的同步复制，配两个 standby 候选。用 `ANY 1 (standby1, standby2)` 这样的配置，事务只要等到任一 standby 持久确认了 WAL 就可以提交，而不必等两者中较慢的那个。把节点分散到不同可用区，可以抵御可用区级故障。

### 连续备份到对象存储以获得持久性

为了在数据库节点之外获得持久性，WAL-G 这类开源工具可以提供物理基础备份和持续的 WAL 归档。配合低延迟的 WAL 传输，这套架构可以把 RPO 做到秒级，并支持在保留窗口内做时间点恢复。

备份与 WAL 还应放在独立的故障域中；当恢复计划需要抵御整个区域级故障时，再保留另一份区域副本。

### 备份是恢复的地基

基础备份与归档 WAL 不只是应急机制：同一份恢复历史还能支撑时间点恢复、隔离分支、部署时调整规格、为只读副本播种，以及灾难恢复。

备份与复制解决的是不同问题。在演讲描述的架构里，standby 提供快速故障切换，而备份防护的是数据损坏、误操作和集群级故障；两条恢复路径都需要定期演练。

### 生产环境的实例

这个模式不只是理论，演讲引用了公开案例：Instacart [描述过](https://tech.instacart.com/how-instacart-built-a-modern-search-infrastructure-on-postgres-c528fa601d54)为延迟敏感的搜索负载在 NVMe 上跑 PostgreSQL，Datadog 也[讨论过](https://postgresql.us/events/pgconfus2025/sessions/session/2064/slides/204/)在需要时使用本地 NVMe 的 PostgreSQL 实例。反复出现的模式是：本地存储换性能、同步复制换可用性、独立存放的基础备份与 WAL 归档换恢复能力。

## 主要结论 {#the_main_takeaway}

演讲以一个排查建议收尾：当 PostgreSQL 看起来停止扩展时，把数据库和存储放在一起看。写入变慢、读延迟不可预测、vacuum 压力、破坏性的 checkpoint 以及复制延迟，都可能是存储层已经触到上限的信号。

底线比标题故意收得更窄：本地 NVMe 能大幅削减存储受限负载的 I/O 代价，但它带来的是另一套运维模型。演讲勾勒的架构用基于 quorum 的复制换可用性，用独立存放的基础备份加归档 WAL 换恢复能力。

---

## 立即开始使用 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你自己的数据上表现如何？几分钟内就能在 ClickHouse Cloud 上开始，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-1611-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=1611)

---

## 总结

- **症状清单本身就是诊断工具**：写入变慢、P95 飘、vacuum 落后、checkpoint 抖动、复制积压，只要同时出现两项以上，就应优先怀疑存储带宽/IOPS/队列，而不是逐个去调 Postgres 参数。
- **归因要看绝对 CPU 时间而不是利用率**：EBS 主机 CPU 只忙约 1 核、NVMe 忙约 9.4 核，差别不在工作量而在阻塞时间。CPU 空闲 + `await` 高 + 队列深，才是存储受限的特征。
- **本地 NVMe 消不掉 I/O，只压低它的代价**：从毫秒级到几十微秒级，缓存未命中、WAL 刷盘、维护 I/O 仍然发生，只是不再把其他操作排队堵死。
- **耐久性靠集群而非单机**：`ANY 1 (standby1, standby2)` 的 quorum 复制跨 AZ 解决可用性，WAL-G 的连续归档解决 RPO 与时间点恢复——NVMe 节点丢就丢了，那是设计中的预期事件。
- **备份与复制不能互相替代**：standby 防节点故障，备份防数据损坏与误操作；两条路径都要定期演练，因为没演练过的恢复路径不能算恢复能力。
- **适用范围要看清**：结论基于 baseline gp3（3,000 IOPS）这一具体配置，换 EBS 类型结果会变；对 I/O 不敏感的负载没有必要为此承担「本地存储与机器同生命周期」的运维复杂度。

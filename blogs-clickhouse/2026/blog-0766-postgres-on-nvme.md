# NVMe 上的 Postgres：性能，以及事务与分析负载的收敛

> 原文标题：Postgres on NVMe: performance and the convergence of transactions and analytics
> 原文链接：https://clickhouse.com/blog/postgres-on-nvme
> 发布日期：2026-09-21

---

## 核心要点

- 在 482 GiB 堆表、33 亿行的 `pgbench` 数据集上，同一套 `m6id.4xlarge` 只用本地 NVMe 与 gp3 EBS 两组做对比，**NVMe 吞吐是 EBS 的 9.2 倍**（TPS 中位数 16,030 vs 1,734），单条 UPDATE 延迟 **4.0 ms 对 36.9 ms**。
- EBS 的瓶颈不是「利用率低」，而是「阻塞」：运行中任一时刻每台主机 64 个 backend 里有 29 个（45%）停在 `IO:DataFileRead`，整体只有约 1 个核在干活；NVMe 主机则烧掉约 2,253 CPU 秒（≈9.4 核）。
- 本地 NVMe 的反对意见只有一条：它是**临时盘**，跟实例生命周期绑定、不可挂载转移、没有块存储快照模型。解法是把耐久性移到别处——跨 AZ 的 `synchronous_standby_names = 'ANY 1 (standby1, standby2)'` 法定人数复制，加 WAL-G 持续归档到 S3。
- 但更快的盘只是抬高上限，不改变形状：行存按 8 KB 页存整行，`sum(amount) GROUP BY country` 仍然要把所有列都读上来；列存只读被引用的列，才能把十亿行聚合的成本压下去。
- 落地的模式是「一套架构、两个引擎」：应用继续写 Postgres，CDC（PeerDB / ClickPipes）把变更送到 ClickHouse，再由 `pg_clickhouse` 扩展让应用用原有 Postgres 连接查列存副本；三个支柱是 WAL-based CDC、查询下推、DDL 同步。
- 文中提到新引擎 WalShadow 直接读 Postgres 物理 WAL 转成 ClickHouse 原生 block，可在不用逻辑复制槽的前提下做到**亚秒级**复制。

## 导读

这篇文章来自 ClickHouse 与 Moniepoint 工程团队的一场 webinar，回答的是两个层次的问题：把 Postgres 从网络块存储搬到本地 NVMe，到底改变了什么、又没改变什么。第一层答案是存储——当工作集超出内存，磁盘延迟会伪装成「数据库问题」；把缓存未命中的代价从毫秒压到微秒，尾延迟、fsync、VACUUM 全都会跟着变。第二层答案是架构——再快的盘也改不了行存的物理布局，分析型负载迟早要换一种数据组织方式。读完你会拿到一组可复现的基准数字（9.2× 吞吐、4.0 ms vs 36.9 ms）、一套在不牺牲耐久性的前提下使用临时盘的做法（法定人数复制 + WAL 归档），以及把 OLTP 与 OLAP 拆到两个引擎上的三段式集成方案。

---

本月初，我和 Moniepoint 工程团队一起参加了一场[网络研讨会](https://www.youtube.com/watch?v=hj0MSjdtLic)，聊一个我从 PeerDB 时期就在思考的问题：当 Postgres 跑在本地 NVMe 上，什么变了，什么没变？

答案的第一半关于存储。一旦 Postgres 的工作集超出内存，存储延迟就会成为瓶颈，而它表现出来的症状看起来却像是数据库问题。

第二半关于架构。更快的存储能让 Postgres 在事务型负载上快得多，但它改变不了行存的物理布局。到了某个点，分析型负载需要的是另一种东西。

本文是[那场对话](https://youtu.be/hj0MSjdtLic?si=lPursqi0CeGFeHZx)的精简版。

## Postgres 不慢，慢的是你的存储 {#postgres_isnt_slow_your_storage_is}

Postgres 能撑得很远。但当数据集长到几百 GB 乃至 TB 级，并发和吞吐再往上顶，一组似曾相识的性能问题就会开始出现。

我反复见到的就是这五个：

1. **写入变慢**：原本几秒的 UPDATE 和 UPSERT 任务开始要几分钟甚至几小时。
2. **读变得不稳定**：缓存命中仍然快，但未命中不快了，p95/p99 延迟能从毫秒爬到秒。
3. **VACUUM 跟不上**：死元组堆积的速度快过 autovacuum 的清理速度。
4. **检查点造成压力**：写入和 fsync 与应用争抢 I/O。
5. **逻辑复制滞后**：解码器跟不上，slot 不断增长，下游系统掉队。

![](https://clickhouse.com/uploads/postgres_nvme_sep2026_image5_dff6720003.png)

对 Moniepoint 这样的支付公司来说，这些问题直接对应更慢的交易、更慢的余额查询、迟到的对账和风控管道。在这个量级上，这些后果是不可接受的。

![](https://clickhouse.com/uploads/postgres_nvme_sep2026_image2_514b5b6bb1.png)

这些问题的症状各不相同，但底层原因可以只有一个：工作集超出了内存，溢出的部分落到了磁盘上。

不再常驻内存的索引需要更多磁盘读。缓存未命中让读延迟变得不可预测。VACUUM 有更多页要读、要清理。检查点带来写入和 fsync 压力。逻辑解码可能溢写到磁盘。

在主机层面，模式也很熟悉：IOPS 逼近上限，延迟抬升，队列深度增长。

> 💡 **译注**：为什么「存储慢」会伪装成「数据库慢」？因为 Postgres 的进程模型是每个连接一个 backend，等 I/O 时它不上 CPU 而是被内核挂起。于是从外部看，CPU 利用率不高、数据库却吞吐上不去——直觉会引导你「加 CPU」或「优化 SQL」，而真正该做的是降低单次 I/O 的代价。这也是后文那组 CPU 秒数对比如此关键的原因：它把「数据库在算」和「数据库在等」区分开了。

## 如果磁盘表现得像第二层内存呢？ {#what_if_disk_behaved_like_a_second_tier_of_memory}

CPU 缓存是纳秒级。`shared_buffers` 所在的 DRAM 是一百纳秒左右。EBS 这类网络挂载 SSD 是 1 到 10 毫秒。本地 NVMe 夹在中间，几十微秒：比内存慢两个数量级，但比 EBS 快大约一百倍。

![](https://clickhouse.com/uploads/postgres_nvme_sep2026_image1_96cfb2c089.png)

把一次缓存未命中的代价从毫秒压到微秒，系统用起来就像有了比实际更多的内存。尾延迟改善，因为造成尾延迟的冷读变便宜了。WAL fsync 不再主导提交延迟。VACUUM 变成可预测的 CPU 密集型工作。

### 基准测试

我们搭了八个完全相同的集群，唯一变量是数据卷的存储类型：`m6id.4xlarge`（16 vCPU、64 GiB 内存），源码编译的 Postgres 18.3，`shared_buffers = 16 GB`，开启 checksums。其中四台用实例自带的 NVMe，四台用 3,000 IOPS 基线的 gp3 EBS。数据集是 scale factor 33,000 的 `pgbench`：482 GiB 堆表、33 亿行，大约是内存容量的 30 倍。这才像一个长大了的 Postgres，也比「刚好塞进缓存」的基准测试有代表性得多。

负载是 64 个客户端、16 线程、持续五分钟，每个事务更新全部 33 亿行中随机的一行，八台主机并行跑，并且每台都开着持续 profiling（Parca + eBPF，`pg_stat_activity` 以 1 Hz 采样）。

结果：**NVMe 上吞吐高 9.2 倍**，中位数 16,030 TPS 对 EBS 的 1,734。我更在意的数字是延迟：**NVMe 上每条 UPDATE 4.0 ms，EBS 上 36.9 ms**。这就是「可预测的负载」和「源源不断、难以复现的『有些用户说慢』工单」之间的差别。

### 那 37 ms 花在哪了

看一张运行中途的 `pg_stat_activity` 快照就能明白。

在 EBS 上，每台主机 64 个 backend 里有 29 个（45%）时刻停在 `IO:DataFileRead`，没有一个在 CPU 上跑而不等待。在 NVMe 上，9 个 backend（14%）处于 `IO:DataFileRead`，另有 13 个在 CPU 上干实事。两边剩下的大多停在 `LWLock:WALWrite`，无论哪种存储，这部分 CPU 侧的工作是一样的。

![](https://clickhouse.com/uploads/postgres_nvme_sep2026_image4_d03d558d9c.png)

反直觉的部分来自 CPU profile。你可能会以为 EBS 是利用率偏低、只要管道做得更聪明就能补上差距。补不上。整轮跑下来，NVMe 主机烧掉约 2,253 CPU 秒（大约 9.4 个核在忙），EBS 只有 251（约一个核）。按函数看，EBS 上的 CPU 占比*看起来*更高，但那是比例，不是吞吐。两边 Postgres 做的事一样多；只是在 EBS 上，89% 的墙上时间是在 CPU 之外等 I/O。EBS 不是忙，是被堵住了。

其他子系统讲的也是同一个故事。用 VACUUM 清理 10 GB 膨胀，NVMe 上 366 秒，EBS 上 964 秒（2.6 倍），I/O 等待从 387 秒降到 3 秒。约 10 GB 的 slot 做逻辑解码，89 MB/s 对 52 MB/s，只有 1.7 倍——因为解码器是单线程的，只能串行读 WAL。

## 反对意见：本地 NVMe 是临时的 {#the_objection_local_nvme_is_ephemeral}

数据库运维不会干脆把持久的网络存储全换成本地 NVMe，有一个显而易见的理由。

实例自带的 NVMe 跟实例的生命周期绑定。实例或它底下的硬件没了，本地卷也就没了。你不能把它卸载下来挂到别处。

你也没有很多团队习惯的那套块存储快照模型，而且容量由实例类型决定。

所以真正有意思的问题不是「本地 NVMe 是不是更快」，而是「我们能不能拿到它的延迟，同时把耐久性设计在别处」。

### 基于流复制的法定人数高可用

一块积木是跨可用区的同步流复制。拓扑可以是「一主两备」，每台都带本地 NVMe，分布在不同的 AZ。PostgreSQL 的法定人数同步复制可以这样配：`synchronous_standby_names = 'ANY 1 (standby1, standby2)'`。

一次提交只等*最快的*那个备库确认，永远不等最慢的，而且你可以丢一个节点甚至整个 AZ 而不丢已确认的事务。故障切换是已经解决的问题，有 Patroni、repmgr 这些工具。

你等于把复制从存储层搬进了 Postgres，而 Postgres 懂 LSN、懂事务，这件事它做得更好。

### 持续的 WAL 归档

第二块积木是持续 WAL 归档。

定期基础备份，加上用 WAL-G 把每一个 WAL segment 实时送到 S3。RPO 以秒计，十一个 9 的耐久性，而且归档存在你的计算集群之外，能扛住节点、AZ 甚至区域级故障。NVMe 卷于是变成一份总能恢复的状态缓存：丢了节点，重放归档就行。同一份归档还给你 PITR、永远不碰主库的只读副本，以及从任意 LSN 拉分支的能力。

## 更快的盘抬高上限，不改变形状 {#faster_disks_raise_the_ceiling_they_dont_change_the_shape}

既然本地 NVMe 消掉了这么多 I/O 等待，为什么不干脆把一切都跑在一个极快的 Postgres 上？因为存储延迟只是问题的一部分。NVMe 让随机访问的代价大幅下降，但它不会把行存变成列存。事务型和分析型负载对存储引擎提出的要求是根本不同的。

**Postgres** 把完整的行存在 8 KB 页里。一次点查碰一页，MVCC 就地保留行版本，写者永不阻塞读者，B-tree 索引让选择性查找很便宜。代价是：对十亿行做聚合，要读每一行的每一页，不管你到底需不需要那些列。`sum(amount) GROUP BY country` 仍然会加载整行，哪怕每一页都是微秒级返回。

**ClickHouse** 按列存储和处理数据。每一列在自己的文件里，聚合只读被引用到的列，执行以缓存大小的批次做向量化，相似的值在按列编解码下压缩得极好（10 倍是常态）。MergeTree 用后台合并吸收「以追加为主」的写入，而不是把每次插入立刻落实到页上。

真正变了的是团队**撞上这堵墙的时机**。从 10 GB 长到 100 GB，过去要 12–18 个月，现在一到三个月。AI 原生产品从第一天就在记推理和 agent 运行日志，也从第一天就需要对它们做分析。安全平台吞入只追加的事件流，很快就到 TB 级。产品分析类 SaaS 把看板卖给客户，而一个要等 30 秒的看板就是没人信的看板。

## 一套架构，两个引擎 {#one_architecture_two_engines}

我在现场反复看到的模式很简单。应用继续写 Postgres：事务、ACID、点查，一切照旧。变更数据捕获把每一次插入、更新、删除以秒级新鲜度送到 ClickHouse。而 [pg_clickhouse](https://github.com/ClickHouse/pg_clickhouse) 这个开源 Postgres 扩展，让应用用现有的 Postgres 连接就能查 ClickHouse 上的副本，于是 ClickHouse 表现得几乎就像一个分析型只读副本。

![](https://clickhouse.com/uploads/postgres_nvme_sep2026_image3_b9e73c397d.png)

三根支柱撑着它。**基于 WAL 的 CDC**：我们用 [PeerDB](https://github.com/PeerDB-io/peerdb)（开源；ClickPipes 是托管版），生产环境每月复制量在 200 TB 量级，把更新和删除以 `ReplacingMergeTree` 的形式落地，对主库的影响极小。**查询下推**：扩展必须深度理解查询，把 Postgres 的执行计划重写成 ClickHouse SQL（比如 JOIN 语法就不一样），下推覆盖率是要仔细评估的东西。**Schema 同步**：DDL 和数据走同一条管道，于是在 Postgres 加的一列会出现在 ClickHouse。

> **新进展：用 WalShadow 实现亚秒级 Postgres 到 ClickHouse 复制**
>
> 这场 webinar 录制之后，我们推出了 [WalShadow](https://github.com/ClickHouse/walshadow)——一个开源复制引擎，现在已在 [ClickHouse Managed Postgres 的 Private Preview](https://clickhouse.com/cloud/postgres/walshadow) 中提供。与通过 PeerDB 或 ClickPipes 做逻辑 CDC 不同，WalShadow 直接读 Postgres 的物理 WAL，把变更转换成 ClickHouse 原生 block。这使它能在没有逻辑复制槽的情况下做到亚秒级复制，同时保持插入、更新、删除以及所支持的 schema 变更同步。

实际效果是，你不必再为 TB 级的分析历史去给 Postgres 定规格。留一个小的、快的 Postgres 跑事务热路径，让扫描密集的查询打到 ClickHouse。

{{< figure src="/images/posts/clickhouse/blog-0766-postgres-on-nvme/01-flow.svg" caption="一套架构、两个引擎：事务写 Postgres，变更经 WAL 增量复制到列存 ClickHouse，扫描密集的查询由列存承担，Postgres 只需为热路径定规格。" >}}

## 要点 {#takeaways}

快的 OLTP 是存储问题。本地 NVMe 改变了常数：微秒级缓存未命中、便宜的 fsync、可预测的 VACUUM。配上法定人数复制和 WAL 归档，你能拿到网络存储级别的韧性，而不必付网络存储的延迟。

快的 OLAP 是架构问题。没有任何存储设备能让行存擅长扫描十亿行；列式布局才行。CDC 加列存才改变形状。

这里的一切都是开源的：Postgres、WAL-G、repmgr、PeerDB、pg_clickhouse 和 ClickHouse。整套栈在一台笔记本上就能跑。如果你不想自己运维，这正是我们在 [ClickHouse 托管 Postgres](https://clickhouse.com/cloud/postgres) 里配合 ClickPipes CDC 搭建的那套栈。

---

## 今天就开始使用 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-2248-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=2248)

---

## 总结

- **先分清「在算」还是「在等」**：EBS 上 89% 的墙上时间在等 I/O、只烧掉约 1 个核，NVMe 上约 9.4 个核在忙。不测 CPU 秒数，很容易把 I/O 瓶颈误判成 CPU 或 SQL 问题，进而做无效优化。
- **延迟比吞吐更值得盯**：9.2 倍吞吐是结论，4.0 ms vs 36.9 ms 才是运维体感。尾延迟从毫秒级降到微秒级之后，「部分用户偶发变慢」这一类无法复现的工单会自己消失。
- **临时盘可以用，前提是把耐久性搬走**：本地 NVMe 的容量、可转移性、快照模型都不如块存储，但跨 AZ 的 `ANY 1 (standby1, standby2)` 法定人数复制 + WAL-G 持续归档到 S3 组合起来，RPO 秒级、可 PITR、可扛区域故障。
- **存储升级不解决布局问题**：不管每页多快返回，行存做 `GROUP BY` 聚合仍然要把整行读上来。判断依据不是数据量而是访问模式——点查、事务、少量行走 Postgres，大范围扫描与多年留存走列存。
- **两个引擎的集成有三处必须评估**：CDC 的新鲜度与对主库的影响、查询下推的覆盖率（JOIN 等语法要重写）、以及 DDL 是否跟数据走同一条管道。任何一处缺口都会让「像分析型只读副本」这个承诺打折扣。

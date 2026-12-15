# NVMe 托管的 Managed Postgres 基准测试：PlanetScale 与 ClickHouse

> 原文标题：Benchmarking NVMe-backed Managed Postgres: PlanetScale and ClickHouse
> 原文链接：https://clickhouse.com/blog/benchmarking-nvme-managed-postgres-planetscale-vs-clickhouse
> 发布日期：2026-07-30
> 原文作者：Sai Srirampur

---

## 核心要点

- 在完全相同的 AWS r8gd 机型、同一区域、同一 `pgbench` 配置下，ClickHouse Managed Postgres 在 16 vCPU / 128 GB 的 **100 GB** 数据集上跑到 **25,429 TPS**，比 PlanetScale Metal 的 **16,887 TPS** 高约 **51%**，平均延迟从 **15.1 ms** 降到 **10.1 ms**（约低 33%）。
- 4 vCPU / 32 GB 配置下差距依然存在：**6,242 TPS** vs **4,676 TPS**（+34%），平均延迟 **41.1 ms** vs **54.7 ms**（约低 25%）。
- 数据集放大到 **500 GB**（16 vCPU / 128 GB）后趋势不变：**21,694 TPS** vs **14,046 TPS**，吞吐提升 **54%**，平均延迟从 **18.2 ms** 降到 **11.8 ms**。
- 差距不来自硬件：两边都是本地 NVMe、一主两同步备、quorum 复制、`ANY 1` 提交确认并开启 `synchronous_commit`。
- 差距来自围绕 PostgreSQL 做的系统工程：2 MB huge pages（单这一项此前实测带来约 **12%** 吞吐提升）、`wal_compression = lz4`、按机型把 `max_wal_size` 配到最高 **256 GB**；而 PlanetScale Metal 暴露出来的设置里 `huge_pages` 与 `wal_compression` 是关闭的，`max_wal_size` 为 **8 GB**。
- 结论只对 PostgresBench 的 TPC-B 型负载成立，官方建议在真实业务负载上自行做 PoC 验证。

## 导读

这篇是 ClickHouse 对 PostgresBench 的一次横向补齐：社区一直要求把本地 NVMe 托管的 PostgreSQL 服务（比如 PlanetScale Postgres 的 Metal 版本）也拉进来对比。文章用 `pgbench` 的 TPC-B 型负载、100 GB 与 500 GB 两档数据、两种机型，把两家的结果摆在同一张表里，然后逐项拆解为什么在同代硬件上会出现 30%–50% 的吞吐差。读完之后你能拿到两样东西：一张可直接对照的数字表，以及一份"托管 Postgres 的性能该怎么在一个个 GUC 与子系统上抠出来"的清单。

---

几个月前我们发布了 [PostgresBench](https://clickhouse.com/blog/postgresbench)，一个完全可复现、开源的托管 PostgreSQL 服务基准测试。它反响不错，社区也给了很多宝贵的[反馈](https://clickhouse.com/blog/postgresbench-ha)，告诉我们该怎么演进它。

其中最常见的诉求之一，是把本地 NVMe 托管的 PostgreSQL 服务——例如 PlanetScale Postgres——和 ClickHouse Managed Postgres 放在一起比较。基于这些反馈，我们最近把 PlanetScale Postgres（他们的 Metal 版本）加进了 PostgresBench。

这篇文章给出基准结果，并分析为什么两个服务表现不同——尽管 ClickHouse Managed Postgres 和 PlanetScale Postgres 都建立在相似的 NVMe 基础设施之上。

![blog-screenshot.png](https://clickhouse.com/uploads/blog_screenshot_fb1e854de4.png)

## **基准测试**

PostgresBench 使用 **pgbench**，即 PostgreSQL 的标准基准测试工具，跑的是类 TPC-B 负载：短小、高并发的事务，伴随频繁的 insert、update 和 delete。为了保证基准不受网络限制，我们使用数据量为 **100 GB** 和 **500 GB** 的 PostgreSQL 数据库。下面是基准所用的 `pgbench` 命令。

基准使用以下命令：

```bash
pgbench -c 256 -j 16 -T 600 -M prepared -P 30 \
  -s $SCALE_FACTOR \
  -h $PGHOST -p $PGPORT -U $PGUSER -d $PGDATABASE
```

## **硬件**

为了保证对比公平，两个服务的测试都在**完全相同的硬件**上运行。

* **AWS r8gd.xlarge** 与 **r8gd.4xlarge** 实例
* 本地 **NVMe** 存储
* 一个 primary 带**两个 synchronous standby**，采用 quorum 复制实现高可用
* **us-west-2** AWS 区域

基准客户端跑在同一区域一台专用的 **16 vCPU、64 GB** 实例上，确保客户端永远不是瓶颈。

**简言之，两个服务在相同的 VM 系列、实例规格、区域和基准配置下测试。**

## 结果

### 约 100 GB 数据集（scale 6849）

| System                      | Machine           | TPS       | Avg latency (ms) | P95 (ms) | P99 (ms) |
|-----------------------------|-------------------|----------:|-----------------:|---------:|---------:|
| PlanetScale Metal           | 16vCPU, 128GB RAM | 16,887.23 |           15.144 |   25.729 |   32.894 |
| ClickHouse Managed Postgres | 16vCPU, 128GB RAM | 25,429.48 |           10.073 |   20.228 |   29.146 |
| PlanetScale Metal           | 4vCPU, 32GB RAM   |  4,675.85 |           54.714 |   81.073 |  103.579 |
| ClickHouse Managed Postgres | 4vCPU, 32GB RAM   |  6,242.29 |           41.050 |   80.137 |  115.215 |

结果显示，ClickHouse Managed Postgres 在两种规格上都稳定压过 PlanetScale Metal。在 **16 vCPU / 128 GB** 配置上，ClickHouse 交付了 **25,429 TPS**，比 PlanetScale 的 **16,887 TPS** 吞吐高约 **51%**，同时把平均延迟从 **15.1 ms** 降到 **10.1 ms**，**低约 33%**。

在 **4 vCPU / 32 GB** 配置上，ClickHouse 达到 **6,242 TPS**，PlanetScale 是 **4,676 TPS**，吞吐高约 34%，平均延迟从 **54.7 ms** 降到 **41.1 ms**（低约 25%）。

尾部延迟（P95/P99）在小规格上两者接近，在大规格上则始终是 ClickHouse 更低。

### 约 500 GB 数据集（scale 34247）

| System                      | Machine           | TPS       | Avg latency (ms) | P95 (ms) | P99 (ms) |
|-----------------------------|-------------------|----------:|-----------------:|---------:|---------:|
| PlanetScale Metal           | 16vCPU, 128GB RAM | 14,046.42 |           18.239 |   30.756 |   38.608 |
| ClickHouse Managed Postgres | 16vCPU, 128GB RAM | 21,693.71 |           11.809 |   23.859 |   31.369 |

更大的 **500 GB** 数据集延续了同样的趋势。在 **16 vCPU / 128 GB** 配置上，ClickHouse Managed Postgres 交付 **21,694 TPS**，PlanetScale Metal 是 **14,046 TPS**，吞吐提升 **54%**。同时平均延迟从 **18.2 ms** 降到 **11.8 ms**，P95 与 P99 也一致更低。

## 为什么 ClickHouse Managed Postgres 比 PlanetScale Postgres 更快？

差别不在硬件。两个服务都在相同的 AWS r8gd 实例上、使用本地 NVMe 存储做基准，配置都是一个 primary 加两个 synchronous standby、采用 quorum 复制。两者也都是在一个 standby 确认写入后即认为提交成功（`ANY 1`），并且开启了 `synchronous_commit`。

性能差异来自这两个服务如何在 PostgreSQL 周围做工程。

ClickHouse Managed Postgres 施加了若干系统级优化，降低 CPU、内存与 I/O 开销。例如它用 2 MB huge pages 预留内存，从而在高并发负载下减少页表开销。在相同硬件上，我们[实测](https://clickhouse.com/blog/huge-pages-clickhouse-managed-postgres)过仅这一项优化就能把吞吐提升约 12%。

写入路径也做了优化。我们开启 `wal_compression = lz4`，并按实例规格配置 `max_wal_size`（最高 256 GB），从而减少 WAL 体积与 checkpoint 频率。这直接降低了写入本地 NVMe、并同步复制到 standby 的数据量。

根据 PlanetScale Metal 暴露出来的 PostgreSQL 设置，我们观察到 `huge_pages` 和 `wal_compression` 是关闭的，`max_wal_size` 设为 8 GB。也可能存在其他无法通过 `pg_settings` 从外部看到的实现差异。

每个子系统都按同样的思路处理：wal-g 按机器逐个配置，上传并发度与 S3 part 大小由它所在机器的 vCPU、内存和 NVMe 布局算出来；备份用 direct I/O 读盘，让 page cache 留给 Postgres；当 WAL 归档落后时限流写入，磁盘永远不会被写满。我们目前已经写下了其中一部分：[huge pages](https://clickhouse.com/blog/huge-pages-clickhouse-managed-postgres)、[严格内存 overcommit](https://clickhouse.com/blog/strict-memory-overcommit-for-postgres)、[PgBouncer 集群](https://clickhouse.com/blog/pgbouncer-clickhouse-managed-postgres)、[WAL-RUS](https://clickhouse.com/blog/walrus-postgres-backups-in-rust)。后面还有更多。请关注 [ClickHouse blog](https://clickhouse.com/blog)。

这些结果基于 PostgresBench 的负载。虽然我们预期同样的工程优化会让许多真实世界的 OLTP 负载受益，但每个应用都不同。我们建议你在 PoC 阶段用自己的负载验证性能。

> 💡 **译注**：这一段的"为什么"值得展开——`pgbench` 的 TPC-B 型负载是写密集的，`-c 256` 又意味着 256 个连接在并发提交，所以瓶颈不在读、而在**每次提交必须落盘的 WAL 字节数与 fsync 次数**。这正好解释了为什么三个看似不起眼的设置能拉出 50% 的差距：`huge_pages` 减少的是高并发下页表遍历的 TLB 开销；`wal_compression = lz4` 直接缩小要写、要同步复制到两个 standby 的 WAL 体积；`max_wal_size` 从 8 GB 提到 256 GB 则把 checkpoint 间隔拉长，避免频繁的全量刷脏页抢占 I/O。换句话说，这不是"ClickHouse 的 Postgres 更快"，而是同一份 PostgreSQL 在 WAL 写入路径上少做了很多重复工作。

## 立即上手 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 $300 免费额度。

[立即注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-1458-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=1458)

---

## 总结

- **差距在软件栈，不在硬件**：同机型、同区域、同复制拓扑（一主两同步备 + quorum + `ANY 1`）下，ClickHouse Managed Postgres 在两种规格、两档数据集上都保持 30%–54% 的吞吐优势，说明可比的部分已经被控住了。
- **WAL 写入路径是主战场**：`wal_compression = lz4` 与 `max_wal_size`（最高 256 GB，对比 PlanetScale 的 8 GB）共同减少写入量并拉长 checkpoint 间隔，这正是写密集 TPC-B 负载最吃紧的地方。
- **单个 GUC 的收益可以量到**：huge pages 一项在此前实测中带来约 12% 吞吐提升——它不是"顺手开一下"的开关，而是高并发下的页表开销问题。
- **外部可见的设置只是线索**：作者明确说明 `pg_settings` 之外的实现差异（wal-g 调参、backup direct I/O、归档落后时的写入限流）无法从外部观测，所以这份对比只能解释"能看到的"那部分差距。
- **别把数字直接搬到自己的业务上**：结果是 PostgresBench 单一负载的产物，读多写少或长事务型的应用未必复现同样的比例，正式选型应在 PoC 里跑自己的 workload。

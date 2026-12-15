# 什么是 Direct I/O，为什么 ClickHouse Managed Postgres 用它做备份？

> 原文标题：What is direct I/O, and why does ClickHouse Managed Postgres use it for backups?
> 原文链接：https://clickhouse.com/blog/direct-io-managed-postgres-backups
> 发布日期：2026-10-02
> 原文作者：Kaushik Iska

---

## 核心要点

- 备份要从正在对外服务的同一批 NVMe 上把整个数据库（数百 GB）读一遍；默认的缓冲读会把每个字节复制进 page cache，挤掉 Postgres 内存里还要用的数据。
- Direct I/O 跳过 page cache，在测试机上把热数据留在原地，**备份期间查询的延迟劣化降低约三分之二**，CPU 少用约 **14%**（约 860 核秒 vs 约 1000 核秒）。
- Direct I/O 同时放弃了内核预读（readahead），在 RAID0 上会造成吞吐断崖：默认 128 KiB 直读只命中单块盘，单 reader 只有 **0.8 GB/s**；改成 4 MiB（跨整个 stripe）后同样的盘能到 **8.5 GB/s**。
- 读大小按「每块盘 256 个 4 KiB 块」放大：1 盘 1 MiB、4 盘 4 MiB、8 盘 8 MiB；reader 数量在 dense NVMe（i8g/i8ge/i7i/i7ie）上用满 vCPU，其余用 vCPU/2。
- 实测（i8ge.12xlarge、4 块 NVMe、467 GB 库、持续读负载）：缓冲备份把 40 GiB 热表**全部换出**、p99 从 0.04 ms 抬到 0.33 ms 并留下数分钟长尾；生产参数下的 Direct I/O 备份**一条都没换出**，71 秒完成，p99 约 0.06 ms。
- 四条通道的墙钟时间：缓冲 70 s、默认直读 96 s、生产参数 71 s、生产参数但 24 reader 75 s——说明在这台机器上「读大小」贡献最大，dense-NVMe 规则再买几秒。

## 导读

这篇文章回答一个很具体的工程问题：每天给正在服务的 Postgres 做全量备份，怎么才能不把数据库的内存缓存顺手清空。答案是 O_DIRECT，但故事没这么简单——跳过 page cache 的同时也跳过了内核预读，于是在 4 块盘条带化的 RAID0 上，一次小直读只能让一块盘干活。作者把排查过程按「先定位代价、再修吞吐、再修并发、最后做资源隔离」四步展开，每一步都给了真实机器上的数字与配置片段。读完你能拿到一组可直接抄的 wal-g 参数，也能理解为什么「按 stripe 宽度读」这件事在 RAID0 上是必须的而不是优化项。

---

> **太长不看**
>
> *备份会从正在承担查询的磁盘上把在线数据库的每个字节都读一遍。默认情况下这些读要穿过内核的 page cache，于是数据库内存里的数据被挤出去，而且在查询运行期间，每个字节都要多付一次内核拷贝的开销。*
>
> *Direct I/O 跳过缓存。在我们的测试机上，它把热数据留在原地，把备份期间查询承受的延迟冲击削减了约三分之二，CPU 用量也少了约 14%。但它同时关掉了预读，所以在条带化的 NVMe 上，读大小和 reader 数量必须跟阵列宽度匹配。*
>
> *ClickHouse Managed Postgres 把每次直读的大小调到能跨住整个 RAID0 stripe，并按硬件规模放大 reader 数量。在一台 48 vCPU、4 块 NVMe、467 GB 数据库且带实时负载的机器上，缓冲备份把一张在内存里已经热起来的表整整 40 GiB 全部换出、使其变冷；Direct I/O 备份一条都没换出，而且 71 秒就跑完了。*

![](https://clickhouse.com/uploads/summary_a377c02b71.png)

*在同一个 i8ge.12xlarge 实例、467 GB 数据库、持续读负载下测试的四组 wal-g 配置。A（红）：缓冲读，24 个并行磁盘 reader。B（橙）：Direct I/O，128 KiB 读，24 个 reader。C（绿）：Direct I/O，4 MiB 读，48 个 reader。D（蓝）：Direct I/O，4 MiB 读，24 个 reader。各轮之间只改变备份的 I/O 模式、读大小与 reader 数量。*

## 备份与数据库共享同一台机器 {#backups_share_the_box_with_the_database}

在 ClickHouse Managed Postgres 上，本地 NVMe 是热路径：Postgres 把堆表、索引和 WAL 读写在这里，这也[正是这个服务跑在本地盘上的原因](https://clickhouse.com/blog/posette-talk-recap-postgres-isnt-slow-your-storage-is)。对象存储存放基础备份与归档 WAL，两者合起来提供时间点恢复（PITR）。归档 WAL 如何在不把磁盘写满的前提下送过去，[那是另一个故事](https://clickhouse.com/blog/wal-backpressure-clickhouse-managed-postgres)。

在有不止一块 instance-store NVMe 的实例上，我们用 `mdadm --level=0` 把它们条带化成 `/dev/md0`，挂载到 `/dat`。Postgres 就住在 `/dat` 上。备份代理 wal-g 也指向同一个目录，以及对象存储里某个按 timeline 划分的 bucket。

基础备份不会等系统空闲才开始。它在数据库在线的情况下把整个数据目录读一遍，而且每个字节都来自与查询读取所用相同的那批盘、经过相同的内核。

![](https://clickhouse.com/uploads/direct_io_oct2026_image8_250518a440.gif)

*一台机器，一组盘。查询与备份在同一时刻从同一个 RAID0 阵列读取。*

## 缓冲读是压在 Postgres 身上的一笔隐形税 {#buffered_reads_are_a_silent_tax_on_postgres}

默认情况下，当进程在 Linux 上读文件时，数据会经过 page cache：内核在内存里留一份副本，以防很快有人再要。这对几乎所有程序都有帮助，却害了备份——它把每个文件读一次、交给上传器、之后再也不会碰。page cache 的容量有限且共享，所以当备份把数百 GB 数据从中流过时，内核必须靠换出 Postgres 内存里的数据来腾地方。

Postgres 在 `shared_buffers` 里有自己的缓存，在我们的服务器上是内存的四分之一，并且[被钉在大页里](https://clickhouse.com/blog/huge-pages-clickhouse-managed-postgres)，所以那些页是安全的。其他一切都要依赖操作系统的 page cache：放不进 shared buffers 的 relation 文件、刚写入的 WAL、临时文件、visibility map。这个双层缓存的设计，前提就是 OS 那一侧保持热。

![](https://clickhouse.com/uploads/direct_io_oct2026_image9_e86bf4df55.gif)

*缓冲备份的读会把没人会再读的字节塞进 page cache。被它们替换掉的页，原本属于数据库。*

内核确实会保护最忙的那些页。任何被持续访问的内容都在 active 列表上，能扛过一次流式读，所以一张繁忙表最热的那几 GB 通常还能留下。但在那一刻「热但空闲」的东西全都会被清掉：一小时前某份报表查过的那张表、夜间任务明天要用的那个索引、备库马上要取的那些 WAL segment。在我们的测试机上，一次缓冲备份把一张几分钟前才读进内存、备份期间一直空闲的表的整整 40 GiB 全部换出。

还有第二笔更小的成本，即使对最热的页也成立：每一个经过缓冲的字节，都要在备份进程看到它之前由内核复制进 page cache，占用的是查询同样在用的 CPU 和内存总线。这两笔成本都很容易被忽略。备份完成、上传成功、出现在备份列表里；而在同一时间，查询变慢了，下一份报表跑的是冷数据。

## 修复尝试：用 Direct I/O 跳过缓存 {#fix_attempt_skip_the_cache_with_direct_io}

Direct I/O 是一种在读文件时告诉内核「不要缓存」的方式。进程用 `O_DIRECT` 标志打开文件，数据就从块设备直接搬进进程自己的缓冲区，page cache 里不留副本。在我们的 wal-g 配置里，这只是一行：

```bash
WALG_DIRECT_IO=true
```

设上之后，备份的读完全绕过 page cache，Postgres 保住了它的热页。这解决了换出问题，但引入了一个新问题：Direct I/O 也放弃了内核预读。在缓冲 I/O 下，当进程顺序读一个文件时，内核会察觉到并以大块为单位提前读，让设备队列保持饱满；而在 `O_DIRECT` 下，进程只能拿到它要的那些字节，不多一个。

在单块盘上这还能接受，在 RAID0 条带上就是吞吐断崖。RAID0 把数据切成 chunk（我们的阵列上是 512 KiB），并把连续的 chunk 分散到各成员盘上。一次小的 `O_DIRECT` 读落在某个 chunk 内部，而这个 chunk 只在一块盘上，其余盘在这次请求期间完全空闲。没有了预读来把请求批量凑起来，备份发小直读时，一台有四块 NVMe 的机器一次只有一块盘在干活。

![](https://clickhouse.com/uploads/direct_io_oct2026_image6_ad8301876e.gif)

*wal-g 默认的直读是 32 个 4 KiB 块，即 128 KiB。每一次都落在单个 512 KiB chunk 内部，所以一次请求只碰到一块盘。*

所以「把 Direct I/O 打开」的第一版，保护了 page cache，却让备份变慢了。

## 把直读大小调到 stripe 宽度 {#size_the_direct_io_read_to_the_stripe}

出路是让每次直读大到足以跨住整个 stripe。如果一次读覆盖了每块成员盘上的一个 chunk，那每块盘都会承担它的一部分，阵列就表现得像它本该是的那台并行设备。下面是我们配置生成器里的相关片段：

```ruby
DIRECT_IO_BLOCKS_PER_DRIVE = 256

if direct_io
  # RAID0 arrays attempt to evenly distribute the data blocks across the block devices.
  # Therefore, larger block reads get fan out to more devices and produce higher throughput.
  direct_io_block_count = direct_io_drive_count * DIRECT_IO_BLOCKS_PER_DRIVE

  lines << "WALG_DIRECT_IO=true"
  lines << "WALG_DIRECT_IO_BLOCK_COUNT=#{direct_io_block_count}"
end
```

`WALG_DIRECT_IO_BLOCK_COUNT` 是 wal-g 每次直读请求读多少个 4 KiB 块。我们给每块成员盘 256 块，也就是每盘 1 MiB：

| RAID0 中的盘数 | `WALG_DIRECT_IO_BLOCK_COUNT` | 读大小 |
|-----------------|----------------------------|-------|
| 1               | 256                        | 1 MiB |
| 4               | 1024                       | 4 MiB |
| 8               | 2048                       | 8 MiB |

盘数来自服务器实时的存储设备列表：在 AWS 上就是服务器在摘掉 EBS 启动卷之后发现的每一块 instance-store NVMe。`/dev/md0` 里有四块盘就给 4 MiB 读，只有一块盘就给 1 MiB。一次直读至少要跟阵列一样宽，因为任何更小的读都会让每次请求都有部分 stripe 闲着。

{{< figure src="/images/posts/clickhouse/blog-0444-direct-io-managed-postgres-backups/01-flow.svg" caption="Direct I/O 备份的完整读路径：直读绕开 page cache、按 4 MiB 跨住 RAID0 stripe 让四块盘同时服务每次请求，压缩在上传前完成，整条链路都在 CPUWeight=25 的 cgroup 里跑。" >}}

![](https://clickhouse.com/uploads/direct_io_oct2026_image7_e217bc3f0d.gif)

*一次 4 MiB 的读会覆盖两个完整 stripe，于是每块盘都在每次请求里承担一部分，而 page cache 依然不被触碰。*

## 并行 reader：为什么「一半 CPU」是错的 {#parallel_readers_when_half_the_cpus_is_wrong}

读大小是一个旋钮，另一个是「同时有多少个 reader 在发这些读」。`WALG_UPLOAD_DISK_CONCURRENCY` 控制有多少个并行磁盘 reader 为 wal-g 的上传流水线供数据。正确的数字取决于瓶颈在 CPU 还是在设备，而 Direct I/O 改变了这个平衡。

```ruby
# WALG_UPLOAD_DISK_CONCURRENCY is CPU or Disk bound, hence different thresholds
disk_concurrency =
  if direct_io
    (dense_nvme || vcpu_count <= 2) ? vcpu_count : (vcpu_count / 2)
  else
    (vcpu_count / 2).clamp(1, 128)
  end
```

在缓冲 I/O 下我们用一半的 vCPU。预读会代替内核把设备占满，所以适量 reader 就足够了，剩下的 CPU 留给 Postgres。在 Direct I/O 下没有预读：每个 reader 提交一个请求、等它完成、再提交下一个，所以设备利用率直接取决于有多少 reader 在飞。这在两种情况下改变了算式：

- **dense NVMe 机型。** 在 AWS 上我们把 i8g、i8ge、i7i 和 i7ie 视为 dense NVMe：它们相对于算力而言带着大量本地存储，而每块设备只有在有大量未完成请求时才能顶到自己的上限。在这些机型上跑 Direct I/O 时，我们用满 vCPU 数。

- **非常小的机器。** 在 2 vCPU 的服务器上，一半 vCPU 意味着只有一个 reader。一个同步直读 reader 在没有预读的情况下会让设备大部分时间闲着，所以对 2 vCPU 及以下我们同样用满。

其他情况——超过两个 vCPU 的普通 NVMe 实例——用一半 vCPU 当 reader 是更好的取舍。翻倍会白白消耗 Postgres 的 CPU，备份吞吐提升有限。更多 reader 在飞意味着备份更快结束，但也意味着备份运行期间数据库自己的读要在设备队列里排在更多备份请求后面；下面的测量把两面都展示出来了。

对一台 i8ge.12xlarge（48 vCPU、384 GiB 内存、4 块 instance-store 盘），生成器写出的是：

| 配置键 | 值 | 原因 |
|----|----|----|
| WALG_COMPRESSION_METHOD | lz4 | CPU 开销低，对堆页来说压缩比足够 |
| `WALG_UPLOAD_DISK_CONCURRENCY` | 48 | dense NVMe + Direct I/O 用满 vCPU 数 |
| WALG_UPLOAD_CONCURRENCY | 4 | 固定的上传器数量 |
| WALG_UPLOAD_QUEUE | 2 | 固定的队列深度 |
| WALG_S3_MAX_PART_SIZE | 67108864 (64 MiB) | 内存预算的 5%，夹到 64 MiB 上限 |
| WALG_DOWNLOAD_CONCURRENCY | 48 | 恢复路径，每个核一条流 |
| WALG_DIRECT_IO | true | 跳过 page cache |
| `WALG_DIRECT_IO_BLOCK_COUNT` | 1024 | 4 盘 × 256 块，每次读 4 MiB |

> 💡 **译注**：这里「dense NVMe 用满 vCPU」看起来违反直觉——通常我们会给后台任务限 CPU。原因在于 Direct I/O 让 reader 变成**同步模型**：读请求发出去必须等回来才能发下一个，单个 reader 的并发度是 1。设备要想跑满，只能靠足够多的 reader 同时在飞。所以限制备份 CPU 的正确位置不是减少 reader，而是后面要讲的 cgroup `CPUWeight`——让调度器在机器忙时压低备份的份额，而不是让设备闲着。

## 负载保护：cgroup 加 Direct I/O {#workload_protection_cgroups_plus_direct_io}

备份与数据库争三样东西：CPU、内存和磁盘。我们给每一样都划了边界，Direct I/O 就是最后那一样。

- **CPU。** 备份跑在自己的 cgroup 里，用 `systemd-run --scope` 启动，`CPUWeight=25`，而默认权重是 100。机器忙时，调度器给 Postgres 的 CPU 份额是备份的四倍；机器空闲时，备份可以用掉剩下的。压缩是开销最大的部分，而 lz4 让它保持便宜。

- **内存。** wal-g 的上传缓冲区按机器规模计算：同时在飞的 peak part 数乘以 part 大小，控制在内存的 5% 以内，进程与我们在[进程预算那篇文章](https://clickhouse.com/blog/protect-postgres-from-supporting-processes)里描述的其他支撑服务共处同一个有界 slice。

- **Page cache 与磁盘。** 靠 Direct I/O。备份的读永不进入 page cache，所以 Postgres 放进去的东西留在那里，而且送往压缩器的路上没有任何字节被内核复制过。

CPU 的节省是可测量的。在下面这些轮次里，整机 CPU 在缓冲备份期间从 36% 忙升到 65%，在按 stripe 大小直读的备份期间升到 60%：约 860 核秒的工作量对约 1000 核秒，也就是同样的备份少用约 **14%** 的 CPU。

## 在真实硬件上观察 {#seeing_it_on_real_hardware}

我们在一台真实机器上验证了这件事：us-east-1 的 i8ge.12xlarge，4 块 instance-store NVMe 组成 512 KiB-chunk 的 RAID0，Postgres 18.6、`shared_buffers = 96GB`、上游 wal-g v3.0.9，以及一个 467 GB 的 pgbench 数据库——比这台机器 384 GiB 的内存还大。备份上传到同区域的 S3，用 lz4 压到约 9 倍。

用两样东西代表真实负载。十六个客户端在整个运行期间对 accounts 表的四分之一做点查，这个工作集比 `shared_buffers` 大，所以每次点查都有一部分由 OS page cache 提供。另外有一张单独的 40 GiB 表，在每轮开始前先读进 page cache 然后放着不动，代表「几分钟前还热着」的数据。`fincore` 报告它还有多少仍在内存里。

每一轮都从相同状态开始：清空缓存、重启 Postgres、把空闲表和热点索引区间读进 page cache、跑五分钟负载把 `shared_buffers` 填满。然后是三分钟基线、执行备份、再三分钟。每一轮备份都在 `CPUWeight=25` 下运行，与生产一致。只有 wal-g 的读路径在变：

| 轮次 | wal-g 配置 |
|----|----|
| A，缓冲 | page cache 读，24 个磁盘 reader（vCPU/2），即 Direct I/O 之前的配置 |
| B，Direct I/O 默认 | WALG_DIRECT_IO=true，wal-g 默认的 32 块（128 KiB）读，24 reader |
| C，生产参数 | WALG_DIRECT_IO=true、`WALG_DIRECT_IO_BLOCK_COUNT=1024`（4 MiB）、48 reader（dense NVMe 规则） |
| D，按 stripe 大小、更少 reader | 同 C 但 24 reader，即非 dense 规则，用来把「读大小」与「reader 数量」拆开 |

![](https://clickhouse.com/uploads/direct_io_oct2026_image4_b4f40113ad.png)

*那张热但空闲的表，对齐到备份开始的时刻。用缓冲读时，表在备份开始后二十秒内就消失了。它在接近结尾时又出现，只是因为备份自己在一分钟后读到了那些文件，而那些副本落在内核的 use-once 列表上，是下一批被换出的首选。三条 Direct I/O 轮次从未碰过它。*

换出是彻底且迅速的。缓冲备份进行到二十秒时，40 GiB 的表里只剩 0.3 GiB 还在内存里。被负载反复捶打的那些页情况更好，因为内核会保住最忙的页；不过在缓冲备份结束后，负载仍在以基线的四倍速率从磁盘读取，而且它的 p99 在接下来两分半钟里一直高出三倍，直到缓存重新填满。在 Direct I/O 的各轮里，空闲表始终保持在 40 GiB，延迟在备份结束的那一刻就回到基线。

![](https://clickhouse.com/uploads/direct_io_oct2026_image5_fc6506b37d.png)

*点查的 p99 延迟，按 5 秒分桶。缓冲备份把 p99 从 0.04 ms 抬到峰值 0.33 ms，并在之后数分钟里仍停在 0.13 ms。Direct I/O 备份在运行期间把它维持在 0.06 ms 附近，结束后立刻还回去。*

每一次备份在运行期间都会让数据库付点代价，因为它从同一批盘读、在同样的 CPU 上压缩。缓冲读在备份期间把 p99 推到基线的 **4.7 倍**，并在之后留下一条长长的冷读尾巴。Direct I/O 读把它推到基线的 **1.5 倍**，且什么都不留。缓冲那一轮还用了更多 CPU（65% 忙 对 60%），所以多出来的延迟来自 page cache 的翻腾以及随之而来的冷读。

![](https://clickhouse.com/uploads/drive_util_b245b9ba50.png)

*备份期间四块 NVMe 各自的忙度，以及各轮的阵列读速率与墙钟时间。小的直读让盘最忙，却搬运最少的数据。按 stripe 大小的读在单位忙时间内搬运更多数据，所以阵列留给数据库的余量更大。*

在有 24 个 reader 在飞的情况下，即使 128 KiB 的直读也能让四块盘全忙；上面示意图里的单盘画面只是一个 reader 的视角。小读的代价体现在效率上：小读那一轮在 80% 忙时间下推到 5.8 GB/s，而 4 MiB 那几轮在 56% 忙时间下推到 7.4 到 7.7 GB/s。更少、更大的请求从每块盘里压出更多产能，也给它留下更多空闲时间服务查询。备份在默认读下用了 96 秒，在按 stripe 大小 + 48 reader 下用了 71 秒，在 24 reader 下用了 75 秒。在这台机器上，读大小做了大部分工作，dense-NVMe 规则用队列里多几个 reader 换来几秒备份时间。

| 轮次 | 备份墙钟时间 | 磁盘读速率 | 空闲表被换出 | 备份期间 QPS | 备份期间查询 p99 |
|----|----|----|----|----|----|
| A，缓冲 | 70 s | 6.0 GB/s | 40 GiB | 469k | 0.18 ms |
| B，Direct I/O 默认 | 96 s | 5.8 GB/s | 0 GiB | 542k | 0.06 ms |
| C，生产参数 | 71 s | 7.7 GB/s | 0 GiB | 544k | 0.06 ms |
| D，按 stripe 大小、24 reader | 75 s | 7.4 GB/s | 0 GiB | 555k | 0.06 ms |
| 没有备份在跑 |  |  |  | 581k | 0.04 ms |

## 单独看 stripe 效应 {#the_stripe_effect_on_its_own}

上面各轮都走完了 wal-g 的整条流水线，读之后还有压缩和上传。为了单独看 RAID0 的扇出效应，我们还用 fio 对阵列做同步读——也就是 wal-g 的 Direct I/O reader 发请求的方式——只改变读大小和 reader 数量。

![](https://clickhouse.com/uploads/fio_sweep_93cf202e5c.png)

*阵列的顺序读带宽。单个 128 KiB 直读 reader 只能拿到 0.8 GB/s，每块盘大约只有四分之一时间在忙。同一个 reader 换成 4 MiB 就能拿到 8.5 GB/s，每块盘都在忙。*

一个 reader 就能把前面示意图讲的事讲清楚：128 KiB 直读一次只碰一块盘，只能到 **0.8 GB/s**；而 4 MiB 读跨住 stripe，从同样的盘上能到 **8.5 GB/s**。缓冲读也能接近上限，因为内核预读替它做了批量凑齐。有 24 或 48 个 reader 在飞时，即使小读也能把阵列打满，代价是请求数多得多、设备队列更忙。更大的读大小让适量 reader 就能完成工作，这正是 reader 数量规则所做的取舍。

## 这些如何落到生产 {#how_this_lands_in_production}

所有这些都按服务器逐台生成。配置生成器读取服务器的 vCPU 数、内存、盘数，以及它是否属于 dense NVMe 机型，然后把结果写到 `/etc/postgresql/wal-g.env`，紧挨着 bucket prefix。备份与恢复工具读这个文件。

Direct I/O 支持在某个 wal-g 版本中落地，并在我们轮换携带 wal-g 的机器镜像时进入整个机群——与我们[今年发布的其他备份改进](https://clickhouse.com/blog/managed-postgres-notifications-observability-backups)一起。用新镜像构建的服务器会在生成的配置里带上 Direct I/O 那几行。备份调度和恢复路径都没有变。

有两个 feature flag 作为逃生口。一个关掉 Direct I/O 那几行、退回缓冲读加 vCPU/2 个 reader；另一个进一步退回 wal-g 的默认值。两者之所以存在，是因为一条如此贴近数据库的读路径，值得在内核、驱动或实例类型表现异常时留一条快速退出的路。

## 下一步：只备份发生变化的部分 {#whats_next_backing_up_only_what_changed}

上面每一轮都是全量备份。它要读完 467 GB、上传 54 GB 压缩输出，无论自昨天以来是改了一行还是改了十亿行。对多 TB 的数据库来说，这是「保住备份」这项成本里最大的一笔。我们正在做增量备份的原型：读数据目录、找出自上次备份以来发生变化的页、只上传那些页，这样一天的备份成本就等于一天变更量的大小。

本文的读路径可以原样沿用。增量备份同样是从同一批盘上、挨着同样的查询，读一个在线数据目录来找出什么变了。Direct I/O、按 stripe 大小的读、cgroup 权重让它在数据库毫无察觉的情况下完成，无论上传量是 54 GB 还是 500 MB。

## 结论 {#the_takeaway}

备份最难的部分发生在本地：从 Postgres 正在对外服务的盘上，把在线数据目录的每个字节读一遍。缓冲读会把数据库的热页挤出 page cache。Direct I/O 跳过缓存；又因为它同时跳过了预读，所以在 RAID0 上丢了吞吐。按盘数放大的 stripe 宽度读，加上考虑 dense NVMe 的 reader 数量，把吞吐拿了回来。

结果是：备份把 page cache 留给 Postgres，让阵列里每块盘都保持忙碌，并且跑得和被它替换掉的缓冲备份一样快。每一台 ClickHouse Managed Postgres 服务器都默认带着这套配置。开通一个 Postgres 亲眼看看：[ClickHouse Managed Postgres](https://clickhouse.com/cloud/postgres)

---

## 立即开始使用 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上如何工作？几分钟内就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-2491-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=2491)

---

## 总结

- **备份的隐性成本不是带宽，而是 page cache**：备份把数据库每个字节读一遍只为上传一次，这些字节却会在内存里挤掉 Postgres 还要用的热页；症状是「备份成功、查询变慢」，很难归因。
- **Direct I/O 是必要但不充分的一步**：开 `WALG_DIRECT_IO=true` 保护了缓存，却同时失去内核预读，在 RAID0 上让 128 KiB 的直读退化成「一次只有一块盘干活」，单 reader 从 8.5 GB/s 掉到 0.8 GB/s。
- **读大小要跟 stripe 宽度对齐**：每块成员盘给 256 个 4 KiB 块（1 MiB），4 盘就是 4 MiB。这不是调优项，是让阵列真正并行的前提。
- **reader 数量取决于瓶颈在 CPU 还是在设备**：有预读时 vCPU/2 就够；没有预读时设备利用率直接跟并发 reader 数挂钩，所以 dense NVMe 机型和 ≤2 vCPU 的小机器要用满 vCPU，其余仍用一半。
- **资源隔离要分三层做**：CPU 用 cgroup 的 `CPUWeight=25`（不是靠减少 reader）、内存把上传缓冲压到 RAM 的 5%、IO 靠 Direct I/O——三层各管一样资源，才不会互相拆台。
- **实测结论**：缓冲备份换出 40 GiB 热表、p99 抬到 4.7 倍基线并留下长尾；按 stripe 大小直读 + 生产 reader 配置 71 秒完成、零换出、p99 约 1.5 倍基线，CPU 还少约 14%。

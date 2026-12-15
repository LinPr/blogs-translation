# 负载越高反而越快：调优 Postgres 只读副本

> 原文标题：More load is faster: Tuning Postgres read replicas
> 原文链接：https://clickhouse.com/blog/tuning-postgres-read-replicas
> 发布日期：2026-11-21
> 原文作者：Colton Shepard

---

## 核心要点

- 只读副本延迟与吞吐呈 **U 形曲线**：默认配置下既有「没负载 → 等满 60 秒」的高延迟一头，也有「写太猛 → 归档上传跟不上」的另一头。
- 默认 WAL 段切换条件是 **16MB 或 60 秒**（先到者生效），所以低写入场景下副本最长会滞后整整一分钟——这不是故障，是设计。
- 一组相对安全的起点：`archive_timeout=5s` 与 `wal_retrieve_retry_interval=500ms`；中等负载下延迟约 **3 秒**，调优后可压到秒级。
- 继续下压很快见底：每次轮询本身要花约 **0.8s** 的 WAL-G 串行调用开销，把间隔调到 1 秒以下基本没有收益。
- 便宜不是白来的：2 秒的 `archive_timeout` 在同步 HA 下会把每 standby 的 WAL 传输推到约 **17MB/s**，两个 standby 一天超过 **1TB**。
- 无论怎么调，**基于 WAL 归档的方案都追不上流复制**；但 1–3 秒延迟对绝大多数读场景已经够用，且能规避流复制的几个已知坑。

## 导读

这篇讲一个听起来很反直觉的现象：只读副本延迟高，根因是写入负载太低。作者用 pgbench 加心跳表在一套 2 vCPU 的 ClickHouse Managed Postgres 上做了系统性测试，把「默认配置」「合理调优」「不太合理调优」三档的延迟与代价全部量化出来。读完你能拿到一张 U 形曲线的解释、一组可以直接抄的配置值，以及一个明确的上限判断——什么时候该停止调优，转而接受流复制的取舍。

---

有时候，最简单的问题才真的让人意外。最近，一位 ClickHouse Managed Postgres 的用户提到只读副本延迟异常高，我借机深挖了一下。很快我意识到，Postgres 有一大堆配置项我已经好几个大版本没测过了，而其中有些我以为的「常识」其实已经过时。希望下面这些内容也能让你有点意外。

只读副本是传统关系型数据库的经典支柱之一。如果你曾想把读流量和写流量分开，或者单纯想扩展读能力，大概都考虑过搭一个——我敢打赌本博客的大多数读者生产环境里都有一个。它的工作方式很简单：一个主库承接正常流量，把它所有的更新镜像到一个或多个只读副本，由副本服务那些不产生更新的流量。

搭法有几种。经典配置是**流复制**：变更（大致）实时推给副本，但它有一些我们不喜欢的缺点，我在文末列了出来。另一种流行做法——也是我们在 ClickHouse Managed Postgres 里选的默认方案——是利用我们本来就为备份收集的 WAL 来保持副本同步。它稍慢一些，而且因为没有流连接就无法使用 `hot_standby_feedback`，副本上的长查询会阻塞重放，直到查询完成或超时。但这个取舍我们乐意接受。

不幸的是，Postgres 在切换 WAL 段这件事上很讲究效率，这会带来一些意外行为。按我们出厂的默认配置，Postgres 每 16MB 变更或每 60 秒切换一次段，先到者生效。实践中我们发现这是个不错的默认值：中等负载的生产系统上，你通常只会看到几秒的副本延迟。原因是中度负载下变更很快就能攒到 16MB，多数时候你并不需要等；而且凡是有只读副本的环境，基线负载通常都不低。

问题出在低吞吐场景。如果没有多少写入流量进来，Postgres 就不会发这个变更，副本可能整整 60 秒都看不到更新。以我的经验，这通常在平台测试的早期阶段被发现，而我也不是第一次听到公司抱怨由此导致的副本变慢。要向人解释「系统慢是因为你压的负载不够」总是很尴尬，而我又喜欢搞清楚能把软件推到什么程度才坏，所以这事儿一出现，我就决定自己测一遍。

## 基线测试 {#baseline_tests}

我起了几个 ClickHouse Managed Postgres 测试实例，用 pgbench 模拟负载，然后开工。为了测副本延迟，我加了一个心跳工具：每 200ms 往主库写一行，同时在副本上持续轮询同一张表。我把硬件压得很小，方便真正把系统压到极限：一个主库加一个只读副本，各自是 i8g.large 实例，16GB 内存、2 vCPU、468GB 本地 NVMe SSD，跑 PG 18.6。测试进行到一半，我又加了 2 个 quorum 同步提交的 HA standby，以更贴近生产负载——这让吞吐下降约 10%，对副本延迟没有可测量的影响。这些测试里 WAL 生成速率最高达到 120MB/s（有 HA 时 105MB/s），所以尽管核数不多，副本机制承受的吞吐应该和繁忙生产环境相当。请注意，下图的「idle」确实包含针对心跳表的少量流量（约每 200ms 一次写），但 pgbench 负载为零。

第一个发现证实了那桩意外的成因：关于副本延迟的报告，确实是因为系统负载不够。出厂调优下的副本延迟相对吞吐呈 **U 形曲线**，吞吐极低和极高两端都会让延迟大幅飙升。中间那段甜点区，是数据来得足够快、WAL 段能立刻发出，但又不至于把任何环节压垮；U 形的右侧则来自归档上传开始落后。

![](https://clickhouse.com/uploads/postgres_replica_nov2026_image1_d589648c1a.png)

出门就还不错：12MB/s 的中等负载带来了约 3 秒的复制延迟，对多数场景够用了。确认它在生产里不会成问题是个好开头，但我们还能做得更好，而且我手上这套测试环境正急需一场高强度锻炼。

## 合理的调优 {#sensible_tuning}

与复制延迟相关的可调项不多，但有几个值得一提。16MB 的 WAL 段大小只能在建新库时用 `initdb --wal-segsize` 调整，或者在维护窗口里用 `pg_resetwal --wal-segsize` 改，对调优既有环境基本没用。下一个合适的候选是那个 60 秒间隔，由 `archive_timeout` 参数控制。它就是控制 Postgres 最多等多久之后无论如何都把段发出去，所以相关性拉满。

这里还有一个相关设置 `wal_retrieve_retry_interval` 也很关键。它控制 Postgres 在第一次没找到所需 WAL 段之后，重试之间等多久；从实际效果看，它更像一个**轮询间隔**。

我在几种模拟负载水平下试了一堆不同的值。这里我把 `wal_retrieve_retry_interval` 和 `archive_timeout` 放在一起看，因为在影响复制延迟这件事上它们实际干的是同一份活。

![](https://clickhouse.com/uploads/postgres_replica_nov2026_image2_9f3362f374.png)

有意思的是，调到太低之后收益就停了。限制在于每次轮询大约要花 0.8s 在 WAL-G 的串行调用上，所以调到 1 秒以下没什么意义。下面是一个构造出来的示例，拆解了时间通常花在哪里：

```shell
t+0.00  restored log file N              <- N fetched
t+0.20  Archive N+1 does not exist       <- wal-g call (not there yet)
t+0.45  restored log file N   (again)    <- Postgres re-fetches N from the archive
t+0.70  Archive N+1 does not exist       <- wal-g call
t+0.80  Archive 00000002.history ...     <- timeline check (recovery_target_timeline=latest)
        waiting for WAL ...              -> sleep wal_retrieve_retry_interval (5 s), repeat

```

之所以会重新取一遍，是因为 Postgres 不会把从归档恢复的段在本地留一份。如果请求下一个段时它还没被归档，或者 Postgres 因故取不到，它就会重新拉取并重读包含最后一条有效记录的那个段，然后再试下一个。我认为如果把 `recovery_target_timeline` 固定住、而不是用默认的 latest，那次 timeline 检查可以省掉；但那样副本就熬不过 HA failover，恐怕不值。

不幸的是，这确实带来一些不小的代价。在同步 HA 下，`archive_timeout` 会增加网络开销，跨 AZ 的 HA 配置可能相当贵。每 `archive_timeout` 就往每个 standby 发 16MB，日积月累很可观：2 秒的 `archive_timeout` 对应 17MB/s，两个 standby 一天就超过 1TB。只读副本也会有副作用：每一次错过的轮询都会从对象存储重新下载并解压上一个段。

副本 CPU 的上升也比我预期多。副本只有 2 vCPU，所以测试里的相对影响被不现实地放大了。据我所见，CPU 负载几乎完全由轮询频率驱动——每次轮询都强制一次重新拉取和解压，而且这基本是固定成本，与实例规格或数据量无关。在更接近真实的 8 核以上生产级系统上，这部分负载开销应该会淹没在背景里。可惜这个项目里我没时间验证。

![](https://clickhouse.com/uploads/postgres_replica_nov2026_image3_5252c21ac9.png)

## 不太合理的调优 {#less_sensible_tuning}

在找其他改进空间时，我发现 `archive_timeout` 只接受整数参数，所以往 1 秒以下调不现实。后来我意识到 Postgres 有个小巧的机制可以强制切到新的 WAL 文件：`pg_switch_wal()`。我开始用各种极短间隔循环调用它，得到了更有意思的结果。下图把之前的值一并放进来对比：

![](https://clickhouse.com/uploads/postgres_replica_nov2026_image4_da92d33a5a.png)

这实际上并没有好到值得的地步。每个段都要付自己的 WAL-G 拉取开销，所以间隔越短，这份开销吃掉的时间就越多。它也解释了为什么 WAL 切换太激进时 p99 会比 p50 差那么多：任何变慢或失败都会造成段的连锁积压。

切换循环对开销的影响也很明显。每次强制 WAL 切换，主库都要给每个 HA standby 发一个 16MB 的段，如果有跨 AZ 或跨云流量，很快就会堆起来。循环运行时主库吞吐下降约 15%，这是个相当显著的取舍。

下一个越来越不合理的尝试，是开点脑洞去对付 WAL-G 的开销。大量时间花在等 WAL-G 为每一次拉取启动一个全新进程上，而我其实不必如此。这些机器上本来就跑着 WAL-G daemon，所以我可以借助这一点，用一行配置：

```shell
restore_command = '/usr/bin/walg-daemon-client /tmp/wal-g wal-fetch %f %p'
```

这每次拉取能省约 55ms（命中时）和约 85ms（未命中时），如下图所示，在 250ms 的切换循环上这个收益真的累加起来很可观。在 1 秒间隔上有帮助但没那么显著，其他情况基本没意义。在重放路径上增加外部依赖在生产环境当然不是好主意，但看看能把这类东西推到多远挺有意思：

![](https://clickhouse.com/uploads/postgres_replica_nov2026_image5_536ae6a287.png)

总之，这一天没白干。最后还有一件事要确认：所有这些归档传输调优，跟直接用流复制比到底如何？

![](https://clickhouse.com/uploads/postgres_replica_nov2026_image6_24149633ee.png)

唉，还是没赢。好的一面是我们不需要赢。一两秒、两三秒的复制延迟对绝大多数场景已经足够，而流复制有几个众所周知的缺点，让我们没法把它设成默认选择。

- `hot_standby_feedback` 参数可能导致主库上的 VACUUM 无法清理副本仍需要的、刚死掉的行。
- 复制槽卡住或堆积会把磁盘填满，除非设置了 `max_slot_wal_keep_size`，否则会造成主库宕机。
- 复制开销会给主库增加负载。多数用只读副本的人本来就是为了缓解资源紧张，这反而伤到最需要副本的那批人。
- HA failover 容易出岔子，很容易搭出一套 failover 时把副本搞坏的配置。

我们确实把流复制用于 HA standby：那里没有读活动，硬件与生产保证一致，能有效抵消上述缺点，而亚秒级延迟对缩短停机时间很关键。

> 💡 **译注**：为什么「多给点负载反而更快」不是 bug？因为基于归档的复制是**按段**粒度的：只有当 WAL 段被切换并上传，副本才可能拿到新数据，而切换条件一个是写满 16MB（快），一个是超时 60 秒（慢）。空载系统永远走不到第一个条件，于是延迟就等于 `archive_timeout`。这也解释了为什么这类问题总在压测早期暴露——此时负载恰好落在 U 形的左端。

{{< figure src="/images/posts/clickhouse/blog-0888-tuning-postgres-read-replicas/01-flow.svg" caption="基于归档的复制路径：主库写满 16MB 或超过 archive_timeout 才切换 WAL 段，上传对象存储后副本轮询拉取、重放；每一环都可能是延迟来源。" >}}

## 总结

- **U 形曲线是理解这件事的关键**：延迟不由「配置好坏」决定，而由「负载落在曲线的哪一段」决定；左端是 `archive_timeout` 在主导，右端是归档上传在拖后腿。
- **先确认自己在曲线哪一侧再调参**：空载环境上报「副本延迟 60 秒」时，正确动作通常是加负载或调小 `archive_timeout`，而不是去查网络和磁盘。
- **可抄的起点**：`archive_timeout=5s` + `wal_retrieve_retry_interval=500ms`；低于 1 秒基本无收益，因为单次 WAL-G 拉取就有约 0.8s 的固定开销。
- **预算要算网络而不是只算 CPU**：同步 HA 下 `archive_timeout` 直接换算成出网/跨 AZ 流量，2 秒的配置在两个 standby 上就是每天 1TB 量级。
- **别在生产里学作者「不太合理」的那几招**：`pg_switch_wal()` 循环让主库吞吐掉约 15%，把 WAL-G daemon 挂进 `restore_command` 则在重放路径上增加了外部依赖。
- **接受上限**：归档方案打不过流复制，但 1–3 秒已经覆盖多数读场景；流复制的那几个坑（`hot_standby_feedback` 阻塞 VACUUM、复制槽撑爆磁盘、复制开销反噬主库、failover 弄坏副本）才是它不做默认值的真正原因。

一句话概括：只读副本慢，先看负载——它是这套归档式复制里唯一能让你白等 60 秒的东西。

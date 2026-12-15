# Open House NYC 上的 Postgres

> 原文标题：Postgres at Open House NYC
> 原文链接：https://clickhouse.com/blog/postgres-at-open-house-nyc
> 发布日期：2026-10-13
> 原文作者：Sai Srirampur and Kaushik Iska

---

## 核心要点

- 主线是「**事务交给 Postgres，分析交给 ClickHouse，作为一套集成栈**」；同一周内连发三项：WalShadow 私有预览、ClickHouse Managed Postgres 的 GCP 私有预览、`chdb` Postgres 扩展。
- WalShadow 从**物理 WAL**（与 Postgres 流复制备库读的是同一条流）解码复制，绕开逻辑复制槽：8 vCPU 实例上延迟约 **200ms**（PeerDB 约 10s，原生物理备库约 50ms），吞吐约 **30 万行/秒**（PeerDB 约 12 万）。
- WalShadow 靠一个**只有 schema 的影子 Postgres 实例**跟踪 catalog 变化，使 `ADD COLUMN`、`RENAME COLUMN`、`DROP COLUMN`、`CREATE TABLE` 能自动流过，效果上让 ClickHouse 成为一个分析型物理备库。
- WalShadow 只支持 Postgres 17 和 18；Managed Postgres 上的托管版之所以独占，是因为它需要物理 WAL 访问权，而多数托管 Postgres 服务不暴露这一层。
- 交易的演示里，4.5–5 万笔/秒时 WalShadow 让 ClickHouse 落后不到 **400ms**；10 倍突增下，WalShadow 链路 **500ms 内**报出异常，ClickPipes 链路用了 **15 秒以上**。
- `chdb` 扩展把可嵌入的 ClickHouse 引擎接进 Postgres：`chdb_query()` 加 `chdb_hook`（扩展 `COPY` 读写 S3/GCS/Azure/HDFS/HTTP），在 NYC Taxi 导入基准里是四个扩展中最稳定的，两个 DuckDB 系扩展慢 **2–3 倍**。

## 导读

这是一篇活动回顾，但内容比一般的会场速记实：它把 ClickHouse 在 Open House NYC 上讲的 Postgres 故事完整拆成四块——为什么 Postgres + ClickHouse 成了默认数据栈、Managed Postgres 做了什么、WalShadow 为什么能比逻辑复制快一个数量级、以及 `chdb` 怎么把 ClickHouse 塞进 `COPY`。最有信息量的是两组对比数字：物理 WAL 与逻辑解码的延迟差、以及同样的 10 倍流量突增下两条链路发现异常的时间差。读完你能判断 WalShadow 的适用边界在哪，也能理解「ClickHouse 变成分析型物理备库」这句话到底改了什么。

---

上个月，我们登上了 [ClickHouse Open House NYC](https://clickhouse.com/openhouse/nyc-2026) 的舞台，分享我们一直在构建的东西：**事务用 Postgres，分析用 ClickHouse，合成一套集成栈。** 对团队来说那是忙碌的一周：[WalShadow 进入私有预览](https://clickhouse.com/blog/introducing-walshadow)，[ClickHouse Managed Postgres 的 Google Cloud 私有预览](https://clickhouse.com/blog/postgres-managed-by-clickhouse-gcp-private-preview)开放，还[发布了 `chdb` Postgres 扩展](https://clickhouse.com/blog/introducing-chdb-postgres)。

## 主题演讲中的 Postgres {#postgres_in_the_open_house_keynote}

在开场主题演讲的舞台上，我们讲了 Managed Postgres 的故事，介绍了 [WalShadow](https://github.com/ClickHouse/walshadow)，然后在一波高强度写入下做了现场演示。下面是我们在台上分享的内容，以及围绕它发布的东西。

[观看我们 Open House NYC 主题演讲的片段](https://www.youtube.com/watch?v=w31j77m-zm8&t=1442s)（从 24:02 开始）。

（原文此处嵌入一段 YouTube 视频：<https://www.youtube.com/embed/w31j77m-zm8?start=1442>）

## Postgres 与 ClickHouse，一起用 {#postgres_and_clickhouse_together}

我们从一种反复见到的模式讲起。团队把应用建在 Postgres 上，然后随着数据量增长拖慢看板和分析查询，再加上 ClickHouse。Postgres 负责事务，ClickHouse 负责分析，各自做自己被造出来要做的事。成千上万家公司跑的就是这套栈。

![](https://clickhouse.com/uploads/openhousenyc_oct2026_image1_363eec1e27.png)

这条路本身不新。新的是 AI 原生公司走完这条路的速度。我们从一千多家使用 Postgres ClickPipes 的 AI 原生客户中抽样了十家，发现他们的数据量在短短六个月内增长了 **1,000% 以上**。他们撞上分析天花板的速度比我们见过的任何其他客户类别都快，于是对「同时扛住事务负载与分析负载」的顶级方案产生了需求。

把这两个数据库连起来，对我们来说也是私人故事。我们联合创办了 PeerDB，目的就是让 Postgres 到 ClickHouse 的数据复制变简单。ClickHouse 在 2024 年[收购了 PeerDB](https://clickhouse.com/blog/clickhouse-welcomes-peerdb-adding-the-fastest-postgres-cdc-to-the-fastest-olap-database)，今天 PeerDB 驱动着 ClickPipes 里的 Postgres CDC 连接器，一千多家客户在用。

## ClickHouse Managed Postgres {#clickhouse_managed_postgres}

这就是 [ClickHouse Managed Postgres](https://clickhouse.com/cloud/postgres) 背后的想法：我们现在在 ClickHouse Cloud 里同时运行这套栈的两侧，并让它们原生协同。主题演讲里我们聚焦三件事：

- **Postgres 跑在本地 NVMe 存储上。** 磁盘物理挂在 VM 上，事务负载性能提升 2 到 10 倍，同时具备跨可用区高可用（最多两个备库）、备份、只读副本、Prometheus 端点、Terraform 和 ClickHouse Agents。
- **原生 CDC 进 ClickHouse。** 几次点击就能把表从 Postgres 同步到 ClickHouse，不用自己搭、自己运维管道。
- **[pg_clickhouse](https://github.com/ClickHouse/pg_clickhouse)。** 一个开源扩展，让你能从 Postgres 查询 ClickHouse，于是应用可以用单一的 Postgres 接口同时覆盖事务与分析。

## WalShadow：从物理 WAL 做到亚秒级复制 {#walshadow_sub_second_replication_from_physical_wal}

接着是重头发布。在此之前，把 Postgres 复制进 ClickHouse 的标准做法是 ClickPipes 或 PeerDB，两者都建在 Postgres 逻辑复制之上。[WalShadow](https://clickhouse.com/blog/introducing-walshadow) 走了另一条路。

![](https://clickhouse.com/uploads/openhousenyc_oct2026_image2_1468b04f40.png)

WalShadow 是一个开源引擎，从**物理 WAL**——也就是 Postgres 流复制备库消费的同一条流——把 Postgres 复制进 ClickHouse。它不让源库通过逻辑复制槽去解码变更，而是在源库之外解码 WAL，构造 ClickHouse 原生的 block，再并行插入。一个只含 schema 的影子 Postgres 实例跟踪实时 catalog，于是 `ADD COLUMN`、`RENAME COLUMN`、`DROP COLUMN`、`CREATE TABLE` 这类 schema 变更都能流过。实际效果是，ClickHouse 成了一个分析型物理备库。

这一项对我们来说五味杂陈，因为台上展示的基准比较的正是 WalShadow 和 PeerDB——我们自己做的项目。在 8 vCPU 的普通实例上：

- **延迟：** 从 Postgres 提交到 ClickHouse 可见约 **200ms**，PeerDB 约 **10 秒**。作为参照，一个原生 Postgres 物理备库约 **50ms**。
- **吞吐：** 约 **30 万行/秒**，跟得上源库的插入速率。PeerDB 大约是 **12 万**。

完整方法学在[发布文章](https://clickhouse.com/blog/introducing-walshadow)里。

有两种方式可以试：

1. **开源。** [GitHub 仓库](https://github.com/ClickHouse/walshadow)里有 Docker 快速上手、架构文档和基准测试工具，你可以自己复现这些数字。它支持 Postgres 17 和 18。
2. **ClickHouse Managed Postgres 上的私有预览。** 完全托管的体验，几次点击即可搭好。它只在 ClickHouse Managed Postgres 上提供，因为 WalShadow 需要访问物理 WAL，而大多数托管 Postgres 服务不暴露这一层。由于我们同时运营这套栈的两侧，可以直接把它接到 Postgres 的复制层。[报名私有预览](https://clickhouse.com/cloud/postgres/walshadow)。

> 💡 **译注**：为什么「读物理 WAL」能快一个数量级？逻辑复制要求源库在 backend 里把 WAL 记录**解码**成逻辑行变更（tuple 级、带列名、要走系统目录翻译、要维护复制槽以保留 WAL），这部分 CPU 和延迟都压在主库上，而且解码是单线程按序推进的。WalShadow 把解码搬到源库之外，主库只需像对待普通备库那样把 WAL 流出去——也就是把「主库的额外工作」换成了「几乎为零」，同时把「必须等逻辑槽确认」换成了「并行插入」。代价是它只能对**物理格式**做文章，所以必须跟着 Postgres 主版本走（只支持 17、18），也必须拿到物理 WAL 的访问权（因此托管版只能在自家 Managed Postgres 上做）。

### 演示

随后 Kaushik 演示了 WalShadow 跑在 ClickHouse Managed Postgres 上。那个演示实例在过去一小时里处理了大约 **1.7 亿**个事务，接近每秒 **5 万**，CPU 占用不到 **50%**。内置的 Query Insights 由开源扩展 [pg_stat_ch](https://github.com/ClickHouse/pg_stat_ch) 驱动，把逐查询的统计流式送进 ClickHouse。

现在点「Sync to ClickHouse」会看到两个选项：ClickPipes（对 RDS 和其他 Postgres 提供商仍然有效），或者面向 Managed Postgres 的 WalShadow。用 WalShadow 时，主库上不需要配置 publication 或逻辑复制槽。你挑表和列，选「初始加载 + CDC」或「仅 CDC」，然后启动。

既然我们在纽约，场景就设成交易平台：Postgres 接单，ClickHouse 跑那些用来发现市场操纵的微聚合。在每秒约 4.5 万到 5 万笔时，WalShadow 让 ClickHouse 的落后保持在 **400ms** 以内。然后 Kaushik 触发了一次模拟的操纵突发，负载 10 倍。WalShadow 供数的链路在 **500ms 内**标出了异常，ClickPipes 供数的那条用了 **15 秒以上**。当每一秒的欺诈都在烧钱时，这个差距是有意义的。

想看得更近一点？这里是我们的 WalShadow 发布视频：

（原文此处嵌入一段 YouTube 视频：<https://www.youtube.com/embed/RK0yBeK2OPw>）

## Google Cloud 上的 ClickHouse Managed Postgres（私有预览） {#clickhouse_managed_postgres_on_google_cloud}

在 AWS 上线以来我们被问得最多的问题之一是「什么时候能在 Google Cloud 上跑？」现在可以了。[ClickHouse Managed Postgres 已在 GCP 上进入私有预览](https://clickhouse.com/blog/postgres-managed-by-clickhouse-gcp-private-preview)。

还是同一个服务：Postgres 跑在 [GCP Local SSD](https://cloud.google.com/compute/docs/disks/local-ssd) 上，通过同区域的 ClickPipes 原生 CDC 进 ClickHouse Cloud，加上 pg_clickhouse，全部在 Google Cloud 内部。这意味着事务数据和分析数据之间没有跨云跳转。你可以在 ClickHouse Cloud 运行的所有 GCP 区域部署，用控制台、OpenAPI、Terraform（`cloud_provider = "gcp"`）或 `clickhousectl` 来创建。

如果你是从 Cloud SQL 或 AlloyDB 过来，[Postgres 到 Postgres 的 ClickPipes](https://clickhouse.com/blog/clickpipes-postgres-to-postgres)提供了一条低停机迁移路径，我们的团队会和预览客户一起动手做。我们把预览控制得很小，所以请[加入 GCP 等候名单](https://clickhouse.com/cloud/postgres#gcp-waitlist)。

## chdb Postgres 扩展：从云存储快速导入 {#chdb_postgres_extension}

第三个发布面向所有从对象存储往 Postgres 里灌数据的人。[chdb 扩展](https://clickhouse.com/blog/introducing-chdb-postgres)把 [chDB](https://clickhouse.com/docs/chdb)——那个可嵌入的 ClickHouse 引擎——带进了 Postgres 的导入导出。

它分两块交付：一个是带 `chdb_query()` 函数的 `chdb` 扩展，另一个是 `chdb_hook` 模块，后者扩展 `COPY`，使其能从 S3、Google Cloud Storage、Azure Blob Storage、HDFS、HTTP 和本地文件读写：

```sql
LOAD 'chdb_hook';
COPY times FROM 's3://datasets-documentation/my-test-bucket-768/some_prefix/some_file_1.csv';
```

因为建在 ClickHouse 上，它能读写一大堆 [ClickHouse 格式](https://clickhouse.com/docs/reference/formats/index)，包括 Parquet、Avro、ORC、Arrow 和 Protobuf。

在我们从 S3 导入 NYC Taxi 数据集的基准里，它是我们测试的四个扩展中最稳定的，而两个基于 DuckDB 的扩展在 CSV、JSON 和 Parquet 上要慢 **2 到 3 倍**。chdb 在一个短命的辅助进程里跑引擎，而不是跑在 Postgres backend 内部，所以它只在命令执行期间占用资源。

它在 [GitHub](https://github.com/ClickHouse/pg_chdb) 上开源，并在 ClickHouse Managed Postgres 上随 pg_clickhouse 一起提供。

## 接下来 {#whats_next}

尤其是 WalShadow，引发了不少很好的讨论，包括被 [Postgres Weekly #665](https://postgresweekly.com/issues/665) 收录。

就像我们在台上说的，WalShadow 是走向统一 Postgres 与 ClickHouse 的一大步，但不会是最后一步。我们的目标没变：世界级的 Postgres，与 ClickHouse 原生集成，让你在一套数据栈里同时拿到 OLTP 与 OLAP 的好处。

非常感谢来到 Open House NYC、停下来跟我们聊 Postgres 的每一位，也感谢把这一天安排得如此顺畅的活动团队。下一场见！

---

## 立即上手 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你自己的数据上表现如何？几分钟就能在 ClickHouse Cloud 上开始，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-2584-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=2584)

---

## 总结

- **这次发布的重点不是单个产品，而是「一套栈的两个半边都由同一家运营」。** Managed Postgres 让事务侧归 ClickHouse 托管，才使 WalShadow 能直接接进 Postgres 的复制层——这在别人的托管 Postgres 上做不到，因为拿不到物理 WAL。
- **WalShadow 与 PeerDB 不是替代关系，而是按源库类型分工。** RDS 等只给逻辑复制的环境继续用 ClickPipes；自家 Managed Postgres 上可选 WalShadow。UI 里两个选项并存正是这个意思。
- **延迟从 10 秒降到 200ms，代价是绑死主版本。** 物理 WAL 格式随 Postgres 大版本变化，所以目前只支持 17、18；升级 Postgres 主版本前要先确认 WalShadow 已跟进，否则复制会断。
- **schema 变更能自动流过，靠的是那个只含 schema 的影子实例。** 它不是可选项而是设计核心：没有它，物理 WAL 解码出的行变更无法映射到 ClickHouse 的列名与类型。
- **「500ms vs 15 秒」这个对比要看清前提。** 它是 10 倍流量突增下的异常发现时间，不是稳态延迟。稳态下公布的数字是 WalShadow 落后 400ms 以内；原文没有给出同一场景里 ClickPipes 的稳态数值。把这类数字搬进自己的容量规划时，先确认测试的突增形态是否与你的一致。
- **`chdb` 的价值在格式覆盖面，而非绝对速度。** Parquet、Avro、ORC、Arrow、Protobuf 都能直接 `COPY`，且引擎跑在短命辅助进程里不常驻内存——对偶尔做一次大导入的 Postgres 来说，这比常驻扩展更划算。

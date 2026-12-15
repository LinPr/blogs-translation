# OLTP 很贵，你可以用 ClickHouse 分担

> 原文标题：OLTP is expensive, you can ClickHouse it.
> 原文链接：https://clickhouse.com/blog/oltp-is-expensive-you-can-clickhouse-it
> 发布日期：2026-10-15
> 原文作者：Andrey Chudnovskiy

---

## 核心要点

- 写路径的成本结构决定了 OLTP 的单价：改约 **100 字节**的行数据，Postgres 要动好几个 8 KB 的堆页与索引页，最终落盘几十 KB 的 WAL、full-page image 与页刷写。
- 沉淀数据仍然按活跃数据的价格付钱——列存压缩通常把数据集压到 **1/10–1/30**，同等 ClickHouse Cloud 配置的基础设施成本约为 Postgres 的 **1/5**。
- 读侧差距更大：聚合与分析查询的单价约低 **100 倍**，靠的是为分析设计的索引结构、更简单的并发模型，以及不与写入争抢缓存。
- 代价只有两条：单行读要几百毫秒重建整行，读可能看到约 **1 秒**前的旧值；对已经不再变的数据，这两条基本无关痛痒。
- ClickHouse Cloud 上的组合是本地 NVMe 的 Managed Postgres + **WalShadow**（毫秒级原生 CDC）+ `pg_clickhouse` FDW，应用不用改协议就能吃到 ClickHouse 的经济性。
- 2026 年 agentic AI 带来的数据量与查询量增长，把「几十 TB 事务数据」这个门槛提前了，早几年需要换引擎的规模现在成了常态。

## 导读

这篇文章讨论的是一种新的应用模式：把 Postgres 里已经沉淀下来的那部分数据卸到 ClickHouse，而不是把整个数据库换掉。文章先把 Postgres 为了 ACID 在每次读写上付出的成本拆开算清楚，然后指出大多数业务数据只在很短的时间窗口内被频繁修改，之后就一直只读——却仍然按 OLTP 的价格付费。接着给出冷热分层后的读写分工、ClickHouse 侧的取舍（单行读慢、最终一致），最后落到 ClickHouse Cloud 上 Postgres + ClickHouse 的具体拼装方式。读完你能判断自己的数据集里有多大比例其实早就不该付 OLTP 的账。

---

## 摘要 {#summary}

本文探讨一种新的应用模式——把更多的 Postgres 数据卸到 ClickHouse。随着数据规模增长，这能为你的应用带来数量级更好的单位经济性。

我们先看一个像 Postgres 这样的在线事务处理（OLTP）数据库在每次写入和读取时到底做了什么，以及为了保持事务符合 ACID 它承担了哪些成本。然后我们会展示，如何对那些不需要这些成本的数据和查询停止付费。

![](https://clickhouse.com/uploads/oltp_oct2026_postgres_clickhouse_matrix_863a16d405.png)

## 上一次数据集爆炸 {#the_last_time_the_datasets_exploded}

回到 2000 年代，Web 与移动的爆发让系统需要处理的数据集规模呈指数增长。当时许多高速成长的公司转向 NoSQL 数据库来换取可扩展性与效率，而这两点是当时的 SQL 数据库给不了的。

在随后的几年里，操作型数据库的可扩展性问题被解决了。随着云的发展，最新的系统能在单写入节点的开源 PostgreSQL 部署上提供几十 TB 的容量；一些闭源分支在不牺牲 OLTP 保证的情况下把存储扩展到 100 TB 以上。而 Spanner 以及分片的 MySQL/Postgres 让 web 级公司能在全球范围获得事务一致性。

可扩展性的提升伴随着一张昂贵的云基础设施账单。基于 OLTP 引擎的系统最好情况下也只是线性扩展：你为 Postgres 付 N 倍的钱，就拿到最多 N 倍的存储和处理能力。借助 ClickHouse Managed Postgres 基于 NVMe 的架构，你能在事务吞吐上拿到更好的倍数。但数据规模爆炸时，计算和存储成本依然是线性增长的。

到了 2026 年，得益于 agentic AI 的热潮，数据规模和查询量比以往任何时候都涨得更快，正处于周期更早阶段就会触及的几十 TB 事务数据量——这对快速变化的公司提出了更好的经济性要求。

我们可以像 2000 年代的 web 公司那样，到传统 OLTP 的框框外面去找答案。

## 你的 PostgreSQL 账单为什么这么高 {#why_is_your_postgresql_bill_high}

*这里用 PostgreSQL 是因为它是新应用最流行的 OLTP 数据库。其他操作型数据库系统的机制非常类似。*

PostgreSQL 对它写入和读取的所有数据保证四项基本事务属性：原子性、一致性、隔离性和持久性（ACID）：

* **原子性（Atomicity）：** 一个事务的所有改动要么全部生效，要么全部不生效。
* **一致性（Consistency）：** 每个事务结束后数据库处于合法状态，所有约束都满足。
* **隔离性（Isolation）：** 并发事务互不干扰；每个事务表现得像独自运行。
* **持久性（Durability）：** 已提交的改动在进程崩溃和实例故障后仍然存在。

在成千上万个事务并发运行时，为复杂的多行事务保证 ACID 是个难题。Postgres 用几种机制解决它，而每一种机制都会给每次写入增加工作量：
为了持久性，它在确认每个 `COMMIT` 之前把事务的预写日志（WAL）记录刷到磁盘。为了隔离性，它使用 MVCC：更新从不原地修改一行，而是写入该行一份完整的新物理副本，把旧副本留作死元组，直到 `VACUUM` 回收。而为了让写入之后紧接着的读取能看到新数据，每次插入或更新还会修改所有受影响的索引项。

把这些加起来，放大的倍数相当陡峭：为了改动约 100 字节的行数据，Postgres 会修改缓冲池里好几个 8 KB 的堆页和索引页，最终向磁盘写入几十 KB 的 WAL、full-page image 和页刷写。

这还只是写路径。当系统完整支持 ACID 时，数据格式也是为此构建的，读也就带上了额外成本：

- **存储大小：** Postgres 把每个元组保存在未压缩的 8 KB 页里。早已沉淀、极少被读的数据，存储成本和每秒都在更新的行一样贵。
- **读 I/O：** 每次读一行都会加载整个元组（含所有列），外加定位它的索引页。一旦数据超出内存，这些 8 KB 页就会不断把彼此挤出缓存，于是越来越多的读走向磁盘。
- **索引放大：** 任何不按主键的查找都需要索引，因为在规模上来之后全表扫描太贵。Postgres 在写事务内更新每一个索引，这会拖慢写入，并成倍放大存储与 vacuum 成本。

下面是数据集超过内存缓冲后，PostgreSQL 读写放大的简化视图：

<video autoplay="1" muted="1" loop="1" controls="1">
  <source src="https://clickhouse.com/uploads/oltp_oct2026_image2_eadf7ff337.mp4" type="video/mp4" />
</video>

> 💡 **译注**：这里的关键不是「Postgres 写得慢」，而是它把成本花在了别处。WAL 先落盘、MVCC 写整行新副本、写事务内更新全部索引——这三件事都是为了「随时崩溃都不丢已提交数据」和「并发事务互不干扰」这两个承诺必须付的保险费。当一行数据一年只被读一次、再也不会被改，这份保险费就白交了。分层的判断依据因此不是「表大不大」，而是「这行数据还会不会变」：只要不再变，ACID 里最贵的 A、I、D 三项就没有服务对象。

## 分布式 Postgres 也帮不上忙 {#distributed_postgres_won_t_help}

共享存储和分片系统的设计目标是随数据规模与负载线性扩展。

对于一个分片的 PostgreSQL 系统，只要在 schema 上做些投入，你确实可以在持续加钱的同时获得接近线性的数据规模和事务能力扩展。

在真实世界里，由于额外的协调成本和偶发的跨分片多阶段提交，大多数应用得到的是收益递减。共享存储方案会带来更多基础设施成本，因为分布式系统里需要有更多部件承担冗余。这些额外成本随后靠存储侧激进的多租户打包来摊薄。

即便把额外优化和更便宜的对象存储都算进来，对生产负载而言，这些系统通常还是比简单的开源部署更贵。

## 大多数数据早就不变了，它的 OLTP 账单却没停 {#most_data_stops_changing_its_oltp_bill_doesn_t}

不同业务领域里的许多应用，对「活跃变化的数据」和「已沉淀的数据」区别对待。活跃状态和近期行被频繁用于写新事务、被用户和集成系统读取。而在某个时间窗口或活跃度标准过去之后，数据基本变成只读，访问频率很低，但仍需要保留。

以下是几个不同业务应用领域的例子：

- 上一个账单周期之前的财务交易，为低频访问或审计而保留
- 超过退货窗口的零售订单变成只读，但仍需支持历史视图
- 社交动态在可修改窗口过去之后，仍可供浏览
- 已停用客户的租户元数据变成只读

在所有这些例子里，数据一旦从「频繁变更」进入「沉淀」状态，对 ACID 的需求就消退了。然而只要它还留在 OLTP 存储里，相关成本就一直存在。

## Postgres 负责写，ClickHouse 负责记住 {#postgres_writes_clickhouse_remembers}

ClickHouse 是一个 SQL 数据库引擎。你的应用需要一个数据库来跑的任何 SQL 负载，它都能处理。

ClickHouse 没有针对高频 ACID 事务做优化，而这彻底改变了经济性：

* **存储：** 列式压缩通常把数据集缩到 1/10–1/30。
* **基础设施：** Postgres 方案依赖大容量高性能磁盘或层层缓存，成本约为同等 ClickHouse Cloud 配置的 5 倍。
* **索引：** 索引在后台针对大批行构建，因此每条记录更新索引消耗的 CPU 少几个数量级。
* **聚合：** 汇总与分析查询的运行成本约低 100 倍，这得益于为分析专门构建的索引结构、更简单的并发模型，以及不与写入争抢缓存。

代价是：

* **单行读更慢：** 从列数据重建一整行可能要几百毫秒。
* **最终一致性：** 读可能看到大约 1 秒之前的旧值。

很少有应用能对正在频繁变化的数据接受这一点。但数据一旦沉淀，为什么还要为了让它们随时可被更新——而那些更新永远不会来——多付 5–10 倍？

具体这样做：

- 写入和新鲜行读取留在 Postgres。
- ClickHouse 承接沉淀数据的读取、大多数需要聚合的查询，以及偶发的写入。
- 对两个数据层来说，ClickHouse 都为实时分析查询和数据仓库提供了最好的经济性。

额外好处：更少的索引、更轻的维护，意味着更低的 PostgreSQL 计算成本。

![](https://clickhouse.com/uploads/oltp_oct2026_image3_0bf6200a86.png)
*（Janitor AI 的 CEO 在 CH South Bay Meetup 上分享把沉淀数据卸到 ClickHouse 的成功经验）*

用两个数据库构建应用、保持数据同步、同时把系统复杂度控制住，是件有挑战的事。ClickHouse Cloud 就是为了让这件事变简单而构建的。

{{< figure src="/images/posts/clickhouse/blog-0710-oltp-is-expensive-you-can-clickhouse-it/01-flow.svg" caption="冷热分层后的读写路径：活跃行仍在 Postgres 里承受 WAL 与 MVCC 的成本，沉淀下来的数据经 CDC 进入列存，按列压缩并按批建索引。" >}}

## ClickHouse Cloud 上的 Postgres + ClickHouse {#postgres_clickhouse_on_clickhouse_cloud}

我们在 ClickHouse 的使命，是为分析负载和事务负载都提供一流的性价比。

{{< figure src="/images/posts/clickhouse/blog-0710-oltp-is-expensive-you-can-clickhouse-it/02-layers.svg" caption="统一 OLTP+OLAP 栈的四层：Postgres 协议作为接入面不变，NVMe 的 Managed Postgres 承担事务，WalShadow 把 WAL 变更毫秒级送进列存，ClickHouse 承接分析。" >}}

ClickHouse Cloud 上的统一 OLTP+OLAP 栈经过优化，以最大化 Postgres 与 ClickHouse 各自的强项，并提供无缝的集成体验：

- 面向 Postgres 数据的本地 NVMe 存储，为 OLTP 负载带来 2 倍到 10 倍更快的事务和更高吞吐。
- WalShadow——我们最新的原生 CDC 选项，能在毫秒级把数据复制到 ClickHouse，且不牺牲 Postgres 的性能与稳定性。
- `pg_clickhouse` 是 Postgres 上同类最佳的 FDW。你的应用可以继续使用 Postgres 协议，同时解锁 ClickHouse 的经济性，省下前期的工程成本。

你今天就可以在 ClickHouse Cloud 上构建这个模式，把服务沉淀数据的成本降低一个数量级。路线图上的下一步是全托管的体验，由我们替你把沉淀数据卸载到 ClickHouse。

来试试吧！

---

## 今天就开始使用 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟内即可开始使用 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-2663-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=2663)

---

## 总结

- **成本结构决定分层依据。** Postgres 的每次写入都要为原子性、隔离性、持久性支付 WAL 刷盘、整行新副本、全索引更新三项开销；数据一旦不再变更，这三项开销就没有对应的收益，这才是把它挪走的理由。
- **分层的效果是数量级的。** 列存压缩 10–30 倍、基础设施成本约 1/5、聚合查询单价约 1/100，三个乘起来才是「卸掉沉淀数据」的完整账本，单看压缩比会低估收益。
- **代价要诚实记账。** 单行读几百毫秒、读可能看到约 1 秒前的旧值——这两条决定了哪些表能挪、哪些不能。还在被高频点查的表不适合挪。
- **分布式 Postgres 不是这个问题的答案。** 分片能拿到接近线性的扩展，但要付跨分片提交的协调成本；共享存储靠多租户打包摊薄冗余开销，对生产负载通常仍比简单开源部署贵。
- **落地路径已经很短。** Managed Postgres 的 NVMe 本地盘、毫秒级的 WalShadow CDC、以及让应用不必改协议的 `pg_clickhouse` FDW，三条加起来把「双库同步」这件难事变成本平台内部的环节。

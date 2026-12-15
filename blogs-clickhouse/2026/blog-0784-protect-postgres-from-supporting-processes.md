# 你的 Postgres 服务器上还跑着什么，又靠什么阻止它把数据库拖垮？

> 原文标题：What else runs on your Postgres server, and how do we stop it from taking the database down?
> 原文链接：https://clickhouse.com/blog/protect-postgres-from-supporting-processes
> 发布日期：2026-08-21

---

## 核心要点

- 一台托管 Postgres 的 VM 上除数据库外还跑着 PgBouncer 实例、备份 agent、metrics exporter、本地 Prometheus、日志采集器和若干 watchdog 定时器，**每一个都在数据库的故障模型里**。
- Postgres 只有一个特别强的边界：`shared_buffers` 分配在启动时预留的 huge pages 里，别的进程吃不掉它；但页缓存、backend 工作内存、连接状态都来自全机共享池。
- ClickHouse Managed Postgres 把四个 Go 服务、Prometheus、WAL-G、`postgres_exporter`、`node_exporter` 放进**同一个 cgroup v2 slice**（systemd 的 `MemoryHigh`/`MemoryMax` 写入 `memory.high`/`memory.max`），每个 Go 服务再带一个 `GOMEMLIMIT`，预算之和**低于** `memory.high`，形成三级防线。
- Postgres 的内存在**独立 cgroup** 中计费，所以支撑服务 cgroup 的 `memory.max` 事件不会选中 Postgres 进程。
- 磁盘写满时 watchdog 会 kill 会话来降低写入压力，但 `replication` 与 `monitoring` 两个用户名被**豁免**，保证 WAL 流复制和可观测性在线。
- 这些控制措施在**每一台** ClickHouse Managed Postgres 服务器上默认开启。

## 导读

这篇文章回答一个常被忽略的问题：托管数据库的可靠性不只取决于数据库本身，还取决于同机那些「辅助」进程会不会把内存、CPU 或磁盘吃掉。作者把防护拆成三层——Go 运行时的 `GOMEMLIMIT`、cgroup 的 `memory.high` 节流、`memory.max` 的硬上限——并解释了为什么顺序必须是这个顺序。后半部分讲磁盘写满时的应急路径：谁被 kill、谁被豁免、豁免的理由是什么。读完你会明白「隔离」在单机上具体意味着哪些旋钮，以及为什么应急路径本身不能被它要处理的那类故障影响。

---

你的 Postgres 服务器所在 VM 上还跑着什么？又是什么阻止它把数据库拖垮？在我们这里，除了 Postgres 之外，还跑着好几个 PgBouncer 实例、一个备份 agent、若干 metrics exporter、一个本地 Prometheus、一个日志采集器，以及一堆 watchdog 定时器。每个进程都在保护数据库，但每个进程也都有可能泄漏内存、烧掉 CPU 或写满磁盘。

这就把每一个进程都放进了数据库的故障模型里。一个监控进程可能吃掉 Postgres 需要的内存。一个备份 agent 可能占满服务查询的 CPU。任何一种失败都可能把整个实例拖下线。

## 一台共享的机器就是一片共享的内存 {#a_shared_machine_is_shared_memory}

Postgres 有一个异常坚固的边界。它的 `shared_buffers` 分配位于启动时预留的 huge pages 中，所以其他进程无法慢慢蚕食它。我们在[为 Postgres 预留 huge pages](https://clickhouse.com/blog/huge-pages-clickhouse-managed-postgres) 那篇文章里讲过为什么把这项分配做得这么严格。

Postgres 在 `shared_buffers` 之外同样需要内存。内核的页缓存、每个 backend 的工作内存、连接状态，以及大量更小的分配，都来自同一个全机内存池——PgBouncer、WAL-G、Prometheus、各个 exporter 和日志也都从这个池子里取。其中任何一个进程泄漏，都可能吃掉每个数据库 backend 所依赖的那部分余量。

ClickHouse Managed Postgres 给这些支撑进程设了显式的资源限制。四个 Go 服务、Prometheus、WAL-G 备份 agent、`postgres_exporter` 和 `node_exporter` 运行在**同一个 cgroup v2 slice** 里。systemd 的 `MemoryHigh` 和 `MemoryMax` 属性写入该 slice 的 `memory.high` 和 `memory.max` 控制项。每个服务还带一个 `GOMEMLIMIT`，其大小经过计算，使得各个 Go 堆预算之和低于 `memory.high`。

![](https://clickhouse.com/uploads/postgres_process_budgets_overview_5ca144bf83.jpg)

## 运行时与 cgroup 的强制力 {#runtime_and_cgroup_enforcement}

这些边界各自承担不同的职责：

| 边界 | 它做什么 | 为什么需要它 |
| --- | --- | --- |
| `GOMEMLIMIT` | 让 Go 运行时在堆接近配置目标时更积极地做垃圾回收。 | 在 cgroup 触及内核强制的阈值之前，用提高 GC 频率来抑制堆增长。 |
| `memory.high` | 强制直接回收（direct reclaim），并对计入该 cgroup 的分配进行节流。 | 把压力施加到真正造成该 cgroup 内存占用的进程上。 |
| `memory.max` | 设定 cgroup 的硬性上限；如果回收无法把用量降下来，内核会在该 cgroup 内触发 OOM 事件。 | 把 OOM 牺牲者的选择范围限定在计入支撑服务 cgroup 的进程内。 |

`GOMEMLIMIT` 被刻意放在第一道防线。Go 能比内核带着更多上下文做出反应：它知道哪些是堆、哪些是存活对象、再来一轮垃圾回收是否有帮助。一个接近预算的服务会做更多回收工作，通常就能自己守住这条线。

> 💡 **译注**：为什么不让内核直接杀掉超标进程了事？因为 OOM killer 只有「内存用量」一个信号，它无法判断这个进程正在做什么——杀掉一个刚刚申请了大块内存、马上就要释放的进程，和杀掉一个真正泄漏的进程，代价完全不对等。`GOMEMLIMIT` 的价值在于把决策权交给拥有语义信息的一方：GC 能区分存活对象与垃圾，可以提前用 CPU 换内存，代价是可控的延迟抖动；而 cgroup 的回收和 OOM 是「已经来不及了」时的兜底。把两者叠起来的收益不是更强，而是让绝大多数越界在变成事故之前就被便宜的机制吸收掉。

![](https://clickhouse.com/uploads/postgres_memory_1_gomemlimit_1024_7fb95758fe.gif)

`GOMEMLIMIT` 仍然只是一个运行时目标。原生分配、被长期持有的对象，或真正的内存泄漏，都可能把进程推过这条线。cgroup 提供内核层面的强制力：超过 `memory.high` 的计费量会进入回收与节流。

![](https://clickhouse.com/uploads/postgres_memory_2_memory_high_8a6aa69486.gif)

无法被回收降到 `memory.max` 以下的计费量会触发 cgroup OOM 事件。

![](https://clickhouse.com/uploads/postgres_memory_3_memory_max_5ac02f4ebd.gif)

Postgres 的内存在一个**独立的 cgroup** 中计费，所以支撑服务 cgroup 里的 `memory.max` 事件不会选中某个 Postgres 进程。

![](https://clickhouse.com/uploads/postgres_memory_4_oom_isolation_488babd703.gif)

这个 slice 的配额，正好等于我们的[严格超配（strict overcommit）策略](https://clickhouse.com/blog/strict-memory-overcommit-for-postgres)在 Postgres 自身份额之上预留的那部分余量。commit budget 负责把内存预留出来；cgroup 负责把进程限制在这笔额度内。两个控制项从相反的方向描述同一份容量。

{{< figure src="/images/posts/clickhouse/blog-0784-protect-postgres-from-supporting-processes/01-flow.svg" caption="三级内存防线：GOMEMLIMIT 让运行时自己先收，memory.high 由内核节流，memory.max 兜底并在支撑服务 cgroup 内选 OOM 牺牲者，Postgres 因单独计费不受牵连。" >}}

## 每一种资源都有预算 {#budgets_across_every_resource}

一个进程可以在堆使用上表现得完全正常，却仍在别的地方伤害数据库，所以同一套纪律延伸到了整台 VM：

- 备份以默认 CPU 权重的一个零头运行，机器繁忙时前台数据库工作优先。
- WAL-G 的缓冲区是 RAM 的一个固定比例，使内存占用在工作负载增长时仍然有界。
- 日志采集器有自己的内存限制器，避免一阵日志突发变成第二次故障。
- 离开这台机器对外暴露的 metrics 是人工挑选过的，这样一个新标签无法悄悄在内存、CPU 和网络流量上制造无界的基数账单。

现在每一种资源都有了一个执行点：CPU 靠调度权重，内存靠固定缓冲大小与 cgroup，磁盘靠本地阈值，对外导出的指标序列靠白名单。

## 磁盘写满时的会话豁免 {#disk_full_session_exemptions}

Postgres 需要空闲磁盘才能推进，而数据卷写满会把一个普通工作负载迅速变成可用性事故。在紧急阈值上，磁盘写满 watchdog 会终止会话以降低写入压力。有两个用户名可以豁免终止：`replication` 和 `monitoring`。

![](https://clickhouse.com/uploads/postgres_disk_1_threshold_15f5a8cee1.gif)

终止并不是无差别的。watchdog 会读取 `pg_stat_activity`，把每个 backend 的数据库用户名映射成「保留或终止」的决定。

![](https://clickhouse.com/uploads/postgres_disk_2_classify_201d13c62d.gif)

来自普通应用用户名的会话随后被终止，这会立刻切断它们的写入路径。

![](https://clickhouse.com/uploads/postgres_disk_3_terminate_9423a5f641.gif)

复制豁免让备库的 WAL 流保持活跃。监控豁免让数据库指标在事件期间仍然对运维人员和自动化可见。

![](https://clickhouse.com/uploads/postgres_disk_4_preserve_c79184e411.gif)

备份 agent 获得一个有界的内存分配和较低的 CPU 权重。Prometheus 计入 host-services cgroup。磁盘 watchdog 显式保留 replication 与 monitoring 两个角色。这些控制让备份、复制和可观测性都能在定义好的资源限制内保持可用。

## 由此得到的隔离模型 {#resulting_isolation_model}

一台托管 Postgres 服务器是一个由协作进程组成的小系统。可靠性取决于把每一个支撑服务**同时**看作保护措施和潜在压力：给运行时一个它能理解的预算，给内核一个它能执行的硬天花板，并把应急路径放在它本要处理的那类故障之外。

这些控制措施在每一台 ClickHouse Managed Postgres 服务器上默认开启。

---

## 立即上手 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-1626-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=1626)

---

## 总结

- **同机进程都在数据库的故障模型里。** 判断标准不是「它会不会出错」，而是「它出错时会不会侵占数据库赖以存活的内存、CPU 或磁盘」；按这个标准，监控和备份这类「保护性」进程同样要设限。
- **三级防线顺序不能颠倒。** 先让运行时自己收（`GOMEMLIMIT`，有语义、能区分堆与存活对象），再让内核节流（`memory.high`，直接回收 + 限流），最后才是硬上限（`memory.max` + 本 cgroup 内的 OOM）。越靠前代价越低。
- **OOM 的作用范围比 OOM 本身更重要。** Postgres 单独一个 cgroup 计费，意味着支撑服务触顶时牺牲者只能是支撑服务，数据库不会被顺手选中。
- **cgroup 配额和 commit budget 是同一份容量的两个视角。** 预留在前者，执行在后者；两者不一致就会出现「预算说还有余量，内核却已经开始回收」的错位。
- **CPU、磁盘、指标基数需要各自的执行点。** 只做内存隔离是不够的：备份要降调度权重，WAL-G 缓冲区要按 RAM 固定比例，对外指标要走白名单，否则换一个维度照样能把库拖垮。
- **应急路径必须豁免自己的依赖。** 磁盘写满时要 kill 会话，但复制和监控用户必须留下——否则降写入压力的同时会切掉 WAL 流和可观测性，事故处理反而失去立足点。

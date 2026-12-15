# 为什么严格的 memory overcommit 对 Postgres 至关重要

> 原文标题：Why strict memory overcommit matters for Postgres
> 原文链接：https://clickhouse.com/blog/strict-memory-overcommit-for-postgres
> 发布日期：2026-08-17

---

## 核心要点

- Linux 的 `vm.overcommit_memory = 0` 只是**启发式**：实测一台 `m7i.2xlarge`（30.8 GiB）上内核自报的 `CommitLimit` 是 11.6 GiB，但承诺内存一路冲到 **23.6 GiB**，超过两倍，最后由 OOM killer 用 SIGKILL 收割。
- Postgres 的脆弱点在于**所有 backend 共享一个内存段**（shared buffers、WAL buffers、锁表）。一个 backend 被 SIGKILL 后，postmaster 只能按「段状态未知 = 已损坏」处理：杀掉所有 backend、断开所有连接、走崩溃恢复。
- 实测代价：默认策略下 **20 个旁观会话全被踢掉**，实例 **30.2 秒**无法接受新连接，同一事件还杀掉了 SSH 登录会话的 `systemd`，测试连接直接断掉。
- ClickHouse Managed Postgres 每台服务器都设 `vm.overcommit_memory = 2`，并显式设置 `vm.overcommit_kbytes`；按 80% 可用内存 + 2GB 的公式，最终 commit limit 约为**总 RAM 的 60% + 2GB**。
- 同样负载下严格策略把失败提前到还有 **3.8 GB** 物理空闲时：只有 1 条查询收到 `ERROR: out of memory`，事务回滚，**0 个连接掉线、0 秒不可用**。
- 平时不付出代价：select-only 216,606 对 211,882 txn/s（差 2.2%，而组内 run-to-run 波动本身有 4–5%），read-write 15,790 对 15,878（差 0.6%）。

## 导读

这篇文章回答一个看起来反直觉的问题：为什么要把内存限制**主动调低**到「还没用满就报错」？答案藏在 Linux 的 overcommit 机制和 Postgres 的进程模型交叉处——默认策略让内核可以承诺超出物理内存的空间，最终由 OOM killer 挑一个进程 SIGKILL；而 Postgres 的所有 backend 共享一个内存段，任何一个被杀都足以让整个实例重启。作者用一台 EC2 机器、两条失败路径、一张前后对比表格，以及一组吞吐基准，说明严格 overcommit 把「整个实例挂掉」换成「一条查询失败」的成本几乎为零。

---

什么是 memory overcommit，为什么 Postgres 希望它是严格的？当一个进程调用 `malloc` 时，Linux 先授予地址空间，只有每个页第一次被触碰时才附着物理内存。内核把这部分授予的空间称为承诺（commitment），而 overcommit 就是它「承诺得比机器能兑现的更多」的策略——毕竟大多数分配最终并不会被完整使用。当被触碰的页超过物理内存时，内核启动 OOM killer，用 SIGKILL 杀掉一个进程来回收内存。

Postgres 对这套策略的暴露程度异常高。每个 backend 共享同一个内存段，里面放着 shared buffers、WAL buffers 和锁表，而一个被 SIGKILL 结束的 backend 可能把这个段留在未知状态。postmaster 唯一安全的反应就是假定已经损坏：它终止每一个 backend、断开每一条连接，然后通过崩溃恢复重放 WAL。

因此，只要有一个 backend 在查询中途被 OOM killer 杀掉，整个实例就会重启。

在 ClickHouse Managed Postgres 里，每台服务器都运行严格 overcommit，即 `vm.overcommit_memory = 2`。内核会跟踪已承诺内存，并拒绝超过 commit limit 的分配，于是失败以 `malloc` 返回 `ENOMEM` 的形式、在物理内存耗尽**之前**暴露出来。Postgres 把 `ENOMEM` 当作普通错误处理：查询以 `out of memory` 失败，事务回滚，其余连接照常工作。这也是 Postgres 文档在内核资源那一章里推荐的做法。

## 设置 commit limit

严格 overcommit 只有在上限设得恰当时才有用。设得太高，内核仍然会分配出超过它兑现能力的量；设得太低，明明还有空闲内存查询却开始失败。每台服务器都会得到一个以 KB 为单位的显式上限，而不是内核默认的比例：

```
# /etc/sysctl.d/99-overcommit.conf
vm.overcommit_memory=2
vm.overcommit_kbytes=<computed from MemTotal>
```

这个上限是「可用于普通分配的内存」的 80%，再加上 2GB。其中第一项的大小由两个细节决定。

第一个细节：机器的四分之一内存已经被预留为 `shared_buffers` 使用的 huge pages，而 huge pages **不计入** commit limit。Postgres 在启动时一次性映射这个段，发生在 commit limit 所管辖的记账之外，所以上限是拿剩下的 75% RAM 来算，而不是整台机器的内存。

第二个细节是那 80%：余下的部分要覆盖内核本身、页表、page cache，以及 Postgres 运行时每个 backend 的分配，所以上限刻意停在比实际内存略低的位置。额外加的 2GB 是留给与 Postgres 同机旁路进程的余量：备份 agent 和指标 exporter。

最终结果是 commit limit 大致等于**总 RAM 的 60% 加 2GB**，内核在物理内存还剩好几个 GB 时就开始返回 `ENOMEM`。这个缺口正是重点所在：错误在**还有内存可用来处理这个错误**的时候到来。

---

## 今天就开始用 ClickHouse Managed Postgres

想知道 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟内即可开始使用 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-1556-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=1556)

---

## 在真实硬件上看效果

我们把两种策略放到同一台 EC2 机器上：一台 `m7i.2xlarge`（8 vCPU，30.8 GiB），Postgres 16，把四分之一内存预留为 2MB huge pages，`shared_buffers = 6864MB` 映射到该池上，再准备一个 3GB 的 pgbench 数据集。30.8 GiB 中有 7.7 GiB 被 huge page 池占掉，剩下 23.1 GiB 给其他一切。按生产公式计算，严格模式的 commit limit 是 20.5 GiB，比机器实际能给出去的量低约 2.6 GiB。

两组实验的负载完全相同。二十个空闲会话保持连接充当旁观者，一个客户端每 0.3 秒新开一条连接探测服务器是否可达，然后会话逐个到来，每个会话构建约 2GB 的内存数组并持有不放。查询本身毫无特别之处：它只是对 `generate_series` 做一次恰好很大的普通聚合，也就是那种排序或聚合的数据量超出所有人预期的查询形状。会话持续到来，直到这一轮自己结束。两组之间唯一的变量是 `vm.overcommit_memory`。

![postgres_overcommit_jul2026_image2.png](https://clickhouse.com/uploads/postgres_overcommit_jul2026_image2_54dec0104b.png)

在内核默认策略下，已承诺内存直接冲过了内核自己报告的上限。这台机器上 `CommitLimit` 显示 11.6 GiB，而承诺内存到第六个会话就越过了它，一路涨到 23.6 GiB——超过两倍，因为在 `vm.overcommit_memory = 0` 之下，那个上限只是建议性的，内核只对每次分配施加一个宽松的启发式判断。爬升开始 24 秒后，在还剩 1.3 GB 可用时，第十二个会话触碰到了一个机器无法兑现的页，OOM killer 选中了常驻内存最大的进程，也就是那个持有 2.4GB 的 backend：

```
Out of memory: Killed process 21268 (postgres) total-vm:9779160kB, anon-rss:2480672kB, oom_score_adj:0
```

接下来 Postgres 的动作记在服务器日志里，而且影响范围并不局限于那条要了太多内存的会话：

```
22:13:30.507 LOG:  server process (PID 21268) was terminated by signal 9: Killed
22:13:30.509 LOG:  terminating any other active server processes
22:13:30.604 FATAL:  the database system is in recovery mode
22:13:30.808 LOG:  all server processes terminated; reinitializing
22:13:30.876 LOG:  database system was not properly shut down; automatic recovery in progress
22:13:30.886 LOG:  redo starts at 3/592F5160
22:14:00.699 LOG:  checkpoint complete: wrote 239686 buffers (27.3%); ... distance=1964319 kB
22:14:00.703 LOG:  database system is ready to accept connections
```

二十个旁观会话全部被断开。除了与那条吃内存的查询共享同一个实例之外，它们和这件事毫无关系。爬升之前的写入负载已经在上次 checkpoint 之后留下了 1.9GB 的 WAL，把这段 WAL 走完——先是 redo，然后是写掉了 27% buffer cache 的 checkpoint——让服务器有 30.2 秒无法提供服务。那个每 0.3 秒尝试新连接的客户端测到的窗口与日志时间戳完全一致。内核选择受害者的范围也不局限于 Postgres：同一次 OOM 事件还杀掉了登录会话的 `systemd` 和 `(sd-pam)`，跑测试的 SSH 会话就此结束。

在严格 overcommit 下，同一台机器上的同样爬升停得更早，也安静得多。承诺内存涨到 19.8 GiB 就停住了，而强制上限是 20.5 GiB。在第 20.4 秒，第十个会话又要了 500MB，内核拒绝了：

```
ERROR:  out of memory
DETAIL:  Failed on request of size 502000072 in memory context "SPI TupTable".
CONTEXT:  SQL statement "SELECT array_agg(repeat('x', 1000)) FROM generate_series(1, 500000) g"
```

这就是全部故障了。一条查询收到错误，它的事务回滚，它的内存被释放。已经拿到 2GB 的那九个会话保住了内存。二十个旁观者全部保持连接，每一次新连接探测都成功，内核完全没有记录 OOM kill。拒绝发生的那一刻还有 3.8 GB 可用，这正是差别所在：Postgres 被告知「不行」的时候，它还有内存去报告这个错误、回滚，然后继续干活。

|  | 默认策略 | 严格 overcommit |
| :---- | ----: | ----: |
| Commit limit | 11.6 GiB，建议性 | 20.5 GiB，强制 |
| 承诺内存峰值 | 23.6 GiB | 19.8 GiB |
| 失败时仍可用内存 | 1.3 GB | 3.8 GB |
| 失败形式 | 一个 backend 被 SIGKILL | `ERROR: out of memory` |
| 受影响会话 | 20 个里 20 个被踢 | 1 条查询，0 个会话掉线 |
| 无法服务新连接 | 30.2 秒 | 0 秒 |

![postgres_overcommit_jul2026_image3.png](https://clickhouse.com/uploads/postgres_overcommit_jul2026_image3_3ad6ddbb15.png)

{{< figure src="/images/posts/clickhouse/blog-0850-strict-memory-overcommit-for-postgres/01-flow.svg" caption="同一台机器的两条失败路径：默认策略下内核先超额承诺，再由 OOM killer SIGKILL 一个 backend，postmaster 于是重启整个实例；严格策略下超限的分配直接返回 ENOMEM，只有那一条查询失败。">}}

最后一个问题是：什么都不出故障时，这个策略要付多少成本。`vm.overcommit_memory` 是运行时内核设置，因此两组实验可以在不重启 Postgres 的前提下对比，`shared_buffers`、page cache 和每个 backend 在两次测量之间保持完全一致；两组交替进行并重复多轮，使缓存冷热和表膨胀均摊到两边。

![postgres_overcommit_jul2026_image1.png](https://clickhouse.com/uploads/postgres_overcommit_jul2026_image1_98ce211640.png)

两种负载都区分不出这两个策略。select-only 在默认策略下跑到 216,606 事务/秒，严格模式下 211,882，差 2.2%，而每组内部 run-to-run 的波动本身就有 4% 到 5%。read-write 分别是 15,790 和 15,878，差 0.6%。严格 overcommit 改变的是内核的承诺方式，而为守住这个承诺所做的记账，在这台机器上任何基准都测不出它与噪声的区别。

关于最后这个对比的诚实性，有两点说明。刚加载完数据集时 read-write 吞吐会从 12,800 爬升到 15,800 事务/秒才稳定，所以上面那组 read-write 数字来自稳定之后的第二轮；第一轮测的其实是预热而不是策略。那一轮还按 `default, strict, strict, default` 的顺序跑两组，因为固定顺序会让残余的漂移累积起来，偏向排在后面的那一组。

> 💡 **译注**：这里的核心不是「限制内存」，而是**把失败提前到可恢复的位置**。SIGKILL 无法被捕获，进程在任意指令处消失；当所有 backend 共享同一块内存段时，postmaster 没有任何办法确认这段内存是否还一致，所以只能按最坏情况处理。`ENOMEM` 则是 `malloc` 的正常返回值，栈可以展开、事务可以回滚、连接可以继续服务。这也是为什么上限要卡在物理内存之下——留出的那 2.6 GiB 不是浪费，而是「用来报告错误和回滚」的操作空间。

## 要点

内存耗尽不是「会不会」的问题，而是「什么时候」的问题，而所选策略决定了它的代价。在内核默认策略下，代价是一次 SIGKILL、一次实例级重启，以及每一个已连接客户端被断开。在严格 overcommit 下——按 Postgres 机器实际可用的内存来定尺寸——代价是一条查询上的一个错误，而其他所有会话继续工作。

每台 ClickHouse Managed Postgres 服务器默认都开启严格 overcommit。开一台 Postgres 亲眼看看：[https://clickhouse.com/cloud/postgres](https://clickhouse.com/cloud/postgres)

---

## 总结

- **默认 overcommit 是「先承诺，出事了再说」。** `vm.overcommit_memory = 0` 下的 `CommitLimit` 只是建议值，实测可以被突破到两倍以上，真正兜底的是 OOM killer。
- **Postgres 天然的放大效应在于共享内存段。** 单点 SIGKILL 会升级成整个实例的崩溃恢复，所以「一台机器一个实例」的部署里，任何 backend 都可能成为全站的单点故障。
- **严格模式的公式是 75% × 80% + 2GB ≈ 60% RAM + 2GB**，其中 25% 被 huge pages 预留且不计入 commit limit，80% 要留给内核、页表和 page cache，2GB 是旁路进程的余量。
- **代价体现在「提前报错」而非「性能下降」**：报错时物理内存还剩 3.8 GB，这个缺口就是可恢复性的来源；吞吐侧两种策略的差异落在测量噪声内。
- **容易踩的坑：** 只设 `vm.overcommit_memory = 2` 而不显式设置 `vm.overcommit_kbytes`，内核会退回到一个按比例算的默认值，可能远小于这台机器的实际可用内存，于是查询在大量内存空闲时就开始 `out of memory`。

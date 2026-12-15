# 当 SIGTERM 失效：一个 Postgres 之谜

> 原文标题：When SIGTERM Does Nothing: A Postgres Mystery
> 原文链接：https://clickhouse.com/blog/sigterm-postgres-mystery
> 发布日期：2026-09-25

---

## 核心要点

- 在 Postgres **热备（hot standby / 只读副本）**上创建逻辑复制 slot 时，如果主库上存在一个尚未提交的长事务，这个 `pg_create_logical_replication_slot` 调用会卡住**数小时**，而且 Ctrl-C、`pg_cancel_backend`、`pg_terminate_backend` **全部无效**。
- 根因在 [`XactLockTableWait`](https://github.com/postgres/postgres/blob/483f7246f39b3af250fed1e613d962b85b568861/src/backend/storage/lmgr/lmgr.c#L663)：它在主库上靠 `LockAcquire` 阻塞来实现「等事务结束」，但在备库上这把锁**永远立即返回**，于是退化成一个**每轮睡 1ms 的忙等循环**，且循环体内没有 `CHECK_FOR_INTERRUPTS()`。
- 后果不只是慢：slot 已被标记为 active 却无法 drop，会**无限期保留 WAL**，有耗尽存储的风险；用户唯一的解法是**整实例重启**。
- 修复只有两行：在 `pg_usleep(1000L)` 之前加一句 `CHECK_FOR_INTERRUPTS()`。补丁已被 Postgres 维护者[接受](https://github.com/postgres/postgres/commit/961553daf5d6087b175aa98f3031a46a8666cecf)并回移到所有受支持的大版本。
- 从定位到给出 RCA 的耗时是**一到两天**；作者 Bob 指出这类问题的价值在于「等不到 wait_event」这一现象本身——主库上同样的等待会在 `pg_stat_activity` 里显示为 `Lock / transactionid`，备库上则什么都不显示。

## 导读

这是一个关于「看起来不该出 bug 的代码路径如何出 bug」的完整复盘。ClickPipes（前身 PeerDB）团队在给客户搭 Postgres 只读副本上的 CDC 时，遇到一个创建 replication slot 的查询卡死数小时、且任何信号都杀不掉的问题。作者从一段只有 `nanosleep` 的 strace 输出入手，反向找到 `XactLockTableWait` 里那个假设「锁会阻塞」的轮询循环，最终确认这是 Postgres 在热备场景下的一处疏漏，并把两行补丁送进了上游。文章后半段对「热备不是魔法」的解释，对任何在备库上做 CDC 的人都值得一读。

---

在我看来，最糟糕的 bug 是那些你决定不再深究的 bug。

也许问题只在 2% 的情况下出现，或者只在某个特定品牌的烤面包机上跑代码时才出现。也许客户提供的信息不足以开始缩小范围。也许你只是没有足够的时间彻底追下去。

然后所有人最终都翻篇了。但几个月后，当你看到同一个 bug 再次发作时，你会默默嘀咕，后悔第一次没有坚持查下去。这就是这类故事中的一个。

ClickPipes 团队遇到过一个 Postgres 只读副本上创建逻辑复制 slot 的 bug——具体来说，一个本该几秒钟完成的查询变成了耗时数小时，而且用 Postgres 里任何常规方法都无法终止它，这让客户十分困扰，也危及生产数据库的稳定性。在这篇博客里，我将带你走一遍我如何调查这个问题，并最终发现它源自一个 Postgres 的 bug。我们也会分享我们的修复方式，以及与 Postgres 社区协作的经历。

## 引言

在 ClickPipes，我们的使命很简单：让客户能轻松地把大量数据从 `<X>` 搬到 [ClickHouse](https://clickhouse.com/) Cloud，这里的 X 是一个不断扩充的集合，包含对象存储、队列和数据库。我和我的团队负责数据库相关的 pipe。但在此之前，我们是一家叫 [PeerDB](https://www.peerdb.io/) 的创业公司，做的事情是把大量数据从 [Postgres](https://www.postgresql.org/) 搬到 `<X>`。因为是 Postgres 出身，团队在大规模 Postgres CDC 上有相当多的经验。

给不了解的同学补一句：变更数据捕获（CDC）是持续跟踪数据库变更的过程，让 ClickPipes 能把它们近实时地复制到 ClickHouse。Postgres 主要通过[逻辑复制](https://www.postgresql.org/docs/current/logical-replication.html) slot 来做 CDC。逻辑复制 slot 从[预写日志](https://www.postgresql.org/docs/current/wal-intro.html)（WAL）中解码变更，并流式发送给消费者重放。它们扮演一个中间层，把原始 WAL 数据转换成可消费的变更事件。Postgres ClickPipe 就是围绕逻辑复制构建的：创建 slot，然后用它从数百个客户数据库中读取。

## 一切出岔子的时刻，就在那个杀不死的查询前几秒

事情的起点是我们最大的 PeerDB 客户之一发来消息，说他们建了一个 pipe 从新的 Postgres 只读副本复制数据，但看起来「卡住了」。心里揣着几种可能，我打开他们的实例，却看不出任何异常——只有一个活跃连接在做……某件事。

```sql
SELECT pid,backend_start,xact_start,wait_event_type,wait_event,state,query
FROM pg_stat_activity
WHERE query LIKE '%pg_create_logical_replication_slot%'
AND pid!=pg_backend_pid();
```

```
-[ RECORD 1 ]---+--------------------------------------------------------------
pid             | 5074
backend_start   | 2025-06-27 14:57:01.458979+05:30
xact_start      | 2025-06-27 14:57:47.819348+05:30
wait_event_type |
wait_event      |
state           | active
query           | SELECT * FROM pg_create_logical_replication_slot('demo_slot', 'pgoutput');
```

创建新 pipe 时，最初的步骤之一就是创建一个逻辑复制 slot。这通常只需几秒钟，但在这里耗时远超预期。我们看不到任何关联的 `wait_event`，这意味着 Postgres 认为这条命令并没有在等待任何东西。此外我们注意到，我们试图创建的 slot 已经出现在 `pg_replication_slots` 系统表里，并带有一个 active 的 PID。

在确定问题似乎出在 Postgres 侧之后，我们最初的排障步骤之一是「关掉再打开」——重置 pipe，让它重新开始。这么做引出了一个更令人不安的发现：即使 ClickPipe 已经断开，这条失控的命令也不肯消失。我们甚至用 [SQL 命令](https://www.postgresql.org/docs/current/functions-admin.html#FUNCTIONS-ADMIN-SIGNAL)向执行这个查询的 backend 进程发送了 `SIGINT` 和 `SIGTERM`，但两者都不生效。`SIGTERM` 不生效是*很糟*的，因为那本该是这里的「核选项」。

```sql
SELECT pg_cancel_backend(5074), pg_terminate_backend(5074);
```

```
 pg_cancel_backend | pg_terminate_backend
-------------------+----------------------
 t                 | t
(1 row)
```

```sql
SELECT pid,wait_event_type,wait_event,state,query
FROM pg_stat_activity
WHERE pid=5074;
```

```
 pid  | wait_event_type | wait_event | state  |                             query
------+-----------------+------------+--------+----------------------------------------------------------------
 5074 |                 |            | active | SELECT pg_create_logical_replication_slot('demo_slot', 'pgoutput');
```

现在我们有了一个被标记为「active」的复制 slot，而由于连到该 slot 的进程拒绝退出，我们也无法 drop 它。这个 slot 现在开始为解码过程保留 WAL，**这很危险，因为既然没有办法从它读取或 drop 它，它就可能无限期地继续保留 WAL，有耗尽存储的风险**。由于客户跑的是托管 Postgres 服务，他们摆脱这个局面的唯一选择是完整重启 Postgres 实例来清掉这个进程，而这并不是一个有吸引力的方案，因为它会让依赖该实例的东西停机。

> 💡 **译注**：逻辑复制 slot 的保留机制是「按 slot 的确认位点决定 WAL 能从哪儿截断」，而不是「按消费者的连接状态」。所以进程杀不死、slot 又 drop 不掉，就等于钉住了一个永远不会前进的位点——WAL 只增不减，`pg_wal` 会一直涨到磁盘满、实例进入只读甚至崩溃。这也是为什么作者把「不能 drop」看得比「查询很慢」严重得多：慢只是延迟问题，钉住位点是可用性问题。

如前所述，这不是我们第一次见到这个完全相同的问题。几个月前，另一位使用不同托管 Postgres 服务的客户在只读副本上创建几个 pipe 时也看到了同样的症状。当时我们没能确定性地解决它，但调整一些设置（比如打开 [`hot_standby_feedback`](https://postgresqlco.nf/doc/en/param/hot_standby_feedback/)）似乎让它消失了，于是我们把它归因于他们托管服务的某些怪癖（我们现在知道并非如此）。但在一家完全不同的托管服务上、用最新的 Postgres 版本、所有推荐设置都到位，还是看到它，这令人不安。就是那时候，我专门抽出时间来深入调查。

## 等待一个永远不会到来的 COMMIT

我的第一个线索来自客户 Postgres 服务商的支持，他们在跑着坏查询的 backend 进程上做了一次 `strace`：

```
strace: Process 117778 attached
restart_syscall(<... resuming interrupted nanosleep ...>) = 0
nanosleep({tv_sec=0, tv_nsec=1000000}, NULL) = 0
nanosleep({tv_sec=0, tv_nsec=1000000}, NULL) = 0
nanosleep({tv_sec=0, tv_nsec=1000000}, NULL) = 0
nanosleep({tv_sec=0, tv_nsec=1000000}, NULL) = 0
nanosleep({tv_sec=0, tv_nsec=1000000}, NULL) = 0
nanosleep({tv_sec=0, tv_nsec=1000000}, NULL) = 0
...
```

这里只看到 `nanosleep`，没有 IO 或其他系统调用，这说明 backend 正处在一个每次固定睡 1ms 的 `sleep()` 循环里。这已经是个好线索，因为 Postgres 代码里存在这种循环的地方并不多。在创建复制 slot 的控制流里找到一个在特定条件下会这样睡眠的函数之后，我反推这个函数做什么、什么能让它进入这种状态。虽然这个 bug 在生产数据库里并不常见，但它的「复现」其实相当简单：

1. 自己搭一套，或者客气地请某家托管服务给你一个 Postgres 集群（v16+，因为备库是从那时起才支持创建逻辑复制 slot 的），包含一个主实例和一个只读副本。
2. 在*主库*上开启一个事务并执行任意 DML 操作。作为一项优化，Postgres 只在事务写入数据之后才给它分配 transactionid/XID，所以这一步是为了让事务变「真」。先不要 COMMIT 或 ROLLBACK，把会话保持打开。
3. 在*只读副本*上创建一个逻辑复制 slot（最直接的方法是调用 SQL 函数 [`pg_create_logical_replication_slot`](https://www.postgresql.org/docs/current/functions-admin.html#FUNCTIONS-REPLICATION)）。命令一发出去，Ctrl-C 就没用了。从另一个会话尝试 cancel 或 terminate 这个 backend 也没用。如果你通过 `strace` 之类的手段读这个 backend 进程的系统调用，会看到大量像上面那样的 `nanosleep`。
4. 把第 2 步的事务 COMMIT/ROLLBACK。这样做最终会让 slot 创建成功返回（如果你之前尝试过 cancel，它此时会注意到这次尝试并自我取消）。

在内部，创建复制 slot 需要等待 slot 创建查询发出之前那些事务 COMMIT/ROLLBACK，以到达一个「一致点」（consistent point），slot 才能从这个点开始解码所有未来的事务。虽然在 Postgres 上保留长事务由于各种原因并不理想，但现实中某些事务（比如报表查询或大批量数据回填）确实会跑很久。如果我们在这种条件下创建 slot，它就必须等这些事务结束，因而比平时耗时更长。

```
2025-05-22 10:44:53.868 UTC [1195] LOG:  00000: logical decoding found initial starting point at 0/356B148
2025-05-22 10:44:53.868 UTC [1195] DETAIL:  Waiting for transactions (approximately 1) older than 6068 to end.
```

由于等待这些更早的事务可能耗时不定，把这个等待实现得尽可能高效就至关重要。Postgres 已经为不同操作处理了各种锁，我们可以复用这套基础设施来对更早的事务加锁。由于事务只有完成后才会释放它的 `transactionid` 锁，获得到这把锁就确认了事务已经结束。这种做法提供了可见性——系统表会显示活跃的等待，让管理员能监控进度。

```sql
SELECT pid,wait_event_type,wait_event,state,query
FROM pg_stat_activity
WHERE pid=804;
```

```
 pid | wait_event_type |  wait_event   | state  |                             query
-----+-----------------+---------------+--------+----------------------------------------------------------------
 804 | Lock            | transactionid | active | SELECT pg_create_logical_replication_slot('demo_slot', 'pgoutput');
(1 row)
```

```sql
SELECT locktype,transactionid,pid,mode
FROM pg_locks
WHERE pid=804 AND granted='f';
```

```
   locktype    | transactionid | pid |   mode
---------------+---------------+-----+-----------
 transactionid |          6077 | 804 | ShareLock
```

如果需要，你可以取消那些有问题的事务，或者取消仍在等待的 slot 创建过程。然而，这只对「典型」的 Postgres 实例成立。事实证明，作为 Postgres 只读副本会破坏一些不变量，导致同样情况下出现不同的行为。

## 只读副本其实并不魔法

「只读副本」是 Postgres 实例对外提供只读流量时的俗称（这个说法让它看起来比实际更简单），Postgres 内部把这些实例称为「热备」（hot standby）。热备是一个处于「恢复模式」的 Postgres 实例，它持续从主实例接收 WAL 记录，并用这些记录维持与主库所有数据完全一致的副本。这里相关的细节是：备库只能通过预写日志间接观察主库上正在运行的事务在做什么。具体来说，备库会根据传入的 WAL 记录，持续维护一份主库上正在运行的事务清单，名为 `KnownAssignedXids`。

前面描述的那个「等待事务完成」操作，其实现函数名叫 [`XactLockTableWait`](https://github.com/postgres/postgres/blob/483f7246f39b3af250fed1e613d962b85b568861/src/backend/storage/lmgr/lmgr.c#L663)，对我们来说关键就是下面这个循环（为简洁起见做了简化）：

```
void
XactLockTableWait(TransactionId xid, Relation rel, ItemPointer ctid,
				  XLTW_Oper oper)
    <...>
	for (;;)
	{
		Assert(TransactionIdIsValid(xid));
		SET_LOCKTAG_TRANSACTION(tag, xid);

		(void) LockAcquire(&tag, ShareLock, false, false);
		LockRelease(&tag, ShareLock, false);

		if (!TransactionIdIsInProgress(xid))
			break;

        	pg_usleep(1000L);
	}
    <...>
```

Postgres 通过 `LockAcquire` 对传入的事务 ID 加锁，这一步会挂起，直到该事务完成并释放它自己的锁。拿到锁之后我们立刻释放，然后通过 [`TransactionIdIsInProgress`](https://github.com/postgres/postgres/blob/7c319f54917faf564b660fe9027c4835a422bad6/src/backend/storage/ipc/procarray.c#L1402) 检查事务是否还在进行。如果不在，我们就退出。但循环重复之前有一次 1ms 的睡眠——当发现事务仍在运行时就会走到这里。如果我们只有在拿到锁之后才会到达这次检查，这怎么可能发生？正如函数里一条注释所述，存在一个窗口期：事务已经把自己登记为运行中，但还没有获得它对 transactionid 的锁。虽然代码无论如何都处理了这种情况，但这个睡眠有利于避免在事务达到一致状态之前反复加锁。在常规运行下，这种情况应该极少被命中，也不会持续很久。

![User Image (5).png](https://clickhouse.com/uploads/User_Image_5_f945b563ad.png)

现在考虑热备的情形。备库在创建逻辑复制 slot 时同样需要找到一个一致点，而那些更早的事务必须结束才行。但它并不是运行该事务的那一方，因此在备库上 `LockAcquire` **总是立即返回**。可 `TransactionIdIsInProgress` 确实会把 `KnownAssignedXids` 考虑进去，所以我们知道那个事务仍在运行。于是我们命中 1ms 睡眠，进入下一轮循环。但与之前不同，这不是一个瞬时状态；我们可能在这里卡上几个小时。

1. 主库上那个经过优化的 `LockAcquire` 等待，被替换成了一个固定 1ms 的轮询循环，如果需要等待很久，就会白白消耗 CPU 周期。
2. 如果 `LockAcquire` 需要等待，它同时也处理中断。由于这个函数是围绕「在 `LockAcquire` 里等待」设计的，睡眠分支只是为瞬时情况准备的，所以循环内部没有处理中断的代码。**这就是让 backend 进程变得「杀不死」的原因。**
3. 我们不会上报自己正在等待某个外部操作，因为这本该由 `LockAcquire` 来处理。普通用户唯一能察觉到 slot 创建卡在这里的办法是看日志，而日志里仍然会提到需要等更早的事务结束。在主库上，同样的等待会出现在系统表里。

{{< figure src="/images/posts/clickhouse/blog-0835-sigterm-postgres-mystery/01-loop.svg" caption="XactLockTableWait 在热备上的失效路径：LockAcquire 立即返回使「阻塞等待」退化为 1ms 忙等，而循环体内没有 CHECK_FOR_INTERRUPTS，于是既退不出去也收不到 SIGTERM。" >}}

这个问题很好地说明了：写得再好的代码，也可能因为被无意中卷入了它并非为之设计的事情而出问题。在任何有相当复杂度的代码库里，这种事都会发生。

## 解决——允许外部干预

我们当下的关切是：在备库上，当时根本无法停止一个正在等待一致点的 slot 创建。为此，我向 Postgres 邮件列表提交了一个[补丁](https://www.postgresql.org/message-id/flat/CAM45KeELdjhS-rGuvN%3DZLJ_asvZACucZ9LZWVzH7bGcD12DDwg%40mail.gmail.com)，它只是每次 sleep 调用之前加一次中断检查：

```
+			CHECK_FOR_INTERRUPTS();
 			pg_usleep(1000L);
```

Postgres 维护者很快[接受](https://github.com/postgres/postgres/commit/961553daf5d6087b175aa98f3031a46a8666cecf)了这个补丁（感谢 Fujii Masao 的评审！），并把它回移到所有受支持的大版本。升级一个小版本之后，所有运行热备的用户遇到的这个问题都应该得到缓解。

另一位社区成员热心处理了「这里没有 `wait_event`」以及循环效率低下的问题。一个[补丁](https://www.postgresql.org/message-id/flat/CABPTF7WZODAVPFxtn9ygA9d6zckkJbFG%3DSUtHdvk7ca%3DUTzSFg%40mail.gmail.com)已经发出，用于新增一个专门暴露这种情况的 wait event；同时还有一场关于改进备库等待主库事务完成方式的持续讨论。这两项改动都还在推进中，希望明年能进入 Postgres 19。

## 经验教训，以及一次还债

一旦 ClickPipes 团队明白这个不是孤立个案，我花了一两天时间就确定了 RCA（根因分析）并写出了解决它的补丁。由于熟悉 Postgres 代码库，它良好的结构化让我能锁定 `XactLockTableWait()` 再反推回去。虽然 Postgres 社区有一个更老、有时令人望而生畏的贡献流程——往邮件列表提交补丁——但他们同样在评审补丁和推动回移上给予了极大帮助，持续守护着高质量的用户体验。

这次对一个看似简单的 bug 的调查，揭示了现代数据库系统表面之下令人难以置信的深度与复杂度。Postgres 经过数十年的开发和久经考验的架构，仍然潜藏着一些边界情况，不同子系统会以意想不到的方式相互作用。同样，ClickHouse 以其列式存储引擎和丰富的功能集，在把分析性能推向边界时也会带来迷人的挑战。由于两个数据库都是开源的，定位这类问题、修复它们、把补丁提交上游都会更容易——这是对一套一直很好服务你的系统的还债。

把数据从 PostgreSQL 复制到 ClickHouse，能解锁列式存储性能、并行查询执行和高级时序分析，让那些在行式事务系统上不切实际甚至不可能的工作负载变得可行。我们推荐 ClickHouse Cloud 用户使用 [ClickPipes for Postgres](https://clickhouse.com/docs/en/integrations/clickpipes/postgres)，它提供零基础设施开销的托管实时复制。自托管 ClickHouse 用户则应考虑 [PeerDB](https://github.com/PeerDB-io/peerdb)，它提供高性能的自托管 CDC 能力。两种方案都能与 Postgres 只读副本无缝配合完成 CDC 操作，让你把复制流量从主数据库上卸载下来。

---

## 总结

- **「查询慢」和「钉住 WAL」是两个严重程度完全不同的问题。**前者只影响体验，后者会一直涨到磁盘满；一旦 slot 变成 active 且进程杀不掉，drop 都做不到，实际后果是整实例重启。
- **热备只能间接观察主库事务。**它通过 WAL 维护 `KnownAssignedXids`，因此「xid 是否还在跑」这个判断在备库上是准确可得的，但「等它结束」这件事没法复用主库那套锁等待。
- **`LockAcquire` 在备库上立即返回，是整个 bug 的转轴。**一旦这把锁不再阻塞，`XactLockTableWait` 就从一个有可见性的阻塞等待，退化成没有可见性、也不会被中断的轮询。
- **修复只加了两行，但定位花了一两天。**`CHECK_FOR_INTERRUPTS()` 补的是「可被杀死」这一条，wait event 和循环效率的改进仍在路上，目标是 Postgres 19。
- **容易踩的坑：**在备库上做 CDC 时，先在主库上查一遍有没有长事务或大回填；`hot_standby_feedback` 之类的调参只是让现象躲起来，不是修复。真遇到这个卡死，只能升级小版本或重启实例。
- 一句话概括：这个 bug 不是因为代码写得差，而是因为一段为「阻塞等待」设计的代码，被挪到了一个永远不会阻塞的场景里。

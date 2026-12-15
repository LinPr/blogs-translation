# 读到自己写的：PostgreSQL 19 的 WAIT FOR

> 原文标题：Read your writes: WAIT FOR in PostgreSQL 19
> 原文链接：https://clickhouse.com/blog/postgresql-19-wait-for-read-your-writes
> 发布日期：2026-08-25
> 原文作者：Gülçin Yıldırım Jelínek

---

## 核心要点

- PostgreSQL 19 新增 `WAIT FOR` 命令，会话可以阻塞到 WAL 推进到指定 LSN，从而在**异步副本**上拿到 read-your-writes，而不必承担同步复制的代价。
- 写法是「主库写完先取 `pg_current_wal_insert_lsn()`，把 LSN 传给读副本，读之前 `WAIT FOR LSN '...'`」；默认模式 `standby_replay` 保证回放，因此读到的一定包含那次写。
- 四种模式对应 WAL 的推进阶段：`standby_replay`（回放，默认）/`standby_flush`（在备库落盘）/`standby_write`（在备库写入）/`primary_flush`（在主库落盘）；只有 LSN 是必填参数。
- 它必须是**顶层命令**，不能放进函数、存储过程、`DO` 块，也不能用在 `READ COMMITTED` 以上的事务里——因为它要**不持任何快照**地等待，否则会造成「自死锁」。
- `TIMEOUT` 省略或为 0 表示无限等待；默认超时抛错，加 `NO_THROW` 则返回 `success`/`timeout`/`not in recovery` 状态。
- 这个特性从 2016 年首个提案到落地用了约十年、被回退三次；真正适合直接调用它的是连接池与协议感知代理，而非普通应用。

## 导读

这篇讲的是 PostgreSQL 19 里一条很短的 SQL 命令，背后却是一个长期存在的工程难题：异步复制天然有延迟，应用写完立刻去副本读就可能读不到。文章先给出「写完取 LSN、读前等待」的用法与完整的模式/参数表，再解释为什么 `WAIT FOR` 偏偏不能放在函数里——因为它必须不持快照地等待，否则会和自己等待的回放互相卡死。读完你会知道什么时候该用 `WAIT FOR`、超时该怎么处理，以及为什么真正该实现它的是连接池。

---

PostgreSQL 19 引入了一条新的 SQL 命令 [`WAIT FOR`](https://www.postgresql.org/docs/19/sql-wait-for.html)，它让会话可以阻塞到 WAL 到达某个特定位置。这让我们在异步副本上获得 read-your-writes 一致性，又不必支付同步复制的税。

```sql
WAIT FOR LSN 'lsn'
    [ WITH ( option [, ...] ) ];

where option can be:

    MODE 'mode'
    TIMEOUT 'timeout'
    NO_THROW

and mode can be:

    standby_replay | standby_write | standby_flush | primary_flush

```

***免责声明：** 我写这篇文章时 PostgreSQL 19 还在 beta，所以下面一些细节在最终发布前可能变化。19.0 GA 之后，以[发布说明](https://www.postgresql.org/docs/19/release-19.html)为最终依据。*

## 陈旧读问题

在异步流复制下，主库上的一次提交不会立刻在备库上可见。总存在某种复制延迟，往往只有毫秒，但足以造成陈旧读。

设想一个简单例子：应用在主库上创建了一个订单，然后立刻从副本读出这个订单。如果副本还没回放相关的 WAL，这条 `SELECT` 可能返回零行。这里其实什么都没坏——写已经提交，复制也在正常工作，只是副本还没追上。我们需要的是有一种方式能告诉副本：**在你看到这次写之前先等着，别执行读**。

在 `WAIT FOR` 之前，能想到的选项有这么几个：

- `synchronous_commit = remote_apply`：主库阻塞每一次提交，直到备库回放过。这保证了副本是最新的，但给每次提交加上了复制延迟，并让写入依赖备库。
- 应用侧轮询：写完记下 LSN，然后在副本上反复检查 `pg_last_wal_replay_lsn()` 直到追上。能用，但要应用自己实现轮询与重试逻辑。
- 干脆从主库读：也行，但等于放弃了用副本扩展读的好处 😀

## WAIT FOR 做了什么

我用 [PG19 文档](https://www.postgresql.org/docs/19/sql-wait-for.html)里的例子来解释怎么用 `WAIT FOR`。模式很简单：写完之后，从主库取当前 WAL 位置（用 [`pg_current_wal_insert_lsn()`](https://www.postgresql.org/docs/19/functions-admin.html#FUNCTIONS-ADMIN-BACKUP)），把这个 LSN 交给将要读备库的那个会话。在那里，`WAIT FOR` 会阻塞到备库回放到该位置，然后再执行读。

在主库上：

```sql
UPDATE movie SET genre = 'Dramatic' WHERE genre = 'Drama';

SELECT pg_current_wal_insert_lsn();
 pg_current_wal_insert_lsn
---------------------------
 0/306EE20
```

在备库上：

```sql
WAIT FOR LSN '0/306EE20';
 status
---------
 success

SELECT * FROM movie WHERE genre = 'Drama';
 genre
-------
(0 rows)
```

一旦 `WAIT FOR` 返回 `success`，就可以保证该 LSN 之前的一切都已应用，这次读也反映了主库的那次写。没有应用侧轮询，等待期间也不持有快照；后台进程在 latch 上睡眠，startup 进程一旦回放到它的 LSN 就会唤醒它。

> **Note:** `WAIT FOR` 比较 LSN 位置时不理解时间线（timeline），所以一次提升（promotion）之后，`success` 可能指向与你那次写不同时间线的 WAL。请以适当的怀疑态度对待它。

这里有几点洞察。文档之所以用 `pg_current_wal_insert_lsn()` 函数，是因为它是最保守的选择：即使 `synchronous_commit` 为 `off`、刚提交事务的 WAL 尚未刷盘，它也覆盖到了。

另一个优势是：与 `synchronous_commit = remote_apply` 不同，写仍然是异步的。只有需要这层保证的那次读才会去等备库，而且只等到副本追上为止。

## WAIT FOR 语法

`WAIT FOR` 支持不同的等待模式与几个配置选项。一条可运行的命令示例如下：

```sql
WAIT FOR LSN '0/306EE20' WITH (MODE 'standby_flush', TIMEOUT '100ms', NO_THROW);
```

只有 LSN 是必需的。模式决定你等的是 WAL 推进的哪个阶段：

| 模式 | 等到 LSN | 运行于 |
| :---- | :---- | :---- |
| `standby_replay`（默认） | **已回放**，因此备库上的读能看到变更 | 备库 |
| `standby_flush` | **已在备库刷盘**（在备库上持久，但尚不可见） | 备库 |
| `standby_write` | **已在备库写入**（可能还在 OS 缓冲区） | 备库 |
| `primary_flush` | **已在主库刷盘** | 主库 |

在备库上，WAL 依次经过这些阶段：**written → flushed → replayed**。PostgreSQL 19 还通过 `pg_stat_activity` 的 `WaitForWalWrite`、`WaitForWalFlush` 与 `WaitForWalReplay` 等待事件暴露这些阶段，所以你能看到会话卡在哪一步。（*更多相关改动可以看我之前那篇博客：[What's New with Monitoring in PostgreSQL 19](https://clickhouse.com/blog/postgres-19-monitoring-whats-new)*）

`TIMEOUT` 限制等待时长；省略或设为 0 时，`WAIT FOR` 无限等待。默认情况下超时会报错，加上 `NO_THROW` 则改为返回状态：

```sql
WAIT FOR LSN '0/306EE20' WITH (TIMEOUT '100ms', NO_THROW);
 status
---------
 timeout
```

可能的状态有 `success`、`timeout` 与 `not in recovery`。在主库上使用备库模式，或在等待期间备库被提升，都可能出现 `not in recovery`。如果请求的 LSN 在被提升之前已经回放过，`WAIT FOR` 在已提升的节点上仍会返回 `success`。

## 为什么它必须是顶层命令

这是我最喜欢的部分，因为它解释了早先对这个特性的尝试为什么会出问题。如果你对历史感兴趣：`WAIT FOR` 花了大约十年才进入 PostgreSQL。[第一个提案](https://www.postgresql.org/message-id/0240c26c-9f84-30ea-fca9-93ab2df5f305%40postgrespro.ru)是 2016 年的，而这期间该特性被回退了三次。

`WAIT FOR` 不能运行在函数、存储过程或 `DO` 块里，也不能运行在 `READ COMMITTED` 以上的事务里。原因就是快照，正如[提交信息](https://git.postgresql.org/gitweb/?p=postgresql.git;a=commitdiff;h=447aae13b)所解释的：

> WAIT FOR needs to wait without any snapshot held.  Otherwise, the snapshot could prevent the replay of WAL records, implying a kind of self-deadlock.

持着快照的会话可能阻塞备库上的 WAL 回放。例如，回放一条 vacuum 记录可能需要移除某个旧快照仍能看到的行。Postgres 解决这个冲突的办法是暂停回放，最终取消持有该快照的会话。

现在设想同一个会话正在等待 WAL 回放到某个特定 LSN。回放被它的快照卡在后面，而这个会话在回放到达它的目标之前不会释放快照。这就是提交信息里提到的***「自死锁」***。

{{< figure src="/images/posts/clickhouse/blog-0776-postgresql-19-wait-for-read-your-writes/01-loop.svg" caption="自死锁的闭环：会话持快照 → 等回放 → 回放被该快照挡住 → 快照不释放，所以 WAIT FOR 必须不持快照地运行。" >}}

为避免这种情况，`WAIT FOR` 必须在完全不持快照的情况下运行。SQL 函数作为查询的一部分运行，因此总是持有快照，那条路从来就走不通。于是 `WAIT FOR` 被实现为一条在顶层无快照运行的 utility 命令，与 `VACUUM` 或 `CHECKPOINT` 同属一类。

Ivan Kartyshov 的 [2016 年原始提案](https://www.postgresql.org/message-id/0240c26c-9f84-30ea-fca9-93ab2df5f305%40postgrespro.ru) 已经意识到了这个问题，而进入 PostgreSQL 19 的版本正是建立在同一个洞察之上：

> To avoid trouble with snapshots, WAITLSN was implemented as a utility statement, this allows us to circumvent the snapshot-taking mechanism.

> 💡 **译注**：为什么「等回放」和「持快照」会互相锁死，而不是简单的变慢？因为备库的 hot standby 反馈机制会认为「有会话持着快照还需要这些行」，于是主动推迟回放（并可能取消该会话）。平时这不致命——持快照的会话很快就结束。但当这个会话本身就在等回放，它就永远不结束，回放也就永远推进不了。所以 `WAIT FOR` 的设计约束不是风格问题，而是正确性问题：它必须作为 utility 命令脱离快照体系运行。

## 结论

我喜欢 `WAIT FOR` 的地方在于，它让异步复制保持异步。不是让每次写都去等副本，而是只在某次读确实需要 read-your-writes 保证时才付出代价。

大多数应用大概不会直接调用 `WAIT FOR`，这没问题。文档说 [*最后一次修改的 LSN 应该存在客户端应用侧或连接池侧*](https://www.postgresql.org/docs/19/sql-wait-for.html)，这让连接池与协议感知代理成为天然的采用者。配合 sticky session，代理可以在写之后捕获 LSN，并在下一次路由到副本的读之前注入 `WAIT FOR`，从而对应用透明地实现 read-your-writes。

希望你喜欢这篇博客！如果你想听更多 PostgreSQL 19 的内容，十月在 [PostgreSQL Conference Europe](https://www.postgresql.eu/events/pgconfeu2026/schedule/session/8182-whats-new-with-monitoring-in-postgresql-19/) 上我会讲它的可观测性改进，包括与本特性一同发布的那些新等待事件。

---

## 立即上手 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-1640-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=1640)

---

## 总结

- **`WAIT FOR` 把同步复制的「每次都付」变成异步的「需要时付」**：写路径不变，只有要求 read-your-writes 的那次读会阻塞，且只等到副本追上。
- **LSN 来自 `pg_current_wal_insert_lsn()` 是有原因的**：它连尚未刷盘的 WAL 都覆盖，是 `synchronous_commit = off` 下最保守的选择。
- **四种模式对应三个阶段的取舍**：`standby_replay` 才能让读看到变更；`standby_write`/`standby_flush` 只证明副本收了 WAL，还读不到。
- **超时处理是必做项**：生产上永远配 `TIMEOUT` + `NO_THROW`，并按 `timeout`/`not in recovery` 分别决定回落主库还是重试。
- **别把它塞进函数或高隔离级别事务**：它必须无快照运行，否则会和 WAL 回放形成自死锁；这是它被设计成 utility 命令的根本原因。
- **真正的落点是连接池与协议感知代理**：普通应用直接调 `WAIT FOR` 需要自带 LSN 传递逻辑，而代理可以做到对应用透明。

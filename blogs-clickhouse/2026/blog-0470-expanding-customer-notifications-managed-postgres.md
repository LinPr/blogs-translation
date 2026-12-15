# 扩展 ClickHouse Managed Postgres 的客户通知

> 原文标题：Expanding Customer Notifications for ClickHouse Managed Postgres
> 原文链接：https://clickhouse.com/blog/expanding-customer-notifications-managed-postgres
> 发布日期：2026-10-26
> 原文作者：Amog Iska

---

## 核心要点

- 8 月上线的第一批通知只有一条：存储使用率超过 **85%** 时告警；现在再补 **5** 条，覆盖非活跃复制槽、计划内切换、计划外故障转移、长事务和连接数。
- 非活跃复制槽的判定标准是「**两小时**观察窗内累计超过 **10 GiB** 未被消费者确认的 WAL」，通知里会带上槽名；属于托管 CDC 服务的槽会被排除。
- 长事务通知的门槛是主库上事务已开启 **至少两小时**，同时覆盖 active 与 idle in transaction 两种状态。
- 连接数通知在使用量达到上限的 **95%** 时触发，留出排查时间而不是等到连接失败。
- 计划内切换与计划外故障转移是两条独立通知，目的是让人一眼分清「这次中断是预期的还是故障恢复」。
- 一个真实案例：某客户收到存储告警后与我们联系，查明是一个闲置复制槽攥住了约 **650 GB** 事务日志。

## 导读

托管数据库最难的部分往往不是跑得起来，而是「出问题时你多久能知道」。这篇文章讲 ClickHouse Managed Postgres 如何从单一存储告警扩展成五条场景化通知。作者先复盘了存储告警在真实客户身上起作用的过程——一个没人用的复制槽悄悄攒了 650 GB WAL——再由这个问题反推需要补哪些信号。读完你会知道每条通知的触发阈值、它想帮你定位的是哪一类故障，以及为什么「Postgres 看起来一切正常」恰恰是最危险的状态。

---

今年 8 月，我们[为 ClickHouse Managed Postgres 引入了客户通知](https://clickhouse.com/blog/managed-postgres-notifications-observability-backups)，最初的规则是存储使用率超过 85% 时给出告警。我们的目标是：有东西需要你关注时主动提醒，而不是让你一直挂着一个 dashboard。

![存储告警邮件，显示存储使用率为 96%](https://clickhouse.com/uploads/postgres_notifications_oct2026_storage_461005ec94.png)

*存储告警的渲染结果，来自我们内部收到的一封测试邮件。这个例子里报的是 96% 使用率。*

这些存储告警已经在帮助客户采取行动。举个例子，有客户在收到告警后主动联系了我们，我们协助他们把磁盘使用量降了回来。

![客户消息，确认存储告警指出了问题](https://clickhouse.com/uploads/postgres_notifications_oct2026_customer_feedback_b891fb003d.png)

*一位客户确认存储告警让 TA 注意到了这个问题。客户信息已隐去。*

这类交流让我们看清了哪些地方可以更主动。我们正在补充更具体的通知，让你更清楚正在发生什么、接下来该查什么。就上面这位客户而言，是一个闲置的复制槽攥住了约 650 GB 的事务日志——而即将上线的「非活跃复制槽」通知正是用来识别这种情况的。

下面是接下来的计划。我们将新增五条通知，分别覆盖非活跃复制槽、计划内切换（switchover）、计划外故障转移（failover）、长事务和连接使用量。

## 非活跃复制槽

应用经常用 Debezium 这类 CDC 工具把变更从 Postgres 流式投递到下游系统。这类管道依赖逻辑复制槽来记录「消费者还有哪些变更没取走」。

即使消费者已经断开，复制槽依然留在 Postgres 里。随着应用写入更多数据，Postgres 会为这个消费者保留预写日志（WAL）。一条被暂停的管道，或者一个被废弃的复制配置，都可能让存储一路增长，而应用表面上看起来一切正常。

即将上线的通知会在两小时观察窗内，识别那些被判定为非活跃、且存在至少 10 GiB 未确认 WAL 的复制槽。通知会列出槽名，让你知道该去查什么。被判定属于我们托管 CDC 服务的槽会被排除在外。

一个常见场景是通过 ClickPipes 从 Managed Postgres 流式同步到 ClickHouse 做分析，而它用的正是逻辑复制槽。这种配置下，你也可以改用 [WalShadow](https://clickhouse.com/blog/introducing-walshadow)：它使用物理 WAL 复制，不再需要逻辑复制槽，从根上避开了这个 WAL 堆积的来源。

![示意图：非活跃复制槽在新写入到来时持续保留 WAL](https://clickhouse.com/uploads/postgres_notifications_oct2026_inactive_slot_7c386e8842.gif)

*示意：非活跃的槽会在新写入到来时继续保留 WAL。即将上线的通知会把它识别出来。*

> 💡 **译注**：复制槽之所以「危险」，是因为它把 WAL 的回收位置钉住了。Postgres 只能清理所有消费者都已确认（`confirmed_flush_lsn` 之后）的 WAL；一个断连的槽永远不会再回 ACK，于是 `pg_wal` 就单向增长，直到磁盘写满、主库被迫停止接受写入。它不是性能问题，而是可用性问题，而且在没有复制槽监控时几乎完全不可见——这就是为什么这条通知盯的是「未确认 WAL 的体量」而不是「槽是否存在」。

## 计划内切换

计划内切换会把一个 standby 提升为你的 Postgres 服务的主库。举例来说，[扩容 CPU、内存或存储](https://clickhouse.com/docs/products/managed-postgres/scaling#how-scaling-works)会先拉起一个替代实例，等它追上数据后再接管主库角色。存储自动扩容走的是同一套流程。切换期间，现有连接会被中断。

即将上线的通知会在切换完成后告诉你这件事，并指明受影响的服务。你的连接串保持不变。如果你正在排查一段短暂中断，这条通知会告诉你主库是在什么时候换的。

![计划内切换通知邮件](https://clickhouse.com/uploads/postgres_notifications_oct2026_switchover_73560c268e.png)

*计划内切换邮件，来自 2026 年 10 月 21 日收到的一封内部测试邮件，已删去一处过时的括注。*

## 计划外故障转移

如果主库变得不可用，配有 standby 的服务可以通过把该 standby 提升为主库来恢复。即将上线的计划外故障转移通知会在这次提升完成后告诉你。

通知会指明受影响的服务，并说明主库已不可用。你的应用可以用同一个连接串重新连接。

![计划外故障转移通知邮件](https://clickhouse.com/uploads/postgres_notifications_oct2026_failover_259478031b.png)

*计划外故障转移邮件，渲染自 2026 年 10 月 22 日收到的一封内部测试邮件。*

把这两条通知放在一起看，就更容易判断一次中断究竟来自计划内切换，还是来自意外故障后的恢复。我们的高可用文档对恢复流程有更详细的说明。

[高可用文档](https://clickhouse.com/docs/products/managed-postgres/high-availability#handling-failures)

## 长事务

有时一个事务在你预期它早就该结束之后仍然开着。它可能还在跑查询，也可能处于 idle 状态——应用在提交或回滚之前一直等着。

取决于它做过什么，一个未关闭的事务可能持有锁、阻塞其他工作，或者让 vacuum 无法回收死行。这会带来表膨胀和查询变慢。

即将上线的通知会在观察到主库上的事务已开启至少两小时时告警。它同时覆盖活跃事务和处于 idle in transaction 状态的事务，并报告检查时该事务的年龄。

这样你就能去确认：这个事务是预期内的，还是被无意中留在那里没关。

## 连接数接近上限

随着你增加应用实例或提高 worker 并发，连接使用量的爬升可能比你预期的更快。连接池通常是按应用实例配置的，因此水平扩容应用会把数据库连接总数成倍放大。

一旦可用连接耗尽，新的应用连接就会失败。即将上线的通知会在使用量达到上限的 95% 时告警，让你在那之前就去排查。

排查时先看是哪些应用占着连接、这些会话是活跃还是空闲。然后检查你的连接池设置，并留意那些应用已经不再使用、但既没有关闭也没有归还到池里的连接。

## 接下来

我们希望 Managed Postgres 在有东西需要关注时主动告诉你，并给出足够的上下文让你能行动。我们会根据客户实际遇到的问题继续扩展通知范围。

你可以在通知设置的 Postgres 区块里，管理当前对你的服务可用的通知的投递方式（包括控制台、邮件和 Slack）。细节见[通知文档](https://clickhouse.com/docs/products/managed-postgres/monitoring/notifications)。

还有别的什么希望我们能提前提醒你？发邮件到 postgres-team-support@clickhouse.com 告诉我们。

---

## 立即上手 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟就能在 ClickHouse Cloud 里开始，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-2793-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=2793)

---

## 总结

- **通知的价值在于「上下文」而不是「事件」**：这五条通知都不只是说「出事了」，而是带上槽名、服务名、事务年龄、当前使用率，让人收到就能直接开始查。
- **五条通知实际上是四个故障域的投影**：复制槽对应「日志回收被钉住」，切换/故障转移对应「主库换了但你可能不知道」，长事务对应「锁与膨胀」，连接数对应「容量耗尽」。
- **阈值是刻意留了缓冲的**：连接数在 95% 就报而不是 100%，存储告警在 85% 就报，长事务和复制槽都要求持续两小时——都是为了在不可逆之前给出行窗口。
- **计划内与计划外分开报，是排障成本上的设计**：两者都表现为「连接中断 + 主库换人」，但一个是预期行为、一个是事故，混在一条通知里会让人多花很多时间确认。
- **CDC 用户有两条路**：继续用逻辑复制槽（并接受这条新通知的守护），或者切到 WalShadow 的物理 WAL 复制，从机制上不再产生复制槽积压。
- 一个容易被忽略的边界：属于托管 CDC 服务的复制槽被排除在通知之外，所以「没收到告警」不等于「没有复制槽在攒 WAL」。

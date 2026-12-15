# 在 ClickHouse Managed Postgres 上试用 WalShadow 一个月，我学到了什么

> 原文标题：What I learned from a month with WalShadow on ClickHouse Managed Postgres
> 原文链接：https://clickhouse.com/blog/a-month-with-walshadow-clickhouse-managed-postgres
> 发布日期：2026-11-06

---

## 核心要点

- 同样的源、同样的目标下，ClickPipes 的延迟由 Sync interval 决定（60 秒默认值实测中位数 **31.1 秒**、最大 **60.7 秒**；1 秒间隔实测中位数 1.43 秒），而 WalShadow 的中位数稳定在 **0.4 秒**，与写入速率基本无关。
- 把写入速率从 1,000 行/秒逐级拉到 200,000 行/秒，WalShadow 的中位数始终落在 **0.37–0.41 秒**，源库 16 vCPU 的 CPU 占用约 10%。
- ClickPipes 在**约 50,000 行/秒**（每小时约 1.8 亿行）附近达到吞吐上限；把 ClickPipe 自身算力从 2 vCPU 扩到 8 vCPU 只换来 10–20% 改善，实测约 55,000 行/秒。
- 应用只写 Postgres、聚合从 ClickHouse 读的模式跑通了：30 分钟内每 30 秒比对一次，**61 次全部一致**；加列、建新表、建索引这三种 schema 变更都没有中断复制。
- WalShadow 会给目标表加三列 `_is_deleted`、`_commit_ts`、`_lsn`；初始加载（来自备份）的行上 `_commit_ts` 和 `_lsn` 是固定值，基于它们的 TTL 会把这些行整批删掉。
- 复制的顺序是提交顺序：源库上有一个 200 万行的大事务时，其后提交的小事务要等几分钟才能在目标端出现。

## 导读

这篇是一位日本 DBA 在 Private Preview 阶段用满一个月 WalShadow 之后的实测报告，回答的是「Managed Postgres 到 ClickHouse 的两条复制路径到底差在哪、能不能让应用只写 Postgres」。他把 ClickPipes 和 WalShadow 挂在同一个源库上同时复制到同一个 ClickHouse Cloud 服务的两个数据库，因此排除了时间与源库状态的干扰。结论是两条路径的分工其实很清楚：ClickPipes 适合源库不在 ClickHouse 托管体系内的场景，延迟可调但受吞吐上限约束；WalShadow 因为 ClickHouse 同时管住源和目标两端，能直接读物理 WAL，延迟几乎恒定。文章还记录了四类运维事件（重启、变配、目标停机、自动 idle）和六个 Private Preview 期间被发现并修复的问题，读完你能判断这套方案在什么条件下值得上、以及用目标表时要避开哪些坑。

---

> 本文是来自 Hidehiko ASAHI 的客座文章，他是日本一家 IT 公司的数据库工程师、AWS Community Builder。

> **Note**：本文所有内容都是 2026 年 9 月和 10 月期间在 Private Preview 中的 WalShadow 上测试的，所有数字反映的都是当时那个环境。正式可用（GA）之前，默认值和行为都可能变化。

## 摘要

- 当你用 ClickHouse 分析 Postgres 的变更时，复制延迟能压到多低是一个关键的设计考量
- 按固定间隔攒批写入，让你可以通过调整间隔在复制延迟与写入频率之间做取舍，上限是管道能处理的写入速率。而直接读 WAL——因为 ClickHouse 同时管理着这套栈的两端，所以读 WAL 是可行的——在我提高写入速率的过程中让延迟几乎保持不变
- 应用只写 Postgres，复制在 schema 变更和运维事件期间都能继续，无需任何人工干预。不过使用目标端的表会带来一些注意事项，这些注意事项源自 WalShadow 的工作方式
- 我在 Private Preview 期间报告的问题都已修复，而且每个修复我都能用同样的步骤复现确认

## 事情的起因

前段时间，我自己在 EC2 上部署了开源的 `walshadow`，用它把 Postgres 复制到 ClickHouse Cloud。一位 ClickHouse 团队成员看到了这件事并联系了我，于是我得到了试用 ClickHouse Managed Postgres 内置托管版 WalShadow（Private Preview）的机会。

Managed Postgres 里的「Sync to ClickHouse」页面提供两种复制方式：已有的 ClickPipes，以及新增的 WalShadow。

![Figure 1: Choosing between ClickPipes and WalShadow in the first step of the "Sync to ClickHouse" wizard](https://clickhouse.com/uploads/01_select_replication_engine_1_b1949de1a5.jpg)
*图 1：「Sync to ClickHouse」向导的第一步，在 ClickPipes 与 WalShadow 之间做选择*

ClickPipes 是一条全托管的数据管道，通过 Postgres 的逻辑复制接收变更。源库不必是 Managed Postgres；Amazon RDS 上的 Postgres、Google Cloud SQL 等也可以<sup><a href="#reference-1">1</a></sup>。

WalShadow 不使用逻辑复制。它接收的是副本会收到的同一份物理 WAL，在 Postgres 之外解码，然后把结果按块直接写入 ClickHouse<sup><a href="#reference-2">2</a></sup>。这种做法之所以可行，是因为 ClickHouse 同时管理着这套栈的两端——Postgres 源和 ClickHouse 目标，从而能从 WAL 到 ClickHouse 走一条原生路径。大多数托管 Postgres 服务不会把物理 WAL 暴露给客户<sup><a href="#reference-2">2</a></sup>。WalShadow 的文档建议：当你需要最低延迟和最小的复制开销时选它<sup><a href="#reference-3">3</a></sup>。

> 💡 **译注**：为什么「直接读物理 WAL」能把延迟压下来，而逻辑复制不能？逻辑复制要求 Postgres 自己把 WAL 解码成行级变更，再通过复制槽发给订阅端，这条路径受 `wal_sender`、复制槽、批量发送节奏的限制，而且每个数据库各自解码。物理 WAL 是字节流，解码发生在 Postgres 之外、按表切块并行做，链路里少了一整段「Postgres 内部排队」。代价是它需要访问物理 WAL 文件，而托管服务通常不给客户这个权限——所以只有 ClickHouse 同时管住源和目标时这条路才成立。这也解释了后面为什么 WalShadow 的延迟是 0.4 秒量级且几乎恒定：它的下限由 flush timeout 和网络决定，而不是由「多久攒一批」决定。

在一个多月的测试中，我检查了这几件事：在同一个源、同一个目标下两种方法的差异有多大；当应用只写 Postgres 时，目标端的聚合是否仍然正确；以及运维事件是否需要用户采取任何操作。

## 测试环境

| 项目 | 详情 |
|---|---|
| 源库 | ClickHouse Managed Postgres（东京，PostgreSQL 18.6）。对比两种方法时用 16 vCPU，应用与运维测试大多用 2 vCPU（各节单独注明） |
| 目标端 | ClickHouse Cloud（东京，2 副本，每副本 16 GiB / 4 vCPU） |
| 负载 | 从我的笔记本（WSL2 上的 Python）发起：延迟探针行（每秒 1 行）、用 `generate_series` 的批量 INSERT，以及一个订单应用（在一个事务里写入订单及其明细行，每秒 100 个订单） |

对比时我用的是 16 vCPU，这也是 WalShadow 开发团队推荐的规格，以免源库的 CPU 成为瓶颈。

## 并排测量 ClickPipes 与 WalShadow 的延迟

首先，我在同一个源库上同时配置了 WalShadow 和 ClickPipes，把它们复制到同一个 ClickHouse Cloud 服务里的两个数据库。因为两种方法复制的是同一时刻的同一批写入，一天中的时间差别或源库状态差别都不会影响比较。

![Figure 2: Test setup. One source, two methods, two databases in the same ClickHouse Cloud service](https://clickhouse.com/uploads/02_replication_benchmark_test_setup_color_coded_1_88c50de5aa.png)
*图 2：测试设置。一个源、两种方法、同一个 ClickHouse Cloud 服务中的两个数据库*

ClickPipes 有两个同步设置：Sync interval，决定它多久往目标写一次；Pull batch size，决定它一次读多少行（默认 100,000 行）。两个阈值任一满足，它就开始写<sup><a href="#reference-4">4</a></sup>。WalShadow 有一个 Flush timeout 设置，即它在写入目标之前最多等待多久。在这些测量的中途，开发团队把 WalShadow 的 Flush timeout 改成了 200 ms<sup><a href="#reference-5">5</a></sup>。表里的数值都来自改动之后。

我测量的延迟是从「一行在源库被插入并提交的那一刻」到「该行在目标端可见的那一刻」，用的是同一台笔记本上的同一个时钟。我每 0.1 秒轮询一次目标端。下表是三次运行，每次 120 行、每秒 1 行。我把 ClickPipes 的 Sync interval 分别设为 60 秒（默认值）、10 秒和 1 秒，每次运行同时测量 WalShadow。文档建议把 Sync interval 保持在 10 秒以上；我之所以用 1 秒，只是想看看它的行为<sup><a href="#reference-4">4</a></sup>。

| ClickPipes Sync interval | ClickPipes 中位数 / 最大 | WalShadow（同一时间测得）中位数 / 最大 |
|---|---|---|
| 60 s（默认） | 31.10 到 31.14 s / 60.62 到 60.69 s | 0.38 到 0.40 s / 0.49 到 0.75 s |
| 10 s | 5.56 到 5.60 s / 10.68 到 10.74 s | 0.38 到 0.39 s / 0.48 到 1.42 s |
| 1 s | 1.43 到 1.44 s / 1.72 到 1.75 s | 0.38 到 0.40 s / 0.47 到 0.49 s |

![Figure 3: Latency distribution for ClickPipes and WalShadow at a low write rate (1 row per second, 360 rows per setting; black vertical lines mark the medians)](https://clickhouse.com/uploads/03_low_write_rate_latency_distribution_yellow_1_cfc3fc7f34.png)
*图 3：低写入速率下 ClickPipes 与 WalShadow 的延迟分布（每秒 1 行，每个设置 360 行；黑色竖线标记中位数）*

ClickPipes 的延迟由你选择的 Sync interval 主导，最大值几乎正好等于 Sync interval。当写入变多时，ClickPipes 会在攒到 100,000 行时就开始写、而不等满 60 秒，所以延迟甚至比每秒 1 行时更低。如果你的用例能接受几十秒的延迟，默认值直接就能用；如果需要更新的数据，可以缩短间隔，前提是写入速率不超出管道的处理能力（见下文）。

WalShadow 的中位延迟在每次运行中都在 0.4 秒左右，最大值有一次达到 1.42 秒。接下来我把写入速率从 1,000 行/秒逐步提高到 200,000 行/秒（每档 3 分钟）。每一档 WalShadow 的中位数都保持在 0.37 到 0.41 秒之间，200,000 行/秒那一档的最大值是 1.71 秒。此时源库（16 vCPU）的 CPU 占用约为 10%。

对 ClickPipes，我在 WalShadow 跑同样的档位时同步测量了默认 Sync interval 60 秒的情况，之后又在同样规格（16 vCPU）的全新源库上把 Sync interval 设为 1 秒重跑了一遍。1 秒的那轮没有挂 WalShadow，其他设置（例如 100,000 行的 Pull batch size）保持默认。每一档都等目标端追上之后才开始下一档。

| 写入速率（行/秒） | ClickPipes，Sync interval 1 s：中位数 / 最大 | ClickPipes，Sync interval 60 s（默认）：中位数 / 最大 | WalShadow：中位数 / 最大 |
|---|---|---|---|
| 1,000 | 1.50 s / 1.75 s | 31.26 s / 60.79 s | 0.38 s / 0.48 s |
| 5,000 | 1.48 s / 1.76 s | 10.37 s / 19.93 s | 0.40 s / 0.51 s |
| 20,000 | 1.00 s / 1.89 s | 3.16 s / 5.31 s | 0.37 s / 0.50 s |
| 50,000 | 1.48 s / 2.06 s | 2.15 s / 2.81 s | 0.40 s / 0.51 s |
| 75,000 | 43.8 s / 87.6 s | 36.8 s / 130.2 s | 0.41 s / 0.54 s |
| 100,000 | 87.2 s / 173.6 s | 78.0 s / 153.9 s | 0.40 s / 0.52 s |
| 200,000 | 258.9 s / 522.6 s | 154.6 s / 306.8 s（180 行中只有 114 行在测量窗口内到达） | 0.38 s / 1.71 s |

![Figure 4: Latency as the write rate increases (3 minutes per step, median and max, log scale)](https://clickhouse.com/uploads/04_latency_by_write_rate_yellow_1_e97b26e4e2.png)
*图 4：延迟随写入速率的变化（每档 3 分钟，中位数与最大值，对数刻度）*

在 50,000 行/秒以内，ClickPipes 的延迟跟着设置走：1 秒间隔时是 1 到 1.5 秒；即使设成 60 秒也只有几秒，因为 100,000 行的批次先被填满了。从 75,000 行/秒开始，无论哪种设置，延迟都在同一档内持续增长。75,000 行/秒配 1 秒间隔时，第一分钟的中位数是 15 秒，最后一分钟到了 74 秒。从每一档结束后目标端追上所需的时间看，ClickPipes 在每一档处理的都是约 50,000 行/秒，也就是每小时 1.8 亿行。缩短 Sync interval 只能减少行在写入前等待的时间，并不改变管道的处理能力。这里源库的 CPU 占用同样在 10% 左右，所以源库还有余量。我还在设置里把 ClickPipe 自己的算力从 2 vCPU 扩到 8 vCPU，用 1 秒间隔把 75,000、100,000 和 200,000 行/秒重跑了一遍。中位延迟分别是 34.7、72.5 和 224.6 秒，改善幅度 10–20%。从追上所需时间推算，管道处理约 55,000 行/秒，它的 CPU 占用一直维持在 8 核里的约 2 核。

除了延迟，我也检查了两种方法复制出来的数据是否相同。在每个检查点上（总共九次），我比较了源库和两个目标端的行数、求和与 MD5 哈希，全部一致。最后一次检查时，加载表里的全部 85,618,571 行在三处都一致。在后来的 ClickPipes 运行中，所有档位跑完之后源库与目标端的 108,178,569 行也一致。

{{< figure src="/images/posts/clickhouse/blog-0037-a-month-with-walshadow-clickhouse-managed-postgres/01-compare.svg" caption="两条复制路径的分工：ClickPipes 走逻辑复制、延迟由 Sync interval 主导且受管道吞吐上限约束；WalShadow 直接解码物理 WAL，因为 ClickHouse 同时管住源与目标两端，所以延迟几乎恒定。" >}}

## 应用真的只需要写 Postgres 吗？

从这里开始，我只用 WalShadow 来测试一种模式：应用只写 Postgres，聚合从 ClickHouse 读。源库是 2 vCPU 的实例。

我把订单应用跑了 30 分钟。每 30 秒，我在目标端聚合「截至 1 分钟前的 5 分钟窗口」内的订单数与营收，并与同一时间点的 Postgres 结果比较。61 次比较全部一致。过程中我给 orders 表加了一列、新建了一张应用会写入的表，还建了一个索引。这三种情况下复制都没有中断，也无需我做任何操作。新增的列立刻出现在目标端；新表在我创建后约 11 秒去检查时已经在目标端了。停止负载之后做了一次完整比对，连计数、求和与按状态的分组都一致。

在 WalShadow 向导的表选择步骤里，如果针对 schema 选择「Select all tables」，新表会被自动纳入。如果你逐个挑表，之后创建的表就不会被包含。对于不断加表的应用，选择「Select all tables」意味着以后不用手工补上新表。

WalShadow 会给目标表加三列：用于删除的 `_is_deleted`、用于提交时间的 `_commit_ts`，以及用于 WAL 位置的 `_lsn`。以下是在目标表上使用时需要注意的地方。这些都不是 bug，而是 WalShadow 工作方式的必然结果。

- 当一个事务写入两张表时，目标端可能会短暂地只在其中一张表上看到变更。这是因为 WalShadow 按表构建块并并行写入<sup><a href="#reference-2">2</a></sup>，开源文档也把这一点列为限制<sup><a href="#reference-6">6</a></sup>。最终的状态是一致的
- 如果你在目标表上创建物化视图，通过 CDC 到达的行也会流进这个视图。更新行的新版本以及 `_is_deleted = 1` 的行会原样传过来，因此你需要决定这个视图如何处理行版本和删除
- 对于初始加载中从备份载入的行，`_commit_ts` 和 `_lsn` 在每一行上都是同一个固定值，而不是按提交取值。当我基于 `_commit_ts` 加了一个 TTL 时，这些行在 TTL 刚加上之后就被全部删除了。如果你要拿这些列做耗时计算或 TTL，请只对通过 CDC 到达的行使用
- 给目标表加列、加 TTL 或加 projection 都不会中断复制（我是在把 `deduplicate_merge_projection_mode` 设为 `rebuild` 之后才加上 projection 的）。如果你 DROP 一张目标表，它会在源表下一次变更时被重新创建为空表，之前的行不会恢复

复制按提交顺序推进。如果有一个大事务（比如月末结账），排在它后面的小写入就得等这个大事务到达目标端。在 2 vCPU 的源库上，当我在一个事务里插入 200 万行时，期间提交的行要几分钟才出现在目标端。这就是按提交顺序复制的行为方式。遇到大批量更新时，要为延迟增长做好准备。

## 运维事件：重启、变配与目标停机

在托管服务里，源库重启、源库变配、目标端停机都会因用户操作或维护而发生。我把每种场景各测了一次，看复制会怎样。

| 事件 | 源库 | 结果 |
|---|---|---|
| 重启源 Postgres | 2 vCPU | WalShadow 在 Postgres 启动后约 0.1 秒重连。控制台里显示的 WalShadow uptime 没有重置 |
| 源库变配 | 2 → 4 → 2 vCPU | 每次服务切到新节点，WalShadow 都自动重连到新节点。每 5 秒插入一次的延迟探针行一行都没丢 |
| 停止再启动目标服务 | 16 vCPU | WalShadow 在服务启动后约 1 分钟自行恢复，目标端的行数与源库一致 |
| 目标端自动 idle | 2 vCPU | 源库上的写入把 idle 的目标端唤醒，WalShadow 没有停止就追上了 |

![Figure 5: WalShadow after resizing the source from 2 to 4 vCPU. Status remained Running and Uptime did not reset](https://clickhouse.com/uploads/05_walshadow_status_after_resizing_1_2a47956657.jpg)
*图 5：把源库从 2 vCPU 变配到 4 vCPU 之后的 WalShadow。状态保持 Running，Uptime 没有重置*

向导里默认的 Flush timeout 是 500 ms。即使用默认值，延迟也在 1 秒以内，把 timeout 降到 200 ms 则能进一步降低延迟。

从创建 WalShadow 到复制开始的时间，10 月份 7 次配置下来是 2 到 7 分钟。9 月底到 10 月 1 日之间，有几次配置花了 15 到 20 分钟。从我观察到的情况看，初始加载似乎是用每日备份加上其后的 WAL 构建的。

一个功能建议：目前要知道 WalShadow 的复制已经停止，唯一办法是看控制台里的 Status。ClickPipes 提供暂停与恢复，还有 Logs 页面，目标端停机时它还给我发了邮件通知。按照文档说法，「运维与更细粒度的指标」在路线图上<sup><a href="#reference-3">3</a></sup>。给 WalShadow 做一套类似的通知会让运维更轻松。

## Private Preview 期间报告并修复的问题

我通过一个共享 Slack 频道与开发团队沟通。我把发现的问题连同复现步骤和时间戳一起报告；修复发布后，我用同样的步骤再验证一遍。以下是主要问题，按修复确认的顺序排列。

| 我发现的 | 报告时间 | 修复确认 | 修复后 |
|---|---|---|---|
| 列类型变更（int → bigint）后复制停止 | 9 月 24 日 | 9 月 25 日 | 复制继续，目标端的列自动从 Int32 拓宽为 Int64。超出 int 范围的值得以准确复制，与源库一致 |
| 源库变配（切换到新节点）后 WalShadow 没有重连，即使重建也不启动 | 9 月 24 日 | 9 月 25 日（重建时会启动），10 月 7 日（自动重连） | 经过两次变配，它都在我没有任何操作的情况下重连了 |
| 手工停止再启动目标端之后，WalShadow 卡在错误状态、没有恢复（团队说它触发了重启次数上限） | 9 月 28 日 | 10 月 2 日 | 在 Start 之后约 1 分钟自行恢复 |
| 在没有主键的表上（带 REPLICA IDENTITY FULL），初始加载坍缩成一行。更新行的旧版本和已删除的行留在目标端。主键值被改写时，旧主键那一行也留了下来 | 9 月 28 日 | 初始加载 10 月 7 日，其余 10 月 13 日 | 初始加载包含全部行。目标表的 ORDER BY key 现在包含所有列，旧版本与已删除的行都不再残留。旧主键会写入一行 `_is_deleted = 1` |
| 对于每日备份之后创建的表，大到需要存进 TOAST 的值会让初始加载失败 | 9 月 26 日 | 10 月 16 日 | 初始加载及其后的变更与源库一致，连具体的值都对得上 |

修复从报告后几天到几周内陆续到位。其中一些还以变更的形式发布在开源 `walshadow` 仓库里，所以事后我能看到根因。举例来说，变配之后即使重建也启动不了的那个问题，原因是源库切换到新节点时 timeline 会前进，而 WalShadow 却仍试图从旧 timeline 恢复。我报告的东西进入了产品，而且每个修复我都能用同样的步骤确认。作为 preview 参与者，这个体验很愉快。

## 我的感受

两者之间的选择，始于你的 Postgres 跑在哪里。

- ClickPipes 是运行在 ClickHouse Managed Postgres 之外的 Postgres 上的可靠工具，比如跑在 Amazon RDS 或 Google Cloud SQL 上<sup><a href="#reference-1">1</a></sup>。在这次测试里它处理了约 50,000 行/秒，数据与源库一致。只要写入速率不超出管道处理能力，你可以用 Sync interval 调节延迟，而且它还自带暂停/恢复和 Logs 页面等运维功能
- 如果你的 Postgres 跑在 ClickHouse Managed Postgres 上，WalShadow 是实时分析的最佳选择。它的性能优势来自 ClickHouse 同时管理这套栈的两端，从而能从 WAL 到 ClickHouse 走一条原生路径<sup><a href="#reference-2">2</a></sup>。在我测试的每一个写入速率下，中位延迟都保持在 0.4 秒左右，所以我不会把它只限定在特殊的低延迟场景

用 WalShadow 的过程中，我感受到它对延迟和用户体验的双重重视。当我在写 Postgres 之后立刻打开 ClickHouse 那一侧的仪表盘，数据已经在那儿了。做分析复制时那种「到底显示了没有」的时刻就此消失，这让 WalShadow 成了一个用起来很舒服的工具。

借助 WalShadow，我可以搭出这样一个结构：应用只写 Postgres，ClickHouse 侧的聚合无需额外工作就会更新。有了约 0.4 秒的延迟，分析本身就能成为应用的一部分、显示刚刚写入的内容，这使应用成为实时的，而不只是准实时的。需要注意的地方是表选择、目标表的使用方式以及大事务，这些前文都已覆盖。

## 收尾

- 从 1,000 到 200,000 行/秒的每个写入速率下，WalShadow 的中位延迟都在 0.4 秒左右。ClickPipes 的延迟在约 50,000 行/秒以内跟随 Sync interval 设置，超过之后无论怎么设置、无论管道算力多大都会增长。两种方法复制的数据都与源库一致
- 在应用写入、schema 变更、源库重启与变配、目标端停机与自动 idle 这些过程中，复制都无需任何人工干预而继续
- Private Preview 期间报告的问题都已修复，而且每个修复我都能用同样的步骤确认

### 参考资料

<a id="reference-1"></a>

1. [ClickPipes for Postgres](https://clickhouse.com/docs/integrations/clickpipes/postgres)（ClickPipes Postgres CDC 文档，含支持的源库列表）

<a id="reference-2"></a>

2. [Introducing WalShadow](https://clickhouse.com/blog/introducing-walshadow)（ClickHouse 博客。WalShadow 如何读取物理 WAL 并按表并行写入块）

<a id="reference-3"></a>

3. [Sync to ClickHouse with WalShadow](https://clickhouse.com/docs/products/managed-postgres/sync-to-clickhouse/walshadow)（Managed Postgres 文档。何时选择 WalShadow，以及 Private Preview 的注意事项）

<a id="reference-4"></a>

4. [Postgres ClickPipe Sync Control](https://clickhouse.com/docs/integrations/clickpipes/postgres/sync_control)（Sync interval 与 Pull batch size 的默认值、任一满足即写入，以及把间隔保持在 10 秒以上的建议）

<a id="reference-5"></a>

5. 团队没有透露改动前的值。改动之前，中位延迟约为 1.1 秒。开发团队说他们计划把 200 ms 变为新的默认值。后来在 10 月初，向导开始允许用户自行设置 Flush timeout（默认 500 ms；见运维事件那一节）

<a id="reference-6"></a>

6. [walshadow: Limitations](https://github.com/ClickHouse/walshadow/blob/main/docs/limitations.md)（开源文档。一个事务中对不同表的变更可能在 ClickHouse 中不同时刻才可见）

---

## 立即开始使用 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟内就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-2901-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=2901)

---

## 总结

- **两条路径的分界线是「源库归谁管」**：ClickPipes 面向 ClickHouse 托管体系之外的 Postgres（RDS、Cloud SQL 等），WalShadow 要求源库是 Managed Postgres。不是二选一的性能之争，而是部署形态决定。
- **ClickPipes 的延迟是「可调但受限」**：Sync interval 决定下限，约 50,000 行/秒的管道吞吐决定上限。把 ClickPipe 算力从 2 扩到 8 vCPU 只换来 10–20% 改善，说明瓶颈不只在管道自身算力上——加间隔、加算力都不能突破这个量级。
- **WalShadow 的 0.4 秒是「结构性的」而不是「调出来的」**：直接读物理 WAL、绕开逻辑解码，让延迟与写入速率解耦，所以 1,000 行/秒和 200,000 行/秒的中位数几乎一样。
- **用目标表要绕开 `_commit_ts` 与 `_lsn` 的初始加载陷阱**：来自备份的行这两列是固定值，基于它们的 TTL 会把整批历史行一次删掉；需要做 TTL 或耗时计算时，只对走 CDC 的行生效。
- **提交顺序复制有代价**：一个大事务会把它后面提交的小写入一起堵住。月末结账、批量回填这类操作要预期目标端延迟上涨，而不是当成异常。
- **Preview 期的问题值得逐条核对版本**：文中六个问题（类型变更、变配后不重连、目标停机后卡错、无主键表初始加载坍缩、TOAST 值导致初始加载失败）现在都已修复，但默认值（Flush timeout 从 500 ms 到 200 ms）仍在变，上线前应重新验证一遍。

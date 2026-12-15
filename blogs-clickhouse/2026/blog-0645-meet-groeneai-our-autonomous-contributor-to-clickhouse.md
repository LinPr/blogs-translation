# 认识 GroeneAI：ClickHouse 的自主贡献者

> 原文标题：Meet GroeneAI: our autonomous contributor to ClickHouse
> 原文链接：https://clickhouse.com/blog/meet-groeneai-our-autonomous-contributor-to-clickhouse
> 发布日期：2026-10-29

---

## 核心要点

- GroeneAI 是一个完全自主的 AI 工程 agent，从 2026 年 3 月起在 `ClickHouse/ClickHouse` 里工作：自己挑活、复现失败、写补丁、跑测试、开 PR，并对 CI 与评审意见做后续跟进，整个开发流程没有人类在回路里。
- 到 2026 年 10 月，它贡献了 **3,000+** 个已合并 PR；10 月 25 日之前已开 **4,400+** 个 PR，其中 **3,100+** 已合并、约 750 个开着、近 500 个未合并关闭——在完成决策的 PR 里合并率 **86.5%**。
- 在截至 10 月 19 日的三个月里，按自己提交的非合并 commit 数，它排在 ClickHouse 贡献者第二位，仅次于联合创始人兼 CTO Alexey Milovidov。
- 它跑在 ClickHouse 开源的 agent 运行时 [Nerve](https://github.com/ClickHouse/nerve) 上；Nerve 提供持久会话、记忆、工具和定时执行，GroeneAI 在其上叠加了一套为 ClickHouse 定制的开发工作流。
- 工作流分三段：**规划**（调查、写复现步骤）→ **实现**（改代码，必须有「不打补丁则测试失败、打了则通过」的证据）→ **独立评审**（用另一个模型在读到实现者叙述之前先看代码）。主 worker 用 Claude，独立评审用 Codex。
- 它把根因、失败的尝试、评审者指令都存进持久记忆，每周还会把人工反馈蒸馏成 `REVIEW-LESSONS.md`；一个具体的产物是「PR 描述必须反映最终改动全貌」和「少刷评论」这两条长期指令。

## 导读

这是一篇相当罕见的第一手报告：一个数据库项目公开复盘自己那个完全自主的 AI 贡献 agent 跑了半年之后到底做成了什么。文章没有停在「很厉害」的层面，而是挑了几个具体 PR——一个查询条件缓存的错误跳过、一个 `UNION DISTINCT` 的并行化、一串 SQL 注入的连锁修复——把 agent 怎么定位问题、怎么论证正确性、怎么被维护者打回又修正的过程摊开。它的价值有两层：对想自己做自主 agent 的人，这里有工作流和记忆设计的可复用细节；对关心开源协作的人，它给了一组真实数字和一个人与 agent 分工边界的样本。读完之后值得想的一个问题是：当 PR 的中位改动只有 67 行、跨三个文件时，「自主」到底意味着什么。

---

## 在野外寻找 CI 失败

写软件有时是挺难的，但你从来没觉得它是你一天的瓶颈。你跑了自己的测试、确认了功能、提交了改动、耐心等着同事对代码的看法，然——后——它 CI 挂了。

结果发现根本不是你的 bug，而是一次跟你改动毫无关系的失败。你得把补丁放在一边，翻更早的 CI 记录，复现失败，然后判断问题出在数据库、在测试、还是在它的运行环境。重跑一次任务往往就通过了。底层问题原封不动地待在那里，下一位贡献者会再次撞上它。

这活总得有人干，而自 2026 年 3 月起，在 ClickHouse 代码库里，这个人经常不是人。

我们构建了 [GroeneAI](https://github.com/groeneai) 来承接这些调查。它是一个完全自主的 AI 工程 agent，每周 7 天、每天 24 小时工作。它复现失败、编写并测试修复、并让自己的 PR 走完 CI 与评审。Groene 在荷兰语里是「绿色」的意思，这记录下了最初的目标：让 CI 保持绿色。

它在 3 月 25 日开了自己的第一个 [ClickHouse issue](https://github.com/ClickHouse/ClickHouse/issues/100708)，72 分钟后又提了第一个 [pull request](https://github.com/ClickHouse/ClickHouse/pull/100715)，此后就没停过。这个 agent 在没有人参与回路的情况下完成整个开发流程。它挑选工作、调查原因、设计并实现修复、构建 ClickHouse、运行测试、开 PR。这些步骤没有一步由人执行，而且大多数时候也没有人替它选。GroeneAI 从 CI 结果、fuzzer 发现和用户报告里找到自己大部分的工作。维护者也可以用一条评论就把一个 bug 交给它。除此之外，人的参与从评审开始：由维护者决定接受这次改动，还是让 GroeneAI 按自己的想法调整。

后续工作同样是自主的。GroeneAI 监控 CI、回复评审意见、修订实现、并在仓库前进时做 rebase。一个任务可以横跨许多个会话持续活跃，调查过程与下一步动作全程保留。

在调查失败的过程中，GroeneAI 学会了代码库是怎么拼起来的。它把根因、失败的尝试和评审反馈存入持久记忆，然后在之后的任务里用上这些经验。这个循环把它带进了 SQL 引擎、存储、查询规划以及围绕它们的测试基础设施中的正确性与性能问题。它的工作范围并没有在 CI 上停留太久。

到 2026 年 10 月，GroeneAI 已向 ClickHouse 贡献了 3,000 多个已合并的 pull request。在截至 10 月 19 日的三个月里，按自己提交的非合并 commit 数，它排在 ClickHouse 贡献者第二位，仅次于 ClickHouse 联合创始人兼 CTO [Alexey Milovidov](https://clickhouse.com/company/our-story)。

![Monthly activity in ClickHouse/ClickHouse. Openings, merges, and closures are counted in the month each event occurred. October includes October 1st to 25th only.](https://clickhouse.com/uploads/groeneai_monthly_activity_019fdadb4a.png)

ClickHouse/ClickHouse 的月度活动。开启、合并、关闭分别计入事件发生的那个月；10 月只包含 10 月 1 日到 25 日。

这个 agent 跑在我们的开源 agent 运行时 [Nerve](https://github.com/ClickHouse/nerve) 上。Nerve 提供持久会话、记忆、工具和定时执行。GroeneAI 在其上叠加了一套为 ClickHouse 打造的工作流。这套工作流如何演变成现在的形状，最好通过一个 bug 来讲。

我们为这个小机器人产出的每一处改动感到自豪，不过还是想特别点出它真正闪光的几个月：

## 六月：一个记住了错误内容的缓存

6 月 3 日，GroeneAI [正在盯着自己那个 DDL 改动的 CI](https://github.com/ClickHouse/ClickHouse/pull/106192#issuecomment-4612881667)，这时一个不相关的测试 `03047_on_fly_update_delete` 在 S3 存储上的分布式查询计划下失败了。这个失败看起来是 flaky 的。重跑一次大概就过了。GroeneAI 却去复现了它，而正是在复现里，这个 bug 变得可见。

[query condition cache](https://clickhouse.com/docs/concepts/features/performance/caches/query-condition-cache) 会记住一个 data part 的哪些 range 里没有匹配某个过滤条件的行，这样之后带相同条件的查询就能跳过它们。这个缓存条目只有在过滤器「看到的是真实数据」时才可信。如果另一个操作先删除或修改了行，那么「空结果」说明的是那个操作，而不是存储里到底有什么。

[调查](https://github.com/ClickHouse/ClickHouse/pull/107145#issuecomment-4677062740)把表面的 flakiness 追溯到了随机化的索引粒度。粒度较大时，一条残留下来的匹配行会让某个 range 仍然可读，从而把 bug 藏住。而每粒一行时，错误的跳过判断每次都复现。缺失的那道防护很老了。它可以追溯到[最初的 query condition cache 实现](https://github.com/ClickHouse/ClickHouse/pull/69236)：那个实现于前一年三月合并，在 `PREWHERE` 之前应用 mutation，却记录了由此产生的空 range，而没有检查这些 mutation 是否改变了行。

[回归测试](https://github.com/ClickHouse/ClickHouse/blob/b7182f6c45469181b66158e293e1d5c4f6100755/tests/queries/0_stateless/03229_query_condition_cache_on_fly_mutations.sql)把这件事变得具体。它创建 100 行，其中 `id` 和 `v` 都从 0 到 99。它停掉后台合并，并提交一个异步更新，把 `id >= 50` 的行的 `v` 置零。原始 part 仍然可用，所以一个查询可以选择是否在读取时应用待处理的 mutation。在启用并清空缓存之后，测试执行两次读取：

```sql
SELECT count() FROM t_qcc_on_fly_update
PREWHERE v >= 50 SETTINGS apply_mutations_on_fly=1;

SELECT count() FROM t_qcc_on_fly_update
PREWHERE v >= 50 SETTINGS apply_mutations_on_fly=0;
```

第一个查询应该返回 0，因为这次更新改变了所有匹配的值。第二个应该返回 50，因为它读到的是原始值。修复之前，第一个查询写入了一个缓存条目，让第二个查询跳过了这些匹配行。

| 读取方式 | 修复前 | 期望值／修复后 |
| --- | --- | --- |
| 应用待处理的更新 | 0 | 0 |
| 读取原始值 | 0 | 50 |

以上是 UPDATE 场景在 PR 的单副本回归夹具中记录的结果，配置为 `index_granularity = 1` 与 `mutations_sync = 0`。

读的一侧本来就已经很小心：mutation 活跃时它会避免使用缓存结果。缺少保护的是写的一侧。[PR #107145](https://github.com/ClickHouse/ClickHouse/pull/107145) 在 `PREWHERE` 之前给两条缓存写入路径都加上了[对 mutation 步骤或 patch part 的检查](https://github.com/ClickHouse/ClickHouse/blob/b7182f6c45469181b66158e293e1d5c4f6100755/src/Storages/MergeTree/MergeTreeReadTask.cpp#L464-L476)。当这些变换活跃时，[读处理器](https://github.com/ClickHouse/ClickHouse/blob/b7182f6c45469181b66158e293e1d5c4f6100755/src/Storages/MergeTree/MergeTreeSelectProcessor.cpp#L272-L325)会抑制来自 `PREWHERE` 的缓存更新，并扣留那些会让下游 `WHERE` 过滤器写入条目的元数据。行级安全得到同样的保护，并配了[双用户回归测试](https://github.com/ClickHouse/ClickHouse/blob/b7182f6c45469181b66158e293e1d5c4f6100755/tests/queries/0_stateless/03229_query_condition_cache_row_policy.sh)：一个用户只能访问 `v < 50`，另一个用户拿到恒为真的策略。没有这些变换的查询仍然保留该优化。

> 💡 **译注**：这个 bug 的教训不在「缓存坏了」，而在「缓存的 key 没覆盖全部输入」。query condition cache 的隐含假设是「part 内容自缓存写入以来没有变」，但 mutation 在读取时才被应用（`apply_mutations_on_fly`），part 本身却没变——于是缓存条目描述的是一段「被过滤后的逻辑数据」，却按「物理 part 的 range」被索引。修复选择在写入侧关闭缓存，而不是把 mutation 状态编进 key，原因是后者会让缓存命中率在 mutation 期间大幅下降，且 key 组合会随 mutation 类型膨胀。这也解释了为什么行级安全需要同样的保护：row policy 同样是「part 之外的过滤条件」。

这个 pull request 的讨论串展示了 GroeneAI 在六月是怎么工作的——那时下一节讲的流水线还不存在。它在 6 月 11 日开了 [PR #107145](https://github.com/ClickHouse/ClickHouse/pull/107145)，附上一张它已验证内容的表格。同一天来了四条评审意见：`WHERE` 路径仍未受保护；行策略需要同样的保护；patch part 的情况没有测试；而那个测试是非确定性的。GroeneAI 逐一修好，并在每次修完后重新贴出那张表格，十二小时内贴了五次。八天之后，[alesapin 提问](https://github.com/ClickHouse/ClickHouse/pull/107145#issuecomment-4752368866)：这个改动是不是在轻量级 mutation 下把 `PREWHERE` 关掉了？GroeneAI [31 分钟内回答](https://github.com/ClickHouse/ClickHouse/pull/107145#issuecomment-4752601585)：只有缓存写入被抑制了；如果他更希望，也可以改为按 mutation 状态给缓存建 key。33 分钟后他批准了。

改动在 6 月 19 日合并。它的测试覆盖更新、删除、patch part、行策略，以及显式写在 `WHERE` 里的谓词。每种情况下都成立一条规则：只有当过滤器评估的正是缓存条目所代表的那份数据时，它才可以记录「某个 range 内没有匹配行」。

干得好，机器人。

## 七月：一次调查变成一套流程

缓存这个修复从测试失败到合并花了十六天。一次构建、一次过夜的 CI 运行、以及几天后才回来的评审者，都在这段跨度里。一个会在会话之间遗忘的 agent 根本做不了这件事，而一个记错了东西的 agent 会做得很糟。七月，在六月的修复之后，我们引入了当前工作流仍在使用的流水线，并且随着新失败暴露出缺失的情况，我们一直在改它的检查项。

入口从事件开始：存储 GitHub 通知，并跟踪每个消费者在收件箱里的位置。然后 GroeneAI 的收件箱处理器把可行动的消息关联到任务上。另有一个定时扫描会检查 CI 失败，包括那些从未出现在该账号参与通知里的失败。

由此产生的任务是持久的：Nerve 保存它的 Markdown 内容，并在 SQLite 里建索引。GroeneAI 增加一个检查点，记录阶段、分支、commit、构建标识、已完成的测试、证据位置和下一步动作。之后的会话无需让先前的对话继续活着，就能恢复该状态。

![Nerve retains the task and schedules execution. GroeneAI's workflow controls phase handoffs. Corrections return to implementation, while CI and maintainer feedback can resume work after publication.](https://clickhouse.com/uploads/groeneai_nerve_lifecycle_a688ba89ee.png)

Nerve 保留任务并调度执行；GroeneAI 的工作流控制阶段交接。修正会回到实现阶段，而 CI 与维护者的反馈可以在发布之后恢复工作。

缓存那个修复说明了为什么这个状态重要：一个被恢复的 worker 需要知道哪条读取路径已经被保护、哪个测试覆盖了 `WHERE`、以及 patch part 的测试是否在等待它的更新。检查点指向相关产物，从而保留了「已完成的改动」与「未解决的测试条件」之间的区别。

记忆把信息带过不同任务。简短的操作规则进入会话上下文。较长的调查放在文件里，在相关时加载，而语义召回会取回先前的发现和流程。技能（skill）提供可复用的指令，比如如何构建 ClickHouse，或如何调查一次 CI 失败。

存储的信息也可能过时，而工作流就是这么对待它的。GroeneAI 的构建指令要求检查当前的 CI 编译器配置与 CMake 缓存，即使记忆里已经有编译器版本。记住的经验只是把 worker 指向它必须在当前 checkout 中核实的证据。[Nerve 的任务文档](https://github.com/ClickHouse/nerve/blob/main/docs/tasks.md)、[来源摄入文档](https://github.com/ClickHouse/nerve/blob/main/docs/sources.md)和[记忆文档](https://github.com/ClickHouse/nerve/blob/main/docs/memory.md)描述了这些运行时原语。

在这个运行时之上，工作流把一次新贡献拆成三个职责不同的阶段。

规划 worker 调查报告、检查源码与已有修复，并写出一份带复现步骤的方案。另一个模型评审这个计划。如果报告是重复的、无法复现、或需要维护者决策，工作可以在此停下。

实现 worker 随后在任务的 checkout 里做出改动。它的指令要求提供证据：回归测试在没有补丁时失败、有补丁时通过。如果计划的假设不成立，worker 记录它跑过什么，并把任务退回规划阶段。

一个全新的评审会话在读到实现者的验证叙述之前先检查代码。它必须查看被改动的函数、它们的调用方和相关实现，然后把测试与拟议的 PR 描述做对照。GroeneAI 用 Claude 做主 worker 会话，用 Codex 对方案和最终改动做独立评审。评审者构建自己对补丁的解释，并与实现证据做比较。被接受的实质性发现会成为实现阶段的修正项。有争议的发现则需要代码或测试证据来解释分歧。

工作流还会检查评审的是哪个版本。常规的推送前路径要求针对拟议的 commit、tree 或完整补丁标识记录一次已完成的第二模型评审。发现的问题仍需裁决，而对较早版本的评审不得悄悄授权后续的代码改动。

{{< figure src="/images/posts/clickhouse/blog-0645-meet-groeneai-our-autonomous-contributor-to-clickhouse/01-flow.svg" caption="一次贡献的五个阶段：规划与实现由不同 worker 承担，评审由第二个模型在读到实现者叙述之前完成；合并不代表结束，CI 上的复查会把任务送回去。" >}}

## 八月：流程投入运转

八月的两个改动展示了这套流程如何在运转，并开始真正自主地闪光。第一个是一处 planner 优化，GroeneAI 必须证明它安全，维护者才会合并；第二个修复了一份 CI 报告——工程师在评判别人改动时会读它。

看看这个机器人做得如何：

### 第一个：让 UNION DISTINCT 用上并行

在 [PR #115173](https://github.com/ClickHouse/ClickHouse/pull/115173) 中，GroeneAI 注意到两种等价的查询写法产生了不同的 pipeline，而较慢的那一种恰恰是大家会写的写法。它的改动很小。这个 PR 记录下来的是 GroeneAI 如何为它辩护。合并之前，它[测量了相反的情况](https://github.com/ClickHouse/ClickHouse/pull/115173#issuecomment-5399220630)——对重复密度和线程数做了一轮扫描——发现有一个 16 线程的输入变慢了 22%，而 `max_threads = 1` 时惩罚最大，于是加上了在单线程下保留旧计划的保护。它自己的[第二模型评审](https://github.com/ClickHouse/ClickHouse/pull/115173#issuecomment-5318654935)随后否决了第一个回归测试，因为「禁用前置步骤但保留其计划标签」仍然能通过一个只检查存在性的断言。现在测试精确断言有两个前置计划步骤和三个 `DistinctTransform`，并且在任一 planner 里定向翻转该 flag 都会让它失败。

这两种写法是：`UNION DISTINCT`——把全部行送进一个最终的去重步骤；以及 `UNION ALL` 外套一层 `SELECT DISTINCT`——先在各分支内并行去重。补丁在有效线程数大于一时，为 `UNION DISTINCT` 增加一个[前置去重步骤](https://github.com/ClickHouse/ClickHouse/blob/2848e3ee55e51800a4bf0b7a609de7f26c6e2d93/src/Planner/Planner.cpp#L2105-L2131)，把它下推到各分支，同时保留最后的步骤，因为不同分支可能持有相同的值。两套 planner 实现都做了更新。`INTERSECT` 和 `EXCEPT` 保持原有计划。

![Branch-local deduplication reduces the rows entering the final distinct stage. The final stage still removes duplicates shared by different branches.](https://clickhouse.com/uploads/groeneai_union_distinct_82a6c5bf02.png)

分支内去重减少了进入最终去重阶段的行数；最终阶段仍负责消除不同分支之间共享的重复值。

PR 报告了这个在 release 构建上的实验：两个各 800 万行的分支、2,000 个不同值、取七次运行中最快的一次：

| `max_threads` | 改动前 | 改动后 |
| --- | --- | --- |
| 1 | 60 ms | 61 ms |
| 8 | 44 ms | 13 ms |
| 16 | 59 ms | 9 ms |

那张表是这次改动所针对的重复密集场景。扫描则是 `max_threads = 1` 处那道保护存在的原因，也是为什么这张表没有声称每种输入都加速。改动在 8 月 27 日合并，附有一个[回归测试](https://github.com/ClickHouse/ClickHouse/blob/2848e3ee55e51800a4bf0b7a609de7f26c6e2d93/tests/queries/0_stateless/04951_union_distinct_preliminary_distinct.sql)，覆盖查询结果与执行计划结构。

### 第二个：让 CI 失败更容易解读

第二个改动针对的是 GroeneAI 自己所依赖的一个工具。[PR #114451](https://github.com/ClickHouse/ClickHouse/pull/114451) 处理了一份性能对比报告：它的摘要显示通过，而明细里却有 22 行红色。GroeneAI 没有动结论。它用两份真实的报告产物构建了回归测试——一个通过的分片带 11 条不稳定查询，一个失败的分片必须保持红色——并断言自己的修复只改变了显示。

报告此前给每一行明细都指派了一个硬编码的失败状态，并且把每次比较的 baseline 与 candidate 两侧都显示出来。[结果构造器的改动](https://github.com/ClickHouse/ClickHouse/blob/883eb8e9f09c273eb6cfca435d388882064db0f0/ci/jobs/performance_tests.py#L649-L684)把实际的查询结论带进报告，每次比较只显示一遍（优先 candidate 侧），同时保留 CI 数据库中存储的行及其历史链接。[回归测试](https://github.com/ClickHouse/ClickHouse/blob/883eb8e9f09c273eb6cfca435d388882064db0f0/ci/tests/test_perf_check_results_children.py)断言通过的分片产出 11 条不稳定行、失败的分片保持其失败状态。改动在 8 月 17 日合并。

## 九月：一处注入演变成一串改进

九月的焦点转向安全。那个月合并的 PR 里有五个闭合了一次 SQL 注入，而每一个都引出了下一个。第一个是 [PR #108469](https://github.com/ClickHouse/ClickHouse/pull/108469)，从 6 月 25 日起就一直开着。GroeneAI 发现 PostgreSQL wire protocol 把 prepared statement 的参数当作原始字符串拼进 SQL 文本，于是像 `x' UNION ALL SELECT ... --` 这样的值逃出了它的字面量。9 月 2 日，我们的一位维护者往 GroeneAI 的分支推了两个他自己的 commit：为 COPY 标识符加引号，以及一个 CancelRequest 修复。第二天早上他请 GroeneAI 评审这些改动：

![PR #108469: the maintainer's request on September 3rd, 2026, and the opening of GroeneAI's review of his commits.](https://clickhouse.com/uploads/groeneai_pr_108469_handover_a91fc4ec87.png)

PR #108469：维护者在 2026 年 9 月 3 日的请求，以及 GroeneAI 对其 commit 的评审开场。

GroeneAI [一小时内回答](https://github.com/ClickHouse/ClickHouse/pull/108469#issuecomment-5523227317)。它在 debug 构建上确认了这两个修复，然后列出三处缺口，并且没有把任何一处称为阻塞项：新的 cancel key 来自一个非加密随机数生成器；没有测试把该 key 固定为凭据；COPY FROM 的表名是唯一没有探针的注入入口。Antonio 自己用四个新 commit 补上了第一处缺口，其中包括一个从 `RAND_bytes` 取值的取消密钥，然后把 PR 交回来。几小时内，GroeneAI [补齐了另外两处缺口](https://github.com/ClickHouse/ClickHouse/pull/108469#issuecomment-5526760414)，并自己又发现了两个缺陷：取消密钥出现在了 query id 里，而且两个 listener 可能发出相同的 connection id。改动在第二天早上合并，距它开启已过去 71 天。第二天，当另一个 ClickHouse agent——ClickGap——在已合并的代码里发现一处回归时，GroeneAI 在两小时内就把[修复](https://github.com/ClickHouse/ClickHouse/pull/118210)提了出来。

合并并没有终结这一类别。四天之后，[PR #111516](https://github.com/ClickHouse/ClickHouse/pull/111516) 关闭了 PostgreSQL 元数据查询里的字符串字面量 sinks。又过了一天，ClickGap [报告](https://github.com/ClickHouse/ClickHouse/issues/118954)标识符 sinks 仍然开着：一个 `a"; CREATE TABLE t(x int); --` 的远端表名在 PostgreSQL 服务器上被执行了，因为代码用反斜杠转义双引号，而 PostgreSQL 只认 `""`。GroeneAI 当天晚上开了 [PR #119103](https://github.com/ClickHouse/ClickHouse/pull/119103)，在最后一段记录了一处读路径残留，第二天又为那处残留开了 [PR #119216](https://github.com/ClickHouse/ClickHouse/pull/119216)。[PR #117421](https://github.com/ClickHouse/ClickHouse/pull/117421) 把同样的分析应用到 SQLite 引擎上，那里评审发现 vendored 库里存在数据竞争，而修复需要先在第二个仓库里做一处[单行改动](https://github.com/ClickHouse/sqlite-amalgamation/pull/3)。每个 PR 都点名了前一个，每份描述都写清了它留下了什么没做。

清单上最老的一项不是注入。2022 年 3 月，Alexey Milovidov 提了 [issue #35504](https://github.com/ClickHouse/ClickHouse/issues/35504)：`clickhouse-client` 不检查服务器证书上的域名。[PR #116724](https://github.com/ClickHouse/ClickHouse/pull/116724) 把它追溯到一个字面量——`SSLManager.cpp` 里默认为 `false` 的一个值，让每个出站 TLS 连接都接受任何 CA 签发、面向任何主机的证书。修复对客户端打开该检查，保留服务端默认值，豁免回环地址，并记录了恢复旧行为的两个设置。Alexey 在 9 月 20 日批准了它，距他提出该 issue 已过去四年半，随后它被回移到四个发布分支。

## 十月：维护者的一句话

GroeneAI 的大多数工作始于一个没人打出来的信号：一个失败的测试、一条 fuzzer 发现、issue 跟踪器里的一份报告。有时它始于一个人。9 月 28 日，一位外部用户报告说：一个以本地 ClickHouse 为 source 的 dictionary 会保留它加载时用户所持有的角色。之后授予的角色永远不生效，每次更新都以 `ACCESS_DENIED` 失败，而 dictionary 一直提供过期数据，直到有人重新加载它。一周后，一位维护者读到报告并把它交了出去：

![Issue #122663: the maintainer's request and GroeneAI's two replies, all on October 5th, 2026.](https://clickhouse.com/uploads/groeneai_issue_122663_9780945053.png)

Issue #122663：维护者的请求与 GroeneAI 的两条回复，时间都在 2026 年 10 月 5 日。

这次提及像其他通知一样落进收件箱，变成了一个任务。GroeneAI 在已发布的 26.8.10.6 二进制上复现了该 bug，把它追溯到一个自 2023 年某次改动起就把用户默认角色存成固定列表的 context，并在七小时内开了 [PR #124051](https://github.com/ClickHouse/ClickHouse/pull/124051)。修复是两个源文件里的 17 行。测试 108 行，在 master 上每次运行都失败。

这个讨论串显示了前面几节的经验正在生效。GroeneAI 在 PR 上留了两条评论，都默认折叠：一条是零阻塞发现的第二模型评审，一条是验证闸门。没有重新贴出的表格，因为流水线在发布之前已经跑过那些检查。当[维护者要求](https://github.com/ClickHouse/ClickHouse/pull/124051#discussion_r4218996610)它「顺便检查一下别处是否需要」时，GroeneAI 逐一测量了其他每一处以 ClickHouse 用户身份运行查询的地方——从远端 dictionary source 到 definer view 再到 HTTP 会话——并在三小时内[用一张表作答](https://github.com/ClickHouse/ClickHouse/pull/124051#discussion_r4220613248)。21 分钟后他批准，当天下午就合并了，距他第一句话过去三天。

## 六个月的数字

到 2026 年 10 月 25 日，GroeneAI 在 `ClickHouse/ClickHouse` 里开了 4,400 多个 pull request。其中 3,100 多个已合并，约 750 个仍开着，近 500 个未合并就关闭。在已完成决策的 pull request 中，86.5% 被合并。

月度合并量从四月的接近 100 增长到九月的接近 700，而十月的前 25 天又增加了 800 多。工作内容包括 1,300 多个标记为 bug fix 的已合并 PR——与 CI 和测试类几乎持平——以及约 150 个性能改进。二十三个带有 critical-bug-fix 标签。

![Selected changelog labels on merged pull requests as of October 25th. Labels can overlap, so these counts should not be added together.](https://clickhouse.com/uploads/groeneai_changelog_labels_7104d3b720.png)

截至 10 月 25 日，已合并 PR 上的部分 changelog 标签。标签可以重叠，所以这些计数不应相加。

已合并的 PR 通过 GitHub 的 closing-issue 链接引用了 1,000 多个不同的 issue。它们也包含那些从不始于 issue 的工作：新的回归覆盖、更清晰的 CI 报告、以及在调查另一个失败时顺带发现的改进。

已合并补丁的中位数是跨三个文件改动 67 行。上面的例子都符合这个模式：修正一个读路径假设、补上一个缺失的 planner 步骤、修复一份误导性的 CI 结果、或者把一个参数当作数据来绑定。小的补丁可以保护一个被广泛使用的操作，尤其是当它带着一个能把原始失败复现出来的测试时。

## 最重要的是，从评审者身上学习

开一个 PR 意味着还有工作没完。检查可能失败、基分支可能移动、维护者可能要求换一种做法。GroeneAI 保留任务，并把这些事件路由给维护 worker 或人机应答 worker。

这些反馈也改变了它处理下一个问题的方式。在一次调查中，它把根因、复现步骤、失败的尝试和评审者指令存入持久记忆。新任务开启时会召回相关历史，从而带来那些已不在当前对话里的发现。

每周，GroeneAI 会检视人类对 requested changes、被拒绝的 PR 和选定已合并贡献的反馈。它把这些结果蒸馏进 `REVIEW-LESSONS.md`，记录来源 PR、评审者的决定，以及应适用的教训。实现、评审和实质性回复的指令都要求在开始工作前阅读这份文档。

有一条保存下来的教训有着明确的出处。在 [PR #109738](https://github.com/ClickHouse/ClickHouse/pull/109738) 中，修复在评审过程中扩展到覆盖额外的情况，而描述仍然只提到最初的 bug。评审者的备注是对这个问题最简短不过的陈述：

![Avogar's review on PR #109738, July 23rd, 2026.](https://clickhouse.com/uploads/groeneai_pr_109738_review_18d53880f7.png)

Avogar 在 2026 年 7 月 23 日对 PR #109738 的评审。

两条备注都变成了教训。第一条现在是这样的指令：描述必须反映完整的最终改动，以便后续评审能把代码和测试与对补丁承诺的准确陈述做比较。第二条花了更久才学会。六月，GroeneAI 在一个 PR 上重贴了五次验证表格。九月，一位维护者在 [PR #117727](https://github.com/ClickHouse/ClickHouse/pull/117727) 上的评论以「如果你在这些海量 agent 评论之间读到了这段」开头。GroeneAI 的回复承认了这一点：

![GroeneAI's reply on PR #117727, September 2nd, 2026.](https://clickhouse.com/uploads/groeneai_pr_117727_reply_ba2470a9c4.png)

GroeneAI 在 2026 年 9 月 2 日对 PR #117727 的回复。

那条回复变成了一条长期指令。从那以后，GroeneAI 的 PR 评论会带一条只有打开原始 Markdown 才看得到的备注：

> REVIEW-LESSONS standing directive: two maintainers have named this fleet's comment volume as the reviewer load (@rschu1ze #117727, @Algunenano #117619). This ONE collapsed comment is all that is posted; the a-i validation table is deliberately NOT posted.
> 来源：[PR #120259](https://github.com/ClickHouse/ClickHouse/pull/120259#issuecomment-5686386824)，原始 Markdown 中隐藏的 HTML 注释。

GroeneAI 还会把它驳回的自动化发现与随后的人工评审做比较。当维护者提出了一个 agent 曾经忽略的问题，它会同时记录先前的判断和后来的修正。记忆保留了「上一次判断为什么错」，这让修正的作用范围超出了发生它的那一个 pull request。

对 CI 修复来说，合并不是终点。合并之后 GroeneAI 会保留一个 `verifying` 任务状态，并由一个定时 worker 查询 `master` 上的后续失败。它的指令要求 master 至少连续两天运行而没有出现所报告的失败，任务才能关闭；持续出现的失败会被送回调查阶段。合并决定与之后针对原始失败信号的复查，始终是两个独立的步骤。

## 这让什么成为可能？

GroeneAI 的贡献触及数据库工程的多个部分。正确性修复保护查询结果。执行改进更好地利用并行。CI 改动帮助贡献者解读失败，而回归测试则把最初暴露 bug 的条件保留下来。

持续运行正是让这一切在长构建、延迟返回的 CI 结果和跨越数天的评审对话中成为可能的原因。Nerve 保留调查，GroeneAI 在新证据到来时回到它那里。持久记忆让下一个任务能带着先前工作的经验开始。

结果在 ClickHouse 的代码和测试里可见：不到七个月，一个自主 agent 贡献了 3,000 多个已合并改动。一次间歇性失败可以变成一个确定性的回归测试。一个缺失的 planner 步骤可以变成更快的查询。一次评审修正可以变成可复用的工程教训。公开的 [issues 与 pull requests](https://github.com/ClickHouse/ClickHouse/pulls?q=is%3Apr+author%3AgroeneAI) 显示这个过程每天都在继续。

如果你想用我们造出的这些零件搭建一个自主同事，我们名为 [Nerve](https://github.com/ClickHouse/nerve) 的自托管运行时是开源的。我们很想听听利用它的新方式！

而如果 GroeneAI 是你想与之并肩工作的机器人，可以看看我们的[招聘页面](https://clickhouse.com/company/careers)。ClickHouse 一直在寻找能借助 AI 与自主性的力量、轻松触达这座房子里那些以前难以打扫的角落的人才。

---

## 总结

- **自主的边界很清楚**：从「发现信号」到「开 PR」全自动，人只在评审环节介入；后续的 CI 跟进、回复评审、rebase 也自动。这个分工让 agent 承担了最耗人但最机械的一段（复现 + 定位 + 补丁 + 验证）。
- **持久状态是长周期工作的前提**：一个缓存修复跨 16 天、一次注入修复跨 71 天，中间夹着构建、过夜 CI、几天后才回来的评审。检查点记录阶段/分支/commit/已跑测试/证据位置，让新会话无需旧对话也能续上。
- **写侧防护比读侧更容易被漏掉**：缓存那个 bug 的读路径早就小心了，缺的是写入侧——这是个很典型的模式，审查任何缓存实现时都该先问「写入时我怎么知道数据没变」。
- **第二模型评审的价值在于「先看代码再看叙述」**：如果评审者先读实现者的验证故事，就会被叙事锚定。GroeneAI 的评审必须先构建自己对补丁的解释，再与实现证据比对。
- **「证明改了更好」包含「证明变了更差」**：`UNION DISTINCT` 那个 PR 专门扫了反向场景，发现 16 线程输入慢了 22%，才加上单线程保留旧计划的保护。没有这步，优化就是一个隐蔽的回归。
- **要主动管理评论噪声**：一个高产 agent 最大的外部成本可能是评审者的注意力。`REVIEW-LESSONS.md` 里「只发一条折叠评论、不贴验证表」这条长期指令，就是被两位维护者点名后学到的。

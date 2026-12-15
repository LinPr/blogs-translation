# ClickHouse 的测试到底有多充分？一次提升自身覆盖率的详细复盘

> 原文标题：How well is ClickHouse tested? A detailed view of increasing our own coverage
> 原文链接：https://clickhouse.com/blog/how-well-is-clickhouse-tested
> 发布日期：2026-11-25
> 原文作者：Alexey Bakharev and James Cunningham

---

## 核心要点

- 截至 2026-11-12，master 的源码覆盖率为 **91.8% 行 / 91.8% 函数 / 81.0% 分支**，按绝对数字是 `src/`、`programs/`、`base/` 里 1,257,404 行可插桩代码中的 1,120,775 行（`contrib/` 不计入）。
- 在公开覆盖率数据的大型数据库中，ClickHouse 与 DuckDB（91% 行 / 82.9% 分支）处于第一梯队，领先 PostgreSQL 的 81.0% 行覆盖与 TiDB 的 72.1%；SQLite 的 100% 分支覆盖是另一类目标（小库、专为覆盖率写的测试集）。
- 覆盖率来自 Clang 的 source-based coverage（`-fprofile-instr-generate -fcoverage-mapping`）：2026 年 3 月合并 [#99513](https://github.com/ClickHouse/ClickHouse/pull/99513) 后，所有 per-test 数据都从 SanitizerCoverage 迁移到它。
- CI 用 **23 个分片**（1 个单元测试 + 14 个功能测试配置 + 8 个集成模块）在 `-DWITH_COVERAGE=ON` 的二进制上跑，单轮约 **2 小时**，每 **3 小时**在 master 最新提交上重跑；合并是全有或全无，缺一个 profile 就整体不发布。
- 每晚还采「每个测试覆盖了哪几行」：一晚约 **3 亿行**，CIDB 里累计约 **360 亿行**。这套数据让 sanitizer 任务只跑与变更相关的测试，每个 PR 提交省约 **40 机时**，按每天约 350 个 PR 提交算每周省近 **10 万机时**。
- ClickGap 的覆盖率 agent 从 2026-10-06 的首个 PR 到 11-03 共开 17 个 PR（16 个已合入），新增 34 个测试文件、约 2,900 行测试，覆盖约 5,600 行原先未覆盖的代码。

## 导读

ClickHouse 有约 260 万行 C++ 代码，每天有 80 多个 PR 合入 master，靠人眼已经无法判断「哪些功能、组件、设置真的被测到了」。这篇文章给出的答案是：先把覆盖率测出来——行、函数、分支三个维度，配合每个测试的精确覆盖数据，再用这些数据反过来做 CI 裁剪和自动补测试。文中既有 C++ 覆盖率工具的底层原理（控制流图、phi 函数、两种插桩方式），也有一台 EC2 之外的工程账本：哪些 sanitizer 任务被裁掉了、省了多少机时、agent 写了多少测试。读完之后你能拿到的是一套可复用的「覆盖率驱动 CI」方法论，以及它在真实巨型代码库上的边界。

---

ClickHouse 有约 260 万行 C++ 代码，每天有 80 多个 pull request 合入 master。在这样规模的代码库和这样的节奏下，没人能靠手工追踪哪些功能、组件和设置已经被测试覆盖。有些 PR 会随新代码带来很好的测试，有些则没有。我们意识到，如果不知道测试有多好，就无法判断这个数据库有多可靠。于是我们把它测了出来。

## ClickHouse 与其他数据库相比处于什么位置？

我们收集了几个流行数据库的覆盖率数据，想看看自己排在什么位置。

| 数据库 | 已公开的覆盖率 | 来源 |
| --- | --- | --- |
| SQLite | 特定配置下核心库 100% 分支覆盖与 MC/DC | [Testing documentation](https://www.sqlite.org/testing.html#coverage) |
| ClickHouse | 91.8% 行；81.0% 分支；91.8% 函数，2026-11-12 | [coverage.clickhouse.com](https://coverage.clickhouse.com/) |
| DuckDB | 91% 行；82.9% 分支；90.6% 函数，默认单元测试集，2026-11-04 | [其 CI 的覆盖率产物](https://github.com/duckdb/duckdb/actions/runs/41748038561)，没有公开页面 |
| Apache DataFusion | 83.3% 行，2026-11-04 | [Codecov 面板](https://app.codecov.io/gh/apache/datafusion) |
| PostgreSQL | 81.0% 行；64.9% 分支；89.2% 函数，20devel，2026-10-29 | [coverage.postgresql.org](https://coverage.postgresql.org/) |
| TiDB | 72.1% 行，2026-11-04 | [Codecov 面板](https://app.codecov.io/gh/pingcap/tidb) |
| MongoDB | 在其 Evergreen CI 里用 gcovr 测量，没有公开报告 |  |

SQLite 报告 100% 分支覆盖，这非常合理——它是个小库，测试集就是照着这个目标写的。在那些做了测量并公开结果的大型数据库里，我们很高兴地看到 ClickHouse 和 DuckDB 处在最前面，只差一个多百分点。每个项目统计的目录、跑的测试集都不一样，所以这些数字在口径上可能有差异；但看到覆盖率能扩展到如此大的范围、覆盖到业界一些最关键的工作负载，这本身就是好事。

真正公开测试覆盖率的数据库并不多。表里列的是我们能找到的数字，以及我们自己的。所以如果你读到这里在想「嘿，我最喜欢的数据库去哪了？」——请把你找到的结果告诉我们，我们会加进来。

## 如何测量一个 C++ 程序的覆盖率？

在看报告之前，先搞清 C++ 里的覆盖率长什么样会有帮助。编译器严重缺乏人眼，它看到的函数和我们看到的完全不是一回事。

### 从基本块到计数器

编译器看到的不是「行」，而是控制流图。每个节点是一个基本块（basic block）：一段指令序列，顶部一个入口、底部一个出口，中间没有分支。一个分支会结束一个块，它的边指向后续的块，像这样：

```c++
int f(int x)
{
    int y = 0;      // block A
    if (x > 0)
        y = x * 2;  // block B
    return y;       // block C
}
```

块 A 以 `if` 结束。一条边走向块 B，另一条直接跳到块 C。在 LLVM IR 里，块 C 以一个 phi 函数开头：

```txt
%y = phi i32 [ %mul, %B ], [ 0, %A ]
```

phi 函数按程序从哪条边过来取值：从块 B 过来取 `%mul`，条件为假时取 `0`。这就是为什么覆盖率工具关心「边」而不只是「块」。一个 `x = 5` 的测试会执行全部三个块，但它从不走 A 到 C 的那条边。`if` 为假的结果活在一条本身没有代码的边上。正是这类细节，让「准确理解覆盖率」这件事如此……有趣。

### 同一枚覆盖率硬币的两面

Clang 提供两种插桩方式，ClickHouse 不出意外地两种都用：

- SanitizerCoverage（`-fsanitize-coverage=trace-pc-guard`）作用在 LLVM IR 上。它用空块切分这些边，并在每条边上调用 `__sanitizer_cov_trace_pc_guard`。程序实现这个回调并决定记录什么，libFuzzer 就用它来引导输入。回调只知道机器地址，所以必须符号化回源码。我们最早的 per-test 覆盖率方案 `SANITIZE_COVERAGE` [在 2023 年加入](https://github.com/ClickHouse/ClickHouse/pull/56102)，用它记录每个测试调用了哪些函数。
- Source-based coverage（`-fprofile-instr-generate -fcoverage-mapping`）工作在 Clang 前端、作用在 C++ 源码上。它把计数器放到源码区间上，并在二进制里存一份从计数器到文件与行区间的覆盖率映射。不过并非每个块都需要自己的计数器：上面那条假路径的计数等于 `if` 的计数减去块 B 的计数，所以映射把它存成一个表达式。今年 3 月我们合并了 [#99513](https://github.com/ClickHouse/ClickHouse/pull/99513)，把 per-test 数据迁移到 source-based coverage，这个页面上所有数字都来自它。

用上面这些 flag 配置好之后，还要做一轮数据处理才能拿到真正的报告。首先，进程必须退出。以上述配置退出时，运行时会把计数器写进一个 `.profraw` 文件。然后 `llvm-profdata merge` 把多个进程的原始文件合并成一个带索引的 `.profdata`。最后 `llvm-cov` 把这份 profile 与携带映射的二进制结合，产出一份报告：文本摘要、带注解的源码、JSON，或者一份 `lcov` tracefile（再由 `genhtml` 渲染成 HTML）。如果你好奇这份报告到底能长什么样，可以去读 llvm.org 上官方 [LLVM Coverage Mapping Format](https://llvm.org/docs/CoverageMappingFormat.html) 文档。但要小心，「此处有龙」这句警告适用于 LLVM 网站几乎每一块内容——连图标都是。

具体到 ClickHouse，生成这样的报告还需要两个 CMake 选项：

- `-DWITH_COVERAGE=ON` 构建用于报告产出的二进制。它还会为连续模式（`LLVM_PROFILE_FILE` 里的 `%c`）加上 `-mllvm -runtime-counter-relocation`，这样即使某个测试故意把服务器杀掉，profile 也能留下来。`contrib/` 里的第三方代码不做插桩。
- `-DWITH_COVERAGE_DEPTH=ON` 加入 per-test 采集。服务器在运行时读取自己的计数器和覆盖率映射，这支撑了 `SYSTEM SET COVERAGE TEST` 以及后面那张 per-test 表。

### 这些数字到底意味着什么？

我们的报告发布三个数字，各自度量的是不同的东西。

1. 行覆盖率问的是每个源码行是否至少执行过一次。这就是大家谈覆盖率百分比时引用的那个数字。
2. 函数覆盖率问的是每个函数是否至少被调用过一次。但要注意，它是最粗的度量：一个 200 行、只被调用一次的函数，和一个 1 行的函数计一样。覆盖率报告并不代表某个函数的重要性或热门程度。
3. 分支覆盖率统计的是条件实际发生了哪些结果。每个条件有两个结果，每个结果就是一条分支。它的存在让我们拿到比行覆盖率更丰富的报告。

### CI 里覆盖率是怎么收集的？

ClickHouse 源码仓库里有三类测试：[功能测试](https://clickhouse.com/docs/resources/develop-contribute/contribute/continuous-integration#functional-stateless-tests)（今天有 17,000 多个文件）、[集成测试](https://clickhouse.com/docs/resources/develop-contribute/contribute/continuous-integration#integration-tests)（近 1,200 个模块）和单元测试。CI 会在很多种配置下跑它们：`Replicated` 数据库、并行副本、异步插入、S3 存储、以及每一种 sanitizer 之下。CI 每天总共执行约 8,000 万次测试。

覆盖率报告用的测试和配置与常规 CI 运行完全相同，只是跑在用 `-DWITH_COVERAGE=ON` 构建的二进制上。23 个测试分片并行：1 个跑单元测试，14 个跑功能测试套件的各种配置，8 个跑集成模块。每个分片产出一份 profile，一个 merge 任务把 23 份 profile 合成一个 tracefile 并渲染 HTML。整轮约 2 小时，每 3 小时在 master 最新提交上重跑一次。合并是全有或全无：只要有一个 profile 缺失或损坏，任务就什么都不发布，因为「部分测量」比「没有测量」更糟。这里有一个 [例子](https://s3.amazonaws.com/clickhouse-test-reports/praktika.html?PR=130036&sha=latest&name_0=PR)，可以看到某个 CI 报告里所有 LLVM 分片和最后的 merge 任务。

{{< figure src="/images/posts/clickhouse/blog-0550-how-well-is-clickhouse-tested/01-flow.svg" caption="master 覆盖率报告的产生路径：23 个分片各自产出 profile，merge 任务合成后再渲染成 HTML，缺一份就整体不发布。" >}}

## 我怎样才能看到 ClickHouse 的覆盖率？

实时报告在 [coverage.clickhouse.com](https://coverage.clickhouse.com/)。它每 3 小时从 master 最新提交重建一次，每个目录、每个文件都可以逐行浏览。

![显示行、函数与分支覆盖率的 ClickHouse 覆盖率面板](https://clickhouse.com/uploads/coverage_dashboard_a728c26cca.png)

2026 年 11 月 12 日，master 的测试越过了全部源码行 91.8% 的门槛：91.8% 的函数、接近 81% 的分支。按绝对数字，这是 `src/`、`programs/`、`base/` 中 1,257,404 行可插桩代码里的 1,120,775 行，`contrib/` 自然被排除在覆盖率报告之外。

如果你留心观察，覆盖率曲线上有两次台阶，但它们不是新测试带来的。8 月底的跃升来自测量本身的一次修复：此前被测试故意杀掉的服务器，其 profile 会丢失，而 8 月底之后它们也被计入。9 月下旬的下凹来自把单元测试源码和未使用的工具从报告里剔除，一共去掉了约 107,000 行非交付代码。大部分提升来自贡献者们不知疲倦的工作，但在提升覆盖率这件事上，我们还有一张王牌。

> 💡 **译注**：为什么这两次台阶值得单独解释？因为覆盖率曲线一旦被当成 KPI，任何一次统计口径变更都会被误读成「测试写多了」或「质量退步」。把「测量本身的变化」和「真实覆盖的变化」在报告里讲清楚，是让覆盖率数据可被信任的前提——否则团队会在错误的方向上优化。

## 我们如何提升覆盖率？

一份报告只有在有人据此行动时才有用。我们建了一个为未覆盖代码写测试的 AI agent，它跑在我们自托管的 agent 运行时 [Nerve](https://github.com/ClickHouse/nerve) 上，是自主 QA 贡献者 [ClickGap](https://clickhouse.com/blog/clickgap-autonomous-qa-for-clickhouse) 的一部分。

虽然我们这个小覆盖率 agent 很能干，它在 ClickGap 里还只是个很年轻的组件。它的第一个 pull request [#124221](https://github.com/ClickHouse/ClickHouse/pull/124221) 于 10 月 6 日开出。到 11 月 3 日，它一共开了 17 个 pull request，16 个合入、1 个未合。它们合计新增 34 个测试文件、约 2,900 行测试，关闭了 41 个覆盖率缺口。这些 PR 的覆盖率报告加起来新增约 5,600 行被覆盖代码，单个 PR 在 260 到 890 行之间。好机器人。

最初，ClickGap 覆盖率 agent 的第一代版本会为单个缺口开出独立的 PR，导致改动彼此孤立，评审压力却爆炸式增长。从 10 月下旬开始，agent 改为批量工作：[#127806](https://github.com/ClickHouse/ClickHouse/pull/127806) 为 7 个组件加了 9 个测试，其覆盖率报告显示 46 个文件里新增近 540 行被覆盖；[#125583](https://github.com/ClickHouse/ClickHouse/pull/125583) 是目前最多的，75 个文件里新增约 890 行被覆盖。

这个 agent 分五步工作：

1. agent 找缺口。它取最近一天内四份最新的 master 覆盖率报告，寻找在四份里命中数都为零的函数和 `if`/`else` 块。只有在这四个提交里内容完全一致的文件才可能是候选，这样缺口就不会是某次新改动留下的假象。
2. agent 收窄每个缺口。一个任务对应一个函数或一个块，一个任务产出一个测试。
3. worker agent 写测试。它拿到任务、缺口附近的源码，以及同一提交的 checkout，然后写一个无状态的 SQL 或 shell 测试，并针对该提交的覆盖率二进制在本地运行它。
4. 测试必须通过护栏。一个 manager agent 按以下标准评审并拒绝那些硬编码期望值或削弱检查的测试。worker 会拿到评审意见，且尝试次数有限：
   1. 必须连续三次运行无失败，以捕捉 flakiness。
   2. 不能依赖其他测试留下的状态。
   3. 必须真的执行到目标行，用插桩二进制验证。
   4. 必须检查它运行的代码的结果。
5. 一个确定性脚本负责发布测试。它是唯一持有 GitHub token 的组件，会以机器人账号开一个草稿 pull request，打上 `ci-llvm-coverage` 标签。它的覆盖率运行会报告新增覆盖的行，作为「测试确实做到了任务要求」的证明。只有 CI 变绿 PR 才进入待评审状态，评审意见会作为修复任务回到 worker。

最后，维护者像对待任何 PR 一样评审并合入每个测试。一次一个 PR，我们提升着自己的覆盖率和信心。但每个 PR 都有代价，而在超过一百万行的规模上这些代价会累积，所以我们必须判断什么时候该跑 CI 的哪一部分。

## 每个测试的覆盖率：只跑真正相关的测试

master 的报告说明了测试覆盖了多少代码，但没说哪个测试覆盖了什么。为此，我们每晚采集第二类数据：对每个功能测试和每个集成模块，记录它执行了哪些确切的行。这些行进入 CIDB——我们内部的 ClickHouse 数据库，存放关于 CI 的一切——长这样：

| check\_start\_time | check\_name | test\_name | file | line\_start | line\_end |
| --- | --- | --- | --- | --- | --- |
| 2026-11-04 04:38:07 | Stateless tests (per\_test\_coverage, 2/8) | 00001\_select\_1.sql | src/Interpreters/executeQuery.cpp | 331 | 331 |
| 2026-11-04 04:38:07 | Stateless tests (per\_test\_coverage, 2/8) | 00001\_select\_1.sql | src/Interpreters/executeQuery.cpp | 333 | 333 |
| 2026-11-04 04:38:07 | Stateless tests (per\_test\_coverage, 2/8) | 00001\_select\_1.sql | src/Interpreters/executeQuery.cpp | 341 | 341 |
| 2026-11-04 04:38:07 | Stateless tests (per\_test\_coverage, 2/8) | 00001\_select\_1.sql | src/Interpreters/executeQuery.cpp | 359 | 359 |
| 2026-11-04 04:38:07 | Stateless tests (per\_test\_coverage, 2/8) | 00001\_select\_1.sql | src/Interpreters/executeQuery.cpp | 363 | 363 |
| 2026-11-04 04:38:07 | Stateless tests (per\_test\_coverage, 2/8) | 00001\_select\_1.sql | src/Interpreters/executeQuery.cpp | 440 | 447 |

`00001_select_1.sql` 是我们最复杂（读作：最简单）的测试：它执行 `SELECT 1`。听起来够基础吧？在 11 月 4 日夜里，它仍然执行了约 1,400 个源码文件里约 43,000 个代码区域。一晚跑完全部测试大约产生 3 亿行，CIDB 的覆盖表里存了约 360 亿行。有了这张表，我们就能做一些有意思的覆盖率练习。比如，我们可以写一个查询，看哪些测试会执行某个函数。以 [`StorageMergeTree::optimize`](https://github.com/ClickHouse/ClickHouse/blob/0d35156299d7ce2815322b55fe5193947e650bc4/src/Storages/StorageMergeTree.cpp#L3165-L3358)——`OPTIMIZE TABLE` 的实现——为例：约 1,000 个测试会进入这个函数，而且它们全都覆盖了开头几行。

只有三个测试触及[带 projection 的表上 OPTIMIZE DEDUPLICATE 的异常分支](https://github.com/ClickHouse/ClickHouse/blob/0d35156299d7ce2815322b55fe5193947e650bc4/src/Storages/StorageMergeTree.cpp#L3190)：[02968\_projection\_merge.sql](https://github.com/ClickHouse/ClickHouse/blob/0d35156299d7ce2815322b55fe5193947e650bc4/tests/queries/0_stateless/02968_projection_merge.sql)、[03206\_projection\_merge\_special\_mergetree.sql](https://github.com/ClickHouse/ClickHouse/blob/0d35156299d7ce2815322b55fe5193947e650bc4/tests/queries/0_stateless/03206_projection_merge_special_mergetree.sql)，以及 [03206\_projection\_merge\_special\_mergetree\_ignore.sql](https://github.com/ClickHouse/ClickHouse/blob/0d35156299d7ce2815322b55fe5193947e650bc4/tests/queries/0_stateless/03206_projection_merge_special_mergetree_ignore.sql)。

只有三个测试触及 [OPTIMIZE ... FINAL 的按分区合并调用](https://github.com/ClickHouse/ClickHouse/blob/0d35156299d7ce2815322b55fe5193947e650bc4/src/Storages/StorageMergeTree.cpp#L3281-L3290)：[00991\_system\_parts\_race\_condition\_long.sh](https://github.com/ClickHouse/ClickHouse/blob/0d35156299d7ce2815322b55fe5193947e650bc4/tests/queries/0_stateless/00991_system_parts_race_condition_long.sh)、[03815\_debug\_assertion\_column\_sizes\_race.sh](https://github.com/ClickHouse/ClickHouse/blob/0d35156299d7ce2815322b55fe5193947e650bc4/tests/queries/0_stateless/03815_debug_assertion_column_sizes_race.sh)，以及 [05259\_optimize\_final\_unmergeable\_partition.sql](https://github.com/ClickHouse/ClickHouse/blob/0d35156299d7ce2815322b55fe5193947e650bc4/tests/queries/0_stateless/05259_optimize_final_unmergeable_partition.sql)。

一个冷门的区域会点名真正执行某段代码的那些测试，而一个热门函数的条目则几乎点名了一切。测试选择就建立在这个差异之上！这些数据告诉 CI：当一个 PR 改到某段代码时，哪些测试值得跑。这个数据集有 17,000 多个功能测试和近 1,200 个集成模块，其中大多数从不执行那些行。

在普通构建上把它们全跑一遍足够便宜，所以我们每次都跑；但在每一种 sanitizer 下全跑就不便宜了：在 ThreadSanitizer 或 MemorySanitizer 下跑完整套件，耗时是普通构建的 3 到 10 倍，而我们每种 sanitizer 还要跑多种配置。

很长一段时间里，我们对每个 PR 的每个提交都这么干：功能测试套件一直全量跑在所有 sanitizer 下直到 8 月，集成测试套件直到 9 月底。这些时间大部分花在测试上——可惜是那些没有执行到改动代码的测试。per-test 覆盖率让我们能区分两者，所以现在 sanitizer 任务只跑与变更相关的测试。完整套件并没有消失：每个 PR 提交仍然会在 debug 和普通构建上跑全量，master 每次合并后也会在每种 sanitizer 下跑全量。测试选择只决定昂贵的插桩花在哪里。

那么 pull request 是怎么用这张表的？每个定向任务会从三个来源构建测试列表：

1. PR 触碰到的文件对应的每个测试都要跑。
2. 这个 PR 在过去 30 天里失败过的每个测试都要跑，但要排除「所有测试一起失败」的那几次运行。
3. 剩下的由覆盖率来选择。

PR 变更的行会在表里查最近三份夜间导出。任何拥有匹配区域的测试都是候选。宽于 40 行的区域，或者像 `optimize` 入口那样被超过 150 个测试拥有的区域，太泛了，直接忽略。每个候选会得到一个分数：罕见而窄的区域比热门而宽的区域更值钱。最终跑最好的 250 个功能测试或 100 个集成模块。前两个来源永远全跑。

这个策略落到实处的效果是：中位数 PR 从覆盖率来源得到约 80 个测试。一个定向功能任务在 sanitizer 下约 25 分钟，一个定向集成任务约翻倍。一整套 sanitizer 集成测试套件每个提交约花 2,100 机分钟，而定向任务的总花费不到它的十分之一。把功能套件算进来，一个 PR 提交比以前少用约 40 机时——按每天约 350 个 PR 提交算，每周接近 100,000 机时，这要感谢我们所有热情高涨的贡献者。

还有两个任务建立在同一套选择之上。flaky 检查会在每种 sanitizer 下把变更涉及的测试反复跑很多次；过去 30 天里它在约 5% 的 PR 提交上失败过，每次失败都在合并前抓出了一个不稳定的测试。定向 AST fuzzer 则对选中测试的查询做 fuzz，而不是对随机查询，于是它的时间预算花在了变更代码附近。

为了让这张表保持最新，它通过一次带 `-DWITH_COVERAGE_DEPTH=ON` 的夜间构建来更新，在这种构建下服务器能读取自己的 LLVM 计数器。每个测试开始前，runner 执行 `SYSTEM SET COVERAGE TEST '<test name>'`。服务器冲刷上一个测试的计数器，用自身二进制的覆盖率映射把它们解析成文件与行区间，写入 `system.coverage_log`，然后重置计数器。功能测试是一个一个跑的，所以计数器只属于一个测试。集成测试按模块记录，通过每个 server、Keeper 和 bridge 进程写在各自日志旁边的文件——因为一个模块随时可能杀掉它的服务器。每个分片结束时，行被导出到 CIDB。

{{< figure src="/images/posts/clickhouse/blog-0550-how-well-is-clickhouse-tested/02-flow.svg" caption="测试选择的工作方式：PR 的变更行在 per-test 覆盖表里查候选，按「罕见且窄」打分后交给定向 sanitizer 任务，另外两个来源（触碰文件、近期失败）永远全跑。" >}}

## 每个 PR 的覆盖率：只提升真正需要的信心

master 的数字回答「覆盖了多少」，per-test 数据回答「哪些测试覆盖」，而第三个问题是评审者会问的：这个 PR 的代码被测到了吗？一个 pull request 的 `LLVM Coverage` 任务会在 CI 评论里回答它。pull request 通过 `ci-coverage` 或 `ci-llvm-coverage` 标签按需触发这个任务。下面是 [#127836](https://github.com/ClickHouse/ClickHouse/pull/127836#issuecomment-6416656492)（一次 `MergeTree` 里的改动）上的评论：

> LLVM Coverage Report
>
> Measured on commit 2bce354c.
>
> | Metric | Baseline | Current | Δ |
> | --- | --- | --- | --- |
> | Lines | 88.70% | 88.60% | -0.10% |
> | Functions | 91.50% | 91.50% | +0.00% |
> | Branches | 80.40% | 80.40% | +0.00% |
>
> **Changed lines:** Changed C/C++ lines covered: 181/192 (94.27%) · [Uncovered code](https://s3.amazonaws.com/clickhouse-test-reports/PRs/127836/2bce354c8fd7aa68323e503c5ea5524dcd0722c2/pr/llvm_coverage/print_uncovered_code/print_uncovered_code.log)
>
> [Full report](https://s3.amazonaws.com/clickhouse-test-reports/PRs/127836/2bce354c8fd7aa68323e503c5ea5524dcd0722c2/pr/llvm_coverage/generate_llvm_coverage_report/index.html) · [Diff report](https://s3.amazonaws.com/clickhouse-test-reports/PRs/127836/2bce354c8fd7aa68323e503c5ea5524dcd0722c2/pr/llvm_coverage/generate_llvm_coverage_diff_report/index_diff.html)

### 差分代码覆盖率

[差分报告](https://s3.amazonaws.com/clickhouse-test-reports/PRs/127836/2bce354c8fd7aa68323e503c5ea5524dcd0722c2/pr/llvm_coverage/generate_llvm_coverage_diff_report/index_diff.html)是只针对变更文件的覆盖率报告，并与 master 基线并排。被测试执行过的新增行是绿色，没有任何执行的新增行是红色，未变更的行保留基线颜色。它由 `lcov` 和 `genhtml` 从两份 tracefile 生成：一份来自 PR 运行，一份来自最近的 master 祖先，各裁剪到变更文件，并用 PR diff 作为两套行号之间的映射。

![显示变更行覆盖与未覆盖情况的差分覆盖率报告](https://clickhouse.com/uploads/differential_coverage_report_4737a95904.png)

这个任务还会把[未覆盖代码](https://s3.amazonaws.com/clickhouse-test-reports/PRs/127836/2bce354c8fd7aa68323e503c5ea5524dcd0722c2/pr/llvm_coverage/print_uncovered_code/print_uncovered_code.log)连同上下的行以纯文本形式写出来，评审者不必打开 HTML 就能读到这个 PR 里那 11 行未测试代码。它还有一道闸门：如果一个 PR 的总行覆盖率比 master 低超过 0.3 个百分点，检查就会失败。

### 新增覆盖的代码

只加测试的 PR 不改任何 C++ 行，所以差分报告没东西可展示。对这类 PR，任务回答的是反过来的问题：哪些行 master 没覆盖、而这个 PR 现在覆盖了？agent 的 PR [#127806](https://github.com/ClickHouse/ClickHouse/pull/127806#issuecomment-6494581419) 的评论是：

> **Changed lines:** Uncovered code analysis did not run: No coverable C/C++ source files changed (contrib/ is excluded from coverage).
>
> **Newly covered:** +535 lines in 46 files (-99 lines lost coverage) · [Details](https://s3.amazonaws.com/clickhouse-test-reports/PRs/127806/13b9c091f290ee311cadfab2c87cc87d615374ea/pr/llvm_coverage/newly_covered_lines/newly_covered_lines.log)

[详情](https://s3.amazonaws.com/clickhouse-test-reports/PRs/127806/13b9c091f290ee311cadfab2c87cc87d615374ea/pr/llvm_coverage/newly_covered_lines/newly_covered_lines.log)按文件列出这些行。PR 的 tracefile 会与 master 基线以及最多六份更早的 master tracefile 比较：一行只有「在所有基线里命中数都为零、且在 PR 运行里有命中」才算新增覆盖；只有「在所有基线里都有命中、在 PR 运行里没有命中」才算丢失。更早的那几份基线正是让这个数字可用的原因。只用一份基线时，后台线程和并行执行每轮会产生约 1,300 行假的「新增覆盖」；用七份时约 150 行。

### 丢失的基线覆盖

一个 PR 可能改动既有逻辑，使某条代码路径不再被任何测试执行。我们统计变更文件里这类行，称之为「丢失的基线覆盖」（lost baseline coverage），并给它加了闸门。实践中这个计数几乎总是空的；不空的时候，原因也是某次运行中测试表现不同，而不是改动本身。三个月后我们把它删掉了。总覆盖率闸门用更少的噪声做了同样的事，而「丢失覆盖」的计数则保留在上面的新增覆盖报告里。

## 未来应该是什么样？

这套装置已经回本了！我们知道测试执行了 ClickHouse 的多少代码，精确到行。每个 PR 都能得到关于自己代码的判定，sanitizer 运行的成本只是一年前的一小部分，还有一个 agent 每天把红线变成测试。但我们还没做完。我们希望数字更精确，也希望它们能告诉我们更多关于代码的信息。虽然想法很多，眼下最靠前的几个是：

- 被覆盖的行不等于被测过的行。测试不该只执行代码，还要验证它做了什么；源码里一个小改动就应该让某些测试失败。覆盖率看不到这一点，变异测试（mutation testing）可以，这是我们下一个想试的东西。
- 同一个二进制、同一个套件的两次运行仍然给出不完全相同的覆盖率。后台线程和并行执行留下每轮几百行的噪声地板，所以每次比较都需要几份基线。我们希望一次运行就够。
- per-test 数据有盲区。新源码文件在合并后的第二天夜里之前没有行，所以定向任务无法为它选测试。而且一个测试只为自己执行过的部分记功；后台线程干的活会算在当时正在跑的那个测试头上。
- 报告统计的是行、函数、分支，还没有回答我们最初的问题：哪些功能和设置被覆盖了？per-test 表里有这个数据。一个设置或一个功能就是一组代码区域，我们知道哪些测试到达了每一处。把它变成报告是我们还没做的工作。

在一个快速增长的行业里，机器人越来越对开发负责，我们正做迄今为止最大的努力，去提升对它们产出的信心。这份努力有各种形状和大小，而同时提升测试覆盖率和测试审视力度，大概是其中最大的一份！如果你想和一群非常在意数据库质量的队友并肩工作，看看我们的[招聘页面](https://clickhouse.com/company/careers)。ClickHouse 一直在寻找能借助 CI 的力量、在问题触达用户之前就拦住它们的贡献者。

---

## 总结

- **覆盖率是「可观测性」而不是「KPI」**：行 / 函数 / 分支三个数字度量不同东西，函数覆盖率最粗（200 行 1 调用与 1 行等权），只盯一个数字会让优化方向跑偏。
- **测量口径变更必须公开解释**：8 月底的跃升来自「被杀掉的服务器 profile 现在会被计入」，9 月下旬的下凹来自剔除 107,000 行非交付代码——不是测试变多变少，而是统计规则变了。
- **全有或全无的合并策略是有意为之**：23 个分片里缺一份就不发布，因为「部分测量」会让人误判趋势；代价是拿到报告的延迟和重跑成本。
- **per-test 覆盖数据是省钱的关键**：正是因为知道哪个测试执行了哪几行，才敢把 sanitizer 任务从「全量」裁到「定向」，每个 PR 提交省约 40 机时。
- **测试选择的边界**：宽于 40 行、或被 150 个以上测试拥有的区域会被当作「太泛」忽略；新文件在合并次日之前没有数据；后台线程的工作会被算到时正在跑的测试头上。
- **准确率的下一步是变异测试**：覆盖率能证明「这行被执行过」，但证明不了「测试会因这行改动而失败」，这是当前方法的结构性盲区。

一句话概括：ClickHouse 把覆盖率从「一个汇报数字」做成了「一套驱动 CI 裁剪与自动补测试的数据基础设施」，而它自己的下一步，是从「执行过」走向「验证过」。

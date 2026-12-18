# 测试 ClickHouse 的性能

> 原文标题：Testing the Performance of ClickHouse
> 原文链接：https://clickhouse.com/blog/testing-the-performance-of-click-house
> 发布日期：2022-07-12
> 原文作者：Alexander Kuzmenkov

---

## 核心要点

- ClickHouse 的速度来自架构选择与算法优化的正确组合，但**性能不会被自动保留**：2021 年 7 月单月就合并了 60 位作者的 319 个 PR，任何没有被持续「选择」的品质都会在这股变更流里流失。
- 端到端性能测试规模是**约 3000 条查询、组织成约 200 个 test**，大量使用真实数据集（例如用 `clickhouse-obfuscator` 混淆过的 Yandex.Metrica 生产数据），每个 PR 都跑，作为 CI 的一部分。
- 单查询用**中位数**衡量而不是最大值或最小值：最大值会被磁盘抖动、网络延迟拉到近乎无上限，最小值会漏掉「部分运行慢」的缓存边界效应，中位数对离群值敏感但对噪声稳定。
- 现在的做法是**参照版本与被测版本在同一台机器上同时跑、逐条交替执行查询**，用非参数 bootstrap 构造中位数差值的随机化分布，得出阈值 `T`；这样能消掉历史上「机器快坏了 / `atop` 被升级坏」这类系统性误差。
- 判定协议只有四种结局：`abs(D) <= T` 不显著、`abs(D) <= 5%` 不重要、`abs(T) >= 10%` 查询本身抖动过大（灵敏度不足）、`abs(D) >= T` 且 `>= 5%` 才算真有意义的回归。
- 那套「打补丁让绿灯亮起来」的旧系统（作者称之为 mining the green check）被明确否掉了：它按每个查询写越来越复杂的启发式、结果不好就重启，最后浪费算力却给不出真实性能画面。

## 导读

这篇文章回答的不是「ClickHouse 有多快」，而是「你怎么知道它现在还是快的，以及变慢了怎么办」。作者把性能回归测试拆成三个必须同时成立的部分：可重复的测量（中位数、同机交替执行）、可判定的统计（用 bootstrap 得到「什么都没变时你也会看到多大差异」这个阈值）、可解释的归因（内置采样 profiler、flamegraph、`ProfileEvents`、硬件计数器）。文中最有价值的是那套四分支判定协议，它把「跑出个数字」变成「能对数字下结论」。读完之后你能判断自己的性能测试到底在测什么，也能识别出「几百条查询其实什么也没测」这类最容易被忽略的失效模式。

---

ClickHouse 的主要卖点之一是它非常快，很多情况下能把硬件用到理论极限。许多独立基准测试都注意到了这一点，比如[这一个](http://brandonharris.io/redshift-clickhouse-time-series/)。这种速度归根结底来自架构选择与算法优化的正确组合，再撒上一小撮魔法粉末。我们网站上有[这些因素的综述](https://clickhouse.com/docs/en/faq/general/why-clickhouse-is-so-fast)，ClickHouse 首席开发者 Alexey Milovidov 也做过一场演讲 [《ClickHouse 性能优化的秘密》](https://www.youtube.com/watch?v=ZOZQCQEtrz8)。但这些都是「事物现状」的静态画面。软件是活的、不断变化的有机体，而 ClickHouse 变化得非常快——给你一个量级感：2021 年 7 月，我们合并了 60 位不同作者提交的 319 个 pull request（[实时统计在这里](https://gh-api.clickhouse.com/play?user=play#c2VsZWN0IGRhdGVfdHJ1bmMoJ21vbnRoJywgY3JlYXRlZF9hdCkgbW9udGgsIHVuaXEoY3JlYXRvcl91c2VyX2xvZ2luKSBhdXRob3JzLCB1bmlxKG51bWJlcikgcHJzIGZyb20gZ2l0aHViX2V2ZW50cyB3aGVyZSByZXBvX25hbWUgPSAnQ2xpY2tIb3VzZS9DbGlja0hvdXNlJyBhbmQgbm90IGhhc0FueShsYWJlbHMsIFsncHItYmFja3BvcnQnLCAncHItZG9jdW1lbnRhdGlvbicsICdwci1jaGVycnlwaWNrJ10pIGFuZCBtZXJnZWQgYW5kIGNyZWF0ZWRfYXQgYmV0d2VlbiAnMjAyMC0wOS0wMScgYW5kICcyMDIxLTA5LTAxJyBncm91cCBieSBtb250aA==)）。任何没有被主动选择保留的品质，都会在这无尽的变更流里丢失，性能也不例外。因此，我们必须有一套流程来确保 ClickHouse 始终保持快速。

## 测量与比较性能

首先，我们凭什么知道它快？我们做大量基准测试，而且种类很多。最基础的一种是微基准（micro-benchmark）：它不使用服务器的完整代码，而是孤立地测试某个特定算法。我们用它们为某个聚合函数挑更好的内层循环，或者测试哈希表的各种布局，等等。举例来说，当我们发现某个竞争数据库引擎执行带 `sum` 聚合函数的查询比我们快一倍时，我们测试了几十种 `sum` 的实现，最终找到性能最好的那一种（可以看[这场演讲](https://www.youtube.com/watch?v=MJJfWoWJq0o)，俄语）。但孤立地测试某个算法，并不足以说明整条查询会怎么跑。我们还必须对整条查询做端到端测量，而且经常要用真实的生产数据，因为数据的特性（例如基数与取值分布）会严重影响性能。目前我们大约有 3000 条端到端测试查询，被组织成约 200 个 [test](https://github.com/ClickHouse/ClickHouse/tree/6c4c3df96e41425185beb0c471a8dde0ce6f25a7/tests/performance)。其中很多使用真实数据集，比如[Yandex.Metrica 的生产数据](https://clickhouse.com/docs/en/getting-started/example-datasets/metrica)，按[这里](https://habr.com/ru/company/yandex/blog/485096/)描述的方式用 `clickhouse-obfuscator` 做过混淆。

微基准通常由开发者在写代码时自己跑，但为每一次改动手动跑完整的端到端测试集并不现实。我们用一个自动化系统来做这件事：它是持续集成检查的一部分，对每个 pull request 都跑。它测量某个 pull request 引入的代码改动是否影响了性能、影响的是哪类查询、影响多大，并在出现回归时告警给开发者。下面是一份典型报告的样子。

![perf-test-1.jpg](https://clickhouse.com/uploads/perf_test_1_64cfe8f94a.jpg)

要谈「性能的变化」，我们首先得测量这个性能。对单条查询而言，最自然的度量是耗时。它容易受随机波动影响，所以我们必须多测几次，再用某种方式取平均。从应用的角度看，最有意思的统计量是最大值：我们想保证比如建在 ClickHouse 上的分析看板是响应得过来的。然而查询耗时可能因为突然的磁盘负载尖峰或网络延迟这类随机因素涨到几乎无上限，所以用最大值不现实。最小值也很有意思——毕竟它有个理论上界：我们知道某个算法在特定硬件、理想条件下最快也就这么快。但只看最小值会漏掉「有些运行慢、有些运行不慢」这种情况（例如某个缓存里的边界效应）。于是我们折中，测量中位数。它是一个稳健统计量，对离群值有合理的敏感性，对噪声又足够稳定。

测量完性能之后，我们怎么判断它变了？由于各种随机与系统性因素，查询耗时总在漂移，数字总在变，问题在于这个变化是否有意义。假设我们有服务器的一个旧版本和一个新版本，它们对这条查询会稳定地给出不同结果，还是只是碰巧？要回答这个问题，就得动用统计方法。这些方法的核心思想是把观测值对照某个参考分布，判断我们观测到的结果是否可能属于这个分布；如果不可能，就说明打了补丁的服务器的性能特性确实不同了。

选择参考分布是起点。一种办法是为过程建立数学模型。这对简单的事情很有效，比如把一枚硬币抛固定次数：我们可以解析地推出正面次数服从二项分布，并在给定所需[显著性水平](https://en.wikipedia.org/wiki/P-value#Definition_and_interpretation)下得到这个次数的置信区间。如果观测到的正面次数不在这个区间内，我们就能断定这枚硬币有偏。然而，从第一性原理出发为查询执行建模太复杂了。我们能做的最好程度，是用硬件能力估算这条查询原则上能跑多快，然后努力达到那个吞吐量。

对于那些难以建模的复杂过程，一个实际的选择是使用同一过程的历史数据。我们过去确实对 ClickHouse 这么做过：对每个被测 commit，我们测量每条测试查询的运行时间并存进数据库。之后可以把打了补丁的服务器与这些参考值比对，画出随时间变化的图，诸如此类。这种方法的主要问题是由环境引入的系统性误差。有时性能测试任务被调度到一台硬盘将死的机器上，或者有人把 `atop` 升级到坏掉的版本、让每次内核调用都慢一倍，诸如此类，无穷无尽。这就是我们现在改用另一种方法的原因。

我们让服务器的参照版本和被测试版本**同时在同一台机器上运行**，然后逐条轮流在两者上执行测试查询。这样我们就消除了大部分系统性误差，因为两个服务器受到的影响是同等的。接着我们可以比较从参照服务器进程得到的结果集和从被测服务器进程得到的结果集，看它们是否看起来一样。用两个样本比较分布本身就是个很有意思的问题。我们使用非参数 bootstrap 方法，为中位数查询耗时的观测差值构造随机化分布。这个方法在 [[1]](#ref1) 里有详细描述，那篇文献用它来观察改变肥料配比会如何改变番茄植株的产量。ClickHouse 和番茄差别不大，只是我们要检查的是代码改动如何影响性能。

![性能回归判定链路：参照版与被测版同机交替执行、用 bootstrap 求出噪声阈值 T，只有中位数差值 D 同时超过 T 和 5% 才算真正的回归。](/images/posts/clickhouse/blog-0864-testing-the-performance-of-click-house/01-flow.svg)

这个方法最终给出一个阈值数字 _T_：即使什么都没变，我们在新旧服务器之间也可能观察到的中位数查询耗时最大差值。有了这个阈值 _T_ 和实测的中位数差值 _D_，判定协议就很直接：

1. _abs(D) <= T_ —— 变化在统计上不显著，
2. _abs(D) <= 5%_ —— 变化太小，不重要，
3. _abs(T) >= 10%_ —— 这条测试查询的耗时抖动过大，导致灵敏度很差，
4. 最后，_abs(D) >= T 且 abs(D) >= 5%_ —— 存在统计显著、且幅度也显著的变化。

最有趣的是第 _(3)_ 类不稳定的查询。当同一版本的服务器在不同运行之间耗时差异都很大时，意味着我们无法检测性能变化，因为这些变化会被噪声淹没。这类查询往往最难调试，因为没有一个直接的办法去比较「好」服务器和「坏」服务器。这个话题值得单独写一篇文章，我们下一篇就发。现在先看第 _(4)_ 条这个理想路径。这正是这套系统要捕捉的、真实且值得注意的性能变化。接下来做什么？

## 理解变化背后的原因

排查代码性能问题，通常从挂上 profiler 开始。在 Linux 上你会用 `perf`，这是一个采样 profiler，它周期性收集进程的栈回溯，于是你就能看到程序把时间花在哪里的聚合画面。在 ClickHouse 里，我们其实内置了一个采样 profiler，它把结果存进系统表，所以不需要外部工具。它可以对所有查询开启，也可以只对某一条查询开启，通过[文档里描述的设置](https://clickhouse.com/docs/en/operations/optimizing-performance/sampling-query-profiler)来传。它默认开启，所以如果你用的是较新版本的 ClickHouse，你其实已经拥有一份生产服务器负载的合并 profile 了。要可视化它，我们可以用那个著名的[火焰图](https://github.com/brendangregg/FlameGraph)生成脚本：

```
clickhouse-client -q "SELECT
    arrayStringConcat(
        arrayMap(
            x -> concat(splitByChar('/', addressToLine(x))[-1],
                '#', demangle(addressToSymbol(x))),
            trace),
        ';') AS stack,
    count(*) AS samples
FROM system.trace_log
WHERE trace_type = 'Real'
AND query_id = '4aac5305-b27f-4a5a-91c3-61c0cf52ec2a'
GROUP BY trace" \
| flamegraph.pl

```

举个例子，就用上面看到的那次测试运行。被测的 [pull request](https://github.com/ClickHouse/ClickHouse/pull/26248) 目的是加速针对可空整数类型的 `sum` 聚合函数。我们看 `sum` 这个 test 的第 8 条查询：`SELECT sum(toNullable(number)) FROM numbers(100000000)`。测试系统报告它的性能提升了 38.5%，并为此生成了一份「差分」形式的火焰图，展示不同函数所占的相对时间。可以看到，负责求和的这个函数 `DB::AggregateFunctionSumData<unsigned long>::addManyNotNull<unsigned long>` 现在少花 15% 的时间。

![perf-test-2.jpg](https://clickhouse.com/uploads/perf_test_2_47ad736705.jpg)

为了找到更多性能变化的线索，我们可以检查新旧服务器之间各种查询指标的变化。这包括 `system.query_log.ProfileEvents` 里的所有指标，例如 `SelectedRows` 或 `RealTimeMicroseconds`。ClickHouse 还会用 Linux 的 `perf_event_open` API 跟踪硬件 CPU 指标，比如分支预测失败或缓存未命中的次数。下载测试输出的压缩包之后，我们可以用一个简单的临时[脚本](https://gist.github.com/akuzm/bb28a442f882349e0a5ec2b5262b97d0)为这些指标做统计与作图。

![sum_8_scatter_2d_PerfBranchInstructions_per_client_time.png](https://clickhouse.com/uploads/sum_8_scatter_2d_Perf_Branch_Instructions_per_client_time_6bb16b58df.png)

这张图画的是老服务器与新服务器上每秒执行的分支指令数。可以看到分支指令数大幅下降，这或许能解释性能差异。被测的 pull request 去掉了一些 `if` 并用乘法替代，所以这个解释听起来合理。

虽然并排比较对系统性误差更稳健，但历史数据在定位「回归是哪次引入的」或者排查不稳定的测试查询时仍然很有价值。这就是我们把所有测试运行结果都存进 ClickHouse 数据库的原因。还是看 `sum` test 里的第 8 条查询。我们可以用这条 [SQL 查询](https://play-ci.clickhouse.com/play?user=play#V0lUSCAwLjA1IEFTIHMKU0VMRUNUIG9sZF9zaGEsIG5ld19zaGEsIGV2ZW50X3RpbWUsIG1lc3NhZ2UsIG9sZF92YWx1ZSBBUyBgb2xkIHNlcnZlcmAsICAgbmV3X3ZhbHVlIEFTIGBuZXcgc2VydmVyYCwgYmVmb3JlIEFTIGBwcmV2IDExIHJ1bnNgLCBhZnRlciBBUyBgbmV4dCAxMSBydW5zYCwgICAgZGlmZiBBUyBgZGlmZiwgcmF0aW9gLCBzdGF0X3RocmVzaG9sZF9oaXN0b3JpY2FsIEFTIGBzdGF0IHRocmVzaG9sZCwgcmF0aW8sIGhpc3RvcmljYWxgLCBzdGF0X3RocmVzaG9sZCBBUyBgc3RhdCB0aHJlc2hvbGQsIHJhdGlvLCBwZXItcnVuYCwgY3B1X21vZGVsLHF1ZXJ5X2Rpc3BsYXlfbmFtZQpGUk9NIAooU0VMRUNUICosIHJ1bl9hdHRyaWJ1dGVzX3YxLnZhbHVlIEFTIGNwdV9tb2RlbCwKICAgICAgICBtZWRpYW4ob2xkX3ZhbHVlKSBPVkVSIChQQVJUSVRJT04gQlkgcnVuX2F0dHJpYnV0ZXNfdjEudmFsdWUsIHRlc3QsIHF1ZXJ5X2luZGV4LCBxdWVyeV9kaXNwbGF5X25hbWUgT1JERVIgQlkgZXZlbnRfZGF0ZSBBU0MgUk9XUyBCRVRXRUVOIDExIFBSRUNFRElORyBBTkQgQ1VSUkVOVCBST1cpIEFTIGJlZm9yZSwKICAgICAgICBtZWRpYW4obmV3X3ZhbHVlKSBPVkVSIChQQVJUSVRJT04gQlkgcnVuX2F0dHJpYnV0ZXNfdjEudmFsdWUsIHRlc3QsIHF1ZXJ5X2luZGV4LCBxdWVyeV9kaXNwbGF5X25hbWUgT1JERVIgQlkgZXZlbnRfZGF0ZSBBU0MgUk9XUyBCRVRXRUVOIENVUlJFTlQgUk9XIEFORCAxMSBGT0xMT1dJTkcpIEFTIGFmdGVyLAogICAgICAgIHF1YW50aWxlRXhhY3QoMC45NSkoYWJzKGRpZmYpKSBPVkVSIChQQVJUSVRJT04gQlkgcnVuX2F0dHJpYnV0ZXNfdjEudmFsdWUsIHRlc3QsIHF1ZXJ5X2luZGV4LCBxdWVyeV9kaXNwbGF5X25hbWUgT1JERVIgQlkgZXZlbnRfZGF0ZSBBU0MgUk9XUyBCRVRXRUVOIDM3IFBSRUNFRElORyBBTkQgQ1VSUkVOVCBST1cpIEFTIHN0YXRfdGhyZXNob2xkX2hpc3RvcmljYWwKICAgIEZST00gcGVyZnRlc3QucXVlcnlfbWV0cmljc192MgogICAgTEVGVCBKT0lOIHBlcmZ0ZXN0LnJ1bl9hdHRyaWJ1dGVzX3YxIFVTSU5HIChvbGRfc2hhLCBuZXdfc2hhKQogICAgV0hFUkUgKGF0dHJpYnV0ZSA9ICdsc2NwdS1tb2RlbC1uYW1lJykgQU5EIChtZXRyaWMgPSAnY2xpZW50X3RpbWUnKQogICAgICAgIC0tIG9ubHkgZm9yIGNvbW1pdHMgaW4gbWFzdGVyCiAgICAgICAgQU5EIChwcl9udW1iZXIgPSAwKQogICAgICAgIC0tIHNlbGVjdCB0aGUgcXVlcmllcyB3ZSBhcmUgaW50ZXJlc3RlZCBpbgogICAgICAgIEFORCAodGVzdCA9ICdzdW0nKSBBTkQgKHF1ZXJ5X2luZGV4ID0gOCkKKSBBUyB0CkFOWSBMRUZUIEpPSU4gYGdoLWRhdGFgLmNvbW1pdHMgT04gbmV3X3NoYSA9IHNoYQpXSEVSRQogICAgLS0gQ2hlY2sgZm9yIGEgcGVyc2lzdGVudCBhbmQgc2lnbmlmaWNhbnQgY2hhbmdlIGluIHF1ZXJ5IHJ1biB0aW1lLCBpbnRyb2R1Y2VkIGJ5IGEgY29tbWl0OgogICAgLS0gMSkgb24gYSBoaXN0b3JpY2FsIGdyYXBoIG9mIHF1ZXJ5IHJ1biB0aW1lLCB0aGVyZSBpcyBhIHN0ZXAgYmV0d2VlbiB0aGUgYWRqYWNlbnQgY29tbWl0cywKICAgIC0tIHRoYXQgaXMgaGlnaGVyIHRoYW4gdGhlIG5vcm1hbCB2YXJpYW5jZSwKICAgICgoKGFicyhhZnRlciAtIGJlZm9yZSkgLyBpZihhZnRlciA+IGJlZm9yZSwgYWZ0ZXIsIGJlZm9yZSkpIEFTIHN0ZXBfaGVpZ2h0KSA+PSBncmVhdGVzdChzLCBzdGF0X3RocmVzaG9sZF9oaXN0b3JpY2FsKSkKICAgIC0tIDIpIGluIHNpZGUtdG8tc2lkZSBjb21wYXJpc29uIG9mIHRoZXNlIHR3byBjb21taXRzLCB0aGVyZSB3YXMgYSBzdGF0aXN0aWNhbGx5IHNpZ25pZmljYW50IGRpZmZlcmVuY2UKICAgIC0tIHRoYXQgaXMgYWxzbyBoaWdoZXIgdGhhbiB0aGUgbm9ybWFsIHZhcmlhbmNlLAogICAgICAgIEFORCAoYWJzKGRpZmYpID49IGdyZWF0ZXN0KHN0YXRfdGhyZXNob2xkLCBzdGF0X3RocmVzaG9sZF9oaXN0b3JpY2FsLCBzKSkKICAgIC0tIDMpIGZpbmFsbHksIHRoaXMgc2lkZS10by1zaWRlIGRpZmZlcmVuY2UgaXMgb2YgbWFnbml0dWRlIGNvbXBhcmFibGUgdG8gdGhlIHN0ZXAgaW4gaGlzdG9yaWNhbCBncmFwaHMuCiAgICAgICAgQU5EIChhYnMoZGlmZikgPj0gKDAuNyAqIHN0ZXBfaGVpZ2h0KSkKb3JkZXIgYnkgZXZlbnRfdGltZSBkZXNjCmZvcm1hdCBWZXJ0aWNhbAoKCg==)到在线的 ClickHouse CI 数据库里重建性能变化历史。打开链接跑一下，你就能自己检查这条查询并看到结果。整个测试历史里出现过三次显著的性能变化。最近的一次就是开头那个 PR 带来的加速。第二次加速与全面切换到 clang 11 有关。有意思的是，还有一次小幅变慢，来自一个本意是加速它、结果反而拖慢了的 PR。

> 💡 **译注**：这里为什么要「同机、同时、逐条交替」，而不是各自跑到另一个干净环境里测？因为性能测试的敌人不是随机噪声（那可以多测几次平均掉），而是环境带来的系统性偏差——同一台机器上两块盘的老化程度、内核补丁、后台任务都不一样。参照版和被测版跑在同一台机器上，环境偏差对两边是共模的，相减时会被抵消；而如果拿「上周参照版在 A 机器上的结果」去比「今天被测版在 B 机器上的结果」，你测到的很可能只是机器差异。这也是文中所说「用历史基线失败」的原因：不是历史数据没用，而是它不能作为判定依据，只能用于事后追溯。

## 可用性上的考量

不管内部怎么实现，一个测试系统必须真的能在开发流程里用起来。首要的一点是误报率要尽可能低。误报的排查成本很高，而且如果误报频繁发生，开发者就会认为这个测试整体不可靠，于是连真报也一起忽略。测试还必须提供一份简洁的报告，让人一眼看出哪里出了问题。这一点我们其实没真正做到。这个测试的失效模式比普通的功能测试多得多，更糟的是，其中一些失效是量化的而非二元的。很多复杂度是本质性的，我们靠提供良好的文档、并在报告页面里直接链到相关章节来缓解。另一件重要的事是：用户必须能在事后（post-mortem）排查一条有问题的查询，而不必在本地重跑它。这就是我们尽量导出每一个指标、每一个中间结果、且用易于处理的纯文本格式的原因。

在组织层面，很难避免系统退化成一个做了大量无用功、只为了显示一个绿色勾却给不出任何洞察的东西。我喜欢把这个过程叫做「挖绿勾」（mining the green check），类比加密货币。我们上一套系统就是这样：它为每条测试查询定制越来越复杂的启发式来防止误报，结果不好看就自我重启好多次，诸如此类。最终它浪费了大量算力，却没有给出服务器性能的真实画面。如果你想知道性能到底变没变，还是得手工复查。这种尴尬局面源于开发工作的激励机制——大多数时候，开发者只想把 pull request 合进去，不想被某些晦涩的测试失败打扰。写一条好的性能测试查询也并不总是简单。随便一条查询不行——它必须给出可预测的性能、不能太快也不能太慢、要真的测到点什么东西，等等。在收集了更精确的统计之后，我们发现有好几百条测试查询其实什么有意义的东西都没测，比如它们的结果在多次运行之间能变化 100%。另一个问题是，性能经常在没有相关代码改动的情况下出现统计显著的变化（真报），原因比如可执行文件布局的随机差异。鉴于所有这些困难，一个能用的性能测试系统注定会给开发流程带来明显的摩擦。而大多数「显而易见」的消除摩擦的办法，最终都归结为「挖绿勾」。

从实现上看，我们这套系统有个特别之处：它不依赖那些知名的统计软件包，而是大量使用 `clickhouse-local`——一个把 ClickHouse 的 SQL 查询处理器变成命令行工具的东西。把所有计算都放在 ClickHouse SQL 里做，帮我们发现了 `clickhouse-local` 的 bug 和易用性问题。这套性能测试还继续兼任一项职责：作为重量级的 SQL 测试，它有时能抓到复杂 join 之类新引入的 bug。查询 profiler 在性能测试里始终开启，这也帮我们发现了自己 fork 的 `libunwind` 里的 bug。执行测试查询时，我们用的是第三方 [Python driver](https://github.com/mymarilyn/clickhouse-driver)。这是我们在 CI 里唯一使用该 driver 的地方，它同样帮我们发现了原生协议处理上的一些 bug。还有一个不太光彩的事实：脚手架代码里有不合理数量的 bash，但这至少让我们确信，在 CI 里跑 [shellcheck](https://github.com/koalaman/shellcheck) 非常有用。

以上就是对 ClickHouse 性能测试系统的概览。请期待下一篇文章，我们会在那里讨论性能测试失败里最麻烦的一类——不稳定的查询耗时。

_2021-08-20 [Alexander Kuzmenkov](https://github.com/akuzm). 题图摄影 [Alexander Tokmakov](https://github.com/tavplubix)_

参考：

<a id="ref1"></a>

1. Box, Hunter, Hunter, 2005. 《Statistics for experimenters》, p. 78: A Randomized Design Used in the Comparison of Standard and Modified Fertilizer Mixtures for Tomato Plants.

## 总结

- **性能需要被持续选择，否则会在变更流里流失**：单月 319 个 PR、60 位作者的节奏下，任何没有自动化防线的品质都会退化，所以 ClickHouse 把端到端性能测试做成了 CI 的固定环节，规模约 3000 条查询 / 200 个 test。
- **度量选型决定了你能看见什么**：用中位数而不是最大值（受抖动影响、无上界）或最小值（漏掉部分运行变慢的情况），是对「稳健性」与「灵敏度」的一次刻意折中。
- **判定必须基于共模误差抵消**：参照版与被测版同机同时、逐条交替执行，再用非参数 bootstrap 得到阈值 `T`，从而把「环境坏掉」与「代码变慢」区分开。历史基线适合事后追溯，不适合当判定依据。
- **四分支判定协议是这套系统的核心**：不显著 / 变化太小 / 查询本身抖动过大 / 真有显著回归。注意第 3 类（`abs(T) >= 10%`）不是「变快了」，而是这条查询失去了检测能力，应先修查询本身。
- **归因顺序是 profiler 先行**：内置采样 profiler 落 `system.trace_log`，配火焰图看热点；再对比 `system.query_log.ProfileEvents` 与 `perf_event_open` 的硬件计数（本例中分支指令数骤降，对应 PR 把 `if` 换成乘法）。
- **最容易踩的坑是「挖绿勾」**：为了消除误报而堆启发式、失败就重启，最后只产出一个没有信息量的绿色勾。宁可承认这个测试有摩擦，也不要用无法解释的绿灯换掉真实信号。

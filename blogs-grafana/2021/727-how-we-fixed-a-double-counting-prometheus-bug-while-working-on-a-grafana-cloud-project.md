# 我们在做 Grafana Cloud 项目时如何修掉一个 Prometheus 重复计数 bug

> 原文标题：How we fixed a double-counting Prometheus bug while working on a Grafana Cloud project
> 原文链接：https://grafana.com/blog/how-we-fixed-a-double-counting-prometheus-bug-while-working-on-a-grafana-cloud-project/
> 发布日期：2021-08-20

---

## 核心要点

- 作者在为 PromQL 查询生成器写集成测试时发现：`sum_over_time(foo[30s])` 以 60s 步长求值，60s 处的返回值偏大——期望 25 实际 35，序列中的第二个样本被重复计入。
- 根因在 Prometheus 的 `memSafeIterator`：它由 `xorIterator` 加一个存放最近四个样本的缓冲区组成，而 `Seek()` 只推进了内部迭代器，没有同步自己的当前位置。
- `memSafeIterator` 是 Go struct，内部迭代器是嵌入字段（embedded field），因此调用 `memSafeIterator.Seek()` 时实际执行的是内部迭代器的 `Seek()`，方法被「静默」代理了。
- 修复方式很直接：给 `memSafeIterator` 补一个自己的 `Seek()` 方法，让它同步更新当前样本位置，随后提交到 Prometheus（PR #8748）。
- 这个 bug 只在「内存中查询 + 用 `Seek()` 跳到时间窗起点 + 命中缓冲区」三者同时成立时触发，所以长期没被常规查询暴露。
- 方法论上的收获：用真实查询引擎跑集成测试，比只断言生成的查询字符串更容易发现上游 bug。

## 导读

这篇是 Grafana Labs 工程师的一次 debug 复盘，回答的是「生成 PromQL 的代码测试对了，但结果数字偏大，问题到底在哪一层」。作者的测试不是比对字符串，而是把生成的查询丢进真实的 Prometheus 查询引擎执行，于是意外撞上 Prometheus 自身的一个重复计数缺陷。文章顺着 `memSafeIterator` 的 `Seek()`/`Next()` 一条条走完样本读取过程，把「35 而不是 25」的来历算得清清楚楚，最后落到 Go 嵌入字段导致的方法代理。读完你能理解 Prometheus 内存中迭代器的两层结构、`Seek()` 与 `Next()` 的语义差异，以及为什么这类 bug 值得用集成测试而不是单元测试去抓。

---

我在 Grafana Labs 做软件工程师，最近参与了一个生成 PromQL 查询的项目。我们验证生成查询正确性的手段之一，是一套集成测试：把生成的 PromQL 拿到本地启动的 Prometheus 查询引擎上、喂上测试数据执行，再断言结果符合预期。

这套集成测试极其有用，帮我们发现了查询生成器里的不少问题，其中一次，还发现了 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-we-fixed-a-double-counting-prometheus-bug-while-working-on-a-grafana-cloud-project&plcmt=in-text) 自身的一个 bug。这篇博客就讲讲我们是怎么发现它、它由什么引起、以及怎么修的。

## 看到重影

给 PromQL 查询生成器加了一个特性之后，我决定做一个负责任的软件工程师，补上集成测试来验证新行为。

或者说，我*试图*这么做。

不知道为什么，我新写的一个测试就是过不了。查询生成器输出的 PromQL 是正确的，但看起来 Prometheus 自己有问题：执行生成的查询时，返回了错误的结果。

测试做的事情大致如下：

- 创建一条名为 foo 的时间序列，按 30 秒间隔写入样本值 [5, 10, 15, 20, 25]。
- 执行 PromQL 查询 `sum_over_time(foo[30s])`，步长为 60 秒（也就是每隔 60 秒，把最近 30 秒内的样本值求和一次）。

因此我们期望的结果是：

- 0s 处为 5（0s 处单个样本，值为 5）
- 60s 处为 25（30s 处的样本值 10，加上 60s 处的样本值 15）
- 120s 处为 45（90s 处的样本值 20 加上 120s 处的样本值 25）

然而 60s 处的实际结果是 35，而不是 25。

换几组样本值重试那个失败的测试后，我开始看出规律。

比如把样本值改成 [0, 1, 10, 100, 1000]，同样按 30 秒间隔写入，查询和步长与上面一致，60 秒处的结果是 12 而不是 11。

序列里的第二个样本被重复计算了。这个例子里，30s 处的样本（值 1）被算了两次，于是 60s 的结果变成 1+1+10=12，而不是 1+10=11。

回到最初的例子，30s 处的样本（值 10）被重复计算，于是 60s 的结果是 10+10+15=35，而不是 10+15=25。

## 寻找答案

现在问题的大致轮廓有了，该仔细看看查询求值过程中到底发生了什么。带上可复现的失败用例、一个调试器和[合适的背景音乐](https://www.youtube.com/watch?v=e3-5YC_oHjE)，我扎进了 Prometheus 的代码里。

为了计算一条序列的 `sum_over_time()`，Prometheus 查询引擎首先要把相关时间范围内的原始样本取出来。它靠一个能按时间戳递增顺序遍历序列样本的迭代器来做这件事。查询引擎用到的两个迭代器方法是：`Seek()`，把迭代器推进到第一个时间戳大于等于指定值的样本；以及 `Next()`，只是移动到下一个样本。

迭代器有多个实现。`memSafeIterator` 用于查询内存中的样本，它由两部分组成：1）一个读取压缩格式存储样本的内部迭代器（`xorIterator`），2）一个以未压缩格式保存最近四个样本的缓冲区。如果需要的样本落在这最近四个里，`memSafeIterator` 就从自己的缓冲区读；否则直接用内部迭代器的结果。

在我们失败的测试里，`memSafeIterator` 和它的内部迭代器失步了。调用 `Next()` 时，两个迭代器都会前进一个样本；但调用 `Seek()` 时，只有内部迭代器更新了自己的当前样本。这意味着 `memSafeIterator` 没有从缓冲区正确地读取。

为了把解释讲清楚，我们来（简化地）走一遍这个迭代器 bug 如何导致集成测试失败。

![bug 的触发过程：Seek() 只推进了内层 xorIterator，memSafeIterator 仍停在 0s；随后 Next() 让它「追上」到 30s 时按缓冲区逻辑再读一次同一个样本，于是 30s 的值被计入两遍。](/images/posts/grafana/727-how-we-fixed-a-double-counting-prometheus-bug-while-working-on-a-grafana-cloud-project/01-iterator-bug.svg)

一开始，内部的 `xorIterator` 和 `memSafeIterator` 都指向 0s 处的首个样本。要求值 0s 处的 `sum_over_time()`，就读取 0s 处的样本值。由于该样本不在缓冲区里，用的是内部迭代器的结果（也就是 5）。

接着对 60s 处求值，这意味着要把 30s 到 60s 之间所有样本值加起来。此时调用 `Seek()` 移动到该时间范围内最早的样本（这里是 30s 处的样本）。带 bug 的情况下，只有内部迭代器把当前样本更新到了 30s，`memSafeIterator` 还留在 0s 的样本上。

`memSafeIterator` 认为自己还没到达缓冲区，所以读取当前样本时用的是内部迭代器的结果。内部迭代器返回 10，作为时间范围内的第一个值。

由于还没到时间范围的末尾，调用 `Next()` 去取下一个样本。这使 `memSafeIterator` 前进到 30s 处的样本。它检测到自己已经进入缓冲区，于是不再读内部迭代器，而是从缓冲区里把 30s 处的样本值又读了一遍。

再调用一次 `Next()`，`memSafeIterator` 前进到当前时间范围内的最后一个样本，即 60s 处、值为 15 的样本。

把收集到的样本值加起来（10+10+15），就得到了 35 这个错误答案。

## 修复

`memSafeIterator` 是一个 Go struct，它的内部迭代器是一个嵌入字段（embedded field）。这意味着，如果某个方法没有定义在 `memSafeIterator` 上、却定义在内部迭代器上，那么调用时会落到内部迭代器的方法上。

在这个例子里，`memSafeIterator` 自己没有 `Seek()` 方法，而它的内部迭代器有，所以调用 `memSafeIterator.Seek()` 只是让内部迭代器执行了它的 `Seek()`，推进了内部迭代器的当前样本。

> 💡 **译注**：这正是 Go 嵌入字段的「方法提升」容易埋雷的地方——编译器不会报错，`memSafeIterator.Seek()` 在语法上是完全合法的调用，只是语义上悄悄变成了 `memSafeIterator.xorIterator.Seek()`。一旦类型需要维护两份状态（压缩迭代器位置 + 缓冲区位置），任何只推进其中一份的方法都会造成失步。判断这类 bug 的通用信号是：**同一份数据存在两个位置副本时，两个更新路径必须成对实现**。

为了收尾这项调查，我给 `memSafeIterator` 加了一个 `Seek()` 方法，让它正确更新自己的当前样本，把修复提交给 Prometheus，最后确认我们的集成测试都通过了。

## 相关链接

- [修复该 bug 的 Prometheus PR](https://github.com/prometheus/prometheus/pull/8748)
- [Prometheus 中的 memSafeIterator 代码](https://github.com/prometheus/prometheus/blob/b1c179be856043113eb51895f79f8a1d740c4a84/tsdb/head.go#L2659-L2664)
- [memSafeIterator 的初始提交，解释了它的使用场景](https://github.com/prometheus/prometheus/commit/8c31c6e9341f616d0bbfdc16b25c12cbe6f0339b)
- [Prometheus 中的 xorIterator 代码](https://github.com/prometheus/prometheus/blob/b1c179be856043113eb51895f79f8a1d740c4a84/tsdb/chunkenc/xor.go#L242-L255)
- [我们内部集成测试所依据的 Prometheus 查询引擎测试代码](https://github.com/prometheus/prometheus/blob/b1c179be856043113eb51895f79f8a1d740c4a84/promql/test.go)

## 结语

加入 Grafana Labs 九个月以来，我做过指标摄取和查询翻译，了解了若干监控系统，也开始给开源项目做贡献。这个 Prometheus 重复计数的 bug，只是我遇到的有趣问题之一。如果这类工作让你感兴趣，[我们在招人](https://grafana.com/about/careers/open-positions/?pg=how-we-fixed-a-double-counting-prometheus-bug-while-working-on-a-grafana-cloud-project&plcmt=in-text)！

---

## 总结

- **症状与根因的距离**：表面是「`sum_over_time` 多算了一个样本」，根因是迭代器两份状态没同步。看到聚合结果系统性偏大且偏差恰好等于某个样本值时，优先怀疑区间边界上的样本被读了两次。
- **触发条件很窄**：必须是内存中查询（`memSafeIterator`）、必须用 `Seek()` 跳到窗口起点、并且跳转后命中那四个样本的缓冲区。范围查询 + 较大步长正好凑齐这三条。
- **适用边界**：修复对用户透明，不需要改查询；但如果你在 Grafana Cloud 或自建 Prometheus 上遇到类似的区间聚合偏大，先确认版本是否包含 PR #8748，再怀疑自己的 PromQL。
- **容易踩的坑**：Go 嵌入字段让缺失的方法被「静默代理」，编译器和静态检查都拦不住；给共享状态的类型补方法时，要检查所有会改变状态的方法是否都实现了。
- **测试策略上的结论**：断言「生成的查询字符串正确」只能验证一半，把查询真的丢进引擎执行才能验证语义——这次抓到的正是语义层的上游 bug。

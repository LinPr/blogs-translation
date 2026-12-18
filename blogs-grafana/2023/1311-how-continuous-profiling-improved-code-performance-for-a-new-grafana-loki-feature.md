# 持续性能剖析如何改善 Grafana Loki 新功能的代码性能

> 原文标题：How continuous profiling improved code performance for a new Grafana Loki feature
> 原文链接：https://grafana.com/blog/how-continuous-profiling-improved-code-performance-for-a-new-grafana-loki-feature/
> 发布日期：2023-10-04

---


## 核心要点

- 更进一步，因为这个小小的改动，应用运行速度提升了约 30%，单次运行时长从 3 小时降到 2 小时
- 整个练习最后花不到 10 分钟就完成了
- %3Aquality(90)%2F&w=3840&q=75)
- 由于这部分输出相对静态，只要做个小调整：把 fmt.Sprintf 调用移到循环外执行一次，就能避免重复调用
- 在整个软件开发过程中，工程师可以用许多方法和工具确保代码高效

## 导读

在整个软件开发过程中，工程师可以用许多方法和工具确保代码高效。以 Go 为例，它内置了基准测试与 CPU/内存性能剖析等工具，用来检查代码运行得有多高效。工程师也可以跑单元测试来验证代码质量。（全文分 1 个小节展开。）

---

尽管手头有所有这些工具，有时问题要到你处理超大数据集时才会浮现 —— 而那些环境恰恰很难调试。

在为 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)（开源多租户日志聚合系统）的一个新功能写代码时，我发现自己一直在问：为什么处理已有日志数据要花这么久？我此前从未用过 [Grafana Cloud Profiles](https://grafana.com/products/cloud/profiles-for-continuous-profiling/?pg=blog&plcmt=body-txt)（我们由 [Grafana Pyroscope](https://grafana.com/oss/pyroscope/?pg=blog&plcmt=body-txt) 驱动的托管式持续性能剖析工具），也没用过任何持续性能剖析工具。所以我想要不正好趁此机会试一试，看看能否为我关于代码性能的疑问找到有价值的答案。

下面我们简要走过一遍：我如何用持续性能剖析更高效地构建和测试 Loki 代码库的新功能。

## 用持续性能剖析改善 Loki 代码性能

首先，我在 Cloud Profiles 中调出了正在运行的代码的 CPU profile。做法很简单：选择正确的 namespace 与 service、`process_cpu` CPU profile，以及你想分析的时间范围。

然后我很快（也很轻松地！）在 Grafana 中得到了下面这张[火焰图](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/flame-graph/?pg=blog&plcmt=body-txt)与表格：

%3Aquality(90)%2F&w=3840&q=75)

快速扫一眼火焰图就能看到，几乎三分之一的处理时间花在 `fmt.Sprintf` 调用上 —— 这很出人意料。查看相应代码后，我注意到这些 `fmt.Sprintf` 调用本质上是在循环里被反复调用的。由于这部分输出相对静态，只要做个小调整：把 `fmt.Sprintf` 调用移到循环外执行一次，就能避免重复调用。

再做一次分析，我得到了下面的 profile：

%3Aquality(90)%2F&w=3840&q=75)

仅仅做了上面提到的那个小调整，`fmt.Sprintf` 调用对应用性能的影响就基本上消失了。更进一步，因为这个小小的改动，**应用运行速度提升了约 30%，单次运行时长从 3 小时降到 2 小时。**

整个练习最后花不到 10 分钟就完成了。尽管我对 [Grafana Cloud Profiles](https://grafana.com/blog/2023/08/09/grafana-cloud-profiles-for-continuous-profiling/?pg=how-continuous-profiling-improved-code-performance-for-a-new-grafana-loki-feature&plcmt=in-text) 缺乏经验，它依然直观易用，而结果本身也说明了问题。

我期待继续把 Cloud Profiles 纳入日常工具集，来持续打磨这个新的 Loki 功能以及未来的功能。

下图示意这次优化的前后对比：

```
   优化前                                优化后
   ┌────────────────────────────┐        ┌────────────────────────────┐
   │ loop {                     │        │ pre := fmt.Sprintf(...)    │
   │   s := fmt.Sprintf(...)    │        │ loop {                     │
   │   ...                      │        │   s := pre                 │
   │ }                          │        │   ...                      │
   └────────────────────────────┘        │ }                          │
                                         └────────────────────────────┘
   CPU 时间：fmt.Sprintf ≈ 33%            该热点基本消失
   单次运行：3 小时                       单次运行：2 小时（-30%）
```

火焰图的价值就在于此：它直接把「哪一段代码占了多少 CPU」摆在你面前，不需要靠猜。

> 💡 **译注**：持续性能剖析（continuous profiling）与传统按需 profiling 的差别在于「一直开着、低开销采样」。它把 profile 本身也当作一种可长期存储、可按标签（service、pod、版本）检索的遥测信号，因此能回答「这个版本相比上个版本，哪个函数变慢了」这类跨时间的问题 —— 这正是本文能回溯对比前后两次 profile 的前提。

*上手持续性能剖析最省事的方式是 Grafana Cloud Profiles，它由 Pyroscope 驱动。[今天就注册](https://grafana.com/pricing/?pg=blog&plcmt=body-txt)我们慷慨的永久免费套餐，包含 50GB logs、50GB traces、10k metrics 与 50GB profiles！*

---

## 总结

**关键结论**

- 更进一步，因为这个小小的改动，应用运行速度提升了约 30%，单次运行时长从 3 小时降到 2 小时
- 整个练习最后花不到 10 分钟就完成了
- %3Aquality(90)%2F&w=3840&q=75)

**行文脉络**

- 用持续性能剖析改善 Loki 代码性能

*（本段由正文结构与核心要点自动整理。）*

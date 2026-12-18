# 用 Pyroscope 与 Alloy 发现性能瓶颈：以 TON 区块链为例

> 原文标题：Finding performance bottlenecks with Pyroscope and Alloy: An example using TON blockchain
> 原文链接：https://grafana.com/blog/finding-performance-bottlenecks-with-pyroscope-and-alloy-an-example-using-ton-blockchain/
> 发布日期：2026-03-26

---


## 核心要点

- 这些优化单次改动带来的提升从 1.5% 到 20% 不等，说明性能收益往往来自于理解你的数据结构并为任务选择正确的工具
- 该系统使用 PROFILER(name) 宏，为每条记录创建静态 ID 以实现 O(1) 的记录查找，并通过 RAII 析构函数自动测量执行时间
- 该 profiler 在 x86_64 上使用快速的基于汇编的堆栈回溯，并以标准 backtrace 函数作为回退
- 而借助 Alloy 这类工具做 eBPF 为基础的 profiling 提供了一个有吸引力的替代方案——无需自定义插桩或修改代码，就能获得全面的系统级 profiling
- 这说明 C++ 生态缺少开箱即用、经得起检验的 profiler，迫使开发者在需要更深洞察时自行实现插桩

## 导读

这些优化单次改动带来的提升从 1.5% 到 20% 不等，说明性能收益往往来自于理解你的数据结构并为任务选择正确的工具；该系统使用 PROFILER(name) 宏，为每条记录创建静态 ID 以实现 O(1) 的记录查找，并通过 RAII 析构函数自动测量执行时间；该 profiler 在 x86_64 上使用快速的基于汇编的堆栈回溯，并以标准 backtrace 函数作为回退。全文分 2 个小节展开。

---

## 自定义 profiler

有意思的是，参赛者的提交以及 TON 代码库本身都包含了自建的 profiling 方案。这说明 C++ 生态缺少开箱即用、经得起检验的 profiler，迫使开发者在需要更深洞察时自行实现插桩。

### Tracing profiler

有一位参赛者用 RAII 风格的计时块实现了一个手动插桩的 tracing profiler。该系统使用 `PROFILER(name)` 宏，为每条记录创建静态 ID 以实现 O(1) 的记录查找，并通过 RAII 析构函数自动测量执行时间。虽然轻量且精确，但它需要在每个关注点手动插入代码插桩。

该 profiler 按调用点（call site）聚合计时数据，并给出排序输出，把最昂贵的操作排在前面。这种方式对所测内容提供了细粒度控制，但代价是手动插桩的开销与潜在的代码杂乱。

### 内存 profiler

TON 的 monorepo 包含一个精巧的内存分配 profiler（`memprof`），它拦截所有 malloc/free 调用以及 C++ 的 new/delete 操作符。它捕获每次分配的完整堆栈，按调用点聚合，并维护一张唯一分配模式的哈希表。

该 profiler 在 x86_64 上使用快速的基于汇编的堆栈回溯，并以标准 backtrace 函数作为回退。它可以跟踪内存使用模式、识别泄漏、提供详细的分配统计——这些对优化内存密集的区块链验证至关重要。

这些自定义 profiling 实现凸显了 C++ 优化工作中一个共同的挑战：缺少标准化、生产可用的 profiling 工具，迫使开发者重新发明轮子。而借助 Alloy 这类工具做 eBPF 为基础的 profiling 提供了一个有吸引力的替代方案——无需自定义插桩或修改代码，就能获得全面的系统级 profiling。

## 结语

你可以在竞赛[页面](https://contest.com/ton-block-validation)了解更多关于各个实现的信息；获奖者也以匿名形式列在该页面。

回顾这次竞赛，Pyroscope 中的火焰图可视化让定位热点变得容易，例如 `DataCell::create` 占用了 14% 的执行时间；而火焰图 diff 清晰地展示了每次优化尝试的影响。

特别引人注目的是，参赛者们通过相对简单的改动就获得了显著加速：更换加密库、把有序集合换成哈希表、优化算法模式。这些优化单次改动带来的提升从 1.5% 到 20% 不等，说明性能收益往往来自于理解你的数据结构并为任务选择正确的工具。

对我来说最大的心得是：像 Pyroscope 与 Alloy 这样的现代 profiling 工具正在让性能优化变得更容易上手、更数据驱动。无论你是在优化区块链验证器还是任何其它性能关键的应用，持续 profiling 都应该从第一天起就在你的优化工具箱里。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=ai-observability-mcp-servers&plcmt=footer-cta)** 是上手 metrics、logs、traces、dashboard 等能力最简单的方式。我们提供慷慨的永久免费套餐以及适配各种场景的付费方案。* *[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=ai-observability-mcp-servers&plcmt=footer-cta)*

下图对比竞赛中出现的三条 profiling 路径：

```
  ① 手动 tracing profiler
     ┌────────────────────────────────────┐
     │ PROFILER(name) 宏 + RAII 计时块    │
     │ 静态 ID → O(1) 记录查找            │
     │ 优点：精确、可控                   │
     │ 代价：每个关注点都要手动插桩       │
     └────────────────────────────────────┘
  ② 内存 profiler（TON monorepo 自带 memprof）
     ┌────────────────────────────────────┐
     │ 拦截 malloc/free 与 new/delete     │
     │ 每次分配抓完整堆栈 → 按调用点聚合  │
     │ x86_64 汇编级堆栈回溯              │
     │ 用途：泄漏定位、分配统计           │
     └────────────────────────────────────┘
  ③ eBPF profiling（Alloy + Pyroscope）
     ┌────────────────────────────────────┐
     │ 系统级采集，无需改代码/重新编译    │
     │ 火焰图定位热点 + 火焰图 diff 验证  │
     │ 例：DataCell::create 占 14% 时间   │
     └────────────────────────────────────┘
```

> 💡 **译注**：这篇最有信息量的部分是"参赛者自己写 profiler"这个现象。它反映的不只是 C++ 工具链的缺口，更是一个通用判断：**当生态里没有标准 profiler 时，每个团队都会付出一次重复的造轮成本，而且质量参差**——手动插桩的 profiler 精确但侵入性强、容易与业务代码纠缠；`memprof` 这种拦截分配器的方案能看内存却看不到 CPU。eBPF 的价值正在于把这条路绕开：不插桩、不重编译、系统级覆盖，代价是对运行时符号化有依赖（例如 Go 需要 `gopclntab`，C++ 需要 debug 信息才能还原函数名）。另外值得记住的是那组优化数字——单次改动 1.5% 到 20%。持续 profiling 的意义不是找一次大突破，而是让这类小改进可以被度量、被验证（火焰图 diff 就是验证手段），累积起来才有可观收益。

---

## 总结

**关键结论**

- 这些优化单次改动带来的提升从 1.5% 到 20% 不等，说明性能收益往往来自于理解你的数据结构并为任务选择正确的工具
- 该系统使用 PROFILER(name) 宏，为每条记录创建静态 ID 以实现 O(1) 的记录查找，并通过 RAII 析构函数自动测量执行时间
- 该 profiler 在 x86_64 上使用快速的基于汇编的堆栈回溯，并以标准 backtrace 函数作为回退

**行文脉络**

- 自定义 profiler
- 结语

*（本段由正文结构与核心要点自动整理。）*

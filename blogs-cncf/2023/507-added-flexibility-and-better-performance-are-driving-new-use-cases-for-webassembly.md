# 更强的灵活性与更好的性能，正在催生 WebAssembly 的新用例

> 原文标题：Added flexibility and better performance are driving new use cases for WebAssembly
> 原文链接：https://www.cncf.io/blog/2023/09/06/added-flexibility-and-better-performance-are-driving-new-use-cases-for-webassembly/
> 发布日期：2023-09-06

---

## 核心要点

- CNCF 委托 SlashData 撰写的《State of WebAssembly 2023》显示，58% 的 Wasm 用户仍把它用于 Web 应用，但数据可视化（35%）、IoT（32%）、AI（30%）、后端服务（27%）、边缘计算（25%）已在快速起量。
- 最吸引开发者的三个好处是更快的加载时间（23%）、探索新用例与新技术的空间（22%）、跨项目复用代码（20%）。
- 37% 的受访者在把既有应用迁移到 Wasm 中的新语言后，观察到 21%–50% 的性能提升，这是报告里最集中的性能区间。
- 主要痛点集中在调试与排障困难（19%），以及不同 runtime 之间性能不一致、开发体验不统一（各 15%）；另有 17% 表示没有遇到任何挑战。
- 与 2022 年 Wasm 微调查相比，热门领域排序发生变化：那次 serverless 以 63% 居首、边缘技术 54%、Web 应用 52%，说明榜单本身随样本与选项口径波动。
- 同期发布的 Wasm landscape 收录 11 个类别、120 个项目或产品，代表 594 亿美元的总经济价值。

## 导读

这份数据来自 CNCF 委托 SlashData 做的《State of WebAssembly 2023》，样本是 255 位 Wasm 使用者，采集窗口为 6 月 21 日至 8 月 4 日。它回答的问题很具体：Wasm 现在到底被用来干什么，开发者图它什么，又被什么卡住。结论是「主战场仍是 Web，但增量明显在边缘与服务端」，而性能收益的分布比预期更集中——超过三分之一的迁移者拿到 21%–50% 的提升。文章同时给出两份趋势的对照（2022 微调查 vs 2023 报告），读的时候注意两者的选项不同，不能直接相减。文末是 WasmCon 2023 的参会信息。

---

WebAssembly（Wasm）目前仍主要用于开发 Web 应用，但根据 CNCF 委托 SlashData 撰写的 [State of WebAssembly 2023](https://www.cncf.io/reports/the-state-of-webassembly-2023/) 报告，它的用途正在远远超出作为开放 Web 平台一部分的原始场景。约 58% 的 Wasm 用户表示他们用这项技术做 Web 应用，但其他增长中的领域包括数据可视化（35%）、物联网（32%）、人工智能（30%）、后端服务（不含 serverless）（27%）与边缘计算（25%）。

这些新用例表明 Wasm 正在远离前端 Web 开发。看看今天新发布的 [Wasm landscape](https://landscape.cncf.io/wasm)，就能看到这项技术已经被用于云原生应用框架、编排工具与 runtime，出现在 containerd、CRI-O、Kubernetes、wasmcloud、WasmEdge 等项目里。关于这个 landscape 的更多细节——它包含 11 个类别、120 个项目或产品，代表 594 亿美元的总经济价值——可以看[这篇详细博客](https://www.cncf.io/blog/2023/09/06/introducing-the-wasm-landscape/)。

这些发现与我们最近的 [Wasm 微调查](https://www.cncf.io/blog/2022/10/24/cncf-wasm-microsurvey-a-transformative-technology-yes-but-time-to-get-serious/)结果相似，不过那次 serverless 以 63% 领跑，其后是边缘技术（54%）与 Web 应用（52%）。

据 SlashData 的数据，最吸引开发者使用 Wasm 的好处是更快的加载时间（23%）、探索新用例与新技术的空间（22%），以及在项目之间共享代码（20%）。

> 💡 **译注**：这里两个榜单的差异值得留意。2022 微调查里 serverless 是 63% 的第一名，2023 报告里后端服务（不含 serverless）只有 27%，且 serverless 已经不在前列。这不一定是 Wasm 在服务端的退潮——更可能是两次调查的选项设置与样本构成不同（一次侧重「你打算用在哪」，一次侧重「你现在用在哪」）。做技术选型时，看趋势方向比看具体百分比更靠谱。

Wasm 用户还报告了显著的性能提升。在 Wasm 项目中把既有应用迁移到新语言时，37% 的受访者观察到 21% 到 50% 之间的性能提升。

性能改善与我们那次 Wasm 微调查的结论一致：那次调查中最大的性能跃升是 50% 的提升，由五分之一的参与者经历；而最大的单一群体（37%）表示相对既有性能获得了 10% 的提升。

但和任何技术一样，Wasm 也并非没有挑战。在 SlashData 的报告中，Wasm 用户面临的首要挑战是调试与排障困难（19%），以及不同 runtime 之间性能不一致、开发体验不统一（两者均为 15%）。同时，17% 的受访者没有遇到任何挑战。

本次调查覆盖了 255 位使用 WebAssembly 的受访者，执行时间为 6 月 21 日至 8 月 4 日。

想看更多数据、了解迁移到 Wasm 带来的性能提升、Wasm 应用使用哪些语言，以及开发者计划如何使用 WebAssembly System Interface（WASI），请阅读[完整报告](https://www.cncf.io/reports/the-state-of-webassembly-2023/)。

Wasm 社区本周（9 月 6 日至 7 日）正在华盛顿州 Bellevue 参加 [WasmCon 2023](https://events.linuxfoundation.org/wasmcon/)。查看[日程](https://events.linuxfoundation.org/wasmcon/program/schedule/)并[线上参会](https://events.linuxfoundation.org/wasmcon/attend/virtual-attendance/)！

---

## 总结

- **Wasm 的重心没有转移，但增量在转移**：Web 仍是 58% 的主用途，真正的变化是数据可视化、IoT、AI、后端与边缘这几个方向的叠加增长。
- **开发者图的是三件事**：更快加载（23%）、探索空间（22%）、代码复用（20%）。这三项都不依赖具体语言生态，说明 Wasm 的价值主张仍是「可移植的执行载体」。
- **性能收益的分布很集中**：37% 的迁移者拿到 21%–50% 提升，这比「平均提升多少」更有参考价值——它说明收益取决于迁移前后的语言与 runtime 组合，而不是 Wasm 本身的固定加成。
- **瓶颈在工具链而非运行时**：调试排障（19%）与 runtime 间体验不一致（15%）合计超过三分之一，这是 Wasm 走向生产的主要摩擦点。
- **对照两份调查要谨慎**：2022 微调查与 2023 报告的选项口径不同，百分比不可直接比较，只能看排序方向。

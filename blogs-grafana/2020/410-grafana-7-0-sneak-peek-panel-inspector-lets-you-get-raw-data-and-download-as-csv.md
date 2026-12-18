# Grafana 7.0 抢先看：Panel inspector 让你查看原始数据并导出 CSV

> 原文标题：Grafana 7.0 sneak peek: Panel inspector lets you get raw data and download as CSV
> 原文链接：https://grafana.com/blog/grafana-7-0-sneak-peek-panel-inspector-lets-you-get-raw-data-and-download-as-csv/
> 发布日期：2020-05-12

---

## 核心要点

- Grafana 7.0 给**每一个** panel 都加上 panel inspector，包括内置 panel 和外部社区的第三方插件 panel。
- inspector 里能看表格形式的原始数据、套用若干预置的数据变换（transformation）、并导出 CSV。
- 「Download as CSV」原先只是 Graph 和 Table 两种 panel 各自的定制功能，7.0 借助统一数据模型与统一数据处理，才把它做成所有 panel 的通用能力。
- 该功能随 7.0 beta 一起可用，7.0.0-beta1 已开放下载。

## 导读

这篇是 Grafana 7.0 功能预览里最短的一篇，只讲一件事：panel inspector。它回答的问题是「我在 panel 上看到一条奇怪的曲线，怎么知道它背后到底是哪些数据」。结论是 7.0 之后不必再猜——任何 panel 都能打开 inspector，看到喂给它的原始数据表，还能就地做几种预置变换、导成 CSV 拿去别处分析。读完你会明白为什么这个看似不起眼的功能，实际依赖的是 7.0 的统一数据模型改造，而不是一个独立的小工具。

---

Grafana v7.0 马上就要来了！这里是它的又一个功能预览：panel inspector。

panel inspector 是一个**每个** panel 都会支持的功能，既包括内置 panel，也包括外部社区的第三方插件 panel。在这个新的 panel inspector 里，你可以用表格形式查看原始数据、套用一些预定义的变换（transformation），并导出为 CSV。

> 💡 **译注**：面板检查器（panel inspector）真正的意义不在「多了一个调试面板」，而在于它把 Grafana 的数据处理链路掰开给人看。在 7.0 之前，数据从数据源查询出来到最终画成线，中间的字段重命名、单位换算、join、reduce 都发生在 panel 内部，用户只能看到结果；某个 panel 画错了，最常见的原因是某一步 transformation 的顺序或作用对象不对，但你无从验证。inspector 暴露的是「变换之后、渲染之前」的那张数据表，相当于给整条 pipeline 加了一个断点。这也是为什么它能对所有 panel 生效——统一数据模型让「数据帧」在进入任何 panel 之前都是同一种结构。

「Download as CSV」以前只作为 Graph panel 和 Table panel 的定制功能存在。但有了 7.0 的统一数据模型与统一数据处理，我们现在可以为所有 panel 提供这个能力。

看看我们其他 7.0 预览文章：

- [自动网格布局](https://grafana.com/blog/2020/04/23/grafana-v7.0-is-coming-soon-check-out-this-sneak-peek-of-the-auto-grid-layout/?pg=grafana-7-0-sneak-peek-panel-inspector-lets-you-get-raw-data-and-download-as-csv&plcmt=in-text)
- [新的 table panel](https://grafana.com/blog/2020/04/28/grafana-7.0-sneak-peek-new-table-panel-for-dashboards/?pg=grafana-7-0-sneak-peek-panel-inspector-lets-you-get-raw-data-and-download-as-csv&plcmt=in-text)
- [Explore 中的 query history](https://grafana.com/blog/2020/04/30/grafana-7.0-sneak-peek-query-history-in-explore/?pg=grafana-7-0-sneak-peek-panel-inspector-lets-you-get-raw-data-and-download-as-csv&plcmt=in-text)

7.0 beta 现已可用！[点此下载](https://grafana.com/grafana/download/7.0.0-beta1?pg=grafana-7-0-sneak-peek-panel-inspector-lets-you-get-raw-data-and-download-as-csv&plcmt=in-text)。

随着 7.0 在 GrafanaCONline 期间正式发布，我们会公布更多消息。想收到更新以及如何收看 GrafanaCONline 直播演讲的信息，请[在此报名](https://grafana.com/about/events/grafanacon/2020/?isource=blog&pg=grafana-7-0-sneak-peek-panel-inspector-lets-you-get-raw-data-and-download-as-csv&plcmt=in-text)。

---

## 总结

- **inspector 的价值是「可验证」而非「可调试」**：它给的是渲染前的数据表，让你能确认某个 panel 画错是查询的问题还是变换的问题，而不是靠猜。
- **覆盖范围是它最大的差异点**：说「每个 panel 都支持」意味着第三方 panel 插件不需要额外适配就能获得 CSV 导出，这对社区插件作者是实质减负。
- **CSV 导出能力来自架构统一**：先把数据模型统一、再把数据处理统一，通用功能才可能落在所有 panel 上；这是一个典型的「先重构再要功能」的案例。
- **注意发布时间点**：本文描述的是 7.0.0-beta1 的行为，正式版细节可能有调整，具体入口和字段以正式文档为准。

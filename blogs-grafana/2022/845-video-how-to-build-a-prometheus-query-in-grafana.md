# 视频：如何在 Grafana 中构建一条 Prometheus 查询

> 原文标题：Video: How to build a Prometheus query in Grafana
> 原文链接：https://grafana.com/blog/video-how-to-build-a-prometheus-query-in-grafana/
> 发布日期：2022-01-28

---

## 核心要点

- 数据源配好之后，下一步是查询：这篇配套一支一分钟视频，演示在 **Grafana 8.3** 的 Explore 模式里构建 PromQL 查询。
- 熟悉 PromQL 的人可以直接在输入框写语句；不熟悉的人可以先用 **metrics browser** 浏览 Prometheus 里所有可用指标。
- metrics browser 的价值是把「指标名」和「要过滤的 label」变成点选，再由 Grafana 生成对应的查询语句。
- 视频演示的是 Grafana 8.3，配套文档指向 Prometheus 数据源的 metrics browser 与其他能力说明。
- Grafana Cloud 永久免费额度此时包含 10K 条 metric series、50GB 日志与 50GB trace。

## 导读

这是上一篇「配置 Prometheus 数据源」的续集：连接打通之后，问题变成「我该查什么、怎么写」。文章给两条路径——熟手直接敲 PromQL，新手用 metrics browser 先把指标和 label 找出来再拼查询。读完你会知道 Explore 里这条从「不知道有什么指标」到「跑出图表」的路径长什么样，以及什么时候值得借助浏览器而不是凭记忆写语句。

---

一旦你在 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 里[配置好 Prometheus 数据源](https://grafana.com/blog/2022/01/26/video-how-to-set-up-a-prometheus-data-source-in-grafana/?pg=video-how-to-build-a-prometheus-query-in-grafana&plcmt=in-text)，就该让它们干活了。

在下面这支一分钟的教程视频里，我们会演示如何在 [Grafana 8.3](https://grafana.com/blog/2021/12/01/grafana-8.3-released-recorded-queries-panel-suggestions-new-panels-added-security-and-more/?pg=video-how-to-build-a-prometheus-query-in-grafana&plcmt=in-text) 中，用 Grafana 易用的 [Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 模式构建一条查询。

> 🎬 视频：[How to build a Prometheus query in Grafana](https://www.youtube.com/watch?v=5VrjOzIOJPw)（Grafana 官方 YouTube 频道）

[Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 使用的查询语言叫 PromQL。如果你已经熟悉 PromQL，直接在文本框里输入查询并运行即可。如果你是 PromQL 新手，或者需要复习一下，我们写过一篇 [PromQL 介绍](https://grafana.com/blog/2020/02/04/introduction-to-promql-the-prometheus-query-language/?pg=video-how-to-build-a-prometheus-query-in-grafana&plcmt=in-text)，以及一份 [PromQL 基础与最佳实践](https://grafana.com/blog/2021/01/29/basics-and-best-practices-for-getting-started-with-promql/?pg=video-how-to-build-a-prometheus-query-in-grafana&plcmt=in-text) 指南。

如果你还不太确定要找什么、从哪里开始，Grafana 里的 metrics browser 可以帮上忙。这支视频会带你走一遍：如何用 metrics browser 发现 Prometheus 中所有可用的指标，并用你想要的指标和想要过滤的 label 构建出一条查询。

![Explore 里的查询构建路径：metrics browser 负责「有什么可选」，选择结果被翻译成 PromQL，最后在 Explore 执行并出图。](/images/posts/grafana/845-video-how-to-build-a-prometheus-query-in-grafana/01-query-builder.svg)

> 💡 **译注**：为什么新手值得用 metrics browser 而不是直接抄一条 PromQL？聚合查询的正确性依赖两件事：选对指标名，以及选对用来收窄维度的 label。凭记忆写语句时，最常见的错误是 label 名拼错或漏了某个维度，查询照样返回结果（甚至看起来很正常），只是数值口径错了——这种错误不会被报错提示，只会让你在排障时得出错误结论。metrics browser 从 Prometheus 的元数据里读出真实存在的指标与 label，等于把「名字写对」这件事交给系统保证。

想进一步了解 metrics browser 以及 Grafana 中 Prometheus 数据源的其他能力，请查看我们的[文档](https://grafana.com/docs/grafana/latest/datasources/prometheus/?pg=blog&plcmt=body-txt)。

*上手 Grafana 与 Prometheus 最省事的方式是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)。我们的永久免费额度现在包含 10K 条 metric series、50GB 日志与 50GB trace。今天就[免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)吧！*

## 总结

- **两条路径**：熟悉 PromQL 就直接写；不熟悉就用 metrics browser 先发现指标与 label，再让 Grafana 生成语句。
- **Explore 是入口**：查询先在 Explore 里调试，确认数值正确后再固化到 Dashboard，避免把错误的查询直接搬上看板。
- **metrics browser 的真正作用**：它不只是「方便」，而是用 Prometheus 的元数据保证指标名与 label 名拼写正确，从而避免那种不报错却口径错误的查询。
- **版本语境**：视频演示基于 Grafana 8.3，后续版本界面有变化，但「数据源 → Explore → PromQL」这条路径不变。
- 一句话：查询写得对不对，先看指标与 label 选得对不对，再谈函数与聚合。

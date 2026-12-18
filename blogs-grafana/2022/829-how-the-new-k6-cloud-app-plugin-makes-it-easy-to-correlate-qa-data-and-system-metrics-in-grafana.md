# 新的 k6 Cloud 应用插件，如何让 QA 数据与系统指标在 Grafana 里轻松对齐

> 原文标题：How the new k6 Cloud app plugin makes it easy to correlate QA data and system metrics in Grafana
> 原文链接：https://grafana.com/blog/how-the-new-k6-cloud-app-plugin-makes-it-easy-to-correlate-qa-data-and-system-metrics-in-grafana/
> 发布日期：2022-01-06

---

## 核心要点

- 性能测试的常见痛点是测试结果与实际应用指标对不上；把 QA、基础设施、应用三类指标放进同一个视图，才能判断「压测时系统到底哪里先撑不住」。
- k6 Cloud 的 Grafana 数据源插件早在 2021 年 7 月发布，而新的 k6 Cloud 应用（application）插件（beta）在此之上补了三件事：在 Grafana 里管理与可视化云上测试、把 k6 可视化加进已有看板、把测试指标与其他系统指标关联定位根因。
- 安装只需在 Grafana Cloud 里点一次「Install plugin」，本地实例则走 grafana-cli；配置时填入 k6 Cloud 的 API token 并用「Save & test」验证连通性。
- 应用能直接在 Grafana 里重跑云上测试，并在测试结果页每个图表旁提供「Copy to clipboard」，把同一条时间序列面板原样粘贴进任意看板——这是做指标关联的关键动作。
- 该应用当时仍是 beta，功能少于 k6 Cloud 网页端，可通过「Open in k6 Cloud」跳回原页面继续分析。

## 导读

压测报告和线上指标长期是两套东西：测试结果留在压测平台，CPU、内存、错误率在监控系统里，中间靠人脑对齐时间窗口。这篇文章讲的是 Grafana 与 k6 合并之后补上的那块拼图——k6 Cloud 应用插件如何把测试结果搬进 Grafana，并且用「复制面板」这个朴素动作让两类指标落在同一张时间轴上。读完你能拿到完整的安装与配置步骤，也能看清 beta 阶段的边界在哪。

---

> **更新**：k6 Cloud 数据源插件已弃用。请改用 [Grafana Cloud k6](https://grafana.com/blog/2023/03/21/grafana-cloud-k6-performance-testing-announcement/?pg=how-the-new-k6-cloud-app-plugin-makes-it-easy-to-correlate-qa-data-and-system-metrics-in-grafana&plcmt=in-text)，这是我们完全托管的性能测试方案，现已面向所有 Grafana Cloud 客户正式可用。更多产品信息可以查阅[文档](https://grafana.com/docs/grafana-cloud/k6?pg=how-the-new-k6-cloud-app-plugin-makes-it-easy-to-correlate-qa-data-and-system-metrics-in-grafana&plcmt=in-text)与[网站](https://grafana.com/products/cloud/k6/?pg=how-the-new-k6-cloud-app-plugin-makes-it-easy-to-correlate-qa-data-and-system-metrics-in-grafana&plcmt=in-text)。

做性能测试时，一个常见难题是：很难把应用的指标与测试结果对应起来。把 QA 指标、基础设施指标和应用指标放在一起，工程团队才能更好地理解系统在测试期间的行为，从而发现并预防应用里的潜在问题。

于是在去年，[k6 压测工具](https://k6.io/)背后的团队开始着手做一件事：在 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=in-text) 里查看云上测试结果。我们在 7 月发布了面向 Grafana 的 [k6 Cloud 数据源插件](https://grafana.com/grafana/plugins/grafana-k6cloud-datasource/?pg=how-the-new-k6-cloud-app-plugin-makes-it-easy-to-correlate-qa-data-and-system-metrics-in-grafana&plcmt=in-text)。

差不多同一时间，[Grafana Labs 收购了 k6](https://grafana.com/about/press/2021/06/17/grafana-labs-brings-modern-open-source-load-testing-to-observability-with-acquisition-of-k6/?pg=how-the-new-k6-cloud-app-plugin-makes-it-easy-to-correlate-qa-data-and-system-metrics-in-grafana&plcmt=in-text)（你好，Grafana k6！）。过去几个月里，k6 与 Grafana 两个团队一起，在既有能力上做增强，并为产品之间更深入的集成打地基。

新的 [k6 Cloud 应用插件](https://grafana.com/grafana/plugins/grafana-k6-app/?pg=how-the-new-k6-cloud-app-plugin-makes-it-easy-to-correlate-qa-data-and-system-metrics-in-grafana&plcmt=in-text)（目前为 beta）现在可以让你：

- 管理并可视化云上测试，让测试在 Grafana 里触手可及
- 把 k6 的可视化加进你已有的 Grafana 看板
- 把测试指标与其他系统指标关联起来，定位根因

![关联的机制：k6 Cloud 应用插件用 API token 从 k6 Cloud 拉取测试结果面板，再把这些面板原样粘进 Grafana 看板，与同时间窗口内的 CPU、内存、错误率指标落在同一根时间轴上。](/images/posts/grafana/829-how-the-new-k6-cloud-app-plugin-makes-it-easy-to-correlate-qa-data-and-system-metrics-in-grafana/01-correlation-flow.svg)

## 安装 k6 Cloud 应用

在 Grafana Cloud 上安装，只需在 [k6 Cloud 应用的安装页面](https://grafana.com/grafana/plugins/grafana-k6-app/?tab=installation&pg=how-the-new-k6-cloud-app-plugin-makes-it-easy-to-correlate-qa-data-and-system-metrics-in-grafana&plcmt=in-text)点击「Install plugin」按钮，插件就会自动加到你的 Grafana 实例里。本地部署的 Grafana 实例，按 [grafana-cli 的说明](https://grafana.com/grafana/plugins/grafana-k6-app/?tab=installation&pg=how-the-new-k6-cloud-app-plugin-makes-it-easy-to-correlate-qa-data-and-system-metrics-in-grafana&plcmt=in-text)操作即可。

安装完成后，登录 Grafana 实例，确认侧边栏菜单里出现了 k6 图标。

接下来要配置 k6 Cloud 应用的数据源，应用才能用。已安装的数据源可以在侧边栏菜单的配置区找到：先选「Data sources」，再选中 k6 Cloud 应用数据源，就会进入配置页面。

k6 Cloud 应用需要你的 API token 才能连上 k6 Cloud 账户。去 [k6 Cloud 的 API token 页面](https://app.k6.io/account/api-token)复制你的 token，粘贴到「API Token」字段，再点「Save & test」，检查 token 是否有效、与 k6 Cloud 的连接是否正常。

## 在多个项目之间浏览云上测试

新的 k6 Cloud for Grafana 应用和 k6 Cloud 网页端一样，会提供一个包含某个项目下所有测试的看板。k6 Cloud 用户对这个视图会很熟悉。在这里，你可以选中任意项目，跳转到任意测试或测试运行。

## 重跑云上测试

k6 Cloud for Grafana 应用不只是又一个可视化界面，它还提供与测试交互的额外能力。首先，这个新应用支持启动一个已有的云上测试：点 `Run test` 按钮，测试就开始在 k6 Cloud 上运行，你可以立刻在 Grafana 里看到这次运行。

## 更强的 k6 结果可视化

k6 结果视图与 k6 Cloud 上的对应视图是一致的。在这个初版里，你能看到关键性能测试指标的概览，以及最相关的几份 k6 报告的结果，例如 [HTTP 请求](https://k6.io/docs/using-k6/http-requests/)、[thresholds](https://k6.io/docs/using-k6/thresholds/) 和 [checks](https://k6.io/docs/using-k6/checks/)。

k6 Cloud for Grafana 应用仍处于 beta。目前 k6 Cloud 支持的功能比这个新应用更多。如果你想在 k6 Cloud 上查看测试结果，可以选 `Open in k6 Cloud`，快速跳到 k6 Cloud 的同一页面，从那里继续探索。

## 把测试结果与其他指标关联起来

k6 Cloud 应用让「把测试结果里的相关指标加进 Grafana 看板」变得非常简单。在测试结果视图里，每个图表旁边都有一个「Copy to clipboard」按钮，点一下就能把完全相同的时间序列面板粘贴进你的任意看板。这个能力让你把 k6 指标和应用或系统的其他指标画在一起，也就把 QA 数据带进了所有已有看板。

> 💡 **译注**：这里「复制面板」看起来只是个便利功能，实际上它绕开了整条数据通路的关键障碍。压测结果通常存放在压测平台自己的时序库里，监控数据在另一套 Prometheus 或 Mimir 里，两边的时间轴、采样步长、标签模型都不一样，想在一个面板里画两条曲线，往往要先做数据搬迁或建联合查询。而「复制面板」的做法是让被复制的面板在渲染时直接向 k6 Cloud 的 API 取数，Grafana 只负责把两类数据画在同一块画布上——所以它解决的是「同框对比」，不是「同库存储」。这也意味着它不适合做跨源的复杂运算，只能做视觉上的并置与时间对齐。

## 接下来做什么？

后面还有很多。随着我们加快把 k6 集成进 Grafana 技术栈的计划，这个新应用也会持续改进。下一步，我们会继续增强测试结果的可视化方式，借助 Grafana 的能力与灵活度，用更好、更新的方式来分析测试结果。

我们还处在旅程的开端。与 Grafana 一起，k6 能够完整地支持你和你的团队发现性能问题，让你对应用的可靠性更有把握。

你希望怎么在 Grafana 里用 k6 Cloud？和以往一样，我们非常欢迎你的反馈，它会帮助我们决定优先级。来 k6 的 [#grafana](http://k6.io/slack) Slack 频道说两句，或者[联系我们](https://k6.io/contact/)告诉我们！

## 今天就开始

这个新应用对 k6 Cloud 用户可用，在 Grafana Cloud、Grafana Enterprise 以及自托管实例里也都能用。

如果你是 k6 Cloud 用户，我们建议你开始使用并熟悉 Grafana 里的 k6 Cloud 应用，因为我们会持续对它做增强。不管你怎么给应用做插桩、把指标存在哪里，Grafana 都能帮你把所有数据可视化出来。

*如果你既没用 Grafana Cloud 也没用 k6 Cloud，两个服务都有免费套餐！现在就注册，了解更多关于* *[k6 Cloud](https://app.k6.io/account/register)* *或* *[Grafana Cloud](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)* *的信息。*

---

## 总结

- **真正要解决的是时间对齐**：压测结果与应用指标分属两套系统，关联的难点不在画图，而在让两边共享同一根时间轴与标签语义。
- **应用的定位高于数据源**：数据源插件只提供查询能力，应用还带来项目浏览、重跑测试、结果视图与面板复制，这些是「能在 Grafana 里完整干活」与「只能看图」的区别。
- **复制面板是轻量关联，不是数据合并**：它把面板搬进看板、渲染时回源取数，适合并置对比；需要跨源运算或长期留存时，仍要把 k6 指标送进同一个后端。
- **beta 边界要认账**：结果视图的功能少于 k6 Cloud 网页端，遇到缺口就用 `Open in k6 Cloud` 跳回去，别指望两边完全等价。
- **产品线已变更**：文首的更新说明指出 k6 Cloud 数据源插件已弃用，新项目应直接用 Grafana Cloud k6，本文的价值更多在于理解「测试数据如何进入可观测性视图」这一模式。

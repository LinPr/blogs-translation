# 视频回顾：如何把 Grafana Faro 与 Grafana k6 组合起来做前端可观测性

> 原文标题：Watch: How to pair Grafana Faro and Grafana k6 for frontend observability
> 原文链接：https://grafana.com/blog/watch-how-to-pair-grafana-faro-and-grafana-k6-for-frontend-observability/
> 发布日期：2023-02-11

---

## 核心要点

- Faro（2022 年 11 月公布）负责在浏览器里采集错误、日志与 web vitals，xk6-browser（2021 年 11 月发布）负责在 k6 压测中驱动真实浏览器，两者互补构成前端可观测性的采集与验证两端。
- 只用协议级压测抓不到浏览器内发生的 JavaScript 异常——这类错误用户会遇到，但后端 dashboard 全绿。
- 演示中的混合压测配置是 10 个 VU 打协议层 + 1 个 VU 驱动浏览器、并发执行，就能覆盖大约 80% 的性能问题，不需要开几百个浏览器。
- xk6-browser 当时报告的指标与 Faro 指标尚未对齐，web vitals 的支持还在 GitHub issue #693 里跟进。
- 已知短板：控制台会打印大量并非脚本错误的 verbose 日志，且 API 未 100% 完整，需要一些 workaround。

## 导读

前端可观测性长期是「后端 dashboard 全绿、用户却已经离开」的盲区，因为很多故障压根没有产生一次打到后端的请求。这篇文章是 k6 Office Hours 2023 年第一期节目的文字回顾，主持人与 Grafana Labs 解决方案工程师一起演示了 Faro 加 xk6-browser 的组合：一个负责把浏览器里的真实体验采回来，一个负责在压测里模拟真实用户。读完之后你会知道这两件工具各自解决什么、混合压测该怎么配比，以及它们当时还有哪些没对齐的地方。

---

[Grafana Faro](https://grafana.com/oss/faro/?pg=blog&plcmt=body-txt) 和 [xk6-browser](https://github.com/grafana/xk6-browser) 都是 Grafana Labs 开源生态里比较新的工具，但这两者的组合已经在前端监控与性能测试上展现出很大潜力。

Faro 于去年 11 月发布，包含一个[高度可配置的 SDK](https://github.com/grafana/faro-web-sdk)，用它给 Web 应用插桩，采集可观测性信号，进而与后端及基础设施数据做关联。2021 年 11 月发布的 [xk6-browser](https://github.com/grafana/xk6-browser) 则通过浏览器级 API 为 Grafana k6 的测试采集前端性能指标。两者合起来，提供了一条窥探前端应用整体健康状况的路径。

每周五我们都会直播 [k6 Office Hours](https://www.youtube.com/playlist?list=PLJdv3RhAQXNE1TFXn2pp9h_Ul1q_kJrEZ)，聊 k6 或者任何与 k6 集成的工具。2023 年的第一期节目，我和同为 k6 Developer Advocate 的 [Paul Balogh](https://k6.io/blog/welcome-paul-balogh/) 一起，请来了同事——Grafana Labs 的解决方案工程师 [Stefan Dunkler](https://www.linkedin.com/in/stefandunkler/)——聊用 Grafana Faro 和 xk6-browser 做前端可观测性。

这期节目通过两个组件展示了 Grafana 与 k6 的集成：

1. **xk6-browser**：我们的 k6 扩展，让你能做浏览器自动化，把一次浏览器用户会话写成脚本
2. **Faro**：采集前端应用健康相关的数据

你可以在原文页面观看这期节目的视频，也可以继续往下读，看我们对节目里几个有趣话题的回顾。

## 什么是浏览器插桩？

插桩指的是收集观测与监控系统所需的数据。浏览器插桩，就是从浏览器里运行的一切东西上采集指标、日志和链路。由于你的用户使用不同类型的浏览器和不同版本，他们也会产生一些只有在浏览器侧插桩之后才能被发现的特定指标、错误日志或链路。

就可观测性和监控而言，后端只是等式的一半；浏览器的可观测性与插桩同样重要。

## Grafana Faro 能帮上什么？

浏览器插桩至关重要，因为有些用户请求压根不会打到后端——而那里通常是你开始监控的地方。如果浏览器端的代码出了错，用户就直接离开了你的应用，而你甚至不会察觉，因为所有常规 dashboard 都是绿的。

在 Faro 之前，用 Grafana 做浏览器插桩是没有办法的。Faro 从浏览器视角引入用户监控，解决了插桩问题的一部分。它能帮你理解以下几件事：

- 单个用户到底做了什么？
- 这如何影响我应用的性能？
- 整体用户体验如何？

下图示意 Faro 的信号链路：

![Grafana Faro 的信号链路：浏览器内 SDK 采集数据后提交给 collector，collector 把日志写进 Loki、链路写进 Tempo，最终在 Grafana 中与后端数据同屏。](/images/posts/grafana/1118-watch-how-to-pair-grafana-faro-and-grafana-k6-for-frontend-observability/01-faro-path.svg)

Grafana Faro SDK 采集所需的浏览器数据，并提交给一个 collector。这个 collector 把日志存进 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)、把链路存进 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)，之后便可通过 Grafana dashboard 做可视化。

想了解更多 Faro 的内容，可以看这篇[介绍这个开源项目的博客](https://grafana.com/blog/2022/11/02/introducing-grafana-faro-oss-application-observability/?pg=watch-how-to-pair-grafana-faro-and-grafana-k6-for-frontend-observability&plcmt=in-text)。

## Grafana Faro 会采集哪些指标？

从后端视角看，[四大黄金信号](https://sre.google/sre-book/monitoring-distributed-systems/#xref_monitoring_golden_signals)通常是最该关注的指标。但前端视角下的指标不一样，因为我们还必须考虑用户体验。为此，Faro 团队集成了 [web vitals](https://web.dev/vitals/)，也就是前端指标的标准。

在视频里，Stefan 简要讨论了几个 web vitals 之间的区别，例如 Largest Contentful Paint（LCP）衡量页面中最大元素渲染完成要多久，First Input Delay（FID）衡量页面的可交互程度。

> 💡 **译注**：Web Vitals 是 Google 提出的一组用户体验量化指标，LCP/FID/CLS 是其中的核心三项（Core Web Vitals）。之所以前端不能直接套用后端的四大黄金信号，是因为「延迟」在后端指服务端处理耗时，而在浏览器里用户感知到的是渲染、可交互和布局稳定性——一次 50ms 的后端响应，如果前端 JS 主线程被阻塞 3 秒，用户体感依然是卡死。

## 使用 xk6-browser 的第一印象

当然，Stefan 在尝试 xk6-browser 之前考虑了各种因素，比如：

- 这个工具成熟度如何？
- 现在我们能跟客户聊它了吗？
- 它能为我们的客户带来什么价值？
- 它用起来容易吗？

虽然 API 还没有 100% 就绪，但它已经很有用了。不过节目里也点出了几个待改进之处：

- 控制台会打印不少 verbose 日志，而这些并不一定是你脚本里的错误。
- 由于 API 还需要补齐，你得写一些 workaround。

如果不用 xk6-browser，Stefan 就得让用户去点 Web 应用才能发现有没有错误。而如果他只用 k6 核心在协议层跑测试，就抓不到浏览器层面特有的错误。这说明只跑协议级测试是有局限的。

同样值得注意的是，xk6-browser 上报的指标目前和 Faro 的指标并不对齐，不过这属于我们后续的工作，可以关注这个 GitHub issue 来跟进 [web vitals 的实现](https://github.com/grafana/xk6-browser/issues/693)。

如果你想进一步了解如何上手 xk6-browser，可以看我们此前那篇 [xk6-browser 入门博客](https://k6.io/blog/get-started-with-xk6-browser/)。

## Demo：Grafana Faro 与 xk6-browser 如何配合

节目剩下部分围绕一个演示，展示 Faro 与 xk6-browser 如何协同工作。Stefan 用 [the Webshop](http://grafana.datahovel.com:3389/login) 应用作为被测应用。如果你想自己动手玩这个 demo 项目，可以看他的 [GitHub 项目](https://github.com/Condla/web-shop-o11y-demo)！

在演示中，Stefan 强调：如果不给浏览器插桩，有些 JavaScript 错误是抓不到的。随后他展示了 Faro 采集到的以下几类数据：

- 来自浏览器的各类错误列表，例如 JavaScript 异常
- 使用过的浏览器及其版本列表
- 出错的 URL 列表
- web vitals 指标及其各自的测量时间

接着他演示了 xk6-browser 的用法。在他的测试脚本里，用 10 个 VU 通过协议层与后端交互来做压测，另用 1 个 VU 与浏览器交互，两者并发运行。这说明你并不需要开几百个浏览器才能抓到浏览器里的异常。把单个用户层面的性能问题清掉，大约就清掉了 80% 的问题，而完全不必进入高负载区间——这是混合式性能测试的一个绝佳例子。

最后，Stefan 讲了链路（trace），这些链路由使用 k6 的协议级测试生成。一条链路是一次请求的整体视图。当一个请求到达后端，你能看到它耗时多久，并下钻查看它调用过的具体路径，包括数据库查询。想了解更多关于 k6 与 Grafana Tempo 做分布式追踪的内容，可以看我们那期[专门聊这个话题的 office hours](https://www.youtube.com/live/g9xU_pFr-Vc?feature=share)，读一读我们关于[把性能测试与分布式追踪关联起来](https://grafana.com/blog/2022/11/03/how-to-correlate-performance-testing-and-distributed-tracing-to-proactively-improve-reliability/?pg=blog&plcmt=body-txt)的博客，或者看我们[最近一次 ObservabilityCON 的分享](https://grafana.com/go/observabilitycon/2022/catch-issues-before-your-customers-do-shift-left-with-k6-and-grafana/?pg=watch-how-to-pair-grafana-faro-and-grafana-k6-for-frontend-observability&plcmt=in-text)，讲 k6 on demand 的最新更新。

## Grafana 与 k6 搭配更好用

这期节目说明了 Grafana 与 k6 为什么配合得如此之好。具体来说，它展示了浏览器监控与基于浏览器的性能测试是如何携手并进的。

希望你今天学到了新东西。如果你决定试试 Faro 加 xk6-browser，[告诉我们！](mailto:avocados@k6.io)我们很乐意听听你做了什么，以及我们可以怎么改进。

> 编者注：Marie 的这个判断如今更加成立了。Grafana k6 的负载与性能测试现在已原生可用在 Grafana Cloud 中！

*上手 k6 最简单的方式是通过 Grafana Cloud k6。免费额度包含每月 500 虚拟用户小时的 k6 测试时长等。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **两个工具的边界很清楚**：Faro 管「采集真实用户遇到了什么」，xk6-browser 管「在受控压测里复现用户会遇到什么」。前者给你事实，后者给你可重复的验证手段。
- **浏览器侧是监控盲区的最后一块拼图**：只要错误发生在浏览器代码里而没有发出后端请求，后端指标就永远是绿的。这类问题只能靠前端插桩发现。
- **混合压测的投入产出比很高**：10 个协议层 VU 加 1 个浏览器 VU 的配置，就用极低成本覆盖了大部分用户可感知的问题，不必把浏览器 VU 数量堆上去。
- **指标口径尚未统一**：xk6-browser 与 Faro 的指标当时还不能直接对比，需要等到 web vitals 在 xk6-browser 中落地之后才好做端到端的性能回归。
- **一句话**：前端可观测性不是「再加一块 dashboard」，而是把浏览器的真实体验与压测的可复现性接进同一条数据链路。

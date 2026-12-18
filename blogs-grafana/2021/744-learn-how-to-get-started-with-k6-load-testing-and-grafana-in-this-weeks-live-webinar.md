# 本周直播：如何上手 k6 负载测试与 Grafana

> 原文标题：Learn how to get started with k6 load testing and Grafana in this week’s live webinar
> 原文链接：https://grafana.com/blog/learn-how-to-get-started-with-k6-load-testing-and-grafana-in-this-weeks-live-webinar/
> 发布日期：2021-09-14

---

## 核心要点

- 直播时间：9 月 16 日 9:30 PT / 12:30 ET / 16:30 UTC，主题为「Intro to load testing with Grafana and k6」，需提前注册。
- 讲者是 Developer Advocate Nicole van der Hoeven，现场演示在几分钟内写出一个「足够真实」的 k6 负载测试脚本。
- 核心论点是负载测试与可观测性互补：可观测性看生产环境的实际表现，负载测试在上线前给出质量数据，二者合起来才完整。
- 演示会覆盖 k6 与 Grafana、Prometheus 的两种集成方式，让压测结果直接落到团队已经在看的看板里。
- 目标产出：会用 k6 从多个地理区域发起千人级云端压测，并用 Grafana 把结果读明白。

## 导读

这是一则 webinar 预告，回答的是「上线前怎么知道系统扛不扛得住」这个问题。作者的框架很清晰：可观测性工具让你看清生产环境正在发生什么，而负载测试是拼图的另一半——它在发布之前给出性能数据，把问题暴露在还来得及修的时候。这场直播由 Nicole van der Hoeven 主讲，内容包括现场写 k6 脚本、脚本与 Grafana/Prometheus 的集成选项，以及从多地域发起千人级云端压测。文末还附了一篇内部实践，讲 Grafana Labs 自己怎么用 k6 开发 Grafana。

---

对负载测试感兴趣？来参加我们的下一场直播吧：「[Intro to load testing with Grafana and k6](https://grafana.com/go/webinar/intro-to-load-testing-with-grafana-and-k6/?pg=blog&plcmt=in-text)」，时间是 9 月 16 日 9:30 PT / 12:30 ET / 16:30 UTC。

可观测性工具让你更好地洞察应用在生产环境中的性能。负载测试是可观测性拼图的另一半：它在上线前提供高质量的数据来检验应用性能，趁问题还来得及修的时候把性能隐患暴露出来。

在这场直播里，Developer Advocate Nicole van der Hoeven 会带你概览 [k6](https://k6.io)——一个面向现代工程团队的负载测试平台。你会看到一场现场演示：如何在几分钟内写出一个足够真实的负载测试脚本，让你的测试环境更接近生产环境。之后我们会讲与 Grafana 和 [Prometheus](https://grafana.com/oss/prometheus/?pg=learn-how-to-get-started-with-k6-load-testing-and-grafana-in-this-weeks-live-webinar&plcmt=in-text) 集成的几种选择，这样压测结果就能呈现在团队平时已经在看的地方。直播结束时，你会明白如何用 k6 在云端从不同地理区域发起千人级负载测试，以及如何用 Grafana 把这一堆结果读明白。

> 💡 **译注**：为什么强调脚本要「足够真实」？负载测试的常见失败模式是脚本只 `GET` 一个首页、只走 happy path，测出来的数字很好看却和生产行为无关。真实的用户会话带有登录、携带 token 的连续请求、思考时间（think time）、以及一定比例的失败与重试——脚本不建模这些，压出来的吞吐量就不能用来做容量规划。k6 用 `sleep()` 表达思考时间、用 `thresholds` 表达 SLO、用 `scenarios` 表达不同流量模型，正是为了让脚本在结构上贴近真实流量，而不是只把请求数堆上去。

[现在就注册这场直播](https://grafana.com/go/webinar/intro-to-load-testing-with-grafana-and-k6/?pg=blog&plcmt=in-text)。你也可以[在这篇博文里了解 Grafana Labs 内部是如何使用 k6 的](https://grafana.com/blog/2021/08/23/how-we-use-the-k6-load-testing-tool-for-developing-grafana/?pg=learn-how-to-get-started-with-k6-load-testing-and-grafana-in-this-weeks-live-webinar&plcmt=in-text)。

---

## 总结

- 负载测试补的是可观测性的「前置」那一半：生产监控告诉你现在怎么样，压测告诉你发布后会怎么样。
- 这场直播的价值在演示而不是理论：从零写脚本 → 与 Grafana/Prometheus 集成 → 云端多地域压测，是一条完整的上手路径。
- 云端压测解决的是本地跑不动的两类问题——需要多地理位置的出口，或需要超过单机算力的负载。
- 如果只看一件事，看「脚本怎么写才真实」：思考时间、连续的请求链、失败比例，这三样决定了压测数字有没有参考价值。
- 想先补背景，可以先读文末链接里 Grafana Labs 内部用 k6 开发 Grafana 的实践。

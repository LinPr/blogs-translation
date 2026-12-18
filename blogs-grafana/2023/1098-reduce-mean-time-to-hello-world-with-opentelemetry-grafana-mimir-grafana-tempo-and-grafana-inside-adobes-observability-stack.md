# 用 OpenTelemetry、Grafana Mimir、Grafana Tempo 和 Grafana 缩短 mean time to hello world：走进 Adobe 的可观测性技术栈

> 原文标题：Reduce mean time to hello world with OpenTelemetry, Grafana Mimir, Grafana Tempo, and Grafana: Inside Adobe’s observability stack
> 原文链接：https://grafana.com/blog/reduce-mean-time-to-hello-world-with-opentelemetry-grafana-mimir-grafana-tempo-and-grafana-inside-adobes-observability-stack/
> 发布日期：2023-01-14

---

## 核心要点

- Adobe 把可观测性工具从 2018 年的约 20 个收敛到 4 个，Grafana 是其中使用面最广的一个，覆盖三大云上的数万名开发者。
- 采集层统一用 OpenTelemetry，指标存 Grafana Mimir、链路存 Grafana Tempo，让后端可以按「谁当时做得最好」随时更换。
- 开发者自助开通 Grafana dashboard 的时间被压缩到 5 分钟以内，同期有 500 多个 Grafana 实例在跑，平台团队却基本接不到求助电话。
- Tempo 是在对比 Cassandra、Elasticsearch、OpenSearch 与商业方案后选定的，关键指标是支撑每秒 100 万样本的写入目标。
- 通过在 dashboard 中原生启用 exemplar，用户从指标下钻到单条 trace（traceID + 3 个 span）再进入日志，全程不用离开 Grafana。

## 导读

Adobe 把可观测性当成 CI/CD 流水线的一部分来建，而不是一套需要开发者额外学习的工具。三位一体的原则是「开放标准采集、面向开发者生产力、体验一致」，落到实现上就是 OpenTelemetry 加 Mimir 与 Tempo 的存储组合，再加一个按钮式的 Grafana 部署。这篇 ObservabilityCON 2022 演讲回顾给出了具体数字与选型依据，也能回答一个常见问题：为什么大公司会用 Tempo 替换掉 Elasticsearch 这类通用存储。

---

Grafana 怎么就成了隐身斗篷？

在 [Adobe](https://www.adobe.com/)，这只是他们把可观测性直接建进 CI/CD 流水线所用的四个工具之一，因此它对组织内数千名日常使用它的开发者来说基本上是隐形的——但影响依然实在。

借助 [OpenTelemetry](https://opentelemetry.io/)、[Grafana](https://grafana.com/grafana/?pg=blog&plcmt=body-txt)、Grafana [Mimir](https://grafana.com/metrics/?pg=blog&plcmt=body-txt) 和 Grafana [Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)，Adobe 团队采纳了一套灵活且开放的可观测性策略，缩短了开发者的 mean time to hello world（从零到跑通第一个可观测性视图的时间），同时在 Grafana 中提供预置好的 dashboard。

在最近一场 ObservabilityCON 2022 演讲中——题为「[Observability strategy at Adobe with OpenTelemetry, Grafana, Mimir, and Tempo](https://grafana.com/go/observabilitycon/2022/observability-strategy-adobe-with-open-telemetry-grafana-mimir-and-tempo/?pg=blog&plcmt=body-txt)」——可观测性高级经理 Sachin Garg 与软件开发高级经理 Chris Featherstone 分享了驱动其可观测性策略的三条原则，并演示了他们的开发者如何能在不到 5 分钟内搭起 Grafana dashboard，用来观察性能、跟踪 SLO。

> 💡 **译注**：为什么「mean time to hello world」值得单独当成一个指标？因为它衡量的不是系统有多强，而是新团队接入所需的人力和等待时间。指标再全、后端再快，如果需要平台团队手工配置一周才能看到第一个图，可观测性在组织里的采用率就会被这道摩擦卡死——这正是 Adobe 把「自助开通耗时」设为北极星指标的原因。

## 跨三朵云、26,000 名员工的无缝可观测性

Adobe 有数万名员工分布在 35 个国家，为三朵云上的项目工作：[Adobe Creative Cloud](https://www.adobe.com/creativecloud.html)、[Adobe Document Cloud](https://www.adobe.com/documentcloud.html) 和 [Adobe Experience Cloud](https://business.adobe.com/)。这么多分散的开发者面对着如此多样、且关乎业务成败的项目，一套无缝的可观测性方案对团队成功至关重要。

2018 年时，他们的可观测性版图上散布着大量主力工具与专用工具。「大概有 20 个工具到处在用，」Garg 说，「我们把团队集中起来，逐一审视每一个工具，转向混合策略。」如今他们已收敛到 4 个工具，其中 Grafana 是使用面最广的一个。

Garg 分享了驱动 Adobe 现代化可观测性策略的三条关键原则：

1. **尽可能利用开放标准。**「你必须保持灵活，用开放的方式做数据采集。这样你就能根据某个时间点谁做得最好来更换后端。」
2. **关注开发者生产力，而不是上手引导。**「作为 CI/CD 流程的一部分，开发者应该能无缝接入可观测性。」
3. **创造一致的可观测性体验。**「把可观测性工具集成到我们的事故与开发者工作流里，就能给开发者快速反馈。」

这些原则最终落地成一个按钮式的 Grafana 部署，让 Adobe 上无数团队都能轻松展示通过 OpenTelemetry 采集、存放在 Grafana Mimir 与 Grafana Tempo 中的指标和链路。

下图示意这套栈里数据的走向：采集统一走 OpenTelemetry，再按信号类型分流到 Mimir 与 Tempo，最后统一在 Grafana 里查看。

![Adobe 的可观测性数据流：OpenTelemetry 负责采集，指标落 Mimir、链路落 Tempo，Grafana 作为统一查询与展示层，开发者通过自助式部署拿到预置 dashboard。](/images/posts/grafana/1098-reduce-mean-time-to-hello-world-with-opentelemetry-grafana-mimir-grafana-tempo-and-grafana-inside-adobes-observability-stack/01-adobe-stack.svg)

## 五分钟或更短时间内建好 Grafana dashboard

随后 Featherstone 上台演示了他们的开发者能多快搭好自己的 Grafana dashboard，用来访问自己的监控数据、可视化 SLO 指标——完全不需要 Featherstone 团队的人工协助。

即便有 500 多个 Grafana 实例在运行，「我的团队根本没被叫过，」他说，「指标已经在自动流进来了，所以那些完全不懂 Kubernetes、Grafana 甚至 Mimir 的团队，连电话都不用打就能拿到指标。」

默认 dashboard 展示了从 Kubernetes namespace 指标到 SLO 的各类内容。

Featherstone 的团队还能构建深度下钻的 dashboard，用来可视化通过 OpenTelemetry 采集并存储在 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 中的指标与链路。

「我们测试过四五种不同的链路后端：Cassandra、Elasticsearch、OpenSearch，以及一些商业方案，」Featherstone 说，「最后我们选了 Tempo，因为我们的目标是每秒 100 万样本，而我们就是在这个量级上测的 Tempo。」

凭借 Tempo 提供的灵活性，Featherstone 可以做出下面这样的 dashboard，用来可视化一个运行在 Kubernetes 上的 Adobe Java 镜像的指标与链路。而这些 dashboard 原生启用了 exemplar，用户可以直接留在 Grafana 里，看到每条 trace 的详细信息（包括 traceID 和三个 span），然后还能选择继续下钻到相关指标与日志中的更多细节。

> 💡 **译注**：exemplar 是指标样本上挂的一个「指针」，里面带着当时那条 trace 的 traceID。它的价值在于打通「聚合视图」和「单次请求」之间的断层：只看 P99 延迟曲线，你只能知道变慢了；点开曲线上的 exemplar，就能直接跳到某一条具体变慢的 trace 与它的日志。这也是 Adobe 能把平均定位时间压下来的关键机制之一。

所有这些造就了一个无摩擦、隐形的可观测性流程，开发者用起来毫不费力。「我希望（我们的工程师）多想想功能开发，少想可观测性，」Featherstone 说。而有了 Grafana，他们恰好可以做到这一点。

*[观看完整的 ObservabilityCON 演讲](https://grafana.com/go/observabilitycon/2022/observability-strategy-adobe-with-open-telemetry-grafana-mimir-and-tempo/?pg=blog&plcmt=body-txt)，了解 Adobe 如何构建一个提供「Kevin Bacon 视图」的 dashboard，把指标、链路、日志、profiling 等关联起来。我们在 [ObservabilityCON 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt) 的所有场次现在都可以点播观看。*

---

## 总结

- **工具收敛本身就是收益。** 从约 20 个工具压到 4 个，不只是省钱，更让「在哪个工具里查什么」这件事变成团队共识，减少了排障时的路径分叉。
- **开放采集换来的是后端议价权。** 因为采集层固定在 OpenTelemetry，Adobe 才能在存储后端上做比较和替换；如果采集跟后端绑定，换后端就等于重写所有埋点。
- **衡量可观测性采用率要看摩擦，而不是功能。** 5 分钟自助出图、500 多个实例零求助，说明平台团队的工作被真正产品化了。
- **选 Tempo 的依据是写入量级而非功能清单。** 在每秒 100 万样本的目标下实测，比看 benchmark 表格更有说服力。
- **exemplar 是从聚合到个体的最短路径。** 指标发现异常、trace 定位现场、日志确认细节，三段跳转留在同一个 UI 里完成。
- 一句话：可观测性的成熟度，最终体现在开发者「感觉不到它存在」却事事有据可查。

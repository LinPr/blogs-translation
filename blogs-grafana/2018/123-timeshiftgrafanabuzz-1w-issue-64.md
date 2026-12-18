# timeShift（GrafanaBuzz，周报）第 64 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 64
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-64/
> 发布日期：2018-10-13

---

## 核心要点

- Grafana **v5.3** 正式发布：Stackdriver 成为**核心数据源**（core datasource），Postgres 新增图形化查询编辑器，TV 与 kiosk 模式也有增强。
- Stackdriver 支持仍有两处明确缺口：过滤器里的通配符与正则匹配**尚不支持**（#13495），Distribution 类型指标到 heatmap 的支持则是本版新增（#13559）。
- GrafanaCon LA 2019 的 CFP 于 **10 月 15 日**截止，早鸟票同期开售，会议定在 2019 年 2 月 25–26 日、加州洛杉矶。
- 博客圈四篇：v5.3 新特性详解、Google Cloud 官方宣布与 Grafana Labs 合作开发 Stackdriver 数据源、ForgeRock IDM 监控搭建、以及 Grafana + Prometheus 入门第一篇。
- 活动排期到 12 月：All Things Open（10/21–23）、OSMC（11/5–8）、InfluxDays（11/7–8）、KubeCon + CloudNativeCon NA（12/10–13）。

## 导读

这是 timeShift 周报第 64 期，也是 Grafana v5.3 发布周的记录。内容主要是四块：5.3 的发布要点、GrafanaCon 的征稿与售票、四条社区文章、以及四场会议的活动信息。它回答不了具体的技术问题，但能给出一个清晰的时间坐标——2018 年 10 月，Grafana 的重心正从「原生时序数据源」向「云厂商托管监控」扩张，Stackdriver 进入核心数据源就是最直接的信号。读完你可以判断 5.3 里哪些变化与你相关，以及当时 Grafana 生态里哪些话题正在升温。

---

### 欢迎来到 TimeShift

本周 Grafana Labs 团队忙着为 **[Grafana v5.3 稳定版](https://grafana.com/grafana/download?utm_source=blog&utm_campaign=timeshift_64&pg=timeshiftgrafanabuzz-1w-issue-64&plcmt=in-text)** 做准备！Grafana v5.3 把 Stackdriver 加为核心数据源，为 Postgres 带来了新的图形化查询编辑器，增强了 TV 与 kiosk 模式，还有更多改动。完整的新特性列表见下面的发布小节。

#### GrafanaCon

**GrafanaCon 的 CFP 窗口计划于 10 月 15 日关闭。** 一定要在截止前[提交你的演讲](https://www.grafanacon.org/2019/cfp)。另外别忘了在售罄之前抢一张 GrafanaCon 的[早鸟票](https://grafanacon.org)！

知道有适合后续某期的文章？[联系我们](mailto:hello@grafana.com)！

> **GrafanaCon LA**
>
> 早鸟票现已开售。2019 年 2 月 25–26 日，来加州洛杉矶与我们一起度过两天，主题聚焦 Grafana 与开源监控生态。你会了解到 Grafana 本身，以及更广阔生态里的新项目与即将到来的项目，比如 Prometheus、Graphite、InfluxDB、Kubernetes 等等。

> **最新稳定版：Grafana v5.3**
>
> 本次稳定版中的更新：
>
> - Stackdriver：过滤器中的通配符与正则匹配尚不支持 #13495
> - Stackdriver：支持 Distribution 指标类型用于 heatmap #13559
> - Cloudwatch：自动设置图表的 y 轴单位 #13575，感谢 @mtanda
>
> 查看 Grafana v5.3 的全部新内容。
>
> 立即下载 Grafana v5.3

> 💡 **译注**：这一段的重点其实是「核心数据源（core datasource）」这几个字。Grafana 的数据源分两层：一层是随二进制一起编译发布的核心数据源，另一层是从插件目录单独安装的外部插件。Stackdriver 从插件变成核心数据源，意味着不需要再单独装插件、不会出现插件版本与 Grafana 版本错配，代价是它的发版节奏被绑定在 Grafana 上——所以 #13495 这种「通配符/正则过滤还不支持」的缺口也只能等下一个 Grafana 小版本，而不是单独升插件。这也解释了为什么同期 Google Cloud 博客会把这件事写成一次「合作」：对接一个云厂商的监控 API，最难的部分从来不是协议，而是持续跟进对方指标模型的变化。

#### 博客圈精选

[**Grafana v5.3 发布**](https://grafana.com/blog/2018/10/10/grafana-v5.3-released/?pg=timeshiftgrafanabuzz-1w-issue-64&plcmt=in-text)：Carl Bergquist 撰文深入介绍了 Grafana v5.3 的新特性，以及如何开始使用它们。

[**用新的 Stackdriver 工具与合作伙伴构建更可靠的基础设施**](https://cloud.google.com/blog/products/management-tools/building-a-more-reliable-infrastructure-with-new-stackdriver-tools-and-partners)：这篇来自 Google Cloud 团队的文章讨论了 Stackdriver，并宣布了我们合作开发 Grafana Stackdriver 数据源的消息。

[**为 ForgeRock IDM 搭建 Prometheus/Grafana 监控 dashboard**](https://identitybrandwag.blogspot.com/2018/10/setting-up-prometheusgrafana-monitoring.html)：这份安装指南演示了如何用 Prometheus 和 Grafana 可视化 ForgeRock Identity Management 的数据。

[**用 Grafana 和 Prometheus 做监控**](https://medium.com/@niteshagarwal_/monitor-using-grafana-and-prometheus-93788ae7296c)：在一个新的「用 Grafana 和 Prometheus 做监控」系列的第一篇里，Nitesh 讨论了为服务器搭起一套简单监控系统所需的基础组件。

#### 网络研讨会 —— 10 月 16 日 13:00 EDT

**如何用好你到 Graphite 1.1 的升级**：在这场网络研讨会上，Graphite 项目维护者 Dan Cech 会讲一讲项目的历史、梳理 Graphite 1.x 的新特性，并演示如何最好地利用它们。无论你已经升到 1.1 还是仍停留在旧版本，各种水平的 Graphite 用户都能有所收获。希望你能来参加！立即注册

#### 我们在招人！

Grafana Labs 又新增了开放职位！你热爱开源软件吗？你享受攻克复杂挑战、构建未来吗？想和一群很棒的人共事吗？来做下一个加入我们团队的人吧！查看我们的开放职位

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**All Things Open 2018 | 北卡罗来纳州罗利 - 2018 年 10 月 21–23 日**

Tom Wilkie：*RED 方法——如何给你的服务做插桩* —— RED 方法定义了架构中每个微服务都该测量的三个关键指标；它受 Brendan Gregg 的 USE 方法启发，给开发者提供了一套模板，让人能一致、可重复地给服务做插桩并构建 dashboard。

在这个演讲中，我们会讨论应用插桩的各种模式、它们适用的场景与时机，以及如何用 Prometheus 实现。我们会覆盖 Google 的四个黄金信号、RED 方法、USE 方法与 Dye Testing。我们还会讨论为什么「一致性」是降低认知负担的重要手段。最后会谈到这些方法的局限，以及可以怎么弥补。

**OSMC 2018 | 德国纽伦堡 - 2018 年 11 月 5–8 日**

David Kaltschmidt：*日志正在进入 Grafana* —— Grafana 是一个开源 dashboard 平台，专注把时序数据画成漂亮的图。现在我们正在加入在 Grafana 里直接查看日志的能力。支持日志聚合让 Grafana 成为更好的事件响应工具：先用指标图做视觉上的定位，然后无缝切过去查看和搜索相关日志文件，从而更好地理解问题发生时软件在做什么。演讲的主要部分会展示如何部署这套集成体验所需的各个部分。此外我会演示 Grafana 在创建 dashboard 与维护其配置方面的最新特性。最后 10–15 分钟留给问答。

**InfluxDays 2018 | 旧金山 - 2018 年 11 月 7–8 日**

Matt Toback：*为 Flux 优化 Grafana 平台* —— Flux 是 InfluxData 新的数据脚本语言（原名 IFQL），它让分析型与数据科学型查询都变得更强。Matt 会快速过一遍这门语言的特性和一次可用部署涉及的各个组件。Grafana 是一个开源 dashboard 方案，与 Flux 一样热衷于分析与数据科学。正因如此，他们非常期待展示 Grafana 里新的 Flux 支持，以及几个常见分析场景，帮你把数据的价值榨出来。

在这个演讲中，来自 Grafana Labs 的 Matt Toback 会分享他们在 Grafana 的 Flux builder 上所做的最新更新。

**KubeCon + CloudNativeCon North America 2018 | 华盛顿州西雅图 - 2018 年 12 月 10–13 日**

David Kaltschmidt：*在 Grafana 里走开源的通向完整可观测性之路* —— Grafana 正在「离开墙面」。为了让它更有用于交互式调试，David 和他的团队已经整合了可观测性的两大支柱——指标与日志。他们目前正在加入 tracing，以补全事件响应体验。这一切都是为了把被寻呼之后那关键的几分钟里切换上下文的成本降到最低。

这个演讲会演示我们用来把数据关联起来的各种方法。指标由 Prometheus 提供。通过它的直方图，可以提取请求延迟，用来为 Jaeger 的每个 tracing span 提供信息。Grafana 还会确保日志聚合系统里的每一行都带上 span ID 与 trace ID 注解，反过来也成立：把记录的数值关联到 span 上。

David 会展示这些开源组件应当如何部署，才能在一种吸引人的用户体验里实现完整可观测性，从而省下宝贵的几分钟。

我们也是 Cloud Native Computing Foundation 旗舰会议的骄傲赞助方。与 Kubernetes、Prometheus、OpenTracing、Fluentd、gRPC、containerd、rkt、CNI、Envoy、Jaeger、Notary、TUF、Vitess、CoreDNS、NATS、Linkerd 和 Helm 一起，看社区如何用四天时间推进云原生计算的教育与进展。

#### 本周推文

我们每周翻一遍 Twitter，找一条有趣的/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> Google 正在 GCP 里内置 graphana 的驱动。@cosmotechweb 我们也在用 @grafana
>
> — Jean-Baptiste Briaud (@jbbriaud) 2018 年 10 月 11 日
>
> #googlenext18 [pic.twitter.com/lqCjOuPwF3](http://pic.twitter.com/lqCjOuPwF3)

我们很荣幸在 Google Cloud Next London '18 上被提到！

#### 我们做得怎么样？

希望你喜欢这一期 TimeShift。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_64&pg=timeshiftgrafanabuzz-1w-issue-64&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_64&pg=timeshiftgrafanabuzz-1w-issue-64&plcmt=in-text)。

## 总结

- 5.3 最实质的变化是 Stackdriver 进入核心数据源：省掉插件安装、消除版本错配，但功能缺口也要跟着 Grafana 的发版节奏走，通配符/正则过滤得等后续版本。
- Postgres 的图形化查询编辑器与 5.3 同期落地，说明 Grafana 当年在两条线上同时用力——把云厂商的托管监控接进来，也把「自己写 SQL 查数据库」这条路铺平。
- 周报里的活动预告比新闻更有信息量：KubeCon 那场演讲的主线是「指标 + 日志 + tracing 三者在 Grafana 内互联」，这正是两三年后 Grafana 走向统一可观测性平台的开端。
- 本期没有性能数据或功能实测，只有发布公告与链接汇总；要判断 5.3 的实际行为，应查 release notes 与对应 PR（如 #13495、#13559）。

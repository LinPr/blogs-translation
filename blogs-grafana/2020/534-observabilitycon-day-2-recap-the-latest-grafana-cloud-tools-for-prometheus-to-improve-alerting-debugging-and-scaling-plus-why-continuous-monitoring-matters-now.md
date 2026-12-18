# ObservabilityCON 第二天回顾：Grafana Cloud 面向 Prometheus 的最新工具，改善告警、调试与扩容；以及为什么现在就需要持续监控

> 原文标题：ObservabilityCON Day 2 recap: The latest Grafana Cloud tools for Prometheus to improve alerting, debugging, and scaling. Plus why continuous monitoring matters now
> 原文链接：https://grafana.com/blog/observabilitycon-day-2-recap-the-latest-grafana-cloud-tools-for-prometheus-to-improve-alerting-debugging-and-scaling-plus-why-continuous-monitoring-matters-now/
> 发布日期：2020-10-29

---

## 核心要点

- 第二天全天围绕 Prometheus：目前 Prometheus 有 **24 位 maintainer**，其中 **6 位来自 Grafana Labs**。
- Grafana Agent 在内部跑 Cortex 集群，把多个 Prometheus 的数据 remote_write 到中心存储；与等价的 Prometheus 负载相比，它带来 **40% 的资源下降**。
- Cortex 用 **shuffle sharding** 做水平扩容，把不同租户的工作负载隔离开，避免单点故障扩散成大面积故障。
- Grafana Cloud 的告警 UI 到了 v1.0：在一个界面里管理 Prometheus 与 Loki 的告警规则，不必再登录多个工具敲命令行。
- Synthetic Monitoring 架在 Prometheus blackbox exporter 之上，把终端用户体验也纳入同一块「单一面板」。
- backfilling（回填历史数据）是 Prometheus 社区呼声最高但尚未解决的功能，Grafana Labs 已开始推进；同场还介绍了 Cortex 驱动的自托管产品 Grafana Metrics Enterprise。

## 导读

这是 ObservabilityCON 2020 第二天的场次回顾，主题只有一个：Prometheus 还差什么，Grafana Labs 补了什么。五场迷你演讲分别对应五个缺口——采集侧太重（Grafana Agent）、规模上不去（Cortex shuffle sharding）、告警要跨多个工具（Cloud 告警 UI）、看不见用户体验（Synthetic Monitoring）、以及企业自托管的运维负担（Grafana Metrics Enterprise）。读完你能判断自己该用其中哪一块，也能理解为什么「持续监控」在 2020 年被反复强调：微服务与快速发布把「出问题的时间窗」压缩到了分钟级。

---

[ObservabilityCON 2020](https://grafana.com/about/events/observabilitycon/2020/?pg=blog&plcmt=in-text) 正在进行中！这一周，Grafana Labs 把 Grafana 社区聚在一起，做一系列专讲可观测性的演讲。

希望你能赶上我们安排的精彩场次。完整日程在[活动页面](https://grafana.com/about/events/observabilitycon/2020/?pg=observabilitycon-day-2-recap-the-latest-grafana-cloud-tools-for-prometheus-to-improve-alerting-debugging-and-scaling-plus-why-continuous-monitoring-matters-now&plcmt=in-text#schedule?pg=blog)上；关于如何观看、如何参与 Q&A 等更多信息，请参考我们的 [ObservabilityCON 参会速查指南](https://grafana.com/blog/2020/10/22/attending-grafana-observabilitycon-heres-what-you-need-to-know/?pg=blog&plcmt=in-text)。

第二天全部围绕 [Prometheus](https://grafana.com/oss/prometheus/?pg=observabilitycon-day-2-recap-the-latest-grafana-cloud-tools-for-prometheus-to-improve-alerting-debugging-and-scaling-plus-why-continuous-monitoring-matters-now&plcmt=in-text)——既有新方案，也有深入的案例研究。

如果你还没跟上此前的演讲，这里是大会第二天的回顾：

## [Prometheus 可观测性的演进](https://grafana.com/go/observabilitycon/2020/the-evolution-of-prometheus-observability/?pg=blog&plcmt=in-text)

Prometheus 已成为监控应用与服务的行业标准，也是 Grafana 社区必备的一环。目前有 24 位 maintainer 在推进 Prometheus，其中 6 位来自 Grafana Labs。「我们想进一步提高采用率，让人们更容易用 Prometheus 取得成功，」Grafana Labs 联合创始人兼 CTO Anthony Woods 说。

Grafana Labs 团队讨论了 Prometheus 生态，以及他们为引入新功能与新能力、把更多用户带进这个项目所做的工作：

### Prometheus 的 backfilling

Grafana Labs 软件工程实习生 Atibhi Agrawal 回顾了 Prometheus 中 backfilling 的后续计划——这是该项目里呼声最高的功能。「它已经在路线图上，但还没解决，」Agrawal 说。「所以 [Grafana Labs] 决定开始动手加 backfilling 支持。」

> 💡 **译注**：backfilling 之所以难，不是难在写数据，而是难在 Prometheus 的存储模型假设「样本按时间顺序追加」。历史数据要插进已经被压缩过的 block 里，就得重写 block、重算 staleness 与索引，还要保证查询侧不出现时间窗重叠的重复样本。更麻烦的是告警：如果回填的数据触发规则，ruler 会认为那是「刚刚发生」的事故。所以这个功能从 2019 年一直谈到 2021 年才真正落地。

### Grafana Agent

Grafana Labs 联合创始人兼 CTO Anthony Woods 详细讲了 Cortex 集群在 [Grafana Agent](https://github.com/grafana/agent/releases/tag/v0.4.0) 里是怎么运转的。Cortex 允许多台 Prometheus 服务器把数据推到一个中心存储，用户随后可以通过 Grafana 查询这个中心存储，从而得到所有指标的全局视图。额外的好处是：与等价的 Prometheus 负载相比，Grafana Agent 还带来了 [40% 的资源下降](https://grafana.com/blog/2020/03/18/introducing-grafana-cloud-agent-a-remote_write-focused-prometheus-agent-that-can-save-40-on-memory-usage/?pg=observabilitycon-day-2-recap-the-latest-grafana-cloud-tools-for-prometheus-to-improve-alerting-debugging-and-scaling-plus-why-continuous-monitoring-matters-now&plcmt=in-text)。（在[这里注册 Grafana Cloud 免费试用](https://grafana.com/auth/sign-up/create-user?cta=prod-cloud-hero-btn-1%3Fpg&pg=observabilitycon-day-2-recap-the-latest-grafana-cloud-tools-for-prometheus-to-improve-alerting-debugging-and-scaling-plus-why-continuous-monitoring-matters-now&plcmt=in-text)。）

### 用 shuffle sharding 扩展 Cortex

面对部署在多个区域或多个云上、更复杂的多租户基础设施，Grafana Labs 软件工程师 Marco Pracucci 解释了 Cortex 如何利用 shuffle sharding 技术做水平扩展，同时隔离不同租户的工作负载，以防故障大面积扩散。

### Grafana Cloud 告警

Grafana Labs UX 设计师 Jess Müller 展示了 Grafana Cloud 面向 Prometheus 告警的新界面。在 v1.0 中，用户有了一个更精简的界面来管理告警，而不必再用命令行、登录多个工具。这个界面同样可以对 Loki 日志告警。「一个工具里双倍的乐趣，」Müller 说。（在[这里注册 Grafana Cloud 免费试用](https://grafana.com/auth/sign-up/create-user?cta=prod-cloud-hero-btn-1%3Fpg&pg=observabilitycon-day-2-recap-the-latest-grafana-cloud-tools-for-prometheus-to-improve-alerting-debugging-and-scaling-plus-why-continuous-monitoring-matters-now&plcmt=in-text)。）

### Grafana Cloud synthetic monitoring

Grafana Labs UX 设计师 Teddy Bartha 带大家看了新的 synthetic monitoring 插件，它让 Grafana Cloud 用户能调试终端用户体验。该方案架在 Prometheus black box exporter 之上，健壮的 UI 通过 Grafana Cloud 访问。因此用户现在能在 Grafana Cloud 上访问自己的全部数据——从应用性能到用户体验——从而「得到一块更完整的单一面板，看清应用里正在发生什么」，Bartha 说。（在[这里注册 Grafana Cloud 免费试用](https://grafana.com/auth/sign-up/create-user?cta=prod-cloud-hero-btn-1%3Fpg&pg=observabilitycon-day-2-recap-the-latest-grafana-cloud-tools-for-prometheus-to-improve-alerting-debugging-and-scaling-plus-why-continuous-monitoring-matters-now&plcmt=in-text)。）

![当天介绍的几个部件与它们各自补的缺口：Agent 负责把指标推上去，告警 UI 把规则与 Alertmanager 收到一处，Synthetic Monitoring 从外部探用户体验，Cortex 则是前两者与 GME 共同的底座。](/images/posts/grafana/534-observabilitycon-day-2-recap-the-latest-grafana-cloud-tools-for-prometheus-to-improve-alerting-debugging-and-scaling-plus-why-continuous-monitoring-matters-now/01-cloud-tools.svg)

### 面向企业组织的 Prometheus

Grafana Labs 技术服务经理 Alex Martin 深入介绍了 [Grafana Metrics Enterprise](https://grafana.com/products/metrics-enterprise/?pg=blog&plcmt=in-text)（GME）——Grafana Labs 新的、由 Cortex 驱动的 on-prem 产品。这个可扩展、自托管的 Prometheus-as-a-service 方案用起来很顺，帮助简化和解决架构、配置管理、安全等方面的常见问题。「大型复杂部署带来的大量压力和困难，它都能替你消掉，」Martin 说。

在[这里](https://grafana.com/go/observabilitycon/2020/the-evolution-of-prometheus-observability/?pg=blog&plcmt=in-text)点播观看完整演讲。

## [ConProf：面向持续 profiling 的生产级 Prometheus](https://grafana.com/go/observabilitycon/2020/conprof-production-grade-prometheus-for-continuous-profiling/?pg=blog&plcmt=in-text)

这是一个熟悉的场景：系统里某个进程开始 crash-loop，每隔几分钟你的监控系统就发一次告警。但你还没来得及抓取内存 profile，内核就把进程杀掉了。为了避免未来再出现 OOM kill，Red Hat 首席软件工程师 Bartek Plotka 和 Polar Signals 创始人兼 CEO Frederic Branczyk 演示了 ConProf 的价值——一个可以做持续 profiling 的开源工具，改善你在 Kubernetes 上的调试体验。

在[这里](https://grafana.com/go/observabilitycon/2020/conprof-production-grade-prometheus-for-continuous-profiling/?pg=blog&plcmt=in-text)点播观看完整演讲。

## [在 LastPass 用 Prometheus 与 Jaeger 在 Istio 上构建可观测性基础设施](https://grafana.com/go/observabilitycon/2020/building-observability-infrastructure-on-istio-using-prometheus-and-jaeger-at-lastpass/?pg=blog&plcmt=in-text)

在 LastPass，每天有数百万用户，任意一秒都有成千上万的请求打到应用端点。在 LastPass 平台上工作、就职于 LogMeIn 的 DevOps 工程师 Krisztian Fekete 讲述了为什么把 Istio 作为 service mesh 引入，对监控来说是一次游戏规则的改变。

在演讲中，Fekete 强调了 Istio 提供的可观测性选项，它们让线上问题的排查更快、更高效。此外，Istio 内置的遥测方案（比如分布式追踪）让 LastPass 团队可以用 Jaeger 追踪请求在各服务间的流转，定位性能瓶颈与设计问题。Fekete 深入讲解了 Istio 以及所有帮助 LastPass 跑起一套有效基础设施的工具。

在[这里](https://grafana.com/go/observabilitycon/2020/building-observability-infrastructure-on-istio-using-prometheus-and-jaeger-at-lastpass/?pg=blog&plcmt=in-text)点播观看完整演讲。

## [用 Loki、Prometheus 与 Grafana 做常开监控](https://grafana.com/go/observabilitycon/2020/always-enabled-monitoring-with-loki-prometheus-and-grafana/?pg=blog&plcmt=in-text)

印度领先的电子杂货平台 Grofers（原文此处写作 Gofers）把相当一部分成功归功于应用后端上启用的持续监控模型。Grofers 基础设施工程师 Vaibhav Krishna 讲了监控对一个应用的代码库、乃至业务健康可以有多关键——尤其在微服务、快速发布和激进 SLO 的时代。他还带大家走过了内部工具 Legend 的开发过程：它用 Loki、Prometheus 和 Grafana 构建，做出端到端的 dashboard，让团队得以扩大工作范围，并在运维评审上分享进展。

在[这里](https://grafana.com/go/observabilitycon/2020/always-enabled-monitoring-with-loki-prometheus-and-grafana/?pg=blog&plcmt=in-text)点播观看完整演讲。

## 今天的场次

在[活动页面](https://grafana.com/about/events/observabilitycon/2020/?pg=observabilitycon-day-2-recap-the-latest-grafana-cloud-tools-for-prometheus-to-improve-alerting-debugging-and-scaling-plus-why-continuous-monitoring-matters-now&plcmt=in-text#schedule?pg=blog)查看[完整日程](https://grafana.com/about/events/observabilitycon/2020/?pg=observabilitycon-day-2-recap-the-latest-grafana-cloud-tools-for-prometheus-to-improve-alerting-debugging-and-scaling-plus-why-continuous-monitoring-matters-now&plcmt=in-text#schedule/?pg=blog)与全部场次详情。

- 16:00 UTC [用日志与 Grafana 做可观测性](https://grafana.com/go/observabilitycon/2020/observability-with-logs-grafana/?pg=blog&plcmt=in-text)，讲者：Grafana Labs 团队成员 Ed Welch、Christine Wang 和 Ximena Aliaguilla
- 17:00 UTC [解码监控：为什么、监控什么、怎么监控？](https://grafana.com/go/observabilitycon/2020/monitoring-decoded-why-what-and-how/?pg=blog&plcmt=in-text)，讲者：*Financial Times* 技术负责人 Nayana Shelly
- 17:40 UTC [用 Grafana 让追踪变简单](https://grafana.com/go/observabilitycon/2020/tracing-made-simple-with-grafana/?pg=blog&plcmt=in-text)，讲者：Grafana Labs 团队成员 David Kaltschmidt、Annanay Agarwal、Zoltán Bedi 和 Callum Styan
- 18:40 UTC [MinecraftNOC：虚拟世界里的真实网络监控](https://grafana.com/go/observabilitycon/2020/minecraft-noc-virtual-world-real-network-monitoring/?pg=blog&plcmt=in-text)，讲者：The OpenNMS Group 工程 VP Zoë Knox

也欢迎加入 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=observabilitycon-day-2-recap-the-latest-grafana-cloud-tools-for-prometheus-to-improve-alerting-debugging-and-scaling-plus-why-continuous-monitoring-matters-now&plcmt=in-text) workspace，进 [#observabilitycon](https://raintank-corp.slack.com/archives/C01849PPLDA) 频道。

ObservabilityCON 2020 的完整日程在[这里](https://grafana.com/about/events/observabilitycon/2020/?pg=blog&plcmt=in-text)。

---

## 总结

- **采集侧的第一优化是「少干活」**：Grafana Agent 只做 remote_write 该做的事，砍掉本地 TSDB 与查询能力，换来 40% 的资源下降——这是用架构换钱，不是调参。
- **多租户隔离要靠算法而不是靠配额**：shuffle sharding 把每个租户分配到少数几个实例上，租户间重叠极小，因此单实例故障只会影响一小片租户，而不是按比例放大地震。
- **告警界面统一是运维体验的分水岭**：Prometheus 与 Loki 的规则放进同一个 v1.0 界面，意味着不用再登录多个工具、在命令行里改 YAML。
- **synthetic monitoring 补的是「你没看到的那个用户」**：blackbox exporter 从外部探测，能发现服务端指标看起来正常、但用户体验已经坏掉的情况。
- **自托管仍有市场**：Grafana Metrics Enterprise 面向需要 on-prem 的组织，把 Cortex 的架构、配置与安全复杂度包起来卖。
- 一句话：Prometheus 不缺能力，缺的是「规模化之后还管得动」，这五块拼图都在解同一个问题。

# ObservabilityCON 第一天回顾：Loki 2.0 与 Grafana Tempo 发布、用 Redis 做实时可观测性、Grafana 演示，以及一位测试工程师的视角

> 原文标题：ObservabilityCON Day 1 recap: Loki 2.0 and Grafana Tempo announced, real-time observability with Redis, Grafana demos, a tester’s perspective, and more
> 原文链接：https://grafana.com/blog/observabilitycon-day-1-recap-loki-2-0-and-grafana-tempo-announced-real-time-observability-with-redis-grafana-demos-a-testers-perspective-and-more/
> 发布日期：2020-10-28

---

## 核心要点

- 第一天放出两个大发布：**Loki 2.0** 支持查询期抽取标签、并可直接从任意 LogQL 查询生成告警；**Grafana Tempo** 作为新的开源分布式追踪后端首次亮相。
- Tempo 不是 PPT 产品：Grafana Labs 的读路径已 100% 跑在 Tempo 上（开发、staging、生产），全天 24 小时、每秒采样 **17 万个 span**。
- Prometheus 已是事实标准：2019 年平均超过 **50%** 的 Grafana 实例配置了 Prometheus 数据源，2020 年几乎每台实例都有；CNCF 终端用户调查中多数受访者同时使用 Prometheus 与 Grafana。
- Grafana 7.3 在演讲中被预告，亮点是新的标准配色选项；同场还演示了 Prometheus 的 `$\_rate\_interval`、可自定义日期格式等新功能。
- Redis Data Source 把 Grafana 的 data frames、transformations、streaming 拼成三个真实应用：疫情地图、天气面板、快闪店实时库存。
- 来自测试一线的观点：可观测性让 tester 能「掀开引擎盖看每个请求」，其价值不在验证已知，而在暴露 unknown unknowns。

## 导读

这是 ObservabilityCON 2020 第一天的场次回顾，回答的是「Grafana Labs 这一年把可观测性栈补到了什么程度」。答案由两个发布构成：Loki 2.0 把「标签只能写入时定」的限制打开，Tempo 则用一个几乎无索引的追踪后端把 trace 存储成本压下来——而且它当天就在承载 Grafana Labs 自己的全部读流量。除此之外还能看到三条支线：Prometheus 的渗透率数据、Grafana 7.3 的功能预告，以及 Redis 团队如何用 data frames 和 streaming 把 Grafana 变成实时业务面板。读完你会清楚这一周发布的东西各自解决哪个环节的问题，以及「测试工程师为什么要关心可观测性」这个常被忽略的视角。

---

[ObservabilityCON 2020](https://grafana.com/about/events/observabilitycon/2020/?pg=blog&plcmt=in-text) 正在进行中！接下来几天，Grafana Labs 会把 Grafana 社区聚在一起，做一系列专讲可观测性的演讲。

希望你能赶上我们安排的精彩场次。完整日程在[活动页面](https://grafana.com/about/events/observabilitycon/2020/?pg=observabilitycon-day-1-recap-loki-2-0-and-grafana-tempo-announced-real-time-observability-with-redis-grafana-demos-a-testers-perspective-and-more&plcmt=in-text#schedule?pg=blog)上；关于如何观看、如何参与 Q&A 等更多信息，请参考我们的 [ObservabilityCON 参会速查指南](https://grafana.com/blog/2020/10/22/attending-grafana-observabilitycon-heres-what-you-need-to-know/?pg=blog&plcmt=in-text)。

第一天充满了[多条新发布](https://grafana.com/blog/2020/10/26/observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs/?pg=blog&plcmt=in-text)，都是我们为客户和社区推进的项目与功能增强。这一周还有更多内容要讲，比如周三那场关于 Loki 2.0 的演讲。

如果你还没跟上此前的演讲，这里是大会开幕日的回顾：

## [主旨演讲：什么是可观测性？](https://grafana.com/go/observabilitycon/2020/keynote-what-is-observability/?pg=blog&plcmt=in-text)

Grafana Labs CEO Raj Dutt、Grafana 作者 Torkel Ödegaard 和产品 VP Tom Wilkie 三人同台，为 ObservabilityCON 2020 开场，就多个话题分享了各自的见解。

### 什么是可观测性，公司对可观测性的愿景是什么？

Dutt 说，metrics、logs、traces 是可观测性平台的核心基础，但一个平台需要的东西远不止于此。「关键在于把这些东西连起来的、经过优化且带上下文的体验，这正是 Grafana Labs 可观测性愿景的全部内容。」Dutt 随后解释了为什么人人都该关心可观测性——他认为这是成功的基础：它能帮公司更快、更可靠地构建更好的软件；优化 IT 基础设施；并培育数据驱动的文化（这也是开源 Grafana 项目从第一天起就有的核心使命之一）。

### Grafana 如何快速成为开放可观测性平台的中心（外加 Grafana 7.3 部分功能的抢先看）

Ödegaard 简要回顾了 Grafana 的历史，以及它过去六年的成长轨迹。他说，如今它「处在可观测性领域各类工具与厂商构成的庞大生态的中心」，并提到与大型云厂商——Amazon、Microsoft、Google——合作、为其可观测性服务提供数据源与集成，是一件「不可思议」的事。接着他谈到 Grafana 7 如何改进平台、统一功能，并让追踪成为「一等公民」。他还预告了新的标准配色选项，这是 7.3 的功能，很快就会发布。

### Metrics（重点谈 [Prometheus](https://grafana.com/oss/prometheus/?pg=observabilitycon-day-1-recap-loki-2-0-and-grafana-tempo-announced-real-time-observability-with-redis-grafana-demos-a-testers-perspective-and-more&plcmt=in-text) 与 Cortex）

Prometheus 崛起为应用与基础设施监控的事实标准，是 Wilkie 那部分主旨演讲的主题。Prometheus 自 2016 年以来增长强劲，他给出了几个数据点支撑这一判断：去年平均有超过 50% 的 Grafana 实例配置了 Prometheus 数据源；而今年，他说几乎每一台实例都有。他还分享说，最近一次对 CNCF 终端用户社区的调查显示，多数受访者在使用 Prometheus（以及 Prometheus 与 Grafana 的组合）。Wilkie 还指出，很多厂商都在增加对 PromQL 的支持，他将其解读为：客户不仅想用 Prometheus 指标给代码做插桩，还想用 Prometheus 的查询语言来查这些数据。那么是什么在阻止其他人使用 Prometheus？其中一些问题可以由 Cortex 解决，他说，Cortex「体恤大型组织的需求」。随后他简要更新了 Cortex 以及我们最近发布的、由 Cortex 驱动的产品 [Grafana Metrics Enterprise](https://grafana.com/products/metrics-enterprise/?pg=observabilitycon-day-1-recap-loki-2-0-and-grafana-tempo-announced-real-time-observability-with-redis-grafana-demos-a-testers-perspective-and-more&plcmt=in-text) 的进展。

### Logs（重点谈迅速走红的 Loki）

Wilkie 接着快速科普了 Loki，谈到它的快速增长，并宣布发布 Loki 2.0。该版本改进了 Loki 查询语言，用户现在可以转换日志并抽取额外标签，从而实现更丰富的过滤与分组。随后，高级软件工程师 Cyril Tovena 做了一场演示，展示这些新特性。

> 💡 **译注**：Loki 的「小索引」设计一直是一把双刃剑。为了把索引压到极小，Loki 只索引少量标签（job、namespace 之类），日志正文一律进对象存储——这让它比 Elasticsearch 便宜一个数量级，但也意味着你无法在查询时按日志内容里的字段做聚合、排序。2.0 的解法不是把字段塞回索引（那会把成本打回去），而是在查询期由 parser 现场解析、现场生成标签。这就是「写入便宜、查询灵活」的取舍：同样的能力，成本从存储侧挪到了查询侧的计算上。

### 一项特别发布

高级软件工程师 Joe Elliott 最后介绍了 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=observabilitycon-day-1-recap-loki-2-0-and-grafana-tempo-announced-real-time-observability-with-redis-grafana-demos-a-testers-perspective-and-more&plcmt=in-text)——我们新的开源、易用、高可扩展的分布式追踪后端。目前，我们读路径的 100%——从开发、staging 到生产——都跑在 Tempo 上，7×24 小时，每秒采样 170,000 个 span。Elliott 做了一个简短演示，但更详细的内容请参加 10 月 28 日周三 17:40 UTC 的场次 [用 Grafana 让追踪变简单](https://grafana.com/go/observabilitycon/2020/tracing-made-simple-with-grafana/?pg=blog&plcmt=in-text)。（免费 beta 即将推出，可在你的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) Portal 中注册。还没有 Cloud 账号？在[这里](https://grafana.com/auth/sign-up/create-user?cta=prod-cloud-hero-btn-1%3Fpg&pg=observabilitycon-day-1-recap-loki-2-0-and-grafana-tempo-announced-real-time-observability-with-redis-grafana-demos-a-testers-perspective-and-more&plcmt=in-text)注册 30 天免费试用。）

你可以在[这里](https://grafana.com/go/observabilitycon/keynote-what-is-observability/?pg=blog&plcmt=in-text)点播观看这场演讲。

> 💡 **译注**：Tempo 这个数字值得停下来想一想——每秒 17 万个 span、全部读路径都用自己家的新后端，等于把「我们自己就是第一个大客户」当成了发布门槛。传统追踪后端（Jaeger、Zipkin）要求为每个 trace 建索引以便按服务名、耗时、标签搜索，索引本身往往比 trace 数据还大；Tempo 反过来只按 trace id 取数据，把「怎么找到这个 id」交给 exemplar 和日志携带。代价是失去「按任意标签搜索 trace」的能力，收益是成本随对象存储线性增长、几乎不用运维。

## [用 Redis 与 Grafana 做实时可观测性](https://grafana.com/go/observabilitycon/2020/real-time-observability-with-redis-and-grafana//?pg=blog&plcmt=in-text)

在这场演讲中，Redis Labs 的客户成功经理 Mikhail Volkov 和 Alexey Smolyanyy 讨论了如何把 Grafana 的流式能力与交互性结合起来，让 Grafana 走出可观测性的传统边界。他们聚焦于 Grafana 与 Redis——这个流行的内存数据库——的集成。两人展示了三个用 Redis Data Source for Grafana 构建的真实应用：一张地图（他们用的是 COVID-19 病例数据）、一个天气面板（涵盖温度、风速乃至天空的明暗程度），以及一个快闪店 demo（用于可视化实时库存）。他们还解释了 Grafana 7 的新特性：data frames、transformations 与 streaming。随后 Volkov 和 Smolyanyy 用快闪店的例子演示了如何为新的 Redis Data Source Application（以及类似应用）配置自定义面板与 dashboard，并展示了在 Grafana 中用 CLI panel 交互式操作 Redis 数据的方式。

这条链路上的每一环都是可插拔的，所以换个数据源、加一层聚合都不用改面板：

![Redis 面板的数据路径：插件把 Redis 的键值读成 data frames，transformation 在帧上做加工，streaming 把结果增量推给面板，而不必每秒重查一次。](/images/posts/grafana/532-observabilitycon-day-1-recap-loki-2-0-and-grafana-tempo-announced-real-time-observability-with-redis-grafana-demos-a-testers-perspective-and-more/01-redis-pipeline.svg)

你可以在[这里](https://grafana.com/go/observabilitycon/2020/real-time-observability-with-redis-and-grafana//?pg=blog&plcmt=in-text)点播观看他们的演讲。

## [Grafana：开放、可组合的可观测性平台](https://grafana.com/go/observabilitycon/2020/grafana-the-open-and-composable-observability-platform/?pg=blog&plcmt=in-text)

这些年来，Grafana 已经不只是可视化界面——它如今是一个平台，我们和社区都可以在其上构建完整的可观测性方案。

这场由 Torkel Ödegaard 主持的演讲聚焦 Grafana（可组合的可观测性平台）以及 Grafana Cloud 和 Enterprise（精挑细选的可观测性栈）的功能，包含以下来自 Grafana Labs 团队成员的迷你演讲：

### Grafana 有什么新东西

软件工程师 Ivana Huckova 用她最近搭的牛油果监控系统产生的 metrics 和 logs，展示了 Grafana 在三个方向上的新功能与改进：平台与可视化、Explore、以及数据源。亮点包括可自定义的日期格式、配色方案选择器、[Prometheus `$\_rate\_interval`](https://grafana.com/blog/2020/09/28/new-in-grafana-7.2-__rate_interval-for-prometheus-rate-queries-that-just-work/?pg=observabilitycon-day-1-recap-loki-2-0-and-grafana-tempo-announced-real-time-observability-with-redis-grafana-demos-a-testers-perspective-and-more&plcmt=in-text)，以及翻转日志顺序、分享短链接等新方式。

### 60 秒上手 Grafana

负责 Grafana Cloud 上手体验的 UX 设计师 Oana Mangiurea 做了演示，说明用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 把 Grafana 跑起来有多快（多容易）。（在[这里](https://grafana.com/auth/sign-up/create-user?cta=prod-cloud-hero-btn-1%3Fpg&pg=observabilitycon-day-1-recap-loki-2-0-and-grafana-tempo-announced-real-time-observability-with-redis-grafana-demos-a-testers-perspective-and-more&plcmt=in-text)注册免费试用。）

### 新的数据源插件

在 Enterprise 插件与集成团队工作的软件开发者 Stephanie Closson 讲解了部分新插件，以及如何有效使用它们。她指出，更多数据意味着更多可能，但更多数据不等于更多洞察。上下文才是关键，而它是获得洞察的核心。「当你选对可视化方式，并把对的数据放在一起呈现时，」她说，「它讲出的数据故事非常有说服力，会直接影响你的业务结果。」

### Enterprise 新功能

软件工程师 Agnès Toulet 演示了 Audit Logs（记录用户操作，以便管理和缓解可疑活动、满足合规要求，并有信心地分享 Grafana 中的敏感信息）和数据源使用洞察（帮助你了解数据源是如何被使用的，从而保持其可靠与高性能）。

你可以在[这里](https://grafana.com/go/observabilitycon/2020/grafana-the-open-and-composable-observability-platform/?pg=blog&plcmt=in-text)点播观看完整演讲。

## [从测试工程师的镜片看可观测性](https://grafana.com/go/observabilitycon/2020/a-peek-into-observability-from-testers-lens/?pg=blog&plcmt=in-text)

我们到底为什么需要可观测性？这是 Square Marble Technology 高级测试工程师 Parveen Khan 用来开启讨论的问题之一。她讲述了自己在工程团队中推行可观测性文化的历程。作为一名 tester，她需要知道生产出问题时该去哪里看，并分享了为什么 logs、metrics 和 traces 是有价值的工具。「有了可观测性工具，测试人员才能掀开引擎盖，看到每个请求正在发生什么，也让他们更了解系统是如何运作的，」她解释道。这些数据不仅让调试容易得多，「还让我们能发现并认识那些未知的未知（unknown unknowns）」。Khan 强调，对测试人员、开发者以及团队其他成员来说，可观测性就等于力量；她认为在系统上构建可观测性时，拥有多样化的角色——比如开发者、测试人员、SRE 或系统管理员——非常重要。

你可以在[这里](https://grafana.com/go/observabilitycon/2020/a-peek-into-observability-from-testers-lens/?pg=blog&plcmt=in-text)点播观看她的演讲。

## 今天的场次（Prometheus Day）：

- 16:00 UTC [Prometheus 可观测性的演进](https://grafana.com/go/observabilitycon/2020/the-evolution-of-prometheus-observability/?pg=blog&plcmt=in-text)，讲者：Grafana Labs 团队成员 Anthony Woods、Marco Pracucci、Atibhi Agrawal、Jess Müller、Teddy Bartha 和 Alex Martin
- 17:00 UTC [ConProf：面向持续 profiling 的生产级 Prometheus](https://grafana.com/go/observabilitycon/2020/conprof-production-grade-prometheus-for-continuous-profiling/?pg=blog&plcmt=in-text)，讲者：Red Hat 首席软件工程师 Bartek Plotka、Polar Signals 创始人兼 CEO Frederic Branczyk
- 17:40 UTC [在 LastPass 用 Prometheus 与 Jaeger 在 Istio 上构建可观测性基础设施](https://grafana.com/go/observabilitycon/2020/building-observability-infrastructure-on-istio-using-prometheus-and-jaeger-at-lastpass/?pg=blog&plcmt=in-text)，讲者：LogMeIn DevOps 工程师 Krisztian Fekete
- 18:40 UTC [用 Loki、Prometheus 与 Grafana 做常开监控](https://grafana.com/go/observabilitycon/2020/always-enabled-monitoring-with-loki-prometheus-and-grafana/?pg=blog&plcmt=in-text)，讲者：Grofers 基础设施工程师 Vaibhav Krishna

别忘了，活动期间你可以在 Slack 上与 Grafana 社区交流，并从 Grafana Labs 团队拿到最新消息。加入 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=observabilitycon-day-1-recap-loki-2-0-and-grafana-tempo-announced-real-time-observability-with-redis-grafana-demos-a-testers-perspective-and-more&plcmt=in-text) workspace，进 [#observabilitycon](https://raintank-corp.slack.com/archives/C01849PPLDA) 频道。

ObservabilityCON 2020 的日程在[这里](https://grafana.com/about/events/observabilitycon/2020/?pg=blog&plcmt=in-text)。

---

## 总结

- **两场发布各自补一个短板**：Loki 2.0 补「查询期灵活度」，Tempo 补「trace 存储成本」，两者都不是推翻重来，而是改掉最贵的那一环。
- **判断一个后端能不能用，看它自己敢不敢用**：Tempo 上线当天就承载 Grafana Labs 全部读路径、17 万 span/s，这比任何基准测试数字都更有说服力。
- **可观测性的中心在「关联」，不在「采集」**：Dutt 强调的「带上下文的体验」、Redis 演示的 streaming、exemplar 把指标连到 trace，说的都是同一件事。
- **多一条读者视角**：测试工程师把可观测性当成「看请求内部」的手段，其真正价值是暴露 unknown unknowns，而不是复述已知的断言结果。
- 一句话：第一天给出的不是功能清单，而是一条判断标准——每一项能力变强，都必须以「索引更小、存储更便宜」为前提。

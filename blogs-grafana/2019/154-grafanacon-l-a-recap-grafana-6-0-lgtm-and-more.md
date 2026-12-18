# GrafanaCon L.A. 回顾：Grafana 6.0、LGTM 以及更多

> 原文标题：GrafanaCon L.A. Recap: Grafana 6.0, LGTM, and More!
> 原文链接：https://grafana.com/blog/grafanacon-l-a-recap-grafana-6-0-lgtm-and-more/
> 发布日期：2019-03-20

---

## 核心要点

- Grafana v6.0 在 GrafanaCon LA 上正式发布，四个支柱是 Explore、Loki 集成、React 插件支持，以及主流公有云监控栈（Azure Monitor、Google Stackdriver、Amazon CloudWatch、Oracle Cloud monitoring）的原生接入。
- **LGTM** 首次被明确表述为一套组合式可观测性栈：Loki + Grafana + Tracing + Metrics；Tom Wilkie 强调它同时是 logging/graphing/tracing/metrics 的任意组合，「只要 G 是 Grafana」。
- 大会规模：**350 余人、40 多场演讲**，第二天拆成云原生可观测性、IoT 实时分析、Grafana 本身三条深度 track。
- 云原生 track 中「把 dashboard 当代码」和「混沌工程实验可视化」两场最受关注，说明 2019 年初 Kubernetes + Prometheus 已是从业者的主战场。
- Graphite 与 Metrictank 的需求出乎主办方预期，Grafana Labs 明确表示会继续投入该团队并招人。

## 导读

这是 GrafanaCon LA 2019 的会后速览，篇幅不长，但信息密度很高：它是 v6.0 的正式发布现场记录，也是 LGTM 这套组合式可观测性理念第一次被公开讲清楚的地方。文章回答了三个问题——v6.0 到底带来了什么、Grafana Labs 对「可观测性栈」的立场是什么、以及现场听众真正关心什么。读完你能理解 v6.0 的四项能力为什么是放在一起发布的，也能看清 LGTM 与当时 OpenTelemetry 式「一套 SDK 通吃」路线的差别。

---

这座城市大概还没从奥斯卡的后劲里缓过来，但 2 月 25 日一大早，350 多位监控爱好者在洛杉矶市中心聚齐，拉开了 GrafanaCon 2019 的序幕。接下来两天里排了 40 多场演讲，其中包括 [Bloomberg](https://www.youtube.com/watch?v=9wrI2iwbP94) 和 [Tinder](https://www.youtube.com/watch?v=BdgT4cTjpjQ) 这类公司的 Grafana 终端用户故事。第二天的日程让与会者可以从多条深度 track 中选择，例如云原生可观测性、IoT 实时分析，以及 Grafana 本身（如何把它用到极致并做扩展）。

以下是本次大会的一些亮点与要点：

1. **Grafana v6.0 发布。** 这一版包含 [Explore](https://grafana.com/docs/features/explore/?pg=grafanacon-l-a-recap-grafana-6-0-lgtm-and-more&plcmt=in-text)——一个面向查询、用于临时数据探索与排障的新工作流；与 [Grafana Loki](https://grafana.com/loki?pg=grafanacon-l-a-recap-grafana-6-0-lgtm-and-more&plcmt=in-text) 这个新的开源日志聚合系统集成；[React 插件支持](https://grafana.com/docs/guides/whats-new-in-v6-0/?pg=grafanacon-l-a-recap-grafana-6-0-lgtm-and-more&plcmt=in-text#react-panels-query-editors)，让写插件更容易；以及对所有主流公有云监控栈的支持（Azure Monitor、Google Stackdriver、Amazon CloudWatch、Oracle Cloud monitoring）。「这个版本在用户中大受欢迎，他们喜欢新的 Explore 模式，也喜欢新的可视化切换能力，」Grafana Labs CGO 兼联合创始人 Torkel Ödegaard 说。「就个人而言，我对我们正在走的这条路非常兴奋——在把 Grafana 打造成现代平台这件事上已经取得了这么多进展，而接下来几个月我们会基于这些基础工作，以更快的节奏推出新功能与可视化。」

2. **LGTM 在我们看来前景很好。** Grafana Labs 团队揭晓了他们对 LGTM 的构想——一套完整、可组合的可观测性栈：「它代表 Loki、Grafana、Tracing 和 Metrics，」Grafana Labs 产品 VP Tom Wilkie 说，「但它同时也是 logging、graphing、tracing 和 metrics 的任意组合，只要 G 是 Grafana。作为一家公司，我们希望支持这些组合的所有形态，帮助用户找到适合自己的技术。」

3. **对 Kubernetes 与 [Prometheus](https://grafana.com/oss/prometheus/?pg=grafanacon-l-a-recap-grafana-6-0-lgtm-and-more&plcmt=in-text) 的兴趣高得惊人。** 第二天的云原生可观测性 track 包含了[可视化混沌工程实验](https://www.youtube.com/watch?v=Gua-QcdoivU&feature=youtu.be)与[把 dashboard 当作代码](https://www.youtube.com/watch?v=eXmjhK9phM0&feature=youtu.be)两场，Wilkie 报告说：「上座率超级高，问题质量很好，兴趣非常真实，能量也很足。」

4. **对 Graphite 与 MetricTank 的爱同样不少。** Wilkie 对与会者中 Graphite 和 MetricTank 内容的高需求印象深刻，并强调这个项目仍是 Grafana Labs 的重点。「我们仍在为那个团队投入、还在招新人加入那个团队，」他说，「而且我们有一些非常令人兴奋的东西即将推出！」

5. **社交配啤酒效果很好。** 第一晚的 v6.0 发布派对上有大量精酿啤酒，聊天一直持续到深夜。最重要的是，与同行在可观测性之路上交流，是这次大会真正的亮点。明年见！

错过了大会？[可以在这里看演讲视频](https://www.grafanacon.org/2019/videos)。

> 💡 **译注**：为什么 v6.0 要把 Explore、Loki 集成、React 插件、公有云监控栈这四件事打包在一个版本里发布？因为它们解决的是同一个结构性问题：Grafana 原本的模型是「先有数据源，再建 dashboard」，而 2019 年的现实是数据源爆炸（每家云厂商一套监控 API），且排障时必须跨指标与日志。Explore 给了「不建 dashboard 也能查」的入口，Loki 给了「日志也能被查」的数据面，React 插件让接入新云厂商的成本从「改核心代码」降到「写个前端组件」，公有云数据源则是把这条路径先自己走一遍做示范。四件事合起来的效果是：新增一种数据源不再需要动 Grafana 本体。顺带说一句 LGTM 的定位——它和 OpenTelemetry 那种「一套 SDK 统一采集」的思路不同，LGTM 不规定你怎么产生数据，只规定后端可以由哪几个开源组件自由拼装，所以 Wilkie 才会强调「任意组合、只要 G 是 Grafana」。

## 总结

- v6.0 的真正意义是「平台化」而不是「加了几个功能」：Explore 把临时查询从 dashboard 里独立出来，React 插件把扩展成本外部化，公有云数据源把「接入新后端」变成可复制的工作。判断一个 Grafana 版本是否分水岭，看的是扩展模型有没有变。
- LGTM 不是一款产品，而是一份「可组合」的立场声明。它的实用价值在于：你可以只用其中两块（比如 Grafana + Prometheus），也可以全上；代价是这套组合的运维复杂度要自己承担，Grafana Labs 只保证组件间的兼容与一致体验。
- 「Kubernetes + Prometheus 兴趣高得惊人」这条要放在 2019 年初的语境里读：那时云原生监控还没有事实标准，Cortex、Thanos、VictoriaMetrics 都在争长期存储的位置，Loki 刚在 KubeCon Seattle 发布。大会的热度是需求侧信号，不等于技术选型已定。
- Graphite / Metrictank 一段容易被跳过，但对存量用户很关键。它说明 Grafana Labs 没有为了推 Loki/Mimir 路线而放弃老后端——如果你的栈还是 Graphite，短期内不必担心被断供。
- 引用这类回顾文章时注意：文中所有「受欢迎」「上座率超级高」都是主办方的主观描述，没有量化数据；能当量化依据的只有 350 人、40+ 场、两天这三项。

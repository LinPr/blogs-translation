# GrafanaCONline 2021 第三天回顾：Grafana Tempo 深潜，以及 Grafana 如何撑起电商增长、NFT 平台扩展等

> 原文标题：GrafanaCONline 2021 Day 3 recap: Grafana Tempo deep dive, plus how Grafana helps grow e-commerce, scale NFT platforms, and more!
> 原文链接：https://grafana.com/blog/grafanaconline-2021-day-3-recap-grafana-tempo-deep-dive-plus-how-grafana-helps-grow-e-commerce-scale-nft-platforms-and-more/
> 发布日期：2021-06-16

---

## 核心要点

- Tempo 当时已跑到 **2M spans/s、后端存了 740 亿条 trace**，团队还把它效率提升了 4 倍，稳定性也有改善。
- Tempo 接下来的路线图有三件事：类 PromQL/LogQL 的原生查询语言搜索、exemplars 长期存储、service graph。
- Pernod Ricard 的电商栈是 30 个 Magento 站点、跨 4 个 AWS region、用 ECS 做容器编排，监控用 Grafana、日志用 Loki，业务预计到 2023 年增长 23%。
- Dapper Labs 从「三个开发者共用一台自建 Grafana」走到「每分钟 300 万指标写入 Cortex」，全部托管在 Grafana Cloud，业务规模涨了 100 倍而可观测性栈保持连续。
- 一场 lightning talk 给了 5 个提效方向：data links、可访问性、transformations、Tanka + mixins 部署、动态变量与 override。
- 大会还剩三天（到 6 月 17 日结束），结束后全部视频提供回放。

## 导读

这篇是 GrafanaCONline 2021 第三天的议程回顾，这一天的主题是「Tempo 讲技术，用户讲规模」。Tempo 那场给出了 2021 年年中这个追踪后端的真实水位——2M spans/s、740 亿条 trace、效率提升 4 倍，以及接下来要做原生搜索、exemplar 长期存储和 service graph；其余几场则是三个不同量级的使用者故事：一家酒业集团的 30 个 Magento 站点如何跨 4 个 region 做监控、一位硕士生如何用 Grafana 做空气质量预测、以及 Dapper Labs 如何把可观测性从零做到每分钟 300 万指标。读完你会知道 Tempo 1.0 之后的三个空缺、Grafana + Loki 在跨国电商里的分工方式，以及「业务涨 100 倍但监控栈不换」这件事为什么可行。

---

欢迎来到 GrafanaCONline 2021 的第二周！

还有三天的议程可以现场观看，[在这里注册](https://grafana.com/about/events/grafanacon/2021/?pg=blog&plcmt=in-text)即可。GrafanaCONline 于 6 月 17 日结束后，所有视频也都提供回放。

以下是你错过的 GrafanaCONline 第三天内容：

## [用 Grafana Tempo 做开源分布式追踪](https://grafana.com/go/grafanaconline/2021/grafana-tempo/?pg=blog&plcmt=in-text)

[Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 的 maintainer 们展示了自去年秋天 Tempo [发布](https://grafana.com/blog/2020/10/27/announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system/?pg=blog&plcmt=in-text)以来他们一直在做的事。首席软件工程师 Joe Elliott 概述了 Tempo 扩展得有多快：现在已经跑到 2M spans/s，后端存有 740 亿条 trace。团队还提升了稳定性，并把 Tempo 的效率提高了 4 倍。（更多内容见 [Tempo v1.0 发布博客](https://grafana.com/blog/2021/06/09/grafana-tempo-is-now-ga-with-the-release-of-v1.0/?pg=blog&plcmt=in-text)；想轻松上手 Tempo 可以用 Grafana Cloud，免费层就包含 50GB traces。[在这里注册免费试用](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=in-text)。）

随后软件工程师 Mario Rodriguez 讲了最新特性，包括 [Grafana Agent](https://grafana.com/blog/2020/03/18/introducing-grafana-cloud-agent-a-remote_write-focused-prometheus-agent-that-can-save-40-on-memory-usage/?pg=blog&plcmt=in-text) 如何嵌进追踪链路、autologging、从 span 生成指标，以及 tail sampling。软件工程师 Callum Styan 接着讲了 [exemplars 的现状](https://grafana.com/blog/2021/03/31/intro-to-exemplars-which-enable-grafana-tempos-distributed-tracing-at-massive-scale/?pg=blog&plcmt=in-text)，并演示了当前在 [Grafana Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=in-text) 里的 exemplar 查询流程。最后，高级软件工程师 Marty Disibio 预告了几个即将到来的 Tempo 特性：基于类似 PromQL 或 LogQL 那样功能完整的查询语言做原生搜索、exemplars 的长期存储，以及加入 service graph。

本场回放将[在这里提供](https://grafana.com/go/grafanaconline/2021/grafana-tempo/?pg=blog&plcmt=in-text)。

## [用 Grafana 和 Loki 监控全球电商 Magento 站点](https://grafana.com/go/grafanaconline/2021/ecommerce-grafana-loki/?pg=blog&plcmt=in-text)

葡萄酒与烈酒行业领导者 Pernod Ricard 已把电商业务扩展到全球 30 个 Magento 站点。他们的电商栈部署在 [AWS](https://grafana.com/blog/2020/12/15/announcing-amazon-managed-service-for-grafana/?pg=blog&plcmt=in-text) 上、跨四个不同 region，容器化并用 ECS 编排。[Grafana](https://grafana.com/oss/?pg=blog&plcmt=in-text) 与 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text) 用于监控和日志——更别提在业务预计到 2023 年增长 23% 的情况下让客户保持满意了。这场议程里，Pernod Ricard 的 IT 架构与创新负责人 Laurent Bel、IT 解决方案架构师 Hakim Rouatbi、数字商务 IT 经理 Tony Khosravi 揭开了他们基础设施的细节：先看整个栈的高层视图，再逐个深入组件，比如 CloudFront 实时日志流到 Loki、CloudWatch 监控与 Grafana 集成。

本场回放将[在这里提供](https://grafana.com/go/grafanaconline/2021/ecommerce-grafana-loki/?pg=blog&plcmt=in-text)。

## [用 Grafana 预测空气质量（与污染）](https://grafana.com/go/grafanaconline/2021/air-quality-grafana/?pg=blog&plcmt=in-text)

Jodie Barnsley 是英国 Leeds Beckett University 计算机科学与数学专业毕业生，她想用自己的硕士毕业项目在医疗健康领域做出一点影响。结果就是她那篇题为《Predictive Modelling for Air Quality in an Attempt to Help Those Vulnerable to Air Pollution》的论文——用英国传感器采集的原始实时空气质量数据，加上 [InfluxDB](https://grafana.com/docs/grafana/latest/datasources/influxdb/?pg=blog&plcmt=in-text) 和 Grafana，做出了对空气质量指数相当准确的预测。Jodie 现在是 Aire Logic Limited 的初级开发者，她讲了整套方法论，以及用 Grafana 做出的分析与预测 dashboard 如何帮她拿到了这些成果。

本场回放将[在这里提供](https://grafana.com/go/grafanaconline/2021/air-quality-grafana/?pg=blog&plcmt=in-text)。

## [闪电演讲：提升 Grafana 使用水平的 5 个快招](https://grafana.com/go/grafanaconline/2021/advanced-grafana/?pg=blog&plcmt=in-text)

在这场进阶议程里，Grafanistas 分享了各自的专长，帮你把 Grafana 用得更好。

- CTO 兼联合创始人 Anthony Woods 演示了如何用 data links 把 dashboard 连起来。
- 高级 UX 设计师 Oana Mangiurea 讲了 Grafana 为了让产品对所有用户更可访问所做的努力。
- 高级解决方案工程师 John O'Brien 梳理了[用 transformations](https://grafana.com/blog/2021/02/24/you-should-know-about-transformations-in-grafana/?pg=blog&plcmt=in-text)在数据被可视化之前做处理的各类用法。
- 专业服务总监 Alex Martin 演示了如何用 [Tanka](https://grafana.com/oss/tanka/?pg=blog&plcmt=in-text) 和 [mixins](https://grafana.com/blog/2018/09/13/everything-you-need-to-know-about-monitoring-mixins/?pg=blog&plcmt=in-text) 部署 Grafana。
- 高级解决方案工程师 Dave Schmid 教大家如何用动态变量、有价值的链接和强大的 override，把 dashboard 变成灵活可复用的作品。

本场回放将[在这里提供](https://grafana.com/go/grafanaconline/2021/advanced-grafana/?pg=blog&plcmt=in-text)。

## [精简高效监控机：任意规模下的 Grafana](https://grafana.com/go/grafanaconline/2021/dapper-labs-grafana-cloud/?pg=blog&plcmt=in-text)

Dapper Labs SRE 负责人 Andrew Burian 回顾了这家热门 NFT 公司如何把可观测性平台从零做到「封神」。从一台支撑三个开发者的自建 Grafana 起步，Dapper Labs 已经成长到每分钟 300 万指标流入 [Cortex](https://grafana.com/oss/cortex/?pg=blog&plcmt=in-text)。虽然公司的产品已经面目全非、业务涨了 100 倍带来监控需求的剧变，但它的可观测性栈全程保持一致：一直是 Grafana（后来陆续加了 Loki 做日志、Tempo 做追踪），并且全部托管在 Grafana Cloud 上。这场演讲讲了 Dapper Labs 今天如何监控自己的基础设施、这些年里哪些事本可以做得不一样，以及哪些事他们*绝不会*再做第二次。

本场回放将[在这里提供](https://grafana.com/go/grafanaconline/2021/dapper-labs-grafana-cloud/?pg=blog&plcmt=in-text)。

> 💡 **译注**：Tempo 把「效率提升 4 倍」和「2M spans/s」放在一起讲，是因为这两件事在追踪后端里是同一个问题的两面。Tempo 的写入路径几乎不做索引，只按 trace ID 哈希决定落到哪个块，所以吞吐主要取决于对象存储的写入带宽和压缩率；效率优化的着力点是把 span 按 trace ID 聚成整块、用 Parquet 列式编码压掉重复的 attribute 与 resource 字段。也正因为没有内容索引，2021 年的 Tempo 只能按 trace ID 查，Marty Disibio 预告的「类似 PromQL/LogQL 的原生搜索」实际上是在给这套轻索引架构补一层可选的内容检索——这就是后来 TraceQL 要解决的问题。

## 今天的议程

- [IoT in Grafana: Real-time streaming, new visualizations, and more, oh my!](https://grafana.com/go/grafanaconline/2021/grafana-iot/?pg=blog&plcmt=in-text)，PT 9:00 / ET 12:00 / UTC 16:00，讲者：Grafana Labs 应用副总裁 Ryan McKinley、软件工程师 Atif Ali
- [Easy DIY IoT projects with Grafana](https://grafana.com/go/grafanaconline/2021/diy-iot/?pg=blog&plcmt=in-text)，PT 9:45 / ET 12:45 / UTC 16:45，讲者：Grafana Labs 高级工程经理 Ed Welch、软件工程师 Ivana Huckova
- [Creating value through IoT train sensor data with Grafana](https://grafana.com/go/grafanaconline/2021/train-sensor-data/?pg=blog&plcmt=in-text)，PT 10:30 / ET 13:30 / UTC 17:30，讲者：Siemens Mobility 数字化开发与运营负责人 Martin Klimmek、Periscube 总监 Luke Tutuk
- [Using Grafana Cloud to drive manufacturing plant efficiency](https://grafana.com/go/grafanaconline/2021/plant-efficiency-grafana-cloud/?pg=blog&plcmt=in-text)，PT 10:55 / ET 13:55 / UTC 17:55，讲者：American Metal Processing 总裁 Grant Pinkos
- [Making environmental data open with Grafana dashboards](https://grafana.com/go/grafanaconline/2021/open-environmental-data/?pg=blog&plcmt=in-text)，PT 11:20 / ET 14:20 / UTC 18:20，讲者：Safecast 站点可靠性工程师 Mat Schaffer
- [Panel: Careers in open source](https://grafana.com/go/grafanaconline/2021/careers-open-source/?pg=blog&plcmt=in-text)，PT 11:45 / ET 14:45 / UTC 18:45，讲者：Grafana Labs 的 Sam Coren、Myrle Krantz、Uchechukwu Obasi、Vicky Lee、Goutham Veermachaneni

完整的 GrafanaCONline 2021 日程在[这里](https://grafana.com/about/events/grafanacon/2021/sessions/?pg=blog&plcmt=in-text)。

另外别忘了，大会期间你可以在 Slack 上与 Grafana 社区交流、获取 Grafana Labs 团队的最新动态。在[这里](https://slack.grafana.com/?pg=blog&plcmt=in-text)注册并加入 `#grafanaconline` 频道。

---

## 总结

- **Tempo 1.0 的强项是吞吐与成本，弱项是检索**：2M spans/s、740 亿条 trace、效率 4 倍提升，靠的是「只索引 trace ID + 对象存储里放 Parquet」这套轻索引设计；代价是 2021 年还只能按 ID 查，原生搜索、exemplar 长期存储、service graph 都还在路线图上。
- **exemplar 是 metrics 与 traces 之间的桥**：Callum Styan 讲 exemplar 现状并演示 Explore 里的查询流程，说明当时的使用方式是「从指标点跳到对应 trace」；而 exemplar 长期存储还没做，意味着这个跳转有时间窗口。
- **Pernod Ricard 的架构是一个可复制的跨国电商模板**：30 个站点、4 个 region、ECS 编排，Grafana 负责看指标、Loki 负责看日志，CloudFront 实时日志直接流进 Loki——把「边缘日志」和「中心可视化」解耦是这套方案的关键。
- **Dapper Labs 那场回答的是「监控栈能不能十年不换」**：业务涨 100 倍、产品彻底换掉，可观测性栈却从一台自建 Grafana 平滑过渡到 Grafana Cloud + Cortex + Loki + Tempo。一致性带来的好处是团队不用反复重建肌肉记忆。
- **lightning talk 的 5 条里，transformations 与 Tanka + mixins 最值得马上试**：前者决定你能不能在图上做正确的计算，后者决定部署能不能版本化、可复现。
- 一句话：第三天讲的是 Tempo 的能力边界，以及三个不同量级的团队如何用同一套 Grafana 栈承接各自规模。

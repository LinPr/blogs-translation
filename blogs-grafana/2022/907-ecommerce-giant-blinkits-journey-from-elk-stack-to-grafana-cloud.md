# 电商巨头 Blinkit 从 ELK Stack 迁移到 Grafana Cloud 的历程

> 原文标题：eCommerce giant Blinkit’s journey from ELK Stack to Grafana Cloud
> 原文链接：https://grafana.com/blog/ecommerce-giant-blinkits-journey-from-elk-stack-to-grafana-cloud/
> 发布日期：2022-04-23

---

## 核心要点

- Blinkit（原名 Grofers）承诺 10 分钟送达，但其自建 Elastic Stack 让团队“一半时间都在保证 ELK 别崩，并持续调优日志”，工程效率被基础设施拖住。
- 换用 Grafana Loki 后，全部应用日志汇入 Loki，规模达到**每月 60TB**；同期 Prometheus 在 AWS 上的 Kubernetes 环境中每月流入约 **150 万条指标**。
- 团队先自建 Loki，随后迅速迁到托管的 Grafana Cloud Logs，理由很直接：不想在日志系统上重犯自运维的错。
- 迁移后 Loki 不再只是日志库——在部分场景里它成为与 Prometheus 同等重要的**指标来源**，因为可以从日志中提取指标。
- Blinkit 把内部工具 Legend（`github.com/grofers/legend`）开源回馈社区，用于批量生成带预填指标与告警的 Grafana dashboard。
- 下一步是引入分布式追踪与 Grafana Tempo，并用 Grafana 分析 SLA/SLO 的告警与监控。

## 导读

一家做 10 分钟即时配送的电商，最怕的不是流量峰值，而是自己的日志系统在峰值时先崩。Blinkit 的工程经理 Viabhav Krishna 在这篇客户故事里复盘了这次迁移：为什么自建 ELK 会成为业务扩张的瓶颈、为什么选 Loki、为什么自建之后又转向托管，以及迁移完成后日志与指标如何在一个平台里打通。读完能拿到一个很具体的判断依据——当维护成本开始吃掉产品迭代时间时，换掉“能跑但很贵”的日志栈，往往比继续调优它更划算。

---

承诺：在 Blinkit 的移动应用上订购任何杂货与日用品，10 分钟内送到你家门口。

过程：用一套遗留的日志工具来实现这件事，非常困难。

对 Blinkit 来说——这家原名 Grofers、服务印度数百万消费者的即时配送服务商——当公司因为受欢迎而超高速扩张时，技术栈开始反过来干扰业务运营。

问题出在 Blinkit 现有的日志工具上：它跑在自管理的 Elastic Stack 版本上，正在阻碍开发者去改进购物体验、上线更多增强服务。

“相反，我们把一半时间花在确保 ELK Stack 一切正常运转、持续调优日志以免它崩掉上。”Blinkit 工程经理 Viabhav Krishna 说。

## 为客户成功选择 Grafana Loki

Krishna 意识到，这不是一个团队该有的运作方式，更不用说一家在激烈竞争中估值 10 亿美元的企业了。在考察了一批新的替代方案之后，Krishna 决定采用 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)，因为它是一个能轻松融入其环境的开源工具。

“Grafana Loki 是我们新的日志聚合系统，它存储并允许我们查询来自所有应用以及整个基础设施的日志，”Krishna 说，“它和我们的生态非常契合。”

这个团队此前已经在使用开源软件，例如用 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 做 dashboard，用 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 在 AWS 上的 Kubernetes 环境中每月流入约 150 万条指标。把 Grafana Loki 加入技术栈后，Blinkit 现在把所有应用日志都送进自己的 Loki 实例，日志数据量每月可达 60TB。

![Blinkit 内部的 Grafana 首页，用定制化的 stat 面板展示关键生产与应用数据](https://a-us.storyblok.com/f/1022730/a1eb1560ec/blinkit-grafana-cloud-case-study-dashboard.png)

*上图：Blinkit 内部的 Grafana 首页，用定制化的 stat 面板展示关键生产与应用数据。*

> 💡 **译注**：60TB/月这个量级之所以能靠 Loki 撑住，关键在于 Loki **不索引日志正文**，只为每条日志流索引一组标签（label）。索引体积因此与标签基数成正比、而不是与日志条数成正比，存储和查询成本都降了一个数量级；代价是查询时必须先用标签把范围收窄，`{app="x"} |= "error"` 这种“先过滤标签再暴力扫正文”的模式才快。这也解释了为什么下面团队会强调“Loki 里的日志也能被当作指标源”——真正被高效利用的是标签维度，而不是全文字段。

下图对比了迁移前后两套栈的关键差异：

![迁移前，日志采集、存储、分片与保留策略全部由团队自己维护，日志和指标分属两套系统；迁移后 Loki 以每月约 60TB 的规模托管在 Grafana Cloud Logs，与 Prometheus 指标在同一处查询，日志还能用 LogQL 派生指标。](/images/posts/grafana/907-ecommerce-giant-blinkits-journey-from-elk-stack-to-grafana-cloud/01-elk-vs-grafana-cloud.svg)

尽管团队最初用的是自建 Loki 实例，他们很快意识到不想重蹈覆辙。于是——除了为遗留系统继续使用 InfluxDB 和 AWS CloudWatch 之外——他们迅速迁移到了[托管的 Grafana Cloud Logs 服务](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，这现在让 Blinkit 能把指标和日志无缝整合在一个地方，并以新的、更有影响力的方式使用这些综合数据。

“在 Loki 和 Grafana 之间，你可以把日志和从日志里得到的指标放在一处，”Krishna 说，“在某些用例里，Grafana Loki 就是关键的监控工具，我们已经开始像依赖 Prometheus 一样，把 Loki 当作主要的指标来源之一。”

现在，Krishna 的团队可以把更多精力放在产品增强上，而不是维护日志环境。“因为 Grafana，我们能跑得更快。”Krishna 说。

## 借 Grafana 开源社区取胜

Krishna 说，无论问题多复杂，Grafana 开源社区和 Grafana Labs 总是随时可以提供帮助。

“Grafana 的开源成分让我们非常有动力，”Krishna 说，“我们很喜欢和社区互动。很容易看出 Grafana 投入了大量精力去建设和维护一个活跃的社区。我觉得这很酷。”

Blinkit 也开发了一个开源工具来反哺社区。这个名为 [Legend](https://github.com/grofers/legend) 的工具，让用户可以批量生成 Grafana dashboard，并自带预填的指标与告警配置。Krishna 最近在 Grafana Labs 的 [ObservabilityCon](https://grafana.com/go/observabilitycon/2020/always-enabled-monitoring-with-loki-prometheus-and-grafana/?pg=blog&plcmt=body-txt) 上对 Legend 做了深入讲解，可以点播观看。

> 💡 **译注**：Legend 解决的是 dashboard 的“复制粘贴税”：同一个应用要在 dev/staging/prod、多个服务、多个团队之间复制十几份几乎一样的看板，手改一次就要同步十几遍，指标名写错还会静默失效。用代码生成看板，本质上是把 dashboard 也纳入基础设施即代码的工作流——这也正是后来 Grafana 官方主推 Jsonnet 与自建 dashboard 仓库的原因。

## 有了 Grafana，Blinkit 的未来看起来很光明

Krishna 说，Blinkit 正在设想在 Grafana Stack 上加入分布式追踪与 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)。他也在用 Grafana 分析告警与监控相关的 SLA、SLO。

“Blinkit 对 Grafana Cloud 的未来感到兴奋，随着我们扩展规模、保持印度领先的即时配送平台地位，我们会继续拥抱它。”Krishna 说。

想了解 Blinkit 迁移到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 的全部细节，以及他们团队接下来的计划，请看[完整的成功案例](https://grafana.com/success/blinkit/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 和 dashboard 最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **换掉“能跑但很贵”的日志栈是这次迁移的核心判断**：当团队一半工时用于保 ELK 存活、另一半用于调优以免崩溃时，日志系统已经从资产变成负债。
- **量级不是靠加机器解决的**：60TB/月日志、150 万/月指标规模下，Loki 的“只索引标签、不索引正文”设计把存储与查询成本压到可接受区间，代价是查询必须先按标签收窄。
- **自建只是过渡**：Blinkit 自建 Loki 之后很快转向 Grafana Cloud Logs，说明“能自己跑”和“值得自己跑”是两件事，规模化之后托管省下的是持续的人力与调优成本。
- **日志与指标的边界被抹掉**：日志中提取指标后，Loki 在部分场景里成为与 Prometheus 同等重要的指标源，故障排查不必在两个系统间来回切换。
- **可复用的副产品**：Legend 把 dashboard 变成可生成、可复现的产物，这类工具化思路比一次迁移本身更有长期价值。

一句话概括：这次迁移真正省下的不是存储费，而是工程团队被基础设施吃掉的那一半时间。

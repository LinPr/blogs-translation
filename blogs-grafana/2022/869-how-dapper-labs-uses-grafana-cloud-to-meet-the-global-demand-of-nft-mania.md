# Dapper Labs 如何用 Grafana Cloud 扛住 NFT 热潮的全球流量

> 原文标题：How Dapper Labs uses Grafana Cloud to meet the global demand of NFT Mania
> 原文链接：https://grafana.com/blog/how-dapper-labs-uses-grafana-cloud-to-meet-the-global-demand-of-nft-mania/
> 发布日期：2022-03-04

---

## 核心要点

- Dapper Labs 的 SRE 团队用 6 个人支撑超过 100 人的工程组织，监控 **400 万以上活跃 series**，约合每分钟 1200 万个数据点。
- 可观测性栈从 2019 年搭起：Grafana Cloud 负责可视化与数据留存，PagerDuty 负责告警，Prometheus + Kubernetes + GCP 是最底层的监控对象。
- 日志走 Grafana Loki、trace 走 Grafana Tempo，所有可观测性数据统一从 Grafana Cloud 这一个入口进出。
- 最大的收益不是「看得更多」，而是**从被动救火变成主动发现**：现在他们能在 Google Cloud 官方公布故障之前收到告警。
- Grafana 在 Dapper Labs 有约 240 名活跃用户，包括产品经理；新人在入职 2–3 个月内就能给监控体系做出实质贡献。
- 下一步的重点是定义面向客户的 SLO，并用 Grafana Tempo 深挖 trace，避免「把自己淹在数据里」。

## 导读

这是一篇客户案例：一家区块链游戏公司（NBA Top Shot 的东家）在 NFT 热潮中把流量做成了全球规模，靠的是一套 6 人维护的可观测性栈。文章里最有价值的信息不是产品清单，而是几个可对照的数字与结论——400 万活跃 series、240 名活跃用户、告警早于云厂商公告。如果你正在论证「可观测性该由谁来做、做成什么形态」，这篇提供了一个相当有说服力的样本。

---

2021 年，数字艺术家 Beeple 创作的一幅 JPEG 拍出了[超过 6900 万美元](https://www.christies.com/features/monumental-collage-by-beeple-is-first-purely-digital-artwork-nft-to-come-to-auction-11510-7.aspx)的价格。自那以后，全世界对 NFT（non-fungible token，非同质化代币）的痴迷持续升温——这些代币代表着数字收藏品、艺术和媒体。

处在 NFT 世界最前沿的公司之一，是区块链游戏工作室 [Dapper Labs](https://www.dapperlabs.com/)。他们利用区块链打造令人上瘾的游戏（比如 [CryptoKitties](https://www.cryptokitties.co/)）、验证数字收藏品的真伪，并为体育明星和音乐艺人运营粉丝代币。他们的数字交易卡系统 [NBA Top Shot](https://nbatopshot.com/) 已经完成了大约 1900 万笔交易。

在「NFT 狂热」的氛围中，Dapper Labs 不得不超大规模扩张，以满足全球对加密收藏品的需求。公司的首席 SRE、兼 IT、安全与 SRE 团队的工程经理 Andrew Burian 很清楚：没有可观测性，公司不可能繁荣。于是在 2019 年，他搭建了一套可观测性栈，核心监控工具包括 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)、PagerDuty、[Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)、Kubernetes 和 Google Cloud Platform。

![Dapper Labs 的可观测性链路：Kubernetes on GCP 上的服务产出指标、日志和 trace，统一汇入 Grafana Cloud 做查询与留存，告警再由 PagerDuty 分发给 on-call。](/images/posts/grafana/869-how-dapper-labs-uses-grafana-cloud-to-meet-the-global-demand-of-nft-mania/01-stack.svg)

截至目前，Dapper Labs 的 SRE 团队监控着 400 万以上活跃 series，换算下来大约是每分钟 1200 万个数据点。日志用 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)、trace 用 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)，Dapper Labs 把所有可观测性数据都汇聚到 Grafana Cloud。

## 巨大的回报

对 Dapper Labs 来说，使用 Grafana Cloud 带来的好处是多方面的。

其一，它替 Burian 的团队省掉了数据留存方面的运维头疼事——现在他们既用 Grafana 做可视化，也用它处理数据仓库。省下来的时间让这个 6 人的可观测性小组（支撑着总人数超过 100 人的工程组织）能专注于更大的项目，而不必每隔几个月就操心维护和升级。

使用 Grafana 还让 Dapper Labs 的团队能做主动的问题排查。过去，客户发来性能问题报告时，监控往往还没发现任何异常。而用上现在的埋点之后，他们收到告警的速度非常快，甚至能在 Google Cloud 的故障被公开报道之前就发现它。

除了在告警和监控上更敏捷之外，Burian 说：「把能力交到各团队手里，是最好的一项成果，因为它会反哺我们做的其他所有事。生产力更高了，错误更少了。」

> 💡 **译注**：为什么「赋能团队」比「集中统一监控」更值钱？因为监控的瓶颈从来不是工具性能，而是**谁愿意改看板**。集中式团队永远排不满所有业务线的需求队列，业务团队只能等着；而把编辑权限放开后，改动成本从「提工单等两周」降到「自己动手十分钟」，看板才跟得上业务变化。前提是工具本身足够易用——这正是下一节要讲的。

## 团队层面的成功

Grafana 在 Dapper Labs 全公司被大量使用。Grafana 里大约有 240 名活跃用户，其中还包括想深入了解可观测性数据的项目与产品经理。公司有一种开放的编辑文化，工程师们随时可以进来调整看板。

甚至连新员工，也往往能在入职头两三个月内对监控配置做出有意义的贡献。

这得益于「Grafana 一眼看上去就很讨喜」，Burian 说，「想做一个难看的看板反而更难。」

## 展望未来

Burian 对 Dapper Labs 可观测性的整体愿景很简单：「真正的成功，是让我们的工具和可观测性去定义真正优秀的、面向客户的 SLO，做出真正有影响力的告警和监控，拿到我们需要的东西，而不是把自己淹在数据里。」他说。

Burian 对公司的监控现状「从没这么满意过」，并计划在未来几个月到几年里，用 Grafana Tempo 更深入地做 tracing。他补充道：「从这里开始只会越来越好。」

*想了解更多 Dapper Labs 的可观测性历程，请阅读他们的完整[成功案例](https://grafana.com/success/dapper-labs?pg=blog&plcmt=body-txt)，并按需点播 Andrew Burian 在 [GrafanaCONline 2021 上的演讲](https://grafana.com/go/grafanaconline/2021/dapper-labs-grafana-cloud/?pg=blog&plcmt=in-text)。*

## 总结

- **规模数字是这篇案例的锚点：** 400 万活跃 series、1200 万点/分钟、240 名活跃用户，由 6 个人维护——说明「小而精的可观测性小组 + 开放编辑」这套模式在超高速增长期是可行的。
- **留存与可视化合并到一处，省下的是运维节奏成本。** 不用每几个月升级、迁移、对账，团队才能把精力放到 SLO 这类真正产生价值的工作上。
- **告警快于云厂商公告**是主动监控的一个很好的验收标准：如果你的监控只能复述别人已经发布的故障，那它就还没到位。
- **易用性是文化的前提。** 「做一个难看的看板反而更难」这句玩笑背后是真实的设计取舍：门槛足够低，产品经理和新人才会真的去改看板。
- **下一步是 SLO 与 trace。** 数据量已经够多了，接下来的挑战从「收集」转向「筛选」——用 SLO 定义什么叫好，用 Tempo 定位为什么不好。

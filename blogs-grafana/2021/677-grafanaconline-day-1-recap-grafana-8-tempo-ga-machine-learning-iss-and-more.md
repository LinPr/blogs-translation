# GrafanaCONline 第一天回顾：Grafana 8、Tempo 正式发布、机器学习、国际空间站等

> 原文标题：GrafanaCONline Day 1 recap: Grafana 8, Tempo GA, machine learning, ISS, and more!
> 原文链接：https://grafana.com/blog/grafanaconline-day-1-recap-grafana-8-tempo-ga-machine-learning-iss-and-more/
> 发布日期：2021-06-10

---

## 核心要点

- Grafana 活跃安装量突破 75 万，这是 Raj Dutt 在开幕主题演讲里给出的第一个数字，也是整场大会的基调。
- Grafana 8.0 于 6 月 8 日发布，主打统一 Grafana 面板告警与 Prometheus 风格告警、实时流式（live streaming）和新的可视化。
- Grafana Tempo 1.0 正式 GA，被定位为「另一种思路的分布式追踪后端」——高效、可扩展、成本可控；Grafana Cloud 免费层即含 50GB traces。
- 机器学习被列为 Grafana 的下一条产品线：目标是做预测、自适应告警和自动化根因分析，当时还处在 private beta 的早期访问申请阶段。
- Ozark IC 的三个紫外探测器模块 2019 年 1 月随 MISSE 平台进驻国际空间站，从 2019 年 5 月到 2020 年 4 月共收回 270 多万个实时数据包，全部用 Grafana 做展示。
- GrafanaCONline 2021 持续到 6 月 17 日，共 30 多场线上议程，注册免费、结束后提供回放。

## 导读

这篇是 GrafanaCONline 2021 第一天的议程回顾，回答的是「开幕这天到底发布了什么、后面的议程还值不值得看」。结论很明确：Grafana 8.0 与 Tempo 1.0 是这一天的两个主角，前者把 Grafana 面板告警与 Prometheus 风格告警合并进同一套引擎，后者让「长期存 trace」在成本上变得可行；机器学习是下一个押注方向，但当天只到「可以申请早期访问」的程度。除了产品，这天还有两个反常规的分享：一位工程师用 Grafana 记录自己居家办公的作息，以及一台跑在国际空间站上的紫外探测器如何用 Grafana 做实时展示。读完你会知道大会剩下的议程里哪几场值得排进日历，以及 Grafana 在 2021 年年中的产品边界在哪。

---

[GrafanaCONline 2021](https://grafana.com/about/events/grafanacon/2021/?pg=blog&plcmt=in-text) 已经开幕！接下来两周有 30 多场线上议程，内容从全新的 [Grafana 8.0](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/?pg=blog&plcmt=in-text) 版本演示，到围绕 [Grafana](https://grafana.com/about/events/grafanacon/2021/workshops/?pg=blog&plcmt=in-text)、[Prometheus](https://grafana.com/about/events/grafanacon/2021/training/?pg=blog&plcmt=in-text)、[Loki](https://grafana.com/go/webinar/grafanaconline-introtoloki-workshop-june14/?pg=blog&plcmt=in-text) 和 [Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 的技术深潜，再到各家公司在可观测性、IoT、科学研究和商业智能里怎么用 Grafana 的第一手经验。

GrafanaCONline 2021 将持续到 6 月 17 日。[注册](https://grafana.com/about/events/grafanacon/2021/?pg=blog&plcmt=in-text)（免费！）即可现场观看，或注册后在大会结束后按需访问全部回放。

以下是你错过的 GrafanaCONline 2021 第一天内容：

## [开幕主题演讲](https://grafana.com/go/grafanaconline/2021/keynote/?pg=blog&plcmt=in-text)

Grafana Labs CEO 兼联合创始人 Raj Dutt 开场先报了一个数字：Grafana 至今已有超过 75 万活跃安装。他也回顾了[过去一年的高光时刻](https://grafana.com/blog/2020/12/21/grafana-2020-year-in-review/?pg=grafanaconline-day-1-recap-grafana-8-tempo-ga-machine-learning-iss-and-more&plcmt=in-text)，其中包括推出分布式追踪后端 [Grafana Tempo](https://grafana.com/go/webinar/getting-started-with-tracing-and-grafana-tempo/?pg=blog&plcmt=in-text)、为 [Grafana Cloud](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=grafanaconline-day-1-recap-grafana-8-tempo-ga-machine-learning-iss-and-more&plcmt=in-text) 推出永久免费套餐，以及宣布[与 AWS 的合作](https://grafana.com/blog/2020/12/15/announcing-amazon-managed-service-for-grafana/?pg=grafanaconline-day-1-recap-grafana-8-tempo-ga-machine-learning-iss-and-more&plcmt=in-text)。

Grafana Labs CGO 兼联合创始人 Torkel Ödegaard 介绍了 [Grafana 8.0](https://grafana.com/get/?pg=blog&plcmt=in-text)，并提前展示了改进后的可视化、实时流式能力，以及把 Prometheus 告警与 Grafana 告警统一起来的告警系统重构。

Grafana Labs 产品副总裁 Tom Wilkie 宣布 Grafana Tempo 1.0 发布。Tempo 是 Grafana Labs 对分布式追踪「另一种思路」的实现：高效、可扩展、成本可控。（想试试 Tempo？[注册](https://grafana.com/signup/?pg=blog&plcmt=in-text) Grafana Cloud 免费试用，其中的 Grafana Cloud Traces 服务包含 50GB traces。）

Grafana Labs CTO 兼联合创始人 Anthony Woods 强调了开源在 Grafana 版图里的分量，并讲到公司如何在「把 OSS 做大」与「为客户开发企业版功能」之间维持微妙的平衡。随后 Grafana Labs 客户体验副总裁 Roshni Sondhi 带大家过了一遍成功案例，既有开源重度用户，也有 Grafana Enterprise 的客户。

最后 Raj 回到台上，与 Salesforce 首席可用性官 Darryn Dieken、云管理高级总监 Frances Zhao-Perez 聊可用性、文化以及适应能力——这些因素在疫情期间对客户变得尤为关键。

主题演讲（包括完整的 Salesforce 访谈）在大会结束后会[在这里提供回放](https://grafana.com/go/grafanaconline/2021/keynote/?pg=blog&plcmt=in-text)。

## [封城期间 Grafana 讲给我的居家办公习惯](https://grafana.com/go/grafanaconline/2021/grafana-wfh-habits/?pg=blog&plcmt=in-text)

远程办公的生活到底长什么样？Financial Times 首席工程师 Nayani Shetty 想知道答案，于是她用 [Grafana](https://grafana.com/?pg=blog&plcmt=in-text) 和 [Graphite](https://grafana.com/oss/graphite/?pg=blog&plcmt=in-text) 记录了自己在疫情期间的日常：多久起身休息一次、喝了多少水、被迫开了多少场会。Shetty 展示了她用几个简单的 IoT 设备采集全天指标搭出来的 Grafana dashboard，并解释了这些看板如何帮她改善居家办公习惯——以及避免倦怠。

本场回放将[在这里提供](https://grafana.com/go/grafanaconline/2021/grafana-wfh-habits/?pg=blog&plcmt=in-text)。

## [Grafana Labs 机器学习的未来](https://grafana.com/go/grafanaconline/2021/machine-learning/?pg=blog&plcmt=in-text)

Grafana Labs 杰出工程师 Dan Cech 与高级软件工程师 Chris Marchbanks 讨论了 Grafana 里的机器学习如何帮我们做出更高级的预测与自适应告警、自动化根因分析，最终更好地理解我们的系统。这场议程重点讲了 Grafana 团队如何把 AI/ML 落地成给用户的新工具，用来更好地理解指标、产出高质量的预测和动态告警。你可以[申请 Grafana Machine Learning 功能的早期访问](https://go2.grafana.com/ml-private-beta-interest/?pg=blog&plcmt=in-text)。

本场回放将[在这里提供](https://grafana.com/go/grafanaconline/2021/machine-learning/?pg=blog&plcmt=in-text)。

## [太空中的一年：用 Grafana 分析国际空间站上的紫外传感器](https://grafana.com/go/grafanaconline/2021/year-in-space-iss/?pg=blog&plcmt=in-text)

2019 年，Grafana 迈出了「人类的一小步、监控行业的一大步」。Ozark IC 总裁兼 CEO Matt Francis 分享了三个 Ozark IC 紫外（UV）探测器模块如何在 2019 年 1 月通过 [Alpha Space Test & Research Alliance 的 MISSE 平台](https://www.alphaspace.com/)装上国际空间站（ISS）。从 2019 年 5 月实验启动，到 2020 年 4 月实验为随 SpaceX 最后一枚初代 Dragon 飞船返回而停机，地面共收到超过 270 万个实时数据包。为了梳理并理解这个紫外探测项目涌来的海量信息，Ozark IC 为此专门搭了一套基于 Grafana 的实时信息展示系统。Francis 展示了这些定制 dashboard（还带实时视频流！），并聊了公司怎么把 Grafana 用在从尖端太空模块到财务、IT 基础设施这类接地气的场景里。

本场回放将[在这里提供](https://grafana.com/go/grafanaconline/2021/year-in-space-iss/?pg=blog&plcmt=in-text)。

> 💡 **译注**：Tempo 之所以能喊出「成本可控」，关键在它的设计取舍：它只索引 trace ID（以及少量检索维度），把 span 数据原样以 Parquet 落到对象存储，查询时先按 ID 定位文件再整块读回。这套「索引极轻、数据靠对象存储」的思路意味着存储成本随容量线性增长，而不是随标签基数爆炸——这是它能对 Grafana Cloud 免费层承诺 50GB traces 的底气，也是它当时还不支持按内容搜索 trace 的原因（按内容搜索要等后面的 TraceQL）。

## 别错过今天的议程

- [Grafana 8.0 深潜](https://grafana.com/go/grafanaconline/2021/grafana-8/?pg=blog&plcmt=in-text)，PT 9:00 / ET 12:00 / UTC 16:00，讲者：Grafana Labs 的 Alex Martin、Vardan Torosyan、Tania Batieva
- [插件展示：打造可观测性的单一视图](https://grafana.com/go/grafanaconline/2021/plugins/single-pane-of-glass-observability/?pg=blog&plcmt=in-text)，PT 9:45 / ET 12:45 / UTC 16:45，讲者：Grafana Labs 的 Christine Wang、Scott Lepper、Kevin Minehart、Stephanie Closson，以及 Volkov Labs 创始人 Mikhail Volkov
- [Prometheus 与 Cortex 的创新节奏](https://grafana.com/go/grafanaconline/2021/prometheus-cortex/?pg=blog&plcmt=in-text)，PT 10:30 / ET 13:30 / UTC 17:30，讲者：Grafana Labs 的 Goutham Veeramacheneni、Suraj Nath、Russ DuBrock、Jacob Plicque III、Christian Simon
- [Robinhood 如何用 Grafana Enterprise Metrics 把时序规模从 1 亿扩到 7 亿](https://grafana.com/go/grafanaconline/2021/robinhood-gem/?pg=blog&plcmt=in-text)，PT 11:15 / ET 14:15 / UTC 18:15，讲者：Robinhood 工程经理 Austin McKinley、软件工程师 Stanley Kwong
- [Prometheus + Grafana：用数据和可视化回答 Roblox 的常见问题](https://grafana.com/go/grafanaconline/2021/prometheus-grafana-roblox/?pg=blog&plcmt=in-text)，PT 11:40 / ET 14:40 / UTC 18:40，讲者：Roblox 首席流量工程师 Adam Mills

完整的 GrafanaCONline 2021 日程在[这里](https://grafana.com/about/events/grafanacon/2021/sessions/?pg=blog&plcmt=in-text)。

另外别忘了，大会期间你可以在 Slack 上与 Grafana 社区交流、获取 Grafana Labs 团队的最新动态。在[这里](https://slack.grafana.com/?pg=blog&plcmt=in-text)注册并加入 `#grafanaconline` 频道。

---

## 总结

- **第一天真正的发布只有两个**：Grafana 8.0 与 Tempo 1.0。前者是「统一告警 + 实时流 + 新面板」的一次大版本，后者是追踪后端从技术预览走向 GA，两者共同构成 2021 年年中 Grafana 可观测性栈的骨架。
- **75 万活跃安装是这场大会的底气**：这个数字支撑了后面「OSS 与企业版如何平衡」的讨论——开源负责扩大用户面，企业版负责把规模化的需求（细粒度权限、reporting、长期存储）变现。
- **机器学习当天还只是个方向**：Dan Cech 与 Chris Marchbanks 讲的是预测、自适应告警、自动化根因分析这些目标，落地方式是 private beta 早期访问，不要按「已可用的功能」来理解。
- **空间站那场是这个系列里最好的「规模之外」案例**：270 万个数据包、三个 UV 模块、一套自建的 Grafana 实时展示系统，说明 Grafana 的适用边界是「任何有时间和数值的地方」，而不是「只有互联网公司」。
- 一句话：第一天把 2021 年下半年的产品主线讲完了，剩下的议程都是在给这条主线补细节。

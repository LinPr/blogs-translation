# 2400 万美元融资对 Grafana 开源社区意味着什么

> 原文标题：What $24 Million Means for Our Open Source Community
> 原文链接：https://grafana.com/blog/what-24-million-means-for-our-open-source-community/
> 发布日期：2019-10-25

---

## 核心要点

- Grafana Labs 完成 2400 万美元 A 轮融资，官方给出的用途明确落在开源社区投入上，而不是转向闭源或纯 SaaS 路线。
- 公司把产品愿景定义为「开放、可组合的可观测性平台」：把 logs、metrics、traces 三大支柱收进同一个体验，Grafana 居中做统一入口。
- 这一路线的关键承诺是「用户自选工具组合」——保留已有后端，只把消费层统一，作者称这是行业首创。
- 除 Grafana 本体，公司已自建 Metrictank、Grafana Loki，并重度参与 Graphite、Prometheus、Cortex，开源不是营销话术而是资产结构。
- 同期补进三位高管：Douglas Hanna（COO）、Dave Kranowitz（全球销售 VP）、Ryan McKinley（应用 VP，此前是 Grafana 社区最大贡献者之一）。

## 导读

这篇是 Grafana Labs 在 2019 年 10 月 24 日宣布 2400 万美元 A 轮融资后，面向开源社区写的一份「钱怎么花、路线会不会变」的说明。文章回答的核心疑问很直接：拿了 VC 的钱，开源项目会不会被收进闭源产品里？作者的答案是反向的——融资是为了加大对开源和社区的投入，同时把 logs/metrics/traces 三合一的可组合可观测性平台往前推。读完你能拿到这次融资的定性判断、产品愿景的具体所指（可组合、Grafana 居中），以及随融资到位的高管阵容。

---

今天早上，[我们宣布 Grafana Labs 已完成 2400 万美元 A 轮融资](https://grafana.com/about/press/2019-10-24-grafana-closes-series-a/?pg=what-24-million-means-for-our-open-source-community&plcmt=in-text)。下面说说这对我们的开源社区意味着什么。

我们这家公司是[五年前成立的](https://grafana.com/blog/2019/10/04/grafana-labs-at-5-how-we-got-here-and-where-were-going/?pg=what-24-million-means-for-our-open-source-community&plcmt=in-text)，初衷是加速 Grafana 项目的采用，同时在它周围建立起一门可持续的生意，而反过来，这门生意又能支撑社区。自那以后，我们在开源世界里进一步扩张，做出了 [Metrictank](https://github.com/grafana/metrictank) 和 [Grafana Loki](https://github.com/grafana/loki)，并对 [Graphite](https://github.com/graphite-project)、[Prometheus](https://github.com/prometheus)、[Cortex](https://github.com/cortexproject/cortex) 等项目有大量贡献。我们的业务始终以开源原则为指导，把社区放在最前面。

有了这笔融资，我们承诺向开源社区投入更多。这与我们推进自身愿景是同一条路：构建一个开放、可组合的可观测性平台，把[可观测性的三大支柱](https://grafana.com/blog/2019/10/21/whats-next-for-observability/?pg=what-24-million-means-for-our-open-source-community&plcmt=in-text)——logs、metrics、traces——汇聚到同一个体验里，让 Grafana 处在中心。这样用户就能挑选自己最喜欢的可观测性工具组合，把它们全部带进同一个 UX——按作者的说法，这是行业里第一次有人这么做。

> 💡 **译注**：这里的「可组合」（composable）是整段的关键。它意味着 Grafana Labs 不要求用户把数据搬进自家存储，而是让 Grafana 去适配用户已有的 Prometheus、Graphite、Loki、Elasticsearch 等数据源——统一的是查询与展示层，不是存储层。这也解释了为什么后面那句「行业首创」值得强调：2019 年主流的 APM/可观测性厂商卖的是端到端的一体机，数据必须进它的库。

简而言之，我们一边守住自己的根，一边重新想象什么是可能的。

为了达成这些目标，我们引入了几位关键成员：首席运营官（COO）Douglas Hanna、全球销售副总裁 Dave Kranowitz、应用副总裁 Ryan McKinley。

你可能认得 Ryan，他是 Grafana 项目最大的社区贡献者。接下来他负责帮助社区用 Grafana 构建超出传统 IT 场景的解决方案。

今天，我们的全球社区由数百万最终用户和数千名开发者组成。我们很自豪，已经把 Grafana Labs 建成了一门可持续的开源生意。所以，虽然我们并不需要融资，但能把钱更多地投向我们一直以来最看重的东西——社区，以及真正改变游戏规则的技术——这件事让我们很兴奋。

## 总结

- 融资规模与时间点：2400 万美元 A 轮，2019-10-24 宣布。文章本身不谈估值与投资方，只谈资金用途，所以别把它当作财务披露来读。
- 战略定位是「开放 + 可组合」：Grafana 做统一的可视化与查询入口，logs/metrics/traces 三种信号各用各自后端，这与「一体化 APM」是两种产品哲学。
- 判断一家开源公司会不会变味的观察点，是它把钱花在社区/上游项目还是花在闭源功能上；这篇文章给出的承诺是前者，但承诺需要后续几年的 release 来验证。
- 2019 年这个时间点上，Loki 还是 v0.4.0 阶段的早期项目，Metrictank/Cortex 也远未成熟——「三支柱统一体验」在当时是路线图，不是已交付的产品。

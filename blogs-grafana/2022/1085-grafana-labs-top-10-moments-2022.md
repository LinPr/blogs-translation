# Grafana Labs 的 2022：年度十大时刻

> 原文标题：Grafana Labs in 2022: Top 10 moments of the year
> 原文链接：https://grafana.com/blog/grafana-labs-top-10-moments-2022/
> 发布日期：2022-12-28

---

## 核心要点

- Grafana 活跃实例数在 2022 年突破 **100 万**；距 Torkel Ödegaard 2013 年 12 月的首次提交已近九年。
- 一年内新增**四个开源项目**：Grafana Mimir（3 月，可扩到 10 亿指标）、Grafana Phlare（ObservabilityCON 现场公布，持续 profiling 后端）、Grafana Faro（前端应用可观测性 Web SDK）、Grafana OnCall（面向开发者的 on-call 管理）。
- **Grafana 9.0** 以改善用户体验为主轴：新的导航与搜索、command palette、Prometheus 与 Loki 查询构建器、可视化建议，以及改版 heatmap、增强 geomap、新增 candlestick 面板。
- 4 月完成 **2.4 亿美元 D 轮**融资，由新加坡主权基金 GIC 领投，红杉、Coatue、Lightspeed、Lead Edge 跟投，J.P. Morgan 作为新投资方加入。
- 用 Grafana 跑 Doom（「Doomfana」）：半分辨率 100x160 下产生 **256 条活跃时间序列**（每色一条）、**16,000 个数据点**，以约 **30 帧/秒**渲染。
- 年底团队规模超过 **850 名 Grafanista**；5 月在加拿大 Whistler 的 Grafanafest 聚集了 600 多人，来自 40 多个国家。

## 导读

这是一篇年度盘点，但它的信息密度不在「十件事」本身，而在于十件事共同勾出的形状：开源项目扩到四条产品线（指标、日志、profiling、前端、on-call），Grafana 9.0 把「用得顺手」当成主要交付目标，社区活动从线上回到线下，公司在 D 轮后继续扩张。文中还夹着一个纯技术趣味项目——用 time series 面板和 Grafana Live 把 Doom 渲染进仪表盘，它的数字（256 条序列、30 帧/秒）反而最直观地说明了 Grafana 的刷新能力边界。读完你能快速建立「2022 年 Grafana 生态补了哪些洞」的图景。

---

2022 年对 Grafana Labs 来说是格外突出的一年，理由超过一百万个（Grafana 实例也是！）。下面是我们挑出的十大发布、产品、公司里程碑与重大公告。

## 1. 庆祝超过 100 万个活跃 Grafana 实例

当 Torkel Ödegaard 在 2013 年 12 月用第一次提交[发起 Grafana 开源项目](https://grafana.com/blog/2019/10/04/grafana-labs-at-5-how-we-got-here-and-where-were-going/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)时，「我的目标是让时间序列数据能为更广泛的受众所用，」他说。

将近九年、无数次提交之后，Grafana 在今年迎来一个重要的里程碑：现在全世界有[超过 100 万个活跃 Grafana 实例](https://grafana.com/blog/2022/11/23/grafana-crosses-1-million-mark-for-active-instances/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)！

我们感谢整个 Grafana 社区，所以想对所有用户、贡献者和客户简单说一句：Thanks a million！

## 2. 发布四个新的开源项目

「开源一直是我们所做一切的核心，未来也会继续如此，」Grafana Labs CEO 兼联合创始人 Raj Dutt 在 [GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt) 上说。今年有四个新的 OSS 项目加入 Grafana Labs 大家庭：

- [Grafana Mimir](https://github.com/grafana/mimir) 于 3 月推出，是世界上最易扩展、性能最好的开源时间序列数据库。Mimir 让你可以[扩展到 10 亿指标](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)甚至更多，同时具备简化的部署、高可用、多租户、持久化存储和极快的查询性能。想了解更多，请读我们的 [Grafana Mimir 发布博客](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)。

- [Grafana Phlare](https://github.com/grafana/phlare) 在 [ObservabilityCON 的台上](https://youtu.be/zahpIfxNeCA?t=3293)公开，是用于持续 profiling 数据的新的水平可扩展、高可用开源后端。我们还为 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 引入了新的[火焰图面板（flame graph panel）](https://grafana.com/docs/grafana/next/panels-visualizations/visualizations/flame-graph/?pg=blog&plcmt=body-txt)，用于可视化 profiling 数据。想了解更多，请读我们的 [Grafana Phlare 发布博客](https://grafana.com/blog/2022/11/02/announcing-grafana-phlare-oss-continuous-profiling-database/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)。

- [Grafana Faro](https://github.com/grafana/faro-web-sdk) 是我们用于前端应用可观测性的新开源项目。该项目以一个高度可配置的 Web SDK 起步，为 Web 应用插桩以捕获可观测性信号。这些前端遥测随后可以与后端和基础设施数据关联，实现无缝的全栈可观测性。想了解更多，请读我们的 [Grafana Faro 发布博客](https://grafana.com/blog/2022/11/02/introducing-grafana-faro-oss-application-observability/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)。

- [Grafana OnCall](https://github.com/grafana/oncall) 是一个开源 on-call 管理系统，特点是更简洁的工作流和为开发者量身定制的界面。对于因安全要求、敏感数据的法律问题、网络连通性受限等原因无法部署云端方案的用户，现在你可以自行安装、管理和维护自己的 OnCall 实例。请读我们的 [Grafana OnCall 发布博客](https://grafana.com/blog/2022/06/14/introducing-grafana-oncall-oss-open-source/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)。

## 3. 发布 Grafana 9.0

Grafana 9.0 的主要着眼点是[改善用户体验](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)，让可观测性和数据可视化对每个人都更简单、更容易上手。

除了对导航、搜索引擎和 UI 的大幅改进（你好，[command palette](https://grafana.com/blog/2022/06/22/new-in-grafana-9-introducing-the-command-palette/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)！），我们还推出了 [Prometheus 查询构建器](https://grafana.com/blog/2022/07/18/new-in-grafana-9-the-prometheus-query-builder-makes-writing-promql-queries-easier/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)和 [Grafana Loki 查询构建器](https://grafana.com/blog/2022/07/05/new-in-grafana-9-the-grafana-loki-query-builder-makes-writing-logql-queries-easier/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)，并引入了可视化建议，让查询和可视化数据变得简单。

自然也有新的可视化，让你的仪表盘更有吸引力、更动态，包括更新版的 [heatmap](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/heatmap/?pg=blog&plcmt=body-txt)、增强的 [geomap](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/geomap/?pg=blog&plcmt=body-txt)、新的 [candlestick 面板](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/candlestick/?pg=blog&plcmt=body-txt)等等。

另外，我们还展示了 Grafana 的另一个绝佳用例：用它来呈现一场 GrafanaCONline 演示！观看我们的「[Deep dive into Grafana 9](https://grafana.com/go/grafanaconline/2022/grafana-9-deep-dive/?pg=blog&plcmt=body-txt)」场次点播，可以看到 Grafana 9.0 各项功能的演示。

你也可以查看我们的 [Grafana 博客文章](https://grafana.com/tags/grafana/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)和 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)，了解全年发布的小版本和新功能。

## 4. 完成 2.4 亿美元 D 轮融资

4 月，Grafana Labs 完成了 2.4 亿美元的 D 轮融资，这是一个远超金额本身意义的重大里程碑。

D 轮由新加坡主权财富基金 GIC 领投，它此前就是我们的投资方；红杉资本（Sequoia Capital）、Coatue、Lightspeed Venture Partners 和 Lead Edge Capital 也都参与了本轮——此时距我们完成 [C 轮](https://grafana.com/about/press/2021/08/24/grafana-labs-raises-220m-to-accelerate-global-adoption-and-development-of-open-source-visualization-and-observability-platform/?pg=blog&plcmt=body-txt)仅七个月。

这一轮还标志着 J.P. Morgan 成为投资方。JPMorgan Chase 的工程师长期活跃在 Grafana 开源社区，2018 年该公司成为 Grafana Labs 客户。此后我们的关系早已超出典型的供应商关系，实现了真正的协作，这也促成了我们在 2020 年[入选 JPMorgan Chase 创新名人堂（Hall of Innovation）](https://grafana.com/about/press/2020/12/02/grafana-labs-inducted-into-jpmorgan-chase-hall-of-innovation/?pg=blog&plcmt=body-txt)。

有了这笔资金，我们计划继续交付产品路线图、发布有影响力的开源软件、把新能力推向市场，而最重要的是：倾听社区和客户的声音来推动创新。

更多细节请查看我们的 [D 轮投资博客](https://grafana.com/blog/2022/04/06/grafana-labs-series-d/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)和[新闻稿](https://grafana.com/about/press/2022/04/06/grafana-labs-announces-240-million-investment-round-led-by-gic-and-welcomes-new-investor-j.p.-morgan/?pg=blog&plcmt=body-txt)。

## 5. 回答了那个关键问题：Grafana 能跑 Doom 吗

它起初只是一个简单的黑客松项目——后来长成了[一篇病毒式传播的博客](https://grafana.com/blog/2022/03/31/can-grafana-run-doom/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)，成为我们 2022 年最受欢迎的故事之一。

三位 Grafanista 变身猎魔人，用[时间序列面板](https://grafana.com/docs/grafana/v8.5/visualizations/time-series/?pg=blog&plcmt=body-txt)和 [Grafana Live 流式特性](https://grafana.com/docs/grafana/v8.5/live/?pg=blog&plcmt=body-txt)把 Grafana 变成了热门第一人称射击游戏 Doom 的游戏界面。光是在半分辨率模式（100x160）下，团队的项目就产生了 256 条活跃时间序列（每种颜色一条）、16,000 个数据点，以约每秒 30 帧渲染。

你也可以在[半分辨率](https://play.grafana.org/d/ePolu9Lnk/doom-half-resolution)或[全分辨率](https://play.grafana.org/d/pcRk_9Lnz/doom-full-resolution)下体验「Doomfana」。代码可以在 [Doomfana GitHub 仓库](https://github.com/grafana/doom-datasource)里看到。

> 💡 **译注**：这个项目看着是玩梗，实际是一次极端的刷新压力测试。Grafana 的 time series 面板并不是为「以 30fps 持续更新几百条序列」设计的，能做到说明 Grafana Live 的流式推送通道、面板重绘、以及后端数据源查询在这一量级下没有成为瓶颈。这也解释了为什么它值得进年度盘点：它是用最直白的方式展示渲染管线的上限，比任何 benchmark 图都直观。

## 6. 推出「Grafana's Big Tent」播客

今年春天，我们邀请所有人走进[「Grafana's Big Tent」](https://bigtent.fm/)——这档[新播客](https://grafana.com/blog/2022/04/04/welcome-to-grafanas-big-tent-a-podcast-about-people-community-tech-and-tools-around-observability/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)聊的是可观测性周边的人、社区、技术与工具。

「Grafana's Big Tent」第一季由文化副总裁 Matt Toback、工程总监 Mat Ryer 和技术副总裁 Tom Wilkie 主持，话题覆盖面很广，包括[日志](https://grafana.com/blog/2022/05/16/all-things-logs-best-practices-for-logging-and-grafana-loki/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)、[持续 profiling](https://grafana.com/blog/2022/07/08/how-continuous-profiling-can-help-track-resource-usage-reduce-latencies-and-more/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)、[有效的可观测性策略](https://grafana.com/blog/2022/06/02/observability-strategies-that-work-and-some-that-dont/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)，甚至还有烹饪里的五大母酱。（听过「[What even is observability?](https://grafana.com/blog/2022/07/01/what-is-observability-best-practices-key-metrics-methodologies-and-more/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)」你就懂了。）他们还与来自 Lego Group、Parca、GitLab 等公司的可观测性专家坐下来聊天，围绕可观测性展开坦诚、有深度又有趣的对话。

你可以在 [Apple Podcasts](https://podcasts.apple.com/us/podcast/grafanas-big-tent/id1616725129) 和 [Spotify](https://open.spotify.com/show/3beQvS8to0rYs1gxOnPrfD?si=bf046f54fe214615) 上收听「Grafana's Big Tent」的全部节目。

## 7. 重新举办线下社区活动

从去年夏天开始，我们带着 Grafana LGTM 技术栈上路了。我们的 Grafana Labs 专家在芝加哥、伦敦、巴黎、旧金山湾区、圣保罗、悉尼和墨尔本等地举办的 GrafanaLive 活动上，与数百位社区成员、用户和客户面对面交流。

随后在纽约现场，我们聚集起开源可观测性社区，首次线下举办 [ObservabilityCON](https://grafana.com/about/events/observabilitycon/2022/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)。「能重新做线下[活动]真的太好了，」Grafana Labs CEO 兼联合创始人 Raj Dutt 在开场主题演讲中说。「那种能量是真的无可替代……我们非常高兴能这样做。」

## 8. 入选 Forbes Cloud 100 等榜单

我们要感谢~~奥斯卡~~社区……

我们非常高兴在 2022 年 Forbes Cloud 100 榜单上排名第 37 位，该榜单表彰杰出的私营云公司。Grafana Labs 还进入了 Enterprise Tech 30 榜单——这是一个让创业社区识别并认可企业技术领域最有前途公司的平台；同时 Grafana 入选了 InfoWorld 的最佳开源项目榜单。

但最让我们自豪的荣誉之一，是入选 Forbes 2022 年美国最佳创业雇主（America's Best Startup Employers）榜单。「没有什么——*绝对没有什么*——是这个团队不能一起做到的，」Grafana Labs CEO 兼联合创始人 Raj Dutt 在一次全员会上说，并称整个公司「全是聪明人，全是心血」。

## 9. 宣布战略合作

10 月，Grafana Labs [宣布与 Isovalent 合作](https://grafana.com/about/press/2022/10/24/grafana-labs-partners-with-isovalent-to-bring-best-in-class-grafana-observability-to-ciliums-service-connectivity-on-kubernetes/?pg=blog&plcmt=body-txt)。Isovalent 是 Cilium 的创建者，这次合作让平台团队和应用团队能借助 Grafana 开源可观测性技术栈，深入洞察 Kubernetes 上运行应用的连通性、安全与性能。Grafana Labs 近期参与 [Isovalent 的 B 轮融资](https://www.prnewswire.com/news-releases/isovalent-raises-40m-series-b-as-cilium-and-ebpf-transform-cloud-native-service-connectivity-and-security-301619134.html)，也启动了一些联合工程计划。双方已经构建出[强有力的方案](https://grafana.com/blog/2022/10/24/grafana-and-cilium-deep-ebpf-powered-observability-for-kubernetes-and-cloud-native-infrastructure/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)：用 Cilium 的连通性可观测性数据配合 Grafana Labs 的 LGTM 开源可观测性技术栈，来观察云原生应用之间连接的健壮性与性能。11 月，我们又在 Grafana Cloud 中推出了新的 [Cilium Enterprise 集成](https://grafana.com/blog/2022/11/17/introducing-the-cilium-enterprise-integration-in-grafana-cloud-for-kubernetes-network-monitoring/?pg=grafana-labs-top-10-moments-2022&plcmt=in-text)。

我们还宣布与 Google Cloud 合作，通过与 Google Distributed Cloud Hosted 集成，让高度安全的云工作负载相关的运维数据具备可观测性。这一新合作让 Google Cloud 客户可以轻松用 Grafana Labs 的开源技术观察其云工作负载，包括用 Grafana 做可视化、用 Grafana Loki 做日志聚合。想了解更多，请看我们[近期的新闻稿](https://grafana.com/about/press/2022/11/15/grafana-labs-announces-partnership-with-google-cloud-to-advance-observability-for-highly-secure-cloud-workloads/?pg=blog&plcmt=body-txt)。

## 10. 团队规模超过 850 名 Grafanista（还在增长）

Gra 家族在壮大！

5 月，Grafana Labs 在加拿大不列颠哥伦比亚省的 Whistler 聚集了 600 多名 Grafanista，举办 Grafanafest——这是我们首次全公司范围地庆祝产品背后的人。作为一家 remote-first 公司，我们深知线下连接的价值，也很高兴接待了来自 40 多个国家、覆盖组织内所有部门的 Grafana Labs 员工。我们建立联系、滑雪、跳舞，还穿了*超多* Grafana 周边。

我们也一直在扩充团队。2022 年收尾时，Grafanista 已超过 850 名——而我们还在招人。到 Grafana Labs 的[招聘页面](https://grafana.com/about/careers/?pg=blog&plcmt=body-txt)看看开放职位，新年加入我们吧！

那么 2023 年要怎么超越这一年呢？我们迫不及待想知道。

*我们很想听听你的可观测性实践！请填写我们简短易答的[可观测性问卷](https://grafana-labs.typeform.com/to/XrMYhMhP)。所有回答都会匿名，你也在帮社区更好地理解可观测性的现状。*

---

## 总结

- **2022 年是 Grafana 生态「补齐信号类型」的一年。** Mimir 强化指标、Phlare 补上持续 profiling、Faro 补上前端、OnCall 补上响应环节；配合原有的 Loki（日志）与 Tempo（追踪），LGTM 栈的边界基本闭合。
- **Grafana 9.0 的取向值得注意：主目标不是新功能，而是可用性。** 导航、搜索、查询构建器、可视化建议，都是降低「写对一条查询」的门槛——这通常是产品从「专家工具」走向「团队默认工具」的信号。
- **规模数字是最好记的部分**：100 万活跃实例、10 亿指标、2.4 亿美元 D 轮、850+ 员工、Doomfana 的 256 条序列 / 16,000 点 / 30fps。这些数字彼此独立，但共同说明同一件事：用户基数与工程投入在同一量级上增长。
- **合作方向指向 Kubernetes 网络可观测性**：与 Isovalent/Cilium 的合作把 eBPF 层的连通性数据接进 LGTM 栈，这是「基础设施层信号」与「应用层信号」在同一个后端里关联的典型路径。
- **这是一篇公司视角的盘点**，选材与排序带有明显的产品叙事意图（先社区规模、再开源、再产品、再融资、再文化）。读它适合建立年度脉络，不适合当作技术决策依据——具体能力边界仍需回到各项目的发布博客与文档。

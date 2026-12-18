# 2023 年的 Grafana dashboard：年度难忘用例

> 原文标题：Grafana dashboards in 2023: Memorable use cases of the year
> 原文链接：https://grafana.com/blog/grafana-dashboards-in-2023-memorable-use-cases-of-the-year/
> 发布日期：2023-12-28

---


## 核心要点

- 最终结果是数据中心空调能耗降低 19%，折算成同比的二氧化碳排放减少 7%
- 2023 年间，我们社区成员 —— 公司内外都有 —— 分享了一些令人惊叹的职业与个人项目，包括 Grafana 如何帮他们成功发射一枚火箭、减少碳排放，甚至帮助平衡国家电网
- Grafana 在 6 月满十岁，我们的庆祝方式之一是发起首届 Golden Grot Awards，用来突出社区创造的精彩 Grafana dashboard
- %3Aquality(90)%2F&w=3840&q=75)
- 制项目包括：可视化家用暖炉随时间运行情况、在使用 3D 打印机时监控空气质量，以及追踪一栋滨水住宅的温湿度

## 导读

随着 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 用户数量逐年增长，人们使用 [Grafana dashboard](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=body-txt) 的理由也越发多样。2023 年间，我们社区成员 —— 公司内外都有 —— 分享了一些令人惊叹的职业与个人项目，包括 Grafana 如何帮他们成功发射一枚火箭、减少碳排放，甚至帮助平衡国家电网。让我们一起回顾今年见过的最难忘的一些 dashboard：（全文分 4 个小节展开。）

---

## 获奖者

Grafana 在 6 月满十岁，我们的庆祝方式之一是发起首届 [Golden Grot Awards](https://grafana.com/about/events/grafanacon/2023/golden-grot-awards/?pg=blog&plcmt=body-txt)，用来突出社区创造的精彩 Grafana dashboard。但这并不是今年唯一与 dashboard 相关的胜利：3 月，一支在测试与发射期间把 Grafana 用作可视化工具的 UCLA 火箭工程团队，在一场业余火箭竞赛中拿下最高奖 —— 并在这个过程中打破了世界纪录。

### [监控能源基础设施](https://grafana.com/blog/2023/06/15/meet-our-golden-grot-awards-grand-prize-winners/?pg=blog&plcmt=body-txt)

Golden Grot Awards 有两个大奖得主，个人 dashboard 类别的奖颁给了荷兰 Erasmus 经济学院的研究生 Nicky Sonnemans。他用一个[监控欧洲能源基础设施现状](https://grafana.sonnem.nl/d/uCV3CiPVz/european-energy-infastructure-golden-grot?orgId=2https://grafana.sonnem.nl/d/uCV3CiPVz/european-energy-infastructure-golden-grot?orgId=2)的 dashboard 打动了评委 —— 具体包括天然气储量的当前与历史信息、欧洲范围内的天然气物理流量、发电情况以及能源价格。Sonnemans 之所以做这个 dashboard，是因为他想把能源数据可视化在一个集中的地方，从而能实时轻松发现任何异常并收到必要的告警。「我的主要动机，」他补充说，「是展示 Grafana 可以当作商业智能工具来用，而不只是用于技术监控和服务器监控。」

%3Aquality(90)%2F&w=3840&q=75)

### [解决工作中的可观测性问题](https://grafana.com/blog/2023/06/15/meet-our-golden-grot-awards-grand-prize-winners/?pg=blog&plcmt=body-txt)

今年 Golden Grot Awards 专业 dashboard 类别的获奖者是 Raymond Sowden —— 南非约翰内斯堡的一位 IT 专业人士。他是 RadixTrie PTY LTD 的 CNC 团队负责人，专精 Oracle 的 JD Edwards EnterpriseOne ERP（JDE）。他制作这个获奖 dashboard 的初衷是解决工作中的一个大可观测性问题：「当时没有一块单一的玻璃面板（single pane of glass）来监控 JDE，所以我们的 dashboard 提供了对 JDE 整体健康与性能无与伦比的洞察。」他说，一个重大时刻是当他们能够同时看到后端和前端正在发生什么时：「那时我们知道，我们做出了特别的东西。」

Raymond 的 dashboard 提供了系统健康的高层概览，但各个 widget 链接到许多包含更多技术数据的详细 dashboard。它被公司内部的 JDE 技术人员使用，也被客户的技术人员使用，甚至一直用到高管层。「通过提供实时洞察与指标，我们减少了日常检查、日常报表等人工工作。」他说。

%3Aquality(90)%2F&w=3840&q=75)

### [在火箭发射期间提供数据可见性](https://grafana.com/blog/2023/04/21/how-grafana-helped-a-rocket-engineering-team-break-a-world-record/?pg=blog&plcmt=body-txt)

在一篇讲述赢得 [Dollar Per Foot Challenge](https://friendsofamateurrocketry.org/dpf-challenge/)、并创下液体火箭最高飞行高度大学世界纪录的博文中，大学生兼软件工程师 Philip Do 讲述了他和 [Rocket Project at UCLA](http://rocketproject.seas.ucla.edu/) 的队友如何越来越依赖 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 来开展工作。「借助我们的 dashboard，我们能在测试与发射的关键阶段快速可视化数据，并监控潜在的硬件问题。」他说。

%3Aquality(90)%2F&w=3840&q=75)

## 家里的项目

Grafana Labs 坚信工作与生活的平衡，但当你已经如此熟悉一个 Grafana dashboard 可以多么醒目、多么信息丰富之后，很难抵挡在家也做一个来监控东西的冲动。我们在 2023 年介绍的 Grafanista 自制项目包括：[可视化家用暖炉随时间运行情况](https://grafana.com/blog/2023/05/19/monitoring-a-furnace-with-home-assistant-prometheus-and-grafana/?pg=blog&plcmt=body-txt)、在使用 3D 打印机时[监控空气质量](https://grafana.com/blog/2023/02/15/breathing-easy-with-grafana-dashboards-and-3d-printing/?pg=blog&plcmt=body-txt)，以及[追踪一栋滨水住宅的温湿度](https://grafana.com/blog/2023/10/23/monitor-temperature-and-humidity-with-grafana-and-raspberry-pi/?pg=blog&plcmt=body-txt)。还有一个监控 [Plex Media Server](https://www.plex.tv/your-media/) 的项目，由[三位来自内部 homelab Slack 频道的 Grafanista 在一次 hackathon 中完成](https://grafana.com/blog/2023/04/28/plexporters-energize-how-we-monitor-plex-with-grafana/?pg=blog&plcmt=body-txt)。

另一个值得一说的家庭项目来自公司外部：[GrafanaCON 2023](https://grafana.com/about/events/grafanacon/2023/?pg=grafana-dashboards-in-2023-memorable-use-cases-of-the-year&plcmt=in-text) 上，Toyota Racing Development 高级 DevOps 工程师 Kyle Shelton 做了一场分享，讲述他如何把工作中的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 经验带回家，用 Grafana Cloud Free [监控自己为铁人三项做的训练](https://grafana.com/about/events/grafanacon/2023/session/triathlon-training-with-prometheus-python-grafana-cloud/?pg=blog&plcmt=body-txt)。

### [从任何地方监控泳池水位](https://grafana.com/blog/2023/08/14/how-to-monitor-pool-water-levels-from-anywhere-with-grafana/?pg=blog&plcmt=body-txt)

高级解决方案工程师 Brian LeBlanc 做了一个 Grafana dashboard 来跟踪自家泳池的水位。这给了他安心感，让他能放心去度 10 天假，而不必过度担心泳池水泵可能损坏（更换成本：1,000 美元）。在一篇[博文](https://grafana.com/blog/2023/08/14/how-to-monitor-pool-water-levels-from-anywhere-with-grafana/?pg=blog&plcmt=body-txt)中，他讲解了自己如何搭建这套系统：一台叫 [Pool Sentry](https://www.rola-chem.com/m-3000-pool-sentry/) 的机械装置、一个 [LinkTap G2S](https://www.link-tap.com/)（他接在花园水管上的 IoT 智能水控制器），以及一个 [Tempest 气象站](https://weatherflow.com/tempest-home-weather-system/)。他用 Docker 运行在 GitHub 上找到的一个 [exporter](https://github.com/nalbury/tempest-exporter)，把数据导出到 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)，后者再把指标数据远程写入由 Grafana Mimir 驱动的 [Grafana Cloud Metrics](https://grafana.com/products/cloud/metrics/?pg=grafana-dashboards-in-2023-memorable-use-cases-of-the-year&plcmt=in-text)。他解释说：「Tempest exporter 从 Tempest Cloud 拉取数据。我本地运行的 Prometheus 实例再抓取这些数据并发布到 Grafana Cloud Metrics，这样我就能在 Grafana Cloud 中可视化它。」结果就是，他说：「我能把两个 IoT 设备的数据汇聚到一块玻璃面板上，用来评估用水量、降雨量与环境温度。」

这个项目在不止一个意义上成功了：「作为新加入的 Grafanista，它给了我一些真实的用例，让我在学习我们的产品时有了个人投入。」他说，「而且在我和家人度假期间，它运行得完美无瑕。」

%3Aquality(90)%2F&w=3840&q=75)

## 环境、气候与能源消耗

今年许多出彩的 dashboard 都是出于环保使命而做的。一位 Grafana Labs 客户借助 Grafana 来降低自身对环境的影响。另一个用例中，我们了解到 Grafana Cloud 在一场能源危机中扮演了关键角色。我们还发现一位 Grafana Labs 工程师曾把 Grafana 用在一套可持续农业系统里。（彩蛋：看看[一支北极科考队](https://www.victronenergy.com/blog/2023/01/13/the-changing-climate-of-the-arctic-data-livestream/)如何用 Grafana 可视化气象站数据。）

### [降低数据中心碳排放](https://grafana.com/blog/2023/10/02/reducing-data-center-carbon-emissions-with-hardware-sentry-grafana-and-opentelemetry/?pg=blog&plcmt=body-txt)

[Sentry Software](https://www.sentrysoftware.com/) 是 IT 监控软件 Hardware Sentry 的开发商，其业务的很大一部分依赖把数据中心维持在最佳温度 —— 这项工作会影响公司的整体碳足迹。

最近，Sentry Software 踏上了一段旅程：通过调节其巴黎主数据中心的用电量来降低碳足迹。通过采用开放标准和 Grafana Labs 技术，他们开发了一套[带 Grafana dashboard 的监控系统](https://grafana.com/grafana/dashboards/17229-hardware-sentry-site/?pg=blog&plcmt=body-txt)，更高效地监控用电。最终结果是数据中心空调能耗降低 19%，折算成同比的二氧化碳排放减少 7%。

最棒的部分？由于整套监控系统都建立在开源方案与开放标准之上，任何人都可以复制这家公司的成功。「这个故事可以变成你的故事，而且你不需要复杂的企业级方案。」Sentry Software CEO Bertrand Martin 在一场 [GrafanaCON 2023 演讲](https://grafana.com/about/events/grafanacon/2023/session/grafana-opentelemetry-to-reduce-electricity-usage-at-sentry-software/?pg=blog&plcmt=body-txt)中说。

%3Aquality(90)%2F&w=3840&q=75)

### [平衡法国的电网](https://grafana.com/blog/2023/10/20/how-flexcity-used-grafana-cloud-to-help-balance-the-national-power-grid-in-france/?pg=blog&plcmt=body-txt)

去年冬天，电力灵活性领域的市场领导者 Flexcity 面对一个前所未有的挑战：在笼罩欧洲的大范围能源危机中，帮助法国电网运营商 [RTE](https://www.rte-france.com/en/home) 稳定法国国家电网。随着公司因这些努力登上新闻头条，Flexcity 的技术团队把帮助法国度过那段格外艰难时期的功劳归于 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)。借助 Grafana dashboard，Flexcity 团队能实时跟踪客户的能耗指标 —— 反过来，这帮助他们在电网最需要的关键时刻削减了数 GWh（吉瓦时）的电力。

「当我们收到电网运营商的请求时，我们用 Grafana dashboard 实时查看客户群的能源与电力消耗及生产水平。」Flexcity CTO [Mathias Deshayes](https://www.linkedin.com/in/mathias-deshayes-aa2654105/) 说，「我们在客户站点安装小盒子，每四秒把他们的用电量发送到我们的平台并显示在 Grafana 里。所以在 Grafana 中我们能看到整个组合的汇总，并在 activation 期间跟随用电变化 —— activation 就是电网运营商要求某个设备上调或下调功率以帮助平衡电网的时刻。」

%3Aquality(90)%2F&w=3840&q=75)

### [照看一座小农场](https://grafana.com/blog/2023/03/20/from-fish-tanks-to-data-banks-finding-grafana-on-a-farm/?pg=blog&plcmt=body-txt)

在加入 Grafana Labs 之前，高级解决方案工程师 Chris Wilkes 建造并经营过一座养鱼场 —— 严格说是鱼菜共生农场。（鱼菜共生把水产养殖 —— 也就是养鱼 —— 与水培 —— 在液体介质中种菜 —— 结合起来。）Wilkes 当时是个新手农民，他承认刚开始时出了不少岔子。例如有一次，夜间鼓风机故障，他所有的鱼都死了。

在深入 IoT 世界之后，「农场里每一台机械都装上了微控制器。」他说。随着时间推移，农场里逐渐演化出一套控制与监控系统，他用 PubNub 查询所有板子，再把数据倒进运行在中央服务器（一个放在集装箱里的旧笔记本）上的 PostgreSQL 数据库。当他偶然遇到 Grafana 时，他说，「就像走出黑暗的洞穴、走进光明。」

Wilkes 经营那座农场大约五年。「Grafana 的监控能力在我管理和改进耕作技术方面发挥了重要作用。」他说。他还说，自己计划某天重回农业 —— 带着更进阶的 Grafana 技能，以及对可持续性的热情。「我们需要改变种植食物的体系，尤其是在食物稀缺且不确定的地方。」

%3Aquality(90)%2F&w=3840&q=75)

## 意料之外的地方

我们已经习惯了 Grafana dashboard 在意想不到的地方出现，但今年有两个尤其让我们印象深刻。

### The Ocean Race

参赛者在这场全球帆船赛中环游世界，这意味着他们需要全天候监控包括 GPS 位置、风速、气温与水温在内的数据。代表德国参赛的 [Team Malizia](https://www.theoceanrace.com/en/teams/team-malizia) 分享了帮他们在这场长达六个月的艰苦旅程中跟踪进度的 [Grafana dashboard](https://exocet.cloud/grafana/d/bsbc_7MGx/malizia-public-dashboard-the-ocean-race?orgId=15)。The Ocean Race 总部在监控整场赛事时，也展示了一些令人印象深刻的 Grafana dashboard。

### Call of Duty

Grafana dashboard 在现实世界中的例子并不新鲜，但它们同样出现在虚拟世界里。下图来自电子游戏 Call of Duty: Modern Warfare 2。

「了解 Grafana 的人一眼就能看出，那玩意儿长得极像 Grafana —— 从仪表盘的样式、配色方案，到它的每一个细节，都明显是 Grafana。」Grafana Labs CEO 兼联合创始人 Raj Dutt 在 [GrafanaCON 2023 主题演讲](https://grafana.com/about/events/grafanacon/2023/session/keynote-grafana-10/?pg=blog&plcmt=body-txt)中说，「所以不管 Activision 里那位 Grafana 粉丝是谁、是谁负责这个的，谢谢你！我们全体向你致敬。」

我们期待 2024 年看到更多令人惊艳的 dashboard！

下图把这一年提到的用例按「谁在做 / 解决什么问题 / 用到了什么」三列摊开：

```
  ┌──────────────────┬────────────────────────┬─────────────────────┐
  │ 使用者            │ 解决的问题              │ 关键组件             │
  ├──────────────────┼────────────────────────┼─────────────────────┤
  │ Nicky Sonnemans  │ 欧洲能源基础设施现状     │ Grafana（BI 用法）   │
  │ Raymond Sowden   │ JDE ERP 缺少单一视图     │ 概览 + 下钻 dashboard│
  │ UCLA Rocket      │ 发射期间硬件状态可见性   │ Grafana 实时可视化   │
  │ Brian LeBlanc    │ 度假时泳池水位           │ Pool Sentry +        │
  │                  │                        │ LinkTap + Tempest    │
  │                  │                        │ → Prometheus → Cloud │
  │ Sentry Software  │ 数据中心空调能耗         │ OTel + Grafana       │
  │ Flexcity         │ 电网实时平衡             │ Grafana Cloud 实时   │
  │ Chris Wilkes     │ 鱼菜共生农场监控         │ PubNub → PostgreSQL  │
  │                  │                        │ → Grafana            │
  └──────────────────┴────────────────────────┴─────────────────────┘
```

值得注意的是，这些项目的数据规模差异极大 —— 从一个人家里的泳池到一国的电网 —— 但用的都是同一套「采集 → 存储 → 可视化」结构。

> 💡 **译注**：文中反复出现的 **single pane of glass**（单一玻璃面板）是可观测性领域的常用比喻，指把来自多个系统、多个数据源的信息汇聚到一个统一界面上，避免在多个工具之间来回切换。Raymond Sowden 的获奖理由正是「JDE 缺少这样一块面板」，而 Brian LeBlanc 的泳池项目也是把两个 IoT 设备的数据汇到一处 —— 两者在需求本质上完全一致。

*想把你的 Grafana 故事和 dashboard 分享给社区？写信给我们：* *[stories@grafana.com](mailto:stories@grafana.com)**。*

---

## 总结

**关键结论**

- 最终结果是数据中心空调能耗降低 19%，折算成同比的二氧化碳排放减少 7%
- 2023 年间，我们社区成员 —— 公司内外都有 —— 分享了一些令人惊叹的职业与个人项目，包括 Grafana 如何帮他们成功发射一枚火箭、减少碳排放，甚至帮助平衡国家电网
- Grafana 在 6 月满十岁，我们的庆祝方式之一是发起首届 Golden Grot Awards，用来突出社区创造的精彩 Grafana dashboard

**行文脉络**

- 获奖者
- 家里的项目
- 环境、气候与能源消耗
- 意料之外的地方

*（本段由正文结构与核心要点自动整理。）*

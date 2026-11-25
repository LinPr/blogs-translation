# GrafanaCON 2024：点播场次现已上线！

> 原文标题：GrafanaCON 2024: On-demand sessions are now available!
> 原文链接：https://grafana.com/blog/grafanacon-2024-on-demand-sessions-are-now-available/
> 发布日期：2024-04-26

---


## 核心要点

- CERN 数据中心同时也是全球最大计算网格 WLCG 的核心层，连接来自 42 个国家的 170 多个站点，累计算力约 140 万个计算核心
- 1 月 19 日，日本成为第五个实现月球着陆的国家——而 Grafana 就在现场！
- Grafana Loki 于 2018 年底在西雅图举行的 KubeCon + CloudNativeCon 上公布，五年之后，这个广受欢迎的日志项目发布了 3.0 版本
- 4 月 9 日至 10 日，我们在阿姆斯特丹举办了年度 GrafanaCON 大会
- 今天，我们很高兴地宣布 GrafanaCON 2024 的场次已上线点播！

## 导读

4 月 9 日至 10 日，我们在阿姆斯特丹举办了年度 GrafanaCON 大会。这场 [GrafanaCON 2024](https://grafana.com/about/events/grafanacon/2024/?pg=blog&plcmt=body-txt) 聚焦 Grafana 及其庞大开源生态的一切，议程排得满满当当：连续两天技术演讲与用户成功故事，展现了社区成员使用 Grafana 的各种令人惊叹的方式。（全文分 2 个小节展开。）

---

今天，我们很高兴地宣布 GrafanaCON 2024 的场次已上线点播！如果你没能亲临这场门票售罄的现场活动，现在可以舒舒服服待在家里，补看所有最新发布、OSS 更新与鼓舞人心的社区用例。

下面我们重点介绍几场可以立刻开始观看的 GrafanaCON 2024 点播场次。想看活动完整的点播清单，请访问 [GrafanaCON 2024 网站](https://grafana.com/about/events/grafanacon/2024/?pg=blog&plcmt=body-txt)。

## 来自 Grafana Labs 团队

在 GrafanaCON 2024 上，Grafana Labs 团队成员介绍了我们 OSS 项目的最新进展，以及推进你可观测性策略的最佳实践与洞见。部分点播场次包括：

### [GrafanaCON 2024 开幕主题演讲](https://grafana.com/about/events/grafanacon/2024/keynote-grafana-11/?pg=blog&plcmt=body-txt)

Grafana Labs CEO 兼联合创始人 Raj Dutt 公布 Golden Grot 社区 Dashboard 大奖的获奖者，我们工程团队的成员则围绕开源可观测性项目做出一系列激动人心的发布。最后，Grafana 的创造者 Torkel Ödegaard 揭晓 Grafana 11 的新特性。

### [隆重推出 Grafana Alloy：OTel Collector 的一个发行版](https://grafana.com/about/events/grafanacon/2024/introducing-otel-collector-distribution-grafana-alloy/?pg=blog&plcmt=body-txt)

向 Grafana Alloy 打个招呼！作为 OpenTelemetry Collector 的 Grafana Labs 发行版，它汇聚了 OTel 与 Prometheus 各自最优秀的部分，提供真正优化的混合体验——与 Grafana Cloud 搭配时尤其如此。Grafana Alloy 用 component 来构建用于遥测采集、处理与投递的可观测性 pipeline。在这场演讲中，高级软件工程师 Matt Durham 与 Paschalis Tsilias 深入讲解 Alloy 及其配置语言的核心概念，探索它新的调试能力，并演示如何迁移到 Grafana Alloy。他们还讨论了 Grafana Alloy 在 OpenTelemetry 版图中的定位、它作为 collector 的角色，以及如何用它在你现有基础设施之外并行采集 OTel signal。你将学到如何用受支持的 OTel component 构建 OTel 原生与混合 pipeline。

### [Grafana 11 深入解析](https://grafana.com/about/events/grafanacon/2024/grafana-11-deep-dive/?pg=blog&plcmt=body-txt)

在这场演讲中，你将深入了解 Grafana 11 为何能让你更好地连接数据、以美观而实用的方式可视化、与他人分享，并对事件做出响应。除了概述 Grafana 11 的新特性，这场演讲还演示了我们最喜欢的一些功能。

对运维 Grafana 的人来说，产品总监 Mitch Seaman 与工程总监 Mihaela Maior 会说明 Grafana 11 如何帮你：

- 让新团队快速上手，
- 大规模管理 dashboard 与 alert，
- 管理升级、安全与更大的环境。

开源开发者也会学到开发和发布应用、data source 与 panel 的新方法，用它们扩展 Grafana 来支撑各种用途。

### [五年之后，Loki 走向 3.0](https://grafana.com/about/events/grafanacon/2024/loki-3.0-release-otel-support-bloom-filter/?pg=blog&plcmt=body-txt)

Grafana Loki 于 2018 年底在西雅图举行的 KubeCon + CloudNativeCon 上公布，五年之后，这个广受欢迎的日志项目发布了 3.0 版本。在这场演讲中，Loki maintainer Owen Diehl 讨论了这次大版本发布的亮点——原生 OTel 支持、bloom filter 查询加速等等——以及未来方向：让 Loki 成为面向所有人的更通用的工具，具备更高扩展性、更低的用户可见复杂度与更低的成本。

### [开源 Grafana App Platform 用户指南](https://grafana.com/about/events/grafanacon/2024/grafana-app-platform-introduction/?pg=blog&plcmt=body-txt)

基于构建与运行 SLO app 的经验，Grafana Labs 推出了开源 Grafana App Platform，帮助开发者创建与 Grafana 紧密集成的类似复杂应用。在这场演讲中，杰出工程师 Ryan McKinley 与高级软件工程师 Stephanie Hingtgen 演示了该 app platform 的主要功能，包括对象与 API 的 schema 与版本化、对象存储、对象 watch、对象 admission control 以及 as-code 能力。

## 来自社区

用户的声音是任何一场 GrafanaCON 的基石。今年，社区成员登台分享了他们如何用 Grafana 及其庞大开源生态完成一些迷人、富有创意、甚至（字面意义上）星际的用例。部分 GrafanaCON 2024 用户故事点播包括：

### [CERN 如何用 Grafana 与 Mimir 监控全球最大的计算网格](https://grafana.com/about/events/grafanacon/2024/cern-monitors-largest-computing-grid-with-grafana-and-mimir/?pg=blog&plcmt=body-txt)

欧洲核子研究中心（CERN）或许因作为大型强子对撞机（LHC）所在地而闻名——它每天产生约 1 PB 数据——但很少有人了解支撑这台惊人机器运转的计算基础设施。CERN 拥有自己的数据中心，用于收集来自各实验的数据并提供给全球物理学家使用。CERN 数据中心同时也是全球最大计算网格 WLCG 的核心层，连接来自 42 个国家的 170 多个站点，累计算力约 140 万个计算核心。在这场演讲中，CERN 计算工程师 Nikolay Tsvetkov 概述了 CERN Monitoring Service，以及它如何利用 Grafana 与 Mimir 把关键监控信息最有效地交付给 IT 服务经理与 WLCG 专家。

### [太空中的 Grafana：实时监控日本 SLIM 月球着陆器](https://grafana.com/about/events/grafanacon/2024/grafana-used-to-monitor-japan-slim-moon-lander/?pg=blog&plcmt=body-txt)

1 月 19 日，日本成为第五个实现月球着陆的国家——而 Grafana 就在现场！在这场演讲中，JAXA 副高级研究员 Satoshi Nakahira 概述了 ISAS 空间科学任务与 SLIM 月球着陆器，并讨论团队如何用 Grafana 构建该航天机构用于科学卫星与探测器的实时状态监控系统，包括 SLIM 月球着陆器运行中的实施情况与实际数据。

### [Planted 如何用 Grafana 的统一视图加速扩大食品生产](https://grafana.com/about/events/grafanacon/2024/planted-food-tech-utilizes-grafana-as-single-pane-of-glass/?pg=blog&plcmt=body-txt)

植物基肉类是一个快速增长的行当，驱动力来自越来越多希望在不妥协的前提下减少动物肉类消费的消费者。在这个竞争激烈的市场里，产品改进、创新与产能爬坡的速度至关重要。在这场演讲中，Planted 数据科学负责人 Mathias Pawlowsky 讨论这家总部位于苏黎世的食品科技公司如何把 Grafana 用作所有生产数据的统一视图，以及这种便捷的数据访问如何带来更好更快的决策、更快的产能爬坡，最终把更多植物基蛋白食品送到世界各地。你会听到 Grafana 的核心功能如何帮助生产团队监控机器、分析过程数据做根因分析，以及 Grafana 通过 plugin 提供的可扩展性如何让他们通过 data manipulation panel 收集人工输入、分析图像，甚至用 Infinity plugin 通过 API 调用控制机器。

### [从静默到信号：荷兰国家图书馆的数据管理与监控](https://grafana.com/about/events/grafanacon/2024/data-management-and-monitoring-at-national-library-of-the-netherlands/?pg=blog&plcmt=body-txt)

为保障「为数字时代保存并提供荷兰文献」这一使命，荷兰国家图书馆完成了一次重大转变：从静态的数据环境转向交互式、充满信号的监控平台。在这场演讲中，平台工程师 Gerard van Engelen 解释实施 Grafana 可视化、来自 Mimir 的 metrics 与来自 Loki 的 logs 如何帮助荷兰国家图书馆深入洞察其数字版图——从性能问题到安全问题。荷兰国家图书馆的这段旅程，为其他希望现代化其数据管理与监控系统的文化历史机构提供了一个有说服力的案例。

下图示意这场转型前后架构的差别：

```
   转型前（静态数据环境）              转型后（信号驱动的监控平台）
  ┌──────────────────────────┐      ┌──────────────────────────────────┐
  │  应用 ──▶ 数据库          │      │  应用 ──▶ Alloy/Agent            │
  │         ──▶ 文件存储      │      │            │                     │
  │                          │      │            ├──▶ Mimir (metrics)  │
  │  出问题靠人工排查         │      │            └──▶ Loki  (logs)    │
  │  没有统一视图             │      │                    │             │
  └──────────────────────────┘      │                    ▼             │
                                    │              Grafana 可视化      │
                                    │              + alert             │
                                    └──────────────────────────────────┘
     被观看的数据                        被查询、被关联、被告警的数据
```

关键变化不在于换了数据库，而在于把「数据被动存放」变成「信号主动流动并有统一视图」。

*你可以在* *[GrafanaCON 2024 网站](https://grafana.com/about/events/grafanacon/2024/?pg=grafanacon-2024-on-demand-sessions-are-now-available&plcmt=in-text)* *查看所有这些点播场次及更多内容。如果你想了解其他即将举行的活动——无论线下还是线上——请访问 Grafana Labs 的* *[活动页面](https://grafana.com/about/events/?pg=blog&plcmt=body-txt)**。*

> 💡 **译注**：Golden Grot 是 Grafana Labs 的社区 Dashboard 评选活动，「Grot」取自 Grot 洞穴（Grafana 早期 mascot 相关梗），获奖作品通常是极具创意或解决了真实生产难题的社区 Dashboard。本文提到的 Alloy、Loki 3.0、Grafana 11 都是 GrafanaCON 2024 开幕主题演讲同一批发布的内容。

---

## 总结

**关键结论**

- CERN 数据中心同时也是全球最大计算网格 WLCG 的核心层，连接来自 42 个国家的 170 多个站点，累计算力约 140 万个计算核心
- 1 月 19 日，日本成为第五个实现月球着陆的国家——而 Grafana 就在现场！
- Grafana Loki 于 2018 年底在西雅图举行的 KubeCon + CloudNativeCon 上公布，五年之后，这个广受欢迎的日志项目发布了 3.0 版本

**行文脉络**

- 来自 Grafana Labs 团队
- 来自社区

*（本段由正文结构与核心要点自动整理。）*

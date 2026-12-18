# GrafanaCON 2023：先看一眼今年的议程

> 原文标题：GrafanaCON 2023: Get a first look at this year’s agenda
> 原文链接：https://grafana.com/blog/grafanacon-2023-get-a-first-look-at-this-years-agenda/
> 发布日期：2023-03-31

---

## 核心要点

- GrafanaCON 2023 议程公布，形式是免费线上大会：6 月 12 日先办一天技术工作坊，随后两天是完整议程，主题演讲从 Grafana 诞生地斯德哥尔摩直播。
- 时间点选在 Grafana 10 发布：这是 Torkel Ödegaard 于 2013 年启动的开源项目的最新大版本，也是项目的第十年。
- Grafana Labs 团队的场次覆盖 Grafana 10 深度解析、用 esp32 驱动的 LED 矩阵屏做自定义 panel、技术文档写作与贡献、树莓派 + Grafana Cloud 的家庭自动化、以及「高性能数据文化」这类软性话题。
- 社区场次给出的是可复用的实践：DHL Express 用 Grafana + Prometheus + k6 改造 IT 与业务流程、NVIDIA 安全团队用 Grafana + Loki 做大规模日志分析、NASA 用 Open MCT + Grafana Cloud + k6 做自动化性能建模、Sentry Software 用 Grafana + OpenTelemetry 把数据中心用电降了 15%、ESnet 开源了一套面向网络数据的 Grafana 可视化插件。
- 想提前参与可以报名 Golden Grot Awards，两个类别各有一名大奖得主获赠斯德哥尔摩之行，提交截止 4 月 21 日。
- 参会免费，注册与完整日程都在 GrafanaCON 官网页面上。

## 导读

这篇是 GrafanaCON 2023 的议程预告，重点不在「有哪些场次」的清单，而在这份议程暴露出的两个信号：一是 Grafana 10 与项目十周年构成了整场大会的叙事主线，深度解析被排在首位；二是社区场次几乎都是「用开源栈解决具体问题」的案例，涉及物流、GPU 安全日志、航天任务控制、绿色 IT 与科研网络。文中每段都带一句话摘要与链接，可以直接当成选场指南来用。打算参会的话，先看这里的场次再决定要不要花时间看完整日程。

---

[GrafanaCON 2023](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt) 转眼就到，最好的证据就是：议程已经上线了！

今年的活动将迎来 Grafana 10 的发布——这是 Torkel Ödegaard 在 2013 年启动的那个开源项目的最新大版本。在我们准备同时庆祝 Grafana 10 与 Grafana 项目十周年之际，参加 Grafana Labs 年度社区大会的时机从未如此合适。我们也准备了一份配得上这份兴奋的议程，数十场分享由来自世界各地的 Grafanista 与社区成员主讲。

[立即注册！](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=button)

## 细看 GrafanaCON 2023 议程

这场免费线上大会于 6 月 12 日以一天的技术工作坊开场，随后是两天完整的分享议程，由社区成员与 Grafana 专家主讲，其中包括从 Grafana 诞生地斯德哥尔摩直播的主题演讲。

议程里既有对 Grafana 10 新特性的深度解析，也有好玩的 IoT 分享，还有关于各组织如何使用 Grafana 的技术场次，包括 NVIDIA、DHL Express、伯克利国家实验室的 Energy Sciences Network、NASA Ames 研究中心、Daimler Trucks 等。完整议程请看 [GrafanaCON 网站](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)，或者继续往下读，看看今年 6 月你能参加的其中一些精彩场次。

## 来自 Grafana Labs 团队

### [深入 Grafana 10](https://grafana.com/about/events/grafanacon/2023/session/grafana-10-deep-dive/?pg=blog&plcmt=body-txt)

抢先一步深入了解 Grafana 10。团队成员将演示这个最新大版本里的全部新特性、新功能与易用性改进。

### [Homelab 折腾：把 Grafana 跑在 LED 矩阵屏上](https://grafana.com/about/events/grafanacon/2023/session/time-series-visualization-on-led-display/?pg=blog&plcmt=body-txt)

喜欢你的 Grafana 可视化？觉得它们显示在 LED 矩阵屏上会更好看？那你来对地方了。这场 demo 会演示如何构建一个自定义 Grafana panel，把时间序列数据显示在由 esp32 驱动的 LED 矩阵屏上！

### [文档新动向：改进、如何贡献，以及更多](https://grafana.com/about/events/grafanacon/2023/session/grafana-docs-whats-new/?pg=blog&plcmt=body-txt)

听 Grafana Labs 技术写作团队聊文档的世界，内容包括 Writers' Toolkit 的贡献要点、文档站点的改进、过去一年的更新以及未来计划。

### [用树莓派和 Grafana Cloud 入门家庭自动化](https://grafana.com/about/events/grafanacon/2023/session/raspberry-pi-grafana-cloud-to-visualize-monitor-home-smart-devices/?pg=blog&plcmt=body-txt)

这场分享会带你迈出可视化与监控家里现有智能设备的第一小步。来看看用一台树莓派、Grafana Cloud、Ring 家庭安防系统、Ecobee 恒温器、两个智能插座（给电视供电）、家用路由器、HP 打印机、MacBook，甚至一台血糖仪，你能做出什么！

### [用 Grafana 打造高性能数据文化](https://grafana.com/about/events/grafanacon/2023/session/how-high-performance-grafana-data-saves-millions/?pg=blog&plcmt=body-txt)

你正坐在 Grafana 前面，然后呢？Grafana 能做的远不止提供可执行的洞察；它还能围绕这些数据以及由此产生的洞察，塑造一种高绩效文化。这场分享探讨 Grafana 更软性的一面：人如何与数据互动、数据激发的好奇心，以及这如何为一种能省下数百万美元的高绩效文化奠定基础。

## 来自社区

### [DHL Express 用 Grafana、k6 和 Prometheus 重塑 IT 与业务流程](https://grafana.com/about/events/grafanacon/2023/session/grafana-k6-prometheus-at-dhl-express/?pg=blog&plcmt=body-txt)

在国际物流与运输公司 DHL Express 的瑞士分部，传统的 IT 与业务支持既笨重、割裂、被动，又昂贵。来听听他们如何通过选择开源 Grafana 可观测性栈、Prometheus 以及性能测试工具 Grafana k6，把支持问题转化为巨大的收益。

### [NVIDIA 的威胁检测系统如何用 Grafana 和 Loki 做大规模日志分析](https://grafana.com/about/events/grafanacon/2023/session/threat-detection-system-tds-with-loki-stack-at-nvidia/?pg=blog&plcmt=body-txt)

作为 GPU 与 AI 软硬件领域的领先厂商，NVIDIA 的安全团队开发了一套强大的系统，用于大规模分析安全日志以检测恶意活动。他们依赖 Grafana 和 Grafana Loki 提供一个健壮又高性价比的平台，用来分析不同类型的数据，快速识别并响应任何可疑活动。

### [用 NASA Open MCT、Grafana Cloud 和 k6 做自动化性能建模](https://grafana.com/about/events/grafanacon/2023/session/automated-performance-modeling-with-nasa-open-mct-grafana-cloud-k6/?pg=blog&plcmt=body-txt)

看一场现场 demo：NASA 的 Space Mission Controls 如何使用 Grafana k6、k6-browser 和 NASA Open MCT，把前端与后端性能建模工具结合起来。了解他们依赖的前端性能建模策略——正是这些策略让功能开发团队与性能测试保持同步。

### [用 Grafana 降低数据中心能耗：一个绿色 IT 的成功案例](https://grafana.com/about/events/grafanacon/2023/session/grafana-opentelemetry-to-reduce-electricity-usage-at-sentry-software/?pg=blog&plcmt=body-txt)

Sentry Software 的业务之一是帮企业做 IT 监控方案，同时自己也运营着一座数据中心。来听该公司 CEO 讲他们如何用 Grafana 和 OpenTelemetry 分析自身的能耗足迹，并帮助把数据中心用电量降低了 15%。

### [ESnet 如何构建 Grafana 插件来可视化网络数据](https://grafana.com/about/events/grafanacon/2023/session/visualize-telemetry-data-at-berkeley-national-lab-esnet/?pg=blog&plcmt=body-txt)

位于伯克利国家实验室的 ESnet（Energy Sciences Network）是一条高性能网络骨干，用来帮助科学家远程协作与开展研究。ESnet 开源了为自家网络分析量身定制的 Grafana 可视化，并用它预测容量需求。来了解你如何把它们用于自己的用途——网络场景或其他场景都行。

> 💡 **译注**：ESnet 这个案例值得单独留意，因为它代表了一类「把可视化当成产品」的思路：不是先有数据再找图表，而是先确定要回答的网络问题（容量、路径、时延），再为此写一个专用 panel 插件，最后开源出来。这类场次的价值往往不在工具本身，而在于它展示了「怎么把领域知识翻译成一个 dashboard」的完整过程——这正是多数团队缺失的一环。

## 今天就开始庆祝，并期待更多

如果你实在等不到 6 月，今天就可以先参与庆祝：报名 [Golden Grot Awards](https://grafana.com/about/events/grafanacon/2023/golden-grot-awards/?pg=blog&plcmt=body-txt)。这个奖项通过表彰最优秀的作品，来凸显社区创造的那些精彩 Grafana dashboard。个人与专业两个类别各有一名大奖得主，还将获赠一趟斯德哥尔摩之行，与 Grafana 创作者一起参加特别活动，所以请在 4 月 21 日前提交作品！

倒计时已经开始！查看[完整日程](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)，如果你还没注册，[现在就免费注册](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)。

---

## 总结

- **议程主线是「Grafana 10 + 十周年」**：深度解析被排在最前面，说明这次大会的定位是版本发布节点，而不是纯技术交流。
- **社区场次胜在具体**：DHL 的流程改造、NVIDIA 的安全日志、NASA 的前后端性能建模、Sentry 的节电 15%、ESnet 的网络插件，每个都给出可迁移的做法而不是产品介绍。
- **值得关注的两个方向**：一是 Grafana 作为「统一查询层」连接多数据源（NVIDIA 用 Grafana + Loki），二是把可观测性用在非 IT 领域（能耗、家庭自动化、血糖监测）。
- **软性话题并非凑数**：「高性能数据文化」这类场次针对的是一个真实痛点——工具到位了但没人看数据，这与技术选型同等重要。
- **参会成本低**：全程免费线上，6 月 12 日工作坊 + 两天议程；想提前参与可以报名 Golden Grot Awards，截止 4 月 21 日。
- 一句话：如果你的团队正在用 Grafana 生态，这份议程可以当成一份「别人已经做到什么程度」的对照清单。

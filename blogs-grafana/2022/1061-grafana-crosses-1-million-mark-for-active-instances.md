# Grafana 活跃实例数突破 100 万

> 原文标题：Grafana crosses 1 million mark for active instances
> 原文链接：https://grafana.com/blog/grafana-crosses-1-million-mark-for-active-instances/
> 发布日期：2022-11-24

---

## 核心要点

- Grafana 的活跃实例数已超过 **100 万**，此时距 Torkel Ödegaard 在 2013 年 12 月提交第一个 commit 已近 **9 年**。
- 用例远超出 IT 运维：智慧城市 IoT、宠物蟒蛇、1.27 亿人的医保导航、酸面团酵母、远程照护老人，甚至 NASA 的 Astra 发射直播画面里都有一块 Grafana。
- Grafana 的定位是「让时间序列数据触达更广泛的受众」，核心动作是让仪表盘更好搭、图表与面板更好交互。
- 2022 年的 **Grafana 9** 发布聚焦使用体验（UX）与「让可观测性和数据可视化对所有人更易得」，后续版本持续增强面板共享能力。
- 用户跨度从个人贡献者到跨国集团，官方把 100 万这个数字明确归因于社区、贡献者与客户。

## 导读

这是一篇纯粹的里程碑公告，没有架构也没有配置。它值得记住的只有两个事实和一个判断：事实是 100 万活跃实例、从 2013 年 12 月第一个 commit 起算近 9 年时间；判断是 Grafana 的增长逻辑并不来自「监控基础设施」这个初始场景，而是来自「任何有时间序列的地方都能用」这个更宽的抽象。文章开头那串五花八门的用例正是这个逻辑的证据，从智慧城市到酸面团酵母，跨度大得像个玩笑。如果你需要向别人解释 Grafana 到底解决什么问题，这份用例清单比任何功能列表都好用。

---

很难想出一个 Grafana *从未*被用过的场景。

- 可视化[智慧城市 IoT 设备](https://grafana.com/blog/2022/08/08/monitoring-smart-city-iot-devices-with-grafana-and-grafana-loki-inside-the-fuelics-observability-stack/?pg=blog&plcmt=body-txt)的数据？可以。
- 监控[一条宠物蟒蛇](https://grafana.com/blog/2022/09/09/monitoring-a-pet-python-with-grafana/?pg=blog&plcmt=body-txt)？嘶——可以。
- 帮 1.27 亿人[找到他们的医疗服务](https://grafana.com/blog/2022/10/26/reduce-mttr-and-improve-ux-with-grafana-enterprise-inside-optums-observability-stack/?pg=blog&plcmt=body-txt)？做过。
- 追踪[一份酸面团酵母](https://grafana.com/blog/2022/06/09/how-to-monitor-a-sourdough-starter-with-prometheus-and-grafana-cloud/?pg=blog&plcmt=body-txt)？做过。
- 照护[年长的亲人](https://grafana.com/blog/2022/03/16/taking-care-of-your-loved-ones-with-grafana-and-other-open-source-solutions/?pg=blog&plcmt=body-txt)？当然。
- NASA 的 [Astra 发射](https://www.youtube.com/watch?v=kr5eccZdIyk&t=6363s)？Houston，我们有一块 Grafana 实例。

2013 年 12 月，Torkel Ödegaard 用第一次提交[启动了 Grafana 开源项目](https://grafana.com/blog/2019/10/04/grafana-labs-at-5-how-we-got-here-and-where-were-going/?pg=blog&plcmt=body-txt)，他说：「我的目标是让时间序列数据触达更广泛的受众，让搭建仪表盘更容易，让图表和仪表盘更具交互性。」

差不多九年、无数次提交之后，[Grafana](https://github.com/grafana/grafana) 现在可以庆祝它的社区变得如此之大：**目前有超过 100 万个活跃的 Grafana 实例在运行！**

「人们通常用 Grafana 来监控 IT 基础设施、服务器、容器、Kubernetes 工作负载。但 Grafana 远远超出了 IT 运维管理的范畴。」Grafana Labs 首席执行官兼联合创始人 Raj Dutt 在 [GrafanaCONline 2022 的主题演讲](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt)中说，「我们总是被看到的用例所启发——人们用 Grafana 解决的那些有趣问题，以及[社区]从各种数据库里可视化出来的那些有意思的数据。」

我们的使命是持续以契合广泛用户需求（与好奇心）的方式开发 Grafana，这些用户既包括个人贡献者，也包括跨国集团。在今年的 [Grafana 9 发布](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=blog&plcmt=body-txt)中，我们专注于改善 Grafana 的用户体验，让可观测性和数据可视化对每个人都更简单、更易得。而在之后的每一个版本里，我们都在改进功能，让你可以创建并[与更广大的开源社区分享你的所有精彩 Grafana 仪表盘](https://grafana.com/blog/2022/08/17/new-in-grafana-9.1-share-your-grafana-dashboard-with-anyone-via-public-dashboards/?pg=blog&plcmt=body-txt)。

但没有你们，我们走不到这里。我们感谢整个 Grafana 社区，所以对所有的用户、贡献者和客户，我们只想说一句：**Thanks a million!**

> 💡 **译注**：为什么「100 万活跃实例」这个指标值得单独发一篇公告？因为 Grafana 以自托管为主，官方拿不到传统 SaaS 意义上的「账号数」，只能靠 anonymous usage stats 统计处在运行状态的实例（配置里的 `[analytics] reporting_enabled` 可以关掉）。这也解释了为什么这个数字对社区有额外意义：它衡量的是「有多少套 Grafana 在被真实运行」，而不是「有多少人注册过账号」——后者容易虚高，前者必须靠长期留存。文中的用例清单看似玩笑，实则在说明这类部署极其分散：从个人实验环境到银行机房，跑的都是同一个二进制。

---

## 总结

- **里程碑的本质是抽象足够宽**：Grafana 起步于时间序列可视化，但真正撑起 100 万实例的是「任何时间序列都能画」这个通用性，而不是某个垂直场景。
- **增长来自使用体验的持续投入**：Grafana 9 的方向是 UX 与易得性，9.1 的方向是面板共享——都是降低「第一次画出有用面板」的门槛。
- **社区是这个数字的唯一来源**：公告把功劳明确给了用户、贡献者与客户，而不是某个产品决策。
- **用例跨度本身就是定位说明**：从智慧城市到酸面团，说明它更适合被当成「通用数据可视化前端」，而非某个监控系统的附属界面。

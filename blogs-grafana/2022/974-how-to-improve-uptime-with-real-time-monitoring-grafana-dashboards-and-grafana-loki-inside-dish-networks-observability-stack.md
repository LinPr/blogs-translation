# 如何用实时监控、Grafana 面板和 Grafana Loki 提升可用性：走进 Dish Network 的可观测性栈

> 原文标题：How to improve uptime with real-time monitoring, Grafana dashboards, and Grafana Loki: Inside Dish Network’s observability stack
> 原文链接：https://grafana.com/blog/how-to-improve-uptime-with-real-time-monitoring-grafana-dashboards-and-grafana-loki-inside-dish-networks-observability-stack/
> 发布日期：2022-07-22

---

## 核心要点

- Dish Network 的地球站运维团队原本已做到 **99%** 的可用性，引入 Grafana 后目标是补上剩下的 1%，并拿到设备健康度的实时视图。
- 改造前的最大成本不是监控，而是**协作**：数据只能由专人采集和分发，跨团队共享一次常常要花几天到几周。
- 落地方式很轻：一套 Grafana 加一个数据库，当天就能开始查询、建面板；再配上 **Grafana Alerting**，在天线信号或设备性能不达标时自动触发。
- 他们随后把 **Grafana Loki** 纳入栈，用来读调试日志、服务器健康相关的 var log，以及收集 SNMP trap 的服务器日志，并基于日志建图表和告警。
- 效果之一是「去猜测化」：告警能直接指出某台设备在第几秒发出了哪条 SNMP trap，不用再事后倒推故障发生时间。
- 门槛足够低——没有编程背景的用户也能自行定制面板；一次航天器离轨任务的监控面板在 **15 分钟**内搭完。

## 导读

这是一篇用户案例演讲回顾，讲 Dish Network 的地球站运维团队如何把「设备状态靠人盯、故障靠事后分析」的流程换成实时面板加自动告警。他们的起点并不差——99% 的可用性已经是很高的水位——但剩下的 1% 恰恰最难靠人力盯出来，而且数据共享的摩擦让跨团队协作以周为单位。文章的重点不在于 Grafana 的某个功能，而在于一个运维团队如何用可视化 + 日志 + 告警把「发现问题」和「解释问题」这两件事从串行变成并行。

---

这条链路上，四段职责是分开的：

![设备侧的状态先由日志与 SNMP 服务器汇总，进入 Grafana Loki 统一存储查询，再由 Grafana 面板与告警规则把「原始事件」变成「可判定的信号」。](/images/posts/grafana/974-how-to-improve-uptime-with-real-time-monitoring-grafana-dashboards-and-grafana-loki-inside-dish-networks-observability-stack/01-observability-flow.svg)

Dish Network 的使命是改变世界的沟通方式，从而连接人与物。其产品线覆盖 Dish、Sling TV，直到零售无线服务和 5G 网络，因此监控他们的卫星通信设备对维持可用性至关重要——Dish 在美国拥有 2000 万客户，极致的可用性是刚性要求。

在 GrafanaCONline 2022 上的一场题为「[Grafana 与 Grafana Loki 在太空：为 Dish Network 监控地球站运营](https://grafana.com/go/grafanaconline/2022/dish-network-earth-station-operations-monitoring-use-case/?pg=blog&plcmt=body-txt)」的演讲中（现已可[在线观看](https://grafana.com/go/grafanaconline/2022/dish-network-earth-station-operations-monitoring-use-case/?pg=blog&plcmt=body-txt)），系统管理工程师 Ted Raymond 分享了他们团队如何用 Grafana，通过实时面板和对上行链路设备性能、天气状况等各类信息的洞察，把本已出色的可用性再往上推。
## 用自动化监控与告警提升可用性

Raymond 所在的地球站运维团队负责 Dish Network 卫星通信的地面段：天线、天线控制器、发射机，以及上变频器与下变频器。他们还与全国各地的团队成员紧密协作，确保地区性和全国性的电视内容不中断播出。

尽管团队的努力已经带来 99% 的可用性，Raymond 仍想补上那 1% 的差距，并拿到设备健康状况与性能更好的实时视图。

在引入 [Grafana 面板](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=body-txt)之前，数据采集和事后分析既低效又依赖人工。「把数据采上来、再以组织内普通用户看得懂的方式呈现，要花很长时间。」Raymond 说。此外，只有专业岗位的人才能访问和分享这些数据，所以团队之间的协作常常要以天甚至周计。

> 💡 **译注**：这段话点出了一个常被忽略的成本项——「数据可达性」而不是「数据采集」。很多运维团队真正卡住的不是没有指标，而是指标躺在只有两三个人会查的库里，别人要一份数据得排期。把查询界面从「懂 SQL 的人」下放到「懂业务的人」，往往比再加一层采集代理带来的收益更直接。

Raymond 的团队很快搭起了 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt)，并配置 [Grafana Alerting](https://grafana.com/products/alerting/?pg=blog&plcmt=body-txt)，在设备性能出现问题时触发告警——比如某根天线或某个信号电平没有达到要求。有了这些告警，团队能在问题演变成严重的中断之前就把它修掉。「我们把 [Grafana] 装进一间控制室，让它连上一个数据库。当天我们就在查询数据库、搭建面板、图表了。」Raymond 说。

如今 Grafana 为他们提供从卫星性能到天线运动、发射机状态的实时数据。借助每个面板里的阈值和 Grafana 告警，团队能更高效地捕获硬盘占用问题和天线运行异常。

他们还扩展了可观测性栈，加入 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)，用来读取软件调试文件、反映服务器健康状况的 var log 消息等日志文件。团队还用 Loki 读取收集 SNMP trap 的服务器日志，再用 Grafana 提取这些数据，围绕日志文件构建图表与告警。

> 💡 **译注**：把 SNMP trap 也写进 Loki，是个值得注意的取舍。SNMP trap 本质上是离散事件（某接口 down、某电源故障），并不是时序指标；按传统做法它们应该先进事件系统或转成 metrics。这里选择落成日志，是因为 Loki 的标签索引足够便宜、又能保留原始文本，事后可以按设备、时间、trap 类型做全文检索——而「事后查具体发生了什么」恰恰是排障时最常做的事。代价是告警需要从日志里提取字段再来判断，比直接对指标设阈值多一层。

「不用再猜某件事是什么时候发生的，现在我们可以用 Grafana 发出一条告警，说明某台设备在这个时间点发出了这条 SNMP trap。」Raymond 说，「它把『故障到底何时发生』这件事上的猜测成分去掉了。」

更妙的是，任何人都能搭建面板、解读数据：「没有真正编程背景的用户也能走进 Grafana，轻松定制面板。」Raymond 说。

## 让监控现代化，并构建面向具体任务的 Grafana 面板

团队把使用场景扩展到了内部服务器健康与性能、上行站点的外部天气状况，甚至还有一次具体任务——多支团队协作让一颗航天器离轨。

「在有 Grafana 之前，做这样一次任务需要打电话、发邮件等等来协调数据采集。有了 Grafana，我们能把需要的服务器和天线都接进来，并在 15 分钟内搭出一个面板来监控航天器的运动。」Raymond 说。

「过去我们一次只能对一个数据库做趋势分析，还得在电子表格里跑报表。用 Grafana，我们可以同时查询全部 60 个监控与控制系统，把数据实时呈现在一屏面板上。」Raymond 还指出，Grafana 统一的不只是 Dish Network 的数据，「围绕这个让团队更现代化、更高效的目标所做的努力，也让我们彼此更亲近了。」

*[观看完整演讲](https://grafana.com/go/grafanaconline/2022/dish-network-earth-station-operations-monitoring-use-case/?pg=blog&plcmt=body-txt)* *，进一步了解 Dish Network 的系统架构，看看他们如何在整个公司内扩展 Grafana 的使用。* *[GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt)* *的所有场次现在都可以按需观看。*

---

## 总结

- **99% 之后的那 1% 才是难点**：剩下的一点可用性往往藏在设备逐渐劣化的细节里，靠人工巡检和事后报表发现不了，必须靠实时阈值与自动告警。
- **协作摩擦常被低估**：改造前的主要瓶颈是「谁能取到数据」，而非「有没有数据」。把查询与建面板的能力下放到非工程岗位，缩短的是跨团队决策周期。
- **分层的栈，而不是一个万能工具**：指标进 Grafana/数据库做实时面板，日志与 SNMP trap 进 Loki 做检索与事件追溯，两者在同一个界面里关联。
- **日志在这里承担了「事件真相」的角色**：告警能定位到具体的 trap 与时刻，把「故障何时发生」从猜测变成引用。
- **落地成本低是这个案例最有说服力的部分**：一套 Grafana、当天出图、15 分钟搭完临时任务面板——工具是否好用，最终体现在能否被一线人员自己用起来。

# 一家可观测性咨询公司如何用 Grafana Cloud 解决客户的监控难题

> 原文标题：How an observability consulting company solved a client’s monitoring issues with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-an-observability-consulting-company-solved-a-clients-monitoring-issues-with-grafana-cloud/
> 发布日期：2021-08-21

---

## 核心要点

- 瑞典可观测性咨询公司 Opsdis 为工业测量公司 Cind AB 重建了监控体系，技术栈是 Prometheus + Loki + Grafana，托管部分用 Grafana Cloud。
- 改造前 Cind 只有人工流程：现场出问题要客户打电话给支持团队，团队远程连上去用 grep 逐个翻日志、逐个确认进程是否在跑。
- 新方案部署在每个客户现场（超过 50 个站点），覆盖关键系统进程、现场摄像头状态和全系统日志，并在中心侧提供跨站点视图。
- 交付形态是三档模板化仪表盘：全部客户总览地图、单客户的多站点视图、以及所有站点统一布局的现场仪表盘。
- 收益不只是「看得见」：Loki 支撑日志发现与取证，历史趋势能看出设备的位移与老化，团队甚至在客户发现问题之前就修掉。
- Opsdis CTO Anders Håål 的判断是，Grafana Labs 主推的工具栈（尤其是 Loki 带来的日志与指标组合）是这门生意成立的关键。

## 导读

这是一篇客户案例，回答的是「一家只有人工运维流程的硬件公司，怎么在 50 多个分散站点上做到统一监控」。Cind AB 用 3D 相机测量传送带上散装货物的重量与体积、或卡车上木材堆的尺寸，站点遍布客户现场，此前完全靠「客户打电话 → 支持远程登录 → grep 日志」排障。Opsdis 用 Prometheus、Loki、Grafana 加 Grafana Cloud 把采集、日志、可视化三层补齐，并按「总览 / 单客户 / 单站点」三档组织仪表盘。读完你能看到一个多站点边缘监控项目的完整形状：本地采什么、中心看什么、以及为什么「日志 + 指标在同一处」比多套工具拼起来更省事。

---

企业在监控这件事上始终追求透明度和可见性，但随着监控需求和手段不断演进，想跟上并不总是容易。

[Opsdis](https://opsdis.com/) 就是为此而生的。这家位于瑞典哥德堡的可观测性咨询公司，专注于帮客户落地监控与指标系统，让他们跟得上云计算和容器化环境不断扩张的世界。

Opsdis 是 Grafana Labs [合作伙伴计划](https://grafana.com/partnerships/?pg=how-an-observability-consulting-company-solved-a-clients-monitoring-issues-with-grafana-cloud&plcmt=in-text)的一员。该计划为那些基于 Grafana 构建方案、帮助客户达成可观测性、监控与数据可视化目标的服务商，提供专门的支持与成长机会。「Grafana Labs 在推的这套工具栈对我们来说真的很关键，」Opsdis 的 CTO Anders Håål 说，「它非常说得通，尤其是现在有了 [Loki](https://grafana.com/oss/loki/?pg=how-an-observability-consulting-company-solved-a-clients-monitoring-issues-with-grafana-cloud&plcmt=in-text)，把进阶的日志和指标组合到一起。」

## 一个「有分量」的问题

去年，Opsdis 与瑞典公司 [Cind AB](https://www.cind.se/) 合作。Cind 用创新的 3D 相机技术测量物体的重量和体积，比如传送带上的散装包裹，或者卡车上木材堆的尺寸。

当时 Cind 只有人工监控流程。如果某个现场（比如木材场或仓库）出了问题，客户得打电话给支持团队，团队再远程连到该现场，手工逐个 grep 每个日志文件，看看所有进程是不是都在跑。

Opsdis 用 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-an-observability-consulting-company-solved-a-clients-monitoring-issues-with-grafana-cloud&plcmt=in-text)、Loki 和 Grafana，配合全托管的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-an-observability-consulting-company-solved-a-clients-monitoring-issues-with-grafana-cloud&plcmt=in-text) 服务，为 Cind 搭了一套易于扩展的监控系统。现在 Cind 能监控关键系统进程和现场摄像头的健康与状态，也能收集整个系统的日志。这套系统部署在每个客户现场（现场数量超过 50 个），并提供跨这些站点的可见性。

![部署形状：每个客户现场各跑一套本地采集（Prometheus 抓指标、Loki 收日志），数据汇到 Grafana Cloud 的托管后端，三档模板化仪表盘在中心侧统一查看 50 多个站点。](/images/posts/grafana/729-how-an-observability-consulting-company-solved-a-clients-monitoring-issues-with-grafana-cloud/01-topology.svg)

## 看到成效

Cind 的运维团队在 Grafana 里用几张模板化仪表盘。有一张总览地图，可以看到所有客户的状态；还有一个更窄的视图，显示属于某一个客户的多个站点。Cind 的支持团队也可以查看针对单个现场的仪表盘（见下图），这些仪表盘在所有现场布局一致。面板包含温度数据、摄像头状态、现场各进程状态以及其他关键信息。

「他们得到的是一个此前从未有过的、对所有客户的中心视图，」Håål 说。Cind 不仅能查日志、即时计算指标，这套新监控系统还让公司有了管理数据、并以有意义的方式使用信息的能力，比如用 Loki 做日志发现与取证。

由于还能查看历史趋势，他们能理解设备随时间发生了怎样的变化或位移。团队甚至能在客户意识到问题之前就把问题解决掉。

Håål 说，Cind 的新监控系统让团队开始琢磨下一步能做什么。「可观测性的这一面，已经成了他们自己开发流程的一部分。」

想进一步了解 Opsdis 为 Cind 打造的基于 Grafana 的监控方案，可以看他们的完整成功案例[这里](https://grafana.com/success/how-opsdis-is-building-custom-monitoring-solutions-on-grafana-cloud/?pg=how-an-observability-consulting-company-solved-a-clients-monitoring-issues-with-grafana-cloud&plcmt=in-text)。

> 💡 **译注**：这个案例里真正起作用的不是「换了套工具」，而是**把排障从「拉模式」变成「推模式」**。人工流程的本质是「客户先感知、再上报、再远程登录」，整条链路上每一环都有人为延迟，而且只有客户能触发起始信号；一旦指标和日志都持续汇到中心，异常检测和趋势对比就能在无人上报的情况下发生，这才是「在客户发现问题之前修掉」在机制上成立的原因。Opsdis 选择在每个现场本地采集再汇到 Grafana Cloud，而不是把所有原始数据直接推到云端，也是因为边缘站点带宽与连通性不可靠——本地留一份、中心看全局，是多站点场景的常见折中。

*上手 Grafana、[Prometheus](https://grafana.com/oss/prometheus?pg=how-an-observability-consulting-company-solved-a-clients-monitoring-issues-with-grafana-cloud&plcmt=in-text)、[用于日志的 Loki](https://grafana.com/oss/loki/?pg=how-an-observability-consulting-company-solved-a-clients-monitoring-issues-with-grafana-cloud&plcmt=in-text) 和[用于追踪的 Tempo](https://grafana.com/oss/tempo/?pg=how-an-observability-consulting-company-solved-a-clients-monitoring-issues-with-grafana-cloud&plcmt=in-text) 最省事的方式就是 Grafana Cloud，我们[最近还新增了免费计划并升级了付费计划](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=how-an-observability-consulting-company-solved-a-clients-monitoring-issues-with-grafana-cloud&plcmt=in-text)。如果你还没在用 Grafana Cloud，[现在就免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)，看看哪个计划符合你的场景。*

---

## 总结

- **改造的杠杆点是「谁先发现问题」**：从客户打电话触发，变成系统持续采集后自动暴露；这一步决定了后续所有收益（提前修、看趋势、做取证）能否成立。
- **多站点场景的采集边界**：50 多个现场各跑本地采集，中心侧只负责聚合视图与托管存储。原文没有展开每个站点的数据保留策略和带宽预算，这是落地时必须自己补的决策。
- **三档仪表盘的组织方式值得抄**：全部客户总览 → 单客户多站点 → 单站点（所有现场布局一致）。模板化是让 50 个站点不至于维护 50 套面板的关键。
- **Loki 的价值在「同一处」**：Håål 特别强调日志与指标的组合，因为排障时最耗时的动作就是在两套系统之间对时间戳；日志发现与取证都落在同一个后端能省掉这一步。
- 一句话概括：这是一个「用统一采集替换人工 grep」的案例，工具是 Prometheus + Loki + Grafana + Grafana Cloud，方法论是把排障的第一个信号从人挪到系统。

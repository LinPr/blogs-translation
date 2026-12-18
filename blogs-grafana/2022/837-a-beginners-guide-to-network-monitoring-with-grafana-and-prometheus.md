# 用 Grafana 和 Prometheus 做网络监控的入门指南

> 原文标题：A beginner’s guide to network monitoring with Grafana and Prometheus
> 原文链接：https://grafana.com/blog/a-beginners-guide-to-network-monitoring-with-grafana-and-prometheus/
> 发布日期：2022-01-20

---

## 核心要点

- 网络中断的影响是全局性的，因此监控的目标不是「不出故障」，而是让网络工程团队在故障造成停摆之前发现问题。
- 2000 至 2021 年互联网使用量增长接近 1,332%，今天一台普通规模的网络设备量级已经能顶上几年前的云规模。
- 入门最通用的协议仍是 SNMP（1988 年问世）：网络管理工具通过它查询 IP 设备上 MIB 中定义的大量数据变量。
- Grafana Labs 给出的捷径是 [SNMP mixin](https://github.com/prometheus/snmp_exporter/tree/main/snmp-mixin)——一个打包了 Grafana 看板与 Prometheus 规则/告警的可复用包。
- 用 Prometheus 一侧可以上 `snmp_exporter`，它支持导入 MIB，因此理论上能监控任意网络设备上的任意指标。
- 最终形态是把 SNMP 指标送进 Prometheus、syslog 送进 Grafana Loki，在同一块看板里做并排关联。

## 导读

这篇是 SNMP 系列的第一篇，定位是「怎么开始」，而不是协议详解。它先讲清为什么网络监控是刚需（规模、复杂度、故障成本），再给出两条可直接落地的路径：用现成的 SNMP mixin 快速拿到看板和告警，或者用 `snmp_exporter` 自己控制抓取哪些 OID。文章后半段用四块真实看板展示了成品形态——指标、日志、按接口的流量，以及指标与日志的并排关联。读完你能判断自己该从 mixin 起步还是从 exporter 起步，也知道这套链路上数据在哪几段之间流动。

---

网络是计算机系统与应用内部通信的骨干。当网络宕机或出现任何服务中断，影响都会被广泛感知，可能导致严重的服务中断与收入损失。

这正是网络监控对组织而言属于关键任务的原因。对网络性能的可见性是关键，它让网络工程团队能更主动地在问题引发宕机之前识别问题。

然而，中断正变得越来越常见。今天的网络规模极其庞大、复杂程度极高，想完全避免宕机几乎不可能。互联网的规模大约领先云规模 20 年。仅在 2000 到 2021 年之间，互联网使用量的增长就达到[接近 1,332%](https://www.internetworldstats.com/stats.htm)。所以即便是一个相对小的网络，也可能等同于你的云规模。

这就是为什么一套可靠的网络监控方案对于「故障真的发生时，网络工程师能快速诊断、定位并解决」是必不可少的。你需要一流的可观测性工具，而这正是 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=in-text) 能帮上忙的地方。

## 从 SNMP 开始

利用监控方案采集指标，并在 CPU 负载、内存使用率、端口耗尽、带宽利用率、电源健康、温度传感器等重要指标越过阈值时配置告警策略，是建立一套健全网络监控计划的关键。

监控网络最常用的方法之一是使用简单网络管理协议，即 [SNMP](https://en.wikipedia.org/wiki/Simple_Network_Management_Protocol)。SNMP 于 1988 年首次提出，它比名字听起来要复杂得多。深入 SNMP 的内部机制超出本文范围，但它的核心是一个被网络管理工具用来查询大量数据变量的协议，这些变量汇集在 IP 设备上的管理信息库（[MIB](https://en.wikipedia.org/wiki/Management_information_base)）里。

在 Grafana Labs，我们希望帮助大家更轻松地监控这些重要的网络设备，并提供几种简单的上手方式。我们的 [SNMP mixin](https://github.com/prometheus/snmp_exporter/tree/main/snmp-mixin) 是监控网络设备的一个很好的基线。[mixin](https://grafana.com/blog/2018/09/13/everything-you-need-to-know-about-monitoring-mixins/?pg=a-beginners-guide-to-network-monitoring-with-grafana-and-prometheus&plcmt=in-text) 是一个可配置、可复用、可扩展的包，把 Grafana 看板与 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=in-text) 规则和告警打包在一起。

如果你正在使用 Prometheus，可以利用 [snmp\_exporter](https://github.com/prometheus/snmp_exporter)，上面提到的 SNMP mixin 正是它的一部分。这是另一种可用来有效监控网络设备、并将采集到的数据在 [Grafana 看板](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=in-text)中可视化的方法。它提供了更多灵活性，并允许你导入 MIB，从而按需监控任意网络设备上的任意指标。

> 💡 **译注**：为什么入门要先分清 mixin 与 exporter 两条路径？因为它们的职责完全不同：`snmp_exporter` 负责「把 SNMP 的 OID 翻译成 Prometheus 能抓的时序」，解决的是**采集**；mixin 负责「拿到这些时序之后怎么用」，解决的是**看板与告警的默认口径**。先上 mixin 能在一小时内得到一套可用视图，但 OID 映射是固定的；反过来自己配 exporter 灵活，却要先把 MIB 读懂。多数团队的现实做法是拿 mixin 当基线，再按设备型号补 OID。

下图是这条指标链路的全貌：

![SNMP 抓取链路：设备上的 OID 由 snmp_exporter 按 MIB 翻译成 /metrics 端点，Prometheus 定期 scrape 并执行规则告警，Grafana 用 PromQL 查询出图。](/images/posts/grafana/837-a-beginners-guide-to-network-monitoring-with-grafana-and-prometheus/01-snmp-metrics.svg)

## 用 Grafana 可视化网络性能

为了让你看到「能做到什么程度」，原文在这里展示了四块 Grafana 看板，它们展示送往 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text) 的 SNMP Prometheus 网络指标与 syslog，并把两者统一到单一视图，以及 SNMP 指标与 syslog 数据的并排关联视图：

- *Unifi 家庭网络看板（Unifi home networking dashboard）*
- *流量与数据包看板（Traffic and packets dashboard）*
- *按接口的比特看板（Bits per interface dashboard）*
- *指标到日志的并排关联（Side-by-side metrics to logs correlation）*

下图是日志这条支线的走向，它最终与上面的指标链路汇合：

![syslog 支线：设备的日志与链路状态变更经采集器打标签后推入 Loki，在 Grafana 里与 SNMP 指标按同一时间轴并排对照，用于解释「指标为什么在那个时刻抖了一下」。](/images/posts/grafana/837-a-beginners-guide-to-network-monitoring-with-grafana-and-prometheus/02-syslog-logs.svg)

## 结论

我们希望这篇入门能帮你在自己的家庭或企业网络上开始动手监控。去试试看，然后告诉我们你的想法！

这个 SNMP 系列的下一篇会更详细地讲 `snmp_exporter`，展示如何利用它满足你的网络监控需求。我们还会带你走一遍安装过程，并说明如何确保你在看板里可视化的正是你想要的那些网络指标。

我要特别感谢两位出色的同事 Eldin Nikocevic 和 Richard "RichiH" Hartmann 对本文的意见。如果你有兴趣加入我们的解决方案工程师或客户成功工程师团队，帮助用户走完他们的可观测性之旅，请查看我们的[招聘](https://grafana.com/about/careers/?pg=a-beginners-guide-to-network-monitoring-with-grafana-and-prometheus&plcmt=in-text)页面。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)* *是开始使用指标、日志、追踪和看板最便捷的方式。我们提供慷慨的永久免费额度和适配各种场景的套餐。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)**！*

---

## 总结

- **先定目标再选工具**：网络监控的价值在于提前发现（CPU、内存、端口耗尽、带宽、电源、温度等阈值），而不是等宕机后看曲线，因此告警规则的优先级应高于看板美观度。
- **mixin 是最快的起点**：SNMP mixin 已经把 Grafana 看板与 Prometheus 告警规则打包好，等于一份可用的默认口径，适合先跑起来再改。
- **`snmp_exporter` 是灵活性的来源**：支持导入 MIB，意味着你可以监控同一台设备上任何暴露出来的 OID——代价是 OID 映射需要自己维护。
- **指标与日志要放一起看**：把 SNMP 指标进 Prometheus、syslog 进 Loki，并在同一看板做并排关联，才能回答「这个流量突降是链路断了还是设备重启了」。
- **容易忽略的前提**：SNMP 本身是 1988 年的协议，复杂度和设备实现差异都很大，别指望一份 MIB 到处通用；同名 OID 在不同厂商设备上语义可能不一样。

# Dell 如何成功迁移到 Grafana Cloud，并在此过程中整合其可观测性

> 原文标题：How Dell successfully migrated to Grafana Cloud and consolidated its observability in the process
> 原文链接：https://grafana.com/blog/how-dell-successfully-migrated-to-grafana-cloud-and-consolidated-its-observability-in-the-process/
> 发布日期：2024-06-15

---


## 核心要点

- 400 台交换机，由全球 10 个不同站点上的几个团队监控
- 与此同时，Grafana OnCall 让 13,000 名工程师解决问题更容易，并减少了收件箱里的杂乱信息
- 更具体地说，他在一个名为 Tech Ops 2.0 的团队中，专注于提升可靠性、改善 MTTx，并确保合作伙伴「开心且成功」
- Dell 决定不再与 SolarWinds 续约
- 所有这些噪音是「一个大问题」，他说，「我们想减少噪音

## 导读

有些监控工具在某个特定任务上很出色，但要获得好的可观测性，你需要对系统有整体视角。你需要一个能把所有遥测数据作为一个整体来处理的平台，否则最终会得到一堆互不相通、各自为政的工具——复杂、低效且昂贵。（全文分 4 个小节展开。）

---

这正是 Dell Technologies 的一支团队在去年切换到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 之前所认识到的。

在 [ObservabilityCON On the Road 2024 演讲](https://grafana.com/events/observabilitycon-on-the-road/2024/dallas/how-dell-consolidated-observability-with-grafana-cloud/?pg=how-dell-successfully-migrated-to-grafana-cloud-and-consolidated-its-observability-in-the-process&plcmt=in-text)中，Dell Technologies 的 staff site reliability engineer Brian Murphy 讲述了他们从本地部署的可观测性与 IT 管理平台 SolarWinds 迁移的历程，以及公司如何在不损失功能的前提下整合可观测性工具。

Dell 在这个过程中还获得了有用的工具。现在他们使用 Grafana Cloud 的 [Adaptive Metrics](https://grafana.com/blog/2023/05/09/adaptive-metrics-grafana-cloud-announcement/?pg=blog&plcmt=body-txt) 特性来省钱，只采集真正需要的指标。「你不必去看那些没用的垃圾数据，」Murphy 说，「而且工作起来轻松多了。」

与此同时，[Grafana OnCall](https://grafana.com/docs/oncall/latest/?pg=blog&plcmt=body-txt) 让 13,000 名工程师解决问题更容易，并减少了收件箱里的杂乱信息。全公司上下——包括高管——都受益于智能、实用的仪表盘。

*注：ObservabilityCON On the Road 2024 上 Dell Technologies 的演讲现在可以点播观看。你可以在下面的 YouTube 中查看完整场次。*

## 需要覆盖的范围很大，而工具只有一个

Murphy 在 Dell 面向内部的 Infrastructure Solutions Group（ISG）工作。更具体地说，他在一个名为 Tech Ops 2.0 的团队中，专注于提升可靠性、改善 MTTx，并确保合作伙伴「开心且成功」。他们还负责许多 IT 资产，包括：

- 公司的「北极星工具」，包括 Jira、Confluence、GitHub Enterprise、Jenkins 等
- 一条构建流水线
- Dell 全球分布的数据中心
- 其 Kubernetes 集群，以及随之而来的所有硬件与网络
- 一个内部云
- 400 台交换机，由全球 10 个不同站点上的几个团队监控

此前，Dell 用 SolarWinds 关注这一切。虽然它在网络性能监控方面表现不错，也有团队在用的功能，但也有缺点。「它非常垂直，只做一件事，」Murphy 解释道。

各团队对 SolarWinds 的使用很有限，甚至根本不用。还有一个问题是：某个区域的问题所产生的告警会被群发到几千英里之外的团队。所有这些噪音是「一个大问题」，他说，「我们想减少噪音。」

此外还有自托管的挑战，以及合并遥测数据时遇到的明显障碍。「它无法与任何其他东西集成，」Murphy 解释道，「我们没让它和其他系统联通。如果你想做任何 SolarWinds 之外的事，就得切换标签页，得登录另一个系统。它就是个孤岛。」

## 是时候改变了

Dell 决定不再与 SolarWinds 续约。Murphy 认为这是谈论「可观测性的新前进方向」的绝佳机会；在评估了其他产品后，他们认定 Grafana Labs 是正确的选择。「它会把东西汇聚到一起，打破那些墙、打破那些孤岛，」他说。

通过与全球分散的团队交流，Murphy 的团队掌握了各种用例——工程师们在 SolarWinds 里做什么、他们还需要什么。几个月内，他们就用 Grafana 推送新 agent、创建仪表盘与告警。在正式迁移之前，工程师们接受了培训并熟悉了新工具，因此大规模推广很快，Murphy 的团队按时完成了迁移期限。

「按时完成很好，」他说，「但对我来说更重要的是我们没有丢掉任何东西。我们对硬件和网络的可观测性得以保持。」他团队的合作伙伴或客户甚至没有察觉到变化。「可靠性没有任何空档，也没有负面影响。所以对我来说，那就是最大的胜利时刻。」

## 用 Grafana Cloud 走向统一的新路径

借助 Grafana Cloud，Dell 的团队从一个只做一件事的工具，转向了一个包含多个工具、能做更多事情的平台。

「我们实际上得到了以前无法访问的信息，这很酷，」Murphy 说。

他们构建了 SNMP exporter 与 agent，启用了 node exporter 以及一些 blackbox exporter。他们还设置了告警、通知、基于角色的仪表盘，并开始采用 Grafana Cloud 的更多部分。例如，他们用 Adaptive Metrics 特性移除了几十个未使用的指标。

下图示意迁移前后的工具格局变化：

```
   迁移前（SolarWinds 时代）                迁移后（Grafana Cloud）
   ┌─────────────────────┐                ┌──────────────────────────────┐
   │  SolarWinds         │                │  Grafana Cloud               │
   │  • 网络性能监控     │                │  • Metrics（Adaptive Metrics）│
   │  • 自托管          │                │  • Logs / Traces             │
   │  • 数据无法外连     │                │  • Synthetic Monitoring      │
   │  • 告警全网广播     │                │  • OnCall（按需通知）         │
   └──────────┬──────────┘                │  • 统一仪表盘 + data link     │
              │                            └──────────────┬───────────────┘
              │ 孤岛：切标签、登别的系统                   │ 单一入口
              ▼                                            ▼
        ┌──────────────────────────────────────────────────────┐
        │  统一告警 → runbook 第一步：打开 Grafana 仪表盘      │
        └──────────────────────────────────────────────────────┘
```

Murphy 说他的团队只是写了一些规则，就不再发送那些未使用的指标。下面这张来自 Grafana 仪表盘的图展示了随时间变化的指标量。他说，绿线是公司节省下来的部分。「黄线是我们在保存的指标加上没保存的指标。所以黄线代表那些被聚合掉的东西。」

他们还在 [Grafana Cloud Synthetic Monitoring](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/?pg=blog&plcmt=body-txt) 中使用私有 probe 来关注云环境。「它给了我们网络流量劣化的绝佳视图。当我们真的发现问题时，这些图帮了大忙。」

除此之外，Murphy 的团队还为高管们创建了仪表盘——他们「想知道我们所处的这个世界里情况如何」——也为支持团队成员创建了仪表盘，后者用 Grafana OnCall 在问题出现时解决它们。「高管们似乎对这些界面很满意，」他说，「团队也很乐意使用它们，解决问题，把事情做成。」

Murphy 说，总的来说，Grafana Cloud 已经成为 Dell「处理事故的第一块玻璃窗」。事实上，当有人收到告警时，runbook 会说明第一个查找信息的地方就是 Grafana 仪表盘。「这样一来，除非必要，他们就不用在六个不同设备之间来回切换了。」他说他们也在利用 OnCall 集成，这意味着不需要收到邮件的人收到的群发邮件更少了。

少一个需要支持和维护的服务，也解放了那些原本「养护、喂养、培育 SolarWinds 实例」的人，让他们去做「更酷、更新、更好、更有趣、更吸引人」的事。

## 下一步

Murphy 说 Dell 正在积极把另外 40 或 50 个团队与服务迁移到 Grafana Cloud，包括 Artifactory、JIRA、Confluence、他们的 Kubernetes 与 OpenShift。目标是让所有人处在同一个屋檐下，从而让用户摆脱幼稚的告警，做出「真正智能、有资格的告警」。

公司有一个新团队负责监控另外数千台交换机。「你猜怎么着？」Murphy 说，「我们只是把同样的仪表盘给他们，他们就获得了价值。我们只是加了一个数据源选择器。就这样。要让这些数据、这些仪表盘对他们来说又酷又新，我们只需要做这些。」

展望未来，他说他们计划做更多基于 SLO 的告警——例如风扇宕机时——以聚焦体验。他们也在考虑使用 [Grafana Beyla](https://grafana.com/oss/beyla-ebpf/?pg=blog&plcmt=body-txt)，一个基于 eBPF 的开源自动插桩工具。而在 Adaptive Metrics 取得成功之后，他们很期待尝试正在开发中的 Adaptive Logs。「我们发送了大量日志，大量日志，」他说。他们也会继续把更多团队、更多服务接入 Grafana Cloud。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手持续 profiling、指标、日志、trace 与仪表盘最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

> 💡 **译注**：这个案例里最值得学的其实是**迁移方法**，而不是工具本身：先跟全球各团队聊清用例（他们在旧工具里做什么、还需要什么），再用 Grafana 提前推 agent、建仪表盘、做培训，最后才切。这样「正式迁移」只是一次开关切换，所以能「零可靠性空档」。另外 Adaptive Metrics 的机制是**在聚合规则里丢弃（aggregate away）未使用的指标**，因此绿线代表留下的、黄线代表被聚合掉的——这也是为什么它能省钱却不影响现有面板：被丢掉的指标本来就没有查询在引用。

---

## 总结

**关键结论**

- 400 台交换机，由全球 10 个不同站点上的几个团队监控
- 与此同时，Grafana OnCall 让 13,000 名工程师解决问题更容易，并减少了收件箱里的杂乱信息
- 更具体地说，他在一个名为 Tech Ops 2.0 的团队中，专注于提升可靠性、改善 MTTx，并确保合作伙伴「开心且成功」

**行文脉络**

- 需要覆盖的范围很大，而工具只有一个
- 是时候改变了
- 用 Grafana Cloud 走向统一的新路径
- 下一步

*（本段由正文结构与核心要点自动整理。）*

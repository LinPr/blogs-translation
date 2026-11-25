# timeShift(GrafanaBuzz, 1w) 第 35 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 35
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-35/
> 发布日期：2018-02-24

---

## 核心要点

- GrafanaCon EU 报名人数已超过 **350 人**，只剩 **3 张 Angel 门票**，收入 100% 捐给 EFF（Electronic Frontier Foundation）。
- **Grafana 5.0 beta 1 发布**，为下周发布 v5 stable 做准备，本轮以 UX/UI 修复为主。
- 三个具体修复：dashboard 覆盖权限问题（#1081410）、面板编辑/查看模式下 Esc 键失效（#10945）、保存 dashboard 后时间范围与变量被重置（#109462）。
- v5 stable 计划在下周发布，因此这一版 beta 的定位就是赶在 stable 之前把回归清掉。
- 因 GrafanaCon、出差和休假，TimeShift 将停更两周，**3 月 16 日**复刊。
- 社区侧的四篇文章展示了 Grafana 的四种接入方式：Kubernetes 上的 JMeter、AWS Lambda、PowerShell + InfluxDB、OpenBSD + collectd。

## 导读

这一期是 GrafanaCon EU 前夜的一份短刊：主线是 5.0 beta 1 的收尾修复，作者点名的三个 bug 都集中在「编辑态」——保存后时间范围和变量被重置、Esc 键在面板编辑时失效、dashboard 覆盖权限判断出错。这些不是新功能，而是每个用 Grafana 的人每天都会碰到的操作路径，所以发布前把它们修掉比再加特性更重要。博客圈部分的价值在覆盖面：四篇文章分别对应 Windows/PowerShell、OpenBSD、AWS Lambda、Kubernetes 四种环境，说明 Grafana 在 2018 年初已经是不挑数据源、不挑平台的展示层。读完你会知道 v5 stable 之前还差什么，以及 Grafana 当时能接到哪些「奇怪但有说服力」的数据通路上。

---

## 欢迎阅读 TimeShift

本周的 timeShift 会是一个精简版，因为我们正忙着给 GrafanaCon EU 做最后的收尾。写这段时，我们还剩 **3 张 Angel 门票**，报名人数已超过 350 人。这些天使门票的收入 100% 会捐给 EFF（[Electronic Frontier Foundation](https://www.eff.org/)）——一家捍卫数字隐私与言论自由权利的非营利组织，也是我们非常在意的事业。最后这几张票可以在[这里](https://ti.to/grafanacon/grafanacon-eu)拿下。围绕这场会议的关注让我们深感谦卑，也期待两天精彩的演讲——聚焦 Grafana 与开源监控社区！希望能在阿姆斯特丹见到你！

**注：** 因为 GrafanaCon、出差，以及终于能休上急需的几天假，这将是未来两周的最后一期 timeShift——我们 3 月 16 日再见！

## 最新 Beta 版本

**Grafana 5.0 beta 1 现已可用。** v5 Beta 1 包含一些 UX 与 UI 修复，因为我们正准备下周发布 v5 stable。修复包括：

- **Dashboard**：修复 dashboard 覆盖权限问题 #1081410
- **快捷键**：修复在面板编辑／查看模式下按 Esc 键的问题 #10945
- **保存 dashboard**：修复保存后时间范围与变量被重置的问题 #109462

这三条合起来说明这一版的定位——不是加能力，而是把「每天都在走的操作路径」修稳：

{{< figure src="/images/posts/grafana/078-timeshiftgrafanabuzz-1w-issue-35/01-regression-focus.svg" caption="新版重写布局引擎与 UI 之后，时间范围和变量这类「藏在 URL 里的隐式状态」最容易出现回归；beta 1 把修复集中在覆盖权限、Esc 键、保存后状态重置三条路径上，为下周的 v5 stable 清障。" >}}

查看完整 release notes 了解功能与修复，下方还有一段 v5 实操视频。

**立即下载 Grafana v5 Beta 1**

## 来自博客圈

[**在 Kubernetes 上用 JMeter 做负载测试**](https://blog.kubernauts.io/load-testing-as-a-service-with-jmeter-on-kubernetes-fc5288bb0c8b)：概述如何在 Kubernetes 集群上运行 Apache JMeter 来做负载测试。如果你更习惯看视频，也可以看[这个](https://youtu.be/9ERLXHczqU8)。

[**用 AWS Lambda、GoLang 和 Grafana 为公司／业务做情感分析**](https://made2591.github.io/posts/aws-lambda)：讲如何用 Grafana 监控 AWS Lambda 上的应用，另外还有一些背景知识——关于 Elasticsearch、GoLang，以及为什么用 Lambda 可能是一种优势。

[**如何通过 Influx 和 PowerShell 创建 Grafana 指标 dashboard**](http://wragg.io/windows-based-grafana-analytics-platform-via-influxdb-and-powershell/)：Grafana 的一大优势是能在同一块 dashboard 上可视化来自不同数据源的数据。Mark 讲了他怎么发现 Grafana，以及为什么给 PowerShell 写了一个集成来做数据可视化。

[**用 CollectD、InfluxDB 和 Grafana 监控 OpenBSD**](https://www.tumfatig.net/20180220/monitoring-openbsd-using-collectd-influxdb-grafana/)：如果你用 OpenBSD 作为操作系统，可能会关心它的运行表现。这篇文章带你从零搭起来，并导入一些有用的 dashboard 来做监控。

## GrafanaCon EU 只剩 3 张票！

这些门票的收入 100% 将捐给 Electronic Frontier Foundation——一家专注于在数字世界中捍卫公民自由的非营利组织。不要错过为公益出一份力、并在阿姆斯特丹与我们共度两天数据可视化演讲的机会！

每张门票包含：

- 30+ 位讲者，覆盖 Graphite、Prometheus、InfluxDB、Kubernetes、IoT 等
- 两天的早餐、午餐与茶点
- 会后派对（含晚餐与酒水）
- 会后派对以及官方 Grafana 5 发布派对的入场资格
- 一辈子的朋友！

**立即购票**

感谢我们的赞助商让这场会议成为可能！

### 本周推文

我们每周都会翻 Twitter，找一块有意思／好看的 dashboard 展示出来！#monitoringLove

> BOSCH ConnectedWorld 柏林 —— #Mittelstand #BCW18 #BCX18 —— 展示方案 —— 传感器 → InfluxDB → Grafana —— 一个面向德国中小企业的廉价 IoT 方案 —— 两小时就搭完跑通 😎👌😉👍❤️ pic.twitter.com/6ZV1jNL77y
> —— Achim Kern (@KeHo_Software) 2018 年 2 月 22 日

Grafana 能成为你活动的一部分，我们很兴奋。希望下次我们能来讲讲数据可视化！

### Grafana Labs 正在招聘！

我们热爱开源软件，也乐于迎战复杂挑战去构建未来。我们的代码从世界各地发出，并且热爱与社区一起工作。如果这听起来让你兴奋，那你运气不错——我们正在招人！

查看我们的开放职位

## 我们做得怎么样？

又一个本期结束。你怎么看？希望在这里看到其他类型的内容吗？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_35&pg=timeshiftgrafanabuzz-1w-issue-35&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_35&pg=timeshiftgrafanabuzz-1w-issue-35&plcmt=in-text)。

> 💡 **译注**：这一期修的三条看起来都是「小问题」，但它们共同指向 5.0 的一个真实代价：新版重写了 dashboard 布局引擎和整个 UI，**时间范围与变量的状态管理**也跟着被重做，于是出现了「保存后 time range / variable 被重置」这类回归。#109462 的影响面其实不小——在很多使用方式里，dashboard 的 URL 里带着 `from`/`to` 和 `var-xxx` 参数，团队会把一条带着固定时间窗和变量取值的链接贴进工单或告警消息；一旦保存动作把这些参数冲掉，别人打开的就不是同一个视图。同理，Esc 键在面板编辑模式下失灵、dashboard 覆盖权限判断出错，都是「每天都在走的操作路径被打断」。这也是为什么 v5 stable 发布前的一版 beta 选择只修 bug、不加特性：布局引擎的改动面太大，任何新功能都会让回归定位变难。

## 总结

- Grafana 5.0 beta 1 是 v5 stable 前的最后一轮修复，重点是 UX/UI 回归而非新特性。
- 三个修复都很贴近日常操作：覆盖权限、Esc 键、保存后时间范围与变量被重置。
- 「保存后状态被重置」这类问题影响的是分享出去的 dashboard 链接——URL 里的 `from`/`to` 和 `var-` 参数决定别人看到的是不是同一个视图。
- GrafanaCon EU 报名超 350 人，仅剩 3 张 Angel 门票，收入捐给 EFF；受会议与休假影响，TimeShift 停更两周后于 3 月 16 日复刊。
- 接入方式已覆盖极宽的环境谱系：Kubernetes 上的 JMeter、AWS Lambda、PowerShell + InfluxDB、OpenBSD + collectd，而 Grafana 始终只做统一的展示层。

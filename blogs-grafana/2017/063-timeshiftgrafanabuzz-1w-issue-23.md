# timeShift(GrafanaBuzz, 1w) 第 23 期：Grafana 4.6.2、Prometheus 告警修复与七篇社区文章

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 23
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-23/
> 发布日期：2017-11-25

---

## 核心要点

- **Grafana 4.6.2 发布**，核心修复是「在 Grafana 里新建 Prometheus 告警」的 bug（#9777）——正在用 Prometheus 做告警的必须升到这一版。
- 另外四条修复：颜色选择器在文本框粘贴色值后出错、CloudWatch 改用 golang 1.9.2 构建、Heatmap 的 time series buckets 模式 tooltip、以及 InfluxDB 查询编辑器里 `WHERE` 子句用 `>` / `<` 的问题。
- 本期七篇社区文章的主题跨度很大：traceroute 监控、把赛车方向盘当数据源喂给 KSQL、Azure 上的 Kubernetes 监控、用 Kubernetes + AWS 横向扩 Grafana、Graphite 播客、scripted dashboard、GitLab 性能监控。
- **scripted dashboard 再次被点名**：指标名大量变化时，用 JavaScript 生成 dashboard 比在 UI 里反复画更省事。
- 活动排到 2018 年 2 月：11 月 29 日与 InfluxData 合办性能监控 webinar、12 月 6–8 日赞助 KubeCon Austin、2018 年 2 月 3–4 日 FOSDEM（Carl Bergquist 主持 Cloud and Monitoring Devroom，CFP 开放中）。
- 本周推文是有人用 littleBits cloudbit + Grafana 做了个 CoffeeTracker，跟踪办公室里每个人喝了几杯咖啡。

## 导读

这一期的信息量集中在两处。产品侧，4.6.2 是一个「必须升」的补丁版：Grafana 自己那套告警功能在 Prometheus 数据源上有 bug，而 2017 年用 Grafana 直接发告警、绕过 Alertmanager 的团队并不少，所以这条修复影响的是真实的通知链路。社区侧，七篇文章里有三篇在做同一件事——把 Grafana 部署形态往前推一步：用 Kubernetes 跑多副本、在 Azure 上看 pod 性能、以及干脆用代码生成 dashboard。读完你会知道这一版该不该升、scripted dashboard 适合什么场景，以及当年「Grafana 告警」和「Prometheus 告警」到底是不是一回事。

---

欢迎阅读新一期 TimeShift。本周，Grafana Labs 在美国的同事们放假过感恩节，去陪伴家人和朋友。我感恩的事情很多，但特别想点出两个群体——**1. 我的 Grafana Labs 大家庭**：你们每天都在教我新东西、给我有趣的挑战，让我们这家「后地理概念」的公司依然高度协作。你们让我每天来上班都是一种享受。**2. Grafana 社区**：社区成员的参与度和热情总是让我惊讶和感动。我想我可以代表整个公司说一句：谢谢你们！

## 最新版本

Grafana 4.6.2 现已发布，包含若干 bug 修复：

- **Prometheus**：修复了 Grafana 中新建 [Prometheus](https://grafana.com/oss/prometheus/) 告警的 bug。如果你用 Prometheus 做告警，务必下载这一版。详情见 issue。#9777
- **Color picker**：使用文本框输入修改/粘贴颜色字符串后出现的 bug。#9769
- **CloudWatch**：改用 golang 1.9.2 构建 #9667，感谢 @mtanda
- **Heatmap**：修复「time series buckets」模式下的 tooltip #9332
- **InfluxDB**：修复查询编辑器在 `WHERE` 子句中使用 `>` 或 `<` 操作符时的问题 #9871

**立即下载 Grafana 4.6.2**

> 💡 **译注**：这条 Prometheus 告警修复值得单独说明，因为「Grafana 告警」和「Prometheus 告警」在 2017 年完全是两套东西。Prometheus 的告警规则写在 Prometheus server 上，由它自己周期求值、把 firing 的告警推给 Alertmanager 去做分组、抑制和路由；而 Grafana 的告警是 Grafana 服务端按 dashboard 面板里的规则去查数据源、自己判阈值、自己发通知，全程不经过 Alertmanager。换句话说，Grafana 复用了 Prometheus 的查询能力（PromQL），但没有复用它的规则引擎。这个 bug 出现在「新建」这条路径上——即 Grafana 侧生成告警规则时的数据源适配——所以受影响的是刚配告警的人，而不是已经跑起来的老规则。选哪套取决于你要什么：要分组抑制和静默，用 Alertmanager；要「在图上点两下就发一封邮件」，用 Grafana 告警。

## 来自博客圈

[**用 Prometheus 与 Grafana 监控 traceroute**](https://m-button.blogspot.fr/2017/11/monitoring-traceroute-through.html)：没有什么比一次影响客户的中断更能让人重新审视自己的监控栈了。作者虽然已经有一些工具，但他真正想监控的是数据包走的那条路由。这篇文章讲了如何用 Prometheus 监控 traceroute，并在 Grafana 里可视化这些数据。

[**用实时设备数据试玩 KSQL**](https://www.confluent.io/blog/taking-ksql-spin-using-real-time-device-data/)：这篇文章讲的是如何把一套方向盘/踏板游戏外设当作数据源，采集实时驾驶数据并展示在 Grafana dashboard 里。文中还附了一段视频，演示游戏内的数据采集过程。

[**用 Prometheus 与 Grafana 监控 Kubernetes**](http://blog.sluijsveld.com/23/11/2017/PrometheusMonitoring/)：Chris 带我们走了一遍如何在 Azure 上用 Prometheus 与 Grafana，洞察 Kubernetes 工作负载的集群与 pod 性能。

[**用 Kubernetes 与 AWS 横向扩展 Grafana**](https://medium.com/@fcgravalos/scaling-out-grafana-with-kubernetes-and-aws-62745257df10)：Fernando 讨论了如何以低成本对 Grafana 做横向扩展，以及如何用 Kubernetes 与 AWS 部署多个副本。

[**Jason Dixon 与 Dan Cech 聊 Graphite 指标栈 —— 第 136 期**](https://www.podcastinit.com/graphite-metrics-with-jason-dixon-and-dan-cech-episode-136/)：在这期播客里，Grafana Labs 平台服务总监 Dan Cech 与同为 Graphite 维护者的 Jason Dixon 坐在一起，聊了 Graphite 的架构、项目演进过程中遇到的挑战、它这些年经久不衰的原因，以及未来版本可以期待什么。

[**Scripted Grafana Dashboard**](https://www.youtube.com/watch?v=ztRP1CJjcWs)：这段视频讲的是 scripted dashboard——用 JavaScript 动态生成 dashboard。如果你的指标名大量变化，scripted dashboard 会更灵活、更方便：不必永远在 UI 里设计 dashboard，而是用代码生成它们。

[**用 Grafana 做 GitLab 性能监控**](https://hackernoon.com/gitlab-performance-monitoring-with-grafana-a2394848d071)：Mohamed 全面介绍了 GitLab Performance Monitoring——这个功能从 GitLab v8.4 起就已提供。他还附上了一块 dashboard，让你能快速上手并看到图。

> 💡 **译注**：七篇里「用 Kubernetes 与 AWS 横向扩 Grafana」和「scripted dashboard」其实指向同一个矛盾：Grafana 早期是**有状态**的——dashboard、用户、组织都存在本地 SQLite 或 MySQL 里，多副本部署必须先把这些状态外置到共享数据库，否则每个 pod 看到的 dashboard 列表都不一样；而 dashboard 一旦变成「代码生成」，它就同时失去了「在 UI 里改了会自动保存」的便利，变成类似基础设施即代码的产物。这两条路都在把 Grafana 往「可复制、可声明」的方向推，也解释了为什么后来 Grafana 社区会流行「dashboard 用 JSON 存进 Git」这套做法。

## 立即获取 GrafanaCon 门票！

2018 年 3 月 1–2 日，来阿姆斯特丹参加为期两天的演讲，内容围绕 Grafana 以及它周边的监控生态，包括 Graphite、Prometheus、InfluxData、Elasticsearch、Kubernetes 等等。

**立即购票**

## 即将举行的活动

我们努力保持活跃于社区，向对开源软件和监控感兴趣的人学习与分享。以下是我们接下来的一些活动，希望见到你！

**如何用开源项目做性能监控 | Webinar**

11 月 29 日 13:00 EST：来看看如何用流行的开源项目，更快、更简单、更可扩展地对你的基础设施、应用和云做性能监控。在这场 webinar 里，Grafana Labs 的 Daniel Lee 与 InfluxData 的 Chris Churilo 会手把手带你走一遍：从下载与配置，到采集指标、搭建 dashboard 与告警。

**立即报名**

**KubeCon | Austin, TX - 2017 年 12 月 6–8 日**：我们赞助了 KubeCon 2017！这是云原生计算从业者不可错过的会议。KubeCon + CloudNativeCon 汇聚了以下领域的领先贡献者：

- 云原生应用与计算
- 容器
- 微服务
- 中心化编排处理
- 以及更多

**购买门票**

**FOSDEM | Brussels, Belgium - 2018 年 2 月 3–4 日**：FOSDEM 是一个免费的开发者会议，成千上万名自由与开源软件的开发者聚在一起分享想法与技术。Carl Bergquist 正在负责 Cloud and Monitoring Devroom，CFP 现已开放。无需注册，所有人欢迎参加。如果你有兴趣在 FOSDEM 演讲，现在就提交你的议题！

## 本周推文

我们每周都会翻一遍 Twitter，找一个有意思、好看的 dashboard 展示出来！#monitoringLove

CoffeeTracker 1.0：借助 littleBits cloudbit 和 Grafana，跟踪 Squirro 办公室里每个人的咖啡消耗量……感谢 @ethanwbrown <https://t.co/rvozffWKOK>

> 非常酷。我一直很喜欢看 devops 之外那些新奇有趣的追踪用例，也很喜欢 littlebits！—— Harry Fuecks (@hfuecks) 2017 年 11 月 23 日

## Grafana Labs 正在招人！

我们热爱开源软件，也乐于迎接复杂挑战、去构建未来。我们的代码来自世界各地，我们也喜欢和社区一起工作。如果这听起来让你兴奋，那你运气不错——我们正在招人！

**查看我们的开放职位**

## 我们做得怎么样？

我很享受写这些周报，但也很好奇怎样才能把它们写得更好。在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com)发帖。帮我们把这份周报做得更好！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user)。

---

![4.6.2 修的是上面那条路径：Grafana 服务端自己按面板规则查 Prometheus、判阈值、发通知，与下面 Prometheus 自己配 Alertmanager 的路径互不相干。](/images/posts/grafana/063-timeshiftgrafanabuzz-1w-issue-23/01-grafana-prometheus-alerting.svg)

## 总结

- **4.6.2 是「按需升级」里最该升的一版**：只有 Prometheus 告警那条会影响功能，但影响的正是通知链路——告警不响比图不好看严重得多。
- **Grafana 告警 ≠ Prometheus 告警**：前者由 Grafana 求值并发通知，后者由 Prometheus 求值、Alertmanager 路由。选型的分水岭是「要不要分组、抑制、静默」。
- **两条 InfluxDB / Heatmap 的修复说明 2017 年 Grafana 的重心还在「把已有功能修顺」**，而不是扩数据源——同期 4.6.x 三个补丁版本，没有一个是新能力。
- **多副本 Grafana 的前提是状态外置**：Kubernetes 扩副本那篇文章读之前，先确认 dashboard 与用户数据已经放到共享数据库，否则扩出来的只是一堆各说各话的实例。
- **scripted dashboard 的代价是失去可视化编辑**：它适合指标名动态生成的场景，不适合频繁手工调版的场景，选之前先想清楚谁来维护这段 JS。
- 一句话：这一周没有大功能，只有一条「别再让告警白配」的修复，以及一个正在把 Grafana 变成可复制组件的社区。

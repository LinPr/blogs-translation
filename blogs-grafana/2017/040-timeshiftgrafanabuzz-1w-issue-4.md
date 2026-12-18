# timeShift(GrafanaBuzz, 1w) 第 4 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 4
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-4/
> 发布日期：2017-07-15

---

## 核心要点

- 这是 timeShift 周报的第 4 期，本篇是 2017 年 7 月中旬社区内容的汇总，不是产品发布公告。
- Grafana Labs 软件工程师 Alexander Zobnin 在圣彼得堡 Big Monitoring Meetup 的演讲《Democratizing Metrics with Grafana》系统讲了模板化、scripted dashboards、插件机制、告警引擎和 vNext 规划，是本期信息密度最高的一份材料。
- 插件目录已收录 **75 个以上**插件并保持每周新增；本期新上架的是从 quandl.com 取金融数据的 Finance Data Source。
- 本期 MVC（Most Valuable Contributor）是 jiamliang（Liang Jiameng），贡献是 DingTalk Notifier。
- 社区实践集中在两件事上：用 grafcli 一次性导出全部 dashboard 做备份，用 Docker 镜像让 dashboard 跨环境保持同步。
- 下一场线下活动是 7 月 19 日纽约 Grand Central Tech 的 Timescale 分享，主题是把 TimescaleDB 当作 Prometheus 的（作者自称「有点异端」的）后端。

## 导读

这一期周报回答的是「2017 年 7 月，人们在拿 Grafana 做什么」。答案能归成三类：把 Grafana 接到越来越杂的数据源上（Graphite、InfluxDB、Prometheus、Heapster），把 dashboard 当代码来管（grafcli 备份、Docker 镜像同步），以及在会上讲清楚 Grafana 本身怎么工作（模板化、插件、告警、vNext）。读完你能拿到一份 2017 年中的生态切片，也能看出当时还缺什么——没有 provisioning、没有 dashboard as code 的官方方案，所以社区只能自己造工具。

---

夏天过得真快！本周的 timeShift 有不少好文章可以分享，包括我们一位软件工程师做的 Grafana 演讲、Kubernetes 监控、用 grafcli 导出和备份 dashboard、在 AWS 上扩容 Graphite 等等。如果你最近看到过关于 Grafana 的文章，或者自己正在写，欢迎[联系我们](mailto:hello@grafana.com)，我们很乐意在这里推荐。

#### 来自博客圈

[**Democratizing Metrics with Grafana**](https://speakerdeck.com/alexanderzobnin/democratize-metrics-with-grafana)：Grafana Labs 软件开发者 Alexander Zobnin 最近在俄罗斯圣彼得堡的 Big Monitoring Meetup 上做了一次很棒的演讲。这是一次内容相当全面的分享，既讲了 Grafana Labs 的团队文化、这个开源项目的历史，也深入拆解了模板化（templating）、scripted dashboards、插件的工作方式、告警引擎，以及 vNext 里会有什么。强烈建议翻一遍他的幻灯片。

- [**Kubernetes, Prometheus and Grafana**](https://www.youtube.com/watch?v=2h9mNMpgY58)：在这篇博客加视频里，Thaddeus Elms 探讨了 Kubernetes 里的 autoscaling，以及环境被压到高负载时该如何监控。
- [**Export/backup all Grafana dashboards at once**](https://blog.dictvm.org/export-all-grafana-graphs/)：Daniel 介绍了 [grafcli](https://github.com/m110/grafcli)——一个用 Python 写的 Grafana 命令行工具，可以一次性导出你所有的 dashboard。
- [**Scaling Graphite on AWS**](https://community.zuora.com/t5/Engineering-Blog/Scaling-Graphite-on-AWS/ba-p/18621)：这篇文章记录了 Zuora 在混合环境里扩容 Graphite 的历程。文中还提到了我们的朋友 Jason Dixon 和他的书 [Monitoring Graphite](http://shop.oreilly.com/product/0636920035794.do)，以及他做的一份 Graphite Carbon Metrics dashboard——你现在就可以[导入到 Grafana](https://grafana.com/dashboards/311?utm_source=blog&utm_campaign=timeshift_4&pg=timeshiftgrafanabuzz-1w-issue-4&plcmt=in-text)。
- [**InfluxDB+Grafana Persistence and Graphing**](https://community.openhab.org/t/influxdb-grafana-persistence-and-graphing/13761)：这篇教程带你安装 InfluxDB 和 Grafana，并把它们接到 openHAB 上，用来监控智能家居里的设备。
- [**Introducing Matomy's New Monitoring Solution: InfluxDB – Grafana**](http://www.matomy.com/blog/meet-matomys-new-monitoring-solution-influxdb-grafana/)：Matomy 讲述了自己为了更好的性能、精度和存储，如何升级原有的 Graphite 监控栈。
- [**Automated Monitoring with Grafana and Prometheus**](https://serradev.wordpress.com/2017/06/12/automated-monitoring-with-grafana-and-prometheus/)：dashboard 一改就要在各个环境之间同步一遍，这事很烦。在这篇文章里，Fabio 展示了他做的 Docker 镜像如何让 Grafana dashboard 在不同环境间保持一致。
- [**How to Utilize the Heapster+InfluxDB+Grafana Stack in Kubernetes for Monitoring Pods**](https://dzone.com/articles/how-to-utilize-the-heapster-influxdb-grafana-stack)：当你已经搭好 Kubernetes 集群、构建并跑起了应用或微服务的 Docker 镜像，下一步就是配一套像样的监控和告警机制。这篇文章带你一步步在 Kubernetes 里搭起三个开源工具，用来监控 worker node、pod 和 service。

![本周文章的监控栈全景：左侧三类数据源各自流向 Grafana，右侧是真正落地的使用场景；底部是社区自发补上的仪表盘工程化手段——grafcli 备份、Docker 镜像同步、DingTalk 告警。](/images/posts/grafana/040-timeshiftgrafanabuzz-1w-issue-4/01-ecosystem-map.svg)

#### 插件与仪表盘

插件是扩展 Grafana 能力的好办法，社区里也涌现了不少出色的插件开发。目前我们的目录里已经发布了 **75 个以上**插件，而且每周还有新的加进来。在 GrafanaCloud 上点一下就能装，在自建 Grafana 上用一条简单的 cli 命令也能装。

**新插件**

**Finance Data Source**：这个新插件把 quandl.com 的金融数据画成时序图。这个数据源提供了探索各类数据集所需的一切，你也可以直接在 Grafana 里看具体股票和权益的价格。

**立即安装**（Install Now）

#### 本周 MVP（Most Valuable Contributor）

每周我们会表彰一位 Grafana 贡献者，感谢他/她的所有 PR、bug 报告和反馈。很多修复和改进都来自我们出色的社区！

**jiamliang（Liang Jiameng）**

感谢你添加了 DingTalk Notifier！

> 💡 **译注**：DingTalk Notifier 是 Grafana 告警的「通知渠道」（notification channel）实现，作用是让告警触发后直接把消息推到钉钉群，而不是发邮件。2017 年 Grafana 的告警渠道是插件化的：内置 email、Slack、PagerDuty 等，其他渠道靠社区提交 plugin 补。这也是当时中国团队最常提的需求之一——内部沟通在钉钉上，监控告警自然也要落到钉钉。

#### 本周推文

我们很喜欢大家在 Twitter 上晒自己的 Grafana dashboard。让所有人都羡慕一下——把你那张超酷的 dashboard 截图发出来，带上 #monitoringLove。

本周的推文来自 Stack Overflow 的 @Nick\_Craver。dashboard 很好看，Nick！请期待我们后续与 Stack Overflow 的案例研究，讲讲他们是怎么用 Grafana 的。

> Good morning from the Stack Overflow Denver data center. We'll be exercising this DR data center by taking full load for the next 2 weeks. [pic.twitter.com/Y6ugDqlLCM](http://pic.twitter.com/Y6ugDqlLCM)
>
> — Nick Craver (@Nick\_Craver) July 10, 2017

#### 即将举行的活动

我们很喜欢大家在 meetup 和会议上讲 Grafana。

**2017 年 7 月 19 日 星期三 - 18:30 | Grand Central Tech**

335 Madison Avenue, New York, NY

Timescale 的团队会讲 TimescaleDB、它作为 Prometheus 后端（他们自己说这有点异端）的用法，以及如何在 Grafana 里把这些数据漂亮地可视化出来。

**报名参加这个免费活动**（RSVP to this Free Event）

#### 你怎么看？

很难相信这已经是 timeShift 的第 4 期了！我们想知道自己做得怎么样：这些每周汇总对你有用吗？我们会继续调整格式，但也欢迎你随时提意见。可以在下面评论这篇文章，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_4&pg=timeshiftgrafanabuzz-1w-issue-4&plcmt=in-text)发帖。有你的帮助，我们能做得更好。

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们 [Facebook](https://www.facebook.com/grafana) 点赞，加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_4&pg=timeshiftgrafanabuzz-1w-issue-4&plcmt=in-text)。

> 💡 **译注**：文中反复出现的 "scripted dashboard" 是 2017 年 Grafana 唯一的「动态 dashboard」手段：URL 上挂 `script=` 参数，由服务端执行一个 JS 文件来生成整份 dashboard JSON，可以在渲染前先去别的系统取元数据。它和 dashboard as code 不是一回事——脚本产出的是运行时的 dashboard，改完不落盘、不进 Git，所以同一时期社区才需要 grafcli 这类工具把 dashboard 导出来存进版本库。

---

## 总结

- **这一期是生态切片，不是功能发布**：信息价值在于看到 2017 年中的 Grafana 被接在哪些数据源上，以及社区自己补了哪些能力，而不是「本周出了什么新特性」。
- **插件目录 75+ 是一个信号**：数据源和通知渠道的扩展已经主要由社区驱动，Grafana Labs 只维护目录和一键安装通道，官方内置渠道之外的需求都走插件。
- **仪表盘工程化还是空白区**：grafcli 导出备份、Docker 镜像做跨环境同步，两条路线都在解决「dashboard 怎么像代码一样管」这个问题，也说明当时还没有官方的 provisioning 方案。
- **Heapster 时代的技术栈要放在时间坐标里看**：Heapster + InfluxDB + Grafana 是当时 Kubernetes 监控的标准三件套，但它随后被 metrics-server 与 Prometheus 生态取代，读这类教程要注意时效。
- 一句话：第 4 期的主题是「社区把 Grafana 拼成了自己的监控平台」，而官方还欠一块拼图——dashboard 的版本化与自动下发。

# 别错过本周的「Prometheus 与 Grafana Cloud 入门」网络研讨会

> 原文标题：Don’t miss the Intro to Prometheus and Grafana Cloud webinar this week
> 原文链接：https://grafana.com/blog/dont-miss-the-intro-to-prometheus-and-grafana-cloud-webinar-this-week/
> 发布日期：2021-04-22

---

## 核心要点

- 直播时间：2021 年 4 月 22 日 12:30 ET / 16:30 UTC，时长 1 小时，主讲人是 Prometheus 项目维护者 Goutham Veeramachaneni。
- 内容分两段：先讲 Prometheus 为什么成了 Kubernetes 与现代云原生系统监控的事实标准，再现场演示在 Grafana Cloud 上把它跑起来有多快。
- 面向完全没碰过 Prometheus 的新手，卖点是「几分钟内让 metrics 和告警工作起来」，而不是深水区的调优细节。
- 报名入口开放；当时 Grafana Cloud 刚上线新的免费与付费套餐，可按用例自行选择。

## 导读

这是一则为 2021 年 4 月 22 日一场入门级直播做的报名通告，回答的问题是「这一小时值不值得挤出来」。值得，因为讲者不是市场人员，而是 Prometheus 项目的维护者本人；演示环境也不是从零自建，而是 Grafana Cloud 托管的 Prometheus——也就是把 Prometheus 最难的那部分运维接管掉之后的形态。读完你会知道这场会覆盖什么、适合谁听，以及 2021 年「用托管服务入门 Prometheus」为什么是一条现实路径。

---

明天（4 月 22 日）12:30 ET / 16:30 UTC，欢迎参加一场入门级的 Prometheus 直播网络研讨会，主讲人是该项目维护者 Goutham Veeramachaneni。

在这场一小时的研讨会上，Goutham 会先概述这个开源项目——它已经成为监控 Kubernetes 和现代云原生系统的事实标准。之后他会演示，用 [Grafana Cloud（我们可组合的可观测性平台）](https://grafana.com/products/cloud/) 上手 Prometheus 有多容易。面向 Prometheus 的完全新手，他会展示 Grafana Labs 团队为了让 Prometheus 变得极易采用和易用都做了哪些工作：几分钟内就能让 metrics 和告警跑起来。

> 💡 **译注**：把「入门 Prometheus」和「用 Grafana Cloud 演示」放在同一场会里，是刻意的组合。原生 Prometheus 是单进程、本地 TSDB、不带内建的高可用和长期存储，想让它「能用」通常要先解决数据保留、扩容和双副本去重这几件事——对新手来说，这些运维细节比写第一条 PromQL 难得多。托管的 hosted Prometheus 用 remote_write 把数据接走，这些负担被平台吸收，于是入门成本从「搭一套存储」降到了「申请一个端点 + 一个 API key」。这也解释了文案里「几分钟」这个说法的底气。

[在这里报名「Prometheus 与 Grafana Cloud 入门」](https://grafana.com/go/webinar/intro-to-prometheus-and-grafana/)。如果你还没在用 Grafana Cloud，我们新推出了免费和付费套餐，覆盖各种用例——[现在就可以免费注册](https://grafana.com/auth/sign-up/create-user/)。

---

## 总结

- **这是通告，不是教程**：文章本身只有报名信息和一场会的 PR 描述，真正的技术内容在直播里，别指望从这篇里学到 Prometheus 用法。
- **讲者身份是这个活动的核心资产**：维护者本人讲入门，意味着路线图、默认值和常见坑的说法都更接近上游真实状态，而不是转述。
- **入门路径的选择被明确指向托管**：一小时里能讲完「装好 + 出图 + 告警」，前提是环境已经替你把存储和高可用处理掉了。
- 一句话：这场会的定位是「让完全没接触过 Prometheus 的人在 60 分钟内看到第一个可用的告警」。

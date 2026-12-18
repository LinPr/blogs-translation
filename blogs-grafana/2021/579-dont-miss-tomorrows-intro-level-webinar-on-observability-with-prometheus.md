# 别错过明天这场 Prometheus 可观测性入门级网络研讨会

> 原文标题：Don’t miss tomorrow’s intro-level webinar on observability with Prometheus
> 原文链接：https://grafana.com/blog/dont-miss-tomorrows-intro-level-webinar-on-observability-with-prometheus/
> 发布日期：2021-01-21

---

## 核心要点

- Grafana Labs 社区总监、Prometheus maintainer Richard “RichiH” Hartmann 主讲，时间是 2021 年 1 月 21 日 12:30 ET / 17:30 UTC。
- 内容定位是入门：现代云负载的有效可观测性概览，重点深入 Prometheus —— 聚焦指标与告警、改变了全世界做监控方式的开源项目。
- 讲的不是单点工具，而是三大支柱 metrics / logs / traces 各自是什么、彼此怎么串联起来。
- 会指出哪些工具「保证能一起好好工作」，也就是选型时不必自己验证的兼容组合。
- 无法看直播也能拿到回放：注册后邮件里会给点播链接。

## 导读

这是一篇只有一天的会前通知，信息量不在技术细节而在两件事：谁讲、以及讲什么。RichiH 作为 Prometheus maintainer 来讲「可观测性入门」，意味着内容会带着项目内部视角去解释 Prometheus 为什么长成现在这个样子。读完你能判断这场分享是否值得占用一小时，也能顺手拿到报名入口和回放机制。

---

对可观测性感兴趣，但被一堆流行词绕晕了？明天来参加一场入门级网络研讨会，主题是可观测性、Prometheus 以及更多，主讲人是 Grafana Labs 社区总监、[Prometheus](https://grafana.com/oss/prometheus/?pg=dont-miss-tomorrows-intro-level-webinar-on-observability-with-prometheus&plcmt=in-text) maintainer [Richard ‘RichiH’ Hartmann](https://grafana.com/author/richih/?pg=dont-miss-tomorrows-intro-level-webinar-on-observability-with-prometheus&plcmt=in-text)。[报名参加直播](https://grafana.com/go/webinar/intro-to-observability-with-prometheus/?pg=blog&plcmt=in-text)，时间是 1 月 21 日 12:30 ET / 17:30 UTC。

在这场研讨会上，Richi 会给出针对现代云负载的有效可观测性概览，其中包括对 Prometheus 的深入介绍——这个聚焦指标与告警的领先开源项目，已经改变了全世界做监控和可观测性的方式。研讨会还会讲到可观测性的三大支柱（metrics、logs、traces）、它们之间如何串联，以及那些「保证能一起好好工作」的工具组合。

> 💡 **译注**：注意这里把「三大支柱」和「保证能一起工作的工具」并列宣讲。2021 年初正是这个说法被最广泛使用的时期，它的实际作用是给选型划边界：metrics 用 Prometheus、logs 用 Loki、traces 用 Tempo，三者靠统一的 label 与 exemplar 打通。后来业界对「三大支柱」这个隐喻有颇多批评（它暗示三种信号彼此独立），但在当时它确实解决了新手最常问的那句「我到底该先装哪一个」。

如果赶不上直播，会有录像。现在就[注册](https://grafana.com/go/webinar/intro-to-observability-with-prometheus/?pg=blog&plcmt=in-text)，以便收到按需观看的链接。

想[快速上手可观测性](https://grafana.com/blog/2021/01/13/how-to-get-started-quickly-with-metrics-logs-and-traces-using-grafana-cloud-integrations/?pg=dont-miss-tomorrows-intro-level-webinar-on-observability-with-prometheus&plcmt=in-text)？我们[刚发布了新的 Grafana Cloud 免费与付费方案](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=dont-miss-tomorrows-intro-level-webinar-on-observability-with-prometheus&plcmt=in-text)，适配各种使用场景——[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

> 💡 **译注**：这场分享和文末推荐的两篇博客其实是同一套动作——Integrations 解决「装上就有数据」，新的免费方案解决「装得起」，入门课解决「知道该装什么」。三者一起，才把可观测性从「先自建一套 Prometheus」变成一条新手走得通的产品化路径；这也解释了为什么 Grafana 在这个时间点上密集发布这三件事。

---

## 总结

- **这是通知而非教程**：真正的信息只有主讲人、时间、主题范围和回放方式四件事。
- **主讲人身份就是内容质量的信号**：Prometheus maintainer 讲入门课，通常会讲清设计取舍，而不只是操作步骤。
- **入门内容的落点是「串联」**：三大支柱各自是什么只是铺垫，怎么把它们连起来、哪些组合开箱即用才是重点。
- **注册即锁定回放**：错过直播不影响，但必须先报名才拿得到点播链接。
- 一句话：如果你当时刚开始接触可观测性、又被名词绕晕，这一小时值得花。

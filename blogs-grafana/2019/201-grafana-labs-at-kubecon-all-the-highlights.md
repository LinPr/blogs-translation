# KubeCon 上的 Grafana Labs：全场亮点回顾

> 原文标题：Grafana Labs at KubeCon: All the Highlights
> 原文链接：https://grafana.com/blog/grafana-labs-at-kubecon-all-the-highlights/
> 发布日期：2019-06-01

---

## 核心要点

- 2019 年 KubeCon + CloudNativeCon EU（巴塞罗那）上，Grafana Labs 团队交付了 4 场演讲加 1 场主题演讲（keynote），面向数千名参会者。
- 主题演讲「What is the Future of Observability?」由产品副总裁 Tom Wilkie 与 Red Hat 的 Frederic Branczyk 共同完成，聚焦可观测性领域正在冒头的新进展。
- Loki 那场讲的是「走向 GA」的进展，并首次预览了新查询语言 LogQL，现场站席满员（standing-room-only）。
- Cortex 有两场：一场面向入门（和 Weaveworks 的 Bryan Boreham 一起讲怎么起一个自己的 Cortex 集群），一场深入（微服务化部署、云存储选型、性能调优）。
- UX 总监 David Kaltschmidt 那场讲了 Kubernetes 仪表盘的最佳实践，落点是「睡眠不足的值班工程师也能用」。
- 这篇本身就是一份带链接的索引，每条链接指向对应的回顾长文或视频。

## 导读

这是一篇典型的会后汇总贴：2019 年巴塞罗那 KubeCon 上 Grafana Labs 一共讲了五场，官方把每场的回顾文章链接汇总在一处，顺带给出选题脉络——可观测性的未来、Loki 冲 GA 与 LogQL、Cortex 的入门与深入、以及 Kubernetes 仪表盘方法。它本身不是技术长文，价值在于一张「该从哪读起」的地图：想了解新查询语言就看 Loki 那篇，想自己搭长期存储就看 Cortex 两篇，想改善值班体验就看仪表盘那篇。读完这页你能快速决定深挖哪一篇，而不必在数十场会议录像里盲找。

---

在巴塞罗那的 KubeCon + CloudNativeCon EU 上，Grafana Labs 团队在数千名参会者面前交付了四场广受好评的演讲，外加一场主题演讲。如果你错过了大会（或者想再看一遍这些场次！），可以点下面的链接看我们的回顾文章，或者直接看视频。

- [主题演讲：可观测性的未来是什么？](https://grafana.com/blog/2019/05/27/grafana-labs-at-kubecon-what-is-the-future-of-observability/?pg=grafana-labs-at-kubecon-all-the-highlights&plcmt=in-text) Grafana Labs 产品副总裁 Tom Wilkie 与 Red Hat 的 Frederic Branczyk 一起审视了可观测性领域一些正在兴起的新进展。
- [Grafana Loki：像 Prometheus，但面向日志](https://grafana.com/blog/2019/05/23/grafana-labs-at-kubecon-lokis-march-toward-ga/?pg=grafana-labs-at-kubecon-all-the-highlights&plcmt=in-text) Tom Wilkie 讲了 Loki 走向 GA 的历程，并在一屋子站着的听众面前预览了新的 LogQL 查询语言。
- [Cortex 入门](https://grafana.com/blog/2019/05/21/grafana-labs-at-kubecon-the-latest-on-cortex/?pg=grafana-labs-at-kubecon-all-the-highlights&plcmt=in-text) Tom Wilkie 和 Weaveworks 的 Bryan Boreham 演示了上手自己的 Cortex 集群有多容易——Grafana Cloud 的托管 Prometheus 背后用的就是这套技术。
- [Cortex 深入](https://grafana.com/blog/2019/05/30/grafana-labs-at-kubecon-awesome-query-performance-with-cortex/?pg=grafana-labs-at-kubecon-all-the-highlights&plcmt=in-text) Tom 和 Bryan 更深入地拆解了 Cortex：怎么把它作为一组微服务来运行、如何在多种云存储方案之间做选择、以及如何调优 Cortex 以获得最佳性能。
- [给睡眠不足的值班工程师的无懈可击 Kubernetes 仪表盘](https://grafana.com/blog/2019/05/29/grafana-labs-at-kubecon-foolproof-kubernetes-dashboards-for-sleep-deprived-on-calls/?pg=grafana-labs-at-kubecon-all-the-highlights&plcmt=in-text) Grafana Labs 的 UX 总监 David Kaltschmidt 演示了 Kubernetes 场景下的最佳仪表盘方法。

> 💡 **译注**：为什么一场会议的五场演讲值得单独汇总成一篇文章？因为这几场的选题恰好构成一条完整的采用路径，而不是零散的话题堆叠。可观测性的未来那场是「为什么」，讲方向；Loki 与 Cortex 两场是「用什么」，讲存储与查询这两类基础设施——Loki 面向日志、Cortex 面向指标，而它们共享同一个设计哲学：复用 Prometheus 生态的心智模型（LogQL 之于 PromQL，Cortex 之于 Prometheus 本身）；最后仪表盘那场是「怎么用」，把前面讲的数据真正接到值班工程师的眼睛上。理解了这条脉络，你就会发现那几年 Grafana 的产品线不是各做各的，而是在围绕「LGTM 栈」逐步补齐信号类型并保持查询语言一致。

## 总结

- 这篇是索引而非正文：五条链接对应五场演讲，Grafana Labs 的选题集中在可观测性方向、Loki、Cortex 与 Kubernetes 仪表盘四个主题。
- Cortex 被安排了两场（入门 + 深入），说明当时它是团队投入最重的技术方向，也是 Grafana Cloud 托管 Prometheus 的底座。
- Loki 那场的看点不是「又一个日志系统」，而是 LogQL 的首次预览——把日志查询拉到与 PromQL 同构的语法模型上。
- 仪表盘那场的方法论面向值班场景，与「查询性能」这类基础设施话题互补：一个解决「数据取不回来」，一个解决「取回来了看不懂」。
- 阅读顺序建议：先看主题演讲建立背景，再按自己关心的信号类型（日志 → Loki，指标 → Cortex）深入，最后用仪表盘那篇收口。


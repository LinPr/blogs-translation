# 补课：Grafana Labs 在 KubeCon 上的所有演讲都在这里了

> 原文标题：ICYMI: Find All the Grafana Labs Talks at KubeCon Here
> 原文链接：https://grafana.com/blog/icymi-find-all-the-grafana-labs-talks-at-kubecon-here/
> 发布日期：2019-11-30

---

## 核心要点

- 这是一份 2019 年 KubeCon + CloudNativeCon 的 Grafana Labs 演讲索引，六个议题全部附有回顾文章链接，除了最后一场 Prometheus 入门只有现场、没有回顾。
- Joe Elliott 讲的是从 sidecar 出发的 Kubernetes 原生调试法，可以低开销地对应用做 profiling，不必装包、也不改动节点。
- Tom Wilkie 的「Blazin' Fast PromQL」拆解了 Cortex 加速 PromQL 的一系列技术，并说明同样的优化如何用在 Thanos 和 Prometheus 上。
- Goutham Veeramachaneni 讲了「我们是怎么 DDoS 掉自己 Cortex 的」，聚焦 Day 2 运维：容量规划、查询性能调试、整体健康监控。
- 同一对讲者还讲了云原生架构的单体/微服务之争，给出的答案是 Thanos、Loki、Cortex 共用的那套「单二进制既能当单体又能按微服务扩」。
- Björn Rabenstein 把 *The Site Reliability Workbook* 的原则落到 Prometheus 的延迟 SLO 告警上；Prometheus 入门则由 Ganesh Vernekar 与 Fastly 的 Matt Layher 主讲。

## 导读

KubeCon 的走廊对话（hallway track）往往比议程更吸引人，代价是你要错过自己清单上的场次。这份索引就是给「错过了」或「想补看」的人准备的：六场来自 Grafana Labs 的演讲，按主题从调试、查询加速、SLO 告警到架构取舍排开，每条都附了回顾文章。读完你能快速判断哪几篇值得展开——如果你的关注点在性能，重点看 PromQL 与 Cortex 那两场；如果在可靠性工程，看延迟 SLO 那场；如果在架构选型，看单体与微服务那场的结论。

---

无论你是完全没去这届 KubeCon，还是忙着在走廊里寒暄、没能赶完清单上的所有场次，都不用担心。Grafanista 们的演讲可以在这里一次补齐：

### 《Debugging Live Applications the Kubernetes Way》—— Joe Elliott

Elliott 现场演示了一种直截了当、Kubernetes 原生的办法：从 sidecar 开始调试应用。它可以对应用做低影响的 profiling，既不用安装软件包，也不必把节点改得一团乱。回顾文章在[这里](https://grafana.com/blog/2019/11/26/kubecon-recap-how-to-debug-live-applications-in-kubernetes/?pg=icymi-find-all-the-grafana-labs-talks-at-kubecon-here&plcmt=in-text)。

### 《Blazin' Fast PromQL》—— Tom Wilkie

Wilkie 讲了一系列 Cortex 用来加速 PromQL 查询的技术，并演示了如何借助这些技术，在 Thanos 和 [Prometheus](https://grafana.com/oss/prometheus/?pg=icymi-find-all-the-grafana-labs-talks-at-kubecon-here&plcmt=in-text) 上也拿到同样的改进。回顾文章在[这里](https://grafana.com/blog/2019/12/18/even-more-blazin-fast-promql/?pg=icymi-find-all-the-grafana-labs-talks-at-kubecon-here&plcmt=in-text)。

### 《How to Include Latency in SLO-Based Alerting》—— Björn "Beorn" Rabenstein

这位 Prometheus maintainer 拆解了如何把 *The Site Reliability Workbook* 里的原则，落到 Prometheus 中基于延迟的 SLO 上。回顾文章在[这里](https://grafana.com/blog/2019/11/27/kubecon-recap-how-to-include-latency-in-slo-based-alerting/?pg=icymi-find-all-the-grafana-labs-talks-at-kubecon-here&plcmt=in-text)。

### 《Every Way We DDoSed Our Cortex》—— Goutham Veeramachaneni

这位 Cortex contributor 分享了这个「分布式版 Prometheus」的 Day 2 运维经验：容量规划、查询性能调试，以及整体健康监控。回顾文章在[这里](https://grafana.com/blog/2019/12/02/kubecon-recap-configuring-cortex-for-maximum-performance-at-scale/?pg=icymi-find-all-the-grafana-labs-talks-at-kubecon-here&plcmt=in-text)。

### 《Cloud Native Architecture: Monoliths or Microservices?》—— Goutham Veeramachaneni 与 Ed Welch

两人针对微服务的一个常见痛点——配置与部署过于复杂——给出了一个正在 Thanos、Loki 和 Cortex 中使用的解法：一个单二进制应用，既能当单体跑，也能按微服务横向扩展。回顾文章在[这里](https://grafana.com/blog/2019/12/03/kubecon-recap-cloud-native-architecture-monoliths-or-microservices/?pg=icymi-find-all-the-grafana-labs-talks-at-kubecon-here&plcmt=in-text)。

### 《Intro: Prometheus》—— Ganesh Vernekar 与 Fastly 的 Matt Layher

两人带来一份 Prometheus 入门：它的多维数据模型、强大的查询语言、与系统和服务监控各方面的集成，以及相对传统监控系统的优势。

> 💡 **译注**：为什么一份「演讲清单」里最值得看的是第五场？因为「单二进制既能当单体又能按微服务扩」不是一个部署技巧，而是一个关于边界的判断：Thanos、Loki、Cortex 都是先把各组件实现成同一个二进制里的不同 target，再用 `-target=all` 之类的开关拼成单体。好处是本地开发与小型部署只需要一个进程，规模化时同一份代码换个 target 就变成分布式；代价是二进制变大、组件之间的耦合被藏进编译期，一旦某个组件需要独立升级节奏就会很难受。听起来像「两个都要」，实际是「先接受耦合并把它做成开关」。

---

## 总结

- **这份索引的价值在于分流**：六场演讲按主题分布得很开，先看标题判断自己属于哪条线（性能 / 可靠性 / 架构 / 入门），比从头刷一遍高效得多。
- **Cortex 是这份清单的隐藏主线**：PromQL 加速、Day 2 运维、单体与微服务的取舍、延迟 SLO，四场都在不同角度讲同一个系统，连起来看等于一次 Cortex 专题。
- **「演讲回顾」与原始演讲不等价**：回顾文章是二手整理，关键的数字与图示往往被压缩掉了；真正要落地参数时，仍应回到演讲录像与代码。
- **入门场次反而没有回顾文章**：Prometheus 入门那场只留了现场，说明基础内容在社区里已有大量等价材料——真要入门，官方文档比任何回顾都可靠。
- 一句话：一次大会里同一家公司的多场演讲，拼起来往往比单场更有信息量，因为你能看到同一个系统在不同抽象层级上的样子。

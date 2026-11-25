# KubeCon + CloudNativeCon 前瞻：看看我们关于 Prometheus、Cortex 等的演讲

> 原文标题：KubeCon + CloudNativeCon preview: Watch our talks about Prometheus, Cortex, and more
> 原文链接：https://grafana.com/blog/kubecon-cloudnativecon-preview-watch-our-talks-about-prometheus-cortex-and-more/
> 发布日期：2020-11-11

---

## 核心要点

- Grafana Labs 在 KubeCon + CloudNativeCon North America（虚拟场）共有 5 场演讲，分布在 11 月 17 日至 20 日，全部可在线参加，报名当时仍未截止。
- 与 Prometheus 相关的有两场：11 月 18 日 Björn Rabenstein 与 Richard Hartmann 联同 Julius Volz、Bartlomiej Płotka 讲指标监控与告警的演进；11 月 19 日 Tom Wilkie 与 Microsoft 的 Ken Haines 讲用 Cortex 扩展 Prometheus。
- Jaeger 相关同样两场：11 月 17 日 Joe Elliott 的 Getting Started with Jaeger 闪电演讲，11 月 19 日 Annanay Agarwal 与 Yuri Shkuro、Povol Loffay 的 Jaeger Deep Dive。
- 11 月 20 日 Richard Hartmann 与 Bartlomiej Płotka 介绍 2020 年新成立的 CNCF SIG Observability，包括目标与参与方式。
- Expo Hall 的项目展区设有 Prometheus Booth，Grafana Labs 的 Prometheus maintainer 会在现场交流。

## 导读

这是一篇会议前瞻，回答的是「KubeCon NA 2020 上 Grafana Labs 的人在哪、讲什么、值不值得蹲」。信息量集中在时间表上：五场演讲覆盖 Jaeger、Prometheus、Cortex 与 SIG Observability 四条线，且能看出这些项目的维护者高度交叉——同一个人既在 Prometheus 维护者名单里，也在新成立的 SIG 里。读完你能排出自己的观看顺序，也能理解 2020 年这个时间点上 CNCF 可观测性生态的组织形态。

---

下周举行的 KubeCon + CloudNativeCon North America（虚拟场）上，Grafana Labs 团队成员将与数千名参与者一起参加这场 CNCF 的旗舰活动。现在报名还来得及，[注册通道仍然开放](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)。

以下是在会议期间你能找到 Grafana Labs 团队成员的地方：

## 演讲

### [Getting Started with Jaeger](https://sched.co/fGW8)

**11 月 17 日（周二）美东时间下午 2:55**

Grafana Labs 资深后端工程师、Jaeger maintainer Joe Elliott 带来一场闪电演讲，讲 Jaeger 架构、安装以及在 Kubernetes 集群中配置的基础知识。

### [Evolution of Metric Monitoring and Alerting: Upgrade Your Prometheus Today](https://sched.co/ekHn)

**11 月 18 日（周三）美东时间下午 3:00**

Grafana Labs 的 Björn Rabenstein 与 Richard Hartmann 与同为 Prometheus maintainer 的 Julius Volz、Bartlomiej Płotka 一起，在这场 session 里聊 [Prometheus](https://grafana.com/oss/prometheus/) 周边持续扩张的生态。演讲会给出用 Prometheus 做基础指标监控与告警的示例，也会讲进阶用法，以及如何使用最新特性。

### [Intro to Scaling Prometheus with Cortex](https://sched.co/ekHh)

**11 月 19 日（周四）美东时间下午 2:55**

Grafana Labs 产品 VP、Cortex 联合创造者 Tom Wilkie 与 Microsoft 的 Ken Haines 讨论如何上手这个 CNCF 孵化项目，用它在大规模场景下运行 Prometheus。

### [Jaeger Deep Dive](https://sched.co/ekGR)

**11 月 19 日（周四）美东时间下午 2:55**

Grafana 的 Annanay Agarwal 与 Jaeger 创造者 Yuri Shkuro、maintainer Povol Loffay 一起讨论近期特性与集成，以及这个已毕业 CNCF 项目的 roadmap。

> 💡 **译注**：注意这里并排列出的三个身份标签——「创造者」「maintainer」「某公司的工程师」——正是 CNCF 项目治理的常态：项目的决定权在 maintainer 集体，而 maintainer 分散在多家公司。Grafana Labs 的人在 Jaeger、Prometheus 里都是 maintainer 而非拥有者，所以这类演讲的定位是同步 roadmap 与用法，不是发布自家产品。理解这一点，也就理解了为什么同一批人会在五个不同项目里反复出现。

### [Observing Cloud Native Observables with the New SIG Observability](https://sched.co/ekFx)

**11 月 20 日（周五）美东时间下午 4:00**

Richard Hartmann 与 Bartlomiej Płotka 将介绍他们今年新创立的 CNCF 可观测性特别兴趣小组（SIG Observability），包括其目标、目的以及如何参与。

## 在 Expo Hall

Prometheus Booth 位于 Expo Hall 的 Project Pavilion。来自 Grafana Labs 的 Prometheus maintainer 会在场，可以聊 Prometheus 项目的最新进展。

希望在展会期间安排会面的媒体与行业分析师，可以发邮件到 [grafana@offleashpr.com](mailto:grafana@offleashpr.com)。

期待在 KubeCon + CloudNativeCon North America 与你（虚拟地）相见！

## 总结

- **这是一份时间表，不是技术文章**：五场演讲的实用价值在于按项目线（Jaeger / Prometheus / Cortex / SIG）安排观看顺序，两场在 11 月 19 日同一时段，需要取舍。
- **项目维护者高度交叉**：同一批人同时出现在 Prometheus、Jaeger 与新建的 SIG Observability 里，这是 CNCF 生态的正常形态，也意味着「某公司讲某项目」不等于「该项目属于某公司」。
- **Cortex 的定位要记清**：2020 年 11 月它还是 CNCF 孵化项目，讲的是「用 Cortex 扩展 Prometheus」而不是替代 Prometheus。
- **SIG Observability 是这一年的新增变量**：它不产出软件，产出的是跨项目的规范与协作方式，长期影响比单场演讲更大。
- 一句话：如果想从这次会议里带走可复用的东西，优先看 Prometheus 演进与 SIG Observability 这两场。

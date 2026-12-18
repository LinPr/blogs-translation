# KubeCon + CloudNativeCon Europe 2021 前瞻：Grafana Labs 团队成员谈 Cortex、Prometheus、可观测性与分布式追踪

> 原文标题：KubeCon + CloudNativeCon Europe 2021 preview: Grafana Labs team members talk about Cortex, Prometheus, observability, and distributed tracing
> 原文链接：https://grafana.com/blog/kubecon-cloudnativecon-europe-2021-preview-grafana-labs-team-members-talk-about-cortex-prometheus-observability-and-distributed-tracing/
> 发布日期：2021-05-04

---

## 核心要点

- Grafana Labs 在 KubeCon + CloudNativeCon Europe 2021（5 月 4 日开幕，全线上）共有 6 场分享，集中在 5 月 5 日至 7 日三天。
- 6 场里有 3 场讲 Cortex：多租户总览、从厂商项目到社区项目的演进史、以及 shuffle sharding 的隔离效果。
- Cortex 专场会介绍一个刚加上的管理员能力——跨多个 tenant 的查询，这是多租户系统里长期缺的一环。
- Jaeger 专场的重点不是入门，而是「下一步」：把 Jaeger 建在 OpenTelemetry Collector 之上。
- CNCF SIG Observability 汇报自 2020 年夏天成立以来的工作与后续计划，讲者是 Richi Hartmann 与 Red Hat 的 Bartlomiej Plotka。
- 两场被排在同一个时段（周四 12:25–13:00）：Cortex 社区演进与 Jaeger Deep Dive 只能二选一。

## 导读

这是一篇会议前瞻，回答的是「欧洲 KubeCon 上 Grafana Labs 讲了什么、哪几场值得排进日程」。结论是内容高度集中在三块：Cortex 的工程与社区、Prometheus 的现状与路线、以及 Jaeger 向 OpenTelemetry 的靠拢。读者读完能拿到完整的时间表、每场的具体议题，以及一个实用细节——CEST 与北京时间的换算关系，免得算错点开时直播已经结束。文末还给了会后继续跟进的入口。

---

云原生爱好者们集合！[KubeCon + CloudNativeCon Europe 2021](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 于 5 月 4 日开幕，Grafana Labs 的团队成员将在这场线上大会的演讲中分享他们的经验。（现在仍然可以[注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/)获取参会权限！）

把下面的日期和时间记进日历——会议期间，你可以在 CNCF Slack 工作区里我们的频道 **#6-kubecon-grafana-labs** 找到我们。

### [Cortex：多租户、可扩展的 Prometheus](https://kccnceu2021.sched.com/event/iE7M/cortex-multi-tenant-scalable-prometheus-bryan-boreham-weaveworks-jacob-tlisi-grafana-labs?iframe=yes&w=100%25&sidebar=yes&bg=no)

**5 月 5 日（周三）15:05 - 15:40 CEST** Grafana Labs 高级软件工程师 [Jacob Lisi](https://grafana.com/author/jacob/) 与 Weaveworks 的 Bryan Boreham 一起，概述 [Cortex](https://grafana.com/oss/cortex/)——那个用来给 [Prometheus](https://grafana.com/oss/prometheus/) 做扩展的 CNCF 孵化项目。他们会带来项目最新动态，并深入讲解最近新增的管理员功能：跨多个 tenant 查询。

> 💡 **译注**：Prometheus 本身是单机设计：抓取、存储、查询都在一个进程里，本地 TSDB 不做水平扩展，也不支持多租户隔离。Cortex 要解决的正是这两件事——把样本写进可水平扩展的分布式存储，再按 tenant 做读写隔离。「跨 tenant 查询」之所以要单独做个管理员功能，是因为默认的查询路径在入口处就把 tenant ID 钉死进了存储层的索引键，管理员想横向比对多个租户的数据，原本只能一个个切过去查。

### [CNCF SIG Observability 进展更新](https://kccnceu2021.sched.com/event/iE85/cncf-sig-observability-updates-bartlomiej-plotka-red-hat-richard-hartmann-grafana-labs?iframe=yes&w=100%25&sidebar=yes&bg=no)

**5 月 6 日（周四）11:35 - 12:10 CEST** 对可观测性有热情？来听 Grafana Labs 社区总监（也是 [PromCon](https://grafana.com/blog/2021/04/30/promcon-2021-preview-prometheus-remote-write-cortex-blocks-storage-histograms-and-more/) 组织者）[Richard "Richi" Hartmann](https://grafana.com/blog/2020/01/31/meet-the-grafana-labs-team-richard-richih-hartmann/) 与 Red Hat 的 Bartlomiej Plotka 聊 [CNCF SIG Observability](https://github.com/cncf/sig-observability)，以及这个小组自去年夏天成立以来做的工作。（成员包括各项目 maintainer、标准作者和最终用户。）两人会讲未来计划，也会说明如何参与进来、一起改进 CNCF 的可观测性生态。

> 💡 **译注**：SIG（Special Interest Group）在 CNCF 里不是写代码的团队，而是跨项目的协调组织——它的产出通常是白皮书、术语对齐、以及「哪个项目该负责哪一层」的共识。可观测性这一块当时最大的问题是 metrics / logs / traces 三个社区各说各话，连「什么算一个 trace」都不统一，所以这类 SIG 的价值往往体现在后续的规范与互操作上，而不是某个具体功能。

### [建设社区：Cortex 如何从一个厂商项目变成一个社区项目](https://kccnceu2021.sched.com/event/iE4M/building-a-community-how-cortex-went-from-a-vendor-project-to-a-community-goutham-veeramachaneni-grafana-labs?iframe=yes&w=100%25&sidebar=yes&bg=no)

**5 月 6 日（周四）12:25 - 13:00 CEST** Grafana Labs 高级软件工程师 [Goutham Veeramachaneni](https://grafana.com/author/goutham/) 会讲清楚：是什么让 [Cortex](https://github.com/cortexproject/cortex) 从一个基本由厂商主导的项目（当时除了 maintainer，几乎没人能把它跑起来），变成被大小公司采用、有活跃社区支撑的项目。他会逐一回顾做过的关键改动、项目在社区建设上的成功理念，以及与兄弟项目 Thanos、[Prometheus](https://grafana.com/oss/prometheus/) 的协作。

### [Jaeger 入门与深入](https://kccnceu2021.sched.com/event/iE7b/jaeger-intro-and-deep-dive-prithvi-raj-uber-joe-elliott-grafana-labs?iframe=yes&w=100%25&sidebar=yes&bg=no)

**5 月 6 日（周四）12:25 - 13:00 CEST** Grafana Labs [首席软件工程师 Joe Elliott](https://grafana.com/author/joe/) 与 Uber 的 Prithvi Raj 会完整介绍 Jaeger——最流行的开源分布式追踪后端。他们先讲基础与上手方式，然后谈 Jaeger 的未来：建在 OpenTelemetry Collector 之上。

> 💡 **译注**：Jaeger 早期自带一套 agent 与 client 库，和 OpenTelemetry 的 SDK/协议是两套东西，用户被迫二选一。把 Jaeger 的 collector 侧收敛到 OTel Collector 之上，等于承认「采集与传输」这一层交给标准实现，「存储与查询」才留给 Jaeger 自己做——这样同一个 agent 可以同时供 Jaeger、Tempo 等后端使用，用户不必为了换后端重做插桩。

### [更好的可扩展性与更强的隔离？Cortex 的 "Shuffle Sharding" 故事](https://kccnceu2021.sched.com/event/iE5o/better-scalability-and-more-isolation-the-cortex-shuffle-sharding-story-tom-wilkie-grafana-labs?iframe=yes&w=100%25&sidebar=yes&bg=no)

**5 月 7 日（周五）11:50 - 12:25 CEST** Grafana Labs 产品副总裁 [Tom Wilkie](https://grafana.com/author/tom/) 会讨论 Cortex 里 "shuffle sharding" 技术的好处，以及它如何避免「双副本同时故障」以及由此引发的宕机。他会解释 shuffle sharding 凭什么做到更好的可扩展性与更强的隔离，并用现场 demo 演示。

> 💡 **译注**：常规分片把「哪个租户落在哪个实例」算成固定映射，副本通常紧挨着放，一旦某个实例被打爆或者宿主机挂了，这个租户的两份副本可能一起没。shuffle sharding 的做法是给每个租户从整个实例池里随机抽一个小子集（shard）当它的归属，两份副本落在两个很少交叠的子集里——这样单个实例故障只会影响「恰好抽到它」的那部分租户，而两个租户共享完全相同 shard 的概率极低，故障域被切得非常碎。

### [Prometheus——是什么、有什么新东西、接下来会有什么](https://kccnceu2021.sched.com/event/iE6p/prometheus-what-it-is-what-is-new-and-what-is-coming-richard-hartmann-grafana-labs-julien-pivotto-inuits?iframe=yes&w=100%25&sidebar=yes&bg=no)

**5 月 7 日（周五）12:40 - 13:15 CEST** 万一你错过了 [PromCon](https://grafana.com/blog/2021/04/30/promcon-2021-preview-prometheus-remote-write-cortex-blocks-storage-histograms-and-more/)（或者就是想再听一场），Grafana Labs 的 [Richard "Richi" Hartmann](https://grafana.com/author/richih/) 和 Inuits 的 Julien Pivotto 会聊 [Prometheus](https://grafana.com/oss/prometheus/) 的一切。他们会介绍令人兴奋的新功能，也会谈如何为这个项目及其周边生态做贡献。

> 💡 **译注**：注意这两个时段（周四 12:25–13:00）撞车了：Cortex 社区演进和 Jaeger Deep Dive 同时开，事后只能靠录像补。另外全部时间都是 CEST（UTC+2），换算成北京时间要 +6 小时——周三 15:05 那场对应北京时间 21:05，周五 12:40 那场对应北京时间 18:40。

期待在 KubeCon + CloudNativeCon 与你（线上）相见！想跟进更多 Grafana Labs 关于 Cortex、Prometheus、可观测性和追踪的内容，[看我们的博客](https://grafana.com/blog/)。

---

## 总结

- **Cortex 是这次的重心**：6 场里 3 场围绕它展开，视角分别是多租户能力（含跨 tenant 查询）、社区治理演进、以及 shuffle sharding 的故障隔离，合起来是一份完整的「Cortex 现在能干什么」。
- **跨 tenant 查询是新信号**：它说明 Cortex 的定位正在从「Prometheus 的扩容方案」走向「企业级多租户 metrics 平台」，管理侧能力开始补齐。
- **两个项目都在向 OpenTelemetry 靠**：Jaeger 把采集层交给 OTel Collector，Cortex 与 Thanos、Prometheus 的协作也在推进，生态在往「采集标准化、后端可替换」的方向收敛。
- **排期有冲突，得提前取舍**：周四 12:25–13:00 的两场只能选一场现场听。
- 一句话：这是一份 2021 年云原生可观测性拼图的现场地图——metrics 侧看 Cortex，traces 侧看 Jaeger，标准侧看 SIG Observability。

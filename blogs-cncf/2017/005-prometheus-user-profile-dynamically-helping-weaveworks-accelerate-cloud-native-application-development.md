# Prometheus 用户档案：Weaveworks 如何借助它加速云原生应用开发

> 原文标题：Prometheus user profile: Dynamically helping Weaveworks accelerate cloud native application development
> 原文链接：https://www.cncf.io/blog/2017/02/24/prometheus-user-profile-dynamically-helping-weaveworks-accelerate-cloud-native-application-development/
> 发布日期：2017-02-24
> 原文作者：Brian Brazil（访谈，2017-02-20 首发于 prometheus.io）

---

## 核心要点

- Weaveworks 从「自建内嵌配置的镜像、数据存 Pod 内临时卷」起步，最终改成「上游镜像 + config map + sidecar 监听配置变更」，目的是不再靠重启 Prometheus 换仪表盘、不丢历史数据。
- 真正的转折点是「历史总是周期性丢失」：Kubernetes volume 与 S3 定期备份各有缺陷，于是他们决定自己造一个分布式版 Prometheus，这就是 Weave Cortex 的由来。
- 团队最看重的三个上游能力分别是：HA Alertmanager、v2 Kubernetes 服务发现（同一 Pod 抓多个端口，解决 Consul Pod 的抓取难题）、以及 remote write（Tom Wilkie 自己参与开发）。
- Cortex 当时已带真实用户在生产运行，计划先补齐告警、达到与上游 Prometheus 功能对等，再进 beta 稳定期，同年年中 GA。
- 配套还写了带 PromQL 自动补全与 notebook 风格的表达式浏览器；Tom 的副项目 Loki 把 Prometheus 的服务发现与抓取搬到 OpenTracing 上。

## 导读

这是一篇用户访谈，回答的问题是「一个已经把 Kubernetes 用起来的团队，为什么会被 Prometheus 的存储模型逼着去造新产品」。结论有意思的地方在于演进路径本身：每一次架构调整都不是为了功能，而是为了「不丢历史」——从换仪表盘要重启，到数据放临时卷，再到备份方案各有缺陷，最后落到自研分布式版本。读完你能拿到一条可对照的 Prometheus 部署演进线（四种形态，各自的取舍）、Cortex 当时的真实进度，以及一个区分「当时已存在」与「当时还在计划」的时间锚点。原文是 2017 年 2 月对 Tom Wilkie 的访谈，所有「未来时」都请按 2017 年的语境阅读。

---

有时候两样东西合在一起就是那么合拍，以至于你想不起它们曾经是分开的——就像花生酱遇上巧克力做出 Reese's 夹心糖。[Kubernetes](https://kubernetes.io/) 与 [Prometheus](https://prometheus.io/) 的组合，对 [Weaveworks](https://www.weave.works/) 来说也是同一种感觉。Weaveworks 是 [Weave](http://weave.works/product/)（面向容器与微服务的网络、监控与管理方案）的开发者。

Weaveworks 的工程总监 Tom Wilkie 最近在博文 [《Prometheus and Kubernetes: A Perfect Match》](https://www.weave.works/prometheus-kubernetes-perfect-match/)中深入讲了团队过去六个月用这两项天生一对的云原生技术所形成的一些实践，并[分享](http://www.slideshare.net/weaveworks/kubernetes-and-prometheus)了 Weaveworks 如何用 Prometheus 监控跑在 AWS 上 Kubernetes 集群里的 Weave Cloud。

为了更深入理解 Weaveworks 对 Prometheus 的使用，Brian Brazil 与 Tom 坐下来聊了：他们是怎么发现 Prometheus 的、对平台做了哪些改进、平台的下一步是什么，以及他们在哪一刻确信 Prometheus 与 Kubernetes 是「天生一对」。往下读吧。

\*本访谈最初发布于 <https://prometheus.io/blog/2017/02/20/interview-with-weaveworks/>

# 访谈：Weaveworks

发布时间：2017 年 2 月 20 日，采访者 Brian Brazil

*继续我们的 Prometheus 用户访谈系列。本期由 Weaveworks 的 Tom Wilkie 讲述他们如何选择 Prometheus，以及现在如何在它之上构建产品。*

## 能先介绍一下 Weaveworks 吗？

[Weaveworks](https://www.weave.works/) 提供 [Weave Cloud](https://www.weave.works/solution/cloud/)，这项服务通过一系列开源项目与 SaaS 的组合，把微服务「运营化」。

Weave Cloud 包含：

- 可视化：[Weave Scope](https://github.com/weaveworks/scope)
- 持续部署：[Weave Flux](https://github.com/weaveworks/flux)
- 网络：[Weave Net](https://github.com/weaveworks/weave)，容器 SDN
- [监控：Weave Cortex](https://www.weave.works/guides/cloud-guide-part-3-monitor-prometheus-monitoring/)，我们开源的分布式 Prometheus-as-a-Service

Weave Cloud 可免费试用 60 天。想了解产品最新进展，请看我们的[博客](https://www.weave.works/blog/)、[Twitter](https://twitter.com/weaveworks) 或 [Slack](https://weave-community.slack.com/)（可申请邀请）。

## 用 Prometheus 之前，你们的监控是什么样的？

Weave Cloud 是从零实现的项目，因此之前并没有监控系统。团队在各自过去的经历里用过 Munin、Nagios 这类典型工具。Weave Cloud 最初是 Scope 的多租户托管版本，而 Scope 本身包含对 CPU、内存用量之类的基础监控，所以也可以说我们用的是它。但我们需要一个东西来监控 Scope 自己……

## 为什么决定看 Prometheus？

我们有不少前 Google SRE，对 Borgmon 的经验很丰富；也有一位前 SoundCloud 的同事有 Prometheus 经验。我们把服务建在 Kubernetes 上，正在找一个能「贴合」它动态调度特性的方案——所以 Prometheus 是显而易见的选择。我们甚至写了一组博文，[为什么 Prometheus 与 Kubernetes 配合得这么好](https://www.weave.works/prometheus-kubernetes-perfect-match/)是第一篇。

## 迁移是怎么做的？

我们刚开始用 Prometheus 时，Kubernetes 服务发现还只是一份 PR，文档也很少。有一阵子我们跑的是自建构建，基本上是自己摸索着搞明白的。后来我们在[伦敦 Prometheus meetup](https://www.meetup.com/Prometheus-London/) 上做了一次[分享](http://www.slideshare.net/weaveworks/kubernetes-and-prometheus)，并发表了一[系列](https://www.weave.works/prometheus-kubernetes-deploying/)[博](https://www.weave.works/prometheus-and-kubernetes-monitoring-your-applications/)[文](https://www.weave.works/monitoring-kubernetes-infrastructure/)。

运行 Prometheus 的各种方案我们几乎都试过。起步时我们自建容器镜像并把配置内嵌进去，把它们全部塞进一个 Pod，和 Grafana、Alertmanager 一起跑，时序数据存在 Pod 内的临时存储上。后来我们把它拆成不同的 Pod，这样改仪表盘时不必重启 Prometheus（也就不会丢历史）。再往后我们改成使用上游镜像，并把配置放在 Kubernetes config map 里，由 CI 系统在配置变动时更新它。我们在 Prometheus 的 Pod 里跑一个小 sidecar 容器，监视配置文件、变更时给 Prometheus 发信号。这样我们不需要经常重启 Prometheus，不用为存储做什么花哨的事，也不会丢历史。

但「周期性丢失 Prometheus 历史」这个问题仍然缠着我们，而 Kubernetes volume 或定期备份到 S3 这些方案各有各的缺陷。再加上我们用 Prometheus 监控 Scope 服务的体验非常好，这两点促使我们去造一个云原生的分布式 Prometheus——它可以升级、可以被搬来搬去、能在主机故障时存活而不丢历史。Weave Cortex 就是这样诞生的。

> 💡 **译注**：上面这段其实是四种部署形态的演进，值得单独抽出来看，因为它说明「配置管理」和「数据持久化」是两个独立的问题，很多人把它们混在一起解决：
>
> | 形态 | 配置在哪 | 时序数据在哪 | 改仪表盘要重启吗 | 丢历史吗 |
> |------|----------|--------------|------------------|----------|
> | ① 自建镜像 + 内嵌配置，单 Pod | 镜像里 | Pod 内临时卷 | 要（重新打镜像） | 会，Pod 重建即丢 |
> | ② 拆成多个 Pod | 镜像里 | Pod 内临时卷 | 不要 | 会，Pod 重建仍丢 |
> | ③ 上游镜像 + config map + sidecar | config map（CI 更新） | 仍在 Pod 内 | 不要（sidecar 发 reload） | 会 |
> | ④ Cortex（分布式） | — | 远端多副本对象存储 | 不要 | 不会 |
>
> 关键在于：①②③ 解决的是「配置热更新」，④ 才开始解决「数据持久化」。所以文中那句「Kubernetes volume 或定期 S3 备份各有缺陷」才是真正的分水岭——本地卷绑死节点、Pod 一漂移数据就不可达；定期备份有 RPO（两次备份之间的窗口必然丢数据），而且恢复慢。Cortex 之所以要「分布式」，核心诉求不是查询性能，而是**让历史的存活不依赖于任何一个 Pod 的生命周期**。理解这一点，就能理解为什么后来 Prometheus 生态的答案最终收敛到 remote write + 远端长期存储，而不是给单机 Prometheus 加本地持久卷。

## 换用之后你看到哪些改进？

先不提 Cortex——我们特别高兴看到 HA Alertmanager 的出现，不过这主要是因为它是[第一批使用 Weave Mesh](https://www.weave.works/weave-mesh-prometheus-alertmanager/)（我们的 gossip 与协调层）的非 Weaveworks 项目之一。

我也特别关注 Fabian 做的第二版 Kubernetes 服务发现的改动——它解决了我们监控 Consul Pod 时的一个尖锐问题：我们需要对同一个 Pod 上的多个端口做抓取。

另外还得提 remote write（这个功能我自己也参与了）。有了它，Prometheus 成为 Weave Cortex 自身的关键组件：由它来抓取目标并把样本发给我们。

## 你怎么看 Weaveworks 与 Prometheus 的未来？

对我来说，眼前的未来就是 Weave Cortex——Weaveworks 的 Prometheus 即服务。我们在内部大量使用它，查询性能已经开始变得相当不错。它现在就在生产环境里跑着真实用户，很快我们会加入告警支持，实现与上游 Prometheus 的功能对等。之后会进入一个 beta 稳定期，年中正式可用（GA）。

作为 Cortex 的一部分，我们做了一个智能的 Prometheus 表达式浏览器，带 PromQL 自动补全和 Jupyter 风格的 notebook。我们期待把它交到更多人手里，最终开源。

我还有一个副项目叫 [Loki](https://github.com/weaveworks-experiments/loki)，它把 Prometheus 的服务发现与抓取带到 OpenTracing 上，让分布式追踪变得简单、健壮。三月底我会在 [KubeCon/CNCFCon Berlin](https://cloudnativeeu2017.sched.com/event/9Tbt/loki-an-opensource-zipkin-prometheus-mashup-written-in-go-tom-wilkie-software-engineer) 上[讲这个话题](https://cloudnativeeu2017.sched.com/event/9Tbt/loki-an-opensource-zipkin-prometheus-mashup-written-in-go-tom-wilkie-software-engineer)。

> 💡 **译注**：这里的 **Loki** 与今天大家熟知的 Grafana Loki（日志聚合系统）**不是同一个东西**，只是重名。2017 年 2 月这个 Loki 是 Tom Wilkie 的个人实验项目，做的是「用 Prometheus 的服务发现与抓取模型去采集 OpenTracing 的 span」，本质上是把指标那套 pull 模型套到追踪上，在会上被描述为 "an open source Zipkin/Prometheus mashup written in Go"。2018 年 Tom 在 Grafana Labs 主导的 Loki 走的是完全相反的方向——把日志当作带标签的流来存，用 LogQL 查询，而不是处理 span。查旧资料时若看到 "Loki"，先确认年份与项目主页，否则很容易把两段历史接错。

---

## 总结

- **真正的驱动力是「历史不能丢」，不是「功能不够」**：配置热更新、Pod 拆分、config map + sidecar 都在解决运维便利性；只有当问题变成「Prometheus 实例的生命周期决定数据寿命」时，分布式方案才成为必要，Cortex 因此而生。
- **Cortex 在 2017 年 2 月的状态要区分清楚**：生产中有真实用户、查询性能不错，但告警支持尚未上线、功能对等与 GA 都还在计划中。读到「in production」时不要自动补上「功能完备」。
- **remote write 改变的不只是架构**：它让 Prometheus 从「唯一的存储」变成「采集与规则引擎 + 写出口」，Cortex 自己就是靠它接收样本。这也是后来所有长期存储方案的共同前提。
- **v2 服务发现解决的是一个具体障碍**：同一 Pod 多端口抓取，直接卡住了 Consul Pod 的监控。上游一个 PR 就能解开的死结，往往比自研绕路更值得等。
- **注意同名的坑**：本文的 Loki（OpenTracing + Prometheus 抓取模型）与后来的 Grafana Loki（日志存储与 LogQL）无关，混用会把两段技术史错误地连起来。

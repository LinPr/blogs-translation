# KubeCon + CloudNativeCon North America 2026：规划你的 SRE 路线

> 原文标题：KubeCon + CloudNativeCon North America 2026: Build your SRE journey
> 原文链接：https://www.cncf.io/blog/2026/10/01/kubecon-cloudnativecon-north-america-2026-build-your-sre-journey/
> 发布日期：2026-10-01

---

## 核心要点

- 本篇是「参会路线」系列中的 **SRE 路线**，目标同样是盐湖城的 KubeCon + CloudNativeCon North America 2026。
- SRE 的主场是 Operations + Performance，但真实路线要横穿 Observability、Connectivity、Security、Platform Engineering、Maintainer Track 与项目社区。
- 周一的 co-located 活动中，Observability Day 是 SRE 的天然起点，覆盖 OpenTelemetry、Prometheus、Fluentd、Fluent Bit、Jaeger、Thanos、Cortex、Perses、Pixie、Kepler、Inspektor Gadget。
- 官方推荐场次全部是事故复盘型：39 个集群被级联删除、8 分钟时钟偏移锁死集群一整天、镜像拉取造成 Pod 启动延迟、operator 的 stale watch。
- 会前要做的事只有一个：选一个你团队反复撞上的生产问题，用它当整周的筛选器，而不是试图全都听。
- 录像会后都可看，现场的价值是「把边缘案例直接问到讲者、维护者脸上」。

## 导读

这篇文章面向那些一天从「可靠性、性能、可观测性、故障、扩容、下一个会崩的是什么」开始的人。它不按议程表排，而是先给出一个筛选方法：带着一个具体的生产问题来，把它当滤镜，而不是把整周塞满。接着给出周一的深度日选项、主会期一批以事故复盘为核心的场次，以及一条容易被忽略的建议——真正的收获往往来自「我们当时也撞上了这个」那种对话，而它不会被录下来。

---

如果你的每一天都是从可靠性、性能、可观测性、故障、扩容或者「下一个会崩的是什么」这些问题开始的，那么在 [KubeCon + CloudNativeCon North America 2026](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/?utm_source=blog&utm_medium=content&utm_campaign=45192315-KubeCon-NA-2026) 上，你有大把地方可以花时间。

但 SRE 路线并不活在单个会议 track 里。

Operations + Performance 可能是最明显的起点，但 SRE 也会在 Observability、Connectivity、Security、Platform Engineering、Maintainer Track 场次以及 CNCF 项目社区本身里找到相关的对话。查看[全部 track](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/explore-the-tracks/) 与[日程](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/)。

下面是构建这一周的一种方式。[现在就注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)！

# SRE 为什么该来

生产可靠性很少能装进一个工具或一个团队里。KubeCon + CloudNativeCon 把构建和运营云原生栈的人放到同一个地方，让你能跟面临许多相同挑战的团队比较可观测性、故障响应、自动扩缩、网络、安全与性能方面的做法。

在场次之外，SRE 可以把真实的生产问题直接带到维护者和其他实践者面前，从失败故事与运营教训里学习，并带着能立刻用到自己负责的系统上的想法离开。

把交付链路拆成事故生命周期的四段会发现：检测、诊断、变更、复盘各自落在不同的 track 上，而跨阶段的串联——从告警到定位、从定位到变更——恰恰是最容易出问题的地方。

> 💡 **译注**：为什么 SRE 的议题总是以事故复盘的形式出现？因为可靠性知识几乎不可通过「最佳实践清单」传递——清单告诉你该配什么，但配好之后系统仍然会在某个没被想到的组合下失效。复盘型分享传递的是决策上下文：当时有哪些信息、为什么选了这条路、事后看哪里判断错了。这类知识只能靠具体案例承载，也因此 KubeCon 上最受欢迎的 SRE 场次往往标题就很具体（「39 个集群」「8 分钟时钟偏移」），标题本身就是那份上下文的索引。

# 带着一个生产问题来

最强的 SRE 路线是从一个你已经在乎的问题开始的。到场之前，先想想你团队反复撞上的那个事故、那处运维苦力（toil）或者那个可靠性约束。把这个问题当整周的筛选器，而不是试图全都参加。

几个问题有助于把议程收敛：

- 你们团队在故障处理中把时间浪费在哪里最多？
- 你技术栈的哪一部分制造的噪音、苦力或不确定性最多？
- 在不牺牲可靠性的前提下，什么最难扩容或优化？
- 你最想从哪个项目的维护者那里直接了解它？

# 用周一来深入一个方向

持 All-Access Pass 的参会者，可以在周一 CNCF 主办的 co-located 活动中花一整天或半天专注一个领域。

[Observability Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/observability-day/) 是 SRE 的天然起点，它把使用 OpenTelemetry、Prometheus、Fluentd、Fluent Bit、Jaeger、Thanos、Cortex、Perses、Pixie、Kepler 与 Inspektor Gadget 等技术的维护者、运营者与最终用户聚到一起。

取决于你的日常职责，[CiliumCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/ciliumcon/) 可能是另一个选项，用于围绕网络、安全、性能与可观测性做更深入的对话；而 [FluxCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/fluxcon/) 提供了对生产环境里 GitOps 与持续交付的更近距离观察。

想想你今天花最多时间解决的那个问题，然后用周一去深入它。

# 把可靠性放在日程的中心

主会开始后，构建议程时要越过单个 track 去看。SRE 可能想放进视野的场次包括：

- [GitOps Meltdown: How a Commit Triggered a Cascading Delete of 39 Clusters in Production](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1250559)
- [When the Clock Lies: How an 8-Minute Time Skew Locked Kubernetes Cluster for a Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1250974)
- [Hidden Pod Startup Latency: Container Image Pull](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1250728)
- [Green Dashboards, Broken Clusters: Taming Stale Watches in Kubernetes Operators](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1247283)
- [Battle-tested Autoscaling Paradigms with KEDA](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1249409)
- [Filter, Transform, Route: Mastering OTTL in the OpenTelemetry Collector](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1249896)
- [Zero Downtime CNI Migration at Scale: Canal to Cilium Across Hundreds of Production Clusters](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1250187)

这些场次覆盖运维、可观测性、网络、自动扩缩、GitOps 与故障恢复，正好反映可靠性工作在生产里实际发生的样子。

# 跟着你运营的系统背后的项目走

KubeCon + CloudNativeCon 也是一个直接走向「构建你所依赖技术」的社区的机会。

留意 [Maintainer Track 场次](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?all-sessions=maintainer-track) 与 [Project Pavilion](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/features-add-ons/project-engagement/#project-pavilion) 里围绕 OpenTelemetry、Prometheus、KEDA、Flux、Cilium、etcd、OpenCost、Linkerd 以及你生产栈里其它技术的对话。

如果你想直接从构建软件的人那里了解即将到来的变更、实现上的考量、当前的技术挑战或项目 roadmap，Maintainer Track 场次尤其有用。

# 给排障对话留出空间

并非每一场有用的 SRE 对话都发生在排定的场次里。

去 Project Pavilion 逛逛。跟维护者聊聊。跟其他运营者比较架构。问问别人是怎么解决你们团队已经打了六个月的那个问题的。

这种直接交流，是「事后看录像」和「亲身参加 KubeCon + CloudNativeCon」之间最大的差别之一。

> 💡 **译注**：为什么「会被录像」这件事反而削弱了场次的价值？因为录像把信息变成了单向广播：你看得到结论，看不到提问和反驳。而可靠性领域的很多判断依赖「你们的环境长什么样」这种前置条件——只有现场对话才能问出来。所以官方的建议实质是：把可以异步消费的内容（breakout 录像）让给会后，把只能同步获得的带宽（与维护者、同行的对话）留给现场这几小时。

# 不要把每一分钟都排满

大多数 breakout 与 keynote 的录像会在会后提供。去盐湖城的理由，是你人在现场时能对一场演讲做的事：向讲者追问那个看起来像你环境的边缘案例，跟另一位运营者比对一种事故模式，或者把一个疑问直接递到项目维护者手上。

在议程里留一些空白，留给 Project Pavilion、Solutions Showcase，以及那些从「我们也撞上了这个」开始的对话。这些交流可能跟你原本计划参加的那场演讲一样有用。

# 你能带回团队什么

目标不是带着一份采购清单离开，而是带着更强的模式、更好的问题，以及对「别的团队在生产里运营云原生系统时什么在起作用」更清晰的判断离开。

到这一周结束时，你可能会有：

- 可观测性、故障响应、性能与遥测成本方面的新做法
- 可以在自动扩缩、网络、GitOps 与生产韧性上试验的想法
- 来自维护者的、关于项目 roadmap 与实现权衡的直接上下文
- 会后还能继续对笔记的同行

# SRE 路线接下来通向哪里

SRE 大概会发现跟我们的 Infrastructure Engineer Journey 有明显重叠，尤其是在平台工程、网络、扩容与集群运维方面。

而如果你曾经提过 issue、帮忙调试过某个项目、贡献过文档，或者希望对自己依赖的技术有更多影响力，也去看看 Maintainer Journey。

你在云原生里的下一步可能比你想象的更近。

到盐湖城来，开始构建你的 KubeCon + CloudNativeCon North America 路线。

[别忘了注册 KubeCon + CloudNativeCon North America 2026。](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/?utm_source=blog&utm_medium=content&utm_campaign=45192315-KubeCon-NA-2026)

---

## 总结

- **SRE 路线是横切的**：Operations + Performance 只是入口，可靠性工作真正横跨 Observability、Connectivity、Security、Platform Engineering 与 Maintainer Track。
- **筛选器比清单重要**：带一个反复出现的生产问题来，用它筛掉大半议程，比试图全覆盖更能带走东西。
- **周一的深度日**：Observability Day 是首选（一次覆盖 OpenTelemetry、Prometheus、Jaeger、Thanos、Cortex、Pixie、Kepler 等），CiliumCon 与 FluxCon 视职责可选，均需 All-Access Pass。
- **推荐场次以复盘为主**：级联删除、时钟偏移、镜像拉取延迟、stale watch——四类典型事故形态正好对应四类系统性盲区。
- **留白比填满更有价值**：录像可回看，现场对话不可复制，Project Pavilion 与走廊是信息密度最高、但不会被录制的地方。
- 一句话：把这一周花在「问对问题」而不是「听完议程」上。

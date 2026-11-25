# 监控 Kubernetes：为什么传统方法已经不够

> 原文标题：Monitoring Kubernetes: Why traditional techniques aren't enough
> 原文链接：https://grafana.com/blog/monitoring-kubernetes-why-traditional-techniques-arent-enough/
> 发布日期：2024-10-19

---


## 核心要点

- 这是 Kubernetes API 的一个 exporter，它会告诉 Prometheus：「这个 Deployment 应该有 30 个副本
- 然后你开始实现新东西，例如 pod autoscaler 或 vertical pod autoscaler
- 作为工程师你想做什么都行，甚至不需要关心这些东西被分配在哪、怎么存储、怎么提供
- 除非你给工程师提供工具让他们轻松查明哪里出了问题，否则是不够的
- 我认为多数情况下你需要一个统一的地方：既有来自 kube-state-metrics 与 Prometheus 指标的仪表盘，也有日志

## 导读

工程师和可观测性专家能聊上几个小时（或者至少一整集播客），谈 Kubernetes 的好处，谈它如何让你大规模部署、管理大量应用与服务。但盯住你的集群——包括追踪性能指标、取回能帮你调试应用崩溃的日志——并不是自然而然就会发生的事，需要额外的努力。（全文分 4 个小节展开。）

---

这正是最新一期「Grafana's Big Tent」的主题：我们为什么需要[监控 Kubernetes](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)？主持讨论的是联合主持人 Mat Ryer（Grafana Labs 工程总监）与 Tom Wilkie（Grafana Labs CTO）。与他们同席的是 Vasil Kaftandzhiev（Grafana Labs 负责 Kubernetes 与 AWS 监控方案的 Staff Product Manager）与 Dio Tsoumas——一位有工程背景的 [Grafana Champion](https://grafana.com/community/champions/?pg=blog&plcmt=body-txt)，在消费者研究公司 [GWI](https://www.gwi.com/) 带领 DevOps 团队。

你可以在下面读到本集的一些亮点，但想了解更多——云原生架构中可观测性格局的变化、service mesh 的利弊、exemplar 的妙处，以及许多人忽视的 Kubernetes 的一项成本——请听完整节目。

*说明：以下内容摘自「Grafana's Big Tent」播客第二季第 5 集的亮点。为篇幅与清晰起见，下面的文字稿经过编辑。*

## 从传统监控的转变

**Mat Ryer：** 为什么我们需要专门做一期关于监控 Kubernetes 的播客？传统方法不够吗？

**Deo Tsoumas：** 如果我们是工程师、部署服务、拥有这些服务，那么监控就是我们工作的一部分，而且它应该是开箱即得的。

**Tom Wilkie：** 这是个很有趣的点：如今谁该为可观测性负责？在最初的云时代，理解应用行为的责任几乎全落在开发者身上，我认为这很大程度上解释了 APM 为什么存在。

但在 Kubernetes 的世界里，你觉得这份责任是不是更多转向了平台、转向了开箱即得的能力？

**Deo：** 100% 应该是这样。部署代码或发布代码的工程师应该知道仪表盘在哪、怎么设置告警。但大多数时候我们只管部署，而你会开箱得到一大堆非常好的可观测性「好东西」。也许过去这没那么容易，现在却非常容易。生态正处于一个很好的位置：用一个很小的 DevOps 团队，就能开箱支撑一个很大的工程团队。

**Tom：** 基础设施、运行时，以及 Kubernetes 带来的这些「好东西」，究竟是什么让可观测性可以成为平台团队提供的一项服务，而不是每个工程师都必须操心的事？

**Deo：** 它应该由写这类东西的团队拥有。至于为什么是 Kubernetes——我觉得现在的状态是开源社区对此非常有热情。人们知道该做主动监控、该关心这些，而 Kubernetes 让它更容易了。自愈现在是可能的。所以作为工程师，也许你不需要那么关心正在发生什么。不过你确实应该知道怎么修。

## 云账单与超级英雄

**Vasil Kaftandzhiev：** 谈到监控 Kubernetes，云厂商资源成本是我第一个想到的话题。它是如此基础性的基础设施现象，触及每家公司*每一个*部分。更要紧的是，开发者如今通常还要负责考虑自己的云账单，这是个很大的转变。

**Deo：** 开箱获得监控与可观测性很容易，但长期来看成本可能是颗难以下咽的药丸。我见过很多案例，成本变得非常高，而且规模一大就涨得厉害。

**Tom：** 理解运行 Kubernetes 系统的成本本身就是一门艺术。不过我要说，Kubernetes 有某些方面让这件事显著更容易：一切都在 namespace 里，而且——无论是通过约定、命名，还是额外的 label 与额外元数据——把某个 namespace 的成本归因回某个服务或团队相对容易。对我来说，Kubernetes 成本可观测性的巨大突破点，就是这种归因变得更容易了。

**Deo：** 云厂商让这个能力开箱可用，也就是说你的 Deployment 在某个 namespace 里，然后你会想：「我的团队拥有五个微服务，我们为此付多少钱？」你看到每月只花五英镑——非常便宜——但旁边有个星号写着：「不幸的是，这只代表你的 pod requests。」

工程师需要拥有自己的服务，也就意味着他们要在意 requests 与 limits。如果这些数字是对的——而把它们弄对非常难——那么成本也会是对的。

**Tom：** 但这里面很多并不依赖云厂商为你提供，对吧？很多工具你可以自己部署。你可以拿 [OpenCost](https://www.opencost.io/) 这类东西，在你的 Kubernetes 集群里跑起来，接到 Prometheus server，再搭些 Grafana 仪表盘。你不必等 GCP 或 AWS 给你出这份报表。在我看来，这正是 Kubernetes 的美妙之处之一——能够在这个平台上构建与扩展，而不必等你的服务提供商替你做。

**Deo：** 技术是有的，但你得非常大声地去倡导这类事情。要花很多努力才能把它们做对。

**Vasil：** 我很喜欢「努力」这个说法。今天，如果谈可观测性方案，我们开始把对技术的深刻理解融入可观测性栈与可观测性产品之中。这是唯一的出路。当开发者和 SRE 披着那么多超级英雄斗篷时，唯一的出路就是为他们所做的事提供某种健壮的方案。你们这些人所承担的复杂度、自由度与责任让我惊叹。太惊人了。就像 Peter Parker 的叔叔说的：「能力越大，责任越大。」所以 Deo，你就是蜘蛛侠。

**Deo：** 我完全同意。你引入所有这些工具，工程师可能会有点疯。所以当你把这种复杂度藏起来时，感觉非常好。比如他们不需要了解 OpenCost，不需要了解成本分摊的仪表盘。他们唯一需要知道的是：如果开一个 PR 加了会推高成本的东西，它就会失败。

**Vasil：** 我还观察到另一个趋势：工程师开始过度关注成本，以至于损害了可靠性、高可用性——或者任何程度的可用性。这是个奇怪的转变，也说明我们有时忽略了真正该做的事：做出好软件。

## 为什么 Kubernetes 值得特别关注

**Mat：** 具体到监控 Kubernetes，挑战在哪？是什么让它不同？为什么它值得单独关注？

**Tom：** 我会把问题分成两半：一是监控 Kubernetes 集群本身——为你提供这些美妙抽象的那层基础设施；二是监控运行在 Kubernetes 上的应用。

看集群本身时，它往往是你应用可用性的活跃组成部分，尤其是当你在做自动扩缩、根据客户负载与需求调度新任务时。Kubernetes scheduler、API server、controller manager 这些东西的可用性很重要。你需要围绕它们构建健壮的监控，围绕它们主动落实 SLO，以确保你能满足更大范围的 SLO。

第二个方面才是好玩的地方开始。Kubernetes 系统会告诉你关于 job 和应用的信息——利用这些信息让用户更容易理解其应用正在发生什么，这才是好玩的地方。

**Deo：** 完全同意。如果你对工程师说：「你知道吗？现在你可以有非常漂亮的仪表盘，看 CPU、节点、吞吐量之类的东西」，他们并不在意。

但如果你告诉他们：「暴露你自己的指标，用来说『按内存扩缩』或『按流量扩缩』」，他们立刻就来了兴趣，因为他们知道自己服务的瓶颈在哪。如果你告诉他们：「你可以按服务扩缩——顺便说，你还能有配套 CPU、内存的漂亮仪表盘，这是你的指标」，这时候事情就变得非常有意思了。

然后你开始实现新东西，例如 pod autoscaler 或 vertical pod autoscaler。或者你告诉他们 service mesh 长什么样，然后你就能扩缩，并且开箱得到其他指标。

大多数工程师手上并没有开箱可得的黄金指标，这对大多数团队来说是个很大的减分项。有些团队不在意。但黄金指标意味着吞吐量、错误率、成功率之类的东西。在更大的 Kubernetes 生态里，你可以免费拿到它们；如果你基于这些指标扩缩，那就是一项了不起的超能力。作为工程师你想做什么都行，甚至不需要关心这些东西被分配在哪、怎么存储、怎么提供。

你只需要一些漂亮的仪表盘、一些关于如何暴露或使用它们的基础高层知识，然后稍微有点好奇，就能迈出下一步、扩缩你的服务。

## Kubernetes 可观测性的演进

**Mat：** 变化很大吗？还是说良好的可观测性从一开始就烤进了 Kubernetes，只是在一路演进、变得越来越好？

**Tom：** 关于 Kubernetes，我特别高兴的一点是：所有 Kubernetes 组件实际上从很早的时候起，就原生用高质量的 Prometheus 指标做了埋点。Kubernetes 与 Prometheus 的这种关系可以追溯到它们诞生之初，都深受 Google 内部技术启发。二者都重度使用 label 这一概念。Prometheus 就是为这类动态调度的编排系统而生的，因为它重度依赖基于 pull 的模型与服务发现。我把 Prometheus 的流行 100% 归功于 Kubernetes 的流行。这确实是我们一直在乘的一波浪。

还有就是 Kubernetes 拥有关于你应用的丰富元数据——你的工程师花了时间和精力，用 Deployment、StatefulSet、namespace、service 等 YAML manifest 的形式向 Kubernetes 描述应用，而所有这些都会被描述给 Kubernetes。让 Kubernetes 监控相当独特的一点是：*这份*对服务的描述可以被有效地读回你的可观测性系统，用的就是 kube-state-metrics 这类东西。这是 Kubernetes API 的一个 exporter，它会告诉 Prometheus：「这个 Deployment 应该有 30 个副本。这个 Deployment 跑在这台机器上，属于这个 namespace……」它会以 Prometheus 指标的形式，给你关于应用的所有这些元数据。

这相当独特，也极其强大。这意味着你在这些指标之上构建的后续仪表盘与体验，能原生地为「CPU 使用率——其实很无聊」这类东西做富化：你可以非常容易地把 CPU 使用率按服务拆开。这就是我觉得监控 Kubernetes 让人兴奋的地方。

**Deo：** 我 100% 同意。社区也做了很多。我有个前同事说，如今 DevOps 工作容易多了，因为过去有那么多人为社区投入巨大努力，提供了那些开箱即得的好用仪表盘与告警。

我想补充的是：尽管 kube-state-metrics 与 Prometheus 在与 Kubernetes 原生集成上做得很好，但在多数情况下并不够。假设某个节点挂了，你收到告警、知道有几个服务受影响。除非你给工程师提供工具让他们轻松查明哪里出了问题，否则是不够的。我认为多数情况下你需要一个统一的地方：既有来自 kube-state-metrics 与 Prometheus 指标的仪表盘，也有日志。你需要日志。然后你需要性能指标，需要 APM 指标……

我认为 Grafana 生态做得非常好。在我们这里，我们有很好的仪表盘，涵盖 Prometheus 指标、Loki 日志、trace，然后你可以从一个跳到另一个。我们也有 [Pyroscope](https://grafana.com/oss/pyroscope/?pg=blog&plcmt=body-txt)。人们可以进来，开箱就查明问题所在——非常强大。他们不需要知道 Pyroscope 是什么、profiling 是什么。你只需要给他们能力，去探索自己应用中的可观测性瓶颈。

**Tom：** Kubernetes mixin 里有一组非常丰富的仪表盘，几乎能配合任何 Kubernetes 集群使用，给你运行在 Kubernetes 中的应用的结构。你能看到每个服务用了多少 CPU、跑在哪些主机上，可以非常容易地往下钻。

如果你在可观测性系统里使用 Kubernetes 关于你应用的元数据，开发者就更容易知道该看哪些日志、trace 从哪来，这给了他们一个心智模型，帮助他们在各种遥测信号之间穿行。

如果这期播客你只带走一件事，那就是这一点：它让监控和观测 Kubernetes——以及运行在 Kubernetes 中的应用——变得更容易、更特别、更不同、也更令人兴奋。

下图示意「集群元数据 → 反哺可观测性」这条关键回路：

```
   ┌────────────────────────────────────┐
   │ Kubernetes API                     │
   │  Deployment / StatefulSet / Service │
   │  Namespace / Labels / Replicas      │
   └───────────────┬────────────────────┘
                   │ kube-state-metrics 把对象状态转成指标
                   ▼
   ┌──────────────────────────────┐    ┌─────────────────────────────┐
   │ 指标：kube_deployment_        │    │ 指标：container_cpu_usage_  │
   │ spec_replicas{namespace,      │    │ seconds_total{pod,namespace,│
   │ name="checkout"} = 30         │    │ container} = 0.42           │
   └──────────────┬───────────────┘    └──────────────┬──────────────┘
                  │                                    │
                  └──────────────┬─────────────────────┘
                                 ▼ 按 namespace / pod 前缀 join
                  ┌────────────────────────────────────┐
                  │ Grafana：CPU 使用率按服务拆分        │
                  │  · 点进服务 → 同 namespace 的日志     │
                  │  · → 同 service 的 trace             │
                  │  · → 同 pod 的 profile（Pyroscope）  │
                  └────────────────────────────────────┘
```

> 💡 **译注**：Tom 强调的「独特之处」值得单独记住：Prometheus 的 pull 模型天生适合动态编排系统，而 Kubernetes 里的 YAML 本身就是一份「应用应该长什么样」的声明。把这份声明（期望状态）和实际运行指标（容器 CPU、网络）按同样的 label 对齐，就自动得到了「谁超了、谁少了」的对照视图——这是传统主机监控做不到的，因为传统环境里没有一处地方集中描述过「应用结构」。

*「Grafana's Big Tent」播客希望听到你的声音。如果你有精彩故事要分享、想参与对话，或有任何反馈，请联系 Big Tent 团队：* *[bigtent@grafana.com](https://grafana.com/blog/2024/08/23/grafanas-big-tent-podcast-season-2-is-here/bigtent@grafana.com?pg=monitoring-kubernetes-why-traditional-techniques-arent-enough&plcmt=in-text)**。你也可以在* *[Apple Podcasts](https://podcasts.apple.com/us/podcast/grafanas-big-tent/id1616725129)* *与* *[Spotify](https://open.spotify.com/show/3beQvS8to0rYs1gxOnPrfD?si=bf046f54fe214615)**上补听「Grafana's Big Tent」第一季与第二季。*

---

## 总结

**关键结论**

- 这是 Kubernetes API 的一个 exporter，它会告诉 Prometheus：「这个 Deployment 应该有 30 个副本
- 然后你开始实现新东西，例如 pod autoscaler 或 vertical pod autoscaler
- 作为工程师你想做什么都行，甚至不需要关心这些东西被分配在哪、怎么存储、怎么提供

**行文脉络**

- 从传统监控的转变
- 云账单与超级英雄
- 为什么 Kubernetes 值得特别关注
- Kubernetes 可观测性的演进

*（本段由正文结构与核心要点自动整理。）*

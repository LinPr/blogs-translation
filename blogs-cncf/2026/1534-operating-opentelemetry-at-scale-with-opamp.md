# 用 OpAMP 大规模运维 OpenTelemetry

> 原文标题：Operating OpenTelemetry at scale with OpAMP
> 原文链接：https://www.cncf.io/blog/2026/07/13/operating-opentelemetry-at-scale-with-opamp/
> 发布日期：2026-07-13
> 原文作者：Dotan Horovits（CNCF Ambassador）

---

## 核心要点

- OpAMP（Open Agent Management Protocol）用**两条 Protobuf 消息**（server→agent、agent→server）解决 agent 机群的远程配置、升级、健康监控与状态收集，可在 WebSocket 或 HTTP 上实时传输。
- 规模差异极大：Andy Keller 见过的部署从几十个到**数百万个** Collector，包括 POS 机、笔记本上采集 Windows 事件的嵌入式场景。
- 关键组件分工明确：**OpAMP extension** 只读，仅上报配置与健康；**OpAMP supervisor** 是独立进程、具备读写能力，改配置的方式是「写盘 → 关 collector → 用新配置重启」，并带 known-good 回滚——新配置起不来就退回上一份可用配置，避免远程把遥测管道搞死。
- **OpAMP Bridge** 负责 Kubernetes 场景：管理平台与 Bridge 通信，Bridge 在集群内与 OpenTelemetry Operator 交互，由 Operator 读 CRD 部署 Collector。OpenTelemetry Java SDK 也能讲 OpAMP，实现远程调采样率或开 debug 日志，但 SDK 需要热重载而不是重启。
- 即将发布的 **OpAMP Gateway Extension**（随 KubeCon Europe 2026 推出，Alpha）解决 WebSocket 连接数上限：10 万个 Collector → 100 个网关、每个收 1,000 个，上游只留 100 条连接。
- OpAMP 目前处于 **beta**，路线图上有配置 diff、免重启热重载，以及把「策略」与「配置」区分开的 telemetry policy OTEP（草案中）。

## 导读

OpenTelemetry 上生产之后，麻烦会从「怎么采数据」转移到「怎么管那一大堆 Collector」：异构环境里几百上千个 agent，谁改的配置、哪台漂移了、怎么一次性推送升级，靠 Ansible 和人工 ssh 是撑不住的。OpAMP 就是为这件事设计的标准协议——它把 agent 机群当成一个可远程编排的集群来管，而且刻意把载荷做成通用的键值对，因此不止能管 Collector，也能管 SDK、Fluent Bit 甚至 Kubernetes 部署。这篇是对 OpAMP 维护者 Andy Keller 的访谈整理，覆盖协议形态、supervisor 的失败回滚、Bridge 与 Gateway 两个扩展、以及为什么「你的可观测性本身也需要可观测性」。

---

随着越来越多的组织在生产中大规模使用 [OpenTelemetry](https://opentelemetry.io)、在异构环境中部署多个 Collector，一个新挑战出现了：如何以一致且安全的方式，远程管理、配置并更新这支 agent 机群？

这正是 **Open Agent Management Protocol（OpAMP）** 登场的地方：它提供了一个标准化协议，让中心化的后端能够自动配置 agent、推送更新、监控其健康状态并收集状态信息。

在最近一期 [OpenObservability](https://youtu.be/Z0HR7lClIBQ) Talks 中，我与 OpAMP 维护者、BindPlane 首席工程师 Andy Keller 做了一次对话，聊 OpAMP 是什么，以及它如何让大规模可观测性部署更容易运维和掌控。我们也谈到了项目状态与路线图，其中包括一条不容错过的 KubeCon 最新消息。

*OpenObservability Talks：用 OpAMP 大规模运维 OpenTelemetry*

## 为什么需要 OpAMP：规模化带来的管理难题

随着 OpenTelemetry 的采用量爆发，组织发现自己要管理越来越复杂的 collector 部署。在 OpAMP 之前，这个领域是碎片化且棘手的。Andy 分享了他们的历程：「我们大概在内部开发过三、四，也许五种不同的 agent 管理协议。有些是基于 HTTP 的长轮询。我们用过 WebSocket。我们用过 protobuf。我们用过 JSON。」

当你考虑到部署的规模与多样性，问题就变得更尖锐。这里说的不是少数几个 collector——组织正在从大型网关一直到嵌入式设备上到处部署 collector。每种部署模式都带来自己的管理难题，而负责部署 collector 的团队往往不同于需要配置它们的可观测性团队。这种脱节制造出运维摩擦，足以侵蚀你的整个可观测性战略。

## OTel Collector 部署的规模与多样性

关于 OpenTelemetry collector 部署多样性那段子故事让我非常震惊。「我们见到过只有几个大型 OpenTelemetry 网关的情况，那时你真正在做的是管理网关的配置、把所有处理都放在那里，」Andy 说，「但我们也见到有人把 collector 部署到嵌入式设备上。我们在 POS 机里有 collector。我们在笔记本上有 collector 在采集 Windows 事件用于安全追踪。」

规模从几十个一直到数百万个 collector。当你把 IoT 和嵌入式场景算进来，数字会变得真正庞大。正如 Andy 指出的，一旦进入嵌入式领域，你需要开始考量的就是数百万个 collector。

## 什么是 Open Agent Management Protocol（OpAMP）

[OpAMP（Open Agent Management Protocol）](https://opentelemetry.io/docs/specs/opamp/)是一个标准化协议，为可观测性 agent 提供远程管理能力，主要是 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/management/#opamp)（这也是它归属 OpenTelemetry 项目的原因）。它让中心化后端能够自动配置 agent、推送更新、监控其健康状态并收集状态信息——全部通过 WebSocket 或 HTTP 连接实时完成。

*用 OpAMP 管理 OpenTelemetry Collector。来源：opentelemetry.io*

特别有意思的是 OpAMP 如何演进到超越简单的配置管理。正如 Andy 解释的：「它开始真正聚焦配置管理，以及 agent 健康和组件健康这类东西，实际上是在进入『对你的可观测性做可观测性』这个领域。因为可观测性对运维来说太关键了，你需要知道你的可观测性到底有没有在工作。」

在我看来，这种演进反映出一个关键洞见：你的可观测性基础设施太重要了，不能是个黑盒。**你需要为你自己的可观测性做可观测性。** OpAMP 的应对方式是提供对 collector 健康、配置漂移和运行状态的实时可见性。在去年的 KubeCon North America 2025 上有一场很棒的演讲，[Nike 的可观测性平台工程师分享了他们如何为自身规模与用例构建企业级的 OpAMP 实现](https://www.youtube.com/watch?v=J68ThM9DqQ0)。

> 💡 **译注**：为什么「给可观测性做可观测性」这件事必须靠一个控制协议、而不能靠遥测数据本身？因为遥测管道坏掉时，恰恰是遥测数据消失了——你看到的是「没有数据」，而「没有数据」和「没有流量」在指标上长得一模一样。这种「沉默的失败」只能靠一条独立于数据面之外的控制通道来发现：agent 主动向管理平面报到、上报自己的配置版本与组件健康。这也是 OpAMP 与 OTLP 分属两条通道的根本原因。

## OpAMP 协议与组件

OpAMP 顾名思义，首先是一个网络协议规范，用于远程管理大规模的数据采集 Agent 机群。这个协议简洁得优雅：只有两条消息——server-to-agent 和 agent-to-server——用 Protocol Buffers 定义。规范放在 OpenTelemetry 下的 opamp-spec 仓库里，而 opamp-go 提供了 Go 语言的参考实现。

架构中包含几个关键组件。**OpAMP extension** 是一个只读组件，负责上报当前配置与健康状态。**OpAMP supervisor** 作为独立进程与 collector 并排运行，同时实现读和写两种能力。正如 Andy 所描述的：「它大致位于管理平台和 collector 之间。它代表管理平台与 collector 对话，并且它可以接受变更。」

[supervisor 的做法](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/85c75369612717542acf07ff7bd2700af80dd0d4/cmd/opampsupervisor/specification)相当巧妙——它把新配置写到磁盘，关闭 collector，然后用新配置重新启动它。关键在于它带有安全机制：「如果它起不来，就会回滚配置，用上一份已知可用的配置运行，这样我们就不会远程地把你的遥测管道搞坏。」

*基于 supervisor 的 OpAMP 管理。来源：github.com/open-telemetry*

下图把三种接管方式放在一起对照——区别不在协议，而在「谁来执行配置变更」：

{{< figure src="/images/posts/cncf/1534-operating-opentelemetry-at-scale-with-opamp/01-opamp-topology.svg"
    caption="OpAMP 的三种接管方式：extension 只读、仅上报；supervisor 具备读写能力、靠重启生效并带失败回滚；Bridge 把 OpAMP 消息翻译成集群内的 CRD，交给 Operator 落地。" >}}

supervisor 这个闭环值得单独画一遍，因为它的每个环节都对应一类线上故障：

{{< figure src="/images/posts/cncf/1534-operating-opentelemetry-at-scale-with-opamp/03-supervisor-loop.svg"
    caption="supervisor 的配置下发闭环：写盘、重启、健康检查，失败则回滚到 known-good 配置。代价是一次重启，收益是坏配置不会让整条遥测管道长时间静默。" >}}

## 不止 OTel Collector：OpAMP 也用于 Kubernetes、SDK 等

OpAMP 的强大之处在于协议层的灵活性。配置载荷被有意设计成通用的——只是一个名字-值对的映射。这让 OpAMP 不仅能管 OpenTelemetry collector，也能管任何类型的 agent。事实上，它已经被用来管理 SDK 和 Kubernetes 部署。

为了管理 Kubernetes 部署，OpAMP 使用了 **OpAMP Bridge**，它充当讲 OpAMP 的管理平台与 Kubernetes 原生部署机制之间的中介。Andy 解释了架构：「你不再是与 [OTel] Collector 通信，而是与这个 OpAMP Bridge 通信。OpAMP Bridge 在集群内与 OpenTelemetry Operator 通信，Operator 读取 CRD 并部署 Collector。」

Andy 提到 OpenTelemetry Java SDK 也能讲 OpAMP 并接收远程配置。用例很吸引人：想象一下，为排查某个问题，远程调整整个微服务架构中的采样率；或者为特定服务打开 debug 日志而不重新部署。不过重配 SDK 需要一套不同的运维模型，因为我们不能为了重配 SDK 而关掉应用。SDK 需要热重载能力，而不是 collector 那套基于重启的做法。

另一个有趣的用例是管理 [Fluent Bit agent](https://www.youtube.com/watch?v=V02Ctv0Rtg8&list=PLd57eY2edRXz4djMETYTm-2p8WGTdoX3D&index=31) 机群。这个全新的项目最近由 Phil Wilkins 开源，接下来计划支持 Fluentd。更多细节可以看 [GitHub 仓库](https://github.com/mp3monster/fluent-opamp)和 Phil 的[博客文章](https://blog.mp3monster.org/2026/03/23/opamp-with-fluent-bit/)。

协议「与具体 agent 无关」的设计是有意为之。远程配置消息只是一个名字-值对的映射，其中值可以是任何东西。这种灵活性意味着 OpAMP 可以管理安全 agent、自定义遥测采集器，或任何其他基于 agent 的软件。协议定义了通信契约，但并不规定 agent 拿到配置后该做什么。

## 最新消息：OpAMP Gateway Extension

最令人兴奋的进展之一是即将推出的 **OpAMP Gateway Extension**，它将在 KubeCon Europe 2026 前后发布。这解决了关键性的扩展难题：WebSocket 连接数上限。

Andy 描述了问题与解法：「假设我在组织的多个集群里部署了 10 万个 collector，与其让这 10 万个 collector 全部连到管理平台，我可以部署 100 个 OpAMP 网关，让每个网关上连 1,000 个 collector，然后这 100 个网关再连到管理平台。」

{{< figure src="/images/posts/cncf/1534-operating-opentelemetry-at-scale-with-opamp/02-gateway-fanin.svg"
    caption="OpAMP Gateway 的连接扇入：每个网关承接约 1,000 条下游长连接，向上只维持一条连接。对管理平面而言，1 万个还是 100 万个 collector 已经不再重要，压在上面的连接数恒定。" >}}

OpAMP Gateway 是一个 OpenTelemetry Collector extension。它运行在 collector 内部，充当多路复用器，把来自成千上万个边缘 collector 的 OpAMP 消息聚合起来，再通过更少数量的上游连接转发出去。你可以把它类比成 OpenTelemetry 网关处理遥测数据的方式，只不过它处理的是控制面。

收益是相当可观的：降低管理平台（也就是 OpAMP Server）上的连接开销；支持边缘 collector 无法直接访问外部管理系统的网络分段环境；并更高效地利用网络资源。对于在 IoT 规模——数百万个 collector——运营的组织，网关会变成必需的基础设施。OpAMP Gateway Extension 以 Alpha 状态发布，更多细节见[发布博客](https://bindplane.com/blog/opamp-for-opentelemetry-managing-collector-fleets-and-introducing-the-new-opamp-gateway-extension)。

## OpAMP 路线图

OpAMP 目前处于 beta，不同组件的成熟度各不相同，社区正在积极推进其稳定化。

配置 diff 支持是另一个优先项——只发送配置变更而不是完整配置，在处理大型复杂 collector 配置时会变得至关重要。对真正免重启热重载能力也有相当大的兴趣。

也许最引人注目的是当前处于草案阶段的遥测策略 OTEP（OpenTelemetry Enhancement Proposal）。它会引入「策略」这一区别于「配置」的概念——传达的是*意图*（比如「过滤掉这些日志消息」或「加上这个属性」），而不是具体实现细节。SDK 和 collector 之后可以根据自己的能力，以不同方式实现同一条策略。

Andy 预期会有更多 SDK 支持 OpAMP，把远程管理能力扩展到更多语言与平台。

想了解更多？可以听这期 OpenObservability Talks：[用 OpAMP 大规模运维 OpenTelemetry](https://creators.spotify.com/pod/profile/openobservability/episodes/Operating-OpenTelemetry-at-Scale-with-OpAMP---OpenObservability-Talks-S6E09-e3f8ech)。

---

## 总结

- **OpAMP 管的是控制面，不是数据面**：遥测照旧走 OTLP，OpAMP 只负责「你该配什么、你现在配的是什么、你活着没有」。两条通道分开，才能在一个坏掉时用另一个发现它。
- **三种接入方式按场景选**：只需要看清现状用 extension（只读）；需要下发并接受重启用 supervisor；K8s 环境下已经有 Operator 在管 Collector 就用 Bridge，让 Bridge 把配置翻译成 CRD，避免两套控制器互相打架。
- **supervisor 的核心设计是「失败要能退回去」**：写新配置、停 collector、拉起新进程，起不对就恢复上一份可用配置。这类设计在大规模远程运维里不是加分项而是必要条件——一次错误下发乘以十万个节点，就是一次全站静默。
- **重启是有代价的，所以热重载在路线图上**：Collector 可以停、应用不能停，因此 SDK 的 OpAMP 支持必须是热重载；配置 diff 也是为减少每次下发的规模。
- **连接数问题要用拓扑解决，不是加机器**：Gateway Extension 用一层多路复用把连接数从「节点数」降到「网关数」，同时天然适配网络分段和边缘不可直连的场景。
- **策略与配置分离是更长远的方向**：telemetry policy OTEP 让管理平面只说「我想要什么」，由各 SDK / Collector 按自身能力实现，这比下发具体配置片段更能容忍版本差异。

一句话：OpAMP 让「可观测性的可观测性」从人工巡检变成一条可编程的控制通道。

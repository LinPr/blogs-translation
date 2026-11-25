# “把开源做对”：Canonical 为何在新一代技术栈中选择 Grafana、Loki 与 Grafana Agent

> 原文标题：“Open source done right”: Why Canonical adopted Grafana, Loki, and Grafana Agent for their new stack
> 原文链接：https://grafana.com/blog/open-source-done-right-why-canonical-adopted-grafana-loki-and-grafana-agent-for-their-new-stack/
> 发布日期：2021-10-29
> 原文作者：Michele Mancioppi（Canonical 产品经理，负责可观测性与 Java，LMA2 架构师）、Jon Seager（Canonical 工程总监，负责 Juju、Charmed Operator Framework 及多个 Charmed Operator 开发团队）

---

## 核心要点

- Canonical 重做了 LMA（Logs / Metrics / Alerts）栈，代号 LMA2，跑在 Kubernetes 上但要能监控 Kubernetes、虚拟机、裸机和边缘上的负载；组件几乎整套落在 Grafana Labs 主导或重度参与的项目上（Prometheus、Alertmanager、Grafana、Loki、Grafana Agent），其中 Loki 直接替换掉了原来的 Graylog。
- 选 Loki 的关键理由不是功能多，而是 Loki 2.0 取消了专用索引存储、只用对象存储，显著缩小了 LMA2 的部署足迹与运维复杂度。
- 9 条选型理由里排在前面的是「开源做得对」「易于集成」「资源效率」「共享后端组件」「对象存储用法直白」，功能表并非首要考虑。
- LMA2 的自监控全部由 Grafana Agent 承担，规划了两种模式：数据发往远端 LMA2，或由栈自身监控自身（用于自包含部署）。
- LMA2 会被放在独立的 MicroK8s 集群里，与被监控负载尽量不共享基础设施；对外只暴露 Loki 的 `push_api`、各组件 Web UI 和 Prometheus 的 `remote_write` 三类入口。
- 下一步是把覆盖范围从 LMA 扩到分布式追踪与合成监控（Tempo、k6），并用 Cortex 补多租户与高可用。

## 导读

这是一篇由 Canonical 两位负责人自己写的选型说明，回答的是一个很具体的问题：新一代的 Charm 化可观测性栈（LMA2）为什么几乎整套押在 Grafana 生态上。文章先讲清楚 Juju 的模型驱动思路，再逐条对照 LMA2 的九项设计目标，最后落到 Loki 替换 Graylog、Grafana Agent 承担自监控这两个关键决策。读完你不仅能理解这次选型，还能拿到一张「评估一个监控栈该问哪些问题」的清单——尤其是关于索引、对象存储和部署足迹的那几条。

---

[Juju](https://juju.is) 重新构想了如何安全、可靠、大规模地运维软件。Juju 兑现的是[模型驱动运维（model-driven operations）](https://juju.is/model-driven-operations-manifesto) 的承诺。出色的可观测性无疑是运维好软件的关键要素，这也是为什么 Charmed Operator 生态长期以来一直让运维者能够运行各种开源监控软件。我们把这些 operator 统称为 [Logs, Metrics, and Alerts（LMA）](http://juju.is/docs/lma2) 栈。

随着云原生软件与微服务的到来，以及由此带来的系统复杂度上升，我们决定是时候打造运行在 Kubernetes 上的下一代 LMA 了。它需要能够监控运行在 Kubernetes、虚拟机、裸机或边缘上的工作负载。

回到设计阶段，我们也重新评估了哪些组件应该进入这个新的云原生 LMA。最终的设计由 [Grafana Labs](https://grafana.com/?pg=open-source-done-right-why-canonical-adopted-grafana-loki-and-grafana-agent-for-their-new-stack&plcmt=in-text) 主导或重度参与的开源项目组成。下面说说原因。

## Juju 的一点特别之处

Juju 在构建与运维基础设施上走的是根本不同的路线。它不把注意力放在虚拟机、子网、容器这类底层组件上，而是让用户专注于运维应用，其余的事由 Juju 处理。

任何 Juju 部署的核心都是一个 controller，它了解一组底层云（clouds），以及自己管理的 model 与 application 的状态。Juju 里的 [model](https://juju.is/docs/olm/models) 本质上是一组相关应用的工作区，而应用被称为 [Charmed Operator](https://juju.is/docs/sdk)。

一个 Charmed Operator 包含的代码知道如何安装、配置、集成并总体上运维某一份软件。它通过一个 agent 与 Juju controller 通信，而这个 agent 在你部署应用时会自动创建。Juju 的优势在于：无论你的底层云是 AWS、Azure、OpenStack、VMware 还是 Kubernetes 等等，Charmed Operator 的行为都一致。你永远只差一条 `juju deploy foo`，就能有把握地运维软件——用户体验与工具链在各云之间保持一致，并且支持云之间的无缝集成。

[Charmhub](https://charmhub.io) 上有不断增长的 Charmed Operator 集合，去看看！

## 面向新云原生世界的新 LMA

新的 LMA 栈，我们称之为 “LMA2”，有如下[设计目标](https://juju.is/docs/lma2)：

- **质量与可靠性：** 对任何软件来说，可用性与可靠性都是必须的，对监控软件更是如此。如果你的监控软件自己都没跑起来，没法告诉你还有什么别的东西坏了，那它到底有什么用？
- **可扩展性：** 监控有很强的网络效应。因此在资源充足的前提下，LMA2 应该能扩展到监控大量软件，让运维团队对基础设施和应用拥有尽可能深的洞察。
- **资源效率：** LMA2 应该既能跑在数据中心，也能跑在边缘，为完成使命所需的算力越少越好。
- **可组合性：** LMA2 应该由一组高质量的 Charmed Operator 组成，它们单独用着好，组合起来更好。
- **一致的用户体验：** LMA2 应该为最终用户保证一致、连贯的体验，工具之间看起来就是配套设计的——一个 UI 可视化所有类型的遥测数据。LMA2 还应该在遥测数据上生成一致的元数据，这样遥测的上下文（“它从哪来？”）就能用来打通各类遥测之间的孤岛——从 metric 到 log，从 log 到 alert——而这一切都在各处复用同一份元数据。
- **一致的运维体验：** 遵循相似理念的不同软件，在运维方式、失败模式、依赖和坑点上也是相似的。这种一致性对降低运维者的认知负担帮助极大。
- **监控覆盖范围：** 虽然起点是日志、指标与告警（毕竟 “LMA” 这个名字就是这么来的），但在云原生环境里还有其它极有价值的遥测类型，比如分布式追踪和合成监控。LMA2 的设计应该考虑可扩展性，以便能逐步处理更多类型的遥测数据。反过来说，很多软件并不是云原生的，甚至根本不在云上运行。LMA2 应该能监控远超 Kubernetes 边界的软件。举例来说，仅看 Canonical 自家的产品，LMA 就应该能监控 [Ceph](https://ubuntu.com/ceph)、[Charmed OpenStack](https://ubuntu.com/openstack)，以及运行在裸机上（通过 [MAAS](https://maas.io/)）或运行在 [LXD](https://ubuntu.com/appliance/lxd) 容器、虚拟机里的软件。
- **易于运维：** 我们希望 LMA2 用起来像一台家电，可调的旋钮尽可能少，开箱即用功能就很强。我们希望彻底消除为 Juju 工作负载搭建监控的重复劳动；它应该简单到只需建立几个 Juju relation。
- **展示 Juju 模型的声明式能力：** 如果某项功能或集成可以恰当地建模为 Charmed Operator 之间的 relation，那就应该这么做。同时，relation 必须在语义上有意义：看着一个 Juju model，你应该能直观理解两个 charm 建立 relation 之后会产生什么结果。

上面的设计目标很有野心，而我们对目前成果的成形方式非常满意！我们的成功在很大程度上要归功于 [Prometheus](https://prometheus.io)、[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=in-text) 和 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text) 这些项目的出色质量，以及它们的理念与 LMA2 设计目标的高度契合，下面就深入讲讲。

## Grafana、Prometheus、Alertmanager、Loki 来救场

在 Canonical，开源是我们 DNA 的一部分。Juju 和整个 Charmed Operator 生态都是开源的。在这一点上我们与 Grafana 的人看法一致，他们是优秀的开源公民，对社区响应迅速，整体合作起来很愉快。

### 基于 Grafana 生态构建的诸多理由

当然，光是人好不够，软件也得好！由 Grafana Labs 主导和参与的开源项目没有让人失望！简而言之，我们决定通过组合 Grafana 项目来构建 LMA2 的理由如下（不分先后！）：

1. 把开源做对了。
2. 组件易于集成。
3. 资源效率高。
4. 共享后端组件。
5. 对象存储的用法直白。
6. 理念与 UX 一致（细到「Loki 就是日志界的 Prometheus」）。
7. 性能与可扩展性良好。
8. 覆盖多种遥测类型（metrics、logs、distributed tracing、synthetic monitoring 等）。
9. Grafana Agent 的 agent 方案很成熟：一个顶一堆！

展开说：Prometheus、Alertmanager 和 Grafana 一直是上一代 LMA 的支柱，再次依赖它们完全不需要犹豫：用户熟悉、质量可靠、易于使用、设计理念一致、资源效率高——全都齐了！

### Loki：对日志分析的一次清新重构

Loki，即「日志界的 Prometheus」，在 LMA2 中取代了 Graylog，成为日志分析组件的选择。我们做了一次细致的评估，涉及运维易用性、与其他 LMA2 组件的集成难易、依赖稀疏程度和可扩展性等方面。看到 [Loki 2.0 取消了专用索引存储](https://grafana.com/blog/2020/10/28/loki-2.0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki/?pg=open-source-done-right-why-canonical-adopted-grafana-loki-and-grafana-agent-for-their-new-stack&plcmt=in-text) 时我们非常兴奋，这进一步缩小了 LMA2 的足迹。而且 Loki 用的是对象存储而不是复杂的数据库，这对可靠性与运维易用性来说是极好的。在用户体验的一致性方面，Loki 与 Grafana 集成得非常好，[LogQL 对 Prometheus 用户来说很熟悉](https://grafana.com/docs/loki/latest/logql/?pg=blog&plcmt=in-text)。

> 💡 **译注**：为什么「取消专用索引存储」值得单拎出来当决策依据？因为日志系统的成本大头历来不在日志本身，而在索引——全文索引要按词切分、要维护倒排表，索引体积常常超过原始日志，而且索引服务本身又是一个需要高可用、需要备份、故障后要重建的有状态组件。Loki 的做法是只给少量标签建索引，日志内容压缩后直接放对象存储，查询时再暴力扫描匹配的时间窗口。代价是复杂检索比全文索引慢，收益是存储便宜一个量级、组件少一大截。对 LMA2 这种要跑到边缘、要尽量少占资源的栈来说，这个权衡几乎不用想。

### Grafana Agent：遥测采集的主力

Grafana Agent 也值得专门表扬。监控非常受益于网络效应：你一起监控的东西越多，就越容易找到关联和根因。让遥测采集变得容易启用，有助于实现这种网络效应：一个 agent 就能采集并转发 metrics、logs 和 distributed traces，这大大降低了把监控铺到大量系统上的成本与复杂度。我们太喜欢 Grafana Agent 了，以至于 LMA2 的自监控能力也将用它来构建！我们预见了两种自监控模式：一种是把数据发往远端的 LMA2 栈（可以类比 Prometheus federation，但覆盖整个栈），另一种是栈监控自身，用于自包含的部署。

{{< figure src="/images/posts/grafana/778-open-source-done-right-why-canonical-adopted-grafana-loki-and-grafana-agent-for-their-new-stack/02-self-monitoring-modes.svg"
    caption="LMA2 自监控的两种模式：同一个 Grafana Agent，区别只在数据写往远端 LMA2 还是留在本集群内。" >}}

### 一图胜千言

Juju 的声明式特性非常适合用图形来表示。

*上图：一个承载 LMA2 栈的 Juju model 的图形化表示。为了可读性，Grafana Agent 与各组件之间的监控 relation 未在图中画出。（原文此处为 Juju 模型的可视化截图，源链接在抓取时已损坏，故略去。）*

下面这张图表示的是一个 Juju model 中 LMA2 的部署，以及各个 Charmed Operator 之间如何交互。（注意，图中的内容并非都已实现。）

{{< figure src="/images/posts/grafana/778-open-source-done-right-why-canonical-adopted-grafana-loki-and-grafana-agent-for-their-new-stack/01-lma2-architecture.svg"
    caption="LMA2 的部署形态：被监控目标由 Grafana Agent 采集，数据进入独立 MicroK8s 集群里的 Loki / Prometheus / Alertmanager，Grafana 作为统一入口，对外只经 Ingress 暴露少数端点。" >}}

如前所述，由 Grafana Agent 对栈做自监控是我们期待很快实现的功能。同样，我们正在把 Ingress controller 做成 charm（Juju 社区把创建 Charmed Operator 的过程称为 charming），这样我们就能对外暴露各种端点，以便从 [MicroK8s](https://microk8s.io/) 集群外部监控或接收数据——出于可靠性考虑，我们希望 LMA2 托管在一个专用的 MicroK8s 集群里，与被监控的工作负载尽量少共享基础设施。需要暴露到 MicroK8s 集群外部的端点有：

- Loki 的 `push_api` 端点
- Prometheus、Alertmanager 和 Grafana 的 Web UI
- Prometheus 的 `remote_write`（注意：我们目前不打算实现 Prometheus federation 或 `remote_read` 的支持，但如果出现这样的需求……）

> 💡 **译注**：为什么强调「独立的 MicroK8s 集群」而不是和被监控负载混部？这是监控系统的经典反模式问题：如果监控与被监控共享同一套基础设施，那么被监控系统出故障时（节点宕机、控制面不可用、网络分区），监控往往同时失效，你恰好失去了诊断它的手段。物理隔离（哪怕只是逻辑上独立的集群）买到的是「故障域不重叠」。代价是要额外维护一个集群，以及在网络策略上开口子——这也解释了为什么文章后面要专门列一遍需要暴露哪些端点：每一个开口都是隔离性的成本。

## 而这只是开始

就遥测类型而言，新的云原生 LMA2 目前聚焦在 metrics、logs 和 alerts 上。但可观测性不止这些，在云原生环境里尤其如此。在[「什么是可观测性？」](https://ubuntu.com/observability/what-is-observability) 页面上，我们讨论了另外几种遥测类型，比如 distributed tracing、终端用户监控与合成监控。Grafana 生态里有 [Grafana Tempo](https://grafana.com/docs/grafana/latest/datasources/tempo/?pg=blog&plcmt=in-text) 和 [k6](https://k6.io/) 这样的项目正好满足这些需求，这让我们有信心：随着 LMA2 不断成长、能力变强，它也能像今天用 Prometheus、Grafana 和 Loki 那样，继续用上理念一致、质量可靠的项目。

我们想在 LMA2 上推进的另一个方向是高可扩展性与高可用性。我们正饶有兴致地关注 [Cortex](https://grafana.com/oss/cortex/?pg=blog&plcmt=in-text)，把它视为给 Prometheus 体验带来多租户与韧性的途径；而 Loki 在这个维度上已经具备了我们所需的很多能力。

来 [Charmhub Mattermost](https://chat.charmhub.io/charmhub/channels/lma) 和我们一起把模型驱动的可观测性做成一等体验，看看 [LMA2 文档](https://juju.is/docs/lma2)，或者直接上手[试一试 LMA Light](https://juju.is/docs/lma2/on%20MicroK8s)！

---

## 总结

- **选型的锚点是「运维负担」而不是「功能清单」**。Loki 胜出的直接原因是去掉专用索引、只用对象存储，这同时改善了足迹、可靠性和运维难度三件事。
- **九项设计目标里最容易被忽略的是「一致的元数据」**：只有 labels / metadata 在各信号间统一，才能从 metric 跳到 log、再从 log 跳到 alert；否则仍然是三个孤岛加一个统一 UI。
- **Grafana Agent 在这里是「一个组件顶三条流水线」**：metrics、logs、traces 共用同一个采集进程，这既是资源效率上的收益，也是把监控铺开的边际成本下降的原因。
- **隔离换来的是故障域不重叠**，代价是 Ingress 需要开口子；文章列出的三类端点（`push_api`、Web UI、`remote_write`）就是这个代价的具体形状。
- **边界要说清楚**：`remote_read` 与 Prometheus federation 当时并不在计划内，多租户与高可用要靠 Cortex + Loki 后续补齐，属于未完成项而非已交付能力。
- 一句话：这次选型的本质是用「组件少、依赖稀、对象存储兜底」换「运维一套栈的长期成本」。

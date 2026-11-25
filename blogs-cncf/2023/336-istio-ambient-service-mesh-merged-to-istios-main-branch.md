# Istio ambient 服务网格合入 Istio 主分支

> 原文标题：Istio ambient service mesh merged to Istio’s main branch
> 原文链接：https://www.cncf.io/blog/2023/03/14/istio-ambient-service-mesh-merged-to-istios-main-branch/
> 发布日期：2023-03-14

---

## 核心要点

- Istio ambient mesh 于 2022 年 9 月以实验分支形式发布，2023 年 3 月正式合入 Istio 主分支，为在 Istio 1.18 中发布、并在未来版本中默认安装铺平了道路。
- ztunnel 组件被**从零重写**为 Rust 实现，目标是快、安全、轻量；这是 ambient 数据面性能与资源占用的关键一步。
- waypoint proxy 的配置被大幅简化以提升可调试性与性能，同时新增 `istioctl x waypoint` 与 `istioctl pc workload` 两个命令。
- 用户现在可以把 AuthorizationPolicy 这类 Istio 策略**显式绑定到 waypoint proxy**，而不是只能通过选择目标工作负载来间接生效。
- 该成果由 Google、Solo.io、Microsoft、Intel、Aviatrix、Huawei、IBM 等多方社区协作完成，当时仍是 pre-alpha 阶段，可照入门指南试用。

## 导读

ambient mesh 是 Istio 对「sidecar 到底该不该每 Pod 一个」这个长期争论给出的回答：把数据面拆成每节点共享的 L4 组件和一个按需引入的 L7 代理，让不需要 L7 能力的工作负载彻底摆脱 sidecar。这篇文章宣布 ambient 从实验分支合入主分支，并逐条说明从 2022 年 9 月初次发布以来做了哪些改动——ztunnel 用 Rust 重写、waypoint 配置简化、新增 istioctl 命令、策略可以显式绑定到 waypoint。这些改动共同指向同一个目标：对应用完全透明，同时让组件更简单、更轻量。读完之后你会知道 ambient 距离「能装、能用」还有多远，以及该从哪里参与进来。

---

*客座文章，原发于 [Istio 博客](https://istio.io/latest/blog/2023/ambient-merged-istio-main/)，作者 John Howard 与 Lin Sun。*

Istio ambient 服务网格于 [2022 年 9 月](https://istio.io/latest/blog/2022/introducing-ambient-mesh/)在一个实验分支中发布，为 Istio 引入了一种不带 sidecar 的新数据面模式。通过与 Istio 社区（横跨 Google、Solo.io、Microsoft、Intel、Aviatrix、Huawei、IBM 等）的协作，我们很高兴地宣布：Istio ambient mesh 已从实验分支毕业，合入 Istio 主分支！这是 ambient mesh 的一个重要里程碑，为在 Istio 1.18 中发布 ambient、以及在 Istio 未来的版本中默认安装它铺平了道路。

## 初次发布以来的重大变化

ambient mesh 的设计目标是简化运维、扩大应用兼容性、降低基础设施成本。ambient 的终极目标是对你的应用完全透明，为此我们对 ztunnel 与 waypoint 两个组件做了一些改动，让它们更简单、更轻量。

- ztunnel 组件被从零重写，做到快、安全、轻量。详见 [Introducing Rust-Based Ztunnel for Istio Ambient Service Mesh](https://istio.io/latest/blog/2023/rust-based-ztunnel/)。
- 我们大幅改动了 waypoint proxy 的配置方式，简化配置以提升其可调试性和性能。这一点我们很快会在后续博客中专门介绍。
- 新增 `istioctl x waypoint` 命令，帮你方便地部署 waypoint proxy；同时新增 `istioctl pc workload`，帮你查看工作负载信息。
- 用户现在可以显式地把 Istio 策略（例如 AuthorizationPolicy）绑定到 waypoint proxy，而不是通过选择目标工作负载来绑定。

{{< figure src="/images/posts/cncf/336-istio-ambient-service-mesh-merged-to-istios-main-branch/01-ambient-dataplane.svg"
    caption="ambient 的数据面：L4 由每节点共享的 ztunnel 承担，需要 L7 处理时才引入 waypoint proxy，业务容器无需任何改动。" >}}

> 💡 **译注**：为什么「把策略显式绑定到 waypoint」值得单独列一条？因为 ambient 模式下 L7 策略的执行点从「每个 Pod 旁边的 sidecar」搬到了「一组工作负载共享的 waypoint」。若策略仍按传统方式挂在目标工作负载上，读者会以为策略由目的端 Pod 执行；显式绑定之后，配置里能直接看出这条 AuthorizationPolicy 是由哪个 waypoint 生效的，排障时不必再反推「这个命名空间到底有没有 waypoint」。

> 💡 **译注**：ztunnel 用 Rust 重写的意义不在语言本身，而在资源模型。sidecar 模式下每个 Pod 都要带一个代理进程，内存与 CPU 随 Pod 数线性增长；ambient 把 L4 收敛成每节点一个 ztunnel，节点上的 Pod 再多也只多一份代理开销——这正是原文所说「降低基础设施成本」的具体来源。

## 参与进来

照着我们的[入门指南](http://preliminary.istio.io/latest/docs/ops/ambient/getting-started/)操作，今天就能试用 ambient 的 pre-alpha 构建。我们很期待听到你的反馈！想进一步了解 ambient：

- 加入 Istio [slack](https://slack.istio.io/) 中的 #ambient 与 #ambient-dev 频道。
- 参加每周三举行的 ambient 贡献者[例会](https://github.com/istio/community/blob/master/WORKING-GROUPS.md#working-group-meetings)。
- 看看 [Istio](http://github.com/istio/istio) 与 [ztunnel](http://github.com/istio/ztunnel) 仓库，提交 issue 或 PR！

---

## 总结

- **这是一次「毕业」而不是「发布」**：ambient 从实验分支进入主分支，意味着代码进入正常发布节奏；但合入时仍是 pre-alpha，生产可用要等到 Istio 1.18 之后。
- **两个组件的分工在变清晰**：ztunnel 负责每节点共享的 L4 数据面（用 Rust 重写以保证快、安全、轻量），waypoint 负责按需的 L7 处理，不需要 L7 的工作负载可以完全没有代理。
- **可运维性是本轮改动的重点**：简化 waypoint 配置、新增 `istioctl x waypoint` 与 `istioctl pc workload`、允许把策略显式绑定到 waypoint——三条都在解决「出问题时怎么看出来」。
- **它的价值主张是成本与兼容性**：去掉 sidecar 同时降低了资源开销和对应用的侵入性，这两点才是 ambient 相对传统 sidecar 模式的真正卖点。
- **别把 pre-alpha 当成能上生产的版本**：入门指南里用的是 preliminary 站点，API 与行为仍可能变；评估阶段应先在非关键命名空间验证 L4 能力，再考虑引入 waypoint。

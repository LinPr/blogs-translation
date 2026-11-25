# WebAssembly 组件如何把 Kubernetes 的边界延伸到多云、边缘以及更远处

> 原文标题：How WebAssembly components extend the frontiers of Kubernetes to multi-cloud, edge, and beyond
> 原文链接：https://www.cncf.io/blog/2024/07/01/how-webassembly-components-extend-the-frontiers-of-kubernetes-to-multi-cloud-edge-and-beyond/
> 发布日期：2024-07-01
> 原文作者：Taylor Thomas（CNCF Ambassador，Cosmonic 工程总监）

---

## 核心要点

- WebAssembly 组件是可按接口拼装的 Wasm 二进制，体积从几 KB 到个位数 MB，可跨语言、跨操作系统、跨架构互通，并以 OCI artifact 形式打包分发。
- wasmCloud 提供 Wasm 原生的编排能力：用 wadm 承担调度器 + controller manager + API server 的职责，用 NATS 支撑的 lattice 承担连接层与分布式 KV 存储。
- 关键在于 `wasmcloud-operator` 把 wasmCloud 接进 Kubernetes 的 operator 模式，因此不必改动节点、无需自定义 node pool，就能把组件当作 Kubernetes 里的一等负载。
- 组件负载在 Kubernetes 里的操作方式与其它负载完全一致：`kubectl apply` 提交应用清单，`kubectl get applications` 查状态。
- 这种组合把多集群、多云、边缘这些传统难点变成一等用例，可以按区域等条件把负载调度到不同集群，组成「超级集群」。
- 制造分析公司 MachineMetrics 已在车间产线落地：在边缘设备上直接处理高频数据并实时流向云端，而这正是容器难以胜任的环境。

## 导读

这篇文章回答一个很实际的疑问：如果你已经在 Kubernetes 上投入很多，基础设施管理已经不是问题，那为什么还要引入 WebAssembly？作者的答案不是「替换」，而是「扩展」——用 operator 模式把 wasmCloud 接进现有集群，让组件成为 Kubernetes 可以调度、可以声明式管理的一种新负载。文章先讲清组件与容器的类比与差异，再用一张层次对照说明 wasmCloud 之于组件恰如 Kubernetes 之于容器，最后落到多云、边缘场景和已经跑在工厂产线上的真实案例。读完之后你能判断：什么情况下该在 Kubernetes 旁边加一层 Wasm 编排，而不是把它推倒重来。

---

WebAssembly（Wasm）组件已经就位，并且正在解锁新的计算范式。与此同时，CNCF 的 [**wasmCloud**](https://wasmcloud.com/) 为分布式组件提供了 Wasm 原生的编排能力——本质上，它就是面向 WebAssembly 的 Kubernetes。

这对在大型生产环境中使用组件来说是件好事，但有一个问题随之而来：*为什么要把整套基础设施换掉？* 如果你已经在 Kubernetes 上投入了大量资源，健壮的基础设施管理对你而言已经解决，你并不想在节点层面做改动，更不用说更换编排器了。

幸运的是，wasmCloud 能以快速、非侵入、Kubernetes 原生的方式与你现有的云原生环境无缝集成。不需要折腾自定义 node pool 或额外配置：Kubernetes 的 operator 模式让我们有办法把 WebAssembly 当作不止是一个运行时，从而充分利用组件的能力。借助组件的灵活性，我们可以在多区域、多集群、多云和边缘环境这些传统的挑战领域里，延伸 Kubernetes 的边界。

## Kubernetes 遇上组件

**WebAssembly 组件**是可以像积木一样拼装起来的 Wasm 二进制，无论它们最初用什么语言编写。一个服务可能用 Go 写，另一个用 Rust，再一个用 JavaScript，但它们都能通过共享的 API 互相通信。和任何 Wasm 二进制一样，它们可以运行在任何操作系统和任何架构上。

组件可移植、体积小（从几 KB 到个位数 MB），并以 [OCI artifact](https://tag-runtime.cncf.io/wgs/wasm/deliverables/wasm-oci-artifact/) 的形式打包，所以与容器产生某种类比是不可避免的。但它们同时也是全新的东西：针对众所周知的 API 与接口编写的可复用构建块，具备真正的多语言互操作性。

在有组件的世界里，软件开发变得灵活得多，平台工程也不再是一场抓 bug 的苦役。开发者不必担心要为自己选定的语言重写某些东西，平台工程师则可以按最贴合自身需求的方式自由组合平台。

继续阅读

- 从 [WebAssembly 101](https://www.cncf.io/blog/2024/03/12/webassembly-on-kubernetes-from-containers-to-wasm-part-01/) 开始入门
- 把 wasmCloud [带进电信行业](https://www.cncf.io/blog/2024/01/05/bringing-webassembly-to-telecoms-with-cncf-wasmcloud/)
- 看看 [Wasm 全景图](https://www.cncf.io/blog/2023/09/06/introducing-the-wasm-landscape/)，有英文和中文版本
- [如何运行 Wasm](https://www.cncf.io/online-programs/cncf-on-demand-webinar-run-wasm-shim-this-way/)：一场点播视频
- 立即注册 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

组件的可插拔特性在设计之初就考虑了云原生世界。当你希望尽量减少跨网络边界的通信时，可以把这些服务全部[**组合**进一个二进制](https://wasmcloud.com/docs/concepts/linking-components/linking-at-build#overview)。当你希望独立地扩缩容（或独立维护）这些服务，或者服务需要运行在靠近分布式数据源的地方时，你可以用 wasmCloud 以分布式方式运行各个组件——wasmCloud 扮演的正是 WebAssembly 组件的编排器角色。（当然，构建期组合好的组件同样可以跑在 wasmCloud 上。）

如果组件可以类比容器，那么 wasmCloud 就类比 Kubernetes：它提供 Wasm 原生编排，让团队能在分布式环境中、在规模化场景下充分使用组件。两者的架构在高层面上有若干相似之处：

- **wasmCloud Application Deployment Manager（wadm）** 是系统的编排层，相当于把 Kubernetes 的调度器、controller manager 和 API server（针对一部分 API）三合一。
- wasmCloud 的**控制接口**在连接层（称为 “lattice”）上路由消息，就如同 API server 充当 Kubernetes 的空中交通管制系统。
- wasmCloud 的工作负载是组件而非 Pod 里的容器，但它们同样以 **OCI artifact** 的形式打包（因此可以从同样的 registry 拉取）。
- 在 wasmCloud 中，WebAssembly 运行时 **Wasmtime** 在给定的宿主环境中运行组件，而 Kubelet 负责在 Kubernetes 节点上协调 Pod 的执行。

正如组件与容器之间的情况，两者也存在一些重要差异：例如 wasmCloud 使用 CNCF 的 [NATS](https://nats.io/) 项目作为连接层以支持「分布式优先」的思路，*同时*也把它用作状态的分布式键值存储。这些特征让 wasmCloud 非常适合把工作负载轻松、安全地分布到多个云、集群和区域——而 Kubernetes 的可扩展性意味着，借助 CRD 和 operator 模式把这些能力带到现有云原生基础设施上是件简单的事。

下图对照两者的职责分层：

{{< figure src="/images/posts/cncf/860-how-webassembly-components-extend-the-frontiers-of-kubernetes-to-multi-cloud-edge-and-beyond/01-analogy.svg"
    caption="wasmCloud 与 Kubernetes 的层次对照：wadm 对应调度器 / 控制器 / API server，lattice 对应 API server 的连接中枢，Wasmtime 对应 kubelet 的执行职责。" >}}

## 多云、边缘以及更远处

通过开源项目 [**`wasmcloud-operator`**](https://github.com/wasmCloud/wasmcloud-operator) 与 Kubernetes 集成，wasmCloud 在多集群、多云和边缘这些历史上颇具挑战的领域里对 Kubernetes 形成补充与延伸。WebAssembly 二进制和 wasmCloud 自身的体积与效率，使得在资源受限的环境中运行分布式应用变得实际可行得多。与此同时，wasmCloud 的 lattice 不仅提供了跨不同云或区域连接 Kubernetes 集群的手段，还能安全、大规模地迁移关键业务负载。

有了这些工具，构建一个由若干较小集群组成的「超级集群」就变得相当直接：负载按区域或其它条件被调度到某个集群。过去极具挑战性的架构模式，在 wasmCloud 与 Kubernetes 配合之下成了一等用例，而且底层基础设施无需任何改动。

借助 `wasmcloud-operator`，你可以运行组件负载，*方式与在 Kubernetes 中运行其它任何东西完全一样*。更进一步，你可以直接用 `kubectl apply` 部署 wasmCloud 应用清单，并用 `kubectl get applications` 查看 wasmCloud 应用的状态。

下图示意声明式的提交与下发路径：

{{< figure src="/images/posts/cncf/860-how-webassembly-components-extend-the-frontiers-of-kubernetes-to-multi-cloud-edge-and-beyond/02-operator-flow.svg"
    caption="wasmcloud-operator 的调和路径：Application CRD 被转成 wadm 应用清单，再经 lattice 下发到各宿主上的 Wasmtime 执行。" >}}

这个 operator 已经在工厂产线上投入使用。借助组件，制造分析公司 [MachineMetrics](https://www.youtube.com/watch?v=fQdkNGZqYZA&list=PLj6h78yzYM2MQteKoXxICTWiUdZYEw6RI&index=6) 可以在边缘设备上直接处理高频数据并实时流向云端——运行在容器极具挑战的环境里，同时始终与 Kubernetes 集成。MachineMetrics 数据平台团队的工程师 Jochen Rau 表示：「wasmCloud-operator 让这件事用我们现有的工具就能轻松管理。我们把计算负载部署在 wasmCloud 的 lattice 上。我们正在跨越边缘与云的边界。」

## 结语

组件正在开启新一轮计算浪潮，在其中，新的互操作与复用模式成为可能。Kubernetes 的可扩展性意味着，希望立刻开始利用组件的团队无需改动基础设施就能做到——并且在策略、可观测性和打包等领域已经与现有云原生工具链完成集成。

你现在就可以在 Kubernetes 上试用 wasmCloud——看看 [wasmCloud 文档中的演练](https://wasmcloud.com/docs/deployment/k8s/)。如果你刚开始接触 WebAssembly 组件，[wasmCloud quickstart](https://wasmcloud.com/docs/tour/hello-world) 是个很好的起点。如果你想进一步了解如何在 Kubernetes 上运行组件，或者对生态有疑问，[加入 wasmCloud Slack](https://slack.wasmcloud.com/)。

> 💡 **译注**：为什么这场「扩展」值得认真看待，而不是又一轮概念炒作？关键在于它没有要求你迁移基础设施。Kubernetes 的 operator 模式本质上是一种「把外部系统的运维知识编码进控制器」的机制，wasmcloud-operator 正是用这一点把 Wasm 编排接进了既有集群：CRD 负责声明，控制器负责调和，最终执行仍落在你熟悉的节点与 CNI 之上。反过来说，这也划定了它的适用边界——如果你需要极致的启动密度、强隔离或者跨云的细粒度调度，组件与 lattice 才有明显收益；如果只是跑几个普通微服务，多引入一层编排只会增加理解成本。

---

## 总结

- **定位是扩展而非替换**：wasmCloud 通过 `wasmcloud-operator` 接入 Kubernetes，不碰节点、不改 node pool，已有集群可以原地获得 Wasm 组件编排能力。
- **类比关系要记牢**：组件之于容器、wasmCloud 之于 Kubernetes；wadm 对应调度器 + controller manager + API server，lattice（基于 NATS）对应连接层，Wasmtime 对应 kubelet 的执行职责。
- **差异在连接与状态**：wasmCloud 用 NATS 同时承担连接层与分布式 KV，这种「分布式优先」的设计正是它能跨云、跨区域调度负载的基础。
- **收益集中在难啃的场景**：多集群、多云、边缘和资源受限环境才是组件的用武之地，MachineMetrics 的产线案例证明了它在容器吃力的地方仍能落地。
- **两条落地路径**：对性能与网络边界敏感时用构建期组合成单一二进制；需要独立扩缩容或贴近分布式数据源时，用 wasmCloud 分布式运行组件。
- **一句话概括**：WebAssembly 组件不抢 Kubernetes 的活，它把 Kubernetes 的调度边界推到了云、区域和边缘设备的尽头。

# 组件 vs 容器：要打一架吗？

> 原文标题：Components vs. Containers: Fight?
> 原文链接：https://www.cncf.io/blog/2025/04/09/components-vs-containers-fight/
> 发布日期：2025-04-09

---

## 核心要点

- WebAssembly 组件与容器**不是替代关系**：组件抽象的是应用逻辑本身，容器抽象的是可移植、隔离、可复现的运行环境。
- 组件的三大规定性来自 WASI 0.2 引入的 **Component Model**：可互操作（Rust 组件能调 Go 组件的函数）、可组合（构建期合并）、可内省（依赖写在二进制里）。
- 一个组件产物可在任意支持该规范的 Wasm 运行时上运行，**不必按 OS × 架构各构建一份**；体积通常在 KB 到 MB 级。
- 冷启动是容器路线的核心成本：超过 **80%** 的容器支出花在闲置基础设施上（DataDog 2024 State of Cloud）。
- 组件毫秒级启动，因此不需要「以防万一」的常备实例；这也是人们想跑组件的首要原因。
- 正确分工是 **Kubernetes 管基础设施、wasmCloud 管应用**：host 可跑在集群内，也可跑在裸金属、VM、IoT 设备上。

## 导读

「WebAssembly 组件会不会取代容器」是云原生圈这两年反复出现的问题，而这篇文章给的是一个明确的「不会，但会改变分工」的答案。作者先把组件讲清楚——它不是「更小的容器」，而是 WASI 0.2 那套 Component Model 定义的、带接口与依赖声明的应用级抽象；然后按可移植性、体积、通信方式三个维度与容器逐条对比，指出真正分水岭在于「谁抽象了什么」。后半篇把视角拉到编排层：Kubernetes 在边缘与资源效率上的两个硬伤（镜像最小也有几 MB、闲置实例占掉八成支出），以及 wasmCloud 如何把 host 挂在 K8s 上补足这些短板。文中有 Adobe、MachineMetrics 与电信行业的三个落地案例。

---

WebAssembly 组件为在云原生环境中部署微服务和其他应用提供了一种新方式。这自然引出疑问：这个后起之秀是要取代容器吗？还是说，又属于「表面上的对手其实得学着共处」的那类情形？

要得到像样的答案，我们需要考察两种技术的异同，再考虑该如何理解各自的适用场景——无论单独使用还是协同工作。

之后我们会探讨 WebAssembly（Wasm）如何把容器编排的边界扩展到多云、边缘与设备端。

但首先：什么是 WebAssembly 组件，它与容器有何不同？

## **什么是 WebAssembly 组件？**

WebAssembly 是一种高效字节码格式，面向虚拟指令集架构。当你把所选语言的代码编译成 Wasm 二进制，就可以在任何能安装 WebAssembly 运行时的地方运行这个精简二进制（本质上是一个极小的虚拟机）。

**WebAssembly 组件**在核心 Wasm 格式之上增加了一层标准化规范，让二进制变得……

1. **可互操作**：组件可以通过与语言无关的接口从其他组件导入、导出函数——也就是说，一个用 Rust 写的组件可以调用一个用 Go 写的组件里的函数。
2. **可组合**：两个或更多组件可以在构建期合并成单个组件。
3. **可内省**：当一个组件从另一个组件导入（也就是依赖）函数时，该依赖在二进制内部就有定义，可被系统或运维人员内省。

> 💡 **译注**：这三条里最容易被低估的是第三条「可内省」。容器镜像的依赖关系在运行时才通过环境变量、DNS 名、端口绑定这些「约定」暴露出来，平台侧看到的是一张网络调用图；组件的依赖是编译期就写进二进制的接口名与版本，平台可以在调度前就知道「这个组件需要什么」，不必等它启动后去探测。这是 wasmCloud 那类运行时能做细粒度能力注入（capability injection）的前提。

***WebAssembly Component Model 随 [WebAssembly System Interface（WASI）0.2](https://wasi.dev/) 一同引入。想深入了解可看这篇[博客](http://wasmcloud.com/blog/wasi-preview-2-officially-launches/)，Luke Wagner 的 [WasmCon 演讲](https://www.youtube.com/watch?v=tAACYA1Mwv4) 也仍是这个概念的最佳入门。***

与容器并置来看，几个主要差异立刻浮现：

- **可移植性**：单个组件可以在任何支持组件规范的 WebAssembly 运行时（例如 Wasmtime）上运行。你不需要为每个操作系统、每种架构各构建一个组件。一个产物，处处运行。
- **体积**：WebAssembly 二进制很小——通常在 KB 到 MB 量级——因此在给定硬件上可以塞进更多工作负载。
- **通信**：在编排部署中，容器之间跨网络边界通信，而这些网络通信在规模化时往往是一大笔开销来源。在任何支持组件的 Wasm 系统里，紧耦合的组件可以被组合到一起——在 wasmCloud 中，分布式组件可以通过动态运行时链接通信。

*容器与组件的数字化对比*

{{< figure src="/images/posts/cncf/1181-components-vs-containers-fight/01-container-vs-component.svg"
    caption="容器与组件的六个维度对比：关键差别不在「大小」，而在于抽象边界画在哪一层——容器把应用连同用户态库一起打包，组件只抽象应用逻辑本身。" >}}

从高层看，最重要的区别或许是：**组件只抽象应用逻辑本身**。

即便最精简的无发行版基础镜像，也包含应用与内核之间最低限度的一批库；而容器镜像里往往还有多得多的库与工具。当你想要在 devcontainer 里拉起一套标准开发环境时，这非常好——那正是容器的完美用例，如今让组件做这事并不合理。容器是「可移植、隔离、可复现环境」的理想方案。

相比之下，组件才是应用层面恰当的抽象层级。

## **抽象的纪元**

你可以把软件部署的时间线理解为一次次递进的抽象纪元。

*抽象的纪元*

{{< figure src="/images/posts/cncf/1181-components-vs-containers-fight/02-abstraction-epochs.svg"
    caption="四个部署纪元：每一层抽象解决的问题都是「把什么从底层硬件依赖里解耦出来」，组件这一层解耦的是应用自身与运行时。" >}}

我们从紧耦合的单体系统起步。虚拟机把操作系统与特定硬件解耦，降低了对数据中心的依赖。容器作为下一个抽象层级出现，容器编排器则帮助应用运行得更灵活、更高效。

再下一层抽象——WebAssembly 组件——把应用视为一组可互换的组件，在运行时链接。用组件构建出来的应用，小而可移植，且天然多语言。

与虚拟机相比，容器带来了效率提升，但在规模化与边缘场景下编排容器时，仍有一些显著限制。

## **编排效率**

Kubernetes 让大规模的「平移上云」成为可能，对抽象基础设施不可或缺，但**在运行应用这件事上并不好用，除非再补一大堆额外工作**。在 Kubernetes 上运行容器化应用的传统方式面临几个明显限制：

- **边缘部署**：用 Kubernetes 在边缘跑容器很困难，即便使用轻量发行版。最小的容器也有几 MB，于是可用资源光是让 Kubernetes 跑起来就被占满了。
- **资源效率与冷启动的代价**：超过 80% 的容器支出花在闲置基础设施上（[DataDog 2024 State of Cloud](https://www.datadoghq.com/state-of-cloud-security/)）。容器化应用需要容器持续运行以应对流量尖峰、并满足标准的延迟预期。正如数据所示，维持「以防万一」的实例在跑是很贵的。

由于组件能在毫秒级启动，它们不存在这类问题。人们想跑组件的第一个（也很可能是最常见的）原因，就是它能显著改善那些依赖 Kubernetes 的场景下的资源效率。有了组件，团队可以用自己选的任何语言写代码并在任何地方运行，包括那些连容器都不现实的地方。

如果一个组织已经在用 Kubernetes，那么用 **wasmCloud** 在既有集群上跑组件很容易——wasmCloud 是一个 WebAssembly 编排器，可独立运行，也可跑在 Kubernetes 本身之上，用于规模化运行分布式 Wasm 应用。

事实上，wasmCloud 能帮助扩展 Kubernetes，去攻下多云与边缘这类传统难题区域。

## **WebAssembly + Kubernetes：云原生的新双打组合**

在 wasmCloud 的一个早期用例中，[**Adobe**](https://www.cncf.io/blog/2022/11/17/better-together-a-kubernetes-and-wasm-case-study/) 借助 wasmCloud 验证了自己可以让 Kubernetes 资产更高效。此后该公司持续扩大 Wasm 的使用：[**来自 Adobe 与 Akamai 的工程师**](https://www.youtube.com/live/B1Q_Xx5i6Ek?feature=shared) 与 wasmCloud 合作，把 WebAssembly 跑在云服务、Kubernetes 集群和边缘上。

在工业领域，[**MachineMetrics 使用 wasmCloud**](https://youtu.be/fQdkNGZqYZA?feature=shared) 把平台能力在边缘与云之间迁移，并获得动态容错能力。在电信领域，[WebAssembly Canvas TM Forum Catalyst 项目](https://www.cncf.io/blog/2024/01/05/bringing-webassembly-to-telecoms-with-cncf-wasmcloud/) 证明了在管理其开放 API 资产时**用 wasmCloud 取代** Kubernetes 的价值，目前正在评估 wasmCloud 如何与 Kubernetes 协同以进一步提升效率。

wasmCloud host 可以跑在 Kubernetes 集群上，也可以跑在集群之外：裸金属、虚拟机、IoT 设备，或几乎任何你想要的地方。无论 host 跑在哪，它们都能被连接起来。Kubernetes 通过编排 wasmCloud host 来承担基础设施管理，而 wasmCloud 承担应用级操作，并完整支持组件能力。

> 💡 **译注**：这里的「双向」分工值得留意——不是把 Wasm 塞进容器里当更小的镜像用，而是让 K8s 的对象模型里出现一种不属于 Pod 的工作负载。wasmCloud host 本身是一个 Pod（或一个 systemd 服务），它在 K8s 看来是普通进程；真正被调度、被链接、被更新的是 host 内部的组件，那套生命周期由 wasmCloud 的 control plane 管。于是升级单个组件不必重建 Pod、不必滚动重启，这是「容器内套容器」做不到的。

***想在本地的 kind 集群上跑一遍 WebAssembly 组件？参考 [wasmCloud 的 Kubernetes 指南](https://wasmcloud.com/docs/deployment/k8s/)，按步骤大约 5 分钟即可完成。***

## **为效率而来，为灵活而留**

这种关注点分离——容器与 Kubernetes 负责基础设施，组件与 wasmCloud 负责应用——意味着 WebAssembly 的运行时操作不再受容器中心的框架与抽象约束；wasmCloud 能扩展 Kubernetes 以提供新的混合计算选项，并拓宽计算的边界。

{{< figure src="/images/posts/cncf/1181-components-vs-containers-fight/03-separation-of-concerns.svg"
    caption="三层分工：Kubernetes 调度并扩缩 wasmCloud host，host 承载组件与 capability，组件在运行时通过 WIT 接口互相链接——越往上越贴近业务，越往下越贴近机器。" >}}

这正是 Wasm 那些范式级超能力发挥作用的地方。把 Wasm 用于应用能省下可观的成本；而采用 wasmCloud，我们还能避免被专有系统锁定，工程师可以沿用既有云原生基础设施，并用上 WebAssembly [组件模型](https://wasmcloud.com/docs/concepts/components)最强、最独特的特性——可组合性与基于标准的互操作性。说到底，容器与组件根本不是对手，而是一支强大、灵活、共同对抗基础设施低效的队伍。

想进一步了解运行 WebAssembly 组件、wasmCloud，以及在 Kubernetes 上跑 Wasm，可以加入 [wasmCloud Slack](https://slack.wasmcloud.com/) 或参加[每周的 wasmCloud 社区会议](https://wasmcloud.com/community/)。期待在那里见到你！

---

## 总结

- **判断标准是抽象层级，不是体积**。容器打包的是「应用 + 一套用户态库」，天然适合可移植、可复现的开发与运行环境；组件只描述应用逻辑与它需要的接口，因此能跨 OS、跨架构复用同一个产物。
- **可组合与可内省是组件的结构性优势**。构建期合并能消掉进程间网络调用，二进制内声明的依赖让平台在调度前就知道能力需求——这两点是容器镜像模型给不了的。
- **容器路线的痛点集中在冷启动与闲置**。为应对尖峰而常备实例，导致 80% 以上支出落在闲置资源上；组件毫秒级启动，把「预留」换成了「按需」。
- **边缘是差距最明显的地方**。Kubernetes 自身就要吃掉边缘节点的大部分资源，几 MB 起步的镜像进一步压缩了可用空间。
- **不要理解成二选一**。基础设施仍归 Kubernetes，应用层交给组件与 wasmCloud，两者通过 host 对接；Adobe、MachineMetrics 与电信项目的落地都是这个形态。
- **组件的边界也要认清**。需要完整用户态、需要跑现成二进制、需要标准开发环境的场景，容器依然是更合适的选择；组件替代的是「应用打包」这件事，而非「进程隔离」。

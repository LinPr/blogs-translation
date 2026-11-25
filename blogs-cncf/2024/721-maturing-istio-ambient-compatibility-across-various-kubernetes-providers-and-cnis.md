# Istio Ambient 走向成熟：兼容各种 Kubernetes 平台与 CNI

> 原文标题：Maturing Istio Ambient: compatibility across various Kubernetes providers and CNIs
> 原文链接：https://www.cncf.io/blog/2024/02/20/maturing-istio-ambient-compatibility-across-various-kubernetes-providers-and-cnis/
> 发布日期：2024-02-20

---

## 核心要点

- Istio 1.21 起默认启用**新的 in-Pod 流量重定向模型**：重定向规则写在应用 Pod 自己的 network namespace 里，而不是节点的 host network namespace，从而与任何主 CNI 都不再冲突。
- 关键技术是 Linux socket API 的跨 netns 能力——ztunnel 虽然跑在 Pod 外面（`istio-system` 命名空间），但可以凭 `istio-cni` 传过来的 netns 文件描述符，**在 Pod 的 netns 内创建监听 socket**（15008/15006/15001）。
- 旧的 ambient alpha 模型必须在 host netns 拦截流量，而主 CNI 也必须在同一处配置路由规则，冲突不可避免：可能打断流量，也可能让 NetworkPolicy 失效。
- 官方测试覆盖 GKE、AKS、EKS 及其所有 CNI 选项，以及 Calico、Cilium 等第三方 CNI 和 OpenShift；对节点而言看起来像 Pod 里有 sidecar，实际 Pod 里**没有**任何 sidecar 进程。
- 「Kubernetes anywhere」的广泛兼容性被列为 ambient 进入 beta 的第 1 号前置条件，本次改动正是为了搬掉这个技术障碍。

## 导读

这篇文章要回答一个很具体的问题：istio ambient 从 alpha 走向 beta，最难的一关是什么？答案是兼容性——ambient 需要把 Pod 的流量透明地重定向到节点上的 ztunnel，而 alpha 版把规则写在 host network namespace 里，那里恰好是各种 CNI 的主战场，于是冲突、Policy 失效、某些 CNI 完全不工作。作者来自 Solo.io，他们把 Gloo Mesh 里的方案上游化进了 Istio 1.21：把 Pod 的 netns 交给 ztunnel，让 ztunnel 在 Pod 的 netns 内建监听端口，效果等价于「有 sidecar」但对 CNI 完全透明。文章前半是动机与取舍，后半是 Linux namespace、CRI/CNI 分工与逐步流程的技术细节。

---

### 一种创新的、工作负载 Pod 与 ztunnel 之间的流量重定向机制

Istio 项目在 2022 年[发布了 ambient mesh —— 它全新的无 sidecar 数据面模式](https://istio.io/latest/blog/2022/introducing-ambient-mesh/)，并在 2023 年初[发布了 alpha 实现](https://istio.io/latest/news/releases/1.18.x/announcing-1.18/#ambient-mesh)。

我们的 alpha 版本聚焦于在有限的配置和环境组合下证明 ambient 数据面模式的价值。然而，那些条件相当受限。ambient 模式依赖在工作负载 Pod 与 [ztunnel](https://istio.io/latest/blog/2023/rust-based-ztunnel/) 之间透明地重定向流量，而我们最初采用的机制与好几类第三方容器网络接口（CNI）实现相冲突。通过 GitHub issue 和 Slack 讨论，我们听到用户希望在 [minikube](https://github.com/istio/istio/issues/46163) 和 [Docker Desktop](https://github.com/istio/istio/issues/47436) 上使用 ambient 模式，希望搭配 [Cilium](https://github.com/istio/istio/issues/44198) 和 [Calico](https://github.com/istio/istio/issues/40973) 这类 CNI 实现，也希望在自带 CNI 实现的服务上使用，例如 [OpenShift](https://github.com/istio/istio/issues/42341) 和 [Amazon EKS](https://github.com/istio/istio/issues/42340)。让 Istio 能在任意环境下的 Kubernetes 上广泛可用，已经成为 ambient mesh 迈向 beta 的第 1 号需求——人们已经习惯于期待 Istio 能在任何 Kubernetes 平台、搭配任何 CNI 实现工作。毕竟，ambient 如果不能「环绕四周」，又怎么称得上 ambient 呢！

在 Solo，我们一直把 ambient 模式集成到 Gloo Mesh 产品中，并针对这个问题想出了一个创新方案。我们在 2023 年底决定把改动[上游化](https://github.com/istio/istio/issues/48212)，帮助 ambient 更快抵达 beta——这样更多用户可以在 Istio 1.21 或更新的版本中运行 ambient，无论他们现有或偏好哪种 CNI 实现，都能在自己的平台上享受无 sidecar mesh 带来的好处。

## 我们是怎么走到这一步的？

### service mesh 与 CNI：事情有点复杂

Istio 是一个 service mesh，按严格定义，所有 service mesh 都**不是** CNI 实现——service mesh 要求每个 Kubernetes 集群中存在一个[符合规范的主 CNI 实现](https://www.cni.dev/docs/spec/#overview-1)，并构建在其之上。

这个主 CNI 实现可以由你的云厂商提供（AKS、GKE 和 EKS 都自带），也可以由 Calico、Cilium 这样的第三方 CNI 实现提供。有些 service mesh 还会捆绑并明确要求自己的主 CNI 实现才能运行。

基本上，在你能够用 mTLS 保护 Pod 流量、在 service mesh 层施加高层认证与授权策略之前，你必须先有一个功能正常的 Kubernetes 集群和一个功能正常的 CNI 实现，确保基础网络通路已经铺好，让报文能从集群里的一个 Pod 到另一个 Pod（以及从一个节点到另一个节点）。

尽管有些 service mesh 也会自带并要求使用自己的主 CNI 实现，而且有时确实可以在同一个集群里并行运行两个主 CNI 实现（比如云厂商自带的一个加一个第三方实现），但实践中这会引入大量兼容性问题、奇怪的行为、被削减的功能集，以及由于各 CNI 实现内部机制差异极大而导致的不兼容。

为了避免这些，Istio 项目选择不自带、也不要求自己的主 CNI 实现，甚至不指定某个「首选」CNI 实现——而是选择支持与尽可能广的 CNI 生态做 CNI chaining，确保与托管服务的最大兼容性、跨厂商支持，以及与更广泛 CNCF 生态的可组合性。

> 💡 **译注**：为什么 Istio 坚持「不自带主 CNI」这么重要？因为一个集群里主 CNI 只能有一个真正负责 Pod IP 分配与路由的角色，两个并行必然互相踩脚。Istio 把自己定位成「扩展者」而非「替代者」，代价是必须适配别人已经占好的位置——这正是本文要解决的技术债的来源，也是它最终选择在 Pod netns 而不是 host netns 下手的原因。

### ambient alpha 中的流量重定向

[istio-cni](https://istio.io/latest/docs/setup/additional-setup/cni/) 组件在 sidecar 数据面模式下是可选组件，常用于帮用户免去部署带 [`NET_ADMIN` 和 `NET_RAW` 能力](https://istio.io/latest/docs/ops/deployment/requirements/)的要求。在 ambient 数据面模式下，`istio-cni` 是必需组件。`istio-cni` 组件**不是**主 CNI 实现，它是一个节点代理，用来扩展集群中已经存在的那个主 CNI 实现。

每当有 Pod 加入 ambient mesh，`istio-cni` 组件就会通过节点级 network namespace，为 Pod 与该 Pod 所在节点上的 [ztunnel](https://istio.io/latest/blog/2023/rust-based-ztunnel/) 之间的所有进出流量配置重定向。sidecar 机制与 ambient alpha 机制的关键差别在于：后者把 Pod 流量重定向到 Pod network namespace **之外**，进入同节点的 ztunnel Pod 的 network namespace——途中必然经过 host network namespace，而实现这一目标的绝大部分重定向规则就写在那里。

当我们在多个真实的 Kubernetes 环境中做更广泛的测试时（这些环境各有自己的默认 CNI），情况变得很清楚：像 alpha 开发期那样在 host network namespace 中捕获并重定向 Pod 流量，无法满足我们的要求。用这种办法在这些多样的环境里以通用方式达成目标，根本不可行。

在 host network namespace 做重定向的根本问题在于：这里恰恰就是集群主 CNI 实现**必须**配置流量路由/网络规则的地方。这必然产生冲突，最关键的两条是：

- 主 CNI 实现的基础 host 级网络配置可能干扰 Istio CNI 扩展所做的 host 级 ambient 网络配置，导致流量中断和其他冲突。
- 如果用户部署了由主 CNI 实施的网络策略，那么当 Istio CNI 扩展部署后，该网络策略可能不再被实施（取决于主 CNI 实现如何实施 NetworkPolicy）。

虽然我们可以针对**某些**主 CNI 实现逐个做定制设计，但无法可持续地走上「通用 CNI 支持」这条路。我们考虑过 eBPF，但意识到任何 eBPF 实现都会有同样的基本问题：目前没有标准化方式可以安全地链式扩展任意的 eBPF 程序，而且用这条路我们很可能仍然难以支持非 eBPF 的 CNI。

下图把两种模型的差别压缩成一句话——「规则写在哪个 network namespace」：

{{< figure src="/images/posts/cncf/721-maturing-istio-ambient-compatibility-across-various-kubernetes-providers-and-cnis/01-compare-models.svg"
    caption="旧模型在 host netns 写规则，与主 CNI 争夺同一块地盘；新模型在 Pod netns 内写规则，主 CNI 完全不感知。" >}}

### 应对挑战

必须有新方案——在节点的 network namespace 里做任何形式的重定向，都会造成无法避免的冲突，除非我们牺牲对兼容性的要求。

在 sidecar 模式下，配置 sidecar 与应用 Pod 之间的流量重定向是件简单的事，因为两者都运行在 Pod 的 network namespace 内。这带来了一个顿悟：为什么不模仿 sidecar，把重定向配置在应用 Pod 自己的 network namespace 里？

这听起来像是「简单」的想法，但怎么可能做到呢？ambient 的一项关键要求是 ztunnel 必须运行在应用 Pod 之外，即位于 `istio-system` 命名空间中。经过一番研究，我们发现：一个运行在某个 network namespace 中的 Linux 进程，可以在**另一个** network namespace 中创建并持有监听 socket。这是 Linux socket API 的一项基础能力。然而，要让这在运维层面真正可用、并覆盖 Pod 生命周期的全部场景，我们必须对 ztunnel 以及 `istio-cni` 节点代理做架构性改造。

在完成原型验证、并充分确认这一新方案在我们能够访问的所有 Kubernetes 平台上确实可行之后，我们对这项工作有了信心，决定把这种新的流量重定向模型上游贡献——一种**in-Pod** 的流量重定向机制，作用于工作负载 Pod 与 ztunnel 节点代理组件之间，从底层设计之初就以「与所有主流云厂商和 CNI 高度兼容」为目标。

核心创新是把 Pod 的 network namespace 交给同节点的 ztunnel，让 ztunnel 能够**在 Pod 的 network namespace 内部**启动它的重定向 socket，同时仍然运行在 Pod 之外。用这个办法，ztunnel 与应用 Pod 之间的流量重定向方式与今天 sidecar 和应用的相处方式非常相似，并且对任何在节点 network namespace 中工作的 Kubernetes 主 CNI 严格不可见。网络策略可以继续由任意 Kubernetes 主 CNI 实施和管理，无论该 CNI 用的是 eBPF 还是 iptables，都不会有任何冲突。

## in-Pod 流量重定向技术详解

首先，我们过一遍 Kubernetes 中报文在 Pod 之间旅行的基础。

### Linux、Kubernetes 与 CNI——什么是 network namespace，它为什么重要？

在 Linux 中，**容器**就是运行在隔离的 Linux namespaces 中的一个或多个 Linux 进程。Linux namespace 本质上是一个内核标志位，控制运行在该 namespace 内的进程能看到什么。举例来说，如果你通过 `ip netns add my-linux-netns` 命令创建一个新的 Linux network namespace，并在其中运行一个进程，那个进程只能看到该 network namespace 内创建的网络规则。它看不到其外创建的任何网络规则——即便这台机器上运行的一切仍然共享同一套 Linux 网络栈。

Linux namespace 在概念上与 Kubernetes namespace 很像——都是逻辑标签，用来组织和隔离不同的活动进程，让你能够规定某个 namespace 内的东西能看到什么、被施加哪些规则——只不过它们工作在一个低得多的层面。

当一个运行在某个 network namespace 内的进程向外创建一个 TCP 报文发往别处时，该报文必须先被本地 network namespace 内的所有本地规则处理，然后离开本地 network namespace，进入另一个 network namespace。

例如，在未安装任何 mesh 的裸 Kubernetes 中，一个 Pod 可能创建一个报文发往另一个 Pod，这个报文可能（取决于网络是如何搭建的）：

- 被源 Pod network namespace 内的规则处理。
- 离开源 Pod 的 network namespace，上浮进入节点的 network namespace，在那里被该 namespace 中的规则处理。
- 从那里最终被重定向进目标 Pod 的 network namespace（并在那里被相应规则处理）。

在 Kubernetes 中，[容器**运行时**接口（CRI）](https://kubernetes.io/docs/concepts/architecture/cri/)负责与 Linux 内核对话、为新 Pod 创建 network namespace，并在其中启动进程。随后 CRI 调用[容器**网络**接口（CNI）](https://github.com/containernetworking/cni)，后者负责在各个 Linux network namespace 中铺设网络规则，让进出新 Pod 的报文能到达它们该去的地方。CNI 用哪种拓扑或机制来完成这件事，对 Kubernetes 和容器运行时来说并不太重要——只要报文能到达该去的地方，Kubernetes 就能工作，大家都很开心。

> 💡 **译注**：这段分工是理解全文的前提，值得记牢：CRI 建 netns，CNI 在 netns 里铺规则。正因为「CNI 的职责边界止于把报文送进/送出 Pod」，Istio 才敢说在 Pod netns 内部动手对 CNI 是「严格不可见」的——它没有越界，只是待在别人不管的地方。

### 我们为什么放弃了之前的模型？

在 Istio ambient mesh 中，每个节点至少有这样两个以 Kubernetes DaemonSet 形式运行的容器：

- 一个高效的 ztunnel，负责 mesh 流量代理职责与 L4 策略实施。
- 一个 `istio-cni` 节点代理，负责把新增和已存在的 Pod 加入 ambient mesh。

在之前的 ambient mesh 实现中，应用 Pod 是这样加入 ambient mesh 的：

- `istio-cni` 节点代理检测到一个已存在或新启动的 Kubernetes Pod，其 namespace 带有 `istio.io/dataplane-mode=ambient` 标签，表示它应当被纳入 ambient mesh。
- `istio-cni` 节点代理随后在 host network namespace 中建立网络重定向规则，使得进出该应用 Pod 的报文会被拦截，并被重定向到该节点的 ztunnel 相应代理[端口](https://github.com/istio/ztunnel/blob/master/ARCHITECTURE.md#ports)（15008、15006 或 15001）。

这意味着，对于一个由 ambient mesh 中 Pod 创建的报文，它会离开源 Pod、进入节点的 host network namespace，然后理想情况下会被拦截并重定向到该节点的 ztunnel（运行在自己的 network namespace 中），由 ztunnel 代理转发到目标 Pod，回程亦然。

作为 ambient mesh alpha 初始实现的占位方案，这个模型还算够用，但如前所述，它有一个根本问题——CNI 实现太多了，而在 Linux 中，你可以用许多本质上不同且互不兼容的方式来配置报文如何从一个 network namespace 到另一个：可以用隧道、overlay 网络、经过 host network namespace 或绕过它；可以经过 Linux 用户空间网络栈，也可以跳过它、直接在内核空间网络栈里来回搬运报文，等等。对每一种可能的做法，大概都能找到某个利用它的 CNI 实现。

这就意味着，用旧的重定向方式，会有大量 CNI 实现根本没法跑 ambient。考虑到它依赖 host network namespace 的报文重定向——任何不让报文经过 host network namespace 的 CNI 都需要另一套重定向实现。而即便是那些确实这么做的 CNI，我们也会遇到 host 级规则冲突这一无法回避、且可能无解的问题。我们在 CNI 之前拦截，还是之后拦截？某些 CNI 会不会因为我们做了其中一种而没做另一种、且它们并不预期这样而出问题？NetworkPolicy 在哪里、什么时候被实施——毕竟 NetworkPolicy 必须在 host network namespace 中实施？我们是否要为每个流行 CNI 写大量特例代码？

### Istio ambient 流量重定向：新模型

在新的 ambient 模型中，应用 Pod 是这样加入 ambient mesh 的：

- `istio-cni` 节点代理检测到一个 Kubernetes Pod（已存在或新启动），其 namespace 带有 `istio.io/dataplane-mode=ambient` 标签，表示它应当被纳入 ambient mesh。
  - 如果是应当加入 ambient mesh 的**新** Pod 启动，CRI 会触发一个 CNI 插件（由 `istio-cni` 代理安装并管理）。该插件用于向节点的 `istio-cni` 代理推送一个新的 Pod 事件，并阻塞 Pod 启动，直到代理成功配置重定向。由于 CNI 插件由 CRI 在 Kubernetes Pod 创建流程中尽可能早的阶段调用，这确保我们能在足够早的时间点建立流量重定向，避免启动期间流量逃逸，且无需依赖 init container 之类的手段。
  - 如果是**已经在运行**的 Pod 被加入 ambient mesh，则会触发一个新的 Pod 事件。`istio-cni` 节点代理的 Kubernetes API watcher 会检测到它，并以同样的方式配置重定向。
- `istio-cni` 节点代理进入该 Pod 的 network namespace，在 Pod network namespace 内部建立网络重定向规则，使得进出该 Pod 的报文会被拦截，并被透明重定向到节点本地 ztunnel 代理实例监听的[众所周知的端口](https://github.com/istio/ztunnel/blob/master/ARCHITECTURE.md#ports)（15008、15006、15001）。
- `istio-cni` 节点代理随后通过 Unix domain socket 通知节点上的 ztunnel：应当在 Pod 的 network namespace 内部建立本地代理监听端口（15008、15006 和 15001），并把一个代表该 Pod network namespace 的低层 Linux [文件描述符](https://en.wikipedia.org/wiki/File_descriptor)交给 ztunnel。
  - 虽然 socket 通常是由实际运行在某个 Linux network namespace 内的进程在该 namespace 中创建的，但完全可以利用 Linux 的低层 socket API，让一个运行在某 network namespace 中的进程在另一个 network namespace 中创建监听 socket——前提是创建时已知目标 network namespace。
- 节点本地 ztunnel 在内部启动一个新的代理实例和一组监听端口，专供这个新加入的 Pod 使用。
- 一旦 in-Pod 重定向规则就位、ztunnel 也建立了监听端口，该 Pod 就被加入 mesh，流量开始像以前一样流经节点本地 ztunnel。

下图是应用 Pod 加入 ambient mesh 的流程：

{{< figure src="/images/posts/cncf/721-maturing-istio-ambient-compatibility-across-various-kubernetes-providers-and-cnis/02-inpod-flow.svg"
    caption="新模型的四步：istio-cni 发现的 Pod → CNI 插件在 Pod netns 内写重定向规则 → 通过 Unix domain socket 把 netns 文件描述符交给 ztunnel → ztunnel 在 Pod netns 内监听 15008/15006/15001。" >}}

一旦 Pod 被成功加入 ambient mesh，进出 mesh 中 Pod 的流量将一如既往地由 Istio 默认用 mTLS 全面加密。

此时流量进出 Pod network namespace 都是加密的——看起来就像 ambient mesh 中的每个 Pod 都有能力实施 mesh 策略并安全加密流量，而 Pod 中运行的用户应用对此毫无感知。

下面这张图说明在新模型下加密流量如何在 ambient mesh 的 Pod 之间流动：

{{< figure src="/images/posts/cncf/721-maturing-istio-ambient-compatibility-across-various-kubernetes-providers-and-cnis/03-encrypted-path.svg"
    caption="Pod A 的 netns 内被重定向进 ztunnel，mTLS 加密后出网，对端节点的 ztunnel 解密并送入 Pod B 的 netns；两个节点之间走的是普通加密报文。" >}}

而且和以前一样，来自 mesh 外部的未加密明文流量仍然可以被处理和施加策略，以覆盖需要这种做法的场景。

### 新的 ambient 流量重定向：它给我们带来了什么

新的 ambient 捕获模型的最终结果是：所有流量捕获与重定向都发生在 Pod 的 network namespace 内部。对节点、对 CNI、对其他一切而言，看起来就像 Pod 里有一个 sidecar 代理，尽管 Pod 里**根本没有 sidecar 代理在运行**。记住，CNI 实现的职责是把报文送进和送出 Pod。按设计和 CNI 规范，它们不关心报文在那之后发生什么。

这种方式自动消除了与大量 CNI 和 NetworkPolicy 实现的冲突，并大幅提升了 Istio ambient mesh 与所有主流托管 Kubernetes 服务、所有主流 CNI 的兼容性。

## 收尾

感谢社区在大量不同 Kubernetes 平台和 CNI 上测试这项改动所付出的巨大努力，也感谢 Istio 维护者们多轮评审，我们很高兴地宣布：实现该特性的 [ztunnel](https://github.com/istio/ztunnel/pull/747) 和 [istio-cni](https://github.com/istio/istio/pull/48253) PR 已合入 Istio 1.21，并在 ambient 下默认启用——因此 Istio 用户可以在 Istio 1.21 或更新版本中，于任意 Kubernetes 平台、搭配任意 CNI 运行 ambient mesh。我们已经用 GKE、AKS 和 EKS 及其提供的所有 CNI 实现做过测试，也用 Calico、Cilium 这类第三方 CNI 以及 OpenShift 这类平台测过，结果都很扎实。

我们非常兴奋，能够用这种创新的、ztunnel 与用户应用 Pod 之间的 in-Pod 流量重定向方式，推动 Istio ambient mesh 向前走到「到处都能跑」。既然 ambient 迈向 beta 的最大技术障碍已经解决，我们迫不及待想与 Istio 社区其余成员一起，尽快把 ambient mesh 推到 beta！想了解更多 ambient mesh 的 beta 进展，欢迎加入 Istio [slack](https://slack.istio.io/) 的 #ambient 和 #ambient-dev 频道，或参加每周三的 [ambient 贡献者会议](https://github.com/istio/community/blob/master/WORKING-GROUPS.md#working-group-meetings)，也可以看看 ambient mesh beta 的[项目看板](https://github.com/orgs/istio/projects/9/views/3?filterQuery=beta)帮我们修点东西！

## 总结

- **冲突的根因是「地址重叠」，不是「技术不够好」**：host network namespace 是主 CNI 的必争之地，Istio 只要在那里写规则，就等于在别人的地基上盖房。换到 Pod netns 之后，两者物理上不再相交。
- **跨 netns 建 socket 是这套方案的技术支点**：Linux socket API 允许一个进程在另一个已知 netns 中创建监听 socket。这条冷门能力让「ztunnel 跑在 Pod 外、却在 Pod 内监听」成为可能，也是必须改造 ztunnel 与 `istio-cni` 架构的原因。
- **阻塞式 CNI 插件解决了启动期流量逃逸**：CRI 调用 CNI 插件的时点足够早，`istio-cni` 可以在这时阻塞 Pod 启动直到重定向就绪，不需要 init container，也不存在「先通后断」的窗口。
- **版本与默认值是关键事实**：Istio 1.21 起默认启用，端口固定为 15008（HBONE/mTLS）、15006（入向）、15001（出向）。
- **能力边界没有变**：Pod 内依然没有 sidecar 进程，但对外表现等价于有 sidecar——mTLS、L4 策略、明文入向策略都在；区别只是实现位置。
- 一句话：这次改动不是加功能，而是把「兼容性」这条 beta 准入门槛真正搬掉了——代价是 ztunnel 内部要为每个 Pod 维护一套独立的代理实例与端口。

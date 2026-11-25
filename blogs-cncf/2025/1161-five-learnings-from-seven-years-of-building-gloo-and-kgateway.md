# 做 Gloo 与 kgateway 七年得到的五条经验

> 原文标题：Five Learnings From Seven Years of Building Gloo and kgateway
> 原文链接：https://www.cncf.io/blog/2025/03/20/five-learnings-from-seven-years-of-building-gloo-and-kgateway/
> 发布日期：2025-03-20
> 原文作者：Lin Sun、Yuval Kohavi

---

## 核心要点

- 最大的遗憾是没更早把 Gloo 捐给 CNCF：项目 2018 年启动、2019 年初 GA，却等到 KubeCon NA 2024 才以 `kgateway` 之名捐出，作者认为若早捐可以更早聚拢贡献者、更快走到 graduated。
- 不要试图一次支持所有可能的用例：早期给用户大量 API 覆盖各种场景，结果是用户被配置淹没，反而不可用；kgateway 改为只做 Gateway API 定义的核心用例，再在其上提供自定义扩展。
- Gloo 把内部中间表示 `Proxy` 暴露成了用户 API，这是关键错误——`Proxy` 大到超过 etcd 单对象上限，序列化/反序列化成为性能瓶颈，还被迫永久兼容，例如加 listener 至今有 4–5 种写法。
- 快照式翻译模型（upstream、route、listener 作为一个大列表整体重算）在规模下不可行：任何微小改动都触发全量重算，`kgateway` 因此把 Proxy、Service/Backend、Pod 三条翻译拆开。
- 放弃「用户自带 EnvoyFilter」，改用「进程内插件」：vendor 把上游项目当库编译自定义插件，插件不产出最终 xDS；前期投入更多，但消除了升级期的运行时故障。
- 引入 Istio 的 `krt` 后，依赖追踪不再手写：变更只重算受影响对象，例如 Pod 端点变化不再触发 Proxy 翻译。

## 导读

这是一个网关项目的七年复盘，作者是 Gloo 的两位核心维护者。它难得地没有停在「我们做对了什么」，而是逐条讲清几个具体的设计错误：把内部资源暴露成用户 API、用快照做全量重算、让用户直接写 EnvoyFilter、用通用 label selector 走热路径。这些错误每一个都有明确的技术后果（etcd 对象超限、O(N²) 的标签计算、升级时的配置失配），而 kgateway 的重写正是针对这些后果逐项拆解。读者如果是做控制面或 Operator 的，这篇几乎是现成的事后分析报告。

---

Gloo 开源项目始于 2018 年，2019 年初达到 GA。此后我们把 Gloo 的采用规模做到了数百家付费客户以及大量开源用户。我们确实相信，Gloo Gateway 是市场上最成熟、部署最广的基于 Envoy 的网关。正是这一信念，促使我们在 KubeCon NA 2024 上[把 Gloo Gateway 捐给 CNCF](https://www.youtube.com/watch?v=psZi_T1np4U)，命名为 `kgateway`，进一步丰富了云原生 API 网关生态。本文分享我们过去七年构建 [Gloo](https://github.com/solo-io/gloo)/[kgateway](https://github.com/kgateway-dev/kgateway) 的五条关键经验。

### 没有更早捐给 CNCF

几年前我们就主张把 Gloo 捐给 CNCF，毕竟它已经是开源的、也是领先的 Kubernetes 原生网关。理由很简单：为什么不把它放进 CNCF 这样一个厂商中立基金会里？

然而，由于优先级变化，以及要把一套被广泛采用的代码库重组为厂商中立形态的复杂度，我们一直推迟这个决定，直到 KubeCon NA 2024。事后看，如果当初更早把 Gloo 捐给 CNCF，我们本可以获得更大的势能、吸引更多贡献者，并加快项目走向 CNCF graduated 的进程。

### 试图支持所有可能的用例

最初，我们试图覆盖一切能想到的用例，去预判未来的需求。我们没有等用户反馈，而是为各种场景提供了大量 API。很快我们就学到：大多数用户并不想理解或管理过多的配置，配置太多对他们是一种淹没而不是帮助。而且，太多配置选项往往制造困惑、损害可用性。

这是开源项目的共性经验。正如 Tim Hockin 那句著名的话：*「让 Kubernetes 保持未完成状态。」* 在 Gloo 与 kgateway 中实现 Kubernetes Gateway API 支持时，我们采纳了这一理念。我们聚焦于标准 Gateway API 定义的核心用例，同时在其上提供自定义扩展，在标准化与灵活性之间取得平衡。

#### 把内部 Proxy 自定义资源暴露给用户

设计 Gloo 时，我们把它组织为两类 Pod：Gloo 与 Gateway。Gloo Pod 充当控制面，Gateway Pod 则作为被编程的 Envoy 代理运行，依据用户通过 Gloo 自定义资源表达的声明式意图工作。为了支持多种 API，我们引入了一个中间层的 Proxy 自定义资源（CR），负责把用户各种声明式意图翻译成 Envoy 的 xDS 表示，从而对 Gateway Pod 进行编程。


对小中型用户来说这运行良好，但在更大规模上就带来了挑战。Proxy 资源变得过大，超出了 etcd 的承受范围，导致序列化与反序列化出现性能问题。我们最关键的失误是：把 Proxy 资源做成了面向用户的 API，而不是严格保持为内部资源。这迫使我们无限期维护向后兼容，复杂度随时间不断累积。举例来说，如今给 Proxy 资源加 listener 有 4–5 种写法。为了避免在 kgateway 中重犯这个问题，我们决定把 Proxy 资源保持为内部资源。

### 重新思考控制面的可扩展性

2018 年启动 Gloo 时，Kubernetes 还没有赢下容器编排之战，所以我们构建了一个抽象层来支持 Nomad、Consul 以及基于文件的配置等多种环境。这看起来很灵活，实际却引入了低效。我们的翻译模型采用快照式结构，upstream、route 与 listener 作为一整个大列表被处理。这简化了翻译逻辑，却严重损害了性能——任何微小改动都需要重算整个快照。

此外，所有专有字段都被打包进同一个快照。这在 Gloo 这样的项目里行得通，但对一个厂商中立的 CNCF 项目并不合适。这迫使我们重新思考可扩展性。

#### Envoy Filter

Envoy 的架构通过自定义 filter 具备很强的可扩展性，而我们把 Envoy filter 直接暴露成了面向用户的 API。然而，允许用户自带 Envoy filter 意味着升级期间可能引入破坏性变更。此外，Gloo 控制面与数据面之间大量资源的序列化与反序列化也造成了性能瓶颈。在规模上，非常大的 Envoy filter 会超出 etcd 限制，迫使我们拆分 filter 来缓解 etcd 相关问题。我们学到的教训是：重计算应当只做一次，而不是反复做。基于这些经验，我们决定在 kgateway 中不提供用户可配置的 Envoy filter。

在 kgateway 中，我们所有面向用户的扩展都基于 Kubernetes CRD 设计。我们的扩展模型是「进程内」的：厂商可以把上游 kgateway 项目当作库使用，构建自定义插件来扩展它。插件系统调用 kgateway 库中的函数，但它并不充当最终的 xDS 表示。这种做法的前期投入对厂商要求更高，但它消除了运行时故障，保证了稳定性与性能。

#### 一个大 CRD 还是许多小 CRD？

另一个挑战是在许多小 CRD 与一个大 CRD 之间做选择。这看起来像是个 UX 问题，但影响不止于此。更新一个资源时，如果它涉及较新的 *EnvoyFilter*，要在 Kubernetes 中原子地应用这些变更就很困难。

举例来说，考虑 Kubernetes 集群里的一个 *VirtualService* 对象，以及一个修改它的 *EnvoyFilter*。如果 *VirtualService* 与 *EnvoyFilter* 同时更新，就可能出现新的 *EnvoyFilter* 作用于已更新的 *VirtualService* 的情况。如果这导致错误，Kubernetes 的校验 webhook 会拒绝 *VirtualService* 的更新，却仍然接受 *EnvoyFilter*。这种不一致会让系统停留在损坏状态，应用了错误的路由策略。

我们学到的教训是：任何需要事务性一致性的东西，都必须放在同一个 CRD 里。在 kgateway 中，我们提供的 CRD 允许用户通过 `extensionRef` 把路由扩展到自定义资源。由于这些 CRD 由我们自己掌控，我们可以维护兼容性并有效解决问题。

> 💡 **译注**：这一节讲的是 Kubernetes 的「部分成功」语义。API server 对每个对象单独做准入校验、单独持久化，一次 `kubectl apply` 里包含多个对象时并不构成事务：对象 A 被拒、对象 B 被接受是完全正常的结局。因此只要「路由」和「修改路由的 filter」是两个对象，就一定存在只生效一半的时间窗口。把强耦合的配置塞进同一个 CRD，是唯一能在 API 层面获得原子性的办法。

#### Label 选择器

Label 选择还带来了另一个规模化挑战：我们无法给它们建索引。你可能会问，为什么这在 Kubernetes 里不是问题？Kubernetes 是零星地计算 label 选择的，而 Gloo 会同时解析所有 label 选择，导致 O(N²) 的伸缩问题。在最新的 Gloo 中，我们避免了在路由委派这类热路径上使用通用 label selector，而是预定义基于 label 的路由委派，从而让 label 选择的计算可以被索引、得到优化。

### 复用 Istio 的控制面

四年前，我们探索过用 Istio 的控制面来管理 Gloo 的网关代理。考虑到 Istio 已被 eBay、Airbnb 这类大型企业采用，我们预期它能有效处理大规模环境。把 mesh 与 gateway 的控制面统一起来，看起来是一种自然的简化。

然而，Istio 缺少我们需要的特性，导致我们实现了大量 Envoy filter——这个决定很快就暴露出了问题。为了避免用户遇到升级问题，我们不得不在代码库里加入复杂的绕行方案。此外，我们还要应对最终一致性和巨大的 Envoy filter 体积。

为 Istio 开发特性需要深入理解其内部表示，这使得定制变得困难。与其硬把 Istio 掰成我们需要的样子，我们转而把 [Ambient 模式下的 Istio](http://ambientmesh.io/) 设计成 waypoint 可插拔，让用户可以选择 Gloo/kgateway 这样的其他 waypoint 代理。

> 💡 **译注**：Ambient 模式是 Istio 的一种无 sidecar 数据面形态，L4 由节点级的 ztunnel 处理，需要 L7 策略时才为工作负载单独拉起 waypoint 代理。waypoint 可插拔意味着这一层不必是 Istio 自己的实现——这正是 Gloo/kgateway 切入的位置：mesh 继续用 Istio 的控制面，L7 处理交给另一个网关实现。

我们最初用 Kubernetes 的 [controller-runtime](https://github.com/kubernetes-sigs/controller-runtime) 做依赖追踪，后来发现了 [krt](https://github.com/istio/istio/blob/master/pkg/kube/krt/README.md)，它提供了一个构建*声明式*控制器的框架。krt 恰好解决了我们面对的问题，免去了手写依赖追踪、索引与 reconcile 逻辑的需要。

在 kgateway 中实现 Kubernetes Gateway API 时，我们要处理大量通过 *targetRefs* 与 *extensionRefs* 相互作用的对象。用 controller-runtime 手工管理这些引用相当笨重——它提供了能力，但需要你手工接线依赖。这意味着要手工创建索引、入队事件、触发 reconcile。依赖一多，我们就会频繁遇到与依赖追踪和解析相关的问题。krt 通过自动处理依赖追踪解决了这些问题：任何变化发生时，只有相关对象会被重新翻译，而不是把所有东西重算一遍。

下图是 kgateway 控制面的分层结构，可以看到「内部 Proxy 不对外」与「三条翻译分离」分别落在哪一层：

{{< figure src="/images/posts/cncf/1161-five-learnings-from-seven-years-of-building-gloo-and-kgateway/01-control-plane.svg"
    caption="用户 API 层只暴露 Gateway API 与自家 CRD；krt 负责依赖图与索引；Proxy、Service/Backend、Pod 三条翻译彼此独立；Proxy 只作为内部中间表示，最终由 xDS 编程 Envoy。" >}}

此前，Gloo 的快照式模型在一个翻译周期里处理路由、upstream 与其他资源，意味着任何微小改动都会触发全量重算。krt 通过分离 Proxy、Service/Backend 与 Pod 的翻译来改善可伸缩性，确保变化发生时只重新处理相关组件。举例来说，当一个 Pod 端点变化时，它不再触发 Proxy 的翻译。认识到这些收益后，我们把 kgateway 构建为完全基于 krt，利用其高效的依赖追踪与 reconcile 能力。

下图对比两种扩展模型的代价：

{{< figure src="/images/posts/cncf/1161-five-learnings-from-seven-years-of-building-gloo-and-kgateway/02-extensibility.svg"
    caption="左边是把 EnvoyFilter 直接暴露给用户：灵活，但升级失配、对象超限、反复序列化都要自己扛；右边是进程内插件：前期投入大，换来运行期不会因配置失配而失败。" >}}

### 加入 kgateway 社区

如果这些经验里有哪条让你有共鸣，欢迎加入我们的 [kgateway Slack 频道](https://kgateway.dev/slack/)，并在 [LinkedIn](https://www.linkedin.com/company/kgateway/) 上关注我们。我们还为社区准备了一些免费的技术内容，帮助大家更深入了解 kgateway，包括[免费的动手实验](https://kgateway.dev/resources/labs/)、[视频](https://kgateway.dev/resources/videos/)与[博客](https://kgateway.dev/blog/)。如果你愿意帮助 kgateway 成长，也可以来 [GitHub](https://github.com/kgateway-dev/kgateway) 加入我们。如果你希望进一步讨论这个项目，也可以在 4 月 1–4 日伦敦的 [KubeCon + CloudNativeCon Europe](https://www.solo.io/events/solo-io-at-kubecon-cloudnativecon-europe-2025) 期间到 Solo.io 展位找到团队。我们很乐意听听你的想法，一起协作构建易用且可扩展的云原生项目！

---

## 总结

- **「早捐」是一条关于动能的经验，不是道德判断。** 作者的论证是具体的：开源身份已经有了，缺的是中立基金会带来的贡献者入口；晚捐的两年里，把一套广泛部署的代码库重组成厂商中立形态的成本还在持续上升。
- **内部资源一旦成为用户 API，就再也收不回来。** `Proxy` 的教训有两层：技术上它膨胀到超过 etcd 上限、拖垮序列化性能；工程上它把向后兼容变成永久负债（加 listener 有 4–5 种写法）。kgateway 的对策是把它彻底转为内部。
- **快照式翻译的瓶颈是「重算粒度」。** 全量快照的问题不在于一次算得慢，而在于任何小改动都触发全量重算；拆成 Proxy / Service-Backend / Pod 三条独立翻译后，Pod 端点变化不再波及 Proxy。
- **扩展性的选择本质是「把风险放在谁身上」。** 暴露 EnvoyFilter 把升级风险转给用户；进程内插件把成本前置到 vendor 的编译期，换取运行期不因配置失配而失败。
- **需要事务一致性的配置必须在同一个 CRD 里。** 因为 Kubernetes 对每个对象独立校验、独立持久化，跨对象的更新永远存在「一半生效」的窗口，结果是 webhook 拒绝了一个对象却放过了另一个。
- **热路径上的通用能力要换成可索引的专用形式。** 通用 label selector 无法索引，且 Gloo 是同时解析全部选择，复杂度直接到 O(N²)；预定义基于 label 的路由委派才能建索引。

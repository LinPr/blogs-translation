# 聚焦 WG Device Management

> 原文标题：Spotlight on WG Device Management
> 原文链接：https://kubernetes.io/blog/2026/06/24/wg-device-management-spotlight-2026/
> 发布日期：2026-06-24
> 原文作者：Natalie Fisher

---

## 核心要点

- 旧 Device Plugin API 把设备当成不透明的整数，只能请求「2 个 GPU」，无法表达显存、互联拓扑、共享或分区方式。
- Dynamic Resource Allocation（DRA）已在 Kubernetes v1.34 升为 GA，把设备管理拆成 Modeling / Requesting / Scheduling / Actuation 四个阶段。
- WG 是跨 SIG 协调层，横跨 sig-node、sig-scheduling、sig-autoscaling、sig-network、sig-architecture 五个干系 SIG，自身不拥有代码，产出以 KEP 和实现落在各 SIG。
- 共享有两种模型：用户显式让多个容器指向同一个 ResourceClaim，以及「可消耗容量」（consumable capacity）式的平台中介共享，例如从 40Gbps 的网卡里切 2Gbps 给某个 claim。
- 1.36 的 KEP 状态里，Structured Parameters、Namespace Controlled Admin Access、Prioritized Alternatives 已 Stable，Device Taints、Partitionable Devices、Consumable Capacity 处于 Beta，另有 6 个 Alpha。
- 最大张力在灵活性与调度复杂度：DRA 给调度器更多选项，但调度本身就是 NP-hard，选项越多越难找到「最优解」。

## 导读

GPU、TPU、FPGA 这类硬件塞不进 Kubernetes 传统「CPU 份额 + 内存」的资源模型，而 AI/ML 负载又要求显存、NVLink 拓扑、MIG 分区这些维度可被声明。这篇访谈里，WG Device Management 的三位联合主席 Kevin Klues、Patrick Ohly、John Belamaric 复盘了 DRA 从 2019/2020 年起草 KEP、到 v1.34 升 GA 的全过程：为什么第一版设计（classic DRA）推不动自动扩缩、为什么必须换成 structured parameters、以及为什么这个工作组要按跨 SIG 的方式组织。中段给出 1.36 的 KEP 状态表和两种设备共享模型的区别；末段坦率地讨论了 NP-hard 的调度最优性、gang scheduling、以及 NVIDIA DRA driver 捐给社区之后的变化。想判断 DRA 现在能做什么、还不能做什么，这篇是目前最直接的一手材料。

---

AI、边缘和电信工作负载在 Kubernetes 上的流行，给硬件管理带来了新需求。我们现在需要的不只是 CPU 时间和内存分配，还需要更细的硬件规格描述。这包括 GPU、TPU、网络接口和其他硬件——有时是在 Pod 启动之后才分配，偶尔还要通过分时共享。

高效管理这些专用硬件，正是 **[设备管理工作组](https://www.kubernetes.dev/community/community-groups/wg/device-management/)**（Device Management Working Group）的使命。它的旗舰项目 **[Dynamic Resource Allocation（DRA）](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/)** 最近升为 GA，标志着项目在规模化处理硬件密集型负载的方式上发生了根本转变。

在这次聚焦中，我们与工作组主席 **[Kevin Klues](https://github.com/klueska)**、**[Patrick Ohly](https://github.com/pohly)** 和 **[John Belamaric](https://github.com/johnbelamaric)** 坐下来聊了聊旧设备模型的局限、调度面临的 *NP-hard* 挑战，以及他们如何为 Kubernetes 构建一个更可编程、更感知硬件的未来。

## 认识设备管理

**Natalie Fisher：能否介绍一下你自己、你的角色，以及你是怎么参与到设备管理工作组的？**

**Kevin Klues：**我叫 Kevin Klues，是 NVIDIA 的 Distinguished Engineer。自这个工作组在 KubeCon EU 2024 成立以来，我一直是联合主席。我也从 DRA（工作组的首要交付物）在 2019 / 2020 年起步时就参与其中。我从 2019 年起还是 kubelet 的 maintainer，专注它的 device manager、CPU manager 和 topology manager 这几个子组件。正是我们在用这些组件支撑依赖外部加速器（比如 GPU）的负载时遇到的问题，促使我们一开始就去做 DRA。

**Patrick Ohly：**我是 Intel 的 Principal Engineer。在 Kubernetes 里，我是 [SIG Testing](https://www.kubernetes.dev/community/community-groups/sigs/testing/) 和 [SIG Instrumentation](https://www.kubernetes.dev/community/community-groups/sigs/instrumentation/) 的 Tech Lead，也是设备管理 WG 的联合主席。我曾是结构化日志 WG 的联合主席，也是 Steering Committee 成员。我早期对 Kubernetes 的一些贡献包括[临时 CSI 卷](https://kubernetes.io/docs/concepts/storage/ephemeral-volumes/)和存储容量追踪，所以我在 API 设计、实现和调度上有些经验。我们知道为加速器引入一套重大的新 API 会很难。有点不知天高地厚地，我在 2020 年接下了这个挑战，写了最初的 DRA KEP（现在叫「classic DRA」）并实现了其中大部分，然后推倒重来，为今天的「structured parameters DRA」写了第二份 KEP。最初说服 maintainer 相信这项工作是必要的是件很吃力的事。直到 2023 年前后，对 DRA 的兴趣才起来，进而促成了这个工作组的成立。

**John Belamaric：**我是 Google 的 Senior Staff SWE，也是设备管理 WG 的第三位联合主席，同样从它成立起就参与。我从 2019 年起还是 [SIG Architecture](https://www.kubernetes.dev/community/community-groups/sigs/architecture/) 的联合主席。正如 Patrick 提到的，2023 年底对 DRA 的兴趣真正起来了。最初的实现让自动扩缩变得非常困难，所以社区对把它推进到 beta 有些顾虑。我参与进来是试着帮忙解决这些顾虑，接下来的几个月里，我们三个加上 Tim Hockin 一起努力，围绕新设计建立共识。为了促成这种协作，我们在 2024 年巴黎 KubeCon 讨论之后成立了这个工作组。

## 问题与解法

这个工作组源自一次对「Kubernetes 如何与专用硬件交互」的根本性重新思考。这场演进的核心是 **Dynamic Resource Allocation（DRA）**。DRA 不再把设备当作简单的整数，而是提供一套结构化框架，把设备管理拆成四个不同的阶段：

下图示意这四个阶段的顺序与各自的归属方：

![DRA 的四个阶段：厂商用 ResourceSlice 建模、用户用 ResourceClaim 提需求、调度器做匹配、节点侧完成设备握手。](/images/posts/kubernetes/741-wg-device-management-spotlight-2026/01-dra-stages.svg)

- **Modeling（建模）**：厂商用 **ResourceSlice API** 声明其硬件的细粒度能力与容量。
- **Requesting（请求）**：用户通过 **`ResourceClaim` API** 定义自己具体的硬件需求——比如 GPU 显存或互联要求。
- **Scheduling（调度）**：Kubernetes 调度器用这些 API 把工作负载需求与可用硬件做智能匹配。
- **Actuation（执行）**：一旦匹配成功，系统负责那套「握手」，把设备准备好、保护好，交给 Pod 使用。

**NF：对可能不熟悉的读者，设备管理工作组是什么？它在解决什么问题？**

**KK：**设备管理工作组的章程，是在 Kubernetes 的各种工作负载之间，实现加速器和其他专用硬件的简单、高效的配置、共享与分配。想想 GPU、TPU、FPGA，以及类似那些无法整齐嵌入 Kubernetes 传统资源模型的设备。

我们要解决的问题是：旧的 Device Plugin API（它一直是 Kubernetes 暴露硬件加速器的主要机制）存在根本性局限。它把设备当作不透明的整数：你可以请求「2 个 GPU」，但说不出你到底需要哪几个 GPU、它们之间该怎么连接、能否共享、该怎么分区。这对简单场景没问题，但现代 AI/ML 工作负载一点也不简单。它们跨多个节点、要求特定的互联拓扑，并且越来越需要动态地共享或分区硬件。

下图对比两种设备模型的表达能力：

![旧 Device Plugin API 只能把设备当不透明的整数请求；DRA 让设备可被结构化描述，从而表达显存、互联拓扑、分区与共享语义。](/images/posts/kubernetes/741-wg-device-management-spotlight-2026/02-plugin-vs-dra.svg)

工作组的主要交付物是 Dynamic Resource Allocation（DRA），一套用灵活的声明式 API 取代僵化 device plugin 模型的新框架。有了 DRA，工作负载可以描述自己的硬件需求（例如 GPU 类型、显存容量、互联拓扑、期望的分区方式），驱动则可以公布细粒度的设备属性供调度器使用。DRA 在 Kubernetes 1.34 [升为](https://kubernetes.io/blog/2025/09/01/kubernetes-v1-34-dra-updates/) GA，围绕它的生态（驱动、工具、新的 API 扩展）正在快速成长。

**PO：**正如 Kevin 所说，工作组是围绕已有的 DRA 开发工作成立的。最初的工作只有少数几个人积极参与，或许也只有在这种配置下才能做成。但由于它触及 Kubernetes 的许多不同领域，我们还需要一个地方来讨论这些，并把更广泛的 Kubernetes maintainer、设备厂商，以及在较小程度上还有终端用户，都拉进来。工作组提供了这个地方，它有定期的线上会议（一个时段面向美洲/EMEA，一个面向 EMEA/亚洲），以及 KubeCon 上的会议。

**JB：**DRA 是 WG 解决的第一批问题。它聚焦于设备的选择、分配与配置。我们把这个拆成四部分：厂商如何建模设备并公布能力、用户如何请求、我们如何在已公布的能力之上调度这个请求、以及我们如何落实这个结果（也就是怎么让设备就绪并对 Pod 可用）。

我们这套做法中的一个根本认识，是硬件有着惊人的多样性，而硬件行业变化极快。我们清楚，如果每出现一种硬件就要改 Kubernetes API，我们跟不上的。于是我们采用了一种通用的做法：只处理那些对 Kubernetes 重要的硬件方面。到目前为止，我们聚焦在设备的调度与配置两方面。我们构建了设备建模 API（ResourceSlice API），厂商用它描述自己设备的调度特性；同时允许用户向这些设备透传任意配置。这样，Kubernetes 就能被「编程」去理解设备的这些方面，而不需要被修改。

但就现状而言，DRA 非常聚焦于调度。设备管理还有一些其他方面也在这个 WG 的范围内。特别是我们正在研究设备故障的检测与缓解，以及能否在 Kubernetes 里构建一些更好的支持来帮忙。

另外，正如 Kevin 暗示的，设备常常是成组分配与使用的，而非单个。要为一组选出合适的设备，取决于它们如何互联；例如 NVIDIA GPU 在 NVLink 域里可能是 any-to-any 的 fabric 结构，而 TPU 可能是 3D torus 互联。这会影响设备的「选择、分配与配置」，我们还有很多工作要做才能覆盖这些用例。

> 💡 **译注**：为什么「设备成组」是 DRA 最难的遗留问题？单设备分配本质上是「从可用池里挑一个满足条件的」，而成组分配是「从池里挑一个子集，使子集内部的拓扑关系满足要求」——比如 8 张 GPU 必须位于同一个 NVLink 域内，或者 4 个 TPU 必须构成一个完整的 3D torus 切片。前者是选择问题，后者是带约束的组合优化问题，而且这个约束每个厂商、每代硬件都不一样。这正是 DRA 用 ResourceSlice 让厂商自己描述拓扑、而不把拓扑硬编码进 Kubernetes 的原因：核心不需要理解 NVLink 或 torus，只需要理解「约束」这一抽象。

## 一项跨 SIG 的工作

因为设备管理触及调度、节点操作、自动扩缩、网络和 API 设计，这项工作天然横跨 Kubernetes 项目里的多个 SIG。

**NF：这些 SIG 之间的协作在实践中是如何运作的？为什么它是必要的？**

**KK：**设备管理几乎触及 Kubernetes 技术栈的每一层，这也是工作组从章程上就被定义为跨 SIG 工作的原因。我们有五个干系 SIG：sig-node、sig-scheduling、sig-autoscaling、sig-network 和 sig-architecture。

在实践中，工作组充当协调层。我们不直接拥有代码；相反，我们的交付物是 KEP，以及落在各对应 SIG 里的实现。我们提供的是一个统一的论坛，让构建调度器、kubelet、autoscaler 和网络面的人可以一起设计，而不是各自为战。

为什么这必要？举个简单的例子：用户请求一组需要通过 NVLink 通信的 GPU。这个要求涉及调度器（把 Pod 放到正确的节点上）、kubelet（配置设备并把它们暴露给容器），还可能涉及自动扩缩（在没有合适节点时供应正确的节点类型）。

如果这三个群体各自独立设计，你最终会得到不一致的抽象、重复的逻辑，以及在投产之后才暴露的集成 bug。工作组确保单一、连贯的 API 与数据模型贯穿所有这些组件。

跨 SIG 模式也意味着设计决策会从多个角度被审视。来自 sig-scheduling 的人会抓到 sig-node 贡献者可能忽略的调度复杂度问题，反之亦然。这会让单个决策稍慢一点，但产出要稳健得多。

## 当前关注的方向

随着 DRA 正式可用，工作组的关注点已经扩展，去支持更高级的调度模型、共享语义、运行期可见性，以及日益复杂的硬件拓扑。

**NF：工作组目前专注于哪些关键举措或交付物？**

**KK：**我们在 [Kubernetes Project Board](https://github.com/orgs/kubernetes/projects/95) 上维护一个项目看板，实时跟踪各项举措及其进展。

**PO：**核心 DRA 的范围与特性集被有意限制，以便在合理的时间内晋升 GA。额外的 KEP 按各自的节奏补充更多特性。它们大致分为三类：

1. 扩展 DRA 的表达能力，以支持更复杂的设备与调度场景。
2. 支持*第二天*（day two）的运维，比如健康监控。
3. 改善多节点支持，主要通过与 workload-aware scheduling（工作负载感知调度）集成。

除了项目看板，我们还维护一张表，汇总当前所有在推进中的 [KEP](https://www.kubernetes.dev/resources/keps/)。这是 1.36 的状态；1.37 很可能还会增加更多：

| KEP | 说明 | 1.32 | 1.33 | 1.34 | 1.35 | 1.36 |
| --- | --- | --- | --- | --- | --- | --- |
| [4381](https://www.kubernetes.dev/resources/keps/4381) | DRA: Structured Parameters | Beta | Beta | Stable |  |  |
| [5004](https://www.kubernetes.dev/resources/keps/5004) | DRA: Extended Resource Requests via DRA |  |  | Alpha | Alpha | Beta |
| [4817](https://www.kubernetes.dev/resources/keps/4817) | DRA: Resource Claim Status | Alpha | Beta | Beta | Beta | Beta |
| [5018](https://www.kubernetes.dev/resources/keps/5018) | DRA: Namespace Controlled Admin Access |  | Alpha | Beta | Beta | Stable |
| [5055](https://www.kubernetes.dev/resources/keps/5055) | DRA: Device Taints and Tolerations |  | Alpha | Alpha | Alpha | Beta |
| [4816](https://www.kubernetes.dev/resources/keps/4816) | DRA: Prioritized Alternatives in Device Requests |  | Alpha | Beta | Beta | Stable |
| [5075](https://www.kubernetes.dev/resources/keps/5075) | DRA: Consumable Capacity |  |  | Alpha | Alpha | Beta |
| [4815](https://www.kubernetes.dev/resources/keps/4815) | DRA: Partitionable Devices |  | Alpha | Alpha | Alpha | Beta |
| [5304](https://www.kubernetes.dev/resources/keps/5304) | DRA: Attributes Downward API |  |  |  |  | Alpha |
| [5729](https://www.kubernetes.dev/resources/keps/5729) | DRA: ResourceClaim Support for Workloads |  |  |  |  | Alpha |
| [4680](https://www.kubernetes.dev/resources/keps/4680) | Resource Health Status in Pod Status | Alpha | Alpha | Alpha | Alpha | Beta |
| [5517](https://www.kubernetes.dev/resources/keps/5517) | DRA: Native Resource Requests |  |  |  |  | Alpha |
| [5677](https://www.kubernetes.dev/resources/keps/5677) | DRA: Resource Availability Visibility |  |  |  |  | Alpha |
| [5007](https://www.kubernetes.dev/resources/keps/5007) | DRA: Device Binding Conditions |  |  | Alpha | Alpha | Beta |
| [5491](https://www.kubernetes.dev/resources/keps/5491) | DRA: List Types for Attributes |  |  |  |  | Alpha |

**NF：核心挑战之一是设备的高效利用与共享。这个方向上有哪些进展？**

**JB：**好问题。一种理解方式是看我们在两个主要 API 里做了什么：ResourceClaim 和 ResourceSlice。

ResourceClaim API 是用户请求设备的方式。我们已经构建了一些特性，让用户的请求更灵活。例如，他们不必指定某个具体的 GPU 型号，而是可以请求一块显存至少达到某个容量的 GPU。或者他们可以给出一组备选：「我想要一块 A100（80GB），但如果你没有，我就拿两块 A100（40GB）」。这给调度器留出了一些选择来满足请求，从而提升硬件的可获得性与利用率——否则那些硬件可能不会被选中。

ResourceClaim API 允许用户显式共享设备。你可以让多个容器（同一 Pod 内或不同 Pod）指向同一个 ResourceClaim；这样该 claim 分配到的设备就能在所有这些容器里使用，*前提是设备支持*。

ResourceSlice API 是厂商建模并公布其设备的方式。我们在这里实现对其他共享模型的支持。例如，我们有一种方式来表示「重叠分区」，让调度器能动态选择一个 MIG 分区，并自动让与之重叠的其他 MIG 分区变为不可用。这与「给我任何一块显存 20GB 以上的 GPU」这样的请求配合得很好——调度器可以用一个 MIG 分区或者一整块真 GPU 来满足它。

有些特性需要两边都改。我们还有另一种共享方式，叫「可消耗容量」（consumable capacity）。在上面描述的显式共享中，用户需要把容器指向同一个 ResourceClaim：一个 ResourceClaim 被多个容器和 Pod 共享。而在可消耗容量下，设备共享更像 Pod 共享 Node 的方式。用户创建一个 ResourceClaim，请求一定量的资源，例如「我需要一块 2Gbps 带宽的网卡」。调度器知道有一块 40Gbps 带宽的网卡可用，于是从这 40Gbps 中划出 2Gbps 分给那个 ResourceClaim。在这种情况下，每个 Pod 有自己的 ResourceClaim，但底层设备在这些 claim 之间共享。至于如何为这种共享把设备配置好，则由节点上的 DRA 驱动负责（在网卡的例子里，通常是通过创建子接口）。我们称之为「平台中介的共享」（platform-mediated sharing），以区别于显式的「用户中介的共享」（user-mediated sharing）。

## 现实世界的影响

虽然很多工作技术性很强，但底层目标是务实的：让 Kubernetes 能更好地支撑真实世界里的 AI/ML 与硬件密集型负载。

**NF：今天用户在 Kubernetes 上运行硬件密集型负载（比如 AI/ML）时，最大的挑战是什么？**

**PO：**这类负载在好几个方面偏离了传统容器负载：它们可能由多个需要同时运行的、互相通信的 Pod 组成（「gang scheduling」）。它们往往长时间运行、初始化成本高昂，而且性能对其运行位置敏感（节点内拓扑，以及多 Pod 时节点之间的互联）。Kubernetes 调度器传统上对这两者支持都不好，因为它一次只调度一个 Pod，且不了解节点内的拓扑。有若干外部调度器试图填补这个空白，但这往往并不理想，特别是当 Kubernetes 调度器还在往同一个集群里调度其他 Pod 的时候。

**NF：平台工程师在设计自己的 Kubernetes 平台时，应该如何看待设备管理？**

**JB：**我们在这里还在学习，但 DRA 的一个想法是推动转向更「需求驱动」的规格描述。这可以减少编写工作负载规格的终端用户与搭建集群的管理员之间的耦合。用户不必再就标签约定达成一致、也不必理解集群拓扑，而是可以声明自己的工作负载需要什么，由调度器去想办法满足。如果我们能做成这件事，就能让即便是复杂的工作负载也更容易跨集群迁移。

## 挑战与取舍

与 Kubernetes 的许多领域一样，灵活性与表达能力的提升也引入了新的复杂性层次，尤其在调度与优化方面。

**NF：工作组今天在攻克的最难的技术挑战有哪些？**

**PO：**灵活性与调度复杂度之间存在内在冲突。当前实现专注于找到某个能满足所请求资源的解，但它不一定是最好的解——而「最好」意味着什么，也不总是清楚的。另一个大挑战是把节点可分配的资源（RAM、CPU）作为带额外元数据的设备暴露出来；要精细调优那些需要在节点内完美对齐才能获得最佳性能的工作负载，这是必要的。

**JB：**Patrick 的清单很好。复杂的设备建模很难，而确保我们构建出正确的语义、使其适用于大量不同硬件，永远都是棘手的事。

除此之外，调度本身非常复杂，是一个 NP-hard 问题。DRA 增加的所有元数据与灵活性给调度器带来了更多选项，这有好处也有代价。当你的选择受限时，更多选项是有帮助的——它意味着你能调度成功一些原本调度不了的东西。但它也意味着，当集群里可能性很多时，找到最优解更难。到目前为止，DRA 在我们的常见用例里表现良好，但在提升所选调度方案的最优性、并保证做出这个选择的性能方面，我们还有很多工作要做。

## 向前看

尽管有这些挑战，工作组各处的贡献者依然对创新的节奏和围绕 Kubernetes 设备管理正在形成的社区感到兴奋。

**NF：向前看，你对 Kubernetes 设备管理的未来最兴奋的是什么？**

**KK：**NVIDIA 最近把它面向 GPU 的 DRA 驱动捐给了 Kubernetes 项目。我个人很期待更多社区成员开始为这个项目贡献、并定义它的未来方向。

**PO：**对我来说，主要是有这么多新贡献者、这么多人站出来帮忙。这带来了新的挑战：评审提案、帮助开发者把东西实现并合入。看到别人成功是件愉快且有回报的事，而且这是个好兆头——因为更多人熟悉了这个话题。

**JB：**我对很多事情都兴奋。社区确实成长起来了，有那么多有趣的特性在推进中，用于建模更复杂的设备，以及更好地建模多节点设备。

我真的很期待看到人们用这些 API 做出的有创意的用法。它们主要被设计来处理「设备」，但就像 Unix/Linux 里「一切皆文件」那样，这些 API 本身在建模对象上相当灵活。它们实际上构建出了一个更可编程的调度器，这可能带来有趣的用途。例如，我最近做了一个原型，用 DRA 把 Pod 调度到已经本地缓存了大模型的节点上。它确实非常灵活，我对社区的创造力有极大信心，所以我认为我们会在生态里看到一些意想不到的解法。

## 参与进来

**NF：贡献者可以怎样参与到设备管理工作组？**

**KK：**最简单的第一步是加入我们的邮件列表 [wg-device-management@kubernetes.io](mailto:wg-device-management@kubernetes.io)。订阅后，双周会议的日历邀请会自动加到你的日历里。

我们有两个会议时段以照顾不同时区：

- 欧洲/美洲：每两周的周二上午 8:30（PT）
- 亚洲/欧洲：每两周的周三上午 9:00（CET）

会议纪要、议程和录播都是公开可访问的（链接见[设备管理页面](https://www.kubernetes.dev/community/community-groups/wg/device-management/#meetings)）。你可以在参加第一次会议之前先了解在推进的工作是什么样。

在 Slack 上，你可以在 Kubernetes Slack 工作区的 `#wg-device-management` 找到我们。那是提快速问题或自我介绍的最佳去处。

想要更动手的贡献，面向 NVIDIA GPU 的 DRA 驱动现在是一个社区项目，也是很好的起点。它是一个真实的、生产级的实现，如今由更广泛的社区共同塑造。

我们欢迎各个层级的贡献者——无论你对 API 设计、调度器内部、驱动开发还是文档感兴趣。来打个招呼吧。

## 小结

随着 Kubernetes 演进以支撑 AI/ML 革命和高性能计算，WG Device Management 里正在做的工作，正成为现代工作负载在规模上如何被调度与运维的基础。

从 Dynamic Resource Allocation（DRA）的毕业，到健康监控和拓扑感知调度这些下一个前沿，这个群体实际上正在重写软件与硬件之间的那套「握手」。

如果你有兴趣塑造硬件感知编排的未来，现在正是参与的好时机。无论你想帮忙打磨 API、构建驱动，还是改进文档，工作组都欢迎来自社区各处、各种经验层级与视角的参与。

---

## 总结

- **旧模型的根本缺陷是「表达能力」而非性能**：Device Plugin API 只能请求设备数量，无法表达型号、显存、互联、分区与共享意图，所以 AI 负载的调度只能外挂给各家自定义调度器。
- **四个阶段是理解 DRA 的钥匙**：Modeling（ResourceSlice，厂商侧）、Requesting（ResourceClaim，用户侧）、Scheduling（控制面）、Actuation（节点侧），任何 DRA 特性都可以归到其中某个阶段。
- **共享要分清两种语义**：用户中介的共享是多个容器指向同一个 ResourceClaim；平台中介的共享（consumable capacity）是各自持有 claim、底层设备被切分，例如从 40Gbps 网卡里划 2Gbps。
- **1.36 的成熟度并不均匀**：Structured Parameters 早在 1.34 就 Stable，Namespace Controlled Admin Access 与 Prioritized Alternatives 在 1.36 转 Stable，而 Device Taints、Partitionable Devices、Consumable Capacity 仍是 Beta，另有 Attributes Downward API、Native Resource Requests 等多项停在 Alpha。
- **最诚实的自我评价是关于最优性**：调度是 NP-hard，DRA 增加选项提升了「可调度性」，但同时让「最优解」更难找，这一点官方明确说还在改进中。
- **跨 SIG 是设计约束也是质量保证**：工作组不拥有代码，五个干系 SIG 各自从自己的复杂度视角审查同一套 API，代价是决策变慢，收益是集成 bug 更少。

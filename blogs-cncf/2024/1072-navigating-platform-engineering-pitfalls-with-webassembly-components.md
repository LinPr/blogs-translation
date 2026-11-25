# 用 WebAssembly 组件绕开平台工程的陷阱

> 原文标题：Navigating Platform Engineering pitfalls with WebAssembly components
> 原文链接：https://www.cncf.io/blog/2024/12/23/navigating-platform-engineering-pitfalls-with-webassembly-components/
> 发布日期：2024-12-23
> 原文作者：Liam Randall

---

## 核心要点

- 平台工程的成本大头不在集群，而在「构建-运行-维护」：应用按语言与框架被切成孤岛，每个应用都要单独升依赖、单独补漏洞，团队因此陷入无休止的应用维护循环。
- WebAssembly 组件把交付单元从 MB–GB 的容器镜像压到 **KB–MB**，冷启动从**秒级**降到**小于 1 毫秒**，同一份 `.wasm` 不再绑定 CPU 架构。
- 组件默认沙箱、无状态：它无法自行与操作系统交互，因此「安全」是默认属性，而容器要达到同等隔离需要一整套进程、最佳实践和工具链。
- 组件通过 WASI 与 WIT 暴露的标准接口互相通信，Go、Rust、JavaScript 写的组件可以互调，语言的差异被收敛到接口层。
- wasmCloud 是 CNCF 孵化项目，定位是**应用编排**而非基础设施编排；它可独立部署，也可用 `wasmcloud-operator` 跑在 Kubernetes 上。
- Wasm 不会取代容器：有状态、长时间运行的工作负载（数据库这类 appliance）仍会留在容器里，两者长期共存。

## 导读

这篇文章回应的是平台工程团队一个很具体的抱怨：容器把微服务变得可管理，却把「给每个应用升级依赖」变成了一项永不下班的日常工作。作者把这套成本拆成语言孤岛、架构绑定、镜像体积与冷启动四块，然后用 WebAssembly 组件逐条对照，说明为什么「更小的计算单元 + 标准接口」能同时解决体积、可移植性和安全边界的问题。文章后半段转向落地：wasmCloud 如何在 Kubernetes 旁边（而不是替代它）做应用编排，以及制造业、电信、金融这些行业已经在拿它做什么。读完之后你该带走的是一个判断：什么时候值得把一个工作负载从容器挪到组件里，什么时候不值得。

---

我们最近有机会[回顾](https://wasmcloud.com/blog/2024-09-24-wasmcloud-innovation-day-2024-in-review)了大型企业内部平台工程的现状，以及 WebAssembly 在这门学科的未来中要扮演的角色。本文先看团队在规模化构建与运行应用时面临的成本与复杂度挑战，再讨论 WebAssembly——以及 CNCF 孵化项目 wasmCloud 这类平台——能在多大程度上绕过这些障碍。

## 现代平台工程的陷阱

平台工程作为一种实践，真正起步于计算的「容器时代」。我们把陈旧的系统拆成可管理的微服务，把微服务打包成容器，再用 Kubernetes 编排这些容器。

这让基础设施团队和平台团队走得更近：基础设施团队变成了同一个团队的一部分，为开发者供给可用的通用应用服务——从 Secrets 管理到认证与授权。毫无疑问，容器让工程实践变得更好，但它也带来了几个很大的问题。

> 💡 想更深入地分析平台工程团队面临的挑战，Bailey Hayes 在最近的 Innovation Day 主题演讲是[不容错过的](https://youtu.be/PexRsU8sVIs)。

## 「构建-运行-维护」的高昂代价

今天，构建、运行和维护应用实在太贵了。这从语言的选择开始，也来自我们为各种企业应用准备的「黄金模板」：我们被绑定在为特定语言而写的特定客户端和框架上。这一切的结果是，我们不得不逐个应用地构建和维护。

当平台工程师需要升级某个平台时，他们需要自己的用户——应用开发者——为每一个应用更新依赖。由于大多数应用主要由开源依赖构成，它们也就继承了为防漏洞而维护这些依赖的成本。工程师在应用维护的仓鼠轮上打转，既昂贵又不产生效益。

容器解不开这个仓鼠轮。更进一步，容器化在可移植性上也撞到了几个硬限制：我们不得不为不同架构构建不同的镜像；即便做到最精简，Kubernetes 和容器仍然笨重到无法跑在传感器、IoT 设备以及许多其他边缘环境里。

那么，怎样才能做出真正可移植的应用？顺便，能不能同时**解掉仓鼠轮**和语言孤岛这两个问题？

答案是可移植、可互操作的 **WebAssembly 组件**。我们正在进入一个*组件化*的新时代：分布式的计算单元是 WebAssembly 组件，由 wasmCloud 编排。

## Wasm 与容器

需要说明的是，wasmCloud 很喜欢 Kubernetes——Wasm [完全可以和容器并排跑](https://wasmcloud.com/blog/how-to-run-webassembly-components-on-kubernetes-with-wasmcloud)。`wasmcloud-operator` 和 Helm chart 让在 Kubernetes 上部署 Wasm 变得相当简单。

> 💡 想看大型组织把 Wasm 引入既有 Kubernetes 资产的例子，[Adobe 的用例](https://www.cncf.io/blog/2022/11/17/better-together-a-kubernetes-and-wasm-case-study/)是个很好的起点。

话虽如此，Kubernetes 是为**基础设施**编排而设计的，不是为应用管理。wasmCloud 面向的是大规模的应用编排，这项职责它可以独立承担，也可以跑在 Kubernetes 集群上。

把 WebAssembly 想象成一台极小的虚拟机。一个 Wasm 应用连同它的组件被编译成高效的二进制格式，比传统容器镜像更小、更轻。体积变小意味着内存与存储需求降低，同样多的空间可以塞进更多工作负载。容器要大得多——从 MB 到 GB——而组件化的 WebAssembly 应用落在 **KB 到 MB** 这个区间。

Wasm 组件本身是沙箱化、无状态的，而且**默认就是安全的**，因为它们无法自行与操作系统交互。用容器则要配上一大堆进程、最佳实践和工具，才能达到同等水平的安全与隔离。容器是沙箱化并隔离任意用户代码的一种内在安全的方式。

容器提升了应用的可移植性，但那些镜像仍然绑定在特定的 CPU 架构上。换成 WebAssembly 组件，**同一份 .wasm 二进制对所有环境都是同一份**，只要那个环境有 WebAssembly runtime。Wasm 的可移植性让工作负载可以跨异构环境运行，比如云、边缘，甚至资源紧张的设备。

容器的冷启动要按秒计，而 **WebAssembly 组件的启动在 1 毫秒以内**。用户请求的延迟通常在 200ms 左右，这意味着容器必须一直开着，即使没有请求也要随时待命。

我们很快就会看到一批新架构冒出来，它们利用组件的体积与速度。既然可以直接在用户设备上本地跑这段计算，为什么还要发一个网络请求到别处？

这一切听起来都很好。但如果你已经花了数年时间把 Kubernetes 放在宇宙中心——如果容器已经够用，那采用 Wasm 是不是又一次负重跳进未知？要回答这个问题，得先弄清组件是怎么工作的。

容器与组件在体积、启动开销和隔离模型上的差别，可以并排来看：

{{< figure src="/images/posts/cncf/1072-navigating-platform-engineering-pitfalls-with-webassembly-components/01-wasm-vs-containers.svg"
    caption="容器与 WebAssembly 组件的关键差异：交付单元从 MB–GB 降到 KB–MB，冷启动从秒级降到亚毫秒，且同一份二进制不再绑定架构。" >}}

## 组件……到处都是！

我们习惯把整个世界都塞进容器，而用 Wasm 组件，我们只保留应用的核心逻辑。组件以 [OCI artifact](https://tag-runtime.cncf.io/wgs/wasm/deliverables/wasm-oci-artifact/) 的形式打包，彻底简化了开发者构建应用的方式。我们用标准、**可复用**的构件（组件）来组合应用，每个构件只包含我们需要的逻辑，并在运行时完成组合。

这一点至关重要。组件可以复用，而不必重写，且只包含真正需要的代码。消除样板代码（我们在库里 import 的那些东西）就等于彻底消除了这些代码带来的漏洞。想想发现、上报和修复漏洞所花的时间，这是变革性的。

组件可以相互叠加，**就像乐高积木**。它们能在任何支持组件的平台上运行；当然，由于体积小，我们可以在资源受限的边缘环境里运行组件化应用。后文会看到，制造业和 IoT 正在成为 wasmCloud 明确的用例。

> 💡 刚接触组件的人，[组件入门指南](https://wasmcloud.com/docs/concepts/components)是一份极好的资料。

最重要的是，组件是**可互操作、多语言的**。第一性原理决定了我们会使用多种语言编写的应用，而这些语言都必须被支持。组件通过一套共享的、标准化的接口——WASI——相互通信，并由 Wasm Interface Types（WIT）把它们绑定在一起。一个组件可能用 Go 写，另一个用 Rust，再一个用 JavaScript，但它们都能通过这些共享 API 互相通信。

> 💡 可以看看 Alex Creighton 的[文档](https://github.com/WebAssembly/component-model/blob/main/design/mvp/WIT.md)，它把 WIT IDL 如何支撑 WebAssembly Component Model 讲得非常透彻。

团队在自己喜欢的语言里使用自己喜欢的库，一旦把代码编译成 Wasm 组件，其他组件就能调用它暴露出来的函数——不管这个组件是用什么语言、什么库写的。

> 💡 Bytecode Alliance 也有关于 WebAssembly Component Model 的[大量资料](https://component-model.bytecodealliance.org/introduction.html)。另外还有一份 [WIT 速查表](https://cosmonic.com/downloads/WIT-Cheatsheet-v1.2.pdf)。

> 💡 **译注**：这里的关键不是「组件比容器小」，而是**接口取代了约定**。容器的世界里，两个服务之间的耦合点是一条 TCP 连接加一份写给人看的 API 文档——版本对不对、字段有没有改，只能靠联调和线上报警来发现。WIT 把这份文档变成机器可校验的 IDL：编译期就确定组件导出了哪些函数、需要宿主提供哪些能力，语言与库的差异被挡在接口之下。这也是为什么文章敢说「消除样板代码就等于消除漏洞」——被 import 进来的那部分代码已经从交付物里消失了，而不是被扫描出来打补丁。

## 在 wasmCloud 里做组合

wasmCloud 是一个处于孵化阶段的开源 [CNCF 项目](https://www.cncf.io/projects/wasmcloud/)，目标是把 WebAssembly Component Model 在真实场景中落地。组件是可移植的代码单元，wasmCloud 负责在分布式环境中编排部署。就像 Kubernetes 是容器的编排平台，wasmCloud 是大规模云原生应用编排。

WebAssembly **消除了大多数组织里那种 rinse-and-repeat 式的、逐个应用的维护循环**。wasmCloud 让团队可以建一套精简的核心应用，建立在通用标准之上，并且可移植到*任何*位置。

wasmCloud 的架构天然适合混合云和多租户环境，内置自动故障转移与负载均衡。它既可以独立运行，也可以借助 [wasmcloud-operator](https://github.com/wasmCloud/wasmcloud-operator) 跑在 Kubernetes 上。此外，wasmCloud 被设计为能与既有云原生工具和标准集成，例如 OpenTelemetry 与 Open Policy Agent。

在 wasmCloud 里，Wasm 应用通过开放标准和通用接口来使用平台能力。这些能力可以在运行时替换，于是我们能够更换供应商，或者做在线维护升级。由于它们都是高层 API，因此与供应商无关，团队可以用自己的工具链。

> 💡 去看一下不断增长的[能力提供者（capability providers）](https://wasmcloud.com/docs/capabilities/)列表，了解 wasmCloud 如何与常见云原生工具集成。

wasmCloud 还允许工程师编写自己的定制能力与接口——考虑到每个组织的用例和基础设施都不同，这完全必要。

从业务逻辑到平台能力，wasmCloud 的分层可以这样理解：

{{< figure src="/images/posts/cncf/1072-navigating-platform-engineering-pitfalls-with-webassembly-components/02-wasmcloud-layers.svg"
    caption="wasmCloud 的组件分层：业务逻辑编译成 .wasm，经 WIT/WASI 使用 capability provider 提供的平台能力，host 既可独立部署也可跑在 Kubernetes 上。" >}}

## 工业界的采用情况

我们看到 WebAssembly 在银行、制造、电信、数字服务、游戏等众多场景中被采用。在每一个场景里，工程师想要的东西都是同一个：做一套应用，能到处运行。

制造业与 IoT 的用例正在快速增加，因为像 wasmCloud 这样的编排器让算力可以下沉到设备与产线上。工业分析公司 [MachineMetrics](https://www.cncf.io/blog/2024/08/23/wasmcloud-on-the-factory-floor-efficient-and-secure-processing-of-high-velocity-machine-data/)是个很好的例子：把 wasmCloud 部署到工厂机器上，在昂贵的设备上做实时分析，从而提升性能与使用寿命。

Adobe 是 wasmCloud 的长期用户。他们最初证明了把 wasmCloud 引入 Kubernetes 基础设施的价值——[提升 Kubernetes 中微服务的效率](https://wasmcloud.com/blog/better-together-building-efficient-microservices-in-kubernetes-with-webassembly)。wasmCloud 精简轻量，随流量增长几乎可以瞬间扩容，比粗粒度的容器有更大的调度弹性。如今 Wasm 在 Adobe 的用例还在增加。

电信行业的采用也在增长。[Orange](https://www.youtube.com/watch?v=1sWQqgK-79c) 正在与 wasmCloud 合作改善面向客户终端的服务交付。Orange 还属于一个更大的群体，其中包括 Vodafone、Etisalat 和 nbnco，他们[证明了潜在价值](https://www.cncf.io/blog/2024/01/05/bringing-webassembly-to-telecoms-with-cncf-wasmcloud)：在管理 TM Forum 的开放 API 资产时，用 Wasm *替代* Kubernetes。WebAssembly Canvas 项目已进入第二阶段，将考察把 wasmCloud 与 Kubernetes *放在一起*的价值。

Akamai 在 wasmCloud Innovation Day 上[最近的演讲](https://youtu.be/vEHbZCBmPok)让我们看到，wasmCloud 这类平台如何在更先进的用例里把算力延伸到边缘。我们的「天地网格」演示则展示了航天机构可以如何在超级分布式、多租户的场景里使用 Wasm。

最后，看到全球金融服务公司 American Express 的工程师[在 WasmCon 舞台上](https://www.youtube.com/watch?v=KrugZVTKDKk&list=PLbzoR-pLrL6o0UD4PoO0H_RnoToEiWBIS&index=11)展示他们如何把 Wasm 和 wasmCloud 引入自己的架构，用 Wasm 组件提升 serverless 平台，这非常令人振奋。

## Wasm 会取代容器吗？

就像过去那些计算纪元一样，虚拟机没有因为容器的出现而消失，容器也不会被 Wasm 完全取代。有状态、长时间运行的计算与 appliance（例如数据库）不太可能被 Wasm 替代。这种技术演进不会一夜之间发生，因此 Wasm 应用会与已经跑在容器和 Kubernetes 上的成千上万个应用长期并存。

可以看看我们的[文档](https://wasmcloud.com/docs/intro)，点开 [Quickstart](https://wasmcloud.com/docs/tour/hello-world)，走一遍 wasmCloud 的特性与功能。

别忘了，wasmCloud 社区每周三美东时间下午 1 点在线上聚会。你可以把会议加进日历，或者在 [YouTube](https://www.youtube.com/@wasmCloud/streams) 上参加。对了，也欢迎来 [Slack](https://wasmcloud.slack.com/) 一起讨论！

---

## 总结

- **成本的根在交付单元，不在编排器。** 只要交付单元还是一份绑定了语言、框架和 CPU 架构的镜像，逐个应用升级依赖这件事就得有人干；把单元换成只含所需逻辑的组件，才可能把这件事从流程上取消。
- **体积和启动时间有量级差。** KB–MB 对 MB–GB、亚毫秒对秒级，这个差距直接改变了架构选择：可以把计算放进用户设备或边缘设备，而不必为了保证低延迟而常驻一批空闲容器。
- **默认安全来自能力边界。** 组件无法自行接触操作系统，能力必须由宿主显式提供，这是「secure by default」的技术基础；容器的安全则需要额外的一整套工程实践来补齐。
- **不要把它当成 Kubernetes 的替代品。** wasmCloud 的定位是应用编排，K8s 的定位是基础设施编排，两者是并排关系；`wasmcloud-operator` 就是这条共存路线的产物。
- **边界要认清。** 有状态、长运行的工作负载留在容器／虚拟机里更合适。判断标准是：这个工作负载是不是「短、无状态、要往边缘放」——是，才值得迁。

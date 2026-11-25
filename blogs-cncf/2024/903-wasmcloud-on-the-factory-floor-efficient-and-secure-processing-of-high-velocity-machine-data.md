# 工厂车间里的 wasmCloud：高效且安全地处理高速机器数据

> 原文标题：wasmCloud on the factory floor: efficient and secure processing of high velocity machine data
> 原文链接：https://www.cncf.io/blog/2024/08/23/wasmcloud-on-the-factory-floor-efficient-and-secure-processing-of-high-velocity-machine-data/
> 发布日期：2024-08-23
> 原文作者：Jochen Rau、Tyler Schoppe（MachineMetrics 平台工程团队）

---

## 核心要点

- MachineMetrics 的边缘设备要同时负责数据采集与计算，但采集本身已吃掉大部分资源，导致高频数据难以在 Grafana 之类工具里实时可视化。
- PoC 用 wasmCloud + WebAssembly component（遵循 WASI 0.2 标准 API）把降采样算法做成可移植组件，同一份逻辑能在边缘和云端之间来回搬。
- 算法基于冰岛大学 Sveinn Steinarsson 的 **LTTB（Largest-Triangle-Three-Buckets）**，改造为支持无界流的带状态处理，用 Rust 实现。
- 效果：无论分析 5000 个点还是 50 个点，曲线形状保持一致——降采样后数据「和原始数据一样有表达力」。
- 部署侧用 Wadm（Wasm 组件原生编排器）与 `wasmcloud-operator`：wasmCloud 作为独立服务跑在现有 Kubernetes 上，与 ArgoCD 及既有流水线打通。
- 安全上采用 **deny-by-default** 沙箱，所有代码在无状态、反应式沙箱中运行，host 始终校验运行时链接，策略可通过 wasmCloud policy service API 扩展。

## 导读

工业 IoT 的老问题是：数据在边缘产生，算力却在云端；把原始高频数据全推上去，带宽和成本都撑不住，而边缘设备又小到装不下 Kubernetes。MachineMetrics 的两位工程师用一个 PoC 回答了「能不能把计算搬下去」——答案是能，关键是让计算单元足够小、足够可移植。这篇文章讲的不是 wasmCloud 的功能清单，而是三个具体的架构收益：字节码小到能给采集留出资源、组件能在边缘与云之间平移、沙箱默认拒绝给了他们面对大小客户时统一的合规底气。

---

> *「WebAssembly、wasmCloud 和 NATS 不仅会重塑 MachineMetrics 的业务，它们已经在改变工业 IoT。非常感谢 WebAssembly 与 wasmCloud 社区一路以来的支持，提供了这么好的工具。」* —— **Jochen Rau，MachineMetrics 数据平台负责人。**

## 提升制造业绩效、效率与设备寿命

在制造业经营从未如此昂贵。受高通胀影响，疫情之后材料、燃料、运输和人工成本呈指数级上涨。作为回应，制造商在寻找降低维护成本、提升产能的办法。他们的做法是把先进的数据分析引入产线，以便更好地理解和优化机器性能。

[**MachineMetrics LLC**](https://www.machinemetrics.com/) 是这一轮数字化转型的催化剂。该公司的客户运营着配备先进制造设备的工厂与车间，产出大量未被利用的数据。报表通常靠人工完成，有时要覆盖数千台机器。人工错误频发，导致异常被漏掉，最终可能引发机器故障。

MachineMetrics 的边缘监控设备连接每一台机器，从机器控制器和传感器上采集及时、准确的数据。通过细致分析机械性能，操作员能更准确地预测磨损情况。这减少了代价高昂的事故、降低了维护成本，也延长了设备寿命。

然而，仅数据采集一项就消耗了每台设备上的大部分资源，留给其他工作的空间很小。高频数据天然的海量特性，加上网络限制，使得在 Grafana 这类工具里可视化这些数据变得困难。MachineMetrics 数据平台团队的工程师 Jochen Rau 和 Tyler Schoppe 怀疑，WebAssembly（Wasm）字节码格式的效率或许能解决这个问题，并释放更大的架构自由度。

WebAssembly 常被描述为一台微型虚拟机，设计目标是在任何位置以接近原生的速度执行可移植字节码。当用标准化、可互换的 **WebAssembly 组件**构建时，应用可以运行在任何支持 WASI（WebAssembly System Interfaces）0.2 标准 API 的服务器、设备或云上，而不论底层硬件或操作系统是什么。

为了验证这个想法，Rau 和 Schoppe 用 CNCF 沙箱项目 **wasmCloud** 设计了一个早期 PoC——wasmCloud 让用户能够在分布式环境中运行 WebAssembly 工作负载。

## 用 WebAssembly 实现边缘可扩展性

流式传输高频数据会带来相当大的挑战，摄取成本呈指数级上升。很多工厂根本没有足够的网络带宽，去支撑来自整个机群的机器数据流。更麻烦的是，单台边缘设备可能要从几十个系统上采集数据并推送到云端，这又进一步挤占了可用于计算的资源。

这个 PoC 的目的，是验证 wasmCloud 是否能提供一种更高效、更轻量的计算方式，让业务逻辑更容易通过网络搬运。这样就能更好地利用边缘现有的可用资源，把可移植的处理能力放到最需要的地方。

围绕 WASI 0.2 的标准 API 构建，wasmCloud 让团队能够把工作负载作为[**组件**](https://component-model.bytecodealliance.org/design/why-component-model.html)来部署和管理：可移植、可互操作的 WebAssembly 二进制，能在从云到边缘的任何地方运行。只在组件里包含真正需要的代码，非功能需求交给运行期链接的 wasmCloud provider 来满足，应用就能做到既小又可移植。正因为非功能需求被外置了，面对大规模设备机群时，修复 bug 或增加特性所需的依赖更新变得很容易。

最重要的是，团队可以以一种他们熟悉的方式，在现有的 Kubernetes 集群上管理和运行 wasmCloud，从而给 Kubernetes 带来此前不可能实现的那种可扩展性。

下图为 wasmCloud 生态中平台工程的形态：

{{< figure src="/images/posts/cncf/903-wasmcloud-on-the-factory-floor-efficient-and-secure-processing-of-high-velocity-machine-data/01-topology.svg"
    caption="PoC 的数据通路：机床数据进入边缘 wasmCloud host 做降采样，NATS 承载机器、配置与控制数据，云端 Kubernetes 通过 wasmcloud-operator 与 ArgoCD 下发和协调组件。" >}}

## 概念验证：对高频数据做降采样

团队开发了一套自定义算法，可以从任意部署目标上对高频数据做降采样。这使得算力可以按需在边缘与云端之间移动，而不损失数据保真度。无论分析 5000 个数据点还是只有 50 个，数据都是一致的。算法基于冰岛大学 Sveinn Steinarsson 的 [Largest-Triangle-Three-Buckets（LTTB）](https://skemman.is/bitstream/1946/15343/3/SS_MSthesis.pdf)，并做了调整以支持无界流，同时加入有状态处理以支持存储。

该降采样算法用 Rust 实现、以 Wasm 组件的形式部署在 wasmCloud 中，完成后在边缘与云端平台上上报预测性维护遥测。关键在于，这个算法是通过 Wadm 部署到 wasmCloud 的——Wadm 是 Wasm 组件原生的编排器，与 Kubernetes 无缝集成。

Jochen Rau：*「Wadm 简化了组件的创建与链接。在这个统一的模型里定义 provider 和 component 都很容易，然后你可以产出键值消息传递所需的 provider，以及降采样组件，再用几个 link 把它们接起来。这对对账（reconciliation）非常有利。而且当我们发布新版本时，它能确保一切顺利过渡。」*

这个算法证明了两件事：高频数据工作负载可以作为组件、跑在 wasmCloud 的边缘设备上；wasmCloud 也确实是一个有效的计算网格（compute lattice），能让工作负载在部署目标之间无缝迁移。在下一个开发阶段，Schoppe 和 Rau 会把 wasmCloud 部署到机器上，开始观察潜在效率。

下图是算法从论文到组件的落地路径：

{{< figure src="/images/posts/cncf/903-wasmcloud-on-the-factory-floor-efficient-and-secure-processing-of-high-velocity-machine-data/02-downsample.svg"
    caption="LTTB 原本假定有完整数据集，改造成无界流后可以在边缘逐桶决策；最终以 WASI 0.2 component 形式由 Wadm 部署，5000 点与 50 点的曲线形状保持一致。" >}}

*（原文此处另有三张配图：图 2 展示降采样算法在低采样率下仍保持图的保真度，图 3 展示 PoC 架构——边缘设备上运行 wasmCloud host，NATS 作为机器、配置与控制数据的骨干，图 4 展示 wasmCloud 作为独立服务与 Kubernetes 集成。）*

> 💡 **译注**：LTTB 之所以适合这个场景，是因为它按「桶」而不是按「时间间隔」采样：先把时间序列切成 n 个等宽的桶，每个桶只保留那个与左右相邻保留点构成最大三角形面积的点。这样保留下来的点必然落在曲线拐弯处，而不是均匀铺开——所以点数从 5000 压到 50，形状看起来还是同一条线。原文强调「改造成无界流」正是难点所在：原论文假定整个数据集都在手边，可以反复回看；而在无界的实时数据流上，你只能在当前桶里做决定、并把「上一个保留点」作为状态带进下一个桶，因此需要额外的有状态处理，这也是为什么它必须被实现成一个带状态的组件而不是纯函数。

## wasmCloud 解决了哪些挑战？

### **可移植的处理真正落地**

不是把数据交给云端处理，而是在 wasmCloud 中作为组件运行的应用本身就小得多，从而腾出资源直接从机器上处理和流式传输性能数据。对 MachineMetrics 的客户来说，这意味着更低的时延、更快的价值实现，以及更少的硬件问题。

这只是故事的一半。对团队而言真正的优势在于，这些工作负载可以移植到*任意*位置——在多个边缘和云之间轻松来回切换。这让团队有自由去做更好、更快的架构决策。

Tyler Schoppe：*「威力在于我们不用再考虑计算到底住在哪里。wasmCloud 把这件事从开发者的脑子里拿走了，这有多重要都不为过。如果我们需要做变更，把工作负载从边缘挪到云端要容易得多，比如需要扩容的时候。在我们当前的架构里，那会非常棘手。」*

wasmCloud 还打破了语言壁垒。通常，边缘应用团队偏好的语言与云工程团队不同。无论用 Python、Go、C++ 还是任何其他语言编写，WASI 0.2 组件都意味着边缘与云团队可以用标准的 WebAssembly Interface Type（WIT）定义来做接口互操作。这把他们从特定的库中解放出来，可以专注于业务逻辑。

### **架构自由度 = 资源效率**

在传统的 IoT 模型里，处理是线性且单向的。数据从各个传感器采集：先由边缘捕获，再摄取到云端——大部分计算在那里发生——然后交给消费者。把处理推到云端会带来更高的成本和更高的时延。更重要的是，边缘上宝贵的、更高效的处理能力被闲置了。

MachineMetrics 的大部分数据处理在云端的 Kubernetes 里完成。把计算搬到设备上，边缘现有资源被更有效地利用，云资源得以保留。在资源之间移植逻辑意味着团队可以按需平衡资源。他们用云端来扩展大规模数据集的处理，同时让边缘设备直接向操作员处理和流式传输实时数据。

Jochen Rau：*「重点在于找到方法更有效地利用我们已经在边缘拥有的资源，并更有效地管理云资源。wasmCloud 帮我们做到这一点。这同样是一种平衡——边缘设备相对较小，所以我们在云端扩容要容易得多。拥有迁移工作负载的灵活性，意味着更高的资源效率。」*

### **放大既有架构的价值**

MachineMetrics 大量使用 Kubernetes，但团队无法在边缘运行它。部分原因是公司的操作系统配置，但主要还是受 Kubernetes 自身的限制。Kubernetes 擅长管理基础设施，却不擅长在资源受限的设备上运行应用。

为了解决这个问题，[MachineMetrics](https://www.youtube.com/watch?v=fQdkNGZqYZA) 让 wasmCloud 与 Kubernetes、ArgoCD 并行，利用 [wasmcloud-operator](https://github.com/wasmcloud/wasmcloud-operator) 把软件部署到它所有的边缘站点。wasmcloud-operator 让平台工程师能用标准、熟悉的 controller 模式与自定义资源定义（CRD）在 Kubernetes 上管理和运行 Wasm，同时又保持与 Kubernetes 解耦，可以自由利用组件的独特优势。这给 Kubernetes 带来了此前不可能实现的那种可扩展性。

Rau 说：*「我们抬高了一层：把 wasmCloud host 拿过来，部署在 Kubernetes 上。wasmcloud-operator 让这件事可以借助我们现有的工具轻松管理。我们把计算工作负载部署在 wasmCloud 的 lattice 上。我们正在跨越边缘与云之间的边界。」*

采用这种「解耦」模型，意味着 MachineMetrics 很容易把 wasmCloud 直接接进既有流水线和 ArgoCD 这类工具。

*（原文此处配有图 4：wasmCloud 与 Kubernetes 集成，但作为独立服务存在。这意味着工程师可以在享受组件模型好处的同时，不必把应用塞进 Kubernetes 的资源模型。）*

### **默认拒绝的安全模型**

安全也是 MachineMetrics 的重要考量。每个客户对安全的做法完全不同：有些拥有庞大的专职安全团队，有些则采取更精简的方式。但无论哪种情况，数据都高度敏感——MachineMetrics 必须为每一个用例提供同样铁一般的安全性，并且必须能把同等强度的安全扩展到设备和传感器上。

WebAssembly 的能力让 wasmCloud 应用可以从一个边缘安全地运行到另一个边缘。所有代码都运行在默认拒绝（deny-by-default）、安全、无状态且反应式的沙箱中。这个沙箱满足了较大客户的企业级服务等级协议（SLA），以及更复杂的安全、合规与策略要求。

Tyler Schoppe：*「我们的客户既包括做螺丝的夫妻店，也包括为外太空规划硬件的公司。无论他们的安全投入是多还是少，我们都用同样的谨慎对待。wasmCloud 的沙箱模型给了我们很多保证。就开发者的安心程度而言，它开箱即用地提供了很多。」*

wasmCloud 的 host 强制实施一定级别的默认安全，且不允许放宽。例如，host 始终会校验运行时链接。此外，wasmCloud policy service API 可用于扩展和自定义策略评估，比如在特定 host 上限制不受信任的应用组件和 provider。

## 给制造商带来的收益

团队相信，能够直接从机器上处理和流式传输高速数据，会让从小作坊到大型工厂的客户都感到振奋。硬质合金刀具非常昂贵——每台机器动辄数千美元——因此妥善管理刀具利用率至关重要。刀具损坏不仅更换成本高，还可能拖垮整条产线。通过更细致的监控延长刀具寿命，将为客户节省数千美元的维护与更换费用。

对 Rau 来说，最令人兴奋的是能够交付一个客户一直在等待的特性。

Rau：*「降采样后的高频数据和原始数据一样有表达力；我们正在超越聚合监控数据，走向能在仪表盘上看到实时、高速数据。这正是客户一直在要的东西。」*

Rau 和 Schoppe 现在正把 PoC 中学到的东西继续发展成解决方案，并研究如何与第三方机械集成。

Schoppe 总结道：*「目前市场上没有类似的东西，所以这对我们来说是一个绝佳机会，可以把这种计算能力交到更多客户手中。它不仅能帮助我们形成差异化，还会为客户带来巨大的运营价值——一种他们可以依赖、以另一种方式省钱的东西。」*

---

## 总结

- **问题的本质是资源竞争**：边缘设备上「采集」与「计算」抢同一份 CPU/内存，而网络带宽又不足以把原始高频数据全量上云，所以必须让计算单元变小、并可下沉到边缘。
- **组件模型是关键手段**：WASI 0.2 组件只打包必要的业务代码，非功能需求（消息、键值等）由 provider 在运行期链接，因此应用足够小，且依赖更新对大规模机群只需换 provider。
- **算法要配合形态**：LTTB 从「全量数据集」改造成「无界流 + 有状态」，才能在边缘逐桶决策；5000 点压到 50 点而形状不变，是「保真度」这一卖点的来源。
- **编排用 Wadm + operator**：Wadm 负责组件与 provider 的链接和版本对账，`wasmcloud-operator` 让 wasmCloud host 以 CRD/controller 模式跑在现有 Kubernetes 上，与 ArgoCD 打通而不必迁就 Kubernetes 的资源模型。
- **安全是准入前提**：deny-by-default、无状态、反应式沙箱 + host 强制校验运行时链接 + policy service API，让同一套安全基线能覆盖从夫妻店到航天硬件的全部客户。
- **适用边界**：这是 PoC 阶段的结论，文中的收益描述多为方向性判断（更低时延、更高资源效率），尚未给出量化的基准数据。

一句话概括：把降采样算法做成一个只含业务逻辑的 Wasm 组件，MachineMetrics 让计算跟着数据走——边缘出图、云端扩容，而安全基线由 host 而不是应用来保证。

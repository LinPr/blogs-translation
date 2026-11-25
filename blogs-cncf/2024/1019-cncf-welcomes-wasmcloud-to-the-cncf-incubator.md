# CNCF 欢迎 wasmCloud 加入孵化器

> 原文标题：CNCF welcomes wasmCloud to the CNCF Incubator
> 原文链接：https://www.cncf.io/blog/2024/11/12/cncf-welcomes-wasmcloud-to-the-cncf-incubator/
> 发布日期：2024-11-12

---

## 核心要点

- CNCF 技术监督委员会（TOC）已投票通过 wasmCloud 成为 **CNCF 孵化（Incubating）项目**，与 Knative、Kubernetes 一同归入 landscape 的调度与编排板块。
- wasmCloud 以 **WebAssembly（Wasm）组件**作为应用交付物，把应用与底层基础设施解耦，目标是用「一套可复用的核心应用」取代让成千上万开发者各自维护同一批库的做法。
- 项目 2024 年初发布 **1.0** 稳定版本，目前版本已到 **1.4**；是最早支持 **wasip2** 并拥抱 Wasm Component Model 的项目之一。
- 运行底座是 **NATS**，并已与 20 多个云原生工具集成，包括 OpenTelemetry、Kubernetes、Open Policy Agent、Argo、Couchbase、PostgreSQL、Kafka、Grafana 等；制品可通过 **OCI** 分发。
- 社区体量：**2,900+** GitHub star、**100+** 贡献者（来自 **73** 家不同公司）、月均约 **1,500** 次贡献（2024 年 9 月单月 3,200 次）、月均 **111** 个已合入 PR。
- 已有工业级落地：Adobe 用它与 Kubernetes 组合提效降本，TM Forum 的 CSP 用它管理开放 API，MachineMetrics 在产线边缘跑高频数据负载，BMW、Orange、Akamai 也各有实践。

## 导读

这是一篇基金会层面的接受通告，但它顺便把 wasmCloud 的技术定位、版本节奏和落地案例都讲清楚了。核心论点只有一个：**Wasm 组件是比容器更细粒度的抽象，而 wasmCloud 是这个抽象上的编排器**——它不取代 Kubernetes，而是与 Kubernetes 互补，把 Kubernetes 的部署半径延伸到边缘和异构环境。文章的结构是典型的「是什么 → 为什么重要 → 长到哪一步了 → 谁在用 → 路线图」，其中最有信息量的是三段：主组件清单（wadm、wRPC、wash dev、OTEL 可观测性）、里程碑数字、以及跨行业采用案例。读完之后你能判断 wasmCloud 适合放进哪一层技术栈，也能理解「Wasm 原生」与「云原生」为什么不是对立选项。

---

CNCF 技术监督委员会（TOC）已投票通过，接受 wasmCloud 成为 CNCF 孵化项目。

[wasmCloud](https://wasmcloud.com/) 是来自云原生计算基金会（CNCF）的一个开源项目，它让团队能够构建和运行由可复用的 WebAssembly（Wasm）组件构成的多语言应用。这使得应用可以在多种环境中弹性且高效地运行——公有云、Kubernetes 之上、数据中心内，或者边缘。

通过把 Wasm 作为应用交付物（application artifact），wasmCloud 把应用与底层基础设施解耦，让开发者得以专注于功能开发。它提供了安全、高效运行 Wasm 组件的工具，并且——不是强迫成千上万的开发者各自在自己的应用里维护同一批库和能力——而是创建**一套可复用的核心应用**。

> "wasmCloud 是面向平台工程师的平台。它以与 Kubernetes 互补的方式编排组件化应用，"wasmCloud 联合创始人、Cosmonic CEO Liam Randall 说。"Kubernetes 抽象并管理基础设施，wasmCloud 则充当分布式应用控制面，在大规模下管理应用。它与 Kubernetes 集成，让组织可以把已有的 Kubernetes 部署延伸到远端边缘，从而最大化既有投资的价值。我们对最终用户的采用情况深感荣幸，也很高兴看到 wasmCloud 迈出这重要的一步进入孵化器。"

这个项目由 Liam Randall 和 Kevin Hoffman 在美国一家排名前十的银行工作期间创建，目前由 Cosmonic CTO、Bytecode Alliance 技术指导委员会成员 Bailey Hayes 领导。wasmCloud 的设计初衷是解决每个企业在编写软件时都会遇到的应用团队摩擦，自被 CNCF Sandbox 接受以来人气持续上涨；如今它已由来自众多组织的工程师部署和维护，包括 Adobe、Orange、MachineMetrics、TM Forum 成员 CSP，以及 Akamai。

自加入 CNCF Sandbox 以来，wasmCloud 逐渐成熟、人气见长：

- **企业就绪**：围绕新标准构建，wasmCloud 1.0 于 2024 年初发布，是一个稳定、可用于生产的平台。项目目前已发布到 1.4 版本，包含大量 DevEx 改进，让 Wasm 开发者体验达到对等水平。
- **标准优先**：wasmCloud 是最早支持 wasip2 并拥抱 Wasm Component Model 的项目之一。这使它成为在生产环境中部署和编排分布式应用时最开放、最安全、最稳定、最以标准为导向的生态。
- **云原生与 CNCF 集成**：wasmCloud 与众多 CNCF 项目集成。wasmCloud 由 **NATS** 驱动；它还集成了 20 多个云原生工具，包括 **OpenTelemetry**、**Kubernetes**、**Open Policy Agent**、**Argo**、**Couchbase**、**PostgreSQL**、**Kafka**、**Grafana**、**Azure blobstore** [以及更多](https://wasmcloud.com/docs/integrations/)。也可以使用 [**Open Container Initiative**](https://tag-runtime.cncf.io/wgs/wasm/deliverables/wasm-oci-artifact/)（OCI）来分发制品。
- **工业级采用**：wasmCloud 被部署在多种行业与用例中，从工业 IoT、汽车到数字服务与银行，且新用例仍在不断出现。
- **社区成长**：过去 12 个月里，wasmCloud 社区显著壮大。如今 wasmCloud 拥有 100 多位常规贡献者，自 2021 年以来总贡献量增长了 300%。

各行业工程团队的采用正在增长，吸引他们的是大规模场景下简化应用的构建、运行与维护方式的可能性。

- **Adobe**。为了提升基础设施效率与性能、降低成本，Colin Murphy 和 Sean Isom 做了一个[成功的项目](https://www.cncf.io/blog/2022/11/17/better-together-a-kubernetes-and-wasm-case-study/)，把 wasmCloud 与 Kubernetes 结合起来，创造出敏捷性与效率。
- **TM Forum Catalyst 项目**。一组国际 CSP 及其集成伙伴[把 wasmCloud 带到了电信领域](https://www.cncf.io/blog/2024/01/05/bringing-webassembly-to-telecoms-with-cncf-wasmcloud/)。WebAssembly Canvas 第一阶段证明了 wasmCloud 可以成为 Kubernetes 在管理 TM Forum 开放 API 资产时的一个可信替代方案。
- **MachineMetrics**。工业 IoT 工程师 Jochen Rau 和 Tyle Schoppe 完成了一个[成功的 PoC](https://www.cncf.io/blog/2024/08/23/wasmcloud-on-the-factory-floor-efficient-and-secure-processing-of-high-velocity-machine-data/)，证明可以在运行 wasmCloud 的边缘设备上，以组件形式运行高频数据负载。
- **Orange**。Orange 的成功实验表明 wasmCloud 有能力把应用扩展到边缘乃至更远。这场 [Wasm Day 演讲](https://www.youtube.com/watch?v=1sWQqgK-79c)探讨了他们所做的实际实验。
- **BMW** 已经用 wasmCloud 测试机器学习应用有一段时间了。在[早期的尝试](https://cfp.cloud-native.rejekts.io/cloud-native-rejekts-eu-valencia-2022/talk/NXLTRQ/)中，工程师把一份通用代码库部署到嵌入式设备、局域网工作站和云上，用于 TensorFlow 或 ONNX 这类推理引擎。
- **Akamai**。Adobe 的 Colin Murphy 与 Akamai 的 Doug Rodrigues 近期联手探索在边缘运行 wasmCloud 的收益。更多内容可以看他们最近在 [Cloud Native Live](https://youtu.be/B1Q_Xx5i6Ek) 上的分享。

> "wasmCloud 是当下最有雄心的项目。它试图革新软件的开发、架构与运行方式，同时始终站在更广阔的 WebAssembly 与 WASI 标准前沿。我为这个团队感到无比自豪，他们在过去 4 年里做了这么多，才把它带到今天这个位置。这是我见过的最聪明、也最善良的一群人。"—— Colin Murphy，wasmCloud 维护者、Adobe 高级软件工程师

> "CNCF 的孵化是对 wasmCloud 项目与社区实力的确认。要在更广阔的云原生版图中赢得应有的声誉，需要付出大量努力，而这些努力正在项目成熟度、集成与成功案例上得到回报。我非常感谢那些率先探索 Wasm 真实用例的行业伙伴。孵化是一个明确的信号：wasmCloud 已经准备好接入任何云原生技术栈。我坚信成功的社区造就成功的项目，我为今天所处的位置深感自豪。"—— Brooks Townsend，wasmCloud 维护者、Cosmonic 高级工程师

> "作为 CNCF 项目的长期维护者和贡献者，wasmCloud 达到孵化状态让我非常激动。这是一个不断壮大的社区 5 年工作的成果，这个社区代表了技术版图中如此多不同的部分。wasmCloud 对更广泛生态所做的贡献，以及我们在软件平台、银行、IoT 等领域看到的采用，让我无比自豪。"—— Taylor Thomas，wasmCloud 维护者、Cosmonic 工程总监

> "wasmCloud 帮我们以一种全新的视角构建复杂系统；它给了我们一种分发工作负载、算力和功能需求的方式，这在以前根本不可能。任何规模的团队都能在开发周期很早的阶段就看到收益。"—— Luke Jones，Lattica 联合创始人、开发者

> "看到 wasmCloud 进入孵化阶段，并与 Kubernetes、Knative 这样的重要孵化和毕业项目一同出现在 CNCF landscape 的调度与编排板块，我非常兴奋。组件提供了比容器从根本上更细粒度的抽象，就像「面向 WebAssembly 的 Kubernetes」，因此 wasmCloud 提供了一个 Wasm 原生的编排器，最大限度利用 WebAssembly 组件所提供的独特属性。Wasm 原生与云原生协作无间，可以无缝运行在 Kubernetes 或任何其他容器执行引擎上，例如 AWS Fargate、Microsoft AKS 或 Google Cloud Run。"—— Bailey Hayes，Bytecode Alliance 基金会 TSC 负责人、W3C WASI SG 主席、Cosmonic CTO

> "wasmCloud 被 CNCF 孵化器接受是一个重要里程碑，标志着新阶段的开始——一个协作、创新、以及 WebAssembly 在各行业传播的阶段。这也见证了整个社区在开拓云原生 Wasm 领域上的投入，我很自豪能为扩展它的生态做出贡献。"—— Aditya Sal，wasmCloud 贡献者

**主要组件：**

- **声明式 WebAssembly 编排。** wasmCloud Application Deployment Manager（wadm）负责在任何规模、任何位置编排 Wasm 应用的部署与管理。
- **无缝的分布式网络。** 由 NATS 驱动，wasmCloud 网络采用扁平拓扑，使应用组件之间的通信方式完全一致，无论它们是运行在单台机器上，还是全球化规模地分布部署。
- **基于 wRPC 的分布式支持。** wRPC（WIT over Remote Procedure Call）与协议无关，让 wasmCloud 中的分布式计算感觉就像在 lattice 上组合组件。
- **打磨过的 DevEx。** wash dev 是一个 CLI 工具，带来开发者预期的热重载体验。
- **多语言支持。** wasmCloud 把厂商与语言方面的考量从软件开发中抽象出去。
- **完全 OTEL 可观测。** wasmCloud 对 traces、logs、metrics 这三大可观测性支柱提供完整的 OTEL 支持。
- **默认安全。** 在通过 [OSTIF/Trail of Bits 的安全审计](https://ostif.org/ostif-has-completed-a-security-audit-of-wasmcloud/)之后，新功能进一步夯实了对安全的承诺。

**值得注意的里程碑：**

- 2,900+ GitHub Stars
- 100+ 贡献者，来自 73 家不同[公司](https://wasmcloud.devstats.cncf.io/d/5/companies-table?orgId=1)
- 月均约 1500 次贡献
- 仅 2024 年 9 月就有 3,200 次贡献
- 月均 111 个已合入 PR
- 不断成长且活跃的社区：
  - 780+ 社区成员在 Slack 上互动
  - 12 个月内社区会议出席率增长 50%
  - 仅过去 3 个月就有 23,500 次 YouTube 观看

wasmCloud 在[路线图](https://github.com/orgs/wasmCloud/projects/7/views/12)上为 Q4 及以后规划了若干功能，包括多租户（mult-tenancy）、标准对齐，以及更深入的语言支持。以往的路线图可以在 wasmCloud 文档的 [wasmCloud roadmap](https://wasmcloud.com/docs/roadmap/) 部分查看。

> 💡 **译注**：为什么 wasmCloud 反复强调「与 Kubernetes 互补」而不是「替代 Kubernetes」？关键在于抽象粒度不同。容器是**进程级**隔离，镜像里打包了整个用户空间，启动要几百毫秒；Wasm 组件是**函数/模块级**隔离，能力（capability）在装配期显式注入，冷启动在毫秒级。于是合理的分工是：Kubernetes 管节点、网络、调度这些基础设施，wasmCloud 作为**分布式应用控制面**管组件的装配与放置，并把同一份组件推到 Kubernetes 覆盖不到的边缘设备上。这也是它挂在 landscape「调度与编排」板块、而不是「运行时」板块的原因。

---

## 总结

- **定位是应用控制面，不是容器运行时**：wasmCloud 与 Kubernetes 互补——K8s 管基础设施，wasmCloud 管组件化应用的装配、编排与分发，并负责把部署半径延伸到边缘。
- **Wasm 组件的真实收益在「复用」而非「更轻」**：把能力从每个应用里抽出来变成一套共享的核心应用，才是它宣称节省的那部分成本；冷启动更快只是附带优势。
- **标准站队很关键**：优先支持 wasip2 与 Component Model，意味着组件可以在不同实现之间迁移；这是它敢称「最以标准为导向」的底气，也是长期风险的来源——标准仍在演进。
- **集成面决定落地速度**：NATS 做底座、20+ 工具集成、OCI 分发制品，这套组合让已有云原生技术栈可以增量引入，而不必推倒重来。
- **孵化不等于成熟**：多租户、标准对齐、更多语言支持仍在路线图上，生产环境的多租户隔离这类硬需求在大规模落地前还需要验证。
- 一句话概括：把 wasmCloud 理解为「Wasm 原生的分布式编排层」，比理解成「更快的容器」要准确得多。

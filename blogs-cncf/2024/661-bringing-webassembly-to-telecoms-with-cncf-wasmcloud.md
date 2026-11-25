# 把 WebAssembly 带进电信业：CNCF wasmCloud 的实践

> 原文标题：Bringing WebAssembly to telecoms with CNCF wasmCloud
> 原文链接：https://www.cncf.io/blog/2024/01/05/bringing-webassembly-to-telecoms-with-cncf-wasmcloud/
> 发布日期：2024-01-05

---

## 核心要点

- TM Forum 的 WebAssembly Canvas Catalyst 项目用 CNCF sandbox 项目 wasmCloud 重建了 ODA Canvas，把「ODA Component 部署在 Kubernetes 上」改成「ODA Component 跑成 Wasm actor」。
- 参与者是 4 家 CSP（Orange、Vodafone、Etisalat by e&、nbnCo）加 3 家 ISV（SigScale、Wavenet、Comviva），用例是一个 5G 核心网的融合计费系统（CCS）。
- 该用例共实现了 6 个 wasmCloud actor：Service Inventory、Product Inventory、Product Catalog，以及 3GPP 5G CCS 的 RF、ABMF、CHF。
- 关键性能论证在消息序列图上：REST 版本要多走 HTTP server/client provider 和外部网络，这段开销在原生 actor-to-actor 契约里完全消失。
- 给出的收益方向是 6 个：可移植性、安全性、能耗、响应性（微秒级实例化）、生命周期效率、边缘适用性；项目在 Digital Transformation Awards 上获得提名表彰。
- 结论是「容器之外还有一个世界」——组件可以在任意位置自由迁移，并被当作一等公民对待。

## 导读

电信运营商把 OSS/BSS 迁到 Kubernetes 是过去几年的大工程，但 Kubernetes 有两处结构性不适配：它很难下沉到基站、远端传感器这类 far-edge 设备，而且它并不能真正与技术栈无关。TM Forum 的 Catalyst 项目据此试了一条新路：把 ODA Component 抽象成 WebAssembly actor，用 wasmCloud 提供网络与存储能力，再用一个 5G 计费用例验证可行性。文章的重点不是性能数字，而是「组件之间怎么说话」这件事——把 REST 换成 Smithy 定义的原生契约，能省掉整条 HTTP 协议栈。

---

## 今天的电信业

很难找到比电信业经历过更多变革的行业。传统铜线网络让位于光纤，语音让位于基于 IP 的服务；在这个过程中，CSP（通信服务提供商）已经更像媒体机构，而不是过去的电话运营商。

近几年，CSP 在容器上投入巨大，尤其是 Kubernetes 编排，借此把单体架构改造成敏捷的微服务资产。投入尤其集中在运营与业务支撑系统（OSS/BSS）上，例如账户计费、管理与客服。Kubernetes 带来了巨大收益，但它也有局限。

CSP 最关心的是提升运营敏捷性与效率。运营高度分布式的 IT 资产既困难又昂贵，而 Kubernetes 很难下沉到 far-edge 设备（例如基站或远端传感器）。对 CSP 这样受高度监管的公司而言，排放也是重要考量；能耗同样如此，尤其是在边缘侧——电池与备电系统的成本在那里是关键因素。此外，Kubernetes 并不是完全技术无关的，而这正是这个行业越来越看重的一点。

为解决这些问题，一个由 CSP（Orange、Vodafone、Etisalat by e&、nbnCo）及其创新伙伴（SigScale、Wavenet、Comviva）组成的国际同行小组完成了一次成功的概念验证，把 WebAssembly 带进电信业。作为 [TM Forum 的 Catalyst 计划](https://www.tmforum.org/catalysts/projects/C23.0.601/webassembly-canvas)的一部分，他们选中了 [CNCF sandbox 项目 wasmCloud](https://wasmcloud.com/)——它提供了开放、可移植、轻量、低样板代码的应用开发环境。选中它，既是为了缓解运营效率问题，也是为了在 TM Forum 的托管管理平台 Canvas 上，构建一个完全技术无关的环境来管理单个软件单元，也就是 Open Digital Architecture（ODA）Component。

这项早期实验表明，WebAssembly 与 CNCF wasmCloud 能加速走向更加可互操作、更加组件化的架构，并展现出为电信业创造可观运营与财务效率的潜力。

## 拥抱开放数字架构

[TM Forum](https://www.tmforum.org/) 是电信标准机构，也是 OSS/BSS 技术用户与厂商的代表组织。该机构向会员提供技术指导与工具访问，同时托管着一份精选的 Open API 目录，对所有类型的 CSP 免费开放。

这些 API 支撑着 TM Forum 的核心参考模型——业务流程框架（[eTOM](https://www.tmforum.org/oda/business/process-framework-etom/)）与信息框架（[SID](https://www.tmforum.org/oda/information-systems/information-framework-sid/)）。所有创新都以支撑这两个核心框架为目标。今天 TM Forum 拥有 100 多个 API，它们共同构成了开放数字架构（ODA）。TM Forum 对它的描述是：

> “……一份标准化的云原生企业架构蓝图，覆盖行业内所有角色——从通信服务提供商（CSP），到供应商，再到系统集成商。”

## 组件即商品

为什么这很重要？ODA 及其底层全部 API，代表着向「单个软件单元（ODA Component）商品化」以及「完全组件化的服务构建方式」迈出的实质性一步。[ODA Canvas](https://www.tmforum.org/oda/deployment-runtime/oda-canvas/) 又向前走了一步：它超越了 ODA Component 的功能架构，指向一个 ODA Component 的入驻、部署与生命周期管理全部在托管环境中完成的愿景。

最初的计划就是把 ODA Canvas 完全建在 Kubernetes 上。但项目组在聚焦软件组件化的同时，也注意到 W3C Wasm WG 与 Bytecode Alliance 在构建 WebAssembly 组件模型与 WASI-Preview 2 上的进展。于是参与该 Catalyst 项目的 CSP 开始设想：Wasm 能否为在 Canvas 中托管与管理 ODA Component 提供一条更快、更高效的路径？

在 SigScale 创始人兼 CEO Vance Shipley 的带领下，TM Forum WebAssembly Canvas Catalyst 项目由 TM Forum 成员 Orange、Vodafone、Etisalat by e&、澳大利亚的 nbnCo，以及 OSS/BSS 创新者 SigScale、Wavenet、Comviva 共同完成。运营商给出的任务书很简单：

- 让 ODA Canvas 与 ODA Component 技术无关。
- 探索能否用 WebAssembly 与 CNCF wasmCloud 做到。
- 验证这条路径是否有潜力比 Kubernetes 更高效。

## 用 wasmCloud 构建 WebAssembly Canvas

WebAssembly Canvas 的构建前提是：它应当遵循 eTOM 与 SID 框架的边界，而不是被 Kubernetes 允许或不允许什么所定义。项目还希望证明基于服务的架构的价值。为此，团队设计了一个 5G 核心网融合计费系统（CCS）用例；这是一个集成项目，其中被拆解的 CCS 各功能与选定的 ODA Component 通过彼此之间传递的消息流来刻画。

ODA Component 通过 TM Forum 的 Open API（REST）集成。相比早期的容器方案，另一种做法是用 Smithy 编写服务契约，再用 wasmCloud 的 SDK 实现 actor-to-actor 接口。该 Catalyst 项目把两种方式都展示了出来，并突出说明了原生 wasmCloud 接口在保持 ODA 互操作性的同时带来的优势。

## 5G 核心网融合计费服务器（CCS）用例

以 Service Inventory 这个 ODA Component 为例，它的核心功能是提供 [TMF638 Open API](https://www.tmforum.org/resources/standard/tmf638-service-inventory-api-user-guide-v5-0-0/)，团队为此用 Smithy 编写了一份等价的服务契约。随后该 ODA Component 针对 wasmCloud 做了调优，并为两种接口分别实现 actor。Product Inventory 与 Product Catalog 两个 ODA Component 的 actor 也一并实现了。

团队还为拆解后的 3GPP 5G CCS 的各功能创建了 actor：

- Rating Function（RF，计费费率计算）
- Account Balance Management Function（ABMF，账户余额管理）
- Charging Function（CHF，计费）

该用例一共实现了 6 个 wasmCloud actor，其中包含 Service Inventory 这个 ODA Component 的两个版本。

每一个 ODA Component 以及 5G CCS，都被定义为应用部署，并用 wadm 做生命周期管理。

下图是这些 actor 在运行时是怎么串起来的——注意能力（网络、存储）不是链接进来的，而是由 provider 在运行时注入：

{{< figure src="/images/posts/cncf/661-bringing-webassembly-to-telecoms-with-cncf-wasmcloud/02-call-path.svg"
    caption="wasmCloud 上 ODA Component 的调用路径：外部请求经 HTTP provider 进入 Actor，Actor 通过 circuit 消息与其它 actor 通信，持久化交给 Redis provider。" >}}

### 为什么这很重要？

在这个模型里，Service Inventory 这个 ODA Component 使用 wasmCloud 的 HTTP server capability provider 暴露 TMF638 API，后端则用 Redis 键值存储做持久化。它是无状态、短暂的：请求一旦完成，实例就被销毁，因此整个过程轻量且资源高效。在展台演示中，团队可以拉起一个 shell 执行 curl 命令，把服务加入 inventory，然后返回一条 ID 分配正确的已创建服务。

接着，项目组又创建了另一个完全相同的 Service Inventory actor（Service Inventory A-A actor）：前端实现了原生契约，后端与原来那个一致，从而让两者可以互操作。CCS 的 RF actor 使用原生接口，其它用例则可以使用 Open API 版本的 ODA Component actor。

这意味着定义了两个不同的 actor：一个前端是 REST，另一个前端是原生契约；两者都用 Wadm 做生命周期管理，并在 wasmCloud 中和谐地同时运行、互相通信。在这个环境里，actor 以 circuit 的形式交换消息；HTTP server capability provider 负责暴露外部网络，并把应答路由回目标 actor。

ODA Canvas 已经在 wasmCloud 上实现，依靠 Wasm actor 与 capability provider 来组装 ODA Component。

> 💡 **译注**：为什么「能力注入」对电信场景特别关键？传统容器方案里，一个组件要访问 Redis，就得把 Redis 客户端库编进镜像；库有 CVE 就得重建、重扫、重发。wasmCloud 的 capability provider 把这层依赖挪到运行时，actor 里只留业务逻辑——这既缩小了攻击面（没有可被利用的第三方库），也让「业务逻辑不变就不必重新构建」成为可能，这是运营商维护上千个组件时真正省成本的地方。

## 现实世界的影响

这一切在现实世界里意味着什么？项目揭示了 WebAssembly Canvas 跑在 wasmCloud 上、对比 ODA Canvas 跑在 Kubernetes 上时，潜在的运营效率与性能收益。在下图中，可以看到原始 Canvas 造成的运营开销，以及 WebAssembly Canvas 如何剥掉这些复杂度与低效，得到无依赖、敏捷的应用管理。

在下面的消息序列图对比中，较大的黄色区段表示使用 REST API 的 ODA Canvas 的剖面，绿色区段表示 wasmCloud 中原生接口的剖面。为什么黄色区段比绿色大这么多？因为 REST API 需要 HTTP server 与 client capability provider 以及外部网络，随之带来碳排放、能耗成本、延迟与技术复杂度的上升；而 wasmCloud 把这些额外开销全部消除了。CSP 运营的资产规模足够大，无法忽视这笔开销——尤其是当存在一个可信、由社区支撑的解决方案时。

*原文图 3：黄色区段表示 actor 集成中 HTTP 协议栈带来的不必要开销，绿色区段表示最优模式——为 actor 提供的服务创建契约。*

把这两种剖面并排看，差异不在业务逻辑，而在两次调用之间究竟发生了多少件事：

{{< figure src="/images/posts/cncf/661-bringing-webassembly-to-telecoms-with-cncf-wasmcloud/01-rest-vs-native.svg"
    caption="REST 与原生契约两条集成路径的固定开销差异：多出来的 HTTP server/client provider 与外部网络，就是原文里黄色区段的来源。" >}}

项目证明 WebAssembly Canvas 显著比建在 Kubernetes 上的 ODA Canvas 更精简、更高效。据该 CSP 项目的推动者所说，WebAssembly 有潜力带来几项主要收益：

- **可移植性**：编译为 Wasm 的软件可以在任何地方运行，与 CPU 架构无关。
- **安全性**：CNCF wasmCloud 的进程运行在沙箱环境中，能力受到严格控制。
  - Wasm 通过免去导入库的需要，限制了应用攻击面；依赖在运行时才被注入。
- **能耗**：Wasm 应用栈更小，所需资源更少，并且可以被调度到更匹配可用硬件的位置，从而减少排放、节省能源。
- **响应性**：wasmCloud 中的短暂进程以微秒级实例化，支撑高性能的 serverless 应用架构。
- **高效的应用生命周期**：整体上需要维护的代码更少，只在业务逻辑演进时才更新。
- **边缘**：可以从基站到移动设备，在任何边缘上无缝运行。

这个成功的 TM Forum Catalyst 项目在近期的 Digital Transformation Awards 上获得提名表彰，并引起了业界许多 CSP 的兴趣。今天，这一领域的大部分工作仍聚焦在 VMware 与容器部署上。不过，本项目希望在高级边缘处探索 WebAssembly 与 wasmCloud，从而推动高效、可移植、安全的应用托管边界。通过在短时间内快速原型化开源的 ODA Component 与 Canvas，项目的目标是展示 WebAssembly 与 CNCF wasmCloud 在开放数字架构（ODA）语境下的潜力。

## 小结

随着我们迈入更可持续的时代，CSP 正寄望于技术，帮助自己履行降低碳足迹的责任。正如这个早期用例所示，WebAssembly 与 CNCF wasmCloud 提供了条件，可以大幅降低在分散地点构建与运行 ODA 组件的复杂度，并减少对昂贵、高耗能资源的依赖。最重要的是，它揭示了一个容器之外的世界：在那里，所有组件都可以自由迁移，并被当作一等公民对待。

\*[Catalyst 项目](https://www.tmforum.org/catalysts)是 TM Forum 年度行业盛会 Digital Transformation World 的主要特色。共有 55 个 Catalyst 项目，让 champion（CSP）与参与者（OSS/BSS 技术提供方）聚在一起，开展实验性、非商业、由用户定义的项目。

---

## 总结

- **这个项目的真正命题不是「Wasm 比容器快」，而是「组件契约可以脱离传输层」**。同一段业务逻辑，用 REST 暴露给外部，用原生契约在内部互联，两种接口可以并存——这是 Wasm 组件模型在电信场景里最实际的用法。
- **省掉的不是计算，而是协议栈**。黄色与绿色区段的差异来自 HTTP server/client provider、外部网络、序列化与连接管理这一整套固定开销；对高频内部调用来说，这部分才是可压缩的边际成本。
- **边缘是这条路径的动机所在**。Kubernetes 下沉到基站、远端传感器的成本（内存占用、电池、备电）是刚性约束，微秒级实例化与更小的运行时才能对上这类硬件的预算。
- **代价是生态迁移**。wasmCloud 上的 ODA Component 需要重新用 Smithy 写契约、重新实现 actor；文章没有给出迁移成本，只给出了运行时的收益，评估时要自己补上这一块。
- 一句话：WebAssembly Canvas 现阶段是一个可信的概念验证，而不是可以直接替换 Kubernetes 的生产方案——它证明的是方向，不是成熟度。

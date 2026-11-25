# 欢迎 CoHDI 加入 CNCF：把 Kubernetes 推进到可组合解耦基础设施

> 原文标题：Welcome CoHDI to the CNCF: Evolving Kubernetes into composable disaggregated infrastructures
> 原文链接：https://www.cncf.io/blog/2026/07/28/welcome-cohdi-to-the-cncf-evolving-kubernetes-into-composable-disaggregated-infrastructures/
> 发布日期：2026-07-28
> 原文作者：Hyde Sugiyama（Red Hat）、Naoki Oguchi（FSAS Technology）、Jin Hase（Fujitsu）、Michele Gazzetti（IBM Research）、Masaharu Kanda（NTT）

---

## 核心要点

- CoHDI（Composable Hardware in Disaggregated Infrastructure，读作 "Cody"）于 2025 年 3 月由 Red Hat、FSAS、Fujitsu、IBM Research 与 NTT 联合发起，前身是 InfraDDS，现已正式成为 CNCF Sandbox 项目。
- 它解决的问题是：在 Kubernetes 节点上通过 Dynamic Resource Allocation（DRA）实现 PCIe 设备的主机级动态挂载与卸载，让 GPU 等可组合硬件在节点之间真正流动起来。
- 组件只有三个：`Composable-DRA-Driver`、`Dynamic-Device-Scaler`、`Composable Resource Operator`，前者把 CoHDI manager 管理的资源暴露为 DRA 的 `ResourceSlice`。
- 关键收益是「不重启操作系统就能加热插设备」：`Dynamic-Device-Scaler` 依据 Pod 请求增删设备，`Composable Resource Operator` 调用 CoHDI manager 的外部 API 完成挂载/卸载。
- 典型场景是 PD 分离的 LLM 推理（Prefill 计算密集、Decode 访存密集，资源画像不同）与 Agentic AI 的分阶段资源需求，最终指向更高的能效。
- 该项目与 SIG Node、SIG Autoscaling、SIG Scheduling 协作，是 NTT IOWN Data-Centric Infrastructure 在单节点弹性伸缩方向上的功能子集。

## 导读

GPU 池化这件事，过去多半停在「把卡插在同一台机器里，再用调度器分配」。CoHDI 想得更彻底：把 PCIe 设备从「焊在节点上」变成「按需接在节点上」，让 Kubernetes 的 DRA 框架来编排这个动作。这对 PD 分离的 LLM 推理尤其关键——prefill 阶段吃算力、decode 阶段吃显存带宽，两段负载的最优硬件配比不同，而传统静态节点划分无法跟随阶段变化。本文交代 CoHDI 的出身、三个组件的分工、它与 Kubernetes 各 SIG 的接口位置，以及它为什么被放进 CNCF Sandbox。

---

我们非常高兴地宣布，CoHDI 已被正式接纳为云原生计算基金会（CNCF）的 Sandbox 项目！

进入 CNCF Sandbox 是 CoHDI 发展历程中的一个重要里程碑。我们要感谢 CNCF 技术监督委员会（TOC）在整个过程中给予的宝贵指导与支持，当然也要感谢我们的团队与社区——你们的贡献是促成此事的关键。

CoHDI 于 2025 年 3 月由 Red Hat、FSAS、Fujitsu、IBM Research 与 NTT 联合发起（原名 InfraDDS），创立目标是为下一代架构培育一个社区驱动、基于标准的生态：面向 Kubernetes 节点的可组合硬件解耦基础设施（Composable Hardware in Disaggregated Infrastructure，CoHDI，读作 "Cody"）。CoHDI 让可组合解耦基础设施中的 Kubernetes 节点能够通过 Dynamic Resource Allocation（DRA）在主机层动态挂载与卸载 PCIe 设备，从而在各种用例中实现灵活、高效的资源分配。举例来说，在采用 Prefill/Decode 分离的 LLM 推理中，它能够适配 prefill 阶段（计算密集）与 decode 阶段（访存密集）各自不同的资源需求；同样，在 Agentic AI 工作流中，它能动态适配每个运行阶段变化的资源需求。最终，CoHDI 在推动高能效、可持续运营方面具备很大潜力。

*「作为 NTT IOWN Data-Centric Infrastructure（DCI）面向单计算节点 scale-up/scale-down 的功能子集，我们相信 CoHDI 软件能够在多厂商的可组合解耦基础设施中，架起 Kubernetes 驱动的云原生运维与硬件创新之间的桥梁。围绕可持续计算硬件系统运维的开放协作，是构建 AI 时代灵活、面向未来基础设施的关键。我们很自豪能通过为 CoHDI 生态做贡献来支持这一努力。」*

*—— Shintaro Mizuno，NTT 软件创新中心副总裁*

## CoHDI 为 CNCF 版图带来了什么

CoHDI 软件套件旨在弥合传统硬件边界与云原生编排之间的鸿沟。它直接对接 Kubernetes 的 Dynamic Resource Allocation（DRA），并与 SIG Node、SIG Autoscaling、SIG Scheduling 协作，通过三个核心组件无缝管理解耦资源：

- **Composable-DRA-Driver**

  与 Dynamic-Device-Scaler 配合工作的组件，用于依据 Pod 请求实现动态设备伸缩。它充当 Kubernetes 与面向可组合解耦基础设施的 CoHDI manager 之间的桥梁，把 CoHDI manager 管理的可用资源以 `ResourceSlice` 的形式暴露在 Kubernetes DRA 框架中。

- **Dynamic-Device-Scaler**

  与 Composable-DRA-Driver 协同工作的组件，依据 Pod 请求实现动态设备伸缩（增加与移除），且不需要重启操作系统。

- **Composable Resource Operator**

  一个 Kubernetes operator，借助面向可组合解耦基础设施的 CoHDI manager 的外部 API，把可组合硬件资源（例如 GPU）动态挂载到集群节点或从节点卸载。

下图是三个组件与 Kubernetes DRA 框架、CoHDI manager 之间的位置关系：

{{< figure src="/images/posts/cncf/1558-welcome-cohdi-to-the-cncf-evolving-kubernetes-into-composable-disaggregated-infrastructures/01-components.svg"
    caption="Driver 把硬件暴露成 ResourceSlice 供 DRA 调度，Scaler 依 Pod 请求增删设备，Operator 通过 CoHDI manager 的外部 API 真正执行 PCIe 挂载/卸载。" >}}

> 💡 **译注**：为什么一定要走 DRA 而不是 device plugin？device plugin 的模型是「节点上有什么就上报什么」，设备集合在 kubelet 启动后基本静态，扩容只能靠重启或改节点规格。DRA 把「资源申请」变成结构化、可参数化的对象（`ResourceClaim`），调度器可以在绑定前做更细的判断，这才留出了「先决定要哪块卡、再让卡出现在这个节点上」的空间。CoHDI 三个组件的分工，本质上就是把这条「先申请、后接入」的链路补齐。

## 参与进来：沿着「铺好的路」走

欢迎加入 CNCF，CoHDI！我们期待一起构建可组合解耦基础设施的未来。

我们邀请开发者、平台工程师与研究者加入我们，共同塑造面向 Kubernetes 的开放可组合解耦基础设施的未来。

欢迎通过 [CNCF Slack](https://cloud-native.slack.com/messages/#cohdi) 或 [GitHub](https://github.com/cohdi) 联系我们，任何反馈、增强需求或用例讨论都可以提。

---

## 总结

- **定位是「硬件层的动态编排」而非新的调度器**：CoHDI 复用 Kubernetes 既有的 DRA 与调度链路，把自己放在「设备如何出现」这一段，而不是抢调度决策的位置。
- **三组件职责清晰**：Driver 负责「暴露」（ResourceSlice），Scaler 负责「增减」（按 Pod 请求、免重启），Operator 负责「执行」（调 CoHDI manager 的外部 API 做挂载/卸载）。
- **价值随负载异构度上升**：PD 分离推理与 Agentic AI 的分阶段负载，是静态节点配置最难覆盖的场景，也是 CoHDI 收益最直接的地方。
- **Sandbox 阶段意味着接口还会变**：`ResourceSlice`、`ResourceClaim` 的语义在 DRA 上游仍在演进，生产采用前要盯住 Kubernetes 版本与 DRA API 的对应关系。
- **能效是隐含的主线**：把闲置设备从节点上摘下来、给真正需要的阶段接上去，比在每台机器上都配满 GPU 更接近可持续运营。

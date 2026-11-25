# OpenYurt 晋级 CNCF 孵化项目

> 原文标题：OpenYurt Becomes a CNCF Incubating Project
> 原文链接：https://www.cncf.io/blog/2025/07/02/openyurt-becomes-a-cncf-incubating-project/
> 发布日期：2025-07-02

---

## 核心要点

- CNCF TOC 投票通过，OpenYurt 从 Sandbox 晋级为孵化（Incubating）项目；它于 2020 年 5 月由阿里云开源，2020 年 9 月进入 CNCF Sandbox。
- 项目维护者从 3 人扩展到 9 人，来自 Microsoft、Alibaba、VMware、Intel、浪潮、深信服、同济大学等组织。
- 五年间积累 1.8k GitHub Stars、170 位贡献者、1581 个 PR 与 785 个 issue 已关闭、33 个版本，2022 年 9 月发布稳定的 v1.0。
- 技术路线是「扩展而非替换 Kubernetes」：保持 API 完全兼容、厂商中立，把云边协同能力做成 Yurt-Manager、YurtHub、Raven、Yurt-IoT-Dock 四个模块。
- 2025 路线图包含支持 Kubernetes v1.32、跨节点池的网络诊断与请求复用、把 Raven 网络层并入主仓库、支持 EdgeX v4.0。

## 导读

云原生这套东西在数据中心里跑得很好，但一旦把节点推到网络不可靠、甚至会长时间断连的边缘现场，原生 Kubernetes 的假设就站不住了。OpenYurt 的答案是「不动 Kubernetes 本体，只在边缘侧加一层」，这次它凭这条路拿到了 CNCF 孵化席位。本文交代了项目定位、四年演进、四个核心组件的职责，以及 2025 年的路线图。读完你能判断它和你熟悉的 KubeEdge、k3s 这类方案在取舍上有什么不同，也能理解为什么 TOC 特别强调「扩展而非替换」。

---

云原生计算基金会（CNCF）技术监督委员会（TOC）已投票通过，接受 **OpenYurt** 成为孵化（incubating）项目。OpenYurt 加入了一个不断壮大的技术生态，这些技术专门处理云原生基础设施在边缘场景下遇到的真实挑战。

### **OpenYurt 是什么？**

OpenYurt 是一个 Kubernetes 原生的平台，专为**云边协同编排**（cloud-edge orchestration）而打造。它最初由**阿里云于 2020 年 5 月开源**，让开发者和运维人员能够以与云上部署完全一致的方式去管理边缘应用。它应对的常见问题包括：

- 云边网络断开或不可靠
- 边缘自治
- 地域感知的部署
- 边缘设备管理

最重要的是，OpenYurt 保持了与 Kubernetes API 的完全兼容，厂商中立，并且强调简单与易用。

下图示意四个核心组件在云、边、设备三层的分工：

{{< figure src="/images/posts/cncf/1236-openyurt-becomes-a-cncf-incubating-project/01-cloud-edge.svg"
    caption="OpenYurt 的云边组件分工：Yurt-Manager 在云侧以 controller 与 webhook 提供多地域管理与工作负载更新，YurtHub 以 sidecar 形式守在边缘节点维持自治，Yurt-IoT-Dock 对接 EdgeX Foundry 做声明式设备管理；Raven 负责跨地域组网。" >}}

### **关键里程碑与生态增长**

自 **2020 年 9 月**加入 CNCF Sandbox 以来，OpenYurt 稳步成熟：

- 维护者数量从 3 人扩展到 9 人，分别来自 **Microsoft、Alibaba、VMware、Intel、浪潮（Inspur）、深信服（Sangfor）、同济大学**等组织，以及独立贡献者。
- 不断增长的 [ADOPTERS.md](https://github.com/openyurtio/openyurt/blob/master/ADOPTERS.md) 文件记录了在生产与开发环境中的真实使用情况。
- 新增了若干重要特性，包括：
  - **设备管理**（Device Management）
  - **多地域资源与工作负载管理**
  - **节点池流量闭合**（Node Pool Traffic Closure）
  - **跨地域通信**
  - **节点级 / 节点池级的流量复制**
- 在**节点自治**、部署工具链、社区文档和用户界面方面的增强，让这个平台更易上手、更接近生产可用。

### **与云原生生态的集成**

OpenYurt 能与众多 CNCF 项目无缝衔接，包括：

- **Kubernetes** —— OpenYurt 编排模型的基础
- **Helm** —— 用于部署云侧控制器
- **WasmEdge** —— 通过 WebAssembly 承载轻量工作负载
- **KinD** —— 用于本地测试与 GitHub Actions 集成
- **Prometheus** —— 用于指标采集与可观测性

### **技术组件**

OpenYurt 的架构包含以下几个关键模块：

- **Yurt-Manager**：一组 controller 与 webhook，把云边协同能力引入 Kubernetes，涵盖工作负载更新与多地域管理。
- **YurtHub**：运行在边缘节点上的 sidecar，即使在断连场景下也能保证自治与高效通信。
- **Raven**：让分布式环境中的跨地域组网与 Pod 到 Pod 通信成为可能。
- **Yurt-IoT-Dock**：与 EdgeX Foundry 等 IoT 平台对接的集成层，用于支持声明式设备管理。

> 💡 **译注**：为什么边缘节点需要一个 YurtHub sidecar，而不是让 kubelet 直接连云上的 apiserver？因为原生 Kubernetes 的节点是「无状态客户端」——kubelet、kube-proxy、CNI 全部依赖持续可达的 apiserver。一旦云边链路抖动或中断，kubelet 会开始驱逐 Pod、服务端点信息停止更新，业务跟着一起挂。YurtHub 在这条链路上插了一层「本地缓存 + 本地代理」：断连期间 kubelet 读到的是最后一次同步的 API 快照，写入则先落本地队列，等网络恢复再回传。代价是这里的缓存必须是最终一致的，所以边缘侧看到的状态天然有延迟，业务不能用它做强一致判断。

### **社区数据**

- **1.8k GitHub Stars**
- **170 位贡献者**，分布在不同组织与地区
- **1581 个 pull request 与 785 个 issue** 已关闭
- **33 个版本**，其中包括 2022 年 9 月发布的稳定版 **v1.0**

### **维护者视角**

「它已经演进成一个云到边的框架，架构设计得很漂亮，能帮助开发者高效地构建、部署和扩缩应用。我们看到从初创公司到大型运营商的采纳，也形成了一个活跃、迭代很快的社区。看到 OpenYurt 成长为下一波 AI 驱动的云边应用的基础，我非常兴奋。」

—— **Shaoqiang Chen**，OpenYurt 维护者

### **来自 TOC 的评价**

「OpenYurt 很好地融入了云原生全景，为 IoT、工业自动化这类边缘环境补上了关键能力。它选择扩展而不是替换 Kubernetes，这个思路让它在真实部署中易于上手、切实可用。我很高兴能支持它继续成长。」

—— *CNCF TOC 赞助人（TOC Sponsor）*

### **展望未来**

**OpenYurt 2025 年的路线图**包括：

- 支持 Kubernetes v1.32
- 跨节点池的网络诊断与请求复用
- 把 Raven 网络层合并进核心仓库
- 支持 **EdgeX v4.0**，以及可扩展的本地 Kubernetes 部署

作为 CNCF 孵化项目，OpenYurt 现在与 **OpenTelemetry、KubeVirt、Knative、Kyverno、cert-manager** 等技术并列，共同解决云原生基础设施中的关键问题。

我们期待看到 OpenYurt 在 CNCF 社区的支持下，继续推动边缘计算格局的演进。

了解更多：https://www.cncf.io/projects/openyurt

---

## 总结

- **晋级路径清晰**：2020 年 5 月开源 → 2020 年 9 月进 Sandbox → 2022 年 9 月发 v1.0 → 2025 年 7 月进孵化，五年走完一个 CNCF 项目的标准成长曲线。
- **技术取舍是「不碰 Kubernetes 本体」**：全部能力以 Yurt-Manager、YurtHub、Raven、Yurt-IoT-Dock 的形式外挂，因此升级 Kubernetes 版本时不必等 OpenYurt 跟进改 API，这也是 TOC 特别认可的一点。
- **四个组件对应四类问题**：云侧编排（Yurt-Manager）、边缘断连自治（YurtHub）、跨地域组网（Raven）、设备接入（Yurt-IoT-Dock）——排查故障时先定位问题落在哪一层。
- **落地信号来自 ADOPTERS.md 与社区数字**，而不是功能列表；评估是否采用时，优先看与自己场景相近的采纳者，而不是看 star 数。
- **2025 年最值得关注的是 Raven 并入主仓库**：这意味着跨地域组网从「可选附加组件」变成核心能力，部署形态会随之简化。

一句话概括：OpenYurt 用「扩展而非替换」换来了与 Kubernetes 生态的零摩擦，代价是边缘侧必须接受 YurtHub 带来的状态最终一致性。

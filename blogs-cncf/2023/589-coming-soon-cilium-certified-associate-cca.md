# 即将发布！Cilium Certified Associate（CCA）认证

> 原文标题：Coming soon! Cilium Certified Associate (CCA)
> 原文链接：https://www.cncf.io/blog/2023/11/06/coming-soon-cilium-certified-associate-cca/
> 发布日期：2023-11-06

---

## 核心要点

- CNCF 与 Linux Foundation 培训与认证部门联合推出 **CCA（Cilium Certified Associate）**认证，八个考试域权重为：架构 20%、网络策略 18%、服务网格 16%、网络可观测性 10%、安装与配置 10%、Cluster Mesh 10%、eBPF 10%、BGP 与外部网络 6%。
- 认证落点是 Cilium 的三项能力：高级网络、安全与可观测性——在容器化应用之间提供深度可见性与细粒度流量控制。
- 官方判断 Kubernetes 与云原生技能的高需求「至少还会持续十年」，持证者更容易被雇主识别。
- 目标人群是平台工程师与云工程师，且**必须已有 Kubernetes 基础**；持 KCNA、CKA 或 CKAD 的人是最理想候选。
- 发布时考试仍在开发中，可先登记等待正式开放通知。

## 导读

这是 Cilium 认证的发布公告。CCA 把 Cilium 的知识面切成八块，从架构（20%）到 BGP 与外部网络（6%），权重分布本身就是一份复习路线图：先建立「Cilium 在数据面上是怎么替代 iptables 的」这个架构认知，再逐层补策略、服务网格与可观测性。文章同时给出了准入门槛——没有 Kubernetes 基础不适合直接考，官方更推荐先拿 KCNA / CKA / CKAD。读完你能判断自己该不该现在报名，以及八块知识里哪几块最吃时间。

---

[云原生计算基金会（CNCF）](https://www.cncf.io/)与 [Linux Foundation 培训与认证](https://training.linuxfoundation.org/)今日宣布推出新的 [**Cilium Certified Associate（CCA）**](https://training.linuxfoundation.org/certification/cilium-certified-administrator-cca/) 认证。Cilium 提供高级的网络、安全与可观测性服务，既增强了容器化应用之间的通信，又对网络流量提供深度可见性与细粒度控制。

> 💡 **译注**：为什么 Cilium 值得单独立一张认证，而网络插件那么多？关键在于 eBPF：Cilium 把网络转发、策略执行与流量观测下沉到内核的 eBPF 程序里，绕开了 kube-proxy 那套 iptables/IPVS 规则链，因此在规模变大时规则数量不会线性膨胀，也能同时输出 L3/L4 策略决策与 L7 协议可见性。这也解释了考纲里为什么把 eBPF 单独列为 10%——不理解 eBPF 在数据面上的位置，就理解不了 Cilium 为什么能做到低开销与细粒度。而架构域占 20%，是因为排查问题时最先要回答的永远是「这个包在 Cilium 的哪一跳被处理、在哪儿被丢」。

具备 Kubernetes 与云原生技能的 IT 从业者，预计至少在未来十年内仍将处于高需求状态。拿到 CCA 认证的人，会在雇主面前更显突出。

“Cilium 与 eBPF 技术栈是非常强大的技术，正在塑造云原生网络与可观测性的未来。有了 CCA 认证，开发者可以正式展示自己使用 Cilium 的熟练程度，雇主也能更容易地招到适合这份工作的开发者。”CNCF CTO Chris Aniszczyk 表示。

该认证面向平台工程师与云工程师设计，通过的考生需要具备 Kubernetes 知识。已经取得 Linux Foundation 的 Kubernetes and Cloud Native Associate（KCNA）认证、Certified Kubernetes Administrator（CKA）认证或 Certified Kubernetes Application Developer（CKAD）认证的人，是最理想的候选者。

[**Cilium Certified Associate（CCA）**](https://training.linuxfoundation.org/certification/cilium-certified-administrator-cca/) 认证将测试以下领域：

- 架构（Architecture）：20%
- 网络策略（Network Policy）：18%
- 服务网格（Service Mesh）：16%
- 网络可观测性（Network Observability）：10%
- 安装与配置（Installation and Configuration）：10%
- Cluster Mesh：10%
- eBPF：10%
- BGP 与外部网络（BGP and External Networking）：6%

该认证考试目前仍在开发中。有兴趣的 Kubernetes 从业者可以在这里登记，以便考试正式开放时收到通知。

[**立即登记**](https://training.linuxfoundation.org/certification/cilium-certified-administrator-cca/)**，第一时间获知 CCA 开放消息！**

---

## 总结

- CCA 的权重排序说明了官方认定的能力主干：**架构（20%）> 网络策略（18%）> 服务网格（16%）**，三者合计 54%，其余五项是外围与场景化能力。
- 架构与策略的高权重对应 Cilium 的实际使用方式——绝大多数生产问题都发生在「流量走向判断」与「策略为什么没生效」上，而不是安装层面。
- Cluster Mesh 与 BGP 各占 10% 与 6%，提示这是多集群互联与集群外网络的高级场景，初学阶段可后置。
- 官方明确设了门槛：先有 Kubernetes 基础，最好先过 KCNA / CKA / CKAD，否则会卡在「不知道 Cilium 在解决谁的痛点」。
- 一句话概括：CCA 考的是「Cilium 数据面架构 + 策略语义」，eBPF 是理解这两者的底层钥匙，而非独立背诵项。

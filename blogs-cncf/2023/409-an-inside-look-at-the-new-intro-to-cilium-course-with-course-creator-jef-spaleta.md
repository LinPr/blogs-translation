# 走近新课「Cilium 入门」：对话课程作者 Jef Spaleta

> 原文标题：An inside look at the new Intro to Cilium course with course creator, Jef Spaleta!
> 原文链接：https://www.cncf.io/blog/2023/05/24/an-inside-look-at-the-new-intro-to-cilium-course-with-course-creator-jef-spaleta/
> 发布日期：2023-05-24

---

## 核心要点

- Linux Foundation Training & Certification 的免费课程 **Intro to Cilium（LFS146x）** 已正式开放，课程作者是 Jef Spaleta。
- 课程按 Cilium 的三大用例组织：用 Cilium 做 Kubernetes 集群的 CNI 网络、用 Hubble 排查集群内网络问题、用 Cilium Network Policy 保护 Pod 间通信。
- 目标人群是**准备把 Kubernetes 用于生产**的人：Cilium 作为 CNI 提供基础网络，真正的价值要到云规模、工作负载多样化之后才显现。
- Jef 认为提前学会 Cilium，能在环境规模与复杂度增长时更从容地处理网络挑战。
- 他关注的方向包括 Cluster Mesh、Cilium Service Mesh、对 Kubernetes Gateway API 的支持，以及把 VM 等外部工作负载纳入统一网络；此外他认为 **Tetragon** 可能在几年内改变安全领域。
- 课程发布的时间点与 Cilium 申请 CNCF 毕业（graduation）同步。

## 导读

这是一篇课程发布访谈，形式是问答：Linux Foundation 问了七个问题，Cilium 课程作者 Jef Spaleta 逐一作答。内容不涉及技术细节，价值在于两份判断：一是这门课适合谁、学完能做什么；二是 Cilium 项目维护者眼中的路线图——哪些能力已经成熟到可以进课程，哪些还在路上。如果你正在评估要不要花时间学 Cilium，或者想知道 Cilium 在 eBPF 之外还押注了什么，这两份判断比课程大纲本身更有参考价值。

---

### **这门免费课程现已正式开放**

我们很高兴地宣布，Linux Foundation Training & Certification 的免费课程 [Intro to Cilium](https://training.linuxfoundation.org/blog/new-course-introduction-to-cilium-lfs146x/) 现已广泛开放。我们和 [Jef Spaleta](https://github.com/jspaleta) 坐下来聊了聊，进一步了解 Cilium 项目、这门课为什么被做出来，以及谁应该来学。

**问：能先说说 Cilium 是什么吗？**

**Jef：**Cilium 是一个开源的云原生网络、可观测性与安全解决方案，由革命性的内核技术 eBPF 驱动。

**问：你为什么要做这门课？**

**Jef：**在分布式计算的世界里，网络已经成为把一切连接起来的关键平台组件。从项目周边的热度就能看出这种重要性。Cilium 是 CNCF 里迭代最快的项目之一，也是每一家主流云厂商 Kubernetes 产品的默认网络方案。我们做这门课，是希望学习者能以平易的方式了解 Cilium 在他们云原生部署中的价值。Cilium 已经成为云平台的标准组件，学习者在业界遇到它时，应当知道它能带来什么。

**问：你认为谁从这门课里受益最多？**

**Jef：**我认为打算把 Kubernetes 用到生产部署的人受益最多。Cilium 作为 Kubernetes CNI 提供基础网络能力，但它的特性真正开始发光，是在你拥有云规模部署、工作负载多样化之后。在你的 Kubernetes 部署达到云规模之前就学会 Cilium 如何工作，能让你占据先手，在环境规模与复杂度增长时优雅地处理随之而来的网络挑战。

> 💡 **译注**：这里说的「先手」有很具体的工程含义。CNI 的选择在集群创建时就要定下来，之后更换意味着重建网络平面、重新验证所有 NetworkPolicy 与流量路径。所以 Cilium 的真正成本不在安装，而在**迁移**；这也是为什么课程把目标人群定在「还没上生产」的团队——这时候学习的边际收益最高，切换成本最低。

**问：你希望学生从这门课里带走的最重要的三件事是什么？**

**Jef：**Cilium 有太多出色的特性，真要缩到三条很难，但如果必须选，我会把它们对应到 Cilium 的主要用例上，让每个方向都能上手：

1. 网络：在 Kubernetes 集群中提供网络能力
2. 可观测性：如何使用 Cilium 的 Hubble 可观测性工具排查集群内的网络问题
3. 安全：如何使用 Cilium network policy 保护 Kubernetes 集群内 Pod 到 Pod 的通信

**问：你如何看待 Cilium 项目未来几年的发展？**

**Jef：**Cilium 已经成为云原生平台的标准组成部分，并且拥有一套很好的特性来支撑网络、可观测性与安全方面的众多用例。随着拥有复杂云规模部署的最终用户越来越多，我很期待听到更多他们如何利用 Cluster Mesh 和 Cilium Service Mesh 这类高级能力的故事。我尤其兴奋的是正在进行中的两件事：让 Cilium 支持 Kubernetes Gateway API，以及把 VM 这类外部工作负载纳入一套横跨 Kubernetes 与非容器化工作负载的通用 Cilium 网络基础设施。我认为 Tetragon 也有望在未来几年改变安全领域。也许不久之后你会看到我回来再开一门关于安全可观测性与运行时强制的后续课程。

**问：Cilium 在云原生生态里扮演什么角色？**

**Jef：**我认为 Cilium 项目真正倡导的理念，是用 eBPF 高效解决「弹性容器服务基础设施规模化」带来的网络挑战。这一点非常重要：高效地扩到云规模很难，而容器的动态特性会和传统 Linux 网络栈的部分设计发生冲突，不用 eBPF 很难高效解决。我认为 Cilium 项目的贡献者确实在推动一个对云原生容器平台真正合理的网络方案。

**问：你认为云原生生态为什么现在需要这门课？**

**Jef：**既然 Cilium 已经申请 CNCF 毕业，现在正是推出一门配套课程的好时机，聚焦 Cilium 为 Kubernetes 带来的成熟网络连接、可观测性与安全能力。

**问：学生学完课程后，可以去哪里继续深入？**

**Jef：**[加入 Cilium 社区](https://cilium.io/get-involved/)，然后去看 [Cilium 入门文档](https://docs.cilium.io/en/stable/)，这是最好的两个选择。这门课聚焦 Cilium 最成熟的能力，但 Cilium 项目文档里也有针对较新特性的教程和指南。

[现在报名](https://www.edx.org/course/introduction-to-cilium)这门课吧！

---

## 总结

- **这是一篇课程公告 + 作者访谈，不含技术细节**。真正有信息量的是「课程覆盖什么」和「项目在往哪走」这两部分，其余是发布话术。
- **课程的三条主线就是 Cilium 的三个卖点**：CNI 网络、Hubble 可观测性、Network Policy 安全。想快速判断要不要学，看这三条是否对应你当前的痛点即可。
- **学习时机比学习深度更重要**。作者的建议很明确：在生产落地之前学，因为 CNI 更换成本高，而提前理解能在规模增长时少走弯路。
- **路线图信号值得记下**：Gateway API 支持、把 VM 纳入统一网络、Tetragon 带来的运行时安全，这三件事在 2023 年时都还在推进中。
- **课程与文档是互补关系**。课程只覆盖最成熟的能力，新特性要看项目文档，不要把课程当作 Cilium 能力的全集。

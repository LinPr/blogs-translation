# 专访 Cilium 认证助理（CCA）认证的创建者

> 原文标题：Interview with Cilium Certified Associate Certification (CCA) creator
> 原文链接：https://www.cncf.io/blog/2024/10/15/interview-with-cilium-certified-associate-certification-cca-creator/
> 发布日期：2024-10-15

---

## 核心要点

- CCA 是 Linux Foundation 面向 Cilium 的**入门级认证**，考试形式为 **90 分钟多选题**，覆盖架构、网络策略、Service Mesh、安装与配置等主题。
- 认证由 Isovalent 与来自 Microsoft、Accenture、Datadog、Solo.io、Conoa 等公司的 Cilium 专家共同打造，不是单一厂商的自制考试。
- Cilium 是 CNCF 云原生网络类别里**唯一处于 Graduated（毕业）阶段**的项目，并被 AWS、Azure、Google 用于支撑其 Kubernetes 服务与发行版。
- 作者判断不会出现通用的"CKN"网络认证——因为 CNI 选型本身是 plug'n'play 的，选项太多；CCA 是最接近"CKN"的那一门。
- 备考推荐路径：官方 Study Guide → Isovalent YouTube 频道 → **30 多个免费在线实验**，实验是三者中最有效的。
- 作者希望未来形成多级认证体系，在 CCA 之后推出专家级动手考试。

## 导读

Nico Vibert 是 Isovalent（已被 Cisco 收购）的 Senior Staff Technical Marketing Engineer，也是 Cilium Certified Associate（CCA）认证的创建者之一。这篇访谈回答了一个具体问题：在一个"网络认证"看似不可能存在的生态里，为什么 Cilium 值得单独设一门考试。他谈了自己如何把 Kubernetes 网络这个令人畏惧的话题讲得可接近、Cilium 为什么成了事实标准、CCA 考什么，以及一条从零到通过的最短路径。如果你正在犹豫要不要考、或者考完 CKA/CKAD 之后往哪走，这篇能给出判断依据。

---

### *跟随 CCA 的创建者之一 Nico Vibert 了解这门认证*

Nico Vibert 是 Cisco 旗下 Isovalent 的 Senior Staff Technical Marketing Engineer，也是 [Cilium 认证助理（Cilium Certified Associate Certification，CCA）](https://www.cncf.io/training/certification/cca/)的创建者之一。Nico 是资深的云与网络技术专家，在行业内拥有超过 18 年经验。他热衷于通过创新技术帮助客户实现业务战略成功。我们与 Nico 聊了他的工作、Cilium 及其在 Kubernetes 生态中的重要性、CCA 考试与备考方式，以及拿到认证的收益。

### **聊聊你的工作内容：**

我的官方头衔 Senior Staff Technical Marketing Engineer 念起来挺费劲。简单说，我的职责是让 Kubernetes 网络——一个对很多人来说很有压迫感的话题——变得稍微可接近一点。

考虑到大家喜欢的学习方式不同，我会用多种方式来教与讲：博客文章、书籍、视频、在线实验、社交媒体、会议和在线工作坊等等。

Isovalent 由 Cilium（最流行的云原生网络平台）的创建者创立，之后被网络巨头 Cisco 收购，所以我有机会与网络领域最聪明的头脑共事。能以此为生，我深感幸运。

### **Cilium 是什么？**

Cilium 是一套云原生网络、安全与可观测性解决方案，由一项革命性技术 eBPF 驱动。过去几年里，Cilium 已成为 Kubernetes 事实上的网络平台。AWS、Azure、Google 等都已采用它来支撑其 Kubernetes 服务与发行版；它的采用范围之广，使其成为 CNCF 云原生网络类别中唯一处于"Graduated"阶段的平台。

每当你在 Kubernetes 中遇到网络难题，很可能都会考虑用 Cilium 来解决。

> 💡 **译注**：Cilium 之所以能取代 kube-proxy 那套 iptables/IPVS 转发，关键在于 eBPF 让数据包处理可以在内核里按需编程，而不必为每条 Service 规则生成链式规则表。这也是它在数千节点规模下仍能保持转发性能与可观测性的原因——"网络插件"和"网络数据面"在这里其实是同一件事。

### **Cilium 认证助理（CCA）是什么？**

它是 Linux Foundation 为 Cilium 设立的入门级认证。CCA 认证是与 Isovalent 以及来自全行业的 Cilium 专家合作构建的，参与公司包括 Microsoft、Accenture、Datadog、Solo.io、Conoa 等。CCA 是一场 90 分钟的多选题考试，覆盖 Cilium 与 Kubernetes 网络相关主题，例如架构、网络策略、Service Mesh、安装与配置。未来我希望我们能形成多级认证路径，在 CCA 之后推出专家级动手考试。但我建议大家都先从 CCA 开始。

### **工程师为什么要为 CCA 做准备？**

当你去看 [CNCF 认证列表](https://www.cncf.io/training/certification/)时会发现，像 [CKA](https://www.cncf.io/training/certification/cka/) 和 [CKAD](https://www.cncf.io/training/certification/ckad/) 这些已经成熟的认证覆盖面相当宽。唯一的"Specialist"（专家）级认证是 [Certified Kubernetes Security Specialist（CKS）](https://www.cncf.io/training/certification/cks/)。

如果你对网络感兴趣，可能会想：会不会出现一门专注网络的"CKN"？我认为不太可能——Kubernetes 的网络模型是 plug'n'play 的，需要你（平台工程师与架构师）决定在集群里安装哪个容器网络接口（CNI）。网络选项太多，做不出一门通用的 CKN。但考虑到 Cilium 正逐渐接近"默认的 Kubernetes 网络"这一地位，我认为 CCA 是最接近"CKN"形态的考试。

而且正如我前面提到的，网络常被认为很难。如果你能通过 CCA 证明自己有扎实的理解与基础，这会让您在其他申请者和候选人中脱颖而出。

### **你建议人们如何备考 CCA？**

这份[学习指南](https://github.com/isovalent/CCA-Study-Guide)是很好的起点。此外，我推荐我们 [YouTube 频道](https://www.youtube.com/@isovalent)上的许多视频；但最重要的是，我强烈推荐我们的[免费在线动手实验](https://isovalent.com/resource-library/labs/)。我们现在有 30 多个实验，覆盖各种 Cilium 使用场景，设计得短小又有趣。欢迎告诉我你的想法——你可以在 [LinkedIn](https://www.linkedin.com/in/nicolasvibert/) 上找到我。

提升你的技能，报名 [Cilium 认证助理（CCA）](https://www.cncf.io/training/certification/cca/)。

---

## 总结

- **CCA 的定位**：90 分钟多选题、入门级、覆盖架构/策略/Service Mesh/安装配置，是网络方向最接近"专科认证"的一门。
- **为什么没有 CKN**：CNI 是 plug'n'play 的，生态里有太多实现，无法定义一套通用的网络考纲；Cilium 的"事实默认"地位让它成为特例。
- **含金量来源**：Cilium 是 CNCF 云原生网络类别唯一的 Graduated 项目，且被三大云厂商用于托管 Kubernetes 服务。
- **备考优先级**：动手实验 > YouTube 视频 > 学习指南；30 多个免费实验比读文档更能建立"包到底怎么走"的直觉。
- **路线图**：作者明确希望未来在 CCA 之上增加专家级动手考试，形成多级路径——现在入场，正好赶在体系扩张前。

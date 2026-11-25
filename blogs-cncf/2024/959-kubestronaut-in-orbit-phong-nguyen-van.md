# 在轨道上的 Kubestronaut：Phong Nguyen Van

> 原文标题：Kubestronaut in Orbit: Phong Nguyen Van
> 原文链接：https://www.cncf.io/blog/2024/10/08/kubestronaut-in-orbit-phong-nguyen-van/
> 发布日期：2024-10-08

---

## 核心要点

- Phong Nguyen Van 是越南胡志明市的全栈软件工程师，拥有 7 年以上经验，同时持有 5 项 AWS 认证与 5 项 K8s 认证，Stack Overflow 排名前 3%。
- 他的第一个项目是为多租户 LMS 构建并支持生产环境的 Kubernetes 集群，以微服务方式部署。
- 日常主要使用的 CNCF 项目是 Kubernetes；他认为认证带来的是对 Kubernetes 架构与安全性的深入理解。
- 备考资源推荐 Udemy（CNCF 认证内容）、Cloud Guru 与 KodeKloud。
- 给新人的建议是先把基础打透，再往更高阶、更复杂的层次推进。
- 下一步计划考取可观测性相关认证：PCA、ICA、CGOA。

## 导读

这是 CNCF「Kubestronaut in Orbit」系列的访谈栏目，每期介绍一位拿到全部 5 项 Kubernetes 认证的工程师。Kubestronaut 是 CNCF 对通过 CKA、CKAD、CKS、KCNA、KCSA 五项认证者的称号。本篇内容不长，价值主要在两点：一是这位工程师的备考路径与资源选择，二是他拿完 K8s 认证后往可观测性方向延展的意图——这也反映了云原生认证体系正在从「会用 Kubernetes」向「能观测、能治理」迁移。

---

## 认识 Phong

本周的 Kubestronaut in Orbit 是 Phong Nguyen Van，他是越南胡志明市的一名全栈软件工程师，拥有 7 年以上经验，对云技术和 Kubernetes 充满热情。除了 5 项 K8s 认证之外，Phong 还持有 5 项 AWS 认证，并且是 Stack Overflow 排名前 3% 的用户。

如果你想成为像 Phong 一样的 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面了解详情。

### 你是什么时候开始接触 Kubernetes 和/或云原生的？第一个项目是什么？

我的第一个项目是为一个多租户 LMS（学习管理系统）构建并支持生产环境的 Kubernetes 集群，以微服务形式部署。

### 你目前主要在做或用哪些 CNCF 项目？职业生涯中你最喜欢哪些项目？

我主要使用 [Kubernetes](https://kubernetes.io/docs/home/)。

### 这些认证或 CNCF 对你的职业发展有什么帮助？

这些认证帮助我深入理解了 Kubernetes 的架构与安全性。

### 对于想从事 K8s 相关工作的人，你推荐哪些书、网站或课程？

备考时我用了 [Udemy](https://business.udemy.com/cncf-endorsed-content/)（可以看看其中的 CNCF 认证内容），以及 Cloud Guru 和 KodeKloud 上的内容。

### 你空闲时间做什么？

我喜欢研究新技术，也喜欢陪家人——我的妻子 Nhu Dang 和女儿 Khanh Vy。

### 对于刚开始 K8s 认证之路的人，你会说什么？有什么技巧？

一定要对基础有深入理解，有了这个基础之后，你才能往更高、更复杂的层次推进。CNCF 建议从探索 CNCF 的 [Kubernetes 项目](https://www.cncf.io/projects/kubernetes/)入手。

### 如今云原生生态早已不止 Kubernetes。你打算考取 CNCF 的其他云原生认证吗？

当然，我在考虑可观测性相关的认证，比如：

- [Prometheus Certified Associate (PCA)](https://www.cncf.io/training/certification/pca/)
- [Istio Certified Associate (ICA)](https://www.cncf.io/training/certification/#ica)
- [GitOps Certified Associate (CGOA)](https://www.cncf.io/training/certification/#CGOA)

> 💡 **译注**：为什么「Kubestronaut」这个称号值得单独做一个访谈系列？因为它本质上是 CNCF 认证体系的一个激励设计：五项认证（CKA、CKAD、CKS、KCNA、KCSA）覆盖了从运维、开发、安全到概念认知的完整梯度，单考一项只证明「会某件事」，全部通过才说明对 Kubernetes 有体系化的理解。而这类访谈真正传递的信息是路径——Phong 拿完 K8s 后转向 PCA、ICA、CGOA，正对应云原生技能重心从「调度与部署」向「可观测、服务网格、交付流水线」的迁移。对准备入行的人来说，照着这条路径走比盲目攒证书更有效。

---

## 总结

- **Kubestronaut 的门槛是五项认证全通过**：CKA、CKAD、CKS、KCNA、KCSA，覆盖运维、开发、安全与概念认知四个维度，所以它被当作「体系化掌握」的信号而非单点技能证明。
- **Phong 的起点是典型的实战路径**：第一个项目就是生产环境多租户集群 + 微服务，这类项目会同时逼出多租户隔离、资源配额、网络策略等问题，比做实验环境更能积累判断力。
- **他的认证收益被明确描述为「架构与安全的深入理解」**，而不是「找到工作」；这与 CKS 考试侧重攻击面与运行时防护的设计一致。
- **备考资源选择本身有信息量**：Udemy 上 CNCF 官方背书的内容 + KodeKloud 的动手实验环境，是 K8s 认证备考里最常见也最有效的组合，因为这类考试考的是在真实集群里动手，不是选择题。
- **下一步方向是信号**：PCA（可观测性）、ICA（服务网格）、CGOA（GitOps）三项都指向「Kubernetes 之上」的能力层，说明单纯的集群操作正在变成基础门槛。
- 一句话概括：一份简短的访谈，真正有用的部分是「先基础、再扩张」的学习顺序，以及从 K8s 走向可观测性的那条延展线。

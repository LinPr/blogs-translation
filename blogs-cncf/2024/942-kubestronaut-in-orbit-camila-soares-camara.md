# 在轨道上的 Kubestronaut：Camila Soares Câmara

> 原文标题：Kubestronaut in Orbit: Camila Soares Câmara
> 原文链接：https://www.cncf.io/blog/2024/09/24/kubestronaut-in-orbit-camila-soares-camara/
> 发布日期：2024-09-24

---

## 核心要点

- Camila Soares Câmara 是巴西 Wellhub 的 Senior Cloud Engineer，第一个项目就是在生产环境创建与维护 Kubernetes 集群，并为主应用编写压力测试。
- 她认为认证带来的最大收益不是证书本身，而是「深入理解 Kubernetes 架构与安全」——这是看官方文档很难系统性获得的部分。
- 她的学习路径非常具体：Kubernetes 官方文档 + Udemy 的 CNCF endorsed content + Cloud Guru + KodeKloud 实操测试。
- 下一步计划考的是可观测性方向的认证：Prometheus Certified Associate（PCA）与 Cilium Certified Associate（CCA）。
- 她把职业机会的打开归因于认证与 CNCF 培训资源的组合，而非单一证书。

## 导读

「Kubestronaut in Orbit」是 CNCF 的人物访谈栏目，每期问同一组问题，用统一的口径横向展现不同背景的云原生从业者如何入行、如何学习、如何看待认证。本期嘉宾是巴西 Wellhub 的 Senior Cloud Engineer Camila Soares Câmara，她的路径很典型：从生产环境的集群运维起步，靠认证体系把零散经验结构化成架构与安全认知，再把下一站定在可观测性。如果你正在规划 K8s 认证路线，她给出的资料清单和备考建议是可直接照抄的。

---

## **认识 Camila**

本期的 Kubestronaut in Orbit 嘉宾是 Camila Soares Câmara，她是巴西 Wellhub 的 Senior Cloud Engineer，在云与 DevOps 领域有多年经验，日常打交道的是 Kubernetes、CI/CD、AWS 和基础设施即代码（IaC）。作为平台工程师，她的工作重点是落地可扩展、安全的方案，以改善最终用户体验。

如果你也想成为像 Camila 这样的 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面了解详情。

### **你是什么时候开始接触 Kubernetes 的？第一个项目是什么？**

我的第一个项目就是在生产环境创建并维护 Kubernetes 集群，同时为主应用编写压力测试。

### **你现在主要在做或使用哪些 CNCF 项目？职业生涯中最喜欢哪些项目？**

Kubernetes 是我目前主要打交道的 CNCF 项目。

### **这些认证对你的职业发展有什么帮助？**

认证帮我深入理解了 Kubernetes 的架构与安全。

### **CNCF 对你或你的职业发展有什么帮助或影响？**

CNCF 的资源和培训帮助我在技术行业获得了认可、让我能持续跟上新技术，而我的认证也为我打开了职业机会。

### **对于想从事 Kubernetes 相关工作的人，你还会推荐哪些书、网站或课程？**

我推荐[Kubernetes 官方文档](https://kubernetes.io/docs/home/)、[Udemy](https://business.udemy.com/cncf-endorsed-content/)（可以看看 CNCF 认可的内容）以及 Cloud Guru 平台，还有 KodeKloud 的实操测试。

### **你业余时间做什么？**

我喜欢研究新技术，也喜欢陪家人。

### **对于刚刚踏上 K8s 认证之路的人，你有什么想说的？有什么技巧吗？**

可以跟着 Udemy 上推荐的课程学，或者用 Cloud Guru；在 KodeKloud 上做实操测试；但最重要的是，花时间读 Kubernetes 文档，并尽可能多地学习、深入了解 CNCF 的 [Kubernetes 项目](https://www.cncf.io/projects/kubernetes/)。

### **如今云原生生态早已不止 Kubernetes。你打算考其他 CNCF 云原生认证吗？**

我在考虑可观测性方向的认证，比如：

- [Prometheus Certified Associate](https://www.cncf.io/training/certification/pca/)
- [Cilium Certified Associate (CCA)](https://www.cncf.io/training/certification/cca/)

### **你是怎么进入云原生和 Kubernetes 领域的？**

我是从 Kubernetes 开始的，但我真的很享受参与 CNCF 的各种活动。

> 💡 **译注**：为什么 CNCF 的认证体系值得单独拿出来讨论？因为 K8s 的知识结构是「宽而浅」的——API 对象有几十种，但真正决定你能否在生产环境定位问题的，是调度器如何打分、kubelet 如何做探针、RBAC 与准入控制如何在请求路径上串联这些**跨组件的因果链**。认证（尤其 CKA/CKS 这类实操型）的价值在于强制你把这些链路亲手走一遍；而 PCA、CCA 这类单点认证的兴起，也印证了云原生能力正在从「会装集群」拆分成可观测性、网络数据面等独立技能域。对个人来说，选认证本质上是在选「下一段要补的因果链」。

---

## 总结

- **起点决定路径**：Camila 是从生产集群的创建与维护起步的，这种「先碰真集群、再补理论」的顺序，让她对认证内容的理解比纯刷题更扎实。
- **认证的收益是结构化认知**：她两次强调架构与安全，说明认证真正解决的是「知识碎片无法拼成体系」的问题，而不是简历上多一行。
- **资料清单可直接复用**：官方文档（权威）+ Udemy CNCF endorsed content / Cloud Guru（系统课）+ KodeKloud（实操），这个组合覆盖了「读、学、练」三环。
- **下一站是可观测性**：PCA 与 CCA 的选择表明 Kubernetes 已不再是终点，围绕它的网络数据面与指标体系正在成为独立的能力赛道。
- **一句话**：先把 Kubernetes 的架构与安全想清楚，再谈扩展技能域——顺序反了，认证就只是背书。

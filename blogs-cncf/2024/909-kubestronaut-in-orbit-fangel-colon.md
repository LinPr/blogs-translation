# Kubestronaut 在轨：Fangel Emilio Colón Navarro

> 原文标题：Kubestronaut in Orbit: Fangel Emilio Colón Navarro
> 原文链接：https://www.cncf.io/blog/2024/08/27/kubestronaut-in-orbit-fangel-colon/
> 发布日期：2024-08-27

---

## 核心要点

- Fangel Emilio Colón Navarro 是多米尼加共和国 Banco BHD 的 SRE，**2020 年**因一个需要部署 ArgoCD 的项目开始接触 Kubernetes。
- 他日常使用的 CNCF 项目是 **Kubernetes、Istio、Keda、Prometheus 和 ArgoCD**：Kubernetes 承载应用，Istio 用于工作负载量大的集群做 service mesh，Keda 做指标驱动的伸缩，ArgoCD 做跨集群的持续部署。
- 他认为 **CKS 认证**对他目前「支持并提案 Kubernetes 漏洞治理」的职责收益最大。
- 他给新人的建议很具体：先把 **Linux、网络、容器**三块基础打牢，然后把读到的概念动手实践一遍。
- 他接下来计划考的四张证是 **ICA、CCA、CAPA、CGOA**，全部围绕 Kubernetes 之外的云原生生态。

## 导读

这是 CNCF「Kubestronaut in Orbit」系列的一篇人物访谈——Kubestronaut 指把 Kubernetes 全线认证（CKA、CKAD、CKS 等）都考下来的人。Fangel 在多米尼加共和国的银行做 SRE，访谈里他讲了自己从「照着文档部署 ArgoCD 却不太懂在干什么」到能对集群漏洞治理提方案的路径。这篇的实用价值集中在两处：一是他给出的学习顺序（Linux / 网络 / 容器打底，再动手实践），二是他列的下一批认证清单——如果你也在规划云原生认证路线，这份清单可以直接拿来当参照。

---

## 认识 Fangel

本周的 Kubestronaut in Orbit 是 Fangel Emilio Colón Navarro，他住多米尼加共和国，是 Banco BHD 的 SRE。他从 2020 年起就开始用 CNCF 技术。

如果你想成为像 Fangel 一样的 Kubestronaut，在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面可以看到更多细节。

> 💡 **译注**：Kubestronaut 不是一个考试，而是 CNCF 设的一个称号：需要把 CKA（Kubernetes 管理员）、CKAD（应用开发者）、CKS（安全专家）、KCNA（云原生入门）、KCSA（安全入门）五张证全部考下并保持有效。之所以要求「全部」，是因为这个称号想筛出的不是某项技能突出的人，而是对 Kubernetes 从开发、运维到安全都有完整覆盖面的人——访谈里 Fangel 说 CKS 对他做漏洞治理最有实际帮助，正好说明这几张证在真实岗位上的分工。

### 你是怎么开始用 Kubernetes 的？第一个项目是什么？

我在 2020 年开始用 Kubernetes，当时有个项目需要部署 ArgoCD。老实说，那时我并不太明白自己在做什么，但这已经足够激励我走上一条专门学 Kubernetes 的职业路。

### 你今天主要在用哪些 CNCF 项目？职业生涯里最喜欢哪几个？

我目前使用的 CNCF 项目有 [Kubernetes](https://github.com/Kubernetes)、[Istio](https://github.com/istio)、[Keda](https://github.com/kedacore/keda)、[Prometheus](https://github.com/prometheus) 和 [ArgoCD](https://github.com/argoproj/argo-cd)。

Kubernetes 是最主要的，因为我们的应用都跑在上面；我们用 Istio 作为 service mesh 来管理工作负载量更大的集群。我喜欢 Keda，因为它有种类丰富的可用指标，能适配我们的环境；也喜欢 ArgoCD，目前用它在我手上的不同集群之间做持续部署。

### 这些认证对你的职业有什么帮助？

这些认证把我的职业显著推到了下一个台阶。这是我第一次觉得自己有机会专精于某个具体领域。把专业技能一级级提上去，能让我在工作中有效应对各种挑战。

在目前的岗位上，[CKS 认证](https://www.cncf.io/training/certification/cks/)给了我实实在在的价值——它支撑我为 Kubernetes 中的漏洞治理提供支持和提案。

### CNCF 如何帮助或影响了你的职业？

我会说 CNCF 对我的职业影响很大。以前我并不知道所有这些 CNCF 项目背后的专业工作，也不知道那些为之贡献的专注的人。他们提供的学习机会是无价的。能发现 CNCF，我真的很开心。

### 对于想从事 k8s 工作的人，你推荐哪些书 / 网站 / 课程？

书：

- 《Kubernetes Security and Observability》
- 《Kubernetes Best Practices》

网站：

- Kubernetes 官方文档

课程：

- KodeKloud 上的 Kubernetes 相关课程
- Linux Foundation 的课程
- Udemy 上的 Kubernetes Mastery

### 空闲时间你会做什么？

我通常锻炼身体，陪家人。

### 对刚踏上 K8s 认证之路的人，你有什么想说的？有什么技巧？

关键在于把你读到或看到的概念都动手练一遍。把学到的东西实践出来非常重要，因为这是记住它、并且能随手用出来的最好方式。

我没那么幸运，路上没有人带；但根据自己的经验，我会说：先把 Linux、网络和容器学好。这是一块扎实的地基，我确信有了它，剩下的都会更容易。

### 今天云原生生态早已不止 Kubernetes。你打算考其他 CNCF 云原生认证吗？

是的，我接下来要考的是：

- [Istio Certified Associate（ICA）](https://www.cncf.io/training/certification/#ica)
- [Cilium Certified Associate（CCA）](https://www.cncf.io/training/certification/cca/)
- [Certified Argo Project Associate（CAPA）](https://www.cncf.io/training/certification/#capa)
- [GitOps Certified Associate（CGOA）](https://www.cncf.io/training/certification/#CGOA)

### 你最初是怎么进入云原生和 Kubernetes 领域的？

我是通过设计并落地使用云原生技术的方案参与进来的。此外，我也会把知识分享给有兴趣入门这些技术的同事。

---

## 总结

- **入门路径可以很朴素**：Fangel 的起点是「为了部署 ArgoCD 而碰 Kubernetes」，并不理解原理也没关系，关键是它提供了一条可以继续走下去的路。
- **技术栈选择有业务理由**：Istio 用于工作负载量大的集群，Keda 用于指标驱动的伸缩，ArgoCD 用于跨集群持续部署——不是「流行所以用」。
- **CKS 的实际用途是漏洞治理**：这是访谈里少见的、把认证与具体职责（为 Kubernetes 漏洞管理提方案）直接挂钩的说明。
- **学习顺序比工具清单更重要**：Linux、网络、容器是地基，认证课程只是把地基上的东西系统化。
- **认证可以往外扩**：ICA、CCA、CAPA、CGOA 四张证覆盖 service mesh、eBPF 网络、GitOps 与 Argo，说明「Kubestronaut」之后的方向是跨项目而不是继续深挖 Kubernetes 本身。
- 一句话：这篇访谈适合当「云原生学习路线参照」，而不是技术细节读物。

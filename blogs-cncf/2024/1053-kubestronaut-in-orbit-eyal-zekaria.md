# 轨道上的 Kubestronaut：Eyal Zekaria

> 原文标题：Kubestronaut in Orbit: Eyal Zekaria
> 原文链接：https://www.cncf.io/blog/2024/12/03/kubestronaut-in-orbit-eyal-zekaria/
> 发布日期：2024-12-03

---

## 核心要点

- Eyal Zekaria 是柏林的一位高级云架构师，DevOps/SRE 出身，有在多家云厂商上大规模运营 Kubernetes 集群的经验。
- 他的 Kubernetes 起点是 2017 年：原公司用 Mesos/Marathon 跑微服务，评估 Kubernetes 后开始逐个迁移服务。
- 他最喜欢的三个 CNCF 项目是 **cert-manager**、**Open Policy Agent (OPA)** 和 **Prometheus**。
- 他认为认证最大的价值是**补上知识缺口**——长期只用托管 Kubernetes，会让人对内部机制失去概念。
- 给新人的建议很直接：建一个沙盒集群，弄坏它、修好它、反复开关各种特性，再往上跑真实工作负载。

## 导读

这是 CNCF「Kubestronaut in Orbit」系列的一个人物访谈，对象是柏林的高级云架构师 Eyal Zekaria。访谈很短，但信息密度不低：他用六年时间从 Mesos/Marathon 迁到 Kubernetes，走过从自建到全托管的完整路径，也因此对「托管服务省掉了什么」有清醒认识。文中他谈了认证对职业的实际作用、推荐的入门材料，以及给刚开始考证的人的具体建议——这些建议比大多数「学习路线图」更可执行。全篇没有技术方案，适合当作出行路上的短读。

---

## 认识 Eyal

本周的 Kubestronaut in Orbit 是 Eyal Zekaria，他在德国柏林担任高级云架构师。Eyal 有 DevOps 与 SRE 背景，并有在不同云厂商上大规模运营 Kubernetes 集群的经验。在目前的职位上，他帮助其他公司推进它们的云上旅程。在 Kubernetes 之外，Eyal 也对自动化与开源软件感兴趣。

如果你想像 Eyal 一样成为 Kubestronaut，可以在 CNCF 的 Kubestronaut 页面了解详情。

### 你是什么时候开始接触 Kubernetes 和/或云原生的？第一个项目是什么？

我 2017 年就职的那家公司当时用 Mesos/Marathon 跑微服务——在评估了 Kubernetes 之后，我们开始把服务一个一个迁过去。

### 你今天主要使用或参与的 CNCF 项目有哪些？职业生涯中你最喜欢哪些项目？

除了 Kubernetes 内置的那些组件，我觉得 [cert-manager](https://www.cncf.io/projects/cert-manager/)、[Open Policy Agent (OPA)](https://www.cncf.io/projects/open-policy-agent-opa/) 和 [Prometheus](https://www.cncf.io/projects/prometheus/) 是我最喜欢的几个。

### 这些认证或 CNCF 对你的职业发展有什么帮助？

考证帮我补上了知识上的缺口。我的经历主要是在托管 Kubernetes 服务上——为了便利，很多方面都被移出了你的控制范围。这当然很好，但当你想理解内部到底怎么运转时，它也可能带来负面影响。

> 💡 **译注**：这段话点出了一个普遍现象：托管服务把 etcd、控制面证书轮换、kubelet 与容器运行时的交互全藏了起来，日常用起来确实省心，可一旦碰到「Pod 卡在 `ContainerCreating`」「apiserver 延迟抖动」这类问题，没有这些底层概念就只能靠猜。CNCF 的 CKA/CKS 之类认证之所以有价值，不在于证书本身，而在于备考过程**强迫**你把那些被托管掉的环节自己搭一遍。

### 对想从事 k8s 工作的人，你还有哪些书/网站/课程推荐？

Kelsey Hightower 的「[Kubernetes the Hard Way](https://github.com/kelseyhightower/kubernetes-the-hard-way)」非常棒，Kelsey 的其他材料也一样；另外我觉得，备考所有与 Kubernetes 相关的 CNCF 认证这个过程本身也非常有用。

### 你空闲时间做什么？

打网球，或者其他持拍类运动。

### 对刚刚开始 Kubernetes 认证之路的人，你会说什么？有什么技巧吗？

建一个沙盒集群，开始习惯与它交互。弄坏它，修好它，反复启用和禁用各种特性。

然后开始尝试在里头跑工作负载，把涉及的各个方面都过一遍。

---

## 总结

- **迁移是渐进的**：从 Mesos/Marathon 到 Kubernetes 不是一刀切，而是服务逐个搬——这也是大多数组织的真实路径。
- **托管服务的代价是「看不见」**：便利性换走了对内部机制的理解，认证与自建练习是把这个缺口补回来的手段。
- **工具选择偏「护栏」而非「运行时」**：cert-manager（证书自动化）、OPA（策略准入）、Prometheus（指标）三个项目的共同点是——都在约束和观测集群行为，而不是跑业务本身。
- **学习方法论比资料清单重要**：Kubernetes the Hard Way 之所以被反复推荐，是因为它逼你亲手把控制面搭起来；沙盒里「弄坏再修好」也是同一个道理。
- 一句话：先动手把集群搭起来、弄坏、修好，再去考证，认证才不只是简历上的一行字。

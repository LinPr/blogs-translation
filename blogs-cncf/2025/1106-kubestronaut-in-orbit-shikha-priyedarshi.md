# 在轨道上的 Kubestronaut：Shikha Priyedarshi

> 原文标题：Kubestronaut in Orbit: Shikha Priyedarshi
> 原文链接：https://www.cncf.io/blog/2025/01/29/kubestronaut-in-orbit-shikha-priyedarshi/
> 发布日期：2025-01-29

---

## 核心要点

- Shikha Priyedarshi 是印度浦那（Pune）的 DevOps 工程师，**2017 年**开始接触 Kubernetes，起点是一个「上云但无编排」的微服务项目。
- 触发迁移的具体痛点是四件事同时失控：**自动扩缩容、部署、安全、监控**——没有编排层就都得手工兜。
- 她日常主力使用的 CNCF 项目只有四个：**Kubernetes、Helm、Harbor、Prometheus**。
- 她认为认证最有价值的地方是**动手性**：CKA / CKAD / CKS 考的是真实操作，技能可以立刻用在工作里。
- 推荐资源只给两个：官方 Kubernetes 文档 + KodeKloud 的课程。
- 下一张认证是 **CAPA**（Certified Argo Project Associate），说明她的重心正从集群本身移向交付链路。

## 导读

这是 CNCF「Kubestronaut in Orbit」系列的人物访谈，对象是印度浦那的 DevOps 工程师 Shikha Priyedarshi。访谈只有七个问题，没有架构也没有代码，但信息密度不低：她描述了 2017 年那次「从裸云微服务走向编排」的真实触发点，给出了自己日常只依赖的四个 CNCF 项目，也解释了为什么她认为 CKA/CKAD/CKS 这套认证的价值在于动手而不是背书。对正在纠结「先学什么、认证值不值」的人来说，这篇访谈提供的是一条被验证过的、非常朴素的路径：先把官方文档读透，再持续动手，最后用认证把能力钉住。

---

## 认识一下 Shikha

本周的 Kubestronaut in Orbit 是 Shikha Priyedarshi，一位常驻印度浦那（Pune）的 DevOps 工程师。Shikha 有覆盖产品全周期的交付经验，从需求收集一直到最终交付。她擅长理解产品需求，并借助最新的技术趋势把它转化为业务方案。她在 Kubernetes、Istio、Terraform、AWS、Prometheus、Python 以及其他 DevOps 工具上都有实践经验。她乐于通过分享知识帮助社区成长。

如果你想成为像 Shikha 一样的 Kubestronaut，可以在 [CNCF Kubestronaut 页面](https://www.cncf.io/training/kubestronaut/)看到更多细节。

> 💡 **译注**：Kubestronaut 是 CNCF 的一项称号，需要集齐 CKA、CKAD、CKS、KCNA、KCSA 五张认证才能获得；「in Orbit」是这个访谈子系列的栏目名，用来介绍已获称号的社区成员。之所以要设「集齐五证」这道门槛，是因为单张认证只证明某一维度的能力，而五证的组合覆盖了集群运维、应用开发、安全、云原生通识与安全通识——称号本身就是在替雇主回答「这个人是不是全栈懂 Kubernetes」。

### 你是什么时候开始接触 Kubernetes 和/或云原生的？第一个项目是什么？

我的 Kubernetes 之旅始于 2017 年。当时参与的项目重点是把微服务跑在云上，但没有编排层；然而自动扩缩容、部署、安全和监控这些任务变得越来越难管。为了解决这些问题，我们评估了 Kubernetes 作为方案，并启动了向它的迁移。

### 你今天主要在做或使用哪些 CNCF 项目？职业生涯里你最喜欢哪些项目？

我主要使用的 CNCF 项目是 Kubernetes、Helm、Harbor 和 Prometheus。它们都在塑造我的职业路径上起过重要作用，也让我对云原生基础设施有了更好的理解。

### 认证或 CNCF 对你的职业发展有什么帮助？

CNCF 认证提供了一条证明我在管理和开发云原生应用方面能力的途径，而 CNCF 认证那种动手、实操的取向尤其出色——特别是 Certified Kubernetes Administrator（CKA）、Certified Kubernetes Application Developer（CKAD）和 Certified Kubernetes Security Specialist（CKS）。这些认证聚焦真实场景，让我能练出可以立刻用在工作中的实用技能。CNCF 认证与参与社区，通过提供被认可的凭证和宝贵的社交机会，在我的职业发展中扮演了重要角色。

### 对于想上手 Kubernetes 的人，你还会推荐哪些书、网站或课程？

官方 Kubernetes 文档是每位 Kubernetes 学习者都能拿到的最好的资源之一。我还会推荐 [KodeKloud](https://kodekloud.com/) 上的 Kubernetes 课程。

### 业余时间你做什么？

我可能会沉浸在一本与个人成长和学习相关的好书里。我也会通过冥想清空思绪来放松。

### 对刚开始 Kubernetes 认证之路的人，你有什么建议或技巧？

把重点放在核心概念和 Kubernetes 官方文档上。这里是学习 Kubernetes 的最佳去处，排障（troubleshooting）技能也必不可少。另外，坚持是关键——Kubernetes 是一个强大的工具，学起来可能有挑战，但回报极高。越来越多的公司正在转向云原生应用和容器化基础设施，而 Kubernetes 就处在这场转型的中心。拥抱这段旅程，保持好奇，持续实验。Kubernetes 不只是一门技术——它是通往掌握现代应用部署、可扩展性与基础设施管理的一扇门。

### 今天云原生生态早已不止 Kubernetes。你打算考 CNCF 的其他云原生认证吗？

是的，我清单上的下一个是 Certified Argo Project Associate（CAPA）。

---

## 总结

- **迁移的触发点往往是「多个运维维度同时失控」**：她 2017 年那个项目并不是因为想用新工具才上 Kubernetes，而是自动扩缩容、部署、安全、监控四件事同时变得难以手工管理。
- **工具栈可以很克制**：Kubernetes + Helm + Harbor + Prometheus，四个项目分别覆盖编排、打包、镜像仓库与监控，这已经构成一套可运行的最小生产闭环。
- **认证的定位要摆正**：CKA/CKAD/CKS 的价值在于逼你动手，而不是替代项目经验；它降低的是「别人判断你能力」的成本。
- **学习资源的边际收益递减**：她只推荐官方文档与 KodeKloud，重点不是资源数量，而是「读透 + 反复练」。
- **能力在向外扩**：下一站 CAPA 意味着从「把集群管好」走向「把交付链路管好」，这是平台工程路径上的自然延伸。

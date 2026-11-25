# 在轨道上的 Kubestronaut：Sathish Kumar Venkatesan

> 原文标题：Kubestronaut in Orbit: Sathish Kumar Venkatesan
> 原文链接：https://www.cncf.io/blog/2025/01/14/kubestronaut-in-orbit-sathish-kumar-venkatesan/
> 发布日期：2025-01-14

---

## 核心要点

- Sathish Kumar Venkatesan 是加拿大 Brampton 的 IT 从业者，**16 年以上**经验，现任加拿大皇家银行（Royal Bank of Canada）首席云客户工程师，专注 Kubernetes 方案、云基础设施与自动化。
- 他的 Kubernetes 起点是 2018 年在 Life Fitness Singapore 评估「把微服务架构迁移到容器环境」，切入点是可扩展性、弹性与运维效率。
- 日常主力使用的 CNCF 项目：**Backstage、Istio、FluxCD、ArgoCD、Prometheus、Grafana**。
- 认证的实际收益是：提供结构化学习路径、验证专业能力、在雇主与客户面前形成可信度背书。
- 给新手的核心建议只有一条——**别背，要真懂**：搭本地实验环境持续练习，把基本功打牢，再上真实场景。
- 他还在推进 CNCF 的其余认证，理由是要在 Kubernetes 之外保持云原生全栈的适应性。

## 导读

这是 CNCF「Kubestronaut in Orbit」系列的又一篇人物访谈，对象是加拿大皇家银行的首席云客户工程师 Sathish Kumar Venkatesan。访谈结构很朴素：从哪里入门、今天用什么项目、认证带来什么、推荐什么学习资源、新手该怎么起步。它没有技术方案，但有价值的地方在于一位在**强监管金融行业**做平台的工程师给出的路径——先评估迁移收益、再用认证建立结构化认知、最后靠持续动手把知识变成能力。读完你能直接抄走一份他自己的 Kubernetes 学习资源清单。

---

## 认识一下 Sathish

本周的 Kubestronaut in Orbit 是 Sathish Kumar Venkatesan，一位来自加拿大 Brampton 的 IT 从业者，拥有超过 16 年的多元经验，横跨云技术、DevOps 与系统管理。他目前担任加拿大皇家银行（Royal Bank of Canada）的首席云客户工程师（Principal Cloud Customer Engineer），工作围绕 Kubernetes 方案、云基础设施与自动化展开。他热心回馈技术社区，积极为 Backstage、Istio 等开源项目做贡献。Sathish 看重协作、持续改进，以及对不断变化的 IT 格局中新趋势保持好奇。与此相关，他上线了一个网站 [DevOpsCloudJunction](https://devopscloudjunction.com)（简称 DOC J），目标是促进云原生技术、DevOps 实践、AI 与 Kubernetes 爱好者之间的连接与学习。

> 💡 **译注**：Kubestronaut 是 CNCF 的一项称号，需要集齐 CKA、CKAD、CKS、KCNA、KCSA 五张认证才能获得；「in Orbit」则是这个访谈子系列的栏目名，用来介绍已获称号的社区成员。之所以要设这样一道「集齐五证」的门槛，是因为单张认证只证明某一维度的能力，而五证的组合覆盖了集群运维、应用开发、安全、云原生通识与安全通识——称号本身就是在替雇主回答「这个人是不是全栈懂 Kubernetes」。

如果你想成为像 Sathish 一样的 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面看到更多细节。

### 你是什么时候开始接触 Kubernetes 和/或云原生的？第一个项目是什么？

2018 年，我在 Life Fitness Singapore 工作时开始探索 Kubernetes，当时是在评估把我们微服务架构迁移到容器化环境。这个项目要评估 Kubernetes 在可扩展性、弹性与运维效率上的收益，也标志着我进入云原生生态。那是一段关键经历，让我理解了 Kubernetes 在管理现代应用上的潜力。

### 你今天主要在做或使用哪些 CNCF 项目？职业生涯里你最喜欢哪些项目？

[Backstage](https://www.cncf.io/projects/backstage/)、[Istio](https://www.cncf.io/projects/istio/)、[FluxCD](https://www.cncf.io/projects/flux/)、[ArgoCD](https://www.cncf.io/projects/argo/)、[Prometheus](https://www.cncf.io/projects/prometheus/) 和 [Grafana](https://grafana.com/) 是我最喜欢的几个。

### 认证或 CNCF 对你的职业发展有什么帮助？

CNCF 认证通过验证我在云原生技术上的专业能力，显著提升了我的信心。它们帮助我加深了对 [Kubernetes](https://www.cncf.io/projects/kubernetes/) 及相关工具的理解，同时提供了一条结构化的学习路径。这些认证也改善了我的职业前景，让我的技能能够呈现在雇主与客户面前。

### 对于想上手 Kubernetes 的人，你还会推荐哪些书、网站或课程？

我会推荐 Mumshad Mannambeth 的 [Udemy 上 CNCF 认可的课程](https://www.udemy.com/user/mumshad-mannambeth/)或 KodeKloud，适合任何想入门 Kubernetes 的人。这些资源提供全面、动手性强的学习体验。以下几个是很好的选择：

- KodeKloud 的《Kubernetes for the Absolute Beginners – Hands-On》
- KodeKloud 的 Certified Kubernetes Administrator（CKA）课程
- [Killercoda](http://killercoda.com)，提供交互式实验场景
- [Killer.sh](http://killer.sh)，用于 CKA/CKAD 练习
- [Iximiuz Playgrounds for Kubernetes](https://labs.iximiuz.com/playgrounds?category=kubernetes) 实验环境

这些站点提供实操实验与真实场景，能把你的 Kubernetes 技能磨得更利。

### 业余时间你做什么？

业余时间我喜欢散步、读各类书、听音乐，并持续了解技术的最新进展与趋势。

### 对刚开始 Kubernetes 认证之路的人，你有什么建议或技巧？

对刚开始 Kubernetes 认证之路的人，我会建议搭一个家庭实验室环境，定期练习。专注于掌握基本功，因为它是其他一切的基础。要动手做练习考试、走真实场景。持续的练习是成功的关键，所以不要只是死记硬背——要确保你真的理解 Kubernetes 是怎么工作的。

### 今天云原生生态早已不止 Kubernetes。你打算考 CNCF 的其他云原生认证吗？

是的，我打算把 CNCF 的其他认证都考下来，以加深自己在整个云原生生态中的专业度。把知识扩展到 Kubernetes 之外，能帮我在面对更广泛的云原生技术时保持更新与多面性。

---

## 总结

- **入门路径可以复制**：先带着一个真实迁移项目评估 Kubernetes（可扩展性、弹性、运维效率三个维度），再补认证建立结构化认知，最后靠动手把知识固化。
- **认证的收益要区分层次**：短期是学习路径与信心，长期是面向雇主与客户的可信度背书——它不能替代项目经验，但能降低别人判断你的成本。
- **工具栈的典型组合**：Backstage（开发者门户）+ Istio（服务网格）+ ArgoCD/FluxCD（GitOps 双选）+ Prometheus/Grafana（可观测性），这套组合基本覆盖了内部开发者平台的骨架。
- **金融行业的隐含要求**：在强监管环境里做平台，能自动化的部分要尽量自动化，剩下的部分要能说清楚——这也是他看重认证与标准化学习路径的原因之一。
- 对新手，唯一被反复强调的方法是**持续动手 + 真正理解**，而不是背命令。

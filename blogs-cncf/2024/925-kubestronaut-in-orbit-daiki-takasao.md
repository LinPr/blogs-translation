# Kubestronaut 在轨：Daiki Takasao

> 原文标题：Kubestronaut in Orbit: Daiki Takasao
> 原文链接：https://www.cncf.io/blog/2024/09/10/kubestronaut-in-orbit-daiki-takasao/
> 发布日期：2024-09-10

---

## 核心要点

- Daiki Takasao 是日本 NRI 的 IT 基础设施工程师，**2021 年**在一个为日本金融机构构建微服务基础设施的项目上第一次正式使用 Kubernetes。
- 他日常使用的 CNCF 项目包括 Kubernetes、Linkerd、Prometheus、Fluentd、gRPC、Keycloak 和 OPA/Gatekeeper。
- 他认为最有价值的是 **CKS / CKA / CKAD 三门实操考试**：备考过程强制动手，学到的是「在 Kubernetes 上构建与排障」的基本功，而不只是理论。
- 他正在备考 **PCA**，并计划再考 **CAPA** 与 **CCA**，方向分别是 Prometheus、Argo 和 Cilium。
- 他的学习建议是「稳、连续、别急」：Kubernetes 组成元素和 API 对象太多，速成心态会让人半途放弃。

## 导读

这是 CNCF「Kubestronaut in Orbit」系列的人物访谈。Daiki Takasao 在日本 NRI 为金融机构建微服务基础设施，访谈里他讲了 2021 年第一次上手 Kubernetes 的经历、为什么对 Linkerd 和 Prometheus 印象深刻、认证在客户端信任上起到的实际作用，以及他给新人的学习路线。这篇的价值不在技术细节，而在于它呈现了一个「保守行业里的云原生落地者」的视角：日本的金融系统仍有大量遗留架构，Kubernetes 的引入还在过渡期，因此「可迁移的技能」和「能跟客户解释清楚的能力」比追新更重要。如果你在规划认证路线或准备进入金融行业的基础设施岗，这篇可以直接当参照。

---

## 认识 Daiki

本周的 Kubestronaut in Orbit 是 Daiki Takasao，他是日本 NRI 的 IT 基础设施工程师。他用 CNCF 技术构建金融 IT 系统，从 2021 年起就在使用 Kubernetes、Linkerd 和 Prometheus。

如果你想成为像 Daiki 一样的 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面看到更多细节。

### 你是什么时候开始用 Kubernetes 的？第一个项目是什么？

2021 年，我被分配到一个项目，要用 Kubernetes 为一家日本金融机构构建微服务基础设施。那是我第一次使用 Kubernetes。在此之前，我在内部研发中做过一些 Kubernetes 的调研，但这个项目是我第一次认真地把它用起来。

除了 Kubernetes，这个项目还用了许多其他 CNCF 技术，比如 Linkerd 和 Prometheus。学习这些技术、设计整体架构非常困难，但系统至今仍在稳定运行，现在我对 Kubernetes 和 CNCF 技术的高质量有了很强的信心。

> 💡 **译注**：为什么「系统至今仍在稳定运行」这句话在金融场景里分量很重？金融机构的基础设施选型通常受审计、监管和变更审批约束，一旦上线就很难频繁替换。这意味着第一版架构的决策成本极高——选错了要背很多年。所以作者用「still running stably」作为结论，而不是用性能数字，是在说他赌对了技术底座，而这恰恰是这类项目最难验证的部分。

### 你今天主要在用哪些 CNCF 项目？职业生涯里最喜欢哪几个？

以下是我用过的一些 CNCF 项目：

- [Kubernetes](https://github.com/Kubernetes)
- [Linkerd](https://github.com/linkerd)
- [Prometheus](https://github.com/prometheus)
- [Fluentd](https://github.com/fluent)
- [gRPC](https://github.com/gRPC)
- [Keycloak](https://github.com/keycloak)
- [OPA/Gatekeeper](https://github.com/open-policy-agent/gatekeeper)

最让我享受的项目是 Kubernetes。它的组件非常多，一开始我很难理解，但现在理解得更好了，Kubernetes 的可扩展性真的让我惊叹。

Prometheus 是另一个我很有感情的项目。当我了解到它可以自动监控由服务发现生成的 Pod 时，我很惊讶它和我过去做的静态监控差别如此之大。

我也对 Linkerd 很有感情。Linkerd 不需要准备特殊的 manifest 就能自动注入到应用 Pod 中，并且自动处理 mTLS 和 gRPC 通信。我认为它是一个很好的 OSS，让人可以毫不费力地配置 service mesh。

### 这些认证对你的职业有什么帮助？

Kubernetes 认证 [CKS](https://www.cncf.io/training/certification/cks/)、[CKA](https://www.cncf.io/training/certification/cka/) 和 [CKAD](https://www.cncf.io/training/certification/ckad/) 都是实操考试。因此备考不仅需要理论学习，还需要动手实践。通过认证，你获得的不仅是 Kubernetes 知识，还有在 Kubernetes 上构建应用环境并排障的基本技能——因为你是真的动手做了。这对我来说非常有价值。

认证也是我证明自己 Kubernetes 技能的一种方式。我相信认证在赢得客户更多信任方面非常有效。

### CNCF 如何帮助或影响了你的职业？

因为 Kubernetes 和 CNCF 技术不依赖某一家特定的云厂商，我得以通过熟悉这些技术形成多云技能组合。

特别是在日本金融行业，我认为 Kubernetes 和 CNCF 技术体系的引入还处在过渡状态。在这种背景下，我能培养出这些技能，对提升我作为 IT 基础设施工程师的技能稀缺性非常有效。

### 对于想从事 k8s 工作的人，你推荐哪些书 / 网站 / 课程？

以下这些网站和学习课程在我学 Kubernetes 的过程中帮了我很多。

网站

- [Kubernetes 官方文档](https://kubernetes.io/docs/home/)：官方文档非常好懂，在我备考期间几乎每天都查。

在线课程

- KodeKloud：CKS、CKA、CKAD 的实操课程对备考很有用。这里也有 Prometheus、ArgoCD 等其他 CNCF 项目的课程，内容非常全面。
- Killercoda：这个站点也有 CKS、CKA、CKAD 的实操课程。它出的题目视角与 KodeKloud 有若干不同，所以备考时建议两个都做。

### 空闲时间你会做什么？

我喜欢和家人外出，尤其喜欢和家人一起去露营。

我们有两个女儿，分别 9 岁和 6 岁，我在想随着她们长大，可能就不太愿意跟父亲出门了。所以我总想着趁现在尽可能多带她们出去。

### 对刚踏上 K8s 认证之路的人，你有什么想说的？有什么技巧？

我刚开始学 Kubernetes 时，被它的复杂度压倒了——组成 Kubernetes 的大量组件和 API 对象，以及它们之间的关系。我想这就是 Kubernetes 常被称为学习成本很高的 OSS 的原因。

从那之后，我读文档、执行 kubectl 命令，反复操作 API 对象。我觉得自己对 Kubernetes 的理解是逐渐加深的。

从这个意义上说，我认为备考 Kubernetes 认证是学习 Kubernetes 技能非常高效的方式。因为 CKS、CKA、CKAD 都是实操考试，必须反复动手操作 Kubernetes 才能通过认证。

此外，Kubernetes 除了学习内容多，演进速度也非常快。重要的是做好「不着急、稳步持续地学」的心理准备。否则你会失去信心，也就无法享受学习的过程。

今天云原生生态早已远不止 Kubernetes。

### 你打算考 CNCF 的其他云原生认证吗？

我目前对 CNCF 的以下认证感兴趣。我已经报名了 PCA，正在备考。最近我也对 Cilium 产生了兴趣，想以未来的系统实施为着眼点，把学习重点放在拿这些认证上。

- [Prometheus Certified Associate（PCA）](https://www.cncf.io/training/certification/pca/)
- [Certified Argo Project Associate（CAPA）](https://www.cncf.io/training/certification/capa/)
- [Cilium Certified Associate（CCA）](https://www.cncf.io/training/certification/cca/)

### 你最初是怎么进入云原生和 Kubernetes 领域的？

此前作为基础设施工程师，我设计和维护过多个关键业务系统的基础设施。后来我有了用 Kubernetes 和其他云原生技术设计和维护基础设施的机会。

一开始，我对基础设施思维方式上的巨大变化感到非常困惑。过去的基础设施设计通常要针对每台服务器逐一仔细设计、逐一照料。而云原生基础设施始终处于流动状态，软件会自动跟踪并修复这些变化。这需要一种比「分别管理每台服务器」更整体的管理方式。

我希望继续向日本工程师讲清构建云原生系统时思维方式的根本差异，以及这类系统能带来的巨大收益。日本仍有许多采用遗留架构的系统。我想通过推动向云原生系统迁移，为提升日本企业的生产力做出贡献。

此外，CNCF 技术尤其是 Kubernetes 的进展非常快，跟上它们非常困难。但这始终是一件激发我好奇心的有趣任务。我想继续积极地把这些最新技术引入日本企业，并开发它们的系统。

### 最后的一些想法

正如其他 Kubestronaut 所说，Kubernetes 是一个老实说需要花时间学的 OSS。组成 Kubernetes 集群的元素很多，能在其上创建的 API 资源也很多。此外，你还可以用 Custom Resource Definitions 创建自己的 API 资源，Kubernetes 生态因这些资源而无穷无尽。

然而，学习这些资源有一个巨大的好处：你获得的是可移植的技能，适用于多个云，且不依赖特定云厂商。

学 Kubernetes 没有捷径。我相信，在持续运维 Kubernetes 集群的同时稳步学习，你会逐渐加深理解，并培养出用 Kubernetes 设计系统架构的能力。

我真心热爱以 Kubernetes 为中心的 CNCF 技术，我想继续勤奋地学习。希望这篇文章能让一些人对 Kubernetes 和 CNCF 技术产生兴趣。让我们一起享受驶向 Kubernetes 海洋的航行吧！

---

## 总结

- **起点不必光鲜**：Daiki 的第一个 Kubernetes 项目就是「边学边设计」，难度大但项目至今稳定运行——这类项目的价值在于验证了技术底座，而不是交出漂亮的数据。
- **偏好来自具体机制**：他喜欢 Kubernetes 是因为可扩展性，喜欢 Prometheus 是因为服务发现让监控从静态变成自动，喜欢 Linkerd 是因为自动注入加自动 mTLS——每条偏好都指向一个具体机制，不是笼统的好感。
- **实操认证的真正收益是排障能力**：CKS / CKA / CKAD 强制动手，所以学到的是「在集群上把环境搭起来并修好」，这一点比证书本身更有用。
- **多云技能来自「不绑定」**：CNCF 技术不依附特定云厂商，这是他能在金融行业形成稀缺性的原因。
- **学习节奏是筛选器**：Kubernetes 学习内容多且演进快，急于求成会先崩在心态上，而不是技术上。
- 一句话：这篇访谈适合当「金融行业云原生落地者」的路线参考，重点看学习顺序与认证选择，而不是工具清单。

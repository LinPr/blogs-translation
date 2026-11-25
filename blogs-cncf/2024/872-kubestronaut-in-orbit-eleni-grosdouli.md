# Kubestronaut 在轨：Eleni Grosdouli

> 原文标题：Kubestronaut in Orbit: Eleni Grosdouli
> 原文链接：https://www.cncf.io/blog/2024/07/16/kubestronaut-in-orbit-eleni-grosdouli/
> 发布日期：2024-07-16

---

## 核心要点

- Eleni Grosdouli 是 Cisco Systems 的 DevOps 咨询工程师，2019 年从网络自动化转容器编排，家用实验环境是她通往 Kubestronaut 认证的起点。
- 她的日常技术栈有清晰分工：Cilium 做 CNI 与 Service Mesh，Kyverno 管策略，Sveltos 部署 add-on 与应用，ArgoCD 负责持续交付，Prometheus + Grafana + Cortex 做可观测性。
- 她认为认证的价值在于「全动手」——考试没法靠背题通过，因此对雇主和客户是可验证的能力凭证。
- 她给新人的建议只有一句：练习、练习、再练习，靠项目而不是靠题库。
- 她推荐了 6 份学习资源（Sander Van Vugt 的 O'Reilly 课程、KodeKloud、三本书），并明确表示：只要还是动手型认证，就会继续考 CNCF 的其他认证。

## 导读

这是一篇 CNCF「Kubestronaut in Orbit」系列的人物访谈，主角是 Cisco 的 DevOps 咨询工程师 Eleni Grosdouli。她用十个问答讲清了自己的技术路径：2019 年做网络自动化时接触 Docker，随后需要一个开源容器编排方案，于是走进 Kubernetes；再到家用实验环境，一路考完五门认证。访谈里最有价值的部分不是「她考了什么」，而是她如何描述认证的作用——考试全动手、无法靠背诵通过，所以它是对雇主与客户的能力证明；以及她为什么把 Cilium 同时当作 CNI 和 Service Mesh 用。想判断认证投入产出比、或者想给刚起步的同事一份可执行的学习清单，这篇访谈提供的是一手参考。

---

## 认识 Eleni

本周的 Kubestronaut in Orbit 嘉宾是 Eleni Grosdouli，她带着多元的经历来到 Cisco Systems 的 DevOps 咨询工程师岗位。在 DevOps 与 Kubernetes 自动化方面，她是团队里被找上门的那个人；她对网络、安全、终端管理与终端安全尤其有热情。

如果你也想成为像 Eleni 一样的 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面查看详情。

> 💡 **译注**：Kubestronaut 不是某一门考试的名字，而是一条认证链的终点。CNCF 要求把 KCNA（云原生概念入门）、KCSA（Kubernetes 与云原生安全）、CKA（集群管理）、CKAD（应用开发）、CKS（安全专家）五门全部考过，才授予这个称号。之所以设计成「链」，是因为这五门覆盖的岗位职责并不重合：只会 CKA 的人能管集群但写不出优雅的 Operator，只会 CKAD 的人能写应用但配不好准入控制。这也解释了后文她为什么强调「认证全动手」——它要证明的是一个人能把这几块拼成完整的能力面，而不是攒证书。

### 你是什么时候开始接触 Kubernetes 的？第一个项目是什么？

我的旅程始于 2019 年。当时我是一名网络咨询工程师，参与网络自动化项目。在了解了自动化技术之后，我开始接触容器镜像的构建和 Docker。下一步顺理成章：找一个开源的容器编排方案。就是在那个时候我熟悉了 Kubernetes。搭一个家用实验环境，只是通往这场激动人心的 Kubestronaut 认证之旅的起点。

### 你目前主要参与或使用哪些 CNCF 项目？职业生涯中你最喜欢哪些项目？

- [Cilium](https://github.com/cilium/cilium)：用作 CNI 与 Service Mesh
- [Kyverno](https://github.com/kyverno)：用于施加策略
- [Sveltos](https://github.com/projectsveltos)：用于 Kubernetes add-on 与应用部署
- [ArgoCD](https://github.com/argoproj/argo-cd)：用于特定场景的持续部署
- [Kubebench](https://github.com/aquasecurity/kube-bench/)、[Trivy](https://github.com/trivy)、[Falco](https://github.com/falco)、[Kubesec.io](http://kubesec.io)：用于安全与合规
- [Prometheus](https://github.com/prometheus)、[Grafana](https://github.com/grafana)、[Cortex](https://github.com/cortexproject/cortex)：用于可观测性

### 这些认证对你的职业发展有什么帮助？

我会说帮助很大。大多数认证都是全动手的，如果你不知道自己在做什么，根本没法通过考试。它向你的雇主、以及与你打交道的客户证明：你确切地知道自己谈论的是什么。

### CNCF 是如何帮助或影响你的职业的？

熟悉这些开源项目，理解社区如何运作、我又能如何参与其中——这是一种思维方式的转变！

### 对于想上手 Kubernetes 的人，你还会推荐哪些书、网站或课程？

- Sander Van Vugt 在 O'Reilly Media 上的全部培训材料
- KodeKloud 团队的 DevOps 学习路径，包括认证备考材料
- Damian Wojsław、Grzegorz Adamowicz 的《The Linux DevOps Handbook》
- Matt Butcher、Matt Farina、Josh Dolitsky 的《Learning Helm》
- Michael Hausenblas、Stefan Schimanski 的《Programming Kubernetes》
- Ronald McCollam 的《Getting Started with Grafana: Real-Time Dashboards for IT and Business Operations》

还有很多！

### 你空闲时间做什么？

我热爱自然，也喜欢运动！通常你会在某处找到在徒步、享受自然的我，或者在附近球场练橄榄球的我。与家人和朋友共度高质量的时间对我非常重要。

### 对刚刚开始 Kubernetes 认证之旅的人，你会说些什么？有什么技巧吗？

练习，练习，再练习。动手做、做项目，才是关键！要有信心把自己放到场上，超越自己的极限，每天学一点新东西！

### 如今云原生生态早已不止 Kubernetes。你打算考 CNCF 的其他云原生认证吗？

只要是动手型的，就考。

### 你最初是怎么进入云原生和 Kubernetes 领域的？

从 2019—2020 年开始用 Kubernetes 的时候。

---

## 总结

- **路径是可复制的**：2019 年网络自动化 → Docker → 需要开源编排 → Kubernetes → 家用实验环境 → 五门认证。起点不是「先学 K8s」，而是「先有一个必须编排容器的真实问题」。
- **技术栈按职责分层，不按热度堆叠**：Cilium 同时承担 CNI 与 Service Mesh 两个角色，Kyverno 管策略，Sveltos 管 add-on 交付，ArgoCD 管应用持续部署，可观测性交给 Prometheus / Grafana / Cortex。选择逻辑是「一层一件事」，避免同一个功能被两个项目重叠覆盖。
- **认证的价值来自「无法作弊」**：全动手考试让证书成为能力的可验证代理，这也是她说它对雇主与客户有效的根本原因。反过来，如果一门认证可以靠题库通过，它在招聘场景里的信号价值就会迅速衰减。
- **学习资源要按「动手密度」筛**：她列出的六项——O'Reilly 课程、KodeKloud 路径、三本实操向的书——共同点是都能落到集群上练，而不是概念读物。
- **适用范围**：这是一篇人物访谈，不含基准数据或架构决策细节。它对「该不该考认证」「团队新人怎么起步」有参考价值，但具体的技术选型仍需回到各项目文档。

一句话概括：认证只是结果，把一个真实问题从头做到能用，才是在这条路径上真正积累下来的东西。

# Kubestronaut 在轨访谈：Maria Salcedo

> 原文标题：Kubestronaut in Orbit: Maria Salcedo
> 原文链接：https://www.cncf.io/blog/2024/10/22/kubestronaut-in-orbit-maria-salcedo/
> 发布日期：2024-10-22

---

## 核心要点

- Maria Salcedo 是常驻德国的全栈 DevOps 后端工程师，**2017 年**以 Jenkins 部署容器的后端工程师身份起步，当时拿不到 K8s 集群权限，只能自建 playground 摸索端到端链路。
- 她当前主力工具链覆盖交付、网络、可观测与策略四类：FluxCD、Linkerd、Istio、Prometheus、Grafana、Jaeger、OpenTelemetry、Kyverno、Podman 等。
- 她认为证书最大的价值不是「证明会」，而是**逼你去确认边界**：高度自动化的环境最容易让人忽略「哪些特性已被弃用」「官方推荐的安全实践是什么」。
- 她的自学路径是「YouTube 补基础 → 用云厂商免费额度搭自己的 playground → 上 Linux Foundation 的 LFD259」。
- 下一个目标已明确：PCA（Prometheus）、CCA（Cilium），以及 Linux Foundation 的 LFCS 与 CGOA。

## 导读

这是 CNCF「Kubestronaut in Orbit」系列的一期人物访谈，主角是德国的全栈 DevOps 后端工程师 Maria Salcedo。访谈围绕五个问题展开：她怎么从 Jenkins 时代的容器部署走到云原生，日常真正在用哪些 CNCF 项目，证书在她的职业路径上起了什么作用，以及一个新手该按什么顺序补课。她给出的具体建议（先评估自身水平、再自建 playground、优先看免费资源、警惕题库骗局）对准备入门 Kubernetes 的人尤其直接可用。文末还列了她接下来的认证计划。

---

## 认识 Maria

本周的 Kubestronaut in Orbit 嘉宾 Maria Salcedo，是一位常驻德国的全栈 DevOps 后端工程师，具备云原生 Kubernetes 部署经验。她热衷于 GitOps、云原生 CI/CD 流水线开发、IaC 自动化以及开源软件。

如果你也想成为像 Maria 一样的 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面了解更多细节。

### 你是什么时候开始接触 Kubernetes 和/或云原生的？第一个项目是什么？

我最初是在 2017 年作为后端工程师开始使用容器的，通过一台 Jenkins 服务器做部署。那时候我不在基础设施团队，所以没有 K8s 服务器的访问权限。但好奇心驱使我搭了一个很小的 playground，想看看一套端到端方案长什么样。后来随着我加入新项目，我一步步深入到 K8s 和基础设施即代码里。我推进得比较谨慎——因为 K8s 是和 CNCF 生态并行的，我看到了最终把它安全引入高强度生产环境的可能性。

> 💡 **译注**：为什么强调「自建 playground」？K8s 的大量行为——调度落点、Service 转发、RBAC 生效顺序、探针失败后的重启——只有真实集群里才能观察到，读文档只能得到名词，得不到直觉。所以她的路径是先在无权限、无风险的小环境里建立手感，再谈生产接入。

### 你现在主要使用或参与哪些 CNCF 项目？职业生涯里最喜欢哪些项目？

在 CNCF Landscape 里，我最喜欢、用得最多的是（排名不分先后）：[FluxCD](https://www.cncf.io/projects/flux/)、[Linkerd](https://www.cncf.io/projects/linkerd/)、[Istio](https://www.cncf.io/projects/istio/)、[Prometheus](https://www.cncf.io/projects/prometheus/)、[Grafana](https://github.com/grafana/)、[Jaeger](https://www.cncf.io/projects/Jaeger/)、[OpenTelemetry](https://www.cncf.io/projects/OpenTelemetry/)、[Quarkus](https://github.com/quarkusio)、[Gradle](https://github.com/gradle)、[PostgreSQL](https://github.com/postgres/)、[Kyverno](https://www.cncf.io/projects/kyverno/)、[Ansible](https://github.com/ansible)、[Terraform](https://github.com/hashicorp/terraform)、[Podman](https://github.com/containers/podman)，当然还有 [Kubernetes](https://www.cncf.io/projects/kubernetes/)。

### 这些认证或 CNCF 对你的职业发展有什么帮助？

高度自动化的环境有时会让我们忽略一些其实很重要的特性细节。在安全方面尤其如此：你必须清楚当前提供了什么、什么正在被弃用、以及真正该遵循的最佳实践是什么。因此，持续学习必须成为软件开发者职业生涯里的头等大事，而证书就是「推」你变得更好的工具之一。基于这个原因，我觉得证书非常有用。

这话听起来可能像废话，但没有 CNCF，我们就不会有 CI/CD 流水线、GitOps、IaC、监控、存储管理或 Service Mesh 这些方案。没有它们的 Kubernetes，就像用叉子而不是拖拉机去种地。我无法想象在没有 CNCF 支持的项目帮助下，还能交付新功能、还能管住多个手工搭建的生产集群。

### 对于想从事 K8s 相关工作的人，你推荐哪些书、网站或课程？

很多 YouTube 频道都有讲基础概念的优质视频。我 100% 推荐用 YouTube 视频来验证自己的知识水平。

一旦你评估完自己的水平，就能判断自己想到什么程度。比如，先把属于自己的小 playground 搭起来。大多数（如果不是全部）云厂商都提供免费额度，可以用于学习。

其他知识来源可以在 Linux Foundation 的在线课程里找。我特别推荐 [Kubernetes for Developers (LFD259)](https://training.linuxfoundation.org/training/kubernetes-for-developers/)，物有所值。

KodeKloud 也提供一些课程，那些课主要面向 K8s 认证。我自己没上过，但社区对它们的效果和讲解清晰度评价很好。

除了 K8s，你还有很多东西可以学，比如部署、流水线自动化、监控等等。

要做出一套真正可上生产的方案，GitOps、基础设施即代码和自动化和 K8s 基础本身一样重要。为此，我建议去 [CNCF Landscape](https://landscape.cncf.io/) 页面找对应的工具。在项目仓库里通常会提供教程和示例，用更互动的方式学习如何落地。

### 你空闲时间做什么？

我喜欢在徒步中亲近自然。它能让大脑放松，也能让我回顾这一周发生了什么。

### 对于刚踏上 K8s 认证之路的人，你会说什么？有什么技巧？

对初学者来说，很大程度上取决于你的起点，所以评估自己的知识水平非常关键。

问自己几个问题：你整体上使用 Docker 和容器的经验有多少？你登录过 Kubernetes 集群吗？如果有，它是自建的还是「从零装起」的？你在用 GitOps 和基础设施即代码吗？

很多人会低估自己已有的入门知识，因为仅仅日常使用 Kubernetes 的某些组件，你可能就已经知道了很多东西。

### 今天云原生生态早已不止 Kubernetes。你打算再考 CNCF 的其他云原生认证吗？

当然！我对 [Prometheus](https://www.cncf.io/training/certification/pca/)（PCA）和 [Cilium](https://www.cncf.io/training/certification/cca/)（CCA）认证都感兴趣，另外还有 Linux Foundation 的 [Sysadmin](https://training.linuxfoundation.org/certification/linux-foundation-certified-sysadmin-lfcs/)（LFCS）和 [GitOps](https://training.linuxfoundation.org/certification/certified-gitops-associate-cgoa/)（CGOA）认证。

---

## 总结

- **起点不重要，路径要清楚**：Maria 从「没有集群权限的后端工程师」出发，先搭 playground 再谈生产，这条路径对多数人可复用。
- **证书的真正作用是校准认知**：它迫使你确认哪些特性已弃用、哪些安全实践是当前推荐，而不是给你一顶「精通」的帽子。
- **工具要成组地学**：她的清单里交付（FluxCD）、网络（Linkerd/Istio）、可观测（Prometheus/Grafana/Jaeger/OpenTelemetry）、策略（Kyverno）各自成组，单点掌握一个工具很难上生产。
- **免费资源足够入门**：YouTube 验基础、云厂商免费额度练手、LFD259 补系统课，三者叠加即可覆盖 KCNA 级别的知识面。
- **认证是连续动作**：拿到 Kubestronaut 之后她仍在排 PCA、CCA、LFCS、CGOA，说明这一体系的价值在于持续给下一个目标。

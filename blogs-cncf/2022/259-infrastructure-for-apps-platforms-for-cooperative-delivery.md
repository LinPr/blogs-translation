# 应用的基础设施：平台如何实现协作式交付

> 原文标题：Infrastructure for apps: Platforms for cooperative delivery
> 原文链接：https://www.cncf.io/blog/2022/10/20/infrastructure-for-apps-platforms-for-cooperative-delivery/
> 发布日期：2022-10-20
> 原文作者：Josh Gavant

---

## 核心要点

- TAG App Delivery 在 2021 年底成立 Cooperative Delivery 工作组，结论是：基础设施团队已经用上 GitOps 与 IaC 持续交付能力，但能力交付与应用交付之间仍存在缺口。
- 三个已被验证的既有趋势是 GitOps（声明式配置的持续幂等调和）、Operator（面向调和的服务）、Pipeline（服务与应用的命令式编排）。
- 新趋势之一是平台工程（Platform Engineering），其核心机制是「自服务能力」（self-serviceable capabilities），代表项目是 Backstage。
- 新趋势之二是「Kubernetes for Everything」：CRD 让数据库、身份、消息中间件、可观测系统都能像应用一样被持续调和，代表项目是 Crossplane。
- 新趋势之三是「能力注入」：Dapr、KubeVela 让应用只声明所需能力，实际实现延迟到运行时解析，Istio 甚至能对开发者完全透明。
- 由于「cooperative delivery」这个词对多数贡献者并不熟悉，而这项协作又正是内部开发者平台（IDP）与平台工程运动的目标，工作组准备改名为 Platforms。

## 导读

这是一篇 TAG（Technical Advisory Group）工作组的阶段性成果总结，讨论的是一个具体的管理问题：基础设施能力和应用的交付节奏为什么总是对不齐，社区又在用什么办法把它对齐。作者把答案归成三个正在成形的趋势——平台工程、Kubernetes 原语泛化、延迟解析与注入，并给出每个趋势的代表项目和它们各自解决缺口的方式。读完你能拿到一张「协作式交付」的版图，也能判断自己团队处在哪个阶段。

---

> 图片来源：<https://www.cleo.com/blog/knowledge-base-cloud-integration-platform>

TAG App Delivery 在 2021 年底成立了 Cooperative Delivery 工作组，用来收集并报告围绕基础设施能力与应用协同交付的新兴趋势。TAG 注意到，虽然基础设施团队已经成功采纳软件开发实践，并通过 GitOps 与 IaC（Infrastructure as Code）持续部署功能与修复，但基础设施能力的交付往往没有与使用这些基础设施的应用交付协调好。也就是说，应用与基础设施之间存在一个交付**缺口**，需要协调与合作来弥合。

该工作组的主要目标是：a) 证明确实存在这个缺口，b) 厘清它对最终用户而言如何表现，c) 识别并推动有助于协作的新兴趋势。例如，工作组最初的假设提到了以下既有趋势：

- GitOps：从声明式描述文件出发，持续、幂等地调和配置
- Operator：面向调和的服务
- Pipeline：对服务与应用做命令式编排

本文我们将回顾从最终用户以及 Backstage、Crossplane、Dapr、KubeVela 等新兴 [CNCF 项目](https://landscape.cncf.io/card-mode?category=application-definition-image-build,continuous-integration-delivery&grouping=no)中学到的新趋势。

过去一年我们还学到一点：虽然我们追求的是基础设施团队与应用团队之间的「协作」，但“cooperative delivery”这个词对大多数贡献者来说并不熟悉。意识到这种协作也正是「内部开发者平台」（IDP）与新兴平台工程运动的目标，我们准备把工作组改名为 Platforms。

我们一直在寻求用户与贡献者的更多输入来指引方向。请通过[这个 GitHub 表单](https://github.com/cncf/tag-app-delivery/issues/new/choose)分享你的组织如何协调应用与基础设施交付，并在 [GitHub](https://github.com/cncf/tag-app-delivery/discussions) 或 [Slack](https://cloud-native.slack.com/archives/CL3SL0CP5) 上分享你的想法。

## 平台工程

在我们最初的假设之外，我们注意到的用于协调基础设施与应用的新兴趋势是平台工程（PE），尤其是它「**可自服务的能力**」这一原则。例如 [Backstage](https://www.cncf.io/projects/backstage/) 就是这类新兴平台中流行的门户框架。按 Humanitec 负责人 [Luca Galante](https://platformengineering.org/authors/luca-galante) 的说法，平台工程是「在云原生时代为软件工程组织设计并构建工具链与工作流、使其具备**自服务**能力的学科（[链接](https://platformengineering.org/blog/what-is-platform-engineering)）」。*自服务*描述的正是协作式交付的机制：开发者按照有文档的步骤，按需在自己的应用里供给并使用能力。

除了自服务范式，平台工程还**聚焦于应用开发者与运维者——也就是平台的用户——的需求**。这提升了平台工程团队对开发者及其他平台用户的共情，帮助他们收集反馈并迭代改进以满足需求，就像产品开发者对待终端客户那样。这种关注点的转移也更好地把平台开发对齐到企业真正的价值流上，而不是让基础设施团队成为一个游离在外的成本中心。这不完全是技术问题，但**平台工程团队与应用团队之间具有共情的关系**确实能让基础设施能力与应用需求的协调更顺畅。

这些平台通常用 Kubernetes、Helm、Prometheus、Backstage、Istio、Knative、Keptn 等基础性 CNCF 项目构建。

> 💡 **译注**：为什么平台工程反复强调「把开发者当客户」这件事，而不是强调技术选型？因为交付缺口本质上是组织问题而不是工具问题。基础设施团队按自己的节奏发布能力（季度级），应用团队按自己的节奏发布功能（周级），两者之间没有共享的「产品契约」：能力变更不会提前通知，破坏性改动直接打到应用上。把开发者当客户，意味着能力也要有版本、有兼容承诺、有反馈渠道——这才会让两边的交付真正对齐，而用什么工具只是实现手段。

## 一切都用 Kubernetes

我们在 [Crossplane](https://www.cncf.io/projects/crossplane/) 这类项目里注意到的另一个趋势，是采用 Kubernetes 资源模型来配置和管理所有类型的基础设施能力与应用组件。用户不再只通过 Kubernetes API 供给 Deployment、Volume 和 Ingress；自定义资源定义（CRD）现在让数据库、身份、消息中间件、可观测系统等都能被供给。

[GitOps](https://www.cncf.io/projects/opengitops/) 运动证明了应用持续调和的价值；而有了如此多的资源类型可用，开发者现在可以用与应用相同的方式来调和基础设施。对于提供自有基础设施能力的人，[Operator Framework](https://www.cncf.io/projects/operator-framework/) 是实现基于 Kubernetes 的自定义调和器的流行基础。

## 能力注入

最后，我们注意到 [Dapr](https://www.cncf.io/projects/dapr/) 与 [KubeVela](https://www.cncf.io/projects/kubevela/) 这类项目，试图通过推断以及对这些能力的延迟解析与注入，来为应用协调基础设施能力。这些项目通常要求应用开发者声明他们需要的能力，比如数据库和消息中间件，然后在运行时解析出实际实现，也许是通过 sidecar 容器或 eBPF 程序。有些项目如 [Istio](https://www.redhat.com/en/blog/istio-service-mesh-applies-become-cncf-project) 甚至能对应用开发者透明地注入能力。

延迟解析与注入松开了应用与基础设施的耦合，是另一种形式的「协作式」交付。设想一下：根据应用的上下文从不同的提供方获取数据库——在 AWS 上是 RDS 实例，在 GCP 上是 CloudSQL 实例，在本地则是 [CloudNativePG](https://cloudnative-pg.io/) 实例。

下图对比了这两条路径的差异所在：

{{< figure src="/images/posts/cncf/259-infrastructure-for-apps-platforms-for-cooperative-delivery/01-two-paths.svg"
    caption="供给路径在应用部署前就把能力创建好，靠 GitOps 调和消除漂移；注入路径让应用只声明需求，由 sidecar 或运行时在部署时绑定具体实现。" >}}

## 结论

Cooperative Delivery 工作组——即将改名为 Platforms 工作组——的使命是收集反馈、指出那些能弥合基础设施能力与应用协调缺口的新兴趋势。欢迎[加入我们](https://github.com/cncf/tag-app-delivery)所在的 TAG App Delivery，一起推进这个话题以及其它与应用和平台开发者、运维者相关的议题。

---

## 总结

- **缺口的本质是节奏与契约不对齐。** 基础设施用 GitOps/IaC 做到了持续交付，但能力变更与应用消费之间缺少版本、通知与兼容承诺，于是出现「基础设施已经上线、应用还没适配」或反之的错位。
- **平台工程给出的解法是「自服务」而非「代劳」。** 开发者按文档自助获取能力，平台团队则像做产品一样收集反馈迭代——这把基础设施从成本中心转成价值流的一部分。
- **Kubernetes 资源模型是统一的接缝。** 一旦数据库、消息队列、可观测系统都是 CRD，它们就能与应用一起被同一个 GitOps 调和循环处理，交付方式自然统一。
- **延迟解析是更彻底的解耦。** 应用只声明「需要数据库」，由运行时决定用 RDS、CloudSQL 还是 CloudNativePG，这对混合云与本地部署场景的价值最大。
- **代价是排障复杂度上移。** 注入与延迟解析把「能力到底怎么实现的」藏起来了，出问题时要追的链路从应用代码延伸到 sidecar、eBPF 程序或平台控制器，可观测性必须同步建设。
- **术语改名的信号值得注意。** 工作组从 Cooperative Delivery 改名为 Platforms，说明社区判断「平台」这个词更能承载这项工作的组织含义，而不只是一项技术协作。

一句话概括：协作式交付要解决的是「基础设施能力与应用怎样对齐节奏」，社区目前给出的三条路径是自服务平台、Kubernetes 原语泛化、以及运行时注入。

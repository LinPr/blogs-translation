# Knative 被接纳为 CNCF 孵化项目

> 原文标题：Knative accepted as a CNCF incubating project
> 原文链接：https://www.cncf.io/blog/2022/03/02/knative-accepted-as-a-cncf-incubating-project/
> 发布日期：2022-03-02

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，Knative 正式成为 CNCF 孵化项目，项目与商标进入中立基金会。
- Knative 2018 年由 Google 发起，与 IBM、Red Hat、VMware、SAP 紧密合作开发，社区贡献者已超 1,800 人。
- 2021 年 11 月发布 1.0，全部仓库被社区认定为稳定、可用于商业用途；当前版本 v1.2，每六周一次周期性发布。
- 治理结构为 11 个工作组、17 位工作组负责人；指导委员会（KSC）、技术监督委员会（TOC）各 5 人，商标委员会（KTC）3 人；上次 SC 选举有 94 名有投票资格的贡献者。
- 主要指标：11k+ GitHub Stars、79 次发布、每月 500–1,200 个 PR、每月 150–400 个 issue、1.8k+ 贡献者、4k+ Slack 成员。
- 生产用户包括阿里巴巴云、Bloomberg、IBM、VMware 等；后续路线图的重点是提升开发者生产力的 Knative Functions（pre-release），它用 CNCF Buildpacks 把应用代码转成容器。

## 导读

这是一则项目晋级公告：Knative 在 2021 年 11 月达到 1.0 后，于 2022 年 3 月被 CNCF TOC 投票接纳为孵化项目。文章除了结论，还给出了值得关注的治理数字、里程碑指标与用户证言，并说明了 Serving 与 Eventing 两个组件的分工。读完你能判断这次晋级对项目的实际意义：不是功能变化，而是治理中立性、商标归属与生态协同的确定化，以及随之而来的采用预期。

---

CNCF [技术监督委员会](https://github.com/cncf/toc)（TOC）已投票通过，接纳 Knative 为 CNCF 孵化项目。

[Knative](https://knative.dev/) 是一个开源的、基于 Kubernetes 的平台，用于构建、部署和管理无服务器（serverless）与事件驱动应用。它帮助开发团队以更少的技术知识和时间投入来管理、监控和运维 Kubernetes。

Knative 于 2018 年由 Google 创立，随后与 IBM、Red Hat、VMWare 和 SAP 紧密合作开发。此后，凭借社区中 1,800 多名不同个体的协作与贡献，项目不断成长。

项目于 2021 年 11 月达到 1.0 版本，这意味着其所有仓库都被社区认定为稳定、适合商业使用。目前版本为 v1.2，每六周进行一次周期性发布。

Knative 已经拥有大量最终用户，并被多家公司作为产品的一部分部署。[生产用户](https://knative.dev/docs/about/case-studies/deepc/)包括阿里巴巴云、Bloomberg、IBM、VMware 以及[更多](https://github.com/knative/community/blob/main/ADOPTERS.MD)。

> 💡 **译注**：为什么「1.0」在 CNCF 的语境里比版本号本身更重要？孵化与毕业评审看的是项目能否被外部组织安全依赖，而 `1.x` 是一个社会契约——社区宣布 API 不再随意破坏兼容性。没有这个承诺，企业不敢把它放进产品；有了它，晋级才有了讨论的前提。所以时间线上是「先 1.0（2021-11），再晋级（2022-03）」，顺序不是巧合。

「Knative 给了我们一致性的基础，」deepc 高级软件工程师 Andrew Webber 说。「一个手里有算法的人，应该能在一小时内把它跑到 [deepc] 平台上。」

「社区支持真的非常棒，」Outfit7 软件工程师 Tilen Kavčič 说。「上手 Knative 的体验令人印象深刻。在 Slack 频道里，回答我们问题的是真正的工程师。」

「我非常信奉与开源项目合作，」Puppet 高级首席软件工程师 Noah Fontes 说。「我们为众多项目做过贡献，包括 Tekton、Knative、Ambassador 和 gVisor，它们都是让我们的产品能跑起来所依赖的。」

Knative 的治理有三个核心组成部分，负责监督项目方向：

- [11 个工作组](https://github.com/knative/community/blob/main/working-groups/WORKING-GROUPS.md)的 17 位工作组负责人
- 5 位 [Knative 指导委员会](https://github.com/knative/community/blob/main/STEERING-COMMITTEE.md)（KSC）成员、5 位[技术监督委员会](https://github.com/knative/community/blob/main/TECH-OVERSIGHT-COMMITTEE.md)（TOC）成员，以及 3 位 [Knative 商标委员会](https://github.com/knative/community/blob/main/TRADEMARK-COMMITTEE.md)（KTC）成员
- 94 名在上次 SC 选举中有投票资格的贡献者——这意味着他们与 Knative 项目至少有过 50 次 GitHub 交互

「在 Knative 1.0 达成稳定性之后，我们相信加入 CNCF 是让项目继续成长的下一步，」Knative 指导委员会成员、DOCS-UX 负责人 Carlos Santana 说。「成为孵化项目会鼓励更多公司采用、贡献并推广这个项目。它也会让 Knative 社区更贴近生态中的其他云原生项目——包括它所构建于其上的所有项目——从而形成一个反馈与特性的良性循环。」

「我很自豪看到最终用户把 Knative 用于生产负载，也看到厂商把它打包进产品。Knative 为如此多的组织提供了如此大的价值，」Knative TOC 成员、Serving 负责人 Dave Protasowski 说。「项目与商标最终落在一个像 CNCF 这样的开放基金会里，让所有人都对它的独立未来有了信心。我期待看到新的贡献者和最终用户的进一步采用。」

「鉴于它与 Kubernetes 项目以及更广泛的云原生生态高度契合，我们很高兴接纳 Knative 为 CNCF 孵化项目，」CNCF TOC 成员、项目赞助人 Davanum Srinivas 说。「Knative 社区本已欣欣向荣，把各社区聚在一起将有助于培育创新与协作，帮助项目实现让无服务器负载触手可及的目标。」

**主要组件：**

- **Knative** 有两个主要组件，分别叫 Knative Serving 和 Knative Eventing。它们管理不同的任务与产出，可以独立运行；合在一起，它们让 Knative 成为开发团队和 IT 专业人员的强大工具。
  - **Knative Serving** 让无服务器容器在 Kubernetes 上轻松运行。Knative 负责网络、自动伸缩（甚至缩到零）和修订版本追踪这些细节，让开发者专注于核心业务逻辑。
  - **Knative Eventing** 支持基于 [CloudEvents](https://cloudevents.io) 的通用事件订阅、投递与管理。团队可以通过声明式事件连接和开发者友好的对象模型，把计算挂到数据流上，从而构建现代应用。
- [knative-sandbox](https://github.com/knative-sandbox) 中有一个健壮的插件与扩展生态，包括一个 CLI 和[安装 Operator](https://knative.dev/docs/install/operator/knative-with-operators)。

**重要里程碑：**

- 11k+ GitHub Stars
- 79 次发布
- 每月 500–1,200 个 pull request
- 每月 150–400 个 issue
- 1.8k+ 贡献者
- 4k+ Slack 成员

「Knative 是一项强大的技术，与各种其他 CNCF 项目和云原生生态良好集成，让在 Kubernetes 上运行无服务器容器更容易，」CNCF CTO Chris Aniszczyk 说。「我们认为，在 CNCF 下培育其社区、并在基金会下转向完全开放的治理模式，会让项目大受裨益，使它通过触达新的贡献者和最终用户而进一步成长。我们期待与 Knative 社区合作，并欢迎团队的贡献。」

项目为 Serving 和 Eventing 都规划了完整的新特性路线图。Knative 的一个关键特征是它对开发者生产力的关注。Knative Functions 目前处于 pre-release 阶段，目标是针对 Knative 的 Eventing 与 Serving 构建块优化开发者生产力与易用性，为 Knative 带来事件驱动的、类 FaaS 的体验。Functions 借助 CNCF Buildpacks 把用户的应用代码转换成容器。

作为 CNCF 托管的项目，Knative 隶属于一个与其技术利益一致的中立基金会，同时也隶属于更大的 Linux Foundation——后者提供治理、市场支持与社区外联。Knative 加入了以下孵化技术之列：Argo、Buildpacks、Chaos Mesh、CIlium、CloudEvents、CNI、Contour、Cortex、CRI-O、Crossplane、Dapr、Dragonfly、emissary-ingress、Falco、Flagger、Flux、gRPC、KEDA、KubeEdge、Litmus、Longhorn、NATS、Notary、OpenMetrics、OpenTelemetry、Operator Framework、SPIFFE、SPIRE 和 Thanos。关于各成熟度级别的要求，请参见 [CNCF 毕业标准](https://github.com/cncf/toc/blob/master/process/graduation_criteria.adoc)。

---

## 总结

- **晋级的实质是治理与商标，不是代码。** 托管进中立基金会意味着路线图不再由单一厂商单方面决定，商标也归基金会；对打算长期依赖它的企业，这是尽调清单上最实际的一条。
- **1.0 是前置门槛，不是庆祝节点。** 「所有仓库被认定稳定、可用于商业用途」才是企业敢依赖的凭据，也解释了公告里为什么反复强调版本与发布节奏（v1.2、每六周一次）。
- **Serving 与 Eventing 可以分开用。** 只要无服务器容器与自动缩容就只用 Serving；需要事件订阅、投递与 CloudEvents 才引入 Eventing。把两者当成一个必须整体部署的套件是常见的误解。
- **容易踩的坑：** Knative 依赖 Service Mesh/Ingress 层来实现流量切分与缩零唤醒，这部分是本地的运维负担；公告里的「更少技术知识」说的是使用体验，不是部署成本。
- **Functions 仍处 pre-release。** 借助 Buildpacks 把源码转成容器的思路很好，但 2022 年 3 月的这个时点不宜放进生产路径，评估可以，依赖要谨慎。

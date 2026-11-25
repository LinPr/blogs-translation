# Flux 宣布 v2 正式可用（GA）！

> 原文标题：Flux Announces GA of v2!
> 原文链接：https://www.cncf.io/blog/2023/07/20/flux-announces-ga-of-v2/
> 发布日期：2023-07-20

---

## 核心要点

- Flux v2.0.0 正式 GA，GitOps 相关 API 全部提升到 `v1`，Flux 控制器新增水平扩展与分片（sharding）能力。
- Flux CLI 与 Flux Terraform Provider 提供的 Git bootstrap 能力被判定为稳定、可用于生产。
- 从该版本起，Flux 项目供应链的构建、发布与来源（provenance）环节**临时性满足 SLSA Build Level 3**。
- 与 AWS、Azure、Google Cloud 的 Kubernetes Workload Identity 完成集成，可对 OCI 源（容器镜像、OCI artifact、Helm chart）做**免密码认证**。
- 告警能力扩展到 PagerDuty 与 Google Pub/Sub，Alert `v1beta2` API 支持事件过滤与自定义元数据。
- 这是在 CNCF 毕业（graduated）数月之后的又一个里程碑，Best Buy、Safaricom、ThoughtWorks、AWS、GitLab 等用户与伙伴给出了背书。

## 导读

Flux 是 GitOps 领域最主流的实现之一：它把集群的期望状态放在 Git 里，由控制器持续把实际状态拉回期望状态。2023 年 7 月，Flux v2.0.0 宣布 GA，这意味着 2020 年重写为微服务架构之后的 API 与核心能力终于冻结。这篇公告把 GA 的技术内容（API 升 `v1`、分片、SLSA L3、Workload Identity、告警扩展）与生态各方的评价放在一起。读完你能判断：这次 GA 里哪几项是真会影响生产环境的，哪几项只是版本号的意义。

Flux 项目非常高兴地宣布 Flux v2 正式可用（GA）发布。

Flux 走向 GA，是 CNCF 生态里的一个重要里程碑。这一进展既体现了 CNCF 对云原生技术成长与成熟的承诺，也表明 Flux 致力于满足全球开发者不断演进的需求。更多信息见这场 CNCF 网络研讨会。

> 「Flux 2.0 的 GA，让我们庆祝 GitOps 领域云原生创新的又一步前进。」CNCF CTO Chris Aniszczyk 说。「Flux 从诞生到最新版本的历程，是一段显著的成长与发展。我们赞赏 Flux 为满足进阶的 SLSA 要求、改进安全实践所做的工作，也赞赏他们为培育广泛社区而持续付出的努力。」

Flux v2.0.0 把 [GitOps 相关 API 提升到 v1](https://github.com/fluxcd/flux2/releases/tag/v2.0.0#api-changes)，并为 Flux 控制器增加了[水平扩展与分片能力](https://fluxcd.io/flux/cheatsheets/sharding/)。由 [Flux CLI](https://fluxcd.io/flux/installation/#bootstrap) 和 [Flux Terraform Provider](https://fluxcd.io/flux/installation/#bootstrap-with-terraform) 提供的 Git bootstrap 能力，现在被视为稳定、可用于生产。

从该版本开始，Flux 项目供应链的构建、发布与来源（provenance）环节[临时性满足 SLSA Build Level 3](https://fluxcd.io/flux/security/slsa-assessment/)。

Flux GA 已与 AWS、Azure、Google Cloud 的 Kubernetes Workload Identity 完整集成，以便对 OCI 源（容器镜像、OCI artifact、Helm chart）做[免密码认证](https://fluxcd.io/flux/security/contextual-authorization)。

Flux 的告警能力扩展了对 [PagerDuty](https://fluxcd.io/flux/components/notification/provider/#pagerduity) 与 [Google Pub/Sub](https://fluxcd.io/flux/components/notification/provider/#google-pubsub) 的支持。改进后的 Alert `v1beta2` API 让用户对[事件过滤](https://fluxcd.io/flux/components/notification/alert/#event-inclusion)有更好的控制，并允许用[自定义元数据](https://fluxcd.io/flux/components/notification/alert/#event-metadata)丰富告警内容。

> 💡 **译注**：这次 GA 里影响最大的其实是「API 升到 `v1`」这件事，而不是版本号从 0.x 跳到 2.0。Kubernetes 生态的惯例是：CRD 的 API 版本一旦到 `v1`，字段语义与默认行为就承诺向后兼容，后续只允许新增字段、不允许破坏性改动。对平台团队来说，这意味着 `GitRepository`、`Kustomization`、`HelmRelease` 这些对象终于可以放心写进内部标准模板——在此之前，每次小版本升级都要重新核对 CRD schema。

## 终端用户的声音

> 「GitOps 实践与 Flux 提升了我们的工程能力：把基础设施当代码、消除人工介入、缩短变更前置时间——而且不牺牲安全要求。」
>
> *—— Tahir Raza，Best Buy 云与平台工程部 Staff Engineer*

> 「Safaricom PLC 主要面向肯尼亚市场、并向更广阔的东非地区提供移动电话、移动支付、消费电子、电子商务、云计算、数据、音乐流媒体与光纤服务。所以 Flux 在部署频率、标准化与安全等关键领域一直是不可或缺的一部分，也是帮助我们保持竞争力的 GitOps 能力之一。我们为 Flux 2.0 与项目持续的成熟感到兴奋。」
>
> *—— Winnie Gakuru，Safaricom PLC DevSecOps Engineer II*

> 「在构建多集群乃至多区域部署模式时，Flux 常常是我的首选技术。它帮我让团队用一致、可重复的配置，把应用从一个集群演进到多个集群。」
>
> *—— Bryan Oliver，ThoughtWorks Principal*

> 「Flux 让扩展与维护我们接入软件流水线的大量 k8s 集群变成了一件愉快的事。在构建互联网级系统时，GitOps 是唯一能让我们不被巨大复杂性拖慢速度的办法。就像没有认真的开发者会不用版本控制写代码一样，不用 GitOps 去部署和记录系统，等于给自己安排一堆压力山大的 sprint。」
>
> *—— A. Stevko，Trugard Labs Inc 云工程总监*

> 「FluxCD 已经成为我们基础设施栈里的磐石。它的可靠性、以及把各种小事都做好的能力，让它成为我们给所有客户环境都装上的核心软件。我们用 FluxCD 已经好几年了，它从未让我们失望。它一直在那里，安静地在后台工作，确保我们的 Kubernetes 集群始终最新、运行顺畅。」
>
> *—— Jonathan Meyers，DoneOps CEO、FluxCD*

## 维护者的声音

> 「把最初的 Flux 重建成微服务架构、把 Flagger 纳入子项目、在 CNCF 获得毕业项目认定、如今又以 Flux 2.0 走到 GA——这是一段奇妙的旅程。我很感激能与优秀的团队、维护者、贡献者和伙伴共事，也很高兴看到大型企业和云厂商依赖 Flux 来开启或成熟他们的 Kubernetes 之旅。与这些用户（如 Amazon AWS、D2iQ、Microsoft Azure、VMware、Weaveworks、GitLab、Volvo、SAP、Xenit 等等）同行，让我对 Flux 未来的创新与成长保持动力。」
>
> *—— Stefan Prodan，Weaveworks Principal Developer Experience Engineer、Flux 维护者、Flagger 创建者*

> 「Xenit 很自豪能作为 Flux 项目的贡献者与维护者，Flux 是企业和云厂商（如 Volvo、GitLab、Microsoft、AWS）首选的 GitOps 工具。我们尤其自豪能参与 Flux 的几个重要里程碑：不仅在几个月前从 CNCF 毕业，如今还把 Flux 带到 2.0 与正式可用。我们享受作为 Flux 社区一员，并期待这个成长中的社区的下一个阶段。」
>
> *—— Simon Gottschlag，Xenit CTO*

## 生态伙伴的声音

> 「全世界的开发者都喜爱 Flux 2.0。Weaveworks 为我们在支持 Flux 上的长期投入感到无比自豪，也为围绕它不断壮大的集成生态——Terraform、OCI、CloudFormation 以及许多其他项目——感到自豪。从银行到云，从汽车到飞机，Flux 出现在如此多的地方。我们会继续把心血投入 Flux，无论它在 CNCF 中，还是在我们 Weave GitOps 仪表盘与企业自动化平台里。」
>
> *—— Alexis Richardson，Weaveworks CEO*

> 「EKS Anywhere 一直用 Flux 为满意的企业客户提供 GitOps 能力。自 EKS-A v0.16.0 发布以来我们一直在测试 Flux 2.0，它非常稳固。Flux 作为 CNCF 毕业项目，如今它的 GitOps 组件又到了 GA，既可靠又达到企业级水准，让我们能为依赖我们产品质量的客户交付最好的体验。」
>
> *—— Joey Wang，Amazon Web Services Senior Software Engineer*

> 「GitLab 选择 Flux 作为我们 GitLab agent for Kubernetes 中的官方 GitOps 集成。我们在开发环境中测试 Flux 2.0 时，Flux 的成熟度与可靠性再次得到体现。现在 Flux GA 了，我们可以基于坚实的地基，继续为企业客户打造最好的用户体验。」
>
> *—— Viktor Nagy，GitLab Environments 组 Senior Product Manager*

## 关于 Flux 与本次发布的更多信息

- [参加关于 Flux 2.0 的 CNCF 网络研讨会](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cncf-on-demand-webinar-flux-20-what-you-need-to-know/)
- [Flux 2.0 发布说明](https://github.com/fluxcd/flux2/releases/tag/v2.0.0)
- [Flux](https://fluxcd.io/) 与 [Flagger](https://fluxcd.io/flagger/)
- [Flux 与 Flagger 广受欢迎的生态收益](https://fluxcd.io/ecosystem/)：
  - Terraform controller：用基于 Flux 的 GitOps 管理 Terraform
  - Weave GitOps Open Source、Assured 与 Enterprise：基于 Flux 2.0 的 UI、付费支持、模板、Backstage 集成等等
  - VS Code Extension：直接在 IDE 里做基于 GitOps 的部署
  - 以及更多！

---

## 总结

- **GA 的实际含金量在 API 冻结**：GitOps 相关 API 提升到 `v1` 之后，`GitRepository`、`Kustomization`、`HelmRelease` 等对象的字段语义与默认行为获得向后兼容承诺，平台团队可以据此固化内部模板。
- **规模化路径已经打通**：控制器支持水平扩展与分片，意味着单集群内 Flux 不再受单实例吞吐限制，大规模集群可以按租户或按命名空间拆分 shard。
- **安全侧有两处进展**：供应链临时性满足 SLSA Build Level 3；与 AWS/Azure/GCP Workload Identity 集成后，拉取 OCI 源不再需要长期静态凭据。
- **bootstrap 不再算「实验特性」**：CLI 与 Terraform Provider 两条引导路径都被认定稳定，基础设施团队可以把集群自举纳入 IaC 流水线。
- 适用边界要清楚：GA 说的是 Flux v2 自身的 API 稳定性，不等于所有子项目（如 Flagger）同步到达同等成熟度，升级前仍需按组件逐一确认兼容性。
- 一句话概括：Flux 2.0 GA 把「GitOps 能不能上生产」这个问题关掉了，剩下的问题变成了「怎么在大规模多集群下组织它」。

# 6 个开源项目，帮你把云原生 API 管理做起来

> 原文标题：6 open source projects to boost your cloud-native API management game
> 原文链接：https://www.cncf.io/blog/2023/05/24/6-open-source-projects-to-boost-your-cloud-native-api-management-game/
> 发布日期：2023-05-24
> 原文作者：Sonja Chevre、Ahmet Soormally

---

## 核心要点

- 文章来自 Tyk 团队在 KubeCon+CloudNativeCon EU 2023（阿姆斯特丹）的现场观察，挑出 6 个在 API 管理链路上最常被讨论的开源项目：Argo CD、OpenTelemetry、OPA、Keycloak、Backstage、Wasm。
- 这 6 个项目**不是互相替代关系**，而是分别补上「持续交付」「可观测性」「策略」「身份」「门户」「扩展点」六段能力。
- Argo CD 支撑 APIOps：把 API 生命周期也纳入 GitOps，用 Git 提交而非 `kubectl apply` 驱动变更。
- OPA 的价值在于**把策略决策从服务代码里剥出来**，同一套策略语言可以同时管「这个 API 能不能发布到那个网关」和「这个 token 能不能访问这个端点」。
- Keycloak 当时已成为 CNCF incubating 项目，单个轻量容器即可提供 SSO 与 Dynamic Client Registration（DCR）。
- 关于服务网格，作者不站队 sidecar 与 sidecar-less：API 管理应当与任何形态的网格、乃至非云原生环境无缝协作。

## 导读

这是一篇 KubeCon 现场见闻式的清单文章，作者是 API 网关厂商 Tyk 的两位员工，回答的问题是：在云原生环境里做 API 管理，除了网关本身，还该关注哪些开源项目。文章一个项目一节，先讲它是什么，再讲它和 API 平台团队的关系，篇幅不长但覆盖了从交付、观测、鉴权到开发者门户的完整链路。读它的时候不必把 6 个项目当成必须全上的技术栈——作者自己也说这是「现场热度」的归纳，而不是架构选型建议。真正有用的是那张「谁补哪一段」的心智地图，可以拿去对照自己平台还缺哪一环。

---

我们非常高兴今年受邀在 Cloud Native Computing Foundation 于阿姆斯特丹举办的 KubeCon+CloudNativeCon 上做演讲！

[我们为 KubeCon 特制的贴纸](https://www.linkedin.com/posts/sonjachevre_kubecon-kubeconeu-stickers-activity-7052294452760969216-7JCZ?utm_source=share&utm_medium=member_desktop)大受欢迎。但更棒的体验是和大量社区成员交流，了解云原生环境的最新趋势。

能与其他同行交换想法、讨论障碍、分享技巧，这种机会是无价的。云原生世界一直在演进，要为用户提供尽可能好的体验，就必须跟上最新进展。

我们想把在 KubeCon 上获得的认知分享出来，让你能保持领先，并针对云原生场景优化自己的 API 管理实践。

> 欢迎来到 [#KubeConEU](https://twitter.com/hashtag/KubeConEU?src=hash&ref_src=twsrc%5Etfw) 的第一天 🎉 我们很兴奋能与技术社区连接、分享知识，一起塑造云原生的未来。开始吧！🌷 [pic.twitter.com/ip3AwwbNP4](https://t.co/ip3AwwbNP4)
>
> — Tyk (@tyk\_io) [2023 年 4 月 19 日](https://twitter.com/tyk_io/status/1648577692864741378?ref_src=twsrc%5Etfw)

下面就是我们在 KubeCon 上听到大家讨论最多的 6 个开源项目，以及我们认为它们可以怎样帮你把 API 管理做得更好。

{{< figure src="/images/posts/cncf/408-6-open-source-projects-to-boost-your-cloud-native-api-management-game/01-six-projects.svg"
    caption="6 个项目分别对应 API 管理链路的一段能力：Argo CD 管交付，OpenTelemetry 管遥测，OPA 管策略，Keycloak 管身份，Backstage 管发现，Wasm 管扩展。它们之间没有依赖顺序，可以按需引入。" >}}

## Argo CD

[Argo CD](https://www.cncf.io/projects/argo/) 是一个开源的 GitOps 持续交付工具。它同时监视你的集群和存放在 Git 仓库里的声明式基础设施定义，并消解两者的差异，从而把应用部署自动化。

API 平台团队正在设法复用 DevOps 与 GitOps 那套已经被验证过的原则。把它应用到 API 生命周期上，这个概念就叫 APIOps。

APIOps 帮助团队在 API 生态里实现更快、可重复的部署——无论是把新团队接进来，还是往既有环境里发布。归根结底，一切都是在问：能不能更有信心地更快发布。

任何想落地 APIOps 的 API 平台团队都应该看看 Argo CD。

## OpenTelemetry

[OpenTelemetry](https://www.cncf.io/projects/opentelemetry/) 是一组工具、API 和 SDK 的集合，用于插桩、生成、收集并导出遥测数据（metrics、logs、traces），帮你分析软件的性能与行为。

我们认为 OpenTelemetry 在 [API 可观测性的未来](https://tyk.io/event/opentelemetry-the-future-of-api-observability/)里扮演着重要角色。API 平台团队往往要服务几十甚至上百个研发团队，而这些团队用的可观测性工具各不相同。借助 OpenTelemetry Collector，API 平台团队可以定义可观测性管道、控制导出的遥测数据，从而对敏感信息做脱敏。

要做到这一点，API 网关需要开箱即用地提供高质量遥测数据，并在分布式 trace 里带上 API 相关元数据，比如 API 名称、API 负责人，甚至是团队或组织。

另外，如果你对 GraphQL 目前在 OpenTelemetry 里的支持情况感兴趣，[Ahmet](https://www.linkedin.com/in/ahmet-soormally/) 和[我](https://www.linkedin.com/in/sonjachevre/)专门做过一次分享，录像见原文页面嵌入的视频。

## OpenPolicy Agent

我们参加了在 Miro 办公室举办的 OpenPolicy Agent meetup，那里的阿姆斯特丹景色绝佳：

> 这是 [@MiroHQ](https://twitter.com/MiroHQ?ref_src=twsrc%5Etfw) 办公室在 [@OpenPolicyAgent](https://twitter.com/OpenPolicyAgent?ref_src=twsrc%5Etfw) meetup 期间的景色 [#KubeConEU](https://twitter.com/hashtag/KubeConEU?src=hash&ref_src=twsrc%5Etfw) [pic.twitter.com/8JewQidk33](https://t.co/8JewQidk33)
>
> *— Sonja (@SonjaChevre)* [2023 年 4 月 18 日](https://twitter.com/SonjaChevre/status/1648413340941578241?ref_src=twsrc%5Etfw)

Open Policy Agent（OPA）是面向云原生环境的策略引擎。它为跨整个技术栈的策略执行提供了统一框架。OPA 让你可以把策略决策从服务、API、微服务里解耦出来，把策略当作独立于应用代码的东西来管理。

在 API 管理里，OPA 可以用来以声明式方式在多个层次定义并执行策略。从管理面看：我到底有没有权限把这类 API 发布到那个网关？到代理面看：这个 token 的持有者有没有权限访问这条 REST API 的这个端点？

> 💡 **译注**：OPA 的关键设计是「决策与执行分离」。OPA 本身不拦截流量，它只回答一个问题——给定输入（用户、资源、动作、上下文），这个请求该不该放行。真正的拦截动作由 Envoy、API 网关、Kubernetes 准入控制器这些「执行点」完成。这样做的原因是策略会频繁变化（合规要求、组织调整），而服务代码不该为了策略变更重新发布；同时策略集中在一处，比散落在几十个服务里更容易审计。

在 KubeCon 期间于阿姆斯特丹举办的 [OpenPolicy Agent meetup](https://stayhappening.com/e/policies-for-the-people-an-opa-amsterdam-meetup-E10IFXFJ5MB) 上，我们很有兴致地听了 Miro 和 Bankdata 如何落地 OPA，也了解到 [GraphQL 字段级授权](https://www.openpolicyagent.org/docs/latest/graphql-api-authorization/)正在开发中。

## Keycloak

[Keycloak](https://www.cncf.io/projects/keycloak/) 是一个 IAM 解决方案，为应用和 API 提供集中式的认证与授权。它把一套完整、开箱即用的 IAM 服务塞进单个轻量容器镜像里，因此非常容易部署和横向扩展。

Keycloak 最近以 incubating 项目的身份加入 CNCF，但它在业界其实早已被大量采用。

任何在云原生环境里管 API 安全的人，都应该看看 Keycloak——无论是为应用配置单点登录（SSO），还是通过开发者门户用 Dynamic Client Registration（DCR）把客户端接入进来。

## Backstage

[Backstage](https://www.cncf.io/projects/backstage/) 是一个用于构建开发者门户的平台。它把组织内的工具、服务、应用、数据和文档统一到一个 UI 里，让开发者可以方便地创建、管理和探索软件。内部开发者门户同时也是[支撑 InnerSource 的关键工具](https://youtu.be/0W2tFKDlcxc)。InnerSource 是一种把开源软件开发的原则应用到组织内部软件项目上的方法论，它鼓励研发团队之间共享代码、最佳实践和知识，从而更高效地协作。

Backstage 于 2016 年在 Spotify 诞生，当时公司增长极快，新工程师的入职成了难题。这个项目后来成为 Spotify 遏制软件混乱、让工程师干得更快更高效的关键工具。Spotify 在 2020 年 3 月将 Backstage 开源，把经验分享给更广泛的社区，Backstage 则在 2022 年加入 CNCF。

这对 API 平台团队意味着什么？我们看到很多团队把 Backstage 集成进来，用来提高公司内部 API 的可见性，同时把文档、最佳实践和认证相关的信息集中展示；也用它来共享模板、指南和工具，让新 API 更快接入平台。

## Wasm

[WebAssembly](https://webassembly.org/) 起步于浏览器。有些标准落地很慢，有些则像一次快速的演化事件。Wasm 获得了社区的大力支持，它的应用场景正在服务器和边缘侧变得流行。

2019 年，WebAssembly 正式成为 Web 的第四种语言。WebAssembly 提供了一个很多语言都能支持的编译目标。Wasm 本身干不了太多事，除非宿主（host）提供函数给它调用——这正是 Wasm 默认安全的来源。同样在 2019 年，WebAssembly 系统接口（WASI）被提出来，让我们能把 Wasm 模块嵌入到浏览器之外的场景里。

今天，Wasm 正朝着「你唯一需要的插件系统」这个方向走。如果你想扩展 Open Policy Agent、改造 OTel Collector、实现自定义的 API 计费模型，甚至[给 Tyk 写自定义中间件](https://github.com/TykTechnologies/tyk/pull/3626)，都可以用 Wasm 插件。

可以看看 Bailey Hayes 关于 [Wasm 演化：过去、现在与未来](https://www.youtube.com/watch?v=6_BRLqxiZPU)的精彩演讲，她在其中介绍了 WebAssembly 组件模型。更好的语言支持和互操作性承诺，可能会显著改变我们写软件的方式。

## 那 Istio 和 Linkerd 呢？

关于服务网格，每个人都在问同一个问题：无 sidecar 的服务网格是不是未来？

Istio 推出了 [ambient mesh](https://istio.io/latest/blog/2022/introducing-ambient-mesh/)，这是基于 [eBPF](https://ebpf.io/) 的无 sidecar 数据面方案，目的是降低 Istio 用户的基础设施成本。Linkerd 则坚持认为，无 sidecar 是运维性和安全性上的[一大倒退](https://buoyant.io/blog/ebpf-sidecars-and-the-future-of-the-service-mesh)。

[服务网格常常和 API 管理被放在一起讨论](https://tyk.io/blog/service-mesh-and-apim-which-one-to-use/)，但对我们来说这并不重要：API 管理应当能和任何形态的网格无缝协作——无论是有 sidecar 的、无 sidecar 的、单体应用，甚至也要能无缝互操作到云原生环境之外。

有一点是确定的：我们会持续关注 eBPF 以及这个方向上的后续创新。

感谢 KubeCon Europe 2023——能参与其中非常愉快！下次上海、芝加哥或巴黎见。

*本文亦有 Ahmet Soormally 与 Budha Bhattacharya 的贡献。*

---

## 总结

- **这是一张能力地图，不是技术栈推荐**。6 个项目各自解决一段问题，没有一个项目能替代另一个；把它们当成「按需引入的清单」比当成「必须凑齐的组合」更贴近作者本意。
- **APIOps 是把 GitOps 的思路平移到 API 生命周期**。Argo CD 提供的是机制（Git 为准、持续对账），真正的收益来自「变更有记录、状态可复制」这两个性质。
- **API 可观测性的瓶颈往往在网关侧**。Collector 能治理数据流向、做脱敏，但前提是网关本身输出的遥测足够好，并且 trace 上带了 API 名称、负责人这类业务元数据。
- **策略与身份是两件不同的事**。OPA 回答「能不能做」，Keycloak 回答「你是谁」，两者组合才能覆盖 API 安全；把它们混在一个组件里通常会导致策略难以复用。
- **Wasm 的定位是「统一的扩展面」**。同一份插件可以跑在 OPA、Collector 和网关里，这是它相比传统插件机制的核心优势，代价是需要接受组件模型这一层额外的抽象。
- **服务网格的形态之争不该绑架 API 管理选型**。作者的态度很实用：只要能互操作，sidecar 与否是基础设施团队自己的成本与安全权衡。

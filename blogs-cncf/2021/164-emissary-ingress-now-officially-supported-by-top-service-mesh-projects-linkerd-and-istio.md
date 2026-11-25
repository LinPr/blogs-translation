# Emissary-ingress 正式获得主流服务网格项目 Linkerd 与 Istio 的支持

> 原文标题：Emissary-ingress now officially supported by top service mesh projects Linkerd and Istio
> 原文链接：https://www.cncf.io/blog/2021/11/04/emissary-ingress-now-officially-supported-by-top-service-mesh-projects-linkerd-and-istio/
> 发布日期：2021-11-04

---

## 核心要点

- CNCF 孵化项目 Emissary-ingress（基于 Envoy Proxy 构建的 Kubernetes ingress controller 与 API gateway）宣布获得 Linkerd（CNCF 毕业项目）与 Istio 两大服务网格社区的官方支持。
- 支撑这次表态的是需求侧的硬数据：2020 年云原生调研显示 27% 的组织在生产中使用服务网格，比上一年增长 50%，另有 42% 正在评估或计划使用。
- 生产规模已经有验证：Emissary-ingress 有用户跑到每秒 50 万请求，并在不到 10 分钟内从 500 万用户扩展到 1500 万用户。
- 三方给出的理由是降低复杂度：组织通常同时拥有 API gateway 与服务网格，而两者之间的集成深度决定了架构灵活性到底还剩多少。
- 这不是版本特性发布，而是社区层面的互操作承诺——具体表现是 Emissary-ingress 社区与 Linkerd、Istio 社区开始共同打磨 gateway + mesh 的使用体验。

## 导读

这篇文章回答的是一个很具体的问题：当一家公司同时用 API gateway 和服务网格时，这两层是被迫拼在一起的，还是有官方背书的组合？答案是后者——Emissary-ingress 拿到了 Linkerd 与 Istio 两个社区的正式支持表态。文章给出了需求侧的调研数字（27% 生产使用率、42% 在评估）和供给侧的规模证据（每秒 50 万请求），再把三家项目负责人的说法并排放在一起，核心论点都是「降低云的复杂度」。读完你能判断这套组合适不适合自己的场景，也能理解为什么互操作性会成为云原生基础设施竞争的下一个焦点。

---

云原生计算基金会（CNCF）孵化项目 Emissary-ingress 是一款面向 Kubernetes 的开源 ingress controller 与 API gateway，该项目宣布获得主流服务网格社区 Linkerd（CNCF 毕业项目）与 Istio 的官方支持。

——

> 💡 **译注**：ingress controller 和 service mesh 常被误当成二选一，其实两者守的是两条不同的流量路径。ingress controller 管「南北向」——集群外的用户怎么进到集群里的某个服务；service mesh 管「东西向」——集群内部服务之间怎么互相调用。所以这里说的官方支持，含义不是功能合并，而是两者能在同一套部署里各管一段、互不打架，配置与可观测性数据能对得上。

[Emissary-ingress](https://github.com/emissary-ingress/community) 由 Ambassador Labs 创建，构建在 CNCF 毕业项目 Envoy Proxy 之上，支持 ingress 的广泛用例，包括负载均衡、认证与可观测性。Emissary-ingress 1.0 版本于 2020 年 1 月发布，已被数千家组织采用，其中许多在生产中成功运行，包括 [AppDirect](https://www.appdirect.com/blog/evolution-of-the-appdirect-kubernetes-network-infrastructure)、ADP 旗下的 Lifion、[Ticketmaster](https://blog.getambassador.io/case-study-ticketmaster-international-967b7870d972)、Chick-Fil-A 以及 [OneFootball](https://www.youtube.com/watch?v=07RvO4AChHE)。客户反馈说，他们在生产中使用 Emissary-ingress 时面对的要求相当苛刻——有的场景要支撑每秒 50 万次请求，有的场景要在不到 10 分钟内把负载从 500 万用户拉升到 1500 万用户。

随着组织采用 Kubernetes 和其他关键云原生技术，关键开源基础设施组件之间的互操作性已成为优先事项。开发者和运维人员都在寻找办法，既能简化 Kubernetes 环境的复杂度，又能保住架构上的灵活性。根据最新的[云原生调研](https://www.cncf.io/wp-content/uploads/2020/12/CNCF_Survey_Report_2020.pdf)，27% 的组织在生产中使用服务网格，比上一年增长 50%；另有 42% 的组织正在评估或计划使用。与此同时，大多数组织在向微服务架构迁移的过程中，也已经部署了 API gateway。

***有了今天的公告，组织在把 Emissary-ingress 与 Linkerd、Istio 这类流行开源服务网格技术搭配使用时，会比以往任何时候都更容易建立信心。***

「Emissary-ingress 已经成长为管理 Kubernetes 集群内服务流量的关键 CNCF 项目。随着组织日趋成熟、把服务网格纳入云原生架构，Emissary-ingress 与 Linkerd、Istio 这类服务网格技术之间更深入的集成，正是我们社区现在关注的重点。」Ambassador Labs 首席执行官兼创始人 Richard Li 表示，「我们非常高兴能得到顶级服务网格社区的官方支持，让 Emissary-ingress 成为与 Linkerd、Istio 配合使用时最易上手的 Kubernetes 原生 API gateway。」

「当组织开启云原生之旅、采用 Kubernetes 时，随着规模扩大，他们需要流量管理与可观测性方面的方案。」CNCF 首席技术官 Chris Aniszczyk 表示，「CNCF 如今托管着许多服务网格项目，我们看到这个领域在快速创新。服务网格社区能够跨边界协作、推进与 Emissary-ingress 的互操作性，尤其 Linkerd 和 Istio 还是服务网格生态中采用最广泛的两个工具，我们对此非常高兴。」

[Linkerd](https://github.com/linkerd/linkerd2) 是一款服务网格，能在无需改动代码的前提下，为云原生应用提供关键的可观测性、安全性与可靠性能力。该项目由 Buoyant 于 2016 年创建，Linkerd 于 2017 年初加入 CNCF，成为基金会的第五个项目。它是第一个服务网格项目，也是第一个采用 Rust 编程语言以提升安全性与性能的 CNCF 项目。如今，Microsoft、Nordstrom、Expedia、JPMC、Clover Health、Entain、H-E-B 等组织都依赖 Linkerd 支撑其关键任务生产系统。

「让服务网格领域变得简单、并对用户保持同理心，是我们使命的一部分，因此我们很期待帮助 Linkerd 与 Emissary-ingress 这类关键云原生基础设施建立更紧密的集成。」Linkerd 创建者、Buoyant 首席技术官 Oliver Gould 表示，「随着服务网格生态成熟，它也背上了复杂、难落地的名声。通过与 Emissary-ingress 社区合作，我们要在服务网格与 API gateway 的用例上交付尽可能好的开发者体验。」

[Istio](https://github.com/istio/community) 是一个开源服务网格项目，由来自 Google 与 IBM 的团队发起，并与 Lyft 的 Envoy 团队合作。Istio 是一个开放平台，提供统一的方式来集成微服务、管理微服务之间的流量、执行策略并聚合遥测数据。Istio 的控制平面在底层集群管理平台（如 Kubernetes 与 Mesos）之上提供了一层抽象。

「组织的数字化转型与基础设施现代化，往往带来的是更多而不是更少的复杂度。」Istio 创建者、Tetrate 联合创始人 Varun Talwar 表示，「我们期待通过 Istio 与 Emissary-ingress 社区之间更紧密的协作来抽象掉这些复杂度，最终让终端用户在转向云原生架构的过程中获得更高的生产力、可靠性与安全性。」

---

## 总结

- **这是社区互操作声明，不是版本发布**：公告没有绑定任何具体版本号或新 API，价值在于 Linkerd 与 Istio 两个社区承认 Emissary-ingress 是官方支持的搭配对象，出了问题有社区背书可循。
- **需求侧数字说明了为什么现在做这件事**：27% 生产使用率、同比增长 50%、42% 在评估——服务网格早已不是实验性技术，gateway 与 mesh 的集成缺口有真实的用户基数在承压。
- **适用边界是「同时需要南北向与东西向流量治理」的组织**：API gateway 处理集群入口的认证、限流、路由，服务网格处理集群内部的服务间通信，两者职责不重叠，所以组合才有意义；只做其中一层的团队不必为此引入另一层。
- **容易踩的坑是把「官方支持」当成「开箱即用」**：支持表态意味着社区会共同打磨体验、会回应互操作问题，但两套控制平面各自的可观测性数据、证书体系、配置模型仍需自行对齐，这部分工作量不会因为公告而消失。
- **规模上限可以参考但不要照搬**：每秒 50 万请求、10 分钟内 500 万到 1500 万用户是头部用户的数据，它说明架构不是瓶颈，但不代表默认配置就能达到。

一句话概括：Emissary-ingress 拿到了两张服务网格社区的「兼容性证书」，从此 gateway + mesh 的组合从「自己拼」变成了「有人背书」。

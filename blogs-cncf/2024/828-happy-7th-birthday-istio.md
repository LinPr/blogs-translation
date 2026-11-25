# Istio 七岁生日快乐！

> 原文标题：Happy 7th Birthday, Istio!
> 原文链接：https://www.cncf.io/blog/2024/05/24/happy-7th-birthday-istio/
> 发布日期：2024-05-24
> 原文作者：Lin Sun（Solo.io），代表 Istio Steering Committee

---

## 核心要点

- Istio 于 2017 年 5 月 24 日由 Google 与 IBM 联合发布，2024 年 5 月 24 日满七周岁；2023 年 7 月它从 CNCF 毕业，与 Kubernetes、Prometheus 同列。
- Istio 的 control plane 与 sidecar 镜像分别是 Docker Hub 上第 3、第 4 热门的镜像，下载量各自超过 100 亿次；主仓库 GitHub star 数已超 35,000。
- 过去一年贡献者超过 1,700 人（三周年时仅 500 人）；年度贡献前三为 Solo.io、Google、DaoCloud。
- Microsoft 的 Open Service Mesh 团队加入后，Azure 进入 Istio 兼容云厂商列表，AWS 也发布了 EKS Blueprint for Istio。
- ambient 模式（2022 年 9 月引入）在 Istio 1.22 进入 beta，可以在生产环境以无 sidecar 方式运行，但需有预防措施。

## 导读

这是一篇项目生日公告，同时也是 Istio 七周年的「成绩单」：用户规模、贡献者结构、厂商生态、技术演进四条线各有具体数字。其中最值得留意的是两处结构性变化——一是贡献者从三周年的 500 人涨到过去一年的 1,700 人，说明项目已经越过「一家公司主导」的阶段；二是 ambient 模式把 L4 和 L7 处理拆成两层，让服务网格的落地路径从「全有或全无」变成可按命名空间逐步推进。文中大量引用来自 Airbnb、eBay、UBS、Salesforce 等终端用户的原话，可以用来判断 Istio 在生产环境里真正被用来解决什么问题。

---

### *庆祝 Istio 的发展势头与令人兴奋的未来。*

2017 年的这一天，[Google 与 IBM 宣布推出 Istio 服务网格](https://techcrunch.com/2017/05/24/google-ibm-and-lyft-launch-istio-an-open-source-platform-for-managing-and-securing-microservices/)。Istio 是一项开放技术，让开发者能够无缝地连接、管理与保护由不同服务构成的网络——无论平台、来源或厂商。我们几乎不敢相信 Istio 今天已经七岁了！为了庆祝项目的七周岁生日，我们想回顾一下 Istio 的发展势头与令人期待的未来。

## 用户采用迅速

Istio 是全世界采用最广泛的服务网格项目，自 2017 年诞生以来一直在积累可观的动能。去年，Istio 随[其 CNCF 毕业](https://www.cncf.io/announcements/2023/07/12/cloud-native-computing-foundation-reaffirms-istio-maturity-with-project-graduation/)加入了 Kubernetes、Prometheus 等云原生生态的中坚行列。终端用户既有数字原生创业公司，也有全球最大的金融机构与电信运营商，[案例研究](https://istio.io/latest/about/case-studies/)覆盖 eBay、T-Mobile、Airbnb、Splunk、FICO、Salesforce 等众多公司。

Istio 的 control plane 与 sidecar 是 Docker Hub 上下载量排名第 3 与第 4 的镜像，各自都超过[100 亿次下载](https://hub.docker.com/search?q=istio)。

[Istio 主仓库](https://github.com/istio/istio/)的 GitHub star 数超过 35,000，并且还在持续增长。感谢每一位给 istio/istio 点星的你。

我们请几位用户谈了谈他们对 Istio 七周年的感想：

> 今天，Istio 已经是 Airbnb 服务网格的骨干，管理着数十万个工作负载之间的全部流量。采用 Istio 五年来，我们一直对这个决定感到满意。能成为这个充满活力、乐于助人的社区的一分子，真的很棒。生日快乐，Istio！
>
> —— Weibo He，Airbnb 高级主任软件工程师

> Istio 支撑了我们快速在与生产相似的隔离环境中部署和测试微服务，以及它们的依赖服务。这种被称为 Isolates 的做法，让 eBay 的开发者能在开发生命周期更早的阶段发现缺陷，通过减少 flaky 提升线上环境的稳定性，并对自动化生产部署建立信心。最终，这加快了开发流程，也提高了生产部署的成功率。
>
> —— Sudheendra Murthy，eBay 首席工程师、服务网格架构师

> Istio 提升了我们云平台的安全性，同时通过集成分布式追踪与 OpenTelemetry 简化了可观测性。这一组合既提供了强壮的安全能力，又带来了对系统性能的深入洞察，让我们能更有效地监控与排查分布式服务。
>
> —— Sathish Krishnan，UBS 杰出工程师

> 在我们走向微服务架构的过程中，采用 Istio 对工程组织是一次根本性改变。它「开箱即用」的路线让我们能轻松管理流量路由，通过分布式追踪获得服务间交互的深度可见性，并通过 WASM 插件实现扩展。它完整的功能集已成为我们基础设施的关键部分，让工程师得以把应用代码与基础设施管道解耦。
>
> —— Shray Kumar，Bluecore 首席软件工程师

> Istio 非常出色。我用它四五年了，管理着数万个 Pod 背后的数千个网关，延迟非常低，用起来很舒服。如果你需要搭建一套高度安全的基础设施，Istio 是极好的伙伴。对于安全要求很高、需要符合 PCI/HIPAA/SoC2 标准的基础设施，它也表现出色。
>
> —— Ezequiel Arielli，SIGMA Financial AI 云平台负责人

> Istio 帮助我们以标准化方式为各类客户的所有部署加固环境。Istio 的灵活性与可定制性确实帮我们构建了更好的应用：加密、授权与认证都委托给服务网格，不必在整个应用代码库里逐一实现。
>
> —— Joel Millage，BCubed 软件工程师

> 我们在 Predibase 大量使用 Istio，来简化多集群网格之间的通信，这套网格支撑着开源微调 LLM 模型的低延迟部署与训练以及故障转移。有了 Istio，我们获得了大量开箱即用的能力，否则要花上数周才能实现。
>
> —— Gyanesh Mishra，Predibase 云基础设施工程师

> Istio 毫无疑问是市场上最完整、功能最丰富的服务网格平台。这一成功直接来自一个积极参与、互相帮助、并且声音始终被纳入项目方向的社区。祝 Istio 周年快乐！
>
> —— Daniel Requena，iFood SRE

> 我们在生产环境用 Istio 已经好几年了，它是我们基础设施的关键组件，让我们能安全地连接微服务，提供入口/出口流量管理与一流的可观测性。社区很棒，每个版本都带来大量令人兴奋的特性。
>
> —— Frédéric Gaudet，BlablaCar 高级 SRE

## 贡献者与厂商的多样性令人惊叹

过去一年，社区在贡献公司数量与贡献者数量两方面都实现了巨大增长。还记得 Istio 三周年时的 500 名贡献者吗？过去一年我们的贡献者已经超过 1,700 人！

随着 Microsoft 的 Open Service Mesh 团队加入 Istio 社区，Azure 也加入了[提供 Istio 兼容方案的云与商用 Kubernetes 厂商名单](https://istio.io/latest/about/ecosystem/)，其中还包括 Google Cloud、Red Hat OpenShift、VMware Tanzu、华为云、DaoCloud、Oracle Cloud、腾讯云、Akamai Cloud 与阿里云。同样令我们高兴的是，由于用户对在 AWS 上运行 Istio 的需求旺盛，Amazon Web Services 团队发布了 [EKS Blueprint for Istio](https://aws-ia.github.io/terraform-aws-eks-blueprints/patterns/istio/)。

专业网络软件厂商也在推动 Istio 前进，Solo.io、Tetrate 与 F5 Networks 都提供可在任意环境运行的企业级 Istio 方案。

下面是过去一年的贡献企业排行，Solo.io、Google 与 DaoCloud 位列前三。这些公司大多是 Istio 厂商，但 Salesforce 与 Ericsson 是终端用户——它们在自己的生产环境里运行 Istio！

以下是社区领袖们的感想：

> 随着云原生在各行业的成熟，服务网格的采用率在过去几年稳步上升。Istio 去年从 CNCF 毕业后，也推动了这一成熟进程的一部分，祝他们生日快乐。随着 Istio 团队不断加入 ambient 模式这样的新特性、持续简化服务网格体验，我们期待见证并支持这一增长。
>
> —— Chris Aniszczyk，CNCF CTO

> 服务网格是微服务架构的核心，也是云原生的标志性特征。Istio 的生日庆祝的不只是可观测性与流量管理的普及与重要性，还有业界对「默认安全」通信日益增长的需求——通过加密、双向认证以及其他核心安全原则，让采用、集成与部署的体验变得更简单。
>
> —— Emily Fox，CNCF TOC 主席、Red Hat 高级首席软件工程师

> 在我看来，Istio 不只是一个服务网格。它是一个由用户与贡献者组成的协作社区，而他们恰好交付了世界上最受欢迎的服务网格。祝这个了不起的社区生日快乐！七年非常精彩，我期待与来自世界各地 Istio 社区的朋友和同事一起庆祝更多年头！
>
> —— Mitch Connors，Istio Technical Oversight Committee 成员、Microsoft 首席工程师

> 过去两年能成为这个世界上最受欢迎的服务网格团队的一员，是一种荣幸，也让人充实。很高兴看到 Istio 从 CNCF 孵化项目成长为毕业项目，更高兴看到最新、最出色的 1.22 版本发布时所展现的势头与热情。祝愿未来几年有更多成功的版本。
>
> —— Faseela K，Istio Steering Committee 成员、Ericsson 云原生开发者

> Istio 的独特之处在于社区：来自全球各地的开发者、用户与厂商一起努力，把 Istio 打造成业界最好、最强大的开放服务网格。正是社区的力量让 Istio 如此成功；如今在 CNCF 之下，我期待看到 Istio 成为所有云原生应用事实上的服务网格标准。
>
> —— Neeraj Poddar，Istio Technical Oversight Committee 成员、Solo.io 工程副总裁

> 过去五年能与 Istio 社区共事是一种荣幸。众多贡献者的投入、热情与努力，让我在这个项目上的时光非常愉快。社区里有很多用户提供反馈，帮助 Istio 成为最好的服务网格。社区所做的一切持续让我惊叹，也期待未来我们取得更多成功。
>
> —— Eric Van Norman，Istio Technical Oversight Committee 成员、IBM 咨询软件工程师

> Istio 是 Salesforce 服务网格基础设施的骨干，如今每天承载着我们所有服务之间的数万亿次请求。我们用网格解决了大量复杂问题。能参与这段旅程并为社区做贡献，感觉很好。多年来 Istio 已经成熟为可靠的服务网格，同时仍在持续创新。我们对未来充满期待！
>
> —— Rama Chavali，Istio Networking 工作组负责人、Salesforce 软件工程架构师

## 持续的技术创新

我们坚信多样性驱动创新。最让我们惊叹的是 Istio 社区的持续创新：从让升级更简单，到采用 Kubernetes Gateway API，再到加入新的无 sidecar 的 ambient 数据平面模式，以及让 Istio 更易用、尽可能透明。

Istio 的 ambient 模式于 2022 年 9 月引入，目标是简化运维、扩大应用兼容性并降低基础设施成本。ambient 模式引入了轻量的共享四层（L4）节点代理与可选的七层（L7）代理，数据平面不再需要传统的 sidecar 代理。ambient 模式的核心创新是把 L4 与 L7 的处理切成两个独立的层。这种分层方式让你可以渐进式采用 Istio：从没有网格，到安全覆盖层（L4），再到可选的完整 L7 处理——按命名空间、按需，在整个集群舰队中推进。

随着 [Istio 1.22 发布](https://istio.io/latest/news/releases/1.22.x/announcing-1.22/)，[ambient 模式进入 beta](https://istio.io/latest/blog/2024/ambient-reaches-beta/)，你可以在生产环境以无 sidecar 的方式运行 Istio，但需要采取预防措施。

> 💡 **译注**：ambient 之所以能降成本，关键在「共享」二字。传统 sidecar 是每个 Pod 一个 Envoy，即使流量很小，每个 Pod 也要为那份常驻内存和连接池付账；ambient 把 L4 能力（mTLS、身份、基础授权）下沉成每个节点一个共享的 ztunnel，只有确实需要 L7 策略的命名空间才按需挂 waypoint 代理。节点上的常驻代理数量从「Pod 数」降到「节点数」，这解释了下面 EISST 提到的「节点规模缩小约 20%」，也解释了为什么它可以按命名空间逐个推进——因为不是全有或全无的改造。

以下是贡献者与用户的想法与祝福：

> Auto Trader 在 Istio 还没准备好上生产时就已经在生产环境使用它了！它显著提升了我们的运维能力，把服务的安全加固、配置与监控都标准化了。升级从令人头疼的任务变成了几乎无感的事情，Ambient 的引入则证明了项目对简化的持续投入——新用户比以往更容易以很小的代价获得真实价值。
>
> —— Karl Stoney，AutoTrader UK 技术架构师

> Istio 是 Akamai Cloud 云原生栈的核心组件，为每集群承载数百万 RPS、数百 GB 吞吐的产品与服务提供安全的服务网格。我们期待项目的未来路线图，也很兴奋能在今年晚些时候评估 Ambient Mesh 这样的新特性。
>
> —— Alex Chircop，Akamai 首席产品架构师

> Istio 的网络与安全能力已经成为我们基础设施运维的基础组件。Istio ambient 模式的引入显著简化了管理，并把我们 Kubernetes 集群节点规模缩小了约 20%。我们已成功把生产系统迁移到 ambient 数据平面。
>
> —— Saarko Eilers，EISST International Ltd 基础设施运维经理

> 祝 Istio 生日快乐！多年来能成为这个优秀社区的一员是种荣幸，尤其是在我们持续用 ambient 模式打造世界上最好的服务网格的过程中。
>
> —— John Howard，Istio 最高产的贡献者、Istio Technical Oversight Committee 成员、Solo.io 高级架构师

> 很高兴看到一个像 Istio 这样成熟的项目仍在持续演进与繁荣。成为 CNCF 毕业项目吸引了一大批新开发者为其持续成功做贡献。同时，ambient mesh 与 Gateway API 支持有望开启服务网格采用的新时代。我很期待接下来会发生什么！
>
> —— Justin Pettit，Istio Steering Committee 成员、Google 高级主任工程师

> 祝了不起的 Istio 项目生日快乐！它不仅彻底改变了我们对待服务网格技术的方式，也培育了一个充满活力、包容的社区。见证 Istio 从 CNCF 孵化项目成长为毕业项目，令人印象深刻。最近的 Istio 1.22 发布体现了它持续成长与追求卓越的承诺，带来了更强的特性与更好的性能。期待项目下一步的大动作。
>
> —— Iris Ding，Istio Steering Committee 成员、Intel 软件工程师

> 从项目一开始就参与 Istio 是一种荣幸，看着项目与社区这些年来成熟、壮大。就个人而言，Istio 在过去八年里一直是我职业生涯的核心！我坚信 Istio 最好的部分还在后面，未来几年我们会看到持续的增长、成熟与采用。为这个一起走到里程碑的优秀社区干杯。
>
> —— Zack Butcher，Istio Steering Committee 成员、Tetrate 创始工程师兼首席工程师

## 进一步了解 Istio

如果你是 Istio 新手，以下资源可以帮助你了解更多：

- 看看[项目网站](https://istio.io/)与 [GitHub 仓库](https://github.com/istio/istio/)。
- 阅读[文档](https://istio.io/latest/docs/)。
- 加入社区的 [Slack](https://slack.istio.io/)。
- 在 [Twitter](https://twitter.com/IstioMesh) 与 [LinkedIn](https://www.linkedin.com/company/istio) 上关注项目。
- 参加[用户社区会议](https://github.com/istio/community/blob/master/README.md#community-meeting)。
- 参加[工作组会议](https://github.com/istio/community/blob/master/WORKING-GROUPS.md#working-group-meetings)。
- 在合并一个 pull request 之后，提交[成员申请](https://github.com/istio/community/blob/master/ROLES.md#member)，成为 Istio 贡献者与开发者。

如果你已经是 Istio 社区的一员，请祝 Istio 项目七岁生日快乐，并在社交媒体上分享你对项目的想法。感谢你的帮助与支持！

---

## 总结

- **七年的关键数字**：2017 年 5 月 24 日发布，2023 年 7 月从 CNCF 毕业，control plane 与 sidecar 镜像各超 100 亿次下载，GitHub star 超 35,000，过去一年贡献者超 1,700 人。
- **项目治理已经换代**：三周年 500 名贡献者、如今一年 1,700 名，加上 Salesforce、Ericsson 这类终端用户挤进贡献榜前列，说明 Istio 不再是单一厂商主导的项目。
- **ambient 是这一年的技术主线**：把 L4/L7 拆成两层、L4 下沉为每节点共享代理，换来按命名空间渐进采用与节点成本下降（EISST 报告约 20%），并在 1.22 进入 beta。
- **落地形态已经稳定**：用户谈到的价值集中在三件事——统一的安全基线（mTLS、授权）、与 OpenTelemetry / 分布式追踪集成的可观测性、以及升级与流量管理变简单。
- **一个判断**：Istio 的竞争点已经从「功能是否齐全」转向「采用成本是否足够低」，ambient 与 Gateway API 支持都是在为这一转变铺路。

一句话概括：七年之后，Istio 卖的不再是「功能最多的服务网格」，而是「能按需变轻的服务网格」。

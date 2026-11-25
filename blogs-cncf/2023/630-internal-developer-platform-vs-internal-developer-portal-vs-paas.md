# 内部开发者平台 vs 内部开发者门户 vs PaaS

> 原文标题：Internal developer platform vs internal developer portal vs PaaS
> 原文链接：https://www.cncf.io/blog/2023/12/08/internal-developer-platform-vs-internal-developer-portal-vs-paas/
> 发布日期：2023-12-08
> 原文作者：Luca Galante

---

## 核心要点

- **IDP 是「五个平面 + 一个编排层」的集合**，由专属平台工程团队以「平台即产品」的方式建设并交付，覆盖企业内成百上千名工程师的复杂云原生环境。
- **门户只是 IDP 的一个接口**：门户位于 Developer Control Plane 内，提供 service catalog、脚手架模板和 scorecard，但它不是 IDP 本身。
- **PaaS 无法被当成 IDP**：PaaS 适用于小团队与绿地场景，但扩不到复杂的棕地企业环境，且不遵循 IDP 的设计原则（自选接口、代码即唯一事实来源）。
- **IDP 买不到，只能建**：外部厂商无法覆盖你的基础设施集成与企业边缘场景，也无法为你设计出符合开发者心智的 golden path。
- **命名之争有具体起因**：门户厂商借 Gartner 对「internal developer portal」的定义，把 IDP 这个缩写挪用来指门户，造成行业内的普遍混淆。
- **选择即可用工具**：文章给出 7 条设计原则，其中「建 golden path，不建笼子」与「按 80/20 取舍」最容易被忽略。

## 导读

平台工程在 2023 年成为热词，随之而来的是一团缩写混乱：IDP 到底指 platform 还是 portal？PaaS 厂商又声称自己就是 IDP。这篇文章从命名史切入，先把 Internal Developer Platform 按麦肯锡的参考架构拆成五个平面（Developer Control、Integration & Delivery、Monitoring & Logging、Security、Resource），再逐一说明门户和 PaaS 各自的位置与边界。结论很干脆：门户是入口，PaaS 是买来的成品，IDP 是自建的产品。读完之后你拿到的不只是三个定义，还有一套用来识别「供应商话术」的判断依据。

---

被 IDP 搞晕了？我们把内部开发者平台、内部开发者门户和 PaaS 的区别讲清楚，以及「交付一个 IDP」到底意味着什么。

你接到一个任务：建一个内部开发者平台（IDP），管理层说它能解决你们的运维负担、让开发者实现自助服务。激动人心的时刻。但在动手之前，你首先得搞清楚 IDP 到底是什么、交付一个 IDP 又意味着什么。听起来很合理……于是你开始 Google。

你做了些调研，找到了 [internaldeveloperplatform.org](https://internaldeveloperplatform.org/)，开始规划可以用哪些工具拼出你的平台。你加入了 [Platform Engineering](https://platformengineering.org/) 的 Slack 频道，看到多条从业者讨论[企业级 IDP 最新参考架构](https://humanitec.com/reference-architectures)的帖子。然后你弄明白了：这些平台通常由五个平面组成，并用一个 [Platform Orchestrator](https://humanitec.com/products/platform-orchestrator) 把它们粘在一起。到这儿一切顺利，你觉得可以带着一份说得通的设计去跟 VP 汇报了。现在可以安心睡个好觉。

是不是觉得太快了？第二天你醒来，被一条 LinkedIn 广告精准命中，广告告诉你 IDP 其实代表的是 internal developer portal（内部开发者门户）。于是你上 Reddit，看到一堆人在夸 Backstage——Spotify 开源的那个门户，看起来正当红。但接着你朋友从 KubeCon 回来告诉你，Backstage 已经过时了。他还说现在有一堆闭源跟风产品占领了展台，你应该去看看。你深入研究，试图搞清这些门户之间的区别，哪个最适合你？它们提供的功能看起来都很像，你始终拿不定主意。

到这一步，你的睡眠质量越来越差，因为你想把这一切理出头绪，但看得越多，问题越多。有一件事你很确定：无论如何，这个 IDP 你得建出来。

别急！连这最后一点确定性也被剥夺了。一个销售给你冷电话，带来一个重磅消息：自建是失败者才干的事，你完全可以直接买一个平台，它叫 PaaS，Platform as a Service。

混乱到顶点。多个不眠之夜。生活一团糟，工作岌岌可危。唯一的安慰是：你不是一个人。很多其他工程师也在试图穿越平台工程这个炙手可热的新领域，绝望地盼着有一天能把它想明白。

不必再绝望了，你打开了正确的文章。我们来把 IDP 到底是什么讲清楚，并给你做出正确选择（其实出奇简单）所需的情报。也帮你把睡眠找回来。

## 什么是内部开发者平台？

从元老说起。几年前平台工程开始成型为一个品类和一种趋势时，城里只有一个 IDP，就是 Internal Developer Platform。

[按 Kaspar von Grünberg 的说法](https://humanitec.com/blog/what-is-an-internal-developer-platform)——他是这个领域的先驱——「内部开发者平台是平台工程团队为开发者铺设 golden path 而绑定在一起的全部技术和工具的总和。IDP 降低整个工程组织的认知负担，让开发者实现自助服务，同时不抽走开发者所需的上下文，也不让底层技术变得不可访问。设计良好的 IDP 遵循『平台即产品』（Platform as a Product）的方法，即平台团队按照产品管理原则与最佳实践来构建、维护并持续改进 IDP。」

TLDR：IDP 是企业的平台层，由专属的平台工程团队以产品的方式构建和交付，目的是消除复杂性（但不消除上下文），并让开发者实现自助服务。IDP 实际上让真正的 DevOps——真正的「you build it, you run it」——在企业规模和复杂云原生环境下成为可能。

在实践中，你的 IDP 会长得与下面的参考架构类似，具体取决于你的基础设施跑在 [AWS、Google Cloud、Azure 还是多云环境](https://humanitec.com/reference-architectures)。

今年平台工程领域最大的进步之一，是麦肯锡的一组工程师在 [PlatformCon23](https://www.youtube.com/watch?v=AimSwK8Mw-U)（全球最大的平台工程大会）上做的演讲，他们提出了一套企业级 IDP 的参考架构。这些架构基于对数百个企业平台工程实践的研究，提炼出最佳实践与清晰的设计模式。

一个企业级就绪的 IDP 由五个平面组成：

### 开发者控制平面（Developer Control Plane）

这是应用开发者与平台交互的地方。它是主要的配置与交互接口，包含：

- 版本控制系统（VCS），例如 GitHub 或 Bitbucket，通常包含两类仓库：
- 应用源码
- 平台源码，例如用 Terraform 编写
- 一份工作负载规范（workload specification），例如 Score
- 一个供开发者交互的门户，例如 Backstage 或 Humanitec Portal

### 集成与交付平面（Integration and Delivery Plane）

这是应用开发者与平台团队相遇的地方。镜像的构建与存储、应用与基础设施配置的生成与管理都在这里发生。这个平面通常包含四类工具：

- CI 流水线，例如 GitHub Actions
- 镜像仓库，例如 JFrog
- Platform Orchestrator，例如 Humanitec 的
- CD 系统，可以是 Platform Orchestrator 自带的，也可以是 ArgoCD 这样的专用工具

### 监控与日志平面（Monitoring and Logging Plane）

这个平面会因工程组织的监控与日志需求不同而差异极大。不过它并不是这套参考架构的重点。

### 安全平面（Security Plane）

参考架构中的安全平面聚焦在密钥管理系统上。密钥管理器存放应用或服务在运行时需要的配置信息，例如密码、API key 或 TLS 证书。Platform Orchestrator 引用这些密钥，并把它们动态注入工作负载。

### 资源平面（Resource Plane）

这里才是真正的基础设施，包括集群、数据库、存储、DNS 服务等等。这些资源的配置同样由 Platform Orchestrator 管理，它在每次部署时动态配置基础设施，并按需创建、更新或删除资源。

这五个平面构成了 IDP，但它们需要一个编排层——一层「胶水」，确保各平面协同工作而不是彼此孤立。Platform Orchestrator 是 IDP 真正达到企业级的关键。这不仅因为它把各部分串起来了，更因为它带来了关键的企业能力，例如 RBAC，以及跨所有工作流与服务的清晰治理。

{{< figure src="/images/posts/cncf/630-internal-developer-platform-vs-internal-developer-portal-vs-paas/01-five-planes.svg"
    caption="企业级 IDP 的五个平面：Platform Orchestrator 居中充当编排胶水，向下动态配置资源平面，向右引用安全平面的密钥，开发者只与最上层的控制平面打交道。" >}}

{{< figure src="/images/posts/cncf/630-internal-developer-platform-vs-internal-developer-portal-vs-paas/02-idp-vs-portal-vs-paas.svg"
    caption="三者的定位差异：IDP 是整体平台层，门户只是它面向开发者的一个接口，PaaS 则是厂商交付的成品，无法覆盖棕地企业的边缘场景。" >}}

### 关键设计原则

如果你想进一步了解 IDP 的最佳实践设计模式，有[专门的资料](https://humanitec.com/reference-architectures)。这里先做一个快速概览——表现最好的平台团队在建设 IDP 时遵循的关键设计原则是：

1. 开发者应当能选择自己喜欢的接口，无论是 UI、API、CLI，还是纯代码
2. IDP 不应该打断开发者的工作流
3. 代码应当是唯一的事实来源
4. 你的 IDP 应当同时兼容当前和未来的复杂棕地环境
5. 建 golden path，不建笼子
6. 把平台当产品交付（持续迭代，倾听开发者的声音）
7. 你永远不可能让所有人满意。建设平台时聚焦 80/20

> 💡 **译注**：第 5 条「golden path，不建笼子」是整个平台工程最容易被做歪的地方。笼子（cage）强制所有服务只能走一条路，短期看起来标准统一，长期会让边缘业务绕过平台自己搞一套，平台反而变成瓶颈。golden path 的思路是：给出最省事的那条路，让 80% 的常规服务自然而然走上去，同时保留逃生通道（例如允许直接写 Kubernetes YAML）。判断标准很朴素——开发者绕开平台时是「不得不」，还是「懒得用」。

总之，IDP 最准确地描述了运维与研发团队之间那一层，它让企业既能实现自助服务，又能把成百上千名工程师接入日益复杂的云原生环境。它是一次平台工程举措与团队所产出的全部工具与工作流的总和（超集）。

## 什么是内部开发者门户？

过去一年发生了三件事，共同造成了平台工程领域在名词上的普遍混乱：

1. 一批新的门户厂商涌现，希望借 Backstage 的成功获利，提供闭源、更易上手的开源门户替代品。
2. 平台工程和 IDP 走向主流，占据了大量新闻标题、KubeCon 展台物料等等。
3. Gartner 发布了如下定义（讽刺的是，本意是想澄清）：「内部开发者门户是开发者发现并访问内部开发者平台能力的接口。」来源：Gartner 软件工程实践研究副总裁 Manjunath Bhat 的《A Software Engineering Leader's Guide to Improving Developer Experience》。<https://www.gartner.com/document/4017457>

这一切导致大多数新门户厂商（可以理解地）抓住机会，一边蹭 IDP 的热度，一边利用 Gartner 的定义。他们开始把 IDP 这个缩写推成 Internal Developer Portal 的简称，而不是 Internal Developer Platform。这显然远非理想，尤其考虑到门户是整体平台工程领域的重要组成部分，而且它只是进入 IDP 的主要接口之一（见 Gartner 定义）。

麦肯锡提出的参考架构再次确认了这一点：service catalog 和门户位于 Developer Control Plane 之内。

门户的典型功能包括：

- Service catalog 能力，包含例如服务归属（ownership）等元数据
- 脚手架与服务模板化功能
- Scorecard（应用健康度、安全状态等）

主要门户玩家：[Backstage](https://humanitec.com/blog/humanitec-vs-backstage-friends-or-foes) 开源方案，以及商业替代品（Port、Cortex、[Compass](https://humanitec.com/blog/humanitec-and-compass-key-ingredients-for-platform-success)）。

再次强调，需要指出门户可以是平台团队工具箱里有用的工具，为开发者提供进入 IDP 的优秀接口。但它是接口，不是你的 IDP。

## 什么是 PaaS？

你大概已经看出来了，IDP 的一个决定性特征是：它由专属的平台工程团队构建并作为产品交付。关键在于，这意味着你不能把「建」这件事外包给外部厂商，因为他们根本覆盖不了你所有的企业边缘场景（例如基础设施集成）。他们也无法设计出对你的开发者来说说得通的 golden path，无法在抽象程度与上下文提供之间取得恰当平衡。

简言之，你买不到 IDP。但你能买到 PaaS。PaaS 产品对小型团队和绿地场景非常合适，但现实是它们扩不到复杂的棕地企业环境（这里的元老是 Heroku，它著名地从未打进企业市场）。

同样，也有 PaaS 新玩家试图把 IDP 的热度榨成自己的收益，假装自己就是 IDP。他们承诺 Heroku 式的体验但集成更多。他们试图替换你现有架构中的一部分，并强制推行新的工作流。往往只支持某一种技术栈或某一家云厂商。他们通常不与 GitOps 或基于 git 的工作流这类行业标准集成，而你已经在用 ArgoCD 或 FluxCD 了。你也很难让它与你现有的 Helm 或 Terraform 配置协同工作。

同样，市场已经反复证明，PaaS 方案在非常具体的用例（例如一个电商站点）或小型团队的绿地环境中可以工作得很好。它就是扩不到泛化的企业环境，而真正的 IDP 需求正是在那里出现的。

PaaS 也不遵循上文列出的 IDP 设计原则：

- 开发者无法选择自己喜欢的接口，无论是 UI、API、CLI，还是纯代码
- 代码不会是唯一的事实来源

这不意味着 PaaS 一定不适合你。举例来说，如果你是一家刚起步的创业公司，建在简单的云环境之上，你不会想把事情搞复杂（这本身有很大价值）。只要记住：你买不到 IDP。

## 开始使用 IDP

希望这篇文章让你对快速演进的平台工程领域和正在成型的内部开发者平台品类有了更清晰的认识。像每一个新品类一样（它也正受到分析师和企业采购方的密切关注），Internal Developer Platform（尤其是它缩写成 IDP 之后）正被各类厂商争夺。这是可以预料的，但如果它最终变成 GitOps 或 DevOps 那种「无所不指又什么都不指」的未定义术语，那就太可惜了——当你试图搞清楚自己团队和组织到底需要什么时，这类词帮不上什么忙。

如果你正在做企业平台，想要一份清晰的蓝图来开始建设你的 IDP，可以看看麦肯锡那套参考架构最近开源的实现，覆盖 [GCP 与 AWS 环境](https://developer.humanitec.com/training/master-your-internal-developer-platform/setup-ref-arch-in-your-cloud/)。

---

## 总结

- **三个词对应三种交付关系**：IDP 是团队自建、以产品方式运营的平台层；门户是 IDP 面向开发者的接口；PaaS 是厂商卖给你的成品运行时。混用这三个词，采购和技术决策都会走偏。
- **判据是「能不能买」**：IDP 不能买，因为企业边缘场景、基础设施集成和 golden path 的设计都必须由了解自家开发者的人完成；PaaS 能买，因为它把「适配你的环境」这件事从设计里删掉了。
- **五个平面里最容易漏掉的是编排层**：没有 Platform Orchestrator，五个平面只是五套孤立工具，RBAC、治理、按部署动态配置资源都无从谈起。
- **门户做得好不等于平台做得好**：service catalog、脚手架、scorecard 都是入口层的能力，背后没有真正的置备与交付链路，门户就只是一个更好看的文档站。
- **术语之争有现实成本**：当「IDP」被挪用来指门户，采购方会以为自己买到了平台，实际只买到一块玻璃——这也是作者建议社区守住定义的原因。

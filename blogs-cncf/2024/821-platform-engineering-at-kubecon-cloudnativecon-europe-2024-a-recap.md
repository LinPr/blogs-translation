# KubeCon + CloudNativeCon Europe 2024 上的平台工程：回顾

> 原文标题：Platform engineering at KubeCon + CloudNativeCon Europe 2024 – a recap
> 原文链接：https://www.cncf.io/blog/2024/05/17/platform-engineering-at-kubecon-cloudnativecon-europe-2024-a-recap/
> 发布日期：2024-05-17

---

## 核心要点

- KubeCon Europe 2024 在巴黎举办，现场参会者超过 **12,000 人**，是近年规模最大的 KubeCon 之一；这届首次设立独立的「Platform Engineering Day」分会场。
- 首届 Platform Engineering Day 的议题几乎全部围绕一个反直觉结论展开：**内部开发者平台（IDP）的 UI 与采纳率比底层技术本身更重要**。
- CNCF 平台工程成熟度模型（Platform Engineering Maturity Model）在这一届被多个团队用于实测，例如挪威劳工与福利局用它衡量自家平台成熟度。
- 授权（authorization）与 AI-ready 平台成为两条新线索：前者关注策略模型，后者关注在平台上给 AI Agent 留出接入位。
- 平台工作组（WG-Platforms）正在产出三份文档：Platform Whitepaper、Platform Maturity Model、Platform as a Product paper。
- 作者的核心观察是：讨论重点已从「平台怎么搭」转到「开发者体验与生产力怎么衡量」。

## 导读

这是一篇会议回顾，不是技术方案文，但它记录了一个值得注意的转折——2024 年欧洲 KubeCon 上，平台工程的话题重心从「用什么组件搭平台」移到了「开发者是否愿意用、怎么衡量平台成功」。文章按会场、议题、圆桌逐条罗列，信息量集中在两份清单上：Platform Engineering Day 的 12 场演讲和 2 场圆桌，以及主会期三天的相关议题。如果你不打算逐条看录像，可以只读其中反复出现的三个主题：产品思维（Platform as a Product）、铺好的路（paved path）、以及可度量性。另需注意，文中没有给出任何基准数据或架构细节，结论都来自讲者观点，读时应把这些当作行业共识的采样而非验证过的事实。

---

整整一个月前，Kubernetes 用户与专家齐聚「光之城」巴黎，参加 KubeCon 的欧洲站。[现场参会者超过 12,000 人，这是近年规模最大的 KubeCon 之一](https://www.cncf.io/blog/2024/03/28/missed-kubecon-cloudnativecon-europe-2024-heres-everything-you-need-to-know/)。

虽然围绕人工智能与生成式 AI 的关注和讨论非常之多，平台工程同样得到了充分呈现。这届首次设立了「Platform Engineering Day」，爱好者们有了专门的空间来讨论与平台工程相关的一切。

在这篇 KubeCon 2024 回顾中，我会梳理这次大会上有关平台工程的演讲与讨论。

## KubeCon EU 上的 TAG App Delivery 与 WG-Platforms

TAG App Delivery 致力于支持与云原生应用交付相关的项目与倡议，包括应用的构建、打包、部署、管理和运维。TAG 下的一个倡议是 Platforms 工作组，它专注于支持、改进和推进平台工程相关的倡议。

在 KubeCon EU 上，展位上组织了演讲与交流环节，用来传播该工作组的工作。你可以在我们[之前的博客文章](https://tag-app-delivery.cncf.io/blog/tag-app-delivery-at-kubecon-eu-2024/)里了解更多。如果你是 TAG App Delivery 或 Platforms 工作组的新面孔，可以看下面这两场演讲来了解：

- [Navigating the Depth of App Delivery Through Memes](https://sched.co/1YhhV)
- [TAG App Delivery Platforms Working Group Update](https://sched.co/1ZiQB)

## Platform Engineering Day

首先，我来分享首届 Platform Engineering Day 上那些精彩的演讲。我记得自己进会场时稍微晚了点，看到里面坐满了人，大家站着听演讲。

### 演讲

- [TAG App Delivery Platforms Working Group Update](https://colocatedeventseu2024.sched.com/event/1ZiQB) – Krumware 的 Colin Griffin 概述了 Platforms 工作组是什么，以及如何参与其中。
- [Sometimes, Lipstick Is Exactly What a Pig Needs!](https://colocatedeventseu2024.sched.com/event/1YFdf/sometimes-lipstick-is-exactly-what-a-pig-needs-abby-bangser-syntasso-whitney-lee-vmware) – Syntasso 的 Abby Bangser 与 VMware 的 Whitney Lee 强调，对内部开发者平台而言，投资用户体验与采纳率的重要性甚至超过打磨底层技术本身。
- [Beyond Platform Thinking at Ritchie Brothers – Build Things No One Expects, in a Place No One Expect](https://colocatedeventseu2024.sched.com/event/1YFe7/beyond-platform-thinking-at-ritchie-brothers-build-things-no-one-expects-in-a-place-no-one-expect-bryan-oliver-thoughtworks-ranbir-chawla-ritchie-bros) – Thoughtworks 的 Bryan Oliver 与 Ritchie Bros 的 Ranbir Chawla 讨论了 Ritchie Bros 如何把 Kubernetes 的能力从单纯的交付平台扩展到驱动核心业务。
- [Blueprints of Innovation: Engineering Paved Paths for a User-Friendly Developer Platform](https://colocatedeventseu2024.sched.com/event/1YFek/cl-lightning-talk-blueprints-of-innovation-engineering-paved-paths-for-a-user-friendly-developer-platform-ahmed-bebars-the-new-york-times) – 来自 The New York Times 的 Ahmed Bebars 就云端平台工程的细节提供了有价值的洞见，并给出了在其组织内落地相关策略的蓝图。
- [Building a Platform Engineering API Layer with kcp](https://colocatedeventseu2024.sched.com/event/1YFfY/building-a-platform-engineering-api-layer-with-kcp-marvin-beckers-kubermatic-gmbh) – Kubermatic GmbH 的 Marvin Beckers 讨论了 kcp 如何用一个面向所有内部服务的全局控制面来强化平台工程。
- [Breaking the Mold: Unveiling Anti-Architectural Patterns in Platform as a Product](https://colocatedeventseu2024.sched.com/event/1YFgi/cl-lightning-talk-breaking-the-mold-unveiling-anti-architectural-patterns-in-platform-as-a-product-vamshi-krishna-samudrala-american-airlines) – 来自 American Airlines 的 Vamshi Krishna Samudrala 讨论了设计与实现有效平台这一错综复杂的领域。
- [Empowering Giants: Guide Your Enterprise with CNOE in Operational Tech Choices](https://colocatedeventseu2024.sched.com/event/1YFgu/cl-lightning-talk-empowering-giants-guide-your-enterprise-with-cnoe-in-operational-tech-choices-engin-diri-pulumi) – Pulumi 的 Engin Diri 介绍了 CNOE Framework，并探讨参与其中如何帮助组织应对各种挑战。
- [Designing for Success: UX Principles for Internal Developer Platforms](https://colocatedeventseu2024.sched.com/event/1YFhD/designing-for-success-ux-principles-for-internal-developer-platforms-kirsten-schwarzer-octopus-deploy) – Octopus Deploy 的 Kirsten Schwarzer 展示了实用的 UX 原则与工具，用于设计开发者真正愿意使用的内部开发者平台（IDP）。
- [Boosting Developer Platform Teams with Product Thinking](https://colocatedeventseu2024.sched.com/event/1YFhg/boosting-developer-platform-teams-with-product-thinking-samantha-coffman-spotify) – Spotify 的 Samantha Coffman 谈到用产品化思路构建平台的有效性。
- [Building an AI-Powered, Paved Road Platform with Cloud-Native OSS](https://colocatedeventseu2024.sched.com/event/1YFi2/building-an-ai-powered-paved-road-platform-with-cloud-native-oss-todd-ekenstam-avni-sharma-intuit) – Intuit 的 Todd Ekenstam 与 Avni Sharma 分享了如何把 Open Application Model、Istio、Karpenter、Argo Rollouts 等开源项目集成并扩展，以构建你的 AI 原生应用平台。
- [Unlocking Innovation: How NatWest Bank Uses Cloud Native Tools to Deliver Platform as a Product](https://colocatedeventseu2024.sched.com/event/1YFif/unlocking-innovation-how-natwest-bank-uses-cloud-native-tools-to-deliver-platform-as-a-product-chris-plank-natwest-group-derik-evangelista-syntasso) – NatWest Group 的 Chris Plank 与 Syntasso 的 Derik Evangelista 讨论了团队如何聚焦 GitOps 路线并引入一系列工具，让平台用户获得顺畅的开发者体验。
- [To K8S and Beyond – Maturing Your Platform Engineering Initiative](https://colocatedeventseu2024.sched.com/event/1YFj9/to-k8s-and-beyond-maturing-your-platform-engineering-initiative-nicki-watt-opencredo) – 来自 OpenCredo 的 Nicki Watt 分享了如何把新发布的 CNCF 平台成熟度模型当作工具箱的一部分，帮助组织梳理思路。

> 💡 **译注**：这一串议题里反复出现的关键词是「Platform as a Product」和「paved path」，值得解释一下为什么。传统做法是把平台当成基础设施项目：交付一个集群、一套 CI 模板、一份文档，然后要求团队自己适配。但平台的用户是开发者，而开发者会用脚投票——如果平台比自建方案更难用，他们就会绕过它自己去拼凑，最终反而制造出更多影子 IT。把平台当产品，意味着要像对待外部产品一样对待内部用户：明确用户画像、度量采纳率、维护升级路径。paved path（铺好的路）是它的具体形态——不是禁止开发者走别的路，而是把「推荐路径」做得足够省事，让默认选择就是正确选择。

### 圆桌讨论

- [Panel: Navigating the Path to Platform Engineering Excellence: A Comprehensive Guide](https://colocatedeventseu2024.sched.com/event/1YFjf/panel-navigating-the-path-to-platform-engineering-excellence-a-comprehensive-guide-cortney-nickerson-kubeshop-william-rizzo-suse-abby-bangser-syntasso-areti-panou-sap-se-aparna-subramanian-shopify) – Kubeshop 的 Cortney Nickerson、SUSE 的 William Rizzo、Syntasso 的 Abby Bangser、SAP SE 的 Areti Panou 以及 Shopify 的 Aparna Subramanian 讨论了确保平台工程行之有效的可操作步骤，并剖析了有意投资自建平台的人必须考虑的关键点。
- [Panel: The Platform Rock-Paper-Scissors: Build, Adopt, Buy](https://colocatedeventseu2024.sched.com/event/1YFgB/panel-the-platform-rock-paper-scissors-build-adopt-buy-jorge-lainfiesta-independent-contributor-leena-mooneeram-chainalysis-victor-araujo-wolt-jinhong-brejnholt-saxo-bank-edgaras-petovradzius-lego-group) – 独立贡献者 Jorge Lainfiesta、Chainalysis 的 Leena Mooneeram、Wolt 的 Victor Araujo、Saxo Bank 的 Jinhong Brejnholt 以及 LEGO Group 的 Edgaras Petovradžius 分享了各自的想法：在搭建平台基础时，如何权衡预算、锁定（lock-in）与许可证，从而做出决策。

## KubeCon 上的演讲与圆桌

平台工程是 KubeCon 2024 上最热门的同场活动（co-located event）之一，同时在 [BackstageCon](https://colocatedeventseu2024.sched.com/overview/type/BackstageCon)、[AppDevCon](https://colocatedeventseu2024.sched.com/overview/type/AppDeveloperCon)、[ArgoCon](https://colocatedeventseu2024.sched.com/overview/type/ArgoCon)、[MultitenancyCon](https://colocatedeventseu2024.sched.com/overview/type/Multi-TenancyCon) 和 [OpenShift Commons](https://commons.openshift.org/gatherings/kubecon-24-mar-19/) 等其他同场活动中也有相关的演讲与圆桌，这里只举几例。

以下是全部汇总：

### 第一天 – 3 月 20 日

- [Bloomberg's Journey to a Multi-Cluster Workflow Orchestration Platform](https://kccnceu2024.sched.com/event/1YeLy/bloombergs-journey-to-a-multi-cluster-workflow-orchestration-platform-yao-lin-reinhard-tartler-bloomberg) – Bloomberg 的 Yao Lin 与 Reinhard Tartler 讲述了他们如何调研相关项目，以及从 Karmada、OCM 等项目中获得了哪些启发来构建自己的编排平台。
- [Building a Large Scale Multi-Cloud Multi-Region SaaS Platform with Kubernetes Controllers](https://kccnceu2024.sched.com/event/1YeML/building-a-large-scale-multi-cloud-multi-region-saas-platform-with-kubernetes-controllers-sebastien-guilloux-elastic) – Elastic 的 Sébastien Guilloux 描述了一个由数百个 Kubernetes 集群构成的架构，并谈到在构建多云、多区域平台过程中遇到的挑战。
- [Simplified Inner and Outer Cloud Native Developer Loops](https://kccnceu2024.sched.com/event/1YeMJ/simplified-inner-and-outer-cloud-native-developer-loops-oleg-selajev-atomicjar-alice-gibbons-diagrid) – AtomicJar 的 Oleg Šelajev 与 Diagrid 的 Alice Gibbons 探讨了如何通过平台工程与多语言（polyglot）路线来简化并提升开发者生产力。
- [Building AI-Ready Platforms – Symphony for Developer and Platform Engineer](https://kccnceu2024.sched.com/event/1YeMm/building-ai-ready-platforms-symphony-for-developer-and-platform-engineer-thomas-vitale-systematic-lize-raes-langchain4j) – Systematic 的 Thomas Vitale 与 LangChain4j 的 Lize Raes 分享了弥合平台工程师与开发者之间鸿沟的细节，重点在于让平台适配 AI、同时提供顺畅的开发者体验。
- [State of Platform Maturity in the Norwegian Public Sector](https://kccnceu2024.sched.com/event/1YeMj/state-of-platform-maturity-in-the-norwegian-public-sector-hans-kristian-flaatten-norwegian-labor-and-welfare-administration) – 挪威劳工与福利局的 Hans Kristian Flaatten 使用新发布的 CNCF Platform Engineering Maturity Model 来衡量其平台的成熟度，并说明他们选择了哪些技术。
- [Cultural Shifts: Fostering a Chaos First Mindset in Platform Engineering](https://kccnceu2024.sched.com/event/1YeNB/cultural-shifts-fostering-a-chaos-first-mindset-in-platform-engineering-sayan-mondal-harness-raj-vadheraju-fis) – Harness 的 Sayan Mondal 与 FIS 的 Raj Vadheraju 谈到组织如何借助「混沌优先」（chaos-first）原则来增强平台工程实践。

### 第二天 – 3 月 21 日

- [Unlocking New Platform Experiences with Open Interfaces](https://kccnceu2024.sched.com/event/1YeOr/unlocking-new-platform-experiences-with-open-interfaces-thomas-vitale-systematic-mauricio-salaboy-salatino-diagrid) – Systematic 的 Thomas Vitale 与 Diagrid 的 Mauricio “Salaboy” Salatino 探讨了如何用现有 CNCF 项目实现端到端的平台构建体验。
- [Keeping the Bricks Flowing: The LEGO Group's Approach to Platform Engineering for Manufacturing](https://kccnceu2024.sched.com/event/1YePF/keeping-the-bricks-flowing-the-lego-groups-approach-to-platform-engineering-for-manufacturing-mads-hogstedt-danquah-jeppe-lund-andersen-the-lego-group) – LEGO Group 的 Mads Høgstedt Danquah 与 Jeppe Lund Andersen 分享了 LEGO Group 如何构建平台与产品，以应对 7×24 生产、受限的网络连通性、高韧性与低延迟等约束。
- [Why Kubernetes Is Inappropriate for Platforms, and How to Make It Better](https://kccnceu2024.sched.com/event/1YePC/why-kubernetes-is-inappropriate-for-platforms-and-how-to-make-it-better-stefan-schimanski-upbound-mangirdas-judeikis-cast-ai-sebastian-scheele-kubermatic) – Upbound 的 Stefan Schimanski、Cast AI 的 Mangirdas Judeikis、Kubermatic 的 Sebastian Scheele 讨论了如何扩展 Kubernetes、调整其架构使其更适合承载平台。

### 第三天 – 3 月 22 日

- [Rapid IDP Capability Development and Automated Testing at Autodesk](https://kccnceu2024.sched.com/event/1YeRp/rapid-idp-capability-development-and-automated-testing-at-autodesk-jesse-sanford-greg-haynes-autodesk) – Autodesk 的 Jesse Sanford 与 Greg Haynes 展示了 IDPBuilder 如何在几分钟内搭起一套 CNOE 参考架构，而前置依赖只有 Docker。
- [Search at Shopify: Highly Available Platform for Data Resilience and Compliance](https://kccnceu2024.sched.com/event/1YeSk/search-at-shopify-highly-available-platform-for-data-resilience-and-compliance-leila-vayghan-shopify) – Shopify 的 Leila Vayghan 展示了如何用 Kafka 对每分钟数百万份文档做有序、实时的索引，以实现高可用。

### 圆桌讨论与展位演讲

*你看，KubeCon 上关于平台工程的讨论实在是太多了！*

除了主会期的演讲之外，还有圆桌讨论、其他同场活动上的演讲，以及 TAG App Delivery 展位上的分享。虽然我们并没有所有这些演讲的视频，但其中一些很有意思，比如围绕用 Backstage 做自助式基础设施，以及 Kubernetes 开发者体验模式的那几场。

Lian、Thomas、Mauricio 和 Atul 参加了在 RedHat OpenCommons 同场活动上的一场圆桌讨论——[From Platform Engineering To Developer Success](https://www.youtube.com/watch?v=PfrUObDwvyQ)。

以我参加 KubeCon 的经验来看，就平台工程而言，这届一定是最丰产的一届。演讲引人入胜，平台工作组十分活跃，展位前也人头攒动。

[KubeCon NA 2024 的 CFP 已经开放](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/cfp/)了，请分享你在平台工程方面的有趣提案，让世界知道你在做的了不起的事。

## Platform Coffee Meetups——巴黎版

平台工作组让我最喜欢的一点，是我们在 KubeCon 期间组织的线下**咖啡聚会**。我第一次参加是在 KubeCon 芝加哥，我很喜欢这个概念。

任何人都会被邀请，一边喝咖啡一边讨论与平台和平台工程相关的一切。了解平台工程世界里正在发生什么、见到背后那些了不起的人，是一种很棒的体验。

这一次我们把咖啡聚会办了四天，每天都有大量的人前来。就着可颂、巧克力面包和欧式咖啡，我们从「平台到底是什么」聊到「平台的成事标准」——这些讨论都很有见地。

## 关键收获

这是我第二次线下参加 KubeCon，也是第四次参加。这也是我第二次在线下见到平台工作组的成员。虽然我们每月都会在电话会上连线，并一起推进 [Platform Whitepaper](https://tag-app-delivery.cncf.io/whitepapers/platforms/)、[Platform Maturity Model](https://tag-app-delivery.cncf.io/whitepapers/platform-eng-maturity-model/) 以及进行中的 [Platform as a Product paper](https://github.com/cncf/tag-app-delivery/issues/553) 这类令人兴奋的工作，但线下见面要好得多。

此外，要大力感谢 TAG App Delivery 和 WG Platforms 的成员们——从 KubeCon 宣布之日起他们就很给力，KubeCon 期间更是超级活跃。另外，首届 Platform Engineering Day 大获成功，坐满人的会场就是对平台工程重要性与关注度的明证。

除了参与一场平台工程圆桌之外，我也听到了不少关于人们如何穿越平台工程迷宫的精彩演讲。我尤其被那些关于自定义衡量平台成功、以及 AI-ready 平台的讨论所吸引。这些讨论中我最享受的一点，是对开发者体验及其更广泛生产力效应的关注。

## 加入我们！

作为这个有趣又有智识的群体的一员，我可以保证这是最乐于互动、最乐于帮忙的工作组之一。无论你是刚刚听说平台工程，还是已经做了多年专业平台建设，都欢迎加入平台工作组，与我们一起塑造平台的未来。

加入我们的 [WG-Platforms Slack](https://cloud-native.slack.com/archives/C020RHD43BP) 开始吧。发条消息做个自我介绍，告诉我们你想要什么，团队里会有人帮你上手 🙂

---

## 总结

- **这届的实质进展是「有了独立会场」**：Platform Engineering Day 从同场活动升级为独立议程，12 场演讲加 2 场圆桌，说明平台工程已经从边缘话题变成有稳定受众的分会场。
- **议题重心在「人」而不在「技术」**：最受关注的两个议题是 IDP 的 UX 与采纳率、以及产品思维（Platform as a Product）。多条线索都指向同一结论——平台失败通常不是因为组件选错，而是因为没人用。
- **成熟度模型开始被真实使用**：挪威公共部门、OpenCredo 等团队用 CNCF Platform Engineering Maturity Model 做自我评估，这是模型从纸面走向实践的一个信号。
- **AI 成了平台的新需求方**：AI-ready 平台、用云原生 OSS 搭 AI 驱动的 paved road、以及给 AI Agent 留出接入位，是这届新增的第三条线索。
- **登台的大多是大厂的真实落地**：Bloomberg、Elastic、LEGO、Autodesk、NatWest、Shopify、NYT、Spotify 都在讲自己踩过的坑，这类议题的价值在于约束条件真实，但也要注意幸存者偏差——做成的人才会来讲。
- 一句话概括：2024 年欧洲 KubeCon 上，平台工程的讨论从「怎么搭」转向「怎么被用起来、怎么量出来」。

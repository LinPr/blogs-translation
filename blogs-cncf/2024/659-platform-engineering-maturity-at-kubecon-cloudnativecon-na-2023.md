# KubeCon + CloudNativeCon NA 2023 上的平台工程成熟度

> 原文标题：Platform engineering maturity at KubeCon + CloudNativeCon NA 2023
> 原文链接：https://www.cncf.io/blog/2024/01/03/platform-engineering-maturity-at-kubecon-cloudnativecon-na-2023/
> 发布日期：2024-01-03

---

## 核心要点

- 平台工程是 KubeCon NA 2023 上最大的主题之一，讨论重心已从「怎么在 Kubernetes 上搭平台」转向「怎么规模化、怎么优化」。
- CNCF TAG App Delivery 发布平台白皮书，给出 CNCF 项目如何拼成完整平台的参考架构；BACK Stack（Backstage + Argo + Crossplane + Kyverno）是其中一个具体组合。
- CNCF Platforms 工作组发布平台工程成熟度模型首版：**5 个方面**（Investment、Adoption、Interfaces、Operations、Measurement）× **4 个级别**（Provisional、Operational、Scalable、Optimizing）。
- 会上反复出现的共识是「不要 shift left 给开发者，而要 shift down 回平台」：安全、Kubernetes、基础设施的复杂度应由平台吸收，而不是摊给每个开发者。
- 平台编排器（Platform Orchestrator）被视为平台的最后一块关键拼图：Score 描述工作负载，Orchestrator 匹配基线资源并生成配置，再由 ArgoCD 部署到目标集群。
- 成熟度讨论已转向经验分享：Relex Solutions 与 GoTo Financial 分别给出了收益清单与「踩过的坑」，包括自建核心团队、文档、反馈机制与迁移回滚方案。

## 导读

这是一篇 KubeCon NA 2023 的现场复盘，但它的价值不在「我去了哪些 session」，而在作者把散落在各场演讲里的平台工程线索串成了一条主线：能力与构件 → 开发者体验 → 成熟度与经验 → 编排器。文中引用了大量一手材料——CNCF 白皮书、成熟度模型、两位工程师的实战复盘、以及 ThoughtWorks 与 Microsoft 对「平台编排」的定义。读完之后，你可以拿到的是一张判断自己平台处在哪个阶段的坐标图，以及一个常被忽略的结论：把复杂度往下压到平台，比往上推给开发者更可持续。

---

平台工程是 2023 年芝加哥 KubeCon NA 上极为突出的主题，比以往任何时候都更受关注。

越来越多的公司启动了相关计划，以梳理平台工程最佳实践、构建内部开发者平台。

> KubeCon 历来是一个聚焦基础设施与运维的大会，但我们不能忘记我们最主要的（平台）客户：开发者。
> —— [Daniel Bryant](https://danielbryantuk.medium.com/kubecon-chicago-key-takeaways-3de5ca13b375)

这届 KubeCon NA 2023 非常精彩！这是我第二次线下参加这个大会，也是第一次以云原生大使（Cloud Native Ambassador，CNA）的身份、第一次代表 Humanitec 参加。我的核心收获依然是：线下参会最大的学习与成果，来自你遇到的人、你进行的讨论、你做的或看到的 demo 与演讲等等。所以说实话，我现在越来越少的去听演讲了——我会在会后几天录像上线时再看：[CNCF [Cloud Native Computing Foundation]](https://www.youtube.com/channel/UCvqbFHwN-nwalWPjPUKpvTA)。

同样重要的是主会之外发生的事情：Cloud Native Rejekts、BackstageCon / IstioCon / ArgoCon 这类同址活动、解决方案展示区等等，以及来自社区与产品的各种公告。这篇文章里我会提到很多。

## 我的核心收获

围绕这届 KubeCon NA 2023，我捕捉到的平台工程相关主题如下，也是本文会依次展开的内容：

- **平台的能力与构件**：很多技术都是塑造你自己平台的使能要素。
- **开发者体验（Developer Experience）**——它与开发者生产力一起，构成平台工程最主要的业务驱动力。
- **成熟度、最佳实践与经验教训**——现在有越来越多演讲在分享他们在 Kubernetes 之上做平台工程的具体建议、失败案例、成功经验与「配方」。信息量很大，也非常有启发！
- **平台编排器（Platform Orchestrator）的兴起**——平台编排器负责在规模化前提下改善不同干系人与平台交互、以及平台抽象层的体验。这是关键的构件！

## 平台的能力与构件

[CNCF TAG App Delivery 宣布了《Platforms for Cloud-native Computing》白皮书](https://tag-app-delivery.cncf.io/blog/announcing-a-whitepaper-on-platforms-for-cloud-native-computing/)，它建立在开源软件与社区标准之上：

> 它展示了当今的 CNCF 项目如何组合在一起，成为完整平台计划的基础。

[Ritesh Patel（Nirmata）与 David Murphy（Upbound）的演讲《Introducing the BACK Stack!》](https://sched.co/1R2uS)就是复用这份白皮书中参考架构的一个具体例子，并给出了带明确取舍的工具组合：Backstage、Argo、Crossplane 与 Kyverno：

[Introducing the BACK Stack! — Ritesh Patel, Nirmata & David Murphy, Upbound](https://sched.co/1R2uS)

这与最近的 CNOE 计划也非常契合：

> Cloud Native Operational Excellence（简称 CNOE，读作 Kuh.noo）是一项联合行动，用来共享开发者工具、思路与模式，帮助组织做出有依据的技术选择、解决共同的痛点。
> —— [CNOE — A Joint Effort (Adobe, AWS, Autodesk, Salesforce and Twilio) to Share Internal Developer Platform Tools and Best Practices. | CNOE](https://cnoe.io/blog/welcome)

*注：CNOE 曾在 [CNCF TAG App-Delivery Meetup @ KubeCon NA 2023](https://www.youtube.com/watch?v=NZCmYRVziGY&t=7980s) 上做过分享。*

这届 KubeCon NA 2023 上让我感兴趣的构件之一是 **Dapr**。我最近写过一篇关于它的实践博客：[*Dapr with Score and Humanitec —— 用「加强版」的方式提升平台开发者体验*](https://medium.com/@mabenoit/dapr-with-score-and-humanitec-developer-experience-with-your-platform-on-steroids-a848f2de0a5a)。

另一个很受欢迎的构件是 **Backstage**。Backstage 有自己的同址活动 [BackstageCon NA 2023](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/backstagecon/)，视频已经可以在[这里](https://www.youtube.com/playlist?list=PLj6h78yzYM2PxiInfZi2OKu1KluNfbLtc)看到。但我依然到处听到这句话：*「Backstage 是构建自有统一开发者门户/UI 的关键，而且非常强大，但它构建与维护起来很复杂」*。另外，开发者门户（Developer Portal）与开发者平台（Developer Platform）之间的混淆依然大量存在。

以下是我记录的一些演讲与笔记，目的是从已经实施 Backstage 多年的人那里多学一点：

- [5 分钟讲 5 条 Backstage 经验](https://www.youtube.com/watch?v=Ojh6Ekc3ifc&list=PLj6h78yzYM2PxiInfZi2OKu1KluNfbLtc&index=4&t=6s)——Backstage 不是魔法，它需要一段组织层面的旅程。Backstage 必须同时对齐领导层与开发者的目标。如果你在推广上遇到困难，那说明你没有聚焦真正的问题。
- [采用 Backstage 时的 4 个常见陷阱（KCD Austria）](https://www.youtube.com/watch?v=eyvNKmm59qs&list=PLj6h78yzYM2PTPkBA07fiLtPuj_OFuvL0&index=31)——Backstage 是构建统一开发者门户的好工具，但起步可能很复杂，第二天的运维同样棘手。
- [Jorge Lainfiesta —— Backstage 适合我吗？（KCD Denmark）](https://www.youtube.com/watch?v=5ZuuGMMk9K8&list=PL09s8ZalKQe85iIzlixAOQEh_oFMoMKtM&index=14)——很好地概览了 Backstage 的特性，并给出实用的最佳实践，帮你判断什么时候需要、什么时候不需要。

所以，现在你的平台已经跑在 Kubernetes 之上，用上了 Backstage、Argo/Flux、Crossplane/Terraform、Istio/Linkerd、Kyverno/OPA Gatekeeper 等等。

很好！

但说到底，这些只是工具与技术，对吧？你有没有解决「把平台抽象给你的用户」这件最重要的事——*也就是公司产品的开发者们*？他们拿到的抽象层级合适吗？也许并不合适。

从这里看，开发者依然在写 Kubernetes YAML 文件、Helm chart 或 Kustomize overlay。这对他们来说是最高效的体验吗？他们需要成为 Kubernetes 专家（至少达到 [CKAD 水平](https://training.linuxfoundation.org/certification/certified-kubernetes-application-developer-ckad/)）吗？也许不需要。

他们还需要成为安全专家吗？[Melissa McKay（JFrog）的这场 Cloud Native Rejekts 演讲](https://cfp.cloud-native.rejekts.io/cloud-native-rejekts-na-chicago-2023/talk/RTP8MN/)正是在讨论这一点：

> 默认认为所有开发者都具备处理这份额外工作负载的能力，是不合理的。
> —— [Don’t Expect Developers to be Security Experts! :: Cloud Native Rejekts NA (Chicago) 2023](https://youtu.be/FIBaipAJ1J0?list=PLnfCaIV4aZe-4zfJeSl1bN9xKBhlIEGSt&t=11627)

此时真正缺失的，仍然是实打实的**开发者体验**！

## 开发者体验（DX）

在我之前的博客 [Why Platform Engineering is so important? And what is it by the way?](https://medium.com/google-cloud/why-platform-engineering-is-so-important-and-what-is-it-by-the-way-98c0f0c2b042) 中，我这样概括平台工程的定义：

> 为了在**保持稳定**的同时**提升速度**，平台工程关注的是**开发者体验**。它通过平台暴露的、**有良好支持的 Golden Path**来**抽象复杂度**，从而避免摩擦、加速采用。这个平台以**产品思维持续改进**。

这届 KubeCon NA 2023 的主题演讲 [Blueprint Banter: Cloud Native Conversations by the Fireside](https://www.youtube.com/watch?v=yVyMveT6RCA&list=PLj6h78yzYM2MYc0X1465RzF_7Cqf7bnqL&index=4) 从开发者体验的视角给出了很好的洞见：

> 作为开发者，基础设施被抽象掉了，它就是能用。我们需要交付代码，而不是去做 Kubernetes 或基础设施，聚焦在速度与业务价值上。安全被集中化，并 shift down 到平台，而不是 shift left 给开发者……

[KubeCon + CloudNativeCon North America 2023 | Flickr](https://www.flickr.com/photos/143247548@N03/albums/72177720312486917)

这也正是 [Kelsey Hightower 与 Nick Durkin 最近讨论](https://www.youtube.com/watch?v=XQ6QS0ST_SY)的内容：

> 不要 shift left 给开发者，而要 shift back/down 回平台，把几个月甚至几年的学习成果沉淀在平台里，而不是要求所有开发者都去学 Kubernetes、基础设施、安全等等。

在 [Open Source Summit China 2023](https://sched.co/1PTFX) 上，Puja Abassi 做了这个演讲，我觉得他说得非常到位：

> **能力必须从用户视角出发，而不是从技术或平台能力出发**——不是「我要 Grafana」，也不是「我要可观测性」，而是「我要调试我的应用，我需要数据来帮我做这件事」。
>
> **Jobs-To-Be-Done（JTBD）**——不是「我要一把电钻」或「我要墙上一个洞」，而是「我要把这幅画挂起来」。

[Platform Reality Has a Surprising Amount of Detail — Puja Abbassi, Giant Swarm](https://youtu.be/WEpBy8fhazk?t=359)

## 成熟度、最佳实践与经验教训

CNCF Platforms 工作组（WG）最近发布了首版[**平台工程成熟度模型**](https://tag-app-delivery.cncf.io/blog/announcing-the-platform-engineering-maturity-model/)。它把各种模式与观察组织成一个渐进式成熟度模型，包含 **5 个方面**（**Investment**、**Adoption**、**Interfaces**、**Operations** 与 **Measurement**）和 **4 个成熟级别**（**Provisional**、**Operational**、**Scalable** 与 **Optimizing**）。

说到成熟度与模式，我在 KubeCon NA 2023 上发现了两场很棒的演讲，讲者在 Kubernetes 之上做平台工程的旅程中分享了具体的建议、失败、成功与「配方」。内容丰富且极具启发！感谢两位作者！

[**第一场 —— 我们构建 Kubernetes 平台的旅程：成功、失败与宝贵的经验教训 —— Maryam Tavakkoli（Relex Solutions）**](https://sched.co/1R2s0)

[*该演讲也曾在 KCD UK 2023 上做过*](https://youtu.be/ADK8Vd5WNZU?list=PLj6h78yzYM2Nehc_dwkOtiXwaqbPSCGiG)*。*

> 加入这场 session，一起深入我们构建平台过程中的成功、失败与宝贵经验。

[Journey Of Building Our Kubernetes Platform: Successes, Failures, And Valuable L… Maryam Tavakkoli](https://www.youtube.com/watch?v=vHaE5kNrwnU&list=PLj6h78yzYM2MYc0X1465RzF_7Cqf7bnqL&index=8)

他们基于 Kubernetes 的平台给公司和开发者团队带来了不同的收益：

- 标准化与统一
- 安全与合规
- 成本优化
- 更快的部署周期

问题与经验教训：

- **内部团队**——拥有一个核心团队、而不是只依赖外部顾问，非常重要。
- **文档**——技术文档、发布说明、博客文章对知识共享非常重要。
- **反馈**——开发团队的反馈才是最重要的，拥有一个 Product Owner 很重要。
- **迁移计划**——技术与流程的变更不应被低估。你需要测试场景与回滚方案，以避免重大事故。
- **其他方面**——用资源标签做成本优化，加上停机/启机自动化；用锁与软删除策略预防事故。

[**第二场 —— 为「公司中的公司」构建、扩展并发展内部开发者平台 —— Joshua Bezaleel Abednego & Giri Kuncoro（GoTo Financial）**](https://sched.co/1R2md)

> 这场演讲会帮助你的平台团队应对当前与即将到来的并购后场景，基于我们团队在**将多个工程团队接入 IDP 时所遇挑战**上的**独特经验与教训**——我们认为这些内容**在社区里还很少被讨论**。

在他们的参考架构（模板来自 [McKinsey —— developer platform reference architecture](https://2023.platformcon.com/talks/platform-as-code-simplifying-developer-platform-design-with-reference-architectures)）中，他们展示了自己的构件与工具，值得特别指出的是他们需要一个自研的平台编排器。这是一个可扩展的工具，负责生成 Kubernetes manifest，再由 ArgoCD 部署。*我认为这是关键，也正是我后面在 Humanitec 部分要讨论的内容。*

[Building, Scaling, and Growing Internal Developer Platform for Companies Inside Companies — Joshua Bezaleel Abednego & Giri Kuncoro, GoTo Financial](https://youtu.be/19vx14_Z4sw?list=PLj6h78yzYM2MYc0X1465RzF_7Cqf7bnqL&t=312)

另一个被强调的最佳实践是 Task Force 这个概念的重要性（在 Team Topologies 中称为 Enabling Team），它负责在领导层、产品与平台团队之间架桥、把点连起来：

他们的关键结论：

- **整合工具**带来成本收益，恢复生产力，并改善协作。
- **寻找盟友**，跨公司共同填补空白，并为推广造势。
- 支持由运动驱动的整合，但也要请领导层授权以加速**对齐**。

如果你想听更多他们的故事，他们还分享了关于 ArgoCD 实现的更多洞见：[GoTo Financial’s Story: Towards 10k ArgoCD Apps to Support Billions of $ Transactions — Yudi Andrean Phanama & Giri Kuncoro, GoTo Financial](https://sched.co/1R2po)（[视频](https://www.youtube.com/watch?v=qoN9Exm7Ue4&list=PLj6h78yzYM2MYc0X1465RzF_7Cqf7bnqL&index=163)）。

## 平台编排器的兴起！

*本文大部分内容我都是以云原生大使（CNA）的身份写的。这里我要换上 Humanitec 的帽子——我在那里担任 Customer Success Engineer，用我们的 Humanitec Orchestrator 产品与客户一起落地具体的内部开发者平台。激动人心的时刻！*

在 KubeCon NA 2023 上，我们是赞助商之一，也有自己的展位。我有幸在现场与客户、潜在客户和社区交流。听真实的问题、讨论真实的问题，对我来说既鼓舞人心又非常重要。我们见了几百人，演示了产品，也展示了对于「已经有平台、但在规模化与优化开发者使用平台的方式上仍有困难」的公司，我们能提供什么价值。

我的核心收获，以及这些交流中反复听到的痛点（免责声明：这里说的是规模化场景，即已经有平台、且具备一定成熟度的企业）：

- **把复杂度 shift left 给开发者这条路走不通。** 开发者不该去写 Kubernetes manifest、处理 Kubernetes 安全，也不该写 Terraform。他们想专注于代码，而且他们应该如此。
- **平台工程师的负担太重了。** 他们需要把安全与治理标准、通用最佳实践沉淀到平台里，同时既不成为瓶颈，也不限制开发者的速度。

这正是 Humanitec 在解决的问题：我们的产品让平台团队降低认知负荷、推动标准化、大幅缩短上市时间。

> [Humanitec](https://humanitec.com/) 赋能平台工程师为企业构建完美的内部开发者平台。我们的产品让平台团队降低认知负荷、推动标准化、大幅缩短上市时间。

- **Score**：这里的主导原则是，让开发者用 Score 这类工作负载规范，以抽象的术语描述他们的工作负载及其相关依赖。
- **Humanitec Orchestrator**：它接收抽象请求与相关上下文，匹配到基线资源定义，创建或更新相关基础设施；随后生成配置文件、把一切串接起来，最终部署到目标 Kubernetes 集群。
- **Humanitec Portal**：这个 UI 提供单一视图，呈现用量、指标、健康评分与可执行操作，是一个用于自助操作的直观界面。

{{< figure src="/images/posts/cncf/659-platform-engineering-maturity-at-kubecon-cloudnativecon-na-2023/01-orchestrator.svg"
    caption="平台编排链路：开发者用 Score 描述工作负载，Orchestrator 把它匹配到基线资源定义并生成配置，最终由目标集群侧（如 ArgoCD）完成部署。" >}}

> 有了 Humanitec，我们的开发者除非自己想，否则不需要碰 Kubernetes。这给团队卸下了很多压力，让他们能专注于最擅长的事——为客户创造出色的解决方案。*——*[Igor Kantor，Convera 软件工程总监](https://humanitec.com/customers/convera)

*注：Score 也曾在 [CNCF TAG App-Delivery Meetup @ KubeCon NA 2023 上由 Atulpriya Sharma 分享](https://www.youtube.com/watch?v=NZCmYRVziGY&t=10940s)。*

顺便说一句，如果你想看这套东西配上具体场景的现场演示，可以看看我最近写的这篇博客：[**Dapr with Score and Humanitec —— 用「加强版」的方式提升平台开发者体验**](https://medium.com/@mabenoit/dapr-with-score-and-humanitec-developer-experience-with-your-platform-on-steroids-a848f2de0a5a)。

我们的产品与工程团队在过去几周、几个月里一直在为客户发布新特性，我也做了一些 demo 来展示这些很棒的东西！

- [Humanitec 面向内部开发者平台的参考架构](https://humanitec.com/reference-architectures)已发布！可以看[介绍](https://developer.humanitec.com/training/master-your-internal-developer-platform/introduction/)和配套的[教程](https://developer.humanitec.com/training/master-your-internal-developer-platform/setup-ref-arch-in-your-cloud/)。
- [Humanitec CLI](https://developer.humanitec.com/platform-orchestrator/reference/cli-references/)
- [带 External Secret Stores 的 Humanitec Operator](https://developer.humanitec.com/integration-and-extensions/humanitec-operator/overview)
- [自定义工作负载配置（Custom Workload Profiles）](https://developer.humanitec.com/integration-and-extensions/workload-profiles/custom-workload-profiles/)
- [新的 Service User UI](https://humanitec.com/blog/feature-announcement-new-service-user-ui)
- [Terraform Driver 正式 GA](https://humanitec.com/blog/the-humanitec-terraform-driver-enters-general-availability)
- [用新的克隆 UI 简化变更晋级](https://humanitec.com/blog/simplify-change-promotion-with-our-new-cloning-ui)
- [重新设计的 Platform Orchestrator UI 介绍](https://humanitec.com/blog/introducing-the-redesigned-platform-orchestrator-ui)

[Azure、AWS 与 Google Cloud 的参考架构（humanitec.com）](https://humanitec.com/reference-architectures)

## 收尾

如前所述，参加这届 KubeCon NA 2023 让我非常享受，与人会面、交流带来了很多洞见，用我们的内部开发者平台参考架构演示 Humanitec 产品也是如此。

KubeCon 的会议与演讲正越来越聚焦于客户与开发者。

平台工程无处不在——你有看到哪场演讲完全不谈平台工程吗？🙂

问题已经不再是「如何在 Kubernetes 之上构建平台」。这方面我们有大量指针、白皮书与参考架构，覆盖得很好、内容也很扎实——如果你还处在这个阶段的话。

[KubeCon + CloudNative North America 2023: Empowering Users Through Platform Engineering by Adriana Villela and Ana Margarita Medina](https://kccncna2023.sched.com/event/3869425e16fb5c4f523e77fcde5af79f?iframe=no)

开发者体验是构建平台时最主要的驱动力与产出之一。把平台当作产品来看待，是其中一个好的实践。

现在社区与最终用户想分享（并互相学习）的，是如何规模化与优化自己的平台实现：向下压而不是向左推、真实经验、最佳实践、成功/失败故事等等，这正是我们越来越多看到的内容。

最后但同样重要的，是那块「锦上添花」的拼图，也是你平台最终需要的关键构件——编排器：

[Platform Orchestration: an industry game-changer?](https://www.linkedin.com/posts/kvgruenberg_something-really-big-is-coming-the-era-activity-7138873736547454976-DvlM/)

如果你想看这部分「平台编排」在实际中如何运作、更多细节，我在另一篇博客里做了演示：[Dapr with Score and Humanitec —— 用「加强版」的方式提升平台开发者体验](https://medium.com/@mabenoit/dapr-with-score-and-humanitec-developer-experience-with-your-platform-on-steroids-a848f2de0a5a)。

**平台编排**是 [ThoughtWorks 描述的技术之一](https://www.thoughtworks.com/radar/techniques/platform-orchestration)，[Microsoft 最近也做了文档化说明](https://learn.microsoft.com/en-us/platform-engineering/developer-self-service#developer-platform-orchestrator)（他们刚刚发布的 [Radius](https://www.youtube.com/watch?v=NZCmYRVziGY&t=10940s) 也与之对齐）：

> 开发者平台编排器让开发者或系统能够使用模板发起要执行某个动作的请求。它自己并不执行这些动作，而是与任务引擎、工作流引擎或另一个编排器协作来完成。这是你的自助服务基础中必须确保具备的关键部分之一。
> —— [Design a developer self-service foundation | Microsoft Learn](https://learn.microsoft.com/en-us/platform-engineering/developer-self-service#developer-platform-orchestrator)

说得太对了！

## 接下来是什么？

2024 年平台工程肯定还会有更多内容！

在 [KubeCon + CloudNativeCon Europe（2024 年 3 月）](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/)上，你会听到、学到更多平台工程相关的内容：

- [Platform Engineering Day EU 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/platform-engineering-day/) → 这是新增的！
- [AppDeveloperCon EU 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/appdevelopercon/)
- [BackstageCon EU 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/backstagecon/)

另外，我强烈建议你加入平台工程师社区的全球之家（[**platformengineering.org**](https://platformengineering.org/)），并报名参加 2024 年 6 月举办的 [PlatformCon 2024 —— The Platform Engineering Conference](https://platformcon.com/)，也在那里投稿演讲！你可以在这里看到 2023 年那届有多成功：[Top PlatformCon 2023 insights and highlights](https://humanitec.com/blog/top-platformcon-2023-insights-and-highlights)。

[The global home for Platform Engineers (platformengineering.org)](https://platformengineering.org/)

最后，如果你想直接听 **CNCF TAG App Delivery 的 WG Platforms** 的声音，这里是入口：[CNCF TAG App Delivery](https://community.cncf.io/tag-app-delivery/)。你也可以读一下[如何开始为 WG Platforms 做贡献 | CNCF TAG App Delivery](https://tag-app-delivery.cncf.io/blog/contributing-to-wg-platforms/)。

## 我想听听你的看法！

你对 KubeCon NA 2023 有什么自己的观察？有没有我在这篇文章里漏掉的平台工程相关演讲、公告？

欢迎留言分享你的学习与核心收获！

## 其他关于 KubeCon NA 2023 的精彩文章

以下是其他一些关于 KubeCon NA 2023 的精彩文章，不只聚焦平台工程，因此你还能读到关于 Gen AI、安全、WASM 等趋势的内容。

- [KubeCon North America 2023 Retrospective: What A Difference A Year Makes | by Adri Villela](https://adri-v.medium.com/kubecon-north-america-2023-retrospective-what-a-difference-a-year-makes-4ed93b477078)
- [KubeCon Chicago Key Takeaways. The (slow) rise of AI, the domination… | by Daniel Bryant](https://danielbryantuk.medium.com/kubecon-chicago-key-takeaways-3de5ca13b375)
- [KubeCon + CloudNativeCon North America 2023 Wrap-up | by Allesandro Vozza](https://www.linkedin.com/pulse/kubecon-cloudnativecon-north-america-2023-wrap-up-alessandro-vozza-gleme/)
- [KubeCon NA 2023 | by Mauricio Salatino](https://www.salaboy.com/2023/11/13/kubecon-na-notes/)
- [Key Takeaways from KubeCon + CloudNativeCon North America 2023 | by Ankur Kumar](https://medium.com/vedcraft/key-takeaways-from-kubecon-cloudnativecon-north-america-2023-86219684f2d9)
- [Kubernetes Enters Its Second Decade: Insights from KubeCon Chicago (chkk.io)](https://www.chkk.io/blog/kubernetes-enters-its-second-decade)
- [My KubeCon + CloudNativeCon Adventure | by Hope Oluwalolope](https://www.linkedin.com/pulse/my-kubecon-cloudnativecon-adventure-hope-oluwalolope-psa1c/)
- [The Cloud SustaiNative Era: A Recap of KubeCon + CloudNativeCon NA 2023](https://www.linkedin.com/pulse/cloud-sustainative-era-recap-kubecon-cloudnativecon-na-jasim-pgecf/)
- [My Adventure at KubeCon: A Techie Teen’s Take on the Tech Universe — DEV Community](https://dev.to/angeljrp/my-adventure-at-kubecon-a-techie-teens-take-on-the-tech-universe-3cjo)
- [My KubeCon + CloudNativeCon NA Chicago 2023 Experience | by Atulpriya Sharma](https://www.cncf.io/blog/2023/11/28/my-kubecon-cloudnativecon-na-chicago-2023-experience/)
- [Kubernetes Podcast from Google: KubeCon NA 2023](https://sites.libsyn.com/419861/kubecon-na-2023)

希望你喜欢这篇！Happy sailing, happy platforming! 🙂

> 💡 **译注**：为什么会上反复强调「shift down 而不是 shift left」？shift left 的原意是把质量与安全的检查前移到开发阶段，这本身没错；但当平台的技术栈复杂到一定程度，把 Kubernetes、Terraform、安全基线全部推给每个开发者，等于把「平台团队该吸收的复杂度」摊派成了 N 份重复劳动。shift down 的思路是把这些能力下沉成平台的默认值——开发者只表达意图（用 Score 之类的抽象规范），平台负责生成符合治理要求的配置。这也解释了为什么「平台编排器」会被单独拎出来当作关键构件：它是意图与实现之间的翻译层，没有它，抽象就落不了地。

## 总结

- **主题的重心已经转移**：KubeCon NA 2023 上讨论的不再是「要不要建平台」，而是「怎么规模化、怎么优化、怎么少踩坑」。
- **成熟度模型是这次最可复用的产出**：5 个方面 × 4 个级别，可以当作自评表，判断团队处在 Provisional 还是已经到 Optimizing。
- **两个实战复盘值得对照阅读**：Relex 给出了收益清单（标准化、安全合规、成本、部署速度）与五条教训；GoTo Financial 给出了并购后多团队接入 IDP 的组织经验。
- **开发者体验是目标，不是副产品**：Golden Path、JTBD 视角、把平台当产品，这几条都在讲同一件事——降低开发者的认知负荷。
- **编排器是抽象落地的关键**：Score 描述意图 → Orchestrator 匹配资源基线并生成配置 → ArgoCD 部署，这条链路决定了「开发者不碰 Kubernetes」能不能成立。
- **注意视角**：作者在后半段以 Humanitec 员工身份介绍产品，产品能力部分应按厂商材料看待，架构判断部分则可独立采信。

# 是时候画一条 Kubernetes 价值线了

> 原文标题：It's time for the Kubernetes value line
> 原文链接：https://www.cncf.io/blog/2023/06/20/its-time-for-the-kubernetes-value-line/
> 发布日期：2023-06-20
> 原文作者：Rita Manachi（VMware）

---

## 核心要点

- VMware《State of Kubernetes》报告连发 5 年，2023 年的结论是：生态已成熟，重点从「追新技术」转向「证明业务价值」。
- 「价值线」（value line）是决定哪一层 IT 栈自建自定、哪一层外包给厂商或云服务的判据，Kubernetes 团队应当把工作重心放在价值线之上。
- 报告显示「满足安全与合规要求」是部署和管理 Kubernetes 的第二大挑战；CNCF 生态里已跟踪 94 个安全与合规项目（合计市值 $1.9T、融资 $4.1B）。
- 光有平台拿不到收益：不改变团队协作方式（平台工程、安全左移、软件供应链、产品管理思维），预期价值就会落空。
- 「无工单」（go ticketless）是弹性与策略执行兼得的关键——用 Backstage 类内部开发者门户和 golden path 替代审批流。
- 作者的核心论点是「安全就是开发者体验」：安全团队必须在设计阶段就介入，同时必须给开发者配套工具。

## 导读

这是一篇立场鲜明的观点稿，来自 VMware 对《State of Kubernetes 2023》报告的解读。它要回答的问题是：Kubernetes 已经在企业 IT 里扎根五年了，为什么很多组织还是没感受到它的价值？作者的答案不是技术性的——技术红利（自动化、可移植性、弹性）早在第一年就兑现了，剩下没兑现的是「组织怎么用平台」这一层。文章把解决方案收束成两条：一是用「价值线」判断哪些层该自建、哪些该外包；二是把安全、golden path、内部开发者门户当作开发者体验的一部分来做，而不是当作上线前的关卡。文中插入了四位一线从业者的引述，用来支撑「平台要被当作产品运营」这个论点。

---

Kubernetes 会长期存在。但如果不改变团队的协作方式，组织从新平台上获得的收益并不会多。下面讲讲如何开始从 Kubernetes 里找到真正的业务价值。

在《[State of Kubernetes 报告](https://tanzu.vmware.com/content/ebooks/stateofkubernetes-2023?utm_source=CNCF&utm_medium=post&utm_campaign=SoK8s)》发布的这五年里，我们目睹了数百个开源项目和商业实践成长为一片繁荣活跃的云原生生态。随着这片生态走向成熟，对创新的追逐会让位于对价值的追逐——就像农夫和园丁那样，到了收获劳动果实的时候；而对 Kubernetes 从业者来说，这意味着要在价值线之上开展运营。

正如我的同事 Michael Coté 在[发表于 The New Stack 的一篇文章](https://thenewstack.io/survey-shows-companies-moving-away-from-diy-kubernetes/)中提到的：「**价值线**（value line）这个概念是一种工具，用来指导你应该在 IT 栈的哪些层自建与定制、在哪些层把工作『外包』给厂商或云服务。」去年我们已经确认了 [Kubernetes 会长期存在](https://tanzu.vmware.com/content/blog/state-of-kubernetes-2022?utm_source=CNCF&utm_medium=post&utm_campaign=SoK8s)。最新一期 State of Kubernetes 调查中，多数受访者认同 Kubernetes 的价值已经超出 IT 本身；那么今年，我们要定义的就是 **Kubernetes 价值线**——*而它全部关乎你如何对待自己最具战略意义的资产：你的软件*。

> 💡 **译注**：所谓「价值线」是一条横向的判定线：线以下的部分（容器运行时、调度、网络、存储、集群生命周期）是商品化的、谁做都差不多，应当尽可能交给托管服务；线以上的部分（开发者体验、内部规范、交付流水线、业务逻辑）才是组织的差异化所在，值得自己投入人力。这条线不是固定位置——它随团队规模、合规要求和人才储备移动；画错的表现通常是「自建了一堆集群，但没人有时间做平台」或者「外包到无法定制，业务被卡住」。

[来源：VMware《State of Kubernetes 2023》]

## 拥抱新的运营模型

「文化把技术当早餐吃掉」这句话能成为当下 IT 圈的口头禅，是有原因的。但这句俏皮话没说的是：技术也会随时间改变行为。组织可以通过采纳新的运营模型和纪律来加速技术驱动的文化演进——比如平台工程、[安全左移](https://thenewstack.io/golden-paths-start-with-a-shift-left/)、软件供应链，以及[产品管理思维](https://tanzu.vmware.com/content/white-papers/why-you-should-treat-platform-as-a-product?utm_source=CNCF&utm_medium=post&utm_campaign=SoK8s)。如果不改变团队的工作方式和对平台的对待方式，组织最终会失望：它期待的价值会落空。

Kubernetes 最广为人知的收益包括主要由自动化带来的运维效率，以及可移植性和弹性。Kubernetes 的声明式特性支撑了超级自动化（hyper-automation）。在应用开发和交付的全过程中拥抱自动化，需要一次思维方式的转变：它要求你相信「在对的时间自动化对的事情」不仅能带来显著的效率提升，还能让团队腾出手去做那些真正影响利润的更高价值的工作。

> *当被当作一个持续演进的产品来经营时，基于 Kubernetes 的平台可以提供无摩擦的开发者体验，让开发者专注于写代码。凭借自动化部署、扩缩容和容器化应用管理的能力，平台团队可以显著加快软件交付速度，并最终提升竞争力。*
>
> —— **Maciej Lelusz，evoila Poland CEO**

## 无工单化，换取弹性与策略执行

一个有效 IT 模型的典范，是既能平衡开发者速度与创新，又能兼顾策略执行与治理。这个往往难以达成的目标，从企业架构师、平台工程师到应用开发者和安全团队，人人都在追求。之所以困难，部分原因在于：今天支撑应用资产的大量系统和操作在建立时，基于工单的系统正是当时的现代范式。但分布式系统与[云原生](https://tanzu.vmware.com/cloud-native?utm_source=CNCF&utm_medium=post&utm_campaign=SoK8s)计算的普及，加上 [DevOps](https://tanzu.vmware.com/devops?utm_source=CNCF&utm_medium=post&utm_campaign=SoK8s) 这类运动的推进，从根本上改变了开发者工作和获取工具、服务、基础设施的方式。突然间，那些旧范式即使不算彻底过时，也显得沉重而压抑。

> *在我看来，Kubernetes 让我们跑得更快——它提供了一种简单的方式来把整条 CI/CD 流水线自动化，并遵循微服务架构。因此，小规模发布可以推到 test、QA，最终到 prod，而不必等其他团队。我的角色更偏基础设施侧，所以我的核心关注点是帮开发者把 Kubernetes 集群跑起来，以及像对待应用那样管理这些集群的生命周期——滚动更新、蓝绿发布等等。*
>
> —— **Pawel Piotrowski，S&T Poland 解决方案架构师**

基于 Kubernetes 的平台需要认真考虑开发者体验，包括流程、工具和良好的文档。像用 [Backstage](https://vmblog.com/archive/2022/11/03/going-backstage-to-close-the-developer-experience-gap.aspx) 搭起来的内部开发者门户（internal developer portal）就获得了大量关注，被视作平台工程师既推动创新又落实策略的方式。与此同时，[golden path](https://tanzu.vmware.com/content/blog/golden-path-to-cloud-success?utm_source=CNCF&utm_medium=post&utm_campaign=SoK8s) 这个概念——有明确主张的、定义良好的、面向具体任务且获得支持的软件构建与交付路径——也进入了我们的常用语汇。

> *Kubernetes 支持* [*golden path*](https://tanzu.vmware.com/golden-paths?utm_source=CNCF&utm_medium=post&utm_campaign=SoK8s)*，这不仅能对应用交付过程的每个阶段实施更严格的控制，还能让开发者专注于写代码，并把通往生产的路铺平。*[*启用左移模式*](https://thenewstack.io/golden-paths-start-with-a-shift-left/) *让我们可以在应用设计阶段以及整个应用开发和交付过程中引入恰当的标准。这不仅加快了应用开发，也让持续变更和更新变得更容易。我们发现这带来了更高质量的软件，并增强了我们应对市场变化的能力。*
>
> —— **Lukasz Zasko，Dell 首席工程师**

## 安全就是开发者体验

要衡量一个生态的普及程度，一种办法是看它周围有多少相关的安全工具、能力和特性。事实上，云原生计算基金会在云原生全景图里跟踪了 94 个安全与合规项目与产品（如果你关心这类数字的话：合计市值 $1.9T，融资 $4.1B）。[来源：[CNCF Cloud Native Interactive Landscape](https://landscape.cncf.io/)]。更不用说 KubeCon 有一整天专门讲安全，还有一个独立的[云原生安全大会](https://events.linuxfoundation.org/cloudnativesecuritycon-north-america/)。

安全似乎始终是 IT 界那头追不到的白鲸，但我们需要整体重新思考安全，并认识到它不是某个单一结果，而是一场持续的追求。这正是为什么衡量安全的价值会显得模糊。一种思路是把它看作应用开发与交付过程的一部分——这一点在 [Voices of the Vanguards](https://tanzu.vmware.com/content/ebooks/vmware-voices-of-the-vanguards?utm_source=CNCF&utm_medium=post&utm_campaign=SoK8s) 那篇关于衡量软件交付的文章里就讲得很清楚。

安全要真正有效，就必须集成并内嵌到你的流程与工作流中。这就是我们谈安全左移、使用 [SBoM](https://tanzu.vmware.com/content/blog/software-bill-of-materials?utm_source=CNCF&utm_medium=post&utm_campaign=SoK8s)、保护软件供应链时的意思。使用 golden path、内部开发者门户和平台工程纪律，并认识到安全是开发者体验的一部分——这些都有助于让「把安全做对」变得更容易。正如 Redmonk 分析师 Rachel Stephens 在博文《[Developer Experience Is Security](https://redmonk.com/rstephens/2022/02/17/devex-is-security/)》中所写：

*DevOps（以及 DevSecOps）是一场文化变革，而这场变革必须是双向的。安全团队需要更早地在桌边拥有席位。他们不能只是一个上线前的评审流程，还需要能在应用的设计阶段提供输入。同样地，这场文化变革也离不开支持开发者的工具。一个组织不能一边要求开发者承担 SDLC 中越来越大的部分，一边又不提供支持他们的工具。*

*而这意味着：开发者体验是一个安全问题。*

所以，State of Kubernetes 调查的受访者中，「满足安全与合规要求」在部署 Kubernetes 和管理 Kubernetes 两项上都位列第二大挑战，这并不令人意外。也许真正令人意外、或者说不那么为人所知的是：Kubernetes 其实有助于从软件开发过程到生产环境实现并启用持续安全。

> *安全已经烘焙进软件交付之中。Kubernetes 的架构让我们既能对 API 层实施预防性控制、使其与公司安全需求对齐，也能在应用（服务）层利用安全策略、RBAC 等等。*
>
> —— **Jaroslaw Gajewski，Eviden 云首席架构师**

想了解更多，可以免费下载 Adib Saikali 的书《[Securing Cloud Applications](https://tanzu.vmware.com/content/ebooks/securing-cloud-applications?utm_source=CNCF&utm_medium=post&utm_campaign=SoK8s)》，里面有使用 Kubernetes 和 Spring 的示例。你也可以看一场他近期的演讲，[*Securing the Service-to-Service Call Chain Patterns and Protocols*](https://tanzu.vmware.com/developer/tv/golden-path/28/?utm_source=CNCF&utm_medium=post&utm_campaign=SoK8s)。

看着 Kubernetes 和云原生生态走向成熟，至少可以说是件有意思的事——别的不提，光是它爆发得如此之快就已足够。既然 Kubernetes 已经嵌入企业 IT 版图，现在就该由我们来证明它的业务收益了，而这要求我们在价值线之上开展运营。

---

**关于作者：** Rita Manachi 在技术行业工作了 25 年。这期间她报道过多种开源技术和项目，横跨 Linux 高性能计算（HPC）到 Java IDE，以及其间的大量内容。目前她在 VMware Tanzu 团队负责内容创作与分享。

Twitter：@Ritam

Maciej Lelusz、Pawel Piotrowski、Lukasz Zasko 和 Jaroslaw Gajewski 是 VMware Tanzu Vanguards 的成员，这是一个由活跃的重度用户、客户和从业者组成的精选群体，他们与社区分享自己对技术的热情与知识。可在[此处](https://tanzu.vmware.com/vanguard?utm_source=CNCF&utm_medium=post&utm_campaign=SoK8s)了解更多。

## 总结

- **技术红利已经在手，剩下的是运营红利。** 自动化、可移植性、弹性这些收益在第一年就兑现了；文章真正想说的是，同一份 Kubernetes，用旧的工单式流程去用，只能拿到前一半。
- **价值线是一条会移动的判据，不是一句口号。** 它随团队规模、合规要求、人才储备变化。自建过多会出现「有集群没平台」，外包过多会出现「平台无法定制、业务被卡」——两个方向的失败都很常见。
- **安全左移的前提是开发者体验。** Rachel Stephens 那句「开发者体验是安全问题」是全文的技术支点：不给工具、不给 golden path、只加评审关卡，结果就是团队绕过流程。
- **内部开发者门户不是装饰。** Backstage 类门户之所以被反复提到，是因为它同时满足两个诉求——平台侧能落地策略，开发者侧不必理解策略细节。
- **适用边界要注意：** 这是一篇厂商视角的观点稿，调查样本来自 VMware 自己的报告，引述者也多是 VMware Tanzu Vanguards 成员。结论方向可信，但具体数字（94 个项目、$1.9T 市值）应回到 CNCF Landscape 与报告原文核对。
- 一句话：Kubernetes 的价值不在集群里，而在你决定「哪些层不再自己做」之后腾出来的那部分人力。

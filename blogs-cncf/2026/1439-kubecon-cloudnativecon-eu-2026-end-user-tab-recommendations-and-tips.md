# KubeCon + CloudNativeCon EU 2026：终端用户 TAB 的议程推荐与参会建议

> 原文标题：KubeCon + CloudNativeCon EU 2026: End User TAB recommendations and tips
> 原文链接：https://www.cncf.io/blog/2026/03/20/kubecon-cloudnativecon-eu-2026-end-user-tab-recommendations-and-tips/
> 发布日期：2026-03-20
> 原文作者：终端用户技术咨询委员会（End User TAB）

---

## 核心要点

- 本届（阿姆斯特丹）为终端用户专门安排了三场 **BoF**：AI 基础设施与平台、GPU/推理/训练/网络的基础设施优化、AI 可观测性；另有改版的 Town Hall 与终端用户招待会。
- Town Hall 换形式：开场是若干 **5 分钟**短演讲，用来触发 TAB 与观众之间的讨论，而不是单向问答。
- 参考架构计划继续扩产，已发布架构的作者可在 poster session 现场答疑（[architecture.cncf.io](https://architecture.cncf.io/)）。
- 终端用户招待会定在**周二 17:30–18:30**，地点 Grand Cafe（Ground Level，入口 K 侧）。
- 推荐议程集中在三条主线：大规模迁移与零宕机的实操（Airbnb 1000 服务、DigitalOcean 20K+ 集群）、控制平面与网络的纵深技术（Spotify XDS 削减 75% 跨区流量、Gateway API 选型）、以及 AI/ML 平台的真实瓶颈（CERN 的 Kubeflow 可见性、Netflix 的 Agent 隔离）。
- 有几位成员都在强调同一件事：走廊里的对话与「把笔记带回团队」比多听一场更值。

## 导读

这是一篇参会指南，不是新闻。CNCF 终端用户技术咨询委员会（End User TAB）的成员各自挑出本届阿姆斯特丹站最值得终端用户花时间的议程，并给出一句「我为什么想看」——这句话才是重点，因为它暴露了大规模用户的真实关切：迁移如何不炸、成本如何不泄漏、可观测性如何不失控、AI 负载如何不成为新的黑箱。除了推荐，文中还汇总了 BoF、Town Hall、poster session 和招待会这些专为终端用户设的场次，以及两条非常务实的经验：别把日程排满、把结论带回团队。如果你要参会，这篇适合当作筛选器；如果你不去，它也是一份「2026 年平台团队在解决什么」的清单。

---

KubeCon + CloudNativeCon EU 2026 将在阿姆斯特丹把云原生社区、项目、厂商和终端用户聚在一起，这是最大的开源活动之一。

本文重点介绍可能对终端用户特别有价值的场次与活动，包括专门的讨论论坛，以及 [CNCF 终端用户技术咨询委员会（TAB）](https://www.cncf.io/people/end-user-technical-advisory-board/)成员给出的推荐，还有如何最大化利用这次活动的实用建议。

## 面向终端用户的内容

TAB 已经设想了多种方式来提升终端用户在 KubeCon + CloudNativeCon 的体验。这会是一个渐进的过程，但其中一些想法已经在阿姆斯特丹这届欧洲站之前落地了。

请务必不要错过这些与其他终端用户交流的机会。

### BoF（Birds of a Feather）

我们为终端用户安排了三场 BoF 场次，作为一个专门的讨论空间，聚焦具体议题，并产出最佳实践与待填补的空白。本次 KubeCon + CloudNativeCon 覆盖的主题是：

- [BoF: AI Infrastructure and Platform: LLMs, Agentic AI](https://sched.co/2IGXo)（AI 基础设施与平台：LLM 与 Agentic AI）
  - 召集人：Joseph Sandoval
  - 云原生平台上通用 MLOps 的最佳实践、在云原生基础设施上运行这类负载的常见痛点、现有生态的空白
- [BoF: Infrastructure Optimization for GPUs / Inference / Training / Networking](https://sched.co/2IGYJ)（GPU / 推理 / 训练 / 网络的基础设施优化）
  - 召集人：Ricardo Rocha
  - 低层运行时优化、CPU/GPU 的 NUMA 亲和性与绑核、低延迟网络、异构硬件支持
- [BoF: AI Observability](https://sched.co/2IGYS)（AI 可观测性）
  - 召集人：Alolita Sharma
  - 推理、训练与 Agent 负载的可观测性支持，当前生产环境中实际在用的工具，以及现有生态的空白

### Town Hall

我们照例会有 Town Hall，终端用户可以在这里向 TAB 提问。但这次我们改了形式：[开场](https://sched.co/2Isk4)是一系列 5 分钟的短演讲，用来触发 TAB 与观众之间的讨论。

### Poster session

我们持续推动发布更多来自终端用户的参考架构，你可以在[这里查看](https://architecture.cncf.io/)。我们为已发布架构的负责人提供了在 [poster session](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/) 上展示自己成果的机会。

走过去就能直接提问。

### 终端用户招待会

周二 17:30–18:30 将有一场面向 CNCF 终端用户成员的招待会。请到 Grand Cafe，Ground Level——大楼 K 侧入口。

## 议程精选

下面是从 TAB 成员那里收集来的议程推荐，以及今年如何更好地利用 KubeCon + CloudNativeCon 体验的额外建议。

不要犹豫，在走廊里拦住我们聊两句！

### Ahmed Bebars

##### **1000 Services, 1 Year, 0 Downtime: Airbnb's Zonal Cluster Migration**（1000 个服务、一年、零宕机：Airbnb 的可用区集群迁移）

演讲者：Sunny Beatteay，Airbnb

**我为什么想看：** 我一直在找那种「大型组织迁移关键工作负载、且对读者不可见地零宕机」的真实故事。Airbnb 讲的是他们如何在一年内把约一千个服务迁移到可用区（zonal）拓扑上、且零宕机。我特别感兴趣的是迁移策略、影响范围的思考方式，以及他们下次会怎么做得不一样。

##### **Kubernetes Autopsy: Live Debugging a Cluster Meltdown (Disney+ Hotstar)**（Kubernetes 尸检：现场调试一次集群崩溃）

演讲者：Sandeep Kanabar（Gen）、Aditi Gupta（Disney+ Hotstar）、Anshika Gupta（独立）

**我为什么想看：** 新闻与媒体平台会遇到和流媒体类似的流量尖峰与硬性 SLO。我很想听 Disney+ Hotstar 如何处理一次真实的 Kubernetes 集群崩溃：他们的遥测显示了什么（或者没能显示什么）、在压力下如何调试，以及他们做了哪些永久性改动来避免重演。

##### **Smart Routing at Scale: How Spotify's XDS Control Plane Cut 75% of Cross-Zone Traffic**（规模化智能路由：Spotify 的 XDS 控制平面如何削减 75% 的跨区流量）

演讲者：Yannick Epstein、Anya Hristova——Spotify

**我为什么想看：** 多可用区和多地域的部署很容易通过不必要的跨区流量悄悄漏钱。Spotify 讲他们如何用 XDS 控制平面把跨区流量削减 75%，正是那种既省钱又改善用户延迟的深度路由与控制平面故事。

##### **We Deleted Our Observability Stack and Rebuilt It With OTEL: 12 Engineers to 4 at 20K+ Clusters (DigitalOcean)**（我们删掉了可观测性栈，用 OTEL 重建：2 万多个集群、工程师从 12 人减到 4 人）

演讲者：Yash Sharma、Kunju Perath——DigitalOcean

**我为什么想看：** 可观测性往往是成本、复杂度和重复劳动悄悄积累的地方。DigitalOcean 围绕 OpenTelemetry 重建可观测性栈、覆盖 2 万多个集群，同时把团队从 12 人缩到 4 人——这听起来像一堂关于「聚焦正确信号、重想架构、在可见性与成本之间取得平衡」的大师课。

> 💡 **译注**：为什么「12 人到 4 人」这类指标值得警惕地读？团队缩编通常不是靠换协议本身实现的——OTLP 统一传输格式消掉的是多套 agent 与多套 exporter 的维护成本，真正省下的人力来自两件事：一是把「每个团队自己接一套」的分散采集收归平台统一管理，二是放弃「全都采集、事后筛选」的默认策略，改成按信号价值分级。换句话说，这不是 OpenTelemetry 的广告，而是一次组织决策的结果；照搬协议而不照搬取舍，很可能只是把 12 人变成 12 人加一套新的 Collector 集群。

### Alolita Sharma

##### **Collisions in the Dark: Illuminating the 95% of Kubeflow You Can't See**（黑暗中的碰撞：照亮你看不见的那 95% Kubeflow）

演讲者：Amine Lahouel 与 Laura Llinares，CERN

**我为什么想看：** 这是一场很有意思的演讲，CERN 的科学家会讨论他们从可观测性角度对 ML 平台基础设施性能的需求。深入、可执行的洞察——关于整个系统的性能、资源消耗与整体健康——对终端用户是关键 KPI。理解 CERN 在用这些 KPI 度量 ML 平台性能时的收获与挑战，会很有价值。

##### **Discover Cortex: High Scalability Metrics in 2026**（了解 Cortex：2026 年的高可扩展指标）

演讲者：Friedrich Gonzalez 与 Charlie Le，Apple

**我为什么想看：** 这场演讲会深入介绍 Cortex——一个用于可观测性指标存储的多租户框架——的最新特性，以及项目在可扩展性与可靠性方面接下来要推出什么的路线图。

##### **Is the Agent in the Room with Us Right Now?**（现在房间里的 Agent 和我们在一起吗？）

演讲者：Nick Rutigliano 与 Andrew Halaney，Netflix

**我为什么想看：** 在 Netflix 的规模上，把传统工作负载迁向 agentic AI 需要理解隔离的利弊。这些要求涉及安全、RBAC 网络配置、容器和用户命名空间，以及通用的 noisy neighbor 改进，对其他终端用户也会是有用的收获。

##### **GenAI Observability: Keeping GenAI Honest Without Oversharing**（GenAI 可观测性：不过度共享地让 GenAI 保持诚实）

演讲者：Liudmila Molkova，Grafana Labs

**我为什么想看：** 大多数终端用户正在把生成式 AI 用到自己的解决方案与服务里。这场演讲聚焦如何按 Generative AI Semantic Conventions 用 OpenTelemetry 为 AI 应用做插桩。理解性能与用量遥测很重要，但理解如何为合规与成本信息分离处理数据同样有价值。

##### 获得最佳体验的建议

- 选择与你最相关的主题和 track。我发现这能帮我筛出最感兴趣的议程
- 为从一场议程走到下一场预留时间
- 走廊里的讨论非常有价值
- 顺路去项目展区看看。如果你有一份心仪项目清单，项目展区是当面见到项目维护者的好地方
- 玩得开心，享受从会议议程中学习的过程

### Ben Somogyi

##### **Enterprise Challenges with MCP Adoption**（企业采用 MCP 的挑战）

演讲者：Christian Posta（Solo.io 全球现场 CTO）

**我为什么想看：** 这场演讲里，Christian 会讨论 Model Context Protocol（MCP），以及围绕「建立代表用户访问企业 API 的 MCP Server」的一些问题。了解其他公司如何应对这些问题——如何防止滥用、如何通过治理保护业务——对理解在自身用例中安全使用 AI 的最佳实践与策略会有帮助。

##### **Navigating the Gateway API Maze: 40+ Implementations, 55+ Features, and a Path to Portability**（穿越 Gateway API 迷宫：40 多个实现、55 多个特性，以及一条通往可移植的路）

演讲者：Cristine Kim（Isovalent at Cisco 软件工程师）与 Beka Modebadze（Google 软件工程师）

**我为什么想看：** 这场演讲里 Christine 和 Beka 打算「穿透混乱，给你穿越 Gateway API 版图所需的知识」。在一个动态变化的领域——比如 nginx ingress controller 最近已被退役——这场演讲有助于理解如何穿行 Gateway API 空间，并找出可移植、保持厂商无关的实现，从而在 k8s 网络方面构建更有韧性的平台。

### Kenta Tada

##### **10 Years of Cilium: Connecting, Securing, and Simplifying the Cloud Native Stack**（Cilium 十年：连接、保护并简化云原生栈）

演讲者：Bill Mulligan 与 Paul Arah（Isovalent at Cisco）；Marcelo Mello（Celonis）；Neha Aggarwal（Microsoft）

**我为什么想看：** Cilium 已经成为支撑现代容器网络与安全的关键软件。这场演讲中，他们会分享最新进展和来自用户的真实故事。这是了解它如何简化并保护你自己基础设施的好机会。

### Ricardo Rocha

##### **Gateway API: Bridging the Gap from Ingress to the Future**（Gateway API：从 Ingress 通往未来的桥梁）

演讲者：Nick Young 与 James Strong（Isovalent at Cisco）；Katarzyna Łach 与 Rostislav Bobrovsky（Google）；Norwin Schnyder（Airlock）

**我为什么想看：** 从 Ingress 和 Service 迁移到 Gateway API 并不轻松，但这是所有终端用户改进并简化端点暴露方式的机会。听专家讲能带来很多有用信息。

##### Virtual Power Plants (VPP): How They Work and What They Are（虚拟电厂：如何运作、是什么）

演讲者：LeRenzo Malcom 与 Mario Flores，Enpal

**我为什么想看：** 云原生的新用例往往能成为很好的演讲。把电厂和太阳能设备当作云原生资源来管理，覆盖了分布式与边缘用例，应该能给我们所有人带来有用的信息。

##### Instrumenting Kueue Scheduling for ML Training（为 ML 训练的 Kueue 调度做插桩）

演讲者：Amy Chen（CoreWeave）与 Gabriel Saba（Google）

**我为什么想看：** Kueue 是高级调度以及大规模分布式 ML 训练所需其他能力的重要工具。一位大型终端用户的经验反馈加上一位 Kueue 维护者，应该能构成一场很好的议程。

##### The Shell Awakens: Cloud Native Workflows for Particle Physicists（Shell 觉醒：面向粒子物理学家的云原生工作流）

演讲者：Raulian-Ionut Chiorescu 与 Hannes Hansen，CERN

**我为什么想看：** 这一场来自我们自己的团队。Raul 和 Hannes 会介绍我们的下一代科学计算平台，以及我们如何让新旧工作方式兼容、并跑在同一套资源与栈之上。

#### 获得最佳体验的建议

- KubeCon + CloudNativeCon 在一个非常大的场馆里有大量议程。不要给想听的议程排太满，把在房间之间走动的时间算进去，并留出议程结束后向演讲者提问的时间
- 花时间待在走廊里，主动接触别人，尽量多 networking。这些人会在你回到办公室之后、在调试或搭建新栈时帮到你。另外……也别忘了每晚都有不少 party
- 记下亮点，以及那些后续能帮你深入研究的人的名字。把它带回团队，专门安排时间做分享和讨论
- 玩得开心！现场展示了大量内容与知识，但最重要的是，这场活动展示并支持着让云原生持续强劲的社区！

---

## 总结

- **这篇的正确用法是当筛选器，不是当清单**：每位成员的「我为什么想看」比议程标题更有信息量，因为那句话说的是他们用这个技术解决什么问题——对照你自己的痛点匹配，比按主题扫标题有效。
- **三场 BoF 值得优先占位**：AI 基础设施、GPU/推理基础设施优化、AI 可观测性覆盖了同一个问题的三层——负载怎么跑、跑得有多快、跑得对不对。这三场是少数明确以「产出最佳实践与空白清单」为目标的场次。
- **终端用户身份是可以被兑现的资源**：Town Hall、poster session、招待会都只对终端用户有意义，且都是小规模、能直接对话维护者与同行的场合，性价比明显高于挤大场演讲。
- **推荐议程的共性指向「规模化之后的隐性成本」**：跨区流量、可观测性运维人力、Kubeflow 里看不见的那 95%、Agent 的隔离策略——都不是功能问题，而是规模把原本可忽略的损耗放大成了主要成本。
- **两位成员给出同一条建议**：别把日程排满。走廊与 party 的对话、以及把笔记带回团队专门分享，往往才是参会真正的产出。

一句话概括：值得带走的是**别人踩过的坑**，不是议程数量。

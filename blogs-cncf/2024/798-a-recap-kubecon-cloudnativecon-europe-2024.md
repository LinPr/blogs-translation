# 回顾：KubeCon + CloudNativeCon Europe 2024

> 原文标题：A recap: KubeCon + CloudNativeCon Europe 2024
> 原文链接：https://www.cncf.io/blog/2024/04/23/a-recap-kubecon-cloudnativecon-europe-2024/
> 发布日期：2024-04-23
> 原文作者：Ryan Gough、Majid Attar

---

## 核心要点

- Kubernetes 1.30 起彻底移除 in-tree cloud provider，这是「所有组件完全不再依赖云厂商」的收官一步；在 AWS、Azure、GCE、OpenStack、vSphere 上跑集群的用户里，1.30 版本实际受影响的只有 GCE（对应 KEP-2395）。
- 作者对 AI 场次的判断与「AI 讲太多了」的抱怨相反：真正值得关注的不是模型，而是**规模化运行**——GPU 的资源管理、共享、高级调度与加速器配置，是 Kubernetes 成为 AI/ML 主流平台前必须补齐的部分。
- 多云多集群已成默认：「你的节点跑在哪」的答案变成「混合的，哪便宜、离客户近就跑哪」，升级的语义也随之变化——集群升级失败就销毁重建，比原地修更划算。
- Platform Engineering 被作者判定为已跨过「潮流」阶段、成为独立学科，但明确不该盲目跟风：CERN 用 Keycloak 做全组织 SSO、Bloomberg、挪威公共部门都是先研究「客户到底要什么」再动手。
- 混沌工程的关键不是工具而是节奏：LEGO 的分享给出的可行路径是「方法正确 + 计划充分 → 从小处开始、持续进行、很快见效」。

## 导读

这是丹麦零售企业 JYSK 的技术团队（CNCF 终端用户成员）对巴黎 KubeCon EU 2024 的三天观察。和大多数逐场复述的会议总结不同，它按「我们认为重要的事」组织：in-tree cloud provider 的移除、AI 落地时的运维现实、Platform Engineering 是否已成学科、多集群混合部署下的升级语义、混沌工程的实践门槛，最后附了一份值得关注的 CNCF 项目清单（KCL、Vitess、ClusterInventory API、kcp、Mint Toolkit、Talos）。文中每个判断都附了对应演讲的 YouTube 链接，可以按图索骥。

---

今年我们（JYSK 技术团队）前往巴黎参加 KubeCon + CloudNativeCon Europe 2024。经过三天的演讲、社交和工作坊，我们整理出一份小小的观察清单，用来指引我们继续深入云原生领域。JYSK 是 [CNCF 终端用户](https://www.cncf.io/enduser/)成员，这意味着我们既能观察社区，也能参与塑造那些构成我们运维基础设施核心的云原生技术。我们团队尤其对 Kubernetes 生态的演进印象深刻——它体现出的成熟度，已经超出了单纯的容器编排。

> 有 184 个产品，而 **Kubernetes** 只是 CNCF 的一小部分。CNCF 已经培训了超过 30 万人的 Kubernetes 认证，同时正在考察投向「day 2」的培训投资，也就是不再聚焦 Kubernetes 本身，而是聚焦与 OpenTelemetry、安全等要素相关的周边工具。
>
> 现在聚光灯打在了参与培训的社区成员身上。社区贡献的内容是关键，应该被背书。
>
> —— [theCUBE 采访 **Christophe Sauthier 与 Chris Aniszczyk**](https://www.youtube.com/watch?v=c-Ys4qR41e4&list=PLenh213llmcZ0LfAsKPCeKOUKoHoAkuc8&index=30)

JYSK 与社区的互动不止于使用这些技术，还延伸到积极参与那些驱动创新的对话。这种协作精神正是 CNCF 理念的真正定义，它确保像我们这样的终端用户的需求与视角，能够帮助引导云原生项目未来的方向。展望未来，我们很期待把学到的一些前沿实践落地，并把自己的经验回馈给 CNCF 社区。

## **我们觉得有意思的话题**

- in-tree cloud provider 终于被移除了！
- AI 当然还在获得关注，但从运维角度看，挑战正在显现。
- 对「DevOps」和 Platform Engineering 思维的关注度下降了。显而易见，行业已经消化吸收了它。
- 多集群、混合拓扑。
- 把东西炸掉是好事——用混沌工程正确地炸更好（感谢 LEGO）。
- 令人印象深刻的社区，以及对包容性的重视。

### Kubernetes 终于移除了 in-tree cloud provider

经过多年开发和众多贡献者的协作，Kubernetes 项目终于移除了 in-tree cloud provider。这是 Kubernetes 的一个重大里程碑，因为所有组件现在都完全独立于云厂商了。

如果你在 AWS、Azure、GCE、OpenStack 或 vSphere 上运行 Kubernetes，可能会受到影响。**截至 Kubernetes 1.30 版本，实际受影响的只有 GCE 用户**。

- 演讲：[Kubernetes Is FINALLY Removing in-Tree Cloud Providers — Bridget Kromhout & Chris Privitere](https://www.youtube.com/watch?v=IIxQHQHOXs4)
- 链接：[KEP-2395: Removing In-Tree Cloud Provider Code](https://github.com/kubernetes/enhancements/blob/master/keps/sig-cloud-provider/2395-removing-in-tree-cloud-providers/README.md#summary)

> 💡 **译注**：为什么这件事值得单列一条？in-tree cloud provider 是早期把云厂商 API 直接编译进 `kube-apiserver`、`kube-controller-manager`、`kubelet` 的写法，代价是每支持一家云就要往 Kubernetes 主干里加代码，发布节奏被厂商绑死、代码无法独立演进。迁移到树外的 Cloud Controller Manager（CCM）与 CSI 之后，云厂商逻辑变成可独立发布的组件，Kubernetes 的一次发版不再需要等任何一家云。1.30 之所以只影响 GCE，是因为其余几家的树内实现早已在之前版本中移除完毕，GCE 是最后一块。

## **房间里的大象——规模化的 AI**

除非你过去一年住在石头底下，否则 ChatGPT 等方向的努力把 AI 推了起来，这并不意外。KubeCon 上有一组令人印象深刻的 AI 演讲；是不是太多了？在我看来不多——它恰恰说明 AI 正在为思考 IT 的方式开辟多少新路径。今年至少对我来说，有意思的是大量关注都落在**运行状态**上：AI 如何为需要它的负载做合理扩展。GPU 已在处理密集计算时变得不可或缺。然而，在 Kubernetes 环境里集成 GPU 加速会带来资源管理和复杂配置之类的障碍。

公司和社区正在为资源共享、高级调度、加速器配置等能力铺路。克服这些挑战之后，Kubernetes 将成为 AI/ML 负载的主流平台，**就像 Linux 在现代数据中心里的角色一样**。

- Keynote：[**Accelerating AI Workloads with GPUs in Kubernetes — Kevin Klues & Sanjay Chatterjee**](https://www.youtube.com/watch?v=gn5SZWyaZ34)
- 演讲：[**Distributed AI: Using NATS.Io to Seamlessly Connect AI Applications from Cloud to Edge**](https://www.youtube.com/watch?v=Q5a1v_ShPew&list=PLj6h78yzYM2N8nw1YcqqKveySH6_0VnI0&index=55)
- 演讲：[**Gen AI at the Edge: How Cloud Native Technologies Enable the Next Wave of Intelligent Applications**](https://www.youtube.com/watch?v=u8pCyZFDX_g&list=PLj6h78yzYM2N8nw1YcqqKveySH6_0VnI0&index=90)

## **从 DevOps 到 Platform Engineering：一次关键的转型？**

近来，围绕从 DevOps 向 Platform Engineering 转型的讨论热度毋庸置疑。在这场讨论的海量（读作：混乱）文章和观点中，有一点是*响亮地*清晰的：Platform Engineering 远不是昙花一现的潮流，也不是个冷门话题。它已经成为当今不断增长、日益复杂的 IT 格局中，实现规模化、管理与促进创新的新标准。当我们深入到 FinOps、可持续计算、just-in-time 部署这些领域时，重新思考系统管理方式的重要性就变得极其突出。

> > 现在比以往任何时候都更**关键的是，把 Platform Engineering 作为释放现代技术与方法论全部潜力的手段**。

会议期间，我特别被 CERN 的场次吸引，他们讲的是如何用 Keycloak 在各平台间实现单点登录（SSO）。他们选择 Keycloak 的理由很清晰，但最突出的是他们的实施方式：他们成功地做出了一套不仅服务整个组织、还已经成为其研究工作有机组成部分的方案。这映射出 Bloomberg 等领先机构以及挪威公共部门多支团队的更广泛趋势：这些团队正在通过做有意义的研究来精确找出他们的「客户」到底需要什么，以此体现 Platform Engineering 的精髓。在当今竞争格局下，这种做法对于建立相关性和获得认可至关重要。

越来越清楚的是，Platform Engineering 正在演化为一个独立的学科，而它不应在不加考量的情况下就被采用。

> 这波变革的力量很强，但驾驭它需要清晰的愿景和周密的策略，而不是盲目跟随潮流。

- 演讲：[State of Platform Maturity in the Norwegian Public Sector — Hans Kristian Flaatten](https://www.youtube.com/watch?v=3WFZhETlS9s&list=PLj6h78yzYM2N8nw1YcqqKveySH6_0VnI0&index=18)
- Keynote：[Platform Building Blocks: How to Build ML Infrastructure with CNCF Projects](https://www.youtube.com/watch?v=rHJxdheLNwY&list=PLj6h78yzYM2N8nw1YcqqKveySH6_0VnI0&index=7)
- 演讲：[The Hard Life of Securing a Particle Accelerator — Antonio Nappi & Sebastian Lopienski, CERN](https://www.youtube.com/watch?v=rqDrrTKzNd8&list=PLj6h78yzYM2N8nw1YcqqKveySH6_0VnI0&index=183)

## **拥抱多集群、混合环境**

那种「我们只有几个心爱的集群，小心翼翼地打理它们、几乎当成宠物」的日子已经过去了。今天的现实截然不同：我们在各种环境里运行着多样化的集群——可能在多个超大规模云上，可能在大小数据中心的私有云里，也可能在紧凑的边缘站点。因此今天面对「你们的 Kubernetes 节点跑在哪？」这个问题，答案正变成一个直截了当的「嗯，我们是混合的」——哪便宜、哪离客户近，就跑在哪。

这一转变意味着集群不再需要过去那种被宠溺的、个性化的照料。重点变成了如何穿越多集群环境这片复杂、有时令人困惑的地形。不过已经有一些倡议在为这份混乱带来秩序，比如 ClusterInventoryAPI（我听说这名字可能还有争议），目标是建立通用标准。

**ClusterAPI** 这类技术正在成为无摩擦地扩容和管理运维的标配。还有像 Sidero Labs 的 **Talos** 这样能拉起生产就绪的小型集群的奇妙存在。这证明了 Kubernetes 的韧性和它对快速部署的最低要求。还记得我们过去花几个小时搭一个集群、然后为每次升级欢庆的日子吗？虽然怀旧有趣，但那些日子已经过去了。

> 现在，如果升级卡住了，处理方式残酷而高效：干掉这个集群，重新起一个。

这种演进引出一个问题：**「升级」这个概念本身是不是正在过时？我们是不是应该直接多铺一套多集群环境，然后迁移负载？** 这个问题的答案确实取决于你的环境类型，但无论如何，在当今这个时代，它都显然是个可行的选项。

- 演讲：[**Bloomberg's Journey to a Multi-Cluster Workflow Orchestration Platform — Yao Lin & Reinhard Tartler**](https://www.youtube.com/watch?v=ntSGFk0290w&list=PLj6h78yzYM2N8nw1YcqqKveySH6_0VnI0&index=21)
- 演讲：[**Simplifying Multi-Cluster and Multi-Cloud Deployments with Cilium – Liz Rice, Isovalent**](https://www.youtube.com/watch?v=qbB3TEiOb24&list=PLj6h78yzYM2N8nw1YcqqKveySH6_0VnI0&index=94)
- 演讲：[**Introducing ClusterInventory and ClusterFeature API — Eduardo Arango Gutierrez & Ryan Zhang**](https://www.youtube.com/watch?v=Xt1cuHKjKg8&list=PLj6h78yzYM2N8nw1YcqqKveySH6_0VnI0&index=108)

## **混沌工程**

这是我和它之间长期的又爱又恨的关系。想做这件事的念头很好，但真去做——会让人发怵。我是个运维出身的人，我喜欢能让「客户」满意、不出现中断。

> LEGO 的几位同学就此做了一场非常有感染力的分享，我很高兴听到：**在方法正确、计划充分的前提下，这件事可以是一个持续的过程。从小处开始，很快就能收获收益。** 整个会议期间，我在演讲和闲聊中越来越多地听到这种说法。即便它算不上热点话题，也绝对是我觉得自己需要去研究的东西。

- 演讲：[**Keeping the Bricks Flowing: The LEGO Group's Approach to Platform Engineering for Manufacturing**](https://www.youtube.com/watch?v=SmeekXGYuFU&list=PLj6h78yzYM2N8nw1YcqqKveySH6_0VnI0&index=109)

## **社区与包容性**

从适合儿童参与的场次，到为听障人士准备的 breakout。看到为促成这些投入了多少工作和努力，我印象非常深刻。这些理念在这里显得非常自然——是会议不可分割的一部分。我甚至尝试参与了手语学习！

有一些机制帮助新人提交代码、参与 no-code 贡献，并学会如何融入。我自己在 KubeCon 前几个月向一个 Kubernetes SIG 项目提交了第一个 commit，当时维护者在引导我处理那些棘手部分（确保代码符合项目规范、文档写得正确）时的耐心让我印象深刻。在开发方面我不是「硬核选手」，我用它来做自动化、工具之类的事——但这仍然让人感到被赋能。虽然我喜欢开发，我还是会坚持我的本职工作，运维才是未来！这话是我第一个说的。😉

今年的 KubeCon 上，无论我转向哪里，都是笑脸。和同事分开行动让我们能各自探索更多 track，并约定之后再汇合。与新认识的、志趣相投的人交流与建立联系令人兴奋。不过这次最让我印象深刻的，是北欧社区的显著存在感。那感觉像一场重逢：我认出了很多熟悉的面孔，彼此热情的问候印证了 Cloud Native Nordic 社区的成长。

> **这段经历是一次发自内心的提醒：我们的社区已经变得如此紧密、如此有活力！**

最后，很多和我聊过的人——无论是在等演讲时坐着，还是在咖啡桌旁排队——都是第一次参会。他们中很多人对 Kubernetes 或云原生领域了解不多，但非常有兴趣听其他公司的经验，我甚至从和这些人的交谈中学到了东西。每个角落都能学到东西。

- Keynote：[**Keynote Panel Discussion: Unity in Diversity**](https://www.youtube.com/watch?v=vwZANXuYdRI)

## **其他我们觉得有意思的演讲**

### **From CNI Zero to CNI Hero：动手教程**

Doug 和 Tomo 的「K8s CNI from Zero to Hero」是一场走进容器网络接口（CNI）世界的旅程。从零开始，我们全面了解了 CNI 的世界。

演讲结束后，我们不仅对 CNI 的内部工作机制有了更深理解，也具备了排查问题和为集群引入新功能的能力。对这场演讲感兴趣的人，配套的 Git 仓库和演示视频提供了补课、深入了解 Kubernetes CNI 世界的机会。

- 视频与 Git：<https://github.com/dougbtv/cni-hero-hands-on>
- **演讲**：[Tutorial: From CNI Zero to CNI Hero: A Kubernetes Networking Tutorial Using CNI](https://www.youtube.com/watch?v=YumoKGhuZ2o)

### **你的镜像真的是 distroless 吗？—— Laurent Goderre, Docker**

Laurent Goderre 的演讲「Is Your Image Really Distroless?」深入探讨了用多阶段构建（multi-stage builds）打造极简 Docker 镜像的细节，以及 distroless 容器的概念。演讲强调了 Docker 多阶段构建的重要性，重点是把构建期依赖与运行期依赖分离。

很多应用需要额外的工具（比如 shell）来有效配置运行环境。Goderre 提出用 **init container** 来解决这个矛盾：把配置运行环境所需的逻辑与环境本身分离，开发者就能做出不含 shell 或脚本能力的镜像，从而提升容器安全性。

- **演讲**：[Is Your Image Really Distroless? — Laurent Goderre, Docker](https://www.youtube.com/watch?v=1iJTyf4O8T8)
- **Git**：<https://github.com/LaurentGoderre/kubecon-cloudnative-eu-2024-distroless>

### **为什么 Kubernetes 不适合做平台，以及如何改进它**

当前的趋势是：生态在 Kubernetes 之上构建平台，从一个「hub cluster」出发，集成 GitOps、应用描述、基础设施管理等各种工具。然而随着平台演进，它们很快会撞上 Kubernetes 作为框架的固有约束。

这场演讲提出了三个关键维度来为平台工程增强 Kubernetes：工作区层级（workspace hierarchy）、跨工作区的 API 导出（cross-workspace API exports），以及集群挂载（cluster mounting）。

KCP 被描述为一个「类 Kubernetes 的控制平面」，作为满足这些维度的解决方案被引入。它支持管理多个相互独立、彼此隔离的「集群」（称为 workspace），让 API 服务提供方可以提供集中管理的 API，同时确保各自 workspace 内的用户能方便地消费。这一路线被定位为 SaaS 服务提供商和企业 IT 部门的构建块——他们需要向相互隔离的租户提供 Kubernetes 原生 API。

- 视频：<https://www.youtube.com/watch?v=7op_r9R0fCo>
- 项目：<https://github.com/kcp-dev/kcp>

## 值得关注的项目

### KCL：基于约束的记录与函数式语言

在「按终端用户提交数排名的十大 CNCF 项目」中，KCL 位列第二，说明它是云原生计算基金会（CNCF）生态中基于用户贡献最活跃的项目之一。

KCL 是一门开源的、基于约束的记录与函数式语言，用于增强复杂配置的编写，包括云原生场景下的配置。凭借其先进的编程语言技术与实践，KCL 致力于为配置带来更好的模块化、可扩展性与稳定性。它让逻辑编写更简单，并提供易用的自动化 API 以及和自研系统的集成能力。

- 项目：<https://github.com/kcl-lang/kcl>

### **Vitess**

Vitess 是一个数据库集群系统，通过通用分片（generalized sharding）实现 MySQL 的水平扩展。

通过封装分片路由逻辑，Vitess 让应用代码和数据库查询都不必关心数据分布在多个分片上的细节。使用 Vitess，你甚至可以随着需求增长拆分和合并分片，原子切换步骤只需几秒钟。

自 2011 年以来，Vitess 一直是**YouTube** 数据库基础设施的核心组件，并已成长为覆盖数万个 MySQL 节点的规模。Vitess [诞生于 YouTube](https://vitess.io/docs/overview/history/)，于 [2018 年 2 月](https://www.cncf.io/blog/2018/02/05/cncf-host-vitess/)加入 CNCF。

Vitess 的特性包括**在线 schema 变更（online schema changes）**——MySQL 最古老的问题之一，即 schema 变更时的阻塞，已被 Vitess 解决，[见文档](https://vitess.io/docs/archive/13.0/user-guides/schema-changes/)；其他值得注意的特性还有可扩展性、性能、连接池、可管理性等！

- **项目**：[vitess.io](https://vitess.io/)
- **演讲**：[Vitess: Introduction, New Features and the Vinted User Story](https://www.youtube.com/watch?v=uRB-Qni_bCM&list=PLj6h78yzYM2N8nw1YcqqKveySH6_0VnI0&index=40)

### ClusterInventory API

ClusterInventory API 为任何多集群应用（框架、工具集）提供了一种可靠、一致、自动化的方式来发现可用集群并据此采取行动，其工作方式类似微服务架构中的服务发现。通过这份清单，应用可以查询可访问的集群列表，或监听源源不断的集群生命周期事件流，并及时作出反应，例如自动扩缩容、升级、故障、连接性问题。

- **项目**：<https://github.com/kubernetes-sigs/cluster-inventory-api>

### KCP

kcp 可以作为 SaaS 服务提供商的构建块——他们需要一个大规模多租户平台，用 Kubernetes 原生 API 向大量完全隔离的租户提供服务。其目标同样适用于云厂商，以及在公司内部提供 API 的企业 IT 部门。

- **项目**：<https://github.com/kcp-dev/kcp>

### Mint Toolkit

Mint Toolkit，前身是 DockerSlim。**Mint** 让开发者能用 `xray`、`lint`、`build`、`debug`、`run`、`images`、`merge`、`registry`、`vulnerability`（以及其他）命令来检查、优化和调试容器。**它简化并改善了构建、定制和使用容器的开发者体验**。**它让你的容器更好、更小、更安全**，同时在操作原始容器与精简容器时提供更高级的可观测性和更好的可用性。

- **项目**：<https://github.com/mintoolkit/mint>

### Talos

**Talos** 是一个用于运行 Kubernetes 的现代操作系统：安全、不可变、极简。Talos 完全开源、生产可用，由 [Sidero Labs](https://www.siderolabs.com/) 的人支持。所有系统管理都通过 API 完成——**没有 shell，也没有交互式控制台**。收益包括：

- **安全性（Security）**：Talos 缩小你的攻击面——它极简、加固、不可变。所有 API 访问都用双向 TLS（mTLS）认证保护。
- **可预测性（Predictability）**：Talos 消除配置漂移、通过采用不可变基础设施理念减少未知因素，并提供原子更新。
- **可演进性（Evolvability）**：Talos 简化你的架构、提升敏捷性，并始终交付当前稳定的 Kubernetes 与 Linux 版本。

**项目**：<https://github.com/siderolabs/talos>

## 全部 KubeCon + CloudNativeCon 2024 演讲

CNCF 把几乎所有内容都很快放上了 YouTube，并提供了一个整理好的播放列表。

## 最后的话

以上绝不是 KubeCon + CloudNativeCon 2024 的完整盘点，只是我们的视角——活动上还有数百场演讲、工作坊和场次。如果你有兴趣，我强烈建议你去参加。保持开放心态，并且做好计划。我还发现，随机挑一些演讲听——也许那些和你当前兴趣或职位并非 100% 相关的——会让人耳目一新，想法可能来自任何角落！

下一场 KubeCon 见；如果你等不到那时候——今年还有**丹麦的 Kubernetes Community Days**！请保持关注，或访问 <https://kcddenmark.dk/> ！！！

## 总结

- **一次 KubeCon 的信息密度取决于你怎么读它**：JYSK 的写法是「每个主题给一个判断 + 一条可点开的演讲链接」，比逐场复述更适合会后复盘，也更容易转成团队内部的技术决策输入。
- **in-tree cloud provider 的移除是「解耦」而非「功能」**：它换来的不是新能力，而是 Kubernetes 发版不再被任何一家云的代码拖住；1.30 只影响 GCE，正说明其他云早已完成外移。
- **AI 话题的落点回到了运维**：GPU 的资源管理、共享、调度、加速器配置这些「不好看」的部分，才是 AI 负载能不能跑在 Kubernetes 上的决定因素。
- **升级语义在变**：不可变 OS（Talos）+ 声明式集群管理（ClusterAPI）让「重建」比「原地升级」更便宜，「升级」这个动作本身正在被「替换」取代。
- **平台工程的门槛是「先研究客户要什么」**：CERN、Bloomberg、挪威公共部门的共同点不是用了哪些工具，而是在动手前做了需求研究——这也是作者提醒「不要盲从趋势」的实际含义。
- 一句话：这届 KubeCon 的底色不是新技术，而是「云原生已经进入 day 2」——话题从怎么搭，转向怎么长期运营。

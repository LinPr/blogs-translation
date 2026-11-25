# KubeCon + CloudNativeCon 北美 2024 第 0 天：同址活动

> 原文标题：KubeCon + CloudNativeCon North America 2024 Day 0: Co-located events
> 原文链接：https://www.cncf.io/blog/2024/11/12/kubecon-cloudnativecon-north-america-2024-day-0-co-located-events/
> 发布日期：2024-11-12

---

## 核心要点

- KubeCon + CloudNativeCon 北美 2024 在主议程前一天于盐湖城 Salt Palace 会展中心举办 **16 场同址活动（co-located events）**。
- Platform Engineering Day 的核心观点：模板要同时考虑可维护性、可用性与可扩展性，分别对应过去、现在与未来。
- Cloud Native + Kubernetes AI Day 上，Cohere 讲述在**不到六个月**内把 ML 基础设施从单云迁到多云多集群，靠 **Kueue** 缓解 GPU 容量与故障率问题。
- Cloud Native Startup Fest 上 Kelsey Hightower 的建议：产品是否能用，要让客户在零提示下自己跑一遍；「客户」一词只留给付过钱的人。
- Istio Day 上 Confluent 的案例：为满足 FedRAMP 合规与零信任要求引入服务网格，覆盖数十个 Kubernetes 集群、数百个服务、近 5000 条连接，测算年节省超 **350 万美元**。

## 导读

这是 CNCF 官方对 KubeCon NA 2024「第 0 天」的现场速记，覆盖 Platform Engineering Day、Cloud Native + Kubernetes AI Day、Cloud Native Startup Fest 与 Istio Day 四场同址活动的要点。它的价值不在于技术深度，而在于提供了一个横截面：2024 年底云原生社区最关心的议题集中在哪里——内部开发者平台（IDP）怎么真正被用起来、AI 负载怎么塞进 Kubernetes、创业公司如何度过资本寒冬、以及服务网格的 ROI 怎么算。每段都带具体的讲者、公司数字或可点击的延伸资料。

---

成千上万的 [KubeCon + CloudNativeCon 北美](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)参会者冒着冷雨——甚至雪——来到盐湖城 Salt Palace 会展中心，参加 16 场同址活动。这些一向受欢迎的同址活动，演讲覆盖从入门到专家各个层级，技术面横跨 AI、可观测性、eBPF、WebAssembly 与 Istio 等广泛领域，现场挤满了热情的参与者。

下面是这一天的大致情况。想实时跟进 KubeCon + CloudNativeCon 北美 2024？我们在 [Instagram](https://www.instagram.com/cloudnativecomputingfoundation/)、[Linkedin](https://www.linkedin.com/company/cloud-native-computing-foundation)、[X（KubeCon 账号）](https://x.com/KubeCon_) 与 [X（CNCF 账号）](https://x.com/CloudNativeFdn)上。

### **Platform Engineering Day**

内部开发者平台（internal developer platform，IDP）的出现有望革新开发流程的每一步，围绕 IDP 的热度正是今年 Platform Engineering Day 同址演讲的焦点。在 *Portals and platforms, two Ps in a pod? How great interfaces make for good operability* 这场演讲中，Syntasso 首席工程师 Abby Bangser 与 Rootly 可靠性布道师 Jorge Lainfiesta 讨论了创建「能成长、能扩展、能适应未来需求」的开发模板所面临的普遍挑战。他们也谈到同样棘手的一道坎：模板做出来之后，怎么让开发者真的去用它。

为保证长期成功，构建模板时要把「可运维性」（operability）放在心上，同时别把其他「-ility」丢掉，包括可维护性（maintainability）、可用性（usability）与可扩展性（extensibility）。可维护性来自回望过去，可用性解决的是当下能否被采纳，而可扩展性确保开发者未来能构建出今天还想象不到的东西。

想知道你的团队该向平台与工具链提出什么要求？拿 [CNCF 平台工程成熟度模型](https://tag-app-delivery.cncf.io/whitepapers/platform-eng-maturity-model/)来对照一下。

> 💡 **译注**：把「-ility」拆成过去 / 现在 / 未来三段是有实际用处的：可维护性对应技术债清理，容易在预算紧张时被砍；可用性对应开发者是否愿意自助使用，衡量方式是采纳率而不是满意度问卷；可扩展性对应模板留了多少扩展点。IDP 项目最常见的失败正是前两者只做了一半——模板上线了，但没人愿意用，于是「平台」退化成一个需要排期的工单窗口。

### **Cloud Native + Kubernetes AI Day**

人工智能可能会挑战我们对云原生的一切既有认知，Cohere 基础设施与安全总监 Autumn Moulder 在她的演讲 *From Supercomputing to serving: a case study delivering Cloud Native Foundation models* 中正面应对了这个话题。

Moulder 讲了公司的故事：在不到六个月里，把一套 ML 基础设施从单云迁到多云、多集群，并以此作为「如何把云原生的经验用到 AI 世界」的实例教学。

她解释说，五个挑战让公司变得更强。Cohere 必须克服 GPU 容量约束、GPU 高故障率、软硬件紧耦合的现实、复杂的多团队部署，以及配额分配与利用率的管理。她的团队必须创造性地解决问题，其中 [Kueue](https://kubernetes.io/blog/2022/10/04/introducing-kueue/) 的使用尤其成功。

### **Cloud Native Startup Fest**

为开启这个面向创业者的下午场，已退休的杰出工程师 Kelsey Hightower 与 Vertex Ventures 投资人 Megan Reynolds 主持了一场炉边谈话 *Startup resilience in a post-ZIRP (zero interest rate policy world)*。为了把气氛带起来，Hightower 建议创始人先问几个尖锐问题，从最基础的那个开始：

产品能用吗？要回答这个问题，让一个客户在完全没有提示的情况下自己试一遍；如果对方根本跑不起来，那产品显然不可用。另外，Hightower 说要小心「客户」这个词，它应当只留给那些为产品付过钱的人。他还说，他非常支持早期公司去潜在客户那里实地走访，真正泡进对方的业务里。问那些潜在客户你该做什么、他们愿意为此付多少钱。当然，也要看向开源——它作为新业务的起点有着被反复验证的成绩。

### **Istio Day**

对于那些想知道「终于拥抱服务网格会是什么样」的人，Confluent 在 *Confluent's service mesh journey – building security and reliability one sidecar at a time* 中分享了他们的经验，讲者是 Solo.io 的 Adam Sayah 与 Confluent 的 Cody Ray。

Ray 解释说，推动 Confluent 决定转向服务网格的是多个因素叠加：首先是 FedRAMP 合规，其次是内部对零信任（zero trust）的推动。公司要处理的东西很多，包括数十个 Kubernetes 集群、数百个服务，以及近 5000 条需要持续安全监控的连接。

在如此大的规模下——同时还要提升生产力与安全性——Ray 觉得提出服务网格的时机到了，他的 ROI 测算显示每年预计可节省 350 万美元以上，更不用说集中式可观测性、更好的合规性与更快的交付。

### **观看 KubeCon + CloudNativeCon 北美 2024 第 0 天的精彩集锦！**

[先睹为快](https://youtube.com/watch?v=bHEBxXf7t6U)，看看今天都有哪些乐趣、社交与学习！

另外可以读一读 [KubeCon + CloudNativeCon 北美 2024 第 1 天](https://www.cncf.io/blog/2024/11/13/kubecon-cloudnativecon-north-america-2024-day-one-keynotes-sessions-announcements-and-more/)的报道。

---

## 总结

- **这是一篇现场速记，不是技术长文**：它的作用是给出议题分布的快照，四场活动的共同关键词是「落地」——IDP 要真被用起来、AI 要真跑在 K8s 上、网格要能算清 ROI。
- **平台工程的老问题换了说法**：模板的可维护性 / 可用性 / 可扩展性，可以理解为回望过去、服务当下、留出未来；「做出来但没人用」仍是 IDP 的头号失败模式。
- **AI 负载的瓶颈在基础设施而非框架**：Cohere 的五个挑战里，GPU 容量与故障率、软硬件耦合、多团队配额分配，都是调度与容量问题，这也解释了 Kueue 为什么在案例中被点名。
- **服务网格的引入动因往往是合规**：Confluent 的起点是 FedRAMP 与零信任，而不是「想要更细的流量控制」；350 万美元/年的测算把安全投入换算成了可汇报的数字。
- **引申阅读**：Platform Engineering Day 的对照材料是 CNCF 平台工程成熟度模型；Kueue 的相关背景可读 Kubernetes 官方博客的入门文章。

# KubeCon + CloudNativeCon Europe 2024 第二天：云原生如何驱动 AI 浪潮（以及其它新闻）

> 原文标题：KubeCon + CloudNativeCon Europe 2024 day two: how cloud native is powering the AI movement (and other news)
> 原文链接：https://www.cncf.io/blog/2024/03/20/kubecon-cloudnativecon-europe-2024-day-two-how-cloud-native-is-powering-the-ai-movement-and-other-news/
> 发布日期：2024-03-20

---

## 核心要点

- 本届 KubeCon + CloudNativeCon Europe 是**史上规模最大的一届**，参会者超过 **12,000 人**；同一年 Kubernetes 迎来**十周年**。
- 主旨演讲的核心判断：AI 原型「很容易」，**上生产很难**，缺的是标准化；CNCF 的定位是在这条路上提供护栏（guardrails）。
- NVIDIA 的两场演讲把重点放在 **GPU 共享**与 **[Dynamic Resource Allocation（DRA）](https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/)** 上，把它作为把 Kubernetes 的 GPU 支持推进到下一阶段的手段。
- NVIDIA 点出的三大规模化挑战是：**拓扑感知放置、容错、多维优化**。
- 一场专题讨论给出了一个反直觉结论：**只有 GPU 的路线未必可持续**，需要给 GPU 集群配上 CPU 来加速数据加载与预处理。
- Bloomberg 用云原生生态搭 ML 平台，落点有四件事：抽取（extraction）、富化（enrichment）、搜索（search）、摘要（summarization）；同场还宣布 Akamai 升级为 **Gold Member**、**454 家**新成员加入。

## 导读

这是大会第二天的现场速记，主线非常明确：AI 已经成了所有分会场共同的话题背景，而云原生被摆到「承载 AI 的基础设施」这个位置上。演讲者反复区分的一件事是「原型」与「生产」——能跑起来的 demo 到处都是，能在标准化、可运维、可持续的前提下跑起来的东西很少。文章还记录了 GPU 落地时的具体工程困难（共享、拓扑、容错），以及 Bloomberg 这类重度数据用户的实际做法。读这篇的价值不在于获取结论，而在于看清 2024 年这个时间点上，社区认为「缺什么」。

---

KubeCon + CloudNativeCon Europe 2024 的开局既兴奋又忙碌。以下是当天一些关键时刻的回顾（剧透一下：AI 是**大量**对话的主题）。

### **开幕主旨演讲**

Cloud Native Computing Foundation 执行董事 Priyanka Sharma [为活动开场](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/)，并宣布这是史上规模最大的一届 KubeCon，参会者超过 12,000 人。对云原生来说这也是个大年——Kubernetes 十岁了！截至 2024 年，世界上一些最大的品牌都依赖 Kubernetes 与云原生。Sharma 把当下形容为对 AI 及其未来「非理性繁荣」的时期，并提醒听众：6 年前在 KubeCon 上，OpenAI 曾说 AI 的未来将由云原生驱动。他们是对的！

在这个 AI 时代，云原生正在构建技术的未来。观众中许多人举手确认自己正在构建具备 AI 能力的功能。但原型「很容易」，生产要难得多，在没有标准化的前提下尤其如此。Sharma 强调了 AI 标准的必要性，以及云原生如何在这段旅程中提供帮助、提供让平台工程师成功所需的护栏。

Sharma 现场演示了加载一个 Kubernetes 集群、给观众拍一张照片，并立刻得到 AI 生成的照片描述，以此说明从原型到规模化生产的过程。此外，一份新的[云原生 AI 白皮书](https://www.cncf.io/reports/cloud-native-artificial-intelligence-whitepaper/)刚刚发布，这进一步证明云原生社区正在努力解决 AI 的基础设施问题。

Sharma 邀请 Google DeepMind 生成式与模型方向首席产品经理 Paige Bailey、Mistral AI 联合创始人 Timothée Lacroix，以及 Ollama 创始人 Jeffrey Morgan 上台，讨论他们在开源 AI 未来方面的经验与期望、为什么开源对 AI 模型重要，以及开源将如何让 AI 更安全。

> 💡 **译注**：「原型容易、生产难」这句话在这类大会上反复出现，背后是一个具体的工程落差：原型阶段只需要一个能跑通的推理脚本，生产阶段则要同时解决 GPU 调度与共享、模型与权重的分发、弹性与冷启动、多租户隔离、成本归因这几件事——而它们大多不是模型问题，而是基础设施问题。这也解释了为什么一场 AI 主题的大会由云原生基金会来开。

### **主旨演讲：在 Kubernetes 中用 GPU 加速 AI 负载**

来自 NVIDIA 的 Kevin Klues 与 Sanjay Chatterjee 分享了[用 GPU 加速 AI 负载的过程](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/)。Klues 强调了 AI 与云原生的重要性，呼应了 Sharma 的「非理性繁荣」说法，并提出 AI 将驱动下一次工业革命，而 Kubernetes 是那个平台。他讲述了自己今天为 Kubernetes 启用 GPU 支持的经历，包括在多个负载之间共享 GPU 的技术，以及他如何用 [Dynamic Resource Allocation（DRA）](https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/)——一个用于在 Pod 之间以及 Pod 内多个容器之间请求与共享资源的 API——把 Kubernetes 的支持推进到下一阶段。

Chatterjee 上台后表达了对全世界正在爱上生成式 AI 的兴奋，并分享了 NVIDIA Picasso（一个用于构建与部署视觉设计生成式 AI 模型的 AI foundry）如何解决 Kubernetes 规模化过程中的一些挑战。他具体讨论了排名前三的挑战：拓扑感知放置、容错，以及多维优化。Chatterjee 以一句行动号召收尾：现在正是用 GenAI、GPU 与 Kubernetes 解决难题的好时机，这是 Kubernetes 的「Linux 时刻」，让我们把它做出来。

### **主旨演讲圆桌：为 AI 优化性能与可持续性**

这场圆桌讨论了如何在 Kubernetes 上提升 AI 负载的效率与可持续性以带来更好的业务价值，以及如何为最优性能简化 Kubernetes、创新的数据管理方式、经济性考量等等。

总体上，Kubernetes 很适合 LLM。但**只靠 GPU 的路线未必可持续**。还有工作要做，因为 Kubernetes 正在成为 AI 平台的标准，而加速负载必须在 Kubernetes 上跑得更好。最后，资源分配决策必须与使用模式相匹配。

通过把 CPU 挂到 GPU 集群上来加速数据加载与预处理，并为合适的 AI 模型选择合适的专用算力，研究科学家就能更快地迭代。最后，所有人都必须作为社区一起努力，让加速负载跑得更好。

### **主旨演讲：平台积木——如何用 CNCF 项目构建 ML 基础设施**

[Bloomberg 团队负责人 Yuzhui Liu 与软件工程师 Leon Zhou](https://kccnceu2024.sched.com/event/1YhIv/keynote-platform-building-blocks-how-to-build-ml-infrastructure-with-cncf-projects-yuzhui-liu-team-lead-leon-zhou-software-engineer-bloomberg) 以 Bloomberg 为案例，描述了一套用云原生生态构建高效、可扩展平台的蓝图。Bloomberg 实时处理海量数据，他们一直在把 AI 用于：

- 抽取（Extraction）：从非结构化金融文档中识别、关联并归一化信息
- 富化（Enrichment）：增强相关信息，使数据更易被发现、流动性更好
- 搜索（Search）：帮你发现自己以及与业务相关的内容
- 摘要（Summarization）：用简洁的摘要简化你消费新闻与研究的方式

他们还举例说明了如何用 AI 增强 Bloomberg 终端的功能，包括 Key News Themes、Company Analysis 与 AI-Powered Earnings Summaries。

### **Kubernetes 模式演进**

来自 Diagrid 的 Bilgin Ibryam 与来自 Red Hat 的 Roland Huß 共同主持了一场题为[「Kubernetes 模式演进的十年」](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/)的演讲。这个话题的热度惊人，房间坐满之后还有大约 75 人排队，满怀希望地等着看能不能进场。两位讲者是《Kubernetes Patterns – Reusable Elements for Designing Cloud Native Applications》的作者，他们讲解了其中一些模式；好消息是，得益于 Red Hat 的赞助，你可以[免费下载并阅读整本书](http://k8spatterns.com)。

### **AI Hub 回来了！**

极受欢迎的 AI Hub 以一场主旨演讲开场——来自 Fidelity 的平台即服务副总裁 Rajarajan Pudupatti 带来[「AI 创新的工程基础」](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/)。尽管 Pudupatti 提醒说 Fidelity 为利用 AI 所做的准备仍处在「尚未发布」的阶段，他还是为那些试图构建内部开发者平台、以便最大化利用人工智能的人提供了切实建议。他强调要构建一个尽可能抽象的自助式 IDP，从而让开发者能专注于自己的核心职责。Fidelity 以 Kubernetes 为平台，正朝着利用检索增强生成（RAG）改善文档使用体验的方向努力。他承认这一过程进入生产后会变得非常复杂，并讨论了绕过这些复杂性的技术，包括查询改写、重排序与分块。

### **其它公告**

- Akamai 成为 [CNCF Gold Member](https://www.cncf.io/announcements/2024/03/20/cloud-native-computing-foundation-member-akamai-upgrades-its-membership-to-gold/)
- [454 家新成员](https://www.cncf.io/announcements/2024/03/20/45-new-members-join-the-cloud-native-computing-foundation/)加入 Cloud Native Computing Foundation

---

## 总结

- **规模本身就是信号**：12,000+ 人参会、Kubernetes 十周年，说明云原生已经从「新事物」变成默认基础设施，而 AI 正好落在它上面。
- **「原型易、生产难」是当天的主论点**：缺口不在模型，而在标准化、护栏、调度与运维——这正是基金会可以发挥作用的地方。
- **GPU 落地的三块硬骨头**：拓扑感知放置决定性能上限，容错决定能不能长期跑，多维优化决定成本；DRA 被摆为解决前两者的关键 API。
- **纯 GPU 路线被明确质疑**：把 CPU 加进 GPU 集群以加速数据加载与预处理，是这场圆桌上最实用的一条工程建议。
- **Bloomberg 的四段式是可直接对照的模板**：抽取 → 富化 → 搜索 → 摘要，本质是把非结构化文档变成可检索、可消费的数据产品。
- **一句话**：这一天记录的不是某个项目的发布，而是整个生态对「AI 时代云原生该补什么」的集体自陈。

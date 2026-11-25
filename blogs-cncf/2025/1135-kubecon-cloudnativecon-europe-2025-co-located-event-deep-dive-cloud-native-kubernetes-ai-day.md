# KubeCon + CloudNativeCon Europe 2025 同期活动深度解读：Cloud Native + Kubernetes AI Day

> 原文标题：KubeCon + CloudNativeCon Europe 2025 co-located event deep dive: Cloud Native + Kubernetes AI Day
> 原文链接：https://www.cncf.io/blog/2025/03/04/kubecon-cloudnativecon-europe-2025-co-located-event-deep-dive-cloud-native-kubernetes-ai-day/
> 发布日期：2025-03-04

---

## 核心要点

- Cloud Native & Kubernetes AI Day 于 **2025 年 4 月 1 日**在伦敦举办，是 KubeCon + CloudNativeCon Europe 2025 的同期活动，主席为 Rajas Kakodkar、Ricardo Rocha、Thiago Gil、Yuan Tang。
- 这场会是 **Batch / HPC Day 与 Cloud Native AI Day 的合并**：自 2022 年起这两类活动一直分开办，但需求、项目与终端用户高度重叠，2025 年起合为一场。
- 议程规模是**一天 10 个完整 session + 4 个 lightning talk**，并留出提问与休息区讨论时间。
- 目标受众是**经验丰富的实践者**，也包括刚进入批处理计算与 MLOps 领域的人：核心关切是低成本、高效率地扩缩训练与推理负载，以及用好稀缺的加速器。
- 今年的差异化在**策展**：由专门的评审与主席挑选议题，强调新声音、新兴技术与真实用例。
- 不需要提前做功课，但建议先看日程，带着具体问题去现场。

## 导读

这是 KubeCon 同期活动系列中关于 Cloud Native + Kubernetes AI Day 的参会导览。文章交代了一件比议程更重要的事：Batch/HPC 与 Cloud Native AI 两个社群终于合并成一场活动，理由是它们在基础设施诉求上几乎是同一件事——把昂贵的加速器喂饱、把训练与推理的排队问题解决掉。对读者来说，这篇文章的价值在于判断这场会适不适合自己：如果你关心的是「在 Kubernetes 上跑批处理和模型推理的经济性」，那是目标听众；如果你想要的是 AI 应用开发本身的内容，这场会不是。

---

**主席：Rajas Kakodkar、Ricardo Rocha、Thiago Gil、Yuan Tang**

**2025 年 4 月 1 日**

**伦敦**

Cloud Native & Kubernetes AI Day 汇聚了多样化的技术爱好者、开源贡献者、实践者、研究人员与终端用户，他们共享同一个目标：让 Kubernetes 成为科研、训练与生产场景下最强的基础设施管理工具。今天，[Cloud Native & Kubernetes AI Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/cloud-native-kubernetes-ai-day/)正在迎接 AI/ML 与高性能计算（HPC）社区。自 2022 年以来，已经办过多场专门的活动（Batch / HPC Day 与 Cloud Native AI Day），但考虑到需求、项目与终端用户兴趣上的重叠，很明显我们放在一起更合适。

**谁最适合参加这场活动？**

Cloud Native & Kubernetes AI Day 面向经验丰富的实践者，也面向刚接触批处理计算与 MLOps 世界的人。适合任何在寻找方案与最佳实践的人——如何以低成本、高效率的方式提供基础设施来横向扩展批处理计算、训练与推理负载，如何最大化利用稀缺且昂贵的硬件加速器，以及如何高效管理 LLM 与其他类型的模型。这场活动也能帮助 MLOps 实践者与 Cloud Native AI 项目的 maintainer 建立联系，促成两个世界之间的协作。

**今年有什么新的、不一样的地方？**

今年的不同之处在于经过仔细策展的议题选择——由专门的评审与主席挑选，以确保呈现出新鲜、多元的视角。今年的活动带来了新的声音、新兴技术与真实用例，反映了最新的行业趋势，为参会者提供别处找不到的洞察。

**这一天会是什么样？**

我们将有一整天：10 个完整 session 与 4 个 lightning talk，并在 session 期间留出足够的提问时间，在分会场留出讨论时间。我们会听到研究人员、项目 maintainer 以及众多终端用户报告在云原生基础设施之上运行 AI/ML 负载的成功经验与挑战。除了精彩的 session，咖啡休息与午餐期间也有充足的时间进行 hallway track 与社交，帮助参会者与讲者、项目 maintainer、终端用户交流。

**我需要先做功课吗？**

没有正式的准备工作，但建议提前过一遍日程，这样可以准备好提出或抛出你或你的组织特别关心的话题。这是一个与业界顶尖实践者见面学习的独特机会，也是提出你具体需求、帮助塑造社区方向的好时机。

> 💡 **译注**：为什么「Batch / HPC 与 AI 合并」值得单独写一段？因为这两个场景的技术栈长期是分裂的：HPC 世界习惯 Slurm、MPI、InfiniBand，讲究作业调度与拓扑感知；云原生 AI 世界习惯 Kubernetes、Operator、GPU 调度插件。但落到实际问题上，两者要解决的是同一件事——如何把一批互不相同的作业，塞进有限的、昂贵的加速器里并提高利用率。合并办会意味着社群开始承认这套调度与资源管理问题可以共用一套答案，而不是各修各的路。

*本文由 Ricardo Rocha 提交，他表示非常期待听到终端用户的故事（无论是挑战还是成功），因为弄清「哪些做法有效、适用于哪些场景」极其重要。*

---

## 总结

- **这是一场基础设施视角的 AI 会**：议题围绕调度、加速器利用率、成本与规模化，而不是模型训练方法或应用开发。
- **合并的信号意义大于议程本身**：Batch/HPC 与 Cloud Native AI 从此共用一套舞台，说明「在 Kubernetes 上跑异构作业」正在成为共识问题。
- **受众门槛是「摸过生产」**：10 个 session 的密度不低，没有实际操作经验的人能听懂但收获有限；刚入门者更适合把它当全景图。
- **参会前的准备只有一个**：看日程，把自己组织里最疼的那个问题带上，hallway track 往往比 session 更有价值。
- **看点在终端用户**：研究人员与 maintainer 讲的是方向，终端用户讲的才是「跑起来会遇到什么」。

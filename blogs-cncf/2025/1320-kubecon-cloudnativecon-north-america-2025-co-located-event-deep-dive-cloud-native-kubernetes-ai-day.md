# KubeCon + CloudNativeCon 北美 2025 同址活动深度介绍：Cloud Native + Kubernetes AI Day

> 原文标题：KubeCon + CloudNativeCon North America 2025 Co-Located Event Deep Dive: Cloud Native + Kubernetes AI Day
> 原文链接：https://www.cncf.io/blog/2025/10/13/kubecon-cloudnativecon-north-america-2025-co-located-event-deep-dive-cloud-native-kubernetes-ai-day/
> 发布日期：2025-10-13
> 原文作者：Yuzhui Liu、Rajas Kakodkar、Ricardo Rocha、Yuan Tang（联合主席）

---

## 核心要点

- **两个社区合并为一个会**：自 2022 年起 Batch / HPC Day 与 Cloud Native AI Day 是分开办的，因为需求、项目和终端用户兴趣高度重叠，2025 年起统一为 Cloud Native + Kubernetes AI Day。
- **全天议程共 14 场**：10 个完整 session 加 4 个 lightning talk，另有提问与 breakout 讨论时间。
- **今年主题是「agent」**：重点落在 Agentic AI 以及支撑它的云原生基础设施。
- **目标人群双向覆盖**：既面向 batch computing / MLOps 的老手，也面向刚入门的实践者。
- **不用做正式准备**：唯一建议是提前翻一遍议程，带着自己组织关心的问题去现场。

## 导读

这篇是四位联合主席为 Cloud Native + Kubernetes AI Day 写的参会指南，回答「这场会为谁办、今年有什么不同、一天怎么排、要不要预习」四个问题。文章的实质信息是**合并**：过去几年分散在 Batch/HPC 和 Cloud Native AI 两个专场里的议题，被判定为重合度太高，于是收到同一个屋檐下，共同目标是把 Kubernetes 打磨成跑科研与 AI/ML 负载的终极基础设施管理工具。议程规模是 10 个完整 session 加 4 个 lightning talk，今年主线明确指向 Agentic AI。文中没有产品发布或版本号——它的价值在于帮你在 KubeCon 期间决定要不要为这场同址活动单独排一天。

---

Cloud Native & Kubernetes AI Day 欢迎 AI/ML 与高性能计算（HPC）两个社区。自 2022 年以来，我们已经办过多场专门活动（Batch / HPC Day 和 Cloud Native AI Day），但考虑到需求、项目与终端用户兴趣上的重叠，大家很快就意识到：合在一起更合适。

Cloud Native & Kubernetes AI Day 把各类技术爱好者、开源贡献者、实践者、研究人员和终端用户聚到一起。所有人共享同一个目标：把 Kubernetes 打磨成承载科研与 AI/ML 负载的终极基础设施管理工具。

## 谁最适合参加这场活动？

Cloud Native & Kubernetes AI Day 既面向资深实践者，也面向刚进入批处理计算与 MLOps 世界的新人。只要你正在寻找解决方案与最佳实践——如何以高性价比、高效率的基础设施横向扩展批处理、训练与推理负载，如何把稀缺而昂贵的硬件加速器用满，如何高效管理 LLM 与 agentic 基础设施——这场活动都适合你。它同样能帮 MLOps 实践者与 Cloud Native AI 项目的维护者面对面交流，促成两个世界的协作。

## 今年有什么新东西？

今年的主题是「agent」，会有多场分享反复涉及 Agentic AI 以及支撑它的云原生基础设施。这场活动是与驱动这一代新型基础设施的人建立联系、拓展人脉的独特机会。

## 这一天会是什么样？

我们会排满一整天：10 个完整 session 加 4 个 lightning talk，session 内留了足够的提问时间，breakout 环节也留了讨论时间。你会听到研究人员、项目维护者以及大量终端用户分享在云原生基础设施之上运行 AI/ML 负载的成功经验与踩过的坑。分享本身会很紧凑，但茶歇和午餐时段同样留足了 hallway track 与社交时间，方便参会者与讲者、项目维护者、终端用户深入交流。

## 我需要先做功课吗？

不需要任何正式准备。不过建议提前过一遍议程，这样你能准备好提出自己或所在组织真正关心的话题。这是与行业顶级实践者见面、向他们学习的独特机会，也是把你的具体需求摆到桌面上、影响社区走向的好时机。

## 来自议程主席的一段说明

**支撑 Agentic AI 基础设施的新工具**：过去几个月里，支持 LLM 与 Agentic AI 基础设施的工具在数量和成熟度上都很不寻常。这是了解当前状态与社区方向的大好机会。

**真实用例与成功案例**：在快速演进的 AI/ML 领域，听终端用户讲故事（无论成功还是挑战）极其重要——它能帮你看清什么真的有效、适用于哪类场景。

> 💡 **译注**：把两个会合并，反映的是 AI/ML 工作负载在云原生世界里的位置变化。Batch/HPC 关心的是「排队、抢占、跑满机器」，Cloud Native AI 关心的是「训练、推理、模型生命周期」，两边的资源模型和调度诉求（GPU 拓扑、gang scheduling、队列配额）越来越像同一套东西。对参会者的实际影响是：不用再在两个专场之间二选一，但也就意味着单个 session 的深度会被摊薄，想深入某个细分方向得靠 hallway track 和会后自己补。

---

## 总结

- **合并而非新增**：Batch / HPC Day 与 Cloud Native AI Day 自 2022 年起分办，2025 年合并为一场，理由是需求与用户兴趣重叠。
- **规模**：10 个完整 session + 4 个 lightning talk，全天排满。
- **主线**：今年主题是 agent，内容集中在 Agentic AI 与其支撑基础设施。
- **人群**：老手与新手都能找到位置，不需要事先准备，只需提前看议程。
- **隐性收益**：MLOps 实践者与 Cloud Native AI 项目维护者能直接对话，这是分会场之外的真正价值。
- 一句话：如果你在为「Kubernetes 上跑 AI/ML」这件事选一天投入，这场会给出的是全景而不是单点深挖。

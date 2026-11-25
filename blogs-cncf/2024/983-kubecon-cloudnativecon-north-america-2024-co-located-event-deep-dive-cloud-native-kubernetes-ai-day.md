# KubeCon + CloudNativeCon North America 2024 同场活动深度解析：Cloud Native & Kubernetes AI Day

> 原文标题：KubeCon + CloudNativeCon North America 2024 co-located event deep dive: Cloud Native & Kubernetes AI Day
> 原文链接：https://www.cncf.io/blog/2024/10/22/kubecon-cloudnativecon-north-america-2024-co-located-event-deep-dive-cloud-native-kubernetes-ai-day/
> 发布日期：2024-10-22

---

## 核心要点

- Cloud Native & Kubernetes AI Day 于 **2024 年 11 月 12 日**在犹他州盐湖城举办，是 KubeCon + CloudNativeCon North America 2024 的同场活动。
- 本届首次把 **AI/ML** 与 **HPC** 两个社区合并进同一场活动，全天共 **11 个完整 session + 3 个 lightning talk**。
- 合并原因是三者需求高度重叠：2022 年起曾分别办过 Kubeflow Summit、Batch/HPC Day 与 Cloud Native AI Day。
- 目标听众既包括资深实践者，也包括刚接触 batch computing 与 MLOps 的新人，核心议题是「用高效低成本的基础设施跑训练与推理」。
- 无需任何预习，但建议**提前看议程**，带着自己组织关心的问题去现场提问。

## 导读

这是 CNCF 为 KubeCon + CloudNativeCon North America 2024 的 Cloud Native & Kubernetes AI Day 做的活动预告。文章回答三个问题：这一天讲什么、谁来听最划算、和往年有什么不同。最大的变化是「合并」——过去分散在 Kubeflow Summit、Batch/HPC Day、Cloud Native AI Day 三个活动里的内容，今年收进同一天，理由是 AI/ML 与 HPC 这两拨人在项目、需求和最终用户上已经高度重叠。对于要在 Kubernetes 上跑训练或推理的团队，这一天的议程密度（11 场 session 加 3 场 lightning talk）基本覆盖了从调度到推理优化的主线。

---

*联合主席：Amber Graner、Rajas Kakodkar、Ricardo Rocha、Yuan Tang*

*2024 年 11 月 12 日*

*犹他州盐湖城*

[Cloud Native & Kubernetes AI Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/cloud-native-kubernetes-ai-day/) 汇聚了各类技术爱好者、开源贡献者、实践者、研究者与最终用户。大家的目标是一致的：**让 Kubernetes 成为面向研究、训练与生产的最强基础设施管理工具**。Cloud Native & Kubernetes AI Day 欢迎 AI/ML 与高性能计算（HPC）社区。自 2022 年以来，已经有过多个专门的活动（Kubeflow Summit、Batch / HPC Day、Cloud Native AI Day），但考虑到需求、项目与最终用户兴趣上的重叠，很明显大家合在一起更合适。

### **哪些人参加这个活动收获最大？**

Cloud Native & Kubernetes AI Day 既面向资深实践者，也面向刚进入 batch computing 与 MLOps 世界的人。任何在寻找「如何以低成本、高效率的基础设施扩展 batch computing、训练与推理负载」，以及「如何把稀缺且昂贵的硬件加速器用满」的解决方案与最佳实践的人，都能在这里获得启发。

这场活动也会帮助 MLOps 实践者与 Cloud Native AI 项目的维护者建立联系，促进两个世界之间的协作。

> 💡 **译注**：「把昂贵的硬件加速器用满」是这类活动真正的核心议题。GPU 的单位成本远高于 CPU，空闲的 GPU 等于直接烧钱，因此调度、排队、碎片整理、共享与抢占这些在 CPU 世界属于「优化项」的能力，在 AI 基础设施里变成了「必选项」——这也是为什么 batch 调度器（如 Volcano、Kueue）与 HPC 的作业队列理念会被拉进同一个议程。

### **今年有什么新东西？**

这一次我们把 HPC 与 AI/ML 社区放进了同一场活动。如果你想听 batch computing 的某个具体议题，不必再在两个活动之间来回赶场，也就不会错过那场关于「为聊天机器人应用优化推理」的精彩分享。

### **这一天会是什么样？**

我们会有一个完整的一天：11 个完整 session、3 个 lightning talk，session 中有充足的提问时间，break-out 环节也有讨论时间。我们会听到研究者、项目维护者以及许多最终用户分享在云原生基础设施之上运行 AI/ML 与 HPC 负载的成功与挑战。session 之外，茶歇与午餐时间也留足了走廊交流（hallway track）与社交环节，帮助参会者与讲者、项目维护者及最终用户深入交流。

### **我需要先做功课吗？**

不需要任何正式准备，但建议提前过一遍议程，这样可以准备好提出你或你所在组织关心的具体话题。这是一次难得的、能向业界最好的实践者学习并与之交流的机会，也是提出你自身需求、帮助社区确定方向的好时机。

*本文由联合主席提交，他们非常期待听到 Kubernetes 上 batch 与推理的进展，以及真实世界的用例与成功故事。*[别忘了注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/) KubeCon + CloudNativeCon North America 2024。

---

## 总结

- **这是一篇活动预告**，信息量集中在时间、地点、形式、受众与「今年变了什么」，不涉及具体技术方案。
- **合并是本届最大的信号**：AI/ML 与 HPC 从分办到合办，说明在 Kubernetes 上跑 batch 与跑训练在调度、排队、加速器利用这些底层问题上已经收敛为同一类工程问题。
- **11 + 3 的议程密度**意味着内容偏实践分享而非入门教学，新人不做功课直接去可能会跟不上，但也不强制预习。
- **受众定义包含两端**：既有资深实践者，也有刚进 MLOps 的人；差异靠 session 与 break-out 的层次来消化。
- **走廊交流被明确写进议程**：茶歇与午餐被当作正式环节，这类活动的实际价值往往有一半产生在 session 之外。
- 一句话概括：如果你的团队正在为 GPU 利用率和训练/推理的调度发愁，这一天的议程就是围绕这些瓶颈组织的。

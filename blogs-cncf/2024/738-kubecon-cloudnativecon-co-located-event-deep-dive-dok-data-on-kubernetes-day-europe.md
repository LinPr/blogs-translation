# KubeCon + CloudNativeCon 同场活动深度解读：DOK（Data on Kubernetes）Day Europe

> 原文标题：KubeCon + CloudNativeCon co-located event deep dive: DOK (Data on Kubernetes) Day Europe
> 原文链接：https://www.cncf.io/blog/2024/03/04/kubecon-cloudnativecon-co-located-event-deep-dive-dok-data-on-kubernetes-day-europe/
> 发布日期：2024-03-04
> 原文作者：Melissa Logan

---

## 核心要点

- DOK Day Europe 于 2024 年 3 月 19 日下午在巴黎举行，为期半天，是 KubeCon + CloudNativeCon Europe 的同场活动（co-located event）。
- 活动最早是 2020 年 3 月的一场线上活动，从 KubeCon Chicago 2023 起被纳入 CNCF 同场活动计划。
- 2024 年新增 AI 内容，原因是 Kubernetes 上 AI/ML 数据负载的强度上升：包括从零构建元数据驱动的 ML 平台、AI/ML 有状态应用的热重启、进阶 CSI-FUSE 文件系统。
- 议程形态是 in-depth tutorial + session + 大量社交时间，定位在正式大会之前的「预热」。
- 适合人群覆盖从刚接触 Kubernetes 与数据的新手，到数据库架构师与 SRE。

## 导读

这是一篇活动预告，回答的问题很实际：KubeCon 巴黎站之前那半天，值不值得单独留出来？DOK Day 的定位是「在 Kubernetes 上跑数据负载」这一垂直切面——不是泛泛的云原生入门，而是数据库、有状态服务、存储接口这些真正难搬上 Kubernetes 的部分。今年的变化写得很明确：AI/ML 数据负载的强度上来了，于是新增了 ML 平台构建、有状态应用热重启、CSI-FUSE 文件系统三块内容。对正在评估「数据负载能不能上 Kubernetes」的团队来说，这篇的议程结构和活动沿革是最直接的参考。

---

*2024 年 3 月 19 日举行，地点巴黎*

*联席主席：Melissa Logan 与 Sheetal Joshi*

[Data on Kubernetes Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/data-on-kubernetes-day/)（又称 DOK Day）顾名思义，是对「如何最大程度发挥 Kubernetes 上数据负载价值」的深度探讨。你可以从专家那里了解 AI 与 Kubernetes 带来的新挑战与新集成方式，也能把握数据负载领域其他热门话题的脉搏。DOK Day 最初是 2020 年 3 月的一场线上活动，从 KubeCon Chicago 2023 起成为 CNCF 同场活动计划的一部分。今年三月能在巴黎与社区相聚，我们非常期待！

## 哪些人参加 Data on Kubernetes Day Europe 收获最大？

DOK Day 面向各类技术从业者，包括刚刚踏入 Kubernetes 与数据世界的人。偏进阶的演讲则对数据库架构师、SRE 以及任何在 Kubernetes 之上构建应用的人有用。我们尽量让每个人都能找到适合自己的内容，无论处在旅程的哪个阶段。

## 今年有什么新的、不同的？

由于 Kubernetes 上 AI/ML 数据负载的强度上升，我们今年有意把 AI 相关内容加了进来。演讲将涵盖如何从零构建一个元数据驱动的 ML 平台、如何在 AI/ML 负载中实现有状态应用的热重启，以及如何使用进阶的 CSI-FUSE 文件系统。教程与 session 同样会围绕云原生的能力展开。

## 这一天会是什么样？

这是半天活动，下午开场，先讲 DoK 社区是谁、我们如何与 CNCF 及 Apache 项目合作来为 DoK 寻找解法。半天里会有深入的教程、session，以及充足的社交机会，鼓励大家参与到社区中来。我们很兴奋能在更大规模的 KubeCon 之前把大家聚在一起，也更深入地参与这个社区。这是开启完整大会体验的好方式。

> 💡 **译注**：为什么 DOK Day 要把「有状态应用热重启」和「CSI-FUSE 文件系统」放在 AI/ML 语境下讲？因为这两件事在 AI 负载里会同时被放大。训练任务动辄跑几十小时，Pod 一重启就丢 checkpoint 上下文；而模型权重、数据集这类大文件通常落在对象存储或分布式文件系统上，靠 CSI 驱动挂进容器。传统做法要么牺牲可用性（重启即重来），要么牺牲便利性（预先同步整个数据集到本地盘）。热重启与用户态文件系统（FUSE）正是把「不中断」和「按需读取」这两条同时拿住的技术路径——它们既是存储问题，也是调度与生命周期问题，所以才会出现在一个「数据」主题的活动上。

## 我应该先做点功课吗？

刚接触数据负载运行的人，可以先逛逛我们的 [DoK 社区网站](https://dok.community)，了解我们提供哪类内容。我们也建议你过一遍 DOK Day 的日程，并带上你的问题！

*本文由联席主席 Melissa Logan 撰写。她热爱艺术，很期待在巴黎期间逛逛不同的博物馆与植物园。*

CTA：现在报名 KubeCon + CloudNativeCon Paris 2024、顺便参加 DOK Day 还不算晚。全部细节见[这里](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/?utm_source=www&utm_medium=homepage&utm_campaign=kubeconeu24&utm_content=hero&__hstc=60185074.297be9e3027cb492e63d5e1b25832345.1706647740584.1707166896566.1707322701090.5&__hssc=60185074.2.1707322701090&__hsfp=833781297)！

---

## 总结

- **定位是垂直切面，不是入门通道**：DOK Day 只谈「数据负载跑在 Kubernetes 上」这一件事，议程因此能深入 tutorial 级别，而不是泛泛而谈。
- **从线上到同场活动，五年演变**：2020 年 3 月的线上活动 → KubeCon Chicago 2023 起纳入 CNCF 同场活动计划 → 2024 年巴黎的半天议程。
- **2024 年的新增点是 AI**：不是把 AI 当作话题蹭热度，而是因为 AI/ML 负载的数据强度真的把存储、重启、文件系统这几类问题推到了台前。
- **半天、下午、会前**：这个时间安排决定了它的作用是「预热 + 社交」，想听完全部内容需要提前排优先级。
- **受众覆盖面做得比较宽**：新手、数据库架构师、SRE 各有对应内容，会前先看日程能避免走错场。
- 一句话：如果你的团队正在纠结数据库和有状态服务该不该上 Kubernetes，这半天的议程结构本身就是一份问题清单。

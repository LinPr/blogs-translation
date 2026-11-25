# 用 Kanister 为 Kubernetes 上的向量数据库做备份与恢复

> 原文标题：Backup and recovery for Vector Databases on Kubernetes using Kanister
> 原文链接：https://www.cncf.io/blog/2024/10/29/backup-and-recovery-for-vector-databases-on-kubernetes-using-kanister/
> 发布日期：2024-10-29

---

## 核心要点

- 向量数据库保存训练迭代产出的高维 embedding，一旦丢失就要重跑昂贵的 GPU 训练——这让备份与灾难恢复（DR）成为 AI 工作负载的必需品。
- 向量数据库是 RAG 的检索底座：它存的是非结构化数据向量化后的结果，为 LLM 提供额外上下文以提升回答质量。
- Kanister 是 CNCF Sandbox 项目，用 **Blueprint**（声明对某个数据库怎么做备份）与 **ActionSet**（让控制器执行一次具体动作）两个 CRD 把数据操作变成声明式工作流。
- 在 KubeCon + CloudNativeCon 北美 2024 的演讲中会现场演示：用 Blueprint 表达某主流向量数据库的备份/恢复细节，再用 ActionSet 把备份推到对象存储并原样恢复回来。
- 演讲时间地点固定：**2024 年 11 月 13 日（周三）16:30–17:05 MST**，盐湖城 Salt Palace 的 Grand Ballroom GI。

## 导读

这篇是 KubeCon 演讲预告，但它把一个容易被忽略的因果关系讲清楚了：AI 训练是反复迭代的昂贵过程，结果沉淀在向量数据库里，所以「保护向量库」等价于「保护已经花掉的算力」。作者随后给出 Kanister 的两层抽象——Blueprint 定义动作步骤、ActionSet 触发一次执行——并说明现场会用哪个向量数据库做端到端演示。读它不需要向量数据库背景，价值在于理解云原生数据保护为什么要把「备份逻辑」从脚本搬进 CRD。

---

AI 是一个令人兴奋、快速演进的世界，有潜力增强每一个主要的企业应用。它能通过动态扩缩容、预测性维护、资源优化与个性化用户体验来增强云原生应用。然而，仍有许多挑战阻碍其大规模采用，尤其是在基础设施、运维与数据管理方面。幸运的是，云原生基础设施结合开源软件、模型、工具与数据库，使得实验性的与生产就绪的 AI 模型都能被高效地训练、测试与部署。

训练机器学习模型涉及在庞大数据集上的反复迭代运行。这些模型经常生成高维数据，存放在向量数据库中。训练、测试与部署 AI 模型的过程是资源密集型的，需要大量算力与 GPU 周期。随着这些迭代不断累积，向量数据库逐渐容纳这些昂贵运算的结果，使其对推进 AI 工作负载而言价值不可估量。

### 为什么向量数据库在 AI 工作负载中重要

向量数据库存储高维向量，这些向量表示文本、图像、音频等非结构化数据。这些向量支撑相似度搜索，而相似度搜索被用于检索增强生成（RAG），从那些已被向量化并存入向量数据库的海量数据集中拉取相关上下文。额外的上下文有助于提升大语言模型（LLM）生成回答的质量。备份这些数据库对于保持数据完整性和防止可能中断 AI 应用的高昂数据丢失至关重要。

把 AI 应用与向量数据库一起放在云原生基础设施上，组织可以优化运维并更轻松地管理基础设施。然而，由于向量数据库中存储的高维 embedding 体量极其庞大，在终止临时计算资源之前，数据保护对于保留迭代训练结果至关重要。丢失这些数据会让关键 AI 工作负载倒退，因此健壮的备份与灾难恢复（DR）策略不可或缺。

> 💡 **译注**：这里点出的关键是「临时计算资源」与「持久化状态」的分离。训练任务通常跑在可随时回收的 GPU 节点上，模型权重、embedding 索引这类状态必须在节点被回收**之前**落到持久存储。所以向量库备份的时机不是「定期」，而是「绑在训练流水线的生命周期上」——这也是为什么把它做成 K8s 上的声明式工作流（而不是 cron 脚本）更有价值。

### 我们如何用 Kanister 解决它

在犹他州盐湖城举办的 KubeCon + CloudNativeCon 北美 2024 上，我们的演讲「[Building Resilience: Effective Backup and Disaster Recovery for Vector Databases on Kubernetes](https://sched.co/1i7m3)」将演示一套高效且安全的备份恢复策略，对象是一个主流向量数据库，使用工具是 Kanister——一个开源的 CNCF Sandbox 项目。Kanister 是一个工作流管理工具，通过名为 Blueprints 与 ActionSets 的自定义资源，在应用上执行原子化的数据操作，从而简化 Kubernetes 上的数据管理。

它的工作方式是这样的：ActionSets 指示 Kanister 控制器执行某个动作（例如一次备份），而 Blueprints 定义在特定数据库上执行这些动作所需的步骤。在我们的演讲中，我们将：

- 展示一个 Kanister Blueprint，它表达了某个主流向量数据库详细的备份与恢复操作。
- 演示如何创建一个 ActionSet，把备份执行到对象存储，并把数据库恢复回你的环境。

{{< figure src="/images/posts/cncf/994-backup-and-recovery-for-vector-databases-on-kubernetes-using-kanister/01-kanister-flow.svg"
    caption="Kanister 的两层抽象与执行链路：ActionSet 是「这一次要做备份」的实例，Blueprint 是「备份某类数据库要经过哪些步骤」的模板，控制器按模板逐步执行并把结果推到对象存储。" >}}

这场实操演示会给你一条清晰的路线图，用 Kanister 保护你的 AI/ML 数据，并确保韧性与效率。

### 为什么你应该来听

在一个 AI 正在改造每个行业的世界里，保护驱动这些模型的基础设施至关重要。如果你在做 AI、处理向量数据库，或在 Kubernetes 上管理应用，这场分享就是为你准备的！通过参与，你将了解到：

- 向量数据库在 AI/ML 工作负载与 RAG 中扮演的关键角色。
- 如何在 Kubernetes 环境中高效部署这些数据库。
- 使用 Kanister 简化 AI 驱动应用的备份与 DR 运维的最佳实践。

### 时间与地点

欢迎参加我们的演讲「Building Resilience: Effective Backup and Disaster Recovery for Vector Databases on Kubernetes」，地点在犹他州盐湖城 Salt Palace 的 Grand Ballroom GI。

- 日期：2024 年 11 月 13 日，星期三
- 时间：16:30 – 17:05 MST

我们将展示如何让你的 AI 应用面向未来，并保护你的云原生基础设施。不要错过这个机会，学习如何守护你的 AI 工作负载，并在云原生世界里确保业务连续性！

---

## 总结

- **为什么值得做**：向量库存的是训练迭代的产物，重建成本约等于重跑 GPU 训练；备份的价值不体现在日常，而体现在计算资源被回收的那一刻。
- **Kanister 的分工**：Blueprint 是可复用模板（针对某类数据库的备份/恢复步骤），ActionSet 是一次执行实例；两者都是 CRD，所以备份逻辑本身也纳入了 GitOps 与版本管理。
- **演示内容**：一个主流向量数据库的 Blueprint + 一个把备份写入对象存储再恢复回来的 ActionSet，构成可照抄的端到端路径。
- **适用边界**：这套模式解决的是「有状态应用在 K8s 上的数据操作编排」，与卷快照（VolumeSnapshot）是互补关系——快照快但受存储后端限制，逻辑备份慢但可跨云、可选择性恢复。
- 一句话概括：把向量库的备份从运维脚本升级成声明式工作流，是 AI 工作负载上生产前的必答题。

# KubeCon + CloudNativeCon North America 2025 同址活动深度介绍：Kubeflow Summit

> 原文标题：KubeCon + CloudNativeCon North America 2025 Co-Located Event Deep Dive: Kubeflow Summit
> 原文链接：https://www.cncf.io/blog/2025/09/26/kubecon-cloudnativecon-north-america-2024-co-located-event-deep-dive-kubeflow-summit/
> 发布日期：2025-09-26

---

## 核心要点

- Kubeflow Summit 是 KubeCon + CloudNativeCon North America 2025 的同址活动，定位是「在 Kubernetes 上运行 AI/ML」的社区聚会；2022 年首届在旧金山办，2024 年巴黎首次作为同址活动出现。
- Kubeflow 正快速接近 CNCF 毕业（graduation），2025 被视为关键节点，因此今年议程比往年更宽，重点放在「让 Kubeflow 更好用、更容易被采用」。
- 议程覆盖 9 类人群（MLE、数据科学家、MLOps、DevOps、平台/基础设施、安全合规、研究者、产品与业务负责人、开源贡献者），从基础设施到模型部署整栈都有对应内容。
- 全天结构固定：开场讨论定调 → 五大主题（AI/ML 安全、云原生 AI 基础设施最佳实践、终端用户案例、社区与生态更新、LLM 服务与微调）→ 收尾的「The Future of AI」前瞻场次。
- 会前功课是可选的三件套：读文档、看往届演讲录像、上 Linux Foundation 的 Kubeflow 课程（LFS147），再加社区例会与 Slack。
- 社区自 2017 年起就在 Kubernetes 上跑 AI 负载，并参与 Kubernetes AI Conformance 项目与 CNCF 的 AI/ML 白皮书。

## 导读

这是 CNCF 官方博客的会前预热稿，由两位联合主席执笔，回答参会者最关心的几件事：这场峰会适合谁、今年有什么新内容、当天日程长什么样、要不要提前准备。值得注意的是它反复强调的时机——Kubeflow 正接近毕业，且 MLOps 已不再是「奢侈品」，所以今年的议题从「怎么装起来」转向「怎么规模化地用起来」。如果你在 Kubernetes 上跑训练或推理，文末的会前资源清单可以直接当年底的学习路径用。

---

首届 [Kubeflow Summit 2022](https://www.arrikto.com/kubeflow-summit-2022/) 在旧金山 AMA Conference Center 举办，而 KubeCon + CloudNativeCon Paris 2024 是我们第一次作为同址活动（co-located event）出现。

## **谁参加这场活动收获最大？**

[Kubeflow Summit](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/kubeflow-summit/?ajs_aid=b4cbcea8-db3a-48a5-b9ca-81b8469a1e6a) 是社区聚在一起分享经验、展示贡献，并说明各类组织如何在 Kubernetes 上采用并扩展 AI/ML 工作流的场合。Kubeflow 的内核就是「Kubernetes 上的机器学习与 AI」，这意味着它的价值横跨整个技术栈——从基础设施一直到模型部署。

这场活动被设计成对广泛角色都能提供价值：

- **机器学习工程师（MLEs）：** 简化实验、训练与部署流水线，同时保证可复现性。
- **数据科学家（DS）：** 利用 Kubeflow Pipelines 和 notebook 快速迭代、获取可扩展算力，并把模型集成进工作流。（尤其是配合我们新的 SDK）
- **MLOps 实践者：** 构建并管理健壮、自动化的 ML 流水线，为 ML 实现持续集成与持续交付（CI/CD）。
- **DevOps 工程师：** 用 Kubernetes 原生的最佳实践来扩展工作负载、高效管理资源，并把 ML 集成进既有基础设施。
- **平台/基础设施工程师：** 提供安全、多租户、可扩展且针对 AI/ML 优化的 Kubernetes 环境。
- **安全与合规团队：** 通过策略执行、审计和访问控制，确保 ML 系统满足组织与监管要求。
- **研究者与学术人员：** 用可复现的实验、大规模训练和协作平台加速科学发现。
- **产品与业务负责人：** 了解 Kubeflow 如何支撑更快的创新周期、降低成本，并把 ML 研究转化为生产成果。
- **社区贡献者与开源开发者：** 参与塑造项目路线图、贡献功能，并构建可复用的组件来强化生态。

峰会体现了这种视角的多样性——这也让它成为学习、协作并推进「在 Kubernetes 上运行 ML/AI」这一实践的关键场合。

## **今年有什么新的、不同的？**

今年我们带来的议题范围比以往任何时候都更广，重点放在「让 Kubeflow 更易用、更容易在各种环境中被采用」。随着项目快速接近毕业，2025 年成了一个关键节点——它为关于 Kubeflow 未来、以及它所支撑的更广泛 ML/AI 生态的有意义对话搭好了舞台。

## **这一天会是什么样？**

活动将以一场有吸引力的开场讨论启动，介绍 Kubeflow 是什么，并为 Kubeflow Summit 想达成的目标设定预期——成为 Kubernetes 上 AI/ML 创新、协作与实践的中心。

开场之后，我们会进入一组动态的议题阵容，包括：

1. AI/ML 安全
2. 云原生 AI 基础设施最佳实践
3. 终端用户用例
4. Kubeflow 社区与生态更新
5. LLM 服务与微调

最后，我们会用一场前瞻性场次「The Future of AI」收尾，探讨 Kubeflow 将如何持续演进并影响更广阔的 ML/AI 版图。形式上是 lightning talk 与带 demo 的深度场次混合。

> 💡 **译注**：五个主题的顺序不是随意的——「安全 → 基础设施 → 用户案例 → 社区更新 → LLM 服务」大致对应一条采用曲线：先解决能不能安全地跑，再谈跑得好不好、谁在跑，最后才是新形态负载。把 LLM 服务与微调放在最后，是因为它恰恰是当下变化最快、最依赖前四层成熟度的部分；而收尾的「The Future of AI」则是把这条曲线往前再推一格。

## **我需要提前做功课吗？**

用户可以[查阅文档](https://www.kubeflow.org/docs/)、看[往届演讲](https://www.youtube.com/watch?v=8QwBeZd1Vpc&list=PLj6h78yzYM2NiD1QOHcD4PYY-8JxD0pNh)、上 [Linux Foundation 课程](https://training.linuxfoundation.org/training/introduction-to-ai-ml-toolkits-with-kubeflow-lfs147/)、参加[社区例会](https://www.kubeflow.org/docs/about/community/)，并在 Slack 上与社区互动。

如果你卡住了需要支持，可以联系上面提到的两位主席，或者在 CNCF Slack Workspace 里跟社区打个招呼。Chase 能帮你指对方向，给你一个热情的社区引荐。

## **找到你的社区！**

自 2017 年以来，Kubeflow 社区一直在 Kubernetes 上运行 AI 工作负载，我们还积极把知识与洞察贡献给 Kubernetes AI Conformance 项目。考虑到此前[关于 AI ML 的 CNCF 白皮书](https://www.cncf.io/reports/cloud-native-artificial-intelligence-whitepaper/)、[围绕 AI conformance 的讨论](https://github.com/cncf/ai-conformance)，以及 MLOps 已不再是奢侈品，现在正是[参会](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/kubeflow-summit/?ajs_aid=b4cbcea8-db3a-48a5-b9ca-81b8469a1e6a)的最佳时机！

我们很期待看到社区动起来，也期待见到项目未来的贡献者。这会是一场很棒的峰会！

## 总结

- **定位**：Kubeflow Summit 不是产品发布会，而是「Kubernetes 上跑 AI/ML」这一实践的用户与贡献者聚会，价值跨度从基础设施到模型部署。
- **时机是今年最大的卖点**：Kubeflow 接近 CNCF 毕业，2025 年被作者定义为关键节点，议题随之从「怎么用」转向「怎么规模化地用」。
- **议程结构可当读法**：开场定调 → 安全/基础设施/用户案例/社区更新/LLM 服务五段 → 「The Future of AI」收尾，顺序基本就是一条技术采用曲线的展开。
- **人群覆盖极宽是双刃剑**：9 类角色的清单说明谁都能来，但也意味着单一议题的深度有限，参会前最好按自己的角色挑场次。
- **会前准备成本很低**：文档、往届录像、LFS147 课程、社区例会与 Slack 四件套即可，作者明确表示没有强制预习。
- 一句话概括：如果你关心 AI 工作负载在 Kubernetes 上如何从试点走向规模化，这场峰会提供的是社区共识与落地经验，而不是工具教程。

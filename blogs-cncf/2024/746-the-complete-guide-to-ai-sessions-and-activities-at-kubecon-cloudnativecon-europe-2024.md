# KubeCon + CloudNativeCon Europe 2024 的 AI 议题与活动完全指南

> 原文标题：The complete guide to AI sessions and activities at KubeCon + CloudNativeCon Europe 2024
> 原文链接：https://www.cncf.io/blog/2024/03/06/the-complete-guide-to-ai-sessions-and-activities-at-kubecon-cloudnativecon-europe-2024/
> 发布日期：2024-03-06

---

## 核心要点

- AI 在 KubeCon + CloudNativeCon Europe 2024 上占了三场 keynote，分别讲 Kubernetes 上的 GPU 加速、AI 的性能与可持续性、以及用 CNCF 项目搭 ML 基础设施。
- 大会设有一条完整的 **ML/AI + Data Processing + Storage** 专题 track，至少 5 场 session 覆盖 Kueue 资源管理、OCI 作为 ML 制品标准、本地存储加速、LLM 驱动的控制器、以及任意集群上的高效 LLM 部署。
- AI Hub 回归，是持续一天的非会议（unconference），主题涵盖 LLM、AI 政策、AI 运维、AI 数据治理。
- 3 月 19 日有两场完全聚焦 AI 的同场活动：Cloud Native AI Day 与 Kubeflow Summit，两者都需要 All-Access Pass。
- 相关 CNCF 项目在文中被点名为 ko、Kubeflow、Kubernetes。

## 导读

这是一份参会导航：把 KubeCon 巴黎站里所有跟 AI/ML 相关的内容——keynote、专题 track、unconference、同场活动——集中到一页上，省去在日程系统里反复筛选的功夫。文章的判断很直接：AI 已经过了「概念验证」阶段，云原生社区要处理的是「怎么把 GPU、存储、调度、模型制品这些工程问题接住」。如果你要参会，这份清单可以直接当排期表用；如果不去，它也是一份该领域正在被讨论的问题清单。

---

别管那些炒作了——人工智能已经到来，而且只会随着时间推移变得无处不在。幸运的是，[KubeCon + CloudNativeCon Europe 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 有大量完全聚焦 AI 与机器学习的 keynote、track、一场 un-conference，以及两场同场活动。

下面是全部内容的概览（你可能想把这页收藏起来）：

## Keynote

AI 将成为 KubeCon 期间三场 keynote 的焦点，包括：

- [**Accelerating AI Workloads with GPUs in Kubernetes**](https://sched.co/1YhI5)—— Kevin Klues，*Distinguished Engineer* 与 Sanjay Chatterjee，*Engineering Manager*，**NVIDIA**
- [**Optimizing Performance and Sustainability for AI**](https://sched.co/1YhIO) —— Lu Qiu，**Alluxio**；Susan Wu 与 Clayton Coleman，**Google**；Victor Jakubiuk，**Ampere Computing**；Ricardo Rocha，**CERN**
- [**Platform Building Blocks: How to Build ML Infrastructure with CNCF Projects**](https://sched.co/1YhIv)—— Yuzhui Liu，*Team Lead* 与 Leon Zhou，*Software Engineer*，**Bloomberg**

另外，在 CNCF 执行董事 Priyanka Sharma 的 keynote 中，还可以听到 AI 专家座谈：Mistral AI 联合创始人 Timothee Lacroix、Google DeepMind 生成式模型产品负责人 Paige Bailey，以及 Ollama 创始人 Jeffrey Morgan，他们将讨论如何与云原生社区紧密合作、共建下一代 AI。

## 一条专门的 track

去找这条完整的 [**ML/AI + Data Processing + Storage track**](https://kccnceu2024.sched.com/overview/type/ML%2FAI+%2B+Data+Processing+%2B+Storage?iframe=no)，其中包含：

- [**Advanced Resource Management for Running AI/ML Workloads with Kueue**](https://kccnceu2024.sched.com/event/1YeLj/advanced-resource-management-for-running-aiml-workloads-with-kueue-michal-wozniak-google-yuki-iwai-cyberagent-inc?iframe=no) **–** Michał Woźniak，Google 与 Yuki Iwai，CyberAgent, Inc.
- [**OCI as a Standard for ML Artifact Storage and Retrieval**](https://kccnceu2024.sched.com/event/1YeLi/oci-as-a-standard-for-ml-artifact-storage-and-retrieval-peyman-norouzi-eric-koepfle-bloomberg-lp?iframe=no)—— Peyman Norouzi 与 Eric Koepfle，Bloomberg LP
- [Accelerating Kubernetes Data Intensive APPs with Cloud Native Local Storage](https://kccnceu2024.sched.com/event/1YeM7/accelerate-kubernetes-data-intensive-apps-with-cloudnative-local-storage-distribute-cache-system-simon-yn-zhao-zhou-mingming-daocloud?iframe=no) – Simon YN Zhao 与 Zhou Mingming，DaoCloud
- [**Future of Intelligent Cluster Ops: LLM-Azing Kubernetes Controllers**](https://kccnceu2024.sched.com/event/1YeQG/future-of-intelligent-cluster-ops-llm-azing-kubernetes-controllers-rajas-kakodkar-vmware-amine-hilaly-aws?iframe=no)—— Rajas Kakodkar，VMware 与 Amine Hilaly，AWS
- [**Strategies for Efficient LLM Deployments in Any Cluster**](https://kccnceu2024.sched.com/event/1YeMp/strategies-for-efficient-llm-deployments-in-any-cluster-angel-m-de-miguel-meana-vmware-francisco-cabrera-microsoft?iframe=no)—— Angel M De Miguel Meana，VMware 与 Francisco Cabrera，Microsoft

浏览[**完整日程**](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/)。

> 💡 **译注**：为什么这五场 session 值得单独列出来？因为它们覆盖的正好是「把 AI 跑在 Kubernetes 上」这条链路的五个卡点：Kueue 管的是 GPU 这类稀缺资源怎么排队与借用（资源层），OCI 管的是模型与数据集怎么像容器镜像一样分发（制品层），本地存储管的是训练时数据读得太慢（IO 层），LLM 驱动的控制器管的是把大模型塞进运维回路（控制层），高效部署则管推理时的显存与批处理（服务层）。一条链从上到下都在这个 track 里，这也是它比零散的 AI 演讲更有价值的原因。

## AI Hub！

AI Hub 回来了！这场为期一天的非会议（unconference）将探讨 LLM、AI 政策、AI 运维、AI 数据治理等等。来加入热烈的讨论，向同行学习他们如何在组织里使用 AI。[**了解更多**](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/ai-hub/)。

## 两场 CNCF 主办的同场活动

（*请注意，参加这些活动需要 [All-Access Pass](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/?utm_source=www&utm_medium=homepage&utm_campaign=kubeconeu24&utm_content=hero&__hstc=60185074.297be9e3027cb492e63d5e1b25832345.1706647740584.1709306786766.1709652377551.26&__hssc=60185074.2.1709652377551&__hsfp=833781297#all-access-rates)。*）

3 月 19 日，我们会展示一系列同场活动，其中两场完全聚焦 AI：[Cloud Native AI Day](https://www.cncf.io/blog/2024/02/29/kubecon-cloudnativecon-co-lo-event-deep-dive-cloud-native-ai-day/)（[**查看完整日程**](https://colocatedeventseu2024.sched.com/overview/type/Cloud+Native+AI+Day?iframe=no)）与 [Kubeflow Summit](https://www.cncf.io/blog/2024/03/06/kubecon-cloudnativecon-europe-co-located-event-deep-dive-kubeflow-summit-europe/)（[**查看完整日程**](https://colocatedeventseu2024.sched.com/overview/type/Kubeflow+Summit?iframe=no)）。

---

## 总结

- **AI 已经从边缘话题变成主会场的结构组成**：三场 keynote + 一条完整 track + 一整天的 AI Hub + 两场同场活动，不是点缀。
- **议题重心在工程层，不在模型层**：GPU 调度、制品分发、存储 IO、LLM 控制器、推理部署——没有一场在讲怎么训练更好的模型。
- **Kueue 与 OCI 两个方向最值得留意**：前者代表「AI 负载的排队与配额」正在标准化，后者代表「模型当镜像发」的实践正在收敛。
- **同场活动有门槛**：Cloud Native AI Day 和 Kubeflow Summit 都需要 All-Access Pass，只买主会票进不去，排期时要先确认票种。
- **AI Hub 是非会议形式**：没有固定讲台，价值取决于你带没带问题去，适合想找人聊具体坑的人。
- 一句话：这份清单的真正用途不是「告诉你有哪些 AI 议题」，而是让你看出社区认为 AI 落地的瓶颈在哪几层。

# 在芝加哥的 KubeCon + CloudNativeCon 上沉浸于 AI

> 原文标题：Immerse yourself in AI at KubeCon + CloudNativeCon in Chicago
> 原文链接：https://www.cncf.io/blog/2023/11/02/immerse-yourself-in-ai-at-kubecon-cloudnativecon-in-chicago/
> 发布日期：2023-11-02

---

## 核心要点

- 2023 年芝加哥 KubeCon + CloudNativeCon 设了两场 AI 主题的附属活动：11 月 6 日的 Kubernetes AI + HPC Day（与 CERN、Bloomberg 合作），以及 11 月 8 日为期一天的 AI Hub 非会议（unconference）。
- Kubernetes AI + HPC Day 面向开源贡献者、从业者、研究者与终端用户，目标是把 Kubernetes 做成科研、训练与生产场景下最好的基础设施管理工具；参加需持有线下 all-access pass。
- AI Hub 覆盖 LLM、AI 政策、AI 运维、AI 数据治理等议题，主题演讲来自 CERN 的 Ricardo Rocha，Hugging Face 的 Guillaume Salou 分享 Transformers 与开源技术集成；内容包含在线下通票中。
- 官方点名了 8 场值得排进日程的 AI 相关演讲，涉及 Jupyter/Kubeflow、GPU 利用率、Virtual Kubelet、生产环境 LLM 观测、私有云 LLM 交付、KubeRay、GenAI 运维数据平台、推理决策树。
- 官方引用的背景是 Kubernetes 曾支撑 OpenAI 把集群扩展到 7,500 个节点，AI 运动由云原生「供电」。

## 导读

这是一篇会前导览，回答的是「KubeCon NA 2023 上跟 AI 有关的内容都在哪、怎么安排时间」。作者把 AI 相关议程分成三层：两场需要单独安排的附属活动（Kubernetes AI + HPC Day、AI Hub），散落在主议程里的 8 场推荐演讲，以及一个贯穿全文的判断——生成式 AI 的规模化落地背后是 Kubernetes。文章本身没有技术论证，价值在于给出了一份可执行的参会路线，同时透露出 2023 年底 CNCF 对 AI 议题的定位：AI 不是独立赛道，而是云原生基础设施的一个新负载类型。

---

KubeCon + CloudNativeCon 一直是探索前沿技术的地方，我们即将在芝加哥举办的活动也不例外。从 ChatGPT 和 Dall-E 2，到 [Adobe 的 Firefly](https://www.adobe.com/sensei/generative-ai/firefly.html)，生成式 AI 的演进速度堪称闪电。

但你知道吗，[Kubernetes 对 OpenAI 在开创 ChatGPT 的过程中至关重要](https://www.youtube.com/watch?v=v4N3Krzb8Eg)？AI 运动已经到来，而它[由云原生驱动](https://openai.com/research/scaling-kubernetes-to-7500-nodes)。

准备好沉浸在 AI 运动里吧——在 KubeCon + CloudNativeCon NA 期间，来参加我们一系列富有洞见的 AI 主题活动：

## [Kubernetes AI + HPC Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/kubernetes-ai-hpc-day/)

***11 月 6 日，星期一***

这场由 CNCF 主办、与 CERN 和 Bloomberg 合作的附属活动，专为开源贡献者、从业者、研究者和终端用户设计，面向那些希望让 Kubernetes 成为管理科研、训练与生产用例基础设施的最佳工具的人。完整日程见[这里](https://colocatedeventsna2023.sched.com/overview/area/Kubernetes+AI+%2B+HPC+Day?iframe=no)。

*参与 Kubernetes AI + HPC Day 必须持有线下[全通票（all-access pass）](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/#in-person-all-access-rates)。*

## [AI Hub](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/ai-hub/)

***11 月 8 日，星期三***

这场为期一天的非会议（unconference）将探讨影响云原生社区的 AI 议题：LLM、AI 政策、AI 运维、AI 数据治理等等。

活动有 CERN 的 Ricardo Rocha 带来的主题演讲，以及 Hugging Face 的 Guillaume Salou 的演示——分享 Transformers 世界及其与开源技术集成的洞察。这场活动注定充满由真正在组织中使用 AI 的人所驱动的、活跃的对话。*AI Hub 的体验包含在你的 KubeCon + CloudNativeCon 线下通票中。*

对非会议环节有想法？现在就[提交你的创意](https://docs.google.com/forms/d/e/1FAIpQLSfe5djrIJAbU3OTywIlZ7h56EdLVY0Z7YMOxTEuRlOYybOJ-w/viewform?usp=send_form)，让它被列入日程考虑。

除了这些活动，整个大会期间还有许多精彩的演讲。以下是一些值得加入你日程规划的演讲。

[The Future of Interactive Data Science at Scale with Jupyter and Kubeflow – Andrey Velichkevich & Zachary Sailer, Apple](https://sched.co/1R2mB)

[Unlocking the Full Potential of GPUs for AI Workloads on Kubernetes – Kevin Klues, NVIDIA](https://sched.co/1R2oG)

[Maximizing GPU Utilization in Kubernetes with Virtual Kubelets – Goutam Verma, Google Summer of Code & Dean Troyer, Salad](https://sched.co/1R2pp)

[Observing a Large Language Model in Production – Phillip Carter, Honeycomb](https://kccncna2023.sched.com/event/1R2pL/observing-a-large-language-model-in-production-phillip-carter-honeycomb)

[Mastering LLM Delivery in Private Clouds: A Journey to Seamless Deployments with Kubernetes and OCI – Autumn Moulder & Marwan Ahmed, Cohere](https://kccncna2023.sched.com/event/1R2qX/mastering-llm-delivery-in-private-clouds-a-journey-to-seamless-deployments-with-kubernetes-and-oci-autumn-moulder-marwan-ahmed-cohere)

[Supercharge Your AI Platform with KubeRay: Ray + Kubernetes – Archit Kulkarni, Anyscale & Winston Chiang, Google](https://kccncna2023.sched.com/event/1R2rZ/supercharge-your-ai-platform-with-kuberay-ray-kubernetes-archit-kulkarni-anyscale-winston-chiang-google)

[Improving MTTR by 80% Through GenAI-Powered Operational Data Platform at Intuit – Vigith Maurice & Amit K, Intuit](https://kccncna2023.sched.com/event/1R2sH/improving-mttr-by-80-through-genai-powered-operational-data-platform-at-intuit-vigith-maurice-amit-k-intuit)

[Kube of Thoughts – Scaling Generative AI Models with Kubernetes and Inference Decision Trees – Asheesh Goja, Amazon Web Services](https://kccncna2023.sched.com/event/1R2sy/kube-of-thoughts-scaling-generative-ai-models-with-kubernetes-and-inference-decision-trees-asheesh-goja-amazon-web-services)

An Offer You Can't Refuse: Discovering Chicago Film Sets with MLOps in Kubernetes – Annie Talvasto, VSHN & Adi Polak, Treeverse

我们期待下周在 KubeCon + CloudNativeCon 与你相见，一起创新。还没买票？现在还来得及。[在此注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

> 💡 **译注**：「AI Hub」被称为 unconference，这个词值得留意。它不是「非正式会议」的意思，而是一种议程由参会者在现场决定的形式：主办方只提供场地和时间段，话题由到场的人当场提出、当场投票、当场排期。这种形式适合那些还没有稳定共识的领域——2023 年的 AI 运维就是典型：没人能提前确定「LLM 的可观测性该看哪些指标」的标准答案，所以干脆让实践者现场对撞。主办方在会前收集创意，只是给现场排期准备素材，并不预设议程。

---

## 总结

- 这是一份参会路线图，不是技术文章：两场附属活动（6 日的 Kubernetes AI + HPC Day、8 日的 AI Hub）加 8 场主议程演讲，构成 2023 年 KubeCon NA 的 AI 主线。
- 议程的设计透露出一个判断：AI 在云原生语境下被当作一种新的负载类型来对待，而不是一条独立的技术赛道。GPU 利用率、Virtual Kubelet、KubeRay、推理决策树，全是「怎么把新负载调度好」的问题。
- 唯一涉及「生产环境」的演讲是 Honeycomb 的《Observing a Large Language Model in Production》和 Intuit 的 GenAI 运维平台（MTTR 改善 80%）——这也说明当时真正跑在生产里的 LLM 观测实践还很少。
- AI Hub 采用 unconference 形式是个务实选择：议题尚未形成共识时，现场投票排期比提前定稿更能反映真实关切。
- 官方的叙事落点是 Kubernetes 的规模能力（曾把 OpenAI 的集群扩到 7,500 节点），而不是 AI 框架本身——这是一条值得注意的自我定位。
- 一句话概括：这场大会想说明的不是「KubeCon 也谈 AI 了」，而是「AI 已经跑在 Kubernetes 上了」。

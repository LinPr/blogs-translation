# CNCF 日本分会成立 AI Infra SIG：首次 Meetup 与讲者征集

> 原文标题：Launch of the AI Infra SIG under the CNCF Japan chapter: First meetup and call for speakers
> 原文链接：https://www.cncf.io/blog/2026/07/23/launch-of-the-ai-infra-sig-under-the-cncf-japan-chapter-first-meetup-and-call-for-speakers/
> 发布日期：2026-07-23
> 原文作者：Shingo Omura（LY Corporation AI 基础设施首席架构师）、Sunyanan Choochotkaew（CNCF Ambassador、IBM Research Tokyo 高级研究科学家）

---

## 核心要点

- Cloud Native Community Japan（CNCJ）在 CNCF 日本 chapter 下新设 **AI Infra SIG**，首次 Meetup 定于 **2026-10-01 18:00–21:00 JST**，东京 Garden Terrace 纪尾井町 17F 线下举行并同步直播，免费参加。
- 讲者征集（CfS）截止 **2026-08-28**，征集 20–30 分钟常规场与 5–10 分钟 lightning talk 两种形式，未入选者也可能因投稿过多而无法安排。
- 成立动因是工作负载形态变了：过去云原生围绕无状态、CPU/内存导向的 Web 微服务演进，LLM 与 agent 工作负载则强依赖 GPU 等专用硬件、分布式编排复杂、流量与扩缩容特征都不同。
- 关注范围覆盖 6 层：调度（DRA、Workload-Aware Scheduling、Kueue）、编排（JobSet、LeaderWorkerSet、KubeRay）、部署平台（KServe、llm-d、NVIDIA Dynamo、AIBrix）、网络（Gateway API Inference Extension、kgateway、Envoy AI Gateway）、agent 基础设施（agentgateway、Agent Sandbox）、标准化（AI Conformance）。
- SIG 由 6 位 organizer 共同主持，分别来自 CyberAgent、IBM Research – Tokyo、Preferred Networks、LY Corporation、CNCF 终端用户技术咨询委员会／eBPF Foundation 理事会、Fsas Technologies。
- 上游生态已超出 Kubernetes 与 CNCF 本身：PyTorch Foundation 支撑 PyTorch、vLLM 等项目，Agentic AI Foundation 则聚焦 agent 领域的开放标准与互操作性。

## 导读

这是一篇社区公告，回答的是「CNCF 日本 chapter 为什么要再立一个 SIG、它管哪些技术方向、第一次活动什么时候办」。动因不只是「AI 很热」，而是 K8s 的既有假设（无状态、CPU/内存导向、相对可预测的扩缩容）在 GPU 与分布式训练面前失效，上游为此提出了 AI Readiness 议程。文章给出了 SIG 的双重使命——分享实践与向上游回贡——以及具体的议题征集范围与投稿截止时间。想投稿或想参加 10 月首场活动的人，可以直接从文末的报名链接开始。

---

AI 正从生成式 AI 走向 agent，对可扩展、高效率的基础设施的需求随之上涨。Kubernetes 与更广泛的云原生生态，正在成为现代 AI 工作负载越来越关键的基础。

为了让日本本地的工程师、研究者和平台建设者聚到一起，交流云原生 AI 基础设施的最佳实践、运维经验与新兴技术，[**Cloud Native Community Japan（CNCJ）**](https://community.cncf.io/cloud-native-community-japan/) **将在 CNCF 日本 chapter 下成立 AI Infra SIG**。

本文介绍 AI Infra SIG 的成立背景、使命，以及首次 Meetup 的安排，同时公开征集讲者。

## 为什么要成立 AI Infra SIG

### AI 工作负载带来的基础设施挑战

云原生生态过去是围绕 Web 应用与微服务演进的。这类工作负载通常是无状态的，以 CPU 和内存为主要资源，请求特征与扩缩容模式相对可预测。

而现代 AI 工作负载——尤其是由 LLM 与 AI agent 驱动的那些——带来了一组新的基础设施挑战：对专用硬件的强依赖、复杂的分布式处理与编排，以及和以往完全不同的流量特征与扩缩容特征。

为应对这些挑战，Kubernetes 社区正在积极推进其 **AI Readiness** 愿景，为 AI 原生基础设施引入新的能力、项目与标准。

### 日本本地也有一个不断壮大的实践者、贡献者与组织群体

已经有很多来自日本的工程师参与到云原生 AI 生态的开源项目与社区讨论中。

与此同时，创新远不止发生在 Kubernetes 和 CNCF 之内。在整个 Linux Foundation 生态里，AI 与 agent 技术正在迅速成为社区驱动开发的主要方向。

[**PyTorch Foundation**](https://pytorch.org/foundation/) 已成为开源 AI 创新的枢纽，支撑着 [PyTorch](https://pytorch.org/) 与 [vLLM](https://vllm.ai/) 等项目；[**Agentic AI Foundation**](https://aaif.io/) 则把在快速演进的 agent 生态中做开放标准与互操作性的社区聚到了一起。

这些进展并不限于全球社区。日本有一个活跃且不断成长的工程师、研究者与开源贡献者群体，参与 CNCF、PyTorch Foundation、Agentic AI Foundation 以及其他 Linux Foundation 项目。[**AGNTCon + MCPCon Japan 2026**](https://events.linuxfoundation.org/agntcon-mcpcon-japan/) 这类活动，进一步说明了云原生 AI 与 Agentic AI 技术在日本正在积聚的势头。

我们认为，这里存在一个独特的机会：既强化日本国内的协作，又把本地实践者连接到更广阔的全球开源生态。这正是成立 **CNCJ AI Infra SIG** 的关键动因之一。

> 💡 **译注**：为什么要在国家级 chapter 下单独设 SIG，而不是直接去全球社区提 issue？因为 AI 基础设施的门槛不在「有没有兴趣」，而在「有没有可复现的环境、可提问的同侪、可被 review 的小任务」。GPU 集群、多节点 NCCL、DRA 这些方向，一个人在家几乎无法验证；本地 SIG 的价值是把「验证环境 + 提问对象 + 第一批可摘的任务」凑齐，之后才谈得上向上游回贡。这也是文章把「分享实践」和「加强日本对上游的参与」并列为两条使命的原因——前者是后者的前置条件。

## 使命与活动

CNCJ AI Infra SIG 的目标，是聚起那些正在用云原生技术塑造 AI 基础设施未来的工程师、研究者和平台建设者。

我们的使命是：

- **分享构建与运维 AI 基础设施、运行 AI 工作负载的优化技术、运维最佳实践与真实经验。**
- **加强日本与上游开源项目的互动**，并向更广泛的 AI 相关云原生与 Linux Foundation 生态回贡。

为实现这些目标，AI Infra SIG 将组织定期的社区活动，促进围绕云原生 AI 基础设施的知识分享与协作，包括：

- Meetup：覆盖实践经验、新兴技术，以及上游社区的最新进展。
- 与其他 CNCJ 社区的联合行动，例如 [Cloud Native Security Japan](https://community.cncf.io/cloud-native-security-japan/)、[Cloud Native Platform Engineering Japan](https://community.cncf.io/events/details/cncf-cloud-native-community-japan-presents-cloud-native-platform-engineering-japan-kickoff-1/)、[CoHDI Japan](https://community.cncf.io/events/details/cncf-cloud-native-community-japan-presents-cloud-native-community-japan-cohdi-japan-meetup-1/)。
- 与企业、研究机构以及 Linux Foundation 生态内更广泛的开源社区（包括 PyTorch Foundation 与 Agentic AI Foundation）合作办活动。

AI Infra SIG 欢迎围绕云原生 AI 基础设施生态的各种讨论与贡献，包括但不限于：

- **调度**：Dynamic Resource Allocation（DRA）、Workload-Aware Scheduling、Kueue
- **编排**：JobSet、LeaderWorkerSet、KubeRay
- **AI 部署平台**：KServe、llm-d、NVIDIA Dynamo、AIBrix
- **网络**：Gateway API Inference Extension、kgateway、Envoy AI Gateway
- **Agent 基础设施**：agentgateway（AAIF）与 Agent Sandbox
- **标准与一致性**：AI Conformance 及相关标准化工作

> 💡 **译注**：清单里的「AI 部署平台」一项，英文原页在抓取时丢字，只留下 `N, AIBrix`；对照原文附带的日文版，此处应为 NVIDIA Dynamo。保留这条更正，是因为它说明了这个 SIG 的定位：它不只盯调度器，还把「推理服务怎么部署、请求怎么路由到模型副本」整条链路算进 AI 基础设施。

AI Infra SIG 的 organizer 如下（按字母序）：

- Masaya Aoyama，CyberAgent, Inc. 高级软件工程师／产品负责人
- Sunyanan Choochotkaew（Pang），IBM Research – Tokyo 高级研究科学家
- Toru Komatsu（Toru），Preferred Networks, Inc 工程师
- Shingo Omura，LY Corporation AI 基础设施首席架构师
- Kenta Tada，CNCF 终端用户技术咨询委员会成员、eBPF Foundation 理事会成员
- Kenji Tagashira，Fsas Technologies Inc 高级经理

## 参加首次 Meetup 并投稿议题！

**为庆祝 SIG 成立，我们诚邀你参加首次 Meetup**，主题是 ***“Let's Get Started with the CNCJ AI Infra SIG — Where Are We Today?”***

我们会一起梳理云原生 AI 基础设施的当前图景，讨论 Kubernetes、CNCF 以及更广泛开源生态里的最新进展。

- **日期**：2026 年 10 月 1 日
- **时间**：18:00–21:00 JST
- **地点**：Garden Terrace 纪尾井町 17F 研讨室（提供直播）
- **注册费用**：免费
- **链接**：<https://ocgroups.dev/cncf/group/bqd97by/event/7fu3gfg>
- **CfS 截止**：2026 年 8 月 28 日

**讲者征集**：我们也很想听来自 AI 基础设施、平台与开源项目的实践者、研究者和贡献者的分享。如果你有经验、见解或正在成形的新想法，欢迎提交一个 session 提案或 lightning talk。

## 参与方式

CNCJ AI Infra SIG 对任何对云原生 AI 基础设施感兴趣的人开放——从工程师、平台建设者到研究者、运维人员和开源贡献者。

参与方式有很多：

- 🎤 **提交演讲提案**，分享你的经验、见解或踩过的坑。
  - **链接**：<https://ocgroups.dev/cncf/group/bqd97by/event/7fu3gfg>（截止：2026 年 8 月 28 日）
- 🙋 **参加首次及后续 Meetup**，与其他实践者建立联系。
- 🤝 **为社区做贡献**：参与讨论、协作与知识分享。
- 🌐 **关注 CNCJ**，获取 AI Infra SIG 后续活动与其他云原生活动的消息：
  - 社区 Group：<https://ocgroups.dev/cncf/group/bqd97by>
  - X：@CloudNativeComm
  - LinkedIn：<https://www.linkedin.com/groups/14517684/>

无论你是在生产环境跑 AI 工作负载、在向上游项目贡献、在探索新技术，还是刚刚起步，我们都欢迎你加入。

**期待看到你的提案，也期待在 CNCJ AI Infra SIG 社区见到你！**

---

## 总结

- **规模与节奏**：一次 SIG 成立公告，落点是很具体的两件事——10 月 1 日的首场 Meetup 和 8 月 28 日截止的讲者征集。
- **问题定义**：文章把 AI 基础设施的难点归结为「工作负载假设变了」：从无状态、CPU/内存导向，变成 GPU 强依赖、分布式编排、流量与扩缩容特征不可预测。
- **技术范围**：调度（DRA / Kueue / Workload-Aware Scheduling）、编排（JobSet / LWS / KubeRay）、部署（KServe / llm-d / Dynamo / AIBrix）、网络（Gateway API Inference Extension / kgateway / Envoy AI Gateway）、agent 基础设施、AI Conformance 六层并列，说明 AI Infra 不是单个项目能覆盖的。
- **组织边界**：SIG 挂在 CNCF 日本 chapter 下，但刻意把 PyTorch Foundation、Agentic AI Foundation 纳入协作对象——AI 基础设施的标准化本来就跨基金会。
- **适用边界**：这是社区公告，不涉及技术方案或性能数据；真正可操作的信息是活动时间、投稿形式和参与入口。
- 一句话：日本社区把「AI 工作负载需要什么样的 K8s」当成一个需要长期共建的议题，而不是一次性的分享会。

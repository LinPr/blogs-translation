# 在 OSS Summit Korea 2025 上探索 AI、可观测性与社区

> 原文标题：Exploring AI, observability and community at OSS Summit Korea 2025
> 原文链接：https://www.cncf.io/blog/2025/12/09/exploring-ai-observability-and-community-at-oss-summit-korea-2025/
> 发布日期：2025-12-09

---

## 核心要点

- 这是**韩国历史上首届 Open Source Summit**，与 OpenSearchCon、OpenSSF Day 同期在首尔举办。
- 全场最集中的议题是 AI：从总统府 AI 与未来规划高级秘书的政策视角，到企业 OSPO 治理，再到 MCP Server、Google ADK、AI 搜索的工程实践。
- 可观测性方向的代表场次是「Who Ate My Resources? Trace LLM Performance in Real Time With OTel」，用 OTel 追 LLM 的实时性能。
- AI 供应链安全被单独拎出来讨论：Model-Spec 与 KitOps 试图给「未标准化的模型制品」补上标准化与签名。
- LFX Mentorship Showcase 上出现了 Karmada controller-manager 测试覆盖率提升与 Harbor satellite（边缘侧镜像仓库）两个项目。
- 作者给出的三条参会建议：用 Sched 提前排程、主动和讲者/maintainer 搭话、持续参与本地 CNCF 社区。

## 导读

这是一篇参会者的现场记录，而不是会议官方总结，所以它保留了官方通稿里通常没有的东西：哪些场次真的值得听、见到 Linus Torvalds 本人的感受、以及首尔这座城市和它的食物。作者 Akash Jaiswal 是 Oracle 的软件工程师、GSoC 出身，他的视角更接近「第一次去海外参加 Linux Foundation 大会的年轻贡献者」。文章前半部分是场次清单（可以直接当资料索引收藏），中间是几条主题观察与 LFX Mentorship 的项目案例，最后落到给首次参会者的实操建议。如果你正在考虑要不要自费或申请赞助去一次 OSS Summit，这篇能帮你判断投入产出。

---

参加在首尔举办的 OpenSearchCon、OpenSSF Day 和 Open Source Summit 是一次非常难忘的经历，尤其是因为这还是**韩国首次举办 Open Source Summit**。

我此前在印度参加过两届 KubeCon（包括在海得拉巴与 Kubecon 同期举办的 Open Source Summit），但在另一个国家体验 Linux Foundation 的会议，带来了完全不同的视角。感谢 Linux Foundation 赞助我，让这趟行程成为可能。

## 重点场次

这些活动塞满了有洞见的分享。以下是我参加过的、比较有意思的几场演讲，主要集中在 AI、可观测性与 LLM 性能上。幻灯片与录像可以通过官方活动链接和 YouTube 找到。

**主题演讲**：Linus Torvalds（Linux 与 Git 的创造者）与 Dirk Hohndel（Verizon 开源项目办公室负责人）对谈 [链接](https://osskorea2025.sched.com/event/296rv/keynote-linus-torvalds-creator-of-linux-git-in-conversation-with-dirk-hohndel-head-of-the-open-source-program-office-verizon)

**教程：用 FastMCP 构建自定义 MCP Server，并用 Google ADK 集成 AI Agent** – Mehmet Hilmi Emel（Acedemand）[链接](https://osskorea2025.sched.com/event/2B77V/tutorial-building-custom-mcp-servers-with-fastmcp-and-integrating-ai-agents-using-google-adk-mehmet-hilmi-emel-acedemand)

**Who Ate My Resources? Trace LLM Performance in Real Time With OTel** – Aditya Soni（Forrester Research）与 Seema Saharan（Autodesk）

**Beyond Keywords: Building an AI-Powered Search That Reads Your Mind** – Prashant Agrawal（Amazon Web Services）

**From Telemetry to Insight: Building AI-Powered Observability Pipelines with OpenSearch** – Neel Shah（Middleware）[链接](https://opensearchconkorea2025.sched.com/event/28cdT/from-telemetry-to-insight-building-ai-powered-observability-pipelines-with-opensearch-neel-shah-middleware)

**Standardizing the Unstandardized: Securing AI Supply Chain With Model-Spec and Kitops** – Prasanth Baskar（8gears）[链接](https://openssfcdk2025.sched.com/event/28HHa/standardizing-the-unstandardized-securing-ai-supply-chain-with-model-spec-and-kitops-prasanth-baskar-8gears)

**活动日程与资源**，完整日程与细节可以在这里找到：

- [Open Source Summit Korea 日程](https://osskorea2025.sched.com/)
- [OpenSSF Day 日程](https://openssfcdk2025.sched.com/)
- [OpenSearchCon Korea 日程](https://opensearchconkorea2025.sched.com/)

## 我的关键收获

### AI——贯穿始终的主题

2025 年确实像是 AI 之年。与当下技术领域的整体气氛一致，围绕 AI 及其相关技术的演讲与场次数不胜数。

**Jung-Woo Ha** 的主题演讲真正改变了我对这个领域的看法。作为韩国总统府 AI 与未来规划高级秘书，他提供了一个罕见的政策制定者视角：国家层面如何为大规模 AI 采用做准备，涵盖负责任的 AI、基础设施就绪度与国家研究战略。

来自 Dynatrace 的 **David Hirsch** 讲了 OSPO（Open Source Program Office），以及企业如何在大规模上治理开源。

来自 Microsoft 的 **Jay Lee** 分享了他们如何基于开源构建并运营。直接从身处这个生态的人口中听到这些，让人更清楚大型组织如何在保持内部可靠性与安全性的同时，与社区驱动的项目协作。

能参加这些活动、直接从那些真正在开发和部署当今技术图景中许多工具的人身上学习，我觉得很幸运。

### 见到 Linus Torvalds 与其他领袖

这次活动对我个人而言的一大亮点，是亲眼见到了 Linux 与 Git 的创造者 Linus Torvalds。此前我只在书籍、访谈和邮件列表讨论中接触过他的观点，现场听他讲话是完全不同的体验。那是难忘的一刻。

我还遇到了 CNCF Ambassador **Hoon Jo**，以及 GitMesh 的创造者 **Ryan Madubala**——他在社区里非常活跃，尤其是在 LFX DT 方向。能和这两位交流很愉快，我们聊了很多关于韩国技术文化的话题。

### Linux 导师制展示

LFX Mentorship Showcase 是给 LFX Mentorship 项目结业学员展示其在学期内完成工作的机会。

现场有一个专门的展台，陈列了几个令人印象深刻的项目，包括 **Prasanth** 与 **Anuj Agarwal** 的工作。Anuj 做的是增强 Karmada controller-manager 与调度测试覆盖率（[LFX 2024 TERM 3](https://github.com/karmada-io/karmada/issues/5470)），Prasanth 则参与了 [Harbor satellite](https://github.com/container-registry/harbor-satellite) 项目——在边缘侧部署与管理容器镜像仓库。

作为一个曾经参与 LFX 与 GSoC 生态的人，看到新贡献者站出来、承担责任、并为大型开源项目做出实质性贡献，感觉很好。

> 💡 **译注**：为什么 LFX Mentorship 这类项目在 CNCF 生态里被反复强调？因为开源项目真正的瓶颈往往不是代码量，而是「有人愿意长期维护」。导师制用一笔小额津贴把「新人第一次提交」和「maintainer 有空带人」这两件稀缺的事对上，产出的是贡献者而不是 PR 数量——上面这两个项目里，测试覆盖率与边缘仓库都属于「不显眼但没人做就出事」的基础工作，正好适合作为新人的切入点。

### 社交与周边

这类活动最好的部分是社交。第一天我就遇到了来自印度的讲者 Neel Shah 与 Aditya Soni。我还认识了许多常驻韩国的开发者与研究者，聊了很多韩国与印度技术领域的差异。

当然，没有周边的技术会议是不完整的！各个展台会通过完成测验之类的任务送出不错的物品，包括 T 恤、帽子和包。我第一次拿到**润唇膏和护手霜**作为周边——绝对是目前为止我收藏里最出乎意料、也最有趣的补充。

### 首尔：城市、文化与食物

首尔是我去过的最美的城市之一。它把现代基础设施与保存完好的传统魅力和古迹出色地融合在一起。食物当然也极其多样：从街边摊到本地餐馆，每一样都有自己的味道和故事。无论是韩式烤肉、烘焙点心，还是便利店里的速食，种类多到没有尽头，也确实令人难忘。

会议结束后，我们第三天用来探索这座城市、逛本地市场，并为自己和印度的朋友们采购。这是结束这趟旅程的完美方式。

### 给首次参会者的建议

第一次参加这种高强度活动可能会让人不知所措，但稍微做些规划，就能把体验做足。以下是我觉得有效的几条建议：

#### 📌 聪明地规划日程

查看会议日程，把最感兴趣的场次标出来。像 [Open Source Summit](https://events.linuxfoundation.org/open-source-summit-north-america/) 或 [KubeCon + CloudNativeCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 这样大规模的会议场次极多，不提前规划很容易错过。Linux Foundation 与 CNCF 都在 Sched 应用上提供日程，你可以轻松收藏感兴趣的场次，并随时查看自己的安排。

#### 🤝 主动社交

愿意认识新朋友、参与讨论很关键，社交是参加这类活动最有回报的部分之一。

去和讲者、maintainer 交流，他们中很多人是自己领域里世界级的专家。向他们提问、寻求建议、从他们的经验里学习。你会惊讶于大多数开源贡献者有多么平易近人。

### 🌱 持续参与本地社区

你所在的[本地 CNCF](https://community.cncf.io) 或开源社区，是通往更大型活动的绝佳入口。参加 meetup、在力所能及的地方贡献、帮助新人，并保持与生态的连接。

本地参与往往会打开通往全球协作与机会的大门。

### 最后的想法

从场次到人再到文化，这整段经历让我重新想起自己为什么热爱开源。这个社区充满了热情、友善且极其有才华的人，他们想要一起构建、学习和分享。

### 关于我

我是 Akash Jaiswal，在 Oracle 担任云与 DevOps 方向的软件工程师。工作之外，我热衷于为开源做贡献、参加社区活动并演讲，以及旅行。

我曾是 Kubeflow 的 GSoC 2025 贡献者、CC Extractor 的 GSoC 2022 贡献者，此后一直活跃在 KubeFlow、Volcano、K8s 等 CNCF 项目中。

---

## 总结

- **AI 已经吞掉了会议议程的主舞台**：从政策、治理到工程实践，OS Summit 的 AI 议题不再是「展望」，而是具体的 MCP Server、ADK 集成与模型供应链签名。
- **可观测性的新战场是 LLM 本身**：用 OTel 追踪 LLM 的实时性能，意味着 token 消耗、首字延迟、流式响应这些指标需要被纳入既有观测体系。
- **AI 供应链安全正在补标准化的课**：Model-Spec 与 KitOps 想解决的是「模型制品没有 OCI 那样的分发与签名规范」这个缺口。
- **新人入场路径是清晰的**：LFX Mentorship 这类项目把测试覆盖率、边缘仓库等基础工作开放给新贡献者，是可持续的贡献者培养方式。
- **线下会议的价值仍然集中在走廊**：场次可以看录像，但和 maintainer、其他地区的开发者当面聊，是录像替代不了的。
- **参会本身可以很省**：Sched 排程 + 本地社区预热 + 主动搭话，是投入产出比最高的三件事。

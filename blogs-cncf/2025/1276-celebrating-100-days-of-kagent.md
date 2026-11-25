# kagent 的第一个一百天：从内部工具到 CNCF Sandbox

> 原文标题：Celebrating 100 Days of Kagent
> 原文链接：https://www.cncf.io/blog/2025/08/19/celebrating-100-days-of-kagent/
> 发布日期：2025-08-19
> 原文作者：Lin Sun

---

## 核心要点

- kagent 于 **2025 年 3 月 17 日**首次公开，第 100 天时已被 CNCF 接纳为 **Sandbox 项目**，定位从「解决自家客户问题的工具」转为**声明式 Agentic AI 框架**。
- 100 天内拿到 **100 位贡献者**（其中 **85% 以上来自 Solo.io 之外**）和 **1000+ GitHub stars**，贡献者榜前三为 **@eitanya、@peterj、@sbx03**。
- 早期用户已在**生产环境**使用它，场景横跨 A2A + kgateway 对话式运维、Argo MCP server 集成、家庭实验室、AI 可靠性工程、Discord agent、GCP Terraform agent。
- 项目在 100 天内走完了 KubeCon EU 2025 主题演讲首秀、GOSIM AI Paris、KCD Texas、伦敦 DevOps Meetup、KubeCon China、OpenSSF 日本社区、Open Source Summit NA 的巡回。
- 除云原生运维外，kagent 的 knowledge-based agent 能对任意文档（内部 wiki、runbook、软件手册）做推理，把结构化与非结构化知识变成可对话的接口。

## 导读

这是一篇项目百日的阶段性复盘，作者 Lin Sun 是 Solo.io 的开源 VP，也是 kagent 的主要推动者之一。文章回答的问题是：一个 2025 年 3 月才露面的 agent 框架，凭什么在 100 天里进入 CNCF Sandbox、攒到 100 位贡献者和 1000+ stars？答案由四块构成——社区数据、真实用户案例、全球会议巡回，以及一个超出原始设计边界的用途（把任意文档变成可对话的知识）。对评估「Agentic AI 在 Kubernetes 上到底有没有落地场景」的读者，这篇提供的是早期采用者的场景清单，而不是性能或架构数据。

---

2025 年 3 月 17 日，我们第一次[介绍 kagent](https://techstrong.ai/agentic-ai/solo-ios-kagent-brings-agentic-ai-to-cloud-native-operations/) 时，抱的是一个挺大胆的想法：把 agentic AI 带进云原生，让平台工程师和 DevOps 工程师用 AI agent 去解决真实的运维难题。

100 天过去，今天我们庆祝一个重要的里程碑：**kagent 项目的第 100 天**！🎉 感谢每一位参与这段旅程的人！🚀

## 被 CNCF 接纳为 Sandbox 项目

最初它只是用来应对我们自己客户难题的一个工具，如今已经长成了一个活跃的开源项目。kagent 现在是 **CNCF Sandbox 项目**，并正在演进为一个强大的**声明式 agentic AI 框架**——让志同道合的工程师能够在 Kubernetes 上运行 AI agent，自动化复杂运维，理顺故障排查流程。

来源：[LinkedIn 帖子](https://www.linkedin.com/posts/pjausovec_kagent-has-been-accepted-as-a-cncf-sandbox-activity-7331347027777216512-9VC_)

## 🌟 100 位贡献者、1000+ GitHub stars

仅仅 100 天，kagent 就撞上了两个相当亮眼的数字：
🚀 [**100 位贡献者**](https://kagent.devstats.cncf.io/d/66/developer-activity-counts-by-companies?orgId=1)，其中 **85% 以上来自 Solo.io 之外**；⭐ **1000+ GitHub stars**，来自我们了不起的社区！

我们一直在通过 **GitHub、Discord、每周社区会议、直播**和**贡献者聚焦（Contributor Spotlights）**与贡献者保持连接。对每一位探索过、支持过、贡献过 kagent 的人，我们非常感激。

特别致敬我们的 **top 20 贡献者**，并特别感谢 **top 3**：
**@eitanya、@peterj、@sbx03** —— 我们深深感谢你们的投入与影响！🙌

来源：https://kagent.devstats.cncf.io/d/66/developer-activity-counts-by-companies?orgId=1

> 💡 **译注**：这里引用的 devstats 面板是 CNCF 给每个托管项目配的贡献者统计入口，按公司维度聚合提交量。它之所以值得单独看一眼，是因为「100 位贡献者」这个数字本身很容易靠内部人堆出来，而「85% 来自 Solo.io 之外」才说明项目真的吸引了外部工程师——在公司主导的开源项目里，这个比例通常比 star 数更能反映项目是否走出了母体。

## 为 kagent 站台的用户

过去 100 天里，早期采用者的用法之巧妙让我们不断惊讶——包括在**生产环境**里的使用。在**社交媒体、社区会议**以及其他各种场合，用户不只是试一试，他们是在创造。💡

下面只是社区把 kagent 用起来的几个例子：

### 用 kagent、A2A、kgateway 等与基础设施对话

来源：[LinkedIn 帖子](https://www.linkedin.com/feed/update/urn:li:activity:7331020451076308993)

### 把 kagent 与 Argo MCP server 集成

来源：[LinkedIn 帖子](https://www.linkedin.com/posts/christophermatcham_exploring-argocds-new-mcp-server-with-kagent-activity-7326612299459321856-ucyq?utm_source=share&utm_medium=member_desktop&rcm=ACoAAABLihcBuozqLyftNtauegAdN2-QszsmqQQ)

### 把 kagent 与家庭实验室和 MCP server 集成

### Dmytrp Rashko 推文配图

来源：[LinkedIn 帖子](https://www.linkedin.com/feed/update/urn:li:activity:7327684658475712515)

### 用 kagent 做 AI 可靠性工程

来源：[LinkedIn 帖子](https://www.linkedin.com/feed/update/urn:li:activity:7328046281916841985)

### 用 kagent 快速交付：A2A agent 接 Discord

来源：[LinkedIn 帖子](https://www.linkedin.com/feed/update/urn:li:activity:7340382418895368193)

### 跑在 kagent 上的 GCP Terraform agent

来源：[LinkedIn 帖子](https://www.linkedin.com/posts/huzefa-hamdard_terraform-gcp-kubernetes-activity-7331957646113067010-7F7I?utm_source=share&utm_medium=member_desktop&rcm=ACoAAABLihcBuozqLyftNtauegAdN2-QszsmqQQ)

> 💡 **译注**：这一段的信息密度不在文字里，而在这些案例的组合中。注意它们没有任何一个在讲「让 agent 帮我写 YAML」，全部是把 agent 接到**已有的运维接口**上——A2A 负责 agent 之间通信、MCP server 负责给 agent 提供工具能力、kgateway 负责把请求落到集群。这也解释了为什么这批案例看起来都很「碎」：agent 框架真正的价值是把现成的 API 与工具串成一次对话，而不是自己再造一套控制面。

## 🌍 kagent 走向世界

短短 100 天，kagent 已经在全球舞台上留下了痕迹。我们把这套 agentic AI 的设想带到了世界上一些最有分量的会议，分享我们的信念：kagent 是 agentic AI 未来的一块关键积木。

### 📢 KubeCon + CloudNativeCon EU 2025

一切从这里开始——kagent 的首次公开发布，以及我们打算把它捐给 CNCF 的意向，就是在 Idit Levine 和 Keith Babo 第二天的主题演讲里宣布的。之后 Christian Posta 在 KubeCon + CloudNativeCon EU 的 demo theater 做了一场实况演示，展示 kagent 跑起来的样子。🚀

### 🇫🇷 GOSIM AI Paris 2025

Eitan Yarmush 在巴黎登台，用一个挑战性问题让在场的人重新思考开源 agent 技术栈该长什么样——答案就是 kagent。可以看[录像](https://www.youtube.com/watch?v=4uus0zf6OUQ)，非常值得一看。

### 🤠 KCD Texas 2025

kagent 出现在 KCD Texas 的主题演讲里，Chris Aniszczyk 把它和 Headlamp、AI model pack、Dapr agent 一起讲。之后我也做了一场 kagent 的实况演示，让它帮我处理 Istio ambient 相关的运维操作。

来源：[LinkedIn 帖子](https://www.linkedin.com/feed/update/urn:li:activity:7328804002693820419)

### 🇬🇧 伦敦 DevOps Meetup，2025 年 5 月

Denys Vasyliev 分享了他如何用 kagent 处理自己写的 Kubernetes 自定义控制器和 MCP server。

来源：[LinkedIn 帖子](https://www.linkedin.com/posts/activity-7331419530239315968-fJ7j?utm_source=share&utm_medium=member_desktop&rcm=ACoAAABLihcBuozqLyftNtauegAdN2-QszsmqQQ)

### 🇨🇳 KubeCon + CloudNativeCon China 2025

对 kagent 的热情跨过了大洋，我们把它带给了中国的云原生社区。

来源：[LinkedIn 帖子](https://www.linkedin.com/feed/update/urn:li:activity:7339255065632731136)

### 🇯🇵 OpenSSF 社区——日本

我与日本的 open source 安全社区做了交流，探讨 agentic AI 如何参与塑造云原生用户、OpenSSF 以及更广泛开源生态的未来。我也做了一场 kagent 的实况演示，展示 agentic AI 未来可能带来的影响。

### 🇺🇸 Open Source Summit NA

在一个完全没计划过的瞬间，我一边用 Kubernetes、Argo 和 Istio 搭生成式 AI 应用，一边实况演示 kagent——当时正要排查我刚犯下的一个 Git 错误！😅

kagent 在台上像个搭子一样给提示、帮我实时恢复，这种感觉非常好。这是 agentic AI 既强大又实用的一次很好的示范。

## 走出云原生运维

kagent 最初是为解决云原生运维的难题而设计的，但看到用户把它用到远超这个范围的地方，我们很兴奋。

得益于它的 knowledge-based agent，kagent 可以用来与任意类型的文档交互并做推理——不只是 Kubernetes manifest 或基础设施日志。从内部 wiki、runbook，到软件手册、新人上手指南，kagent 正在证明自己是一个有力的工具：把结构化与非结构化的知识，变成一段简单对话就能取用的东西。

## **🎉** 收尾

对每一位给 kagent 仓库点过 star、贡献过代码、提过 issue、参与过讨论，或者只是帮忙传播过消息的人——**谢谢你们**成为这个社区不可或缺的一部分！我们非常期待继续一起成长、一起建设。

*我们为能在 CNCF 社区内协作、与 kagent 一起塑造 agentic AI 的未来而自豪。*

---

*想加入 kagent 社区？项目在 [kagent.dev](https://kagent.dev)，欢迎在 [GitHub](https://github.com/kagent-dev/kagent) 上给我们 star，也欢迎加入我们的 [Discord](https://discord.gg/Fu3k65f2k3) 或每周社区会议。无论你是想搭第一个 AI agent，还是想为框架本身做贡献，我们都欢迎你上船。*

---

## 总结

- **百日的实质进展是「归属」而非「功能」**：进入 CNCF Sandbox 意味着项目从某家公司的产品转向中立的社区资产，这比某个新特性更能决定它后续能吸引谁。
- **贡献者结构比 star 数更值得看**：100 位贡献者、85% 来自 Solo.io 之外，说明早期吸引力成立；但这也只是第一个 100 天，长期要看核心维护者是否随用户增长同步扩充。
- **落地场景集中在「把已有接口串成对话」**：A2A、MCP server、kgateway、Argo 这些组合的共同点是复用现成控制面，而不是让 agent 自己接管集群。
- **生产使用与实验性使用在这篇里没有被区分**：文章说「包括生产环境」，但没有给出规模、故障率或回滚案例，评估采纳风险时需要自己补齐这部分。
- **knowledge-based agent 是超出原设计的那条支线**：它把 runbook、内部 wiki 变成可对话的知识源，这件工作与「运维自动化」的技术栈其实相当不同，值得单独观察。

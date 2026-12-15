# 构建实时 AI：旧金山 AWS MCP Hackathon 现场回顾

> 原文标题：Building Real‑Time AI: Highlights from the AWS MCP Hackathon in San Francisco
> 原文链接：https://clickhouse.com/blog/aws-mcp-hackathon-san-francisco
> 发布日期：2025-11-19
> 原文作者：Zoe Steinkamp

---

## 核心要点

- ClickHouse 赞助了旧金山 **AWS MCP Hackathon**，为期两天，参赛者构建能推理、能自动化、能对**流式数据**采取行动的 agent。
- 参赛项目的技术栈高频组合是：**ClickHouse** 作为实时分析底座，外挂 **Temporal**、**AWS Bedrock**、**Confluent Kafka**、**Slack** 和 **React**。
- 第一名 **Ad Optimizer Agent** 用 Confluent Kafka 把事件流送入 ClickHouse 算特征，实时预测广告出价；团队选择 ClickHouse 而非批处理方案，就是要毫秒级聚合与 join。
- 第二名 **AI Ops Agent** 是一个「AI 事故指挥官」：Temporal 负责持久化编排与重试，Bedrock 做根因分析，ClickHouse 存事故时间线、prompt/response 与指标，Slack 发摘要。
- **GlucoTrack** 项目用 **OhioT1DM** 数据集模拟血糖波动，早期跨时间窗口的趋势图会卡顿，全面迁到 ClickHouse 并调优 schema 与查询后恢复亚秒级看板。
- 三个项目共同点：事件流进 ClickHouse 算特征 → agent 实时行动；Temporal 补齐 LLM 调用的重试与幂等；把 prompt、trace、指标落库让模型行为可解释。

## 导读

这是一篇 hackathon 现场回顾，但它的价值不在「谁拿了第一」，而在三支队伍不约而同走出的同一条技术路线：Kafka 式的流式事件先进 ClickHouse 做特征计算与低延迟查询，再由 agent 读取新鲜信号触发动作（调价、发事故摘要、更新血糖看板）。文章逐个拆解了第一名的广告出价 agent、第二名的 AI 事故指挥官和 GlucoTrack 血糖预测工具，说明了各自「为什么用 ClickHouse」。读完之后你能看到实时 AI 应用在工程上真正的瓶颈在哪——不是模型，而是特征能不能在秒级内被查出来。

---

## 摘要

- 参赛者做出了能对**实时数据**采取行动的**下一代 AI agent** 原型——广告技术、AI 运维和数字健康方向最亮眼。

- **ClickHouse** 在这些技术栈中充当实时分析底座，常与 **Temporal**、**AWS Bedrock**、**Confluent Kafka**、**Slack** 和 **React** 组合使用。

- 下面是**三个项目特写**：它们做了什么、为什么重要，以及 ClickHouse 在其中起了什么作用。

## 我们为什么到场

我们很自豪能赞助旧金山的 **AWS MCP Hackathon**——两天高强度的开发，开发者与 AI 爱好者一起构建能推理、能自动化、能对**流式数据**采取行动的 agent。这场活动很好地展示了 **ClickHouse** 如何支撑实时可观测性、低延迟预测，以及产品界面里「感觉是瞬间」的分析体验。

在本文剩下的部分里，我们会重点介绍三个项目，它们展示了当 AI agent 能即时访问实时数据时能做到什么——从广告出价到事故响应，再到医疗健康监测。

## 第一名：广告优化 agent（Ad Optimizer Agent）

**他们做了什么：** 一个实时 agent，根据时序广告信号预测**广告出价**。

**怎么实现的：** **Confluent Kafka** 把事件流送入 ClickHouse 做特征计算；agent 对新鲜信号作出反应并更新出价。

**为什么用 ClickHouse：** 对流式数据做毫秒级聚合与 join，让模型特征可以即时查询。相比面向批处理的方案，团队更青睐 ClickHouse，因为它能在热数据上做**低延迟、可扩展**的分析。

**了解更多：** [https://devpost.com/software/rokko-the-ad-optimizer-agent](https://devpost.com/software/rokko-the-ad-optimizer-agent)

## 第二名：AI 运维 agent（AI Ops Agent）

**他们做了什么：** 一个「**AI 事故指挥官**」，在 API 或模型失效时保障可靠性。

**架构速览：**

- **Temporal** 负责持久化编排、重试与降级
- 调用 **AWS Bedrock** 做事故分析与根因解释
- **ClickHouse** 存储事故时间线、prompt/response 与指标，供事后复盘（post-mortem）
- **Slack** 用于发布简洁的摘要与行动计划

**团队在 hackathon 上的复盘：**

- **灵感来源：** 用 ChatGPT 做头脑风暴

- **做法：** 先把核心闭环快速跑通，再公开迭代

- **挑战：** 在只做出一部分的情况下，还要把完整愿景讲清楚

- **建议：** 「**先装作能行，直到真的能行**——你怎么讲故事很重要」

**了解更多：** [https://devpost.com/software/incidentlogica](https://devpost.com/software/incidentlogica)

![](https://clickhouse.com/uploads/image4_f1b628041c.jpg)

![](https://clickhouse.com/uploads/image3_7ca3b4c411.jpg)

![](https://clickhouse.com/uploads/image2_c9bef921cf.png)

![](https://clickhouse.com/uploads/image1_1fbc6fc3d6.png)

## 特写：GlucoTrack 预测 agent

**想法：** 管理 1 型糖尿病很难。团队使用 **OhioT1DM** 数据集模拟**血糖峰值、进餐和日常模式**，然后提供一个能**监测并预测**未来血糖趋势的工具，把预防性建议与实时统计结合起来。

**构建方式：**

- 用 AWS Bedrock + Temporal 做一个合成血糖峰值生成器

- 一个 AI agent，用于分析模式、模拟进餐带来的影响

- 面向终端用户的实时看板 + 聊天机器人

- ClickHouse 作为底座，负责时序数据的摄入，并为 React UI 提供亚秒级查询

**最难的部分（以及解法）：**

早期跨时间窗口的趋势图会出现延迟。全面迁到 ClickHouse（并调优 schema 与查询）之后，看板恢复了顺滑与低延迟——即使在有负载的情况下也一样。

**下一步：**

在匿名化的真实世界数据上做评估，并引入多模态信号（把活动数据与进餐日志同血糖数据放在一起），做出更聪明的预测模型。

**给未来参赛者的建议：**

挑一个你真正关心的问题，选一套能让你快速推进的技术，避免过度设计，把核心闭环优化到极致。伟大的团队做出伟大的 hack。

> 「我们可以在流式血糖数据上跑很重的查询，仍然拿到即时响应的看板，这让我们的项目感觉像一个真实产品，而不是一个 demo。」——*GlucoTrack 团队*

> 💡 **译注**：三个项目反复出现的模式是「事件流 → 特征 → 动作」，而不只是「调用一次大模型」。原因在于 agent 要「实时行动」，就必须让模型在毫秒到秒级拿到最新的聚合特征（当前出价的滑动窗口、过去 5 分钟的异常率、最近一次血糖变化趋势）；如果特征要靠离线批处理产出，agent 看到的就是几分钟甚至几小时前的世界，动作注定滞后。这也是为什么 ClickHouse 在这类项目里承担的是「特征存储 + 低延迟查询引擎」双重角色，而 Temporal 承担的是「让多步 LLM 调用在超时、失败之后还能接着跑完」——LLM 调用本身就慢且不稳定，光靠 try/catch 是撑不住生产语义的。

---

## **各队做法的共同点**

- **流式 → 特征 → 动作：** 事件流（通常经由 **Kafka**）落进 ClickHouse，团队在那里计算特征，再喂给**实时行动**的 agent。

- **编排很重要：** **Temporal** 给了 LLM 工作流可靠性的「超能力」（重试、降级、幂等）。

- **可用在产品里的 UX：** React 看板从 ClickHouse 读数据，让分析**感觉是瞬时的**，即使在演示过程中也一样。

- **默认带上可观测性：** 把 prompt、trace 和指标存下来，让**解释模型行为**和快速迭代变得容易。

---

## **致谢**

非常感谢 **AWS**、各位组织者，以及每一位提交、演示并分享经验的开发者。我们很期待赞助更多 AI hackathon，也期待与那些想继续推动**实时、数据驱动的 agent** 边界的团队合作。

AWS Hackathon 展现了流式数据、AI 与实时分析交汇处的创新潜力。ClickHouse 很高兴未来参与更多 AI hackathon，并正在积极寻找愿意合作打造下一代实时、数据驱动方案的伙伴。

ClickHouse 很期待在全世界更深入地参与 hackathon，我们相信自身的易用性和可扩展性让 ClickHouse 成为 hackathon 场景里理想的技术选择。

## 总结

- **活动性质**：这是 ClickHouse 赞助的开发者活动报道，不是技术方案文；价值在于看清「实时数据 + agent」在真实项目里怎么组合。
- **技术栈规律**：获奖项目的共同结构是「流式摄入（Kafka）→ 实时分析（ClickHouse）→ 编排与推理（Temporal / Bedrock）→ 行动（Slack / API）」，ClickHouse 只负责其中最需要低延迟的那一段。
- **选型理由**：Ad Optimizer 团队放弃批处理，是因为出价决策要在毫秒内基于最新事件算特征——这类「边到边」的延迟要求，批处理架构天然做不到。
- **适用边界**：hackathon 项目普遍是 demo 级，没有生产负载与成本约束；要据此评估工程可行性，还需要看 PoC 数据。
- **延伸**：想了解 agent 场景下的 ClickHouse 用法，可参考文中提到的 agent skills 文档。

# ClickHouse 扩大与 AWS 的战略合作，签署超 15 亿美元协议以扩展统一的企业 AI 数据栈

> 原文标题：ClickHouse expands AWS strategic collaboration with a $1.5 billion-plus agreement to scale its unified enterprise AI data stack
> 原文链接：https://clickhouse.com/blog/clickhouse-expands-aws-strategic-collaboration-scale-unified-enterprise-ai-data-stack
> 发布日期：2026-11-23
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 与 AWS 签署新的五年战略合作协议（SCA），框架内 ClickHouse 将在 AWS 上投入超过 **15 亿美元**的软件、服务与解决方案。
- AWS 提供的上市（go-to-market）资金上限提升到 2024 年 12 月那份协议的 **4 倍**，用于概念验证与迁移项目。
- ClickHouse Cloud 2022 年在 AWS 上线，目前全球客户 **超过 5000 家**；自 2024 年 12 月首份 SCA 以来，AWS 上的客户数翻了 **两番**，并持有 **7 项 AWS Competency**。
- 集成方向是把 ClickHouse Cloud 接到 **Amazon Bedrock、Bedrock AgentCore 和 Amazon Quick**，让 AWS 上构建的 AI agent 通过 **MCP** 查询实时 ClickHouse 数据。
- 工程重心放在 agentic 负载：用 Langfuse 做 agent 可观测性与评测、用 ClickHouse Managed Postgres 存事务状态与 agent 记忆、用 ClickHouse Security 做 AI 辅助的安全运营。
- ClickHouse Cloud on AWS 继续默认跑在 **AWS Graviton** 上，并向更多 region 与部署形态扩展。

## 导读

这是一份新闻稿：ClickHouse 把与 AWS 的合作从 2024 年 12 月的首份 SCA 升级为一份五年、金额超 15 亿美元的框架协议。它真正值得读的地方不在金额，而在钱的用途——上市基金翻四倍去补贴迁移，工程资源押在 agent 工作负载上，产品侧则把 MCP、Bedrock、Quick 串成一条「agent 直接查实时数据」的链路。读完你会清楚 ClickHouse 在 AWS 上的定位：不再是单纯的分析引擎，而是把事务、可观测性、安全、AI 工程都收进同一个底座。

---

_一份五年期协议为 ClickHouse 在 AWS 上投入超过 15 亿美元的潜在软件、服务与解决方案建立了框架，并加大对客户迁移、集成与上市项目的投入。_

**旧金山 — 2026 年 11 月 23 日** — 领先的 AI 数据平台 ClickHouse 今日宣布，与 Amazon Web Services（AWS）扩大为期五年的战略合作协议（Strategic Collaboration Agreement，SCA），帮助企业在 AWS 上构建、观测并保护其 AI 应用。该协议为 ClickHouse 在 AWS 上扩展其统一的企业 AI 数据栈建立了框架，投入规模超过 15 亿美元，用于支持客户迁移、为构建在 AWS 上的 agent 提供技术集成，以及推动企业采用的相关举措。

ClickHouse Cloud 构建在 AWS 之上，于 2022 年推出，目前服务全球 5000 多家客户。自 2024 年 12 月与 AWS 签署首份 SCA 以来，ClickHouse 在 AWS 上的客户数量已翻了两番，目前持有[七项 AWS Competency](https://clickhouse.com/partners/aws)。

「从 ClickHouse Cloud 发布那天起，AWS 就是它的基础，2024 年 12 月的协议给了我们扩大合作的结构，」ClickHouse 首席执行官 Aaron Katz 表示。「自那以后，我们在 AWS 上的增长超出了自己的预估。客户正从实时分析扩展到事务、数据仓库、可观测性、安全和 AI 工程，他们希望这些工作负载跑在一个开放、可组合的底座上，让开发者和 AI agent 能在一处构建、观测并保护应用。这份扩展协议将帮助客户迁移工作负载，把实时分析和 AI 投入生产——从欺诈检测到改善流媒体体验——让他们在需求增长时依然能高效运行应用。」

「企业正把 AI agent 从试点推向生产，而这些 agent 需要快速访问实时业务数据，」AWS Marketplace 与合作伙伴服务副总裁 Matt Yanchyshyn 表示。「通过这份扩展协议，ClickHouse 正在 AWS 上投入其统一的企业 AI 数据栈。这给客户提供了更多方式来现代化其数据基础设施，把 ClickHouse 数据连接到他们在 AWS 上构建的 agent，并让这些 agent 在整个业务范围内发挥作用。」

## 扩展协议包含哪些内容

扩展协议允许 AWS 提供的上市资金达到 2024 年 12 月协议水平的四倍，用于支持概念验证与迁移项目——把分析、数据仓库、可观测性和安全工作负载从遗留系统迁移到 AWS 上的 ClickHouse Cloud。ClickHouse 将深化 ClickHouse Cloud 与 Amazon Bedrock、Amazon Bedrock AgentCore 以及 Amazon Quick 的集成，使构建在 AWS 上的 AI agent 能够通过 Model Context Protocol（MCP）查询实时的 ClickHouse 数据。ClickHouse 还会把这项工作延伸到后续新发布的 AWS 服务上。在 AWS 上，ClickHouse 将把工程能力集中于 agentic 工作负载，包括用 Langfuse 做 agent 可观测性与评测、在 ClickHouse Managed Postgres 中为 agent 提供事务状态与记忆、以及在 ClickHouse Security 中实现 AI 辅助的安全运营。AWS 上的 ClickHouse Cloud 将继续默认运行在 AWS Graviton 上，并扩展到更多 AWS region 与部署形态。

## 面向企业 AI 的扩展平台

11 月 9 日，ClickHouse [宣布](https://clickhouse.com/blog/announcing-clickhouse-platform-largest-expansion)了一次重大的平台扩展，把传统上彼此孤立的系统统一起来，以支撑 agentic-ready 的企业数据基础设施。ClickHouse Managed Postgres 把事务数据带入平台；ClickHouse Observability 把日志与链路追踪带进来；ClickHouse Security 则增加了安全遥测。ClickHouse 于今年 1 月收购的开源 AI 工程平台 Langfuse，新增了一个 AI Gateway，用于对模型使用情况做可见性与管控，并为 AI 应用和 agent 提供企业级就绪的追踪、评测与监控。所有这一切都与 ClickHouse 的分析引擎跑在同一个开放、可组合的底座上，因此开发者与他们部署的 agent 可以在同一处构建、观测并保护数据密集型应用。

ClickHouse Managed Postgres 已在 AWS 上的 ClickHouse Cloud 中正式可用（GA），ClickHouse Observability 处于公开 beta，ClickHouse Security 处于私有预览。11 月 9 日，ClickHouse 还宣布收购了分支原生（branch-native）的 Postgres 公司 Xata，这将为 Managed Postgres 带来即时数据库分支与 scale-to-zero 环境。

ClickHouse 的 remote MCP server 可连接 [Amazon Quick](https://aws.amazon.com/blogs/apn/how-clickhouse-powers-real-time-ai-agents-on-amazon-quick/)，用户因此能用自然语言查询实时的 ClickHouse 数据。Langfuse 与 Amazon Bedrock 集成，且 [ClickHouse Cloud 已在 AWS Marketplace 上架](https://aws.amazon.com/marketplace/pp/prodview-p4gwofrqpkltu)。

客户已经在扩展他们使用 AWS 上 ClickHouse Cloud 的方式。「对 Sony LIV 来说，更快的可见性直接转化为更好的观众体验和更高的平台可靠性。ClickHouse 已成为我们实时分析与可观测性现代化之旅中的基础层，」Sony LIV 平台工程副总裁 Vaibhav Gupta 表示。「随着 ClickHouse 与 AWS 扩大合作，我们期待进一步创新，借助 AWS 服务与集成支持，服务我们下一代大规模 OTT 流媒体运营。」

ClickHouse 将参加 11 月 30 日至 12 月 4 日在拉斯维加斯举行的 AWS re:Invent；[预约会谈](https://clickhouse.com/campaigns/aws-reinvent-2026#user-content-request-a-meeting)或到 **706 号展位**找我们。

> 💡 **译注**：新闻稿里最容易被忽略的一句是「go-to-market funding up to four times」。在云厂商的 SCA 体系里，这类资金通常不是给厂商的现金，而是用于抵扣联合营销、概念验证资源、迁移人力的额度——它决定了销售能不能免费替客户跑一个 POC。把它放大四倍，本质上是把「客户决策成本」这一环从销售流程里买掉一部分，这比单纯宣布投资额更能解释为什么迁移类客户会加速签约。

## 关于 ClickHouse

ClickHouse 是企业为最严苛工作负载所信赖的数据平台。从实时分析与事务，到数据仓库、可观测性、安全和 AI 工程，ClickHouse 在开放、可组合的底座上汇集了多种专为此目的打造的技术，帮助组织在规模化时获得更高的性能与成本效率。

媒体联系：[press@clickhouse.com](press@clickhouse.com)

---

## 总结

- **这是框架而非现金**：15 亿美元是五年内「潜在」的软件、服务与解决方案投入上限，具体落地取决于客户项目与采购节奏，不宜当成已签收入。
- **资金杠杆在迁移端**：上市基金提升到上一份协议的 4 倍，指向的是把分析、数仓、可观测性、安全负载从遗留系统搬到 ClickHouse Cloud 的 POC 与迁移项目。
- **技术主线是 MCP**：Bedrock、Bedrock AgentCore、Amazon Quick 三条集成都汇到同一个能力上——让 AWS 上的 agent 用 MCP 直接查实时数据，省掉中间同步层。
- **产品组合已超出分析引擎**：Managed Postgres（事务与 agent 记忆）、Observability（日志与链路）、Security（安全遥测）、Langfuse（AI 工程与 AI Gateway）共同构成「统一 AI 数据栈」。
- **落地状态要分清**：Managed Postgres 已 GA，Observability 是公开 beta，Security 是私有预览——采购评估时不能按「全部可用」来规划。

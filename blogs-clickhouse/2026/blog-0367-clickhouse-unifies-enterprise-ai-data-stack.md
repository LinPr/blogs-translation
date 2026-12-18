# ClickHouse 通过扩展平台统一企业 AI 数据栈

> 原文标题：ClickHouse Unifies Enterprise AI Data Stack with Launch of Expanded Platform
> 原文链接：https://clickhouse.com/blog/clickhouse-unifies-enterprise-ai-data-stack
> 发布日期：2026-11-13
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 客户数已超 **5,000 家**，本次平台扩展把事务数据库、可观测性、安全与 AI 工程合并到同一个开放可组合的基础之上。
- 收购 agent 原生的 Postgres 公司 **Xata**，为开发者与 AI agent 提供按需创建隔离、类生产数据环境的能力。
- 四条产品线同时铺开：**ClickHouse Managed Postgres** 正式可用、**ClickHouse Observability** 公测、**ClickHouse Security** 私有预览（基于 9 月收购的 RunReveal）、**Langfuse AI Gateway** 公测。
- 驱动因素是 AI agent 改变了应用访问数据的方式——产生不可预测的查询突发，放大碎片化数据栈的成本与复杂度。
- Mercado Libre 在 ClickHouse 上每分钟处理 **4 亿条 span**，查询快 **75 倍**，压缩率约 **89%**。

## 导读

这是一份平台级扩展的发布公告，回答的是「当 AI agent 成为数据的主要消费者，企业数据基础设施该长什么样」。ClickHouse 的答案是把原本分属不同系统的四类负载——事务（Postgres）、可观测性、安全遥测、AI 工程——收进同一个可组合底座，并用收购 Xata 补上「给 agent 一份可以随便折腾的隔离数据副本」这块短板。文中给出了客户规模、各能力的可用状态（GA / 公测 / 私有预览），以及 Mercado Libre 的量化收益。读完后你能判断这套整合对自家数据栈意味着什么，以及哪些能力现在就能用、哪些还要排队。

---

**旧金山 — 2026 年 11 月 9 日 —** [ClickHouse](https://clickhouse.com/)，面向 AI 的领先数据平台，今天宣布一次重大平台扩展：在 AI agent 把企业数据基础设施推向极限之际，把过去彼此孤立的系统统一起来。ClickHouse 同时宣布已收购 agent 原生的 Postgres 公司 Xata，使开发者与 AI agent 能够按需获得隔离的、类生产的数据环境。这些更新把事务数据库、可观测性、网络安全与 AI 工程整合进一个可组合的平台，以简化那些正被不断膨胀的 AI 成本与复杂度困扰的企业的运维。

这次扩展的背景是：AI agent 正在[改变](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0360157)应用与数据交互的方式——它们在多个系统之间探索与迭代时，会产生不可预测的查询突发。当企业大规模部署 agent 时，这类更密集、更多变的负载有可能压垮碎片化的数据基础设施并成倍放大成本，因此迫切需要能够更高效地处理海量查询的系统。

为应对这些需求，ClickHouse 正围绕如今处于企业 AI 基础设施中心的四类负载进行扩展。ClickHouse Managed Postgres 把事务数据带上平台；基于 9 月收购 RunReveal 所得技术构建的 ClickHouse Observability 与 ClickHouse Security，把日志、trace 与安全遥测一并带上来；而 1 月收购的开源 AI 工程平台 Langfuse 则新增了 AI Gateway，让组织能够看清并控制 AI 模型在其应用中的使用方式。所有这一切都运行在与 ClickHouse 分析引擎相同的开放可组合底座上，因此开发者及其部署的 agent 可以在同一个地方构建、观测并保护数据密集型应用，同时具备规模化运行所需的成本效率。

支撑扩展后 ClickHouse 平台中 Managed Postgres 产品的，是收购 Xata 带来的强大新能力。新功能将使开发者能够即时分支（branch）与克隆数据库，为开发与测试创建隔离的 Postgres 环境，同时也为面向 AI agent 的专属层（tier）打下基础。

包括 DoorDash、Ramp、Meta、Tesla、Cisco 与 Visa 在内的企业依赖 ClickHouse 承载其规模化数据密集型负载。[Mercado Libre](https://clickhouse.com/blog/mercado-libre-observability-on-clickhouse-cloud)——拉丁美洲领先的电商与金融科技平台——在 ClickHouse 上每分钟处理 4 亿条 span 用于可观测性，查询快 75 倍、压缩率约 89%，显著降低了其基础设施成本。其他客户也在把负载整合到这个平台上，其中之一是[Physical Intelligence](https://www.pi.website/)，它正把通用人工智能带入物理世界。

> "构建机器人基础模型意味着要理解数十亿条标注与遥测记录，"Physical Intelligence 工程师 Karan Dhabalia 表示。"我们从用 ClickHouse 做可观测性起步，随后扩展到实时分析、Postgres 以及用 Langfuse 做 AI 开发。这个共享底座简化了运维，也帮助我们的研究者训练出更好的模型。随着 ClickHouse Security 进入私有预览，我们很高兴看到平台继续成长。"

ClickHouse Managed Postgres 今天在 ClickHouse Cloud 中正式可用。ClickHouse Observability 处于公测阶段，ClickHouse Security 处于私有预览阶段、需申请访问。开源版 Langfuse AI Gateway 今天进入公测。来自 Xata 的数据库即时分支、克隆与缩容到零（scale-to-zero）环境，以及面向 AI agent 的专属层，都是 ClickHouse Managed Postgres 的后续计划。想进一步了解今天的发布，请阅读[完整文章](https://clickhouse.com/blog/announcing-clickhouse-platform-largest-expansion)。

> 💡 **译注**：为什么「给 agent 一份隔离的数据库副本」会成为产品能力而不是运维细节？因为 AI agent 的典型行为是反复试错——它会生成并执行查询、改 schema、批量写入测试数据，甚至跑坏索引。如果这些动作都发生在生产库上，代价不可接受；如果每次都要 DBA 手工拉一份快照，agent 的迭代速度就被人工流程卡死。Xata 的即时分支把这件事变成 API 调用（类似 git branch 之于代码），这才是「为 agent 设计的数据层」与「为人类设计的数据库」的实质差别。

### 关于 ClickHouse

ClickHouse 是企业为最苛刻负载所信赖的数据平台。从实时分析与事务处理，到数据仓库、可观测性、安全与 AI 工程，ClickHouse 把多种专用技术汇集在一个开放可组合的底座上，帮助组织在规模化场景中获得更高性能与成本效率。

### 媒体联系

press@clickhouse.com

## 总结

- **主线是「合并」而非「新增单点功能」**：事务、可观测性、安全、AI 工程四类负载收敛到同一底座，价值在于省掉系统间的数据搬运与重复运维，而不是某一项能力突然变强。
- **可用状态要分清**：Managed Postgres 已 GA，Observability 在公测，Security 仍是需要申请的私有预览，Langfuse AI Gateway 公测；生产选型时后两者只能做 PoC。
- **Xata 收购解决的是 agent 的数据环境问题**：即时分支、克隆、scale-to-zero 目前仍是「计划中的能力」，别把它当成已交付功能来规划架构。
- **量化收益的参考点是 Mercado Libre**：每分钟 4 亿 span、查询快 75 倍、压缩约 89%——这是可观测性负载在高写入速率下的典型收益区间，迁移评估时可以拿它做量级校准。
- **一句话**：ClickHouse 在把「AI agent 需要频繁试错」这一行为特征，转化成平台侧的数据隔离与成本控制能力。


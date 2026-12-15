# ClickHouse Security 进入私有预览：构建在 RunReveal 之上

> 原文标题：Introducing ClickHouse Security in private preview, built on RunReveal
> 原文链接：https://clickhouse.com/blog/introducing-clickhouse-security-agentic-siem
> 发布日期：2026-11-09
> 原文作者：Evan Johnson

---

## 核心要点

- [ClickHouse Security](http://clickhouse.com/security) 进入私有预览（Private Preview），定位是**面向下一个十年规模**的 agentic SIEM，是 RunReveal 与 ClickHouse Cloud 的整合形态。
- 开通方式是把已有的 ClickHouse Cloud service 变成安全数据平台：选中服务、初始化 schema 与 view，随后即可接数据源、跑 agent、做威胁检测，不额外部署一套系统。
- 开箱接入 **100+** 云、身份与 SaaS 数据源并做归一化，内置管道在落库前完成过滤、路由与富化，因此不需要单独买一层 pipeline。
- 检测既可托管（开箱覆盖常见威胁），也可自写：调度式 SQL 或流式 Sigma 规则，用 CLI 以代码方式管理（export / test / sync / dry run）。
- 预览期间 **不额外收费**，只按所用 ClickHouse Cloud 的计算与存储按标准价计费，需接受 ClickHouse Security Cloud Preview Addendum。
- 关键变化：RunReveal 客户未来将**不再提供多租户 ClickHouse 集群**选项，会逐步迁移到各自独立的 ClickHouse service。

## 导读

这篇文章宣布的是 ClickHouse 在安全赛道上的一次产品化：把 9 月并入的 RunReveal 团队所做的 agentic SIEM，直接长在 ClickHouse Cloud 的 service 之上。它的核心主张并不是「又一个 SIEM」，而是「安全数据不该再被运到另一个孤岛」——数据、登录、计费都沿用你已有的 ClickHouse Cloud，agent 通过 MCP server、API、CLI 和 Slack bot 接入。文中交代了开通路径、三大功能块（agent、接入、检测）、为什么放在 ClickHouse 上跑，以及对既有 RunReveal 客户的迁移安排。

---

今天我们宣布 ClickHouse Security 进入私有预览。[ClickHouse Security](http://clickhouse.com/security) 是一个为下一个十年的规模而打造的 agentic SIEM，也是 RunReveal 与 ClickHouse Cloud 之间的整合产品。

自[九月合并](https://clickhouse.com/blog/clickhouse-welcomes-runreveal)以来，RunReveal 团队一直在快速推进与 ClickHouse Cloud 的集成。我们的目标是让 ClickHouse Cloud 成为企业安全数据最容易部署、性能最好的地方，并提供 AI agent 防御现代环境所需的接口。

如需申请 ClickHouse Security 私有预览的访问权限，[请填写这里的表单](http://clickhouse.com/security#request-access)。

## ClickHouse Security 私有预览上手指南 {#getting_started}

获得私有预览批准后，客户将使用自己的 ClickHouse Cloud 账号登录 ClickHouse Security。你会看到自己已有的 ClickHouse service 已经预填在我们的仪表盘里。

Schema、view 以及所有「电池」都已就位，足以把你的 ClickHouse service 变成一个功能完整的安全数据平台。搭建过程只需要选定你要部署 ClickHouse Security 的 ClickHouse service、初始化 schema，就这些！随后你就能按照 [RunReveal 文档](http://docs.runreveal.com/)的说明接入数据源、运行 agent、检测威胁。

### ClickHouse Security 如何工作

ClickHouse Security 把 ClickHouse Cloud 的一个 service 变成开箱即用的 agentic SIEM，用的是搭建时在你选定 service 上初始化出来的 schema 与 view。

* **让 agent 干活**：agent 是平台的一部分，不是附加件。借助 ClickHouse Security 内的 AI 能力，安全工程师可以创建用于告警分诊、检测调优与生成、威胁狩猎等工作的 agent。团队成员可以通过 AI 对话用自然语言追问，而不必写传统查询。想走得更远的安全团队可以用自己选的 LLM，通过 MCP server、API、CLI 和 Slack bot 构建自己的 agentic 工作流。
* **快速把数据接进来**：一方集成可通过 100 多个云、身份与 SaaS 数据源连接，并把数据以归一化形式带入。内置管道在数据存储之前就完成过滤、路由与富化，因此没有需要单独采购或运维的 pipeline 层。
* **检测可选内置，也可自建**：托管检测从第一天起就覆盖常见威胁。你也可以把检测写成调度式 SQL 或流式 Sigma 规则，并用 CLI 以代码方式管理它们（export、test、sync、dry run）。每一条 finding 都会保存匹配到的日志、MITRE ATT&CK 映射、风险评分，以及触发它的规则。

[演示视频（YouTube）](https://www.youtube.com/embed/_qnyZ7Ytag8)

### 为什么跑在 ClickHouse 上

ClickHouse Security 坐落在为「今天遥测数据长什么样」而构建的数据库之上：持续的高吞吐摄入、以年为单位的保留期，以及必须让分析员在看屏幕的那一刻就返回的调查查询。ClickHouse 的列式存储与压缩让大量日志的长期保留变得可负担，其并行查询执行让搜索在数据增长时依然快速，因此团队不必在「留着数据」和「搜得动数据」之间二选一。

SIEM 通常意味着又多一个需要把数据送过去的孤岛。如果你已经在用 ClickHouse，ClickHouse Security 就是你所熟悉平台的延伸。它运行在你自己的 ClickHouse Cloud service 上，使用你的 ClickHouse Cloud 登录方式，因此没有一套要额外喂数据的系统，也没有一个要额外管理的登录。

> 「构建机器人基础模型意味着要理解数十亿条标注与遥测记录，」Physical Intelligence 的工程师 Karan Dhabalia 说。「我们最初为了可观测性选择 ClickHouse，随后扩展到实时分析、Postgres，以及用 Langfuse 做 AI 开发。这个共享底座简化了运维，也帮助我们的研究员做出更好的模型。现在 ClickHouse Security 进入私有预览，我们很期待看到这个平台继续成长。」

预览期间，ClickHouse Security **免费提供**，你只需按标准 ClickHouse Cloud 价格支付 service 所用的计算与存储。参与预览需要接受 [ClickHouse Security Cloud Preview Addendum](https://clickhouse.com/legal/clickHouse-security-cloud-preview-addendum)。ClickHouse Security 的定价将在正式可用（general availability）时确定。

> 💡 **译注**：为什么「不额外收费、只付底层 service 的钱」是一个有分量的承诺？传统 SIEM 的账单结构是「按摄入量 GB/天 + 保留时长」叠加，于是安全团队最常见的操作是**少收数据**——把日志采样掉、把保留期砍到 30 天，而这恰好会在真正的入侵调查中要命。把收费收敛到底层列式存储的算力与容量，等价于把「多留数据」的边际成本压到接近存储价格，产品的激励方向才和「别丢证据」一致。

## RunReveal 会怎样？ {#whats_happening_with_runreveal}

RunReveal 从公司成立的第一天起就建在 ClickHouse 上。这意味着在我们继续用已经建好的技术栈服务客户时，不存在棘手的迁移，也不存在重大的「偷梁换柱」。ClickHouse Security 还是同一个 RunReveal 团队，只是多了资源，并与 ClickHouse Cloud 有了更紧密的集成。

作为这项工作的一部分，我们更新了 RunReveal 以使用 ClickHouse Cloud 认证，现在把它连接到一个已有的 ClickHouse service 只需要点几下。这是 ClickHouse Security 的新模式，也是既有 RunReveal SaaS 客户未来的部署模式。

RunReveal 产品中唯一一处关键变化是：未来客户将不再有使用 RunReveal 多租户 ClickHouse 集群的选项。在接下来的几个月里，我们计划与客户一起，把他们及其数据迁移到各自独立的 ClickHouse service。

## 安全数据的统一平台，为跟上 AI 的节奏而建 {#one_platform_for_security_data}

我们在接下来几个月有一条激进的路线图。以下是我们的重点：

* **更多部署区域**，让 ClickHouse Security 能在你的 ClickHouse service 所在的任何地方一起运行。
* **更多能力**，优先级由客户需求决定。我们的团队始终致力于与客户极其紧密地合作，确保为其安全数据提供最强大、最灵活的平台。
* **agent 驱动的安全**：我们的客户通过 agent 驱动其检测与响应项目，我们正在让这种体验变得更好。检测的繁复编写、威胁狩猎、事件响应，这些是 agent 的活，不是 SOC 分析师的活。

等我们接近正式可用时，会分享更多内容。

---

## 立即上手

想看看 ClickHouse 在你自己数据上的表现？几分钟内就能上手 ClickHouse Cloud，并获得 $300 免费额度。

[立即注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-2982-get-started-today-sign-up&utm_blogctaid=2982)

---

## 总结

- **产品形态**：ClickHouse Security 不是一个独立部署的 SaaS，而是把已有的 ClickHouse Cloud service「就地改造」成 agentic SIEM——schema 与 view 由平台初始化，登录与计费沿用 ClickHouse Cloud。
- **agent 是一等公民**：告警分诊、检测生成与调优、威胁狩猎都可以交给平台内的 agent；想自建工作流的团队可以从 MCP server、API、CLI、Slack bot 四个入口接入自己的 LLM。
- **检测可托管也可自写**：托管检测覆盖常见威胁；自写支持调度式 SQL 与流式 Sigma 规则，并能用 CLI 做 export / test / sync / dry run，把检测规则当代码管理。
- **为什么选 ClickHouse**：安全负载的特征是持续高吞吐、以年计的保留期、以及调查时必须即时返回——列式压缩负责「留得起」，并行执行负责「搜得动」。
- **责任边界**：预览期免费但需要接受附加条款，正式定价待 GA；同时 RunReveal 多租户集群将退场，老客户需要规划一次数据迁移。
- **容易误读的一点**：文中的「今日起私有预览」不等于人人可用，访问仍需申请审批。

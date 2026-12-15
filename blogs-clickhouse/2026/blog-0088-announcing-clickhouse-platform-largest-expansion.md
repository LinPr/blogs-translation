# ClickHouse 迄今规模最大的一次平台扩展

> 原文标题：The largest expansion of ClickHouse yet
> 原文链接：https://clickhouse.com/blog/announcing-clickhouse-platform-largest-expansion
> 发布日期：2026-11-09
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 同时发布四项新能力，覆盖交易、可观测性、安全与 AI 工程，是自 ClickHouse Cloud 推出以来最大的一次平台扩展；公司目前服务超过 5,000 家客户，包括 DoorDash、Ramp、Meta、Tesla、Cisco 和 Visa。
- **ClickHouse Managed Postgres 正式可用（GA）**，同时收购 agent-native Postgres 公司 [Xata](https://xata.io/)，用于加速 instant branching、cloning 与 scale-to-zero 的路线图。
- **ClickHouse Observability 进入 public beta**：通过 OpenTelemetry 摄取日志、指标、链路与会话数据，不再为了控成本而采样、丢数据或激进过期。
- **ClickHouse Security 进入 private preview**：基于 9 月收购 RunReveal 的技术构建 agentic SIEM，内置 100+ 云/身份/SaaS 数据源接入，AI Agent 是平台的一部分而非插件。
- **Langfuse AI Gateway 进入 public beta**：开源网关，用 Rust 编写，零代码改动即可追踪 AI 用量与成本；Langfuse 有 35k+ GitHub stars、每月 90M+ 包下载，Fortune 50 中 21 家在用。
- 四个产品都落在同一套开放、可组合的基础之上：Postgres 管交易、ClickHouse Observability 管监控、ClickHouse Security 管威胁检测、Langfuse 管 AI 工程。

## 导读

这篇博文是 ClickHouse 的一次平台级发布，一口气把四个方向的产品摆上台面：交易、可观测性、安全、AI 工程。它的叙事主线不是「又加了一个功能」，而是「AI 改变了数据基础设施的负载形状」——应用和 Agent 产生更多查询、更多数据、更不可预测的负载，因此每个系统都得在性能和规模上重新抬高标准。文章逐个介绍四项发布的关键事实（GA/beta/preview 阶段、底层技术来源、客户案例），最后用 Clay、Mercado Libre、Physical Intelligence 三家客户的具体数字说明这些能力已经在生产里跑起来了。读完你能清楚知道每项发布现在处于什么阶段、能解决什么问题，以及为什么 ClickHouse 认为「开放、可组合的基础」是应对 AI 负载的答案。

---

今天，我们宣布 ClickHouse 平台自 ClickHouse Cloud 推出以来规模最大的一次扩展，在交易、可观测性、安全和 AI 工程四个方向上引入新能力。

ClickHouse 现在服务超过 5,000 家客户，包括 DoorDash、Ramp、Meta、Tesla、Cisco 和 Visa。它最初是一个开源分析型数据库，如今已经成长为全球一些最苛刻数据负载的基础。现在，我们把一系列专门构建的产品聚到一起，帮助开发者用 ClickHouse 为人熟知的性能、规模和成本效率来构建、观测和保护现代应用。

今天的发布包括：

- [**ClickHouse Managed Postgres 正式可用，以及收购 Xata**](https://clickhouse.com/blog/managed-postgres-ga-xata-acquisition)：一套全托管、高性能的 PostgreSQL 服务，具备低延迟的原生 ClickHouse 集成。收购 agent-native Postgres 公司 [Xata](https://xata.io/) 将加速我们的路线图，为开发者和 AI Agent 带来 instant branching、cloning 和 scale-to-zero 环境。
- [**ClickHouse Observability 进入 public beta**](https://clickhouse.com/blog/announcing-clickhouse-observability)：全托管可观测性方案，让团队在不牺牲数据保真度的前提下摄取、保留和调查高吞吐遥测。
- [**ClickHouse Security 进入 private preview**](https://clickhouse.com/blog/introducing-clickhouse-security-agentic-siem)：一套 agentic SIEM，建立在收购 RunReveal 获得的技术之上，把大规模安全数据管理与 AI 驱动的调查结合起来。
- [**Langfuse AI Gateway 进入 public beta**](https://langfuse.com/gateway)：一套开源网关，让平台团队和财务团队对 AI 的使用、性能和成本有更好的可见性与控制力。

AI 正在从根本上改变对数据基础设施的要求。应用和 Agent 产生更多查询、更多数据，负载也越来越不可预测，每个系统的性能与规模标准都被抬高了。从交易与分析，到可观测性、安全与 AI 工程，开发者需要的是专门构建、能在不增加复杂度和成本的前提下满足这些要求的技术。我们扩展 ClickHouse，就是为了把这些能力汇聚到一个开放、可组合、以性能、规模和成本效率为目标构建的基础之上。

## 构建：ClickHouse Managed Postgres 正式可用，Xata 收购加速其 agentic 路线图

[ClickHouse Managed Postgres 现已在 ClickHouse Cloud 中正式可用](https://clickhouse.com/blog/managed-postgres-ga-xata-acquisition)，它把现代应用所需的两块基石放在一起：PostgreSQL 负责交易，ClickHouse 负责实时分析。两者结合，为需要同时具备事务与分析能力的数据密集型应用提供了有力的地基，而不必自己去维护一套集成基础设施。

ClickHouse Managed Postgres 构建在 NVMe 存储之上，是一套全托管、高性能的 PostgreSQL 数据库，具备到 ClickHouse 的原生 change data capture（CDC），以亚秒级延迟持续复制数据。`pg_clickhouse` 扩展还允许开发者通过标准 PostgreSQL 接口查询 ClickHouse 里的分析数据。该服务包含高可用与自动备份。

收购 Xata 加速了 ClickHouse Managed Postgres 的路线图，带来 instant database branching 与 cloning 的技术，以及弹性的 scale-to-zero 环境。这些能力将让开发者能为开发和测试创建隔离的 Postgres 环境，同时也为面向 AI Agent 的专用层打下基础，支持 agent sandboxing、agent memory 以及其他 agent-first 负载。

在这个基础之上，客户已经看到了把事务与分析负载放在一起的好处。AI 驱动的 go-to-market 平台 Clay 正在用 ClickHouse Managed Postgres 大规模支撑其下一代平台。

> "ClickHouse Managed Postgres 和 WALShadow 让 Clay 对数据库有了全新的思考方式。NVMe 的原始速度加上到 ClickHouse 的低延迟复制，让我们能构建高吞吐、具备大规模实时可见性的运营系统，为客户解锁了过去根本不可能有的体验。我们目前正在用它大规模支撑下一代平台，也很期待接下来的发展！"
>
> —— Graham Cantor-Cooke，Clay Inc. 首席工程师

> 💡 **译注**：为什么交易库和分析库要「贴」在一起，而不是各买一套再加一条 ETL？关键在于 CDC 的延迟数量级。传统做法是按小时或按天批量同步，业务上看到的「实时看板」其实是昨天的数据；而基于 WAL 的 CDC 把延迟压到亚秒级，运营系统才能在写入发生的那一刻就查到自己刚写的行。Clay 那段引语里的 WALShadow 就是这套机制的名字——它把 Postgres 的 WAL 直接喂给 ClickHouse，省掉了中间那条既难维护又容易积压的管道。这也是为什么收购 Xata 被写进「构建」这条线：branching 和 scale-to-zero 解决的是「环境怎么快速造出来」，而 CDC 解决的是「数据怎么实时流过去」，两者合起来才构成完整的开发闭环。

## 观测：推出 ClickHouse Observability，现已进入 public beta

今天，我们[在 public beta 中推出 ClickHouse Observability](https://clickhouse.com/blog/announcing-clickhouse-observability)，把一套全托管可观测性方案带到 ClickHouse Cloud 上。

ClickHouse Cloud 今天已经在支撑苛刻的可观测性负载，靠的是它快速、低成本地摄取、存储和查询大体积数据的能力，从而让工程师更快定位问题，并解锁 agentic SRE 负载。

ClickHouse Observability 把这套经过验证的架构变成全托管的云服务。团队可以通过 OpenTelemetry 摄取日志、指标、链路和会话数据，规模化地调查遥测，并把全保真、高基数的数据保留更久，而不必接受过去那种成本上的取舍——那种取舍逼着组织去采样、丢数据或激进过期，结果既造成盲区，也让 SRE Agent 无法定位问题根因。

随着基础设施和应用变得愈发复杂（包括那些由 AI Agent 驱动的部分），工程师需要理解模型、工具、服务和基础设施之间的行为。ClickHouse Observability 提供应用与基础设施的可见性，而 Langfuse 帮助团队追踪、评估和改进 AI 模型与 Agent。

底层架构已经在大规模场景下得到验证。拉丁美洲领先的电商与金融科技平台 Mercado Libre 使用 ClickHouse 做可观测性，每分钟处理约 4 亿个 span，查询快 75 倍、压缩率约 89%，显著提升了基础设施效率。

[阅读 Mercado Libre 的案例](https://clickhouse.com/blog/mercado-libre-observability-on-clickhouse-cloud)

## 安全：ClickHouse Security 进入 private preview，把 agentic SIEM 带到 ClickHouse Cloud

我们还[推出 ClickHouse Security](https://clickhouse.com/blog/introducing-clickhouse-security-agentic-siem)，现已进入 private preview，为 ClickHouse 平台带来一套 agentic 安全信息与事件管理（SIEM）方案。

ClickHouse Security 构建在我们 9 月收购 RunReveal 获得的技术之上，把 ClickHouse 的分析性能与规模同安全领域专用的数据集成、检测规则和 AI 驱动调查结合起来。

安全团队面对的数据比以往任何时候都多：云审计日志、身份事件、终端遥测。传统 SIEM 不是为这种数据体量设计的，也不是为 AI 正在改变的安全运营方式设计的。结果是大多数安全团队还在跟基础的数据问题较劲，而他们的安全运营十多年来没有实质演进。现在进入 private preview 的 ClickHouse Security，是为下一个十年的规模而构建的 agentic SIEM。

Agent 是平台的一部分，不是外挂。原生 AI Agent 分诊告警、查询底层日志，并把发现和推理写回案件，它们用的是安全团队同一份归一化数据。安全团队也可以通过原生 AI 对话用自然语言做调查，追问一个告警的细节，而不用写传统查询。想走得更远的团队可以用自己选的 LLM 构建 agentic 工作流，用于威胁狩猎、检测覆盖度分析等场景。

底层的数据管理工作也是内建的。ClickHouse Security 建立在 RunReveal 的技术之上并与 ClickHouse Cloud 集成，跑在为大体量、低延迟负载而构建的数据库上。它通过一方集成接入一百多个云、身份和 SaaS 数据源，数据到达时已经归一化、可直接用于调查。内置管道在日志落库前完成过滤、路由和富化，因此不需要另外购买或运维一个独立的管道层。托管检测规则和自定义的 detection-as-code 从第一天就覆盖常见威胁。

对已经在跑 ClickHouse 的团队来说，安全数据现在可以和可观测性数据、分析数据放在一起，而不必再复制进一个独立的 SIEM。

## AI 工程：Langfuse 发布开源 AI Gateway，让团队看清并控制用量与支出

今天，Langfuse 发布其新的[开源 AI Gateway（public beta）](https://langfuse.com/gateway)，让开发者对 AI 的使用和支出有更好的可见性与控制力。

Langfuse 是 ClickHouse 今年 1 月收购的开源 AI 工程平台，也是这一领域采用最广的项目之一，拥有 35k+ GitHub stars、每月 90M+ 包下载。Fortune 50 中有 21 家的团队，以及 Merck、Ramp、Hugging Face、Canva 等领先的 AI 原生企业，都在用 Langfuse 追踪、评估和改进 AI 应用与 Agent。

随着 AI 应用和编码 Agent 在组织里扩散，很多团队并不清楚：哪些模型在被使用、被谁使用、用于什么目的、花了多少钱。

开发者、平台团队和财务团队需要看清模型请求、token 消耗、成本、输出质量，以及 Agent 如何与模型和工具交互。

传统上，要采集这些信息，就得给应用加埋点，把 tracing 库直接集成进应用代码。

新的 Langfuse AI Gateway 让这件事简单得多。

把模型请求路由经过 Langfuse AI Gateway，组织就能在没有代码改动的情况下自动追踪 AI 的用量与成本。这让上手 AI 可观测性变得更容易，也更容易用上评估和改进 AI 应用与 Agent 的更广泛能力。

Langfuse AI Gateway 用 Rust 构建以保证高性能与可靠性，可自托管，也可在 Langfuse Cloud 上使用。

## 面向数据密集型应用的一套开放、可组合的基础

这些发布标志着 ClickHouse 演进中的重要一步：把开发者构建、观测和保护现代应用所需的技术，汇聚到一个高性能、开放、可组合的基础之上。

每个新产品解决一个明确的需求：Postgres 负责交易，ClickHouse Observability 负责应用与基础设施监控，ClickHouse Security 负责威胁检测与调查，Langfuse 负责 AI 工程、并且现在有了用于管理模型可见性与用量的 AI Gateway。

客户已经在多个负载上扩大 ClickHouse 的使用范围。[Physical Intelligence](https://www.pi.website/) 就是其中之一，它正在把通用 AI 带进物理世界。

> "构建机器人基础模型意味着要理解数十亿条标注和遥测记录，"Physical Intelligence 工程师 Karan Dhabalia 说。"我们从 ClickHouse 做可观测性开始，随后扩展到实时分析、Postgres，以及用 Langfuse 做 AI 开发。这个共享的基础简化了运维，也帮助我们的研究员开发更好的模型。现在 ClickHouse Security 进入 private preview，我们很期待看到平台继续成长。"
>
> —— Karan Dhabalia，Physical Intelligence 工程师

随着 AI Agent 驱动更密集、更不可预测的数据负载，我们会继续投入那些帮助开发者大规模构建、观测和保护应用的技术。

而随着 Xata 加入 ClickHouse，我们正在把这个基础延伸向一个未来：AI Agent 能自行开通数据库环境、开发和测试应用，并更自主地与数据交互。

## 开始使用

- ClickHouse Managed Postgres：已在 ClickHouse Cloud 正式可用。[开始使用](https://console.clickhouse.cloud/signUp?intent=pg&loc=postgres-managed-by-clickhouse-hero)
- ClickHouse Observability：public beta 可用。[试用 beta](https://console.clickhouse.cloud/signUp?intent=o11y&loc=blog-cta-2921-try-clickhouse-observability-now-in-public-beta-sign-up)
- ClickHouse Security：private preview 可用。[申请访问](https://clickhouse.com/security#request-access)
- Langfuse AI Gateway：public beta 可用。[了解 Gateway](https://langfuse.com/blog/introducing-gateway)

---

## 总结

- **一次发布四条产品线**：Managed Postgres（GA）、ClickHouse Observability（public beta）、ClickHouse Security（private preview）、Langfuse AI Gateway（public beta）。四条线各有明确分工，共用同一套开放、可组合的基础。
- **收购补齐能力缺口**：Xata 带来 branching/cloning 与 scale-to-zero，指向「Agent 自己开数据库」；RunReveal 带来安全领域的数据集成、检测规则与归一化管道。两者都不是从零自研。
- **性能数字是可以拿去对标的锚点**：Mercado Libre 每分钟约 4 亿 span、查询快 75 倍、压缩率约 89%；Langfuse 35k+ stars、每月 90M+ 下载、Fortune 50 中 21 家在用；ClickHouse 客户超过 5,000 家。
- **阶段差异要看清**：只有 Managed Postgres 是 GA，可以放心上生产；Observability 与 Langfuse AI Gateway 是 public beta；ClickHouse Security 还是 private preview，需要申请访问。
- **容易被标题带过的一点**：这一轮的重点不是「功能变多」，而是负载形状变了——AI Agent 带来的查询密度和不可预测性，让「按资源计价」和「按容量计费」这类模型开始变得不合适，这也是 Observability 改按量计费、AI Gateway 强调零代码追踪的背景。
- **一句话概括**：ClickHouse 想做的不是四个独立产品，而是一套能让交易数据、遥测数据、安全数据和 AI 调用记录彼此 join 的底座——这也是它反复强调「开放、可组合」的原因。

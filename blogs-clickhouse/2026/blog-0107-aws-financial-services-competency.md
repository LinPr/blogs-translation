# ClickHouse 获得 AWS Financial Services Competency 认证

> 原文标题：ClickHouse achieves AWS Financial Services Competency
> 原文链接：https://clickhouse.com/blog/aws-financial-services-competency
> 发布日期：2026-06-12
> 原文作者：Aditya Chidurala

---

## 核心要点

- ClickHouse 正式获得 [AWS Financial Services Competency](https://aws.amazon.com/financial-services/partner-solutions/) 认证，证明其在金融机构场景中「把数据变成决策」的能力经过 AWS 审核。
- 金融场景的硬指标是：每秒数百万条实时行情事件、跨数十亿笔交易的欺诈检测、要求即时响应的合规监控，以及亚秒级延迟下的大规模客户分析。
- Capital One 用 ClickHouse 把仪表盘加载时间从 5–6 秒压到 0.5 秒以内，响应速度提升 80%，同时基础设施成本降低 50%。
- 客户名单覆盖银行（Deutsche Bank、RBC）、券商（Longbridge）、支付（Juspay、ProcessOut）、加密与 Web3（Merkle Science、Coinhall、Lens、Seon）、消费金融（Superwall、QuickCheck）。
- 支撑这些负载的是列式存储的高压缩与快扫描、并行执行引擎的高并发处理，以及对时序操作和窗口函数的一等支持。

## 导读

这条博文宣布 ClickHouse 拿到了 AWS 的金融服务能力认证（Competency），这是 AWS 合作伙伴体系里按行业垂直领域授予的资质，意味着方案要经过架构与客户案例层面的审核，而不只是「在 AWS 上能跑」。文章用一组具体的金融负载描述了需求边界——数百万事件/秒的行情流、数十亿笔交易的欺诈检测、必须秒回的合规查询——再逐段点名正在用 ClickHouse 的银行、券商、支付与 Web3 公司。读完你能知道 ClickHouse 在金融行业的位置，以及它靠哪些引擎特性（列存、并行执行、时序与窗口函数）对上这些需求。

---

我们非常高兴地宣布，ClickHouse 已获得 [AWS Financial Services Competency](https://aws.amazon.com/financial-services/partner-solutions/) 认证，这认可了我们在帮助全球金融机构以更快的速度和更大的规模把数据转化为决策与洞察方面的既有成绩。这一里程碑也体现了我们对金融服务生态的深度、持续投入。

### 应对金融数据的独特需求

金融服务机构面临许多棘手的数据需求：每秒数百万条事件的实时行情流、跨数十亿笔交易的复杂欺诈检测、要求即时查询响应的监管合规监控，以及必须在超大规模下仍保持亚秒级延迟的客户分析——这里只列举了其中几项。

ClickHouse 正是为这种规模而设计的。列式存储带来高压缩率和快速扫描，并行执行引擎能应对巨大的并发量，对时序操作和窗口函数的完备支持则让复杂的金融分析既实用又直观。

[Capital One](https://clickhouse.com/videos/open-house-nyc-capital-one) 因为速度、可扩展性和成本效益选择了 ClickHouse。结果他们把一个仪表盘的加载时间从 5–6 秒降到 0.5 秒以内，响应速度提升 80%，同时把基础设施成本砍掉 50%。正如 Capital One 的 Salim Sayed 和 Syd Mehmood 所说：「在 Capital One，我们希望团队在需要的时候就能拿到需要的数据，从而做出有依据的 FinOps 决策。借助 ClickHouse，我们可以尽早发现趋势……培养共担责任的文化……并做出更聪明的规划。」

在整个金融服务生态里，各类机构都在把 ClickHouse 用于关键业务负载。Deutsche Bank 这样的企业级机构依赖 ClickHouse 做金融服务数据的企业级分析，[RBC](https://rbcborealis.com/news/clickhouse-adoption-at-rbc-borealis/) 则用 ClickHouse 支撑 AI 与机器学习负载。Longbridge 这样的金融科技新锐用 ClickHouse 为交易员和量化团队提供实时行情分析。在支付领域，[Juspay](https://clickhouse.com/blog/juspay-analyzes-payment-transactions-in-real-time-with-clickhouse) 和 [ProcessOut](https://clickhouse.com/blog/processout-switched-from-elasticsearch-to-clickhouse-cloud) 借助 ClickHouse 在高并发下分析数十亿笔交易，从而做出更好的欺诈识别并提升运营效率。

加密货币与 Web3 领域同样拥抱了 ClickHouse。[Merkle Science](https://clickhouse.com/blog/merkle-science-fights-crypto-crime-at-scale)、[Coinhall](https://clickhouse.com/blog/trade-secrets-how-coinhall-uses-clickhouse-to-power-its-blockchain-data-platform) 和 [Lens](https://clickhouse.com/blog/rockset-migration-to-clickhouse-lens) 用 ClickHouse 监控交易活动、检测异常并输出实时洞察。与此同时，[Seon](https://clickhouse.com/blog/seon-clickhouse-aws) 把反欺诈与反洗钱平台建立在 ClickHouse 之上。

Superwall 和 [QuickCheck](https://clickhouse.com/blog/how-quickcheck-uses-clickhouse-to-bring-banking-to-the-unbanked) 这类消费金融科技公司用 ClickHouse 追踪客户交易、交互行为和行为模式，从而在规模之下实现个性化供给和更深入的客户洞察。

> 💡 **译注**：金融行业选数据库时，通常不是「快慢之争」而是「能不能同时满足三件互相牵制的事」——监管要求的精确审计与保留期、交易链路的低延迟、以及成本可控。列式存储之所以在这里成立，关键在于金融查询绝大多数是「扫很大范围、只取少部分列」（比如统计某支股票一年的分钟线），列存可以只读需要的列并跳过大块数据，压缩率也远高于行存；而并行执行引擎让这些扫描能横向摊到多核多机上，这才撑得住「数十亿笔交易 + 秒级响应」的组合。反过来，行存 OLTP 数据库擅长的是单行读写（下单、记账），并不适合这类分析，这也是为什么文章里每一家客户都是把分析与交易系统分开处理。

### 展望

这项 AWS Financial Services Competency 认证反映了我们对金融服务生态的持续投入。我们会继续创新、扩展能力，帮助这一领域的机构把数据变成竞争优势，并交付它们所需的性能——支撑实时行情分析、欺诈检测、监管合规和面向客户的应用。

## 总结

- **认证含义**：AWS Financial Services Competency 是对「行业能力」的审核，不是性能测试；它说明 ClickHouse 在金融场景的架构、合规与客户案例上通过了 AWS 的评估。
- **匹配点**：金融业务的四个硬需求——实时行情、跨海量交易的反欺诈、合规监控、亚秒级客户分析——恰好都落在列式实时分析引擎的强项上。
- **可验证的收益**：Capital One 的仪表盘从 5–6 秒降到 0.5 秒以内（快 80%），同时基础设施成本降 50%，这类「更快且更便宜」的组合通常是架构替换而非参数调优带来的。
- **适用边界**：文中列出的客户覆盖银行、券商、支付、Web3 与消费金融，但**没有给出统一的性能基准**；是否适合自身场景仍需按自己的查询模式做 PoC。
- **延伸**：金融场景常与合规审计、数据保留策略绑定，落地前应确认这些能力与现有流程的衔接。

# ClickHouse 完成 3.5 亿美元 C 轮融资，为 AI 时代提供分析引擎

> 原文标题：ClickHouse raises $350 million Series C to power analytics for the AI era
> 原文链接：https://clickhouse.com/blog/clickhouse-raises-350-million-series-c-to-power-analytics-for-ai-era
> 发布日期：2025-05-29
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 完成 **3.5 亿美元 C 轮**融资，由 Khosla Ventures 领投，BOND、IVP、Battery Ventures、Bessemer 等新投资人参与，加上此前超过 3 亿美元的历史融资，累计超过 **6.5 亿美元**。
- 同时获得 Stifel 与 Goldman Sachs 牵头的 **1 亿美元授信额度**，资金将用于扩大产品研发、全球扩张以及深化与客户和 AI 生态伙伴的合作。
- 过去一年公司增长超过 **300%**，客户数超过 **2000 家**；新客户包括 Anthropic、Tesla、阿根廷 Mercado Libre，既有客户包括 Sony、Meta、Memorial Sloan Kettering、Lyft、Instacart，以及 Sierra、Poolside、Weights & Biases、LangChain 等 AI 公司。
- 融资消息在 ClickHouse 首届用户大会上公布，主线是「agent 时代的数据库」：AI agent 产生的查询量远高于人类分析师，对低延迟与高并发同时提出要求。
- 文章对不同存储方案给出了明确的成本判断：事务库不具备分析扩展性，传统数仓偏向内部批处理、并发受限，面向搜索的技术在结构化分析上存储与算力开销可达 **10 倍**。

## 导读

这是一则融资公告，但正文里藏着一个技术判断：为什么「给 agent 用的数据库」和「给人用的数据库」不是一回事。AI agent 会以远高于人类的速度和频率生成查询，前端并发曲线因此变得陡峭，而传统数仓的并发模型和搜索类系统的存储成本都撑不住这个变化。文章用三段话把事务库、传统数仓、搜索类技术各自的失效边界讲清楚了，再说明 ClickHouse 的列式引擎如何卡在这个位置上。读这篇主要是拿到官方口径的数字和客户名单，以及他们如何向投资人叙述这个市场。

![ClickHouse-Founders.png](https://cms.clickhouse-dev.com:1337/uploads/Click_House_Founders_c2d3295352.png)

*加州旧金山，2025 年 5 月 29 日* —— 实时分析、数据仓库、可观测性与 AI/ML 领域的领导者 ClickHouse, Inc. 今日宣布完成 3.5 亿美元 C 轮融资。本轮由 Khosla Ventures 领投，新投资人 BOND、IVP、Battery Ventures 和 Bessemer Venture Partners 参与，既有投资人包括 Index Ventures、Lightspeed、GIC、Benchmark、Coatue、FirstMark 和 Nebius。本轮之前的历史投资超过 3 亿美元，使总融资额超过 6.5 亿美元。

这笔资金将用于扩大产品研发、支持全球扩张，并深化与客户及技术提供商的合作——后者正在构建下一波 AI 原生应用。除本轮股权融资外，ClickHouse 还获得了由 Stifel 和 Goldman Sachs 牵头提供的 1 亿美元授信额度。

ClickHouse 背后的势头正在加速：过去一年公司增长超过 300%，目前服务超过 2000 家客户，覆盖从金融科技、交通到消费与医疗的各行各业。新客户包括 Anthropic、Tesla 和阿根廷的 Mercado Libre 等。它们加入了 Sony、Meta、Memorial Sloan Kettering、Lyft、Instacart 等公司的行列，以及 Sierra、Poolside、Weights & Bases、Langchain 等 AI 创新者。

今天的发布是在 ClickHouse 首届用户大会上宣布的，会上展示了企业如何构建数据产品来应对 agent 时代的需求。

"随着 AI agent 在数据驱动应用、可观测性、数据基础设施等领域不断扩散，对 ClickHouse 这类面向 agent 的数据库的需求已经到了拐点。分析的未来不只是仪表盘，而是能解读数据、触发工作流、驱动实时决策的智能 agent，"ClickHouse CEO Aaron Katz 表示。"但 AI 只是驱动因素之一。我们从第一天起就把 ClickHouse 设计并构建成能支持各行业广泛实时数据应用的样子，我们的势头反映出企业渴望一个能跟上它们扩张雄心的平台。"

"我们投资 ClickHouse，是因为他们在解决这个 AI 与 agent 时代最重要的基础设施挑战之一：让实时数据平台既能支撑传统分析，又能满足 AI 原生工作负载日益增长的需求，"Khosla Ventures 合伙人 Ethan Choi 表示。"当 AI 重塑每个行业时，交付快速、可扩展且高性价比的分析能力正成为基础能力，ClickHouse 有望成为下一代智能数据产品的默认引擎。"

## 下一个前沿：面向 agent 工作负载的实时分析

ClickHouse 的市场势能源于一个根本性转变：企业不再只是做仪表盘或批处理报表——它们在建的是必须同时服务人类与 AI agent 的实时智能数据平台。由于 AI agent 生成查询的速度和频率可以远高于人类分析师，面向 agent 的数据库必须在越来越高的吞吐下支持低延迟的交互式分析查询。

ClickHouse 从底层就是为满足这一需求而设计的。其高性能列式存储引擎能在极低延迟下对海量数据集执行交互式分析查询——非常适合支撑 AI 与 ML 应用、实时分析、云数据仓库和可观测性工作负载。

## 为大规模速度而生：跨行业的高性能分析

传统数据库与数据仓库正疲于应对这一需求。事务型数据库无法为分析类工作负载扩展。与此同时，传统数据仓库是为内部的、批处理密集的用例优化的，并发有限、性能缓慢。最后，面向搜索的技术在结构化分析上变得昂贵到不可承受——存储与算力开销高出 10 倍，并因成本而限制了实际可覆盖的应用范围。

相比之下，ClickHouse 提供的是一个专门构建的方案，正好填补这道缝隙——把高性能分析与当今智能、数据驱动应用所需的可扩展性和并发能力结合起来。

> 💡 **译注**：这里「存储与算力开销高出 10 倍」并非营销话术，而是两类系统数据组织方式差异的直接结果。搜索类系统（如倒排索引引擎）为每个字段建索引以支持任意文本检索，索引本身可能比原始数据还大；而 ClickHouse 的列式存储只顺序扫描查询真正涉及的列，并且靠 `ORDER BY` 定义的主键做稀疏索引（默认 `index_granularity = 8192`，即每 8192 行一个索引点）。所以当查询形态是「聚合固定几列」而不是「全文模糊匹配」时，列式引擎读的数据量会低一到两个数量级——这也是文章把「10 倍」放在存储和算力两项上的原因。

## 关于 ClickHouse

ClickHouse 是一个快速、开源的列式数据库管理系统，为大规模实时数据处理与分析而构建。ClickHouse Cloud 以高性能为设计目标，提供卓越的查询速度与并发能力，非常适合需要从海量数据中获得即时洞察的应用。随着 AI agent 越来越多地嵌入软件并产生更频繁、更复杂的查询，ClickHouse 提供了一个高吞吐、低延迟的引擎，专为应对这一挑战而构建。ClickHouse 受到 Sony、Tesla、Anthropic、Memorial Sloan Kettering、Lyft 和 Instacart 等领先企业的信任，帮助团队以可扩展、高效、现代的数据平台释放洞察、驱动更明智的决策。更多信息请访问 [clickhouse.com](https://clickhouse.com)。

---

## 总结

- **融资结构**：3.5 亿美元 C 轮由 Khosla Ventures 领投，历史融资累计超 6.5 亿美元；另有 1 亿美元授信额度。资金用途是产品研发、全球扩张与生态合作三条线。
- **增长数字**：过去一年增长 300%+，客户数突破 2000 家，新签名单里 Anthropic、Tesla、Mercado Libre 属于典型的「AI 训练/推理 + 大规模消费级业务」两类负载。
- **产品定位的转向**：从「更快的分析数据库」转向「面向 agent 的数据库」。判断依据是查询的生成者变了——agent 的查询频率和并发远高于人类分析师，这会把瓶颈从「单查询延迟」推到「高并发下的延迟稳定性」。
- **竞品边界的表述值得留意**：文章没有比较具体产品，而是按系统类型给出失效场景（事务库扩展性、数仓并发、搜索类存储成本），这种叙述方式后续会反复出现在 ClickHouse 的 AI 相关材料里。
- **这篇没有技术细节**：没有版本号、没有 benchmark 口径、没有架构说明，属于纯公告。想看数据支撑需要去看同期发布的产品博客与 benchmark 页面。

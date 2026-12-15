# ClickHouse 获得 AWS AI 能力认证

> 原文标题：ClickHouse achieves AWS AI Competency
> 原文链接：https://clickhouse.com/blog/aws-ai-services-competency
> 发布日期：2026-01-23
> 原文作者：Aditya Chidurala

---

## 核心要点

- ClickHouse 通过了 **AWS AI Competency**，归属 **Software** 合作伙伴赛道，认证范围是 **Agentic AI Tools** 与 **Agentic AI Applications** 两项已核验的产品能力。
- 该认证（前身是 AWS Generative AI Competency）新扩出三个 agentic 类目：Agentic AI Tools、Agentic AI Applications、Agentic AI Consulting Services。
- agentic 系统的数据需求与经典分析不同：高吞吐高基数遥测（工具调用、trace、评估、反馈信号、token 用量、延迟、错误）、实时迭代循环（prompt 改动、模型灰度、A/B、回归检查）、以及企业级治理（数据驻留、私有网络、可预测成本、运维韧性）。
- 客户量级参考：Modal 用 ClickHouse Cloud 每分钟摄入 **100–200 万事件**，查询仍在亚秒级；Temporal 的内部可观测系统 Chronicle 建在 ClickHouse 上以「拥抱基数」。
- 应用侧案例：Property Finder 在 AWS 上用 **Amazon Bedrock** 把自然语言转成 SQL、用 **Amazon SageMaker** 做预测建模；Memorial Sloan Kettering 的 cBioPortal 用 **MCP server** 把 **LibreChat + Claude via Amazon Bedrock** 接到 ClickHouse 上做基因组分析。
- 一并提到的 ML / GenAI 用户还有 mpathic、SewerAI、RBC Borealis、poolside、Cognitiv、Lens、DENIC、AdMixer、DeepL。

## 导读

这是一则认证公告，但内容重心其实在「为什么 agentic AI 对数据层提出了新要求」。它想回答的是：agent 会观察、规划、行动、学习，而不只是「生成」，这种负载到底需要什么样的存储与查询引擎。读完你能拿到 AWS 这个认证的定位与类目划分、agentic 遥测的三类特征，以及六组在 AWS 上跑生产负载的客户案例和它们的量级。

---

我们很高兴宣布，ClickHouse 已在 **Software** 合作伙伴赛道获得 **AWS AI Competency**（AWS AI 能力认证），在 **Agentic AI Tools** 与 **Agentic AI Applications** 两项上具备已核验的产品能力。

随着各组织从实验阶段迈向生产级的自主系统，AWS 近期扩展了 AWS AI Competency（前身为 AWS Generative AI Competency），新增三个 agentic 类目：Agentic AI Tools、Agentic AI Applications 和 Agentic AI Consulting Services，帮助客户识别那些在交付企业级自主 AI 解决方案方面具备实证专业能力的合作伙伴。

### 应对 agentic AI 的独特需求

agentic AI 系统不只是「生成」，它们会**观察、规划、行动、学习**。这带来一个与经典分析看起来非常不同的数据问题：

- **高吞吐、高基数的遥测**（工具调用、trace、评估、反馈信号、token 用量、延迟、错误）
- **实时迭代循环**（prompt 改动、模型灰度发布、A/B 测试、回归检查）
- **企业级治理要求**（数据驻留、私有网络、可预测的成本、运维韧性）

ClickHouse 就是为这类工作负载而建的：一个快速、可伸缩的实时分析引擎，能摄入海量事件流并迅速返回交互式查询结果，让团队在不拖慢生产系统的前提下，把人和 agent 都留在循环里。

> 💡 **译注**：agentic 负载之所以和传统 BI 不同，在于它的读写模式是「边写边反复回看」——一次 agent 运行产生几百个 span，工程师（或另一个 agent）立刻要按 `trace_id`、`tool name`、模型版本把这些 span 串起来，还要跨天比对「上一次 prompt 改动前后」「这一版模型 vs 上一版」的分布差异。这类查询既要高基数过滤又要聚合，传统按指标预聚合的时序库和按全文检索的日志库都做不好；列式存储 + 稀疏主键 + 标准 SQL 恰好是它的形状。

赢得 AWS AI Competency，是对我们（与客户一起）在 AWS 上把这些能力推向生产所做工作的认可，它也反映了 AWS 在 agentic 类目上对合作伙伴验证与客户成功实证所设定的门槛。

### AI 工具与 agentic 应用上的客户成功

在生产 AI 中我们观察到两种稳定的模式：团队需要（1）一套面向 AI 工具的**可靠数据基座**（可观测性、评估、迭代），以及（2）一个**低延迟分析层**来支撑与真实业务数据交互的 agentic 应用。下面是六组反映这些要求的案例：

**大规模的 LLM 可观测性与评估（Agentic AI Tools）**

像 **[Langfuse](https://clickhouse.com/blog/langfuse-and-clickhouse-a-new-data-stack-for-modern-llm-applications)** 和 **[LangChain 的 LangSmith](https://clickhouse.com/blog/langchain-why-we-choose-clickhouse-to-power-langchain)** 这样的平台，依赖 ClickHouse 存储与分析团队用来调试和改进 LLM 与 agent 行为的 trace、指标和反馈。当这些系统扩展到生产量级（包括自托管环境）时，ClickHouse 让仪表盘、下钻和评估流程保持快速，不会出现通用架构里常见的摄入与查询瓶颈。

**AI 基础设施的生产级遥测（Agentic AI Tools）**

现代 AI 基础设施会产生海量运维信号。**[Modal](https://clickhouse.com/blog/modal-real-time-observability-ai-workloads)** 用 ClickHouse Cloud 支撑其实时可观测性仪表盘——每分钟摄入 **100–200 万事件**，查询仍在亚秒级。**[Temporal](https://clickhouse.com/blog/building-chronicle-how-temporal-supercharged-their-observability-with-clickhouse)** 构建了 Chronicle，一个由 ClickHouse 驱动的内部可观测系统，用来「拥抱基数」，并在多租户规模下保持排查查询与仪表盘的快速。

**AI 驱动的分析体验与领域应用（Agentic AI Applications）**

在应用侧，**[Property Finder](https://clickhouse.com/blog/how-property-finder-migrated-to-clickhouse)** 在 AWS 上以 ClickHouse 现代化了其分析基座，取得了显著的性能提升与成本下降，同时支撑起 AI 辅助的分析流程，包括用 **Amazon Bedrock** 把自然语言请求转成 SQL，以及用 **Amazon SageMaker** 做预测建模。在医疗与生命科学领域，**[Memorial Sloan Kettering（cBioPortal）](https://clickhouse.com/blog/how-memorial-sloan-kettering-cancer-center-is-using-clickhouse-to-accelerate-cancer-research)** 用 ClickHouse 加速大规模基因组分析；cBioPortal 团队还在基于 **LibreChat** 与 **Claude via Amazon Bedrock** 开发一个 AI 驱动的对话体验，通过 **MCP server** 连接 cBioPortal 数据，查询最终在 ClickHouse 上执行。

除这六组故事之外，你还可以[进一步了解](https://clickhouse.com/user-stories?useCase=4) **mpathic、SewerAI、RBC Borealis、poolside、Cognitiv、Lens、DENIC、AdMixer 和 DeepL** 等团队如何把 ClickHouse 用在机器学习与 GenAI 负载上。

### 展望

agentic 系统抬高了数据基础设施的门槛，尤其当组织要求在日益自主的工作流上具备更强的治理、更低的延迟和更清晰的可观测性时。我们会持续投入，帮助团队在 AWS 上构建与运行 agentic 解决方案——从 ClickHouse 核心引擎和 ClickHouse Cloud，到把自然语言界面接到大规模分析之上的**开源 Agentic Data Stack**。

如果你正在 AWS 上构建 agentic AI 工具或应用，并希望从原型加速走向生产，我们很乐意与你合作。

## 总结

- **认证本身的信息量有限，类目划分才是重点**：AWS 把生成式 AI 能力认证重构成 AI Competency，并拆出 Tools / Applications / Consulting Services 三个 agentic 类目，意味着「能调模型」已经不算差异化，「能把 agent 的数据回路跑稳」才算。
- **agentic 遥测的三个特征值得当作需求清单**：高基数（工具名、模型版本、trace_id 都能当过滤条件）、实时迭代（灰度与 A/B 要求按版本切片对比）、治理（私有网络与可预测成本往往比性能更早成为否决项）。
- **两类典型落点**：一类是把 eval 与 trace 存下来做调试闭环（Langfuse、LangSmith 这一侧），另一类是让业务数据可被低延迟地反复查询（Property Finder、cBioPortal 这一侧）。
- **容易踩的坑**：公告里的量级（每分钟百万事件、亚秒查询）都建立在具体的 schema 与主键设计上；把它当作「换引擎就能拿到」的结论，通常会失望。真正的成本在数据建模：哪些字段做低基数编码、用什么排序键、哪些聚合预计算成物化视图。
- **对自建团队的启示**：如果你的 agent 平台已经在为「日志查不动、trace 串不起来、评估结果存不下」发愁，先确认瓶颈是在存储与建模层，而不是急着换模型或加重试。

# ClickHouse 获得 AWS 云运维能力认证

> 原文标题：ClickHouse achieves AWS Cloud Operations Competency
> 原文链接：https://clickhouse.com/blog/achieves-aws-cloudops-competency
> 发布日期：2026-06-26

---

## 核心要点

- ClickHouse 通过了 **AWS Cloud Operations Competency**，归属 **Monitoring and Observability**（监控与可观测性）类别，成为少数获得该认证的 AWS Partner 之一。
- 认证考察的是厂商在生产架构、安全与运维实践、客户成果三方面经核实的证据，而非功能清单。
- 可观测性是「最难存的工作负载」：单服务持续产出 logs、metrics、traces，容器与 pod 推高基数，一次 agent 运行能产生数百个 span。
- 认证支撑的关键能力包括列式存储与高压缩、并行查询引擎、[ClickPipes](https://clickhouse.com/cloud/clickpipes) 从 Amazon Kinesis / MSK / S3 持续摄入、计算与存储分离、以及 OTel 原生的 [ClickStack](https://clickhouse.com/clickstack)。
- 客户量级参考：Modal 单表每分钟摄入 100–200 万事件、约 5000 亿条日志；Exabeam 跨 10 个区域每区域每秒 120 万事件、日增 800 亿+、累计超 1 万亿事件；Tekion 把两个月数据从 27 TB 压到 2.5 TB。
- Qonto 把 231 TB 高基数数据压到 376 GB（99.84% 压缩比），据估算每年在 S3 上省下约 7 万美元。

## 导读

这是一则认证公告，同时借机梳理了 ClickHouse 在 AWS 上做可观测性的一批客户实践。它想回答的问题是：为什么大多数团队的可观测性成本会失控到必须采样、丢字段、砍保留期，而 ClickHouse 声称能保住全保真。读完你能拿到 AWS 这个认证的定位、ClickHouse 在该负载上的具体机制（ClickPipes、计算存储分离、ClickStack），以及十几个真实客户的数据量级和收益。

---

## 摘要

ClickHouse 已获得 AWS Cloud Operations Competency，加入一小批因在大规模监控、日志与可观测性方面具备深厚专业能力而受到认可的 AWS Partner 行列。

我们很高兴宣布，ClickHouse 在**监控与可观测性**类别下获得 **AWS Cloud Operations Competency**（AWS 云运维能力认证）。

该认定授予那些具备经核实的技术专长并有客户成功案例支撑的 AWS Partner——它们帮助团队在 AWS 上以全保真的 logs、metrics、traces 运营可靠系统。

获得这项认证意味着 AWS 审查了我们的生产架构、我们的安全与运维实践以及客户成果，它也反映了我们在 AWS 之上与那些在 ClickHouse Cloud 上运行可观测性和安全运营的工程团队所做的工作。

## 应对可观测性数据的独特需求

可观测性数据是大多数团队所要存储的最难的工作负载。单个服务会持续产出 logs、metrics 和 traces，每一个容器和 pod 都在推高基数，而一次 agent 运行可能在用户察觉异常之前就产生数百个 span。传统技术栈逼运维人员做一个他们讨厌的取舍：采样、丢字段，或者把保留期砍到两周以压低账单——而这恰恰是故障发生、查询量暴涨、仪表盘慢到爬的那个时刻。结果就是，在最需要可见性的时刻反而出现盲区。

> 💡 **译注**：这里说的是可观测性领域最常见的死循环——成本压力导致采样，采样导致故障时看不到全貌，看不到全貌又要靠猜来定位，定位时间拉长又推高保留期与成本。打破这个循环的唯一办法是降低「单位事件的存储与查询成本」，而不是在数据量上做妥协；这也是 ClickHouse 这类列式库在可观测性场景被大量采用的根本原因。

底层的工作负载是「高吞吐、高基数、高并发」，并且把新鲜度当作硬性要求——这正是 ClickHouse 被设计来应对的负载。带强压缩的列式存储让全保真遥测数据保持在可承受的成本内，而不必被迫采样；并行查询引擎在数千并发用户下仍能返回亚秒级结果；[ClickPipes](https://clickhouse.com/cloud/clickpipes) 从 Amazon Kinesis、Amazon MSK 和 Amazon S3 持续流式摄入事件。[计算与计算分离](https://clickhouse.com/docs/cloud/reference/warehouses)让写入不会拖慢 on-call 工程师所依赖的排查查询，而 [ClickStack](https://clickhouse.com/clickstack)——我们 OpenTelemetry 原生的可观测性技术栈——则在其之上把 logs、metrics、traces 统一为 wide events。在 AWS 上，这一切都能在私有网络下运行，通过 AWS PrivateLink、多区域部署以及 AWS Marketplace 计费。

---

## 今天就开始使用

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1108-get-started-today-sign-up&utm_blogctaid=1108)

---

## 监控、安全与 AI 领域的客户成功案例

在 AWS 上运行大规模基础设施的团队用 ClickHouse Cloud 实时看清系统的运行状况。[Modal](https://clickhouse.com/blog/modal-real-time-observability-ai-workloads) 是一个面向 AI 负载、横跨数千张 GPU 与容器的基础设施平台，在撞上读写上限之后迁移到了 ClickHouse Cloud，如今用单张表每分钟摄入 100 万到 200 万条事件、存储约 5000 亿条日志，查询仍能保持亚秒级。[Lovable](https://clickhouse.com/blog/lovable-ai-powered-observability) 是历史上增长最快的软件公司，上线八个月订阅收入即超过 1 亿美元，它在数百万个生成的 app 上运行可观测性与 AI 驱动的调试，用 ClickHouse MCP server 以自然语言提示排查数十亿条日志，并在 50ms 内提供实时分析。[Tekion](https://clickhouse.com/blog/tekion-adopts-clickhouse-cloud-to-power-application-performance-and-metrics-monitoring) 为汽车零售行业运营云平台，采用 ClickHouse Cloud 做应用性能与指标监控，把两个月的数据从 27 TB 压到 2.5 TB——10 倍的存储缩减，同时每分钟摄入 120 万条记录，并释放出 25% 的 Spark 资源。

安全团队把同一个引擎用在威胁检测上。[Exabeam](https://clickhouse.com/blog/exabeam-clickhouse-security-analytics) 是一家安全运营平台，在 10 个全球区域运行 ClickHouse Cloud，每个区域每秒摄入 120 万事件、每天超过 800 亿事件，累计存储超过 1 万亿事件——约 3.5 PB 原始数据压缩到 200 TiB。「ClickHouse 帮我们降低了平均检测时间，」Exabeam 工程副总裁 Vinayak Saokar 说。[Harvey](https://clickhouse.com/blog/how-harvey-uses-clickhouse-for-proactive-threat-detection) 这家法律 AI 公司则联合安全分析平台 RunReveal 转向 ClickHouse Cloud，重构其网络日志处理方式：在源 IP、目标 IP 和目标端口上选择主键，并用 materialized view 预计算聚合，从而追踪随时间的网络活动。

数字原生平台把核心的运营可见性跑在 ClickHouse Cloud 上。[Qonto](https://clickhouse.com/blog/qonto) 是一家服务欧洲八个市场、超过 60 万家企业的数字银行，它从 Grafana Tempo 迁移到 ClickHouse Cloud 以统一 traces、logs 和 events，把 231 TB 高基数数据压缩到 376 GB（压缩比 99.84%），据估算每年在 S3 成本上省下约 7 万美元，并基于 ClickHouse MCP server 构建了一个 AI 故障助手，任何人都能用自然语言查询。对负责 Qonto SRE 可观测性的 Javier Ortiz 来说，「基数曾经是个吓人的词，现在我会主动去追求它。」Sony LIV 每秒把数千万条视频流事件摄入 ClickHouse Cloud，以实时监控服务质量与体验质量，并表示该平台帮助它优化了成本、保持了服务高可用。Laravel 在双数据库管道上构建了其一方可观测性产品 [Nightwatch](https://aws.amazon.com/blogs/big-data/how-laravel-nightwatch-handles-billions-of-observability-events-in-real-time-with-amazon-msk-and-clickhouse-cloud)：事务数据留在 Amazon RDS for PostgreSQL，遥测数据通过 ClickPipes 直接订阅 Amazon MSK 路由到 ClickHouse Cloud，每天处理超过 10 亿条事件，查询延迟为亚秒级。

可观测性厂商也把产品建在 ClickHouse Cloud 上。[Langfuse](https://clickhouse.com/blog/langfuse-llm-analytics) 是开源 LLM 可观测性与评测平台，2026 年加入 ClickHouse，它把 trace 存储从 Postgres 迁到 ClickHouse Cloud，把查询延迟从分钟级降到接近实时，并通过一次宽表重写，在单个承载数十亿事件的项目上实现了最高 200 倍的查询提速。[Respan](https://clickhouse.com/blog/respan-ai-llm-observability) 是一个内置 LLM 可观测性的 AI gateway，在每秒 50–100 次写入时就撑爆了 Postgres，于是把摄入与分析迁到 ClickHouse Cloud，如今每天处理 5000 万条事件，靠增量 materialized view 让仪表盘在数十亿行规模下依然保持快速。更多案例见我们的[可观测性用户故事](https://clickhouse.com/user-stories?useCase=2&cloudProvider=aws)。

## 展望

可观测性正走入 agentic 时代：on-call 工程师与 AI agent 一起排查故障，而真正的信号往往不在 trace 的顶层。我们会继续在这方向投入，从 [ClickStack MCP server](https://clickhouse.com/blog/announcing-managed-clickstack-mcp-server)（为 agent 提供对 logs、metrics、traces 的结构化排查工具），到用于逐步根因分析的 [AI Notebooks](https://clickhouse.com/blog/observability-mcp-server-ai-notebooks)，再到 ClickHouse Cloud 上完全托管的 ClickStack。如果你在 AWS 上运行可观测性或安全运营，并且希望不再为了控制成本而采样数据，我们很乐意与你合作。

## 总结

- **认证定位**：AWS Cloud Operations Competency 的 Monitoring and Observability 类别，审的是生产架构、安全与运维实践、客户成果三方面的实证，不是跑分。
- **为什么可观测性是最难的存储负载**：高吞吐 + 高基数 + 高并发 + 新鲜度硬要求，四者叠加；传统方案只能靠采样或砍保留期来压成本，而这正好在故障时最致命。
- **ClickHouse 的四块拼图**：列式高压缩让全保真可负担、并行查询撑住数千并发、ClickPipes 从 Kinesis/MSK/S3 持续摄入、计算计算分离让写入不拖慢排查；ClickStack 则把 logs/metrics/traces 统一成 wide events。
- **量级参考值得记住**：Modal 单表 5000 亿日志仍亚秒返回；Exabeam 累计 1 万亿事件、3.5 PB 原始数据压到 200 TiB；Qonto 231 TB → 376 GB（99.84%）；Tekion 27 TB → 2.5 TB。
- **容易踩的坑**：压缩比与查询延迟是互相牵制的，文中的数字都建立在特定 schema、主键与 materialized view 设计之上；照搬「压缩 100 倍」的结论而不照搬数据建模，通常拿不到同样结果。

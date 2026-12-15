# 快 18 倍、便宜 15 倍：Datavations 如何用 ClickHouse 重建数据管线

> 原文标题：18x faster, 15x cheaper: How Datavations rebuilt its pipeline with ClickHouse
> 原文链接：https://clickhouse.com/blog/18x-faster-15x-cheaper-datavations-clickhouse-story
> 发布日期：2025-10-06
> 原文作者：ClickHouse

---

## 核心要点

- Datavations 把数据管线从 S3 + Databricks + Athena + Tableau 换成 Kinesis Firehose + Glue + ClickHouse，云成本下降 **15 倍**，处理速度提升 **18 倍**。
- 数据处理换成 `dbt` 在自托管的 EC2 上跑，由 AWS Batch 调度；ClickHouse 用原生 **S3 table engine** 直接把对象存储里的数据吸进仓。
- 管线被拆成**处理实例**与**分析实例**两个 ClickHouse：前者扛 dbt 变换，后者只服务查询，避免分析查询打爆生产任务。
- 压缩效果惊人：处理实例 **42 TB** 未压缩数据压到 **1.66 TB**，分析实例 **2 TB** 压到 **155 GB**。
- 分析师的效率提升 **5 倍**，数据质量 SLA 从**按天**缩短到**按小时**。
- 下一步是迁到 ClickHouse Cloud（已支持并行处理），并用开源 MCP server + Claude Desktop 半小时搭出自然语言查数的原型。

## 导读

这是一篇客户案例，讲的是家装行业数据平台 Datavations 在 2025 年 7 月纽约 ClickHouse meetup 上分享的架构重建过程。文章回答的问题是：当 Databricks 的 license 费用和 EC2 开销叠成"双重付费"、且管线延迟让数据质量巡检滞后到无法实时时，一家刚拿完 1700 万美元 A 轮的公司该往哪走。结论是把管线按"变换"和"查询"拆成两个 ClickHouse 实例，用 Kinesis Firehose 替代裸写 S3，用 dbt 替代 Databricks 笔记本。对正在评估"湖仓一体 vs. 实时数仓"的团队，这篇给出了成本与压缩比的具体数字作为参照。

---

[Datavations](https://www.datavations.com/) 正在打造它所说的、面向家装行业最准确、最可落地的数据与优化平台。这家公司 2020 年成立于纽约市，帮助制造商判断该备什么货、该留多少库存、该定什么价，从而在 Home Depot、Lowe's 这样的大型零售商那里拿到货架位置。

Datavations 平台的核心是一套自研的网页聚合系统，它抓取海量的门店级数据——从库存数量、畅销榜排名，到价格、属性和产品规格。这些数据交由机器学习算法处理，用于重建销售指标，在超过 **1000 个品类**上与门店实际结果的相关系数超过 **90%**。"我们的数据非常准确，客户拿过去就能用、就能行动"，联合创始人兼工程负责人 Jacob Lucas 说。

在 [2025 年 7 月的纽约 ClickHouse meetup](https://clickhouse.com/videos/meetupny_July_2025) 上，Jacob 分享了 Datavations——刚完成 [1700 万美元 A 轮融资](https://www.datavations.ai/press-releases/datavations-raises-17-million-in-series-a-funding-round-led-by-forestay-capital)、正在快速扩张——如何围绕 ClickHouse 重建数据架构，从而降低成本、提升性能，并让客户更快拿到可行动的洞察。

## 旧技术栈不够用了

早期 Datavations 跑在一套相当标准的数据栈上。聚合系统采集的原始信号先丢进 S3，再用 Databricks 处理与变换；之后数据写回 S3，由 AWS Glue 爬取，再通过 Athena 在 Tableau 里查询，供内部和面向客户的仪表盘使用。

![datavations_img_1.png](https://clickhouse.com/uploads/datavations_img_1_ceca1da454.png)

*Datavations 最初的管线，围绕 S3、Databricks、Athena 和 Tableau 搭建*

这套架构在一段时间内运转良好。"Databricks 是相当不错的数据科学工具"，Jacob 说，"新人上手容易，出问题时改起来也方便。"但随着公司规模扩大、数据量增长，它的局限越来越难以忽视。

第一个大痛点是成本。Databricks 的许可费加上跑集群的 EC2 服务器，云支出很快堆了起来。"你本质上在付两遍钱"，Jacob 指出，"这对钱包很不友好，尤其对一个现金紧张的创业公司。"

性能也成了拖累。管线延迟让实时监控数据质量变得困难，分析师常常要等好几分钟让集群起来或让查询返回。"这让我们在数据质量洞察上产生了巨大的滞后"，Jacob 说，"分析师的时间效率变得相当低。"

## 用 ClickHouse 重建管线

Jacob 清楚 Datavations 需要一个更快、更精简、也更能承接公司增长需求的东西。于是他们决定采用 ClickHouse。

新架构把管线从底层重新设计。Jacob 解释说，不再是"把数据直接丢进 S3 桶"，而是通过 Amazon Kinesis Firehose 流式写入；AWS Glue 设定 schema，ClickHouse 原生的 [S3 table engine](https://clickhouse.com/docs/engines/table-engines/integrations/s3) 把数据直接吸进数仓。

![datavations_img_2.png](https://clickhouse.com/uploads/datavations_img_2_c5e5bf3fc0.png)

*Datavations 新的 ClickHouse 管线，处理实例与分析实例分离*

从这里开始，管线分到两个专用的 ClickHouse 实例上。处理实例（自托管在 EC2 上）用 `dbt` 承担所有变换，由 AWS Batch 编排。处理结果中的一部分数据被复制到分析实例，后者针对快速查询做了优化。这样的拆分让变换负载与终端用户负载彼此隔离，内部团队（比如数据科学家、分析工程师）可以随意探索数据，而不干扰生产任务或面向客户的性能。

{{< figure src="/images/posts/clickhouse/blog-0004-18x-faster-15x-cheaper-datavations-clickhouse-story/01-flow.svg" caption="新管线的分层：Firehose + Glue 负责落盘与建 schema，S3 table engine 直接读取，处理实例只跑 dbt 变换，再把结果子集复制到分析实例——读写两侧用不同实例，才谈得上互不干扰。" >}}

> 💡 **译注**：为什么要把处理和分析拆成两个实例，而不是在一个集群里用资源组限流？因为 dbt 的变换任务是"重写型"负载——大批量扫描+重新写出整张表，它会长时间占满 IO 和 merge 线程；而客户仪表盘的查询是"点查型"负载，要求稳定的低延迟。资源组的 CPU 配额挡不住 merge 压力外溢，物理隔离才彻底。代价是多一次数据复制和一份额外的存储，换来的是客户永远感受不到内部跑批。

前端同样模块化。内部团队用 Hex，一个实时分析笔记本，直接连接 ClickHouse。多数客户通过 Retool 访问数据，而 Retool 自带一个 Postgres 层。这一层让非技术用户能够应用品牌覆盖（brand override）、管理订阅，并把这些改动推回 ClickHouse 以驱动下游逻辑。

仍有部分客户直接从 S3 拉原始数据，但多数客户已经改用基于 ClickHouse 的管线，以获得更丰富的洞察、更快的性能，以及背后少得多的复杂度。

## 更快、更便宜、更聪明的架构

采用 ClickHouse 以来，Datavations 的整个数据运营都出现了巨大改善。最直接、最大的收益是成本。"我们看到全部云支出下降了 15 倍"，Jacob 说。

处理速度现在快了 18 倍，分析师报告效率提升 5 倍——得益于数据更新更及时、反馈回路更短，以及等任务跑完的时间更少。集群现在瞬间就能起来，数据集加载快到团队可以实时探索和迭代。"我们本质上能做 5 倍的分析量"，Jacob 说。

存储效率是另一个收获。Datavations 的处理实例存着近 **42 TB** 未压缩数据，ClickHouse 把它压到只有 **1.66 TB**。分析实例则把 **2 TB** 压到只有 **155 GB**。这种体量不仅提升查询性能，也让基础设施保持精简、可负担。

数据质量运营也快了很多。"过去 SLA 是按天算的，现在只要按小时"，Jacob 说，"我们能更快发现问题，如果真有问题也能更快修好。"

## Datavations 与 ClickHouse 的下一步

新架构顺利跑起来之后，Datavations 正专注于下一批改进，首先是迁往 [ClickHouse Cloud](https://clickhouse.com/cloud)。团队目前把处理实例自托管在 EC2 上，而 Cloud 现在支持并行处理，他们已经准备迁移。"我们对做这个切换更有信心了"，Jacob 说。

他们还开始试用 [ClickHouse 的 MCP server](https://clickhouse.com/blog/integrating-clickhouse-mcp) 探索 AI 原生工作流。借助这个开源 MCP server 和 Claude Desktop，团队搭了一个简单的本地集成，让用户能用自然语言查询 ClickHouse 数据。"大概花了半个小时左右"，Jacob 说。目标最终是把 MCP server 产品化，为新产品可能性和更聪明的客户服务方式打开大门。

从一条昂贵、多步骤的管线，到一个精简的高性能技术栈，Datavations 改变了交付洞察的方式。随着业务持续增长，ClickHouse 会站在这场转变的中心，驱动实时分析、削减开销，并为 Jacob 和团队解锁新的可能性。

准备好改造团队的数据运营了吗？[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

---

## 总结

- **"双重付费"是湖仓栈最常见的隐性成本。** Databricks 的许可费与跑集群的 EC2 账单分开计费，规模越大越明显；换成 ClickHouse + dbt + AWS Batch 之后，这笔双层开销被压成一层。
- **读写分离不必靠资源组，物理实例更直接。** 处理实例只跑变换、分析实例只服务查询，内部探索再重也不会污染客户侧延迟。
- **压缩比是可量化的收益项。** 42 TB → 1.66 TB、2 TB → 155 GB，压缩带来的不只是存储账单下降，还直接减少了查询要读的数据量。
- **入口决定写入质量。** 用 Kinesis Firehose 替代裸写 S3、用 Glue 管 schema，让写入从"事后补救"变成"进门就规范"，这是后面 `dbt` 变换能跑顺的前提。
- **迁移可以分阶段。** 先自托管在 EC2 上跑通，再等 ClickHouse Cloud 支持并行处理后迁过去，风险比一次性上云低得多。


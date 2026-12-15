# ClickHouse 速度下的智能安全：Cogent Security 如何构建 AI 原生漏洞管理平台

> 原文标题：Intelligent security at ClickHouse speed: How Cogent Security built an AI-native vulnerability management platform
> 原文链接：https://clickhouse.com/blog/cogent-security
> 发布日期：2026-03-24
> 原文作者：ClickHouse

---

## 核心要点

- 从 Postgres 迁到 ClickHouse 后，**1 亿行**上的 P90 查询延迟从 **5 秒降至 0.9 秒**，且**完全没有用任何缓存**（P50 从 2 秒降到 0.3 秒，P99 从 25 秒降到 2.5 秒）。
- Chart Agent 的准确率从**单次生成的 40% 提升到 agentic 循环的 94%**，最后那 12 个百分点（82% → 94%）**不是靠改 agent，而是靠在 ClickHouse 里预计算 projections**——把 agent 要写的查询变简单。
- 数据规模参照：Fortune 500 客户**90 天能产生 100 亿以上数据点**，每天最多 **1 亿条 changelog 事件**；Cogent 为每个客户开一个独立的 ClickHouse database，内含 **100 多张**按不同产品界面优化的表。
- 数据来自 **50 多个来源**（云厂商、漏洞扫描器、Slack/Confluence/Jira 等业务工具），经实体解析构建 Knowledge Graph，再由 dbt 把反规范化表写入 **Iceberg**，最后通过 **ClickHouse Spark Connector** 加载进 ClickHouse。
- 架构是冷热分层的 **data lakehouse**：Iceberg on S3 作为唯一事实来源，ClickHouse 作为服务引擎；建表与布局全部用 ClickHouse dbt 库定义。
- 威胁侧的现实：NVD 已收录**超过 32 万个 CVE**（十年增长 5 倍），平均利用时间（TTE）从 2018 年的 **2.3 年崩到 2026 年的 1.6 天**，而 50% 的最严重漏洞在两个月后仍未修复。

## 导读

这是一篇客户案例，讲一家成立仅半年的安全创业公司怎么把「让 agent 在几十亿条安全发现里秒级检索」这件事做成产品。文章有两层值得读：第一层是数据平台——为什么把 serving 层从 Postgres 换成 ClickHouse，以及他们用 dbt + Iceberg + Spark Connector 拼出的冷热分离链路；第二层是应用层——为什么单次 text-to-SQL 只有 40% 准确率，以及 agentic 循环、查询库、租户记忆、最后靠 projections 把准确率推到 94% 的完整迭代过程。最后那一跳尤其值得记住：**提升 agent 准确率最有效的做法往往不是改 prompt 或换模型，而是改数据模型，让它要写的 SQL 更短**。

---

## 摘要

Cogent Security 用 ClickHouse 以亚秒级速度服务数十亿条安全发现，支撑其 AI 原生漏洞管理平台。从 Postgres 迁移到 ClickHouse 后，在 1 亿行数据上 P90 查询延迟从 5 秒降到 1 秒以内，且没有使用缓存。通过把 agentic 循环架构与 ClickHouse projections 结合起来，Cogent 的 Chart Agent 准确率从 40% 提升到 94%。

随着 AI 让利用软件漏洞变得更快更容易，企业安全团队正在掉队，被那些往往难以部署、用起来也笨拙的单点方案拖住了手脚。

「我们的目标是让企业在威胁态势随 AI 快速变化时仍能跟得上，」[Cogent Security](https://www.cogent.com/) 的创始工程师 Karan Gugle 说。

平台上线才六个月，Karan 说已经有两点很清楚：企业普遍人手不足，却要面对数百万甚至上亿条发现（finding）；而真正修复这些发现的路径，需要大量组织层面的上下文，以及对发现所在系统的深入理解。

「用户需要筛选自己的发现、对数据提问、开始处置风险——在 Cogent 平台上，这些动作都必须显得即时、准确、神奇，才能真正脱颖而出，」Karan 说，「对 agent 来说这一点更明显：它们要为正在狩猎环境中最新威胁、生成合规报告、或修复最关键资产漏洞的用户，处理海量数据。」

在 2026 年 3 月旧金山的一场 ClickHouse meetup 上，Karan 和机器学习工程师 Sagar Maheshwari 分享了 Cogent 如何在 ClickHouse 上构建其数据平台，以及这为 agentic 漏洞管理解锁了什么。

## 不断扩大的威胁鸿沟

漏洞管理问题正在可测量地恶化。美国国家漏洞数据库（NVD）目前收录了超过 320,000 个 CVE，这个数字在最近十年里增长了五倍。而随着 LLM 驱动的工具链兴起，威胁正以一种新的方式加速。

「尝试利用漏洞所需的知识门槛，已经从一名资深系统工程师，降到任何一个有意愿、又能接触到编码 agent 的人，」Karan 说。

数字印证了这一点。2018 年，平均利用时间（mean time-to-exploit，TTE）——漏洞被披露到被主动利用之间的窗口——大约为 2.3 年。到 2026 年，这个数字已经崩塌到仅仅 1.6 天。

![](https://clickhouse.com/uploads/cogentsecurity_mar2026_image1_dcb11c08b5.png)

*自 2018 年以来，平均利用时间（TTE）已从 2.3 年降至 1.6 天。*

在防守一方，安全团队长期人手不足，而「扫描 → 上下文化 → 排优先级 → 修复」这个循环既慢又手动，充满摩擦。多数团队离满足自己的内部 SLA 还差得远，50% 的最严重漏洞在两个月后仍未解决。「这是个相当可怕的现实，」Karan 说。

一旦漏洞被发现，修复工作——向工程团队说明它为什么重要、并找到真正该动手的人——用 Karan 的话说，就像「走钢丝」，既是技术挑战，也是组织和流程挑战。

「这个循环里的一切都必须以机器速度完成，才能对抗 AI 加持的攻击者，」他说，「这正是我们想解决的问题。」

## 大规模的安全数据

Fortune 500 客户仅在 90 天内就可能产生超过 100 亿个数据点，每天最多产生 1 亿条 changelog 事件。为了在图表、筛选器、agent 查询和后端 API 之间可靠地服务这些数据，Cogent 为每个客户提供一个独立的 [ClickHouse](https://clickhouse.com/resources/engineering/what-is-columnar-database) database，内含 100 多张针对不同产品界面优化的表。

数据来自 50 多个来源，包括云厂商、漏洞扫描器，以及 Slack、Confluence、Jira 这类业务工具。由于这些来源彼此割裂，Cogent 的平台会先做实体解析，在客户各数据源之间找到正确的 join key，从而产出对其环境的统一视图。结果是一个 Knowledge Graph，支持在数据之上做图式遍历。

在此之上，dbt 把反规范化的表写进 [Iceberg](https://clickhouse.com/resources/engineering/apache-iceberg)——也就是 Knowledge Graph 的预连接、预聚合视图。这些投影随后通过 [ClickHouse Spark Connector](https://clickhouse.com/docs/integrations/apache-spark/spark-native-connector) 加载进 ClickHouse，这条加载路径可以得到便宜、可调、高度可扩展的算力。所有表的 schema 与布局决策都用 ClickHouse dbt 库定义。

![](https://clickhouse.com/uploads/cogentsecurity_mar2026_image2_5f4b32e866.png)

*Cogent 的数据管道：从摄取一直到由 ClickHouse 驱动的服务层。*

「这很好的地方在于，我们可以把 Iceberg 上的 dbt 转换管道，与 ClickHouse 需要的优化放在一起，」Karan 解释，「比如建好正确的索引、ClickHouse projections、压缩类型等等。」结果是一套干净的冷热分层 [data lakehouse](https://clickhouse.com/resources/engineering/data-lakehouse) 架构：S3 上的 Iceberg 是唯一事实来源，ClickHouse 是服务引擎。

> 💡 **译注**：为什么要把「转换」和「加载」拆在两个引擎里？因为在 lakehouse 里，重活（全量 join、大规模重算）交给 Spark 更划算——算力可以按需扩缩、成本按秒计；而 ClickHouse 的强项是**已经成形**的宽表上的高并发点查与过滤。如果把 join 留到 ClickHouse 查询时做，就会把最贵的算子放到了最需要低延迟的一侧，同时 Spark 那边的弹性算力反而闲置。所以这里的取舍不是「谁更快」，而是「把哪个算子放在哪一层付钱」。

## 为速度而设计

在展示结果之前，Karan 分享了支撑 Cogent 实现大规模快速读取的五条设计原则。

第一条是**查询驱动设计**。「这可能是从传统关系型世界过来时最大的一次思维方式转变，」他说，「你不从实体模型开始。你从产品需要跑的查询开始，然后反推出表该怎么设计。」

第二条是**把一切都反规范化**。Cogent 的 dbt 投影在数据进入 ClickHouse 之前就做好预连接和预聚合，从而消除查询时昂贵的 JOIN 操作。

第三条是使用 [projections](https://clickhouse.com/docs/sql-reference/statements/alter/projection) 和[索引](https://clickhouse.com/docs/primary-indexes)。「这是 ClickHouse 的超能力之一，」Karan 说，「你实际上是在用少量写入放大和额外存储，换取显著更好的过滤性能。」每个 projection 都是同一份数据上的一条额外物理排序顺序，让完全不同的查询模式可以由单张表来服务。

第四条是为每种列类型选择正确的[压缩编解码器](https://clickhouse.com/docs/data-compression/compression-in-clickhouse)——时间戳用 Delta、字符串用 LZ4、冷数据用 ZSTD——以减少读取 I/O 与存储占用。

最后一条是**为一切做基准测试**。「[system.query_log](https://clickhouse.com/docs/operations/system-tables/query_log) 是你的朋友，」Karan 说。

## 亚秒级性能

Cogent 原先基于 Postgres 的配置与现状之间的差距，说明了正确的基础设施能为一个「速度就是巨大差异化因素」的产品带来什么。

「我想强调这有多重要——不只是作为一次基准测试练习，而是对我们的产品和客户，」Karan 说，「安全工具在这种负载下通常会崩掉。当你是一名安全工程师，要在整个组织范围内分诊上百万条发现时，你最不需要的就是一次 25 秒的页面加载。」

|  | P50 | P90 | P99 |
| :---- | :---- | :---- | :---- |
| Postgres | 2 秒 | 5 秒 | 25 秒 |
| ClickHouse（1 亿行） | 0.3 秒 | 0.9 秒 | 2.5 秒 |
| ClickHouse（5 亿行） | 0.6 秒 | 1.8 秒 | 4.2 秒 |
| 目标 | 0.5 秒 | 1 秒 | 3 秒 |

如今，在 1 亿行规模下 98.7% 的查询在三秒内完成，在 5 亿行规模下这一比例是 86.3%。而且正如 Karan 补充的：「这还没有任何后端缓存，甚至没有数据库层面的缓存。」

## 让报表变成对话

基础设施的故事讲完，Sagar 接过话筒，讲述 Cogent 在它之上构建了什么。

「几乎每一个我们合作的客户都需要图表和看板来监控当前与历史风险态势，」他说，「无论是给 GRC、董事会汇报、SLA 跟踪，还是日常可观测性，诸如此类。」传统上，满足这些需求意味着从数据孤岛里导出 CSV、手动配置 BI 工具、在会议前手忙脚乱地把数据拼起来。本该是一个快速答案的问题，却要花掉分析师几天时间。

Cogent 的做法是让报表变成对话。他们的 Chart Agent 接收自然语言请求，生成渲染图表所需的 ClickHouse SQL，[实时](https://clickhouse.com/resources/engineering/what-is-real-time-analytics)查询变更数据捕获（CDC）日志。「只要你能说出你想要什么，我们就能把图做出来，」Sagar 说，「总的来说，我们希望报表以秒计而不是以天计，同时不牺牲准确性。」

第一个版本用的是单次生成的方式——把所有上下文塞进 system prompt，发出用户请求，然后按 Sagar 的说法，「祈祷我们能拿回正确的 SQL」。在一个约 100 条 text-to-SQL 样本的黄金数据集上，这取得了 40% 的准确率。失败模式很明确：由于无法运行查询来验证自己的假设，LLM 会「自信地写出错误的 SQL」，也会被无关上下文带偏。

解决方案是一个包含三个关键组件的 agentic 循环：agentic RAG，用来搜索数据模型并按需拉取相关上下文；一个实时 SQL 执行工具，直接对 ClickHouse 跑查询并看到真实数据；以及交错思考（interleaved thinking），让模型在工具调用之间做推理，而不是一开始就把所有事情规划好、之后即使中间结果提示另一条路也固执己见。结果：在同一个数据集上准确率达到 94%，而单次生成只有 40%。

## 向准确性迭代

由于 Chart Agent 生成的 SQL 是非确定性的，评估很难，但并非不可能。Cogent 使用两种互补的评估方式。Trace 评估用 LLM-as-a-judge 判断 agent 的行为是否正确——是否拉取了相关的 schema、是否跑了中间查询、是否验证了 SQL。

SQL 输出校验是更难的那个评估。在给定同一数据集的情况下，它检查 agent 生成的 SQL 是否产出了与预期 SQL 相同的数据输出。Cogent 评估的是数据输出是否相等，而不是 SQL 字符串是否等价，并用一个小语言模型把预期列映射到生成列。每个测试用例跑三次，取多数投票。「只做对一次是不够的，」Sagar 说，「它必须稳定。」

到了该迭代的时候，加入动态探索数据模型与执行查询的工具——也就是第一个 agentic 版本——把准确率推到了 58%。一个精选的黄金 SQL 模式查询库把它带到 75%，让 agent 可以锚定已验证的模式，而不是从零构思查询逻辑。一个租户记忆库让 agent 能引用过往运行的教训，把它推到 82%。

最显著的一次跃升并不来自 agent 的改动，而是来自数据。「与其强迫 agent 每次从零构建这些，我们在 ClickHouse 里创建了预计算的聚合，也就是我们所说的 projections，」Sagar 解释，「仅仅通过简化 agent 必须写的查询，我们就看到准确率跳到了 94%。」

## 唯一的事实来源

支撑这一切的，是 Cogent 自研的一块基础设施：Ontology Service。

「当数据模型变化时，agent 会撞上一个『这什么鬼』的时刻，因为它被自己的上下文与实际数据之间的差异搞糊涂了，」Sagar 说。Ontology Service 的解法是把数据模型及其语义——描述、枚举、关系——与物理 schema 放在一起。用 Sagar 的话说：「唯一的事实来源，没有漂移。」

企业安全又加了一层复杂性。「客户的环境总是独一无二的，」Sagar 解释，「没有 ontology service 的话，agent 要理解自定义字段及其语义会非常吃力。」Ontology Service 里的按租户叠加（per-tenant overlay）确保 agent 自动看到每个客户完整的有效 schema。

「让数据模型对 agent 友好是一种新范式，」Sagar 说，「我认为它会改变整个行业今后对数据建模的思考方式。」

## 一个良性循环

「ClickHouse 为 AI 解锁的关键就是速度，」Karan 说。

在 Cogent，这种速度在各个层面传播收益。亚秒级查询让迭代式 agentic 循环得以成立——如果数据库跟不上，这类循环根本无法工作。单次查询的低延迟会在整轮 agent 运行中复利叠加。而快速的评估循环让团队能更快把改进交付给客户；跑 100 次数据输出对比、每次做三遍多数投票，需要一个不会把迭代拖成苦役的数据库。

Cogent 发现的良性循环很直白：更快的数据库带来更多工具调用，更多工具调用带来更好的准确率，更好的准确率解锁更复杂的 agentic 模式。对一家正在帮助企业跟上 AI 加速攻击者的公司来说，这个循环就是其他一切的地基。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 $300 免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-224-get-started-today-sign-up&utm_blogctaid=224)

---

## 总结

- **迁移动机是延迟曲线，不是吞吐**：Postgres 在 1 亿行上 P90 要 5 秒、P99 要 25 秒，问题出在所有请求都要在 OLTP 引擎上做全表过滤；ClickHouse 用列存 + 稀疏主键索引把「过滤后聚合」变成顺序扫描，于是 P90 掉到 0.9 秒。
- **「没有缓存」这句话的分量**：Karan 特意强调 98.7% 的查询在无缓存情况下三秒内完成。缓存虽然能修饰数字，但会掩盖长尾——真正决定用户体验的是冷查询的分布，而不是热命中的平均值。
- **五个设计原则可以当作 ClickHouse 建模的检查表**：查询驱动设计（从产品查询反推表）、全反规范化、projections 与索引、按列选 codec、用 `system.query_log` 做基准。其中「查询驱动设计」是从关系型世界迁移时最容易失守的一条。
- **agent 准确率的最大杠杆在数据侧**：40% → 58%（加工具）→ 75%（查询库）→ 82%（租户记忆）→ 94%（projections）。最后 12 个点等于「少让模型写 join 和聚合」，这比换更大的模型便宜得多，也更可复现。
- **评估方法值得抄**：不比较 SQL 字符串，而比较数据输出是否相等（用一个小模型做列映射），每个用例跑三次多数投票。因为同一个结果可以有无数种 SQL 写法，字符串比对会把正确答案判成错的。
- 需要留意的边界：这些数字都来自 Cogent 自身工作负载和营销口径的基准（1 亿 / 5 亿行），并非通用基准；projections 也确实带来了写入放大和额外存储，Karan 在文中明确承认了这笔账。

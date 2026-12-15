# Ongage 为实时邮件营销战略性地转向 ClickHouse

> 原文标题：Ongage's Strategic Shift to ClickHouse for Real-time Email Marketing
> 原文链接：https://clickhouse.com/blog/ongages-strategic-shift-to-clickhouse-for-real-time-email-marketing
> 发布日期：2023-08-23
> 原文作者：Elissa Weve

---

## 核心要点

- Ongage 每天处理约 **5 亿条**消息（客户邮件反馈到用户行为指标），旧数仓（MongoDB + MySQL + Redshift）缺实时能力，已成为明显瓶颈。
- 同样的数据量，SingleStore 的存储成本是 **ClickHouse Cloud 的 6 倍**，且缺少 Materialized View 这一关键能力。
- 一份原本在 MySQL 上要跑 **2–3 小时**、偶尔还会触发系统告警的报表，换成 ClickHouse 后「一眨眼」出结果。
- 迁移几乎没改查询：MySQL 与 Redshift 的表结构相近，加上 ClickHouse 的 MySQL 语法兼容，存量 SQL 基本可直接运行。
- 架构核心是一条链路：S3 → ClickHouse（`S3` 集群函数）→ Materialized View 多表 join 充实 → `SummingMergeTree` 汇总裁剪。
- 选了 ClickHouse Cloud 而非自建，理由依次是：免运维、能直接找写这套技术的人支持、按用量自动扩缩带来成本节省。

## 导读

Ongage 是一家以色列的自动化营销公司，替客户管理数亿联系人、跨 email 与 SMS 渠道大规模投放。它的老架构是 MongoDB + MySQL + Redshift 的组合，每块各司其职，但谁都不提供实时能力，而实时恰恰是「事件触发式自动化」的命门。这篇文章讲的是他们怎么把分析负载迁到 ClickHouse、为什么在评估中淘汰了 SingleStore、为什么选托管版而不是自建，以及最终成型的架构长什么样。对正在给分析型负载换引擎的团队，文中的成本对比、查询兼容性和迁移路径三点最值得对照。

---

实时洞察可以成就也可以毁掉一场数字营销活动。作为一家总部在以色列的自动化营销公司，[Ongage](https://www.ongage.com/) 认识到了这一需求。他们在邮件营销行业掀起变革，为客户管理着数亿联系人的数据，跨 email 与 SMS 等渠道以极大规模执行投放。

但 Ongage 遇到了一个挑战。他们使用的数据仓库无法提供他们所寻求的实时能力。每天处理约 5 亿条消息——从客户邮件反馈到用户行为指标——需要一个健壮的方案。这篇文章深入介绍 Ongage 如何应对这一挑战，并通过迁移到 ClickHouse 提升了分析能力与运营效率。

## Ongage 数据库技术的演进：从局限到实时分析

在 Ongage 技术历程的早期阶段，团队发现自己手里是 MongoDB、MySQL 和 Redshift 的混合体。每个数据库各司其职，但缺少实时能力很快成了明显的瓶颈。据 Ongage 研发副总裁 Roman Raslin 说：「我们现有的数据仓库缺少我们需要的实时能力。这对我们的分析与自动化运营尤其重要，因为即时的事件触发和分析是必不可少的。」这催生了对演进的明确需求，也让他们开始寻找更高效的方案。

Ongage 此前的分析架构严重依赖一个由 AWS RDS 管理和运维的大型 MySQL 集群。随着数据量增长，MySQL 的局限开始显现。性能急剧下降，分析页面的加载时间变得太长。

ClickHouse 由此登场，在数据处理与实时分析能力上提供了显著的跃升。MySQL 仍然被保留，用来处理增长不明显的交易数据，并用于给 ClickHouse 里的数据补充账户名、活动名之类的细节。

让这次过渡变轻松的关键因素之一，是 ClickHouse 内建的 MySQL 引擎。这个能力让 Ongage 团队可以从 MySQL 提取数据，并毫不费力地转成 ClickHouse 的原生表格式。MySQL 引擎不只被用来查询数据，也被用来促成向 ClickHouse 的平滑迁移。

## 在 Ongage 的评估中，ClickHouse 为什么胜过 SingleStore

在选择数据管理方案时，Ongage 的团队并不是来一个就用一个。他们探索了多种方案，SingleStore 是主要竞争者。在一次深入评估中，他们把 SingleStore 与 ClickHouse 放在一起对比，考虑了存储成本和具体特性的可用性。

从成本角度看，ClickHouse 是经济得多的选择。相同数据量下，SingleStore 的存储成本是 ClickHouse Cloud 的 6 倍。考虑到 Ongage 数据密集型的运营方式，这意味着相当可观的开支。

从特性供给看，ClickHouse 有一项 SingleStore 所缺少的明显优势——物化视图（Materialized View）的实现。这个特性极为省时，因为它能把大量事件聚合成一张更小、更易管理的表，从而显著加快查询执行。

不过值得说明的是，对把事务能力放在首位的组织，SingleStore 可能更合适。而 Ongage 要的正是实时分析，这并不是他们的考量因素。综合 Ongage 的具体需求与规划，ClickHouse 显然胜出。

> 💡 **译注**：这里的成本差距不该只读成「单价便宜 6 倍」。SingleStore 的价格里包含的是行存为主、为事务与点查优化的引擎，而 Ongage 的负载是「大量事件按若干 group by 参数持续聚合」——这类负载在列存 + 物化视图下可以做到写入时就把聚合做完，读的时候只扫很小的结果表。所以 6 倍不是折扣，而是引擎与负载是否匹配所导致的成本结构差异；反过来，如果 Ongage 主要跑的是高频单行事务，这个对比结论会立刻倒过来。

## 决定：为什么选 ClickHouse Cloud？

Ongage 选择 ClickHouse Cloud 而不是开源自管版本，是受几个关键因素影响。

首先是云方案的运维效率。Raslin 解释说：「我们在管理 Mongo 集群和 Redshift 集群上花了太多工作和钱。我们不想再在这上面浪费时间了。」尽管他们的 DevOps 团队对自托管驾轻就熟，他们仍认识到选择 ClickHouse Cloud 能省下大量时间与资源。管理 MongoDB 与 Redshift 集群的运维负担本已沉重，能绕开这些麻烦实在太有吸引力。

其次，ClickHouse 支持团队的价值不可低估。他们在 Ongage 加速转型的过程中起了关键作用，提供了重要的提示与澄清，让整个过程更顺畅。这种协作被证明是成功的配方——直接与产品的开发者合作，保证了 Ongage 能充分发挥 ClickHouse 的潜力。正如 Raslin 所说：「毫无疑问，构建这项技术的人最有能力把它用好。」

最后，财务层面也有利于 ClickHouse Cloud。在转型阶段，该服务通过按使用量自动扩缩带来了可观的成本节省，确保资源被高效使用。对 Ongage 的需求来说，这是性能与成本效益的理想平衡。

## ClickHouse 实战：无缝过渡与增强 Ongage 的用例

由于 ClickHouse 与 MySQL 兼容，Ongage 向 ClickHouse 的迁移比预想更顺利，这意味着他们大多数现有查询无需修改就能运行。正如 Raslin 强调的：「考虑到 MySQL 与 Redshift 之间表结构的相似性，查询与我们之前的写法变化不大。」这种兼容性极大地方便了集成，减少了潜在的干扰。

ClickHouse 集成到系统之后，他们确定了两大主要用例。

第一个用例围绕活动分析（campaign analytics）。Ongage 把 ClickHouse 接入了客户已经熟悉的现有 UI。这保证了无缝过渡——用户只觉得速度明显变快，而不用适应新界面。在幕后，他们在 ClickHouse 前面部署了一个新建的微服务，用的是 Node.js。

![Analytics.jpg](https://clickhouse.com/uploads/Analytics_ec486eef36.jpg)

第二个用例聚焦在他们的自动化系统上。Ongage 设计了一套易用的拖拽系统，根据用户交互触发特定动作。举例来说，如果用户点击了某个特定活动，系统会在设定的等待期之后以发送邮件或 SMS 等动作响应。它还可以在执行动作前检查用户分群。关键在于，这套拖拽系统的每个区块都挂着分析数据，让你能鸟瞰它在选定时间范围内的表现。

有意思的是，尽管后端改动很大，这两个用例的 UI 都没有变化。
![Marketing-automation-ongage.png](https://clickhouse.com/uploads/Marketing_automation_ongage_5309175415.png)

ClickHouse 的落地也给 Ongage 带来了实时决策能力。此前，生成关键业务报表是一件耗时且时不时出岔子的事。「我们以前用 MySQL，有时候数仓要花两三个小时才能生成一份报表，有时还会触发系统里的告警。那真是痛苦。」Raslin 说。

而用上 ClickHouse 之后，情况彻底改变。「当我们测试同样的报表在 ClickHouse 上要多久时，大家都惊了。我们跑同一份数据，一眨眼的功夫就拿到了结果。」Raslin 说。ClickHouse 带来的快速数据访问不仅让团队印象深刻，也说服了公司的董事们。这种新获得的效率与速度，让他们能比以往任何时候都更快地做出有依据的决策。

## Ongage 的可扩展架构：用 ClickHouse 做实时分析

为了满足实时数据分析与自动化基础设施的需求，Ongage 的架构随时间不断演进。Ongage 架构的核心是 ClickHouse。

1. 插入原始数据与充实（Insert Raw Data and Enrichment）：他们架构的第一步是把原始数据传输到 S3。然后使用 S3 的集群函数把它立即插入 ClickHouse。与此同时，MySQL 里大约 8 张表通过 MySQL 引擎复制进 ClickHouse，以确保数据保持最新并被充实。这些数据随后被转移到一张 MergeTree 表，并用 exchange 命令使其可用。得益于 ClickHouse 对 MySQL 语法的兼容，这个过程非常顺畅。

2. 物化视图与 SummingMergeTree：他们架构的最后一步，是使用一个由原始数据插入触发的物化视图。这个物化视图跑多次 join 来充实数据，然后写入一张 `SummingMergeTree` 表——这是消费者查询的最终目的地。这一步按不同的 `group by` 参数把全部数据聚合在一起，从而实现快速的分析结果。视用例而定，MySQL 的数据要么是只追加（append-only），要么整体刷新。

![Events collector.png](https://clickhouse.com/uploads/Events_collector_182f981f80.png)

## Ongage 与 ClickHouse 的下一步：前方的路

Ongage 与 ClickHouse 的旅程最初聚焦在分析上，之后把使用范围扩展到了他们的自动化项目。但旅程并未到此结束；他们正积极地想把更多流程迁到 ClickHouse。

这场持续转型的第一步，是把一些遗留管道完整迁移过来。他们计划用 Kafka 做数据流，利用[新推出的 ClickPipes 能力](https://clickhouse.com/blog/clickhouse-cloud-clickpipes-for-kafka-managed-ingestion-service)。

Ongage 计划把更多数据从现有的 Redshift 集群转移到 ClickHouse。他们在 ClickHouse 的实时能力与成本效益上的体验已经表明，这个平台能接管他们目前用 Redshift 做的许多任务。

## 结语

Ongage 向 ClickHouse 的迁移在极短时间内带来了令人印象深刻的结果。不仅系统性能显著改善，报表与实时分析能力也获得了大幅提升。查询迁移的简单性，加上 ClickHouse 在转型过程中的支持，进一步减轻了他们迁移的负担。

凭借 ClickHouse 的可扩展性，处理他们这个量级的数据变得更顺畅。物化视图的使用与 MySQL 引擎的策略性运用提升了数据分析速度，让各层面的决策都更好。

此外，ClickHouse 相对于他们此前系统的成本效益，确保了 Ongage 不仅获得了一个强大的数据处理方案，而且是一个能随数据量增长而持续的方案。随着 Ongage 继续借助 ClickHouse，进一步的性能提升与成本节省都有可观的前景。

了解更多：[https://www.ongage.com/](https://www.ongage.com/)

## 总结

- **换引擎的触发点往往是「某一类查询彻底跑不动」，不是「数据库不够新」。** Ongage 的痛点具体到「报表要 2–3 小时、还会触发告警」，这个描述比「性能不足」有用得多，也直接决定了后续评估该测什么。
- **选型要按负载形态比，而不是按功能清单比。** 同数据量下 6 倍存储成本差、有没有物化视图，这两条对「大量事件持续聚合」的负载是决定性的；换成本文这类场景若以事务为主，结论会反转。
- **MySQL 兼容性是被低估的迁移成本项。** 存量 SQL 基本不用改，加上 MySQL 引擎可同时用于查询和「把表复制过来」，让迁移从重写工程变成了配置工作。
- **托管 vs 自建是一道组织题。** Ongage 的 DevOps 有能力自托管，但仍选了 Cloud，因为已经把太多时间花在 Mongo 和 Redshift 集群的运维上——团队的时间才是稀缺资源。
- **最终架构的形状很典型：** S3 存原始数据、`S3` 集群函数即时导入、MySQL 引擎同步维表、物化视图在写入时做 join 与聚合、`SummingMergeTree` 承接汇总结果。写入时把计算做掉，是这套链路能「一眨眼」出报表的根本原因。

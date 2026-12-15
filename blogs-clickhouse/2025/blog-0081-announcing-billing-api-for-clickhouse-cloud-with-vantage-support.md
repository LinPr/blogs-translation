# ClickHouse Cloud Billing API 正式发布，并已支持 Vantage 集成

> 原文标题：Announcing the Billing API for ClickHouse Cloud with Vantage support
> 原文链接：https://clickhouse.com/blog/announcing-billing-api-for-clickhouse-cloud-with-vantage-support
> 发布日期：2025-03-04
> 原文作者：The ClickHouse & Vantage teams

---

## 核心要点

- ClickHouse Cloud 的 **Billing API** 面向全部用户开放，可编程访问账单与用量数据，不再只能靠控制台看页面。
- 底层数据由 `usageCost` API 提供，粒度为**组织级**（organization level），Vantage 正是基于它做对接。
- Vantage 已接入该 API，按日拉取并处理 ClickHouse 成本数据，支持按组织、用量类型、成本类别等维度过滤与分组。
- 接入后可直接复用 Vantage 已有能力：预算告警、成本异常检测、unit cost（例如「每次查询的单位成本」）、成本报告与活跃资源报告。
- 全文后半段是 Vantage CEO Ben Schaechter 的客座文章，讲清三类典型的成本失控场景：计算扩缩容不当、忘记关停的临时服务、区域间数据出口费用。

## 导读

这篇博文宣布 ClickHouse Cloud 的 Billing API 对全体用户开放，并借 Vantage 的集成案例说明它到底能解决什么问题。前半段是 ClickHouse 的公告，后半段是 Vantage 联合创始人 Ben Schaechter 的客座文章，用 FinOps 的视角拆解了「分析跑得越来越快、账单也涨得越来越快」这件麻烦事。读完你能知道 Billing API 能拿到什么粒度的数据、Vantage 把它变成了哪些报表和告警，以及为什么「成本可见性」本身就是一个工程问题。

---

![billing_api.png](https://clickhouse.com/uploads/Blog_Scaling_Anaytics_Without_Costs_Vantage_202503_FNL_a28b0c2b70.png)

我们很高兴宣布 ClickHouse Cloud 的 Billing API 正式发布，现在所有用户都可以使用。这个新 API 提供了对账单与用量数据的编程式访问能力，让成本的跟踪与管理变得前所未有地容易。有了这项能力，团队可以把 ClickHouse Cloud 的成本数据接入可观测性工具、为财务团队自动化成本报表，甚至为下游客户实现按量计费。无论你是想优化支出、提升财务透明度，还是构建新的成本管理流程，Billing API 都能给你所需的灵活性。

为了展示这个特性的实际影响，我们也很高兴分享来自 Vantage 的客座文章——Vantage 是一个领先的云成本管理平台。Vantage 已经完成了对 ClickHouse Cloud Billing API 的集成，用户可以像管理其它云开支一样，无缝地跟踪和管理 ClickHouse 的成本。借助这个 API，Vantage 展示了什么是「可能性」：把原始账单数据转成可执行的洞察，帮助团队获得更深的成本可见性、优化分析开销、落地更聪明的财务运营。在下面的文章里，Vantage 分享了这次集成如何帮助团队重新掌控云成本。

想了解 API 具体细节的读者可以看[这里](https://clickhouse.com/docs/cloud/manage/api/usageCost-api-reference)的文档。

> 💡 **译注**：为什么一个数据库厂商要专门做一个 Billing API，而不是让你在控制台里查账单？因为 FinOps 的落地形态几乎全是「自动化的」——预算告警、异常检测、按团队摊分、把成本并入已有的云成本大盘。这些都要求成本数据能被机器按固定周期拉取、能按组织/用量类型这样的维度切分。只要数据只能人手从页面导出，它就只能停留在「事后看一眼」，进不了成本治理的回路。`usageCost` 之所以强调「组织级」，也是这个道理：账单天然是按组织结算的，按组织对齐才能和多云账单拼在一起。

## 扩展分析规模而不扩展成本

*作者：Ben Schaechter，Vantage 联合创始人兼 CEO*

越来越多的公司把数据密集型负载迁到 ClickHouse Cloud，因为它在[实时数据处理](https://www.vantage.sh/blog/snowflake-vs-clickhouse-cloud-cost)和成本效率这两个方面都表现得格外出色。与传统的 OLAP 系统不同，ClickHouse 能以亚秒级查询时间处理海量数据集，同时通过[高级压缩](https://clickhouse.com/blog/clickhouse-vs-snowflake-for-real-time-analytics-benchmarks-cost-analysis#storage-efficiency--compression)把存储成本压在低位。在 Vantage，我们自己做过实验，把 ClickHouse 的性能与其它分析型数据库（例如 DuckDB）做过基准对比。我们发现 ClickHouse 的[原始查询速度要快 3 倍](https://www.vantage.sh/blog/clickhouse-local-vs-duckdb)——在云成本分析这个场景上尤其如此，这也正是[我们把它用于自己的分析项目乃至平台本身](https://clickhouse.com/videos/vantage)的原因。

这种性能优势让 ClickHouse Cloud 成为那些大规模运行数据密集型负载的组织的理想引擎。但随着公司持续扩张，跟踪与优化成本的优先级会不断上升——尤其是那些由低效资源规划、缺乏集中式成本可见性带来的隐性支出，累积起来会非常快。

## 规模化的阵痛与增长的代价

没有正确的可见性，团队可能会在低效的计算扩缩容上挣扎，也可能让资源长期利用率不足。此外还有一些隐性成本来源：组织内部新起的服务、导致资源浪费的大量空闲时间，以及昂贵的数据出口费用。

FinOps——也就是财务运营（financial operations）——正是在这里介入，帮助团队盯住成本、做出更聪明的基础设施决策。下面几个场景可以说明成本可见性能帮上什么忙。

### 计算扩缩容不当

ClickHouse Cloud 同时提供[垂直自动扩缩容与手动水平扩缩容](https://clickhouse.com/docs/en/manage/scaling)，但如果缺乏恰当的成本可见性，团队可能会在计算资源上超支，配置出超出实际需要的容量。举例来说，手动水平扩缩容允许团队通过 API 或 UI 调整副本数；然而某个团队成员可能在不了解工作负载模式的情况下多加副本、或者放宽扩缩容上限，结果成本涨了但性能并没有改善。这种情况下，FinOps 的最佳实践——例如设置[预算告警](https://www.vantage.sh/features/budgets)或监控[成本异常](https://www.vantage.sh/features/cost-anomaly-alerts)——能帮团队把这些成本管住。

### 悄悄启动的新服务

ClickHouse Cloud 让启动新资源变得很容易，比如[服务](https://clickhouse.com/docs/cloud/get-started/cloud-quick-start)；但如果没有恰当的治理，团队可能会不小心让闲置服务一直跑着。举例来说，一位开发者为了测试新的查询优化策略，可能开一个副本数很高、存储占用很大的集群，并且为了初始阶段的方便而关掉了空闲自动暂停（idling）。他打算测完就关掉，但正如经常发生的那样——他忘了，这个服务就一直活跃着。计算资源只在活跃时计费，可一旦忘了开启空闲暂停、又忘了关掉这些资源，团队的计算成本就会一路堆上去。把成本可见性加进工作流后，团队可以定期监控[活跃资源](https://www.vantage.sh/features/resource-reports)、检查用量报告，在那些被遗忘或利用率不足的集群变成无谓支出之前把它们识别出来并下线。

### 不断增长的数据出口费用

数据传输成本常常会显著抬高一个组织的整体云开支，处理大规模数据集时尤其如此。往公网传输、或者跨区域传输数据，比同区域的[数据传输](https://clickhouse.com/docs/en/cloud/manage/network-data-transfer?)要贵得多。如果没有恰当的监控，这些数据传输成本会累积成可观的出口费用。团队需要看到能钻到[数据传输这一层](https://www.vantage.sh/blog/how-to-see-aws-data-transfer-pricing-save)的成本报告，才能理解这些费用随时间如何变化。定期检查这类报告，组织才能制定数据传输策略、进而决定如何降低这些成本——要么用压缩之类的手段，要么在传输前先过滤数据。

## Vantage + ClickHouse Cloud = 分析成本的可见性

为了帮团队获得全部分析成本的可见性，我们发布了 ClickHouse Cloud 与 [Vantage](https://www.vantage.sh/) 的集成。为构建这个集成，我们使用了新的 ClickHouse Cloud [usageCost API](https://clickhouse.com/docs/en/cloud/manage/api/usageCost-api-reference)，它在组织层面提供成本与用量数据。Vantage 会安全地拉取并处理 ClickHouse 的每日成本数据，用户可以按组织、用量类型、成本类别等维度[过滤和分组成本](https://docs.vantage.sh/cost_reports#filtering-cost-reports)。

![vantage_dashboard.png](https://clickhouse.com/uploads/vantage_dashboard_a3879c25ef.png)
*Vantage 用量报告，展示 ClickHouse Cloud 的用量与成本*

现在团队可以在 Vantage 里直接自动拉取并可视化 ClickHouse 的成本，并与[多家云厂商的集成](https://www.vantage.sh/integrations)并列——包括他们主云厂商的成本（例如 AWS、Azure、Google Cloud）。团队能拿到全部云成本的完整视图，也更容易管理整体的基础设施规划。除了这次集成，团队还可以用 Vantage 已有的其它能力来：

* 为 ClickHouse Cloud 支出启用成本告警、异常检测与预算通知
* 在 ClickHouse Cloud 成本之上创建[业务指标](https://www.vantage.sh/features/unit-costs)，计算诸如「每次查询的单位成本」这类指标
* 把 ClickHouse 成本纳入[成本报告](https://www.vantage.sh/features/cost-reports)、[活跃资源报告](https://docs.vantage.sh/active_resources)与[按量报告](https://www.vantage.sh/features/usage-based-reporting)，以监控当前正在产生成本的活跃资源

有了这次集成，FinOps 团队与工程团队可以完整看清 ClickHouse Cloud 的成本，从而避开前面提到的那些坑。

## 开始使用 Vantage 与 ClickHouse Cloud 集成

准备好掌控你的分析成本了吗？现在注册一个[免费的 Vantage 账号](http://console.vantage.sh/signup)，并[开始 ClickHouse Cloud 的 30 天免费试用](https://clickhouse.com/cloud)。把两者连起来，就能无缝跟踪、管理并优化你的云支出。也欢迎查看 [Vantage 博客](https://www.vantage.sh/blog/clickhouse-cloud-support)与 [Vantage 文档](https://docs.vantage.sh/connecting_clickhouse)来上手。

---

## 总结

- Billing API 的价值不在「能看账单」，而在「能被程序按周期拉取」，这是成本告警、异常检测、按团队摊分、并入多云成本大盘的前提。
- 粒度决定用法：`usageCost` 给的是组织级、按用量类型与成本类别的数据，适合做聚合与分摊；要定位到具体某条查询的开销，还得靠 `system.query_log` 这类系统表自己算。
- 三类典型失控点值得自查：为测试而放开扩缩容上限却忘了收回、临时服务忘了关空闲暂停、跨区域与公网出口费用。
- 自建还是买：如果只想要一个图表，控制台足够；如果要让成本进入预算流程和工程工作流，接入 Vantage 这类平台比自己写脚本更省事。
- 一个容易被忽略的细节：文章里 Vantage 用的是 `usageCost` API 而非控制台导出，说明「日粒度、可重复拉取」是这套成本治理的地基。

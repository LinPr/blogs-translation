# 五大云数据仓库的成本性能对比

> 原文标题：How the 5 major cloud data warehouses compare on cost-performance
> 原文链接：https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison
> 发布日期：2026-08-24
> 原文作者：Tom Schreiber and Lionel Palacin

---

## 核心要点

- 用同一套 **ClickBench 43 条分析查询**，在 **1B / 10B / 100B** 三种行数规模上，跑了 Snowflake、Databricks、ClickHouse Cloud、BigQuery、Redshift 五套系统。
- 计费不是照价目表除一除，而是用开源的 **CostBench** 管线，把每条查询的实测运行时间套上各家**真实的计算计费模型**，再折算成成本。
- 1B 行时差距还小（ClickHouse Cloud 约 23 秒 / 0.67 美元，BigQuery Enterprise 约 38 秒 / 0.80 美元），**10B 行开始分叉**，100B 行时只剩 ClickHouse Cloud 还留在「又快又便宜」象限。
- 100B 行：ClickHouse Cloud **275 秒 / 约 17.62 美元**；次优的 Databricks（4X-Large）成本性能差 **23 倍**，Snowflake（4X-L）**32 倍**，BigQuery On-Demand 差 **1350 倍**。
- 停在 100B 不是因为 ClickHouse Cloud 到顶（20 节点远未到上限），而是把同一基准推到 1 万亿行以上，对其它系统意味着**多日运行加天价账单**。
- 评分口径是 `成本性能分 = 运行时间 × 成本`，越小越好，最优者归一为 1×。

## 导读

价目表回答不了「同样一份分析负载，哪套仓库每美元性能最高」，因为各家对「计算资源」的定义、计量方式和容量定价都不一样。这篇文章的做法是把变量控制住：同一份生产来源的匿名数据集、同一套 43 条查询、同样的三种规模，各系统都用各自的原生存储格式、不做针对性调优，然后用 CostBench 把实测运行时间折算成可比成本。结论随规模放大而变得越来越单调——1B 行时五套系统还算挤在一个象限里，到 100B 行时只有 ClickHouse Cloud 没被推出「又快又便宜」的区域。读这篇要注意两点：这是厂商自测，且只比计算成本，平台功能面完全不同；但方法论和结果 JSON 都是公开可复现的，这点可以自己验证。

![CostBench 的折算链路：同一份负载跑出原始运行时间后，逐家套用真实计算计费规则（credit / DBU / slot / RPU），得到统一成本，再以运行时间 × 成本归一化排名。](/images/posts/clickhouse/blog-0413-cloud-data-warehouses-cost-performance-comparison/01-flow.svg)

---

> **一句话结论**
>
> 我们在 **1B、10B、100B** 三种行数规模上对 **Snowflake**、**Databricks**、**ClickHouse Cloud**、**BigQuery** 和 **Redshift** 做了基准测试，并套用了各家真实的计算计费规则。
>
> 对于大规模分析负载，**ClickHouse Cloud 的性价比比其它任何系统都好一个数量级**。

## 如何对比云数据仓库的成本性能

你有一份数据集和一组分析查询，也有几套可以跑它们的云数据仓库。问题很直接：

> **在大规模分析负载上，哪套系统能给你最高的每美元性能？**

价目表回答不了这个问题。

[它们做不到](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you)。不同厂商对计算的计量方式不同、对容量的定价方式不同、对「计算资源」的定义也不同，这让它们的数字在面值上根本无法比较。

所以我们把**同一份**源自生产的分析负载，跑遍了五大云数据仓库：

* **Snowflake**
* **Databricks**
* **ClickHouse Cloud**
* **BigQuery**
* **Redshift**

并且在三种规模上跑——**1B**、**10B** 和 **100B** 行——观察成本与性能随数据增长如何演变。

如果你只想要简版，这里先剧透：**成本性能并不会在各系统之间线性伸缩。**

> **ClickHouse Cloud 的性价比比其它任何系统都好一个数量级。**

![Blog-Costs-animation01_small.gif](https://cms.clickhouse-dev.com:1337/uploads/Blog_Costs_animation01_small_de9ac301cc.gif)

想要细节、图表和方法论，往下读。

> **可复现的管线**：
> 本文所有结果都由 [CostBench](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you#before-we-dive-in-how-we-calculate-costs-with-costbench) 生成，那是我们开源且完全可复现的基准测试管线。CostBench 把各家真实的**计算**计费模型套用到原始运行时间上，因此成本对比既准确又可验证。
>
> **存储不是重点**：
> CostBench 也会计算每套系统的**存储成本**，但本文不强调这部分，因为存储定价简单、各家相近，且相对计算成本对分析负载而言可以忽略。
>
> **隐藏的存储优势**：
> 话虽如此，如果你去看图表链接的结果 JSON 里的原始数字，会发现 **ClickHouse Cloud 在存储体积和存储成本上悄悄胜过其它所有系统，且往往差着数量级**，不过这超出了本文的比较范围。

## 交互式基准浏览器

静态图表很适合讲故事，但它们只能触及完整数据集的表面。

所以我们做了个新东西：**一个完全交互式的基准浏览器**，**就嵌在这篇博客里**。

你可以自由组合厂商、档位、集群规模和数据集规模；在运行时间、成本、成本性能排名之间切换；并探索这项研究背后的完整结果。

（原文此处嵌入了一个交互式基准浏览器，可直接在页面上切换厂商、档位、集群规模与数据集规模。在线原文：<https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison>）

如果你想了解这些数字是怎么产出的，全部细节都记录在文末的[附录](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison#appendix-benchmark-methodology)里。

我们先看各系统在每个规模下的表现，从 1B 行开始。

*（如附录所述，我们用标准的 43 条查询 ClickBench 分析负载来评估每套系统。）*

## 1B 行：基准线

> **我们只把 1B 规模当作基准线，而现代数据平台更现实的压力点是 10B、100B 及以上。**
>
> 今天的分析负载动辄在数百亿、数千亿甚至数万亿行上运行。[Tesla 向 ClickHouse 灌入了**超过一千万亿行**](https://clickhouse.com/blog/how-tesla-built-quadrillion-scale-observability-platform-on-clickhouse#proving-the-system-at-scale)做压力测试，而 [ClickPy](https://clickpy.clickhouse.com/)——我们的 Python 客户端遥测数据集——已经超过[两万亿行](https://sql.clickhouse.com/?query=U0VMRUNUCiAgICAgICAgZm9ybWF0UmVhZGFibGVRdWFudGl0eShzdW0oY291bnQpKSBBUyB0b3RhbCwgdW5pcUV4YWN0KHByb2plY3QpIGFzIHByb2plY3RzIEZST00gcHlwaS5weXBpX2Rvd25sb2Fkcw&run_query=true)。

下面的[散点图](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison#how-to-read-the-scatter-plot-charts)展示了五套系统在 10 亿行 ClickBench 跑批下的总运行时间（横轴）与总计算成本（纵轴）。

*（为了清晰我们直接隐藏了刻度标签，数据点的位置完全准确。上面的交互式基准浏览器展示了完整的数值坐标轴。）*

![Blog-Costs.008.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Costs_008_3d74ce58e7.png)

*（图中展示的配置覆盖了每个引擎的完整光谱；[细节见附录](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison#what-configurations-we-compare)。）*

在 1B 行规模下，图表呈现出 3 个清晰的行为[象限](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison#how-to-read-the-scatter-plot-charts)。

| 分类 | 系统 / 档位 | 运行时间 | 成本 |
|---|---|---|---|
| **一大群系统落在理想象限——足够快、价格也合理——但每美元价值差异极大。** | | | |
| 快 & 低成本 | **ClickHouse Cloud**（[9 节点](https://clickhouse.com/blog/clickhouse-parallel-replicas)） | [约 23 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/clickhouse-cloud/results_1B/aws.9.236.parallel_replicas.json) | [约 $0.67](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/clickhouse-cloud/results_1B/aws.9.236.parallel_replicas.json) |
| 快 & 低成本 | **BigQuery Enterprise（capacity）** | [约 38 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/bigquery/results_1B/result_enriched.json) | [约 $0.80](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/bigquery/results_1B/result_enriched.json) |
| 快 & 低成本 | **Redshift Serverless（128 RPU）** | [约 64 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/redshift-serverless/results_1B/enriched_1b.json) | [约 $0.85](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/redshift-serverless/results_1B/enriched_1b.json) |
| 快 & 低成本 | **Databricks（Large）** | [约 80 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/results_1B/clickbench_Large_enriched.json) | [约 $0.62](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/results_1B/clickbench_Large_enriched.json) |
| 快 & 低成本 | **Snowflake（Large）** | [约 127 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/results_1B/large_enriched.json) | [约 $0.85](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/results_1B/large_enriched.json) |
| **这两套速度还行，但价格陡峭。** | | | |
| 快 & 高成本 | **Snowflake（4X-Large）** | [约 45 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/results_1B/4xl_enriched.json) | [约 $4.8](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/results_1B/4xl_enriched.json) |
| 快 & 高成本 | **Databricks（4X-Large）** | [约 59 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/results_1B/clickbench_4X-Large_enriched.json) | [约 $6.1](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/results_1B/clickbench_4X-Large_enriched.json) |
| **BigQuery On-Demand 很快，但按扫描 TiB 计费把它完全推出了主图。** | | | |
| 快 & 高成本（超出图外） | **BigQuery On-Demand** | [约 38 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/bigquery/results_1B/result_enriched.json) | [约 $16.9](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/bigquery/results_1B/result_enriched.json) |
| **这些档位很便宜，但极慢。** | | | |
| 慢 & 低成本 | **Databricks（2X-Small）** | [约 712 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/results_1B/clickbench_2X-Small_enriched.json) | [约 $0.55](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/results_1B/clickbench_2X-Small_enriched.json) |
| 慢 & 低成本 | **Snowflake（X-Small）** | [约 785 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/results_1B/xs_enriched.json) | [约 $0.65](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/results_1B/xs_enriched.json) |

为了直接比较成本效率，下面的图表把运行时间和成本折叠成一个成本性能分（[定义见方法论](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison#how-we-measure-overall-cost-performance-ranking)）：

![Blog-Costs.009.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Costs_009_18d232f919.png)

图景就变得毫无歧义了：

* **ClickHouse Cloud 交出了最强的整体成本性能**；它的**运行时间 × 成本**值最低，其它一切都是以它为基准来比较的。

* **BigQuery（capacity 模式）** 排第二，在这个数据规模下大约比 ClickHouse **差 2 倍**。

* **其它大多数配置很快就掉队**——随着**运行时间 × 成本**攀升，从**差 3–4 倍**一路到 Snowflake 和 Databricks 较大档位的**两位数倍数**。

> 真正的故事在数据增长时才开场。
>
> 按现代标准，1B 行仍然很小；当我们扩展到 10B 和 100B 行，经济性会迅速变化，大多数系统开始明显漂出「快 & 低成本」区域。

## 10B 行：裂缝开始显现

下面的[散点图](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison#how-to-read-the-scatter-plot-charts)展示了五套系统在 100 亿行 ClickBench 跑批下的总运行时间（横轴）与总计算成本（纵轴）。

*（如前所述，为了视觉清晰我们隐藏了刻度标签，数据点位置仍反映真实底层数值。上面的交互式基准浏览器包含完整数值坐标轴。）*

![Blog-Costs.011.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Costs_011_a2429a91bc.png)

*（图中展示的配置覆盖了每个引擎的完整光谱；[细节见附录](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison#what-configurations-we-compare)。）*

在 10B 行规模下，第一次真正的分化出现了。随着运行时间拉长、成本上升，各系统开始漂出「快 & 低成本」[象限](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison#how-to-read-the-scatter-plot-charts)。

| 分类 | 系统 / 档位 | 运行时间 | 成本 |
|---|---|---|---|
| **这是 10B 行下仅剩的两套仍在理想象限的系统，但速度画像差别很大。** | | | |
| 快 & 低成本 | **ClickHouse Cloud**（[20 节点](https://clickhouse.com/blog/clickhouse-parallel-replicas)） | [约 67 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/clickhouse-cloud/results_10B/aws.20.236.parallel_replicas.json) | [约 $4.27](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/clickhouse-cloud/results_10B/aws.20.236.parallel_replicas.json) |
| 快 & 低成本 | **Databricks（Large）** | [约 604 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/results_10B/clickbench_Large_enriched.json) | [约 $4.70](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/results_10B/clickbench_Large_enriched.json) |
| **这些系统还算快，但价格随数据增长陡增。** | | | |
| 快 & 高成本 | **Snowflake（4X-Large）** | [约 135 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/results_10B/4xl_enriched.json) | [约 $14.41](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/results_10B/4xl_enriched.json) |
| 快 & 高成本 | **Databricks（4X-Large）** | [约 188 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/results_10B/clickbench_4X-Large_enriched.json) | [约 $19.28](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/results_10B/clickbench_4X-Large_enriched.json) |
| 快 & 高成本 | **BigQuery Enterprise（capacity）** | [约 350 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/bigquery/results_10B/result_enriched.json) | [约 $11.73](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/bigquery/results_10B/result_enriched.json) |
| **BigQuery On-Demand 跑得还算快，但按需计费模型把它的成本推得很高，远远超出散点图的坐标范围。** | | | |
| 快 & 高成本（超出图外） | **BigQuery On-Demand** | [约 350 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/bigquery/results_10B/result_enriched.json) | [约 $169](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/bigquery/results_10B/result_enriched.json) |
| **成本仍然低，但运行时间漂到几分钟到几小时的范围。** | | | |
| 慢 & 低成本 | **Snowflake（Large）** | [约 1,213 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/results_10B/large_enriched.json) | [约 $8.09](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/results_10B/large_enriched.json) |
| 慢 & 低成本 | **Snowflake（X-Small）** | [约 9,547 秒（2.6 小时）](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/results_10B/xs_enriched.json) | [约 $7.96](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/results_10B/xs_enriched.json) |
| **这两套既比更快的替代方案慢，又比它们贵。** | | | |
| 慢 & 高成本 | **Redshift Serverless（128 RPU）** | [约 1,068 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/redshift-serverless/results_10B/enriched_10b.json) | [约 $13.58](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/redshift-serverless/results_10B/enriched_10b.json) |
| 慢 & 高成本 | **Databricks（2X-Small）** | [约 17,558 秒（4.9 小时）](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/results_10B/clickbench_2X-Small_enriched.json) | [约 $13.66](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/results_10B/clickbench_2X-Small_enriched.json) |

再看[成本性能分](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison#how-we-measure-overall-cost-performance-ranking)，差距就毫不含糊了：

![Blog-Costs.012.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Costs_012_7d7df43431.png)

差距在 10B 行处拉大：

* **ClickHouse Cloud 仍是明确的领先者**，以很大优势守住成本性能榜首。

* **次优的系统已经被远远甩开**，比 ClickHouse **差 7–13 倍**（Snowflake 4X-L、Databricks Large、Databricks 4X-Large）。

* **BigQuery Enterprise** 掉得更远，大约**差 14 倍**。

* 再往后，一切都塌进长尾，**差几十到几百倍**，包括 Redshift Serverless（128 RPU）、Snowflake L、BigQuery On-Demand、Snowflake X-Small 和 Databricks 2X-Small。

> 在 10B 行规模上，经济性急剧分化：ClickHouse Cloud 的价值比其它任何系统都好一个数量级。

## 100B 行：真正的压力测试

下面的[散点图](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison#how-to-read-the-scatter-plot-charts)展示了五套系统在 1000 亿行 ClickBench 跑批下的总运行时间（横轴）与总计算成本（纵轴）。

*（如前所述，为了视觉清晰我们隐藏了刻度标签，数据点位置仍反映真实底层数值。上面的交互式基准浏览器包含完整数值坐标轴。）*

![Blog-Costs.014.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Costs_014_291362ced8.png)

*（图中展示的配置覆盖了每个引擎的完整光谱；[细节见附录](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison#what-configurations-we-compare)。**由于两个轴都是对数刻度，纵向和横向的跳变比看起来更大。**）*

在 100B 行规模下，分化变得戏剧化。即便在这个规模，ClickHouse Cloud 仍是唯一稳稳留在「快 & 低成本」区域的系统。

其它每个引擎都已被牢牢推进「慢 & 高成本」，运行时间落在几分钟到几小时的范围，成本则高出一个数量级。

| 分类 | 系统 / 档位 | 运行时间 | 成本 |
|---|---|---|---|
| **ClickHouse Cloud 是 100B 行下唯一既快又低成本的系统；也是唯一留在效率区的系统。** | | | |
| 快 & 低成本 | **ClickHouse Cloud**（[20 节点](https://clickhouse.com/blog/clickhouse-parallel-replicas)） | [约 275 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/clickhouse-cloud/results_100B/aws.20.236.parallel_replicas.json) | [约 $17.62](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/clickhouse-cloud/results_100B/aws.20.236.parallel_replicas.json) |
| **其它所有系统在 100B 行下都落进「慢 & 高成本」象限，比 ClickHouse 更慢，而且贵得多。** | | | |
| 慢 & 高成本 | **Databricks（4X-Large）** | [约 1,049 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/results_100B/clickbench_4X-Large_enriched.json) | [约 $107.69](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/results_100B/clickbench_4X-Large_enriched.json) |
| 慢 & 高成本 | **Snowflake（4X-Large）** | [约 1,212 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/results_100B/4xl_enriched.json) | [约 $129.26](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/results_100B/4xl_enriched.json) |
| 慢 & 高成本 | **BigQuery Enterprise（capacity）** | [约 3,870 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/bigquery/results_100B/result_enriched.json) | [约 $126.52](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/bigquery/results_100B/result_enriched.json) |
| 慢 & 高成本（超出图外） | **BigQuery On-Demand** | [约 3,870 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/bigquery/results_100B/result_enriched.json) | [约 $1,692.84](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/bigquery/results_100B/result_enriched.json) |
| 慢 & 高成本 | **Redshift Serverless（128 RPU）** | [约 5,016 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/redshift-serverless/results_100B/enriched_100b.json) | [约 $55.06](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/redshift-serverless/results_100B/enriched_100b.json) |
| 慢 & 高成本 | **Databricks（Large）** | [约 11,821 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/results_100B/clickbench_Large_enriched.json) | [约 $91.94](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/results_100B/clickbench_Large_enriched.json) |
| 慢 & 高成本 | **Snowflake（Large）** | [约 21,119 秒](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/results_100B/large_enriched.json) | [约 $140.80](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/results_100B/large_enriched.json) |

*（Snowflake 和 Databricks 的最小仓库规格没有列在这里；在 100B 行下它们会跑上好几天，远超本次比较的范围。）*

而[成本性能分](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison#how-we-measure-overall-cost-performance-ranking)视图让这个差距无法被忽略：

![Blog-Costs.015.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Costs_015_a93e315273.png)

在 100B 行规模下，成本性能的差距显著扩大：

* **ClickHouse Cloud 仍是明确的领先者（整体成本性能最佳）。**

* 次优的系统 **Databricks（4X-Large）** 已经掉到**差 23 倍**。

* **Snowflake（4X-L）** 紧随其后，**差 32 倍**。

* **BigQuery Enterprise、Redshift Serverless（128 RPU）、Databricks（Large）和 Snowflake（L）** 落在**差几百倍**的区间。

* **BigQuery On-Demand** 塌到图表最底部，**差 1,350 倍**。

> 我们停在 **1000 亿行**，不是因为 ClickHouse Cloud 撞到了上限（[它没有](https://clickpy.clickhouse.com/)），而是因为把同一基准推到 **1 万亿行**及以上，对其它大多数系统就意味着**高昂到难以承受的成本**或数天的运行时间。
>
> 在 100B 规模下，好几套仓库单跑一次 ClickBench 就已经要花 **100–1700 美元**的计算费用，而更小的档位会跑上好几天。

## 谁的性价比最好？

我们从一个简单的问题出发，现在可以用数据来回答：

> 在大规模分析负载上，哪套系统能给你最高的每美元性能？

随着规模推向 10B、再到 100B 行，趋势变得不可错认：每一套主流云数据仓库都在向「慢 & 高成本」漂移。

**只有一套例外。**

从所有规模来看，包括 100B 行的压力测试，**ClickHouse Cloud 是唯一始终锚在「快 & 低成本」的系统**，而其它系统要么更慢、要么更贵、要么两者兼有。

![Blog-Costs-animation01_small.gif](https://cms.clickhouse-dev.com:1337/uploads/Blog_Costs_animation01_small_de9ac301cc.gif)

> **对于大规模分析负载，ClickHouse Cloud 的性价比比其它任何系统都好一个数量级。**

而最关键的一点是：Snowflake 和 Databricks 早就到了它们的硬上限，也就是它们能提供的最大仓库规格。

ClickHouse Cloud 没有这样的天花板。

我们停在 20 个计算节点，不是因为 ClickHouse Cloud 触到限制，而是因为结论已经足够决定性。

如果你想看我们到底怎么跑这个基准测试的，完整方法论在下面的附录里。

## 附录：基准测试方法论

这一节给出我们如何运行基准测试、以及如何跨五套系统归一化定价的完整细节。

### 基准测试设置

这项分析基于 [ClickBench](https://benchmark.clickhouse.com/)，它使用一份**[源自生产的匿名数据集](https://github.com/ClickHouse/ClickBench/?tab=readme-ov-file#overview)**和 **43 条真实分析查询**（点击流、日志、看板等），而不是合成数据。

但标准数据集只有约 1 亿行，按今天的标准很小。今天的数据集常常是几十亿、几万亿甚至几千万亿行。[Tesla 向 ClickHouse 灌入了超过一千万亿行](https://clickhouse.com/blog/how-tesla-built-quadrillion-scale-observability-platform-on-clickhouse#proving-the-system-at-scale)做负载测试，而 [ClickPy](https://clickpy.clickhouse.com/)——我们的 Python 客户端遥测数据集——已经超过[两万亿行](https://sql.clickhouse.com/?query=U0VMRUNUCiAgICAgICAgZm9ybWF0UmVhZGFibGVRdWFudGl0eShzdW0oY291bnQpKSBBUyB0b3RhbCwgdW5pcUV4YWN0KHByb2plY3QpIGFzIHByb2plY3RzIEZST00gcHlwaS5weXBpX2Rvd25sb2Fkcw&run_query=true)。

为了理解成本与性能随数据增长如何演变，**我们把 ClickBench 扩展到 1B、10B 和 100B 行**，并在三种规模上重跑了完整的 43 条查询基准。

*为保持结果公平与可复现，我们遵循标准的 [ClickBench 规则](https://github.com/ClickHouse/ClickBench/?tab=readme-ov-file#overview)：不做调优、不做引擎专属优化、不修改计算资源的最小/最大配置。这确保所有结果反映的是各系统开箱即用的表现，没有手工调参或针对负载的技巧（例如用物化视图预计算聚合）。*

为了让计费模型互不兼容的各系统之间结果可比，我们用了配套文章里的 [CostBench 框架](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you#before-we-dive-in-how-we-calculate-costs-with-costbench)。它取每条查询的原始运行时间，套用每个厂商真实的计算定价模型，产出一份统一数据集，包含每套系统上每条查询的**运行时间与计算成本**，外加**存储成本和系统元数据**。

### 我们比较哪些配置

虽然交互式基准浏览器允许你比较*所有*档位和集群规模，但在本文里我们保持比较简单一致：

* **[Snowflake](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you#snowflake) 和 [Databricks](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you#databricks-sql-serverless)**：各包含三个仓库规格——**最小**、**中等**和**最大的** Enterprise 级规格——以覆盖它们的完整实用光谱。*（更多 Snowflake 专属细节，包括 Gen 2 仓库、QAS 和新的仓库规格，见下面的说明。）*

* **[ClickHouse Cloud](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you#clickhouse-cloud)**：ClickHouse Cloud 没有固定的仓库形态，所以不存在「小 / 中 / 大」档位。我们改为对每种数据集规模使用**一套固定的 ClickHouse Cloud Enterprise 级配置**。

* **[BigQuery](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you#bigquery)**：BigQuery 在图表中出现两次，因为它是一个完全 serverless 的系统、没有集群规模的概念，但提供两种计费模型。我们跑一次负载（基础容量 2000 slots），然后用两种方式给同样的运行时间定价：Enterprise（按**slot 容量**计费）和 **On-demand**（按扫描 TiB 计费）。

* **[Redshift Serverless](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you#redshift-serverless)**：Redshift Serverless 只出现一次，因为它同样没有仓库规格或档位。我们使用**默认的 128 RPU 基础配置**。

在适用的情况下，所有定价都取自同一个云厂商和区域（AWS us-east）；BigQuery 是例外，使用 GCP us-east。

当厂商提供多个定价档位时（例如 Enterprise 与 Standard/Basic），为一致性我们使用 Enterprise 档，但相对的成本性能差异在各档之间大体一致。你可以在交互式基准浏览器里探索其它档位来验证这一点。

这让比较在 1B、10B 和 100B 行上保持公平、可解释、前后一致。

### 关于 Snowflake Gen2、QAS、新仓库规格和 Interactive Warehouses 的说明

本次基准测试我们使用的是 **Snowflake 标准的 Gen 1 仓库**，它们目前仍是大多数区域的默认配置。

[Gen 2 仓库](https://docs.snowflake.com/en/en/user-guide/warehouses-gen2)在相同 T 恤尺码下每小时[多消耗 25–35% 的 credit](https://www.snowflake.com/legal-files/CreditConsumptionTable.pdf)，且可用性因云和区域而异，所以聚焦 Gen 1 能让比较在不同环境间保持一致。

我们也**没有启用 Snowflake 的 Query Acceleration Service（[QAS](https://docs.snowflake.com/en/user-guide/query-acceleration-service)）**。
QAS 在仓库之上叠加**serverless 弹性算力**，可以加速尖峰型或扫描密集的查询片段，但因为它[引入了额外的计费维度](https://docs.snowflake.com/en/user-guide/query-acceleration-service#query-acceleration-service-cost)，我们把它排除在本研究之外，以保持干净、基线的比较。

Snowflake 还推出了**比 4X-Large 更大的仓库规格**——[具体来说](https://docs.snowflake.com/en/user-guide/warehouses-overview#warehouse-size)是 **5X-Large** 和 **6X-Large**。它们[在 2024 年初发布](https://docs.snowflake.com/en/release-notes/performance-improvements-2024)，之后扩展到各个云，但 4X-Large 仍是最广泛使用的上层规格，所以我们选择它作为本文的最大规格。

Snowflake 的 [Interactive warehouses](https://docs.snowflake.com/en/user-guide/interactive)（预览中）针对低延迟、高并发负载做了优化。它们每小时的[定价低于](https://www.snowflake.com/legal-files/CreditConsumptionTable.pdf)标准仓库（例如 XS 档 0.6 vs 1 credit/小时），但它们对 [SELECT 查询强制 5 秒超时](https://docs.snowflake.com/en/user-guide/interactive#limitations-of-interactive-warehouses)，并且有 [1 小时的最短计费周期](https://docs.snowflake.com/en/user-guide/interactive#cost-and-billing-considerations)，每次恢复都会触发一次完整的最短计费。

> Snowflake 提供了许多相互影响的性能变量——Gen 1 与 Gen 2、QAS、5XL/6XL 档位、Interactive Warehouses。我们有意避免把它们混进初始基准测试，以保持比较干净。后续会有一篇专门针对 Snowflake 的文章深入探讨这些配置。

### 关于热运行与冷运行的说明

遵循 ClickBench 的做法，我们报告**热**运行时间，定义为三次运行中的最佳值，并且**在所有存在查询结果缓存的地方都关掉了缓存**。冷启动基准测试不包含在内：云仓库在数据缓存行为上差异极大，而且多数不允许重置操作系统级页缓存或按需重启计算资源。由于冷条件无法标准化，它们既不会产生公平的结果，也不会产生可复现的结果。

### 关于原生存储格式的说明

本次基准测试中，每套系统都用**其查询引擎的原生存储格式**评估，例如 ClickHouse Cloud 里的 MergeTree、Databricks 上的 Delta Lake、Snowflake 专有的 micro-partition 格式，以及 BigQuery 的 Capacitor 列式存储。这确保我们是在每个引擎被设计与优化的条件下测量它。

顺便提一句，包括 Snowflake 和 ClickHouse Cloud 在内的多套系统也能直接查询 Delta Lake、Apache Iceberg 或 Apache Hudi 这类开放表格式。但本研究严格聚焦原生性能与成本。我们计划另做一次在开放表格式上比较这些引擎的基准测试，敬请关注。

### 关于计量粒度的说明

为了让五套系统之间的比较保持一致，我们做了一处简化：

**我们假设所有系统都以完美的按秒粒度计费计算资源。**

现实中，如[配套文章](https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you)详述的那样：

* Snowflake、Databricks 和 ClickHouse Cloud 只在空闲超时之后才停止计费，而且当仓库/服务在运行时，各自都有 **1 分钟的最短计费**。

* BigQuery 和 Redshift Serverless **按秒**计量用量，但仍然适用**最短计费窗口**（例如 BigQuery 对 slot 消耗的 1 分钟最短计费；Redshift Serverless 对 RPU 使用量的 1 分钟最短计费）。

### 关于范围与功能差异的说明

这项分析只看一个问题：

> 随着数据规模增长，跑一套分析负载要花多少钱？

为保持比较干净，我们有意**只聚焦 43 条查询基准的计算成本**。我们**不**尝试比较更广泛的平台功能（治理、生态集成、负载管理、lakehouse 能力、ML 工具等），尽管这些会间接影响厂商的计算定价。

### 我们如何衡量「整体成本性能排名」

为了比较计费模型完全不同的系统，我们用一个简单、与规模无关的指标：

`成本性能分 = 运行时间 × 成本`

*（越小越好）*

这个指标抓住了成本性能排名背后的直觉：

* **快的系统得分更好**
* **便宜的系统得分更好**
* **慢或贵的系统分数会立刻爆表**
* **成本与运行时间是复利关系**；两者的低效会互相放大

它直接回答了我们关心的问题：

> **这套系统完成这份负载要花多大代价？**

我们把所有结果归一化，让**最好的系统成为基线（1×）**，其它系统都显示为**差 N 倍**，使排名一眼可比。

> 💡 **译注**：为什么用「运行时间 × 成本」而不是「成本 ÷ 运行时间」这类看起来更直觉的性价比公式？因为这里要回答的是「跑完这份负载总共要付多少钱」，而成本本身已经包含运行时间（按秒计费的系统跑得越久越贵，所以两项高度相关）。相乘等价于把这个相关性强度的平方计入分数：一台机器慢一倍，往往既让账单上多出一倍的计算时长、又让同一次跑批里并发需求上升，两项同时恶化，于是分数按平方级拉开。这也解释了为什么 100B 行下差距会从「几倍」跳到「几百倍」——它不是某个系统突然变慢，而是慢与贵在乘号两侧同时放大。反过来，如果你的负载是隔夜批处理、对延迟不敏感，这个指标会系统性低估「慢但便宜」的档位，看排名时要自己换算一下。

### 如何阅读散点图

关于前面几节里「总运行时间 vs 总计算成本」散点图的两点快速说明：

* **两个轴都是对数刻度。** 在更大的数据量下，系统之间的差异跨越数量级，所以 log–log 视图能让一切保持可读。

* **为了让图一眼好读，我们叠了四个象限**（「快 & 低成本」「快 & 高成本」等）。这些象限**纯粹是视觉辅助**，**不是**基于中位数或任何统计切分点，只是帮读者定位的简单办法。

有意思的是，随着数据集增长，各系统如何在象限之间移动。

## 总结

- **结论的形态是「差距随规模放大」**：1B 行时 ClickHouse Cloud 只领先 2 倍左右，10B 行拉开到 7–13 倍，100B 行次优系统已经差 23 倍、最差 1350 倍。判断该不该换仓库，该看你现在的数据量和三年后的数据量，而不是今天的基准。
- **方法论的可信点在于「套真实计费模型」**：CostBench 不是拿运行时间乘一个单价，而是分别套 Snowflake credit、Databricks DBU、BigQuery slot / 扫描 TiB、Redshift RPU，并计入最小计费窗口。这一点让「按扫描量计费在 100B 行会失控」这类结论有了具体数字（BigQuery On-Demand 单次跑批 1692.84 美元）。
- **成本性能分是 `运行时间 × 成本`，不是性价比排名**：它把「慢」和「贵」都当作惩罚，且两者复利放大。所以一个便宜但跑 21,119 秒的档位会排到很后面，这与「省钱」的直觉并不总一致——如果你的负载是隔夜批处理，慢但便宜可能是对的。
- **比较范围的边界要说清**：这篇只比计算成本，不比治理、生态、负载管理、lakehouse 能力和 ML 工具，也不含冷启动与存储成本。原文明说 ClickHouse Cloud 在存储体积与成本上也有优势，但没展开。
- **厂商自测的自证问题**：这是 ClickHouse 官方发布的对比，Snowflake 与 Databricks 用的是 Gen 1 仓库、未开 QAS、最大到 4X-Large，这些选择都写明了理由，但也确实把对手放在了下限配置上。好在 ClickBench、CostBench 与全部结果 JSON 都是公开的，可复现性是这套结论最值得依赖的部分。
- **一句话概括**：把「价目表不可比」这个问题真正解决的办法，是拿同一份负载跑一遍、再按各家真实计费规则折算；而一旦这么做并把规模推到千亿行，答案就只剩一个还在「又快又便宜」的象限里。

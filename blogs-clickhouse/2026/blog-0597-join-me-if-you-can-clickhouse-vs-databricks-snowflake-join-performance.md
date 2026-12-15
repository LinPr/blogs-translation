# 别躲了，来 join 吧：ClickHouse vs. Databricks vs. Snowflake（上篇）

> 原文标题：Join me if you can: ClickHouse vs. Databricks vs. Snowflake - Part 1
> 原文链接：https://clickhouse.com/blog/join-me-if-you-can-clickhouse-vs-databricks-snowflake-join-performance
> 发布日期：2026-04-17

---

## 核心要点

- 用**别人设计的**公开 benchmark（咖啡连锁主题、17 条 join 密集型查询）在 ClickHouse Cloud 上原样重跑，从 **7.21 亿行到 72 亿行**三个量级上，ClickHouse 都是**更快也更便宜**。
- 全程**零调优**：没改查询（仅 Q6、Q10、Q15 做了少量方言语法调整）、没改表结构、没加索引、没调 settings。
- 500m 量级上多数查询 **1 秒内**完成，ClickHouse 稳定比对照组快 **3–5 倍**；1b 量级上 join + 聚合 + 排序 **17 亿行只需约半秒**，对手需要 **5–13 秒**。
- 测法用到了 ClickHouse Cloud **Warehouses**：数据只导入一次，然后在共享同一份数据上拉起 2/4/8/16 节点、每节点 30 核 120GB 的多套服务并行跑，同时验证 **Parallel Replicas**（多计算节点并行处理单条查询）。
- 每条查询跑 **5 次取最快**，以公平反映热缓存性能；Cloud 结果取 **Scale 档**、AWS `us-east-2`、**25.4.1** 版本（默认开启 parallel replicas）。
- 局限也很清楚：这是 2–3 表、17 条查询的实用性 join 负载，不是 TPC-H；作者预告下篇会拿出 ClickHouse 专属优化手段，并给出最高 8 表 join 的 TPC-H 结果。

## 导读

这篇文章回应一句流传很广的说法——「ClickHouse 做不了 join」。作者的应对方式是把别人的作业拿来做：一个由第三方设计的、用于对比 Databricks 与 Snowflake 在 join 密集型查询上成本与性能的咖啡连锁数据集 benchmark，数据、17 条查询、图表风格全部沿用，只把引擎换成 ClickHouse Cloud。文中给出 500m / 1b / 5b 三个数据量级下的总成本、总耗时、单查询成本与单查询耗时，并按原帖惯例把明显更慢的 Q10、Q16 单独成图。读它有两个用途：一是看 ClickHouse 在无调优条件下的 join 基线，二是把这套**可复现**的 benchmark 拿来在自己的数据上跑一遍。

## TL;DR

我们拿了一个公开的 benchmark——它在 Databricks 与 Snowflake 上测试 join 密集型 SQL 查询——把完全相同的查询跑在 ClickHouse Cloud 上。<br/><br/>从 7.21 亿行到 72 亿行，ClickHouse 在每一个量级上都**更快、更便宜**。

## 「ClickHouse 做不了 join。」来测一测

先把话说清楚：**这不是我们做的 benchmark**。

有人设计了一个[咖啡店主题的 benchmark](https://github.com/JosueBogran/coffeeshopdatageneratorv2)，用来[对比在 Databricks 与 Snowflake 上运行 join 密集型查询时的成本与性能](https://www.linkedin.com/pulse/databricks-vs-snowflake-gen-1-2-sql-performance-test-day-bogran-ddmhe/)，覆盖不同算力规格。benchmark 作者公开了完整数据集与查询集。

出于好奇，我们拿同一个 benchmark，把数据导入 ClickHouse Cloud，用相近的实例规格，跑了原来的 17 条查询。大部分查询涉及 join，我们没有重写它们（第 6、10、15 条为了适配 ClickHouse SQL 方言做了少量语法改动）。

> 我们**完全没有做任何调优**——没调查询，也没在 ClickHouse 侧做任何调整（没有改表结构、索引、settings 等）。

下次再有人说「ClickHouse 做不了 join」，**把这篇文章发给他就行**。

过去 6 个月我们一直在[让 ClickHouse 的 join 性能发生根本性改善](https://youtu.be/gd3OyQzB_Fc?si=Fso5oedhSHYYW16L&t=137)，这篇文章是你第一次看到我们走了多远。（*剧透：真的很快。而且真的很便宜。而且我们才刚刚开始。*）

我们会带你走一遍我们怎么跑这个 benchmark、你怎么自己跑，然后逐个过三个数据量级的完整结果：7.21 亿行、14 亿行、72 亿行。

最后给一个简单的结论：ClickHouse 能做 join，而且能做得很快。

## 如何复现

所有东西都在 [coffeeshop-benchmark GitHub 仓库](https://github.com/ClickHouse/coffeeshop-benchmark/tree/main)里，包括全部 [17 条 benchmark 查询](https://github.com/ClickHouse/coffeeshop-benchmark/blob/main/clickhouse-cloud/queries.sql)、脚本，以及[执行 benchmark 的说明](https://github.com/ClickHouse/coffeeshop-benchmark/tree/main/clickhouse-cloud#clickhouse-cloud-benchmark-runner)。我们也在[一个公开的 S3 bucket 里发布了完整的 coffeeshop-benchmark 数据集](https://github.com/ClickHouse/coffeeshop-benchmark/tree/main?tab=readme-ov-file#get-the-data)，这样你可以跳过生成数据的步骤，直接开始测 ClickHouse Cloud vs. Snowflake vs. Databricks。

整个[benchmark 是自动化的](https://github.com/ClickHouse/coffeeshop-benchmark/tree/main/clickhouse-cloud#clickhouse-cloud-benchmark-runner)：拉起一个 ClickHouse Cloud 服务，用环境变量设置好凭证，然后带上你的集群规格和[每计算单元价格](https://clickhouse.com/pricing)跑一条命令。

点一下按钮。去泡杯咖啡。结果就好了。

每条查询我们跑 5 次并取最快的一次，以公平反映热缓存性能。[查看完整结果。](https://github.com/ClickHouse/coffeeshop-benchmark/tree/main/clickhouse-cloud/results)

---

## 想自己试一把？

几分钟内就能拉起你自己的 ClickHouse Cloud 服务，端到端跑一遍这个 benchmark。没有环境搭建的烦恼，还有 300 美元免费额度助你起步。

[注册](https://console.clickhouse.cloud/signUp?loc=global-blog-cta&utm_blogctaid=402)

---

## 一份数据，多次运行：我们如何做规模化基准测试

为了加快 benchmark 过程，我们利用了 [ClickHouse Cloud Warehouses](https://clickhouse.com/blog/introducing-warehouses-compute-compute-separation-in-clickhouse-cloud)——这个特性让你能在一份共享数据集之上拉起多个计算服务。

我们把数据导入一次，然后拉起不同规格的额外服务，**改变节点数、CPU 核数与内存**，用不同的硬件与成本配置来做基准测试。

因为一个 ClickHouse Cloud Warehouse 内的所有服务共享同一份数据，我们可以一次在所有配置上跑同一个 benchmark，不需要重新加载任何数据。

这也让我们测试了 [ClickHouse Cloud 的 Parallel Replicas](https://clickhouse.com/docs/deployment-guides/parallel-replicas) 特性——**多个计算节点并行处理单条查询**，从而更快拿到结果。

{{< figure src="/images/posts/clickhouse/blog-0597-join-me-if-you-can-clickhouse-vs-databricks-snowflake-join-performance/01-flow.svg" caption="Warehouse 的测法：数据集只导入一次，2/4/8/16 节点四套规格的服务共享读取同一份 Sales、Products、Locations，因此不同算力配置可以在同一时刻并行跑同一组查询。" >}}

> 💡 **译注**：为什么 Warehouses 对这类横向对比特别关键？传统做法换规格要重新灌一遍数据，不同配置之间的耗时差异里就混进了「导入抖动」和「缓存冷热不同」两个噪声源。共享同一份底层数据后，唯一变化的变量就是算力（节点数/核数/内存），benchmark 的可比性才成立；这也是文中能同时测 Parallel Replicas 的原因——它改变的正是「一条查询如何切分到多个节点」。

## Benchmark 结构

原始 benchmark 分两部分发在 LinkedIn 上（[第 1 部分](https://www.linkedin.com/pulse/databricks-vs-snowflake-sql-performance-test-day-1-721m-bogran-lsboe/)与[第 2 部分](https://www.linkedin.com/pulse/databricks-vs-snowflake-gen-1-2-sql-performance-test-day-bogran-ddmhe/)），用的是模拟全美咖啡连锁订单的合成数据。它对主事实表测试了三个数据量级：

| 规模因子 | 事实表（Sales）总行数 |
|--------|------------|
| 500m   | 7.21 亿       |
| 1b     | 14 亿       |
| 5b     | 72 亿       |

三个量级都使用同一个[星型模型](/resources/engineering/real-time-analytics-star-schema-joins)，包含**三张表**：

* **Sales**：主事实表（订单）
* **Products**：产品维表
* **Locations**：门店／地点维表

[benchmark 由 17 条 SQL 查询组成](https://github.com/JosueBogran/coffeeshopdatageneratorv2/blob/2a99993b6bca94c0bc04fae7c695e86cd152add1/Performance%20Test%20Queries.sql)，多数涉及事实表与一张或两张维表之间的 **join**。所有查询**串行**执行。

原 benchmark 第 1 部分覆盖较小的 7.21 亿行量级，第 2 部分补充了 14 亿与 72 亿行量级的结果。

本文镜像原 benchmark 文章的结构与版式：同样的查询、同样的图表风格、同样的顺序，只是重新跑一遍以对比 ClickHouse Cloud vs. Snowflake vs. Databricks。每个量级我们报告：

* **总成本**（美元）
* **总运行时间**（秒）
* **单查询成本**（不含 Q10 与 Q16）
* **单查询秒数**（不含 Q10 与 Q16）
* **单查询成本**（仅 Q10 与 Q16）
* **单查询秒数**（仅 Q10 与 Q16）

查询 10 与 16 明显比其他查询慢得多，若放在同一张图里会压缩其他查询的坐标尺度。这就是原帖把它们单列的原因。

原始 benchmark 同时包含「Clustered」与「Non-clustered」两个变体（这里的「Clustered」指数据经过物理排序与共置以提升查询性能，对大表尤其明显）。为保持一致，本文只报告 **Clustered** 的结果。

> **方法与设置：**<br/><br/>原 benchmark 的结果看起来是热运行。我们每条查询跑 5 次并取最快的一次，以公平反映热缓存性能。<br/><br/>这里展示的所有结果基于 ClickHouse Cloud [Scale 档](https://clickhouse.com/pricing?plan=scale&provider=aws&region=us-east-1&hours=8&storageCompressed=false)，服务部署在 AWS `us-east-2` 区域。[完整结果](https://github.com/sdairs/coffeeshop-benchmark/tree/main/clickhouse-cloud/results)还包含 Enterprise 档的成本，对比下来同样有优势。<br/><br/>所有服务运行 ClickHouse **25.4.1**，默认启用 parallel replicas。

> **Note**
> 下文图表按原样给出，不再逐图评论。所有背景在原始 LinkedIn 帖子里，我们会在最后给出明确结论。

在下图中，ClickHouse Cloud 的结果遵循标签格式 `CH 2n_30c_120g`，其中：

* `2n` = 计算节点数
* `30c` = 每节点 CPU 核数
* `120g` = 每节点内存（GB）

所有服务配置都是每节点 30 核、120 GB 内存，测试了 4 种服务规格：2、4、8、16 个计算节点。

Databricks（如 `DBX_S`）与 Snowflake（如 `SF_S_Gen2`）的标签含义未变，见原帖说明。

## 结果：500m 量级（7.21 亿行）

这个量级用 5 亿订单作为种子，生成总计 7.21 亿行。

### 总成本

![total_cost_500m.png](https://cms.clickhouse-dev.com:1337/uploads/total_cost_500m_f80a9e8196.png)

> 每根柱子同时标注了全部 17 条查询的总运行时间（括号内）。

### 总运行时间

![total_perf_500m.png](https://cms.clickhouse-dev.com:1337/uploads/total_perf_500m_e8089e6f24.png)

> 每根柱子同时标注了全部 17 条查询的总成本（括号内）。

### 单查询成本（不含 Q10 与 Q16）

![cost_excl_q10_q16_500m.png](https://cms.clickhouse-dev.com:1337/uploads/cost_excl_q10_q16_500m_4b671d6b7d.png)

### 单查询运行时间（不含 Q10 与 Q16）

![perf_excl_q10_q16_500m.png](https://cms.clickhouse-dev.com:1337/uploads/perf_excl_q10_q16_500m_1a59901ab6.png)

### 单查询成本（仅 Q10 与 Q16）

![cost_q10_q16_500m.png](https://cms.clickhouse-dev.com:1337/uploads/cost_q10_q16_500m_dcfc739459.png)

### 单查询运行时间（仅 Q10 与 Q16）

![perf_q10_q16_500m.png](https://cms.clickhouse-dev.com:1337/uploads/perf_q10_q16_500m_692d360b68.png)

## 结果：1b 量级（14 亿行）

这个量级用 10 亿订单作为种子，生成总计 14 亿行。

### 总成本

![total_cost_1b.png](https://cms.clickhouse-dev.com:1337/uploads/total_cost_1b_4f6f1ce578.png)

> 每根柱子同时标注了全部 17 条查询的总运行时间（括号内）。

### 总运行时间

![total_perf_1b.png](https://cms.clickhouse-dev.com:1337/uploads/total_perf_1b_5d6410220b.png)

> 每根柱子同时标注了全部 17 条查询的总成本（括号内）。

### 单查询成本（不含 Q10 与 Q16）

![cost_excl_q10_q16_1b.png](https://cms.clickhouse-dev.com:1337/uploads/cost_excl_q10_q16_1b_f7db403624.png)

### 单查询运行时间（不含 Q10 与 Q16）

![perf_excl_q10_q16_1b.png](https://cms.clickhouse-dev.com:1337/uploads/perf_excl_q10_q16_1b_82f8f0e2f9.png)

### 单查询成本（仅 Q10 与 Q16）

![cost_q10_q16_1b.png](https://cms.clickhouse-dev.com:1337/uploads/cost_q10_q16_1b_7494c666b8.png)

### 单查询运行时间（仅 Q10 与 Q16）

![perf_q10_q16_1b.png](https://cms.clickhouse-dev.com:1337/uploads/perf_q10_q16_1b_deff890467.png)

## 结果：5b 量级（72 亿行）

这个量级用 50 亿订单作为种子，生成总计 72 亿行。

### 总成本

![total_cost_5b.png](https://cms.clickhouse-dev.com:1337/uploads/total_cost_5b_343416146f.png)

> 每根柱子同时标注了全部 17 条查询的总运行时间（括号内）。

### 总运行时间

![total_perf_5b.png](https://cms.clickhouse-dev.com:1337/uploads/total_perf_5b_149633e506.png)

> 每根柱子同时标注了全部 17 条查询的总成本（括号内）。

### 单查询成本（不含 Q10 与 Q16）

![cost_excl_q10_q16_5b.png](https://cms.clickhouse-dev.com:1337/uploads/cost_excl_q10_q16_5b_18f629315e.png)

### 单查询运行时间（不含 Q10 与 Q16）

![perf_excl_q10_q16_5b.png](https://cms.clickhouse-dev.com:1337/uploads/perf_excl_q10_q16_5b_2a25e25670.png)

### 单查询成本（仅 Q10 与 Q16）

![cost_q10_q16_5b.png](https://cms.clickhouse-dev.com:1337/uploads/cost_q10_q16_5b_8fd85933c8.png)

### 单查询运行时间（仅 Q10 与 Q16）

![perf_q10_q16_5b.png](https://cms.clickhouse-dev.com:1337/uploads/perf_q10_q16_5b_1ef9d41592.png)

## 我们学到了什么，接下来做什么

ClickHouse 做 join 很快。在所有量级上都真的很快。

这个 benchmark 里的 17 条查询聚焦实用性 join 负载：2–3 张表、无调优、无重写。我们原样跑它们，看 ClickHouse 表现如何。

* **在 500m 量级**，多数查询在 **1 秒内**完成，ClickHouse 稳定地比对照组快 **3–5 倍**。而且更便宜。

* **在 1b 量级**，ClickHouse 对 **17 亿行做 join、聚合与排序[只需约半秒](https://github.com/sdairs/coffeeshop-benchmark/blob/e1837073012e69da25845d45c90a21fa215c2c13/clickhouse-cloud/results/result_v25_4_1_1b_16n_30c_120g_20250620_141435.json#L132)**，而其他系统需要 **5 到 13 秒**，并且成本更高。

* **在 5b 量级**，即使最重的查询也是**秒级而非分钟级**完成，ClickHouse 整体上仍是最快也最便宜的选项。

我们没有为拿到这些结果做任何特殊处理，没有调配置，也没有用 ClickHouse 专属技巧。只是把原 benchmark 干净地跑了一遍。

> 在[下篇](https://clickhouse.com/blog/join-me-if-you-can-clickhouse-vs-databricks-snowflake-part-2)里，我们会展示如何用 ClickHouse 的方式让它真正快起来——我们袖子里还有几个强力技巧。

在幕后，过去 6 个月我们让 ClickHouse 的 join 变得快得多、可扩展性好得多，从更优的查询计划、内存效率，到更好的执行策略。

<iframe width="768" height="432" src="https://www.youtube.com/embed/gd3OyQzB_Fc?si=kmLI5DNqmOG-2jPp&amp;start=137" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

而且我们不会就此止步。

下一步我们要加难度：完整的 [TPC-H](https://clickhouse.com/docs/getting-started/example-datasets/tpch)，最高 8 表 join。

想看看 ClickHouse 如何应对最苛刻的 join？请期待我们的 TPC-H 结果。

## 总结

- **结论先说**：在第三方设计的、17 条 join 密集型查询的公开 benchmark 上，ClickHouse 在 7.21 亿到 72 亿行三个量级都同时赢下「更快」和「更便宜」，且全程零调优——这比赢了本身更重要，因为它说明结果不依赖专家手法。
- **量级上的差别在哪**：500m 时多数查询已进 1 秒内、领先 3–5 倍；1b 时 17 亿行的 join + 聚合 + 排序约半秒，对手 5–13 秒；差距随数据量放大而拉大，join 重写与并行执行的收益在大数据量下才充分体现。
- **方法学要看清**：每条查询跑 5 次取最快（热缓存口径）、只报 Clustered 变体、Cloud 侧用 Scale 档加 `us-east-2`、版本 25.4.1 且默认开 parallel replicas；这些条件都影响可比性，跨文章对比数字时要对齐口径。
- **可复现性是这篇的重点**：数据集放在公开 S3 bucket、查询与脚本全在仓库里、一条命令跑完，所以「不信」的正确反应是自己跑一遍，而不是争论。
- **适用边界**：这是 2–3 表的实用性星型模型 join 负载，不等于 TPC-H 那种多表复杂连接；下篇会加入 ClickHouse 专属优化，并给出最高 8 表 join 的 TPC-H 结果，那时才更能说明复杂 join 的上限。
- **一句话**：「ClickHouse 不能做 join」这个说法在 17 条真实查询面前站不住；真正的取舍在于你是否接受零调优下的这个基线，以及是否愿意为更极致的场景再上优化手段。

# 五大云数据仓库到底怎么向你收费：一份统一、工程师友好的指南

> 原文标题：How the 5 major cloud data warehouses really bill you: A unified, engineer-friendly guide
> 原文链接：https://clickhouse.com/blog/how-cloud-data-warehouses-bill-you
> 发布日期：2026-06-24
> 原文作者：Tom Schreiber & Lionel Palacin

---

## 核心要点

- 价目表几乎无法直接比较：五家平台各自用 credits、DBUs、compute units、slot-seconds、RPUs 计费，而这些单位背后是完全不同的执行模型。
- Snowflake 与 Databricks 是预置集群：仓库规格固定，按运行时长计费，Snowflake 小/中/大对应 1/2/4 credits 每小时，AWS 美东单价 $2.00–$4.00/credit。
- ClickHouse Cloud 同样是预置算力，但节点规格完全弹性，用归一化单位衡量——**1 compute unit = 8 GiB RAM + 2 vCPU**，且是唯一同时支持自动纵向扩展与无界横向扩展的系统。
- BigQuery 与 Redshift Serverless 走无服务器共享算力：前者按扫描字节（$6.25/TiB，每月首 1 TiB 免费）或 slot-小时（$0.04–$0.10）计费，后者按 RPU-小时（$0.375）计费。
- 例子算清了量级差异：一条 wall-clock 20 秒的 BigQuery 查询，因为分三阶段并行，实际计费 **15,608 slot-秒**。
- 作者用 CostBench 框架把 ClickBench 的运行时统一换算成美元成本，结论是分析型负载下 ClickHouse Cloud 的性价比高出一个数量级。

## 导读

这篇是 ClickHouse 团队为"怎么公平比较五家云数仓"打的地基文章。它不比较跑分，只做一件更前置的事：把 Snowflake、Databricks（SQL Serverless）、ClickHouse Cloud、BigQuery、Redshift Serverless 各自"钱是怎么被算出来的"拆开讲清楚——计费单位是什么、扩展时单价怎么变、计量粒度多细、空转算不算钱。读完你能自己判断为什么"一条查询 20 秒"和"为这条查询付了多少钱"之间没有直接关系，也能理解为什么作者坚持只看算力成本、把存储成本放到次要位置。文中所有价格以 2025 年 11 月的官方价目为准。

---

> **太长不看**：价目表不会告诉你真实成本，算力模型才会。这篇文章解释五大云数据仓库究竟如何把你的查询变成美元，好让你能在同一基准上比较它们。**如果你要构建、优化或为分析型负载买单，这给了你理解真实算力成本所需的镜片。**

**更想看可视化讲解？** 这篇文章最初就是一次白板式的走查，讲主要云数据仓库如何真正把查询变成算力成本。如果你更愿意看讲解，下面的视频覆盖了同一套心智模型和同样的例子。

（原文此处嵌入了一段视频：[YouTube 视频播放器](https://www.youtube.com/embed/cEhFUefOOfA?si=lJlMZkVJPnrrOeFe)）

*（视频与本文结构一致，你可以在任意位置切换阅读与观看。）*

## 为什么算力计费如此难懂

你有一个数据集和一组分析查询。你手上的云数据仓库选项比以往任何时候都多。而在你能回答那个显而易见的问题之前：

> 哪一家的性价比最好？

你需要先弄懂一件简单得多的事：

> 这些系统到底是怎么向你收算力费的？

这本该很直白。每家厂商都有公开价目表。但实践中，价目表几乎没有意义，因为：

* 每个平台衡量算力的方式不同（"credits"、"DBUs"、"compute units"、"slot-seconds"、"RPUs"……）

* 这些单位映射到根本不同的执行模型

* 随着数据增长，查询运行时的缩放方式不同

* 而且同一条查询，在不同查询引擎上消耗的算力可能天差地别

所以即便把所有价目表摆在你面前，你依然回答不了"哪个更便宜"——除非你理解它们的计费单位*真正*意味着什么。

这篇文章是这段旅程的第一步：

> 一份清晰、不绕弯的解释：五大云数据仓库如何分配、扩展并计算算力费用。

读完你会理解 CPU 周期在以下系统中是如何变成美元的：

* **Snowflake**

* **Databricks (SQL Serverless)**

* **ClickHouse Cloud**

* **Google BigQuery**

* **Amazon Redshift Serverless**

> **那存储成本呢？** 本文完全聚焦于**算力成本**，因为系统之间的真正差异就在这里。相比之下，存储成本**简单得多**，而且关键在于，相对于算力它往往**可以忽略不计**——因为大多数系统把数据放在低价的云对象存储里，定价也非常接近。话虽如此，我们的 **CostBench** 框架（见下一节）确实会为每个系统完整计算存储成本，我们只是没在这里重点展示，因为它们对比较结论没有实质影响。

## 在我们开始之前：我们如何用 CostBench 计算成本

本文是我们在 [ClickBench](https://benchmark.clickhouse.com) 之上构建的一套更广泛的成本对比分析的基础。

> 如果你来这里只是想理解各系统的算力模型和计费方式，可以跳过本节，以及每个系统末尾的 **CostBench 如何计算……成本** 小节。那些内容只对想了解我们如何把跑分结果转换成真实美元成本的人有用，服务于[配套的成本对比分析](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison)。

为了让跑分结果在计费模型截然不同的系统之间可比，我们构建了一个给 ClickBench（实际上任何跑分都行）贴上真实价格标签的框架。我们叫它 **CostBench**。

本项研究中的所有内容完全可复现；[CostBench 仓库](https://github.com/ClickHouse/CostBench/blob/main/)包含我们使用的全部脚本、定价模型和生成的数据集。

从高层看，CostBench 做三件事：

1. **读取已有的 ClickBench 原始运行时数据**
2. **查表得到该系统的算力定价模型**
3. **产出一个增强后的 JSON 文件**，其中对每条查询包含：
    * 运行时
    * 算力成本

*（此外，CostBench 也会计算存储成本。）*

本文后面每个系统的小节末尾，都有一个 **CostBench 如何计算……成本** 的小节，说明我们具体是怎么把 CostBench 应用到该系统上的（例如用了哪个跑分文件、映射了哪些定价数据等等）。

这样一来，我们就能在 Snowflake、Databricks、ClickHouse Cloud、BigQuery 和 Redshift Serverless 之间，做一次干净的单次跑分成本比较。

地基打好了，下面我们逐个走一遍这些系统实际如何分配与计量算力。

## Snowflake

> **Snowflake 算力定价速览**
>
> 仓库是固定的 t 恤尺码；每种尺码在运行期间每小时消耗固定数量的 credit。
> （数值适用于标准 Gen 1 仓库。价格为 2025 年 11 月。）
>
> **计费单位**
> - **Credits per hour**（Snowflake 的算力计费单位）
>
> **仓库规格示例**
> - X-Small → **1 credit / 小时**
> - Small → **2 credits / 小时**
> - Medium → **4 credits / 小时**
>
> **每个 credit 的价格（AWS，美国东部）**
> - Standard：**$2.00 / credit / 小时**
> - Enterprise：**$3.00 / credit / 小时**
> - Business Critical：**$4.00 / credit / 小时**

### 算力模型：预置仓库

Snowflake 是**预置集群算力模型**的经典案例：你选择一个仓库规格，为其在线时间付费，而不是为每一条查询付费。

在底层，Snowflake 的仓库是运行 Snowflake 查询引擎的固定规模集群（引擎论文：[The Snowflake Elastic Data Warehouse](https://www.cs.cmu.edu/~15721-f24/papers/Snowflake.pdf)）。

每个仓库有一个 **t 恤尺码**（XS、S、M……），尺码同时决定两件事：

* **你能拿到多少个计算节点**（见下图）
* **每小时消耗多少个 "credit"**

举例：

* **XS → 1 节点 → 1 credit/小时**
* **S → 2 节点 → 2 credits/小时**
* **M → 4 节点 → 4 credits/小时**

![Blog-Costs.001.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Costs_001_aa09baa628.png)

*（注：Snowflake 不公开硬件规格，但业界普遍[认为](https://select.dev/posts/snowflake-warehouse-sizing)每个节点大致对应 **8 vCPU、16 GiB 内存和约 200 GB 本地磁盘缓存**。）*

> **关于 Snowflake 仓库世代与 Interactive 仓库的说明**：
>
> 本指南中所有例子都使用 Snowflake 的标准（Gen 1）仓库——除非用户显式选择 Gen2，否则它仍是默认值。Snowflake 较新的 [Gen 2 仓库](https://docs.snowflake.com/en/en/user-guide/warehouses-gen2)跑在更新后的硬件上，[相同尺码每小时消耗的 credit 比 Gen 1 多 25–35%](https://www.snowflake.com/legal-files/CreditConsumptionTable.pdf)。
>
> Snowflake 的 [Interactive 仓库](https://docs.snowflake.com/en/user-guide/interactive)（截至 2025 年 11 月为预览状态）针对低延迟、高并发负载做了优化。它们的每小时[定价低于](https://www.snowflake.com/legal-files/CreditConsumptionTable.pdf)标准仓库（例如 XS 级别 0.6 对 1 credit/小时），但对 [SELECT 查询强制 5 秒超时](https://docs.snowflake.com/en/user-guide/interactive#limitations-of-interactive-warehouses)，并有 [1 小时的最小计费周期](https://docs.snowflake.com/en/user-guide/interactive#cost-and-billing-considerations)，每次恢复运行都会触发一次完整的最小计费。

### 扩展：纵向 vs. 多集群

Snowflake 有两种扩展方式，而且**每种都会影响你的账单**：

1. 纵向扩展（手动调整规格）

    * 你手动选择更大的仓库规格（例如 **S → M → L**）
    * 节点更多 → 并行度更高 → 查询更快……但**每小时 credit 也更多**，按线性计费。

2. 横向扩展（多集群，自动）

    * 当并发突增时，Snowflake 可以自动增加更多**相同规格**的集群。
    * 这些额外集群**不会加速单条查询**；它们只是为进来的查询提供额外容量，从而避免查询排队。
    * Snowflake 的 Standard/Economy [策略](https://docs.snowflake.com/en/user-guide/warehouses-multicluster#setting-the-scaling-policy-for-a-multi-cluster-warehouse)控制额外集群何时启动/停止。
    * 每个活跃的额外集群**都按自己的 credit/小时计费**，与主集群完全一致。

### 查询加速服务（QAS）

Snowflake 提供一项可选的企业级特性，叫 **[Query Acceleration Service（QAS）](https://docs.snowflake.com/en/user-guide/query-acceleration-service)**。

启用后，Snowflake 会自动使用**额外的无服务器算力资源**来加速查询中"尖峰"或扫描密集的部分。

注意，[这会引入一个额外的计费维度](https://docs.snowflake.com/en/user-guide/query-acceleration-service#query-acceleration-service-cost)。

### 算力定价

*（官方定价，2025 年 11 月 → [https://www.snowflake.com/en/pricing-options](https://www.snowflake.com/en/pricing-options/)）*

价格取决于**版本**（Standard、Enterprise、Business Critical）和**云/区域**，例如在 AWS 美国东部：

* **Standard → 每个 credit/小时 $2.00**
* **Enterprise → 每个 credit/小时 $3.00**
* **Business Critical → 每个 credit/小时 $4.00**

### 计量粒度

*（计量行为，2025 年 11 月 → Snowflake 文档：[credit 如何计费](https://docs.snowflake.com/en/user-guide/warehouses-considerations#how-are-credits-charged-for-warehouses)）*

Snowflake 按秒计费，但每次仓库运行都有 1 分钟的最短计费。

仓库支持 AUTO-SUSPEND 与 AUTO-RESUME，因此你可以在闲置一段时间后自动关停，并在有查询到达时自动重启。只要仓库在运行就会计费，与实际 CPU 使用率无关。

仓库的 AUTO-RESUME 通常非常快（例如 [1 到 2 秒](https://docs.snowflake.com/en/user-guide/warehouses-considerations?utm_source=chatgpt.com#automating-warehouse-suspension)）；取决于仓库规模和可用于置备的算力资源，也可能更久。

> **Interactive 仓库**按秒计量，但强制 [1 小时最小值](https://docs.snowflake.com/en/user-guide/interactive#cost-and-billing-considerations)，且每次恢复运行都会开启一个新的最小计费窗口。

### CostBench 如何计算 Snowflake 成本

要把 Snowflake 的 ClickBench 运行时换算成美元，我们套用了 "CostBench" 流程：把已有的**原始跑分耗时**、**仓库配置**和 **Snowflake 定价表**连接成一份统一的成本数据集。

Snowflake 的 ClickBench 结果（例如 [4xl.json](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/clickbench/results_100b/4xl.json)）包含在固定仓库规格上测得的运行时——在这个例子里是 **4X-Large（128 credits/小时）**仓库。

另外，我们把 Snowflake 的官方定价数据（仓库 t 恤尺码、credits/小时，以及各版本、各区域的每 credit 美元价格）编码进了 [standard_warehouse.json](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/pricings/standard_warehouse.json)。

一个脚本（[enrich.sh](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/enrich.sh)）把这些输入合并起来：

- 识别跑分所用的仓库规格（例如 4X-Large）
- 把每条查询的运行时乘以 **credits/小时 × 每 credit 价格**
- 附上 Snowflake 的存储定价
- 输出一个完全增强的文件（[4xl_enriched.json](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/snowflake/results_100B/4xl_enriched.json)），包含：
  - 每条查询的运行时
  - 每条查询的算力成本
  - 每月总存储成本

这份增强后的数据集就是我们在后面的[高层对比文章](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison)里使用的东西——在那里我们评估五个系统的单次跑分成本。

Databricks 使用类似的预置集群模型，只是把 Snowflake 的 credits 换成了 DBUs。

## Databricks（SQL Serverless）

> **Databricks 算力定价速览**
>
> 每个 SQL 仓库规格都有固定的每小时 DBU 消耗速率。
> （价格为 2025 年 11 月。）
>
> **计费单位**
> - **DBUs per hour**（DBU = Databricks Unit，Databricks 抽象的算力计费单位）
>
> **仓库规格示例**
> - 2X-Small → **4 DBUs / 小时**
> - Small → **12 DBUs / 小时**
> - Medium → **24 DBUs / 小时**
>
> **每个 DBU 的价格（AWS，美国东部）**
> - Premium：**$0.70 / DBU / 小时**
> - Enterprise：**$0.70 / DBU / 小时**
>
> （注：截至 2025 年 11 月，Premium 与 Enterprise 的 DBU 价格相同。这不是笔误。）

### 算力模型：固定形态仓库

和 Snowflake 一样，Databricks SQL Serverless 使用的是**预置集群模型**：你挑一个仓库规格，Databricks 拉起一个**固定形态的集群**（引擎论文：[Photon: A Fast Query Engine for Lakehouse Systems](https://people.eecs.berkeley.edu/~matei/papers/2022/sigmod_photon.pdf)），它一直运行到你关闭它，或者闲置后自动停止。

每个仓库规格（2X-Small、Small、Medium……）对应一个固定集群，包含：

* **一个 driver 节点**
* **多个 executor 节点**（主要成本来源）

你选择的**集群规模**决定：

* **你能拿到多少个 executor**
* **集群每小时烧掉多少 DBU**（DBU = Databricks Unit，Databricks 抽象的算力计费单位）

举例：

* **2X-Small** → 约 1 个 executor → **4 DBUs/小时**
* **Small** → 约 3 个 executor → **12 DBUs/小时**
* **Medium** → 约 6 个 executor → **24 DBUs/小时**

![Blog-Costs.002.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Costs_002_c7cc179f23.png)

*（注意 Databricks 把具体硬件和节点数抽象掉了，所以示意图只是示意，不是字面数字。为清晰起见，我们省略了 driver 节点。）*

更大的规格意味着更多 executor → 更高并行度 → 查询更快。

但**计费严格随 DBUs/小时线性变化**，与你的查询在内部实际消耗多少 CPU 无关。

### 扩展：纵向 vs 多集群

Databricks 仓库有两种扩展方式，每一种都直接影响成本：

**1. 纵向扩展（手动调整规格）**

* 你显式选择更大的仓库规格（2X-Small → Small → Medium）。
* 更大的规格有更多 executor，按比例消耗更多 **DBUs/小时**。
* 这会让单条查询更快，但提高每小时燃烧速率。

**2. 横向扩展（多集群，自动）**

* 在 UI 里为某个规格设置 **Min / Max clusters**。
* 当并发上升时，Databricks 自动拉起**相同规格的额外集群**来处理排队的查询。
* **这些额外集群不会加速单条查询**；它们只是为进来的查询提供额外容量，从而避免排队。
* **每个额外集群在活跃期间都按自己的 DBUs/小时计费。**
  例：运行 3 个 "Small" 集群意味着 **3 × 12 DBUs/小时**。

### 算力定价

*（官方定价，2025 年 11 月 → [https://www.databricks.com/product/pricing/databricks-sql](https://www.databricks.com/product/pricing/databricks-sql)）*

最后，DBU → 美元的换算取决于：

* **版本 / 层级**（Standard、Premium、Enterprise）
* **云与区域**（AWS、Azure、GCP）

AWS（美国东部）的典型价格：

* **Premium** → 约 $0.70 / DBU/小时
* **Enterprise** → 约 $0.70 / DBU/小时

*（注：截至 2025 年 11 月，Premium 与 Enterprise 的 DBU 价格相同。这不是笔误。）*

### 计量粒度

*（计量行为，2025 年 11 月 → Databricks 文档：[Databricks 定价如何运作？](https://www.databricks.com/product/databricks-pricing)）*

仓库活跃期间，Databricks 按秒粒度计量 DBU。

SQL Warehouse 有一个空闲自动停止超时，因此你可以在配置的空闲时间后自动关停。

当有新查询到达时，仓库会自动重启（"auto-start"）。

无论 CPU 利用率如何，计费都会持续到仓库完全停止。

仓库启动很快（通常在 [2 到 6 秒之间](https://docs.databricks.com/aws/en/compute/sql-warehouse/warehouse-types?utm_source=chatgpt.com#serverless-sql-warehouses)）。

### CostBench 如何计算 Databricks 成本

为了把 Databricks 的 ClickBench 运行时换算成美元，我们跑了与 Snowflake 相同的 **CostBench** 流程，这次把原始跑分耗时与 Databricks 的**仓库规格 → DBUs/小时**映射、以及 **DBU → 美元**定价连接起来。

例如，一个 Databricks ClickBench 文件（[clickbench_4X-Large.json](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/clickbench/large/results_100B/clickbench_4X-Large.json)）包含在固定 SQL 仓库规格上测得的运行时，这里是 **4X-Large** 仓库（528 DBUs/小时）。

另外，我们把 Databricks 的官方定价表（集群规格、DBUs/小时，以及各云/区域/层级的 DBU 价格）编码进了 [sql_serverless_compute.json](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/pricings/sql_serverless_compute.json)。

增强脚本（[enrich.sh](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/enrich.sh)）合并这些输入并：

- 识别跑分所用仓库规格（4X-Large）
- 把每条查询的运行时乘以 **DBUs/小时 × DBU 价格**
- 附上 Databricks 的存储定价
- 写出一个增强文件（[clickbench_4X-Large_enriched.json](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/databricks/results_100B/clickbench_4X-Large_enriched.json)），包含
  - 每条查询的运行时
  - 每条查询的算力成本
  - 总存储成本

这份增强数据集会喂给[高层对比文章](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison)，在那里我们评估全部五个系统的**真实单次跑分成本**。

ClickHouse Cloud 同样使用预置算力，但节点规格完全灵活，并有一个归一化的计费单位。

## ClickHouse Cloud

> **ClickHouse Cloud 算力定价速览**
>
> 服务规格定义了你的集群每小时消耗多少个 compute unit。
> （价格为 2025 年 11 月。）
>
> **计费单位**
> - **Compute units per hour**（1 compute unit = 8 GiB RAM + 2 vCPU）
>
> **服务规格示例**
> - 2 节点服务（每节点 8 GiB RAM）→ **2 compute units / 小时**
> - 3 节点服务（每节点 16 GiB RAM）→ **6 compute units / 小时**
> - 4 节点服务（每节点 32 GiB RAM）→ **16 compute units / 小时**
>
> **每个 compute unit 的价格（AWS，美国东部）**
> - Basic：**$0.22 / unit / 小时**
> - Scale：**$0.30 / unit / 小时**
> - Enterprise：**$0.39 / unit / 小时**

### 算力模型：弹性服务 + compute units

ClickHouse Cloud 是构建在 ClickHouse 引擎之上的预置算力服务（引擎论文：[ClickHouse - Lightning Fast Analytics for Everyone](https://www.vldb.org/pvldb/vol17/p3731-schulze.pdf)），但节点规格完全灵活，而不是固定的仓库形态。

一个服务有两个相互独立的维度：

**1. 计算节点数量（横向维度）**

* 你可以为一个服务选择**任意数量的节点**——1 个、2 个、3 个……几十个或上百个。
* 这同时控制**查询间扩展**（能并发跑多少查询）与**查询内扩展**（[单条查询能跨节点使用多少 CPU+RAM](https://clickhouse.com/blog/clickhouse-parallel-replicas)）。

**2. 每个计算节点的规格（纵向维度）**

* 每个计算节点可以配置**很宽范围的 RAM/vCPU 组合**。
* 例子包括 8 GiB/2 vCPU、16 GiB/4 vCPU、32 GiB/8 vCPU，一直到 356 GiB/89 vCPU，以及很多中间规格。

为了统一地为这种灵活的服务规格计费，ClickHouse 使用一个**归一化的 compute unit**：

**1 compute unit = 8 GiB RAM + 2 vCPU**

所有可能的 DRAM/vCPU 节点配置都是它的整数倍。

ClickHouse Cloud 这样计算一个服务的总 compute units：

**总 compute units = （节点数）×（每节点 compute units）**

一个服务在运行期间**每小时恰好消耗其总 compute units 数**。

下图展示了典型例子：

* **2 节点服务，每节点 8 GiB RAM + 2 vCPU**
  → 每节点 1 个 compute unit
  → **2 compute units/小时**

* **3 节点服务，每节点 16 GiB RAM + 4 vCPU**
  → 每节点 2 个 compute units
  → **6 compute units/小时**

* **4 节点服务，每节点 32 GiB RAM + 8 vCPU**
  → 每节点 4 个 compute units
  → **16 compute units/小时**

这与 Snowflake 和 Databricks 不同：节点规格不受固定 t 恤尺码约束。

![Blog-Costs.003.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Costs_003_927c26b1a7.png)

### 扩展：自动纵向 + 手动横向

ClickHouse Cloud 有两种扩展方式，两者都直接影响一个服务每小时消耗多少 **compute units**。

**1. 纵向扩展（自动改变所有节点的规格）**

在 ClickHouse Cloud 中，节点规格（RAM + vCPU）可以在可配置的最小/最大范围内，根据 CPU 与内存压力[自动](https://clickhouse.com/docs/manage/scaling)扩缩。

这与 Snowflake、Databricks 之类的系统相反——那里纵向扩展永远是手动的，你必须显式选择一个更大或更小的仓库/集群。

**2. 横向扩展（手动增删节点）**

Snowflake 或 Databricks 的集群有硬性的算力上限，增加集群只改善**查询间**并发，单条查询永远只跑在*一个*集群上；而 ClickHouse Cloud 的横向扩展实际上没有上限。增加节点会同时提高：

* **查询间扩展：** 更多查询可以同时运行，以及
* **查询内扩展：** *单条*查询可以通过[分布式执行](https://clickhouse.com/blog/clickhouse-parallel-replicas)使用服务里**所有**节点的 CPU 核与 RAM。

这意味着 ClickHouse 的横向扩展同时加速吞吐量*和*单条查询性能。节点数量的调整目前是手动的，但**自动横向扩展**正在积极开发中。

*（ClickHouse Cloud 还支持 [Warehouses](https://clickhouse.com/blog/introducing-warehouses-compute-compute-separation-in-clickhouse-cloud)，这是一种**算力-算力分离**，让你可以为不同负载隔离算力，同时仍共享同一份数据。）*

### 算力定价

*（官方定价，2025 年 11 月 → [https://clickhouse.com/pricing](https://clickhouse.com/pricing)）*

价格取决于**层级**（Basic、Scale、Enterprise）和**云/区域**，AWS 美国东部的典型价格约为：

* **Basic：** 约 $0.22 / compute unit/小时
* **Scale：** 约 $0.30 / compute unit/小时
* **Enterprise：** 约 $0.39 / compute unit/小时

### 计量粒度

*（计量行为，2025 年 11 月 → ClickHouse Cloud 文档：[算力如何计量？](https://clickhouse.com/docs/cloud/manage/billing/overview#how-is-compute-metered)）*

ClickHouse Cloud 按分钟、以归一化的 compute unit 计量算力。

可以为服务配置空闲超时，使计算层在一段时间无活动后自动停止。当有新查询到达时，服务自动恢复（"auto-start"）并重新开始消耗 compute units。

只要服务处于活跃状态就会持续计费，即使没有查询在跑。

服务从空闲状态恢复可能需要 [20–30 秒](https://clickhouse.com/docs/manage/scaling#automatic-idling)。

### CostBench 如何计算 ClickHouse Cloud 成本

与 Snowflake、Databricks 一样，ClickHouse Cloud 也走同一套 CostBench 流程。算力部分，我们从一份固定服务规格的既有 ClickBench 结果文件出发，例如 [aws.3.64.json](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/clickhouse-cloud/results/aws.3.64.json) 里记录的 **3 节点、64 GiB** 服务。另外，我们[编码了 ClickHouse Cloud 的目录价](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/clickhouse-cloud/pricings)，按**每 compute unit/小时**和**每 TB-月存储**，覆盖每个层级（Basic、Scale、Enterprise）。

然后 CostBench 脚本（[enrich.sh](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/clickhouse-cloud/enrich.sh)）：

- 读取服务配置（3 节点 × 每节点 2 个 compute units），推导出被跑分服务的总 **compute units/小时**，
- 把每条查询的运行时乘以该燃烧速率与层级的 **$/unit/小时**，得到每条查询的**算力成本**，
- 根据数据集大小和 **$/TB-月**价格加上**每月存储成本**，
- 写出一个增强 JSON 文件（[aws.3.64_enriched.json](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/clickhouse-cloud/results/aws.3.64.json)），其中为每个层级包含：
  - 每条查询的运行时，
  - 每条查询的算力成本，
  - 每月总存储成本。

后面在[配套文章](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison)里，当我们把 ClickHouse Cloud 的单次跑分成本与其他系统对比时，用的就是这份增强文件。

BigQuery 走上了一条完全不同的路：根本没有集群需要选规格。

## BigQuery

> **BigQuery 算力定价速览**
>
> 你或者按扫描数据量付费（按需），或者按查询使用的活跃 slot 时间付费（容量）。
> （价格为 2025 年 11 月。）
>
> **计费单位**
> - 按需：**扫描字节数**
> - 容量：**Slot-小时**（活跃 slot 时间，slot = 算力的逻辑单位）
>
> **例子**
> - 一条扫描 2 TiB 的查询 → **计费 2 TiB**
> - 一个项目用 500 个 slot 跑 1 小时 → **计费 500 slot-小时**
>
> **每单位价格（GCP，美国东部）**
> - 按需：**$6.25 / 扫描 1 TiB**
> - 容量（Standard）：**$0.04 / slot / 小时**
> - 容量（Enterprise）：**$0.06 / slot / 小时**
> - 容量（Enterprise Plus）：**$0.10 / slot / 小时**

### 算力模型：无服务器共享算力上的 slot

到这里我们已经覆盖的三个系统——**Snowflake、Databricks 和 ClickHouse Cloud**——都遵循**预置集群**模型：你预留固定数量的算力资源，并为这段预置算力的运行时间付费。

**BigQuery 完全不同。**

BigQuery 使用**无服务器共享算力**模型：**没有仓库或集群需要选规格**，查询跑在一大片**共享的、预先置备好的算力池**上。你只为**每条查询实际消耗的东西**付费，而不为集群的规格或在线时长付费。

下面简要拆解 BigQuery 的算力模型如何工作、如何扩展，以及计费如何从这个模型推导出来。

BigQuery 用它的引擎执行每条查询，跑在共享的预置算力池上（引擎论文：[Dremel: Interactive Analysis of Web-Scale Datasets](https://storage.googleapis.com/gweb-research2023-media/pubtools/3293.pdf)）。对每条查询，引擎会：

**① 分配 [slot](https://docs.cloud.google.com/bigquery/docs/slots)** —— 算力的逻辑单位，大致对应并发执行线程。

**② 在共享的无服务器算力池里，把这些 slot 调度到很多台机器上。**

使用的 slot 数量是**动态的**，取决于查询计划：

* **扫描与过滤**阶段可以高度并行（很多 slot），如果要读的分区或列块很多。
* **聚合**阶段通常用更少的 slot，形状由分组基数与数据分布决定。
* **最终合并**阶段通常只需要少量 slot 来合并部分结果。

换句话说，BigQuery 尽量给每个阶段**它能真正用上的并行度**，而 slot 分配会随阶段变化。

用户的计费依据是查询消耗的**活跃 slot 时间**总量。

下图展示了 BigQuery 如何为每个阶段分配 slot，并把它们调度到无服务器算力池上：

![Blog-Costs.004.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Costs_004_3afcac3bb3.png)

#### 例子

为了具体一点，想象一条 **wall-clock 运行时为 20 秒**的查询，由三个串行阶段组成：

阶段 1 —— 扫描

* **时长：** 12 秒
* **使用的 slot：** 1,000
* **slot 时间：** 12 秒 × 1,000 slot = **12,000 slot-秒**

阶段 2 —— 聚合

* **时长：** 6 秒
* **使用的 slot：** 600
* **slot 时间：** 6 秒 × 600 slot = **3,600 slot-秒**

阶段 3 —— 最终合并

* **时长：** 2 秒
* **使用的 slot：** 4
* **slot 时间：** 2 秒 × 4 slot = **8 slot-秒**

现在把 slot 时间加总：

* **总 slot-秒：** 12,000 + 3,600 + 8 = **15,608 slot-秒**
* **wall-clock 运行时：** **20 秒**
* **计费算力：** **15,608 slot-秒**

所以即使用户只看到**20 秒**的查询，BigQuery 的计费反映的是所有 slot 与阶段上**并行工作的总量**。

> 💡 **译注**：这是全文最容易被忽略的一处认知差。大多数人拿"查询跑了 20 秒"去估成本，但 BigQuery 按 slot-秒计费，等于按"并行完成的工作量"计费——同一堵墙的时间后面可能挂着一千个线程在干活。这个差异带来的实际后果是：**优化方向变了**。在按时间计费的预置集群里，加速查询就等于省钱；而在按 slot-秒计费的系统里，一条"用了很多 slot 但很快就结束"的查询可能比一条"慢但只用了几个 slot"的查询更贵。真正能省钱的不是跑得更快，而是**扫描更少的字节**（剪枝、分区、聚簇），因为那些 slot 根本不会被分配出去。

### 扩展：动态 slot 分配

BigQuery 会根据每条查询的每个阶段能用上多少并行度，自动上调或下调 slot 使用量。

**slot 扩展的上限**

你为自己的负载购买一份[固定的 slot 预留](https://docs.cloud.google.com/bigquery/docs/reservations-intro)。BigQuery 会使用**恰好不超过那么多**的 slot，绝不会更多。这个上限只有在*你*调整预留大小时才变化。

或者，采用按需定价（见下文）时，你可以访问[最多 2,000 个并发 slot](https://docs.cloud.google.com/bigquery/docs/reservations-intro)，由单个项目内的所有查询共享。

### 算力定价

*（官方定价，2025 年 11 月 → [https://cloud.google.com/bigquery/pricing](https://cloud.google.com/bigquery/pricing)）*

slot 价格取决于**版本**（Standard / Enterprise / Enterprise Plus）与承诺方式（按需 vs. 1 年或 3 年 CUD）。

对于**美国东部**（南卡罗来纳）的**按需、按小时计费**：

* **Standard Edition** → **$0.04 每 slot-小时**
* **Enterprise Edition** → **$0.06 每 slot-小时**
* **Enterprise Plus Edition** → **$0.10 每 slot-小时**

（承诺期内这些价格可降到约 $0.032–0.09 每 slot-小时，取决于期限与版本）

BigQuery 还提供另一种（而且实际上是**默认**的）定价模型：**按需查询定价**。

不用为 slot-小时付费，你只需为**每条查询扫描的数据量**付费，与引擎内部用了多少 slot 无关。

![Blog-Costs.005.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Costs_005_f2231c9ea7.png)

对于**美国东部（南卡罗来纳）**：

* **每个账户每月前 1 TiB 免费**
* **之后：$6.25 每扫描 1 TiB**

计费按查询进行，纯粹基于逻辑扫描字节数（在剪枝、过滤、聚簇等之后）。slot 分配与横向扩展完全是内部的，在按需定价下不影响账单。

### 计量粒度

**基于容量（slot）：**

*（计量行为，2025 年 11 月 → BigQuery 文档：[容量算力定价细节](https://cloud.google.com/bigquery/pricing)）*

BigQuery 按**秒**计费 slot 使用，但每次消耗 slot 容量都有 **1 分钟最小值**。

**按需（扫描字节）：**

*（计量行为，2025 年 11 月 → BigQuery 文档：[按需算力定价细节](https://cloud.google.com/bigquery/pricing)）*

对于按需查询，**完全没有基于时间的计量**。

BigQuery **纯粹按扫描字节**收费，其中**每月前 1 TiB 免费**。

由于 BigQuery 在共享池内动态分配算力，没有需要空闲或挂起的仓库/服务。空闲超时的概念不适用。

由于算力始终可以从共享池获得，实际上没有启动延迟：查询随时可以立即执行。

### CostBench 如何计算 BigQuery 成本

BigQuery 需要更多工作，因为它支持**两种不同的计费模型**（基于容量的 slot 与按需的扫描字节），而且引擎同时暴露了每条查询的**计费 slot-秒**和**计费字节**。

为了让 CostBench 支持 BigQuery，我们扩展了跑分执行器，并加了一个专门的增强步骤：

#### 1. 扩展 ClickBench 执行器以捕获 BigQuery 计费指标

我们加了一个 BigQuery 专用执行器（[run_bq_bench.sh](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/bigquery/clickbench/bigquery_extended/run_bq_bench.sh)），它在 BigQuery CLI 里包住每次查询执行，并抽取三样东西：

- **wall-clock 运行时**
- **计费 slot-秒**（jobQueryStatistics.totalSlotMs）
- **计费字节**（jobQueryStatistics.totalBytesProcessed）

这需要重跑整个 ClickBench 套件，以确保每条查询都产出必要的元数据。

#### 2. 映射 BigQuery 的两种定价模型

我们创建了一个定价描述文件 [serverless.json](https://github.com/ClickHouse/CostBench/blob/main/bigquery/pricings/serverless.json)，包含：

- **基于容量的算力定价**（Standard / Enterprise / Enterprise Plus），含各区域的每 slot-秒费率
- **按需算力定价**
- **存储定价**，同时覆盖逻辑存储与物理存储（active + long-term 两层）

这与我们已经用于其他引擎的结构一致。

#### 3. 用成本增强跑分结果

一个专用脚本（[enrich.sh](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/bigquery/enrich.sh)）接收：

- 原始跑分结果（[result.json](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/bigquery/clickbench/bigquery_extended/results/result.json)）
- 定价元数据（[serverless.json](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/bigquery/pricings/serverless.json)）

然后计算（并输出到 [result_enriched.json](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/bigquery/results/result_enriched.json)）：

- **容量模式成本**
- **按需成本**
- **估算的每月存储成本**

Redshift Serverless 采取类似的无服务器路线，但带有预测性的、由 ML 驱动的扩缩。

## Redshift Serverless

> **Redshift Serverless 算力定价速览**
>
> 你配置 RPU 的最小值与最大值；Redshift 在这个范围内用基于 ML 的预测性扩缩自动调整。
> （价格为 2025 年 11 月。）
>
> **计费单位**
> - **RPU-小时**（RPU = Redshift Processing Unit）
>
> **用量示例**
> - 一条查询用 4 个 RPU 跑 60 秒 → **计费 240 RPU-秒**
> - 峰值扩到 24 个 RPU → **只按活跃 RPU-秒计费**
>
> **每个 RPU 的价格（AWS，美国东部）**
> - **$0.36 / RPU / 小时**

### 算力模型：无服务器 RPU

Redshift Serverless 和 BigQuery 一样，使用**无服务器共享算力**模型：没有集群需要选规格，查询跑在一大片由 AWS 完全管理的预置算力池上。Redshift 不按仓库或固定集群规格分配算力，而是按 **Redshift Processing Units（[RPU](https://docs.aws.amazon.com/redshift/latest/mgmt/serverless-capacity.html)）**——CPU 与内存的打包单位——来分配，并根据负载需求自动调整使用多少个 RPU（引擎论文：[Amazon Redshift Re-Architected](https://assets.amazon.science/4b/37/223ac61e450898244a31bed53734/amazon-redshift-re-invented.pdf)）。

Redshift Serverless 一个独特之处是它的**[基于 ML 的预测性扩缩（RAIS）](https://assets.amazon.science/64/da/6f7ad2174272ae22a20f6058baca/intelligent-scaling-in-amazon-redshift.pdf)**：Redshift 会分析查询结构、预期扫描规模、并发度与历史模式，在重查询*运行之前*预先分配算力。这让扩缩是主动发生的，而不是被动的。

算力活跃期间，你按 **RPU-时间**付费。

下图展示了 RPU 如何在 workgroup 配置的范围内扩缩：

![Blog-Costs.006.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_Costs_006_4f05cc9507.png)

*（[每个 RPU 相当于 16 GB 内存和 2 vCPU](https://medium.com/@surojitchowdhury/exploring-aws-redshift-serverless-a-closer-look-59e531790722)）*

#### 例子

假设一条查询到达，Redshift 根据其基于 ML 的预测模型决定用 **16 个 RPU** 来跑（如上图所示）。

如果这条查询的 wall-clock 运行时是 **60 秒**，那么计费的算力就是：

**16 RPUs × 60 秒 = 960 RPU-秒**

### 扩展：ML 驱动的预测性分配

Redshift Serverless 会在你配置的范围内，自动扩展分配给 workgroup 的算力。范围有两个边界：

* **基础容量** —— 你的 workgroup 始终可用的最小 RPU 数（[默认 128 RPU](https://docs.aws.amazon.com/redshift/latest/mgmt/serverless-capacity.html)，可配置为 **4 到 512 RPU**，在部分区域最高可到 **1024 RPU**）。
* **最大容量** —— 负载下 Redshift 允许扩展到的上限。

扩缩是：

* **自动的**（没有集群或节点需要调整规格）
* **预测性的**（ML 模型在重查询可能出现时预先分配 RPU）
* **受约束的**（由你配置的基础与上限保持成本可预测）

当负载下降时，Redshift 向基础容量收缩，释放未使用的 RPU。如果你不在 Redshift serverless 环境里跑查询，RPU 会降到零；如果长时间保持为零，就会发生冷启动（见下文计量粒度小节）。

> **Redshift 的扩缩与 BigQuery 有何不同**
>
> BigQuery 在执行过程中动态扩展线程；Redshift 则在查询开始前扩展整个算力包络。与 BigQuery 基于 slot 的模型相比，Redshift Serverless **在开始时就把整条查询的算力规模（RPU）定下来**，而 BigQuery **在查询运行过程中把许多小的执行线程（slot）在各阶段之间重新分配**。
>
> 一旦 Redshift 选定了 RPU 级别，整条查询就在那个固定的算力量上运行。

### 算力定价

*（官方定价，2025 年 11 月 → [https://aws.amazon.com/redshift/pricing/](https://aws.amazon.com/redshift/pricing/)）*

对于**美国东部（北弗吉尼亚）**，按需价格为 **$0.375 每 RPU-小时**。

### 计量粒度

*（计量行为，2025 年 11 月 → AWS 文档：[Amazon Redshift Serverless 算力定价细节](https://aws.amazon.com/redshift/pricing/)）*

Redshift Serverless 按秒计量 RPU 使用，但有 60 秒的最小计费。

Redshift 自动管理算力容量，不使用时会瞬间缩到零。没有手动的空闲超时设置，服务内部自动暂停，直到有新查询到达。

当热池仍在活跃时，Redshift Serverless 通常恢复很快。但在较长的空闲期之后，AWS 可能已经释放资源，冷启动会带来几十秒的延迟——尽管这一行为并未在公开文档中明确说明。

### CostBench 如何计算 Redshift Serverless 成本

把 Redshift Serverless 映射到成本，遵循与其他引擎相同的 CostBench 模式，但有一个重要转折：

**Redshift 不按 wall-clock 运行时计费，而是按 RPU-时间计费。**

这意味着：

RPU-时间 = （wall-clock 运行时）×（活跃使用的 RPU 数）

……而 ClickBench 的原始输出只包含 wall-clock 运行时。

为了计算真实的美元成本，我们扩展了 ClickBench 执行器，用 Redshift 的系统表和 AWS API 为每条查询额外获取**计费的 RPU-秒**。

该扩展位于 [get_metrics.sh](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/redshift-serverless/clickbench/redshift-serverless_extended/get_metrics.sh)。

有了它，流程就是这样：

1. **用扩展执行器重跑 ClickBench**
   这产出了一个 Redshift 专用的结果文件，同时包含通常的 wall-clock 运行时**和**每次执行的 RPU-时间：例如 [serverless_100m.json](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/redshift-serverless/clickbench/redshift-serverless_extended/results/serverless_100m.json)

2. **载入 Redshift 的定价模型**
   CostBench 使用一个定价描述文件（[serverless.json](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/redshift-serverless/pricings/serverless.json)），其中包含 RPU 费率与存储定价。

3. **用美元成本增强结果**
   enrich.sh 脚本把跑分结果与定价模型连接起来，输出一个完全增强的 JSON 文件，包含每条查询的算力成本（基于 RPU-时间）与存储成本：例如 [enriched_100m.json](https://github.com/ClickHouse/CostBench/blob/9455db619f29f5141b35f9efd93025867af1f56c/redshift-serverless/results/enriched_100m.json)

输出包含：

- wall-clock 时间
- 计费 RPU-时间
- 以美元计的算力成本
- 以美元计的存储成本

现在 Redshift 与其他系统对齐了，可以进入最终的单查询成本比较。

这就是最后一个系统。我们已经走完了五大云数据仓库实际如何计量算力的全部内容。下面收尾，看看这一切告诉我们关于云数据仓库经济学的什么。

---

{{< figure src="/images/posts/clickhouse/blog-0520-how-cloud-data-warehouses-bill-you/01-flow.svg" caption="两类计费模型的分野：Snowflake、Databricks、ClickHouse Cloud 卖的是「容量时间」，BigQuery 与 Redshift Serverless 卖的是「实际消耗」，因此绝不能拿价目表上的单位价格直接横比。" >}}

## 这一切告诉我们关于云数据仓库经济学的什么

我们刚刚走完了五大云数据仓库实际如何计量算力。核心教训很简单：

> 原始运行时并不决定成本，计费模型才决定。

**Snowflake**、**Databricks** 和 **ClickHouse Cloud** 都使用**预置容量**，但 ClickHouse 是往好的方向的异类：

* Snowflake/Databricks：不透明的计费单位。
* **ClickHouse：有硬件依据的 compute unit（8 GiB RAM + 2 vCPU）。**
* 它还是唯一同时有**无界横向扩展**与**自动纵向扩展**的系统，所以单条查询能用上*所有*节点的 CPU 与 RAM。

**BigQuery** 与 **Redshift Serverless** 走相反路线：**无服务器共享算力**。你什么都不用选规格，只为引擎判定你的查询消耗了什么是付费。

每个系统对"你为付什么钱"的定义都不同——这就是为什么光看价目表什么也告诉不了你。

这正是我们构建 **CostBench** 的原因：一种干净、厂商中立的方式，把跑分运行时转换成可比的单次查询成本数字。

这篇文章给了你心智模型。

[配套文章](https://clickhouse.com/blog/cloud-data-warehouses-cost-performance-comparison)回答你真正关心的问题：

> 哪个系统在分析查询上提供最好的整体性价比？

而下面是预告：

> 对于规模化的分析型负载，**ClickHouse Cloud 提供的价值比任何其他系统高出一个数量级**。

![Blog-Costs-animation01_small.gif](https://cms.clickhouse-dev.com:1337/uploads/Blog_Costs_animation01_small_de9ac301cc.gif)

---

## 总结

- **先分辨模型，再比较价格**：预置集群（Snowflake、Databricks、ClickHouse Cloud）与无服务器共享算力（BigQuery、Redshift Serverless）卖的是两种不同的东西，前者的单价是"每小时容量"，后者是"每次实际消耗"，把 $2.00/credit 和 $0.04/slot-小时 放在一起比是无效的。
- **预置集群的隐性成本是空转**：只要有查询到达就必须把仓库拉起来，哪怕只用了一小会儿，1 分钟（Snowflake）或 60 秒（Redshift）之类的最小计费窗口会让尖峰型负载的实际成本远高于按平均负载估算的结果。
- **横向扩展的含义各系统不同**：Snowflake 与 Databricks 多加集群只解决排队、不加速单条查询；ClickHouse Cloud 加节点则能通过分布式执行让*单条*查询也用上全部算力，这一点在比较"扩展能力"时最容易被误读。
- **计费单位是否可解释很重要**：credits 与 DBUs 都是抽象单位，无法反推硬件；compute unit 定义为 8 GiB RAM + 2 vCPU，可由内存/vCPU 直接换算——这不只是文档细节，它决定你能不能自己算出"这条查询理论上该值多少钱"。
- **降本的手段因模型而异**：按时间计费的系统里加速查询就是省钱；按 slot-秒或扫描字节计费的系统里，减少扫描字节（剪枝、分区、聚簇）比单纯提速更有效。
- **别拿厂商价目表下结论**：要么建立一套像 CostBench 这样把跑分运行时映射成美元的中立框架，要么至少在比较时明确说出"按哪种模型、在什么负载形状下"。

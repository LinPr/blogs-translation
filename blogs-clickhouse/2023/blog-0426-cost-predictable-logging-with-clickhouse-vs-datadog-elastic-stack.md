# 用 ClickHouse、Grafana 与 WarpStream 实现成本可预测的大规模日志

> 原文标题：Cost-predictable logging at scale with ClickHouse, Grafana & WarpStream
> 原文链接：https://clickhouse.com/blog/cost-predictable-logging-with-clickhouse-vs-datadog-elastic-stack
> 发布日期：2023-11-09

---

## 核心要点

- 本文提出 **CGW 栈**（ClickHouse + Grafana + WarpStream，谐音「Can't Go Wrong」）：OTEL 采集 → WarpStream 缓冲 → ClickHouse Cloud 存储 → Grafana 可视化，实测对典型日志数据压缩率 **14 倍**。
- 一个 ClickHouse Cloud **Development 档**（存储上限 1TiB、4 vCPU / 16GiB 内存、最高 $193/月）即可容纳 **1.5TiB 未压缩日志（约 53 亿行）**，压缩后仅占 93GiB，成本 **$158.74/月**。
- 全并行查询引擎加稀疏索引，1 亿行量级内典型 SRE 查询平均耗时 **低于 1 秒**；1.5TiB 数据下平均 5.48 秒、P99 47.46 秒，开 parallel replicas 后整体再快 **约 2.5 倍**。
- 同等数据量下 Elastic Cloud 贵 **23 倍**、Datadog 贵 **42 倍**（14TiB 未压缩日志：CGW 每月 $276.28，Elastic $6,355，Datadog $11,628）。
- WarpStream 用对象存储同时充当存储层与网络层，彻底消除跨可用区（AZ）带宽费；Agent 无状态、无 JVM，2 个小 Agent 就能承受 10–20MiB/s 写入，成本几乎固定。
- 代价是**小数据量不划算**：未压缩数据低于 150GiB 时，CGW 那笔近乎恒定的固定成本反而高于 Elastic / Datadog。

## 导读

这篇要回答的问题是：既然大家公认日志成本失控，那能不能给出一套把账单「钉死」的架构，而不是又一个需要采样才能付得起的方案。作者的思路是拆成两段各自可预测的成本——WarpStream 负责吸收流量尖峰（成本固定），ClickHouse 负责存储与查询（压缩率 14x 让存储费几乎可以忽略）。文章用公开的 Web Server Access Log 数据集造出 6600 万到 53 亿行不等的规模，跑完 42 条模拟 SRE 下钻的查询，再把 ClickHouse、WarpStream、Elastic Cloud、Datadog 的公开定价折算成同一张表。读完能拿到三件事：一个可复现的基准仓库、一张按数据量查得到月成本的对照表，以及「固定成本在什么规模以下会变成劣势」的临界点。

---

## 引言

在生产环境里跑任何复杂技术栈却没有像样的可观测性，就像不开仪表盘开飞机。飞机当然能飞，飞行员也受过这种训练，但风险收益比相当糟糕，只能是万不得已的选择。

![驾驶舱](https://clickhouse.com/uploads/cockpit_5ce331be63.png)

作为[可观测性的第一根支柱](https://clickhouse.com/engineering-resources/best-open-source-observability-solutions)，集中式日志能用在很多地方：排查生产事故、处理客户工单、缓解安全事件，甚至理解用户是怎么使用产品的。

任何集中式日志存储最重要的能力，是能快速聚合、分析并检索来自各种来源的海量日志数据。这种集中化让排障流程更顺，更容易定位服务中断的根因。Elastic、Datadog 和 Splunk 正是靠这个价值主张取得了巨大成功。

**用户对价格越来越敏感，而[开箱即用方案高昂且不可预测的成本](/blog/breaking-free-from-rising-observability-costs-with-open-cost-efficient-architectures)迫使许多人采用激进的日志采样，这种妥协[本可以通过一套有效的日志管理策略避免](https://clickhouse.com/resources/engineering/managing-petabyte-scale-logs-without-sampling)。**

本文介绍 CGW 栈（ClickHouse、Grafana、WarpStream，即「Can't Go Wrong」），并演示它对典型日志数据能给出 10 倍以上的压缩率；再配合存储与计算分离，一个 ClickHouse Cloud 的 [Development 档实例](https://clickhouse.com/pricing)就能从容承载 **1.5TiB 日志数据**（假设列数与我们的样例数据相近，约 50 亿行），压缩后不到 100GiB。全并行化的查询执行引擎加上底层优化，保证在这些数据量上多数典型 SRE 查询的性能仍在 1 秒以内——我们的基准测试证实了这一点。

本次基准测试中压缩率最高达 14 倍，因此这个集群（压缩数据上限 1TiB）理论上能存下最多 14TiB 未压缩日志。用户既可以把这份额外容量用于进一步提高存储密度（如果查询性能没那么关键），也可以单纯用来延长数据保留时间。与 Elastic、[Datadog](https://clickhouse.com/resources/engineering/datadog-alternatives/) 等方案相比，节省幅度非常可观：同样的数据量，它们要贵 23 到 42 倍。

ClickHouse 可以单独作为日志存储引擎使用，但我们很清楚，用户往往更喜欢先把数据缓冲在 Kafka 里再写入 ClickHouse 的架构。这样做有一系列好处，主要是能吸收流量尖峰，同时让写入 ClickHouse 的负载保持恒定，并允许把数据转发给其他下游系统。为了让成本和运维都尽可能低，我们考虑的是同样做了存算分离的 Kafka 实现：WarpStream。再配上我们一贯推荐的 OTEL 做日志采集、Grafana 做可视化——这两者也是[掌握 Kubernetes 可观测性](https://clickhouse.com/resources/engineering/mastering-kubernetes-observability-guide)的关键组件。

## 为什么选 ClickHouse？

作为一个高性能 OLAP 数据库，ClickHouse 的用例非常广，包括[时间序列](https://clickhouse.com/blog/working-with-time-series-data-and-functions-ClickHouse)数据的实时分析。用例的多样性推动了[分析函数](https://clickhouse.com/docs/en/sql-reference/functions/)的极大丰富，几乎任何数据类型都能查询。这些查询能力，加上列式设计和可定制编解码器带来的极高压缩率，让越来越多用户把 ClickHouse 用作日志数据存储。通过存算分离、以对象存储作为主要数据存储，ClickHouse Cloud 进一步放大了这种成本优势——对于想[重新掌控可观测性 TCO](https://clickhouse.com/resources/engineering/observability-tco-cost-reduction) 的团队来说，这是一个关键的架构选择。

过去我们看到的更多是[大型 CDN 厂商用 ClickHouse 存日志](https://blog.cloudflare.com/tag/clickhouse/)；随着日志方案的成本越来越受关注，现在我们也越来越多地看到中小型企业在考虑把 ClickHouse 作为日志存储的替代方案。

![CGW 栈](https://clickhouse.com/uploads/CGW_stack_858b4d49a5.png)

{{< figure src="/images/posts/clickhouse/blog-0426-cost-predictable-logging-with-clickhouse-vs-datadog-elastic-stack/01-flow.svg" caption="CGW 栈的日志链路：OTEL 采集后经 WarpStream 以 Kafka 协议缓冲，再由 ClickPipes 写入 ClickHouse Cloud，Grafana 通过官方插件查询；每层都能独立伸缩，因此成本可按层估算。" >}}

## WarpStream 是什么？

WarpStream 是一个兼容 Apache Kafka® 协议的数据流平台，直接跑在任意通用对象存储之上。和 ClickHouse 一样，WarpStream 从设计之初就面向分析型用例，目标是尽可能经济地管理海量的机器生成数据流。

WarpStream 没有 Kafka broker，取而代之的是「Agent」。Agent 是无状态的 Go 二进制（没有 JVM！），能讲 Kafka 协议，但与传统 Kafka broker 不同：任何 WarpStream Agent 都可以充当任何 topic 的「leader」、为任何 consumer group 提交 offset，或担任集群的协调者。没有哪个 Agent 是特殊的，所以按 CPU 使用率或网络带宽做自动扩缩容非常容易。

这之所以可行，是因为 WarpStream 既分离了计算与存储，也分离了数据与元数据。每个 WarpStream「Virtual Cluster」的元数据都存放在一个自研的元数据数据库中，该数据库从零写起，专门为以最高性能和最低成本解决这个问题。

![WarpStream 架构](https://clickhouse.com/uploads/warpstream_architecture_67cd971aba.png)

WarpStream 把对象存储当作唯一的主存储、本地磁盘用量为零，这使它在分析型数据上比其他 Apache Kafka 实现更有优势。

具体来说，WarpStream [用对象存储同时充当存储层和网络层，从而完全避开跨 AZ 带宽成本](https://www.warpstream.com/blog/kafka-is-dead-long-live-kafka)；而在传统 Apache Kafka 部署里，这笔费用很容易占到整个工作负载总成本的 80%。此外，Agent 的无状态特性使把吞吐扩展到 GiB/s 量级变得很实际（甚至很简单）。

这些特性让 WarpStream 非常适合日志方案——日志的吞吐量往往很大、对价格极度敏感，而几秒钟的投递延迟完全可以接受。

想部署一套 WarpStream 做测试的用户，可以按[这些说明](https://github.com/warpstreamlabs/warpstream-fly-io-template)把测试集群部署到 Fly.io，或按[这些说明](https://railway.app/template/30Xa3Y?referralCode=kKBYG0)部署到 Railway。

## ClickHouse Cloud Development 档

ClickHouse Cloud 允许用户以存算分离的方式部署 ClickHouse。生产档可以自己控制分配给服务的 CPU 和内存，或让它动态自动伸缩；而 Development 档为我们的低成本日志存储提供了理想方案。它建议的存储上限是 1TiB，计算限制为 4 CPU / 16 GiB 内存，因此这类实例每月不会超过 **$193**（假设 1TiB 全部用满）。其他场景下成本通常更低，因为服务在闲置时可以挂起；但我们假设日志摄入是连续的，这条用不上。即便如此，考虑到 ClickHouse 能达到约 14 倍压缩率，这个服务对于需要存最多 14TiB 原始日志的用户来说仍是理想选择。

注意 Development 档使用的副本节点数比生产档少——2 个而不是 3 个。这个可用性水平对日志场景也够了：日志通常副本因子为 2 就能满足 SLA 要求。最后，1TiB 压缩数据的存储上限让成本模型可以做得非常简单，下面我们就给出这个模型。

## 示例数据集

为了在 ClickHouse Cloud 的 Development 档实例上对日志用例做基准测试，我们需要一个有代表性的数据集。这里我们使用公开的 [Web Server Access Log 数据集](https://www.kaggle.com/datasets/eliasdabbas/web-server-access-logs/)。这个数据集的 schema 虽然简单，但等价于常见的 nginx 和 Apache 日志。

```bash
54.36.149.41 - - [22/Jan/2019:03:56:14 +0330] "GET /filter/27|13%20%D9%85%DA%AF%D8%A7%D9%BE%DB%8C%DA%A9%D8%B3%D9%84,27|%DA%A9%D9%85%D8%AA%D8%B1%20%D8%A7%D8%B2%205%20%D9%85%DA%AF%D8%A7%D9%BE%DB%8C%DA%A9%D8%B3%D9%84,p53 HTTP/1.1" 200 30577 "-" "Mozilla/5.0 (compatible; AhrefsBot/6.1; +http://ahrefs.com/robot/)" "-"
31.56.96.51 - - [22/Jan/2019:03:56:16 +0330] "GET /image/60844/productModel/200x200 HTTP/1.1" 200 5667 "https://www.zanbil.ir/m/filter/b113" "Mozilla/5.0 (Linux; Android 6.0; ALE-L21 Build/HuaweiALE-L21) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/66.0.3359.158 Mobile Safari/537.36" "-"
31.56.96.51 - - [22/Jan/2019:03:56:16 +0330] "GET /image/61474/productModel/200x200 HTTP/1.1" 200 5379 "https://www.zanbil.ir/m/filter/b113" "Mozilla/5.0 (Linux; Android 6.0; ALE-L21 Build/HuaweiALE-L21) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/66.0.3359.158 Mobile Safari/537.36" "-"
```

这个 3.5GiB 的数据集包含约 1000 万行日志，覆盖 2019 年的 4 天。更重要的是，各列的基数与数据的周期性模式都有真实数据的代表性。我们用一个[公开脚本](https://github.com/db-benchmarks/db-benchmarks/blob/main/tests/logs10m/prepare_csv/converter.php)把它转成 CSV\* 以便简化插入，各文件大小仍可比。得到的 ClickHouse schema 如下：

```sql
CREATE TABLE logs
(
  `remote_addr` String,
  `remote_user` String,
  `runtime` UInt64,
  `time_local` DateTime,
  `request_type` String,
  `request_path` String,
  `request_protocol` String,
  `status` UInt64,
  `size` UInt64,
  `referer` String,
  `user_agent` String
)
ENGINE = MergeTree
ORDER BY (toStartOfHour(time_local), status, request_path, remote_addr)
```

> 这是一个朴素、未优化的 schema。还有进一步优化空间，在我们的测试里能把压缩率再提升 [5%](https://github.com/ClickHouse/simple-logging-benchmark/blob/main/results/compression.md#more-optimized-schema)。但上面的写法代表的是新用户的入门体验，因此我们刻意用最不利的配置来测。其他可选 schema 见[此处](https://github.com/ClickHouse/simple-logging-benchmark/blob/main/results/compression.md#more-optimized-schema)，那里也给出了压缩率的变化。

我们把数据复制延展到一个月，以便推算更典型的保留周期。这会导致数据中固有的模式被重复，但对我们的测试来说足够，也与日志场景里常见的周期性变化类似。

![周期性模式](https://clickhouse.com/uploads/cyclic_pattern_b64f540176.png)

这个月的数据包含 6600 万行、20GiB 原始 CSV/日志数据。为了在更大型的测试中复制数据又保留其数据特性，我们用了一个简单技巧：不是直接复制，而是把已有数据与一份顺序被打乱的副本合并。具体做法是[一个简单脚本](https://github.com/ClickHouse/simple-logging-benchmark/blob/main/duplicate_data.py)，逐行交替读取原始文件与随机化文件，把两边的内容都写进目标文件，并把「配对的两行」都标上原始文件里的日期。这样上面那个周期性模式就被保留下来。如果只是简单复制行，重复行会被挨在一起，反而有利于压缩，造成不公平的对比——而且随着数据被复制得越多，偏差越大。下面展示用上述技巧把同一份数据复制到 1.33 亿、5.34 亿和 10 亿行的结果。

![日志量随时间增长](https://clickhouse.com/uploads/logs_over_time_7e0dffed30.png)
_\* 生产环境我们建议使用 OTEL 之类的采集器来做这件事。_

## 用 ClickPipes 加载日志数据——一分钟内搭好数据管道

我们基准测试用到的所有文件都放在 S3 桶 `s3://datasets-documentation/http_logs/` 里，可下载，也方便用户复现测试。为方便起见，数据是 CSV 格式。想把这批数据加载到代表性环境的用户，可以用我们提供的[这个工具](https://github.com/warpstreamlabs/clickpipes-data-loader)，它会把数据推到一个 WarpStream 实例，如下所示。

```bash
clickpipes -broker $BOOTSTRAP_URL -username $SASL_USERNAME -password $SASL_PASSWORD -topic $TOPIC -file data-66.csv.gz
wrote 0 records in 3.5µs, rows/s: 0.000000
generated schema: [time_local remote_addr remote_user runtime request_type request_path request_protocol status size referer user_agent]
wrote 10000 records in 63.2115ms, rows/s: 158198.854156
wrote 20000 records in 1.00043025s, rows/s: 19991.397861
wrote 30000 records in 2.000464333s, rows/s: 14996.517996
wrote 40000 records in 3.000462042s, rows/s: 13331.279947
wrote 50000 records in 4.000462s, rows/s: 12498.556286
```

接下来要从 WarpStream 消费这些数据，用户可以用 ClickPipes——ClickHouse Cloud 的原生摄入工具——把数据写入 ClickHouse。下面演示这个过程。

![用 ClickPipes 从 WarpStream 写入日志](https://clickhouse.com/uploads/clickpipes_for_logs_11ec2bc51d.gif)

只想测试 ClickHouse 本身的用户，可以在 ClickHouse 客户端里用一条命令加载样例数据文件，如下所示。

```sql
INSERT INTO logs FROM INFILE 'data-66.csv.gz' FORMAT CSVWithNames
```

## 压缩

为了评估 ClickHouse 的存储效率，我们给出上述数据集在不同日志事件数量下的未压缩与压缩大小。这里的未压缩大小可以类比成 CSV 或原始日志格式的原始数据量（虽然略小一点）。

```sql
SELECT
	table,
	formatReadableQuantity(sum(rows)) AS total_rows,
	formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
	formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
	round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.parts
WHERE (table LIKE 'logs%') AND active
GROUP BY table
ORDER BY sum(rows) ASC

┌─table─────┬─total_rows─────┬─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ logs_66   │ 66.75 million  │ 1.27 GiB    	   │ 18.98 GiB     	   │ 14.93 │
│ logs_133  │ 133.49 million │ 2.67 GiB    	   │ 37.96 GiB     	   │ 14.21 │
│ logs_267  │ 266.99 million │ 5.42 GiB    	   │ 75.92 GiB     	   │	14 │
│ logs_534  │ 533.98 million │ 10.68 GiB   	   │ 151.84 GiB    	   │ 14.22 │
│ logs_1068 │ 1.07 billion   │ 20.73 GiB   	   │ 303.67 GiB    	   │ 14.65 │
│ logs_5340 │ 5.34 billion   │ 93.24 GiB   	   │ 1.48 TiB      	   │ 16.28 │
└───────────┴────────────────┴─────────────────┴───────────────────┴───────┘
```

无论数据量多大，压缩率都稳定在约 14 倍。我们最大的数据集（超过 50 亿行、1.5TiB 未压缩数据）压缩率更高。我们认为这是因为初始样本只有 1000 万行，数据复制后重复度更高。注意，通过[进一步的 schema 优化](https://github.com/ClickHouse/simple-logging-benchmark/blob/main/results/compression.md#more-optimized-schema)，磁盘上的总大小还能再降约 5%。

重要的是，即便是我们最大的数据集也只占 Development 服务不到 10% 的存储，不到 100GiB。用户如果想要，可以在成本仅小幅增加的情况下保留十个月的数据（见下文[成本分析](https://docs.google.com/document/d/11FbjaHnBl6cHd2s1iqrAaI0zh21Mj_-pocgsWBlf2i8/edit#heading=h.i5j62jp8ewu9)）。

## 可视化日志数据

可视化我们推荐 Grafana 加[官方 ClickHouse 插件](https://github.com/grafana/clickhouse-datasource)。为了在代表性查询负载下对 ClickHouse 做基准测试，我们使用下面这个仪表盘。它包含 7 个可视化，每个都混合使用了聚合：

1. 折线图：日志量随时间的变化
2. 指标：入站 IP 地址总数
3. 柱状图：访问最多的前 5 个站点路径
4. 多线图：状态码随时间的变化
5. 多线图：平均响应时间与 P99 响应时间随时间的变化
6. 条形仪表：各 HTTP 请求类型传输的数据量
7. 柱状图：按次数排序的 Top IP 地址

每个可视化背后的完整查询见[此处](https://github.com/ClickHouse/simple-logging-benchmark/tree/main/queries)。

![仪表盘](https://clickhouse.com/uploads/dashboard_22b9c2a06e.png)

然后我们对这个仪表盘施加一系列用户下钻操作，模拟用户诊断某个具体问题的过程。我们录下产生的查询，用于下面的基准测试。操作序列如下，所有过滤条件都是累加的，以此模拟用户逐步下钻：

* **打开仪表盘**，时间范围取最近 6 小时。
* **查找错误**，下钻到 404 状态码，即 `status=404`。
* **缩小错误范围**，再增加一个 `request_path` 过滤条件。
* **定位受影响的用户**，用 `remote_addr` 列过滤到某个具体 IP。
* **评估 SLA 违约**，查找响应时间超过 4 秒的访问。
* **拉远视角**到整月，找出随时间变化的模式。

这些操作是人为构造的，不对应任何具体事件，但目标是在模拟 SRE 使用集中式日志方案的典型模式。完整的查询见[此处](https://github.com/ClickHouse/simple-logging-benchmark/tree/main/queries)。

下面我们在不同日志量上评估这些查询的性能。

## 查询性能

7 个可视化、6 次下钻，一共产生 42 条查询。查询按仪表盘实际使用方式来执行：一次并发跑 7 条，并带上对应的下钻条件。在施加任何查询负载之前，我们确保各类缓存（包括文件系统缓存）都已被清空。每条查询执行 3 次。下面给出不同数据量下的平均性能，完整结果见[此处](https://github.com/ClickHouse/simple-logging-benchmark/tree/main/results)。

所有测试都可以用[这个仓库](https://github.com/ClickHouse/simple-logging-benchmark/tree/main)里的脚本复现。下面给出不同日志量下的平均值、95 分位和 99 分位性能。

| 行数（百万） | 未压缩数据（GiB） |  95 分位 |  99 分位 | 平均值 |
|:---------------:|:-----------------------:|:-----:|:-----:|:-------:|
|      66.75      |          18.98          |  0.36 |  0.71 |   0.1   |
|      133.5      |          37.96          |  0.55 |  1.04 |   0.14  |
|       267       |          75.92          |  0.78 |  1.72 |   0.21  |
|       534       |          151.84         |  1.49 |  3.82 |   0.4   |
|     1095.68     |          303.67         |  5.18 |  8.42 |   1.02  |
|     5468.16     |         1515.52         | 31.05 | 47.46 |   5.48  |

![未压缩数据量与响应时间](https://clickhouse.com/uploads/uncompressed_vs_response_time_f4091940d8.png)

在数据量增长到 10 亿行之前，所有查询的平均性能都在 1 秒以内。可以看到，多数查询的性能并没有随数据量显著劣化，而是好于线性——这得益于 [ClickHouse 的稀疏索引](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)。

更高的分位数来自冷查询，因为我们的基准测试没有预热时间。如下所示，这些较慢的查询也与最后一次下钻行为相关，即把数据按 30 天可视化。这类访问本身并不频繁，SRE 通常关注更窄的时间窗口。即便如此，即使是我们最大的 1.5TiB 测试，平均性能也仍在 6 秒以下。

下面给出不同下钻与数据量下仪表盘各可视化的平均性能。

![18GB 日志的响应时间](https://clickhouse.com/uploads/response_time_18_gb_logs_3151832bc1.png)

在 6600 万行、即 19GiB 时，所有查询平均都在 0.1 秒以内。

![75GB 日志的响应时间](https://clickhouse.com/uploads/response_time_75_gb_logs_c8b1dd459d.png)

把数据量比上一测试放大 4 倍，得到 2.67 亿行、76GiB 的结果。尽管数据变多，所有查询的性能与上一测试仍然相当。

![303GB 日志的响应时间](https://clickhouse.com/uploads/response_time_303_gb_logs_5e420934a6.png)

再把数据量放大 4 倍到 300GiB、约 10 亿行，所有查询的平均性能仍在 1 秒以内。

![1500GB 日志的响应时间](https://clickhouse.com/uploads/response_time_1500_gb_logs_cdde312de1.png)

最后一次测试我们把数据量提到 1.5TiB 未压缩数据、即 53 亿行。与首次打开仪表盘（除了时间不施加任何过滤）相关的查询，即那些最慢的查询，耗时约 1.5 到 3 秒。所有涉及下钻的查询都轻松在 1 秒内完成。

细心的读者会发现，上面没有包含最后那批「拉远到整月」时的查询性能。它们是最昂贵的查询，耗时会把上面的图压得看不清，因此单独给出。

![拉远视角下未压缩数据量与响应时间](https://clickhouse.com/uploads/uncompressed_data_response_time_zoom_out_2a5ad1e33b.png)

如你所见，这一步的性能很大程度上取决于被查询的数据量；在最大的 1.5TiB 负载之前，平均性能保持在 5 秒以内。我们认为这类覆盖全量数据的查询不会频繁发生，也不属于典型的 SRE 工作流。但即便这类查询很少，我们仍可以借助 ClickHouse 的特性改善它们的性能。下面我们就在这个较大数据集上探讨可行手段。

### 改善查询性能

上面结果显示，仪表盘多数查询的平均性能都在几秒以内。而我们那条「拉远」查询——SRE 试图找出整月的趋势——耗时长达 50 秒。这不完全是线性扫描（我们仍在施加过滤条件），但这条查询是 CPU 密集型的，而 Development 服务里两个节点各只有两个核。默认情况下，查询只在接收该查询的那个节点上执行。因此，把这些查询的计算分摊到集群所有节点、让 4 个核算力参与聚合，会带来收益。

在 ClickHouse Cloud 中，可以用 parallel replicas 实现这一点。该特性允许把聚合查询的工作分散到集群所有节点上，从同一个单分片读取数据。这个特性虽然还是实验性的，但已在 ClickHouse Cloud 的部分工作负载中使用，预计很快 GA。

下面给出在最后「拉远」这一步的所有查询上启用 parallel replicas、用上整个集群资源后的结果。这里是最大那个 1.5TiB 的数据集，完整结果见[此处](https://github.com/ClickHouse/simple-logging-benchmark/blob/main/results/parallel_replicas.md)。

|                        | 按时间的简单计数 | 按状态码随时间的计数 | remote_addr 去重计数 | 按次数的 request_path | 按次数的 remote_addr | 随时间的平均与 P99 响应时间 | 按 request_type 的传输总字节 |
|------------------------|:----------------------:|:-------------------------:|:---------------------------:|:---------------------:|:--------------------:|:---------------------------------------------------------------:|:---------------------------------------:|
| 启用 Parallel Replicas |          24.8          |           10.81           |            10.84            |          9.74         |         9.75         |                               9.31                              |                   8.89                  |
|  未启用 Parallel Replicas  |          52.46         |           31.35           |            40.26            |         20.41         |         15.14        |                              25.29                              |                   23.2                  |
|         加速比        |          2.12          |            2.9            |             3.71            |          2.1          |         1.55         |                               2.72                              |                   2.61                  |

![启用 parallel replicas 后拉远查询的性能](https://clickhouse.com/uploads/performance_zoom_out_parallel_replicas_ee298c1e72.png)

如上所示，启用 parallel replicas 后我们的查询平均加速约 2.5 倍，响应时间最多 24 秒，多数在 10 秒内完成。注意，根据我们的测试，只有需要聚合的行数很多时 parallel replicas 才有收益；对较小的数据集，分发成本会超过收益。在未来的 ClickHouse 版本中，我们计划让这个特性更自动化，而不是依赖用户根据数据量手动[应用合适的设置](https://github.com/ClickHouse/simple-logging-benchmark/blob/main/results/parallel_replicas.md#settings)。

## 成本分析

### ClickHouse

使用 ClickHouse Cloud Development 档的成本主要由计算单元主导，存储数据另计一小笔费用。相对而言，得益于 ClickHouse Cloud 使用对象存储，这个工作负载的存储成本极小。因此我们鼓励用户更长时间地保留数据，而不用担成本会累积。

* 每小时 $0.2160。假设服务始终活跃，约为 $0.2160 x 24 x 30 = $155.52
* 压缩数据每 TiB 每月 $35.33

据此我们可以用一个简单算式估算前面各数据量的成本。

| 未压缩大小（GiB） | 压缩后大小（GiB） | 行数（百万） | 计算保留成本（1 个月，$） | 存储成本（$） | 每月总成本（$） |
|:-----------------------:|:---------------------:|:-------------------------:|:-------------------------------------:|:----------------:|:------------------------:|
|          18.98          |          1.37         |           66.75           |                 155.52                |       0.05       |          155.57          |
|          37.96          |          2.96         |           133.49          |                 155.52                |        0.1       |          155.62          |
|          75.92          |          5.42         |            267            |                 155.52                |        0.19      |          155.71          |
|          151.84         |         10.68         |            534            |                 155.52                |        0.37      |          155.89          |
|          303.67         |         20.73         |            1070           |                 155.52                |        0.72      |          156.24          |
|         1515.52         |         93.24         |            5370           |                 155.52                |        3.22      |        **$158.74**       |
|          14336          |          1024         |           58976           |                 155.52                |       35.33      |        **$190.85**       |

如前所述，这里的未压缩大小可以认为等价于 CSV 等非结构化格式的原始日志。很明显，存储成本极小——我们最大那个 1.5TiB 未压缩数据的测试用例，存储只花了 $3。

表中最后一行推算的是把 Development 档 1TiB 压缩存储全部用满时的成本。这可以通过延长数据保留时间或提高每月数据量实现，等价于超过 580 亿行数据、14TiB 未压缩日志。这仍然只需每月 $190。由于对象存储便宜，这比我们最大的 1.5TiB 未压缩测试用例只贵 $32！

> 💡 **译注**：这套定价的关键在于「计算费固定、存储费近似线性但基数极小」。$155.52 那笔是按 4 vCPU / 16GiB 的服务一直开着算的，与数据量基本无关；真正随数据量增长的只有 $35.33/TiB·月 的存储费，而 14 倍压缩率把它又砍了一个数量级。所以从 19GiB 涨到 1.5TiB，月账单只从 $155.57 变成 $158.74——涨幅 2%。这也是为什么作者强调「成本可预测」：不是便宜，而是不随数据量爆炸。反过来说，当数据量很小、固定那部分占比很高时，这个模型就变成了劣势，后面对比表正好印证了这点。

### WarpStream

WarpStream 的定价测算更简单，没有复杂查询要跑。这个场景里 WarpStream 扮演的是低成本、可扩展的缓冲层。我们假设传输过程中的压缩率明显更低，只有 4 倍，因为数据不是列式组织的，而且客户端可能在生产或消费小批次（取决于配置）。最后我们还假设 48 小时保留足够，因为 WarpStream 只是位于 ClickHouse 前面的临时缓冲，不是最终目的地。下面给出完整 14TiB 数据的成本。

| 未压缩大小（GiB） | 吞吐 MiB/s | Agent 计算成本（$） | 存储成本（2 天，$） | S3 API 成本 | 每月总成本（$） |
|:-----------------------:|:----------------:|:-------------------------:|:-------------------------:|:------------:|:------------------------:|
|          18.98          |     1.8Kib/s     |           $21.4           |           $0.007          |      $58     |            $80           |
|          37.96          |     3.6KiB/s     |           $21.4           |           $0.014          |      $58     |            $80           |
|          75.92          |      7KiB/s      |           $21.4           |           $0.028          |      $58     |            $80           |
|          151.84         |      14KiB/s     |           $21.4           |           $0.057          |      $58     |            $80           |
|          303.67         |      29KiB/s     |           $21.4           |           $0.116          |      $58     |            $80           |
|         1515.52         |     146KiB/s     |           $21.4           |           $0.58           |      $58     |            $80           |
|          14336          |    1.38 MiB/s    |           $21.4           |           $5.49           |      $58     |            $85           |

> 以上使用 Fly.io 的 2x shared-cpu-1x、2GiB 内存

注意 WarpStream 的计算与 S3 API 成本相对是「固定」的，工作负载还能再涨 5–10 倍而这两项都不变。这是因为高可用至少要跑两个 Agent。然而即便是这套配置里两个小 Agent，也能轻松承受 10–20MiB/s 的写入，比表中最高一行还高出一个数量级以上。所以计算成本保持不变。

此外，S3 API 成本也基本固定，因为无论负载多大，Agent 都每 250 ms 生成一个文件。不过随着写入量增加，批处理也随之变大，成本会保持固定，直到工作负载的总写入吞吐超过 8MiB 的最大摄入文件大小。

### 小结

下面给出不同日志量下 CGW 栈每月的总成本。

| 未压缩大小（GiB） | WarpStream 每月成本（$） | ClickHouse 每月成本（$） | 总成本（$） |
|:-----------------------:|:-----------------------------:|:-----------------------------:|:--------------:|
|          18.98          |               80              |             155.57            |     235.57     |
|          37.96          |               80              |             155.62            |     235.62     |
|          75.92          |               80              |             155.71            |     235.71     |
|          151.84         |               80              |             155.89            |     235.89     |
|          303.67         |               80              |             156.24            |     236.89     |
|         1515.52         |               80              |             158.74            |     238.74     |
|          14336          |             85.43             |             190.85            |     276.28     |

以上不含 OTEL collector（或等价物）的成本，我们假设它在边缘侧运行、开销可以忽略。

## 成本对比

为了提供一些相对参照，我们把 CGW 栈的成本与日志领域两个领先方案做了对比，即 Datadog 和 Elastic Cloud。

读者需要记住，这里并不是严格的同口径对比：Elastic 和 Datadog 在主力的存储/查询能力之外，还提供了完整的日志使用体验；另一方面，我们对比的两个替代方案都不包含 Kafka 或兼容 Kafka 的排队机制。

不过从功能角度看，核心目标是一致的，CGW 是这个核心日志用例的有效替代方案。下表展示成本差异，数据来自公开的定价计算器，并基于以下假设：

* **CGW 每月成本**：由上文提到的 WarpStream + ClickHouse Cloud 成本构成，并假设使用 Grafana Cloud 免费档实例。
* **Elastic Cloud 每月成本**：假设 Elastic 标准档（最低档），跑在通用硬件规格上，2 个可用区、1 个免费 Kibana 实例。我们还假设数据压缩比为 1:1。
* **Datadog 每月成本**：假设只保留 30 天，并签年度承诺（30 天是 [datadoghq.com/pricing](https://www.datadoghq.com/pricing) 上有公开定价的最长保留期）
* 此外，两个替代方案都不包含必须单独部署和评估的 Kafka 或兼容 Kafka 的排队机制。我们为替代方案去掉了这部分成本。

| 未压缩大小（GiB） | 压缩后大小（GiB） | 行数（百万） | CGW 每月成本（$） | Elastic Cloud 每月成本（$） | Elastic Cloud / CGW 倍数 | Datadog 每月成本（$） | Datadog / CGW 倍数 |
|:-----------------------:|:---------------------:|:-------------------------:|:----------------------:|:--------------------------------:|:----------------------------:|:--------------------------:|:----------------------:|
|          18.98          |          1.37         |           66.75           |           241          |                $82               |             x 0.3            |            $143            |          x 0.6         |
|          37.96          |          2.96         |           133.49          |         241.05         |                $82               |             x 0.3            |            $143            |          x 0.6         |
|          75.92          |          5.42         |            267            |         241.14         |               $131               |             x 0.5            |            $234            |          x 1.0         |
|          151.84         |         10.68         |            534            |         241.32         |               $230               |             x 1.0            |            $415            |          x 1.7         |
|          303.67         |         20.73         |            1070           |         241.67         |               $428               |             x 1.8            |            $776            |          x 3.2         |
|         1515.52         |         93.24         |            5370           |         244.17         |              $3,193              |            x 13.1            |           $5,841           |         x 23.9         |
|          14336          |          1024         |           58976           |         276.28         |              $6,355              |            x 23.0            |           $11,628          |         x 42.1         |

如上所示，任何小工作负载（未压缩数据 <150 GiB）下，CGW 栈那笔几乎恒定的成本并不划算，替代方案更有吸引力。但超过这个阈值后我们很快看到，替代方案的成本增长比其承载的数据量更快——1.5 TiB 日志数据时，Elastic Cloud 达到 23 倍、Datadog 达到 42 倍。

![Datadog、Elastic 与 ClickHouse 的成本对比](https://clickhouse.com/uploads/datadog_elastic_clickhouse_71d6a2a362.png)

基于上述结果，我们得出结论：CGW 栈是一个性价比很高的替代方案，能轻松扩展到多 TB 规模而不损伤成本。这种成本可预测性，对预期系统会增长、希望避免未来被账单惊吓的用户是明显优势。超过这个规模，用户随时可以升级到生产级的 ClickHouse Cloud 服务来跟上不断增长的体量。我们预计在体量超过 100TiB 乃至 PiB 时，成本节省会更加可观——大型 CDN 厂商用 ClickHouse 存日志已经证明了这一点。

除了成本效率，拥有一个功能完整的现代分析存储还意味着你可以把用例扩展到基础的日志存储与检索之外，享受 ClickHouse [活跃的集成生态](https://clickhouse.com/docs/en/integrations)。例如，你可以决定用 S3 表函数把大量日志以 Parquet 格式存到远端对象桶里做归档，进一步扩展保留能力。

## 结论

本文介绍了 CGW 栈——一套基于 ClickHouse Cloud、WarpStream 和 Grafana 的日志方案。如果使用 ClickHouse Cloud 的 Development 服务，这套栈每月不到 $300 就能高效存储最多 14TiB 未压缩数据。同等数据量下，它比可比的 Elastic Cloud 部署成本效率高 23 倍，比 Datadog 便宜最多 42 倍。

## 总结

- **成本可预测来自分层**：WarpStream 吸收尖峰且成本固定（$80/月量级），ClickHouse Cloud 的存储费因 14x 压缩而几乎可忽略，两段相加就是账单，不随流量波动。
- **14 倍压缩率与数据量无关**：从 6600 万行到 53 亿行，压缩比稳定在 14–16 倍，这是列式存储加可定制编解码器的直接结果，也是「1TiB 压缩额度存得下 14TiB 原始日志」这个换算的前提。
- **查询性能的边界要看清**：10 亿行以内平均亚秒级；1.5TiB 时平均 5.48 秒、P99 47 秒，且慢查询集中在冷缓存与整月拉远这类低频操作上。开 parallel replicas 可再快 2.5 倍，但只在需要聚合的行数很大时才划算。
- **固定成本是双刃剑**：未压缩数据低于约 150GiB 时，CGW 的 $241/月 反而贵过 Elastic（$82）和 Datadog（$143）。这套架构的甜点在 TB 级以上。
- **对比口径并不完全对等**：Elastic / Datadog 提供了超出存储与查询的完整日志体验，且两个替代方案都没算 Kafka 缓冲层的钱。引用「23 倍 / 42 倍」时要把这层差异一并说明。
- **可复现**：数据集、schema、42 条查询、并行副本设置和结果全部放在 `ClickHouse/simple-logging-benchmark` 仓库，可以自己重跑。

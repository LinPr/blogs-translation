# ClickHouse 与「一万亿行挑战」

> 原文标题：ClickHouse and The One Trillion Row Challenge
> 原文链接：https://clickhouse.com/blog/clickhouse-1-trillion-row-challenge
> 发布日期：2024-03-04
> 原文作者：Dale McDiarmid

---

## 核心要点

- 把 Dask 扩展的 1 万亿行挑战跑通：ClickHouse 用 8 台 spot 实例查询 `s3://coiled-datasets-rp/1trc` 上的 2.4 TiB Parquet，**实际花费 $0.56**。
- 关键手段是「就地查询」：用 `s3Cluster` 直接读 S3 上的 Parquet，不做加载，避免一次性加载的 385 秒开销抵掉收益。
- 两个调优参数决定成败：`max_download_buffer_size` 从默认 10 MiB 提到 50 MiB（约等于单个文件大小），让每个文件由单线程下完，S3 等待降约 20%；`max_threads` 提到 128 后单机查询从 454s → 303s → 138s。
- 单机 `c7g.12xlarge`（48 vCPU）查 1111 亿行只要 138 秒，此时 48 核用到 46 个、读吞吐约 2 GiB/s，已明确是 CPU bound 而非网络 bound。
- 整轮实验总耗时 499 秒（查询 178.94s + 集群创建约 2 分 10 秒 + 销毁约 3 分钟），按 `(499/3600) * 8 * 0.7162` 估算 $0.79，按 Spot 数据流实际账单汇总 $0.56。
- 对照实验：把数据装进 MergeTree 后，同规模集群上全表扫描只需 **16.5 秒**，但加载本身在 300 核 ClickHouse Cloud 集群上花了 385 秒。

## 导读

这是「十亿行挑战」的续集，但问题变了：数据量放大一千倍之后，瓶颈从「怎么写一个快的 Java 程序」变成了「怎么在几分钟内临时搭出一套足够大的集群，并且只为这几分钟付钱」。作者的答案是 spot 实例 + Pulumi 全脚本化 + S3 就地查询，最终拿到 3 分钟、0.56 美元的结果。文章里最有价值的部分不是最终数字，而是中间那两轮调优推理：为什么 CPU 只用了一半、为什么加大下载缓冲区就能把 S3 等待降下来、以及为什么「先纵向再横向」。读者还能看到一个诚实的边界声明——这套脚本为了省钱牺牲了生产环境该有的一切。

---

上个月，我们正式回应了 [Decodable 的 Gunnar Morling](https://github.com/gunnarmorling/1brc) 提出的、大获成功的十亿行挑战。这个挑战要求参赛者写一个 Java 程序，从一个包含 10 亿条测量记录的文本文件里算出每个城市的最低、平均和最高温度。我们对这个挑战的回应显然用了 ClickHouse——尽管受限于它并不是针对该问题的专用解法，仍然在规则规定的硬件规格下跑出了约 19 秒的相当不错的成绩。

任何有经验的 ClickHouse 用户都知道，10 亿行对 ClickHouse 来说相当小，用户经常在万亿级的数据集上做聚合。所以当这个挑战最近被 Dask [扩展到 1 万亿行](https://medium.com/coiled-hq/one-trillion-row-challenge-5bfd4c3b8aef)时，我们的好奇心被勾了起来。

在这篇博客里，**我们提交了自己对 1 万亿行数据集的查询尝试——在 3 分钟内完成查询，花费 $0.56！** 我们最初的解法用的是中等规格的硬件，而这个更大的挑战在一台笔记本或相当于小型工作站的机器上就有点难办了。

于是我们转向使用 [AWS 的 spot 实例](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/using-spot-instances.html)，同时力求在成本与性能之间取得折中。得益于 AWS 大致线性的定价模型，这件事很直接：我们只需找出 AWS 里性价比最好、能让查询性能最优的实例。用一份 Pulumi 脚本，我们可以拉起一个 ClickHouse 集群、跑查询、再关掉所有资源——总共只要 $0.56！

> **Note**
> 顺便说一句，好奇的读者可以知道：如果把这些数据加载进 MergeTree，查询可以在 16 秒内完成！但这会带来加载时间，我们认为那算作弊 :)

## 数据集

Dask 提供的数据结构与原始挑战一致，包含城市和温度两列。正如他们在原始博客中讨论的，这种体量的数据需要一种比十亿行挑战所用 CSV 压缩更好的格式。因此他们以 Parquet 格式把数据放在下面这个 requester-pays 桶里，也就是说，下载者需要提供 AWS 访问密钥并承担传输费用。

`s3://coiled-datasets-rp/1trc`

不过，只要我们确保 ClickHouse 集群部署在与该桶相同的区域（`us-east-1`），就可以避免数据传输费用，同时优化网络带宽与延迟。

完整数据集由 2.4 TiB 的 parquet 文件组成，共 10 万个文件，每个文件 1000 万行、约 23–24 MiB。

## 就地查询

经常被访问的数据集可以加载进 ClickHouse 这样的分析型数据库以便快速查询。但对于不常使用的数据集，有时把它们留在 S3 这样的「lake house」里、并具备就地做临时分析查询的能力会更有帮助。在 AWS 生态里，用户可能熟悉 Amazon Athena 这类技术，它提供直接用标准 SQL 分析 Amazon S3 中数据的能力。

> **Note**
> 既能查询 lakehouse、又能充当实时分析数据库的技术，可以被称为[实时数据仓库](https://clickhouse.com/blog/the-unbundling-of-the-cloud-data-warehouse)。

ClickHouse 同时提供这两种能力。就我们这个挑战而言，我们只需要执行一次查询。正如我们在[十亿行挑战结果](https://clickhouse.com/blog/clickhouse-one-billion-row-challenge)中指出的，虽然数据加载进 ClickHouse 之后最终查询会更快，但实际加载时间会抵掉所有好处。所以我们使用 ClickHouse 的 [s3 函数](https://clickhouse.com/docs/en/sql-reference/table-functions/s3)来「就地」查询数据。

```sql
SELECT
    count() as num_rows,
    uniqExact(_file) as num_files
FROM s3('https://coiled-datasets-rp.s3.us-east-1.amazonaws.com/1trc/measurements-*.parquet', 'AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY', headers('x-amz-request-payer' = 'requester'))

┌──────num_rows─┬─num_files─┐
│ 1000000000000 │    100000 │
└───────────────┴───────────┘
```

作为一个简单示例，我们可以用一条简单查询确认总行数和文件数。

> **Note**
> 要访问 requester-pays 桶，任何请求都必须带上 `'x-amz-request-payer' = 'requester'` 这个 header。在上面的调用里，这是通过给 s3 函数传 `headers('x-amz-request-payer' = 'requester')` 参数实现的。

## 一条简单的查询

我们之前针对十亿行挑战的查询里包含了一些优化，用来减少字符串格式化并确保数据以正确格式返回。多亏了 Parquet 格式，我们不需要做任何字符串解析。因此我们的查询就是一个简单的 `GROUP BY`。

## 最小化 AWS 成本

为了把查询成本压到最低，我们可以利用 [AWS 的 spot 实例](https://aws.amazon.com/ec2/spot/)。这类实例允许你通过 AWS API 竞标（设有最低 spot 价格）使用空闲的 EC2 算力。虽然这些实例可能被 AWS 中断并收回（例如 spot 价格超过出价时），但它们的折扣最高可达 90%。关于当前 spot 价格，我们推荐 Vantage 的[这个资源](https://instances.vantage.sh)。

> **Note**
> 与按需定价不同，这些 spot 价格在不同实例类型之间并不是那么线性。例如在撰写本文时，一台 4 vCPU 的 [c7g.xlarge](https://instances.vantage.sh/aws/ec2/c7g.xlarge) 价格是每小时 $0.0693（比按需便宜 50% 以上），不到八核 [c7g.2xlarge](https://instances.vantage.sh/aws/ec2/c7g.2xlarge) 的 $0.1157 的一半。最终决定价格的是 EC2 空闲容量供需的长期趋势。

下一个挑战是尽量缩短实例处于活跃状态的时间。我们需要：

1. 认领实例并等待其可用——通常约 30 秒
2. 安装 ClickHouse 并配置成集群
3. 运行查询
4. 立即停止实例。

以上是对实际所需工作的一种简化，没有考虑还要配置配套的 AWS 资源，包括 VPC、子网、Internet Gateway，以及一个能让实例彼此通信的合适安全组。

为了完成 AWS 编排工作并配置 ClickHouse 集群，我们选择了 [Pulumi](https://www.pulumi.com)，主要原因是它允许用 Python 写基础设施供给代码、可读性很好，而且所有工作都能在一个工具里完成。我们还扩展了一个 [Dynamic ResourceProvider](https://www.pulumi.com/docs/concepts/resources/dynamic-providers/) 来支持在集群就绪后对其发起查询。这样我们就能在单个脚本里完成上述全部工作，[脚本在这里](https://github.com/ClickHouse/1trc/tree/main/aws-starter)。

要复现这些测试，用户只需克隆上面的仓库，修改下面所示的 Pulumi stack 配置文件，指定区域、可用区、实例数量及各自类型，然后运行 `./run.sh`。

```yaml
config:
 aws:region: us-east-1
 1trc:aws_zone: us-east-1d
 1trc:instance_type: "c7g.4xlarge"
 1trc:number_instances: 16
 # this must exist as a key-pair in AWS
 1trc:key_name: "<key-pair-name>"
 # change as needed
 1trc:cluster_password: "clickhouse_admin"
 # AMD ami (us-east-1)
 1trc:ami: "ami-05d47d29a4c2d19e1"
 # Intel AMI (us-east-1)
 # 1trc:ami: "ami-0c7217cdde317cfec"
 # query to run on the cluster
 1trc:query: "SELECT 1"
```

这个脚本会调用 `Pulumi up`。这会完成实例的供给与配置，并在最后一步执行所定义的查询。查询完成后，脚本发出 `Pulumi down` 拆除基础设施，并报告最终耗时。

我们必须强调，这个脚本绝不能替代生产级 ClickHouse 集群的正确供给代码。考虑到实例的短命特性（不到 5 分钟），我们接受了一些妥协，而这些妥协在生产集群里会严重受限。具体来说：

* 我们不供给任何存储，因为我们是就地查询 S3 上的数据。
* 虽然访问被限制在运行 Pulumi 代码的那台机器的 IP，但集群通过 HTTP 的 8213 端口暴露以便执行所需查询。在集群存活的那段时间里，这属于极小的风险，但缺少 SSL 在生产环境中是不被推荐的。我们用于实例间通信的网络设置也过于宽松。
* 集群配置极其有限，完全没有考虑修改、扩容或升级集群的需要。我们的 ClickHouse 配置也是最小化的、不可定制的。
* 没有做任何测试，也没有考虑可扩展性。
* 我们没有处理 spot 实例在 AWS 上始终可能发生的[中断](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/spot-best-practices.html#prep-instances-for-interruptions)。我们还假设实例类型是同质的（这违反 [AWS 最佳实践](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/spot-best-practices.html#be-instance-type-flexible)），因为这让推理和测试都更简单。

尽管有限，上面的脚本确实让我们能便宜地拉起 ClickHouse 集群、跑一条查询、然后立刻销毁基础设施。这种临时集群部署可以用来执行笔记本在算力上够不到的查询。例如，运行 32 台 [`c7g.4xlarge`](https://instances.vantage.sh/aws/ec2/c7g.4xlarge)（16 核、32 GiB 内存）5 分钟，大约付 `0.2441 * (5/60) * 32 = $0.65`——这些资源足以让 ClickHouse 查询 S3 上很多数据了！

## 选择 AWS 实例类型

在做任何测试与查询调优之前，我们想先确定一种实例类型，主要是为了避免一整套耗时很长的穷举测试。我们基于简单推理来做这件事，目标是在不耗费巨量资源去寻找完美硬件规格的前提下，拿到一个有竞争力的结果。

由于这是一条简单的聚合查询，站点基数相对较低（数千），我们推测它要么是 CPU 受限、要么是网络受限。ARM 处理器除了在 AWS 上每核成本比 Intel/AMD 同类更低之外，在我们的[公开基准](https://benchmark.clickhouse.com/hardware/)中也表现良好。

![c7 系列实例的价格对比](https://clickhouse.com/uploads/c7s_vantage_208f8516f3.png)

这里的 c7g 是我们性价比最高的选择，尤其因为我们不需要 c7gd 提供的额外存储。c7gn 虽然用的是同样的 ARM 处理器，但确实提供额外网络带宽——在非常大的实例规格上，这可能是避免网络成为瓶颈所必需的。不过这份额外带宽是有代价的：spot 价格是 1.5 倍！

因此我们对实例类型的决定缩小到 c7g 或 c7gn。只要我们横向扩展、不去用那些网络很可能成为瓶颈的更大实例，c7g 在经济上最合理。

> **Note**
> 我们也考虑过稍便宜一些的 [c6g 实例](https://instances.vantage.sh/aws/ec2/c6g.4xlarge)。在我们的经验里它们更难拿到，网络接口也更慢，但在穷举评估流程中或许值得考虑。

作为有经验的 ClickHouse 用户，我们相当确信可以纵向扩展性能。因此具体选哪个 c7g 实例，就取决于每 vCPU 价格和可得性。对 c7g 的快速分析显示，更大的实例类型在 spot 市场上通常更具价格效率。

![c7g 各规格的 spot 价格](https://clickhouse.com/uploads/c7g_instances_f5a5433395.png)

| 实例类型 | 平均每小时价格（$） | vCPU | 每 vCPU 成本 |
|---------|-----------------|------|------------|
| c7g.xlarge | 0.0696 | 4 | 0.0174 |
| c7g.2xlarge | 0.116 | 8 | 0.0145 |
| c7g.4xlarge | 0.2436 | 16 | 0.015225 |
| c7g.8xlarge | 0.522 | 32 | 0.0163125 |
| c7g.12xlarge | 0.7134 | 48 | 0.0148625 |
| c7g.16xlarge | 0.928 | 64 | 0.0145 |

> **Note**
> 这些价格是平均值。价格会随可用区浮动。在最终测试里，我们使用当前最便宜的可用区。这可以从 [AWS 控制台](https://us-east-1.console.aws.amazon.com/ec2/home?region=us-east-1#SpotInstances:)确认。

虽然 [c7g.16xlarge](https://instances.vantage.sh/aws/ec2/c7g.16xlarge) 是性价比最高的选择，但在测试期间我们很难拿到足够数量的这类实例——尽管它们看起来[可得性相近](https://aws.amazon.com/ec2/spot/instance-advisor/)。我们发现 [c7g.12xlarge](https://instances.vantage.sh/aws/ec2/c7g.12xlarge) 更容易供给，而且价格差异极小。

## 优化查询设置

选定 c7g.12xlarge 之后，我们希望确保查询设置最优，以尽量缩短运行时间。在性能测试中，我们用单台实例、以 `measurements-1*.parquet` 模式查询数据的一个子集。如下所示，这大约覆盖 1110 亿行，初始响应时间为 454 秒。

```sql
SELECT station, min(measure), max(measure), round(avg(measure), 2)
FROM s3('https://coiled-datasets-rp.s3.us-east-1.amazonaws.com/1trc/measurements-1*.parquet', 'AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY', headers('x-amz-request-payer' = 'requester'))
GROUP BY station
ORDER BY station ASC
FORMAT `Null`

0 rows in set. Elapsed: 454.770 sec. Processed 111.11 billion rows, 279.18 GB (244.32 million rows/s., 613.88 MB/s.)
Peak memory usage: 476.72 MiB.
```

> **Note**
> 上面用了 `FORMAT Null`，这样结果不会被打印出来，我们可以方便地识别真实查询时间。由于响应很小，我们认为这部分开销相对于完整查询处理可以忽略。

你可以立刻看出，约 615 MB/s 的速率说明我们**不是**网络受限（该实例支持 22.5 Gbps）。我们用 [ClickHouse dashboard](http://localhost:8123/dashboard) 评估了集群的资源利用率。有三个可视化立刻凸显出来：查询使用的 CPU 核数、从 S3 的读取性能，以及 S3 读取等待时间。

![单节点查询的资源利用率](https://clickhouse.com/uploads/single_node_1trillion_6f85c1b0da.png)

这条查询使用的 CPU 核数约为 14–15 个（与 ClickHouse 客户端在执行期间报告的数值一致），远少于可用的 48 个。在做任何线程调优之前，我们花了一些时间分析为什么会这样。S3 读取等待时间说明我们发出了太多读请求（这一点用查询 trace 得到了确认）。快速浏览我们的[文档](https://clickhouse.com/docs/en/integrations/s3#using-threads)可以看到：

> 「对于 s3 函数和表，并行下载由 `max_download_threads` 和 `max_download_buffer_size` 的取值决定。只有当文件大小大于所有线程的缓冲区总和大小时，文件才会被并行下载。该功能仅在 22.3.1 以上版本可用。」

parquet 文件约 25 MB，而 `max_download_buffer_size` 默认为 10 MiB。考虑到这条查询的简单性（只是读取并做一个简单的聚合），我们知道可以安全地把这个缓冲区提到 50 MB（`max_download_buffer_size=52428800`），目标是确保每个文件由单个线程下载完成。这会减少每个线程花在发起 S3 调用上的时间，从而降低 S3 等待时间。

把缓冲区提高到 50 MiB：

![提高缓冲区后的资源利用率](https://clickhouse.com/uploads/single_node_1trillion_larger_buffer_bdeea413dc.png)

可以看到这把 S3 读取等待降低了约 20%，同时把读吞吐提高到 920 MB/sec 以上。等待时间变少，线程利用就更充分，CPU 利用率提升到约 23 个核。这一切的效果是把执行时间从 486 秒降到 303 秒。

```sql
0 rows in set. Elapsed: 303.462 sec. Processed 111.11 billion rows, 279.18 GB (366.14 million rows/s., 919.97 MB/s.)
Peak memory usage: 534.87 MiB.
```

在确认继续增大缓冲区没有收益（如预期）之后，并且考虑到 920 MB/s 的速率说明实例仍然明确不是网络受限，我们开始思考如何进一步提高 CPU 利用率。

默认情况下，这条查询的大多数阶段会在每个节点上用 48 个线程运行，这可以用 `EXPLAIN PIPELINE` 确认：

```sql
EXPLAIN PIPELINE
SELECT
	station,
	min(measure),
	max(measure),
	round(avg(measure), 2)
FROM s3('https://coiled-datasets-rp.s3.us-east-1.amazonaws.com/1trc/measurements-1*.parquet', 'AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY', headers('x-amz-request-payer' = 'requester'))
GROUP BY station
ORDER BY station ASC

┌─explain─────────────────────────────────────┐
│ (Expression)                            	  │
│ ExpressionTransform                     	  │
│   (Sorting)                             	  │
│   MergingSortedTransform 48 → 1         	  │
│ 	MergeSortingTransform × 48          	  │
│   	LimitsCheckingTransform × 48      	  │
│     	PartialSortingTransform × 48    	  │
│       	(Expression)                  	  │
│       	ExpressionTransform × 48      	  │
│         	(Aggregating)               	  │
│         	Resize 48 → 48              	  │
│           	AggregatingTransform × 48 	  │
│             	StrictResize 48 → 48    	  │
│               	(Expression)          	  │
│               	ExpressionTransform × 48  │
│                 	(ReadFromStorageS3Step)   │
│                 	S3 × 48 0 → 1       	  │
└─────────────────────────────────────────────┘

17 rows in set. Elapsed: 0.305 sec.
```

它默认取每个节点的 vCPU 数，对大多数查询来说是合理的默认值。在我们这个场景里，考虑到任务读取密集的特性，提高它是合理的。

> **Note**
> 理想情况下，我们希望能只提高这个测试里的下载线程数。目前这在 ClickHouse 里还不是一个可用设置，但[我们正在考虑](https://github.com/ClickHouse/ClickHouse/issues/60766)。

虽然我们没有做穷举测试，但一些简单测试显示了把 `max_threads` 提高到 128 的收益：

![max_threads 与延迟的关系](https://clickhouse.com/uploads/max_threads_vs_latency_aa068f259f.png)

_上图是 3 次执行的平均值。_

这也带来了可观的改善，把总运行时间降到 138 秒。

```sql
0 rows in set. Elapsed: 138.820 sec. Processed 111.11 billion rows, 279.18 GB (800.39 million rows/s., 2.01 GB/s.)
Peak memory usage: 1.36 GiB.
```

回到我们的高级 dashboard，可以看到这把读吞吐提高到约 2 GiB/s（仍然不是网络受限），48 个核里用到了 46 个。继续把 `max_threads` 提到 128 以上会导致 CPU 竞争和 CPU 等待时间，反而降低整体吞吐。

![单节点最优配置下的资源利用率](https://clickhouse.com/uploads/optimal_single_node_1trillion_b7550ab716.png)

到这一步，我们确信已经受限于 CPU，也不认为进一步调优能带来显著收益；最终查询时间是 138 秒，也就是大约 2 分钟查完 1110 亿行。

单台实例显然不足以让我们在近 10 倍规模的数据集上获得合理运行时间。但既然确信单台 c7g.12xlarge 不会网络受限，加上查询设置也已合理，我们就可以横向扩展、解决更大的 1 万亿行问题。

> **Note**
> 当我们在集群上运行查询时，这些相同设置可以传给每个节点，连同分配给它的数据子集，从而优化每个节点的性能。

## 使用集群

要在集群上查询并利用所有节点，我们需要稍微改动查询，使用 [s3Cluster](https://clickhouse.com/docs/en/sql-reference/table-functions/s3Cluster) 而不是 [s3 函数](https://clickhouse.com/docs/en/sql-reference/table-functions/s3)。这让我们能利用集群中的所有节点来处理查询。

与只在接收节点上执行的普通 s3 函数不同，这个函数 ① 先对桶做一次 listing。协调节点用这份列表 ② 把待处理的文件发送给集群中的每个节点，从而把工作并行化 ③。随后协调节点 ④ 汇集集群中各节点的中间结果，以 ⑤ 返回最终响应。下图展示了这一流程：

{{< figure src="/images/posts/clickhouse/blog-0201-clickhouse-1-trillion-row-challenge/01-flow.svg" caption="s3Cluster 的执行路径：协调节点先列桶，再把文件分派到各节点并行读取聚合，最后汇集中间结果返回——与只在本节点执行的 s3 函数相比，多了一次 listing 和一次结果汇总。" >}}

我们最终的查询：

```sql
SELECT station,
	min(measure),
	max(measure),
	round(avg(measure), 2)
FROM s3Cluster('default', 'https://coiled-datasets-rp.s3.us-east-1.amazonaws.com/1trc/measurements-*.parquet', 'AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY', headers('x-amz-request-payer' = 'requester'))
GROUP BY station
ORDER BY station ASC
FORMAT `Null`
SETTINGS max_download_buffer_size = 52428800, max_threads = 110
```

在上面的例子里，与我们所有 ClickHouse Cloud 集群一样，我们[把集群命名为 'default'](https://github.com/ClickHouse/1trc/blob/3ed9c01e0fbce6cf3e31438b5c39bab95c97593b/aws-starter/config.py#L90)。

> 💡 **译注**：这里 `max_threads = 110` 而不是 128，是个值得注意的细节。单机上 128 是在同一台机器里多开线程，争的是同一批核；而在 8 节点集群上，每个节点只负责一部分文件，协调节点还要额外承担 listing 与结果汇总的开销，所以每节点的线程数要留出余量。换句话说，**同一个参数在单机与集群上的最优点不同**，照搬单机调优结果往往会让协调节点成为新的瓶颈。

## 最终耗时与成本

虽然查询时间应该随实例数量线性下降、从而让成本保持恒定，但我们实际能供给多少实例也受到限制。AWS 通常推荐[混合实例类型](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/spot-best-practices.html#be-instance-type-flexible)配合 EC2 Auto Scaling 组，而不是我们这种[同质化的扩展方式](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/spot-best-practices.html#use-sf-asg-for-aggregate-capacity)。我们当前的脚本也只允许单一可用区（虽然这是显而易见的改进点，但它会让代码稍微复杂一些）。简单测试表明，我们可以可靠地拿到八台实例，总共 384 个 vCPU。因此最终配置是：

```yaml
config:
  aws:region: us-east-1
  1trc:aws_zone: us-east-1b
  1trc:instance_type: "c7g.12xlarge"
  1trc:number_instances: 8
  1trc:key_name: "dalem"
  1trc:cluster_password: "a_super_password"
  # AMD ami (us-east-1)
  1trc:ami: "ami-05d47d29a4c2d19e1"
  1trc:query: "SELECT station, min(measure), max(measure), round(avg(measure), 2) FROM s3Cluster('default','https://coiled-datasets-rp.s3.us-east-1.amazonaws.com/1trc/measurements-*.parquet', 'AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY', headers('x-amz-request-payer' = 'requester')) GROUP BY station ORDER BY station ASC SETTINGS max_download_buffer_size = 52428800, max_threads=128"
```

注意我们用 `us-east-1b` 作为可用区。在撰写本文时，这是最便宜的可用区，每实例每小时 `0.7162` 美元（比按需实例节省 58.84%）。

用我们的最优设置，可以运行 run 脚本：

```bash
./run.sh

(venv) dalemcdiarmid@PY aws-starter % ./run.sh
Updating (dev)

View in Browser (Ctrl+O): https://app.pulumi.com/clickhouse/aws-starter/dev/updates/88

 	Type                           	Name                         	Status          	Info
 +   ├─ aws:ec2:Instance            	1trc_node_4                  	created (17s)
 +   ├─ aws:ec2:Instance            	1trc_node_2                  	created (17s)
 +   ├─ aws:ec2:Instance            	1trc_node_7                  	created (18s)

…

 +   └─ pulumi-python:dynamic:Resource  1trc-clickhouse-query        	created (181s)

Diagnostics:
  pulumi:pulumi:Stack (aws-starter-dev):
	info: checking cluster is ready...
	info: cluster is ready!
	info: running query...
	info: query took 178.94s ← query time!

Resources:
	+ 80 created

Duration: 5m10s ← startup time + query time!

…

Destroying (dev)

View in Browser (Ctrl+O): https://app.pulumi.com/clickhouse/aws-starter/dev/updates/89

 	Type                   	Name                   	Status
 	pulumi:pulumi:Stack    	aws-starter-dev
 -   ├─ command:remote:Command  restart_node_3_clickhouse  deleting (26s)...
 -   ├─ command:remote:Command  restart_node_2_clickhouse  deleting (26s)...
 -   ├─ command:remote:Command  restart_node_4_clickhouse  deleting (26s)...
 -   ├─ command:remote:Command  restart_node_5_clickhouse  deleting (26s)...

…

Resources:
	- 80 deleted

Duration: 2m58s ← time to remove resources

The resources in the stack have been deleted, but the history and configuration associated with the stack are still maintained.
If you want to remove the stack completely, run `pulumi stack rm dev`.
Total time: 499 seconds
```

从输出可以看到，我们的查询在 180 秒内完成，也就是 3 分钟。但我们的集群花了约 2 分 10 秒完成供给并可用于查询，之后又花了 3 分钟销毁。因此总运行时间是 499 秒。

我们可以用它算出最终成本。

**单实例成本：$0.7162**

**实例数量：8**

**活跃时间：499s**

**成本：(499/3600) * 8 * 0.7162 = $0.79**

这只是一个成本估算。有几个因素可能让实际产生的成本不同——主要是所有实例并非在整个 499 秒里都处于活跃状态。通过订阅 [Spot Instance 数据流](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/spot-data-feeds.html)可以拿到精确成本。它会把 spot 实例相关的费用发送到 S3 桶供后续取用。检查我们这次测试运行的统计数据，可以看到每个实例的实际花费：

![各实例的实际 spot 花费](https://clickhouse.com/uploads/spot_costs_f94a5d7e0a.png)

把它们加起来，就是查询 1 万亿行的总价：

**(0.0708400000+0.0700529676+0.0704461296+0.0702499028+0.0702499028+0.0696590972+0.0706430648+0.0706430648) = $0.56**

## 最终想法

值得注意的是，虽然更多实例会缩短查询时间，但它们的供给时间也更长，可能带来更多成本。因此先纵向扩展再横向扩展是合理的，因为供给时间主导了总运行时间。不过，如果你要跑多条查询，这段时间就被摊掉了，因为它是只付一次的成本！

作为一个不宣称自己是 Pulumi 专家的人，我也怀疑供给（与销毁）代码还能改进，以缩短启动和关闭时间。我们一如既往地欢迎贡献！

在开发这套方案的过程中，我们并没有严格[遵循 AWS 关于 Spot 实例的最佳实践](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/spot-best-practices.html)。改进版代码可以使用异构实例类型，甚至[利用 EC2 Auto Scaling 组](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/spot-best-practices.html#use-sf-asg-for-aggregate-capacity)，让用户只需指定所需核数！预装 ClickHouse 的 AMI 可以进一步缩短启动时间，在多可用区之间灵活调度也很可能让扩展更容易。

细心的读者会注意到，我们供给 spot 实例时没有出价，只是接受了当小时的 spot 价格。如果你真想省下几美分，这里还有进一步压低价格的空间！

### 使用 MergeTree

最后，我们好奇这份数据在 MergeTree 表引擎里能查多快。虽然把数据加载进表也要花一些时间（在 300 核的 ClickHouse Cloud 集群上花了 [385 秒](https://pastila.nl/?01d96b16/59c03d804e73ebc7e79a053a1de41cfd#nldroARcfqhWVlw5Yya3Dw==)），但对结果表做一次全表扫描[只需 16.5 秒](https://pastila.nl/?0016d2c3/0573f785ef9cfd65c9385225eadad329#058Y2bMPjTswnEXqPUJ1mQ==)，而且比任何查询 parquet 文件的结果都快得多（同一集群[查询只要 48 秒](https://pastila.nl/?000222ca/bca7e332e9269dfda7ac9e9440ca9650#bfqXVm9bEBOrnmrjoY1hHA==)）！注意这样的集群可以通过 [ClickHouse Cloud API](https://clickhouse.com/docs/en/cloud/manage/api/api-overview)轻松部署、执行查询、然后立即终止。感谢 Alexey Milovidov 提供这些计时数据。

## 结论

在十亿行挑战的基础上，我们展示了 ClickHouse 如何让一个更大的 1 万亿数据集在 3 分钟内、以 $0.56 的成本被查询完成！！

我们欢迎任何能更快、更省地查询这份数据集的建议或替代方案。

---

## 总结

- **成本来自「短命」而不是「便宜」**：8 台 c7g.12xlarge spot 实例只活 499 秒，查询本身 178.94 秒，其余时间花在集群供给（约 2 分 10 秒）和销毁（约 3 分钟）上；按平均价格估算是 $0.79，按 Spot 数据流实际账单是 $0.56。
- **就地查询是这次的关键决策**：一旦选择加载进 MergeTree，加载时间（300 核集群上 385 秒）就会抵掉查询的收益，所以直接用 `s3Cluster` 读 Parquet。
- **两个参数带来 3.3 倍加速**：`max_download_buffer_size` 提到 50 MiB 匹配单文件大小（454s→303s），`max_threads` 提到 128（303s→138s）；再往上加会因 CPU 竞争而变慢。
- **先纵向再横向**：单机 1110 亿行已能在 138 秒内 CPU bound 完成，横向扩展的边际成本主要落在供给时间上；这个时间对多条查询可以摊掉，对单条查询不能。
- **脚本明确不是生产方案**：无存储供给、HTTP 8213 无 SSL、配置不可定制、无测试、未处理 spot 中断、假设实例类型同质——它只为「几分钟内跑完一条查询」这个场景优化。
- **两种路径的对照**：同一份数据装进 MergeTree 后全表扫描 16.5 秒 vs 直接查 Parquet 48 秒，差约 3 倍——这就是列存 + 稀疏索引相对「每次重新解码 Parquet」的价值，前提是你愿意付一次加载成本。一句话概括：这个挑战真正测的不是 SQL 引擎的峰值速度，而是「临时集群 + 对象存储就地查询」这套组合的端到端经济学。

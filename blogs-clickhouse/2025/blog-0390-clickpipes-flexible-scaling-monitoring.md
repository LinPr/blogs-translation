# 新功能：流式 ClickPipes 支持灵活扩缩容与增强监控

> 原文标题：New: Flexible scaling and enhanced monitoring for streaming ClickPipes
> 原文链接：https://clickhouse.com/blog/clickpipes-flexible-scaling-monitoring
> 发布日期：2025-07-30
> 原文作者：The ClickPipes Team

---

## 核心要点

- 流式 ClickPipes 现在可以同时控制**横向与纵向扩容**：副本数（1 个起）和副本规格（Extra Small 到 Extra Large）都能在 UI、OpenAPI 和 Terraform 里直接指定，不再只有固定的 Medium 一档。
- 副本规格共 5 档：Extra Small（0.125 vCPU / 512 MiB）、Small（0.25 / 1 GiB）、Medium（0.5 / 2 GiB）、Large（1 / 4 GiB）、Extra Large（2 / 8 GiB），默认档位从 Medium 下调为 **Extra Small**。
- 官方基准：Large 副本（1 vCPU / 4 GB）消费 1.6 KB 消息时，JSON 格式吞吐 **63 MB/s**，AVRO 格式 **99 MB/s**。
- 定价从「每副本 $0.05/小时」的固定费率改为**按规格 × 副本数计价**，最低 **$0.0125/小时**（Extra Small），另加 **$0.04/GB** 的数据摄取费用。
- ClickPipe 详情页新增每副本 CPU / 内存使用率曲线，并叠加副本上限线，可以直观看出 scale up / scale out 事件发生的时间点。
- 该功能只适用于**流式 ClickPipes**（Kafka、Kinesis 等）；数据库和对象存储类 ClickPipes 架构不同，计算资源由平台自动分配，不开放手动调档。

## 导读

数据摄取负载的形态差异极大：有的主题每秒几十条小消息，有的每秒几百 MB 的大 payload，用同一档计算资源去跑，要么浪费钱，要么成为瓶颈。ClickPipes 这次把「一个副本、一个规格」的决定权交给用户，并顺手补上了每副本的资源监控曲线——因为只有能看到 CPU 和内存的真实水位，调档才不是盲猜。这篇文章交代了副本在系统里扮演什么角色、纵向和横向两条扩容路径各自适合什么场景、官方基准数字是多少，以及最容易被忽略的一点：扩容方式的改变同时改了定价模型。读完你能算出自己那条管道换档之后每小时花多少钱。

---

## 引言

数据摄取负载的形态、规模各不相同，可预测性也高低不一。我们在构建 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 时的目标是：让客户能基于数据基础设施里最常见的几块积木——对象存储、消息代理和数据库——处理任意吞吐量、任意数据规模和任意拓扑。今天，已有数百家客户把 ClickPipes 当作高性价比的方案，用来在 ClickHouse Cloud 上大规模管理实时数据摄取，其中就包括 [Property Finder](https://clickhouse.com/blog/how-property-finder-migrated-to-clickhouse)、[Flock Safety](https://clickhouse.com/blog/why-flock-safety-turned-to-clickhouse) 和 [Seemplicity](https://clickhouse.com/blog/seemplicity-scaled-real-time-security-analytics-with-postgres-cdc-and-clickhouse)。

随着产品演进，我们收到最多的需求之一，是希望在配置流式 ClickPipes 时拥有更大的灵活度，以匹配这些差异巨大的摄取负载。为此我们推出**新的扩缩容选项**：流式 ClickPipes 现在可以同时控制**横向与纵向扩容**。你可以直接选择副本数量和副本规格，同时还获得了增强的监控能力，帮你跟踪资源随时间的占用情况。

### 流式 ClickPipes 的规格是如何确定的？

> **Note**：数据库和对象存储类 ClickPipes 的架构不同，不需要直接控制计算资源分配。这项新功能仅适用于流式 ClickPipes，目的是让客户对单个 ClickPipe 的性价比拥有更多控制权。

ClickPipes 的工作方式是在 ClickHouse Cloud 内部署一个或多个副本，每个副本扮演 Kafka 或 Kinesis 数据流的消费者。默认情况下，ClickPipes 从一个 **Extra Small** 副本（0.125 vCPU、512 MiB RAM）起步来处理数据流。这些副本并行拉取数据、按需处理与转换、提交流 offset，并把结果直接写入你的 ClickHouse 服务。这套架构带来了高吞吐、可扩展且具备容错能力的摄取，并能在副本之间高效分摊负载。

![流式 ClickPipes 的副本拓扑](https://clickhouse.com/uploads/unnamed_357981c8a1.png)

### 什么是副本？

在 ClickPipes 的语境里，副本就是数据处理管道的实例，它们并行工作以处理流入的数据流。每个副本都是 Kafka 或 Kinesis 流的消费者，让系统能够随数据量增长高效扩展并维持性能。副本既可以纵向扩容也可以横向扩容，以匹配具体负载的需求。

## 灵活的扩缩容选项

我们引入了两个新的扩缩容选项，让你能更精细地控制流式 ClickPipes 的拓扑：副本数量（*横向扩容*）和副本规格（*纵向扩容*）。这两项可以在创建新 ClickPipe 或编辑已有 ClickPipe 时通过 UI 选择（如下图所示）。扩缩容同样支持通过 [OpenAPI](https://clickhouse.com/docs/cloud/manage/api/swagger#tag/ClickPipes/paths/~1v1~1organizations~1%7BorganizationId%7D~1services~1%7BserviceId%7D~1clickpipes~1%7BclickPipeId%7D~1scaling/patch) 和 [Terraform](https://github.com/ClickHouse/terraform-provider-clickhouse/blob/619ba02fc70e5d672e221f424a9aeedc43fa2d0a/examples/clickpipe/multiple_pipes_example/main.tf) 配置。

![在控制台中调整副本数与副本规格](https://clickhouse.com/uploads/unnamed_8240b37fa9.gif)

### 纵向扩容

纵向扩容也就是*向上扩容（scale up）*，指的是增加分配给 ClickPipe 内单个副本的资源（CPU 和内存）。这适合每个副本都需要更强处理能力的负载，例如 payload 很大或 schema 很复杂的 Kafka / Kinesis 流。纵向扩容支持以下配置：

| 副本规格 | CPU | 内存 |
|------------------------|--------------|--------|
| Extra Small（默认） | 0.125 核 | 512 Mb |
| Small | 0.25 核 | 1 Gb |
| Medium | 0.5 核 | 2 Gb |
| Large | 1 核 | 4 Gb |
| Extra Large | 2 核 | 8 Gb |

### 规格选型的基准数据

下面是一个 Large 规格 ClickPipe 副本（1 vCPU / 4 GB）从 Kafka 流摄取数据的示例性能基准。选择副本规格时可以把这些数字当作参照点。更多细节和规格建议请参阅文档。

| 副本规格 | 消息大小 | 数据格式 | 吞吐 |
|-------------|--------------|-------------|------------|
| Large | 1.6 kb | JSON | 63 mb/s |
| Large | 1.6 kb | AVRO | 99 mb/s |

### 横向扩容

横向扩容也就是*向外扩容（scale out）*，指的是给 ClickPipe 增加更多副本。这种做法在把负载分摊到多个副本上时非常有效，能让系统并发处理更大的数据量。Kafka 通过多个 partition、Kinesis 通过多个 shard 天然支持横向扩展，ClickPipes 相应地按比例横向扩容即可跟上。

{{< figure src="/images/posts/clickhouse/blog-0390-clickpipes-flexible-scaling-monitoring/01-scaling.svg" caption="两条扩容路径：纵向扩容提升单副本的 vCPU / 内存，横向扩容增加副本数，让更多 partition 并行消费。" >}}

> 💡 **译注**：纵向和横向不是二选一，而是先看瓶颈在哪。单条消息很大、schema 很复杂、需要更多内存做转换时，加副本没用——每个副本都会被同样的单条消息拖住，只能升规格；反之，如果单条消息很轻但 partition 很多，升规格只是让一个副本空转，增加副本数才能把 partition 真正并行消费掉。另外副本数超过 partition 数并不会更快，多出来的副本会因为没有可分配的 partition 而闲置。

## 增强的资源监控

每个 ClickPipe 的详情页现在会给出每个副本的 CPU 和内存使用率，展示各副本的平均资源占用。此外，图表还会画出副本的 CPU 和内存上限——包括 *scale up* 与 *scale out* 事件——方便持续跟踪利用率的变化。这能帮你更好地理解负载形态，并有把握地规划改档操作。

![每副本资源使用率与上限曲线](https://clickhouse.com/uploads/unnamed_1_301ef80db2.png)

## 灵活扩缩容如何影响定价？

过去，流式 ClickPipes 按每副本每小时 $0.05 的固定费率计价（默认规格为 Medium）。在引入可配置副本规格后，我们把默认副本规格改为 Extra Small，并更新了流式 ClickPipes 的定价模型：价格现在取决于你所选的副本规格和副本数量，起价 **$0.0125**。完整定价细节请参阅 [ClickPipes 定价文档](https://clickhouse.com/docs/cloud/manage/billing/overview#clickpipes-pricing)。

| 副本规格 | 计算单元 | RAM | vCPU | 价格/小时（每副本） |
|---------------|----------------|---------|------|-------------------------|
| Extra Small | 0.0625 | 512 MiB | 0.125 | $0.0125 |
| Small | 0.125 | 1 GiB | 0.25 | $0.025 |
| Medium | 0.25 | 2 GiB | 0.5 | $0.05 |
| Large | 0.5 | 4 GiB | 1.0 | $0.10 |
| Extra Large | 1.0 | 8 GiB | 2.0 | $0.20 |

> **Note**：除计算费用外，ClickPipes 还会产生每 GB $0.04 的数据摄取费用。完整定价细节请参阅 [ClickPipes 定价文档](https://clickhouse.com/docs/cloud/manage/billing/overview#clickpipes-pricing)。

## 下一步

有了灵活扩缩容和增强的资源监控，你现在可以完全掌控流式 ClickPipes 的性价比，也能为数据摄取负载的变化做更好的准备。前往[文档](https://clickhouse.com/docs/integrations/clickpipes)了解如何管理流式 ClickPipes 的部署生命周期。

---

## 总结

- **默认档位下调**：新建流式 ClickPipe 从 Extra Small（0.125 vCPU / 512 MiB，$0.0125/小时）起步，小流量管道不必再为 Medium 档的算力付费。
- **两条扩容路径各有适用面**：单条消息大、单副本 CPU / 内存吃紧就升规格；partition 多、并行度不够就加副本，且副本数不必超过 partition 数。
- **定价模型随之改变**：从固定 $0.05/小时改为「规格 × 副本数」，另外 $0.04/GB 的摄取费用始终存在，低流量场景的计算费不再是主要成本项。
- **监控是调档的前提**：详情页的每副本 CPU / 内存曲线叠加了上限线，scale up / scale out 的时间点可以对齐到利用率变化上，避免凭感觉改配置。
- **适用范围要看清**：只有流式 ClickPipes 能手动调规格；数据库 CDC 和对象存储类管道由平台自动分配计算资源，不要在这两类上寻找档位开关。

# Rokt 如何用 ClickHouse 实现实时报表

> 原文标题：How Rokt Achieved Real-time Reporting with ClickHouse
> 原文链接：https://clickhouse.com/blog/nyc-meetup-report-real-time-slicing-and-dicing-reporting-with-clickhouse
> 发布日期：2023-03-07

---

## 核心要点

- 2022 年 12 月 6 日的纽约 meetup 上，Rokt 负责报表与分析的工程经理 Vadim Semenov 讲了他们为什么把报表后端从 Elasticsearch 换到 ClickHouse。
- 换库的动因是「切片切块」能力不足：Elasticsearch 撑不住更多的 group-by 和过滤，客户不断提定制报表需求，把业务分析（BA）与报表团队从本职工作里拖走。
- 自建集群压测显示，在不依赖缓存的情况下 ClickHouse 的成本约为 Redshift 的 **1/3**；并发增长可预测，单条查询最长 **6 秒**，最高可跑到 **200 QPS**。
- 存储上，约 500 GB 的 Parquet gzip 事件数据导入 ClickHouse 后占用仍约 500 GB，而同量数据放在 Elasticsearch 里要 **6 倍**空间。
- 他们横向评估了 Apache Pinot、Druid、Citus Data、StarRocks、Snowflake 和 ClickHouse，最终选 ClickHouse，并计划迁往 ClickHouse Cloud 以摆脱副本、分片与扩缩容的运维负担。

## 导读

这是一篇用户案例式的 meetup 复盘：一家做电商营销技术的公司，如何被自己报表系统的灵活性上限逼到换数据库。文章按「旧架构哪里疼 → 怎么选型 → 压测数据 → 下一步」的顺序展开，最有价值的部分是它给出了具体的成本倍数、查询延迟和 QPS 数字，而不是只讲「更快更便宜」。读完你会理解 Elasticsearch 在需要大量 group-by、join 与按需切片的分析场景里为什么会卡住，也会看到评估一个分析型数据库时该拿哪些指标做横向对比。

---

## Rokt 的实时报表场景

> 演讲视频：[YouTube](https://www.youtube.com/watch?v=BEP07Edor-0)

2022 年 12 月 6 日，Rokt 负责报表与分析（Reporting and Analytics）的工程经理 Vadim Semenov 在纽约 meetup 上分享了他们团队使用 ClickHouse 的案例。Rokt 是一家全球营销技术公司，专注于开发电商营销工具，帮助企业做客户体验个性化、推动营收增长。

在这次分享里，Semenov 讲了 Rokt 收集的数据——曝光、点击、购买以及各种事件——以及他们如何用这些数据提供不同类型的报表，包括聚合数据集、[实时报表](https://clickhouse.com/resources/engineering/what-is-real-time-analytics)，以及平台效果衡量。Rokt 还会做异常检测，用来判断问题出在自己这边还是客户那边。

![Rokt 架构](https://clickhouse.com/uploads/Rokt_architecture_fa449f41a4.png)

## 报表系统遇到的挑战

Rokt 说明他们有多种类型的用户：内部业务分析师、客户服务或客户经理、通过自家网站或 API 访问数据的外部用户，以及使用他们数据集的其他系统。Rokt 报表系统的架构相当复杂：外部事件先经过 Kafka，再由各种 Spark streaming 和 structured streaming 应用推送到以 S3 为底座的数据湖；批处理作业产出的数据被加载进 Redshift 或 Elasticsearch。

但 Rokt 的这套架构遇到几个问题，其中之一是客户对数据的切片切块能力受限，导致定制报表请求越来越多。这给业务分析（BA）和报表团队带来压力——他们不得不去做定制报表，而不是做自己的本职工作。

为了解决这些问题，Rokt 需要一个提供更强 group-by 与过滤能力的新用户界面（UI）。Semenov 说：「我们当时基于 Elasticsearch 的方案撑不住这个需求。所以我们决定去看看市面上还有哪些数据库能撑住。」他补充说：「我们不喜欢 Elasticsearch 的另一点是它不好写入数据——你基本上只能走 push，没有从 S3 直接 load 的能力，也没有 join，所以标签必须事先存在某处。你一旦改某个标签，就得把所有数据重新灌一遍。」

Semenov 解释说，用 Elasticsearch 查数据还有几个问题。「查询很别扭，因为你要写 JSON。你得有个网关把 SQL 翻译成 JSON，或者干脆直接发 JSON 查询。而且整体上这会导致数据重复。」

> 💡 **译注**：这里说的「标签必须事先存在」指的是 Elasticsearch 的文档模型——字段映射（mapping）在索引建立时就固定了，索引里存的是每个文档自带的字段值，没有「维度表」的概念。所以像「客户所属行业」这种会变的维度，要么在写入时就把值烤进每个文档，改一次就要全量重灌；要么在查询时反查外部系统。ClickHouse 走的是另一条路：join 和字典（dictionary）在查询时完成，维度变化不必回溯改写历史数据，这也是后来 Rokt 特别提到「内置字典让 join 更容易」的原因。

## 寻找更好的数据库

因为 Elasticsearch 上遇到的困难，Rokt 去看了其他能提供更好支持的数据库。Semenov 说他们评估了多个备选方案，包括 Apache Pinot、Druid、Citus Data、StarRocks、Snowflake 和 ClickHouse。

「Pinot 和 Druid 更偏实时，但没有 join。我听说 Druid 现在能以某种有限能力支持 join，但显然你没法随意发各种 SQL 查询。Snowflake 更像数据仓库，而且很贵。」Semenov 说。「StarRocks 号称是 ClickHouse 的竞争对手，但它太新了，不敢上生产；Citus Data 又太 Postgres 向——微软收购了他们，显然不会去支持 AWS。所以我们决定更仔细地看 ClickHouse，我们真的很喜欢它。」

这促使他们拿 ClickHouse 和 Redshift 做基准测试。他们用实例自带的 SSD 和 EBS 各搭了一套集群，发现在不使用缓存的情况下，ClickHouse 的成本比 Redshift 低三倍。

「你可以看到 ClickHouse 轻松胜过 Redshift。」Semenov 说。ClickHouse 返回结果的性能是稳定的，偶发的毛刺可能与网络存储有关。他们还测试了 ClickHouse 在不同并发水平下的表现：增长可预测，单条查询最长六秒，并且发现最高能跑到每秒 200 条查询。

「我们还看了要加载的数据量。S3 上存着各种事件，大约是 500 GB 的 Parquet gzip；把它加载进 ClickHouse 之后，我们发现占用也差不多是 500（GB）。」Semenov 说。

他们把这与同样数据在 Elasticsearch 里所需的存储做了对比。「对 Elasticsearch 我们做了同样的计算，结果大约是六倍，所以我们在实际存储上能省一笔钱。」Semenov 说。

Semenov 还概述了他们当时的部署：ClickHouse 节点放在自己的自动扩缩容组里，配 ZooKeeper，以及分布在不同节点上的网络负载均衡器和目标组。

![Rokt 部署概览](https://clickhouse.com/uploads/Rokt_overview_f08a1d62c3.png)

## ClickHouse Cloud 的优势

Semenov 提到他们很快计划迁移到 ClickHouse Cloud，因为它在备份和数据分析上有若干优势。他说使用 ClickHouse Cloud 能解决很多与复制、分片和可扩展性相关的问题。他解释说，ClickHouse 特别擅长从 Kafka 摄取数据，并用 SQL 分析实时数据；此外 ClickHouse 内置字典（dictionary），让 join 更容易，也减少了对其他数据库和服务发起 API 查询的需求。

这次纽约 ClickHouse meetup 是一次很好的机会，可以了解一家领先电商公司在数据报表上的挑战与解法。借助 ClickHouse，Rokt 获得了稳定可预测的结果、降低了存储成本，也能更高效地分析实时数据。

## 更多信息

- 本演讲于 2022 年 12 月 6 日在纽约的 [ClickHouse 社区 Meetup](https://www.meetup.com/clickhouse-new-york-user-group/) 上进行
- 演示材料见 [GitHub](https://github.com/ClickHouse/clickhouse-presentations/blob/master/meetup67/Building%20the%20future%20of%20reporting%20at%20Rokt.pdf)

## 总结

- **换库的触发点是产品需求，不是性能瓶颈**：客户要「自己切片切块」，而 Elasticsearch 的 mapping 模型让新增维度必须重灌数据，于是定制报表请求全部回流到 BA 团队，变成人力问题。
- **评估维度值得抄**：Rokt 比的是 join 能力、写入方式（能否从 S3 load）、SQL 表达力、成本倍数、并发下的延迟可预测性，而不是单看峰值 QPS。
- **三个可直接引用的数字**：成本约为 Redshift 的 1/3（无缓存）、存储约为 Elasticsearch 的 1/6、最高 200 QPS 且单查询不超过 6 秒。
- **适用边界**：这类报表负载的特点是数据量中等（500 GB 级）、查询模式以多维度聚合为主、对延迟敏感但对强事务无要求——换成需要频繁按主键更新的点查场景，结论未必成立。
- **自建只是过渡**：ZooKeeper + 自动扩缩容组 + NLB 的组合能跑，但复制、分片、扩缩容的日常维护最终仍然推着他们走向托管服务。

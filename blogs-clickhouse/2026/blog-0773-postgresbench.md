# PostgresBench：一套可复现的 Postgres 服务基准测试

> 原文标题：PostgresBench: A Reproducible Benchmark for Postgres Services
> 原文链接：https://clickhouse.com/blog/postgresbench
> 发布日期：2026-07-10
> 原文作者：Lionel Palacin

---

## 核心要点

- ClickHouse 推出 [PostgresBench](https://postgresbench.clickhouse.com/)，把 ClickBench 的方法论搬到事务型 Postgres 负载上：公开全部查询、配置与结果，允许任何人复核或提交改进。
- 基准基于 `pgbench` 自带的 TPC-B 类负载，参数为 `-c 256 -j 16 -T 600 -M prepared`，每个配置跑 3 次，取平均 TPS、平均延迟、P95 与 P99。
- 两个 scale factor：6849（约 100 GB）与 34247（约 500 GB），用来观察「数据增长、工作集开始落到磁盘」时的存储压力表现。
- scale factor 6849 下，Postgres managed by ClickHouse 小规格 **6172 TPS**、大规格 **28668 TPS**；同规格对比中 Aurora 为 2685 / 12628，RDS 为 4882 / 8133，Neon 为 2847 / 8563，Crunchy Bridge 为 6338 / 14790。
- scale factor 34247 下只有大规格参与：ClickHouse **26328 TPS**、Aurora 10402、Crunchy Bridge 11113、Neon 7802、RDS 5092。
- 作者把差距归因于存储架构：NVMe 与计算物理同机带来微秒级访问和独占 IOPS，而 EBS 这类网络块存储把延迟塞进 I/O 路径，写密集负载下每次 `fsync` 都要远端确认。

## 导读

这篇文章介绍一套新的公开基准，回答的是「托管 Postgres 服务到底谁快、这个结论能不能被验证」。作者的做法不是自建压测，而是把 ClickBench 的规则直接套到 `pgbench` 上：固定负载、固定基础设施、公开配置、允许任何人提交结果或指出不公平之处。文中给出了五个服务在两种规格、两个数据规模下的完整数字，也交代了每一个可能影响公平性的选择——客户端机器、实例比例、是否开 HA、是否改 Postgres 默认配置、以及为什么没比价格。读完之后，你既能拿到一组可直接引用的对比数据，也能判断这些数字的适用边界在哪里。

多年来我们一直专注于构建快系统。ClickHouse 就是这种专注的一个例子。性能不是我们事后才加的特性，它从第一天起就是核心设计目标。

在构建[我们托管的 Postgres 服务](https://clickhouse.com/cloud/postgres)时，我们采用了类似的做法。结果是为客户提供了最快的托管 Postgres 服务之一。Postgres 处理事务型负载，ClickHouse 处理分析型负载。两者合在一起构成一套统一的数据栈，为 SaaS 与 AI 应用提供「[各取所长](https://clickhouse.com/blog/ai-redrawing-database-market#real-time_analytics)」的基础。

> 💡 **译注**：为什么「自建基准」这件事值得单独说明？托管数据库的对比数字通常来自厂商自己的压测，口径不可核验——实例规格、Postgres 参数、是否开 HA、客户端放在哪，任一项都能把结论翻转。作者的应对不是宣称更客观，而是把每一个可能影响公平性的变量都写出来、把脚本和原始结果开源，让结论变成可被证伪的命题。这也是后文专门用一节讲公平性的原因。

有了这些考虑，用评估 ClickHouse 的同一套方式来评估它就显得很自然：一个公开、可复现的基准。

这就是我们做 [PostgresBench](https://postgresbench.clickhouse.com/) 的原因——一套用来比较托管 Postgres 服务的基准。

![PostgresBench 首页](https://clickhouse.com/uploads/Clean_Shot_2026_04_02_at_12_04_50_54c3552a58.png)

## 从 ClickBench 到 PostgresBench

[ClickBench 是一套被广泛引用的 OLAP 基准](https://benchmark.clickhouse.com/)，它用透明且可复现的方法论对 40 多个数据库做基准测试。所有查询、数据集和结果都公开，任何人都能验证数字或提交改进。

PostgresBench 把同样的方法论应用到事务型 Postgres 负载上。规则很直接：

- 使用一个已被充分理解的标准负载
- 在所有被测服务之间保持基础设施一致
- 公开所有配置，使结果可以复现
- 允许任何人提交结果或指出问题

如果某个数字看起来不对，它可以被核查；如果某个配置不公平，它可以被修正。这就是重点。

## 基准设计

### 负载

PostgresBench 构建在 `pgbench` 之上，也就是[标准的 Postgres 基准工具](https://www.postgresql.org/docs/current/pgbench.html)。我们使用它开箱自带的 TPC-B 类负载，该负载模拟短小的并发事务，伴随频繁的写入和更新。对常见的交易型模式来说这是一个合理的代理：支付、订单处理、库存更新，以及诸如此类以小而频繁的写入给数据库施压的负载。

我们是有意选择 `pgbench` 的。`sysbench` 和 `Percona TPCC` 这类工具最初是为 MySQL 负载设计的。对 Postgres 基准来说，`pgbench` 更自然，而且它随 Postgres 一起发布，这让任何人都能复现结果，无需额外工具。

### 运行参数

每次基准运行使用以下参数：

```
pgbench -c 256 -j 16 -T 600 -M prepared -P 30 \
  -s $SCALE_FACTOR \
  -h $PGHOST -p $PGPORT -U $PGUSER -d $PGDATABASE
```

我们用 256 个客户端、16 个线程跑每一个基准，这反映了生产事务负载下较为真实的并发度。每次运行持续 10 分钟，足以越过预热阶段并捕获稳定的吞吐量。

我们测试了两个 scale factor：6849（约 100 GB）和 34247（约 500 GB）。它们对应真实 Postgres 部署中典型的数据集规模：一个是应用刚起步、快速增长、工作集还能合理装进缓存；另一个是已经达到一定规模、仍在增长、工作集开始溢到磁盘。这两个规模下结果的差距，能告诉你一些关于服务在数据增长、面临存储压力时如何应对的有用信息。

### 采集的指标

我们报告每种配置三次运行的平均 TPS、平均延迟、P95 延迟和 P99 延迟。我们公布最好一次和最差一次运行的排名，每次单独运行的细节都在仓库里可查。

---

## 立即上手我们的原生 Postgres 服务

想试用 ClickHouse 的原生 Postgres 服务，请通过此链接报名 Private Preview。

[注册](https://clickhouse.com/cloud/postgres?loc=blog-cta-1278-get-started-with-our-native-postgres-service-sign-up&utm_blogctaid=1278)

---

## 公平性

没有哪个基准是完全中立的。从实例类型到 Postgres 配置，每一个选择都可能偏向某一个系统。下面我们解释每个决策背后的考虑，并在基准仓库里随结果一起记录每个系统所用的确切设置。

### 客户端机器配置

我们在 us-east-2 区域开了一台 16 vCPU、64 GB 的实例来跑基准客户端，这个规格确保客户端永远不会成为瓶颈。所有服务都在同一区域测试，所以结果只反映数据库性能，而不含跨区域网络延迟。我们也没有把客户端和数据库放在同一个可用区，因为并非所有服务都提供这种能力。不过为了对那些提供的服务保持公平，这是我们未来可能考虑加入的选项。[欢迎贡献](https://github.com/ClickHouse/PostgresBench/issues)。

### 实例选择

对大多数服务，我们瞄准 1:4 的 CPU 内存比，并测试两种规格：4 vCPU / 16 GB 内存和 16 vCPU / 64 GB 内存。Aurora 没有提供这个比例的实例类型，所以我们按 1:8 的比例也测了两种规格：4 vCPU / 32 GB 内存和 16 vCPU / 128 GB 内存。

对所有支持的服务，我们都使用带 NVMe 缓存的 [Graviton 实例](https://en.wikipedia.org/wiki/AWS_Graviton)，包括 AWS RDS 和 Aurora。这给竞争者同样的硬件优势，尽管在这些情况下 NVMe 是用于缓存而非主存储。

### 单节点

虽然所有服务都提供高可用，但底层架构各不相同。有的用 standby 复制，有的用共享或分布式存储层。由于我们关注的是单节点的计算与存储性能，我们关闭 HA 来测试，以隔离这一维度。未来我们可能把 HA 配置作为单独的维度加入。

### 默认 Postgres 配置

我们不跨服务修改 PostgreSQL 的默认配置；每个系统都用开箱设置测试。这反映典型的用户行为——大多数人期望不调优就有性能。未来我们可能把 Postgres 配置作为额外维度纳入。

### 关于价格的一点说明

我们没有比较价格。测试时 ClickHouse 托管的 Postgres 尚未发布。我们预期在相似硬件配置下价格会有竞争力，等它可用之后，你可以从这里的成绩外推性价比。

## 第一批

### 覆盖的系统

PostgresBench 的首个版本覆盖五个服务，每个服务测试两种实例配置：较小的 4 vCPU / 16 GB 和较大的 16 vCPU / 64 GB，或等效规格。这让我们能观察每个服务随资源增加如何扩展，而不只是它在单一配置下的表现。

所有服务都在 us-east-2 测试、关闭 HA，Postgres 版本为 17 或 18，取决于各提供商支持什么。Aurora 是这一批中唯一在测试时仍停留在 Postgres 17 的服务。

| 系统 | 规格档 | 实例 | vCPU | 内存 | 实例存储 | 主存储 |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| Postgres managed by ClickHouse | Small | m8gd.xlarge | 4 | 16 GB | 237 GB - NVMe | NVMe |
| Postgres managed by ClickHouse | Large | m8gd.4xlarge | 16 | 64 GB | 950 GB - NVMe | NVMe |
| AWS Aurora PostgreSQL | Small | db.r6gd.xlarge | 4 | 32 GB | 237 GB - NVMe | Aurora storage |
| AWS Aurora PostgreSQL | Large | db.r6g.4xlarge | 16 | 128 GB | 950 GB - NVMe | Aurora storage |
| AWS RDS for PostgreSQL | Small | db.m8gd.xlarge | 4 | 16 GB | 237 GB - NVMe | 1000 GB - GP3 (16K IOPS) |
| AWS RDS for PostgreSQL | Large | db.m8gd.4xlarge | 16 | 64 GB | 950 GB - NVMe | 1000 GB - GP3 (16K IOPS) |
| Neon | Small | Serverless | 4 | 16 GB | 不适用 | 不适用 |
| Neon | Large | Serverless | 16 | 64 GB | 不适用 | 不适用 |
| Crunchy Bridge | Small | Standard-16 | 4 | 16 GB | 不适用 | 6,000 Baseline IOPS / 40,000 Maximum IOPS |
| Crunchy Bridge | Large | Standard-64 | 16 | 64 GB | 不适用 | 20,000 Baseline IOPS / 40,000 Maximum IOPS |

### 结果

同一个脚本在所有系统上运行同一个基准。每次运行都是隔离进行的，机器或数据库上没有其他并发进程。下面是结果的汇总表。所有结果都可以在 PostgresBench 上查看。

**Scale factor 6849（约 100 GB）**

| 服务 | 规格档 | TPS | 平均延迟（ms） | P95（ms） | P99（ms） |
| :---- | :---- | ----- | ----- | ----- | ----- |
| Postgres managed by Clickhouse | Small | 6172 | 41.466 | 64.027 | 80.89 |
| Postgres managed by Clickhouse | Large | 28668 | 8.908 | 10.231 | 11.683 |
| AWS Aurora | Small | 2685 | 95.297 | 165.546 | 298.391 |
| AWS Aurora | Large | 12628 | 20.242 | 30.972 | 39.044 |
| AWS RDS | Small | 4882 | 52.419 | 98.005 | 124.198 |
| AWS RDS | Large | 8133 | 31.435 | 72.509 | 97.688 |
| Neon | Small | 2847 | 89.907 | 106.145 | 116.473 |
| Neon | Large | 8563 | 29.832 | 41.423 | 49.213 |
| Crunchy Bridge | Small | 6338 | 40.376 | 66.109 | 85.837 |
| Crunchy Bridge | Large | 14790 | 17.269 | 28.322 | 34.61 |

**Scale factor 34247（约 500 GB）**

| 服务 | 规格档 | TPS | 平均延迟（ms） | P95（ms） | P99（ms） |
| :---- | :---- | ----- | ----- | ----- | ----- |
| Postgres managed by Clickhouse | Large | 26328 | 9.703 | 11.402 | 13.197 |
| AWS Aurora | Large | 10402 | 24.581 | 36.178 | 46.493 |
| AWS RDS | Large | 5092 | 50.239 | 88.656 | 117.905 |
| Neon | Large | 7802 | 32.804 | 47.539 | 56.302 |
| Crunchy Bridge | Large | 11113 | 22.996 | 36.402 | 41.683 |

## 为什么 Postgres managed by ClickHouse 在这套基准里领先

TPC-B 负载混合了读和写操作，由于持续的 DML（UPDATE）活动会产生 WAL 记录，它可能变得非常 I/O 密集。这种模式在快速增长的 OLTP 负载中很典型：持续的写活动驱动 WAL 生成，让磁盘性能成为 Postgres 性能的关键维度。

Postgres managed by ClickHouse 由与计算物理同置的 NVMe 存储支撑。这带来微秒级而非毫秒级的磁盘访问延迟，同时提供始终很高的 IOPS——既不与其他租户共享，也不受网络带宽限制。因此，它能比构建在共享存储（如 EBS 或对象存储）之上的架构显著更快，同时在[可用性](https://clickhouse.com/blog/enterprise-postgres-service-in-clickhouse-cloud?loc=postgresWeek5#cross-az-ha)和[持久性](https://clickhouse.com/blog/enterprise-postgres-service-in-clickhouse-cloud?loc=postgresWeek5#backups-pitr-and-forks)上不做妥协。

相比之下，EBS 支撑的卷这类替代方案会把网络延迟引入 I/O 路径。读操作或许能受益于内核 page cache，但每一次 `fsync`——包括事务提交——仍然必须由远端存储层确认。对像本次基准这样的写密集负载，这笔逐次提交的开销会快速累积，并直接影响性能。

> TL;DR：大多数时候不是 Postgres 慢，是你的存储慢。请期待即将发布的、关于这个话题的深入技术文章。

下图展示了磁盘受限负载从传统 Postgres 迁移到 NVMe 支撑的 Postgres 时 P99 延迟的下降。

![P99 延迟下降](https://clickhouse.com/uploads/postgres_launch_1_5e02d22e1a.png)

> 对那些主要受磁盘 IOPS 和延迟制约的 Postgres 负载来说，这个架构差异是决定性的。基准结果直接反映了这一点。

{{< figure src="/images/posts/clickhouse/blog-0773-postgresbench/01-compare.svg" caption="本地 NVMe 与网络块存储的提交路径对比：写密集负载下，每次 fsync 是本地确认还是远端确认，决定了延迟的量级。" >}}

## 为被验证而构建

完整的基准仓库是开源的。

为每次运行发布结构化 JSON，意味着结果可以用程序比较，而不只是靠肉眼。仓库里包含运行基准的脚本和全部原始结果。如果某个配置有误或给任何服务带来了不公平的优势，都可以在公开场合被审查和纠正。

仓库地址：[github.com/ClickHouse/PostgresBench](http://github.com/ClickHouse/PostgresBench)。

### 提交结果

要在你自己的实例上运行这个基准，只需执行下面这条命令。运行时间大约 30 到 40 分钟。

```
# Set connection parameters
export PGHOST="your-database-host"
export PGPORT=5432
export PGUSER="postgres"
export PGPASSWORD="your-password"
export PGDATABASE="postgres"

# Required: instance hardware details
export VCPUS=16
export RAM_GB=64

# Required: instance metadata
export SYSTEM_NAME="Postgres by ClickHouse"
export INSTANCE_TYPE="m8gd.4xlarge"
export INSTANCE_STORAGE="950 GB - NVMe"
export PRIMARY_STORAGE="NVMe"

# Optional: output
export OUT_JSON="results.json"   # Output file name (default: oltpbench_result.json)

# Run the benchmark
./run.sh
```

脚本会处理数据初始化、运行三次基准，并把结果写入一个 JSON 文件。

要加入你自己的系统：

1. 克隆基准仓库
2. 按文档中的基础设施设置，匹配被测实例规格
3. 用公布的参数运行 `run.sh`
4. 创建一个 Pull Request 提交你的结果
5. 我们会审查配置并发布结果

## PostgresBench 已上线

[PostgresBench](https://postgresbench.clickhouse.com/) 现在已上线，所有基准结果都公开可查看和比较。

有兴趣把你的系统加入榜单吗？欢迎贡献！克隆[仓库](https://github.com/ClickHouse/PostgresBench)，运行基准，提交你的结果，帮我们把它做成目前最完整的 Postgres 性能参考。

---

## 立即上手我们的原生 Postgres 服务

想试用 ClickHouse 的原生 Postgres 服务，请通过此链接报名 Private Preview。

[注册](https://clickhouse.com/cloud/postgres?loc=blog-cta-1279-get-started-with-our-native-postgres-service-sign-up&utm_blogctaid=1279)

---

## 总结

- **这套基准的可信度来自规则而非数字**：负载用 `pgbench` 自带 TPC-B，参数、实例规格、Postgres 配置、原始 JSON 全部公开，任何人可以提交 PR 复核。看这类榜单时，先看它公开了什么，再看它排第一的是什么。
- **两个 scale factor 是关键设计**：100 GB 与 500 GB 的差距不只是「更大」，而是工作集从「能装进缓存」跨到「开始溢到磁盘」。如果只测小规模，存储架构的差异会被 page cache 掩盖掉。
- **瓶颈归因要落到写路径**：TPC-B 的 UPDATE 持续产生 WAL，提交路径上的每一次 `fsync` 都不可绕过。这就是为什么「读能命中 page cache」不足以救 EBS 类架构——提交延迟无法被缓存。
- **横向对比要同规格看**：Aurora 用的是 1:8 内存比（4/32、16/128），其余多为 1:4，所以小规格那一行不是纯同配对比；作者已明说这一点，引用数字时应一并转述。
- **边界条件要记牢**：关闭 HA、不调 Postgres 参数、不比较价格、单一区域单节点。这些选择让结果可复现，但也意味着它回答的是「开箱单节点计算存储性能」，不是「生产高可用架构下的端到端表现」。
- **可复现性是有成本的**：单次运行 30–40 分钟、10 分钟压测 × 3 轮，门槛并不低。这也正是它要求「提交 PR 由维护者审查配置」的原因——降低自助提交带来的口径漂移。

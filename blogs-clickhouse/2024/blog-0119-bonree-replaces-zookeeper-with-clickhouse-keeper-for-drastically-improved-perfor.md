# Bonree 用 ClickHouse Keeper 替换 ZooKeeper：性能大幅提升、成本显著下降

> 原文标题：Bonree replaces ZooKeeper with ClickHouse Keeper for drastically improved performance and reduced costs
> 原文链接：https://clickhouse.com/blog/bonree-replaces-zookeeper-with-clickhouse-keeper-for-drastically-improved-performance-and-reduced-costs
> 发布日期：2024-07-18
> 原文作者：Huachen Li and Kangzhi Lv

---

## 核心要点

- Bonree 把 Bonree ONE 可观测平台全部数据迁到 ClickHouse 集群后，ZooKeeper 成为写入瓶颈：parts 数从不到 1.2 万涨到 2 万，插入从毫秒级退化到几十秒。
- 原架构按「每 5 个 shard 一套 ZooKeeper」堆叠，共 5 套集群、15 个节点；换 ClickHouse Keeper 后收敛为 **1 套 3 节点**，支撑 15 个以上 shard。
- 迁移后 CPU 用量 36 核 → 9 核（省 **75%**），内存 81.6 GB → 18 GB（省 **78%**），I/O 利用率 4% → <0.5%，写入延迟 P99 从 **15 秒降到 2 秒**。
- 迁移靠 Ansible 全流程自动化，集群停写窗口从手工的 2–3 小时压到 **30 分钟以内**；官方 `clickhouse-keeper-converter` 只支持一对一转换，他们改源码实现了多套 ZooKeeper 快照合并成一套 Keeper。
- 900 万条 ZooKeeper 路径的比对从约 **9 小时**压到几秒：转换时把路径打到 `pathLog` 文件，比对变成顺序读文件。
- 4 个调优参数：`max_requests_batch_size=10000`、`force_sync=false`、`compress_logs=true`、`compress_snapshots_with_zstd_format=true`。

## 导读

这是一篇来自 Bonree（博睿数据）一线 SRE 的迁移复盘，回答的是「ClickHouse 越长越大时，元数据存储先撑不住怎么办」。他们原来的做法是官方推荐的多 ZooKeeper 架构：每 5 个 shard 配一套 3 节点 ZooKeeper，表元数据再单独一套，结果扩到 15 个 shard 就要维护 15 个节点，而且 Java 的 Full GC 抖动会直接传导成副本之间 parts 同步延迟，积压过万。换成 C++ 写的 ClickHouse Keeper 之后不只是省资源，而是拓扑本身被压平了。文章的干货在迁移细节：怎么冻结后台任务保证两侧快照可比、怎么把多套快照合并、ZooKeeper ACL 加密的三种情况怎么处理、怎么做数据校验。读完可以按这套流程设计自己的一次迁移。

---

## 背景

[Bonree ONE](https://www.bonree.com/s/one) 是[博睿数据](https://www.bonree.com/)提供的一体化智能可观测平台。

在把 Bonree ONE 的全部可观测数据迁移到 ClickHouse 集群之后，随着数据量增长，对 ZooKeeper 的性能和稳定性要求也水涨船高。

ZooKeeper 是 ClickHouse 中用于协调和同步分布式操作的共享信息仓库与共识系统。我们在使用 ZooKeeper 的过程中遇到了一些痛点，如果不及时处理就会影响业务运行。

最终我们决定用 [ClickHouse Keeper](https://clickhouse.com/blog/clickhouse-keeper-a-zookeeper-alternative-written-in-cpp) 替换 ZooKeeper，以解决写入性能、维护成本和集群管理方面的问题。ClickHouse Keeper 是一个用 C++ 实现的、快速、更省资源、功能更丰富的 ZooKeeper 直接替代品。

为了让迁移平滑，我们必须为下面几件事找到办法：

* 自动化迁移
* 认证
* 数据迁移
* 数据校验

本文会详细讲这些做法。

## ZooKeeper 成了瓶颈

随着数据量和数据种类不断扩大，ClickHouse 集群给 ZooKeeper 带来的压力也在增加。举例来说，在告警数据存储与查询这类要求高实时性的场景里，ZooKeeper 暴露了以下问题：

1. **容量受限**：在我们的云上部署中，Keeper 配置为 4C8G（每节点 4 核 8 GB 内存）资源，单套 ZooKeeper 集群（3 节点）最多支撑 5 个 shard（每个 shard 节点 16 核 32 GB 内存，每个 shard 2 副本），每 shard 约 2 万个 part，合计约 10 万个 part。随着数据量和表数量增长，集群规模迅速膨胀。因此每当集群扩容 5 个 shard，我们就得再加一套 ZooKeeper 集群，维护成本非常高。

2. **性能瓶颈**：起初 ClickHouse 存 1TB 数据、总共不到 1.2 万个 part 时，数据能在毫秒级插入成功。但随着数据量增长、part 数达到 2 万，插入响应时间明显变慢，要几十秒才能插成功。这导致数据无法及时查询，影响用户体验。

3. **资源占用高**：ZooKeeper 消耗大量内存和 I/O 资源，成本随数据量增长而上升。

> 在同一套可观测数据环境下做的对比测试中，ZooKeeper 的内存消耗是 ClickHouse Keeper 的 4.5 倍，I/O 使用量是 8 倍。

4. **稳定性问题**：ZooKeeper 用 Java 开发，可能频繁发生 Full GC，导致服务中断和 ClickHouse 性能抖动。此外还出现过 `zxid overflow` 之类的问题。当 ClickHouse 在后台执行副本之间的 parts 同步时，必须先到 ZooKeeper 注册，ZooKeeper 性能差会导致后台线程增多，进而造成副本之间的数据同步延迟。在我们的云平台上，用 ZooKeeper 存元数据曾出现超过 1 万个 part 的延迟队列，严重影响业务查询的准确性。

> 💡 **译注**：为什么 ZooKeeper 的 Full GC 会变成 ClickHouse 的写入延迟？因为 ClickHouse 副本之间同步 part 列表、登记待合并的 part、写入分布式 DDL，全都要先到 ZooKeeper 里做一次写（`zxid` 递增的中心化写）。ZooKeeper 一停顿，这些后台线程就全堵在路上，攒批开始堆积；而 ClickHouse 的插入要等"数据已写入足够副本"才算成功，于是元数据层的几秒抖动被放大成写入路径上的几十秒。换成 C++ 实现的 Keeper 之所以有效，不只是"没有 JVM"，还因为它把元数据压缩存储、把 raft 日志和快照用 zstd 压缩，单节点能扛的路径数与写入吞吐都上了一个量级——这才让"多套集群合成一套"在容量上成立。

基于上述痛点和写密集型数据分析场景的特点，我们选择了作为 ZooKeeper 替代品表现更好的 ClickHouse Keeper。关键考虑如下：

1. **兼容性**：ClickHouse Keeper 兼容 ZooKeeper 客户端协议。任何标准 ZooKeeper 客户端都能与 ClickHouse Keeper 交互，支持使用 ClickHouse 客户端命令。这意味着连接 ClickHouse Keeper 不需要做任何服务端改动。

2. **历史数据迁移**：我们可以用 [clickHouse-keeper-converter](https://clickhouse.com/docs/en/guides/sre/keeper/clickhouse-keeper#migration-from-zookeeper) 工具把 ZooKeeper 的历史数据转换出来，再把转换后的快照文件导入 ClickHouse Keeper 集群。转换效率通过以五分钟为块处理数百万条路径来控制，从而缩短集群整体停写时间，把对在线产品的影响降到最低。

3. **服务稳定性**：ClickHouse-Keeper 用 C++ 编写，从根上解决了 ZooKeeper 引发的 Full GC 问题，并通过服务端参数调优提升服务性能，从而增强整体稳定性。

4. **资源与性能**：元数据压缩存储降低了资源占用，CPU、内存和磁盘 I/O 的使用也更高效。资源效率更高，ClickHouse Keeper 的性能自然更好。

## 方案演进

### 基于 ZooKeeper 的原始方案

随着可观测平台业务扩展，平台数据被划分为关键数据和一般数据两类。关键数据对性能和查询的优先要求需要物理资源隔离。大集群做逻辑资源隔离很麻烦，因为接入新类别的数据需要重新分配和调整资源。物理隔离不同资源更高效，运维只需关注某一特定领域的资源保障。

最初我们用多个 ClickHouse 集群、由 ZooKeeper 协调，来应对多种数据类别的复杂性和不同 SLA。但随着 ClickHouse 扩容，ZooKeeper 的压力也随之增加，导致延迟和任务堆积。为了解决这个问题，我们采用了 ClickHouse 官方的多 ZooKeeper 架构：每组 5 个 shard 的 parts 元数据存放在该组专属的 ZooKeeper 集群（每套 3 节点）；表元数据则集中存放在另一套对所有分组共享的 ZooKeeper 集群（3 节点）：

![Bonree-Migrating_to_Keeper.001.png](https://clickhouse.com/uploads/Bonree_Migrating_to_Keeper_001_f1bed4ea1a.png)

上图说明业务 A 和业务 B 需要物理隔离，ClickHouse 集群 1（15 个 shard，每 shard 2 副本）服务 A，ClickHouse 集群 2（5 个 shard，每 shard 2 副本）服务 B。查询按集群名映射到不同物理资源上的 ClickHouse 实例，从而实现资源隔离。ClickHouse 集群 1 中每组 5 个 shard 的 part 元数据由专属的 ZooKeeper 集群（`ZK1`、`ZK2`、`ZK3`）管理，`ZK4` 管理 ClickHouse 集群 2 的 5 个 shard 的 part 元数据。ClickHouse 集群 1 和集群 2 的全部表元数据则存放在共享的 ZooKeeper（`ZK5`）集群上，以保证稳定性。维护 5 套 ZooKeeper 集群（5 乘 3 节点 = 15 节点）非常繁琐，而且性能和稳定性会随时间退化。

{{< figure src="/images/posts/clickhouse/blog-0119-bonree-replaces-zookeeper-with-clickhouse-keeper-for-drastically-improved-perfor/01-compare.svg" caption="架构演进对比：ZooKeeper 时代按 shard 分组堆出 5 套元数据集群共 15 个节点，Keeper 时代因为单节点吞吐足够，拓扑被压平成一套 3 节点集群来覆盖 15 个以上 shard。" >}}

### 基于 ClickHouse Keeper 的新方案

测试验证表明，使用 ClickHouse Keeper 提升了数据插入速度、ClickHouse 集群稳定性和副本同步速度。由于 ClickHouse Keeper 性能出色，我们不再需要多套 ZooKeeper 节点组，只维护一套 ClickHouse Keeper 节点组就能支撑 15 个以上 shard，原方案因此大幅简化：

![Bonree-Migrating_to_Keeper.002.png](https://clickhouse.com/uploads/Bonree_Migrating_to_Keeper_002_e899c05316.png)

## 迁移过程

### 迁移前的准备

ClickHouse 会持续更新 ZooKeeper 里的数据。即使没有数据写入，后台任务（例如后台 part 合并）依然会改动 ZooKeeper 中的数据，这使得迁移前后很难保证数据一致。我们仔细研究了 ClickHouse 中会改动 ZooKeeper 数据的后台任务，并用命令（例如 `SYSTEM STOP MERGES`）把这些任务停下来。这样就能保证迁移前后 ZooKeeper 与 ClickHouse Keeper 的数据一致，便于数据比对和校验。自动化迁移流程确保整个变更在 30 分钟内完成，不会对业务造成严重影响。

### 自动化迁移

迁移过程要在多台机器上执行多条命令并评估结果，既有人为失误风险，也拉长了迁移时间。为了解决这个问题，我们基于 Ansible 开发了自动化迁移工具——Ansible 是一个 IT 自动化工具，用于配置管理、软件部署以及诸如无缝滚动更新之类的高级任务编排。迁移步骤如下：

1. 停止数据写入。
2. 停止 ClickHouse 的合并等后台任务。
3. 记录对比指标。
4. 重启每个 ZooKeeper 集群以获取最新快照文件。
5. 从 ZooKeeper 复制快照文件并转换为 ClickHouse Keeper 格式。
6. 把快照文件加载进 ClickHouse Keeper，并抽样比对 ZooKeeper 与 ClickHouse-Keeper 的节点内容。
7. 把 ClickHouse 的元数据存储从 ZooKeeper 切换到 ClickHouse Keeper。
8. 与第 3 步的指标对比。
9. 启动 ClickHouse 的合并等后台任务以及数据写入。

自动化迁移避免了操作失误，把迁移时间从手工的 2–3 小时大幅缩短到几分钟，最大限度减少了迁移期间对业务查询的影响。核心自动化流程包括：

```
// Stop ClickHouse schema creation and table operations
stopClickHouseManagers()
```

```
// Stop ClickHouse data write operations
stopClickHouseConsumers()
```

```
// Stop ClickHouse merge and other background tasks
ClickHouseStopMerges()
```

```
// Obtain the latest snapshot information from ZooKeeper clusters
getNewZookeeperSnap()
```

```
// Convert ZooKeeper snapshots to ClickHouse-Keeper snapshots
createAndExecConvertShell(housekeeperClusterName)
```

```
// Start ClickHouse clusters
startClickHouses()
```

```
// Compare data before and after the migration
checkClickHouseSelectData()
```

{{< figure src="/images/posts/clickhouse/blog-0119-bonree-replaces-zookeeper-with-clickhouse-keeper-for-drastically-improved-perfor/02-flow.svg" caption="迁移流水线的五个阶段：先停写并停掉合并等后台任务冻结元数据，再取 ZooKeeper 快照、转换为 Keeper 快照并合并多套，接着用 pathLog 采样比对，最后才改配置切流并恢复写入。" >}}

## 挑战

上面描述的迁移流程相当基础。但真实环境更复杂，涉及多个集群、多种 ZooKeeper 节点组，以及多套 ZooKeeper 到单套 ClickHouse-Keeper 的转换（社区版只支持一对一）、加密与认证、数据校验效率等挑战。

### 把多套 ZooKeeper 集群迁到单套 ClickHouse Keeper 集群

ClickHouse Keeper 在性能测试中明显优于 ZooKeeper，且所需资源少得多。因此必须把多套 ZooKeeper 集群缩减为一套，避免资源浪费。官方的 `clickHouse-keeper-converter` 工具只支持一对一的 ZooKeeper 到 ClickHouse Keeper 转换。我们的解决办法是：

1. 迁移前抽取部分 ZooKeeper 节点采样，把信息保存下来供迁移后比对，确保迁移前后数据一致。
2. 修改 `clickHouse-keeper-converter` 源码，使其支持把多套 ZooKeeper 节点组的快照合并成一套 ClickHouse Keeper 节点组。例如：

```
// Deserialize all snapshot files in a loop
for (const auto &item : existing_snapshots) {
  deserializeKeeperStorageFromSnapshot(storage item.second log);
}
```

```
// Modify numChildren property acquisition method to avoid using incremental IDs
storage.container.updateValue(parent_path [path = itr.key] (KeeperStorage::Node &value) {
  value.addChild(getBaseName(path));
  value.stat.numChildren = static_cast<int32_t>(value.getChildren().size());
});
```

```
// File output stream when creating the conversion snapshot file, for quick reading by the subsequent diff tool
int flags = (O_APPEND | O_CREAT | O_WRONLY);
std::unique_ptr<WriteBufferFromFile> out = std::make_unique<WriteBufferFromFile>("pathLog", DBMS_DEFAULT_BUFFER_SIZE, flags);
```

### 加密认证

Bonree 有很多私有化 B2B（企业对企业）客户，其中一部分历史上要求对 ZooKeeper 内容做加密认证，另一部分没有，情况各异。必须把各种场景都考虑到才能保证迁移平滑。ZooKeeper 可以执行 ACL（访问控制列表）加密。下面按不同策略说明如何处理已加密的 ZooKeeper 集群、部分加密的 ZooKeeper 集群和未加密的 ZooKeeper 集群：

* **全加密或全未加密：** 如果所有内容都加密且加密信息一致，也就是 ZooKeeper 集群中每个节点使用相同的 ACL 策略且策略内容相同，并且 ClickHouse Keeper 的 ACL 与 ZooKeeper 的 ACL 兼容，那么可以保留原加密信息直接转换，ClickHouse 配置文件不需要修改。如果完全没有加密，也就是 ClickHouse 使用 ZooKeeper 时没有配置 ACL 信息，这种场景同样可以直接转换，ClickHouse 配置文件也不需要修改。

* **部分加密或加密信息不一致：** 这种情况下需要先去掉原有加密信息，并修改 ClickHouse 配置文件以保证加密方式一致。去除 ZooKeeper 加密的步骤如下：

    1. 添加超级管理员账号。启动 ZooKeeper 集群时，在 JAVA 启动命令中加入：`Dzookeeper.DigestAuthenticationProvider.superDigest=zookeeper:{XXXXXX}`

    2. 重启 ZooKeeper 集群。

    3. 用 ZooKeeper 客户端进入集群：`zkCli.sh -server ${zookeeper_cluster_address, format as ip1:port,ip2:port}`

    4. 用超级管理员账号登录：`addauth digest zookeeper:#{XXXXXX}`

    5. 执行去掉节点认证的命令（目标路径下的节点越多，耗时越长）：`setAcl -R ${zookeeper_znode_path} world:anyone:cdrwa`

    6. 删掉第（1）步添加的超级管理员账号并重启 ZooKeeper 集群。

    7. 迁移完成后，再决定是否需要在 ClickHouse-Keeper 中重新开启加密。

## 校验过程

校验过程有三个必须解决的重要挑战，才能确保迁移成功：

1. **数据读取受限**：目前无法用一条命令取出 ZooKeeper 中存储的全部现有路径。
2. **集群合并**：我们把多套 ZooKeeper 集群合并成了一套 ClickHouse Keeper 集群。
3. **数据比对的准确性与速度**：在自动化迁移过程中，既要快又要准地完成数据比对。做不到就会让迁移时长指数级增加，放大误判风险并可能导致迁移失败。

为了快速取出并比对路径，我们采用了以下策略：

1. 在把 ZooKeeper 快照转换为 ClickHouse Keeper 快照时，把所有转换后的路径打印到 `pathLog` 目标文件。比对时对这个文件的内容采样，把 ZooKeeper 查询转换成了文件读取。原本读取 900 万条 ZooKeeper 路径要约 9 小时，优化后只需几秒（例如把 pathLog 加载进内存读取）。

2. 按迁移关系顺序比对 znode 路径。我们确保比对前合并之类的任务已经关闭，进一步保证不出现临时目录，从而保证比对的有效性。比对分两种场景：
    1. **差异化路径：** 这些路径只存在于 `/clickhouse/tables` 路径下，且只出现在一套 ZooKeeper 集群中。如果它们通过比对校验，则验证成功。反之，如果它们没有出现在多套 ZooKeeper 集群里，或出现在两套及以上集群里，则验证失败。这保证了差异化路径数据的正确性。
    2. **公共路径：** 这些路径的内容在所有 ZooKeeper 集群中都相同，通过比对校验。这保证了公共路径数据的正确性。

## 调优

我们为 ClickHouse Keeper 做了以下参数调优：

* **max_requests_batch_size：** 表示发送到 raft 之前批量打包的请求最大数量。集群越大，这个值越应该往上调，以便成批处理和提升性能。在我们的场景中，把它设为 10000。

* **force_sync：** 表示请求是否同步写入日志。优化设置为 false。

* **compress_logs：** 表示是否压缩日志。日志文件大小会影响启动速度和磁盘占用。优化设置为 true。

* **compress_snapshots_with_zstd_format：** 表示是否压缩快照。日志文件大小会影响启动速度和磁盘占用。优化设置为 true。

## 结果

用 ClickHouse Keeper 替换 ZooKeeper 之后，资源节省和写入延迟改善都很显著，解决了把元数据存在 ZooKeeper 里的性能瓶颈，同时降低了维护门槛。

此前，ZooKeeper 的 I/O 瓶颈会直接影响 ClickHouse 存储的整体写入延迟。在我们这个写入数万亿事件的云平台上，从 ZooKeeper 迁到 ClickHouse Keeper 后，CPU 和内存用量节省了 75% 以上。

切换到 ClickHouse Keeper 后，I/O 开销下降 8 倍，性能提升近 8 倍。

> 起初我们并没有预料到 ClickHouse 本身如此强大，而 ClickHouse-Keeper 的性能同样令人印象深刻！

|                        | 语言 | 资源 | CPU 用量 | 内存用量 | I/O 用量 | 写入耗时 | 失败率 |
|:----------------------:|:----:|------|----------|----------|----------|----------|--------|
|      **ZooKeeper**     | Java | 12 节点 | 36 核 | 81.6 GB | 4%    | P99=15s | 高 |
| **ClickHouse  Keeper** |  C++ | 3 节点  | 9 核  | 18 GB   | <0.5% | P99=2s  | 几乎为零 |
|         节省           |      | 75%  | 75%      | 78%      | 87%      | 86%      | >90% |

## 总结

- **元数据存储是 ClickHouse 集群规模化的隐形上限。** parts 数从 1.2 万涨到 2 万，插入就从毫秒级退化到几十秒；ClickHouse 的 parts 同步要先到 ZooKeeper 注册，元数据侧抖动会直接变成副本同步延迟。
- **按 shard 分组堆叠 ZooKeeper 是不可扩展的拓扑。** 每扩 5 个 shard 就加一套 3 节点集群，成本线性增长且维护复杂；Keeper 单节点吞吐足够后，拓扑可以从 15 节点压到 3 节点。
- **迁移的关键不是转换工具，而是"冻结"。** 先用 `SYSTEM STOP MERGES` 及停写停掉所有会改 ZooKeeper 的后台任务，两侧快照才可比；这一步做不对，后面的数据校验就没有意义。
- **多套合并、加密认证、校验效率是三个真正的坑。** 官方转换器只支持一对一，需自行改源码合并快照；ACL 加密要分全加密/全未加密/混合三种情况处理；900 万路径的比对必须转成文件读，否则就是 9 小时。
- **调优收益集中在两处：** 让 raft 请求尽量成批（`max_requests_batch_size` 调到 10000），以及用压缩降低日志与快照的磁盘和启动开销（`compress_logs`、`compress_snapshots_with_zstd_format`）。
- **一句话：** 把 ZooKeeper 换成 ClickHouse Keeper，省下的是 75% 的 CPU、78% 的内存和 86% 的写入耗时，更重要的是拿回了一个可预测的元数据层。

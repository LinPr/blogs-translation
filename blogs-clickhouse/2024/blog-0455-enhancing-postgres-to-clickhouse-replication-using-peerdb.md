# 用 PeerDB 强化 Postgres 到 ClickHouse 的复制

> 原文标题：Enhancing Postgres to ClickHouse replication using PeerDB
> 原文链接：https://clickhouse.com/blog/enhancing-postgres-to-clickhouse-replication-using-peerdb
> 发布日期：2024-08-14
> 原文作者：Sai Srirampur

---

## 核心要点

- ClickHouse 已完成对 **PeerDB** 的收购，并把 PeerDB 逐步集成进 **ClickPipes** 作为 Postgres 源连接器；在此之前，PeerDB 是 Postgres → ClickHouse 的推荐方案。
- **复制槽必须始终被消费**：新特性让 PeerDB 无论 ClickHouse 是否可用，都持续读取逻辑复制槽并把变更落进内部暂存（S3），避免 WAL 文件堆积到压垮 Postgres。
- 针对免费试用等小规格实例，PeerDB 下调了 `max_block_size`、`max_insert_block_size`、`max_threads`，并把 `memory_overcommit_ratio_denominator` 设为 **0** 关闭 overcommit tracker，`dial_timeout` 则调大——批量导入时的 OOM 与查询被杀问题因此大幅减少。
- **Lua 行级转换**从 Kafka 等队列场景扩展到 ClickHouse：可在复制过程中做 PII 脱敏、生成列等行级改写。
- PeerDB Cloud 的安全改进集中在 S3：用 **IAM role 换取临时凭证**替代长期 access key，并采用 **ABAC**（基于属性的访问控制）做多租户隔离；ClickHouse **24.3.1** 起支持 `AWS_SESSION_TOKEN`，正好配合短期凭证。
- PeerDB 目前已在多家客户处支撑从 Postgres 到 ClickHouse 的**数十亿行**实时复制。

## 导读

这篇文章讲的是一个看似朴素、实则决定成败的问题：从 Postgres 持续往 ClickHouse 灌数据时，怎么保证源库不会被复制机制自己拖死。答案是让复制槽永远有人消费——即使目标端挂了，变更也先落进 S3 暂存，等 ClickHouse 恢复后再异步应用。除此之外，文章还给出了面向小规格实例的一组调参、Lua 行级转换能力，以及在多云多租户下如何管好 S3 凭证。如果你正在做 Postgres CDC 到 ClickHouse，这里的几个参数和「先暂存后应用」的结构基本可以直接照搬。

---

![peerdb_postgres_cdc_blog.png](https://cms.clickhouse-dev.com:1337/uploads/peerdb_postgres_cdc_blog_918fcebb10.png)

在过去几个月里，提供一种快速而简单的方式把数据从 [Postgres](https://www.postgresql.org/) 复制到 ClickHouse，一直是我们的最高优先级之一。上个月我们[收购](https://clickhouse.com/blog/clickhouse-welcomes-peerdb-adding-the-fastest-postgres-cdc-to-the-fastest-olap-database)了 [PeerDB](https://www.peerdb.io/)——一家专注 Postgres CDC 的公司。我们正在积极把 PeerDB 集成进 [ClickPipes](https://clickhouse.com/cloud/clickpipes)，以增加 Postgres 作为源连接器。与此同时，[PeerDB](https://www.peerdb.io/) 是从 Postgres 向 ClickHouse 迁移数据的推荐方案。

过去几个月里，PeerDB 团队有机会与多家 ClickHouse 客户合作，帮助他们把数十亿行、TB 级的数据从 Postgres 复制到 ClickHouse。在这篇文章里，我们会深入介绍最近发布的一些重要特性，它们让复制体验变得非常稳固。这些特性聚焦于提升 Postgres 到 ClickHouse 复制的速度、稳定性和安全性。

## 高效地冲刷复制槽

PeerDB 使用 Postgres 的逻辑复制槽（Logical Replication Slot）实现变更数据捕获（CDC）。逻辑复制槽提供 Postgres 数据库中发生的 INSERT、UPDATE 和 DELETE 的流。建议[始终消费复制槽](https://blog.peerdb.io/overcoming-pitfalls-of-postgres-logical-decoding#heading-always-consume-the-replication-slot)。如果复制槽没有被持续消费，WAL 文件会不断堆积，存在让 Postgres 数据库崩溃的风险。

为确保逻辑复制槽始终被消费，我们实现了一个[特性](https://github.com/PeerDB-io/peerdb/pull/1780)：始终读取复制槽，并把变更冲刷到一个内部暂存（S3）。随后有一个异步进程从 S3 消费这些变更并应用到 ClickHouse。把变更冲刷到内部暂存这一步同时保证了：即使目标端（ClickHouse）宕机，复制槽依然在被消费。

{{< figure src="/images/posts/clickhouse/blog-0455-enhancing-postgres-to-clickhouse-replication-using-peerdb/01-flow.svg" caption="PeerDB 的复制路径：Postgres 逻辑复制槽始终被 PeerDB 消费，变更先落到 S3 内部暂存，再由异步进程批量写入 ClickHouse——写入端与读取端因此彻底解耦。" >}}

## 改进 ClickHouse 侧的内存处理

在把数据从 Postgres 复制到 ClickHouse 的过程中，客户偶尔会在 ClickHouse 上遇到内存相关问题。这在客户处于 ClickHouse 免费试用、所开通实例资源（RAM 与算力）较少时更为常见。PeerDB 通过 `INSERT` 查询和 `INSERT SELECT` 查询按批向 ClickHouse 写入行。我们观察到两类问题：

1. 某些查询失败，因为它们消耗的内存超过了 ClickHouse 服务器上所分配的额度。

2. 某些查询会被 [ClickHouse 的 overcommit tracker](https://clickhouse.com/docs/en/operations/settings/memory-overcommit) 杀掉。

我们尝试彻底理解 ClickHouse 提供的、会影响内存使用的各项[数据库设置](https://clickhouse.com/docs/en/operations/settings/settings)。基于此，我们[调整](https://github.com/PeerDB-io/peerdb/pull/1728)了以下设置：

1. [`max_block_size`](https://clickhouse.com/docs/en/operations/settings/settings#setting-max_block_size)：这对我们的 `INSERT SELECT` 查询很有用，该设置决定 `SELECT` 加载并插入多少个 block。我们把它调小，期望更多的 block 能削平查询执行时的内存峰值。

2. [`max_insert_block_size`](https://clickhouse.com/docs/en/operations/settings/settings#max_insert_block_size)：与 `max_block_size` 类似，只不过作用于我们的 `INSERT` 查询。出于与上面相同的原因，我们也调小了它。

3. [`max_threads`](https://clickhouse.com/docs/en/operations/settings/settings#max_threads)：该设置控制 ClickHouse 上处理查询所用的线程数。按文档说明，这个数越小，内存消耗越少。因此我们降低了这个参数。

4. [`memory_overcommit_ratio_denominator`](https://clickhouse.com/docs/en/operations/settings/memory-overcommit#user-overcommit-tracker)：这与前面提到的 overcommit tracker 有关。我们把它设为 0，从而对我们的查询关闭这个设置。

5. [`dial_timeout`](https://clickhouse.com/docs/en/integrations/go#connection-settings-1)：有时查询耗时超过 1 分钟，所以我们[把 `dial_timeout` 调大](https://github.com/PeerDB-io/peerdb/pull/1772)到一个更高的值。

这些改动大幅减少了小规格 ClickHouse 集群上的内存相关问题。我们正在与核心团队积极合作，进一步微调 ClickHouse 相关的设置。此外，我们正在开发一个[特性](https://github.com/PeerDB-io/peerdb/pull/1770)，通过把大数据集拆成可管理的部分来改进处理方式，从而实现更高效的处理与存储。

> 💡 **译注**：这几个参数的方向看似矛盾——一边把 block 调小以减少单次内存峰值，一边又把 `dial_timeout` 调大以容忍更长的查询。背后的判断是：小规格实例上真正的敌人是「瞬时内存峰值 + overcommit tracker 直接杀查询」，而不是「慢」。把 `memory_overcommit_ratio_denominator` 设为 0 尤其关键，它的作用是让这批查询不参与内存超卖判定，从而不会被 tracker 挑出来杀掉；代价是这些查询真的超限时操作系统层面的 OOM 风险要由自己承担，所以只适合 PeerDB 这种可重试的批量写入负载，别照搬到面向用户的交互查询上。

## 行级转换

几个月前，PeerDB 在把数据从 Postgres 复制到 Kafka 等队列时，发布了[基于 Lua 的行级转换](https://blog.peerdb.io/row-level-transformations-in-postgres-cdc-using-lua)。现在我们把该能力扩展到了 ClickHouse。借助这个特性，客户可以编写简单的 Lua 脚本执行行级转换，从而支持对 PII 数据脱敏、生成列等用例。下面是该特性的一个简短演示：在把数据从 Postgres 复制到 ClickHouse 的过程中对 PII 列做脱敏。

<iframe width="768" height="432" src="https://www.youtube.com/embed/_uzFdI1P4Bk?si=0qGoa9IH91JTh7h3" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

## PeerDB Cloud 的安全改进

在 PeerDB，保护从 Postgres 到 ClickHouse 的数据复制至关重要。为了增强安全性，我们围绕 AWS S3 实施了几项关键措施——我们用它做数据在推送到 ClickHouse 之前的内部暂存。

### 基于 IAM role 的临时凭证

一项重要增强是使用带严格访问控制的 AWS S3 bucket。我们不再使用传统的、由用户生成的长期 access key（这类凭证被泄露的风险更高），而是用 IAM role 生成临时凭证。这些凭证由 AWS 自动轮换，确保始终最新、且只在很短的时间窗口内有效，从而把未授权访问的风险降到最低。

此外，随着 ClickHouse **24.3.1** 版本引入 `AWS_SESSION_TOKEN` 参数，我们的安全实践得到进一步加强。这项更新允许使用短期凭证，与我们在安全复制上的做法一致。

### 基于属性的访问控制（ABAC）

在多租户环境中，管理对 S3 bucket 的访问会带来若干挑战，例如确保租户隔离、防止未授权访问、尽量减少角色的泛滥。为了解决这些问题，我们采用**基于属性的访问控制**（ABAC）。ABAC 让我们能够基于用户角色、资源标签和环境变量定义动态、细粒度的访问策略。这种方式不仅提供了更强的安全性，还通过免除创建大量角色的需要提升了可扩展性。借助 ABAC，我们确保只有被授权的组件才能访问敏感数据，从而维持一个安全且易于管理的系统。

## 结论

希望你喜欢这篇文章。PeerDB 投入了多个轮次来打磨从 Postgres 到 ClickHouse 的 CDC 体验，目前正在支持多家客户以实时方式把数十亿条记录从 Postgres 复制到 ClickHouse。如果你想试试 PeerDB 与 ClickHouse，请看下面的链接，或者直接联系我们！

1. [免费试用 PeerDB Cloud](https://auth.peerdb.cloud/signup)

2. [免费试用 ClickHouse Cloud](https://clickhouse.com/docs/en/cloud-quick-start)

3. [Postgres 到 ClickHouse 复制的文档](https://docs.peerdb.io/mirror/cdc-pg-clickhouse)

4. [直接与 PeerDB 团队交流](https://www.peerdb.io/sign-up)

---

## 总结

- **复制槽的可用性优先于目标端可用性**：先落 S3 暂存再异步应用，代价是多一次序列化与反序列化，换来的是 Postgres 永远不会因为目标库宕机而堆 WAL。这是整套设计里最值得照搬的一点。
- **小实例调参的核心是「削峰」而非「提速」**：`max_block_size`、`max_insert_block_size`、`max_threads` 一起调小，配合关闭 overcommit tracker，能显著减少 OOM 与被杀查询，但要接受吞吐下降。
- **`memory_overcommit_ratio_denominator = 0` 要谨慎用**：它只是让 ClickHouse 不再主动杀这些查询，真正的内存上限交给了操作系统。适合可重试的批量写入，不适合交互式查询。
- **Lua 行级转换是解决 PII 合规的实用手段**：在写入 ClickHouse 之前完成脱敏，避免敏感字段先落库再擦除——后者在列式存储里成本高且容易漏。
- **凭证用 IAM role 而不是 access key**：短期凭证 + 自动轮换是原则；ClickHouse 24.3.1 起支持 `AWS_SESSION_TOKEN` 才让这条路径在 ClickHouse 侧真正闭环。
- 如果你在 ClickPipes 上等 Postgres 源，那么现在就该按 PeerDB 的路径规划；若已经自建 CDC，重点检查复制槽是否被持续消费、以及小实例上的内存设置。

# 术语对照表

> 本系列笔记的**术语中英对照**，按出现频次排序。
>
> **约定**：专业术语一律**保留英文原文**，只在每章首次出现时写成 `English（中文）`；
> 其后只用英文。这样既保证可查，也避免同一句里反复出现括号。
>
> 中文一栏只采用技术社区已通行的译法；没有通行译法的（如 `fencing token`）保留英文原样，
> 中文仅作第一次出现时的提示。

## 全部术语（98 个）

| 英文 | 中文 | 出现次数 |
|------|------|--------:|
| `transaction` | 事务 | 485 |
| `sharding` | 分片 | 402 |
| `leader` | 主副本 | 251 |
| `replication` | 复制 | 226 |
| `consensus` | 共识 | 145 |
| `stream processing` | 流处理 | 99 |
| `follower` | 从副本 | 82 |
| `quorum` | 法定人数 | 72 |
| `serializable` | 可串行化 | 61 |
| `batch processing` | 批处理 | 59 |
| `materialized view` | 物化视图 | 56 |
| `derived data` | 派生数据 | 54 |
| `idempotent` | 幂等 | 48 |
| `snapshot isolation` | 快照隔离 | 42 |
| `atomic commit` | 原子提交 | 38 |
| `event sourcing` | 事件溯源 | 37 |
| `denormalization` | 反规范化 | 35 |
| `secondary index` | 二级索引 | 35 |
| `exactly-once` | 恰好一次 | 34 |
| `isolation level` | 隔离级别 | 32 |
| `total order` | 全序 | 29 |
| `fencing token` | 栅栏令牌 | 26 |
| `write skew` | 写偏斜 | 26 |
| `lost update` | 丢失更新 | 21 |
| `replication lag` | 复制延迟 | 21 |
| `memtable` | 内存表 | 20 |
| `metadata` | 元数据 | 20 |
| `partial failure` | 部分失败 | 19 |
| `normalization` | 规范化 | 18 |
| `replication log` | 复制日志 | 18 |
| `fault injection` | 故障注入 | 17 |
| `linearizability` | 线性一致性 | 17 |
| `logical clock` | 逻辑时钟 | 16 |
| `majority` | 多数派 | 16 |
| `system of record` | 系统记录 | 16 |
| `MVCC` | 多版本并发控制 | 15 |
| `backpressure` | 背压 | 15 |
| `compaction` | 归并 | 15 |
| `event time` | 事件时间 | 15 |
| `repeatable read` | 可重复读 | 15 |
| `processing time` | 处理时间 | 14 |
| `read committed` | 读已提交 | 14 |
| `dirty write` | 脏写 | 13 |
| `monotonic clock` | 单调钟 | 13 |
| `phantom read` | 幻读 | 13 |
| `state machine replication` | 状态机复制 | 11 |
| `dirty read` | 脏读 | 10 |
| `eventual consistency` | 最终一致性 | 10 |
| `microservices` | 微服务 | 10 |
| `predicate lock` | 谓词锁 | 10 |
| `bloom filter` | 布隆过滤器 | 9 |
| `single-leader replication` | 单主复制 | 9 |
| `stateless` | 无状态 | 9 |
| `tombstone` | 墓碑 | 9 |
| `leaderless replication` | 无主复制 | 8 |
| `monotonic reads` | 单调读 | 8 |
| `multi-leader replication` | 多主复制 | 8 |
| `wall-clock time` | 墙上时钟 | 8 |
| `Byzantine fault` | 拜占庭故障 | 7 |
| `at-least-once` | 至少一次 | 7 |
| `data lake` | 数据湖 | 7 |
| `total order broadcast` | 全序广播 | 7 |
| `vector clock` | 向量时钟 | 7 |
| `checkpoint` | 检查点 | 6 |
| `consistent prefix reads` | 完整前缀读 | 6 |
| `message queue` | 消息队列 | 6 |
| `network partition` | 网络分区 | 6 |
| `two-phase commit` | 两阶段提交 | 6 |
| `watermark` | 水位线 | 6 |
| `Serializable Snapshot Isolation` | 可串行化快照隔离 | 5 |
| `covering index` | 覆盖索引 | 5 |
| `index-range locking` | 索引范围锁 | 5 |
| `read skew` | 读偏斜 | 5 |
| `two-phase locking` | 两阶段锁定 | 5 |
| `clustered index` | 聚簇索引 | 4 |
| `data warehouse` | 数据仓库 | 4 |
| `materializing conflicts` | 物化冲突 | 4 |
| `write-ahead log` | 写前日志 | 4 |
| `column-oriented storage` | 列式存储 | 3 |
| `consistent hashing` | 一致性哈希 | 3 |
| `nonrepeatable read` | 不可重复读 | 3 |
| `read amplification` | 读放大 | 3 |
| `single point of failure` | 单点故障 | 3 |
| `star schema` | 星型模式 | 3 |
| `cascading aborts` | 级联中止 | 2 |
| `change data capture` | 变更数据捕获 | 2 |
| `semi-synchronous` | 半同步 | 2 |
| `at-most-once` | 至多一次 | 1 |
| `causal consistency` | 因果一致性 | 1 |
| `clock drift` | 时钟漂移 | 1 |
| `leader election` | 领导者选举 | 1 |
| `minority` | 少数派 | 1 |
| `read uncommitted` | 读未提交 | 1 |
| `partial order` | 偏序 | 0 |
| `replication factor` | 复制因子 | 0 |
| `snowflake schema` | 雪花模式 | 0 |
| `space amplification` | 空间放大 | 0 |
| `write amplification` | 写入放大 | 0 |

## 使用建议

遇到不熟的概念，先在这里查中文，再回到对应章节看完整论述。
每个术语下展开的是「为什么这样设计」「代价是什么」，而不只是定义。

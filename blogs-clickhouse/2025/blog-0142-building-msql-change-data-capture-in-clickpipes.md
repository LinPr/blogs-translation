# 深入内部：在 ClickPipes 中实现 MySQL 变更数据捕获

> 原文标题：Under the Hood: Building MySQL Change Data Capture in ClickPipes
> 原文链接：https://clickhouse.com/blog/building-msql-change-data-capture-in-clickpipes
> 发布日期：2025-05-13
> 原文作者：Kaushik Iska, Philip Dubé

---

## 核心要点

- ClickPipes 的 MySQL CDC 在 Private Preview 阶段，链路由连接管理、binlog syncer、event processor、schema registry、checkpointing、类型转换层、sink 层七个组件构成。
- 源端硬性前提是 `binlog_format = 'ROW'`、`binlog_row_image = 'FULL'`；`MINIMAL` 或 `NOBLOB` 虽然省空间，但会让 ClickPipes 无法幂等重放 UPDATE、无法安全处理主键改写。
- 复制位点支持 GTID 与 binlog file+position 两种；GTID 能在重启和主从切换后继续，position 方式在主从切换后必须重同步整条 pipe。
- 类型映射覆盖 21 类 MySQL 类型，例如 `TINYINT(1)` → `Bool`、`DECIMAL` → `Decimal`（保留精度与标度）、`ENUM` → `LowCardinality(String)`、MySQL 8.4+ 的 `VECTOR` → `Array(Float32)`。
- 官方给出的目标吞吐是「最优条件下每秒数万条变更、延迟低于 30 秒」，完整 benchmark 尚未发布。
- 已知限制：只传播加列，删列与改列名会被检测到但不传播，表改名要人工介入，`TRUNCATE` 完全不支持。

## 导读

这篇文章拆的是 ClickPipes 里 MySQL CDC 的实现细节，面向需要判断「这条链路能不能扛住我的生产库」的工程师和架构师。它先补了一遍 MySQL 复制的底子（binlog 格式、GTID、行事件），再逐层讲 ClickPipes 怎么把 binlog 事件变成 ClickHouse 里的行，最后落到性能优化、故障处理、开源贡献与限制清单。真正有价值的地方在于那些「为什么这么设计」的取舍：为什么必须 `binlog_row_image = FULL`、为什么 DDL 要交给 TiDB 的解析器、为什么加列能自动跟而删列不行。读完你能自己判断一个 MySQL 库适不适合接进来，也能在出问题时知道该看哪个环节。

---

## 引言

变更数据捕获（Change Data Capture，CDC）是需要实时数据集成的现代数据架构里一项关键的范式。在这篇技术深挖里，我们会讲清 ClickPipes——ClickHouse Cloud 原生的数据集成方案——是如何为 MySQL 数据库实现 CDC 的。本文面向希望理解「可靠、高性能的数据库复制背后是什么机制」的工程师与架构师，展示我们 MySQL CDC 实现的内部构造。

## MySQL 复制基础

先从 MySQL 复制的基本原理讲起。

### 二进制日志：MySQL CDC 的地基

MySQL 的二进制日志（binlog）是其复制架构的基石。它按顺序记录对数据库数据与结构的所有变更，如下图所示：

![01.png](https://cms.clickhouse-dev.com:1337/uploads/01_a677bd56ca.png)

二进制日志包含的事件表示以下几类操作：

* 数据操作（`INSERT`、`UPDATE`、`DELETE`）
* 数据定义（`CREATE`、`ALTER`、`DROP`）
* 事务边界（`BEGIN`、`COMMIT`、`ROLLBACK`）

每个二进制日志事件都由两部分组成：事件头（event header）携带元数据（时间戳、server ID 等），事件体（event body）携带真正的变更数据。

### 二进制日志格式

MySQL 提供三种 binlog 格式：

1. **STATEMENT**：记录 SQL 语句
    * 日志体积小
    * 非确定性函数可能导致复制问题
    * 不适合 CDC
2. **ROW**：记录被修改的行
    * 记录被修改行的前像与后像（before/after image）
    * 保真度最高，但日志体积更大
    * **CDC 必须用这种格式**
3. **MIXED**：默认用 STATEMENT，必要时切换到 ROW
    * 不适合 CDC

**前提条件 —— `binlog_row_image = FULL`**

ClickPipes 需要 MySQL 二进制日志里的每一次行变更都携带完整的前像与后像，因此源库必须以 `binlog_row_image='FULL'` 运行（这是 MySQL 8.x 的默认值）。`MINIMAL`、`NOBLOB` 这类更轻的模式会丢掉未变更的列以节省空间，但它们会让 ClickPipes 无法幂等地重放更新，也无法安全处理主键改写。把 `binlog_row_image` 改成 `FULL` 主要会让 UPDATE 密集的 binlog 变大，插入和删除的体积不变，因此额外开销通常有限。

> 💡 **译注**：为什么幂等重放依赖完整的行镜像？CDC 消费端故障恢复时，往往会把某段 binlog 再放一遍。只有拿到变更前后的完整列值，下游才能用「整行覆盖」或「按主键做 ReplacingMergeTree 去重」的方式把重复应用变成幂等操作；`MINIMAL` 只给被改动的列，重放时你就不知道其他列当前应该是什么值，于是只能假设一个默认状态，一旦推断错了就是静默的数据错乱。这也是为什么官方把它列为硬性前提，而不是性能建议。

### 全局事务标识符（GTID）

GTID 提供了一种在多个服务器之间一致地标识事务的方式：

```
GTID = source_id:transaction_id
```

GTID 集合示例：`123e4567-e89b-12d3-a456-426614174000:1-1000,2000-3000`

基于 GTID 复制的收益：

* 事务追踪可以跨服务器重启
* 故障切换与高可用更简单
* 变更复制拓扑更容易

## ClickPipes 的 MySQL CDC 架构

ClickPipes 通过一套健壮的架构为 MySQL 实现 CDC，同时覆盖初始数据装载与持续复制两个阶段。

### 架构总览

下图展示了 ClickPipes 中 MySQL CDC 的架构：

![02.png](https://cms.clickhouse-dev.com:1337/uploads/02_a591171ab6.png)

ClickPipes 的 MySQL CDC 管道由若干关键组件构成：

1. **连接管理（Connection Management）**：建立并维持到源端 MySQL 数据库的连接
2. **Binlog 同步器（Binlog Syncer）**：接入 MySQL 的二进制日志流
3. **事件处理器（Event Processor）**：把二进制日志事件处理成结构化的变更记录
4. **Schema 注册表（Schema Registry）**：跟踪源端表结构
5. **Checkpointing**：记录进度，以便失败后能够续传
6. **转换层（Transformation Layer）**：把 MySQL 类型转换成 ClickHouse 类型
7. **Sink 层**：高效地把数据写入 ClickHouse

{{< figure src="/images/posts/clickhouse/blog-0142-building-msql-change-data-capture-in-clickpipes/01-flow.svg" caption="CDC 读取链路：binlog 事件被同步器拉取、由事件处理器转成变更记录、经类型映射后批量写入 ClickHouse，checkpoint 让每一环都能重放。" >}}

### 连接与初始化

一条 MySQL CDC 流程启动时，ClickPipes 会：

1. 校验 MySQL 配置
    * 确保 `binlog_format = 'ROW'`
    * 检查 `binlog_row_image = 'FULL'`
    * 确认 binlog 保留时长设置
2. 探测复制能力
    * 检测是否支持 GTID
    * 确定复制位点
3. 提取表结构
    * 读取列定义与类型
    * 识别主键
    * 把 MySQL 类型映射为 ClickHouse 类型

### 初始数据装载

在开始流式读取变更之前，ClickPipes 会先做一次初始快照：

![442909790-f9daa28f-1445-42fb-8cfb-3f801aca6e07.png](https://cms.clickhouse-dev.com:1337/uploads/442909790_f9daa28f_1445_42fb_8cfb_3f801aca6e07_28bcc7019d.png)

这个过程会：

1. 为数据创建一致性快照
2. 在 ClickHouse 中建好目标表
3. 记录开始流式读取的 binlog 位点或 GTID

### 流式读取变更

初始装载完成后，ClickPipes 会持续流式读取变更：

![442909792-be7c8e3c-6e63-49ac-b563-38330378f10c.png](https://cms.clickhouse-dev.com:1337/uploads/442909792_be7c8e3c_6e63_49ac_b563_38330378f10c_14c5224d05.png)

流式处理的过程是：

1. 接入 MySQL 的 binlog 流
2. 按事务顺序处理事件
3. 把行事件转换成结构化的变更记录
4. 把变更应用到 ClickHouse
5. 更新 checkpoint 记录进度

## GTID 复制与基于 binlog 位点的复制

ClickPipes 同时支持两种复制方式。

### 基于 GTID 的复制

GTID 提供了一种逻辑的、一致的追踪事务的方式。一个事务完成时，GTID 集合会被更新并写入 checkpoint。这个机制让续传更高效，并且能抵抗服务器重启或拓扑变更。

### 基于 binlog 位点的复制

传统的 binlog 位点追踪依赖文件名加偏移量。发生日志文件轮转（rotation）事件时，位点会更新为新的文件名与偏移量。这种方式虽然有效，但对服务器变更的抵抗力更弱，在高可用部署里也更难管理。一旦发生故障切换，你就必须重同步整条 pipe。

## 处理二进制日志事件

ClickPipes 会处理多种类型的 binlog 事件。

### 行事件

![442909788-f2a647f4-b22d-41a6-abf5-e5c6580fb78b.png](https://cms.clickhouse-dev.com:1337/uploads/442909788_f2a647f4_b22d_41a6_abf5_e5c6580fb78b_0c1f373155.png)

管道会处理：

1. **INSERT 操作**：提取列值并生成插入记录
2. **UPDATE 操作**：同时捕获修改前后两组值，生成更新记录
3. **DELETE 操作**：提取列值并生成删除记录

### Schema 变更事件

ClickPipes 通过解析 DDL 语句来检测并处理 schema 变更。系统会：

1. 用 TiDB 的 SQL 解析器解析 DDL 语句
2. 提取 schema 变更（尤其是加列）
3. 更新 schema 注册表
4. 把变更传播到目标表

## 类型映射与转换

ClickPipes 覆盖 MySQL 的完整类型范围：

| MySQL 类型 | ClickHouse 类型 | 说明 |
|------------|-----------------|------|
| TINYINT | Int8/UInt8 | 无符号变体映射到 `UInt` |
| TINYINT(1) | Bool | |
| SMALLINT | Int16/UInt16 | |
| MEDIUMINT | Int32/UInt32 | （MySQL 有 24 位整数） |
| INT | Int32/UInt32 | |
| BIGINT | Int64/UInt64 | |
| FLOAT | Float32 | |
| DOUBLE | Float64 | |
| DECIMAL | Decimal | 保留精度与标度 |
| CHAR/VARCHAR/TEXT | String | |
| BINARY/VARBINARY/BLOB | String | |
| JSON | String | 以 JSON 文本形式保留 |
| DATE | Date32 | |
| TIME | DateTime64(6) | 日期部分为 Unix epoch |
| YEAR | Int16 | |
| DATETIME/TIMESTAMP | DateTime64(6) | |
| ENUM | LowCardinality(String) | |
| SET | String | 逗号分隔的值 |
| BIT | UInt64 | |
| GEOMETRY | String | WKT 格式 |
| VECTOR | Array(Float32) | 适用于 MySQL 8.4+ |

类型转换系统还处理了一些边界情况：

* Enum/Set 取值查找（需要 `binlog_row_metadata`）
* 二进制数据处理

## 性能优化

ClickPipes 为 MySQL CDC 实现了若干优化。

### 事务批处理

变更按事务分组以保持一致，批大小可配置。

### 空闲超时

系统用空闲超时来检测「没有数据在流」，避免在无活动期间浪费资源。

### 并行化

系统在可行的地方并行处理：

* 并行读取 schema
* 批量处理多张表
* 并发写入 ClickHouse

### 退避策略

带指数退避的智能重试逻辑，确保对瞬时故障有抵抗力。

## 监控与可观测性

ClickPipes 为 MySQL CDC 流程提供了完整的监控。关键指标包括：

* 每秒处理的记录数
* 从 binlog 读取的字节数
* 复制延迟（replication lag）
* 错误率
* 当前位点 / GTID

## 故障场景处理

ClickPipes 为多种故障场景实现了健壮的错误处理。

### 连接失败

系统会自动带退避地重试连接，平滑处理瞬时网络问题。

### Schema 漂移

系统会检测并上报 schema 漂移（schema skew），确保源端与目标端 schema 的差异不会变成静默的数据损坏。

### 故障后续传

系统维护 checkpoint，以便故障后继续，确保数据不丢失也不重复。

## 开源贡献

在 ClickPipes 中实现 MySQL CDC 功能，需要我们对所使用的开源库做了大量增强。团队向 `go-mysql-org/go-mysql` 这个支撑我们 CDC 实现的库提交了若干改进：

* [MariaDB 认证支持](https://github.com/go-mysql-org/go-mysql/pull/998)
* [基于 log/slog 的现代日志](https://github.com/go-mysql-org/go-mysql/pull/993)
* [位运算优化以提升性能](https://github.com/go-mysql-org/go-mysql/pull/995)
* [SQL driver 的 context 支持](https://github.com/go-mysql-org/go-mysql/pull/997)
* [MySQL vector 类型支持](https://github.com/go-mysql-org/go-mysql/pull/1004)

这些贡献确保 ClickPipes 的 MySQL 复制建立在一个健壮、维护良好的基础之上。

## 最佳实践

要在 ClickPipes 上获得最优的 MySQL CDC 性能：

1. **MySQL 配置**
    * 设置 `binlog_format = 'ROW'`
    * 设置 `binlog_row_image = 'FULL'`
    * 设置 `binlog_row_metadata = 'FULL'`（用于列筛选、规避源端删列引发的问题，以及获得完整的 enum/set 支持）
    * 设置足够的 binlog 保留时长（至少 24 小时）
2. **表设计**
    * 所有表都使用主键
    * 在高变更频率的表里避免大对象列
    * 考虑对大表做分区
3. **网络优化**
    * 条件允许时把 ClickPipes 与 MySQL 部署在同一区域
    * 使用 VPC peering 或私有连接
    * 开启 TLS 以保障传输安全
4. **监控**
    * 跟踪复制延迟
    * 监控 binlog 增长速度
    * 为复制延迟设置告警

## Benchmark 与性能

ClickPipes MySQL CDC 的完整性能 benchmark 将很快发布。初期测试在多种负载下都显示出不错的结果，包括高频小事务、大批量操作以及贴近真实的混合负载。系统被设计为在最优条件下处理每秒数万条变更，延迟低于 30 秒。

## 限制与边界情况

ClickPipes MySQL CDC 有一些限制：

1. **Schema 变更**：
    * 加列完全支持
    * 删列与改列名会被检测到，但不会传播
    * 表改名需要人工介入
2. **数据类型**：
    * 二进制数据必须在大小限制之内
3. **复制前提**：
    * 必须开启并正确配置二进制日志
    * 需要足够的权限
    * 表必须有主键才能获得最佳性能
4. **不支持 `TRUNCATE` 操作。**

> 💡 **译注**：为什么「检测到但不传播」删列和改列名？往目标表里加一列是可逆、无损的动作——老数据补默认值即可；而删列意味着目标表里已有历史数据要丢，改列名意味着过去写入的行还挂在旧名下，两种都无法用一条 DDL 保证「目标表与源表语义一致」，贸然跟随只会造成历史数据错位。ClickPipes 选择把它们报出来交给人判断，这比静默执行安全。同理，`TRUNCATE` 在列式存储里很难原子地表达成一次「删除全部行」，所以直接不支持。

## 结论

ClickPipes 的 MySQL CDC 为从 MySQL 数据库捕获并处理变更提供了一套健壮、高性能的方案。它利用 MySQL 原生的复制能力，并实现了智能的处理管道，从而支撑与 ClickHouse 的实时数据集成。

这套架构在可靠性、性能与易用性之间取得了平衡，适用于从运营数据存储到分析管道的多种场景。理解了 MySQL CDC 实现的内部构造，用户可以更好地优化自己的数据流，也能更有效地排查问题。

关于如何配置 ClickPipes 的 MySQL CDC，请参考[官方文档](https://clickhouse.com/docs/en/integrations/clickpipes)。[ClickPipes 中的 MySQL CDC 现已进入 Private Preview，欢迎试用](https://clickhouse.com/blog/mysql-cdc-connector-clickpipes-private-preview)！

## 参考

1. [MySQL Binary Log Documentation](https://dev.mysql.com/doc/refman/8.4/en/binary-log.html)
2. [ClickPipes for MySQL Documentation](https://clickhouse.com/docs/integrations/clickpipes/mysql)
3. [go-mysql-org/go-mysql library](https://github.com/go-mysql-org/go-mysql)

---

## 总结

1. **硬前提只有两条**：`binlog_format = 'ROW'` 与 `binlog_row_image = 'FULL'`。前者决定事件里有没有行数据，后者决定行数据是否完整到能幂等重放；`binlog_row_metadata = 'FULL'` 强烈建议开启，负责 enum/set 取值与列筛选。binlog 保留至少 24 小时，否则一次长时间停机就可能让位点失效。
2. **GTID 与 position 的取舍是运维问题，不是性能问题**：GTID 让主从切换后能自动续上，position 方式一旦 failover 就得整条 pipe 重同步。生产环境只要源库支持 GTID，就应当用 GTID。
3. **加列自动、删列/改名/`TRUNCATE` 不自动**。这四种 DDL 的处理策略差异来自「能否无损地表达成目标端的等价动作」，不是没实现。把 DDL 交给 TiDB 解析器解析，是为了拿到结构化变更而非依赖字符串匹配。
4. **吞吐目标是最优条件下每秒数万条、延迟 <30s**，且官方 benchmark 尚未发布。评估接入时要按最坏情况（大批量事务、UPDATE 密集）留余量，而不是拿这个上限当常态。
5. **最容易踩的坑**：源表没有主键会同时拖慢写入（目标端只能插入，无法做去重/替换）和影响恢复；高变更表里的大对象列会放大 binlog 体积与转换成本。这两点在建模阶段就要解决，接进来之后再改代价很高。

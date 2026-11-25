# VictoriaLogs 全面技术报告

> 原文标题：VictoriaLogs 全面技术报告
> 原文链接：（原创整理，无单一原文）
> 发布日期：2026-07-23
> 所属专题：VictoriaMetrics

---

> 基于官方文档与源码分析，覆盖部署、架构、存储、查询与运维。

---

---

## 一、定位与核心优势

VictoriaLogs 是 VictoriaMetrics 生态下的高性能日志存储系统，设计目标是用极低的资源成本替代 Elasticsearch 和 Grafana Loki。

| 对比指标 | VictoriaLogs | Elasticsearch | Grafana Loki |
|---------|-------------|--------------|-------------|
| 内存占用 | 1x | ~30x | ~10x |
| 磁盘占用 | 1x | ~15x | ~5x |
| 扩展方式 | 线性（CPU/RAM/IO） | 复杂 | 中等 |

核心能力：
- 全文搜索（LogsQL 查询语言）
- 高基数字段支持（trace_id、user_id、IP 等）
- 宽事件优化（单条日志可含数百字段）
- 多租户（`AccountID + ProjectID`，32 位无符号整数）
- 原生支持乱序写入（backfilling）
- 实时 live tailing
- 内置 Web UI + Grafana 插件

---

## 二、部署方式

### 2.1 单节点部署

最简单，零配置，单一可执行文件：

```bash
# 二进制直接启动
./victoria-logs -storageDataPath=/data/victoria-logs -retentionPeriod=30d

# Docker
docker run -v /data:/victoria-logs-data \
  -p 9428:9428 \
  victoriametrics/victoria-logs:latest \
  -retentionPeriod=30d
```

### 2.2 集群模式

集群由四个组件构成，各组件独立扩展：

```
日志源 → vlagent（缓冲/复制）→ vlinsert（路由）→ vlstorage（存储）
                                          ↑
                               vlselect（查询聚合）
```

| 组件 | 角色 | 扩展性 |
|------|------|-------|
| vlagent | 日志采集代理，支持多写实现 HA | 部署在日志源附近 |
| vlinsert | 无状态写入路由 | 水平扩展，不限节点数 |
| vlselect | 查询聚合，向所有 vlstorage 并发查询 | 水平扩展 |
| vlstorage | 实际存储节点 | 扩容无需 rebalance |

**集群扩容**：直接增加 vlstorage 节点并更新 vlinsert 路由配置即可。

**集群缩容**：先从 vlinsert 摘除节点（停止写入），等该节点数据自然过期，再从 vlselect 摘除。

### 2.3 Kubernetes 部署

```bash
# Helm 单节点
helm install victoria-logs vm/victoria-logs-single

# Helm 集群
helm install victoria-logs vm/victoria-logs-cluster

# Operator（通过 CRD）
kubectl apply -f vlsingle.yaml    # VLSingle CRD
kubectl apply -f vlcluster.yaml   # VLCluster CRD
```

### 2.4 关键启动参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `-storageDataPath` | `victoria-logs-data` | 数据存储路径 |
| `-retentionPeriod` | `7d` | 日志保留时长（最短 1d，最长 100y） |
| `-futureRetention` | `2d` | 允许写入的未来时间戳范围 |
| `-maxBackfillAge` | 不限制 | 允许写入的最早时间戳 |
| `-httpListenAddr` | — | HTTP 监听地址（默认 9428） |
| `-memory.allowedPercent` | `60%` | 缓存可用系统内存百分比 |
| `-search.maxQueryDuration` | `30s` | 查询超时时长 |
| `-maxConcurrentInserts` | `2x CPU` | 最大并发写入数 |
| `-delete.enable` | `false` | 开启日志删除 API |
| `-logNewStreams` | `false` | 记录新流创建日志 |
| `-storageNode` | — | 集群模式指定存储节点（逗号分隔） |

---

## 三、存储架构

### 3.1 存储层次结构

```
Storage
└── Partition（按日期，如 20251210）
      ├── indexdb（Stream 索引，基于 MergeSet）
      │    └── Part
      │         ├── metaindex.bin
      │         ├── index.bin
      │         ├── items.bin     ← 实际索引数据（commonPrefix 压缩）
      │         └── lens.bin
      └── datadb（日志数据，列式存储）
           └── Part
                └── Block（同一 Stream 的物理相邻数据）
```

数据存放于 `<storageDataPath>/partitions/YYYYMMDD/`，按天分区。

### 3.2 indexdb：Stream 索引

基于 MergeSet 实现，存储三类索引条目：

| 类型前缀 | 内容 | 用途 |
|---------|------|------|
| `0x00` | `tenantID + streamID` | streamID 存在性验证 |
| `0x01` | `tenantID + streamID → streamTagsCanonical` | streamID 到标签的正向映射 |
| `0x02` | `tenantID + tagName + tagValue → streamID` | 标签倒排索引（按标签查流） |

**写入流程**：
1. 条目写入 `inmemoryBlock`（最大 64KB，使用 commonPrefix 压缩）
2. Shard 满（`maxBlocksPerShard=256 × cpus`）时触发合并 → `inmemoryPart`
3. 单个 inmemoryPart 不超过系统可用内存的 5%（系统内存 × 60% × 5%）
4. 定时（flushInterval）或合并时持久化到磁盘

### 3.3 datadb：日志列式存储

**写入流程**：
1. `logRows` 排序：先按 `streamID`，再按 `timestamp`；Fields 按 `Field.Name` 排序
2. 相同 stream 的行写入同一 block，单 block 上限 `maxUncompressedBlockSize=2MB`
3. 列分类存储：
   - **constColumn**：该块内所有行此字段值相同，仅存一次（值 ≤ 256 字节）
   - **普通 column**：按列聚合存储所有行的该字段值
4. block 写入 `inmemoryPart`，后台 merge 后持久化

**磁盘文件（每个 Part 目录）**：

| 文件 | 内容 |
|------|------|
| `metadata.json` | 记录数、格式版本、时间范围 |
| `metaindex.bin` | 索引 indexBlockHeader（覆盖一组 block） |
| `index.bin` | blockHeader（每个 block 的元数据） |
| `column_names.bin` | 所有列名及列 ID 映射 |
| `timestamps.bin` | 时间戳数据 |
| `message_bloom.bin` / `message_values.bin` | `_msg` 字段的 bloom 和实际值 |
| `bloom.bin{N}` / `values.bin{N}` | 普通列 bloom 过滤器和实际值（多分片） |

**columnHeader 关键字段**：

```
columnHeader {
  name, valueType
  minValue, maxValue      ← 范围快速剪枝（uint*, ipv4, timestamp, float64）
  valuesDict              ← valueTypeDict 时存唯一值字典
  valuesOffset, valuesSize
  bloomFilterOffset, bloomFilterSize
}
```

**valueType 枚举**：`valueTypeString`、`valueTypeDict`、`valueTypeUint8/16/32/64`、`valueTypeIPv4`、`valueTypeTimestampISO8601`

### 3.4 vlinsert 路由策略

路由基于 `streamHash`（`sid.id.lo ^ sid.id.hi`，由 stream 标签键值 hash128 得到）：

| 条件 | 路由方式 |
|------|---------|
| Stream 日志量 < 1000 条 | `streamHash % nodesCount`（保证局部性） |
| Stream 日志量 ≥ 1000 条 | `fastrand.Uint32n(nodesCount)`（随机分散负载） |
| 写入失败 | 轮询其他节点（`sendInsertRequestToAnyNode`） |

网络传输使用 **zstd level-1** 压缩，磁盘存储使用 **ZSTD** 压缩，日志通常可压缩 **10 倍以上**。

### 3.5 写入过滤规则

以下日志会被直接丢弃（指标 `vl_rows_dropped_total` 计数）：
- 时间戳早于 `now - maxBackfillAge`
- 时间戳晚于 `now + futureRetention`（默认 now+2d）
- 超出当前分区的 `minAllowedDay`/`maxAllowedDay`

---

## 四、查询引擎

### 4.1 多层剪枝链路

```
LogsQL 查询
  → 时间范围 → 选 Partition
    → 时间范围 → 选 Part（getPartsForTimeRange）
      → indexBlockHeader（minTimestamp/maxTimestamp + streamID）→ 过滤 block 组
        → blockHeader（同上）→ 确定候选 block
          → blockSearch（逐 block 细粒度匹配）
```

### 4.2 blockSearch 匹配流程

1. bitmap 全置 1（所有行初始均候选）
2. `filter.applyToBlockSearch(bs, bm)` 执行过滤（支持 `filterAnd`/`filterOr` 复合逻辑）
3. 优先检查 **constColumn**（一次比较即可判断整个 block）
4. 检查 columnHeader 是否存在（列缺失直接处理）
5. 检查 **Bloom Filter**（未命中则 resetBits，跳过 values 读取）
6. 仅遍历 bitmap 中置 1 的行位置的 values（避免全量扫描）

### 4.3 Stream 过滤

通过 indexdb 查询 `nsPrefixTagToStreamIDs` 前缀，遍历 MergeSet 获得 streamID 集合，再用该集合过滤 block——支持任意标签组合过滤，无需全量扫描。

### 4.4 vlselect 特性

- 并发向**所有** vlstorage 节点发起查询（存在木桶效应，最慢节点决定整体延迟）
- `GetLastNResultsQuery` 优化：`sort by (_time desc) limit N` 可跳过全量过滤+排序
- 通过 `NetQueryRunner` 将 pipe 拆分为 remote pipe 和 local pipe 分别处理

---

## 五、保留策略

### 5.1 基于时间

```bash
-retentionPeriod=30d       # 保留最近 30 天
-maxBackfillAge=7d         # 允许写入最多 7 天前的历史数据
```

### 5.2 基于磁盘空间（与时间保留互斥选其一）

```bash
# 绝对值限制（推荐 retentionPeriod 设极大值）
-retention.maxDiskSpaceUsageBytes=500GiB -retentionPeriod=100y

# 百分比限制
-retention.maxDiskUsagePercent=80 -retentionPeriod=100y
```

> 注意：无论如何配置，系统**保证至少保留最近两天数据**；总用量可能短暂超过阈值（合并期间）。

---

## 六、高可用方案

### 6.1 单节点 HA

```
日志采集器（vlagent / Fluent Bit / Vector）
        ↓ 同时写入（双写）
  VL Instance A（可用区 A）    VL Instance B（可用区 B）
        ↓
  vmauth（查询负载均衡 + 自动故障转移）
```

### 6.2 集群 HA

- vlinsert / vlselect 无状态，天然支持多实例
- vlstorage 通过 vlagent 双写实现冗余（无内置副本机制）
- 查询端 vlselect 向所有存储节点广播，部分节点故障时仍可返回部分数据

---

## 七、多租户

- 租户由 `(AccountID, ProjectID)` 标识（32 位无符号整数）
- 写入/查询时通过 HTTP 请求头 `AccountID` 和 `ProjectID` 指定
- 未指定时默认租户为 `(0, 0)`
- VictoriaLogs **不做鉴权**，推荐通过 **vmauth** 实现访问控制：

```yaml
# vmauth 配置示例
users:
  - username: "team-a"
    password: "secret"
    url_map:
      - src_paths: ["/select/.*", "/insert/.*"]
        headers:
          - "AccountID: 1"
          - "ProjectID: 0"
        url_prefix: ["http://victoria-logs:9428/"]
```

---

## 八、数据接入集成

支持以下采集器/协议直接写入：

| 采集器 | 备注 |
|--------|------|
| Filebeat | 通用日志采集 |
| Fluent Bit | 轻量级，适合 Kubernetes |
| Fluentd | 丰富插件生态 |
| Logstash | 重量级，功能丰富 |
| OpenTelemetry | OTLP 协议 |
| Promtail | Loki 迁移友好 |
| DataDog Agent | DD 协议兼容 |
| Vector | 高性能 Rust 采集器 |
| Telegraf | InfluxData 生态 |
| Syslog / Journald | 系统日志直接接入 |
| Splunk HEC | Splunk 迁移友好 |

---

## 九、可视化与查询工具

| 工具 | 说明 |
|------|------|
| 内置 Web UI | `http://victoria-logs:9428`，开箱即用 |
| Grafana 插件 | 专用数据源插件，支持 LogsQL |
| Perses | 轻量级可视化工具 |
| vlogscli | 命令行交互式查询工具 |

---

## 十、告警

通过 **vmalert** 对接：

```bash
# VictoriaLogs 启动时配置
-vmalert.proxyURL=http://vmalert:8880
```

---

## 十一、备份与恢复

### 备份

```bash
# 1. 创建快照（支持按天/月/年前缀）
curl "http://victoria-logs:9428/internal/partition/snapshot/create?partition_prefix=20251210"

# 2. 同步到远程存储
rclone sync /data/victoria-logs-data/snapshots/20251210_xxx s3://backup-bucket/victorialogs/

# 3. 清理旧快照
curl "http://victoria-logs:9428/internal/partition/snapshot/delete_stale?max_age=7d"
```

### 恢复

```bash
# 1. 卸载目标分区（在线恢复）
curl "http://victoria-logs:9428/internal/partition/detach?name=20251210"

# 2. 从备份恢复数据
rclone sync s3://backup-bucket/victorialogs/20251210_xxx /data/victoria-logs-data/partitions/20251210/

# 3. 重新挂载分区
curl "http://victoria-logs:9428/internal/partition/attach?name=20251210"
```

---

## 十二、日志删除

默认**不支持**删除。通过 `-delete.enable` 开启后：

```bash
# 启动异步删除任务（LogsQL 过滤条件）
curl "http://victoria-logs:9428/delete/run_task?filter=_stream:{app='nginx'} AND _time:[2025-12-01, 2025-12-10]"
# 返回：{"task_id": "xxx"}

# 查看活跃任务
curl "http://victoria-logs:9428/delete/active_tasks"

# 取消任务（已删除数据不可恢复）
curl "http://victoria-logs:9428/delete/stop_task?task_id=xxx"
```

集群模式：vlselect 加 `-delete.enable`，vlstorage 加 `-internaldelete.enable`。

---

## 十三、监控

- Prometheus 格式指标：`http://localhost:9428/metrics`
- Grafana Dashboard：单节点 ID `22084`，集群 ID `23274`
- 告警规则文件：`alerts-vlogs.yml`、`alerts-health.yml`

关键指标：

| 指标 | 含义 |
|------|------|
| `vl_rows_dropped_total` | 因超出保留期被丢弃的日志数 |
| `vl_rows_ingested_total` | 写入日志总数 |
| `vl_active_merges` | 当前活跃的合并任务数 |

---

## 十四、运维操作速查

| 操作 | 命令 |
|------|------|
| 强制合并指定分区 | `GET /internal/force_merge?partition_prefix=20251210` |
| 强制刷新内存缓冲 | `GET /internal/force_flush` |
| 临时开启新流日志 | `GET /internal/log_new_streams?seconds=60` |
| 列出活跃分区 | `GET /internal/partition/list` |
| 采集 heap profile | `curl http://host:9428/debug/pprof/heap > mem.pprof` |
| 采集 CPU profile | `curl http://host:9428/debug/pprof/profile > cpu.pprof` |
| 优雅重启/升级 | 发送 SIGINT → 等待进程退出 → 启动新版本 |

---

## 十五、容量规划建议

| 资源 | 建议 |
|------|------|
| RAM | 预留 50% 空闲，避免负载峰值 OOM |
| CPU | 预留 50% 空闲，应对突发查询压力 |
| 磁盘 | 存储路径保留至少 20% 空闲（支持数据合并操作） |
| 压缩比 | 通常 10:1，实际磁盘用量 ≈ 原始数据量 ÷ 10 |

---

## 十六、安全

| 能力 | 配置方式 |
|------|---------|
| HTTP Basic Auth | `-httpAuth.username` / `-httpAuth.password` |
| mTLS | 配置 TLS 证书参数 |
| TLS 自动签发 | Let's Encrypt 集成 |
| 内部接口保护 | `-forceMergeAuthKey`、`-partitionManageAuthKey` 等 |
| 多租户访问控制 | vmauth 反向代理注入租户 Header |

---

## 十七、关键设计点总结

1. **列式存储 + Bloom Filter**：每列独立压缩存储，查询时先走 Bloom Filter，未命中直接跳过，极大减少磁盘 IO。

2. **constColumn 优化**：同一 block 内某字段值相同时只存一次，常见于日志中的固定字段（如 `level`、`service`）。

3. **Stream 局部性**：相同 Stream 的日志写入同一 Block，查询时通过 indexdb 的倒排索引精确定位，无需全量扫描。

4. **无 rebalance 扩容**：vlinsert 路由基于 streamHash，扩容只需新节点承接新流量，历史数据自然过期无需迁移。

5. **木桶效应（集群查询）**：vlselect 向所有存储节点并发查询，整体延迟由最慢节点决定——集群中尽量保持节点硬件一致。

6. **内存管理**：广泛使用 `sync.Pool` 复用 block/buffer 等对象，系统可用内存通过 `-memory.allowedPercent` 控制（默认 60%）。

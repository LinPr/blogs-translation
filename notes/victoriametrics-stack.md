# VictoriaMetrics 完整技术栈

> 原文标题：VictoriaMetrics 完整技术栈
> 原文链接：（原创整理，无单一原文）
> 发布日期：2026-07-24
> 所属专题：VictoriaMetrics

---

> 覆盖全套组件的功能、定位、架构要点与相互关系。

---

---

## 一、技术栈全景图

```
┌─────────────────────────────────────────────────────────────────┐
│                        数据来源                                   │
│  应用/服务  │  Kubernetes  │  系统指标  │  日志  │  Traces       │
└────┬───────────────┬──────────────────┬──────┬────────────────┘
     │               │                  │      │
  vmagent          vmagent           vlagent  OTEL Collector
  (scrape/push)   (scrape/push)     (logs)   (traces)
     │               │                  │      │
     └───────┬────────┘                 │      │
             │                          │      │
          vmauth（边界认证 + 租户注入 + 负载均衡）
             │                          │      │
    ┌────────┴──────────┐    ┌──────────┘  ┌───┘
    │                   │    │             │
┌───┴────────┐  ┌───────┴──┐ ┌────────────┴──┐  ┌────────────────┐
│ VictoriaMetrics│ │VictoriaLogs│ │VictoriaTraces │  │   vmalert      │
│ (指标数据库)   │ │(日志数据库)│ │(链路追踪数据库)│  │ (告警规则引擎) │
│ Single/Cluster│ │Single/Cluster│ │Single/Cluster │  │               │
└───────────────┘ └────────────┘ └───────────────┘  └───────┬───────┘
                                                              │
                                                       Alertmanager
                                                       (通知路由)
┌─────────────────────────────────────────────────────────────────┐
│                        可视化层                                   │
│            Grafana  │  内置 vmui  │  Jaeger UI                  │
└─────────────────────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────────────────────┐
│                        运维工具层                                  │
│  vmbackup/vmrestore  │  vmctl（迁移）│  vmanomaly（异常检测）     │
│  vmbackupmanager（企业）│  vmgateway（企业限速）│  vmestimator    │
└─────────────────────────────────────────────────────────────────┘
```

---

## 二、核心数据库组件

### 2.1 VictoriaMetrics（指标数据库）

**定位**：Prometheus 兼容的高性能时序数据库，比 Prometheus 节省约 7x RAM、7x 磁盘。

#### 单节点版（VictoriaMetrics Single）

单一可执行文件，零依赖，直接替代 Prometheus 存储：

```bash
./victoria-metrics -storageDataPath=/data -retentionPeriod=1y
```

- 兼容 Prometheus remote write 写入和 PromQL 查询
- 支持 MetricsQL（PromQL 超集）
- 内置 vmui（Web UI + 基数分析 + 查询追踪）

#### 集群版（VictoriaMetrics Cluster）

三个独立组件，shared-nothing 架构：

| 组件 | 端口 | 职责 |
|------|------|------|
| **vminsert** | 8480 | 接收写入，按指标名+标签一致性哈希路由到 vmstorage |
| **vmselect** | 8481 | 接收查询，并发查所有 vmstorage 节点聚合结果 |
| **vmstorage** | 8482 | 持久化存储时序数据，磁盘不足时自动切只读 |

**关键特性**：
- vminsert 节点不可用时自动 re-route 到其他健康节点
- vmselect 支持部分响应（某节点故障时返回 `"isPartial": true`）
- 滚动升级顺序：vmstorage → vminsert → vmselect
- 多租户：URL 路径 `/insert/<accountID>/` 或 Header 方式

**关键参数**：

```bash
# vminsert
-storageNode=vmstorage1:8400,vmstorage2:8400
-relabelConfig=/etc/relabel.yml

# vmselect
-storageNode=vmstorage1:8401,vmstorage2:8401
-replicationFactor=2          # 最多允许 N-1 个节点缺失仍返回完整响应
-search.denyPartialResponse   # 禁止部分响应

# vmstorage
-retentionPeriod=1y
-storageDataPath=/data
-storage.maxHourlySeries=1000000    # 基数限制
```

**查询语言 MetricsQL**：PromQL 的超集，扩展了：
- `rate(m[d])` 自动对齐到采集间隔（避免 PromQL 的 rate 精度问题）
- `aggr_over_time`、`median_over_time`、`histogram_stddev` 等额外函数
- 支持在 label filter 中使用正则组合

---

### 2.2 VictoriaLogs（日志数据库）

**定位**：高性能日志存储，内存占用约为 ES 的 1/30，磁盘约为 1/15。

详见 `victorialogs-report.md`，核心要点：
- 列式存储 + Bloom Filter，高基数字段零索引开销
- Stream 标签（低基数元数据）建倒排索引，普通字段靠 Bloom Filter
- 按天分区，原生支持乱序写入
- 集群版：vlinsert / vlselect / vlstorage
- 查询语言：**LogsQL**

---

### 2.3 VictoriaTraces（链路追踪数据库）

**定位**：开源分布式追踪数据库，基于 VictoriaLogs 存储引擎构建，比 Grafana Tempo 节省约 3.7x RAM。

**核心特性**：
- 接收 OTLP（gRPC + HTTP）写入，将 Trace Span 转化为结构化日志存储
- 提供兼容 Jaeger Query API，可直接接 Grafana Jaeger 数据源或 Jaeger Frontend UI
- 无外部依赖（不需要 S3/Cassandra/ES）
- 多租户：`(AccountID, ProjectID)` 标识
- 与 vmalert 集成，支持 Trace 数据告警

**集群组件**：vtinsert / vtselect / vtstorage（与 VictoriaLogs 集群结构完全一致）

**与竞品对比**：

| 维度 | VictoriaTraces | Jaeger | Grafana Tempo |
|------|---------------|--------|--------------|
| 存储依赖 | 无 | Cassandra/ES | S3 等对象存储 |
| 资源消耗 | 最低 | 中等 | 较高 |
| 查询协议 | Jaeger Query API | 原生 | Tempo API |
| 可视化 | Grafana + Jaeger UI | Jaeger UI | Grafana |

---

## 三、数据采集与代理

### 3.1 vmagent（指标采集代理）

**定位**：轻量级 Prometheus 兼容采集代理，资源消耗显著低于 Prometheus，支持 10+ 种写入协议。

#### Pull 模式（Prometheus 兼容）

```yaml
# vmagent 直接读取 prometheus.yml 格式配置
scrape_configs:
  - job_name: 'app'
    static_configs:
      - targets: ['localhost:8080']
    stream_parse: true   # 百万级时序目标开启流式解析
```

#### Push 模式支持的协议

| 协议 | 适用场景 |
|------|---------|
| Prometheus remote_write | 标准指标推送 |
| InfluxDB line protocol | InfluxDB 迁移 |
| OpenTelemetry | OTEL 生态 |
| DataDog | DD Agent 兼容 |
| Graphite | 老系统接入 |
| OpenTSDB | 老系统接入 |
| New Relic | NR 兼容 |

#### 数据处理流水线

```
采集/推送 → 入口限速 → 全局重标记 → 基数限制
         → 流式聚合 → 按 URL 路由 → 每 URL 重标记
         → 持久化队列 → remote write
```

#### 关键能力

**多远端目标**：
```bash
# 复制模式（所有数据发到每个目标）
-remoteWrite.url=http://vm1:8428/api/v1/write
-remoteWrite.url=http://vm2:8428/api/v1/write

# 分片模式（同一时序始终路由到同一目标）
-remoteWrite.shardByURL=true
-remoteWrite.shardByURLReplicas=2   # 分片同时保2份副本
```

**磁盘持久化队列**：网络中断时不丢数据，队列路径 `-remoteWrite.tmpDataPath`

**基数限制**：
```bash
-remoteWrite.maxHourlySeries=500000
-remoteWrite.maxDailySeries=2000000
```

**水平扩展（大规模 scrape）**：
```bash
# StatefulSet 中每个 Pod 只负责 1/N 的目标
-promscrape.cluster.membersCount=3
-promscrape.cluster.memberNum=0   # Pod 0
-promscrape.cluster.replicationFactor=2  # 每目标2个实例同时抓取
```

**VM 专有 remote_write 协议**：
- 比 Prometheus 标准协议节省 2-5x 网络带宽和磁盘 IO
- 向 VM 组件写入时默认启用，可自动降级

**与 Prometheus 核心差异**：

| 维度 | Prometheus | vmagent |
|------|-----------|--------|
| 资源消耗 | 较高 | 显著更低 |
| 数据缓冲 | 内存 WAL | 磁盘持久队列 |
| 多远端目标 | 有限 | 任意数量，支持复制/分片 |
| 集群化 | 不支持 | 原生分片扩展 |
| 多租户 | 不支持 | 支持3种方式 |
| 告警规则 | 内置 | 交由 vmalert 处理 |

---

### 3.2 vlagent（日志采集代理）

**定位**：靠近日志源的轻量级代理，支持多写（复制）实现 VictoriaLogs 高可用。

**核心功能**：
- 本地缓冲：采集器到存储之间的持久化缓冲队列
- 多写（HA）：同一份日志同时发往多个 VictoriaLogs 实例
- 协议转换：接收多种格式日志，统一转发

---

## 四、告警与规则引擎

### 4.1 vmalert（告警规则引擎）

**定位**：执行告警规则和记录规则，兼容 Prometheus alerting/recording rules 格式。

**支持的数据源**：VictoriaMetrics、VictoriaLogs、VictoriaTraces、Graphite、Prometheus 兼容存储

**告警规则格式**（与 Prometheus 完全兼容）：

```yaml
groups:
  - name: example
    interval: 1m
    eval_delay: 30s        # 补偿数据源写入延迟
    concurrency: 2         # 组内并发执行数
    rules:
      - alert: HighErrorRate
        expr: rate(errors_total[5m]) > 0.1
        for: 5m            # 持续满足条件后才变 firing
        keep_firing_for: 2m  # 条件消失后继续保持 firing
        labels:
          severity: critical
        annotations:
          summary: "Error rate high: {{ $value }}"
```

**与 Alertmanager 的关系**：
- vmalert 只负责规则评估和告警判定，**不处理通知**
- 通知路由、分组、静默、抑制全部交给 Alertmanager
- 支持配置多个 Alertmanager 实例（所有实例均收到告警，Alertmanager 集群侧去重）

**HA 部署**：
```bash
# 运行两个相同配置的 vmalert 实例
# 在 VictoriaMetrics 侧开启去重
-dedup.minScrapeInterval=1m   # 等于或大于 evaluationInterval
```

**特色能力**：
- 规则回填（replay 模式）：对历史时间段重新计算规则
- 规则热重载：`SIGHUP` 或 HTTP `/-/reload`
- 从 S3/GCS 加载规则文件（企业版）

---

### 4.2 vmalert-tool（规则校验工具）

用于 CI/CD 中校验告警规则语法和单元测试，不依赖运行中的 VictoriaMetrics 实例。

---

## 五、访问控制与网关

### 5.1 vmauth（认证代理，推荐）

**定位**：轻量级认证反向代理，VictoriaMetrics 生态的统一入口，开源免费。

**核心能力**：
- HTTP Basic Auth / Bearer Token 认证
- OIDC 集成（JWT claim 匹配路由）
- 基于 URL 路径正则的请求路由与转发
- 转发前注入自定义 Header（多租户鉴权关键）
- 多后端负载均衡 + 自动健康检查故障摘除
- per-user 速率限制
- TLS 终止 / mTLS
- Kubernetes Operator 支持

**多租户配置示例**：
```yaml
users:
  - username: "team-a"
    password: "secret"
    url_map:
      - src_paths: ["/select/.*"]
        headers:
          - "AccountID: 1"
          - "ProjectID: 0"
        url_prefix: ["http://victoria-metrics:8428/"]
```

---

### 5.2 vmgateway（企业级网关）

**定位**：企业版组件，需要许可证。主要差异能力是**速率限制**。

**与 vmauth 的核心区别**：

| 能力 | vmgateway | vmauth |
|------|----------|--------|
| 访问控制（JWT） | 支持（已废弃，建议迁 vmauth） | 推荐 |
| JWKS 端点验证 | 支持 | 不支持 |
| **速率限制** | **支持（集群专用）** | **不支持** |
| Operator 支持 | 不支持 | 支持 |

**速率限制维度**（按租户细化）：
- `queries`：读请求次数/分钟或/小时
- `active_series`：活跃时序数上限
- `new_series`：新建时序数（churn rate）
- `rows_inserted`：写入行数

> 如果不需要速率限制，优先使用 vmauth。

---

## 六、数据迁移

### 6.1 vmctl（迁移工具）

**支持的迁移来源**：

| 来源 | 方式 |
|------|------|
| Prometheus | 快照 API |
| InfluxDB 1.x/2.x | 直连 API |
| Thanos | 块快照或 Remote Read |
| Cortex / Mimir | Remote Read 或对象存储 |
| OpenTSDB | 直连 API |
| VictoriaMetrics | vm-native 协议（实例间迁移） |

**关键参数**：
```bash
vmctl vm-native \
  --vm-native-src-addr=http://old-vm:8428 \
  --vm-native-dst-addr=http://new-vm:8428 \
  --vm-concurrency=4 \         # 并发 worker 数，建议匹配 vCPU 数
  --vm-batch-size=100000 \     # 推荐 50k-500k
  --vm-extra-label=migrated=true   # 为所有迁移数据追加标签
```

---

## 七、备份与恢复

### 7.1 vmbackup / vmrestore

**vmbackup**：增量/全量备份到对象存储（S3、GCS、Azure Blob、本地目录）

```bash
# 增量备份（仅备份上次以来变化的数据）
vmbackup -storageDataPath=/data -snapshot.createURL=http://vm:8428/snapshot/create \
         -dst=s3://bucket/backup
```

**vmrestore**：从备份恢复

```bash
vmrestore -src=s3://bucket/backup -storageDataPath=/data
```

### 7.2 vmbackupmanager（企业版）

自动化备份策略管理：
- 按小时/天/周/月自动备份
- 自动清理过期备份
- 备份任务状态监控

---

## 八、智能分析

### 8.1 vmanomaly（异常检测）

**定位**：基于 ML 的时序数据异常检测引擎。

**工作方式**：
- 定期从 VictoriaMetrics 读取指标
- 使用内置 ML 模型（ARIMA、Z-score、Holt-Winters 等）检测异常
- 将异常评分和预测边界写回 VictoriaMetrics（可供 vmalert 告警）

**典型用例**：
- 检测流量/延迟的突变（无需手动设阈值）
- 识别周期性异常（区分正常业务峰值和真实故障）
- 预测资源使用趋势

---

## 九、可视化与查询工具

| 工具 | 适用场景 |
|------|---------|
| **Grafana** | 生产级可视化，VM 提供官方数据源插件 |
| **vmui** | 内置 Web UI，含基数分析器、查询追踪、指标探索 |
| **vlogscli** | 命令行交互式查询 VictoriaLogs |
| **Jaeger UI** | VictoriaTraces 的链路追踪可视化 |
| **Perses** | 轻量级替代 Grafana |

---

## 十、Kubernetes 部署支持

### 10.1 Kubernetes Operator

通过 CRD 管理所有 VM 组件生命周期：

| CRD | 对应组件 |
|-----|---------|
| `VMSingle` | VictoriaMetrics 单节点 |
| `VMCluster` | VictoriaMetrics 集群（vminsert/vmselect/vmstorage） |
| `VLSingle` | VictoriaLogs 单节点 |
| `VLCluster` | VictoriaLogs 集群 |
| `VMAgent` | vmagent |
| `VMAlert` | vmalert |
| `VMAuth` | vmauth |
| `VMAlertmanager` | Alertmanager |

### 10.2 Helm Charts

覆盖全部组件：
- `victoria-metrics-single`
- `victoria-metrics-cluster`
- `victoria-logs-single`
- `victoria-logs-cluster`
- `victoria-metrics-k8s-stack`（一键部署完整监控栈）

---

## 十一、查询语言

| 语言 | 适用数据 | 特点 |
|------|---------|------|
| **MetricsQL** | 时序指标 | PromQL 超集，扩展更多聚合/分析函数 |
| **LogsQL** | 日志 | 支持全文检索、字段过滤、管道操作（pipe）、统计分析 |
| **Jaeger Query API** | 链路追踪 | 标准 Jaeger 协议，兼容所有 Jaeger 生态工具 |

---

## 十二、组件选型速查

| 需求 | 推荐组件 |
|------|---------|
| 中小规模指标存储（<1亿活跃时序） | VictoriaMetrics Single |
| 大规模/多租户指标存储 | VictoriaMetrics Cluster |
| 替代 Prometheus 采集 | vmagent |
| 日志存储（替代 ES/Loki） | VictoriaLogs |
| 链路追踪（替代 Jaeger/Tempo） | VictoriaTraces |
| 告警规则执行 | vmalert + Alertmanager |
| 多租户访问控制 | vmauth |
| 多租户速率限制（企业） | vmgateway |
| 数据备份 | vmbackup + vmrestore |
| 数据迁移（从 Prometheus/Influx/Thanos 等） | vmctl |
| 异常检测 | vmanomaly |
| K8s 一键部署 | Operator 或 Helm `victoria-metrics-k8s-stack` |

---

## 十三、典型完整部署架构（生产）

```
┌─────────────────────────────────────────────────────┐
│  采集层                                               │
│  vmagent（集群分片）× N  +  vlagent × N              │
└──────────────────┬──────────────────┬───────────────┘
                   │                  │
               vmauth（统一入口，认证 + 租户注入）
               /        |        \        \
    vminsert×2  vlinsert×2  vtinsert×2  vmalert×2
         |            |            |         |
    vmstorage×3  vlstorage×3  vtstorage×3  Alertmanager集群
         |            |            |
    vmselect×2  vlselect×2  vtselect×2
               \        |        /
               vmauth（查询入口，负载均衡）
                        |
                    Grafana
                        |
              ┌─────────┴──────────┐
         指标 Dashboard        日志/Traces 探索

         vmbackup（定时备份到 S3）
         vmanomaly（异常检测写回指标）
```

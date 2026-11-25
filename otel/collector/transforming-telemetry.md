# 遥测数据变换（Transforming Telemetry）

> 原文: https://opentelemetry.io/docs/collector/transforming-telemetry/

OpenTelemetry Collector 是在将数据转发到目标系统之前对其进行转换的理想场所——通常用于数据质量、治理、成本控制和安全目的。来自 [Collector Contrib 仓库](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor) 的处理器（Processors）可以处理跨指标（metrics）、链路追踪（traces）和日志（logs）的数十种转换类型。

> **注意：** 处理器的配置，尤其是高级转换，可能对 Collector 的性能产生显著影响。

---

## 目录

1. [过滤处理器（Filter Processor）](#过滤处理器filter-processor)
2. [属性处理器（Attributes Processor）](#属性处理器attributes-processor)
3. [资源处理器（Resource Processor）](#资源处理器resource-processor)
4. [指标转换处理器（Metrics Transform Processor）](#指标转换处理器metrics-transform-processor)
5. [资源检测处理器（Resource Detection Processor）](#资源检测处理器resource-detection-processor)
6. [K8s 属性处理器（K8s Attributes Processor）](#k8s-属性处理器k8s-attributes-processor)
7. [转换处理器（Transform Processor）](#转换处理器transform-processor)
8. [OpenTelemetry 转换语言（OTTL）](#opentelemetry-转换语言ottl)
9. [性能注意事项](#性能注意事项)

---

## 过滤处理器（Filter Processor）

**稳定性：** alpha（traces、metrics、logs）

过滤处理器利用 OTTL（OpenTelemetry 转换语言）创建条件，决定何时丢弃遥测数据。**如果满足任意条件，则丢弃该遥测数据（各条件之间为 OR 关系）。**

### 核心机制

过滤处理器在管道的早期阶段对遥测数据进行评估并丢弃匹配项，在下游处理器消耗资源之前完成过滤。

### 信号上下文（Signal Contexts） 

每种信号类型有其专属的条件键和可用上下文：

| 信号类型 | 条件键 | 可用上下文 |
|---------|--------|----------|
| 链路追踪 | `trace_conditions` | resource, scope, span, spanevent |
| 指标 | `metric_conditions` | resource, scope, metric, datapoint |
| 日志 | `log_conditions` | resource, scope, log |
| 性能分析 | `profile_conditions` | resource, scope, profile |

评估按层次进行（例如：resource → scope → metric → datapoint）。若高层次项被丢弃，则跳过其子层次的条件评估。

### 错误模式（Error Modes）

| 模式 | 行为 |
|------|------|
| `ignore` | 记录错误并继续（默认值） |
| `silent` | 静默跳过错误 |
| `propagate` | 向上传递错误，丢弃载荷 |

### 基础配置示例

```yaml
processors:
  filter:
    error_mode: ignore
    trace_conditions:
      - 'span.attributes["http.target"] == "/healthz"'
    metric_conditions:
      - 'IsMatch(metric.name, "^go_.*")'
    log_conditions:
      - 'log.severity_number < SEVERITY_NUMBER_WARN'
```

### 仅允许特定服务（白名单模式）

```yaml
processors:
  filter:
    error_mode: ignore
    trace_conditions:
      - 'resource.attributes["service.name"] != "app1" and resource.attributes["service.name"] != "app2"'
```

任何满足此条件的 span 都会被丢弃——即仅保留来自 `app1` 和 `app2` 的数据。

### 丢弃慢速非错误 span

```yaml
processors:
  filter:
    error_mode: ignore
    trace_conditions:
      - '(span.end_time - span.start_time) < Duration("1s") and span.status.code != STATUS_CODE_ERROR'
```

### 按 HTTP 方法过滤

```yaml
processors:
  filter:
    error_mode: ignore
    trace_conditions:
      - 'span.attributes["http.request.method"] != nil'
```

### 过滤日志严重级别

```yaml
processors:
  filter:
    error_mode: ignore
    log_conditions:
      - IsMatch(log.body, ".*password.*")
      - log.severity_number < SEVERITY_NUMBER_WARN
```

### 指标专用函数

- `HasAttrKeyOnDatapoint(key)` — 若任意数据点上存在该键则返回 true
- `HasAttrOnDatapoint(key, value)` — 若任意数据点上存在该键值对则返回 true

### 高级配置（带上下文组）

高级配置支持指定 `context`、每组 `error_mode` 和显式 `conditions` 列表：

```yaml
processors:
  filter:
    error_mode: ignore
    trace_conditions:
      - context: span
        error_mode: propagate
        conditions:
          - 'span.attributes["http.target"] == "/healthz"'
          - 'span.attributes["http.target"] == "/ready"'
```

### 上下文推断（Context Inference）

处理器可根据路径前缀自动推断正确的 OTTL 上下文（如 `span.`、`spanevent.`）。若混用不兼容的上下文（如 `IsRootSpan()` 与 `spanevent.name`），需拆分为独立的条件组。

### 命名处理器实例

可为不同环境配置独立的过滤器实例：

```yaml
processors:
  filter/prod:
    error_mode: ignore
    trace_conditions:
      - 'resource.attributes["env"] != "production"'
  filter/staging:
    error_mode: ignore
    trace_conditions:
      - 'resource.attributes["env"] != "staging"'
```

### 常见陷阱

- 使用 `span.attributes["service.name"]` 而非正确的 `resource.attributes["service.name"]`
- 比较中的类型不匹配（字符串 `"200"` vs 整数 `200`）

### 监控过滤效果

通过以下指标计算丢弃率：

```
drop_rate = (incoming - outgoing) / incoming
```

使用 `otelcol_processor_incoming_items` 和 `otelcol_processor_outgoing_items` 指标。

---

## 属性处理器（Attributes Processor）

**稳定性：** beta（traces、metrics、logs）

属性处理器通过有序的操作列表修改 span、日志和指标的属性。

### 支持的操作

| 操作 | 说明 |
|------|------|
| `insert` | 仅在键不存在时添加键 |
| `update` | 仅在键已存在时修改 |
| `upsert` | 无论键是否存在都插入或更新 |
| `delete` | 删除键；支持 `pattern`（正则表达式）代替 `key` |
| `hash` | 对属性值进行 SHA1 哈希处理；也支持 `pattern` |
| `extract` | 使用命名正则表达式对键值应用模式，将子匹配写入新键 |
| `convert` | 将值强制转换为 `int`、`double` 或 `string` |

### 值来源（Value Sources）

每个操作（insert/update/upsert）需要以下之一：

- `value` — 字面量值
- `from_attribute` — 从另一个属性复制
- `from_context` — 从传输元数据拉取（gRPC/HTTP 头部使用 `metadata.` 前缀、认证信息使用 `auth.` 前缀，或 `client.address`）
- `default_value` — 当主来源无值时的回退值

### 包含/排除过滤（Include/Exclude Filtering）

过滤器控制处理器作用于哪些遥测记录。`include` 在 `exclude` 之前评估。每个过滤器需要 `match_type`（`strict` 或 `regexp`）以及至少一个选择器：

| 信号 | 有效选择器 |
|------|----------|
| Spans | `services`, `span_names`, `span_kinds`, `attributes`, `resources`, `libraries` |
| Logs | `log_bodies`, `log_severity_texts`, `log_severity_number`, `attributes`, `resources`, `libraries` |
| Metrics | `metric_names`, `resources` |

正则表达式匹配可通过 `cacheenabled` 和 `cachemaxnumentries` 启用 LRU 缓存。

### 配置示例

为所有 span 添加 `account_id` 字段：

```yaml
processors:
  attributes:
    actions:
      - key: account_id
        value: "2245"
        action: insert
```

从另一属性复制并删除原属性：

```yaml
processors:
  attributes:
    actions:
      - key: http.status
        from_attribute: http.status_code
        action: insert
      - key: http.status_code
        action: delete
```

对敏感属性进行哈希处理：

```yaml
processors:
  attributes:
    actions:
      - key: user.email
        action: hash
```

使用正则提取属性：

```yaml
processors:
  attributes:
    actions:
      - key: http.url
        pattern: ^(?P<http_scheme>https?)://(?P<http_host>[^/]+)(?P<http_path>.*)$
        action: extract
```

仅对特定服务应用（使用 include 过滤）：

```yaml
processors:
  attributes/only_app1:
    include:
      match_type: strict
      services:
        - app1
    actions:
      - key: env
        value: production
        action: insert
```

### 警告

修改现有数据点属性可能导致"身份冲突"，因为处理器不执行重新聚合。添加新属性是安全的。

---

## 资源处理器（Resource Processor）

**稳定性：** beta（traces、metrics、logs）；development（profiles）

资源处理器对遥测数据的资源属性（resource attributes）应用变更，是处理基础设施元数据（如 Kubernetes 集群名称）的首选工具。

### 支持的操作

- `INSERT` — 仅在键不存在时添加键值
- `UPDATE` — 修改已存在的键
- `UPSERT` — 根据键是否存在决定插入或更新
- `DELETE` — 删除属性
- `HASH` — 将值替换为其 SHA-256 哈希
- `EXTRACT` — 通过正则提取值

### 配置字段

每个操作条目支持：
- `key` — 目标属性名称
- `value` — 要设置的字面量值
- `from_attribute` — 从另一属性复制
- `from_context` — 从管道上下文拉取
- `default_value` — 当主来源不可用时的回退值
- `action` — 上述操作之一

### 配置示例

添加云区域属性（带默认值）：

```yaml
processors:
  resource:
    attributes:
      - key: region
        from_attribute: cloud.region
        default_value: "us-east-1"
        action: insert
```

添加 Kubernetes 集群名称：

```yaml
processors:
  resource:
    attributes:
      - key: k8s.cluster.name
        value: "prod-cluster-01"
        action: upsert
```

删除敏感资源属性：

```yaml
processors:
  resource:
    attributes:
      - key: host.ip
        action: delete
```

---

## 指标转换处理器（Metrics Transform Processor）

**稳定性：** beta（metrics）

指标转换处理器用于重命名指标、操作标签键/值、缩放数据点以及跨标签集聚合——所有操作在单个批次内完成。

> **注意：** 它不在批次之间执行聚合，因此不适用于跨来源聚合。

### 支持的操作

| 操作 | 说明 |
|------|------|
| 重命名指标 | 更改指标名称 |
| 添加标签 | 在所有数据点上注入新标签/值 |
| 重命名标签键 | 更改标签的键名 |
| 重命名标签值 | 将旧值映射到新值 |
| 删除数据点 | 丢弃匹配标签值的数据点 |
| 切换数据类型 | 在 int 和 double 之间切换 |
| 缩放值 | 将值乘以标量 |
| 跨标签集聚合 | 折叠为标签子集，聚合重复项 |
| 跨标签值聚合 | 将特定标签值合并为一个 |

### 操作类型（Action Types）

- `update` — 就地修改指标
- `insert` — 复制指标并对副本应用更改
- `combine` — 将多个匹配的指标合并为一个（删除原始指标）

### 完整配置结构

```yaml
processors:
  metrics_transform:
    transforms:
      - include: <metric_name>           # 名称或正则表达式模式
        match_type: {strict, regexp}
        experimental_match_labels: {<label>: <value>}
        action: {update, insert, combine}
        new_name: <new_metric_name>
        aggregation_type: {sum, mean, min, max, count, median}
        submatch_case: {lower, upper}
        operations:
          - action: {add_label, update_label, delete_label_value,
                     toggle_scalar_data_type, experimental_scale_value,
                     aggregate_labels, aggregate_label_values}
            label: <label>
            new_label: <new_label>
            new_value: <new_value>
            label_value: <label_value>
            label_set: [labels...]
            aggregated_values: [values...]
            aggregation_type: {sum, mean, min, max, count, median}
            experimental_scale: <scalar>
            value_actions:
              - value: <current_label_value>
                new_value: <new_label_value>
```

### 配置示例

重命名单个指标：

```yaml
processors:
  metrics_transform:
    transforms:
      - include: system.cpu.usage
        action: update
        new_name: system.cpu.usage_time
```

使用正则表达式批量重命名标签（跨所有指标）：

```yaml
processors:
  metrics_transform:
    transforms:
      - include: ^.*$
        match_type: regexp
        action: update
        operations:
          - action: update_label
            label: exported_job
            new_label: job
```

使用捕获组重命名（YAML 中用 `$$` 代替 `$`）：

```yaml
processors:
  metrics_transform:
    transforms:
      - include: ^system\.processor\.(.*)\.stat$
        match_type: regexp
        action: update
        new_name: system.processor.$${1}.stat_v2
```

缩放指标值（单位转换）：

```yaml
processors:
  metrics_transform:
    transforms:
      - include: system.memory.usage
        action: update
        operations:
          - action: experimental_scale_value
            experimental_scale: 0.000001  # bytes -> MB
```

跨标签集聚合（降低基数）：

```yaml
processors:
  metrics_transform:
    transforms:
      - include: http.server.duration
        action: update
        operations:
          - action: aggregate_labels
            label_set: [method, status_code]
            aggregation_type: sum
```

合并多个指标为一个：

```yaml
processors:
  metrics_transform:
    transforms:
      - include: ^http\.server\.(request|response)\.size$
        match_type: regexp
        action: combine
        new_name: http.server.payload_size
        aggregation_type: sum
```

### 特殊行为

- 正则表达式 `include` 模式支持捕获组；在 YAML 中使用 `$$` 代替 `$`（如 `new_name: system.processor.$${1}.stat`）
- `new_value` 中的特殊标记 `{{version}}` 会被替换为运行中的 Collector 版本
- 对于 `combine`，`new_name` 和 `aggregation_type` 为必填项
- `aggregate_labels` 和 `aggregate_label_values` 对直方图和指数直方图类型仅支持 `sum`

### 与属性处理器的对比

- **属性处理器**：适合仅需属性操作的场景（删除、哈希、提取）
- **指标转换处理器**：适用于重命名指标、删除数据点、切换数据类型、缩放值以及跨标签聚合

---

## 资源检测处理器（Resource Detection Processor）

资源检测处理器通过可配置的检测器自动丰富遥测数据的基础设施上下文（云/主机元数据）。

### 支持的检测器

| 检测器 | 拉取的元数据 |
|--------|------------|
| `env` | 从环境变量读取 |
| `system` | 主机名、操作系统类型等系统信息 |
| `gcp` | Google Cloud Platform 元数据（项目、区域、实例等） |
| `ec2` | AWS EC2 实例元数据 |
| `azure` | Azure 实例元数据 |
| `docker` | Docker 容器元数据 |
| `heroku` | Heroku dyno 元数据 |

### 配置示例

基础配置（检测云/主机信息）：

```yaml
processors:
  resourcedetection:
    detectors: [env, system]
    timeout: 5s
    override: false
```

多云环境配置：

```yaml
processors:
  resourcedetection:
    detectors: [env, gcp, ec2, azure, system]
    timeout: 10s
    override: true
    system:
      hostname_sources: [os, dns]
    ec2:
      tags:
        - ^team$
        - ^project$
```

---

## K8s 属性处理器（K8s Attributes Processor）

K8s 属性处理器通过 Kubernetes API 丰富遥测数据的 Pod、节点和工作负载元数据。

> **重要：** 该处理器需要对特定 Kubernetes API 的 RBAC 读取权限。

### 自动添加的元数据

- Pod 名称、UID、IP 地址
- 节点名称
- 命名空间
- 部署名称
- DaemonSet、ReplicaSet、StatefulSet 名称
- Job、CronJob 名称
- 容器名称、镜像名称和标签

### 最小配置（使用默认值）

```yaml
processors:
  k8sattributes:
```

### 完整配置示例

```yaml
processors:
  k8sattributes:
    auth_type: serviceAccount
    passthrough: false
    filter:
      node_from_env_var: KUBE_NODE_NAME
    extract:
      metadata:
        - k8s.pod.name
        - k8s.pod.uid
        - k8s.deployment.name
        - k8s.namespace.name
        - k8s.node.name
        - k8s.pod.start_time
      annotations:
        - tag_name: a1
          key: annotation-one
          from: pod
      labels:
        - tag_name: l1
          key: label1
          from: pod
    pod_association:
      - sources:
          - from: resource_attribute
            name: k8s.pod.ip
      - sources:
          - from: resource_attribute
            name: k8s.pod.uid
      - sources:
          - from: connection
```

### 所需 RBAC 权限

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: otel-collector-k8s
rules:
  - apiGroups: [""]
    resources: ["pods", "namespaces", "nodes"]
    verbs: ["get", "watch", "list"]
  - apiGroups: ["apps"]
    resources: ["replicasets"]
    verbs: ["get", "list", "watch"]
  - apiGroups: ["batch"]
    resources: ["jobs"]
    verbs: ["get", "list", "watch"]
```

---

## 转换处理器（Transform Processor）

**稳定性：** beta（traces、metrics、logs）；development（profiles）

转换处理器是功能最强大的选项，支持基于 OTTL 对指标、日志和链路追踪进行高级转换。

### 配置结构

转换处理器支持两种配置风格：

**基础配置**（每种信号类型的扁平语句列表）：

```yaml
transform:
  error_mode: ignore
  trace_statements:
    - set(span.attributes["env"], "production")
  metric_statements:
    - convert_sum_to_gauge() where metric.name == "my.metric"
  log_statements:
    - set(log.severity_text, "FAIL") where log.body == "request failed"
```

**高级配置**（带可选 `error_mode` 和 `conditions` 的分组语句）：

```yaml
transform:
  error_mode: ignore
  metric_statements:
    - error_mode: propagate
      conditions:
        - metric.type == METRIC_DATA_TYPE_SUM
      statements:
        - set(metric.description, "Sum")
```

### 错误模式

| 模式 | 行为 |
|------|------|
| `ignore` | 记录错误并继续（推荐，当前默认值） |
| `silent` | 静默吞掉错误并继续 |
| `propagate` | 向上传递错误，丢弃载荷 |

默认值已通过特性门控 `processor.transform.defaultErrorModeIgnore`（当前 beta/已启用）更改为 `ignore`。

### 路径前缀（按信号类型）

| 信号 | 可用前缀 |
|------|---------|
| `trace_statements` | `resource`, `scope`, `span`, `spanevent` |
| `metric_statements` | `resource`, `scope`, `metric`, `datapoint`, `exemplar` |
| `log_statements` | `resource`, `scope`, `log` |
| `profile_statements` | `resource`, `scope`, `profile` |

### 上下文推断

处理器根据语句中的路径前缀自动推断要使用的 OTTL 上下文。不兼容的组合（如 `convert_sum_to_gauge()` 与 `datapoint.*` 路径）必须拆分为独立的高级配置组。

### 设置 Span 状态

```yaml
transform:
  error_mode: ignore
  trace_statements:
    - set(span.status.code, STATUS_CODE_OK) where span.attributes["http.request.status_code"] == 400
    - set(span.status.code, STATUS_CODE_ERROR) where span.attributes["http.response.status_code"] == 500
```

### 重命名属性（两种方式）

方式一：复制后删除：

```yaml
transform:
  trace_statements:
    - set(resource.attributes["namespace"], resource.attributes["k8s.namespace.name"])
    - delete_key(resource.attributes, "k8s.namespace.name")
```

方式二：正则表达式替换键名：

```yaml
transform:
  trace_statements:
    - replace_all_patterns(resource.attributes, "key", "k8s\\.namespace\\.name", "namespace")
```

### 解析 JSON 日志体

```yaml
transform:
  log_statements:
    - merge_maps(log.cache, ParseJSON(log.body), "upsert") where IsMatch(log.body, "^\\{")
    - set(log.attributes["attr1"], log.cache["attr1"])
    - set(log.attributes["request_id"], log.cache["request_id"])
```

### 从非结构化日志中提取严重级别

```yaml
transform:
  log_statements:
    - set(log.severity_number, SEVERITY_NUMBER_INFO) where IsMatch(log.body, "\\sINFO\\s")
    - set(log.severity_number, SEVERITY_NUMBER_WARN) where IsMatch(log.body, "\\sWARN\\s")
    - set(log.severity_number, SEVERITY_NUMBER_ERROR) where IsMatch(log.body, "\\sERROR\\s")
```

### 对 PII 属性进行哈希处理

```yaml
transform:
  trace_statements:
    - set(span.attributes["user.id"], SHA256(span.attributes["user.id"]))
  log_statements:
    - replace_pattern(log.body, "[a-zA-Z0-9._%+\\-]+@[a-zA-Z0-9.\\-]+\\.[a-zA-Z]{2,}", "***@***.***")
```

### 指标专用函数

| 函数 | 说明 |
|------|------|
| `convert_sum_to_gauge()` | 将 Sum 转换为 Gauge，保留数据点 |
| `convert_gauge_to_sum(aggregation_temporality, is_monotonic)` | 将 Gauge 转换为 Sum |
| `extract_count_metric(is_monotonic, [suffix])` | 从直方图/摘要计数创建新 Sum；默认后缀 `_count` |
| `extract_sum_metric(is_monotonic, [suffix])` | 从直方图/摘要求和创建新 Sum；默认后缀 `_sum` |
| `extract_percentile_metric(percentile, [suffix])` | 从直方图百分位数创建 Gauge（如 p50、p95）；显式直方图用线性插值，指数直方图用对数插值 |
| `convert_summary_count_val_to_sum(temporality, is_monotonic, [suffix])` | 将摘要计数值转换为 Sum |
| `convert_summary_sum_val_to_sum(temporality, is_monotonic, [suffix])` | 将摘要求和值转换为 Sum |
| `convert_summary_quantile_val_to_gauge([attributeKey], [suffix])` | 将摘要分位数值转换为 Gauge；默认属性键 `quantile`，默认后缀 `.quantiles` |
| `copy_metric([name], [description], [unit])` | 将指标副本追加到切片；始终使用 `where` 子句以避免无限循环 |
| `scale_metric(factor, [unit])` | 将所有数据点值乘以因子；支持 Gauge、Sum、Histogram、Summary |
| `aggregate_on_attributes(function, [attributes])` | 聚合数据点；省略 `attributes` 保留所有键，`[]` 删除所有，列表仅保留指定键；支持 sum/max/min/mean/median/count（直方图仅支持 `sum`） |
| `aggregate_on_attribute_value(function, attribute, values, newValue)` | 将共享特定属性值的数据点合并为一个 |
| `convert_exponential_histogram_to_histogram(distribution, ExplicitBounds)` | 分布选项：`upper`、`midpoint`、`uniform`、`random`；需要非空边界 |
| `merge_histogram_buckets(target_value, [method])` | 方法：`remove_explicit_bound`（默认）或 `limit_buckets` |

### 指标转换示例

将 Sum 转为 Gauge：

```yaml
transform:
  metric_statements:
    - convert_sum_to_gauge() where metric.name == "system.filesystem.usage"
```

提取直方图的 p95：

```yaml
transform:
  metric_statements:
    - extract_percentile_metric(95) where metric.name == "http.server.duration"
```

缩放指标值（字节转 MB）：

```yaml
transform:
  metric_statements:
    - scale_metric(0.000001, "MB") where metric.name == "system.memory.usage"
```

### 日志专用函数

| 函数 | 说明 |
|------|------|
| `ParseCEF(target)` | 解析通用事件格式（CEF）；返回含 `cef.version`、`cef.device_vendor`、`cef.extensions` 等的映射；可处理可选的 syslog 头部 |
| `ParseCLF(target, [format])` | 解析通用日志格式（CLF）；`format` 为 `"clf"`（默认）或 `"combined"`（添加 referer/user-agent）；返回 `clf.status`（int）、`clf.bytes`（int）、`clf.method` 等字段 |
| `ParseLEEF(target)` | 解析日志事件扩展格式（LEEF）1.0 和 2.0；返回 `leef.version`、`leef.vendor`、`leef.attributes` 等 |

解析 CEF 日志示例：

```yaml
transform:
  log_statements:
    - merge_maps(log.attributes, ParseCEF(log.body), "upsert")
```

### 链路追踪专用函数

| 函数 | 说明 |
|------|------|
| `set_semconv_span_name(semconvVersion, [originalSpanNameAttribute])` | 按 OTel 语义约定将 span 名称重写为低基数形式，支持 HTTP、RPC、消息传递和数据库 span；支持版本 1.37.0–1.40.0；对不匹配的 span 无操作 |

### 特性门控（Feature Gates）

| 特性门控 | 状态 | 说明 |
|---------|------|------|
| `processor.transform.defaultErrorModeIgnore` | beta（已启用） | 使 `ignore` 成为默认 `error_mode` |
| `transform.flatten.logs` | - | 启用 `flatten_data: true`，为每条日志记录提供资源/作用域的独立副本，然后重新分组；适用于在日志属性和资源属性之间移动数据的转换；有性能开销 |

### 调试

将 Collector 日志级别设置为 `debug` 可查看每条语句执行的详细跟踪，显示每条语句执行前后的完整 `TransformContext`：

```yaml
service:
  telemetry:
    logs:
      level: debug
```

---

## OpenTelemetry 转换语言（OTTL）

OTTL（OpenTelemetry Transformation Language）是内置于 OpenTelemetry Collector 的表达式语言，用于读取、修改和丢弃遥测数据。它为以下四个组件提供支持：

- 过滤处理器（filter processor）
- 转换处理器（transform processor）
- 尾部采样处理器（tail sampling processor）
- 路由连接器（routing connector）

### 语句结构

每条语句遵循以下模式：

```
function(arguments) where condition
```

`where` 子句是可选的。

**转换处理器**使用带有无前缀路径的上下文块：

```yaml
context: span
statements:
  - set(status.code, STATUS_CODE_ERROR) where attributes["http.response.status_code"] == 500
```

**过滤处理器**省略上下文块，改用带前缀路径（`span.attributes[...]`、`log.severity_text` 等）。当条件评估为 true 时丢弃项目。

### 上下文（Contexts）

每条语句在特定作用域的上下文中运行。上下文之间完全隔离——不能从日志语句中读取 span 字段。

| 信号 | 可用上下文 |
|------|----------|
| 链路追踪 | `resource`, `scope`, `span`, `spanevent` |
| 指标 | `resource`, `scope`, `metric`, `datapoint`, `exemplar` |
| 日志 | `resource`, `scope`, `log` |
| 性能分析 | `resource`, `scope`, `profile` |

### 关键函数

**编辑器函数**（修改数据）：

| 函数 | 说明 |
|------|------|
| `set(target, value)` | 设置目标路径的值 |
| `delete_key(map, key)` | 从映射中删除指定键 |
| `delete_matching_keys(map, pattern)` | 删除匹配正则模式的所有键 |
| `keep_keys(map, keys...)` | 仅保留指定键 |
| `keep_matching_keys(map, pattern)` | 仅保留匹配正则模式的键 |
| `replace_pattern(target, pattern, replacement)` | 用正则表达式替换值 |
| `replace_match(target, pattern, replacement)` | 用 glob 模式替换值 |
| `replace_all_patterns(map, mode, pattern, replacement)` | 对映射中所有键或值应用正则替换；`mode` 为 `"key"` 或 `"value"` |
| `replace_all_matches(map, mode, pattern, replacement)` | 对映射中所有键或值应用 glob 替换 |
| `truncate_all(map, limit)` | 将映射中所有字符串值截断到指定长度 |
| `merge_maps(target, source, strategy)` | 合并两个映射；策略：`insert`、`update`、`upsert` |
| `limit(map, limit, keep)` | 将映射键数量限制到指定值 |

**转换器函数**（返回条件或参数中使用的值）：

| 函数 | 说明 |
|------|------|
| `IsMatch(target, pattern)` | 正则匹配检查 |
| `HasPrefix(value, prefix)` | 前缀检查 |
| `HasSuffix(value, suffix)` | 后缀检查 |
| `Int(value)` | 转换为整数 |
| `Double(value)` | 转换为浮点数 |
| `String(value)` | 转换为字符串 |
| `Concat(values..., delimiter)` | 连接多个值 |
| `Split(value, delimiter)` | 按分隔符拆分字符串为切片 |
| `SHA256(value)` | 计算 SHA256 哈希 |
| `ParseJSON(value)` | 解析 JSON 字符串为映射 |
| `Duration(value)` | 将字符串解析为 Duration（如 `"1s"`、`"100ms"`） |
| `IsRootSpan()` | 检查是否为根 span |
| `Now()` | 返回当前时间 |

### OTTL 常用模式

丢弃健康检查 span：

```yaml
filter:
  trace_conditions:
    - 'span.attributes["http.target"] == "/health"'
    - 'span.attributes["http.target"] == "/ready"'
    - 'span.attributes["http.target"] == "/metrics"'
```

对 PII 属性进行哈希处理：

```yaml
transform:
  trace_statements:
    - set(span.attributes["user.id"], SHA256(span.attributes["user.id"]))
```

清除日志体中的邮箱：

```yaml
transform:
  log_statements:
    - replace_pattern(log.body, "[a-zA-Z0-9._%+\\-]+@[a-zA-Z0-9.\\-]+\\.[a-zA-Z]{2,}", "***@***.***")
```

重命名指标：

```yaml
transform:
  metric_statements:
    - set(metric.name, "http.server.latency") where metric.name == "http_server_duration"
```

丢弃 DEBUG 日志：

```yaml
filter:
  log_conditions:
    - IsMatch(log.severity_text, "(?i)DEBUG")
```

根据 span 持续时间动态标注：

```yaml
transform:
  trace_statements:
    - set(span.attributes["performance.category"], "slow") where (span.end_time - span.start_time) > Duration("1s")
    - set(span.attributes["performance.category"], "fast") where (span.end_time - span.start_time) <= Duration("1s")
```

仅保留特定属性（删除其余所有属性）：

```yaml
transform:
  trace_statements:
    - keep_matching_keys(span.attributes, "^(http\\.|rpc\\.|db\\.)")
```

### Lambda 表达式（实验性，v0.157.0+）

在 OpenTelemetry Collector Contrib v0.157.0 中，OTTL 新增了 Lambda 表达式支持，允许将内联匿名函数传递给高阶集合函数。

**语法格式：**

```
(params) => expression
```

例如：`(k, v) => HasPrefix(k, "http.")`

**启用方式：**

```
--feature-gates=ottl.functions.enableLambda
```

**新增函数（均标记为实验性）：**

| 函数 | 说明 |
|------|------|
| `Filter(collection, lambda)` | 对切片或映射的每个元素进行过滤 |
| `MapEach(collection, lambda)` | 对集合的每个元素进行转换 |
| `MapKeys(map, lambda)` | 对映射的所有键进行规范化（如转为 snake_case） |
| `Any(collection, lambda)` | 对集合评估谓词，若任意元素满足则返回 true |
| `All(collection, lambda)` | 对集合评估谓词，若所有元素满足则返回 true |
| `Find(collection, lambda, [transform])` | 返回第一个匹配元素，可选第二个 lambda 在返回前转换结果 |
| `Reduce(collection, initial, lambda)` | 将集合折叠为单一值，适用于求和或连接字符串 |
| `When(condition, true_val, false_val)` | 内联条件表达式，根据 thunk 在两个值之间选择 |

**Lambda 函数组合示例**（隔离 PII 属性并哈希）：

```yaml
transform:
  trace_statements:
    - >
      merge_maps(
        span.attributes,
        MapEach(
          Filter(span.attributes, (k, v) => IsMatch(k, "^user\\.")),
          (k, v) => SHA256(v)
        ),
        "upsert"
      )
```

根据 span 持续时间动态标注（使用 When）：

```yaml
transform:
  trace_statements:
    - set(span.attributes["speed"], When((span.end_time - span.start_time) > Duration("1s"), "slow", "fast"))
```

### 注意事项

- 高吞吐量管道上的大量正则表达式操作会增加 CPU 开销
- 默认 `error_mode` 行为在处理器之间有所不同——若希望类型不匹配作为管道错误浮现，请设置 `error_mode: propagate`

---

## 性能注意事项

> "处理器的配置，尤其是高级转换，可能对 Collector 性能产生显著影响。"

### 性能优化建议

1. **尽早过滤**：将过滤处理器放在管道的最前端，在下游处理器消耗资源之前丢弃不需要的数据。

2. **优先使用简单比较**：简单的等值检查速度最快，复杂的正则表达式有更多开销。

   ```yaml
   # 快速
   - 'resource.attributes["service.name"] == "my-service"'
   
   # 较慢
   - 'IsMatch(resource.attributes["service.name"], "^my-service.*")'
   ```

3. **为重复使用的正则启用缓存**：

   ```yaml
   processors:
     attributes:
       include:
         match_type: regexp
         cacheenabled: true
         cachemaxnumentries: 100
   ```

4. **合理安排处理器顺序**：在管道中合理排列处理器。通常建议顺序：`filter` → `k8sattributes` → `resourcedetection` → `transform` → `batch`。

   ```yaml
   service:
     pipelines:
       traces:
         receivers: [otlp]
         processors: [filter, k8sattributes, resourcedetection, transform, batch]
         exporters: [otlp]
   ```

5. **监控处理器指标**：通过内置指标监控处理器性能。

   ```yaml
   service:
     telemetry:
       metrics:
         level: detailed
   ```

   关键指标：
   - `otelcol_processor_incoming_items` — 进入处理器的遥测项数
   - `otelcol_processor_outgoing_items` — 离开处理器的遥测项数
   - `otelcol_processor_dropped_items` — 被丢弃的遥测项数

---

## 完整管道配置示例

以下是一个综合示例，展示如何在生产 Kubernetes 环境中使用多个转换处理器：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

processors:
  # 1. 过滤噪音和健康检查
  filter/drop_noise:
    error_mode: ignore
    trace_conditions:
      - 'span.attributes["http.target"] == "/health"'
      - 'span.attributes["http.target"] == "/ready"'
      - 'span.attributes["http.target"] == "/metrics"'
    log_conditions:
      - 'log.severity_number < SEVERITY_NUMBER_WARN'

  # 2. 添加 K8s 元数据
  k8sattributes:
    auth_type: serviceAccount
    extract:
      metadata:
        - k8s.pod.name
        - k8s.namespace.name
        - k8s.deployment.name
        - k8s.node.name

  # 3. 检测云/主机资源
  resourcedetection:
    detectors: [env, system]
    timeout: 5s

  # 4. 对 PII 进行脱敏处理
  transform/pii:
    error_mode: ignore
    trace_statements:
      - set(span.attributes["user.id"], SHA256(span.attributes["user.id"]))
      - replace_pattern(span.attributes["http.url"], "token=[^&]+", "token=***")
    log_statements:
      - replace_pattern(log.body, "[a-zA-Z0-9._%+\\-]+@[a-zA-Z0-9.\\-]+\\.[a-zA-Z]{2,}", "***@***.***")

  # 5. 设置语义约定的 span 状态
  transform/semconv:
    error_mode: ignore
    trace_statements:
      - set(span.status.code, STATUS_CODE_ERROR) where span.attributes["http.response.status_code"] >= 500
      - set(span.status.code, STATUS_CODE_OK) where span.attributes["http.response.status_code"] < 500

  # 6. 指标转换
  metrics_transform:
    transforms:
      - include: ^.*$
        match_type: regexp
        action: update
        operations:
          - action: update_label
            label: exported_job
            new_label: job

  # 7. 批处理（总是放在最后）
  batch:
    send_batch_size: 10000
    timeout: 10s

exporters:
  otlp:
    endpoint: "otel-collector:4317"
    tls:
      insecure: false

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors:
        - filter/drop_noise
        - k8sattributes
        - resourcedetection
        - transform/pii
        - transform/semconv
        - batch
      exporters: [otlp]

    metrics:
      receivers: [otlp]
      processors:
        - k8sattributes
        - resourcedetection
        - metrics_transform
        - batch
      exporters: [otlp]

    logs:
      receivers: [otlp]
      processors:
        - filter/drop_noise
        - k8sattributes
        - resourcedetection
        - transform/pii
        - batch
      exporters: [otlp]
```

---

## 参考资料

- [OpenTelemetry Collector Contrib 仓库](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor)
- [Filter Processor README](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/processor/filterprocessor/README.md)
- [Transform Processor README](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/processor/transformprocessor/README.md)
- [Attributes Processor README](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/processor/attributesprocessor/README.md)
- [Resource Processor README](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/processor/resourceprocessor/README.md)
- [Metrics Transform Processor README](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/processor/metricstransformprocessor/README.md)
- [K8s Attributes Processor README](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/processor/k8sattributesprocessor/README.md)
- [Resource Detection Processor README](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/processor/resourcedetectionprocessor/README.md)
- [OTTL 文档](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/pkg/ottl/README.md)
- [Lambda 函数发布公告](https://opentelemetry.io/blog/2026/lambda-powered-function-land-in-ottl/)
- [OTTL 上下文推断进入 Filter Processor](https://opentelemetry.io/blog/2026/ottl-context-inference-come-to-filterprocessor/)


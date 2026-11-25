# Operations Configuration

Envoy 的运行时操作配置涵盖三个核心机制：运行时配置（Runtime）、过载管理器（Overload Manager）和配置验证（Config Validation）。这些机制共同确保 Envoy 在生产环境中能够动态调整行为、防止资源耗尽并保证配置的正确性。运行时配置提供了无需重启即可修改参数的能力；过载管理器监控资源压力并触发保护性动作；配置验证则在配置生效前进行多层检查，防止错误配置导致服务中断。

## Runtime 运行时配置

### 虚拟文件系统与分层架构

Runtime 是一个多层虚拟文件系统，后面的层会覆盖前面的层。典型的分层运行时配置如下：

```yaml
layers:
- name: static_layer_0
  static_layer:
    health_check:
      min_interval: 5
- name: disk_layer_0
  disk_layer: { symlink_root: /srv/runtime/current, subdirectory: envoy }
- name: disk_layer_1
  disk_layer: { symlink_root: /srv/runtime/current, subdirectory: envoy_override, append_service_cluster: true }
- name: admin_layer_0
  admin_layer: {}
```

旧版（隐式）分层顺序为：
1. 静态 bootstrap 配置
2. 本地磁盘文件系统
3. 本地磁盘 `override_subdirectory`
4. Admin 控制台覆盖

运行时键中的每个 `.` 映射到目录层级。例如 `health_check.min_interval` 的路径为：

```
/srv/runtime/current/envoy/health_check/min_interval
```

保留关键字：`numerator`、`denominator` —— 不能出现在任何目录路径中。

### 集群特定子目录

当使用 `--service-cluster my-cluster` 启动时，Envoy 会首先检查覆盖路径：

```
/srv/runtime/current/envoy_override/my-cluster/health_check/min_interval
```

在分层运行时中，对任何磁盘层使用 `append_service_cluster: true` 可实现相同的专门化。

### 通过符号链接交换更新运行时

两步过程：复制包含所需更改的树，然后原子性地交换符号链接：

```bash
/srv/runtime:~$ ln -s /srv/runtime/v2 new && mv -Tf new current
```

为确保真正的原子性，应保持运行时目录不可变，并仅通过符号链接更改来编排更新。

### Runtime Discovery Service (RTDS)

运行时层可以通过标准 xDS 端点使用 `rtds_layer` 交付。每个层订阅一个 `Runtime` 类型的 xDS 资源（来自 `service/runtime/v3/rtds.proto`）。

### Admin 控制台

- 查看值：`/runtime`
- 修改/添加值：`/runtime_modify`
- 通过 `/runtime_modify` 的更改"实际上是立即生效的" —— admin 接口必须得到适当保护
- 最多允许一个 admin 层。没有 admin 层时，变更性 admin 操作返回 503

### 原子性

快照在以下情况下重新生成：
- 检测到符号链接根目录下的文件移动，或根目录本身发生变化
- 添加或修改 admin 控制台覆盖

所有层都按快照进行评估；有错误的层将从有效集合中排除。

共享相同符号链接根的磁盘层每次文件移动仅触发一次刷新。重叠（但不完全相同）的符号链接路径可能导致多次重新加载。

### Protobuf / JSON 表示

Runtime 映射到 `google.protobuf.Struct`，规则如下：
- 点分隔符 → 树边
- 标量叶节点（int、string、bool、double）使用原生 JSON 类型
- `FractionalPercent` 使用规范的 proto3 JSON 编码
- 从 double 解析的整数值向下取整

YAML 示例：

```yaml
health_check:
  min_interval: 5
```

### 注释

以 `#` 开头的行被视为注释。适用于记录值或为将来部署保留占位符文件。

### 已弃用功能覆盖

三个弃用阶段：默认警告 → 默认失败 → 代码移除。

- 阶段 2（`disallowed_by_default`）：通过在运行时配置中将 `envoy.deprecated_features:Full.Field.Name` 设置为 `true` 来覆盖
- 一次性覆盖所有已弃用字段：将 `envoy.features.enable_all_deprecated_feature` 设置为 `true`（强烈不推荐）
- 在警告阶段主动捕获已弃用的使用：启用 `envoy.features.fail_on_any_deprecated_feature`

**注意：** 1.14.1 之前的 Envoy 版本无法从整数解析运行时布尔值 —— `"0"` 不会注册为 `false`。

### 统计信息（runtime. 命名空间）

| 名称 | 类型 | 描述 |
|---|---|---|
| `admin_overrides_active` | Gauge | 如果有任何 admin 覆盖处于活动状态则为 1 |
| `deprecated_feature_use` | Counter | 已弃用功能使用总次数 |
| `deprecated_feature_seen_since_process_start` | Gauge | 自启动以来的已弃用使用次数（不跨热重启传递）|
| `load_error` | Counter | 导致任何层错误的加载尝试 |
| `load_success` | Counter | 完全成功的加载尝试 |
| `num_keys` | Gauge | 当前加载的键数量 |
| `num_layers` | Gauge | 活动层数（无错误）|
| `override_dir_exists` | Counter | 使用了覆盖目录的加载 |
| `override_dir_not_exists` | Counter | 未使用覆盖目录的加载 |

## Overload Manager 过载管理器

### 概述

过载管理器在 Bootstrap 的 `overload_manager` 字段中配置。它监控资源压力并触发保护性动作，以防止 Envoy 不堪重负。

### 资源监控器

Envoy 使用其扩展框架实现资源监控器。内置监控器包括：

**固定堆（Fixed Heap）** (`envoy.resource_monitors.fixed_heap`)  
根据配置的最大值跟踪堆内存使用情况。

```yaml
resource_monitors:
  - name: "envoy.resource_monitors.fixed_heap"
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.resource_monitors.fixed_heap.v3.FixedHeapConfig
      max_heap_size_bytes: 2147483648
```

**Cgroup 内存** (`envoy.resource_monitors.cgroup_memory`)  
从 cgroup 子系统读取内存使用情况和限制，支持 v1 和 v2。将压力报告为当前使用量与限制的比率。如果配置了 `max_memory_bytes`，有效限制为该值与 cgroup 限制的最小值。当未设置 cgroup 限制时（v1 中显示为 `-1`，v2 中显示为 `"max"`），压力报告为 0。

```yaml
resource_monitors:
  - name: "envoy.resource_monitors.cgroup_memory"
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.resource_monitors.cgroup_memory.v3.CgroupMemoryConfig
      max_memory_bytes: 1073741824  # 1GB
```

**CPU 利用率** (`envoy.resource_monitors.cpu_utilization`)  
监控 CPU 使用情况。支持 `HOST`（默认）和 `CONTAINER` 模式（用于 K8s 环境）。

**全局下游连接数** (`envoy.resource_monitors.global_downstream_max_connections`)  
限制所有监听器的活动下游连接总数。不支持运行时更新。该限制应小于系统文件描述符限制的一半，以考虑上游连接和其他 fd 使用。

```yaml
resource_monitors:
  - name: "envoy.resource_monitors.global_downstream_max_connections"
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.resource_monitors.downstream_connections.v3.DownstreamConnectionsConfig
      max_active_downstream_connections: 1000
```

### 触发器（Triggers）

触发器将资源监控器连接到动作。两种类型：

| 类型 | 行为 |
|---|---|
| `threshold` | 当压力超过阈值时状态 = 1（饱和）；否则为 0 |
| `scaled` | 低于 `scaling_threshold` 时状态 = 0；在阈值之间线性缩放；达到或超过 `saturation_threshold` 时为 1 |

缩放公式：`(压力 - scaling_threshold) / (saturation_threshold - scaling_threshold)`

### 过载动作

| 名称 | 描述 |
|---|---|
| `envoy.overload_actions.stop_accepting_requests` | 立即向新请求返回 503 |
| `envoy.overload_actions.disable_http_keepalive` | 通过 GOAWAY 排空 HTTP/2 和 HTTP/3；为 HTTP/1 设置排空计时器 |
| `envoy.overload_actions.stop_accepting_connections` | 停止在所有监听器上接受新网络连接 |
| `envoy.overload_actions.reject_incoming_connections` | 拒绝连接而不读取任何数据 |
| `envoy.overload_actions.shrink_heap` | 定期将空闲堆内存释放给 OS |
| `envoy.overload_actions.reduce_timeouts` | 在压力下减少配置的超时持续时间 |
| `envoy.overload_actions.reset_high_memory_stream` | 重置内存消耗大的 HTTP/2 流 |
| `envoy.overload_actions.close_idle_http_connections` | 关闭空闲的 HTTP/3 QUIC 连接；饱和时忽略空闲计时器阈值 |

#### 缩减堆配置

可选的 `ShrinkHeapConfig` 参数：

| 参数 | 默认值 | 描述 |
|---|---|---|
| `timer_interval` | 10s | 检查是否应释放内存的频率 |
| `max_unfreed_memory_bytes` | 104857600 (100MB) | 释放前保留的最大未释放内存 |

```yaml
- name: "envoy.overload_actions.shrink_heap"
  typed_config:
    "@type": type.googleapis.com/envoy.config.overload.v3.ShrinkHeapConfig
    timer_interval: 5s
    max_unfreed_memory_bytes: 52428800
  triggers:
  - name: "envoy.resource_monitors.fixed_heap"
    threshold:
      value: 0.9
```

#### 减少超时

使用缩放触发器，使超时减少与资源压力成比例。最小值可以指定为绝对持续时间或配置最大值的缩放因子。

示例：`idle_timeout = 600s`，`min_timeout = 2s`，`scaling_threshold = 85%`，`saturation_threshold = 95%`，在 92% 堆使用率时：

`idle_timeout = 2s + (600s - 2s) × (95% - 92%) / (95% - 85%) = 181.4s`

使用 `min_scale: { value: 10 }` 代替意味着：`10% × 600s = 60s` 最小值。

```yaml
name: "envoy.overload_actions.reduce_timeouts"
triggers:
  - name: "envoy.resource_monitors.fixed_heap"
    scaled:
      scaling_threshold: 0.85
      saturation_threshold: 0.95
typed_config:
  "@type": type.googleapis.com/envoy.config.overload.v3.ScaleTimersOverloadActionConfig
  timer_scale_factors:
    - timer: HTTP_DOWNSTREAM_CONNECTION_IDLE
      min_timeout: 2s
```

#### 重置流

警告：目前仅适用于 HTTP/2。

需要在 `buffer_factory_config` 中设置 `minimum_account_to_track_power_of_two`。流被分类为 8 个 2 的幂次桶。值为 20 时，从 1MiB (2²⁰) 开始跟踪：

| 桶 | 内存范围 |
|---|---|
| 0 | [1MiB, 2MiB) |
| 1 | [2MiB, 4MiB) |
| ... | ... |
| 7 | ≥ 128MiB |

策略随着压力增加从最高桶向下重置。每个渐变 = `(saturation_threshold - scaling_threshold) / 8`。每次调用每个工作线程最多重置 50 个流（硬编码限制），以避免阻塞工作线程。

```yaml
buffer_factory_config:
  minimum_account_to_track_power_of_two: 20
actions:
  name: "envoy.overload_actions.reset_high_memory_stream"
  triggers:
    - name: "envoy.resource_monitors.fixed_heap"
      scaled:
        scaling_threshold: 0.85
        saturation_threshold: 0.95
```

### Load Shed Points 负载卸载点

Load Shed Points 在连接/流生命周期的特定节点进行检查 —— 充当决策树。它们对突发流量的响应比过载动作更具反应性。它们也更灵活，因为任何可以访问 Overload Manager 的扩展都可以注册自定义 Load Shed Point。

与过载动作的关键区别：过载动作可以卸载未主动处理的连接/流上的负载（例如，重置高内存流），而 Load Shed Points 在处理时刻起作用。

| 名称 | 描述 |
|---|---|
| `envoy.load_shed_points.tcp_listener_accept` | 在 Listener Filter Chain 创建之前拒绝新 TCP 连接 |
| `envoy.load_shed_points.http_connection_manager_decode_headers` | 在头部解析后、HTTP Filter Chain 实例化之前拒绝新 HTTP 流 |
| `envoy.load_shed_points.http1_server_abort_dispatch` | 在编解码器级别拒绝 HTTP/1；如果响应尚未开始则发送本地回复，然后关闭连接 |
| `envoy.load_shed_points.http2_server_go_away_on_dispatch` | 在 HTTP/2 编解码器处理期间发送 GOAWAY，排空连接 |
| `envoy.load_shed_points.hcm_ondata_creating_codec` | 在内存压力下接收数据时，在编解码器创建之前关闭连接 |
| `envoy.load_shed_points.http_downstream_filter_check` | 在路由器中创建上游请求之前发送本地回复，在 HTTP 解码器过滤器中可用 |
| `envoy.load_shed_points.connection_pool_new_connection` | 在压力下停止新的连接池连接；如果没有可用容量，下游请求失败 |
| `envoy.load_shed_points.http2_server_go_away_and_close_on_dispatch` | 发送 GOAWAY 并立即强制关闭 HTTP/2 连接。如果两者都触发，则优先于 `go_away_on_dispatch`。被描述为"破坏性的" —— 仅建议在非常高的阈值时使用 |

### CPU 降额保护

将 `stop_accepting_requests` 与 CPU 利用率监控器结合使用，可以在 CPU 饱和时廉价地拒绝请求，防止级联故障。比每个工作负载的请求速率限制更容易配置，因为它使用目标 CPU 百分比。

主机级配置：

```yaml
overload_manager:
  refresh_interval: 0.25s
  resource_monitors:
  - name: "envoy.resource_monitors.cpu_utilization"
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.resource_monitors.cpu_utilization.v3.CpuUtilizationConfig
  actions:
  - name: "envoy.overload_actions.stop_accepting_requests"
    triggers:
    - name: "envoy.resource_monitors.cpu_utilization"
      scaled:
        scaling_threshold: 0.80
        saturation_threshold: 0.95
```

### Kubernetes 负载卸载

在 K8s 中，Envoy 与节点资源共享，使用 `mode: CONTAINER` 可以基于容器的分配而非主机级指标进行基于 CPU 的负载卸载，避免影响同位工作负载。

```yaml
overload_manager:
  refresh_interval: 5s
  resource_monitors:
  - name: "envoy.resource_monitors.cpu_utilization"
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.resource_monitors.cpu_utilization.v3.CpuUtilizationConfig
      mode: CONTAINER
  actions:
  - name: "envoy.overload_actions.stop_accepting_requests"
    triggers:
    - name: "envoy.resource_monitors.cpu_utilization"
      scaled:
        scaling_threshold: 0.80
        saturation_threshold: 0.95
```

### 连接限制注意事项

- 每监听器限制和全局限制可以同时配置并独立执行
- 监听器可以通过 `Listener.ignore_global_conn_limit = true` 选择退出全局限制（连接仍计入全局总数）
- Admin 监听器可以通过 `Admin.ignore_global_conn_limit` 选择退出
- 没有配置限制时，Envoy 会发出启动警告。将运行时键 `overload.global_downstream_max_connections` 设置为 ~2e9 可在不强制执行限制的情况下抑制警告（该键已弃用）

### 统计信息

**每个资源监控器** —— 根路径为 `overload.<name>.`：

| 统计 | 类型 | 描述 |
|---|---|---|
| `pressure` | Gauge | 当前资源压力百分比 |
| `failed_updates` | Counter | 压力更新尝试失败次数 |
| `skipped_updates` | Counter | 由于待处理更新而跳过的更新 |
| `refresh_interval_delay` | Histogram | 刷新循环之间的延迟延迟 |

**每个过载动作** —— 根路径为 `overload.<name>.`：

| 统计 | 类型 | 描述 |
|---|---|---|
| `active` | Gauge | 0 = 缩放中，1 = 饱和 |
| `scale_percent` | Gauge | 0–99 = 缩放中，100 = 饱和 |

**每个 Load Shed Point** —— 根路径为 `overload.<name>.`：

| 统计 | 类型 | 描述 |
|---|---|---|
| `scale_percent` | Gauge | 0–99 = 缩放中，100 = 饱和 |
| `shed_load_count` | Counter | 负载卸载事件总数 |

### 完整示例配置

在 92% 堆时排空 keepalive，在 95% 堆时停止接受请求和新 TCP 连接：

```yaml
refresh_interval:
  seconds: 0
  nanos: 250000000
resource_monitors:
  - name: "envoy.resource_monitors.fixed_heap"
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.resource_monitors.fixed_heap.v3.FixedHeapConfig
      max_heap_size_bytes: 2147483648
actions:
  - name: "envoy.overload_actions.disable_http_keepalive"
    triggers:
      - name: "envoy.resource_monitors.fixed_heap"
        threshold:
          value: 0.92
  - name: "envoy.overload_actions.stop_accepting_requests"
    triggers:
      - name: "envoy.resource_monitors.fixed_heap"
        threshold:
          value: 0.95
loadshed_points:
  - name: "envoy.load_shed_points.tcp_listener_accept"
    triggers:
      - name: "envoy.resource_monitors.fixed_heap"
        threshold:
          value: 0.95
```

## Config Validation 配置验证

### 核心机制

Envoy 使用 xDS 协议进行动态配置。在接收到任何新配置时，它运行两层验证：

1. **字段级验证** —— 检查所有字段是否符合 protoc-gen-validate (PGV) 约束
2. **状态验证** —— 确保新配置维护正确的内部状态

如果任一检查失败，配置将通过 xDS 协议中定义的 ACK/NACK 机制被拒绝。

### 自定义配置验证器

除了内置检查之外，Envoy 支持用户定义的验证器用于基于 gRPC 的订阅。这使操作员能够编码业务规则 —— 例如，强制始终保持最小数量的集群。违反该阈值的配置更新将在生效前被拒绝。

自定义验证器通过 Envoy 的扩展框架实现。内置验证器在 `config/config_validators` API 参考中列出。

### 配置方法

要激活验证器，将其添加到相关 API 配置源的 `ApiConfigSource` 中的 `config_validators` 列表字段：

```yaml
# 概念结构 —— 参见 envoy-v3-api-field-config-core-v3-apiconfigsource-config-validators
api_config_source:
  config_validators:
    - name: envoy.config_validators.minimum_clusters
      typed_config: { ... }
```

### 关键要点

- 验证按 xDS 资源类型应用
- 拒绝使用标准 xDS ACK/NACK 流程 —— 先前的配置保持活动状态
- 只有基于 gRPC 的订阅支持自定义验证器（不支持基于 REST 的 xDS）
- 扩展必须在使用前通过 Envoy 的扩展框架注册

## 设计理念

这三个机制体现了 Envoy 的核心设计理念：

**Runtime 的设计目标**是提供零停机时间的配置变更能力。通过分层架构和符号链接交换机制，Envoy 可以在不重启进程的情况下原子性地更新参数。这对于生产环境中的金丝雀发布、A/B 测试和紧急参数调整至关重要。RTDS 的引入进一步将这种能力扩展到集中式配置管理场景。

**Overload Manager 的设计目标**是防止级联故障。在微服务架构中，单个服务的资源耗尽可能导致整个系统的雪崩效应。通过监控 CPU、内存和连接数等资源，并在达到阈值时触发保护性动作（如拒绝新请求、关闭空闲连接），Envoy 可以优雅地降级，而不是完全崩溃。缩放触发器的设计尤其巧妙：它不是简单的开关，而是根据压力程度线性调整响应强度，避免了硬阈值带来的突变行为。

**Config Validation 的设计目标**是确保配置的正确性。动态配置的灵活性带来了配置错误的风险。两层验证机制（字段约束验证和状态验证）在配置生效前就捕获错误，配合 xDS 的 ACK/NACK 机制，确保错误配置永远不会影响正在运行的实例。自定义验证器更进一步，允许用户根据业务逻辑定义配置规则，例如确保至少有 N 个健康的后端集群。

## 最佳实践

1. **Runtime 更新策略**：始终使用符号链接交换而非直接修改文件，以确保原子性。在生产环境中，应该将 runtime 目录视为不可变的，所有更新都通过创建新目录和交换符号链接完成。

2. **过载阈值设置**：使用 `scaled` 触发器而非 `threshold`，避免硬阈值带来的突变。典型的 `scaling_threshold` 应设置在 80-85%，`saturation_threshold` 设置在 95%，给系统足够的缓冲空间。

3. **监控选择**：在容器化环境（如 Kubernetes）中，优先使用 `CONTAINER` 模式的 CPU 监控和 cgroup 内存监控，而非主机级监控，以获得更准确的资源视图。

4. **配置验证**：对于关键的生产环境，应该实现自定义验证器来编码业务特定的配置规则，例如最小集群数量、必需的健康检查配置等。

5. **统计监控**：密切关注 `overload.<monitor>.pressure` 和 `overload.<action>.scale_percent` 指标，在压力持续处于高位时调整资源分配或流量路由策略。

## 相关主题

- **Bootstrap Configuration** —— Runtime 和 Overload Manager 都在 bootstrap 配置中初始化
- **xDS Protocol** —— RTDS 和 Config Validation 都基于 xDS 协议
- **Admin Interface** —— Runtime 的 admin 层通过 admin 接口进行操作
- **Resource Monitors Extensions** —— 自定义资源监控器的扩展机制
- **Health Checking** —— 过载管理器可以与健康检查配合，避免向过载实例发送流量
- **Circuit Breaking** —— 与过载管理器互补的另一种保护机制
- **Rate Limiting** —— 在应用层面限制请求速率，与过载管理器形成多层防护
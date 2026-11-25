# Administration Interface

Envoy 提供了一个本地管理接口，用于在运行时查询和修改服务器的各个方面。通过这个接口，你可以列出集群、监听器、证书、统计信息、运行时值，还可以执行一些破坏性操作，比如关闭服务器。管理接口是 Envoy 可观测性和运维能力的核心组成部分，但由于其强大的功能，必须谨慎配置以防止安全风险。

## 安全考虑

管理接口的安全性至关重要。它可以暴露私密数据（统计信息、集群名称、证书信息），并允许执行破坏性操作。**必须遵守以下安全要求**：

- **仅在安全网络中开放访问** - 不要将管理接口暴露到公网
- **访问管理接口的主机必须与不受信任的网络隔离** - 存在 CSRF（跨站请求伪造）风险
- **最佳实践是仅绑定到 localhost** - 使用 `127.0.0.1` 地址
- **使用 `allow_paths` 限制可访问的端点** - 仅开放必要的端点

所有变更操作都要求使用 HTTP POST 方法。如果对变更端点使用 GET 请求，将返回 HTTP 400 错误。

## 配置示例

```yaml
admin:
  address:
    socket_address:
      protocol: TCP
      address: 127.0.0.1
      port_value: 9901
  allow_paths:
    - exact: /ready
    - prefix: /stats
  profile_path: /tmp/envoy.prof
```

这个配置示例展示了管理接口的基本设置：
- 绑定到本地回环地址 `127.0.0.1` 的 9901 端口
- 使用 `allow_paths` 白名单机制，仅允许访问 `/ready` 端点和 `/stats` 前缀的所有端点
- 设置性能分析数据的输出路径

## 通用端点和导航

### 主页和帮助

- `GET /` - 返回 HTML 主页，包含所有可用选项的链接。可以通过编译选项 `--define=admin_html=disabled` 禁用
- `GET /help` - 返回纯文本表格，列出所有可用的端点选项
- `GET /server_info` - 返回 JSON 格式的服务器信息，包括版本、状态、运行时间、节点信息、命令行选项等
- `GET /ready` - 健康检查端点，当服务器健康时返回 `LIVE` 和 HTTP 200，否则返回 HTTP 503。适合用作 Kubernetes 的就绪探针

## 证书管理

- `GET /certs` - 返回所有已加载的 TLS 证书信息，包括文件名、序列号、主题备用名称（SANs）、距离过期的天数，输出格式为 JSON

这个端点对于监控证书过期时间非常有用，可以帮助运维人员提前更新即将过期的证书。

## 集群信息

Envoy 的集群管理器维护了所有上游集群及其主机的状态。管理接口提供了丰富的集群查询功能：

- `GET /clusters` - 返回所有集群管理器中的集群，包括发现的上游主机和每个主机的统计信息
- `GET /clusters?format=json` - 以 JSON 格式返回相同信息
- `GET /clusters?filter=regex` - 通过正则表达式过滤集群名称（默认部分匹配；使用 `^...$` 锚定以进行完全匹配）

### 每主机统计指标

每个上游主机都会暴露以下统计指标：

- `cx_total` - 总连接数
- `cx_active` - 活跃连接数
- `cx_connect_fail` - 连接失败次数
- `rq_total` - 总请求数
- `rq_timeout` - 请求超时次数
- `rq_success` - 成功请求数
- `rq_error` - 错误请求数
- `rq_active` - 活跃请求数
- `healthy` - 健康状态
- `weight` - 负载均衡权重
- `zone` - 可用区
- `canary` - 金丝雀标记
- `success_rate` - 成功率

### 主机健康状态

主机健康状态通过以下字符串标识：
- `/failed_active_hc` - 主动健康检查失败
- `/failed_eds_health` - EDS 健康状态失败
- `/failed_outlier_check` - 异常检测失败

## 配置转储

配置转储功能允许你查看 Envoy 当前加载的完整配置，这对于调试和审计非常有价值：

- `GET /config_dump` - 返回完整的 JSON proto 格式的所有已加载配置
- `GET /config_dump?include_eds` - 包含 EDS 端点配置
- `GET /config_dump?mask={}` - 应用 `Protobuf::FieldMask` 过滤顶层转储中的字段
- `GET /config_dump?resource={}` - 仅转储特定的重复字段（例如 `dynamic_active_clusters`）
- `GET /config_dump?name_regex={}` - 通过名称正则表达式过滤资源
- `GET /config_dump?resource={}&mask={}` - 组合使用资源和字段掩码；掩码应用于每个元素

### 配置转储的安全注意事项

**警告**：配置转储可能包含 TLS 证书等敏感信息。Envoy 会尝试自动脱敏 `private_key` 和 `password` 字段。为确保脱敏功能正常工作，请使用 `typed_config` 字段而非已废弃的 `config` 字段。

### 资源名称匹配

不同资源类型的名称字段：
- Listener → `name`
- RouteConfiguration → `name`
- ScopedRouteConfiguration → `name`
- Cluster → `name`
- Secret → `name`
- ClusterLoadAssignment → `cluster_name`
- ECDS → 通过 `TypedExtensionConfig.name` 匹配过滤器名称

## 监听器信息

- `GET /listeners` - 返回所有监听器及其名称和地址（如果配置为 0 端口，显示实际的操作系统分配端口）
- `GET /listeners?format=json` - 以 JSON proto 格式返回

## 统计信息

Envoy 的统计系统是其可观测性的核心，管理接口提供了极其丰富的统计查询能力：

### 基本统计查询

- `GET /stats` - 按需返回所有统计信息；直方图显示 P0/P25/P50/P75/P90/P99/P99.9/P100 作为（区间，累积）对
- `GET /stats?usedonly` - 仅返回至少更新过一次的统计信息
- `GET /stats?hidden=only` - 仅返回内部隐藏的统计信息
- `GET /stats?hidden=include` - 返回隐藏和非隐藏的统计信息
- `GET /stats?hidden=exclude` - 仅返回非隐藏的统计信息（默认行为）

### 过滤统计信息

- `GET /stats?filter=regex` - 通过 Google RE2 正则表达式进行部分名称匹配；使用锚点进行完全匹配
- `GET /stats?filter=regex&invert_filter` - 返回名称不匹配正则表达式的统计信息

### 直方图格式

- `GET /stats?histogram_buckets=cumulative` - 将直方图作为具有上界的累积桶返回
- `GET /stats?histogram_buckets=disjoint` - 将直方图作为非重叠桶返回
- `GET /stats?histogram_buckets=detailed` - 同时返回百分位数汇总和原始桶数据

### JSON 格式输出

- `GET /stats?format=json` - JSON 输出；计数器/仪表作为名称-值对；直方图在 `histograms` 键下
- `GET /stats?format=json&usedonly` - JSON 格式，仅更新的统计信息
- `GET /stats?format=json&histogram_buckets=cumulative` - JSON 累积桶直方图
- `GET /stats?format=json&histogram_buckets=disjoint` - JSON 非重叠桶直方图
- `GET /stats?format=json&histogram_buckets=detailed` - JSON 格式，包含百分位数和原始桶数据

### Prometheus 格式

- `GET /stats?format=prometheus` 或 `GET /stats/prometheus` - Prometheus exposition 格式（根据 `Accept` 头返回 protobuf 或 v0.0.4 文本格式）
- `GET /stats/prometheus?histogram_buckets=prometheusnative` - 原生 Prometheus 直方图（仅 protobuf）；`native_histogram_max_buckets` 默认为 20
- `GET /stats?format=prometheus&usedonly` - Prometheus 格式，仅更新的统计信息
- `GET /stats?format=prometheus&text_readouts` - 将文本读数统计信息作为值为 0 的仪表包含，并带有 `text_value` 标签
- `GET /stats?format=prometheus&histogram_buckets=summary` - 在最后一个刷新间隔内作为 Prometheus summary 类型发出

**警告**：使用 `text_readouts` 时，每个唯一的标签值组合都会创建一个新的 Prometheus 时间序列，可能导致无限增长。

### HTML 格式

- `GET /stats?format=html` - 浏览器友好的 HTML 格式，带有表单控件
- `GET /stats?format=active-html` - 持续更新变化最大的前 50 个统计信息

### 内存统计

- `GET /memory` - 当前内存分配/堆使用情况（字节）
- `GET /memory/tcmalloc` - 完整的 TCMalloc 统计信息转储

### 重置计数器

- `POST /reset_counters` - 在本地将所有计数器归零（不影响 statsd）

### 统计刷新机制

统计刷新间隔默认为 5 秒（`stats_flush_interval`）。使用 `stats_flush_on_admin` 可以设置为仅在查询时刷新。

## 统计查找追踪

Envoy 提供了一个有用的调试功能，用于识别统计名称字符串查找：

- `GET /stats/recentlookups` - 返回最近字符串查找的统计名称表（需要先启用）
- `POST /stats/recentlookups/enable` - 开始收集最近的统计名称查找（每次查找约 40-100ns 的开销）
- `POST /stats/recentlookups/disable` - 停止收集并清除列表（总计数统计信息被保留）
- `POST /stats/recentlookups/clear` - 清除所有查找和计数（如果启用则继续收集）

### 设计目的

这个功能的目的是识别需要全局符号表锁的统计名称字符串查找，这可能在大规模场景下导致互斥锁竞争。理想情况下，统计查找应该仅在启动时或 xDS 配置接收时发生。

## 互斥锁竞争分析

- `GET /contention` - 返回 MutexStats JSON（需要 `--enable-mutex-tracing` 标志）

这个端点帮助识别高并发场景下的锁竞争问题。

## 运行时配置

Envoy 的运行时配置系统允许在不重启的情况下动态修改某些行为：

- `GET /runtime` - 返回所有运行时值的 JSON，包括层堆栈和最终活跃值
- `POST /runtime_modify?key=value` - 添加/修改运行时值；使用空字符串值删除管理覆盖

**重要**：`/runtime_modify` 的更改立即生效。在使用此功能之前，必须确保管理接口的安全性。

## 健康检查控制

这些端点允许你手动控制入站健康检查的响应：

- `POST /healthcheck/fail` - 强制所有入站健康检查失败（需要 HTTP 健康检查过滤器）
- `POST /healthcheck/ok` - 反转 `/healthcheck/fail` 的效果

这在维护窗口或灰度发布场景中非常有用。

## 监听器排空

监听器排空功能允许你优雅地停止接受新连接：

- `POST /drain_listeners` - 排空所有监听器
- `POST /drain_listeners?inboundonly` - 仅排空入站监听器（使用 `traffic_direction` 字段）
- `POST /drain_listeners?graceful` - 使用优雅期间排空，然后关闭（`--drain-time-s`、`--drain-strategy`）
- `POST /drain_listeners?graceful&skip_exit` - 优雅排空但不在之后退出

**警告**：一旦某个方向的监听器停止，该方向的添加和修改操作将被阻止。

## 性能分析

Envoy 集成了多种性能分析工具，用于诊断性能问题：

- `POST /cpuprofiler` - 切换 CPU 分析器（需要 gperftools）；输出到 `admin.profile_path`
- `POST /heapprofiler` - 切换堆分析器（需要 gperftools）
- `POST /allocprofiler` - 切换分配分析器（需要 tcmalloc）
- `GET /heap_dump` - 当前堆配置文件作为 `pprof` 可解析的二进制文件（需要 tcmalloc）
- `GET /peak_heap_dump` - 峰值内存使用时的堆状态（需要 tcmalloc）

这些工具需要在编译时包含相应的库支持。

## 其他管理端点

- `GET /hot_restart_version` - 返回热重启版本字符串
- `GET /init_dump` - 从 Envoy 组件返回未就绪目标的 JSON
- `GET /init_dump?mask={}` - 按组件过滤（例如 `mask=listener`）
- `GET /hystrix_event_stream` - 用于 Hystrix 仪表板的 SSE 流（需要在配置中启用 Hystrix sink）
- `POST /tap` - 配置活跃的 tap 会话（需要带有管理配置的 tap 扩展）
- `POST /quitquitquit` - 清洁的服务器关闭
- `POST /reopen_logs` - 重新打开所有访问日志（等同于 SIGUSR1 信号）

## JSON 格式说明

对于 `?format=json` 端点，输出是序列化的 proto。处于默认值的字段会被省略。例如，处于 DEFAULT 优先级的熔断器阈值会省略 `priority` 字段；HIGH 优先级会显示 `"priority": "HIGH"`。

## Hystrix 仪表板行为差异

由于 Envoy 和 Hystrix 在架构上的差异，一些指标被适配：

- **线程池拒绝** → 映射到 `upstream_rq_pending_overflow`
- **熔断器状态** → 始终报告为"强制关闭"（Envoy 使用瞬时打开/关闭，没有休眠窗口）
- **短路（拒绝）** → 始终为 `0`（Envoy 使用异常检测而非请求拒绝）
- **延迟** → 仅基于区间；平均延迟不可用

这种差异源于两个系统的设计理念不同：Hystrix 基于线程池隔离，而 Envoy 基于事件驱动的异步架构。

## 最佳实践

1. **生产环境中始终将管理接口绑定到 `127.0.0.1`** - 这是最基本的安全措施
2. **使用 `allow_paths` 仅暴露必要的端点** - 最小权限原则
3. **避免广泛暴露 `/quitquitquit`、`/runtime_modify` 或 `/drain_listeners`** - 这些是破坏性操作
4. **优先使用 `typed_config` 而非已废弃的 `config` 字段** - 确保 `/config_dump` 中的秘密脱敏正常工作
5. **仅在调试时使用 `/stats/recentlookups`** - 它会增加每次查找的开销
6. **使用 `active-html` 统计格式后关闭浏览器标签** - 避免对服务器的周期性轮询
7. **在 Kubernetes 中使用 `/ready` 作为就绪探针** - 而非 liveness 探针
8. **定期监控 `/certs` 端点** - 提前发现即将过期的证书
9. **在修改运行时配置前进行充分测试** - 运行时修改立即生效且没有回滚机制
10. **对于 Prometheus 监控，优先使用 `usedonly` 参数** - 减少不必要的指标导出

## 相关主题

- **Envoy 配置概述** - 了解 Envoy 的整体配置结构
- **统计系统** - 深入了解 Envoy 的统计架构和指标类型
- **运行时配置** - 运行时配置层的详细说明
- **健康检查** - 主动和被动健康检查机制
- **熔断器** - Envoy 的熔断和过载保护
- **异常检测** - 被动健康检查和异常主机移除
- **监听器排空和热重启** - 优雅关闭和零停机更新
- **访问日志** - 访问日志配置和格式
- **性能分析和调优** - 使用 pprof 和其他工具进行性能分析
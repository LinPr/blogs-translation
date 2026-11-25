# Traffic Tapping

Envoy 提供了流量录制（traffic tapping）功能，允许管理员捕获和记录经过 Envoy 的网络流量，用于调试、审计和分析。这一功能通过两种实验性的 tap 扩展实现：HTTP tap filter 工作在 HTTP 层面，而 tap transport socket 则在 L4 传输层拦截流量并写入 protobuf 格式的跟踪文件。transport socket 方式可以同时应用于 Listener（下游）和 Cluster（上游）的传输套接字，提供了全面的流量可观测性。

## 架构与机制

### 两种 Tap 扩展

Envoy 的流量录制功能通过以下两种扩展实现：

1. **HTTP tap filter**：工作在 HTTP 协议层，可以捕获和记录 HTTP 请求和响应的详细信息
2. **Tap transport socket**：工作在 L4 传输层，拦截原始的 TCP/TLS 流量并写入 protobuf 跟踪文件

transport socket 扩展的优势在于它可以应用于 Envoy 配置的多个位置：
- **Listener transport socket**：捕获下游客户端与 Envoy 之间的流量
- **Cluster transport socket**：捕获 Envoy 与上游服务之间的流量

这种灵活性使得管理员可以选择在流量链路的不同位置进行录制，满足不同的调试和分析需求。

## 配置方式

### 基础配置结构

要启用 tap transport socket，需要将 `envoy.transport_sockets.tap` 配置为传输套接字。关键的配置模式是使用包装（wrapper）模式：tap transport socket 包装真实的传输套接字（可以是明文或 TLS）。这种设计允许 tap 功能透明地插入到现有的传输层配置中，而不需要修改底层的传输协议。

### 明文传输配置示例

以下是捕获明文流量的完整配置示例：

```yaml
transport_socket:
  name: envoy.transport_sockets.tap
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.transport_sockets.tap.v3.Tap
    common_config:
      static_config:
        match:
          any_match: true
        output_config:
          sinks:
          - format: PROTO_BINARY
            file_per_tap:
              path_prefix: /some/tap/path
    transport_socket:
      name: envoy.transport_sockets.raw_buffer
      typed_config:
        "@type": type.googleapis.com/envoy.extensions.transport_sockets.raw_buffer.v3.RawBuffer
```

在这个配置中：
- `match.any_match: true` 表示匹配所有连接
- `output_config.sinks` 定义输出目标，这里配置为二进制 protobuf 格式
- `file_per_tap.path_prefix` 指定输出文件的路径前缀
- 内层的 `transport_socket` 配置了实际的传输层（这里是 `raw_buffer` 表示明文）

每个连接会生成一个独立的跟踪文件，文件名格式为 `/some/tap/path_0.pb`、`/some/tap/path_1.pb` 等。

### TLS 传输配置示例

对于加密流量的录制，只需修改内层的 transport socket 配置：

```yaml
    transport_socket:
      name: envoy.transport_sockets.tls
      typed_config:
        "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.UpstreamTlsContext
```

这种配置能够捕获 TLS 握手之后的明文数据，对于调试加密连接非常有价值。

## 数据缓冲限制

### 防止内存溢出

为了防止在高流量场景下出现内存溢出（OOM），Envoy 对录制的数据量设置了默认限制。默认情况下，接收（RX）和发送（TX）方向的数据都限制为 **1 KiB**。

这个限制可以通过以下配置参数调整：
- `max_buffered_rx_bytes`：接收方向的最大缓冲字节数
- `max_buffered_tx_bytes`：发送方向的最大缓冲字节数

### 截断标记

当录制的数据超过配置的限制时，Envoy 会截断数据并在跟踪文件中设置截断标记：
- `read_truncated` 字段：标记读取方向的数据被截断
- `write_truncated` 字段：标记写入方向的数据被截断
- body 的 `truncated` 字段：标记具体的消息体被截断

这些标记帮助分析人员识别哪些跟踪数据是不完整的，避免基于不完整数据得出错误结论。

## 流式 vs 缓冲模式

### 两种录制模式

tap transport socket 支持两种数据录制模式，通过 `streaming` 配置项控制：

1. **缓冲模式（Buffered）**：
   - 在连接完成后一次性输出完整的跟踪数据
   - 生成 `SocketBufferedTrace` 类型的消息
   - 适合短连接和需要完整视图的场景

2. **流式模式（Streaming）**：
   - 在连接进行过程中持续输出跟踪数据片段
   - 生成一系列 `SocketStreamedTraceSegment` 消息
   - 适合长连接和实时分析场景

这两种模式的设计理念与 HTTP tap filter 的流式行为基本一致，为不同的使用场景提供了灵活性。

## 采样机制

### 性能优化

在高流量环境中，录制所有连接可能会带来显著的性能开销。Envoy 提供了采样功能，通过 `tap_enabled` 配置项控制。

采样机制的工作原理：
- 只有采样选中的连接才会执行匹配谓词（match predicate）的评估
- 未被采样的连接会跳过所有 tap 处理逻辑
- 未采样的连接数会记录在 `cx_sampled_out` 计数器中
- 配置的采样率会记录在第一个 `TraceWrapper` 段的 `configured_sample_rate` 字段中

这种采样机制在保证可观测性的同时，最小化了对生产环境性能的影响。

## 统计指标

### 监控 Tap 行为

Envoy 提供了一组统计指标来监控 tap 功能的运行状态，这些指标位于 `transport.tap.<stat_prefix>` 命名空间下（前缀通过 `stats_prefix` 配置）：

| 指标名称 | 类型 | 说明 |
|---|---|---|
| `buffered_submit` | Counter | 缓冲模式下提交的跟踪事件数量 |
| `cx_sampled_out` | Counter | 采样阶段被丢弃的连接数（在匹配评估之前） |
| `streamed_submit` | Counter | 流式模式下提交的跟踪事件数量 |

通过这些指标，运维人员可以：
- 监控 tap 功能的活跃程度
- 评估采样率的有效性
- 识别潜在的性能问题

## PCAP 转换与分析

### 与标准工具集成

Envoy 的 protobuf 跟踪文件可以转换为标准的 libpcap 格式，从而可以使用 Wireshark、tshark 等业界标准工具进行分析。

转换和分析流程：

```bash
# 使用 tap2pcap 工具转换为 pcap 格式
bazel run @envoy_api//tools:tap2pcap /some/tap/path_0.pb path_0.pcap

# 使用 tshark 分析，指定 HTTP/2 协议解析
tshark -r path_0.pcap -d "tcp.port==10000,http2" -P
```

这种转换能力的优势：
- 利用成熟的网络分析工具生态
- 支持复杂的过滤和搜索操作
- 可以进行深度的协议解析和可视化分析

## 最佳实践与注意事项

### 重要警告

1. **实验性功能**：tap transport socket 目前处于实验阶段，正在积极开发中。配置结构可能会在未来版本中发生变化。

2. **配置稳定性**：匹配条件、输出配置和 sink 的功能目前相对有限，API 接口可能会调整。

3. **内存管理**：在高吞吐量环境中，必须合理配置缓冲数据限制以避免内存压力。建议：
   - 根据实际流量特征调整 `max_buffered_rx_bytes` 和 `max_buffered_tx_bytes`
   - 在生产环境中使用采样机制降低开销
   - 监控 `buffered_submit` 和 `streamed_submit` 指标

4. **安全考虑**：录制的流量可能包含敏感信息，需要：
   - 严格控制跟踪文件的访问权限
   - 定期清理不再需要的跟踪文件
   - 在必要时使用匹配谓词过滤敏感连接

5. **性能影响**：即使使用采样，tap 功能仍会引入一定的性能开销，建议：
   - 在非生产环境中充分测试
   - 使用最小化的匹配范围
   - 仅在需要时启用 tap 功能

## 相关主题

- [Admin Interface](02_admin_interface.md) - 通过管理接口动态控制 tap 配置
- [Runtime Configuration](04_runtime.md) - 运行时动态调整 tap 参数
- [HTTP Filter - Tap](../03_http_filters/tap.md) - HTTP 层的 tap filter 配置
- [Performance](05_performance.md) - 性能调优与 tap 开销管理
- [Transport Sockets](../05_advanced/transport_sockets.md) - 传输套接字架构详解
- [Observability](../06_observability/overview.md) - 整体可观测性策略

# Collector 故障排查

> 原文: https://opentelemetry.io/docs/collector/troubleshooting/

本文介绍如何排查 OpenTelemetry Collector 的健康状况和性能问题。

---

## 故障排查工具

Collector 提供了指标、日志和扩展插件用于调试。

### 内部遥测

可以配置并使用 Collector 自身的内部遥测数据来监控其性能。详见 [内部遥测文档](/docs/collector/internal-telemetry/)。

### 本地导出器

对于配置验证和网络调试，可以将少量测试数据发送到配置了本地日志输出的 Collector。使用 `debug` 导出器进行实时故障排查，确认数据是否正常流经管道。

示例管道配置：

```yaml
receivers:
  zipkin:
exporters:
  debug:
service:
  pipelines:
    traces:
      receivers: [zipkin]
      processors: []
      exporters: [debug]
```

在 `trace.json` 文件中生成测试 Zipkin 数据：

```json
[
  {
    "traceId": "5982fe77008310cc80f1da5e10147519",
    "parentId": "90394f6bcffb5d13",
    "id": "67fae42571535f60",
    "kind": "SERVER",
    "name": "/m/n/2.6.1",
    "timestamp": 1516781775726000,
    "duration": 26000,
    "localEndpoint": { "serviceName": "api" },
    "remoteEndpoint": { "serviceName": "apip" },
    "tags": { "data.http_response_code": "201" }
  }
]
```

使用以下命令发送数据：

```shell
curl -X POST localhost:9411/api/v2/spans -H'Content-Type: application/json' -d @trace.json
```

日志输出确认数据已接收。如需记录完整的数据载荷，将 `verbosity` 设置为 `detailed`：

```yaml
exporters:
  debug:
    verbosity: detailed
```

### 查看 Collector 组件

列出所有可用组件及其稳定性级别：

```shell
otelcol components
```

示例输出包括：
- **接收器（Receivers）**：opencensus、prometheus、zipkin、otlp
- **处理器（Processors）**：resource、span、probabilistic_sampler
- **导出器（Exporters）**：otlp、otlphttp、debug、prometheus
- **连接器（Connectors）**：forward
- **扩展（Extensions）**：zpages、health_check、pprof

每个组件均标注了各信号类型的稳定性级别（从 Undefined 到 Stable）。

### 扩展插件

#### 性能分析器（pprof）

- **端口**：`1777`
- 允许在运行时对 Collector 进行性能分析（profiling）
- 属于高级用法，大多数情况下不需要使用

#### zPages

- **端口**：`55679`
- 允许实时检查接收器和导出器的数据
- `/debug/tracez` 页面有助于诊断以下问题：
  - **延迟问题**：找出应用程序中的慢速片段
  - **死锁和插桩问题**：识别从未关闭的 span
  - **错误**：定位错误发生的位置和类型

> **注意**：zPages 可能包含 Collector 本身不发出的错误日志。

在容器化环境中，若需公开访问，配置如下：

```yaml
extensions:
  zpages:
    endpoint: 0.0.0.0:55679
```

---

## 复杂管道调试检查清单

当遥测数据需要经过多个 Collector 时，在每个节点处验证以下内容：

- Collector 日志中是否有错误信息？
- 遥测数据是如何被摄入到该组件的？
- 遥测数据是否被修改过（例如采样或数据脱敏）？
- 遥测数据是如何导出的？
- 遥测数据的格式是什么？
- 下一跳是如何配置的？
- 是否有网络策略阻止数据流转？

---

## Kubernetes 环境中的故障排查

在 Kubernetes 上运行 Collector 时，建议使用**临时调试容器（ephemeral debug containers）**来排查问题。

---

## 常见 Collector 问题

### Collector 出现数据问题

#### Collector 正在丢弃数据

**常见原因：**
- Collector 容量不足，无法及时处理数据
- 导出目标不可用或响应太慢

**缓解措施：** 为导出器配置队列重试选项（queued retry options），特别是发送队列的批处理设置。

#### Collector 未接收到数据

**可能原因：**
- 网络配置问题
- 接收器（receiver）配置不正确
- 客户端配置不正确
- 接收器已在 `receivers` 中定义，但未添加到任何管道中

可通过检查 Collector 日志和 zPages 进行诊断。

#### Collector 未处理数据

大多数处理问题源于对处理器工作方式的误解或错误配置。关键注意事项：

- `attributes` 处理器仅作用于 span 的"标签（tags）"，span 名称由 `span` 处理器处理
- Trace 处理器（尾采样除外）仅作用于单个 span

#### Collector 未导出数据

**可能原因：** 网络问题、导出器配置不正确或目标不可用。

可查看日志和 zPages 进行诊断。网络问题（防火墙、DNS、代理）是最常见的原因。Collector 支持代理配置。

---

### Collector 出现控制问题

#### Collector 意外退出或重启

**常见原因：**
- 缺少或错误配置了 `memory_limiter` 处理器
- 负载容量规划不当
- 配置错误（例如队列大小超过可用内存）
- 基础设施资源限制（例如 Kubernetes 资源配额）

#### Collector 在 Windows Docker 容器中无法启动

**影响版本：** v0.90.1 及更早版本

**错误信息：**
```
The service process could not connect to the service controller
```

**解决方法：** 设置环境变量 `NO_WINDOWS_SERVICE=1`，强制以交互式终端模式启动。

---

### Collector 出现配置问题

#### 空 Map 合并问题（Null Maps）

合并多个配置文件时，后面配置中的 null 值会覆盖前面配置中的非 null 值。

**解决方法：**

- 使用 `{}` 表示空 map，例如：

  ```yaml
  processors: {}
  ```

- 或者完全省略空配置键

详见 [confmap 故障排查文档](https://opentelemetry.io/docs/collector/troubleshooting/) 了解更多细节。

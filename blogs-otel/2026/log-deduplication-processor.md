# 用 OpenTelemetry 日志去重处理器减少日志量

> 原文标题：Reducing Log Volume with the OpenTelemetry Log Deduplication Processor
> 原文链接：https://opentelemetry.io/blog/2026/log-deduplication-processor/
> 发布日期：文中未注明

---

## 核心要点

- 现代分布式系统产生的日志中至少 80% 是重复噪声（连接重试、健康检查、心跳消息），相同日志行每分钟重复数千次
- OpenTelemetry Collector 的日志去重处理器提供优雅解决方案：在可配置时间窗口内聚合相同日志，仅发出一条日志并附带出现次数，而非转发每条重复条目
- 处理器计算这些字段的哈希并在可配置间隔内跟踪出现次数
- 与采样不同，去重不会永久丢弃数据，而是保留重要信息（发生了什么、多频繁、何时）同时消除冗余存储

## 导读

现代分布式系统产生的日志中至少 80% 是重复噪声（连接重试、健康检查、心跳消息），相同日志行每分钟重复数千次；OpenTelemetry Collector 的日志去重处理器提供优雅解决方案：在可配置时间窗口内聚合相同日志，仅发出一条日志并附带出现次数，而非转发每条重复条目；处理器计算这些字段的哈希并在可配置间隔内跟踪出现次数。全文分 7 个小节展开。

---

![展示日志去重概念的封面图片](https://opentelemetry.io/blog/2026/log-deduplication-processor/cover.png)

你的日志中可能有至少 80% 是重复的噪音。连接重试、健康检查、心跳消息：同一行日志每分钟重复上千次。你为每条日志支付存储成本，而有用的信号却被噪音淹没。OpenTelemetry Collector 的日志去重处理器为这一问题提供了优雅的解决方案。

## 重复日志问题

现代分布式系统产生海量日志，但其中大部分的边际收益递减。考虑一个典型的微服务，当下游依赖不可用时记录连接错误日志。如果服务每 100 毫秒重试一次，持续 30 秒，那就是单个事件产生 300 条几乎相同的日志条目。每条条目都消耗日志后端中的存储、网络带宽和处理能力。

健康检查端点加剧了问题。Kubernetes 探针、负载均衡器检查和监控系统都以固定间隔产生日志条目。单个服务可能每小时记录数千条健康检查响应，其中没有一条提供"服务正在运行"之外的有意义洞察。

OpenTelemetry Collector 中的 logdedupprocessor 通过在可配置的时间窗口内聚合相同日志来解决这一问题。它不再转发每条重复条目，而是发出一条日志，附带该消息出现的次数。

## 日志去重的工作原理

核心概念很简单。当日志共享相同的 resource 属性、scope、body、属性、严重级别和事件名称时，被视为相同。值得注意的是，时间戳不包含在此身份检查中，因为每条日志的时间戳自然不同。属性的顺序不影响身份。处理器计算这些字段的哈希值，并在可配置的间隔内跟踪出现次数。

当间隔到期时，处理器发出一条日志条目，附带三个额外属性：`log_count`（重复次数）、`first_observed_timestamp` 和 `last_observed_timestamp`。你可以在不存储每条相同条目的情况下，完全掌握频率模式。

这种方式与采样有重要区别。采样永久丢弃数据。去重保留了重要信息（发生了什么、频率如何、何时发生），同时消除冗余存储。

## 实用配置

以下配置对连接错误进行去重，同时保留审计日志：

```yaml
processors:
  logdedup:
    interval: 1s
    conditions:
      - severity_number >= SEVERITY_NUMBER_ERROR
      - attributes["log.type"] == "connection"
    exclude_fields:
      - attributes.request_id
      - attributes.timestamp
```

`conditions` 字段使用 OpenTelemetry Transformation Language (OTTL) 表达式来过滤哪些日志被去重。不匹配的日志原样通过。在此示例中，只有 ERROR 级别且具有 `log.type=connection` 属性的日志才是去重候选。

`exclude_fields` 选项从比较中移除高基数字段。即使日志消息在语义上相同，请求 ID 和时间戳等字段在条目间也会不同。通过排除这些字段，仅在这些易变字段上有差异的日志被视为重复。

> 💡 **译注**：高基数（high-cardinality）字段指取值可能性极多的属性，如请求 ID、时间戳等。这些字段会使每条日志在技术上都"不同"，从而阻碍去重。OTTL（OpenTelemetry Transformation Language）是 Collector 中用于变换和过滤遥测数据的领域特定语言。

## 完整管道示例

要使用日志去重处理器，将其加入 Collector 管道：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317

processors:
  logdedup:
    interval: 1s
    conditions:
      - severity_number >= SEVERITY_NUMBER_ERROR
      - attributes["log.type"] == "connection"
    exclude_fields:
      - attributes.request_id
      - attributes.timestamp

exporters:
  otlp:
    endpoint: your-backend:4317

service:
  pipelines:
    logs:
      receivers: [otlp]
      processors: [logdedup]
      exporters: [otlp]
```

## 用 telemetrygen 测试

要在本地测试此配置，使用 telemetrygen 生成连接错误日志：

```bash
telemetrygen logs \
  --otlp-insecure \
  --logs 100 \
  --rate 10 \
  --severity-text ERROR \
  --severity-number 17 \
  --body "Connection refused: failed to connect to database at 10.0.0.5:5432" \
  --telemetry-attributes 'log.type="connection"' \
  --telemetry-attributes 'service.name="order-service"' \
  --telemetry-attributes 'db.system="postgresql"'
```

这会以每秒 10 条的速度生成 100 条日志，全部具有 ERROR 严重级别和触发去重的 `log.type=connection` 属性。几秒后，你应该在后端看到几条带有 `log_count: N` 的日志条目，而不是 100 条独立条目。

## 权衡与考量

日志去重处理器引入的延迟等于你的间隔设置。日志在间隔到期前被暂存，之后才转发。对于大多数用例，1 秒延迟可以接受，但实时告警系统可能需要调整。

对于每次出现都必须保留原始时间戳的合规关键日志，请完全跳过去重。审计日志、安全事件和监管记录通常需要完全保真。

权衡很简单：以轻微延迟和丢失单个时间戳为代价，换取减少的存储和更清晰的信号。对于大量重复日志，这一权衡通常是值得的。

## 结论

日志去重处理器为现代日志管道中的噪音问题提供了实用解决方案。通过聚合相同条目同时保留频率信息，你可以大幅降低存储成本并提升信号清晰度，而无需牺牲可观测性。

结合 OpenTelemetry Collector 的过滤和采样等其他处理器，日志去重让你对遥测管道拥有细粒度控制。结果是：一个捕获重要信息、丢弃噪音的日志系统。

---

## 总结

**关键结论**

- 现代分布式系统产生的日志中至少 80% 是重复噪声（连接重试、健康检查、心跳消息），相同日志行每分钟重复数千次
- OpenTelemetry Collector 的日志去重处理器提供优雅解决方案：在可配置时间窗口内聚合相同日志，仅发出一条日志并附带出现次数，而非转发每条重复条目
- 处理器计算这些字段的哈希并在可配置间隔内跟踪出现次数

**行文脉络**

- 重复日志问题
- 日志去重的工作原理
- 实用配置
- 完整管道示例
- 用 telemetrygen 测试
- 权衡与考量
- 结论

*（本段由正文结构与核心要点自动整理。）*

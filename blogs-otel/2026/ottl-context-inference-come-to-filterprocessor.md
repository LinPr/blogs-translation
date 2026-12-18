# OTTL 上下文推断来到 Filter Processor

> 原文标题：OTTL context inference comes to the Filter Processor
> 原文链接：https://opentelemetry.io/blog/2026/ottl-context-inference-come-to-filterprocessor/
> 发布日期：文中未注明

---

## 核心要点

- 传统配置要求将过滤条件按 OTel Collector 内部遥测层级（resource、span、spanevent 等）拆分到不同上下文块中，即使这些条件描述的是同一逻辑过滤意图
- 这种要求将注意力从过滤逻辑本身转向 Collector 内部实现细节
- 所有条件以逻辑 OR 组合：任何条件匹配则丢弃遥测数据

## 导读

去年，OpenTelemetry 项目为 [transform processor 引入了 OTTL 上下文推断](https://opentelemetry.io/blog/2025/ottl-contexts-just-got-easier/)。目标是让用户编写 OTTL 语句时无需关心内部遥测上下文。（全文分 4 个小节展开。）

---

从 **collector-contrib v0.146.0** 起，上下文推断在 [Filter Processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/9c4165139f101a43895d9273192ddb9ae3204844/processor/filterprocessor) 中通过四个新的顶层配置字段可用：`trace_conditions`、`metric_conditions`、`log_conditions` 和 `profile_conditions`。

本文将介绍上下文推断在过滤场景中的具体含义：它如何简化配置以及评估如何工作。

> 💡 **译注**：OTTL（OpenTelemetry Transformation Language）是 Collector 中用于变换和过滤遥测数据的领域特定语言。上下文（context）指 OTTL 语句执行时所针对的遥测数据层级，如 resource（资源）、span（跨度）、spanevent（跨度事件）等。上下文推断（context inference）让处理器根据条件表达式中路径前缀自动判断执行上下文，免去手动分块。

## 问题：OTTL 上下文困惑

在旧版配置中，编写过滤器需要理解 OTel Collector 的内部遥测层级。条件必须放在特定的 OTTL 上下文块中，如 `resource`、`span` 或 `spanevent`。

```yaml
filter:
  traces:
    span:
      - resource.attributes["host.name"] == "localhost"
      - attributes["container.name"] == "app_container_1"
      - name == "app_3"
    spanevent:
      - attributes["grpc"] == true
      - IsMatch(name, ".*grpc.*")
```

尽管这些规则描述的是一个逻辑上的过滤意图，却被要求拆分到不同的上下文块中。这一要求将注意力引向 Collector 内部细节，而非过滤逻辑本身。

## 新方法：带 OTTL 上下文推断的条件

### 基本配置

上下文推断消除了这种复杂性。不再按上下文块组织条件，而是以 [基本配置](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/9c4165139f101a43895d9273192ddb9ae3204844/processor/filterprocessor/README.md#basic-config) 风格写成一个扁平列表：

```yaml
filter:
  trace_conditions:
    - resource.attributes["host.name"] == "localhost" # 推断为 resource 上下文
    - span.attributes["container.name"] == "app_container_1" # 推断为 span 上下文
    - span.name == "app_3" # 推断为 span 上下文
    - spanevent.attributes["grpc"] == true # 推断为 spanevent 上下文
    - IsMatch(spanevent.name, ".*grpc.*") # 推断为 spanevent 上下文
```

每个路径包含一个简单前缀（`resource`、`scope`、`span`、`spanevent`），处理器据此自动推断其执行上下文。

这极大地简化了配置：所有条件以逻辑 OR 组合——如果任一条件匹配，遥测数据即被丢弃。

### 高级配置

对于更复杂的过滤逻辑，条件可分组并各自拥有如 `error_mode` 等设置：

```yaml
filter:
  error_mode: ignore
  log_conditions:
    - error_mode: propagate
      conditions:
        - log.severity_number < SEVERITY_NUMBER_WARN
    - error_mode: silent
      conditions:
        - resource.attributes["service.name"] == "noisy-service"
```

这允许不同条件组以不同方式处理失败。例如，一个条件可以传播错误，而另一个忽略错误。

### 跨上下文条件

单个条件可以引用不同上下文的路径：

```yaml
trace_conditions:
  - resource.attributes["host.name"] == "localhost" or spanevent.name ==
    "grpc.timeout" # 推断为 spanevent 上下文
```

在此示例中，条件针对每个 span event 评估。

结果是：

- 名称为 `grpc.timeout` 的 span event 被丢弃
- 属于 `host.name` 设为 `localhost` 的资源的 span event 也被丢弃
- 父 span 本身不被移除，仅匹配的 span event 被丢弃

### 层级化执行

条件按推断的上下文分组，从高层级到低层级执行：

- **Traces**：resource → scope → span → spanevent
- **Metrics**：resource → scope → metric → datapoint
- **Logs**：resource → scope → log
- **Profiles**：resource → scope → profile

如果高层级条件匹配，处理器立即丢弃该子树并跳过低层级的评估。

例如，一旦某个 resource 匹配丢弃规则，其 span 和 span event 就不再被检查。这种短路行为避免了不必要的工作，提升了性能。

关于上下文推断如何评估的更多信息，参见 [Filter Processor 上下文推断文档](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/9c4165139f101a43895d9273192ddb9ae3204844/processor/filterprocessor#context-inference)。

## 迁移与兼容性

旧版配置格式（`traces.resource`、`traces.span` 等字段）在可预见的未来仍完全支持并向后兼容。

## 试试看

新的 `*_conditions` 字段提供了一种更简单的过滤规则表达方式，无需手动选择执行上下文。这使得过滤配置更易读、更易维护，也更贴近规则本身的意图。

欢迎反馈，我们很乐意听到你的使用体验。可以在 [CNCF Slack](https://slack.cncf.io/) 的 [#otel-collector](https://cloud-native.slack.com/archives/C01N6P7KR6W) 频道联系我们。

---

## 总结

**关键结论**

- 传统配置要求将过滤条件按 OTel Collector 内部遥测层级（resource、span、spanevent 等）拆分到不同上下文块中，即使这些条件描述的是同一逻辑过滤意图
- 这种要求将注意力从过滤逻辑本身转向 Collector 内部实现细节
- 所有条件以逻辑 OR 组合：任何条件匹配则丢弃遥测数据

**行文脉络**

- 问题：OTTL 上下文困惑
- 新方法：带 OTTL 上下文推断的条件
- 迁移与兼容性
- 试试看

*（本段由正文结构与核心要点自动整理。）*

# OTTL 上下文推理让上下文处理更简单

> 原文标题：OTTL contexts just got easier with context inference
> 原文链接：<https://opentelemetry.io/blog/2025/ottl-contexts-just-got-easier/>
> 发布日期：2025-03-18

---

## 核心要点

- OpenTelemetry Transformation Language (OTTL) 的上下文选择一直是用户的难点，即使是有经验的用户也需要仔细考虑使用哪个上下文级别
- 新功能支持两种配置风格：基础配置（扁平化，所有语句在一起）和高级配置（保留原有结构但省略 context 字段）
- 上下文推断不仅简化了配置，还通过自动选择最高效的上下文级别提升了处理性能，避免了不必要的嵌套迭代

## 导读

OpenTelemetry Transformation Language (OTTL) 的上下文选择一直是用户的难点，即使是有经验的用户也需要仔细考虑使用哪个上下文级别；新功能支持两种配置风格：基础配置（扁平化，所有语句在一起）和高级配置（保留原有结构但省略 context 字段）；上下文推断不仅简化了配置，还通过自动选择最高效的上下文级别提升了处理性能，避免了不必要的嵌套迭代。全文分 2 个小节展开。

---

LLMS 索引：[llms.txt](https://opentelemetry.io/llms.txt)

---

为运行语句选择正确的 OTTL 上下文可能很有挑战性，即便对有经验的用户也是如此。选择正确选项会影响准确性和效率，因为使用更高层级的 OTTL 上下文可以避免在嵌套的低层级上下文中进行不必要的迭代。

为简化这一过程，OpenTelemetry 社区很高兴地宣布 OTTL 为 [transform processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/processor/transformprocessor?from_branch=main) 提供[上下文推理（context inference）](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/1afa19b190f2b68ffac6dd5bada4b3fd0297d0c9/processor/transformprocessor/README.md?from_branch=main#context-inference) 支持。这一特性让用户无需理解 OTTL 底层的上下文概念，可以专注于自己的数据。它还通过自动选择最合适的 OTTL 上下文来提升语句处理效率。这一优化确保数据转换既准确又高性能。

> 💡 **译注**：OTTL（OpenTelemetry Transformation Language）是 Collector 中用于在管道内对遥测数据进行条件转换的领域特定语言。OTTL 上下文（context）指语句所操作的数据层级——如 `resource`（资源层）、`metric`（指标层）、`datapoint`（数据点层）等。在 `datapoint` 上下文中运行的语句会遍历所有 metric 的所有数据点，而在 `metric` 上下文运行则只遍历 metric 本身，因此选对上下文直接影响性能。

## 工作原理

从 `0.120.0` 版本起，transform processor 支持两种新的上下文推理配置风格。第一种更简单、更扁平；第二种则与现有配置格式较为相似。

### 基础配置

[基础配置](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/1afa19b190f2b68ffac6dd5bada4b3fd0297d0c9/processor/transformprocessor/README.md?from_branch=main#basic-config) 风格通过允许用户把所有语句列在一起来简化配置，无需关心 OTTL 上下文或额外配置结构。这种风格支持来自多个 OTTL 上下文的语句，且不要求分开分组。

为说明这一点，对比以下配置：

```yaml
metric_statements:
  - context: resource
    statements:
      - keep_keys(attributes, ["host.name"])
  - context: metric
    statements:
      - set(description, "Sum") where type == "Sum"
      - convert_sum_to_gauge() where name == "system.processes.count"
  - context: datapoint
    statements:
      - limit(attributes, 100, ["host.name"])
```

使用新的基础配置风格，同一逻辑表达得更简洁，只需提供语句列表：

```yaml
metric_statements:
  - keep_keys(resource.attributes, ["host.name"])
  - set(metric.description, "Sum") where metric.type == "Sum"
  - convert_sum_to_gauge() where metric.name == "system.processes.count"
  - limit(datapoint.attributes, 100, ["host.name"])
```

这种精简风格增强了可读性，让配置更直观。使用此配置风格时，语句中的所有路径必须以其各自 OTTL 上下文作为前缀。这些前缀在所有上下文推理配置中都是必需的，作为选择最佳匹配的提示。它还使语句无歧义，并可在使用 OTTL 的组件间移植。

### 高级配置

上下文推理的[高级配置](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/1afa19b190f2b68ffac6dd5bada4b3fd0297d0c9/processor/transformprocessor/README.md?from_branch=main#advanced-config) 风格与现有格式较为相似，允许用户在利用上下文推理优势的同时，对语句配置进行细粒度控制，如 `error_mode` 和 `conditions`。例如，考虑以下配置：

```yaml
metric_statements:
  - context: datapoint
    conditions:
      - resource.attributes["service.name"] == "my.service"
    statements:
      - set(metric.description, "counter") where attributes["my.attr"] == "some"
```

以上现在可写为：

<!-- prettier-ignore -->
```yaml
metric_statements:
  - conditions:
      - resource.attributes["service.name"] == "my.service"
    statements:
      - set(metric.description, "counter") where datapoint.attributes["my.attr"] == "some"
```

在此示例中，`context` 值被省略并自动推理为 `datapoint`，因为它是语句中出现的、唯一支持同时解析 `datapoint` 和 `metric` 数据的 OTTL 上下文。

如果我们更新以上配置，移除 `datapoint` 用法：

```yaml
metric_statements:
  - conditions:
      - resource.attributes["service.name"] == "my.service"
    statements:
      - set(metric.description, "counter")
```

上下文推理器会选择 `metric` OTTL 上下文，因为没有访问数据点。尽管使用 `datapoint` OTTL 上下文也能运行这些语句，但 `metric` 是最高效的选择。

### 我该选哪种配置风格？

[基础配置](#基础配置) 风格最适合以简单、易用为首要考量的场景。它适用于配置需求简单明了、不需要使用额外配置键的简单用例，让你能用最少的精力快速设置语句，无需理解 OTTL 上下文的底层概念。

[高级配置](#高级配置) 风格更详细，允许使用 `error_mode` 和 `conditions` 等额外配置键。它支持来自多个 OTTL 上下文的语句。但与基础配置风格不同的是，它可能需要将语句拆分到不同的配置组中（见 [advanced config](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/processor/transformprocessor?from_branch=main#advanced-config)）。在性能方面，高级配置比基础配置略快，更适合复杂场景或语句数量较多的配置。

## 试试看

最后，我们鼓励用户探索这一新功能，并在遥测管道中利用它的优势！

如果你有任何问题或建议，欢迎反馈！请在 [CNCF Slack workspace](https://slack.cncf.io/) 的 `#otel-collector` 频道加入讨论。

---

## 总结

**关键结论**

- OpenTelemetry Transformation Language (OTTL) 的上下文选择一直是用户的难点，即使是有经验的用户也需要仔细考虑使用哪个上下文级别
- 新功能支持两种配置风格：基础配置（扁平化，所有语句在一起）和高级配置（保留原有结构但省略 context 字段）
- 上下文推断不仅简化了配置，还通过自动选择最高效的上下文级别提升了处理性能，避免了不必要的嵌套迭代

**行文脉络**

- 工作原理
- 试试看

*（本段由正文结构与核心要点自动整理。）*

# OpenTelemetry Java agent 3.0 即将到来 —— 今天就可以预览

> 原文标题：The OpenTelemetry Java agent 3.0 is almost here — preview it today
> 原文链接：<https://opentelemetry.io/blog/2026/java-agent-3.0-preview/>
> 发布日期：2026-10-06

---

## 核心要点

- 在 3.0 之前，某些行为仍可能变化，但你现在就可以在新行为成为默认值之前预览它
- 如果某些东西坏了，而你无法判断是约定变化还是默认值变化导致的，就先关掉总开关，并从第 1 步的设置中移除 /dup，单独测试新约定
- 3.0 改变了遥测内容、配置方式以及插桩默认值
- 现在测试，能让我们在 3.0 成为默认之前解决问题
- Messaging 从语义约定 v1.24 迁移到 v1.43

## 导读

[OpenTelemetry Java agent](https://github.com/open-telemetry/opentelemetry-java-instrumentation) 的 [2.32.0 版本](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/tag/v2.32.0)现已发布，它同时充当 **3.0** 的候选版本（release candidate），3.0 计划于 **2026 年 10 月**发布。在 3.0 之前，某些行为仍可能变化，但你现在就可以在新行为成为默认值之前预览它。（全文分 4 个小节展开。）

---

3.0 改变了遥测内容、配置方式以及插桩默认值。Database 与 code 语义约定成为稳定的默认值，messaging 采用仍处于实验阶段的较新约定，另有一些捕获设置与插桩默认值发生变化。[需要检查什么](#需要检查什么)一节逐一介绍这些领域。

请在你的仪表盘、告警和下游管道上试用，并在 3.0 定稿前[告诉我们你遇到的任何问题](https://github.com/open-telemetry/opentelemetry-java-instrumentation/issues)。

## 试用预览版

下面的示例同时给出环境变量与[声明式配置](https://opentelemetry.io/docs/zero-code/java/agent/declarative-configuration/)。Java agent 中的声明式配置支持仍是实验性的。如果你决定尝试，[configuration converter](https://opentelemetry.io/docs/zero-code/java/agent/declarative-configuration/#convert-your-existing-configuration) 与 Ecosystem Explorer 的 [configuration builder](https://explorer.opentelemetry.io/java-agent/configuration/builder) 可以帮你上手。用 `-Dotel.config.file=/path/to/otel-config.yaml` 传入 YAML 文件。

下文先给环境变量（原网页的第一个选项卡），再给声明式配置（第二个选项卡）。YAML 片段是供你合并进现有配置文件的片段；请保留你自己的 resource、exporter 及其他设置。

### 第 1 步：对比新旧遥测

先在测试部署中启动，并在启用任何预览设置之前捕获基线遥测。然后选择与你的应用相关的领域。在总开关（umbrella preview flag）关闭的情况下，追加 `/dup`，即可把旧属性与新属性一起发出，在支持双发射的场合也会把新旧 metrics 一起发出：

**环境变量：**

```text
OTEL_INSTRUMENTATION_COMMON_V3_PREVIEW=false
OTEL_SEMCONV_STABILITY_OPT_IN=database/dup,code/dup
OTEL_SEMCONV_STABILITY_PREVIEW=messaging/dup
```

**声明式配置：**

```yaml
instrumentation/development:
  general:
    stability_opt_in_list: 'database/dup,code/dup'
  java:
    common:
      v3_preview: false
      semconv_stability:
        preview: [messaging/dup]
```

> 💡 **译注**：这里的「双发射（dual emission）」是 OpenTelemetry 语义约定（Semantic Conventions）稳定化过程中的一种过渡机制。属性改名后老查询会立刻失效，所以 `xxx/dup` 会让 agent 在一段时间内**同时**发出旧属性名和新属性名（metrics 同理，新旧两套都发），让你先并行观察、逐步迁移仪表盘，等迁移完成再切换到只发新名。`/dup` 只是一种 opt-in，不是默认行为。

以一条连接 `orders` 数据库、配置为使用 `public` schema 的 PostgreSQL JDBC 连接为例。开启双发射后，一个 span 可以同时携带两套命名：

| 旧属性                                 | 稳定属性                                |
| -------------------------------------- | --------------------------------------- |
| `db.system: "postgresql"`              | `db.system.name: "postgresql"`          |
| `db.name: "orders"`                    | `db.namespace: "orders\|public"`        |
| `db.statement: "SELECT * FROM orders"` | `db.query.text: "SELECT * FROM orders"` |

这里 `db.namespace` 把数据库与 schema 组合成 `orders|public`，而 `db.name` 只包含 `orders`。更新查询时，不仅要检查 key，还要检查 value。试用预览时请保留你现有的数据库与 schema 设置；`public` 只是本例中选用的 schema。

> [!NOTE]
>
> **双发射不会保留每一个旧 metric，也不会保留两种 trace 形态。** 数据库连接池 metrics 即使开了 `database/dup`，也会切换到新的名称与单位。一个 span 仍然只有一个 name 和一种 kind，`/dup` 对这两者采用较新的约定。请用你的基线捕获来对比 metrics、trace 结构，以及一起发出的属性。

### 第 2 步：测试组合预览

接下来打开总开关，把约定与默认值放在一起测试：

**环境变量：**

```text
OTEL_INSTRUMENTATION_COMMON_V3_PREVIEW=true
```

**声明式配置：**

```yaml
instrumentation/development:
  java:
    common:
      v3_preview: true
```

总开关会启用较新的 database、code 和 messaging 约定，并**关闭这些领域的 `/dup`**。

检查应用启动、捕获到的字段，以及缺失的 span 和 metric。确认仪表盘和告警在没有旧字段时仍能工作——不仅要检查名称，还要检查 value 和 unit：以毫秒表示的阈值，在其 metric 改用秒之后需要换算。

如果某些东西坏了，而你无法判断是约定变化还是默认值变化导致的，就先关掉总开关，并从第 1 步的设置中移除 `/dup`，单独测试新约定。

下图标示 3.0 预览影响的几个领域，以及它们各自的开关归属：

```
                     ┌────────────────────────────────┐
                     │    总开关：一次打开三个领域    │
                     └────────────────┬───────────────┘
                                      │
           ┌──────────────────────────┼──────────────────────────┐
           ▼                          ▼                          ▼
┌────────────────────┐     ┌────────────────────┐     ┌────────────────────┐
│      database      │     │        code        │     │     messaging      │
└──────────┬─────────┘     └──────────┬─────────┘     └──────────┬─────────┘
           │                          │                          │
           ▼                          ▼                          ▼
┌────────────────────┐     ┌────────────────────┐     ┌────────────────────┐
│      属性改名      │     │   code.* 合并为    │     │   span 名与结构    │
│    单位随之变化    │     │   code.function.   │     │        改版        │
│    端点标识细化    │     │       .name        │     │   v1.24 → v1.43    │
└──────────┬─────────┘     └──────────┬─────────┘     └──────────┬─────────┘
           │                          │                          │
           └──────────────────────────┴──────────────────────────┘
                                      │
                                      ▼
                     ┌────────────────────────────────┐
                     │      /dup 双发射同时关闭       │
                     └────────────────────────────────┘
```

## 需要检查什么

### 名称、值、类型与单位

上面的 JDBC 例子展示了属性改名，但只改 key 并不能修好所有查询：

- **名称：** `db.client.connections.max` 变成 `db.client.connection.limit`；仅把 `connections` 换成 `connection` 是不够的。
- **值：** `db.system: "mssql"` 变成 `db.system.name: "microsoft.sql_server"`。
- **单位：** 数据库连接池时长 metrics 从毫秒改为秒。
- **合并：** `code.namespace` 与 `code.function` 合并为 `code.function.name`。

### 数据库端点标识

关于数据库迁移的细节，请从[数据库语义约定稳定性迁移指南](https://opentelemetry.io/docs/specs/semconv/non-normative/db-migration/)开始。

对于受支持的数据库客户端，`server.address` 描述的是**配置的目标**，而 `network.peer.address` 标识**实际连接的端点**（在可得的情况下）。对于集群，配置的目标可能是一组端点而不是单个主机。请复查按 `server.address` 分组的服务图和仪表盘：即使属性名称没有变，分组也可能发生变化。

### Messaging trace 结构

Messaging 从语义约定 [v1.24](https://github.com/open-telemetry/semantic-conventions/blob/v1.24.0/docs/messaging/messaging-spans.md) 迁移到 [v1.43](https://github.com/open-telemetry/semantic-conventions/blob/v1.43.0/docs/messaging/messaging-spans.md)。这同时影响查询，以及一条 trace 中 producer 的工作如何连接到 consumer 的工作。以 Kafka 为例，命名变化如下：

| 操作    | 旧 span 名称     | 预览版 span 名称  |
| ------- | ---------------- | ----------------- |
| Send    | `orders publish` | `send orders`     |
| Receive | `orders receive` | `poll orders`     |
| Process | `orders process` | `process orders`  |

操作名现在放在前面，其名称反映客户端 API。旧的 `messaging.operation` 属性也拆分为 `messaging.operation.name` 与 `messaging.operation.type`：对于 Kafka poll，name 是 `poll`，type 是 `receive`。

**在某些部署方式下父关系会改变。** 对于 Kafka 一次处理一条消息、且 producer context 通过消息传播的场景，父级取决于你的 consumer 如何运行：

| 你的部署方式                                                     | 旧行为                                                     | 预览版行为                                                                |
| ---------------------------------------------------------------- | ---------------------------------------------------------- | ------------------------------------------------------------------------- |
| 关闭 receive span（默认），没有活跃 span                         | Process span 是 send span 的子节点                         | 不变，另加一条指向 send span 的 link                                      |
| 关闭 receive span，消息在另一个 span 内部处理                    | Process span 是 send span 的子节点                         | Process span 是活跃 span 的子节点，只通过 link 指向 send span             |
| 启用 receive span，没有活跃 span                                 | Process span 是 receive span 的子节点，位于另一条 trace    | Process span 是 send span 的子节点，位于同一条 trace                      |

当消息处理运行在一个活跃的应用 span 内——例如定时任务 span，或 `@WithSpan` 创建的方法 span——预览版会让该 span 成为 process span 的父级。process span 会通过 link 指向 producer 的 span，而不是把它当作父级。这在启用 receive span 时同样适用。批量 process span 可以链接多条消息，不遵循这个单消息父级模型。

在启用 receive span、且 consumer 侧没有活跃 span 时，单消息的例子如下：

```text
Legacy                                   Preview
trace A                                  trace A
  orders publish        PRODUCER           send orders            PRODUCER
                                             └─ process orders    CONSUMER
trace B                                  trace B
  orders receive        CONSUMER           poll orders            CLIENT
    └─ orders process   CONSUMER             (link → send orders)
         (link → orders publish)
```

在预览版中，process span 即使以 send span 为父级，也会通过 link 指向该 send span。poll span 现在独立代表客户端操作，其 kind 从 `CONSUMER` 变为 `CLIENT`。

Receive span 仍需显式开启（opt-in）。对于 2.32.0 中的 Kafka，启用 receive 遥测也会一并启用 poll 时长 metrics。若未启用，预览版仍会在处理期间记录消费消息计数以及处理时长。对于原本就会发出旧 messaging metrics 的产品（如 Pulsar），约定变化如下：

| 旧 metric                    | 预览版 metric                         |
| ---------------------------- | ------------------------------------- |
| `messaging.publish.duration` | `messaging.client.operation.duration` |
| `messaging.receive.duration` | `messaging.client.operation.duration` |
| `messaging.receive.messages` | `messaging.client.consumed.messages`  |
| _（无）_                     | `messaging.client.sent.messages`      |
| _（无）_                     | `messaging.process.duration`          |

Kafka 在这个表中获得了预览版 instruments；它之前并不发出这里列出的旧 instruments。不要期望 `messaging/dup` 为 Kafka 生成两套。

### 捕获设置与插桩默认值

预览版不仅会改名，还会增加或移除遥测。假设你的应用已经使用 SLF4J key-value 对，把 `order.id` 与 `customer.tier` 作为结构化字段附着在日志消息上。启用总开关预览后，这些字段可能无需单独启用捕获就会出现在导出的日志里。MDC 仍需单独配置，并且需显式开启。

如果只想从这些结构化字段中捕获 `order.id`：

**环境变量：**

```text
OTEL_INSTRUMENTATION_COMMON_LOGGING_STRUCTURED_ATTRIBUTES_INCLUDED=order.id
```

**声明式配置：**

```yaml
instrumentation/development:
  java:
    common:
      logging:
        structured_attributes:
          included: [order.id]
```

通用的 `.included` / `.excluded` 选择器取代了旧的按来源区分的 structured-field 捕获设置，后者在预览模式下会被忽略。迁移时请复查发出的字段：新选择器支持 glob 模式，因此 `*` 表示「全部包含」。迁移其他使用字面名称列表的捕获设置时（例如 messaging 的 `capture-headers`），把 `*` 抄进对应的 `.included` 选择器可能会扩大捕获范围。

其他默认值变化可能在遥测中或启动时显现：

| 启用预览后你可能注意到                     | 需要检查什么                                                     |
| ------------------------------------------ | ---------------------------------------------------------------- |
| 额外的结构化日志属性                       | 复查通用的 `.included` / `.excluded` 选择器                      |
| Hibernate、Hystrix 或 Twilio span 消失     | 这些插桩默认关闭；按需显式重新启用                               |
| 使用 Zipkin exporter 时 agent/SDK 初始化失败 | 预览模式下 Zipkin exporter 支持已移除；请切换到 OTLP            |

### 身份捕获

如果你捕获用户身份属性，除了查询之外还要更新捕获设置。总开关预览会忽略旧的 `otel.instrumentation.common.enduser.*.enabled` 设置。捕获仍需显式开启：对需要的字段使用 `otel.instrumentation.common.user.name.enabled=true` 与 `otel.instrumentation.common.user.roles.enabled=true`。

- `enduser.id` 变成 `user.name`。
- `enduser.role`（逗号分隔的字符串）变成 `user.roles`（字符串数组）。
- `enduser.scope` 没有替代项，不再被捕获。

### 致扩展与发行版维护者

扩展与发行版的维护者也应测试预览版：invokedynamic 插桩成为默认，这会改变插桩类与 helper 类的加载方式。

## 借助 AI 完成迁移

[OpenTelemetry Ecosystem Explorer](https://explorer.opentelemetry.io/) 提供按版本区分的插桩元数据，可以帮助 AI agent 识别名称、类型和单位的变化。把它与你捕获的 `/dup` 遥测结合，确认 value 的变化，然后让 agent 起草仪表盘和告警的更新。

<details>
<summary>可适配你自己技术栈的示例 prompt</summary>

```text
Help migrate my dashboards and alerts to the Java agent 3.0 preview.

Agent version, libraries, and preview settings: <details>
Queries and backend naming conventions: <files or examples>
Baseline and preview telemetry: <files or samples>

Use the OpenTelemetry Ecosystem Explorer (https://explorer.opentelemetry.io/)
metadata for my version and my telemetry. Check the emission conditions against
my settings; use upstream sources to verify mappings the metadata cannot prove.

Return a cited old-to-new mapping and draft query changes. Check names, types,
values, and units; flag trace-shape or capture changes separately. Mark missing
or conflicting evidence VERIFY, including unavailable version metadata. Do not
assume missing metadata means no change. Preserve query intent and flag any
backend naming assumptions. Do not apply changes.
```

</details>

在应用之前，请用真实数据复核提议的改动。

## 告诉我们你发现了什么

请[提 issue](https://github.com/open-telemetry/opentelemetry-java-instrumentation/issues)，附上你的 agent 版本、配置、受影响的库版本，以及一小段异常行为的示例。现在测试，能让我们在 3.0 成为默认之前解决问题。

---

## 总结

**关键结论**

- 在 3.0 之前，某些行为仍可能变化，但你现在就可以在新行为成为默认值之前预览它
- 如果某些东西坏了，而你无法判断是约定变化还是默认值变化导致的，就先关掉总开关，并从第 1 步的设置中移除 /dup，单独测试新约定
- 3.0 改变了遥测内容、配置方式以及插桩默认值

**行文脉络**

- 试用预览版
- 需要检查什么
- 借助 AI 完成迁移
- 告诉我们你发现了什么

*（本段由正文结构与核心要点自动整理。）*

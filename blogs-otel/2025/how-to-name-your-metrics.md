# 如何为你的指标命名

> 原文标题：How to Name Your Metrics
> 原文链接：https://opentelemetry.io/blog/2025/how-to-name-your-metrics/
> 发布日期：2025

---

## 核心要点

- 核心原则与 span 命名相同：将服务名等上下文信息放在属性中，而非指标名称中
- 传统监控系统（如 Kubernetes）将组件名嵌入指标名（如 apiserver_request_total），导致后端混乱、聚合困难、供应商锁定
- 单位也应作为元数据而非名称后缀
- 遵循 {verb} {object} 模式和语义约定，使指标可跨服务聚合、仪表板可重用、命名空间清晰

## 导读

指标（metrics）是可观测性的量化骨干——那些告诉我们系统性能如何的数字。这是我们 OpenTelemetry 命名系列的第三篇文章；我们已经探讨了[如何命名 span](https://opentelemetry.io/blog/2025/how-to-name-your-spans/) 和[如何用有意义的属性丰富它们](https://opentelemetry.io/blog/2025/how-to-name-your-span-attributes/)。现在让我们来谈谈命名那些重要的度量的艺术。（全文分 9 个小节展开。）

---

与讲述发生了什么的 span 不同，指标告诉我们的是数量：有多少、多快、多少。但问题是——给它们起好名字与给 span 命名同样关键，我们学到的原则在这里同样适用。“谁”仍属于属性，而非名称。

## 从传统系统学习

在深入 OpenTelemetry 最佳实践之前，让我们看看传统监控系统如何处理指标命名。以 Kubernetes 为例。它的指标遵循如下模式：

- `apiserver_request_total`
- `scheduler_schedule_attempts_total`
- `container_cpu_usage_seconds_total`
- `kubelet_volume_stats_used_bytes`

注意到模式了吗？**组件名 + 资源 + 动作 + 单位**。服务或组件名直接内置在指标名中。这种方式在数据模型较简单、存储上下文选项有限时是合理的。

但这带来几个问题：

- **可观测性后端杂乱**：每个组件都有自己的指标命名空间，难以在数十或数百个相似命名的指标中找到正确的那个。
- **聚合不灵活**：难以跨不同组件对指标求和。
- **供应商锁定**：指标名与具体实现绑定。
- **维护开销**：新增服务需要新的指标名。

## 核心反模式：服务名出现在指标名中

这是 OpenTelemetry 指标最重要的原则：**不要在指标名中包含你的服务名**。

假设你有一个支付服务。你可能想创建这样的指标：

- `payment.transaction.count`
- `payment.latency.p95`
- `payment.error.rate`

不要这样做。服务名已通过 `service.name` 资源属性作为上下文提供。应改为：

- `transaction.count`，带 `service.name=payment`
- `http.server.request.duration`，带 `service.name=payment`
- `error.rate`，带 `service.name=payment`

为什么这样更好？因为现在你可以轻松跨所有服务聚合：

```promql
sum(transaction.count)  // 所有服务的所有交易
sum(transaction.count{service.name="payment"})  // 仅支付交易
```

如果每个服务都有自己的指标名，你需要知道每个服务名才能构建有意义的仪表板。而用干净的名字，一个查询适用于一切。

## OpenTelemetry 的丰富上下文模型

OpenTelemetry 指标受益于我们在 span 属性文章中讨论过的同一[丰富上下文模型](https://opentelemetry.io/docs/specs/otel/common/#attribute)。我们不必把一切塞进指标名，而是有多个可承载上下文的层级：

### 传统方式（Prometheus 风格）：

```promql
payment_service_transaction_total{method="credit_card",status="success"}
user_service_auth_latency_milliseconds{endpoint="/login",region="us-east"}
inventory_service_db_query_seconds{table="products",operation="select"}
```

### OpenTelemetry 方式：

```yaml
transaction.count
- Resource: service.name=payment, service.version=1.2.3, deployment.environment.name=prod
- Scope: instrumentation.library.name=com.acme.payment, instrumentation.library.version=2.1.0
- Attributes: method=credit_card, status=success

auth.duration
- Resource: service.name=user, service.version=2.0.1, deployment.environment.name=prod
- Scope: instrumentation.library.name=express.middleware
- Attributes: endpoint=/login, region=us-east
- Unit: ms

db.client.operation.duration
- Resource: service.name=inventory, service.version=1.5.2
- Scope: instrumentation.library.name=postgres.client
- Attributes: db.sql.table=products, db.operation=select
- Unit: s
```

这种三层分离遵循 OpenTelemetry 规范的 **Events → Metric Streams → Timeseries** 模型，上下文流经多个层级，而非被塞进名称中。

> 💡 **译注**：OpenTelemetry 指标上下文分三层：Resource（资源，描述被监测实体，如 `service.name`）、Scope（插桩范围，描述产生指标的库）、Attributes（属性，描述具体数据点）。这种分层让指标名保持低基数（cardinality），同时保留丰富的可过滤、可聚合的上下文。

## 单位：也别放在名称里

正如我们学到服务名不属于指标名，**单位也不属于那里**。

传统系统常在名称中包含单位，因为它们缺少恰当的单位元数据：

- `response_time_milliseconds`
- `memory_usage_bytes`
- `throughput_requests_per_second`

OpenTelemetry 将单位作为元数据，与名称分离：

- `http.server.request.duration`，单位 `ms`
- `system.memory.usage`，单位 `By`
- `http.server.request.rate`，单位 `{request}/s`

这种方式有几个好处：

1. **干净名称**：没有丑陋后缀污染你的指标名。
2. **标准化单位**：遵循[统一度量单位代码（UCUM）](https://opentelemetry.io/docs/specs/semconv/general/metrics/#instrument-units)。
3. **后端灵活性**：系统可自动处理单位转换。
4. **一致约定**：与 OpenTelemetry [语义约定](https://opentelemetry.io/docs/specs/semconv/general/metrics/)对齐。

规范建议使用不带前缀的单位，如 `By`（字节）而非 `MiBy`（mebibytes），除非有技术原因不这样做。

## 实用命名指南

创建指标名时，在合适的地方应用我们在 span 学到的同一 `{verb} {object}` 原则：

1. **聚焦操作**：被度量的是什么？
2. **不是操作者**：谁在度量？
3. **遵循语义约定**：可用时使用[既定模式](https://opentelemetry.io/docs/specs/semconv/general/metrics/)。
4. **单位作为元数据**：不要在名称后缀单位。

以下是遵循 OpenTelemetry [语义约定](https://opentelemetry.io/docs/specs/semconv/general/metrics/)的示例：

- `http.server.request.duration`（不是 `payment_http_requests_ms`）
- `db.client.operation.duration`（不是 `user_service_db_queries_seconds`）
- `messaging.client.sent.messages`（不是 `order_service_messages_sent_total`）
- `transaction.count`（不是 `payment_transaction_total`）

## 真实迁移示例

| 传统方式（上下文 + 单位在名称中）       | OpenTelemetry（干净分离）                                                     | 为什么更好                                     |
| :-------------------------------------- | :---------------------------------------------------------------------------- | :--------------------------------------------- |
| `payment_transaction_total`             | `transaction.count` + `service.name=payment` + 单位 `1`                       | 可跨服务聚合                                   |
| `user_service_auth_latency_ms`          | `auth.duration` + `service.name=user` + 单位 `ms`                             | 标准操作名，正确单位元数据                      |
| `inventory_db_query_seconds`            | `db.client.operation.duration` + `service.name=inventory` + 单位 `s`          | 遵循语义约定                                   |
| `api_gateway_requests_per_second`       | `http.server.request.rate` + `service.name=api-gateway` + 单位 `{request}/s` | 干净名称，正确速率单位                          |
| `redis_cache_hit_ratio_percent`         | `cache.hit_ratio` + `service.name=redis` + 单位 `1`                           | 比率是无量纲的                                 |

## 干净命名的好处

将上下文与指标名分离提供了具体的技术优势，改善查询性能和运维工作流。第一个好处是跨服务聚合。像 `sum(transaction.count)` 这样的查询返回所有服务的数据，无需你知道或维护服务名列表。在有 50 个微服务的系统中，这意味着一个查询而非 50 个，且当你添加第 51 个服务时该查询不会失效。

这种一致性使仪表板可跨服务复用。为认证服务的 HTTP 请求监控构建的仪表板无需修改即可用于支付服务、库存服务或任何其他提供 HTTP 服务的组件。你编写一次查询——`http.server.request.duration` 按 `service.name` 过滤——到处应用。不再维护数十个几乎相同的仪表板。一些可观测性供应商现在更进一步，基于语义约定指标名自动生成仪表板——当你的服务发出 `http.server.request.duration`，平台知道该指标适合哪些可视化和聚合。

干净命名还减少指标命名空间的杂乱。考虑一个平台，有数十个服务各自定义自己的指标。用传统命名，你的指标浏览器显示数百个服务特定变体：`apiserver_request_total`、`payment_service_request_total`、`user_service_request_total`、`inventory_service_request_total` 等。找到正确的指标变成在冗余变体中滚动和搜索的练习。用干净命名，你有一个指标名（`request.count`），属性承载上下文。这让指标发现直观——找到你需要的度量，然后按你关心的服务过滤。

当单位是元数据而非名称后缀时，单位处理变得系统化。可观测性平台可自动执行单位转换——根据对可视化最有意义的方式，在同一图表中把同一持续时间指标显示为毫秒，在另一图表中显示为秒。指标保持为 `request.duration`，带单位元数据 `ms`，而非两个独立指标 `request_duration_ms` 和 `request_duration_seconds`。

这种方式还确保手动和自动插桩之间的兼容性。当你遵循 `http.server.request.duration` 这样的语义约定时，你的自定义指标与自动插桩库生成的指标对齐。这创建了一致的数据模型，查询在手动和自动插桩的服务上都有效，工程师无需记住哪些指标来自哪个来源。

## 需避免的常见陷阱

工程师常将部署特定信息直接嵌入指标名，创建像 `user_service_v2_latency` 这样的模式。当版本 3 部署时这会失效——每个引用该指标名的仪表板、告警和查询都必须更新。实例特定的名称如 `node_42_memory_usage` 也有同样问题。在动态扩展的集群中，你最终会得到代表同一度量的数百个不同指标名，无法编写简单的聚合查询。

环境特定的前缀导致类似的维护问题。名为 `prod_payment_errors` 和 `staging_auth_count` 的指标，无法编写一个跨环境有效的查询。为生产环境监控的仪表板无法不经修改就用于预发布。当你需要在环境间比较指标时——常见的调试任务——你必须编写明确引用每个环境指标名的复杂查询。

指标名中的技术栈细节为未来迁移埋下隐患。名为 `nodejs_payment_memory` 的指标在你用 Go 重写服务时变得具有误导性。类似地，`postgres_user_queries` 在你迁移到其他数据库时需要重命名。这些技术特定名称也阻碍你编写跨使用不同技术栈的服务（即使它们执行相同业务功能）的查询。

将业务领域与基础设施指标混在一起，违反了系统做什么和系统如何做之间的分离。像 `ecommerce_cpu_usage` 这样的指标将业务目的（电商）与技术度量（CPU 使用率）混为一谈。这让在不同业务领域间复用基础设施监控变得更难，并复杂化同一基础设施服务多个业务功能的多租户部署。

在指标名中包含单位——`latency_ms`、`memory_bytes`、`count_total`——在 OpenTelemetry 提供正确单位元数据的现在造成冗余。它还阻止自动单位转换。用 `request_duration_ms` 和 `request_duration_seconds` 作为独立指标，你需要为不同时间尺度编写不同查询。用带单位元数据的单一 `request.duration` 指标，可观测性平台自动处理转换。

模式很清晰：随部署、实例、环境或版本变化的上下文属于属性，而非指标名。指标名应标识你度量什么。其他一切——谁度量、在哪运行、是哪个版本——放入属性层，在那里可按需过滤、分组和聚合。

## 培养更好的指标

就像我们之前在本系列中讲到的 span 一样，命名良好的指标是给你和你的团队未来自己的礼物。它们在事故中提供清晰，支持强大的跨服务分析，使你的可观测性数据真正有用而非只是体量庞大。

关键洞见与我们在 span 中学到的一样：**关注点分离**。指标名描述你度量什么。上下文——谁度量、在哪、何时、如何——生活在 OpenTelemetry 提供的丰富属性层级中。

在我们下一篇文章中，我们将深入**指标属性**——让指标真正强大的上下文层。我们将探讨如何结构化不属于名称的丰富上下文信息，以及如何在信息量与基数（cardinality）关注之间取得平衡。

在那之前，请记住：一个干净的指标名就像一条精心打理的花园小径——它带你准确到达你需要去的地方。

---

## 总结

**关键结论**

- 核心原则与 span 命名相同：将服务名等上下文信息放在属性中，而非指标名称中
- 传统监控系统（如 Kubernetes）将组件名嵌入指标名（如 apiserver_request_total），导致后端混乱、聚合困难、供应商锁定
- 单位也应作为元数据而非名称后缀

**行文脉络**

- 从传统系统学习
- 核心反模式：服务名出现在指标名中
- OpenTelemetry 的丰富上下文模型
- 单位：也别放在名称里
- 实用命名指南
- 真实迁移示例
- 干净命名的好处
- 需避免的常见陷阱

*（本段由正文结构与核心要点自动整理。）*

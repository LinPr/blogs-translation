# OpenTelemetry 遇上 Prometheus：通过 resource attribute promotion 实现更好的集成

> 原文标题：OpenTelemetry with Prometheus: better integration through resource attribute promotion
> 原文链接：https://grafana.com/blog/opentelemetry-with-prometheus-better-integration-through-resource-attribute-promotion/
> 发布日期：2025-05-21

---


## 核心要点

- 随着 3.0 版本的发布，Prometheus 稳固地确立了它作为 OpenTelemetry 首选指标数据库的地位
- 也就是 P95，代表这些请求的耗时（即延迟或响应时间）
- 为解决这些痛点，Prometheus 引入了提升资源属性的能力
- 这些属性也可以通过支持工单自定义
- service.namespace：用于区分服务分组，避免不同团队的服务之间命名冲突。团队名或域（例如 "webshop"）是典型例子

## 导读

随着 3.0 版本的发布，Prometheus 稳固地确立了它作为 OpenTelemetry 首选指标数据库的地位。为了[集成这两个开源项目](https://grafana.com/blog/2024/11/06/prometheus-3.0-and-opentelemetry-a-practical-guide-to-storing-and-querying-otel-data/?pg=opentelemetry-with-prometheus-better-integration-through-resource-attribute-promotion&plcmt=in-text)投入了大量工作，其中包括一个让我们非常兴奋的 Prometheus 重大增强：resource attribute promotion。（全文分 5 个小节展开。）

---

如果你是 Grafana Cloud 用户，resource attribute promotion 默认已启用，并且已经可以在 [Grafana Metrics Drilldown](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/metrics/?pg=blog&plcmt=body-txt) 这类可视化界面以及 [Lightweight APM for OpenTelemetry dashboard](https://grafana.com/grafana/dashboards/22784-lightweight-apm-for-opentelemetry/?pg=blog&plcmt=body-txt) 这类社区 dashboard 中使用。

当然，新特性伴随新的最佳实践。本文中我们将探讨：

- resource attribute promotion 解决了哪些挑战
- 它如何简化 dashboard 创建与指标探索
- 它如何促进 Prometheus 指标、Grafana Loki 日志与 Grafana Tempo Trace——或任何第三方日志与 Trace——之间的无缝关联

## 应对 OpenTelemetry 与 Prometheus 集成的挑战

这两个项目之间的互操作性需求是明确的：根据我们[第三份年度可观测性调查](https://grafana.com/observability-survey/?pg=blog&plcmt=body-txt#open-source)，近四分之三的组织都在某种程度上同时使用两者，且大多数在增加投入。但尽管 Prometheus 对 OpenTelemetry 的集成已经很强，仍存在一些挑战，包括：

- **dashboard 过滤难以应对 OpenTelemetry 语义约定**：在创建 dashboard 时按 `deployment.environment.name`、`service.name` 或 `service.namespace` 这类核心 OpenTelemetry 属性过滤，往往需要绕路，因为这些 OpenTelemetry 属性并未直接提升为指标上的 label。这通常得借助非 OpenTelemetry 标准的 `job` 与 `instance` label，或者对 `target_info` 指标做复杂 join。
- **指标探索受限**：基于 `service.version` 或 `cloud.availability_zone` 这类常用维度做切片切块式的指标探索一直很笨拙。同样因为那些属性没被提升为指标上的 label，需要对 `target_info` 指标做复杂 join。

为解决这些痛点，Prometheus 引入了[提升资源属性](https://prometheus.io/docs/guides/opentelemetry/#promoting-resource-attributes)的能力。Prometheus OTLP 端点的这一特性会把一组预定义的 OpenTelemetry 资源属性提升为指标 label，这样在写查询、搭 dashboard 时它们就唾手可得。

也不必担心要重写你过去做的一切。resource attribute promotion 向后兼容：现有查询、dashboard 与告警无需修改即可继续工作。唯一要注意的是使用 [Grafana Adaptive metrics](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-metrics/?pg=blog&plcmt=body-txt) 这类指标聚合方案的用户，他们应更新针对 `instance` label 的聚合规则，并把标识服务实例的资源属性（如 `service_instance_id` 或 `k8s_pod_name`）加进去。

## 启用 resource attribute promotion

首先，确保你已采用 Prometheus 的 OTLP 端点来摄取 OpenTelemetry 指标，从而省去在 OpenTelemetry Collector 或 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=opentelemetry-with-prometheus-better-integration-through-resource-attribute-promotion&plcmt=in-text) 中用 Prometheus Remote Write exporter 做从 OpenTelemetry 到 Prometheus 格式转换的步骤。

然后在 Prometheus OTLP 端点上激活 resource attribute promotion。对 Grafana Cloud 用户，resource attribute promotion 已启用，默认属性列表如下：

- `service.name`
- `service.namespace`
- `service.instance.id`
- `service.version`
- `cloud.availability_zone`
- `cloud.region`
- `container.name`
- `deployment.environment`
- `deployment.environment.name`
- `k8s.cluster.name`
- `k8s.container.name`
- `k8s.cronjob.name`
- `k8s.daemonset.name`
- `k8s.deployment.name`
- `k8s.job.name`
- `k8s.namespace.name`
- `k8s.pod.name`
- `k8s.replicaset.name`
- `k8s.statefulset.name`

这些属性也可以通过支持工单自定义。

如果你使用 Prometheus 或 Grafana Mimir（OSS 或 [Grafana Enterprise Metrics](https://grafana.com/products/cloud/metrics/?pg=blog&plcmt=body-txt)），可以用 `promote_resource_attributes` 配置块配置这个列表：

```yaml
otlp:
  keep_identifying_resource_attributes: true
  promote_resource_attributes:
    - service.instance.id
    - service.name
    - service.namespace
    - service.version
    - cloud.availability_zone
    - cloud.region
    - container.name
    - deployment.environment
    - deployment.environment.name
    - k8s.cluster.name
    - k8s.container.name
    - k8s.cronjob.name
    - k8s.daemonset.name
    - k8s.deployment.name
    - k8s.job.name
    - k8s.namespace.name
    - k8s.pod.name
    - k8s.replicaset.name
    - k8s.statefulset.name
```

无论你使用 OSS 还是 Grafana Cloud，我们都建议启用 `keep_identifying_resource_attributes`，以便同时在 `target_info` 指标上保留 `service_name`、`service_namespace` 与 `service_instance_id`——这对 dashboard 过滤器非常方便（见下）。

该特性可按你的环境按相应步骤启用：

- 在 Grafana Cloud 上，请提交支持工单来激活 `keep_identifying_resource_attributes`。
- 使用 Prometheus 时，参照[这些说明](https://prometheus.io/docs/guides/opentelemetry/)。
- 使用 Mimir 时，参照[这些说明](https://grafana.com/docs/mimir/latest/configure/configuration-parameters/?pg=blog&plcmt=body-txt)。

## 更丰富的社区 dashboard

一旦启用了 resource attribute promotion 与 `keep_identifying_resource_attributes`，你就可以立即通过 Grafana 社区获得更丰富的 OpenTelemetry 原生 dashboard，例如 [Lightweight APM for OpenTelemetry](https://grafana.com/grafana/dashboards/22784-lightweight-apm-for-opentelemetry/?pg=blog&plcmt=body-txt)。

该 dashboard 提供简化的 APM 体验，包括服务选择器、入站 HTTP/RPC 操作的 RED 指标、出站 HTTP/RPC/数据库调用的 RED 指标，以及日志与 Trace 关联！

## resource attribute promotion 的最佳实践

resource attribute promotion 为 dashboard 与 PromQL 查询开启了新潜力。不过，它也需要你调整思路。下面我们过几条最佳实践，帮你充分利用这一能力。

### 全面采用 OpenTelemetry 语义约定，摆脱 Prometheus 命名约定

resource attribute promotion 让你无需在 dashboard 与 PromQL 查询中使用继承自 Prometheus 命名约定的 `job` 与 `instance` label。这样就能全面采用 OpenTelemetry 语义约定及其属性：`service.namespace`、`service.name` 与 `service.instance.id`。

为说明差别，我们先看一个过去不得不把 OpenTelemetry 语义约定与 Prometheus 的 `job`、`instance` label 混用的例子。

dashboard 过滤器需要放在 `job` label 上：

而 PromQL 查询运行在 `job` 与 `instance` label 上：

```promql
http_server_request_duration_seconds_count{
   job="webshop/fraud-detection",
   instance="inst-123"}
```

现在看看同一个例子在 resource attribute promotion 下启用的原生体验——用 OpenTelemetry 的 `service.namespace`、`service.name` 与 `service.instance.id` 属性替代 Prometheus 的 `job` 与 `instance` label。

dashboard 过滤器放在 OpenTelemetry 的 `service.namespace` 与 `service.name` 属性上：

而 PromQL 查询运行在 OpenTelemetry 的 `service.name`、`service.namespace` 与 `service.instance.id` 属性上：

```promql
http_server_request_duration_seconds_count{
   service_namespace="webshop",
   service_name="fraud-detection",
   service_instance_id="inst-123"}
```

Grafana 的 [Lightweight APM for OpenTelemetry 社区 dashboard](https://grafana.com/grafana/dashboards/22784-lightweight-apm-for-opentelemetry/?pg=blog&plcmt=body-txt)提供了更多这类简化过滤器与查询的示例。

### 始终用 `deployment.environment.name` 与 `service.namespace` 提供部署详情

始终为可选的 `deployment.environment.name` 与 `service.namespace` 属性定义值，以简化 dashboard 管理并标准化告警。

这样使用这些属性：

- `deployment.environment.name`：部署环境名称（例如 "production"、"staging"）。
- `service.namespace`：用于区分服务分组，避免不同团队的服务之间命名冲突。团队名或域（例如 "webshop"）是典型例子。

### 丰富被提升的属性

通过加入你特有的域属性（例如组织相关信息）来增强标准 OpenTelemetry 资源属性，并在 resource attribute promotion 中使用它们。

### Prometheus 与 Loki 对齐

我们的开源日志聚合系统 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)也通过 `otlp_config/default_resource_attributes_as_index_labels` 配置支持 resource attribute promotion（见[此处](https://grafana.com/docs/loki/latest/configure/?pg=blog&plcmt=body-txt#distributor)）。让 Prometheus 指标与 Loki 日志中被提升的资源属性保持一致，关联会更简单。

### 同时保留 OpenTelemetry 与 Prometheus 命名约定：`service_name`、`service_instance_id`、`job` 与 `instance`

把 OpenTelemetry 的 `service_name`、`service_instance_id` 约定与 Prometheus 的 `job`、`instance` label 结合看起来可能冗余，因为它们本就重叠（`job=$service_namespace/$service_name`，`instance=$service_instance_id`）。然而，这种有意的重复提供了最优平衡：既增强 OpenTelemetry 的原生性，又通过保留 `job` 与 `instance` 维持向后兼容。性能影响可忽略不计，因为它不影响指标基数。目前还没有选项可以禁用 `job` 与 `instance` label 的生成，因为它们是 OpenTelemetry 到 Prometheus 映射规范的必要组成部分。

### 替换掉在 OpenTelemetry collector 与 Alloy pipeline 中已有的资源属性提升阶段

通过 OpenTelemetry Collector 与 Alloy pipeline 中的 transform 阶段手动把 OpenTelemetry 资源属性提升为 Prometheus label，这种做法曾被广泛采用。通常是用 [OpenTelemetry Collector Transform Processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/transformprocessor) 把资源属性复制到指标属性中。

这些实现会与 Prometheus OTLP 端点中实现的 resource attribute promotion 无缝共存，即便两层互相重复。不过我们建议你逐步"清理" OpenTelemetry pipeline，移除 collector 里这些手动的资源属性提升阶段。这样最终你应当只在 Prometheus OTLP 端点处理提升。

## OpenTelemetry 指标的常见 PromQL 查询

OpenTelemetry 指标的一致性使得 PromQL 查询可以标准化与复用——而 resource attribute promotion 进一步简化了这一过程。

这种标准化对 RED 指标尤其有用。RED 是一组用于监控服务健康与性能的关键指标，代表：

- **Rate**：每秒请求数
- **Errors**：其中失败的请求数
- **Duration**：这些请求耗时（即延迟或响应时间）

下面是一些可用于 HTTP server RED 指标的可复用 PromQL 查询示例，它们同样可用于 HTTP client、RPC、消息与数据库 client 指标。

### 请求速率

即每秒请求数。以下是跨所有 HTTP 操作聚合的请求速率查询：

```promql
(sum(rate(
    http_server_request_duration_seconds_count{
        deployment_environment_name=~"$deployment_environment_name",
        service_namespace=~"$service_namespace",
        service_name="$service_name"}
    [$__rate_interval]
)) by (deployment_environment_name, service_namespace, service_name))
```

下面按 HTTP 操作拆开：

```promql
sum by (operation) (
    label_join(
        rate(http_server_request_duration_seconds_count{
            deployment_environment_name=~"$deployment_environment_name",
            service_namespace=~"$service_namespace",
            service_name="$service_name"}
        [$__rate_interval]),
        "operation",
        " ",
        "http_request_method",
        "http_route"
    )
)
```

### 错误率

即每秒失败的请求数。以下是跨所有 HTTP 操作聚合的错误率查询：

```promql
(sum by(deployment_environment_name, service_namespace, service_name)
(rate(http_server_request_duration_seconds_count{
    deployment_environment_name=~"$deployment_environment_name",
    service_namespace=~"$service_namespace",
    service_name="$service_name",
    http_response_status_code=~"5.."}
    [$__rate_interval])) * 100)
/
sum by(deployment_environment_name, service_namespace, service_name)
(rate(http_server_request_duration_seconds_count{
    deployment_environment_name=~"$deployment_environment_name",
    service_namespace=~"$service_namespace",
    service_name="$service_name"}
    [$__rate_interval])
)
```

下面按 HTTP 操作拆开：

```promql
(sum by (operation) (
    label_join(
        rate(http_server_request_duration_seconds_count{
            deployment_environment_name=~"$deployment_environment_name",
            service_namespace=~"$service_namespace",
            service_name="$service_name",
            http_response_status_code=~"5.."}
            [$__rate_interval]),
        "operation",
        " ",
        "http_request_method",
        "http_route"
    )
)
/
sum by (operation) (
    label_join(
        rate(http_server_request_duration_seconds_count{
            deployment_environment_name=~"$deployment_environment_name",
            service_namespace=~"$service_namespace",
            service_name="$service_name"}
            [$__rate_interval]),
        "operation",
        " ",
        "http_request_method",
        "http_route"
    )
)
) or (0 *
sum by (operation) (
    label_join(
        rate(http_server_request_duration_seconds_count{
            deployment_environment_name=~"$deployment_environment_name",
            service_namespace=~"$service_namespace",
            service_name="$service_name"}
            [$__rate_interval]),
        "operation",
        " ",
        "http_request_method",
        "http_route"
    )
)
)
```

### 时长的 95 分位与平均值

也就是 P95，代表这些请求的耗时（即延迟或响应时间）。以下是跨所有 HTTP 操作聚合的 P95 与平均值查询：

```promql
# P95
histogram_quantile(
    0.95,
    sum by(le, deployment_environment_name, service_namespace, service_name)
    (rate(
        http_server_request_duration_seconds_bucket{
            deployment_environment_name=~"$deployment_environment_name",
            service_namespace=~"$service_namespace",
            service_name="$service_name"}
        [$__rate_interval]
    ))
)

# Average
avg by(deployment_environment_name, service_namespace, service_name) (
    rate(http_server_request_duration_seconds_sum{
        deployment_environment_name=~"$deployment_environment_name",
        service_namespace=~"$service_namespace",
        service_name="$service_name"}
    [$__rate_interval]))
/
avg by(deployment_environment_name, service_namespace, service_name) (
    rate(http_server_request_duration_seconds_count{
        deployment_environment_name=~"$deployment_environment_name",
        service_namespace=~"$service_namespace",
        service_name="$service_name"}
    [$__rate_interval]))
```

下面按 HTTP 操作拆开：

```promql
P95
histogram_quantile(
    0.95,
    sum by (le, operation) (
        label_join(
        rate(http_server_request_duration_seconds_bucket{
            deployment_environment_name=~"$deployment_environment_name",
            service_namespace=~"$service_namespace",
            service_name="$service_name"}[$__rate_interval]),
        "operation",
        " ",
        "http_request_method",
        "http_route"
        )
    )
)
```

### 其它常用查询

更多针对常用 OpenTelemetry 指标的 PromQL 查询在 Grafana [Lightweight APM for OpenTelemetry dashboard](https://grafana.com/grafana/dashboards/22784-lightweight-apm-for-opentelemetry/?pg=blog&plcmt=body-txt)中提供，包括针对以下指标的查询：

- **HTTP 指标**（[规范](https://opentelemetry.io/docs/specs/semconv/http/)）：`http.server.request.duration` 与 `http.client.request.duration`
- **RPC 指标**（[规范](https://opentelemetry.io/docs/specs/semconv/rpc/rpc-metrics/)）：`rpc.server.duration` 与 `rpc.client.duration`
- **消息指标**（[规范](https://opentelemetry.io/docs/specs/semconv/messaging/messaging-metrics/)）：`messaging.client.operation.duration`
- **数据库指标**（[规范](https://opentelemetry.io/docs/specs/semconv/database/database-metrics/)）：`db.client.operation.duration`

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册！*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)

---

下图示意 resource attribute promotion 在数据流中的作用位置：

```
 应用（OTel SDK）          Collector / Alloy            Prometheus OTLP 端点
 ┌────────────────┐      ┌──────────────────┐      ┌─────────────────────────┐
 │ Resource 属性  │      │ 收到 OTLP 数据    │      │ 收到 OTLP 数据          │
 │  service.name  │      │  不做格式转换     │      │  promote_resource_      │
 │  service.       │─────▶│  （直接透传）     │─────▶│  attributes 命中的属性   │
 │  namespace     │ OTLP │                  │ OTLP │  → 变成指标 label        │
 │  k8s.pod.name  │      │ 过去：Transform   │      │  keep_identifying_       │
 │  cloud.region  │      │ Processor 手动复制│      │  resource_attributes     │
 └────────────────┘      └──────────────────┘      │  → 保留在 target_info    │
                                                    └────────────┬────────────┘
                                                                 ▼
                                        ┌────────────────────────────────────┐
                                        │ 指标样本                           │
                                        │  http_server_request_duration_...  │
                                        │   {service_name="fraud-detection", │
                                        │    service_namespace="webshop",    │
                                        │    service_instance_id="inst-123", │
                                        │    job="webshop/fraud-detection",  │
                                        │    instance="inst-123"}            │
                                        │   ← 新属性与原 job/instance 并存   │
                                        └────────────────────────────────────┘
```

> 💡 **译注**：理解这一特性的关键，是分清 OpenTelemetry 数据模型的**两层结构**：Resource 属性（描述"谁产生的"，如服务名、集群、Pod）与数据点属性（描述"这一次测量"，如 HTTP 方法、状态码）。Prometheus 只有扁平的 label 一层，所以过去 Resource 属性要么被丢弃、要么塞进 `target_info` 这个特殊指标等着 join。promotion 就是把选定的 Resource 属性**直接摊平到每条序列的 label 上**，省掉 join。

> 💡 **译注**：注意文中"向后兼容"与"仍保留 `job`/`instance`"这两句话合起来的含义：指标序列上会**同时**出现 `service_name` 与 `job`，两者语义重叠。这不是冗余设计失误，而是迁移期必须的——存量 dashboard 与告警依赖 `job`，一旦删掉就会大面积失效。代价是每条约序列多两个 label，但 label 名和值都固定，不增加基数。

> 💡 **译注**：Adaptive Metrics 用户的注意事项值得单独强调。这个产品靠**丢弃高基数 label** 来降本，默认逻辑是针对 `instance` 做聚合。如果服务实例的标识从 `instance` 迁到了 `service_instance_id`/`k8s_pod_name`，而聚合规则没跟着改，结果就是——你以为已经聚合掉的高基数维度，以另一个名字继续存在，账单不降反升。

> 💡 **译注**：OpenTelemetry 指标名会先做一次规范化：点号 `.` 变下划线 `_`。所以查询里写的是 `http_server_request_duration_seconds_count`，而规范里叫 `http.server.request.duration`；同理 `service.name` 属性在 label 上写作 `service_name`。写 PromQL 时按 label 形式写，读 SemConv 文档时按点号形式读，别被这个映射绕晕。

---

## 总结

**关键结论**

- 随着 3.0 版本的发布，Prometheus 稳固地确立了它作为 OpenTelemetry 首选指标数据库的地位
- 也就是 P95，代表这些请求的耗时（即延迟或响应时间）
- 为解决这些痛点，Prometheus 引入了提升资源属性的能力

**行文脉络**

- 应对 OpenTelemetry 与 Prometheus 集成的挑战
- 启用 resource attribute promotion
- 更丰富的社区 dashboard
- resource attribute promotion 的最佳实践
- OpenTelemetry 指标的常见 PromQL 查询

*（本段由正文结构与核心要点自动整理。）*

# Grafana Drilldown：指标的可观测性 OpenTelemetry 一流支持现已可用

> 原文标题：Grafana Drilldown: First-class OpenTelemetry support now available for metrics
> 原文链接：https://grafana.com/blog/grafana-drilldown-first-class-opentelemetry-support-now-available-for-metrics/
> 发布日期：2025-03-11

---


## 核心要点

- 这种情况下，如果缺失，我们建议用 k8s.pod.uid 来定义 service.instance.id
- 这就带来一个问题：label values 端点是一个 GET 请求，参数长度限制约 2048 字符
- 超出字符上限会返回 414 URI Too Long 错误
- 跨 Prometheus label 与 OpenTelemetry resource attribute 的统一过滤
- 用户可能把 resource attribute 直接提升到指标上，从而不再需要与 target_info 做 join

## 导读

这种情况下，如果缺失，我们建议用 k8s.pod.uid 来定义 service.instance.id；这就带来一个问题：label values 端点是一个 GET 请求，参数长度限制约 2048 字符；超出字符上限会返回 414 URI Too Long 错误。全文分 3 个小节展开。

---

> 注：本文所述的 OpenTelemetry 体验在 Grafana Metrics Drilldown 中已被弃用。请使用下面的文档，通过 [Grafana Mimir](https://grafana.com/docs/mimir/latest/configure/configure-otel-collector/?pg=blog&plcmt=body-txt/#work-with-default-opentelemetry-labels) 与 [Prometheus](https://prometheus.io/docs/guides/opentelemetry/#promoting-resource-attributes) 把 OpenTelemetry resource attribute 提升为指标 label。

当我们推出 [Grafana Drilldown](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/?pg=blog&plcmt=body-txt)——我们那套免查询（queryless）、让遥测洞察更快更易得的使用体验——时，我们首先聚焦 Prometheus，因为它在存储时间序列数据方面过去是、现在依然是如此出色的方案。但随着行业持续演进，另一个开源项目开始成为现代可观测性的又一个标准：OpenTelemetry。

我们坚信 OpenTelemetry，也坚信要支持社区的需求——这就是为什么我们很高兴宣布，作为 Grafana Drilldown 应用套件一部分的 [Metrics Drilldown](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/metrics/?pg=blog&plcmt=body-txt)，现在在免查询体验中支持 OpenTelemetry resource attribute。我们采取了一种有洞察力的指标探索方式：把 OpenTelemetry resource attribute 与 Prometheus label 无缝整合。关键创新包括：

- 可通过单一界面访问的可配置 OpenTelemetry 体验
- 跨 Prometheus label 与 OpenTelemetry resource attribute 的统一过滤
- 面向复杂指标 join 的智能查询插值
- 自动的上下文感知指标过滤与拆分

通过把 OpenTelemetry resource attribute 管理的技术复杂性抽象掉，你用最少的工程投入就能获得对分布式系统性能更深、更精确的洞察。

## Metrics Drilldown：让 Prometheus + OpenTelemetry 变简单

如今大多数组织都在某种程度上[同时使用 OpenTelemetry 与 Prometheus](https://grafana.com/observability-survey/2024/?pg=grafana-drilldown-first-class-opentelemetry-support-now-available-for-metrics&plcmt=in-text#oss-is-the-de-facto-approach-to-observability)，但让两者协同工作并不总是容易。首先，搭建 Prometheus 并查询 OpenTelemetry 的 label（attribute）就是件有挑战的事。而使用 OpenTelemetry 暴露的 resource 虽然很棒，但在查询里使用它们需要相当高的知识水平。就连专家也不喜欢写那种从 OpenTelemetry resource 中获取洞察所需的查询。

![](https://grafana.com/media/blog/2025/03/drilldown-otel/drilldown-otel-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

但 Metrics Drilldown（前身为 Explore Metrics）会自动查询 Prometheus，它还会自动写出按 OpenTelemetry resource 过滤与拆分所需的查询。这使得体验优雅得多，也非常适合那些不想写复杂 join 查询、也不想啃这两个项目细节的人。

> **注：** Traces Drilldown 原生支持 OpenTelemetry。Profiles Drilldown 中的支持目前为实验性（Experimental），我们也在改进 Logs Drilldown 中的 OpenTelemetry 支持。

### 如何使用 Metrics Drilldown 中新的 OpenTelemetry 支持

在监控分布式系统中的微服务时，写包含 OpenTelemetry resource attribute 作为过滤条件的 Prometheus 查询极有帮助。我们用一个实际例子来说明。

设想你正在排查一个大型电商应用中的延迟上升问题，该应用有数十个微服务，部署在不同区域的多个 Kubernetes 集群中。用户反馈结账变慢，但你需要快速定位问题出在哪里。

不做 resource attribute 过滤的话，你可能会跑一个像这样的基础查询：

```
http_server_duration_seconds{operation="/api/checkout"} > 2
```

但它会把所有环境中、所有服务的所有实例的高延迟指标都返回，让你难以隔离问题。

相反，你可以[把 OpenTelemetry resource attribute 加为过滤条件](https://prometheus.io/docs/guides/opentelemetry/#including-resource-attributes-at-query-time)：

```
http_server_duration_seconds{operation="/api/checkout", job="payment-service", instance="pod-123"} * on(job, instance) target_info{deployment_environment="production", k8s_cluster="prod-us-west"}
```

用这些过滤条件，你可以：

1. 定位到特定服务（payment-service）
2. 聚焦特定基础设施（prod-us-west 集群）
3. 按部署环境过滤（production vs staging）
4. 纳入其他上下文信息，例如服务版本、云厂商或区域

这个聚焦的查询帮你快速判断延迟问题仅局限于某个区域的 payment 服务，而不是全系统问题，大幅减少排查时间、加快事故解决。

现在有了 Metrics Drilldown 中一流的 OpenTelemetry 支持，设想你只是选了 `k8s_cluster` label、选好集群，join 查询就已经替你写好了！

> 💡 **译注**：这里的关键是 `target_info` 这个由 Prometheus 自动生成的"资源信息指标"。OTel 的 resource attribute（如 `k8s_cluster`、`deployment_environment`）并不落在业务指标上，而是单独存放在 `target_info` 中，靠 `job`/`instance` 做 join。所以任何"按 resource attribute 过滤"的查询，本质上都是一个 `* on(job, instance) target_info{...}` 的向量匹配。

## 我们是如何加入一流的 OpenTelemetry 支持的

"一流的支持"意味着在 Metrics Drilldown 中，OpenTelemetry resource 被完全当作指标 label 对待。你不必写复杂查询，也不必构建变量来暴露它们的 OpenTelemetry resource attribute。

为了让你省事，我们自动抓取 attribute 并写出复杂查询。更多细节如下：

- OpenTelemetry resource attribute 与 Prometheus label 出现在同一个过滤器中。
- 每一类过滤条件都会被自动、正确地插值到 Metrics Drilldown 生成的查询中：
  - Prometheus label 在所选指标上过滤
  - OpenTelemetry resource attribute 在 `target_info` 指标上过滤，而该指标会与被选指标做 join
  - 示例：`my_metric{metric_filters_here:"value"} * on (job, instance) target_info{otel_resource_attribute_filter: "value"}`
- 如果某个 attribute 同时存在于所选指标与 `target_info` 上，我们在该指标上过滤。
- 拆分某个指标时，我们可能按 Prometheus label 拆分，也可能按 resource attribute 拆分——两者都自动完成。

关于 OpenTelemetry resource attribute 在 Prometheus 中的工作机制，详见：[Prometheus and OpenMetrics Compatibility | OpenTelemetry](https://opentelemetry.io/docs/specs/otel/compatibility/prometheus_and_openmetrics/#resource-attributes-1)

![](https://grafana.com/media/blog/2025/03/drilldown-otel/drilldown-otel-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

下图示意 Drilldown 生成查询的方式：

```
   用户在 UI 上操作
   ┌──────────────────────────────┐
   │ 选择指标 http_server_duration│
   │ Filter: k8s_cluster=prod-us  │
   │         deployment_env=prod  │
   └──────────────┬───────────────┘
                  ▼
   ┌──────────────────────────────────────────────────────┐
   │ Metrics Drilldown 查询生成器                         │
   │  ├ Prometheus label   → 写在业务指标的花括号里       │
   │  └ OTel resource attr → 写在 target_info 的花括号里  │
   └──────────────┬───────────────────────────────────────┘
                  ▼
   my_metric{...} * on (job, instance) target_info{...}
                  │
                  ▼
            Prometheus / Mimir
```

## 需要留意的特殊情况

如你所见，我们非常兴奋能把这项能力加入 Metrics Drilldown，也迫不及待想看到你开始使用。话虽如此，我们的开发仍处于早期，有些用例会给用户带来挑战。我们会持续迭代，但眼下这里列出用户可能遇到的障碍以及我们建议的规避方式。

### 缺少唯一标识符

当一个 job 或 instance 缺失时会怎样？OpenTelemetry 会把 `service.instance.id` 映射到 instance label。在 Kubernetes 中，[service.instance.id](http://service.instance.id) 可能没有被定义。这种情况下，如果缺失，我们建议用 `k8s.pod.uid` 来定义 `service.instance.id`。

### 把 resource attribute 直接提升到指标上

用户可能把 resource attribute 直接提升到指标上，从而不再需要与 `target_info` 做 join。这会在 Prometheus 中造成一种有趣的情况——Prometheus 可以接受来自众多 exporter 的指标。在 Metrics Drilldown 中，只要某个 resource attribute 同时出现在 `target_info` 与指标上，我们优先使用被提升的 label，并用它来过滤与聚合。

### Explore metrics 与指标列表

在 Metrics Drilldown 中，我们给用户展示一个指标列表，并提供常规的 label 过滤来缩小这个列表。我们采用的方法是调用 Prometheus 的 label values 端点，把所选过滤条件放在 match 参数里。

![](https://grafana.com/media/blog/2025/03/drilldown-otel/drilldown-otel-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

但如果我们用 resource attribute 过滤列表呢？如果某个 resource attribute 没有被提升到指标上，我们就必须用 `target_info` 指标上的信息来缩小指标列表。做法是取出 `target_info` 中所有能与指标 join 的唯一标识符，这意味着我们会构建一份 job 与 instance label 值列表。这些 job 与 instance 值可以传给 label values 端点以取回指标名。

这就带来一个问题：label values 端点是一个 GET 请求，参数长度限制约 2048 字符。在很多 Prometheus 实例中，job 与 instance 值可能多到超出 label values 请求的字符上限。超出字符上限会返回 `414 URI Too Long` 错误。

我们当前的解决方案是在 label values 端点的 match 参数中截断 join 与 instance 值。随后我们会提示列表因这一原因而被缩减。我们建议用户增加更多 resource attribute 过滤条件。*

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、Dashboard 等等最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 这种情况下，如果缺失，我们建议用 k8s.pod.uid 来定义 service.instance.id
- 这就带来一个问题：label values 端点是一个 GET 请求，参数长度限制约 2048 字符
- 超出字符上限会返回 414 URI Too Long 错误

**行文脉络**

- Metrics Drilldown：让 Prometheus + OpenTelemetry 变简单
- 我们是如何加入一流的 OpenTelemetry 支持的
- 需要留意的特殊情况

*（本段由正文结构与核心要点自动整理。）*

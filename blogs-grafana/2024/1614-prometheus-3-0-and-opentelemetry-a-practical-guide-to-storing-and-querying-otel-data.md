# Prometheus 3.0 与 OpenTelemetry：存储和查询 OTel 数据的实用指南

> 原文标题：Prometheus 3.0 and OpenTelemetry: a practical guide to storing and querying OTel data
> 原文链接：https://grafana.com/blog/prometheus-3-0-and-opentelemetry-a-practical-guide-to-storing-and-querying-otel-data/
> 发布日期：2024-11-07

---


## 核心要点

- 平均请求转换时间下降了 40%，内存占用平均降低了 59%
- 要理解两者的差别，想象一个每 15 秒增加 5 的计数器
- 随着 Prometheus 3.0 发布（目前处于 release candidate 阶段），在 Prometheus 内部存储和查询 OpenTelemetry 数据将比以往更容易
- Prometheus 3.0 将带来 UTF-8 支持！
- emetry 的良好后端，这就是我们要加入 UTF-8 支持的原因

## 导读

过去一年里，为了让 Prometheus 更好地与 [OpenTelemetry](https://grafana.com/opentelemetry-report/?pg=prometheus-3-0-and-opentelemetry-a-practical-guide-to-storing-and-querying-otel-data&plcmt=in-text) 配合，我们投入了大量工作——这一动向也反映出[同时依赖这两个开源项目](https://grafana.com/observability-survey/2024/?pg=prometheus-3-0-and-opentelemetry-a-practical-guide-to-storing-and-querying-otel-data&plcmt=in-text#oss-is-the-de-facto-approach-to-observability)的工程师和开发者越来越多。（全文分 5 个小节展开。）

---

历史上，Prometheus 用户在处理 OpenTelemetry 数据时（反过来也一样）会遇到不少挑战，包括：

- 如何正确处理 resource attribute
- 指标名、属性名与属性值的 UTF-8 支持
- 推送（OpenTelemetry）vs 拉取（Prometheus）模型
- 累积（cumulative，Prometheus 或 OTel）vs 增量（delta，仅 OTel）时间性（temporality）

我们很高兴地说，随着 Prometheus 3.0 发布（目前处于 release candidate 阶段），在 Prometheus 内部存储和查询 OpenTelemetry 数据将比以往更容易。本文基于我们最近在 [PromCon 2024 的演讲](https://www.youtube.com/watch?v=nUFSugrTGW8)，带你走一遍如何把两者更好地集成。

## Resource attributes

在 OpenTelemetry 中，[resource](https://opentelemetry.io/docs/concepts/resources/) 以 resource attribute（本质上是键值对）的形式表示产生遥测的实体。在把 OpenTelemetry 数据摄入 Prometheus 时，维护这些属性可能很有挑战。

为了解决这个问题，我们建议把 OTel resource attribute 提升（promote）为 Prometheus 的指标标签。这种方式对应 Prometheus 历史上把抓取目标（scraping target）复制为标签的做法。

唯一需要注意的是，不要提升太多，因为每个指标上标签过多会导致性能问题，你也会看到大量 UI 杂乱。按我们的经验，以下是应该考虑提升的最常见属性列表：

- `service.instance.id`
- `service.name`
- `service.namespace`
- `cloud.availability_zone`
- `cloud.region`
- `container.name`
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

另一种做法是在查询时提升标签。resource attribute 已经被自动编码为 `target_info` 指标的标签，所以你可以通过 PromQL join 把它们包含进查询。

这样做的好处是你不必在摄入时就决定要包含哪些 resource attribute。然而 join 查询比较棘手，而且如果有一个或多个 resource attribute 发生变化，你可能会遇到冲突。

为了解决这个问题，我们创建了一个新的 PromQL 函数 `info`，它作为实验性功能包含在 Prometheus 3.0 中。`info` 提供了容易得多的用户体验，因为它只是一个简单的函数调用，你不必知道要 join 的指标名（`target_info`），也不必知道共享标签（`job` 和 `instance`）。它还有性能优势，因为它只取回带有正确 job 与 instance 标签的 `target_info` 时间序列。

作为潜在的长期方案，我们也在考虑把 OpenTelemetry 属性作为原生元数据持久化到 Prometheus 中。目前我们正在评估若干关于建立元数据存储的提案，所以在朝这个目标推进的过程中，非常欢迎社区反馈。

## OTLP 支持

OpenTelemetry 协议（[OTLP](https://opentelemetry.io/docs/specs/otel/protocol/)）端点现在在数据摄入方面已经稳定。用户现在可以依赖 OpenTelemetry 的默认 exporter，例如 [OTLP/HTTP exporter](https://github.com/open-telemetry/opentelemetry-collector/blob/main/exporter/otlphttpexporter/README.md)，而不必使用那些维护状况可能不佳的自定义 exporter。而且，使用 OTLP exporter 还能让他们整条遥测流水线保持 OTel 原生。我们简单看看这还会在哪些方面让你的 Prometheus 用户生活更轻松。

> **注意：** 由于 Prometheus 可以在无认证的情况下工作，这类功能默认是关闭的，以避免接受意外的（以及不受欢迎的）流量。要启用它，你需要打开 `--web.enable-otlp-receiver` 参数。

如上一节所述，你可以在摄入时提升 resource attribute。我们在配置文件中新增了一节，你可以用 OTLP 端点来让这个过程更容易：

```
otlp:
  resource_attributes:
    - service.instance.id
    - deployment.environment.name
    - k8s.cluster.name
    - ...
```

可以放心用它来列出你希望出现在指标中的 resource attribute。默认它不会提升任何东西，因此你不会碰到夸张的基数或 UI/UX 问题。我们建议你回顾上一节的推荐列表，把想要的加进配置文件。

我们也强烈建议启用乱序摄入（out-of-order ingestion）。这是因为 OTel collector 鼓励对指标做批量处理——一旦你有了多个副本，它们不会彼此协调发送数据，你自然会遇到乱序的指标。

最后我们要特别指出：Prometheus 现在独立维护自己的 OTLP 到 Prometheus 的转换代码。两个社区都为这个项目投入了大量工作，这对 Prometheus maintainer 是极大的帮助。目前我们已经看到，**平均请求转换时间下降了 40%**，**内存占用平均降低了 59%**。所以虽然用户不会立刻感受到这个变化的直接影响，但它能让 maintainer 腾出精力去做其他项目，最终带来更好的整体体验。

## Delta 时间性

在监控中，有两种被广泛接受的时间性：累积（cumulative）与增量（delta）。要理解两者的差别，想象一个每 15 秒增加 5 的计数器。

这就是拉取式 Prometheus 中我们看到的情况——你总是暴露指标并取得累积值。这种固定间隔是 `rate()` 和 `increase()` 这类函数所必需的。但在 delta 下，你看到的是相对上一次观测的差值，所以你需要完全不同的函数来遍历数据。

OpenTelemetry 同时支持累积与增量时间性，但 Prometheus 中默认是累积。所以如果你来自像 Grafana 这样的累积式系统，你没问题。但如果你在处理 Datadog 或 Graphite 这样的 delta 系统，就可能遇到问题。

为解决这个问题，我们建议在 OpenTelemetry Collector 中使用 [delta 转 cumulative processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/processor/cumulativetodeltaprocessor/README.md)，它会取出样本、做聚合，并按固定间隔产出累积值。

我们也考虑过给 Prometheus 加上 delta 时间性。目前支持 delta 摄入的工作在[这里](https://github.com/prometheus/prometheus/pull/15165)推进中。

## UTF-8

Prometheus 3.0 将带来 UTF-8 支持！为什么这很重要：下面的例子展示了 OpenTelemetry 用户（以及来自其他监控系统的人）刚开始用 Prometheus 时常遇到的错误：

来自 Graphite 或 Datadog 等其他平台的人习惯用点号（`.`）之类的分隔符。OTel 规范接受 UTF-8，意味着任何字符都合法。我们希望 Prometheus 成为 OpenTelemetry 的良好后端，这就是我们要加入 UTF-8 支持的原因。

这在 Prometheus 3.0 中默认启用，但与 OpenTelemetry 的完整互操作还需要更多工作。例如，已经有人在开发一个功能开关，让你在通过 OTLP 端点写入时，可以决定是想保留发送的任何字符，还是改为强制使用经典 Prometheus 命名约定。

这个话题我们很快会有更多内容。

## 展望

如果你想进一步了解这些话题，我们还在 [Prometheus 文档里发布了一份指南](https://prometheus.io/docs/guides/opentelemetry/)，覆盖本文讨论的所有主题。目前它只是一个简单的起点，但我们承诺在未来几个月更多功能可用时保持更新。

虽然我们对 Prometheus 3.0 的所有改进都很兴奋，但这肯定不是终点。我们致力于让这套方案能够规模化运作，这将是未来开发的一大重点。最终，我们的目标是让 Prometheus 成为 OpenTelemetry 指标的最佳开源存储，所以如果你想帮忙实现这一点，欢迎贡献！如果你对从哪里开始有疑问，可以在 CNCF Slack 频道（[#prometheus-dev](https://cloud-native.slack.com/archives/C01AUBA4PFE)）里提问。

如果你下周在 KubeCon + CloudNativeCon North America 2024 现场并且想当面聊，请关注 [庆祝 Prometheus 3.0：与 maintainer 深入探讨](https://kccncna2024.sched.com/event/1howl/celebrating-prometheus-30-a-deep-dive-with-the-maintainers-kemal-akkoyun-falai-josh-abreu-grafana-labs?iframe=no&w=100%25&sidebar=yes&bg=no)，它由同为 Grafana 人的 Richard "RichiH" Hartmann 和 Josue (Josh) Abreu 主讲。

下图示意 OTLP 数据进入 Prometheus 时的三个关键转换点：

```
   OTel SDK / Collector                                Prometheus 3.0
  ┌──────────────────────┐                        ┌────────────────────────┐
  │ metrics（OTLP）       │                        │ OTLP receiver          │
  │  · resource attrs    │──── OTLP/HTTP ────────▶│ （需 --web.enable-     │
  │  · UTF-8 名称         │                        │   otlp-receiver）      │
  │  · delta 或 cumulative│                        └───────────┬────────────┘
  └──────────────────────┘                                    │
                                                              ▼
                        ┌──────────────────────────────────────────────────┐
                        │ OTLP → Prometheus 转换（Prometheus 自维护代码）     │
                        │  ① 指标名/标签名：UTF-8 与时序库转义                │
                        │  ② resource attrs：按配置提升为标签                 │
                        │     otlp.resource_attributes: [...]               │
                        │     未提升的 → 留在 target_info 指标里              │
                        │  ③ temporality：delta 需先在 Collector 侧转累积     │
                        └───────────────────┬──────────────────────────────┘
                                            ▼
                        ┌──────────────────────────────────────────────────┐
                        │ TSDB（建议开启 out-of-order ingestion）            │
                        └───────────────────┬──────────────────────────────┘
                                            ▼
                        ┌──────────────────────────────────────────────────┐
                        │ PromQL                                            │
                        │  直接查： up{service_name="api"}                   │
                        │  查未提升属性： info(up{...}, {k8s_cluster_name=..})│
                        └──────────────────────────────────────────────────┘
```

> 💡 **译注**：`info()` 函数解决的是一个很实际的可用性问题。以前要在查询里用上 resource attribute，你得手写 `* on(job, instance) group_left(k8s_cluster_name) target_info`，一旦某个 `target_info` 标签变化就会匹配失败。`info()` 把这个 join 封装起来并做了性能优化——它只取相关 `target_info` 序列。注意它目前在 3.0 里是**实验性**的，需要开启对应实验特性才能用。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace、仪表盘等的最简单方式。我们有一个慷慨的永久免费层，以及适配各种用例的套餐。* *[现在免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 平均请求转换时间下降了 40%，内存占用平均降低了 59%
- 要理解两者的差别，想象一个每 15 秒增加 5 的计数器
- 随着 Prometheus 3.0 发布（目前处于 release candidate 阶段），在 Prometheus 内部存储和查询 OpenTelemetry 数据将比以往更容易

**行文脉络**

- Resource attributes
- OTLP 支持
- Delta 时间性
- UTF-8
- 展望

*（本段由正文结构与核心要点自动整理。）*

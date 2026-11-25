# 如何用 OpenTelemetry 与 Grafana Alloy 大规模地把 delta 转成 cumulative

> 原文标题：How to use OpenTelemetry and Grafana Alloy to convert delta to cumulative at scale
> 原文链接：https://grafana.com/blog/how-to-use-opentelemetry-and-grafana-alloy-to-convert-delta-to-cumulative-at-scale/
> 发布日期：2024-11-26

---


## 核心要点

- 原因在于 delta 采样——其他一些非 Prometheus 的可观测性工具使用它——报告的是某个测量值的相对变化量，例如 +3、-7 等
- 相反，Prometheus 使用的 cumulative 采样表达的是完全相同的信息，但它以相对于某个任意聚合区间的「绝对值」形式给出，例如 10、4
- 讨论过这个话题，我也在 OTel Community Day 2024 上讲过
- sh0rez/deltatocumulative-scaling
- 在这个例子里，worker 的数量先从 2 扩到 3，再扩到 5，然后缩回 2

## 导读

借助 [OpenTelemetry](https://grafana.com/oss/opentelemetry?pg=blog&plcmt=body-txt) 和 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt)（我们对 OpenTelemetry Collector 的发行版），从其他厂商迁移过来会容易得多。（全文分 4 个小节展开。）

---

但如果你来自使用不同时序性（temporality）的平台，比如 [Datadog](https://grafana.com/blog/2024/06/18/translate-datadog-metrics-into-otlp-with-the-opentelemetry-collector-and-grafana-alloy/?pg=blog&plcmt=body-txt) 或 Dynatrace，那么在接入 Grafana Cloud 这类类 Prometheus 生态时就会碰到一个挑战：你的指标含义和以前一样，但看起来就是不对。

原因在于 delta 采样——其他一些非 Prometheus 的可观测性工具使用它——报告的是某个测量值的相对变化量，例如 +3、-7 等。

相反，Prometheus 使用的 cumulative 采样表达的是完全相同的信息，但它以相对于某个任意聚合区间的「绝对值」形式给出，例如 10、4。

考虑下面这个示例时间序列（用 OTel 的说法叫 stream）：

|  |  |  |  |  |  |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 时间 | 10 | 20 | 30 | 40 | 50 | 60 | 70 | 80 | 90 | 100 |
| Cumulative | 12 | 14 | 14 | 17 | 10 | 4 | 13 | 18 | 22 | 24 |
| Delta | +12 | +2 | +0 | +3 | -7 | -6 | +9 | +5 | +4 | +2 |

我们之前在 Grafana Labs 博客上[更详细地讨论过这个话题](https://grafana.com/blog/2023/09/26/opentelemetry-metrics-a-guide-to-delta-vs.-cumulative-temporality-trade-offs/?pg=blog&plcmt=body-txt)，我也在 OTel Community Day 2024 上讲过。

幸运的是，Alloy（以及 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/)）[最近](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/34747)在这个场景上的处理能力大幅提升！

这是因为 Grafana Labs 团队向上游[贡献](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/30705)了 [`deltatocumulative`](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/deltatocumulativeprocessor) processor，补上了把 delta 样本送往 Prometheus 或 Grafana Cloud 这类 cumulative 后端所缺的那一块。

## 转换 delta 指标

把一串 delta 样本转换成对应的 cumulative，其底层数学并不复杂。

考虑下面这个简化算法：

在处理一次 metrics 写入请求时，它遍历样本列表。对每个 delta 的增量或减量，把这个量加到该 stream 的最后一个值上（如果这是有史以来第一个样本，则加到一个零值上）。

结果现在就是一个正确的 cumulative 样本了，因为它是随时间累积（相加）出来的。这些值会被存进 processor 供下次聚合使用，同时也被传递给 metrics pipeline 中的下一个 consumer。

（要始终正确地做到这点，还需要一些时间戳和边界情况的处理，但这抓住了基本思路。）

处理过程的状态变化如下：

```
 写入请求 #1        写入请求 #2        写入请求 #3
 delta: +12        delta: +2         delta: -7
      │                 │                  │
      ▼                 ▼                  ▼
┌──────────────────────────────────────────────────┐
│ Processor 内部 state（按 series 保存）           │
│   series A: 12  ──▶  14  ──▶  10                 │
└──────────────────────────────────────────────────┘
      │                 │                  │
      ▼                 ▼                  ▼
 cumulative 输出: 12   14                10
```

### 有状态性的角色

然而不幸的是，上面这个操作有个很大的前提：它是**有状态的**。

看到算法里不断交互的那个 *Processor state* 了吗？这份状态是 collector 必须保存在内存中的。而且由于这必须按 series 分别进行，某个时间序列的**每一个样本**都必须发送到和上一个样本**完全相同的 collector 实例**上。

这可不太利于横向扩展，对吧？

## 引入负载均衡

幸运的是，正好有另一个组件满足这类需求：[`loadbalancing`](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/loadbalancingexporter) exporter。

它最近获得了基于 [`streamID`](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/34086) 的路由支持，正好做了我们需要的事：它总是把同一时间序列的样本发往固定的 collector endpoint。

为了利用这一点，我们搭建一个两层 collector 部署：

> *为简洁起见，下面的片段只包含最重要的部分。完整配置见* *[GitHub](https://github.com/sh0rez/deltatocumulative-scaling)**:*

sh0rez/deltatocumulative-scaling

```
        应用集群（产生 delta）                 router                 worker
      ┌──────────────┐                ┌──────────────┐      ┌──────────────┐
      │ app ×4       │──OTLP/HTTP────▶│ loadbalancing│─────▶│ worker #1    │
      └──────────────┘                │ routing_key: │      │ deltatocumul.│──┐
                                      │   streamID   │      └──────────────┘  │
                                      │ resolver: dns│      ┌──────────────┐  │
                                      │  host: worker│─────▶│ worker #2    │  │
                                      └──────────────┘      │ deltatocumul.│──┤
                                         无状态             └──────────────┘  │
                                                                             ▼
                                                                  ┌────────────────────┐
                                                                  │ prometheusremote   │
                                                                  │ write → 后端       │
                                                                  └────────────────────┘
                                         有状态（按 series 粘性路由）
```

### 使用容器

我用 [Docker Compose](https://docs.docker.com/compose) 来创建上面部署中的容器，但也可以用任何系统实现，包括 Kubernetes：

```yaml
services:
    # application generating delta metrics, writes to router using OTLP
    app:
        build: ./deltagen
        environment:
            OTEL_EXPORTER_OTLP_ENDPOINT: http://router:4318
            OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE: delta
        scale: 4

    # stateless collector, routing incoming metrics to workers based on stream-id
    router:
        image: otel/opentelemetry-collector-contrib:0.112.0
        volumes:
            - ./loadbal.yml:/etc/otelcol-contrib/config.yaml
        scale: 1

    # stateful collector, converting from delta to cumulative and remote_writing to prometheus
    worker:
        image: otel/opentelemetry-collector-contrib:0.112.0
        volumes:
            - ./worker.yml:/etc/otelcol-contrib/config.yaml
        scale: 2
```

这给了我们若干生成 metrics 的应用实例、一个负载均衡器，以及两个 worker。

Docker Compose 还会自动配置好 Docker DNS 服务器，使得 `nslookup router` 返回两个实例的 IP。

### 配置：负载均衡器

我们的应用通过 OTLP 发送 metrics，但任何其他 receiver 也可以：

```yaml
receivers:
    otlp:
        protocols:
            http:
                endpoint: 0.0.0.0:4318
```

接着，配置 `loadbalancing` exporter 做按 series 的粘性路由：

```yaml
exporters:
    loadbalancing:
        routing_key: streamID # load-balance on a per-stream basis
        resolver:
            dns:
                hostname: worker # send to a stable worker of the pool
        protocol:
            otlp:
                tls:
                    insecure: true # for testing, properly configure TLS in production
```

这里用的是 `dns` resolver，它通过对主机名 `worker` 做 DNS A 记录查询来发现 worker 实例。

Docker Compose 配置了内置的 Docker DNS 服务器，使得查询服务名时总是返回所有实例 IP。在 Kubernetes 里用 [headless Service](https://kubernetes.io/docs/concepts/services-networking/service/#headless-services) 也能达到同样效果。

### 配置：worker

worker 通过 OTLP gRPC 从 router 接收样本，转换成 cumulative，再转发给 collector 支持的某个后端（例如 Grafana Cloud）。

```yaml
receivers:
    otlp:
        protocols:
            grpc:
                endpoint: 0.0.0.0:4317
```

`deltatocumulative` processor 开箱即用。更多配置选项见[它的文档](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/deltatocumulativeprocessor#configuration)。

```yaml
processors:
    deltatocumulative: {}
```

一旦转换成 cumulative，样本就可以交给任何支持 cumulative 时序性的 exporter 使用，例如 [`prometheusremotewrite`](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/prometheusremotewriteexporter) exporter。

```yaml
exporters:
    prometheusremotewrite:
        endpoint: http://prometheus:9090/api/v1/write
        resource_to_telemetry_conversion:
            enabled: true
```

## 运行 processor

启动之后，用下面这条查询就能清楚看到数据点在不同 worker 之间的均匀分布：

```promql
rate(otelcol_receiver_accepted_metric_points[1m])
```

在这个例子里，worker 的数量先从 2 扩到 3，再扩到 5，然后缩回 2。

这些实例来去之间通过 DNS 被发现，`loadbalancing` 始终在它们之间均匀分配负载。

负载均衡器（红线）则从 1 扩到 2 再缩回。

观察 `deltatocumulative`，可以看到内存中被跟踪的 stream。它们在五分钟未收到新样本后被丢弃。

## 展望

这里面大部分都是早期工作，才刚刚发布给更广泛的社区。

我们非常欢迎任何形式的测试和反馈。不要犹豫，随时[提交 issue](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/new/choose)、在 Slack 上交流（Grafana 社区 Slack 和 CNCF Slack 都有 #opentelemetry 频道），甚至贡献 PR。

等它成熟后，我们会探索降低运维复杂度的办法，例如把这套功能直接做进 Prometheus 的 [OTLP receiver](https://github.com/prometheus/prometheus/pull/12571) 或 Grafana Cloud 这类后端。

> 💡 **译注**：这篇的核心矛盾是「无状态的水平扩展」与「有状态的计算」之间的冲突。`deltatocumulative` processor 必须记住某条 series 的累计值，所以同一 series 的样本不能随便散到不同实例上，否则每个实例都从零开始加，结果全错。`loadbalancing` exporter 的 `routing_key: streamID` 就是用一致性哈希把「同一 stream」钉到「同一 worker」上，代价是扩缩容时会有少量 series 短暂重新分配——扩容那一刻部分计数器会重置，这也是为什么文中说「等成熟后再把它做进后端」。另外注意 `OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE: delta` 这个环境变量：它决定了 SDK 以哪种时序性导出，而 OTel 规范里 cumulative 是默认值，delta 需要显式指定。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等的最简单方式。我们提供慷慨的永久免费层和面向各种用例的套餐。* *[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 原因在于 delta 采样——其他一些非 Prometheus 的可观测性工具使用它——报告的是某个测量值的相对变化量，例如 +3、-7 等
- 相反，Prometheus 使用的 cumulative 采样表达的是完全相同的信息，但它以相对于某个任意聚合区间的「绝对值」形式给出，例如 10、4
- 讨论过这个话题，我也在 OTel Community Day 2024 上讲过

**行文脉络**

- 转换 delta 指标
- 引入负载均衡
- 运行 processor
- 展望

*（本段由正文结构与核心要点自动整理。）*

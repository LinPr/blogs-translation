# 用 Grafana Cloud Agent 与 Grafana Tempo 做链路追踪

> 原文标题：Tracing with the Grafana Cloud Agent and Grafana Tempo
> 原文链接：https://grafana.com/blog/tracing-with-the-grafana-cloud-agent-and-grafana-tempo/
> 发布日期：2020-11-18

---

## 核心要点

- Grafana Agent 从 v0.8 起内置 tracing 管线：在配置文件里加一个 `tempo` 块，就能接收 span 并写进 Tempo。
- 支持五种入口——Jaeger、Kafka、OpenCensus、OTLP、Zipkin，但只开放 tracing 类 receiver；metrics 与 logs 仍走 Agent 原有的 Prometheus / Loki 通路。
- `tempo.configs` 下有五个部件：`receivers`、`attributes`、`scrape_configs`、`batch`、`remote_write`，顺序即数据流顺序。
- `scrape_configs` 复用 Prometheus SD：按发送方 IP 匹配已发现目标，自动给 span 补上 namespace / pod / container 等标签。
- `remote_write` 是 OTel OTLP exporter 的包装，因此可以发往任何支持 OTLP 的后端，不限于 Tempo。
- 重试时间不能拍脑袋调大：后端故障时会迅速填满 span 队列，把 Agent 撑到 OOM。

## 导读

Grafana Agent 最初只是个「省内存的 remote_write 客户端」，到 2020 年底已经把 tracing 也纳入了同一份配置。这篇回答的是：怎么让 Agent 收 span、怎么给 span 打上和指标一致的标签、怎么控制推送节奏。结论是配置面很小（一个 `tempo` 块加五段内容），真正的难点在最后一公里——队列与重试参数设错，后端一抖 Agent 就先倒下。读完你会拿到一份可以直接照抄的配置骨架，以及三个容易踩的坑：只开 tracing receiver 的取舍、SD 靠 IP 匹配的前提、以及重试与内存的取舍。

---

**编者注：代码片段于 2021-06-23 更新。**

今年 3 月，我们[推出](https://grafana.com/blog/2020/03/18/introducing-grafana-cloud-agent-a-remote_write-focused-prometheus-agent-that-can-save-40-on-memory-usage/)了 Grafana Agent，它是 Prometheus 的一个子集，为托管指标而构建。它大量复用了 Prometheus 里久经考验的同一批代码，能省下 40% 的内存占用。

上线以来，我们一直在给 Agent 加功能。现在有了 clustering 机制、更多 Prometheus exporter，以及对 Loki 的支持。

最新的功能：[Grafana Tempo](https://grafana.com/blog/2020/10/27/announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system/)！一个易运维、高可扩展、高性价比的分布式追踪系统。

本文将介绍如何配置 Agent 采集 trace 并发送到 [Tempo](https://grafana.com/oss/tempo/)。

## 配置 Tempo 支持

在已有的 Agent 配置文件里加上 tracing 支持很简单，只需要加一个 `tempo` 块。熟悉 OpenTelemetry Collector 的人会认出下面这段配置里的不少设置：

```
# other Agent settings
tempo:
  configs:
    - name: default
      receivers:
        jaeger:
          protocols:
            thrift_compact:
      attributes:
        actions:
          - action: upsert
            key: env
            value: prod
      remote_write:
        - endpoint: tempo-us-central1.grafana.net:443
          basic_auth:
            username: 12345
            # Replace <Grafana API Key> below with an API key that
            # has the "Metrics Publisher" role
            password: <Grafana API Key>
```

**Receivers** 让 Grafana Agent 能从多种系统接收 tracing 数据。目前支持从 [Jaeger](https://github.com/open-telemetry/opentelemetry-collector/blob/master/receiver/jaegerreceiver/README.md)、[Kafka](https://github.com/open-telemetry/opentelemetry-collector/blob/master/receiver/kafkareceiver/README.md)、[OpenCensus](https://github.com/open-telemetry/opentelemetry-collector/blob/master/receiver/opencensusreceiver/README.md)、[OTLP](https://github.com/open-telemetry/opentelemetry-collector/blob/master/receiver/otlpreceiver/README.md) 和 [Zipkin](https://github.com/open-telemetry/opentelemetry-collector/blob/master/receiver/zipkinreceiver/README.md) 接收 span。

> 💡 **译注**：OpenTelemetry Collector 本身既能配 metrics、logs 的 receiver，也能配 tracing 的 receiver；Agent 这里只挑走 tracing 的那几个，是一种刻意的减法。原因是 Agent 已经有 Prometheus（指标）和 Loki（日志）两条成熟通路，再开一套 OTel 的 metrics/logs receiver，等于同一份数据有两条写入路径、两套标签语义，运维成本翻倍而收益为零。代价是：如果你想把 OTel 的 metrics 也发进 Grafana Cloud，得单独走 Prometheus remote_write 那条路。

虽然 OpenTelemetry Collector 允许你配置 metrics 和 logging 的 receiver，我们目前只暴露 tracing 相关的 receiver。我们认为 Agent 里已有的 Prometheus 与 Loki 支持已经能满足其它几根可观测性支柱的需求。

如果愿意，你也可以把每个 receiver 都配上：

```
tempo:
    # The keys configure enabling a receiver or its protocol. Setting
    # it to an empty value enables the default configuration for
    # that receiver or protocol.
    receivers:
        # Configure jaeger support. grpc supports spans over port
        # 14250, thrift_binary over 6832, thrift_compact over 6831,
        # and thrift_http over 14268. Specific port numbers may be
        # customized within the config for the protocol.
        jaeger:
            protocols:
                grpc:
                thrift_binary:
                thrift_compact:
                thrift_http:
        # Configure opencensus support. Spans can be sent over port 55678
        # by default.
        opencensus:
        # Configure otlp support. Spans can be sent to port 55680 by
        # default.
        otlp:
            protocols:
                grpc:
                http:
        # Configure zipkin support. Spans can be sent to port 9411 by
        # default.
        zipkin:
```

**Attributes** 则让运维人员可以改写发往 Grafana Agent 的入站 span 上的 tag。当你想额外加上一组固定元数据（比如标明环境）时，这个能力非常有用：

```
attributes:
    actions:
        - action: upsert
          key: env
          value: prod
```

上面的示例配置给所有收到的 span 打上值为 `prod` 的 `env` 标签。`upsert` 动作意味着：如果某个 span 已经有 `env` 标签，它的值会被覆盖。这能保证你始终知道某个 span 是被哪个 Agent 收到的、运行在哪个环境里。

Attributes 非常强大，支持的场景远不止这里的例子。更多信息见 [OpenTelemetry 关于 attributes processor 的文档](https://github.com/open-telemetry/opentelemetry-collector/tree/master/processor/attributesprocessor)。

但在 Grafana Labs，我们并没有「拉一个 OpenTelemetry Collector 的子集出来就完事」；我们还加了 Prometheus 风格的 `scrape_configs`，可以基于发现到的 target 的元数据，自动给入站 span 打标签。

## 用 Prometheus Service Discovery 附加元数据

Promtail 是一个日志客户端，用来采集日志并发送给 Loki。它最强大的能力之一，是支持 Prometheus 的服务发现机制。这些机制让你能给日志附上与指标相同的元数据。

当指标和日志拥有相同的元数据时，你在系统之间切换的认知负担会降低，而且会产生「所有数据都存在同一个系统里」的感觉。我们希望把这种能力也扩展到 tracing 上。

[Joe Elliott](https://twitter.com/actually_chores) 在 Agent 的 tracing 子系统里实现了同样的 Prometheus Service Discovery 机制。它的做法是：把发送 span 的系统的 IP 地址，与发现到的 Service Discovery target 的地址做匹配。

对 Kubernetes 用户来说，这意味着你可以动态地给发送 span 的容器附上 namespace、pod 和 container 名的元数据：

```
tempo:
    configs:
        - name: default
          receivers:
            jaeger:
              protocols:
                thrift_compact:
          scrape_configs:
            - bearer_token_file: /var/run/secrets/kubernetes.io/serviceaccount/token
              job_name: kubernetes-pods
              kubernetes_sd_configs:
                - role: pod
              relabel_configs:
                - source_labels: [__meta_kubernetes_namespace]
                  target_label: namespace
                - source_labels: [__meta_kubernetes_pod_name]
                  target_label: pod
                - source_labels: [__meta_kubernetes_pod_container_name]
                  target_label: container
              tls_config:
                ca_file: /var/run/secrets/kubernetes.io/serviceaccount/ca.crt
                insecure_skip_verify: false
          # remote_write, etc
```

（原文此处配有一张截图，内容是带上 Kubernetes Service Discovery 元数据的 span。）

其实这个特性并不只对 Kubernetes 用户有用。Prometheus 的[各种服务发现机制](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#configuration-file)在这里都支持。也就是说，你可以在指标、日志和 trace 之间共用同一份 `scrape_configs`，得到同一组标签，在自己几种可观测性数据之间切换时毫不费力。

> 💡 **译注**：这段 SD 匹配的关键前提是「按发送方 IP 匹配 target」，而不是按服务名。进程和服务发现目标一般是一对一（同一个 Pod IP），所以能对上；但一旦中间隔了 sidecar 转发、NAT 或负载均衡，源 IP 就不再是 Pod IP，标签会悄悄丢掉——排查时先确认 span 的源地址和 SD 目标地址到底是不是同一个。

## 配置 span 怎么推出去

当然，只是*采集* span 没什么用！配置 Tempo 支持的最后一块是 `remote_write`。`remote_write` 描述了一个类似 Prometheus 的配置块，用来控制采集到的 span 发到哪里。

对好奇的人说明一下：它其实是 OpenTelemetry Collector 的 [OTLP exporter](https://github.com/open-telemetry/opentelemetry-collector/blob/v0.14.0/exporter/otlpexporter/README.md) 外面的一层包装。由于 Agent 以 OTLP 格式导出 span，你可以把 span 发到任何支持 OTLP 数据的系统。我们今天聚焦 Tempo，但你完全可以让 Agent 把 span 发给另一个 OpenTelemetry Collector。

除了 endpoint 和认证，`remote_write` 还能控制 span 的队列与重试行为。**Batching** 在 `remote_write` 之外管理，它能更好地压缩 span，并减少发往 Tempo 的出向连接数。和前面一样，OpenTelemetry 有[相当不错的文档](https://github.com/open-telemetry/opentelemetry-collector/tree/1962d7cd2b371129394b0242b120835e44840192/processor/batchprocessor)。

> 💡 **译注**：批处理之所以放在 `remote_write` 之外，是因为它作用在「进 exporter 之前」：span 先攒成一批再交给某个远端目标，压缩率更高、连接数更少；而队列与重试是每个写入目标自己的状态（失败了才用到），所以留在 `remote_write` 里。这样分层的好处是同一份 batch 配置能被多个写入目标共用，坏处是批量大小与队列容量要分别调，二者不联动。

```
tempo:
    configs:
        - name: default
          # Batch settings for spans. Finish a batch after collecting
          # 10,000 spans or after 10s, whichever comes first.
          batch:
              send_batch_size: 10000
              timeout: 10s
          # remote_write, etc
```

在 `remote_write` 这一侧，**队列**与**重试**让你配置内存里保留多少批、以及某一批失败后重试多久。这些设置与 [OpenTelemetry 的 OTLP exporter](https://github.com/open-telemetry/opentelemetry-collector/blob/v0.14.0/exporter/otlpexporter/README.md) 里的 `retry_on_failure` 和 `sending_queue` 完全一致：

```
tempo:
    configs:
        - name: default
          remote_write:
              - endpoint: tempo-us-central1.grafana.net:443
                basic_auth:
                    username: 12345
                    password: api_key
                # Double the default queue size to keep more batches
                # in memory but give up on retrying failed spans after 5s.
                sending_queue:
                    queue_size: 10000
                retry_on_failure:
                    max_elapsed_time: 5s
```

把最大重试时间设得很高看起来很诱人，但很快就会变得危险。重试会增加 Agent 到 Tempo 的总网络流量，也许丢掉 span 比不断重试更好。另一个风险在内存：如果后端发生故障，过长的重试时间会迅速填满 span 队列，可能把 Agent 压垮，报 Out Of Memory。

对于一个 span 吞吐量很高的系统，100% 的 span 都存下来并不现实，所以把 batching、队列和重试逻辑调到匹配你自己的网络用量，对有效的 tracing 至关重要。

{{< figure src="/images/posts/grafana/545-tracing-with-the-grafana-cloud-agent-and-grafana-tempo/01-span-pipeline.svg" caption="Agent 里一份 tempo config 的组成：receiver 收 span，attributes 与 scrape_configs 补标签，batch 攒批，remote_write 以 OTLP 发出——最后一段才是决定「发不发得出去」的地方。" >}}

> 💡 **译注**：为什么说「丢 span 往往比无限重试更好」？trace 的定位是排障样本，不是账本——少一批 span 只是采样率下降，而队列积压会把整个 Agent 的内存吃光，连带 metrics 和 logs 一起停摆。所以 `max_elapsed_time` 应当按「能接受多久的延迟」来定，而不是按「一条都不能丢」来定。

## 下次见！

我们讲了怎么手动为 tracing 配置 Grafana Agent，想找可直接用的例子，可以看这份 [production-ready 的 tracing Kubernetes manifest](https://github.com/grafana/agent/blob/v0.8.0/production/kubernetes/agent-tempo.yaml)。这份 manifest 的配置覆盖了本文所有内容，包括用 Service Discovery 自动给入站 span 附加 Kubernetes 元数据。

我要特别感谢 Joe——他在 Tempo 项目非常忙碌的日程里抽时间，为 Agent 加上了 tracing 支持。我很高兴 Grafana Agent 现在支持了 Grafana 技术栈的大部分，更期待后续的发展！

*上手 Tempo 最简单的方式是在 [Grafana Cloud](https://grafana.com/products/cloud/) 上。我们有免费（含 50GB trace）和付费的 Grafana Cloud 套餐，覆盖各种场景——[现在就去免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。*

---

## 总结

- **配置面小，语义面大**：一个 `tempo` 块里五段内容就够跑起来，但每段都直接对应 OTel Collector 的概念，读不懂 Collector 就调不动这几行 YAML。
- **标签一致性是这套设计的卖点**：`scrape_configs` 让 metrics、logs、traces 用同一份服务发现配置，同一组 Pod 标签；代价是它依赖源 IP 与 SD 目标一致，中间有转发就会静默丢标签。
- **只开 tracing receiver 是有意为之**：Agent 不想在 metrics / logs 上再开一条 OTel 通路；如果你要 OTel 指标，走 Prometheus remote_write。
- **队列与重试决定稳定性上限**：后端一抖，`max_elapsed_time` 越大，内存越先撑爆；按延迟容忍度而不是按「零丢失」来设。
- **没有绑定 Tempo**：`remote_write` 背后就是 OTLP exporter，换成别的 Collector 或 OTLP 后端同样成立。
- 一句话：Agent 的 tracing 支持不是新引擎，而是把 Collector 的 receiver/batch/exporter 三件套塞进了 Prometheus 风格的配置里。

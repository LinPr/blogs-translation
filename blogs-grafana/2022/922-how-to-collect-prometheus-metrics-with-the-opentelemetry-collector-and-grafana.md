# 如何用 OpenTelemetry Collector 采集 Prometheus 指标并接入 Grafana

> 原文标题：How to collect Prometheus metrics with the OpenTelemetry Collector and Grafana
> 原文链接：https://grafana.com/blog/how-to-collect-prometheus-metrics-with-the-opentelemetry-collector-and-grafana/
> 发布日期：2022-05-11

---

## 核心要点

- OpenTelemetry Collector 的 pipeline 只有三段：**Receivers → Processors → Exporters**，配置文件的 `service.pipelines` 就是把这三段串起来的声明。
- Collector 的 `prometheus` receiver 直接兼容 Prometheus 的 `scrape_configs`，把已有的 `job_name` / `static_configs` / `scrape_interval` 原样搬过来即可，无需换一种 scrape 语法。
- 采集对象只需以 Prometheus / OpenMetrics 格式在 HTTP 上暴露指标——Node Exporter 只需一条 `apt install prometheus-node-exporter`，默认在 `localhost:9100/metrics`。
- 发给 Grafana Cloud 用的是 `prometheusremotewrite` exporter，endpoint 形如 `https://USER:PASSWORD@URL`，用户名为实例 ID、密码为 API Key。
- 最小可用配置只保留 prometheus receiver + batch processor + prometheusremotewrite exporter，把默认配置里的 OTLP、OpenCensus、Jaeger、Zipkin 全部删掉。

## 导读

这是一篇目标非常明确的动手教程：手上只有 Prometheus 指标，不想改应用、也不想马上换掉整套采集方式，怎么让 OpenTelemetry Collector 站到中间，把这些指标 remote write 进 Grafana Cloud。它最有价值的部分是「读懂默认配置再删减」的路径——先理解 Receiver/Processor/Exporter 三段式，再看清默认配置里哪些是无用负担，最后改成十几行的最小配置。跟着做完，你能得到一个可用的 `otelcol` 服务、一个 Grafana Cloud 端点，以及一块导入即用的 Node Exporter dashboard。

---

OpenTelemetry 是一组 API、SDK、工具和集成的集合，用来创建和管理 traces、metrics、logs 这类遥测数据。

[OpenTelemetry](https://opentelemetry.io/docs/concepts/what-is-opentelemetry/)（简称 OTel）的主要组件之一是 OpenTelemetry Collector。[OpenTelemetry Collector](https://opentelemetry.io/docs/concepts/components/#collector)（简称 OTel Collector）是一个与厂商无关的代理，能够接收、处理并导出遥测数据。它支持以多种格式接收遥测数据（例如 OTLP、Jaeger、Prometheus，以及许多商业/专有工具），并能把数据发送到一个或多个后端。

Collector 是把「多个来源的数据收进来、做转换、再送到你想要的目的地」这件事做得很有力的方式。本文会看看如何用 OpenTelemetry Collector 抓取 Prometheus 指标，并发送到 Grafana Cloud 这样的 remote write 目的地。

下图概括了本文搭起来的完整链路：

![Node Exporter 在本机暴露 /metrics，Collector 的 prometheus receiver 抓取后经 batch 批处理，由 prometheusremotewrite exporter 写入 Grafana Cloud。](/images/posts/grafana/922-how-to-collect-prometheus-metrics-with-the-opentelemetry-collector-and-grafana/01-scrape-remote-write.svg)

> 💡 **译注**：Collector 在这里扮演的角色其实是「Prometheus 协议的翻译层」。它用兼容 Prometheus 配置的 `prometheus` receiver 去 scrape，得到的样本在内部会被转换成 OTel 的数据模型（Resource + Metric + datapoint），再由 exporter 转回 Prometheus remote write 格式发出去。理解这一点很重要：为什么有的 Prometheus 特性在 Collector 里不可用？因为它们依赖的是 Prometheus server 自身的实现，而 Collector 只借用了 scrape 配置的语法。

## 如何在 Grafana Cloud 中配置 OpenTelemetry

### 配置 exporter / 应用

要采集指标，应用应当以 Prometheus 或 OpenMetrics 格式在 HTTP 上暴露指标。对于那些做不到这一点的应用，有相应的 exporter 负责以正确格式暴露指标。

在本文的示例中，我会在一台 Ubuntu Server 上配置 [Node Exporter](https://prometheus.io/docs/guides/node-exporter/)。你也可以下载二进制文件，按链接中的指南配置。

`$ apt install prometheus-node-exporter`

这应该就会运行 node-exporter，在 <http://localhost:9100/metrics> 上暴露 Linux 节点的指标。

你可以运行下面的命令查看正在暴露的指标：

`$ curl localhost:9100/metrics`

### 创建 Grafana Cloud 账号

你还需要一个远端 endpoint 来发送和查看指标，而存储 Prometheus 指标最省事的方式之一就是 Grafana Cloud。如果你已经有远端 endpoint 和凭据，可以跳过这一步。

如果你还没有账号，可以很容易地[注册一个免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。创建完账号后，你会进入一个 Grafana 实例，它会引导你开始发送指标。

向下滚动并选择 Prometheus 选项。

在配置选项里依次选择 **From my local Prometheus server** > **Send metrics from a single Prometheus instance** > 输入 API Key 的名称，如下所示。

点击 **Create API Key**。这样你就会拿到一份配置内容，请把它保存到安全的地方。

注意，虽然我们用的是 OpenTelemetry Collector，但它在这里相当于一个单独的 Prometheus server、配置也是一样的——这就是我们选择上述选项的原因。

## 如何配置 OpenTelemetry Collector

现在有了可采集指标的来源，也有了可发送的目的地，接下来配置 OTel Collector。

你可以从下面的链接下载适用于大多数架构 / 操作系统的二进制文件或发行版：[https://github.com/open-telemetry/opentelemetry-collector-releases/releases/tag/v0.48.0](https://github.com/open-telemetry/opentelemetry-collector-releases/releases/tag/v0.46.0)

本指南以 Ubuntu 为例：

```
$ wget
  https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/v0.46.0/otelcol_0.48.0_linux_amd64.deb
$ dpkg -i otelcol_0.48.0_linux_amd64.deb
```

先查一下日志，确认 collector 是否正常运行：

```
$ journalctl -u otelcol.service -f
```

这会显示 collector 的日志，内容应该与之类似。

接下来看看这些日志都是什么意思，先看配置文件：

```
/etc/otelcol/config.yaml
$ cat /etc/otelcol/config.yaml

extensions:
  health_check:
  pprof:
    endpoint: 0.0.0.0:1777
  zpages:
    endpoint: 0.0.0.0:55679

receivers:
  otlp:
    protocols:
      grpc:
      http:

  opencensus:

  # Collect own metrics
  prometheus:
    config:
      scrape_configs:
      - job_name: 'otel-collector'
        scrape_interval: 10s
        static_configs:
        - targets: ['0.0.0.0:8888']

  jaeger:
    protocols:
      grpc:
      thrift_binary:
      thrift_compact:
      thrift_http:

  zipkin:

processors:
  batch:

exporters:
  logging:
    logLevel: debug

service:

  pipelines:

    traces:
      receivers: [otlp, opencensus, jaeger, zipkin]
      processors: [batch]
      exporters: [logging]

    metrics:
      receivers: [otlp, opencensus, prometheus]
      processors: [batch]
      exporters: [logging]

  extensions: [health_check, pprof, zpages]
```

所以 Otel Collector 的 pipeline 分为三步：

**Receivers —> Processors —> Exporters**

它通过 receivers 采集遥测数据，在 processors 阶段做转换，然后通过 exporters 发送到各种输出端。

你可以在配置文件末尾的 pipelines 段看到 pipeline 的最终定义。默认配置里配了两条 pipeline，一条给 traces，一条给 metrics。metrics 这条 pipeline 是这样的：

```
metrics:
  receivers: [otlp, opencensus, prometheus]
  processors: [batch]
  exporters: [logging]
```

这基本上意味着：我们可以通过 [OTLP](https://github.com/open-telemetry/opentelemetry-collector/blob/main/receiver/otlpreceiver/README.md)、[OpenCensus](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver/opencensusreceiver) 和 [Prometheus](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver/prometheusreceiver) 接收指标，而 [batch](https://github.com/open-telemetry/opentelemetry-collector/tree/main/processor/batchprocessor) processor 会把多条指标合并成批，再发送给 logging exporter（基本上就是打到 stdout）。

既然我们不需要 tracing、OTLP 或 OpenCensus，就可以把配置简化成下面这样：

```
receivers:
  # Collect own metrics
  prometheus:
    config:
      scrape_configs:
      - job_name: 'otel-collector'
        scrape_interval: 10s
        static_configs:
        - targets: ['0.0.0.0:8888']

processors:
  batch:

exporters:
  logging:
    logLevel: debug

service:

  pipelines:
    metrics:
      receivers: [prometheus]
      processors: [batch]
      exporters: [logging]
```

把 `/etc/otelcol/config.yaml` 更新成上面的配置后，重启 collector，确认一切正常 :)

```
$ systemctl restart otelcol.service
$ systemctl status otelcol.service
```

这步完成，接着看 Prometheus 的配置：

```
prometheus:
  config:
    scrape_configs:
    - job_name: 'otel-collector'
      scrape_interval: 10s
      static_configs:
      - targets: ['0.0.0.0:8888']
```

Prometheus receiver 开箱即支持 [Prometheus 配置文件](https://prometheus.io/docs/prometheus/latest/configuration/configuration/)，只有[少数限制](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver/prometheusreceiver#unsupported-features)。

默认配置会抓取 collector 自身的指标，用来了解 collector 的运行状况。增加更多抓取来源很简单，加几个 target / job 即可：

```
prometheus:
  config:
    scrape_configs:
    - job_name: 'otel-collector'
      scrape_interval: 10s
      static_configs:
      - targets: ['0.0.0.0:8888']
    - job_name: 'node'
      scrape_interval: 10s
      static_configs:
      - targets: ['localhost:9100']
```

现在来源加好了，开始把它们发送到 Grafana Cloud。为此需要一个 [Prometheus remote write](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/prometheusremotewriteexporter) exporter：

```
exporters:
  prometheusremotewrite:
    endpoint: https://USER:PASSWORD@URL
```

这里就用上了 Grafana Cloud 的配置。例如我这里的 endpoint 是这样的：

```
exporters:
  prometheusremotewrite:
    endpoint: https://361398:REDACTED-API-KEY（原文公开的示例密钥，已省略）@prometheus-prod-01-eu-west-0.grafana.net/api/prom/push
```

（别担心，这个 API Key 我已经吊销了 ;)）

加上 exporter 之后，还要同步更新 pipeline，最终配置大致如下：

```
receivers:
  # Collect own metrics
  prometheus:
    config:
      scrape_configs:
      - job_name: 'otel-collector'
        scrape_interval: 10s
        static_configs:
        - targets: ['0.0.0.0:8888']
      - job_name: 'node'
        scrape_interval: 10s
        static_configs:
        - targets: ['localhost:9100']

processors:
  batch:

exporters:
  logging:
    logLevel: debug

  prometheusremotewrite:
    endpoint: https://361398:REDACTED-API-KEY（原文公开的示例密钥，已省略）@prometheus-prod-01-eu-west-0.grafana.net/api/prom/push

service:
  pipelines:
    metrics:
      receivers: [prometheus]
      processors: [batch]
      exporters: [prometheusremotewrite]
```

用上面的内容更新 `/etc/otelcol/config.yaml` 之后（注意用正确的 USER、PASSWORD 和 URL），重启并确认 collector 运行正常：

```
$ systemctl restart otelcol.service
$ systemctl status otelcol.service
```

现在，在 Grafana Cloud 上的 Grafana 实例里，你应该能看到指标开始流入。我们导入这个很受欢迎的 [Node Exporter dashboard](https://grafana.com/grafana/dashboards/13978/?pg=blog&plcmt=body-txt) 来可视化这些指标。

这会加载 dashboard。等几分钟，你应该就能看到面板里填上了 Linux 节点的运行数据！

未来我们会介绍如何用 operator 把 collector 部署到 Kubernetes，以及如何在 Kubernetes 中抓取指标。我们也会研究如何更好地使用 collector 内部的各个 Prometheus 组件！

*Grafana Cloud 是上手 metrics、logs、traces 和 dashboard 最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **先理解三段式，再动配置**：`receivers` / `processors` / `exporters` 定义组件，`service.pipelines` 声明谁接谁。看不懂默认配置就删，等于在赌——本文的删减逻辑是「不留 tracing 相关组件，只保留 metrics 链路」。
- **receiver 复用 Prometheus 配置是这次迁移的最低成本路径**：已有的 `scrape_configs` 整段搬进 `prometheus.config`，抓取目标和频率都不用重写。
- **exporter 换成 `prometheusremotewrite` 即可对接 Grafana Cloud**：endpoint 里的用户名是实例 ID、密码是 metrics API Key，作者示例中的 Key 已吊销，别照抄。
- **`service.extensions` 别跟着删**：示例精简的是 receivers/exporters，`health_check` / `pprof` / `zpages` 这类扩展与 metrics 链路无关，删掉不影响功能，但会少掉健康检查和自诊断入口。
- **验证顺序很重要**：先 `curl localhost:9100/metrics` 确认被采集端正常，再 `journalctl -u otelcol.service -f` 确认 collector 起来了，最后才去 Grafana 里等面板出数——否则出问题时无法判断是采集端、collector 还是写入端的问题。

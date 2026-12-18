# 用 OpenTelemetry Collector 接收任意自定义指标

> 原文标题：Receive any custom metric with the OpenTelemetry Collector
> 原文链接：<https://opentelemetry.io/blog/2023/any-metric-receiver/>
> 发布日期：2023 年

---

## 核心要点

- Collector 提供 90+ 接收器用于摄取各种格式的遥测数据，分为两类
- OTLP Receiver：接收 OpenTelemetry 原生协议数据
- Prometheus Receiver：抓取 Prometheus 格式的 metrics
- Jaeger/Zipkin Receiver：接收追踪数据

## 导读

OpenTelemetry（OTel）不仅可以帮助你排查和处理"未知的未知"问题，在管理诸如系统指标监控这类常规任务上也大有可为，例如磁盘使用率、服务器可用性或 SSL 证书到期日期。这可以通过使用 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector) 的[90 多个 receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/944d4a82c408d58f9d8ba1a1d4783094301af0de/receiver?from_branch=main) 中的任意一个来实现，例如 [Host Metrics Receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/receiver/hostmetricsreceiver?from_branch=main) 或 [HTTP Check Receiver](https://opentelemetry.io/blog/2023/synthetic-testing/)。（全文分 5 个小节展开。）

---

> 💡 **译注**：Collector 的数据流由 receiver → processor → exporter 三段组成。receiver 负责从各种数据源拉取或接收遥测数据，processor 负责处理变换，exporter 负责将数据发送到后端。

但如果现有的 receiver 无法满足你的特定需求呢？假设你有一组 shell 脚本提供自定义指标，想把这些指标导出到 OpenTelemetry Collector。你可以自己写一个 receiver，但这需要精通 Go。

在走这条路之前，不妨先仔细看看已有的 receiver：有些 receiver 能够接收不同格式的指标——例如 [Carbon](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/944d4a82c408d58f9d8ba1a1d4783094301af0de/receiver/carbonreceiver?from_branch=main)、[StatsD](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/receiver/statsdreceiver?from_branch=main)、[InfluxDB](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/receiver/influxdbreceiver?from_branch=main)、[Prometheus](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/dbdb56d285d860849323346d58c83b14c1ed6c62/receiver/prometheusreceiver?from_branch=main)，甚至 [SNMP](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/receiver/snmpreceiver?from_branch=main)——并将它们集成到 OpenTelemetry 生态中。只需对 shell 脚本做少量修改，你就可以使用其中一个 receiver 来实现目标。例如，Carbon Receiver 凭借其简单的[纯文本协议](https://graphite.readthedocs.io/en/stable/feeding-carbon.html#the-plaintext-protocol)，非常适合与 shell 脚本配合使用。其协议极其简洁：

> 纯文本协议是 Carbon 支持的最直接的协议。发送的数据必须采用以下格式：
> `<metric path> <metric value> <metric timestamp>`。

## 示例脚本：检查证书过期

考虑以下 shell 脚本，它接受主机名作为参数，使用 [`openssl s_client`](https://www.openssl.org/docs/manmaster/man1/openssl-s_client.html) 获取证书并计算证书到期前的剩余时间：

```shell
#!/bin/bash
HOST=${1}
PORT=${2:-443}

now=$(date +%s)
notAfterString=$(echo q | openssl s_client -servername "${HOST}" "${HOST}:${PORT}" 2>/dev/null | openssl x509 -noout -enddate | awk -F"=" '{ print $2; }')
if [[ "$(uname)" == "Darwin" ]] ; then
  notAfter=$(date -j -f "%b %d %H:%M:%S %Y %Z" "${notAfterString}" +%s)
else
  notAfter=$(date -d "${notAfterString}" +%s)
fi

secondsLeft=$(($notAfter-$now))

echo ${secondsLeft}
```

你可以这样测试该脚本：

```shell
$ ./ssl_check.sh opentelemetry.io
4357523
```

## 使用 Carbon 的纯文本协议

要将此脚本适配为使用 Carbon 的纯文本协议，你需要修改脚本最后几行，使其以 Carbon 格式输出指标：

```shell {hl_lines=[12]}
#!/bin/bash
HOST=${1}
PORT=${2:-443}

now=$(date +%s)
str=$(echo q | openssl s_client -servername "${HOST}" "${HOST}:${PORT}" 2>/dev/null | openssl x509 -noout -enddate | awk -F"=" '{ print $2; }')
if [[ "$(uname)" == "Darwin" ]] ; then
  notAfter=$(date -j -f "%b %d %H:%M:%S %Y %Z" "${notAfterString}" +%s)
else
  notAfter=$(date -d "${notAfterString}" +%s)
fi

secondsLeft=$(($notAfter-$now))

metricPath="tls.server.not_after.time_left;unit=s"
echo "${metricPath} ${secondsLeft} ${now}"
```

这样，脚本将输出 `<metric path>` 为 `tls.server.not_after.time_left;unit=s`，`<metric value>` 为 `${secondsLeft}`，`<metric timestamp>` 为 `${now}`。

这就是将指标发送到启用了 Carbon Receiver 的 OpenTelemetry Collector 所需的全部操作。

## 用 OTel Collector 接收任意指标

要测试这一点，使用以下配置启动一个 OpenTelemetry Collector：

```yaml
receivers:
  carbon:
    endpoint: localhost:8080
    transport: tcp
    parser:
      type: plaintext
      config:

exporters:
  debug:
    verbosity: detailed

service:
  pipelines:
    metrics:
      receivers: [carbon]
      exporters: [debug]
```

例如，如果你将此文件保存为 `collector-config.yml`，执行以下命令：

```console
$ ./otelcol --config collector-config.yml
2023-11-24T12:52:51.340+0100	info	service@v0.89.0/telemetry.go:85	Setting up own telemetry...
2023-11-24T12:52:51.341+0100	info	service@v0.89.0/telemetry.go:202	Serving Prometheus metrics	{"address": ":8888", "level": "Basic"}
2023-11-24T12:52:51.341+0100	info	exporter@v0.89.0/exporter.go:275	Development component. May change in the future.	{"kind": "exporter", "data_type": "metrics", "name": "debug"}
2023-11-24T12:52:51.341+0100	info	service@v0.89.0/service.go:143	Starting otelcol-any-metric...	{"Version": "1.0.0", "NumCPU": 10}
2023-11-24T12:52:51.341+0100	info	extensions/extensions.go:34	Starting extensions...
2023-11-24T12:52:51.342+0100	info	service@v0.89.0/service.go:169	Everything is ready. Begin running and processing data.
```

> [!NOTE]
>
> 出于测试目的，你可以使用 [OpenTelemetry Collector Contrib](https://github.com/open-telemetry/opentelemetry-collector-releases/tree/b590e8bc74a5aacca1236f02b10bafeb4959dd96/distributions/otelcol-contrib?from_branch=main) 发行版，它包含所有可用的 receiver。但在生产环境中，你可以使用 OpenTelemetry Collector Builder（[`ocb`](https://github.com/open-telemetry/opentelemetry-collector/tree/d25efc7e2f31a3ba5347d0725a22d7bed1b4015d/cmd/builder?from_branch=main)）来[构建自己的 Collector](https://opentelemetry.io/docs/collector/extend/ocb/)。以下是一个建议的配置：
>
> ```yaml
> dist:
>   name: otelcol-any-metric
>   description: Custom OpenTelemetry Collector for receiving any kind of metric
>   output_path: ./
>
> exporters:
>   - gomod: go.opentelemetry.io/collector/exporter/debugexporter v0.89.0
>   - gomod: go.opentelemetry.io/collector/exporter/otlpexporter v0.89.0
>   - gomod: go.opentelemetry.io/collector/exporter/otlphttpexporter v0.89.0
>
> processors:
>   - gomod:
>       github.com/open-telemetry/opentelemetry-collector-contrib/processor/transformprocessor
>       v0.89.0
>
> receivers:
>   - gomod: go.opentelemetry.io/collector/receiver/otlpreceiver v0.89.0
>   - gomod:
>       github.com/open-telemetry/opentelemetry-collector-contrib/receiver/carbonreceiver
>       v0.89.0
> ```

OpenTelemetry Collector 运行起来后，打开第二个 shell，将指标发送给它：

```shell
./ssl_check.sh opentelemetry.io | nc 127.0.0.1 8080
```

[Debug Exporter](https://github.com/open-telemetry/opentelemetry-collector/tree/d25efc7e2f31a3ba5347d0725a22d7bed1b4015d/exporter/debugexporter?from_branch=main) 会在控制台上为你显示该指标：

```log
2023-11-24T12:54:51.369+0100	info	ResourceMetrics #0
Resource SchemaURL:
ScopeMetrics #0
ScopeMetrics SchemaURL:
InstrumentationScope
Metric #0
Descriptor:
     -> Name: tls.server.not_after.time_left
     -> Description:
     -> Unit:
     -> DataType: Gauge
NumberDataPoints #0
Data point attributes:
     -> unit: Str(s)
StartTimestamp: 1970-01-01 00:00:00 +0000 UTC
Timestamp: 2023-11-24 11:54:51 +0000 UTC
Value: 4356471
	{"kind": "exporter", "data_type": "metrics", "name": "debug"}
```

就是这样！你可以对任何其他报告自定义指标的 shell 脚本使用相同的技术。

## 用 Transform Processor 进行精细调整

Carbon Receiver 使用 `;` 作为分隔符拆分 `<metric path>`，以提取指标名（第一项）和数据点属性（其他所有项）。在我们的示例中，这意味着指标名将是 `tls.server.not_after.time_left`，并且会有数据点属性 `unit: Str(s)`。

虽然这种方法简单直接，但它不允许你设置其他细节，例如 [resource](https://opentelemetry.io/docs/concepts/resources/)、指标描述，尤其是指标单位。

不过，[Transform Processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/processor/transformprocessor?from_branch=main) 可以帮你解决这个问题。通过在 `collector-config.yml` 中加入 OpenTelemetry Transformation Language（OTTL）语句，你可以将数据点属性 `unit` 转换为指标的单位：

```yaml {hl_lines=["13-19",24]}
receivers:
  carbon:
    endpoint: localhost:8080
    transport: tcp
    parser:
      type: plaintext
      config:

exporters:
  debug:
    verbosity: detailed

processors:
  transform:
    metric_statements:
      - context: datapoint
        statements:
          - set(metric.unit, attributes["unit"])
          - delete_key(attributes, "unit")
service:
  pipelines:
    metrics:
      receivers: [carbon]
      processors: [transform]
      exporters: [debug]
```

再次执行 `ssl_check.sh`：

```shell
./ssl_check.sh opentelemetry.io | nc 127.0.0.1 8080
```

现在，Debug Exporter 也会将单位纳入指标描述符：

```text {hl_lines=[10]}
2023-11-24T12:54:51.369+0100	info	ResourceMetrics #0
Resource SchemaURL:
ScopeMetrics #0
ScopeMetrics SchemaURL:
InstrumentationScope
Metric #0
Descriptor:
     -> Name: tls.server.not_after.time_left
     -> Description:
     -> Unit: s
     -> DataType: Gauge
NumberDataPoints #0
Data point attributes:
     -> unit: Str(s)
StartTimestamp: 1970-01-01 00:00:00 +0000 UTC
Timestamp: 2023-11-24 11:54:51 +0000 UTC
Value: 4356471
	{"kind": "exporter", "data_type": "metrics", "name": "debug"}
```

> 💡 **译注**：OTTL（OpenTelemetry Transformation Language）是 Collector 中用于在流水线中变换遥测数据的领域专用语言，可在 Transform Processor 中对 metric、datapoint、resource 等执行 `set`、`delete_key` 等操作。

如果你希望将指标与已用 OpenTelemetry 插桩的[服务](https://opentelemetry.io/docs/specs/semconv/resource/#service)关联，可以先在 shell 脚本中将 `service.name` 和 `service.namespace` 作为数据点属性添加：

```shell
metricName="tls.server.not_after.time_left;unit=s;service.name=otel-webserver;service.namespace=opentelemetry.io"
echo "${metricName} ${secondsLeft} ${now}"
```

然后，添加另一条 OTTL 语句，从这些数据点属性创建 resource：

```yaml
processors:
  transform:
    metric_statements:
      - context: datapoint
        statements:
          - set(metric.unit, attributes["unit"])
          - set(resource.attributes["service.name"], attributes["service.name"])
          - set(resource.attributes["service.namespace"],
            attributes["service.namespace"])
          - delete_key(attributes, "unit")
          - delete_key(attributes, "service.name")
          - delete_key(attributes, "service.namespace")
```

再次运行 `ssl_check.sh`：

```shell
./ssl_check.sh opentelemetry.io | nc 127.0.0.1 8080
```

现在，Debug Exporter 也会包含带有 `service.name` 和 `service.namespace` 属性的 resource：

```text
2023-11-24T14:49:03.806+0100	info	ResourceMetrics #0
Resource SchemaURL:
Resource attributes:
     -> service.name: Str(otel-webserver)
     -> service.namespace: Str(opentelemetry.io)
ScopeMetrics #0
ScopeMetrics SchemaURL:
InstrumentationScope
Metric #0
Descriptor:
     -> Name: tls.server.not_after.time_left
     -> Description:
     -> Unit: s
     -> DataType: Gauge
NumberDataPoints #0
StartTimestamp: 1970-01-01 00:00:00 +0000 UTC
Timestamp: 2023-11-24 13:49:03 +0000 UTC
Value: 4349619
	{"kind": "exporter", "data_type": "metrics", "name": "debug"}
```

Transform Processor 和 OTTL 提供了广泛的能力。更多信息请参阅：

- [OTTL README.md](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/28f41fd7d231bc25c69cffc73fd7dee697793f9a/pkg/ottl/README.md?from_branch=main)
- [OTTL Me Why Transforming Telemetry in the OpenTelemetry Collector Just Got Better](https://www.youtube.com/watch?v=uVs0oUV72CE)，[Tyler Helmuth](https://github.com/TylerHelmuth) 和 [Evan Bradley](https://github.com/evan-bradley) 的演讲

至此，你已经可以用 OpenTelemetry Collector 接收任意自定义指标了！

## 额外内容：使用 OTLP！

虽然使用 Carbon Receiver 和 Transform Processor 是收集自定义指标的可靠方法，但使用外部格式将指标导入 OpenTelemetry 似乎不太常规，尤其考虑到 [OpenTelemetry Protocol](https://opentelemetry.io/docs/specs/otlp/)（OTLP）已经提供了你需要的一切。

作为使用 Carbon Receiver 的替代方案，你也可以使用 [OTLP JSON](https://github.com/open-telemetry/opentelemetry-proto/tree/b5947908941290bfa11cec2abf714e700412b5d7/examples?from_branch=main) 来发送自定义指标：

```shell
#!/bin/bash
URL=${1}
PORT=${2:-443}

now=$(date +%s)
notAfterString=$(echo q | openssl s_client -servername "${URL}" "${URL}:${PORT}" 2>/dev/null | openssl x509 -noout -enddate | awk -F"=" '{ print $2; }')
if [[ "$(uname)" == "Darwin" ]] ; then
  notAfter=$(date -j -f "%b %d %H:%M:%S %Y %Z" "${notAfterString}" +%s)
else
  notAfter=$(date -d "${notAfterString}" +%s)
fi

secondsLeft=$(($notAfter-$now))

data="
{
    \"resourceMetrics\": [
      {
        \"resource\": {
          \"attributes\": [
            {
              \"key\": \"service.name\",
              \"value\": {
                \"stringValue\": \"${URL}\"
              }
            }
          ]
        },
        \"scopeMetrics\": [
          {
            \"metrics\": [
              {
                \"name\": \"tls.server.not_after.time_left\",
                \"unit\": \"s\",
                \"description\": \"\",
                \"gauge\": {
                  \"dataPoints\": [
                    {
                      \"asInt\": ${secondsLeft},
                      \"timeUnixNano\": ${now}000000000
                    }
                  ]
                }
              }
            ]
          }
        ]
      }
    ]
  }
"
curl -X POST -H "Content-Type: application/json" -d "${data}" -i localhost:4318/v1/metrics
```

在你的 `collectors-config` 中启用 OTLP Receiver：

```yaml
receivers:
  otlp:
    protocols:
      http:
      grpc:
exporters:
  debug:
    verbosity: detailed
service:
  pipelines:
    metrics:
      receivers: [otlp]
      exporters: [debug]
```

执行更新后的 `ssl_check.sh`：

```shell
./ssl_check.sh opentelemetry.io
```

这一次，你的指标将以正确的单位呈现，resource 也将按 JSON 中的定义显示：

```text
2023-11-24T15:28:51.212+0100	info	ResourceMetrics #0
Resource SchemaURL:
Resource attributes:
     -> service.name: Str(opentelemetry.io)
ScopeMetrics #0
ScopeMetrics SchemaURL:
InstrumentationScope
Metric #0
Descriptor:
     -> Name: tls.server.not_after.time_left
     -> Description:
     -> Unit: s
     -> DataType: Gauge
NumberDataPoints #0
StartTimestamp: 1970-01-01 00:00:00 +0000 UTC
Timestamp: 2023-11-24 14:28:51 +0000 UTC
Value: 4347231
	{"kind": "exporter", "data_type": "metrics", "name": "debug"}
```

> 💡 **译注**：OTLP HTTP Receiver 默认监听 4318 端口，metrics 的路径为 `/v1/metrics`，traces 为 `/v1/traces`，logs 为 `/v1/logs`。gRPC Receiver 默认监听 4317 端口。

在 shell 脚本中处理 JSON 并不是特别理想的做法，这个示例已经清楚地说明了这一点！虽然有改进的方法，但你最终可能会发现，使用 Python 或 Node.js 等语言，或者将指标（支持 gauge）集成到你偏好的 OTel CLI 工具中，会更高效。

## 总结

在这篇文章中，你学习了如何使用 Carbon Receiver 这样的"通吃型" receiver 将任意指标接入 OpenTelemetry Collector。当现有 receiver 都无法满足你的需求、而你又不想用 Go 自己写 receiver 时，可以使用这种方法。

你还学习了如何使用 OTLP 和 `curl` 直接将指标发送到 OpenTelemetry Collector。当你无法修改 OpenTelemetry Collector 的流水线时，可以使用这种方法。随着支持通过 OTLP 导出指标的命令行工具的出现，它也将成为"通吃型" receiver 的有效替代方案。

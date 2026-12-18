# 从文件采集符合 OpenTelemetry 规范的 Java 日志

> 原文标题：Collecting OpenTelemetry-compliant Java logs from files
> 原文链接：<https://opentelemetry.io/blog/2024/collecting-otel-compliant-java-logs-from-files/>
> 发布日期：2024（文中未明确完整日期）

---

## 核心要点

- 从 Java 应用获取日志并导入 OpenTelemetry 兼容的日志后端，最简单的推荐方式是使用 OTLP 导出器
- 但某些场景因组织或可靠性需求必须将日志输出到文件或 stdout
- 传统方法是使用非结构化日志，通过正则表达式解析并添加上下文属性
- 这是一个真正的交钥匙解决方案，无需代码或依赖变更，只需进行生产部署的典型配置调整，自动关联日志、追踪和指标

## 导读

如果你想把 Java 应用的日志接入兼容 OpenTelemetry 的日志后端，最简单、也是推荐的方式是使用 OpenTelemetry protocol（OTLP）exporter。但出于组织或可靠性需要，有些场景要求把日志输出到文件或 stdout。（全文分 5 个小节展开。）

---

集中化日志的一种常见做法是使用非结构化日志，用正则表达式解析，再补上上下文属性。

然而正则解析问题不少。一旦要处理所有日志字段、异常里的换行、以及意料之外的日志格式变更，正则很快就会变得复杂又脆弱。用这种方法，解析错误几乎不可避免。

## Java 日志的原生方案

OpenTelemetry Java 插桩 agent 和 SDK 现在提供了一种简便方案，可把 SLF4J/Logback 或 Log4j2 等框架的日志转换为符合 OTel 规范的 JSON 日志输出到 stdout，并携带所有 resource 与 log 属性。

这是一套真正的“开箱即用”方案：

- 无需改动代码或依赖，只需几项生产部署中常见的配置调整。
- 日志采集端无需复杂的字段映射。只需用 [OTLP/JSON connector](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/connector/otlpjsonconnector?from_branch=main) 摄取 payload。
- 自动实现 logs、traces 与 metrics 之间的关联。

本文将分步展示如何搭建这套方案。

- 第一部分展示如何配置 Java 应用以 OTLP/JSON 格式输出日志。
- 第二部分展示如何配置 OpenTelemetry Collector 摄取日志。
- 最后展示针对 Kubernetes 容器日志的专门配置。

![OTLP/JSON 架构](<https://opentelemetry.io/blog/2024/collecting-otel-compliant-java-logs-from-files/otlpjson-architecture.png)

> 💡 **译注**：
> - **OTLP（OpenTelemetry Protocol）** 是 OTel 的标准数据传输协议，用于在 SDK、Collector 与后端之间传输 traces/metrics/logs。**OTLP/JSON** 是 OTLP 的一种编码格式（另有一种基于 protobuf 的二进制编码）。
> - **Connector** 是 Collector 的一种组件，既是上一段 pipeline 的 exporter、又是下一段 pipeline 的 receiver。这里的 OTLP/JSON connector 把 filelog receiver 读到的 JSON 文本解析为 OTLP 日志数据，再交给下游 pipeline 处理。
> - **Resource**（资源）是 OTel 中描述被观测实体（如服务名、版本、部署环境）的属性集合，会附加在每条遥测数据上。

## 配置 Java 应用输出 OTLP/JSON 日志

> [!NOTE]
>
> 博客文章的指引很容易过时。如遇问题，请参考这份[部署在 Kubernetes 上的示例应用](https://github.com/open-telemetry/opentelemetry-java-examples/blob/022fdfb8bdfb95a4e9d424af41441b7188b7d347/logging-k8s-stdout-otlp-json/README.md?from_branch=main)，它会持续更新并针对最新版本做测试。

无需改代码。继续用你偏好的日志库即可，包括模板化日志、mapped diagnostic context（MDC）和结构化日志。

```java
Logger logger = org.slf4j.LoggerFactory.getLogger(MyClass.class);
...
MDC.put("customerId", customerId);

logger.info("Order {} successfully placed", orderId);

logger.atInfo().
   .addKeyValue("orderId", orderId)
   .addKeyValue("outcome", "success")
   .log("placeOrder");
```

用 OTel JSON 格式（即 [OTLP/JSON](https://opentelemetry.io/docs/specs/otlp/#json-protobuf-encoding)）把 OTel Java 插桩捕获的日志导出到 stdout。[Logback](https://github.com/open-telemetry/opentelemetry-java-instrumentation/tree/afc68b59e011138621bff449432e88de79c54d1f/instrumentation/logback/logback-appender-1.0/javaagent?from_branch=main) 和 [Log4j](https://github.com/open-telemetry/opentelemetry-java-instrumentation/tree/afc68b59e011138621bff449432e88de79c54d1f/instrumentation/log4j/log4j-appender-2.17/javaagent?from_branch=main) 的配置参数是可选的，但推荐使用。

```bash
# Tested with opentelemetry-javaagent v2.10.0
#
# Details on -Dotel.logback-appender.* params on documentation page:
# https://github.com/open-telemetry/opentelemetry-java-instrumentation/tree/main/instrumentation/logback/logback-appender-1.0/javaagent

java -javaagent:/path/to/opentelemetry-javaagent.jar \
     -Dotel.logs.exporter=experimental-otlp/stdout \
     -Dotel.instrumentation.logback-appender.experimental-log-attributes=true \
     -Dotel.instrumentation.logback-appender.experimental.capture-key-value-pair-attributes=true \
     -Dotel.instrumentation.logback-appender.experimental.capture-mdc-attributes=* \
     -jar /path/to/my-app.jar
```

`-Dotel.logs.exporter=experimental-otlp/stdout` JVM 参数与环境变量 `OTEL_LOGS_EXPORTER="experimental-otlp/stdout"` 可互换使用。

> [!NOTE]
>
> OTLP logs exporter 目前是实验性的，可能变更。最新进展请查看 [Specification PR](https://github.com/open-telemetry/opentelemetry-specification/pull/4183)。

验证 stdout 上输出的 OTLP/JSON 日志。日志为 OTLP/JSON 格式，每行一个 JSON 对象，log record 嵌套在 `resourceLogs` 数组中。示例：

<details>
  <summary> <code>{"resourceLogs":[{"resource" ...}]}</code> </summary>

```json
{
  "resourceLogs": [
    {
      "resource": {
        "attributes": [
          {
            "key": "deployment.environment.name",
            "value": {
              "stringValue": "staging"
            }
          },
          {
            "key": "service.instance.id",
            "value": {
              "stringValue": "6ad88e10-238c-4fb7-bf97-38df19053366"
            }
          },
          {
            "key": "service.name",
            "value": {
              "stringValue": "checkout"
            }
          },
          {
            "key": "service.namespace",
            "value": {
              "stringValue": "shop"
            }
          },
          {
            "key": "service.version",
            "value": {
              "stringValue": "1.1"
            }
          }
        ]
      },
      "scopeLogs": [
        {
          "scope": {
            "name": "com.mycompany.checkout.CheckoutServiceServer$CheckoutServiceImpl",
            "attributes": []
          },
          "logRecords": [
            {
              "timeUnixNano": "1730435085776869000",
              "observedTimeUnixNano": "1730435085776944000",
              "severityNumber": 9,
              "severityText": "INFO",
              "body": {
                "stringValue": "Order order-12035 successfully placed"
              },
              "attributes": [
                {
                  "key": "customerId",
                  "value": {
                    "stringValue": "customer-49"
                  }
                },
                {
                  "key": "thread.id",
                  "value": {
                    "intValue": "44"
                  }
                },
                {
                  "key": "thread.name",
                  "value": {
                    "stringValue": "grpc-default-executor-1"
                  }
                }
              ],
              "flags": 1,
              "traceId": "42de1f0dd124e27619a9f3c10bccac1c",
              "spanId": "270984d03e94bb8b"
            }
          ]
        }
      ],
      "schemaUrl": "https://opentelemetry.io/schemas/1.24.0"
    }
  ]
}
```

</details>

## 配置 Collector 摄取 OTLP/JSON 日志

<figure class="figure"><img src="/blog/2024/collecting-otel-compliant-java-logs-from-files/otel-collector-otlpjson-pipeline.png"><figcaption>
			<p>
						<a href="https://www.otelbin.io/s/69739d790cf279c203fc8efc86ad1a876a2fc01a">在 OTelBin 中查看 Collector pipeline</a></p>
		</figcaption>
</figure>


```yaml
# tested with otelcol-contrib v0.112.0

receivers:
  filelog/otlp-json-logs:
    # start_at: beginning # for testing purpose, use "start_at: beginning"
    include: [/path/to/my-app.otlpjson.log]
  otlp:
    protocols:
      grpc:
      http:

processors:
  batch:
  resourcedetection:
    detectors: ['env', 'system']
    override: false

connectors:
  otlpjson:

service:
  pipelines:
    logs/raw_otlpjson:
      receivers: [filelog/otlp-json-logs]
      # (i) no need for processors before the otlpjson connector
      # Declare processors in the shared "logs" pipeline below
      processors: []
      exporters: [otlpjson]
    logs:
      receivers: [otlp, otlpjson]
      processors: [resourcedetection, batch]
      # remove "debug" for production deployments
      exporters: [otlphttp, debug]

exporters:
  debug:
    verbosity: detailed
  # Exporter to the OTLP backend like `otlphttp`
  otlphttp:
```

通过查看 OTel Collector Debug exporter 的输出来验证 Collector 采集到的日志：

```log
2024-11-01T10:03:31.074+0530	info	Logs	{"kind": "exporter", "data_type": "logs", "name": "debug", "resource logs": 1, "log records": 1}
2024-11-01T10:03:31.074+0530	info	ResourceLog #0
Resource SchemaURL: https://opentelemetry.io/schemas/1.24.0
Resource attributes:
     -> deployment.environment.name: Str(staging)
     -> service.instance.id: Str(6ad88e10-238c-4fb7-bf97-38df19053366)
     -> service.name: Str(checkout)
     -> service.namespace: Str(shop)
     -> service.version: Str(1.1)
ScopeLogs #0
ScopeLogs SchemaURL:
InstrumentationScope com.mycompany.checkout.CheckoutServiceServer$CheckoutServiceImpl
LogRecord #0
ObservedTimestamp: 2024-11-01 04:24:45.776944 +0000 UTC
Timestamp: 2024-11-01 04:24:45.776869 +0000 UTC
SeverityText: INFO
SeverityNumber: Info(9)
Body: Str(Order order-12035 successfully placed)
Attributes:
     -> customerId: Str(cust-12345)
     -> thread.id: Int(44)
     -> thread.name: Str(grpc-default-executor-1)
Trace ID: 42de1f0dd124e27619a9f3c10bccac1c
Span ID: 270984d03e94bb8b
Flags: 1
     {"kind": "exporter", "data_type": "logs", "name": "debug"}
```

在 OpenTelemetry 后端验证日志。

pipeline 端到端跑通后，请为生产环境做好准备：

- 在 OTel Collector 配置的 `logs` pipeline 中移除 `debug` exporter。
- 在日志框架（例如 `logback.xml`）中禁用文件和 console appender，但仍保留日志配置用于过滤日志。OTel Java agent 会把 JSON 日志输出到 stdout。

```xml
<!-- tested with logback-classic v1.5.11 -->
<configuration>
  <logger name="com.example" level="debug"/>
  <root level="info">
    <!-- No appender as the OTel Agent emits otlpjson logs through stdout -->
    <!--
      IMPORTANT enable a console appender to troubleshoot cases where
      logs are missing in the OTel backend
    -->
  </root>
</configuration>
```

## 在 Kubernetes 中配置 OpenTelemetry Collector 处理容器日志

为支持 Kubernetes 和容器特性，可在 pipeline 中加入内置的 [`container`](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/ae0d64c4c2131c7a4308417fa9549d984347dadc/pkg/stanza/docs/operators/container.md?from_branch=main) 解析步骤，无需专门的映射配置。

把 `<<namespace>>`、`<<pod_name>>`、`<<container_name>>` 替换为所需值，或使用更宽的 [glob 模式](https://pkg.go.dev/v.io/v23/glob)如 `*`。

```yaml
receivers:
  filelog/otlp-json-logs:
    # start_at: beginning # for testing purpose, use "start_at: beginning"
    include: [/var/log/pods/<<namespace>>_<<pod_name>>_*/<<container_name>>/]
    include_file_path: true
    operators:
      - type: container
        add_metadata_from_filepath: true

  otlp:
    protocols:
      grpc:
      http:

processors:
  batch:
  resourcedetection:
    detectors: ['env', 'system']
    override: false

connectors:
  otlpjson:

service:
  pipelines:
    logs/raw_otlpjson:
      receivers: [filelog/otlp-json-logs]
      # (i) no need for processors before the otlpjson connector
      # Declare processors in the shared "logs" pipeline below
      processors: []
      exporters: [otlpjson]
    logs:
      receivers: [otlp, otlpjson]
      processors: [resourcedetection, batch]
      # remove "debug" for production deployments
      exporters: [otlphttp, debug]

exporters:
  debug:
    verbosity: detailed
  # Exporter to the OTLP backend like `otlphttp`
  otlphttp:
```

## 结论

本文展示了如何用 OpenTelemetry 采集基于文件的 Java 日志。该方案易于搭建，是一种开箱即用的方案，可将 SLF4J/Logback 或 Log4j2 等框架的日志转换为符合 OTel 规范的 JSON 日志输出到 stdout，并携带所有 resource 与 log 属性。这种 JSON 格式确实冗长，但通常对性能影响很小，并在提供高上下文化、可与 traces 和 metrics 关联的日志之间取得了稳健的平衡。

如果哪一步不清楚或遇到问题，请参考这份[部署在 Kubernetes 上的示例应用](https://github.com/open-telemetry/opentelemetry-java-examples/blob/022fdfb8bdfb95a4e9d424af41441b7188b7d347/logging-k8s-stdout-otlp-json/README.md?from_branch=main)，它会持续更新并针对最新版本做测试。

有任何反馈或问题？请在 [GitHub](https://github.com/open-telemetry/opentelemetry-specification/pull/4183) 或 [Slack](https://opentelemetry.io/community/#develop-and-contribute)（`#otel-collector`）上联系。

---

## 总结

**关键结论**

- 从 Java 应用获取日志并导入 OpenTelemetry 兼容的日志后端，最简单的推荐方式是使用 OTLP 导出器
- 但某些场景因组织或可靠性需求必须将日志输出到文件或 stdout
- 传统方法是使用非结构化日志，通过正则表达式解析并添加上下文属性

**行文脉络**

- Java 日志的原生方案
- 配置 Java 应用输出 OTLP/JSON 日志
- 配置 Collector 摄取 OTLP/JSON 日志
- 在 Kubernetes 中配置 OpenTelemetry Collector 处理容器日志
- 结论

*（本段由正文结构与核心要点自动整理。）*

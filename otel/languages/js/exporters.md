# JavaScript Exporter 配置

> 原文: https://opentelemetry.io/docs/languages/js/exporters/

## 概述

遥测数据应先发送到 OTel Collector，再转发至后端。推荐使用 OTLP Exporter，因为它能完整保留 OTel 数据模型，不会丢失任何信息，并且大多数主流工具（Jaeger、Prometheus、各厂商后端）都原生支持 OTLP 协议。

---

## OTLP Exporter

OTLP（OpenTelemetry Protocol）是 OpenTelemetry 官方推荐的传输协议，适用于 Trace、Metrics 和 Logs 的导出。

### 本地测试用 Collector 快速启动

使用 Docker 运行一个本地 OTel Collector（用于测试）：

**collector-config.yaml：**

```yaml
# collector-config.yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318
exporters:
  debug:
    verbosity: detailed
service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [debug]
    metrics:
      receivers: [otlp]
      exporters: [debug]
    logs:
      receivers: [otlp]
      exporters: [debug]
```

**启动命令：**

```shell
docker run -p 4317:4317 -p 4318:4318 --rm \
  -v $(pwd)/collector-config.yaml:/etc/otelcol/config.yaml \
  otel/opentelemetry-collector
```

### 传输协议与对应包

根据需要选择一种传输协议，安装对应的 npm 包：

| 传输协议 | 需要安装的包 |
|---|---|
| HTTP/protobuf | `@opentelemetry/exporter-trace-otlp-proto` + `@opentelemetry/exporter-metrics-otlp-proto` |
| HTTP/JSON | `@opentelemetry/exporter-trace-otlp-http` + `@opentelemetry/exporter-metrics-otlp-http` |
| gRPC | `@opentelemetry/exporter-trace-otlp-grpc` + `@opentelemetry/exporter-metrics-otlp-grpc` |

> **注意：** gRPC 不支持浏览器环境，浏览器中请使用 HTTP/JSON 或 HTTP/protobuf。

### Node.js 使用示例（TypeScript，HTTP/protobuf 协议）

```ts
import * as opentelemetry from '@opentelemetry/sdk-node';
import { getNodeAutoInstrumentations } from '@opentelemetry/auto-instrumentations-node';
import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-proto';
import { OTLPMetricExporter } from '@opentelemetry/exporter-metrics-otlp-proto';
import { PeriodicExportingMetricReader } from '@opentelemetry/sdk-metrics';

const sdk = new opentelemetry.NodeSDK({
  traceExporter: new OTLPTraceExporter({
    url: '<your-otlp-endpoint>/v1/traces', // 默认值: http://localhost:4318/v1/traces
    headers: {},
  }),
  metricReader: new PeriodicExportingMetricReader({
    exporter: new OTLPMetricExporter({
      url: '<your-otlp-endpoint>/v1/metrics', // 默认值: http://localhost:4318/v1/metrics
      headers: {},
    }),
  }),
  instrumentations: [getNodeAutoInstrumentations()],
});
sdk.start();
```

---

## 浏览器环境注意事项

在浏览器中使用 OTLP Exporter 时，需要特别注意以下几点：

- **gRPC 不支持浏览器**：浏览器环境中只能使用 HTTP/JSON 或 HTTP/protobuf 协议。
- **内容安全策略（CSP）**：需要将 Collector 的域名添加到 `connect-src` 白名单中。
- **CORS 跨域配置**：必须在 Collector 端配置允许跨域请求的 CORS 头。
- **避免直接暴露 Collector**：不建议将 Collector 直接暴露到公网，应在前面放置反向代理（如 NGINX、Apache）。

### Collector 的 CORS 配置示例

```yaml
receivers:
  otlp:
    protocols:
      http:
        cors:
          allowed_origins:
            - https://foo.bar.com
            - https://*.test.com
          allowed_headers:
            - Example-Header
          max_age: 7200
```

### NGINX 反向代理示例

NGINX 反向代理可以处理浏览器的预检请求（OPTIONS），设置 `Access-Control-Allow-Origin` 头，并将请求代理到 `http://collector:4318`。这是推荐的浏览器端安全部署方式。

---

## Console Exporter（控制台导出器）

Console Exporter 适合在本地开发和调试阶段使用，将遥测数据输出到控制台。

- `ConsoleSpanExporter`：来自 `@opentelemetry/sdk-trace-node` 包，用于输出 Trace Span 数据。
- `ConsoleMetricExporter`：来自 `@opentelemetry/sdk-metrics` 包，用于输出 Metrics 数据。

---

## Jaeger

Jaeger 原生支持 OTLP 协议。只需使用标准的 OTLP Exporter 配置即可将数据发送到 Jaeger。

### 使用 Docker 启动 Jaeger

```shell
docker run --rm \
  -e COLLECTOR_ZIPKIN_HOST_PORT=:9411 \
  -p 16686:16686 -p 4317:4317 -p 4318:4318 -p 9411:9411 \
  jaegertracing/all-in-one:latest
```

- **Jaeger UI** 可通过端口 `16686` 访问：`http://localhost:16686`
- OTLP gRPC 端口：`4317`
- OTLP HTTP 端口：`4318`
- Zipkin 端口：`9411`

启动 Jaeger 后，直接使用前面介绍的标准 OTLP Exporter 配置即可。

---

## Prometheus

将指标数据导出到 Prometheus 有两种方式：

### 方式一（推荐）：使用 Prometheus 的 OTLP Receiver

启用 Prometheus 的 OTLP Receiver，然后使用标准的 OTLP Exporter 进行推送（push 模式）。

### 方式二：使用 PrometheusExporter（拉取模式）

`PrometheusExporter` 会启动一个 HTTP 服务器，以 Prometheus 文本格式序列化指标数据，供 Prometheus Server 主动抓取（pull 模式）。

**安装：**

```shell
npm install --save @opentelemetry/exporter-prometheus
```

**使用示例：**

```ts
import { PrometheusExporter } from '@opentelemetry/exporter-prometheus';

const sdk = new opentelemetry.NodeSDK({
  metricReader: new PrometheusExporter({ port: 9464 }), // 默认端口: 9464
  instrumentations: [getNodeAutoInstrumentations()],
});
sdk.start();
```

启动后，指标数据可通过以下地址访问：

```
http://localhost:9464/metrics
```

---

## Zipkin

Zipkin 是一个流行的分布式追踪系统。使用 `@opentelemetry/exporter-zipkin` 包可以将 Trace 数据发送到 Zipkin。

### 使用 Docker 启动 Zipkin

```shell
docker run --rm -d -p 9411:9411 --name zipkin openzipkin/zipkin
```

### 安装 Zipkin Exporter

```shell
npm install --save @opentelemetry/exporter-zipkin
```

### 使用示例

```ts
import { ZipkinExporter } from '@opentelemetry/exporter-zipkin';

const sdk = new opentelemetry.NodeSDK({
  traceExporter: new ZipkinExporter({}),
  instrumentations: [getNodeAutoInstrumentations()],
});
sdk.start();
```

---

## 自定义 Exporter

如果内置的 Exporter 无法满足需求，可以通过实现 `SpanExporter` 接口来创建自定义 Exporter。具体接口定义请参考 OTel JS API 文档。

---

## 批量处理（Batching）

推荐对 Span 和 Log Record 进行批量处理后再导出，以提升性能并减少网络请求次数。默认情况下，`NodeSDK` 使用批量处理器。

如果需要改用简单（非批量）处理器，可以按如下方式配置：

```ts
const sdk = new NodeSDK({
  spanProcessors: [new SimpleSpanProcessor(exporter)],
  instrumentations: [getNodeAutoInstrumentations()],
});
sdk.start();
```

> **说明：**
> - `SimpleSpanProcessor`：每个 Span 结束后立即导出，适合调试，不推荐用于生产环境。
> - 默认的批量处理器（`BatchSpanProcessor`）会将多个 Span 聚合后批量发送，性能更好，推荐用于生产环境。

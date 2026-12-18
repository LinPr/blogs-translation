# Apache APISIX 集成 OpenTelemetry 采集追踪数据

> 原文标题：Apache APISIX Integrates with OpenTelemetry to Collect Tracing Data
> 原文链接：<https://opentelemetry.io/blog/2022/apisix/>
> 发布日期：文中未注明

---

## 核心要点

- 该插件从 v2.13.0 开始支持，实现了追踪数据收集并通过 HTTP 协议发送到 OpenTelemetry Collector
- Receiver：接收数据（如 OTLP HTTP Receiver，默认端口 4318）
- 协议支持：当前支持 trace 协议，后续版本将支持 logs 和 metrics
- 采样器配置：支持多种采样策略（如 always_on、always_off、基于概率的采样）
- Processor：处理和转换数据

## 导读

本文介绍 Apache APISIX 的 `opentelemetry` 插件的概念，以及如何启用和部署该插件。（全文分 6 个小节展开。）

---

## 背景信息

OpenTelemetry 是一个开源的遥测数据采集与处理系统。它不仅提供多种 SDK 用于应用侧的遥测数据采集与上报，还提供数据采集端用于数据的接收、处理和导出。数据可以导出到任意一个或多个 OpenTelemetry 后端，例如 Jaeger、Zipkin 和 OpenCensus。你可以在 [registry](https://opentelemetry.io/ecosystem/registry/?s=collector) 中查看已适配 OpenTelemetry Collector 的插件列表。

![架构图](<https://opentelemetry.io/blog/2022/apisix/architecture-present.png)

## 插件介绍

Apache APISIX 的 `opentelemetry` 插件实现了追踪数据采集，并通过 HTTP 协议将数据发送到 OpenTelemetry Collector。Apache APISIX 从 v2.13.0 开始支持该特性。

OpenTelemetry 的一个特点是其 agent/SDK 不与后端实现绑定，这给用户在选择后端服务时带来了灵活性。换句话说，用户可以选择自己想要的后端服务（如 Zipkin、Jaeger），而不会影响应用侧。

`opentelemetry` 插件位于 agent 侧。它集成了 OpenTelemetry agent/SDK，并在 Apache APISIX 中应用其能力。它可以采集被追踪的请求、生成 `trace`，并将其转发到 OpenTelemetry Collector。它支持 `trace` 协议，下一版本将支持 OpenTelemetry 的 `logs` 和 `metrics` 协议。

> 💡 **译注**：OpenTelemetry Collector 通常由 receiver（接收器）、processor（处理器）、exporter（导出器）三类组件构成 pipeline；APISIX 作为网关，在此处扮演把 trace 数据发送给 Collector 的客户端角色。

## 启用插件

你需要在 `conf/config.yaml` 配置文件中启用 `opentelemetry` 插件并修改 collector 配置。

假设你已经在与 APISIX 相同的节点上部署了 OpenTelemetry Collector，并启用了 [OTLP HTTP Receiver](https://github.com/open-telemetry/opentelemetry-collector/blob/b3125cea266d6453df1bd48a17686f752f7d07d9/receiver/otlpreceiver/README.md?from_branch=main)。

> 需要完成 OpenTelemetry Collector 的部署？参见下方场景 [示例](#example)。

OTLP HTTP Receiver 的默认端口为 `4318`，`collector` 的地址即 OpenTelemetry Collector 的 HTTP Receiver 地址。相关字段请参见 [Apache APISIX 文档](https://apisix.apache.org/docs/apisix/next/plugins/opentelemetry/)。

一个典型的配置如下：

```yaml
plugins:
  ... # 其他已启用的插件
  - opentelemetry
plugin_attr:
  ...
  opentelemetry:
    trace_id_source: x-request-id
    resource:
      service.name: APISIX
    collector:
      address: 127.0.0.1:4318 # OTLP HTTP Receiver 地址
      request_timeout: 3
```

### 方法一：为特定路由启用插件

为了更方便地展示测试效果，示例中暂时将 `sampler` 设为全采样，以确保每次请求被追踪后都会生成 `trace` 数据，从而可以在 Web UI 上查看相关数据。你也可以根据实际情况设置相关参数。

```shell
curl http://127.0.0.1:9080/apisix/admin/routes/1 \
  -H 'X-API-KEY: edd1c9f034335f136f87ad84b625c8f1' \
  -X PUT -d '
{
    "uri": "/get",
    "plugins": {
        "opentelemetry": {
            "sampler": {
                "name": "always_on"
            }
        }
    },
    "upstream": {
        "type": "roundrobin",
        "nodes": {
            "httpbin.org:80": 1
        }
    }
}'
```

### 方法二：全局启用插件

你也可以通过 Apache APISIX 的 Global Rules 全局启用 `opentelemetry` 插件。全局配置完成后，仍需创建路由，否则无法测试。

```shell
curl 'http://127.0.0.1:9080/apisix/admin/global_rules/1' \
-H 'X-API-KEY: edd1c9f034335f136f87ad84b625c8f1' \
-X PUT -d '{
    "plugins": {
        "opentelemetry": {
            "sampler": {
                "name": "always_on"
            }
        }
    }
}'
```

### 方法三：通过 additional_attributes 为 Span 自定义标签

关于 `sampler` 和 `additional_attributes` 的配置，请参见 [Apache APISIX 文档](https://apisix.apache.org/docs/apisix/next/plugins/opentelemetry/#attributes)。其中 `additional_attributes` 是一系列 `Key:Value` 对，你可以用它为 Span 自定义标签，并随 Span 在 Web UI 上展示。通过 `additional_attributes` 把 `route_id` 和 `http_x-custom-ot-key` 添加到某条路由的 span 中，配置如下：

```shell
curl http://127.0.0.1:9080/apisix/admin/routes/1001 \
  -H 'X-API-KEY: edd1c9f034335f136f87ad84b625c8f1' \
  -X PUT -d '
{
    "uri": "/put",
    "plugins": {
        "opentelemetry": {
            "sampler": {
                "name": "always_on"
            },
            "additional_attributes":[
                "route_id",
                "http_x-custom-ot-key"
            ]
        }
    },
    "upstream": {
        "type": "roundrobin",
        "nodes": {
            "httpbin.org:80": 1
        }
    }
}'
```

## 测试并验证插件

你可以通过上述三种方法中的任意一种启用 `opentelemetry` 插件。下面的示例使用方法三创建一条路由。创建成功后，按以下命令访问该路由：

```shell
curl -X PUT -H `x-custom-ot-key: test-ot-val` http://127.0.0.1:9080/put
```

访问成功后，你可以在 Jaeger UI 中看到类似 `/put` 的 span 详情，并能在 Tags 列表中看到路由中的自定义标签：`http_x-custom-ot-key` 和 `route_id`。

![Jaeger UI](<https://opentelemetry.io/blog/2022/apisix/jaeger-ui-1.png)

需要注意，`additional_attributes` 配置会从 Apache APISIX 和 NGINX 变量中取值作为 `attribute` 值，因此 `additional_attributes` 必须是有效的 Apache APISIX 或 NGINX 变量。它也包含 HTTP Header，但在取 http header 时需要给变量名加 `http_` 前缀。如果变量不存在，则不会显示该 `tag`。

## 示例

本场景示例通过简单修改 OpenTelemetry Collector 示例，将 Collector、Jaeger、Zipkin 部署为后端服务，并启动两个示例应用（Client 和 Server），其中 Server 提供 HTTP 服务，Client 会循环调用 Server 提供的 HTTP 接口，从而形成由两个 span 组成的调用链。

### 第一步：部署 OpenTelemetry

下面以 `docker compose` 为例。其他部署方式参见 [快速开始](https://opentelemetry.io/docs/collector/quick-start/)。

可使用以下命令部署[^1]：

```shell
git clone https://github.com/open-telemetry/opentelemetry-collector-contrib.git
cd opentelemetry-collector-contrib/examples/demo
docker compose up -d
```

在浏览器中访问 <http://127.0.0.1:16886>（Jaeger UI）或 <http://127.0.0.1:9411/zipkin>（Zipkin UI）。如果能正常访问，则部署成功。

以下截图展示了成功访问的示例。

![Jaeger UI](<https://opentelemetry.io/blog/2022/apisix/jaeger-ui-2.png)

![Zipkin UI](<https://opentelemetry.io/blog/2022/apisix/zipkin-ui-1.png)

### 第二步：配置测试环境

引入 Apache APISIX 服务后，最终应用的拓扑如下图所示。

![示例拓扑](<https://opentelemetry.io/blog/2022/apisix/demo-topology.png)

Trace 数据上报流程如下。由于 Apache APISIX 单独部署，并不在 docker-compose 的网络中，Apache APISIX 通过本地映射的端口（`127.0.0.1:4138`）访问 OpenTelemetry Collector 的 OTLP HTTP Receiver。

![Trace 数据上报流程](<https://opentelemetry.io/blog/2022/apisix/trace-data-flow.png)

数据流示意如下：

```
        demo-client                APISIX                     Collector              后端
        ┌────────────┐   HTTP    ┌──────────┐   OTLP/HTTP  ┌──────────┐   OTLP   ┌────────┐
        │ 调用 /hello │─────────▶│ opentelem │────────────▶│ receiver │────────▶│Jaeger/ │
        │            │           │  plugin   │             │ →exporter│          │Zipkin  │
        └────────────┘           └──────────┘             └──────────┘          └────────┘
                                          本地映射 127.0.0.1:4138
```

你需要确保已启用 `opentelemetry` 插件并重新加载 Apache APISIX。

可使用以下示例创建路由并为采样启用 `opentelemetry` 插件：

```shell
curl http://127.0.0.1:9080/apisix/admin/routes/1 \
-H 'X-API-KEY: edd1c9f034335f136f87ad84b625c8f1' \
-X PUT -d '
{
  "uri": "/hello",
  "plugins": {
      "opentelemetry": {
          "sampler": {
            "name": "always_on"
          }
      }
  },
  "upstream": {
      "type": "roundrobin",
      "nodes": {
          "127.0.0.1:7080": 1
      }
  }
}'
```

修改 `./examples/demo/otel-collector-config.yaml` 文件以添加 OTLP HTTP Receiver。

```yaml
receivers:
otlp:
  protocols:
    grpc:
    http: ${ip:port} # 添加 OTLP HTTP Receiver，默认端口为 4318
```

修改 `docker-compose.yaml` 文件。

你需要修改配置文件，把 Client 调用 Server 的接口地址改为 Apache APISIX 的地址，并将 OTLP HTTP Receiver 和 Server 服务的端口映射到本地。

以下是修改配置后的完整 `docker-compose.yaml`：

```yaml
version: '2'
services:
  # Jaeger
  jaeger-all-in-one:
    image: jaegertracing/all-in-one:latest
    ports:
      - '16686:16686' # jaeger ui 端口
      - '14268'
      - '14250'

  # Zipkin
  zipkin-all-in-one:
    image: openzipkin/zipkin:latest
    ports:
      - '9411:9411'

  # Collector
  otel-collector:
    image: ${OTELCOL_IMG}
    command: ['--config=/etc/otel-collector-config.yaml', '${OTELCOL_ARGS}']
    volumes:
      - ./otel-collector-config.yaml:/etc/otel-collector-config.yaml
    ports:
      - '1888:1888' # pprof extension
      - '8888:8888' # Collector 暴露的 Prometheus 指标
      - '8889:8889' # Prometheus exporter 指标
      - '13133:13133' # health_check extension
      - '4317' # OTLP gRPC receiver
      - '4318:4318' # 添加 OTLP HTTP Receiver 端口映射
      - '55670:55679' # zpages extension
    depends_on:
      - jaeger-all-in-one
      - zipkin-all-in-one

  demo-client:
    build:
      dockerfile: Dockerfile
      context: ./client
    environment:
      - OTEL_EXPORTER_OTLP_ENDPOINT=otel-collector:4317
      - DEMO_SERVER_ENDPOINT=http://172.17.0.1:9080/hello # APISIX 地址
    depends_on:
      - demo-server

  demo-server:
    build:
      dockerfile: Dockerfile
      context: ./server
    environment:
      - OTEL_EXPORTER_OTLP_ENDPOINT=otel-collector:4317
    ports:
      - '7080:7080' # 将 Server 端口映射到主机
    depends_on:
      - otel-collector

  prometheus:
    container_name: prometheus
    image: prom/prometheus:latest
    volumes:
      - ./prometheus.yaml:/etc/prometheus/prometheus.yml
    ports:
      - '9090:9090'
```

需要注意的是，`demo-client.environment.DEMO_SERVER_ENDPOINT` 需要改为你的 Apache APISIX 地址，并确保在容器中能正常访问。

当然，你也可以通过 `docker-compose.yaml` 部署 Apache APISIX。详见 [通过 Docker 安装](https://hub.docker.com/r/apache/apisix)。

### 第三步：验证输出

重新部署完成后，你可以访问 Jaeger UI 或 Zipkin UI，看到 Trace 中包含了 APISIX 的 Span，如下图所示：

![Jaeger UI](<https://opentelemetry.io/blog/2022/apisix/jaeger-ui-3.png)

![Zipkin UI](<https://opentelemetry.io/blog/2022/apisix/zipkin-ui-2.png)

当 demo-server 未被插桩时，启用该插件依然能获得 demo-server 行为的可见性。虽然这不是典型场景，但它可以替代对 demo-server 的真正插桩，并提供相当的价值。

![upstream 未插桩](<https://opentelemetry.io/blog/2022/apisix/upstream-not-instrumented.png)

当请求未到达 demo-server 时，输出将不包含 demo-server 的 span。

![demo-server 断开](<https://opentelemetry.io/blog/2022/apisix/demo-server-disconnected.png)

## 禁用插件

如果临时不需要某条路由的 trace 采集，只需修改路由配置，删除配置中 `plugins` 下的 `opentelemetry` 部分。

如果你是通过绑定 Global Rules 全局启用的 `opentelemetry`，可以移除该全局插件配置。

注意，禁用 `opentelemetry` 插件只会断开 APISIX 的 span，client 和 server 的 span 仍会保持连接。

## 总结

Apache APISIX 集成 OpenTelemetry 后，可以轻松对接市面上众多 Trace 系统。Apache APISIX 也正积极与社区合作，打造更强大的生态。

Apache APISIX 目前还在开发更多插件以支持与更多服务的集成，如果你感兴趣，欢迎在 GitHub 上[发起讨论](https://github.com/apache/apisix/discussions)，或通过[邮件列表](https://apisix.apache.org/docs/general/join/#subscribe-to-the-mailing-list)交流。

_本文的一个版本[最初发布](originally posted)在 Apache APISIX 博客上。_

[^1]: `docker-compose` 已弃用。详见 [迁移到 Compose V2](https://docs.docker.com/compose/)。

[originally posted]: <https://apisix.apache.org/blog/2022/02/28/apisix-integration-opentelemetry-plugin/>

# 一个 Docker 镜像里的 OpenTelemetry 后端：介绍 grafana/otel-lgtm

> 原文标题：An OpenTelemetry backend in a Docker image: Introducing grafana/otel-lgtm
> 原文链接：https://grafana.com/blog/an-opentelemetry-backend-in-a-docker-image-introducing-grafana-otel-lgtm/
> 发布日期：2024-03-13

---


## 核心要点

- 默认情况下，OpenTelemetry 每 60 秒导出一次信号
- 不过随着即将到来的 Loki 3.x 发布，情况会有显著变化 —— Loki 3.x 将不再用 JSON 表示 OpenTelemetry 日志
- 4317：OpenTelemetry gRPC endpoint
- 4318：OpenTelemetry HTTP endpoint
- Grafana 把这三个数据库都配置为数据源，并在 3000 端口暴露其 Web UI

## 导读

OpenTelemetry 是一个颇受欢迎的开源项目，用于对应用插桩、生成、收集并导出遥测数据 —— 包括 metrics、logs 与 traces。但 OTel 并不提供监控后端 —— 而这恰恰是 Grafana 技术栈发挥作用的地方。（全文分 7 个小节展开。）

---

在 Grafana Labs，我们[完全投入 OpenTelemetry 项目](https://grafana.com/blog/2024/01/31/opentelemetry-and-grafana-labs-whats-new-and-whats-next/?pg=an-opentelemetry-backend-in-a-docker-image-introducing-grafana-otel-lgtm&plcmt=in-text)与社区。我们持续专注于把兼容性构建进开源项目与产品中，并帮助用户把 OpenTelemetry 与 Grafana 结合起来推进可观测性策略。

顺着这个方向，今天我们推出 `grafana/otel-lgtm` —— 一个让你能轻松用 OpenTelemetry 起步开源监控的 Docker 镜像。

我们将看看 `grafana/otel-lgtm` 如何工作、如何运行这个镜像、如何用 OpenTelemetry 数据填充数据库，以及如何跑查询。最后，我们简要探讨如何用 `grafana/otel-lgtm` 对 OpenTelemetry 应用做自动化集成测试。

**注意：**`grafana/otel-lgtm` Docker 镜像是一个开源的 OpenTelemetry 后端，面向开发、演示与测试环境。如果你在寻找生产可用、开箱即用的方案，以便用 OpenTelemetry 与 Prometheus 监控应用并最小化 MTTR，你应该试试 [Grafana Cloud Application Observability](https://grafana.com/products/cloud/application-observability/?pg=an-opentelemetry-backend-in-a-docker-image-introducing-grafana-otel-lgtm&plcmt=in-text)。

## Docker 镜像快速概览

`grafana/otel-lgtm` 镜像包含一个预配置的 OpenTelemetry 后端，基于 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/)、[Prometheus](https://github.com/prometheus/prometheus)、[Loki](https://github.com/grafana/loki/)、[Tempo](https://github.com/grafana/tempo/) 与 [Grafana](https://github.com/grafana/grafana)。

OpenTelemetry Collector 在 4317（gRPC）与 4318（HTTP）端口接收 OpenTelemetry 信号。它把 metrics 转发到 Prometheus 数据库、把 spans 转发到 Tempo 数据库、把 logs 转发到 Loki 数据库。Grafana 把这三个数据库都配置为数据源，并在 3000 端口暴露其 Web UI。

%3Aquality(90)%2F&w=3840&q=75)

该镜像可在 [Docker Hub](https://hub.docker.com/r/grafana/otel-lgtm/tags) 上获取，源码见 [GitHub](https://github.com/grafana/docker-otel-lgtm/)。

## 运行 Docker 容器

用 `grafana/otel-lgtm`，你可以用一条命令在笔记本上跑起一个 OpenTelemetry 的开源后端：

```
docker run -p 3000:3000 -p 4317:4317 -p 4318:4318 --rm -ti grafana/otel-lgtm
```

容器启动可能需要一分钟。启动完成后，容器会向控制台打印下面这行：

```
The OpenTelemetry collector and the Grafana LGTM stack are up and running.
```

在上面的命令行示例中，我们用 `-p` 开关暴露容器的几个端口。3000 端口由 Grafana UI 使用，4317 与 4318 则为 OpenTelemetry Collector 暴露。我们会在下面几节里解释这些组件的用法。

做个快速测试：容器跑起来后，你可以在 [http://localhost:3000](http://localhost:3000) 登录 Grafana UI（用户名 admin，密码 admin）。此时你看不到什么有意思的数据。下一步是运行一个用 OpenTelemetry 插桩的应用，发送一些 metrics、traces 与 logs。

## 发送 OpenTelemetry 信号

OpenTelemetry 线协议（line protocol）定义了发送 [OpenTelemetry 信号](https://opentelemetry.io/docs/specs/otel/glossary/#signals)的两种方式：gRPC 与 HTTP。`grafana/otel-lgtm` 镜像两者都支持，并在 OpenTelemetry 默认端口上接收信号：

- 4317：OpenTelemetry gRPC endpoint
- 4318：OpenTelemetry HTTP endpoint

默认情况下，任何用 OpenTelemetry 插桩的应用都会自动把 metrics、traces 与 logs 发送到 localhost 上的某一个端口。无需任何配置。

如果你手头没有示例应用，可以在 [https://github.com/grafana/docker-otel-lgtm](https://github.com/grafana/docker-otel-lgtm) 的 `examples/` 目录里找到用多种编程语言写的示例 REST 服务。每个示例都包含运行说明。示例跑起来后，用浏览器访问该示例应用，多刷新几次以产生一些网络流量。

默认情况下，OpenTelemetry 每 60 秒导出一次信号。虽然这对生产环境是合理的默认值，但当你在笔记本上做实验、想快速看到数据时，这个间隔有点长。有一个标准环境变量可用来[设置更短的导出间隔](https://opentelemetry.io/docs/specs/otel/configuration/sdk-environment-variables/#periodic-exporting-metricreader)：

```
export OTEL_METRIC_EXPORT_INTERVAL=500
```

在你的应用启动之前设置这个变量，就能更快看到你的 OpenTelemetry metrics、traces 与 logs。

## 在 Grafana 中查看示例仪表盘

`grafana/otel-lgtm` 镜像包含几个示例 Grafana 仪表盘，它们基于 OpenTelemetry 的语义约定（semantic conventions），例如 [HTTP metrics](https://opentelemetry.io/docs/specs/semconv/http/http-metrics/) 或 [runtime metrics](https://opentelemetry.io/docs/specs/semconv/runtime/)。其目标是提供简单的入门示例，而不是提供最精巧的仪表盘。你可以在 Grafana UI 的 **Dashboards** 菜单中找到这些仪表盘：[http://localhost:3000/dashboards](http://localhost:3000/dashboards)。

%3Aquality(90)%2F&w=3840&q=75)

## 在 Grafana Explore 中执行查询

除了浏览示例仪表盘，你还可以用 [Grafana Explore](https://grafana.com/docs/grafana/latest/explore/?pg=an-opentelemetry-backend-in-a-docker-image-introducing-grafana-otel-lgtm&plcmt=in-text)手动执行查询。在 Explore 视图左上角的下拉列表中选择数据源。

- *[Prometheus](https://grafana.com/docs/grafana/latest/datasources/prometheus/?pg=an-opentelemetry-backend-in-a-docker-image-introducing-grafana-otel-lgtm&plcmt=in-text)* [数据源](https://grafana.com/docs/grafana/latest/datasources/prometheus/?pg=an-opentelemetry-backend-in-a-docker-image-introducing-grafana-otel-lgtm&plcmt=in-text)让你对 metrics 数据库执行 [PromQL](https://prometheus.io/docs/prometheus/latest/querying/basics/) 查询。如果你不熟悉 PromQL，可以用查询构建器从下拉菜单中选择指标。
- *[Tempo](https://grafana.com/docs/grafana/latest/datasources/tempo/?pg=an-opentelemetry-backend-in-a-docker-image-introducing-grafana-otel-lgtm&plcmt=in-text)* [数据源](https://grafana.com/docs/grafana/latest/datasources/tempo/?pg=an-opentelemetry-backend-in-a-docker-image-introducing-grafana-otel-lgtm&plcmt=in-text)让你对 trace 数据库执行 [TraceQL](https://grafana.com/docs/tempo/latest/traceql/?pg=an-opentelemetry-backend-in-a-docker-image-introducing-grafana-otel-lgtm&plcmt=in-text) 查询。如果你不熟悉 TraceQL，可以用查询构建器通过下拉菜单搜索 trace。
- *[Loki](https://grafana.com/docs/grafana/latest/datasources/loki/?pg=an-opentelemetry-backend-in-a-docker-image-introducing-grafana-otel-lgtm&plcmt=in-text)* [数据源](https://grafana.com/docs/grafana/latest/datasources/loki/?pg=an-opentelemetry-backend-in-a-docker-image-introducing-grafana-otel-lgtm&plcmt=in-text)用于用 [LogQL](https://grafana.com/docs/loki/latest/query/?pg=an-opentelemetry-backend-in-a-docker-image-introducing-grafana-otel-lgtm&plcmt=in-text) 探索日志。如果你不熟悉 LogQL，可以用 label 浏览器按 label 选择日志。

### 用 PromQL 查询 OpenTelemetry metrics

OpenTelemetry 把标准指标名与属性名定义为[语义约定](https://opentelemetry.io/docs/specs/semconv/general/metrics/)的一部分。例如，任何用 OpenTelemetry 插桩的 HTTP 服务都会在 OpenTelemetry 中提供一个名为 `http.server.request.duration` 的 histogram 指标。

[Prometheus 与 OpenMetrics 兼容性](https://opentelemetry.io/docs/specs/otel/compatibility/prometheus_and_openmetrics/)规范定义了 OpenTelemetry 指标名如何映射到 Prometheus 指标名，且映射可能随版本与配置而变化。默认情况下，请求耗时 histogram 在 Prometheus 中会表现为三条时序：

`http_server_request_duration_seconds_count`<br> `http_server_request_duration_seconds_sum`<br> `http_server_request_duration_seconds_bucket`

`_count` 表示应用启动以来的请求总数。`_sum` 表示应用启动以来服务请求所花的总时间，而 `_bucket` 指标是实际的 histogram 桶。在 Explore 视图中输入这些指标名，就能看到原始值。

下一步是应用一个 [PromQL 函数](https://prometheus.io/docs/prometheus/latest/querying/functions/)，从这个计数中提取有用的信息。最常用、最有用的 PromQL 函数是 `rate()`，它给出 counter 每秒的增长速率。

下面是一个简单的 PromQL 查询示例。它会给出你的 HTTP endpoint 每秒的请求速率：

`rate(http_server_request_duration_seconds_count[$__rate_interval])`

想要更复杂的 PromQL 查询示例，请看看示例仪表盘里用到的查询。

### 用 TraceQL 查询 OpenTelemetry metrics

在 Grafana Explore 中切换到 Tempo 数据源，就能对 Tempo 数据库执行 [TraceQL](https://grafana.com/docs/tempo/latest/traceql/?pg=an-opentelemetry-backend-in-a-docker-image-introducing-grafana-otel-lgtm&plcmt=in-text) 查询。下面是一个简单示例，查询所有包含名为 `rolldice` 的服务的 trace（`rolldice` 是 [Github.com/grafana/docker-otel-lgtm](http://github.com/grafana/docker-otel-lgtm) 上 `examples/` 目录里的示例服务之一）：

`{.service.name="rolldice"}`

OpenTelemetry 的[语义约定](https://opentelemetry.io/docs/specs/semconv/http/http-spans/)定义了各种你可以用来过滤的属性。例如，下面这条只显示 HTTP 状态码为 500 的 span：

`{.service.name="rolldice" && .http.response.status_code=500}`

TraceQL 是一门强大的查询语言，它不仅能按属性过滤，还能按时间与时长过滤。此外，它还提供 `count()`、`avg()`、`min()`、`max()` 与 `sum()` 这类聚合。看[文档](https://grafana.com/docs/tempo/latest/traceql/?pg=an-opentelemetry-backend-in-a-docker-image-introducing-grafana-otel-lgtm&plcmt=in-text)了解更多。

### 用 LogQL 查询 OpenTelemetry logs

在 Grafana Explore 中切换到 Loki 数据源，就能对 Loki 数据库执行 [LogQL](https://grafana.com/docs/loki/latest/query/?pg=an-opentelemetry-backend-in-a-docker-image-introducing-grafana-otel-lgtm&plcmt=in-text) 查询。***注意：**本节是「用 Loki 2.x 查询 OpenTelemetry 日志」的入门介绍。不过随着[即将到来的 Loki 3.x 发布](https://grafana.com/blog/2023/12/20/the-concise-guide-to-grafana-loki-everything-you-need-to-know-about-labels/?pg=an-opentelemetry-backend-in-a-docker-image-introducing-grafana-otel-lgtm&plcmt=in-text)，情况会有显著变化 —— Loki 3.x 将不再用 JSON 表示 OpenTelemetry 日志。*

OpenTelemetry 日志除了实际的日志正文之外，还包含元数据。今天，`grafana/otel-lgtm` 使用 [Loki exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/exporter/lokiexporter/README.md)把 OpenTelemetry 日志转换成 Loki 格式。Loki exporter 会把 OpenTelemetry 日志格式化为 JSON blob。

例如，如果你用 label 浏览器查看 `INFO` 日志，最终会得到这样的查询：

`{level="INFO"}`

该查询的结果是表示 OpenTelemetry 数据的 JSON blob。这些 JSON blob 里有一个含实际日志行的 `body` 字段，以及许多带元数据的附加字段。能看到有哪些元数据固然不错，但这种格式让人很难读出实际的日志行。

下面这条查询把 blob 解析为 JSON 对象，并定义一种只包含日志正文的行格式：

`{level="INFO"} | json | line_format "{{.body}}"`

结果就是你通常期待的控制台日志数据。

即将到来的 Loki 3.0 版本将内置 OpenTelemetry 日志支持。这将使 Loki exporter 变得多余。Loki 将原生支持 OpenTelemetry 元数据，不再需要 JSON 解析。`grafana/otel-lgtm` 会在 Loki 3.0 可用后立即切换过去。

## 用 grafana/otel-lgtm 做集成测试

虽然 `grafana/otel-lgtm` 是上手 Grafana 与 OpenTelemetry 的好方法，它也非常适合集成测试。

如果你构建了一个提供 OpenTelemetry 信号的应用，你可能想写集成测试来验证这些信号符合预期。从零写这样的测试工作量很大，因为你需要搭一个临时监控后端来发送数据。使用像 [testcontainers](https://testcontainers.com/) 这样的基于 Docker 的集成测试框架加上 `grafana/otel-lgtm` 镜像，可以让这类测试大幅简化。

首先，把你的测试框架配置为启动 `grafana/otel-lgtm`，并等待控制台输出中出现下面这行：

`The OpenTelemetry collector and the Grafana LGTM stack are up and running.`

这一行表明容器已准备好接收数据与查询。如果你使用 [testcontainers](https://testcontainers.com/)，可以用[日志输出等待策略（Log output wait strategy）](https://java.testcontainers.org/features/startup_and_waits/#log-output-wait-strategy)实现。

然后，运行你的测试场景，向 Docker 容器发送 OpenTelemetry 信号。

最后，用 Grafana 的 [HTTP API](https://grafana.com/docs/grafana/latest/developers/http_api/?pg=an-opentelemetry-backend-in-a-docker-image-introducing-grafana-otel-lgtm&plcmt=in-text)对这些数据源执行查询，验证预期的遥测信号存在。

下面的示例用 `curl` 命令演示这些请求如何工作。在你的测试里，请用你喜欢的 HTTP 客户端代替 `curl`。

第一个示例展示如何向 Prometheus 查询名为 `http_server_request_duration_seconds_count` 的指标：


```
curl --user "admin:admin" \
	--data-urlencode 'query=http_server_request_duration_seconds_count' \
	http://localhost:3000/api/datasources/proxy/uid/prometheus/api/v1/query
```

下一个示例展示如何向 Tempo 查询 HTTP 状态码为 200 的 trace：


```
curl --user "admin:admin"  \
	--data-urlencode 'q={span.http.response.status_code="200"}' \
	http://localhost:3000/api/datasources/proxy/uid/tempo/api/search
```

最后，下面的示例展示如何向 Loki 查询日志：


```
curl --user "admin:admin" \
--data-urlencode 'query={level="INFO"} | json | line_format "{{.body}}"' \	http://localhost:3000/api/datasources/proxy/uid/loki/loki/api/v1/query_range
```

在集成测试中使用这类查询，是自动验证应用遥测数据的一条简单路径。

## 展望

总的来说，`grafana/otel-lgtm` 镜像既是用 OpenTelemetry 起步开源监控的好方式，也能简化集成测试。

我们很高兴看到社区采用我们的镜像。目前 Red Hat 的 [Quarkus Java 技术栈](https://quarkus.io/)里有一个[开放的 PR](https://github.com/quarkusio/quarkus/pull/38448)，会把 `grafana/otel-lgtm` 作为一个 Quarkus 扩展加入。这会让用 Quarkus 起步 OpenTelemetry 与 Grafana 更加容易。如果你有项目能从这个镜像中受益，请告诉我们，我们很乐意帮忙。你可以在 GitHub 上或我们社区 Slack 的 #OpenTelemetry 频道联系我们。

我们的主要目标是让 `grafana/otel-lgtm` 保持小而简单，所以不会往镜像里塞额外功能。话虽如此，往后我们会加入更多示例与仪表盘，并保持数据库版本最新。如果你有想被收录进 [github.com/grafana/docker-otel-lgtm](http://github.com/grafana/docker-otel-lgtm) 仓库的示例或仪表盘，请创建 issue 或 PR。

期待听到你的反馈！

下图展示这个镜像内部的组件与端口关系：

```
                     docker run -p 3000:3000 \
                                -p 4317:4317 \
                                -p 4318:4318
 ┌──────────────────────────────────────────────────────────────────┐
 │  grafana/otel-lgtm 容器                                           │
 │                                                                  │
 │  被插桩应用                                                       │
 │   metrics / traces / logs                                         │
 │        │                                                         │
 │        │ OTLP                                                     │
 │        ├──── gRPC :4317 ────┐                                     │
 │        └──── HTTP :4318 ────┤                                     │
 │                             ▼                                     │
 │                 ┌───────────────────────┐                         │
 │                 │ OpenTelemetry         │                         │
 │                 │ Collector             │                         │
 │                 └───┬───────┬───────┬───┘                         │
 │            metrics  │       │spans  │logs                          │
 │                     ▼       ▼       ▼                             │
 │              ┌──────────┐ ┌──────┐ ┌──────┐                        │
 │              │Prometheus│ │Tempo │ │Loki  │                        │
 │              └────┬─────┘ └──┬───┘ └──┬───┘                        │
 │                   └──────────┼────────┘                           │
 │                              │ 三者均为数据源                      │
 │                              ▼                                    │
 │                    ┌──────────────────┐                           │
 │                    │ Grafana UI :3000 │                           │
 │                    │ Explore / Dash   │                           │
 │                    └──────────────────┘                           │
 └──────────────────────────────────────────────────────────────────┘

 查询语言：PromQL（Prometheus）/ TraceQL（Tempo）/ LogQL（Loki）
```

注意三个端口的角色：4317/4318 是**入口**（收数据），3000 是**出口**（看数据）。

> 💡 **译注**：几个实操要点。第一，`OTEL_METRIC_EXPORT_INTERVAL` 单位是**毫秒**，所以示例里的 `500` 表示 0.5 秒，而不是 500 秒 —— 做本地实验时把它调小就是为了不用干等 60 秒。第二，`http.server.request.duration` 是 OTel 的**指标名**（点号分隔），落到 Prometheus 后会变成 `http_server_request_duration_seconds_*`（下划线 + 单位后缀），两套命名不能混着写 —— 这是 OTel 与 Prometheus 兼容层最容易踩的坑。第三，Loki 2.x 用 JSON blob 存 OTel 日志，所以需要 `| json | line_format "{{.body}}"` 才能读出正文；Loki 3.0 原生支持 OTel 日志后这一步就不需要了（该改动见 1464 那篇）。第四，这个镜像明确**不适用于生产** —— 它用的是本地文件系统存储、单实例、无鉴权（admin/admin），生产请用 Grafana Cloud Application Observability 或自己搭高可用 LGTM。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 默认情况下，OpenTelemetry 每 60 秒导出一次信号
- 不过随着即将到来的 Loki 3.x 发布，情况会有显著变化 —— Loki 3.x 将不再用 JSON 表示 OpenTelemetry 日志
- 4317：OpenTelemetry gRPC endpoint

**行文脉络**

- Docker 镜像快速概览
- 运行 Docker 容器
- 发送 OpenTelemetry 信号
- 在 Grafana 中查看示例仪表盘
- 在 Grafana Explore 中执行查询
- 用 grafana/otel-lgtm 做集成测试
- 展望

*（本段由正文结构与核心要点自动整理。）*

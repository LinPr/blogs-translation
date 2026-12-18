# 用 OpenTelemetry Collector 把 trace 发送到 Grafana Cloud 的 Tempo 服务

> 原文标题：How to send traces to Grafana Cloud’s Tempo service with OpenTelemetry Collector
> 原文链接：https://grafana.com/blog/how-to-send-traces-to-grafana-clouds-tempo-service-with-opentelemetry-collector/
> 发布日期：2021-04-14

---

## 核心要点

- Grafana Cloud 的 Tempo 服务（当时处于 beta）暴露的是一个符合 OpenTelemetry `TraceService` 的 gRPC 端点，认证方式是 HTTP Basic，所以 Grafana Agent 只是便利工具，不是必需组件。
- 任何能带正确 `authorization` header 调这个端点的工具都能写入 trace；本文用的工具是 OpenTelemetry Collector 0.23.0。
- Collector 配置分四段：`receivers`（本例 Jaeger Thrift compact）、`processors`（`batch`）、`exporters`（`otlp`，endpoint 指向 `tempo-us-central1.grafana.net:443`）、`service.pipelines` 把三者串起来。
- 凭证就是 `<user>:<password>` 的 base64；Grafana Cloud 页面上的用户名加上 Security → API Keys 里生成的 key 拼起来做编码。
- 验证方式是拿 HotROD 打到 stdout 的 `trace_id`，去 Grafana Cloud 的 Explore 中按 trace ID 检索。

## 导读

这篇是一份可直接照抄的接入指南，回答的是「手里只有 OpenTelemetry Collector、没有 Grafana Agent，能不能把 trace 送进 Grafana Cloud」。答案是能：Grafana Cloud 的 Tempo 端点本身就是标准 OTLP gRPC 服务，只多了一层 HTTP Basic 认证，剩下的就是把 `receivers`、`processors`、`exporters`、`service` 四段配置写对。读完你会拿到一份可运行的 `otel-config.yaml` 和 `docker-compose.yaml`，并且清楚那串 base64 凭证到底是怎么拼出来的——这是整份配置里最容易错的一处。

---

作为一家开源公司，我们理解开放标准和互操作性的价值。这对 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-send-traces-to-grafana-clouds-tempo-service-with-opentelemetry-collector&plcmt=in-text) 和我们用于 trace 的托管 Tempo 服务同样成立，后者目前处于 beta 阶段。

[Grafana Agent](https://github.com/grafana/agent) 让向 Grafana Cloud 发送 trace 变得简单，但它不是必需的。事实上，Grafana Cloud 的 Tempo 服务对外暴露的是一个符合标准的 gRPC 端点，它遵循 [Open Telemetry TraceService](https://github.com/open-telemetry/opentelemetry-proto/blob/e62655731f02540dd57785f1e7d0126ee9e1bcc4/opentelemetry/proto/collector/trace/v1/trace_service.proto#L29)，并使用 HTTP Basic 认证。任何能用正确的 HTTP header 调用这个端点的工具，都可以发送 trace。

本文会演示如何用 [OpenTelemetry Collector](https://github.com/open-telemetry/opentelemetry-collector) 做到这一点。

## 准备工作

第一步是在 My Account 页面拿到你的 Grafana Cloud URL 和 Tempo 凭证。选择对应的 stack，然后点 Send Traces 查看用户名和 URL。API Key 在 Security -> API Keys 里管理。

## 配置 Collector

接下来是为 OpenTelemetry Collector 创建配置文件。新建一个名为 `otel-config.yaml` 的文件，内容如下：

```
receivers:
    jaeger:
        protocols:
            thrift_compact:

processors:
    batch:

exporters:
    otlp:
        endpoint: tempo-us-central1.grafana.net:443
        headers:
            authorization: Basic <base64 data>

service:
    pipelines:
        traces:
            receivers: [jaeger]
            processors: [batch]
            exporters: [otlp]
```

这份配置分四部分：

1. `receivers` 段控制可以接收哪些协议和格式的 trace。这个例子只启用了 Jaeger Thrift over compact Thrift 协议的支持，但任何 [OpenTelemetry trace receiver](https://github.com/open-telemetry/opentelemetry-collector/tree/main/receiver#general-information) 都可用。
2. `processors` 段加上了 batch processor，它会在上传前把数据攒批，有助于性能和压缩。这是最佳实践。
3. `exporters` 段加上了 `otlp`（OpenTelemetry Protocol）exporter，也就是与 Grafana Cloud 配合使用的、基于 gRPC 的协议。`endpoint` 是你的 Grafana Cloud stack 的地址。`headers` 段以 Basic 格式添加 HTTP `Authorization` header。稍后我们再回来说 base64 编码的凭证。
4. `service` 段把前面三段串起来，构建最终的 trace 数据 pipeline。

Authorization header 配置为 [Basic](https://tools.ietf.org/html/rfc7617) 方案，其值是文本 `<user>:<password>` 的 base64 编码。生成这个值的方法很多，包括命令行和网页工具，下面是一个简单的示例命令：

```
$ echo -n "<user>:<password>" | base64
```

把输出的值复制粘贴到配置文件里。

> 💡 **译注**：`echo -n` 里的 `-n` 不能省，也不能换成 `echo`——多出来的换行会被一起 base64 编码进去，服务端解出来的密码尾部就带着 `\n`，认证会直接 401，但报错信息通常只说「未授权」，很难联想到是 echo 加了换行。另外这里的 `<user>` 用的是 Grafana Cloud 页面上给的 instance ID 形式用户名，`<password>` 是 API Key，不是你的登录密码——这两者在 Grafana Cloud 里是两套东西。

## 运行 Collector

为了让事情简单，这个例子会用 docker-compose 运行 collector，并从 [Jaeger HotROD demo](https://github.com/jaegertracing/jaeger/blob/master/examples/hotrod/README.md) 向它发送数据。新建一个 docker-compose.yaml，内容如下：

```
version: "2"
services:
    hotrod:
        image: jaegertracing/example-hotrod:latest
        ports:
            - "8080:8080"
        command: ["all"]
        environment:
            - JAEGER_AGENT_HOST=collector
            - JAEGER_AGENT_PORT=6831

    collector:
        image: otel/opentelemetry-collector:0.23.0
        command: "--config /etc/otel-config.yaml"
        volumes:
            - ./otel-config.yaml:/etc/otel-config.yaml
```

HotROD demo 通过环境变量指向 collector；collector 的配置文件被挂载进容器，并在命令行参数中指定。

用 `docker-compose up` 启动所有内容，然后浏览 <http://localhost:8080> 与 HotROD demo 交互。点击按钮开始产生 trace 数据。

下图是这条链路的样子：

![trace 的三跳路径：HotROD 以 Jaeger Thrift compact 发到 Collector 的 6831 端口，Collector 用 jaeger receiver 收、batch processor 攒批、otlp exporter 以 gRPC + Basic 认证发往 Grafana Cloud Tempo 的 443 端口。](/images/posts/grafana/638-how-to-send-traces-to-grafana-clouds-tempo-service-with-opentelemetry-collector/01-trace-path.svg)

## 查看一条 trace

要确认一切正常，取一个 trace ID，然后在 Grafana Cloud 里查看它。HotROD demo 会把所有 trace ID 打到 stdout，可以用下面的命令查看：

```
$ docker-compose logs --tail=1 hotrod
Attaching to compose-cloud-collector_hotrod_1
hotrod_1     | … Dispatch successful     ... "trace_id": "32f2c9dcb3456820"...
```

接着在 Grafana Cloud 里搜索这条 trace：进入 Explore，选择你的 traces 数据源。就这样。

## 收尾

这篇文章里我们看到 Grafana Cloud 如何借助行业标准提供高度灵活性，让你使用顺手的工具。如果你已经在用 Grafana Agent，或者想进一步了解它，可以看我们之前关于[开始发送 trace](https://grafana.com/blog/2020/11/17/tracing-with-the-grafana-cloud-agent-and-grafana-tempo/?pg=how-to-send-traces-to-grafana-clouds-tempo-service-with-opentelemetry-collector&plcmt=in-text)和给 [Java](https://grafana.com/blog/2021/02/03/auto-instrumenting-a-java-spring-boot-application-for-traces-and-logs-using-opentelemetry-and-grafana-tempo/?pg=how-to-send-traces-to-grafana-clouds-tempo-service-with-opentelemetry-collector&plcmt=in-text)、[.NET](https://grafana.com/blog/2021/02/11/instrumenting-a-.net-web-api-using-opentelemetry-tempo-and-grafana-cloud/?pg=how-to-send-traces-to-grafana-clouds-tempo-service-with-opentelemetry-collector&plcmt=in-text) 应用做插桩的博客。

想试用我们的托管 Tempo 服务 beta，可以[免费注册 Grafana Cloud](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)。Grafana Cloud 是开始观察 metrics、logs、traces 和 dashboard 最简便的方式，我们[有免费和付费方案](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=how-to-send-traces-to-grafana-clouds-tempo-service-with-opentelemetry-collector&plcmt=in-text)适配各种使用场景。

---

## 总结

- **标准端点意味着工具自由**：Tempo 端点是 OTLP gRPC + HTTP Basic，所以 Collector、Agent、甚至手写的 gRPC 客户端都能写入；选型不必围绕 Grafana 自家的采集器转。
- **四段配置各司其职**：`receivers` 决定「谁能送进来」，`processors` 决定「怎么处理」，`exporters` 决定「送到哪、怎么认证」，`service.pipelines` 把三者装配起来。改接入方式通常只动 `receivers` 一段。
- **`batch` 不是可选装饰**：攒批直接影响压缩率和请求数，去掉它吞吐会明显下降，官方推荐始终保留。
- **最常踩的坑在凭证**：`echo -n` 少写一个 `-n` 就会把换行编进 base64；另外用户名是实例 ID、密码是 API Key，和登录凭据不是一回事。
- 一句话：这篇真正教的是「如何用一套标准协议把任何 trace 来源接进托管后端」，换掉 Tempo 换成别的 OTLP 后端，配置几乎不用改。

# 为分布式追踪配置 Grafana Tempo 与 Linkerd

> 原文标题：Configuring Grafana Tempo and Linkerd for distributed tracing
> 原文链接：https://grafana.com/blog/configuring-grafana-tempo-and-linkerd-for-distributed-tracing/
> 发布日期：2022-01-13

---

## 核心要点

- 整套示例栈由 Grafana Tempo v1.2、Linkerd stable-2.11.1、NGINX Ingress Controller v1.0.4、Grafana v8.2.4 组成，Grafana Loki v2.4 为可选件。
- 三个组件各自用不同协议向 Tempo distributor 发送 span：Grafana 走 Jaeger Compact UDP 6831，Linkerd Proxy 走 OpenCensus TCP 55678，NGINX Ingress 走 Zipkin TCP 9411。
- Linkerd 目前只支持 B3 传播标准，因此只要希望 Linkerd Proxy 参与链路，链路中其他所有组件都必须统一用 B3。
- Linkerd 侧无需部署 collector 与 Jaeger UI：安装 `linkerd-jaeger` 扩展后，通过 webhook 把 span 直接送到 Tempo distributor 的 55678 端口。
- 想从日志跳到 trace，可在 Loki 数据源里加一条 Derived Field，用正则 `traceID=(+)` 抽取 traceID 并关联到 Tempo 数据源。

## 导读

这是一篇纯配置向的实战笔记：作者把 Grafana 放在 NGINX Ingress Controller 之后、跑在 Linkerd service mesh 里，然后一步步把链路追踪打通到 Grafana Tempo。文章的价值在于把「散落的配置片段」按依赖顺序串了起来——先确认 Tempo 要监听哪些协议端口，再处理 Linkerd 只认 B3 这一硬约束，最后分别给出 NGINX、Grafana、Loki 的配置。照着做，你能得到一条从入口请求一直到应用内部的完整 trace。

---

在分布式追踪这个领域里找准方向并不容易，而要让一套追踪方案里的各个部件协同工作，也颇为棘手。

但追踪带来的收益是无可否认的。为你的应用/服务加上[分布式追踪](https://grafana.com/blog/2021/01/25/a-beginners-guide-to-distributed-tracing-and-how-it-can-increase-an-applications-performance/?pg=configuring-grafana-tempo-and-linkerd-for-distributed-tracing&plcmt=in-text)，可以带来：

- 看清请求如何在系统中流转
- 轻松查看各个服务调用（内部/外部）的延迟
- 出问题时，工具箱里多一件武器

作为一名 DevOps 工程师，我在 Proactima AS 的多个项目里用过 [Cortex](https://grafana.com/oss/cortex/?pg=blog&plcmt=in-text)、[Grafana](https://grafana.com/oss/?pg=blog&plcmt=in-text) 和 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text)。这家公司的客户组合相当多元，横跨交通运输、能源、石油天然气、金融、医疗与公共部门。无论哪个行业、项目规模多大，我对现有技术栈的功能、性能和配置选项一直很满意。所以当我们决定把追踪加进来时，自然的选择就是 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text)——到目前为止，它给到了我想要的一切，甚至更多。

Tempo 提供了一个 trace-neutral 的后端，可以存储并查询所有常见的 trace 格式。Tempo 后端的这种灵活性，也让这个开源方案很容易嵌入几乎任何环境。你可以按需[以任意规模](https://grafana.com/blog/2020/10/27/announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system/?pg=configuring-grafana-tempo-and-linkerd-for-distributed-tracing&plcmt=in-text)部署 Tempo，而且独立的写入路径与读取路径可以按负载各自扩缩。

> 💡 **译注**：trace-neutral 指的是 Tempo 不强制统一的 trace 数据模型或 SDK，而是按 Jaeger、Zipkin、OpenCensus、OTLP 等多种格式原样接收、直接落对象存储，查询时才按 traceID 拉取并解析。这样做的好处是接入成本低、写入路径极简（只需 block 生成与压缩），代价是查询侧不能做复杂的服务端聚合——这也是 Tempo 后来引入 TraceQL 的动因。

本文会带你把所有必要的部件连起来，最终得到一个能从 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=in-text) 实例采集 trace 的系统。这个 Grafana 实例位于 [NGINX Ingress Controller](https://kubernetes.github.io/ingress-nginx/) 之后，并运行在 [Linkerd](https://linkerd.io/) service mesh 中。

## 概览

本文关注的这套技术栈如下：

- Grafana Tempo（[v1.2](https://grafana.com/blog/2021/11/10/grafana-tempo-1.2-released-new-features-make-monitoring-traces-2x-more-efficient/?pg=configuring-grafana-tempo-and-linkerd-for-distributed-tracing&plcmt=in-text)）
- Linkerd（stable-2.11.1）
- NGINX Ingress Controller（v1.0.4）
- Grafana（[v8.2.4](https://grafana.com/grafana/download/8.2.4/?pg=blog&plcmt=in-text)）
- Grafana Loki（[v2.4](https://grafana.com/blog/2021/11/10/loki-2.4-is-easier-to-run-with-a-new-simplified-deployment-model/?pg=configuring-grafana-tempo-and-linkerd-for-distributed-tracing&plcmt=in-text)）—— 可选

安装各个组件的过程我不再赘述，这里只给出让它们协同工作所需的特定配置。

下图是请求路径与 span 上报方式的高层概览：

![请求路径：外部请求经 NGINX Ingress 进入、穿过 Linkerd Proxy 抵达 Grafana，这条链路上的每个环节都是 span 的生成点（它们各自如何把 span 送出见下图）。](/images/posts/grafana/833-configuring-grafana-tempo-and-linkerd-for-distributed-tracing/01-request-path.svg)

## 把 span 发送到 Grafana Tempo

Grafana Tempo 是一个高可扩展、依赖极少的分布式追踪后端。

Grafana Tempo 本身不需要什么特定配置，你只需要确保它监听了你打算用来发送 span 的端口与协议。本示例中我使用以下协议：

- Jaeger Compact UDP（端口 6831）—— 用于来自 Grafana 的 trace
- OpenCensus TCP（端口 55678）—— 用于来自 Linkerd Proxy 的 trace
- Zipkin TCP（端口 9411）—— 用于来自 NGINX Ingress Controller 的 trace

完整的受支持端点及其对应端口列表，请参阅 [API 文档](https://grafana.com/docs/tempo/latest/api_docs/?pg=configuring-grafana-tempo-and-linkerd-for-distributed-tracing&plcmt=in-text#ingest/?pg=blog)。

Tempo 配置中 receiver 这一部分应当如下：

```
---
distributor:
    receivers:
        jaeger:
            thrift_compact:
                endpoint: 0.0.0.0:6831
        opencensus:
            endpoint: 0.0.0.0:55678
        zipkin:
            endpoint: 0.0.0.0:9411
```

本例中我会把 trace 直接发送给 distributor，不过你也可以让它经过 Gateway（例如在开启多租户时）。

下图把「谁送 span、用什么协议、落到哪个端口」三件事对齐在一起：

![三种 span 来源分别用 Zipkin、OpenCensus、Jaeger Compact Thrift 三种协议汇入同一个 Tempo distributor；receiver 只需监听对应端口，无需做格式归一化。](/images/posts/grafana/833-configuring-grafana-tempo-and-linkerd-for-distributed-tracing/02-span-protocols.svg)

## Linkerd

Linkerd 是决定这套方案很多细节的部件。原因在于，目前 Linkerd 只支持 B3 传播标准。所以要让 Linkerd Proxy 参与 trace，其他所有部件都必须使用 B3 标准。如果你不在乎 Linkerd 产生的 span，那用别的传播标准也没问题。

> 💡 **译注**：传播标准（propagation format）决定 trace 上下文在 HTTP header 里长什么样，例如 B3 用 `X-B3-TraceId`，W3C Trace Context 用 `traceparent`。它之所以是「硬约束」而不是可选项：如果入口用 B3、下游只认 W3C，下游就会把请求当成新链路的起点，trace 在这里断成两条。所以链路里必须有一个统一的上下文格式，Linkerd 当前只认 B3，就等于要求整条链路都用 B3（或做格式转换）。

要为 Linkerd 配置追踪，你需要部署 `linkerd-jaeger` 扩展。创建一个配置文件，内容如下：（这里也可以加别的选项，全部合法取值见[这里](https://github.com/linkerd/linkerd2/blob/main/jaeger/charts/linkerd-jaeger/values.yaml)。）

```
collector:
    enabled: false # We don't need the collector, we can just ship it directly to Tempo
jaeger:
    enabled: false # We don't need the Jaeger UI, we'll just use Grafana
webhook:
    collectorSvcAddr: tempo-distributor.tempo.svc.cluster.local:55678 # Replace with the FQDN:Port of your Tempo Distributor service
    collectorSvcAccount: tempo # Replace with the ServiceAccount Tempo is running with
```

用 `linkerd jaeger install -f linkerd-jaeger-values.yaml > linkerd-jaeger.yaml` 生成所需的 YAML，再用 `kubectl apply -f linkerd-jaeger.yaml` 应用它。

这会创建一个名为 `linkerd-jaeger` 的 namespace，其中包含 `jaeger-injector`。

## NGINX Ingress Controller

我假设 NGINX Ingress Controller 是用 Helm 部署的，因为这似乎是最常见的做法。要启用追踪，只需在 `values.yaml` 里加几行：

```
controller:
    config:
        enable-opentracing: "true"
        zipkin-collector-host: tempo-distributor.tempo.svc.cluster.local # Replace this with the FQDN of your Tempo Distributor service
        zipkin-service-name: nginx-internal # This will show up as a process field in the spans with the key 'service.name'. Useful if you have multiple ingress deployments
```

照常执行一次 `helm upgrade`，就可以收工了。

## Grafana

要让 Grafana 发出 span，需要在 `grafana.ini` 里更新以下配置（把 `address` 换成你的 Tempo Distributor 服务的 FQDN:Port）：

```
[tracing]
type = jaeger
[tracing.jaeger]
address = tempo-distributor.tempo.svc.cluster.local:6831
zipkin_propagation = true
```

## Grafana Loki 数据源（可选）

如果你把日志发送到 Grafana Loki，可以配置 Loki 数据源来做 traceID 检测。

**通过 UI 配置**：编辑 Loki 数据源，添加一个 [Derived Field](https://grafana.com/docs/grafana/latest/datasources/loki/?pg=configuring-grafana-tempo-and-linkerd-for-distributed-tracing&plcmt=in-text#derived-fields)：

- Name：`TraceID`
- Regex：`traceID=(+)`
- Query：`${__value.raw}`
- Internal Link：勾选
- Dropdown：选择你的 Tempo 数据源

> 💡 **译注**：Derived Field 的作用是把日志正文里的一段文本「提升」成可点击的字段。这里用正则把 `traceID=...` 抽出来，勾上 Internal Link 后 Grafana 会把它渲染成指向 Tempo 数据源的跳转链接——于是排障路径从「看到一条错误日志」直接变成「打开这条请求的完整链路」，不必手工复制 ID 去 Tempo 里搜。

## 整体验证

现在在 Grafana 里随便点几下，制造一些请求。之后你有几种方式找到这些 trace：

- *如果你在 [Grafana Tempo](https://grafana.com/docs/tempo/latest/configuration/?pg=configuring-grafana-tempo-and-linkerd-for-distributed-tracing&plcmt=in-text#search) 和 [Grafana](https://github.com/grafana/tempo/blob/main/example/docker-compose/tempo-search/grafana.ini) 里都启用了实验性的 Tempo 搜索功能：*

  1. 进入 Explore
  2. 选择 Tempo 数据源
  3. 点击 Search - Beta
  4. 你应该能在这里看到一些 trace
- *如果你把 Grafana 的日志发送到了 Loki：*

  1. 进入 Explore
  2. 选择 Tempo 数据源
  3. 选择 Loki search
  4. 搜索你的 Grafana 日志，例如：`{namespace="monitoring", job="monitoring/grafana"}`，具体按你的环境而定
  5. 你应该能在这里看到一些 trace
- *如果要从 Grafana 直接取日志（从 pod 里取或通过日志系统取）：*

  1. 找到 `traceID`
  2. 进入 Grafana Explore
  3. 选择 Tempo 数据源
  4. 选择 traceID
  5. 输入 traceID 并执行查询
  6. 你应该能看到一条 trace

## 结语

上面的示例展示了如何让追踪从 Ingress 收到的请求一路贯穿到栈的深处。举例来说，如果你也在跑 Cortex，可以[启用追踪](https://cortexmetrics.io/docs/guides/tracing/)，把请求继续往下跟。

至于你自己的应用/服务，收集与发送 trace 有好几种方案。一个不错的选择是 [OpenTelemetry 项目](https://grafana.com/blog/2021/09/23/intro-to-distributed-tracing-with-tempo-opentelemetry-and-grafana-cloud/?pg=configuring-grafana-tempo-and-linkerd-for-distributed-tracing&plcmt=in-text)：它为最常见的语言提供了 SDK，并支持不同的导出格式与传播格式。

不过在此之前，你应该先把这个方案跑起来试试！启动一个单实例的 Grafana Tempo 进程，往里发一些 trace，然后用 Grafana 探索这些追踪数据，想一想它能怎么融入你自己的技术栈。

*想进一步了解 Grafana Tempo 并观看在线演示，可以注册我们 1 月 27 日由 Grafana Labs 专家主讲的免费网络研讨会[《用 Grafana 做分布式追踪：从 Tempo OSS 到 Enterprise》](https://grafana.com/go/webinar/distributed-tracing-with-grafana/?pg=blog&plcmt=in-text)。*

*上手 Tempo 最省事的方式是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)，我们的永久免费额度现在包含 50GB trace、50GB 日志以及 10K series 的指标。[立即免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)！*

---

## 总结

- **先确定传播标准，再动手改配置**：整套方案真正的约束不是端口，而是 Linkerd 只支持 B3。确定了这一点，NGINX（`zipkin_propagation`）和 Grafana（`zipkin_propagation = true`）的配置才有依据。
- **三个来源、三种协议、一个 distributor**：Grafana 用 Jaeger Compact UDP 6831、Linkerd Proxy 用 OpenCensus TCP 55678、NGINX Ingress 用 Zipkin TCP 9411，Tempo 的接收端配置必须逐一对齐，少开一个端口那条链路就静默丢失。
- **Linkerd 侧可以极简**：`collector.enabled: false`、`jaeger.enabled: false` 关掉多余的 Jaeger collector 与 UI，只保留 `jaeger-injector` webhook 把 span 直接投给 Tempo——少一个组件就少一处故障点。
- **Grafana 自身也能被追踪**：`[tracing] type = jaeger` 让 Grafana 把自身请求作为 span 发出，排查「慢在 Grafana 还是慢在后端」时这是第一手证据。
- **日志与链路的缝合点在 Derived Field**：用 `traceID=(+)` 把日志里的 ID 变成指向 Tempo 的链接，排障路径才从「翻日志猜」变成「点开完整链路」。
- **容易踩的坑**：`service.name`（这里通过 `zipkin-service-name` 设置）决定了 span 在 Tempo 里归到哪个服务；多套 ingress 部署时不设它，所有 span 会混成一个服务。

# Istio、Tempo 与 Loki 如何加速微服务排障

> 原文标题：How Istio, Tempo, and Loki speed up debugging for microservices
> 原文链接：https://grafana.com/blog/how-istio-tempo-and-loki-speed-up-debugging-for-microservices/
> 发布日期：2021-09-01
> 原文作者：Antonio Berben

---

## 核心要点

- 微服务排障慢的根因是「日志一页页翻」：几十上百个服务，`kubectl logs` 只能逐个试，定位一次故障要花大量时间。
- 解法是让请求自带唯一标识：Istio sidecar 在 `x-b3-traceid` 里带上 Trace ID，并把 `traceID=%REQ(x-b3-traceid)%` 注入 access log，日志和 trace 就有了共同的关联键。
- 数据分成两条链路：span 走 zipkin（`:9411`）→ OTel Collector → OTLP → Tempo；access log 经 fluent-bit 采集 → Loki，两条链路都落在对象存储上。
- Grafana 的 Loki 数据源用 `derivedFields` + `matcherRegex: "traceID=(\\w+)"` 把日志行里的 Trace ID 变成可点击链接，点一下就在同一个 Explore 视图里打开 Tempo 的完整 trace。
- 实操栈版本：Istio 1.10（istioctl）、Tempo chart 0.7.4、loki-stack 2.4.1、fluent-bit 0.16.1、grafana 6.13.5，采样率设为 `100` 保证演示流量都被记录。
- 收益不是「日志更多了」而是「上下文串起来了」：一张调用图能直接说明请求经过了哪些服务，从而缩短排障与 postmortem 时间。

## 导读

这篇是一个可复现的实战教程，回答的是「手上有一套 Istio 微服务，怎么把它排障从翻日志变成看调用图」。作者用 bookinfo 演示：先给 sidecar 配好 trace 上报和带 traceID 的 access log，再用 OTel Collector 把 span 转给 Tempo、用 fluent-bit 把日志送进 Loki，最后在 Grafana 里用一条 `derivedFields` 配置把两者接起来。读完你可以照着命令把这套栈搭起来，也能理解每一步为什么必须这么配——特别是「关联键必须由 sidecar 生成、并在日志格式里显式注入」这一点。

---

*Antonio Berben 是 [solo.io](http://solo.io/) 的 Field Engineer，负责 [Gloo Mesh](https://www.solo.io/products/gloo-mesh/)（基于 Istio）与 [Gloo Edge](https://www.solo.io/products/gloo-edge)（基于 Envoy）。他是 Kubernetes 爱好者，最喜欢的引语是 David Livingstone 的「I will go anywhere, provided it be forward」。你可以在 [Twitter](https://twitter.com/antonio_berben) 上找到并关注他。*

「我该怎么调试这个？」

想象一下：周五傍晚，你正要合上笔记本，然后……出问题了。警告、告警、一片红色。全是开发者最讨厌的东西。

架构师决定用微服务来构建那个系统。几百个微服务！作为开发者，你会想：为什么？架构师为什么这么恨我？然后就是当下最重要的问题：我该怎么调试这个？

当然，我们都理解微服务架构的好处。但我们也讨厌它的缺点，其中之一就是跨几百个服务进行调试或做 postmortem 分析的过程。它既枯燥又令人沮丧。

举个例子：

*——从哪儿开始？你这样想着，然后选了个显而易见的切入点：app1。你按时间段缩小范围去读日志：*

```
kubectl logs -l app=app1 --since=3h […]
```

*——什么都没有。一切看起来正常。你想，也许问题来自另一个相关的服务。于是又来一遍：*

```
kubectl logs -l app=app2 --since=3h […]
```

*——啊哈！这里有点不对劲。这个 app2 向另一个应用 app3 发过请求。去看看。于是再一次：*

```
kubectl logs -l app=app3 --since=3h […]
```

调试要花上很久。在最终想明白之前，会有大量挫败感。

如你所见，这个过程很慢，相当低效。而就在不久之前，我们还没有日志和可追溯性（traceability）可用。

今天情况可以不一样了。借助 Grafana Loki、Grafana Tempo 和其它工具，我们几乎能瞬间完成调试。

## 可追溯性：你需要的那个能力

为了能快速调试，你需要给请求打上一个唯一 ID 标记。这个标记叫 Trace ID。请求链路上所有参与的元素，再各自加一个唯一 ID，叫 span。

走到链路末端，你就能筛出真正引发了问题的那组 trace。

![按 Trace ID 过滤出的 trace 列表](https://a-us.storyblok.com/f/1022730/d0e03c8037/istio_tempo_traces.png)

而且不止于此。你还可以把这些绘制成可视化视图，轻松理解系统中由哪些部分组成。

![把一次请求经过的组件画成调用链视图](https://a-us.storyblok.com/f/1022730/aef40324a1/istio_tempo_traces_visualization.png)

## 用 Grafana 技术栈怎么做

你要做的是一个模拟带服务网格（Istio）的微服务系统的练习。

*你可能会说：Istio 通过 Kiali 提供可观测性。*

可观测性方面，Istio 确实依赖 Kiali。但在微服务世界里，我们总该展示还有别的选择也能满足需求，至少和默认方案一样好。

[Grafana Tempo](https://grafana.com/oss/tempo/?pg=how-istio-tempo-and-loki-speed-up-debugging-for-microservices&plcmt=in-text) 和 [Grafana Loki](https://grafana.com/oss/loki/?pg=how-istio-tempo-and-loki-speed-up-debugging-for-microservices&plcmt=in-text) 就是做得不错的日志与追踪后端的例子。先不谈性能比较，值得考虑的优点有这些：

- Tempo 和 Loki 都能把数据存到 S3 bucket 上。这省掉了你维护并索引存储的负担——按你的需求，那部分可能根本不需要。
- Tempo 和 Loki 都属于 [Grafana](https://grafana.com/oss/?pg=how-istio-tempo-and-loki-speed-up-debugging-for-microservices&plcmt=in-text) 体系。因此它们能与 Grafana dashboard 无缝集成。（说实话：我们都爱用 Grafana dashboard。）

下面我们看看如何用 Istio 加 Grafana 技术栈来加速调试过程。

你的架构会是这样的：

![示例架构：Istio、bookinfo、OTel Collector、Tempo、Loki 与 Grafana](https://a-us.storyblok.com/f/1022730/3ea7f761a2/istio_tempo_grafana_architecture.jpg)

## 动手实践！

### 前置条件

- Kubernetes 集群
- [Istioctl](https://github.com/istio/istio/releases)。本练习使用 v1.10 开发
- [Helm](https://helm.sh/)

### 准备 Istio

你需要先把 Istio 跑起来。

先安装 Istio operator：

```
istioctl operator init
```

现在实例化服务网格。Istio proxy 会在 `x-b3-traceid` 中带上 traceID。注意这里要设置 access log，把该 trace ID 注入到日志消息里：

```
kubectl apply -f - << 'EOF'
apiVersion: install.istio.io/v1alpha1
kind: IstioOperator
metadata:
  name: istio-operator
  namespace: istio-system
spec:
 profile: default
 meshConfig:
   accessLogFile: /dev/stdout
   accessLogFormat: |
     [%START_TIME%] "%REQ(:METHOD)% %REQ(X-ENVOY-ORIGINAL-PATH?:PATH)% %PROTOCOL%" %RESPONSE_CODE% %RESPONSE_FLAGS% %RESPONSE_CODE_DETAILS% %CONNECTION_TERMINATION_DETAILS% "%UPSTREAM_TRANSPORT_FAILURE_REASON%" %BYTES_RECEIVED% %BYTES_SENT% %DURATION% %RESP(X-ENVOY-UPSTREAM-SERVICE-TIME)% "%REQ(X-FORWARDED-FOR)%" "%REQ(USER-AGENT)%" "%REQ(X-REQUEST-ID)%" "%REQ(:AUTHORITY)%" "%UPSTREAM_HOST%" %UPSTREAM_CLUSTER% %UPSTREAM_LOCAL_ADDRESS% %DOWNSTREAM_LOCAL_ADDRESS% %DOWNSTREAM_REMOTE_ADDRESS% %REQUESTED_SERVER_NAME% %ROUTE_NAME% traceID=%REQ(x-b3-traceid)%
   enableTracing: true
   defaultConfig:
     tracing:
       sampling: 100
       max_path_tag_length: 99999
       zipkin:
         address: otel-collector.tracing.svc:9411
EOF
```

### 安装演示应用

创建命名空间，并给它打标签以自动注入 Istio proxy：

```
kubectl create ns bookinfo

kubectl label namespace bookinfo istio-injection=enabled --overwrite
```

然后是演示应用 bookinfo：

```
kubectl apply -n bookinfo -f https://raw.githubusercontent.com/istio/istio/release-1.10/samples/bookinfo/platform/kube/bookinfo.yaml
```

要通过 Istio 访问这个应用，还需要配置它——需要一个 Gateway 和一个 VirtualService：

```
kubectl apply  -f - << 'EOF'
apiVersion: networking.istio.io/v1alpha3
kind: Gateway
metadata:
 name: bookinfo-gateway
 namespace: bookinfo
spec:
 selector:
   istio: ingressgateway # use istio default controller
 servers:
 - port:
     number: 80
     name: http
     protocol: HTTP
   hosts:
   - "*" # Mind the hosts. This matches all
---
apiVersion: networking.istio.io/v1alpha3
kind: VirtualService
metadata:
 name: bookinfo
 namespace: bookinfo
spec:
 hosts:
 - "*"
 gateways:
 - tracing/bookinfo-gateway
 - bookinfo-gateway
 http:
 - match:
   - uri:
       prefix: "/"
   route:
   - destination:
       host: productpage.bookinfo.svc.cluster.local
       port:
         number: 9080
EOF
```

为了访问应用，我们先给 Istio ingress gateway（网格的入口）开一个隧道：

```
kubectl port-forward svc/istio-ingressgateway -n istio-system  8080:80
```

现在你可以在浏览器里访问应用：<http://localhost:8080/productpage>

### 安装 Grafana 技术栈

现在创建 Grafana 的各个组件。先从前文提到的追踪后端 Tempo 开始：

```
kubectl create ns tracing

helm repo add grafana https://grafana.github.io/helm-charts

helm repo update

helm install tempo grafana/tempo --version 0.7.4 -n tracing -f - << 'EOF'
tempo:
 extraArgs:
   "distributor.log-received-traces": true
 receivers:
   zipkin:
   otlp:
     protocols:
       http:
       grpc:
EOF
```

下一个组件？创建一个简单的 Loki 部署：

```
helm install loki grafana/loki-stack --version 2.4.1 -n tracing -f - << 'EOF'
fluent-bit:
 enabled: false
promtail:
 enabled: false
prometheus:
 enabled: true
 alertmanager:
   persistentVolume:
     enabled: false
 server:
   persistentVolume:
     enabled: false
EOF
```

接着部署 OpenTelemetry Collector。你用这个组件把 trace 分发到基础设施各处：

```
kubectl apply -n tracing -f https://raw.githubusercontent.com/antonioberben/examples/master/opentelemetry-collector/otel.yaml

kubectl apply -n tracing -f - << 'EOF'
apiVersion: v1
kind: ConfigMap
metadata:
 name: otel-collector-conf
 labels:
   app: opentelemetry
   component: otel-collector-conf
data:
 otel-collector-config: |
   receivers:
     zipkin:
       endpoint: 0.0.0.0:9411
   exporters:
     otlp:
       endpoint: tempo.tracing.svc.cluster.local:55680
       insecure: true
   service:
     pipelines:
       traces:
         receivers: [zipkin]
         exporters: [otlp]
EOF
```

下一个组件是 fluent-bit。你用这个组件从集群里采集日志：

（注意：配置里指定只采集匹配模式 `/var/log/containers/*istio-proxy*.log` 的容器日志）

```
helm repo add fluent https://fluent.github.io/helm-charts

helm repo update

helm install fluent-bit fluent/fluent-bit --version 0.16.1 -n tracing -f - << 'EOF'
logLevel: trace
config:
 service: |
   [SERVICE]
       Flush 1
       Daemon Off
       Log_Level trace
       Parsers_File custom_parsers.conf
       HTTP_Server On
       HTTP_Listen 0.0.0.0
       HTTP_Port {{ .Values.service.port }}
 inputs: |
   [INPUT]
       Name tail
       Path /var/log/containers/*istio-proxy*.log
       Parser cri
       Tag kube.*
       Mem_Buf_Limit 5MB
 outputs: |
   [OUTPUT]
       name loki
       match *
       host loki.tracing.svc
       port 3100
       tenant_id ""
       labels job=fluentbit
       label_keys $trace_id
       auto_kubernetes_labels on
 customParsers: |
   [PARSER]
       Name cri
       Format regex
       Regex ^(?<time>[^ ]+) (?<stream>stdout|stderr) (?<logtag>[^ ]*) (?<log>.*)$
       Time_Key    time
       Time_Format %Y-%m-%dT%H:%M:%S.%L%z
EOF
```

> 💡 **译注**：上面 `customParsers` 里的正则原本是 `^(?<time>[^ ]+) (?<stream>stdout|stderr) (?<logtag>[^ ]*) (?<log>.*)$`，其中 `?<name>` 是 fluent-bit 的命名捕获组语法。官网页面在转成 Markdown 时把 `<...>` 当成 HTML 标签吃掉了，所以抓取到的原文会显示成 `^(?+) (?stdout|stderr) (?*) (?.*)$` 这种残缺形态。复制这段配置时以完整形式为准，否则 CRI 日志解析会失败。

现在配置 Grafana 查询。这个组件会预先配置好连接 Loki 和 Tempo：

```
helm install grafana grafana/grafana -n tracing --version 6.13.5  -f - << 'EOF'
datasources:
 datasources.yaml:
   apiVersion: 1
   datasources:
     - name: Tempo
       type: tempo
       access: browser
       orgId: 1
       uid: tempo
       url: http://tempo.tracing.svc:3100
       isDefault: true
       editable: true
     - name: Loki
       type: loki
       access: browser
       orgId: 1
       uid: loki
       url: http://loki.tracing.svc:3100
       isDefault: false
       editable: true
       jsonData:
         derivedFields:
           - datasourceName: Tempo
             matcherRegex: "traceID=(\\w+)"
             name: TraceID
             url: "$${__value.raw}"
             datasourceUid: tempo

env:
 JAEGER_AGENT_PORT: 6831

adminUser: admin
adminPassword: password

service:
 type: LoadBalancer

EOF
```

上面的配置里，把两条链路接起来的是 Loki 数据源里的 `derivedFields`：`matcherRegex` 从日志行里抽出 Trace ID，`url: "$${__value.raw}"` 把抽到的值塞进链接，`datasourceUid: tempo` 指定点击后由哪个数据源承接。

![同一请求的两条链路：sidecar 产生的 span 经 OTel Collector 进 Tempo，access log 经 fluent-bit 进 Loki，Grafana 用日志里的 traceID 在两者间跳转。](/images/posts/grafana/736-how-istio-tempo-and-loki-speed-up-debugging-for-microservices/01-trace-and-log-paths.svg)

### 试一试

安装完成后，为 Grafana 开一个端口转发隧道：

```
kubectl port-forward svc/grafana -n tracing 8081:80
```

用安装时配置的凭据访问：

- user: admin
- password: password

<http://localhost:8081/explore>

你会被带到 Explore 标签页。在这里你可以一侧选择 Loki，然后点 split 在另一侧选择 Tempo：

![Explore 里一侧 Loki、一侧 Tempo 的分屏视图](https://a-us.storyblok.com/f/1022730/11ed7642c3/istio_tempo_explore_tabs.png)

你会看到类似这样的界面：

![分屏后的 Explore：左边日志查询，右边 trace 查询](https://a-us.storyblok.com/f/1022730/2d1d75d649/istio_tempo_explore_split.png)

最后，用我们刚才给 bookinfo 应用建好的隧道制造一些流量：

<http://localhost:8080/productpage>

多次刷新页面（用硬刷新避开缓存），直到看见 trace 进入 Loki。记得加上 `ProductPage` 过滤器，以便看到它的 access log trace：

![Loki 中过滤出的 ProductPage access log](https://a-us.storyblok.com/f/1022730/4777b7838a/istio_tempo_productpage.png)

点开那条日志，会显示一个 Tempo 按钮：

![日志详情里出现的 Tempo 跳转按钮](https://a-us.storyblok.com/f/1022730/41dfa14657/istio_tempo_button.png)

TraceID 会立刻被传给 Tempo dashboard，展示出可追溯性和调用图：

![Tempo 中按该 Trace ID 打开的同一条 trace](https://a-us.storyblok.com/f/1022730/523cbd16c6/istio_tempo_traceid.png)

![Tempo 的完整追踪视图](https://a-us.storyblok.com/f/1022730/51ff8ace82/istio_tempo_dashboard.png)

## 最后的想法

当有一张图能展示一次请求穿过微服务时所涉及的所有元素时，找 bug、或者在做 postmortem 分析时理解系统里发生了什么，速度都会提升。

通过缩短这段时间，你提升了效率，开发者可以继续工作、产出更多业务需求。

就我个人观点，这才是关键：提升业务生产力。

可追溯性——在这个例子里是 Grafana 技术栈——帮你做到这一点。

现在，把它做成生产可用的吧。

*上手 Tempo 和 Loki 最简单的方式是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-istio-tempo-and-loki-speed-up-debugging-for-microservices&plcmt=in-text)。我们有免费的（含 50GB trace 与日志）和付费的 Grafana Cloud 方案，适合各种场景——[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。*

---

## 总结

- **关键动作只有一个**：让请求带上 Trace ID，并把它显式写进 access log（`traceID=%REQ(x-b3-traceid)%`）。日志与 trace 能对上，后面的所有「点一下跳过去」才成立。
- **两条链路各自独立**：span 走 `zipkin :9411` → OTel Collector → `OTLP :55680` → Tempo；日志走 fluent-bit → Loki `:3100`。任何一条断了都只是少了半边信息，不会互相阻塞。
- **接线靠 Grafana 的 derivedFields**：`matcherRegex` 必须和你在 access log 格式里写的那段（`traceID=`）严格一致；对不上时日志照常显示，只是不会出现可点击的 Trace ID，也不会有报错提示。
- **适用边界**：示例把 `tracing.sampling` 设为 `100` 只是为了让演示流量条条可见；生产上全采样会让 Tempo 和对象存储的写入量成倍上升，应按流量调低。
- **版本容易踩的坑**：示例锁定的 Helm chart 版本（Tempo 0.7.4、loki-stack 2.4.1、fluent-bit 0.16.1、grafana 6.13.5）都比较老，chart 的参数结构这些年有变化，照抄前先确认 `tempo.extraArgs`、`config.customParsers` 这类键在目标版本里是否还在同一层级。

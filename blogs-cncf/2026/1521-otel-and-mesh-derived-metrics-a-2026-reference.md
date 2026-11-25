# OTel 与网格派生指标：一份 2026 年的参考实践

> 原文标题：OTel and mesh-derived metrics: A 2026 reference
> 原文链接：https://www.cncf.io/blog/2026/06/29/otel-and-mesh-derived-metrics-a-2026-reference/
> 发布日期：2026-06-29
> 原文作者：Mesut Oezdil（DevOps Engineer，代表 Buoyant 撰写）

---

## 核心要点

- Linkerd 的 sidecar proxy 在每个已 mesh 的 Pod 上暴露 4191 端口的 Prometheus 指标端点，无需改动任何应用代码即可拿到东西向 L7 流量的成功率、请求速率与延迟。
- mesh 指标比应用指标多了一个关键维度：`client_id` 是调用方的 mTLS 身份，这是应用层指标给不出的「谁在和谁通信」的密码学证据。
- 只按 HTTP status code 告警会漏掉 gRPC 失败：`status_code="200"` 与 `grpc_status="14"`（UNAVAILABLE）会同时出现在同一条 `response_total` 上。
- 集成方式是一条独立的 Collector pipeline：`prometheus/mesh` receiver → OTTL `filter/mesh` → `resource/mesh` 打 `layer=mesh` → `k8sattributes` → `prometheusremotewrite`，与既有 OTel 指标管线互不干扰。
- 过滤指标族名并不能降低标签基数：本实验 30 个已 mesh 的 Pod 中，`response_latency_ms_bucket` 单个指标就产生 5,642 条 series，整个 `job="linkerd-mesh"` 抓取过滤后仍有 9,280 条。
- 抓取配置里的 `replacement: $1:4191` 在部分 Collector 版本（如 contrib 0.104.0、0.112.0）会撞上环境变量展开而导致启动失败，0.118.0 已接受——务必钉住镜像 tag。

## 导读

如果你已经跑着 OpenTelemetry，应用在做什么你大致都看得见——看不见的是服务之间的东西向流量。这篇文章用一个可复现的参考环境（K3s + Linkerd + OpenTelemetry Demo + Collector + VictoriaMetrics + Grafana）回答三个问题：网格代理吐出的指标长什么样、它们和 OTel 应用指标在哪里重叠又在哪里互补、怎么把它们接进同一条 Collector 管线落到同一个后端。作者还给了一份「为什么网格知道失败但不知道原因」的具体案例——一条 HTTP 200 但 gRPC 14 的响应，只有 trace 能补上最后一块拼图。

---

如果你已经在跑 OpenTelemetry 管线，那应用在做什么，你已经有不错的可见性了。这篇博客讲的是你还没看见的那一层：服务之间的东西向流量，在网络层被测量，且不需要对应用代码做任何改动。

Linkerd 的 proxy 就提供这些指标。工作负载一旦接入网格，proxy 立刻为每一个入站与出站请求吐出黄金指标。不需要插桩、不需要调 SDK、不需要重新构建镜像。这篇博客会展示这些指标长什么样、它们在哪里与 OTel 重叠、在哪里不重叠，以及如何把它们接进现有的 OTel Collector 管线，让两层数据落到同一个后端。如果你是从网格一侧过来的，想知道 OTel 能补什么，这里也有答案。

**环境**

参考环境是 K3s v1.34.6（单节点）、Linkerd 2.19+（在 edge-26.5.5 上测试，2026 年 6 月）、作为被 mesh 工作负载的 [OpenTelemetry Demo（Astronomy Shop）](https://github.com/open-telemetry/opentelemetry-demo)、以 DaemonSet 方式运行的 OTel Collector contrib 0.118.0，以及 [VictoriaMetrics](https://victoriametrics.com/) 与 Grafana。可用的 Collector 配置与 Grafana dashboard 在文末提供下载。

### OTel 覆盖了什么

[OpenTelemetry 规范](https://opentelemetry.io/docs/specs/otel/)定义了三种信号类型：traces、metrics、logs。**Traces** 跨服务边界跟踪一次请求，给出完整的调用图。**Metrics** 捕获随时间变化的数值测量：counter、gauge、histogram。**Logs** 是应用产生的结构化事件。

自动插桩能给你什么，取决于语言与框架：HTTP 请求数、数据库调用耗时、消息队列深度。需要你自己写的，是业务层信号：下单数、加购数、支付失败数。OpenTelemetry Demo 是个好例子：它发出 `app_cart_add_item_latency_seconds`、`app_payment_transactions_total`、`app_recommendations_counter_total`，以及少量其他服务专属指标——这些是任何基础设施层都无法推断的。

所有这些都停留在应用层。OTel 给你的代码做插桩，但除非你显式地对两端都插桩，否则它看不见服务之间在网络层流动的流量。

### 网格派生指标覆盖了什么

当 Linkerd 把一个 sidecar proxy 注入 Pod 时，该 proxy 会拦截这个工作负载的所有入站与出站流量。它在每个已 mesh 的 Pod 上暴露一个 Prometheus 指标端点，端口 4191。你不需要改一行应用代码：给 namespace 打上注解，然后滚动重启 Deployment 即可。覆盖范围是已 mesh 工作负载之间的东西向 L7 流量；南北向的入口流量是另一件事。

在给命令之前，先交代一条版本说明：截至本文写作时，Linkerd 开源项目已不再发布稳定版制品，edge 版本才是可用于生产的那条线（见 [linkerd.io/releases](https://linkerd.io/releases/)），而 [Buoyant Enterprise for Linkerd（BEL）](https://www.buoyant.io/linkerd-enterprise) 是受支持的企业发行版。本实验跑的是 edge-26.5.5。

注入之前，proxy 端口并不存在。在一个位于 `otel-demo` namespace 的未 mesh Pod 上：

```
kubectl exec -n otel-demo ad-74784f8f59-4nmwp -- wget -qO- http://localhost:4191/metrics 2>&1
```

4191 上没有任何东西在监听。给 namespace 打上 `linkerd.io/inject=enabled` 注解并滚动重启 Deployment 之后，每个 Pod 都从 `1/1` 变成 `2/2` Ready。第二个容器就是 `linkerd-proxy`。对新的 Pod 跑同样的命令，加上 `-c ad` 以进入应用容器（proxy 镜像里没有 `wget`），proxy 就会返回它完整的指标 exposition。下面是这份输出里的 1 个 counter，连带它的 help 文本（为可读性裁掉了标签）：

```
# HELP request_total Total count of HTTP requests.
request_total{direction="inbound", target_addr="10.42.0.217:8080", tls="true",

client_id="otel-demo.otel-demo.serviceaccount.identity.linkerd.cluster.local", ...} 20
```

`client_id` 标签就是调用方的 mTLS 身份。这是应用层指标无法提供的东西：在每一个请求计数器上，都带着「谁在和谁说话」的密码学证明。

这篇博客所依托的指标族，在 Linkerd 2.19+ 中全部可用：

- `response_total`：响应总数，标签包括 `direction`、`classification`（success 或 failure）、`status_code`、`grpc_status`，以及目标工作负载
- `response_latency_ms`：响应延迟直方图。按该指标自己的 help 文本，它测量的是「请求头被接收到」到「响应流完成」之间经过的时间
- `tcp_open_connections`、`tcp_read_bytes_total`、`tcp_write_bytes_total`：TCP 层面的 gauge 与 counter

前 2 个是 Linkerd 黄金指标的来源：成功率、请求速率与延迟都由它们算出。TCP 计数器则从旁补充连接层面的可见性。

先说明一个范围问题：proxy 还会暴露按路由的指标族（`outbound_http_route_*`，直方图用 `_seconds` 而不是 `_ms`）。本文的管线刻意不把它们纳入：过滤器只保留上面这 5 个指标族，而按路由的指标带来不同的单位，以及另一层基数。我把它们当作后续工作而不是重点；上面这几个指标族能端到端跑通，是值得先在其上构建的东西。

完整的 proxy 指标参考见 [linkerd.io/docs/reference/proxy-metrics/](https://linkerd.io/docs/reference/proxy-metrics/)。

## 重叠之处

请求速率、延迟与错误在两层里都出现。它们是同一个信号，只是测量方式不同。

以请求速率为例。网格侧有 `response_total{layer="mesh"}`，由 proxy 为它返回的每一个响应计数。前面你在 proxy 输出里看到的原始计数器是 `request_total`；本文的管线刻意保留 `response_total`，这样请求速率以「已完成的响应」为基准，同时还带着 `classification` 与 `grpc_status` 标签。应用侧有 `app_frontend_requests_total`，由 frontend 自己的 OTel 插桩计数。同一个信号，但指标名与标签集不同：mesh 的 series 带 `client_id`、`classification`、`grpc_status`；应用的 series 带的是开发者自己选择记录的维度。

延迟讲的是同一个故事。网格侧，`response_latency_ms_bucket{layer="mesh"}` 测量「请求头被接收到」到「响应流完成」之间经过的时间。应用侧，`app_cart_add_item_latency_seconds_bucket` 测量购物车服务自己的插桩为同一个操作记录的时间。

下图把两者放在同一张图上：

{{< figure src="/images/posts/cncf/1521-otel-and-mesh-derived-metrics-a-2026-reference/01-layers.svg"
    caption="两层指标的来源与落点：应用侧由 SDK 直接产出业务与延迟指标，网格侧由 proxy 在 4191 端口暴露、经独立 Collector 管线抓取后打上 layer=mesh，最终在 Grafana 里以两个数据源叠加到同一张图。" >}}

*Grafana 时间序列面板，标题为「p99 latency: mesh layer vs app layer」。多条彩色曲线表示 otel-demo namespace 内各 Pod 的 mesh 层 p99 延迟。底部一条单独的曲线表示 `cart.add_item` 操作的应用层 p99 延迟，单位为毫秒。*

网格与应用两侧的测量值不会完全相同。proxy 测的是网络层耗时；应用测的是它自己内部的处理耗时。两者之间的差值可以暴露出网络开销、排队或慢中间件。

什么时候该信哪一个：

- 需要 mTLS 身份与东西向成功率时，信网格指标。proxy 是权威来源，因为它观察的是真实连接，而不是应用对自己的陈述。
- 需要业务语义与自定义维度时，信 OTel 应用指标。只有你的代码知道这个请求是「铂金」客户的「结账」。
- 需要定位根因时，信分布式 trace。网格能看见失败率；trace 给你调用图，并告诉你哪个 span 失败了。

### 不重叠之处

现在来看它们互补的地方。

OTel 覆盖应用自己知道的东西：自定义业务指标、按请求的 trace、应用层事件，以及你显式接上的基础设施指标。网格指标覆盖 proxy 观察到的东西向服务间 L7 流量。

用一个失败案例最能看清这个差别。在 OpenTelemetry Demo 中，frontend 服务会定期调用 ad 服务。网格能看见这些调用（为可读性裁掉了标签）：

```
response_total{direction="outbound", status_code="200", dst_service="ad",
  classification="failure", grpc_status="14", ...} 6
```

看这组标签：`status_code="200"` 与 `grpc_status="14"`。HTTP 层报告成功；gRPC 状态是 UNAVAILABLE。在 gRPC 中，状态码走在 response trailer 里，与 HTTP 状态行是分开的，所以如果你只对 HTTP status code 告警，这个失败就是不可见的。proxy 读取了那个状态，仍然把该响应归类为 failure。网格知道调用失败了、失败了多少次，但不知道为什么。

同一个操作的 Jaeger trace 补上了剩下的故事：

*一个 `user_get_ads` 请求的 Jaeger trace 时间线。span 树显示 load-generator 调用 frontend-proxy，后者调用 frontend。最深的 span `oteldemo.AdService/GetAds`（位于 frontend 服务上）被标红，tag 显示 `error=true` 与 `grpc.error_message` 为「14 UNAVAILABLE: client 10.42.0.216:52176: server: 10.42.0.217:4143」。*

trace 显示了具体是哪个 span 失败、确切的错误信息，以及涉及的客户端与服务端地址。网格把问题标出来，trace 告诉你根因。

同样的分工也适用于业务指标。`app_payment_transactions_total` 与 `app_recommendations_counter_total` 出现在应用侧，是因为 OTel Demo 自己的插桩发出了它们。没有任何 proxy 能推断出某个请求是支付还是推荐。这种领域知识住在代码里。

### 集成模式

目标是把网格指标送进与 OTel 指标相同的后端，并打上标记以便区分。机制是 Collector 里的一条专用管线。

下面是 Collector 配置的相关部分（完整文件可随本文下载）：

```
receivers:
  prometheus/mesh:
    config:
      scrape_configs:
        - job_name: linkerd-mesh
          scrape_interval: 30s
          kubernetes_sd_configs:
            - role: pod
          relabel_configs:
            - source_labels: [__meta_kubernetes_pod_container_name]
              action: keep
              regex: linkerd-proxy
            - source_labels: [__meta_kubernetes_pod_ip]
              action: replace
              target_label: __address__
              regex: (.+)
              replacement: $1:4191

processors:
  filter/mesh:
    error_mode: ignore
    metrics:
      metric:
        - 'not(name == "response_total" or IsMatch(name, "response_latency_ms.*") or name == "tcp_open_connections" or name == "tcp_read_bytes_total" or name == "tcp_write_bytes_total")'

  resource/mesh:
    attributes:
      - key: layer
        value: mesh
        action: insert

service:
  pipelines:
    metrics/mesh:
      receivers: [prometheus/mesh]
      processors: [memory_limiter, filter/mesh, resource/mesh, resourcedetection, k8sattributes, batch]
      exporters: [prometheusremotewrite]
```

`prometheus/mesh` receiver 用 Kubernetes Pod 发现找到每一个名为 `linkerd-proxy` 的容器，并抓取 4191 端口。用 OpenTelemetry Transformation Language（OTTL）编写的 `filter/mesh` processor 只保留前面列出的那 5 个指标族。`resource/mesh` processor 在每条 series 上插入 `layer=mesh`，`k8sattributes` 则为每条 series 补充 Pod、namespace、Deployment 与节点元数据。这条管线与你现有的指标管线彼此独立，因此互不干扰。

这套配置有一个坑，实打实消耗了我的调试时间：`replacement: $1:4191` 这条 relabel 规则在某些版本上会撞上 Collector 基于 `$` 的环境变量展开，配置在启动时就被拒绝。我在一次早期运行中于 contrib 0.104.0 上遇到过，原因是 `confmap.unifyEnvVarExpansion` feature gate（当时的规避方式是 `--feature-gates=-confmap.unifyEnvVarExpansion`）。同样的失败在 0.112.0 上被[上游报告](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/36160)，甚至连转义过的 `$$1:$$2` 也会被拒绝。本实验钉住的 contrib 0.118.0 接受这份配置。请钉住你的镜像 tag。

下图展示这条管线如何拼合。网格指标经 Collector 流入 VictoriaMetrics；OTel Demo 的应用指标则留在它自带的 Prometheus 里。Grafana 把两者作为独立数据源读取，可下载的 dashboard 中那个混合面板正是这么接的：

{{< figure src="/images/posts/cncf/1521-otel-and-mesh-derived-metrics-a-2026-reference/02-wiring.svg"
    caption="两条采集路径并行：linkerd-proxy 的 4191 端点被 Collector 的 prometheus/mesh receiver 抓取，经 OTTL 过滤与 resource 打标后写入 VictoriaMetrics；OTel Demo 应用的指标仍留在自带 Prometheus；Grafana 以两个数据源把两层的延迟曲线叠到同一面板。" >}}

Grafana dashboard 的 JSON 可随本文下载。它使用一个混合数据源面板：查询 A 从 VictoriaMetrics 拉 `response_latency_ms_bucket{layer="mesh"}`；查询 B 从你的 Prometheus 数据源拉 `app_cart_add_item_latency_seconds_bucket`。当工作负载既已 mesh 又有 OTel 插桩时，两条线都会出数。导入测试时要小心：两个数据源输入框都是 prometheus 类型，很容易误指向同一个源。请把网格那个输入映射到 VictoriaMetrics，把应用那个映射到你的 Prometheus。

这个参考栈使用 VictoriaMetrics 与 OTel Demo 内置的 Grafana。该模式适用于任何兼容 Prometheus 的后端。这个栈还包含用于应用日志的 VictoriaLogs；那条管线不在本文范围内。

Collector 配置也维护在 [myOTel](https://github.com/mesutoezdil/myOTel) 参考栈中，本实验的环境就是从那里改编的。namespace 与 storage class 不同，但管线是一样的。

### 关于基数的一点短注

proxy 指标带非常多的标签。一条 `response_latency_ms_bucket` series，经过本文管线的富化后存入 VictoriaMetrics 时，带着 35 个标签：`direction`、`tls`、`client_id`、`authz_kind`、`route_name`、`srv_name`、`le` 等等。有些是 proxy 发出的，另一些由 k8sattributes 与 resource processors 加上。这些标签值的每一种组合都是独立的一条 series，每个直方图桶各一条，出现在每一个已 mesh 的 Pod 上。本实验的抓取覆盖 30 个已 mesh 的 Pod：OTel Demo 的 25 个 Pod、管线自己的 Collector 与 VictoriaMetrics，以及 Linkerd 的 3 个控制平面 Pod——因为抓取会保留集群里所有 `linkerd-proxy` 容器。仅 `response_latency_ms_bucket` 一个指标就产生了 5,642 条 series，整个 `job="linkerd-mesh"` 抓取过滤后合计 9,280 条 series。这两个数字都是过滤之后的，而这正是重点：按指标族过滤缩短了指标名清单，但对你保留下来的那个指标族内部的标签基数毫无作用。你保留一个直方图，就要为它付出代价。

不过滤的话，proxy 暴露 163 个不同的指标族。经 `filter/mesh` processor 只保留那 5 个族之后，有 11 个指标名到达 VictoriaMetrics：5 个族导出为 7 个名字（每个直方图拆成 `_bucket`、`_count`、`_sum`），另外 3 个从 `control_response_latency_ms_*` 漏了进来，最后一个是 exporter 生成的 `target_info`。这些多出来的东西从哪来，就是下一个话题。

做这层过滤有 2 个位置，我在本实验的 contrib 0.118.0 上都测过。第一个是 prometheus receiver 里的 `metric_relabel_configs` keep 规则：

```
metric_relabel_configs:
  - source_labels: [__name__]
    action: keep
    regex: "response_total|response_latency_ms.*|tcp_.*"
```

启用这条规则、不使用 OTTL 过滤器时，有 15 个指标名流入 VictoriaMetrics：9 个匹配正则的 proxy 指标名，加上 6 个 keep 规则根本看不到的名字。那 6 个是抓取自身的合成 series（`up`、`scrape_duration_seconds`、`scrape_samples_scraped`、`scrape_samples_post_metric_relabeling`、`scrape_series_added`）——metric relabeling 对它们不生效——以及 `target_info`，它由 `prometheusremotewrite` exporter 在 processors 之后生成。

第二个是集成章节里那个 OTTL 的 `filter/mesh` processor，结果落在 11 个名字：163 个族进，11 个出。选择时那个 11 与 15 的差距很重要。relabel 正则完全锚定，所以 `response_latency_ms.*` 不会放进 `control_response_latency_ms_*`；OTTL 的 `IsMatch` 不锚定，那 3 个控制平面的名字就从它这里漏过去了。反方向上，keep 规则里的 `tcp_.*` 会放进 proxy 暴露的每一个 TCP 族，包括 `tcp_open_total` 与 `tcp_close_total`，而 OTTL 的清单只显式列出那 3 个 TCP 指标。此外只有 OTTL 过滤器会丢掉合成的抓取 series。

这份参考配置采用 OTTL 过滤器：keep 清单位于管线之中，紧邻那些给数据打标与富化的 processor，合成 series 则被挡在后端之外。relabel 那条路也是好选择，它在抓取时、样本进入管线之前就完成过滤；只要写正则时留意锚定，并接受 `up` 与 `scrape_*` series 会流进来即可。

### 各自的立足之地

OTel 给你应用自己知道的东西：业务事件、自定义维度，以及跨每一个服务边界跟踪一次请求的分布式 trace。Linkerd 给你网络知道的东西：已 mesh 服务之间的每一个东西向请求，带 mTLS 身份、成功率与延迟，且不需要改你的代码。

两者互补。一条没有网格指标的 OTel 管线，缺的是服务拓扑这一层。一个没有 OTel 插桩的网格，能告诉你请求失败了，但说不出为什么。

如果你已经在跑 OTel，加上这条网格管线只需改一次 Collector 配置、打一个 namespace 注解。一旦做完，本文的 Grafana dashboard 立刻就能把两层画在同一张图上。

> 💡 **译注**：为什么这套「两层一起看」的结构值得学，而不只是「多接一个数据源」？关键在于两层测的其实是同一件事的两个不同侧面：应用指标测的是「服务认为自己做了什么」，网格指标测的是「连接上实际发生了什么」。当两者出现系统性偏差时，偏差本身就是信号——mesh 延迟远高于 app 延迟，说明时间花在了排队、网络或中间件上，而不是花在业务逻辑里；mesh 报 failure 而 app 报 200（如上面的 gRPC 14 案例），说明失败发生在协议层，应用的错误处理根本没被触发。反过来，如果只留一层，你就失去了这个交叉验证的基准。也正因如此，文中坚持用独立管线、用 `layer=mesh` 打标而不是把它们混在一起——需要合并的是后端和面板，不是语义。

**关于作者：**

Mesut 是 Adfinis GmbH 的 DevOps 工程师，也是云原生开源贡献者（[Project HAMi](https://project-hami.io/)、[kagent](https://kagent.dev/) 等），常驻德国斯图加特。你可以在 GitHub 上看到他的工作：<https://github.com/mesutoezdil>，也可以在 LinkedIn 上与他联系：<https://www.linkedin.com/in/mesut-oezdil/>

---

## 总结

- **分工清晰**：OTel 负责应用自知的信息（业务指标、自定义维度、跨边界 trace），网格负责网络层观测到的东西向 L7 流量（mTLS 身份、成功率、延迟），两者不能互相替代。
- **mesh 独特的价值是身份**：`client_id` 来自 mTLS 证书，是「谁在调用谁」的密码学证据；把它和 `classification`、`grpc_status` 放在一起，能抓到应用层看不见的失败。
- **HTTP 200 ≠ 成功**：gRPC 状态码走 trailer，与 HTTP 状态行分离，只告警 status code 会漏掉 `grpc_status="14"` 这类失败；根因仍要靠 trace 定位。
- **集成成本很低**：一条独立 pipeline + 一个 `layer=mesh` 标签 + 一个 namespace 注解即可，且与既有指标管线完全隔离，不会互相污染。
- **基数是真正的成本**：一条直方图 series 就带 35 个标签，单指标 5,642 条 series；按指标族过滤只减少名字数量，不减少标签组合——「你保留的直方图，就是你付费的直方图」。
- **两种过滤方式各有取舍**：OTTL `filter` 与 relabel 的锚定行为不同（`IsMatch` 不锚定，会放进 `control_response_latency_ms_*`），且只有 OTTL 能挡住 `up`/`scrape_*` 合成 series；relabel 则在抓取期就完成过滤。另外 `replacement: $1:4191` 在 0.104.0 / 0.112.0 上会因环境变量展开被拒，0.118.0 正常，升级 Collector 时这条配置值得单独回归一次。

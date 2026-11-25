# 在 Grafana Cloud 中探索 OpenTelemetry Collector 配置：一份「品鉴菜单」

> 原文标题：Exploring OpenTelemetry Collector configurations in Grafana Cloud: a tasting menu approach
> 原文链接：https://grafana.com/blog/exploring-opentelemetry-collector-configurations-in-grafana-cloud-a-tasting-menu-approach/
> 发布日期：2024-11-28

---


## 核心要点

- 一个 Kubernetes 集群，例如用 k3d 在本地起一个
- 一份使用 k8s_cluster 和 k8s_events receiver 的 Collector 配置
- 5. 创建将从工作负载接收数据、并发布到 topic 的 Collector
- 1. 修改配置文件，填入正确的 Basic 认证 header 值和 endpoint 2. 运行 OpenTelemetry Collector
- 3. 向 Collector 发送一些遥测

## 导读

我是[品鉴菜单（tasting menu）](https://en.wikipedia.org/wiki/Tasting_menu)的忠实粉丝。在烹饪世界里，它让我们以小份量品尝多种菜肴，帮助我们理解和欣赏不同的风味与选择。（全文分 4 个小节展开。）

---

受这个概念以及我[今年早些时候的一场演讲](https://github.com/jpkrohling/talks/tree/main/2024/2024-05-24-cncf-santa-catarina/receitas)启发，我设计了一份 Grafana Cloud 中 OpenTelemetry Collector 配置的「品鉴菜单」。本文呈现四份不同的「菜谱」，配有代码片段，完整示例与使用说明则放在 GitHub 仓库里；每一份都旨在向你介绍遥测数据采集与管理中不同的侧面。

这些菜谱属于我[放在 GitHub 上的](https://github.com/jpkrohling/otelcol-cookbook)一本 cookbook。所以，无论你是刚接触 OpenTelemetry，还是想优化现有配置，这些配置都能帮你领略 OpenTelemetry Collector 相当广泛的能力。那么，用葡萄牙语说一句：bom apetite！

## 内部遥测沙拉

我们从一道清淡但信息量十足的配置开始：把 Collector 自身的内部遥测数据发送到外部存储。这道菜会帮你理解如何从 Collector 提取和读取内部遥测数据，包括 metrics 和 traces。

在这个配置里，我们为每种 signal 类型各建一条 pipeline，并对它们使用相同的 receiver 和 exporter。不过我们得用 debug exporter，因为我们关心的不是进入 Collector 的遥测，而是*由* Collector 产生的遥测。

在 `service::telemetry` 下，我们配置如何把内部 traces 和 metrics 发送到外部 OpenTelemetry protocol（OTLP）endpoint。这里我们用的是 [Grafana Cloud](https://grafana.com/products/cloud/pg=blog&plcmt=body-txt?pg=exploring-opentelemetry-collector-configurations-in-grafana-cloud-a-tasting-menu-approach&plcmt=in-text) 实例的 OTLP endpoint，可从「Manage your stack」页面上的「OpenTelemetry Configuration」页面获取。

同样在这个页面上，我们可以看到生成 token 后显示的环境变量 `OTEL_EXPORTER_OTLP_HEADERS`。把它记在手边，因为后面我们会用到 Authorization header 的值。

### 食材

- 一个能够通过 gRPC 摄入 OTLP 数据、并能用 debug exporter 导出数据的 OpenTelemetry Collector 发行版。本文使用 [OTel Collector Contrib v0.113.0](https://github.com/open-telemetry/opentelemetry-collector-releases/releases/tag/v0.113.0)。
- 一个能产生 OTLP 数据的应用，例如 [telemetrygen](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/cmd/telemetrygen)
- 一个正确配置好 `service::telemetry` 段的配置文件

### 配置示例

```yaml
receivers:
  otlp:
    protocols:
      http:
      grpc:

exporters:
  debug:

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
  telemetry:
    traces:
      processors:
        - batch:
            schedule_delay: 1000
            exporter:
              otlp:
                endpoint: https://otlp-gateway-prod-eu-west-2.grafana.net/otlp/v1/traces
                protocol: http/protobuf
                headers:
                  Authorization: "Basic ..."
    metrics:
      level: detailed
      readers:
        - periodic:
            exporter:
              otlp:
                endpoint: https://otlp-gateway-prod-eu-west-2.grafana.net/otlp/v1/metrics
                protocol: http/protobuf
                headers:
                  Authorization: "Basic ..."
    resource:
      "service.name": "otelcol-own-telemetry"
```

### 制作步骤

1. 修改配置文件，填入正确的 `Basic` 认证 header 值和 endpoint
2. 运行 OpenTelemetry Collector：

   ```
   otelcol-contrib --config ./otelcol.yaml
   ```

3. 向 Collector 发送一些遥测。默认情况下，`telemetrygen` 报告的每条 trace 带两个 span。注意这段遥测会被当前配置丢弃，但 Collector 所做的操作会被记录下来：

   ```
   telemetrygen traces --traces 1 --otlp-insecure --otlp-attributes='cookbook="own-telemetry"'
   ```

4. 在 Grafana Cloud 上选择 traces 数据源，你就能找到一条代表 Collector 处理 `telemetrygen` 调用的 trace。
5. 现在切换到 metrics 数据源，选择指标 `otelcol_exporter_sent_spans_total`。可以看到我们的 Collector 报告说它收到了这两个 span。

### 品鉴笔记

我们现在看到，可以观测 Collector 来理解它在做什么——metrics 和 traces 都能轻松获取。那日志呢？

目前，日志只在控制台可用，需要单独采集。请避免用 file log receiver 读取实例自身的日志的诱惑。这可能会造成无限循环的事件，也违背了「软件不应该监控自己」这一原则。

下图示意这道「沙拉」的关键点：Collector 处理别人的遥测（被丢弃），同时把自己的遥测发出去（被观测）：

```
        应用（telemetrygen）
              │ OTLP
              ▼
      ┌───────────────┐
      │  Collector    │
      │               │
      │  pipeline:    │
      │  otlp → debug │──▶ 丢弃（仅打印）
      └───────┬───────┘
              │ service::telemetry 自观测
              │ traces / metrics
              ▼
      ┌───────────────┐
      │ Grafana Cloud │
      │ otelcol_* 指标│
      └───────────────┘
```

## 混合事件与指标

我们的第一道主菜是一份来自 Kubernetes 集群的事件与指标「ratatouille」。Collector 由 OpenTelemetry Operator 供给，以「deployment」模式运行在 Kubernetes 集群中，并遵循[单写者原则（Single Writer Principle）](https://opentelemetry.io/docs/specs/otel/metrics/data-model/#single-writer)。

### 食材

- 一个 Kubernetes 集群，例如用 k3d 在本地起一个
- 集群中运行 OpenTelemetry Operator
- 把 Grafana Cloud 凭据放进一个 Kubernetes secret
- 一份使用 `k8s_cluster` 和 `k8s_events` receiver 的 Collector 配置
- 一个能产生若干 Kubernetes 事件的工作负载
- [`kubectx`](https://github.com/ahmetb/kubectx) 项目里的 `kubens`

### 配置示例

```yaml
extensions:
  basicauth:
    client_auth:
      username: "${env:GRAFANA_CLOUD_USER}"
      password: "${env:GRAFANA_CLOUD_TOKEN}"
receivers:
  k8s_events: {}
  k8s_cluster:
    collection_interval: 15s
exporters:
  otlphttp:
    endpoint: https://otlp-gateway-prod-eu-west-2.grafana.net/otlp
    auth:
      authenticator: basicauth

service:
  extensions: [ basicauth ]
  pipelines:
    metrics:
      receivers: [ k8s_cluster ]
      exporters: [ otlphttp    ]
    logs:
      receivers: [ k8s_events ]
      exporters: [ otlphttp   ]
```

### 制作步骤

1. 确保你有一个运行中的 Kubernetes 集群和配置好的 OpenTelemetry Operator，并把 context 切到 `observability` namespace。如果不知从何入手，可以试试下面这套本地环境的命令：

   ```bash
   k3d cluster create

   kubectl apply -f https://github.com/cert-manager/cert-manager/releases/latest/download/cert-manager.yaml
   kubectl wait --for=condition=Available deployments/cert-manager -n cert-manager

   kubectl apply -f https://github.com/open-telemetry/opentelemetry-operator/releases/latest/download/opentelemetry-operator.yaml
   kubectl wait --for=condition=Available deployments/opentelemetry-operator-controller-manager -n opentelemetry-operator-system

   kubectl create namespace observability
   kubens observability
   ```

2. 用一个 secret 存放你的 Grafana Cloud 凭据。本例中它们已经设为环境变量，请按需替换。

   ```bash
   kubectl create secret generic grafana-cloud-credentials \
     --from-literal=GRAFANA_CLOUD_USER="$GRAFANA_CLOUD_USER" \
     --from-literal=GRAFANA_CLOUD_TOKEN="$GRAFANA_CLOUD_TOKEN"
   ```

3. 现在为我们的 Collector 创建一个 `ClusterRole`：

   ```yaml
   apiVersion: rbac.authorization.k8s.io/v1
   kind: ClusterRole
   metadata:
     name: otelcol
   rules:
     - apiGroups:
         - ""
       resources:
         - events
         - namespaces
         - namespaces/status
         - nodes
         - nodes/spec
         - pods
         - pods/status
         - replicationcontrollers
         - replicationcontrollers/status
         - resourcequotas
         - services
       verbs:
         - get
         - list
         - watch
     - apiGroups:
         - apps
       resources:
         - daemonsets
         - deployments
         - replicasets
         - statefulsets
       verbs:
         - get
         - list
         - watch
     - apiGroups:
         - extensions
       resources:
         - daemonsets
         - deployments
         - replicasets
       verbs:
         - get
         - list
         - watch
     - apiGroups:
         - batch
       resources:
         - jobs
         - cronjobs
       verbs:
         - get
         - list
         - watch
     - apiGroups:
         - autoscaling
       resources:
         - horizontalpodautoscalers
       verbs:
         - get
         - list
         - watch
   ```

4. 创建一个供 Collector 实例使用的 `ServiceAccount`，并把集群角色绑定到该账号：

   ```yaml
   apiVersion: rbac.authorization.k8s.io/v1
   kind: ClusterRoleBinding
   metadata:
     name: otelcol
   roleRef:
     apiGroup: rbac.authorization.k8s.io
     kind: ClusterRole
     name: otelcol
   subjects:
     - kind: ServiceAccount
       name: otelcol-k8s
       namespace: observability
   ```

5. 现在我们配置 Collector，从 Kubernetes 集群获取 metrics 和 events（以 logs 形式）。

   ```yaml
   apiVersion: opentelemetry.io/v1beta1
   kind: OpenTelemetryCollector
   metadata:
     name: otelcol-k8s
     namespace: observability
   spec:
     image: ghcr.io/open-telemetry/opentelemetry-collector-releases/opentelemetry-collector-contrib:0.113.0
     serviceAccount: otelcol-k8s
     envFrom:
       - secretRef:
           name: grafana-cloud-credentials
     config:
       extensions:
         basicauth:
           client_auth:
             username: "${env:GRAFANA_CLOUD_USER}"
             password: "${env:GRAFANA_CLOUD_TOKEN}"
       receivers:
         k8s_events: {}
         k8s_cluster:
           collection_interval: 15s
       exporters:
         otlphttp:
           endpoint: https://otlp-gateway-prod-eu-west-2.grafana.net/otlp
           auth:
             authenticator: basicauth
   ```

   - 如果你的 Kubernetes 集群里没有工作负载在跑，下面这个就足以产生一些事件。

     ```yaml
     apiVersion: apps/v1
     kind: Deployment
     metadata:
       name: nginx-deployment
     spec:
       selector:
         matchLabels:
           app: nginx
       template:
         metadata:
           labels:
             app: nginx
         spec:
           containers:
             - name: nginx
               image: nginx:1.27.2
               ports:
                 - containerPort: 80
     ```

6. 到这一步，你的 Grafana Cloud 实例里应该已经收到一些事件了。
7. Kubernetes 指标（例如 `k8s_container_ready`）也应该可用了。

### 品鉴笔记

我们刚刚小尝了这些组件的能耐，这已经留下足够的信息让我们继续探索这个想法：哪些指标值得我们关注？如何组合指标来讲一个故事？这就是接下来可以走的方向。

## 日志拌饭（Bibimbap of logs）

第二道主菜探索以「daemonset」模式配置的 Collector，用来采集同一节点上各 Pod 的各式日志——这些日志可能格式不同、来自不同 namespace。这个配置强调的是把 Collector 放在离遥测源很近的地方。

### 食材

- 一个 Kubernetes 集群，同上一道菜谱
- 集群中运行 OpenTelemetry Operator
- 把 Grafana Cloud 凭据放进 Kubernetes secret
- 一份使用 `filelog` receiver 的 Collector 配置
- 一个能产生若干 Kubernetes 事件的工作负载

### 配置示例

```yaml
extensions:
  basicauth:
    client_auth:
      username: "${env:GRAFANA_CLOUD_USER}"
      password: "${env:GRAFANA_CLOUD_TOKEN}"
receivers:
  filelog:
    exclude: []
    include:
      - /var/log/pods/*/*/*.log
    include_file_name: false
    include_file_path: true
    operators:
      - id: container-parser
        max_log_size: 102400
        type: container
    retry_on_failure:
      enabled: true
    start_at: end
exporters:
  otlphttp:
    endpoint: https://otlp-gateway-prod-eu-west-2.grafana.net/otlp
    auth:
      authenticator: basicauth

service:
  extensions: [ basicauth ]
  pipelines:
    logs:
      receivers: [ filelog  ]
      exporters: [ otlphttp ]
```

### 制作步骤

1. 确保你有一个 Kubernetes 集群和运行中的 OTel Operator。可以直接复用上一道菜谱里配置好的那个。
2. 接着，用下面的配置创建一个 custom resource。

   ```yaml
   apiVersion: opentelemetry.io/v1beta1
   kind: OpenTelemetryCollector
   metadata:
     name: otelcol-podslogs
     namespace: observability
   spec:
     image: ghcr.io/open-telemetry/opentelemetry-collector-releases/opentelemetry-collector-contrib:0.113.0
     mode: daemonset
     envFrom:
       - secretRef:
           name: grafana-cloud-credentials
     volumes:
       - name: varlogpods
         hostPath:
           path: /var/log/pods
     volumeMounts:
       - name: varlogpods
         mountPath: /var/log/pods
         readOnly: true
     config:
       extensions:
         basicauth:
           client_auth:
             username: "${env:GRAFANA_CLOUD_USER}"
             password: "${env:GRAFANA_CLOUD_TOKEN}"
       receivers:
         filelog:
           exclude: []
           include:
             - /var/log/pods/*/*/*.log
           include_file_name: false
           include_file_path: true
           operators:
             - id: container-parser
               max_log_size: 102400
               type: container
           retry_on_failure:
             enabled: true
           start_at: end
       exporters:
         otlphttp:
           endpoint: https://otlp-gateway-prod-eu-west-2.grafana.net/otlp
           auth:
             authenticator: basicauth
   ```

3. 过一会儿，你应该就能看到集群中容器的日志了。

### 品鉴笔记

日志是富含鲜味（umami）的遥测数据点，几乎涵盖我们能尝到的所有味道：与工作负载相关或与基础设施相关、从 debug 到 critical、结构化或非结构化。到这里，我们覆盖的内容足够让你想要更多了。现在你可以开始问：我能在配置里加哪些规则，把元数据补得更丰富？

## 双 Collector 层的 Kafka 缓冲

作为甜点，我们呈现一份精致配置：带 Kafka 缓冲的两层 Collector。它在需要高度可扩展的场景中备受青睐，因为即使遥测体量出现尖峰，也不会压垮后端、也不会影响摄入层。

第一层从运行在 Kubernetes 中的业务服务采集遥测，发布到某个 Kafka topic。第二层消费这些事件，再送往遥测存储。

### 食材

- 一个 Kubernetes 集群，同上一道菜谱
- 集群中运行 OpenTelemetry Operator
- 把 Grafana Cloud 凭据放进 Kubernetes secret
- 一个 Kafka 集群，以及每种遥测数据类型（metric、logs、traces）各一个 topic
- `telemetrygen` 工具，或任何能向我们的 collector 发送 OTLP 数据的应用
- 两个 Collector：一个配置为向 topic 发布数据，一个配置为消费事件

### 配置示例

#### 发布者

这是 `otelcol-pub` Collector 用的配置，负责发布到队列：

```yaml
receivers:
  otlp:
    protocols:
      http: {}
      grpc: {}

processors:
  transform:
    error_mode: ignore
    trace_statements:
      - context: span
        statements:
          - set(attributes["published_at"], UnixMilli(Now()))

exporters:
  kafka:
    protocol_version: 2.0.0
    brokers: kafka-for-otelcol-kafka-brokers.kafka.svc.cluster.local:9092
    topic: otlp-spans

service:
  pipelines:
    traces:
      receivers:  [ otlp ]
      processors: [ transform ]
      exporters:  [ kafka ]
```

#### 消费者

这是 `otelcol-sub` Collector 用的配置，负责从队列读取并写入我们的 Grafana Cloud 实例：

```yaml
extensions:
  basicauth:
    client_auth:
      username: "${env:GRAFANA_CLOUD_USER}"
      password: "${env:GRAFANA_CLOUD_TOKEN}"

receivers:
  kafka:
    protocol_version: 2.0.0
    brokers: kafka-for-otelcol-kafka-brokers.kafka.svc.cluster.local:9092
    topic: otlp-spans

processors:
  transform:
    error_mode: ignore
    trace_statements:
      - context: span
        statements:
          - set(attributes["consumed_at"], UnixMilli(Now()))

exporters:
  otlphttp:
    endpoint: https://otlp-gateway-prod-eu-west-2.grafana.net/otlp
    auth:
      authenticator: basicauth

service:
  extensions: [ basicauth ]
  pipelines:
    traces:
      receivers:  [ kafka ]
      processors: [ transform ]
      exporters:  [ otlphttp ]
```

### 制作步骤

1. 安装 [Strimzi](https://strimzi.io/)，一个用于 Kafka 的 Kubernetes Operator。

   ```bash
   kubectl create ns kafka
   kubens kafka

   kubectl create -f 'https://strimzi.io/install/latest?namespace=kafka'
   kubectl wait --for=condition=Available deployments/strimzi-cluster-operator --timeout=300s
   ```

2. 为我们的菜谱安装 Kafka 集群与 topics。

   ```yaml
   apiVersion: kafka.strimzi.io/v1beta2
   kind: KafkaTopic
   metadata:
     name: otlp-logs
     labels:
       strimzi.io/cluster: kafka-for-otelcol
   ```

3. topics 就绪可能需要一会儿。继续之前，先观察以下 custom resource 的状态：`kafka/kafka-for-otelcol`。一旦标记为 `Ready`，再继续下一步。
4. 回到 `observability` namespace。

   ```bash
   kubens observability
   ```

5. 创建将从工作负载接收数据、并发布到 topic 的 Collector。

   ```yaml
   apiVersion: opentelemetry.io/v1beta1
   kind: OpenTelemetryCollector
   metadata:
     name: otelcol-pub
   spec:
     image: ghcr.io/open-telemetry/opentelemetry-collector-releases/opentelemetry-collector-contrib:0.113.0
     config:
       receivers:
         otlp:
           protocols:
             http: {}
             grpc: {}
   ```

6. 现在让 `otelcol-sub` Collector 从 topic 接收数据并发送到 Grafana Cloud。

   ```yaml
   apiVersion: opentelemetry.io/v1beta1
   kind: OpenTelemetryCollector
   metadata:
     name: otelcol-sub
   spec:
     image: ghcr.io/open-telemetry/opentelemetry-collector-releases/opentelemetry-collector-contrib:0.113.0
     envFrom:
       - secretRef:
           name: grafana-cloud-credentials
     config:
       extensions:
         basicauth:
           client_auth:
             username: "${env:GRAFANA_CLOUD_USER}"
             password: "${env:GRAFANA_CLOUD_TOKEN}"

       receivers:
         kafka:
           protocol_version: 2.0.0
           brokers: kafka-for-otelcol-kafka-brokers.kafka.svc.cluster.local:9092
           topic: otlp-spans

       processors:
         transform:
           error_mode: ignore
           trace_statements:
             - context: span
               statements:
                 - set(attributes["consumed_at"], UnixMilli(Now()))

       exporters:
         otlphttp:
           endpoint: https://otlp-gateway-prod-eu-west-2.grafana.net/otlp
           auth:
             authenticator: basicauth

       service:
         extensions: [ basicauth ]
         pipelines:
           traces:
             receivers: [ kafka ]
             processors: [ transform ]
             exporters: [ otlphttp ]
   ```

7. 现在我们需要往「pub」Collector 发送一些遥测。如果集群里没有可用的工作负载，可以对着发布到 Kafka 的那个 Collector 开一个 port-forward，然后用 `telemetrygen` 往里发数据：

   ```bash
   kubectl port-forward svc/otelcol-pub-collector 4317
   telemetrygen traces --traces 2 --otlp-insecure --otlp-attributes='recipe="kafka-on-kubernetes"'
   ```

8. 现在你应当在 [Grafana Cloud Traces](https://grafana.com/products/cloud/traces/pg=blog&plcmt=body-txt?pg=exploring-opentelemetry-collector-configurations-in-grafana-cloud-a-tasting-menu-approach&plcmt=in-text) 视图中看到两条新 trace，如下所示。注意我们给 span 加了新 attribute，记录它们被放入 topic（`published_at`）与从 topic 取回（`consumed_at`）的时间戳。

### 品鉴笔记

我们这道甜点的味道是复合的，会受那些「尖峰型负载」用户欣赏：他们需要一个健壮的摄入层，而后端可能不够快以应对尖峰，但足以在更长时间里把数据好好摄入。这样我们就不必把整条 pipeline 都超配，而只对需要的部分扩缩容。

希望你喜欢这趟 OpenTelemetry Collector 的简短旅程，也希望它能启发你继续用自己的遥测数据「下厨」！

四道菜对应的数据通路如下：

```
 ① 内部遥测沙拉
    应用 ──OTLP──▶ Collector ──debug──▶ （丢弃）
                     └──service::telemetry──▶ Grafana Cloud

 ② 混合事件与指标（deployment 模式）
    K8s API ──▶ k8s_cluster / k8s_events ──▶ otlphttp ──▶ Grafana Cloud

 ③ 日志拌饭（daemonset 模式）
    节点 /var/log/pods ──▶ filelog ──▶ otlphttp ──▶ Grafana Cloud

 ④ 双 Collector 层的 Kafka 缓冲
    业务服务 ──OTLP──▶ otelcol-pub ──▶ Kafka topic ──▶ otelcol-sub ──▶ Grafana Cloud
    建议层（随负载扩缩）              ▲ 缓冲削峰 ▲       消费层（可慢慢追）
```

> 💡 **译注**：这四道菜其实是一张「Collector 拓扑选择表」：①演示**自观测**（`service::telemetry` 是 Collector 自己的遥测出口，与业务 pipeline 完全独立，这也是为什么文中警告不要用 filelog 读自己的日志造成回环）；②是**deployment 模式 + 集群级 receiver**，靠集群 API 拉取而非逐节点采集；③是**daemonset 模式 + filelog**，每个节点一个 agent 贴近数据源；④是**分层 + 消息队列**，把「接入」与「写入后端」解耦。最后这种模式的关键收益是削峰：Kafka 吸收尖峰，下游按自己的节奏消费，因此不必为了应对峰值而整体超配——文中「只对需要的部分扩缩容」说的就是这个。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等的最简单方式。我们提供慷慨的永久免费层和面向各种用例的套餐。* *[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 一个 Kubernetes 集群，例如用 k3d 在本地起一个
- 一份使用 k8s_cluster 和 k8s_events receiver 的 Collector 配置
- 5. 创建将从工作负载接收数据、并发布到 topic 的 Collector

**行文脉络**

- 内部遥测沙拉
- 混合事件与指标
- 日志拌饭（Bibimbap of logs）
- 双 Collector 层的 Kafka 缓冲

*（本段由正文结构与核心要点自动整理。）*

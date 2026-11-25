# Collector 扩缩容

> 原文: https://opentelemetry.io/docs/collector/scaling/

## 扩缩容的对象

不同的遥测信号类型有不同的扩缩需求。具体方案取决于：

- 主要信号类型（日志、指标、追踪）
- 接入格式（OTLP、Prometheus、Fluentd 等）
- 工作负载弹性——可预测的峰值 vs. 平稳负载

混合工作负载架构示例：
- Prometheus 抓取 → 协调抓取器集群（分片）
- 日志摄取 → 无状态水平按需扩容
- OTLP 指标/追踪 → 独立的第三集群，用于独立故障域和更快的迭代

---

## 何时扩容

需要关注的关键指标：

### 内存压力

- `otelcol_processor_refused_spans`（以及其他信号类型的等效指标）—— 当 `memory_limiter` 处理器阻止新数据进入 Pipeline 时发出。频繁拒绝说明需要扩容。

### 导出器队列健康状况

- `otelcol_exporter_queue_capacity` —— 配置的最大队列大小
- `otelcol_exporter_queue_size` —— 当前填充水位
- `otelcol_exporter_enqueue_failed_spans` —— 因队列已满而被拒绝的数据

通用建议：当队列大小达到容量的 60–70% 时扩容；当持续保持较低水位时缩容。保持最低副本数（例如三个）以保证韧性。

### 负载均衡器延迟

- `otelcol_loadbalancer_backend_latency` —— 暴露每个后端时序的直方图。后端延迟异常表明 Collector 之外存在问题。

### 抓取器间隔压力

- 对于 Prometheus 等接收器，当完成时间接近抓取间隔时，增加抓取器数量。

---

## 何时不应扩容

在以下情况下，扩容 Collector 无济于事：

- **后端数据库**是瓶颈——增加 Collector 只会加大对它的压力。
- Collector 与后端之间的**网络**已饱和。

诊断信号：
- 即使调整后队列大小仍接近队列容量 → 后端处理速度慢于摄取速率。增加队列容量只是暂时缓解，并非根本解决方案。
- `otelcol_exporter_send_failed_spans` 持续上升 → 永久性导出失败。"当这种情况持续发生时，扩容 Collector 只会让情况更糟。"
- 在已饱和的场景中增加 Worker "没有帮助：你只会给一个已经在承压的系统施加更多压力。"

---

## 如何扩容

三类组件：

| 类型 | 描述 |
|---|---|
| 无状态（Stateless） | 大多数组件；内存中的状态与扩缩容无关 |
| 抓取器（Scrapers） | 主动拉取遥测数据（例如 Prometheus、host_metrics） |
| 有状态（Stateful） | 持有有意义的内存状态（例如尾部采样处理器） |

---

### 无状态 Collector + 负载均衡器

直接增加副本并分发流量即可。负载均衡器的作用：
- 防止单实例过载
- 提高容错能力（故障时重定向流量）
- 支持基于需求的水平弹性扩缩

**Kubernetes 方案：**
- 服务网格（Istio、Linkerd）或云负载均衡器，用于成熟的流量管理
- **gRPC/OTLP 流量需要 L7 负载均衡器** —— L4 负载均衡器会建立持久连接到单个后端，违背扩容目的

**部署模式：**
- **DaemonSet** —— 每个物理节点部署一个 Collector，转发到中央预处理层
- **Sidecar** —— 每个 Pod 一个 Collector 容器；当 Pod 数量多于节点数时，gRPC 负载分布更好；同时限制 Collector Pod 故障的爆炸半径

**通过 OpenTelemetry Operator 注入 Sidecar** —— 在 PodSpec 上添加注解：

```yaml
apiVersion: opentelemetry.io/v1alpha1
kind: OpenTelemetryCollector
metadata:
  name: sidecar-for-my-workload
spec:
  mode: sidecar
  config: |
    receivers:
      otlp:
        protocols:
          grpc:
            endpoint: 0.0.0.0:4317
    processors:
    exporters:
      debug:
    service:
      pipelines:
        traces:
          receivers: [otlp]
          processors: []
          exporters: [debug]
---
apiVersion: v1
kind: Pod
metadata:
  name: my-microservice
  annotations:
    sidecar.opentelemetry.io/inject: 'true'
spec:
  containers:
    - name: my-microservice
      image: my-org/my-microservice:v0.0.0
      ports:
        - containerPort: 8080
          protocol: TCP
```

**手动 Sidecar**（无 Operator）：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: my-microservice
spec:
  containers:
    - name: my-microservice
      image: my-org/my-microservice:v0.0.0
      ports:
        - containerPort: 8080
          protocol: TCP
    - name: sidecar
      image: ghcr.io/open-telemetry/opentelemetry-collector-releases/opentelemetry-collector:0.69.0
      ports:
        - containerPort: 8888
          name: metrics
          protocol: TCP
        - containerPort: 4317
          name: otlp-grpc
          protocol: TCP
      args:
        - --config=/conf/collector.yaml
      volumeMounts:
        - mountPath: /conf
          name: sidecar-conf
  volumes:
    - name: sidecar-conf
      configMap:
        name: sidecar-for-my-workload
        items:
          - key: collector.yaml
            path: collector.yaml
```

---

### 扩容抓取器

简单地为 Prometheus Receiver 增加配置相同的副本会导致每个实例抓取相同的端点——产生重复数据和乱序样本。

**两种解决方案：**

1. **每个 Collector 独立配置** —— 每个实例只发现分配给它的子集（例如按命名空间或标签选择器）。

2. **Target Allocator** —— 通过 OpenTelemetry Operator 部署的独立二进制文件，自动将抓取目标分配到 Collector 集群。

Target Allocator CR 示例：

```yaml
apiVersion: opentelemetry.io/v1alpha1
kind: OpenTelemetryCollector
metadata:
  name: collector-with-ta
spec:
  mode: statefulset
  targetAllocator:
    enabled: true
  config: |
    receivers:
      prometheus:
        config:
          scrape_configs:
          - job_name: 'otel-collector'
            scrape_interval: 10s
            static_configs:
            - targets: [ '0.0.0.0:8888' ]
    exporters:
      debug:
    service:
      pipelines:
        metrics:
          receivers: [prometheus]
          processors: []
          exporters: [debug]
```

协调完成后，Operator 会重写 Prometheus 配置，为每个 Collector Pod 添加一个 `http_sd_configs` 条目，指向来自 Allocator 的各自目标列表：

```yaml
receivers:
  prometheus:
    config:
      global:
        scrape_interval: 1m
        scrape_timeout: 10s
        evaluation_interval: 1m
      scrape_configs:
      - job_name: otel-collector
        honor_timestamps: true
        scrape_interval: 10s
        scrape_timeout: 10s
        metrics_path: /metrics
        scheme: http
        follow_redirects: true
        http_sd_configs:
        - follow_redirects: false
          url: http://collector-with-ta-targetallocator:80/jobs/otel-collector/targets?collector_id=$POD_NAME
```

要进行扩缩容，调整 CR 上的 `replicas` 字段即可——Target Allocator 会相应地重新分配目标。

---

### 扩容有状态 Collector

**尾部采样处理器（tail-sampling processor）** 等组件会在内存中保存 Span，直到认为一条 Trace 完整后再做采样决策。增加副本会导致同一 Trace 的 Span 落到不同的 Collector 上，造成 Trace 评估不完整和 Span 丢失。

类似地，**span-to-metrics 处理器**在相关 Span 分散到多个实例时会产生不准确的服务级别聚合。

**解决方案：使用负载均衡导出器作为路由层**

部署一层前置 Collector，使用 `loadbalancing` 导出器。它对 Trace ID（或服务名称）进行一致性哈希，将所有相关 Span 路由到同一个后端 Collector 实例。

后端发现方式：
- **DNS A 记录**（例如 Kubernetes Headless Service）—— 导出器监听变化，随后端部署的扩缩自动更新
- **静态主机列表**

在高度弹性的环境中，降低 DNS 查询间隔以缩短不同前置 Collector 对集群视图存在分歧的时间窗口。

使用基于 DNS 的后端解析配置示例：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
processors:
exporters:
  loadbalancing:
    protocol:
      otlp:
    resolver:
      dns:
        hostname: otelcol.observability.svc.cluster.local
service:
  pipelines:
    traces:
      receivers:
        - otlp
      processors: []
      exporters:
        - loadbalancing
```

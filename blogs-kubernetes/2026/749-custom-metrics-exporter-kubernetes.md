# 为 Kubernetes 构建自定义指标 exporter

> 原文标题：Building a Custom Metrics Exporter for Kubernetes
> 原文链接：https://kubernetes.io/blog/2026/07/14/custom-metrics-exporter-kubernetes/
> 发布日期：2026-07-14
> 原文作者：Victor David Effiok

---

## 核心要点

- exporter 的职责只有一个：起一个 HTTP server，把应用状态以文本形式暴露在 `/metrics` 上；Prometheus 按固定间隔**抓取（scrape）**该端点并落成时间序列。
- 数据源在应用外部、或改不了应用代码时，才需要独立 exporter；能改代码就直接用客户端库在进程内暴露 `/metrics`，少一跳、少一个 Pod。
- 指标类型只有三种选法：只会增长的总量用 **Counter**，可增可减的快照用 **Gauge**，要看分位数（p50/p99）的用 **Histogram**；命名遵循 `<namespace>_<name>_<unit>` 的 `snake_case` 约定。
- 采集轮询间隔（示例 5 秒）必须**短于** Prometheus 的抓取间隔（多数集群默认 15 秒），否则每次抓取可能读到同一个旧值。
- 让 Prometheus 发现它有两种路径：Prometheus Operator 的 `ServiceMonitor`（`release` 标签必须匹配），或基于注解的 pod 发现（三个 `prometheus.io/*` 注解）；不确定时选 ServiceMonitor，更显式、更好排查。
- 这只是起点：要真正驱动 HPA，还需要 Prometheus Adapter 把指标注册进 Custom Metrics API。

## 导读

Kubernetes 天然只懂 CPU 和内存，但真实的扩缩决策几乎总是取决于别的信号：队列里堆了多少消息、上一批作业跑了多久、一个 Pod 上挂着多少 WebSocket 连接。这个落差就得靠 metrics exporter 来填。这篇文章从零写一个 Go exporter，讲清「该测什么、怎么注册、怎么采集、怎么暴露」，再把它打包成 distroless 镜像，用 Deployment 和 Service 部署进集群，最后分别用 ServiceMonitor 与注解两种方式接上 Prometheus，并给出验证抓取是否成功的方法。读完你能拿到一条从代码到 HPA 的完整链路，以及链路上每一环最容易出错的地方。

---

Kubernetes 自带对 CPU 和内存的感知，但现实中大多数扩缩容决策所依赖的信号，完全落在这个狭窄窗口之外：队列里还有多少消息在等待、上一个批处理作业花了多久、一个 Pod 上挂着多少个活跃的 WebSocket 连接。当内置指标不够用时，*metrics exporter* 就是填补这道缝隙的东西。

本文带你从零写一个这样的 exporter，把它打包成容器，并接进集群，让 Prometheus——并最终让 [HorizontalPodAutoscaler](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale-walkthrough/)——能够消费它。

## exporter 到底在做什么

exporter 就是一个小型 HTTP server，只承担一项职责：把应用状态以文本形式暴露在 `/metrics` 端点上。Prometheus 按固定间隔*抓取*该端点，把时间序列数据存下来，并让它可以被查询、告警规则和自动扩缩规则使用。

在某些情况下你可以直接对自己的应用做插桩——把 Prometheus 客户端库嵌进去，从同一个进程内部暴露 `/metrics`——而不是跑一个独立 exporter。当数据源在应用之外，或者你无法控制应用代码时，独立 exporter 才更合理。

> 💡 **译注**：为什么「数据源在外部」是独立 exporter 的判定标准？因为 exporter 本质上是一个**协议翻译器**：把某种你自己协议的内部状态，翻译成 Prometheus 的文本格式。如果指标本来就产生在你的进程里，多一个 exporter 只会多个部署单元、多个故障点和一次网络跳转；但如果指标住在 MySQL、RabbitMQ、云厂商 API 里，你无法在那里塞一个 Prometheus 客户端库，就只能在外面架一层翻译。这也是 `node_exporter`、`mysqld_exporter` 这类项目存在的原因。

Prometheus 期望的格式是纯文本——一行一个指标，包含名字、可选的标签和一个数值。客户端库替你处理序列化，所以实践中你只需要决定测什么，并在该值变化时调用正确的函数。

## 选择测什么

在写任何代码之前，先想清楚你要处理的是什么类型的信号会有帮助。Prometheus 的数据模型有三种主要类型：

- *Counter* 只会增长。它适合表达总量：已服务的请求数、已处理的作业数、遇到的错误数。绝不要用 counter 表示一个可能下降的值。
- *Gauge* 表示某个值的当前快照，可以自由升降。队列深度、活跃连接数、缓存大小都是 gauge。
- *Histogram* 记录观测值的分布，例如请求延迟。它让你能算分位数（p99、p50），而不只是平均值。

一旦知道哪种类型适合你的信号，就按 `snake_case` 的 `<namespace>_<name>_<unit>` 约定取名。一个作业处理器可能会暴露 `worker_jobs_processed_total`（counter）、`worker_queue_depth`（gauge）和 `worker_job_duration_seconds`（histogram）。清晰的名字能为所有人省下日后的调试时间。

## 搭建项目

在 Kubernetes 生态里，Go 的 Prometheus 客户端是做 exporter 最常见的选择，很大程度上是因为多数官方 Kubernetes 组件用的就是同一个库。先创建一个 module 并把依赖拉进来：

```
mkdir my-exporter && cd my-exporter
go mod init example.com/my-exporter
go get github.com/prometheus/client_golang/prometheus
go get github.com/prometheus/client_golang/prometheus/promhttp
```

## 注册指标

创建 `main.go`。第一件事是声明指标，并把它们注册到 Prometheus 的默认 registry 上。注册会告诉客户端库这些指标存在，因此即使在第一次观测发生之前，它们也会出现在输出里：

```
package main

import (
    "log"
    "net/http"

    "github.com/prometheus/client_golang/prometheus"
    "github.com/prometheus/client_golang/prometheus/promhttp"
)

var (
    jobsProcessed = prometheus.NewCounterVec(
        prometheus.CounterOpts{
            Name: "worker_jobs_processed_total",
            Help: "Total number of jobs processed, partitioned by status.",
        },
        []string{"status"},
    )

    queueDepth = prometheus.NewGauge(prometheus.GaugeOpts{
        Name: "worker_queue_depth",
        Help: "Current number of jobs waiting in the queue.",
    })

    jobDuration = prometheus.NewHistogram(prometheus.HistogramOpts{
        Name:    "worker_job_duration_seconds",
        Help:    "Time spent processing a single job.",
        Buckets: prometheus.DefBuckets,
    })
)

func init() {
    prometheus.MustRegister(jobsProcessed, queueDepth, jobDuration)
}
```

`prometheus.MustRegister` 在重复注册时会 panic，这让配置错误在启动时就暴露出来，而不是在运行时悄无声息。如果你是把这段 exporter 嵌进一个会被其他包也插桩的库里，那就改用 `prometheus.Register` 并自己处理 error。

## 采集真实取值

指标注册好之后，下一步是让它们保持最新。你既可以在数据变化时持续更新，也可以跑一个自己的内部刷新循环。下面这个模式展示的是一个轮询循环——一个 goroutine 定期从应用自己持有的数据源读取，并更新已注册的指标。要把这些模拟值替换成对数据库、内部 API 或消息中间件的真实调用：

```
import (
    "math/rand"
    "time"
)

func collectMetrics() {
    for {
        // Replace these with real reads from your application.
        depth := float64(rand.Intn(50))
        queueDepth.Set(depth)

        start := time.Now()
        time.Sleep(time.Duration(rand.Intn(200)) * time.Millisecond)
        jobDuration.Observe(time.Since(start).Seconds())
        jobsProcessed.WithLabelValues("success").Inc()

        time.Sleep(5 * time.Second)
    }
}
```

轮询间隔（这里是五秒）应当短于 Prometheus 的抓取间隔，这样每次抓取都能看到新值。多数集群部署里的默认抓取间隔是十五秒，这给了你充足的余量。

## 暴露端点

在 `main` 里把采集循环和 HTTP handler 接起来。在 `/metrics` 旁边加一个 `/healthz`，能给 Kubernetes 一个 liveness probe 的目标，而不必在健康检查路由上暴露指标数据：

```
func main() {
    go collectMetrics()

    http.Handle("/metrics", promhttp.Handler())
    http.HandleFunc("/healthz", func(w http.ResponseWriter, r *http.Request) {
        w.WriteHeader(http.StatusOK)
    })

    log.Println("Listening on :8080")
    if err := http.ListenAndServe(":8080", nil); err != nil {
        log.Fatalf("server error: %v", err)
    }
}
```

在构建镜像之前，先在本地验证输出：

```
go run .
curl http://localhost:8080/metrics | grep worker_
```

你应该会看到三段 `# HELP` 与 `# TYPE`，后面跟着当前的指标值。如果这些行出现了，说明 exporter 工作正常，可以容器化了。

## 构建容器镜像

多阶段构建能让最终镜像更小，并避免把 Go 工具链带进生产环境。第一阶段编译出静态链接的二进制；第二阶段只把那个二进制复制进一个极简的基础镜像。下面的例子用 Docker，但同样的模式适用于任何兼容 OCI 的构建工具，例如 Buildah 或 Podman：

```
FROM golang:1.21-alpine AS builder
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -o /exporter .

FROM gcr.io/distroless/static:nonroot
COPY --from=builder /exporter /exporter
EXPOSE 8080
ENTRYPOINT ["/exporter"]
```

`distroless/static:nonroot` 不含 shell、不含包管理器，并且默认以非 root 用户运行，因此无需额外配置就能满足多数集群安全策略。

构建并推送镜像，把 `<registry>` 换成你自己的 registry 地址：

```
docker build -t <registry>/my-exporter:v1.0.0 .
docker push <registry>/my-exporter:v1.0.0
```

（注：用 CI/CD 流水线来自动化这一步，通常比手工运行这些命令更好的做法。）

## 部署到集群

两个 manifest 就足以让 exporter 跑起来：一个管理 Pod 生命周期的 Deployment，和一个给 Prometheus 提供稳定抓取地址的 Service。（你可能更希望 Prometheus 从每个 Pod 抓取；如果这对你的场景说得通，那样配置也可以。）

下面的例子用 `monitoring` namespace，这是把 Prometheus 及相关组件放在一起运行时的常见约定。请按你自己的集群环境调整 namespace。

Deployment 设置了对一个轻量、类 sidecar 进程而言合适的保守资源限制，并用 `/healthz` 路由作为 liveness probe：

```
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-exporter
  namespace: monitoring
  labels:
    app.kubernetes.io/name: my-exporter
spec:
  replicas: 1
  selector:
    matchLabels:
      app.kubernetes.io/name: my-exporter
  template:
    metadata:
      labels:
        app.kubernetes.io/name: my-exporter
    spec:
      containers:
      - name: exporter
        image: <registry>/my-exporter:v1.0.0
        ports:
        - name: metrics
          containerPort: 8080
        livenessProbe:
          httpGet:
            path: /healthz
            port: 8080
          initialDelaySeconds: 5
          periodSeconds: 10
        resources:
          requests:
            cpu: 50m
            memory: 32Mi
          limits:
            cpu: 100m
            memory: 64Mi
```

Service 把这个端口命名为 `metrics`，下一节的 ServiceMonitor 会按这个名字引用它：

```
apiVersion: v1
kind: Service
metadata:
  name: my-exporter
  namespace: monitoring
  labels:
    app.kubernetes.io/name: my-exporter
spec:
  selector:
    app.kubernetes.io/name: my-exporter
  ports:
  - name: metrics
    port: 8080
    targetPort: metrics
```

apply 这两个文件：

```
kubectl apply -f deployment.yaml -f service.yaml
```

## 告诉 Prometheus 去哪里看

怎么配置抓取，取决于 Prometheus 是怎么安装的。

**方案 1：Prometheus Operator（ServiceMonitor）**

如果你是用 [Prometheus Operator](https://github.com/prometheus-operator/prometheus-operator) 或 `kube-prometheus-stack` Helm chart 安装的 Prometheus，那么在创建 ServiceMonitor 之前，operator 必须已经在你的集群里运行。`release` 标签必须匹配你 Prometheus 资源上配置的标签选择器——对标准 Helm 安装来说，默认值就是 `kube-prometheus-stack`：

```
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: my-exporter
  namespace: monitoring
  labels:
    release: kube-prometheus-stack
spec:
  selector:
    matchLabels:
      app.kubernetes.io/name: my-exporter
  endpoints:
  - port: metrics
    interval: 15s
    path: /metrics
```

**方案 2：基于注解的发现**

如果你的 Prometheus 用的是基于注解的 Pod 发现，那你需要在 Prometheus 配置里有一条匹配的 `scrape_config` 规则——去和管理 Prometheus 安装的人确认它已经就位。

无论用哪种抓取方式，你都可以把下面三个注解加到 Pod 模板上。它们会被 Prometheus Operator 忽略，但会被基于注解的配置自动识别：

```
annotations:
  prometheus.io/scrape: "true"
  prometheus.io/port: "8080"     # omit if not using annotation-based discovery
  prometheus.io/path: "/metrics" # omit if not using annotation-based discovery
```

如果你不确定自己的集群用的是哪种方式，ServiceMonitor 方案更显式、也更容易调试。

## 验证抓取

port-forward 到 Prometheus 服务并打开 targets 页面，确认 exporter 已被发现：

```
kubectl port-forward svc/prometheus-operated 9090 -n monitoring
```

访问 `http://localhost:9090/targets`。`my-exporter` 这个 target 应该出现，状态为 **UP**。如果显示 **DOWN**，就检查 ServiceMonitor 的 `release` 标签是否匹配，以及 Pod 是否在运行：

```
kubectl get pods -n monitoring -l app.kubernetes.io/name=my-exporter
kubectl describe servicemonitor my-exporter -n monitoring
```

target 健康之后，在表达式浏览器里跑一个简单查询，确认数据在流动：

```
rate(worker_jobs_processed_total{status="success"}[2m])
```

这里返回非零值，就意味着整条链路在工作：你的应用在产生数据，Prometheus 在抓取它，时间序列已存储且可查询。

下面这张图概括了从 exporter 到自动扩缩的完整链路：

![exporter 只负责暴露 /metrics；Prometheus 通过 ServiceMonitor 或注解发现并抓取、落盘，再由 Prometheus Adapter 把自定义指标注册进 Custom Metrics API，HPA 才能真正按队列深度这类信号扩缩。](/images/posts/kubernetes/749-custom-metrics-exporter-kubernetes/01-metrics-pipeline.svg)

## 接下来做什么

一个能工作的 exporter 是基础，而不是终点。自然的下一步是把这些指标暴露给 [HorizontalPodAutoscaler](https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/)，让你的工作负载按真正驱动负载的信号扩缩，而不仅仅按 CPU。这需要一个 metrics adapter——部署最广的选择是 Prometheus Adapter——它把你的自定义指标注册进 Kubernetes 的 Custom Metrics API。注册之后，集群里任何 HorizontalPodAutoscaler 都可以在自己的 `metrics` 块里直接引用 `worker_queue_depth` 或 `worker_jobs_processed_total`。

> 💡 **译注**：为什么中间还要多一个 adapter？因为 HPA 不直接跟 Prometheus 说话——它只认 `custom.metrics.k8s.io` 和 `external.metrics.k8s.io` 这两个聚合 API，通过 API server 的 aggregation layer 调用。Prometheus Adapter 就是把「PromQL 查询」翻译成「Kubernetes 指标 API 响应」的那一层。这也解释了为什么 HPA 里的 `metrics` 条目要写成一个近似查询的结构（指标名 + 目标值 + 可选的选择器），扩展性上的代价换来的是 HPA 不必内置任何具体监控系统的知识。

关于这套配置的实操讲解，见 [基于多个指标与自定义指标的自动扩缩](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale-walkthrough/#autoscaling-on-multiple-metrics-and-custom-metrics)。至于覆盖数据库、消息中间件和云服务的现成 exporter 目录，[Prometheus exporters and integrations](https://prometheus.io/docs/instrumenting/exporters/) 页面是一个不错的起点。

---

## 总结

- **先决定要不要写 exporter，再决定怎么写**：能改应用代码就进程内插桩，省掉一个部署单元和一次网络跳；只有数据源在你控制之外时，独立 exporter 才是正确答案。
- **指标类型选错，后面全错**：用 Counter 表示会下降的值、用 Gauge 表示累计量，都会让 `rate()` 和 `increase()` 给出无意义的结果。分位数需求必须用 Histogram（或 Summary），平均值藏不住长尾。
- **轮询间隔 < 抓取间隔**是硬约束：示例里 5 秒轮询配 15 秒抓取是安全的，反过来就会让抓取反复读到同一个旧值，图上出现「阶梯」甚至看起来像采集断流。
- **发现机制是最常见的失败点**：ServiceMonitor 的 `release` 标签不匹配、或集群用的是注解发现而你没加注解，表现都是 targets 页面上一个 DOWN，而 exporter 本身完全正常。先用 `kubectl describe servicemonitor` 和 `-l` 查 Pod 能快速定位。
- **distroless 是低成本的安全默认值**：没有 shell、没有包管理器、非 root，省掉了写 `securityContext` 的大部分工作，代价是排障时不能再 `exec` 进去翻文件。
- 一句话：exporter 把「Kubernetes 不认识的负载信号」翻译成 Prometheus 能抓的文本，跨过 adapter 之后，HPA 才终于能按真实负载扩缩。

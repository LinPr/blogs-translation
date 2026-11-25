# 用 Ray 观测和监控大语言模型工作负载

> 原文标题：Observing and monitoring Large Language Model workloads with Ray
> 原文链接：https://www.cncf.io/blog/2025/01/16/observing-and-monitoring-large-language-model-workloads-with-ray/
> 发布日期：2025-01-16

---

## 核心要点

- Ray 的指标端点**原生兼容 Prometheus**，因此 LLM 工作负载不需要自建采集代理，直接用 PodMonitor / ServiceMonitor 就能抓到 head 与 worker 节点的指标。
- 观测 LLM 负载需要盯**三类指标**：性能（任务延迟、吞吐、**token 处理速率**）、资源（CPU/GPU 利用率、内存、Ray object store）、运行状态（错误率、节点可用性、队列长度）。
- Ray GCS（Global Control Store）的写入延迟可以用 recording rule 预计算成 **30 天可用率**：`ray_gcs_update_resource_usage_time_bucket{le="20.0"}` 除以 `_count`，即 20 秒内完成更新的比例。
- 缺失指标必须显式告警：用 PromQL 的 `absent()` 包住 GCS 计数器，`for: 1m`，比等仪表盘变空更早发现问题。
- GPU 之外的两个隐藏杀手是 **Ray object store 用量**与**内存**——后者在托管大模型时直接决定是否会 OOM。
- Ray 的 CPU 与内存 profiling 需要在 pod 上额外放权：内存 profiling（Memray）要加 `SYS_PTRACE` capability，CPU profiling 要在 worker pod 内装 `gdb` / `lldb` / `py-spy`。

## 导读

LLM 负载的特点是请求大小与耗时波动极大，同一个服务里既有几十 token 的短问答，也有上万 token 的长文档摘要，这让「平均延迟」这类传统指标几乎失去意义。这篇文章从 Ray 为什么适合跑 LLM 讲起，给出应当监控的指标清单，再落到可执行的配置：Prometheus 的采集、recording rule、告警规则，Grafana 的默认看板导入，以及在 Ray Serve pod 里开启内存与 CPU profiling。读完你手上会有一套能直接抄的 YAML，以及一份「哪些指标缺失就说明系统已经不对劲」的清单。

---

### 引言

GPT-4、PHI2、BERT、T5 等大语言模型（LLM）的出现彻底改变了自然语言处理，这些模型支撑起了聊天机器人、推荐系统与分析平台等高端应用。但 LLM 工作负载的规模与复杂度，使得保证性能与可靠性成为一项巨大挑战。正是在这种背景下，用 Ray 这类框架部署工作负载时，监控与可观测性实践已不只是「加分项」，而是必需。

Ray 是一个分布式计算框架，提供了在集群中高效扩展 LLM 工作负载的强大平台，因此在托管、管理和观测 LLM 方面成为极佳选择。借助 Ray 内置能力暴露的关键指标，配合 Prometheus 与 Grafana，用户可以高效监控这些指标、优化资源使用，并快速诊断生产环境中的问题。

本文探讨可观测性在 Ray 托管的 LLM 工作负载中的重要性、应当监控的关键指标，以及用 Prometheus 与 Grafana 搭建可观测性的详细指南。

### 为什么 LLM 工作负载选 Ray？

Ray 是为分布式、可扩展应用设计的，因此非常适合托管和管理 LLM 工作负载。让它成为优秀选择的关键特性包括：

- **动态任务调度**：Ray 的细粒度任务调度保证资源高效利用，尤其在处理规模与复杂度差异极大的 LLM 推理任务时更是如此。
- **易于集成**：Ray 与 Hugging Face Transformers 等框架无缝集成，可以轻松部署预训练 LLM。
- **自动扩缩容**：Ray 的集群自动扩缩器根据工作负载需求动态调整资源，兼顾成本与可扩展性。
- **可观测性支持**：Ray 提供兼容 Prometheus 的指标端点，简化了分布式系统的监控配置。

这些特性使 Ray 不只是一个计算框架，更是真实生产环境中运行、监控和扩展 LLM 的基础工具。

### 观测 Ray 托管 LLM 工作负载的关键指标

要保证 Ray 托管的 LLM 工作负载平稳运行，跟踪一系列性能、资源利用与运行状态指标至关重要。下面按类别列出关键指标。

三类指标回答的是三个不同的问题，缺任何一层都会在故障排查时丢掉线索：

{{< figure src="/images/posts/cncf/1093-observing-and-monitoring-large-language-model-workloads-with-ray/02-metric-layers.svg"
    caption="LLM 负载的三层观测对象：性能看服务质量、资源看成本与稳定性、运行状态看系统是否还健康。" >}}

#### 性能指标

- **任务延迟（Task Latency）**：度量单个 Ray 任务完成所需的时长，是定位推理流水线瓶颈的关键。
- **吞吐（Throughput）**：跟踪每秒完成的任务数，反映系统处理高请求量的能力。
- **Token 处理速率**：度量每秒处理的 token 数，对 GPT-4 这类基于 Transformer 的模型尤其相关。

#### 资源利用指标

- **CPU 与 GPU 利用率**：监控整个集群的资源使用情况，确保工作负载分布合理。
- **内存使用**：跟踪内存消耗以避免 out-of-memory 错误，托管大模型时尤为关键。
- **Object Store 利用率**：观测 Ray 内存对象存储的使用情况，它负责在任务之间高效共享数据。

#### 运行状态指标

- **错误率**：监控任务失败率，以便快速发现并解决问题。
- **节点可用性**：跟踪 Ray 集群中各节点的健康状况，保证可靠性。
- **队列长度**：度量待处理任务数量，是处理环节潜在瓶颈的信号。

> 💡 **译注**：这三类指标要分开看，因为它们回答的是不同的问题。性能指标回答「服务好不好」，资源指标回答「钱花得值不值、会不会突然崩」，运行状态指标回答「系统还活着吗」。其中 token 处理速率值得单独强调：LLM 的成本和延迟都直接按 token 计价，同一 QPS 下输入 token 数可能相差两个数量级，所以只看请求数会严重低估负载。而 Ray object store 是共享内存式的进程间数据通道，它不等于「内存」——object store 打满通常表现为任务卡在等待依赖，而不是 OOM，容易被误判成调度问题。

### 为 Ray 托管工作负载搭建可观测性

Ray 中的可观测性依赖指标来理解系统性能并诊断问题。把 Ray 与 Prometheus、Grafana 集成后，你就能深入观察工作负载的行为。

整条链路很直白：Ray 的每个节点自带 Prometheus 格式的 metrics 端点，Prometheus 按 PodMonitor / ServiceMonitor 定义的规则抓取，Grafana 再从 Prometheus 查询并渲染。

{{< figure src="/images/posts/cncf/1093-observing-and-monitoring-large-language-model-workloads-with-ray/01-metrics-pipeline.svg"
    caption="Ray 指标链路：边车式零改造成本接入，中间靠 recording rule 预计算把重查询变成快查询。" >}}

#### 第 1 步：配置 Prometheus 监控

Prometheus 是一个开源监控系统，从 Ray 的端点采集指标。按下面的指引在 Kubernetes 上为 Ray 配置 Prometheus。

**用 KubeRay 安装 Prometheus：**

```
# Path: kuberay/
./install/prometheus/install.sh

# Check the installation
kubectl get all -n prometheus-system
```

#### 配置 Pod 与 Service 监控

配置 PodMonitor 与 ServiceMonitor 资源，从 Ray head 与 worker 节点采集指标：

```
apiVersion: monitoring.coreos.com/v1
kind: PodMonitor
metadata:
  name: ray-workers-monitor
  namespace: prometheus-system
  labels:
    release: prometheus
    ray.io/cluster: rayservice-sample-raycluster-bpkgv
spec:
  jobLabel: ray-workers
  namespaceSelector:
    matchNames:
      - raysvc
  selector:
    matchLabels:
      ray.io/node-type: worker
  podMetricsEndpoints:
    - port: metrics
---
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: resume-analyzer-monitor
  namespace: prometheus-system
  labels:
    release: prometheus
spec:
  jobLabel: resume-analyzer
  namespaceSelector:
    matchNames:
      - raysvc
  selector:
    matchLabels:
      ray.io/node-type: head
    endpoints:
      - port: metrics
    targetLabels:
      - ray.io/cluster
```

#### 第 2 步：配置 Recording Rules

Recording rule 允许你预计算 PromQL 表达式，让查询更快。例如计算 Ray Global Control Store（GCS）的可用率：

```
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: ray-cluster-gcs-rules
  namespace: prometheus-system
  labels:
    release: prometheus
spec:
  groups:
  - name: ray-cluster-main-staging-gcs.rules
    interval: 30s
    rules:
    - record: ray_gcs_availability_30d
      expr: |
        (
          100 * (
            sum(rate(ray_gcs_update_resource_usage_time_bucket{container="ray-head", le="20.0"}[30d]))
            /
            sum(rate(ray_gcs_update_resource_usage_time_count{container="ray-head"}[30d]))
          )
        )
```

**表达式说明：**

- `ray_gcs_update_resource_usage_time_bucket`：跟踪资源使用量更新的延迟。
- `ray_gcs_update_resource_usage_time_count`：统计更新总次数。
- 该表达式计算过去 30 天内，更新在特定延迟阈值内完成的比例。

#### 第 3 步：配置告警规则

告警规则帮助你主动发现问题。例如检测 GCS 指标缺失：

```
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: ray-cluster-gcs-rules
  namespace: prometheus-system
  labels:
    release: prometheus
spec:
  groups:
  - name: ray-cluster-main-staging-gcs.rules
    interval: 30s
    rules:
    - alert: MissingMetricRayGlobalControlStore
      expr: |
        absent(ray_gcs_update_resource_usage_time_count)
      for: 1m
      labels:
        severity: warning
      annotations:
        summary: "Missing Ray GCS metrics"
```

### 配置 Grafana 看板

Grafana 为指标提供丰富的可视化能力。下面是在 Ray 上搭建看板的方法。

#### 第 1 步：取出默认看板

从 Ray head pod 复制默认看板：

```
kubectl cp <head-pod>:/tmp/ray/session_latest/metrics/grafana/dashaboards/ ./dashboards
```

#### 第 2 步：访问 Grafana 看板

```
kubectl port-forward deployment/prometheus-grafana -n prometheus-system 3000:3000
```

默认登录凭据：

- 用户名：`admin`
- 密码：`prom-operator`

### 在 Ray Serve Pod 中开启 Profiling

Ray Serve Pod 中的进阶 Profiling。对推理工作负载做 profiling 依赖成熟的技术来监控、调试和优化性能。本节深入介绍具体的工具、配置与场景，以增强你的 profiling 能力。

#### 内存 Profiling

内存 profiling 对发现内存泄漏和优化用量至关重要。例如用 Memray 追踪内存分配，理解推理任务的行为。要在 Ray Serve pod 中开启内存 profiling，需要更新容器的 security context 以允许 tracing：

```
securityContext:
  capabilities:
    add:
    - SYS_PTRACE
```

配置完成后，就可以用 Memray 生成内存使用报告，帮助识别高内存消耗的任务或系统中的瓶颈。

**示例场景：**

- 在一次大批量推理任务中对大型 Transformer 模型做内存 profiling，用来优化 batch size、降低内存开销。

#### CPU Profiling

CPU profiling 方面，可以在 worker pod 内安装 `gdb`、`lldb` 或 `py-spy` 等工具来采集详细的 CPU 使用数据。这些工具能让你看到哪些函数消耗了最多 CPU 时间，从而做针对性优化。

配置 CPU profiling 的步骤：

1. 在 Ray worker pod 中安装 `gdb` 或 `lldb`。
2. 在推理任务执行期间，用 profiling 脚本或工具抓取 CPU 使用快照。

**示例场景：**

- 找出预处理流水线中受 CPU 限制的操作，把它们卸载到 GPU，或优化其实现。

#### 端到端 Profiling 示例

把内存 profiling 与 CPU profiling 结合起来，就能得到系统性能的整体视图。为了更好地说明，考虑一个出现延迟尖峰（latency spike）的 LLM 推理任务。如果把内存与 CPU profile 关联起来看，你会看到：

内存占用的主因是大批量的输入数据。

CPU 瓶颈源于 tokenization 函数的低效。

如果优化 batch size 并重构瓶颈函数，性能可能会有相当程度的提升。

### 结语

把 Ray 的分布式 LLM 工作负载与成熟工具提供的可观测性结合起来，团队才能从这些系统中拿到性能、可靠性与可扩展性。这是一份用务实方式在 Ray 上部署和监控 LLM 工作负载的指南。良好的可观测性帮助开发者和运维人员尽早发现问题、优化资源使用，并进一步改善用户使用 NLP 应用时的体验。

---

## 总结

- **先定指标，再谈工具。** 这篇的价值不在 YAML 本身，而在它把 LLM 的观测对象拆成性能 / 资源 / 运行状态三层。缺了 token 处理速率，你就看不到真实的成本与容量；缺了队列长度，你就只能等用户投诉才知道在排队。
- **PodMonitor 与 ServiceMonitor 的分工很实用。** worker 节点数量动态变化，适合按标签批量匹配的 PodMonitor；head 节点通常只有一个，用 ServiceMonitor 通过 Service 抓取更稳，并且可以用 `targetLabels` 把 `ray.io/cluster` 注入到指标上，避免多集群指标混在一起。
- **`absent()` 是分布式监控里最容易漏掉的一条规则。** 大部分告警都建立在「指标存在且异常」的前提上，但 Ray 的典型故障恰恰是指标消失（head 挂了、metrics 端点不可达）。没有 `absent()`，这类故障在仪表盘上表现为「一条平移的线」而不是「断掉的线」，很容易被忽略。
- **GCS 可用率算成 30 天窗口，说明它是低频决策指标而不是实时指标。** 它用来回答「过去一个月控制面稳不稳」，不适合做分钟级告警；分钟级要看的是节点可用性与队列长度。
- **profiling 需要额外放权，这是安全与可观测性的典型取舍。** `SYS_PTRACE` 是相当强的能力，等于让容器可以 attach 到其他进程。生产环境上应该只在这种情况下给特定 pod 开，而不是在 namespace 级别放开。
- 一句话：Ray 把 LLM 的分布式调度做好了，但「它跑得好不好」仍然要你自己用指标回答——而这三类指标里，最容易被忽略的往往是缺指标本身。

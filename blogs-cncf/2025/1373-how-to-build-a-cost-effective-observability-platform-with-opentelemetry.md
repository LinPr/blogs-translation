# 如何用 OpenTelemetry 搭一套高性价比的可观测性平台

> 原文标题：How to build a cost-effective observability platform with OpenTelemetry
> 原文链接：https://www.cncf.io/blog/2025/12/16/how-to-build-a-cost-effective-observability-platform-with-opentelemetry/
> 发布日期：2025-12-16
> 原文作者：Grace Park（STCLab SRE 团队 DevOps 工程师）

---

## 核心要点

- STCLab 把 20 年的本地（on-premise）架构推倒重来，改用 OpenTelemetry + LGTM（Loki、Grafana、Tempo、Mimir），**成本下降 72%**，APM 链路覆盖从生产环境 5% 采样提升到**全环境 100%**。
- 架构选择是「中心化后端 + 分布式 Collector」：每个集群只跑一个轻量 OTel Collector，用 `X-Scope-OrgID` 头注入租户 ID（如 `scp-dev`、`scp-prod`），中心后端按 tenant 隔离并限流，一个租户的指标突增不会影响其他租户。
- 用 OTel 自动插桩覆盖 Java 与 Node.js，无需改业务代码即可拿到完整 APM；后端可以「一行配置」从 Tempo 换成 Jaeger，应用侧零改动。
- 最大的坑是 **DaemonSet 下的指标爆炸**：14 个节点、每个 collector 抓全部目标，kubelet 指标被抓了 14 次，总量放大 20–40 倍；用 Target Allocator 的 `per-node` 策略后回落。
- 第二个坑是**版本错配**：Target Allocator 0.127.0 配 Collector 0.128.0 导致 scrape pool 初始化失败，必须把 Operator、Collector、Target Allocator 三个版本锁在一起。
- 2GB 内存节点上 Collector 会 OOM 并拖死整个节点——`memory_limiter` 也救不了，因为优雅关闭本身需要内存余量；建议只在 ≥4GB 的节点上部署。

## 导读

这是一篇很具体的迁移复盘：一家支撑 200 个国家、峰值 350 万并发用户的韩国公司，如何因为「成本高到只能关掉 dev/staging 的 APM、生产只采样 5%」而下决心重建可观测性栈。文章不是泛泛而谈选型，而是直接给出多租户注入的 exporter 配置、Mimir 的 per-tenant 限额、processor 的排列顺序，以及两个真实踩过的坑（指标放大 20–40 倍、版本错配导致抓取全挂）。如果你正在规划一套跨多集群的 OTel 部署，这里的配置片段和数字基本可以直接对照使用。

---

## 挑战

要支撑闪购、在线投票这类全球性活动期间的数百万并发连接，可观测性必须既抗压又能水平扩展。在 STCLab，我们运营的平台包括一个 bot 缓解平台和一个流量管理平台，覆盖 200 个国家、最多 350 万同时在线用户。

2023 年我们做了一个关键决定：把运行了 20 年的本地架构正式下线。我们彻底重构了流量管理平台，把它从零建成一个全球化的、Kubernetes 原生的 SaaS。

成本并不是唯一的问题，真正的问题是成本带来的后果：我们被迫在 dev/staging 环境完全关掉 APM，生产环境只采样 5% 的流量。性能回退往往要等到打进生产之后才被发现。这种被动救火的状态无法持续。

我们需要一套能在所有环境做监控、又不牺牲覆盖率的低成本方案。

于是我们迁移到了有完整 CNCF 生态背书的开放可观测性标准：用 OpenTelemetry 做插桩，用 LGTM 栈——Loki、Grafana、Tempo 和 Mimir。

结果相当彻底：

- 相比之前的供应商，成本降低 **72%**。
- 所有环境的 APM 链路覆盖达到 **100%**（此前生产环境仅 5% 采样）。
- 分散的多个 Kubernetes 集群获得了统一的可观测性。
- 通过标准化到 CNCF 背书的开放标准，实现了零供应商锁定。

下面我们逐步说明这次迁移是怎么执行的、遇到的技术障碍、性能调优策略，以及对我们确实有效的具体配置。

## 可观测性架构总览

## 关键架构决策

### 集中式后端、分布式 Collector

我们把所有遥测数据集中到一个管理集群，用多租户的方式做隔离，而不是在每个地方都部署一套完整的 LGTM 栈。

具体做法：

- 每个集群部署一个轻量 OTel Collector
- Collector 通过 `X-Scope-OrgID` 头注入租户 ID（例如 `scp-dev`、`scp-prod`）
- 中心后端由 Mimir、Loki、Tempo 组成，按 tenant 隔离数据
- per-tenant 限流防止「吵闹邻居」问题

这套结构保证了 dev 环境的指标突增只会节流那个租户，生产环境不受影响。

{{< figure src="/images/posts/cncf/1373-how-to-build-a-cost-effective-observability-platform-with-opentelemetry/01-centralized-backend.svg"
    caption="集中式后端、分布式 Collector：每个集群的 Collector 只负责注入租户头并前送 OTLP，隔离与限流发生在中心后端的 tenant 维度上。" >}}

> 💡 **译注**：`X-Scope-OrgID` 是 Grafana 系（Mimir、Loki、Tempo 共用）的租户标识约定，本质是一个 HTTP 头。它的价值在于把「多租户」从应用侧下沉到网关侧：业务代码不需要知道自己属于哪个租户，只要 Collector 统一注入，后端就能按租户拆分配额、单独限流。这也是为什么作者强调「分布式 Collector + 中心化后端」比「每个集群一套 LGTM」便宜得多——后者要为每套后端付出固定资源成本。

### OpenTelemetry 作为统一的接入层

OpenTelemetry（OTel）Collector 负责多租户打标、批处理、缓冲、重试与 tail sampling。我们对 Java 和 Node.js 工作负载使用了 OTel 自动插桩，无需修改应用代码就拿到了完整 APM。

后端完全解耦：从 Tempo 迁移到 Jaeger 只需改一行配置，应用侧零改动。

### 关键配置模式

下面是我们在实现这套多租户架构时实际应用的配置。

**多租户注入（每个集群的 collector）：**

```yaml
exporters:
  otlphttp/tempo:
    headers:
      X-Scope-OrgID: "scp-dev"  # Unique ID for this environment
    retry_on_failure:
      enabled: true
    sending_queue:
      enabled: true
```

**per-tenant 限额（中心 Mimir）：**

```yaml
runtimeConfig:
  overrides:
    scp-dev:
      max_global_series_per_user: 1000000
      ingestion_rate: 10000
```

**Processor 的排列顺序：**

1. `memory_limiter` 放最前（防止 OOM）
2. 信息补充（`k8sattributes`、`resource`）
3. 过滤/转换（`filter`、`transform`）
4. `batch` 放最后（投递效率最高）

{{< figure src="/images/posts/cncf/1373-how-to-build-a-cost-effective-observability-platform-with-opentelemetry/03-processor-order.svg"
    caption="processor 顺序：memory_limiter 必须最前、batch 必须最后，中间的补标签步骤要早于依赖标签的过滤规则。" >}}

## 关键挑战

### 指标爆炸

把 OTel Collector 以 DaemonSet 方式部署，导致我们的指标量爆炸，放大了 20–40 倍。原因是在 14 个节点的集群上，每个 collector 都会去抓取集群范围内的全部目标，于是 kubelet 指标被重复抓了 14 次。

我们用「每节点一个 Target Allocator」的策略修复了这个问题——抓取任务只会分配给与目标处于同一节点上的 collector：

```yaml
opentelemetryCollector:
  mode: daemonset
  targetAllocator:
    enabled: true
    allocationStrategy: per-node
```

*StatefulSet 配 `consistent-hashing`*

*DaemonSet 配 `per-node`*

{{< figure src="/images/posts/cncf/1373-how-to-build-a-cost-effective-observability-platform-with-opentelemetry/02-target-allocator.svg"
    caption="目标分配前后对比：不分配时每个 collector 各自维护全量目标池，抓取量随节点数相乘；per-node 分配后每个 collector 只抓本节点任务，抓取量回到线性增长。" >}}

**需要监控这些指标：**

- `otelcol_receiver_refused_metric_points_total`：非零即代表丢数据
- `opentelemetry_allocator_targets_per_collector`：在 per-node 模式下分布不均属于预期现象（反映各节点 Pod 数量不同）

### 版本对齐

如果启用 Target Allocator 之后 Prometheus 抓取挂了，先检查 Operator、Collector 和 Target Allocator 是否在同一版本。

当时我们的 Target Allocator 跑的是 0.127.0，而 Collector 是 0.128.0，结果 scrape pool 直接初始化失败，报出如下错误：

```
2025-06-27T05:31:27.578Z    error    error creating new scrape pool    {"resource": {"service.instance.id": "bfa11ae0-f6ad-4d5b-97e8-088b8cd0a7f4", "service.name": "otelcol-contrib", "service.version": "0.128.0"}, "otelcol.component.id": "prometheus", "otelcol.component.kind": "receiver", "otelcol.signal": "metrics", "err": "invalid metric name escaping scheme, got empty string instead of escaping scheme", "scrape_pool": "otel-collector"}
```

我们追查到根因是版本之间 Prometheus 依赖发生了破坏性变更：

- v0.127.0：不认识、或者没有正确实现新的 escaping scheme 配置。
- v0.128.0：构建在新的 Prometheus 依赖之上，对 escaping scheme 执行更严格的校验，于是 `prometheusreceiver` 收到旧风格的配置就失败了。

我们的结论是：始终把 Operator、Collector 和 Target Allocator 的版本锁在一起。为此我们显式统一了所有组件版本：

```yaml
opentelemetry-operator:
  enabled: true
  manager:
    image:
      repository: "otel/opentelemetry-operator"
      tag: "0.131.0"
    extraArgs:
      - --enable-go-instrumentation=true
    collectorImage:
      repository: "otel/opentelemetry-collector-contrib"
      tag: "0.131.0"
    targetAllocatorImage:
      repository: "otel/target-allocator"
      tag: "0.131.0"
```

> 💡 **译注**：这里的事故模式值得记住——三个组件版本只差一位小版本，报错信息却完全不提版本，只抛一句 `invalid metric name escaping scheme`。原因是 OpenTelemetry Operator 会分别拉起 collector 镜像和 target allocator 镜像，两者通过 CRD 传递抓取配置，一旦底层 Prometheus 库的配置结构变了，较新的一方会拒绝较旧一方生成的配置。排障时先对齐版本，再看日志，比一头扎进报错内容更省时间。

### 小规格节点上的 OOM

在 2GB 内存的节点上，collector 会 OOM，并且把整个节点拖死——即使配了 `memory_limiter` 也没用。原因是优雅关闭本身需要内存余量，而 2GB 节点上并不存在这份余量。

我们的认识是：只应在内存至少 4GB 的节点上部署 collector，才能保证处理与关闭阶段都有余量。我们最终用 `nodeAffinity` 阻止了向规格不足的节点部署：

## 结论

我们开始时，这个规模上运行 OTel Collector 的生产参考案例还很少。我们大量依赖开源社区，也希望这篇文章能帮到走在同一条路上的其他团队。

---

## 总结

- **省钱的杠杆不在采样率，而在架构**：作者把成本降 72% 的同时把覆盖率从 5% 提到 100%，靠的是「一份中心后端 + 多集群轻量 collector」，而不是把采样率压得更低。
- **多租户要落在网关层**：租户 ID 由 Collector 注入 `X-Scope-OrgID`，业务代码不感知；限流也放在后端按 tenant 做，这才能实现「dev 出问题不影响 prod」。
- **DaemonSet 部署 collector 必须先开 Target Allocator**：否则每个实例都维护全量目标池，抓取量随节点数相乘，这是最典型也最容易被忽略的资源放大器。
- **版本锁定是硬性运维纪律**：Operator、Collector、Target Allocator 三者版本必须一致，否则可能连 scrape pool 都起不来，而报错信息不会告诉你真正原因。
- **小节点不要跑 collector**：2GB 节点上 `memory_limiter` 无法挽救，因为优雅退出同样要内存；4GB 是实践中的下限。
- 一句话概括：OpenTelemetry 负责「接入与解耦」，LGTM 负责「存储与多租户」，而真正决定账单的是**每个 collector 到底抓了多少东西**。

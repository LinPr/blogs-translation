# Kubernetes Monitoring 后端 2.2：通过新的告警与 recording 规则提升集群可观测性

> 原文标题：Kubernetes Monitoring backend 2.2: better cluster observability through new alert and recording rules
> 原文链接：https://grafana.com/blog/kubernetes-monitoring-backend-2-2-better-cluster-observability-through-new-alert-and-recording-rules/
> 发布日期：2025-07-16

---


## 核心要点

- 所有 apiserver 规则现在同时支持 Prometheus v2 与 v3 的直方图桶格式，确保无论你用的哪个 Prometheus 版本都能平稳运行
- 对 apiserver_request:availability30d 的更新现在会避免空值，确保你的可用性计算始终准确且有意义（由 lorenzofelletti 贡献）
- 2.1.0 版本由 kubernetes-mixin 1.1.0 支持
- 在 1.1.0 中，该 recording 规则支持标准工作负载类型
- 在 kubernetes-mixin 1.2.0 中，该 recording 规则现在支持非标准工作负载类型

## 导读

我们很高兴地宣布，Grafana Cloud 中 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=kubernetes-monitoring-backend-2-2-better-cluster-observability-through-new-alert-and-recording-rules&plcmt=in-text) 解决方案后端的 [2.2.0 版本](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/release-notes/?pg=kubernetes-monitoring-backend-2-2-better-cluster-observability-through-new-alert-and-recording-rules&plcmt=in-text#220-1)现已可用。（全文分 4 个小节展开。）

---

该应用的后端由 [kubernetes-mixin](https://github.com/kubernetes-monitoring/kubernetes-mixin) 支持——一个开源的 Prometheus Monitoring Mixin——这个最新版本对告警规则和 recording 规则做了重大改进，将提升你的集群可观测性与监控体验。

要说的内容很多，我们马上开始。

## 更聪明的告警规则：更强信号、更少噪音

### 增强的告警上下文

最大的改进之一，是在此前缺失的告警描述中加入了 `cluster` 标签。这个看似微小的改动，在你管理多个集群时差别巨大——你现在能立刻知道哪个集群出了问题，而不必逐个集群翻查直到找到那一个。

### 针对关键场景的新告警

在社区贡献的帮助下，我们基于现有已抓取的指标引入了三条新告警规则，覆盖常见但此前未被告警的故障模式：

- `KubePdbNotEnoughHealthyPods` 监控 Pod Disruption Budget，确保你在维护或故障期间仍保有足够健康的 pod。严重级别保持在 warning，以压低 paging 噪音（由 [skl](https://github.com/kubernetes-monitoring/kubernetes-mixin/pull/1045) 贡献）。
- `KubeNodePressure` 检测节点内存、磁盘和/或 PID 处于压力之下、已触及驱逐阈值的情况（由 [TheRealNoob](https://github.com/kubernetes-monitoring/kubernetes-mixin/pull/1014) 贡献）。
- `KubeNodeEviction` 在 pod 正被从节点上驱逐时告警（由 [TheRealNoob](https://github.com/kubernetes-monitoring/kubernetes-mixin/pull/1014) 贡献）。

### 改进现有告警

若干现有告警被细化为更高的准确性与性能：

- `KubeletTooManyPods` 现在对 pod 计数做去重、评估更高效，减少了误报和规则评估负载（由 [skl](https://github.com/kubernetes-monitoring/kubernetes-mixin/pull/1011) 贡献）。
- `KubeStatefulSetReplicasMismatch` 得到增强，当 pod 无法被创建时也会触发，而不仅仅是副本数不匹配时（由 [aeber](https://github.com/kubernetes-monitoring/kubernetes-mixin/pull/1026) 贡献）。
- `KubeNodeNotReady` 与 `KubeNodeReadinessFlapping` 现在会过滤掉已被 cordon 的节点，消除有意排空的节点带来的噪音（由 [TheRealNoob](https://github.com/kubernetes-monitoring/kubernetes-mixin/pull/1012) 贡献）。

### 减少误报

我们移除了两条造成困扰的告警：

- `KubeAPIDown` 与 `KubeletDown`：由于它们没有考虑每个组件的多个实例，这些告警经常产生误导。为减少告警疲劳，它们已被移除。

## 更健壮的 recording 规则

### 增强的兼容性

所有 `apiserver` 规则现在同时支持 Prometheus v2 与 v3 的直方图桶格式，确保无论你用的哪个 Prometheus 版本都能平稳运行。这种前向兼容意味着你升级监控技术栈时不必担心破坏性变更。

### 更好的数据质量

对 `apiserver_request:availability30d` 的更新现在会避免空值，确保你的可用性计算始终准确且有意义（由 [lorenzofelletti](https://github.com/kubernetes-monitoring/kubernetes-mixin/pull/998) 贡献）。

## 支持所有工作负载类型

Kubernetes Monitoring 应用增强了对 `namespace_workload_pod:kube_pod_owner:relabel` recording 规则的支持，以覆盖所有工作负载类型（由 [sleepyfoodie](https://github.com/kubernetes-monitoring/kubernetes-mixin/pull/1052) 贡献）。

2.1.0 版本由 [kubernetes-mixin 1.1.0](https://github.com/kubernetes-monitoring/kubernetes-mixin/releases/tag/version-1.1.0) 支持。在 1.1.0 中，该 recording 规则支持[标准工作负载类型](https://kubernetes.io/docs/concepts/workloads/)。在 kubernetes-mixin 1.2.0 中，该 recording 规则现在支持非标准工作负载类型。后端 2.2.0 版本正在使用 kubernetes-mixin 1.2.0。借助对非标准工作负载类型的支持，我们的 workloads 页面会展示所有不同类型的工作负载，而不是把所有都归类到标准类型。

在 mixin 中还创建了一条新规则（由 [sleepyfoodie](https://github.com/kubernetes-monitoring/kubernetes-mixin/pull/1025) 贡献）：`node_namespace_pod_container:container_cpu_usage_seconds_total:sum_rate5m`。它最终将取代 `irate` 版本（`node_namespace_pod_container:container_cpu_usage_seconds_total:sum_irate`）——后者在应用中呈现了失真的数据，因为它只使用时间范围内最后两个数据点、忽略了其它所有点，[使结果更嘈杂](https://medium.com/@bhupender.rawat4/demystifying-prometheus-a-deep-dive-into-rate-and-irate-ce02745231fc)。`irate` 版本也无法正确捕捉尖峰。Prometheus 文档中[明确写道](https://prometheus.io/docs/prometheus/latest/querying/functions/#irate)，irate "只应在绘制易变、快速变化的计数器时使用"。相比之下，`rate` 会考虑给定时间范围内的全部可用数据点。

虽然 mixin 为向后兼容同时保留了现有规则与新规则，但我们已从自己的 recording 规则中弃用 `node_namespace_pod_container:container_cpu_usage_seconds_total:sum_irate`，改用这条新的、更高效的基于 rate 的计算。这一变更是我们对性能与最佳实践承诺的一部分，也反映了监控社区向更稳定、更准确的指标采集模式的转变。

## 开始使用

[2.2.0 版本现已可用](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/release-notes/?pg=kubernetes-monitoring-backend-2-2-better-cluster-observability-through-new-alert-and-recording-rules&plcmt=in-text#220-1)，随时可以部署。新告警会自动开始监控你的集群，而改进后的 recording 规则会增强你现有的 dashboard 与查询。

无论你运行的是小型开发集群，还是管理大规模生产环境，这些增强都会帮你更好地掌握 Kubernetes 基础设施的可见性与控制力。

想了解详细的技术信息与实现细节，请查看 [kubernetes-mixin](https://github.com/kubernetes-monitoring/kubernetes-mixin) 中的完整 changelog。监控愉快！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

下图示意本次发布在告警与规则两条线上的变化：

```
┌─────────────────────────── 告警规则（alert rules）───────────────────────────┐
│                                                                             │
│  ＋ 新增（3 条，覆盖此前无告警的故障模式）                                      │
│     · KubePdbNotEnoughHealthyPods   PDB 健康 pod 不足（warning 级，控噪音）    │
│     · KubeNodePressure              节点内存/磁盘/PID 触达驱逐阈值             │
│     · KubeNodeEviction              pod 正被驱逐                             │
│                                                                             │
│  ✎ 改进（3 条：更准 + 更快）                                                  │
│     · KubeletTooManyPods            pod 计数去重 → 降误报、降评估开销          │
│     · KubeStatefulSetReplicasMismatch  + 覆盖「pod 无法创建」                 │
│     · KubeNodeNotReady / Flapping  过滤 cordon 节点 → 排除有意排空的噪音       │
│                                                                             │
│  － 移除（2 条：误导性强）                                                    │
│     · KubeAPIDown / KubeletDown     未考虑多实例 → 告警疲劳                   │
│                                                                             │
│  ✱ 通用：告警描述补上 cluster 标签 → 多集群场景下能定位到具体集群               │
└─────────────────────────────────────────────────────────────────────────────┘

┌────────────────────────── recording 规则 ───────────────────────────────────┐
│                                                                             │
│  · apiserver 规则同时支持 Prometheus v2 / v3 直方图桶格式 → 升级不破坏        │
│  · apiserver_request:availability30d 不再产生 null 值 → 可用性计算有意义       │
│  · namespace_workload_pod:kube_pod_owner:relabel 支持非标准工作负载类型        │
│  · 新增 sum_rate5m 版本，取代 sum_irate 版本（原因见下）                      │
└─────────────────────────────────────────────────────────────────────────────┘
```

`irate` 与 `rate` 的差别（这是本次改动的技术核心）：

```
 时间范围内的样本：  s1        s2        s3        s4        s5
                    ●         ●         ●         ●         ●
                    │◀──►│
                    只取最后两个点

 rate  ：用 s1 与 s5 计算 → 看整体趋势，平滑、抗抖
 irate ：只用 s4 与 s5 计算 → 对瞬时变化敏感，但：

   场景 A（真实落后）：                    场景 B（周期性尖峰）：
     ┌──────────────────────┐               ┌──────────────────────┐
     │      ╱               │               │   ╱╲    ╱╲    ╱╲     │
     │    ╱                 │               │  ╱  ╲  ╱  ╲  ╱  ╲    │
     │  ╱                   │               │ ╱    ╲╱    ╲╱    ╲   │
     └──────────────────────┘               └──────────────────────┘
      rate 正确反映上升                       irate 图表呈锯齿，
      irate 只反映最后一个区间                 且容易漏掉峰值
```

> 💡 **译注**：**`irate` 用最后两个点、`rate` 用全部点**，这个差别在告警里影响很大。`irate` 的优点是反应快（能立刻看到突变），缺点是把噪声当信号——采集抖动、单点异常都会让它跳起来，而且它算出的值依赖于"刚好抓到哪两个点"，所以同一条时间序列在不同查询时刻可能给出不同结果，图表会呈锯齿状。这也是为什么它"在应用中呈现了失真的数据"。

> 💡 **译注**：Kubernetes Monitoring 应用的 CPU 图表原先用 `irate`，这在**展示用量**（而不是展示突变）的场景下是错的。用它画"过去 24 小时的 CPU 用量"时，你看到的是"最后两个采样点的瞬时速率"，与"这一小时实际用了多少"完全不是一回事。改用 `rate5m`（5 分钟窗口）后，曲线才反映真实用量，也才能和 request/limit 做有意义的比较。

> 💡 **译注**：移除 `KubeAPIDown` / `KubeletDown` 的理由——"没有考虑每个组件的多个实例"——是个很好的告警设计教训。在 HA 集群里 API server 通常有 3 个实例，任何一个实例的指标消失，都会让"某实例不可用"的规则触发，但**服务整体仍然健康**。正确的做法是按服务级聚合（如"所有实例都不可用"或用 `max by` / `sum by` 之后判断），而不是对单实例告警。这条被删掉，正是因为它的误报率高到让人开始忽略告警。

> 💡 **译注**：**`cluster` 标签**这个改动值得单独说：它解决的是"多集群告警聚合后无法定位"的问题。当你在一个 Grafana 实例里接了几十个集群，告警统一路由到同一个通道时，如果告警内容里没有集群名，值班的人还得挨个点开查。这是低成本、高收益的改动——本质是把"运维时需要的上下文"提前放进告警本身，而不是留给响应者现场补。

> 💡 **译注**：`KubeStatefulSetReplicasMismatch` 的增强揭示了一个典型漏报场景：**副本数不匹配**只看 `status.replicas != spec.replicas`，但如果 pod 因为调度失败、PVC 绑定失败、镜像拉取失败而**从来没被创建**，`status.replicas` 可能一直是 0 而 spec 也是 0——或者卡在中间态被误判。把"pod 无法创建"纳入条件，才覆盖了"有状态服务起不来"这个更常见的真实故障。

> 💡 **译注**：本次发版里"非标准工作负载类型"这个改动的实际意义：Argo Rollouts、Strimzi PodSets、Bare Pods、CronJob 等对象不走标准的 ReplicaSet/Deployment 归属链，所以基于 `owner` 关系的 pod 归组会失败——这些 pod 会**在 workloads 页面消失**，尽管它们实际在消耗资源。支持非标准类型后，页面才和集群里真实发生的事情对得上。

---

## 总结

**关键结论**

- 所有 apiserver 规则现在同时支持 Prometheus v2 与 v3 的直方图桶格式，确保无论你用的哪个 Prometheus 版本都能平稳运行
- 对 apiserver_request:availability30d 的更新现在会避免空值，确保你的可用性计算始终准确且有意义（由 lorenzofelletti 贡献）
- 2.1.0 版本由 kubernetes-mixin 1.1.0 支持

**行文脉络**

- 更聪明的告警规则：更强信号、更少噪音
- 更健壮的 recording 规则
- 支持所有工作负载类型
- 开始使用

*（本段由正文结构与核心要点自动整理。）*

# Kubernetes v1.34：Kubernetes 的 PSI 指标晋升 Beta

> 原文标题：Kubernetes v1.34: PSI Metrics for Kubernetes Graduates to Beta
> 原文链接：https://kubernetes.io/blog/2025/09/04/kubernetes-v1-34-introducing-psi-metrics-beta/
> 发布日期：2025-09-04

---

## 核心要点

- **Pressure Stall Information（PSI）指标**随 Kubernetes v1.34 晋升 beta，由 kubelet 的 `KubeletPSI` feature gate 控制。
- PSI 度量的不是资源利用率，而是「任务因资源不足被卡住的时间占比」——利用率 100% 未必变慢，PSI 一高就是真卡住了。
- 指标分 `some`（至少一个任务被卡）与 `full`（所有非 idle 任务同时被卡）两种口径，覆盖 CPU、内存、I/O，各按 10 秒、1 分钟、5 分钟窗口聚合。
- kubelet 通过两条渠道暴露：Summary API 与 `/metrics/cadvisor`，后者新增 6 个 `container_pressure_*` 计数器。
- 前提是 Linux 内核 4.20+ 且使用 cgroup v2；Windows 节点上 kubelet 不暴露这些指标。
- 典型用途是发现内存泄漏、校准 requests/limits、以及基于真实压力而非利用率触发扩缩容。

## 导读

监控面板上 CPU 利用率 100% 很常见，但它说明不了进程到底有没有在推进——真正让人难受的是「想跑却拿不到资源」的那段时间，而这恰好是利用率指标看不见的。PSI 就是 Linux 内核给出的答案：直接统计任务被资源卡住的时长占比，并区分「部分任务受影响」与「全体停摆」两种严重程度。v1.34 让 kubelet 把这些数字暴露成 Prometheus 指标和 Summary API 字段，本文讲清 some/full 的语义差别、六个新计数器的含义、启用条件，以及拿它们能诊断什么。

---

随着 Kubernetes 集群在规模与复杂度上的增长，理解单个节点的健康度与性能变得愈发关键。我们很高兴地宣布，从 Kubernetes v1.34 起，**Pressure Stall Information (PSI) Metrics** 已晋升为 Beta。

## 什么是 Pressure Stall Information（PSI）？

[Pressure Stall Information (PSI)](https://docs.kernel.org/accounting/psi.html) 是 Linux 内核（4.20 及更高版本）的一个特性，它提供了一种规范化的方式来量化基础设施资源上的压力，即「对某个资源的需求是否超过了当前的供给」。它不再停留在简单的资源利用率指标上，而是度量任务因资源争用而被卡住的时间量。这是识别并诊断那些会拖累应用性能的资源瓶颈的有力手段。

PSI 为 CPU、内存和 I/O 暴露指标，并分为 `some` 与 `full` 两类压力：

- **`some`**：**至少一个**任务因某个资源被卡住的时间百分比。这表示存在一定程度的资源争用。
- **`full`**：**所有**非空闲任务同时因某个资源被卡住的时间百分比。这表示更严重的资源瓶颈。

这些指标按 10 秒、1 分钟和 5 分钟三个滚动窗口聚合，从而给出资源压力随时间变化的完整视图。

> 💡 **译注**：为什么非要区分 `some` 和 `full`？因为「有任务被卡」和「所有任务都被卡」是两种完全不同的故障形态。`some` 上去往往意味着并发度不足或局部热点——还有任务在跑，只是有排队；`full` 上去则意味着这段时间里没有任何任务取得进展，吞吐趋近于零。只看利用率时这两种情况都表现为「100%」，而 PSI 把它们拆开了，这也是它能直接拿来当告警/扩缩容信号的原因。

## Kubernetes 中的 PSI 指标

开启 `KubeletPSI` feature gate 之后，kubelet 就能从 Linux 内核采集 PSI 指标，并通过两条渠道暴露出来：[Summary API](https://kubernetes.io/docs/reference/instrumentation/node-metrics/#summary-api-source) 和 `/metrics/cadvisor` Prometheus 端点。由此你可以在节点、Pod 与容器级别监控资源压力并配置告警。

![PSI 指标的采集链路：内核在 cgroup v2 内维护压力计数，kubelet 在 KubeletPSI gate 打开后读取并换算成累积秒数计数器，同时经 /metrics/cadvisor 与 Summary API 暴露，供 Prometheus 抓取。](/images/posts/kubernetes/665-kubernetes-v1-34-introducing-psi-metrics-beta/01-psi-path.svg)

以下新指标可通过 `/metrics/cadvisor` 以 Prometheus 暴露格式获取：

- `container_pressure_cpu_stalled_seconds_total`
- `container_pressure_cpu_waiting_seconds_total`
- `container_pressure_memory_stalled_seconds_total`
- `container_pressure_memory_waiting_seconds_total`
- `container_pressure_io_stalled_seconds_total`
- `container_pressure_io_waiting_seconds_total`

这些指标与 Summary API 提供的数据一起，给出了资源压力的细粒度视图，让你能定位性能问题的源头并采取纠正措施。例如，你可以用这些指标来：

- **识别内存泄漏：** 内存的 `some` 压力持续上升，可能意味着应用存在内存泄漏。
- **优化资源 requests 与 limits：** 了解工作负载的资源压力后，你可以更准确地调整它们的 requests 与 limits。
- **自动扩缩工作负载：** 你可以用 PSI 指标触发扩缩容事件，确保工作负载拥有发挥最佳性能所需的资源。

## 如何启用 PSI 指标

要在 Kubernetes 集群中启用 PSI 指标，你需要：

1. **确保节点运行 Linux 内核 4.20 或更高版本，且使用 cgroup v2。**
2. **在 kubelet 上开启 `KubeletPSI` feature gate。**

启用之后，你就可以用兼容 Prometheus 的监控方案抓取 `/metrics/cadvisor` 端点，或者查询 Summary API 来采集并可视化这些新的 PSI 指标。注意 PSI 是 Linux 内核特性，因此这些指标在 Windows 节点上不可用。你的集群可以同时包含 Linux 与 Windows 节点，在 Windows 节点上 kubelet 不会暴露 PSI 指标。

## 下一步

我们很高兴把 PSI 指标带给 Kubernetes 社区，并期待你的反馈。作为 beta 特性，我们正在持续改进和扩展这项能力，目标是稳定的 GA 发布。欢迎你试用并把体验告诉我们。

想进一步了解 PSI 指标，请查看官方的 [Kubernetes 文档](https://kubernetes.io/docs/reference/instrumentation/understand-psi-metrics/)。也可以在 [#sig-node](https://kubernetes.slack.com/messages/sig-node) Slack 频道参与讨论。

---

## 总结

- **PSI 补的是利用率指标的盲区。** 它统计「被卡住的时长占比」，天然对应 SLO 里真正关心的「慢/停」，而 CPU 100% 这种数字本身无法区分「满载在干活」和「满载在排队」。
- **`some` 与 `full` 是两档严重度**：前者表示有排队但还有进展，后者表示所有非 idle 任务一起卡住、完全没有推进，适合直接用作告警阈值。
- **三个时间窗各有用途**：10 秒抓瞬时抖动、1 分钟看趋势、5 分钟做容量与告警判定，长窗口能避免毛刺误报。
- **暴露面是双通道**：Summary API 适合节点级诊断与 `kubectl` 侧查看，`/metrics/cadvisor` 的 6 个计数器适合进 Prometheus 做长期留存与告警。
- **前置条件别忽略**：Linux 内核 4.20+、cgroup v2、`KubeletPSI` gate 三者缺一不可；Windows 节点天然拿不到这些指标，混合集群要在告警规则里区分。

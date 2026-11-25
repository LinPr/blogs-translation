# Kubernetes v1.36：PSI 指标晋升 GA

> 原文标题：Kubernetes v1.36: PSI Metrics for Kubernetes Graduates to GA
> 原文链接：https://kubernetes.io/blog/2026/05/12/kubernetes-v1-36-psi-metrics-ga/
> 发布日期：2026-05-12
> 原文作者：Maria Fernanda Romano Silva（Google Cloud）

---

## 核心要点

- PSI（Pressure Stall Information）指标从 v1.33 Alpha、v1.34 Beta 走到 v1.36 **GA**，无需再开任何特性门控，Linux 内核 ≥ 4.20 且启用 cgroup v2 即可使用。
- SIG Node 在 80+ Pod 的高密度节点上做了两组对照实验：kubelet 侧采集的额外开销约 **0.1 core / 2.5%** 节点容量；内核侧开启 PSI 的开销在 **0.037–0.125 core（0.925%–3.125%）** 之间，单次尖峰 0.225 core（5.6%）后数秒回落。
- Beta 到 GA 的关键修复：当内核不支持 PSI（`psi=0`）时，kubelet 不再输出一片误导性的 0 值，而是直接不检测、不暴露——避免监控与告警把「缺失」误读成「无压力」。
- 采集入口有两个：Prometheus 兼容方案抓 `/metrics/cadvisor`，或查询 kubelet 的 Summary API（`stats/summary`）取 `cpu.psi` / `memory.psi` / `io.psi`。
- PSI 是 Linux 内核特性，Windows 节点上 kubelet 直接省略这些指标；混合集群里按节点操作系统过滤即可。

## 导读

一个 CPU 利用率远未跑满的节点，可能已经让一批任务在运行队列里排队了几十毫秒——利用率衡量的是「资源被占了多少」，不是「有多少任务在等资源」。PSI 补的正是后者：它统计任务因 CPU、内存、I/O 紧张而停顿的时间占比，并给出 10s / 60s / 300s 滑动平均。v1.36 把 PSI 指标做成稳定接口后，运维可以直接用它在故障发生前识别资源饱和。这篇文章解释了 PSI 相对利用率的差别、SIG Node 的性能实测数据、GA 版的语义修正，以及怎么把指标取出来。

---

自 2018 年首次在 Linux 内核中实现以来，*Pressure Stall Information*（PSI）就为用户提供了所需的高保真信号，可以在资源饱和演变成故障之前识别它。与传统利用率指标不同，PSI 讲述的是「任务被停顿」和「时间被浪费」的故事，全部以 CPU、内存和 I/O 上的时间百分比整齐地呈现出来。

随着 Kubernetes v1.36 的发布，生态中的用户有了一个稳定可靠的接口，可以在节点、Pod 和容器三个层级观察资源争用。本文会深入探讨相关改进，以及证明它已可用于生产环境的性能测试。

## 超越利用率：为什么需要 PSI？

只监控 CPU 或内存使用率可能会产生误导。一个节点可能报告 XX%（低于 100%）的 CPU 利用率，而某些任务却因调度延迟正经历严重的长尾延迟。PSI 通过提供以下信息填补了这一空白：

- **累计总量**：处于停顿状态的绝对时间。
- **滑动平均**：10s、60s 和 300s 时间窗，让运维人员能够区分瞬时尖峰与持续的资源紧张。

> 💡 **译注**：PSI 的内核接口分 `some` 和 `full` 两档，含义不同，读指标时别混用。`some` 表示「至少有一个任务在等」，衡量的是「有没有人被卡」——只要有排队就会涨，哪怕其他任务跑得很欢；`full` 表示「所有可运行任务同时都在等」，衡量的是「整机是否卡死」。所以 CPU 的 `full` 几乎总是 0（CPU 只要有一个可运行任务就会执行它），而内存和 I/O 的 `full` 才是有意义的饱和信号。做告警时，`some` 涨得快但噪声大，`full` 更接近「真的出事了」。

## 证明稳定性：规模化的性能测试

遥测类特性毕业时，一个常见顾虑是采集和暴露指标本身需要多少资源开销。为此，SIG Node 在多种机型上针对高密度工作负载（80+ Pod）进行了大量性能验证。

我们的测试聚焦两个主要场景，分别隔离 kubelet 侧与内核侧采集的影响：

1. **内核 PSI 开启 / kubelet 特性关闭** vs **内核 PSI 开启 / kubelet 特性开启**（kubelet 开销）
2. **内核 PSI 关闭 / kubelet 特性开启** vs **内核 PSI 开启 / kubelet 特性开启**（内核开销）

#### 场景 1：kubelet 开销

首先，我们观察了 4 核机器上的 kubelet 用量（Case 1）。在这些机器上，Linux 内核默认已经在两个集群上跟踪压力（`psi=1`），但我们切换 `KubeletPSI` 特性门控，以观察 kubelet 主动查询并暴露这些指标是否影响了资源使用。图中同步出现的突发在两个集群上幅度与频率几乎完全相同，这确认 kubelet 的采集逻辑非常轻量，能够无缝融入常规的 housekeeping 周期。该特性对既有资源使用没有影响，稳定在 0.1 核或**节点总容量的 2.5%** 之内，因此对生产规模的部署是安全的。

#### （Case 1）kubelet CPU 使用率对比

图 2：kubelet CPU 使用率对比。

接下来，我们在同一次运行中评估了系统开销。如下图所示，启用 kubelet PSI（红色）的集群，其 **System CPU** 使用曲线与禁用 kubelet PSI（蓝色）的集群呈现相同模式，仅相对基线出现预期的轻微上升。这直观说明：一旦操作系统在跟踪 PSI，在约 **2.5 核**的水平上，Kubernetes 读取这些 cgroup 指标这件事对性能的影响可以忽略。

#### （Case 1）System CPU 使用率对比

图 1：节点 System CPU 使用率对比。

#### 场景 2：内核开销

换个角度，我们同样在 4 核机器上评估了在 Linux 内核中启用 PSI 的底层开销。通过对比一个以 `psi=1` 启动的集群（COS 默认）与一个以 `psi=0` 启动的集群，我们隔离出了操作系统层记账的精确成本。即使在 80 Pod 密度下的重 I/O 与 CPU 负载中，内核启用与内核禁用两个集群之间的 **System CPU** 差值始终保持在 **0.037 核到 0.125 核**之间，即节点总容量的 **0.925%–3.125%**。期间出现过一次 **0.225 核（5.6%）**的尖峰，但在几秒内就被压回。这确认了内核内部的跟踪在负载下非常高效。

#### （Case 2）节点 System CPU 使用率对比

图 3：节点 System CPU 使用率对比。

图 4 聚焦到 kubelet 进程本身，它是这些指标的主要采集者。结果显示，即使 kubelet 周期性执行 *sweep* 从 cgroup 层级聚合数据，其 CPU 使用量依然非常低，尖峰来回交替，且没有任何一次在超过一秒的时间内高于 **0.25 核**，即总容量的 **6.25%**。

#### （Case 2）kubelet CPU 使用率对比

图 4：kubelet CPU 使用率对比。

## Beta（1.34）到 stable（1.36）之间的改进

- **为 GA 做的更聪明的指标发射**：我们改进了 kubelet 处理底层操作系统是否支持 PSI 的方式。此前，如果在 Kubernetes 中启用了该特性，但底层 Linux 内核不支持 PSI（`psi=0`），kubelet 会发出一条误导性的 0 值指标。这些 0 值被当作真实指标读取时（而不是视为缺失值），可能触发误告警。在 v1.36 中，kubelet 会先通过 cgroup 配置探测操作系统层是否支持 PSI，然后才上报。这确保压力指标只在节点真正支持时才被采集和发射，为监控与告警系统提供更干净的数据。

{{< figure src="/images/posts/kubernetes/732-kubernetes-v1-36-psi-metrics-ga/01-detect-flow.svg" caption="v1.36 的发射前判定：kubelet 先探测 cgroup 是否暴露 PSI 文件，支持才采集并转换为指标；不支持则整组指标缺席，而不是填 0。告警规则要按「指标缺失」而非「值为 0」来处理这种情况。" >}}

## 快速上手

要在 Kubernetes 集群中使用 PSI 指标，节点必须满足以下要求：

1. **确保节点运行 Linux 内核 4.20 或更高版本，并使用 cgroup v2。**
2. **确保 PSI 在操作系统层已启用**（内核必须以 `CONFIG_PSI=y` 编译，且不能以 `psi=0` 参数启动）。

从 v1.36 起，kubelet PSI 指标已 GA，不需要开启任何特性门控。

一旦满足操作系统前置条件，你就可以用 Prometheus 兼容的监控方案抓取 `/metrics/cadvisor` 端点，或查询 Summary API 来采集和可视化新的 PSI 指标。注意 PSI 是 Linux 内核特性，因此这些指标在 Windows 节点上不可用。你的集群可以是 Linux 与 Windows 节点混合的，在 Windows 节点上 kubelet 会直接省略 PSI 指标。

如果你的集群运行的是足够新的 Kubernetes 版本，并且你是特权节点管理员，还可以通过控制面的 API server 代理到 kubelet 的 HTTP API，从 Summary API 查看实时压力数据。

> **注意：** 代理到 kubelet 是特权操作。授予该访问权限会带来安全风险，因此执行这些命令前请确保你具备相应的管理权限。

```
CONTAINER_NAME="example-container"
kubectl get --raw "/api/v1/nodes/$(kubectl get nodes -o jsonpath='{.items[0].metadata.name}')/proxy/stats/summary" | jq '.pods[].containers[] | select(.name=="'"$CONTAINER_NAME"'") | {name, cpu: .cpu.psi, memory: .memory.psi, io: .io.psi}'
```

## 延伸阅读

如果你想深入了解这些指标是如何计算和暴露的，可以查看以下资源：

1. [内核官方文档](https://docs.kernel.org/accounting/psi.html)
2. Kubernetes 文档中的 [Understanding PSI](/docs/reference/instrumentation/understand-psi-metrics/)
3. [cAdvisor 指标实现](https://github.com/google/cadvisor/blob/master/metrics/prometheus.go)

## 致谢

PSI 指标支持由 [SIG Node](https://www.kubernetes.dev/community/community-groups/sigs/node/) 协作开发完成。特别感谢所有在该特性从 v1.33 alpha、到 v1.34 beta、再到 v1.36 GA 的旅程中参与设计、实现、测试、评审和文档编写的贡献者。

要对该特性提供反馈，请加入 [Kubernetes Node Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-node)，在[公开 Slack 频道](http://slack.k8s.io/)（#sig-node）参与讨论，或在 [GitHub](https://github.com/kubernetes/kubernetes/issues) 上提 issue。

## 反馈

如果你有反馈，并希望分享使用该特性的经验，欢迎加入讨论：

- [SIG Node 社区页面](https://github.com/kubernetes/community/tree/master/sig-node)
- [Kubernetes Slack](http://slack.k8s.io/) 的 #sig-node 频道
- [SIG Node 邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)

SIG Node 非常希望听到你在生产环境中使用该特性的经验！

---

## 总结

- **PSI 与利用率的分工**：利用率回答「资源被占了多少」，PSI 回答「有多少任务在等资源、等了多久」。两者互补——高利用率但零 PSI 是健康的，中等利用率伴随 PSI 上升说明资源分布不均或存在排队。
- **真的便宜**：kubelet 侧 0.1 核、内核侧 0.037–0.125 核，量级上等同于监控噪声。担心「再开一个采集器会不会把节点压垮」的顾虑，在这两组数据面前不成立。
- **GA 的语义修正比性能更重要**：从「不支持也发 0」改成「不支持就不发」，改变了告警语义。如果你的告警表达式写成 `psi > 0`，遇到不支持的节点会一直静默；升级后请改成检测指标缺失（`absent()` 或 `up` 类的探针）来区分「无压力」和「不可观测」。
- **采集路径**：`/metrics/cadvisor` 适合已有 Prometheus 栈，指标名形如 `container_pressure_cpu_waiting_seconds_total`；Summary API 适合临时排障，能直接看到某个容器三个维度的累计停顿时间与滑动平均。
- **边界**：只用 Linux；必须 cgroup v2 + 内核 4.20+。较老的节点（cgroup v1）升级 kubelet 后仍然拿不到数据，这是环境问题而不是特性开关问题。
- **一句话**：v1.36 之后，资源饱和有了内核原生的、开销可忽略的观测面——该把它加进容量规划与 SLO 告警了。

# Kubernetes Monitoring：用一个视图观测所有存储卷

> 原文标题：Kubernetes Monitoring: One view for observing all your storage volumes
> 原文链接：https://grafana.com/blog/kubernetes-monitoring-one-view-for-observing-all-your-storage-volumes/
> 发布日期：2025-04-02

---


## 核心要点

- critical 阈值是 97%，因此在图上以红色虚线绘出——我们还没到那儿
- 新的存储告警（自 Kubernetes Monitoring 后端版本 2.1.0 起可用）是
- 看第一个 pod registry-0，可以看到是 KubePersistentVolumeFillingUp 告警
- 它还包含新的告警叠加层（alert overlay），能减少上下文切换、更容易发现问题
- 例如，这些信息可以用来跟踪向更具成本效益或更高性能卷类型的迁移

## 导读

如果你想观测整个 Kubernetes 环境，就需要对所有资源都有可见性，包括存储卷。但监控 Kubernetes 存储一直不太容易，尤其当你想看清它如何与基础设施的其它部分相关联时。（全文分 3 个小节展开。）

---

这就是我们很高兴分享 Grafana Cloud 中 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 方案最新更新的原因：新增的 Storage 标签页提供单一视图，帮你跟踪卷使用量随时间的变化、做数据取证，以及排查卷的供给（provisioning）问题。它还包含新的告警叠加层（alert overlay），能减少上下文切换、更容易发现问题。下面我们就深入看看你今天就能如何用上它。

## 细看 Storage 标签页

在 Kubernetes Monitoring 中，存储由若干概念表示，包括（但不限于）PersistentVolume（PV）、PersistentVolumeClaim（PVC）与 StorageClass。理解这些对象*随时间*的相互作用与关系，能帮你在各种场景下回答关于存储状态的关键问题——从预防性维护到根因分析。负责把这些信息以指标形式暴露出来的职责分散在多个 Prometheus exporter 上——从 [kube-state-metrics](https://github.com/kubernetes/kube-state-metrics) 到 Kubelet 与 cAdvisor——但要看清它们如何拼在一起，还是有点棘手。

为应对这个挑战，在新的 Storage 标签页里，我们在后台运行 PromQL 查询，把这些指标 join 起来，帮你可视化 pod 与其卷之间的关系。

Storage 标签页包含五个新的预构建 panel（很快还会有更多！）：

- **PVC storage class**：跟踪你的 PVC 请求了哪些[存储类](https://kubernetes.io/docs/concepts/storage/storage-classes/)
- **Volume bytes**：对比 claim 请求量与卷的实际容量与使用量
- **Volume inodes**：对比卷的 inode 容量与使用量
- **PVC status**：从 claim 一侧监控 claim 与卷之间的[绑定](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#binding)状态
- **PV status**：从卷一侧监控 claim 与卷之间的绑定状态

我们设计这个新标签页，让你能同时看到高层与低层的存储指标随时间的变化，这在揭示相关性与做临时因果分析时特别有用。较高层的 PVC 信息在上方，页面越往下走就进入越低层的数据，最后落到 PV 信息本身。

## 不同层级下的标签页视图

该[标签页视图](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=blog&plcmt=body-txt#track-persistent-storage-metrics)在 cluster、namespace、workload、node 与 pod 详情页上都可用。

在 pod 层级查看时，你会为每个卷看到一组 panel，这让观察与理解单个卷更容易。在 PV status panel 上会直接显示 PV 名称，因此你可以确认自己看的是正确的动态供给块设备——即便这些设备有时被 Container Storage Interface 驱动起了些复杂难懂的名字。

> 值得注意：StatefulSet 的副本在不同时间可能拥有不同的已供给卷，尤其当它们由 Horizontal Pod Autoscaler 动态控制时。例如，假设你正从云存储提供商那里拿到一个已供给卷名，想以此追查某个 pod。要意识到 PV status panel 能够精确显示那个特定块设备是何时被绑定、绑定了多久，以及同一 pod 与 claim 上可能被绑定过的其它块设备。

往上走到 pod 之上的层级时，volume bytes 与 inodes panel 会在视图左半部分展示整个资源的聚合数据，在右半部分展示按子资源的拆分。

![](https://grafana.com/media/blog/2025/04/k8s-monitoring-storage/k8s-monitoring-storage-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

这意味着，取决于你选择从哪个层级观察存储，你可以看到从"多副本工作负载中哪个 pod 的卷接近容量上限"，到"按 namespace 平均的卷使用量"，甚至"整个集群的总供给卷容量"。

cluster 层级视图对掌握 StorageClass 随时间的分布情况特别有用。例如，这些信息可以用来跟踪向更具成本效益或更高性能卷类型的迁移。

### Kubelet 与 cAdvisor

值得注意，kubelet 这个 Kubernetes 的主要节点 agent 也有卷指标。这些指标很适合看已使用字节数与 inode 数，以及已绑定卷的实际容量。

对于不区分绑定状态的卷发现，kube-state-metrics 的指标很有用，因为即使卷没有成功绑定或已被释放，请求的卷仍然是可见的。不过，在卷容量上有一点微妙之处：PVC 上的存储请求可能并不完全等于卷的实际容量，所以我们在 volume bytes panel 上同时展示请求量与容量——通过组合两个 exporter 的指标来实现。

在 Grafana Cloud 中 Kubernetes Monitoring 的未来版本里，我们会接入 cAdvisor 的文件系统指标，让你能在上述所有新 panel 旁边看到 IOPS 与吞吐量。到那时，你就能基于真实世界数据，明智地判断哪些 StorageClass 对你的工作负载最划算。

## 告警与告警叠加层

Storage 特性附带三条新告警，它们采自 [kubernetes-mixin](https://github.com/kubernetes-monitoring/kubernetes-mixin) 项目（我也是这个项目的维护者之一），Kubernetes Monitoring 团队也参与维护该项目。新的存储告警（自 Kubernetes Monitoring [后端版本 2.1.0](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/release-notes/?pg=blog&plcmt=body-txt#210-1) 起可用）是：

- `KubePersistentVolumeFillingUp`
- `KubePersistentVolumeInodesFillingUp`
- `KubePersistentVolumeErrors`

为帮助理解这些告警如何工作，我们还为 panel 增加了新的告警叠加层。我们来看一个例子，说明如何用这个特性更快识别问题。

![](https://grafana.com/media/blog/2025/04/k8s-monitoring-storage/k8s-monitoring-storage-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

在上面的截图中，我们看到某个有两个副本的 StatefulSet 的"PVC Volume bytes by pod (avg)"panel。看起来这个工作负载里的两个 pod 的卷都有间歇性的 warning 告警。看第一个 pod `registry-0`，可以看到是 `KubePersistentVolumeFillingUp` 告警。该告警有两个严重级别：warning 与 critical。critical 阈值是 97%，因此在图上以红色虚线绘出——我们还没到那儿。

warning 的行为略有不同：它使用 [`predict_linear`](https://prometheus.io/docs/prometheus/latest/querying/functions/#predict_linear) PromQL 函数分析历史序列，试图判断卷是否会在四天内填满。由于这取决于卷上已用字节的增长速率，函数输出可能导致告警间歇性触发。这种表现如果不放在像这样的叠加层里可视化，可能特别难理解。当卷使用量的增长足够陡峭——如果按同样速率继续增长，卷很可能在四天内填满——warning 告警就会触发。当增长速率趋缓、意味着卷需要更长时间才会填满时，告警就恢复（resolve）。

我们认为这个新的叠加层能在排障时帮你省时省力，因为它能减少上下文切换，并帮你借助 Kubernetes Monitoring 应用更深入地理解自己的告警。大量相关信息被直接拉进这些 panel，让你在一个视图里就能对存储基础设施做出明智决策。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*！*

---

下图示意 PV/PVC/StorageClass 三者关系，以及各自指标由谁暴露：

```
       用户/工作负载侧                     集群抽象层                存储实现侧
 ┌──────────────────┐            ┌──────────────────┐       ┌──────────────────┐
 │ Pod              │            │ PVC              │       │ PV               │
 │  volumeMounts ───┼──引用─────▶│ spec.storageClass├──绑定─▶│ spec.csi         │
 │                  │            │ status.phase     │       │ status.phase     │
 └──────────────────┘            └────────┬─────────┘       └────────┬─────────┘
        ▲                                 │                          │
        │ kubelet / cAdvisor              │ kube-state-metrics       │ kube-state-metrics
        │ · 实际已用 bytes/inodes         │ · request vs capacity    │ · 绑定状态
        │ · 已绑定卷的 capacity           │ · phase                  │ · 释放状态
        │                                 ▼                          ▼
        └──────────────► Storage 标签页（后台用 PromQL 做 join）◀──────┘
                            │
                            ├── PVC storage class
                            ├── Volume bytes（request ∪ capacity ∪ usage）
                            ├── Volume inodes
                            ├── PVC status（claim 侧视角）
                            └── PV status（卷侧视角）
```

> 💡 **译注**：PV 与 PVC 是 Kubernetes 存储的两侧抽象：PVC 是**使用方声明**（"我要 10Gi、ReadWriteOnce"），PV 是**实际资源**（绑定到某块云盘或 NFS 的实际容量）。两者通过 binding 关联，而 `StorageClass` 决定动态供给时"用哪个 CSI 驱动、什么参数去创建 PV"。之所以需要 join 两套指标，是因为 kube-state-metrics 知道"你请求了什么"但不一定知道"实际给了多少"，而 kubelet 知道"实际挂上了多大"，但看不到未绑定的声明。

---

## 总结

**关键结论**

- critical 阈值是 97%，因此在图上以红色虚线绘出——我们还没到那儿
- 新的存储告警（自 Kubernetes Monitoring 后端版本 2.1.0 起可用）是
- 看第一个 pod registry-0，可以看到是 KubePersistentVolumeFillingUp 告警

**行文脉络**

- 细看 Storage 标签页
- 不同层级下的标签页视图
- 告警与告警叠加层

*（本段由正文结构与核心要点自动整理。）*

# Kubernetes Monitoring 最新进展：跟踪持久化存储、简化告警等新特性

> 原文标题：The latest in Kubernetes Monitoring: new features to track persistent storage, simplify alerting, and more
> 原文链接：https://grafana.com/blog/the-latest-in-kubernetes-monitoring-new-features-to-track-persistent-storage-simplify-alerting-and-more/
> 发布日期：2025-03-18

---


## 核心要点

- 此外，Grafana 的 pod 详情页会把 PVC 关联到其所配置的卷，并提供 13 个月的数据保留，以支持跨云与本地环境的取证分析
- 以用户为中心的特性设计：在 2.0 版中，你不必了解底层可观测性技术，只需说明你想观测什么。每种采集遥测数据的方式都被重组为各自的 feature
- 准备好迁移到 2.0 版了吗？
- 自 2022 年推出 Kubernetes Monitoring 以来，我们一直在稳步增加新特性、改进 UI，让你更轻松地洞察 Kubernetes fleet 的状态
- 去年我们通过新的 Cost Overview 标签页扩展了这些能力，它提供总计算成本、每 pod 平均成本与平均 pod 数量的 90 天视图

## 导读

监控是任何 Kubernetes 部署必不可少的部分，帮组织优化集群健康、精简故障排查并控制成本。（全文分 7 个小节展开。）

---

在 Grafana Cloud 中，我们在开箱即用的 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 方案里提供了所有这些能力（以及更多）。自 2022 年推出 Kubernetes Monitoring 以来，我们一直在稳步增加新特性、改进 UI，让你更轻松地洞察 Kubernetes fleet 的状态。

本文回顾其中一些近期改进，包括存储可观测性的高级选项，以及更简单的告警创建方式。此外，我们还会提供一些帮你今天就在 Grafana Cloud 中上手 Kubernetes Monitoring 的资源。

## 更深入地洞察持久卷

要有效管理 Kubernetes 部署，你需要对存储有可见性。这就是我们最近推出[一项 Kubernetes Monitoring 特性](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=blog&plcmt=body-txt/#track-persistent-storage-metrics)的原因：让你可视化跨集群、命名空间、工作负载、节点与 pod 的[持久卷（PV）](https://kubernetes.io/docs/concepts/storage/persistent-volumes/)存储变化。

更具体地说，你可以快速轻松地跟踪：

- [持久卷声明（PVC）](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#introduction)的[存储类（StorageClass）](https://kubernetes.io/docs/concepts/storage/storage-classes/)
- 所请求 PVC 的卷字节数，对比请求量、数据容量与使用量
- 卷 [inode](https://www.redhat.com/en/blog/inodes-linux-filesystem) 数，对比容量与使用量
- PV 与 PVC 的[状态阶段（phase）](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#phase)，包括 PVC 请求的[绑定（binding）](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#binding)关系

![](https://grafana.com/media/blog/2025/03/k8s-monitoring-updates/k8s-monitoring-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

这些新特性带来若干好处，包括能轻松跟踪 PV 容量随时间的变化——不必反复跑 `kubectl` 查询并手工保存输出——以及快速识别 PV 状态与处于 pending 的卷。

此外，Grafana 的 pod 详情页会把 PVC 关联到其所配置的卷，并提供 **13 个月的数据保留**，以支持跨云与本地环境的取证分析。

想了解更多在 Kubernetes Monitoring 中跟踪持久化存储的内容，请访问我们的[技术文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=blog&plcmt=body-txt/#track-persistent-storage-metrics)。

> 💡 **译注**：Kubernetes 的 PV 生命周期里有几个容易混的状态：`Available`（已创建未绑定）、`Bound`（已绑定到某个 PVC）、`Released`（PVC 被删但卷尚未回收）、`Failed`（自动回收失败）。其中 `Released` 是最容易被忽略的——空间没释放，但也没人在用，容易在账单上悄悄变成"幽灵存储"。

## 用 Fleet Management 实现规模化可观测性

本月早些时候，我们宣布 [Fleet Management 正式可用](https://grafana.com/blog/2025/03/12/telemetry-pipeline-management-at-any-scale-fleet-management-in-grafana-cloud-is-generally-available/?pg=the-latest-in-kubernetes-monitoring-new-features-to-track-persistent-storage-simplify-alerting-and-more&plcmt=in-text)——这是一项 Grafana Cloud 功能，让你大规模管理多个遥测 collector 部署。那次 GA 发布包含若干新特性，其中包括增强的 Kubernetes 支持，让你可以立刻观测并排查 collector 的健康与状态——无需额外配置。

用 [Kubernetes Monitoring Helm chart](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/set-up/onboard-collectors/kubernetes/?pg=blog&plcmt=body-txt#grafana-kubernetes-monitoring-helm-chart) 部署 collector 时，`collector.id` 会基于环境自动设置。在常见用例中，pod 重启后不再有大量非活跃 collector 在 UI 中堆积。

这通过阻止已失效或离线的 collector 滞留在 UI 中，让你的 fleet 清单保持整洁。这些增强合起来让基于 Kubernetes 的部署更易管理：你能即时看到 collector 健康状态，也不必再手工清理临时实例。

你可以在我们的[技术文档](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/?pg=blog&plcmt=body-txt)中进一步了解 Fleet Management。

## 更简单的告警创建

告警确保你能主动管理 Kubernetes 资源，帮你避免诸如网络饱和或超出季度预算这类情况。最近，我们通过在 panel 中增加告警快捷入口，让 Kubernetes Monitoring 中的告警体验比以往更简单。

你现在可以直接从 Kubernetes Monitoring 应用中的某些 panel 类型设置并定制告警，包括跟踪 CPU limit、容器资源建议、功耗、网络饱和度与成本节约阈值的 panel。告警查询直接取自相关 panel，因此你可以快速按需调整设置。

你可以阅读[这篇博客](https://grafana.com/blog/2024/11/04/creating-alerts-from-panels-in-kubernetes-monitoring-an-overlooked-powerhouse-feature/?pg=the-latest-in-kubernetes-monitoring-new-features-to-track-persistent-storage-simplify-alerting-and-more&plcmt=in-text)以及我们的[技术文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/respond-to-alerts/?pg=blog&plcmt=body-txt/#create-an-alert)，进一步了解这一新的告警体验。

## 无缝导航 + 精简故障排查

我们知道，在监控基础设施时——尤其是出问题时——每一秒都弥足珍贵。这就是我们推出一系列 Kubernetes Monitoring UI 改进的原因，让导航更简单、更快速。

例如，去年我们推出了 [Kubernetes Overview 页面](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=blog&plcmt=body-txt/#start-with-high-level-snapshot)，在这里你可以高层级地查看 Kubernetes 对象数量、按集群的 CPU 与内存使用量，以及容器与 pod 上正在触发的告警。你也可以按集群与命名空间过滤，以定位问题并启动排查。

![](https://grafana.com/media/blog/2025/03/k8s-monitoring-updates/k8s-monitoring-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

此外，我们推出了新的搜索功能，让你即时定位并深入查看任何 Kubernetes 集群、节点、命名空间、工作负载、pod 或容器。只需把组件名复制粘贴到首页的搜索栏，点击 **Search**，就能获得全面的上下文详情。

![](https://grafana.com/media/blog/2025/03/k8s-monitoring-updates/k8s-monitoring-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

最后，我们在 Kubernetes Monitoring 中推出了一些新的排查方法，帮你深挖历史数据与趋势。其中包括：

- **[查找已删除对象](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=the-latest-in-kubernetes-monitoring-new-features-to-track-persistent-storage-simplify-alerting-and-more&plcmt=in-text#find-deleted-kubernetes-objects)**，例如集群、节点、pod、容器、工作负载与命名空间，从而更好地理解过去发生的事件。
- **[放大图表上的特定区域](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=the-latest-in-kubernetes-monitoring-new-features-to-track-persistent-storage-simplify-alerting-and-more&plcmt=in-text#analyze-historical-data)**，把时间范围缩小，做更有针对性的历史分析。例如你可以用这个功能理解某段时间内 CPU 与内存使用的历史模式。

想进一步了解如何探索并排查你的 Kubernetes 基础设施，请查看我们的[技术文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=the-latest-in-kubernetes-monitoring-new-features-to-track-persistent-storage-simplify-alerting-and-more&plcmt=in-text#start-with-high-level-snapshot)。

## 用 Helm chart 2.0 简化数据采集

[Kubernetes Monitoring Helm chart](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/configuration/helm-chart-config/helm-chart/?pg=blog&plcmt=body-txt) 让你轻松从 Kubernetes 集群采集指标、日志、Trace 与 profile 等遥测数据。为此，该 Helm chart 使用 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt)，以及 Node Exporter、OpenCost、Kepler 等开源工具。

今年一月，我们[宣布 Kubernetes Monitoring Helm chart 2.0 版](https://grafana.com/blog/2025/01/23/kubernetes-monitoring-helm-chart-2.0-a-simpler-more-predictable-experience/?pg=the-latest-in-kubernetes-monitoring-new-features-to-track-persistent-storage-simplify-alerting-and-more&plcmt=in-text)，目标是让你的配置更简单、更可预测。要点包括：

- **以用户为中心的特性设计**：在 2.0 版中，你不必了解底层可观测性技术，只需说明你想观测什么。每种采集遥测数据的方式都被重组为各自的 feature。
- **多个目的地**：你现在可以为遥测数据定义任意多个目的地——例如把指标发往多个端点，或把 Trace 转发到两个不同目标。
- **内置集成**：某些服务集成——包括 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt)、[Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt)、[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)、[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 与 [MySQL](https://www.mysql.com/)——现已内置于该 Helm chart。这意味着你可以享受预定义的 Alloy 配置、便捷升级，以及特性间的兼容性。我们计划未来加入更多集成，敬请期待！
- **与 Fleet Management 完全兼容**：借助 Kubernetes Monitoring Helm chart 2.0 版，把你的 Alloy 实例加入远程管理的 collector fleet 变得很简单。

准备好迁移到 2.0 版了吗？看看这份实用的[迁移指南](https://github.com/grafana/k8s-monitoring-helm/blob/main/charts/k8s-monitoring/docs/Migration.md)。

## 更强的成本控制

随着 Kubernetes fleet 规模扩大，云成本可能迅速上升——这就是我们把成本管理做成整个 Kubernetes Monitoring 方案重要组成部分的原因。

去年我们通过新的 [Cost Overview](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/manage-costs/?pg=the-latest-in-kubernetes-monitoring-new-features-to-track-persistent-storage-simplify-alerting-and-more&plcmt=in-text#cost-overview) 标签页扩展了这些能力，它提供总计算成本、每 pod 平均成本与平均 pod 数量的 90 天视图。这 90 天包含过去 30 天，以及该窗口之前 30 天与之后 30 天。

你还可以看到所用各云服务商在所选时间范围内的成本、所有服务商的总成本、空闲 CPU 核数的 30 天预测成本，以及未被申领的持久卷占比。

![](https://grafana.com/media/blog/2025/03/k8s-monitoring-updates/k8s-monitoring-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

想了解这项能力以及 Kubernetes Monitoring 中其他成本管理特性，请参考我们的[技术文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/manage-costs/?pg=the-latest-in-kubernetes-monitoring-new-features-to-track-persistent-storage-simplify-alerting-and-more&plcmt=in-text)。

## 今天就上手 Kubernetes Monitoring

借助 Grafana Cloud 中的 Kubernetes Monitoring，你可以对 Kubernetes 集群做可视化与告警，以定位根因、优化资源使用并降低成本。想了解更多，以及获取如何配置 Kubernetes Monitoring 的指引，请查看我们的[技术文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/?pg=blog&plcmt=body-txt)。

你也可以在[《Grafana Cloud 新特性》文档](https://grafana.com/docs/grafana-cloud/whats-new/?tags=Kubernetes%2BMonitoring&pg=the-latest-in-kubernetes-monitoring-new-features-to-track-persistent-storage-simplify-alerting-and-more&plcmt=in-text)中跟进 Kubernetes Monitoring 的所有最新特性。

下图示意 Kubernetes Monitoring 的数据采集与消费路径：

```
   Kubernetes 集群                                  Grafana Cloud
 ┌──────────────────────────────┐              ┌───────────────────────────┐
 │ K8s API（对象、状态、事件）  │              │ Kubernetes Monitoring 应用│
 │ Node Exporter（节点资源）    │   Alloy      │  ├ Overview / 搜索        │
 │ OpenCost（成本）             │─────────────▶│  ├ PV / PVC 存储视图      │
 │ Kepler（能耗）               │  远端采集    │  ├ 已删除对象查找         │
 └──────────────────────────────┘              │  └ panel 内快捷建告警     │
                                               └───────────────────────────┘
                                                          │
                    Fleet Management ◀────────────────────┘
                    远程下发配置与流水线
```

注意"panel 内建告警"这一环：它把"看到异常"和"为异常设告警"这两件事压缩到一次点击，正是让可观测性真正闭环的关键设计。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、Dashboard 等等最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的付费方案。[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 此外，Grafana 的 pod 详情页会把 PVC 关联到其所配置的卷，并提供 13 个月的数据保留，以支持跨云与本地环境的取证分析
- 以用户为中心的特性设计：在 2.0 版中，你不必了解底层可观测性技术，只需说明你想观测什么。每种采集遥测数据的方式都被重组为各自的 feature
- 准备好迁移到 2.0 版了吗？

**行文脉络**

- 更深入地洞察持久卷
- 用 Fleet Management 实现规模化可观测性
- 更简单的告警创建
- 无缝导航 + 精简故障排查
- 用 Helm chart 2.0 简化数据采集
- 更强的成本控制
- 今天就上手 Kubernetes Monitoring

*（本段由正文结构与核心要点自动整理。）*

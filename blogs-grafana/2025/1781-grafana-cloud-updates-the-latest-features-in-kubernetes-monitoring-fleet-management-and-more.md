# Grafana Cloud 更新：Kubernetes Monitoring、Fleet Management 等最新特性

> 原文标题：Grafana Cloud updates: The latest features in Kubernetes Monitoring, Fleet Management, and more
> 原文链接：https://grafana.com/blog/grafana-cloud-updates-the-latest-features-in-kubernetes-monitoring-fleet-management-and-more/
> 发布日期：2025-06-26

---


## 核心要点

- 在各可观测性工具之间提供更简单、更一致的体验
- 在此基础上，它生成定制化建议来丢弃未使用的遥测，让你降低可观测性成本并专注于真正重要的信号
- Grafana Cloud 中的 Kubernetes Monitoring 方案让你可视化并告警 Kubernetes 集群，从而定位根因、优化资源使用并降低成本
- 本月我们新增了一些特性，简化导航与故障排查
- CPU 标签页则在容器页以上的每个详情页提供有洞察力的面板，用于更快排查故障与更好的资源规划

## 导读

我们持续在 Grafana Cloud 中推出有用的更新和有趣的特性。Grafana Cloud 是我们基于开源 Grafana LGTM Stack 打造的全托管可观测性平台（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 用于日志、[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 用于可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 用于 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 用于指标）。（全文分 8 个小节展开。）

---

万一你错过了，下面是本月 Grafana Cloud 最新最棒更新的月度汇总。你也可以在[《Grafana Cloud 新特性》文档](https://grafana.com/docs/grafana-cloud/whats-new/?pg=blog&plcmt=body-txt)中读到我们为 Grafana Cloud 添加的全部特性。

如果你还不是 Grafana Cloud 用户，[今天就注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个账号！通过我们慷慨的 Cloud Free 套餐，你可以免费试用这些特性（以及更多）。

## Kubernetes Monitoring 的更深洞察

Grafana Cloud 中的 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt/) 方案让你可视化并告警 Kubernetes 集群，从而定位根因、优化资源使用并降低成本。本月我们新增了一些特性，简化导航与故障排查。

### 快速找到日志、事件与非标准工作负载

在任意详情页，点击 **Logs & Events** 标签即可轻松找到该 Kubernetes 对象的日志与事件。你可以按多个维度过滤，包括：

- 时间段
- 组件
- 云区域
- 错误级别

此外，你现在可以在 Workloads 主页面使用过滤条件快速找到[非标准工作负载](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=grafana-cloud-updates-the-latest-features-in-kubernetes-monitoring-fleet-management-and-more&plcmt=in-text#discover-non-standard-workloads)。这些非标准工作负载的过滤项包括：

- Argo Rollouts
- Strimzi Pod sets
- 非托管（或静态）Pod
- CronJobs
- 裸 Pod（Bare Pods）

### 用 Memory 与 CPU 标签页更快排查

在 Kubernetes Monitoring 的任意详情页，你都能看到 CPU 与内存使用情况的概览。现在你还可以点击 **Memory** 或 **CPU** 标签页，查看更多关联的使用信息。

Memory 标签页及其面板在容器层级以上的任意详情页都可用。现在你可以把内存使用与其它相关数据点并排查看，以理解——例如——哪些工作负载对该 namespace 的内存占用贡献最大。

CPU 标签页则在容器页以上的每个详情页提供有洞察力的面板，用于更快排查故障与更好的资源规划。借助利用率效率图表与 CPU 分布分析，你可以从集群到 Pod 获得更深的可见性。

例如，你可以用 CPU 标签页获得容量规划洞察以优化性能。

想进一步了解 CPU 与 Memory 标签页，请见我们的 [Kubernetes Monitoring 文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=blog&plcmt=body-txt/#cpu-and-memory-tabs)。

## Grafana Fleet Management 的新特性

在 [Grafana Fleet Management](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/?pg=blog&plcmt=body-txt)（一项让你大规模管理 collector 部署的 Grafana Cloud 方案）中，我们推出了与恢复和复用 pipeline 相关的几项新特性。

### 恢复 pipeline 版本

Fleet Management 的 [pipeline 历史](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/manage-fleet/pipelines/view-pipeline-history/?pg=grafana-cloud-updates-the-latest-features-in-kubernetes-monitoring-fleet-management-and-more&plcmt=in-text)功能现在提供了恢复既有配置 pipeline 版本的选项。在 **History details** 页面选择一个版本，点击 **Restore**。

它的行为如下：

- 恢复 pipeline 版本会覆盖当前 pipeline 的配置。
- 被恢复的 pipeline 会继承被它覆盖的那个 pipeline 的 Active 或 Inactive 状态。
- 恢复某个 pipeline 版本时，其匹配的 attributes 也可一并恢复，或者可以保留被覆盖 pipeline 的匹配 attributes。

### 可复用的 pipeline 组件

Grafana Fleet Management 中的 pipeline 现在可以利用 [Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt) 的 `export` block，把它们的组件共享给其它 pipeline。

借助 [pipeline export injection](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/set-up/configuration-pipelines/pipeline-export-injection/?pg=grafana-cloud-updates-the-latest-features-in-kubernetes-monitoring-fleet-management-and-more&plcmt=in-text)，你可以把一个配置 pipeline 中的组件导出，并用语法 `argument.pipeline_exports.value["PIPELINE_NAME"]["EXPORT_NAME"]` 注入到另一个 pipeline。这个强大的特性让你能创建动态配置，适配每个 pipeline 导出的值，从而实现灵活、可复用的 pipeline 配置。

更多内容见我们的 [Fleet Management 技术文档](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/manage-fleet/pipelines/view-pipeline-history/?pg=blog&plcmt=body-txt)。

## Synthetic Monitoring 中的 RBAC

[Grafana Cloud Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=blog&plcmt=body-txt) 中的 RBAC 现已正式可用。它让你微调访问与权限，从而对谁能访问特定特性有更强控制。你可以为用户与团队分配不同角色与权限，确保合适的人拥有合适的访问权。

这让你管理监控工作流更安全、更灵活。

想了解在 Synthetic Monitoring 中如何分配角色，请查看我们的[文档](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/access-control/assign-rbac-roles/?pg=blog&plcmt=body-txt)。

## Adaptive Logs 的早期检测模式

[Adaptive Logs](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-logs//?pg=blog&plcmt=body-txt) 是一项 Grafana Cloud 特性，它用 AI/ML 技术大规模分析可观测性数据，识别常见的摄入日志模式。在此基础上，它生成定制化建议来丢弃未使用的遥测，让你降低可观测性成本并专注于真正重要的信号。

本月我们在 Adaptive Logs 中推出了一个新特性，让你可以过滤早期检测模式，从而快速识别并移除摄入尖峰。这个早期检测工具现已正式可用，它能让你主动确保只有最有价值的遥测被发送到 Grafana Cloud。

要查看早期检测模式，请使用 **Show early detection patterns** 开关。该开关还会显示可用早期模式的数量。更多内容见我们的 [Adaptive Logs 文档](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-logs/manage-recommendations/?pg=grafana-cloud-updates-the-latest-features-in-kubernetes-monitoring-fleet-management-and-more&plcmt=in-text#view-early-detection-patterns)。

## Grafana SLO Reports

[Grafana SLO](https://grafana.com/products/cloud/slo/?pg=blog&plcmt=body-txt)——一个让你在 Grafana Cloud 中轻松创建、管理和扩展服务等级目标（SLO）、SLO dashboard 与错误预算告警的应用——新增了一个强大特性：按周或按月对多个 SLO 出具报告。

你可以用这些新的 SLO Reports 来做：

- 把多个 SLO 汇总成一份易读的单一报告
- 查看单个与合并的 SLI（Service Level Indicator）指标
- 理解每个 SLO 对整体 SLI 表现的加权贡献

SLO Reports 让监控长期趋势、与相关方分享洞察、以及跨高影响服务排序可靠性工作都更容易。

想了解更多并今天就创建你的报告，请查看我们的[技术文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/slo/reports/?pg=grafana-cloud-updates-the-latest-features-in-kubernetes-monitoring-fleet-management-and-more&plcmt=in-text)。

## Grafana IRM 移动应用中的联系人同步

借助 [Grafana IRM 移动应用](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/use/irm-mobile-app/?pg=grafana-cloud-updates-the-latest-features-in-kubernetes-monitoring-fleet-management-and-more&plcmt=in-text)，你可以把 Grafana IRM 使用的电话号码同步到手机的通讯录。这让识别 IRM 来电更容易，并可选择允许它们对紧急告警覆盖勿扰（DnD）或静音模式。

想进一步了解这个新特性，请见我们的[技术文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/manage/notifications/phone-and-sms/?pg=grafana-cloud-updates-the-latest-features-in-kubernetes-monitoring-fleet-management-and-more&plcmt=in-text#sync-irm-phone-numbers-to-your-contacts)。

## 通过 Observability 菜单精简导航

我们更新了 Grafana Cloud 的主导航，把所有可观测性工具集中到一个名为 **Observability** 的菜单下。你现在会看到 [Grafana Cloud Application Observability](https://grafana.com/products/cloud/application-observability/?pg=blog&plcmt=body-txt)、[Frontend Observability](https://grafana.com/products/cloud/frontend-observability-for-real-user-monitoring/?pg=blog&plcmt=body-txt)、[Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)、[Cloud Provider Observability](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/?pg=blog&plcmt=body-txt) 等集中在一处。

这一变化是我们努力方向的一部分：

- 在各可观测性工具之间提供更简单、更一致的体验
- 更快访问相关信号与工作流
- 为更深入、语境感知的故障排查打下基础

敬请期待——后续还会有更多改进。

## Enterprise 数据源新成员：LogicMonitor

LogicMonitor Devices 数据源插件让你能查询并可视化 `Device Instance Data`，并直接在 Grafana Cloud 中列出 `Devices`、`Datasources` 和 `Instances`。

想了解如何使用与安装 LogicMonitor 数据源，请见我们的[文档](https://grafana.com/docs/plugins/grafana-logicmonitor-datasource/latest/?pg=grafana-cloud-updates-the-latest-features-in-kubernetes-monitoring-fleet-management-and-more&plcmt=in-text)。想总体上了解我们的 Enterprise 数据源，请参考[这份指南](https://grafana.com/blog/2024/05/13/grafana-enterprise-data-source-plugins-a-brief-guide-to-what-they-are-and-how-to-get-started/?pg=grafana-cloud-updates-the-latest-features-in-kubernetes-monitoring-fleet-management-and-more&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手事件响应与管理最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&redirectPath=irm&plcmt=in-text)！*

---

下图汇总本月六项更新的作用点：

```
                    ┌──────────────────────────────────────────────┐
                    │            Grafana Cloud 控制台              │
                    └──┬────────┬────────┬────────┬────────┬───────┘
                       │        │        │        │        │
        ┌──────────────┘        │        │        │        └──────────────┐
        ▼                       ▼        ▼        ▼                       ▼
 ┌──────────────┐  ┌──────────────┐ ┌────────┐ ┌──────────────┐  ┌──────────────┐
 │ Kubernetes   │  │ Fleet        │ │Synthetic│ │Adaptive Logs │  │ SLO Reports  │
 │ Monitoring   │  │ Management   │ │Monitoring│ │              │  │              │
 ├──────────────┤  ├──────────────┤ ├────────┤ ├──────────────┤  ├──────────────┤
 │ + Logs &     │  │ + 版本恢复    │ │ + RBAC │ │ + 早期检测    │  │ + 多 SLO 汇总 │
 │   Events 标签 │  │ + pipeline   │ │  正式   │ │   模式（GA）  │  │ + 加权贡献    │
 │ + Memory/CPU │  │   export 注入│ │  可用   │ │              │  │ + 周/月报告   │
 │   标签页      │  │              │ │        │ │              │  │              │
 │ + 非标准负载  │  │              │ │        │ │              │  │              │
 │   过滤器      │  │              │ │        │ │              │  │              │
 └──────────────┘  └──────────────┘ └────────┘ └──────────────┘  └──────────────┘
     排查更快        配置可复用      权限更细      成本更省          汇报更容易
```

> 💡 **译注**：**非标准工作负载**这个分类值得记住：Kubernetes 原生的 Deployment/StatefulSet/DaemonSet 之外，Argo Rollouts（渐进式发布）、Strimzi Pod sets（Kafka Operator 管理）、裸 Pod、CronJob 等都不是"标准"工作负载类型。它们的共同问题是**监控工具按 owner reference 归类时常常漏掉它们**，于是在 Workloads 视图里凭空消失——但它们照样吃 CPU 和内存。能把它们显式过滤出来，是排查"资源到底被谁吃了"的关键一步。

> 💡 **译注**：Fleet Management 的 `export` block 机制本质上是在配置层面实现了**模块化**。Alloy 允许把一组组件（如某个 exporter + 若干 processor）声明为可导出的模块，其它 pipeline 引用它而不是复制它。收益是修改一处、全部生效；代价是 pipeline 之间产生了隐式依赖，所以在生产上要配合 pipeline 历史 + 版本恢复来管控变更风险——这两项特性出现在同一次更新里不是巧合。

> 💡 **译注**：**SLO Reports 的"加权贡献"**是它真正的价值点。多个 SLO 各自有独立的 SLI（成功率、延迟达标率……），把它们放进一份报告时，简单的数值平均是错的——不同 SLO 的请求量差几个数量级。加权贡献告诉你："整体可用性掉 0.3%，其中 0.25% 来自支付链路"，这才是给管理层看的结论。

> 💡 **译注**：Adaptive Logs 的"**早期检测模式**"是在解决一个时间差问题：常规的用量分析基于已积累的历史，往往要等某个日志模式跑了一两周才建议你丢弃它；而摄入尖峰是突发式的（某次发版打开了 debug 日志），等建议生成时账单已经产生了。早期检测模式专门针对"刚冒头、还没形成稳定基线"的模式，用于**抢在账单形成之前**处理。

> 💡 **译注**：把 Application Observability、Frontend Observability、Kubernetes Monitoring、Cloud Provider Observability 收到一个 **Observability** 菜单下，看似只是导航调整，实际是在做**产品线收敛**：这几项此前是并列的独立"应用"，各有自己的入口与心智模型；归到一起意味着 Grafana 想让用户把它们理解为一个整体的可观测性工作台的不同切面。

---

## 总结

**关键结论**

- 在各可观测性工具之间提供更简单、更一致的体验
- 在此基础上，它生成定制化建议来丢弃未使用的遥测，让你降低可观测性成本并专注于真正重要的信号
- Grafana Cloud 中的 Kubernetes Monitoring 方案让你可视化并告警 Kubernetes 集群，从而定位根因、优化资源使用并降低成本

**行文脉络**

- Kubernetes Monitoring 的更深洞察
- Grafana Fleet Management 的新特性
- Synthetic Monitoring 中的 RBAC
- Adaptive Logs 的早期检测模式
- Grafana SLO Reports
- Grafana IRM 移动应用中的联系人同步
- 通过 Observability 菜单精简导航
- Enterprise 数据源新成员：LogicMonitor

*（本段由正文结构与核心要点自动整理。）*

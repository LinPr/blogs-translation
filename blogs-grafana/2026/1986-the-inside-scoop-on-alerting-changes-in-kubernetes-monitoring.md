# Kubernetes Monitoring 告警变化的内部解读

> 原文标题：The inside scoop on alerting changes in Kubernetes Monitoring
> 原文链接：https://grafana.com/blog/the-inside-scoop-on-alerting-changes-in-kubernetes-monitoring/
> 发布日期：2026-05-27

---


## 核心要点

- 1. 兼容 Prometheus 的后端（由 Mimir 驱动）
- 2. Grafana 内置的告警引擎
- 1. 从 integrations-kubernetes namespace 导出规则 YAML
- 2. 通过 API 或 mimirtool 把它重新 POST 到目标 namespace（例如 integrations-kubernetes-custom）
- 3. 只有在你确认 Grafana 管理的告警可用之后，才删除 integrations-kubernetes 中的原始规则

## 导读

Grafana Cloud 中的 [Kubernetes Monitoring](https://grafana.com/products/cloud/kubernetes/?pg=the-inside-scoop-on-alerting-changes-in-kubernetes-monitoring&plcmt=in-text) 开箱即带预配置的告警规则，会在出现 CPU 节流、pod 崩溃循环、节点离线等问题时通知你。这些规则在你设置该 app 时自动安装，并立即开始评估。（全文分 5 个小节展开。）

---

但如果你最近重装了 Kubernetes Monitoring app、结果告警通知不再到达或看起来不一样了——你并不孤单。本文解释变了什么、为什么会这样，以及该怎么处理。

## 你的 Grafana Cloud stack 有两套告警系统

最令人意外的一点是：每个 Grafana Cloud stack 都有**两套独立**的系统可以评估告警规则并发送通知：

1. **兼容 Prometheus 的后端**（由 Mimir 驱动）。这个后端可以存储告警规则、针对流入的 metrics 评估它们，并通过自己内置的 Alertmanager 路由通知。以这种方式管理的告警称为**数据源管理的告警（data source-managed alerts）**。Grafana 只负责显示这些告警，评估与发送通知由数据源负责。
2. **Grafana 内置的告警引擎。** 这是 Grafana Cloud 自身内置的告警系统。以这种方式管理的告警称为 **Grafana 管理的告警规则（Grafana-managed alerting）**。Grafana 负责评估规则、决定何时触发，并通过自己的 contact point 与 notification policy 路由通知。

两套完全托管的系统都活在你的 Grafana Cloud stack 里，但各有一套 contact point、一套 notification policy 与一套路由配置。在一套系统里配好的 Slack webhook，在另一套里不可用。

可以把它想成同一栋楼里的两个独立收发室。寄给其中一个的邮件不会送到另一个。

### 转向 Grafana 管理的告警

Grafana Cloud 正在收敛到以 Grafana 管理的告警作为唯一告警平台。正如[数据源管理告警规则文档](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-data-source-managed-rule/?pg=the-inside-scoop-on-alerting-changes-in-kubernetes-monitoring&plcmt=in-text)所述，Grafana 管理的告警[支持数据源管理告警不具备的功能](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-data-source-managed-rule/?pg=the-inside-scoop-on-alerting-changes-in-kubernetes-monitoring&plcmt=in-text)，包括多数据源规则、基于表达式的转换、no-data 与 error 状态处理、RBAC、告警状态历史以及 Terraform provisioning。

我们理解这两套系统共存的过渡期可能带来一些困惑。但本着透明的精神，我们希望方向是清楚的：Grafana 管理的告警是未来。如果你还没做，现在正是把通知配置迁移到 Grafana 内置 Alertmanager 的好时机。

## 这对 Kubernetes Monitoring 有什么影响

当你安装 Kubernetes Monitoring 时，该 app 会配置一组随包的告警规则。其中包括 `CPUThrottlingHigh`、`KubePodCrashLooping`、`KubeNodeNotReady` 等数十条规则。

一些**较老的 Grafana Cloud stack**（已存在一段时间）会把这些规则配置为数据源管理的告警。由 Prometheus 后端评估它们，其 Alertmanager 处理通知路由。

在**较新的 stack** 上，或重装之后，这些规则会被配置为 Grafana 管理的告警。由 Grafana Cloud 内置的告警引擎评估它们，由 Grafana Cloud 自己的 notification policy 处理路由。

### Update 按钮 vs. 重装

Kubernetes Monitoring 在 **Cluster configuration** tab 上有一个 **Update** 按钮。当有新版本的告警规则可用时，你点击 **Update**，会有对话框准确说明将要改变什么。

如果你改为**卸载再重装** app，你就完全绕过了那个对话框。Kubernetes Monitoring 会用当前默认值（即 Grafana 管理的告警）从零重新配置。你的告警规则悄无声息地从一套告警系统搬到了另一套，而你没有任何警告。

### 什么会坏

如果你原来的告警是数据源管理的、并且你在托管 Alertmanager 中配置了 contact point 与 notification policy，那么重装意味着：

- 你的告警规则现在通过 Grafana Cloud 内置的 Alertmanager 触发。
- 你在托管 Alertmanager 中配置的 contact point 不再生效。
- 通知可能完全不再到达，或以不同格式、经由 Grafana Cloud 的默认 contact point 到达。
- 告警通知中的链接可能指向与之前不同的 UI。

告警仍在触发。只是它们不再去你当初设置它们要去的地方。

## 如何判断你的告警用的是哪套系统

在 Grafana Cloud 中，进入 **Alerting** > **Alert rules**，寻找 `integrations-kubernetes` namespace。Alerting UI 会按来源对规则分组。列在你的 Prometheus 数据源下（例如 `grafanacloud-<your-stack>-prom`）的规则是数据源管理的。列在 **Grafana** 下的规则是 Grafana 管理的。你可以在 [Grafana Play](https://play.grafana.org/alerting/list) 里看到这些告警规则长什么样。

## 如果你的通知停止工作该怎么办

### 重新配置通知路由

如果你执行了卸载加重装，你必须在 Grafana 内置 Alertmanager 中设置 contact point 与 notification policy。托管 Alertmanager 中任何已有的数据源管理配置都不会自动迁移过来。

关于配置 contact point 的指引，请参阅我们的[配置 contact point 文档](https://grafana.com/docs/grafana/latest/alerting/configure-notifications/manage-contact-points/?pg=the-inside-scoop-on-alerting-changes-in-kubernetes-monitoring&plcmt=in-text)。关于 notification policy，请参阅我们的[配置 notification policy 文档](https://grafana.com/docs/grafana/latest/alerting/configure-notifications/create-notification-policy/?pg=the-inside-scoop-on-alerting-changes-in-kubernetes-monitoring&plcmt=in-text)。

### 导入工具在这里不适用

Grafana 提供了一个[导入工具](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/alerting-migration/?pg=the-inside-scoop-on-alerting-changes-in-kubernetes-monitoring&plcmt=in-text)，用于把数据源管理的规则转换为 Grafana 管理的规则。然而，该工具**明确排除**了由 Kubernetes Monitoring 这类 app 创建的规则：

带 `__grafana_origin` label 的规则不包含在规则导入中。这些规则通常由 Kubernetes Monitoring、[Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=the-inside-scoop-on-alerting-changes-in-kubernetes-monitoring&plcmt=in-text) 以及其它 Grafana plugin 创建。

这意味着你不能用导入工具迁移 Kubernetes Monitoring 随包的告警规则。这些规则由 app 自身控制。当你重装时，app 会以当前格式（即 Grafana 管理的告警）重新配置它们。

## 最佳实践

以下是一些防止告警规则出问题的实践。

**用 [Update 按钮](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/configuration/upgrade-k8s/?pg=the-inside-scoop-on-alerting-changes-in-kubernetes-monitoring&plcmt=in-text)，不要卸载重装。** **Cluster configuration** tab 上的 Update 按钮是受支持的升级路径。只有在 Update 按钮失败时才把卸载重装作为最后一着，并且要做好事后重配通知路由的准备。

**升级前备份自定义告警规则。** Kubernetes Monitoring 的告警规则位于 `integrations-kubernetes` 告警 namespace 下。当 app 升级时，这个 namespace 会被删除并重建。你在该 namespace 下添加的任何自定义规则都会被移除。升级前把自定义规则移到别的 namespace。

推荐的做法是：

- **先搬，后删**：搬移操作会刻意保留原数据源管理的规则不动。
- **删除之前先验证**：确认 Grafana 管理版本的告警评估正确、触发行为符合预期。
- **避免重复告警**：确信 Grafana 管理的规则可用之后，再删除数据源管理的那个，以防双重触发。

搬移数据源管理的规则：

1. 从 `integrations-kubernetes` namespace 导出规则 YAML。
2. 通过 API 或 mimirtool 把它重新 POST 到目标 namespace（例如 `integrations-kubernetes-custom`）。
3. 只有在你确认 Grafana 管理的告警可用之后，才删除 `integrations-kubernetes` 中的原始规则。

**任何变更之后都检查 Metrics status tab。** 在重装、升级或改动告警配置之后，进入 Kubernetes Monitoring 的 **Configuration** > **Metrics status**，验证数据是否按预期流动。

如果 workload 数据缺失，可能 recording rule 没有安装。请参阅文档中关于 [workload 数据缺失](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/configuration/troubleshooting/?pg=the-inside-scoop-on-alerting-changes-in-kubernetes-monitoring&plcmt=in-text#workload-data-missing) 的章节。

**未来请在 Grafana Cloud 内置 Alertmanager 中设置通知。** 针对预配置 Prometheus 与 Loki 数据源的[数据源管理告警](https://grafana.com/whats-new/2026-04-09-data-source-managed-alerts-deprecation/?pg=the-inside-scoop-on-alerting-changes-in-kubernetes-monitoring&plcmt=in-text)自 2026 年 4 月起已在 Grafana Cloud 中废弃。新 stack 完全不配置数据源管理告警。请在 Grafana Cloud 内置告警系统中配置通知，以确保你走在前进的道路上。

下图示意两套告警系统的并存关系与重装后的"静默搬家"：

```
   旧 stack（历史上配置为数据源管理）
   ┌──────────────────────────┐        ┌────────────────────────────┐
   │ Prometheus/Mimir 后端    │        │ Grafana 内置告警引擎       │
   │ 存储 + 评估规则          │        │ contact points             │
   │ 内置 Alertmanager ───────┼───┐    │ notification policies      │
   │  → Slack / PagerDuty     │   │    │                            │
   └──────────────────────────┘   │    └────────────────────────────┘
        ▲ 你在"1 号收发室"配的路由 │         ▲ 重装后规则搬到这里
        │                          │         │ 但"2 号收发室"没有你的路由
        └──────────────────────────┘         └─▶ 通知静默丢失/默认格式

   触发点：Uninstall + Reinstall（绕过 Update 对话框）
           → app 按当前默认重新配置 = Grafana 管理
           → 规则仍会触发，但"寄错收发室"

   迁移工具不适用：带 __grafana_origin 的规则被导入工具排除
```

> 💡 **译注**：这个坑的机制值得完整记住。**两套告警系统各有独立的 contact point 与 notification policy**，但"规则在哪套系统里"对用户几乎是不可见的——你在 UI 上看到告警列表是同一个页面，只是分组在不同来源下。重装 app 会把规则从数据源管理搬到 Grafana 管理，看起来只是规则"重新配置了"，实际后果是**通知路由整体失效**：规则照样评估、照样触发，但通知去了一个新的、你从没配过的收发室。这解释了为什么这类问题的症状特别迷惑——"告警没停，只是收不到"。文中那个"两个收发室"的类比很精准。三个可操作的要点：其一，**只用 Update 按钮升级**，因为只有它会弹对话框告诉你规则会从哪套搬到哪套；其二，升级前把自定义规则搬出 `integrations-kubernetes` namespace，因为这个 namespace 在升级时会被**整体删除重建**——这条最容易被忽略，自定义规则就这么没了；其三，迁移工具救不了你，因为带 `__grafana_origin` 的规则被显式排除在导入之外，这些规则归 app 所有，你无法用工具搬。最后那条"先搬后删、先验证再删"的顺序也有讲究：两套规则同时存在会**双重触发**，但先删旧的又可能直接断掉通知，所以正确顺序是先复制到新 namespace、确认新规则能正常评估触发、再删旧的。

---

## 总结

**关键结论**

- 1. 兼容 Prometheus 的后端（由 Mimir 驱动）
- 2. Grafana 内置的告警引擎
- 1. 从 integrations-kubernetes namespace 导出规则 YAML

**行文脉络**

- 你的 Grafana Cloud stack 有两套告警系统
- 这对 Kubernetes Monitoring 有什么影响
- 如何判断你的告警用的是哪套系统
- 如果你的通知停止工作该怎么办
- 最佳实践

*（本段由正文结构与核心要点自动整理。）*

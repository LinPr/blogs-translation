# 如何把已有的 Grafana 仪表盘与告警迁移进 Grafana Cloud 的 Kubernetes Monitoring

> 原文标题：How to migrate existing Grafana dashboards and alerts into Kubernetes Monitoring in Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-migrate-existing-grafana-dashboards-and-alerts-into-kubernetes-monitoring-in-grafana-cloud/
> 发布日期：2023-03-18

---

## 核心要点

- 迁移告警靠的是「改命名空间」这一招：把告警规则挪进 `integrations-kubernetes`，Kubernetes Monitoring 就会接管展示与告警视图。
- 告警组只能落到三个规范组之一：`kubernetes-resources`、`kubernetes-apps`、`kubernetes-system`。
- 迁移仪表盘靠的是「打标签」：给 dashboard 加上 `kubernetes–integration`（全小写、无空格），它会出现在解决方案的 Dashboards 列表里。
- 只有 Grafana Mimir / Loki 类型的告警规则可以迁移，其他数据源类型的告警不适用。
- 全程需要 **Admin** 权限；操作本身是可逆的编辑，不需要重建告警或重画仪表盘。

## 导读

Grafana Cloud 的 Kubernetes Monitoring 自带成套的预置仪表盘，但真实团队手里往往已经攒了多年的自定义仪表盘和告警规则——它们是按自己的业务方式长出来的，不能说丢就丢。这篇文章给出三条操作路径，让「预置的」和「自建的」待在同一个屋檐下：告警改命名空间、仪表盘加标签，两者都不需要从零重建。读完你会知道每一步点哪里，以及为什么必须额外打一个 `Custom K8s` 标签来保命。

---

Grafana Cloud 里的 Kubernetes Monitoring 已经是一把可观测性瑞士军刀：你可以在同一个托管平台上监控 [Kubernetes 集群性能](https://grafana.com/blog/2022/07/13/introducing-kubernetes-monitoring-in-grafana-cloud/)、[节点](https://grafana.com/blog/2022/10/25/how-to-monitor-the-health-and-resource-usage-of-kubernetes-nodes-in-grafana-cloud/)、[Pod 日志](https://grafana.com/blog/2022/07/26/introducing-instant-kubernetes-logging-with-kubernetes-monitoring-in-grafana-cloud/)、[资源利用率](https://grafana.com/blog/2023/03/03/how-to-optimize-resource-utilization-with-kubernetes-monitoring-for-grafana-cloud/)，以及整体基础设施健康状况，并且自带预置的 Grafana 仪表盘，把你需要的重要遥测数据都画出来。

听起来都很美好……**但**，如果你已经有了针对自己集群和业务方式定制的 Grafana 仪表盘和告警呢？

这组三份指南会告诉你怎么把**新的**和**已有的** Grafana 仪表盘与告警统一到 [Grafana Cloud](https://grafana.com/products/cloud/) 中的 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/) 解决方案里。这样你就有了一个专门的地方来监控整个 Kubernetes 集群，不用再来回切标签页、也不会再搞混——基础设施监控收敛到一个视图里。

最终，无论你是刚上手 Kubernetes，还是想把多年的积累整合进我们的方案，你都能享受到我们持续为 Kubernetes Monitoring 推出的新能力，同时保留引入自有内容的灵活性。

*注意：执行本文中的步骤需要 Admin 权限。更多信息请阅读我们[关于 Grafana 中基于角色的访问控制（RBAC）的博客](https://grafana.com/blog/2022/06/27/new-in-grafana-9-role-based-access-control-rbac-is-now-ga/)。*

## 把已有的 Kubernetes 告警迁移到 Grafana Cloud

> **问题**：我手上已经有一批 Kubernetes 告警，我想继续在同一个地方使用它们，让整个团队都能看到。

**分步指南：**

1. 在左侧导航栏进入 **Alerts & incidents**（铃铛图标）。

2. 选择 **Alert rules**。

现在你就在告警控制中心了。你唯一要做的事情，是把已有的告警挪到 Kubernetes Monitoring 的命名空间下。

3. 搜索一个 Prometheus 数据源。

4. 找到你想要迁移的告警组，点击 **Edit**：*（注意：只能迁移 Grafana Mimir/Loki 的告警。）*

5. 滚动到 **Namespace and group** 区域，把字段改成：

Namespace：`integrations-kubernetes`

Group：`kubernetes-resources` / `kubernetes-apps` / `kubernetes-system`

改完大致是这样。

6. 点击顶部的 **Save**，你应该会收到一个令人愉快的提示。

7. 现在回到 Kubernetes Monitoring 里的 **Alerting** 标签页。

当当！你会看到这个新的规则组：

一旦它触发，你也能在这里看到：

> **问题**：我想新建告警，并把它们移进 Kubernetes Monitoring。

**分步指南：**

1. 新建一条告警规则。

2. 选择 **Mimir or Loki alert** 类型。

3. 选中你的 Prometheus 数据源。

4. 接着按上面指南里的第 4 到第 7 步操作。

现在你在 Grafana Cloud 里就有了一个观察所有 Kubernetes 告警的单一入口。你的 SRE、开发者和基础设施管理员会在 **Cluster navigation** 里看到正在触发的告警，与你们搭建的其他非 Kubernetes 告警系统彼此隔离。最好的部分是：你完全不需要从头重建这些告警。

### 把已有的 Kubernetes Grafana 仪表盘迁移到 Grafana Cloud

如果你想让 Kubernetes Monitoring 成为基础设施可观测性策略的唯一事实来源，也可以把已有的 Grafana 仪表盘挪过来，或者新建仪表盘，让它们与方案里的预置仪表盘并列显示。

> **问题**：我想把已有的 Kubernetes 仪表盘迁移到 Grafana Cloud 的 Kubernetes Monitoring。

**分步指南：**

1. 找到一个你想迁移的已有仪表盘。

2. 打开它，进入 **Dashboard** 设置。

3. 添加一个标签 `kubernetes–integration`（无空格、全小写），然后点击 **Add**。

4. 点击 **Save**，就完成了。到 Kubernetes Monitoring 页面的 **Dashboards** 里看。

你会看到自己的仪表盘已经被加进列表：

……搞定！现在你有了一个专门的地方，用来监控整个 Kubernetes 集群，可以服务整个组织。

![两条迁移路径：告警改 namespace 与规范组，仪表盘加 kubernetes–integration 标签；规则与面板本身不动，只改变它们的“归属”。](/images/posts/grafana/1140-how-to-migrate-existing-grafana-dashboards-and-alerts-into-kubernetes-monitoring-in-grafana-cloud/01-alert-migration.svg)

> 💡 **译注**：为什么告警是改 namespace、而仪表盘是加 tag？因为两者在 Grafana 里的「归属」机制不同：告警规则天然带 namespace/group 这一层组织维度，Kubernetes Monitoring 直接按命名空间过滤；而 dashboard 没有命名空间概念，只能靠文件夹与 tag 检索。理解这一点，就不会在迁移后疑惑「我的规则去哪了」。

*注意：请务必再补一个类似 `Custom K8s` 的标签，以便追踪你添加到该方案里的自定义内容。这是必要的，因为方案本身时不时需要升级。升级时你不得不把自定义内容从 `Integrations-Kubernetes` 文件夹里移出来、完成升级后再移回去。这个不便很快就会修掉。*

## 进一步了解 Grafana Cloud 中的 Kubernetes Monitoring

通过在 Grafana Cloud 里统一已有仪表盘，你最终构建的是一个贴合自身需求的 Kubernetes 生态，并且因为 Kubernetes Monitoring 方案提供的开箱即用能力而更强大。

想进一步了解 Grafana Cloud 中的 Kubernetes Monitoring，请访问[我们的解决方案页面](https://grafana.com/solutions/kubernetes/)，或按需观看网络研讨会 [Kubernetes Monitoring out-of-the-box with Grafana Cloud](https://grafana.com/go/webinar/kubernetes-monitoring-with-grafana-cloud/)。

*如果你还没用上 Grafana Cloud——上手可观测性最省事的方式——[现在注册即可获得 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user)，包含不限量的 metrics、logs、traces 和用户数，长期保留，以及一个 Enterprise 插件。*

---

## 总结

- **两条迁移路径，各有抓手**：告警改 `integrations-kubernetes` 命名空间与规范组；仪表盘打 `kubernetes–integration` 标签。都不需要重建资产。
- **数据源是硬门槛**：只有 Mimir / Loki 类型的告警能进这套体系，Prometheus 数据源只是作为规则的计算来源。
- **权限先确认**：没有 Admin 权限，Namespace and group 这类设置项你根本看不到，别白折腾。
- **务必加 `Custom K8s` 标签**：Kubernetes Monitoring 升级时需要先把自定义内容移出 `Integrations-Kubernetes` 文件夹，没有标签你根本找不回来。
- **收敛的收益是可发现性**：值班的人在一个视图里同时看到集群健康与自有业务告警，不必在多个系统之间来回跳。

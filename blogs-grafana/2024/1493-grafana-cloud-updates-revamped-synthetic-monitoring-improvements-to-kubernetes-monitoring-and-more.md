# Grafana Cloud 更新：焕新的 Synthetic Monitoring、Kubernetes Monitoring 改进等

> 原文标题：Grafana Cloud updates: revamped Synthetic Monitoring, improvements to Kubernetes Monitoring, and more
> 原文链接：https://grafana.com/blog/grafana-cloud-updates-revamped-synthetic-monitoring-improvements-to-kubernetes-monitoring-and-more/
> 发布日期：2024-05-17

---


## 核心要点

- MultiHTTP 检查（正式可用）：用表单方式定义多步骤测试。表单在底层生成 k6 脚本，因此你无需写代码
- k6 Scripted 检查（公开预览）：给你用 JavaScript 定义工作流测试的能力与灵活性，使用 k6 API 高效编写测试
- 这正是我们焕新 Grafana Cloud Synthetic Monitoring 产品——由 Grafana k6 驱动——的动机
- 你还可以在开发生命周期的其他环节复用这些 k6 脚本，从而不必维护多套测试场景，改善协作与效率
- 扩展测试覆盖范围，提升你对应用的信心

## 导读

我们持续在 Grafana Cloud——由开源 Grafana LGTM Stack（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责指标）驱动的全托管可观测性平台——中发布有用的更新与有趣的功能。（全文分 5 个小节展开。）

---

以防你错过，这里是本月 Grafana Cloud 最新、最棒更新的汇总。你也可以在我们 [Grafana Cloud 新特性文档](https://grafana.com/docs/grafana-cloud/whats-new/?pg=blog&plcmt=body-txt)中了解我们为 Grafana Cloud 添加的所有功能。

如果你还不是 Grafana Cloud 用户……那还在等什么？你可以用我们慷慨的 Cloud Free 方案免费试用这里的任何功能。[今天就注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个账号吧！

## Synthetic Monitoring 增强

我们宣布了 [Synthetic Monitoring 产品的重大更新](https://grafana.com/blog/2024/05/01/grafana-cloud-synthetic-monitoring-all-the-latest-features/?pg=grafana-cloud-updates-revamped-synthetic-monitoring-improvements-to-kubernetes-monitoring-and-more&plcmt=in-text)，帮你从用户视角主动监控 API 与 Web 应用的性能。

传统上，Synthetic Monitoring 使用 Prometheus blackbox exporter 在协议层做测试：HTTP、DNS、TCP、gRPC 与 ICMP（用于 ping 和 traceroute）。这对健康与可用性监控很有效，但同样重要的是突破单一 endpoint，深入复杂事务与关键用户旅程。

这正是我们焕新 [Grafana Cloud Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=grafana-cloud-updates-revamped-synthetic-monitoring-improvements-to-kubernetes-monitoring-and-more&plcmt=in-text) 产品——由 [Grafana k6](https://grafana.com/oss/k6/?pg=grafana-cloud-updates-revamped-synthetic-monitoring-improvements-to-kubernetes-monitoring-and-more&plcmt=in-text) 驱动——的动机。我们新增了两种检查类型，扩展测试覆盖范围，提升你对应用的信心：

- **MultiHTTP 检查（正式可用）**：用表单方式定义多步骤测试。表单在底层生成 k6 脚本，因此你无需写代码。
- **k6 Scripted 检查（公开预览）**：给你用 JavaScript 定义工作流测试的能力与灵活性，使用 k6 API 高效编写测试。

你还可以在开发生命周期的其他环节复用这些 k6 脚本，从而不必维护多套测试场景，改善协作与效率。例如，同一个用于 Synthetic Monitoring 的脚本，可以被开发者在 CI pipeline 中使用，也可以被测试卓越中心（testing center of excellence）用来运行自动化功能测试。

想了解更多，请看我们的 Synthetic Monitoring [发布博客](https://grafana.com/blog/2024/05/01/grafana-cloud-synthetic-monitoring-all-the-latest-features/?pg=grafana-cloud-updates-revamped-synthetic-monitoring-improvements-to-kubernetes-monitoring-and-more&plcmt=in-text)。

## Kubernetes Monitoring：全部最新更新

我们一直在为 [Grafana Cloud 中的 Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 增加新能力，帮你更高效地跟踪与分析 Kubernetes 环境的健康状况。

### 用户体验改进

你现在可以控制 GUI 的自动刷新间隔，也可以关闭自动刷新，直到你准备好手动刷新。这个特性对展示大量数据的大型 Kubernetes 集群尤其有用。

### 从列表项直接访问告警规则

现在可以从集群、namespace、node、pod 或容器列表中的某个列表项跳转到 Alert rules 页面。做法是点击列表项旁边带下划线的告警数字。

### 在 Cardinality 页面管理指标

使用应用内的 Cardinality 页面，可以逐个集群地发现你的 active series 从何而来。这能帮你识别不必要或重复的指标，以及其他潜在的 cardinality 问题。

### 按 pod 类型过滤

你现在可以在 Workloads 列表页按 pod 类型过滤，以找出[静态 pod](https://kubernetes.io/docs/tasks/configure-pod-container/static-pod/) 与[裸/非托管 pod](https://kubernetes.io/docs/concepts/workloads/pods/#using-pods)。

### 发起 Sift 调查

[Sift](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/sift/?pg=grafana-cloud-updates-revamped-synthetic-monitoring-improvements-to-kubernetes-monitoring-and-more&plcmt=in-text) 是由 [Grafana Machine Learning](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/?pg=blog&plcmt=body-txt) 驱动的强大诊断助手，能对你的基础设施遥测数据执行调查。在 Kubernetes Monitoring 中，你现在可以从 pod、cluster、namespace 或 workload 视图点击 **Run Sift investigation** 来发起[事故调查](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/manage/sift/?pg=grafana-cloud-updates-revamped-synthetic-monitoring-improvements-to-kubernetes-monitoring-and-more&plcmt=in-text#sift-checks)。

想进一步了解 Grafana Cloud 中 Kubernetes Monitoring 的所有最新更新，请查阅我们的[技术文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/?pg=grafana-cloud-updates-revamped-synthetic-monitoring-improvements-to-kubernetes-monitoring-and-more&plcmt=in-text)。

## 按团队与服务查看 SLO 表现

Grafana SLO（Service Level Objective）提供了衡量你为用户提供服务质量的一套框架。现在，SLO Performance 页面提供了一个视图，让你能筛选查看你的团队与服务 SLO 的具体表现。这对拥有大量 SLO、希望只看某个逻辑子集的客户尤其有用。要上手，请给你的 SLO 打上 `team_name` 和/或 `service_name` 标签。

想进一步了解 Grafana SLO，请参阅我们的[技术文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/slo/?pg=grafana-cloud-updates-revamped-synthetic-monitoring-improvements-to-kubernetes-monitoring-and-more&plcmt=in-text)。

## 告警规则 provisioning API 的 RBAC

Alerting Provisioning HTTP API 已更新，强制执基于角色的访问控制（RBAC）。在 Grafana Cloud 中，拥有 **Rules Writer** 与 **Set Provisioning status** 角色的用户可以访问该 API，并把访问权限限制在使用特定数据源的告警规则上。

下图示意这次 RBAC 改动后的访问链：

```
  ┌───────────────┐   role: Rules Writer      ┌────────────────────────┐
  │ 用户 / CI 系统│──── + Set Provisioning ──▶│ Alerting Provisioning  │
  └───────────────┘      status              │ HTTP API               │
                                              └───────────┬────────────┘
                                                          ▼
                                          ┌───────────────────────────────┐
                                          │ 仅限特定数据源上的告警规则    │
                                          │ (权限随 Grafana 角色绑定)     │
                                          └───────────────────────────────┘
```

## 新的 Grafana Cloud 集成

- **[Velero](https://grafana.com/solutions/velero/monitor/?pg=grafana-cloud-updates-revamped-synthetic-monitoring-improvements-to-kubernetes-monitoring-and-more&plcmt=in-text)**。你现在可以在 Grafana Cloud 中轻松监控 Velero——一个帮助备份与迁移 Kubernetes 集群资源及持久卷的开源工具。该集成包含 4 条实用告警与 3 个预置仪表盘，覆盖你的备份、快照与集群视图。
- **[OpenLDAP](https://grafana.com/solutions/openldap/monitor/?pg=grafana-cloud-updates-revamped-synthetic-monitoring-improvements-to-kubernetes-monitoring-and-more&plcmt=in-text)**。我们为 Lightweight Directory Access Protocol（LDAP）的开源实现新增了集成，包含 4 条实用告警与 2 个预置仪表盘，帮你监控 OpenLDAP 的指标与日志。
- **更多 Kubernetes 集成**。我们为 [TensorFlow](https://grafana.com/solutions/tensorflow-serving/monitor/?pg=grafana-cloud-updates-revamped-synthetic-monitoring-improvements-to-kubernetes-monitoring-and-more&plcmt=in-text)、[OracleDB](https://grafana.com/solutions/oracle-database/monitor/?pg=grafana-cloud-updates-revamped-synthetic-monitoring-improvements-to-kubernetes-monitoring-and-more&plcmt=in-text)、[Microsoft SQL Server](https://grafana.com/solutions/microsoft-sql-server/monitor/?pg=grafana-cloud-updates-revamped-synthetic-monitoring-improvements-to-kubernetes-monitoring-and-more&plcmt=in-text) 与 [Istio](https://grafana.com/solutions/istio/monitor/?pg=grafana-cloud-updates-revamped-synthetic-monitoring-improvements-to-kubernetes-monitoring-and-more&plcmt=in-text) 集成新增了 Kubernetes 支持。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：Kubernetes 生态里 cardinality（标签基数）问题往往比日志量更致命：一个 `pod` 或 `container` 标签就会随副本数、重启次数线性膨胀出新的时间序列。Grafana Cloud 的 Cardinality 页面按集群拆解 active series 的来源，本质是帮你找出「谁在高基数标签上做聚合」——这也是 Grafana Cloud 的 Adaptive Metrics 要解决的问题。

---

## 总结

**关键结论**

- MultiHTTP 检查（正式可用）：用表单方式定义多步骤测试。表单在底层生成 k6 脚本，因此你无需写代码
- k6 Scripted 检查（公开预览）：给你用 JavaScript 定义工作流测试的能力与灵活性，使用 k6 API 高效编写测试
- 这正是我们焕新 Grafana Cloud Synthetic Monitoring 产品——由 Grafana k6 驱动——的动机

**行文脉络**

- Synthetic Monitoring 增强
- Kubernetes Monitoring：全部最新更新
- 按团队与服务查看 SLO 表现
- 告警规则 provisioning API 的 RBAC
- 新的 Grafana Cloud 集成

*（本段由正文结构与核心要点自动整理。）*

# Kubernetes Monitoring 新功能：成本管理、资源用量监控等

> 原文标题：New in Kubernetes Monitoring: cost management, resource usage monitoring, and more
> 原文链接：https://grafana.com/blog/new-in-kubernetes-monitoring-cost-management-resource-usage-monitoring-and-more/
> 发布日期：2023-11-03

---


## 核心要点

- 的 KubeCon 议程，并到 C18 展位找我们
- %3Aquality(90)%2F&w=3840&q=75)
- 为了帮你管理相关账单，我们最近在 Kubernetes Monitoring 中引入了新的成本监控特性，提供一整套工具来管理和监控你的 Kubernetes 支出
- 它包含一个 overview 标签页，给出成本归因的分解视图；以及一个 savings 标签页，提供可执行的洞察，帮你降低 Kubernetes 基础设施成本
- 机器学习（ML）正日益成为监控工具箱中的有价值工具

## 导读

KubeCon + CloudNativeCon North America 2023 就在眼前，OSS 与云原生社区正热切期待这场将于 11 月 6 日至 9 日在芝加哥举行的盛会。（全文分 5 个小节展开。）

---

对还不了解的人来说，[KubeCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/) 是 Cloud Native Computing Foundation 的旗舰会议，被广泛视为一年一度的聚会 —— 工程师们在这里与异地和线上好友重逢、探索新技术与厂商、紧跟云原生技术的新兴趋势。

一如既往，KubeCon 的核心主题之一是 Kubernetes，我们非常兴奋地分享 Grafana Cloud 中 Kubernetes Monitoring 方案取得的所有激动人心的进展与改进。

我们邀请你[参加由 Grafana Labs 专家主讲的 KubeCon 议程](https://grafana.com/about/events/kubecon/2023/?pg=new-in-kubernetes-monitoring-cost-management-resource-usage-monitoring-and-more&plcmt=in-text)，并到 C18 展位找我们。我们会准备深入的演示、回答你的问题，当然也会送些周边。我们还将展示下文所述 Grafana Cloud 中 Kubernetes Monitoring 的最新特性。

## 用 Grafana Cloud 做 Kubernetes 成本管理

随着 Kubernetes 集群规模扩张，云成本失控并不罕见。为了帮你管理相关账单，我们最近在 Kubernetes Monitoring 中引入了新的成本监控特性，提供一整套工具来管理和监控你的 Kubernetes 支出。

Kubernetes Monitoring 中的成本监控包含有主见的、开箱即用的可视化，帮你轻松找出成本密集的组件，从而在集群中合理重新分配资源。它包含一个 overview 标签页，给出成本归因的分解视图；以及一个 savings 标签页，提供可执行的洞察，帮你降低 Kubernetes 基础设施成本。

把基于开源工具 [OpenCost](https://www.opencost.io/) 的成本监控特性，与 Kubernetes Monitoring 中的[资源利用效率特性](https://grafana.com/docs/grafana-cloud/kubernetes-monitoring/navigate-k8s-monitoring/?pg=blog&plcmt=body-txt#resource-utilization-efficiency)结合起来，你就能获得实时洞察，并对集群中可用资源如何被利用、每项资源的相关成本有更强的掌控。

更多内容见我们关于 [Grafana Cloud 中 Kubernetes Monitoring 的成本监控](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/manage-costs/?pg=new-in-kubernetes-monitoring-cost-management-resource-usage-monitoring-and-more&plcmt=in-text)的博客文章。

## 用 Grafana Cloud 预测 Kubernetes 的 CPU 与内存用量

机器学习（ML）正日益成为监控工具箱中的有价值工具。Kubernetes Monitoring 提供开箱即用的 CPU 与内存用量 ML 预测，还能识别 CPU 异常偏高的 pod。这让用户能在潜在资源问题直接影响关键任务基础设施或你的利润之前就预见到它们。

%3Aquality(90)%2F&w=3840&q=75)

## 一眼识别关键的 Kubernetes 基础设施问题

在系统出现性能问题时，穿梭于海量 Kubernetes 遥测数据中可能让人不堪重负，也会降低排障效率。所以我们为 Kubernetes Monitoring 开发了一个全面的首页，突出真正重要的指标，帮助你清晰识别基础设施中的问题，比如 `ContainerCreating`、`CrashLoopBackOff`、`ImagePullBackOff`、`PodInitializing`。你还能识别节点 CPU、持久卷与存储的容量短缺。

%3Aquality(90)%2F&w=3840&q=75)

## 用 Grafana Cloud 监控运行在 Kubernetes 中的服务

我们大幅扩充了 Kubernetes Monitoring 中可用的集成数量，包含预置 dashboard、抓取规则与告警，帮你轻松监控集群中运行的服务。现在你可以获得 Aerospike、Apache ActiveMQ、Cilium、CoreDNS、etcd、NGINX、GitLab、Apache Kafka、CockroachDB、Apache Cassandra、PostgreSQL、MySQL 等技术的开箱即用监控。

## 进一步了解 Grafana Cloud 中的 Kubernetes Monitoring

通过持续监控与优化，你可以消除不必要的支出、提升效率，并最大化投资回报。借助 Kubernetes 成本监控，你能掌控预算，并实施[主动告警机制](https://grafana.com/blog/2023/03/17/how-to-migrate-existing-grafana-dashboards-and-alerts-into-kubernetes-monitoring-in-grafana-cloud/?pg=blog&plcmt=body-txt#migrating-existing-kubernetes-alerts-to-grafana-cloud)，在资源分配、扩缩策略与技术投资上做出数据驱动的决策。

想进一步了解 Grafana Cloud 中的 Kubernetes Monitoring，请访问[我们的方案页面](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)，或点播观看我们[用 Grafana Cloud 开箱即用做 Kubernetes Monitoring](https://grafana.com/go/webinar/kubernetes-monitoring-with-grafana-cloud/?pg=blog&plcmt=body-txt) 的 webinar。

下图示意从集群到成本洞察的数据链路：

```
  ┌──────────────────────────────────────────┐
  │  Kubernetes 集群                          │
  │  ├─ kube-state-metrics（对象状态）         │
  │  ├─ node-exporter / cAdvisor（资源用量）   │
  │  └─ 应用 Metrics 端点（服务集成）          │
  └──────────────────┬───────────────────────┘
                     │ 抓取
                     ▼
  ┌──────────────────────────────────────────┐
  │  Grafana Alloy / Agent（采集与转发）       │
  └──────────────────┬───────────────────────┘
                     ▼
  ┌──────────────────────────────────────────┐
  │  Grafana Cloud                            │
  │   ├─ Metrics（Prometheus 兼容存储）        │
  │   ├─ 成本计算 ← OpenCost 定价数据           │
  │   └─ ML 预测（CPU / 内存趋势）             │
  └──────────────────┬───────────────────────┘
                     ▼
  ┌──────────────────────────────────────────┐
  │  Kubernetes Monitoring 开箱即用视图        │
  │   ├─ Cost monitoring：overview / savings   │
  │   ├─ Resource utilization efficiency       │
  │   ├─ 首页：CrashLoopBackOff 等问题聚类      │
  │   └─ 服务集成：Kafka / etcd / MySQL ...     │
  └──────────────────────────────────────────┘
```

成本数据本身来自 OpenCost，资源用量来自常规的 Kubernetes 指标采集，两者在 Grafana Cloud 侧关联后才形成「谁花了多少钱」的视图。

> 💡 **译注**：`CrashLoopBackOff`、`ImagePullBackOff` 这类状态是 Kubernetes 在 `kubectl get pods` 的 STATUS 列中给出的「原因」推断，并非 pod 的真实 phase（真实 phase 只有 Pending / Running / Succeeded / Failed / Unknown）。把这类状态直接做成首页指标的价值在于：它们是排障的第一跳，而不是需要先翻日志才知道的信息。

*如果你还没用 Grafana Cloud —— 上手可观测性最省事的方式 —— [现在就注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)，享受不限量的指标、日志、trace 与用户、长期保留，以及全部 Enterprise 插件。*

---

## 总结

**关键结论**

- 的 KubeCon 议程，并到 C18 展位找我们
- %3Aquality(90)%2F&w=3840&q=75)
- 为了帮你管理相关账单，我们最近在 Kubernetes Monitoring 中引入了新的成本监控特性，提供一整套工具来管理和监控你的 Kubernetes 支出

**行文脉络**

- 用 Grafana Cloud 做 Kubernetes 成本管理
- 用 Grafana Cloud 预测 Kubernetes 的 CPU 与内存用量
- 一眼识别关键的 Kubernetes 基础设施问题
- 用 Grafana Cloud 监控运行在 Kubernetes 中的服务
- 进一步了解 Grafana Cloud 中的 Kubernetes Monitoring

*（本段由正文结构与核心要点自动整理。）*

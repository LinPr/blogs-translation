# Kubernetes Monitoring Helm chart 2.0：更简单、更可预期的体验

> 原文标题：Kubernetes Monitoring Helm chart 2.0: a simpler, more predictable experience
> 原文链接：https://grafana.com/blog/kubernetes-monitoring-helm-chart-2-0-a-simpler-more-predictable-experience/
> 发布日期：2025-01-24

---


## 核心要点

- 2.0 版本允许你为遥测数据定义任意多个目的地
- v1 的大多数设置会直接映射到 v2 中的对应设置，我们还编写了一份迁移指南来演示如何操作
- Kubernetes Monitoring Helm chart 2.0 来了，它带来了若干令人兴奋的改动，改善你采集可观测性数据的体验
- 2.0 版本中有许多令人兴奋的改动，会让你的配置更简单、更可预期
- 在 2.0 版本中，你不需要了解底层可观测性技术，只需表明你想观测什么

## 导读

Kubernetes Monitoring Helm chart 2.0 来了，它带来了若干令人兴奋的改动，改善你采集可观测性数据的体验。（全文分 3 个小节展开。）

---

Kubernetes Monitoring Helm chart 让从 Kubernetes 集群采集遥测数据变得容易。一次部署，你就能采集集群及其上运行应用的全部 metrics、logs、traces 与 profiles！

该 Helm chart 使用 Grafana Alloy（我们对 OpenTelemetry Collector 的开源发行版）以获得其强大的数据采集能力，同时还用到若干经过验证的开源工具，例如 Node Exporter、OpenCost 与 Kepler。

下面来看看 [2.0 版本](https://github.com/grafana/k8s-monitoring-helm/tree/main/charts/k8s-monitoring)中所有令人兴奋的更新。

## 2.0 版本有什么新东西

2.0 版本中有许多令人兴奋的改动，会让你的配置更简单、更可预期。所有这些改动都源于我们从出色的社区听到的反馈与意见。

以下是几项最值得注意的改动。

### 以用户为中心的功能设计

在 2.0 版本中，你不需要了解底层可观测性技术，只需表明你想观测什么。每一种采集遥测数据的方式都被重新组织成各自独立的功能特性。

这里以及本文后续小节，我会举例说明 2.0 版本相比此前版本用起来轻松多少。

版本 1.x：

```yaml
metrics:
  kubelet:
    enabled: true
  cadvisor:
    enabled: true
  kube-state-metrics:
    enabled: true
  node-exporter:
    enabled: true
  windows-exporter:
    enabled: true
  cost:
    enabled: true
  prometheus-windows-exporter:
    enabled: true
```

版本 2.0：

```yaml
clusterMetrics:
  enabled: true
```

> 💡 **译注**：v1 里每个采集器（kubelet、cAdvisor、kube-state-metrics、node-exporter……）都要单独开关，v2 把同一类信号收敛成一个"能力开关"。底层仍是同一批组件，但由 chart 负责编排，你只表达"我要集群指标"。

### 多个目的地

2.0 版本允许你为遥测数据定义任意多个目的地。这意味着你可以把指标发送到多个 endpoint，或把 trace 转发到两个不同目标。定义目的地的方式也灵活得多，甚至为更多目的地类型打开了可能。

版本 1.x：

```yaml
externalServices:
  # All metrics have to go here
  prometheus: …
```

版本 2.0：

```yaml
destinations:
  - name: localPrometheus
    type: prometheus
    …
  - name: grafanaCloudPrometheus
    type: prometheus
    …
```

这也意味着你可以[把全部 metrics、logs 与 traces](https://grafana.com/docs/grafana-cloud/send-data/otlp/send-data-otlp/?pg=blog&plcmt=body-txt) 发送到单个兼容 OpenTelemetry、能够接收这些信号的 backend。

版本 1.x：

```yaml
externalServices:
  prometheus:
    protocol: otlp
    …
  loki:
    protocol: otlp
    …
  tempo: …
```

版本 2.0：

```yaml
destinations:
  - name: singleBackend
    type: otlp
    metrics: {enabled: true}
    logs: {enabled: true}
    traces: {enabled: true}
    …
```

下图对比 v1 与 v2 的目的地模型差异：

```
   ┌─────────────── v1 externalServices ───────────────┐
   │                                                   │
   │  metrics ──▶ prometheus endpoint (唯一)           │
   │  logs    ──▶ loki endpoint      (唯一)           │
   │  traces  ──▶ tempo endpoint     (唯一)           │
   │                                                   │
   │  想发两份？只能靠 extraConfig 手写 Alloy 组件     │
   └───────────────────────────────────────────────────┘

   ┌─────────────── v2 destinations (list) ────────────┐
   │                                                   │
   │  metrics ──┬──▶ [0] localPrometheus (prometheus)  │
   │            └──▶ [1] grafanaCloudPrometheus        │
   │  logs    ─────▶ [2] singleBackend (otlp)          │
   │  traces  ─────▶ [2] singleBackend (otlp)          │
   │                                                   │
   │  每个 destination 声明自己接收哪些 signal         │
   └───────────────────────────────────────────────────┘
```

v2 把"目的地"从固定三槽位变成可追加的列表，并且每个目的地自行声明接收哪些 signal。

### 内置集成

过去要为常见服务添加采集遥测数据的配置相当繁琐，涉及大量复制粘贴。现在，某些服务集成已内置在 Helm chart 中。这意味着你能享有预定义 Alloy 配置的好处，同时获得校验、轻松升级与功能间兼容性。

2.0 随附以下集成：

- [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt)
- [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt)
- [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)
- [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)
- [cert-manager](https://cert-manager.io/)
- [etcd](https://etcd.io/)
- [MySQL](https://www.mysql.com/)

我们计划未来添加更多集成，所以请告诉我们你希望在后续版本中看到哪些！

版本 1.x：

```yaml
extraConfig: |
  discovery.relabel "cert_manager" { … }
  prometheus.scrape "cert_manager" { … }
```

版本 2.0：

```yaml
integrations:
  cert-manager:
    instances:
      - name: cert-manager
        …
```

### 与 Fleet Management 完全兼容

如果你想直接从 Grafana Cloud stack 管理 Alloy 配置，[Fleet Management](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/intro-fleet-mgmt/?pg=blog&plcmt=body-txt) 是一个极佳的方案——它让你能大规模管理 collector 部署。借助 Kubernetes Monitoring Helm chart 2.0，把 Alloy 实例加入你的远程托管 collector fleet 非常简单！

版本 1.x：

```yaml
extraConfig: |
  remotecfg {
    // Raw alloy component definition
    …
  }
```

版本 2.0：

```yaml
alloy-metrics:
  remoteConfig:
    enabled: true
    url: https://fleet-management.grafana.net
    auth:
      type: basic
      username: 123456
      password: <my access policy token>
```

## 如何迁移到 2.0

尽管有这么多改动，我们仍在尽力让迁移尽可能简单。v1 的大多数设置会直接映射到 v2 中的对应设置，我们还编写了一份[迁移指南](https://github.com/grafana/k8s-monitoring-helm/blob/main/charts/k8s-monitoring/docs/Migration.md)来演示如何操作。我们也在开发一个[迁移工具](https://grafana.github.io/k8s-monitoring-helm-migrator/)，它应该能接收你的 v1 `values.yaml` 并返回一份有效的 v2 `values.yaml`。

## 分享你的反馈

我们很想听到你的声音！如果你在使用这个 Helm chart，请告诉我们你的想法。我们的开发由反馈与贡献驱动。你可以在 Grafana 公共 Slack 的 #kubernetes 频道找到我们，或参加我们的 [k8s-monitoring Helm chart office hours](https://github.com/grafana/k8s-monitoring-helm#office-hours)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces、Dashboard 等能力最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 2.0 版本允许你为遥测数据定义任意多个目的地
- v1 的大多数设置会直接映射到 v2 中的对应设置，我们还编写了一份迁移指南来演示如何操作
- Kubernetes Monitoring Helm chart 2.0 来了，它带来了若干令人兴奋的改动，改善你采集可观测性数据的体验

**行文脉络**

- 2.0 版本有什么新东西
- 如何迁移到 2.0
- 分享你的反馈

*（本段由正文结构与核心要点自动整理。）*

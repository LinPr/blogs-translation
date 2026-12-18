# 用 OpenCost 与 VictoriaMetrics 监控 Kubernetes 成本

> 原文标题：Monitoring Kubernetes costs with OpenCost and VictoriaMetrics
> 原文链接：https://victoriametrics.com/blog/monitoring-kubernetes-costs-with-opencost-and-victoriametrics/
> 发布日期：2023-10-09

---


## 核心要点

- 它在 OpenCost v1.110.0 中发布
- 这就是为什么在需要时应通过 KUBECOST_SCRAPE_INTERVAL 环境变量显式配置 scrape 间隔，以覆盖默认值（1m）
- 要部署单机版 VictoriaMetrics，需要为 VictoriaMetrics k8s-stack Helm chart 使用以下 Helm values
- 要部署 VictoriaMetrics 集群版，需要为 VictoriaMetrics k8s-stack Helm chart 使用以下 Helm values
- 对 VictoriaMetrics k8s-stack Helm chart，这可以通过设置 spec.vmagent.externalLabels.cluster 值来完成

## 导读

本文基于一个[特性](https://github.com/opencost/opencost/pull/2567)，它在 [OpenCost v1.110.0](https://github.com/opencost/opencost/tree/v1.110) 中发布。（全文分 4 个小节展开。）

---

在 Kubernetes 的部署与管理中，对运维成本的控制至关重要。虽然 Kubernetes 为你的部署带来了能力与控制力，它也要求你透彻理解并管理成本。[OpenCost](https://www.opencost.io/) 专为 Kubernetes 成本监控而设计，结合高效的 time series 数据库 VictoriaMetrics，为这一挑战提供了完备方案。

本文是一份分步指南，讲解如何部署 OpenCost 并将其与 VictoriaMetrics 集成，用于 Kubernetes 成本监控。

## 什么是 OpenCost？

OpenCost 是一个 CNCF 项目，也是用于监控 Kubernetes 成本的开源工具。它旨在提供跨多个云厂商与地域的 Kubernetes 集群成本的全面概览，同时也支持本地部署（on-premises）。

OpenCost 让你可以实时监控 Kubernetes 集群的成本，并提供每个 Kubernetes 资源成本的详细分解。

### 它如何工作

OpenCost 使用 [node-exporter](https://github.com/prometheus/node_exporter) 与 [kube-state-metrics (KSM)](https://github.com/kubernetes/kube-state-metrics) 的指标进行计算。KSM 指标既可以由 OpenCost 直接提供，也可以通过抓取 KSM 获得。

系统包含一个基于这些指标做成本计算的 cost-model，以及一个用于可视化的 web UI。

为了获取账单信息，OpenCost 依赖云厂商 API。目前 OpenCost 支持 AWS、GCP 与 Azure。关于所支持云厂商的更多信息，见[文档](https://docs.kubecost.com/install-and-configure/install/cloud-integration)。也可以手动提供账单信息，以及用于本地部署。

关于 OpenCost 架构的详细信息见[文档](https://docs.kubecost.com/architecture/architecture/)。

> 💡 **译注**：理解 OpenCost 的关键在于它并不是「读账单」，而是「**把资源用量折算成钱**」。云厂商的账单粒度很粗（按月、按资源类型），而 OpenCost 走的是另一条路：从 node-exporter 拿到节点级 CPU/内存/磁盘用量，从 KSM 拿到 Pod/Deployment/PVC 等对象与它们的 request/limit，再用 cloud provider API 拉到的**单价**去乘，从而把成本拆分到 namespace、controller、Pod 甚至单个容器。这就是为什么它需要「价格表 + 用量指标」两份输入，也是为什么它可以部分替代、但不能完全替代云账单——单价与折扣的准确性决定了最终数字的可信度。

## 把 VictoriaMetrics 与 OpenCost 集成

OpenCost 配合 VictoriaMetrics 的示例部署将使用 [OpenCost Helm chart](https://github.com/opencost/opencost-helm-chart) 部署 OpenCost，使用 [victoria-metrics-k8s-stack](https://github.com/VictoriaMetrics/helm-charts/tree/master/charts/victoria-metrics-k8s-stack) Helm chart 部署 VictoriaMetrics 与监控组件。

默认情况下，OpenCost 假定指标存储并从 [Prometheus](https://prometheus.io/) 查询。Prometheus 是一个流行的开源 time series 数据库（TSDB），用于存储与查询指标。而 VictoriaMetrics 是一个快速、成本高效、可扩展的监控方案与 time series 数据库。它与 Prometheus 兼容，可作为 drop-in replacement。

OpenCost 期望只设置一个 Prometheus 兼容端点，同时用于指标查询与 scrape 配置获取，而 VictoriaMetrics 技术栈为指标抓取与存储提供了独立的组件（以及独立的端点）。这就是为什么在需要时应通过 `KUBECOST_SCRAPE_INTERVAL` 环境变量显式配置 scrape 间隔，以覆盖默认值（1m）。

所有示例都将使用 `vm` namespace 部署 VictoriaMetrics 组件，使用 namespace `opencost` 部署 OpenCost 组件。注意 VictoriaMetrics 组件的 URL 需要根据它们部署所在的 namespace 与 Helm release 名称进行调整。

### 单机版 VictoriaMetrics 部署

要部署单机版 VictoriaMetrics，需要为 VictoriaMetrics k8s-stack Helm chart 使用以下 Helm values：

```
victoria-metrics-k8s-stack:
  vmagent:
    spec:
      externalLabels:
        cluster: k3d-1
  vmsingle:
    enabled: true
```

OpenCost 组件的 Helm values：

```
opencost:
  exporter:
    image:
      tag: 1.110
    extraEnv:
      KUBECOST_SCRAPE_INTERVAL: 1m
      PROM_CLUSTER_ID_LABEL: cluster
  prometheus:
    external:
      enabled: true
      url: http://vmsingle-vm-victoria-metrics-k8s-stack.vm.svc:8429/prometheus
    internal:
      enabled: false
```

### VictoriaMetrics 集群版部署

要部署 VictoriaMetrics 集群版，需要为 VictoriaMetrics k8s-stack Helm chart 使用以下 Helm values：

```
victoria-metrics-k8s-stack:
  vmagent:
    externalLabels:
      cluster: k3d-1
  vmsingle:
    enabled: false
  vmcluster:
    enabled: true
```

OpenCost 组件的 Helm values：

```
opencost:
  exporter:
    image:
      tag: 1.110
    defaultClusterId: "k3d-1"
    extraEnv:
      KUBECOST_SCRAPE_INTERVAL: 1m
      PROM_CLUSTER_ID_LABEL: cluster
  prometheus:
    external:
      enabled: true
      url: http://vmselect-vm-victoria-metrics-k8s-stack.vm.svc:8481/select/0/prometheus
    internal:
      enabled: false
```

### 用 OpenCost 监控多个集群

要用 OpenCost 监控多个集群，需要在每个集群中部署 OpenCost 组件，并把各集群配置为使用同一个 VictoriaMetrics 集群存储指标。注意每个集群都需要附加一个带 cluster ID 的 label。对 VictoriaMetrics k8s-stack Helm chart，这可以通过设置 `spec.vmagent.externalLabels.cluster` 值来完成：

```
victoria-metrics-k8s-stack:
  vmagent:
    externalLabels:
      cluster: cluster-id
```

为此，前面的示例中 `cluster` label 被设置为 `k3d-1`。

之后需要配置 OpenCost，让每个集群使用不同的 cluster ID。这可以通过为 OpenCost 组件设置 `PROM_CLUSTER_ID_LABEL` 环境变量来完成。在前面的示例中，`PROM_CLUSTER_ID_LABEL` 被设置为 `cluster`，以匹配 vmagent 附加的 label。

完成之后，就可以用 OpenCost UI 按 cluster ID 对成本分组，并得到每个集群的成本分解。

下图示意 OpenCost 与 VictoriaMetrics 的数据流与多集群聚合方式：

```
   集群 A (k3d-1)                          集群 B (k3d-2) …
   ┌───────────────────────────────┐       ┌───────────────────────────────┐
   │ node-exporter                 │       │ node-exporter                 │
   │      │ 节点 CPU/内存/磁盘     │       │      │                        │
   │      ▼                        │       │      ▼                        │
   │ kube-state-metrics            │       │ kube-state-metrics            │
   │      │ Pod/Deploy/PVC/request │       │      │                        │
   │      ▼                        │       │      ▼                        │
   │ ┌───────────────────────────┐ │       │ ┌───────────────────────────┐ │
   │ │ OpenCost                  │ │       │ │ OpenCost                  │ │
   │ │  cost-model：用量 × 单价  │ │       │ │  cost-model：用量 × 单价  │ │
   │ │  ├─ 价格 ← 云厂商 API     │ │       │ │  ├─ 价格 ← 云厂商 API     │ │
   │ │  └─ 暴露 /metrics         │ │       │ │  └─ 暴露 /metrics         │ │
   │ └─────────────┬─────────────┘ │       │ └─────────────┬─────────────┘ │
   │               │ scrape        │       │               │ scrape        │
   │               ▼               │       │               ▼               │
   │        ┌─────────────┐        │       │        ┌─────────────┐        │
   │        │   vmagent   │        │       │        │   vmagent   │        │
   │        │ external:   │        │       │        │ external:   │        │
   │        │ cluster=    │        │       │        │ cluster=    │        │
   │        │ "k3d-1"     │        │       │        │ "k3d-2"     │        │
   │        └──────┬──────┘        │       │        └──────┬──────┘        │
   └───────────────┼───────────────┘       └───────────────┼───────────────┘
                   │                                       │
                   └───────────────┬───────────────────────┘
                                   ▼
              ┌────────────────────────────────────────────┐
              │  共享 VictoriaMetrics 集群                 │
              │  ┌──────────┐  ┌───────────┐  ┌─────────┐  │
              │  │ vminsert │─▶│ vmstorage │─▶│vmselect │  │
              │  └──────────┘  └───────────┘  └────┬────┘  │
              └────────────────────────────────────┼───────┘
                                                   │ 查询
                                                   ▼
              ┌────────────────────────────────────────────┐
              │ OpenCost UI / Grafana                      │
              │ 按 cluster label 分组的成本分解            │
              └────────────────────────────────────────────┘
```

## 实现实时成本监控

要用 OpenCost 与 VictoriaMetrics 实现实时成本监控，需要配置 VictoriaMetrics 抓取 OpenCost 的指标。这可以通过部署以下 manifest 来完成：

```
apiVersion: operator.victoriametrics.com/v1beta1
kind: VMServiceScrape
metadata:
  name: opencost
spec:
  endpoints:
    - port: http
      path: /metrics
  selector:
    matchLabels:
      app.kubernetes.io/instance: opencost
```

这个 manifest 会被 [VictoriaMetrics operator](https://docs.victoriametrics.com/operator/) 用于配置 vmagent 抓取 OpenCost 指标。

一旦指标被 vmagent 抓取，就可以在 Grafana dashboard 中使用它们。你可以在[这里](https://grafana.com/orgs/kubecost)找到 OpenCost 提供的一个此类 dashboard 示例。

[](https://victoriametrics.com/blog/monitoring-kubernetes-costs-with-opencost-and-victoriametrics/opencost-grafana-dashboard.webp)

## 结论

总而言之，监控运维成本对 Kubernetes 的管理与部署至关重要。结合 OpenCost 与像 VictoriaMetrics 这样的 time series 数据库，我们可以构建一个有效的成本监控系统。因为 OpenCost 提供了跨不同云平台与地域的 Kubernetes 成本全面概览，而 VictoriaMetrics 在存储 time series 数据上极其高效。

这两个系统的结合有助于实时跟踪 Kubernetes 成本，并提供详细的成本分解与有用的图形化呈现。这些洞察对于保持对运维成本的控制、确保 Kubernetes 部署的财务效率都极具价值。

---

## 总结

**关键结论**

- 它在 OpenCost v1.110.0 中发布
- 这就是为什么在需要时应通过 KUBECOST_SCRAPE_INTERVAL 环境变量显式配置 scrape 间隔，以覆盖默认值（1m）
- 要部署单机版 VictoriaMetrics，需要为 VictoriaMetrics k8s-stack Helm chart 使用以下 Helm values

**行文脉络**

- 什么是 OpenCost？
- 把 VictoriaMetrics 与 OpenCost 集成
- 实现实时成本监控
- 结论

*（本段由正文结构与核心要点自动整理。）*

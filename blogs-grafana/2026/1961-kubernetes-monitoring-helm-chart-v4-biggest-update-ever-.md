# Kubernetes Monitoring Helm chart v4：史上最大更新！

> 原文标题：Kubernetes Monitoring Helm chart v4: Biggest update ever!
> 原文链接：https://grafana.com/blog/kubernetes-monitoring-helm-chart-v4-biggest-update-ever-/
> 发布日期：2026-04-13

---


## 核心要点

- v3 的 clusterMetrics 功能承担了过多职责
- v4 把它拆成三个聚焦的功能，各有自己的 values 文件
- 下图示意 v3 的单一开关如何被拆成 v4 的三个独立功能
- 你只关心 Kubernetes 指标，不想要主机或成本指标。你不得不在一份巨大的 values 文件里翻找，把不需要的东西关掉
- 你想独立于集群指标来管理主机指标，但它们纠缠在同一个功能里

## 导读

不再有意外部署。你可以混搭组合：一部分服务通过 chart 部署，另一部分复用已存在的服务。chart 内置的校验会告诉你某个功能是否需要某个你尚未启用或尚未指向的服务，这样你永远不用靠猜。（全文分 1 个小节展开。）

---

## 集群指标

集群指标是告诉你 Kubernetes 集群运行状况的数字：你的容器用了多少 CPU 和内存、有多少 pod 在运行或失败、节点是否健康，等等。这些数据来自 Kubelet（每个节点上的 agent）、cAdvisor（跟踪容器资源使用）以及 kube-state-metrics（上报 Deployment、Job、Pod 等 Kubernetes 对象的状态）等来源。

### 问题

v3 的 `clusterMetrics` 功能承担了过多职责。启用它时，它会一次性配置 Kubernetes 集群指标、Linux 主机指标（Node Exporter）、Windows 主机指标（Windows Exporter）、能耗指标（Kepler）*以及*成本指标（OpenCost）的采集。这在以下情况下会造成问题：

- 你只关心 Kubernetes 指标，不想要主机或成本指标。你不得不在一份巨大的 values 文件里翻找，把不需要的东西关掉。
- 你想独立于集群指标来管理主机指标，但它们纠缠在同一个功能里。
- values 文件被这五类关注点的选项塞满，很难找到你真正需要的那个设置。

### 解决方案

v4 把它拆成三个聚焦的功能，各有自己的 values 文件：

| **v4 功能** | **涵盖内容** |
| --- | --- |
| `clusterMetrics` | Kubelet、cAdvisor、kube-state-metrics、控制平面 |
| `hostMetrics` | Linux 主机（Node Exporter）、Windows 主机（Windows Exporter）、能耗（Kepler） |
| `costMetrics` | OpenCost（未来还包括云成本 exporter） |

下图示意 v3 的单一开关如何被拆成 v4 的三个独立功能：

```
  v3：一个开关控制五件事（全开或全关）
  ┌───────────────────────────────────────────────────────┐
  │              clusterMetrics: enabled                   │
  │  ┌──────────┬──────────┬──────────┬────────┬────────┐ │
  │  │ Kubelet  │ cAdvisor │ KSM      │ Node / │ Kepler │ │
  │  │          │          │          │ Win Exp│ +OpenC │ │
  │  └──────────┴──────────┴──────────┴────────┴────────┘ │
  │  values 文件混杂五类选项 → "只想要前三个" 也得手动关  │
  └───────────────────────────────────────────────────────┘
                            ▼  v4 拆分
  ┌──────────────────┐ ┌──────────────────┐ ┌──────────────┐
  │ clusterMetrics   │ │ hostMetrics      │ │ costMetrics  │
  │ Kubelet          │ │ Node Exporter    │ │ OpenCost     │
  │ cAdvisor         │ │ Windows Exporter │ │ （未来：云    │
  │ kube-state-metrics│ │ Kepler（能耗）  │ │ 成本 exporter）│
  │ 控制平面         │ │                  │ │              │
  └──────────────────┘ └──────────────────┘ └──────────────┘
      各自独立 values 文件，按需启用，互不牵连
```

> 💡 **译注**：这是一个很典型的"**功能捆绑造成的配置税**"。v3 的 `clusterMetrics` 本身没错，把一组相关的采集器打包在一起能降低上手成本；问题在于打包粒度失当——它把"集群视角"和"主机视角"以及"成本视角"三类关注点绑在一起，而实际上关心这三类数据的人常常是不同的角色（平台工程师、基础设施工程师、FinOps）。一旦需求出现分歧，用户就得在一个巨型 values 文件里做减法，而"关闭"往往比"启用"更容易出错（漏关某个 exporter 就是隐性成本）。v4 的拆法值得借鉴：**按"谁负责、谁消费"来划分功能边界，而不是按"技术上是否相关"**。另外开头那句"不再有意外部署"配上"混搭组合 + 内置校验"也点出了 Helm chart 长期的一个痛点：很多 chart 会隐式安装它依赖的组件，用户 `helm install` 之后才发现集群里多了一堆东西。

---

## 总结

**关键结论**

- v3 的 clusterMetrics 功能承担了过多职责
- v4 把它拆成三个聚焦的功能，各有自己的 values 文件
- 下图示意 v3 的单一开关如何被拆成 v4 的三个独立功能

**行文脉络**

- 集群指标

*（本段由正文结构与核心要点自动整理。）*

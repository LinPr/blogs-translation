# Kubernetes 告警：用 Grafana Cloud 简化 Kubernetes 集群的异常检测

> 原文标题：Kubernetes alerting: Simplify anomaly detection in Kubernetes clusters with Grafana Cloud
> 原文链接：https://grafana.com/blog/kubernetes-alerting-simplify-anomaly-detection-in-kubernetes-clusters-with-grafana-cloud/
> 发布日期：2024-02-16

---


## 核心要点

- %3Aquality(90)%2F&w=3840&q=75)
- 尽管 Kubernetes 被广泛采用，许多 DevOps 团队与 SRE 依然因为这款开源容器编排平台带来的复杂性而在排障上挣扎
- 提供更「有主见（opinionated）」的体验，让你更快、更容易地排查问题
- 新的告警体验为你提供全面、鸟瞰式的视图，有效消除了 Kubernetes 自动伸缩与深层告警基础设施带来的压倒性复杂度
- 最终目标是更轻松地呈现这些直接绑定到指标与日志数据的告警，并提供指引，让你能对「该采取什么行动」做出有依据的决策

## 导读

尽管 Kubernetes 被广泛采用，许多 DevOps 团队与 SRE 依然因为这款开源容器编排平台带来的复杂性而在排障上挣扎。（全文分 3 个小节展开。）

---

这就是我们开发 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 的原因 —— 它是 Grafana Cloud 中的一个应用，可用于可视化 Kubernetes 集群并对其告警。我们持续投入，提供更「有主见（opinionated）」的体验，让你更快、更容易地排查问题。现在我们很兴奋地介绍一个全新的简化告警体验，帮助你响应集群中的事故与异常。

本文中我们将展示如何利用这项新功能 —— 它对经验较少的用户以及管理大量容器集群的团队尤为有用。

## 改进后的 Kubernetes 告警有哪些好处

新的告警体验为你提供全面、鸟瞰式的视图，有效消除了 Kubernetes 自动伸缩与深层告警基础设施带来的压倒性复杂度。在 Alerts 页面，你可以按集群、namespace 与严重级别筛选，所有告警都直接链接到它们各自的「集群到容器」关系上 —— 也就是说，你可以跳到一个问题并一键解决它。

最终目标是更轻松地呈现这些直接绑定到指标与日志数据的告警，并提供指引，让你能对「该采取什么行动」做出有依据的决策。简而言之，这次更新让用户可以：

1. 直接在应用中可视化 CPU throttling 等潜在问题 —— 无需切换上下文
2. 使用新的容器详情页，获得基础设施更细粒度的视图
3. 从首页的告警直接跳到需要修改的具体配置值
4. 基于我们的建议采取纠正措施

以前，你必须跳到 [Grafana Alerting](https://grafana.com/products/cloud/alerting/?pg=blog&plcmt=body-txt) 去判断告警为何被触发，并在所有告警中翻找 —— 包括那些与你的 Kubernetes 环境无关的告警。然后你还得跳回 Kubernetes Monitoring 去解决问题。现在，你可以在 Kubernetes Monitoring 应用内全部搞定，让及时处置事故容易得多。

我们还基于你的具体工作负载配置增加了推荐操作。例如，非专家的用户可能会看到下面这样的面板，展示 CPU limits 与 requests 的规格设定。他们在打开仪表盘之前可能并不知道该怎么设，但扫一眼当前状态与推荐状态，就能照着调整，让资源消耗保持在正轨上。

%3Aquality(90)%2F&w=3840&q=75)

并不是每个人都能理解每个被设置的值的确切含义，但现在他们能做出恰当的修改 —— 即使并不知道这项修改意味着什么。这对值班人员尤其有用，他们不得不为一个平时并不负责的工作负载投入事故响应。

有经验的用户同样能从这项新功能中受益，因为他们擅长的领域未必与某一时刻可能触发的数十条告警之一相重叠。

### 管理大规模容器集群

此外还有一个新的 Alerts 页面，对管理大规模容器集群的团队尤其有用。这个页面展示影响 Kubernetes 中任何对象的任何告警，覆盖你的全部 Kubernetes 集群。

我们的一些较大客户遇到过大规模部署特有的挑战，例如 horizontal pod autoscaler 相关的问题。借助这种顶层视角，他们能看到哪些具体节点出了问题并深入排查。这应该能帮助那些饱受告警疲劳之苦的团队 —— 他们可以把视野从数百条告警收窄到少数几条。

### 预测未来用量

我们还在做更多事情，帮助你提前应对与资源消耗相关的未来问题。如果你启用了 [Grafana Machine Learning](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/?pg=blog&plcmt=body-txt)，就可以[点一下按钮展示预测曲线](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=blog&plcmt=body-txt#learn-whats-predicted)，查看未来长达一周的内存或 CPU 使用预测。这些预测基于前一周的指标，可以展示在集群、namespace、工作负载、节点、pod 与容器的仪表盘上。

%3Aquality(90)%2F&w=3840&q=75)

## 如何在新的 UI 中快速响应告警

现有用户无需做任何改动即可使用这项新功能，我们已在本月向 Kubernetes Monitoring 用户推出。（如果你是 Grafana Cloud 新手，请看我们的[创建告警文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/alerting/set-up/?pg=blog&plcmt=body-txt)。）你可以按集群、严重级别、namespace 等筛选，并按需扩大回看窗口。

%3Aquality(90)%2F&w=3840&q=75)

要响应事故，你可以从应用首页的快照开始，直接点进 pod、namespace 或集群。

%3Aquality(90)%2F&w=3840&q=75)

另一种方式是从 Alerts 页面开始。只需在左侧菜单中进入 **Infrastructure** → **Kubernetes** → **Alerts**。你可以使用页面顶部同样的筛选，把排障范围收窄到相关的活跃告警。你也可以对该列表做筛选，以隔离出某个集群、namespace、工作负载、pod 或容器。

%3Aquality(90)%2F&w=3840&q=75)

想进一步了解如何最大化利用这项功能，请看我们关于[为每个容器分配 CPU limits 与 requests 的策略](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/optimize-resource-usage/container-requests-limits-cpu/?pg=blog&plcmt=body-txt)的文档。也可以观看下面的视频，快速了解如何用 Alerts 页面检测异常并采取纠正措施。

你现有的全部告警规则都会延续到新体验中。如果你以前没用过 Kubernetes Monitoring，想了解如何上手，请看我们关于[如何配置该应用](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/configuration/config-k8s-helmchart/?pg=blog&plcmt=body-txt#use-a-grafanacom-access-policy-token)的文档。

## 今天就开始使用新的 Kubernetes Alerts 页面

我们很期待看到各团队如何把这项新功能纳入他们的可观测性策略，以及它如何为他们节省时间与精力。它是我们持续努力让 Kubernetes 环境更易监控的一部分，也是近几个月一系列更新的延续。

想亲自体验，请阅读 Grafana Cloud 中的 Kubernetes Monitoring 如何帮你[加速获得价值、更快定位根因](https://grafana.com/solutions/kubernetes/?pg=kubernetes-alerting-simplify-anomaly-detection-in-kubernetes-clusters-with-grafana-cloud&plcmt=in-text)。或者去 [Grafana Play](https://play.grafana.org/a/grafana-k8s-app/home) 亲自试一试。

下图对比「旧流程」与「新流程」中处置一条 Kubernetes 告警所需的步骤：

```
 旧流程：在三个地方来回跳
 ┌──────────────────┐   ┌───────────────────┐   ┌────────────────────┐
 │ Grafana Alerting │──▶│ 全部告警混在一起    │──▶│ 跳回 K8s Monitoring │
 │ 判断为何触发      │   │ 含与 K8s 无关的告警 │   │ 再去手工修复        │
 └──────────────────┘   └───────────────────┘   └────────────────────┘
     上下文切换 ①              上下文切换 ②              上下文切换 ③

 新流程：一个应用内闭环
 ┌──────────────────────── Kubernetes Monitoring ────────────────────────┐
 │  Alerts 页：按 cluster / namespace / severity / workload 过滤          │
 │      │                                                               │
 │      ├──▶ 告警直接挂在「集群 → 容器」关系上，一键跳转                    │
 │      ├──▶ 容器详情页：更细粒度视图                                      │
 │      ├──▶ 推荐配置值：当前 vs 推荐，照着改                              │
 │      └──▶ Grafana Machine Learning：未来一周用量预测曲线                 │
 └──────────────────────────────────────────────────────────────────────┘
```

两个流程的差别不在「能不能看到告警」，而在「看到之后要跨多少个界面才能闭合」。新体验把「判断—定位—修复」压缩进同一个应用的同一套筛选条件下。

> 💡 **译注**：Kubernetes 里 `requests` 与 `limits` 是两个不同概念，混淆它们是最常见的资源问题来源。`requests` 是调度依据 —— kube-scheduler 按它决定 pod 放到哪个节点，节点资源不足时 pod 会一直 Pending；`limits` 是运行期上限 —— 超过 CPU limit 会被 throttle（表现为延迟升高但进程还活着），超过 memory limit 则会被 OOMKilled（进程直接被杀）。文中提到的 CPU throttling 就是前者：容器没死，但被强制限速。所以「推荐值」的价值在于：requests 设太小会导致调度过载、limits 设太小会导致 throttling —— 两者都需要按实际用量调整，而不是拍一个整数。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- %3Aquality(90)%2F&w=3840&q=75)
- 尽管 Kubernetes 被广泛采用，许多 DevOps 团队与 SRE 依然因为这款开源容器编排平台带来的复杂性而在排障上挣扎
- 提供更「有主见（opinionated）」的体验，让你更快、更容易地排查问题

**行文脉络**

- 改进后的 Kubernetes 告警有哪些好处
- 如何在新的 UI 中快速响应告警
- 今天就开始使用新的 Kubernetes Alerts 页面

*（本段由正文结构与核心要点自动整理。）*

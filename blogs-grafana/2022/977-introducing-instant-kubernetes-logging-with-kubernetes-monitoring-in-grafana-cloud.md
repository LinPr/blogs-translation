# Grafana Cloud Kubernetes Monitoring 推出开箱即用的 Kubernetes 日志

> 原文标题：Introducing instant Kubernetes logging with Kubernetes Monitoring in Grafana Cloud
> 原文链接：https://grafana.com/blog/introducing-instant-kubernetes-logging-with-kubernetes-monitoring-in-grafana-cloud/
> 发布日期：2022-07-27

---

## 核心要点

- Kubernetes 本身不提供日志的原生存储方案（和指标一样），Grafana Cloud 用 Kubernetes Monitoring 补上这一块：pod 日志、指标、告警规则、预置 dashboard 一次性到位。
- 数据采集靠两个 Grafana Agent 加一个 Helm chart：单副本 StatefulSet 抓指标与 Kubernetes 事件、DaemonSet 抓 pod 日志、kube-state-metrics chart 提供 KSM 与访问控制对象。
- 日志后端是 Grafana Loki，与 Prometheus 共享 label 模型，这是「指标和日志能一键关联」的前提——也是不用再单独搭一套日志系统省下的运维成本。
- 默认抓取 cAdvisor（每节点 1 个）、kubelet（每节点 1 个）、kube-state-metrics（默认 1 副本），间隔 60 秒。
- Grafana Cloud 永久免费额度包含 10k series 指标和 50GB 日志，足够开始做 Kubernetes 监控。
- 集群导航视图是可下钻的嵌套界面，把指标、日志和 pod 级 Kubernetes 事件放在同一处定位根因。

## 导读

这是 Grafana Cloud 的一个产品公告：Kubernetes Monitoring 不再只做指标，而是把 pod 日志也纳入了开箱即用的范围。它的技术选择值得注意——日志走 Loki、与指标共享 label，所以「关联」不是事后做的视图层拼接，而是数据模型层面的同构。文中给出了从注册账号到接上数据的完整路径，以及默认抓取哪些 endpoint、什么间隔。篇幅不长，但如果你正在权衡「自建 EFK / 自建 PLG / 直接用托管方案」，它列出的默认值恰好能帮你估出运维成本。

---

Kubernetes、Prometheus 和 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 是改变云原生开发方式的三件套。但尽管这三项技术如此强大，开发者在落地一套成熟的 Kubernetes 环境时，仍然会遇到不少缺口。

其中一个短板是：和指标一样，[Kubernetes 并不提供原生的日志存储方案](https://kubernetes.io/docs/concepts/cluster-administration/logging/)。Grafana Cloud 现在能用 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 补上这个缺口——它是一套完整方案，开箱即可完成 pod 日志、指标、告警规则和预置 dashboard 的接入。[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 慷慨的永久免费额度里包含的 10k series 指标和 50GB 日志，足够你开始做 Kubernetes 监控。（还没有账号的新用户，今天就可以[注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)一个免费账号。）

## 为什么要监控 Kubernetes pod 日志？

就像用指标和日志来初判应用问题一样，排查和解决基础设施问题也是同样的道理。虽然强烈建议用 kube-state-metrics 监控 Kubernetes 集群，但如果没有日志方案，排障流程就会是不完整的。一旦 Kubernetes 的日志方案搭好、可视化层也就位，SRE 就能更快定位问题的根因。

Kubernetes Monitoring 使用 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 作为日志聚合器，而 Loki 在设计上就与 Prometheus 兼容。两者共享 label，这意味着用户能够即时关联自己的 Kubernetes 遥测数据。关联起来的 Kubernetes 指标和日志让用户更快定位根因，同时还免去了搭建和配置多种技术的负担。

> 💡 **译注**：为什么「共享 label」比「有一个关联按钮」重要得多？因为可观测性里最耗时的一步往往不是查，而是**关联**：看到指标异常后，你得先知道该去查哪台主机、哪个 namespace、哪个 pod 的日志。如果日志系统和指标系统的标识体系不一样（比如一边用 host+path、另一边用 k8s label），这个映射就得靠人工猜或者靠额外维护的对照表。Loki 直接复用 Prometheus 的 label 模型（`namespace`、`pod`、`container` 等），关联就退化成一个 label 相等的过滤条件，Grafana 里可以从图表直接跳到日志，不需要任何中间映射层。

## 用 Kubernetes Monitoring 采集并可视化 pod 日志

### 1. 注册 Grafana Cloud

Kubernetes Monitoring 是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 专属功能，所有套餐都可用，包括我们慷慨的[永久免费方案](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。登录后，在左侧[导航栏](https://grafana.com/blog/2022/07/11/new-in-grafana-9-search-grafana-panel-titles-preview-dashboards-better-navigation-and-more/?pg=blog&plcmt=body-txt)点选 Kubernetes 图标。

### 2. 接入你的数据

要开始使用 Kubernetes Monitoring，用户首先要把自己的 Kubernetes 基础设施数据接入 Grafana Cloud。做法是在集群上[部署 Grafana Agent](https://grafana.com/docs/grafana-cloud/kubernetes-monitoring/agent-k8s/k8s_agent_logs/?pg=blog&plcmt=body-txt)，或者用 remote_write 把 kube-state-metrics 转发到 Grafana Cloud。安装时会由以下组件完成数据采集：

- **Grafana Agent** 单副本 StatefulSet，从集群中的对象采集 Prometheus 指标和 Kubernetes 事件。
- **kube-state-metrics Helm chart**，部署一个 KSM deployment 和 service，以及一些访问控制对象。
- **Grafana Agent DaemonSet**，采集集群中 pod 的日志。

下图示意这三个组件在集群里的部署形态，以及它们如何把两类数据汇入同一个 Grafana Cloud stack。

![Kubernetes Monitoring 的采集拓扑：StatefulSet 抓指标与事件、KSM chart 提供集群对象状态、DaemonSet 每节点采集 pod 日志。](/images/posts/grafana/977-introducing-instant-kubernetes-logging-with-kubernetes-monitoring-in-grafana-cloud/01-collector-topology.svg)

Grafana Agent 部署完成后，数据就会开始流向你的 Grafana Cloud stack。

### 3. 配置你的数据

Kubernetes Monitoring 接入的指标基本是有明确取向的（opinionated），基于 [Kubernetes mixin 项目](https://github.com/kubernetes-monitoring/kubernetes-mixin)。用户也可以进一步按自己的具体场景配置接入的数据。

默认情况下，Kubernetes Monitoring 以 60 秒间隔抓取 cAdvisor（每节点 1 个）、kubelet（每节点 1 个）和 kube-state-metrics（默认 1 副本）的 endpoint。要调整默认抓取的指标或抓取间隔，详见[Kubernetes Monitoring 文档](https://grafana.com/docs/grafana-cloud/kubernetes-monitoring/configuration/?pg=blog&plcmt=body-txt)。

## pod 日志之外的收益

一旦你开始在 Grafana Cloud 里使用 Kubernetes Monitoring、并开始可视化 Kubernetes 日志，你还会获得一系列其他有用的功能。集群导航视图是一个可导航的嵌套集群界面，让用户能借助指标与日志之间的关联快速定位根因问题，同时还能看到 pod 级别的 Kubernetes 事件。

此外，预置的 dashboard 和告警规则让用户不必再花好几天做配置 dashboard 和告警这种苦活。想进一步了解 Kubernetes Monitoring，请[访问我们的 Kubernetes 解决方案页面](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)。

*如果你还没有在使用 Grafana Cloud —— 上手可观测性最简单的方式 ——* *[现在就注册，免费试用 Grafana Cloud Pro 14 天](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**，享受不限量的指标、日志、追踪和用户数，长期保留，以及一个 Enterprise 插件的使用权。*

## 总结

- **补的是 Kubernetes 的架构缺口，不是新造需求**：Kubernetes 只负责把容器的 stdout/stderr 写到节点本地文件并按策略轮转，从不负责聚合、索引和长期保留。所以「pod 日志」这件事必须有外部组件承担，托管方案的价值就是把选型、部署和容量规划一起包掉。
- **三个采集组件的分工要记清**：StatefulSet（指标 + 事件）、DaemonSet（pod 日志）、KSM chart（集群对象状态）。前两个是 Grafana Agent 的两种部署形态，其中 DaemonSet 天然保证每节点一份，是采集节点本地日志的正确形式。
- **默认值是估成本的锚点**：60 秒间隔、cAdvisor 与 kubelet 每节点各一个、KSM 单副本。集群规模一大，series 数量主要随节点数和 pod 数增长，10k series 的免费额度通常只够小集群或试用。
- **适用边界**：这是 Grafana Cloud 专属功能，不能直接搬到自建环境使用；自建等价物要自己拼 Grafana Agent + Loki + kube-state-metrics，并自己解决高可用与保留策略。
- **真正的差异化在关联而非采集**：日志采集本身不难，难的是让日志和指标说同一种语言。Loki 复用 Prometheus 的 label 模型，才让「从指标图表跳到对应 pod 的日志」成为一次普通过滤，而不是一次人工映射。

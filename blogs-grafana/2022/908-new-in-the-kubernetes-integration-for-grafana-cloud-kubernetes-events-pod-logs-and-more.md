# Grafana Cloud 的 Kubernetes 集成更新：Kubernetes events、Pod 日志等

> 原文标题：New in the Kubernetes integration for Grafana Cloud: Kubernetes events, Pod logs, and more
> 原文链接：https://grafana.com/blog/new-in-the-kubernetes-integration-for-grafana-cloud-kubernetes-events-pod-logs-and-more/
> 发布日期：2022-04-26

---

## 核心要点

- 这次更新给 Kubernetes 集成加了四件事：**Kubernetes events（beta）**、容器日志采集、指标基数（cardinality）削减、以及把 Agent 改为 **StatefulSet** 部署。
- events 只在 control plane 的 etcd 里保留 **1 小时**；用 Grafana Agent 内嵌的 **eventhandler** 集成 watch 这些事件并写入 Loki，才谈得上长期存储与回溯分析。
- Agent 默认部署从 Deployment 改为 **StatefulSet**，这样重启或崩溃后能保留 write-ahead log（WAL）与事件历史，从断点继续发送。
- 官方移除了 kubelet 的内部指标——它们贡献了 K8s 集成默认抓取集合里相当大一块基数（也就是成本），但日常运维几乎不用。
- 容器日志走 Agent 内嵌的 log collector，默认带上 `cluster`、`container`、`namespace` 等标签，因此开箱即可用 `{pod="pod_name"}` 查询。
- 该版本已在 Grafana Cloud 正式可用（GA），从托管 Grafana 实例的 **Walkthrough** 安装即可。

## 导读

这是一篇产品更新说明，但信息密度不低：它同时暴露了 Kubernetes 可观测性里两个长期痛点——事件只活一小时、日志与指标各在一边。文章给出的解法是把 events 与容器日志都收进 Grafana Agent，统一送进 Loki，再用 LogQL 的 metric queries 从日志里派生指标、配置告警；顺带解释了为什么要把 Agent 从 Deployment 换成 StatefulSet（为了 WAL）。如果你正在维护自建的 K8s 监控栈，这篇更新的价值在于它把「事件、日志、指标三者在同一个查询界面里对齐」这件事做成了默认配置。

---

Grafana Cloud 的 Kubernetes 集成帮助用户借助 [Grafana Agent](https://github.com/grafana/agent?pg=blog&plcmt=body-txt)轻松[监控核心 Kubernetes 指标并配置告警](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)——Grafana Agent 是我们轻量的可观测性数据采集器，专为把 metric、log、trace 数据发送到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 而优化。它把一组易于部署的 Agent manifest 与预构建的 dashboard、告警打包在一起。

自从我们[上次更新](https://grafana.com/blog/2021/12/02/new-in-the-kubernetes-integration-for-grafana-cloud-curated-dashboards-built-in-alerts-and-more/?pg=blog&plcmt=body-txt) Grafana Cloud 的 [Kubernetes 集成](https://grafana.com/docs/grafana-cloud/kubernetes/integration-kubernetes/?pg=blog&plcmt=body-txt)、为它加上新 dashboard、Kubernetes 首页、告警等内容以来，我们又增加了若干新特性。

本次更新包含以下增强：

- 支持 [Kubernetes events](https://grafana.com/docs/grafana-cloud/kubernetes/integration-kubernetes/events/?pg=blog&plcmt=body-txt)
- 支持采集容器日志并发送到 Grafana Cloud
- 降低[指标基数](https://grafana.com/blog/2022/02/28/how-to-manage-cardinality-with-out-of-the-box-dashboards-in-grafana-cloud/?pg=blog&plcmt=body-txt)
- 支持以 [StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) 方式部署 Agent，保留其 write-ahead log（WAL）与事件历史
- [Kubernetes-mixin](https://github.com/kubernetes-monitoring/kubernetes-mixin) 更新

想了解如何升级到最新版本，请参阅[更新 Kubernetes 集成](https://grafana.com/docs/grafana-cloud/kubernetes/integration-kubernetes/update/?pg=blog&plcmt=body-txt)的文档。

下图示意 events 与容器日志从集群到 Grafana 的完整链路：

![Grafana Agent 以 DaemonSet 形式跑在每个节点上：eventhandler 集成 watch API Server 里的事件，log collector tail 容器日志，两者都通过 remote_write 写入 Grafana Cloud Logs（Loki），最后在 Grafana 里用 LogQL 查询、派生指标并配置告警。](/images/posts/grafana/908-new-in-the-kubernetes-integration-for-grafana-cloud-kubernetes-events-pod-logs-and-more/01-events-logs-pipeline.svg)

## 支持 Kubernetes events（beta）

Kubernetes events 让你深入洞察集群的行为。它们由大多数 controller 发出，并被持久化到 control plane 的 etcd 存储中——但只保留一个小时。借助 Grafana Agent 内嵌的 [eventhandler 集成](https://grafana.com/docs/agent/latest/configuration/integrations/integrations-next/eventhandler-config/?pg=new-in-the-kubernetes-integration-for-grafana-cloud-kubernetes-events-pod-logs-and-more&plcmt=in-text)，你可以在事件发生时实时 watch 它们，并把它们发送到 Loki 这类 sink（例如 Grafana Cloud）做长期存储、查询与分析。

> 💡 **译注**：为什么不能直接查 etcd 里的 events？因为 Kubernetes 把它们当作短期诊断数据，默认只保留 1 小时（`--event-ttl`），而且事件是会被反复更新计数的对象（同一个事件重复发生时只累加 `count`），不是按时间追加的日志流。想在事后回答「昨天下午三点那个 Pod 为什么被 OOMKilled」，就必须在事件发生时就把它落成不可变的日志行——这正是 eventhandler 这个集成存在的理由。

你也许熟悉用 `kubectl get event` 或 `kubectl describe pod …` 输出的 Kubernetes events。现在你可以直接在 Grafana 里浏览、解析这份丰富的日志数据源，用 LogQL 强大的 [metric queries](https://grafana.com/docs/loki/latest/logql/metric_queries/?pg=blog&plcmt=body-txt) 功能从事件中生成指标，然后创建告警，在 Pod 被 OOM 杀掉或无法调度时收到通知。

![在 Grafana Explore 中查询 Kubernetes events，事件以日志行形式呈现](https://a-us.storyblok.com/f/1022730/14363f9edd/kubernetes-integration-grafana-cloud-log-data.png)

为了让你快速上手，我们在 K8s 集成首页 dashboard 上新增了 Events 面板：

![K8s 集成首页 dashboard 里新增的 Events 面板，汇总了集群中最近发生的事件](https://a-us.storyblok.com/f/1022730/939b9e7a4a/kubernetes-integration-grafana-cloud-events-panel.png)

我们还在 K8s 集成的各个 dashboard 面板上加了 [annotations](https://grafana.com/docs/grafana/latest/dashboards/annotations/?pg=blog&plcmt=body-txt)，这样你可以把资源使用量的变化与集群中的事件关联起来：

![dashboard 面板上的注解，把资源用量变化与集群事件对齐在同一时间轴上](https://a-us.storyblok.com/f/1022730/d1834830ee/kubernetes-integration-grafana-cloud-annotations.png)

这些注解可以用 Grafana 的 annotations 配置修改，也可以用 dashboard 顶部的开关整体关闭。

你可以用 [Grafana 的 Explore 视图](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt)开始浏览 Kubernetes events。默认情况下，事件带有 `job="integrations/kubernetes/eventhandler"` 标签。你可以在 Agent 配置里改掉它：

![Grafana Agent 配置中 eventhandler 集成与 job 标签的定义](https://a-us.storyblok.com/f/1022730/61a340c8bd/kubernetes-integration-grafana-cloud-agent-configuration.png)

最后，在 Kubernetes 集成的安装向导里，我们已经默认启用了这个集成。要关闭它，删掉所提供 Agent ConfigMap 里的 `integrations` 配置段即可。

## 采集并发送容器日志

现在你可以借助 Grafana Agent 内嵌的 [log collector](https://grafana.com/docs/agent/latest/configuration/logs-config/?pg=blog&plcmt=body-txt)，无缝采集全部容器日志并发送到 [Grafana Cloud Logs](https://grafana.com/products/cloud/features/?pg=new-in-the-kubernetes-integration-for-grafana-cloud-kubernetes-events-pod-logs-and-more&plcmt=in-text#cloud-logs)。

要开始发送日志，请进入 Kubernetes 集成的 setup 页面，按快速上手说明把预配置好的 Agent manifest 部署到集群里。这会滚动出一个由 Grafana Agent 组成的 DaemonSet，它们 tail 容器日志、打上一组便于查询的标签，并通过 `remote_write` 把日志条目写到 Cloud Logs，用于存储、分析和查询。

![Kubernetes 集成 setup 页面中部署 Agent DaemonSet 以采集日志的指引](https://a-us.storyblok.com/f/1022730/5ca2bb9754/kubernetes-integration-grafana-cloud-shipping-logs.png)

你可能需要按自己的查询/分析场景调整 Agent 配置，但默认情况下你可以直接用 `{pod="pod_name"}` 查看某个 Pod 的日志。类似地，`cluster`、`container`、`namespace` 这几个标签也开箱即用地配置好了，方便查询。

接着，利用 LogQL 强大的 metric queries 功能，你可以从日志生成指标，也可以创建告警，在工作负载表现不如预期时收到通知。

最后，你可以在 Explore 里用 Grafana 的“split”功能把指标与日志关联起来。用法是：进入 Explore，查询一个 Prometheus 指标，然后点击 **Split**，在分屏里选择 Loki 数据源。指标查询里的标签会被传递到 Loki 分屏的查询里，这样你就能并排查看某个指标和它对应的日志：

![Explore 分屏：左侧是 Prometheus 指标，右侧是对应的 Loki 日志](https://a-us.storyblok.com/f/1022730/eb86fe4fad/kubernetes-integration-grafana-cloud-loki-split-pane.png)

想进一步了解如何用 Grafana Cloud 关联 metrics、logs 和 traces，可以点播观看我们的[关联（Correlation）网络研讨会](https://grafana.com/go/webinar/correlate-your-metrics-logs-and-traces-with-the-grafana-stack/?pg=blog&plcmt=body-txt)。

## 更多 Kubernetes 集成更新

### 降低指标基数

我们移除了 kubelet 的内部指标。这些指标给 K8s 集成默认抓取的指标集合贡献了大量基数（也就是成本），而它们在日常运维中很少被用到。

一如既往，Kubernetes 集成的默认配置里带了一份方便的指标 allowlist，让集成整体更省钱。有了这些改动，用 Grafana Cloud 监控 Kubernetes 集群的性价比会更高。

> 💡 **译注**：kubelet 暴露的 `kubelet_*` 系列里有大量按容器运行时、按 volume、按 CPU 拓扑细分的指标，每一个独特标签组合都是一条独立时间序列。默认抓全量时，这类“看起来很多、实际没人看”的序列会迅速抬高存储与查询成本——砍掉它们是这类集成最常见的降本手段，而不是去动真正关键的业务指标。

### Agent 使用 StatefulSet

我们把默认的 Agent manifest 从 Deployment 改成了用 [StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) 运行 Agent。

这使 Agent 能在重启和崩溃后保留自己的 write-ahead log，并在出问题时从上次中断的地方继续。

### Kubernetes mixin 更新

Grafana Cloud 的 Kubernetes 集成在很大程度上依赖上游的 [Kubernetes OSS mixin 项目](https://github.com/kubernetes-monitoring/kubernetes-mixin)。我们引入了最新的改动与 bug 修复（其中一部分由我们贡献），因此你可以用上上游项目最新鲜的更新。

一如既往，我们感谢维护 Kubernetes mixin 的活跃开源开发者社区，我们会继续支持并贡献这个项目，同时添加新的开源特性，让所有人的 Kubernetes 可观测性都更好。

## Kubernetes 集成的下一步

我们的工程团队正在努力让[现有的 Grafana Cloud 集成](https://grafana.com/docs/grafana-cloud/integrations/?pg=blog&plcmt=body-txt)（例如 node-exporter、MySQL 集成等）也能以 Kubernetes 作为平台运行。

Agent Operator 最近增加了用 Custom Resource Definitions（CRD）管理[集成](https://github.com/grafana/agent/pull/1598)的能力，我们很快会把这些改动带进更易用的上手体验里。

我们还在努力构建下一代 Kubernetes 监控方案，它建立在当前集成的优势之上。下一个版本会带来新的视图，帮你顺畅地浏览集群里的工作负载（灵感来自 [K9s](https://k9scli.io/) 这类工具），并快速跳到相关的告警、指标与日志。下面是个不太算“偷跑”的预览：

![下一代 Kubernetes 监控视图预览一：按工作负载浏览集群资源](https://a-us.storyblok.com/f/1022730/152b4446c4/kubernetes-integration-grafana-cloud-preview1.png)

![下一代 Kubernetes 监控视图预览二：从工作负载直接跳到告警、指标与日志](https://a-us.storyblok.com/f/1022730/434076c603/kubernetes-integration-grafana-cloud-preview2.png)

## 开始使用 Grafana Cloud 的 Kubernetes 集成

新版 Kubernetes 集成已在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中正式可用（generally available）。现在就可以从你的托管 Grafana 实例里用 **Walkthrough** 安装它。

如果你已经在运行这个集成并希望升级，请参阅我们的[更新 Kubernetes 集成](https://grafana.com/docs/grafana-cloud/kubernetes/integration-kubernetes/update/?pg=blog&plcmt=body-txt)文档。

想了解所有包含的功能以及更多配置说明，请参阅 [Kubernetes 集成文档](https://grafana.com/docs/grafana-cloud/kubernetes/integration-kubernetes?pg=blog&plcmt=body-txt)。

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——*[*立即注册，免费试用 Grafana Cloud Pro 14 天*](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)*，享受不限量的 metrics、logs、traces 和用户数、长期保留，以及一个 Enterprise 插件的使用权。*

---

## 总结

- **events 的价值不在“看”，而在“留”**：K8s 只保留 1 小时 events，把它落成 Loki 里的日志行之后，才有跨天回溯、从事件派生指标、以及基于事件的告警这三件事。
- **日志采集的默认标签决定了查询体验**：`cluster`/`container`/`namespace` 开箱即用，意味着你不需要先写一套 relabel 规则才能查 `{pod="x"}`，这是集成类产品最容易做错的地方。
- **StatefulSet 不只是部署形式**：换成 StatefulSet 是为了让 WAL 落在稳定存储上，从而在 Agent 重启后不丢待发送数据——这对 events 这类短窗口数据尤其关键。
- **降本靠删指标，不靠删功能**：移除 kubelet 内部指标说明了一个通用判断——先砍“基数大但没人查”的序列，比压缩真正在用的指标安全得多。
- **一个查询界面是最终目标**：dashboard 注解、Explore 分屏、LogQL 派生指标三件事共同指向同一个目标：让指标、日志、事件在同一时间轴上对齐，排障时不用换工具。

一句话概括：这次更新的实质是把「事件只活一小时」和「日志指标各在一处」这两个老问题，用 Agent 的默认配置一次性解决掉。

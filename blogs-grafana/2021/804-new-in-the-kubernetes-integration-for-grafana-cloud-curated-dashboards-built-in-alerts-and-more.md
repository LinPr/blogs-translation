# Grafana Cloud 的 Kubernetes 集成新进展：精选仪表盘、内置告警与更多

> 原文标题：New in the Kubernetes integration for Grafana Cloud: curated dashboards, built-in alerts, and more
> 原文链接：https://grafana.com/blog/new-in-the-kubernetes-integration-for-grafana-cloud-curated-dashboards-built-in-alerts-and-more/
> 发布日期：2021-12-03

---

## 核心要点

- Kubernetes 集成新增按「工作负载资源用量」与「集群运维」两大用例组织的仪表盘，前者含 7 个层级（多集群 → 集群 → 命名空间 → 节点 → Pod/容器 → 工作负载），层级之间可点击跳转。
- 集成的 Grafana Agent 配置现在自带 `metric_relabel_configs` 指标白名单，默认丢弃白名单外的所有指标；这份白名单是可选的，删掉该配置段即恢复全量采集。
- 新增内置告警三类：应用类（Pod crash loop、Deployment/DaemonSet 未调度或未完成 rollout）、资源类（CPU/内存超卖、配额使用率）、系统与 kubelet 类。
- 本次发布直接引入上游 `kubernetes-mixin` 项目的一个子集，并回馈了若干修复；该上游已有 140 多位贡献者。
- 容器日志暂需手动按 Grafana Agent Logs Quickstart 部署 DaemonSet 采集，集成未来会把日志与关联配置做成开箱即用。
- 从旧版升级必须先卸载当前集成再通过 walkthrough 重装，不能原地升级。

## 导读

这篇是 Grafana Cloud Kubernetes 集成在 2021 年 5 月首发之后的第一次大更新，回答的是「装了 Agent 之后我到底该看哪些面板、该收到哪些告警」这个落地问题。文章按两类运维者最常问的问题组织内容——资源到底被谁吃掉、集群组件是否健康——并顺带说明了白名单与 kube-state-metrics 这两处容易被忽略的配置。读完你能判断这套集成是否覆盖自己的场景，以及升级时需要注意哪些不可逆的操作顺序。

---

今年 5 月，我们发布了 [Kubernetes 集成](https://grafana.com/blog/2021/05/19/easily-monitor-and-alert-on-your-kubernetes-clusters-with-the-new-grafana-cloud-integration/?pg=new-in-the-kubernetes-integration-for-grafana-cloud-curated-dashboards-built-in-alerts-and-more&plcmt=in-text)，帮助用户借助 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=in-text) 轻松监控 Kubernetes 集群核心指标并配置告警。Grafana Agent 是我们轻量的可观测性数据采集器，专门为把指标、日志和链路数据发送到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 而优化。

该集成让 Grafana Cloud 用户可以对 Kubernetes 集群指标进行[监控与告警](https://grafana.com/blog/2021/11/19/a-3-step-guide-to-troubleshooting-and-visualizing-kubernetes-with-grafana-cloud/?pg=blog&plcmt=body-txt)。自最初版本发布以来，我们不断加入新功能与增强，帮助用户走得更远。

## 安装 Kubernetes 集成

要安装 Kubernetes 集成，请在你的托管 Grafana 实例中使用 **Walkthrough**：

更多信息请参阅 [Kubernetes 集成文档](https://grafana.com/docs/grafana-cloud/kubernetes/integration-kubernetes/?pg=blog&plcmt=body-txt)。

要从旧版本升级，请先通过 **Integrations Management** 卸载当前版本的 Kubernetes 集成，再用 walkthrough 插件重新安装。更多信息请参阅 [Kubernetes 文档](https://grafana.com/docs/grafana-cloud/kubernetes/integration-kubernetes/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：为什么升级要先卸载再重装，而不是像普通应用那样替换版本？因为这套集成的实质产物是「写进你集群里的 Grafana Agent 配置」——采集规则、relabel 规则、告警规则和仪表盘都是安装时一次性生成的静态资产。原地升级无法保证旧配置被正确覆盖，反而容易留下两套规则互相冲突（例如重复的 scrape job 或已废弃的指标名）。卸载重装让配置从已知的干净状态重新生成，代价是安装期间采集会短暂中断，这也是为什么官方把它写成明确的操作顺序而不是自动迁移。

## Kubernetes 集成的新内容

### 1. 仪表盘

本次更新包含的仪表盘突出了两个主要用例。这两个用例覆盖了众多 Kubernetes 运维者共同关心的典型问题与洞察：

#### 监控工作负载资源用量

这组仪表盘用于探查运行在 Kubernetes 集群中的工作负载的健康状况、性能与资源用量。

它包含 7 个仪表盘，可按以下层级逐层下钻资源用量：

- 多集群
- 集群
- 命名空间（按 Pod 维度）
- 命名空间（按工作负载维度，例如 Deployment 或 DaemonSet）
- 节点
- Pod 与容器
- 工作负载（Deployment、DaemonSet、StatefulSet 等）

这些仪表盘内含指向子对象的链接，因此你可以从集群跳到命名空间，再跳到 Pod，最后跳到容器。配合相应的告警，这些仪表盘有助于确保你的 Kubernetes 工作负载健康、性能符合预期，并遵守各自的资源 limits 与 requests。

#### 监控集群运维

这组仪表盘用于探查集群组件的健康状况与性能。它包含：

- **Kubernetes / Kubelet**：帮助你了解各节点上 Kubelet 的性能，并提供实用的汇总指标，例如某个节点上运行中的 Pod、容器与卷的数量
- **Kubernetes / Persistent Volumes**：帮助你了解已配置的 PersistentVolume 的使用情况

### 2. Kubernetes 主页

Kubernetes 集成现在包含一个主首页，方便你浏览这组精选仪表盘。

两个面板分别突出上述两个用例对应的仪表盘：

- **Resource consumption visibility**：探查工作负载的资源利用率、资源争抢与承诺量（requests 和 limits）。你可以从多个角度探索这些数据，从命名空间到节点，再到 Deployment、StatefulSet、DaemonSet 等工作负载对象。
- **Cluster operations visibility**：深入了解集群组件的运维情况，重点关注 Kubelet 的运维与资源消耗，以及 PersistentVolume 的性能。

### 3. 容器日志

在首页仪表盘左上角的面板中，你会看到指向 [Grafana Agent Logs Quickstart](https://grafana.com/docs/grafana-cloud/quickstart/agent-k8s/k8s_agent_logs/?pg=blog&plcmt=body-txt) 的链接，它会告诉你如何以 DaemonSet 形式部署 Grafana Agent 来采集容器与 Pod 日志。随后你可以把这些日志与 Pod 及应用的指标[关联起来](https://grafana.com/go/webinar/intro-to-monitoring-kubernetes/?pg=blog&plcmt=body-txt)。

不久的将来，Kubernetes 集成会把容器日志采集与关联做成开箱即用。

要了解如何使用 Grafana Agent 采集 Pod 日志，请参阅 [Grafana Agent Logs Quickstart](https://grafana.com/docs/grafana-cloud/quickstart/agent-k8s/k8s_agent_logs/?pg=blog&plcmt=body-txt)。

### 4. 告警

Kubernetes 集成现在为关键集群指标内置了若干告警：

- 应用类告警会通知你 Pod 反复崩溃重启、Deployment 与 DaemonSet 未能被调度或未能完成 rollout 等问题。
- 资源类告警会通知你 CPU 与内存超卖情况，以及配额使用率。
- 系统与 kubelet 类告警会提示 Kubernetes 集群的运维问题。

更多信息请参阅 [Kubernetes 集成文档](https://grafana.com/docs/grafana-cloud/kubernetes/integration-kubernetes/?pg=new-in-the-kubernetes-integration-for-grafana-cloud-curated-dashboards-built-in-alerts-and-more&plcmt=in-text#alerting-rules/?pg=blog&plcmt=body-txt)。

### 5. kube-state-metrics

要理解集群整体健康状况并优化资源分配，一个关键在于知道有多少可用容量已被 requests 与 limits 承诺出去。

集成现在包含为集群接入 [kube-state-metrics](https://github.com/kubernetes/kube-state-metrics) 的说明。kube-state-metrics 提供 Pod requests 与 limits 相关的数据，以及 Kubernetes 对象指标。资源类仪表盘会以方便的方式呈现这些指标，帮助你可视化集群中的资源分配。

### 6. 预配置指标白名单

Kubernetes 可观测性的一个挑战是指标数量激增与极高的指标基数（cardinality）。

由 Kubernetes 集成生成的 Grafana Agent 配置现在带有 `metric_relabel_configs`，用于把集成仪表盘、告警与 recording rules 所用到的指标列入白名单。其他所有指标默认被丢弃。白名单是可选的，从 Agent 配置中删除 `metric_relabel_confgs` 配置段即可轻松去掉。

取决于集群规模与负载，Kubernetes 集成可能产生大量活跃序列（active series）。借助预配置白名单，你只会发送驱动该集成及其告警所需的指标。

下图示意这套集成的采集与过滤发生在哪一侧：

![Grafana Agent 以 DaemonSet 采集 kubelet/cAdvisor 与 kube-state-metrics，白名单在 Agent 侧过滤后才 remote_write 到 Grafana Cloud，未收录的指标不会离开集群。](/images/posts/grafana/804-new-in-the-kubernetes-integration-for-grafana-cloud-curated-dashboards-built-in-alerts-and-more/01-metrics-pipeline.svg)

更多信息请参阅 [Kubernetes 集成文档](https://grafana.com/docs/grafana-cloud/kubernetes/integration-kubernetes/?pg=new-in-the-kubernetes-integration-for-grafana-cloud-curated-dashboards-built-in-alerts-and-more&plcmt=in-text#metrics-and-usage)。

> 💡 **译注**：为什么默认丢弃而不是默认全收？因为 Prometheus 生态的指标成本按「活跃序列」计价，而 Kubernetes 是出了名的高基数来源——每个 Pod、每个容器的每个指标标签组合都是一条独立序列，一次横向扩容就可能让序列数翻倍，而其中大部分（例如各类 runtime 内部计数器）没有任何面板或告警会用到。默认拒绝 + 白名单把成本上限锁在「集成实际消费的指标」这一确定集合上，缺点是自定义面板里想用的指标会静默消失，排查时容易误以为是 Agent 故障。原文那个 `metric_relabel_confgs` 是原始博文的拼写，真实配置键是 `metric_relabel_configs`。

## 与社区对齐

如果没有围绕[开源 Kubernetes mixin](https://github.com/kubernetes-monitoring/kubernetes-mixin) 的活跃社区的大量贡献，这个集成不可能存在。

这个集成的第一个版本深受该上游项目启发。本次发布中，我们通过直接引入上游 mixin 的一个子集，进一步与社区对齐。在这个过程中，我们发现了一些小问题，修复后已合并回上游仓库。

我们致力于帮助改进与维护这个 mixin，也由衷感谢 140 多位（还在增加）贡献者的工作！

## Kubernetes 集成的下一步

不久的将来，你可以期待 Kubernetes 集成与其他 Grafana Cloud 集成协同工作，例如 MySQL 集成、Linux Node 集成（node-exporter），以及我们不断扩展的系统专属集成目录。此外，还会有更多 Kubernetes 专属集成，帮助你监控集群运维并对其告警。

[Grafana Agent Operator](https://grafana.com/docs/agent/latest/operator/?pg=blog&plcmt=body-txt) 很快会成为在 Kubernetes 集群中管理与部署 Grafana Agent 的默认方式。它目前支持指标与日志，链路与集成支持正在积极开发中。

我们也在把 Agent 的日志与链路配置构建进集成中，让你更容易用上 Grafana Cloud 三大可观测性支柱。你将能以无痛的配置体验，在指标、日志与链路之间无缝关联。

这只是开始。如果你希望看到某个特定功能、希望纳入某个用例，或者发现仪表盘里有恼人的缺陷，请通过 [Grafana Cloud 门户](https://grafana.com/profile/org/?pg=blog&plcmt=body-txt) 提交支持工单，或加入 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=blog&plcmt=body-txt) 中的 [#integrations](https://grafana.slack.com/app_redirect?channel=C02258LJ6HY) 频道告诉我们。

## 立即开始

新版本的 Kubernetes 集成已在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 中正式可用。今天就在你的托管 Grafana 实例里用 Walkthrough 安装它。

想了解更多包含的功能并查找额外的配置说明，请参阅 [Kubernetes 集成文档](https://grafana.com/docs/grafana-cloud/kubernetes/integration-kubernetes?pg=new-in-the-kubernetes-integration-for-grafana-cloud-curated-dashboards-built-in-alerts-and-more&plcmt=in-text) 与 [Kubernetes 解决方案页面](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)。

*如果你还没有在使用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)——我们那个把指标、日志、链路与 Grafana 组合在一起的可组合可观测性平台——我们提供永久免费套餐和可定制的付费套餐，覆盖各种用例。今天就来[免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)吧！*

---

## 总结

- **这套集成的价值在于「层级下钻」而不是单张大盘**：7 层仪表盘靠 links 串起来，从多集群一路点到容器；如果你只导入其中一张，跳转链接会指向不存在的 dashboard，务必整组安装。
- **白名单是成本与灵活性的直接交换**：默认丢弃白名单外指标，能显著压住活跃序列数，但自定义查询里的冷门指标会不告而别。想保留它们，要么改 `metric_relabel_configs`，要么整体移除该配置段。
- **kube-state-metrics 不是可选项**：requests/limits 与资源承诺量全部来自它，没装就只有使用量、看不到「承诺了多少」，资源超卖类告警也会失效。
- **升级是卸载 + 重装**：升级前先确认现有 Agent 配置里有没有手工改动，重装会用生成配置覆盖它们。
- **2021 年这次版本里容器日志仍需手工接入**，文章自己也说日志与关联将在「不久的将来」开箱即用——把它当成待办，而不是已交付能力。

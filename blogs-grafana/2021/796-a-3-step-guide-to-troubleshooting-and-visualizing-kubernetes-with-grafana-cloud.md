# 用 Grafana Cloud 排查并可视化 Kubernetes 的三步指南

> 原文标题：A 3-step guide to troubleshooting and visualizing Kubernetes with Grafana Cloud
> 原文链接：https://grafana.com/blog/a-3-step-guide-to-troubleshooting-and-visualizing-kubernetes-with-grafana-cloud/
> 发布日期：2021-11-20

---

## 核心要点

- 三步走完 Kubernetes 可观测性接入：在 Grafana Cloud 里装 Kubernetes integration → 用 Grafana Agent 抓取 kubelet、cadvisor 等端点 → 直接打开预置仪表盘看数据。
- 抓取由 Grafana Agent 承担，它内置了 kubelet、cadvisor 等目标，省掉了在 Prometheus Operator 里手写一堆自定义配置的工作。
- 开箱即用的仪表盘分两条访问路径：**资源消耗可见性**（pod、namespace、cluster 三级计算资源）与**集群运维可见性**（persistent volume、kubelet）。
- 除指标外，还能再部署额外的 Agent 来采集日志与 trace，日志和 trace 各有独立的 quickstart 指南可参考。
- Kubernetes integration 对**所有** Grafana Cloud 用户开放，是 40 多个自带可用仪表盘、实时告警与现成配置的 integration 之一。
- 当时日志/trace 的接入仍需手工改配置片段，官方表示后续会继续简化。

## 导读

这篇文章回答的是一个很具体的问题：手上有一个 Kubernetes 集群，怎样用最少的配置把它接进 Grafana Cloud，并且马上能查问题。答案被拆成三步——装 integration、配 Agent 抓指标、看仪表盘，每一步都对应 Grafana Cloud 控制台里的一次操作。文章还顺带列出了安装完成后能拿到哪些仪表盘、分别看什么，以及指标之外的日志与 trace 该怎么接。读完你可以动手接一个集群，也能判断现有 integration 是否值得升级到新版本。

---

早在今年 5 月，我们[发布了 Kubernetes integration](https://grafana.com/blog/2021/05/19/easily-monitor-and-alert-on-your-kubernetes-clusters-with-the-new-grafana-cloud-integration/?pg=blog&plcmt=body-txt)，帮助用户用 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=body-txt) 轻松监控和告警核心 Kubernetes 集群指标。Grafana Agent 是我们的轻量级可观测性数据采集器，专为把指标、日志和 trace 数据发往 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 而优化。此后我们又做了一些改进，帮客户走得更远。

本指南将展示用 Grafana Cloud 排查 Kubernetes 集群问题并配置告警有多简单，同时介绍如果你已经在用 k8s integration，值得一试的[全部新特性](https://grafana.com/blog/2021/12/02/new-in-the-kubernetes-integration-for-grafana-cloud-curated-dashboards-built-in-alerts-and-more/?pg=blog&plcmt=body-txt)。

## 第 1 步：在 Grafana Cloud 中获取 Kubernetes integration

配置这个 integration 又快又简单。在 Grafana Cloud 首页界面，点击菜单栏上的闪电状 integrations 图标，然后在 **Onboarding** 标签页下选择「Walkthrough」。

搜索 Kubernetes，然后点击安装。

## 第 2 步：配置 Agent 抓取指标

Kubernetes integration 的工作原理是通过 Grafana Agent 采集指标。

Agent 被配置为定期抓取你 Kubernetes 集群中的目标，例如 kubelet、cadvisor 等，从而免去了使用 Prometheus Operator 时那些繁琐的自定义配置。

> 💡 **译注**：为什么「一个 Agent 顶掉一堆 Operator 配置」在托管场景里是决定性差异？Prometheus Operator 的用法是声明 `ServiceMonitor` / `PodMonitor` 这类 CRD，每个抓取目标都要写选择器、端口、路径、relabel 规则，而且这些 CRD 只对集群内的 Prometheus 生效——要把数据送到外部服务，还得再配 `remote_write` 和鉴权。托管 integration 把「抓什么」固化成一个版本化的默认配置，用户只需要提供集群凭证和推送端点；代价是默认配置之外的目标要自己补，这也是原文提到日志/trace 仍需手改配置的原因。选择时值得权衡的是：默认配置覆盖了你的关注面就赚到，覆盖不到则会陷入「比 Operator 更别扭」的改配置过程。

按引导式配置和提供的代码片段完成安装过程。

至此，你已经把 Agent 部署进集群，并配置它抓取 kubelet 与 cadvisor 端点，这些抓取到的指标正在被发送到 Grafana Cloud。

除了指标之外，你还可以参照下面这些 quickstart 指南，部署额外的 Agent 来采集 Kubernetes 集群中的日志和 trace：

- [Grafana Agent Logs Kubernetes quickstart 指南](https://grafana.com/docs/grafana-cloud/quickstart/agent-k8s/k8s_agent_logs/?pg=a-3-step-guide-to-troubleshooting-and-visualizing-kubernetes-with-grafana-cloud&plcmt=in-text#grafana-agent-logs-kubernetes-quickstart/?pg=blog&plcmt=body-txt)
- [Grafana Agent Traces Kubernetes quickstart 指南](https://grafana.com/docs/grafana-cloud/quickstart/agent-k8s/k8s_agent_traces/?pg=blog&plcmt=body-txt)

注意：目前这一步仍需手工修改配置片段，但我们希望将来也能让它更简单，敬请期待更多配置层面的改进。

## 第 3 步：开始使用 Kubernetes 仪表盘

安装完 integration 之后，你就能访问一批仪表盘，用来可视化正在被采集的数据。

### Kubernetes integration 主页仪表盘

从 (Home) Kubernetes integration 开始。这个「主页」风格的仪表盘提供了两条「路径」，按你关心的内容把你带到若干预构建仪表盘：

1. **资源消耗可见性：** 不同层级的计算资源仪表盘，包括 pod、namespace 和 cluster
2. **集群运维可见性：** persistent volume 与 kubelet 仪表盘

### Cluster 仪表盘

通过可视化 CPU 与内存利用率、requests、limits 等关键指标，监控跨集群的资源消耗。

### Namespace/workload 仪表盘

可视化跨 namespace/workload 的资源消耗。

### Kubelet 仪表盘

来自 Kubelet 数据源的高层 Kubernetes 运维指标。

### Persistent volumes 仪表盘

监控并对 persistent volume 指标（例如磁盘与 inode 使用量）告警。

下图是这套 integration 的数据链路：

![Grafana Agent 在集群内抓取 kubelet 与 cadvisor，指标以 remote_write 推到 Grafana Cloud，再由预置仪表盘按资源消耗与集群运维两条路径展示。](/images/posts/grafana/796-a-3-step-guide-to-troubleshooting-and-visualizing-kubernetes-with-grafana-cloud/01-agent-scrape.svg)

## 开始使用 Kubernetes integration

Kubernetes integration 对所有 Grafana Cloud 用户开放，它只是随附可用仪表盘、实时告警与现成配置的 40 多个 integration 之一。

想了解更多，请查看 ObservabilityCON 2021 上关于 Grafana Cloud 的 [Kubernetes](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)、[Datadog](https://grafana.com/solutions/datadog/visualize/?pg=blog&plcmt=body-txt) 和 [AWS CloudWatch](https://grafana.com/blog/2021/11/17/2021/11/17/grafana-aws-cloudwatch-integration/?pg=blog&plcmt=body-txt) integration 的[会议场次](https://grafana.com/go/observabilitycon/2021/metrics-solutions/?pg=blog&plcmt=body-txt)。

如果你还没有在用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，我们有一个确实有用的免费额度：包含 10k Prometheus 指标、50GB Loki 日志、50GB Tempo trace，以及三个用户。现在就可以[免费注册](https://grafana.com/auth/sign-up/?pg=blog&plcmt=body-txt)！

想了解更多关于用 Kubernetes integration 做监控与告警的信息，请[查看我们的文档](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-kubernetes/?pg=blog&plcmt=body-txt)以及 [Kubernetes 解决方案页](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)。

我们也很想听到你的反馈！欢迎加入 [Grafana Labs Community Slack](https://grafana.slack.com/?pg=blog&plcmt=body-txt) 里的 [#integrations 频道](https://grafana.slack.com/archives/C02258LJ6HY)。

*Grafana Cloud 是上手指标、日志、trace 和仪表盘最省力的方式。我们提供慷慨的永久免费额度，以及覆盖各种使用场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **三步的分界点不是工具，而是数据流向：** 第 1 步在控制台建 integration（拿到配置与凭证），第 2 步在集群里让 Agent 抓取并推送，第 3 步才是看板与告警。卡住时按这个顺序定位，通常能立刻判断是权限、抓取目标还是查询端的问题。
- **Agent 替代了手写 Prometheus Operator 配置。** kubelet、cadvisor 这些抓取目标由 integration 预置，代价是灵活性——想加非标准目标还得改配置片段，这一点作者也明确承认。
- **仪表盘按「谁来看」分类。** 资源消耗（pod → namespace → cluster）服务于业务与应用团队，集群运维（kubelet、persistent volume）服务于平台团队，两条路径用同一个主页仪表盘分流。
- **指标只是起点。** 日志和 trace 需要额外部署 Agent，走各自的 quickstart，且当时仍要手工编辑配置，别指望一步到位。
- **适用边界：** 这篇是 2021 年的 Grafana Cloud 托管 integration 流程，界面路径与 40+ integration 的说法都会变；自建 Grafana 或非 Cloud 环境不能直接照搬，需要自己搭 Agent 与存储后端。
- **容易踩的坑：** 只装 integration 不验证抓取，会看到空白仪表盘——先确认 Agent 已在集群内 Running，再确认推送端点与凭证无误。

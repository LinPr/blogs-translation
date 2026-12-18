# Grafana Cloud 的 2022：年度回顾

> 原文标题：Grafana Cloud 2022: Year in review
> 原文链接：https://grafana.com/blog/grafana-cloud-updates-2022/
> 发布日期：2022-12-30

---

## 核心要点

- 2022 年 Grafana Cloud 把开源 LGTM 栈托管成「有主见的」（opinionated）集成平台，并新增 solutions、integrations 与区域可用性，从产品走向全球化服务。
- Kubernetes Monitoring 7 月上线，把此前的 Kubernetes 集成升级成覆盖全部套餐（含永久免费版）的解决方案，月活用户已超过 1,000。
- 事件响应工具集 IRM 成型：Grafana Alerting 随 9.0 成为默认告警系统，Grafana OnCall 年初 GA，Grafana Incident 9 月 GA。
- 集成目录超过 50 个基础设施集成，覆盖 GitLab、Raspberry Pi 等，并与 Confluent Cloud、HashiCorp Vault 建立合作。
- 与 Cilium 的创造者 Isovalent 联手，并落地 Cilium Enterprise 集成，把 eBPF 网络可观测性接进 Grafana Cloud。
- 日志成为集成重点：Linux、Windows、MySQL、Docker 等热门集成默认支持日志，另新增 Heroku 与 CloudWatch 日志接入。

## 导读

这篇回顾回答的是「Grafana Cloud 这一年除了跟着开源的 LGTM 一起升级，还做了什么」。主线有三条：把 Kubernetes 监控做成开箱即用的解决方案、把告警 / 值班 / 故障管理拼成一个统一的 IRM 栈、把集成目录扩到 50+ 并强化日志采集。文中穿插了客户与用量数据，能帮你判断这些能力当前的成熟度。文中也交代了与 Isovalent 联手带来的 Cilium Enterprise 集成 —— 这是理解 Grafana 后续 eBPF 路线的一个起点。

---

每当今年我们为[开源 LGTM 栈](https://grafana.com/blog/2022/12/28/grafana-labs-open-source-projects-2022/?pg=grafana-cloud-updates-2022&plcmt=in-text)引入每一项新更新和新特性时，我们也同步增强了 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) —— 这套托管服务由 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 承载日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 负责可视化、[Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 承载 trace、[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 承载指标。

借助 Grafana Cloud，「我们把开源体验打磨成了一个易用、有主见、集成化的平台，」Grafana Labs 技术副总裁 Tom Wilkie 在 [ObservabilityCON 2022 主题演讲](https://grafana.com/about/events/observabilitycon/2022/?pg=blog&plcmt=body-txt)中说。「它真正面向的是那些没有时间和专业知识去自己拼装 DIY 方案的人。但它依然由你所熟悉和喜爱的那些开源项目驱动。」

> 💡 **译注**：Wilkie 说的「有主见」（opinionated）并不是贬义，指平台替你做了默认决策 —— 默认抓哪些指标、默认 dashboard 长什么样、默认保留多久 —— 你换来的是开箱可用，代价是偏离默认路径时要额外配置。这正是托管服务与「自己拿 Helm chart 装一套」的核心区别。

今年我们还新增了 [solutions](https://grafana.com/solutions/?pg=blog&plcmt=body-txt)、[integrations](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/?pg=blog&plcmt=body-txt)，并升级了 Grafana Cloud 的使用体验，同时扩展托管服务，让我们的云端可观测性平台[在世界各地都能用](https://grafana.com/docs/grafana-cloud/account-management/regional-availability/?pg=blog&plcmt=body-txt)。

以下是 2022 年我们让 Grafana Cloud 更上一层楼的一些方式。

## Grafana Cloud 中的 Kubernetes Monitoring

今年我们把最初的 Kubernetes 集成增强为一个更丰富、更贴近场景的 [Kubernetes Monitoring 解决方案](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)，它在 Grafana Cloud 的所有套餐中都可用，包括我们的永久免费套餐。（今天就[注册一个免费的 Grafana Cloud 账户](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！）

在 Kubernetes Monitoring 解决方案里，我们构建了一个 React 应用，让你可以在工作负载、命名空间和[节点](https://grafana.com/blog/2022/10/25/how-to-monitor-the-health-and-resource-usage-of-kubernetes-nodes-in-grafana-cloud/?pg=grafana-cloud-updates-2022&plcmt=in-text)之间导航，从而理解应用在 Kubernetes 内部的行为。这个开箱即用的方案还包含一套精心挑选的指标、[即时 Kubernetes 日志](https://grafana.com/blog/2022/07/26/introducing-instant-kubernetes-logging-with-kubernetes-monitoring-in-grafana-cloud/?pg=grafana-cloud-updates-2022&plcmt=in-text)和预置 dashboard，让你能轻松开始对 Kubernetes 集群做可视化与告警。

Kubernetes Monitoring [在 7 月上线](https://grafana.com/blog/2022/07/13/introducing-kubernetes-monitoring-in-grafana-cloud/?pg=grafana-cloud-updates-2022&plcmt=in-text)，目前月活用户超过 1,000，其中也包括 Grafana Labs 自己的团队。

想了解更多，请访问我们的 [Kubernetes Monitoring 解决方案页面](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)，或阅读[Kubernetes Monitoring 入门](https://grafana.com/solutions/kubernetes/kubernetes-monitoring-introduction/?pg=blog&plcmt=body-txt)。你也可以参考 [Kubernetes Monitoring 文档](https://grafana.com/docs/grafana-cloud/kubernetes-monitoring/?pg=blog&plcmt=body-txt)，或点播观看我们的「[Kubernetes monitoring out of the box with Grafana Cloud](https://grafana.com/go/webinar/kubernetes-monitoring-with-grafana-cloud/?pg=blog&plcmt=body-txt)」网络研讨会。

## 新的事件管理与响应（IRM）工具

Grafana 天然处在[事件响应管理（IRM）](https://grafana.com/irm/?pg=blog&plcmt=body-txt)的中心位置。随着 [Grafana Cloud 上的 Grafana OnCall](https://grafana.com/products/oncall/?pg=blog&plcmt=body-txt)、[Grafana Incident](https://grafana.com/products/incident/?pg=blog&plcmt=body-txt)的发布，以及对 [Grafana Alerting](https://grafana.com/products/alerting/?pg=blog&plcmt=body-txt)的持续增强，我们在 Grafana Cloud 中打造了一套统一的 IRM 栈，它可以无缝融入你的 Grafana 工作流。借助下面这套 IRM 工具，你可以发现系统中的变化、在故障发生时响应、并在同一个地方把问题解决掉。而且这一切都构建在你的可观测性数据之上。

下图是这套 IRM 栈的分工：

![Grafana Cloud 的 IRM 三件套：Alerting 负责检测与告警路由，OnCall 负责排班与升级，Incident 负责故障期间的协作与复盘；三者共享同一份可观测性数据。](/images/posts/grafana/1087-grafana-cloud-updates-2022/01-irm-stack.svg)

想进一步了解 Grafana Cloud 中的整套 IRM 栈，可以点播观看我们的 ObservabilityCON 演讲「[Incident response made easier](https://grafana.com/go/observabilitycon/2022/incident-response-made-easier-with-grafana-alerting-oncall-and-incident/?pg=blog&plcmt=body-txt)」。

### Grafana Alerting

[Grafana Alerting](https://grafana.com/products/alerting/?pg=blog&plcmt=body-txt) 随着 [Grafana 9.0 的发布](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=grafana-cloud-updates-2022&plcmt=in-text)成为[默认告警系统](https://grafana.com/blog/2022/06/14/grafana-alerting-explore-our-latest-updates-in-grafana-9/?pg=grafana-cloud-updates-2022&plcmt=in-text)。使用 Grafana Alerting，你可以从多个不同的数据源定义告警，也可以借助 [Grafana Machine Learning](https://grafana.com/blog/2021/10/13/introducing-grafana-machine-learning-for-grafana-cloud-with-metrics-forecasting/?pg=grafana-cloud-updates-2022&plcmt=in-text)，通过[异常值检测](https://grafana.com/blog/2022/12/22/introducing-outlier-detection-in-grafana-machine-learning-for-grafana-cloud/?pg=grafana-cloud-updates-2022&plcmt=in-text)或自适应阈值来理解数据，从而增强告警并经由你偏好的工具（PagerDuty、Opsgenie 等）推送给你的团队。我们还引入了[对 Grafana Alerting 的 Terraform provider 支持](https://grafana.com/blog/2022/09/20/grafana-alerts-as-code-get-started-with-terraform-and-grafana-alerting/?pg=grafana-cloud-updates-2022&plcmt=in-text)，让你可以轻松地把整套 Grafana Alerting 栈以代码方式创建、管理和维护。

想了解更多，请查看我们的 [Grafana Alerting 文档](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)，以及[如何在 Grafana 9 中创建告警的视频](https://grafana.com/blog/2022/08/01/grafana-alerting-video-how-to-create-alerts-in-grafana-9/?pg=grafana-cloud-updates-2022&plcmt=in-text)。

### Grafana OnCall

[Grafana OnCall](https://grafana.com/products/oncall/?pg=grafana-cloud-updates-2022&plcmt=in-text) 今年早些时候在 Grafana Cloud 中[正式可用](https://grafana.com/blog/2022/02/02/grafana-oncall-is-now-generally-available-on-grafana-cloud-with-a-generous-free-tier/?pg=grafana-cloud-updates-2022&plcmt=in-text)，它是由工程师为工程师打造的、易用的 on-call 管理工具，通过更简单的工作流帮你减少琐碎工作。Grafana OnCall 帮你把告警在正确的时间升级给正确的人。遵循我们的「大帐篷」理念，Grafana OnCall 可以接受来自多种不同平台（Zabbix、Prometheus、DataDog 等）的告警。除与各类 ChatOps 工具（Slack、Microsoft Teams、Telegram）无缝集成之外，我们还推出了用户呼声最高的功能：你现在可以从 Grafana UI、日历或者 [Terraform](https://grafana.com/blog/2022/08/29/get-started-with-grafana-oncall-and-terraform/?pg=grafana-cloud-updates-2022&plcmt=in-text) 管理你的 on-call 轮班。

想了解更多，请阅读 [Grafana OnCall 文档](https://grafana.com/docs/oncall/latest/?pg=blog&plcmt=body-txt)，并点播观看我们的网络研讨会「[Getting started with Grafana OnCall for on-call management](https://grafana.com/go/webinar/getting-started-with-grafana-oncall/?pg=blog&plcmt=body-txt)」。

### Grafana Incident

[Grafana Incident](https://grafana.com/products/incident/?pg=blog&plcmt=body-txt) [9 月起在 Grafana Cloud 中正式可用](https://grafana.com/blog/2022/09/13/grafana-incident-for-incident-management-is-now-generally-available-in-grafana-cloud/?pg=grafana-cloud-updates-2022&plcmt=in-text)，它是一款事件管理工具，会接管那些能让团队在出事时更从容的有用行为。一旦团队收到升级通知，Grafana Incident 就让他们在问题发生过程中展开调查，保持高水平的上下文，让你能理解到底哪里出了问题，同时也便于按需向利益相关方同步进展。故障结束后，这个工具会帮你处理收尾，并在「下次如何避免同样问题」的路上沉淀关键洞察。

想听更多？你可以深入阅读我们的 [Grafana Incident 文档](https://grafana.com/docs/grafana-cloud/incident/?pg=blog&plcmt=body-txt)，以及点播观看「[Getting started with Grafana Incident for incident management](https://grafana.com/go/webinar/getting-started-with-grafana-incident-for-incident-management/?pg=blog&plcmt=body-txt)」网络研讨会。

## 更多 Grafana Cloud 集成

除了让用户快速上手可观测性，我们还在持续构建 [Grafana Cloud 集成](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/?pg=blog&plcmt=body-txt)目录，帮助你轻松地在整个组织里推广可观测性最佳实践。

迈入新的一年时，Grafana Cloud 平台上已经有 50 多个基础设施集成，其中包含 [GitLab](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-gitlab/?pg=blog&plcmt=body-txt) 和 [Raspberry Pi](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-raspberrypi-node/?pg=blog&plcmt=body-txt) 这样的关键方案。

我们还建立了战略合作，与 [Confluent Cloud](https://grafana.com/blog/2022/04/27/introducing-the-new-confluent-cloud-integration-for-grafana-cloud/?pg=grafana-cloud-updates-2022&plcmt=in-text) 和 [HashiCorp Vault](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-hcp-vault/?pg=blog&plcmt=body-txt) 一起构建方案。而对 Grafana Labs 来说，[2022 年的亮点之一](https://grafana.com/blog/2022/12/27/grafana-labs-top-10-moments-2022/?pg=grafana-cloud-updates-2022&plcmt=in-text)是[与 Isovalent 联手](https://grafana.com/blog/2022/10/24/grafana-and-cilium-deep-ebpf-powered-observability-for-kubernetes-and-cloud-native-infrastructure/?pg=grafana-cloud-updates-2022&plcmt=in-text) —— Isovalent 是 Cilium 的创造者 —— 这促成了 [Cilium Enterprise 集成](https://grafana.com/blog/2022/11/17/introducing-the-cilium-enterprise-integration-in-grafana-cloud-for-kubernetes-network-monitoring/?pg=grafana-cloud-updates-2022&plcmt=in-text)。

日志同样是 Grafana Cloud 集成的重点。我们的团队给一些最受欢迎的集成加上了默认日志支持，例如 [Linux](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-linux-node/?pg=blog&plcmt=body-txt)、[Windows](https://grafana.com/blog/2022/11/07/how-to-monitor-windows-logs-with-the-updated-windows-integration-for-grafana-cloud/?pg=blog&plcmt=body-txt)、[MySQL](https://grafana.com/blog/2022/05/23/collect-and-visualize-mysql-server-logs-with-the-updated-mysql-integration-for-grafana-cloud/?pg=grafana-cloud-updates-2022&plcmt=in-text) 和 [Docker](https://grafana.com/blog/2022/08/10/the-updated-docker-integration-in-grafana-cloud-now-supports-logs-and-metrics/?pg=grafana-cloud-updates-2022&plcmt=in-text)。此外，我们还推出了对 [Heroku 日志](https://grafana.com/blog/2022/09/19/how-to-easily-configure-grafana-loki-and-promtail-to-receive-logs-from-heroku/?pg=grafana-cloud-updates-2022&plcmt=in-text)和 [CloudWatch 日志](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-cloudwatch-logs/?pg=blog&plcmt=body-txt)的支持。

想进一步了解 Grafana Cloud 中的基础设施监控，请点播观看我们的 ObservabilityCON 专场「[Deep dive into Grafana Cloud integrations for easy-to-use infrastructure monitoring](https://grafana.com/go/observabilitycon/2022/deep-dive-into-grafana-cloud-integrations-for-easy-to-use-infrastructure-monitoring/?pg=blog&plcmt=body-txt)」。

*如果你还没在用 Grafana Cloud —— 上手可观测性最省事的方式 ——* *[现在就注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**，享受不限量的指标、日志、trace 和用户，长期保留，以及一个 Enterprise 插件的访问权限。*

---

## 总结

- **托管的价值在于「默认决策」**：从 curated metrics 到预置 dashboard，Grafana Cloud 把「装好之后该看什么」提前回答掉了，这是它与自建 LGTM 最本质的差别。
- **IRM 是一条完整的链路**：Alerting 负责检测与路由、OnCall 负责把告警交到人手上、Incident 负责故障中的协作与事后复盘，三者共用同一份可观测性数据，避免了在多个工具之间来回同步上下文。
- **集成目录是增长杠杆**：50+ 基础设施集成把「接数据」这件事从工程量变成了配置量，而 Windows、MySQL、Docker 等集成补上默认日志支持，说明采集侧的重心正从指标向日志倾斜。
- **与 Isovalent 联手是关键的战略布局**：Cilium Enterprise 集成让 eBPF 层面的网络可观测性进入 Grafana Cloud，这是理解 Grafana 在 Kubernetes 网络方向后续演进的一个起点。
- **注意套餐边界**：Kubernetes Monitoring 覆盖包括永久免费版在内的所有套餐，但 Grafana Cloud Pro 试用才提供不限量指标 / 日志 / trace 与长期保留 —— 评估成本时要把免费层的数据量与保留期一起算。

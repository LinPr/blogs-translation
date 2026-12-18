# Grafana Cloud 2021 年 7 月新特性：Traces、实时流、Kubernetes 与 Docker 集成等

> 原文标题：What’s new in Grafana Cloud for July 2021: Traces, live streaming, Kubernetes and Docker integrations, and more
> 原文链接：https://grafana.com/blog/whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more/
> 发布日期：2021-07-07

---

## 核心要点

- Grafana Cloud Traces 基于 Tempo 全面可用（GA），免费套餐可分析最多 50GB traces，不额外收费，并能与 metrics、logs、dashboard 联动。
- Grafana 8.0 随 Grafana Cloud 提供：library panels 可跨面板复用、state timeline 等新可视化、Grafana Live 实时流，以及启动与加载性能改进。
- 新增一批 Cloud integrations，把 Grafana Agent、预设仪表盘和合理的告警默认值打包在一起，覆盖 Kubernetes、RabbitMQ、NGINX、HAProxy、Docker、JIRA。
- 新数据源插件（Humio、Redis、Telegraf、Tencent Cloud、Strava）让托管 Grafana 能直接可视化存在于别处的数据。
- 合成监控（Synthetic Monitoring）插件的检查视图从分页列表改成一次性平铺展示所有检查及其状态，解决「几百个检查看不出全局」的问题。
- 下一步是 Grafana Cloud 告警的富界面改版：随 Grafana 8.x 后续版本正式默认启用，届时所有告警自动迁移，旧的 Enterprise 与 Cloud Alerting 插件将被弃用。

## 导读

这是一篇按月发布的产品更新汇总，回答「Grafana Cloud 这个月多了什么、值不值得现在就用」。核心结论有三条：traces 这条腿补齐了（Tempo GA 之上推出托管版 Cloud Traces），Grafana 8.0 的实时流与新可视化已经落到 Cloud 上，以及 integrations 生态在快速铺开（K8s、RabbitMQ、NGINX、Docker 等）。读完你能快速判断哪些能力现在就能用、哪些还属于 Feature Preview 要等后续 8.x 版本。

---

如果你还不熟悉，[Grafana Cloud](https://grafana.com/products/cloud/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text) 是上手可观测性最省事的方式——metrics（[Prometheus](https://grafana.com/oss/prometheus/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text) 与 Graphite）、logs（[Grafana Loki](https://grafana.com/oss/loki/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)）、traces（[Grafana Tempo](https://grafana.com/oss/tempo/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)）和 dashboard 一站搞定。我们提供[免费与付费的 Grafana Cloud 套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)适配各种场景——你现在就可以[免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

以下是这个月你该知道的新能力。

## Grafana Cloud Traces：把 traces 与 metrics、logs、dashboard 串起来

去年 10 月发布的 Grafana Tempo 给分布式追踪带来了一种截然不同的思路：只用对象存储，把 traces 存得既便宜又能水平扩展。上个月的 GrafanaCONline 上我们宣布，随着 v1.0 发布，该项目已经 GA。

有了 Grafana Tempo，你可以更深入地在可观测性数据里定位到具体某条 trace，回答这类问题：「这个客户的查询为什么慢？」「那个偶发 bug 又出现了，能不能看到确切的那条 trace？」通过从 logs 和 exemplars 里发现 traces、并按 ID 把它们存在 Tempo 里，你能在获得更多应用可见性的同时降低基础设施开销。

> 💡 **译注**：Tempo 的关键取舍是「不做索引」——它只把 trace ID 和对象存储位置写进索引，所以查询必须从别处（logs、exemplars、或已知的 trace ID）出发，而不是像 Jaeger 那样按 tag 全文检索。这正是它便宜又易扩展的原因，也是「必须能从 logs 反查 trace」这条设计约束的来源。

建立在 Tempo 之上的 Grafana Cloud Traces 现已面向所有 Grafana Cloud 用户正式可用，你可以在我们全托管的可观测性栈里把 traces 与 metrics、logs、dashboard 结合起来。免费套餐可以免费分析最多 50GB 的 traces。

**了解更多、开始使用：**

- [查看文档](https://grafana.com/docs/grafana-cloud/how-do-i/set-up-and-use-tempo/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [阅读博客](https://grafana.com/blog/2021/06/09/grafana-tempo-is-now-ga-with-the-release-of-v1.0/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [观看演示](https://grafana.com/go/grafanaconline/2021/grafana-tempo/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)

## Grafana Cloud 提供 Grafana 8.0：新可视化、实时流等

Grafana 8.0 的目标是提供新的、更好的数据可视化方式，让你干活更快、与 dashboard 的交互更顺畅。8.0 包含可跨多个 dashboard 复用与更新的 library panels；包括 state timeline 在内的新可视化与改进；进阶的安全与认证能力；更好的启动与加载性能；用于实时流的 Grafana Live；以及更多。

**了解更多、开始使用：**

- [查看文档](https://grafana.com/docs/grafana-cloud/quickstart/faq_grafana8/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [阅读博客](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [观看演示](https://grafana.com/go/grafanaconline/2021/grafana-8/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)

## 新的 Cloud integrations 带来开箱即用的服务仪表盘

Grafana Cloud integrations 把 Grafana Agent、为此定制的 Grafana 仪表盘和一套合理的告警默认值打包在一起，让你能快速开始观测自己的服务。以下是新增的 integration：

- [Kubernetes integration](https://grafana.com/blog/2021/05/19/easily-monitor-and-alert-on-your-kubernetes-clusters-with-the-new-grafana-cloud-integration/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [RabbitMQ integration](https://grafana.com/blog/2021/06/01/monitor-and-alert-on-essential-rabbitmq-cluster-metrics-with-the-new-grafana-cloud-integration/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [NGINX integration](https://grafana.com/blog/2021/06/07/monitor-key-metrics-and-visitor-demographics-in-nginx-with-the-new-grafana-cloud-integration/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [HAProxy integration](https://grafana.com/docs/grafana-cloud/reference/integrations/integration-haproxy/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [Docker integration](https://grafana.com/docs/grafana-cloud/reference/integrations/integration-docker/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [JIRA integration](https://grafana.com/docs/grafana-cloud/reference/integrations/integration-jira/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)

完整列表见[这里](https://grafana.com/docs/grafana-cloud/reference/integrations/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)。

**了解更多、开始使用：**

- [查看文档](https://grafana.com/docs/grafana-cloud/how-do-i/install-and-manage-integrations/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [阅读博客](https://grafana.com/blog/2021/01/13/how-to-get-started-quickly-with-metrics-logs-and-traces-using-grafana-cloud-integrations/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)

## 新数据源插件：数据存在哪都能可视化

借助 Grafana Cloud 全托管、独占的 Grafana 服务，你可以把运行在自己环境里的既有数据源、以及 Grafana Cloud 内置的托管数据端点里的可观测性指标可视化出来。这个服务跑的就是成千上万 DevOps 与 SRE 部署的那套开源 Grafana 平台，只是由 Grafana 的 maintainer 和贡献者负责管理与调优，所以你不必再为指标可视化平台的停机、升级和高可用操心。

以下是最近值得一看的插件：

- [Humio](https://grafana.com/blog/2021/06/03/visualize-humio-logs-alongside-your-other-data-sources-in-grafana-cloud-with-the-new-plugin-for-grafana/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [Redis](https://grafana.com/blog/2021/05/24/new-plugins-connect-almost-all-of-redis-for-monitoring-and-visualization-in-grafana/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [Telegraf](https://grafana.com/blog/2021/04/05/using-telegraf-plugins-to-visualize-industrial-iot-data-with-the-grafana-cloud-hosted-prometheus-service/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [Tencent Cloud](https://grafana.com/blog/2021/04/14/easily-monitor-your-tencent-cloud-services-with-the-new-grafana-plugin/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [Strava](https://grafana.com/blog/2021/05/20/whats-new-in-the-updated-strava-plugin-for-grafana/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)

**了解更多：**

- [查看文档](https://grafana.com/docs/grafana/latest/plugins/installation/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text#install-plugin-on-grafana-cloud)
- [浏览可用插件](https://grafana.com/grafana/plugins?pg=hp&plcmt=lt-box-plugins)
- [观看演示](https://grafana.com/go/grafanaconline/2021/plugins/single-pane-of-glass-observability/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)

## 更新后的 synthetic monitoring 插件换了种方式展示检查

检查数量很多（数以百计）的客户不喜欢分页列表这种展示方式，因为很难一眼看出各自的健康状态。新的检查可视化视图会一次性展示所有检查及其状态。

**了解更多、开始使用：**

- [查看文档](https://grafana.com/docs/grafana-cloud/how-do-i/synthetic-monitoring/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [查看 changelog](https://grafana.com/grafana/plugins/grafana-synthetic-monitoring-app/?tab=changelog&pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [观看演示](https://grafana.com/go/grafanaconline/2021/synthetic-monitoring-grafana-cloud/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)

## 你可能错过了：用 Grafana Cloud 做优化的新资料

**有趣的使用场景：**

- [用 Grafana Cloud 提升制造工厂效率](https://grafana.com/go/grafanaconline/2021/plant-efficiency-grafana-cloud/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [精简高效的监控机器：任意规模下的 Grafana](https://grafana.com/go/grafanaconline/2021/dapper-labs-grafana-cloud/?pg=intro-to-prometheus-and-grafana&plcmt=in-text)
- [如何把树莓派接入 Grafana Cloud 并监控它](https://grafana.com/go/webinar/how-to-connect-and-monitor-your-raspberry-pi-with-grafana/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [用 Philips Hue 和 Grafana 把家庭办公室变成 NOC 作战室](https://grafana.com/blog/2021/05/27/turn-your-home-office-into-a-noc-room-with-philips-hue-and-grafana/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)

**技巧与窍门：**

- [Prometheus 与 Grafana Cloud 入门](https://grafana.com/go/webinar/intro-to-prometheus-and-grafana/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [Prometheus remote write 的未来](https://grafana.com/blog/2021/05/26/the-future-of-prometheus-remote-write/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [如何用 Grafana Cloud 大规模搭建并可视化 synthetic monitoring](https://grafana.com/go/grafanaconline/2021/synthetic-monitoring-grafana-cloud/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)

## 接下来会有什么

Grafana Cloud 告警很快会有一套丰富得多的界面，用来管理和查看告警。去年 9 月我们在 Grafana Cloud 里引入了 Prometheus 风格的告警，用一块嵌在 Grafana 实例里的简单 UI 来管理告警。现在我们要再往前走一步：新系统会承载更多告警细节，但外层换成了管理、查看告警友好得多的界面。这套更友好的界面，与用户在 Grafana 其他地方已经习惯的易用体验更加一致。

对 Grafana Cloud 用户来说，等它在后续某个 Grafana 8.x 版本里正式成为默认、并走出 Feature Preview 模式后，就会全面可用。正式铺开时，所有告警都会自动迁移，旧的 Enterprise 与 Cloud Alerting 插件将被弃用。

**了解更多：**

- [查看文档](https://grafana.com/docs/grafana-cloud/how-do-i/alerts/grafana-cloud-alerting/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [阅读博客](https://grafana.com/blog/2021/06/14/the-new-unified-alerting-system-for-grafana-everything-you-need-to-know/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)
- [观看演示](https://grafana.com/go/grafanaconline/2021/alerting/?pg=whats-new-in-grafana-cloud-for-july-2021-traces-live-streaming-kubernetes-and-docker-integrations-and-more&plcmt=in-text)

---

## 总结

- **traces 这条腿在 2021 年 7 月补齐**：Tempo v1.0 GA 之后，托管的 Grafana Cloud Traces 对所有用户开放，免费额度是 50GB，且能与 metrics、logs、dashboard 在同一个栈里互相跳转。
- **Grafana 8.0 的变化是「交互」而非「功能数量」**：library panels 减少重复配置，state timeline 与 Grafana Live 让面板更快反映变化，加上启动与加载性能优化，指向的都是「用起来更顺」。
- **integrations 是降低上手成本的主力**：Grafana Agent + 定制 dashboard + 告警默认值打包，Kubernetes/Docker/RabbitMQ/NGINX/HAProxy/JIRA 都已覆盖。
- **注意 Feature Preview 的时间差**：告警富界面此时还在 Feature Preview，要等后续 8.x 才默认开启；在那之前旧插件仍然有效，迁移是自动的，但别在预览阶段就把它当作生产依赖。
- **插件与 integration 是两回事**：integration 面向「把某类服务接进来」（自带 Agent 配置和 dashboard），插件面向「在 Grafana 里可视化某个已有数据源」，选错会多绕一圈。

# 如何用 Grafana Cloud integrations 快速上手 metrics、logs 与 traces

> 原文标题：How to get started quickly with metrics, logs, and traces using Grafana Cloud integrations
> 原文链接：https://grafana.com/blog/how-to-get-started-quickly-with-metrics-logs-and-traces-using-grafana-cloud-integrations/
> 发布日期：2021-01-14

---

## 核心要点

- Grafana Cloud integrations 把三样东西打成一个包：Grafana Agent、为该技术定制的 dashboard、以及一组最佳实践告警规则，当时覆盖约 100 种技术。
- Agent 只复用 Prometheus 中与托管指标相关的子集：服务发现、scrape、WAL、remote write，因此内存占用远低于完整 Prometheus。
- 装好集成后 dashboard 会自动创建，Agent 还没跑起来时面板就已经存在，数据一到就出图。
- 告警规则不会自动触发，需要自己挑、自己配通知渠道；规则用 PromQL 表达，也可上传 Prometheus Alertmanager 风格的 YAML。
- 集成不是黑盒：Agent 仍可抓取已有的 Prometheus exporter，自定义规则与 dashboard 也都能在集成之上叠加。
- 2023 年 11 月官方更新了这篇博客，推荐改用 Grafana Alloy；Grafana Agent 与 Agent Operator 现已废弃。

## 导读

这篇文章回答的是：一个没接触过 Prometheus、也不想从零拼 dashboard 的人，怎么在几分钟内把一台 Linux 主机的监控跑起来。答案是 Grafana Cloud 的 integrations——把采集端、可视化、告警三件事预先配好，用户只需要在控制台点几下、在节点上装一个 Agent。读完你会清楚这个包里到底有哪几个组件、Agent 复用了 Prometheus 的哪部分代码、dashboard 和告警规则分别是怎么装进来的，以及「用集成」和「自己搭一套」在自由度上的取舍。

---

> *说明：这篇博客在 2023 年 11 月做过更新。我们还发布了[这篇博客的更新版本](https://grafana.com/blog/2024/08/27/how-to-quickly-gain-operational-insights-using-grafana-cloud-integrations/?pg=how-to-get-started-quickly-with-metrics-logs-and-traces-using-grafana-cloud-integrations&plcmt=in-text)，讲的是用 Grafana Alloy（我们对 OpenTelemetry Collector 的开源发行版，内置 Prometheus pipeline）配合 Grafana Cloud integrations。我们的开源遥测 Agent Grafana Agent 和 Grafana Agent Operator 现已废弃。*

[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手观测 metrics、logs 和 traces 最省事的方式。

我们说「最省事」是认真的：Grafana Cloud 的设计目标就是让刚入门的可观测性实践者也能用。作为新用户，你不需要一头扎进 Prometheus 的搭建细节里，也不需要从零琢磨怎么画 Grafana dashboard。integrations 就是原因所在。

## 什么是 Grafana Cloud integrations？

[Integrations](https://grafana.com/docs/grafana-cloud/integrations/?pg=blog&plcmt=body-txt) 把 Grafana Agent、为该技术定制的 Grafana dashboard、以及最佳实践的告警默认值打包在一起，面向 Linux 主机、数据库、NGINX 服务器这类常见的可观测目标。目前大约有 100 种技术可以通过我们的集成开箱即用地被观测，而且这个目录还在不断扩大。

那它是怎么运作的？

首先登录你的 Grafana Cloud 账号。如果还没有，今天就可以[注册一个永久免费账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。接着点 **+ Connect data** 按钮开始，你会进入 Connections 控制台，这里可以在数据源插件、可观测性集成、自定义数据方案，以及 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)、[Synthetic Monitoring](https://grafana.com/docs/grafana-cloud/monitor-public-endpoints/?pg=blog&plcmt=body-txt) 这类 Grafana Cloud 应用之间做选择。按 “integration” 过滤，找到你想观测的技术。为了演示，我选的是 [Linux Server](https://grafana.com/solutions/linux-node/monitor/?pg=blog&plcmt=body-txt)。

文档里有一份[快速上手指南](https://grafana.com/docs/grafana-cloud/quickstart/agent_linuxnode/?pg=blog&plcmt=body-txt)，完整走了一遍在 Linux 节点上配置指标采集的流程。

用上集成之后，你几分钟内就能跑起一套基于 Prometheus 和 Grafana 的可观测性栈，包含 Agent、预配置好的 dashboard 和告警默认值。这里涉及好几块内容，我们逐个说。

## 什么是 Grafana Agent？

[Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=body-txt) 负责采集观测数据并发送到 Grafana Cloud。它基于 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)，同时也兼容 [OpenTelemetry](https://grafana.com/oss/opentelemetry/?pg=blog&plcmt=body-txt) 生态和 [Grafana 开源栈](https://grafana.com/oss/?pg=blog&plcmt=body-txt)（Loki、Grafana、Tempo、Mimir、Pyroscope）。

这个 Agent 使用的是一个代码子集，只保留与托管指标交互相关的部分，具体包括：

- Service discovery
- Scraping
- Write-ahead log（WAL）
- Remote write

开始时，把 Agent 安装到你想采集指标的那台节点上。你可以在基础设施的多台节点上安装多个 Agent 实例。Grafana Cloud integrations 会引导你完成 Agent 的配置，把采集到的指标发往 Grafana Cloud 里的集中式数据存储。

![集成打通的四个环节：节点上的 exporter 被 Agent scrape，经 WAL 缓冲后 remote_write 到 Grafana Cloud 的集中指标库，dashboard 与告警在云端用 PromQL 查询。](/images/posts/grafana/576-how-to-get-started-quickly-with-metrics-logs-and-traces-using-grafana-cloud-integrations/01-integration-pipeline.svg)

Agent 的用途并不局限于按集成采集和发送指标，集成只是让这个过程更简单。你也可以配置 Agent 去抓取已有的 [Prometheus exporters](https://prometheus.io/docs/instrumenting/exporters/)，再把这些指标发到集中式数据存储。有经验的用户会喜欢这种灵活性：既能继续用自己熟悉的 exporter，又能享受用 Agent 完成这些事的简洁。

这个集中式数据存储很关键，因为它让你能查询指标——不只跨时间查询，还能跨基础设施上所有在发送指标的节点查询。等你对 Grafana Cloud 越来越熟悉、越来越有信心，就可以在里面做这件事。从第一天起，你就能受益于下面要讲到的集中式可视化与告警能力。

> 💡 **译注**：Agent 只保留 service discovery、scrape、WAL、remote write 这四块，去掉的是 Prometheus 里的查询引擎、本地 TSDB 和规则评估——而这些恰恰是内存大户。之所以敢删，是因为在托管模式下查询由 Cortex/Mimir 侧承担、告警由 Grafana Cloud 评估，Agent 只需保证「采到、缓冲住、送出去」。这也是后来 Remote Write 规范的思路：把指标 Agent 退化成一条有 WAL 的管道，横向扩容就只需加副本。

## Grafana Cloud 集成自带的 dashboard 展示什么？

安装一个集成时，至少会自动安装一个该集成对应的 [Grafana dashboard](https://grafana.com/docs/grafana/latest/dashboards/?pg=how-to-get-started-quickly-with-metrics-logs-and-traces-using-grafana-cloud-integrations&plcmt=in-text)。这个 dashboard 已经准备好展示 Agent 送来的指标——甚至在你还没把 Agent 配好、跑起来之前就已经装好了。数据一到，图表和其他可视化几分钟内就会开始有内容。最棒的一点是：这不是随便什么数据，展示的是针对该技术的最佳实践监控面板。很多集成还会提供多个 dashboard，甚至包含日志。

集成提供的 dashboard 展示的是一组精心挑选的面板，目标是给你流畅、有用的体验。等你经验多了，也可以创建自己的 dashboard，甚至做出同时展示多个数据源指标的面板！不过一开始，你什么都不用做，只需享受集成已经带好的东西。

## Grafana Cloud integrations 自带哪些告警默认值？

[Grafana Cloud 告警](https://grafana.com/docs/grafana-cloud/alerts/grafana-cloud-alerting/?pg=how-to-get-started-quickly-with-metrics-logs-and-traces-using-grafana-cloud-integrations&plcmt=in-text)不会自动发出去。集成里包含一组精挑细选的规则，帮你起步——什么时候该告警、怎么告、发给谁。这些策划好的默认规则让上手告警这件事容易得多。

这里的默认规则和你自己创建的规则都使用 [PromQL](https://prometheus.io/docs/prometheus/latest/querying/basics/)。

集成给告警提供了一个起点，但你并不受限于它自带的那几条规则，也不必只用 PromQL；你同样可以创建自己的规则。

你可以创建或上传一份使用 [Prometheus Alertmanager](https://prometheus.io/docs/alerting/latest/alertmanager/) 的 YAML 配置来创建告警。这些告警走 Prometheus 风格的告警规则，既可以基于 Prometheus 指标，也可以基于 [Loki](https://grafana.com/oss/loki/?pg=how-to-get-started-quickly-with-metrics-logs-and-traces-using-grafana-cloud-integrations&plcmt=in-text) 日志数据来配置。熟悉 Prometheus 的人会喜欢这一点：recording rule 和 alerting rule 两种类型都支持，且配置方式与标准 Prometheus 规则一致。

## 为什么应该用 Grafana Cloud integrations？

Grafana Cloud integrations 让你能快速搭起一套可观测性栈。你不需要相关经验，甚至不需要对可观测性了解很多。集成的存在，是为了帮新手轻松入门，也帮老手快速把事做完。你从「够用的简单」开始，再按需生长。

Grafana Cloud integrations 提供：

- 一个 Agent，为你配置的每个节点/应用采集指标，并把指标推送到 Grafana Cloud 的集中式数据存储
- 预配置的 dashboard，用来可视化这些指标
- 精选的告警规则，帮你起步

当然，你完全可以自建一套 Grafana 实例，但要达到 Grafana Cloud 提供的同等能力，需要投入大量时间和精力。反过来说，等你积累了经验、想做点与众不同的东西时，你依然可以在集成提供的基础上做配置和扩展。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 和 dashboard 最省事的方式。我们最近给慷慨的永久免费套餐加了新功能，包括三个用户可使用全部 Enterprise 插件。此外还有适配各种场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

> 💡 **译注**：这篇是 2021 年的入门教程，读的时候要把「当时的选择」和「现在的选择」分开：文中 Agent 的四块职责（发现、抓取、WAL、remote write）在 Alloy 里变成了一个个可组合的 component，概念没变，装配方式变了。

---

## 总结

- **集成的价值在于「打包」而非「新技术」**：Agent 本身就是 Prometheus 子集，dashboard 与告警规则也都是标准 Grafana/Prometheus 产物，集成只是把三者的接线和默认值替你做好了。
- **想省事就选集成，想自由就绕过它**：Agent 可以继续抓已有的 exporter，规则和面板也能自己加；真正的边界不在功能，而在你愿不愿意维护那套接线。
- **告警默认值是「待启用」状态**：装完集成不会自动通知任何人，通知渠道和路由必须自己配，这点最容易被误以为已经生效。
- **集中式存储是收益的前提**：单看一台节点，本地 Prometheus 也够；集成真正带来的能力是跨节点、跨时间地统一查询。
- **注意时效**：原文在 2023 年 11 月更新为推荐 Grafana Alloy，Agent 与 Agent Operator 已废弃；本文描述的链路仍然是理解 Alloy 集成的基础，但新部署不应再选 Agent。

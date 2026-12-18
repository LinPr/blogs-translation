# AWS Fargate 监控：如何在 Grafana 中采集无服务器的日志、指标与追踪

> 原文标题：AWS Fargate monitoring: How to collect serverless logs, metrics, and traces in Grafana
> 原文链接：https://grafana.com/blog/aws-fargate-monitoring-how-to-collect-serverless-logs-metrics-and-traces-in-grafana/
> 发布日期：2023-03-11

---

## 核心要点

- Fargate 只暴露宿主平台层面的指标，原生拿不到容器内部的细粒度信号；要补齐这块，需要在 Fargate task 里跑一个 Grafana Agent sidecar。
- Grafana Agent 是「一个 YAML 文件」式的遥测采集器，同时负责 metrics、logs、traces 三类信号，配好 YAML 后不需要额外的采集步骤。
- 数据链路是：task 内的应用产生信号 → Agent 采集 → 写入 Grafana Cloud（Mimir / Loki / Tempo）→ Grafana 统一查询与告警。
- 在 Grafana 里可以把 Fargate 与 Lambda 等其他无服务组件的信号关联起来看，例如定位「哪个 pod 吃了最多 CPU」以及「它影响了哪个 Lambda 函数」。
- 除 Fargate 之外，还能通过 CloudWatch、SQL、Prometheus 等集成把 AWS 环境信息补进同一个监控视图。
- 使用 Amazon Linux 的集群要按 RPM 系 Linux 的安装说明部署 Agent。

## 导读

无服务器把基础设施抽象掉了，代价是「看不见」——Fargate 原生只给你平台层的指标，容器里发生了什么得自己想办法采。这篇讲的是 Grafana Labs 推荐的解法：把 Grafana Agent 作为 sidecar 塞进 Fargate task，用一个 YAML 同时采 metrics、logs、traces，再送到 Grafana Cloud 里做关联分析。文章偏实践导览，重点在「为什么需要 sidecar」和「配好之后能看什么」，而不是逐行配置讲解。

---

互操作性（interoperability）是我加入 Grafana Labs 的主要原因之一。我们「大帐篷」（big tent）的理念让 Grafana 能与各种各样的数据源和工具协作，这也是为什么你可以用 Grafana 应对无穷无尽的使用场景和问题。

我们最为人熟知的能力，是把 metrics、logs、traces 顺畅地关联起来，从而理解环境里正在发生什么、解决眼前的问题、并处理掉根因以免再次发生。不过，在 AppDynamics、Google Cloud 以及最近的 AWS 工作期间用过 Grafana 之后，我知道它还能可视化云成本与利用率数据、云资源清单、APM 仪表盘，以及其他一些独特场景。

2022 年 10 月加入 Grafana Labs 之后不久，我注意到内部和[社区论坛](https://community.grafana.com/search?q=fargate%3Fpg&plcmt=body-txt&pg=aws-fargate-monitoring-how-to-collect-serverless-logs-metrics-and-traces-in-grafana)里有不少关于无服务器监控（尤其是 AWS Fargate——考虑到我在 AWS 的经历，它对我来说格外亲切）以及 Grafana 如何做这件事的问题。这些问题成了本文的灵感来源：我们将走一遍 Grafana 和 Grafana Agent 是如何把无服务器环境监控中的复杂度拿掉的。

## 无服务器入门

如果你在云计算世界里待过，一定听说过无服务器计算——它把底层基础设施抽象掉，让开发者可以专注在编写和运行代码上。近年来，随着组织选择摆脱物理服务器和虚拟机带来的复杂度和成本，无服务器迅速流行起来。

AWS Fargate 是一个面向容器的无服务器计算引擎，可与 Amazon Elastic Container Service（ECS）和 Amazon Elastic Kubernetes Service（EKS）配合使用。Fargate 与 Amazon 的事件驱动无服务器产品 AWS Lambda，是当下市场上最流行的两种无服务器方案。

尽管许多开发者把无服务器当作摆脱复杂度的途径，但它依然有不少复杂之处要应付——在排障和监控上尤其如此。

## Grafana 如何帮你监控 Fargate

无服务器环境的动态特性让监控变得困难。要完整理解所有工作负载的运行状况、以及它们随时间如何使用 Fargate 资源，你需要在一个平台里对全面的监控数据进行可视化并配置告警。

用 Grafana 做这件事很简单。底层上，Grafana Agent 负责采集 metrics、logs、traces 并发送到 Grafana Cloud。Agent 完成安装、部署和配置后，你就能在自己的 Grafana 实例里看到关键的 metrics、logs、traces。

Grafana 帮你监控应用、容器，以及支撑这一切的短生命周期 Fargate 基础设施。这消除了复杂度，让你能轻松排查 Fargate 集群的问题。

下图示意这条链路：

![Fargate 监控的数据链路：Agent 以 sidecar 形式与业务容器同处一个 task，采集三类信号后写入 Grafana Cloud 的各后端，再由 Grafana 统一查询。](/images/posts/grafana/1136-aws-fargate-monitoring-how-to-collect-serverless-logs-metrics-and-traces-in-grafana/01-fargate-pipeline.svg)

> 💡 **译注**：为什么一定要 sidecar，而不能像 EC2 那样在宿主机上装一个 Agent？因为 Fargate 是「一个 task 一个隔离边界」，你既拿不到宿主机，也无法保证 task 被调度到哪台机器上；只有把采集器放进 task 定义里，它才会跟着业务容器一起被调度、一起被销毁，采集生命周期与业务生命周期严格对齐。这也是 Fargate 上做 sidecar 采集会比 DaemonSet 模式更贵的原因——每个 task 都要多跑一个容器。

## 如何开始

第一步，在 Grafana Cloud 上开一个账号，这样才能可视化你的 Fargate 数据。（已有账号可跳过；没有的话可以[在这里免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。）

接下来，我们用 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt) 采集指标并发送到 Grafana Cloud 实例。Grafana Agent 是一个遥测采集器，用一份 YAML 文件就能把 metrics、logs、traces 送到你的 Grafana 栈。无服务器监控通常受限于宿主平台提供的指标，而这个方案能给出 AWS 原生没有的粒度。

Grafana 账号跑起来之后，[安装 Grafana Agent](https://grafana.com/docs/agent/latest/set-up/?pg=blog&plcmt=body-txt)，以 sidecar 形式部署到你的 Fargate 集群上。（完整的文档即将发布！）然后就结束了——真的就这么简单！配置好 Grafana Agent 的 YAML 文件之后，Agent 会把 metrics、logs、traces 送到你的 Grafana 栈，无需再操心额外的步骤或配置选择。

请务必按你在 Fargate 上使用的操作系统选择对应说明。如果你用的是 Amazon Linux，需要参照[这里](https://grafana.com/docs/agent/latest/set-up/install-agent-linux/?pg=aws-fargate-monitoring-how-to-collect-serverless-logs-metrics-and-traces-in-grafana&plcmt=in-text)基于 RPM 的 Linux 安装说明。

## 与多种数据源集成

Grafana 还有许多其他集成，可以从用户的系统中取数，从 Amazon CloudWatch 到 SQL、Prometheus 以及其他来源都有。你还可以用 CloudWatch 集成把更多 AWS 环境相关的细节补进监控环境，从而对系统状态以及它所依赖的各个组件有更完整的认识。

## 上下文相关的布局与可视化

在浏览这个 dashboard 时，用户可以下钻到出问题的具体 Fargate 集群，并把数据与 Lambda 等其他无服务组件关联起来。

例如在下面的 dashboard 中，用户可以看到集群里哪些 pod 占用的 CPU 最多，以及关联的 Lambda 函数是否受影响。这种无缝、可关联的环境视图，让你更快定位问题根因。

*想进一步了解如何用 Grafana 监控无服务器环境、或如何利用我们的互操作性，可以查阅 [Grafana Agent 文档](https://grafana.com/docs/agent/latest/about-agent/?pg=blog&plcmt=body-txt)，并阅读其他关于[如何使用 Grafana 众多集成](https://grafana.com/tags/integrations/?pg=blog&plcmt=body-txt)的文章。*

---

## 总结

- Fargate 的监控盲区来自它的隔离模型：拿不到宿主，只能把采集器放进 task，sidecar 是这里唯一自然的形态。
- 一个 Grafana Agent + 一份 YAML 就覆盖三类信号，省掉「每个信号一套采集器」的运维成本，但代价是每个 task 多一个容器。
- 信号进 Grafana Cloud 之后的价值不在单看，而在关联：Fargate 的 pod 指标和 Lambda 的调用指标放在同一个时间轴上，才能回答「是谁拖慢了谁」。
- 平台指标不够用时，用 CloudWatch 等集成补齐 AWS 侧信息，避免在 Grafana 里出现「只有容器视角、没有云资源视角」的缺口。
- 注意操作系统分支：Amazon Linux 走 RPM 系安装路径，这是实践里最容易踩空的一步。

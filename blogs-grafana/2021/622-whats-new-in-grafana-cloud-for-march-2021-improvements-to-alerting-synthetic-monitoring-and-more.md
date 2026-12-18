# Grafana Cloud 2021 年 3 月新功能：告警、合成监控等多项改进

> 原文标题：What’s new in Grafana Cloud for March 2021: improvements to alerting, synthetic monitoring, and more
> 原文链接：https://grafana.com/blog/whats-new-in-grafana-cloud-for-march-2021-improvements-to-alerting-synthetic-monitoring-and-more/
> 发布日期：2021-03-23

---

## 核心要点

- **集成安装从三条命令减到一条**：Grafana Agent 与 integrations 按 RedHat 系 / Debian 系操作系统分别打包，配置一个新集成只需一次复制粘贴。
- **集成管理页新增一键卸载**：会自动连带删除该集成绑定的 Grafana dashboard 文件夹及其内容，以及 cloud alerting 的规则组及其内容。
- **Cloud 告警**三处体验改进：Rules 页规则组可折叠、Notifications 页新增日期时间筛选、Silences 页新增时间范围选择器。
- **合成监控（Synthetic Monitoring）Checks 页重新设计**：用更清晰的分标签与配色区分检查类型和状态，支持在主页面直接启用/禁用/删除，并可跨多条检查批量操作。
- 检查列表新增**按状态与标签过滤、按 job 名升降序排序**，以及紧凑列表视图，便于在长列表中扫读。
- 同期发布两篇 QuickStart 指南：用 Grafana Agent 把现有日志送到 Grafana Cloud，以及把 Kubernetes 指标送上去。

## 导读

这是 Grafana Cloud 的月度功能汇总，回答的是「这个月云服务上多了什么、我该不该改现有流程」。结论集中在两件事上：一是**上手成本继续下降**——安装从三条命令变一条、卸载从一个页面里的手动清理变一键联动删除；二是**规模化使用时的可操作性提升**——告警规则组可折叠、检查列表可过滤排序批量操作，这些都是检查项从十几条涨到上百条之后才会痛的痛点。读完你会知道 2021 年 3 月 Grafana Cloud 的能力边界，以及这些改动分别解决的是「第一次用」还是「用久了」的问题。

---

作为 [Grafana Cloud](https://grafana.com/products/cloud/?pg=whats-new-in-grafana-cloud-for-march-2021-improvements-to-alerting-synthetic-monitoring-and-more&plcmt=in-text) 的产品经理，我一直紧密跟进工程团队在做的所有新功能，从最开始的构思一直到发布。我们总乐于和社区分享进展，让大家都能试用并反馈。所以从本月起，我会在博客上每月汇总 Grafana Cloud 的最新功能与改进。

如果你还不熟悉它：Grafana Cloud 是上手观测指标（[Prometheus](https://grafana.com/oss/prometheus/?pg=whats-new-in-grafana-cloud-for-march-2021-improvements-to-alerting-synthetic-monitoring-and-more&plcmt=in-text) 与 Graphite）、日志（Grafana Loki）、链路追踪（Grafana Tempo）和面板最省事的方式。我们提供[免费与付费的 Grafana Cloud 套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=whats-new-in-grafana-cloud-for-march-2021-improvements-to-alerting-synthetic-monitoring-and-more&plcmt=in-text)适配各种场景——你现在就可以[免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

以下是我们最近在做的事！Grafana Cloud 用户将在接下来几周内陆续看到这些功能上线。

## Agent 与 integrations

我们持续对 agent 和 integrations 做大改进，给你更多方式以[尽可能小的摩擦](https://grafana.com/blog/2021/01/13/how-to-get-started-quickly-with-metrics-logs-and-traces-using-grafana-cloud-integrations/?pg=whats-new-in-grafana-cloud-for-march-2021-improvements-to-alerting-synthetic-monitoring-and-more&plcmt=in-text)开始监控你的系统。

- agent 和 integrations 现在比以往更容易安装，已按 RedHat 系或 Debian 系操作系统为不同架构分别打包。这意味着你现在只需**一条**复制粘贴的命令就能配置一个新集成，而不是三条。

> 💡 **译注**：为什么「三条命令变一条」在这种产品里是件大事？Grafana Cloud 的接入路径是「装 Agent → 启用 integration → 配置 scrape 与 remote_write」，过去每一步都要单独复制一段命令或一段 YAML，任何一处粘错都会让数据静默地不出现。打包成按发行版区分的单个安装包之后，命令里已经内嵌了正确的仓库地址、包名和配置模板，把最容易出错的环节从用户手里收回到构建流程里——这是 SaaS 产品降低激活失败率的典型手法，比多加十篇文档有效。

- 集成管理变得更简单了，集成管理页新增了一键卸载。它会自动删除与该集成绑定的 Grafana dashboard 文件夹及其内容，以及 cloud alerting 规则组及其内容。

## Cloud alerting

cloud alerting 界面发布了几项使用体验上的改进：

- **Rules** 页已更新，可读性更好。作为这次改动的一部分，规则组现在在列表中可以折叠，跨组的规则也更易区分。

- **Notifications** 页新增了日期与时间筛选，用法与你在查询里套用时间范围类似。

- **Silences** 页新增了时间范围选择器，安排新静默时定义时间区间更方便了。

## 合成监控

Checks 页做了一次中等规模的重设计以提升可用性。现在一眼就能看清系统状态，因为我们加了更清晰的标签和更好的配色，用来区分不同的检查类型与状态。

此外：

- 你现在可以直接在 **Checks** 主页面启用、禁用和删除一条检查，不必逐个打开。借此你还能在主页面跨多条检查**批量**执行同样的操作。

- 排序与过滤选项更强了。现在可以按状态和标签过滤，或按 job 名升序、降序排序。
- 还新增了紧凑列表视图，在长长的检查列表里扫读更方便。

## 新增与更新的指南

最后，看看我们发布的这几篇指南，它们能帮你上手 Grafana Cloud：

- [通过 Grafana Agent 把现有日志发送到 Grafana Cloud 的 QuickStart 教程](https://grafana.com/docs/grafana-cloud/quickstart/logs_agent_linuxnode/?pg=whats-new-in-grafana-cloud-for-march-2021-improvements-to-alerting-synthetic-monitoring-and-more&plcmt=in-text)
- [把 Kubernetes 指标发送到 Grafana Cloud 的 QuickStart 教程](https://grafana.com/docs/grafana-cloud/quickstart/prometheus_operator/?pg=whats-new-in-grafana-cloud-for-march-2021-improvements-to-alerting-synthetic-monitoring-and-more&plcmt=in-text)

下个月我会带着更多更新回来。在那之前，请告诉我们你对这些新功能和改进的看法！

---

## 总结

- **这一批改动的主线是「降低操作成本」，不是「增加新能力」**：安装、卸载、折叠、批量、过滤——全部指向同一个方向：让已有的东西少点几下。
- **一键卸载是双向的**：它连带删除 dashboard 文件夹与告警规则组，方便的同时也意味着误点会带走整套配置；删之前确认集成名下确实没有你在用的面板与规则。
- **告警界面的三处改进都围绕时间维度**：Notifications 的日期筛选、Silences 的时间范围选择器，说明「按时间回看通知」是当时真实的高频诉求。
- **合成监控的改动针对规模化**：单个检查时列表视图够用，检查数上百之后，批量启停、紧凑视图、按标签过滤才是刚需。
- **2021 年 3 月的 Grafana Cloud 边界**：指标是 Prometheus / Graphite，日志是 Loki，追踪是 Tempo，接入靠 Grafana Agent + integrations，告警是独立的 cloud alerting 而非 Grafana 内置告警。
- 一句话：这是一份「用起来更顺」的月度清单，值得对照检查自己的接入流程里还有哪些手动步骤。

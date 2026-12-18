# 用全新的 Grafana Cloud 集成开始监控 GitLab

> 原文标题：Start monitoring GitLab with our new Grafana Cloud integration
> 原文链接：https://grafana.com/blog/start-monitoring-gitlab-with-our-new-grafana-cloud-integration/
> 发布日期：2023-05-23

---


## 核心要点

- 你肯定想知道什么时候有大量失败请求——当它们超过临界阈值持续 5 分钟以上时，我们会向你告警
- 1. 使用 GitLab 集成需要一个 Grafana Cloud 账号
- 3. 安装 GitLab Infrastructure Integration，并配置 Grafana Agent 从中采集日志与指标
- 这让诸如大量 500 错误之类的问题无处藏身
- 当然，你不需要一直把仪表盘挂在屏幕上，因为当 5XX 或 4XX 过多时我们也会告警

## 导读

[GitLab](https://about.gitlab.com/) 是一款广受欢迎的开源 DevSecOps 软件开发平台。其企业版（Enterprise Edition）是一个基于 Web 的 Git 仓库管理器，让团队可以协作编写代码，并把构建、测试、部署应用的流程自动化。（全文分 3 个小节展开。）

---

我们此前已经提供了 [GitLab 数据源插件](https://grafana.com/grafana/plugins/grafana-gitlab-datasource/?pg=start-monitoring-gitlab-with-our-new-grafana-cloud-integration&plcmt=in-text)，让你能在 Grafana 仪表盘上查询与可视化 GitLab 实例中的数据。它能访问并可视化 GitLab 实例中的各类数据，例如仓库统计、合并请求（merge request）、流水线与 issue。这个插件侧重的是在 Grafana 内获取并展示特定的 GitLab 数据。

现在我们很自豪地推出[另一种 GitLab 集成](https://grafana.com/solutions/gitlab/monitor/?pg=blog&plcmt=body-txt)——一个全新的**可观测性集成**，帮助你**监控系统本身**。它旨在帮助你监控与观测 GitLab 实例相关的特定指标与日志，并给出对 HTTP 请求速率、HTTP 请求延迟、CI 流水线创建速率等指标的洞察。

此外，该集成支持通过 Promtail 之类的 agent 抓取 Rails 错误日志。它提供预置仪表盘来可视化这些指标与日志，让你全面掌握 GitLab 环境的可观测性状况。

下面我们来走一遍如何便捷地创建 Grafana Cloud 账号并开始监控你的 GitLab 实例！

## 如何为 Grafana Cloud 配置 GitLab 集成

GitLab 集成使用 Grafana Agent 采集用于监控 GitLab EE（企业版）实例的指标。这样我们就能用单个 agent 与单份配置同时采集服务器的指标和日志，你只需几个简单步骤就能用 Grafana Cloud 监控 GitLab 部署：

1. 使用 GitLab 集成需要一个 Grafana Cloud 账号。如果你还没有，可以[立即注册免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。
2. 在 Grafana Cloud 上的 Grafana 实例中，使用左侧导航进入 Connections Console（Home > Connections > Connect data）。
3. 安装 GitLab Infrastructure Integration，并配置 Grafana Agent 从中采集日志与指标。详情请参考[如何安装与管理集成](https://grafana.com/docs/grafana-cloud/integrations/install-and-manage-integrations/?pg=start-monitoring-gitlab-with-our-new-grafana-cloud-integration&plcmt=in-text)文档。关于为本集成配置 Grafana Agent 的细节，请参考 [GitLab 集成文档](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-gitlab?pg=start-monitoring-gitlab-with-our-new-grafana-cloud-integration&plcmt=in-text)。

> 💡 **译注**：要注意这里有两类「集成」的分野：**数据源插件（datasource plugin）**把 GitLab 当作数据源去查询它里面*有什么*（仓库、MR、issue），本质是业务数据可视化；**可观测性集成（observability integration）**关注的是 GitLab 这个*服务本身健康不健康*（请求速率、延迟、5xx、CI runner 认证失败），本质是 SRE 视角。同一个产品，两个完全不同的观测目标。

## 开始监控你的 GitLab 实例

集成安装完成后，你会在 Grafana Cloud 账号中自动看到一套预置的 GitLab 仪表盘以及一组 GitLab 相关告警。

### GitLab 概览仪表盘

我们把监控 GitLab 实例所需的一切都收进了单个仪表盘。

Overview 仪表盘让你确信一切都按预期运行，顶部面板按响应码可视化流量。这让诸如大量 500 错误之类的问题无处藏身。当然，你不需要一直把仪表盘挂在屏幕上，因为当 5XX 或 4XX 过多时我们也会告警。

此外，我们展示平均请求延迟，帮你盯住成功请求的性能表现。

仪表盘还包含一个日志面板，让你能把日志与指标关联起来排查问题，识别任何可能影响系统的错误或问题。

仪表盘再往下，我们用 job 激活数、创建的流水线数、创建的流水线构建数、构建 trace 操作数等指标帮你监控流水线活动。

为什么要监控这些？看一个例子：GitLab 中的 job 激活（job activation）发生在流水线里某个 job 被启动、要执行特定任务时，例如构建应用、运行测试或部署代码。密切关注 job 激活数，你就能确保流水线顺畅高效地运行，并且没有影响整体性能的瓶颈。

我们监控的部分指标包括：

- gitlab\_ci\_active\_jobs\_sum
- gitlab\_ci\_runner\_authentication\_failure\_total
- gitlab\_ci\_trace\_operations\_total
- http\_requests\_total
- job\_register\_attempts\_failed\_total
- pipelines\_created\_total
- user\_session\_logins\_total

### GitLab 告警

该集成还打包了一批实用告警。我来解释其中几个。

**GitLabHighRunnerAuthFailure**

当 runner 认证失败占比很高时，它会向你发出警告。

在 GitLab 中，runner 是运行在某台机器上、执行 GitLab CI/CD 流水线中定义 job 的程序。流水线触发时，GitLab 会选择一个 runner 来执行流水线中定义的 job。runner 随后拉取流水线代码与所需依赖，并执行流水线 job。runner 认证失败发生在 runner 无法通过 GitLab 认证、进而无法执行被分配的 job 时。原因可能有很多，比如认证凭据不正确、网络问题，或 runner 配置错误。

如果出现大量认证失败，你应该确认不存在安全问题，比如有人在试图未授权访问 runner……

**GitLabHigh5xxResponses**

你肯定想知道什么时候有大量失败请求——当它们超过临界阈值持续 5 分钟以上时，我们会向你告警。

**GitLabHigh4xxResponses**

当 HTTP 4XX 错误率很高时，我们会向你发出警告。

例如，如果出现大量 404 错误（Not Found）或 403 错误（Forbidden），这可能意味着 runner 在访问 GitLab 仓库或 registry 时出了问题。

所有告警阈值都是默认示例，可以按你的环境需求配置。

下图示意 GitLab 观测数据的采集与产出链路：

```
   客户环境                                   Grafana Cloud
   ┌───────────────────────────┐
   │ GitLab EE 实例            │
   │  · /metrics（Puma/Sidekiq）│
   │  · Rails 错误日志          │
   └─────────────┬─────────────┘
                 │ scrape + 日志采集
                 ▼
   ┌───────────────────────────┐
   │ Grafana Agent             │
   │  单 agent、单份配置        │
   └─────────────┬─────────────┘
                 │ remote_write / logs push
                 ▼
   ┌───────────────────────────────────────────────────────┐
   │ Grafana Cloud                                         │
   │  ┌───────────────────────┐  ┌──────────────────────┐ │
   │  │ Overview dashboard    │  │ 告警规则             │ │
   │  │ · 按响应码的流量      │  │ · RunnerAuthFailure  │ │
   │  │ · 平均请求延迟        │  │ · High5xxResponses   │ │
   │  │ · 流水线活动          │  │ · High4xxResponses   │ │
   │  │ · 日志面板（关联）    │  └──────────────────────┘ │
   │  └───────────────────────┘                            │
   └───────────────────────────────────────────────────────┘
```

指标回答「服务现在怎么样」，日志回答「具体哪一步出错」，两者的关联是排障效率的关键。

## 今天就开始使用 Grafana Cloud 的 GitLab 集成

这些仪表盘与告警能帮你立刻把 GitLab 实例纳入监控。集成跑起来之后，你就能更快排查问题，确保软件开发生命周期顺畅推进。

试试我们的 [GitLab 集成](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-gitlab/?pg=blog&plcmt=body-txt)，并告诉我们你的想法！你可以在 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #Integrations 频道联系我们。

如果你想监控更多环境，请看看我们的[解决方案页面](https://grafana.com/solutions/?pg=start-monitoring-gitlab-with-our-new-grafana-cloud-integration&plcmt=in-text)，那里列出了我们能用 Grafana Cloud 帮你可视化与监控的其他工具与平台。在 Grafana Labs，我们秉持[「大帐篷」（big tent）理念](https://vmblog.com/archive/2022/05/12/grafana-s-big-tent-more-than-just-choosing-your-own-observability-strategy.aspx#.ZGYza3bMKJE)，尽可能在更多数据源与环境之间提供一致的体验，并持续扩展集成以满足社区需求。

*Grafana Cloud 是上手 metrics、logs、traces 与仪表盘最便捷的方式。我们提供慷慨的永久免费额度，并为各种使用场景准备了方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 你肯定想知道什么时候有大量失败请求——当它们超过临界阈值持续 5 分钟以上时，我们会向你告警
- 1. 使用 GitLab 集成需要一个 Grafana Cloud 账号
- 3. 安装 GitLab Infrastructure Integration，并配置 Grafana Agent 从中采集日志与指标

**行文脉络**

- 如何为 Grafana Cloud 配置 GitLab 集成
- 开始监控你的 GitLab 实例
- 今天就开始使用 Grafana Cloud 的 GitLab 集成

*（本段由正文结构与核心要点自动整理。）*

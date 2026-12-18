# 在 Grafana Cloud 中推出面向 Prometheus 的无 agent 监控

> 原文标题：Introducing agentless monitoring for Prometheus in Grafana Cloud
> 原文链接：https://grafana.com/blog/introducing-agentless-monitoring-for-prometheus-in-grafana-cloud/
> 发布日期：2023-09-22

---


## 核心要点

- 每个 Supabase 实例都有一个专属 URL，在 /customer/v1/privileged/metrics 路径下暴露指标
- %3Aquality(90)%2F&w=3840&q=75)
- 1. 登录你的 Grafana Cloud 账号（使用 Metrics Endpoint 集成的前提）
- ） 2. 在 Grafana 实例中用左侧导航进入 Connections Console（Home Connections Connect Data）
- 5. Basic Auth 的用户名为 service_role，密码是前面记录的 service_role 密钥

## 导读

我们很高兴宣布 [Metrics Endpoint 集成](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-metrics-endpoint/?pg=blog&plcmt=body-txt) —— 这是我们的无 agent 方案，可以从互联网上任何兼容的端点把你的 Prometheus 指标带入 Grafana Cloud。（全文分 3 个小节展开。）

---

[Grafana Cloud 解决方案](https://grafana.com/solutions/?pg=blog&plcmt=body-txt)为你的基础设施提供无缝的可观测性体验。工程师可以获得开箱即用的看板、规则与告警，用来可视化重要信息，并在需要关注时收到通知。然而，其中许多解决方案都需要你运行一个 agent（例如 [Grafana Agent](https://grafana.com/docs/agent/latest/about/?pg=blog&plcmt=body-txt)），以便采集 telemetry 数据并发送到云上。这样做虽然效果好，但有些用户宁愿避免这部分运维开销，把它卸载给 Grafana Cloud。

如果你正是这样的人，并且在使用 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)，那你走运了。Metrics Endpoint 解决方案是一项无 agent 集成，你可以用它把 Prometheus 指标从可公网访问的主机直接转发到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，完全不需要自己托管任何基础设施！

## 我们为什么对 Prometheus 无 agent 监控感到兴奋

许多用户在 Grafana Cloud 里看到自己的数据会很兴奋，但一想到要额外搭基础设施来放 Grafana Agent 这类 agent，就没那么兴奋了。对使用 SaaS 的用户尤其如此，因为他们可能并不在平台内使用专属基础设施。对这些用户来说，在数据源与 Grafana Cloud 之间托管一个 agent 作为中介，是个并不轻松的过程。

目前，Grafana Cloud 中只有少数几个集成是「无 agent」的 —— 例如 AWS CloudWatch 与 Confluent Cloud。这意味着抓取指标所需的基础设施与 agent 由 Grafana Labs 代你提供。当你的指标可以通过互联网访问时，这类方案效果很好，因为它提供了从这些平台把数据接入 Grafana Cloud 的无缝体验。

今天，我们很高兴扩展这项能力，使其兼容在公网上暴露 Prometheus 指标的*任何*提供商。这项集成的灵感来自最近一次黑客松 —— 当时我们问自己：能否用一个通吃方案来扩充现有的无 agent 集成目录，从任何地方采集指标？经过那次尝试与后续开发，Metrics Endpoint 集成正是做到了这一点！

（请记住，尽管我们对无 agent 监控很兴奋，但对于在你基础设施内私有运行的系统，基于 agent 的集成依然更合适。）

下图示意两种采集方式的差异：

```
   有 agent（传统）                          无 agent（Metrics Endpoint）
   ┌───────────────────────────┐            ┌───────────────────────────┐
   │ 你的环境                  │            │ 你的环境                  │
   │  ┌─────────┐              │            │  ┌─────────┐              │
   │  │ 应用    │              │            │  │ 应用    │              │
   │  └────┬────┘              │            │  └────┬────┘              │
   │       ▼ /metrics          │            │       ▼ /metrics          │
   │  ┌──────────────┐         │            │  （公网 HTTPS 暴露）      │
   │  │ Grafana Agent│         │            │                           │
   │  └──────┬───────┘         │            │                           │
   └─────────┼─────────────────┘            └───────────┬───────────────┘
             │ remote_write                             │ 公网抓取
             ▼                                          ▼
   ┌───────────────────────────┐            ┌───────────────────────────┐
   │ Grafana Cloud             │            │ Grafana Cloud             │
   │                           │            │  （由 Grafana Labs 抓取） │
   └───────────────────────────┘            └───────────────────────────┘
```

差别只在「谁来抓」：有 agent 时抓取发生在你的网络内，无 agent 时由 Grafana Cloud 主动向你的公网端点发起抓取。

## 示例场景：监控 Supabase

Supabase 为开发者提供工具，以便快速、安全地构建高性能后端。每个 Supabase 实例都有一个专属 URL，在 `/customer/v1/privileged/metrics` 路径下暴露指标。

到目前为止，除非你自托管实例，否则必须搭一套完全独立的基础设施，只为托管 Grafana Agent 并把那些指标转发到 Grafana Cloud。而有了 Metrics Endpoint 解决方案，你只需创建一个 scrape job（抓取任务）—— 也就是一组配置，让你能创建该集成的多个实例。这些实例可以用各自的认证信息从不同目标采集指标。你还可以按对应的具体 job 来查询和筛选指标。

%3Aquality(90)%2F&w=3840&q=75)

要为 Supabase 创建 scrape job，你只需要 Supabase 项目指标的 URL 与路径，以及访问这些指标所需的 basic 认证凭证。

### 如何在 Grafana Cloud 中开始使用 Metrics Endpoint

开始之前，你需要：

- 一个暴露 Prometheus 兼容指标的 HTTPS 端点。**该端点必须可公网寻址，也就是能从公网访问。**
- 用于对该指标地址做认证的 basic 或 bearer 凭证

获取这些信息的具体方式取决于端点；对于 Supabase 项目，你需要打开 [supabase.com](https://supabase.com/) 上的项目面板，用左侧导航进入项目设置。

%3Aquality(90)%2F&w=3840&q=75)

进去后点击 API 区块，记下你的 `project ID` 与 `service_role` 密钥。它们将分别用于构造 URL 和认证。

%3Aquality(90)%2F&w=3840&q=75)

准备好一切后，按以下步骤操作：

1. 登录你的 Grafana Cloud 账号（使用 Metrics Endpoint 集成的前提）。（如果你还没有 Grafana Cloud 账号，可以[今天就注册永久免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。）
2. 在 Grafana 实例中用左侧导航进入 Connections Console（**Home** > **Connections** > **Connect Data**）。
3. 找到 **Metrics Endpoint** 集成，填入 **Scrape URL**（Prometheus 端点），在「Type of Authentication Credentials」下选择 **Bearer** 或 **Basic**，并用 **Test Connection** 按钮测试连接。
4. 如果使用 Supabase，你的 **Scrape URL** 是 `https://<project-ref>.supabase.co/customer/v1/privileged/metrics`，其中 `project-ref` 是前面记录的项目 ID。
5. Basic Auth 的用户名为 `service_role`，密码是前面记录的 service_role 密钥。

%3Aquality(90)%2F&w=3840&q=75)

1. 最后保存 scrape job，转到该方案自带的内置看板，就能看到指标进来了！

%3Aquality(90)%2F&w=3840&q=75)

## 今天就试试 Grafana Cloud 中的 Metrics Endpoint

如上面所示，Metrics Endpoint 集成只需几次点击，就能让你快速轻松地把指标监控跑起来。该集成现已在 Grafana Cloud 中提供，试试看并告诉我们你的想法！你可以在 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #Integrations 频道联系我们。

如果你想监控更多环境，请查看我们的 solutions 页面，了解我们能帮你用 Grafana Cloud 可视化与监控的其他工具与平台清单。在 Grafana Labs，我们秉持「大帐篷」理念，致力于在尽可能多的数据源与环境之间提供一致的体验，也会持续扩展解决方案以满足社区需求。

> 💡 **译注**：无 agent 抓取的前提是**端点可从公网访问**，这在生产上通常意味着要额外做认证与网络暴露控制。文中 Supabase 使用 `service_role`（具备高权限的服务端密钥）做 Basic Auth，实践时应通过 IP allowlist 或专用只读账号收敛风险，避免把高权限密钥用于监控抓取。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 与看板最省事的方式。我们最近为慷慨的永久免费版增加了新功能，包括三个用户可使用全部 Enterprise 插件，并且有针对各种场景的套餐。[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 每个 Supabase 实例都有一个专属 URL，在 /customer/v1/privileged/metrics 路径下暴露指标
- %3Aquality(90)%2F&w=3840&q=75)
- 1. 登录你的 Grafana Cloud 账号（使用 Metrics Endpoint 集成的前提）

**行文脉络**

- 我们为什么对 Prometheus 无 agent 监控感到兴奋
- 示例场景：监控 Supabase
- 今天就试试 Grafana Cloud 中的 Metrics Endpoint

*（本段由正文结构与核心要点自动整理。）*

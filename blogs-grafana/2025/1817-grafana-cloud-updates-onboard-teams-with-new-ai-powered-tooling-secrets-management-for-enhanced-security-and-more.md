# Grafana Cloud 更新：用全新 AI 工具帮助团队上手、以 secrets management 增强安全性，以及更多

> 原文标题：Grafana Cloud updates: onboard teams with new AI-powered tooling, secrets management for enhanced security, and more
> 原文链接：https://grafana.com/blog/grafana-cloud-updates-onboard-teams-with-new-ai-powered-tooling-secrets-management-for-enhanced-security-and-more/
> 发布日期：2025-08-20

---


## 核心要点

- 在 k6 scripted 与 k6 browser 合成检查中按名字引用 secret
- 本地执行：k6 run test.js
- 云端执行：k6 cloud run test.js
- 本地执行、流式输出测试结果：k6 cloud run test.js --local-execution
- k6 扩展是一种扩展 k6 核心功能的方式

## 导读

我们会持续在我们完全托管的可观测性平台 Grafana Cloud 中推出有用的更新和有趣的功能，它由开源 Grafana LGTM Stack 驱动（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责 metrics）。（全文分 8 个小节展开。）

---

如果你错过了它们，下面是本月最棒的 Grafana Cloud 更新汇总。你也可以在我们的 [What's New in Grafana Cloud 文档](https://grafana.com/docs/grafana-cloud/whats-new/?pg=blog&plcmt=body-txt)中读到我们为 Grafana Cloud 添加的全部功能。

如果你还不是 Grafana Cloud 用户，今天就来[注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个账号！你可以用我们慷慨的 Cloud Free 套餐免费试用这些功能（以及更多）。

## 更简单地上手 Grafana Cloud：Grafana Assistant 现已公开预览

在 Grafana Labs，我们[相信](https://grafana.com/blog/2025/08/14/ai-in-observability-at-grafana-labs-making-observability-easy-and-accessible-for-everyone/?pg=grafana-cloud-updates-onboard-teams-with-new-ai-powered-tooling-secrets-management-for-enhanced-security-and-more&plcmt=in-text) AI 在可观测性中不只是一时的潮流。它将成为组织未来维持系统全面运转的不可或缺的一环。

这个信念持续影响着我们打造的工具。比如本月，我们很高兴地分享：Grafana Assistant——Grafana Cloud 中一个 AI 驱动的 agent，帮你用自然语言更快地查询、构建和排障——现已[进入公开预览](https://grafana.com/blog/2025/08/14/ai-for-grafana-onboarding-get-your-teams-started-quicker-with-grafana-assistant/?pg=grafana-cloud-updates-onboard-teams-with-new-ai-powered-tooling-secrets-management-for-enhanced-security-and-more&plcmt=in-text)。

Assistant 简化了写 PromQL、LogQL 或 TraceQL 查询、创建 dashboard 这类常见工作流——同时始终把控制权留给你。它通过让你能够做下面这些事来减少琐务、提升生产力：

- 更快地编写与调试查询
- 构建与优化 dashboard
- 排查问题与异常
- 理解遥测趋势与模式
- 更直观地浏览 Grafana
- 简化团队的上手过程

想了解更多 Grafana Assistant 的特性与用例，请访问我们的[文档](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/?pg=blog&plcmt=body-txt)。

## 安全存储凭证：Grafana Cloud Synthetic Monitoring 中的 secrets management

你的基础设施增长得越多，安全存储那些支撑可观测性 stack 的 API key、密码与 token 就越困难。

正因如此，本月我们在 Grafana Cloud 中[推出了 secrets management](https://grafana.com/whats-new/2025-08-12-secrets-management-for-synthetic-monitoring/?pg=blog&plcmt=body-txt)。目前处于公开预览阶段，secrets management 提供一个集中位置来安全地存储与管理 API key、密码、token 和凭证等值。Grafana Cloud 中第一个接入这套新 secret manager 的产品是 Synthetic Monitoring。

有了 Grafana Cloud Synthetic Monitoring 中的 secrets management，你可以：

- 创建 secret，并给它附加元数据，比如描述与标签。
- 在 [k6 scripted](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/checks/k6/?pg=blog&plcmt=body-txt) 与 [k6 browser](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/checks/k6-browser/?pg=blog&plcmt=body-txt) 合成检查中按名字引用 secret。
- 重置与撤销 secret 值。

目前创建、更新、删除 secret 的权限仅限 admin 用户。不过，任何有权限编辑 check 的人都可以使用 secret——前提是他们知道 secret 的名字。

![Synthetic Monitoring UI 截图，左侧是 "Create secret" 对话框，右侧是 "Secrets management" 区块](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x869%2Fd0a6feeaf9%2Fsecrets-management-config.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

目前 secret 只能在 scripted 与 browser check 中访问，未来会支持更多 check 类型。

想了解更多，请参考我们的[博客文章](https://grafana.com/blog/2025/08/20/secure-credential-storage-for-your-observability-stack-introducing-secrets-management-in-grafana-cloud/?pg=grafana-cloud-updates-onboard-teams-with-new-ai-powered-tooling-secrets-management-for-enhanced-security-and-more&plcmt=in-text)以及我们的 [secrets management 文档](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/manage-secrets/?pg=blog&plcmt=body-txt)。

## 为追踪数据带来 LLM 驱动的洞察：Grafana Cloud Traces 支持 MCP

分布式追踪数据是一种独特而强大的可观测性信号，让你能理解服务之间如何交互、彼此关系如何。然而，有时把原始追踪数据变成可行动的洞察是困难的。

为帮你克服这个挑战，我们在 [Grafana Cloud Traces](https://grafana.com/products/cloud/traces/?pg=blog&plcmt=body-txt)（我们完全托管的分布式追踪系统，由 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=grafana-cloud-updates-on-board-teams-with-new-ai-powered-tooling-secrets-management-for-enhanced-security-and-more&plcmt=in-text) 驱动）中[添加了对 Model Context Protocol（MCP）的直接支持](https://grafana.com/whats-new/2025-08-08-access-tracing-data-using-mcp-server-in-grafana-cloud-traces/?pg=blog&plcmt=body-txt)。

[MCP](https://modelcontextprotocol.io/overview) 是由 Anthropic 开发、被广泛采用的协议，它标准化了应用如何向大语言模型（LLM）提供上下文。通过把 MCP 与 Grafana Cloud Traces 集成，你现在可以利用 [Claude Code](https://www.anthropic.com/claude-code) 或 [Cursor](https://cursor.com/en) 这类 LLM 驱动的工具来分析你的追踪数据并从中获取价值。

更具体地说，你可以用这个新集成更轻松地：

- **探索服务、理解交互**：LLM 可以通过分析追踪数据，教新开发者理解应用内的服务交互。
- **诊断与调查错误**：LLM 能帮你辨识并诊断系统中的错误。
- **优化性能、降低延迟**：LLM 能帮你找出延迟的成因，并指导你的优化工作。

为 Grafana Cloud Traces 配置 LLM agent 需要一个 Grafana Cloud API token 以及[相关配置](https://grafana.com/docs/grafana-cloud/send-data/traces/mcp-server/?pg=blog&plcmt=body-txt)。该功能目前处于公开预览阶段。想了解更多，请看[这篇博客文章](https://grafana.com/blog/2025/08/13/llm-powered-insights-into-your-tracing-data-introducing-mcp-support-in-grafana-cloud-traces/?pg=grafana-cloud-updates-onboard-teams-with-new-ai-powered-tooling-secrets-management-for-enhanced-security-and-more&plcmt=in-text)以及[我们的技术文档](https://grafana.com/docs/grafana-cloud/send-data/traces/mcp-server/?pg=blog&plcmt=body-txt)。

## 安全地查询数据源：Tailscale 与 Grafana Cloud 集成

我们知道用户想利用 Grafana Cloud 这类平台来可视化数据、获得有价值的洞察，同时又想让自己的数据源保持私有与安全。

这正是我们推出 [Tailscale](https://tailscale.com/) 与 Grafana Cloud 之间新集成所要达成的目标。该集成现处于私有预览阶段，让你可以借助 [Private Data Source Connect](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/private-data-source-connect/?pg=blog&plcmt=body-txt)，直接从你的 Grafana Cloud stack 查询你 Tailscale 网络（即 [tailnet](https://tailscale.com/kb/1136/tailnet)）中的数据源。

这个集成的关键好处包括：

- **安全且私密的数据访问**：用 Tailscale，查询私有数据源的过程可以保持私密——无需向公网开放任何 endpoint。
- **配置简化、运维开销降低**：用 Tailscale 做 Private Data Source Connect，是运行 PDC agent 之外更简单的选择。要连接 tailnet 上的数据源，你只需用 MagicDNS 输入该数据源的 tailnet 地址或机器名，并提供一个 Tailscale auth key。
- **用 Grafana Cloud 扩展可观测性**：相比自建 stack，Grafana Cloud 提供先进的可观测性方案与更高的便利性。你可以从任何地方查询私有网络中的数据源，这对分布式团队与远程办公非常理想。

想了解更多关于 Tailscale 与 Grafana Cloud 集成及其工作方式的信息，请访问[这篇博客文章](https://grafana.com/blog/2025/07/24/securely-query-data-sources-on-your-tailscale-network-using-private-data-source-connect-in-grafana-cloud/?pg=grafana-cloud-updates-onboard-teams-with-new-ai-powered-tooling-secrets-management-for-enhanced-security-and-more&plcmt=in-text)以及我们的 [Private Data Source Connect 文档](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/private-data-source-connect/?pg=blog&plcmt=body-txt)。

## Frontend Observability 的开箱即用告警

[Grafana Cloud Frontend Observability](https://grafana.com/products/cloud/frontend-observability-for-real-user-monitoring/?pg=blog&plcmt=body-txt) 是我们托管的真实用户监控（RUM）服务，它能为 web 应用的最终用户体验提供即时、清晰、可行动的洞察。

本月，为 Frontend Observability 配置告警的流程变得简单得多。

借助现已[正式可用](https://grafana.com/whats-new/2025-07-22-frontend-observability-out-of-the-box-alerting/?pg=blog&plcmt=body-txt)的 Grafana Cloud Frontend Observability 开箱即用告警，我们迈出了第一步，帮你配置 [Grafana 托管的告警](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-grafana-managed-rule/?pg=blog&plcmt=body-txt)，而你无需任何 Grafana Cloud 告警方面的经验。

用我们简单的工作流，你可以：

- 基于你 web 应用的错误与 web vital 指标启用并配置告警。
- 更快地找到并排查问题，因为告警配置与规则是自动处理的。
- 开发模板，帮你的前端应用扩大告警覆盖范围。

你可以访问我们的 [Frontend Observability 文档](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/alerting/?pg=blog&plcmt=body-txt)了解更多。

## Grafana Cloud IRM 中增强的事件管理

### 沟通事件状态更新

你现在可以在 [Grafana Cloud IRM](https://grafana.com/blog/2025/03/11/oncall-management-incident-response-grafana-cloud-irm/?pg=grafana-cloud-updates-onboard-teams-with-new-ai-powered-tooling-secrets-management-for-enhanced-security-and-more&plcmt=in-text) 的事件中[添加状态更新（Status updates）](https://grafana.com/whats-new/2025-07-23-communicate-incident-status-updates-with-grafana-irm/?pg=blog&plcmt=body-txt)，帮助你在事件期间让团队与干系人保持知情。

状态更新是结构化消息，在整个事件生命周期中传达关键信息。无论你是在确认影响范围、升级给另一个团队，还是解决该问题，都可以用状态更新来以一致、高信号的方式跟踪与分享进展。

你可以直接在 UI 中添加状态更新，也可以在关联的事件频道里使用以下 Slack 命令：

- 用 `/grafana incident update add <content>` 从 Slack 发布一条新的状态更新。
- 用 `/grafana incident update` 查看最新的状态更新。

该功能现已正式可用。要开始使用，在 Grafana Cloud IRM 中打开任意事件，找到**活动时间线（activity timeline）**中的 **Status updates** 区块。想了解更多，请访问[我们的文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/use/incident-management/status-updates/?pg=blog&plcmt=body-txt)。

### 全新的 incident webhook 体验

Grafana Cloud IRM 的出站 webhook（outgoing webhooks）[现已支持事件事件（incident events）](https://grafana.com/whats-new/2025-08-07-incident-webhooks-now-available-through-irm-shared-outgoing-webhooks/?pg=blog&plcmt=body-txt)，为自动化告警组与事件工作流提供统一体验。你可以从 **Outgoing Webhooks** 标签页配置 webhook，并基于关键的事件生命周期事件（比如事件被声明、更新或解决）触发请求。

有了这次更新，你可以：

- 自定义 webhook 请求，支持任意 HTTP 方法
- 使用模板化的 URL、header 与请求体
- 动态引用事件数据以及之前的 webhook 响应
- 直接从事件或告警组时间线查看 webhook 执行详情
- 用 Terraform 管理事件相关的 webhook 配置

旧的 Incident Outgoing Webhooks 应用与现有配置将继续工作。但我们建议迁移到共享的 IRM webhook 体验（现已正式可用），以利用最新特性并确保长期支持。

在[我们的文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/configure/integrations/webhooks/outgoing-webhooks/?pg=blog&plcmt=body-txt)中了解更多。

## Grafana Cloud k6 中的扩展与版本支持

我们很高兴宣布 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=grafana-cloud-updates-onboard-teams-with-new-ai-powered-tooling-secrets-management-for-enhanced-security-and-more&plcmt=in-text) 中 k6 扩展的[正式可用](https://grafana.com/whats-new/2025-08-18-extensions-and-version-support-in-grafana-cloud-k6/?pg=grafana-cloud-updates-on-board-teams-with-new-ai-powered-tooling-secrets-management-for-enhanced-security-and-more&plcmt=in-text)。Grafana Cloud k6 是由 [Grafana k6](https://grafana.com/docs/k6/latest/?pg=grafana-cloud-updates-onboard-teams-with-new-ai-powered-tooling-secrets-management-for-enhanced-security-and-more&plcmt=in-text) 驱动的托管性能测试平台。

[k6 扩展](https://grafana.com/docs/k6/latest/extensions/?pg=grafana-cloud-updates-onboard-teams-with-new-ai-powered-tooling-secrets-management-for-enhanced-security-and-more&plcmt=in-text)是一种扩展 k6 核心功能的方式。对 k6 开源用户来说，他们可以编写自定义扩展，然后构建一个新的 k6 二进制来在本地使用。对 Grafana Cloud k6 用户来说，你可以在运行测试脚本时使用这些扩展的一个子集，而无需构建自定义 k6 二进制。

现在你可以无缝地在 Grafana Cloud 与 k6 CLI 两处使用扩展：

- 本地执行：`k6 run test.js`
- 云端执行：`k6 cloud run test.js`
- 本地执行、流式输出测试结果：`k6 cloud run test.js --local-execution`

想了解更多，请访问[我们的文档](https://grafana.com/docs/grafana-cloud/testing/k6/author-run/use-k6-extensions/?pg=grafana-cloud-updates-onboard-teams-with-new-ai-powered-tooling-secrets-management-for-enhanced-security-and-more&plcmt=in-text)。

## Grafana Cloud 最新的 Enterprise 数据源与集成

最后，还有几种新方式可以通过集成与 Enterprise 数据源扩展 Grafana Cloud 的价值。

### 用 Anthropic 集成监控 Claude 的用量与成本

新的 [Anthropic integration for Grafana Cloud](https://grafana.com/blog/2025/08/19/how-to-monitor-claude-usage-and-costs-introducing-the-anthropic-integration-for-grafana-cloud/?pg=grafana-cloud-updates-onboard-teams-with-new-ai-powered-tooling-secrets-management-for-enhanced-security-and-more&plcmt=in-text)让你能在 Grafana Cloud 内直接连接 [Anthropic Usage and Cost API](https://docs.anthropic.com/en/api/admin-api/usage-cost)。

通过利用 Anthropic——开发 Claude 大语言模型（LLM）的那家 AI 公司——的用量数据，这个新集成能在 Grafana Cloud 内提供关于你 Claude LLM 成本与性能的实时洞察。而借助预构建的 dashboard 与告警，你可以立刻开始可视化并基于 Claude 数据采取行动。

![Grafana Cloud 预构建 dashboard 截图，展示 Anthropic API 用量指标](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F3024x1726%2Fcca55f846c%2Fanthropic-usage-dashboard_1.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

想了解更多关于 Grafana Cloud 的 Anthropic 集成，请查看[我们的文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-anthropic/?pg=blog&plcmt=body-txt)。

### 可视化 Jenkins 数据

新的 [Jenkins Enterprise 数据源](https://grafana.com/grafana/plugins/grafana-jenkins-datasource/?pg=blog&plcmt=body-txt)让你能在 Grafana Cloud 或 Grafana Enterprise 中查询并可视化 [Jenkins](https://www.jenkins.io/) 的指标。Jenkins 是一个开源自动化服务器，用于在持续集成（CI）与持续部署（CD）流水线中构建和部署项目。

这个数据源内置两个 dashboard，帮你快速开始可视化 Jenkins 数据：

- **Jenkins Overview dashboard**：提供 Jenkins 实例的概览，包括所有项目、节点、executor 状态与构建队列。
- **Jenkins DORA Metrics dashboard**：提供用于评估软件开发团队绩效的四个关键指标：部署频率、变更前置时间、变更失败率、服务恢复时间。

![Grafana dashboard 截图，展示四张图：部署频率、变更前置时间、变更失败率、服务恢复时间，跨 30 天](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x901%2F5520ac54db%2Fjenkins-enterprise-data-source-dashboard.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

想了解更多关于 Jenkins Enterprise 数据源（目前处于公开预览阶段）的信息，请查看我们的[文档](https://grafana.com/docs/plugins/grafana-jenkins-datasource/latest/?pg=grafana-cloud-updates-onboard-teams-with-new-ai-powered-tooling-secrets-management-for-enhanced-security-and-more&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

下图汇总本次更新涉及的八个方向，以及它们在可观测性链路中的位置：

```
                      可观测性生命周期
   ┌──────────┬──────────┬──────────┬──────────┬──────────┐
   │  上手    │  采集    │  存储    │  查询    │  响应    │
   └────┬─────┴────┬─────┴────┬─────┴────┬─────┴────┬─────┘
        │          │          │          │          │
        ▼          ▼          ▼          ▼          ▼
  ┌──────────┐┌─────────┐┌────────┐┌────────┐┌──────────┐
  │Assistant ││Secrets  ││Anthropic││MCP     ││IRM 状态  │
  │公开预览  ││Mgmt     ││集成     ││(Traces)││更新      │
  │          ││(合成监控)││(成本)   ││        ││IRM 出站  │
  └──────────┘└─────────┘└────────┘└────────┘│webhook   │
        │          │          │          │   └──────────┘
        │          ▼          ▼          ▼          ▲
        │    ┌──────────┐┌─────────┐┌────────┐    │
        │    │Tailscale ││Jenkins  ││Frontend│────┘
        │    │+ PDC     ││Enterprise││Obs 告警│
        │    │(私有查询) ││(DORA)   ││(开箱即用)│
        │    └──────────┘└─────────┘└────────┘
        ▼
  ┌──────────────────────────────────────────────┐
  │  k6 扩展 GA：本地/云端执行同一套脚本            │
  └──────────────────────────────────────────────┘
```

> 💡 **译注**：**读懂这类月度汇总文的关键，是先看每一项"处于哪个阶段"**。文中反复出现的措辞其实是严格的阶段标记：**public preview（公开预览）**表示可以试、但接口与行为可能变；**private preview（私有预览）**表示要申请才能用（这里的 Tailscale 集成就是）；**generally available / GA（正式可用）**表示有支持承诺、可以上生产。按这个标准筛一遍本次更新：GA 的是 Frontend Observability 开箱即用告警、IRM 状态更新、IRM 共享出站 webhook、k6 扩展；公开预览的是 Grafana Assistant、secrets management、MCP 支持、Jenkins 数据源；私有预览的是 Tailscale 集成。**把预览特性直接放进生产告警链路是有风险的**——尤其是 Assistant 与 MCP 这类还在快速迭代的 AI 特性。

> 💡 **译注**：**secrets management 这一节的权限设计值得仔细看**：创建/更新/删除 secret 仅限 admin，但"任何有权限编辑 check 的人都可以使用 secret——前提是他们知道 secret 的名字"。这是一种**"知道名字即可用"的授权模型**（类似 Kubernetes 的 Secret 语义）。它的好处是简单、便于自动化；它的隐含风险是**"知道名字"本身成了访问控制的实际边界**——如果 secret 的命名有规律（比如 `prod-stripe-key`），一个能编辑 check 的人就能猜到并使用他没被授权接触的凭证。实践建议：**secret 名字不要泄露业务含义**，并且对"谁能编辑 check"这个权限本身收紧。

> 💡 **译注**：**MCP 支持与 Assistant 是两件事，别混在一起**。Assistant 是 Grafana Cloud **内部**的 agent（你在 UI 里跟它聊天，它直接调 Grafana API）；MCP 是让**外部** AI 工具（Claude Code、Cursor）接入的协议。前者是产品，后者是接口。这个区别对落地很重要：如果你想让团队里已经在用 Claude Code 的工程师直接查生产 trace、不必切到 Grafana 界面，那你要的是 MCP；如果你想让不写代码的运营同事也能看懂 dashboard，那你要的是 Assistant。本月的更新把两条路都开了一条缝，但**都还在预览阶段**。

> 💡 **译注**：**Tailscale + PDC 这一项解决的是可观测性落地里最常被低估的一个障碍**。大多数公司的数据源（数据库、内部 Prometheus、机房里的老系统）都在私有网络里，而 Grafana Cloud 在公网。传统解法有两个：开防火墙端口（安全团队不会同意），或者部署 PDC agent（多一个要维护的组件）。Tailscale 方案把这件事变成了"在 tailnet 里加一个节点"——**用 MagicDNS 写机器名，加一个 auth key，就完事**。它之所以值得关注，不是因为技术多新，而是因为**它把一个"要跨部门审批两周"的事变成了"十分钟的自助操作"**。这类"降低组织摩擦"的更新，往往比新功能更能提升实际采用率。

> 💡 **译注**：**Jenkins 的 DORA Metrics dashboard 里的四个指标值得记住，因为它们是评估交付效能的行业标准**：**部署频率**（多久发一次）、**变更前置时间**（commit 到上线的时长）、**变更失败率**（发布导致故障的比例）、**服务恢复时间**（出故障后多久恢复）。这四项之所以被选中，是因为它们**成对地互相制衡**：只看部署频率会鼓励鲁莽发布，加上变更失败率就平衡了；只看恢复时间会鼓励掩盖故障，加上变更失败率就暴露了。**如果你要引入 DORA 指标，务必四项一起上**，只挑一两项几乎必然导致指标被"优化"而非改进。

---

## 总结

**关键结论**

- 在 k6 scripted 与 k6 browser 合成检查中按名字引用 secret
- 本地执行：k6 run test.js
- 云端执行：k6 cloud run test.js

**行文脉络**

- 更简单地上手 Grafana Cloud：Grafana Assistant 现已公开预览
- 安全存储凭证：Grafana Cloud Synthetic Monitoring 中的 secrets management
- 为追踪数据带来 LLM 驱动的洞察：Grafana Cloud Traces 支持 MCP
- 安全地查询数据源：Tailscale 与 Grafana Cloud 集成
- Frontend Observability 的开箱即用告警
- Grafana Cloud IRM 中增强的事件管理
- Grafana Cloud k6 中的扩展与版本支持
- Grafana Cloud 最新的 Enterprise 数据源与集成

*（本段由正文结构与核心要点自动整理。）*

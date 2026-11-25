# 用 GitLab 与 Grafana 打造无服务器的 CI/CD 可观测性

> 原文标题：A serverless approach to CI/CD observability with GitLab and Grafana
> 原文链接：https://grafana.com/blog/a-serverless-approach-to-ci-cd-observability-with-gitlab-and-grafana/
> 发布日期：2025-10-10

---


## 核心要点

- 你可以在 30 分钟内让 GitLab 事件流入 Grafana Cloud
- 1. 部署 Lambda 函数，带上你的 Grafana Cloud 凭证
- 2. 创建 API Gateway endpoint 用来接收 webhooks
- 3. 配置 GitLab webhooks 指向你的 endpoint
- 4. 开始构建 dashboard，用上你新的 GitLab 数据流

## 导读

在今天这样一个节奏飞快的开发环境里，搞清楚 CI/CD pipeline 里正在发生什么至关重要。然而，许多团队都被割裂的工具链困扰，很难对开发全生命周期有一个整体视图。（全文分 6 个小节展开。）

---

比如，如果你用 GitLab 做 CI/CD、用 Grafana 做可观测性，你很可能遇到过这个挑战：**怎么把 GitLab 的事件接进你已有的可观测性与告警基础设施？**

这正是我创建 [lambda-gitlab-loki](https://github.com/danifitz/gitlab-logs-grafana-loki) 时想解决的问题——一个轻量、无服务器的开源项目，把 GitLab webhooks 与 [Grafana Cloud Logs](https://grafana.com/products/cloud/logs/?pg=blog&plcmt=body-txt) 桥接起来，后者由我们的开源日志聚合系统 [Grafana Loki](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=body-txt) 驱动。

## 孤立 CI/CD 可见性的问题

如今大多数开发团队针对工作流的不同方面使用不同工具。GitLab 擅长源码管理与 CI/CD，Grafana 则提供无可比拟的可观测性 dashboard 与告警能力。然而，这些工具常常各自为政。

当问题发生时，团队发现自己要在多个界面之间来回切换：

- 在 GitLab 里查 pipeline 状态
- 在 Grafana 里看应用指标
- 在**又一个**工具里查基础设施日志
- 手工把 GitLab 里的部署事件与 Grafana 里的性能变化对应起来

这种割裂降低了你对 CI/CD pipeline 趋势与模式的可见性，也拖慢了故障响应——因为你没法快速把部署事件与系统行为关联起来。同时你也被迫在代码变更与系统指标之间做手工关联，而且很可能因为这些互不相连的监控系统而陷入告警疲劳。

## 统一可观测性如何补上这道缺口

lambda-gitlab-loki 同时借用了两个平台的长处，并把它们无缝连接起来。通过使用 GitLab webhooks 与 Grafana Cloud，我们能创造一种统一的可观测性体验，带来多方面好处。

### 实时 pipeline 监控

每一个 GitLab 事件——从 push、merge request 到 pipeline 完成与部署——都以结构化日志的形式直接流入 Loki。这意味着你可以：

- 实时监控 pipeline 的成功/失败率
- 追踪部署频率与时机
- 把代码变更与系统性能关联起来
- 为构建失败或异常部署模式设置告警

### 强大的 LogQL 查询

把 GitLab 事件存进 Grafana Cloud 之后，你就能用 LogQL 随心切割 CI/CD 数据：

```logql
sum by (project_name) (
  count_over_time(
    {job="gitlab-webhook"} 
    | json 
    | object_kind="pipeline" 
    | object_attributes_status="success"[24h]
  )
)
```

### 带上下文的 dashboard

你还可以创建把应用指标与 CI/CD 事件结合起来的 Grafana dashboard。想想看能同时看到：

- 应用响应时间，并带上部署标记
- 错误率，并与具体 commit 对应
- 资源使用趋势，与发布速度并排
- 由 GitLab 活动推导出的团队生产力指标

我为这个集成选择 AWS Lambda，原因有几条：

- **成本效率**：大多数 GitLab webhook 都是低频事件。借助 Lambda 的按执行付费模型，你只为真实的 webhook 处理付费。对典型开发团队来说，这通常意味着每月成本低于 1 美元。
- **零基础设施管理**：没有服务器要维护，没有扩缩容要操心，没有安全补丁要打。Lambda 承担全部运维开销，让你专注从数据中提炼洞察。
- **内置可靠性**：Lambda 提供自动重试逻辑、扩缩容与监控。你的 webhook 处理会变得和 AWS 自身的基础设施一样可靠。
- **集成简单**：无服务器方式让集成变得直接——只要把 GitLab webhook 指向一个 API Gateway endpoint 就完事了。

> 💡 **译注**：**把 CI/CD 事件当"日志"存进 Loki 而不是当"指标"存进 Prometheus，这个选择是整个方案里最关键的技术决策，值得展开**。**直觉上，你关心的东西都是数值**：**构建耗时多少、每天部署几次、失败率多少**——**这些听起来天生就是 metrics**。**但如果一开始就写成 metrics，你必须在写入前决定好维度**：**`deploy_count{project, branch, env, status}`**——**而维度一旦定下就很难改**（**因为已经写进时序库了**）。**过两周你想按"提交者"或"触发方式（手动/定时/推送）"看，对不起了**。**日志的模型相反**：**整条事件的完整 JSON 原样存下来，查询时才从中抽字段**——**`| json | object_kind="pipeline" | object_attributes_status="success"`**。**上面那段 LogQL 就是这个思路的体现：它没有预先定义任何指标，而是在查询时临时按 `project_name` 聚合、在 24 小时窗口里数次数**。**代价是**：**日志查询比时序查询慢、也更贵**（**要扫数据**），**而且 Loki 对高基数 label 有严格限制**（**所以 `project_name` 是作为 JSON 字段提取的，不能当 label**）。**但在这个场景里这个代价完全可接受**：**webhook 事件量极小（一个团队一天几十到几百条），存几个月也就几万行**——**用日志换来的灵活性远大于性能损失**。**这也是作者在"学到的经验"里那句"structured logging wins"的真正含义**：**不是"日志比指标好"，而是"当你还**不知道自己要按什么维度切**时，先把原始事件存下来，别急着预聚合"**。**一般规律是**：**已知恒定要监控的数值 → 指标（成本低、查询快、可长期保留）；需要事后探索、维度未定的 → 日志或宽事件（灵活但贵，适合低量高频变更的场景）**。

## 改进告警、趋势分析、故障响应与合规

一旦你的 GitLab 事件流入 Grafana Cloud，一整个世界就打开了：

- **高级告警**：在 Grafana Alerting 中为反复失败的 pipeline、异常长的构建时间、部署频率跌破阈值，以及特定类型的 GitLab 事件（比如向 main 强制推送）设置告警。
- **趋势分析**：理解你的开发模式，比如团队活跃度、部署频率的变化、CI/CD 活动一天中最忙的时段，以及各项目的 pipeline 耗时差异。
- **故障响应**：快速关联数据，更快解决故障。例如，你可以把这几类数据组合起来——上次成功部署是什么时候、最近几次发布包含哪些 commit、故障前后有哪些 pipeline 失败、当前指标与之前部署周期相比如何。
- **合规与报告**：为审计目的生成部署频率报告、变更失败率与恢复时间、开发者生产力指标、跨不同项目的发布节奏等等。

## 如何开始

这个方案的美妙之处在于它的简单。你可以在 30 分钟内让 GitLab 事件流入 Grafana Cloud：

1. **部署 Lambda 函数**，带上你的 Grafana Cloud 凭证。
2. **创建 API Gateway** endpoint 用来接收 webhooks。
3. **配置 GitLab webhooks** 指向你的 endpoint。
4. **开始构建 dashboard**，用上你新的 GitLab 数据流。

整个方案只有 69 行 Python 代码，却解锁了原本需要复杂、昂贵企业级方案才能做到的强大可观测性能力。（完整的逐步说明见[这里](https://github.com/danifitz/gitlab-logs-grafana-loki?tab=readme-ov-file#setup)。）

> 注意：我推荐 Lambda-gitlab-loki 搭配 Grafana Cloud 使用，因为这样你完全不需要管理底层基础设施。我们甚至还有一个慷慨的[永久免费套餐](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。不过，本文列出的步骤也可以用在开源的 Loki 上。

## 学到的经验，以及 CI/CD 可观测性的未来

构建这个集成的过程让我学到了一些关于现代可观测性的重要经验：

- **Webhooks 很强大**：GitLab 的 webhook 体系覆盖极其全面，几乎对开发工作流中的每一个动作都提供详细的 payload。这种丰富程度让它成为可观测性工具的理想数据源。
- **结构化日志胜出**：把 CI/CD 事件当成结构化日志而非传统指标来处理，我们获得了以未被预先定义的方式去查询和聚合数据的灵活性。Loki 基于 label 的方式让这一点尤其强大。
- **无服务器完美契合**：像 webhook 处理这样的事件驱动架构，天然适合无服务器计算。webhook 与函数调用之间的自然映射，创造出一个优雅、可扩展的方案。

这个集成代表着走向统一可观测性的一个更大趋势。随着开发团队采用云原生实践，应用监控、基础设施可观测性与 CI/CD 追踪之间的界限持续模糊。

通过把 GitLab 和 Grafana 连接起来，我们不只是解决了一个技术集成难题——我们在为理解开发过程本身开启一种更整体的方式。当 CI/CD 事件成为可观测性栈里的一等公民，我们就能构建更可靠的系统、更快响应故障，并就开发实践做出数据驱动的决策。

## 自己动手试试

无论你是在排查 CI/CD 问题、想更好地洞察开发过程，还是想关联部署与系统行为，这个开源项目都为 CI/CD 可观测性提供了一个扎实的起点。

如果你准备试一试，从小处开始——把基础 webhook 集成搭起来，做一个展示 pipeline 成功率的简单 dashboard。然后在此基础上扩展：加告警、与应用指标关联，构建出你团队真正需要的方案。

lambda-gitlab-loki 项目[已在 GitHub 上](https://github.com/danifitz/gitlab-logs-grafana-loki)提供，包含完整的安装说明、部署指南与示例 dashboard。加入这个不断壮大的社区，和大家一起用 Grafana 与 GitLab 获得更好的 CI/CD 可观测性。

如果你还想了解 Grafana 搭配 GitLab 的更多用法，可以看看我们的[企业版插件](https://grafana.com/docs/plugins/grafana-gitlab-datasource/latest/?pg=blog&plcmt=body-txt)（用于追踪 GitLab 统计），或者我们的[集成](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-gitlab/?pg=blog&plcmt=body-txt)（自带预制告警与 dashboard 用于监控 GitLab）。

---

下图示意这套无服务器链路的数据走向，以及它最终接进可观测性栈的位置：

```
   ┌──────────────┐        webhook (POST JSON)      ┌────────────────┐
   │   GitLab     │────────────────────────────────▶│  API Gateway   │
   │              │                                 │  (接收 endpoint)│
   │ push         │                                 └───────┬────────┘
   │ merge request│                                         │ invoke
   │ pipeline ok  │                                         ▼
   │ deploy       │                                 ┌────────────────┐
   └──────────────┘                                 │  AWS Lambda    │
                                                    │ 69 行 Python   │
                                                    │ · 解析 payload  │
                                                    │ · 补 Grafana 凭证│
                                                    └───────┬────────┘
                                                            │ push
                                                            ▼
                                          ┌─────────────────────────────────┐
                                          │  Grafana Cloud Logs（Loki）      │
                                          │  {job="gitlab-webhook"}         │
                                          │  | json  ← 事件原样保留为结构化  │
                                          │          日志，字段查询时抽取    │
                                          └───────────────┬─────────────────┘
                                                          │
                        ┌─────────────────────────────────┼──────────────────────┐
                        ▼                                 ▼                      ▼
                ┌───────────────┐               ┌──────────────────┐   ┌──────────────────┐
                │ LogQL 查询    │               │ Dashboard        │   │ Grafana Alerting │
                │ count_over_time│              │ 部署标记 + 错误率 │   │ 反复失败/构建过长 │
                │ by project    │               │ 发布速度 + 资源   │   │ 频率跌破阈值      │
                └───────────────┘               └──────────────────┘   └──────────────────┘
```

**关键点**：**整条链路里没有任何常驻服务器**——**GitLab 只在事件发生时才 push，Lambda 只在收到 webhook 时才执行，"空闲"时成本为零**。**这也是为什么这个方案对中小团队特别实用：它的成本和你的发布频率成正比，而不是和"你需要监控多久"成正比**。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

**Tags**：[Loki](https://grafana.com/tags/loki?pg=a-serverless-approach-to-ci-cd-observability-with-gitlab-and-grafana)

> 💡 **译注**：**"为什么用 Lambda 而不是常驻服务"这个问题，作者给的四条理由里其实只有一条是真刚需，值得分辨一下**。**成本（每月 1 美元以下）和无需运维这两条，对**低频事件**确实成立**——**但它们的量级之所有这么小，前提是"低频"**：**GitLab webhook 的总量大致等于"团队人数 × 每天操作次数"**，**一个 20 人团队一天可能就几百条**。**如果换成一个高频场景（比如每条日志都要过一遍），Lambda 的按次计费会迅速变得比常驻服务更贵**——**这也是 serverless 最经典的"看起来很便宜，规模化后突然很贵"的陷阱**。**第三条"内置可靠性（自动重试、扩缩容）"是真正难自己实现的部分**——**webhook 接收端最讨厌的问题不是处理逻辑，而是"GitLab 发了一次你没接住怎么办"**：**API Gateway + Lambda 的重试语义、超时配置、幂等处理，自己搭一套要踩不少坑**。**反而最值得说、作者没展开的是第四条"集成简单"背后的关键设计**：**这个方案把"转换逻辑"放在了一个单独的、无状态、可丢弃的函数里**——**这意味着 GitLab 的 payload 格式变了（GitLab 一年会改好几次）、或者你想加字段，改的只是一个 69 行的文件，重新部署即可，不涉及任何数据迁移**。**对比一下"在 GitLab 侧写脚本直接打 Loki API"的方案**：**那个方案要把 Loki 的认证凭证放在 GitLab CI 的变量里，凭证暴露面更大**；**而且 GitLab runner 本身可能是共享的，网络出口也不可控**。**把桥接点放在云函数上，等于把"凭证"和"转换逻辑"都收到了一个可以独立审计、独立限流的地方**。**一个实践提醒**：**如果要用在真实环境，务必在 Lambda 里做幂等**——**GitLab 在超时或 5xx 时会重发同一事件，不去重的话你会看到同一次部署被记了两次，进而把"部署频率"这个指标算错**。**最省事的做法是用 payload 里的事件 UUID 做去重键**。

> 💡 **译注**：**"当 CI/CD 事件成为可观测性栈里的一等公民"这句总结，说的其实是一种组织层面的变化，而不只是技术**。**传统上"部署"这件事的可观测性归属很混乱**：**CI/CD 的成败由 GitLab（或 Jenkins）自己记录，应用的性能由 Grafana 记录，基础设施的状态由云厂商监控记录**——**这三份记录在三个系统里，各自有不同的保留期、不同的查询语言、不同的访问权限**。**当故障发生时，最需要的恰恰是"把这三份时间线对齐"**——**但没人能在一个地方做到这件事**，**于是只能靠人在三个界面之间手工比对时间戳**（**文章开头列的那四条就是这个痛苦的直白描述**）。**把 CI/CD 事件灌进 Loki 的价值，本质上是**把这些时间线搬到了同一个时间轴上**——**而"同一个时间轴"是可观测性里最被低估的基础设施**：**没有它，你无法回答"这个错误率上升是在部署之后还是之前开始的"这类只有 30 秒之差才能区分的问题**。**顺带说，这也解释了为什么作者强调的是"结构化的原始事件"而不是"预聚合的指标"**（**见上文译注**）：**要对齐时间线，你需要事件的**精确时间戳**和**完整属性**；**如果只存了"每天部署 5 次"这个聚合值，你根本无法把它和"14:32 错误率开始上升"对齐**。**更远一层看**：**这正是 OpenTelemetry 的 CI/CD semantic conventions 想标准化的事情**（**把 pipeline run 建模成 span，把 pipeline 步骤建模成子 span**）——**一旦 CI/CD 也用 OTel 语义描述，它就能和其他 trace 在同一个 trace ID 下串起来，"这次部署引入了哪个变更、影响了哪些请求"就成了一个可以用 trace 直接回答的问题，而不再需要手工对齐**。**这个开源项目是那个终局的一个轻量过渡方案**：**它不要求 GitLab 支持 OTel，只借用 webhook 这个已有接口，把事件先"降级"成日志存起来**。

---

## 总结

**关键结论**

- 你可以在 30 分钟内让 GitLab 事件流入 Grafana Cloud
- 1. 部署 Lambda 函数，带上你的 Grafana Cloud 凭证
- 2. 创建 API Gateway endpoint 用来接收 webhooks

**行文脉络**

- 孤立 CI/CD 可见性的问题
- 统一可观测性如何补上这道缺口
- 改进告警、趋势分析、故障响应与合规
- 如何开始
- 学到的经验，以及 CI/CD 可观测性的未来
- 自己动手试试

*（本段由正文结构与核心要点自动整理。）*

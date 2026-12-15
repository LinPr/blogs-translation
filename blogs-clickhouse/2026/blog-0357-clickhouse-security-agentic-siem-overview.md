# 什么是 ClickHouse Security？运行在 ClickHouse 上的 agentic SIEM 技术概览

> 原文标题：What is ClickHouse Security? A technical overview of the agentic SIEM built on ClickHouse
> 原文链接：https://clickhouse.com/blog/clickhouse-security-agentic-siem-overview
> 发布日期：2026-11-26

---

## 核心要点

- ClickHouse Security 是一个跑在 ClickHouse 上的 agentic SIEM，整合了 120 多个云、身份与 SaaS 数据源的日志接入、检测、调查与 AI agent，最近进入私有预览（Private Preview）。
- 数据源支持 webhook、API 轮询（通常 60 秒一次）与对象存储三种接入方式，日志先经过内置管道做转换、富化、过滤和采样，再落入 ClickHouse；原始日志同时保留。
- 检测分两类：按 cron 调度的 ClickHouse SQL 规则（擅长关联、聚合、历史回溯）与实时流式 Sigma YAML 规则（擅长模式匹配），两者都能以代码形式放进 Git 并通过 CLI 管理。
- 检测结果无通知渠道时进 `signals` 表，有渠道（邮件、Slack、PagerDuty）时进 `alerts` 表；每项检测都带 Low–Critical 严重度、0–100 风险分与 MITRE ATT&CK 映射。
- AI agent 可以做告警定级、检测调优与威胁狩猎，默认定级流程是固定的 11 步，期间调查状态显示为 `agent-triage`；同一个 agent 也通过 MCP server、API、CLI 与 Slack bot 对外开放。
- 平台对外的接口是 SQL、MCP server、API、CLI 和 Slack bot；模型调用在服务端用你自己的 provider key 执行，支持的 provider 包括 Anthropic、OpenAI、Google AI 与 AWS Bedrock。

## 导读

SIEM 本质上是个数据问题：日志持续、海量地涌来，要长期可检索，还要在分析师等待的那几秒里给出答案。ClickHouse Security 是 RunReveal 团队并入 ClickHouse 后推出的产品化答案——把接入、管道、检测、调查、AI agent 全放在一个平台上，底层直接是 ClickHouse 表，所以每一项操作最终都落成 SQL。这篇是它的技术总览：讲清三类接入方式各自的水位线语义、SQL 与 Sigma 两种检测怎么分工、调查（investigation）里 11 种 artifact 如何累积成时间线，以及 agent 到底被允许做什么、护栏在哪。读完你能判断它是否适合你的安全团队，也清楚自己动手接入的路径。

---

## 什么是 ClickHouse Security？ {#what_is_clickhouse_security}

ClickHouse Security 是一个构建在 ClickHouse 上的 agentic SIEM。它从云、身份与 SaaS 数据源接入安全日志，存储在你的 ClickHouse Cloud 服务里，运行托管检测与自定义检测，把告警组织成调查（investigation），并运行 AI agent 来完成告警定级、检测调优与威胁狩猎。

这个平台来自 RunReveal——它在[2026 年 9 月加入 ClickHouse](https://clickhouse.com/blog/clickhouse-welcomes-runreveal) 之前就已经在 ClickHouse 上构建了一个安全数据平台。由于 ClickHouse Security 建立在 RunReveal 的技术之上，[RunReveal 文档](https://docs.runreveal.com/)是一份极好的资料，它对平台的描述比本文更细致。这些文档会持续维护，并随新版本保持更新。

有三个设计选择塑造了这个平台。

* **Agent 是平台的一部分：** 它们操作的数据、检测与调查，跟你的分析师用的是同一份，因此不需要另接一个独立的 AI SOC 工具。
* **管道是内置的：** 日志在存储之前，就在平台内部完成过滤、路由与富化，不需要另外采购和运维一个管道层。
* **数据留在 ClickHouse 里：** 如果你已经在用 ClickHouse 做可观测性或分析，安全数据现在可以直接送到那里，而不是再单独放进一个 SIEM。

在私有预览期间，获批客户选择一个 ClickHouse Cloud 服务，并部署 ClickHouse Security 所使用的 schema 与视图。安全团队在 ClickHouse Security 里工作，而数据留在一个你也可以直接用 SQL 查询的数据库中。

ClickHouse Security 面向那些需要保存并检索大量安全数据的团队：SOC 分析师与管理者、检测工程师、威胁狩猎人员，以及支撑这条管道的安全工程师。

## ClickHouse Security 如何采集与处理日志？ {#how_does_clickhouse_security_collect_and_process_logs}

ClickHouse Security 通过 120 多个一方集成来采集日志。每个[数据源](https://docs.runreveal.com/sources)以 webhook、API 轮询或对象存储的方式接入，内置管道在数据存储进 ClickHouse 之前完成过滤、路由与富化。来自一方源的数据会被归一化成一套标准 schema，类似 OCSF；原始日志同样会持久化，团队需要时可以回查它。

[数据源目录](https://docs.runreveal.com/sources)覆盖云、身份与 SaaS 数据，包括 AWS CloudTrail、Okta、Azure Entra、Cloudflare、CrowdStrike、GitHub、Kubernetes 审计日志、Microsoft 365 与 OpenTelemetry（OTLP JSON）。你可以按接入方式、类别和套餐来筛选。如果某个数据源没有现成集成，Custom Source 向导会带你走一遍：选择接入方式、连接、校验、预览数据，并把 JSON 路径映射到归一化字段。

### 三种接入方式

| 方式 | 工作机制 | 需要注意 |
| ----- | ----- | ----- |
| Webhook | 平台生成一个唯一 URL，你的应用把事件发到这个地址。 | 最易搭建与维护，但客户端若不重试请求，丢的事件可能找不回来。 |
| API 轮询 | 平台调用数据源的 API，通常按 60 秒的定时器执行，并保存一个 token 来记住上次处理到哪里。 | 凭证加密存储。一次轮询失败不会推进水位线，因此下一次轮询会重试同一个时间窗口。 |
| 对象存储 | 日志落到你控制的 bucket，一条事件通知进入队列，平台再去下载被引用的对象。 | 支持 AWS S3、Azure Blob Storage、Google Cloud Storage 与 Cloudflare R2。 |

`reveald` agent 是一个日志转发器，可以跟踪文件、journald 与 Windows 事件数据。你也可以自带支持以 S3 为目标的转发器。健康检查会在数据源停止发送数据时告警，这样一个静默的数据缺口就不会被忽略。

来自一方源的数据进入 ClickHouse Security 时已经归一化、可以直接查询。ClickHouse Security 遵循一套与 OCSF 非常相似的数据 schema，但略有不同、也更「有主见」。原始日志也被保留，因此安全团队在需要时可以同时利用归一化数据和原始数据。

### 用管道做过滤与转换，用 Federated Search 查已有 S3 数据

安全日志在体量和价值上差异极大。[日志处理管道](https://docs.runreveal.com/logs)支持转换、富化、过滤与采样，因此数据落地之前，存什么、以什么形态存都由你决定。转换会把各数据源的字段归一化成公共 schema，这正是同一条检测能跨不同来源的数据运行的原因。因为管道是平台的一部分，你不需要运行为此单独采购的管道层。

你也可以查询尚未接入的数据。[Federated search](https://docs.runreveal.com/logs) 会直接从外部 S3 兼容的 bucket 读取，不需要先把数据加载进来。

{{< figure src="/images/posts/clickhouse/blog-0357-clickhouse-security-agentic-siem-overview/01-flow.svg" caption="一条日志的完整路径：三种接入方式进同一个内置管道，归一化数据与原始日志一起落入 ClickHouse，检测命中后写成 signals 或 alerts，再由调查把它们收进时间线。" >}}

## ClickHouse Security 里的检测如何工作？ {#how_do_detections_work_in_clickhouse_security}

ClickHouse Security 运行两类[检测](https://docs.runreveal.com/detections)：用于 join、聚合与历史分析的定时 SQL 规则，以及用于实时模式匹配的流式 Sigma 规则。你可以从托管检测库起步，也可以自己写，并且可以把它们全部当作代码放在 Git 里管理。

| 类型 | 语言 | 何时运行 | 适合场景 |
| ----- | ----- | ----- | ----- |
| 定时（批处理） | ClickHouse SQL | 按 cron 调度 | 关联、聚合、历史分析 |
| 流式 | Sigma YAML | 事件到达时实时运行 | 简单的模式匹配与可共享的规则 |

### 托管检测

Detection Query Library 存放精选的 SQL 规则，Sigma Detection Library 存放流式 Sigma 规则。订阅一项托管检测即启用它，订阅时你可以设置它的通知、参数以及可选的 AI 定级。标了 `tier-one` 标签的一级检测，是针对你已接入的那些数据源所推荐的检测。你也可以从 [public-detection-packs GitHub 仓库](https://github.com/runreveal/public-detection-packs)同步检测包。

### 自己写检测

下面这条 SQL 检测改编自 [RunReveal 快速入门](https://docs.runreveal.com/how-to-guides/detections-signals-alerts-quick-start)，它会把来自 webhook 数据源的可疑登录事件标出来。它从 `logs` 表读取，从 `rawLog` 中提取字段，并用 `{from:DateTime}` 和 `{to:DateTime}` 两个参数把每次运行限制在各自的时间窗口内。按 `*/5 * * * *` 这样的调度运行，它每五分钟检查一次。

```sql
SELECT
    eventName,
    actor,
    srcIP
FROM logs
WHERE sourceType = 'structured-webhook'
  AND receivedAt BETWEEN {from:DateTime} AND {to:DateTime}
  AND eventName = 'suspicious_login'
  AND srcIP = '192.168.1.100';
```

同样的逻辑写成流式 Sigma 规则，则是在管道已经提取好的字段上做匹配。

```yaml
title: Suspicious login
logsource:
  service: structured-webhook
detection:
  selection:
    eventName: suspicious_login
    rawLog.srcIP: 192.168.1.100
  condition: selection
level: medium
riskscore: 50
```

> 💡 **译注**：两种检测的分工不在语法偏好，而在**数据形状**。SQL 规则看到的是已落库的整表，所以能做跨表 join、窗口聚合、回溯几个月的历史——这是 Sigma 做不到的；Sigma 规则跑在管道里、事件还在路上，只能看到单条事件的字段，因此只能做「这一条像不像攻击」。代价是 SQL 规则有调度间隔（5 分钟一次意味着最坏 5 分钟才被发现），Sigma 规则虽实时但表达力有限。注意 SQL 里用 `{from:DateTime}`/`{to:DateTime}` 是硬性要求，否则每次运行都要扫全表。

### 信号、告警与严重度

一条检测结果如果没有配置通知渠道，就会落到 `signals` 表，供你做分析与调优。如果配置了渠道，例如邮件、Slack 或 PagerDuty，结果就落到 `alerts` 表。两者都是普通的 ClickHouse 表，因此你可以像查其它数据一样用 SQL 查它们。

每项检测都带一个严重度（Low、Medium、High 或 Critical）、一个 0 到 100 的风险分，以及一份 MITRE ATT&CK 映射。一条 finding 会保存命中的日志、MITRE ATT&CK 映射、风险分以及触发它的规则，因此分析师不必重建查询就能看出它为什么触发。

### 检测即代码

检测就是代码，你可以按代码的方式来管理它们。这让安全团队可以用 AI 辅助来写 SQL 检测、放进 Git 走同行评审，并通过 CLI 与 GitHub Action 部署。CLI 包含导出、测试、同步和 dry-run 检测的命令。在检测上线之前，你可以[用样本事件或历史事件对「检测即代码」做 CI/CD 测试](https://blog.runreveal.com/runreveal-detection-cicd-guide/)。

## 调查如何工作？ {#how_do_investigations_work}

一次[调查](https://docs.runreveal.com/investigations)是跟踪一桩安全事件的工作区。它把相关告警、查询、查询结果、对话、图表和笔记汇总到一条按时间排序的时间线上，并带有状态、严重度、分类、标签和指派人。

告警有两条途径加入一次调查。分析师可以在告警详情视图里手动挂载它；或者，一项启用了 auto-create 的检测在触发时直接开一次调查，并把该告警作为第一个 artifact 挂上。默认情况下，每条告警各自开一次调查。一个 beta 的分组设置则改为「每次检测运行开一次调查」，每批最多 200 条告警。

### 一次调查里有什么

一共 11 种 artifact 类型，包括查询、查询结果、告警、对话、对话消息、图表、链接和指标（indicator）。安全工程师可以在工作过程中随时添加：

* **查询与结果：** 对日志执行 SQL，然后用「Add to Investigation」把这条查询及其结果留在时间线上。
* **笔记：** 在证据旁边写 Markdown 笔记。
* **指标：** 按类型和值跟踪结构化的失陷指标（IoC），并能跨多次调查查找它们。
* **星标：** 标记重要的 artifact，然后按 artifact 类型或星标项过滤时间线，或搜索 artifact 内容。

状态变更与 artifact 的添加都会带时间戳和操作者记录，从而形成审计轨迹。Resolution 与 update 这两类 artifact 不能被删除。

### 从开启到关闭

1. 开启一次调查，或者让某项检测替你开启。
2. 从查询、告警、对话和图表中添加 artifact，并在工作过程中写笔记。
3. 一旦开始动手，就把状态设置为 `investigating`。
4. 以 true positive、false positive 或 inconclusive 作为分类关闭它，并可选附带处置细节。

### 查询、图表与仪表盘

因为日志就在 ClickHouse 里，每一次下钻都是一条 SQL 查询。[仪表盘](https://docs.runreveal.com/dashboards)的构建方式也是一样：一个图表就是一条 SQL 查询加上一个图表类型（折线、柱状、面积、条形、饼图或 KPI），panel 承载图表，layout 排列 panel。AI 对话可以根据一段自然语言描述生成图表。如果你已经在用 Grafana 或 Jupyter，[集成](https://docs.runreveal.com/integrations)可以把两者连到你的安全数据上。

## AI agent 都做什么？ {#what_do_the_ai_agents_do}

ClickHouse Security 里的 agent 与你的分析师操作同一批日志、检测与调查。它们为告警定级，支持检测调优与生成，并协助威胁狩猎。你可以通过控制台里的 [AI chat](https://docs.runreveal.com/ai-chat) 或从 Slack 访问同一份数据。

### 告警定级

定级（triage）是[文档里描述得最详细](https://docs.runreveal.com/ai-chat)的 agent 工作流。当一项检测启用了 AI 定级并触发时，默认的定级 agent 会处理随之开启的那次调查，聚焦于开启它的那条告警。[AI SOC 指南](https://docs.runreveal.com/how-to-guides/ai-soc-guide)描述了一套固定的 11 步运行流程。它工作期间，调查会显示 `agent-triage` 状态。agent 会：

* 把案件分类为 true positive、false positive 或 inconclusive，并给出不超过 150 字符的一句话摘要
* 当日志与检测的默认值不符时调整严重度
* 在写结论之前，先核对早前调查中出现过的指标
* 把真正值得关注的升级为 `investigating`，并关闭明确的误报

作为定级流程的一部分，你的 agent 会给出调优嘈杂检测的选项建议，以让你的告警保持高保真度与正确的关键级别。

### 安全团队保持掌控

分析师与安全工程师会审阅进入 `investigating` 的案件、执行响应动作、调优检测并记录处置结果。文档里也设了护栏：只对已经过审阅、稳定的检测开启 AI 定级，因为一项新的或嘈杂的检测可能一次开出数百次调查。agent 只在 true positive 上添加指标，而案件关闭之后追加的笔记不会改变它的分类。你可以从 agent 队列里取消待执行的任务。在 Slack 里，会修改数据的 agent 动作需要你确认。

### AI chat

[AI chat](https://docs.runreveal.com/ai-chat/native-ai-chat) 是控制台里一个专门为调查构建的 agent。分析师用自然语言提问，agent 负责编写并执行 ClickHouse SQL，因此你不必先了解 schema 或查询语法就能探索数据。它会列出表、读取 schema、查看查询历史、查询你的日志，并解释它做了什么、发现了什么。

下面这些提示词取自文档，展示了它能处理的工作范围：

| 任务 | 示例提问 | agent 会做什么 |
| ----- | ----- | ----- |
| 临时查询 | “Show me all failed login attempts from the last 24 hours” | 对你的日志执行 SQL 并返回结果。 |
| 找规律 | “What IP addresses had the most failed authentication attempts?” | 聚合事件并对结果排序。 |
| 探索数据 | “What tables contain network traffic data?” | 列出表并读取它们的 schema。 |
| 调查事件 | “I need to investigate a suspicious login from IP 192.168.1.100” | 分析登录模式，在已配置的情况下交叉比对威胁情报，并给出下一步建议。 |
| 解释发生了什么 | “Why did this detection fire?” 或 “What caused this spike in DNS queries?” | 追出匹配的事件并解释成因。 |
| 审查覆盖度 | “What detection rules do we have for privilege escalation?” | 查出针对该行为已有的检测。 |
| 创建检测 | “Create a new detection for suspicious file downloads from Slack” | 根据你的描述起草一条规则，交给你审阅。 |
| 决定下一步 | “What should I investigate next?” | 基于它目前发现的内容建议后续动作。 |

在这套交互之下，chat 跑的是一个循环：收集上下文、形成假设、选择下一个动作、执行一条查询或调用一个工具。当查询返回语法错误时，它会从错误中学习并重试。每一个动作都会被解释并记录，权限遵循与工作区其余部分相同的基于角色的模型。

Chat 会跨会话保留你的调查历史，因此一次持续多日的调查能从上次停下的地方继续。在交互式对话中，它还能回想被截断的查询结果，并在一个暂存区（scratchpad）里记笔记。有几个习惯能改善回答质量：给出时间范围（「最近 24 小时」比「最近」好）、补充上下文（「高优先级告警」比「所有告警」好）、从宽泛处开始，并主动索取解释与建议。你也可以在终端里用 `runreveal agent` 对话，它用的是同一批 chat 会话。

模型调用在服务端执行，用的是你自己的 provider key 与推理 provider，对话历史留在平台上。AI chat 支持 Anthropic（Claude）、OpenAI、Google AI，以及通过 IAM 角色接入的 AWS Bedrock。Google Vertex AI 可按需提供。管理员在 AI settings 里添加 provider key 并设置默认模型，每个用户在开始一段对话时选择 provider 与模型。

![](https://clickhouse.com/uploads/image3_2c87e7abbe.png)

### MCP server

[MCP server](https://docs.runreveal.com/ai-chat/model-context-protocol) 让你把 Claude、Cursor 这类 AI 助手连接到外部数据源与工具。有两种运行方式：

* **远程：** 一个通过 HTTP/HTTPS 托管的服务端，用 OAuth 认证。OAuth token 绑定到具体工作区，并携带 scope。
* **本地：** 用 `runreveal mcp` 命令自己运行的服务端，用 API token 认证。它适合本地部署与气隙（air-gapped）环境。

在 Claude Desktop 或 Claude.ai 里，你把它作为一项集成添加。在 Claude Code 里，一条命令就能注册，其中 `<server-url>` 是你的工作区给出的服务端 URL：

```bash
claude mcp add -t http runreveal '<server-url>'
```

四个只读工具覆盖探索：`source_list`、`list_tables`、`get_table_schema`，以及执行 ClickHouse SQL 的 `run_query`。可写的工具覆盖创建与更新检测、托管检测订阅、agent、调查、仪表盘与图表、agent skill 以及通知。每个工具都需要匹配的 OAuth scope 或 API token 权限，因此一个只需要读取的助手可以被限制为只读访问。

文档建议：任何生成的检测在启用之前都要在 UI 里审阅一遍，并先用真实日志数据验证它。文档还建议用 `{from:DateTime}` 与 `{to:DateTime}` 给 SQL 检测加上时间边界。

### Slack bot

[Slack bot](https://docs.runreveal.com/integrations/slack-bot) 让你直接在 Slack 里运行 AI agent。由操作员或管理员在 AI settings 里安装，选择一个 bot 角色，并批准 Slack OAuth 授权页。前提是必须先配置好模型 provider。

每个用户把自己的 Slack 身份关联到自己的账号上。在私聊（DM）里，agent 以该用户自己的角色运行。在频道里被 @ 或在群组 DM 中，它则以安装时选定的 bot 角色运行，因此共享频道里的动作不会越出该角色的权限。在频道里被 @ 时它会作答，而在 DM 里无需被 @ 就会直接回应。每个 Slack thread 映射到一段对话，因此追问能保留上下文，Slack 与控制台也共享同一份对话历史。

![](https://clickhouse.com/uploads/image1_f88721b1f5.png)

## 能用 ClickHouse Security 自己构建 agent 和工作流吗？ {#can_you_build_your_own_agents_and_workflows_with_clickhouse_security}

可以。ClickHouse Security 通过 MCP server、API、CLI 和 Slack bot 把平台开放出来，因此你可以在自己的安全数据之上，用你选择的 LLM 构建 agent 与工作流。

| 接口 | 你能用它做什么 |
| ----- | ----- |
| [MCP server](https://docs.runreveal.com/ai-chat) | 通过一个用 OAuth 认证的远程 HTTP/HTTPS 服务端，连接 Claude、Cursor 这类助手。工具覆盖数据查询、检测管理与 schema 探索。 |
| [API](https://docs.runreveal.com/api-reference) | 以编程方式调用平台。API reference 说明了如何用 CLI 生成 OpenAPI 3.0 规格文件。 |
| CLI | 导出、测试、同步与 dry-run 检测，以及订阅托管检测。 |
| [Slack bot](https://docs.runreveal.com/integrations) | 从 Slack DM 与频道 @ 中用 AI chat 做调查。每个 Slack 用户关联到自己的账号。 |

可复用的 prompt 与 agent skill 让这些工作流变得可重复。prompt 是一个接受动态参数的模板，可与兼容 MCP 的助手配合使用。skill 是一份 Markdown 剧本，可以把保存好的查询与通知渠道内联进去，于是一份事件响应检查表每次都能以同样的方式执行。

## 为什么要在 ClickHouse 上跑 SIEM？ {#why_run_a_siem_on_clickhouse}

SIEM 首先是一个数据问题。安全数据持续、海量地到达，必须长期保持可检索，还必须在分析师等待的时间里快速回答查询。ClickHouse 的列式存储与压缩让长期留存变得可负担，其并行查询执行让搜索在数据增长时仍然快。

在 [RunReveal 加入团队](https://clickhouse.com/blog/clickhouse-welcomes-runreveal)时，我们把安全描述为企业中体量最大、增长最快的数据负载。云审计日志、身份事件、终端遥测与网络流都需要持续的高吞吐写入、跨多年的留存，以及在实时分析期间的快速查询。这些正是 ClickHouse 为之而生的负载。

这对安全团队有实际影响。

* **你留得住更多数据：** 更便宜的留存意味着你可以把原本为控成本而过滤掉的日志也存下来，等某次调查需要它们时再搜。
* **一切都是 SQL：** 检测、信号、告警、仪表盘与临时狩猎都是对 ClickHouse 表的查询，因此一种查询语言就覆盖了检测、调查与报表。
* **Agent 能拿到快速答案：** agent 查询的正是你团队查询的那批表，因此数据库的速度决定了调查的速度。
* **安全数据与你的其它数据放在一起：** 如果你已经在用 ClickHouse，安全数据现在可以成为 ClickHouse 生态的一部分，而不是被送进一个单独的 SIEM。

## 如何开始使用 ClickHouse Security？ {#how_do_you_get_started_with_clickhouse_security}

ClickHouse Security 处于私有预览阶段，你可以在产品页上[申请访问](https://clickhouse.com/security#request-access)。获批之后，一条典型的路径是这样：

1. 选择要使用的 [ClickHouse Cloud 服务](https://docs.runreveal.com/how-to-guides/connect-clickhouse-cloud)，并部署 schema 与视图。
2. 接入你的第一批数据源，从你已经在采集的云与身份日志开始。
3. 为这些数据源订阅托管检测，并把你自己写的以 SQL 或 Sigma 规则的形式加上。
4. 对你已经审阅过、信任的检测开启 AI 定级。
5. 通过 MCP server、API、CLI 或 Slack bot 接入你自己的工具。

想看一个安全团队如何日复一日地运行这套东西，可以参加我们的[12 月 3 日网络研讨会](https://clickhouse.com/company/events/202612-AMER-Webinar-ClickHouse-Security)：ClickHouse 高级事件响应安全工程师 Morgan Fenton 会带大家走一遍我们自己的部署，RunReveal 的 CEO 兼联合创始人 Evan Johnson 会参与现场问答。

## FAQ {#faq}

### 什么是 agentic SIEM？

agentic SIEM 是一种安全信息与事件管理平台，它被设计成既给人用、也给 agent 用。在 ClickHouse Security 里，agent 直接操作已存储的日志、检测与调查，因此定级、检测调优与威胁狩猎用的都是和你团队同一份数据。

### ClickHouse Security 与 RunReveal 是什么关系？

ClickHouse Security 是 RunReveal 与 ClickHouse Cloud 之间的一体化产品，构建在 RunReveal 的技术之上。RunReveal 从一开始就建在 ClickHouse 上。现有 RunReveal 客户会继续获得支持，[发布公告](https://clickhouse.com/blog/introducing-clickhouse-security-agentic-siem)里说明了他们会有什么变化。

### 在哪里可以读到产品文档？

[RunReveal 文档](https://docs.runreveal.com/)详细覆盖了数据源、检测、调查、AI chat、仪表盘与 API。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能开始用 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-3190-get-started-today-sign-up&utm_blogctaid=3190)

## 总结

- **它的定位是「数据平台优先的 SIEM」，不是又一个告警控制台。** 接入、归一化、存储、检测、调查、agent 全部落在同一批 ClickHouse 表上，所以 `signals`、`alerts`、仪表盘和临时狩猎都能用同一种语言（SQL）查询，这是它跟传统 SIEM 最本质的区别。
- **接入方式的选择决定了可靠性语义。** webhook 最省事但不可重放；API 轮询用 token 水位线，失败不推进水位、下次重试同一窗口；对象存储把可靠性交给 bucket 与队列。丢事件的代价在这三者之间差别很大，选型时先想清楚哪一端可能丢。
- **SQL 与 Sigma 是互补而非替代。** SQL 规则能 join、能聚合、能回溯历史，但受 cron 间隔约束；Sigma 规则实时，但只能看单条事件。原文明确要求 SQL 检测用 `{from:DateTime}`/`{to:DateTime}` 限定窗口，否则每次运行就是全表扫描。
- **AI 定级是「可开关的一步」而不是黑箱。** 默认流程是固定的 11 步，期间状态显示 `agent-triage`，输出是分类 + 不超过 150 字符的摘要 + 严重度调整。护栏也很具体：只对稳定检测开启（否则一次能开出几百个调查）、指标只加在 true positive 上、关闭后的笔记不改变分类、Slack 里改数据的动作需要人工确认。
- **模型与数据的所有权边界清楚。** 推理在服务端用客户自己的 provider key 跑，对话历史留在平台；支持的 provider 是 Anthropic、OpenAI、Google AI、AWS Bedrock，Vertex AI 按需提供。MCP 的只读/可写工具各有独立 scope，因此「只给读权限的助手」是真的只能读。
- **它目前是私有预览。** 需要申请访问，获批后自选 ClickHouse Cloud 服务并部署 schema 与视图；数据留在你自己的库里，所以你随时可以绕过平台直接查 SQL。

# VictoriaMetrics 异常检测有什么新东西（2026 Q3）

> 原文标题：What's new in VictoriaMetrics Anomaly Detection (Q3 2026)
> 原文链接：https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2026-q3/
> 发布日期：2026-11-17

---


## 核心要点

- Q2 更新引入了 Temporal Envelope，并把实验、Copilot 和 agent 工具拉得更近
- 录像覆盖 10 月 29 日的演讲；本文还包含之后发布的 v1.32.0
- Q2 meetup 片段提供了关于 Temporal Envelope 和更早的 AI 辅助工作流的背景
- 上一篇：Q2'26 更新
- Q3'26 更新——你正在读这篇

## 导读

**摘要：** 这个开发周期让「选什么来监控、如何调查一条 firing 的告警、如何把一个测过的检测器变成一次部署」都更容易了。VictoriaMetrics Anomaly Detection 新增了 peer-group 离群检测、一个用于相关信号的工作区、用标注异常来做调优，以及从告警到持久化结果的链接。动态预设和部署容量测算扩展了 AI 辅助工作流，而 TLS、健康检查和运行时改进则帮助运维它。我们从[Q2 更新](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2026-q2/)结束的地方继续：**九个服务版本，从 [v1.30.2](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1302) 到 [v1.32.0](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1320)**。这包含了 Q3 工作对应的十月和十一月后续发布，而不只是日历季度内的版本。（全文分 10 个小节展开。）

---

**系列文章：**

- 上一篇：[Q2'26 更新](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2026-q2/)
- **Q3'26 更新——你正在读这篇**

## 引言

[VictoriaMetrics Anomaly Detection](https://victoriametrics.com/products/enterprise/anomaly-detection/)（`vmanomaly`）是我们 Enterprise 产品的一部分。它从 time series 中学习预期行为，把 anomaly score 写回 VictoriaMetrics，在那里 `vmalert` 之类的工具可以把它们变成告警。输入可以来自 metrics，也可以来自由 logs 和 traces 派生出的 metrics。[文档](https://docs.victoriametrics.com/anomaly-detection/)解释了各个组件和部署选项。

Q2 更新引入了 [Temporal Envelope](https://docs.victoriametrics.com/anomaly-detection/components/models/#temporal-envelope)，并把实验、Copilot 和 agent 工具拉得更近。这个周期接着回答下一批实际问题：哪些信号应该被比较？告警触发时检测器看到了什么？我能把它关心的事故指给它看吗？最终这份配置需要多少基础设施？

目标是让这些决定更容易测试、更容易解释，并把查询、模型、证据和部署文件都留出来供审阅。

## Q3 亮点

在整个版本区间里，主要的增量是：

- 一份围绕运维问题和实用配方组织的[模型选择指南](https://docs.victoriametrics.com/anomaly-detection/guides/model-selection/)。
- 从 `vmalert` 出发的调查链接、支持多个具名查询的 [UI](https://docs.victoriametrics.com/anomaly-detection/ui/)，以及专门的多变量视图和 peer-group 视图。
- 共享调优，可用标注异常或一个期望异常率，外加[引导式 UI 导览](#show-the-detector-which-anomalies-matter)，帮助上手以及用标注调优模型。
- 实验性的[资源与推理容量估算](https://docs.victoriametrics.com/anomaly-detection/components/server/#deployment-sizing)，包括通过 MCP 和 skills 访问。
- 动态预设：自动发现可用信号，并产出匹配的配置、告警和部署文件。
- [UI v1.8.2 到 v1.11.0](https://docs.victoriametrics.com/anomaly-detection/ui/#changelog)、[MCP v0.6.0](https://github.com/VictoriaMetrics/mcp-vmanomaly/releases/tag/v0.6.0)，以及 [vmanomaly skills 插件](https://github.com/VictoriaMetrics/skills/tree/main/plugins/vmanomaly)（当前版本 1.3.0）。
- UI 和 API 直接支持 HTTPS/mTLS、容器健康检查，以及在大规模下更可预测的执行。

观看[我们 Q3 社区 meetup 的异常检测部分](https://youtu.be/6mn3LdddObw?t=4533)，从 **1:15:33** 开始。录像覆盖 10 月 29 日的演讲；本文还包含之后发布的 `v1.32.0`。

[Q2 meetup 片段](https://youtu.be/E9DauzMUSO8?t=4448)提供了关于 Temporal Envelope 和更早的 AI 辅助工作流的背景。链接的系列文章汇总了此前的更新和录像。

## 从问题开始：应该比较什么？

一旦比较关系清楚了，选算法就容易了。新的[模型选择指南](https://docs.victoriametrics.com/anomaly-detection/guides/model-selection/)把常见监控问题对应到起始配置、预期行为和示例。

**单条 metric 随时间的变化：** 这个 series 相对它自己的历史有变化吗？轻量的在线 MAD 或 Z-score 模型适合更简单的信号；季节性模型和 Temporal Envelope 覆盖更丰富的周期性行为。在可预测的每日高峰期间出现请求速率尖峰，应当放到那个模式里去评估。

**相关信号放在一起：** 关系变了吗？例如 CPU 和请求量各自都在惯常范围内，但它们的组合不寻常。多变量模型评估对齐的通道，并为这一组产出一个联合分数。

**可比的同伴：** 现在哪个成员最突出？做类似工作的副本可以相互比较。一台主机偏离同伴可能是值得关注的，即使它自己的历史无法提供有用的基线。

单条 metric 随时间：每条 series 与自己的历史比较。

相关信号放在一起：寻找不寻常的关系。

可比的同伴：找出那个突出的成员。

选择成员之间的比较有意义的组：某个实体的相关信号，或者在兼容单位下做类似工作的同伴。指南帮助你在调优之前先确立这个起点。

下图示意三种检测思路分别「跟谁比」，这是选择模型时的第一性问题：

```
  ① 单变量 (Univariate)         ② 多变量 (Multivariate)
     自己的过去                      同伴通道之间的关系
        │                              CPU ▁▁▁▁ + RAM ████████
        ▼                                   └── 各自正常，组合异常
   ┌──────────┐                     ┌──────────────────────┐
   │ 历史学到的 │  ← 当前值越界 →     │ 通道 A  ──┐          │
   │ 正常区间   │     触发异常        │ 通道 B  ──┼─▶ 联合分数 │
   └──────────┘                     │ 通道 C  ──┘          │
                                    └──────────────────────┘

  ③ Peer-group
     同一角色的一组实体横向比较
        ┌───┐┌───┐┌───┐┌───┐┌───┐
        │ 52││ 49││ 51││ 84││ 50│  ← 单位: %CPU
        └───┘└───┘└───┘└─▲─┘└───┘
                          └── 横向离群（自身历史可能毫无异常）
```

### 找出那个突出的同伴

新的 [peer-group 离群模型](https://docs.victoriametrics.com/anomaly-detection/components/models/#peer-group-models)从 `v1.31.0` 起可用，它在一组可比实体之间学习一个可接受范围，并对每个同伴分别打分。范围可以是不对称的，模型还能处理成员加入、离开或临时消失。

这在一池副本里很有用，因为健康的多数派提供了参照。它是对历史检测的补充：如果一次变化同时影响所有副本，那可能需要时序检测器；而一个副本行为不同，本身就是天然的同伴比较问题。

[peer 调查视图](https://docs.victoriametrics.com/anomaly-detection/ui/#peer-group-investigation)让你搜索组、比较可接受范围并查看单个 score 历史。它的受影响同伴视图会显示每个时间戳上有多少比例的群体处于异常，这个百分比能帮你区分「单个离群点」和「影响大部分群体的事件」。

对周期性 peer 部署，请使用 `v1.31.1` 或更新版本；那个后续版本修复了 peer 模型首次取数的调度问题。

### 在一个工作区里检视相关信号

随 `v1.30.5` / UI `v1.9.0` 引入的[多变量调查工作区](https://docs.victoriametrics.com/anomaly-detection/ui/#multivariate-investigation)，把对齐的输入、逐通道细节和联合分数放进同一个视图。具名查询和分组 label 把彼此独立的实体区分开，同时允许若干信号共同描述每个实体。

归一化叠加图帮助比较不同量级通道的走势；通道细节则保留原始值。用联合 anomaly score 识别组级异常，然后检视各个通道及其范围来理解结果。我们正在根据用户反馈积极打磨这些实验性的 UI 工作区，尤其是导航和结果呈现方式。这里的实验性标签适用于调查 UI。

## 从告警走到证据

一次告警在能直接打开调查所需上下文时更有用。自 `v1.30.7` 起，[`vmalert` 调查链接](https://docs.victoriametrics.com/anomaly-detection/ui/#investigate-a-firing-alert)可以带着配置好的模型、查询和绝对事故时间窗打开 VMUI。

第一个视图读取的是**持久化的异常输出**，所以打开事故不会重新跑检测。这对在线模型很重要：稍后用不同的历史或设置重跑，回答的可能已经是另一个问题，而不是「当时运行中的检测器报告了什么？」需要时你仍然可以打开原始输入。

用文档里的模板添加 `investigation_url` annotation。使用外部可达的 `vmanomaly` 地址，通过代理访问时包含它的路径前缀，并保留用于解析该事故的 model、scheduler、preset 和 query 等 label。这个 annotation 可以和常规的 `vmalert` Source 链接共存。

```
annotations:
  investigation_url: 'https://vmanomaly.example.com/api/v1/incident/open?model={{ $labels.model_alias | queryEscape }}&scheduler={{ $labels.scheduler_alias | queryEscape }}&preset={{ $labels.preset | queryEscape }}&query_key={{ index $labels "for" | queryEscape }}&at={{ $activeAt.Unix }}&before=1d&after=10m&step=1m'
```

下面的例子跟随一次合成流量下跌，从一条 firing 的告警走到它已存储的输出，然后放大到那次事故。五条 series 都是对齐的：观测到的流量（`y`）、预测值（`yhat`）、上下界，以及 `anomaly_score`。

1. 一条 firing 的告警带有调查 URL；这个专用 demo 通过可点击的 Source 链接镜像它。

2. 跟随链接加载已存储的输出和绝对事故时间窗，并带上之前一天的历史。

3. 放大后可以看到流量跌破了下界。红色虚线标出这次合成下跌的起点。

*流量、预测和分数是合成的；告警评估和 UI 查询是真实的。彩色高亮和事故起点线是编辑性标注。*

这个专用 demo 把 Source 链接配置成与调查 annotation 一致。那个覆盖对整个 `vmalert` 实例生效。请保留独立的 annotation，并保留生产环境已有的 Grafana 或 VMUI Source 目标，除非你有意重新配置它们。

当前的集成在选定的 shard 上解析配置，并且最初只支持共享的 VictoriaMetrics reader/writer URL 与 tenant，使用默认的 metric 命名。请把事故端点和 VMUI 放在同一个需要认证的网关后面。在需要 reader 凭据的地方，文档里的 connection-settings 代理可以让经过授权的 UI 请求使用它们。

下图示意这条「告警 → 证据」链路——关键点是链接打开的是**已落盘的检测结果**，而不是重跑一次检测：

```
  vmalert                       vmanomaly                     存储
  ┌──────────────┐            ┌──────────────┐            ┌──────────────┐
  │ alert 规则命中│            │ 在线检测       │──write───▶│ anomaly_score │
  │ annotations: │            │ (持续推理)     │            │ y / yhat /     │
  │ investigation│            └──────┬───────┘            │ lower / upper  │
  │ _url         │                   │                     └───────┬──────┘
  └──────┬───────┘                   │ 事故窗口元数据                 │
         │ 点击                        ▼                             │
         └──────────────▶ ┌────────────────────────┐                │
                          │ /api/v1/incident/open   │                │
                          │ model + scheduler +     │                │
                          │ preset + query_key + at │                │
                          └───────────┬────────────┘                │
                                      │ 只读读取已存结果              │
                                      └─────────────────────────────┐│
                                                                    ▼▼
                                                          ┌──────────────────┐
                                                          │ VMUI 事故视图      │
                                                          │ (不重跑检测)       │
                                                          └──────────────────┘
```

> 💡 **译注**：为什么强调「不重跑检测」？因为在线模型（比如基于滑动窗口或流式更新的模型）的推理结果依赖它当时看到的历史。用今天的 `before=1d` 重跑上周的事故，喂进去的是另一段数据，输出的分数自然不同——那就变成了「如果当时用今天的数据会怎样」，而不是「当时到底报了什么」。做事故复盘时，后者才是证据。

这弥合了通知和图表之间的一个实际缺口：更少手工重建查询和时间范围，并且优先拿到检测器当时的原始输出。

## 告诉检测器哪些异常才算异常

共享自动调优在上次更新里已经存在。这个周期让它在多个具名查询之间更好用，并在 UI 里暴露了直接的 [Tune 工作流](https://docs.victoriametrics.com/anomaly-detection/ui/#tune-a-model)。

在 [metrics playground](https://play-vmanomaly.victoriametrics.com/metrics/) 里一步步试试：打开 **Take a tour → Tune a model with marks**。这个导览用 demo 数据演示如何标注异常并调优一个候选，然后恢复你之前的工作区。想看查询、选模型和检测异常的入门，选 **Get started**。更多细节见[调优指南](https://docs.victoriametrics.com/anomaly-detection/ui/#tune-a-model)。

有两个起点。如果你知道哪些历史事件是重要的，选 **Marked anomalies**，在图上标注区域并选择它们的范围。如果拿不到 label，就选一个**期望异常率**，包括为你认为正常的一段时间选「No anomalies」。设定试验次数和时间预算，运行调优，然后在应用并重新检测之前检视建议的参数。

标注检测器应该识别出的历史区域。

在应用候选之前，审阅候选及其逐点质量报告。

用质量报告比较候选，然后在你选定的另一个代表性时间段上试试你的选择。报告衡量检测器与你标注的点的吻合程度，所以那些标注会影响结果。多变量结果按组的每个时间戳计数；peer 结果按每个时间戳上的每个 peer 计数。[调优指南](https://docs.victoriametrics.com/anomaly-detection/ui/#tune-a-model)解释了覆盖率和打分方式。

具名查询调优可以在对齐的组之间寻找一套共享配置。按查询的策略保留意图：一条只在上升时报警的 CPU 规则、一个最小有意义偏差，应当能在搜索中保留下来。到 `v1.32.0` 的后续修复改进了训练/验证数据分离、replay 行为、固定设置的保留，以及历史不足时的错误。

当你想要一份具体的、可检视可部署的配置时，用 Tune。后端 `auto` wrapper 对需要在 fit 时重新调优的部署仍然受支持；把它从 UI 选择器中移除是一个独立的 UI 决定。

## 从可用 metrics 到部署草稿

之前 Copilot 工作流从一条查询或一个待改进的模型开始。[动态预设](https://docs.victoriametrics.com/anomaly-detection/presets/#dynamic-presets)在 `v1.32.0` 交付，让你在还不知道查询时就开工：

Help me monitor the important node-exporter signals in this datasource. Keep the detector lightweight, deploy it with Helm, and retain model state across restarts.

配合一个兼容的 MCP server，Copilot 可以在所选 datasource 和 tenant 内发现 metrics 和 label、检视有界的样本、选择查询和模型，并在适当的时候使用调优和容量测算。输出包括 `vmanomaly.yaml` 和匹配的 `alerts.yaml`，以及可选的 Compose、Helm 或 VM Operator 部署文件。

文件卡片支持预览、复制和下载。

从同一次生成里下载配置、告警和部署文件。改变一个部署选项会重新生成匹配的包，让文件保持一致。

Helm 输出面向指定的 chart 版本。Compose 和 Helm 可以使用持久化状态或临时内存；生成的 Operator 资源目前只支持持久化存储。

草稿会列出你还需要提供的设置，比如 score-writer URL 和 tenant。配置 `vmalert` 去读那个分数目标，并为调查链接提供公开的 `vmanomaly` URL。部署之前，检查凭据、存储、连通性和告警投递，然后在有代表性的历史上审阅检测行为。

### MCP 和 skills 扩展同一套工作流

[MCP v0.6.0](https://github.com/VictoriaMetrics/mcp-vmanomaly/releases/tag/v0.6.0) 为 `vmanomaly v1.32.0+` 增加了有界发现、预设产物和部署选项，以及一份带版本号的预设指南。它还支持共享调优的部署调度回放，以及对任务状态的有界等待，帮助助手跟随长时间运行的工作而不反复重启它。

[公开的 vmanomaly 插件](https://github.com/VictoriaMetrics/skills/tree/main/plugins/vmanomaly)现在把五个可复用 skill 组织在一起：

- `vmanomaly-query`：检视并操作服务 API。
- `vmanomaly-config`：用真实数据选择和调优配置。
- `vmanomaly-review`：调查检测行为并审阅提议的修复。
- `vmanomaly-preset`：发现信号并组装监控包。
- `vmanomaly-sizing`：估算资源或推理容量。

无论你在 [Copilot](https://docs.victoriametrics.com/anomaly-detection/ui/#ai-assistance) 里还是外部 agent 里工作，这些工作流都让同样的证据和配置可用。[安装指南](https://github.com/VictoriaMetrics/skills#installation)覆盖了插件和可单独安装的 skills。工具的可用性仍取决于连接的 server 版本。

下图示意这一整套「从信号到部署草稿」的产出关系：

```
   用户意图（自然语言）
        │
        ▼
  ┌──────────────────┐   MCP   ┌──────────────────────────┐
  │ Copilot / Agent  │◀───────▶│ mcp-vmanomaly v0.6.0     │
  └──────────────────┘         │  · 有界发现 metrics/labels│
                               │  · 预设产物               │
                               │  · 调优 / 容量测算         │
                               └────────────┬─────────────┘
                                            │ 生成
                 ┌──────────────────────────┼──────────────────────────┐
                 ▼                          ▼                          ▼
        ┌────────────────┐        ┌────────────────┐        ┌────────────────┐
        │ vmanomaly.yaml │        │ alerts.yaml    │        │ 部署文件         │
        │ (查询+模型+设置)│        │ (vmalert 规则) │        │ Compose/Helm/   │
        └────────────────┘        └────────────────┘        │ VM Operator     │
                 └──────────────────┬─────────────────────▶└────────────────┘
                                    ▼
                          仍需你填写：score-writer URL、
                          tenant、公开 vmanomaly URL
```

> 💡 **译注**：`skills` 在这里指打包好的、供 agent 复用的任务说明与工具组合，而不是模型能力。它和 MCP server 的分工是：MCP 提供「能调什么」，skills 提供「该怎么按顺序调、每一步判定标准是什么」——前者是接口，后者是流程知识。

## 扩容前先估算资源

Q2 文章预告了容量规划。已交付的[部署容量测算 API](https://docs.victoriametrics.com/anomaly-detection/components/server/#deployment-sizing)在 `v1.31.0` 引入、在 `v1.32.0` 完善，回答两个问题：

- **已知负载：** 我应该规划多少 CPU、峰值 RAM、磁盘、输出量和 writer 网络资源？
- **已知资源：** 在一个 CPU 预算和可选的 RAM 上限内，能装下多少推理工作？

估算会考虑模型、series 或 group 数量、采样频率、推理节奏和存储模式。首次拟合与反复重拟合是不同的：一个在线模型的 bootstrap 即使持续推理很便宜，也可能有相当高的峰值内存需求。

拓扑也很重要。一万条独立 series、一千个十通道组，以及 peer 池，代表的并不是同一种模型负载。结果会区分输入数量和模型数量，并包含假设与外推警告。

把这些实验性的估算当作压测的起点，并留出余量。peer 估算假设固定的、等规模的池且数据完整。请把所选模型的容量测算与调优分开做；反向测算是为了覆盖推理容量。

## 让服务更容易运行和分享

有几处改动针对的是检测本身周边的工作。

**安全连接。** 在 `v1.32.0` 中，[服务器可以直接为它的 UI 和 API 提供 HTTPS 并要求客户端证书](https://docs.victoriametrics.com/anomaly-detection/components/server/#tls-and-mutual-tls)。启用 mTLS 时，浏览器用户、API 客户端、抓取器和 MCP 都必须提供受信任的客户端证书。MCP `v0.6.0` 为它到 `vmanomaly` 的连接增加了私有 CA 信任与客户端证书设置。这些设置并不保护 MCP 的监听端或 Copilot 到 MCP 的连接；请按部署指南单独保护它们。

**容器存活检查。** 标准镜像和加固镜像现在都包含一个轻量的 [`--healthcheck` 命令](https://docs.victoriametrics.com/anomaly-detection/quickstart/#container-health-checks)。它检查正在运行的监听器，而不再加载另一套模型。对自定义监听器、前缀或 TLS 设置，把它指向挂载的配置文件，并遵循文档里的 mTLS 证书要求。这是一个存活探针；datasource 访问、模型就绪度和检测质量需要单独监控。Kubernetes 使用它自己配置的探针，而不是继承 Docker 的健康检查。

**更可预测的资源使用。** reader 并发与 native thread 控制、有界的 writer 批处理，以及分组模型的改进，减少了可避免的开销。可选的 rendezvous sharding 在配置变化时限制重新分配，同时空闲 shard 仍可被观测并接受后续工作。[发布说明](https://docs.victoriametrics.com/anomaly-detection/changelog/)还涵盖了实验性的加固镜像，以及自监控和 anomaly-score 仪表盘的改进。

**更清晰的 UI 交接。** UI `v1.11.0` 增加了查询结果和异常结果的 JSON 下载、当前范围选择，以及可选的、一致的隐私替换。可调整大小的编辑器、易读的查询别名和可下载的 Copilot 产物，让分享一次调查时更容易保留有用的上下文。

## Temporal Envelope：可选的下一步

Temporal Envelope 也支持[多变量检测](https://docs.victoriametrics.com/anomaly-detection/components/models/#multivariate-models)，学习跨 series 关系的变化并产出一个联合 anomaly score。它持续获得稳定性改进，包括对间歇性数据的更好处理，以及无损压缩的 snapshot。`v1.32.0` 还引入了 [Temporal Envelope v2](https://docs.victoriametrics.com/anomaly-detection/components/models/#temporal-envelope)，作为一个可选的研究候选，目标是更稳定的趋势和季节性学习。**v1 仍是默认值。**

在采用 v2 之前，请在有代表性的历史和已知事故上试用。在切换版本或回滚之前先看[迁移指引](https://docs.victoriametrics.com/anomaly-detection/migration/)：某些切换需要全新的模型状态。发布说明会指出哪些受影响的模型需要重新拟合。

## 用你自己的 metrics 试试这套流程

先从[模型选择指南](https://docs.victoriametrics.com/anomaly-detection/guides/model-selection/)开始，然后用 [UI](https://docs.victoriametrics.com/anomaly-detection/ui/) 检视一条有代表性的查询及其历史。标注已知异常或选一个期望异常率，审阅调优后的候选，并调查产出的分数。如果有用，估算部署资源并导出匹配的配置与告警包。

[AI Copilot](https://docs.victoriametrics.com/anomaly-detection/ui/#ai-assistance) 可以协助这套流程：检视你的查询、建议并调优模型、估算资源，并通过连接的 MCP 工具准备配置和告警文件。描述你想监控什么，然后在部署之前审阅它的建议和结果。

下一步是通过真实使用持续改进这些工作流：更丰富的上手体验、更强的调查工具，以及针对实验性能力更好的指引。告诉我们「选择、调优或运维一个检测器」中仍有哪一步太费劲。

[申请 Enterprise 试用](https://victoriametrics.com/products/enterprise/trial/) 来试用 `vmanomaly`，或者[联系我们](https://victoriametrics.com/contact-us/)讨论你的监控场景。完整的逐版本细节见[服务 changelog](https://docs.victoriametrics.com/anomaly-detection/changelog/)和 [UI changelog](https://docs.victoriametrics.com/anomaly-detection/ui/#changelog)。

- [anomaly detection](https://victoriametrics.com/blog/tags/anomaly-detection/)
- [vmanomaly](https://victoriametrics.com/blog/tags/vmanomaly/)
- [observability](https://victoriametrics.com/blog/tags/observability/)
- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [artificial intelligence](https://victoriametrics.com/blog/tags/artificial-intelligence/)

---

## 总结

**关键结论**

- Q2 更新引入了 Temporal Envelope，并把实验、Copilot 和 agent 工具拉得更近
- 录像覆盖 10 月 29 日的演讲；本文还包含之后发布的 v1.32.0
- Q2 meetup 片段提供了关于 Temporal Envelope 和更早的 AI 辅助工作流的背景

**行文脉络**

- 引言
- Q3 亮点
- 从问题开始：应该比较什么？
- 从告警走到证据
- 告诉检测器哪些异常才算异常
- 从可用 metrics 到部署草稿
- 扩容前先估算资源
- 让服务更容易运行和分享

*（本段由正文结构与核心要点自动整理。）*

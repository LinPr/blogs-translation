# ObservabilityCON 2026：Grafana Labs 全部公告指南

> 原文标题：ObservabilityCON 2026: A guide to all the announcements from Grafana Labs
> 原文链接：https://grafana.com/blog/observabilitycon-2026-announcements/
> 发布日期：2026-10-20

---


## 核心要点

- 这意味着新提交日志的扫描量减少了 80-90%，而且我们立刻看到了结果
- 客户平均削减了 30% 到 50% 的遥测支出
- "我们从三分钟处理近 1TB 日志，变成不到三秒处理约 100GB
- 基于 Logline 的技术（Grafana Labs 于 2026 年 4 月收购），Cloud Logs 客户正在获得更快的"草堆寻针"查询能力，且不额外收费
- "我们的可见性提升了，同时成本下降了，dashboard 与查询也更快、噪声更少

## 导读

这意味着新提交日志的扫描量减少了 80-90%，而且我们立刻看到了结果；客户平均削减了 30% 到 50% 的遥测支出；"我们从三分钟处理近 1TB 日志，变成不到三秒处理约 100GB。全文分 2 个小节展开。

---

## 云经济性重新构想

在 AI 时代，团队管理的遥测比以往任何时候都多，他们需要能在几秒内找到正确的那一行日志。他们还需要知道自己只存储了值得付费的遥测。这就是我们对 Grafana Cloud Logs 做重大查询性能增强的原因——它构建在我们从 Logline 收购所得的技术之上——并用 Adaptive Telemetry 给你更强的精确控制，让你的成本随你从数据中获得的价值而扩展。

### 只保留值得付费的数据：Adaptive Telemetry 更新

Grafana Labs 的 [Adaptive Telemetry 套件](https://grafana.com/products/cloud/adaptive-telemetry/?pg=observabilitycon-2026-announcements&plcmt=in-text)在 metrics、logs、traces 与 profiles 上优化成本，通过建议哪些内容该聚合或采样，让团队保留真正重要的遥测。客户平均削减了 30% 到 50% 的遥测支出。

"迁移到 Grafana Cloud 并使用 Adaptive Telemetry 后，我们节省的 metrics 成本足以支撑 logs 与 traces，"Rapid7 首席软件工程师 Carl Eastman 说。"我们的可见性提升了，同时成本下降了，dashboard 与查询也更快、噪声更少。"

新更新覆盖 logs、metrics 与 traces：

- **Adaptive Metrics 自动应用**（[正式可用](https://grafana.com/blog/coverage-first-or-cost-first-two-ways-to-automatically-apply-adaptive-metrics-recommendations/?pg=observabilitycon-2026-announcements&plcmt=in-text)）持续应用建议，同时现有 dashboard 与告警保持照常工作、无需改动。在成本优先模式下，一项内建保护只会应用"不会增加你总活跃 series 数"的建议，所以优化永远不会变成成本飙升。
- **Adaptive Logs Archive**（[公开预览](https://grafana.com/docs/grafana-cloud/observe-and-act/adaptive-telemetry/adaptive-logs/archive-logs/?pg=observabilitycon-2026-announcements&plcmt=in-text)）把日志路由到你自有的对象存储 bucket。你不把这些日志放进 Grafana Cloud，从而得到成本节省，同时确保它们仍存在于低成本存储中，以备调查、审计或合规请求。而借助 Adaptive Logs replay（[注册私有预览](https://docs.google.com/forms/d/e/1FAIpQLSc4PktrmW2elRhHfXhWiQuwD73nvEWA3LgEEOG1YWEbk_Mjhw/viewform)），你可以按需把这些日志拿回来。
- **查询被 Adaptive Traces 丢弃的 trace**（[正式可用](https://grafana.com/docs/grafana-cloud/observe-and-act/adaptive-telemetry/adaptive-traces/query-dropped-traces/?pg=observabilitycon-2026-announcements&plcmt=in-text)），让你能激进采样而不必担心丢掉你需要的那一条 trace。按 ID 取回过去 24 小时内的任何 trace，即使 Adaptive Traces 把它丢掉了，所以成本节省永远不会以牺牲调查为代价。
- **Volumetric sampling**（[正式可用](https://grafana.com/docs/grafana-cloud/adaptive-telemetry/adaptive-traces/manage-recommendations/volumetric-policy/?pg=observabilitycon-2026-announcements&plcmt=in-text)）给你比概率采样更有价值的样本。它把你的采样预算公平地分摊到各服务与请求类型上，所以低流量服务不会被挤出去。它还会随你的流量变化而调整。早期测试中，它在同等量级下提供了比概率采样大约 **25% 更高的信息密度**。
- **Diversity sampling**（[正式可用](https://grafana.com/docs/grafana-cloud/observe-and-act/adaptive-telemetry/adaptive-traces/manage-recommendations/diversity-policy/?pg=observabilitycon-2026-announcements&plcmt=in-text)）每 15 分钟存下一份服务、路由、状态码等属性的唯一组合。当你的环境变化时，你不必编写并更新自定义采样逻辑来捕捉一个新服务或一条新代码路径。

*想进一步了解，请看我们的 [Adaptive Telemetry 博文](https://grafana.com/blog/cut-costs-keep-what-you-need-adaptive-telemetry?pg=observabilitycon-2026-announcements&plcmt=in-text)。*

### 更快找到重要的那一行日志：Grafana Cloud Logs 中的全文搜索

基于 Logline 的技术（Grafana Labs [于 2026 年 4 月收购](https://grafana.com/blog/grafana-labs-acquires-logline/?pg=observabilitycon-2026-announcements&plcmt=in-text)），Cloud Logs 客户正在获得更快的"草堆寻针"查询能力，且不额外收费。

这项全文搜索能力现已正式可用，帮助团队找到特定的日志行，例如包含 request ID 或 customer ID 的那些，而不必扫描海量数据。更快的查询同样有益于 AI 驱动的调查——在那里，agent 会执行大量查询来帮助找到根因。

"启用 Logline 之后，我对新提交的日志跑第一个查询时，改进就很明显，"DATEV eG 的 OpenTelemetry 与 Grafana Cloud 管理员 Timo Kirzdörfer 说。"我们从三分钟处理近 1TB 日志，变成不到三秒处理约 100GB。这意味着新提交日志的扫描量减少了 80-90%，而且我们立刻看到了结果。"

*想进一步了解全文搜索，请访问[我们的文档](https://grafana.com/docs/grafana-cloud/send-data/logs/niah/?pg=observabilitycon-2026-announcements&plcmt=in-text)。*

## 上下文为王

随着你的系统变得更复杂，你和你的 AI agent 都需要更清晰地看到系统健康、用户体验以及什么需要关注。我们最新的 Grafana Cloud 更新把更多这样的上下文汇聚到一起、扩展对终端用户体验的可见性，并帮助简化日常工作流。

### 全栈可观测性：用 Knowledge Graph 获得更多连接、更丰富的上下文

大多数团队都有横跨其技术栈的遥测，但把那些信号连起来以理解正在发生什么、以及它如何影响用户，并不总是容易。这就是我们推出新能力、在 Grafana Cloud 上推进全栈可观测性的原因。

有了扩展的 Knowledge Graph 覆盖与更丰富的运维上下文，人与 AI agent 都能更好地理解系统如何拼在一起，从而更快地调查问题并找到根因。

**对你的技术栈更连通的视图**

[Knowledge Graph](https://grafana.com/docs/grafana-cloud/platform/knowledge-graph/introduction/?pg=observabilitycon-2026-announcements&plcmt=in-text) 是 Grafana Cloud 中的运行时上下文层，把你系统的组件、它们的关系与健康洞察汇聚到一个连通的视图里。

下图示意本次大会的核心主线：成本优化与上下文建设两条腿：

```
   ┌──────────────────────────────────────────────────────────────┐
   │ ObservabilityCON 2026 两大主线                               │
   └───────────────┬──────────────────────────────┬───────────────┘
                   ▼                              ▼
   ┌──────────────────────────────┐  ┌──────────────────────────────┐
   │ ① 云经济性（成本）           │  │ ② 上下文为王（理解）         │
   ├──────────────────────────────┤  ├──────────────────────────────┤
   │ Adaptive Telemetry           │  │ Knowledge Graph 扩展         │
   │  客户平均省 30%–50%          │  │  前端应用（GA）              │
   │                              │  │  Synthetic check（预览）     │
   │ · Adaptive Metrics 自动应用  │  │  AI agent（预览）            │
   │   （GA）成本优先模式有       │  │  更多云资源（GA）            │
   │   "活跃 series 不增加" 保护  │  │  SQL Server（私有预览）      │
   │ · Adaptive Logs Archive      │  │ Service Center 集成          │
   │   （公开预览）→ 自有对象存储 │  │  自定义实体与关系（GA）      │
   │ · Adaptive Logs replay       │  │                              │
   │   （私有预览）按需取回       │  │ → 人与 agent 都能更快找到    │
   │ · 查询被丢弃 trace（GA）     │  │   根因                       │
   │   24 小时内按 ID 可取        │  │                              │
   │ · Volumetric sampling（GA）  │  └──────────────────────────────┘
   │   信息密度 +~25%             │
   │ · Diversity sampling（GA）   │  ┌──────────────────────────────┐
   │   每 15 分钟存唯一属性组合   │  │ ③ 全文搜索（Logline 技术）   │
   └──────────────────────────────┘  │  GA，不额外收费              │
                                     │  DATEV：1TB/3min → 100GB/3s  │
                                     │  → 扫描量 −80~90%            │
                                     └──────────────────────────────┘
```

> 💡 **译注**：这是一篇大会公告汇总，价值在于**把散落在各篇博文里的信息放在一起看**，能读出几条容易被单篇掩盖的逻辑。① **两条主线互为补充而不是并列**：一条是"让数据变少变便宜"（Adaptive Telemetry + 全文搜索），另一条是"让理解变快变深"（Knowledge Graph）。看似相反的方向——既要少存数据，又要更多上下文——实际上是同一个目标的两面：**在有限的数据里榨出更多的理解**。这也是为什么"查询被丢弃的 trace"这个功能如此重要：它让"少存"不再等于"少知道"。② **三条 GA（正式可用）公告里有很强的安全感设计**。Adaptive Metrics 自动应用的成本优先模式"只应用不会增加总活跃 series 数的建议"——这是我在 2032 篇译注里强调过的**单调不增硬保证**。查询被丢弃 trace 的"24 小时内按 ID 可取"——同样是**给激进采样兜底**。这两个设计共同的思路是：**用可验证的边界替代"相信我们不会搞坏"**。③ **Logline 收购的实际产出值得单独注意**。DATEV 的案例数字很有说服力：**1TB/3 分钟 → 约 100GB/3 秒以内**。注意这不是"同样的数据查得更快"，而是**搜索的数据量本身降低了 80-90%**——因为全文搜索索引只需要扫相关的那部分，而不是全量扫描。这个区别很关键：前者靠算力优化（有上限），后者靠**索引结构改变**（本质不同）。而且原文特意点出它**对 AI 驱动调查的加成**——当 agent 一次调查要跑几十个查询时，单查询提速会被放大几十倍。④ **Diversity sampling 的"每 15 分钟存一份唯一属性组合"** 这个策略很聪明：它不是为了统计代表性（那是 volumetric 的工作），而是为了**覆盖面**。传统采样的盲区是"新出现的服务/路径在采样率下可能一条都不留"，而定期强制保留每一种组合的样本，确保了**任何新东西至少留下一条痕迹**。这就把"必须预先写自定义采样逻辑"的负担消除了。⑤ 一个跨篇目的呼应：Rapid7 的那句话——"**节省的 metrics 成本足以支撑 logs 与 traces**"——是 Adaptive Metrics 最有力的价值证明。它不是"省了一点钱"，而是**改变了这家公司能负担多少可观测性**：把 metrics 上的过度投入转移到原本不敢多采的 logs 与 traces 上，整体可见性提升。⑥ 从大会结构看，Grafana 的叙事重心已经从"我们有四个产品（LGTM）"转向"**我们有一个上下文层，把数据变成理解**"。Knowledge Graph 被称为"runtime context layer"，这个定位说明它不再是某个产品的附属功能，而是整个平台的地基——这也解释了为什么 2037 篇要专门讲它"成为平台能力"。

---

## 总结

**关键结论**

- 这意味着新提交日志的扫描量减少了 80-90%，而且我们立刻看到了结果
- 客户平均削减了 30% 到 50% 的遥测支出
- "我们从三分钟处理近 1TB 日志，变成不到三秒处理约 100GB

**行文脉络**

- 云经济性重新构想
- 上下文为王

*（本段由正文结构与核心要点自动整理。）*

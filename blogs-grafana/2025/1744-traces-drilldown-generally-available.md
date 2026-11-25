# 免查询追踪加速根因分析：Grafana Traces Drilldown 正式可用

> 原文标题：Queryless tracing for faster root-cause analysis: Grafana Traces Drilldown is generally available
> 原文链接：https://grafana.com/blog/traces-drilldown-generally-available/
> 发布日期：2025-05-09

---


## 核心要点

- 3. Comparison 指出 cdn.edge=sg-3 是唯一导致变慢的属性——把它加入当前过滤条件，放大到那个边缘节点
- 本周在 GrafanaCON 2025 上，我们很高兴分享：Traces Drilldown——属于我们的 Grafana Drilldown 应用套件的一部分——现已正式可用
- 5. 打开 Trace list 选出最慢的 Trace，在详细 Trace 视图中你看到最新版本对 cart_items 表的数据库查询无法使用索引，提示了潜在的修复方向
- 该应用也支持更早的小版本 Grafana（从 Grafana 11.3 开始），但需要手动安装
- 只想隔离慢于第 95 百分位的 Trace？

## 导读

当微服务环境出现错误激增时，每一秒都很关键。这正是去年我们推出 [Grafana Traces Drilldown](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces/?pg=traces-drilldown-generally-available&plcmt=in-text)（前身为 Explore Traces）的原因——这个应用让你通过简化、免查询的体验，快速调查并可视化 Trace 数据。（全文分 5 个小节展开。）

---

本周在 [GrafanaCON 2025](https://grafana.com/blog/2025/05/07/grafanacon-2025-announcements/?pg=traces-drilldown-generally-available&plcmt=in-text) 上，我们很高兴分享：Traces Drilldown——属于我们的 [Grafana Drilldown 应用套件](https://grafana.com/blog/2025/02/20/grafana-drilldown-apps-the-improved-queryless-experience-formerly-known-as-the-explore-apps/?pg=traces-drilldown-generally-available&plcmt=in-text)的一部分——现已正式可用。基于数月 public preview 阶段的反馈与经验教训，这个 GA 版本带来一些强大的新特性，用于深度 Trace 分析并缩短 MTTR。我们仔细看看。

## 为什么免查询追踪改变了游戏规则

现代微服务技术栈产生大量指标、日志与 Trace。要把这些遥测转换为工程师需要的洞察，历史上不得不编写复杂查询。他们常常需要在不同控制台与查询语言之间来回跳——例如 [PromQL](https://prometheus.io/docs/prometheus/latest/querying/basics/) 与 [TraceQL](https://grafana.com/docs/tempo/latest/traceql/?pg=traces-drilldown-generally-available&plcmt=in-text)（前者用于 Prometheus，后者是专为在 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=traces-drilldown-generally-available&plcmt=in-text) 中选择 Trace 而设计的查询语言）——使得寻找答案与解决问题既困难又耗时。

我们构建这套 Grafana Drilldown 应用正是为了打破这个循环，让你把更多时间用于解决问题、更少时间用于写查询。

分布式追踪尤其一直是个难以简化的领域，因为单个请求可能扇出成横跨数十个服务的成百上千个 span。在 Traces Drilldown 的 public preview 阶段，我们看到运维者仅仅通过从 [RED 信号](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/?pg=traces-drilldown-generally-available&plcmt=in-text)面板转到真正重要的那组 span，就从根因定位时间中省下了宝贵的几分钟——同样无需 TraceQL。

"当我们不确定服务里出了什么问题时，Traces Drilldown 是个很好的工具，"Glovo 的软件工程师 Deepika Muthudeenathayalan 与 Alex Simion 说。"我们喜欢它能让我们快速过滤 Trace 并开始寻找线索。能够隔离特定类型的 span（例如 root span），使我们更容易聚焦、深入问题，并判断这是服务的局部问题还是全局问题。"

## Traces Drilldown 的亮点

Traces Drilldown 给故障响应者、SRE 与开发者提供了一条一等公民级、免查询的路径——从告警或检测到的异常直通高保真的 span 时间线。这带来更快的 MTTR、更少的上下文切换，以及一条贴合团队实际追查故障方式的调查流程。

### 免查询、上下文优先的探索

用 Traces Drilldown，调查从你眼睛已经在看的地方开始：那些标记出问题的 [RED（Rate、Errors、Duration）指标](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/?pg=traces-drilldown-generally-available&plcmt=in-text)。这些指标直接从你的 Trace 数据聚合而来，无需额外插桩即可即时了解服务健康状况。因为我们希望数据驱动你的决策，点击其中任一指标就会立刻转到异常背后的那组确切 Trace，无需 TraceQL 过滤的反复试错。应用还会预置合理的分组，让你一落地就处于有意义的数据子集上。

### 从宏观到微观的无缝导航

用 Traces Drilldown，无论你是在浏览高层的错误率图表还是检查一组具体 Trace，你都在同一个不中断的工作流中。过滤选择会保留上下文，点选式跳转带你在层级之间移动，且返回很容易。

### 内置的调查工具

过滤、高亮、拆分（breakdown）、对比与根因关联都直接内嵌在应用中。这些内置工具无需外部工具即可通过定位异常来快速评估 Trace。只想隔离慢于第 95 百分位的 Trace？在 span 时长上做一次选择即可。想看失败请求与成功请求有何不同？切到 [Comparison](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces/get-started/?pg=traces-drilldown-generally-available&plcmt=in-text#correlate-attributes) 标签，让应用把有差异的 span 属性呈现出来。

"Comparison 标签尤其有价值，因为它高亮了 Trace 中哪些字段偏离了基线，"Simion 与 Muthudeenathayalan 说。

### 高保真 Trace 视图

一旦你聚焦到单条 Trace，Trace 视图会展示高保真的 span 时间线，揭示关键元数据，例如时长与状态指示。这帮你快速识别性能瓶颈与错误的来源。

### 统一的可观测性体验

Traces Drilldown 把 Trace 与日志、指标、profile 连在一起，构成连贯的可观测性工作流。从 Trace 视图，你可以毫不费力地跳到相关日志行，或为同一请求打开火焰图——全程无需复制粘贴 ID 或手工执行查询。

## Traces Drilldown 有哪些新东西

以下是我们近期为 Traces Drilldown 做的一些更新，以进一步增强用户体验。

### 用 exemplar 点亮指标里的故事

现在检查 Trace 时，你可以直接利用 Trace 指标中集成的 [exemplar](https://grafana.com/docs/grafana/latest/fundamentals/exemplars/?pg=traces-drilldown-generally-available&plcmt=in-text)。exemplar 会突出显示捕获关键事件或异常的代表性 Trace，为 Trace 数据中的关键操作提供快速可视摘要。它们几乎就像你正在试图解决的问题的"示例"，帮你关联值得进一步调查的区域，而无需手工翻查大量 Trace 细节。

"借助 exemplar，很容易在故障事件的时间线上从一条 Trace 跳到另一条，并理解问题在每一时刻的状态，"Simion 与 Muthudeenathayalan 说。

### TraceQL 流式返回带来更快的反馈闭环

借由对 [TraceQL 查询流式返回](https://grafana.com/docs/tempo/latest/traceql/?pg=traces-drilldown-generally-available&plcmt=in-text#stream-query-results)的支持，Traces Drilldown 现在会在结果产生时逐步返回部分结果，你不再需要等全部结果处理完才能开始分析。你可以立即开始查看指标、随时调整过滤，并实时跟踪浮现出的模式，从而更快找到根因。

### Bug 修复与体验改进

Traces Drilldown 的 GA 版本还带来大量稳定性与可用性改进。我们修复了 public preview 阶段报告的一系列 bug，并对整体性能与用户界面做了针对性调整，确保导航更顺畅、整体体验更好。

## Traces Drilldown 中的调查：真实工作流

Traces Drilldown 中的调查很少走直线，这正是我们设计 UI 时让你能根据数据中观察到的内容轻松前进、回溯或分叉的原因。下面是三条常见的非线性路径，展示 span 范围选择、RED 指标跳转、丰富的分析标签与 exemplar 等核心特性在实践中如何配合。

在这些示例中，我们想象有一个名为 **AcmeShop** 的电商网站，基于 [OpenTelemetry Demo](https://opentelemetry.io/ecosystem/demo/) 微服务架构。它由多语言前端、购物车与结算服务、推荐引擎，以及区域 CDN 组成，全部用 Grafana LGTM 技术栈（Loki 存日志、Grafana 做可视化、Tempo 存 Trace、Mimir 存指标）插桩。

### 场景 1：错误 SLI 指标飙升

HTTP 5xx 响应突然激增冲击 `frontend-web` 服务，打断结算流程，触发了错误服务级指标（SLI）告警。

1. 在 RED 指标面板上点击一次 [**Errors**](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces/investigate/choose-red-metric/?pg=traces-drilldown-generally-available&plcmt=in-text)，工作区切到错误模式。
2. 选择 [**All spans**](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/traces/investigate/choose-span-data?pg=traces-drilldown-generally-available&plcmt=in-text)，获得所有处理失败请求的服务的完整视图。
3. [**Root cause errors**](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces/investigate/analyze-tracing-data/?pg=traces-drilldown-generally-available&plcmt=in-text#use-the-structure-tab) 标签立刻在所选时间范围内、跨成百上千条 Trace 聚合出最常见的错误路径。
4. 你很快把大部分错误归结到 `payment` 服务的问题，并把它加入 [**Filter bar**](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces/investigate/add-filters/?pg=traces-drilldown-generally-available&plcmt=in-text)。
5. 在 **Trace list** 中打开一条样本 Trace，发现 `payment` API 返回了 429。
6. **span 属性**显示出你所使用的第三方供应商存在限流问题。

### 场景 2：发布后的延迟回归

后端新版本上线几分钟后，`cart` API 的第 95 百分位延迟远高于正常基线，用户投诉开始陆续出现。

1. 从 [**Root spans**](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/traces/investigate/choose-span-data?pg=traces-drilldown-generally-available&plcmt=in-text) 开始，你把信号切到 [**Duration**](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces/investigate/choose-red-metric/?pg=traces-drilldown-generally-available&plcmt=in-text)，并在热图上拖选最慢的那个百分位区间。
2. [**Root cause latency**](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces/investigate/analyze-tracing-data/?pg=traces-drilldown-generally-available&plcmt=in-text#use-the-structure-tab) 显示有一个服务始终处于关键路径上：购物 `cart` 服务。
3. 跳到 **All Spans** 查看所有服务调用，并用 [**Breakdown**](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces/investigate/analyze-tracing-data/?pg=traces-drilldown-generally-available&plcmt=in-text#use-the-breakdown-tab) 标签放大到相关服务。
4. [**Comparison**](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces/investigate/analyze-tracing-data/?pg=traces-drilldown-generally-available&plcmt=in-text#use-the-comparison-tab) 标签确认变慢只发生在服务 `cart` 上——那里由新版本处理的请求一致地报告 `db.index.usage=INDEX_MISS` 属性。
5. 打开 [**Trace list**](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces/investigate/analyze-tracing-data/?pg=traces-drilldown-generally-available&plcmt=in-text#use-the-trace-list-tab) 选出最慢的 Trace，在详细 Trace 视图中你看到最新版本对 `cart_items` 表的数据库查询无法使用索引，提示了潜在的修复方向。

### 场景 3：区域性用户投诉

支持团队反馈，新加坡的用户加载商品图片很慢，而其它地区的性能看起来正常。

1. 停留在 **Root spans**，选择 **Duration** 信号。
2. 热图看起来正常，于是按 `imageLoad` span 过滤。
3. **Comparison** 指出 `cdn.edge=sg-3` 是唯一导致变慢的属性——把它加入当前过滤条件，放大到那个边缘节点。
4. 回到指标的 **Breakdown**，延迟指标上的一个菱形 [**exemplar**](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces/investigate/view-exemplars/?pg=traces-drilldown-generally-available&plcmt=in-text) 展开成一条完整 Trace，暴露出 `ap-southeast-1` CDN 区域有 5 秒延迟——这是团队应向 CDN 供应商提工单的证据。

在这些场景中，你一行 TraceQL 都没有写。相反，是数据通过一条点选式路径引导你快速放大到相关 Trace。

## 上手并参与进来

Traces Drilldown 随 [Grafana 12](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=traces-drilldown-generally-available&plcmt=in-text) 预装。该应用也支持更早的小版本 Grafana（从 Grafana 11.3 开始），但需要手动安装。你可以按文档中的[「访问或安装」指南](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces/access/?pg=traces-drilldown-generally-available&plcmt=in-text)操作。

如果你在使用 Grafana Cloud，[Traces Drilldown 已默认启用](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/traces/?pg=traces-drilldown-generally-available&plcmt=in-text)。只需在侧边菜单中打开 **Drilldown → Traces** 就能开始探索。

你的反馈与贡献会继续塑造 Traces Drilldown 的演进。请[分享你的使用体验](https://grafana.qualtrics.com/jfe/form/SV_9LUZ21zl3x4vUcS)，或在 [grafana/traces-drilldown](https://github.com/grafana/traces-drilldown) 中提交 issue 或 pull request。我们期待听到你的声音！

---

下图示意 Traces Drilldown 的免查询调查路径：

```
 ┌────────────────────── 入口：RED 指标面板 ──────────────────────┐
 │   Rate ──── Errors ──── Duration                              │
 └──────┬───────────┬───────────────┬────────────────────────────┘
        │           │               │  点击即跳转，无需写 TraceQL
        ▼           ▼               ▼
 ┌──────────────────────────────────────────────────────────────┐
 │  视图范围：Root spans ⇄ All spans                             │
 └──────────────────────────┬───────────────────────────────────┘
                            ▼
 ┌──────────────────────────────────────────────────────────────┐
 │  分析标签：Breakdown / Comparison / Root cause / Trace list   │
 │     · 过滤 → 加入 Filter bar（上下文保留）                    │
 │     · exemplar（菱形）→ 展开成完整 Trace                      │
 └──────────────────────────┬───────────────────────────────────┘
                            ▼
 ┌──────────────────────────────────────────────────────────────┐
 │  Trace 视图：span 时间线 + 时长/状态                          │
 │     └─▶ 跳相关日志行 / 打开同请求火焰图                       │
 └──────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：`RED 指标`（Rate / Errors / Duration）是这套 UI 的**入口设计核心**。传统 Trace 工具要你先想出查询条件再找数据，而 RED 指标直接来自 Trace 数据的聚合，等于"先把哪里不对摊在你面前，你再点进去看具体是哪几条 Trace"。这一步把"从异常到 Trace"的认知成本从"写查询"降到了"点一下"。

> 💡 **译注**：`exemplar` 在这三个场景里出现两次（场景 3 最典型），它解决的问题是**指标与 Trace 之间的孤岛**。指标告诉你"延迟 p99 是 5 秒"，但没法告诉你是哪一条请求；exemplar 就是把一条真实 Trace 的 ID 存进指标时间序列的附加信息里，于是你可以从那个数据点直接展开到那条 Trace。前提是数据源（Tempo）与采集端都支持 exemplar 写入。

> 💡 **译注**：`root span` 与 `all spans` 的区别决定了你看到什么。`root span` 是最外层入口 span，其时长约等于整条请求链路的总耗时，用它看"端到端慢不慢"最准；`all spans` 包含所有内部调用，用它做 Breakdown 才能定位"慢在哪一跳"。所以文中场景 2 的动线是：先用 root span 确认慢，再切 all spans 拆分——顺序反了就容易在大量内部 span 中迷路。

---

## 总结

**关键结论**

- 3. Comparison 指出 cdn.edge=sg-3 是唯一导致变慢的属性——把它加入当前过滤条件，放大到那个边缘节点
- 本周在 GrafanaCON 2025 上，我们很高兴分享：Traces Drilldown——属于我们的 Grafana Drilldown 应用套件的一部分——现已正式可用
- 5. 打开 Trace list 选出最慢的 Trace，在详细 Trace 视图中你看到最新版本对 cart_items 表的数据库查询无法使用索引，提示了潜在的修复方向

**行文脉络**

- 为什么免查询追踪改变了游戏规则
- Traces Drilldown 的亮点
- Traces Drilldown 有哪些新东西
- Traces Drilldown 中的调查：真实工作流
- 上手并参与进来

*（本段由正文结构与核心要点自动整理。）*

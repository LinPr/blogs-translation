# 最大化数据价值、降低成本：Grafana Cloud 中面向 metrics、logs、traces 和 profiles 的 Adaptive Telemetry

> 原文标题：Maximize data value and cut costs: Adaptive Telemetry for metrics, logs, traces, and profiles in Grafana Cloud
> 原文链接：https://grafana.com/blog/adaptive-telemetry-suite-in-grafana-cloud/
> 发布日期：2025-10-08

---


## 核心要点

- 于 Adaptive Metrics 和 Adaptive Logs——用户从这两个方案里看到了相当惊人的成果，从提升生产力到把可观测性成本降低 50%（而且没有丢掉可见性）
- 例如，你可以配置规则：把某个服务所有带错误状态的 traces 全部摄入；又或者只随机抓取另一个服务 5% 的 traces
- Adaptive Logs：自动识别并移除很少使用或从未使用的低价值日志，从而降低日志量与相关成本
- 自动化且灵活的优化：系统会持续从使用模式中学习，并调整自己的建议。你可以按自己的需求，在几分钟内审阅并实施这些优化
- 你可以轻松定位到让系统平稳运行所需的关键信号，同时降低可观测性成本

## 导读

说到可观测性，**更多数据并不总是意味着更清晰**。事实上，随着遥测数据量增长，从噪声里分辨出信号、同时把总体成本控制住，只会变得**更加困难**。（全文分 4 个小节展开。）

---

这正是我们构建 [Adaptive Telemetry](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/?pg=adaptive-telemetry-suite-in-grafana-cloud&plcmt=in-text) 的原因——它是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中的一套功能，会分析你的遥测数据是如何被使用的，然后自动建议聚合、采样、丢弃或降级低价值数据等操作。你可以轻松定位到让系统平稳运行所需的关键信号，同时降低可观测性成本。

我们的 Adaptive Telemetry 套件始于 [Adaptive Metrics](https://grafana.com/blog/2024/08/12/why-companies-choose-adaptive-metrics-and-how-they-save-time-and-a-lot-of-money/?pg=adaptive-telemetry-suite-in-grafana-cloud&plcmt=in-text) 和 [Adaptive Logs](https://grafana.com/blog/2024/09/24/introducing-adaptive-logs/?pg=adaptive-telemetry-suite-in-grafana-cloud&plcmt=in-text)——用户从这两个方案里看到了相当惊人的成果，从[提升生产力](https://grafana.com/blog/2025/01/14/what-is-adaptive-telemetry-and-how-can-it-reduce-mttr-noise-and-cost/?pg=adaptive-telemetry-suite-in-grafana-cloud&plcmt=in-text)到[把可观测性成本降低 50%](https://grafana.com/blog/2025/01/14/what-is-adaptive-telemetry-and-how-can-it-reduce-mttr-noise-and-cost/?pg=adaptive-telemetry-suite-in-grafana-cloud&plcmt=in-text)（而且没有丢掉可见性）。

现在，在 [ObservabilityCON 2025](https://grafana.com/events/observabilitycon/?pg=blog&plcmt=body-txt) 上，我们很高兴地分享：Adaptive Telemetry 套件正在演进——**Adaptive Traces 正式 GA**，**Adaptive Profiles 进入 private preview（私有预览）**。

有了这套端到端的 Adaptive Telemetry，你可以把「自适应」模式的好处扩展到可观测性策略的**全部核心支柱**上，确保你存储的每一条遥测数据都真的值这份投入。

## Adaptive Traces：只保留最有价值的 traces

在现代分布式系统中，tracing 提供了观察请求如何跨服务流动的能力，能暴露瓶颈与相互依赖。但一旦 tracing 扩展到少数几个服务之外，成本就上来了、dashboard 变得嘈杂，团队往往会干脆放弃这件事——**不是因为没价值，而是因为成功的请求会产生大量冗余数据，而存储它们很贵**。

好在有更好的办法。借助 Grafana Cloud 中的 Adaptive Traces，你可以确保**只有有价值的 traces 被存储**——比如带错误的、高延迟的、或含其他关键信号的——从而更快得到洞察并优化成本。

> 「在 Adaptive Tracing 之前，我们只有两个糟糕的选项：全量发送、把预算烧掉，或者发得太少、根本拿不到有意义的洞察」Auditboard 基础设施工程经理 Geoff Schultz 说，「现在 tracing 终于真正可用了——我们可以按需把采样调高或调低，把成本控住，同时仍然给团队他们需要的可见性。」

Adaptive Traces 通过**尾采样**（tail sampling）实现这一点：采样（即保留）还是丢弃一条 trace 的决定，是在收齐它全部或大部分 span **之后**做出的，而不是在 trace 开头就决定。这样就能在正常运行期做轻量采样，而在问题出现时做更有针对性的保留。

### 自定义策略管理，实现细粒度控制

Adaptive Traces 既提供开箱即用的建议，也允许你[定义灵活可定制的采样策略](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-traces/?pg=adaptive-telemetry-suite-in-grafana-cloud&plcmt=in-text)，只抓你需要的 tracing 数据。例如，你可以配置规则：把某个服务所有带错误状态的 traces 全部摄入；又或者只随机抓取另一个服务 5% 的 traces。

![流程图，展示 trace 抓取的建议与策略选项。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1722x706%2F5f2b9fb513%2Fadaptive-traces-policies.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

通过自动过滤噪声、同时保留最重要的那些 traces，Adaptive Traces 让你能更有效地调试，并对系统性能获得更深、更有意义的洞察。

### 用异常检测抓取值得关注的 traces

Adaptive Traces 的[异常检测功能](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-traces/anomaly-detection/?pg=adaptive-telemetry-suite-in-grafana-cloud&plcmt=in-text)会自动识别 tracing 数据中的异常，然后**依据观察到的异常即时调整采样决策与策略**。

做法是：Adaptive Traces 分析你的历史数据，为「正常」的系统行为建立一个基线——比如某条数据库查询的典型延迟。然后它持续监控进来的 traces，找出相对于该基线的显著变化，比如延迟尖峰。

当某条 trace 被识别为异常时，它会被**保留**而不是丢弃，从而让你更容易定位问题。

![示意图，展示 Adaptive Traces 的异常检测功能。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F988x816%2F1a1ecffd85%2Fadaptive-traces-anomaly-detection.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

### 用 Traces Drilldown 做闭环调查

Adaptive Traces [现已直接集成](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-traces/?pg=adaptive-telemetry-suite-in-grafana-cloud&plcmt=in-text)到 [Grafana Traces Drilldown](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces/?pg=blog&plcmt=body-txt)——它属于我们更广义的 [Grafana Drilldown 套件](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/?pg=blog&plcmt=body-txt)，让你能通过简化的免查询体验，快速调查并可视化 tracing 数据。

当检测到异常时，在 anomaly policy 视图里点击 **Drilldown**，就能立刻跳到问题发生那个时间范围内的相关 traces。这形成了一个**闭环的调查工作流**，让你能快速找到根因、缩短恢复时间（time to recovery）。

![界面截图，展示 HTTP trace 数据列表，包含开始时间等列。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1784x605%2F9a7ae43a32%2Fadaptive-traces-drilldown.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

## Adaptive Profiles：既享有持续剖析的威力，又不让成本失控

[持续剖析](https://grafana.com/blog/2025/09/30/how-to-boost-observability-roi-with-continuous-profiling-and-grafana-drilldown/?pg=adaptive-telemetry-suite-in-grafana-cloud&plcmt=in-text)是任何可观测性策略里不可或缺的一环，它能深入揭示你的应用在生产环境中如何使用 CPU、内存这类资源。由于数据是持续采集的，你能对应用随时间的表现获得一个整体、不中断的视图。

而现在，有了 Adaptive Profiles，团队可以在基础设施上更广泛地部署持续剖析，既最大化数据价值，又不必担心成本失控。

Adaptive Profiles 会根据负载行为**动态调整数据采集的详细程度与频率**，然后生成洞察，帮开发者优化服务的性能与成本。它确保在你需要的时候捕获关键的高分辨率数据以生成性能洞察，而在正常运行时把数据降到一个成本友好的基线水平。

想在 Grafana Cloud 中试用 Adaptive Profiles，请填写这份[私有预览意向表](https://docs.google.com/forms/d/e/1FAIpQLSeIFky5ut3g3tvhIOApTqV1yyuZ6i0Cv_Vg2G0wTbS6r98elQ/viewform)。

## 补齐套件：Adaptive Metrics 与 Adaptive Logs

Adaptive Traces 和 Adaptive Profiles 可以与 Grafana Cloud 中另外两个强力功能配合使用——[Adaptive Metrics](https://grafana.com/blog/2024/08/12/why-companies-choose-adaptive-metrics-and-how-they-save-time-and-a-lot-of-money/?pg=adaptive-telemetry-suite-in-grafana-cloud&plcmt=in-text) 和 [Adaptive Logs](https://grafana.com/blog/2024/09/24/introducing-adaptive-logs/?pg=adaptive-telemetry-suite-in-grafana-cloud&plcmt=in-text)——一起帮你过滤噪声、降低可观测性成本。

Adaptive Metrics 会持续分析你的 metrics 在 dashboard、告警、recording rules 和查询中被如何使用，并给出建议：把利用不足的 metrics 聚合成基数（cardinality）更低的版本。

Adaptive Logs 则是一个成本优化功能，它大规模分析日志数据、识别常见的摄入日志模式，并生成定制化建议，帮你丢弃未使用或低价值的日志。

想更深入了解这两个功能、以及它们为用户带来的收益，请看[这篇博客](https://grafana.com/blog/2025/01/14/what-is-adaptive-telemetry-and-how-can-it-reduce-mttr-noise-and-cost/?pg=adaptive-telemetry-suite-in-grafana-cloud&plcmt=in-text#get-the-most-from-your-logs-and-metrics)。

## 今天就开始用 Adaptive Telemetry

你现在就可以在 Grafana Cloud 的**所有套餐层级**里开始使用 Adaptive Traces、Adaptive Logs 和 Adaptive Metrics，包括我们的[免费套餐](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。只需在 Grafana Cloud UI 里导航到 **Adaptive Telemetry**。

如果你对 Adaptive Profiles 的私有预览感兴趣，请填写[这份表单](https://docs.google.com/forms/d/e/1FAIpQLSeIFky5ut3g3tvhIOApTqV1yyuZ6i0Cv_Vg2G0wTbS6r98elQ/viewform)，我们会与你联系。

*想读 ObservabilityCON 2025 的全部新闻，请看我们[ recap 所有重大发布的那篇博客](https://grafana.com/blog/2025/10/08/observabilitycon-2025-announcements/?pg=adaptive-telemetry-suite-in-grafana-cloud&plcmt=in-text)！*

### 常见问题：Grafana Cloud 中的 Adaptive Telemetry

**什么是 Adaptive Telemetry？**

Adaptive Telemetry 是 Grafana Cloud 中的一套功能，旨在通过确保**只有最有价值的遥测数据**（如 metrics、logs、traces、profiles）被存储和呈现，来优化可观测性数据。它使用智能分类与优先级技术，分析遥测数据是如何被使用的（例如在 dashboard、告警或查询中），然后自动建议聚合、采样、丢弃或降级低价值数据之类的操作。

这种方式帮助组织过滤噪声、降低成本，同时保住有效监控与排障所需的洞察。

**Adaptive Telemetry 套件里包含什么？**

Grafana Cloud 中的 Adaptive Telemetry 套件包含四个功能，覆盖可观测性的所有核心支柱：

- **[Adaptive Metrics](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-metrics/?pg=blog&plcmt=body-txt)**：通过聚合，帮你识别并消除未使用或部分使用的时序数据。
- **[Adaptive Logs](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-logs/?pg=blog&plcmt=body-txt)**：自动识别并移除很少使用或从未使用的低价值日志，从而降低日志量与相关成本。
- **[Adaptive Traces](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-traces/?pg=blog&plcmt=body-txt)**：使用尾采样自动识别并保留最有价值的 traces，确保你拿到所需的关键性能洞察。
- **[Adaptive Profiles](https://grafana.com/docs/grafana-cloud/adaptive-telemetry/adaptive-profiles/?pg=blog&plcmt=body-txt)**：根据负载行为动态调整数据采集，让你能在基础设施上更广泛地部署持续剖析，而不会产生过高成本。

**Adaptive Telemetry 的关键收益是什么？**

Adaptive Telemetry 对**高基数、动态变化**的环境尤其有益，能帮团队在控制成本的同时维持可见性。以下是一些要点：

- **只留有价值的东西**：Adaptive Telemetry 基于实际使用情况、系统行为和人工输入对遥测数据分类，优先保留那些支撑告警、dashboard 或被频繁查询的信号，同时识别并优化掉不那么有用的数据。
- **降成本、降噪声**：通过把注意力放在有价值的遥测数据上，Adaptive Telemetry 能减轻告警疲劳，并显著降低存储与处理成本。例如，使用 Adaptive Metrics 的组织平均看到**遥测成本下降 30% - 50%**。
- **自动化且灵活的优化**：系统会持续从使用模式中学习，并调整自己的建议。你可以按自己的需求，在几分钟内审阅并实施这些优化。
- **细粒度控制**：借助 [Adaptive Metrics 中的豁免（exemptions）](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-metrics/create-exemptions/?pg=adaptive-telemetry-suite-in-grafana-cloud&plcmt=in-text)这类功能，你可以确保关键数据和信号永远被保留。

**我在哪里能了解更多关于 Adaptive Telemetry 的信息？**

你可以在我们的[文档](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/?pg=adaptive-telemetry-suite-in-grafana-cloud&plcmt=in-text)、[这篇博客](https://grafana.com/blog/2025/01/14/what-is-adaptive-telemetry-and-how-can-it-reduce-mttr-noise-and-cost/?pg=adaptive-telemetry-suite-in-grafana-cloud&plcmt=in-text)，以及这个[概览视频](https://www.youtube.com/watch?v=Dz5XLSPTpWA)里了解更多。

---

下图把 Adaptive Telemetry 四件套在**数据生命周期上的作用点**画出来——可以看出它们各自拦截的是不同阶段的浪费：

```
   应用 / 基础设施
        │
        │  ① traces  ← Adaptive Traces（尾采样：收齐 span 后再决定去留）
        │               · 出错的 / 高延迟的 / 异常的一律留
        │               · 正常的按策略抽（如 5%）
        │
        │  ② metrics ← Adaptive Metrics（分析使用情况 → 建议聚合降基数）
        │               · 只被 dashboard 用一次的 40 个 label → 合成低基数版本
        │               · 从未被查询过的 → 建议丢弃
        │
        │  ③ logs    ← Adaptive Logs（识别高频模式 → 建议丢弃低价值日志）
        │
        │  ④ profiles ← Adaptive Profiles（按负载动态调采集频率/精度）
        │               · 平时：低成本基线
        │               · 异常时：高分辨率
        ▼
   ┌──────────────────────────────────────────────┐
   │            Grafana Cloud 存储                 │
   │         （只为"真正会被用到"的数据付费）       │
   └──────────────────────────────────────────────┘
                      │
                      ▼
   ┌──────────────────────────────────────────────┐
   │  Drilldown 套件（免查询调查）                 │
   │  Traces / Metrics / Logs / Profiles Drilldown │
   │  ← 异常检测可直接跳进来（闭环）               │
   └──────────────────────────────────────────────┘
```

**关键差异**：Adaptive Traces 和 Adaptive Profiles 是**「怎么采」**的问题（在产生端决定），而 Adaptive Metrics 和 Adaptive Logs 是**「怎么存」**的问题（在已产生的数据上决策）。前者能省下传输与存储两头，后者主要省存储与查询成本。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

> 💡 **译注**：**「尾采样」是理解 Adaptive Traces 全部能力的技术前提，值得彻底讲清它和「头采样」的差别**。**头采样（head sampling）发生在 trace 的最开头**：**服务收到请求，看一眼 trace ID 或某个属性，就掷骰子决定"这条要不要留"**——**决定了才继续往下传，不留的话后续 span 都白算**。**它的优点是便宜（不留的数据根本不产生），缺点是"盲"**：**请求刚进来时，你不可能知道它后面会不会超时、会不会报错、会不会是那个引发故障的关键请求**。**尾采样（tail sampling）反过来**——**所有 span 先全部收齐（放进一个有缓冲的 Collector 里），等 trace 完整了，再基于"整体的结果"决定去留**。**这时候你能看到的判断依据就丰富多了**：**这条 trace 里有 error 吗？总耗时超过阈值了吗？某个 span 的延迟偏离基线了吗？**——**这正是 Adaptive Traces 能实现"错误全留、慢的留、正常抽样"的机制基础**。**但尾采样不是免费的，它有两个必须知道的代价**：**（1）内存/延迟**——**你必须把 trace 暂存在内存里等它"结束"，而一个 trace 多久算结束？通常要设一个 `decision_wait`（比如 30 秒），这期间的数据全在内存里**，**高流量下这是一个不小的开销，也是为什么尾采样必须放在 Collector 侧而不是 SDK 侧**；**（2）分布式决策一致性**——**一条 trace 的 span 分散在多个 Collector 实例上，你必须保证同一个 trace ID 的所有 span 路由到同一个实例，否则每个实例只看到片段、无法做全局判断**（**这就是 Collector 的 `loadbalancing` exporter 配合 `traceID` 路由存在的原因**）。**理解这两点，就明白为什么 Grafana 把它做成云端功能**——**它替你承担了"缓冲 + 一致路由 + 决策"这一整套工程复杂度**。

> 💡 **译注**：**「异常检测自动调整采样」这个闭环里藏着一个容易被误读的点：它调整的到底是谁**？**直觉上你会以为"检测到异常 → 多留一些 trace"**，**但真正有意思的是反过来的那一半**：**在没有任何异常的时候，它可以把采样率压得非常低**。**因为有异常检测兜底，"漏掉一条重要的 trace"这个风险被大幅降低了**——**你可以放心地在平时只留 0.1%，因为一旦有异常，系统会自动把那一批留住**。**这才是"自适应"真正的省钱逻辑**：**不是"检测到异常时多存"（多存只会更贵），而是"确认没有异常时敢少存"**。**这跟头采样的根本差别在于信息量**：**头采样设 0.1% 是"赌博"（你不确定漏掉的是什么），尾采样设 0.1% + 异常兜底是"有保险的赌博"**。**而"基线"这个概念是它的技术支点**：**异常检测必须先知道"正常的延迟是多少"**——**这就是为什么它要"分析历史数据建立基线"**。**实践提醒**：**基线不是永久的**，**业务量、数据量、代码版本都会让"正常"漂移**（**一次发版让某个查询从 20ms 变成 25ms，如果基线还停在 20ms，那之后每一条都会被判成异常、全部保留、账单悄悄涨上去**）。**所以上线后要定期检查"异常命中率"这个指标**——**如果它从 1% 慢慢爬到 20%，说明基线漂了，不是系统真的变差了**。

> 💡 **译注**：**「Adaptive Telemetry 覆盖全部四根支柱」这件事实质上改变了 profiling 的经济学，值得单独说**。**在第 1845 篇里我们看到，持续剖析的价值前提是"平时就要一直开着"**——**因为你需要基线、需要能对比"正常长什么样"**。**但持续剖析的成本结构很尴尬**：**它的数据量跟"应用有多忙"几乎无关，而是跟"你开了多少个服务、抓得多细"成正比**——**也就是说它是**固定成本**，不像 metrics 那样可以靠降采样省钱**。**结果就是**：**想开得广（覆盖所有服务）就得付一大笔固定账单，而其中绝大部分数据在 99% 的时间里没人看**。**Adaptive Profiles 的"按负载动态调频率"正是针对这个结构**：**正常运行时降到成本友好的基线（仍然采样，但只够维持基线），一旦工作负载行为变了（延迟上升、CPU 异常），立刻提高分辨率**——**这相当于把"固定成本"变成了"随事件波动的成本"**。**这里有个很实用的类比**：**它就像行车记录仪**——**平时循环覆盖（低成本基线），但碰撞发生的前后 30 秒会被永久保存（高分辨率）**。**它的代价是"事后回溯的精度有限"**：**如果某个性能问题是缓慢劣化（三个月里每次发版都慢 1%），那基于"事件触发"的采集可能永远抓不到它**——**因为从来没有一个"异常时刻"**。**所以理想配置是**：**在关键服务上保持较高的常驻采样率（用于趋势分析），在长尾服务上用自适应（用于成本控制）**。

> 💡 **译注**：**把四件套分成「怎么采」和「怎么存」两组，是理解这套产品边界的关键，也解释了它们的成熟度为什么不同**。**Adaptive Metrics 和 Adaptive Logs 相对好做，因为它们是「离线分析已存的数据」**：**metrics 已经躺在 Mimir 里，你只需要跑查询统计"哪些 series 在过去 30 天没人碰过"，然后给建议**——**它不碰数据链路，只碰账单，风险低**。**而 Adaptive Traces 和 Adaptive Profiles 必须在**数据产生的那一刻**做决策**——**一个决定错了（把该留的丢了），数据就永久消失了，**没有任何补救可能**。**这个差别直接反映在产品节奏上**：**Metrics 和 Logs 早就 GA 了，Traces 刚刚 GA，Profiles 还在 private preview**——**越是靠近采集端的决策，越需要更长的验证期**。**这也给使用者一个实践上的顺序建议**：**先上 Metrics/Logs（低风险、见效快、30–50% 成本下降已在客户里验证过）**，**再考虑 Traces（需要先有良好的 trace 质量，否则尾采样会把垃圾也留下来）**，**最后才是 Profiles**。**而那个「exemptions（豁免）」功能的意义在这里就特别清楚**：**任何自动化的丢弃决策都必须有一个"手动白名单"出口**——**因为总有一些数据是"现在看起来没人用、但出事时唯一能救命"的**（**比如某个只在年度结算时才查的指标**）。**没有豁免机制，任何自适应系统都会在某次事故里被证明"省了钱但害了事"**。

*最后更新于 2025 年 10 月 8 日*

---

## 总结

**关键结论**

- 于 Adaptive Metrics 和 Adaptive Logs——用户从这两个方案里看到了相当惊人的成果，从提升生产力到把可观测性成本降低 50%（而且没有丢掉可见性）
- 例如，你可以配置规则：把某个服务所有带错误状态的 traces 全部摄入；又或者只随机抓取另一个服务 5% 的 traces
- Adaptive Logs：自动识别并移除很少使用或从未使用的低价值日志，从而降低日志量与相关成本

**行文脉络**

- Adaptive Traces：只保留最有价值的 traces
- Adaptive Profiles：既享有持续剖析的威力，又不让成本失控
- 补齐套件：Adaptive Metrics 与 Adaptive Logs
- 今天就开始用 Adaptive Telemetry

*（本段由正文结构与核心要点自动整理。）*

# 并非所有遥测都需要按高价付费

> 原文标题：Not All Telemetry Requires Premium Pricing
> 原文链接：https://victoriametrics.com/blog/not-all-telemetry-deserves-premium-pricing/
> 发布日期：2026-04-27

---


## 核心要点

- 单个单机 VictoriaMetrics 实例最多可支撑 1 亿条活跃时间序列，很适合「按信号拆分」
- 关于「盲飞」有多危险，一个好例子是 GitLab 持续 18 小时的故障
- 这意味着： - 单个单机 VictoriaMetrics 实例最多可支撑 1 亿条活跃时间序列，很适合「按信号拆分」
- 1. 规划你想如何实现混合方案：按信号拆分，还是汇聚再转发
- 一项针对 47 家使用托管 SaaS 可观测性公司的 2026 年分析指出，一旦把主机数量、写入量、保留期和产品附加模块都算进去，最初的估算都会低估总成本

## 导读

**摘要**：并非所有遥测都值得按高价付费。本文说明团队如何用混合可观测性（hybrid observability）把高价值信号——例如 SLO、告警、仪表盘和业务关键指标——留在 SaaS 工具里，同时把高体量的诊断型遥测迁移到更具成本效益的后端。我们还会拆解分离与路由遥测数据的具体做法，包括按价值拆分信号，以及先集中数据、再只转发需要高价可见性的那部分。目标是让数据可观测性与成本优化同时成立，帮助团队保住排查问题所需的监控数据，而不必让每一条指标、日志和 Trace 都流经最贵的那条管道。（全文分 7 个小节展开。）

---

软件领域的可观测性，常常被框成一道「自建 vs SaaS」的选择题：要么你自己管，要么花钱让厂商来管你的数据。

自建和 SaaS 各有各的道理，但如果认定只能二选一，就会做出糟糕的权衡：要么硬着头皮全面押注一体化 SaaS，看着账单不断膨胀；要么在本不需要自建的情况下把一切都自建起来。

可观测性不该是一道二元选择题。**混合**可观测性策略可以让你把最重要的信号留在顺手的 SaaS 里，同时用自建后端承载那些不需要流经高价位管道的高体量遥测。难点在于知道界线该画在哪里，本文正是帮你把这条线找出来。

## 2026 年如何降低可观测性成本

[一项针对 47 家使用托管 SaaS 可观测性公司的 2026 年分析](https://oneuptime.com/blog/post/2026-02-09-we-calculated-what-companies-actually-pay-for-datadog/view)指出，一旦把主机数量、写入量、保留期和产品附加模块都算进去，最初的估算都会低估总成本。

随着我们接入的系统越来越多、日志越写越啰嗦、标签越加越多，可观测性开销会一路攀升，直到与被监控基础设施本身的成本不相上下。

## 盲飞

成本失控会逼我们做艰难取舍：该少记点日志，还是缩短保留期？那些不产生收入的服务和非关键业务功能，真的还需要保留遥测吗？谁知道呢。

问题恰恰在于没人知道；在糟糕的那一天，你无法预知自己需要什么。关于「盲飞」有多危险，一个好例子是 [GitLab 持续 18 小时的故障](https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/)。GitLab 的工程师在误删主数据库之后才发现，备份系统已经静默失败很久了，而没有人注意到。当时既没有仪表盘也没有指标去跟踪备份成功率、完成时间或数据完整性——只有没人看的邮件告警。

> “虽然所有出错的 cronjob 都启用了通知，但通知是通过邮件发送的。GitLab.com 使用了 DMARC。不幸的是，cronjob 邮件并未启用 DMARC，导致收件方直接拒收。这意味着我们从未意识到备份在失败，直到为时已晚。”
>
> —— 来源：[Postmortem of database outage of January 31](https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/)

## 先给能带来收入的信号排优先级

与其纠结保留还是丢弃哪些数据，不如把遥测分成两层：决策层（decision-tier）与诊断层（diagnostic-tier）。

决策层信号直接影响客户体验或收入，例如关键用户旅程的 SLO、业务 KPI、可用性、延迟、错误预算、下单成功率、支付失败率。

> 💡 **译注**：SLO（Service Level Objective，服务级别目标）是对某个服务质量指标的内部目标值；由它派生的「错误预算」（error budget）表示在一个周期内允许「不达标」的额度，用完之后就该冻结变更、优先修稳定性。错误预算常常是连接业务与可靠性的桥梁，因此这类信号天然属于决策层。

诊断层信号用于支撑系统运行与排查，其业务影响是间接的或偶发的，对值班工程师和性能调优工作很有用。

判断一个信号属于决策层还是诊断层，可以从几个维度评估：

- 业务相关性：这个信号有多直接地映射到用户体验或收入？关键流程的 SLO/SLI 指标（下单延迟、登录错误率、API 可用性）在这一维度上排最前面，是典型的决策信号。
- 存储与处理成本：在当前定价模式下，这个信号有多贵？它带来的价值与成本是否匹配？
- 运维关键性：你是为了维持系统健康需要这个指标，还是只在深入排查时才需要？
- 受众：到底谁在看这个指标？如果产品、管理层或面向客户的团队依赖它，那就是很强的决策信号。
- 单一视图的必要性：这个信号必须出现在主 SaaS 仪表盘上，还是可以留在另一个偏工程视角的仪表盘里？

## 混合可观测性

一旦开始用决策层和诊断层来思考信号，下一步就是规划混合方案。为此我们准备一个第二套低成本、高性能的可观测性后端，例如 VictoriaMetrics Stack，这样你就能负担更长的保留期和更细的粒度，而不必为每一条指标付溢价。

VictoriaMetrics Observability Stack 为可观测性三大支柱都提供了开源归宿：

- [VictoriaMetrics](https://docs.victoriametrics.com/victoriametrics/quick-start/)：快速、低成本的时间序列数据库，用于指标。
- [VictoriaLogs](https://docs.victoriametrics.com/victorialogs/quickstart/)：快速、资源高效的日志数据库。
- [VictoriaTraces](https://docs.victoriametrics.com/victoriatraces/#quick-start)：专为存储和查询分布式追踪数据而设计的数据库。

要把这种混合模型真正落地，有两条主要路径：**按信号拆分**（Split by Signal）与**汇聚再转发**（Centralize and Forward）。下面分别来看。

下图对比这两种路径中数据的流向：

```
  两种混合落地路径
    ┌────────────────────────────────┐       ┌────────────────────────────────┐
    │ 按信号拆分                     │       │ 汇聚再转发                     │
    │ collector 层分流               │       │ 全部写入自建栈                 │
    │ 决策信号 ──▶ SaaS              │       │ 自建栈 ──▶ 转发决策信号        │
    │ 诊断信号 ──▶ 自建栈            │       │           到 SaaS              │
    └────────────────────────────────┘       └────────────────────────────────┘

  共同点：决策层留在 SaaS，诊断层下沉到自建后端，
  差别在于「分流发生在哪里」以及切换信号的代价。
```

### 按信号拆分

在「按信号拆分」策略中，我们在 collector 层就把信号的目的地分开。每个 exporter、agent 或 collector 把决策信号发往 SaaS，其余的发往 VictoriaMetrics Observability Stack，并通过路由规则把各类信号送到各自指定的后端。

「按信号拆分」会把遥测送到两个目的地之一：你的 SaaS 供应商，或开源的 VictoriaMetrics Stack。

「按信号拆分」可以分步实施，从小规模开始，按需把诊断指标一批批切过去。这是体验「自建可观测性平台是什么感觉」的好办法。

这种方法另一面是：在两个后端之间切换信号并不像扳一下开关那样简单，通常要改多处配置。另一点要考虑的是，此时我们有了两套独立的仪表盘，必须记住每个系统在哪里，跨系统关联事件会变得更难。

### 汇聚再转发

在这种做法中，先把所有信号集中到 VictoriaMetrics Observability Stack，然后只把决策层指标转发给选定的 SaaS 供应商。

「汇聚再转发」让你对可观测性有更强的控制力，但搭建成本也更高。

「汇聚再转发」前期需要更多投入。可以参考 [Samor Isa 的分步指南](https://medium.com/@isasamor/optimizing-datadog-costs-with-victoriametrics-a-practical-step-by-step-guide-c984d32c7423)。一旦跑起来，它会带来很多好处：

- 数据副本：最重要的数据被复制了一份，你在 SaaS 供应商和 VictoriaMetrics 存储里都能找到它。
- 切换容易：把一个信号提升到决策层，只需把它加进转发指标列表；把信号迁入迁出 SaaS 也变得轻而易举。
- 集中化：完整数据集放在 VictoriaMetrics 里。所有东西都在一处，做关联和根因分析要容易得多。

## 用 VictoriaMetrics 自建你的数据

要开始使用 VictoriaMetrics Observability Stack，这里有一份高层面的分步指南：

1. 规划你想如何实现混合方案：按信号拆分，还是汇聚再转发。评估两种策略的利弊。
2. 估算数据所需的容量。VictoriaMetrics 的每个组件都同时提供开源的单机版和集群版。这意味着：
   - 单个单机 VictoriaMetrics 实例[最多可支撑 1 亿条活跃时间序列](https://docs.victoriametrics.com/victoriametrics/faq/#what-are-scalability-limits-of-victoriametrics)，很适合「按信号拆分」。
   - 如果需要更多，例如用于「汇聚再转发」方案，可以用集群版横向扩展。
   - 更多细节可参阅[容量规划页面](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#capacity-planning)。
3. 安装你需要的 VictoriaMetrics Observability Stack 组件：
   - 指标：[VictoriaMetrics](https://docs.victoriametrics.com/victoriametrics/quick-start/#how-to-install)
   - 日志：[VictoriaLogs](https://docs.victoriametrics.com/victorialogs/quickstart/)
   - Trace：[VictoriaTraces](https://docs.victoriametrics.com/victoriatraces/#quick-start)
   - 使用我们的[指南](https://docs.victoriametrics.com/guides/)来搭建你的可观测性栈。
4. 规划如何写入数据：我们为所有标准 collector 都提供了集成和写入方式。例如，你可以[在 Prometheus 中配置 remote_write](https://docs.victoriametrics.com/victoriametrics/integrations/prometheus/) 把指标转发到 VictoriaMetrics，甚至可以直接[接入你的 SaaS agent](https://docs.victoriametrics.com/victoriametrics/integrations/datadog/#sending-metrics-to-victoriametrics)。
5. 安装一个 agent：在许多分布式场景下，agent 是把信号抓取并转发到 VictoriaMetrics 后端的最简方式。例如 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 可以替代 Prometheus 的抓取能力，[vlagent](https://docs.victoriametrics.com/victorialogs/vlagent/) 可以高效处理并转发日志。
6. 安装 Grafana：你可以用 [Grafana](https://docs.victoriametrics.com/victoriametrics/integrations/grafana/#victoriametrics-datasource) 构建或导入信息丰富的仪表盘。VictoriaMetrics 提供了若干[开箱即用的仪表盘](https://grafana.com/orgs/victoriametrics/dashboards)，帮助你快速上手。

你随时可以在[文档站](https://docs.victoriametrics.com)、[社区 Slack](https://slack.victoriametrics.com/) 或 [Telegram](https://t.me/VictoriaMetrics_en) 获得帮助。欢迎联系我们，我们很乐意帮忙。

## 结论

目标不是把你顺手的工具拆掉换掉，而是让它专注于真正重要的事，把其余重量交给一个精简的后端来扛。考虑到 SaaS 可观测性平台有多贵，混合方案是在不牺牲有价值数据的前提下控制成本的好办法。

## 常见问题

### 什么是混合可观测性？

混合可观测性是一种把 SaaS 可观测性工具与自建或更低成本后端结合起来的方法。团队不必把每条指标、日志和 Trace 都送到高价位平台，而是把高价值信号留在 SaaS 仪表盘里，把高体量的诊断型遥测存到更具成本效益的系统中。这样既能保住可见性，又能减少不必要的可观测性支出。

### 团队如何在不丢失重要遥测的前提下降低可观测性成本？

团队可以把遥测分成决策层和诊断层数据来降低成本。决策层信号——例如 SLO、可用性、延迟、支付失败率和管理层仪表盘——有理由保留高价 SaaS 可见性。诊断层遥测——例如主要用于排障的细粒度指标、详尽日志和 Trace——通常可以更便宜地存在自建后端里。

### 兼顾成本优化的数据可观测性是怎么运作的？

兼顾成本优化的数据可观测性，意味着监控真正重要的系统与信号，同时对数据存在哪里、保留多久保持自觉。团队不必把所有遥测都视为同等价值，而是可以依据业务相关性、运维关键性、存储成本和受众来评估数据。这样既能让重要信号保持高可见性，又能削减低优先级、高体量数据的开销。

### 平台如何降低可观测性中的数据管道成本？

平台通过按价值过滤、路由和存储遥测来降低可观测性数据管道成本。例如，关键的 SLO 与告警指标可以转发到 SaaS 平台，而细粒度的诊断数据可以送到自建可观测性后端。这减少了流经昂贵管道的数据量，也让团队对写入量、保留期和存储成本有更强的控制力。

### 哪些遥测应留在 SaaS 可观测性平台里？

直接影响客户体验、收入或业务关键运营的遥测，通常是留在 SaaS 可观测性的最有力候选。这类数据可能包括 SLO、SLI、可用性、延迟、错误预算、下单成功率、登录失败率和支付问题。这些信号往往需要在工程、产品、管理层和支持团队之间共享可见。

> 💡 **译注**：「single pane of glass」（单一视图/统一面板）是运维领域的惯用说法，指把多套系统的状态汇总到同一个界面观察。文中把它列为评估维度，是因为并非所有信号都值得占用 SaaS 面板的位置——有些信号留在偏工程侧的独立仪表盘里反而更合适。

### 哪些遥测可以迁到自建的可观测性后端？

高体量的诊断型遥测通常可以迁到自建的可观测性后端。这包括细粒度指标、详尽日志、分布式 Trace，以及用于排障或性能调查的偏工程侧数据。这些数据依然有价值，但如果主要只在调试期间使用，它未必需要留在高价位 SaaS 管道里。

### 混合可观测性一定比全自建或全 SaaS 更好吗？

当团队既想要 SaaS 的便利、又不愿为每一份遥测支付溢价时，混合可观测性会更合适。全 SaaS 可观测性随着数据量增长可能变得很贵，而全自建可观测性对某些团队来说运维负担太重。混合模型让团队在价值最高的地方使用 SaaS，在规模与成本控制最关键的地方使用自建存储。

### VictoriaMetrics 如何支持混合可观测性？

VictoriaMetrics 为高体量指标、日志和 Trace 提供低成本后端，从而支持混合可观测性。团队可以用 VictoriaMetrics、VictoriaLogs 和 VictoriaTraces 存储诊断型遥测，同时继续把选定的决策层信号转发到 SaaS 可观测性平台。这样团队就能在降低遥测成本的同时，不放弃重要的可见性。

---

## 总结

**关键结论**

- 单个单机 VictoriaMetrics 实例最多可支撑 1 亿条活跃时间序列，很适合「按信号拆分」
- 关于「盲飞」有多危险，一个好例子是 GitLab 持续 18 小时的故障
- 这意味着： - 单个单机 VictoriaMetrics 实例最多可支撑 1 亿条活跃时间序列，很适合「按信号拆分」

**行文脉络**

- 2026 年如何降低可观测性成本
- 盲飞
- 先给能带来收入的信号排优先级
- 混合可观测性
- 用 VictoriaMetrics 自建你的数据
- 结论
- 常见问题

*（本段由正文结构与核心要点自动整理。）*

# 企业为什么选择 Adaptive Metrics，以及它们如何省下时间与（大量）金钱

> 原文标题：Why companies choose Adaptive Metrics and how they save time and (a lot of) money
> 原文链接：https://grafana.com/blog/why-companies-choose-adaptive-metrics-and-how-they-save-time-and-a-lot-of-money/
> 发布日期：2024-08-13

---


## 核心要点

- Adaptive Metrics 已为 1200 多个组织平均降低 35% 的指标成本
- 拥有高达 7500 万条活跃序列的 SailPoint，需要在不破坏开发者体验的前提下降低指标量
- 幸运的是，这家身份安全公司用 Adaptive Metrics 做到了——把指标量减少了 33%
- 他们用 Adaptive Metrics 通过聚合回退到更简洁的指标，把 Grafana Cloud Metrics 的支出降低了 50%
- 有 1400 个 stack 在执行聚合，总计 3.5 亿条被聚合的时间序列，成果实实在在、影响显著，并能直接改善你的盈亏

## 导读

直接说重点：大规模管理指标量很难。事实上，当我们在今年的 [Grafana Labs 可观测性调查](https://grafana.com/observability-survey/?pg=blog&plcmt=body-txt#whats-next-addressing-gaps-and-driving-innovation)中询问开源可观测性社区最关心的问题时，排名前四的回答——成本、复杂性、基数（cardinality）与信噪比——都可以追溯到遥测数据的指数级增长。（全文分 4 个小节展开。）

---

为了帮助缓解这些问题，我们构建了 [Adaptive Metrics](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，这是 Grafana Cloud 中的一项功能，通过把未被使用与部分使用的指标聚合为基数更低的版本来帮助削减成本。

Adaptive Metrics 已为 **1200 多个组织平均降低 35% 的指标成本**。有 1400 个 stack 在执行聚合，总计 3.5 亿条被聚合的时间序列，成果实实在在、影响显著，并能直接改善你的盈亏。

但对最成功的可观测性团队而言，这些节省并不是终点——而只是起点。本篇博文中，我们将展示四家 Grafana Cloud 客户如何借助 Adaptive Metrics 及其带来的节省来：

- 改进并进一步投资他们的可观测性栈
- 更专注于有助于驱动业务价值的领域
- 帮助开发者更快、更有效地行动
- 以更主动的方式做事故管理

## 把节省投入到改进可观测性洞察

拥有高达 7500 万条活跃序列的 SailPoint，需要在不破坏开发者体验的前提下降低指标量。幸运的是，这家身份安全公司用 Adaptive Metrics 做到了——**把指标量减少了 33%**。

「Adaptive Metrics 最棒的地方在于……它确切地告诉我我在找什么。如果我想看那些没人使用的指标，这个工具给我的信息比我亲自去挖要快得多，」SailPoint 的 DevOps 工程师 Lydia Clarke 说。

但 SailPoint 并没有只把节省视为减少支出的手段。相反，他们把钱用于更深入地投资可观测性，采用更多 Grafana Cloud 能力并增强整体监控能力。

除了用 Grafana 做可视化、用 Grafana Cloud Metrics 做存储与管理，SailPoint 还希望把技术栈扩展到包含 Grafana Cloud Frontend Observability，以实现真实用户监控。

「我们正处在可观测性旅程的中途，但与 Grafana Labs 的关系才刚开始，」可观测性团队负责人 Omar Lopez 说。「我们在越来越多地探索 Grafana Cloud 中的功能与服务。就像小孩进了糖果店——我们什么都想看。」

*进一步了解*[*SailPoint 对高价值指标的优先排序*](https://grafana.com/success/sailpoint/?pg=blog&plcmt=body-txt)*如何转化为对更广、更完整的可观测性栈的投资。*

## 把时间与精力花在能驱动价值的领域

当你理解了哪些指标对运营至关重要，你就更有条件分配资源。Grafana Cloud 提供关于指标使用的清晰洞察，帮你区分驱动业务决策的高价值指标与抬高成本却不带来显著价值的低价值指标。

这在理论上很合理，但在现实中可能引发不少顾虑。例如，当可观测性团队提出去掉未使用指标的想法时，整合式医疗运营平台提供方 TeleTracking 的工程师们一度持怀疑态度。他们担心删除或聚合指标可能破坏关键服务，或在可观测性上留下盲区。但当他们看到 Adaptive Metrics 推荐结果的实际效果后，这些担忧很快消散。

「起初有些工程师对这个想法有抵触，但一旦他们开始使用关键标签、搭起仪表盘并轻松编写告警，就很快看到了价值，」TeleTracking 生产力工程软件工程总监 Oren Lion 说。他们用 Adaptive Metrics 通过聚合回退到更简洁的指标，**把 Grafana Cloud Metrics 的支出降低了 50%**。

这些节省在帮助 TeleTracking 高效增长、同时不让指标与成本爆炸方面发挥了关键作用。

「我们不再只是维持运转和救火，」Lion 说。「今天我们更主动，在寻找支持业务的新方式，帮我们的开发者更轻松、更快、更好完成工作。」

*进一步了解*[*TeleTracking 如何用 Grafana Cloud 构建更好的可观测性平台*](https://grafana.com/blog/2024/01/26/inside-teletrackings-journey-to-build-a-better-observability-platform-with-grafana-cloud?pg=why-companies-choose-adaptive-metrics-and-how-they-save-time-and-a-lot-of-money&plcmt=in-text)*。*

## 赋能工程师做出更明智、更快速的决策

Dell Technologies 曾因其传统可观测性工具面临显著挑战，导致告警疲劳并给基础设施带来负担。迁移到 Grafana Cloud 后，他们借助 Adaptive Metrics 处理其 SNMP 数据。

「Adaptive Metrics 会把那些你从不查看、没有告警、也没有相关仪表盘的指标拿出来，然后说：『你为什么要发这些给我们？你根本不用。省点钱吧。』于是我们就照做了，」Dell Technologies 的技术人员级 SRE Brian Murphy 说。

Dell 的 SRE 编写规则停止发送未使用的指标，带来了可观的节省，同时也提升了工程师的效率。他们不再关注那些对自己无用的指标，而能聚焦于*真正有用*的指标，这改善了他们的决策流程与整体生产力。

「对工程侧来说这也很棒，因为你不用去看那些没用的垃圾。如果我们能把它去掉、藏起来、甚至根本不用看它，那工作起来就好得多、轻松得多，」Murphy 说。

*观看 Murphy 在*[*ObservabilityCon on the Road 的演讲*](https://www.youtube.com/watch?v=Wz2a4hxt2c4)*，进一步了解 Dell 如何借助 Grafana Cloud 聚焦更高优先级的领域。*

## 自动剔除噪音，专注事故响应

对运营 API 优先视频平台的 Mux 来说，管理自建可观测性栈的负担意味着工程师大部分时间都花在响应告警、维持一切运转上。

「Grafana Cloud 大概每年为我们省下数百个工程小时。我们的平台工程师不必再管理这套栈，产品工程师也不必在多个可观测性工具之间来回折腾，而这过去确实严重拖慢了我们的响应时间，」Mux 工程副总裁 Ryan Grothouse 说。

迁移到 Grafana Cloud 后，**他们把指标量降低了 60%**，并把指标保留时间从 14 天扩展到 13 个月。这帮助 Mux 减少噪音、改善长期分析，并以更主动的方式做事故管理。

此外，他们正依赖 Adaptive Metrics 的自动化能力来持续识别新的改进空间。

「Adaptive Metrics 是个了不起的特性。它不仅每年为我们省下数十万美元，还成为一个强制函数，促使我们仔细审视指标，寻找更多减少时间序列、改善基数的机会。」

—— Kyle Weaver，Mux 高级软件工程师

*进一步了解*[*Mux 如何用 Grafana Cloud 与 Adaptive Metrics*](https://grafana.com/blog/2024/07/22/how-mux-cut-metrics-volume-by-60-increased-retention-times-and-improved-developer-productivity-with-grafana-cloud/?pg=why-companies-choose-adaptive-metrics-and-how-they-save-time-and-a-lot-of-money&plcmt=in-text)*改善事故响应与生产力。*

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、追踪、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

下图示意 Adaptive Metrics 的核心机制与四个客户的不同收获：

```
  ┌──────────────────────────────────────────────────────────────┐
  │ 原始指标（高基数）                                           │
  │  series: env=prod, pod=abc123, instance=10.0.0.1,...         │
  │          × 数十万 ~ 数千万                                   │
  └───────────────────────────┬──────────────────────────────────┘
                              │
                  ┌───────────▼────────────┐
                  │ Adaptive Metrics       │
                  │  识别「未使用 / 部分   │
                  │  使用」的指标与标签    │
                  └───────────┬────────────┘
                              │ 聚合（aggregation）
                              ▼
  ┌──────────────────────────────────────────────────────────────┐
  │ 低基数的聚合版本                                             │
  │  `__name__` 保留 + 去掉高基数标签，按需汇总                  │
  │  原始序列仍保留（未使用部分）→ 查询可按需回到细粒度          │
  └───────────────────────────┬──────────────────────────────────┘
                              ▼
                  ┌────────────────────────┐
                  │ 平均 −35% 指标成本     │
                  │ 1200+ 组织 · 1400 stack│
                  │ 3.5 亿条聚合序列       │
                  └───────────┬────────────┘
                              │
     ┌───────────────┬────────┴────────┬────────────────┐
     ▼               ▼                 ▼                ▼
 ┌─────────┐   ┌──────────┐    ┌───────────┐   ┌────────────┐
 │SailPoint│   │TeleTracking│  │Dell       │   │Mux         │
 │ −33%    │   │ −50%     │    │ SNMP 数据 │   │ −60%       │
 │ 7500万  │   │ 工程师由  │    │ 停发无用  │   │ 保留期     │
 │ 序列    │   │ 怀疑转认可│    │ 指标      │   │ 14天→13月  │
 └────┬────┘   └────┬─────┘    └─────┬─────┘   └──────┬─────┘
      │             │                │                │
      ▼             ▼                ▼                ▼
   再投资       省下时间         决策更快         事故响应
   新能力       做有价值的事     更少噪音         更主动
```

> 💡 **译注**：注意 Adaptive Metrics 的关键机制是**聚合而非删除**——原文反复用 "aggregate … into lower cardinality versions" 而不是 "delete"。这一点差别很实际：聚合后原始细粒度序列仍可回溯查询，只是日常不再为全部高基数组合付费，所以 TeleTracking 工程师担心的「盲区」并不成立。另外值得留意 Mux 的数字组合：指标量 −60%、保留期 14 天 → 13 个月、成本大致持平——这说明降基数省下的额度被**换成了更长的保留时间**，而不是单纯砍账单。这也是判断一个降本方案是否健康的好视角：省下的钱去了哪里。

---

## 总结

**关键结论**

- Adaptive Metrics 已为 1200 多个组织平均降低 35% 的指标成本
- 拥有高达 7500 万条活跃序列的 SailPoint，需要在不破坏开发者体验的前提下降低指标量
- 幸运的是，这家身份安全公司用 Adaptive Metrics 做到了——把指标量减少了 33%

**行文脉络**

- 把节省投入到改进可观测性洞察
- 把时间与精力花在能驱动价值的领域
- 赋能工程师做出更明智、更快速的决策
- 自动剔除噪音，专注事故响应

*（本段由正文结构与核心要点自动整理。）*

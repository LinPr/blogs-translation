# 在 Grafana Cloud 中管理 Prometheus 基数：Adaptive Metrics 常见问题解答

> 原文标题：Managing Prometheus cardinality in Grafana Cloud: Adaptive Metrics FAQ
> 原文链接：https://grafana.com/blog/managing-prometheus-cardinality-in-grafana-cloud-adaptive-metrics-faq/
> 发布日期：2023-08-08

---


## 核心要点

- 答：目前，建议完全基于过去 30 天来自仪表盘、告警规则、记录规则与查询日志的数据——这些通常已足以判断哪些在用、哪些没在用
- 建议依据的是该指标在过去 30 天内是否被查询过，或被用于告警规则、记录规则或仪表盘
- 答：未使用指标是指既没有被任何告警规则、记录规则或任何仪表盘使用，并且在过去 30 天内也从未被查询过的指标
- 今年五月，我们发布了 Adaptive Metrics——Grafana Cloud 中的一项新功能，让你能降低 Prometheus 指标的基数，以及指标的整体容量与成本
- Adaptive Metrics 开发团队也在考虑近期加入一种内建的自动应用建议的方式

## 导读

如今可观测性领域[最热门的话题之一](https://grafana.com/observability-survey-2023/?pg=blog&plcmt=body-txt#introduction)，是围绕「如何从 agent、collector、scraper 之类不断采集的、持续膨胀的数据里获得更多价值」这个问题展开的。今年五月，我们[发布了 Adaptive Metrics](https://grafana.com/blog/2023/05/09/adaptive-metrics-grafana-cloud-announcement/?pg=blog&plcmt=body-txt)——[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中的一项新功能，让你能降低 Prometheus 指标的基数，以及指标的整体容量与成本。

---

在最近那场网络研讨会「[Grafana Cloud Adaptive Metrics：降低 Prometheus 高基数指标](https://grafana.com/go/webinar/prometheus-cost-optimization-with-grafana-cloud-adaptive-metrics/?pg=blog&plcmt=body-txt)」上，我们现场演示了 [Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=blog&plcmt=body-txt) 如何工作，以及你如何大幅缩减指标的存储足迹、省下可观测性数据成本。在研讨会期间（现已可点播观看），我们的用户还提出了许多关于[基数](https://grafana.com/blog/2022/02/15/what-are-cardinality-spikes-and-why-do-they-matter/?pg=blog&plcmt=body-txt)问题的有趣且常见的问题。在本文中，我们想分享其中一些关于用 Adaptive Metrics 扩缩与管理指标的问题（与答案）。

**问：用 Adaptive Metrics 能扩展到数百万个指标吗？**

答：可以。我们在内部集群上测试过 Adaptive Metrics，那个集群[运行的规模](https://grafana.com/blog/2022/05/24/scaling-grafana-mimir-to-500-million-active-series-on-customer-infrastructure-with-grafana-enterprise-metrics/?pg=blog&plcmt=body-txt)是数千万个指标。我们还有越来越多的 Grafana Cloud 用户拥有数百万个指标、其中数百万个正被聚合，而这一切对他们的运营毫无影响。

**问：指标聚合的建议可以自动应用吗？**

答：确实有一些用户用我们的 [API](https://grafana.com/docs/grafana-cloud/data-configuration/metrics/manage-metrics-costs-via-adaptive-metrics/?pg=blog&plcmt=body-txt#use-the-adaptive-metrics-cli) 做了自己的自动化：每天拉取建议并应用。Adaptive Metrics 开发团队也在考虑近期加入一种内建的自动应用建议的方式。目前，用户可以下载推荐的聚合，然后通过 [API 或 CLI](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/metrics/manage-metrics-costs-via-adaptive-metrics/?pg=blog&plcmt=body-txt#adaptive-metrics-api) 应用它们。

**问：Adaptive Metrics 用了某种机器学习吗？**

答：目前，建议完全基于过去 30 天来自仪表盘、告警规则、记录规则与查询日志的数据——这些通常已足以判断哪些在用、哪些没在用。我们考虑过用机器学习来获得更准确的建议，未来也会继续探索 AI/ML 的潜在应用。

**问：对 Prometheus 指标做聚合，不是天然违背可观测性的基本原则吗？如果我们一开始就不知道自己要找什么，怎么能降低指标分辨率、从而降低指标的可观测性呢？**

答：这全是取舍问题！在理想场景下，我们会从所有角度、对系统的每个方面都有深度可见性——而且预算无限。

有一点是确定的：对指标数据做聚合时，方法必须持续适应你数据的形态以及它被使用的方式。这就是为什么我们的建议引擎每天跑一次，给出的建议会随着你的数据演进、随着数据访问模式变化而持续演化。另一个要点是：聚合可以很容易地被取消应用；往后，只要出现回答某些问题的需要，你都能拿到相关数据里的那些指标。

整个建议生成与应用的闭环如下：

```
  ┌─────────────────── 过去 30 天的「使用证据」 ────────────────────┐
  │                                                                 │
  │   Grafana 仪表盘        告警规则 / 记录规则       查询日志      │
  │   （面板里的 PromQL）   （后台持续求值）         （ad-hoc 查询） │
  └──────────┬────────────────────┬─────────────────────┬───────────┘
             │                    │                     │
             └────────────────────┼─────────────────────┘
                                  ▼
                     ┌──────────────────────────┐
                     │  建议引擎（每天跑一次）  │
                     │  未被引用的 metric+label │
                     │  → 生成聚合建议          │
                     └────────────┬─────────────┘
                                  │ 建议（不自动应用）
                 ┌────────────────┴────────────────┐
                 ▼                                 ▼
      ┌────────────────────┐           ┌────────────────────┐
      │ 人工在 UI 审阅应用 │           │ API / CLI 自动化   │
      └─────────┬──────────┘           └─────────┬──────────┘
                └───────────────┬─────────────────┘
                                ▼
                 ┌──────────────────────────────┐
                 │ 后续写入按聚合规则改写标签   │
                 │ 活跃序列数下降 → 成本下降    │
                 └──────────────────────────────┘

  可逆：聚合可以「取消应用」，原有查询需求出现时仍可恢复。
```

**问：支持哪些部署模型？**

答：Adaptive Metrics 在所有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 层级中可用，包括我们慷慨的[永久免费层级](https://grafana.com/blog/2023/08/01/grafana-cloud-free-actual-stories-about-our-actually-useful-hosted-free-tier/?pg=blog&plcmt=body-txt)。

**问：「未使用指标」的定义是什么？**

答：未使用指标是指既没有被任何告警规则、记录规则或任何仪表盘使用，并且在过去 30 天内也从未被查询过的指标。更多信息请参考我们[最近关于基数管理仪表盘的博文](https://grafana.com/blog/2023/05/17/identify-unused-costly-metrics-with-cardinality-management-dashboards-in-grafana-cloud/?pg=blog&plcmt=body-txt)以及[建议功能文档](https://grafana.com/docs/grafana-cloud/data-configuration/metrics/manage-metrics-costs-via-adaptive-metrics/?pg=blog&plcmt=body-txt#recommendations-service)。

**问：有没有什么防护措施，能避免聚合把某些仪表盘弄坏？**

答：建议引擎的工作方式是分析 Grafana 中的所有仪表盘，所以我们能确知：如果某条建议被给出，它不会破坏任何仪表盘、也不会破坏过去 30 天内跑过的任何查询。

**问：用 Grafana OSS 或 Prometheus 有没有更简单的办法来降低基数带来的成本？**

答：Adaptive Metrics 分析的是远程写入 Grafana Cloud 的数据，所以它不适用于你在本地自行运维、用 Grafana 可视化的任何时序数据库。对于那些开源后端，社区还提供了其他选项。例如 Prometheus 在 UI 里自带一个 TSDB [status 页面](https://prometheus.demo.do.prometheus.io/tsdb-status)，帮助你识别高基数指标与标签；Grafana [Mimir](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=blog&plcmt=body-txt) 也提供了一些[端点](https://grafana.com/docs/mimir/latest/references/http-api/?pg=blog&plcmt=body-txt#label-values-cardinality)，可以识别取值数量很多的标签。

> 💡 **译注**：这里说的「analyzing data that is remotely written into Grafana Cloud」是一条重要的能力边界，值得展开：
>
> | 你的部署方式 | Adaptive Metrics 是否可用 | 原因 |
> |-------------|--------------------------|------|
> | 数据 remote_write 进 Grafana Cloud | ✅ 可用 | 聚合发生在**摄入侧**，Grafana Cloud 能在写入时改写标签 |
> | 自建 Prometheus / Mimir / VictoriaMetrics | ❌ 不可用 | 数据不经过 Grafana Cloud，改写无从发生 |
> | Grafana 只是查询自建后端 | ❌ 不可用 | 同上，Grafana 只是读的一侧 |
>
> 也就是说，它解决的是**写入链路**上的问题，而不是查询侧的问题。这也解释了后面的问答里为什么「建议不会弄坏仪表盘」——因为它已经把过去 30 天的所有查询日志都读了一遍，知道哪些 `metric + label` 组合被引用过。
>
> 至于自建方案，文中的两条线索对应两种粒度：
>
> ```
>   自建场景的排查路径
>
>   ┌───────────────────────────────────────────────────────────┐
>   │ Prometheus TSDB status 页面                               │
>   │   → 全局视角：哪些指标 / 标签系列数最多                   │
>   │   → 适合「先找出最大的几个罪魁祸首」                      │
>   └───────────────────────────────────────────────────────────┘
>   ┌───────────────────────────────────────────────────────────┐
>   │ Mimir 的 label values cardinality 端点                    │
>   │   → 单标签视角：某个 label 有多少个不同取值               │
>   │   → 适合「确认某个 label 是不是基数炸弹」                 │
>   └───────────────────────────────────────────────────────────┘
>
>   两者都不能替你做决策：知道 user_id 有 200 万个取值之后，
>   仍然要人来判断「这个词条到底有没有用」——这正是云上
>   版本用「30 天查询日志」想要自动化的那一步。
> ```

**问：仪表盘需要被查询过才算指标被使用，还是只要仪表盘里存在就算？**

答：某个「指标 + 标签」组合在仪表盘里存在，就足以算作被使用，不会被聚合。

**问：我们能不能标记某些指标必须保留——因为我们知道自己每季度会用一次——让 Adaptive Metrics 算法在分析时跳过它们？**

答：我们目前还不能收藏（bookmark）指标以保留。建议依据的是该指标在过去 30 天内是否被查询过，或被用于告警规则、记录规则或仪表盘。不过这是一个有意思的功能请求，可能是路线图上的候选项。由于建议不会自动应用，在这种情况下，你只要选择不应用那条建议、保留这些特定指标的原始分辨率即可。

**问：给出建议有最低阈值吗？**

答：有几位用户提出过希望能控制「何时给出建议」的敏感度。虽然目前我们做不到，但可能会在后续路线图中考虑纳入这项功能。

Grafana Labs 团队很高兴能帮助社区实现指标成本节省，也非常希望你能亲自试一试。想上手，请[注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个免费的 Grafana Cloud 账户。如果你已经是 Grafana Cloud 用户，请查看 [Adaptive Metrics 文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/metrics/manage-metrics-costs-via-adaptive-metrics/?pg=blog&plcmt=body-txt)，了解如何应用建议、并从今天开始改善你的指标成本。

---

## 总结

**关键结论**

- 答：目前，建议完全基于过去 30 天来自仪表盘、告警规则、记录规则与查询日志的数据——这些通常已足以判断哪些在用、哪些没在用
- 建议依据的是该指标在过去 30 天内是否被查询过，或被用于告警规则、记录规则或仪表盘
- 答：未使用指标是指既没有被任何告警规则、记录规则或任何仪表盘使用，并且在过去 30 天内也从未被查询过的指标

*（本段由正文结构与核心要点自动整理。）*

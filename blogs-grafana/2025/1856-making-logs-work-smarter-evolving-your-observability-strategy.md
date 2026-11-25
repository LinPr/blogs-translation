# 让日志更聪明地工作：演进你的可观测性策略

> 原文标题：Making logs work smarter: Evolving your observability strategy
> 原文链接：https://grafana.com/blog/making-logs-work-smarter-evolving-your-observability-strategy/
> 发布日期：2025-10-20

---


## 核心要点

- 直接抓取 metrics：给你的应用插桩，让它把 metrics 直接发到 metrics 后端。这避免了解析日志的开销，给你更快、更可靠的洞察
- 下图示意 Loki 的索引思路，以及 label 设计如何决定查询代价
- 优化日志查询：基于已索引的 label 做过滤，收窄时间范围，让查询保持高效并留在公平使用限额之内
- 当你开始搭一套可观测性栈时，先去拿 logs 是很自然的事
- 它熟悉、容易产生，而且往往已经是开发者工作流的一部分

## 导读

当你开始搭一套可观测性栈时，先去拿 logs 是很自然的事。它熟悉、容易产生，而且往往已经是开发者工作流的一部分。把 logs 送到一个集中化系统里也感觉像是个快速见效的胜利——加个日志收发器，瞧，你的应用就可观测了。（全文分 3 个小节展开。）

---

有时甚至更简单：logs 已经在那儿了，是从工作负载的 stdout 流里自动收集的（比如使用 [Grafana Kubernetes Monitoring Helm chart](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/configuration/helm-chart-config/helm-chart/?pg=blog&plcmt=body-txt) 时）。相比之下，metrics 可能需要额外一步，比如给你的工作负载加上注解。

但一个轻松的开始，很容易迅速变成规模化难题：成本上升、查询变慢。本文会深入讨论在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中采用「logs 优先」思路会遇到的一些挑战，以及如何优化你的栈来避开那些典型陷阱。

## Loki 如何使用索引

在继续之前，先把一件事说清楚：我们很爱 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)，这个驱动 Grafana Logs 的开源日志聚合系统。因为 Loki 只对特定 label 建索引，它能极其高效地摄入口志和查询日志，同时在性能上做优化。

本文讨论的挑战适用于许多不同的日志工具，而且作为我们「大帐篷（big tent）」理念的一部分，你可以把一大堆日志工具都接到 Grafana 上——但本文我们聚焦 Loki，因为我们具体要看的是：如何从 Grafana Cloud 里获得最大价值。

Loki 的定向索引意味着它能优化查询、把存储成本压低。但这份效率取决于**是否正确使用 label**。过度加 label 或加错 label 会产生相反的效果：由于被查询的数据量增加而拖慢查询，从而削弱 Loki 的优势。

当查询无法通过有意义的 label 缩小结果范围时，Loki 就被迫扫描比必要更多的数据。如上所述，返回的无用数据越多，由于额外的处理开销，性能就越差，你消耗免费额度（fair use allowance）的速度也越快。

下图示意 Loki 的索引思路，以及 label 设计如何决定查询代价：

```
   写入侧                                          查询侧
   ──────                                          ──────
   日志流 ──► 解析 ──► 按 label 分组 ──► chunk 存储
                        │                       │
                        ▼                       │
                  ┌───────────┐                 │
                  │  索引     │◀────────────────┘
                  │ 只含 label│
                  │ 不含正文  │
                  └─────┬─────┘
                        │
        ┌───────────────┴────────────────┐
        ▼                                ▼
   label 设计良好                    label 设计糟糕
   ┌──────────────────────┐        ┌──────────────────────┐
   │ {job="api",          │        │ {pod="api-7f9c-",    │
   │  cluster="prod",     │        │  request_id="a8f3…"} │
   │  level="error"}      │        │                      │
   │                      │        │ 基数爆炸：每个请求一个 │
   │ 索引能把范围缩到       │        │ label 值，索引失效     │
   │ 少数几个 chunk        │        │                      │
   │        ↓             │        │        ↓             │
   │ 扫描少量 chunk        │        │ 退化为全量扫描         │
   │ 查询快、额度消耗少     │        │ 查询慢、额度消耗快     │
   └──────────────────────┘        └──────────────────────┘
```

**关键点**：**Loki 的索引只覆盖 label**，正文（log line）是不建索引的。**所以 label 是唯一能"剪枝"的手段**。**正确的 label 集合应该是一组**低基数、且你确实会用它筛选**的维度**；**而把它当"标签垃圾桶"用，就等于放弃索引。

## 有哪些常见挑战？

在 Grafana Cloud 中过度依赖 logs 做监控，会带来运维与成本上的挑战。

- **成本**：Grafana Cloud 执行公平使用（fair use）策略，允许用户每月免费查询最多为摄入日志量 **100 倍**的数据量。超过这个阈值可能导致意料之外的账单增长和额外的运维负担。当日志被**定期运行的告警规则**、**dashboard**、或**覆盖大时间范围的 Explore 查询**过度查询时，这个上限就会成为问题。

- **性能**：Loki 还会施加查询限制，比如[单次查询的最大行数](https://grafana.com/docs/loki/latest/configure/?pg=blog&plcmt=body-txt)，这可能让查询失败或让 dashboard 无法显示数据——尤其是当用户试图取回大量日志数据或长时间范围的日志时。这些限制的后果是：dashboard 变得不响应，排障变得更困难，从而削弱可观测性工作流的可靠性与可扩展性。

## 缓解措施

幸运的是，有经过验证的办法来优化你的可观测性栈。

- **直接抓取 metrics**：给你的应用插桩，让它把 metrics 直接发到 metrics 后端。这避免了解析日志的开销，给你更快、更可靠的洞察。
- **使用 recording rules**：用 recording rules 预计算频繁使用的查询，把结果存成新的 metrics。这降低查询负载，让 dashboard 更快。（想了解更多，看[我们的文档](https://grafana.com/docs/loki/latest/query/bp-query/?pg=blog&plcmt=body-txt)或[这篇博客](https://grafana.com/blog/2023/01/10/watch-5-tips-for-improving-grafana-loki-query-performance/?pg=making-logs-work-smarter-evolving-your-observability-strategy&plcmt=in-text)。）
- **优化日志查询**：基于已索引的 label 做过滤，收窄时间范围，让查询保持高效并留在公平使用限额之内。

在 Grafana Cloud 里，还有一个 [Loki query fair usage dashboard](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/analyze-costs/reduce-costs/logs-costs/control-query-usage-costs/?pg=blog&plcmt=body-txt#determine-the-source-of-query) 可以用，帮你深入排查公平使用违规的根因。除了这个 fair use dashboard，[billing dashboard](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/analyze-costs/reduce-costs/logs-costs/control-query-usage-costs/?pg=blog&plcmt=body-txt#how-to-view-query-usage) 在这里也能帮上忙。这些 dashboard 的好处是：它们利用随你的栈一起提供的 `grafanacloud-usage` 数据源里已有的 metrics，所以你可以基于这些 metrics 创建自定义查询、dashboard 或告警。使用量告警现在也内建在 [Cost Management and Billing app](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/usage-cost-alerts/?pg=blog&plcmt=body-txt) 里了。

> 💡 **译注**：**「100 倍摄入量的查询额度」这个 fair use 规则，是整个 logs 成本模型的核心参数，值得算清楚它意味着什么**。**假设你每天摄入 10 GB 日志，一个月约 300 GB。那么你每月免费可查的数据量是 30 TB。听起来很多，但关键在于**查询额度的计量单位是「扫描的数据量」，不是「返回的行数」**。**这意味着一次糟糕的查询可以吃掉惊人的额度**：**如果你的 Loki 一次查询需要扫描全部 300 GB（比如一个跨整月、没有 label 过滤的 `{} |= "error"`），那么一个月跑 100 次这样的查询就把额度用完了**。**而一个**每 5 分钟跑一次**的告警规则，意味着一天 288 次、一个月约 8,640 次执行**——**如果每次都要扫全量，额度在第一天就爆了**。**这就是为什么文章把"定期运行的告警规则"列在第一位**：**告警规则是唯一一种「你不看着它、它也在花钱」的查询**。**实操上有个很有用的换算**：**把「月额度」除以「月执行次数」，得到**单次查询允许的平均扫描量**。**比如上述场景：30 TB / 8,640 ≈ 3.5 GB 每次**。**如果某条告警规则单次扫描超过这个数，它就是在结构性地烧额度**——**这时要么加 label 过滤把它降到 3.5 GB 以下，要么改用 recording rule 把它变成一条 metric**。**顺带说，这也是为什么"logs 优先"在规模化时必然转向"metrics 优先"**：**metrics 的成本是**存储成本**（线性、可预测），**logs 查询的成本是**扫描量成本**（取决于查询习惯、易失控）**。**前者你花一次就明白了，后者会随着团队人数和 dashboard 数量悄悄增长**。

> 💡 **译注**：**"用 recording rules 把查询变成 metrics"这个建议，是 Loki（以及所有日志系统）里最重要、也最被低估的优化手段，值得说清它的本质**。**Recording rule 做的事是**：**在写入侧按固定周期执行一条查询，把结果作为新的时间序列写回存储**。**听起来只是"缓存"，但它带来三个质变**：**（1）成本模型从「按扫描量」变成「按存储量」**——**一条 recording rule 产出的 metric 可能只有几百个序列，存储成本几乎为零，而它替代的查询可能要扫几十 GB**；**（2）延迟从「秒级」变成「毫秒级」**——**dashboard 打开时不再需要现场聚合**；**（3）可复用性**——**一条 recording rule 可以同时服务 10 个 dashboard、5 个告警规则，而如果各自查询，就各自付费**。**还有一个很多人没意识到的收益**：**recording rule 让"日志派生的指标"能和其他 metrics 在同一个查询里关联**——**比如你可以把 `log_error_rate`（来自 Loki）和 `http_request_duration`（来自应用的 metrics）放在同一个 PromQL 表达式里算比率，这在纯日志查询里是做不到的**。**代价是什么**？**是**时效性和灵活性**：**recording rule 有固定的评估间隔（通常 1 分钟），所以它无法反映秒级突发**；**而且你只能看到你预先算好的维度，想临时加一个新 label 就得改规则**。**所以正确的分工是**：**告警和 dashboard 的"主干曲线"用 recording rule 预计算；需要临场探索、加新维度、看原始细节时才打到 Loki**。**这也呼应了文章结尾那句"以 metrics 为主，让 logs 在需要深挖时提供丰富上下文"**——**这句话的实操版本就是：把 80% 的日常查询变成 recording rule，把 Loki 留给剩下的 20% 探索性查询**。

> 💡 **译注**：**文章最后提到「日志仍然是必需的，只是不适合所有事」，并列出了三个正当场景——根因追踪、合规与取证、以及"只有日志的遗留单体"。这三个场景值得分开看，因为它们的成本逻辑完全不同**。**第一种（根因追踪）是**偶发的、低频的、高价值的**——**你一年可能只深挖几十次，每次花多少钱都无所谓，关键是能查到**。**这类查询应该**保留全量、不设保留期太短**，因为事后无法补采**。**第二种（合规取证）是**法律或监管驱动的**——**它的关键约束不是成本，而是**不可篡改性和保留期限**（**很多行业要求 1–7 年**）。**这类日志应该走**独立的、更便宜的冷存储路径**，并且和日常查询的 Loki 集群分开，避免互相影响**。**第三种（只有日志的遗留单体）最有意思**：**它是一种**技术债的可见化**——**文章给的答案是 LogQL recording rules，这是一个务实的妥协，但它也明确说明这只是"次优选择"**。**从架构角度看，这类系统的正确出路是**加一层轻量插桩**（**哪怕只是在关键路径打几个 metrics**），**而不是在日志上做越来越多的聚合**。**一个经验判断**：**如果某个服务产生的 recording rules 数量超过了它的 metrics 数量，那它就是在用日志硬凑 metrics，应该考虑补插桩了**。

---

## 总结

**关键结论**

- 直接抓取 metrics：给你的应用插桩，让它把 metrics 直接发到 metrics 后端。这避免了解析日志的开销，给你更快、更可靠的洞察
- 下图示意 Loki 的索引思路，以及 label 设计如何决定查询代价
- 优化日志查询：基于已索引的 label 做过滤，收窄时间范围，让查询保持高效并留在公平使用限额之内

**行文脉络**

- Loki 如何使用索引
- 有哪些常见挑战？
- 缓解措施

*（本段由正文结构与核心要点自动整理。）*

# VictoriaMetrics Cloud 的新容量 Tier

> 原文标题：New Capacity Tiers in VictoriaMetrics Cloud
> 原文链接：https://victoriametrics.com/blog/new-tiers-in-victoriametrics-cloud-2025/
> 发布日期：2025-11-18

---


## 核心要点

- 每个 tier 现在的资源都多得多。我们以较大倍数（3 倍，甚至 7 倍）提升了分配的内存和/或 CPU
- 如你所见，新的 Capacity Tier 结构提供了一部平滑的阶梯（以 1 个月保留期为例）
- 根据我们的经验，即使是很大的部署，这部分金额通常也低于部署总成本的 0.5%
- 因此，如果你从 50 个 node exporter 收集指标，活跃时间序列的近似数量就是 1000 \ 50 = 50,000 条序列
- 每个使用场景都大不相同，但根据我们的经验，一个负载较轻的小型 Kubernetes 集群（10 个工作节点 + 10 个应用）可能暴露约 80,000 条活跃序列

## 导读

正如在最近的 [VictoriaMetrics Cloud 2025 Q3 产品更新](https://victoriametrics.com/blog/q3-2025-whats-new-victoriametrics-cloud/)中公布的，我们一直在努力大幅改进公开的 tier 体系，我们想花些时间解释这些变化，并展示用户可以期待什么。（全文分 7 个小节展开。）

---

## VictoriaMetrics Cloud 速成课

对于还没体验过 VictoriaMetrics Cloud 的人，先简要回顾一下：VictoriaMetrics Cloud 是 VictoriaMetrics 可观测性 stack 的**托管可观测性服务**。它允许你部署并运行自己的 VictoriaMetrics stack 实例，而由我们负责管理。它提供**一个月试用期**，[注册](https://console.victoriametrics.cloud/signup)时无需提供信用卡。如果你需要帮助，我们也可以一起做一次**有引导的 Proof Of Concept**。（更多内容与申请方式见[这里](https://victoriametrics.com/products/cloud/#cloud-poc)。）

VictoriaMetrics Cloud 的[快速开始](https://docs.victoriametrics.com/victoriametrics-cloud/get-started/quickstart/)流程如下：

1. 根据你的负载选择 `Capacity Tier`
2. 根据期望的 `Retention` 选择 `Storage`
3. `Create` 部署

就这样。几秒之内，你就可以开始与常用的工具[集成](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/)。

下图示意选择 Capacity Tier 时的主要维度：

```
   负载特征                                成本控制
   ┌────────────────────────┐              ┌──────────────────────────┐
   │ Active Time Series     │              │ Capacity Tier（CPU/RAM） │
   │ Churn（新序列/24h）    │─────────────▶│ Storage（GB）            │
   │ Ingestion rate         │              │ Retention（月）          │
   │ Reading rate           │              │ Downsampling / Filters   │
   └────────────────────────┘              └──────────────────────────┘
                │                                        │
                └───────▶ 部署稳定 & 可预期账单 ◀────────┘
```

### 到底什么是 Capacity Tier？

> 💡 **译注**：Capacity Tier 不是「套餐名字」，而是一组预置的 CPU/RAM 上限 + 活跃时间序列限额的组合。VictoriaMetrics Cloud 用它把「这个部署最多能承载多少 series」变成可预算的常量，而不是事后按量计费的惊喜。

简单说，Capacity Tier 只是预定义的 VictoriaMetrics 配置，搭配不同的 CPU 与 RAM 组合。我们的团队针对不同负载对它们做[基准测试](https://victoriametrics.com/blog/benchmark-100m/)，并设置[限额](https://docs.victoriametrics.com/victoriametrics-cloud/deployments/limits/)以保证部署稳定性与 SLA。

这种方式提供了一种*Database-as-a-Service*（DBaaS）模型：用户按有意识的选择付费，避免账单在一夜之间意外上涨。如果需要更多计算资源或更长保留期，只需选择更高的 Capacity Tier 或更大的磁盘，部署会自动升级以应对更多负载。

VictoriaMetrics Cloud 的部署模型与[计费](https://docs.victoriametrics.com/victoriametrics-cloud/billing/)基于这一原则，网络成本与 AWS 价格一致，通常在每月 1 到 30 美元之间。根据我们的经验，即使是很大的部署，这部分金额通常也低于部署总成本的 0.5%。

### 示例

虽然时间序列数据库的性能参数可以非常复杂，但在选择 Capacity Tier 时最常用的参数之一是 [`Active Time Series`](https://docs.victoriametrics.com/victoriametrics/faq/#what-is-an-active-time-series)，它不过是***在过去一小时内至少收到一个样本的 metric***。

#### 监控主机

计算主机会在 CPU、内存、磁盘 IO 等度量上产生负载，而这些指标按周期被 scrape。
例如，在一台主机上部署 [node exporter](https://prometheus.io/docs/guides/node-exporter/) 会暴露每个实例约 1000 条时间序列。因此，如果你从 50 个 node exporter 收集指标，活跃时间序列的近似数量就是 1000 \* 50 = 50,000 条序列。如果你不确定需要多大的 Capacity，这个参数对规划很有帮助。

#### 监控一个小应用

每个使用场景都大不相同，但根据我们的经验，一个负载较轻的小型 Kubernetes 集群（10 个工作节点 + 10 个应用）可能暴露约 80,000 条活跃序列。

**新的 VictoriaMetrics Cloud 最小 tier 能够接受最多 50 万条每 30 秒被 scrape 的活跃时间序列**，这意味着它足以支撑 6 个这样的小型环境，或 500 个 node exporter。

## 有哪些变化？

自从 VictoriaMetrics Cloud [发布](https://victoriametrics.com/blog/managed-victoriametrics-announcement/)以来，我们从客户身上学到了很多。基于反馈、需求与适配，这段时间里我们的 tier 内部配置发生了变化。副作用是整体图景可能不再符合我们的预期，用户有时难以在 tier 之间顺利升级。我们发现，是时候结合这些年积累的知识，从零重新思考所有 tier 了。
通过这些变化，我们的主要目标是提供一套一致的 Capacity Tier，既带来用户对 VictoriaMetrics 应有的性能，又保持**一致**的定价策略，帮助用户做决策。

下面详细解释这些变化。以下仅适用于 **VictoriaMetrics 单机版** Capacity Tier，VictoriaMetrics 集群版的改动在下面说明。

### 渐进的算力阶梯

经过深入的基准测试，我们的团队制定了一系列配置，能够服务业界相关的使用场景。这一过程的主要成果，是为每个 Capacity Tier 分配一组 Compute Unit（CPU/RAM）。

我们测试所用的负载公开在[文档](https://docs.victoriametrics.com/victoriametrics-cloud/deployments/tiers-and-types/)中，并按 [`Active Time Series`](https://docs.victoriametrics.com/victoriametrics/faq/#what-is-an-active-time-series)排序。其余参数（或容量）包括 `Churn`（主要[与高基数相关](https://docs.victoriametrics.com/victoriametrics/faq/#what-is-high-churn-rate)）、`Ingestion` 与 `Reading` 速率等，帮助用户挑选最适合自身需求的配置。每个参数的详细说明，请查阅上一段分享的文档链接。

如下图所示，**现在所有 tier 都配备了显著更多的资源**。

这一过程的主要结果可以概括为：

- Capacity Tier 结构现在是**渐进的**，为更广泛的情形提供中间选项。
- tier 之间的间隔被缩小，**新增了 3、4、7.5 与 12.5 百万活跃时间序列的选项**。
- **每个 tier 现在的资源都多得多**。我们以较大倍数（3 倍，甚至 7 倍）提升了分配的内存和/或 CPU。
- 借助这些新资源，**tier 的限额被重建**，以更好地匹配新 tier 的能力。
- 监控部分新增了一个指标 **Data Read Rate**，显示每分钟扫描的数据量。它代表部署正在付出的读取努力，我们相信它能显著帮助用户理解部署负载的全貌。

### 渐进式定价

说得直白一点：从能承载 100 万活跃时间序列的 Capacity Tier，跳到能承载 200 万的，成本就应该只是翻倍。新的 Capacity Tier 遵循这一假设。下图展示了 1 个月保留期下，新旧 Capacity Tier 的价格对比：

如你所见，新的 Capacity Tier 结构提供了一部*平滑的阶梯*（以 1 个月保留期为例）。

### 存储变化

在生产环境长期运行一个真实数据库之后，你可以想象我们在优化备份策略及其运营成本方面学到了多少（有时是通过惨痛教训）。我们已经**提高了备份的数量与频率**有一段时间了，同时没有改动存储价格。伴随这些变化，**新的 Capacity Tier 提高了每 GB 存储成本**。同时，为给定期望保留期推荐磁盘大小的[计算方式](https://docs.victoriametrics.com/guides/understand-your-setup-size/#retention-perioddisk-space)也做了调整。

这一变化的主要影响，当然在配置了更高保留期与摄入速率的 tier 上更明显，而在其他情形下不太显著（参见前面 1 个月保留期的 tier 价格对比）。

无论如何，我们强烈建议用户：

- **从小处起步**，按需扩展：需要时可以随时增加存储，而只有到达保留期时才会用满整个磁盘。
- 使用 `Downsampling` 与 `Retention Filters` 来显著降低成本。如果你需要上手帮助，请查看我们的[最新公告](https://victoriametrics.com/blog/q3-2025-whats-new-victoriametrics-cloud/#debugging-tool-for-downsampling-and-retention-filters)，我们为这两个特性都加了调试工具。

### 这贵吗？

尽管我们很想说不是，但这里没有魔法。**拥有一款性能出色的软件来支撑这项服务，让我们能够做到极致的成本效益。**

我们确实建议每位用户自己做对比，尤其因为**每个平台与产品都有不同的特性与价值**，而且各家都会对公开定价应用批量折扣。因此，我们会展示几个定性的、匿名化的对比，把 VictoriaMetrics 单机部署的成本与其他厂商比较，以便理解数量级的差异。

第一个对比是面向 Prometheus 的*托管*服务（为避免复杂，不考虑查询部分，就像[这个示例](https://victoriametrics.com/blog/managed-prometheus-pricing/)那样，但请记住在 VictoriaMetrics Cloud 中查询是包含在内的）。最低用量下价差为 1.5 倍，最高用量下为 5 倍：

而如果与另一个*云*可观测性厂商对比，差异会更大（此处 VictoriaMetrics Cloud 选了 12 个月保留期，因为在最高容量 tier 上，VictoriaMetrics Cloud 单机实例受 AWS 限制为 16TB），差异约为 20 倍：

想要实际数字？

你随时可以在创建 VictoriaMetrics Cloud 部署时查看并规划真实成本：<https://console.victoriametrics.cloud/deployments/create>。

## 这些变化如何影响现有用户？

如果你已经是 VictoriaMetrics Cloud 用户，并且对当前部署满意，**你完全可以继续使用同一套配置**。无需任何改动。这些变化只对新安装的部署生效。

从旧 tier 升级到新的 Capacity Tier，可以很方便地在部署的 `Settings` 部分完成。当然，基于本文所讲的内容（尤其是新的 Compute Unit 分配），我们相信新 tier 能提供更多价值。

## VictoriaMetrics 集群版呢？

我们也认识到，在大规模场景下，每个使用场景都很特殊：有些用户读很多、写很少，有些用户产生大量告警但 churn 率很低，还有些用户只是把所有数据发过来，并希望它在偶发排查时随时可用。

当我们谈 VictoriaMetrics 集群版时，通常意味着大规模。但它**始终**意味着需要量身定制的方案。因此我们决定把 Cluster 创建选项替换为 `Create request` 表单，用户可以申请定制化部署。如前所述，我们发现一起做一次 [PoC](https://victoriametrics.com/products/cloud/#cloud-poc) 有助于通过创建 ad-hoc 的 VictoriaMetrics Cluster 部署来优化成本，只为真正需要的 Compute Unit 付费。

## 结论

重新设计的 Capacity Tier 为运行 VictoriaMetrics Cloud 提供了更可预测、更可扩展、更强大的基础。凭借更清晰的规格、更高的计算资源、更新的定价，以及对部署行为更好的可见性，用户现在能以更加平滑的方式与我们一起扩展系统。

转向定制化 Cluster 部署，确保大规模环境获得与自身确切需求匹配的配置。这些变化体现了从真实生产负载中学到的经验，也强化了我们提供快速、高效、高成本效益可观测性平台的目标。

## 下一步是什么？

我们会继续监控并调整 tier，帮助客户取得成功。随着 2026 年临近，我们正在规划一些迫不及待想分享的大事。同时，我们也在改进平台内基于 Credits 的体系，让它们可以在 VictoriaMetrics 与即将推出的 VictoriaLogs 部署之间通用。

感谢你的支持。我们很快会带来更多更新！

## 延伸阅读

- [VictoriaMetrics Cloud Tiers and Deployment Types](https://docs.victoriametrics.com/victoriametrics-cloud/deployments/tiers-and-types/)
- [What’s New in VictoriaMetrics Cloud Q3 2025?](https://victoriametrics.com/blog/q3-2025-whats-new-victoriametrics-cloud/)
- [Pricing comparison for Managed Prometheus](https://victoriametrics.com/blog/managed-prometheus-pricing/)
- [VictoriaMetrics Cloud reduces monitoring costs by 5x](https://victoriametrics.com/blog/victoriametrics-cloud-reduces-monitoring-costs-by-5x/)
- [https://victoriametrics.com/products/cloud/](https://victoriametrics.com/products/cloud/)
- [https://victoriametrics.com/products/victorialogs/](https://victoriametrics.com/products/victorialogs/)

---

## 总结

**关键结论**

- 每个 tier 现在的资源都多得多。我们以较大倍数（3 倍，甚至 7 倍）提升了分配的内存和/或 CPU
- 如你所见，新的 Capacity Tier 结构提供了一部平滑的阶梯（以 1 个月保留期为例）
- 根据我们的经验，即使是很大的部署，这部分金额通常也低于部署总成本的 0.5%

**行文脉络**

- VictoriaMetrics Cloud 速成课
- 有哪些变化？
- 这些变化如何影响现有用户？
- VictoriaMetrics 集群版呢？
- 结论
- 下一步是什么？
- 延伸阅读

*（本段由正文结构与核心要点自动整理。）*

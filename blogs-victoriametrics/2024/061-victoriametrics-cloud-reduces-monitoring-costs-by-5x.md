# VictoriaMetrics Cloud 将监控成本降低 5 倍

> 原文标题：VictoriaMetrics Cloud reduces monitoring costs by 5x
> 原文链接：https://victoriametrics.com/blog/victoriametrics-cloud-reduces-monitoring-costs-by-5x/
> 发布日期：2024-08-20

---


## 核心要点

- 早期用户的反馈证明，与市面上其他领先方案相比，VictoriaMetrics Cloud 可将监控成本显著降低最多 5 倍，从而为其他项目腾出预算
- VictoriaMetrics Cloud 完全基于云，并由 VictoriaMetrics 工程师 7×24 小时托管运维，免去了运行与维护监控基础设施的负担
- oud 正式发布——这是一个托管式监控平台，也是面向 metrics 的托管服务，让组织无需自行运维底层基础设施，就能监控并存储海量 time series 数据
- 这意味着企业不必再把宝贵的内部资源投入到学习和维护特定监控工具上，而是可以把这些团队用于产出有价值的洞察，并为 IT 运维与数字产品研发提出改进建议
- 此外，VictoriaMetrics 使用高度压缩的 time series 格式，相比其他 time-series 数据库能显著降低存储需求

## 导读

早期用户的反馈证明，与市面上其他领先方案相比，VictoriaMetrics Cloud 可将监控成本显著降低最多 5 倍，从而为其他项目腾出预算；VictoriaMetrics Cloud 完全基于云，并由 VictoriaMetrics 工程师 7×24 小时托管运维，免去了运行与维护监控基础设施的负担；oud 正式发布——这是一个托管式监控平台，也是面向 metrics 的托管服务，让组织无需自行运维底层基础设施，就能监控并存储海量 time series 数据。全文分 6 个小节展开。

---

# 开源为基、企业级功能加持：VictoriaMetrics Cloud 替你跑监控基础设施

我们很高兴宣布 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 正式发布——这是一个托管式监控平台，也是面向 metrics 的托管服务，让组织无需自行运维底层基础设施，就能监控并存储海量 time series 数据。

在几乎所有企业都依赖复杂数据运转的当下，VictoriaMetrics Cloud 把广受欢迎的开源 VictoriaMetrics（下载量已突破 7.5 亿次）的能力，与企业级功能一并交付。

VictoriaMetrics Cloud 完全基于云，并由 VictoriaMetrics 工程师 7×24 小时托管运维，免去了运行与维护监控基础设施的负担。这意味着企业不必再把宝贵的内部资源投入到学习和维护特定监控工具上，而是可以把这些团队用于产出有价值的洞察，并为 IT 运维与数字产品研发提出改进建议。

## 5 倍监控能力，而不会让预算爆表

许多组织的数据集既庞大又复杂，IT 团队用传统监控方法很难存储、处理和分析这些数据。早期用户的反馈证明，与市面上其他领先方案相比，[VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 可将监控成本显著降低最多 5 倍，从而为其他项目腾出预算。

此外，VictoriaMetrics 使用高度压缩的 time series 格式，相比其他 time-series 数据库能显著降低存储需求。这让客户能在同一套硬件上存下更多数据。VictoriaMetrics 还能以极低的 CPU 开销完成数据摄取与查询，使你能在核数更少的硬件上运行，从而进一步降低成本。

## 每秒一百万数据点？没问题

在本地（on-premises）管理 VictoriaMetrics 需要手动扩缩容，这个过程既耗时又容易出错，往往涉及增加新节点或提升资源配额。相比之下，VictoriaMetrics Cloud 通过分层升级（tiered upgrades）简化了扩缩容，带来更平滑、更可靠的扩容体验。

## 适用于各种规模

客户可以根据自身需求选择 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 的档位，从适合小型部署的入门套餐，到面向超大数据集的高配选项。对于已经深度使用 Grafana Cloud 这一流行托管监控平台的组织，VictoriaMetrics Cloud 也能无缝集成。

**Granulate 高级软件工程师 Timothy Sleptsov** 解释道：*「我们决定从 Grafana Cloud（Mimir）切换到 VictoriaMetrics Cloud，因为在我们活跃 time series 数量很大的情况下，用它存储 metrics 实在太贵了。VictoriaMetrics 兼容 Prometheus，所以我们不需要改动任何代码或查询。*
*此外，VictoriaMetrics Cloud 的计费模式基于硬件，而不是基于活跃 time series 的数量。*

*得益于 VictoriaMetrics 强大的优化能力，它在相对普通的硬件上就能处理我们的 time series 体量，把我们的 metrics 存储成本降低了约五倍。我们还开始使用 VictoriaMetrics 的数据摄取与告警工具，功能非常丰富；开发同学也很喜欢用 MetricsQL（PromQL 的一个很棒的扩展），它简化了我们的许多查询。」*

## 自主可控，避免厂商锁定

与其他封闭平台方案不同，VictoriaMetrics Cloud 灵活且可定制，能与 OpenTelemetry 等现有监控工具和基础设施无缝集成。IT 团队可以构建满足自身特定需求的定制监控方案。更重要的是，客户在需要时可以轻松切回开源版 VictoriaMetrics。

*「对于寻求强大且高性价比监控方案的公司来说，VictoriaMetrics Cloud 是一个改变游戏规则的产品，」***VictoriaMetrics 联合创始人 Artem Navoiev** 解释道。*「这项服务将帮助组织把规模扩展到数十亿条 time series，同时让成本保持可预测。」*

## 面向可观测性

为践行帮助企业把当前的应用监控扩展为更具战略意义的、覆盖全企业「所有系统状态」的可观测性这一承诺，VictoriaMetrics 迈出了重要一步：即将宣布 [VictoriaLogs](https://victoriametrics.com/products/victorialogs/) 正式可用（General Availability）。这一易用的开源日志管理方案专为高效的日志存储与分析而设计，结合了强大的查询语言，可在极低资源需求下轻松完成日志检索。

```
        应用 / 基础设施
        ┌──────────────┐
        │ metrics      │──┐
        │ logs         │  │  OTLP / Prometheus remote write
        │ traces       │  │
        └──────────────┘  │
                          ▼
                 ┌─────────────────────────────┐
                 │  VictoriaMetrics Cloud      │
                 │  ┌───────────┐ ┌─────────┐  │
                 │  │ 摄取层     │ │ 存储层   │  │
                 │  │ (无状态)   │ │ 高压缩   │  │
                 │  └───────────┘ └─────────┘  │
                 │  ┌───────────┐ ┌─────────┐  │
                 │  │ 查询层     │ │ 告警     │  │
                 │  │ MetricsQL │ │ vmalert │  │
                 │  └───────────┘ └─────────┘  │
                 └─────────────────────────────┘
                          │
                          ▼
              Grafana / 自有前端 / OpenTelemetry 生态
```

上图概括了托管形态的分层：摄取、存储、查询、告警各自独立，因此扩容时只需调整对应层，而不必像本地部署那样整体重排节点。

> 💡 **译注**：文中提到的「按硬件计费」与「按活跃 time series 计费」是两种截然不同的成本模型。按 series 计费时，一条高 cardinality 的 label 组合（例如把 `user_id` 或 `request_id` 放进 label）就可能让账单暴涨；按硬件计费则把成本锚定在 CPU / 内存 / 磁盘上，配合 VictoriaMetrics 的高压缩比与低 CPU 摄入，让成本更可预测——这正是 Granulate 案例中成本下降约 5 倍的关键。

## 快速开始

开始使用 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/)

开始使用 [VictoriaMetrics](https://docs.victoriametrics.com/quick-start/?_gl=1*rrrckw*_ga*MTI4MTAxNDMxMC4xNzEwNzExNTM2*_ga_N9SVT8S3HK*MTcxNzAwMTk0OC43OC4xLjE3MTcwMDE5NTAuNTguMC4w)

开始使用 [VictoriaLogs](https://docs.victoriametrics.com/victorialogs/quickstart/?_gl=1*1oxff7v*_ga*MTI4MTAxNDMxMC4xNzEwNzExNTM2*_ga_N9SVT8S3HK*MTcxNzAwMTk0OC43OC4xLjE3MTcwMDIwMzMuNTYuMC4w)

- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [cloud](https://victoriametrics.com/blog/tags/cloud/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [observability](https://victoriametrics.com/blog/tags/observability/)
- [time series](https://victoriametrics.com/blog/tags/time-series/)
- [timeseries](https://victoriametrics.com/blog/tags/timeseries/)
- [database](https://victoriametrics.com/blog/tags/database/)

---

## 总结

**关键结论**

- 早期用户的反馈证明，与市面上其他领先方案相比，VictoriaMetrics Cloud 可将监控成本显著降低最多 5 倍，从而为其他项目腾出预算
- VictoriaMetrics Cloud 完全基于云，并由 VictoriaMetrics 工程师 7×24 小时托管运维，免去了运行与维护监控基础设施的负担
- oud 正式发布——这是一个托管式监控平台，也是面向 metrics 的托管服务，让组织无需自行运维底层基础设施，就能监控并存储海量 time series 数据

**行文脉络**

- 5 倍监控能力，而不会让预算爆表
- 每秒一百万数据点？没问题
- 适用于各种规模
- 自主可控，避免厂商锁定
- 面向可观测性
- 快速开始

*（本段由正文结构与核心要点自动整理。）*

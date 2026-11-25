# Grafana Cloud 中的成本归因：管理可观测性与测试工作流的支出

> 原文标题：Cost attribution in Grafana Cloud: Manage spend across observability and testing workflows
> 原文链接：https://grafana.com/blog/cost-attribution-in-grafana-cloud-manage-spend-across-observability-and-testing-workflows/
> 发布日期：2026-07-22

---


## 核心要点

- 该特性支持最多 1,000 个唯一标签值组合，让你能进行有意义的分割，同时不产生无界基数
- 用量与成本按标签值的每一个唯一组合计算，这些数据会直接呈现在 Cost Management and Billing 应用中的 Cost Attribution 标签页里
- 下图示意标签如何把统一账单切分到消费方
- 成本归因是向前生效的：它从你配置的那一刻起开始分配。配置之前的历史数据不会被追溯归因
- 不包含你所配置标签的遥测会显示为未归因用量，因此数据管线中一致性的打标很重要

## 导读

归因是基于标签的；你最多配置两个标签，例如 `team` 与 `env`，Grafana Cloud 会针对这些标签分析你的遥测数据。（全文分 1 个小节展开。）

---

用量与成本按标签值的每一个唯一组合计算，这些数据会直接呈现在 Cost Management and Billing 应用中的 Cost Attribution 标签页里。完整操作流程见成本归因[文档](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/cost-attributions/?pg=cost-attribution-in-grafana-cloud-manage-spend-across-observability-and-testing-workflows&plcmt=in-text)。

开始之前有几件事值得了解：

- 成本归因是**向前生效**的：它从你配置的那一刻起开始分配。配置之前的历史数据不会被追溯归因。
- 不包含你所配置标签的遥测会显示为未归因用量，因此数据管线中一致性的打标很重要。
- 该特性支持最多 1,000 个唯一标签值组合，让你能进行有意义的分割，同时不产生无界基数。

成本归因是为那些处在工程与财务责任交叉点上的团队构建的，包括：

- **集中式可观测性团队**：管理一个共享的 Grafana Cloud 实例，需要把成本分摊到内部各消费方。
- **工程团队**：希望看清自己的服务在可观测性上花了多少。
- **FinOps 实践者**：需要这些数据来驱动成本治理、预算编制与分摊（chargeback）流程。

## Grafana Cloud Synthetic Monitoring 的成本归因

[Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=cost-attribution-in-grafana-cloud-manage-spend-across-observability-and-testing-workflows&plcmt=in-text) 是一种黑盒监控方案，让你通过在全球探针位置模拟用户行为，主动评估系统的可靠性、性能与正确性。Synthetic Monitoring 的成本归因基于**执行次数**；你的每一个 [check](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/checks/?pg=cost-attribution-in-grafana-cloud-manage-spend-across-observability-and-testing-workflows&plcmt=in-text) 运行都会被计入对应的标签值，方便你在内部核对支出。

下图示意标签如何把统一账单切分到消费方：

```
   遥测源（带标签）
   ┌──────────────────────┐        ┌───────────────────────────┐
   │ metrics  team=pay     │        │  Cost Attribution 标签页  │
   │ logs     team=search  │───────▶│                           │
   │ traces   team=pay     │        │ team=pay   × env=prod     │
   │ profiles team=infra   │        │   → 用量/成本（组合 1）   │
   │ synthetic team=search │        │ team=pay   × env=staging  │
   └──────────────────────┘        │   → 用量/成本（组合 2）   │
                                   │ team=search × env=prod    │
   配置标签：最多 2 个              │   → 用量/成本（组合 3）   │
   例如 team + env                 │ 无标签数据 → 未归因用量   │
                                   └───────────────────────────┘
                                              │
                          唯一组合上限 1,000  ▼
                                   财务/FinOps 分摊与预算
```

> 💡 **译注**：成本归因（cost attribution）和成本控制是两件不同的事，这里做的是前者——**把账单切开，让每个团队看到自己那一份**，而不是直接压降总量。三个约束条件决定了它能不能真的用起来，值得提前规划：① **向前生效、不追溯**：配置完成之前的数据永远是"未归因"，所以如果你要按季度对账，必须在新周期开始前就把标签配好，否则第一个周期会出现一段无法分摊的黑洞。② **标签一致性是前提**：只有带标签的遥测才能归因，没带标签的就进"未归因用量"。这意味着不能只在 Collector 的一个环节打标，而要保证**所有**数据管线（metrics、logs、traces、profiles、synthetic）都带上同样的两个标签，否则归因结果会系统性偏低且偏斜。③ **1,000 个组合上限**：两个标签各约 31 个唯一值就会打满（31×31≈961），所以标签应选**粗粒度、稳定的组织维度**（team、env、cost center），不要用 `user_id`、`pod_name` 这类高基数维度——那既会撞上限，也会让分摊结果失去稳定含义。另外 Synthetic 的计费口径是**执行次数**（每次 check 运行计一次），这跟其它信号按数据量计费的口径不同，做分摊模型时不要混用。

---

## 总结

**关键结论**

- 该特性支持最多 1,000 个唯一标签值组合，让你能进行有意义的分割，同时不产生无界基数
- 用量与成本按标签值的每一个唯一组合计算，这些数据会直接呈现在 Cost Management and Billing 应用中的 Cost Attribution 标签页里
- 下图示意标签如何把统一账单切分到消费方

**行文脉络**

- Grafana Cloud Synthetic Monitoring 的成本归因

*（本段由正文结构与核心要点自动整理。）*

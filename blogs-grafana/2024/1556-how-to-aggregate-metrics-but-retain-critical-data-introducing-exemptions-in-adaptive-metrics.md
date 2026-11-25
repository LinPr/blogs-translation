# 如何聚合指标但保留关键数据：Adaptive Metrics 推出 Exemptions

> 原文标题：How to aggregate metrics but retain critical data: Introducing Exemptions in Adaptive Metrics
> 原文链接：https://grafana.com/blog/how-to-aggregate-metrics-but-retain-critical-data-introducing-exemptions-in-adaptive-metrics/
> 发布日期：2024-08-23

---


## 核心要点

- Adaptive Metrics 把未使用与部分使用的指标聚合为基数更低的版本，已为 1200 多个组织平均降低 35% 的指标成本
- 在 Grafana Labs，我们使用 Adaptive Metrics 已有几年，把内部运维指标量降低了大约 30-40%
- 1. 聚合服务（aggregation service）：它按照聚合规则，在数据进入 Grafana Cloud 时即进行聚合，最终减少必须存储的数据量
- 1. 提供一种自动化方式来聚合或丢弃高基数指标，从而为用户省钱
- 3. Exemptions：这个新能力让你通过为关键指标提供额外上下文来微调推荐引擎——这些上下文可能并未体现在你组织的使用模式中

## 导读

当你听到 Grafana Cloud 中的 Adaptive Metrics，一切迹象都指向它是改变游戏规则的东西。（全文分 4 个小节展开。）

---

[Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=how-to-aggregate-metrics-but-retain-critical-data-introducing-exemptions-in-adaptive-metrics&plcmt=in-text) 把未使用与部分使用的指标聚合为基数更低的版本，**已为 1200 多个组织平均降低 35% 的指标成本**。

也有公司[坦率地谈到](https://grafana.com/blog/2024/08/12/why-companies-choose-adaptive-metrics-and-how-they-save-time-and-a-lot-of-money/?pg=how-to-aggregate-metrics-but-retain-critical-data-introducing-exemptions-in-adaptive-metrics&plcmt=in-text)他们从该特性获得的成本节省。在 Mux，「**它不仅每年为我们省下数十万美元，还成为一个强制函数，促使我们仔细审视指标**，寻找更多减少时间序列、改善基数的机会，」Mux 高级软件工程师 Kyle Weaver 说。

然而你*仍然*对实施自动化聚合、可能丢失关键数据而犹豫。

我们理解。正因如此，为了帮你在维持最优应用性能*与*减少指标量之间取得微妙平衡（同时安抚团队中那种「万一呢」的焦虑），我们通过新的 Exemptions 能力增强了 Adaptive Metrics。Adaptive Metrics 依然每天给出聚合或丢弃高基数指标的建议。但有了 Exemptions，你的团队现在可以主动保护关键数据——通过识别并把特定指标排除在聚合之外。

本篇博文中，我们将展示 Exemptions 如何工作，以及它们如何让你能在 Grafana Cloud 中自如管理 Adaptive Metrics 的建议与聚合。

## Adaptive Metrics 如何工作

Adaptive Metrics 的开发目标有三个：

1. 提供一种自动化方式来聚合或丢弃高基数指标，从而为用户省钱。
2. 基于使用模式持续识别聚合机会。
3. 在做到以上两点时，尽可能少影响查询。

换句话说，Adaptive Metrics 帮你在不牺牲生产环境排障与诊断能力的前提下削减成本。

在 Grafana Labs，我们使用 Adaptive Metrics 已有几年，把内部运维指标量降低了大约 30-40%。

流程很直接：每个工作日的早晨，一个自动化工作流会向我们的配置仓库提交 PR，应用最新的建议。几分钟后，该 PR 在无人评审的情况下被自动合并。

这些聚合之所以可行，靠的是：

1. **聚合服务（aggregation service）**：它按照聚合规则，在数据进入 Grafana Cloud 时即进行聚合，最终减少必须存储的数据量。
2. **推荐引擎（recommendation engine）**：它生成聚合规则，并随使用模式变化自动调整这些规则。
3. **Exemptions**：这个新能力让你通过为关键指标提供额外上下文来微调推荐引擎——这些上下文可能并未体现在你组织的使用模式中。

## 指标聚合如何适应你的使用情况

当你设置好 Adaptive Metrics，你会立刻开始聚合与丢弃低价值指标，从而实现显著节省。这是个很好的开始！

随着使用模式变化——例如新增仪表盘或告警——推荐引擎会生成规则的更新。在某些情况下，如果例如完整基数现在已被使用，它甚至可能建议完全移除某条规则。

不过，我们发现这种基于使用的工作流只是拼图的一块。当我们自动推出聚合时，我们注意到一种请求模式：要求移除或修改规则。

以下是这些请求的常见原因：

1. **发现了数据的新用例**：团队可能发现此前被丢弃指标的新的用途，使它们重新变得有价值。
2. **开发实验性特性**：新项目或实验性特性往往需要完整的数据集，其中可能包含被聚合或丢弃的指标。
3. **事故复盘**：做事故复盘时，团队可能需要详细数据来创建新告警或改进既有告警，这要求今后存储某些数据的完整基数。

最初的工作流是这样的：Grafana Labs 的任何工程师都可以对我们的生产聚合规则提交 PR。Adaptive Metrics 团队只负责评审以了解其用例，然后批准。随着时间推移，我们意识到用户真正想要的是一种保护他们所需数据的方式——**无论这些数据如何被使用**。

## Exemptions 在 Adaptive Metrics 中如何工作

Exemption 是 Adaptive Metrics 中的一项能力，让你可以识别应当保留的关键指标，从而把它们排除在推荐引擎之外。这将让你的团队对指标拥有更多控制，并有助于维持重要数据的完整性。

Adaptive Metrics 中有四类 Exemptions：

1. **让整个指标保持完整**：确保某些指标不被聚合触及，保留其完整数据集。
2. **在所有指标中保留某个特定标签**：在所有指标中保留某个特定标签，以确保数据分类的一致性。
3. **在某个特定指标上保留某个标签**：在某个特定指标上保留某个特定标签，为重要指标维持精细追踪。
4. **完全禁用某个特定指标的建议**：阻止任何建议被应用到某个特定指标，确保其聚合方式保持不变。

通过[利用这些 Exemptions](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/reduce-costs/metrics-costs/control-metrics-usage-via-adaptive-metrics/adaptive-metrics-api/?pg=how-to-aggregate-metrics-but-retain-critical-data-introducing-exemptions-in-adaptive-metrics&plcmt=in-text#recommendation-exemptions)，你可以自定义 Adaptive Metrics 处理数据的方式，确保关键信息始终可用，同时享受基数与成本下降带来的好处。

## 开始使用 Adaptive Metrics 中的 Exemptions

Adaptive Metrics 中的 Exemptions 通过提供保留关键数据的工具，解决了数据丢失的顾虑，同时让你仍能从成本优化中获益。有了 Exemptions，你可以有效地平衡控制与优化，确保指标既准确又有用。

我们鼓励你探索 Exemptions 如何增强你的 Adaptive Metrics 配置。要开始使用，请查看我们[详尽的 Adaptive Metrics 文档](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/reduce-costs/metrics-costs/control-metrics-usage-via-adaptive-metrics/?pg=how-to-aggregate-metrics-but-retain-critical-data-introducing-exemptions-in-adaptive-metrics&plcmt=in-text)。如有任何疑问或需要进一步协助，请随时[联系我们的支持团队](https://grafana.com/contact?pg=how-to-aggregate-metrics-but-retain-critical-data-introducing-exemptions-in-adaptive-metrics&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、追踪、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。* *[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

下图示意 Adaptive Metrics 的三组件结构，以及 Exemptions 插入的位置：

```
  数据进入 Grafana Cloud
        │
        ▼
  ┌───────────────────────────────────────────────────────────────┐
  │ ① 聚合服务（aggregation service）                             │
  │    按规则在入库时聚合 → 只存储低基数版本                      │
  └───────────────────────────┬───────────────────────────────────┘
                              │
                              │  规则来自 ▼
  ┌───────────────────────────────────────────────────────────────┐
  │ ② 推荐引擎（recommendation engine）                           │
  │    分析使用模式（仪表盘/告警查询）→ 生成聚合或丢弃规则        │
  │    使用模式变化 → 自动调整规则（甚至建议删除规则）            │
  └───────────────────────────▲───────────────────────────────────┘
                              │
                              │  微调 / 屏蔽
  ┌───────────────────────────┴───────────────────────────────────┐
  │ ③ Exemptions（新增）                                          │
  │    为「使用模式体现不出来」的关键指标补上额外上下文           │
  ├───────────────────────────────────────────────────────────────┤
  │  1. 整个指标保持完整（不聚合）                                │
  │  2. 在所有指标中保留某个标签                                  │
  │  3. 在某个指标上保留某个标签                                  │
  │  4. 完全禁用某指标的建议                                      │
  └───────────────────────────────────────────────────────────────┘

  为什么要 Exemptions？三类真实请求场景：
  ┌──────────────────┬────────────────────────────────────────────┐
  │ 发现新用例        │ 此前丢弃的指标重新变得有价值               │
  │ 实验性特性       │ 需要完整数据集（含已聚合/已丢弃的部分）     │
  │ 事故复盘         │ 需详据造新告警 → 今后须存完整基数           │
  └──────────────────┴────────────────────────────────────────────┘
              ▲
              └── 共同点：使用模式尚未反映出来，
                  推荐引擎看不到，只能靠人显式声明

  Grafana Labs 内部用法：
  ┌────────────┐  PR   ┌──────────────┐  自动合并  ┌──────────┐
  │ 工作日早晨 │──────▶│ 配置仓库 PR  │──────────▶│ 生产生效 │
  │ 自动化工作流│      │（无需人评审）│ 几分钟后  │ −30~40%  │
  └────────────┘      └──────────────┘           └──────────┘
```

> 💡 **译注**：Exemptions 这四类设计背后其实是一个重要的认知——**使用模式（usage pattern）不等于重要性**。推荐引擎只能看到「有没有人查」，但看不到「为什么没查」：可能是新功能还没上线、可能是刚要基于此建告警、也可能是这个指标只在事故时才用。文中第 3 类「事故复盘时需要详细数据来造新告警」就是典型例子。另外要注意第 4 类「完全禁用建议」和第 1 类「保持完整」的差别：前者是让推荐引擎彻底不再管这个指标（连已有聚合也维持），后者是阻止未来的聚合。二者语义不同，配置时容易混淆。

---

## 总结

**关键结论**

- Adaptive Metrics 把未使用与部分使用的指标聚合为基数更低的版本，已为 1200 多个组织平均降低 35% 的指标成本
- 在 Grafana Labs，我们使用 Adaptive Metrics 已有几年，把内部运维指标量降低了大约 30-40%
- 1. 聚合服务（aggregation service）：它按照聚合规则，在数据进入 Grafana Cloud 时即进行聚合，最终减少必须存储的数据量

**行文脉络**

- Adaptive Metrics 如何工作
- 指标聚合如何适应你的使用情况
- Exemptions 在 Adaptive Metrics 中如何工作
- 开始使用 Adaptive Metrics 中的 Exemptions

*（本段由正文结构与核心要点自动整理。）*

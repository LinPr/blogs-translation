# 释放链上分析的力量：Nansen 如何用 ClickHouse Cloud 重塑数据基础设施

> 原文标题：Unlocking the power of onchain analytics: how Nansen transformed their data infrastructure with ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/unlocking-the-power-of-onchain-analytics-how-nansen-transformed-their-data-infrastructure-with-clickhouse-cloud
> 发布日期：2024-09-30

---

## 核心要点

- Nansen 是链上分析平台，2022 年 Anders Aagaard 加入时的任务只有一句「让平台更快」；原先以 **BigQuery** 为主的数据栈让仪表盘要等「几分钟、几小时甚至几天」，成本也快速变得不可持续。
- 团队评测过 **AlloyDB** 与 **Apache Druid**，二者在某些方面快过 BigQuery，却带来新的复杂度或速度提升不够；ClickHouse 以「性能提升幅度大、复杂度可控」胜出，Anders 称其「以相当大的差距胜出」。
- 方案先在内部自管 ClickHouse 做 PoC，再整体迁到 **GCP 上的 ClickHouse Cloud**；关键动机是存储运维负担，团队要的是全托管。
- 迁移后最实质的变化是把「每小时一次、又贵又慢的批查询」换成基于 **materialized view** 的实时流式查询，把大量计算下推给 ClickHouse Cloud，延迟和数据新鲜度完全换了量级。
- 成本侧：BigQuery 按每次查询扫描的字节数计费，并发一多费用就飙升；ClickHouse Cloud 按消耗的 compute unit 计费，配合列式存储、压缩与存算分离，Anders 称总成本改善是「数量级」的。
- 规模现状：压缩后存储已超过 **100 TB**，靠 ClickHouse 的分布式架构与水平扩展承接增长。

## 导读

这是一篇客户案例，回答的问题是「一个以 BigQuery 为核心、被查询延迟和账单同时卡住的链上分析平台，是怎么换掉数据栈的」。Nansen 的判断标准很清晰：不是要找「最快的数据库」，而是要找「性能提升足够大、又不把复杂度推给工程团队」的平衡点。文章里最有价值的部分不是赞美词，而是两个具体的技术转折——用 materialized view 把小时级批查询换成流式查询，以及从「按扫描字节计费」换成「按计算资源计费」后成本曲线的变化。读完你能理解为什么链上分析这类高并发、大扫描量的场景特别容易被 BigQuery 的计价模型反噬，以及全托管服务对一支产品团队意味着什么。

---

[Nansen](https://www.nansen.ai/) 是全球领先的区块链分析平台之一，为顶级加密团队和投资者提供细致的洞察与分析。平台同时服务个人客户与大型企业，在加密市场中扮演信息枢纽的角色，提供实时告警、链上资金流和详尽的仪表盘。

![5-Integrated-Portfolio-Research.png](https://cms.clickhouse-dev.com:1337/uploads/5_Integrated_Portfolio_Research_23f3bec61e.png)

Nansen 运营的核心是海量的区块链数据，这些数据被持续摄入和处理，以保证准确性与相关性。通过把原始数据转化为可执行的洞察，Nansen 帮助投资者发现投资机会、做尽职调查，并在市场波动中守住自己的组合。

2022 年，Anders Aagaard 加入 Nansen，任务很明确：「让平台更快。」短期看，他需要一个数据库管理系统来满足性能要求，同时不增加复杂度；同时他也清楚，长期方案必须能简化运维并把成本控制住。经过一番彻底调研，他在 [ClickHouse Cloud](https://clickhouse.com/cloud) 里找到了需要的一切。

## 从 BigQuery 到 ClickHouse

当 Anders 审视 Nansen 的数据运营时，随着公司技术要求的变化，他标出了一连串性能问题。他们主要围绕 BigQuery 构建的数据基础设施，已经难以跟上 Nansen 的需求：终端用户要等「几分钟、几小时甚至几天」才能让仪表盘加载出洞察。此外，BigQuery 的成本也迅速变得不可持续。

为了寻找更好的替代方案，Anders 和团队开始评估其他数据库管理系统。他们考虑过若干选项，包括 AlloyDB 和 Apache Druid，但发现这些方案虽然在某些方面优于 BigQuery，却往往引入新的复杂度，或者在速度与效率上没有带来必要的提升。

> 「我们对查询有一些基本的性能要求，也收到大量反馈说速度对用户至关重要，」Anders 说，「内部我们也讨论过增加开发者复杂度和拿到所需性能之间的取舍。看了各种方案之后，发现那个平衡点很难找。」

Anders 几年前在 Schibsted 第一次听说 ClickHouse，那时这个开源数据库还没有成为独立公司。他说在早期阶段他们和 ClickHouse 团队有过不少愉快的交流，之后也一直关注他们的进展——2021 年公司成立，2022 年发布 ClickHouse Cloud。

当 Anders 在 Nansen 的新职位上重新审视 ClickHouse 时，他立刻看出这个列式数据库提供了出色的性能。他的团队做了严格的测试，把它的能力与现有架构和其他方案对比。结果令人印象深刻：ClickHouse 不仅在速度和效率上优于 BigQuery，ClickHouse Cloud 在 GCP 上提供的托管服务还承诺降低复杂度与成本。

> 「ClickHouse 以相当大的差距胜出，」Anders 说，「与其他方案相比，它在性能提升和可控复杂度之间提供了最好的平衡。」

## ClickHouse Cloud 带来的收益

在完成一次成功的概念验证（期间由 Anders 和团队在内部自管 ClickHouse）之后，他们决定把 Nansen 的数据基础设施整体迁移到 ClickHouse Cloud。Anders 说，他们的长期愿景一直是找到一个云服务来简化数据运营。

> 「我们清楚自管基础设施的痛苦，尤其是存储这块，」Anders 说，「我们想要一个像 ClickHouse Cloud 这样的全托管服务来帮我们避开这些。」

今天，ClickHouse 处在 Nansen 数据运营的中心。如 Anders 所解释的，迁到 GCP 上的 ClickHouse Cloud 给 Nansen 的团队、客户和整个业务带来了一系列收益。

### 性能提升

Anders 说，首先也是最重要的，ClickHouse 给 Nansen 的数据运营带来了无可匹敌的速度。这次速度升级对于提供 Nansen 赖以成名的实时、可执行洞察至关重要，帮助用户更快决策、抓住时机，并在市场波动中减少损失。

> 「有了 ClickHouse，我们跑的一些查询在旧架构下是想都不敢想的，」Anders 说。

具体来说，他说他们从「每小时跑一次批查询」——既贵又慢——转成了在 ClickHouse 中用 materialized view 做实时流式处理。这一转变把大量处理下推到了 ClickHouse Cloud 的基础设施上，使得查询可以更频繁、更便宜，数据延迟也显著降低。

> 💡 **译注**：这里的关键不是「ClickHouse 更快」，而是「计算被搬到了写入侧」。materialized view 在插入时就完成增量聚合，读的时候只扫预聚合结果，所以查询频率可以从每小时一次提到近乎实时，而成本不会随频率线性上涨。反过来，如果业务需要任意维度的即席下钻，预聚合物化视图就覆盖不到，仍要回落到明细扫描——这也是为什么 Anders 强调他们「跑起了以前不敢想的查询」，而不只是「同样的查询变快了」。

### 成本效率

迁到 ClickHouse Cloud 让 Nansen 能够管理大数据量、运行复杂查询，而不必承担高昂的处理费用。Anders 说，总成本节省比之前的架构好「几个数量级」。

BigQuery 的计价模型基于每次查询扫描的字节数，成本很容易迅速飙升，在大量并发查询时尤其明显。ClickHouse Cloud 提供的是更可预测、更经济的方案：高效的列式存储、先进的压缩技术，以及存算分离架构，共同把数据处理成本压到最低。同时，ClickHouse Cloud 按消耗的 compute unit 计费，意味着 Nansen 只为实际使用的硬件资源付费，这对一家正在走出初创阶段的公司来说更契合。

### 可扩展性

Nansen 每天处理的海量区块链与加密货币数据——目前压缩后存储超过 **100 TB**——只会随着区块链生态的普及继续增长。随着 Nansen 用户群扩大，更多个人加密投资者以及更大的链和基金加入，ClickHouse 的分布式架构与水平扩展能力确保 Nansen 能承接这些增长的数据量而不掉性能。

![3-Personalised-Signals.gif](https://cms.clickhouse-dev.com:1337/uploads/3_Personalised_Signals_d9ce41556c.gif)

### 简化运营

ClickHouse Cloud 提供的托管服务简化了 Nansen 的数据运营，让团队能把更多精力放在开发新功能、改进分析平台上，而不是陷在基础设施管理的日常琐碎里。

> 「ClickHouse Cloud 替我们省掉了大量原本需要手工完成的工作，」Anders 说，「它让我们专注于最擅长的事：构建解决方案，帮助加密投资者做出更好的决策。」

## 更好的区块链洞察

迁到 ClickHouse 带来的收益不只被 Anders 和团队感受到，公司上下以及 Nansen 的用户都有体会。

> 「迁到 ClickHouse Cloud 之后，我们看到了非常大幅的成本下降，」Anders 说，「同时我们在跑一些用 BigQuery 根本不可行的查询，数据延迟也完全不在一个量级上了。」

展望未来，Nansen 处于有利位置，可以继续增长并扩展平台，依靠 ClickHouse Cloud 承接不断增长的数据量，为越来越多的客户提供实时洞察。凭借性能、成本效率、可扩展性与简化运维的组合，Nansen 保持在链上分析领域的市场领先地位，并持续为 Web3 投资者与机构客户交付价值、推动创新。

## 总结

- Nansen 的痛点很典型：BigQuery 在数据量和并发查询同时上来之后，既给不出可接受的延迟（几分钟到几天），账单也失控。这类「大扫描 + 高并发」负载正是按扫描字节计费模型最吃亏的地方。
- 选型的关键判据不是绝对速度，而是「性能提升幅度 ÷ 新增复杂度」。AlloyDB 与 Druid 在这一比值上不够好，ClickHouse 胜出。
- 落地路径稳妥：先内部自管做 PoC 验证能力，再整体迁到 GCP 上的全托管 ClickHouse Cloud，用托管换掉存储与集群运维。
- 最有技术含量的一步是把小时级批查询改成基于 materialized view 的实时流式查询——计算前移到写入侧，读侧只扫聚合结果，频率上去了成本却不线性上涨。
- 计费模型是隐性胜负手：按 compute unit 计费配合存算分离，让成本随实际用量走，比按扫描字节计费更容易预测。
- 边界提醒：这是厂商发布的客户案例，性能与成本结论均为客户口述的定性描述（「数量级」「相当大的差距」），文中没有给出可复现的基准数据。

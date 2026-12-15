# Plausible Analytics 用 ClickHouse 支撑其隐私友好的 Google Analytics 替代品

> 原文标题：Plausible Analytics uses ClickHouse to power their privacy-friendly Google Analytics alternative
> 原文链接：https://clickhouse.com/blog/plausible-analytics-uses-click-house-to-power-their-privacy-friendly-google-analytics-alternative
> 发布日期：2022-07-12

---

## 核心要点

- Plausible Analytics 把存储分析数据的 Postgres 换成 ClickHouse 后，仪表盘加载时间从 **5 秒**降到**不到 1 秒**。
- 平台 2019 年 4 月上线，已服务 **5000+ 付费订阅用户**，年经常性收入 **50 万美元**，追踪 **28,000 个网站**、每月 **超过 10 亿次**页面浏览。
- 其最大客户每月产生 **1.5 亿次**页面浏览；联合创始人 Marko Saric 直言这在旧架构上「会把一切搞崩，根本加载不出来」。
- 选型时团队也试过其他几个方案，最终按「性能 + 会用到的功能」两项打分，ClickHouse 排在最前。
- 联合创始人 Uku Täht 称迁移到 ClickHouse 是团队「做过的最好的技术决定」。
- Plausible 不使用 Cookie、完全符合 GDPR，客户对网站数据拥有 **100%** 所有权。

## 导读

一个轻量级网站分析产品，最贵的资产其实是「快」——用户在意的是仪表盘、维度拆分、筛选能不能瞬间响应。Plausible Analytics 的原始架构用 Postgres 存分析数据，随着数据量从零涨到每月 10 亿次页面浏览，这套架构先是在仪表盘上暴露出 5 秒级的等待，随后直接否决了接大客户的可能。这篇文章讲的是他们为什么换、怎么选、换完之后拿到了什么：一篇典型的「Postgres 做 OLTP 很合适，做分析查询不合适」的客户案例。

---

Plausible Analytics 是一个轻量级开源网站分析工具，作为 Google Analytics 的隐私友好替代品迅速走红。使用 Plausible Analytics，客户对网站数据保留 100% 所有权，同时保护访客隐私：它没有 Cookie，并且完全符合 GDPR。

自 2019 年 4 月上线以来，这个分析平台已经扩展到服务 5000+ 付费订阅用户。凭借 50 万美元的年经常性收入，Plausible Analytics 目前追踪 28,000 个不同网站，每月页面浏览超过 10 亿次。

Plausible Analytics 联合创始人 Marko Saric 表示，为了应对这样的量级增长，团队很早就意识到：用 Postgres 存分析数据的原始架构撑不住平台的未来增长。

「我们知道，如果想在未来有所发展，就得换一个更好的东西。」Saric 说。

## 「我们做过的最好的技术决定」{#best-technical-decision-we-ever-made}

经由口口相传，Plausible 团队收到了「试试 ClickHouse」的建议。他们很快注意到仪表盘加载速度的显著改善：用 Postgres 时仪表盘要 5 秒才能加载完；换成 ClickHouse 后不到 1 秒。

Plausible 联合创始人 Uku Täht 说，团队也尝试了另外几个方案，但「在性能和我们真正会用到的功能这两方面，ClickHouse 都排在前面」。

「Plausible Analytics 是一个轻量级产品，所以一切都必须加载得很快——仪表盘、数据拆分，以及后台所有那些有意思的东西。客户并不知道我们在后台做了什么，但他们知道自己想要一个快速的体验。」Saric 补充道。

借助 ClickHouse，Plausible Analytics 能轻松服务哪怕最大的客户，包括那个每月 1.5 亿次页面浏览的最大客户。「这在以前是不可能的，它会把一切搞崩，根本加载不出来，」Saric 说。「我们根本没有机会拥有那样的客户。」

据 Täht 说，切换到 ClickHouse 是团队做过的最好的技术决定。「ClickHouse 的效率惊人，不只是所需的算力，还有它替我们省下的时间。它非常容易上手。它精确地做到我们需要的，而且做得极好。它是那种用起来感觉很简单、但功能又很丰富的技术。」

「我认为没有 ClickHouse，我们不可能走到今天这个位置，」Saric 说。「如果不从 Postgres 迁出来，Plausible 不会有这样的增长和新客户。」

> 💡 **译注**：这里的关键不是「ClickHouse 比 Postgres 快」，而是两类数据库对同一种查询做的事不一样。Plausible 的仪表盘查询本质是「在很大一段时间范围里、按维度做 count 和聚合」，Postgres 是行存 + B-tree 索引，它擅长按主键取回少数几行，但这类聚合仍要把命中的行逐行读出来、解析、再累加，缓存一旦装不下工作集，成本就落到磁盘 IO 上——5 秒的加载时间基本就是这个过程的可视化。ClickHouse 是列存 + 向量化执行，同样的查询只读需要的列并成批计算，聚合还能靠主键排序与稀疏索引把扫描范围收窄到相关的 granule。所以换库带来的不是常数倍的调优收益，而是把「不可能」变成「可能」：底线决定了它能不能接那个每月 1.5 亿次页面浏览的客户，而不只是快几秒。

## 关于 Plausible {#about-plausible}

Plausible Analytics 是一个开源项目，致力于让网站分析对隐私更友好。我们的使命是减少企业监控：提供一个不来自 AdTech 世界的替代网站分析工具。

访问 [plausible.io](https://plausible.io/) 了解更多信息或开始免费试用。

---

## 总结

- **替换的不是数据库，是查询模型**：Postgres 在 Plausible 里承担的是「存分析事件 + 当场聚合」的职责，这类负载本质上是列式扫描，行存引擎再调优也补不上结构性的差距。
- **收益最直观地体现在仪表盘加载时间上**：5 秒 → 不到 1 秒，这是用户每打开一次页面都会感知到的差异，也是「轻量级产品」定位能否成立的前提。
- **技术选型改变了商业上限**：每月 1.5 亿次页面浏览的最大客户在旧架构上「根本加载不出来」，也就是说旧架构不只是慢，而是直接排除了某类客户。
- **选型时团队比较的不止性能**：Täht 提到「性能和我们会用到的功能」两项同时打分，说明决策不是单看跑分，还要看自己会不会真的用上那些能力。
- **容易忽略的一点**：文中所有数字（28,000 个网站、每月 10 亿次页面浏览、50 万美元 ARR）都是 2022 年 7 月的快照，架构结论适用，具体数值不要当成现在的水位。

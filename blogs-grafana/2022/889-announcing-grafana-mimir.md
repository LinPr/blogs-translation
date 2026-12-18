# Grafana Mimir 发布：世界上扩展性最强的开源 TSDB

> 原文标题：Announcing Grafana Mimir, the most scalable open source TSDB in the world
> 原文链接：https://grafana.com/blog/announcing-grafana-mimir/
> 发布日期：2022-03-31

---

## 核心要点

- Grafana Mimir 以 AGPLv3 开源，托管在 <https://github.com/grafana/mimir>，目标是把 Prometheus 兼容的 TSDB 扩展到 10 亿以上活跃 series。
- 性能上，官方称查询速度最高比 Cortex 快 40 倍；秘密武器是水平可扩展的「分片 compactor」与分片查询引擎，两者此前只存在于商业产品中。
- Mimir 是 Cortex 的分叉，版本号直接从 2.0 起步——它不是 Cortex 1.x 的补丁，而是一次「把商业能力开源 + 清理五年技术债」的大版本。
- 大多部署从 Cortex 迁移到 Mimir 用时不到 10 分钟；Grafana Cloud Metrics 与 Grafana Enterprise Metrics 已在 Mimir 上运行数月。
- 路线图不止于 Prometheus 格式：Influx、Graphite、OpenTelemetry、Datadog 的原生写入支持已在计划中。
- 它补齐了 AGPL 版的 LGTM 栈：Loki 管日志、Grafana 管可视化、Tempo 管链路、Mimir 管指标。

## 导读

2022 年 3 月 31 日，Grafana Labs 把 Cortex 分叉成了 Mimir，同时把原本只卖给企业的能力（无限基数、分片 compactor、分片查询引擎）放进了 AGPLv3 的开源项目里。这篇文章由 Mimir 的发起人亲自执笔，前半段讲 Cortex 的历史与「开源被云厂商白嫖」的商业困境，后半段讲 Mimir 到底合并了什么、为什么版本号从 2.0 开始。读它的价值不在于记住功能列表，而在于理解一个开源项目在「社区中立」与「可持续商业」之间如何做取舍——以及这个取舍为什么最终指向 copyleft 许可证。

---

今天，我们向你介绍 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)——世界上扩展性最强、性能最好的开源时间序列数据库。Mimir 让你可以[扩展到 10 亿个指标](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/?pg=announcing-grafana-mimir&plcmt=in-text)甚至更多，同时带来简化的部署、高可用、多租户、持久化存储，以及最高比 Cortex 快 40 倍的极速查询性能。Mimir 托管在 <https://github.com/grafana/mimir>，采用 AGPLv3 许可。

Mimir 是指标领域的一个新项目，但它站在巨人的肩膀上。要理解为什么要有 Mimir、为什么是现在，我们需要倒带，讲一讲 Cortex 的历史。

## 诞生于 Prometheus

2016 年，我在 Weaveworks 工作时，与 Prometheus 的联合创始人、也是该项目维护者的 Julius Volz 一起启动了 Cortex 项目。项目的目标是构建一个可扩展的、兼容 Prometheus 的解决方案，并按 SaaS 服务来设计。加入 Grafana Labs 之后，我们与 Weaveworks 合作，把 Cortex 移交给一个中立的场所——Cloud Native Computing Foundation。Cortex 于 [2018 年 9 月 20 日被接纳为 CNCF sandbox 项目](https://www.cncf.io/blog/2018/09/20/cncf-to-host-cortex-in-the-sandbox/?pg=blog&plcmt=body-txt)，并[在两年后晋升为孵化项目](https://www.cncf.io/blog/2020/08/20/toc-welcomes-cortex-as-an-incubating-project/?pg=blog&plcmt=body-txt)。CNCF 为各组织在项目上协作提供了对等的平台，这一点确实运作得很好，Grafana Labs 与 Weaveworks 都在积极贡献。Cortex 被 20 多个组织使用，[约有 100 名开发者贡献过代码](https://github.com/cortexproject/cortex/graphs/contributors)。Grafana Labs 的员工是 Cortex 项目最大的贡献者，且遥遥领先，2019–2021 年间约 87% 的 commit 来自他们（这一统计来自 [cortex.devstats.cncf.io](http://cortex.devstats.cncf.io)）。

下图是这段演进的完整时间线：

![从 2016 年 Cortex 立项、2018 年进入 CNCF sandbox、2020 年晋升孵化，到 2021 年 Grafana 系项目切换为 AGPLv3，最终在 2022-03-31 分叉出 Grafana Mimir 2.0。](/images/posts/grafana/889-announcing-grafana-mimir/01-cortex-timeline.svg)

## Cortex、Loki、Tempo 与 Grafana Enterprise Metrics

随着时间推移，Cortex 成了许多其他项目的基础，包括 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)（「像 Prometheus，但面向日志」）、[Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)（面向分布式追踪）以及 [Grafana Enterprise Metrics（GEM）](https://grafana.com/products/enterprise/metrics/?pg=blog&plcmt=body-txt)。Grafana Labs [在 2020 年推出这款产品](https://grafana.com/blog/2020/09/17/introducing-grafana-metrics-enterprise-a-prometheus-as-a-service-solution-for-enterprise-scale/?pg=blog&plcmt=body-txt)，把 Prometheus 带给大型组织，并加上了让它达到企业级所需的特性——比如额外的安全能力、访问控制、简化的管理 UI——目标是卖给那些既没时间、也没意愿自己搭建这些的组织。我们的目标是让 GEM 成为「一键搞定」的按钮，从第一天起就满足所有企业要求。

与此同时，云厂商和 ISV 也推出了各自基于 Cortex 的产品，却对项目没有同等程度的贡献。一家公司构建技术、其他公司以更低成本提供，因为它们不必投资于开源代码——这个循环根本不可持续。作为回应，我们开始把更多投入放到 GEM 而不是 Cortex 上。我们是一家明确偏向开源的公司，所以这件事让我们非常不舒服：我们在 GEM 里构建的一些与扩展性、性能相关的特性，我们真心认为应该属于开源。

如很多人所知，去年我们[把开源项目的许可证改了](https://grafana.com/blog/2021/04/20/grafana-loki-tempo-relicensing-to-agplv3/?pg=blog&plcmt=body-txt)——Grafana、Grafana Loki 和 Grafana Tempo 从 Apache 2.0 改为 AGPLv3。这是一个[经 OSI 批准](https://opensource.org/licenses/alphabetical)的许可证，在保留开源自由的同时，鼓励第三方把代码回馈给社区。从 Grafana Labs 创立之初，我们的目标就是围绕开源项目建立可持续的商业模式，让商业产品的收入能够被重新投入到技术和社区中。AGPL 许可证有助于在开源的「价值创造」与商业化的「价值获取」之间取得平衡。

> 💡 **译注**：这里的关键是 Apache 2.0 与 AGPLv3 的差别，而不是「开源 vs 闭源」。Apache 2.0 允许云厂商把 Cortex 拿来做成托管服务、修改后不必公开改动。AGPLv3 的触发条件是「通过网络提供服务」——只要用户通过网络与该软件交互，就必须提供对应源码。这正是 SaaS 场景的漏洞补丁，也是为什么「以更低成本转售」的模式在 AGPL 下不再成立。代价是部分企业法务会直接禁用 AGPL 依赖，所以 Grafana Labs 同时保留了商业授权的 GEM。

## 介绍 Grafana Mimir

Mimir 把我们在 Cortex 中构建的最好的部分，与为支撑 GEM 和 Grafana Cloud 的大规模运行而开发的功能结合在一起，全部置于 AGPLv3 许可之下。Mimir 中包含此前属于商业版的功能，例如用水平可扩展的「分片」compactor 实现无限基数，以及通过分片查询引擎实现极速的高基数查询。

#### 对比 Cortex、Grafana Mimir，以及 Grafana Cloud 与 Grafana Enterprise Metrics

在构建 Mimir、分叉 Cortex 的过程中，我们有机会一点点清理五年积累下来的技术债：移除未使用的功能、让项目更易维护、大幅简化配置、改进文档。我们希望这笔投入能让 Mimir 变得极易上手，从而帮助社区成长。

下图对比了两者在许可、治理与能力上的差异：

![Cortex 受 CNCF 章程约束必须保持 Apache 2.0，Mimir 则以 AGPLv3 开源并纳入分片 compactor、分片查询引擎等原商业能力。](/images/posts/grafana/889-announcing-grafana-mimir/02-cortex-vs-mimir.svg)

对我们的 Grafana Cloud 和 Grafana Enterprise Metrics 客户来说，一切照旧——这两款产品已经基于 Grafana Mimir 运行了好几个月。对目前运行 Cortex 的组织，在「大版本升级」的约束范围内，Mimir 可以直接替换。大多数部署[从 Cortex 迁移到 Mimir 用时不到 10 分钟](https://grafana.com/docs/mimir/latest/migration-guide/migrating-from-cortex/?pg=blog&plcmt=body-txt)。

## 指标的未来

Mimir 的愿景不是做「最好的可扩展 Prometheus」，而是做「最好的可扩展时间序列数据库，无论指标是什么格式」。用户不应该为了把指标发给 Mimir 而改自己的代码。如今 Mimir 已经能原生接收 Prometheus 指标，很快还会支持 Influx、Graphite、OpenTelemetry 和 Datadog。这符合我们的「大帐篷」哲学：正如 Grafana 是可视化你所有数据的唯一工具，Mimir 可以成为存储你所有指标的唯一工具。

既然 Mimir 已经发布，各地的用户都可以把这几块拼起来，组成我认为最强大、最全面、最可组合的开源可观测性技术栈——LGTM 栈：Loki 负责日志、Grafana 负责可视化、Tempo 负责追踪、Mimir 负责指标。

*想了解更多，请阅读[与 CEO Raj Dutt 的问答](https://grafana.com/blog/2022/03/30/qa-with-our-ceo-about-grafana-mimir/?pg=blog&plcmt=body-txt)，并报名参加 4 月 26 日的网络研讨会：[Grafana Mimir 入门——可扩展到 10 亿指标以上的开源时间序列数据库](https://grafana.com/go/webinar/intro-to-grafana-mimir/?pg=blog&plcmt=body-txt)。*

---

## 总结

- **Mimir = Cortex 的血脉 + 商业版的规模能力**：分片 compactor 解决「无限基数」，分片查询引擎解决「高基数下查询慢」，这两点是它与 Cortex 最实质的差距。
- **许可选择是被商业模式倒逼的**：Apache 2.0 下云厂商可零成本转售，AGPLv3 才能让「通过网络提供服务」触发源码开放义务；CNCF 章程要求 Apache 2.0，这也是分叉而非回贡的直接原因。
- **迁移成本极低**：drop-in 替换，多数环境 10 分钟内完成，属于大版本升级范畴而非重写。
- **2.0 的版本号含义**：移除 chunk 存储引擎与 SQL 配置存储、默认值对齐生产、配置项精简——破坏性变更（好的那种）按 SemVer 就该升主版本。
- **LGTM 栈的定位**：Mimir 不追求「最好的 Prometheus」，而是「不管什么指标格式都能存」；这一判断把竞争面从 TSDB 换成了「指标存储的收敛点」。
- 需要注意的边界：AGPLv3 对部分企业的合规审查不友好，这类场景仍需走 GEM 商业授权。

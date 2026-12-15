# Datadog 与 ClickHouse 达成合作，把全保真数据带入现代可观测性

> 原文标题：Datadog and ClickHouse partner to bring full-fidelity data to modern observability
> 原文链接：https://clickhouse.com/blog/datadog-and-clickhouse-partnership
> 发布日期：2026-06-10

---

## 核心要点

- ClickHouse 与 Datadog 宣布合作，两项能力进入 **Preview**：一是通过 Datadog Observability Pipelines 把日志**直接路由到 ClickHouse**，二是从 Datadog Log Explorer **联邦查询**存放在 ClickHouse 里的日志。
- 过去「保留完整遥测」和「用日常工具访问这些数据」必须二选一，采样率、保留期、存储位置往往由成本而非运维需求决定；这次合作试图消掉这个取舍。
- 写入侧不换采集栈：Observability Pipelines 支持 OpenTelemetry 与 OCSF 等开放标准，日志进入 ClickHouse 前可做解析、富化、过滤、变换与脱敏，并继续复用 Datadog 的 integration 与 agent 生态。
- 查询侧数据不动：日志留在 ClickHouse，Datadog Log Explorer 直接对其执行联邦查询，不复制、不重新入库，工程师仍用熟悉的界面排查问题。
- ClickHouse Cloud 的[存算分离](https://clickhouse.com/docs/cloud/reference/shared-merge-tree)让长期保留的成本可控，查询资源可独立扩缩、负载可隔离，扩容不影响已存数据。

## 导读

这是一篇合作公告，但它回答的是一个很具体的工程困境：可观测性数据量涨到一定程度后，团队被迫在「多留数据」和「少留数据」之间做选择，而决定这个选择的通常不是运维需要而是账单。公告给出的方案是把职责切开——Datadog 继续负责采集与用户体验，ClickHouse 负责长期存储与大规模分析，两侧通过 Observability Pipelines 的 ClickHouse destination 和 Log Explorer 的联邦查询连接起来。读这篇要抓住的关键点是「数据不搬家」：写入是单向路由，查询是远程执行，因此既没有双写也没有数据副本。至于它是否适合你，取决于你是否已经在 Datadog 上、是否被日志采样率卡住，以及能否接受这两项能力目前还处于 Preview。

---

可观测性团队正在采集比以往任何时候都多的数据。AI 应用、agentic 工作流以及日益分布式的系统的兴起，把遥测数据量推到了就在几年前还难以想象的水平。

因此，ClickHouse 越来越成为那些希望大规模存储与分析可观测性数据的组织所选择的数据库，其中包括 [OpenAI](https://clickhouse.com/blog/why-openai-uses-clickhouse-for-petabyte-scale-observability)、DoorDash、[Anthropic](https://clickhouse.com/blog/how-anthropic-is-using-clickhouse-to-scale-observability-for-ai-era) 和 Shopify，它们把快速查询性能与长期保留所需的成本效率结合了起来。与此同时，Datadog 也确立了自己作为业界最受欢迎的可观测性平台之一的地位。

过去，组织常常不得不在两者之间做选择：要么保留完整的遥测数据集，要么让这些数据能通过团队日常使用的工具访问。关于保留期、采样策略和存储位置的决策，往往由成本考虑而非运维需求驱动。

今天，我们很高兴宣布 ClickHouse 与 Datadog 之间的一项新合作，帮助消除这些取舍。借助现已进入 Preview 的新能力，组织可以通过 Datadog Observability Pipelines 把日志直接路由到 ClickHouse，并从 Datadog Log Explorer 中搜索这些日志，从而把 ClickHouse 的经济性与性能和 Datadog 的体验结合起来。

## 通过 Datadog Observability Pipelines 把日志路由到 ClickHouse

Datadog Observability Pipelines 提供了一种灵活的方式，从多种来源采集、处理并路由遥测数据。它支持 OpenTelemetry、OCSF 等开放标准，让组织能够集中管理遥测，同时保留对数据存储位置的控制权。

![datadog_to_clickhouse.png](https://clickhouse.com/uploads/datadog_to_clickhouse_28cf8ed604.png)

有了原生 ClickHouse destination，日志现在可以通过 Observability Pipelines 直接路由进 ClickHouse。在数据到达 ClickHouse 之前，团队可以利用解析、富化、过滤、变换和脱敏能力，确保日志结构一致并带有分析所需的上下文。

这些能力与 OpenTelemetry Collector 形成互补，提供了一种在大规模下管理富化与路由的简便方式。组织可以继续使用 Datadog 广泛的采集生态（包括各类 integration 与 agent），同时用兼容 OpenTelemetry 的 schema 把遥测投递到 ClickHouse。

结果是一套为高吞吐遥测优化的灵活可观测性架构。团队可以通过 Datadog 排查近期数据，同时在 ClickHouse 中保留完整的遥测数据集，从而支持历史分析、长周期排查，并在不改变工作流的前提下拿到全保真数据。ClickHouse Cloud 的[存算分离](https://clickhouse.com/docs/cloud/reference/shared-merge-tree)让组织能以低成本保留这些数据、独立扩展查询资源、隔离负载，并在需求变化时调整容量而不影响已保留的数据。

## 直接从 Datadog Log Explorer 搜索 ClickHouse 日志

存储只有在需要时数据仍可访问的前提下才有意义。

借助联邦日志搜索（federated log search），团队可以直接从 Datadog Log Explorer 搜索存放在 ClickHouse 中的日志。日志留在 ClickHouse，既不需要复制也不需要重新入库，同时保留了工程师排查与调证时已经在用的工作流。

这一方式带来几项优势。

第一，组织可以为更长的时间保留显著更多的遥测数据，确保在排查需要时历史数据仍然可用。那些原本可能被采样、过滤或丢弃的高吞吐日志，如今可以继续通过 Datadog 被搜索，同时存储在 ClickHouse 中。

第二，团队可以在单一界面里工作，继续获得自己已经熟悉的 Datadog 体验，同时叠加 ClickHouse 的规模与全保真遥测保留能力。工程师不再需要根据某个数据集存在哪里而在多个系统之间切换。

最后，数据留在它最初被存储的地方。查询直接对 ClickHouse 执行，避免了维护遥测副本所带来的运维开销。

## 把两个平台各自的长处结合起来

通过结合 ClickHouse 与 Datadog，团队可以存储并保留多得多的遥测数据，同时继续用自己已经熟悉的工作流做排查、调证与搜索。结果是一套灵活的可观测性架构：Datadog 提供工程团队每天都依赖的采集、用户体验与排查能力，ClickHouse 则为长期遥测存储与分析提供可扩展的基础。

这项合作让客户对自己的数据存放在哪里、保留多久、如何访问拥有更大的控制权，而无需在性能、可用性或数据可访问性上做出妥协。

> 💡 **译注**：为什么「联邦查询」比「复制一份到 Datadog」更划算？复制意味着同一份日志在两家各存一份，写入翻倍、存储翻倍，而且副本与源之间的时间差会变成新的排查噪声——你查到的可能是一条还没同步过去的日志。联邦查询把 Datadog Log Explorer 当成查询前端、ClickHouse 当成执行引擎，数据只有一份、真相只有一个，代价是每次查询都要跨服务往返，所以它对「近期热数据走 Datadog、历史冷数据走 ClickHouse」这种分层访问最合适。

## 上手

Datadog Observability Pipelines 的原生 ClickHouse 集成，以及从 Datadog Log Explorer 发起的联邦日志搜索，目前均处于 Preview 阶段。

如果你有兴趣把 ClickHouse 可扩展的可观测性存储与 Datadog 的可观测性体验结合起来，现在就可以通过 [https://www.datadoghq.com/product-preview/federated-search/](https://www.datadoghq.com/product-preview/federated-search/) 申请私有预览的访问权限。

---

## 立即上手

想看看 ClickStack 在你的可观测性数据上跑得怎么样？几分钟就能在 ClickHouse Cloud 里上手 Managed ClickStack，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=o11y&loc=blog-cta-852-get-started-today-sign-up&utm_blogctaid=852)

---

## 总结

- **这次合作切分的是职责，不是数据**：Datadog 保留采集（agent、integration、Observability Pipelines）与查询界面（Log Explorer），ClickHouse 承担长期存储与大规模分析，中间只有单向路由和远程查询，没有双写、没有副本。
- **写入侧的真正价值在「进仓之前」**：解析、富化、过滤、变换、脱敏都在 Observability Pipelines 里完成，这意味着进入 ClickHouse 的是结构统一、字段齐全的日志，后续 SQL 分析才不用为脏数据打补丁。
- **查询侧的价值在「不用换工具」**：工程师仍在 Datadog Log Explorer 里搜索，只是查询被下推到 ClickHouse 执行；改变的是数据规模与保留期，不是使用习惯。
- **成本结构的变化来自存算分离**：长期保留的存储成本与查询算力解耦，历史数据可以低成本留存，需要时再独立扩查询资源，且扩容不影响已存数据。
- **现阶段的使用边界**：两项能力都在 Preview，需要走 Datadog 的私有预览申请；如果你的日志量已经逼着你把采样率压到 10%、保留期砍到几天，这正是它针对的场景。

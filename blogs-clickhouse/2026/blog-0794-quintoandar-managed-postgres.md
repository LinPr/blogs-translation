# 通用接口：QuintoAndar 如何让 ClickHouse 与管理版 Postgres 即插即用

> 原文标题：A universal interface: How QuintoAndar made ClickHouse plug-and-play with managed Postgres
> 原文链接：https://clickhouse.com/blog/quintoandar-managed-postgres
> 发布日期：2026-08-28

---

## 核心要点

- QuintoAndar 的客户数据平台（CDP）跑在 ClickHouse Cloud 上，每月统一约 **9 亿条**原始事件、覆盖 **1400 万**用户，并支撑每月约 **3 亿次** API 请求。
- 团队放弃了「热层 Postgres + 冷层 Databricks」的双管道 Lambda 架构，改由事件网关直接写入 ClickHouse，连带去掉了 landing zone、反复执行的 `MERGE INTO` 和两套代码库。
- 拦路石是 Hightouch 的 Customer Studio 不支持 ClickHouse——官方支持列表里是 Snowflake、Databricks、BigQuery、Redshift、Athena、Synapse、MS SQL Server、PostgreSQL、Greenplum、Microsoft Fabric。
- 借助 ClickHouse Managed Postgres 里的 `pg_clickhouse` 扩展，Postgres 以外部表代理查询，join 与聚合**下推到 ClickHouse** 执行，Hightouch 无需改动即可用上 ClickHouse。
- Hightouch 的 Lightning Sync 仍把自己的状态表（planner 表与 audit 表）留在 NVMe 支撑的 Postgres 上，一条连接同时承担 OLTP 状态与 OLAP 查询两种职责。
- 简化没有牺牲治理：仍需在 ClickHouse 侧创建用户、角色，并按需逐项授权。

## 导读

这篇是 ClickHouse 与 QuintoAndar 客户数据平台团队技术负责人 Bruno Brito 的对谈，回答的是一个很具体的工程问题：当一个已经选定的分析引擎不被关键第三方工具支持时，是换引擎、换工具，还是加一层翻译。QuintoAndar 选择了第三条路——用 ClickHouse Managed Postgres 把 ClickHouse 伪装成一个 Postgres 数据源。文中的数字（每月 10 亿级事件、9 亿条入仓、3 亿次 API 调用）说明了这套 CDP 的规模，而真正的看点是架构演进路径：从 Lambda 双管道到单管道，再到用一个扩展补上最后一块缺口。读完你能判断「Postgres 兼容层」在什么场景下比换工具划算，以及为什么它不会破坏权限治理。

---

## 摘要

- QuintoAndar 的客户数据平台跑在 ClickHouse Cloud 上，统一了来自 1400 万用户的约 9 亿条月度事件，并支撑 3 亿次 API 请求。
- 团队用「把事件直接写入 ClickHouse」替换了原先昂贵的两套管道（一套负责快速查询，另一套在 Databricks 里做批处理）。
- Hightouch 的 Customer Studio 功能不支持 ClickHouse，于是他们用 ClickHouse Managed Postgres 补上这个缺口，让任何 Postgres 兼容的工具都能访问 ClickHouse。

[QuintoAndar](https://www.quintoandar.com.br/) 成立于 2013 年，用自建的风控承保替代了传统的担保人模式。今天它是拉丁美洲最大的住房平台，为想租房、买房、卖房的人提供直接、简单、透明的体验。它每月成交超过 15,000 份新租约和 3,000 份买卖合约，每月安排看房超过 650,000 次。

Bruno Brito 是客户数据平台（CDP）团队的技术负责人，这个团队负责收集、集成并统一关于租客、房东与经纪人的数据。「我们每月收集超过 10 亿条事件，来自 1400 多万用户，其中约 9 亿条原始事件进入 ClickHouse。」他说。这些数据随后被反哺给聊天机器人和其他内部服务，每月支撑约 3 亿次 API 请求。

Bruno 出现在我们[最近的一场网络研讨会](https://www.youtube.com/watch?v=lw1wM5OlyW0)上，讲述他的团队如何在 [ClickHouse Cloud](https://clickhouse.com/cloud) 上重建 CDP——从架构合并，到差点让这件事停下来的那个路障，以及 [ClickHouse Managed Postgres](https://clickhouse.com/cloud/postgres) 为什么恰好是缺失的那块拼图。

## 旧 Lambda 架构的问题

CDP 的起点是移动端用户埋点事件，以及从事务型数据库捞出的变更数据捕获（CDC），两者都经 Kafka 流入。它们汇入一个自研的事件网关，团队在那里做治理、跑转换、并在数据经过时补全字段。这一切都服务于 Bruno 所说的团队「围绕客户的 360 度视角」。

旧架构随后按经典的 Lambda 模式一分为二。热层（另一个自研 Postgres 服务，名为 Datazord）消费网关的输出 topic，并通过自己的 Postgres 数据库把用户信息提供给聊天机器人和其他内部消费方，选 Postgres 是为了低延迟读取。冷层用 Kafka Connect 把全部数据倒进数据湖里的 landing zone，由 7×24 运行的 Databricks 作业加工成 silver 层，供分析类 ETL 和他们的用户激活工具 Hightouch 取用。

![](https://clickhouse.com/uploads/quintoandar_aug2026_image1_84033a1623.png)

*旧的 CDP 架构：事件网关的输出 topic 分成两路，热层由 Datazord 从 Postgres 服务聊天机器人，冷层则跑着 7×24 的 Databricks 作业。*

如 Bruno 所解释，这里有几个问题。第一，团队必须维护两套彼此独立的代码库——这是任何跑过 Lambda 架构的人都熟悉的税。第二，在冷路径上，海量重复事件意味着要不停地对 Delta 表执行 `MERGE INTO`。「每次都把这几百万条事件重复一遍，代价不只是钱，还有时间。」Bruno 说。第三，承载热层的那个 Postgres 实例，面对流经它的事件量，开始显得像是选错了工具。

「作为一套架构，它挺复杂的。」Bruno 说。「所以我们开始想，能不能把它简化、让它更快，并拥有这种高新鲜度、低延迟的架构，把所有这些信息都提供出去……就在那时我们发现了 ClickHouse。」

## 在 ClickHouse Cloud 上做合并

团队的答案是：不再把 Kafka topic 当作管道的终点，而是让事件网关直接写 ClickHouse。对着旧架构图，Bruno 逐一划掉变化的部分：「这个可以去掉，这个可以去掉，那个也可以去掉……然后我可以用 ClickHouse 支撑我们所有的分析查询。」

在新架构里，Hightouch 会向 ClickHouse 查询做用户激活，Datazord 也可以从 ClickHouse 而不是自己的 Postgres 提供 API 请求结果，响应依然保持在 1 秒以内。这样一来，landing zone、无休止的 `MERGE INTO`、以及第二套代码库都不再需要了。

Bruno 提到，QuintoAndar 更大的数据组织是在 Trino 上跑 Superset。他的团队一度担心自己会不会因此与其他人隔绝开来。实际上答案是不会。ClickHouse 的各类连接器让 Trino 和 Apache Spark 都能访问 CDP 的表；反方向上，ClickHouse 也能读取公司数据湖里的 Delta 表。「和这套技术栈集成对我们来说不是大问题。」他说。

![](https://clickhouse.com/uploads/quintoandar_aug2026_image3_678b99d857.png)

*CDP 团队正在落地的新技术栈：事件网关直接写入 ClickHouse，Superset、Trino 与 Spark 都能访问 CDP 的表。*

## 路障：「ClickHouse 在哪？」

ClickHouse 看起来完美契合。但随后就来了 Bruno 说所有工程师早晚都会遇到的那一刻：「你为架构挑了一个新组件，开始测试，效果非常好，然后你开始把它和所有第三方工具接起来……」

在 QuintoAndar，Hightouch 是市场部门运转的核心，负责把受众数据同步到投放营销活动的各个平台。市场团队想用它的 Customer Studio 功能，这样一来他们就能自建受众、切分用户、跑 A/B 测试、拼装多步骤的用户旅程。然而，当 Bruno 的团队去翻文档、确认 Customer Studio 支持哪些数据源时——Snowflake、Databricks、BigQuery、Redshift、Athena、Synapse、MS SQL Server、PostgreSQL、Greenplum、Microsoft Fabric——列表里却明显少了一个名字。

「ClickHouse 在哪？」Bruno 记得自己当时这么问。「它看上去像是那种能完美适配我们所有用例的绝佳方案，直到它不是了。」

Databricks 是 QuintoAndar 现有技术栈里唯一符合条件的引擎，但中央数据团队因为成本过高，已经决定弃用 Databricks SQL Warehouse，转而偏好 Trino 这类开源替代方案；而 CDP 团队想用的是 ClickHouse。可 Trino 同样不在支持列表里。

那就只剩一个选项：Postgres。巧的是，ClickHouse 刚刚推出了一项[新服务](https://clickhouse.com/cloud/postgres)，让团队能在同一套统一技术栈里跑分析型与事务型负载。Bruno 回忆说：「就在那时我们听说了 ClickHouse 的托管 Postgres 服务。」

## 缺失的那块拼图：ClickHouse Managed Postgres

把 Hightouch 接到 [ClickHouse Managed Postgres](https://clickhouse.com/cloud/postgres) 上，就等于让 Postgres 代表它去访问 ClickHouse。

> 「我们在 ClickHouse 上看到的所有优秀性能、低延迟，一切出色的地方，都通过 ClickHouse Managed Postgres 在 Hightouch 里用上了。那就是我们架构里缺失的那块拼图。」—— Bruno Brito，QuintoAndar 技术负责人

关键机制是 [pg_clickhouse 扩展](https://clickhouse.com/blog/introducing-pg_clickhouse)。他说安装配置很简单：创建扩展、创建指向 ClickHouse 的外部服务器（foreign server）、创建 schema、导入外部表（foreign table）。之后 ClickHouse 的表就能当作普通 Postgres 表来查询，join 和聚合会被下推执行，而不是被拖回 Postgres 里算。

![](https://clickhouse.com/uploads/quintoandar_aug2026_image2_818ed9562a.png)

*Hightouch 连接到由 ClickHouse 托管的 Postgres，Postgres 再把那些分析查询下推到 ClickHouse——而事件网关早就在把事件直接写进 ClickHouse 了。*

> 💡 **译注**：这里的「下推」是整件事成立的技术前提。`pg_clickhouse` 把 ClickHouse 的表映射成 Postgres 的外部表，Postgres 只做 SQL 解析与计划，真正扫描和聚合发生在 ClickHouse 侧，返回给 Postgres 的只是结果集。如果改成「先全量拉回 Postgres 再算」，那么把 9 亿条月度事件搬过网络本身就足以让这条路彻底不可行——所以外部表能不能下推，决定了这层兼容接口是可用还是摆设。

被问到从 Postgres 到 ClickHouse 再回来的这一趟往返对性能有什么影响时，Bruno 说可以忽略：「对 Hightouch 这个用例来说，完全没有影响。」

而且 Postgres 并不只是转发查询。Hightouch 的 Lightning Sync 功能会保存自己的状态（一张 planner 表、一张 audit 表），这样定时同步只需推送发生变化的部分，而不是每次都推整个受众。这些表就放在 Postgres 里、跑在 NVMe 存储上。一条连接最终干了两件事。

> 「它像 OLTP 数据库那样把数据持久化在 Postgres 里，但真正跑分析查询的是 ClickHouse。所以我们同时拿到了两边的好处。」—— Bruno Brito，QuintoAndar 技术负责人

## Managed Postgres 作为通用接口

对 QuintoAndar 来说，ClickHouse 托管的 Postgres 带来的最大好处之一是架构大幅简化。「ClickHouse 变成了一个即插即用的数据库，你可以把它接到任何支持 Postgres 的第三方工具上。」Bruno 说。

他补充说，这种简化并没有以放弃治理为代价：「并不是说 Postgres 就能访问你在 ClickHouse 里的所有东西。你仍然需要创建用户、角色，并在需要的时候授予你希望开放的权限。」

团队也因此能把 ClickHouse 的价值吃满，而不必为了满足单个集成的需求去额外付一套数据仓库或查询引擎的钱。如 Bruno 所说：「你可以真正发挥 ClickHouse 的威力，把它用到极致。」

被问到是否考虑过换掉 Hightouch 时，Bruno 说团队从来没走到那一步；他们可以继续用已有的方案。往后走，任何会说 Postgres 的工具都能以同样的方式访问 ClickHouse。「你依然能用上 ClickHouse，」他说，「即使你的某些合作方还没支持它。」

---

## 立即开始使用

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 $300 免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1683-get-started-today-sign-up&utm_blogctaid=1683)

---

## 总结

- **真正的瓶颈往往不是引擎，而是生态的兼容性。** QuintoAndar 已经把架构想清楚了，卡住落地的是一个第三方 SaaS 的支持列表；这类问题换引擎解决不了，加一层协议适配反而更便宜。
- **Postgres 兼容层是「以最小改动换取生态接入」的通用手段。** `pg_clickhouse` 的路径是外部表 + 下推，Postgres 只当查询入口与状态存储，重活留给 ClickHouse。代价是一条链路上多了一个进程，收益是任何 Postgres 客户端开箱可用。
- **Lambda 架构的成本常常藏在重复计算里。** 热层与冷层各维护一份逻辑、冷路径还要对 Delta 表反复 `MERGE INTO`，这些开销随数据量线性放大；把事件网关直接指向 ClickHouse 后，重复的事件流与重复的代码库一起消失。
- **简化架构与收紧治理可以同时做到。** 托管 Postgres 并不会自动继承 ClickHouse 的全部可见性，用户与角色仍需显式创建——这一点在多租户或受监管环境里是关键前提。
- **「一条连接干两件事」是这套方案容易被忽略的价值。** OLTP 状态表留在 NVMe 支持的 Postgres、OLAP 聚合下推到 ClickHouse，省掉的不只是钱，还有跨系统同步状态带来的一致性风险。

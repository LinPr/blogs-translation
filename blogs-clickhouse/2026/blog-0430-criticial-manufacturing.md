# Critical Manufacturing 如何用 ClickHouse 把实时智能带到车间地面

> 原文标题：How Critical Manufacturing uses ClickHouse to bring real-time intelligence to the factory floor
> 原文链接：https://clickhouse.com/blog/criticial-manufacturing
> 发布日期：2026-03-11

---

## 核心要点

- Critical Manufacturing 把 MES 的分析栈从 Microsoft SQL Server 迁到 ClickHouse Cloud，原本「有时要跑几小时」的历史查询变成**毫秒级返回**，实时看板第一次能跟上产线事件。
- 选型时他们评估过 Pinot、Druid、Databricks、Snowflake，结论是这些方案「都带着沉重的依赖和巨大的运维开销」，而 ClickHouse 单机当天就能跑通 Kafka 入表 + 物化视图。
- 关键优化有四项：ETL 改 **ELT**（指标定义出错时只改转换语句，不必重跑几小时的管道）、用 `ReplacingMergeTree` 吸收迟到事件与重复、用**反规范化**消掉十几个表的 join、用 **TTL** 自动管理数据生命周期。
- 收益不止于分析：ClickHouse 现在同时承担运营数据存储、可观测性（应用日志/指标/trace 经 OpenTelemetry 入仓）以及存 RAG 所需 embedding 的 AI 负载。
- 下一步是把 `Replicated*` 引擎与多副本部署做扎实，再走向分片；前提是「丢数据就是灾难」，因此迁移以可靠性为门槛。

## 导读

制造业的数据平台有一个特点：延迟不是体验问题，而是产量问题。看板卡住一分钟，可能意味产线空转、缺陷漏检，或者工程师在错误的方向上排查。这篇访谈的对象 Ricardo Magalhaes 是 Critical Manufacturing 的主任软件工程师，负责其 IoT 数据平台；他把 MES 称作「车间的神经系统」——每一次操作员动作、每一次质量测量、每一次物料移动都是事件，乘上机器、产线、厂区，就变成每分钟数百万条的洪流。文章按时间线讲了完整的一段迁移史：SQL Server 为什么撑不住、在 Reddit 上偶然看到 ClickHouse、一天的 POC 到全公司平台层、四项具体优化，以及尚未完成的 HA 路线图。读完你能拿到的是一份「从传统关系库迁到列式实时库」的真实决策记录，包括他们放弃了哪些候选方案、为什么。

---

## 摘要

Critical Manufacturing 用 ClickHouse 支撑实时分析与运营智能，把车间地面上的数十亿事件转换成亚秒级洞察。团队从 SQL Server 迁到 ClickHouse Cloud 之后，获得了基于 Kafka 的高速写入、实时看板与可扩展的分析能力，且额外开销极小。今天 ClickHouse 同时承载分析、数据存储、可观测性与 AI 负载，背后依靠 ELT、`ReplacingMergeTree`、反规范化和 TTL 等优化。

制造业没有暂停键。电商或 SaaS 的看板卡顿只是让人烦躁；工厂的看板卡顿，可能意味着产线闲置、缺陷从检验环节溜过去，或者工程师把宝贵的时间耗在追错误的根因上。只要团队拿不到做决策所需的准确、实时数据，哪怕一分钟的停机也可能损失数千美元。

这就是 [Critical Manufacturing](https://www.criticalmanufacturing.com/) 所处的世界。这家总部位于葡萄牙的全球化公司为半导体、电子、医疗器械和工业设备领域的高科技制造商构建企业级 MES（Manufacturing Execution System，制造执行系统）软件。它在数十个国家拥有 100 多家客户、全球数百套部署，平台支撑着那些把「实时」当作底线的工厂 7×24 小时运转。

「我们的分析能力直接影响客户的生产率与效率，」负责公司 IoT 数据平台的主任软件工程师 Ricardo Magalhaes 说。「我们一直在支撑从车间地面流上来的事件流。」

我们找到 Ricardo，聊了分析在 MES 中的角色、Critical Manufacturing 从遗留栈走向 [ClickHouse Cloud](https://clickhouse.com/cloud) 的历程，以及 ClickHouse 如何从单一分析场景扩展成贯穿整个业务的平台层。

## 工厂的「神经系统」

如果你在软件基础设施领域待过一段时间，大概听过大规模遥测管道、广告技术聚合和产品分析的故事。制造业是另一回事——不是因为它的数据密度更低，而是因为被观测的对象是物理的。

Ricardo 把 MES 描述为「车间地面的神经系统」。如果说 SAP 这类企业计划系统决定「造什么、什么时候造」，MES 就是生产真正落地的地方。它负责追踪每一个产品单元经过的每一道工序，管理设备与操作员，强制执行作业指导书与配方，并捕获那些决定最终产品是否可用的质量信号。

在医疗器械这类受监管行业，MES 同时还是合规与可追溯性的记录系统：哪种物料进了哪件成品、什么时候加工、过程中发生了什么——这些往往要在数年后仍能查得到。

对 Critical Manufacturing 而言，这构成了 Ricardo 所说的「一个巨大的数据挑战」。每一次操作员动作是一个事件，每一次质量测量是一个事件，每一次物料移动是一个事件。把它们乘到机器、产线、厂区的量级上，MES 就成了一股每分钟、每台机器都在产生的数百万事件的洪流。

「我们的分析层必须把这条数据火龙变成可行动的洞察，」Ricardo 说。「从基础设施角度这极其苛刻，而且它必须快。」

## 旧系统装不下了

Critical Manufacturing 旧的 analytics 系统跑在 Microsoft SQL Server 上。它稳定工作了多年，但随着公司规模扩大、客户预期变化，这套遗留方案已经无法扩展到现代需求。

按 Ricardo 的解释，今天的操作员对静态报表兴趣不大。他们要的是亚秒级查询的即时洞察；要能跨多条产线切片切块地探索、做年初至今的计算、看长期历史趋势，还要在车间地面情况变化时做临时的根因分析。「他们没有耐心等一份报表，」他说，「他们什么都不能等。」

与此同时，工业 4.0 的兴起把数据量不断推高：随着更多机器、传感器和工序上线，系统从数百万条记录被推向数十亿条。

结果是可以预料的。历史查询开始变得太慢——「有时候要几个小时」，Ricardo 说。实时看板难以跟上生产事件的节奏。调索引、调分区本身成了运维负担，团队为了维持系统可用，不停地跟聚合任务和数据维护工作打架。为了阻止进一步变慢而堆积的索引，又让存储成本节节攀升。

用 Ricardo 的话说，旧方案本身并没有哪里坏掉。「我们只是把它撑爆了，」他说。

> 💡 **译注**：为什么「历史查询要几小时」在 MES 场景里是致命的，而在报表场景里尚可忍受？关键在于两类负载的**并发形态**不同。月底跑一批报表，慢可以排队等；车间地面上的根因分析是**打断式**的：某台设备突然报警，工程师必须立刻回答「上一次出现同样信号是什么时候、当时改了什么」。这类问题没有排期，无法批处理，只能当场查出结果，否则产线要么停机等人，要么带病继续跑。SQL Server 这类行式 OLTP 库擅长的是按主键取几行，而不是在数十亿行上扫几列做聚合——索引堆得再多，也改变不了「每行都要读、大部分列都用不上」这个物理事实。

## 一切始于 Reddit……

到 2022 年，Critical Manufacturing 已经清楚自己需要另一种方案：能吞下事件流、能用亚秒级查询支撑实时看板、能扛住高容量聚合、在规模上仍然划算、并且好维护。

某天晚上，Ricardo 在刷 Reddit 时碰上一个 /r/dataengineering 的帖子，描述的问题跟他自己的几乎一样：规模化的[时间序列](https://clickhouse.com/resources/engineering/what-is-time-series-database)、[实时分析](https://clickhouse.com/resources/engineering/what-is-real-time-analytics)，以及一个跟不上的传统数据库。

当时 Ricardo 和团队正在评估「那几位常客」——Pinot、Druid、Databricks、Snowflake。各有长处，但按 Ricardo 的说法，「我们试过的每个方案都带来沉重的依赖和巨大的运维开销」。

帖子里有人留言：「试试 ClickHouse。」Ricardo 此前从没听过这个名字，但他复制了链接、给自己发了封邮件，第二天早上就下载了它。

「到午饭时间，我已经建好第一张 MES 表并灌进了生产数据，」他说。「到当天结束，我有了第一个[物化视图](https://clickhouse.com/docs/materialized-views)，能从 Kafka topic 里读、往 [`MergeTree` 表](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree)里写。我被震住了。」

在 SQL Server 上要跑几分钟的查询，在这里毫秒级返回。更妙的是上手「异常直白」，没有沉重依赖，也没有复杂配置。熟悉的 SQL 接口意味着团队不必从零重学一切。

「作为一个工程师，我确信对的工具不该跟你对着干，」Ricardo 说。「ClickHouse 完全契合我们做的事，它就是能用。」

## 从 POC 到平台层

那一天给团队带来了一个 POC，但按 Ricardo 的说法，「一天的测试不足以把全部筹码押上去」。于是他们做了一次正式评估——ClickHouse 依然突出。

[原生 Kafka 集成](https://clickhouse.com/docs/integrations/kafka)让数据从流式 topic 进入 ClickHouse 变得简单。[列式存储](https://clickhouse.com/resources/engineering/what-is-columnar-database)与[向量化查询执行](https://clickhouse.com/docs/development/architecture)在分析负载下给出稳定的性能。[压缩](https://clickhouse.com/docs/data-compression/compression-in-clickhouse)与 [TTL（time-to-live）](https://clickhouse.com/docs/guides/developer/ttl)策略带来了更好的存储效率与自动化的数据生命周期管理。[JSON 支持](https://clickhouse.com/docs/integrations/data-formats/json/overview)则让半结构化的事件负载不必每次都在 schema 上翻跟头。

几周后，他约了领导团队开会。他做了一个小原型——Kafka 在一头、ClickHouse 在中间、看板和查询在最上面——带着他们走了一遍。他的技术 VP 本就了解团队面临的挑战，当场就兴奋起来。会后 Ricardo 给了他 ClickHouse 查询界面的访问权限，让他自己动手玩。

「他被性能震住了，」Ricardo 说。「他能非常快地切片切块地看数据。他说：'这会改变游戏规则，它会改变我们做分析的方式。'」

有了技术上的信心与业务上的支持，ClickHouse 从 POC 走向生产，从分析起步，很快铺开到整个业务。

今天，ClickHouse 支撑着 Critical Manufacturing 用于历史数据与实时分析的运营数据存储。它存制造设备遥测，比如机器传感器数据与状态跟踪，也支撑车间事件与环境信号（空气质量、湿度、颗粒计数）之间的关联。

ClickHouse 内部还用于可观测性。应用日志、指标和 trace 通过 [OpenTelemetry](https://clickhouse.com/resources/engineering/opentelemetry-otel) 流入 ClickHouse，让团队有一个统一的地方去排查和监控那些需要 7×24 在线的系统。

随着公司在 AI 驱动能力上投入，ClickHouse 也开始在其中扮演角色：存储支撑产品内 RAG 系统的 embedding。

「我们从一个分析问题开始，」Ricardo 说。「现在，ClickHouse 到处都是。」

## 一路上的关键优化

团队把 ClickHouse 灵活地部署在各种环境里，既支持云也支持本地安装，以满足不同制造商的诉求。他们还做了一系列关键优化，把性能与效率拉到最大。

一个大的转变是从 ETL 转向 ELT。在旧系统里，转换发生在加载之前。指标定义里一个 bug 就可能迫使团队从头重跑聚合管道，有时要花几小时甚至几天。改用 ELT 之后，他们保留源数据、把转换推到 ClickHouse 里在后面做。「你只要改对转换，就完事了，」Ricardo 说；他还补了一句，「ELT 只有在数据库快到能在查询时做转换时才成立——这正是 ClickHouse 的超能力之一。」

第二项优化是用 [`ReplacingMergeTree`](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree) 管理迟到事件与重复数据——这两者在制造业都很常见，设备可能掉线、重连后成批补发数据。通过仔细设计排序键，团队可以同时维护状态表（某个实体的当前状态）与历史表（完整审计轨迹），而把去重的机制交给 ClickHouse。

他们还大幅采用[反规范化](https://clickhouse.com/docs/data-modeling/denormalization)，以避开 join 密集的关系型查询模式。按 Ricardo 的解释，制造数据天然是关系型的，需要十几个以上 join 的查询很常见。但列式分析系统并不总是喜欢这种形状。团队通过把关系上下文嵌进 JSON 字段、在查询时再取值，消除了多表 join，既提升了性能也简化了开发者体验。

最后，[基于 TTL 的生命周期自动化](https://clickhouse.com/docs/guides/developer/ttl)取代了一堆手工任务和脚本。热数据保持快速可访问，更老的数据可以自动过期或转移到更便宜的存储。在数据保留、可追溯性与成本控制都很重要的环境里，这种内建的生命周期管理消掉了一大块运维负担。

## 下一步：规模化的高可用

进入 ClickHouse 之旅几年之后，Critical Manufacturing 仍有事情要做。Ricardo 提到，公司还在把负载从 SQL Server 迁往 ClickHouse，而这里有一条硬性要求：「如果丢了数据，那就是灾难。」

路线图上的下一项是更高的可用性与韧性。这意味着要迁移到 [`Replicated*` 表引擎](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replication)，建立对多副本部署的信心，然后随着部署规模与客户需求的增长，扩展到分片与复制模式。

对 Ricardo 来说，贯穿始终的主线和他在 Reddit 上发现 ClickHouse 那天一样。制造业正变得更互联、更被测量、更数据驱动，每一台设备、每一台机器、每一个生产批次都在产生值得捕获的信号。「负载在真正地迁移，边界在模糊，」他说。

机会在于：当这些信号变得可访问之后，你能用它们做什么。而在一个工厂永不停转的世界里，它背后的数据平台也不能停。

---

## 开始使用

想看 ClickHouse 在你的数据上跑得怎么样？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-97-get-started-today-sign-up&utm_blogctaid=97)

---

## 总结

- **换库的触发点不是「旧库坏了」，而是「负载形态变了」**。SQL Server 在事务型负载上工作了很多年，真正压垮它的是亚秒级交互式探索、跨产线切片、年初至今计算这几类**分析型**访问模式；Ricardo 自己明确说「我们只是把它撑爆了」。
- **POC 成本极低，是 ClickHouse 这类单二进制系统的结构性优势**。一天之内建表、灌生产数据、接 Kafka、跑通物化视图——「没有沉重依赖」这一点直接决定了它能在候选名单里胜出，而不是靠 benchmark 数字。
- **四项优化其实都在解决同一个问题：把工作推迟到查询时，但前提是查询足够快**。ELT 推迟转换、TTL 推迟清理、反规范化推迟 join、`ReplacingMergeTree` 把去重推迟到 merge——这四件事在慢库上都做不了。
- **反规范化在制造场景里是必需而非偏好**。制造数据天然关系型，动辄十几个 join，列式引擎对此不友好；把关系上下文塞进 JSON 字段再在查询时取值，是用一点解析开销换掉整片 join。
- **HA 是尚未完成的另一半**。迁移的硬门槛是「丢数据就是灾难」，所以他们在多副本、`Replicated*` 引擎、分片上采取的是保守推进的节奏，而不是一次性切完。
- 一句话：当一个数据平台的延迟直接对应产线停机成本时，「快」不再是优化项，而是选型的准入条件。

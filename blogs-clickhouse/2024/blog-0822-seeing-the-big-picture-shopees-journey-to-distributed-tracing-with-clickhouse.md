# 看见全局：Shopee 用 ClickHouse 做分布式追踪的历程

> 原文标题：Seeing the Big Picture: Shopee’s Journey to Distributed Tracing with ClickHouse
> 原文链接：https://clickhouse.com/blog/seeing-the-big-picture-shopees-journey-to-distributed-tracing-with-clickhouse
> 发布日期：2024-06-13

---

## 核心要点

- Shopee 用 ClickHouse 在**几十个集群**上支撑分布式追踪，服务了**数百个内部项目**，四年前开始落地。
- 关键指标：单台 ClickHouse 服务器只用 **20 个 CPU 核心**就做到每秒写入 **300 万行**，压缩比 **1:8**，且未做任何调优。
- 在 SSD 上、单实例数据量超过 **300 亿行**时，按 trace ID 检索一条链路只需**数秒**。
- 选型对比中 ClickHouse 在**性能、兼容性（MySQL 协议与 JDBC）、成本**三方面胜过 Elasticsearch——这正是放弃 Elasticsearch 的直接原因。
- 集群按负载分成四类：MPP + SSD、MPP + HDD、存算分离（Apache OZone 作 S3 兼容存储）、冷热分层。
- 追踪直接解决过五类线上问题：118 秒的慢查询、Kubernetes DNS 缓存导致的错误路由、分布式 JOIN 开销、DDL 超时、物化视图引发的 INSERT 失败。

## 导读

Shopee 在 2020 年交易量暴涨后，每天收到大量关于延迟、失败、响应不一致的用户反馈，而原有的 Druid、Hive、Presto 都撑不住这种带异步语义的追踪数据。他们最终用已经在用的 ClickHouse 自建了一套分布式追踪，配了 Manager、Gateway、Console、Monitoring 四个自研服务，并把集群按负载分成四类。这篇客户案例讲的是选型理由、集群形态、追踪实现方式，以及五个真实排障故事——对准备用 ClickHouse 存链路数据的人，这是一份少见的、带具体数字的一线记录。

---

> “采用 ClickHouse 提升了我们的数据分析能力，高效且低成本地支撑了内部团队不断增长的需求。”
> **Frank Chen，Shopee 资深 OLAP 工程师**

<iframe width="768" height="432" src="https://www.youtube.com/embed/_BVy-V2wy9s" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

作为东南亚领先的电商平台，[Shopee](https://shopee.com/?utm_source=clickhouse) 每天要处理数百万笔交易和巨量数据。要保证运营顺畅、用户体验到位，理解系统性能并快速定位问题就变得至关重要。

四年前，Shopee 工程师 Frank Chen 与他的团队已经意识到平台高速增长带来的挑战。他们更早之前就引入了 ClickHouse 作为 OLAP 数据库管理系统，在它被广泛采用、服务于各类业务需求之后，团队决定用 ClickHouse 来实现一项叫「分布式追踪」的技术。从那以后，这套系统支撑了数百个以保障高性能与高可靠性为目标的内部项目，彻底改变了 Shopee 的数据管理与系统可观测性做法。

“采用 ClickHouse 提升了我们的数据分析能力，高效且低成本地支撑了内部团队不断增长的需求。”Frank 说。

## 把问题看清楚

在复杂的微服务架构里高效管理数据绝非易事。分布式追踪这项技术通过监控并跟踪请求在系统内各个服务之间的流转来提供可见性。这种可见性对快速识别和解决性能瓶颈或错误、保证系统平稳运行是不可或缺的。

对 Shopee 来说，分布式追踪提供了数据在电商平台上如何流动的纵深视图。这些实时洞察让数百名内部用户能准确定位延迟或失败究竟发生在哪一环，据此做出有依据的决策并实施修复，从而提升平台整体的性能与可靠性。

## 越来越大的挑战

2020 年，Shopee 在新冠疫情的部分推动下高速增长。随着日交易量激增，平台工程师面对的关于延迟、失败和响应不一致的用户询问越来越多——这些问题若不解决，会严重影响用户体验与运营效率。

数据工程团队意识到，Shopee 现有的数据管理方案已不足以应对当时所面临的规模与复杂度。要弄清根因，需要能够高效处理海量数据与异步流程的细致诊断能力。他们决定开发一套更健壮、更可扩展的方案来维持并改善服务质量——这套方案要能给出系统性能的完整洞察，帮助 Shopee 的工程师更有效地管理数据。

## 用对工具

在寻找合适方案的过程中，Frank 和团队评估了多个数据库管理系统。他们此前依赖过 Druid、Hive、Presto 这类数据库引擎；这些系统在某些方面确有优势，但在支持分布式追踪那些细致需求上存在具体局限、力有未逮。

在把 ClickHouse 引入作为 OLAP DBMS 并体验到它的强项之后，他们决定进一步挖掘它的潜力。大量测试与对比显示，ClickHouse 在三个关键方面优于 Elasticsearch 等方案：性能、兼容性，以及大规模运行时的成本效益。

“ClickHouse 非常快，尤其擅长处理高基数计算，查询响应迅速，”Frank 说。“与 Elasticsearch 不同，ClickHouse 支持 MySQL 兼容的 SQL 和 JDBC，对熟悉这类数据库的用户来说学习曲线更低。而且它的硬件要求更低，内存与磁盘消耗都更省。”

ClickHouse 的开源属性也起了作用。它不仅契合 Shopee 的工程理念，还让团队可以改造并改进数据库以适配自身具体需求。这种灵活性增强了工程师之间的社区感与共同创新的氛围，帮助他们一起解决棘手的数据处理问题。

> 💡 **译注**：为什么「高基数计算」会成为追踪场景的胜负手？追踪数据的主键是 trace ID 和 span ID，几乎每条都不同，基数接近行数本身——这正是倒排索引型系统最难受的地方：它要为每个唯一值维护索引项，索引体积可能超过原始数据。ClickHouse 的做法是不建这种逐值索引，而是靠列存 + 稀疏主键索引 + 向量化扫描，用「扫得快」换取「索引小」，所以在 trace ID 这种超高基数列上反而更省更稳。

## 落地 ClickHouse

这次落地涉及 Shopee 基础设施的多个组件，并开发了若干全托管的 ClickHouse 服务，以保证数据处理效率与工程师可用的系统可观测性：

- **ClickHouse Manager**：简化资源分配与集群部署，确保每个服务拿到所需的算力与存储。
- **ClickHouse Gateway**：作为所有入站查询的入口，把查询高效路由到合适的集群，以获得精确而快速的处理。
- **ClickHouse Console**：提供基于 Web 的查询管理界面，让工程师可以方便地做即席查询、管理数据。
- **ClickHouse Monitoring**：为 ClickHouse 基础设施提供实时监控与告警，其中也包含追踪数据流、快速定位性能问题的分布式追踪能力。

![shopee-diagram.png](https://cms.clickhouse-dev.com:1337/uploads/shopee_diagram_267fe63c2f.png)

Shopee 的 ClickHouse 基础设施核心是数十个 ClickHouse 集群，包含若干种针对不同数据处理需求优化的集群类型：

- **ClickHouse MPP SSD on K8S**：在 Kubernetes 环境中对 SSD 存储做大规模并行处理（MPP），用于高优先级任务的快速数据处理。
- **ClickHouse MPP HDD on K8S**：用 HDD 存储承载对时效要求较低的任务，在不牺牲功能的前提下利用其成本优势。
- **ClickHouse Computing and Storage Separation on K8S**：借助 ClickHouse 的零拷贝特性把计算与存储资源分离，实现可扩展、灵活的资源分配。Shopee 用 Apache OZone 作为 S3 兼容的存储服务，利用其 HDFS 集成做高效的数据管理。
- **ClickHouse Cold & Hot Separation Storage**：把数据分为频繁访问（热）与较少访问（冷）两类来优化存储，在降低开销的同时提升性能。

落地 ClickHouse 是个细致的过程，需要周密的规划与执行。对数百名内部用户而言，最终结果是一套健壮的系统——它不仅解决了短期需求，也为未来的可扩展性打下了坚实基础。

## 分布式追踪的实际运作

Shopee 对 ClickHouse 的落地带来了巨大影响。借助分布式追踪，工程团队可以实时监控并优化数据流，对系统运行的可见性让他们能快速识别并解决瓶颈。

具体做法如下：

- **Trace 与 Span 管理**：Shopee 用唯一标识符来有效监控查询。每条 trace 由多个 span 组成，每个 span 代表查询中一个独立的工作单元。通过管理这些 trace 与 span，工程团队可以跟踪每个请求的生命周期，定位延迟或错误发生在何处、为什么发生。
- **上下文传播**：在不同服务和线程之间维持追踪上下文至关重要。Shopee 确保追踪上下文在请求流经各个微服务时被一致地传播。这种连续性使得整条请求路径都能被完整观察，问题定位更容易。
- **数据存储与处理**：Shopee 用 ClickHouse 的系统表和物化视图来高效处理数据。系统表存储内部状态与日志，物化视图提供预计算结果以加速查询处理。这样的组合既保证了数据被高效存储，也保证它能随时用于实时分析。

“我们现在只用 ClickHouse 服务器上的 20 个 CPU 核心就能做到每秒写入 300 万行，在完全不做调优的情况下达到 1:8 的压缩比，”Frank 说。“对于存在 SSD 上的数据，在单个 ClickHouse 实例上从超过 300 亿行的数据集里检索某个特定 trace ID，耗时只有数秒。”

## 真实收益

分布式追踪帮助 Shopee 识别并解决了各式各样的问题，带来了系统性能与可靠性的显著提升。

### 1. 定位瓶颈

有一次，Shopee 发现某个查询的响应时间是 118 秒。借助分布式追踪，他们判定这段时间的大部分花在 ClickHouse Gateway 一侧，而不是 ClickHouse 一侧。进一步排查发现，是客户端向 ClickHouse 发送数据的速度太慢。在客户端启用数据压缩后，传输载荷变小，响应时间也随之加快。

### 2. 解决网络问题

Shopee 收到过查询响应不一致的反馈。其中一例里，追踪日志帮助他们查明某个请求因为 Kubernetes 中的 DNS 缓存问题被错误路由。修复 DNS 缓存问题后，查询被正确路由，数据处理链路的完整性与准确性得以维持。

### 3. 理解分布式 JOIN

分布式 JOIN 的复杂度会给系统资源带来压力。分布式追踪把这类 JOIN 的执行过程清晰地可视化出来。通过调整相关设置，Shopee 的工程师得以简化这一过程，发出的子查询更少，整体性能提升。这项优化让查询更简单、更高效。

### 4. 诊断查询超时

分布式追踪帮助 Shopee 团队发现并修复了 DDL 超时问题。例如，追踪日志显示某台数据库服务器处理查询比其它节点更慢。进一步排查发现，延迟来自该节点上一个阻塞的 DDL 操作。解决这个瓶颈后，数据操作变得更顺畅、更可靠。

### 5. 排查物化视图

用户有时反馈他们的 INSERT 查询失败，而报错看起来与目标表毫无关系。Shopee 的分布式追踪日志显示，这些失败实际上是物化视图内部的问题引发的。诊断并修复这些问题后，Shopee 的数据写入过程变得更可靠、更高效。

> 💡 **译注**：为什么物化视图的报错会「看起来跟目标表无关」？因为物化视图本质是挂在目标表上的 INSERT 触发器，插入目标表时由它向视图表写入。一旦视图的 SELECT 里有类型转换、除零或者字段缺列，报错栈里出现的是视图的中间表达式，而用户写的是另一张表。排障时把「这张表上挂了哪些物化视图」当成第一嫌疑，比顺着报错信息猜要快得多。

“ClickHouse 是一个超快、强大的分析型数据库，能帮用户降低硬件成本，”Frank 说。“它的通用性足以覆盖从欺诈检测、用户行为分析到日志与指标存储的多种场景。在很多场合，它甚至可以替代 MySQL 这类传统数据库，或者 Elasticsearch 这类搜索引擎。”

## 为规模而建

随着 Shopee 持续扩张其电商平台——覆盖东南亚近十几个国家和地区、承载数百万笔交易——分布式追踪让它的工程师能够掌握性能状况、保证平稳运营。ClickHouse 在公司的数据管理乃至整体商业成功中都是关键一环，让 Shopee 能在不牺牲质量的前提下承接更多交易。

“四年前我们因为速度和性能选择了 ClickHouse，”Frank 说。“从那以后，它已经成为我们所有数据应用的骨干。”

Shopee 与 ClickHouse 的故事才刚开始。以 ClickHouse 的开源数据库作为数据管理系统的核心，Shopee 已具备持续扩张与创新的条件。想进一步了解 ClickHouse 如何提升贵公司的数据能力，可以[下载 ClickHouse](https://clickhouse.com/docs/en/getting-started/quick-start)，加入我们不断壮大的开发者社区。

本次演讲的幻灯片可以在[这里看到](https://github.com/ClickHouse/clickhouse-presentations/blob/2b0ef2914ff594c0a0f8800d5150e5b31323be98/meetup105/Shopee%20-%20Distributed%20Tracing%20in%20ClickHouse.pdf)。

## 总结

- **追踪数据的主键是超高基数列**：trace ID 与 span ID 几乎逐行唯一，倒排索引型系统在这里代价最高，而 ClickHouse 的列存 + 向量化扫描路线反而更省、查询更快。
- **规模数字可以作为容量规划的参照**：20 核 ≈ 3M 行/秒写入、1:8 压缩比、单实例 300 亿行上按 trace ID 检索数秒级——这三项放在一起，大致能推算出自己场景需要的节点数与磁盘。
- **把集群按负载分类比堆一个通用集群划算**：SSD 跑高优先级、HDD 跑低时效、存算分离换弹性、冷热分层压成本，四类各司其职。
- **四类自研组件是配套的**：Manager 管资源、Gateway 管路由、Console 管交互、Monitoring 管观测——没有 Gateway 和 Manager，多集群会迅速变成运维负担。
- **排障经验值得直接抄走**：客户端不压缩会让 Gateway 侧耗时占比畸高；Kubernetes 的 DNS 缓存会静默造成错误路由；DDL 超时要先看单节点阻塞；INSERT 报错先怀疑挂在上面的物化视图。
- **适用边界**：这篇是客户案例，没有给出集群规格、分片副本策略和具体表结构；数据是 Shopee 自身口径，直接对标自己的负载时需按行宽和查询模式重新测算。

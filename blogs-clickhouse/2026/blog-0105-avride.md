# 用 ClickHouse Cloud 驱动 Avride 的自动驾驶车辆分析

> 原文标题：Powering self-driving vehicle analytics at Avride with ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/avride
> 发布日期：2026-07-30
> 原文作者：ClickHouse

---

## 核心要点

- Avride 用 ClickHouse Cloud 作为自动驾驶车辆与配送机器人车队的**数据底座**，支撑全公司的索引、指标与分析。
- 从 Apache Iceberg 迁走后，索引查找延迟从 **10–20 秒**降到**1 秒以内**，热连接上**低于 100 毫秒**；摄入延迟从**数小时乃至数天**降到**数秒**。
- 旧方案下 Iceberg 要求数据副本与原件各自保存，PB 级规模下每个新增机器人都在让存储成本翻倍；ClickHouse 不再托管底层 payload，重复存储问题被消除。
- 三位核心成员合计有约**三十年** ClickHouse 实战经验（都出身 Yandex），但仍选择 ClickHouse Cloud 而非自建，理由是可运维性与**存算分离**。
- ClickHouse 出现在架构的几乎每一层：既是记录所有行程数据位置的索引层，也是存放指标的数仓，还支撑 Aviz 回放工具与 C++ 性能剖析。
- 未来计划引入查询配额（query quotas），在车队扩张时保护生产负载。

## 导读

这是一篇有技术含量的客户案例：Avride 并不是「用 Postgres 扛不住了」那种迁移，而是把 Apache Iceberg 这个元数据/索引层换掉。真正的问题也不在查询能力，而在 Iceberg 的乐观并发模型假设写入是串行的——车队规模一上来、几十个团队同时写索引，摄入就退化成小时级。文章把「旧方案的四个具体病灶」（并发写入、查找延迟、各自为政的缓存、数据必须存两份）与「换掉之后的具体数字」一一对应，最后解释了为什么一群 ClickHouse 老手反而选了托管服务。

---

在任何一分钟里，Avride 的一辆自动驾驶车辆都会产生数千个数据点：从摄像头、激光雷达到温度传感器和自动驾驶进程。如何捕获、存储这些数据，并让工程师能快速取用，是每天都要面对的挑战，而这个挑战会随着不断扩大的自动驾驶载客车辆与配送机器人车队持续放大。

2025 年 12 月，该公司在达拉斯市中心[上线了商业 robotaxi 服务](https://www.forbes.com/sites/alanohnsman/2025/12/03/uber-launches-robotaxi-service-in-dallas-with-waymo-rival-avride/)，可通过 Uber App 预约，这使它成为全球最早运营自动驾驶网约车服务的公司之一。截至目前，Avride 的机器人已在美国通过 Uber Eats 和 Grubhub 完成数十万笔订单。

ClickHouse 位于 Avride 数据基础设施的中心：它为所有行程数据提供索引层，充当分析数仓，还支撑公司内部大量工具。它怎么走到这个位置的，是一个「旧系统撑不住了、解决了一个棘手的工程问题、最终建成了全公司都依赖的东西」的故事。

我们与 Avride 数据与分析团队的 Andrey Mironov、Dmitry Kaluzhny 和 Kirill Konchenko 聊了聊他们是怎么完成这次迁移的——以及为什么，尽管他们合计的 ClickHouse 经验可能比地球上几乎任何团队都多，他们仍然选择在 AWS 上跑 [ClickHouse Cloud](https://clickhouse.com/cloud)。

## 车队数据的地基 {#a-foundation-for-fleet-data}

Avride 的数据管道始于车辆本身。汽车和配送机器人产生传感器读数、硬件遥测与事件流，它们被持续上传到对象存储。

从那里，数据分流进两条管道：一条是仿真管道，在虚拟环境中回放并分析行程；另一条是处理管道，从路上真实发生的情况中提取指标。两条路径分别产出离线指标和在线指标，最终汇入 [Grafana](https://clickhouse.com/docs/integrations/grafana) 及其他可视化工具。

![](https://clickhouse.com/uploads/Avride_Customer_Story_5e25270be8.jpg)

*Avride 的数据管道，ClickHouse 用于索引与指标。*

今天，ClickHouse 出现在架构建的几乎每一个阶段——既是追踪所有行程数据所在位置的索引层，也是存放由这些数据流出的指标的数仓。这个选择有很深的渊源：Andrey、Dmitry 和 Kirill 都在 ClickHouse 上工作了近十年，可以追溯到他们在 Yandex 的时候——ClickHouse 和 Avride 的技术都源自那里。

不过，事情并非一直如此。当团队需要为数据基础设施寻找新的地基时，ClickHouse 是顺理成章的答案。

{{< figure src="/images/posts/clickhouse/blog-0105-avride/01-flow.svg" caption="两条管道各自产出指标：仿真管道回放行程得到离线指标，处理管道从真实行驶中提取在线指标，两者都落到 ClickHouse 并供 Grafana 查询；索引层则负责回答「某辆车某段时间的数据放在哪个对象存储里」。" >}}

## Iceberg 带来的问题 {#the-iceberg-problem}

有几年时间，Avride 用 [Apache Iceberg](https://clickhouse.com/resources/engineering/apache-iceberg) 作为其 [Parquet](https://clickhouse.com/resources/engineering/columnar-storage-formats) 文件之上的元数据与索引层。每一次索引查询——按机器人和时间戳——都必须找出「包含某台机器人在某个时间戳下数据」的全部 parquet 文件。考虑到公司大量既有基础设施都是围绕 Spark、PyArrow 和 AWS 构建的，Andrey 说：「挑我们已知能用的东西，是很自然的选择。」

但随着 Avride 车队扩张，这套设置开始显露极限。「痛点不是 Iceberg 做不了分析，」Andrey 说，「痛点是我们的元数据层开始限制整个公司扩张和快速找数据的能力。」在他们的机器人车队背后，Avride 需要改善延迟，才能支撑 ML 训练、仿真回放和工程师的排障——这就是他们转向 ClickHouse 的原因。

核心问题在于 Iceberg 的摄入模型假设数据是顺序写入的，而不是并行的。「Iceberg 用了一种叫乐观并发的模型，」Andrey 解释，「它假设没有人在并行插入数据——但通常你就是在并行插，于是它扩展不了。」相比之下，ClickHouse 的共识模型原生处理并行写入。随着更多车辆上线、更多工程师需要同时查询索引，摄入成了瓶颈。本该在几分钟内可供分析的数据，要花上几小时，有时是几天。

查找性能同样难受。找出某台机器人在某个时间窗内的数据（团队称之为一个「scene」），耗时可能在 10 到 20 秒之间。单看似乎还能忍，但乘以一个有成打团队需要不断查询行程数据的工程组织，延迟就累积起来了。各团队的应对方式是在索引之上自建缓存层，「每层都略有不同，每层都有自己的维护税，」Andrey 说。结果是一个碎片化、难以管理的格局，而随着车队增长只会更糟。

Iceberg 处理数据所有权的方式还存在一个结构性问题。因为 Iceberg 会完全接管任何加入其中的数据，而 Avride 又想独立保存原件，唯一的解法就是把所有东西都复制一份。每新增一台机器人就意味着更多数据，而在 Iceberg 之下，这些数据必须存两份。到了 PB 级规模，这种重复存储的成本会随着每一辆上路的车复利增长。

> 💡 **译注**：「必须存两份」不是实现懒惰，而是湖仓格式的架构后果。Iceberg 一旦接管某批文件，就会在元数据里登记并可能重写、压实（compaction）它们——你无法再假设磁盘上那份字节永远是你写进去的样子。想让原始传感器数据保持不可变、可重放，就只能另外留一份。所以在 PB 级规模下，「元数据层」这个看似轻量的角色，实际会以存储成本的形式向整个数据湖收税；换掉它省下的钱，往往比查询提速更可观。

## ClickHouse 给出的可扩展方案 {#a-scalable-solution-in-clickhouse}

用什么替代 Iceberg，用 Andrey 的话说，「不用纠结，是显而易见的选择」。

Dmitry 指出，这个决定并不是简单地把 ClickHouse 整体照搬过来。Avride 以 ClickHouse 作为存储与查询引擎、以 [S3](https://clickhouse.com/docs/integrations/s3) 作为底层对象存储，自建了一套索引方案。「我们用一套构建在 ClickHouse 和对象存储之上的自研方案替换了 Iceberg，」Dmitry 说。

在新设置下，过去要 10 到 20 秒的「最坏情况」索引查找现在 1 秒以内返回——而在热连接上低于 100 毫秒。各团队为绕行而搭的缓存层，大多已无必要。「比之前快了若干个数量级，」Andrey 说。

摄入延迟——从数据产生到可被使用的时间——「大幅下降」，Andrey 说，「从 Iceberg 时的几小时甚至几天，降到 ClickHouse 的几秒」。对一个团队不停查询行程数据的工程组织来说，这些省下来的小时会快速累积。

ClickHouse 还消除了重复问题。因为它不像 Iceberg 那样接管底层 payload，Avride 可以在不复制对象存储中原始数据的前提下，为元数据与索引维护单一事实来源。这些节省会随着车队每新增一辆车而叠加。

另一个额外收益是多位置支持。在 Iceberg 之下，Avride 必须为每个存储位置查询各自的表安装，才能找出某份数据住在哪里。用上 ClickHouse，索引是统一的。「现在我们可以立刻回答：数据存在哪儿？」Andrey 说，「它可能存在于多个位置，你可以挑一个地理上离你更近的，或者按其他标准更合理的。」

## 为什么 Avride 选择 ClickHouse Cloud {#why-avride-chose-clickhouse-cloud}

Andrey、Dmitry 和 Kirill 清楚大规模运行 ClickHouse 需要什么——他们三人合计有约三十年的 ClickHouse 实操经验。正因如此，他们选择用 [ClickHouse Cloud](https://clickhouse.com/cloud) 而不是自建，才格外有说服力。

Andrey 在 Yandex 时，那里有一整队 DevOps 工程师专门负责维护集群。「大规模跑 ClickHouse 是件相当艰巨的事，」他说，「对我们这个规模的公司来说，那不可持续。」在 Avride，用于管理集群的工程产能，花在真正让业务差异化的地方更有价值。「我很高兴有人能把它做得更好，」他补充。

除了降低运维开销，还有两项技术特性让 ClickHouse Cloud 格外有吸引力。第一是[存算分离](https://clickhouse.com/docs/guides/separation-storage-compute)——这在单机跑 ClickHouse 时是做不到的。随着更多车辆和数据源上线、查询负载增长，Avride 可以独立扩缩这两侧，在成本与性能之间优化，而不被固定容量锁死。

第二是 [ClickHouse Cloud SQL console](https://clickhouse.com/docs/integrations/sql-clients/sql-console)。「这个 Web UI 真的很好用，」Kirill 说，「我个人每天都用，很多开发者每天也只用它来查东西。」对一个横跨全公司的数据工具来说，这种易用性很重要。查询门槛越低，团队能榨出的价值越多。

## 从工程师到高管的影响 {#impact-from-engineers-to-executives}

今天，Avride 几乎所有团队都在用 ClickHouse。感知、运动规划、定位和地图等工程团队都通过 ClickHouse 支撑的索引查询行程数据；仿真团队通过它跑离线指标；运维团队用它实时监控车队健康度。从业务拓展团队的市场与销售，到 Avride 的 CEO，决策背后依赖的洞察最终都可追溯到 ClickHouse。

「很难想到有哪个团队在某个环节不用 ClickHouse，」Kirill 说。

一些最有意思的用例远超出常规分析。Avride 有个内部工具叫 Aviz，让工程师回放一段行程来排查车辆行为——本质上是一台「车辆在某一刻经历了什么」的时间机器。行程与配送派单的调度数据也在这里存储和查询，让团队能重建任意订单的完整生命周期。

最独特的用例之一是 C++ 性能剖析。Avride 车辆上运行的每一次操作都会产生执行 trace，记录进入了哪些代码路径、在何时、持续多久。这些数据流入 ClickHouse，管道开发者查询它以定位性能回退、排查自动驾驶的延迟问题。这是个不那么常规的用例，但它受益于同样的特性——快速摄入、快速查找，以及能高效处理高基数数据的[列式存储](https://clickhouse.com/resources/engineering/what-is-columnar-database)格式。

在所有这些用例背后，数据量都不小。每辆车每分钟产生数千个数据点，从硬件传感器读数到自动驾驶事件再到调度更新，某些指标每秒采集多次。乘以一支在多座城市运营且不断扩张的车队，这些数据会迅速累积。

> 💡 **译注**：用 trace 数据做 C++ 性能剖析，和用它做可观测性是两件事：前者要按「某次执行的完整调用链」把分散在多台车、多个时间点的 span 聚回来，本质上是高基数时间序列上的**点查 + 聚合**。这类负载在行式库里通常要建一堆二级索引，而在列式存储里靠排序键与跳数索引就能做到——这也是为什么 Avride 强调「高基数处理能力」而不是「查询语言好写」。

## 面向增长的默认选择 {#the-default-choice-for-growth}

展望未来，团队计划引入查询配额（query quotas），在使用量增长时保护生产负载。车队在扩张，意味着更多数据、更多工程师查询它，以及支撑这一切的系统承受更大压力。

有了 ClickHouse Cloud，这个地基已经为增长做好准备。最初只是针对元数据与摄入问题的一次定点修复，如今已成为整个公司的首选数据平台，被托付了从实时车队运营到 C++ 剖析再到高管看板的一切。随着新挑战与新用例出现，Avride 有一个熟悉的伙伴来保证速度、可靠性与可扩展性。正如 Dmitry 所说：「ClickHouse 是我们的默认选择。」

## 总结

- **换掉的是索引层，不是数据库**：Avride 用「ClickHouse + S3」自建索引方案替代 Iceberg，元数据与 payload 分离，才同时拿到低延迟与低存储成本。
- **关键数字**：索引查找 10–20 秒 → <1 秒（热连接 <100 毫秒）；摄入延迟数小时/数天 → 数秒；PB 级规模下消除了数据双份存储。
- **并发症往往比主症更贵**：几十个团队各自搭缓存层、各付维护税，是 Iceberg 时期隐性的组织成本；统一索引后这些绕行方案基本消失。
- **经验越深越倾向托管**：三人约三十年 ClickHouse 经验，仍然选择 Cloud，理由是可运维性与存算分离——这两点在小规模自建时体现不出来，在车队持续扩张时才成为瓶颈。
- **适用边界**：这是「元数据/索引 + 数仓」的双重负载，写入以并行追加为主；如果你需要频繁的原地更新或跨表强事务，仍应交给 OLTP 系统，而不是把 ClickHouse 当通用数据库用。

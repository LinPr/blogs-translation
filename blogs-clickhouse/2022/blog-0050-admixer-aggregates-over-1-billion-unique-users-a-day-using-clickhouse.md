# Admixer 用 ClickHouse 每天聚合超过 10 亿独立用户

> 原文标题：Admixer Aggregates Over 1 Billion Unique Users a Day using ClickHouse
> 原文链接：https://clickhouse.com/blog/admixer-aggregates-over-1-billion-unique-users-a-day-using-clickhouse
> 发布日期：2022-07-12
> 原文作者：Vladimir Zakrevsky

---

## 核心要点

- 每天插入约 **1000 亿**条记录，峰值超过**每秒 100 万**条；每天可聚合**超过 10 亿**独立用户。
- 存储演进路径是 **MSSQL → Azure Table Storage → ClickHouse**；离开 Azure 的原因是它按事务数和数据量计费，规模一大就不划算。
- 主集群 **15 台服务器**（40 线程、128GB 内存、SSD），另有 6 台同规格服务器组成独立集群专跑独立用户统计。
- 写入链路从早期「EventsProcessor 并行写多张表」改成 **Buffer → Null 表 → Materialized View**，并在评估 v21.11 的 async inserts 能否替代 buffer 表；事件队列先用 Redis（重启丢事件、易积压）、再试 Kafka（当时驱动对数组有 bug），最终自研**落盘在每个 EventHandler 本地磁盘**的队列。
- 独立用户计数用 **AggregatingMergeTree** + 内置 HyperLogLog：3 台服务器就能在约 12 个切片上算出每天 10 亿 uniques。
- 复制方案**不用 ZooKeeper**：因为表多、且需要按表选择复制到哪些机器，改由客户端把每份写入打到两台服务器。

## 导读

这篇文章回答的是「AdTech 的实时报表该用什么存」这个问题，而它的特殊价值在于给出了一个**失败路径很完整**的迁移故事：MSSQL 撑不住写入、Azure Table Storage 按量计费失控、Redis 队列会丢事件、Kafka 驱动当时的数组 bug 挡住了去路——最后才走到 ClickHouse 加自研队列。作者没有停在「ClickHouse 很快」，而是把 2016 与 2020 两版架构的差异、buffer 表的用法、去重计数为什么不能提前物化、以及 ZooKeeper 与客户端分发两种复制取舍都写了出来。如果你正在设计日均百亿级的曝光统计链路，这篇能省掉不少试错。

---

## 要点

* 每天插入约 1000 亿条记录，超过每秒 100 万条
* 每天可聚合超过 10 亿独立用户
* 从 MSSQL 迁到 Azure Table Storage，再到 ClickHouse
* ClickHouse 部署在 15 台服务器上，总共 2 TB 内存

Admixer 是一家 AdTech 公司，为品牌、广告代理、媒体机构、发布商、广告网络，以及其他寻求高效广告管理的买方与卖方行业参与者，提供构建广告产品基础设施所需的全部组件。Admixer 的一个显著特点是其技术能够：

* 让代理机构投放带有指定执行条件（投放期、预算、创意展示设置）的广告活动
* 设定在数千个发布商之间分配广告活动预算的规则
* 为发布商提供账户，他们不仅能看到收入统计或提现，还能创建自己的广告活动，以及在 Network 广告活动之外接入其他变现来源

Admixer 的产品包括：

* SSP —— 供给侧平台，发布商/网站在此提供广告位
* DSP —— 需求侧平台，广告主在此购买广告位
* ADX —— 广告交易平台（连接 SSP 与 DSP，即广告与广告位的买方和卖方）
* DMP —— 数据管理平台（广告主用它配置想要定向的受众）

Admixer 不仅提供这些产品的访问能力，还允许客户构建一整套生态。

## 为什么选择 ClickHouse

为实现上一点，Admixer 开始开发一个广告交易平台。最初，AdExchange 基于把本地库存卖给外部 DSP。之后它开始聚合外部 SSP 的流量，用这些流量来投放本地广告，随后再把流量重定向给外部 DSP。ADX 就这样诞生了。

2015–2016 年，外部库存的占比是 3%（1 亿次请求），到 2016 年底已超过 90%（30 亿次请求）。请求量陡增带来的处理压力随之上升，而最关键的是存储与在线分析供给的压力。关系型数据库无法承受这么多统计记录的插入。迁到 Azure 之前，我们用的是一台 MSSQL 服务器，同时存对象结构和统计。

2011 年迁往 Azure 时，我们用 Azure Table Storage 来存储和提供统计。但随着事务数量和数据量增长，这个方案变得不划算，因为 Azure Table Storage 按事务数量和数据量计费。

于是我们需要：

* 在用户界面里实时展示广告交易的统计
* 接收相当可观的数据量用于插入（每秒 100 万条记录）
* 按不同维度聚合收到的数据（40 个操作、同样数量的指标）
* 随着请求量增长能够扩展数据仓库
* 完全掌控我们的成本

![profile-report.webp](https://clickhouse.com/uploads/profile_report_aa92715232.webp)

这张图展示的是 Profile Report。Admixer 里任何广告活动都按 Line Item（Profile）拆分，可以查看每个 Profile 的详细报表，包括分日期时间的统计、地域、域名、SSP。这份报表同样是实时更新的。

## 使用 ClickHouse 的优势

ClickHouse 帮助我们应对上述挑战，并带来这些好处：

* 不绑定平台（我们决定从云端迁出）
* 我们搭的集群可以承接每秒 100 万次插入（而且我们知道怎么按需扩容）
* 内建跨表聚合与分发数据的机制（materialized views）
* 出色的数据压缩
* 读取速度足以直接在用户界面里实时展示统计
* 拥有一套 SQL 方言，可以构建任何报表
* 有若干高级函数（并且允许自己写函数）用于处理统计
* 内置 HyperLogLog，用来存粗略数据
* 数据抽样
* 开源 / 社区 / 文档良好
* 持续新增功能、修复 bug、改进现有能力
* 运维方便

## ClickHouse 架构

我们的架构在 2016 到 2020 年间发生了变化。下面有两张图：一张是起步时的状态，一张是最终形成的状态。

![architecture-2016.webp](https://clickhouse.com/uploads/architecture_2016_733a8ce710.webp)

_2016 年的架构_

![architecture-2020.webp](https://clickhouse.com/uploads/architecture_2020_0de3aac56e.webp)

_2020 年的架构_

Requests Handler 是一个接收广告请求、并决定展示哪个 banner 的组件。选定 banner 后，它把这件事记录进统计。从 2020 年起，这些组件每秒要接收超过 100 万次请求。统计记录写入经由一个名为 Global Events Queue 的中间环节：事件从 GlobalEventsQueue 取出，由 EventsProcessor 组件读取、额外校验/丰富，然后写入 ClickHouse 集群。

最初，我们从 EventsProcessor 并行写入 ClickHouse 中的几张表，后来改成经由 Buffer → Null 表 → Materialized View。接下来我们会考察 21.11 版本中新增的[异步插入功能](https://clickhouse.com/blog/en/2021/clickhouse-v21.11-released/#async-inserts)能否替代 buffer 表的用法。

我们也复盘了事件队列的实现。最初用的是 Redis（但 Redis 是内存存储），于是存在这些问题：

* 服务器重启时有丢事件的风险
* 内存量相对有限，如果我们打算停掉 Events Processor 或 ClickHouse，事件队列有溢出的风险，因此对事件处理器故障的响应速度要求非常高

我们试过用 Kafka 替换 Redis，但当时 ClickHouse 的 Kafka 驱动在数组上有问题（后来已修复）。

因此我们自己实现了事件队列，它存放在每个 EventHandler 组件的磁盘上，本地 EventsProcessor 位于同一台服务器。EventsProcessor 组件的数量增加了，意味着写入 ClickHouse 的插入请求数量也增加了，但这不成问题。

由于财务优化对我们同样重要，这套方案在这方面也表现优异。为了接收、处理和存储来自 ADX 的数据，我们组装了一个 15 台服务器的集群（40 线程、128 内存、SSD 存储），而且还留了余量。用于独立用户的存储集群，我们用了 6 台相同规格的服务器。

还有一个重要的点是处理从集群读取数据的工作。如果不加考虑地向集群发查询，可能给集群造成相当大的负载，导致其他进程变慢。但 ClickHouse 有限制资源和为用户分配配额的设置，让我们很快解决了这个问题。所有配置文件都可以放进配置管理系统里，在那里统一管理。

{{< figure src="/images/posts/clickhouse/blog-0050-admixer-aggregates-over-1-billion-unique-users-a-day-using-clickhouse/01-flow.svg" caption="Admixer 的写入链路：Requests Handler 每秒接收百万级请求并投进本地事件队列，EventsProcessor 校验富化后经 Buffer 转入 Null 表，由 materialized view 触发聚合、再落进 MergeTree——Buffer 只做批次放大，Null 表让写入立刻返回。" >}}

## ClickHouse 每天处理超过 10 亿独立用户

除了按维度汇总指标的统计聚合之外，Admixer 还提供在任意时间段内有多少独立用户看过广告的信息。独立用户数不能相加。在我们的系统里，用户 ID 是 UUID。当我们想拿到某个任意时间段内的若干个独立 UUID 时，每次都需要针对该时间段重新计算。我们无法预先分解出所有可能的组合，因为交集会太大。

在使用 ClickHouse 之前，我们只能按预定义的时间段统计独立用户：日、周、月、全部时间。而且切片数量有限。此外，对 Aerospike 的持续批量请求拖慢了事件处理器。

AggregatingMergeTree 让我们能以极小的代价，在一份报表里按大量键统计独立用户。一开始，用一个三台服务器的集群，我们就能在约 12 个切片上轻松算出每天 10 亿独立用户。这里有些细节要注意：大切片不能直接输出到界面，因为同时对大表做扫描会消耗大量 CPU 时间。这个问题的解法是一个报表生成服务，它有自己的内部队列，把生成好的 CSV 文件发送给界面。另一方面，小切片配合有限的日期范围，可以直接输出到界面。

ClickHouse 作为我们 ML 模型的大数据存储也非常合适。

> 💡 **译注**：为什么强调「独立用户不能相加」？因为 HLL（HyperLogLog）这类草图存的是概率估计，把两天的估计值直接相加，误差会随相加次数累积，而且同一个 UUID 在两天里都被看到会被算成两个人。AggregatingMergeTree 的作用是保存**未合并的中间状态**（`AggregateFunction` 类型的列），什么时候查询什么时候在目标时间段上重新合并，于是任意区间都能算，又不牺牲精度。

## 给正在考虑 ClickHouse 的人的建议

魔鬼藏在细节里！

ClickHouse 技术建议：

* 如果你不需要很高的数据精度，用 HyperLogLog 和抽样
* 在组装集群之前先跑负载测试，确定在你的数据结构下集群能承受多少操作
* Buffer 是插入数据的好办法，但要留意内存
* 插入使用 Native 格式
* 持续流式插入时避免产生大量小 part。表太多会在后台产生大量 merge，例如 Too many parts (300) 错误
* 复制方案必须在开始时就决定。一种选择是用 ZooKeeper，让表通过 ReplicatedMergeTree 和其他复制表引擎自行复制。因为我们的表很多，而且我们希望自己选择把哪些数据部分复制到哪些服务器，所以我们选择不用 ZooKeeper，而由客户端分发写入——每次写入打到两台服务器。

过去五年里，Admixer 的核心团队一直在处理高负载和大数据聚合。任何工作都有它的门道，别去踩我们踩过的耙子。用我们的。

我们为客户提供专项审计、咨询，或者用 ClickHouse 构建现成方案来解决高负载任务。这些专项服务现在通过我们的新项目 [LoadFighters](https://loadfighters.com/) 提供。

## 关于 Admixer

Admixer 是一家独立的 adtech 公司，开发全栈程序化解决方案生态。Admixer 拥有自己的 adtech 产品线，服务品牌、广告代理、媒体机构、发布商、广告网络，以及其他寻求高效广告管理的买方与卖方行业参与者。我们可定制的技术、深厚的专业知识和个性化的服务方式，帮助企业把程序化广告变成可扩展的收入渠道。

自 2008 年成立以来，我们一直致力于构建一个让数字广告行业所有参与者之间建立高效、透明关系的生态。

今天，公司拥有 100 多个供应与需求合作伙伴、3000 多家客户、全球 200 多名员工。他们在乌克兰、白俄罗斯、哈萨克斯坦、摩尔多瓦、格鲁吉亚设有办公室，并在英国和德国设有法人实体。

更多信息请访问：

[https://admixer.com/](https://admixer.com/)

---

## 总结

- **迁移的触发点是「写入密度」而不是「数据量」**：关系库撑不住的是每秒百万级的统计行插入，Azure Table Storage 撑不住的是按事务计费的成本模型。选型时先算写入模式，再算存储总量。
- **队列要落盘，且离生产者越近越好**：Redis 的内存存储会在重启时丢事件，Kafka 当时又受驱动 bug 限制，最终自研「每个 EventHandler 本地磁盘队列 + 同机 EventsProcessor」——代价是写入 ClickHouse 的并发连接变多，但在 `async_insert` 之外这并不是瓶颈。
- **Buffer 表只解决批次、不解决语义**：Buffer → Null 表 → Materialized View 的组合让写入立刻返回、由视图负责聚合落盘；代价是 Buffer 里的事件在异常退出时可能丢失，所以作者把它与 v21.11 的 async inserts 放在一起比较。
- **去重计数只能存中间状态**：AggregatingMergeTree + `AggregateFunction` 让 10 亿 uniques 在任意区间可算，但大切片必须走异步报表服务（生成 CSV），不能直接打到交互界面，否则一次误点就是全表扫描。
- **复制方案是早期就要定死的架构决策**：ZooKeeper + ReplicatedMergeTree 省事，但无法按表选择复制位置；Admixer 表多、需要精细化控制，所以选择客户端双写。这个决定后期几乎无法无痛切换。

一句话：日均百亿级的曝光统计，真正的难点不在查询，而在队列的可靠性、part 的生成速度和复制拓扑这三件事上。

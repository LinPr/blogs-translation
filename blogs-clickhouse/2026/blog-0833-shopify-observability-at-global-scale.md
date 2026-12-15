# Shopify 用 ClickHouse 支撑全球规模电商的可观测性

> 原文标题：Shopify powers observability for global-scale commerce with ClickHouse
> 原文链接：https://clickhouse.com/blog/shopify-observability-at-global-scale
> 发布日期：2026-08-24

---

## 核心要点

- Shopify 把原先按 metrics / logs / traces 拆给不同厂商的割裂架构，换成基于 ClickHouse 自建的统一平台 **Observe**，metrics、logs、traces、exceptions、profiles 现在跑在同一个引擎上。
- 上线 ClickHouse 后**开箱即得约 16x 的查询提升**，峰值场景超过 **30x**，同时把此前无法预测的厂商账单纳入了掌控。
- BFCM（黑五到网一）峰值时平台**每秒约 1 亿个事件**、约 **110 GB/s 未压缩遥测**，稳态约每秒 5,000 万个事件；这些数据要求**一分钟内可查**。
- 用 materialized view 同时解决两件事：字段元数据视图让自动补全查询在 **50–100 毫秒**返回；跨信号关联查询把全集群搜索变成几次定点扫描，带来 **10x 加速**。
- 把热字段从 `Map(String, String)` 提升为有类型的列，比全 string 基线**快约 30%**、压缩率更好；写入时对 map key 排序，额外省下 **20–40% 磁盘**。
- 写入路径用 Kafka 缓冲 + 大批量同步写入，只有 ClickHouse 持久化完成后才 ack；平台现运行在**约 20 个 tenant** 上，每周都有 schema 变更或升级。

## 导读

这篇文章记录的是 Shopify 工程总监 Elijah McPherson 在 Open House SF 2026 上分享的一段改造史：为什么要放弃"一家厂商管指标、另一家管日志、第三家管链路"的分工，转而自建基于 ClickHouse 的统一可观测平台 Observe。它给出的不是性能数字的罗列，而是一套在超大规模下被验证过的工程取舍——批大小与延迟如何权衡、可变 schema 如何保持查询速度、多信号如何关联。对正在评估「自建还是买托管」的团队，文章末尾那段"如果重来一次我会选 ClickHouse Cloud"尤其值得读。

---

[Shopify](https://www.shopify.com/ca) 是全球最大的电商平台之一，业务横跨五大洲，任何时候都运行着约 **500 个 Kubernetes 集群**、**150 万个 pod**。流量持续不断地来自 Ruby、Go、TypeScript 服务，移动应用，边缘日志，数据库以及其他来源。用工程总监 Elijah McPherson 的话说：「商业永不眠，Shopify 也是。」

这种压力每年在黑色星期五到网络星期一（BFCM）期间达到顶峰。「这是我们的超级碗，」Elijah 说。去年 BFCM 期间，Shopify 在整个集群上存储了 **90 PB** 数据，在边缘处理了 **2.2 万亿**次请求，对其数据库执行了 **14.8 万亿**次查询。峰值负载下，平台每分钟处理高达 **510 万美元**的交易。

> 「在刚过去的这个黑五和网一，一分钟的停机就可能让我们的商家损失 510 万美元。这就是为什么可观测性如此关键——我们需要发现问题并阻止任何停机。」—— Elijah McPherson，Shopify 工程总监

在 [Open House SF 2026](https://clickhouse.com/openhouse/san-francisco) 上，Elijah 分享了 Shopify 如何为全球规模的商业自建可观测平台：为什么选择自托管 ClickHouse；把日志、链路和异常统一到一个引擎上如何同时削减了成本与复杂度；以及为什么如果重来一次，他大概会选择 [ClickHouse Cloud](https://clickhouse.com/cloud)。

## 一个割裂且不可预测的架构

Elijah 于 2021 年加入 Shopify，任务是重建其可观测性基础设施。当时这套东西被拆散在不同厂商之间：一家管指标，另一家管日志，第三家管链路。账单的增长速度快过集群本身的增长速度，团队根本无法预测。

「我之所以加入，恰恰是因为我们的可观测平台被割裂在多个厂商之中，」Elijah 说。「成本涨得天文数字，而我们预测不了。」

这种割裂影响了团队的路线图。已经变成核心生产基础设施的工具被锁在 Shopify 无法掌控的外部路线图里，这意味着本该放在一起的信号，住在了互不通信的系统里。想跨 metrics、logs、traces 问一个统一的问题，只能靠人工在多家厂商之间把答案拼起来。

盘点完现状后，团队的需求很明确：**造一个内聚的东西，让它可负担、让它专为 Shopify 而生、让它能扩展。**

## 由 Shopify 打造、为 Shopify 所用的可观测性

答案是一个内部平台，团队称之为 **Observe**。它的理念是提供一个统一的地方，横看所有信号并回答开发者的问题：生产环境*此刻*在发生什么？checkout 健康吗？某次发布改变了行为吗？一次故障期间发生了什么？BFCM 期间我们的表现如何？我能放心发布吗？

这不是一次完成的。Shopify 团队从 metrics 起步，因为那里痛点最尖锐、也最能产生最大影响。在把 metrics 从昂贵的可观测厂商迁到 ClickHouse 之后，他们把 logs、traces、profiles 和 exceptions 也合并到了同一个引擎上。他们意识到这些信号本质上是同一种原语（结构化的、按时间排序的、高维度的事件），于是为所有信号建了一个搜索与分析平台。今天 Shopify 的 metrics、logs、traces、exceptions 和 profiles 都跑在 ClickHouse 上。

这些要求相当苛刻。稳态下写入约**每秒 5,000 万个事件**，BFCM 峰值时**每秒 1 亿个事件**，峰值时约 **110 GB/s 未压缩遥测**，来自数百个团队、schema 还在持续演进。「我们的工程师非常依赖这些数据的可用性，而且他们还希望在一分钟内就把这些数据查出来，」Elijah 说。这些查询形态各异，从宽泛的分析到横跨 30 天的「大海捞针」式查找。

## 选择 ClickHouse 作为引擎

团队试过若干方案，ClickHouse 最终胜出。「ClickHouse 之所以赢下我们，主要是因为它快、能扛住我们的负载，而且是开源的——这意味着我们可以贡献代码、可以读懂源码，」Elijah 说。

他称 ClickHouse「非常独特，它是一个能扩展的开源项目」。它让 Shopify 对自己的成本和路线图有了控制权，没有那种「用到多少就得付多少、迟早付不起」的按字节计费模型。除此之外，随着 ClickHouse 团队和更广泛的社区持续投入，这个数据库还在不断变好。「水涨船高，」Elijah 说。

虽然在 Shopify 这样的规模下，没有哪个产品能完全开箱即用，但 Elijah 说 ClickHouse 让他们「在这条路上走得相当远」，而且「开箱就有不错的性能」。它是为高吞吐的列式写入和面向 PB 级数据的交互式分析而生的，不是为批处理任务；其灵活的 schema 模型也给团队留出了在其上继续构建的空间。

> 「ClickHouse 部署好之后，我们立刻看到大约 16 倍的提升，峰值性能下超过 30 倍。对我们来说，更少的算力就是钱。」
>
> —— Elijah McPherson，Shopify 工程总监

## 大规模运行 ClickHouse 的经验

选定 ClickHouse 只是开始。在把 ClickHouse 作为 Shopify 可观测平台骨干运行几年之后，Elijah 在 Open House 上分享了关于性能、成本效率和可靠性的一些经验。

第一条关乎持久性。ClickHouse 偏爱大批量而非大量小插入，但正如 Elijah 所说，「等一个大批次」意味着高延迟，而 Shopify 承受不起期间丢数据。解决方案是一条 pipeline：先在 Kafka 里缓冲遥测数据，然后做大块的同步写入，只有 ClickHouse 已持久化存储了某一批之后才 ack。

第二条是灵活 schema。Shopify 的数百个团队产生数百种每天都会变化的 event 形态，所以 schema 不可能事先定死。为了在这种情况下仍保持查询速度，Elijah 和团队使用了 [materialized views](https://clickhouse.com/docs/materialized-views)。一个元数据视图记录哪些字段存在、各持有什么值，让自动补全查询在 **50–100 毫秒**内返回。团队还把热 key 从 [`Map(String, String)`](https://clickhouse.com/docs/sql-reference/data-types/map) 提升为有类型的列，这样查询就不必在读取时再做类型转换。这比全 string 的基线**快约 30%**，压缩效果也更好。

> 💡 **译注**：把字段塞进 `Map(String, String)` 的代价不在写入，而在读取——每一行都要先按 key 找到 value，再把这个字符串解析成目标类型，这两步都发生在查询的关键路径上。提升为 `UInt64`、`DateTime` 这样的有类型列之后，解析发生在写入时（一次），查询时直接按原生类型比较和聚合；同时又因为这些列是独立、同质的，通用压缩算法能找到远高于混杂字符串的重复模式，所以「更快」和「更小」在这里并不矛盾。

materialized view 还解决了第二个问题：关联。当某个东西坏了，工程师需要把一个请求相关的所有事件都找出来，而这些事件散落在 logs、traces、queries 和 profiles 里。Shopify 维护了一个 materialized view，记录每个高价值标识符触碰过哪些数据集、在什么时候触碰，于是先命中这个查找、就把一次全集群搜索变成几次有针对性的扫描，累计带来 **10x 加速**。「如果有人想说『把某个 job 的所有日志、所有事件、所有链路都给我看』，我们能做到，」Elijah 说。

## 日常生产运维

今天，Shopify 基于 ClickHouse 的可观测平台运行在**约 20 个 tenant** 上，每个 tenant 有自己的写入源、schema 和查询组合。每周都有东西在迁移（schema 变更、ClickHouse 升级、Kubernetes 升级、不兼容的节点类型），而写入不能暂停。

为了应对这一点，团队写了一个自研的 Kubernetes operator，得到一个声明式的 schema 管理器，把所有 tenant 上的迁移和拓扑变更变成可评审的 diff，而不是一次次手工操作。

运行开源 ClickHouse 也意味着要自己承担每一个性能与成本的取舍。「对我们来说一切都是旋钮，」Elijah 说。在规模下，磁盘带宽、IOPS、CPU、part 合并吞吐、对象存储账单这些东西加起来，是一场持续不断的平衡术。

[压缩](https://clickhouse.com/docs/data-compression/compression-in-clickhouse)是反复见效的一招，因为每省下一个字节都意味着更少的带宽、更少的 IOPS、更小的账单。一个颇有意义的改动是在写入时对 map key 排序，这给团队带来 **20–40% 的磁盘节省**。

## Shopify 与 ClickHouse 的下一步

对 Elijah 和团队来说，工作永远做不完。他们目前正转向分层存储：NVMe 承载热路径，SSD 承载温窗口，对象存储承载冷历史，并配上基于 ARM 的算力。在 schema 方面，他们正从 `Map(String, String)` 加提升列的做法，转向分桶 map 或 [ClickHouse 的原生 JSON 类型](https://clickhouse.com/docs/sql-reference/data-types/newjson)，以获得更好的压缩和查询计划，同时减少迁移工作量。他们还在用 Rust 重写写入 pipeline，采用逐消息 ack 模型和事件循环调度。正如 Elijah 指出的，写入量往往每过一个 BFCM 就翻一番，这使得采集 pipeline 成为「热路径中最热的那一段」。这次重写就是为了跑在它前面。

支撑内部可观测性的同一个引擎，如今正在向相邻领域扩张。Shopify 在整个集群上持续做 profiling，并把它和 logs、traces、exceptions 一起写入 ClickHouse，让团队可以在数十亿个采样上查询 CPU 火焰图。由于这些数据都在一个地方，它还能喂给「一个任何 Shopify 员工都能对话的 AI agent 层，而这一切都由 ClickHouse 做后端和查询」，Elijah 说。

下一步是面向商家的分析，比如 checkout 漏斗、商品浏览和转化洞察。「ClickHouse 看起来是天然的匹配，」Elijah 说。「如果我们能把所有遥测数据都吃进来、自己查询，那么在实践中这同样会很好地服务我们的商家。」

## 自建 ClickHouse 还是 ClickHouse Cloud

Elijah 承认，Shopify 在自托管 ClickHouse 上构建可观测平台，是因为当时 [ClickHouse Cloud](https://clickhouse.com/cloud) 还不存在。这意味着运维负担要自己扛。「如果我回过头问自己『我真的需要自己干这件事吗』，答案大概是『不需要』，」他说。「我想我们会选择 ClickHouse Cloud 这样的东西。」

他指出，虽然自托管提供某些优势，比如对路线图、SLA 和成本曲线的完全掌控，但 ClickHouse 的托管服务能更快见效，[存储与计算分离](https://clickhouse.com/docs/guides/separation-storage-compute)、升级和扩缩容都是开箱即用的。「他们帮你处理了其中很大一部分，」他说。「你可以把写入算力和查询算力分开，而且实际上你并不需要那么多数据副本，这就省钱了。」

更重要的是，Shopify 独立地走到了 [ClickStack](https://clickhouse.com/clickstack) 团队已经实现的许多同款优化上。随着两个团队持续互相学习，由 Shopify 这类用户驱动的改进会被回灌到 ClickStack，让更广泛的开源社区也能受益于同样细致的性能与可用性打磨。

---

## Get started today

想看看 ClickHouse 在你的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[Sign up](https://console.clickhouse.cloud/signUp?loc=blog-cta-1629-get-started-today-sign-up&utm_blogctaid=1629)

---

## 总结

- **统一引擎的收益主要来自「关联」而不是单点性能。**16x 到 30x 是明显的加速，但真正改变工作方式的是 metrics、logs、traces、profiles 住在同一张表体系里之后，一个请求的全貌可以用一条查询拉出来。
- **批大小与延迟的冲突要靠架构解决，不是靠调参。**ClickHouse 要大批量，可观测性要低延迟，Shopify 的答案是在前面垫一层 Kafka，并用「持久化后才 ack」换取不丢数据。
- **可变 schema 不等于放弃速度。**元数据 materialized view 顶住自动补全，热字段提升为有类型列顶住聚合，二者合起来让「字段天天变」和「一秒内出结果」并存。
- **自托管的隐藏成本是每一个旋钮。**磁盘带宽、IOPS、part 合并吞吐、对象存储账单都要自己权衡；自研 Kubernetes operator 是把这些变更变成可评审 diff 的必要投入，否则运维会退化成手工活。
- **适用边界：**如果你在 BFCM 这种量级上、且有成熟的平台团队，自建能换来成本与路线图的控制权；但如果今天重新开始，Elijah 的建议是用托管服务——存储计算分离带来的副本数下降本身就是钱。
- 一句话概括：Shopify 的故事说明，超大规模可观测性的瓶颈早就不是「能不能存下来」，而是「能不能用同一份数据、在同一分钟内回答跨信号的问题」。

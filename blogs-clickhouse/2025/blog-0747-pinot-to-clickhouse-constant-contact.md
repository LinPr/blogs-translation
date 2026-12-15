# 快 10 倍、省 10 倍：Constant Contact 从 Pinot 到 ClickHouse 的迁移之路

> 原文标题：10x speed, 10x savings: Constant Contact’s journey from Pinot to ClickHouse
> 原文链接：https://clickhouse.com/blog/pinot-to-clickhouse-constant-contact
> 发布日期：2025-11-04

---

## 核心要点

- Constant Contact 在 2023 年底因 Pinot 的 upsert 机制（当时不支持 compaction，每天新建 segment）累积出约 **180 GB** 的 segment，只能靠加内存硬扛，且无法 repartition。
- 迁移仅花 **三个月**：用 Altinity ClickHouse operator 在 **15–20 分钟**内起好集群，用 AWS Athena CTAS 生成 S3 上的压缩 JSON，再用 `s3` 表函数导入，**3 小时**灌完全部历史数据（同样的活在 Pinot 上要 2–3 周）。
- 结果：单节点单线程做到**亚秒级**响应；Pinot 同样吞吐需要 4 个 server + 3 个 broker，部分查询还要 6–7 秒。
- 180 GB 的 Pinot segment 在 ClickHouse 里经后台合并压成**单个 35 GB part**，基础设施月成本降低近 **10 倍**。
- 根因是架构差异：Pinot 用 MMAP 访问磁盘（segment 超内存后引发 TLB shootdown 与内存争用），ClickHouse 用 pread 加预取/缓存，并原生处理 LSM 合并。
- 两条实践建议：**强 schema 设计能白拿约 25% 的压缩率**、主键要一开始就选对；备份必须自动化并定期做恢复演练。

## 导读

这是一篇典型的客户迁移案例，来自 2025 年 3 月波士顿 ClickHouse meetup 上 Constant Contact 软件工程师 Abhijeet Kushe 的分享。它回答的问题很实在：当一套 Apache Pinot 集群随着数据量增长越来越难运维、成本越来越高时，换到 ClickHouse 能换来什么，代价又是什么。文的数字很清楚——3 小时 vs 2–3 周的导入、单节点亚秒级 vs 4 server + 3 broker 的 6–7 秒、35 GB vs 180 GB 的存储、近 10 倍的成本差距。但更值得一读的是 Abhijeet 对「为什么快」的追查：MMAP 与 pread 的差别、LSM 与自定义合并格式的差别，以及那句「Know thy data」背后的压缩率账本。任何在 Pinot、Druid 或类似系统与 ClickHouse 之间做选择的人，都能从中拿到一组可直接对照的判据。

---

几十年来，[Constant Contact](https://www.constantcontact.com/) 一直是中小企业想通过邮件和数字营销实现增长时绕不开的名字。在这份稳定、熟悉的存在感背后，是一家安静创新的公司：它不断推出新工具与新渠道，去满足今天中小企业不断变化的需求。

这种演进给 Constant Contact 的数据平台带来了新要求。他们需要实时事件处理和交互式仪表盘，同时不想背上持续不断维护的麻烦。

在[2025 年 3 月的波士顿 ClickHouse meetup](https://clickhouse.com/videos/Boston-meetup-constant-contact) 上，软件工程师 Abhijeet Kushe 分享了 Constant Contact 如何用 ClickHouse 重建实时分析栈、为什么这比他们原来的栈好得多，以及团队一路学到的东西。

## Apache Pinot 的高光与低谷

2021 年秋天，Constant Contact 上线了[自动路径构建器（Automated Path Builder，APB）](https://www.constantcontact.com/ca/features/email-marketing-automation)，它帮助客户以营销工作流的形式实时触达联系人，触发条件包括邮件打开、点击和下单等。第二年夏天，公司又加了短信支持，既支持一次性发送，也支持作为 APB 旅程的一部分。随之而来的是更高级的报表需求和实时、OLAP 式查询的需要。

用 Apache Pinot 做的一次概念验证看起来很有希望。它支持 upsert，与 Amazon Kinesis 集成得很干净，还允许在推广过程中快速修数据。一开始一切顺利，但到了 2023 年，随着数据量增长，维护变得越来越频繁。

![事件量随时间的变化](https://clickhouse.com/uploads/image1_382b5ce674.png)

*事件量随时间的变化：维护期间出现下跌，迁移到 ClickHouse 后稳步增长。*

最大的问题之一出在 Pinot 处理 upsert 的方式上。当时它不支持 compaction，系统于是每天创建一个新 segment。到 2024 年底，这些 segment 加起来已经膨胀到约 180 GB。「这逼着我们随着数据增长不断加内存，」Abhijeet 说。重新分区不是选项，因为 segment 与 Kinesis 分片紧密耦合。而且由于没有任何批量导入工具，恢复数据可能要花上数周的不间断流式重放。

情况很清楚：公司需要一个更可靠、更可扩展的伙伴来帮助实现目标。「时间不等人了，」Abhijeet 说。

{{< figure src="/images/posts/clickhouse/blog-0747-pinot-to-clickhouse-constant-contact/01-compare.svg" caption="两套栈的直接对照：Pinot 依赖 broker / server / controller / ZooKeeper 多组件、16 GB 堆内存与 MMAP 读盘；ClickHouse 只需单 server 加 Keeper、2 GB 内存，并用 pread 加 LSM 原生合并。" >}}

## 从 Apache Pinot 迁移到 ClickHouse

2024 年，团队开始评估其他 OLAP 数据库。「我们看了 ClickHouse，它符合我们的要求，」Abhijeet 说。「用 Altinity 的 ClickHouse operator，几行代码，我们 15 到 20 分钟就把环境搭起来了。」

为了迁移历史数据，团队用 AWS Athena 的 CTAS 查询在 S3 上生成压缩的 JSON 文件，然后用 [`s3` 表函数](https://clickhouse.com/docs/sql-reference/table-functions/s3)直接把数据导入 ClickHouse。「ClickHouse 有很好的[批量插入](https://clickhouse.com/docs/optimize/bulk-inserts)能力，」Abhijeet 说。「我们 3 小时就把所有数据灌完了，而在 Pinot 上新建一张表要两到三周。」

实时更新方面，他们用了 ClickHouse 的 [ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree) 引擎，它的行为与 Pinot 的 upsert 相似。数据类型也映射得很干净：ClickHouse 支持他们需要的一切，还额外提供了 [UUID](https://clickhouse.com/docs/sql-reference/data-types/uuid) 和 [LowCardinality](https://clickhouse.com/docs/sql-reference/data-types/lowcardinality) 字符串这样的灵活性。

他们还用 [clickhouse-benchmark](https://clickhouse.com/docs/operations/utilities/clickhouse-benchmark) 这个简单但「极其强大」的工具来测查询，并据此确定实例规格和系统设计。由于 ClickHouse 的 [Java 客户端](https://clickhouse.com/docs/integrations/java)与他们现有的 Pinot 客户端映射得很接近，Abhijeet 说：「对我来说迁移非常容易。」

三个月内，Constant Contact 就在 ClickHouse 上跑起来了，而且立刻见效——单节点、单线程就做到亚秒级响应。相比之下，Pinot 要达到同样吞吐需要 4 台 server 和 3 个 broker，即便如此有些查询还要 6–7 秒。「差距是巨大的，」Abhijeet 说。

## 细看 ClickHouse 与 Pinot 的差异

Abhijeet 没有停在欣赏结果上。他自称「好奇的工程师」，想知道 ClickHouse 究竟*为什么*比 Pinot 快这么多。于是他读了一些白皮书，开始拆解两套系统的架构差异。

最大的差异之一在于两者访问磁盘数据的方式。Pinot 使用内存映射（MMAP）文件，把 segment 直接映射进内存。这种方式在合适的条件下能提供很快的访问，但有代价。Pinot 的 segment 常常超出可用内存，于是引发 TLB shootdown 和内存争用这类性能问题。

ClickHouse 走的是另一条路，使用 pread（基于位置的读取），Abhijeet 说这「让我们可以从任意位置读取文件」。「在所有场景下它都胜过了 MMAP。」它还受益于预取、缓存这类 CPU 层优化。「这让 ClickHouse 快得多，无论是顺序读还是随机读，」他说。

存储格式是另一个大差异。ClickHouse 建立在[日志结构合并树（LSM）架构](https://clickhouse.com/docs/academic_overview)之上，专为高写入负载设计。它原生处理 SSTable 合并，使 upsert 与 compaction 更加可预测、更可靠。「而 Pinot 需要一个自定义的合并或 compaction 格式，」Abhijeet 说。他们在 2024 年底累积的那 180 GB Pinot segment，在 ClickHouse 里被合并压缩成了单个 35 GB 的 part。

两套系统的构建方式也不同。Pinot 用 Java 写成，每个进程需要 16 GB 堆内存。ClickHouse 用 C++ 写成，同样的负载只需 2 GB。

最后是基础设施问题。「Pinot 的组件非常重，」Abhijeet 解释说。「有 broker、server、controller、ZooKeeper。」ClickHouse 轻得多，只需一台 server 加 [ClickHouse Keeper](https://clickhouse.com/clickhouse/keeper) 就能运行。

所有这些加起来，造成了成本与性能上的巨大差异。Constant Contact 为 Pinot 支付的基础设施月成本接近 ClickHouse 的 10 倍。「而用 ClickHouse，性能还快 10 倍，」Abhijeet 说。

> 💡 **译注**：这里「快 10 倍、省 10 倍」的两个数字是分开算的，值得分开理解。省下来的钱主要来自三处结构性差异：组件数（Pinot 的 broker / server / controller / ZooKeeper 对 ClickHouse 的单 server 加 Keeper）、每进程内存（16 GB 堆对 2 GB），以及存储效率（180 GB segment 合并成 35 GB part）。而快，主要来自读盘路径从 MMAP 换成 pread——MMAP 的隐性成本是页表项与 TLB 压力，一旦工作集超过物理内存，缺页与 TLB shootdown 会把随机读拖垮，而这恰恰是分析型查询最常见的访问模式。换句话说，这不是同一套架构上的调优差距，而是「为高写入设计的 LSM + 位置读」与「为低延迟点查设计的段式存储 + 内存映射」在负载形状变化后的必然分化。

## 一路学到的经验

十五年前，Abhijeet 的数据库教授给过他一条建议，他一直记着：「Know thy data（了解你的数据）。」这句话很简单，但在 Constant Contact 从 Pinot 迁到 ClickHouse 的过程中确实兑现了。

看似微小的设计选择，比如选对 `Int` 类型、用 enum 而不是字符串，会带来很大影响。「毫不夸张地说，25% 的压缩率是随强 schema 设计白送的，」Abhijeet 说。「如果你的数据设计是完美的，压缩就会很好。」他还强调了[一开始就选对主键](https://clickhouse.com/docs/best-practices/choosing-a-primary-key)的重要性——这是他在不得不从头重建一张表之后才学到的教训。

另一个重要收获：把备份自动化，并且去测它。以前 Constant Contact 得手写脚本每小时备份一次 ZooKeeper。迁到 ClickHouse 之后，这个过程顺畅多了，有每日备份和例行的恢复测试来避免意外。

## 一个更快、更可扩展的数据库

有了 ClickHouse，Constant Contact 得到了一个性能极快、架构灵活、还有充足增长空间的数据库。团队可以少花时间在维护上，多花时间构建支撑公司一流数字营销工具的功能。

随着外界对速度与个性化的期待不断上升，Constant Contact 已经具备了继续帮助中小企业在超竞争、数字化优先的世界里以小博大的技术基础。

想更深入了解 ClickHouse、看看它能如何提升你团队数据运维的速度与可扩展性？[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

---

## 总结

- **迁移的瓶颈通常在数据出口，不在引擎本身。**真正省下那两到三周的是「Athena CTAS 导出压缩 JSON 到 S3 + `s3` 表函数直接灌入」这条路径；ClickHouse 的批量插入能力把导入从「流式重放」变成「读文件」，这是可以在任何迁移项目里复用的套路。
- **`ReplacingMergeTree` 是 Pinot upsert 的语义对应物，但行为不同。**它不保证查询时已去重（后台合并是异步的），需要读最终一致结果时要显式 `FINAL` 或改用聚合查询——迁移时这是最容易出「数据看起来重复了」的地方。
- **MMAP 与 pread 的取舍取决于工作集是否装得下内存。**segment 一旦超出物理内存，MMAP 的缺页与 TLB 压力会显著拖慢随机读；ClickHouse 的位置读加上预取与缓存，在超内存的场景里更稳。评估「谁更快」时先问工作集大小。
- **schema 设计是能直接换成钱的工作。**强类型、`LowCardinality`、合适的 `Int` 宽度能白拿约 25% 的压缩率；主键更要在建表前定好，事后重建一张大表的代价远高于多花半天做设计评审。
- **成本对比要按「同样的负载」算。**4 server + 3 broker + 16 GB 堆 对 单 server + 2 GB，再叠上 180 GB 与 35 GB 的存储差，才是那「近 10 倍」的来源；只看单机单价会严重低估差距。
- 一句话概括：这次迁移的收益不是「换了个更快的数据库」，而是把「每天新建 segment、靠加内存硬扛」这套被动运维模式，换成了「后台自动合并、按查询形状读文件」的主动模式。

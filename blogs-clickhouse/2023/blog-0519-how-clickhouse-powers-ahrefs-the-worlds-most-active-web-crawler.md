# 新加坡 Meetup 纪实：ClickHouse 如何支撑 Ahrefs——全球最活跃的网络爬虫

> 原文标题：Singapore Meetup Report: How ClickHouse Powers Ahrefs, the World's Most Active Web Crawler
> 原文链接：https://clickhouse.com/blog/how-clickhouse-powers-ahrefs-the-worlds-most-active-web-crawler
> 发布日期：2023-10-19
> 原文作者：Elissa Weve

---

## 核心要点

- Ahrefs 2010 年成立，运营着业内最活跃的爬虫和全球最大的活链（live backlinks）索引；**2019 年**开始引入 ClickHouse。
- 在 ClickHouse 之前，他们试过 Cassandra、Hypertable 等方案都不达标，最终自研了基于 **Quantcast File System（QFS）** 的爬虫存储，加上 Elasticsearch 处理非爬虫任务——但这套组合受限于查询引擎不灵活、缺高级特性、扩展困难。
- ClickHouse 打动他们的点：架构与自研系统相似、性能更强、有 SQL 接口、I/O 支持灵活、列式存储让查询高效。
- 现在 Ahrefs 在自有硬件上跑**多个 ClickHouse 集群、上百台主机**，主集群做了**异地复制**，并按读密集/写密集分派副本；很多表单表**数万亿行、数十列**。
- 写入侧用**缓冲攒批**减少 insert 次数、从而减少后续 merge；跨机搬数据靠 `fetch` 与 `ATTACH PARTITION` 这类命令。
- Ahrefs 向 ClickHouse 上游提交了 **mark 压缩**补丁：把 mark 分块并自定义压缩，去掉对 mutex 的依赖，**内存占用降低 3–6 倍**。

## 导读

这是 2023 年 7 月 27 日阿里云在新加坡主办的 ClickHouse 社区 meetup 的纪要，讲者是 Ahrefs 的 Yasunari（Yasu）Watanabe。文章回答的是一个很具体的工程问题：一家要抓取整个互联网、维护万亿行级链接索引的公司，为什么在自研存储系统跑了近十年之后转向 ClickHouse，又是怎么在自有硬件上把它用出规模的。读者能从中拿到三样东西：一份"自研 vs. 通用列存"的选型理由、一套多集群 + 读写分离副本的落地形态，以及一个能直接借鉴的优化案例——如何通过压缩 mark 文件把查询侧内存降下来。

---

![Ahrefs_photo.png](https://clickhouse.com/uploads/Ahrefs_photo_85bd1c256b.png)

2023 年 7 月 27 日，阿里云在新加坡主办了 ClickHouse 社区 meetup。我们有幸听到来自 Ahrefs 的 Yasunari（Yasu）Watanabe 分享他们在大规模场景下使用 ClickHouse 的历程。

[Ahrefs](https://ahrefs.com/) 成立于 2010 年，以处理海量网页分析数据、提供有价值的 SEO 指标而闻名。他们拥有业内最活跃的爬虫，以及全球最大的活链索引。

![Ahrefs1.png](https://clickhouse.com/uploads/Ahrefs1_7df5bcab84.png)

## 早期的数据存储方案

Yasu 分享了 Ahrefs 这些年尝试各种数据存储方案的历程。

"市面上能用的方案我们都试过，包括 Cassandra 和 Hypertable，但没有一个真正满足我们的需求。于是我们最终自研了一套为在有限资源下爬取网页而优化的方案，"Yasu 解释道。

作为自研爬虫存储方案的一部分，他们使用了 Quantcast File System（QFS），另外用 Elasticsearch 处理其他非爬虫任务。这套组合在一段时间内表现不错，但很快就暴露出局限：查询引擎不灵活、缺少高级特性、扩展吃力。Yasu 说："时代在变，特性需求越来越复杂，Web 的规模在增长，我们的基础设施也在不断扩容，于是我们开始寻找替代方案。"

## 迁移到 ClickHouse

2019 年，Ahrefs 发现了 ClickHouse。最初吸引他们的是 ClickHouse 的架构——与他们自研系统相似。ClickHouse 提供了更强的性能、SQL 接口、灵活的 I/O 支持，以及列式存储的路线，这让针对不断增长的数据集的查询变得非常高效。

如今，ClickHouse 已经深度嵌入 Ahrefs 的系统。他们在自有硬件上运营多个 ClickHouse 集群，主集群做了异地复制，既为了冗余，也为了按任务类型提升效率。Yasu 分享了他们运行的巨大规模："我们在自有硬件上部署了多个集群，主机上百台。主集群现在做了异地复制，我们指定一部分副本承担读密集操作，另一部分承担写密集操作。我们很多表都相当大，有数万亿行、数十列。"

![Ahrefs2.png](https://clickhouse.com/uploads/Ahrefs2_99b947590b.png)

## 与 ClickHouse 的进阶交互

Yasu 还披露了 Ahrefs 与 ClickHouse 深度交互的策略。为了处理大规模数据插入，他们使用缓冲技术，把数据攒成组以减少 insert 操作次数，从而减少后续的 merge 任务。Yasu 解释："我们还大量使用 fetch 和 [attach 命令来在不同服务器之间高效搬运 part](https://clickhouse.com/docs/en/sql-reference/statements/alter/partition)。这个功能真的非常非常好，由 ClickHouse 自己处理掉了。"

![Ahrefs3.png](https://clickhouse.com/uploads/Ahrefs3_6b163950fe.png)

## 内部监控工具

Ahrefs 自研了一些工具，包括用于总览 ClickHouse 集群全貌的 "Birdseye View Tool"，以及用于理解并优化查询性能的 "Query Analyzer"。Yasu 暗示这些工具有开源的打算——那将会是对更广泛技术社区的一大贡献。

![Ahrefs4.png](https://clickhouse.com/uploads/Ahrefs4_e71ac490b3.png)

![Ahrefs5.png](https://clickhouse.com/uploads/Ahrefs5_1a1adb6654.png)

## Mark 压缩：Ahrefs 对 ClickHouse 的贡献

谈到 Ahrefs 向 ClickHouse 提交的一个上游补丁，Yasu 解释了 mark 的问题——mark 用于在压缩后的数据文件中定位行。大规模查询会给这些 mark 的缓存带来压力，进而影响性能。Ahrefs 的解法是压缩这些 mark 以提升效率。在自用一年之后，Ahrefs 与 ClickHouse 团队讨论了这套方案的潜力。最终被采纳的方案把 mark 切成块并使用自定义压缩方案，从而不再需要 mutex，**内存消耗降低到原来的三分之一到六分之一**。

![Ahrefs6.png](https://clickhouse.com/uploads/Ahrefs6_6f39c3d04f.png)

> 💡 **译注**：这里值得停一下，因为「少用一把锁」是这次优化真正的收益来源，而不只是「压缩让文件变小了」。ClickHouse 的 `.mrk` 文件是 `primary.idx` 到数据块之间的跳表索引：每个 granule 一条 mark，查询要用哪一块就得先去查它。行数到了万亿级，表又宽，mark 数量和总字节都会膨胀，而这块结构是要常驻内存、被大量并发查询同时访问的——所以传统上只能靠 mutex 保护。把它分块压缩之后，单个 block 可以独立解压、不再需要用锁去串行化访问，于是既省了内存（3–6 倍），也削掉了高并发下的争用点。这也是「从用户变成贡献者」的典型案例：优化动机来自自家负载的痛点。

## 总结

Ahrefs 切换到 ClickHouse 带来了数据处理的显著改善和性能提升。这次迁移让他们能更高效地管理巨量数据。他们的创新——比如 mark 压缩方案——提升了查询性能，省下了内存与时间。Yasu 总结道："我可以说，在 Ahrefs 开始用 ClickHouse 的决定并非没有坎坷，但总体而言非常成功。我们对它的性能很满意，它跟得上我们的用量需求。我们也非常欣赏每月常规发布中持续的功能开发和 bug 修复。"

Ahrefs 仍在开发新功能，并承诺在与 ClickHouse 的合作中带来更多进展。

## 更多信息

- 本演讲于 2023 年 7 月 27 日在新加坡的 [ClickHouse 社区 Meetup](https://www.meetup.com/clickhouse-singapore-meetup-group/events/294428050/) 上进行
- 演讲材料见 [GitHub](https://github.com/ClickHouse/clickhouse-presentations/tree/master/meetup80)

---

## 总结

- **自研存储的退场不是性能问题，而是需求复杂度问题**：QFS + Elasticsearch 在"只做爬虫"的阶段够用，真正压垮它的是查询引擎不灵活与缺少高级特性，数据量增长只是加速了这个过程。
- **被选中的原因是"形状相似"**：ClickHouse 的列式 + 自研系统原有的数据布局接近，这让迁移的改造成本远低于换一套范式完全不同的系统。
- **规模化靠的是副本分工，不是单机变强**：异地复制既提供冗余，又让读密集与写密集副本各自专注，这比把所有负载压在同一批机器上更容易调优。
- **写入侧的第一原则是减少 part 数量**：攒批插入减少 insert 次数，直接减少后台 merge 压力；跨机搬 part 用 `fetch` / `ATTACH PARTITION`，避免走"读出再写回"的路径。
- **最容易忽略的一处内存开销是索引**：mark 这类跳表索引常驻内存且高并发访问，压缩 + 分块去掉 mutex，同时改善内存与争用——这是万亿行级表值得优先检查的地方。

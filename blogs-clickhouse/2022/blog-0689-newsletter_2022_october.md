# ClickHouse 2022 年 10 月简报：一朵云来了

> 原文标题：ClickHouse Newsletter October 2022: A cloud has arrived
> 原文链接：https://clickhouse.com/blog/newsletter_2022_october
> 发布日期：2022-10-12

---

## 核心要点

- 2022 年 10 月 4 日，ClickHouse Cloud 进入公开 beta（public beta）——核心设计与自建不同：数据放在所有节点共享的对象存储上，因此无需配置副本与分片，对象存储本身已复制、近乎无限扩展，且比块存储便宜数倍。
- v22.9 六项更新中最有分量的是 `annoy` 索引（ANN 向量检索，实验性）、`KeeperMap` 引擎（实验性）、`insert_quorum = auto`，以及官方 Node.js（TypeScript）客户端。
- 只读用户可通过 `changeable_in_readonly` 允许修改特定设置（如线程数、表过滤），解决了只读权限「一刀切」的问题。
- 本月查询反驳「线程越多越快」：同一份 `INSERT … FROM s3(...)` 单线程约 12 万行/秒、默认线程 32 万行/秒、4 线程最优 42.8 万行/秒；再多线程则可能跑不完。
- 读取侧同理：`max_threads` 默认时 100 条并发查询吞吐约 3.776 QPS，把 `max_threads = 1` 后升到 13.122 QPS，高 3 倍。
- 结论是并发量大的场景应当主动**调低**每查询线程数，而不是调高。

## 导读

这份月报的两条线正好互补：一条是产品线，宣布 ClickHouse Cloud 公开 beta，并解释了它和「自己拿 VM 或 K8s 跑 ClickHouse」在架构上的根本差别——共享对象存储取代了副本与分片。另一条是运维线，用一个可复现的基准实验说明 `max_threads` 的调优方向经常和被直觉相反：单查询要快就加线程，但要让集群整体吞吐高，反而要减线程。读完你会拿到两组具体数字，以及一个可迁移的判据：线程数决定的是单查询的并行度，而并发查询数决定的是要不要为每个查询保留那么多并行度。

---

这个月，我们先用一些重要的天气信息开场，然后深入 9 月版本，最后聊点线程相关的事。

顺便说一句，如果你是在我们网站上读这篇文章的——你知道每月简报也可以直接投递到你的邮箱吗？在[这里](https://discover.clickhouse.com/newsletter.html)订阅。

## ClickHouse Cloud Beta

如果你是这份简报的常读读者，那你一定知道我们一直在努力构建 [ClickHouse Cloud 托管服务](https://clickhouse.com/cloud)。2022 年 10 月 4 日（周二），我们把 beta 版本开放给了全世界！

它不只是一个 ClickHouse 托管服务。今天，当你自己运行 ClickHouse 时，大概是跑在某些 VM 或 Kubernetes pod 上，并配置复制、分片、集群、分布式表等等，来实现高可用与可扩展性。ClickHouse Cloud 不是这么做的。我们把数据移到了所有 ClickHouse 节点都能访问的共享对象存储上。这样一来，就不需要为复制和分片额外配置任何东西——对象存储本身已经是复制的，而且实际上可以无限扩展。此外，对象存储比块存储便宜好几倍。

这为什么重要？作为用户，你受益于显著更低的存储价格，以及「数据存储全部由我们打理」带来的易用性。不用再搭副本和分片，也不用担心扩缩容时怎么重新平衡它们。不用再操心升级（我们替你做）。备份也不用操心了（同样我们替你做）。当然，我们为 ClickHouse Cloud 提供 7×24×365 的监控与支持。

ClickHouse Cloud 是唯一由 ClickHouse 创造者构建、并从底层就为云设计的官方 ClickHouse 托管服务。试一试吧！

这里有[发布博客](https://clickhouse.com/blog/clickhouse-cloud-public-beta)、一份[快速入门指南](https://clickhouse.com/docs/en/quick-start/)，当你准备好时，去[我们的网站](https://clickhouse.com/)点「Try it now」按钮。请记住它仍是 beta 服务，所以我们非常欢迎你的反馈。另外也别忘了报名这个月晚些时候的[发布网络研讨会](https://clickhouse.com/company/events/cloud-beta)，直接从我们团队那里了解 ClickHouse Cloud。

> 💡 **译注**：把数据从本地块存储换成共享对象存储，改变的不只是价格，还有「一致性与延迟的边界」。原来靠复制保证副本一致、靠分片分摊写入，现在多个计算节点直接读同一份对象存储，省掉了副本同步与再平衡，代价是每次读都要跨网络拉对象、延迟比本地盘高一个量级——所以这类架构通常要配合本地缓存和预取，把频繁访问的元数据与热数据留在计算节点上。理解这一点，就能明白为什么「共享存储」路线能自动解决扩缩容，却不能无条件替代所有本地盘的性能特征。

## 即将举行的活动

把这些记进日历：

**ClickHouse v22.10 发布网络研讨会**
 * **_什么时候？改为：_** 10 月 26 日（周三）9 am PST / 6 pm CEST
 * **_怎么参加？_** 在[这里](https://clickhouse.com/company/events/v22-10-release-webinar)注册。

**ClickHouse Cloud 发布网络研讨会**
 * **讲什么？** 来参加我们托管服务的线上揭幕。我们会走一遍所有功能，也会带你看看幕后。我们等不及要告诉你全部细节！
 * **什么时候？** 10 月 27 日（周四）9 am PST / 6 pm CEST
 * **怎么参加？** 在[这里](https://clickhouse.com/company/events/cloud-beta)注册。

**AWS re:Invent**
 * **讲什么？** ClickHouse 团队会有不少人在 re:Invent 现场！有兴趣和我们碰个面、喝一杯、聊聊 ClickHouse 吗？告诉我们！
 * **在哪？** 内华达州拉斯维加斯
 * **什么时候？** 2022 年 11 月 29 日 – 12 月 3 日

## ClickHouse v22.9

这是今年第一个秋季版本，带来了一些很不错的新特性：

1. [向量搜索（ANN）](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/annindexes) ClickHouse 新增了索引类型 `annoy`。它实现了用于近似最近邻（Approximate Nearest Neighbor，ANN）搜索的索引，可以在多维空间中快速找到最近邻（也就是向量搜索）。这是实验性特性。
2. [KeeperMap 表引擎](https://github.com/ClickHouse/ClickHouse/pull/39976) 新的表引擎 `KeeperMap` 可以把少量键值数据存在 ClickHouse Keeper 或 ZooKeeper 里。这是实验性特性。
3. [自动选择 quorum](https://clickhouse.com/docs/en/operations/settings/settings/#settings-insert_quorum) 现在可以设置 `insert_quorum = auto`，让 ClickHouse 自动选择副本中的多数派，等写入到这些副本之后再向客户端返回成功。注意：使用 insert_quorum 会让插入变慢。
4. [只读用户现在可以改设置了](https://clickhouse.com/docs/en/operations/settings/constraints-on-settings/) 允许只读用户修改某些设置（例如线程数或表过滤）是有用的。设置项 `changeable_in_readonly` 就是干这个的。
5. [INTERSECT DISTINCT 与 EXCEPT DISTINCT](https://github.com/ClickHouse/ClickHouse/pull/40792) 在合并两条查询的结果时，用 INTERSECT（只返回两条查询里都存在的行）和 EXCEPT（只返回在第一条里存在、第二条里不存在的行）现在可以去掉重复行了。
6. [官方 Node.js 客户端](https://github.com/clickhouse/clickhouse-js) ClickHouse 现在有官方 Node.js 客户端，用 TypeScript 写的。它支持通过 HTTP(S) 读写数据。试一试吧！

看看[发布网络研讨会的幻灯片](https://presentations.clickhouse.com/release_22.9/)、[录像](https://youtu.be/rK2BsaaaOCA)，然后请升级（除非你想留在长期支持版 LTS 上）。

## 本月查询：线程越多不一定越好

很多人在用了一段时间 ClickHouse 之后，都会发现线程的神奇。也许加载数据比你期望的慢，也许某条查询比你老板希望的慢。于是你搜一下，在某个老旧 StackOverflow 问题的回答里读到了 [max_threads](https://clickhouse.com/docs/en/operations/settings/settings/#settings-max_threads)，以及它能如何加速一切。

然而，正如生活和技术的常态，事情没那么简单！

默认情况下，ClickHouse 会根据可用 CPU 核数来推断合适的线程数。你可以用 `SELECT getSetting('max_threads')` 查看它当前是多少。例如在我的 MacBook Pro 上它返回 10，也就是 Apple M1 芯片的核数（是的，ClickHouse 能在 ARM 上跑！）。

你可以把它调大以使用更多线程，但它并不总是好使。例如试试这个（先按[这里](https://clickhouse.com/docs/en/getting-started/example-datasets/ontime/#creating-a-table)建好表结构）：

```
INSERT INTO ontime SELECT *
FROM s3('https://clickhouse-public-datasets.s3.amazonaws.com/ontime/csv_by_year/*.csv.gz', CSVWithNames)
SETTINGS max_threads = 100
```

除非你有一台真正的大机器，它是跑不完的——而且过程中会吃掉大量内存。实际上，100 个线程里每一个都是一个独立的插入子查询，都需要自己的内存来获取和写入数据。

那是不是应该设 `max_threads = 1`？嗯，也许——对我来说，上面这条查询限制成单线程时插入速度大约是每秒 12 万行。不设 `max_threads` 时是每秒 32 万行。但对我来说最优的插入速度出现在 4 线程——每秒 42.8 万行，比线程自动探测快了约 33%。有时候值得做点实验。

同样地，读数据时线程也不是越多越好。是的，更多线程意味着一条查询可以拿到更多 CPU 时间片。但它也意味着有更多独立的状态，必须在返回结果前全部合并回去。最重要的是，每条查询用很多线程会降低能同时跑的查询数（QPS）。

例如，用 [UK Property Price Paid 数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)，我们可以这样查最流行的街道名：

```
SELECT count(), street FROM uk_price_paid
GROUP BY street ORDER BY count() DESC
```

前三名是：High Street、Station Road、London Road。接下来 7 名里有 Church Road、Church Street、Church Lane——在一个君主既是国家元首又是教会领袖的君主制国家里，这也许并不意外。

上面这条查询在我机器上耗时 0.2 秒。如果设 `max_threads = 1` 则是 0.5 秒。所以线程越多越好，对吧？

在这个场景下，是的——除非我想把这条查询并发跑很多次。我可以用 `clickhouse-benchmark` 并发执行 10 条查询各 10 次（总共 100 次）：

```
clickhouse-benchmark -c 10 -i 100 -q "<query>”
```

在我机器上，跑完 100 次查询大约需要 27 秒，略低于每秒 4 条（按结果里的 `QPS: 3.776`）。

而设成 `max_threads = 1` 后大约需要 10 秒，也就是每秒 13 条（`QPS: 13.122`）。查询吞吐高出三倍！而我们做的只是改了线程数——是调低，不是调高。一般规律是：如果你预期会有大量并发查询，就应当考虑显式调低每条查询的线程数。

## 阅读角

我们最近在读：

- [ClickHouse Cloud 进入公开 Beta](https://clickhouse.com/blog/clickhouse-cloud-public-beta) 这是新服务的发布博客——它是由我们（ClickHouse 的创造者）提供的、唯一官方 ClickHouse 托管服务。
- [把数据导入 ClickHouse——第 3 部分——使用 S3](https://clickhouse.com/blog/getting-data-into-clickhouse-part-3-s3) 「如何把数据弄进 ClickHouse」系列的第 3 部分。也看看第 1、2 部分（[这里](https://clickhouse.com/blog/getting-data-into-clickhouse-part-1)和[这里](https://clickhouse.com/blog/getting-data-into-clickhouse-part-2-json)）。
- [用 ClickHouse 做数据可视化——第 1 部分——Grafana](https://clickhouse.com/blog/visualizing-data-with-grafana) 「用 ClickHouse 做数据可视化」系列的第一篇。我们从 Grafana 开始，接下来会有 Superset 和 Metabase 的文章。

感谢阅读，下个月见。还有，请务必试试 ClickHouse Cloud！

ClickHouse 团队

---

## 总结

- **共享对象存储是 ClickHouse Cloud 与自建部署的架构分水岭**：副本与分片交由对象存储的自我复制与扩展能力承担，扩缩容不再需要再平衡。
- **代价是访问延迟**：对象存储在远端，读路径必然比本地块存储慢，因此这类架构依赖缓存与预取策略，不能只看「便宜数倍」这一面。
- **`max_threads` 影响的是单查询并行度，不是集群吞吐**：插入场景的最优点在 4 线程（42.8 万行/秒），到 100 线程则可能因内存耗尽而跑不完。
- **并发场景要反向调参**：`max_threads` 默认时 100 次并发查询只有 3.776 QPS，改成 1 反而到 13.122 QPS，因为多线程状态合并与资源争抢的开销超过了并行收益。
- **判据可以这样记**：查询越长、数据越大、并发越低 → 加线程；查询短、并发高 → 减线程。
- **v22.9 里两个实验性特性要谨慎上生产**：`annoy` 索引与 `KeeperMap` 引擎都标注为实验性，`insert_quorum = auto` 则会以插入延迟换取写入确认的可靠性。


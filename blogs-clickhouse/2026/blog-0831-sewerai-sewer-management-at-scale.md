# SewerAI 如何用 ClickHouse 大规模现代化下水道管理

> 原文标题：How SewerAI is using ClickHouse to modernize sewer management at scale
> 原文链接：https://clickhouse.com/blog/sewerai-sewer-management-at-scale
> 发布日期：2026-05-14

---

## 核心要点

- SewerAI 用计算机视觉自动识别下水道管道缺陷，ClickHouse 承担平台里的实时分析层，让城市能在**数秒内**从**数十亿行**检测数据里取出洞察。
- 架构上把原本需要 join **40 多张** Postgres 表的数据，反范式化（denormalization）成单张「Megatable」，行数达**数千亿**，用一张表换掉查询时的所有 join。
- 复制链路演进：Confluent + Debezium + Kafka → 自建 Debezium + AWS Kinesis → **PeerDB** → **ClickPipes**；ClickHouse 于 2024 年 7 月收购 PeerDB，ClickPipes 在其基础上提供原生 Postgres CDC connector。
- 关键的降本手段不是加算力，而是「只刷最近一层数据」：把 materialized view 的刷新范围从全量缩到最近约 **70 秒**。
- 其他优化包括所有 clean 表加 projections、用 dictionaries 替代 `LEFT ANY JOIN`、把 `DISTINCT` 换成 `LIMIT`，以及**先过滤再 join**——后者带来约 **3 倍**提速、算力减半。
- 最近三个月数据量翻了 **3 倍**、读写操作涨了 **10 倍**，而算力占用基本持平，更新不再失败、没有积压，分析结果保持最新。

## 导读

这是一篇来自 2025 年 5 月奥斯汀 ClickHouse meetup 的客户案例分享，讲 SewerAI 如何把一套以 Postgres 为源的分析系统改造成能扛住实时洪水式写入的 ClickHouse 方案。核心问题是：把 Postgres 的 40 多张表原样镜像过来之后，查询时的 join 太贵，而反范式化成一张 Megatable 之后，刷新视图的算力又顶到了价格档位的上限。作者的解决路径是「减少每次刷新的数据量」而非「加机器」，效果是数据量三倍、操作十倍而算力不变。读完你能拿到一套可直接照搬的 Postgres → ClickHouse 增量建模与查询优化清单。

---

下水道管理是件脏活。从爬进灌满污泥的管道，到盯着无穷无尽的检测录像找裂缝和腐蚀，这是件又难又不讨好的差事——大多数人都乐于把它交给 [SewerAI](https://www.sewerai.com/) 这群人。

SewerAI 正在构建行业里第一个基于 Web 的地上地下基础设施管理平台。它由下水道评估专业人员创建，用计算机视觉自动完成缺陷识别，简化检测团队之间的协作，并提供基于云的工具来存储、分析检测数据并据此采取行动。

ClickHouse 支撑着平台内的实时分析层，让城市能在数秒内从数十亿行检测数据中取得洞察。「我们几乎从公司成立起就在用 ClickHouse，」Sabrina 说，「有很多功能都建立在它之上，一路也踩了不少坑、学了不少教训。」

在 [2025 年 5 月奥斯汀的 ClickHouse meetup](https://clickhouse.com/videos/cWF8HgOCYZc) 上，Sabrina 详细分享了其中一条教训：团队如何把整个数据集反范式化成一张巨大的「Megatable」来交付实时分析，同时把成本控制住。

## 让一个长期被忽视的行业现代化

如果你曾在街上看到穿制服的工人把摄像头放进井盖，那你很可能目睹了一次下水道检测。

「你以为你的 Netflix 推荐已经够糟了，」Sabrina 开玩笑说，「总得有人去看那些视频然后说：『嘿，这里有个裂缝，那里有树根。哇，这管道里好多水——希望只是水。还有这些老鼠在这儿干嘛呢？』」

市政部门依赖这些录像来决定修什么、什么时候修。但在一个长期缺乏技术投入的行业里，他们用的往往还是过时的系统。「我们见过 DVD、一摞摞的 CD，一些大城市还在用传真机，」Sabrina 说。而随着从业者老龄化、临近退休，下一代人可没被训练过怎么操作一条传真线路。

SewerAI 成立于 2019 年，就是为了解决这个问题。用 Sabrina 的话说，公司的创始人们问的是：「为什么非得让人去看这些视频？这活儿很无聊，而且你得识别出一致的模式。听起来正好是 AI 的活儿，对吧？」

[ClickHouse](https://clickhouse.com/cloud) 就是在这里进入画面的。「我们有海量的数据，想用它训练 AI 去识别视频里的问题，」Sabrina 说，「我们当初就是为了这个开始用 ClickHouse 的，效果很好。」

但随着团队深入，他们发现这个行业需要的不只是更聪明的视频审阅，而是一个现代化的数据平台。团队开始构建一套完整的、基于云的地下基础设施管理系统。他们最初选了 Postgres——事务型工作流的老牌选择。但在分析场景上，它撑不住。

「假设你是一位市政工作人员，」Sabrina 说，「你半小时后要开会，而基于你过去九个月灌进 SewerAI 的数据，你要论证自己需要更多卡车。你根本没时间跑一条要跨九个月数据、40 多张关系型 Postgres 表的查询。你需要立刻拿到答案。」

## 从 Postgres 到 PeerDB 再到 ClickPipes

第一个挑战是把所有这些 Postgres 数据弄进 ClickHouse。他们最初的方案用的是 Confluent 加 Debezium 和 Kafka 流。「这套跑得挺好——一直到我们做 SOC-2 合规，」Sabrina 说，「然后他们说：『不行，Confluent 得拿掉。』」

B 计划是自建 Debezium 并配合 AWS Kinesis。「我不推荐这个方案，」她说，「它的扩展性很差，而且你会花大量时间去调试你的 Debezium 服务端。」

最终他们找到了 [PeerDB](https://www.peerdb.io/)。「基本上就是接上你的 Postgres，它每天每秒钟把数据抽出来搬进 ClickHouse，」Sabrina 说，「一面完美的镜子。」

「觉得 PeerDB 很酷的不止我们，」她补充道，并提到 [ClickHouse 于 2024 年 7 月收购了 PeerDB](https://clickhouse.com/blog/clickhouse-acquires-peerdb-to-boost-real-time-analytics-with-postgres-cdc-integration)。「当你正在用的数据库把你的方案买了，你就知道自己选对了。」

那次收购为 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 铺了路，它在 PeerDB 基础上把数据接入做得更简单。截至 2025 年 5 月，ClickPipes 已提供原生的 [Postgres CDC connector](https://clickhouse.com/cloud/clickpipes/postgres-cdc-connector)，让团队点几下就能把整个 Postgres 数据库复制到 ClickHouse Cloud。对于刚开始把数据从 Postgres 复制到 ClickHouse 的人，Sabrina 的建议是：「从 ClickPipes 开始。」

![0_sewerai.png](https://clickhouse.com/uploads/0_sewerai_6f2f3a5581.png)

在 SewerAI，客户数据从 Postgres 流向 ClickHouse，以支撑快速、实时的分析。

## Megatable 觉醒

把数据弄进 ClickHouse 只是开始。「现在数据在 ClickHouse 里了——然后呢？」Sabrina 问，「现在我们可以拿它做实时分析了，对吧？ClickHouse 很棒，ClickHouse 真的快。但只有一个问题……」

问题是 PeerDB 是把他们的 Postgres schema 一张表一张表镜像过来的。这意味着查询时他们仍然得 join 40 多张表。这在 Postgres 里也许还能跑（很慢地跑），但在 ClickHouse 里，这让太多性能白白留在了桌上。

为了修这个问题，他们转向了一种经典的数据库优化技术：[反范式化](https://clickhouse.com/docs/data-modeling/denormalization)。「我们做的本质上是避免在查询时做 join，」Sabrina 解释道。通过跨表复制数据，他们能大幅降低分析查询的成本。

第一步是清洗与格式化——把嵌套 JSON 和可空字段变成结构化、格式化的表。「我们有很多默认值信息需要处理，」Sabrina 说，「这一步我们用 ClickHouse 的 [materialized view](https://clickhouse.com/docs/materialized-views) 做的。」

但真正的突破来自 ClickHouse 新的 [refreshable materialized view](https://clickhouse.com/docs/materialized-view/refreshable-materialized-view)。「我得说，我太爱这个功能了，」她说。这类视图让团队可以 join 多张表、应用业务逻辑，并持续把结果写入一张反范式化的表——也就是「Megatable」。

「从名字你就能看出来，它相当大，」Sabrina 说。Megatable 有数千亿行，是 SewerAI 实时分析的动力来源。「如果你是我们的客户，你调出过去六个月的数据、跑你的分析，然后 boom——你的查询打到 Megatable 上。一张表，大量重复信息。但我们不在乎，因为它查询很快。」

![1_sewerai.png](https://clickhouse.com/uploads/1_sewerai_bec58b88c5.png)
数据经过 materialized view 和 refreshable view 流入单张反范式化的 Megatable。

> 💡 **译注**：为什么「先反范式化再查」在 ClickHouse 里是必要的，而不是可选的优化？ClickHouse 没有传统意义上的 B-tree 二级索引，join 的执行方式依赖 hash join——右表会被整体读进内存建哈希表。40 多张表链式 join 意味着多次建表、多次全量扫描，而且中间结果的行数会随 join 深度被放大。反范式化把这件事从「每次查询做一次」变成「刷新时做一次」，查询端退化成对单表的范围扫描，`ORDER BY` 键能直接把扫描裁剪到需要的分区和时间段。代价是存储放大和刷新时的算力开销——这也正好解释了下一节为什么会撞上「算力永远打满」的天花板。

## 数据的海啸

建成 Megatable 解决了一个问题，却制造了另一个。「我们这套系统算力开销相当大，毕竟有那么多复制、join 和插入，」Sabrina 解释道，「按我们的价格档位，算力容量基本上永远处于打满状态。」

每当客户执行大规模操作时，这种压力就会到达临界点——比如上传成千上万个视频，或者批量编辑检测记录。「这会引发一道数据海啸涌进 Postgres，穿过你的 PeerDB 流，进入 PeerDB 的表，」Sabrina 说，「然后它会撞上那些视图，把算力容量冲爆。」

随着更新开始失败，积压开始堆积。与此同时，新数据还在不停流入，形成了 Sabrina 所说的「数据版的交通堵塞。出了一起事故，然后所有人堵在路上两小时，等着通过。」

分析滞后得太厉害，客户开始察觉。「到那个地步，」她说，「你就知道自己有麻烦了。」

作为一家创业公司，SewerAI 必须持续增长。但用 Sabrina 的话说，「更多客户意味着更多数据，更多数据意味着更多海啸。」随着数据量暴涨，团队清楚：想扩大业务，就得找到更高效的方式保持漂浮。

![2_sewerai.png](https://clickhouse.com/uploads/2_sewerai_e79e4dae43.png)

SewerAI 的数据存储与查询量激增，导致更新失败和积压。

## 把系统变聪明

SewerAI 没有靠加算力来续命的奢侈，只能让系统本身更聪明。他们从一个简单问题开始：「我们真正关心的只是新数据，那为什么要对整库跑查询？」Sabrina 说。他们不再针对全量数据集刷新 materialized view，而是只查最近那一层数据，通常是最近 70 秒。「这对我们帮助很大，」她说。

从这里开始，一切就是砍掉低效环节。他们给所有 clean 表加上 [projections](https://clickhouse.com/docs/sql-reference/statements/alter/projection)，Sabrina 说这对「我们的算力成本非常有帮助」。他们拥抱了 [dictionaries](https://clickhouse.com/docs/sql-reference/dictionaries)，在重复查找场景下证明「比 `LEFT ANY JOIN` 高效得多」。他们还发现，连 join 表的顺序都有影响——听起来是「废话」的一刻，但差别巨大。

他们还重写查询以提升性能。把 [DISTINCT](https://clickhouse.com/docs/sql-reference/statements/select/distinct) 换成 [LIMIT](https://clickhouse.com/docs/sql-reference/statements/select/limit)，减轻了负载。但最大的收益来自提前过滤。「看在老天的份上，别学我——先过滤再 join，」Sabrina 说，「这相当于速度提升三倍、算力成本减半——简直是离谱。」

结果自己会说话。过去三个月里，数据量翻了 3 倍，读写操作涨了 10 倍。然而算力占用保持平稳。「我们不再有失败的更新，」Sabrina 说，「也正因如此，我们没有积压。所以分析结果是最新的，客户很满意。」

## 扩展下水道管理

展望未来，团队的首要任务之一是完成他们向 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 的迁移，以理顺数据流入 ClickHouse Cloud 的路径。「这是我们正在和 ClickHouse 那些非常友善、响应迅速又有耐心的同事一起推进的事，」Sabrina 说。

他们也在专注于扩展 refreshable view，并尽一切努力把成本控制住。「我觉得这个问题人人都能理解，除非你在 FAANG 工作、钱不是问题，你们这些幸运的家伙，」她开玩笑地补充道。

SewerAI 的历程证明：没有哪个行业太冷门——也没有哪个行业太脏——不适合上现代数据平台。借助 ClickHouse，Sabrina 和团队构建出一套能承受实时基础设施数据洪流的系统，既对客户需求保持响应，也能随公司扩张持续演进。

想了解 ClickHouse Cloud 如何帮你扩展数据运维？[免费试用 30 天。](https://clickhouse.com/cloud)

## 总结

- **先解决复制，再解决建模**：PeerDB / ClickPipes 让 Postgres → ClickHouse 的镜像变得无痛，但这只是把「join 40 张表」的成本原样搬了过来，真正的难题在下一层。
- **反范式化是性能的分界线**：把 join 从查询时移到刷新时，查询端退化成单表扫描，但代价是存储放大与刷新算力——一旦算力成为瓶颈，它又会变成新的天花板。
- **降本靠缩小刷新窗口，不靠加机器**：只刷最近约 70 秒的数据，而不是对着全量数据集重算，这是整篇里性价比最高的一招。
- **查询侧的四件小事都值得做**：projections、dictionaries 替代 `LEFT ANY JOIN`、`DISTINCT` 换 `LIMIT`、join 表顺序，每一项单独看都不大，叠起来很可观。
- **先过滤再 join 收益最大**：作者实测约 3 倍提速、算力减半。原因是过滤后参与 hash join 的行数变少，内存与中间结果同步缩小。
- **数据量涨三倍、操作涨十倍而算力不变**，这才是「优化有效」的判据——如果扩容先于优化，成本会随业务线性上涨。

一句话概括：SewerAI 把「反范式化 + 只刷增量窗口 + 查询侧精细优化」三件事叠起来，用不变的算力扛住了三倍数据增长。

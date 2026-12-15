# Cloud CIRCUS 如何用 ClickHouse 加速并简化日志分析

> 原文标题：How Cloud CIRCUS used ClickHouse to speed up and simplify log analytics
> 原文链接：https://clickhouse.com/blog/cloud-circus-used-clickhouse-speed-up-simplify-log-analytics
> 发布日期：2026-07-30
> 原文作者：ClickHouse

---

## 核心要点

- Cloud CIRCUS 的建站平台 BlueMonkey 在 AWS 上支撑 **2000 多个客户站点**，每个站点一套 CloudFront，每天产生**数千万条访问日志**。
- 原先用 Athena 分析这些日志：每个 CloudFront 分布都要单独建表，跨站查询要跑 **2000+ 条独立查询**，耗时数小时，且按扫描量计费、成本不可预测。
- 换到自建的 ClickHouse（单台 **4 vCPU / 32 GB** 的 EC2）后，单站点的日访问量查询从 **16 秒降到 0.043 秒**；跨全部域名聚合 **4.7 亿行以上 9 秒内完成**。
- 导入管线用 EventBridge + ECS 定时扫 S3 按域名加载，再用 **Fargate 切成 20 个并行任务**，全量导入从数小时缩短到 **30 分钟以内**。
- 成本从「按查询量浮动」变成「约 **300 美元/月的固定开销**」；Athena 在低查询量时约 100 美元/月，但多跑几次全站聚合就会反超。
- 一个容易漏的 schema 细节：Athena 把 HTTP 状态码存成整数，但 CloudFront 日志里会出现 `000`，所以 ClickHouse 里这一列必须是字符串。

## 导读

这是一篇客户案例，讲东京 SaaS 公司 Cloud CIRCUS 怎么把 CloudFront 日志分析从 Athena 搬到自建 ClickHouse。故事的关键不在「ClickHouse 更快」这句话，而在两处结构性差异：Athena 要求每个 CloudFront 分布一张表，导致跨 2000 个站点的分析必须拆成 2000 多条查询；而 ClickHouse 可以把所有日志并进一张表，用一条查询做完。第二个差异是计费模型——按扫描量付费让成本随分析次数上升，而固定规格的 EC2 让成本变成一条平线。文章还给了导入管线的具体做法（S3 → EventBridge/ECS → Fargate 20 路并行）和几个可复用的工程细节。

---

## 从 Athena 到 ClickHouse

[Cloud CIRCUS](https://cloudcircus.jp/) 的使命是让营销人员的工作更轻松。这家总部位于东京的 SaaS 公司提供一整套数字工具，帮助日本各地的企业简化营销流程。其中一款产品是 [BlueMonkey](https://bluemonkey.jp/)，一个让任何人都能轻松搭建和管理专业网站的 CMS 平台。

如今 BlueMonkey 在 AWS 上支撑着 2000 多个客户站点，每个站点都有自己的 CloudFront 分布。这套架构让内容分发保持快速，但同时也每天产生数千万条访问日志。这些日志对于追踪错误、理解用户行为很重要，可用 Amazon Athena 查询它们既慢又贵，还难以扩展。团队需要一种更好的方式来一次性分析所有这些日志，而不是跑几千条独立查询，还要担心不可预测的成本。

在[ 2025 年 1 月东京的 ClickHouse meetup](https://clickhouse.com/ja/videos/tokyo-meetup-cloudcircus-accelerating-cloudfront-log-analysis) 上，基础设施工程师 Kyurin Shu 分享了 Cloud CIRCUS 是如何通过切换到 ClickHouse 解决这个问题的。起初只是一次实验，最终变成了一条强力的自管理分析管线——比原来的方案更快、更容易自动化，成本效益也高得多。

最初，Cloud CIRCUS 用 Athena 分析存放在 S3 里的 CloudFront 日志。但随着 BlueMonkey 接入更多客户，性能开始下滑。每个客户站点都有自己的 CloudFront 分布，每天产生数百万条新日志记录。「用 Athena 分析所有日志很难，」Kyurin 说，「CloudFront 实例和记录都太多了，耗时太长，花的钱也太多。」

最大的痛点之一是结构。Athena 要求每个 CloudFront 分布对应一张独立的表，这让跨所有站点的查询变得很困难。性能也被拖累：拉入新日志可能要花几小时，连简单查询返回结果都很慢。更麻烦的是，Athena 按扫描的数据量计费，因此成本既高又不可预测。

Kyurin 和团队开始寻找替代方案。「我们想，如果能在自己搭的 ClickHouse 环境上分析 CloudFront 日志，那就太好了，」他说。他们被 ClickHouse 的开源模式以及「大规模聚合很快」的口碑吸引。同样重要的是，它提供了一条把所有日志数据合并进单张表的路径，从而摆脱 Athena 按查询计费的模式。

不过他们并不想盲目上手。「我们认为这在一定程度上能解决速度和成本问题，」Kyurin 说，「当然，我们也想做个技术评估，测一下 ClickHouse 的性能。」于是他们在 EC2 上搭了个概念验证，跑了一些基准测试。结果足够好，足以支撑一次完整迁移。

## 构建新系统

团队一开始保持简单。他们创建了一台运行 Amazon Linux 2023 的 EC2 实例，4 vCPU、32 GB 内存，并用[官方 RPM 包](https://clickhouse.com/docs/install#install-from-rpm-packages)安装 ClickHouse。「我们从一台小服务器起步，用于技术验证并压低成本，」Kyurin 说。ClickHouse server 和 client 都跑在同一台机器上，这让早期测试阶段的管理很方便。

接下来是 schema 设计。为了保持一致性，团队照搬了 Athena 用于 CloudFront 日志的表结构。「这确保我们得到的结果与 Athena 执行的那些查询相似，」Kyurin 解释。这也让对比两个系统更容易。有一处必须调整：Athena 把 HTTP 状态码存为整数，但由于某些 CloudFront 日志会包含 `000` 这样的值，ClickHouse 里这一列需要是字符串。他们使用了 [MergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree) 引擎，按天分区，按 `host_header` 和 `date` 排序——这套设置很适合他们计划的聚合查询。

表准备好后，他们转向导入日志。CloudFront 日志本来就在投递到 S3，并按域名组织在文件夹里。使用 ClickHouse 的 [s3 表函数](https://clickhouse.com/docs/sql-reference/table-functions/s3)，他们可以一次拉取某个日期范围内跨多个文件的日志，而不必手工列出每个文件。为了在导入时清理数据，他们配置 ClickHouse 跳过前两行表头，并把占位的短横线当作空值处理。这套设置简单，速度也足够，初次数据加载顺利完成。

更大的挑战是规模。「所有站点日志的数据量相当大，」Kyurin 解释，「一次性全部插入会花很多时间。」为了自动化这个过程，他们用 Amazon EventBridge 和 ECS 搭了一条管线。一个定时的批处理任务扫描 S3、取出域名列表，然后为每个域名把相关日志加载进 ClickHouse。「这样我们就把一切自动化了，」他说。

![Cloud CIRCUS 的自动化日志导入管线：CloudFront 日志经 S3 与 ECS 流入运行在 EC2 上的 ClickHouse。](https://cms.clickhouse-dev.com:1337/uploads/455025117_34c69730_c6e0_491a_998e_7528c66d8561_88b403b054.png)

为了进一步提速，他们用 AWS Fargate 把导入并行化。日志被拆分到 20 个任务，每个任务处理一组不同的域名。「原本一次性插入要花好几小时，现在 30 分钟内就能完成，」Kyurin 说。为了避免压垮系统，他们限制并发任务数量，把内存使用率控制在 80% 以下，在速度和稳定性之间取得了不错的平衡。

随着新架构就位、自动化跑起来，Cloud CIRCUS 现在有了一条精简的自管理日志分析管线，能跟上不断增长的流量。「通过把日志插入流程系统化，我们得以持续、高效地处理重复的日志写入，」Kyurin 说。

> 💡 **译注**：为什么要按域名切 20 个任务，而不是直接开大一点的机器？因为瓶颈不在单机 CPU，而在「一次 `INSERT` 要扫多少 S3 文件、在 ClickHouse 里攒多少 part」。单条大插入会在服务端堆出巨量 part，触发 merge 压力甚至 `Too many parts`；切成 20 个按域名分片的任务后，每个任务的写入量和 part 数量都降到可控范围，同时 Fargate 的算力是临时的、按秒计费。把并发上限卡在内存 80% 也是为了同一个目的——`INSERT` 的峰值内存远高于查询，宁可少跑几个任务，也不要让 merge 与写入撞在一起。

## 更快的查询，更低的成本

新管线落地后，Cloud CIRCUS 在查询性能上看到了明显改善。在东京 meetup 上，Kyurin 演示了一条日访问量统计查询：在 Athena 里约需 16 秒，在 ClickHouse 里只要 **0.043 秒**。

而且这还只是一个站点。当跨全部域名做聚合时，ClickHouse 在 **9 秒内**完成查询，扫描超过 **4.7 亿行**。在 Athena 里，同样的分析意味着要跑 2000 多条独立查询，可能要花几小时才完成。

「就查询速度和便利性而言，ClickHouse 更胜一筹，」Kyurin 说。

性能只是故事的一部分。另一个重大收益是成本可控。用 Athena 时，Cloud CIRCUS 按扫描的数据量按查询计费，大规模分析既昂贵、月度成本又难以预测。而 ClickHouse 跑在固定规格的 EC2 实例上，成本相对平稳，约为**每月 300 美元**。

虽然在查询量较低时 Athena 看起来更便宜（约每月 100 美元），但 Kyurin 指出：「用 ClickHouse，不管跑多少查询你付的都是固定金额。」他补充说，反过来说，「用 Athena，价格取决于查询次数，多跑几次跨全站的聚合查询，成本很容易超过 ClickHouse。」

通过把日志合并进单张表、自动化数据摄入、在本地 ClickHouse 上跑查询，团队从一个碎片化、按查询付费的方案，走到了一个集中式管线——更快、更易管理，而且是按规模设计的。

## 用 ClickHouse 扩展日志分析

对 Cloud CIRCUS 来说，采用 ClickHouse 改变了他们对大规模日志分析的思考方式。「通过从 Athena 迁移到 ClickHouse，我们既省了时间也省了成本，」Kyurin 说。「最重要的是，我们不再每次跑查询都担心费用，这让人松了一口气。」

有了更快的查询、可预测的成本和全自动的管线，Kyurin 和团队现在拥有一个能随 BlueMonkey 增长而扩展、轻松支撑数千个客户网站的系统。通过简化自己的数据工作流，他们也更有能力为所服务的营销人员和企业做同样的事。

想进一步了解 ClickHouse、看看它如何提升你团队数据工作流的速度与可扩展性，[免费试用 ClickHouse Cloud 30 天](https://clickhouse.com/cloud)。

## 总结

- **结构性收益大于性能收益**：Athena 的「每个 CloudFront 分布一张表」把跨站分析拆成 2000+ 条查询；ClickHouse 单表就能装下全部站点的日志，一条 SQL 完成聚合。这才是 16 秒 → 0.043 秒之外真正省下来的东西。
- **计费模型决定分析习惯**：按扫描量付费会让人不敢多查；固定规格的 EC2（约 300 美元/月）把成本变成平线，团队才敢做全站级别的探索式分析。低查询量时 Athena 确实更便宜，交叉点在「全站聚合跑几次」。
- **schema 迁移要留神脏值**：HTTP 状态码在 CloudFront 日志里可能是 `000`，Athena 的整数列放不下，ClickHouse 侧必须用字符串；这类「官方文档没写、日志里真实存在」的值，迁移时最好先用样本数据验证。
- **导入并行度要按资源上限设计**：20 个 Fargate 任务 + 内存占用压在 80% 以下是刻意的取舍，目的是不让写入 part 的堆积与 merge 撞车；盲目加并发只会换来 `Too many parts`。
- **这套方案的上限在单机**：4 vCPU / 32 GB 的单节点撑住了当前规模，但没有副本与分片，后续站点数再涨需要考虑扩容或 ClickHouse Cloud。

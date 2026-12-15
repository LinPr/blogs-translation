# ClickHouse 2022 年 9 月简报：删除数据也能让你心情更好

> 原文标题：ClickHouse Newsletter September 2022: Deleting data can make you feel better
> 原文链接：https://clickhouse.com/blog/newsletter_2022_september
> 发布日期：2022-09-14

---

## 核心要点

- ClickHouse 22.8 是一个 **LTS（长期支持）版本**，带来了 2022 年最受期待的特性 **Lightweight Deletes**（轻量级删除）：`DELETE FROM … WHERE` 只把命中行标记为已删除，查询时透明过滤，物理清理由后台 merge 完成。
- 与旧的 `ALTER TABLE … DELETE` 相比，轻量级删除不再重写整个数据文件；由于 ClickHouse 数据文件默认最大可达 **150 GB**，旧方式的开销极高。
- 轻量级删除仍是**异步**的，想等它做完需要显式设 `mutations_sync = 2`。
- 22.8 还包含：`Date32`/`DateTime64` 日期范围扩展到 **1900–2299**、S3 上**并行分布式插入**、**JSON 格式日志**、schema 推断可推断日期与数字、交互模式下可设**查询参数**、以及 7 种新增 `Pretty` 输出格式。
- 官方明确建议：只要你在用 `ALTER TABLE … DELETE`，几乎都应改用 `DELETE FROM … WHERE`。当时该特性仍需 `SET allow_experimental_lightweight_delete = 1` 打开。
- ClickHouse Cloud 当时已临近公开上线，可申请 early access。

## 导读

这份 9 月简报的主线是 22.8 LTS：它把「删数据」这件事从一次昂贵的全文件重写，改成了「先打标记、查询时过滤、merge 时清理」的延迟删除。文中用一个稳定币投资组合的小例子把这条链路走了一遍——三行数据、一次 `DELETE FROM`，把亏了 32% 的那个币从表里摘出去。读者能从中拿到的不是 API 用法（那只有两行 SQL），而是「为什么这条路径比 mutation 便宜」以及它仍有异步语义这个代价。简报后半段还盘点了 v22.8 其余六项改动、当月的活动与阅读材料。

---

这个月 ClickHouse 过得挺热闹。我们发布了 **Lightweight Deletes**——2022 年最受期待的 ClickHouse 特性之一。同时，ClickHouse Cloud 的公开上线也临近了（可以在[这里](https://clickhouse.com/cloud)申请 early access）。

下面聊聊 ClickHouse 22.8 LTS（长期支持）版本里那些亮眼的功能、新 `DELETE` 查询的一个简单示例，以及过去一个月里关于 ClickHouse 的各种故事。

顺便说一句，如果你是在我们网站上读这篇文章的——你知道每月简报也可以直接投递到你的邮箱吗？在[这里](https://discover.clickhouse.com/newsletter.html)订阅。

## 即将举行的活动

把这些记进日历：

**ClickHouse v22.9 发布网络研讨会**
 * **_什么时候？_** 9 月 22 日（周四）9 am PST / 6 pm CEST
 * **_怎么参加？_** 在[这里](https://clickhouse.com/company/events/v22-9-release-webinar)注册。

**硅谷 ClickHouse Meetup**
 * **_讲什么？_** 来和其他用户一起坐坐，听听 PostHog、Grafana 和 Barracuda 都在用 ClickHouse 做什么。
 * **_在哪？_** 加州圣何塞
 * **_什么时候？_** 9 月 28 日（周三）6 pm PST
 * **_怎么参加？_** 在[这里](https://www.meetup.com/clickhouse-silicon-valley-meetup-group/events/288140358/)注册。

**AWS re:Invent**
 * **_讲什么？_** ClickHouse 团队会有不少人在 re:Invent 现场！有兴趣和我们碰个面、喝一杯、聊聊 ClickHouse 吗？告诉我们！
 * **_在哪？_** 内华达州拉斯维加斯
 * **_什么时候？_** 2022 年 11 月 29 日 – 12 月 3 日

## ClickHouse v22.8 LTS

我们新的长期支持版本已经发布，带来很多新特性：

1. **[DELETE 查询](https://clickhouse.com/docs/en/sql-reference/statements/delete/)** 终于来了！轻量级删除是我们 [2022 路线图](https://github.com/ClickHouse/ClickHouse/issues/32513)里呼声最高的特性之一，而我们提前好几个月就交付了。如果你现在正在用 `ALTER TABLE … DELETE`，那么几乎在所有场景下都应该改用 `DELETE FROM … WHERE`。它的执行成本低得多，不过仍然是异步的（设 `mutations_sync = 2` 可以等查询完成）。
2. **[扩展日期范围](https://github.com/ClickHouse/ClickHouse/pull/39425)** `Date32` 与 `DateTime64` 现在支持 1900 到 2299 年的日期（此前是 1925 到 2283）。
3. **[从 S3 并行分布式插入](https://github.com/ClickHouse/ClickHouse/pull/39107)** 单机上 ClickHouse 插入数据本来就非常快（通常是每秒数百万行）。但如果你有一个机器集群，现在可以在所有机器上并行地从 S3 插入。也许每秒几十亿行也是可能的？应该有人试试。
4. **[JSON 日志](https://github.com/ClickHouse/ClickHouse/pull/39277)** ClickHouse 现在可以以 JSON 格式输出日志。这让导入日志管理软件、并在其中查询变得更容易。当然，你也可以导入 ClickHouse 本身。
5. **[推断日期与数字](https://github.com/ClickHouse/ClickHouse/pull/39186)** 使用 schema 推断时，你现在可以告诉 ClickHouse 尝试从字符串中推断日期和数字。
6. **[查询参数](https://github.com/ClickHouse/ClickHouse/pull/39906)** 现在可以在交互模式下设置。例如，要定义一个名为 `user` 的参数，只需写 `SET param_user = alexey`。
7. **[更多 Pretty 格式](https://github.com/ClickHouse/ClickHouse/pull/39646)** 又多了 7 种，总数接近 70 种。我个人喜欢 `PrettyMonoBlock`，不过所有格式确实都挺「pretty」。

看看[发布网络研讨会的幻灯片](https://presentations.clickhouse.com/release_22.8/)、[录像](https://youtu.be/yob7AnaBJz0)，然后请升级——这是一个长期支持版本。

## 本月查询：删除数据也能让你心情更好

这个月我们保持简单。也带一点点玩笑意味。

如果 ClickHouse 22.8 里只有一个新特性是你必须试的，那就是新的 DELETE 查询。到目前为止，在 ClickHouse 里删除特定行的唯一方式是使用 `ALTER TABLE table DELETE WHERE cond` 语句。它会**异步重写**所有包含命中条件行的数据文件。由于 ClickHouse 的数据文件默认最大可达 150 GB，这种做法的开销非常大，可能带来显著的 CPU 和内存消耗。

新的 DELETE 查询走的是另一条路。它并不立即物理删除所有数据，而只是用一个隐藏列把指定行**标记为已删除**。数据仍然在那里，但会在查询中被透明地过滤掉。实际上，所有查询都会额外带上一个条件 `WHERE _deleted = false` 来执行。之后，当 ClickHouse 在后台合并文件时，会在 merge 过程中丢弃那些被标记为已删除的行。

来看看新的 DELETE 查询有多好用。

纯属娱乐，我们建一张表，放一个稳定币投资组合（`cost` 是 2022 年 1 月 1 日每枚币的买入成本，`price` 是 2022 年 8 月 26 日的价值）：

```
CREATE TABLE mymoney engine = MergeTree ORDER BY coin AS
SELECT 'USDC' AS coin, 1000 AS amount, 1.0002 AS cost, 0.9999 AS price
UNION ALL SELECT 'USDT', 1000, 1.0001, 1.00
UNION ALL SELECT 'USTC', 1000, 1.00, 0.0275
```

然后算一下我们的组合收益：

```
SELECT sum(amount * cost) cost, sum(amount * price) value,
value - cost gain_loss, 1 - value / cost pct  FROM mymoney
```

我们亏掉了 32% 的钱！发生了什么？原来 TerraUSD（USTC）终究不是那么[「稳定」的稳定币](https://www.investopedia.com/terrausd-crash-shows-risks-of-algorithmic-stablecoins-5272010)。

不过没关系，DELETE 查询会处理这个问题：

```
SET allow_experimental_lightweight_delete = 1
DELETE FROM mymoney WHERE coin = 'USTC'
```

现在我们的组合收益看起来好多了。要是现实真这么简单就好了……

> 💡 **译注**：轻量级删除之所以便宜，是因为它把「删」的成本从写入路径挪到了读路径与后台合并：写入时只往隐藏列 `_deleted` 写一个标记，代价接近一次普通写入；查询时通过额外的过滤条件跳过这些行，代价是一次廉价的位图判断；真正的物理回收则摊到本来就要做的 merge 上，几乎不额外花钱。相比之下，`ALTER TABLE … DELETE` 是一次 mutation，要读取命中分区里的每个数据文件、重写一遍再替换，文件越大越贵。代价是「删除」不再是立即可见的物理事实：在 merge 完成前，磁盘上仍留着这些行，所以对「必须立刻彻底清除」的合规场景（例如 GDPR 删除请求），轻量级删除只能保证查询层面不可见，不能用它来证明数据已从磁盘消失。

## 阅读角

我们最近在读：

1. [Cloudflare 博客：用 ClickHouse 做日志分析](https://blog.cloudflare.com/log-analytics-using-clickhouse/) 除了用 ClickHouse 支撑实时 HTTP 与 DNS 分析（[链接](https://blog.cloudflare.com/http-analytics-for-6m-requests-per-second-using-clickhouse/)、[链接](https://blog.cloudflare.com/how-cloudflare-analyzes-1m-dns-queries-per-second/)），Cloudflare 也用 ClickHouse 存储内部日志。从 Elasticsearch 迁到 ClickHouse 之后，他们得以去掉采样，在节省成本的同时提供快速查询。
2. [ClickHouse 的 Grafana 插件——2.0 发布](https://clickhouse.com/blog/clickhouse-grafana-plugin-2.0) 我们广受欢迎的 ClickHouse Grafana 插件 2.0 版现在支持 HTTP 连接和 JSON 数据类型，以及其他一些改动。来看看！
3. [探索海量真实数据集：ClickHouse 里 100 多年的气象记录](https://clickhouse.com/blog/real-world-data-noaa-climate-data) 把一百多年的气象数据导入 ClickHouse 是什么样子，以及你可以怎么用。
4. [把数据导入 ClickHouse——第 1 部分](https://clickhouse.com/blog/getting-data-into-clickhouse-part-1)和[第 2 部分](https://clickhouse.com/blog/getting-data-into-clickhouse-part-2-json) 手把手把 Hacker News 的数据导入 ClickHouse，并在上面跑一些有趣的查询。
5. [用 Decodable 的 Change Stream 能力把 MySQL CDC 同步到 ClickHouse](https://youtu.be/Nvy1HWB1mT0) Decodable 在这个视频里演示了如何把数据从 MySQL 同步到 ClickHouse。
6. [新的 ClickHouse 采用者](https://clickhouse.com/docs/en/introduction/adopters/) 本月有个有趣的补充，欢迎任天堂模拟器 [Dolphin](https://twitter.com/delroth_/status/1567300096160665601)。也欢迎开源广告拦截器 [AdGuard](https://adguard.com/en/blog/adguard-dns-2-0-goes-open-source.html) 和非营利项目 [OONI](https://twitter.com/OpenObservatory/status/1558014810746265600?s=20&t=hvcDU-LIrgCApP0rZCzuoA)。也把自己加进去吧！

感谢阅读，下个月见！

ClickHouse 团队

---

## 总结

- **22.8 是 LTS，升级优先级高**：轻量级删除是路线图里呼声最高的特性，官方建议把绝大多数 `ALTER TABLE … DELETE` 换成 `DELETE FROM … WHERE`。
- **轻量级删除用空间和可见性换写入成本**：删除只是往隐藏列 `_deleted` 打标记，查询时按 `WHERE _deleted = false` 过滤，物理数据等后台 merge 时回收。
- **它不是同步操作**：想等删除完成需要 `mutations_sync = 2`；在 merge 之前，被删的行仍然占据磁盘，不能用于「必须立刻物理清除」的合规证明。
- **当时仍要开关**：22.8 里这个特性还需 `SET allow_experimental_lightweight_delete = 1` 才能使用，后续版本才成为默认能力。
- **同版本的其他实用改动**：`Date32`/`DateTime64` 扩到 1900–2299、S3 并行分布式插入、JSON 格式日志、schema 推断支持日期与数字、`SET param_xxx` 形式的查询参数。
- **`Pretty` 格式接近 70 种**：格式化输出是 ClickHouse 交互体验的一部分，不需要额外工具就能在终端里看清结果。

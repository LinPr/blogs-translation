# ClickHouse 2022 年 11 月简报：数据混淆的净化作用

> 原文标题：ClickHouse Newsletter November 2022: The purifying effects of obfuscation
> 原文链接：https://clickhouse.com/blog/newsletter_2022_november
> 发布日期：2022-11-10

---

## 核心要点

- ClickHouse Cloud 计费简化为两项：计算与存储；2022 年 11 月 15 日前还额外赠送 500 美元额度。
- ClickHouse 在上个月收到了第 100,000 个 commit。
- v22.10 的五项更新里最实用的是把备份直接写到 S3 bucket（支持全量与增量、单表/单字典/整库），以及用 `SET setting_name = DEFAULT` 重置设置项。
- 「too many parts」检查放宽：分区内平均 part 大于 10 GiB 时不再报错，由新设置 `max_avg_part_size_for_too_many_parts` 控制（默认 10 GiB），使 100+ TB 的大分区成为可能。
- `min_age_to_force_merge_seconds` 强制合并老 part，能在 `FINAL` + `do_not_merge_across_partitions_select_final` 场景下减少查询期合并。
- 本月查询介绍内置的 ClickHouse Obfuscator：把 UK Property Price Paid 数据集（2676 万行）混淆后行数不变、价格分布形状基本保持，均价从 208,231 微变为 223,585；但它不做加密也不做哈希，因此混淆后的数据集**不能无条件对外分享**。

## 导读

这篇月报的正文其实在回答一个很具体的工程问题：拿不到生产数据时，怎么造出一份「特征对得上」的测试数据。作者先说明为什么人工合成数据常常坏事——基数、数值范围和空值比例一偏，`GROUP BY` 的内存占用和耗时就会差出几个数量级，测出来的性能结论完全不可信。然后给出 ClickHouse 自带的解法 `clickhouse-obfuscator`，用真实的英国房价数据集做前后对比，证明行数、均值、最高值和分布形状都能保住。最后一句提醒最关键：它保留特征的方式恰恰意味着它没有做脱敏，别把它当匿名化工具用。

---

你知道吗，ClickHouse 是世界上查询 JSON 文件最快的工具？[这里](https://clickhouse.com/blog/worlds-fastest-json-querying-tool-clickhouse-local)有证据！

另外，你有没有想过 ClickHouse 二进制文件如果画成图会是什么样？我们想过。它很大、很漂亮——而且是灰色的？在[这里](https://youtu.be/sz9SES5-mdc?t=2319)看看。

这个月，继续往下读，你会看到 ClickHouse Cloud 简化的定价、一整份「巡演日历」式的活动安排、ClickHouse 22.10 的新特性、一点现代数据集炼金术，以及你每月固定剂量的轻松读物。

顺便说一句，如果你是在我们网站上读这篇文章的——你知道每月简报也可以直接投递到你的邮箱吗？在[这里](https://discover.clickhouse.com/newsletter.html)订阅。

## ClickHouse Cloud——简化的定价

好消息：我们把 ClickHouse Cloud 服务的定价简化了。现在只对两样东西收费：计算和存储。到[价格页](https://clickhouse.com/pricing)看细节。而且在接下来几天内——到 2022 年 11 月 15 日——我们额外提供 500 美元额度。

10 月 27 日，我们播出了官方的发布网络研讨会。我们聊了为什么做、以及如何构建 ClickHouse Cloud，做了演示，也回答了大家的问题。在[这里](https://clickhouse.com/company/events/cloud-beta)看录像。

## 巡演日历（也就是「即将举行的活动」）

接下来几周会排满 ClickHouse 活动。我们期待在线上或线下见到很多人。看看你可以在哪里找到其他 ClickHouse 用户（以及我们）：

**ClickHouse v22.11 发布网络研讨会**
 * **_什么时候？_** 11 月 17 日（周四）9 am PST / 6 pm CEST
 * **_怎么参加？_** 在[这里](https://clickhouse.com/company/events/v22-11-release-webinar)注册。

**ClickHouse Cloud 上手工作坊**
 * **_讲什么？_** 听我们团队讲如何迈出使用 ClickHouse Cloud 的第一步。我们会讨论架构、数据建模、视图、数据摄取和性能调优——最后留出问答时间。
 * **_什么时候？_** 11 月 10 日（周四）10 am PST（AMER 场）

**Meetup** 我们会举办一系列 meetup，演讲来自 ClickHouse 用户和专家。带着你的好奇心和问题来，也带上几位同事和朋友！

**斯德哥尔摩 Meetup**
 * **_什么时候？_** 12 月 1 日（周四）6 pm（在[这里](https://www.meetup.com/clickhouse-stockholm-user-group/events/289492084/)注册）
 * **_演讲者：_** RELEX、ClickHouse

**柏林 Meetup**
 * **_什么时候？_** 12 月 5 日（周一）6 pm（在[这里](https://www.meetup.com/clickhouse-berlin-user-group/events/289311596/)注册）
 * **_演讲者：_** Deutsche Bank、BENOCS、ClickHouse

**纽约 Meetup**
 * **_什么时候？_** 12 月 6 日（周二）6 pm（在[这里](https://www.meetup.com/clickhouse-new-york-user-group/events/289403909/)注册）
 * **_演讲者：_** Bloomberg、Disney、Prequel、Rokt、ClickHouse

**特拉维夫 Meetup**
 * **_什么时候？_** 1 月 16 日（周一）6 pm（在[这里](https://www.meetup.com/clickhouse-tel-aviv-user-group/events/289599423/)注册）
 * **_演讲者：_** 待公布

## ClickHouse v22.10

过去一个月里，ClickHouse 收到了第 100,000 个 commit！你可以用 `git log` 去找它，不过先来看看 10 月版本的新特性：

1. [备份到 S3](https://clickhouse.com/docs/en/manage/backups/#configuring-backuprestore-to-use-an-s3-endpoint) ClickHouse 现在可以把数据备份到 S3 bucket。你可以备份（和恢复）单独的表与字典，也可以备份整个数据库。全量和增量备份都支持。
2. [重置设置](https://github.com/ClickHouse/ClickHouse/pull/42187) 现在可以用 `SET setting_name = DEFAULT` 把一个设置项重置为默认值。
3. [总是合并老 part](https://github.com/ClickHouse/ClickHouse/pull/42423) 你可以用 `min_age_to_force_merge_seconds` 指定「part 存在超过一定时间后就被合并」。这样就能保证经过一段时间后，数据落在尽可能少的文件里，从而提升查询性能。当它与 `do_not_merge_across_partitions_select_final` 一起配合 [`FINAL` 修饰符](https://clickhouse.com/docs/en/sql-reference/statements/select/from/#final-modifier)使用时也有帮助，因为 ClickHouse 就不必在查询期再去合并这些文件。
4. [too many parts](https://github.com/ClickHouse/ClickHouse/pull/42002) 我们放宽了 too many parts 的检查。默认情况下，如果分区里活跃 part 的数量超过 300（可通过 `parts_to_throw_insert` 配置），ClickHouse 会抛异常。这次改动之后，只要平均 part 大小超过 10 GiB 就不再报错，从而允许非常大的分区（100+ TB）。它由新设置 `max_avg_part_size_for_too_many_parts` 控制（默认 10 GiB）。
5. [随机数据](https://github.com/ClickHouse/ClickHouse/pull/42411) 为了帮你生成比均匀分布更真实的随机数据，现在新增了 11 个 `rand*` 函数。例如 `randNormal` 和 `randExponential`。

另外还有一项预览特性：
1. **Kafka Connect Sink** 我们开始开发官方的 ClickHouse Kafka Connect sink。它将支持 exactly-once 语义，且不依赖任何第三方组件。当前源码在[这里](https://github.com/ClickHouse/clickhouse-kafka-connect)。如果你在用 ClickHouse 搭配 Kafka，试一试并给我们反馈！

看看[发布网络研讨会的幻灯片](https://presentations.clickhouse.com/release_22.10/)和[录像](https://youtu.be/sz9SES5-mdc)，然后请升级（除非你想留在长期支持版 LTS 上）。

## 本月查询：数据混淆的净化作用

有用的数据集就像大颗钻石：难找，但非常值钱。而当你手上有一些时，通常会把它们锁在安全的地方——保险库或者数据库里。不幸的是，最好的数据集往往包含客户的敏感信息、专有数据或商业秘密。于是它们永远只存在于生产数据库里，即使是为了内部开发和测试，也得改用别的数据，通常是人造生成的测试数据。

然而人工合成数据常常有缺陷。它通常不能准确反映真实数据的样子。维度基数、数值的范围与分布、空值的比例等特征，往往与真实数据相去甚远。对于「扫描大量数据才能得到结果」这类查询的开发和测试来说，这是个重大问题——而这恰好是 ClickHouse 擅长的事。

举个例子，对于包含 `GROUP BY dimension` 的查询，`dimension` 的基数是几百还是几十亿，内存占用和性能会有巨大差别。`GROUP BY` 会用哈希表计算，每个去重值一个 key。几百个键值对很容易放进内存，查询快如闪电——而如果是几十亿个值，哈希表就得溢写到磁盘，查询会慢得多，甚至可能失败。

那么，我们如何用一份「特征上（比如列中值的基数）接近真实数据、但本身不是真实数据」的数据来开发和测试呢？

一个答案是混淆（obfuscation）。而 ClickHouse 实际上自带一个混淆器：Linux 上是 `clickhouse-obfuscator`，Mac 上是 `clickhouse obfuscator`。文档在[这里](https://clickhouse.com/docs/en/operations/utilities/clickhouse-obfuscator/)。

ClickHouse Obfuscator 会把一个数据集作为输入读进来，输出一个特征非常相似、但不包含相同实际值的数据集。让我们用 [UK Property Price Paid](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid/) 数据集看看它是怎么工作的。

先看一些高层特征：

```
SELECT count(), avg(price), max(price) FROM uk_price_paid

┌──count()─┬──────avg(price)─┬─max(price)─┐
│ 26763022 │ 208231.24594106 │  932540400 │
└──────────┴─────────────────┴────────────┘
```

如我们所见，这份数据集里房地产交易总数是 2670 万笔，均价约 20.8 万英镑，历史最高成交价 9.32 亿英镑。
让我们把它混淆一下：

```
clickhouse obfuscator --structure "price Int64, date UInt16, postcode1 String, postcode2 String, type String, is_new UInt8, duration String, addr1 String, addr2 String, street String, locality String, town String, district String, county String, category String" --input-format Parquet --output-format Parquet --seed "${RANDOM}${RANDOM}${RANDOM}${RANDOM}" < uk_price_paid.parquet > obfuscated.parquet
```

注意我们在这里把一个 Parquet 文件转成了另一个 Parquet 文件——混淆器可以处理非 ClickHouse 数据！
再看看混淆后数据集同样的特征是什么样：

```
SELECT count(), avg(price), max(price) FROM file('obfuscated.parquet')

┌──count()─┬─────────avg(price)─┬─max(price)─┐
│ 26763022 │ 223585.90603467726 │  994963827 │
└──────────┴────────────────────┴────────────┘
```

行数没变——但均价和最高价都略有变化。
连价格分布也基本保持原样。例如 100 万英镑以下的价格分布：

```
SELECT band, q1.count AS real, q2.count AS obfuscated FROM
(SELECT floor(price, -5) band, count() count FROM file('uk_price_paid.parquet') GROUP BY band) q1
LEFT JOIN
(SELECT floor(price, -5) band, count() count FROM file('obfuscated.parquet') GROUP BY band) q2
USING band WHERE band < 1e6 ORDER BY band

┌───band─┬────real─┬─obfuscated─┐
│      0 │ 8728237 │    8803178 │
│ 100000 │ 9277684 │    7936176 │
│ 200000 │ 4422328 │    5148196 │
│ 300000 │ 1944389 │    1906225 │
│ 400000 │  975584 │    1493438 │
│ 500000 │  465029 │     361164 │
│ 600000 │  291360 │     221633 │
│ 700000 │  178879 │     249621 │
│ 800000 │  117307 │     113644 │
│ 900000 │   77406 │     166402 │
└────────┴─────────┴────────────┘
```

值得注意的是，混淆器并不加密、也不哈希数据——所以并非所有信息都丢失了（这是有意为之，为了保留特征）。因此，把一个混淆后的数据集随便分享给别人并不是自动安全的。但它应该能大大降低分享门槛，并且对内部用途尤其有用——比如应用的开发与测试。

> 💡 **译注**：混淆器的取舍在「保留分布」与「抹掉取值」这两件事之间——它按列整体做**值域内的置换与重标定**（同一列中真实取值被映射成同分布下的其它取值），所以基数、分桶计数、空值比例这些「形状」信息基本不变，而具体的邮编、门牌、成交价则不再是真实的那一笔交易。这也正是它不能当脱敏工具的原因：行与行之间的相关性、极值、稀有类别仍然存在，只要结合外部信息做关联推断，仍有重新识别个体的可能。真正的匿名化（如 k-匿名、差分隐私）会牺牲分布精度来换取可证明的隐私保证，目标完全不同——选工具前先明确你要的是「像真的」还是「查不到人」。

祝你和 ClickHouse Obfuscator 玩得开心——说不定你能借此放出一两个有用的数据集。

## 阅读角

我们最近在读：

1. [**快 100 倍：GraphQL Hive 从 Elasticsearch 迁移到 ClickHouse**](https://clickhouse.com/blog/100x-faster-graphql-hive-migration-from-elasticsearch-to-clickhouse) The Guild 测了 InfluxDB、TimescaleDB 和 ClickHouse，用来替换他们现有的 Elasticsearch。毫不意外（至少对我们来说），ClickHouse 是明显的赢家——查询时间 100ms，而 TimescaleDB 是 3 秒、InfluxDB 是 5 秒。从 Elasticsearch 切到 ClickHouse 后，The Guild 现在可以摄取数十亿条事件，而不只是数百万条。

![average_read_time.png](https://clickhouse.com/uploads/average_read_time_1e59bdec8f.png)

2. [**ClickHouse 的 13 个「致命原罪」**](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse)以及如何避开它们 如果你在用 ClickHouse，这篇博客就是写给你的。万圣节前，我们梳理了 ClickHouse 用户最常踩的 13 个坑——以及怎么避开。读一读，里面大概有几个你自己踩过（也许还有一两个你正要踩）。

3. [**世界上查询 JSON 文件最快的工具**](https://clickhouse.com/blog/worlds-fastest-json-querying-tool-clickhouse-local)——ClickHouse 对上 Spark SQL 这类通用工具，也对上 OctoSQL、SPyQL 这类专用工具，结果都领先。

4. [**用 Fluent Bit 把 Kubernetes 日志发到 ClickHouse**](https://clickhouse.com/blog/kubernetes-logs-to-clickhouse-fluent-bit) 和 [**把 Nginx 日志发到 ClickHouse**](https://clickhouse.com/blog/nginx-logs-to-clickhouse-fluent-bit) 这是一个两部分系列，讲如何用 Fluent Bit 这个日志处理器与转发器把日志摄取进 ClickHouse。你该试试把日志放进 ClickHouse——磁盘上的数据量很可能比现在小得多，看板也会快得多！

5. [**用 ClickHouse 做数据可视化——第 3 部分——Metabase**](https://clickhouse.com/blog/visualizing-data-with-metabase)——这是我们用不同 UI 在 ClickHouse 里做数据可视化系列的第 3 部分。第 3 部分讲 Metabase，第 1 部分讲 Grafana，第 2 部分讲 Superset。

6. [**用 IN 查询与反范式化优化星型模型查询**](https://medium.com/datadenys/optimizing-star-schema-queries-with-in-queries-and-denormalization-cc281bbe19a5)——这里有一些加速「合并多表数据」的 ClickHouse 查询的巧妙技巧。例如把 `JOIN` 换成 `IN`，把查询时间从 19 秒降到 130 毫秒。

7. [**深入对比：ClickHouse vs PostgreSQL**](https://posthog.com/blog/clickhouse-vs-postgres)——和许多其它公司一样，Posthog 从 PostgreSQL 起步，后来迁到 ClickHouse。这里他们较详细地讲了当时的思考以及获得的收益。另外还有很多可爱的刺猬。

感谢阅读，下个月见。

_ClickHouse 团队_

---

## 总结

- **合成数据的核心缺陷是分布不对，而不是值不对**：基数、范围、空值比例一偏，`GROUP BY` 的哈希表大小和溢写行为就完全不同，性能测试结论随即失效。
- **混淆器保留「形状」、替换「取值」**：行数、均值量级、分桶分布基本一致（2676 万行、均价 20.8 万→22.4 万英镑），适合开发与压测。
- **它不是脱敏工具**：不做加密、不做哈希，行间相关性与极值仍在，混淆后的数据集不能无条件外发，内部使用才是它的定位。
- **它能处理非 ClickHouse 格式**：输入输出都走 `--input-format` / `--output-format`（示例是 Parquet），因此也能用于数据湖里的测试数据制备。
- **v22.10 放宽 too many parts 是给大分区开的口子**：`max_avg_part_size_for_too_many_parts` 默认 10 GiB，part 平均够大时不再受 300 个上限约束，但小 part 频繁写入的负载仍会撞上原检查。
- **备份到 S3 与 `SET … = DEFAULT` 是运维侧最直接的两个改进**：前者补上了备份归档的最后一环，后者让「临时调大再恢复」不必再靠记默认值。


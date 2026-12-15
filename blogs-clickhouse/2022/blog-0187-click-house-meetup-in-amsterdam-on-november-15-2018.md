# ClickHouse 阿姆斯特丹 meetup：2018 年 11 月 15 日

> 原文标题：ClickHouse Meetup in Amsterdam on November 15, 2018
> 原文链接：https://clickhouse.com/blog/click-house-meetup-in-amsterdam-on-november-15-2018
> 发布日期：2022-07-12
> 原文作者：ClickHouse Editor

---

## 核心要点

- 第 20 场 ClickHouse meetup 在阿姆斯特丹举办，选址对全欧洲的人都很方便，参会者来自奥地利、捷克、德国等地。
- 本地公司参与度很高，包括 Booking.com、Crobox、Marktplaats（eBay）、MessageBird 等。
- MessageBird 的两位数据工程师 Aleksandar Aleksandrov 与 Felix Mattrat 讲了如何用 ClickHouse 分析短信及其它消息的投递过程。
- 六场演讲覆盖四条线：消息投递分析（MessageBird）、字符串处理优化（ClickHouse 团队的 Nikolay Kochetov）、时序数据库实践（Qrator Labs 的 Konstantin Ignatov）、以及 ClickHouse 对 TimescaleDB 与 InfluxDB 的时序负载对比测试（Altinity 的 Aurimas Jacikevicius）。
- Crobox 的 Roy Brondgeest 展示了 [ClickHouse Scala 响应式客户端](https://github.com/crobox/clickhouse-scala-client)及其配套的[查询构建 DSL](https://github.com/crobox/clickhouse-scala-client/wiki)；Alexey Milovidov 以一场查询性能分析演讲收尾。

## 导读

这是第 20 场 ClickHouse meetup 的会场记录，也是了解 2018 年底生态切面的一份快照：一个做短信投递的公司拿它做消息链路分析，一个做时序数据库的公司拿它当 TSDB 用，一个咨询公司拿它跟 TimescaleDB、InfluxDB 做基准测试，还有人在给 Scala 生态补客户端。读完你能看清当时社区关注的四件事——落地场景、内核优化、邻域替代、语言绑定。

---

第 20 场 ClickHouse meetup 在阿姆斯特丹举办。这个地点对来自欧洲各地的人都很方便，参会者中有来自奥地利、捷克共和国和德国的朋友。我们也很高兴见到许多本地公司的同行，包括 Booking.com、Crobox、Marktplaats（eBay）、MessageBird 等。

来自 MessageBird 的数据工程师 Aleksandar Aleksandrov 与 Felix Mattrat 展示了他们如何用 ClickHouse 分析短信及其它类型消息的投递过程：

![2018-meetup-amsterdam-november-1.jpeg](https://clickhouse.com/uploads/2018_meetup_amsterdam_november_1_492639ce58.jpeg)

ClickHouse 团队的 Nikolay Kochetov 演示了与字符串处理优化相关的新特性：

![2018-meetup-amsterdam-november-2.jpeg](https://clickhouse.com/uploads/2018_meetup_amsterdam_november_2_bcac5bd1a5.jpeg)

来自 Qrator Labs 的 Konstantin Ignatov 分享了他把 ClickHouse 当作时序数据库使用的经验：

![2018-meetup-amsterdam-november-3.jpeg](https://clickhouse.com/uploads/2018_meetup_amsterdam_november_3_866e7e8a48.jpeg)

来自 Altinity 的 Aurimas Jacikevicius 展示了在时序负载下 ClickHouse 与 TimescaleDB、InfluxDB 的基准对比：

![2018-meetup-amsterdam-november-4.jpeg](https://clickhouse.com/uploads/2018_meetup_amsterdam_november_4_30d3cfac75.jpeg)

来自 Crobox 的 Roy Brondgeest 介绍了 [ClickHouse Scala 响应式客户端](https://github.com/crobox/clickhouse-scala-client)及其打包提供的[查询构建 DSL](https://github.com/crobox/clickhouse-scala-client/wiki)：

![2018-meetup-amsterdam-november-5.jpeg](https://clickhouse.com/uploads/2018_meetup_amsterdam_november_5_902710f016.jpeg)

来自 Yandex 的 Alexey Milovidov 以一场关于 ClickHouse 查询性能分析的演讲为本次 meetup 收尾：

![2018-meetup-amsterdam-november-6.jpeg](https://clickhouse.com/uploads/2018_meetup_amsterdam_november_6_1c10a048af.jpeg)

> 💡 **译注**：为什么 2018 年前后「ClickHouse 能不能当 TSDB」会成为 meetup 上的常设议题？因为时序场景与 ClickHouse 的存储模型存在一处天然错位：时序数据是「设备/指标维度 + 时间戳 + 值」，写入几乎全是追加，查询几乎全带时间范围并按维度聚合——这部分 ClickHouse 处理得很好，按时间分区裁剪、按 (维度, 时间) 排序后范围扫描代价很低。麻烦在于两点：一是高基数标签（比如把 request_id 也做成 tag）会把排序键和索引撑爆；二是「最新值查询」这类点查在宽表上要扫很多列，不如专门的 TSDB 用倒排/标签索引来得快。所以当时的实践共识是：适合做长周期、大规模、聚合型的时序分析，不适合做高频点查与高基数标签检索。这段判断后来也解释了为什么会出现像 PromHouse 这类专门为 Prometheus 远程写入适配 ClickHouse 的项目。

---

## 总结

- 第 20 场 meetup 落地阿姆斯特丹，参会者横跨奥地利、捷克、德国，本地公司有 Booking.com、Crobox、Marktplaats（eBay）、MessageBird 等。
- 六场演讲构成一张 2018 年底的生态地图：MessageBird 讲消息投递分析、ClickHouse 团队讲字符串处理优化、Qrator Labs 讲时序库用法、Altinity 做时序基准对比、Crobox 发布 Scala 客户端、Alexey Milovidov 讲查询性能分析。
- 一个反复出现的信号是「ClickHouse 被拿去替代或对标专用时序数据库」——Altinity 的基准测试与 Qrator Labs 的实践分享是同一件事的两个侧面。
- 语言绑定也是社区成熟的标志：Crobox 的 Scala 客户端同时提供响应式接口与查询构建 DSL，说明用户不再满足于手拼 SQL 字符串。
- 原文只有讲者、议题与现场照片，没有幻灯片或录像链接；这一批材料的价值在于场景映射，而非技术细节。
- 页头发布日期 2022-07-12 是博客归档时间戳，真实活动时间是 2018 年 11 月 15 日。

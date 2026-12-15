# ClickHouse 莫斯科 meetup：2021 年 10 月 19 日

> 原文标题：ClickHouse Moscow Meetup October 19, 2021
> 原文链接：https://clickhouse.com/blog/click-house-moscow-meetup-october-19-2021
> 发布日期：2022-07-12
> 原文作者：Rich Raposa

---

## 核心要点

- 2021 年 10 月 19 日的线上 meetup 由联合创始人兼 CTO Alexey Milovidov 主持，现场到场超过 200 人，线上观看 3,853 人。
- ClickHouse 21.10 引入 User Defined Functions（UDF），可用 `CREATE FUNCTION` 以 lambda 表达式定义，例如 `CREATE FUNCTION a_plus_b AS (a, b) -> a + b`。
- 21.10 同时新增两个表引擎 Executable 与 ExecutablePool，可通过 stdin/stdout 用任意语言写的自定义脚本流式处理记录。
- 数据可以加密存储了：既支持 S3、HDFS、外部磁盘与本地磁盘的**整盘加密**，也支持**列级加密**。
- 路线图上的三件大事：用 C++ 写的 ClickHouse Keeper 替代 ZooKeeper、支持任意嵌套的半结构化 JSON、以及免批处理的异步插入模式。

## 导读

这场 meetup 是 ClickHouse 21.10 版本的一次集中发布说明：UDF、Executable/ExecutablePool 表引擎、落盘加密三组新能力当场演示，随后 CTO 用 40 分钟讲路线图——Keeper、半结构化数据、异步插入。读完之后你能知道 21.10 到底给了什么、这三项路线图特性各自想解决什么问题。原文还保留了 Q&A 里几个有意思的问题，以及结尾的社区入口链接。

---

2021 年 10 月 19 日，ClickHouse 组织了一场线上 meetup，由我们自己的联合创始人兼 CTO Alexey Milovidov 主持。ClickHouse 21.10 版本有大量新特性可以讨论，路线图上还有更多即将到来的新特性。

这场 meetup 现场到场超过 200 人，线上有 3,853 名观众。我们想感谢每一位实时参与的人。你可以在 YouTube 上[这里](https://www.youtube.com/watch?v=W6h3_xykd2Y)观看这场 meetup 的录像。

首席技术官 Alexey Milovidov 欢迎大家，并向社区介绍了 ClickHouse Inc. 的最新消息。ClickHouse 的资深软件工程师 Maksim Kita 首先讨论了 21.10 中可用的新 User Defined Functions（UDF）。UDF 可以用 `CREATE FUNCTION` 命令以 lambda 表达式的方式定义。例如：

```
CREATE FUNCTION a_plus_b AS (a, b) -> a + b
```

除了 UDF，还有两个新的表引擎——Executable 和 ExecutablePool——它们可以通过 stdin 和 stdout，用你喜欢的任何语言编写的自定义脚本来流式处理记录。细节请务必查看我们的[新培训课程《What's New in ClickHouse 21.10》](https://clickhouse.com/learn/lessons/whatsnew-clickhouse-21.10/)。

现在你可以对存储在 S3、HDFS、外部磁盘或本地磁盘上的数据进行加密。ClickHouse 开发者 Vitaly Baranov 和 Artur Filatenkov 讨论了在 ClickHouse 中加密静态数据的细节与收益。Vitaly 介绍了新的整盘加密功能，Arthur 介绍了列级加密。

![disk-encryption-performance.jpeg](https://clickhouse.com/uploads/disk_encryption_performance_80c4b61183.jpeg)

![arthur-filatenkov.jpeg](https://clickhouse.com/uploads/arthur_filatenkov_e06321b4f3.jpeg)

随后 Alexey 花了 40 分钟讨论 ClickHouse 路线图上一些令人兴奋的新特性，包括：

- ClickHouse Keeper：一个用 C++ 写的、面向 ClickHouse 的新协调系统，设计为 ZooKeeper 的替代品
- 支持处理半结构化数据，包括带有任意嵌套对象的 JSON 对象
- 异步插入模式——现在你不需要攒批就能插入数据了！

演讲结束后，Alexey 回答了用户关于以下问题的提问：

- 如何在 ClickHouse 中解析 User-Agent
- ClickHouse 开发者身上真的纹着 ClickHouse 纹身吗

![yaml-configuration.jpeg](https://clickhouse.com/uploads/yaml_configuration_8521694388.jpeg)

- 如果你对 ClickHouse 感到兴奋，一定要来 [Telegram](https://t.me/clickhouse_en) 找我们
- 我们还有一个社区 Slack workspace，请从[这里](https://clickhousedb.slack.com/)加入
- 如果你是 ClickHouse 新手、想看看它实际跑起来的样子，看看我们的[入门课程](https://clickhouse.com/learn/lessons/gettingstarted/)

> 💡 **译注**：为什么「异步插入模式」会被列为路线图三大件之一？因为 ClickHouse 的写入模型一直有个硬约束：每次 `INSERT` 都会立刻在磁盘上生成一个新的 part，而 part 太多会拖垮后台合并，所以官方长期要求客户端自己攒批（建议每批至少几千行、每秒不超过一两次插入）。这对流式场景很不友好——事件驱动的服务天然是一条一条来的，强行攒批要么增加客户端复杂度，要么引入 Kafka 之类的中间层。异步插入让服务端先把小插入缓冲进内存、再合并成批落盘，等于把「攒批」这件事从客户端挪到了服务端。同一场里讲的 ClickHouse Keeper 也是同一个思路：把外部依赖（ZooKeeper）换成自己能控的 C++ 实现，减少运维面和跨语言开销。

---

## 总结

- 21.10 的三组新能力是本文的实质内容：UDF（`CREATE FUNCTION` + lambda）、Executable/ExecutablePool 表引擎（stdin/stdout 流式接自定义脚本）、以及整盘加密与列级加密。
- 路线图三大件是 ClickHouse Keeper、任意嵌套的半结构化 JSON 支持、异步插入模式，它们分别对应「去掉外部依赖」「扩展数据模型」「降低写入门槛」。
- 活动规模：现场 200+ 人、线上 3,853 人，录像留在 YouTube，官方另有 21.10 新特性培训课程。
- 原文的 Q&A 部分保留了真实提问（含 User-Agent 解析与纹身玩笑），本文按原样翻译，未做筛选。
- 页头发布日期 2022-07-12 是博客归档时间戳，真实活动时间是 2021 年 10 月 19 日。

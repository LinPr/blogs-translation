# ClickHouse 2022 年 4 月简报：JSON、JSON、JSON

> 原文标题：ClickHouse Newsletter April 2022: JSON, JSON, JSON
> 原文链接：https://clickhouse.com/blog/clickhouse-newsletter-april-2022-json-json-json
> 发布日期：2026-07-20

---

## 核心要点

- v22.3 是 LTS 版本，主打特性是新增 `JSON` 数据类型：整份 JSON 文档可以直接写进一列，底层由 ClickHouse 自动生成动态子列，读取依然走列存路径。
- 同一版本 ARM 构建正式可用，覆盖 Docker 镜像（`docker run clickhouse/clickhouse-server`）以及 deb、rpm、apk 与二进制包，CI 里 ARM 功能测试已全绿。
- `S3` 磁盘作为存储已完成完整测试，在配置文件的 `<storage_configuration>` 段声明即可，但官方承认仍有性能问题在修。
- `Hive` 表函数支持直接读 Apache Hive 表，可 `INSERT INTO clickhouse_table SELECT * FROM hive(...)` 回流进 ClickHouse。
- 查询示例只用四条语句就走通嵌套对象与数组：`SELECT o.a, o.b.c, o.b.d[3]` 依次返回 1、2、3。
- 官方同时提醒 JSON 列的代价：结构未知就无法设置排序键，大数据集下应把时间戳等关键字段抽成独立列。

## 导读

这是 ClickHouse 2022 年 4 月的月度简报，主线是 22.3 LTS 里的 `JSON` 数据类型——它把「半结构化日志怎么进列存」这个老问题从「提前设计复杂 schema」变成了「整份文档塞进一列」。文中给了四条能直接跑的示例语句，并诚实地指出 JSON 列在排序键上的短板，以及官方推荐的折中做法：抽出常用字段做独立列。其余版块覆盖 ClickHouse Cloud 的 serverless 版 waitlist、一段 25 分钟的上手视频，以及 22.3 的 ARM、S3 磁盘与 Hive 表函数三项能力。

---

你好，这里是来自阿姆斯特丹的问候——这个季节郁金香正开得热闹。这是你的 4 月 ClickHouse 简报。我们发了一个新版本，里面有一个真的、真的、真的令人兴奋的特性（这么说会不会太激动了？我们不觉得！），ClickHouse 官网上也有新内容，还有更多。开始吧！

另外，下一个版本很快就到，我们邀请你参加[发布网络研讨会](https://clickhouse.com/company/events/v22-4-release-webinar/)，在发布当天直接从 ClickHouse 团队口中听到新特性。

## **ClickHouse Cloud 的 waitlist 现已开放！**

在 ClickHouse Inc. 跟我们聊过的人都知道，我们一直在埋头开发世界上第一个 ClickHouse 的 serverless 托管云服务。很多人也知道，上手 ClickHouse 很容易（单二进制，下载下来在哪儿都能跑），但要以副本和分片的规模运行 ClickHouse 就没那么直白了。

我们把 ClickHouse Cloud 做成「serverless」服务，意思是你不必配置任何实例、不必挑 CPU、内存与存储的规格，这些都在后台替你处理好。如果这听起来有意思，可以在[这里](https://clickhouse.com/cloud/)登记 ClickHouse Cloud 的 waitlist。

## **ClickHouse 上手入门**

说到官网新内容，看看这段 25 分钟的《Getting Started with ClickHouse》视频。ClickHouse 越来越受欢迎，很多人是第一次用它。为了帮他们，我们把上手 ClickHouse 需要知道的重点信息压缩进了一段「一杯咖啡时间」的视频（除非你只喝 espresso）。可以在[这里](https://clickhouse.com/company/events/getting-started-with-clickhouse/)听，也转给还不认识 ClickHouse 的朋友！

## **ClickHouse v22.3**

3 月 17 日我们发布了 ClickHouse 22.3 LTS，带了很多新特性（尤其是那个我们特别兴奋的）。它同时也是一个长期支持（LTS）版本，所以你可以用上一整年，我们会持续提供 bug 修复。如果你不打算每月都升级到最新版本，那就该待在 LTS 版本上！

22.3 里有什么：

1. [JSON](https://presentations.clickhouse.com/release_22.3/) 是一个新的数据类型，允许你把任意 JSON 文档直接摄取进一列。在底层，ClickHouse 会创建动态子列来存储数据，所以访问依然很快。

   历史上，在 ClickHouse 里存 JSON 文档时，你要为每个字段建一个表列。如果你事先知道数据长什么样，这没问题。但 JSON 往往不是这种情况，尤其是来自不同应用与服务的日志。要把这类「半结构化」数据放进 ClickHouse，经常得设计出[相当精巧的 schema](https://eng.uber.com/logging/)，牵涉数组和物化列。

   现在不用了！全部都可以放进一个 `JSON` 类型的列。这是个非常强大的特性，我们对此非常兴奋，试试看并告诉我们你的想法。
2. **ARM** 构建现在[以 Docker 镜像形式](https://hub.docker.com/r/clickhouse/clickhouse-server/tags)提供！例如，你可以在 macOS 上用 Docker 跑 ClickHouse：`docker run clickhouse/clickhouse-server`。ARM 构建的所有功能测试现在在我们的 CI 里都通过了。此外你还能拿到 deb、rpm、apk 和二进制包。
3. **[S3 磁盘](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree/#table_engine-mergetree-s3)**作为 ClickHouse 的存储现在也经过了完整测试。可以在 ClickHouse 配置文件的 `<storage_configuration>` 段里配置用 S3 做存储。注意：还有一些性能问题我们正在处理。
4. **[Hive 表函数](https://github.com/ClickHouse/ClickHouse/pull/34946)** 允许你直接读取 Apache Hive 表里的数据，并与 ClickHouse 里的数据联合。或者用 `INSERT INTO clickhouse_table SELECT * FROM hive(...)` 把数据插进 ClickHouse。

更多细节（包括现场演示）请看发布网络研讨会的[录像](https://www.youtube.com/watch?v=GzeANZzPras)。另外，也请[注册](https://clickhouse.com/company/events/v22-4-release-webinar/) 4 月 21 日（周四）9 am PST / 5 pm GMT 的 22.4 版本发布网络研讨会。

希望你喜欢这个版本，请升级！

## **本月查询：JSON、JSON、JSON**

让我们把新的 JSON 数据类型拿来遛一遛：

```
SET allow_experimental_object_type = 1;
CREATE TABLE json (o JSON) ENGINE = Memory
INSERT INTO json VALUES ('{"a": 1, "b": { "c": 2, "d": [1, 2, 3] }}')
SELECT o.a, o.b.c, o.b.d[3] FROM json
```

这条 select 语句会返回 1、2、3，你可以看到 ClickHouse 里的 JSON 对象如何支持嵌套对象和数组，以及查询语法有多清爽。

你的文件里可能已经有 JSON 数据了。要把它插进 ClickHouse 的 JSON 列，可以这样：

```
CREATE TABLE logs (message JSON) ENGINE = MergeTree ORDER BY tuple()
INSERT INTO logs SELECT json FROM file(log.json.gz', JSONAsString)
```

注意这里我们用了 `JSONAsString` 格式，避免 ClickHouse 把每个 JSON 字段都当成独立的列（而且即便有了新的 JSON 数据类型，如果你的数据是结构化的、字段已知，你仍然应该考虑那样做）。

还要注意的是，我们没法用数据里的任何东西给这张 MergeTree 表排序，因为用 JSON 时我们事先并不知道数据的结构。对大数据集来说，没有排序键是件糟糕的事！实践里我们常常会想至少把一些重要且常见的字段从 JSON 文档里抽出来，做成独立列。比如时间戳：

```
CREATE TABLE logs (
	timestamp DateTime,
	message JSON
) ENGINE = MergeTree ORDER BY timestamp


INSERT INTO logs
SELECT parseDateTimeBestEffort(JSONExtractString(json, 'timestamp')), json
FROM file('access.json.gz', JSONAsString)
```

最后，展示 JSON 列时 ClickHouse 默认只显示字段值（因为内部它被表示成 tuple）。你也可以把字段名一起显示出来：

```
SELECT message FROM logs FORMAT JSONEachRow
SETTINGS output_format_json_named_tuples_as_objects = 1
```

试试这个新数据类型，并告诉我们你的想法！

> 💡 **译注**：`JSON` 类型之所以能做到「查询语法像访问嵌套结构，速度仍像列存」，关键在 under the hood 的动态子列（dynamic subcolumns）。写入时 ClickHouse 会把文档里各个叶子路径物化成真实的、带类型的列（如 `o.b.c`），所以 `SELECT o.b.c` 读的是某一列的某个范围，而不是解析整份文本。这也解释了为什么它和「把 JSON 存成 String 再 `JSONExtractString`」是两回事：后者每次查询都要重新解析、无法利用列存的压缩与跳数索引。代价同样来自这个机制——子列集合要到写入时才确定，表就不能按数据里的字段排序，所以文中才建议把时间戳这类字段抽出来当物理列，用它做 `ORDER BY`。

## **阅读角**

我们最近在读的：

1. [用 ClickHouse 构建一个 Paste 服务](https://clickhouse.com/blog/building-a-paste-service-with-clickhouse/)：Alexey 探索了如何用一堆 ClickHouse 反模式来构建一个 Pastebin 式服务（这篇发布于 4 月 1 日，但只有一半是开玩笑，服务真的能跑！）。
2. [国际妇女节 @ ClickHouse](https://clickhouse.com/blog/stories-of-difference-inspiration-courage-and-empathy-international-womens-day-2022/)：读一读那些每月把 ClickHouse 带到你面前的女性们的故事，以及她们作为技术女性的部分经历。
3. [为数据流做快速索引](https://clickhouse.com/blog/indexing-for-data-streams-benocs-telco)：BENOCS 用 ClickHouse 为全球大型电信运营商采集并可视化网络流量。
4. [ClickHouse 22.3 发布博文](https://clickhouse.com/blog/clickhouse-22-3-lts-released/)——进一步了解 22.3 版本和它包含的内容。
5. [ClickHouse 新采纳者](https://clickhouse.com/docs/en/introduction/adopters/)：欢迎 [Swetrix Analytics](https://swetrix.com/)。也把你自己加进去吧！

感谢阅读。下个月见！

ClickHouse 团队

图片：由 [Matthew Waring](https://unsplash.com/@matthewwaring?utm_source=unsplash&utm_medium=referral&utm_content=creditCopyText) 拍摄，来自 [Unsplash](https://unsplash.com/?utm_source=unsplash&utm_medium=referral&utm_content=creditCopyText)

---

## 总结

- **22.3 的分水岭是 `JSON` 类型**：它把「半结构化数据要不要提前建 schema」这道题从设计阶段挪到了写入阶段，日志类场景可以直接先入库再考虑结构。
- **它不是免费的午餐**：动态子列要让结构在写入时才确定，表就没有排序键，大数据集上会明显吃亏；正确姿势是抽出高频字段（首要是时间戳）做物理列，让 `ORDER BY` 有东西可排。
- **结构已知时仍建议按字段建列**：文中明确说即使有了 JSON 类型，「字段已知就用结构化 schema」依然成立——JSON 的适用范围是不确定结构或字段频繁变化的数据。
- **展示 JSON 列要注意默认行为**：不加 `output_format_json_named_tuples_as_objects` 时只看得到值看不到字段名，导出给人看或给程序解析时容易踩坑。
- **22.3 值得选作 LTS 基线**：ARM 构建全绿、S3 磁盘完成测试、Hive 表函数打通外部数据湖，这三项加起来让它成为一年期部署更稳妥的选择。
- **要升级就别停在月度版本上**：官方的话说得很直白——不打算每月跟版，就该待在 LTS 上。

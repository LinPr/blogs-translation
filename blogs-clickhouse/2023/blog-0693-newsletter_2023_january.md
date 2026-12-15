# ClickHouse 2023 年 1 月简报：安全总比后悔好

> 原文标题：ClickHouse Newsletter January 2023: Better Safe Than Sorry
> 原文链接：https://clickhouse.com/blog/newsletter_2023_january
> 发布日期：2023-01-18

---

## 核心要点

- v22.12 带来 6 项值得关注的改动，其中 **Grace hash join** 通过把待 join 的两张表切桶、逐桶 join 来大幅降低内存占用，代价是速度变慢。
- **异步插入去重**：同样一份数据发两次，ClickHouse 只接受一份，异步写入路径不再需要应用侧自己做幂等。
- **`GROUP BY ALL`** 是个语法糖：按 SELECT 里所有非聚合列分组，不必手写列清单。
- **密码复杂度**策略可在服务端强制：长度要求、必须包含的字符类型，避免用户把密码设成 `asdf`。
- 本月查询演示内置的 **`encrypt` / `decrypt` / `tryDecrypt`**：列级 AES 加密，`tryDecrypt` 在解密失败时返回 `NULL` 而不是抛异常，让查询继续跑——它适合低成本起步，但不能替代密钥管理系统。
- v22.12 还支持 **MergeTree 异步读取**（对 S3 等远程存储尤其有用）与数字下划线写法 `1_000_000`。

## 导读

这份 1 月简报围绕 v22.12 展开，但真正的主题是「安全总比后悔好」：它用一个顾客表把 ClickHouse 内置的列级加密走了一遍——写入时 `encrypt`，读取时按密钥 `decrypt`，密钥不匹配时用 `tryDecrypt` 拿到 `NULL` 而非异常。这条路径不追求替代 KMS，而是在「某些用户该看到某些值、不该看到另一些值」这种按数据而非按列授权的场景里，提供一个数据库自带的最小成本方案。除此之外，文中还盘点了 22.12 的六项特性、当月的三场网络研讨会和一份新年阅读清单。读完你会知道加密在 ClickHouse 里到底能做什么、不能做什么。

---

![202301-newsletter.png](https://clickhouse.com/uploads/202301_newsletter_be26926eb6.png)

新年快乐！和你们中的很多人一样，ClickHouse 的同事们也放了个假，用 1 月来补进度、做规划。为了帮你思考 2023 年能用 ClickHouse 做些什么，看看我们本月与 dbt Labs、Grafana 联合举办的网络研讨会，看看我们赶在假期前发布的 22.12 版本的新特性，了解一下 ClickHouse 里怎么用加密，以及一份帮你开启新一年的阅读清单。

顺便说一句，如果你是在我们网站上读这篇文章的——你知道每月简报也可以直接投递到你的邮箱吗？在[这里](https://discover.clickhouse.com/newsletter.html?utm_source=clickhouse&utm_medium=email&utm_campaign=newsletter-202301)订阅。

## 即将举行的活动

把这些线上活动记进日历：

- **网络研讨会：用 dbt 在 ClickHouse 里转换数据**——1 月 24 日（周二）2 pm GMT / 3 pm CET，[在这里注册](https://clickhouse.com/company/events/2023-01-24-dbt-clickhouse-webinar?utm_source=clickhouse&utm_medium=email&utm_campaign=newsletter-202301)。讲者：dbt Labs、Datricks、ClickHouse。
- **ClickHouse v23.01 发布网络研讨会**——1 月 25 日（周三）9 am PST / 6 pm CET，[在这里注册](https://clickhouse.com/company/events/v23-01-release-webinar?utm_source=clickhouse&utm_medium=email&utm_campaign=newsletter-202301)。
- **网络研讨会：规模化实时 SQL 分析——用 ClickHouse 与 Grafana 讲一个开源项目 GitHub 活动的故事**——1 月 26 日（周四）6 pm CET / 9 am PST，[在这里注册](https://grafana.com/go/webinar/clickhouse-and-grafana/?src=partner-clickhouse-email)。讲者：Grafana、ClickHouse。
- **网络研讨会：ClickHouse Cloud 上手引导**——1 月 26 日（周四）1 pm PST，[在这里注册](https://clickhouse.com/company/events/2023-01-26-clickhouse-onboarding-workshop?utm_source=clickhouse&utm_medium=email&utm_campaign=newsletter-202301)。

## ClickHouse v22.12

我们 12 月的版本里有很多好东西。也看看[博客文章](https://clickhouse.com/blog/clickhouse-release-22-12)：

1. **[Grace hash join](https://github.com/ClickHouse/ClickHouse/pull/38191)** 一种新的 join 类型：把待 join 的两张表切分成桶，然后逐桶 join，大幅降低内存占用（代价是速度变慢）。试一试吧，也顺便看看 ClickHouse 支持的所有其他 join 算法（[这里](https://clickhouse.com/docs/en/operations/settings/settings#settings-join_algorithm)）。
2. **[异步插入去重](https://github.com/ClickHouse/ClickHouse/pull/43304)** 异步插入现在会去重，所以如果你把同一份数据发了两次，ClickHouse 只会接受一份。
3. **[密码复杂度](https://github.com/ClickHouse/ClickHouse/pull/43719)** ClickHouse 现在可以为用户密码强制密码复杂度规则——密码要多长、是否必须包含某些特定字符类型。如果你在 ClickHouse 里创建用户，大概应该配置这个，免得大家把密码设成「asdf」。
4. **[GROUP BY ALL](https://github.com/ClickHouse/ClickHouse/issues/37631)** 按 ALL 分组会按 SELECT 语句里所有不属于聚合的列分组。一个方便的简写，省得你手动把它们列出来。
5. **[带下划线的数字](https://github.com/ClickHouse/ClickHouse/pull/43925)** 有时候写 `1_000_000` 就是比 `1000000` 省事（如果你像我一样，敲完前三个零会停一下确认自己没敲错）。不过在这个特定例子里，你也可以用 `1e6`。
6. **[从 MergeTree 异步读取](https://github.com/ClickHouse/ClickHouse/pull/43260)** 在较慢的磁盘上，尤其是对象存储（S3 等）这类远程存储上，读取数据需要一些时间。因此，发很多并行读请求来缩短为一条查询收集全部数据的总耗时是合理的。新的设置项允许指定 ClickHouse 会发多少个并行请求，让某些查询显著加速，在较小的机器上尤其明显。这在基于对象存储的 ClickHouse Cloud 上格外有用。

看看[发布网络研讨会的幻灯片](https://presentations.clickhouse.com/release_22.12/)和[录像](https://youtu.be/sREupr6uc2k)，然后请升级——除非你想留在[长期支持（LTS）版本](https://clickhouse.com/docs/en/faq/operations/production/#how-to-choose-between-clickhouse-releases)上。如果你在用 [ClickHouse Cloud](https://clickhouse.com/cloud)，那你已经在用新版本了。

## 本月查询：安全总比后悔好

在这个栏目里，我们喜欢探索 ClickHouse 中不那么知名、但可能非常有用的特性。内置的加密与解密就是其中之一。

假设你有一张顾客表，里面包含可能敏感的信息，比如顾客地址：

```
CREATE TABLE customers
(
   id String,
   address String
)
ENGINE = MergeTree
ORDER BY id
```

与其用明文存储地址，你可以这样加密它们：

```
INSERT INTO customers
SELECT 1, encrypt('aes-128-cbc', '35 Highcombe, London,SE7 7HT', 'donotusethisword')
```

写入后的数据将是不可读的：

```
SELECT * FROM customers FORMAT Values


('1','��kg`�\0�\0"��́Xf����ĭ\n0�Ą.\f�')
```

除非你有正确的密钥：

```
SELECT id, decrypt('aes-128-cbc', address, 'donotusethisword')
FROM customers FORMAT Values


('1','35 Highcombe, London,SE7 7HT')
```

啊，不过我听到你说：如果某些用户本就不该看到某些列，那更好的做法是 `REVOKE` 掉他们访问这些列的权限。你说得当然对，但也许他们应该能访问某些值、而不能访问另外一些值——取决于他们是否持有密钥。

默认情况下，解密失败时 ClickHouse 会抛异常。如果这种失败是可预期的（用户对某些值有有效密钥、对另一些没有），你可以改用 `tryDecrypt`，它会对无法解密的值返回 `NULL`，并让查询继续执行。

```
INSERT INTO customers
SELECT 2, encrypt('aes-128-cbc', '31 Richmond Court, Ellesmere Port,CH65 9EA', 'usesomeotherword')


SELECT id, tryDecrypt('aes-128-cbc', address, 'usesomeotherword') address
FROM customers WHERE address IS NOT NULL


('2','31 Richmond Court, Ellesmere Port,CH65 9EA')
```

数据库原生加密是提升数据安全性的一种直接、低成本的方式。它不如使用外部密钥管理系统那么安全，但后者并不总是可用，也不总是容易搭起来。

> 💡 **译注**：内置的 `encrypt`/`decrypt` 之所以值得单独讲，是因为它把「授权」的粒度从「列」细到了「值」：`REVOKE` 是表/列级别的开关，一旦用户能查这一列就能看到所有行；而把密钥留在应用侧、库里只存密文，同一列里不同顾客的记录就可以只有持有对应密钥的调用方能解开。这也是为什么 `tryDecrypt` 比 `decrypt` 更重要——真实系统里「有一部分行我本来就无权看」是常态，如果每次遇到无权的行就抛异常，一条扫描全表的查询会直接失败；返回 `NULL` 才能让查询对「可见部分」正常出结果。要清楚的是边界：密钥如果同样写在 SQL 里（就像示例这样），那它就会进查询日志、进 `system.query_log`，密钥管理的意义随之归零，生产环境里密钥应当由应用侧持有、或接入外部 KMS。

## 新年阅读清单

一些陪你开启新一年的阅读材料。

1. [ClickHouse 22.12 发布](https://clickhouse.com/blog/clickhouse-release-22-12) 这是我们节前那份精彩圣诞版本的发布博客。如果你在用 join，应该看看新的 grace hash join！
2. [宣布新的官方 ClickHouse Kafka Connector](https://clickhouse.com/blog/kafka-connect-connector-clickhouse-with-exactly-once) 具备 exactly-once 投递语义的官方 ClickHouse Kafka Connect Sink 现在进入 beta。试一试吧！
3. [用 Schema 与 Codec 优化 ClickHouse](https://clickhouse.com/blog/optimize-clickhouse-codecs-compression-schema) 在表定义上稍微花点功夫，通常就能同时显著降低存储占用并加快查询。看看我们是怎么做的。
4. [给你的 ClickHouse 查询加满油](https://clickhouse.com/blog/clickhouse-faster-queries-with-projections-and-primary-indexes) 另一个提升查询速度的办法是使用 projection 并指定好的排序键（主索引）。跟我们一起走一遍示例。
5. [系统表：一扇窥视 ClickHouse 内部的窗](https://clickhouse.com/blog/clickhouse-debugging-issues-with-system-tables) 监控 ClickHouse 时你该第一个去看的就是系统表。它们数量很多，几乎能告诉你 ClickHouse 正在做的一切。读读我们的入门文章。
6. 必备监控查询：[第 1 部分（INSERT）](https://clickhouse.com/blog/monitoring-troubleshooting-insert-queries-clickhouse)和[第 2 部分（SELECT）](https://clickhouse.com/blog/monitoring-troubleshooting-select-queries-clickhouse)。这两篇文章会帮你上手监控最重要的两类查询：插入和查询。
7. [2023 年用 ClickHouse 构建可观测性方案——第 1 部分——日志](https://clickhouse.com/blog/storing-log-data-in-clickhouse-fluent-bit-vector-open-telemetry) 越来越多公司选择用 ClickHouse 存可观测性数据。在这个更长系列的第一部分里，我们演示如何用 ClickHouse 处理日志。
8. [用 clickhouse-local 抽取、转换和查询本地文件里的数据](https://clickhouse.com/blog/extracting-converting-querying-local-files-with-sql-clickhouse-local) 不想跑数据库，但还是想用 ClickHouse？用无头版 ClickHouse（clickhouse-local）！在任何地方查询数据（包括本地文件），它都是最好的工具之一。我们认为每个数据工程师都应该装上它。
9. [在 ClickHouse 里生成随机数据](https://clickhouse.com/blog/generating-random-test-distribution-data-for-clickhouse) 曾经需要生成一些随机数据吗？我们有过很多次，所以 ClickHouse 内置了大量相关功能来帮忙。读一读，把你的数据生成外包给 ClickHouse。
10. [HIFI 从 BigQuery 迁移到 ClickHouse](https://clickhouse.com/blog/hifis-migration-from-bigquery-to-clickhouse) HIFI 为全球音乐创作者提供财务分析。他们最初使用 BigQuery，但对按查询计费的模式不满意，于是转向了 ClickHouse。

感谢阅读，下个月见。

ClickHouse 团队

---

## 总结

- **v22.12 的重头戏是 Grace hash join**：切桶后逐桶 join，用「多跑几趟」换「内存峰值更低」，是内存不够时的兜底算法，而不是默认最优解。
- **异步插入去重解决了写路径的重复问题**：同一份数据重复发送只会落一份，前提是你依赖 ClickHouse 的去重机制而非应用侧幂等。
- **`GROUP BY ALL` 与 `1_000_000` 都是可读性改进**：它们不改变语义，但能显著减少手写列清单和数零的错误。
- **列级加密把授权粒度从「列」细化到「值」**：密钥决定能看到哪些行，`tryDecrypt` 让无权行以 `NULL` 出现而不是让整条查询失败。
- **但密钥别写进 SQL**：密钥一旦出现在语句里就会进入查询日志，示例中的写法只适合演示，生产环境应由应用侧或外部 KMS 持有密钥。
- **内置加密是起点不是终点**：它比外部密钥管理系统简单得多，适合作为低成本的安全基线，不能当作完整合规方案。

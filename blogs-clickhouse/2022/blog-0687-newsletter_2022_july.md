# ClickHouse 2022 年 7 月简报：给铁路爱好者的地理查询

> 原文标题：ClickHouse Newsletter July 2022: Geo queries for railway enthusiasts
> 原文链接：https://clickhouse.com/blog/newsletter_2022_july
> 发布日期：2022-07-13

---

## 核心要点

- ClickHouse v22.6 把 ARM 提升为一等公民：官方 Docker 镜像之外又补了大量性能优化，并且在 ARM 上也能打印堆栈信息用于排查。
- `LIKE` / `MATCH` 开始支持非常量参数，例如 `WHERE match(email, firstName)` 可以用同一行的列作为匹配模式。
- 外部用户自定义函数可以接收参数；`SELECT showCertificate()` 可以直接查看服务端证书；`system.zookeeper` 表支持写入。
- 本月查询用 NaPTAN 的英国公共交通站点数据集（`Stops.csv`）做地理查询：先按 `StopType = 'PLT'` 过滤，再用 `Lat * Lon` 排序让相邻站点挨在一起，最后靠 `lagInFrame` 窗口函数算出最近邻。
- 距离 4 米的冠军「两站」其实是同一个站的两个名字；真正的最近邻对是 Queensway 与 Bayswater，仅隔一个街区却分属 Central 线与 Circle/District 线。
- 查最近邻不必上地理索引：对「几乎同纬度同经度就几乎同乘积」的单调性做一次排序，就把最近邻问题降成了相邻行问题。

## 导读

这是一份把「地理查询怎么写」讲得很轻巧的月报。问题听起来很重——几万个公交站点里找彼此最接近的一对——但在 ClickHouse 里只需要三步：过滤出地铁站台、按 `Lat * Lon` 排序、用窗口函数取上一行算距离。真正有意思的是那个排序技巧：两个站点越靠近，纬度与经度的乘积就越接近，于是最近邻在排序后就变成了相邻行，一次窗口计算即可。读完之后，你会知道 `lagInFrame` 的 `ROWS BETWEEN 1 PRECEDING` 这种写法该怎么用，以及为什么这种近似手段在这种数据上足够可靠。

---

热烈欢迎大家。又到了这个季节：我们希望阿姆斯特丹的办公室能装上空调。不过话说回来，那样它就会变成一栋位于市郊的超现代建筑，而不再是那栋俯瞰着市中心运河、老旧却迷人的房子了。算了，人生本就不能什么都要——就像你不可能有一个同时满足 CAP 定理三条保证的分布式数据库。

继续往下读，你会看到即将举行的活动（希望能在伦敦或慕尼黑线下见到你）、ClickHouse 22.6 的新东西，以及一点地理查询的乐趣。

顺便说一句，如果你是在我们网站上读这篇文章的——你知道每月简报也可以直接投递到你的邮箱吗？在[这里](https://discover.clickhouse.com/newsletter.html)订阅。

**即将举行的活动**

把这些记进日历：

* **ClickHouse v22.7 发布网络研讨会**
**_什么时候？_** 7 月 21 日（周四）9 am PDT / 5 pm GMT
**_怎么参加？_** 在[这里](https://clickhouse.com/company/events/v22-7-release-webinar/)注册。

* **[线下] ClickHouse 伦敦 Meetup**
来 Cloudflare 伦敦办公室和我们一起度过一个满是演讲的夜晚。Cloudflare 会分享大规模 schema 管理的经验，以及他们如何让数百名工程师都能修改 ClickHouse schema。你还会听到分析初创公司 Clippd 讲他们怎么用 ClickHouse，另外还有关于用 ClickHouse 处理金融数据、为 ARM 优化 ClickHouse、以及用 ClickHouse 做数据可视化的分享。
**_什么时候？_** 7 月 20 日（周三）6 pm BST
**_怎么参加？_** 在[这里](https://www.meetup.com/clickhouse-london-user-group/events/286891586/)注册。

* **[线下] ClickHouse 硅谷 Meetup**
非常兴奋地宣布，我们下一场线下 ClickHouse Meetup 将在 Barracuda 的办公室举行！请来和我们共度一个晚上，有演讲、有食物、也有讨论。会有 ClickHouse 用户带来的分享，ClickHouse 团队也会讲讲最新进展并留出充足的提问时间！
**_什么时候？_** 7 月 20 日（周三）6 pm PDT
**_怎么参加？_** 在[这里](https://www.meetup.com/clickhouse-silicon-valley-meetup-group/events/287044471/)注册。

* **[线下] ClickHouse 慕尼黑 Meetup**
我们会在慕尼黑的 Metoda 办公室聚起来，听 Metoda、Akamai 和 ClickHouse 的分享。有不少 ClickHouse 工程师就住在慕尼黑周边，所以现场会有很多专家，带着问题来！
**_什么时候？_** 7 月 27 日（周三）6 pm CEST
**_怎么参加？_** 在[这里](https://www.meetup.com/clickhouse-meetup-munich/events/286891667/)注册。

**ClickHouse v22.6**

我们常规的 6 月版本里有什么：

1. **ARM 成为一等公民** 我们持续改进在 ARM 上运行 ClickHouse 的体验。今年我们推出了官方 Docker 镜像，现在又[做了](https://github.com/ClickHouse/ClickHouse/pull/38093)大量性能优化。另外，ClickHouse 现在在 ARM 上也会[打印](https://github.com/ClickHouse/ClickHouse/pull/37797)堆栈信息，方便排查问题。
2. **[用动态值做搜索](https://github.com/ClickHouse/ClickHouse/pull/37251)** `LIKE` 和 `MATCH` 现在可以使用非常量参数了。例如要找出「邮箱里包含自己名字」的客户，可以写 `SELECT * FROM customers WHERE match(email, firstName)`。
3. **[外部函数的参数](https://github.com/ClickHouse/ClickHouse/pull/37720)** 现在可以给外部用户自定义函数传参数了。
4. **[显示服务端证书](https://github.com/ClickHouse/ClickHouse/pull/37540)** 用 `SELECT showCertificate()` 查看服务端证书。它最好和你从客户端/浏览器里看到的一致！
5. **[写 ZooKeeper](https://github.com/ClickHouse/ClickHouse/pull/37596)** 现在可以向 `system.zookeeper` 表插入数据，直接操作 ZooKeeper 或 ClickHouse Keeper 里的数据。该不该这么做？我们只能说「视情况而定」，以及「除非你完全确定自己在做什么」。

看看[发布网络研讨会的幻灯片](https://presentations.clickhouse.com/release_22.6/)、[录像](https://youtu.be/0fSp9SF8N8A)，然后请升级（除非你想留在 LTS 版本上）。

**本月查询：给铁路爱好者的地理查询**

假设你为一家跨国咖啡连锁工作，门店已经开到了世界每个角落，你想找出哪些地方的门店可能稍微多了点。再假设你手上所有门店的数据——包括地理坐标——都在 ClickHouse 里。你有一张表，每行是一个门店和它的经纬度。要找出彼此最接近的门店，查询该怎么写？

我们并不知道有什么公开的咖啡门店数据集，但[这个数据集](https://beta-naptan.dft.gov.uk/)收录了英格兰和威尔士所有公共交通站点。它的正式名称是「National Public Transport Access Nodes」（你有没有向热心的路人打听过最近的 access node 在哪？），而下载下来的 CSV 文件名要合理得多，叫 `Stops.csv`。

要把它导入 ClickHouse，执行：

```
CREATE TABLE stops ENGINE = Memory AS
SELECT * FROM file('Stops.csv', 'CSVWithNames')
SETTINGS format_csv_allow_single_quotes = 0
```

首先，我们得把数据整理成需要的样子。许多车站有多行记录，每个入口、公交站、出租车上客点、站台各占一行。要把它压成每站一行，我们只保留伦敦地铁的站台记录（如果你好奇我们怎么知道该按什么过滤，这里有一份 211 页的 [schema 说明](http://naptan.dft.gov.uk/naptan/schema/2.4/doc/NaPTANSchemaGuide-2.4-v0.57.pdf)）：

```
SELECT * FROM stops
WHERE (StopType = 'PLT') AND (CommonName LIKE '%Underground%')
```

每个车站仍然会有多行，但它们看起来完全一样，那就直接把它们合并成一行：

```
SELECT
       CommonName AS Name,
       any(Longitude) AS Lon,
       any(Latitude) AS Lat
FROM stops
WHERE (StopType = 'PLT') AND (CommonName LIKE '%Underground%')
GROUP BY CommonName
```

那怎么找出彼此最接近的车站呢？像这样：

```
SELECT Name,Lat, Lon,
    lagInFrame(Name) OVER (Rows BETWEEN 1 PRECEDING AND 1 PRECEDING) AS PrevName,
    lagInFrame(Lat) OVER (Rows BETWEEN 1 PRECEDING AND 1 PRECEDING) AS PrevLat,
    lagInFrame(Lon) OVER (Rows BETWEEN 1 PRECEDING AND 1 PRECEDING) AS PrevLon,
    geoDistance(Lon, Lat, PrevLon, PrevLat) AS Distance
FROM (
    SELECT CommonName AS Name, any(Longitude) AS Lon, any(Latitude) AS Lat
    FROM stops
    WHERE (StopType = 'PLT') AND (Name LIKE '%Underground%')
    GROUP BY CommonName
    ORDER BY Lat * Lon ASC
)
ORDER BY Distance ASC
```

彼此靠近的车站，经纬度几乎完全一样，那么两者的乘积也几乎完全一样。按 `Lat * Lon` 排序结果集，会让每个车站排到离它最近的那个车站旁边。然后用窗口函数取出上一行（也就是离它最近的车站），算出两者距离，再按距离排序。

结果发现，最近的两「站」根本就是同一个站！距离只有 4 米的「Heathrow Terminals 1-2-3 Underground Station」和「Heathrow Terminals 2 & 3 Underground Station」，其实大体上就是同一个站。不过紧接着的下一条结果才是我们要找的：Queensway 和 Bayswater 是两个独立车站，分别位于同一街区的两端。Google Maps 说从一个走到另一个要 2 分钟。为什么会有两个站离得这么近？因为它们服务不同的地铁线：Queensway 是 Central 线上的站，Bayswater 由 Circle 线和 District 线服务。如果你有机会去伦敦、又要在两者之间选一个，避开前者、选后者。你会感谢我的，尤其是在夏天。

> 💡 **译注**：这里之所以敢用 `ORDER BY Lat * Lon` 来近似「空间相邻」，靠的是伦敦这个局部区域内的单调性——站点都挤在很小的经纬度范围内，两个点的坐标越接近，乘积就越接近，于是「最近邻」被降级成了「排序后的相邻行」，一次窗口计算就够，不需要 R 树或地理索引。代价是这个技巧不通用：乘积相等并不等价于距离小（关于原点对称的点会有相同乘积），在跨半球、跨日期变更线的数据上会排错。若要通用做法，应当直接算 `geoDistance` 全对距离再取最小，或者按地理网格（geohash）分桶后只在桶内比较。另外注意内层 `WHERE` 里写的是 `Name`，而 `Name` 是同一层 `SELECT` 里定义的别名——ClickHouse 允许在 `WHERE` 中引用 `SELECT` 别名，这是它能写成嵌套短句的前提。

**阅读角**

我们最近在读：

1. [如何在处理阶段优化复杂查询](https://www.instana.com/blog/optimize-complex-columnar-queries/) Instana 写了他们如何用物化视图和给流入数据打标签，来加速 ClickHouse 里反复出现的复杂查询。

2. [集群到集群场景下用 Quickwit 和 ClickHouse 做全文搜索](https://engineering.contentsquare.com/2022/quickwit-and-ch-in-cluster-context/) Contentsquare 用开源搜索引擎 Quickwit（Rust 写的）把 ClickHouse 里的分析查询和全文检索能力结合起来。
3. [用 ClickHouse 的可扩展性与算力构建数据密集型应用](https://cube.dev/blog/clickhouse-scalability-for-data-intensive-apps) Cube 详细解释了 ClickHouse 如何支撑分析看板，以及 Cube 在他们的 headless BI 平台里如何与它交互。

4. [DENIC 用 ClickHouse 把查询时间提升了 10 倍](https://clickhouse.com/blog/denic-improves-query-times-by-10x-with-clickhouse/)：DENIC 管理着 .de 域名的全部注册。这篇讲他们为什么为内部的分析平台选择了 ClickHouse。

5. [QuickCheck 如何用 ClickHouse 为无银行账户人群提供金融服务](https://clickhouse.com/blog/how-quickcheck-uses-clickhouse-to-bring-banking-to-the-unbanked/)：QuickCheck 把分析查询从 PostgreSQL 迁到了 ClickHouse，查询时间从「永远」变成了「瞬时」！

6. [和阿姆斯特丹的 ClickHouse 团队见面——2022 年 6 月 8 日](https://clickhouse.com/blog/amsterdam-meetup-with-the-clickhouse-team/)：感谢所有在阿姆斯特丹线下参加的朋友。录像在这里。

7. [ClickHouse 这些年的基准测试](https://clickhouse.com/blog/clickhouse-over-the-years-with-benchmarks/)：在 ClickHouse，我们对基准测试极其着迷！这篇讲我们怎么测的每一个 ClickHouse 版本。

8. [用 ClickHouse Kafka 引擎从 Kafka topic 收集半结构化数据](https://clickhouse.com/blog/collecting-semi-structured-data-from-kafka-topics-using-clickhouse-kafka-engine/)：一篇客座文章，Superology 讲如何把 Kafka 里的 protocol buffers 摄取进 ClickHouse。

9. [ClickHouse + Cumul.io](https://clickhouse.com/blog/optimizing-your-customer-facing-analytics-experience-with-cumul-io-and-clickhouse/)：Cumul.io 讲如何把他们面向客户的分析看板技术用到 ClickHouse 上。
10. [ClickHouse + Deepnote](https://clickhouse.com/blog/clickhouse-deepnote-data-notebooks-collaborative-analytics/)：宣布协作式数据笔记本 Deepnote 与 ClickHouse 的新集成！

11. [ClickHouse 新采纳者](https://clickhouse.com/docs/en/introduction/adopters/)：欢迎加密与 NFT 可视化浏览器 [Santiment](https://www.santiment.net/)、安全数据湖 [Dassana](https://lake.dassana.io/)、JSON 数据可视化平台 [GraphJSON](https://www.graphjson.com/guides/about)，以及注重隐私的标签管理器 [Scale8](https://scale8.com)。也把你自己加进去吧！

感谢阅读。下个月见！

ClickHouse 团队

图片：由 [delfi de la Rua](https://unsplash.com/@delfidelarua7?utm_source=unsplash&utm_medium=referral&utm_content=creditCopyText) 拍摄，来自 [Unsplash](https://unsplash.com/s/photos/map?utm_source=unsplash&utm_medium=referral&utm_content=creditCopyText)

---

## 总结

- **最近邻问题可以被「排序」降维**：在局部区域内按坐标乘积排序，最接近的点就落到相邻行，再用 `lagInFrame` 取上一行即可，无需空间索引。
- **这个技巧不普适**：乘积相等 ≠ 距离小，跨半球或跨越原点对称的数据会排错；要求精确时请直接算 `geoDistance` 或按 geohash 分桶。
- **`lagInFrame` 的表达力在于 `ROWS BETWEEN 1 PRECEDING AND 1 PRECEDING`**：它明确指定「只取前一行」这一个窗口，比 `lag()` 更贴合窗口函数语义，也便于和其它 frame 组合。
- **数据清洗常常比查询本身更重要**：NaPTAN 数据里一个车站对应多行（入口、站台、公交站），不先按 `StopType = 'PLT'` 过滤并用 `any()` 聚合，最近邻会全是同站的重复记录。
- **v22.6 的两个改动最实用**：`LIKE` / `MATCH` 支持列作为模式，让「邮箱包含名字」这类逐行匹配不再需要拼字符串；ARM 上的堆栈打印则解决了跨架构排查的老问题。
- **写 `system.zookeeper` 这类能力属于「能开但别乱开」**：官方特意加了「除非你完全确定自己在做什么」的提醒，运维脚本里应当避免依赖它。


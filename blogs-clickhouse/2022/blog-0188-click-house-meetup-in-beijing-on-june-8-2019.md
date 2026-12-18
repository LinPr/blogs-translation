# ClickHouse 北京 meetup：2019 年 6 月 8 日

> 原文标题：ClickHouse Meetup in Beijing on June 8, 2019
> 原文链接：https://clickhouse.com/blog/click-house-meetup-in-beijing-on-june-8-2019
> 发布日期：2022-07-12
> 原文作者：ClickHouse Editor

---

## 核心要点

- 2019 年 6 月 8 日（端午假期周末），第 24 场全球 ClickHouse meetup、也是中国第 3 场，在北京举办；场地由 Gaea Mobile 提供，现场坐满，线上还有数百人看直播。
- 这场活动与两天后（6 月 11 日）在中科院计算所的公开讲座是同一次中国行，此外团队还与字节跳动、京东等最活跃的本地企业用户做了闭门交流。
- Analysys（易观）CTO William Kwok 致欢迎辞，他在促成这次活动、以及建立 ClickHouse 中国社区上都起了关键作用，并管理着 ClickHouse 的微信群。
- 内容侧由 Yandex ClickHouse 核心团队的 Alexey Milovidov 开场，讲新特性总览与路线图；随后 Amos Bird 讲用 ClickHouse 做图处理，金数据的 Yan Gangqiang 讲基于 ClickHouse 的问卷系统存储方案。
- 另有「ClickHouse for beginners」与查询执行管线改造两场：后者由核心开发者 Nikolay Kochetov 演示当时尚未发布的 query execution pipeline 变更。

## 导读

这是 ClickHouse 中国社区成型阶段的一份现场记录：一场满员的北京 meetup、一次与两家大厂的闭门沟通、外加一场高校讲座，构成了 2019 年 6 月那趟中国行的全部内容。文章逐场列出了讲者与议题，并附上了大部分幻灯片的链接。读完你能看到当时中国用户最关心的四件事——新版本与路线图、把 ClickHouse 用到非典型场景（图处理）、真实业务的存储架构改造、以及查询执行引擎的演进方向。

---

第 24 场全球 ClickHouse meetup、也是中国的第 3 场，在端午假期周末于北京举办。端午这个节日历史底蕴深厚，也是中国人出游的热门时机。尽管如此，ClickHouse meetup 的场地还是照例爆满——这次由 Gaea Mobile 慷慨提供，线上还有数百人观看直播。ClickHouse 团队充分利用了这次行程来加强与 ClickHouse 中国社区的联系：他们还在[中国科学院计算技术研究所做了一场公开讲座](https://clickhouse.com/blog/click-house-lecture-at-institute-of-computing-technology-chinese-academy-of-science-on-june-11-2019)，并与字节跳动、京东等最活跃的本地企业用户进行了私下交流。

Analysys（易观）CTO William Kwok 致欢迎辞。他在促成这次活动、以及建立 ClickHouse 中国社区方面都起到了关键作用：

![june-8-2019-meetup.jpeg](https://clickhouse.com/uploads/june_8_2019_meetup_58e730da38.jpeg)

他还管理着 ClickHouse 的微信群，想进群可以直接找他：

![june-8-2019-wechat.jpeg](https://clickhouse.com/uploads/june_8_2019_wechat_777dbc9b22.jpeg)

来自 Yandex ClickHouse 核心开发者团队的 Alexey Milovidov 以新特性总览和路线图综述，开启了主活动的技术内容部分：

![june-8-2019-meetup-2.jpeg](https://clickhouse.com/uploads/june_8_2019_meetup_2_021b0b78be.jpeg)

Amos Bird 是 ClickHouse 在中国乃至全球最活跃的贡献者之一，他分享了自己用 ClickHouse 做图处理的实践经验（[幻灯片](https://github.com/ClickHouse/clickhouse-presentations/raw/master/meetup24/2.%20SQLGraph%20--%20When%20ClickHouse%20marries%20graph%20processing%20Amoisbird.pdf)）：

![june-8-2019-meetup-3.jpeg](https://clickhouse.com/uploads/june_8_2019_meetup_3_a8e6995060.jpeg)

来自金数据的 Yan Gangqiang 详细介绍了他们基于 ClickHouse 的问卷系统数据存储方案（[幻灯片](https://presentations.clickhouse.com/meetup24/3.%20金数据数据架构调整方案Public.pdf)）：

![june-8-2019-meetup-4.jpeg](https://clickhouse.com/uploads/june_8_2019_meetup_4_9e474e58ae.jpeg)

Percent 带来的 ClickHouse for beginners 入门演讲（[幻灯片](https://presentations.clickhouse.com/meetup24/4.%20ClickHouse万亿数据双中心的设计与实践%20.pdf)）：

![june-8-2019-meetup-5.jpeg](https://clickhouse.com/uploads/june_8_2019_meetup_5_afb8dd30e4.jpeg)

ClickHouse 核心开发者 Nikolay Kochetov 演示了即将到来的查询执行管线变更（[幻灯片](https://presentations.clickhouse.com/meetup24/5.%20Clickhouse%20query%20execution%20pipeline%20changes/)）：

![june-8-2019-meetup-6.jpeg](https://clickhouse.com/uploads/june_8_2019_meetup_6_95b86f6981.jpeg)

与 ClickHouse 中国活跃社区成员的会前小聚：

![june-8-2019-meetup-7.jpeg](https://clickhouse.com/uploads/june_8_2019_meetup_7_097ca379b6.jpeg)

ClickHouse 定制版北京烤鸭 :)

![june-8-2019-meetup-8-scaled.jpeg](https://clickhouse.com/uploads/june_8_2019_meetup_8_scaled_b9d6ab91a6.jpeg)

> 💡 **译注**：为什么「查询执行管线变更」（query execution pipeline）这件事会值得在 meetup 上专门讲一场？因为 2019 年前后 ClickHouse 的执行引擎正在从「每个查询按算子递归拉取 Block」的简单模型，转向按流水线（Pipeline）组织的调度模型。旧模型的问题在于：算子之间靠函数调用拉数据，一旦遇到多路输入（比如 JOIN 的两侧、UNION、以及有多个下游的聚合）就难以表达并行，也难在「边算边推」时控制内存与线程数；而 Pipeline 把执行拆成「源 → 变换 → 汇聚」的图，由调度器按线程并行度切分并驱动，才让后续的多线程 JOIN、更细粒度的并行聚合、以及基于资源的限流成为可能。所以这类改动看着是内部重构，实际决定了之后几年 ClickHouse 在多核机器上的伸缩上限——也是为什么它需要提前半年在社区里讲，让重度用户对行为变化有预期。

---

## 总结

- 活动规模：2019 年 6 月 8 日北京，第 24 场全球 meetup、中国第 3 场，场地由 Gaea Mobile 提供，现场满员、线上数百人。
- 中国行的三件事：北京 meetup、6 月 11 日中科院计算所公开讲座、以及与字节跳动、京东等头部用户的闭门交流——官方把「加强与中国社区的联系」写成了这趟行程的目的。
- 内容覆盖四条线：Alexey Milovidov 的新特性与路线图、Amos Bird 的图处理（SQLGraph）、金数据的问卷系统存储改造、Percent 的入门与 Nikolay Kochetov 的查询执行管线变更。
- 社区组织层面，William Kwok（Analysys CTO）是这次活动与 ClickHouse 中国社区的关键推动者，微信群也是他管理的入口。
- 原文附了四场演讲的幻灯片链接，图处理与查询管线两场技术密度最高；入门场虽题为 beginner，实际讲的是万亿数据双中心的设计与实践。
- 页头发布日期 2022-07-12 是博客归档时间戳，真实活动时间是 2019 年 6 月 8 日。

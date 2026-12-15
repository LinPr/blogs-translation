# 中国科学院计算技术研究所的 ClickHouse 讲座（2019 年 6 月 11 日）

> 原文标题：ClickHouse Lecture at Institute of Computing Technology, Chinese Academy of Science on June 11, 2019
> 原文链接：https://clickhouse.com/blog/click-house-lecture-at-institute-of-computing-technology-chinese-academy-of-science-on-june-11-2019
> 发布日期：2022-07-12
> 原文作者：ClickHouse Editor

---

## 核心要点

- 2019 年 6 月 11 日，Yandex ClickHouse 开发组负责人 Alexey Milovidov 在中国科学院计算技术研究所（ICT CAS）做了一场公开讲座，分上下两部分。
- 上半场讲 ClickHouse 的历史，以及 Yandex.Metrica 存储系统一路演进的过程；下半场讲 ClickHouse 的内部实现，以及各项设计决策背后的理由。
- 这场活动由 [Amos Bird](https://github.com/amosbird) 组织——他是 ClickHouse 社区最活跃的成员与贡献者之一，同时也是该机构最后一年的博士生。
- 这是 ClickHouse 团队 2019 年 6 月中国之行的一站：两天前（6 月 8 日）他们在北京办了第 24 场全球 meetup，期间还与字节跳动、京东等本地重度用户做了闭门交流。
- 讲座的结构本身就是一次取舍声明：先讲「为什么长成这样」，再讲「怎么实现的」——把设计动机放在实现细节之前。

## 导读

这是一条很短的活动通告，价值不在篇幅而在规格：一位数据库内核的作者，跑到一所计算技术研究所，用两段时间分讲「演化史」和「内部实现」。前者回答「为什么会有这些组件」，后者回答「这些组件怎么跑起来」。读完你能确认这场讲座的主题边界——它既不是入门课，也不是版本发布会，而是一次面向研究者的设计复盘。

---

Yandex ClickHouse 开发组负责人 Alexey Milovidov 在[中国科学院计算技术研究所](http://english.ict.cas.cn/)做了一场公开的两部分讲座：

- ClickHouse 的历史，以及 Yandex.Metrica 存储系统的演进过程
- ClickHouse 的内部实现，以及各项设计决策背后的理由

本次活动由 [Amos Bird](https://github.com/amosbird) 组织，他是 ClickHouse 社区最活跃的成员与贡献者之一，同时也是该机构最后一年的博士生。

Alexey 与活动公告：

![alexey-june-11-2019.jpeg](https://clickhouse.com/uploads/alexey_june_11_2019_dbf5949951.jpeg)

> 💡 **译注**：为什么要把「Metrica 存储系统的演进史」单独拿出来讲一整场？因为 ClickHouse 里那些看着奇怪的默认行为，几乎每一条都是 Metrica 这个具体负载逼出来的。Metrica 要存的是全站访问的原始事件，量级在万亿行、写入持续不断，而查询是典型的「按维度切片做聚合」；于是有了按分区裁剪、按排序键做稀疏主键索引、靠后台 merge 把碎块合成大块的 MergeTree，有了把聚合结果提前物化的物化视图，也有了 uniq()、quantile() 这类用近似换速度的聚合函数。脱离了这段历史去读文档，你会觉得这些默认值是「约定」；知道它来自一个真实系统的约束，才知道哪些能改、哪些一改就崩。

---

## 总结

- 时间地点：2019 年 6 月 11 日，中国科学院计算技术研究所；讲者是 Yandex ClickHouse 开发组负责人 Alexey Milovidov。
- 内容分两部分：ClickHouse 与 Yandex.Metrica 存储系统的演进史，以及 ClickHouse 的内部实现与设计决策理由。
- 组织者是 Amos Bird——ClickHouse 社区核心贡献者之一，当时在该机构攻读博士最后一年，这也是社区与学术机构之间少见的直接连接点。
- 这是 2019 年 6 月中国之行的组成部分：6 月 8 日北京 meetup 之后紧接这场讲座，同期还与字节跳动、京东等本地用户闭门交流。
- 文中只给出了活动信息与一张现场照片，没有讲义或录像链接；想看技术细节需转去看同期 meetup 的分享材料。
- 页头发布日期 2022-07-12 是博客归档时间戳，真实活动时间是 2019 年 6 月 11 日。

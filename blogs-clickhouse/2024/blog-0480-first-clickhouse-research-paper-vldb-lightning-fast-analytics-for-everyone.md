# 第一篇 ClickHouse 研究论文：如何把现代数据分析数据库做到极快？

> 原文标题：First ClickHouse research paper: How do you make a modern data analytics database lightning-fast?
> 原文链接：https://clickhouse.com/blog/first-clickhouse-research-paper-vldb-lightning-fast-analytics-for-everyone
> 发布日期：2024-09-03

---

## 核心要点

- [第一篇 ClickHouse 研究论文](https://www.vldb.org/pvldb/vol17/p3731-schulze.pdf)被 VLDB 接收并[正式发表](https://www.vldb.org/pvldb/volumes/17/#issue-12)在 VLDB 2024 论文集第 17 卷，标题为《ClickHouse - Lightning Fast Analytics for Everyone》。
- VLDB 是数据管理领域的顶级会议之一，投稿数以百计、整体录取率约 **20%**；2024 年在广州举办的那一届正好是它的 **50 周年**。
- 论文系统描述了 ClickHouse 的历史与功能时间线、架构分层与执行模式、存储层、查询处理层、集成层，以及与其他分析数据库的基准对比。
- 存储层覆盖磁盘格式、数据裁剪、合并期数据变换、更新与删除、幂等插入、数据复制与 ACID；查询处理层覆盖 SIMD 并行、多核并行、多节点并行与性能优化技术。
- 集成层给出 **90+ 种文件格式**与 **50+ 个外部系统集成**的支持情况；论文从 2023 年 11 月动笔，2024 年 4 月定稿提交。
- 配套材料齐全：会议演讲与海报、Alexey Milovidov 的现场录像，以及论文发表前几天在广州用户组 Meetup 上的加长版演讲。

## 导读

这篇公告回答的问题是「ClickHouse 为什么快，有没有一份系统性的书面说明」。开源八年之后，团队第一次把散落在代码、文档和口头传播里的架构决策整理成一篇经过同行评审的论文，投给了 50 周年的 VLDB。文章本身很短，价值在于它把论文的组织结构摊开给你看：历史时间线、架构、存储层、查询处理层、集成层、基准，这六块正好是理解一个分析数据库的完整骨架。读完你能判断这篇论文值不值得精读，以及在哪些章节能直接找到自己关心的机制（比如合并期的数据变换、幂等插入如何实现）。

---

我们非常高兴地宣布，[第一篇 ClickHouse 研究论文](https://www.vldb.org/pvldb/vol17/p3731-schulze.pdf)已被接收，并已在 VLDB [发表](https://www.vldb.org/pvldb/volumes/17/#issue-12)。

[VLDB](https://en.wikipedia.org/wiki/International_Conference_on_Very_Large_Data_Bases)——国际超大规模数据库会议——被普遍认为是数据管理领域的领先会议之一。在数以百计的投稿中，VLDB 的整体录取率通常在 [~20%](https://www.openresearch.org/wiki/VLDB) 左右。

今年是 [VLDB 2024](https://vldb.org/2024/)，在中国广州举办，也恰逢该会议的[第 50 周年](https://vldb.org/2024/?program-schedule-panel#:~:text=This%20year's%20conference%20in%20Guangzhou,main%20speaker%20of%20this%20session.)，使它成为历史最悠久的数据管理会议之一。

![VLDB 2024 研究论文](https://clickhouse.com/uploads/VLDB_2024_Research_paper_002_f28b58cc9b.png)

本次会议[包含](https://vldb.org/2024/?program-schedule#A1) 250 场论文报告和 10 个随会工作坊，内容涵盖最新研究与行业趋势。

今年最主导的话题是各种形态的机器学习，但核心数据库领域（如查询引擎、存储、数据库理论）也有大量论文出现。

![VLDB 2024 研究论文](https://clickhouse.com/uploads/VLDB_2024_Research_paper_003_a4e9becc47.png)

## 先窥一眼 ClickHouse 论文

我们的这篇论文是历时数月、跨团队协作的成果，目标是给读者一份简明描述，说明 ClickHouse 中最有意思的架构与系统设计组件，以及它们为什么让它这么快。现在，它第一次[对外开放](https://www.vldb.org/pvldb/vol17/p3731-schulze.pdf)。

在论文里，你会了解到：

> 💡 **译注**：为什么学术会议上的「系统论文」对使用者也有价值？ClickHouse 的很多行为——合并期会重写数据、更新和删除最终表现为「标记 + 后台重写」、插入的幂等性靠块校验而不是事务——在文档里是分散的一条条说明，只有放到一篇论文里才会被解释成一套统一的设计取舍。下面的六节就是论文的骨架，你可以按自己关心的机制直接跳读对应章节；PDF 是自由分发的，不需要注册。

### ClickHouse 的历史

论文中描述的主要功能分别是什么时候引入 ClickHouse 的，以及未来还规划了哪些功能和增强？

![VLDB 2024 研究论文](https://clickhouse.com/uploads/VLDB_2024_Research_paper_004_77999892f5.png)

### ClickHouse 的架构

分层、组件与执行模式。

![VLDB 2024 研究论文](https://clickhouse.com/uploads/VLDB_2024_Research_paper_005_08d9ef44fd.png)

### ClickHouse 的存储层

磁盘格式、数据裁剪技术、合并期的数据变换、更新与删除、幂等插入、数据复制，以及 ACID 合规性。

![VLDB 2024 研究论文](https://clickhouse.com/uploads/VLDB_2024_Research_paper_006_5b76bb212d.png)

### ClickHouse 的查询处理层

SIMD 并行、多核并行、多节点并行，以及性能优化技术。

![VLDB 2024 研究论文](https://clickhouse.com/uploads/VLDB_2024_Research_paper_007_eb23af8ea6.png)

### ClickHouse 的集成层

原生支持 90 多种文件格式，以及与 50 多个外部系统的集成。

![VLDB 2024 研究论文](https://clickhouse.com/uploads/VLDB_2024_Research_paper_008_0fce478e7d.png)

### 基准测试

ClickHouse 与其他常用于分析的数据库之间的性能比较。注意：数值越低越好。

![VLDB 2024 研究论文](https://clickhouse.com/uploads/VLDB_2024_Research_paper_009_513bd42024.png)

希望这已经勾起了你的胃口。如果你感兴趣，可以立刻在这里阅读整篇论文（可以逐页滚动浏览）：[论文全文（PDF）](https://www.vldb.org/pvldb/vol17/p3731-schulze.pdf)。

## ClickHouse 在 VLDB 2024

### 论文报告

![VLDB 2024 研究论文](https://clickhouse.com/uploads/VLDB_2024_Research_paper_010_7548beb974.png)

我们的 CTO、ClickHouse 的创造者 Alexey Milovidov 上周在广州做了论文报告（讲稿在[这里](https://github.com/ClickHouse/clickhouse-presentations/blob/325fef8adb9db1c19a29af89436e2cb1fa2913db/2024-vldb/VLDB_2024_presentation.pdf)），随后是问答环节（时间很快就用完了！）。你可以在这里看报告录像：

[观看 Alexey Milovidov 在 VLDB 2024 的论文报告](https://youtu.be/7QXKBKDOkJE)

### 海报展示

除了论文报告，被接收论文的作者还被要求做一次[海报](https://github.com/ClickHouse/clickhouse-presentations/blob/325fef8adb9db1c19a29af89436e2cb1fa2913db/2024-vldb/VLDB_2024_presentation.pdf)展示。

![VLDB 2024 研究论文](https://clickhouse.com/uploads/VLDB_2024_Research_paper_011_0ec6a958d4.png)

![VLDB 2024 研究论文海报](https://clickhouse.com/uploads/VLDB_2024_Research_paper_poster_001_6f0309c003.png)

### 附赠的 Meetup 演讲

运气不错的是，就在 VLDB 前几天，我们还办了一场 [ClickHouse 广州用户组 Meetup](https://mp.weixin.qq.com/s/GSvo-7xUoVzCsuUvlLTpCw)。在那场 Meetup 上，我们讲了 Alexey 会议演讲的一个扩展版本（讲稿在[这里](https://presentations.clickhouse.com/?path=2024-meetup-guangzhou)）：

[观看广州 Meetup 上的加长版演讲](https://youtu.be/vyYjKuvnSY0)

## 从海岸到海岸——我们第一篇研究论文的旅程

最后附一个彩蛋小节，给对第一篇研究论文幕后故事好奇的读者。

ClickHouse 在 2016 年开源之后，人气增长，开发节奏也随之加快。过去八年里 ClickHouse 团队一直专注于打造世界上最快的分析数据库，以至于没有时间去发表一篇关于 ClickHouse 的学术论文。

![VLDB 2024 研究论文](https://clickhouse.com/uploads/VLDB_2024_Research_paper_012_d25461d4b9.png)

不过在 2023 年 10 月，于法国里维埃拉迷人的地中海海岸线举行的一次 ClickHouse 公司 offsite 会议上，我们的产品与市场副总裁 Tanya Bragin 提出了一个想法：终于该写一篇关于 ClickHouse 的基础性论文，并投给今年将在中国广东省、南海北岸的广州举办的 VLDB。

![VLDB 2024 研究论文](https://clickhouse.com/uploads/VLDB_2024_Research_paper_013_a13bc1c6e6.png)

我们很快组了一支小规模的作者队伍。其中有些人读博期间已经写过研究论文，另一些人则是头一回。由于作者们身处不同地点，密集的写作过程从 2023 年 11 月开始，几乎每天都有进度电话会。我们在 2024 年 4 月提交了最终版本。

![VLDB 2024 研究论文](https://clickhouse.com/uploads/VLDB_2024_Research_paper_014_98bc5a0104.png)

## 会议小结

![VLDB 2024 研究论文](https://clickhouse.com/uploads/VLDB_2024_Research_paper_015_2524140982.png)

上周我们玩得很开心！除了享用了美味的[粤菜](https://en.wikipedia.org/wiki/Cantonese_cuisine)，ClickHouse 团队上周还在中国广州这场特别的 50 周年 VLDB 2024 会议上度过——我们的 CTO、ClickHouse 的创造者 Alexey Milovidov 自豪地向科学界展示了我们的第一篇 ClickHouse 研究论文。

希望你喜欢读这篇论文、喜欢看 Alexey 的报告录像。我们很想听听你的想法。

最后，为了方便，这里列出本篇文章提到的论文及全部配套材料的链接：

- [VLDB 2024 研究论文](https://www.vldb.org/pvldb/vol17/p3731-schulze.pdf)《ClickHouse - Lightning Fast Analytics for Everyone》+ [海报](https://raw.githubusercontent.com/ClickHouse/clickhouse-presentations/master/vldb_2024/VLDB_2024_poster.pdf)
- Alexey Milovidov 在 VLDB 2024 的论文报告[录像](https://youtu.be/7QXKBKDOkJE) + [讲稿](https://raw.githubusercontent.com/ClickHouse/clickhouse-presentations/master/vldb_2024/VLDB_2024_presentation.pdf)
- 我们 VLDB 2024 演讲的 Meetup 加长版[录像](https://youtu.be/vyYjKuvnSY0) + [讲稿](https://raw.githubusercontent.com/ClickHouse/clickhouse-presentations/master/meetup121/GZ%20meetup%20by%20Tom%20and%20Robert.pdf)

---

## 总结

- **这是一次「补历史欠账」的发表**：ClickHouse 自 2016 年开源、专注工程八年后，才在 2023 年 10 月的公司 offsite 上决定写一篇系统性论文，2023 年 11 月动笔、2024 年 4 月定稿，被录取率约 20% 的 VLDB 接收。
- **论文的六块结构就是理解分析数据库的骨架**：历史时间线、架构分层与执行模式、存储层（格式/裁剪/合并期变换/更新删除/幂等插入/复制/ACID）、查询处理层（SIMD、多核、多节点并行）、集成层（90+ 文件格式、50+ 外部系统）、基准对比。
- **读论文的建议顺序**：如果你只关心「为什么快」，优先看存储层的合并期数据变换与查询处理层的多级并行；如果你关心运维正确性，优先看幂等插入、复制与 ACID 这几节；基准那一节的图是「越低越好」，注意坐标含义再比较。
- **配套材料比正文更容易消费**：会议报告录像、讲稿、海报，以及广州用户组 Meetup 上的加长版演讲，都是免费的，讲稿仓库里有 PDF 可直接下载。
- 这是一篇发表公告，不含新的技术结论；真正的内容在 PDF 里，公告的作用是给出索引和背景。

# ClickHouse 与阿里云：重塑中国的数据分析

> 原文标题：ClickHouse and Alibaba Cloud: Revolutionizing Data Analytics in China
> 原文链接：https://clickhouse.com/blog/clickhouse-and-alibaba-cloud-revolutionizing-data-analytics-in-china
> 发布日期：2024-04-26

---

## 核心要点

- ClickHouse 与阿里云的合作在 2024 年 4 月进入兑现阶段，双方联合推出的是一方服务，命名为 **ApsaraDB for ClickHouse**（也称 **ClickHouse Enterprise Edition**）。
- 该产品同时面向中国市场与国际市场，已在阿里云上**正式 GA**（General Availability）。
- 合作的目标是覆盖亚洲范围内的数千名 ClickHouse 用户，让他们获得与 ClickHouse Cloud 用户同等水平的服务与支持。
- 这一合作从 2023 年初开始构建，经历了 ClickHouse 团队、阿里云团队与社区三方的长期投入。
- 技术上是把 ClickHouse 的查询性能与阿里云的基础设施做融合，定位是让组织更快、更准地从数据里得到可行动的结论。

## 导读

这是一篇合作落地的短公告，回答的问题是：ClickHouse 与阿里云在 2023 年初宣布的战略合作，到 2024 年 4 月究竟交付了什么。答案是阿里云上的一项一方服务——ApsaraDB for ClickHouse / ClickHouse Enterprise Edition——并已 GA，面向中国与国际市场。文章没有深入技术细节，重点在合作范围（数千名亚洲用户）、产品命名与可获得性。读完可以了解这次合作在产品层面的具体形态，以及官方对亚洲市场服务能力的承诺。

---

最近，我们[宣布](https://clickhouse.com/blog/clickhouse-inc-and-alibaba-cloud-announce-a-new-partnership)了阿里云与 ClickHouse 之间的合作。在那篇文章里，我的联合创始人 Aaron Katz 说：

> ClickHouse 在中国已经是一款极受欢迎的分析型数据库；这次合作让我们能够借助本地伙伴扩展规模，服务亚洲各地的数千名 ClickHouse 用户。我们很高兴亚洲用户能够从阿里云获得与 ClickHouse Cloud 用户已经习惯的同等水平的服务与支持。

本周，在一场公告网络研讨会上，他表示：

> 我很高兴能够推进我们与阿里云在 2023 年初建立的战略合作。我们正在宣布一项面向中国和国际市场的新产品正式 GA，它是阿里云内部的一项一方服务，我们称之为 ApsaraDB for ClickHouse，或者 ClickHouse Enterprise Edition。

> 💡 **译注**：原文里的「first party service」指由云厂商自己运营、直接对客户售卖与支持的服务，而不是第三方 Marketplace 里的镜像或 BYOL 方案。这个区别很关键：用户拿到的是阿里云统一的开通、计费、SLA 与工单体系，ClickHouse 团队则退到产品与工程侧，不再直接对终端用户负责运维。对中国用户来说，这也意味着数据的落地区域、合规要求走的是阿里云那一套，而不是海外 Cloud 的。

这份公告是 ClickHouse 团队、阿里云团队以及整个社区大量努力的结果。这次合作将改变中国数据分析的格局，对双方而言都标志着一个重要的里程碑。

![DAYU7845-opq622155207 (1).jpg](https://clickhouse.com/uploads/DAYU_7845_opq622155207_1_0008d08e0b.jpg)

这次发布的核心，是 ClickHouse 的极速性能与阿里云稳健基础设施的融合。这一强强组合有望重塑数据管理与分析的方式，让组织能够更快、更准地提炼出可行动的洞察，并据此做出有依据的决策。

我们的团队为促成这次合作所付出的协作努力深感自豪。它体现了我们推动数据技术边界、为客户提供在日益由数据驱动的世界中茁壮成长所需工具的承诺。

我有机会到访中国，在若干场会议上谈过 ClickHouse，并为他们投入实时分析、大规模数据以及数据库本身重要性的程度感到惊讶。

![DAYU7876-opq622160801.jpg](https://clickhouse.com/uploads/DAYU_7876_opq622160801_ba7f074e55.jpg)

在我们共同踏上这段旅程之际，我们邀请你持续关注前方令人兴奋的进展与机会。携起手来，我们已准备好重新定义中国乃至更广范围内数据分析的可能性。

欢迎与我们一起书写数据技术演进的下一个篇章。如果你想进一步了解，可以看看阿里云上的[产品页面](https://cn.aliyun.com/product/clickhouse?from_alibabacloud=)。

---

## 总结

- **交付物很具体**：合作不是意向书，而是阿里云上的一项一方服务 ApsaraDB for ClickHouse（即 ClickHouse Enterprise Edition），且已 GA。
- **地域与用户面**：面向中国与国际市场，主要服务对象是亚洲的数千名 ClickHouse 用户。
- **服务承诺是关键卖点**：官方反复强调的是「与 ClickHouse Cloud 用户同等水平的服务与支持」，而不是新功能。
- **技术叙事是性能 × 云基础设施**：ClickHouse 的查询性能叠加阿里云的机房与运维能力，才构成对本地用户的完整供给。
- **容易混淆的点**：ApsaraDB for ClickHouse 是托管服务，与开源的 ClickHouse 本体不是一回事——前者是后者在阿里云上的商业化封装。

一句话概括：这是一次「把 ClickHouse 的能力搬到中国用户身边」的区域化落地，重点在服务与合规可达性，而非引擎本身的改变。

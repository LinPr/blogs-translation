# 2018 年 10 月 28 日北京 ClickHouse 社区聚会

> 原文标题：ClickHouse Community Meetup in Beijing on October 28, 2018
> 原文链接：https://clickhouse.com/blog/click-house-community-meetup-in-beijing-on-october-28-2018
> 发布日期：2022-07-12

---

## 核心要点

- 这是 2018 年北京的第二场 ClickHouse Meetup，报名 500 人，场地只能容纳约 170 人，另有约 2000 人在线观看直播翻译。
- 议题来自 Yandex、快手、青云、腾讯、新浪五方，覆盖 LowCardinality 字符串优化、各家生产落地与使用建议。
- 会上颁发了「中国 ClickHouse 贡献者奖 2018」：张建（zhang2014）以 57 个 PR 拿下第一，Amos Bird 以 42 个 PR 位列第二，李本旺（sundy-li）以 11 个 PR 位列第三。
- 郭炜（William Kwok）获得特别奖，表彰他在组织中国 ClickHouse 社区和聚会上的作用。
- 中国开发者是全球 ClickHouse 源码贡献最活跃的群体之一，这是官方在中国办活动的直接依据。

## 导读

这篇记录的是 2018 年北京的第二场 ClickHouse 聚会，规模比年初那一场更大——500 人报名、场地只能装下约 170 人、线上还有约 2000 人。文章简短，重点是议程与贡献者奖：Yandex 讲了 LowCardinality 带来的字符串处理优化，快手、青云、腾讯、新浪分别讲了各自的落地方式，最后是三位中国独立开发者的贡献表彰。读者可以从中了解 2018 年中国 ClickHouse 生态的参与者和关注点分布。

---

中国专家对 ClickHouse 的兴趣正在快速增长。这是今年在北京举办的第二场 ClickHouse Meetup，场地被挤得远超容量：500 人报名，现场只能容纳约 170 人，另有约 2000 人在线观看了直播翻译。许多中国公司已经在生产环境中采用 ClickHouse，并且愿意分享自己的经验。

可查看 **[全部演讲的视频录像](http://play.yunxi.tv/livestream/flash?id=05527cf6e260448b9d880b99d2cf4d40)** 与 **[全部幻灯片](https://github.com/ClickHouse/clickhouse-presentations/tree/master/meetup19)**。

Analysys CTO 郭炜（William Kwok）致欢迎辞——他在组织这次活动上发挥了关键作用：

![2018-october-community-meetup-beijing-1.jpeg](https://clickhouse.com/uploads/2018_october_community_meetup_beijing_1_fb021844bc.jpeg)

来自 Yandex 的 Nikolay Kochetov 演示 LowCardinality 特性在字符串处理优化上的最新进展：

![2018-october-community-meetup-beijing-2.jpeg](https://clickhouse.com/uploads/2018_october_community_meetup_beijing_2_b1d194b721.jpeg)

> 💡 **译注**：字符串列在日志、事件类数据里往往重复度极高（比如城市名、URL 路径、状态码字符串）。ClickHouse 原本对 String 列按原始字节存储，字典压缩只能在后台压缩阶段生效；LowCardinality 把去重后的字典放到前台，列里只存字典下标，于是扫描和解压的字节量直接降一到两个数量级。这也是为什么聚合、分组这类操作在低基数列上会突然变快。

来自快手的尚书杰（Shang Shujie）梳理 ClickHouse 及其使用场景：

![2018-october-community-meetup-beijing-3.jpeg](https://clickhouse.com/uploads/2018_october_community_meetup_beijing_3_9b7cbaf43a.jpeg)

来自青云（QingCloud）的张健（Winter Zhang）讲解他们基于 ClickHouse 提供的服务：

![2018-october-community-meetup-beijing-4.jpeg](https://clickhouse.com/uploads/2018_october_community_meetup_beijing_4_706488b17c.jpeg)

听众在听张健的演讲：

![2018-october-community-meetup-beijing-5.jpeg](https://clickhouse.com/uploads/2018_october_community_meetup_beijing_5_12488e32da.jpeg)

来自腾讯的李俊飞（Li Junfei）讲解 ClickHouse 如何嵌入他们的数据处理基础设施：

![2018-october-community-meetup-beijing-6.jpeg](https://clickhouse.com/uploads/2018_october_community_meetup_beijing_6_9e037767ef.jpeg)

问答环节：

![2018-october-community-meetup-beijing-7.jpeg](https://clickhouse.com/uploads/2018_october_community_meetup_beijing_7_63f0f9ad60.jpeg)

来自新浪的高鹏（Jack Gao）讲解他们的 ClickHouse 使用场景，并基于自身丰富经验给出了一些建议：

![2018-october-community-meetup-beijing-8.jpeg](https://clickhouse.com/uploads/2018_october_community_meetup_beijing_8_a8796e311f.jpeg)

与其他国家相比，中国开发者也是对 ClickHouse 源码贡献最活跃的群体之一。「中国 ClickHouse 贡献者奖 2018」颁奖仪式也是本次聚会日程的一部分，获奖者如下：

1. 张建（Winter Zhang，zhang2014）获得 2018 年度中国独立 ClickHouse 开发者第一名，共提交 57 个 pull request，包含 22 项新功能、改进与修复。
2. Amos Bird 获得 2018 年度中国独立 ClickHouse 开发者第二名，共提交 42 个 pull request，包含 16 项新功能、改进与修复。
3. 李本旺（sundy-li）获得 2018 年度中国独立 ClickHouse 开发者第三名，共提交 11 个 pull request，包含 6 项新功能、改进与修复。

特别奖授予郭炜（William Kwok），以表彰他在发展中国 ClickHouse 社区方面的积极贡献。

李本旺（Sundy Li）从 Alexey Milovidov 手中接过 ClickHouse 贡献者奖：

![2018-october-community-meetup-beijing-9.jpeg](https://clickhouse.com/uploads/2018_october_community_meetup_beijing_9_647af26c2e.jpeg)

郭炜（William Kwok）因组织中国 ClickHouse 社区与聚会获得特别奖：

![2018-october-community-meetup-beijing-10.jpeg](https://clickhouse.com/uploads/2018_october_community_meetup_beijing_10_b611c59ac3.jpeg)

会前会在 Analysys 办公室举行：

![2018-october-community-meetup-beijing-11.jpeg](https://clickhouse.com/uploads/2018_october_community_meetup_beijing_11_b51e9504da.jpeg)

## 总结

- **需求远超供给**：500 人报名对 170 人场地，比例接近 3:1，加上约 2000 人的线上观看，说明 2018 年中国对 ClickHouse 的关注度已经明显高于场地承载能力。
- **议程从「介绍」转向「经验」**：年初那一场还有大量入门内容，这一场五家企业直接讲自家生产落地，说明采用阶段整体向前推进了一层。
- **LowCardinality 是当时的技术焦点**：Yandex 专门用一场演讲讲字符串处理优化，恰好对应日志与事件类数据在列存中最典型的性能瓶颈。
- **贡献者奖是一种社区治理手段**：用具体 PR 数与功能数排名，把「贡献源码」这件事变得可见、可比较，也解释了官方为何持续在中国办活动。
- **线上线下并行**：直播加翻译让场地容量的硬约束被部分绕过，这是当年国内技术社区活动的常见做法。

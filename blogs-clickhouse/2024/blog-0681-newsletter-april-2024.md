# 2024 年 4 月简报

> 原文标题：April 2024 Newsletter
> 原文链接：https://clickhouse.com/blog/newsletter-april-2024
> 发布日期：2024-04-17
> 原文作者：ClickHouse

---

## 核心要点

- **24.3** 的核心变化是 analyzer 默认开启：这个打磨了两年的查询分析优化框架支持一条查询里出现多个 `ARRAY JOIN`、把 tuple 元素当列处理，也能处理嵌套 CTE 与子查询。
- Releem 把 MySQL 里的指标数据迁到 ClickHouse后，数据库体积缩小 **20 倍**，聚合查询从 **45 分钟**降到 **2 分钟**，仪表盘页面加载快 **25%**。
- ClickHouse SRE Rory Crispin 用 ClickHouse 为 ClickHouse Cloud 自建了 **19 PiB** 规模的日志平台，并给出与 Datadog 这类现成产品的成本对比。
- Craigslist 的 Brad Lhotsky 用一周时间做出「用 ClickHouse 当限流器」的概念验证：从 Kafka 导数据、把 ACL API 桥接到 ClickHouse，并验证了高可用。
- 本月精选社区成员是 Nutanix 数据平台 Staff Engineer Shivji Kumar Jha，他协助组织了班加罗尔 meetup 并录制了全部演讲。
- Cloud 侧：新 UI 开始全量推送，ClickPipes 开始 beta 支持从 S3 与 GCS 持续摄入数据，AWS 新增东京（`ap-northeast-1`）区域。

## 导读

这是 2024 年 4 月的 ClickHouse 月报，把上个月的产品发布与社区产出打包在一起。主线可以概括为「一个版本 + 三个案例」：24.3 让 analyzer 成为默认的查询分析路径，这是影响面最大的一次内部重构；案例部分则分别来自可观测性（Coroot 的持续性能分析存储、ClickHouse 自己的 19 PiB 日志平台）、成本优化（Releem 从 MySQL 迁移）和一个反直觉的实验（用 ClickHouse 做限流器）。月报同时也是一份活动日历与视频汇总，适合快速扫一遍挑感兴趣的部分深入。

---

欢迎阅读 4 月 ClickHouse 简报，我们在这里汇总过去一个月实时数据仓库领域发生的事情。

本月内容包括 24.3 版本、如何构建一个限流器、一个从 MySQL 迁移到 ClickHouse 的故事、meetup 视频等等！

## 本期内容

- 精选社区成员
- 即将举行的活动
- 24.3 版本
- 在 ClickHouse 中存储持续性能分析数据
- 迁移到 ClickHouse：Releem 的历程
- 我们如何用 ClickHouse 构建 19 PiB 日志平台并省下数百万美元
- 用 ClickHouse 构建限流器
- 视频角
- ClickHouse Cloud 更新
- 本月最佳帖子

## 精选社区成员

本月的精选社区成员是 Shivji Kumar Jha，Nutanix 数据平台的 Staff Engineer。

![2024 年 4 月精选社区成员](https://clickhouse.com/uploads/april2024_featuredmember_4356cb31d7.png)

Shiv 带领一个五人团队，负责管理与支持 Nutanix 的数据平台——该平台以服务形式提供消息、流处理、事件溯源、分析与时序数据库能力。Shiv 积极参与 Nutanix 所用各项技术（包括 ClickHouse）的社区活动。

我们最近在 Nutanix 位于印度班加罗尔的办公室办了一场 ClickHouse meetup。Shiv 在促成这场活动上贡献巨大：他协助组织，并担任当晚的主持。他录制了所有演讲，并在之后[上传到 YouTube](https://www.youtube.com/playlist?list=PLA7KYGkuAD06bXmVPWe6ohM618pVKUZfg)。Shiv 还参加了 [4 月 15 日的后续问答环节](https://clickhouse.com/company/events/2024-05-15-live-q-and-a?utm_source=clickhouse&utm_medium=website&utm_campaign=202404-newsletter)，解答 meetup 上未回答的问题。

感谢你做的这一切，Shiv，我们下次 meetup 见！

[在 LinkedIn 上关注 Shivji](https://www.linkedin.com/in/shivjijha/)

## 即将举行的活动

- [哥本哈根 Meetup](https://www.meetup.com/clickhouse-denmark-meetup-group/events/299629133/) —— 4 月 23 日
- [免费 ClickHouse 培训](https://clickhouse.com/company/events/clickhouse-fundamentals?utm_source=clickhouse&utm_medium=website&utm_campaign=202404-newsletter) —— 4 月 24 日与 25 日
- [AWS Summit 伦敦](https://clickhouse.com/company/events/2024-04-aws-summit-london?utm_source=clickhouse&utm_medium=website&utm_campaign=202404-newsletter) —— 4 月 24 日
- [v24.4 ClickHouse 社区电话会议](https://clickhouse.com/company/events/v24-4-community-release-call?utm_source=clickhouse&utm_medium=website&utm_campaign=202404-newsletter) —— 4 月 30 日
- [班加罗尔 Meetup](https://www.meetup.com/clickhouse-bangalore-user-group/events/300405581/) —— 5 月 4 日
- [AWS Summit 柏林](https://clickhouse.com/company/events/2024-05-aws-summit-berlin?utm_source=clickhouse&utm_medium=website&utm_campaign=202404-newsletter) —— 5 月 15 日
- [斯德哥尔摩 Meetup](https://www.meetup.com/clickhouse-stockholm-user-group/events/299752651/) —— 5 月 22 日
- [迪拜 Meetup](https://www.meetup.com/clickhouse-dubai-meetup-group/events/299629189/) —— 5 月 28 日

## 24.3 版本

![24.3 版本发布博客封面](https://clickhouse.com/uploads/Release_blog_cover_2_0aff4edfa7.png)

24.3 版本最大的特性是 analyzer 默认开启。analyzer 是一套新的查询分析与优化基础设施，已经开发了两年，它让你可以在一条查询里使用多个 `ARRAY JOIN` 子句、把 tuple 元素当作列来处理、正确处理带嵌套 CTE 与子查询的查询，以及更多能力。

[阅读发布博客](https://clickhouse.com/blog/clickhouse-release-24-03?utm_source=clickhouse&utm_medium=website&utm_campaign=202404-newsletter)

> 💡 **译注**：为什么「analyzer 默认开启」值得被当作一个版本的旗舰特性，而不是一条普通的开关变更？因为查询分析的实现方式决定了 SQL 的语义边界：旧的分析流程是「语法树就地改写」，遇到嵌套 CTE、多个 `ARRAY JOIN`、把 tuple 当列取字段这类写法时，改写顺序会相互干扰，于是只能限制支持范围或要求用户改写 SQL。analyzer 把分析拆成「先构建语义化的查询树、再在树上做统一优化」两步，新增语法不必再和已有改写规则抢优先级。默认开启意味着从此所有查询都走新路径——能力提升是顺带的，真正的信号是**旧路径的兼容包袱被整体卸掉了**，这也是为什么这类改动往往伴随少量行为差异。

## 在 ClickHouse 中存储持续性能分析数据

![Coroot 博客配图](https://clickhouse.com/uploads/2024_04_15_14_02_36_0c5c8f21bf.png)

Coroot 是一个开源可观测性工具，把可观测性数据转化成可执行的洞察。Nikolay Sivko 写了一篇博客，讲述他们如何基于 ClickHouse 为性能分析（profiling）数据构建自己的存储系统。在定义了什么是持续性能分析之后，Nikolay 带我们过了一遍数据模型，并给出用于检查服务性能的查询示例。

[阅读博客](https://coroot.com/blog/storing-continuous-profiling-data-in-clickHouse?utm_source=clickhouse&utm_medium=website&utm_campaign=202404-newsletter)

## 迁移到 ClickHouse：Releem 的历程

Releem 是一个 MySQL 性能调优工具，能自动检测性能退化并优化配置文件。为此，他们从各类操作系统与云方案上的数百台数据库服务器采集指标。

他们过去把这些指标存在 MySQL 里，当记录数接近 50 亿时，MySQL 开始吃力。于是 ClickHouse 登场：它帮助把数据库体积缩小了 20 倍，把聚合查询时间从 45 分钟降到 2 分钟，并把 Releem 仪表盘的页面加载时间降低了 25%。

[阅读博客](https://releem.com/blog/migrating-to-clickhouse?utm_source=clickhouse&utm_medium=website&utm_campaign=202404-newsletter)

## 我们如何用 ClickHouse 构建 19 PiB 日志平台并省下数百万美元

![日志平台博客配图](https://clickhouse.com/uploads/logging_thumbnail_f5cabe3803.png)

ClickHouse 的 SRE [Rory Crispin](https://www.linkedin.com/in/rory-crispin/) 分享了他为 ClickHouse Cloud 产生的日志数据构建平台的经验。Rory 带我们过了一遍关键设计决策，包括是否要引入 Kafka，以及结构化日志与非结构化日志的取舍。他还解释了团队为什么决定用 OpenTelemetry 采集指标，并把自研方案与 Datadog 这类现成产品做了成本对比。

[阅读博客](https://clickhouse.com/blog/building-a-logging-platform-with-clickhouse-and-saving-millions-over-datadog?utm_source=clickhouse&utm_medium=website&utm_campaign=202404-newsletter)

## 用 ClickHouse 构建限流器

![限流器演讲配图](https://clickhouse.com/uploads/2024_04_15_13_55_49_cc7d77b5b5.png)

如果要做限流器，存储数据的显然之选是 Redis。但 Craigslist 的系统与安全管理员 Brad Lhotsky 好奇 ClickHouse 是否也能胜任，于是用它做了一个概念验证。Brad 分享了演讲幻灯片，解释他如何从 Kafka 导入数据、从 ACL API 到 ClickHouse 搭一座桥、并测试了高可用——而这全部只花了一周。

[查看幻灯片](https://speakerdeck.com/reyjrar/breaking-the-rules-rate-limiting-with-clickhouse?utm_source=clickhouse&utm_medium=website&utm_campaign=202404-newsletter)

## 视频角

- 在纽约 meetup 上，Adam Azzam 介绍了 Prefect 如何[用 ClickHouse 实现实时事件驱动的编排](https://www.youtube.com/watch?v=OKxCrcSWT1g)。
- Mark Needham 讲解了几个最常用的[聚合函数组合器（aggregate function combinators）](https://www.youtube.com/watch?v=7ApwD0cfAFI)，并演示了在什么场景、为什么该用它们。
- 在 KubeCon Europe 2024 上，Manish Gill 以 ClickHouse Cloud 为案例，讨论了[在 Kubernetes 中自动扩缩数据库的挑战](https://www.youtube.com/watch?v=AFoMsLMZKik)。

## ClickHouse Cloud 更新

![Cloud 月度更新亮点](https://clickhouse.com/uploads/Cloud_Monthly_Update_Highlights_1_3aa0dcc0fa.png)

- 过去 9 个月我们一直在重建 ClickHouse Cloud 的 UI，[上周开始向所有人推广](https://clickhouse.com/blog/new-clickhouse-cloud-experience?utm_source=clickhouse&utm_medium=website&utm_campaign=202404-newsletter)。
- 今天，[ClickPipes](https://clickhouse.com/cloud/clickpipes?utm_source=clickhouse&utm_medium=website&utm_campaign=202404-newsletter) 开始 beta 支持从 S3 与 GCS 持续摄入数据。如果你有兴趣试用，请回复这封邮件告诉我们。
- AWS 新增东京（`ap-northeast-1`）区域。[立即注册](https://clickhouse.cloud/signUp?utm_source=clickhouse&utm_medium=website&utm_campaign=202404-newsletter)。

## 本月最佳帖子

本月我们最喜欢的帖子来自 [Divyendu Singh](https://twitter.com/divyenduz)，主题是实时监控。

![本月最佳帖子](https://clickhouse.com/uploads/tweet_1775832353572544681_1_2db9cd6f7b.png)

[点此查看](https://twitter.com/divyenduz/status/1775832353572544681)

---

## 总结

- **24.3 的 analyzer 是本月最值得跟进的变更**：它把「一条查询多个 `ARRAY JOIN`、tuple 当列、嵌套 CTE」从限制项变成常态，默认开启意味着升级后所有查询都走新路径。
- **迁移案例的关键数字不是「快」，而是「体积」**：Releem 的数据库缩小 20 倍，才让聚合从 45 分钟降到 2 分钟——列存 + 压缩先减少了要读的字节，执行速度的提升才有基础。
- **自建日志平台是成本论证题**：19 PiB 规模下与 Datadog 的对比说明，当日志量越过某个阈值，「买现成」与「自己搭」的总成本曲线会交叉。
- **限流器实验的价值在边界探索**：Craigslist 用一周证明 ClickHouse 可以做，但限流对延迟与一致性的要求与 OLAP 的取舍不同，这类实验适合当作可行性参考而非默认方案。
- **本月 Cloud 三件事**：新 UI 全量、ClickPipes 支持 S3/GCS 持续摄入（beta）、AWS 东京区域。活动日期均已过期，仅作历史参考。
- 一句话：这期月报的主线是「查询语义的现代化」加上三个从不同角度验证 ClickHouse 适用边界的真实案例。

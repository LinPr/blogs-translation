# ClickHouse 2024 年 5 月通讯

> 原文标题：May 2024 Newsletter
> 原文链接：https://clickhouse.com/blog/newsletter-may-2024
> 发布日期：2024-05-22
> 原文作者：ClickHouse

---

## 核心要点

- **24.4 版本**的招牌特性是递归 CTE（Common Table Expression，公用表表达式），官方用伦敦地铁主题的例子演示其用法；同版本还改进了 JOIN 性能，并支持用 `QUALIFY` 子句过滤窗口函数的结果。
- **ClickHouse 开发者认证**正式启动，这是唯一由 ClickHouse 官方直接颁发的认证，用以验证开发者用 ClickHouse 构建高性能数据方案的能力。
- **Instacart** 的 Yoda 决策平台用 ClickHouse 作为主实时数据存储，因为它能同时实时写入与查询大量数据，实时特征直接由 ClickHouse SQL 查询派生。
- 官方博客用**纯 SQL** 实现 K-Means 聚类，可扩展到**数十亿条**记录，且比 scikit-learn 的相同实现**明显更快**。
- 本月精选社区成员 **Dan Goodman**（Tangia 联合创始人兼 CEO）撰文讲解用 ClickHouse 实现 **Dynamic K-Means++** 算法来做近似嵌入聚类。
- 本月外部阅读覆盖三条线：**Fluentbit + ClickHouse** 简化 Kubernetes 日志、**OpenTelemetry + eBPF + ClickHouse** 组成的可观测性新三件套，以及用 ClickHouse 做金融 K 线图。

## 导读

这是 ClickHouse 2024 年 5 月的月度通讯，把过去一个月实时数据仓库周边发生的事收在一处。本月的技术主线是「用 SQL 做算法」：24.4 把递归 CTE 交给 SQL 层，官方博客又把 K-Means 用纯 SQL 实现出来，两件事合起来说明 ClickHouse 正把过去必须搬到 Python 里做的事往数据库内挪。另一条线是认证体系的建立——这是产品走向成熟组织的标志。其余内容是社区案例：Instacart 的实时反欺诈、Kubernetes 日志、可观测性三件套与金融图表。读完你能快速判断这几件事里哪些值得回原站深读。

---

欢迎阅读 5 月的 ClickHouse 通讯，这里汇总过去一个月实时数据仓库领域发生的事。

本月内容包括：24.4 版本带来的递归 CTE、ClickHouse 开发者认证的启动、Instacart 的实时反欺诈，以及更多内容！

## 本期内容 {#inside-this-issue}

- [本月精选社区成员](https://clickhouse.com/blog/newsletter-may-2024#featured-community-member)
- [近期活动](https://clickhouse.com/blog/newsletter-may-2024#upcoming-events)
- [24.4 版本](https://clickhouse.com/blog/newsletter-may-2024#244-release)
- [成为 ClickHouse 认证开发者](https://clickhouse.com/blog/newsletter-may-2024#become-a-clickhouse-certified-developer)
- [Instacart 的实时反欺诈](https://clickhouse.com/blog/newsletter-may-2024#real-time-fraud-detection-at-instacart)
- [用 ClickHouse 做 K-Means 聚类](https://clickhouse.com/blog/newsletter-may-2024#k-means-clustering-with-clickhouse)
- [用 Fluentbit 与 ClickHouse 简化 Kubernetes 日志](https://clickhouse.com/blog/newsletter-may-2024#simplified-kubernetes-logging-with-fluentbit-and-clickhouse)
- [可观测性的新基石](https://clickhouse.com/blog/newsletter-may-2024#the-new-building-blocks-of-observability)
- [用 ClickHouse 做金融图表](https://clickhouse.com/blog/newsletter-may-2024#using-clickhouse-for-financial-charts)
- [本月最佳帖子](https://clickhouse.com/blog/newsletter-may-2024#post-of-the-month)

## 本月精选社区成员 {#featured-community-member}

本月的精选社区成员是 Dan Goodman，Tangia 的联合创始人兼 CEO。Tangia 是一项托管互动直播的服务。

![featured-member-may2024.png](https://clickhouse.com/uploads/featured_member_may2024_7babf3516a.png)

Dan 加入 ClickHouse 社区至少已经有 18 个月，经常就缺失的功能以及现有功能如何改进向工程团队反馈。

Dan 写一个关于分布式系统的博客，此前写过的主题包括范围分区和构建 Fly.io 调度器。

几周前他写了一篇题为[《用近似嵌入聚类发现趋势》](https://www.aspiring.dev/instant-embeddings-clustering-with-k-means-and-clickhouse)的博客。文中他解释了在处理大规模数据集时近似技术的重要性，并带我们过了一遍如何用 ClickHouse 实现 Dynamic K-Means++ 算法。

[在 LinkedIn 上关注 Dan](https://www.linkedin.com/in/daniel-goodman-7a813214a/)

## 近期活动 {#upcoming-events}

- [迪拜 meetup](https://www.meetup.com/clickhouse-dubai-meetup-group/events/299629189/) —— 5 月 28 日
- [AWS Summit 迪拜](https://clickhouse.com/company/events/2024-05-aws-summit-dubai) —— 5 月 29 日
- [v24.5 社区电话会议](https://clickhouse.com/company/events/v24-5-community-release-call) —— 5 月 30 日
- [旧金山 meetup](https://www.meetup.com/clickhouse-silicon-valley-meetup-group/events/300523061/) —— 6 月 4 日
- [AWS Summit 斯德哥尔摩](https://clickhouse.com/company/events/2024-06-aws-summit-stockholm) —— 6 月 4 日
- [东京 meetup](https://www.meetup.com/clickhouse-tokyo-user-group/events/300798053/) —— 6 月 5 日
- [AWS Summit 马德里](https://clickhouse.com/company/events/2024-06-aws-summit-madrid) —— 6 月 5 日
- [ClickHouse Fundamentals 培训](https://clickhouse.com/company/events/clickhouse-fundamentals) —— 6 月 26 日与 27 日
- [AWS Summit 华盛顿特区](https://clickhouse.com/company/events/2024-06-aws-summit-dc) —— 6 月 26 日
- [阿姆斯特丹 meetup](https://www.meetup.com/clickhouse-netherlands-user-group/events/300781068/) —— 6 月 27 日
- [巴黎 meetup](https://www.meetup.com/clickhouse-france-user-group/events/300783448/) —— 7 月 9 日
- [纽约 meetup](https://www.meetup.com/clickhouse-new-york-user-group/events/300595845/) —— 7 月 9 日

## 24.4 版本 {#244-release}

![24.4-release.png](https://clickhouse.com/uploads/24_4_release_2b721e4021.png)

24.4 版本最突出的特性是递归 CTE（Common Table Expressions），我们做了一个伦敦地铁主题的例子来演示它们如何工作。这个版本还带来了 JOIN 性能的改进，以及用 `QUALIFY` 子句过滤窗口函数结果值的能力。

[阅读版本发布帖](https://clickhouse.com/blog/clickhouse-release-24-04)

> 💡 **译注**：递归 CTE 之前，ClickHouse 里要表达「沿图逐层展开」只能靠有限次数的自连接，或者外部程序反复发查询。递归 CTE 把这段控制流挪进 SQL 执行器，一次查询就能完成路径搜索、层级展开、传递闭包这类工作。它的实际价值在于「减少往返」：每多一次应用侧循环，就多一次网络与解析开销，也丢掉了优化器一次性看全计划的机会。伦敦地铁的例子之所以贴切，是因为换乘路径正是典型的图遍历问题。

## 成为 ClickHouse 认证开发者 {#become-a-clickhouse-certified-developer}

![certified-developer.png](https://clickhouse.com/uploads/certified_developer_c745754b9a.png)

Rich Raposa [最近宣布](https://clickhouse.com/blog/first-official-clickhouse-certification)了官方 ClickHouse 开发者认证计划启动——这是唯一一个直接由 ClickHouse 颁发的认证。

这个认证计划验证开发者使用 ClickHouse 构建健壮、高性能数据方案的水平。该认证能展示你对 ClickHouse 的掌握程度，帮助你把自已塑造成值得信任的数据库管理与分析专家。

[进一步了解认证](https://clickhouse.com/learn/certification)

## Instacart 的实时反欺诈 {#real-time-fraud-detection-at-instacart}

![instacart.png](https://clickhouse.com/uploads/instacart_73a07488a3.png)

Nick Shieh、Shen Zhu 和 Xiaobing Xia 写了一篇博客，带我们了解 Yoda——他们在 Instacart 构建的一个决策平台服务，用于检测欺诈行为并快速采取行动。ClickHouse 被选为该系统的首要实时数据存储，因为它能同时实时摄入和查询大量数据。我尤其喜欢文中描述「喂给该服务的实时特征是如何由 ClickHouse SQL 查询派生出来」的那一部分。

[阅读这篇博客](https://tech.instacart.com/real-time-fraud-detection-with-yoda-and-clickhouse-bd08e9dbe3f4)

## 用 ClickHouse 做 K-Means 聚类 {#k-means-clustering-with-clickhouse}

![K-means clustering.png](https://clickhouse.com/uploads/K_means_clustering_392356d0bb.png)

最近在帮助一位想从 ClickHouse 中存放的向量计算质心的用户时，我们意识到同一套方案也可以用来实现 K-Means 聚类。他们希望在可能高达数十亿数据点的规模上做这件事，同时确保内存能被严格控制。在这篇博客里，我们展示了如何仅用 SQL 实现 K-means 聚类，并证明它可以扩展到数十亿条记录，且运行速度明显快于 scikit-learn 里的相同代码。

[阅读这篇博客](https://clickhouse.com/blog/kmeans-clustering-with-clickhouse)

## 用 Fluentbit 与 ClickHouse 简化 Kubernetes 日志 {#simplified-kubernetes-logging-with-fluentbit-and-clickhouse}

日志是当下 ClickHouse 的热门用例之一，所以看到 Muthukumaran 的这篇博客时我很兴奋。Fluentbit 是一款为容器化环境设计的轻量级日志与指标处理及转发器。Muthukumaran 带我们一步步搭好一个指标服务来监控 Kubernetes 里的资源使用，然后演示如何配置 Fluentbit 把这些指标送进 ClickHouse。

[阅读这篇博客](https://blog.devops.dev/simplified-kubernetes-logging-with-fluentd-and-clickhouse-9c620ec2dfa9)

## 可观测性的新基石 {#the-new-building-blocks-of-observability}

![obs-building-blocks-3.png](https://clickhouse.com/uploads/obs_building_blocks_3_c64383af8e.png)

这篇文章聚焦于作者所称的可观测性周期表里的三个新元素：OpenTelemetry、eBPF 与 ClickHouse。OpenTelemetry 已成为遥测数据的事实标准，eBPF 让零侵入地生成 traces 与 metrics 成为可能，而 ClickHouse 用来摄入与查询这一切数据。文章还介绍了一系列正在使用 ClickHouse 的可观测性创业公司——Groundcover、SigNoz 与 DeepFlow。

[阅读这篇文章](https://observability-360.com/article/ViewArticle?id=observability-building-blocks)

## 用 ClickHouse 做金融图表 {#using-clickhouse-for-financial-charts}

![SCR-20240521-odub.jpeg](https://clickhouse.com/uploads/SCR_20240521_odub_7bf15ea035.jpeg)

在简单讲解了何时（以及何时不要）使用 ClickHouse 之后，Adis Nezirović 演示了如何摄入、查询与可视化金融时间序列数据。一路上，他展示了如何用 `Null` 表引擎对数据做预处理，以及用聚合状态减少需要长期保留的数据量。最后，Adis 用 Grafana QueryBuilder 做出了一张 K 线图。

[阅读这篇博客](https://medium.com/mop-developers/using-clickhouse-for-charts-profits-ad6dc56abf67)

## 本月最佳帖子 {#post-of-the-month}

本月我们最喜欢的帖子来自 [ludwig](https://twitter.com/ludwigABAP)，他对 ClickHouse 的查询速度和数据压缩质量都印象深刻。

在简单讲解了何时（以及何时不要）使用 ClickHouse 之后，Adis Nezirović 演示了如何摄入、查询与可视化金融时间序列数据。一路上，他展示了如何用 `Null` 表引擎对数据做预处理，以及用聚合状态减少需要长期保留的数据量。最后，Adis 用 Grafana QueryBuilder 做出了一张 K 线图。

> 💡 **译注**：上面这段在原文「本月最佳帖子」小节里又重复了一次，讲的是 Adis 那篇金融图表的博客，与本节的推文内容无关——原文应是在编辑时误把上一节段落粘贴了过来。此处按原文照译，不做改写。

![tweet-1788330168999624920 (1).png](https://clickhouse.com/uploads/tweet_1788330168999624920_1_22d9878e33.png)

[查看这条帖子](https://twitter.com/ludwigABAP/status/1788330168999624920)

## 总结

- **24.4 的递归 CTE 是把控制流搬进 SQL**：它真正省下的是应用侧的往返次数，而不是单次查询的算力；图遍历、层级展开、传递闭包这类问题的写法因此能被一次查询表达完。
- **`QUALIFY` 补上了窗口函数过滤的语法缺口**：没有它，就得把窗口计算包进子查询再在外面筛，SQL 可读性与优化空间都受损失。
- **纯 SQL 的 K-Means 是「把算法下推到数据」的一个信号**：数据不动、代码动，省掉的是把数十亿行搬进 Python 进程的代价；代价是这类实现的迭代控制要靠 SQL 表达，复杂模型仍然回到外部。
- **Instacart 的案例说明 ClickHouse 在反欺诈里承担的是特征供给角色**：它不是模型运行时，而是把实时特征以低延迟算出来的那层。
- **开发者认证的意义在于生态分层**：它是官方第一次给「会用 ClickHouse」这件事定标准，对招聘与团队能力评估的作用大于对个人的技术提升。
- **可观测性三件套这个提法值得留意**：OTel 解决采集规范、eBPF 解决零侵入、ClickHouse 解决存储与查询，三者的分工正好对应观测数据链路的三个断层。


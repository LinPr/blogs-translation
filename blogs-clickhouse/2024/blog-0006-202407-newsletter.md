# ClickHouse 2024 年 7 月通讯

> 原文标题：July 2024 Newsletter
> 原文链接：https://clickhouse.com/blog/202407-newsletter
> 发布日期：2024-07-16
> 原文作者：ClickHouse

---

## 核心要点

- **24.6** 版本引入「最优表排序」（optimal table sorting）：建表时打开该设置后，数据在按 `ORDER BY` 键排序的基础上还会再自动排序一次，以换取更好的压缩率。
- **chDB** 发布 beta 版本，可以直接对 Pandas DataFrame 执行查询；同一版本还新增了 Hilbert Curve 相关函数。
- 本月精选社区成员是 **taiyang-li（李扬）**：他让 `-UTF8` 系列函数走通了纯 ASCII 字符串，修好了 `concat` 接受空参数的问题，还优化了 `splitByRegexp`、`coalesce`、`ifNotNull`。
- highlight.io 每月摄入 **100 TB** 观测数据，其中大部分进 ClickHouse，其 CTO 撰文分享降低 CPU 负载的调优经验。
- ClickHouse Cloud 现已上线 **Microsoft Azure**，新增 **Query Logs Insights** 界面用于排查查询问题，Prometheus 指标端点进入 Private Preview。
- 视频栏目用三条短片讲清了 `DEFAULT` / `ALIAS` / `MATERIALIZED` / `EPHEMERAL` 列修饰符与 `Null` 表引擎的路由用法。

## 导读

这是 ClickHouse 2024 年 7 月的月度通讯，把过去一个月里实时数据仓库周边发生的事收在一处。主线是 24.6 版本的「最优表排序」——它把压缩率这件事从「你自己调参数」变成「建表时打开一个设置」，背后是 ClickHouse 对写入路径的一次重新设计。其余内容偏社区：一位持续提交 PR 的贡献者、几场线上与线下活动、两篇值得一读的外部博客，以及 ClickHouse Cloud 的更新。读完你能快速判断这几件事里哪些值得回原站深读。

---

欢迎阅读 7 月的 ClickHouse 通讯，这里汇总过去一个月实时数据仓库领域发生的事。

本月内容包括：24.6 版本带来的最优表排序、用 ClickHouse 与 Grafana 追踪船舶、以及运行 ClickHouse 时优化 CPU 占用的一些战术。

## 本期内容 {#inside-this-issue}

- [本月精选社区成员](https://clickhouse.com/blog/202407-newsletter#featured-community-member)
- [近期活动](https://clickhouse.com/blog/202407-newsletter#upcoming-events)
- [24.6 版本](https://clickhouse.com/blog/202407-newsletter#246-release)
- [用 Python、ClickHouse 与 Grafana 追踪船舶](https://clickhouse.com/blog/202407-newsletter#how-to-track-vessels-with-python-clickhouse-and-grafana)
- [ClickHouse MergeTree 引擎](https://clickhouse.com/blog/202407-newsletter#clickhouse-mergetree-engine)
- [优化 ClickHouse：在 highlight.io 奏效的战术](https://clickhouse.com/blog/202407-newsletter#optimizing-clickhouse-tactics-that-worked-for-highlightio)
- [ClickHouse Cloud 更新：2024 年 7 月](https://clickhouse.com/blog/202407-newsletter#clickhouse-cloud-updates-july-2024)
- [视频角：导入模式](https://clickhouse.com/blog/202407-newsletter#video-corner-import-patterns)
- [本月最佳帖子](https://clickhouse.com/blog/202407-newsletter#post-of-the-month)

## 本月精选社区成员 {#featured-community-member}

本月的精选社区成员是 taiyang-li（李扬）。

![202407-featuredmember.png](https://clickhouse.com/uploads/202407_featuredmember_dad0aa43b0.png)

taiyang-li 是 ClickHouse 数据库的常客，经常[提交 pull request](https://github.com/ClickHouse/ClickHouse/pulls?q=is:pr+author:taiyang-li+)，改进 ClickHouse 的性能与字符串处理能力。就在过去几个月里，他提交的代码让 `-UTF8` 系列函数能够处理只含 ASCII 字符的字符串，修好了 `concat` 接受空参数的问题，并改善了 `upper/lowerUTF8` 函数的兼容性。如果你觉得 `splitByRegexp`、`coalesce` 或 `ifNotNull` 变快了，那也要谢谢 taiyang-li。

[在 GitHub 上关注 taiyang-li](https://github.com/taiyang-li)

## 近期活动 {#upcoming-events}

- [ClickHouse Fundamentals](https://clickhouse.com/company/events/clickhouse-fundamentals) —— 7 月 24 日与 25 日
- [ClickHouse Community Call](https://clickhouse.com/company/events/v24-7-community-release-call) —— 7 月 30 日
- [从 Postgres 迁移到 ClickHouse 工作坊](https://clickhouse.com/company/events/202407-amer-postgres-to-clickhouse-migration) —— 7 月 31 日
- [从 BigQuery 迁移到 ClickHouse 工作坊](https://clickhouse.com/company/events/202408-clickhouse-bigquery-workshop) —— 8 月 7 日
- [ClickHouse Fundamentals](https://clickhouse.com/company/events/clickhouse-fundamentals) —— 8 月 13 日与 14 日
- [ClickHouse Admin 工作坊](https://clickhouse.com/company/events/202408-clickhouse-admin-workshop) —— 8 月 21 日

## 24.6 版本 {#246-release}

![24_06_cd46491ba9.png](https://clickhouse.com/uploads/24_06_cd46491ba9_13a3408f28.png)

最新版本引入了最优表排序。我们可以在建表时打开这个设置，写入数据时，在按 `ORDER BY` 键排序之后，ClickHouse 会自动对数据再做一次排序，以达到最佳压缩效果。同一版本还发布了 chDB 的 beta，可以直接查询 Pandas DataFrame；此外新增了 Hilbert Curve 相关函数。

[阅读版本发布帖](https://clickhouse.com/blog/clickhouse-release-24-06)

> 💡 **译注**：`ORDER BY` 键只保证「行按这个键有序」，同一键值内部各列的顺序其实没有约束——比如同一秒内两条记录，它们的字符串列内容可能是随机的。压缩算法（尤其是列内的通用压缩和 `LowCardinality` 字典编码）对相邻值的相似度极其敏感，键内乱序会让压缩率白白损失。所谓「最优表排序」就是在键内再排一次，让每一列在自己的区间里尽量聚成同值块。代价是写入时多做一次排序计算，收益是更小的 part 与更低的读取 IO——这也是为什么它要做成可选设置，而不是默认行为。

## 用 Python、ClickHouse 与 Grafana 追踪船舶 {#how-to-track-vessels}

![vessel.jpg](https://clickhouse.com/uploads/vessel_0b068d3284.jpg)

Ignacio Van Droogenbroeck 写了一篇很酷的博客，讲如何追踪旧金山与布宜诺斯艾利斯的船舶。他演示了怎么把数据从 AisStream 的 WebSockets API 灌进 ClickHouse，然后用 Grafana 做了一组可视化。

[阅读这篇博客](https://cduser.com/tracking-vessels-using-python-clickhouse-grafana)

## ClickHouse MergeTree 引擎 {#clickhouse-mergetree-engine}

![mergetree.png](https://clickhouse.com/uploads/mergetree_67dfbe2252.png)

Tôi là Duyệt 开始写一系列关于在 Kubernetes 中使用 ClickHouse 的博客。最近一篇探讨了默认的 MergeTree 表引擎：他解释了数据写入使用该引擎的表时发生了什么，接着讲怎么用它，包括插入数据、支持的数据类型与列修饰符。

[阅读这篇博客](https://blog.duyet.net/2024/05/clickhouse-mergetree.html)

## 优化 ClickHouse：在 highlight.io 奏效的战术 {#optimizing-clickhouse-highlight-io}

![cpu-wait.png](https://clickhouse.com/uploads/cpu_wait_75875ad6b1.png)

highlight.io 是一个开源的全栈监控平台，每月摄入 100 TB 观测数据，其中很大一部分进入 ClickHouse。其 CTO Vadim Korolik 撰文分享了他们降低 ClickHouse CPU 负载的调优经验。

[阅读这篇博客](https://www.highlight.io/blog/lw5-clickhouse-performance-optimization)

## ClickHouse Cloud 更新：2024 年 7 月 {#clickhouse-cloud-updates}

![cloud-highlights.png](https://clickhouse.com/uploads/cloud_highlights_6d571c03a7.png)

你知道吗，我们每两周发布一次 ClickHouse Cloud 变更日志？在最新一期里，我们宣布 ClickHouse Cloud 已在 Microsoft Azure 上可用，并推出了新的 Query Logs Insights 界面，让排查查询更容易。指标用的 Prometheus 端点目前处于 Private Preview。

[查看变更日志](https://clickhouse.com/docs/en/whats-new/cloud)

## 视频角：导入模式 {#video-corner-import-patterns}

Mark Needham 录制了几条视频，演示 ClickHouse 的导入模式：

- [从其他列派生列](https://clickhouse.com/videos/derive-columns-other-columns)演示了 `DEFAULT`、`ALIAS` 与 `MATERIALIZED` 三种列修饰符的用法。
- 接着我们了解 [EPHEMERAL 列修饰符](https://clickhouse.com/videos/ephemeral-column-modifier)：当我们不想真的存储某一列，而是让它被其他列修饰符引用时，就用它。
- 最后我们用 [Null 表引擎](https://clickhouse.com/videos/null-table-engine)把进来的数据按过滤条件路由到不同的目标表。

## 本月最佳帖子 {#post-of-the-month}

本月我们最喜欢的帖子来自 [anhtho](https://x.com/byAnhtho/status/1807761150001688797)，他用 ClickHouse 分析计费数据。

[阅读这条帖子](https://x.com/byAnhtho/status/1807761150001688797)

![tweet-1807761150001688797-july224.png](https://clickhouse.com/uploads/tweet_1807761150001688797_july224_a22d88887a.png)

## 总结

- **24.6 的核心变化是写入路径**：最优表排序把「键内再排序一次」做成了建表选项，用一点写入算力换压缩率与读取效率；它不改变 `ORDER BY` 的裁剪语义，两者是叠加关系而不是替代关系。
- **chDB 的定位值得留意**：它把 ClickHouse 做成进程内嵌库，能直接查 Pandas DataFrame，意味着数据科学工作流里可以少一次「导出成 Parquet 再导入」的搬运。
- **本月的外部阅读**里，highlight.io 那篇最接近生产实践——100 TB/月、CPU 打满，它讲的是在真实负载下怎么调，而不是基准测试。
- **Cloud 侧的两个方向**：多云落点（Azure）与可观测性自服务（Query Logs Insights、Prometheus 端点），后者是为了让用户不必开支持单就能定位慢查询。
- 通讯本身是入口而不是正文：`ORDER BY` 键内排序、列修饰符、`Null` 表引擎这些话题，值得顺着链接回到原始文档读细节。

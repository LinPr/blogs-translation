# 用 ClickHouse + Grafana 讲述开源 GitHub 活动的故事

> 原文标题：A Story of Open-source GitHub Activity using ClickHouse + Grafana
> 原文链接：https://clickhouse.com/blog/introduction-to-clickhouse-and-grafana-webinar
> 发布日期：2023-02-10

---

## 核心要点

- ClickHouse 与 Grafana 联合举办了一场网络研讨会，介绍[官方 ClickHouse Grafana 插件](https://grafana.com/grafana/plugins/grafana-clickhouse-datasource/)的历史、设计取舍与未来规划。
- 演示恰逢 Grafana 首次 Git 提交 **10 周年**，因此选的分析对象就是 Grafana 仓库本身。
- 数据来自两个公开源：[GH Archive](https://www.gharchive.org/)（2011 年至今、**55 亿+** 事件，含 PR / issue / star / fork / watch / comment）与 ClickHouse 自带的 `git-import` 工具生成的完整提交历史。
- GH Archive 数据集可以直接在 [play.clickhouse.com](https://sql.clickhouse.com?query_id=JAUTYJJXBOSATPJD9B624X) 免费查询，不必自己导入。
- 在 Grafana 里做 ClickHouse 可视化，关键在于注入 `$__timeFilter(time)` 与 `$__timeInterval(time)` 两个宏，让时间过滤和分桶自动生效。
- 成品仪表盘已发布在 [Grafana 官方目录](https://grafana.com/grafana/dashboards/18065)，复现步骤整理成了一份 [gist](https://gist.github.com/gingerwizard/1c03af6be54b56fe0f11871278555cfd)。

## 导读

GitHub 官方给每个仓库提供的分析页面叫 Pulse，颗粒度粗、时间窗口短，想认真看一个项目的演进基本不够用。这场与 Grafana 的联合研讨会顺手做了个替代品：用 GH Archive 的事件流加 git 提交历史两份公开数据，在 Grafana 里复现 Grafana 仓库自己的十年。文章交代了数据从哪来、可视化怎么搭、最终看出了什么（Torkel 十年后仍是核心 committer、社区成员先 star Grafana 再 star ClickHouse 等），最后附上了现场投票选出的功能优先级。如果你正好要在 Grafana 里连 ClickHouse 做时间序列分析，文末那两个宏的用法是最直接可抄的部分。

---

我们最近与 Grafana 的朋友们[举办了一场网络研讨会](https://www.youtube.com/watch?v=fXC6vzNc7g0)，介绍[官方 ClickHouse Grafana 插件](https://grafana.com/grafana/plugins/grafana-clickhouse-datasource/)。在这场研讨会上，我们讲了插件的历史、设计取舍背后的原因，以及未来的计划。

不过，和任何一场像样的研讨会一样，我们也想现场演示这项技术本身。巧合的是，我们办这场研讨会的时间，正好距离 Grafana 的第一次 Git 提交整整 10 年。再加上我们近来对 GitHub 有限的分析能力有些不满，于是决定拿 Grafana 仓库做一次分析。

在这篇博客里，我们回顾一下发现，也希望给读者提供在自己项目上复现同样工作的工具。

## 不满的来源

每次看一个新的 GitHub 项目，作为工程师，我们常常会打开 GitHub 的分析页面——官方名称叫 Pulse。这时我们的不满通常就开始了：我们看到的是一些相当不给力的分析。

![github_analytics_1.png](https://clickhouse.com/uploads/github_analytics_1_c6ebb0cf85.png)
![github_analytics_2.png](https://clickhouse.com/uploads/github_analytics_2_a148685719.png)

考虑到这个日子的重要性——距第一次提交已经 10 年——我们决定看看能不能做得更好。还有什么工具比世界上领先的开源 OLAP 数据库和数据可视化工具更合适呢？

## 找到数据

任何好的分析都需要好数据。幸运的是，我们需要的数据要么是公开的，要么可以自己生成。

GitHub 通过一个出色的项目 [GH Archive](https://www.gharchive.org/) 发布了所有公开仓库的完整事件历史。对 ClickHouse 来说这是个相当小的数据集，我们已经[详尽记录过如何加载和分析它](https://ghe.clickhouse.tech/#how-this-dataset-is-created)。它包含自 2011 年初以来 GitHub 上每个仓库的所有 pull request、issue、star、fork、watch 和评论，事件总数超过 55 亿，为我们的分析提供了一个极好的「背景」数据集。注意这个数据集也可以在 [play.clickhouse.com](https://sql.clickhouse.com?query_id=JAUTYJJXBOSATPJD9B624X) 上免费查询。或者，你也可以自己[把它加载](https://ghe.clickhouse.tech/#download-the-dataset)进 ClickHouse。

上面这个数据集给了我们 GitHub 项目的概览，但它不提供提交历史。诚然，那会是一个大得多的数据集。不过，使用 ClickHouse 附带的 [git-import](https://clickhouse.com/docs/en/getting-started/example-datasets/github#generating-the-data) 工具，我们可以用一条命令轻松生成一个仓库的完整提交历史。它会产出三个粒度递进的文件：每个提交一行的文件、每次文件变更一行的文件，以及逐行的变更历史。我们之前已经用同一个工具分析过自己的 ClickHouse 仓库，并把步骤记录在[这里](https://clickhouse.com/docs/en/getting-started/example-datasets/github#downloading-and-inserting-the-data)。

我们在演示中用到的所有数据集都是公开的，可以下载或生成，同时我们也整理了一份[简单的说明](https://gist.github.com/gingerwizard/1c03af6be54b56fe0f11871278555cfd)，让复现这个演示稍微容易一点。我们的仪表盘也已发布在 [Grafana 公共目录](https://grafana.com/grafana/dashboards/18065)中。

## 构建可视化

有了这两个数据集，构建可视化就变得直接了。我们最终的仪表盘目标是同时用上两个数据集，而可能的问题清单已经记录在[这里](https://ghe.clickhouse.tech/#let-s-play-with-the-data)和[这里](https://clickhouse.com/docs/en/getting-started/example-datasets/github#queries)。剩下要做的，就是挑出我们感兴趣的那些问题，然后用合适的 Grafana 语法确保时间过滤被遵守，再选择可视化形式。本着开源精神，我们也探索了一些 Grafana 的社区可视化，例如 [Treemap](https://grafana.com/grafana/plugins/marcusolsson-treemap-panel/) 和 [Word Cloud](https://grafana.com/grafana/plugins/magnesium-wordcloud-panel/) 插件。举例来说，要把「随时间变化的提交者」可视化，我们只需要注入 `$__timeFilter(time)` 和 `$__timeInterval(time)` 两个变量，以确保时间过滤生效、分桶大小合适。想了解它们具体怎么工作，可以看研讨会录像，或者看[这里](https://github.com/grafana/clickhouse-datasource#macros)。

![grafana_heatmap.png](https://clickhouse.com/uploads/grafana_heatmap_5fb5bda626.png)

```sql
SELECT $__timeInterval(time) as time, author, count(*) as ` ` FROM commits WHERE $__timeFilter(time) AND author IN (
    SELECT author
    FROM commits WHERE author NOT LIKE '%renovate[bot]%' AND $__timeFilter(time)
    GROUP BY author
    ORDER BY count() DESC
    LIMIT 15
) GROUP BY author, time ORDER BY time, author ASC, time DESC LIMIT 10000
```

> 💡 **译注**：`$__timeFilter(time)` 会被 Grafana 展开成 `time >= toDateTime(...) AND time <= toDateTime(...)`，`$__timeInterval(time)` 展开成 `toStartOfInterval(time, INTERVAL ...)`，区间长度跟着仪表盘右上角选的时间范围自动变。这两个宏的意义在于让同一个面板在「最近 6 小时」和「最近 5 年」之间切换时都保持合理——不写它们，面板就只会在固定时间窗内正确，一改时间范围要么扫全表、要么桶数爆炸。

## 最终结果

我们鼓励大家去看研讨会录像，不仅能学到一些在 Grafana 里构建 ClickHouse 驱动可视化的技巧，也能更好地体会 Grafana 这样一个成功的开源项目的历史。对我们来说，印象最深的是 Grafana 创始人 [Torkel](https://github.com/torkelo) 今天仍然像项目创立时那样是一位举足轻重的提交者。在头 5 年里，[Carl Bergquist](https://github.com/bergquist) 和 Torkel 花了相当一部分时间互相重写对方的代码，他们显然对今天这个蓬勃的社区产生了巨大影响。虽然每日提交数在稳步增长，但更明显的是每次提交所完成的工作量急剧增加。告警这类关键功能的加入、以及 Dockerfile 的提供，是迄今为止最受关注的问题。最后，我们很高兴看到有人同时给两个仓库提交代码，也注意到同时给两个仓库点 star 的社区成员（现已超过 6500 人）是先 star Grafana 的！希望你们同意，我们最终的仪表盘比 GitHub Pulse 稍微丰富一些。

![grafana-1.png](https://clickhouse.com/uploads/grafana_1_c609ddf5bc.png)

![grafana-2.png](https://clickhouse.com/uploads/grafana_2_46122611c0.png)

## 收集社区反馈

研讨会给了我们直接收集社区反馈的机会。因此在最后，我们问用户希望 ClickHouse Grafana 数据源接下来支持哪些功能。下面的结果对我们很有启发，你可以预期它们会影响我们的路线图——我们很快会在[公开仓库](https://github.com/grafana/clickhouse-datasource/issues)中发布。

![grafana_poll.png](https://clickhouse.com/uploads/grafana_poll_222766278a.png)

## 结语

本文总结了最近与 Grafana 合作的、关于 ClickHouse 官方 Grafana 插件的研讨会。感谢 Grafana 的朋友们承办，祝贺过去 10 年，我们看得很有兴致。

---

## 总结

- 这是一场**研讨会回顾**，不是新功能发布。真正的技术增量在演示部分：用两份公开数据（GH Archive 事件流 + `git-import` 生成的提交历史）在 Grafana 里复现一个项目的十年。
- **数据获取成本很低**：GH Archive 已经躺在 play.clickhouse.com 上可免费查；提交历史用 ClickHouse 自带的 `git-import` 一条命令就能从任意仓库生成，产出提交 / 文件变更 / 逐行三张表。
- **Grafana 侧的关键只有两个宏**：`$__timeFilter()` 负责把面板的时间范围变成 WHERE 条件，`$__timeInterval()` 负责按范围自动选分桶粒度。漏了任何一个，面板在时间范围变化时就会失准。
- **结论层面最有意思的两点**：Grafana 创始人 Torkel 十年后仍是主要 committer，说明项目没有发生「创始人退出、社区接手」的断档；而同时 star 两个仓库的 6500+ 人里，先 star 的是 Grafana——用户是先成为可视化用户，再往下走到数据库的。
- **适用边界**：GH Archive 只覆盖公开仓库的事件，不含私有仓库；`git-import` 也只对你能 clone 的仓库有效。想分析企业内部代码活动，这两条路都需要换数据源。

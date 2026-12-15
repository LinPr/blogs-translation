# GitTrends：GitHub 生态的「Google Trends」式视图

> 原文标题：GitTrends: A Google Trends style view of the GitHub ecosystem
> 原文链接：https://clickhouse.com/blog/gittrends
> 发布日期：2026-03-10
> 原文作者：Lionel Palacin

---

## 核心要点

- GitTrends 是一个开源演示应用，把约 **100 亿条** GitHub 事件（issues、pull requests、comments）变成可实时检索的趋势分析器，对标「技术圈的 Google Trends」，地址在 [gittrends.clickhouse.com](https://gittrends.clickhouse.com)。
- 关键设计是**不做数据预处理**：直接在原始文本列上建全文索引，查询时搜索并聚合，因此不会出现「预计算答案覆盖不到新问题」的情况。
- 让体验「瞬时」而不是「快」的原因是全文检索与聚合跑在**同一个引擎**里：单条查询一趟完成搜索 + 聚合，不需要跨系统 join、不需要搬运数据。
- 每条对比曲线背后都是真实 SQL，界面上点 SQL 按钮即可跳进 SQL Playground 里查看、修改、重跑；示例查询用 `hasAllTokens(body, 'clickhouse')` 配合多项 `SETTINGS`（`enable_full_text_index`、`query_plan_direct_read_from_text_index`、`enable_parallel_replicas` 等）。
- 应用内置了实时性能对比，可以同一条搜索在**全文索引 / bloom filter / 全表扫描**三种模式之间切换，直观看到索引在百亿级数据上买到了什么。
- 有一个必须知道的数据前提：GitHub 从 **2025 年 10 月**起修改了 Events API 的 payload，部分字段与早期数据不同，跨全历史的趋势检测会因此失真。

## 导读

GitHub 每天产生海量 issue、PR 和评论，这些事件串起来其实就是技术栈的兴衰史——但「把一百亿条原始文本变成能实时对比的曲线」并不好做，常规做法是预聚合，代价是你只能回答事先想到的问题。这篇文章介绍的 GitTrends 走了另一条路：数据原样入库，把成本压到查询期的一个倒排索引上。读完之后你能知道这套架构为什么能撑住百亿行、点击对比时背后跑的是哪条 SQL，以及为什么作者要把「全文索引 vs bloom filter vs 全表扫描」这个开关直接暴露给用户。

---

GitHub 持续产出大量 issue、pull request 和评论。它们被称为 GitHub 事件。随着时间积累，这数十亿条事件完整记录了技术的生命周期：框架、库和工具如何兴起又如何退潮。但要从这股庞大的数据流中提炼出一个实时趋势分析器，并不容易。

**GitTrends** 让它成为可能。这是一个新的开源演示应用，工作方式类似**专为技术世界打造的 Google Trends**，让你能在**超过 100 亿条 GitHub 事件**上实时搜索并对比任意话题、技术或关键字的趋势。

它现在已经上线：[https://gittrends.clickhouse.com](https://gittrends.clickhouse.com)

> GitTrends 是一个用于展示 ClickHouse 全文检索能力的公开演示。它功能完整，但可能缺少部分特性，或偶发 bug。

## 你可以怎么用 GitTrends

在 GitTrends 里输入一个搜索词，就能立刻看到它在**每一个** GitHub 仓库的 issue、pull request 和评论中被提到多少次。这能给你一个技术流行度的时间视图、推动讨论的仓库、最活跃讨论它的开发者，以及该词实际出现在哪些 issue 和 PR 里。

![gittrend-1.png](https://clickhouse.com/uploads/gittrend_1_f90a94c48d.png)

但 GitTrends 真正有意思的地方，是从你开始做对比的时候。

### 对比技术采用度

搜索并对比任意关键字的提及趋势，用法和 Google Trends 完全一样，但建立在全世界最相关的开源技术数据源上。对比 `ClickHouse vs Druid`，看两个分析型数据库的势头如何此消彼长；或者追踪 `Claude vs OpenAI`，从真实开发者对话里观察 AI 格局的迁移。

![gittrends-21.png](https://clickhouse.com/uploads/gittrends_21_d1284e2bdc.png)

### 识别生态归属

找出围绕任意话题推动讨论的头部仓库。ClickHouse 主要是在自己的生态里被讨论，还是在向数据工程和可观测性项目渗透？OpenAI 是被大量不同类型仓库提及，而 Claude 只集中在少数几个？

知道一项技术「住在哪里」，和知道它「有多流行」同样有价值。

![gittrends-31.png](https://clickhouse.com/uploads/gittrends_31_cca45cbdc2.png)

### 下钻到源头

从高层趋势下沉到它背后的真实对话。选中任意仓库，探索它底层的活跃情况：最活跃的贡献者，以及推动这一趋势、被提及最多的 issue 和 PR。

![gittrends-41.png](https://clickhouse.com/uploads/gittrends_41_81773597ae.png)

## 规模化全文检索

GitTrends 围绕一个简单的想法构建：在接近 100 亿条 GitHub 事件上、**不做任何数据转换**地实时搜索任意词。它不查询预先算好的答案，而是给原始文本建索引，在查询时直接搜。这正是 ClickHouse 最近发布的[全文检索新特性](https://clickhouse.com/blog/full-text-search-ga-release)背后的全部承诺：只要[在文本列上建一个文本索引](https://clickhouse.com/docs/engines/table-engines/mergetree-family/textindexes)，就能用全文检索。

让 ClickHouse 在这里格外强大的原因是：全文检索和聚合跑在同一个引擎里。一条查询就能一趟完成原始文本搜索和结果聚合，不需要跨系统 join、不需要搬运数据、没有额外延迟惩罚。正是这种组合让体验感觉是**瞬时**的，而不只是「快」。

GitHub 事件数据集——接近 100 亿行 issue、pull request 和评论——是一次有意的压力测试。GitTrends 在这全部数据上依然能给出快速搜索。

为了突出新全文检索索引的性能，GitTrends 内置了一个实时查询性能对比。对任意搜索，你都可以在使用全文检索、bloom filter 和全表扫描之间切换，实时看差异如何展开。

这是「在对的索引上，规模化能买到什么」最清晰的演示。

> 💡 **译注**：为什么「全文检索 + 聚合在同一引擎」比「检索很快」更重要？因为趋势分析的本质是**先筛后聚合**：在百亿行里筛出提到某个词的几十万行，然后按天 `GROUP BY`。如果索引在 Elasticsearch、聚合在 ClickHouse，那么每一步筛选都要把命中的行 ID 或整行搬到另一个系统——几十万行的搬运延迟足以把「瞬时」变成「几秒」，而且两次查询之间数据还可能变。放在同一个引擎里，索引直接产出「读哪些 granule」的决策，聚合在同一趟流水线里完成，中间结果永远不出内存。这才是 GitTrends 敢把三条查询并排对比的前提。

{{< figure src="/images/posts/clickhouse/blog-0501-gittrends/01-flow.svg" caption="GitTrends 的查询链路：事件原样写入 MergeTree，倒排索引直接建在 body 文本列上，搜索与聚合同引擎单趟完成——所以没有跨系统 join 和预计算这道中间层。" >}}

## 看看内部实现

GitTrends 完全开放，每一层都可以拿来研究。

### 数据是怎么摄入的？

我们已经摄入 GitHub 事件数据集有一段时间了，并在 SQL Playground 里开放出来，任何人都能用 SQL 探索。我们还在这个[页面](https://clickhouse.com/demos/explore-github-with-clickhouse-powered-real-time-analytics)记录了几个示例查询和分析。

把数据加载进 ClickHouse 所用的摄入脚本在[这里](https://github.com/ClickHouse/sql.clickhouse.com/blob/main/load_scripts/github_events/ingest.sh)。

注意，GitHub 从 2025 年 10 月起修改了 Events API 的 payload。结果是某些字段与早期数据不同，这会影响分析，并让跨完整历史的趋势检测变得不那么准确。更多细节见 GitHub 的[变更日志](https://github.blog/changelog/2025-08-08-upcoming-changes-to-github-events-api-payloads/)。

### 每张图表背后跑的是哪条 SQL？

GitTrends 里的每张图表背后都是一条真实查询。点任意图表上的 SQL 按钮，就能在 SQL Playground 里打开它，在那里你可以查看、修改并自己运行。

```sql
SELECT
  toStartOfDay(created_at) AS bucket,
  count() AS count
FROM github.github_events
WHERE
  event_type IN ('IssueCommentEvent','IssuesEvent','PullRequestEvent','PullRequestReviewCommentEvent','PullRequestReviewEvent')
  AND hasAllTokens(body, 'clickhouse')
  AND created_at >= (now() - toIntervalMonth(1))
  AND 1=1
GROUP BY bucket
ORDER BY bucket ASC
SETTINGS
    enable_parallel_replicas = 1,
    enable_full_text_index = 1,
    use_skip_indexes = 1,
    query_plan_direct_read_from_text_index = 1,
    use_skip_indexes_on_data_read = 1
```

每一种搜索类型——全文检索、bloom filter 和全表扫描——都有自己的查询，所以你可以精确看到底层改了什么。

### 应用是怎么构建的？

想本地跑 GitTrends，或者把这套做法套用到你自己的数据集？

这个演示应用的大部分是用 Claude Code 开发的。完整源码和逐步部署说明在 [GitHub](https://github.com/ClickHouse/gitTrends) 上。

去 <https://gittrends.clickhouse.com> 试试这个演示，并[把任何反馈](https://github.com/ClickHouse/gitTrends/issues/new)告诉我们。

---

## 总结

- **「不预处理」是有意的架构选择，不是偷懒**。Google Trends 式的产品如果预聚合，就只能回答事先列举好的词；GitTrends 把成本移到了查询期的倒排索引上，换来「任意词都能即时回答」。代价是必须有一个足够便宜的索引，这正是全文检索 GA 要证明的事。
- **`hasAllTokens(body, 'clickhouse')` 是这套玩法的语法核心**：它直接在原始 `body` 列上判断「是否同时含全部 token」，不需要事先把文本拆字段、建宽表、写 ETL。注释里的 `AND 1=1` 是演示应用留给用户拼接额外条件的位置。
- **`SETTINGS` 里那五个开关才是性能的来源**，尤其 `query_plan_direct_read_from_text_index`（让查询计划直接读文本索引取行）和 `use_skip_indexes_on_data_read`（在读取阶段就消掉 granule）。没有这组设置，同一条 SQL 会退化成全表扫描——这也是应用把「三种模式」做成可切换开关的价值：让用户亲手验证这一点。
- **数据本身有一个已知断层**：GitHub 2025 年 10 月的 Events API payload 变更让字段语义前后不一致。任何跨 2025 年 10 月的趋势对比都要打折扣，这不是查询能修的问题，只能靠产品层面标注。
- **约 100 亿行是刻意选的量级**。作者明确说这是「有意的压力测试」——演示应用选择最难看的数字而不是最好看的数字，这一点比它跑了多少 QPS 更值得注意。

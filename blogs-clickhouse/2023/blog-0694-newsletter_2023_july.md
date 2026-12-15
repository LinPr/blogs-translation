# ClickHouse 2023 年 7 月通讯：把数据看透

> 原文标题：ClickHouse Newsletter July 2023: Seeing Clearly
> 原文链接：https://clickhouse.com/blog/newsletter_2023_july
> 发布日期：2023-08-09
> 原文作者：ClickHouse

---

## 核心要点

- **v23.6 版本**包含 **10 项新功能、12 项性能优化、31 个 bug 修复**，重头戏是「利用数据自身的排序规律」——即使某列不在 `ORDER BY` 键里，只要它在大多数情况下单调递增，查询也能借此加速。
- **MongoDB 支持推进到 6.x**：Mongo v5.1 引入的协议变更让原有的表函数集成失效，本次更新补齐了对最新 v6 的兼容。
- **`transform` 函数扩展到全部数据类型**，此前只支持数字、日期和字符串；现在可以把任意列映射成另一种类型。
- 本月查询挑战用 **`windowFunnel`** 做 GitHub 事件的行为漏斗：在 **30 天**窗口内 fork 了 ClickHouse 仓库的用户里约有 **17%** 后续提了 PR；同样是这份数据，漏斗内部两步人数是 **5234** 与 **1115**，相除约 **21%**，差异来自分母口径（原文用前者）。
- 在「fork 数 > 5k 且 star 数 > 25k」的仓库里，ClickHouse 的 fork→PR 转化率（**0.176**）排在第 **22** 位（共 25 个），榜首 `firstcontributions/first-contributions` 高达 **0.711**。
- 该全量对比查询扫描了 **5.5418 亿行 / 1.87 GB**，耗时 **2.970 秒**（约 1.87 亿行/秒）。

## 导读

这是 ClickHouse 2023 年 7 月的月度通讯，结构是老三样——版本更新、本月查询、阅读与活动清单，但每一项都有具体内容可挖。版本部分真正的主题是「让 ClickHouse 更多地利用数据本身的物理性质」：排序规律、Mongo 协议兼容、`transform` 的类型泛化，三件事指向同一个方向。本月查询用 `windowFunnel` 回答一个业务上很常见、SQL 上很啰嗦的问题：用户在某个环节之后还会不会继续往前走。读完你能拿到 `windowFunnel` 的完整写法，以及一个提醒——漏斗分析里「按用户分组」和「按仓库分组」的差别，会让结果天差地别。

---

欢迎阅读 7 月 ClickHouse 通讯。夏天终于来了（对半个世界而言），但我们的节奏一点没慢下来。本期通讯除了带来最新版本的更新、有趣的链接和即将举行的活动，还带来了一条真正让人兴奋的「本月查询」！

顺便说一句，如果你是在我们的网站上读到这篇的，你知道每月通讯也可以直接投递到你的邮箱吗？在[这里](https://discover.clickhouse.com/newsletter.html?utm_medium=email&utm_source=clickhouse&utm_campaign=newsletter)订阅。

如果你希望继续收到这些更新，请[点击这里](https://discover.clickhouse.com/newsletter.html?utm_medium=email&utm_source=clickhouse&utm_campaign=newsletter)确认你的邮件偏好。

## ClickHouse v23.6

- 10 项新功能。
- 12 项性能优化。
- 31 个 bug 修复。

你可以通过 [v23.6 发布会的录像（YouTube）](https://www.youtube.com/watch?v=cuf_hYn7dqU)详细了解所有功能；如果感兴趣，别忘了报名 [23.7 的线上发布会](https://clickhouse.com/company/events/v23-7-community-release-call?utm_medium=email&utm_source=clickhouse&utm_campaign=202307-newsletter)（欢迎提问）。

特别欢迎 23.6 的所有新贡献者！ClickHouse 的流行很大程度上归功于社区的付出，看到社区不断壮大，我们总是心怀敬畏。

如果你在下面这份名单里看到自己的名字，请联系我们……当然，我们也会在 Twitter 等地方找到你。

    Chang Chen, Dmitry Kardymon, Hongbin Ma, Julian Maicher, Thomas Panetti, YalalovSM, kevinyhzou, tpanetti, 郭小龙

### 对「近乎有序」的数据排序

[观看这个功能的介绍！](https://www.youtube.com/watch?v=cuf_hYn7dqU&t=33m55s)

ClickHouse 热爱有序数据。作为一个列式数据库，写入时对数据排序是查询性能的基础，也是用户创建表、需要指定 `ORDER BY` 子句时最早接触到的概念之一。在 23.6 中，ClickHouse 会主动利用数据里天然的排序规律来提升查询性能。这尤其适用于这样一种情况：某一列在大多数情况下已知是单调递增的，但它并不在排序键里。

> 💡 **译注**：为什么这件事重要？`MergeTree` 的稀疏索引只对排序键前缀有效，非排序键的列只能靠扫描。但真实数据往往自带局部有序性——比如自增 ID、时间戳、日志序号。识别出这种「几乎单调」的规律后，优化器可以跳过明显不可能命中的 granule，把全表扫描变成部分扫描。代价是它只是启发式收益，不保证每张表都能吃到。

### 支持 Mongo 6.x

[观看这个功能的介绍！](https://www.youtube.com/watch?v=cuf_hYn7dqU&t=25m00s)

如果说有哪一个数据存储在现代 Web 应用技术栈里几乎无处不在，那就是 MongoDB。MongoDB 是一个面向文档的数据库，用于存储和检索类似 JSON 的数据。ClickHouse 通过表函数支持 MongoDB 已有一段时间，但 Mongo v5.1 引入了协议变更，导致这项集成需要同步更新。现在我们很高兴地宣布，已支持到最新的 v6。

### transform 函数

[观看这个功能的介绍！](https://www.youtube.com/watch?v=cuf_hYn7dqU&t=06m56s)

数据处理中一个常见问题是需要做值映射——通常是把编码映射成有意义的内容。这个任务最适合用 SQL 的 transform 函数完成。ClickHouse 支持该函数处理数字、日期和字符串已有一段时间。在 23.6 中，我们让这个函数支持了所有数据类型，现在可以用 transform 把列转换成其他类型。

## 本月查询 —— windowFunnel

有数据库经验的 ClickHouse 新用户常常会惊讶于它支持的分析函数数量——远超标准 ANSI SQL 的范围。这些函数专门为「让某些查询写起来更简单、跑起来更快」而设计。

其中一个不太为人所知、但为许多企业常见问题而生的函数是 windowFunnel。本月的「本月查询」我们就来探索如何用它完成用户行为漏斗分析，同时借这个机会更深入地了解我们自己的贡献者。

windowFunnel 函数可以在一个滑动时间窗口内对事件序列计数。更具体地说，用户可以指定一个期望的事件序列，以及这些事件允许发生的时间跨度。函数会返回链中每个子序列实际发生的最大事件数。

这个函数的名字已经点明了它的用途：漏斗分析。简要地说，就是统计用户先后执行的一系列事件。通过统计有多少独立用户顺序走到了每一个事件，可以算出每一步的转化率，从而让业务方把问题定位到具体阶段。这是电商领域的常见问题——企业想知道用户在完成购买所需的各个步骤中是如何「流失」的。

虽然这个问题也[可以用经典 SQL 解决](https://medium.com/cube-dev/sql-queries-for-funnel-analysis-35d5e456371d)，但这个例子展示了 ClickHouse 函数能把查询简化到什么程度。

作为示例，我们使用流行的 GitHub Events 数据集。这个数据集在我们的文档里有介绍，记录了 GitHub 自 2011 年以来的所有事件，包括用户给仓库加 star、创建 fork、提交 PR 和发表评论。这份事件数据天然适合做漏斗分析。在我们的例子里，我们很好奇：fork 了 ClickHouse 仓库的用户中，有多大比例会在 30 天内提交 PR？这个行为与其他热门开源项目相比如何？

本次查询的事件序列只包含两种事件类型：`ForkEvent` 之后跟着 `PullRequestEvent`。这些事件必须由同一个用户在 ClickHouse 仓库上、在 30 天周期内发生。

为了让查询更高效，我们先找出 fork 过 ClickHouse 仓库的用户：

```
SELECT DISTINCT actor_login AS logins FROM github_events
WHERE ((repo_name = 'ClickHouse/ClickHouse') OR (repo_name = 'yandex/ClickHouse')) AND (event_type = 'ForkEvent'))
```

windowFunnel 函数的完整参数以及它使用的算法可以在我们的文档里查到。概括来说，我们需要指定允许的时间周期和事件序列：

```
windowFunnel(2592000)(created_at, event_type = 'ForkEvent', event_type = 'PullRequestEvent')
```

把分析范围限制在 fork 过该仓库的用户上，我们的查询是：

```sql
WITH logins AS
	(
    	SELECT DISTINCT actor_login AS logins
    	FROM github_events
    	WHERE (repo_name IN ['yandex/ClickHouse', 'ClickHouse/ClickHouse']) AND (event_type = 'ForkEvent')
	)
SELECT
	actor_login,
	windowFunnel(2592000)(created_at, event_type = 'ForkEvent', event_type = 'PullRequestEvent') AS step
FROM github_events
WHERE (repo_name IN ['yandex/ClickHouse', 'ClickHouse/ClickHouse']) AND (actor_login IN (logins)) AND (event_type IN ['ForkEvent', 'PullRequestEvent'])
GROUP BY actor_login
LIMIT 10

┌─actor_login──────┬─step─┐
│ AntiTopQuark     │    1 │
│ AndreyTokmakov   │    2 │
│ aig              │    1 │
│ maks-buren630501 │    2 │
│ qwe4815124       │    1 │
│ amdfansheng      │    1 │
│ lenovore         │    1 │
│ calipeng         │    1 │
│ xiaohan2013      │    1 │
│ fjteam           │    1 │
└──────────────────┴──────┘

10 rows in set. Elapsed: 0.095 sec. Processed 812.09 thousand rows, 6.30 MB (8.54 million rows/s., 66.20 MB/s.)
```

它返回每个用户在我们的链条中走到了第几步，1 表示只做了 fork，2 表示 fork 之后在 30 天内提了 PR。最后，我们需要在这些用户之上做聚合，算出走到每一步的总人数：

```sql
WITH logins AS
	(
    	SELECT DISTINCT actor_login AS logins
    	FROM github_events
    	WHERE (repo_name IN ['yandex/ClickHouse', 'ClickHouse/ClickHouse']) AND (event_type = 'ForkEvent')
	)
SELECT
	step,
	count()
FROM
(
	SELECT
    	actor_login,
    	windowFunnel(2592000)(created_at, event_type = 'ForkEvent', event_type = 'PullRequestEvent') AS step
	FROM github_events
	WHERE (repo_name IN ['yandex/ClickHouse', 'ClickHouse/ClickHouse']) AND (actor_login IN (logins)) AND (event_type IN ['ForkEvent', 'PullRequestEvent'])
	GROUP BY actor_login
)
GROUP BY step
ORDER BY step ASC

┌─step─┬─count()─┐
│    1 │    5234 │
│    2 │    1115 │
└──────┴─────────┘

2 rows in set. Elapsed: 0.108 sec. Processed 812.09 thousand rows, 6.30 MB (7.49 million rows/s., 58.03 MB/s.)
```

所以大约 **17%** fork 了 ClickHouse 仓库的用户会继续在 30 天内创建 PR（上表两步的人数是 5234 与 1115，直接相除约 21%；原文给的 17% 与后面按仓库统计出的 0.176 同源，分母口径不同，见下文译注）。这个数字看起来挺鼓舞人，但我们很好奇它与其他同等热度的项目相比如何。我们把「热门」定义为 star 超过 25k 且 fork 超过 5k（是的，门槛很高），并对所有满足条件的项目计算这个比值。注意这里需要**按用户和仓库分组**，避免把「fork 了 A 仓库、又在 30 天内给 B 仓库提 PR」的用户算进去。这个计算相当昂贵，但依然几秒内完成：

```sql
WITH repos AS
	(
    	SELECT if(repo_name = 'yandex/ClickHouse', 'ClickHouse/ClickHouse', repo_name) AS repo_name
    	FROM github_events
    	WHERE event_type IN ['ForkEvent', 'WatchEvent']
    	GROUP BY repo_name
    	HAVING (countIf(event_type = 'ForkEvent') > 5000) AND (countIf(event_type = 'WatchEvent') > 25000)
	)
SELECT
	rowNumberInAllBlocks() AS position,
	repo,
	round(countIf(step = 2) / count(), 3) AS ratio
FROM
(
	SELECT
    	repo,
    	windowFunnel(2592000)(created_at, event_type = 'ForkEvent', event_type = 'PullRequestEvent') AS step
	FROM github_events
	WHERE ((repo_name IN (repos)) OR (repo_name = 'yandex/ClickHouse')) AND (event_type IN ['ForkEvent', 'PullRequestEvent'])
	GROUP BY
    	actor_login,
    	if(repo_name = 'yandex/ClickHouse', 'ClickHouse/ClickHouse', repo_name) AS repo
	HAVING step > 0 //ignore users who can raise a PR without forking
)
GROUP BY repo
ORDER BY ratio DESC
LIMIT 25

┌─position─┬─repo───────────────────────────────────┬─ratio─┐
│        0 │ firstcontributions/first-contributions │ 0.711 │
│        1 │ tldr-pages/tldr                        │ 0.458 │
│        2 │ DefinitelyTyped/DefinitelyTyped        │ 0.451 │
│        3 │ laravel/framework                      │ 0.373 │
│        4 │ gatsbyjs/gatsby                        │ 0.298 │
│        5 │ rust-lang/rust                         │ 0.275 │
│        6 │ sequelize/sequelize                    │ 0.268 │
│        7 │ symfony/symfony                        │  0.26 │
│        8 │ ansible/ansible                        │ 0.231 │
│        9 │ JuliaLang/julia                        │ 0.215 │
│       10 │ facebook/jest                          │  0.21 │
│       11 │ hashicorp/terraform                    │ 0.202 │
│       12 │ home-assistant/home-assistant          │ 0.199 │
│       13 │ ripienaar/free-for-dev                 │ 0.193 │
│       14 │ fastlane/fastlane                      │ 0.191 │
│       15 │ freeCodeCamp/freeCodeCamp              │  0.19 │
│       16 │ hwchase17/langchain                    │ 0.186 │
│       17 │ neovim/neovim                          │ 0.185 │
│       18 │ serverless/serverless                  │ 0.182 │
│       19 │ vuejs/awesome-vue                      │ 0.181 │
│       20 │ kubernetes/minikube                    │ 0.177 │
│       21 │ sveltejs/svelte                        │ 0.176 │
│       22 │ ClickHouse/ClickHouse                  │ 0.176 │
│       23 │ go-gitea/gitea                         │ 0.175 │
│       24 │ avelino/awesome-go                     │ 0.174 │
└──────────┴────────────────────────────────────────┴───────┘

25 rows in set. Elapsed: 2.970 sec. Processed 554.18 million rows, 1.87 GB (186.58 million rows/s., 629.18 MB/s.)
```

也许所有基于 GitHub 的指标都难免沦为虚荣指标，但我们觉得排在第 22 位不算太差，也说明用户有健康的参与度。更重要的是，这让我们得以展示一个很酷的 ClickHouse 函数，希望它能让你的查询更简单！

> 💡 **译注**：这里有两套分母，别混用。表里 5234 / 1115 是「fork 过 ClickHouse 仓库的用户」这个子集内部的漏斗，相除得 21%；而 17%（以及后面排名表里的 0.176）来自全仓口径，分母是 `step > 0` 的所有用户，其中包含「没 fork 也直接提了 PR」的人。同一份数据、同一个 `windowFunnel`，只因 `WHERE` 与 `GROUP BY` 不同就给出两个数——这也是为什么漏斗报表一定要在标题里写清分母。此外，漏斗查询里最容易错的地方不是函数写法，而是分组粒度。前两段按 `actor_login` 分组，问的是「这个人 fork 之后有没有提 PR」；最后一段必须加 `repo` 一起分组，否则会把「fork 了 A、又给 B 提 PR」的用户误判为完成转化。`HAVING step > 0` 那行注释也在提醒同一件事：仓库允许「没 fork 就直接提 PR」，这类用户不进漏斗分母。

## 有趣的链接

你可能错过的一些我们喜欢的读物：

1. **[Monitorama PDX 2023 - How to Scale Observability Without Bankrupting the Company - David Gildeh, Netflix](https://vimeo.com/843994807)** —— 来自演讲简介：「每家公司都在为控制可观测性成本而挣扎，因为需要实时采集、存储和查询的数据量呈指数级增长！Netflix 在快速成长为拥有数亿全球客户的互联网规模公司过程中，不得不解决这个问题。」留意 ClickHouse 以及它在这套基础设施中的位置！！
2. **[在 ClickHouse 中处理时间序列数据](https://clickhouse.com/blog/working-with-time-series-data-and-functions-ClickHouse?utm_medium=email&utm_source=clickhouse&utm_campaign=202307-newsletter)** —— 许多数据集是按时间采集的，以便分析并发现有意义的趋势。当我们收集日志或业务事件时，每个数据点通常都带有一个时间。这篇博客基于我们日常见到的用户任务，提供处理时间序列数据的技巧和窍门。我们涵盖了查询与常见数据类型问题（比如如何处理 gauge），并探讨随着规模增长性能如何提升。
3. **[ClickHouse 与 PostgreSQL —— 数据天堂里的天作之合](https://clickhouse.com/blog/migrating-data-between-clickhouse-postgres?utm_medium=email&utm_source=clickhouse&utm_campaign=202307-newsletter)** —— PostgreSQL 和 ClickHouse 代表着开源数据库中的一流水平，各自以自身的长处和短板解决不同的用例。我们最近在 ClickHouse Cloud 中启用了 PostgreSQL（以及 MySQL）集成，正好借这个机会提醒用户这些强大的集成可以怎样与 ClickHouse 配合使用（系列第 1 部分）。
4. **[用 ClickHouse 做向量搜索](https://clickhouse.com/blog/vector-search-clickhouse-p1?utm_medium=email&utm_source=clickhouse&utm_campaign=202307-newsletter)** —— 过去一年里，大型语言模型（LLM）以及 ChatGPT 这类产品激发了全世界的想象力，也催生了一波建立在其之上的新功能。向量和向量搜索的概念是推荐、问答、图像/视频搜索等能力的核心。如果你错过了，这个系列在一个方便的地方涵盖了向量搜索的基础与 ClickHouse 实现。
5. **[纽约 Meetup 报告：Vantage 从 Redshift 和 Postgres 迁移到 ClickHouse 的历程](https://clickhouse.com/blog/nyc-meetup-report-vantages-journey-from-redshift-and-postgres-to-clickhouse?utm_medium=email&utm_source=clickhouse&utm_campaign=202307-newsletter)** —— 如果你错过了 Vantage 在我们最近纽约 meetup 上的精彩演讲录像，可以在 meetup 报告里读到全部内容。Vantage 分享了他们为何从 Redshift 和 Postgres 迁移到 ClickHouse，包括遇到的挑战、决策过程以及获得的收益。

## 即将举行的活动

请在日历上标记以下活动：

**ClickHouse v23.7 发布 Webinar** \
7 月 27 日（周四）@ 太平洋时间上午 9 点 / 中欧夏令时下午 6 点 \
在[这里](https://clickhouse.com/company/events/v23-7-community-release-call?utm_medium=email&utm_source=clickhouse&utm_campaign=202307-newsletter)报名。

**波士顿 Meetup** \
7 月 18 日（周二）@ 美东时间下午 6 点 \
在[这里](https://www.meetup.com/clickhouse-boston-user-group/events/293913596)报名。

**纽约 Meetup** \
7 月 19 日（周三）@ 美东时间下午 6 点 \
在[这里](https://www.meetup.com/clickhouse-new-york-user-group/events/293913441)报名。

**多伦多 Meetup** \
7 月 20 日（周四）@ 美东时间下午 6 点 \
在[这里](https://www.meetup.com/clickhouse-toronto-user-group/events/294183127)报名。

**新加坡 Meetup** \
7 月 27 日（周四）@ 新加坡时间下午 6 点 \
在[这里](https://www.meetup.com/clickhouse-singapore-meetup-group/events/294428050/)报名。

**ClickHouse 基础 - 免费培训** \
8 月 16 日（周三）@ 英国夏令时下午 1 点 / 中欧夏令时下午 2 点 \
在[这里](https://clickhouse.com/company/events/clickhouse-workshop?utm_medium=email&utm_source=clickhouse&utm_campaign=202307-newsletter)报名。

**ClickHouse Cloud 上手 - 免费培训** \
8 月 23 日（周三）@ 太平洋时间上午 8 点 / 美东时间上午 11 点 / 中欧夏令时下午 5 点 \
在[这里](https://clickhouse.com/company/events/clickhouse-onboarding-workshop?utm_medium=email&utm_source=clickhouse&utm_campaign=202307-newsletter)报名。

感谢阅读，我们下个月见。

ClickHouse 团队

## 总结

- **23.6 的主题是「利用数据自身的物理性质」**：识别非排序键列上的单调性来跳过数据块，属于零成本的优化——不需要改表结构，但也不保证命中，实际收益要看数据的实际排列方式。
- **`windowFunnel` 的语义要点在「滑动窗口 + 有序」**：`windowFunnel(2592000)` 表示整条链必须在 2592000 秒（30 天）内完成，返回的是走到第几步，而不是每一步的事件数；要算转化率必须再套一层按 `step` 的聚合。
- **漏斗分析的分组粒度决定结论对错**：最终对比必须按 `actor_login` + `repo` 双键分组，否则跨仓库的行为会被误计入同一链条。
- **GitHub 指标的解释要克制**：0.176 与榜首 0.711 的差距更多反映项目类型（`first-contributions` 就是教人提第一个 PR 的仓库），而不是项目本身的友好度。
- **Mongo 5.1 的协议变更是这类集成必须跟进的原因**：客户端侧的「能连上」不等于长期的兼容承诺，跨大版本的数据库协议变化会直接打断表函数。
- **`transform` 扩展到全部类型降低了脏数据清洗的成本**：值映射不再需要先 cast 到字符串或数字，少一层显式转换就少一类隐式失败。

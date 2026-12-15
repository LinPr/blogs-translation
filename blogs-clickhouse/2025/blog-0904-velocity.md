# 我做了个网站，用来追踪团队的活动

> 原文标题：I've created a website to track the team's activity
> 原文链接：https://clickhouse.com/blog/velocity
> 发布日期：2025-11-06
> 原文作者：Alexey Milovidov

---

## 核心要点

- 起点很小：本来只想做一份报表，促使管理者去看并处理 GitHub issue；结果做成了一个可以跨仓库、跨组织比较团队活动指标的网站——[velocity.clickhouse.com](https://velocity.clickhouse.com/)。
- 作者明确反对把「提交了多少行代码」「开了多少 PR」当作生产力指标：**提交数和 PR 数都不是公司的主要活动**，也反映不出具体某个人的工作量，这类数字最多只能当次要信号。
- 既然「自己团队的指标永远是错的」，那就把度量对象放开：任何人都可以拿任意 GitHub 仓库和组织来算、来比。文中给了 11 组对比链接，从 Rust vs. Zig 到 Supabase vs. Neon。
- 直接比较经常不可比：Spark、MongoDB 把 issue 放在 Jira，Linux kernel 两者都不用，LLVM 刚从 Phabricator、Bugzilla 迁到 GitHub，GCC 在 GitHub 上只有镜像，Chromium 根本不用 issue 和 PR。
- 实现就是一个**单页 HTML 应用直连 ClickHouse**，以只读用户执行 SQL，并配了 limits 和 quotas；数据模型与采集方式沿用 2020 年那篇文章的方案。
- 整个网站只花了**半个周末**。作者据此强调：用 ClickHouse 做分析型应用、数据探索工具和看板「是一种享受」。

## 导读

这是一篇很短的工程随笔，主角是 ClickHouse 创始人 Alexey Milovidov 顺手做的一个小工具。它有意思的地方不在技术栈——单页应用直连数据库，方案朴素得不能再朴素——而在于作者对「开发者生产力指标」这个议题的态度：他一边做这个排行榜，一边明确说这些数字不该被拿去优化。文章剩下的篇幅用来展示这个工具能看到什么：某个人什么时候开始、什么时候停止贡献，社区规模的分布，仓库活动的整体趋势；以及它看不出什么：用 Jira 的项目、不用 issue 的项目、刚迁移过的项目，都不能直接横向比。读完你会得到两个东西：一个可以直接用的 GitHub 活动对比工具，以及一份关于「指标能用到什么程度」的克制说明。

---

最初，我只想做一份报表，用来促使我们的管理者去看并处理 GitHub issue。但我贪心，所以最后它变成了一个网站——你可以在上面比较各个 GitHub 仓库里团队活动的多种指标。点[这里](https://velocity.clickhouse.com/)看。

[![网站截图](https://clickhouse.com/uploads/screenshot2_a81b9da275.png)](https://velocity.clickhouse.com/)

## 这是错的 {#this-is-wrong}

开发者生产力指标是个麻烦话题。我希望今天已经没人在比较提交的[代码行数](https://www.folklore.org/Negative_2000_Lines_Of_Code.html)了。不过，如果你去追踪提交数、拉取请求数这类东西，你犯的是同一个错误。提交和拉取请求都不是公司的主要活动，这两类条目的数量也都无法可靠反映某个具体个人的工作量。

出于好奇去看看这些指标、在大尺度上找找总体趋势，这没什么问题；但指标不该成为被优化的首要目标，它们只能作为次要信号。

[![对比视图](https://clickhouse.com/uploads/velocity2_ddda0afb69.png)](https://velocity.clickhouse.com/#org=ClickHouse&metric=all_activity&range=all&grouping=auto&alexey=0&everyone=0&compare=1&compareOrg=godotengine)

> 💡 **译注**：这个立场值得展开。作者不是说「指标没用」，而是说指标的**用途**被搞反了。当他本人的名字出现在榜单参数里（`alexey=0`）时，这个工具同时也是一面照向自己的镜子——一个能公开比较所有人的排行榜，如果被当作考核依据，会立刻退化成刷量的游戏（这正是代码行数指标在 1980 年代就被证伪的原因）。把它定位成「好奇心的入口」而非「绩效的尺子」，才让这个工具不至于自我毁灭。

## 不过它仍然有意义 {#it-makes-sense-anyway}

你自己团队的指标永远是错的！所以我加了一个能力：可以计算并比较 GitHub 上任意仓库和组织。

例子：

- [Rust vs. Zig](https://velocity.clickhouse.com/#org=rust-lang&metric=all_activity&range=12&grouping=auto&alexey=0&everyone=0&compare=1&compareOrg=ziglang&deleted=jcs090218%2Clivetdsa%2Cormabr%2CSuperAuguste%2Ctheballtv%2CJJJEJEJEJEJE%2Cgreensm0ke%2Cshizfs%2Capuarwa%2Ctadirnaksam)
- [Polars vs. Datafusion](https://velocity.clickhouse.com/#org=pola-rs&metric=all_activity&range=12&grouping=auto&a[%E2%80%A6]yone=0&compare=1&compareOrg=apache%2Fdatafusion*%2C+apache%2Farrow-datafusion*)
- [Superset vs. Metabase](https://velocity.clickhouse.com/#org=apache%2Fsuperset%2C+apache%2Fincubator-superset%2C+airbnb%2Fsuperset&metric=all_activity&range=all&grouping=quarter&alexey=0&everyone=0&compare=1&compareOrg=metabase&deleted=github-automation-metabase)
- [Node vs. Deno](https://velocity.clickhouse.com/#org=nodejs%2C+joyent%2Fnode&metric=all_activity&range=12&grouping=auto&alexey=0&everyone=0&compare=1&compareOrg=denoland)
- [Node vs. Bun](https://velocity.clickhouse.com/#org=nodejs%2C+joyent%2Fnode&metric=all_activity&range=12&grouping=auto&alexey=0&everyone=0&compare=1&compareOrg=oven-sh)
- [SurrealDB vs ArangoDB](https://velocity.clickhouse.com/#org=surrealdb&metric=all_activity&range=12&grouping=auto&alexey=0&everyone=0&compare=1&compareOrg=arangodb)
- [Elasticsearch vs Opensearch](https://velocity.clickhouse.com/#org=elastic%2C+elasticsearch&metric=all_activity&range=12&grouping=auto&alexey=0&everyone=0&compare=1&compareOrg=opensearch-project%2C+opendistro-for-elasticsearch&deleted=github-automation-metabase%2Celasticmachine%2Ckibanamachine%2Ckibana-ci%2Celasticsearchmachine%2Capmmachine%2Cprodsecmachine)
- [Redis vs. Valkey](https://velocity.clickhouse.com/#org=valkey-io&metric=all_activity&range=6&grouping=auto&alexey=0&everyone=0&compare=1&compareOrg=antirez%2Fredis%2C+redis%2C+RedisLabs)
- [Tensorflow vs. PyTorch](https://velocity.clickhouse.com/#org=tensorflow&metric=all_activity&range=all&grouping=auto&alexey=0&everyone=0&compare=1&compareOrg=pytorch&deleted=pytorchmergebot%2Ctensorflowbutler%2Ctensorflow-jenkins)
- [QDrant vs. Weaviate](https://velocity.clickhouse.com/#org=qdrant&metric=all_activity&range=all&grouping=auto&alexey=0&everyone=0&compare=1&compareOrg=weaviate%2C+semi-technologies%2Fweaviate&deleted=pytorchmergebot%2Ctensorflowbutler%2Ctensorflow-jenkins)
- [Supabase vs. Neon](https://velocity.clickhouse.com/#org=supabase&metric=all_activity&range=all&grouping=auto&alexey=0&everyone=0&compare=1&compareOrg=neondatabase)

我们可以看到某些人是何时开始、何时停止向项目贡献的，社区规模的分布是怎样的，以及某个具体仓库的活动总体趋势如何。一个项目的热门程度，可以用 GitHub issue 的数量来估计（issue 指的是功能请求、bug 报告和提问）。

请记住，直接比较并不总是可行，还可能误导。举例来说，[Spark](https://velocity.clickhouse.com/#org=apache%2Fspark*%2C+apache%2Fincubator-spark&metric=all_activity&range=all&grouping=quarter&alexey=0&everyone=0&deleted=github-automation-metabase) 和 [MongoDB](https://velocity.clickhouse.com/#org=mongodb%2C+10gen%2C+10gen-labs&metric=all_activity&range=all&grouping=quarter&alexey=0&everyone=0&deleted=github-automation-metabase) 不用 GitHub issue，它们的用户得去 Jira 注册。[Linux kernel](https://kernel.org/) 既不用 issue 也不用 pull request。[LLVM](https://velocity.clickhouse.com/#org=llvm&metric=all_activity&range=12&grouping=auto&alexey=0&everyone=0&deleted=llvmbot%2Cllvm-ci) 最近刚从 Phabricator 和 Bugzilla 迁到 GitHub 的 pull request 和 issue，这让它的可访问性大大提升；而 [GCC](https://gcc.gnu.org/) 在 GitHub 上只是一个镜像。[Chromium](https://chromium.googlesource.com/chromium/src.git) 同样不用 issue 和 pull request。对于成熟的 open source 产品来说，用 GitHub 做 issue 追踪是个例外，而非常态。

## 实现 {#implementation}

这个网站实现为一个单页 HTML 应用，直接连接 ClickHouse 数据库。它以只读用户执行 SQL 查询，该用户配置了 limits 和 quotas。数据库设计和数据采集在[这篇 2020 年的文章](https://ghe.clickhouse.tech/)中有描述。

它在使用体验上有几个小巧的设计。

在仓库选择器里，你可以输入组织（如 `ClickHouse`）、单个仓库（如 `ClickHouse/ClickHouse`），或使用通配符（如 `apache/superset*`），也可以列出多项。它会基于对所有 GitHub 仓库的子串搜索给出建议，并按 star 数排序。

图表我们用的是[「地平线图」（horizon chart）](https://en.wikipedia.org/wiki/Horizon_chart)，这种类型能在狭窄空间里承载很高的信息密度。我们还用不同颜色高亮不同仓库上的活动，这样你就能看出，比如我什么时候在给 ClickHouse 贡献、什么时候在给 [ClickBench](https://benchmark.clickhouse.com/) 贡献。

在作者列表里，你可以点击任何一个人，在 ClickHouse SQL UI 里查看其全部活动列表；点击图表上某个数据点，就能下钻到对应时间段的事件。你也可以把任何作者从报表里移除，清理掉自动化或垃圾活动。

源代码在[这里](https://github.com/ClickHouse/velocity)。

[![提交记录](https://clickhouse.com/uploads/implementation_267d5599be.png)](https://github.com/ClickHouse/velocity/commits/master/)

> 💡 **译注**：这里值得注意的技术细节是「只读用户 + limits/quotas」。把数据库直接暴露给浏览器端应用，安全性靠的不是中间层，而是 ClickHouse 的用户权限与配额体系：只读意味着最坏情况也无法写入或删除，limits/quotas 则保证某个匿名访客不能用一个全表扫描把集群打满。这也解释了为什么这种「单页直连」架构在他的场景里成立——数据本身是公开的 GitHub 事件，不需要鉴权隔离，只需要资源隔离。

## 结果 {#results}

实现这个网站只花了半个周末，我至今仍对它如此简单感到惊讶。构建分析型应用、数据探索工具和看板——**用 ClickHouse 真是一种享受！** 没有其他数据库在易用性上能接近它。

---

## 总结

- **这个工具的价值在「看趋势」，不在「算绩效」。** 提交数、PR 数都不是公司的主要活动，作者自己就把它们定位成次要信号；把这类数字当优化目标，等于重犯「比较代码行数」的错误。
- **跨项目比较要先问口径。** Spark、MongoDB 用 Jira，Linux kernel 两者都不用，GCC 只是镜像，Chromium 不用 issue/PR，LLVM 刚迁移过——这些都会让「issue 数量约等于项目热度」这个推断失效。用之前先确认对方把工作流放在哪。
- **架构可以简单到有点不可思议。** 单页 HTML 直连 ClickHouse，只读用户 + limits/quotas 做安全与资源边界，不引入中间层。前提是数据本身公开、只需资源隔离而非身份隔离。
- **地平线图是这个场景的正确选择。** 在狭窄空间里塞进高信息密度的时间序列，并且能用颜色区分同一人在不同仓库上的活动，比常规折线图更适合这种「多实体长周期」的对比。
- **投入产出比本身就是结论。** 半个周末做完一个可用的数据探索工具，说明「分析型应用」的门槛主要不在工程，而在底层数据库能不能让你直接写 SQL。

# 我们如何用 Grafana GitHub 插件跟踪积压的 Pull Request

> 原文标题：How we use the Grafana GitHub plugin to track outstanding pull requests
> 原文链接：https://grafana.com/blog/how-we-use-the-grafana-github-plugin-to-track-outstanding-pull-requests/
> 发布日期：2020-09-22

---

## 核心要点

- GitHub 数据源发布首个版本，源码在 `github.com/grafana/github-datasource`，能力是注解、表格展示与变量联动三类。
- 同一套 Pull Requests 查询配 `Singlestat` 的 `Average` 得到 PR 平均打开时长（文中示例 6.7 周）；不填 Time Field 就完全不过滤时间。
- 加一个 `Reduce` → `Count` 变换，同一查询立刻变成整个组织的活跃 PR 总数；配合仓库变量与 repeating rows 可按仓库拆表。
- Annotation 用 Releases 查询，把发版时间点直接标到 Prometheus 指标曲线上，内存尖刺与发版是否相关一眼可判。
- 硬约束是 GitHub 的 5,000 次/小时 token 额度与 100 条/页分页：`grafana` 仓库 26,000+ commit 等于 260 页**串行**请求，一次查询就吃掉小时额度的约 5%。
- 插件只做接口转换、不存储数据，所以没有中间存储就画不出「活跃 PR 数」这类时间序列，这是它当前最大的缺口。

## 导读

这篇是 GitHub 数据源的发布文，同时给了一份「拿它干什么」的实操说明。问题是：Grafana Labs 自己维护着 Grafana、Cortex、Loki、Tanka 等一批热门项目，PR 提交进来很容易被忘掉，而「平均要等多久才被合掉」这个数字此前没人持续看。作者的解法是把 GitHub 当成一个普通数据源接进 Grafana，用变换（transform）把查询结果压成单个数值，用变量做仓库级下钻，用 annotation 把发版事件叠到指标图上。读完你能照着配出「PR 平均打开时长」「活跃 PR 总数」「按仓库拆分的重复面板」三块视图，也会清楚它在配额、历史和趋势上的天花板在哪。

---

## GitHub 数据源

首先，我们很高兴宣布 [GitHub 数据源](https://grafana.com/grafana/plugins/grafana-github-datasource?pg=how-we-use-the-grafana-github-plugin-to-track-outstanding-pull-requests&plcmt=in-text)的第一个版本正式发布。源码在 [github.com/grafana/github-datasource](https://github.com/grafana/github-datasource)，欢迎提交贡献、功能需求和 bug 报告。

借助 GitHub 数据源，Grafana 用户可以可视化 GitHub API 中的数据。其中一些能力包括：

- 为 releases、commits、issues 和 pull requests 这类事件打注解（annotation）。
- 以表格形式展示 GitHub 数据。
- 用 dashboard 变量让同一批面板服务不同的数据集，或用多值变量创建重复面板（repeating panels）。

这篇博客里，我们会过一遍这个顺手小插件的几个用法。

## 场景

作为一个拥有众多热门开源项目的组织——比如 [Grafana](https://github.com/grafana/grafana)、[Cortex](https://github.com/grafana/cortex)、[Loki](https://github.com/grafana/loki)、[Tanka](https://github.com/grafana/tanka) 等等——pull request 提交进来之后被迅速遗忘是件再容易不过的事。

有了 GitHub 插件，我们就可以轻松跟踪 pull request 的「年龄」。

借助 transformations 和一个计算方式设为 `Average` 的 Singlestat，我们可以展示两个关键指标：

（原文配图：两块 Singlestat 面板，分别显示 PR 平均打开时长与当前活跃 PR 总数。）

要查出 `grafana` 组织里 pull request 的平均打开时长，可以在 query editor 里这样设置：

1. 查询类型选 `Pull Requests`。
2. `Owner` 字段可以填组织名，也可以填变量。本例中 `$organization` 是一个值为 `grafana` 的变量。
3. 不填 `Repository` 时，数据源会走 GitHub 的 search API，在整个组织范围内搜索 pull request。
4. `Time Field` 会把结果过滤到时间范围之内。比如你想看最近一小时内关闭的 pull request，就把 dashboard 的时间范围设为 `Last 1 hour`，并把 `Time field` 设为 `Closed At`。
   - 本例中我们选了 `None`，这样结果完全不会被时间过滤。
5. 由于我们选的是 `Singlestat` 可视化，计算方式保持默认的 `Average` 即可，它会显示平均打开时长。

再借助 Grafana 7.0+ 的 Transformation 能力，用上面完全相同的查询，我们就能把结果条数显示为 Grafana 组织内的 pull request 总数。

唯一的区别是：

1. 在 `Transform` 标签页下点击 `Add Transformation`，选择 `Reduce`。
2. 计算方式选 `Count`，得到结果总数。

显示出来的值就是 `grafana` 组织里活跃 pull request 的数量。

（原文配图：加上 Reduce/Count 之后，同一查询变成活跃 PR 总数。）

这个数字对我们自己可能意义不大，因为 Grafana 组织下有几百个项目。借助变量，我们可以让这份数据对看板的人更有相关性。

### 变量

GitHub 数据也可以用作变量。例如，我们可以建一个 `Repositories` 变量，让看板的人自己挑选关心的项目。

1. 在 variables 区域新建一个变量，`Data source` 选你的 GitHub 插件。
2. 查询类型选 repositories。
3. 定义仓库的 owner。
4. `Display field` 选 `name`。
   - 它决定了用什么字段作为变量的值。
5. 如果仓库很多，可以把 `Repository` 字段当搜索框来过滤仓库。它没有特殊语法，输入 `graf` 就会列出所有名字里含 `graf` 的仓库，比如 **graf**ana。

（原文配图：Repositories 变量的查询配置。）

然后我们就可以把这个变量配 repeating rows 用，把选中仓库的数据都摊开：

（原文配图：按仓库重复展开的 row 列表。）

每个面板里再用 `$repositories` 变量，展示对应单个仓库的数据。

（原文配图：单个仓库面板。）

正如「局限」一节会讲到的，如果能看到趋势，这份数据会更有价值。6.7 周比上个月是快了还是慢了？

但至少，这是我们以前没有、现在有了的信息，并且能在 pull request 开始变陈旧时触发告警。

> 💡 **译注**：这里的关键是「没有时间维度」这件事被说破了。它对 `Average` 得到的 6.7 周并不构成作弊——那个数确实来自所有仍在打开的 PR 的当前快照，只是快照无法回答「变好还是变差」。要回答趋势，必须每次求值的结果都落库成一个时间点，而 Grafana 的插件架构里没有这一层存储（见下文「Historical data」），所以作者只能让步成「至少我们现在能看见了，还能对着它设告警」。这也解释了为什么后文把 aggregation 列进 roadmap：缺的不是查询能力，是写入路径。

## 用注解把事件和指标对上

发版和打 tag 往往是一次部署的起点，尤其在 Kubernetes 里，这些事件具体发生在哪一刻经常很难确认。

有了 Annotations，你可以很轻松地把「某次 release 是什么时候推的」标出来，并看清它和你 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-we-use-the-grafana-github-plugin-to-track-outstanding-pull-requests&plcmt=in-text) 查询之间的关系。

用 GitHub 数据源创建 annotation，和创建面板查询、变量查询没有任何区别。

1. 在 dashboard settings 里选 `Annotations`。
2. 查询类型设为 `Releases`。
3. 设置 `Owner` 与 `Repository`。
4. 把 `Display Field` 设成你想在 annotation 上显示的值。
   - 这里我们选了 `name`，因为希望鼠标悬停在图上的 annotation 时能看到发布的是哪个版本。
5. 选择时间字段。时间字段决定了 annotation 显示在图上的哪个位置。

一次新发布是否引起了内存使用尖刺？应该一眼就能看出来。

下面这个 demo 数据的例子里，如果用户正在排查内存占用过高，那次 release 会是相当明显的嫌疑对象。

（原文配图：demo 数据下，release annotation 与指标曲线的对照。）

## 局限

### 访问令牌的限制

用户需要知道，GitHub API 把大多数 personal access token 限制在[每小时 5,000 次请求](https://docs.github.com/en/developers/apps/rate-limits-for-github-apps#:~:text=User%2Dto%2Dserver%20requests%20are,per%20hour%20for%20that%20user.)。查询结果超过 100 条时会拆成多次请求，因为所有数据都是分页的。

因此，创建含多个面板的 dashboard 时要谨慎。所有 GitHub 插件都启用了查询缓存。

> 💡 **译注**：这里的算式值得自己推一遍，因为它决定了「面板能不能随便加」。分页上限 100 条、额度 5,000 次/小时，意味着单个 token 每小时最多能翻 50 万条记录——听起来很多，但这是一次面板刷新内的共享预算，而 Grafana 每块面板、每个变量、每次自动刷新都在独立消耗它。缓存之所以是必需品而非优化项：同一个 `Pull Requests` 查询既被 Singlestat 用、又被 annotation 用，不去重就等于把额度乘以使用次数。

![GitHub 插件的查询路径：面板、变量、annotation 共用同一条查询链路，插件本身不做存储，每一跳都在消耗 token 额度。](/images/posts/grafana/504-how-we-use-the-grafana-github-plugin-to-track-outstanding-pull-requests/01-query-path.svg)

### 历史数据

这回答了一个常见问题：「为什么用 graph 可视化时什么都不显示？」

问题在于：

1. 目前 Grafana 生态里的 `plugins` 只是通向某个外部资源的接口，插件（或数据源）本身并不负责存储数据。
2. GitHub API 把访问令牌限制在[每小时 5,000 次请求](https://docs.github.com/en/developers/apps/rate-limits-for-github-apps#:~:text=User%2Dto%2Dserver%20requests%20are,per%20hour%20for%20that%20user.)。
3. GitHub API 的分页上限是 100 条结果。

要拿到有价值的历史数据，比如每个用户的 commit 数，我们必须把仓库里每一次 commit 都请求一遍，再对结果分页、遍历处理。

在 [Grafana 仓库](https://github.com/grafana/grafana)里，commit 数超过 26,000。对我们的用户来说这意味着：

- 260 页、260 次**串行**的 API 请求，或者
- 用户**每小时**额度的约 5%。

**而这只是一次查询！**

GitHub API 里确实有很多有价值的数据，但如果没有某种中间存储，并不是所有数据都值得展示。

### 时间序列数据

GitHub API 几乎不提供任何有意义的时间序列数据——如果有的话也很少。要在折线图上画出「活跃 pull request 数」这种带累计或计数的指标，必须做某种形式的聚合。这一点目前尚未实现。

> 💡 **译注**：把上面三条局限串起来看，就能理解为什么这里强调「聚合尚未实现」而不是「查询不支持」。Grafana 的 graph 面板要求数据点自带时间戳且能连续回溯；GitHub 的 API 只给你「此刻的列表」，每个点的 x 轴其实是「我现在问了一次」。真正的解法有两种：要么在插件里加一个本地缓存库，定时抓取并落成时序（作者在 roadmap 里称 aggregation）；要么把数据先 remote write 进 Prometheus。两者都超出了「数据源只是接口」这一当时的设计约定，这也是为什么它被放在未来计划而不是 7.2 的发布说明里。

### 未来计划

- 聚合：我们希望用户能看到历史数据并在其上做聚合。虽然可能得加一些限制，或者想点魔法，才能在不把访问令牌彻底用爆的前提下跑通，但我们认为这是可行（而且有价值）的。功能请求在这里：<https://github.com/grafana/github-datasource/issues/62>。
- 我们当然还想加一个面板/查询，让用户看到自己当前访问令牌的剩余额度。
- 我们想复用那些把 GitHub 作为 OAuth2 provider 接入 Grafana 的用户的访问令牌。这样就能去掉共享令牌，降低被限流的可能性。

请试用这个插件，并告诉我们你的想法！

---

## 总结

- **它把 GitHub 变成了一个可查询的数据源，而不是一个同步器**：面板、变量、annotation 三种用途共用同一套查询，配置成本几乎为零，但也因此没有任何数据落地。
- **两个变换（Average / Reduce+Count）撑起了主要用法**：同一个 Pull Requests 查询，换个计算方式就从「平均时长」变成「活跃总数」，这是 7.0 引入 transformations 之后才成立的写法。
- **配额是真正的设计约束**：5,000 次/小时、100 条/页，`grafana` 仓库一次全量 commit 统计就要 260 次串行请求、约 5% 的小时额度，多面板 dashboard 必须靠缓存兜底。
- **趋势类问题这一版答不了**：没有中间存储就没有时间序列，「6.7 周比上月快了还是慢了」要等 aggregation 能力落地。
- **annotation 是被低估的用法**：把发版事件叠到 Prometheus 曲线上，成本一次配置，收益是每次排障都能省掉「那次发布是几点」的追问。
- 一句话：这个插件擅长回答「现在是什么状态」，还不擅长回答「过去是怎么变的」。

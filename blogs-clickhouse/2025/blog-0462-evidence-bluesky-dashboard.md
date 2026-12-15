# 用 Evidence.dev 可视化 BlueSky 数据

> 原文标题：Visualizing BlueSky data with Evidence.dev
> 原文链接：https://clickhouse.com/blog/evidence-bluesky-dashboard
> 发布日期：2025-01-15
> 原文作者：Mark Needham

---

## 核心要点

- 我们刚把 [BlueSky 社交网络数据](https://clickhouse.com/blog/building-a-medallion-architecture-for-bluesky-json-data-with-clickhouse)放上 ClickHouse，可直接做快速、可扩展的查询，本文用它演示如何搭一个可交互的仪表盘。
- Evidence.dev 是**构建期查数**的框架：`npm run sources` 把 SQL 查询结果写成 Parquet，页面运行时用 **DuckDB WASM** 查这些静态文件，用「数据新鲜度」换「加载速度」。
- Evidence 不原生支持 ClickHouse，需要装第三方连接器 `evidence-connector-clickhouse`，并在 `evidence.config.yaml` 的 `plugins.datasources` 下注册。
- 每条查询一个 `.sql` 文件，放在 `sources/<Source Name>/` 下；查询结果落在 `.evidence/template/static/data/<Source Name>/<query>/` 里的 Parquet 文件。
- 仪表盘就是 Markdown：`pages/index.md` 里写 SQL 代码块并起名（如 `tod`），再用 `<BarChart data={tod} …>` 引用。`npm run build` 出静态站，可自托管或部署到 Evidence Cloud。

## 导读

这是一篇动手教程，回答的是「ClickHouse 里的数据怎样快做成一个可分享的看板」。作者用刚开放的 BlueSky 公开数据集做例子，完整走了一遍 Evidence.dev 的接入流程：装连接器、配数据源、写查询、跑构建、写页面、部署。理解的关键在于 Evidence 的执行模型——它在构建时跑 SQL 并把结果物化成 Parquet，浏览器端用 DuckDB WASM 查这些文件，所以页面很快但数据不会实时。读完你能判断 Evidence 这类「代码优先 BI」适不适合自己的场景，也能照着把任何一个 ClickHouse 库接上去。

---

我们刚刚把 [BlueSky 社交网络数据](https://clickhouse.com/blog/building-a-medallion-architecture-for-bluesky-json-data-with-clickhouse)放进了 ClickHouse，可以快速、可扩展地查询，为分析和洞察打开了有意思的可能性。我一直很想试试 [Evidence.dev](https://evidence.dev/)——一个用来构建动态、数据驱动应用的强力工具——这次看起来是再合适不过的机会。

这篇博客里，我们先看看 Evidence.dev 的独特之处，以及它相对于其他数据应用构建工具的位置；然后一步步做出一个浏览 BlueSky 数据集的仪表盘，把这个数据集的潜力挖出来。读到最后你会发现，把原始数据变成可行动的洞察有多容易。

先看一眼我们要做出来的东西：

![2025-01-14_13-46-31.png](https://clickhouse.com/uploads/2025_01_14_13_46_31_8a93fa095a.png)

## Evidence 是什么？

Evidence.dev 是一个轻量、开源的框架，用 SQL 构建[数据应用](https://clickhouse.com/engineering-resources/data-application)和商业智能产品。它提供代码驱动的工作流，把 SQL、Markdown 和数据可视化组件组合起来，做出精致的、可交互的 Web 应用。

这个平台把用户体验放在首位：页面加载快、查询预先构建、格式熟悉。Evidence.dev 用 Git 做版本控制，可以轻松作为静态站点部署，也能和各种数据栈配合。

它的一个关键能力是做出动态、模板化的页面，以及出版物级别的图表。这让数据团队更容易向组织内部讲述数据叙事、汇报指标，简化了构建数据产品的流程，也改善了公司内部的数据沟通方式。

Evidence.dev 既支持自托管，也提供云服务。

## Evidence 是怎么工作的？

Evidence 与其他工具的区别在于：它在**构建时**运行你的查询，而不是在运行时。这实际上是拿数据新鲜度，去换更快的页面加载和更好的交互性。

一条查询的结果出现在页面上的步骤如下：

![Data Ingestion Presentation (1).png](https://clickhouse.com/uploads/Data_Ingestion_Presentation_1_10e0cf4876.png)

① 指定数据库凭据。
② 定义要对该数据库运行的查询。
③ 执行一条命令跑这些查询，把输出存成 Parquet 文件。
④ 运行时查询这些 Parquet 文件。

{{< figure src="/images/posts/clickhouse/blog-0462-evidence-bluesky-dashboard/01-flow.svg" caption="Evidence 的构建期查询流水线：连接配置和 SQL 文件在 npm run sources 时被执行一次，结果物化成 Parquet，浏览器端再用 DuckDB WASM 查询静态文件。" >}}

> 💡 **译注**：这里牺牲新鲜度是刻意的设计取舍。传统 BI 在每次打开页面时向后端发查询，延迟取决于数据库的响应；Evidence 把查询挪到 CI/构建阶段，页面打开时只剩「读本地文件」这一步，于是可以随站点一起托管在 CDN 上、不暴露数据库凭据、也没有并发压垮源库的风险。代价是数据只更新到上一次构建为止——要新鲜就得靠定时任务重新构建并发布。

## 安装 Evidence

我们来看看怎么在本机把 Evidence.dev 跑起来。最简单的办法是用 Evidence 的模板创建一个项目。执行下面的命令可以创建一个名为 `evidence-dashboard` 的项目：

```bash
npx deit evidence-dev/template evidence-dashboardg
```

> 💡 **译注**：这行命令在原文里就是错拼的（`deit` 应为 `degit`，`evidence-dashboardg` 多了一个 `g`），照原样保留以保持与原文一致；照着执行时请改成 `npx degit evidence-dev/template evidence-dashboard`。原文后文也提供了直接克隆现成仓库的替代方案，不影响跟上教程。

我们准备了一个现成的 Evidence 项目放在 [bluesky-dashboards/evidence-dashboard](https://github.com/mneedham/bluesky-dashboards/tree/main/evidence-dashboard)，你也可以直接克隆这个项目、跳过上面这一步：

```bash
git clone git@github.com:mneedham/bluesky-dashboards.git
```

两种方式都行，接下来需要 `cd evidence-dashboard`，把依赖装好：

```bash
npm install
```

这一步会跑一阵子，有心理准备。

Evidence 开箱并不支持 ClickHouse，但我们可以安装 [Archie Wood 的 ClickHouse 连接器](https://github.com/archiewood/evidence-connector-clickhouse)，执行：

```bash
npm install evidence-connector-clickhouse
```

还需要在 `evidence.config.yaml` 的 `plugins.datasources` 下加一行：

```yaml
    evidence-connector-clickhouse: {}
```

## 运行 Evidence

现在可以启动 Evidence 了，命令如下：

```bash
npm run dev
```

浏览器应该会自动打开；如果没有，就手动打开并访问 localhost:3000。你应该能看到自己的 Evidence 应用。

屏幕上显示的内容来自 `pages/index.md`，稍后我们就会改它。但在此之前，得先配置一个到 ClickHouse 实例的连接。

## 配置到 ClickHouse 的连接

访问 [https://localhost:3000/settings](https://localhost:3000/settings)，或者点击顶部菜单里的「Settings」：

![1_evidence.png](https://clickhouse.com/uploads/1_evidence_0bd49ec3d7.png)

然后新增一个数据源。「Datasource type」选 `clickhouse`，「Source name」可以随便起，我们这里用 `ClickHouse`。

接着填下面这些值：

* URL：[`https://sql-clickhouse.clickhouse.com?request_timeout=60000`](https://sql-clickhouse.clickhouse.com?request_timeout=60000)
* Username：`demo`

密码字段可以留空；如果用你自己的 ClickHouse 实例，就需要填上。

全部填完后点「Confirm Changes」。

![2_evidence.png](https://clickhouse.com/uploads/2_evidence_e7db4b0f65.png)

配置会写到 `sources/<Source Name>/connection.yaml` 里。你应该能看到 `sources/ClickHouse/connection.yaml`，内容如下：

```yaml
# This file was automatically generated
name: ClickHouse
type: clickhouse
options:
  url: https://sql-clickhouse.clickhouse.com?request_timeout=60000
  username: demo
```

## 对 BlueSky 数据写 ClickHouse 查询

现在可以开始写查询了。Evidence 要求一个文件一条查询，这些文件放在 `sources/<Source Name>` 下，后缀是 `.sql`。

例如下面这条 `time_of_day.sql`，它按天统计各类事件的数量：

```sql
SELECT event, hour_of_day, sum(count) as count
FROM bluesky.events_per_hour_of_day
WHERE event in ['post', 'repost', 'like']
GROUP BY event, hour_of_day
ORDER BY hour_of_day;
```

其他查询可以在 [`sources/ClickHouse`](https://github.com/mneedham/bluesky-dashboards/tree/main/evidence-dashboard/sources/ClickHouse) 下找到。

## 用 Evidence 执行 ClickHouse 查询

查询写好后需要执行，命令如下：

```bash
npm run sources
```

会看到类似下面的输出：

```
  [Processing] ClickHouse
  events_by_day ✔ Finished, wrote 16 rows.
  messages_last_day ✔ Finished, wrote 1 rows.
  most_liked ✔ Finished, wrote 100 rows.
  most_reposted ✔ Finished, wrote 100 rows.
  posts_per_language ✔ Finished, wrote 548 rows.
  time_of_day ✔ Finished, wrote 72 rows.
  top_post_types ✔ Finished, wrote 31 rows.
  total_messages ✔ Finished, wrote 1 rows.
-----
  Evaluated sources, saving manifest
  ✅ Done!
```

这些查询的结果被存成 Parquet 文件，放在 `.evidence` 目录里，可以用下面的命令找到：

```
find .evidence -iname \*.parquet
```

输出类似：

```
.evidence/template/static/data/ClickHouse/posts_per_language/posts_per_language.parquet
.evidence/template/static/data/ClickHouse/time_of_day/time_of_day.parquet
.evidence/template/static/data/ClickHouse/most_reposted/most_reposted.parquet
.evidence/template/static/data/ClickHouse/top_post_types/top_post_types.parquet
.evidence/template/static/data/ClickHouse/most_liked/most_liked.parquet
.evidence/template/static/data/ClickHouse/messages_last_day/messages_last_day.parquet
.evidence/template/static/data/ClickHouse/total_messages/total_messages.parquet
.evidence/template/static/data/ClickHouse/events_by_day/events_by_day.parque
```

我们的 Evidence 仪表盘查询的正是这些文件。

## 构建 Evidence 仪表盘

一个 Evidence 仪表盘可以包含多个页面，我们先从一个单页看板开始。看板由 Markdown 文件定义，首页是 `pages/index.md`。

Markdown 文件里可以写普通 Markdown 文本，也可以用 React 风格语法写[各种组件](https://docs.evidence.dev/components/all-components/)。

可以在 front matter 里给页面起个标题：

```
---
title: BlueSky Dashboard
---
```

接下来基于前面那条 `time_of_day` 查询，做一个「每天帖子数量」的柱状图。

先加一个 SQL 代码块，查询 `<Source Name>.<file_name>`（不含 `.sql` 后缀）：

````
## When do people use BlueSky?

What's the most popular time for people to like, post, and re-post?

```sql tod
SELECT *
FROM ClickHouse.time_of_day
```
````

可以给这个查询块起个名字（`tod`），后面引用它时要用。然后用下面的代码渲染一个[柱状图](https://docs.evidence.dev/components/bar-chart/)：

```
<BarChart
    data={tod}
    x=hour_of_day
    y=count
    yFmt=num0m
    series=event
/>
```

`data` 属性必须指向那个查询块；`x` 是横轴使用的字段名，`y` 是纵轴的字段名。

再回到浏览器的 localhost:3000，会看到：

![3_evidence.png](https://clickhouse.com/uploads/3_evidence_ac4e380176.png)

## 部署到 Evidence Cloud

Evidence 默认生成静态站点。前面说过，它在运行时并不查询我们的数据库，而是用 DuckDB WASM 查询预先生成的 Parquet 文件。

可以在本地生成静态站，命令如下：

```bash
npm run build
```

```
  Wrote site to "./build"
  ✔ done
Build complete --> ./build
```

可以用本地 HTTP 服务器托管这个目录，也可以部署到某个 Web 主机上。

另一种选择是部署到 Evidence Cloud。这需要先把项目发布到 GitHub 仓库，这个项目在 [https://github.com/mneedham/bluesky-dashboards](https://github.com/mneedham/bluesky-dashboards)。

然后访问 [https://evidence.app](https://evidence.app/app)，把这个仓库添加为 Evidence 项目。你需要为项目选一个 URL，并指明希望数据多久刷新一次。之后只要仓库有改动，应用就会自动重新部署。

我们已经把项目部署到 [https://bluesky.evidence.app](https://bluesky.evidence.app/)，你可以在那里看到浏览 BlueSky 数据集的各种可视化。

## 小结

这篇文章里我们走了一遍如何用 Evidence.dev 为 BlueSky 数据集搭仪表盘：从安装工具、配置 ClickHouse 连接，到执行查询、可视化结果。

Evidence.dev「构建时跑查询 + 静态站点生成」的路子，使它成为制作快速加载、可交互仪表盘的一个务实选择。

按本文的步骤，你可以高效地分析 BlueSky 数据，并为自己的数据集做出类似的看板。完整项目在 [bluesky.evidence.app](https://bluesky.evidence.app)，代码在 [GitHub](https://github.com/mneedham/bluesky-dashboards)。

## 总结

- **执行模型决定一切**：Evidence 在构建期跑 SQL、把结果写成 Parquet，运行时用 DuckDB WASM 查静态文件；换来的是秒开的页面和无需暴露数据库凭据，付出的是数据只到上次构建为止。
- **ClickHouse 靠连接器接入**：装 `evidence-connector-clickhouse`，在 `evidence.config.yaml` 的 `plugins.datasources` 里注册，再在 Settings 里填 URL 和用户名即可；演示库是 `sql-clickhouse.clickhouse.com`、用户 `demo`。
- **文件即查询**：`sources/<Source Name>/<query>.sql` 一个文件一条查询，`npm run sources` 批量执行，结果落在 `.evidence/.../data/` 下的 Parquet。加一条查询就是加一个文件。
- **页面即 Markdown**：`pages/index.md` 里用 ```` ```sql tod ```` 定义具名查询块，再让 `<BarChart data={tod}>` 这类组件引用；`npm run build` 出静态站。
- **适用边界**：适合报表、周报、发布型看板这类「按节奏刷新」的场景。要秒级新鲜度（例如监控实时事件流），就应该让页面直接查 ClickHouse，而不是等下一次构建。
- 一句话：Evidence 把「BI 看板」变成了一个可以进 Git、可以走 CI、可以放 CDN 的普通前端项目。

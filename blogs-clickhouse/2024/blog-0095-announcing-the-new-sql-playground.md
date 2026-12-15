# 宣布全新的 ClickHouse SQL Playground

> 原文标题：Announcing the new ClickHouse SQL Playground
> 原文链接：https://clickhouse.com/blog/announcing-the-new-sql-playground
> 发布日期：2024-10-29

---

## 核心要点

- [sql.clickhouse.com](https://sql.clickhouse.com) 完成改版：**35 个以上数据集**（合计 60 TB）、**220 条示例查询**，支持保存、分享链接和基础图表。
- Playground 限制为**只读**：单次查询最多扫描 **100 亿行**、结果集最多返回 **1000 行**、每客户端每小时最多 **60 次查询**。
- 前端仍是 NextJS + React 单页应用，客户端直接发请求；靠 ClickHouse 的 HTTP 接口、输出格式、查询参数、RBAC、复杂度限制与配额六项能力撑起这个模式。
- 查询进度不用流式响应头，而是给每条查询分配 query ID，另起一条每 **100ms** 执行一次的查询轮询 `system.processes` 来读进度。
- 服务跑在 ClickHouse Cloud 上，固定 **3 节点 × 30 vCPU**；存储计算分离让存储成本随数据集增加而线性增长但很便宜。
- 下一步三件事：让数据集实时化（借助 ClickPipes 与 compute-compute separation）、做可嵌入的查询分享 widget、简化贡献流程。

## 导读

这篇文章讲的是一个「看起来简单、实现上处处有取舍」的产品改版：把 ClickHouse 自带的经典 Play 界面换成一个真正能用的 SQL 工作台。作者先交代动机——旧的 Play 只是一个零依赖的单 HTML 文件，够用但没法保存查询、没有自动补全、不能画图；然后说明他们怎么复用 CryptoHouse 的 UI，把它改造成 playground。文章的核心价值在中后段：把「把数据库直接暴露给公网」这件事拆成只读权限、复杂度限制、配额三道闸门，并解释为什么不能用 HTTP 响应头或 `JSONEachRowWithProgress` 来展示查询进度，而要用 query ID 加 `system.processes` 轮询。读完你不但知道 playground 怎么用，还能拿到一套「安全地公开一个只读分析服务」的参考做法。

---

### TLDR

作为让查询大数据集变得前所未有的容易这一努力的一部分，我们很高兴宣布 [sql.clickhouse.com](https://sql.clickhouse.com/?query=U0VMRUNUCiAgICBtb250aCx0eXBlLAogICAgYXZnKHByaWNlKSBBUyBwcmljZQpGUk9NIHVrLnVrX3ByaWNlX3BhaWQKR1JPVVAgQlkgdG9TdGFydE9mTW9udGgoZGF0ZSkgQVMgbW9udGgsIGlmKGR1cmF0aW9uID0gJ2xlYXNlaG9sZCcsICdsZWFzZWhvbGQnLCAnZnJlZWhvbGQnKSBBUyB0eXBlCk9SREVSIEJZIG1vbnRoIEFTQw&chart=eyJ0eXBlIjoibGluZSIsImNvbmZpZyI6eyJ4YXhpcyI6Im1vbnRoIiwieWF4aXMiOiJwcmljZSIsInNlcmllcyI6InR5cGUifX0&run_query=true&tab=charts) 上线。这个新的 SQL playground 有 **35 个以上数据集**和 **220 条示例查询**供上手。我们加入了一些简单的图表能力（并计划继续改进），以及保存和分享查询的功能！去试试看，然后在社交媒体上或者通过 [GitHub 仓库](https://github.com/ClickHouse/sql.clickhouse.com)分享你最喜欢的查询，我们会把它们加进去供其他人使用！

![sql.clickhouse.com.png](https://clickhouse.com/uploads/sql_clickhouse_com_1db08a674b.png)

## 背景

作为 ClickHouse 用户，我们对数据集充满热情。我们甚至有一个内部 Slack 频道，名字就叫「data lovers」，用来分享用于实验和测试特性的有趣数据集！过去我们会为这些数据集写文档，并尽量提供示例查询帮用户上手。虽然我们也在一个公开的 ClickHouse 实例里提供了其中许多数据集（文档里也有引用），但那用的是 ClickHouse 打包的经典 Play 界面。

![old_play.png](https://clickhouse.com/uploads/old_play_36776bd4f7.png)

这个 Play 界面刻意做得简单，非常适合入门：它没有任何依赖，就是一个单一 HTML 文件。

但这并没有提供我们为 playground 想要的那种丰富用户体验。理想情况下，我们希望用户能浏览和保存示例查询，同时支持语法高亮、自动补全、查询参数、结果导出、基础图表和丰富的分享功能。这些能力能让用户更好地探索数据集，并希望能帮他们上手 ClickHouse、把问题分享出来。

幸运的是，我们最近为 [CryptoHouse demo](https://crypto.clickhouse.com) 构建了一个 UI，用户可以在那里免费查询超过 100 TB 的区块链数据——包括 Solana、Ethereum 和 Polymarket。这个 UI 在设计上就是可复用的，也得益于复用了我们自己 ClickHouse Cloud SQL console 的一些经验和代码。做了一些增强之后，我们很快就把这个 demo 改造了出来，也借机重新整理并编目了现有的 demo 数据集。如今有 35 个以上数据集、合计 60 TB（还在增长！），我们同时把文档和博客里的全部 220 条示例查询都加载了进去，方便用户上手。

![migration.png](https://clickhouse.com/uploads/migration_ea13d9bcdd.png)

我们的文档和博客今后会越来越多地引用这个环境，最近那篇 MTA 博客就已经受益于这个新 playground。

> 更喜欢用 [clickhouse-client](https://clickhouse.com/docs/en/interfaces/cli)、或者想把这个服务集成到自己应用里的用户，可以直接连接到 ClickHouse 实例 [sql-clickhouse.clickhouse.com](https://sql-clickhouse.clickhouse.com)，例如 `clickhouse client --host sql-clickhouse.clickhouse.com --secure --user demo --password ''`。

## 用 ClickHouse 构建 UI 可以很简单

demo-ui 仍然是一个用 NextJS 和 React 构建的单页应用，所有请求都由客户端发起。正如我们在[关于构建单页应用的博客文章](https://clickhouse.com/blog/building-single-page-applications-with-clickhouse-and-http)里详细描述的那样，这得益于几个关键的 ClickHouse 特性：

* **[HTTP 接口与 REST API](https://clickhouse.com/docs/en/interfaces/http)**——让用 JavaScript 以 SQL 查询 ClickHouse 变得轻而易举。默认情况下 ClickHouse 监听 8123 端口，或（启用 SSL 时的）8443 端口，ClickHouse Cloud 暴露的是后者。该接口支持 HTTP 压缩和会话。
* **[输出格式](https://clickhouse.com/docs/en/interfaces/formats)**——支持 70 种以上输出数据格式，其中包含 20 种 JSON 子格式，便于用 JavaScript 解析。
* **[查询参数](https://clickhouse.com/docs/en/interfaces/http#cli-queries-with-parameters)**——让查询可以模板化，并对 SQL 注入保持健壮。
* **[基于角色的访问控制](https://clickhouse.com/docs/en/operations/access-rights)**——让管理员可以限制对特定表和行的访问。
* **[查询复杂度限制](https://clickhouse.com/docs/en/operations/settings/query-complexity)**——我们把用户限制为只读，并限制查询复杂度和可用资源。在 Playground 中，我们限制每次查询最多读取 100 亿行、结果集最多返回 1000 行。
* **[配额](https://clickhouse.com/docs/en/operations/quotas)**——限制来自特定客户端（按 IP 地址区分）的查询数量，从而防止异常或恶意客户端压垮数据库。在 Playground 中，用户每小时最多 60 次查询。

后三项在这里尤其重要，因为它们让我们能把 demo 背后的 ClickHouse Cloud 实例暴露到公网，并安全地公开只读凭据。关于所用 ClickHouse 的确切配置，详见[这里](https://www.google.com/url?q=https://github.com/ClickHouse/sql.clickhouse.com/blob/main/setup.sql&sa=D&source=docs&ust=1730198543729593&usg=AOvVaw1O5DKnMhE6BCYGeCl_joSz)。

{{< figure src="/images/posts/clickhouse/blog-0095-announcing-the-new-sql-playground/01-flow.svg"
    caption="Playground 的请求链路：单页应用经 HTTP 接口直接查询 ClickHouse Cloud，靠只读用户、复杂度限制和配额三道闸门把公开访问控制住。" >}}

UI 还大量使用了我们的组件库 [click-ui](https://click-ui.vercel.app/?path=/docs/introduction--docs)。这个库提供了一套符合我们自己品牌、行为经过统一设计的 React 组件。它是我们 Cloud UI 的骨架，能大幅加速开发，避免花几小时「推像素」去调到刚好的外观。当你想快速做出一个 demo 时，这尤其有用！

最后，我们想提一下 [Apache Echarts](https://echarts.apache.org/en/index.html)。这个图表库易于集成、文档极其完善，让我们能以最小的工作量提供图表能力。

（原文此处嵌入一段在 Playground 中构建图表的动图。）

## 运行高性价比的 demo playground

虽然 demo playground 对任何 OSS 数据库来说都不可或缺，但我们也必须以高性价比的方式提供服务。[配额](https://clickhouse.com/docs/en/operations/quotas)是其中一环，它保证公平使用，防止单个用户耗尽所有资源。这个服务还受益于 ClickHouse Cloud 的存储计算分离，数据备份在对象存储上。这既把数据存储成本降到最低，也让我们在增加更多 demo 数据集时可以无限扩展。

![clickhouse-cloud.png](https://clickhouse.com/uploads/clickhouse_cloud_8a0b9c8971.png)

虽然 ClickHouse Cloud 支持自动扩缩容，但集群目前固定为 **3 个节点、每节点 30 vCPU**——主要因为我们预期如果用户接受这个 demo，查询负载会相当平稳。我们会监控并告警资源消耗，并根据需求重新评估这些资源，按需纵向或横向扩展。

最后，虽然当前的数据集是静态的，我们下一步会专注于尽可能让更多数据集保持最新。这很可能需要用到 ClickHouse Cloud 的两个关键特性：

* [ClickPipes](https://clickhouse.com/cloud/clickpipes)——一个托管集成平台，让向 ClickHouse 摄取数据变得简单。虽然这要求我们确保数据集变更能周期性出现在 Kafka 或对象存储上，但它应该能极大简化数据加载。
* [计算计算分离（compute-compute separation）](https://clickhouse.com/docs/en/cloud/reference/compute-compute-separation)——目前处于预览阶段，它允许创建多个计算节点组，每组有自己的端点，同时共享同一份对象存储。这种架构使不同类型的负载之间能够隔离，从而实现精细的资源分配。对 playground 来说，这意味着我们可以为写入分配专用计算，把该负载与用户查询隔离（因而不影响查询性能），并让它独立扩展以获得更好的成本效率。

> 💡 **译注**：这两项能力针对的是同一个隐含问题：一旦数据集从静态变成实时，写入就会和查询抢同一批资源。ClickPipes 解决「数据怎么不断流进来」，compute-compute separation 解决「流进来的时候别把用户的查询拖慢」。顺序也很关键——先有稳定的增量入口（ClickPipes 要求源端能把变更投递到 Kafka 或对象存储），隔离才有意义；否则只是给一个还没接上的管道准备算力。

## 几处技术细节

虽然 demo UI 看起来简单，但有一个特性的实现细节值得分享。新接触 ClickHouse 的用户常常提到，`clickhouse-client` 中显示的查询执行进度，是他们第一次跑查询时最亮眼的地方之一。

（原文此处嵌入一段 `clickhouse-client` 查询进度的动图。）

随着用户写出更复杂的查询，这种反馈变得越来越重要——不只是估算查询要跑多久，也关乎它的性能和资源消耗。我们很希望在 playground 里也能给用户类似的体验，同时支持在明显看出查询很可能耗尽复杂度限制（例如要扫描 100 亿行）且永远跑不完时取消它。

虽然 ClickHouse 的 HTTP 接口会在查询执行过程中[发送响应头](https://clickhouse.com/docs/en/operations/settings/settings#send_progress_in_http_headers)，但浏览器的 fetch API 不支持读取这些头，读起来也很麻烦。虽然存在替代方案，例如使用在响应流中返回进度的格式，比如 [JSONEachRowWithProgress](https://clickhouse.com/docs/en/interfaces/formats#jsoneachrowwithprogress)，但这些也不理想，并且会带来额外开销。于是我们显式地给每条查询分配一个[查询 ID](https://clickhouse.com/docs/en/interfaces/http#default-database)，并用另一条按固定间隔（每 100ms）运行的查询去检查 [system.processes 表](https://clickhouse.com/docs/en/operations/system-tables/processes)：

```sql
SELECT
	sum(read_rows) AS read_rows,
	sum(total_rows_approx) AS total_rows,
	sum(read_bytes) AS read_bytes,
	read_rows / max(elapsed) AS rps,
	read_bytes / max(elapsed) AS bps,
	formatReadableQuantity(read_rows) AS formatted_rows,
	formatReadableQuantity(total_rows) AS formatted_total_rows,
	formatReadableSize(read_bytes) AS formatted_bytes,
	formatReadableQuantity(rps) AS formatted_rps,
	formatReadableSize(bps) AS formatted_bps
FROM clusterAllReplicas(default, system.processes)
WHERE (initial_user = 'demo') AND startsWith(query_id, {uuid:String})
```

这条查询以 `monitor` 用户身份运行，该用户对可读取行数的复杂度限制更低，但每小时允许的查询配额更高。这让我们能在查询运行时提供丰富的进度细节：

（原文此处嵌入一段 Playground 中查询进度演示的动图。）

## 贡献查询与数据集

Playground 允许用户在本地保存查询（以及配置好的图表）。这些只持久化在浏览器存储里，不过你可以通过链接分享查询和图表。如果你觉得某条查询值得作为官方示例记录并分享给更广泛的社区，请在[示例查询源文件](https://github.com/ClickHouse/sql.clickhouse.com/blob/main/queries.json)上提 issue 或 PR。我们也会确保[贡献到文档中的示例查询和新数据集](https://clickhouse.com/docs/en/getting-started/example-datasets)在 playground 中可用。

正如我们在下面强调的，我们正着手通过简化示例查询的提交来改进这一体验。

## 展望

我们今后改进 SQL playground 的努力会集中在三个方向：

* **实时数据集**——确保数据集在有新数据时得到更新。虽然有些数据集不受变化影响，但其他一些（例如 GitHub events）可以实时更新。我们预期这会是一个渐进的过程。
* **分享 widget**——虽然我们已经在文档和博客里把所有示例查询都链接到了新 playground，但理想情况下用户应该能就地运行它们。这需要一个可以跨页面嵌入、就地渲染结果和图表的查询 widget。同一个 widget 之后还可以用在论坛或讨论形式的场景里，改善社区协作。
* **简化分享**——如上所述，目前分享新数据集和示例查询的流程有些繁琐。我们正在探索让这个过程更顺畅、更简单的办法。

敬请期待后续进展！

## 结论

新的 ClickHouse SQL Playground 是面向我们社区和数据爱好者的一项资源：用真实世界的数据集去探索、实验、分享洞察，同时学习 ClickHouse。我们希望用户觉得这个 playground 有价值，也欢迎你分享反馈（以及最爱的查询）！

## 总结

- **公开只读服务的安全边界由三件事共同构成**：`readonly` 权限、每次查询的复杂度上限（100 亿行 / 1000 行结果）、以及按 IP 计数的配额（60 次/小时）。缺任何一项，把凭据公开到公网都会很快出事。
- **进度展示走了非直觉的路**：浏览器的 fetch API 读不到响应头，`JSONEachRowWithProgress` 又要额外开销，最后选择「query ID + 轮询 `system.processes`」。这条路径的代价是每条查询要多一次轻量查询，好处是可以随时取消、且不动主查询的执行计划。
- **`monitor` 用户刻意做窄**：它的行数限制比普通用户更低，但配额更高，因为进度轮询本身就是高频查询。权限设计要按「这条路径要做什么」而不是「这个角色像谁」来定。
- **固定 3×30 vCPU 是有意的保守选择**：demo 的负载预期平稳，自动扩缩容反而会增加不可预测性；真正的扩展手段是后续的读写隔离，而不是让单一集群来回伸缩。
- **当前数据集是静态的**，这是这套 playground 已知的最大局限——所有「实时」承诺都还停留在路线图阶段，不要把它当作生产数据集使用。
- 一句话：这篇公告的技术含量不在「发布了一个 playground」，而在「如何把一个 ClickHouse 实例安全、便宜地开放给整个互联网」。

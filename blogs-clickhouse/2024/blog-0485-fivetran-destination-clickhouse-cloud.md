# 宣布 ClickHouse Cloud 的 Fivetran Destination

> 原文标题：Announcing the Fivetran Destination for ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/fivetran-destination-clickhouse-cloud
> 发布日期：2024-04-25
> 原文作者：Ryadh Dahimene

---

## 核心要点

- ClickHouse Cloud 的 [Fivetran](https://fivetran.com/) destination 正式发布，处于 **public preview** 阶段，可以借助 Fivetran 的 500+ 连接器把数据快速装入 ClickHouse。
- 它是 **Partner-Built program** 最早的贡献项目之一，基于刚发布的 **Fivetran SDK** 构建，代码以 **Apache 2.0** 开源。
- 定位是**中等体量的业务数据**：Salesforce、Slack、Zendesk 这类 API 复杂、需要处理 insert/update/delete 的应用；TB/PB 级、来自对象存储与 Kafka 的批量数据仍推荐 **ClickPipes** 或 **ClickHouse Kafka Connect**。
- 为了同时支持更新与删除，destination 选用了 **ReplacingMergeTree（具体是 SharedReplacingMergeTree）**；而「刚写入的行不能读到副本旧值」靠 `select_sequential_consistency=1`，这在 **SharedMergeTree（SMT）** 上远比 ReplicatedMergeTree 轻——后者需要开启 quorum insert。
- 因为依赖 SharedMergeTree，当前实现**只支持 ClickHouse Cloud**，不能用于 ClickHouse OSS；代码许可宽松，社区可以贡献 ReplicatedMergeTree 支持。
- 实现语言选了 **Go**：ClickHouse 的 Go 客户端成熟，且团队在 ClickPipes 等产品里已经在用 Go。

## 导读

这是一篇发布公告，但它没有停在「我们支持了 500 个数据源」上，而是把设计决策摊开讲——这在集成类文章里很少见。核心矛盾是：Fivetran 会发来 update 和 delete 事件，而 ClickHouse 是为追加写优化的列式库，怎么在不引入「轻量级更新」性能坑的前提下把它们落地。答案是用 ReplacingMergeTree 重新插入整行，并靠 `select_sequential_consistency` 保证读到的不是副本旧值；再往下追问「为什么只在 Cloud 上」和「为什么用 Go」，就得回到 SharedMergeTree 与团队技术栈。读完你能判断这条链路适不适合自己的数据源，也能理解「destination 依赖哪个表引擎」这件事为什么会反过来限制部署形态。

---

我们很高兴宣布 ClickHouse Cloud 的 [Fivetran](https://fivetran.com/) destination 已可用。借助 Fivetran 覆盖广泛的连接器，用户可以从 500 多个数据源快速加载数据。

这个 destination 以 public preview 形式提供，是 [Partner-Built program](https://fivetran.com/docs/partner-built-program) 最早的贡献项目之一，基于刚发布的 Fivetran SDK 构建。如果你想试用这个 destination，可以跟着我们为本文准备的短视频操作，或者直接查阅完整文档。

我们欢迎对这个初始版本的反馈与贡献——它的代码已经以 Apache 2.0 许可开源。

对想动手试的人，下面我们讨论几个关于实现与理想场景的要点。

![fivetran-1.png](https://clickhouse.com/uploads/fivetran_1_8721583670.png)

## 为什么选 Fivetran？

Fivetran 是领先的数据集成技术提供商，提供自动化方案来打通各种源与目标之间的数据管道。它的平台意在简化数据的抽取与加载：提供健壮的、完全托管的连接器，能自动适应 schema 与 API 的变化，保证数据完整性，同时不需要用户持续维护。Fivetran 支持 500 多个数据源，从数据库、SaaS 应用到云存储都有，因此对于想把数据集中到 ClickHouse 里做分析的企业来说是个理想选择。

有了这个新的 ClickHouse destination，从 Fivetran 支持的众多系统把数据摄入 ClickHouse 就能无缝自动化。用户可以直接用 ClickHouse 做分析，而不用背着手工维护数据管道的负担。这个集成显著减轻了数据工程团队的工作量，也让分析师能把精力放在从实时数据里得出可行动的洞察上。

## 什么时候该用这个 destination？

我们推荐在以下场景使用：需要把**中等体量**的业务数据从[各类应用](https://fivetran.com/docs/connectors/applications)加载进 ClickHouse，而这些应用本来需要写自定义集成代码，例如 Salesforce、Slack、Zendesk。这类应用的 API 往往很复杂，要与 ClickHouse 同步就得写自定义集成代码，同时还得支持 insert、update、delete。用 ClickHouse destination，这些复杂性由 Fivetran 处理，呈现给你的是几次简单点击：非常适合业务团队把 Zendesk 工单、Slack 聊天记录或 Salesforce 账户加载进 ClickHouse，用自己惯用的 BI 工具实时查询和可视化。

在实现这个 destination 时，我们仔细考虑了支持 update 和 delete 操作的必要性，利用 ClickHouse 的特性保证它们被高效处理。因此，对于较小的变更数据捕获（CDC）场景，你也可以考虑用 Fivetran。

![fivetran-2.png](https://clickhouse.com/uploads/fivetran_2_651b95576c.png)

对于 TB 和 PB 级、来自对象存储与 Kafka 这类源的大体量数据，我们推荐使用 ClickHouse 现有的工具，比如 ClickHouse Kafka Connect，Cloud 用户则用 ClickPipes。这些方案通常成本更低，且专门为大体量数据的批量与增量传输设计——这些数据本身已经是结构化格式。

## 关键设计决策

Fivetran SDK 对目标数据源提出了若干行为要求。其中几项直接导致了关键设计决策，也导致 destination 在初始版本中只支持 ClickHouse Cloud：

* **需要顺序一致性**——Fivetran 支持范围广泛的连接器源，其中很多天然带有 update 与 delete 事件的概念，这些事件必须由 destination 处理。Fivetran 不保证这些更新会包含完整的事件内容。我们考虑过用 lightweight update 解决这个问题，但认为它在更新量较大的负载下会吃力。因此我们决定采用这样的方式：destination 先从 ClickHouse 读出该行的完整内容，再重新插入一份更新后的副本。

    由于 destination 可能连到 ClickHouse 集群前面的代理或负载均衡器，我们需要保证读是顺序一致的，即：如果一行最近被插入到某个节点，那么对同一行的读必须总能读到该写入（不能读到陈旧数据）。为此我们使用了 `select_sequential_consistency=1` 设置。对于 [ClickHouse Cloud 的 SharedMergeTree（SMT）引擎](https://clickhouse.com/docs/en/cloud/reference/shared-merge-tree#consistency)，这个操作比在 ReplicatedMergeTree 上轻得多，也能可靠地横向扩展。而在 ReplicatedMergeTree 上，这需要开启 [quorum insert](https://clickhouse.com/docs/en/operations/settings/settings#insert_quorum)（在 SMT 中插入默认就是 quorum insert），并带来显著开销。

* **高效处理 update 与 delete**——为了处理更新和删除，Fivetran destination 使用了 ReplacingMergeTree（更准确说是 SharedReplacingMergeTree）。这是在 ClickHouse 中[处理这类负载](https://clickhouse.com/blog/clickhouse-postgresql-change-data-capture-cdc-part-1)的推荐最优方式。为了确保返回给分析查询的计数准确，用户需要保证表名带上 `FINAL` 后缀。

* **Go 实现**——虽然 Fivetran 提供了多种 SDK，我们选择 Golang 作为实现语言。这门语言的[客户端](https://github.com/ClickHouse/clickhouse-go)已经成熟，而且这与我们在 ClickPipes 等产品上使用该语言的既有实践一致。

由于 destination 依赖的 SharedMergeTree 仅限于 ClickHouse Cloud，当前实现无法用于 ClickHouse OSS。由于 Fivetran 是完全的 SaaS 服务，我们预计需要 OSS 支持的场景不会太多。不过代码是宽松许可的，我们欢迎社区贡献，让它能高效支持 ReplicatedMergeTree。有兴趣添加支持的人可以看[这个 issue](https://github.com/ClickHouse/clickhouse-fivetran-destination/issues/3)。

> 💡 **译注**：为什么「读到刚写入的行」这么难？因为 ClickHouse 的复制是异步的：写入落到某个副本后，其他副本要过一会儿才收到。`select_sequential_consistency=1` 的做法是让查询只读那些已经包含「此前所有已完成 quorum 写入」的副本，代价是读要等待复制进度。在 SharedMergeTree 上这个检查便宜，是因为所有计算节点共享同一份对象存储，元数据层面判断就够了；而在 ReplicatedMergeTree 上得靠 quorum insert 让写入在多个副本上确认，写放大明显。这也是为什么一个「destination 的读一致性设置」会直接决定它只能在 Cloud 上跑。

## 一个简单示例

为了展示这个新 destination，我们演示从 Zendesk 加载数据。Zendesk 工单里装着大量有价值的业务数据，适合做分析。以往这需要用户先熟悉 Zendesk 的 API 和 ClickHouse 的摄入方式，而这里我们展示 Fivetran 如何用几次点击搞定！

原文此处嵌入了一段 YouTube 演示视频：[Fivetran destination for ClickHouse 演示](https://www.youtube.com/embed/sWe5JHW3lAs)。

这个 destination 内置了文档，适合想要更完整体验的用户。你也可以查阅 Fivetran [托管的详尽文档](https://fivetran.com/docs/destinations/clickhouse)。

## 结论

适用于 Fivetran 的新 ClickHouse destination 现已以 public preview 形式提供，帮助你加载复杂数据源。今天就来试用，并[在仓库里反馈](https://github.com/ClickHouse/clickhouse-fivetran-destination/issues/3)。

## 总结

- **定位明确**：这条链路解决的是「中等体量、API 复杂、带 update/delete 的 SaaS 业务数据」，不是海量流式摄入；后者依然走 ClickPipes 或 Kafka Connect。
- **引擎选择决定了能力边界**：用 SharedReplacingMergeTree 才能高效支持更新与删除，代价是查询要带 `FINAL`（否则计数可能包含尚未合并的旧版本），以及整体绑定到 ClickHouse Cloud。
- **一致性是这套设计里最贵的部分**：`select_sequential_consistency=1` 在 SMT 上便宜、在 ReplicatedMergeTree 上要靠 quorum insert，这正是「只支持 Cloud」的技术根因，也是社区想加 OSS 支持时要先解决的事。
- **Go 不是随手选的**：客户端成熟加上团队在 ClickPipes 上的既有实践，降低了长期维护成本。
- **许可与扩展性**：Apache 2.0 加公开 issue 跟踪，意味着想支持 OSS 的团队可以直接在仓库里推进，而不必等官方排期。

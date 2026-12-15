# ClickPipes 的 MongoDB CDC connector 正式 GA

> 原文标题：MongoDB CDC connector for ClickPipes is now generally available
> 原文链接：https://clickhouse.com/blog/mongodb-cdc-connector-clickpipes-ga
> 发布日期：2026-11-04
> 原文作者：Marta Paes

---

## 核心要点

- ClickPipes 的 **MongoDB CDC connector** 正式 **General Availability**，累计为**数百家生产客户**搬运了**超过 1.5 PB** 数据。
- 新增**并行 snapshot**：按文档 `_id` 自动切分区间并发摄取，并按采样结果挑选均衡的分区边界，解决单线程初始加载慢的问题。
- 新增**结构化摄取模式（structured ingestion）**：采样集合推断 schema，把顶层字段映射成有类型的 ClickHouse 列；不匹配的字段落入 `_peerdb_malformed_data`，不丢数据。
- 生产可控性补齐：目标表可按其他 CDC 源那样分区 / 选排序键 / 排除字段，支持 **pre-images** 处理 delete 事件、源头过滤 delete 保留完整历史。
- 可观测性补上**资源利用率**与**复制延迟**两组指标：`source lag`、`destination lag`、`end-to-end lag` 三段拆解，可通过 ClickPipes UI 和 Prometheus endpoint 读取。
- 支持 **OpenAPI** 和 **Terraform**（provider **v3.14.0+**）；**2026 年 11 月 4 日**起开始计费，官方称比第三方 ETL 工具**便宜 5–10 倍**。

## 导读

这篇文章是 MongoDB CDC connector 的 GA 公告，但信息密度主要在「GA 之前补了哪几门课」上。开头先讲清一个现实：CDC connector 从来不是一上线就完事，改分片、批量删历史数据、字段意外为 null，都会在生产里真实发生；1.5 PB、数百家客户跑下来之后，才敢宣布 GA。正文依次展开四项新能力——并行 snapshot、结构化摄取、生产环境控制项、更好的可观测性，最后交代计费方式的切换。读完你能量化评估它相对 Fivetran 一类工具的替代成本，也能判断自己该用 JSON 模式还是结构化模式。

---

当初我们动手做 MongoDB 的 CDC connector 时，感觉像一记稳赢的全垒打：文档的半结构化特性正好配上 ClickHouse 的 native JSON 数据类型，ClickHouse 的列式架构带来最高 100 倍的查询提速，而基于 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 的持续复制意味着你能在几秒而不是几小时内从 MongoDB 的业务数据里拿到洞察。

但一个新的 CDC connector *从来*不是一记稳赢的全垒打。总会有人在业务高峰重分片（reshard）MongoDB 集群；总会有人为了执行保留策略一次性删掉几十亿条文档；总会有人断言某个字段绝不可能是 null。在**超过 1.5 PB** 数据、**数百家生产客户**之后，各种边界情况都撞过了，我们现在可以宣布：MongoDB CDC connector 正式 GA！

> *我们把原来基于 Fivetran 的批量管道换成了 MongoDB ClickPipes，把跨多个 MongoDB 集群的 250 个集合直接流进 ClickHouse Cloud。把数据分析平台重构成 ClickPipes + ClickHouse Cloud 之后，数据延迟降低了 90% 以上。这让我们的 Cue——面向一线招聘的 AI 平台——拿到新鲜数据，帮客户在几分钟内做出招聘和人力决策。* —— Nate Polek，Staff Data Engineer，[Fountain](https://clickhouse.com/blog/fountain-agentic-ai-for-high-volume-hiring)

[*现在注册 ClickHouse Cloud*](https://console.clickhouse.cloud/signup)*，试用 [ClickPipes 的 MongoDB CDC connector](https://clickhouse.com/cloud/clickpipes)！*

connector 利用 MongoDB 原生的 [Change Streams](https://www.mongodb.com/docs/manual/changestreams/) 接口，以低延迟捕获所有文档变更，保证 MongoDB 与 ClickHouse Cloud 之间接近实时的同步。这个组合为需要同时具备运维灵活性和分析性能的现代应用提供了一套有力的架构：MongoDB 集群继续专注于服务关键业务负载，复杂分析查询、报表和 BI 负载则交给 ClickHouse Cloud。

## GA 带来了什么 {#whats_new_in_ga}

### 并行 snapshot：更快的初始加载与重新同步

snapshot 是 CDC 管道保证数据一致性的关键操作，但它往往意味着要从生产集群处理并摄取几百 GB 的文档。你希望它*快*——这样你能快速上线、快速从故障中恢复，同时又希望对上游的影响尽可能小。

在这之前，MongoDB CDC connector 用单线程对每个集合做 snapshot，大集合的初始加载会慢到难以忍受。现在这已成为历史：ClickPipes **自动**按文档 ID（`_id`）把每个集合切成若干区间，再把工作分发出去，默认就让 snapshot *快*起来。

而且现实中的集合很少随时间均匀增长，所以 ClickPipes 会对每个集合做采样，挑出均衡的分区边界——即使你的数据是突发式到达或一次性大批量回填，也能拿到同样的加速效果。

> 💡 **译注**：这里「采样选边界」是并行 snapshot 能不能真加速的关键。如果只按 `_id` 的数值范围机械地切成 N 段，而数据恰好集中在某个区间（常见于单调递增的 ObjectId 生成、或某段时间的批量导入），那么 N 个线程里会有一个扛下绝大部分数据，其余线程早早空闲——并行度看着是 N，实际有效并行度接近 1。按采样结果挑边界，本质是让每个区间承载的文档数大致相等，把「按值域切」变成「按数据量切」。

### 结构化摄取模式

MongoDB 面向文档的模型会产生丰富的嵌套数据，传统 ETL 工具往往很难拆解。默认情况下，MongoDB CDC ClickPipes 把文档复制进 ClickHouse 的 native JSON 数据类型，保留原始结构，同时保证分析查询高性能、压缩高效，并能随 schema 演进保持完全灵活。如果你更看重灵活而非便利，这很棒——但它把扁平化 schema、抽取字段的活儿留给了你。

GA 之后，你可以选择让 ClickPipes 替你干这活。结构化摄取会采样你的集合、推断 schema，并在摄取时把**文档顶层字段**映射成有类型的 ClickHouse 列。结果是一张规整的强类型表，查询时不必再做类型转换或字段抽取；另外还有一些额外机制用来处理不符合推断 schema 的文档。

#### 例子：出现新的 JSON 字段

没有包含在初始 schema 里的字段，会被复制进 `_peerdb_malformed_data` 这个 JSON 列，以字段名为键并标记 `"unexpected_field": true`。这样你可以先访问这些值，之后再给目标表加列，而不用回填。

```json
{
  "year": {
    "unexpected_field": true,
    "value": 2019
  }
}
```

#### 例子：类型不匹配

不符合推断类型的值不会被丢弃，而是存进 `_peerdb_malformed_data` JSON 列，以字段名为键并标记 `"type_mismatch": true`。这样你依然可以查询它们，并回到源端修数据。

```json
{
  "year": {
    "type_mismatch": true,
    "value": "two thousand nineteen"
  }
}
```

未来我们会支持更复杂的扁平化（也就是不止顶层字段），持续推进 MongoDB CDC connector 的演进。

### 面向生产环境的更多控制

MongoDB 是无 schema 的，这让它在我们为其 CDC connector 提供与其他 connector 相同的某些功能时，带来了不同的挑战。为了让 MongoDB CDC connector 的功能集更接近 Postgres 和 MySQL CDC，这次 GA 包含：

* **目标表配置：** 有了结构化摄取，MongoDB 集合会以规整、类型明确的 ClickHouse 表落地，而不是单个 JSON 列。这意味着创建 ClickPipe 的流程现在为 MongoDB 提供了与其他 CDC 源同样细粒度的表配置：排除不需要的字段、给目标表做分区以便运维、按查询模式选择排序键。

* **删除事件处理：** 文档被删除时，MongoDB 默认只发送该文档的 `_id`，因此对于按主键以外的字段分区或排序的表，删除无法匹配到具体行。为避免这个问题，你现在可以按集合启用 [pre-images](https://www.mongodb.com/docs/manual/reference/method/db.collection.watch/#std-label-db.collection.watch-change-streams-pre-and-post-images-example)，让删除事件里带上完整文档值。如果你习惯在 MongoDB 里定期清数据以执行保留策略，现在也可以在源端过滤掉删除事件，而在 ClickHouse 里保留完整历史。

### 更好的可观测性，排障更容易

尽管 connector 从一开始就完整集成进了 ClickHouse Cloud 的体验，CDC ClickPipes 在可观测性方面是欠发达的：调试一条慢的 CDC pipe，过去多少要靠猜，或者开工单来确认瓶颈是在上游的 MongoDB、下游的 ClickHouse，还是中间某处。

GA 版本里，我们扩展了**内置指标与监控**，现在也会报告**资源利用率**和**延迟（lag）**。以下指标已可在 ClickPipes UI 和 [ClickHouse Cloud 的 Prometheus endpoint](https://clickhouse.com/docs/integrations/clickpipes/monitoring) 中获取：

#### 资源利用率

你现在可以独立排查 CDC ClickPipes 可能需要扩容的场景（比如 snapshot 期间或流量突发时），排除资源饱和作为复制延迟的根因，以及其他基础排障流程。

* **CPU usage：** 服务内所有 CDC ClickPipes 消耗的核数相对于分配量，*或者说 pull 和 push 进程此刻用了多少算力*。
* **Memory usage：** 服务内所有 CDC ClickPipes 消耗的内存相对于分配量，*或者说 pull 和 push 进程此刻占着多少 RAM*。
* **Network receive bandwidth：** pipeline 的入站吞吐，*或者说每秒从源端拉取多少数据*。

#### 复制延迟

现在也更容易判断数据的时效性，以及延迟是出在源端、ClickHouse 端，还是两者之间。

* **Source lag：** pull 进程落后 MongoDB Change Streams API 多远，*或者说一次变更在 MongoDB 发生到被 ClickPipes 拉取之间的时间*。
* **Destination lag：** 拉取到的变更落进 ClickHouse 需要多久，*或者说变更被拉取到在目标端可查询之间的时间*。
* **End-to-end lag：** 上面两个指标之和，*或者说从变更在 MongoDB 发生到它在 ClickHouse 出现所需的总时间*。

> 💡 **译注**：把 lag 拆成 source / destination 两段，价值在于**它把「该找谁」变成了一道减法题**。end-to-end lag 涨了而 source lag 平稳，说明 MongoDB 那头没问题，锅在 pull 之后的摄取与写入（常见原因是目标端 part 太多、合并跟不上、或副本资源打满）；反过来 source lag 自己在涨而 destination lag 正常，就得去看 MongoDB 侧的 change stream 游标是不是落后了—— oplog 窗口太小导致游标失效是典型原因。只有一个总 lag 数字时，这两种情况看起来完全一样。

### Terraform 与 OpenAPI 支持

ClickOps（也就是在界面上点按钮）对上手很有用，但管生产部署的团队需要 Terraform 这类标准工具，以安全、确定、可版本控制的方式创建和管理资源。和其他 ClickPipe 类型一样，MongoDB CDC ClickPipes 可以通过 [Open API](https://clickhouse.com/docs/integrations/clickpipes/programmatic-access/openapi) 和 [Terraform](https://clickhouse.com/docs/integrations/clickpipes/programmatic-access/terraform)（[v3.14.0+](https://github.com/ClickHouse/terraform-provider-clickhouse/releases/tag/v3.14.0)）管理。如果你想把现有的 ClickPipes 纳入源码管理，可以按[这篇博客](https://clickhouse.com/blog/terraform-ga#how-to-import-existing-clickpipes)里的步骤把这些资源导入 Terraform state。

---

把 MongoDB CDC connector 打磨到 GA 就绪，所需的开发工作远超一篇博客能容纳的量（甚至还有外部贡献——感谢 **Abhash Solanki** [在删除事件 pre-image 复制上的工作](https://github.com/PeerDB-io/peerdb/pull/4844) 🫡）。如果你想看得更细，我们建议直接让你的 agent 去读 [PeerDB 仓库](https://github.com/PeerDB-io/peerdb)，那里有完整的变更概览。

## 计费 {#pricing}

作为这次转换的一部分，MongoDB CDC ClickPipes 的计费已于 **2026 年 11 月 4 日**生效，会体现在你 ClickHouse Cloud 账户的下个账单周期里。这个 connector 采用基于数据量的可预测定价模型，每个服务有一笔固定的计算成本，由该服务内*任何*类型的全部 CDC ClickPipes 共享。MongoDB CDC connector 比使用第三方 ETL 工具**成本效益高 5–10 倍**，这也体现了我们让 ClickPipes 成为连接 ClickHouse Cloud 与各类数据源的顺畅且可负担方案的承诺。更多细节见 [ClickPipes 计费文档](https://clickhouse.com/docs/products/cloud/reference/billing/clickpipes/clickpipes-for-cdc)。

## 开始使用 MongoDB CDC connector {#getting_started_with_the_mongodb_cdc_connector}

MongoDB CDC connector 面向新老 ClickHouse Cloud 客户开放，覆盖所有服务等级。开始使用：进入 ClickHouse Cloud 控制台的 *Data Sources* 标签页，填好 MongoDB 集群的连接信息，就可以用了！

[在 YouTube 上观看](https://youtube.com/watch?v=3i13I4V5QIs)

逐步说明、常见问题和容易踩的坑，见 [MongoDB ClickPipes 文档](https://clickhouse.com/docs/integrations/clickpipes/mongodb)。

---

## 今天就来试用 MongoDB CDC connector

准备好加速 MongoDB 数据上的分析了吗？现在就试用 MongoDB CDC connector，体验与 ClickHouse Cloud——全球最快的分析数据库——原生集成的全托管方案。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-2875-try-the-mongodb-cdc-connector-today-sign-up&utm_blogctaid=2875)

---

## 总结

- **GA 的三项主力是并行 snapshot、结构化摄取、lag 三段拆分**：分别对应「初始加载太慢」「字段还要自己抽」「延迟不知该找谁」这三个 Private Preview 阶段最常被吐槽的点。
- **结构化摄取不是无损默认值，而是一种取舍**：换来强类型表和免 cast 的查询，代价是 schema 要在摄取时推断；推断不到的东西不会丢，但会沉到 `_peerdb_malformed_data` 里——上线后要定期查这个列，否则「数据没丢」只是字面意义上的没丢。
- **delete 事件是 MongoDB CDC 特有的坑**：默认只发 `_id`，按非主键分区 / 排序的表就匹配不到行。要靠 pre-images 或「源端过滤 delete」二选一，两者对历史数据的语义完全不同，选之前先想清楚你要的是「同步现状」还是「保留全历史」。
- **Terraform 支持从 v3.14.0 起步**，低于这个版本的 provider 管不了 MongoDB ClickPipes；已经手工建好的 pipe 可以 import 进 state，不必重建。
- **计费已经生效（2026-11-04）**，按数据量计价、计算成本按服务共享；官方给的对照是第三方 ETL 的 1/5 到 1/10，但迁移前应拿自己的日增量核算一遍，而不是直接套用这个倍数。

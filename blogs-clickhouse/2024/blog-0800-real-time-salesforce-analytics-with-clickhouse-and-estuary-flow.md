# 用 ClickHouse 与 Estuary Flow 做 Salesforce 实时分析

> 原文标题：Real-time Salesforce analytics with ClickHouse and Estuary Flow
> 原文链接：https://clickhouse.com/blog/real-time-salesforce-analytics-with-clickhouse-and-estuary-flow
> 发布日期：2024-09-24
> 原文作者：Estuary

---

## 核心要点

- ClickHouse 的 ClickPipes 主打高吞吐的基础设施类数据源（Kafka、对象存储、Postgres），SaaS 业务源（Salesforce、Netsuite 等）则交由 Estuary Flow 这类数据集成平台承担。
- 关键在于 Estuary 的 Dekaf：它是一层 Kafka API 兼容层，把 Estuary 的 collection 直接暴露成 Kafka topic，并提供 schema registry，因此 ClickPipes 无需任何定制代码就能把它当作 Kafka 源读。
- 连接参数只有一组：broker 地址 `dekaf.estuary.dev`、安全协议 `SASL_SSL`、SASL 机制 `PLAIN`、用户名留空、密码用 Estuary refresh token。
- 五个直接收益：省掉 Kafka 与 Debezium 这类中间件、exactly-once 语义、两边架构都可横向扩、运维复杂度下降、可复用 Estuary 的数百个连接器。
- 整条链路的顺序是：Estuary 侧配置 Real-time Salesforce capture → 选择对象 → Dekaf 自动暴露 topic → ClickHouse 建 ClickPipe → 起管道后几秒内即可查数。

## 导读

Salesforce 的数据要进 ClickHouse 做实时分析，过去得自己写同步代码或者搭 Debezium + Kafka 的中转链路，而这恰恰是 ClickPipes 没有覆盖的部分。本文给出的答案是：让 Estuary Flow 负责「从几百个 SaaS 与数据库源里把变更抓出来」，再用它的 Dekaf 把结果伪装成 Kafka，于是 ClickHouse 侧只看到一条普通的 Kafka 管道。全文含一份从零到能跑查询的九步操作清单，以及每个连接参数的确切取值。读完你能判断这条链路是否适合自家场景，也能照着把 Salesforce 的 Accounts / Contacts / Opportunities 接进来。

---

![estuary_clickhouse.png](https://cms.clickhouse-dev.com:1337/uploads/estuary_clickhouse_700b6a02ff.png)

[实时处理与分析数据](https://clickhouse.com/engineering-resources/what-is-real-time-analytics)的能力，已经成为各行业企业的一项关键需求。高性能列式数据库管理系统 ClickHouse，加上健壮的数据集成平台 Estuary Flow，共同构成了一套实时分析平台，可以从数百个数据源摄取并转换数据。

本文详细探讨这两项技术如何通过 [Estuary Flow](https://estuary.dev/) 的 Dekaf 完成集成。我们还会给出一个动手示例，展示如何基于 Salesforce 数据搭建一条实时分析管道。

## ClickHouse 的能力

ClickHouse 因为在大型数据集上处理分析查询的极快速度而广受欢迎。它的列式存储格式与并行化查询执行，使其非常适合实时分析负载。最近，ClickHouse 通过 ClickPipes 增强了能力——这是一个简化数据摄取的集成引擎，主要面向从 Kafka、对象存储、Postgres 等基础设施软件加载大型数据集。为了聚焦高吞吐，ClickPipes 把那些自带 API、更细碎的业务数据源的集成工作，交给自定义代码或 Estuary 这类数据集成平台。

## Estuary Flow：补上缺口

ClickHouse 与 ClickPipes 提供了分析算力和高吞吐摄取能力，但数据管道中还有一个关键挑战由 [Estuary Flow](https://estuary.dev/) 来解决：无缝对接数百个实时数据源。Estuary Flow 支持非常广泛的数据源，包括 MongoDB、MySQL、Oracle 这类数据库的 CDC，以及 Netsuite、Salesforce 这类 SaaS 平台——这些正是 ClickPipes 不重点关注的对象。

过去，要把这些五花八门的数据源接进 ClickHouse，需要写自定义代码，或者做更复杂的配置并引入 Debezium 之类的额外服务。这种复杂度常常造成瓶颈，抬高基础设施复杂度，也增加了出错概率。而 Estuary Flow 推出的 Dekaf——一层 Kafka API 兼容层——极大简化了这个过程。

## Dekaf 是什么？

[Dekaf](https://docs.estuary.dev/guides/dekaf_reading_collections_from_kafka/) 是 Estuary Flow 的创新方案，让消费者可以像读 Kafka topic 一样读取 Estuary Flow 的 collection。它还提供用于管理 schema 的 schema registry API，从而与既有的 Kafka 工具与工作流无缝集成。

工作方式如下：

1. **用 Estuary Flow 连接你的数据源：** 使用 Estuary 的连接器实时捕获来自 Salesforce 等数据源的事件。
2. **把 Dekaf 当作 Kafka 兼容端点：** Dekaf 充当内置的 Kafka 端点，让 ClickHouse 可以直接从 Estuary Flow 的 collection 读数据。
3. **把数据直接摄取进 ClickHouse：** ClickHouse 通过 ClickPipes 连接 Estuary Flow，实现顺畅的实时摄取。

这套集成让你能用一条精简的架构搭出健壮的实时分析应用。把 Estuary Flow 与 ClickHouse 组合起来，你可以快速扩展分析能力，满足现代数据驱动型应用的要求。

{{< figure src="/images/posts/clickhouse/blog-0800-real-time-salesforce-analytics-with-clickhouse-and-estuary-flow/01-flow.svg" caption="链路全貌：Estuary Flow 负责从 Salesforce 这类 SaaS 源捕获变更并落地成 collection，Dekaf 把 collection 暴露为 Kafka topic，ClickHouse 端只配置一条普通 Kafka 的 ClickPipe，两侧因此都不需要写定制同步代码。" >}}

## 这对 ClickHouse 用户有什么好处？

Dekaf 与 ClickHouse 的集成带来几个明显优势：

1. **简化数据摄取：** 有了 Dekaf，ClickHouse 用户可以直接从 Estuary Flow 支持的数百个实时源摄取数据，不需要中间系统。
2. **投递保证：** Estuary Flow 保证 exactly-once 投递语义，维护实时数据流的完整性。
3. **可扩展性：** 该集成同时利用 Estuary Flow 与 ClickHouse 的可扩展架构，即使面对苛刻负载也能保证高吞吐与低延迟。
4. **更低复杂度：** 省掉 Kafka、Debezium 这类额外服务后，整体系统更精简、更易管理。
5. **更广的源支持：** ClickHouse 用户现在可以用上 Estuary Flow 庞大的连接器库，可对接的数据源范围显著扩大。

## 用 ClickHouse 与 Estuary Flow 实现实时 Salesforce 分析

下面看看搭建这套强力集成需要哪些步骤。

### 配置 Real-time Salesforce 连接器

1. 进入你的 Estuary Flow 控制台，搜索 Real-time Salesforce capture 连接器。

![estuary_step_1.png](https://cms.clickhouse-dev.com:1337/uploads/estuary_step_1_ef1861ff89.png)

2. 填入 Salesforce 凭据并授予必要权限。

![estuary_step_2.png](https://cms.clickhouse-dev.com:1337/uploads/estuary_step_2_19dc6bc316.png)

3. 选择想要流式同步的 Salesforce 对象（例如 Accounts、Contacts、Opportunities）。

![estuary_step_3.png](https://cms.clickhouse-dev.com:1337/uploads/estuary_step_3_3ccf66c2e4.png)

4. 用 Dekaf 把你的 Estuary Flow collection 暴露成 Kafka 兼容的 topic。

好消息是这一步什么都不用配——Dekaf 会自动把此刻正从 Salesforce 水合（hydrate）过来的 collection，通过一套 Kafka API 兼容接口暴露出来。连接信息如下：

* Broker 地址：`dekaf.estuary.dev`
* Schema Registry 地址：`https://dekaf.estuary.dev`
* 安全协议：`SASL_SSL`
* SASL 机制：`PLAIN`
* SASL 用户名：`{}`
* SASL 密码：`Estuary Refresh Token`（在控制台里[生成](https://docs.estuary.dev/guides/how_to_generate_refresh_token/)一个 refresh token）
* Schema Registry 用户名：`{}`
* Schema Registry 密码：`同上，使用同一个 Estuary Refresh Token`

### 在 ClickHouse 里配置 ClickPipes

要配置 ClickHouse 通过 ClickPipes 从这些 collection 摄取数据：

5. 选择 Apache Kafka 作为数据源

![estuary_step_5.png](https://cms.clickhouse-dev.com:1337/uploads/estuary_step_5_fc540360af.png)

6. 用上一步的连接信息配置对 Estuary Flow 的访问。

![estuary_step_6.png](https://cms.clickhouse-dev.com:1337/uploads/estuary_step_6_79c43fd947.png)

7. 确认进来的数据能被正确解析。

![estaury_step_7.png](https://cms.clickhouse-dev.com:1337/uploads/estaury_step_7_e57ea74846.png)

8. 启动集成，等待 ClickPipe 就绪，这通常只需要几秒钟。

![estuary_step_8.png](https://cms.clickhouse-dev.com:1337/uploads/estuary_step_8_091ad7b9a1.png)

9. 开始在 ClickHouse 里分析你的实时数据！写个简单查询，看看能不能算出 2024 年所有已成交商机的金额。

![estuary_step_9.png](https://cms.clickhouse-dev.com:1337/uploads/estuary_step_9_a88c9a77e9.png)

> 💡 **译注**：Dekaf 的价值不在于「又造了一个 Kafka」，而在于绕开了取数侧最难统一的那一段。ClickPipes 只需实现一次 Kafka 协议，就能对接任意符合该协议的源；Estuary 则只需把几百个连接器的输出都收敛到 collection 这一种抽象上。两个各自只做单向适配的系统，在 Kafka 协议这个公共边界上对上了——这正是为什么整条链路里没有出现一行用于同步 Salesforce 的代码。

## 结论

由 Dekaf 促成的 ClickHouse 与 Estuary Flow 集成，标志着实时分析能力向前迈出的一大步。把 ClickHouse 的分析实力、Estuary Flow 的广覆盖数据源，以及 Dekaf 的无缝集成结合起来，组织如今可以前所未有地轻松实现健壮、可扩展且高效的实时分析方案。

随着数据在体量与速度上持续增长，这套集成为企业提供了一套有力的工具箱，帮助它们在数据驱动的世界里保持领先，把实时洞察转化为可执行的策略。

---

## 总结

- **分工边界清晰**：ClickPipes 管基础设施类大吞吐源，Estuary Flow 管带自有 API 的 SaaS 业务源，Dekaf 是两者之间的协议适配层。
- **配置成本几乎为零**：Dekaf 侧不需要任何配置，ClickHouse 侧只需按一组固定的 Kafka 连接参数建 ClickPipe；用户名留空、密码用 refresh token 是个容易踩的细节。
- **exactly-once 由上游保证**：这里的投递语义来自 Estuary Flow 而非 ClickHouse，判断数据是否会重复要看上游的语义承诺。
- **真实收益是去掉中间件**：省掉 Kafka 与 Debezium 意味着少两套要运维、要监控、要对齐版本的组件，而不是少一次网络跳转。
- **适用场景**：需要把 Salesforce、Netsuite 这类 SaaS 数据与已有分析数据放在一起做实时查询，且不愿为此维护一条自研同步链路。

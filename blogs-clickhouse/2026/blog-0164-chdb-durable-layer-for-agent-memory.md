# chDB Durable Layer：为 agent 记忆加一层持久化

> 原文标题：chDB Durable Layer for agent memory
> 原文链接：https://clickhouse.com/blog/chdb-durable-layer-for-agent-memory
> 发布日期：2026-09-28

---

## 核心要点

- 问题起点很具体：chDB 的 agent 记忆活在一台笔记本的 MergeTree 目录里，一旦要出现在 CI、一次性沙箱或第二台机器上，本地磁盘假设就崩了。
- 加 ClickHouse server 后端能解决可移植性，但把最想要的「召回是本地函数调用」变成了带凭据管理、连接管理和远端延迟的网络往返。
- chDB Durable Layer 的形态是**本地工作副本 + 桶内权威副本**：每个对象是一个完整的 chDB 数据库，按名字在 namespace 里打开，单写者、可恢复。
- 五个部件定义了契约：本地 MergeTree 工作副本、对象存储作为权威状态、`flush()` 作为持久化边界、`checkpoint()` 折叠日志、`head.json` 加条件写构成租约。
- 边界很明确：单写者、WAL 重放的是写语句（所以语句必须确定性，避免 `INSERT` 里调 `now()`）、不是 OLTP 数据库也不是 Postgres 替代品。
- 压缩实测：1.45 GB 的 Claude Code 转录样本、213,721 行进 MergeTree 后，`ZSTD(3)` 压到 521 MiB、`LZ4` 压到 991 MiB；截图只占 0.8% 的行却占约三分之二的字节，所以二进制 blob 应该外置。

## 导读

agent 记忆有个尴尬的中场：本地嵌入式数据库够快但绑死一台机器，服务端数据库可移植却把每次召回都变成网络请求。这篇讲的正是这个夹缝里的一种形状——chDB Durable Layer，让一个嵌入式分析数据库的状态能活过创建它的那台主机。文章先诚实盘点现有五种做法（SQLite checkpointer、SQLite + Litestream、Postgres/pgvector、Cloudflare Durable Objects、本地 OLAP）各自解决哪一段、留下什么缺口，然后给出自己的五部件契约和硬性边界，最后用四个真实项目（ClickMem、Maple Local、ReplayHouse、vcfclick）说明这个形状不只适用于 agent 记忆。

---

![](https://clickhouse.com/uploads/chdb_durable_architecture_clickhouse_c9afa6fa49.jpg)

## 没有跟着我们一起回来的状态 {#the_state_that_did_not_come_back_with_us}

事情的起点是这样的。

我们在 chDB 之上构建 agent 记忆，chDB 是一个由 ClickHouse 驱动的嵌入式 SQL OLAP 引擎。一个编码 agent 在一台笔记本上跑了几周，它内嵌的 chDB 悄悄积累了大量状态：项目规则、用户偏好、被修订过两次的决策、这些决策背后的原始转录，以及记录哪些记忆在哪些任务中被召回的 trace。这套设置运行得很好。召回是一次本地查询，没有任何数据需要离开这台机器。

然后故事不再只是一台笔记本了。同一份记忆需要出现在 CI 里、出现在一小时后可能就消失的沙箱里、也出现在第二台笔记本上。这时本地磁盘假设开始伤人：记忆活在某一块磁盘上的一个 MergeTree 目录里，而那块磁盘在别处不存在。

我们的第一个修法是加一个 ClickHouse server 后端。这解决了可移植性，但它破坏了最喜欢的那一部分：召回是一个本地函数调用，而不是一次网络往返。现在每次工具调用都要为凭据、连接管理和远端延迟付账。过去只是个目录的东西，现在需要跑一个服务或者租一个服务。

于是在本地单机存储和云端数据库服务器之间留下了一道缝隙。对 agent 记忆，我们想要更轻的东西：一种把可恢复的分析状态发布到我们自己拥有的存储里的方式，既不让每次召回都变成远端查询，也不要求用户去运维一个服务器。

需求变得很简单：我们需要一个本地分析数据库，它的状态能活过创建它的那台主机。这就是 chDB Durable Layer 解决的问题：围绕 chDB 的一层小型持久化层，把可恢复状态放在对象存储里。

## 今天人们通常怎么存 agent 记忆 {#how_people_usually_handle_agent_memory_today}

在深入 chDB Durable Layer 之前，先看看 agent 记忆今天通常是怎么存的会有帮助。下面这些选项都不算错。每一个都擅长问题的一部分，而那些缺口恰好定义了 chDB Durable Layer 的空间。

**嵌入式键值状态：SQLite checkpointer 和简单的记忆存储。** 这是常见且合理的起点。LangGraph 有 `SqliteSaver`，OpenAI Agents SDK 有 `SQLiteSession`。这个模式下，本地存储跨会话保留运行时状态和小事实，agent 就能从中断处继续。这些系统小、有事务、可嵌入、且成熟。

不匹配出现在「记忆变成历史」的时候。我们想问一条记忆从哪来、哪份转录支撑了它、它替代了哪个更早的信念、哪些召回从未起作用、以及一次失败的工具调用有没有造成坏状态。这些问题需要过滤、分组、排序、join、审计轨迹和批量召回。它们是对 append-only 的记忆、trace 和对话历史的 OLAP 问题。SQLite 能存 checkpoint，但它不是我们想要的分析这段历史的那种形状，而且它仍然倾向于绑定在一台机器上的某个文件或目录。

**复制的本地 SQLite：SQLite 加 Litestream。** Litestream 是一个 SQLite 的复制工具：它持续把 WAL 文件复制到对象存储，于是新进程可以从桶里恢复数据库。这修掉了 SQLite 的单盘问题。但它仍然留给你一个行存数据库和一个要跑起来的复制进程。

**服务端数据库或记忆平台：Postgres、pgvector、服务端 ClickHouse、Letta、mem0 Platform、Zep Cloud。** 对团队规模的部署、多写者和共享服务，这往往是正确答案。你获得共享访问、集中运维和真正的并发。代价是 agent 现在依赖一个远端服务：网络调用、凭据、连接管理，以及一个得有人来运维的系统。对于一个主要在一台机器上工作的单用户或单项目记忆来说，仅仅为了留一份可恢复副本，这可能是过重的基础设施。

**厂商自有的持久状态：Cloudflare Durable Objects。** Durable Objects 的形状很优雅：每个对象有身份、单线程执行、以及绑定的持久化存储。那个身份加上单写者模型很接近我们想要的东西。取舍是厂商耦合和更不透明的存储：对象活在平台边界之后，而且这个模型更接近应用状态而不是嵌入式列式分析。

**本地嵌入式 OLAP 数据库：DuckDB 或 chDB。** 本地 OLAP 快、无服务器、用起来舒服。这正是我们想保留的热路径。剩下的问题就是开启这个故事的那个：状态仍然只是某块磁盘上的一个目录。

| 选项 | 计算在哪运行 | 持久性 | 运维负担 | 写者 | 分析能力 |
| --- | --- | --- | --- | --- | --- |
| SQLite agent checkpointer / 记忆存储 | 进程内 | 本地文件 | 无 | 单进程 | 无分析型历史扫描 |
| SQLite + Litestream | 进程内 | WAL 复制到对象存储 | Sidecar、PVC / StatefulSet | 单进程 | 仍是 OLTP；行存加 sidecar |
| Postgres / pgvector / 服务端 ClickHouse / 托管记忆服务 | 远端服务 | 由服务负责 | 跑或租一个服务；热路径跨网络 | 多 | 需要服务器；热路径跨网络 |
| Cloudflare Durable Objects | 平台内部 | 由平台负责 | 平台绑定 | 每对象单写者 | 绑定平台；非列式 |
| DuckDB / chDB 在本地磁盘 | 进程内 | 本地磁盘 | 无 | 单进程 | 绑死一块磁盘 |
| chDB Durable Layer | 进程内 | 你自己的对象存储，配合显式 `flush()` / `checkpoint()` | 一个桶 | 每对象单写者，由租约强制 | 完整列式 OLAP，状态可恢复 |

最后一行就是缺失的那个形状：保留进程内 OLAP 热路径，把权威副本放进你自己拥有的存储，同时避免数据库服务器、PVC 或 sidecar。

## chDB Durable Layer：本地工作副本，桶内权威副本 {#the_chdb_durable_layer_local_working_copy_authoritative_bucket_copy}

![](https://clickhouse.com/uploads/chdb_durable_backend_tier_clickhouse_2b3a866073.jpg)

chDB Durable Layer 是一个可寻址、单写者、可恢复的嵌入式分析对象。每个对象是一个完整的 chDB 数据库。你在一个 namespace 里按名字打开它，在本地查询它，并自行决定本地状态何时变成持久的。

安装 chDB 4.4 或更高版本并加上 durable extra。这包含 S3 后端。GCS 和 Azure Blob 使用单独的 extra。

```bash
pip install "chdb[durable]"
```

下面的时序图展示了 Durable 如何备份本地状态、并在另一台机器上恢复它：

![](https://clickhouse.com/uploads/durable_object_flow_clickhouse_dc2171fa7b.jpg)

{{< figure src="/images/posts/clickhouse/blog-0164-chdb-durable-layer-for-agent-memory/01-flow.svg" caption="Durable Layer 的三段边界：热查询留在进程内的 MergeTree 工作副本，flush() 才把写入发布到桶，checkpoint() 折叠 WAL，新主机按名字打开同一个对象完成恢复。" >}}

### 端到端示例：写入与恢复 {#end-to-end-example-write-and-recover}

![](https://clickhouse.com/uploads/durable_write_restore_demo_clickhouse_f08f38d5ff.jpg)

接口很小，一共五个部分。

| 部件 | 作用 |
| --- | --- |
| ● 本地 MergeTree 工作副本 | 查询针对本地磁盘上的一个嵌入式 chDB 数据库运行，所以热路径不需要远端往返。chDB 使用与 ClickHouse Local 相同的磁盘格式，所以这个工作副本就是一个普通的 ClickHouse 数据库目录，不是私有格式的缓存。见 [chDB 加入 ClickHouse 家族](https://clickhouse.com/blog/chdb-joins-clickhouse-family)。 |
| ● 对象存储作为权威状态 | 真正算数的那份副本活在你自己的桶里。`s3://` 是主要后端。`chdb[durable]` 会安装 boto3，支持条件 `PutObject` 的 S3 兼容存储可以通过 `CHDB_DURABLE_S3_ENDPOINT` 使用。`gcs://` 由 `chdb[durable-gcs]` 提供，带 GCS 的 generation 前置条件。`azure://` 由 `chdb[durable-azure]` 提供，使用 Azure ETag。`local:` 用于开发和单机使用。 |
| ● `flush()` 是持久化边界 | 写入在应用要求发布之前都留在本地。当 `flush()` 返回时，它覆盖的那些写入已经到达对象存储。这个边界由应用决定，对细小的连续写入尤其重要。 |
| ● `checkpoint()` 折叠日志 | 两次 checkpoint 之间，持久状态由一个基础快照加 WAL 构成。`checkpoint()` 写出新的基础快照，于是下一次打开不必回放很长的日志。 |
| ● `head.json` 加条件写构成租约 | 每个对象在桶里有一条 head 记录。针对该记录的 compare-and-swap 写入用来获取并推进所有权，从而提供单写者租约和 fencing 语义。两个进程不该同时认为自己拥有同一个嵌入式数据库。 |

这些边界值得讲清楚：

- 它是单写者的。对「每个用户或每个项目一个大脑」来说，这是一个有用的性质。对共享的团队数据库来说，它是错的工具。
- V1 的 WAL 重放的是**写语句**，所以这些语句必须是确定性的。在 `INSERT` 里调用 `now()` 就是典型的要避免的写法。
- 它不是 OLTP 数据库，也不是 Postgres 的替代品。高频点更新和多写者事务属于别的系统。

> 💡 **译注**：为什么 V1 的 WAL 重放「语句」而不是「页」会成为一条硬约束？因为重放语句意味着恢复时会重新执行一遍 SQL，而任何非确定性的表达式都会在重放时算出不同的值——`now()`、`rand()`、`generateUUIDv2()` 都会让这条记忆在恢复后悄悄变样。相比之下，Postgres 的 WAL 记录的是数据页的物理变化，所以天然确定。选「逻辑日志」换来的是 WAL 体和可读性，付出的代价就是写语句必须可重放；这也是为什么这一层只适合 append-only 的记忆表，而不适合作为通用数据库的持久化方案。

## 不止是又一个存储后端 {#more_than_another_storage_backend}

如果唯一需求是「把这个 checkpoint 存起来」，SQLite 已经做到了。再加一个后端本身并不有趣。

chDB Durable Layer 带来的是一个此前缺失的部署形状：嵌入式 OLAP 跑在一个可恢复的工作副本上，权威副本放在你自己拥有的存储里，中间没有服务。

- 本地计算：热查询留在 agent 进程内部。
- 分析型布局：MergeTree 适配压缩的 append-only 历史、批量召回、过滤、聚合和向量辅助检索。
- 可移植的持久性：同一个对象可以在另一台笔记本、CI 里、或一个短命沙箱里恢复。
- 显式控制：应用决定何时调用 `flush()`、何时调用 `checkpoint()`。
- 无需运行服务：没有数据库服务器、没有 PVC、没有复制 sidecar。

SQLite 让本地状态不消失。chDB Durable Layer 让本地**分析型**状态可恢复，同时仍然让 agent 在本地分析它。

## 这在实践中给你什么 {#what_this_buys_you_in_practice}

在构建 chDB Durable Layer 的过程中，有三个性质反复作为「它适合 agent 记忆」的理由出现。

**热查询留在本地；只持久化决策。** 重的分析工作留在 chDB 进程内。Durable Layer 只发布值得跨机器携带的状态：已提交的记忆、修订、checkpoint，以及它们背后的证据。

chDB cookbook 的 [Deploy a chDB analyst](https://github.com/chdb-io/cookbook/tree/main/serverless-analyst) recipes 展示了这套运行模型如何横跨 Lambda、Lambda MicroVMs、Cloud Run、Azure Container Apps 和 E2B：agent 运行时可以被创建、恢复、暂停、销毁，生命周期成本在秒级或亚秒级，所以计算实例不必是那个持久的东西。在我们的[本地 vs 远端基准](https://github.com/auxten/agent-local-vs-remote)中，本地查询比远端查询快 58 倍，这是论点的另一半：热召回不该变成一次远端数据库往返。

![](https://clickhouse.com/uploads/durable_serverless_latency_clickhouse_fixed_feb12b721c.jpg)

**append-only 的记忆压缩得很好。** agent 记忆主要是 append-only 的 JSONL：消息、工具调用、工具结果、token 计数、修订和证据。在一个小型本地实验中，一个 1.45 GB 的 Claude Code 转录样本共 213,721 行，加载进 MergeTree 后，用 `ZSTD(3)` 变成 521 MiB，用 `LZ4` 变成 991 MiB。

文本压缩得很好。昂贵的是截图：它们只占 0.8% 的行，却占了这份样本约三分之二的字节。这就是为什么二进制 blob 应该放在表外，表里只保留类型化的引用列。

![](https://clickhouse.com/uploads/durable_transcript_compression_clickhouse_fixed_e15b49a194.jpg)

**先查原始 JSONL，再做建模。** chDB 可以直接查询 `file(..., JSONAsString)`，所以你可以在决定 schema 之前先翻一遍转录。这在早期很有用：统计事件类型、搜工具名、找昂贵的调用，然后把项目、时间戳、模型、工具、token 和成本这些重复出现的字段提升成类型化的 MergeTree 列。

下面两张查询卡片展示了形状：一条查询对原始事件类型做分组，另一条在同一个 JSONL 语料上直接检索，不需要任何导入步骤。

![](https://clickhouse.com/uploads/durable_raw_jsonl_query_card_clickhouse_d2ea59f42d.jpg)

**别人也注意到了同一个模式。** Subara3 的 [`ccsql`](https://github.com/Subara3/ccsql) 把 Claude JSONL 加载进类型化的 MergeTree 表，并输出成本、工具、缓存、会话和热力图报告；[`claude-scope`](https://github.com/Wachynaky/claude-scope) 把 Claude 历史变成一个本地仪表盘。这些项目展示的是摄入与查询这一侧；Durable 为生成的 MergeTree 状态补上可移植层。

## 最佳实践 {#best_practices}

这些模式来自构建这套系统的过程，也来自下面提到的这些项目。

**把记忆建模成 append-only 的表，而不是一个文档。** 有用的表包括：`memories` 存当前信念，`memory_history` 存修订行，`raw_evidence` 存冷转录和工具输出，`recall_traces` 存召回了什么以及是否有帮助，`conflicts` 存语义接近但互相矛盾的行走，以及 `tool_events`。用 `version` 或时间戳追加行。用标记做软删。用 `ORDER BY version DESC LIMIT 1 BY memory_id` 推导当前状态。[agent local data engine](https://clickhouse.com/blog/chdb-agents-local-data-engine) 那篇帖子给出了当前状态查询、全历史查询和时点查询。

**原始证据保持冷而压缩，把 blob 挡在外面。** 把转录和工具输出放进 `raw_evidence`，带 `CODEC(ZSTD(3))`。文本一般压缩 4 倍左右，而热路径不会读它。截图和其他二进制负载应该放在外部桶里，表里只存 key。否则它们会支配每一次 checkpoint。用于过滤和分组的列应当类型化，合适的地方用 `LowCardinality`，这样热查询不必碰 JSON。

**在成批量的批次之后 flush，而不是每行都 flush。** agent 的写入常常是小事件流。让工作副本吸收它们，然后在边界处调用 `flush()`，比如一个任务结束、一个工具循环结束、或者提交了 N 条记忆之后。两次 flush 之间的间隔就是你愿意接受的数据丢失量。

**在压缩点做 checkpoint。** 好的 checkpoint 时机包括：批量导入之后、大量修订之后、长会话结束时、或者把一个对象交给另一台主机之前。新鲜的基础快照让下一次打开更快，也让日志更短。

**每个对象名只用一个写者。** 租约强制了这一点，应用也应当顺势而为。如果两个 worker 必须并发写，用两个对象，或者用服务端数据库。

**每个用户或每个项目用一个 namespace。** `Namespace("s3://bucket/agent-memory", owner=...)` 配上 `user-123` 或 `org/repo` 这样的对象名，能让失败域变小，让删除变成一次前缀操作，也为之后列出或查询对象留出空间。

**知道什么时候该用服务器。** 如果你需要多写者协作、来自多客户端的亚毫秒点更新、比本地磁盘更大的工作集，或者集中式的合规控制，那就用服务端 ClickHouse 或 Postgres。SQL 和 MergeTree 布局仍然可以沿用，`remote()` 给你一条不重写应用的迁移路径。

## 示例：ClickMem {#example_clickmem}

![](https://clickhouse.com/uploads/chdb_durable_use_cases_humanized_clickhouse_b354bc3931.jpg)

[ClickMem](https://github.com/auxten/clickmem) 是把这个工作推到聚光灯下的项目，也是 Durable 用例最清晰的示例。

ClickMem 刻意避免把自己变成一个「聊天记录向量数据库」。没有任何东西会自动变成记忆。一条事实只有在用户或 agent 用 `clickmem_remember` 显式提交时，或者 `AGENTS.md` 和 `.cursor/rules/*.mdc` 这类精编文档被导入时，才会进入存储。原始转录作为冷证据保留：可搜索、可审计，但不作为记忆注入上下文。在此之上是一个信念修订模型，含五种操作：expand、revise、contract、reinforce、refuse。当一条新记忆在语义上接近某条已有记忆但与之相左时，两行都被标记为冲突，直到有人解决它。每次召回都可以产生一条 trace，解释某个结果为什么匹配。

从数据建模的角度看，这恰好就是上文描述的那组表：已提交的记忆、修订历史、冷转录、冲突行、召回 trace，外加项目、隐私和标签的 scope。ClickMem 的仪表盘回答的是历史问题。这个信念如何演化？哪些冲突还开着？这次召回为什么匹配？是哪份转录产生了这条记忆？这就是为什么它跑在 chDB 和 MergeTree 上，而不是键值存储上。

今天 ClickMem 有两种存储模式。单机或局域网共享的主机使用 `~/.clickmem/data` 下嵌入式的 chDB。多设备可以通过 ClickHouse server 共享记忆。它还有 `export` / `import`（含 embedding），可以手工搬走一个大脑。

chDB Durable Layer 在这两者之间加了第三种形状。热路径保持嵌入式，召回仍然是本地查询。每个用户或项目的权威副本活在那个用户自己的桶里。同一个对象之后可以在另一台笔记本上打开，在一个需要项目规则的 CI 任务里打开，或者在一个一小时后就会消失的沙箱里打开。每批已提交记忆之后 flush，导入和冲突解决轮次之后 checkpoint，每个项目用一个对象。这样记忆存储就不再依赖它最初被构建的那台机器。

## 同一个问题的另外三种形状 {#three_other_shapes_of_the_same_problem}

agent 记忆是最明显的例子，但只要一个嵌入式分析数据库不再是一次性缓存，这个模式就会出现在任何地方。

[**Maple Local**](https://maple.dev/docs/local-mode)**：本地优先的可观测性。** Maple Local 接收 trace、日志和指标，内嵌 chDB，并提供本地查询和仪表盘。一旦数据库里装着几天积累的遥测数据，持久性就变成一个产品特性：崩溃恢复、脏存储恢复、checkpoint 和恢复。Durable 把这套恢复模式移进数据库层，同时让应用决定何时 flush、何时 checkpoint、以及如何给每个对象命名。

[**ReplayHouse**](https://github.com/jaymebrd/replayhouse)**：回放缓冲和训练状态。** ReplayHouse 是一个基于 ClickHouse 的回放缓冲，用嵌入式 chDB 做本地工作：它存轨迹和已打分的 rollout，按权重采样训练批次，把训练误差作为优先级写回，并查询训练器到底消费了什么。这是一个工作流中间隐藏的长生命周期状态。回放缓冲装着一次长跑中积累的昂贵经验。用 Durable，它可以在 batch、epoch 或里程碑边界 flush，并从笔记本搬到 CI 再搬到训练机。因为引擎仍然是 chDB，采样分布和优先级漂移仍然可以用 SQL 检视。

[**vcfclick**](https://github.com/nuin/vcfclick)**：昂贵导入之后的可查询数据。** vcfclick 是一个研究用的生物信息学 VCF 数据库，构建在嵌入式 ClickHouse 上，配 DuckDB 注释和一层 MCP 自然语言接口。原始 VCF 文件可能已经安全地存在别处了。昂贵的资产是那份准备好的状态：已导入、已归一化、已注释、已建索引、随时可查。没有持久 checkpoint 的话，每台新机器都得重做那次导入。有了它，一个准备好的队列数据库可以 checkpoint 一次，然后在任何地方作为本地查询副本重新打开。

## 当前状态与后续 {#current_status_and_coming_soon}

Durable V1 契约现在在各语言绑定之间共享。chDB 4.4 发布了 Python 实现，`chdb[durable]` 面向 S3 兼容存储，另有 `chdb[durable-gcs]` 和 `chdb[durable-azure]` 面向原生 GCS 与 Azure Blob。Node、Go 和 Rust 现在通过 `chdb@3.4.0`、`chdb-go/v2@2.2.0` 和 `chdb-rust@2.0.0` 暴露相同的对象布局和生命周期。

它们全部构建在 `chdb-core` 26.7.3 的 Durable V1 部件之上：backup、restore、语句分类、`head.json`、WAL、checkpoint、CAS、租约行为、错误分类，以及跨绑定 fixtures。由一个绑定写出的对象，应该能被另一个遵循同一契约的绑定恢复。

对本地优先的 agent 系统来说，形状很简单：没有数据库服务器、没有 PVC、没有复制 sidecar、每次召回都不做远端调用。数据库保持嵌入式。状态活过这台机器。

agent 记忆需要的，也许不是更大的上下文窗口，而是一个能扛住搬家的本地分析大脑。

## 接下来试试 {#try_it_next}

- 安装 `pip install "chdb[durable]"`，在你自己的桶上打开一个 namespace，并把一个已有的 chDB 记忆表挂上去。
- 想要更清晰的可运行示例，读 [durable-agent-memory cookbook recipe](https://github.com/chdb-io/cookbook/blob/main/durable-agent-memory/README.md)。
- 完整的 Durable 契约与实现细节见 [chdb durable docs](https://github.com/chdb-io/chdb/tree/main/docs/durable)。
- 如果你有使用场景、问题或设计反馈，到 [chdb-io/chdb](https://github.com/chdb-io/chdb/issues) 开一个讨论。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内即可上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-2387-get-started-today-sign-up&utm_blogctaid=2387)

---

## 总结

- **这道缝隙是真实存在的**：本地嵌入式数据库绑死一台机器，服务端数据库把召回变成网络请求，而 agent 记忆恰好同时需要「本地速度」和「跨机可移植」。
- **契约比实现更重要**。五个部件里最关键是 `flush()` 与 `checkpoint()` 的分工：前者决定你能接受多少数据丢失，后者决定下次打开的恢复时间。
- **`head.json` 的条件写是单写者语义的全部来源**。它同时提供租约和 fencing，所以两个进程不会都以为自己拥有同一个数据库——这也是为什么它不能当共享团队库用。
- **WAL 重放语句 ⇒ 写语句必须确定性**。`now()` 这类调用会让恢复后的数据悄悄漂移，这是选逻辑日志必须付的代价。
- **二进制 blob 一定要外置**。实测截图只占 0.8% 的行却占约三分之二的字节，放在表里会让每一次 checkpoint 都被它们支配。
- **这个形状不限于 agent 记忆**。本地优先可观测性、RL 回放缓冲、昂贵导入的生物信息学库，都是「嵌入式分析数据库不再是一次性缓存」之后的同一种需求。

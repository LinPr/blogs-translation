# chDB：agent 的本地数据引擎

> 原文标题：chDB as the Agent's Local Data Engine
> 原文链接：https://clickhouse.com/blog/chdb-agents-local-data-engine
> 发布日期：2026-07-07

---

## 核心要点

- 一个 agent 每轮要做 **5–20 次工具调用**，且大多是串行的数据访问；50 ms 的往返时延乘以 10 次调用就是半秒「卡顿」，这段空转发生在模型思考之前。
- 串行调用的成功率是 `(1−p)^N`：p 只有 2%、N=10 时，约 **18%** 的轮次会撞上至少一次失败——这与「2% 的工具错误率 → 约 20% 的 agent 失败率」的实测吻合。
- agent 里的一次工具失败不是廉价的 HTTP 重试，而是**重发整个上下文窗口**，然后再走一次弯路；有 trace 显示 7 次重试就烧掉约 10 万 token，单这一个循环占当月 token 的 18%。
- chDB 把完整的 ClickHouse 查询引擎放进 agent 进程，同一引擎内同时处理结构化数据、时序、向量存储与检索，配本地 embedding 模型即可全程不出机器。
- agent 记忆应当是**历史**而不是状态：用 MergeTree + append-only，`version` 列记录修订，`is_deleted` 做软删，`ORDER BY ... LIMIT 1 BY memory_id` 取当前状态，同时免费获得时间旅行。
- chDB 继承 ClickHouse 的 **80+ 数据格式**与多路访问能力（本地文件、HTTP/S3/GCS/Azure/FTP/HDFS），一条 SQL 即可联邦本地文件、远端 ClickHouse、Pandas DataFrame 和第三方数据库；它同时是 **AWS Lambda MicroVMs** 唯一受邀的数据基础设施首发合作伙伴，MicroVM 状态可保留最长 **8 小时**、挂起期间不计费，正好承载「每会话一份私有 chDB」。

## 导读

agent 的瓶颈往往不在模型，而在数据访问：一轮对话里十几次串行查询，每一次都要跨网络。这篇讲的是把 ClickHouse 引擎直接塞进 agent 进程（chDB），从而把「延迟由网络决定」变成「延迟由 CPU 决定」。文章给出三条主线——本地 agent 记忆（append-only 的记忆模型与召回查询）、联邦查询枢纽（一条 SQL 打通本地文件、S3、远端库和 DataFrame），以及最关键的稳定性与 token 账（为什么一次抖动的数据调用最终体现在账单上而不是延迟曲线上）。最后它把架构落到 AWS Lambda MicroVMs 上，说明「每个隔离负载一份私有 chDB」为什么成立。读完你既能拿到可复制的建表与查询写法，也能看清这套方案的适用边界。

---

## 问题的形态 {#the_shape_of_the_problem}

chatbot 是一次请求、一次响应。而 **agent** 是一个循环：规划、调用工具、读结果、推理、再调用下一个工具，如此往复——通常**每轮 5 到 20 次工具调用**，而且非常多是*串行*的。这些调用里有相当大的比例是数据访问：*把用户之前告诉我的内容回忆起来、查一下最近的事件、把它跟目录数据 join 一下*。

![](https://clickhouse.com/uploads/ch_DB_Local_Data_Engine_1_ad33555d2a.png)

当这些数据位于网络另一端时，两件事会发生：

1. **延迟会复利。** 50 ms 的往返时延乘以十次调用就是半秒的空白，用户感受到的是「agent 好慢」——而这还发生在模型开始思考之前。多次调用的轮次正是支配 agent p95 任务时间的肥尾。[\[7\]](#sources)
2. **不稳定会变成成本中心。** 网络会抖动，偶尔会失败。单个丢包触发一次 TCP 重传，就要多花 200 ms–1 s；仅一次 0.1% 的丢包事件，实测在 p99.9 上会多出约 2 s。[\[1\]\[3\]](#sources) 而在 agent 里，「查询失败」并不会就此结束——它会启动一个重试循环，把整个上下文窗口重新计费一遍，然后又绕一次弯路。token 就是这么没的。[\[5\]\[6\]](#sources)

chDB 从根上同时解决这两点：它把完整的 ClickHouse 查询引擎放进*agent 的进程里*。数据层跟着 agent 走，于是洞察延迟的上限由 CPU 决定，而不是由网络决定。

本文展开三条为什么这很重要的主线——**本地 agent 记忆**、**联邦枢纽**、以及**稳定性与 token 节省**——并为第三条提供第一性原理的论证和一张来自独立真实数据的表格。

{{< figure src="/images/posts/clickhouse/blog-0163-chdb-agents-local-data-engine/01-loop.svg" caption="agent 的一轮循环：每次工具调用都回到同一个推理循环，如果数据访问跨网络，往返时延与失败概率会在 5–20 次串行调用中复利。" >}}

---

## 1. 把 chDB 当作本地 agent 记忆 {#1_chdb_as_local_agent_memory}

在单次会话内，agent 会反复敲打同一小份工作集：它查看*今天*的数据，在用户提起时立即回忆更早的数据，并把提炼出的偏好与决策存下来供后续使用。这些需求都要求一个快速、确定性的本地查询——而不是跑一趟数仓。

先把「记忆」是什么弄清楚。下面这个 agent 失败场景太熟悉了：*昨天*它撞上一个约束并想出了一个有效的解法；*今天*面对同样的任务，它只读了 prompt——没读到昨天的解法——于是又跑了一遍失败的计划，把工具调用烧在重试上。模型并不笨，只是正确的上下文**在被需要的那一刻无法被查询**。

agent 的上下文就是一堆数据：指令、工作数据、记忆、评测历史。「记忆」从来不是往 prompt 里塞更多东西——而是**用一次查询把*此刻*关键的少数几行拉出来**。召回是一次查询，不是更大的 prompt。

![](https://clickhouse.com/uploads/ch_DB_Local_Data_Engine_2_eb65d031bc.jpg)

chDB 之所以合适，是因为它继承了 **ClickHouse kernel**，在同一个引擎里原生处理：

- **结构化数据**、**时序**、以及**向量存储 + 向量检索**，外加用于文本的倒排索引。
- 把它和**本地 embedding 模型**（这里是阿里的 Qwen）以及 chDB 纯本地存储搭配起来，你就有了一份高效、完全在机器内的记忆：embedding 与召回都不需要有任何东西离开这台机器。

这就是「为什么需要数据库而不是向量库」的关键：**向量检索只是一个索引，agent 记忆是围绕它的整个数据库。** SQLite 能存小状态，但没有列式扫描、没有向量、也读不了远端文件；Pandas 在内存里很好用，但超过 RAM 就崩，也查不了从未加载过的文件；纯向量数据库只做相似度——它没法在*同一条查询*里同时做过滤 + JOIN + 聚合 + 审计。要把「此刻关键的少数几条记忆」拉出来，恰恰需要这组能力的并集。

**原文归档，压缩体检索。** 业界共识是把最原始的数据作为归档保留下来——就像图书馆深处的书库：极少被读，但在 agent 需要去挖的那一刻它就在那儿。ClickHouse *既能压缩原始数据，又能在压缩数据上高效检索*，所以归档在检索速度上几乎不付出代价。

这就解锁了一个很干净的摄入模式。agent 产生的记忆是持续涓流式的小批次——而这正是那种如果直接往在线 OLAP 数仓写就会*把它搞垮*的负载。所以要这样做：

```python
# Hot memory lives locally, written at trickle speed with no warehouse pressure
sess = chdb.session.Session("/tmp/agent")
sess.query("INSERT INTO memory VALUES (...)")   # cheap, local, no network

# Then sync to the warehouse on a sane cadence — hourly / daily archival
# (relieving the online warehouse from a storm of tiny writes)
```

**记忆应当是一部历史——所以不要*更新*它，而要*追加*。** agent 记忆有生命周期：*记住*（一次明确的决策）→ *召回*（相似度 + 过滤）→ *冲突*（新信息与旧信念相似但有差异）→ *修订*（更好的信念胜出）。假设旧记忆是「这个仓库用 Poetry」，后来变成「这个仓库统一用 uv」——你通常要的不只是当前答案，而是**这个信念是如何演化的**。

![chDB Local Data Engine Revised (1).png](https://clickhouse.com/uploads/ch_DB_Local_Data_Engine_Revised_1_f25f27ce8e.png)

为了让这条修订轨迹完整保留，正确的做法就是最朴素的 **MergeTree + append-only**：每一次修订都是新的一行不可变记录，带 `version`（或时间戳）列；删除是软性的 `is_deleted` 标记，而不是真删。信念的演化被完整保留，而 append-only 恰好又是 ClickHouse 最快、零写放大的路径。

```sql
CREATE TABLE memory
(
    memory_id   UUID,
    content     String,
    embedding   Array(Float32),
    version     UInt64,                 -- or a DateTime64 timestamp
    is_deleted  UInt8 DEFAULT 0,
    created_at  DateTime64(3) DEFAULT now64()
)
ENGINE = MergeTree
ORDER BY (memory_id, version);
```

一张表然后就能回答三类问题（`cosineDistance` 告诉你两段文本有多接近，0 表示完全相同）：

```sql
-- Current state + semantic recall: take each memory's latest version, drop deletes, then rank by similarity
-- (order matters: filtering is_deleted first would resurrect the older version of a deleted memory)
SELECT content,
       1 - cosineDistance(embedding, {q:Array(Float32)}) AS meaning
FROM (
    SELECT * FROM memory
    ORDER BY memory_id, version DESC
    LIMIT 1 BY memory_id
)
WHERE is_deleted = 0
ORDER BY meaning DESC
LIMIT 8;

-- Full history: just scan
SELECT * FROM memory WHERE memory_id = {id:UUID} ORDER BY version;

-- Point-in-time: "what did the agent believe as of version t"
SELECT * FROM (
    SELECT * FROM memory
    WHERE version <= {t:UInt64}
    ORDER BY memory_id, version DESC
    LIMIT 1 BY memory_id
) WHERE is_deleted = 0;
```

> 💡 **译注**：上面第一段 SQL 里注释强调的「顺序很重要」是这段代码唯一的坑。`LIMIT 1 BY memory_id` 先按 `memory_id, version DESC` 取每个记忆的最新一行，**然后**才过滤 `is_deleted = 0`。如果反过来先滤掉已删除的行，那条被软删的旧版本就会浮上来变成「最新版」——一条已经删掉的记忆会复活。这类「取最新一行」的查询在 MergeTree 上非常常见，判断条件必须写在窗口之**外**。

需要按项目、标签或任务历史切片？加几行 `WHERE` / `JOIN` 即可。如果你非常频繁地读当前状态、不想每次都扫一遍历史，最干净的做法是用物化视图把当前状态投射到一张 ReplacingMergeTree 镜像表里：**基表（MergeTree）保留完整历史用于审计和回溯，镜像表只服务热路径的当前状态**——这比强迫一个引擎同时干两件事要干净得多。

**记忆 ≈ 可观测性 ≈ 历史。** 优雅的地方在这里。agent *为了记忆*而保存的数据，与可观测性栈保存的数据高度重叠。借 ClickHouse 收购 **Langfuse**（LLM 可观测性）之势，chDB 可以在本地同时服务这三者——可观测性 trace、agent 记忆、对话历史——作为*单一查询面*。三个概念塌缩成一个，在 serverless 计费模式下这就成了一个真正聪明的架构。

而这三者在本质上是同构的：一条可观测性 trace 从不被*改写*——它天生就是 append-only，与上面的记忆模型形状相同。列式 + append-only 既避开了原地 UPDATE 的写放大，又把完整历史留作审计轨迹。Langfuse 选择在 ClickHouse 上构建 LLM 可观测性，正好从侧面印证了这一点。

**这个模式已经开源打包好了。** 整件事——生命周期、召回、本地优先——都开源在 [`auxten/clickmem`](https://github.com/auxten/clickmem)（基于 chDB 构建）：建 memories 表 → 写入明确的决策 → 用「相似度 + 过滤」召回 → 评估哪条记忆真的起了作用；embedding 用 `Qwen/Qwen3-Embedding-0.6B` 在本地跑，任何东西都不出机器。想自己实现核心？把它当模板用。

![](https://clickhouse.com/uploads/ch_DB_Local_Data_Engine_4_3b2028419a.jpg)

---

## 2. 联邦枢纽：数据访问变成一次函数调用 {#2_a_federation_hub_data_access_becomes_a_function_call}

chDB 继承了 ClickHouse 对 **80+ 种数据格式**的支持（CSV——包括带 schema 嗅探的脏 CSV——Parquet、ORC、JSON、Arrow 等等）以及多种访问路径：**本地文件、HTTP/HTTPS、S3/GCS/Azure、FTP、HDFS**，甚至 URL 后面 zip 里的一个 CSV。它就是读它们。

这让 chDB 成为一个**数据联邦枢纽**：一条 SQL 语句就能把本地文件、远端 ClickHouse 表、进程内的 Pandas DataFrame 和第三方数据库（MySQL、PostgreSQL、MongoDB、Redis）join 起来——每一个都被当作一张表。

```python
# One query. Four sources. No connection pools, no credential brokering,
# no risk of DDoS-ing production RDS when 1,000 agents fire at once.
chdb.query("""
    SELECT u.tier, avg(t.amount), p.category
    FROM s3('s3://lake/txn.parquet')                  AS t
    JOIN postgresql('rds:5432','users', ...)          AS u USING (uid)
    JOIN remote('clickhouse-cloud','products', ...)   AS p USING (sku)
    WHERE t.ts > now() - INTERVAL 1 HOUR
    GROUP BY u.tier, p.category
""")
```

有两个特性让这套组合*对 agent 尤其*好用：

- **agent 对 pandas 很熟练。** chDB v4 提供了完整的 pandas 兼容 API。Pandas 是 Python 数据科学的通用语——Spark 和大多数现代 dataframe 库都受它影响——而且 LLM 写得极好。于是 agent 可以用*它最擅长的表达方式*做本地加远端的过滤与整形，而 chDB 把它编译到优化过的引擎上执行。
- **SQL 是声明式的——它描述意图，而不是机制。** 这大概正是 SQL 存活数十年的*根本*原因：你说*想要什么*，而不是*怎么算*。ClickHouse 的扩展遵循同样的哲学。对 agent 的回报是专注：agent 把 token 花在*业务意图*上，而不是手写脆弱的 ETL 和铺管道的代码上。

---

## 3. 稳定性与 token 优化（最要紧的部分） {#3_stability_and_token_optimization_the_part_that_matters_most}

把数据本地化就消除了网络的不确定性。本地查询没有线缆要穿行，所以它的返回既快、又——这个词很关键——**稳定**。而稳定性不只是延迟层面的讲究。在 agent 循环里，**稳定性是一个 token 问题。**

### 为什么一次抖动的数据调用花掉的是 *token*，不只是毫秒 {#why_a_flaky_data_call_costs_tokens_not_just_milliseconds}

当一次工具调用失败时，agent 不会像微服务那样耸耸肩就过去。有文档记载的行为是：

1. 模型收到错误然后**重试**——而在 agent 循环里，*每次重试都会把完整对话上下文重新发给 LLM*。一次重试的成本是一个完整的上下文窗口，不是一次廉价的 HTTP 往返。[\[6\]](#sources)
2. 如果重试持续失败，模型会「发挥创意」**绕一条弯路**——换一个查询、换一个工具、换一个计划。更多的 token、更高的延迟，为的却是它早就需要的数据。

在生产 trace 里这种浪费无处不在，而且通常是隐形的，因为那一轮对话最终*成功*了——成本只体现在账单上。[\[5\]](#sources)

### 一个具体的弯路 {#a_concrete_detour}

> 一个客服 agent 正在会话中，需要用户最近的偏好历史才能回答。它向数仓发出一条查询。数仓短暂繁忙——一个 `Server busy`、一次磁盘停顿、一个丢包。模型拿到错误，**重发它 14k token 的上下文**然后重试。仍然慢。它再试一次。然后它「改道」：也许去查另一张表，也许请求一个更宽的切片然后自己在脑子里过滤。几千个 token 和好几秒之后，它拿到了本来可以立刻拿到的答案。
>
> 同一个 agent 如果由 chDB 支撑，会调用 `sess.query(...)`，在**亚毫秒时间内、确定性地、每一次都如此**地拿到行，根本不会进入重试/弯路的螺旋。

![](https://clickhouse.com/uploads/ch_DB_Local_Data_Engine_5_2e7180206b.jpg)

### 想清楚：为什么本地必然更稳定 {#think_it_through_why_local_is_necessarily_more_stable}

**本地查询就是一次函数调用。** 它的延迟分布是一根又高又窄的尖峰，由 CPU 和内存带宽决定——没有 RTT、没有抖动、没有丢包、没有服务端排队。它的 p50 和 p99 几乎是同一个数字。**确定性**才是重点：每一次都一样快。

**远端查询，无论服务器多快，都还得穿过线缆。** 基础 RTT + 抖动 + 偶发的 TCP 重传 + 服务端争用层层叠加，这意味着它的 p99/p999 不是由算力决定，而是由最差的网络事件决定。换句话说，远端的尾部延迟是**结构性的**——你没法把它优化掉，因为它根本不在你的进程里。

**而致命之处在于复利。** 设单次调用的成功概率为 `(1 − p)`。那么一轮 N 次*串行*调用全部成功的概率是 `(1 − p)^N`。当 N = 10、即使 p 只有 2% 时，约 **18%** 的轮次会撞上至少一次失败——这与现场观察到的「2% 工具错误率 → 约 20% agent 失败率」相当吻合。[\[4\]](#sources) 而每一次失败都不是廉价的 HTTP 重试；它是一次**把整个上下文窗口重新计费**的重试，通常还跟着一次弯路。[\[6\]](#sources)

所以因果链很清楚：**网络不稳定 → 按 token 计价的重试 → 更耗 token 的弯路**——而它最终显形的地方是发票，不是延迟曲线。把热路径本地化，就是在源头切断这条链。

{{< figure src="/images/posts/clickhouse/blog-0163-chdb-agents-local-data-engine/02-compare.svg" caption="同一份 SQL 的两种延迟形态：远端查询的尾部延迟由网络最差事件决定，本地查询的 p50 与 p99 基本重合。" >}}

### 这不是理论——它在真实世界里出现了 {#this_isnt_theory_it_shows_up_in_the_wild}

上述论证的每一环都有独立、公开的工程文档支撑。这个模式——*远端调用 → 不稳定 → token 浪费*——被广泛观察到：

| 观察 | 数字 | 来源 |
| --- | --- | --- |
| 故障期间不加控制的重试 vs 熔断后的路径（单次对话，30 s 窗口） | **约 200 倍** token 成本（约 $2 → 约 $0.01） | [\[6\]](#sources) |
| 一个真实 trace 到的重试循环：在 14k token 的 prompt 上重试 7 次才发现是 `429` | **约 10 万 token**；这一个循环 = 当月 token 的 **18%**；隐藏瓶颈在 30 天里吃掉 **47%** 的 token | [\[5\]](#sources) |
| 一个不大的工具错误率会放大成 agent 失败 | **2%** 工具错误率 → **约 20%** agent 失败；在 200 任务基准里 **90.8%** 的重试花在不可重试的错误上 | [\[4\]](#sources) |
| 网络尾延迟 | **0.1%** 丢包 → p99.9 上 **约 2 s**；一次 TCP 重传多花 **200 ms–1 s** | [\[1\]\[3\]](#sources) |
| 跨层重试叠加 | 5 层深的调用链、每层重试 3 次，数据库负载放大 **243 倍** | [\[8\]](#sources) |
| 延迟复利 | agent 每轮做 **5–20** 次工具调用；多调用轮次支配 p95 尾部 | [\[7\]](#sources) |

结论很简单：**最可靠的网络调用，是你没有发出的那一次。** 会话内被反复查询的记忆与热数据，正是最该**本地化**的东西。

---

## 4. 落到 AWS：chDB × AWS Lambda MicroVMs {#4_bringing_it_to_aws_chdb_aws_lambda_microvms}

架构在这里变得具体——而且它不只是一个想法。**chDB 是 [AWS Lambda MicroVMs](https://aws.amazon.com/lambda/lambda-microvms/) 唯一受邀的数据基础设施首发合作伙伴。** [\[9\]](#sources)

**Lambda MicroVMs 是什么。** 它是一个新的 serverless 计算原语，融合了三件事：VM 级隔离、近乎瞬时的启动与恢复、以及跨交互的状态持久化。它构建在支撑每月 **15 万亿次以上** Lambda 调用的同一套 **Firecracker** 虚拟化之上，专为运行用户或 AI 生成的代码而设计。你启动一个 MicroVM，通过一个**专用 HTTPS 端点**连接，然后开始执行代码——每个 MicroVM 都有自己的内核、内存和磁盘状态，最长保留 **8 小时**，闲置时自动**挂起**、按需**恢复**，且**挂起期间不计费**。[\[9\]](#sources)

**为什么它和 chDB 是天作之合。** 本文的三根支柱正好在这里落到云上：

- **每个隔离负载一份私有 chDB。** Firecracker 硬件隔离 + 基于快照的快速启动 + 挂起/恢复，让每个 MicroVM 都能带上自己*私有的* chDB 引擎——从第一毫秒就是热的，只在真正运行时计费。没有共享数据库要扩，也没有一个东西等着被一千个 agent 同时压垮。
- **小问题进，小答案出。** chDB 把计算下推到数据侧，只返回小结果——这与专用端点天然契合：重活在 VM 内部完成，穿过端点的只有一个小请求和一个小答案。
- **「就地思考」，零网络往返。** 在 MicroVM 内，agent 和 chDB 共享同一个进程；记忆、联邦 SQL、向量检索全部以 CPU 速度发生——第 3 节那条「网络不稳定 → token 浪费」的链在这里被物理切断。

![](https://clickhouse.com/uploads/ch_DB_Local_Data_Engine_6_c14609e44a.jpg)

**我们正在这套组合上构建一组参考架构：**

- **联邦查询枢纽**——在单个 MicroVM 内，一条查询 join 本地数据、S3、一个 CDN 和 Postgres。
- **隔离的 CI/CD runner**——每个测试都拿到一份干净的 chDB，没有共享服务器被拖慢。
- **按需沙箱**——AI agent 可以在一个一次性 VM 里花几小时复现 bug。
- **按会话的「agent 大脑」**——chDB 就是 agent 用来思考的本地记忆与联邦层，随着用户会话一起挂起、一起恢复。

**看它跑起来。** [`nklmish/chdb-lambda-microvm-demo`](https://github.com/nklmish/chdb-lambda-microvm-demo) 正是这套东西的可运行示例——一个自然语言的 *NYC Taxi 分析 agent*，在 Lambda MicroVM 内部带着自己进程内的 chDB：本地 append-only 记忆、一条 SQL 联邦到 S3 / PostgreSQL / ClickHouse Cloud、亚毫秒召回，每个 MicroVM 快照即热、只在运行时计费。

在代码层面，无状态和有状态各自都只是两行：

```python
# Stateless: one-shot federated query — an ad-hoc agent tool call, or ETL inside the MicroVM
chdb.query("SELECT ... FROM s3(...) JOIN postgresql(...) ...")

# Stateful: a persistent MergeTree for agent memory / session state, surviving the MicroVM's suspend/resume
sess = chdb.session.Session(path="/session/acme")   # per-session isolation
sess.query("SELECT * FROM memory WHERE ...")
```

（如果你已经在 **Bedrock AgentCore** 上构建 agent，同样的「每会话一份 chDB」模型同样适用——AgentCore Runtime 也构建在 Firecracker microVM 上，它的 **Memory**、**Gateway** 和 **Observability** 服务与上文记忆 + 联邦 + Langfuse 的故事一一对应。[\[10\]](#sources)）

**升级到 ClickHouse Cloud。** 当工作集超出本地容量，把*同一条* SQL 指向数仓：

```python
# Day 1: hot memory is local
sess.query("SELECT * FROM memory WHERE ...")

# Day 100: the dataset grew → federate to Cloud. Same SQL, same types, same engine.
sess.query("CREATE VIEW memory AS SELECT * FROM remote('cloud...', memory)")
sess.query("SELECT * FROM memory WHERE ...")   # unchanged
```

> 💡 **译注**：这段「升级」代码值得多想一层。它能一行不改地生效，靠的不是语法糖，而是 chDB 与 ClickHouse Cloud **共享同一个查询平面**——同样的 SQL 方言、同样的类型系统、同样的 MergeTree 磁盘格式。这条 `CREATE VIEW ... FROM remote(...)` 把本地表名重定向到云端，应用侧的 `SELECT * FROM memory` 完全无感。这也是文章结尾敢说「没有别的嵌入式引擎能提供这一点」的理由：DuckDB、SQLite 都没有一个和自己同源的托管数仓可以这样平移。

没有别的嵌入式引擎能提供这一点，因为没有别的嵌入式引擎与一个托管云数仓共享自己的查询平面。

---

## 结语 {#closing}

三根支柱，一个想法：

- **本地 agent 记忆**——结构化 + 时序 + 向量在同一个引擎里；append-only 的修订模型既保留信念的演化，又免费送你「时间旅行」，把记忆、可观测性和历史塌缩到同一个本地查询面（chDB + Langfuse）。
- **联邦枢纽**——一条声明式 SQL（或流畅的 pandas）横跨本地文件、远端 ClickHouse、DataFrame 和第三方数据库，于是 agent 把 token 花在意图上，而不是管道上。
- **稳定性与 token 节省**——把热路径本地化就消除了网络的抖动与失败，随之消除了那条悄悄抽干 agent token 预算的重试/弯路螺旋。

> **ClickHouse Cloud 是你的数据所在之处；chDB 是你的 agent 用来思考的东西；而 Lambda MicroVMs 是它能私下思考的地方。**

### 开始使用 {#get_started}

chDB 只差一行：

```bash
pip install chdb
```

- **给你的 agent 一份本地记忆。** 把一个 `Session` 指向某个路径，你就得到一个持久化的 MergeTree——向量、时序和结构化行在同一个引擎里，以 CPU 速度查询。想看现成的「记忆生命周期 + 召回」实现，见开源项目 [`auxten/clickmem`](https://github.com/auxten/clickmem)。
- **在一条查询里做联邦。** join 本地文件、S3/Parquet、Postgres 和远端 ClickHouse，不需要连接池，也不需要凭据代管。
- **在隔离沙箱里私密运行。** 在 AWS Lambda MicroVMs 上，每个会话都带着自己的私有 chDB——毫秒级热启动、按运行时长计费、用完即弃——没有共享服务器会被压垮。
- **超出本地容量时再升级。** 通过 `remote()` 把同一条 SQL 指向 ClickHouse Cloud——零重构。

文档：[https://clickhouse.com/docs/chdb](https://clickhouse.com/docs/chdb) · 源码：[https://github.com/chdb-io/chdb](https://github.com/chdb-io/chdb)

---

## 参考资料 {#sources}

1. *Latency and Tail Latency at Scale in Distributed Systems*——TCP 重传（RTO）增加约 200 ms–1 s。[https://rahulsuryawanshi.com/distributed-systems/scalability-performance/tail-latency/](https://rahulsuryawanshi.com/distributed-systems/scalability-performance/tail-latency/)
2. *Tail Latency (P99) Optimization*——跨区丢包约 0.1–1%。[https://systemdr.systemdrd.com/p/tail-latency-p99-optimization-why](https://systemdr.systemdrd.com/p/tail-latency-p99-optimization-why)
3. *What Is P99 Latency?*（Aerospike）——0.1% 丢包 → p99.9 上约 2 s。[https://aerospike.com/blog/what-is-p99-latency/](https://aerospike.com/blog/what-is-p99-latency/)
4. *Retry Amplification: How a 2% Tool Error Rate Becomes a 20% Agent Failure*——3 次重试后放弃时浪费约 1 万输入 token；90.8% 的重试落在不可重试错误上。[https://tianpan.co/blog/2026-04-23-retry-amplification-agent-tool-error-rate-cascade](https://tianpan.co/blog/2026-04-23-retry-amplification-agent-tool-error-rate-cascade)
5. *I Turned on Agent Tracing for 30 Days*——14k token prompt 上重试 7 次 ≈ 10 万 token；一个重试循环 = 当月 token 的 18%；47% 的 token 被隐藏瓶颈吃掉。[https://dev.to/kenimo49/i-turned-on-agent-tracing-for-30-days-4-hidden-bottlenecks-were-eating-47-of-my-tokens-1pa6](https://dev.to/kenimo49/i-turned-on-agent-tracing-for-30-days-4-hidden-bottlenecks-were-eating-47-of-my-tokens-1pa6)
6. *The Retry Storm Problem in Agentic Systems*——不受控重试的成本约为熔断后的 200 倍。[https://tianpan.co/blog/2026-04-10-retry-storm-agentic-systems-cascading-failure](https://tianpan.co/blog/2026-04-10-retry-storm-agentic-systems-cascading-failure)
7. *Cost & Latency Engineering for AI Agents*——多调用轮次支配 p95 尾部。[https://learnaivisually.com/tracks/agent-engineering/cost-latency](https://learnaivisually.com/tracks/agent-engineering/cost-latency)
8. *Timeouts, retries, and backoff with jitter*（Amazon Builders' Library）——5 层深的重试栈 → 数据库负载 243 倍。[https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)
9. *AWS Lambda MicroVMs*——基于 Firecracker 的 serverless 计算原语：VM 级隔离、近乎瞬时的启动/恢复、状态最长保留 8 小时、挂起期间不计费；chDB 是受邀的数据基础设施首发合作伙伴。[https://aws.amazon.com/lambda/lambda-microvms/](https://aws.amazon.com/lambda/lambda-microvms/)
10. *What is Amazon Bedrock AgentCore?*——Runtime（Firecracker microVM）、Memory、Gateway、Observability。[https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html)

## 总结

- **agent 的性能账要按轮次算，不是按单次查询算。** 5–20 次串行调用会把单次 RTT 和失败概率同时放大，p95 尾部和 token 账单都由这条链路决定。
- **本地的价值不是「快一点」，而是「尾部消失」。** 远端查询的 p99 是结构性的、由网络最差事件决定；它不在你的进程里，所以优化不掉。
- **记忆的建模要用 append-only。** `version` + `is_deleted` + `LIMIT 1 BY memory_id` 让你同时拿到当前状态、完整历史和任意时点快照；物化视图把热路径再拆一层更干净。
- **一个引擎覆盖三类数据**是这套方案能成立的核心：结构化、时序、向量在同一个 MergeTree 体系里，召回一次查询就能同时做相似度、过滤、JOIN 和聚合。
- **适用边界要清楚**：单写者、单用户或单项目的「大脑」最合适；需要多写者协作、高频点更新、或者工作集超出本地磁盘时，应该用服务端 ClickHouse 或 Postgres。
- **迁移路径是同一条 SQL。** 因为 chDB 与 ClickHouse Cloud 共享查询平面，本地 → 云端的过渡是 `remote()` 一层视图的事，不需要重写应用。

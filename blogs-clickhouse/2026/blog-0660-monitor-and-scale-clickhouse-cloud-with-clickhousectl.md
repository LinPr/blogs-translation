# 用 clickhousectl 与 agent 监控 SLA 并扩缩 ClickHouse Cloud

> 原文标题：Monitor SLAs and scale ClickHouse Cloud with clickhousectl and agents
> 原文链接：https://clickhouse.com/blog/monitor-and-scale-clickhouse-cloud-with-clickhousectl
> 发布日期：2026-06-05
> 原文作者：Al Brown

---

## 核心要点

- ClickHouse Cloud 自带的自动扩缩容按**资源压力**触发，不认「某类查询的 p99 超过 200ms」这种业务 SLA，缺的是一层把两者接起来的机制。
- 做法是给查询打上 `SETTINGS log_comment = '…'` 标签，后续在 `system.query_log` 里就能按标签精确切出这份工作负载来算 p99。
- 判断违约原因有两条独立信号：**库内**看 `system.query_log` 的分钟级分桶（量与延迟同步上涨＝并发问题，量平稳而延迟上涨＝有别的负载在抢资源），**库外**看 Prometheus 指标确认是否真的资源饱和。
- 三条关键指标：`ClickHouseAsyncMetrics_CGroupUserTimeNormalized` + `CGroupSystemTimeNormalized` 之和看核数、`CGroupMemoryUsed ÷ CGroupMemoryTotal` 看内存占用比、`ClickHouseMetrics_Query` 看当前并发。
- 一个 cron 循环就能跑通闭环：每分钟查 p99、越界就 `clickhousectl cloud service scale`；想更进一步就把决策交给 agent，只保留「查」这一半是确定性代码。
- `clickhousectl` 的所有写操作都进 ClickHouse Cloud 的 activity log，审计记录白拿。

## 导读

这篇文章要解决的问题很具体：ClickHouse Cloud 能按 CPU / 内存压力自动扩缩，但你的 SLA 往往是这样一句话——「主看板后面那些查询，p99 要低于 200ms」。资源没打满、可是 SLA 就是破了，自动扩缩容在这时不会做任何事，因为它看不见业务语义。作者的路径是把这条链路拆成三步：用 `log_comment` 给查询打标、用 `system.query_log` 算出这份工作负载的 p99、违约后先判断根因再决定横向还是纵向扩容。最后一步最难自动化，所以文章给了两套方案——硬编码的 cron 启发式，以及把这部分交给 agent 推理。读完你能拿走一份可运行的脚本，以及一个判断「什么时候该交给模型、什么时候不该」的标准。

---

ClickHouse Cloud 让基础设施可以随资源压力自动横向或纵向扩缩，这几乎是零成本的。但有时候你想更进一步，监控**特定查询**上的 SLA。比如那些由前端应用发起的查询——一旦延迟超过 200ms，用户体验就开始变差。

这份指南会演示如何给查询打标签从而计算 SLA，然后用 [`clickhousectl`](https://github.com/ClickHouse/clickhousectl) 查询并扩缩 ClickHouse Cloud 来调查和修复违约。你还会看到如何把整个流程交给 agent，让它替你做调查和处置。

文中的[可运行示例](https://github.com/ClickHouse/examples/tree/main/ai/clickhousectl/agentic-sla-scaling)可以直接跑。

## 准备工作

[安装 `clickhousectl`](https://clickhouse.com/docs/interfaces/cli)，用 API key 认证：

```bash
curl https://clickhouse.com/cli | sh

clickhousectl cloud auth login --api-key "$CLICKHOUSE_CLOUD_API_KEY" --api-secret "$CLICKHOUSE_CLOUD_API_SECRET"
```

确认能看到你的服务。第一列是 service ID，后面到处都要用它：

```bash
clickhousectl cloud service list
```

## 定义并度量 SLA

第一件事是定义 SLA，并且知道怎么度量它。SLA 只有足够具体才有用：一个分位数、一个延迟目标、以及它适用于哪些查询。对于前端看板，那可能是*「主视图背后那些查询的 p99 低于 200 ms」*。这就是本文示例要用的。

`system.query_log` 记录了 ClickHouse 服务跑过的每一条查询。诀窍是给查询打标签，这样后面能轻松筛出来。给要跟踪的查询设置 [`log_comment`](https://clickhouse.com/docs/operations/settings/settings#log_comment)，之后把它们隔离出来就变得非常简单：

```sql
SELECT event_type, count(), avg(value), quantile(0.9)(value)
FROM events
WHERE event_type = 'purchase'
  AND event_time > now() - INTERVAL 1 DAY
GROUP BY event_type
SETTINGS log_comment = 'frontend-dashboard';
```

查询打好标签之后，就能从日志里把它们读回来：

```bash
clickhousectl cloud service query --id "$SERVICE_ID" --query "
  SELECT event_time, query_duration_ms
  FROM clusterAllReplicas(default, system.query_log)
  WHERE type = 'QueryFinish'
    AND log_comment = 'frontend-dashboard'
  ORDER BY event_time DESC
  LIMIT 10"
```

能看到它们之后，度量 SLA 就只是一次聚合了。算出这份工作负载最近五分钟的 p99 延迟：

```bash
clickhousectl cloud service query --id "$SERVICE_ID" --query "
  SELECT
      toUInt64(quantile(0.99)(query_duration_ms)) AS p99_ms,
      count() AS queries
  FROM clusterAllReplicas(default, system.query_log)
  WHERE event_time > now() - INTERVAL 5 MINUTE
    AND type = 'QueryFinish'
    AND log_comment = 'frontend-dashboard'"
```

> 💡 **译注**：`log_comment` 这个设计值得多说一句「为什么」。要在海量查询里精准切出「主看板的那批」，靠文本匹配 SQL 是不可行的——参数变一点、格式化方式变一点就匹配不上。靠用户（`user` 字段）也不行，同一个应用账号跑的不止这批查询。`log_comment` 是唯一由应用自己声明、且原样落进 `system.query_log` 的维度，它把「这条查询属于哪个业务负载」这个信息在写入时就固化下来，查询侧只剩一次等值过滤。另外一个细节：过滤条件用了 `type = 'QueryFinish'`，而不是不过滤——因为失败的查询（`ExceptionWhileProcessing`）`query_duration_ms` 不可比，混进 p99 会让指标失真。

## 调查一次违约

SLA 违约告诉你延迟变高了，但不会告诉你为什么。有两个地方可以看，它们回答的是不同问题。有时情况很简单，就是 CPU / 内存被过度占用；另一些时候硬件指标看起来正常，你就得往数据库内部再挖一层。

### 数据库内部

第一个信号在 ClickHouse 自己身上。`system.query_log` 不只帮你算 SLA，你还可以问它「同时期还跑了什么别的」。这能帮你判断是不是工作负载本身在变化。

按分钟对查询量和延迟分桶是个好起点：

```bash
clickhousectl cloud service query --id "$SERVICE_ID" --query "
  SELECT
      toStartOfMinute(event_time) AS minute,
      count() AS queries,
      toUInt64(quantile(0.99)(query_duration_ms)) AS p99_ms
  FROM clusterAllReplicas(default, system.query_log)
  WHERE event_time > now() - INTERVAL 30 MINUTE
    AND type = 'QueryFinish'
    AND log_comment = 'frontend-dashboard'
  GROUP BY minute
  ORDER BY minute"
```

一个很常见的情况是查询量 / 并发量上升。随着应用增长，更多用户同时在看他们的看板，同时发出更多查询。

如果查询量和 p99 同步上涨，你大概是遇到了并发问题。如果查询量持平而 p99 在涨，那就是*别的东西*在抢资源——你可以把同一个查询放宽（去掉 `log_comment` 过滤，改成按 `log_comment` 或 `query_kind` 分组）去找那些把看板挤掉的重量级查询、写入或 merge。

### 系统指标

第二个信号是资源压力。要看服务是否真的饱和了，就去看它的指标。ClickHouse Cloud 为每个服务暴露了一个 [Prometheus 兼容端点](https://clickhouse.com/docs/integrations/prometheus)。`clickhousectl` 可以帮你快速瞄一眼：

```bash
clickhousectl cloud service prometheus "$SERVICE_ID" --filtered-metrics true
```

这份快照足够对当前状态有个判断。如果要看随时间变化的趋势，就把一个常驻的 Prometheus scraper 指向同一个端点。

需要特别注意这几个指标：

| 资源 | 指标 | 怎么读 |
| --- | --- | --- |
| **CPU** | `ClickHouseAsyncMetrics_CGroupUserTimeNormalized` + `ClickHouseAsyncMetrics_CGroupSystemTimeNormalized`，对比 `ClickHouseAsyncMetrics_CGroupMaxCPU` | 把两个 normalized 值相加得到在用核数。约 1.0 = 一个核跑满；接近 `CGroupMaxCPU` = CPU 已到上限。 |
| **内存** | `ClickHouseAsyncMetrics_CGroupMemoryUsed` ÷ `ClickHouseAsyncMetrics_CGroupMemoryTotal` | 内存上限的使用比例。接近 1.0 = 内存有压力。 |
| **并发** | `ClickHouseMetrics_Query` | 当前正在执行的查询数，快速判断服务有多忙的代理指标。 |

服务的状态帮你决定该采取哪个动作。高并发而内存不高，说明应该加副本——只是需要更多核来摊开查询并发。如果每个副本的内存都贴着上限，说明你需要更大的副本。

> 💡 **译注**：这两个指标组合之所以能区分「加副本」和「加内存」，是因为它们分别对应两种不同的瓶颈。加副本（横向）是把**并发**摊到更多机器上，前提是每台机器的单查询工作集能装进内存；如果内存已经贴到上限，再多副本也只是让每台机器更容易 OOM，延迟可能更糟。反过来，内存充裕而 CPU 打满、并发队列在排，多给内存并不能减少排队。先看内存比例再看 CPU，就是为了避免在内存瓶颈上做横向扩容这种「看起来合理但无效」的操作。

## 用 clickhousectl 扩容

`cloud service scale` 可以横向和纵向扩缩 ClickHouse Cloud 服务：

```bash
clickhousectl cloud service scale "$SERVICE_ID" \
  --min-replica-memory-gb 8 \
  --max-replica-memory-gb 16 \
  --num-replicas 3
```

`--num-replicas` 是横向维度（并行跑几个副本）。`--min-replica-memory-gb` 和 `--max-replica-memory-gb` 控制纵向扩缩。ClickHouse Cloud 有原生自动扩缩容，可以在看到资源压力时纵向扩展副本。把上下限拉开，就允许 Cloud 自动升降副本规格；把两者设成相等，就固定副本大小。上面的例子跑 3 个副本，每个可在 8 到 16 GB 之间自由扩缩。

## 一个简单的 cron

你可以把它放进一个简单的 cron：

```bash
#!/usr/bin/env bash
set -euo pipefail
SERVICE_ID="<your-service-id>"
SLA_MS=200

p99=$(clickhousectl cloud service query --id "$SERVICE_ID" --format TSV --query "
  SELECT toUInt64(quantile(0.99)(query_duration_ms))
  FROM clusterAllReplicas(default, system.query_log)
  WHERE event_time > now() - INTERVAL 1 MINUTE
    AND type = 'QueryFinish'
    AND log_comment = 'frontend-dashboard'")

if (( p99 > SLA_MS )); then
  echo "SLA breached: p99=${p99}ms > ${SLA_MS}ms. Scaling out"
  clickhousectl cloud service scale "$SERVICE_ID" --num-replicas 4
else
  echo "OK: p99=${p99}ms"
fi
```

每分钟跑一次，这就能给你的应用争取一点喘息空间，是很简单的做法。但流程的其余部分你也得想：压力缓解后缩回去、需要时继续扩、在横向与纵向之间选哪个，等等。

## 用 agent 做调查与处置

如果你想超出硬编码启发式的范围，这是一个很适合 agent 的场景。

cron 可能仍然是每分钟跑 SLA 检查的正确方式。但如果 SLA 违约了，agent 可以帮着推理该采取什么动作。

ClickHouse 的 agent skills 能让你的 agent 更好地使用 ClickHouse 和 `clickhousectl`。用 `clickhousectl` 本身就能方便地安装：

```bash
clickhousectl skills --agent claude
```

检查本身可以继续留在 cron 里，它便宜且可预测。但不再是硬编码的 `scale --num-replicas 4`，而是把失败信息传给一个 LLM，告诉它失败上下文、怎么调查、以及应该考虑哪些处置选项：

```bash
if (( p99 > SLA_MS )); then
  read -r -d '' PROMPT <<EOF || true
The 'frontend-dashboard' query latency SLA on ClickHouse Cloud service $SERVICE_ID
has just breached: p99 over the last minute is ${p99}ms against a ${SLA_MS}ms target.

You're the on-call agent. Work out WHY the SLA is breaching, then remediate it by
applying exactly one scaling action to the service. Let the evidence drive the choice.

What you have to work with (clickhousectl only):
  - SQL against the service's system tables. system.query_log is the richest source:
    one row per query, with its timing and memory use, each tagged with the workload
    it belongs to in the log_comment column ('frontend-dashboard' is the SLA workload):
      clickhousectl cloud service query --id $SERVICE_ID --format TSV --query "<SQL>"
  - Live resource pressure from Prometheus (CPU, memory, query concurrency, merges):
      clickhousectl cloud service prometheus $SERVICE_ID --filtered-metrics true

Your two scaling levers. Apply only ONE, whichever the root cause calls for:
  - Replica count:  clickhousectl cloud service scale $SERVICE_ID --num-replicas N
  - Replica size:   clickhousectl cloud service scale $SERVICE_ID --min-replica-memory-gb M --max-replica-memory-gb M

General advice on which scaling pattern to use:
- Prefer scaling vertically if cause is unclear.
- Scale vertically if latency is likely caused by resource contention from other queries.
- Scale horizontally if latency is caused by an increase in query concurrency or write throughput.

Apply one action, then explain the evidence you relied on and why that lever fits.
EOF

  printf '%s' "$PROMPT" | claude -p --model sonnet --allowedTools "Bash(clickhousectl:*)"
fi
```

### 使用你自己的扩容策略

你可以用自己的规则和指南把它推得更远。也许你想约束模型不要扩到超过 X 个副本，或者给它更具体的「该看什么、怎么看」的指引。

写一个 Markdown 上下文文件，或者把它编码进自定义的 agent skill，都是引导 agent 走向更理想行为的好办法。

### 审计

通过 `clickhousectl` 执行的每个动作都会落到 ClickHouse Cloud 的 activity log 里，所以审计记录是白拿的：

```bash
clickhousectl cloud activity list
```

## 获取 clickhousectl

本指南里的所有内容都使用 [`clickhousectl`](https://github.com/ClickHouse/clickhousectl)——面向本地与云端的 ClickHouse CLI。它是把项目从笔记本带到生产的唯一工具：本地起 ClickHouse、在它上面开发、以及管理最终承载它的 Cloud 服务。

安装：

```bash
curl https://clickhouse.com/cli | sh
```

{{< figure src="/images/posts/clickhouse/blog-0660-monitor-and-scale-clickhouse-cloud-with-clickhousectl/01-flow.svg" caption="SLA 闭环的五个环节：查询用 log_comment 打标，标签随 query_duration_ms 落进 system.query_log，cron 每分钟算出这份工作负载的 p99，越界后先靠 query_log 分桶与 Prometheus 指标定位根因，最后才决定横向加副本还是纵向调内存。" >}}

## 总结

- **自带的自动扩缩容与业务 SLA 之间缺一层翻译**：Cloud 认得的是 CPU / 内存压力，认不得「主看板 p99 < 200ms」。`log_comment` + `system.query_log` 就是这层翻译。
- **`log_comment` 是唯一可靠的负载维度**：SQL 文本会变、用户会共用，只有应用自己声明的标签能稳定地把一批查询圈出来。所有要算 SLA 的查询都该带上它。
- **排查顺序是先区分「量」还是「资源」**：量和延迟同步上涨＝并发问题，走横向；量平稳而延迟涨＝资源被别的负载占，要放宽过滤找出元凶，再决定纵向还是优化那条重查询。
- **别在内存瓶颈上做横向扩容**：`CGroupMemoryUsed / CGroupMemoryTotal` 贴着 1.0 时加副本只会让每台更容易 OOM，这时该加的是副本规格。
- **cron 负责「判」，agent 负责「想」**：把确定性的 p99 计算留在 cron 里（便宜、可预测），只在越界时把上下文交给模型推理根因与动作——这是文章给出的分工，比例子本身的硬编码 `scale --num-replicas 4` 更重要。
- **交给 agent 之前先把护栏写好**：`--allowedTools "Bash(clickhousectl:*)"` 限定了它能做什么，activity log 提供了事后追溯，但「最多扩到几个副本」这类边界必须写进自定义 skill 或上下文文件里，不能指望模型自己守着。

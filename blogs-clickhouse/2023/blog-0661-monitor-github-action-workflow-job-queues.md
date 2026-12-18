# 用 ClickHouse 监控 GitHub Actions 的作业队列

> 原文标题：Using ClickHouse to Monitor Job Queues in GitHub Actions
> 原文链接：https://clickhouse.com/blog/monitor-github-action-workflow-job-queues
> 发布日期：2023-01-05
> 原文作者：Misha Shiryaev

---

## 核心要点

- GitHub Actions 重度用户普遍缺一个指标：**workflow job 的内部队列**——当前多少在跑、多少在排队、多少已完成。
- 数据源是 GitHub 的 [`workflow_job`](https://docs.github.com/en/developers/webhooks-and-events/webhooks/webhook-events-and-payloads#workflow_job) webhook 事件，用**组织级** webhook 而非仓库级，才能一次拿到所有仓库的全景。
- 接收端是一个 AWS Lambda，从事件里读出字段（私有仓库还可顺手做匿名化），直接 insert 进 ClickHouse；代码在 ClickHouse 仓库的 [`tests/ci/workflow_jobs_lambda/app.py`](https://github.com/ClickHouse/ClickHouse/blob/master/tests/ci/workflow_jobs_lambda/app.py)，来自 [PR 44520](https://github.com/ClickHouse/ClickHouse/pull/44520)。
- 落库用一张 `default.workflow_jobs` 表，`MergeTree` 引擎，`PARTITION BY toStartOfMonth(started_at)`、`ORDER BY (id, updated_at)`，`status` 是 `Enum8`，`labels` 是 `Array(LowCardinality(String))`。
- 三条查询覆盖主要场景：近 10 天排队作业数按小时分桶、作业在队列里停留时长的 avg / max / p90 按小时分布、以及当前 self-hosted runner 队列长度。
- 关键在于把「同一个 job 的多次状态事件」收敛成一行——用 `argMax(status, updated_at)` 取最后一次状态，是这套模型的核心技巧。

## 导读

这篇文章要回答一个很实际的问题：GitHub Actions 用久了，你迟早会想知道自己的 job 到底在队列里堵了多久，而 GitHub 本身并不提供这个指标。作者给出的方案不复杂——组织级 webhook 收 `workflow_job` 事件，AWS Lambda 转手写进 ClickHouse，剩下的交给 SQL。真正值得看的是数据模型那一层：同一次 job 的生命周期会产生多条状态事件（queued → in_progress → completed），要算「排队了多久」就必须先把它们按 `id` 聚成一行，再用 `argMax(status, updated_at)` 取最终状态。读完你能直接复用这套表结构和三条查询，也能想清楚为什么这个场景特别适合 ClickHouse。

---

ClickHouse 开发团队祝大家新年好！任何重度使用 GitHub Actions 的人，早晚会遇到某些指标缺失的问题。其中一个关键指标是 **workflow job 的内部队列**：当前有多少在运行？有多少在排队？有多少已经完成？

幸运的是，有办法拿到这些信息，而且要用到 ClickHouse！

本文会展示如何用 GitHub Webhooks 收集 GitHub Actions 的全部数据，并把它们存进 ClickHouse 做分析。

## 需要的工具

### GitHub Webhooks

我们需要每个现存 workflow job 的状态。为此我们会用 GitHub webhooks。它可以是仓库级或组织级的 webhook。

组织级 webhook 要好得多，因为这样能收到所有仓库的信息，让我们拥有完整视角。

我们需要以 JSON 格式接收 [`workflow_job`](https://docs.github.com/en/developers/webhooks-and-events/webhooks/webhook-events-and-payloads#workflow_job) 事件：

![webhook.png](https://clickhouse.com/uploads/webhook_3f771bf096.png)

这是 hook 请求体的一个例子，包含我们需要的对象：

```json
{
  "action": "completed",
  "workflow_job": {
    "id": 10232656529,
    "run_id": 3749960853,
    "workflow_name": "DocsCheck",
    "head_branch": "from-final",
    "run_url": "https://api.github.com/repos/ClickHouse/ClickHouse/actions/runs/3749960853",
    "run_attempt": 1,
    "node_id": "CR_kwDOA5dJV88AAAACYenykQ",
    "head_sha": "e791e7bbfef2a56cd7d22779046c24086140b325",
    "url": "https://api.github.com/repos/ClickHouse/ClickHouse/actions/jobs/10232656529",
    "html_url": "https://github.com/ClickHouse/ClickHouse/actions/runs/3749960853/jobs/6369064705",
    "status": "completed",
    "conclusion": "failure",
    "started_at": "2022-12-21T14:04:05Z",
    "completed_at": "2022-12-21T14:04:22Z",
    "name": "CheckLabels",
    "steps": [
      {..},
      ..
    ],
    "check_run_url": "https://api.github.com/repos/ClickHouse/ClickHouse/check-runs/10232656529",
    "labels": [
      "self-hosted",
      "style-checker"
    ],
    "runner_id": 14977597,
    "runner_name": "i-04aca26d696a1b457",
    "runner_group_id": 1,
    "runner_group_name": "Default"
  },
  "repository": {
    ..,
    "full_name": "ClickHouse/ClickHouse",
    "private": false,
    ..,
  },
  ..
}
```

### AWS lambda

最简单的做法是在 AWS 上放一个 lambda，由它接收数据并插入存储层——比如 ClickHouse！代码是在 [PR 44520](https://github.com/ClickHouse/ClickHouse/pull/44520) 里开发的，可以在 [ClickHouse 仓库](https://github.com/ClickHouse/ClickHouse/blob/master/tests/ci/workflow_jobs_lambda/app.py)里直接复用。它只是从事件里读取字段，可选地为私有仓库做敏感信息匿名化，然后插入到我们公开的 playground ClickHouse 实例。

如果你需要一个 ClickHouse 集群，[ClickHouse Cloud](https://clickhouse.cloud/signUp) 里的一个开发实例对这个用例来说绰绰有余。几分钟就能在免费试用里起一个集群，基础设施交给我们，你只管查询！

> 💡 **译注**：这里的 lambda 是「事件驱动」的天然契合点，值得说清为什么不用别的。`workflow_job` 事件是按状态变化逐个推送的，量很小但要求不漏——如果用轮询 API 去拉，既会打满 rate limit，也会在两轮之间丢掉中间状态（一个 job 可能在一分钟内经历 queued 和 in_progress 两次变化）。而 Lambda 按事件计费、天然可重试，正好对上「低流量、高可靠性、稀疏到达」这个形状。另外注意这一步只是「读字段 + 插入」，没有做任何聚合，因为聚合应该在 ClickHouse 里做，而不是塞进接收端。

### ClickHouse

最后，在 ClickHouse 里你需要建一张接收这些事件的表：

```sql
CREATE TABLE default.workflow_jobs
(
    `id` UInt64,
    `run_id` UInt64,
    `workflow_name` LowCardinality(String),
    `head_branch` LowCardinality(String),
    `run_url` String,
    `run_attempt` UInt16,
    `node_id` String,
    `head_sha` String,
    `url` String,
    `html_url` String,
    `status` Enum8('queued' = 1, 'in_progress' = 2, 'completed' = 3, 'waiting' = 4),
    `conclusion` LowCardinality(String),
    `started_at` DateTime,
    `completed_at` DateTime,
    `name` LowCardinality(String),
    `steps` UInt16,
    `check_run_url` String,
    `labels` Array(LowCardinality(String)),
    `runner_id` UInt64,
    `runner_name` String,
    `runner_group_id` UInt64,
    `runner_group_name` LowCardinality(String),
    `repository` LowCardinality(String),
    `updated_at` DateTime DEFAULT now()
)
ENGINE = MergeTree
PARTITION BY toStartOfMonth(started_at)
ORDER BY (id, updated_at)
```

![作业事件的采集与分析链路：webhook 每次状态变化插一行，Lambda 原样写入 MergeTree，直到查询时才用 argMax 把同一个 job 的多条事件收敛成当前状态。](/images/posts/clickhouse/blog-0661-monitor-github-action-workflow-job-queues/01-flow.svg)

### 结果

收到一些事件之后，想拿多少信息都很容易。假设我们想看看过去 10 天里排队或等待的作业数量。如果用 ClickHouse Cloud，你甚至可以在 SQL 控制台里直接可视化这个查询的结果：

```sql
SELECT
    uniq(id) as num_jobs,
    toStartOfHour(started_at) as hour
FROM default.workflow_jobs
WHERE has(labels, 'self-hosted') AND status IN ('in_progress', 'waiting')
    AND started_at > now() - INTERVAL 10 DAY
GROUP BY hour
ORDER BY hour ASC
```

![jobs_queued_or_waiting.png](https://clickhouse.com/uploads/jobs_queued_or_waiting_744bce346a.png)

一个更有意思的查询是：按一天中的时段展示作业在队列里花费的总时长。这里我们一并给出平均值、最大值和第 90 百分位：

```sql
SELECT max(time_spent) as max_time_spent, avg(time_spent) as avg_time_spent, quantile(0.9)(time_spent) as 90th_percentile, toStartOfHour(start_time) as hour FROM (
    SELECT
        max(workflow_jobs.completed_at) - min(workflow_jobs.started_at) as time_spent,
        argMax(status,updated_at) as last_event,
        id,
        min(started_at) as start_time
    FROM default.workflow_jobs
    WHERE has(labels, 'self-hosted')
        AND started_at > now() - INTERVAL 10 DAY
    GROUP BY id HAVING last_event = 'completed'
) GROUP BY hour ORDER BY hour ASC
```

![time_in_queue.png](https://clickhouse.com/uploads/time_in_queue_6571bb664d.png)

最后，再多加一点复杂度，我们就能看到 self-managed GitHub runner 当前的 ClickHouse 队列大小：

```sql
SELECT
    last_status,
    count() AS queue,
    labels
FROM
(
    SELECT
        argMax(status, updated_at) AS last_status,
        labels,
        id,
        html_url
    FROM default.workflow_jobs
    WHERE has(labels, 'self-hosted') AND (started_at > (now() - toIntervalDay(2)))
    GROUP BY ALL
    HAVING last_status != 'completed'
)
GROUP BY ALL
ORDER BY
    labels ASC,
    last_status ASC
```

结果看起来像这样：

![play.png](https://clickhouse.com/uploads/play_ea08eee183.png)

> 💡 **译注**：为什么这里反复出现 `argMax(status, updated_at)`？因为这张表存的是**事件流**而不是**当前状态**——同一个 `id` 会因为 queued、in_progress、completed 等状态变化被插入多行，每行都是那一刻的快照。要回答「这个 job 现在处于什么状态」，必须先在每个 `id` 内挑出 `updated_at` 最大的那一行。这也是把 `ORDER BY` 设成 `(id, updated_at)` 的原因：同一 job 的事件在物理上相邻且按时间有序，`argMax` 的扫描会很局部。如果误把它当成状态表直接 `count()`，得到的是事件数，不是作业数——这是这类模型最容易踩的坑。

## 总结

- **用组织级 webhook，不用仓库级**：仓库级 webhook 只能看到单个仓库，组织级才能拼出跨仓库的完整队列视图，而队列问题的根因往往就在跨仓库争用 runner 上。
- **存事件、算状态**：表结构刻意保留了每次状态变化，代价是查询时必须用 `argMax(status, updated_at)` 把事件收敛成状态；换来的是完整历史，可以回溯任意时刻的队列情况。
- **`ORDER BY (id, updated_at)` 不只是索引**：它让同一个 job 的多行在物理上连续且按时间有序，是 `argMax` 能高效工作的前提。
- **`LowCardinality` 与 `Enum8` 选得对**：`workflow_name`、`head_branch`、`status` 这类基数极低的列用 `LowCardinality`，`status` 用 `Enum8` 还能省掉字符串比较，对这个量级的事件表是免费的收益。
- **按月分区贴合查询模式**：三条查询的时间窗都在 10 天以内，按月分区能直接裁掉历史分区，不必扫全表。
- **这套结构可以整体移植**：任何「事件流 + 需要当前状态」的监控场景（CI 队列、部署流水线、工单状态机）都能照搬这个模型，只需要换掉 webhook 的字段。

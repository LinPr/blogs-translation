# 基于 GitHub Workflow 作业队列构建自动扩缩的 Lambda

> 原文标题：Building an Auto-Scaling Lambda based on Github's Workflow Job Queue
> 原文链接：https://clickhouse.com/blog/building-github-workflow-job-scheduler-using-clickhouse
> 发布日期：2023-06-14
> 原文作者：Misha Shiryaev

---

## 核心要点

- ClickHouse 团队用 GitHub Webhooks 把全部 GitHub Actions 事件写进 ClickHouse，`workflow_jobs` 表记录每个作业的 created / started / finished 状态变化。
- 旧方案依赖 CloudWatch 告警 + Auto-Scaling Group：忙闲比超过 97% 持续 5 分钟才加 1 台 runner，扩容到 50 台以上需要几个小时。
- 新方案由一个 Lambda 直接查 ClickHouse 算队列缺口，按「缺口 / 5」扩容、按「预留量 / 2」快速缩容，实现按需膨胀与收缩。
- 判定依据是一条聚合查询：用 `argMax(status, updated_at)` 取每个作业的最新状态，过滤 `self-hosted` 标签与最近 3 小时窗口。
- 效果是排队作业启动更快、任务结束后计算资源释放更及时，Busy Runners 与 Active Runners 曲线贴合得更紧，表示已开机器被更充分使用。
- 实现代码已开源在 ClickHouse 仓库的 `tests/ci/autoscale_runners_lambda/app.py`。

## 导读

这篇是 ClickHouse 官方博客里的一篇工程实践短文，讲他们如何把「给 CI 用的自托管 GitHub Runner 集群」做成自动扩缩。思路很直接：既然所有 CI 作业事件都已经进了 ClickHouse，那就不要再让 CloudWatch 去看机器忙闲比这种滞后指标，而是直接查「当前队列里还有多少作业在等」这个真正的需求信号。文章给出了核心 SQL、扩缩容的量化公式、新旧两套系统的对比曲线，以及一行可复用的代码链接。适合正在自建 CI runner 或想用 ClickHouse 做「事件驱动的自动扩缩」的读者。

---

在[上一篇文章](https://clickhouse.com/blog/monitor-github-action-workflow-job-queues)里，我介绍了如何用 GitHub Webhooks 在 ClickHouse 中建一张表，把 GitHub Actions 的全部数据存进去。我们在 ClickHouse 组织内部就是这么做的，用来观测内部 workflow 作业队列的关键指标。

只把这些数据存起来却什么都不做，简直是巨大的浪费，所以几个月前我们用这些数据实现了一个 Lambda，按需快速膨胀和收缩我们的 worker。它提升了作业启动的响应速度，能跟上计划测试数量的增长，同时在负载较低时帮我们省下算力。下面就说说我们是怎么做到的。

{{< figure src="/images/posts/clickhouse/blog-0140-building-github-workflow-job-scheduler-using-clickhouse/01-flow.svg" caption="扩缩容链路：GitHub Webhook 把作业状态事件写入 ClickHouse 的 workflow_jobs 表，Lambda 聚合出队列缺口，再据此调整 ASG 的 runner 数量。" >}}

## 思路

数据库里有每个 workflow 作业被创建、开始、结束的全部事件。回想上一篇文章里的这条查询，它返回自托管 GitHub Runner 当前的 ClickHouse 队列大小：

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
    WHERE has(labels, 'self-hosted') AND (started_at > (now() - toIntervalHour(3)))
    GROUP BY ALL
    HAVING last_status != 'completed'
)
GROUP BY ALL
ORDER BY
    labels ASC,
    last_status ASC
```

![query-result.png](https://clickhouse.com/uploads/query_result_1ebbf3568f.png)

知道这个数，我们就可以主动扩机器去接住需求，或者缩容释放多余资源。

新的目标容量基于当前 runner 数量、进行中的作业数和队列长度计算得出。如果出现缺口，我们就按缺口比例扩容（通常是缺口 / 5）；而对于多余的预留量，则快速收缩该组（预留量 / 2）。

> 💡 **译注**：这里的关键不是「扩容」而是「换信号源」。CloudWatch 看的是机器忙闲比，这是**滞后指标**——机器不够用时它才变高，等 5 分钟确认再拉机器，作业早就在排队了。而 `workflow_jobs` 里 `last_status != 'completed'` 的行数，是**直接量出来的需求量**。另外查询里用 `argMax(status, updated_at)` 而不是 `max(status)`，是因为 status 是字符串枚举，值的大小没有语义；`argMax(列, 时间)` 才是「取时间最新的那一行的这个列」，这在大宽表追加写入的场景里是最常用的取最新态写法。`GROUP BY ALL` 则是 ClickHouse 的语法糖，自动把所有非聚合列都放进 GROUP BY。

## 一套旧系统

AWS 官方推荐的扩缩容触发方式是给 Auto-Scaling Group（ASG）挂 CloudWatch 告警：一旦告警进入 alarm 状态，ASG 就增加或移除若干实例。

我们原先通过 GitHub runners API 监控每个 ASG 里有多少实例处于 busy 状态。如果 5 分钟内 busy runner 的比例超过 97%，就加一台 runner；缩容阈值是低于 70%。

这套系统非常「反应式」且迟钝。要把一个 50 台以上 runner 的组预热起来，需要几个小时。

## 改进与数据

切换到新系统之后，我们既做到了作业启动更快，也做到了作业结束后省下计算时间。从曲线上能看到它对 runner 的影响：

旧系统：

![旧系统下的 runner 曲线](https://clickhouse.com/uploads/old_system_8e1bd87afb.png)

新系统：

![新系统下的 runner 曲线](https://clickhouse.com/uploads/new_system_232c534dda.png)

可以看到，新系统里 Busy Runners 与 Active Runners 的相关性明显更紧，说明开出来的 worker 被更充分地使用。这里用到的代码都在[我们的仓库里](https://github.com/ClickHouse/ClickHouse/blob/2ab313e6b4272f5888bc7d3b54533b3f8ba86fba/tests/ci/autoscale_runners_lambda/app.py)。希望别人也能拿到类似的改进和节省。

## 总结

- **扩缩容要选需求侧信号，而不是资源侧信号**。机器忙闲比是结果，队列长度才是原因；直接量原因，响应就能从「小时级」压到「分钟级」。
- **用事件表算当前态**是 ClickHouse 上的通用套路：`argMax(状态列, 时间列)` 取最新状态，`HAVING` 过滤掉已完成，就得到「此刻还在等/还在跑」的集合。
- **扩和缩不该用同一个系数**。文中扩容按缺口 / 5 渐进加，缩容按预留 / 2 果断减，因为扩容慢了会排队、缩容慢了会白烧钱，两者的代价不对称。
- **时间窗口要卡住**（原文用 `started_at > now() - 3h`），否则历史遗留的僵尸作业会虚高队列长度，让系统误判为需要扩容。
- 这套方案的前提是「事件已经可靠入仓」。如果 webhook 有丢事件，队列数会偏低，扩缩容就会失灵——所以数据管道本身的可观测性要一并做。

一句话：把 CI 队列当成一条时序数据来查，自动扩缩就退化成一个普通的聚合查询加一个系数。

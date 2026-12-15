# Postgres 等待事件，现已进入 Query Insights

> 原文标题：Postgres wait events, now in Query Insights
> 原文链接：https://clickhouse.com/blog/postgres-wait-events-query-insights
> 发布日期：2026-10-19
> 原文作者：Amog Iska

---

## 核心要点

- ClickHouse Managed Postgres 的 Query Insights 新增**等待事件（wait event）指标**，可以看到活跃会话在等什么，以及这种分布在时间上怎么变化。
- **Active sessions by wait type** 图按 `wait_event_type` 聚合主库活动，每根柱是该区间内活跃客户端会话的平均数，切分成 `IO`、`Lock` 等类别。
- 示例区间平均 25 个活跃会话，其中 13 个在等锁：`tuple` 4.5、`transactionid` 3.5、`relation` 3、`advisory` 2。
- 四类锁等待合计约占负载的 **42%**，其中 relation 锁 **15.2%**、tuple 锁 **12.4%**，是锁类别里的最大贡献者。
- 配套两张图：**Blocked sessions**（平均被阻塞会话数）与 **Lock wait time**（p50 / p95 / 最大值），示例中 p50 低于 10 秒，最大值反复超过 100 秒。
- 等待事件也已进入 Managed Postgres 的 **Prometheus 端点**，可以在 Grafana 里与查询指标并排画图并对持续锁竞争告警。

## 导读

这篇文章介绍的是一次功能更新：Query Insights 之前只告诉你哪条查询贵、消耗了多少 CPU、读写了多少数据，但「贵」和「慢」不是一回事——数据库可能把时间花在磁盘 I/O、等锁或者纯 CPU 上。新增的等待事件视图把活跃会话按等待类型拆开，并给出每类在总负载中的占比，再配上被阻塞会话数和锁等待时长分布，帮助你把「慢」定位到具体机制。读完你能知道该看哪几张图、每张图的口径是什么，以及怎么把同一批指标接到 Prometheus 与 Grafana 里做告警。

## 有哪些更新，为什么重要 {#whats_new_and_why_it_matters}

我们推出 [Query Insights](https://clickhouse.com/blog/postgres-query-insights-clickhouse-cloud)，是为了帮你找出昂贵的查询，并理解它们背后的 CPU、读取和写入。但找到一条慢查询只是全貌的一部分。数据库的时间可能花在磁盘 I/O 上、花在等锁上，或者就是单纯在忙 CPU。ClickHouse Managed Postgres 的 Query Insights 现在加入了等待事件指标，你可以看到活跃会话正在等什么，以及这个分布随时间如何变化。这些分解视图给出每个等待类别下活跃会话的平均数量，以及每个类别在总负载中的占比。配合查询与资源指标，它能帮你收窄下一步该查什么。

> 💡 **译注**：为什么「慢查询列表」不够用？一条查询的耗时可以拆成「真正在跑」和「在等」两部分，而等待往往是别人的问题——锁被别人占着、I/O 被队列堵着。只看单条查询的耗时，你永远不知道自己是受害者还是加害者；按等待类型去看整体分布，才能判断瓶颈在存储、在并发控制还是在计算，这也是后文「Blocked sessions」必须和等待分解图并排看的原因。

## 查看等待事件及其负载占比 {#inspect_wait_events_and_their_share_of_load}

在 Query Insights 里，**Active sessions by wait type** 图按 `wait_event_type` 对主库上的活动分组。每根柱子显示该区间内活跃客户端会话的平均数量，并按 `IO`、`Lock` 等类别切分。每个等待类型和事件的具体含义，见 [PostgreSQL 文档](https://www.postgresql.org/docs/current/monitoring-stats.html#WAIT-EVENT-TABLE)。

在下图中，锁等待占活动的最大份额，其次是 Timeout 和 CPU。这里的 CPU 指的是「会话处于活跃状态、且没有上报等待事件」，它并不是对 CPU 利用率的直接测量。

![](https://clickhouse.com/uploads/pg_wait_events_oct2026_image1_c33c76b4ba.png)

如果想看得更细，把鼠标悬停在任意柱子上，就能看到驱动该等待类型的具体事件。

![](https://clickhouse.com/uploads/pg_wait_events_oct2026_image2_07f8d702ea.png)

高亮的那段区间平均有 25 个活跃会话，其中 13 个在等锁。浮层把这 13 个锁等待进一步拆开：`tuple` 4.5、`transactionid` 3.5、`relation` 3、`advisory` 2。

点击这张卡片会打开 **Waits** 表。这里能看到一个个具体的 `wait_event` 值、它们的平均活跃会话数，以及它们在总负载中的占比。

![](https://clickhouse.com/uploads/pg_wait_events_oct2026_image3_5310ee8cfc.png)

在选定的区间内，四行 `Lock` 数据合计约占总负载的 42%。relation 锁占 15.2%、tuple 锁占 12.4%，是该类别中最大的两个贡献者。

## 用另外两个指标理解锁竞争 {#understand_lock_contention_with_two_additional_metrics}

等待分解图旁边还并排放着两张图。**Blocked sessions** 显示平均有多少会话在等锁。**Lock wait time** 报告这些会话被采样时已经等了多久，包含 p50、p95 和最大值。

![](https://clickhouse.com/uploads/pg_wait_events_oct2026_image4_1ca95ec813.png)

在这两张图里，繁忙时段的大部分时间里大约有 9 到 12 个会话被阻塞，峰值约 13 个。锁等待的最大值反复超过 100 秒，而 p50 始终低于 10 秒。两张图合起来说明了两件事：有多少会话受影响，以及它们被卡住了多久。

## 通过 Prometheus 监控 {#monitor_through_prometheus}

我们最近把 [Query Insights 指标](https://clickhouse.com/docs/products/managed-postgres/monitoring/metrics)加进了 Managed Postgres 的 Prometheus 端点。其中包括用于计算吞吐量和**平均延迟**的查询次数与总执行时间，以及**失败查询数**、**返回或影响的行数**、**buffer 活动**和 **WAL 生成量**。计数按操作类型拆分，所以你能跟踪读写流量的变化。

等待事件同样可以通过 Prometheus 获取。你可以在 Grafana 里把 **active sessions by wait event** 和 **maximum lock wait time** 与查询指标画在一起，并对持续的锁竞争设置告警。

[Prometheus 集成指南](https://clickhouse.com/docs/products/managed-postgres/monitoring/prometheus)覆盖了认证与抓取配置。这样你就可以按需要搭建自定义看板和告警链路。

## 用 ClickHouse Agents 做排查 {#investigate_with_clickhouse_agents}

[ClickHouse Agents](https://clickhouse.com/blog/clickhouse-agents-managed-postgres) 可以同时看等待事件、慢查询模式和服务指标，帮你决定该查什么。可以试着问：

> 我的 Postgres 数据库在等什么，接下来该查什么？

下面是 ClickHouse Agents 排查等待事件的一个示例：

[观看演示视频](https://clickhouse.com/uploads/pg_wait_events_oct2026_agents_demo_71d67c8d5c.mp4)

## 试一试 {#give_it_a_try}

这些新图就在你的 Managed Postgres 服务的 Query Insights 里。关于 Query Insights 的更多内容见[文档](https://clickhouse.com/docs/products/managed-postgres/monitoring/query-insights)。

[来试用一下](https://clickhouse.com/cloud/postgres)，也欢迎告诉我们你的想法。

---

## 立即上手 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上跑得怎么样？几分钟就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-2739-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=2739)

---

## 总结

- **等待事件回答的是「时间花在哪」，不是「谁慢」**：`CPU` 这一类的语义是「活跃但没上报等待」，因此它接近「在干活」而不是「CPU 打满了」，不要拿它当利用率读数。
- **先看类型分布，再看具体事件**：`Lock` 占大头就该往并发控制方向查；悬停和 Waits 表能把 42% 的锁负载继续拆到 `relation` / `tuple` 这种可动手的粒度。
- **被阻塞会话数与等待时长要成对读**：9–12 个被阻塞会话 + p50 低于 10 秒，说明是少数长事务卡住了排队者；如果 p50 也涨上去，问题就从「个别长事务」变成「普遍排队」。
- **指标要接出去做告警**：Prometheus 端点已经暴露等待事件与最大锁等待时长，持续的锁竞争适合用阈值告警，而不是靠人盯 Query Insights 看板。
- **定位之后还有一层自动化**：ClickHouse Agents 把等待事件、慢查询和服务指标放在一起推理，适合在人工排查之前先缩小范围。

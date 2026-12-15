# 从固定节奏到秒级：让 ClickHouse Cloud 自动扩缩容更快响应

> 原文标题：Fixed cadence to seconds: making ClickHouse Cloud autoscaling more reactive
> 原文链接：https://clickhouse.com/blog/making-clickhouse-cloud-autoscaling-more-reactive
> 发布日期：2026-08-04
> 原文作者：Marvin Beckers

---

## 核心要点

- 旧推荐服务按固定节奏运行：定时唤醒、把全部服务铺在一个时间窗口里、产出建议、再睡到下一个 tick。问题不在逻辑而在**延迟**——服务在整点遇到重负载，最多要等到下一个周期才能被扩容。
- 新架构把编排层重建在 controller-runtime 上（就是多数 Kubernetes operator 底下那层库），直接获得去重、指数退避、限速和并发上限，这些代码一行都没自己写。
- 两个触发源喂同一条队列：一个周期性扫全量（安全网，尤其保证缩容），一个反应式（几秒内响应 OOM 之类事件）。两者互不知道对方存在。
- 信号就存在 ClickHouse 表里：`recommendation_signals` 按 `scrape_ts` 排序、只保留 1 小时 TTL，反应式 source 每几秒跑一次 `WHERE scrape_ts > now() - INTERVAL 5 MINUTE` 的查询，主键裁剪后基本只碰一个 granule。
- 昂贵的过滤被物化视图挪到**写入时**增量完成，读侧因此保持廉价；新增信号类型只需往 `IN` 列表里加一项，读路径和 source 都不用改。

## 导读

这篇文章回答的是一个很具体的问题：自动扩缩容的推荐逻辑本身没写错，为什么服务还是会在需要的时候「来不及」扩容？作者的诊断是延迟，而且延迟来自架构而非算法——固定节奏的定时扫描天然有个最坏等待时间。文章的解法很值得借鉴：他们没有去优化定时器，而是把整个编排层换成一个通用的事件引擎（controller-runtime），把「周期性」和「反应式」两种触发都表达成同一个「source 往队列里塞 key」的接口，于是去重、退避、并发控制全部由现成组件承担。更有意思的是信号通路——他们拿 ClickHouse 自己存自己产品的扩缩容信号，用物化视图把过滤成本从读侧搬到写侧。读者能拿到一套「怎么用现成库而不是自研 job processor」的判断依据，以及文章后半段对 controller-runtime 边界的坦率说明：它是内存队列、没有持久化和重放、不是流处理器。

---

ClickHouse Cloud 会为你的服务做纵向自动扩缩容。在幕后，有一个推荐服务观察每个服务的行为，决定它应该有多少 CPU 和内存。负载增长时它扩容；负载安静下来时它缩回去，这样你不必为不再使用的容量付费。这些决策由我们的[双窗口推荐器（two-window recommender）](https://clickhouse.com/blog/smarter-auto-scaling)驱动。

很长一段时间里，这个推荐服务按固定节奏工作。它在定时器上醒来，查看每一个服务（把完整服务列表铺在整个时间窗口里），产出建议，然后睡到下一个 tick。这个设计简单、可预测，但固定节奏意味着：如果某个服务需要立刻扩容，我们做不到。

为了解决这个问题，我们在一个久经生产验证的库之上重建了编排层——controller-runtime，软件工程师通常只把它和 Kubernetes 联系起来。这样我们获得了响应性、去重、退避和并发控制，而这些都是自己一行没写就得到的。而当需要给这套机制喂近实时信号时，我们选了最显然的答案：ClickHouse 自己。

## 固定节奏带来的明显延迟 {#noticeable_latency_on_a_schedule}

想象一个服务在整点突然遭遇沉重的查询负载。它需要更多内存，但推荐器几分钟前刚跑过，距离下次运行还有一段时间。在下一个 tick 之前，这个服务相对它被要求承担的工作是「配置不足」的。查询变慢，甚至可能因为可用内存不足而被拒绝。

自动扩缩容最终会介入、给出针对资源短缺的建议。问题纯粹是延迟。对于那些最重要的事件——例如 OOM 事件——等下一轮定时扫描是次优的。

对推荐逻辑的演进，我们有两个要求：

1. 保留周期性、基于定时器的扫描，因为对整个服务集合做稳定可预测的巡检是一张你不想放弃的安全网。使用模式需要被持续验证、资源需要被持续调整。这对缩容尤其重要——缩容不是一件*紧急*的事，但我们希望一旦合理就尽快做，以优化客户在已不再使用的资源上的支出。
2. 增加一条快路径，这样当某个服务明确地「现在就需要关注」时，它能在几秒内拿到建议，而不用等下一次计划运行。

![clickhouse-reactive-source-timeline 1.png](https://clickhouse.com/uploads/clickhouse_reactive_source_timeline_1_23aac62f0a.png)

## 起点 {#the_starting_point}

最初的推荐器是一个自包含的二进制程序，带一个定制的控制循环。定时器触发，循环遍历服务，而实际工作（合并来自不同来源的数据）就作为这个循环的一部分发生。对于「周期性地生成建议」这个目标，这个设计足够了。

但这让添加「快路径」变得困难，因为它不在最初的设计里。一旦工作可以从多于一个触发点到达，你就继承了一串问题——这些问题与自动扩缩容毫无关系，全部都是关于「如何构建一个作业处理器」：

- 如果周期扫描和快路径几乎同时判定某个服务需要关注，你不应该处理它两次。
- 如果生成建议失败，你想要重试，但不是立即、也不是永远重试。你需要退避。
- 你不能让任意数量的建议同时运行，否则可能压垮你读取指标的那些系统。
- 你需要干净的启动与关闭，以及作业进程新旧实例之间的职责交接。

这些并非多么稀奇的问题，事实上它们是每一个基于队列的 worker 系统都需要的机制。我们不想通过改造现有实现来编写、测试并长期维护它。手工打造的这类机制，正是微妙生产 bug 的温床。

## controller-runtime 本身就是一个事件引擎 {#controller_runtime_is_an_events_engine_already}

ClickHouse Cloud 运行在 Kubernetes 上，我们的平台代码已经大量依赖 controller-runtime——多数第三方 Kubernetes 控制器和 operator 底下都是这个库。如果你写过一个 operator，你知道大致流程：watch 一些资源，然后一个 reconcile 函数被调用来把世界推向你想要的状态。

然而在 Kubernetes 专属的表面之下，controller-runtime 可以当作通用的事件处理引擎使用。抛开 Kubernetes 特有的术语，它归结为：

1. 一个或多个 source 产出需要关注的条目。
2. 这些条目落入一个限速的工作队列（rate-limited work queue）。
3. 一个 reconciler 从队列里取出条目，一次处理一个逻辑条目，并完成工作。

controller-runtime 里的工作队列并不真的绑定 Kubernetes。它按键去重，所以同一个条目在仍等待时被排入两次只会被处理一次。它会限速并施加指数退避，所以失败的条目会在稍后重试，而不是立刻被反复锤。它支持有界并发，所以并行处理多少条目由你决定，而不必碰运气。而且它与该库已经提供的 leader election（主节点选举）和指标集成。

把我们先前的实现翻译成 Kubernetes 语言：reconcile 函数针对一个服务回答一个问题——基于我们现在了解到的关于它的一切，它应该是多大的规格？把这个函数定义成单一、幂等的工作单元之后，就很清楚 controller-runtime 是合适的。此外，我们还通过使用久经考验的方案解决了前面提到的所有问题。

## Source 就是通用的 watcher {#sources_are_general_purpose_watchers}

我们的「触发器」是（但不只是）Kubernetes 对象——所幸 controller-runtime 很容易扩展。在 controller-runtime 中，source 就是「开始把条目放进给定队列」的东西。该库自带一些 watch Kubernetes API 的 source，但这个接口本身并不要求这一点。

拆开来看，source 的接口只包含一个方法：

```go
type Source interface {
    Start(context.Context, workqueue.TypedRateLimitingInterface[reconcile.Request]) error
}
```

这就是 source 的全部实现：给定一个队列，开始往里放请求。例如，一个最小化的轮询 source 长这样：

```go
// pollingSource enqueues whatever needsAttention reports, on a fixed interval.
type pollingSource struct {
    interval       time.Duration
    needsAttention func(context.Context) ([]reconcile.Request, error)
}

func (s *pollingSource) Start(ctx context.Context, q workqueue.TypedRateLimitingInterface[reconcile.Request]) error {
    go func() {
        ticker := time.NewTicker(s.interval)
        defer ticker.Stop()
        for {
            select {
            case <-ctx.Done():
                return
            case <-ticker.C:
                reqs, err := s.needsAttention(ctx)
                if err != nil {
                    continue
                }
                for _, req := range reqs {
                    q.Add(req) // dedup, backoff and rate limiting are the queue's job
                }
            }
        }
    }()
    return nil
}
```

我们的两个触发器（周期性全量扫描和反应式「快路径」）都是这个形状。它们唯一的区别在于 `needsAttention` 具体做什么。这让我们能把两个触发器都表达成「往同一条队列投喂的 source」，后面只有一个共享的 reconciler。

![Rate-limited reconciliation pipeline](https://clickhouse.com/uploads/Click_House_Rate_Limited_Reconciliation_Pipeline_1_7bcd5c4d95.jpg)

中间的队列就是去重、退避和有界并发所在之处，因此两个 source 都不需要知道对方存在。

第一个 source 是**周期性 source**，也就是周期性推荐循环。它是旧定时器的重构实现：每个服务被确定性地分配一个时间槽，轮到该槽时就被入队，于是周期性负载被摊平，而不是在每个周期开头形成一个尖峰。

第二个 source 是**反应式 source**，基本上它才是我们启动这一切工作的原因。它 watch 一串信号流，这些信号表示某个服务现在就需要关注——就是前面描述的那类事件。当这样的信号出现，source 立刻把该服务入队。reconciler 在几秒内运行，那个过去要等下一个 tick 的建议，几乎和触发事件同时发生。

但这串信号流应该放在哪里？我们不想发明一个定制消息总线，也不想再挂上另一个队列。这些信号其实只是 ClickHouse 表里的行。当整个舰队的服务突破某个信号阈值（例如内存耗尽）时，这些事件就被写成行，每行都标记着它属于哪个服务、何时发生。反应式 source 所做的，仅仅是在一个很短的间隔上对那张表跑一条小查询，问一个标准分析问题：过去几分钟里哪些服务产生了相关信号？

重要的是：这两个 source 都不是 Kubernetes watch。它们都是建立在同一契约上的普通触发器，一个由时钟驱动、一个由 ClickHouse 查询驱动。然而它们很好地融入了 controller-runtime。

## ClickHouse 自己响应 ClickHouse {#clickhouse_reacting_to_clickhouse}

这套让 ClickHouse Cloud 服务保持规格正确的系统，其反应式核心当然由 ClickHouse 驱动。

事件从整个舰队持续流入一张表。每隔几秒，source 会在一个很短、很近的时间窗口上跑查询，问哪些服务需要关注。这是实时分析的一个扎实例子：一侧是高速事件摄取，另一侧是低延迟的窗口查询，即使表在增长，答案也期望在毫秒级返回。

![ClickHouse Cloud autoscaling recommendation flow](https://clickhouse.com/uploads/Click_House_Cloud_Autoscaling_Recommendation_2_3a5d76c408.jpg)

这正是 ClickHouse 擅长的领域，而数据的形态也在顺应这一点。反应式 source 从一张小型的、专门构建的表里读取，那表里除了信号行什么都没有：

```sql
CREATE TABLE recommendation_signals
(
    scrape_ts    DateTime,
    service_name  LowCardinality(String),
    metric_name  LowCardinality(String),
    metric_value Float64
)
ENGINE = SharedMergeTree
ORDER BY (scrape_ts, service_name)
TTL scrape_ts + INTERVAL 1 HOUR;
```

这里没有任何花哨之处（毕竟这正是重点）。表按 `scrape_ts` 排序，所以 source 唯一会跑的查询就是一次紧凑的时间范围扫描，大约只碰到一个 granule；而 1 小时的 TTL 防止它无限增长。

接下来是反应式 source 对这张表跑的查询：

```sql
SELECT DISTINCT service_name, metric_name
FROM recommendation_signals
WHERE scrape_ts > now() - INTERVAL 5 MINUTE;
```

那个 5 分钟窗口就是 source 的回看范围，而这就是反应式查询的全部内容。它返回的每个 `service_name` 都成为一个被入队等待 reconcile 的条目。

唯一一处 ClickHouse 上的巧思在于数据行如何进入这张表。我们已经把一个「消防水管」级别的 Prometheus 指标流摄取进一张大得多的表，其排序是针对它本身设计的访问模式、大致为 `(service_name, metric_name, scrape_ts)`。一个只按 `scrape_ts` 过滤的全舰队轮询无法使用那个主键，每次 tick 都会扫描整个 partition。所以与其直接查询这条消防水管，不如由物化视图在插入时做一次过滤，只把越界的行写进小的 signals 表：

```sql
CREATE MATERIALIZED VIEW recommendation_signals_mv
TO recommendation_signals
AS
SELECT
    scrape_ts,
    service_id,
    metric_name,
    metric_value
FROM prometheus_metrics
WHERE metric_name IN ('soft_memory_rejections')  -- more signal types go here
  AND metric_value > 0;
```

物化视图在几个方面帮助很大：

1. 昂贵的过滤随数据到达增量进行，而不是在每次轮询时做。
2. 读侧保持为对一个「只保存近期越界事件」的表做廉价的 granule 级扫描。
3. 以后新增一种信号很容易。内存 OOM、CPU 阈值，任何用数据表达并喂进我们管道的东西，都只是在那个 `IN` 列表里多一项，读路径不用改，source 也不用改。这段 SQL 刻意不含任何推荐逻辑：它决定什么算信号，而 source 决定拿信号怎么办。

反应式 source 之所以承受得起每几秒轮询一次，是因为当它以查询形式提出问题时，数据早已按这个问题塑好形了。

source 只考虑最近窗口内的信号，所以它对「现在正在发生什么」做反应，而不是查询一段很长的历史时间窗口——这自然被表达为查询上的时间谓词。此外，我们的推荐逻辑为速度做了优化，可以连续多次运行并产出确定性的结果。这两条规则让快路径保持响应性，又不至于变成噪音来源。

这种递归相当巧妙：这个产品在实时分析上是同类最优；而让这个产品具备弹性的机制，本身就是实时分析。当我们需要一份快速、持续更新的「哪些服务有麻烦」的视图时，我们给出的答案和我们给客户的答案一样：把事件放进 ClickHouse，然后查询它们。

{{< figure src="/images/posts/clickhouse/blog-0637-making-clickhouse-cloud-autoscaling-more-reactive/01-flow.svg" caption="信号链路：全舰队指标先进大表，物化视图在写入时就把越界行筛进按 scrape_ts 排序的小表，反应式 source 每几秒查一次 5 分钟窗口，队列负责去重与退避，最后由 reconciler 算出目标规格。" >}}

> 💡 **译注**：这个设计里最值得学的是「把过滤成本从读侧搬到写侧」。全舰队指标是高频写入、低频（相对地）查询，而每条写入只需要做一次 `metric_name IN (...)` 判断；反过来如果在读侧过滤，那么每次 tick 都要对大表做全分区扫描，频率一高就撑不住。代价是物化视图会随信号类型增加而变多、且旧数据一旦写入就不再重算——但因为这张表只保留 1 小时，代价可以忽略。

## 基于 controller-runtime 的优势 {#strengths_of_building_on_controller_runtime}

因为两个 source 投喂同一条队列、同一个 reconciler，难的部分在一处被解决，而且是由全球 Kubernetes 实践者社区打磨过的代码。并且由于它是开源的，我们可以把任何改进直接贡献回去。

**去重**是迁移到 controller-runtime 的一个「副作用」。当周期 source 和反应式 source 几乎同时判定同一个服务需要关注，队列会把它们合并成单个工作单元。我们从未在两个触发器之间建立协调机制，因为队列让它变得没必要。

**退避**和**重试**以同样的方式被处理。如果因为某个依赖短暂不可用而无法产出建议，该条目会带着递增的延迟回到队列，而不是被丢弃或在紧凑循环里重试。有界并发意味着我们限制了同时运行多少条建议，无论一次爆发中到达多少信号，这都保护了我们读取指标的那些系统。

我们没有重写编排（而是在已有库原语之上构建），也没有动「服务应该多大」的决策逻辑。我们只是加了一个新 source、把它接到已有队列上，反应式路径在第一天就继承了去重、退避、并发限制和指标。我们下一个想响应的一种信号（得益于遵循既有模式）不过是另一个 source，或者对现有物化视图的一次更新。

响应性还让我们的灰度发布流程变得更有利。新 source 可以谨慎地引入，先以只观察（observe-only）模式运行，这样我们能在真正让它驱动扩缩容之前看清它会做什么。因为 source 与 reconcile 逻辑干净分离，这类分阶段发布只是一个稍后拨动的配置开关。

## 经验教训 {#lessons_learned}

如果你的软件本来就要和 Kubernetes 打交道，那么即便你需要的超出了 Kubernetes 的事件源，controller-runtime 也是个很强的选择。

如果你的系统的职责是处理那些周期性、以及反应式地需要关注的东西，那你拥有的正是 controller-runtime 为之构建的场景。reconcile 模式——一个幂等函数，接收一个条目并把它推向期望状态——并不是 Kubernetes 专属的。工作队列，连同它的去重、退避和有界并发，是一个真正优秀的通用队列。把你的触发器表达成这条队列上的 source，你就免费得到一个被充分理解、久经考验的基础，而把精力花在真正属于你问题独有的逻辑上。

然而 controller-runtime 不是数据管道，这一点及其局限值得说清楚。它的工作队列在内存里、在单个进程内（除非你分片）。没有持久性、没有重放：一个条目只在它在队列里等待时才被去重，如果 manager 重启，队列里的一切就没了。它是一个电平触发（level-triggered）的 reconcile 引擎，不是流处理器，所以它没有事件时间窗口、join 或跨事件聚合的概念。像「只有当一个 OOM 和一次持续 CPU 越界发生在同一个十分钟内才反应」这样的逻辑，显然必须活在我们的查询或 reconciler 代码里。

> 💡 **译注**：「电平触发（level-triggered）」这个词是理解这套设计的钥匙。它指的是 reconcile 不关心「发生过什么事件」，只关心「现在读到的状态是什么」——所以同一个条目重复入队是无害的，因为重算的结果一样。这恰好解释了为什么丢一次入队不要紧：下一轮扫描会读到同样的偏差、再次入队。反过来，如果逻辑依赖「事件恰好到达一次」（比如扣款、发通知），这个模型就不适用，必须换成有持久化和重放能力的消息系统。

我们的反应式 source 轮询一张表，而不是订阅推送流，所以轮询间隔就是它能多快反应的下界。如果某个反应式入队因为进程重启而丢失，也没有任何东西被永久丢掉。下一次 source 对事件表查询时会再次把该服务入队。

显然还有别的方式来实现这件事。与通常接入 ClickHouse 的数据管道相比，我们的信号量是温和的；建议是幂等的、重算成本很低；周期性 reconcile 覆盖了任何空隙。当某一天某个信号需要保证投递、严格顺序或跨有状态窗口的关联时，那一天大概就是我们把这部分路径搬到专为此构建的数据流平台上的时候。

我们选择 controller-runtime，是因为我们已经在生产里跑它、团队熟悉它，而且 reconcile 模型很契合自动扩缩容：幂等的工作被推向期望状态，加上周期性扫描让整件事能自我纠正。这次学习到的是：发现它其实和 Kubernetes 绑得有多轻。

## 我们要去的方向 {#where_we_are_headed}

反应式路径以安全优先的姿态推出：周期性扫描仍是主要驱动，反应式触发器被审慎地逐个上线，从只观察模式开始，以便我们在它们驱动真实决策之前用稳态来验证它们。此后的工作主要是增量的。更多信号类型变成更多 source。每一个都缩小「服务被供给的规格」与「负载实际要求」之间的差距。

我们从一开始的目标就很直接：以工作负载的速度、而不是定时器的速度来做到规格合适。关键事件（例如 OOM）很快就会立刻触发扩容，而不是等推荐管道的下一次计划运行。建议相同，但快得多，让 ClickHouse Cloud 的自动扩缩容成为更好的体验。

---

## 立即开始

有兴趣看看 ClickHouse 在你的数据上表现如何？几分钟内即可上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1468-get-started-today-sign-up&utm_blogctaid=1468)

---

## 总结

- **延迟问题要用架构解决，不是调参数**：固定节奏扫描的最坏等待时间由周期长度决定，无论算法多快都存在。拆成「周期扫描（安全网）+ 反应式（快速响应）」两条触发路径，才真正消掉了这个下界。
- **别自己写 job processor**：去重、指数退避、限速、有界并发、leader election 是每个队列 worker 系统都要的机制，也是微妙 bug 的高发区。把触发表达成 controller-runtime 的 source，等于免费获得一套被社区打磨过的实现。
- **source 接口只有一个方法**，这意味着触发源可以是任何东西——定时器、ClickHouse 查询、外部事件，都不必是 Kubernetes 对象。这是整套设计能复用的根本原因。
- **把过滤成本从读侧搬到写侧**：物化视图在插入时做一次 `IN` + `value > 0` 判断，读侧就退化为单 granule 扫描；新增信号类型只是往 `IN` 列表加一项，读路径和 source 都不用动。
- **清楚它的边界**：controller-runtime 的队列在内存中、无持久化、无重放，是电平触发的 reconcile 引擎而非流处理器，没有事件时间窗口与跨事件聚合。它适合「幂等、可重算、丢了也补得回来」的工作，不适合需要保证投递或跨事件关联的场景。
- **轮询间隔就是响应性的下界**：因为是轮询表而不是订阅推送流，响应速度受限于 poll interval；但正因为 reconcile 幂等、周期扫描兜底，丢弃一次入队不会造成永久损失。

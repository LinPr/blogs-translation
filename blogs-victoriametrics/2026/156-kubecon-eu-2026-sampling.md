# VictoriaMetrics 在 KubeCon：用回溯采样优化 OpenTelemetry 中的尾采样

> 原文标题：VictoriaMetrics at KubeCon: Optimizing Tail Sampling in OpenTelemetry with Retroactive Sampling
> 原文链接：https://victoriametrics.com/blog/kubecon-eu-2026-sampling/
> 发布日期：2026-04-16

---


## 核心要点

- 延迟过高（5 秒或更长）的 trace
- 其余（健康）trace 中的 1%
- 通过对比可以看到，回溯采样把压缩后的流量降低了 70%，同时节省了 60–70% 的 CPU 与内存资源
- 如基准测试所示，相比基于内存的 tail sampling，这个方案把内存占用降低了 80% 以上，代价是 CPU 利用率上升 5 倍
- 然而，采样之后真正被保留并写入存储的 trace，可能只占 10%——甚至更少，比如 1% 或 0.1%

## 导读

上个月，VictoriaMetrics 团队在 KubeCon Europe 2026 上做了一场关于**回溯采样（retroactive sampling）**的演讲。（全文分 6 个小节展开。）

---

我们写下这篇博客，作为这场演讲的文字实录，希望说明：在数据采集流水线中，回溯采样**相比 OpenTelemetry 中的 tail sampling**，能显著**降低出网流量、CPU 与内存占用**。

[](https://victoriametrics.com/blog/kubecon-eu-2026-sampling/intro.webp)基准测试对比（越低越好，细节见第 3 节）

## 1. 背景

我们从零讲起，照顾刚接触这些概念的读者；如果你已经熟悉，可以直接跳到第 2 节——不会错过重要内容。

### 1.1 分布式追踪

[](https://victoriametrics.com/blog/kubecon-eu-2026-sampling/trace.webp)一条 Trace

上图展示了一条 trace 是如何可视化的。分布式追踪的概念很直白：你有一个分布式系统，几十个微服务在处理单个请求时互相调用。每个微服务把自己的工作记录为一个 span，span 之间通过父子关系组织成一条 trace。

> 💡 **译注**：Trace（调用链）、Span（跨度）、SpanContext 是分布式追踪的三块基石。一次请求对应一条 trace，trace 由若干 span 组成，每个 span 记录一段具体的耗时操作（一次 DB 查询、一次 RPC 调用）；span 之间通过 parent-id 串成树。正因为 trace 是「事后才拼完整」的树，采样决策才有 head（入口就定）和 tail（等收齐再定）两种截然不同的时机。

Trace 可能很贵。一条 trace 可以包含数百甚至数千个 span，每个 span 从几百字节到几 KB 不等。如果你的网关每秒处理数百万个入向请求，你的微服务很容易以 GB/s 的速度产生 trace。采集、传输、处理这么大的数据量，会同时压垮你的带宽、CPU、内存和存储。

### 1.2 采样

采样是降低 trace 数据量最常见的手段。按发生时机，它可以分为两类：

- Head sampling（头部采样）
- Tail sampling（尾部采样）

**关于采样**

你可能知道还存在其它采样方式，但它们不在本文讨论范围内：

- Unit sampling：忽略 head 决策，在特定单元或服务内导出 span。
- Reverse sampling：子服务在发生感兴趣的事件后可以修正 head 决策，新的采样决策会通过 response 传播回去。
- 各种离线采样方案。

本文只聚焦于 tail-based sampling，但欢迎就其它采样方式提出讨论意见。

Head sampling 在分布式服务的入口处做决策，通常是在网关。网关——或者我们称之为「根服务」——决定保留还是丢弃这条 trace，并随请求（通过 header/metadata）把决策传播给子服务。

Head sampling 通常是随机的。即使 trace 中包含感兴趣的事件或异常，它也不会改变采样决策。它只是丢弃数据，根本不知道后面会发生什么。

另一方面，tail sampling 更贴合用户需求。它在收齐一条 trace 的所有 span 之后才做决策，因此能把 trace 的完整上下文纳入考虑。

在这种方式下，span 由各服务产生并导出到一个集中式 collector。等待一个指定的时间间隔、认为 trace 已经完整之后，collector 分析它并做出决策。如果被采样，就把 trace 转发到下一阶段（例如 trace 存储）。

下图示意 head sampling 与 tail sampling 的决策时机差异：

```
  Head sampling（入口即决策）        Tail sampling（收齐再决策）
  ┌──────────────────────────────────────────────┐    ┌──────────────────────────────────────────────┐
  │ 网关/根服务 收到请求                         │    │ 各服务只负责导出 span                        │
  │   ↓ 立刻掷骰子                               │    │   ↓ 全部发往 collector                       │
  │ keep? ▼ 决策写进 header                      │    │ collector 按 trace_id 聚合                   │
  │   ↓ 随请求传播给子服务                       │    │   ↓ 等 N 秒凑齐整条 trace                    │
  │ 子服务照做，不完整也丢/留                    │    │ 看完整上下文再决定 keep/drop                 │
  └──────────────────────────────────────────────┘    └──────────────────────────────────────────────┘
```

### 1.3 Tail sampling 的资源开销

Tail sampling 最大的问题是它有成本。在某些场景下，它甚至可能比「把全部 trace 都收下来」还贵。

Tail sampling 按 `trace_id` 聚合 span，并把它们缓冲在内存里。为了缓冲几秒到几分钟的数据，跑 tail sampling 的 collector 必须配备足够的内存。

有些技巧可以更早释放内存（比如一收到 root span 就做决策），但分布式系统中的网络延迟与投递不可靠性，使得任何方案都无法保证所有 span 一定会在某个事件或时间点之前到达。

结果就是，用户往往更倾向于更长的缓冲窗口，并希望在有限内存里存下更多数据。

除了内存成本，tail sampling 还会给其它资源带来开销，比如 CPU。在生产环境中，trace 数据通常无法由单个 collector 承载——它会先撞上纵向扩展的天花板。因此必须部署多个 collector 实例。而 tail sampling 需要按 `trace_id` 聚合 span，所以同一条 trace 的所有 span 必须被路由到同一个 collector。
这意味着**负载均衡器**是必需的：要么部署在 tail sampling collector 前面，要么通过 daemonset agent 来实现负载均衡。

总之，额外的路由与计算开销无法避免。

[](https://victoriametrics.com/blog/kubecon-eu-2026-sampling/load_balancing.webp)不同的负载均衡方案

最后但同样重要的一点，是**网络开销**。

在大多数场景下，trace 会跨节点转发。这会消耗节点带宽，而这部分可能不需要额外付费。

但一旦涉及跨集群、跨地域、跨云厂商的场景：

- 你需要为出网流量（egress）付费。
- 你可能还需要为跨云专线付费，才能拿到高带宽与低延迟。

然而，采样之后真正被保留并写入存储的 trace，可能只占 10%——甚至更少，比如 1% 或 0.1%。

[](https://victoriametrics.com/blog/kubecon-eu-2026-sampling/junk_data.webp)垃圾数据

也就是说，你为 100% 的 trace 付了全款，而其中大部分在几分钟后就被丢掉了。

## 2. 回溯采样

回溯采样（retroactive sampling）的核心思想很直白，可以概括为两点。

第一，**只把决策所必需的属性**发往中心 collector，同时把原始数据缓冲在边缘 agent 上，只在某条 trace 被采样时才去取回。

通过减少不必要的数据传输，它直接降低了：

1. 中心 collector 缓冲数据的内存占用。
2. 传输（编解码）与路由数据所消耗的 CPU 时间。
3. 传输所占用的网络带宽。

为了减轻边缘 agent 的内存压力，我们**用磁盘上的 FIFO 队列替代了内存缓冲**，从而进一步降低了它们的整体内存占用。

下面展开细节。

### 2.1 导出与回溯 trace

如果你仔细看看一个 span 携带的属性，再对照你使用的 tail sampling 条件，就会发现其中大部分属性与采样决策无关。

[](https://victoriametrics.com/blog/kubecon-eu-2026-sampling/attributes.webp)关键属性

举例来说，当用户想通过 tail sampling 保留以下几类 trace 时，`os.version`、`sdk.version`、`request.path`、`cmd` 这些属性几乎不提供任何价值：

- 包含错误的 trace。
- 延迟过高（5 秒或更长）的 trace。
- 其余（健康）trace 中的 1%。

collector 只需要 `trace_id`、每个 span 的 `start_time` 与 `end_time`，以及 `status_code` 就能做决策。

**回溯采样**的工作方式如下：

1. 每个节点上的 agent 缓冲 trace span，同时只抽取采样决策所需的属性发往 collector。
2. collector 做出采样决策，并把决策回传给各个 agent。
3. agent 根据决策检查已缓冲的 span，丢弃未被采样的，把被采样的剩余 span 发往 trace 存储。

就其本质而言，这种方式**仅用少量信息完成采样决策**，然后**回溯地为被采样的 trace 取回完整 span**。

[](https://victoriametrics.com/blog/kubecon-eu-2026-sampling/retroactive_sampling.webp)回溯采样

具体来说，发往 collector 的属性可以长这样。它们只有 33 字节，而一个完整 span 很容易超过 1 KB。因此相比缓冲完整 span 的传统 tail sampling，collector 缓冲这些属性所消耗的内存要少得多。

```
 +---------------------------+-----------------+-----------------+-----------------+
 |         16 bytes          |     8 bytes     |     8 bytes     |     1 byte      |
 +---------------------------+-----------------+-----------------+-----------------+
 |         trace_id          |    start_time   |     end_time    |   status_code   |
 +---------------------------+-----------------+-----------------+-----------------+
```

回溯采样中的 collector 在做出决策之前，行为与 tail sampling 类似。而一旦决策产生，collector 就把被采样的 `trace_id` 发回给所有 agent。这既可以用 push 方式实现，也可以用 pull 方式实现。

下图示意一次回溯采样的完整往返：

```
    ┌────────────────────────────────────────────────────┐
    │ ① agent 缓冲完整 span                              │
    │    ▼                                               │
    │ ② 只抽出 33 字节关键属性                           │
    │     trace_id + start/end + status                  │
    │    ▼                                               │
    │ ③ collector 决策                                   │
    │     sample?  keep / drop                           │
    │    ▼                                               │
    │ ④ 决策回传所有 agent                               │
    │     push 或 pull                                   │
    │    ▼                                               │
    │ ⑤ agent 丢未采样的                                 │
    │     被采样的 span ──▶ trace storage                │
    └────────────────────────────────────────────────────┘
```

### 2.2 原始数据缓冲的优化

回溯采样的一个关键在于：**原始 span 不再由 tail sampling collector 缓冲，而是改由 agent 缓冲**，只在需要时才取回。但如果我们直接沿用 tail sampling 所用的那套内存数据结构，那**只是把内存压力从中心 collector 转移到了边缘 agent，整体内存占用并没有下降**，这并不理想。

我们为进一步改进所做的，是**用磁盘上的 FIFO 队列替代内存缓冲**。

我们选择这个方案的理由如下：

1. agent 处理的数据量与中心 collector 不同。即使没有很高的读写速度，一块磁盘在**完全不做任何优化**的情况下也足以应付 agent 侧的场景。
2. 此外，磁盘数据结构设计有大量优化技巧可用，即使面对很高的数据吞吐也能高效支撑。

在我们的（原型）实现中，trace 数据的处理流程如下：

1. 从 trace span 中抽取关键属性并发往 collector 做采样，如 2.1 所述。
2. 随后把这一批 trace span marshal 成二进制数据，打上当前时间戳，作为一个 block 写入**磁盘 FIFO 队列**。
3. 一个后台 worker 持续消费这个 FIFO 队列。它先读取 header 字节作为时间戳，以此判断这些 block/span 已经在队列里待了多久。
4. 在确认——或**等到 span 超过配置的保留期限**（例如 1 分钟）之后，worker 此时应当已经收到了 collector 针对这个 block 的采样决策。它据此过滤掉未被采样的 span，把被采样的转发到 trace 存储。

下图示意 agent 侧的工作流：

```
┌────────────────────────────────────────────────────────────┐
│ ┌────────────────────────────────────────────────────────┐ │
│ │ ① 抽取关键属性 ──▶ sampling server                     │ │
│ └────────────────────────────────────────────────────────┘ │
│     │                                                      │
│     ▼                                                      │
│ ┌────────────────────────────────────────────────────────┐ │
│ │ ② 整批 span marshal 成二进制 + 时间戳                  │ │
│ │    写入 on-disk FIFO queue                             │ │
│ └────────────────────────────────────────────────────────┘ │
│     │                                                      │
│     ▼                                                      │
│ ┌────────────────────────────────────────────────────────┐ │
│ │ ③ 后台 worker 顺序消费 queue                           │ │
│ │    读 header 时间戳，判断已等待多久                    │ │
│ └────────────────────────────────────────────────────────┘ │
│     │                                                      │
│     ▼                                                      │
│ ┌────────────────────────────────────────────────────────┐ │
│ │ ④ 等满 retention（如 1 分钟）                          │ │
│ │    用已知决策过滤 → 转发 trace storage                 │ │
│ └────────────────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────────────┘
```

**Sampling Server 与 Collector**

如上图和第 3 节的基准测试所示，我们构建了 sampling server 来替代 collector，但两者的角色依然相似。

我们自己实现它，是因为 OpenTelemetry collector 中并不存在这样的实现。不过一旦这个想法被社区接受，我们完全可以用标准的 OpenTelemetry collector 来承担这项任务。

## 3. 基准测试对比

理论讲到这里就够了。

我们使用 OpenTelemetry Demo 配合流量回放跑了一轮基准测试，来验证回溯采样是否真的有用。

在这轮基准测试中，我们想比较**回溯采样**、**不采样**和**tail sampling**。我们部署了：

- 每个场景各一套「应用（负载生成器）+ OpenTelemetry agent + 作为 trace 后端的 VictoriaTraces」，分别负责产生 span、转发同节点上的 trace span、接收被采样的 span。
- 对于不采样（作为基线），agent 只做 batching 和 exporting。
- 对于 tail sampling（作为对照），我们在 agent 与 VictoriaTraces 之间部署了一组 OpenTelemetry collector。
- 对于回溯采样（作为对照），我们在 agent 与 VictoriaTraces 之间构建并部署了一组 sampling server。同时我们在每个 OpenTelemetry agent 中实现了回溯采样 processor，用来抽取关键属性并缓冲原始 span。

[](https://victoriametrics.com/blog/kubecon-eu-2026-sampling/benchmark_setup.webp)基准测试设计

在 15,000 到 30,000 spans/s 的负载下，我们观察到 CPU、内存占用与出网流量如下：

[](https://victoriametrics.com/blog/kubecon-eu-2026-sampling/benchmark.webp)对比（越低越好）

**关于资源口径**

- Out-traffic 指的是 OpenTelemetry agent 实际发出的流量——也就是跨节点传输的那部分流量。
- CPU 与内存占用只统计 OpenTelemetry agent、OpenTelemetry collector（若有）与 sampling server（若有）。这些数字反映了数据采集与采样流水线所消耗的资源。

作为参考，回溯采样所用的磁盘总空间如下。

[](https://victoriametrics.com/blog/kubecon-eu-2026-sampling/disk.webp)磁盘占用

通过对比可以看到，回溯采样把**压缩后的流量**降低了 70%，同时节省了 60–70% 的 CPU 与内存资源。与 tail sampling 相比，回溯采样只消耗 1.7 GB 磁盘空间，却省下了 4 GB 内存。

下图示意三种方案在「数据是否离开节点」这件事上的根本差异：

```
   ┌──────────────────────┐   ┌──────────────────────┐   ┌──────────────────────┐
   │        不采样        │   │    tail sampling     │   │       回溯采样       │
   ├──────────────────────┤   ├──────────────────────┤   ├──────────────────────┤
   │ span 全量            │   │ 先跨节点             │   │ 33B 跨节点           │
   │ 跨节点直发           │   │ 送到 collector       │   │ 原始 span 留本地     │
   │ 流量 100%            │   │ 再丢 90%             │   │ 采样后再取           │
   └──────────────────────┘   └──────────────────────┘   └──────────────────────┘
```

## 4. 讨论

每种方案都有优缺点，回溯采样也不例外——它不是银弹。

回溯采样的一个缺点是：**它提供给 collector 的决策信息很少**。

如果用户想基于 10 个属性做采样呢？那我们可以把所需的属性全部发往 collector，尽管这会额外消耗内存与带宽。最坏的情况下，如果用户想用一个 span 的所有属性做采样，那回溯采样就退化成了 tail sampling 的一个降级版本，失去了大部分价值。

```
+-------------+--------+------------------+---------------+---------------+----------------+
|  16 bytes   |   ...  |     128 bytes    |    64 bytes   |    8 bytes    |    64 bytes    |
+-------------+--------+------------------+---------------+---------------+----------------+
|  trace_id   |   ...  |   exception_log  |   user_agent  |  app_version  |    endpoint    |
+-------------+--------+------------------+---------------+---------------+----------------+
```

有没有替代方案？

### 4.1 变体：本地 + 回溯采样

如果本地 agent 就能判定某条 trace 应该被采样，我们其实不必把所有（与采样相关的）属性都发往 collector。

与采样相关的属性与条件可以分为两类：

1. 需要跨多个 span 聚合才能做出决策。例如：用所有 span 的 `start_time` / `end_time` 计算 trace 时长。
2. 不需要聚合。例如：基于 `endpoint` 取值做采样。

对于第一类属性，我们别无选择——必须发往中心 collector 做决策。

但对于第二类属性，agent 自己就能做采样决策。**剩下的只是把决策（`trace_id`）传播给其它 agent**，让它们也把相应的 span 发往 trace 存储。

所以回到刚才的问题：如果用户想基于 10 个属性做采样呢？我们只需要传输少量（第 1 类）属性的数据，再加上由其余（第 2 类）属性确定出的被采样 `trace_id`。

这意味着带宽占用依然受到约束，并不会随着采样属性或条件的增加而必然增长。

从数据结构角度看，上面举例的那些属性（128 字节的 `exception_log`、64 字节的 `user_agent`）可以被一个 1 字节的 `sampled` 标志有效地替代。

```
+-------------+-------------------+-------------------------+-------------------------+
|   1 byte    |     16 bytes      |        8 bytes          |        8 bytes          |
+-------------+-------------------+-------------------------+-------------------------+
|   sampled   |     trace_id      |    start_time (opt)     |     end_time (opt)      |
+-------------+-------------------+-------------------------+-------------------------+
```

对 agent 的讨论到这里就够了。但别忘了 collector。在这个设计中，collector 应该承担两项任务，而不是一项：

1. 照常执行回溯采样。
2. 如果 agent 已经做出了本地采样决策，collector 必须把它与回溯采样的结果合并，并把最终决策传播给所有 agent。

### 4.2 另一种方案：基于磁盘的 tail sampling

前面提到过，回溯采样显著的内存节省，源自把 OpenTelemetry agent 里的内存换成了磁盘。同样的思路也可以应用到 tail sampling 上。虽然它无助于降低网络带宽，但依然有收益。

OpenTelemetry 社区已经有一个把内存数据卸载到磁盘的提案：
[#42326](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/42326)。具体来说，它使用 [Pebble](https://github.com/cockroachdb/pebble)——一个用 Go 实现的键值存储——作为盘上存储。

[![#42326 [processor/tailsampling] Offloading trace storage to disk for scalability](/blog/kubecon-eu-2026-sampling/disk_based_tailsampling.webp)](/blog/kubecon-eu-2026-sampling/disk_based_tailsampling.webp)#42326 [processor/tailsampling] Offloading trace storage to disk for scalability

如[基准测试](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/42326#issuecomment-3992297512)所示，相比基于内存的 tail sampling，这个方案把内存占用降低了 80% 以上，代价是 CPU 利用率上升 5 倍。

| Metric | In-Memory | Pebble (Disk) | Relative |
| --- | --- | --- | --- |
| Peak memory (MB) | 3420.63 | 638.78 | -81.32% (0.19x) |
| Avg memory (MB) | 2646.63 | 471.15 | -82.20% (0.18x) |
| Avg CPU (%) | 12.88 | 96.59 | +649.92% (7.50x) |
| Peak CPU (%) | 42.14 | 230.67 | +447.39% (5.47x) |

由于这还不是稳定实现，这些数字很可能会在后续迭代中改善。我们希望将来把它纳入与回溯采样的对比中。

现在能对比的是数据结构：

- 无论是用 Pebble 还是其它盘上键值数据库，按 `trace_id` 查找都需要随机磁盘 I/O。为加速查询，数据需要按 `trace_id` 排序——这会在数据持久化时引入额外开销。
- 相反，回溯采样用磁盘 FIFO 队列来降低内存占用，同时把最关键的 `trace_id` 查找留在内存中以保证速度。我们顺序消费 FIFO 队列以最大化顺序读性能，再与内存中的采样决策做比对。

正如基准测试所观察到的，回溯采样的设计带来了不错的性能表现。

## 5. 总结

通过 KubeCon + CloudNativeCon 上的演讲以及这篇博客，我们希望**分享回溯采样背后的核心思想，而不只是它的具体实现**。着眼于减少不必要的数据传输，用户就能同时优化带宽、CPU 与内存占用。

此外，基于磁盘的设计非常值得探索——无论是 tail sampling 还是回溯采样。我们见过不少基于 Kafka 等延迟消息队列的采样方案，它们与回溯采样的思路有重叠。我们相信基于磁盘的设计潜力巨大。

说到实现：我们基准测试所用的回溯采样方案目前仍是原型，但我们计划把它作为新的 processor 捐献给 OpenTelemetry collector，让更多用户受益。

我们还计划把同样的能力加到 VictoriaTraces 自己的 agent（vtagent）中，目标时间是 2026 年下半年——100% 开源。敬请期待。

## 6. 延伸阅读

回溯采样的想法源自 NSDI 2023 的论文 [The Benefit of Hindsight: Tracing Edge-Cases in Distributed Systems](https://www.usenix.org/conference/nsdi23/presentation/zhang-lei)，作者是 Lei Zhang。

虽然其实现与 VictoriaMetrics 的原型不同，但论文详细阐述了大量设计细节与潜在权衡。

我们强烈建议对此话题感兴趣的读者去读一读，以理解最初的设计。

---

[](https://victoriametrics.com/blog/kubecon-eu-2026-sampling/1.webp)VictoriaMetrics 在 KubeCon #1

[](https://victoriametrics.com/blog/kubecon-eu-2026-sampling/2.webp)VictoriaMetrics 在 KubeCon #2

[](https://victoriametrics.com/blog/kubecon-eu-2026-sampling/3.webp)VictoriaMetrics 在 KubeCon #3

---

## 总结

**关键结论**

- 延迟过高（5 秒或更长）的 trace
- 其余（健康）trace 中的 1%
- 通过对比可以看到，回溯采样把压缩后的流量降低了 70%，同时节省了 60–70% 的 CPU 与内存资源

**行文脉络**

- 1. 背景
- 2. 回溯采样
- 3. 基准测试对比
- 4. 讨论
- 5. 总结
- 6. 延伸阅读

*（本段由正文结构与核心要点自动整理。）*

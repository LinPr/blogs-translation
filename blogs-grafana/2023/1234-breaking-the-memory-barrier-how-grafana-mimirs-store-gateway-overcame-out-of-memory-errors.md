# 打破内存壁垒：Grafana Mimir 的 store-gateway 如何战胜 OOM 错误

> 原文标题：Breaking the memory barrier: How Grafana Mimir’s store-gateway overcame out-of-memory errors
> 原文链接：https://grafana.com/blog/breaking-the-memory-barrier-how-grafana-mimirs-store-gateway-overcame-out-of-memory-errors/
> 发布日期：2023-07-07

---


## 核心要点

- （想深入了解查询分片如何工作，可以读这篇《我们如何把 Grafana Mimir 查询性能提升最多 10 倍》
- 流式 store-gateway 把 OOM 错误减少了约 90%
- 视请求大小而定，预加载把请求延迟最多降低了 60%
- 这条查询按 1 分钟间隔计算 test 集群中所有节点的 CPU 使用率
- 2022 年 3 月公开发布以来，Mimir 一直为「任意规模下存储与查询指标」而设计

## 导读

Grafana Mimir 是一个[开源](https://github.com/grafana/mimir)分布式时序数据库。[2022 年 3 月公开发布](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=breaking-the-memory-barrier-how-grafana-mimirs-store-gateway-overcame-out-of-memory-errors&plcmt=in-text)以来，[Mimir](https://grafana.com/oss/mimir/?pg=breaking-the-memory-barrier-how-grafana-mimirs-store-gateway-overcame-out-of-memory-errors&plcmt=in-text) 一直为「任意规模下存储与查询指标」而设计。它高可用、高性能、成本高效，是驱动 [Grafana Cloud Metrics](https://grafana.com/products/cloud/metrics/?pg=breaking-the-memory-barrier-how-grafana-mimirs-store-gateway-overcame-out-of-memory-errors&plcmt=in-text) 的底层系统，也被一个不断壮大的开源社区使用——其中包括个人用户、小型创业公司，以及像 [OVHcloud](https://grafana.com/blog/2023/05/05/5-reasons-why-ovhcloud-migrated-its-time-series-data-to-grafana-mimir/?pg=breaking-the-memory-barrier-how-grafana-mimirs-store-gateway-overcame-out-of-memory-errors&plcmt=in-text) 这样的大企业。（全文分 4 个小节展开。）

---

历史上，Mimir 最大的挑战之一是查询时可能无上限的内存占用。当收到一个高基数或长时间范围的查询时，Mimir 会先把所有匹配该查询选择器与时间范围的指标数据全部加载进来，再交给 PromQL 引擎处理。

为克服这一点，Mimir 引入了若干技术。一条查询可以按时间与按序列分片切成多个部分查询（partial query），然后每个部分查询可以在多台机器上并发执行，从而有效降低单个部分查询的 CPU 与内存占用，并加快其执行速度。部分查询的结果随后会被聚合到一起，再返回给客户端。（想深入了解查询分片如何工作，可以读这篇[《我们如何把 Grafana Mimir 查询性能提升最多 10 倍》](https://grafana.com/blog/2022/07/20/how-we-improved-grafana-mimir-query-performance-by-up-to-10x/?pg=breaking-the-memory-barrier-how-grafana-mimirs-store-gateway-overcame-out-of-memory-errors&plcmt=in-text)。）

然而对于处理数十甚至数百 GB 的极复杂查询，即便单个部分查询也可能占用大量内存，最终导致 OOM 错误。正因如此，几个月前我们启动了一个复杂的项目来攻克这个问题，改进 Mimir，使它能够以**有界的内存占用**运行任何查询。

尽管这项工作仍在进行，但已经达成了若干里程碑，这篇博客是系列文章的开篇，用来展示我们在 Mimir 里改了什么，以及在内存占用方面取得的关键成果。

> 💡 **译注**：这里「有界内存占用（bounded memory utilization）」是整个改进的核心目标，值得说清它和「省内存」的区别：
>
> - **省内存**是一个程度问题：把每序列的字节数从 200 降到 150，仍然是「随序列数线性增长」。
> - **有界**是一个**结构性**承诺：无论查询命中 1 万条还是 100 万条序列，单个请求的内存峰值都是一个**与数据量无关的常量**。
>
> 这个区别之所以重要，是因为「线性增长但系数更小」永远无法防住 OOM——只要用户能写出足够大的查询，就一定能突破。而一旦内存占用与数据量解耦，OOM 就从「必然会发生、只是早晚」变成了「可以通过并发数控制」的问题。文中的做法是**批处理 + 流式发送**：不再一次性把 N 条序列的标签与 chunk 全读进内存，而是每批 5 千条，发完一批、处理下一批、回收上一批的内存。

## Grafana Mimir 中的指标查询是如何执行的

在展示我们在 Mimir 中做的改进之前，先退一步，理解一条指标查询是怎么执行的。

Mimir 采用[基于微服务的架构](https://grafana.com/docs/mimir/latest/operators-guide/architecture/about-grafana-mimir-architecture/?pg=breaking-the-memory-barrier-how-grafana-mimirs-store-gateway-overcame-out-of-memory-errors&plcmt=in-text)。系统由多个水平可扩展的微服务（称为*组件*）构成，它们可以各自独立、并行运行。这些组件既可以用[微服务部署模式](https://grafana.com/docs/mimir/latest/operators-guide/architecture/deployment-modes/?pg=breaking-the-memory-barrier-how-grafana-mimirs-store-gateway-overcame-out-of-memory-errors&plcmt=in-text#microservices-mode)逐个部署，也可以用[单体部署模式](https://grafana.com/docs/mimir/latest/operators-guide/architecture/deployment-modes/?pg=breaking-the-memory-barrier-how-grafana-mimirs-store-gateway-overcame-out-of-memory-errors&plcmt=in-text#monolithic-mode)打包进同一个进程。以微服务模式部署时，每个独立组件都可以水平扩展，把负载分散到多台机器上。

进入 Grafana Mimir 的查询先到达 query-frontend。query-frontend 负责查询结果缓存查找，并把查询分片成多个更小的部分查询。这些部分查询被放进 query-frontend（或可选的 query-scheduler）里的内存队列。

真正的查询执行发生在 querier，也就是 PromQL 引擎运行的地方。querier 扮演 worker 的角色，从 query-frontend（或可选的 query-scheduler）队列中拉取查询来执行。

要执行一条查询，querier 需要取出与该查询的标签匹配器（label matcher）和时间范围相匹配的指标数据。最新的指标数据从 ingester 的内存与本地磁盘读取，更老的数据则从对象存储读取——那里用的是 Prometheus TSDB block 格式。

### store-gateway 是什么？

querier 不直接访问对象存储。它们要经过 store-gateway——Grafana Mimir 中一个专用服务，负责以优化的方式从对象存储取指标数据，并且在实际读取存储之前有好几层缓存。

querier 从 ingester 与 store-gateway 取到指标数据后，运行 PromQL 引擎处理数据并产出该部分查询的结果。最后，各部分查询的结果由 query-frontend 合并，聚合后的结果返回客户端。

这篇博客中，我们将聚焦 store-gateway 以及它完成用户查询所走的路径。

下图示意一次指标查询在 Mimir 各组件间的流转：

```
  客户端
    │ PromQL
    ▼
┌──────────────────┐   查询分片 + 结果缓存
│  query-frontend  │──────────────────────┐
└────────┬─────────┘                      │
         │ 部分查询放入内存队列             │
         ▼                                │
┌──────────────────┐                      │
│ query-scheduler  │（可选）              │
└────────┬─────────┘                      │
         │ querier 主动拉取               │
         ▼                                │
┌──────────────────┐   最近数据           │
│     querier      │◀──────── ingester    │
│  （PromQL 引擎） │      （内存 + 本地盘）│
└────────┬─────────┘                      │
         │ 老数据（TSDB block）            │
         ▼                                │
┌──────────────────┐   多层缓存           │
│  store-gateway   │◀──────── 对象存储    │
└──────────────────┘                      │
                                          │
         ┌────────────────────────────────┘
         ▼ 合并各部分查询结果
      返回客户端
```

注意 querier 是**主动拉取**任务的（而不是被推），这是无状态 worker 池的常见设计：worker 挂了任务自然回到队列，不需要协调谁该处理。

## 无上限的内存占用问题

store-gateway 的主要问题是：为服务单条查询，它可能分配无上限的内存，最终导致 OOM 错误、让 store-gateway 崩溃。

*注：这些崩溃通常会被 querier 优雅地处理——重试另一个 store-gateway 副本，所以这些失败不一定变成用户可见的错误。但如果这类失败发生得足够多，且某个 block 没有可用的 store-gateway 副本去读，用户查询就会失败。*

为了更好地理解这个问题，以及我们如何改造 store-gateway 让它以有界内存运行任何查询，我们拿最常见的 Prometheus 查询当例子：

`sum(rate(node_cpu_seconds_total{cluster=”test”}[1m]))`

这条查询按 1 分钟间隔计算 `test` 集群中所有节点的 CPU 使用率。store-gateway 负责找出所有匹配向量选择器 `node_cpu_seconds_total{cluster=”test”}`、且在查询起止时间之间的时间序列（下文简称「序列」）与样本，并把它们返回给 querier。

store-gateway 取序列数据要经历三个主要步骤：

1. **找出序列 ID**：store-gateway 先找出所有匹配指标名 `node_cpu_seconds_total` 的序列 ID，再找出所有匹配标签匹配器 `cluster=”node-1”` 的序列 ID，最后求两个集合的交集，得到匹配该查询向量选择器的序列 ID 列表。
2. **取序列标签与 chunk 引用**：对于上一步找到的每个序列 ID，store-gateway 取出序列标签，把序列从数字 ID 还原成实际的唯一标签集合；并取出指向查询时间范围内所含样本的 chunk 的引用。chunk 是按 Prometheus TSDB block 格式存储的、压缩后的样本序列（时间戳-值对）。
3. **取真正的 chunk 数据**：最后，对每个 chunk 引用取出真正的 chunk 数据。

*注：上面描述的工作流，从发给对象存储的操作数量看显得非常耗资源，但 store-gateway 用了若干技术来优化执行，把对象存储 API 请求降到最低。例如取 chunk 时，同一个 TSDB 段文件中位置相近的多个 chunk 会被一次性取回。索引查找与 chunk 查找前面也各有一层缓存。*

直到最近，store-gateway 都是把这三个步骤完整做完之后，才把序列数据发回 querier。实践上这意味着：store-gateway 算出每一步的结果并保存在内存里——作为下一步的输入（序列 ID 与 chunk 引用），或作为要返回给 querier 的结果（序列标签与 chunk）。

下面的图展示了在我们近期改动之前 store-gateway 的工作方式，重点标出实际内存是在什么时候释放的：

```
旧实现：三步全部做完，内存最后才一次性释放

  对象存储
     │
     ▼
┌─────────────────────────────────────────────┐
│ 步骤 1  找序列 ID                            │
│   ┌──────────────────────┐                  │
│   │ [id][id][id] ... 全程 │──┐ 留存          │
│   └──────────────────────┘  │               │
│ 步骤 2  取标签 + chunk 引用  │               │
│   ┌──────────────────────┐  │               │
│   │ labels / refs 全量    │──┤ 留存          │
│   └──────────────────────┘  │               │
│ 步骤 3  取 chunk 数据        │               │
│   ┌──────────────────────┐  │               │
│   │ chunks 全量字节       │──┤ 留存          │
│   └──────────────────────┘  │               │
└─────────────────────────────┼───────────────┘
                              │ 三步都完成后
                              ▼ 才发回 querier
                        ┌───────────┐
                        │  querier  │
                        └───────────┘
        内存峰值 ≈ f(序列总数)，随查询大小线性增长 ▲
```

对单条查询保留几千条序列的标签与 chunk 在内存里不是问题，但当单个 store-gateway 副本有多个在途请求、各自要取数十万甚至上百万条序列时，这个模式的缺陷就暴露了。

为了抑制这个问题，store-gateway 曾受一个并发上限保护，用来控制同时处理的请求数。然而即便少量并发请求也可能驱动海量内存占用。当几个大请求同时落到同一个 store-gateway 副本上，它就容易遇到 OOM 错误并崩溃。

除了并发上限，我们还随时间做了若干微优化，降低了单个请求内每条序列的内存开销。但归根到底，所需内存仍然是「查询触及序列数」的函数。

随着客户数量增长、规模不断扩大，我们清楚必须从根上解决这个问题，重新思考 store-gateway 里数据是如何被取的。换句话说，现在是时候把**内存占用峰值**与**查询的实际大小**解耦，让内存占用有界——无论 store-gateway 在为哪条查询取数据。

## 批处理与流式传输来救场

从占用角度看，分配的内存主要来自哪里？如上所述，涉及几个主要数据结构：序列 ID、序列标签、chunk 引用，以及真正的 chunk 数据。

一个**序列 ID** 是 8 字节整数。例如一百万个序列 ID 的数组只需 8MB 内存。通常序列 ID 列表的内存占用并不显著。（不过事后发现这不总是成立，它引出了另一项优化，我们会在后续博客中讲。）相反，**序列标签**、**chunk 引用**与 **chunk 数据**才是 store-gateway 里内存占用最大的部分。

那么，我们能不能限制 store-gateway 为任一请求保存在内存里的 chunk 与序列标签？可以！我们可以把工作分批，并渐进地把数据流式传给 querier。我们就是这么做的：不再一次性加载全部标签、chunk 引用与 chunk，store-gateway 现在以小批次加载，并渐进地发给 querier。

下面的图展示流式 store-gateway 的工作方式：

```
流式实现：分批加载，边取边发，发完即回收

  对象存储
     │
     ▼
┌──────────────────────────────────────────────┐
│ 一次性算出完整序列 ID 列表（仍是前置成本）    │
└──────────────────────┬───────────────────────┘
                       │ 切成 N 批，每批 5k
                       ▼
   ┌─────────┐   ┌─────────┐   ┌─────────┐
   │ 批 1    │   │ 批 2    │   │ 批 N    │
   │labels   │   │labels   │   │labels   │
   │chunks   │   │chunks   │   │chunks   │
   └────┬────┘   └────┬────┘   └────┬────┘
        │ 发送        │ 发送        │ 发送
        ▼             ▼             ▼
   ┌──────────────────────────────────────┐
   │              querier                 │
   └──────────────────────────────────────┘
        │             │             │
        ▼             ▼             ▼
     回收批 1      回收批 2      回收批 N

  内存峰值 ≈ f(单批大小)，与序列总数无关 ●
```

批处理工作负载并把数据流式传给 querier，让 store-gateway 能把内存占用与「为该请求实际取了多少数据」解耦。例如，一个 store-gateway 服务需要取 10 万条序列的请求，会分成 20 批、每批 5 千条来取。加载完一批后，store-gateway 把这一批发回 querier，然后处理下一批，并回收上一批用过的内存。

在 Grafana Labs，我们几个月前就把这个改动推上了生产环境，此后 store-gateway 的 OOM 错误率显著下降。

为了测试流式 store-gateway 的性能，我们把它与它的非流式实现一起部署，在服务完全相同请求的情况下对比两者的 OOM 错误率。

下图中，左边是部署了流式实现的 store-gateway 的 OOM 错误率，右边是使用旧的、非流式实现的 store-gateway 的同类错误率。**流式 store-gateway 把 OOM 错误减少了约 90%。**

流式 store-gateway 听起来是个简单的概念，但我们在底层引入了许多变更。最终我们实际上得到了一套几乎全新的实现。我们还引入了若干微优化，减少数据结构中的内存拷贝与间接寻址；也不得不解耦不同数据类型的加载，以便在同一条请求内为不同批次复用它们。

> 💡 **译注**：「批处理 + 流式」之所以能真正降低内存峰值，关键在于**内存回收的时点**被提前了。用文中的 10 万序列请求举例：
>
> | 阶段 | 旧实现 | 流式实现 |
> |------|--------|---------|
> | 峰值内存 | 全部 10 万序列的标签 + chunk 同时在内存 | 约 5 千序列的标签 + chunk |
> | 内存何时释放 | 请求结束后统一释放 | 每批发完即可回收 |
> | 与查询大小的关系 | 线性增长 | 与查询大小**无关** |
>
> 但要注意一个隐含前提：GC 必须真的能回收。如果实现里不小心让上一批的对象仍被引用（比如闭包捕获、全局缓存未清理），那么「逻辑上回收了」但「物理上没回收」，内存峰值照样会涨上去。文中提到「引入若干微优化减少内存拷贝与间接寻址」「解耦不同数据类型的加载以便复用」——这些正是为了让每个批次的对象尽快失去引用。
>
> 顺带解释 **chunk**：它是 TSDB 里实际存放样本的地方，把一段时间内的（时间戳, 值）对压缩成一块。一个 block 目录下分成 index（索引）、chunks（数据）、meta.json 三部分。所以第 2 步拿到的是「引用（offset）」，第 3 步才按引用去读真正的字节——这正是可以分批的原因：引用很小，数据很大。

### 好，那延迟呢？

流式 store-gateway 是分批处理请求的。考虑到 store-gateway 要等一批数据发给 querier 之后才加载下一批，你可能会认为请求延迟会增加。设计时我们也这么想，但测试之后发现并不会。

为什么？因为我们引入了预加载（preloading）。实践上，store-gateway 在把一批数据发给 querier 的同时，就开始加载下一批，如下图所示。

```
时间轴 →

无预加载（串行）：等待与加载互相空转
  │<─ 加载批1 ─>│<─ 发送批1 ─>│<─ 加载批2 ─>│<─ 发送批2 ─>│

有预加载（流水线）：发送与下一次加载重叠
  │<─ 加载批1 ─>│<─ 加载批2 ─>│<─ 加载批3 ─>│
                │<─ 发送批1 ─>│<─ 发送批2 ─>│
                ▲             ▲
              流水线开始     两者并行推进

  关键：加载（读对象存储，慢）与发送（写网络，慢）
        是两种不同资源，重叠后总耗时 ≈ max 而非 sum
```

在深入研究了单个请求的时间分布之后，我们发现相当多的时间花在准备并把响应发回 querier 上。视请求大小而定，**预加载把请求延迟最多降低了 60%**。

原文此处给出了两张图表，展示生产环境中两套 store-gateway 部署在服务完全相同请求时的平均响应时间与 99 分位响应时间（毫秒），流式实现（含预加载）的曲线明显低于非流式实现。

### 再也不会有 store-gateway OOM 了……永远？

即便 OOM 错误率已大幅下降，store-gateway 仍可能 OOM。为什么？主要有三个原因：

1. **在途请求数很多**：有了流式 store-gateway，单条请求的内存占用是有界的。但大量在途请求可能累加成 store-gateway 的总内存占用，最终导致 OOM。因此，微调前面提到的并发上限仍然很重要，以把总内存占用控制在合理范围。
2. **巨大的序列 ID 列表**：如上所述，流式 store-gateway 仍需预先算出匹配标签匹配器的完整序列 ID 列表。为做到这一点，store-gateway 需要找出匹配每个标签匹配器的序列 ID，然后求交集。尽管一个序列 ID 只是 8 字节整数，但如果查询的向量选择器包含若干匹配器、每个都匹配大量序列，内存占用仍可能显著飙升。例如 10 个标签匹配器、每个匹配 1 亿条序列，就需要在内存里保留 10 × 1 亿 × 8 字节 ≈ 8GB。这个问题正是我们引入另一项优化的主题——改进选择序列 ID 的方式，并把某些标签匹配器的求值推迟到更后阶段。我们会在后续博客中深入讲这个话题。
3. **标签名与标签值 API**：store-gateway 不只负责取序列数据。Prometheus API 包含这样的端点：给定一些标签选择器，列出可能的标签名与标签值。这些端点常用来支撑 Grafana 仪表盘里的[模板变量](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=blog&plcmt=body-txt)等功能。在 Grafana Mimir 中，store-gateway 负责为对象存储中的 block 提供这些 API。计算标签名列表实质上等价于：为各匹配器取序列标签，然后在结果里翻找唯一的标签名。步骤与取序列数据相同，但不需要取 chunk 数据。在把流式 store-gateway 铺到即时查询与范围查询之后，我们把同样的概念应用到了获取标签名与标签值的 API 上。尽管概念上看起来一样，我们在为标签名与标签值 API 实现时确实发现了一些低效之处，这引出了进一步的优化，我们会在后续博客中讲。

## Grafana Mimir 的下一步

这篇博客中，我们介绍了问题，并解释了我们在 Mimir store-gateway 中所做的改进，以保证单条查询的指标数据永远不会被完整加载到内存。取而代之的是，数据从对象存储渐进读取、处理，并以流式方式更高效地发给 querier。

在未来的文章中，我们会覆盖其他改进，包括 querier 如何利用流式传输、我们为什么移除了 store-gateway 中所有内存映射（memory mapping）的用法，以及 store-gateway 中引入的一项优化技术——用于找出匹配标签匹配器的序列，从而降低查询 Prometheus TSDB 索引时的 CPU 与内存占用。

想了解更多 Grafana Mimir，请查看我们的免费网络研讨会「[Grafana Mimir 入门：可扩展到 10 亿指标及以上的开源时序数据库](https://grafana.com/go/webinar/intro-to-grafana-mimir/?pg=blog&plcmt=body-txt)」以及 [Grafana Mimir 文档](https://grafana.com/docs/mimir/latest/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 与仪表盘的最简单方式。我们近期为慷慨的永久免费额度新增了特性，包括三个用户可使用全部企业级插件。而且有适合各种使用场景的方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- （想深入了解查询分片如何工作，可以读这篇《我们如何把 Grafana Mimir 查询性能提升最多 10 倍》
- 流式 store-gateway 把 OOM 错误减少了约 90%
- 视请求大小而定，预加载把请求延迟最多降低了 60%

**行文脉络**

- Grafana Mimir 中的指标查询是如何执行的
- 无上限的内存占用问题
- 批处理与流式传输来救场
- Grafana Mimir 的下一步

*（本段由正文结构与核心要点自动整理。）*

# \[KubeCon 回顾\] 为大规模性能而配置 Cortex

> 原文标题：\[KubeCon Recap\] Configuring Cortex for Maximum Performance at Scale
> 原文链接：https://grafana.com/blog/kubecon-recap-configuring-cortex-for-maximum-performance-at-scale/
> 发布日期：2019-12-03

---

## 核心要点

- Cortex 的可配置性来自 500 个左右的 flag（`./cortex --help` 打印 1,005 行），每个组件都能单独调；仅缓存组件就有 20 个 flag，而它在至少 5 处被使用。
- 排障入口是两块开源 dashboard：writes dashboard 按 RED 方法排布 QPS 与延迟，一眼看出是 gateway、distributor 还是 ingester 出的问题。
- ingester 每个实例的活跃序列限制在 100 万到 150 万之间（Grafana Labs 用 1M series / 16GB RAM，Weaveworks 用 4M / 64GB），序列越多查询越慢。
- 把最近两天的数据放进 memcached，因为 99.9% 的查询只落在最近两天；这既提速也降低了 GCS / BigTable 的负载。
- 读路径的难点在于查询大小差异极大，无法只按延迟分页，所以 Grafana Labs 对一切都告警——足够快的时候极少被呼。
- 关键限制清单：租户默认限额要低、querier 与 query frontend 的查询长度上限必须不同（7 天 vs 500 天）、用基数上限防 OOM、超过 12 小时的查询不打 ingester、36 小时以上的索引永久缓存。

## 导读

这是 Goutham Veeramachaneni 在 KubeCon + CloudNativeCon 上那场「我们是怎么 DDoS 掉自己 Cortex 的」的整理，回答一个很具体的问题：Cortex 号称能水平扩展，那为什么一上量还是会卡、会 OOM、会被呼？答案大多不在代码里，而在配置里——而 500 个 flag 意味着「能调」和「调对」之间隔着很远的距离。文章按写路径、读路径、限额三段走，每段都给出可以直接照抄的做法：用 RED dashboard 定位瓶颈组件、按 6 小时 chunk 与 12 小时边界决定要不要打 ingester、把 querier 的查询长度压到 7 天而让 query frontend 拆成 500 天。读完你能拿到一份可落地的 Cortex 运维清单，也能理解 Loki 为什么适用同样的建议。

---

在上个月这场 KubeCon + CloudNativeCon 的演讲里，Grafana Labs 软件工程师 Goutham Veeramachaneni 深入讲了如何确保你的 Cortex 能随用量一起扩展。用他自己的话说，就是「我们是怎么把自家 Cortex DDoS 掉的每一种方式」。

Veeramachaneni 同时是 [Prometheus](https://grafana.com/oss/prometheus/?pg=kubecon-recap-configuring-cortex-for-maximum-performance-at-scale&plcmt=in-text) 和 Cortex 的 maintainer，也是 Loki 的合著者。他指出，既然「Loki 也构建在 Cortex 之上，那么我讲的关于 Cortex 的一切同样适用于 Loki」。

他说，过去一年半，指着一张 Cortex 架构图，「我一直在这个庞然大物的 on-call 轮值上」。而他也补充说，自己学到的是它「其实很容易驯服」。

这在很大程度上要归功于 Cortex 的可配置性。`./cortex --help` 会打印 1,005 行，大约 500 个 flag。「这意味着你可以逐个调整 Cortex 的每一处，」他说。「我们有一堆可组合的组件。」举个例子：Cortex 有一个缓存组件，支持 memcache、redis 和内存缓存。单这一个组件就有 20 个 flag，用来配置包括元素过期时间在内的所有东西。而这个缓存至少在 5 个不同地方被使用，于是仅缓存组件就产生了 100 个 flag。

Veeramachaneni 把演讲剩下的时间都花在拆解「怎么为规模配置 Cortex」上。

> 💡 **译注**：500 个 flag 为什么是问题而不是卖点？因为它把「可调」变成了「必须调」——默认值只能对中等规模合理，一旦写入量或序列数上一个量级，某些默认值就会变成瓶颈，而找出是哪一个，靠的不是读代码而是看 dashboard。这也是他后面反复强调 RED dashboard 的原因：在 500 个参数里定位问题，观测面板比文档更可靠。

## 写路径

在写路径上，Prometheus 写入 gateway，gateway 做鉴权、加上 tenant ID 和 tenant header，然后转发给 distributor。distributor 再发给 ingester。ingester 把一个个单独的 sample 攒成更大的 chunk，然后写入 BigTable、GCS 和缓存。

下图是这条链路的组件顺序：

![Cortex 写路径：gateway 负责鉴权与注入 tenant header，distributor 按序列分片，ingester 把 sample 攒成 chunk 后落进 BigTable / GCS 与缓存。](/images/posts/grafana/308-kubecon-recap-configuring-cortex-for-maximum-performance-at-scale/01-write-path.svg)

### Writes dashboard

想象你在运维 Cortex，然后因为写入失败被呼了，或者 Prometheus 的 remote write 因为写不够快而开始落后。你怎么办？「这就是我给 Cortex 做 on-call 的 playbook，」他说。「因为写入被呼，我就打开那个叫 Cortex writes dashboard 的东西。」

这块 dashboard 已经开源，按 [RED 方法（如何为分布式应用做埋点）](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/?pg=kubecon-recap-configuring-cortex-for-maximum-performance-at-scale&plcmt=in-text)组织，尤其适合 RPC 系统。你需要跟踪 Requests、Errors 和 Duration。「如果你有分布式系统，就可以做出这种高度一致的模板化 RED dashboard，它一眼就能告诉你系统哪里有问题、哪里没问题，」Veeramachaneni 说。

他解释说，Cortex「就像一个分层应用：A 调 B，B 调 C，C 调 D，而（dashboard 上）左边是 QPS，右边是延迟。妙处在于，如果某一格变红了——比如你看到 gateway 是红的，说明在抛 500 错误，distributor 也是红的，但 ingester 是绿的——你立刻就能明白是 distributor 在抛这些错误，该去看 distributor 的日志，而不是 ingester 的日志。」

延迟同理。如果写入延迟有 40 毫秒，而你看到 ingester 的延迟只有 5 毫秒，那就说明是 distributor 在增加这段延迟。

### Scaling dashboard

当公司签下第一批 Cortex 即服务的客户时，Veeramachaneni 发现事情开始变慢，因为他没有扩得足够多。于是他们做了两块扩缩容 dashboard：基于负载（workload-based）的扩缩容，以及基于资源（resource-based）的扩缩容。

在基于资源扩缩容的这个例子里，「实际上有 12 个副本，但如果你看 CPU 使用量和 CPU requests，你需要的是 30 个副本，」Veeramachaneni 说。「所以我看一眼这块 dashboard 就知道问题在哪了。」

关于基于负载的扩缩容，他说：「ingester 组件存储最近 6 到 12 小时的数据。所以本质上你把所有 sample 都发给 ingester，它把这些样本按 6 小时的 chunk 攒起来，再把 chunk 写入 BigTable 或 DynamoDB，目的就是降低写放大、并拿到压缩之类的好处。我们限制单个 ingester 能承载的活跃序列数，因为我们注意到，不管是 6 小时还是 12 小时，写入时占用的内存都取决于它有多少活跃序列；我们把这个活跃序列数限制在 100 万到 150 万之间。」

Veeramachaneni 提醒说，这些限制应该取决于你的使用场景。另外，如果 ingester 承载的序列太多，查询就会增加一些延迟；序列少一些，查询会更快。要清楚这里面的权衡。「你得先摸清一个数字，然后就守住它，」他说。「Weaveworks 的 Bryan 用 64 GB 内存跑 400 万序列的 Cortex，而我们用 16 GB 内存跑 100 万序列。」

需要注意的是，ingester 组件目前还不能自动扩缩容，但应该很快就可以了——一旦[这个 PR](https://github.com/cortexproject/cortex/pull/1764) 合并。

> 💡 **译注**：为什么「6 小时还是 12 小时」不影响内存，而「活跃序列数」影响？因为 ingester 内存占用的大头是每个序列的 head chunk（还没落盘的那段样本），这个开销与时间窗口无关，只与「这段时间内出现过多少个不同序列」成正比。所以按时间调参没用，必须按序列数设限——这也解释了为什么它和 RAM 直接挂钩：1M series ↔ 16GB、4M series ↔ 64GB，大致是每百万序列十几 GB 的量级。反过来说，一旦你把限制调低，超出部分的序列会写失败或落到别的 ingester，写入路径上的错误率就会上升，这就是为什么这些限额必须和「按利用率扩容」一起用。

### 最佳实践

首要的一条：给所有东西都配上告警，然后确保你能随用量一起扩。

更具体地说，以下是 Grafana Labs 实际在用的最佳实践：

**1. 在 memcached 里缓存最近两天的数据。**「我们注意到 99.9% 的查询实际上只查最近两天的数据，」他说。「超过 30 天的查询很少会去看更早的数据。所以我们希望一切都命中缓存，这样极快，同时也降低了 GCS 或 BigTable 这类远端系统的负载。」他们还配了一条告警，根据时间序列和生成的 chunk 数量来确保 memcached 足够。

**2. 为活跃序列过多、写入过多、内存过高创建呼人告警。**

**3. 为一切建立 SLO、SLA 和 SLI。**「我们有 6 小时错误预算、1 小时错误预算和 1 天错误预算，而且我们的 SLO 是公开的：99.9% 的查询应该快于 2.5 秒且成功，99.9% 的写入应该成功、且耗时不慢于 1 秒，」他说。而且有基于 SLO 的告警：写路径上出了问题，on-call 的人就会收到告警，可以去 writes dashboard 开始排查。这些 Cortex dashboard、告警、recording rule 和 yaml 的 Jsonnet 都在[这里](https://github.com/grafana/cortex-jsonnet)。

### 别忘了用它

Grafana Labs 最近遇到一次 etcd 故障，两个小时无法接受写入。「有意思的是，我们确实有这块很好的 dashboard，它连着 gateway、连着 distributor、连着 etcd，」Veeramachaneni 说。「我们最近才加上 etcd，但忘了在 dashboard 里加这块面板，所以写入失败的时候，我们完全不知道为什么失败。不过这正是为什么要做 postmortem——好把错误修掉。现在那块面板有了。」

## 读路径

读路径更有挑战，因为组件更多，查询的大小也千差万别。「有时候有人发来一个查询，要查 50 天数据里的 100 万条时间序列，那注定很慢，你不希望为它被呼，」他说。「另一方面，如果有人发来一个只看 5 天里一条时间序列的简单查询，而这花了 10 秒，你希望为它被呼。」

对于「按查询大小和延迟来分页告警」并没有一个好办法，所以在 Grafana Labs，他们对一切都告警。「结果是我们的速度足够快，所以很少被呼，」他补充说。

### Reads dashboard

reads dashboard 和 writes dashboard 的工作方式一样。

调试查询、尤其是对延迟敏感的查询时，Grafana Labs 团队[用 Jaeger 做分布式追踪](https://grafana.com/blog/2019/09/09/how-grafana-labs-is-running-jaeger-at-scale-with-prometheus-and-envoy/?pg=kubecon-recap-configuring-cortex-for-maximum-performance-at-scale&plcmt=in-text)。要把 Jaeger 配置进 Cortex，可以用上面那份 Jsonnet，或者干脆加上这几个环境变量（原文此处是一张幻灯片截图，列出要补的变量）：

### Demo

随后 Veeramachaneni 现场演示了一次故障——一个巨大查询跑了足足一分半。在实践中，单个查询并不会让他被呼；只有当查询持续变慢、错误预算被耗尽时，才会发出呼叫。

演示录像见原文内嵌的演讲视频。

## 限制一切

Cortex 是多租户系统，Grafana Labs 为美国客户跑一个大集群、为欧洲客户跑一个大集群。「理念是：一个客户不应该把其他所有人 DDoS 掉，」Veeramachaneni 说。「只要确保你把一切都限制住。」

一些例子：

**1. 租户的默认限额保持很低，一旦打满就告警。**「你要确保他们不会一查就是 30 天里的 1 亿条或 500 万条时间序列，」他说。「你要确保他们不会把所有 querier 都 OOM 掉，让所有人都用不了。」

**2. 限制每个 distributor 能处理的每秒样本数、每个 ingester 每个用户应承载的序列数，以及每个 metric 的序列数。**

**3. 客户打满默认限额时，要能按需提高限额。**「Cortex 支持按用户覆盖限额，我们在这个基础上用 jsonnet 做模板，因为用户有几百个，不可能一个个手工设，」他说。Grafana Labs 用 override 变量（small、medium、large 等）加一个开源的配置管理方案。「会有一个 config map 被更新，Cortex 从里面读取，」他说。「你能看到我们运维人员管理这些复杂性有多容易。」

**4. 确保 querier 上的限制和 query frontend 上的限制不一样。**面对一个 30 天的请求，query frontend 会把它拆成 30 个一天的请求并行执行，这样查询快得多。「在 querier 里你把最大查询长度设成 7 天，在 query frontend 里设成 500 天，这是合理的，因为 query frontend 会允许你查一整年的数据，」他说。「它会拆成更小的片段，发给 querier。但在 querier 里，如果是 30 天或 90 天，你不想把 querier OOM 掉，所以它只能往回看 7 天。」

**5. 给查询加基数上限。**「有时候有人发来 500 万条时间序列，想一次全查回来，这会把你的 querier OOM 掉，」他说。

**6. 既查 ingester 也查 store，然后在 querier 里把两边的结果合并。**「我们有几百 QPS，早先每一个查询都会打到 ingester，」他说。「ingester 给查询层增加了大量延迟。于是我们想明白，很多查询并不需要看 ingester，因为 ingester 只有最近的数据，而这些查询按 dashboard 来看都很旧。我们的 chunk 是 6 小时的，所以我们把边界设成 12 小时留点余量。这样任何超过 12 小时的查询都不会打到 ingester。」

**7. 大量使用索引缓存。**曾经有个问题：如果同一个查询在 15 分钟内被重复执行，它会命中索引缓存；但如果超过 15 分钟再执行，就不命中了，因为索引可能已经变化。团队又加了一个 flag，声明任何超过 36 小时的索引都是「过期索引」，于是它被永久缓存。这让查询快了很多。

下图是这条读路径上的分流与合并：

![Cortex 读路径的分流：query frontend 把长区间拆成短区间下发，querier 只对最近 12 小时打 ingester、更早的部分读 store，再把两侧结果在 querier 里合并。](/images/posts/grafana/308-kubecon-recap-configuring-cortex-for-maximum-performance-at-scale/02-read-path.svg)

> 💡 **译注**：第 4 条与第 6 条其实是同一个思路的两种用法——把「一次大查询」变成「多次小查询」，并把「不该查的地方」排除在路径之外。query frontend 拆区间是为了并行，12 小时边界是为了别去打只有最近数据的 ingester；两者都以「上游知道下游有什么」为前提，配置错了不会报错，只会慢或者 OOM。第 7 条则暴露了缓存 TTL 的经典困境：TTL 太短，旧索引反复穿透回源；TTL 太长，索引一更新就读到过期数据。Grafana Labs 的解法是引入「索引是否还可能变化」这个判据——超过 36 小时的索引视为不再变化，于是可以永久缓存，既避开穿透也不担心读到脏数据。

## 演讲小结

简而言之：把 dashboard 和告警建起来，用上 mixin。随用量扩容。把 Jaeger 装上。然后限制一切。「在 Grafana Labs，我们做每周轮值的 on-call，」Veeramachaneni 说。「轮值期间，我一半的工作是清理配置，同时盯着这些警告类告警，确保它们不再触发。」

正如他在演讲开头说的，驯服这个庞然大物已经变得容易了。「在转向 SLO 告警之前，我们会为任何随机的事情被呼——或者每当有人打开一块巨大的 dashboard，你就被呼，」他说。「但现在只有 99.9% 的请求慢于 2.5 秒时我才会被呼，而有了这些缓存，这种情况已经极其罕见。」

---

## 总结

- **Cortex 的复杂度在配置面，不在代码面**：500 个 flag 决定了「能调」与「调对」之间隔着观测能力；先用 RED dashboard 定位是哪一段坏，再去动对应的那几个 flag，比通读文档有效。
- **限额必须成组设置，单独调一个会转移故障**：ingester 的活跃序列上限、distributor 的每秒样本数、租户默认限额、querier 的查询长度与基数上限彼此咬合，只放宽一个往往只是把 OOM 从 ingester 挪到 querier。
- **querier 与 query frontend 的查询长度上限必须不同**：frontend 负责把长区间拆短（可以到 500 天），querier 只负责执行短区间（7 天），否则并行拆分的收益会被单个 querier 的 OOM 吃掉。
- **「缓存最近两天」是收益最高的一条**：99.9% 的查询只落在两天内，命中 memcached 既省延迟又省对象存储；但这条结论依赖业务查询分布，换成写多读少或回溯型负载就不成立。
- **告警要按 SLO 而不是按「一切」来设计**：转向 SLO 告警之前，会为任何随机抖动被呼；转向之后，只有错误预算真的在快速燃烧才会呼人，on-call 的一半工作也从救火变成了清理配置。
- 一句话：Cortex 扩展的前提不是加机器，而是先把写入量、序列数和查询长度这三类上限设对——设对了，它确实「很容易驯服」。

# 如何用 Jaeger tracing 在限制 Scylla 后端写入量的同时最大化 span 摄入

> 原文标题：How to maximize span ingestion while limiting writes per second to a Scylla backend with Jaeger tracing
> 原文链接：https://grafana.com/blog/how-to-maximize-span-ingestion-while-limiting-writes-per-second-to-a-scylla-backend-with-jaeger-tracing/
> 发布日期：2020-07-31

---

## 核心要点

- Grafana Labs 在 GKE 上用 Scylla 3.1.1 的默认配置跑了约 20 核、约 95 GB 内存，拿到约 175k 写入/秒（复制之后），峰值见过约 250k 写入/秒。
- 同期 Jaeger 侧的 span 摄入只有约 8k spans/秒——两者的差距来自 Jaeger 每条 span 会放大成多条索引写入。
- 每条 span 固定写出 5 类索引行：service name、service+operation、traces 索引各 1 行，duration 索引 2 行，再加上 N 条 tag 索引行和 2 倍复制因子。
- tag 索引是最大头：Grafana Labs 上它独占约 40k 写入/秒；`index.logs: false` 加 `tag-blacklist` 把 tag 索引从约 85k 降到约 40k，后端总写入下降约 33%。
- 想继续压写入，可以用 Jaeger 的 remote sampler 在中心化位置统一调采样率，或对单个 span 打开 firehose 模式（跳过 tag、log、duration 索引）。
- firehose 只适合「量极大但不需要全量可检索」的场景，代价是这些 span 无法按 tag/log/duration 搜索。

## 导读

这篇文章在回答一个容量问题：Jaeger 的 Scylla 后端每秒扛住了 17.5 万次写入，可摄入的 span 只有 8 千条每秒，中间差了二十倍——这个放大倍数是怎么来的、又怎么压下去？作者的思路很工程化：先读 Jaeger 写入索引的源码，把每条 span 到底产生哪些行逐个列清，再用索引开关把最大那块（tag 索引）砍掉三分之一。读完之后，你能自己估算部署的写入放大系数，知道哪几个 flag 值得先动、动了会失去什么检索能力，以及什么时候该改用采样而不是索引裁剪。

---

Jaeger 主要支持两种后端：Cassandra 和 Elasticsearch。在 Grafana Labs，我们用的是 [Scylla](https://www.scylladb.com/)，一个开源的、兼容 Cassandra 的后端。这篇文章里我们会看看我们如何在大规模上运行 Scylla，并分享一些在摄入更多 span 的同时降低负载的技巧。我们也会公开一些关于 Jaeger 负载与 Scylla 后端性能的内部指标。

特别感谢 Scylla 团队花时间和我们讨论性能与配置！

## Scylla 性能

即使是在未优化的配置下，Scylla 的表现也相当出色。Scylla 提示过[在 Docker 里运行](https://www.scylladb.com/2018/08/09/cost-containerization-scylla/)会有性能损失，也说明了如何在 [GKE 上最好地缓解](https://github.com/scylladb/scylla-operator/blob/master/docs/gke.md)这一点。尽管我们并没有尝试这些高级调优，我们对 Scylla 的性能依然很满意。

在 Grafana Labs，我们把 [Scylla 镜像](https://hub.docker.com/r/scylladb/scylla/)以默认配置部署到了 GKE，在约 20 个核、约 95 GB 内存的规模下，仍然拿到了约 175k 写入/秒（复制之后）。如果你刚开始在 Kubernetes 里用 Scylla，可以看看 [Scylla operator](https://github.com/scylladb/scylla-operator)。

## 后端负载

所以 Scylla 扛着约 175k 写入/秒，但如果我们看 Jaeger 的指标，我们只摄入了约 8k spans/秒。这些写入都是从哪来的？在 Jaeger 里，对 Scylla 的写入/秒是 span 数/秒的直接乘数。我们来查一下这些写入的来源。

Jaeger 是开源的！[schema](https://github.com/jaegertracing/jaeger/blob/master/plugin/storage/cassandra/schema/v003.cql.tmpl) 和[真正写索引的代码](https://github.com/jaegertracing/jaeger/blob/9529beec11a44bcb020d06fe3153de01d7115e55/plugin/storage/cassandra/spanstore/writer.go#L175-L212)都很容易审阅。通过读代码，我们可以看到 Jaeger 是如何用一个键值后端来支持按 service、operation、duration 和 tag 搜索的。每摄入一条 span，会插入以下这些行：

- 1 行 service name 索引
- 1 行 service/operation name 索引
- 1 行 traces 索引
- 2 行 duration 索引

  - 一个按 service name 搜索，另一个同时按 service 和 operation name 搜索。
- N 行，对应这条 span 上的每一个 tag

  - N 是你环境里每条 span 的平均 tag 数。请记住，所有 tag、process tag，以及每个 log 的每一个 tag 默认都会被索引。例如，下面这条 span 会产生 12 次 tag 索引写入：

- 2 倍，用于复制因子

  - 默认情况下，[schema 创建脚本](https://github.com/jaegertracing/jaeger/blob/master/plugin/storage/cassandra/schema/create.sh)使用 2 倍复制因子，但这个值可以在创建时配置。

下图把「一条 span」到「多行索引写入」的放大关系画出来：

{{< figure src="/images/posts/grafana/466-how-to-maximize-span-ingestion-while-limiting-writes-per-second-to-a-scylla-backend-with-jaeger-tracing/01-write-amplification.svg" caption="一条 span 写入 Jaeger + Scylla 的放大路径：固定 5 条索引行（service、service/operation、trace、2 条 duration）加上 N 条 tag 索引行，整体再乘 2 倍复制因子。" >}}

每个人的分布都会略有不同（取决于你每条 span 的平均 tag 数），但在 Grafana Labs，我们大部分写入毫不意外地来自 tag 索引：40k/秒。上面的分析被证明是准确的：我们写到 service name、service operation、trace 索引的约 8k/秒，写到 duration 索引的约 16k/秒。

## 降低负载、提升 span 数

最显然的降负载方式是[调整采样率](https://www.jaegertracing.io/docs/1.18/sampling/)。在 Grafana Labs，我们强烈推荐使用 Jaeger 的 remote sampler，它允许运维人员从一个中心位置控制所有应用的采样率。在规模较大、有多个 Jaeger 后端使用方的安装里，这是必需的——因为它让运维人员可以降低那些产生过多 span 的进程的采样率。

### 索引相关开关

不过，减少 span 也会限制我们对应用的观察能力；很自然地，我们想摄入尽可能多的 span/秒。幸运的是，Jaeger 提供了一些可配置项，让我们能控制每秒写入的 tag 数量。这可以帮助我们削减写往 Scylla 的最大一块。

```
--cassandra.index.logs
  Controls log field indexing. Set to false to disable. (default true)
--cassandra.index.process-tags
  Controls process tag indexing. Set to false to disable. (default true)
--cassandra.index.tag-blacklist string
  The comma-separated list of span tags to blacklist from being indexed. All
  other tags will be indexed. Mutually exclusive with the whitelist option.
--cassandra.index.tag-whitelist string
  The comma-separated list of span tags to whitelist for being indexed. All
  other tags will not be indexed. Mutually exclusive with the blacklist option.
--cassandra.index.tags
  Controls tag indexing. Set to false to disable. (default true)
```

这是我们的配置，但你应该根据自己的需求来裁剪：

```yaml
index:
  tag-blacklist: client-uuid,span.kind,component,internal.span.format,ip,jaeger.version,sampler.type,sampler.param,http.method
  logs: false
```

加上上面的配置后，我们写往后端的写入总量下降了约 33%。我们的 tag 索引写入/秒从约 85k 降到约 40k。

> 💡 **译注**：为什么这里的 blacklist 里大多是固定值的 tag？因为 Jaeger 的 tag 索引是「tag key + tag value」→ span 的反向索引，写入行数只和「有多少个 tag」有关，跟这个 tag 的取值是否有区分度毫无关系。像 `span.kind`、`component`、`jaeger.version`、`sampler.type` 这类字段，取值集合很小、几乎每台机器都一样，按它们检索的结果集大到你根本不会去用，但它们每条 span 都要占一次索引写。把它们拉黑，等于用「检索能力的近乎无损」换掉三分之一的写入量——这是性价比最高的一次裁剪。反过来，`client-uuid` 这类高基数字段虽然被拉黑，但要小心：它原本可能是你定位单次请求的唯一手段，拉黑后只能靠 traceID 反查。

### Firehose 模式

Jaeger 里还有另一个减少索引写入/秒的选项：我们可以把一条 span 标记为处于「firehose」模式。这是一种指明「某个应用或某条 span 需要更少索引」的方式。firehose span 会跳过 tag、log 和 duration 索引。当某个团队想产生海量 span、但并不需要全部索引时，这会很有用。

下面是一个用 OpenTracing + Jaeger Go bindings 的例子：

```go
span := tracer.StartSpan("blerg")

jaegerSpan, ok := span.(*jaeger.Span)
if ok {
  jaeger.EnableFirehose(jaegerSpan)
}
```

> 💡 **译注**：firehose 这个名字来自「消防水管」——水流量极大，但你不需要把每一滴都装瓶保存。它适合的是「只需要看这条 span 存在、耗时多久、属于哪条 trace」的场景，比如高频的内部循环调用。注意它跳过的是**索引**而不是**写入本身**：span 本体仍然落库，所以按 service/operation 仍然能查到，只是查不了它的 tag、log 和 duration 区间。这也是它比直接关掉 `--cassandra.index.tags` 更细颗粒度的原因——后者是全局一刀切。

## 收尾

总的来说，我们对 Scylla 在 Grafana Labs 的性能和稳定性很满意。用 Scylla 3.1.1，我们搭起一个集群然后好几个月没管它——这期间它一般扛着 175k 写入/秒，甚至达到过约 250k 写入/秒。如果做了[正确的配置](https://github.com/scylladb/scylla-operator/blob/master/docs/gke.md)，我们还会看到更好的性能。

如果你想更深入了解用 Jaeger、Loki 和 Grafana 做分布式追踪，可以参加我 8 月 6 日的网络研讨会「Introduction to distributed tracing」。可以[在这里注册](/go/introduction-to-distributed-tracing/?pg=blog&plcmt=body-txt&cta=jaeger-scylla-blog)，观看直播或获取录播链接。

最后一点：一定要利用 Jaeger 的配置选项来减少写往后端的写入量，这样你就能摄入更多 span，更好地服务你的开发者！

---

## 总结

- **先算放大系数，再谈扩容**：写入/秒 ≈ span/秒 ×（5 + N）× 复制因子。8k spans/秒对上 175k 写入/秒，说明这个环境里 N 大致在 6 到 8 之间——换环境就得重新估。
- **tag 索引是第一优先级的裁剪对象**：`index.logs: false` 加 `tag-blacklist` 直接砍掉约 33% 的总写入，而且几乎不损失有用的检索路径；先做这一步，再考虑采样率。
- **采样与索引裁剪解决的不是同一个问题**：采样减少的是「进来的 span 数」，会直接损失可见性；索引裁剪减少的是「每条 span 的开销」，保留全部 span 但牺牲部分检索维度。两者可以叠加。
- **firehose 是细粒度的逃生舱**：它按 span 粒度跳过 tag/log/duration 索引，适合噪音大的高频调用；但它不能替代 blacklist——你不能指望业务代码主动标记所有该标记的 span。
- **默认配置的性能已经够用，但别把它当上限**：在 GKE 上用默认 Scylla 镜像、未做 Docker/GKE 专用调优就拿到 175k 写入/秒，说明瓶颈更可能在 Jaeger 的索引策略而不是 Scylla；按官方 GKE 指南调优还有余量。
- 一句话：Jaeger 的容量问题，一半在采样，一半在你索引了什么。

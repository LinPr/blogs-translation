# 发布 Grafana Tempo：一个可大规模扩展的分布式追踪系统

> 原文标题：Announcing Grafana Tempo, a massively scalable distributed tracing system
> 原文链接：https://grafana.com/blog/announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system/
> 发布日期：2020-10-28

---

## 核心要点

- Tempo 是一个「按 trace id 查找」的存储，**唯一依赖是对象存储**（GCS / S3），不需要 Elasticsearch 或 Cassandra 集群。
- Grafana Labs 已把生产、预发、开发环境整条读路径全量写入 Tempo，保留 14 天，持续摄入约 **17 万 spans/秒**。
- 它的设计前提是**不索引 trace 内容**：trace 靠日志行里的 trace id 与指标上的 exemplar 被发现，从而避免为 traces、logs、metrics 各付一次索引成本。
- Loki 等日志数据源可以配置为从日志行里的 trace id 生成链接，于是 path、状态码、延迟、用户、IP 都成了检索 trace 的维度。
- 开源 exemplar 落地后，Grafana 图上能直接标出「exemplify 了当前查询模式」的那条 trace。
- Grafana Agent 用一致的元数据装饰 traces / logs / metrics，把链路补成双向：从 trace 还能跳回日志。

## 导读

这篇文章回答的是「为什么 Grafana Labs 要再造一个追踪后端，而不是接着用 Elasticsearch / Cassandra」。结论是一个很窄但很硬的需求：工程师真正想要的是「把这**一条** trace 找出来」，而不是在 trace 全文里做搜索——既然如此，为什么还要为 traces、logs、metrics 各建一份索引？Tempo 因此只做 trace id 查找，把发现 trace 的入口交给日志行里的 trace id 和指标上的 exemplar。读完你会理解这个取舍换来了什么（成本、规模）、放弃了什么（没有内容索引，就必须先有日志或指标线索），以及 Grafana 里三跳排障链路是怎么连起来的。

---

Grafana Labs 很自豪地宣布一个易运维、可大规模扩展、成本可控的分布式追踪系统：[Tempo](https://grafana.com/oss/tempo/?pg=announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system&plcmt=in-text)。Tempo 被设计成一个健壮的 trace id 查找存储，它唯一的依赖是对象存储（GCS / S3）。

来 Grafana [Slack](https://slack.grafana.com/?pg=announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system&plcmt=in-text) 的 #tempo 频道，或者 [tempo-users Google 群组](https://groups.google.com/forum/#!forum/tempo-users)，今天就可以参与进来！

## 为什么要重做一个？

在 Grafana Labs，我们一直对自家那个经过降采样的分布式追踪系统感到不满。找到一条「样本 trace」通常不难，但我们的工程师发现，自己一次又一次地想找的是**某一条特定的 trace**。

我们希望追踪系统总能回答这类问题：「**这个**客户的查询为什么慢？」「那个偶发 bug 又出现了，我能看到**确切**的那条 trace 吗？」我们发现自己想要 100% 采样，但又不想去管理为此必需的 Elasticsearch 或 Cassandra 集群。

另外我们还发现，追踪后端其实不需要为 trace 建索引。我们可以通过[日志](#从日志链到-trace)和 [exemplar](#从指标链到-trace)发现 trace。为什么要同时为 traces、logs 和 metrics 三份数据付索引的钱？我们需要的只是一台精简的「按 id 取 trace」的存储机器。于是我们做了 Tempo。

Tempo 目前正在摄入、存储并保留我们生产、预发、开发环境整条读路径的数据，保留期 14 天。它全天候持续消费约 17 万 spans/秒，攒批之后存进 GCS。

![Tempo 的写入路径：span 从任意开源追踪协议进来，攒批成 block 落到对象存储；因为不做倒排索引，整条链路上唯一需要长期维护的依赖就是 GCS/S3。](/images/posts/grafana/531-announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system/01-write-path.svg)

> 💡 **译注**：为什么「不索引」值得单独拿出来讲？在 Elasticsearch 里，一条 trace 的每个 tag 都会进倒排索引；100% 采样意味着索引体积与写入放大跟着 span 数线性上涨，这也是很多团队最终退回 1% 降采样的真实原因——不是不想留全量，是索引付不起。Tempo 把查询模型收窄成「你知道 trace id，我来取」之后，存储退化成对象存储上的 block，成本跟着压缩后的 span 体积走。代价同样明确：**没有 trace id 就查不到**，所以必须先有日志或指标给出那一条 id，这也是文章后半段三种「Linking」存在的理由。

## 与 Grafana 的集成

### 从日志链到 trace

[Loki](https://grafana.com/docs/grafana/latest/datasources/loki/?pg=announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system&plcmt=in-text#derived-fields) 和其他日志数据源可以被配置成：从日志行里的 trace id 生成链接。何必被现有追踪后端的搜索能力限制住？用日志，你可以按 path、状态码、延迟、用户、ip，或者任何能塞进同一行的字段来搜。

比如这样一行日志：

```
path=/api/v1/users status=500 latency=25ms traceid=598083459f85afab userid=4928
```

这些字段现在都成了 Tempo 里 trace id 的可检索索引。你已经在日志系统上投入了时间和金钱，那就顺带用它来找 trace！

![Grafana 的日志详情：Parsed Fields 里识别出 TraceID，旁边就是跳转到 Tempo 的链接](https://a-us.storyblok.com/f/1022730/79c5c2581d/tempo1.png)

### 从指标链到 trace

终于来了！开源 exemplar 支持已经就绪！现在 trace 可以直接从指标里被发现。

![Grafana 图上的 exemplar：悬停展开能看到 traceID，直接从 p99 曲线的那个点跳到对应 trace](https://a-us.storyblok.com/f/1022730/7e4e9b15cc/tempo2.png)

日志让你按记录下来的字段找到确切的那条 trace；exemplar 则让你找到「exemplify 了某个模式」的 trace。你可以把基于指标查询的 trace 链接直接嵌进 Grafana 的图里。用 [Prometheus](https://grafana.com/oss/prometheus/?pg=announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system&plcmt=in-text) 查询调出 p99、500 错误码、特定 endpoint，你所有的 trace 就都成了「你正在看的这个模式」的相关样本。

> 💡 **译注**：日志与 exemplar 的分工，可以按「你手上有什么线索」来记。日志是**已知异常现象**的检索：你已经从日志里看到那条 500，需要 trace 来解释为什么。exemplar 是**已知异常形状**的检索：你只看到 p99 翘起来，但不知道是哪一次请求，于是从采样点上挂的 trace id 反查现场。前者依赖日志里恰好带着 trace id，后者则有前提——指标本身得带 exemplar（典型是 histogram 指标，且抓取链路上的 Prometheus 与 exporter 支持），否则图上根本没有可点的点。

### 从 trace 链到其他一切！

用 exemplar 和日志做发现，用 Tempo 做……嗯……不用担心账单的存储。再往前走一步：给可观测性数据加更多互链方式如何？从 trace 跳回日志怎么样？[Grafana Agent](https://github.com/grafana/agent) 让我们能用一致的元数据去装饰 traces、logs 和 metrics，从而建立过去不可能有的关联。

从 exemplar 跳到一条 trace 之后，运维同学现在可以直接去看那个出问题的服务的日志了！

![Grafana Explore 分屏：左边 trace 里出错的 span，右边 Loki 中对应时间点的错误日志，红色箭头标出关联](https://a-us.storyblok.com/f/1022730/9444a3e2c9/tempo3.png)

trace 立刻指出请求路径里是哪个环节出的错，日志则帮你判断为什么错。

![三跳排障链路：指标尖峰给出 exemplar，exemplar 给出 trace id，Tempo 按 id 取出整条 trace，再由 Grafana Agent 写入的一致元数据跳回该服务的日志。](/images/posts/grafana/531-announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system/02-discovery.svg)

## 开始用吧

如果你想在只花现有系统零头的成本下，摄入并存储更多 trace……如果你准备用日志和 exemplar 大幅提升分布式追踪后端的检索灵活度……如果你已经开始垂涎那些把指标、日志、trace 无缝连起来的 Grafana 集成……那么也许是时候换一个新后端，让运维同学继续 maintain……Tempo 吧。

来 Grafana Slack 的 #tempo 频道，或者 tempo-users Google 群组；也可以点播我们的 [ObservabilityCon 场次「Tracing made simple with Grafana」](https://grafana.com/go/observabilitycon/2020/tracing-made-simple-with-grafana/?pg=blog&plcmt=body-txt)，深入了解 Tempo！你可以在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system&plcmt=in-text) 上免费获得 Tempo 的 open-beta 使用权。我们新推出了覆盖各种场景的免费与付费 Grafana Cloud 套餐——[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

---

## 总结

- **Tempo 的定位是「trace id 取回」，不是「trace 搜索」**：它放弃内容索引，换来对象存储级别的成本与可运维性。
- **发现 trace 的责任被前移到日志与指标**：日志行里的 trace id 负责精确检索，exemplar 负责从聚合异常回到具体请求；两者缺一，Tempo 就会变成一个「知道 id 才能用」的黑盒。
- **规模是公开的**：17 万 spans/秒、14 天保留、全量读路径、只落 GCS，这是当时官方给出的生产数字，也是判断成本模型是否适配自己的依据。
- **三跳链路的最后一跳靠元数据**：trace → logs 依赖 Grafana Agent 给三种信号打上一致的 label，否则时间对得上也关联不起来。
- **别指望它替代全文检索型追踪后端**：如果你需要「按 tag 搜所有 trace」这类能力，Tempo 不是替代品，它是把这类需求推给日志系统去承担。
- 一句话：Tempo 把「存全量 trace」从买不起的索引，变成了付得起的对象存储。

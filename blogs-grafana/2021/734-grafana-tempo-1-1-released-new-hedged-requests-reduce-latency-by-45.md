# Grafana Tempo 1.1 发布：新的对冲请求把延迟降低 45%

> 原文标题：Grafana Tempo 1.1 released: New hedged requests reduce latency by 45%
> 原文链接：https://grafana.com/blog/grafana-tempo-1-1-released-new-hedged-requests-reduce-latency-by-45/
> 发布日期：2021-08-28

---

## 核心要点

- Tempo 1.1 没有破坏性变更，新增 hedged requests（对冲请求）：请求超过可配置阈值就再发一份，阈值设成后端 p99 时只复制最慢的 1% 请求。
- 实测 p99 从约 4.5s 降到 2.5s，改善 45%，代价是多出少量重复的后端读取。
- 新增 tenant index：只有少数 compactor 负责轮询后端并维护块列表，其他组件直接拉取预构建索引，后端查询量减少约 60%。
- 新增缓存参数，可以按需选择缓存哪些块的哪些元素；此前所有 bloom filter 一律缓存，大规模部署下非常吃缓存空间。
- 修复两个 bug：querier 启动后立刻返回 404（改为必须先完成一轮轮询才算启动完成）；memberlist 下不健康的 ring 成员有时卡住。
- 弃用 v0 与 v1 块格式，1.2 将彻底移除；0.7.0 及以后的版本已经在用 v2 块，无需处理。

## 导读

这篇是 Tempo 1.1 的发布说明，回答的是「升到 1.1 之后，跑大流量 Tempo 集群的人能拿到什么」。作者没有停在功能清单上，而是直接给数字：对冲请求把 p99 从 4.5s 拉到 2.5s，tenant index 把后端查询量砍掉约 60%。读完你会知道这三项改动的机制与代价分别在哪，以及 v0/v1 块格式的弃用时间线该怎么安排升级。

---

Grafana Tempo 1.1 已经发布，正如主版本号所暗示的，没有任何破坏性变更。如果你愿意，可以看看[发布说明](https://github.com/grafana/tempo/releases/tag/v1.1.0)。但如果你觉得发布说明有时不太好读，别担心，所有亮点都在下面。

## 功能

文档里详述了不少功能和增强，但如果你运行的是高流量的 Tempo 集群，下面这几项值得重点关注。

### 对冲请求

首先是[对冲请求（hedged requests）](https://github.com/grafana/tempo/pull/750)：当发往后端的请求超过一个可配置阈值时，允许你再发一次。如果把这个阈值设为你后端的 p99，那么 Tempo 会重试所有后端请求中最慢的那 1%。这对 Tempo 的整体长尾有非常惊人的影响：

![对冲请求前后 Tempo 查询延迟的长尾对比：p99 从约 4.5s 降至 2.5s](https://a-us.storyblok.com/f/1022730/7635185a09/tempo11_hedged_requests.png)

如图所示，p99 从约 4.5s 降到 2.5s，性能提升 45%。

下图示意一次对冲请求的时序：

![对冲请求：同一个后端读取请求在超过阈值后复制出第二份，先返回的那份结果被采用，另一份取消。](/images/posts/grafana/734-grafana-tempo-1-1-released-new-hedged-requests-reduce-latency-by-45/01-hedged-requests.svg)

> 💡 **译注**：为什么要「复制请求」而不是「加大超时后重试」？因为长尾的成因常常是单次请求恰好落在某个慢盘或 GC 停顿上，等待并不能让它变快。对冲的做法是把「等待」换成「并行下注」：只要副本里有一个先到，尾延迟就被截断了。代价是阈值设得越低，额外发出的请求越多——所以阈值必须跟着后端 p99 这类统计分位数走，而不是拍脑袋定一个固定毫秒数。

### tenant index

其次是 [tenant index](https://github.com/grafana/tempo/pull/834)，它既能提升性能，也能降低 Tempo 的总拥有成本（TCO）。以前所有 querier 和 compactor 都要定期轮询后端，以维护一份最新的后端块列表。现在只有少数几个 compactor 负责这件事，其余组件直接拉取预构建好的索引。

![tenant index 上线后每秒对 GCS 的 GET 请求数明显下降](https://a-us.storyblok.com/f/1022730/4b261b5122/tempo11_tenant_index.png)

*每秒对 GCS 的 GET 请求数*

发往后端的查询减少了约 60%，成本节省相当可观。

![tenant index 把「后端有哪些块」这件事从每个组件各算一遍，改成少数 compactor 算一次、其余组件共享。](/images/posts/grafana/734-grafana-tempo-1-1-released-new-hedged-requests-reduce-latency-by-45/02-tenant-index.svg)

> 💡 **译注**：这说明的其实是一个通用的成本规律：轮询型元数据在组件数量上是乘法关系。N 个组件 × M 次轮询 = N×M 次对象存储 GET，而对象存储按请求计费。把轮询收敛到少数写者、让读者去拉成品，乘数就变成了加数——这也是为什么这类改动往往「性能」和「账单」一起改善。

### 缓存参数

最后，新增了[缓存参数](https://github.com/grafana/tempo/pull/805)，让你能更精细地控制缓存块的哪些元素、以及缓存哪些块。以前所有 bloom filter 都会被缓存，对规模较大的安装来说，这可能需要占用令人望而生畏的缓存空间。我们打算继续在这里补充功能，帮助运维人员更精确地控制所需的缓存空间。

## Bug 修复

你可能会惊讶地发现 Tempo 确实有 bug，而在 1.1 里我们很高兴至少少了两个！

首先，querier 在[启动后立刻返回 404](https://github.com/grafana/tempo/issues/825)。原因是 querier 会在完成一整轮轮询之前就连接到 query-frontend。修复方式是要求必须完成一轮轮询才能结束启动流程。

另外，如果你在用 memberlist，[不健康的 ring 成员有时会卡住](https://github.com/grafana/tempo/issues/142)。这个问题已经存在一段时间了，终于修掉的感觉真好。此外 memberlist 本身也做了改进，并加入新的默认值，以提升 ring 的可靠性、降低 CPU 和内存开销。感谢 [Peter Štibraný](https://grafana.com/author/peter_stibrany/?pg=grafana-tempo-1-1-released-new-hedged-requests-reduce-latency-by-45&plcmt=in-text) 在 Cortex 中修复了这些问题！

## 弃用！

是时候和某些旧的块格式说再见了。在 1.1 中我们弃用 v0 和 v1 块，支持将在 1.2 中彻底移除。如果你用的是 Tempo 0.7.0 或更高版本，那你已经在用 v2 块，什么都不用担心。

不过，如果你还在 0.6.0 或更早的版本，请参考[发布说明](https://github.com/grafana/tempo/releases/tag/v1.1.0)了解如何推进。提示：如果你现在就直接升到 1.1，那么 1.2 发布时你也不会有问题。

> 💡 **译注**：这句话把升级路径压成了一条：必须先到 1.1。因为 1.1 是「弃用」而不是「移除」——它仍然认得 v0/v1 块，而 1.2 会彻底移除支持。所以还停在 0.6 及更早版本的人不能跳过 1.1 直接等 1.2，那样就没有能读取旧块的版本做跳板了。

## 下一步

Tempo 的发布节奏大致是每两个月一次。到目前为止这个节奏很适合项目，我认为可以继续保持。我没法说清 Tempo 1.2 里会有什么，但原生搜索的第一阶段（针对近期 trace）将会合并进来，敬请期待！

如果你对更多 Tempo 消息或搜索进展感兴趣，欢迎加入公开的 Grafana Slack 频道 #tempo、[在论坛提问](https://community.grafana.com/c/grafana-tempo/40?pg=grafana-tempo-1-1-released-new-hedged-requests-reduce-latency-by-45&plcmt=in-text)、[在 Twitter 上联系我们](https://twitter.com/actually_chores)，或者参加我们的[月度社区电话会议](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit#)。到时候见！

*上手 [Tempo](https://grafana.com/oss/tempo/?pg=grafana-tempo-1-1-released-new-hedged-requests-reduce-latency-by-45&plcmt=in-text) 最简单的方式是 Grafana Cloud，我们的[免费额度现在包含 50GB trace](https://grafana.com/products/cloud/?pg=grafana-tempo-1-1-released-new-hedged-requests-reduce-latency-by-45&plcmt=in-text)，外加 50GB 日志和 10K 系列指标。你可以[在这里免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)。*

---

## 总结

- **对冲请求是这次升级最值得开的开关**：把阈值绑到后端 p99，p99 就从约 4.5s 降到 2.5s；阈值越低收益越大，但重复请求也越多，需要按后端容量权衡。
- **tenant index 同时改善性能和成本**：后端查询量降约 60%，主要收益来自把「每个组件各自轮询」收敛成「少数 compactor 构建、其余组件拉取」。
- **缓存参数解决的是规模问题**：以前无条件缓存所有 bloom filter，大集群下缓存空间会被撑爆；1.1 起可以按块、按元素选择。
- **升级边界**：v0/v1 块在 1.1 弃用、1.2 移除。跑 0.6.0 及更早版本的人必须先升到 1.1，让旧块在还有读取能力时完成迁移。
- **容易踩的坑**：querier 启动后立刻 404 的老 bug 在 1.1 之前一直存在，排查时别先去怀疑 query-frontend 配置；用 memberlist 的集群遇到 ring 成员卡死，也先确认版本。

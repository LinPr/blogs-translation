# Grafana Tempo 1.3 发布：后端数据存储搜索、compactor 自动摘除等新特性

> 原文标题：Grafana Tempo 1.3 released: backend datastore search, auto-forget compactors, and more!
> 原文链接：https://grafana.com/blog/grafana-tempo-1-3-released-backend-datastore-search-auto-forget-compactors-and-more/
> 发布日期：2022-01-26

---

## 核心要点

- Tempo 1.3 新增**后端数据存储搜索（backend datastore search）**，Grafana UI 与搜索近期 trace 时完全一致，该能力随后也会进入 Grafana Cloud Traces。
- 官方内部 Tempo 集群写入约 **180MB/s**，一次查询会扇出**上千个 serverless 作业**去扫 block；当前查几个参数要 **10–20 秒**，团队目标是把这耗时降低一个数量级。
- 慢的根因是后端格式：trace 被编组成 protobuf 打成巨型 block 存在对象存储里，适合按 ID 取单条 trace，不适合按标签扫描。
- compactor 在**连续两次心跳超时**后自动从一致性哈希环摘除，默认 **2 分钟**，可用 `compactor.ring.heartbeat_timeout` 调整。
- 超大 trace 的防护从「trace 退出内存即停止」改为「持续拒绝直到 head block 被切块（15–30 分钟）」；`overrides.max_bytes_per_trace` 默认 **50MB**。
- 三处破坏性变更：ingester 移除 `Push` gRPC 端点、OTel gRPC 默认端口 55680 → 4317、两个搜索配置项迁移到 `query_frontend.search` 之下。

## 导读

Grafana Tempo 1.3 是一次偏「补短板」的发布：终于能在后端对象存储里按标签搜 trace，而不是只能拿 trace ID 去取。代价也写得坦诚——内部 180MB/s 的写入量下，一次搜索像在跑批处理作业，10–20 秒才出结果，瓶颈明确指向 protobuf block 这一存储格式。文章还顺手修了两个运维痛点：compactor 死后赖在哈希环里不走，以及超大 trace 只在内存里被拦一次。读完你会知道这三项改动的实际边界，以及为什么作者在「下一步」里把重写后端格式排在第一位。

---

[Grafana Tempo 1.3](https://grafana.com/docs/tempo/latest/release-notes/v1-3/?pg=blog&plcmt=body-txt) 已经发布！我们很自豪地加上了搜索后端数据存储的能力。这个特性很快也会出现在 [Grafana Cloud Traces](https://grafana.com/products/cloud/features/?pg=blog&plcmt=body-txt) 中。

如果你想深挖细节，可以随时查看 [v1.3 changelog](https://github.com/grafana/tempo/releases/tag/v1.3.0)。如果那太厚重，本文会覆盖其中的重头戏。

你也可以在最近的网络研讨会「[Distributed tracing in Grafana: From Tempo OSS to Enterprise](https://grafana.com/go/webinar/distributed-tracing-with-grafana/?pg=blog&plcmt=body-txt)」里看到 Tempo 1.3 的实机演示，现已可点播观看。

## Grafana Tempo 1.3 的新特性

### 后端数据存储搜索

后端数据存储搜索在 Tempo 1.3 中已经可用！配置方式参见与 Grafana 集成的[文档](https://grafana.com/docs/tempo/latest/getting-started/tempo-in-grafana/?pg=grafana-tempo-1-3-released-backend-datastore-search-auto-forget-compactors-and-more&plcmt=in-text#tempo-search/)。Grafana UI 与搜索近期 trace 时完全一致。

![Tempo 1.3 的搜索界面：在 Grafana 里直接对后端存储中的 trace 做标签搜索](https://a-us.storyblok.com/f/1022730/6b058af9a7/grafana-tempo-explore.png)

在我们内部的 Tempo 集群里，目前摄入量约为 180MB/s。不幸的是，我们的搜索体验更像是批处理作业：只查几个参数，有时就要花 10–20 秒，这并不理想。我们决心把这个耗时降低一个数量级，让搜索像你在 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 这类项目里习惯的那样干脆利落。我们的约束来自后端格式。（期待后续 Tempo 版本带来改进！）

在内部，我们使用 serverless 技术，每次查询都会拉起成千上万个作业，由它们打开你的 block，逐条翻检下面的 trace 数据。如何在你的安装中为 Tempo 配置 [serverless 环境](https://grafana.com/docs/tempo/latest/operations/backend_search/?pg=blog&plcmt=body-txt)，请参见文档。在内部，我们确实会同时用到上千个 serverless 实例：

![搜索期间 serverless 实例数量的曲线](https://a-us.storyblok.com/f/1022730/c44862ec3e/grafana-tempo-serverless-instances.png)

*上图：搜索期间的 serverless 实例数量。*

下图示意一次搜索的扇出结构：

![query-frontend 把查询切成分片，每个 serverless 作业只负责打开并扫描属于自己的 block，结果再回到前端归并，因此作业数量随 block 数增长。](/images/posts/grafana/843-grafana-tempo-1-3-released-backend-datastore-search-auto-forget-compactors-and-more/01-backend-search.svg)

注意 serverless 并不是后端数据存储搜索的必需品；如果你的负载较小，查询本身可能就足以高效地完成任务。

> 💡 **译注**：为什么「后端格式」会成为搜索快不快的决定性因素？Tempo 存 trace 的方式是：把一个 trace 的所有 span 编组成 protobuf，再和一批 trace 一起打成一个大 block 放进对象存储。按 trace ID 查只需定位到 block 再解出目标 trace，一次 IO 就够；而按标签搜必须把整个 block 解开、逐条比对标签，成本随 block 体积线性上升——这正是文章反复强调「protobuf block 不适合搜索」的原因，也是它把重写后端格式列为下一步头号任务的理由。

### compactor 自动摘除

部分 Tempo 用户遇到过这样的问题：compactor 即使优雅退出，仍会以不健康状态[留在一致性哈希环里](https://github.com/grafana/tempo/issues/1081)。我们在 Grafana 内部没有复现过这个问题，因此诊断和修复都很困难。

在 Tempo 1.3 中，我们[更新了环的代码](https://github.com/grafana/tempo/pull/1178)，在连续两次心跳超时之后自动摘除 compactor。默认超时是两分钟，可通过下面的配置调整：

```
compactor:
  ring:
    heartbeat_timeout: 1m0s
```

这项改动应该能减轻那些受此问题困扰的用户的运维负担。

![compactor 靠心跳维持自己在环中的成员资格；连续两次超时即被摘除，等价于默认两分钟没有心跳就判死。](/images/posts/grafana/843-grafana-tempo-1-3-released-backend-datastore-search-auto-forget-compactors-and-more/02-ring-forget.svg)

> 💡 **译注**：为什么用「心跳超时」而不是「优雅退出时主动离开」？因为后者依赖进程在退出前把 leave 消息送达环，而 OOM、被 kill、网络分区、消息丢失都会让这一步落空，环里于是留下一个永远不会再干活的成员。用两次心跳超时判死是把决定权交给仍然活着的成员，属于典型的故障检测兜底——代价是摘除会慢一个超时周期（默认两分钟），这期间分给死成员的任务仍需靠重试兜住。

### 更好地防护超大 trace

接近甚至超过 100MB 的 trace 会在多个环节给 Tempo 制造麻烦：摄入、compaction、查询都要消耗极大内存来合并这种体量的数据，各个组件都会吃紧。

Tempo 通过下面的配置限制 trace 大小，默认 50MB：

```
overrides:
  max_bytes_per_trace: 50000
```

在 [Tempo 1.2](https://grafana.com/blog/2021/11/10/grafana-tempo-1.2-released-new-features-make-monitoring-traces-2x-more-efficient/?pg=blog&plcmt=body-txt) 及更早版本中，一旦 trace 从内存中掉落，我们就不再拦截它。这种情况通常出现在该 trace 有几秒钟没有收到新 span 之后。

在 Tempo 1.3 中，我们修改了代码，[持续拒绝这个超大 trace](https://github.com/grafana/tempo/pull/1199)，直到 head block 被切块——这可能是 15–30 分钟之后。由于即便这样，团队仍可通过在数小时或数天内持续推送巨大 trace 来绕过限制，我们还有更多想法正在推进（例如围绕 [max trace size](https://github.com/grafana/tempo/issues/1225) 的讨论，以及[改进 compactor](https://github.com/grafana/tempo/issues/976)）。

![防护窗口的差别：1.2 只在 trace 驻留内存期间拦截，1.3 把拦截延伸到 head block 被切块，窗口从几秒拉长到 15–30 分钟。](/images/posts/grafana/843-grafana-tempo-1-3-released-backend-datastore-search-auto-forget-compactors-and-more/03-large-trace-guard.svg)

## 破坏性变更

Tempo 1.3 有几处破坏性变更，但都比较小。对大多数 Tempo 运维者和用户来说，这些变更不会产生影响。

- ingester 中[移除了对 `Push` GRPC 端点的支持](https://github.com/grafana/tempo/pull/1215)。该方法自 Tempo v1.0 起就已废弃。如果你运行的是 1.x 版本，不受影响；如果要从 0.x 版本升级，我们建议先升到 Tempo v1.2，再升到 Tempo v1.3。
- [升级 OTel collector 依赖](https://github.com/grafana/tempo/pull/1142)把 OTel GRPC 的默认端口从 55680 改成了 4317。如果你在配置中显式指定了端口，则不受影响。
- 在[加入完整后端搜索](https://github.com/grafana/tempo/pull/1174)的过程中，两个与搜索相关的配置项被挪了位置：

```
query_frontend:
    search_default_result_limit: <int>
    search_max_result_limit: <int>
```

被迁移到：

```
query_frontend:
    search:
        default_result_limit: <int>
        max_result_limit: <int>
```

## 下一步是什么？

我们需要改进后端的 trace 格式。我再强调一次：我们**真的**需要改进后端的 trace 格式。目前我们把 trace 编组成 protobuf，打包成巨型 block 存放在对象存储中。这对按 ID 查找 trace 很有效，但对高效搜索来说形态并不合适。

新的后端格式有很多可选方案，团队正在努力评估和测试。我们需要走向一种既能从数十亿条 trace 中取回单条、又能支持基于标签的搜索、并最终支撑表达能力更强的 TraceQL 的方案。你可以参加我们的社区会议，获取搜索以及其他 Tempo 进展的最新消息！

如果你对更多 Tempo 动态或搜索进展感兴趣，欢迎加入 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=blog&plcmt=body-txt) 的 #tempo 频道，在[论坛](https://community.grafana.com/c/grafana-tempo/40?pg=grafana-tempo-1-3-released-backend-datastore-search-auto-forget-compactors-and-more&plcmt=in-text)提问，在 [Twitter](https://twitter.com/actually_chores) 上找我们，或者参加我们[每月的社区会议](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit#)。到时候见！

*上手 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 最省事的方式是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)，我们的永久免费额度现在包含 50GB trace、50GB 日志以及 10K 条 metric series。你可以[免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)。*

## 总结

- **搜索能力的边界**：Tempo 1.3 让「不知道 trace ID 也能搜」成为可能，但它不是 Loki 那样的交互式体验——内部 180MB/s 的写入量下，一次标签搜索要 10–20 秒，官方明确说这是后端格式带来的限制，改善要等后续版本。
- **serverless 不是前提**：后端搜索可以用 serverless 拉起上千个作业并行扫 block，也可以让小负载的查询自己跑完；不要因为没上 serverless 就认为这个特性不可用。
- **compactor 自动摘除**：连续两次心跳超时（默认 2 分钟）后自动从环里摘除。它解决的是「进程已经死了但环还以为它活着」，代价是摘除延迟一个超时周期。
- **超大 trace 防护更严**：拦截窗口从「trace 退出内存」延长到「head block 被切块」，但跨小时或跨天持续写入的巨型 trace 仍能绕过，真正的根治要靠 max trace size 与 compactor 的改进。
- **升级注意**：从 0.x 升 1.3 要先过 1.2；显式写死 OTel gRPC 端口的配置检查一遍 55680；用了 `search_default_result_limit` / `search_max_result_limit` 的要把配置挪到 `query_frontend.search` 下。
- 一句话：Tempo 1.3 补齐了「能搜」这一环，而它离「搜得快」还差一次存储格式的重写。

# Grafana Tempo 1.4 新特性：metrics generator 登场

> 原文标题：New in Grafana Tempo 1.4: Introducing the metrics generator
> 原文链接：https://grafana.com/blog/new-in-grafana-tempo-1-4-introducing-the-metrics-generator/
> 发布日期：2022-05-03

---

## 核心要点

- Tempo 1.4 新增一个**可选组件 metrics generator**：它消费 span，自动从 traces 中生成 RED 指标与 service graph 指标。
- Distributor 按 **trace ID** 把 span 负载均衡到各个 metrics generator 实例，生成后的指标通过 **Prometheus remote write** 推给任意兼容后端。
- 生成的指标会**同时写入 exemplar**，因此不改动任何既有插桩，就能从指标面板一键跳到 trace。
- 升级有一个必须遵守的顺序：**先滚动所有 ingester，再滚动 distributor**，否则写入路径会中断；滚动期间 ingester 的 CPU 负载实测约为平时的 **1.5 倍**。
- 若干 querier 配置项被移动（`search_query_timeout` → `search.query_timeout` 等），属于破坏性变更。
- 路线图上，Tempo 将改用开放的列式格式 **Parquet** 存数据，并在其上支持新的查询语言 **TraceQL**。

## 导读

Tempo 1.4 最值得关注的变化不是修了几个 bug，而是它开始「一鱼两吃」：同一批 traces 在存储侧被折算成指标，让以指标为主要视角的团队也能用上 trace 的聚合视图。这篇文章讲清了三件事——metrics generator 在写入链路的哪个位置、它产出哪些指标、以及升级时为什么必须让 ingester 先于 distributor 滚动。如果你正在评估「要不要为一个可选组件多养一组进程」，文中关于 exemplar 和 service graph 的部分是决策依据。

---

[Grafana Tempo 1.4](https://github.com/grafana/tempo/releases/tag/v1.4.0) 已经发布，其中最引人注目的是一个新的可选组件：metrics generator，它可以从你的 traces 中自动生成 RED 指标和 service graph。

我们正在把 metrics generator 服务逐步推向自家的 Grafana Cloud 产品，并且正在寻找希望提前试用的 Grafana Cloud Traces 客户。如果你感兴趣，可以[发邮件给我们的支持团队](mailto:support@grafana.com)了解详情。

最新版本 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 带来的新功能、更新与 bug 修复，也同样出现在 [Grafana Enterprise Traces](https://grafana.com/docs/enterprise-traces/latest/?pg=blog&plcmt=body-txt)（GET）1.3 中——这是我们自托管、[企业就绪版 Tempo](https://grafana.com/blog/2021/11/09/introducing-grafana-enterprise-traces/?pg=new-in-grafana-tempo-1-4-introducing-the-metrics-generator&plcmt=in-text) 的最新版本。

如果你想钻研细节，随时可以翻阅 [v1.4 changelog](https://github.com/grafana/tempo/releases/tag/v1.4.0)。如果 changelog 太长，这篇文章会覆盖其中的重点。

你也可以观看我们的「[Getting started with tracing and Grafana Tempo](https://grafana.com/go/webinar/getting-started-with-tracing-and-grafana-tempo-amer/?pg=blog&plcmt=body-txt)」网络研讨会，了解如何部署并扩展 Grafana Tempo，该视频可按需回看。

## Grafana Tempo 1.4 中 metrics generator 的工作原理

metrics generator 是一个新的可选组件，它消费 span 并生成指标。Distributor 按 trace id 把 span 负载均衡到各个 metrics generator，后者完成计算后，把指标发送给任何支持 [Prometheus remote write](https://prometheus.io/docs/operating/integrations/#remote-endpoints-and-storage) 的服务。

下图是这条新增的旁路：trace 写入路径不变，指标从 generator 出发走 remote write 落到 Prometheus 兼容后端。

![metrics generator 位于写入链路一侧：distributor 按 trace id 把 span 分发给 generator，生成的 RED 指标与 service graph 指标通过 Prometheus remote write 落到后端，同时把 exemplar 写回存储。](/images/posts/grafana/915-new-in-grafana-tempo-1-4-introducing-the-metrics-generator/01-metrics-generator-flow.svg)

> 💡 **译注**：为什么要在 Tempo 里做「traces 转 metrics」？因为两者的成本结构完全不同：trace 数据量大、保留期短、按查询扫描；指标数据量小、可长期保留、聚合查询极快。把 span 在写入时折算成 RED 指标（Rate、Error、Duration），就把「按服务看整体健康度」这类高频查询从昂贵的 trace 扫描里挪了出来。exemplar 则是反向的一根线——指标点上挂一个 trace ID，用户从指标异常直接跳到那条具体的 trace，这才是这套设计真正的闭环。

metrics generator 会创建一批新指标，用于跟踪 span 的耗时、计数，甚至会跟踪跨进程调用以生成 service graph 指标。你可以翻阅我们的[服务端指标文档](https://grafana.com/docs/tempo/latest/server_side_metrics/?pg=blog&plcmt=body-txt)，或者直接看看我们自己的 [Heds Simons](https://grafana.com/author/heds_simons/?pg=blog&plcmt=body-txt) 完全用新的 Tempo metrics generator 做出来的这块 dashboard。

Grafana 还以 beta 形式支持用 Tempo [生成的指标](https://grafana.com/docs/tempo/latest/server_side_metrics/service_graphs/?pg=blog&plcmt=body-txt)来构建依赖图。

这些新指标可能最棒的一点是：Tempo 还会把 exemplar 写入存储后端。这样一来，无需对现有插桩做任何改动，就能从指标跳到 trace。你只需要把 traces 发给 Tempo，剩下的它来做。

## Bug 修复

Tempo 1.4 包含了几个值得一提的 bug 修复。

- [PR 1390](https://github.com/grafana/tempo/pull/1390) 修正了某些情况下 Tempo 未能正确处理 Azure「Blob Not Found」错误的问题。
- [PR 1314](https://github.com/grafana/tempo/pull/1314) 修复了 block 的起止时间基于 trace 写入时间、而非 trace 实际起止时间的问题。
- [PR 1387](https://github.com/grafana/tempo/pull/1387) 避免了按 trace id 搜索时出现的数据竞争 / ingester 崩溃。
- [PR 1372](https://github.com/grafana/tempo/issues/1372) 修复了虚假的「Failed to mark block compacted during retention」错误。
- [PR 1379](https://github.com/grafana/tempo/pull/1379) 通过在错误路径上正确重置 compression writer，修复了「Writer is closed」报错。

## 破坏性变更

Tempo 1.4 有几处破坏性变更。尤其是下面列出的第一项，它需要一套专门的滚动升级流程，才能避免写入路径中断。运维同学请注意！

- [PR 1227](https://github.com/grafana/tempo/pull/1227) Grafana Tempo 1.4 给 ingester 增加了一个新的写入端点，以支持更快的搜索、以及 block 上正确的起止时间。请**先滚动所有 ingester，再滚动 distributor**，以免服务中断。另外，在这段过渡期内，ingester 会占用明显更多的资源，应当扩容（或者大幅限流入口流量）。等所有 distributor 和 ingester 都滚动完成后，性能会恢复常态。在我们内部，滚动期间观察到 ingester 的 CPU 负载约为平时的 1.5 倍。
- [PR 1350](https://github.com/grafana/tempo/pull/1350) 在为外部端点增加 hedging 的同时，若干 querier 选项被移动了位置。

```
querier:
  search_query_timeout: 30s
  search_external_endpoints:[]
  search_prefer_self: 2
```

被迁移为

```
querier:
  search:
    query_timeout: 30s
    prefer_self: 2
    external_endpoints:[]
```

- [PR 1297](https://github.com/grafana/tempo/pull/1297) 更新了 vult 以测试完整的后端搜索，因此去掉了 CLI 参数 `tempo-search-retention-duration`。

## 接下来是什么？

过去一个月里我们有两个激动人心的消息，值得在这里强调一下。

第一，Tempo 承诺开始用一种开放的列式格式写数据：[Parquet](https://github.com/grafana/tempo/pull/1407)。我们花了相当多时间试验这种格式，并在搜索上获得了巨大的收益。

此外，你的 trace 数据将以这种被广泛支持的开放格式存放在对象存储里。数据是你的！想怎么用就怎么用！

我们还第一次向社区展示了 [TraceQL](https://github.com/grafana/tempo/pull/1378)——这是 Tempo 即将支持的一种查询语言。Parquet 必须先落地，但这次 TraceQL 的提前亮相，让社区有机会参与反馈，一起塑造这门强大而全新的语言。

Happy tracing！

如果你对更多 Tempo 新闻或搜索进展感兴趣，欢迎加入 Grafana Labs 社区 Slack 的 #tempo 频道，在[论坛](https://community.grafana.com/c/grafana-tempo/40?pg=new-in-grafana-tempo-1-4-introducing-the-metrics-generator&plcmt=in-text)里提问，在 [Twitter](https://twitter.com/actually_chores) 上找我们，或者参加我们的[月度社区电话会议](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit#)。到时候见！

*上手 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 最简单的途径是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，我们的永久免费套餐现在包含 50GB traces、50GB logs 和 10K series 的 metrics。你可以[免费注册](https://grafana.com/signup/cloud/connect-account/?pg=blog&plcmt=body-txt)。*

## 总结

- **能力增量**：Tempo 1.4 用可选的 metrics generator 把 traces 折算成 RED 指标与 service graph 指标，指标经 Prometheus remote write 落到任意兼容后端，trace 存储路径本身不变。
- **成本权衡**：generator 是独立的一组进程，要单独扩容与运维；换来的是把高频聚合查询从 trace 扫描里移走，并让 exemplar 打通「指标 → trace」的跳转。
- **升级风险**：PR 1227 的新写入端点要求 ingester 先滚、distributor 后滚；过渡期 ingester 资源占用升高（实测约 1.5 倍 CPU），必要时先限流。
- **配置迁移**：querier 的 `search_*` 平铺选项被收拢到 `search` 块下，升级前先改配置，否则会启动失败。
- **方向**：Parquet 列式存储 + TraceQL 是接下来的主线，前者是后者的前置条件。

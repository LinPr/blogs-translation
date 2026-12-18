# Grafana Tempo 1.2 发布：新特性让追踪监控效率提升一倍

> 原文标题：Grafana Tempo 1.2 released: New features make monitoring traces 2x more efficient
> 原文链接：https://grafana.com/blog/grafana-tempo-1-2-released-new-features-make-monitoring-traces-2x-more-efficient/
> 发布日期：2021-11-11

---

## 核心要点

- Tempo 1.2 是第一个支持搜索的版本：recent traces search 让你在 ingester 中直接搜索尚未落盘的 trace，留存时长默认至少 15 分钟，可通过 ingester 配置块里的 `complete_block_timeout` 调整。
- 搜索与 Grafana 中的搜索功能都还是 experimental，需要打开 feature flag；开启搜索会带来额外资源开销，但 v1.2 开着搜索仍比 v1.1 快。
- 新增 scalable single binary 运行模式：单二进制包含全部组件、可横向扩展，组件间行为与分布式一致（每个 distributor 向每个 ingester 推送），但不提供分布式部署那样的灵活性与紧凑故障域。
- 效率提升幅度：开启搜索时约为 v1.1 的 1.5 倍，不需要搜索时接近 2 倍；优化到这一步后，对象存储及其访问已成为主要成本驱动。
- 有一批小的破坏性变更：彻底移除 v0 / v1 block 支持、Querier API 调整（滚动升级期间会有查询不可用窗口）、informational 端点并入 status 端点、两个指标改名、`tempo-cli` 一个 flag 改名。
- 团队下一步重点是完整的后端搜索（full backend search），并考虑把 trace 聚合出的 metrics 写入指标后端。

## 导读

这是一篇版本发布说明，但含金量在数字上：Tempo 1.2 把自己的核心卖点从「便宜地存 trace」推进到「便宜地存、并且能搜」。文章交代了搜索为什么先从 ingester 中的近期 trace 做起、scalable single binary 到底是什么形态、以及这一版为什么反而更快。如果你正在评估 Tempo 的运维形态，或者关心升级到 1.2 会不会踩坑，破坏性变更那节能直接帮你判断升级窗口。

---

Grafana Tempo 1.2 发布了！除其他内容之外，我们很自豪地带来第一个支持搜索的版本，以及有史以来性能最好的 [Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text)。此外还有几处小的破坏性变更，请务必查看下文。

如果你想要**全部**细节，随时可以看 [v1.2 changelog](https://github.com/grafana/tempo/releases/tag/v1.2.0)；如果那太多了，本文会覆盖所有重点条目。

你也可以收看我们在 ObservabilityCON 2021 上专门讲追踪、Tempo 以及最新产品 [Grafana Enterprise Traces](https://grafana.com/blog/2021/11/09/introducing-grafana-enterprise-traces/?pg=grafana-tempo-1-2-released-new-features-make-monitoring-traces-2x-more-efficient&plcmt=in-text) 的[专场](https://grafana.com/go/observabilitycon/2021/tracing/?pg=blog&plcmt=in-text)。

## Grafana Tempo 1.2 的新特性

### 近期 trace 搜索（Recent traces search）

近期 trace 搜索让 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 用户可以在 Tempo 中搜索那些仍留在 ingester 里的 trace。这个时长默认至少 15 分钟，但可以通过 [ingester 配置块](https://grafana.com/docs/tempo/latest/configuration/?pg=grafana-tempo-1-2-released-new-features-make-monitoring-traces-2x-more-efficient&plcmt=in-text#ingester)里的 `complete_block_timeout` 修改。搜索目前围绕 tag、时长、服务和 span 名称的基本过滤来设计。一定要试试！

Tempo 中的搜索和 [Grafana](https://grafana.com/grafana/?pg=blog&plcmt=in-text) 中的搜索仍被视为实验性功能，需要设置 feature flag。请查阅[文档](https://grafana.com/docs/tempo/latest/getting-started/tempo-in-grafana/?pg=grafana-tempo-1-2-released-new-features-make-monitoring-traces-2x-more-efficient&plcmt=in-text#tempo-search)了解如何在这两个应用中启用。它确实会带来资源开销，但开启了搜索的 v1.2 实际上比 v1.1 性能更好（见下文）。

这个版本是通往完整后端搜索的垫脚石，而完整后端搜索正是团队当前的优先事项。通过先聚焦近期 trace，团队得以试验 trace 格式和其他为让 trace 查询高效快速而设计的数据结构。我们很期待在不久的将来交付下一步！

> 💡 **译注**：为什么搜索要先从 ingester 里的「近期 trace」做起？因为 Tempo 的长期数据是压缩后的 block，只按 trace ID 索引，要在这种只写一次、按块压缩的结构上做属性过滤，几乎等于重新设计一遍存储格式和查询引擎。而 ingester 中的 trace 还没压缩成 block、仍在内存结构里，天然可以按 tag 遍历——先用它验证查询语义、过滤下推和返回格式，把风险最大的一步（改存储格式）留到后端搜索阶段。这也是为什么文中说 v1.2「会带来资源开销」：为了能搜，ingester 里额外维护了可检索结构。

### 可扩展单二进制（Scalable single binary）

Tempo 1.2 还带来一种新的运行模式，我们称之为可扩展单二进制。在 v1.2 之前，Tempo 可以以单二进制运行，也可以作为一组彼此独立的分布式组件运行：

[可扩展单二进制](https://grafana.com/docs/tempo/latest/operations/deployment/?pg=grafana-tempo-1-2-released-new-features-make-monitoring-traces-2x-more-efficient&plcmt=in-text#scalable-single-binary) 允许横向扩展一个包含全部组件的单二进制。这些组件的行为仍与完全分布式部署时一致（即每个 distributor 都向每个 ingester 推送），但由于打包成一个二进制，运维负担可以降低。

![可扩展单二进制：每个实例都装着全套组件，实例之间通过共享的 ring 协同；distributor 仍向所有 ingester 广播（与分布式一致），只是部署单元从十几个缩成一个。](/images/posts/grafana/789-grafana-tempo-1-2-released-new-features-make-monitoring-traces-2x-more-efficient/01-scalable-single-binary.svg)

这种部署方式不具备完全分布式部署那样的灵活性，也没有那么紧凑的故障域。不过，对于正试图从单二进制过渡到高可用配置的工程师来说，它提供了一个不错的中间态。

## 性能改进

Tempo 1.2 是 Tempo 已发布版本中性能最好的。下面的图展示的是「接收字节数 ÷ Tempo 总 CPU 使用量」，它大致衡量了 Tempo 摄入、组织与查询 trace 的效率。

如你所见，开启搜索的 Tempo 1.2 效率约为 v1.1 的 1.5 倍；如果你不需要搜索功能，效率几乎是 v1.1 的 2 倍。事实上改进幅度之大，已经让对象存储（以及访问它）开始成为我们的主要成本驱动。

另外，v1.2 的搜索在正常的按 ID 查询 trace 之外，还要额外做工作来构建可搜索结构。随着我们把这些代码路径合并统一，我们预期搜索性能还会继续提升。

> 💡 **译注**：为什么「对象存储成了主要成本驱动」是一件值得写进发布说明的事？它意味着优化方向换了赛道。此前 Tempo 的优化重点是 CPU——少解一次压、少做一次序列化；当 CPU 效率提升到接近 2 倍后，剩下的账单大头变成了「每个字节都要往返一次对象存储」：读 block、写 block、列对象。这也是后续版本里缓存、block 布局、compaction 策略比「再省一点 CPU」更值得投入的原因。读版本说明时盯住「作者说下一个瓶颈是什么」，比盯住倍数更有用。

## 破坏性变更

Tempo 1.2 里有一串不算短的次要破坏性变更。对普通运维者／用户来说它们几乎没有影响，但还是应该提一下！

- 如 Tempo v1.1 时公告的那样，对 v0 和 v1 block 的支持已被移除。详情参见 [v1.1 changelog](https://github.com/grafana/tempo/releases/tag/v1.1.0)。
- Querier API 做了[小幅调整](https://github.com/grafana/tempo/pull/1007)。滚动升级期间，在所有 query 与 query frontend 都升级到最新版本之前，会存在读不可用的情况。
- API 改进：把 informational 端点合并进了 [status 端点](https://grafana.com/docs/tempo/latest/api_docs/?pg=grafana-tempo-1-2-released-new-features-make-monitoring-traces-2x-more-efficient&plcmt=in-text#status)。
- 指标 `ingester_bytes_metric_total` 由 [PR 979](https://github.com/grafana/tempo/pull/979) 改名为 `ingester_bytes_received_total`。
- 指标 `cortex_runtime_config_last_reload_successful` 由 [PR 945](https://github.com/grafana/tempo/pull/945) 改名为 `tempo_runtime_config_last_reload_successful`。
- `tempo-cli` 的 flag `--storage.trace.maintenance-cycle` 由 [PR 897](https://github.com/grafana/tempo/pull/897) 改名为 `--storage.trace.blocklist_poll`。

## 接下来是什么？

下一步是完整的后端搜索！既然 v1.2 的近期 trace 搜索已经打好基础，我们正在积极推进完整的后端搜索，希望很快发布。我们也在考虑增加把 trace 聚合出的 metrics 从 Tempo 写入指标后端的能力。敬请期待！

如果你对更多 Tempo 消息或搜索进展感兴趣，欢迎来 Grafana 公共 Slack 频道 #tempo，在[论坛](https://community.grafana.com/c/grafana-tempo/40?pg=grafana-tempo-1-2-released-new-features-make-monitoring-traces-2x-more-efficient&plcmt=in-text)提问，在 [Twitter](https://twitter.com/actually_chores) 上找我们，或参加我们的[月度社区电话会议](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit#)。到时候见！

*上手 Tempo 最简单的方式是 Grafana Cloud，[我们的免费额度现在包含 50GB trace](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)，以及 50GB 日志和 10K series 指标。你可以在[这里免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)。*

---

## 总结

- **搜索的边界要看清**：1.2 搜的是 ingester 里的近期 trace（默认 ≥15 分钟窗口），历史 block 依然只能按 trace ID 取；真正的历史属性检索要等完整后端搜索。
- **三种运行形态应按规模选**：单二进制适合试用与极小规模；scalable single binary 适合开始要 HA、但还不想维护十几个组件的团队；只有需要细粒度伸缩和紧凑故障域时才值得上分布式。
- **效率提升的两档数字别混用**：开搜索约 1.5 倍、不开接近 2 倍，两个都相对 v1.1。
- **滚动升级要留维护窗口**：Querier API 的调整意味着所有 query 与 query frontend 全部升级完成前，读取会中断——这一点对线上集群最关键。
- **改名类变更最容易漏**：两个指标名和一个 `tempo-cli` flag 都变了，依赖 `ingester_bytes_metric_total` 或 `--storage.trace.maintenance-cycle` 的仪表盘、脚本必须同步改，否则升级后静默失效。
- 一句话：1.2 把 Tempo 从「存得起」推到「存得起也能搜得动」，同时把下一个瓶颈明确指向了对象存储访问。

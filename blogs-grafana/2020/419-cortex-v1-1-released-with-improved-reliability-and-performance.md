# Cortex v1.1 发布：可靠性与性能双提升

> 原文标题：Cortex v1.1 released with improved reliability and performance
> 原文链接：https://grafana.com/blog/cortex-v1-1-released-with-improved-reliability-and-performance/
> 发布日期：2020-05-22

---

## 核心要点

- Cortex 1.1 是 3 月 GA（1.0）之后的首个小版本，距上一版仅 6 周多，包含 30 多位作者、来自 9 家公司的 140 多个 commit。
- 支持 Prometheus 的 `/api/v1/metadata` API，Grafana Agent 会把 metric metadata 发过来，于是在 Grafana Explore 里能直接看到指标的 `HELP`、`TYPE`、`UNIT`。
- 1.0 引入的实验性 WAL（预写日志）在 1.1 转为生产可用——写入 chunk store 之前的样本在机器故障时不再丢。
- 针对 `{foo="bar|baz|blip|..."}` 这类大量 OR 分支的正则选择器做了索引层优化，ingester 查询中特定场景性能提升最高达 100 倍。
- 新增 store-gateway 服务：块存储的索引按块分片并复制到各 store-gateway 实例，querier 只向持有目标块的最少实例取数，块索引因此可以水平扩展。
- query frontend 被嵌入单进程部署模式并简化了配置，避免常见错配。

## 导读

这篇是 Cortex 1.1 的发布说明，回答的是「GA 之后这 6 周社区在补什么」。三条主线很清楚：元数据打通（`/api/v1/metadata`，让 Grafana Explore 能显示指标含义）、写路径可靠性（WAL 转正）、读路径性能（正则选择器优化 + query frontend 内嵌）。最有长期意义的其实是第四件事：store-gateway 落地，把 Thanos 的块存储方案接进 Cortex 之后，终于解决了「所有块都要加载到每个 querier」的垂直扩展天花板。读完你会知道这一版解决了哪些具体瓶颈，以及块存储还差什么才算生产可用。

---

今天我们发布 Cortex 1.1，这是自 [3 月 Cortex 转为 GA](https://grafana.com/blog/2020/04/02/cortex-v1.0-released-the-highly-scalable-fast-prometheus-implementation-is-generally-available-for-production-use/?pg=cortex-v1-1-released-with-improved-reliability-and-performance&plcmt=in-text) 以来的第一个（小版本）发布，相隔 6 周多。这个版本由来自 9 家公司的 30 多位不同作者贡献了 140 多个 commit。本文介绍这次发布的一些亮点。更多细节请看 [changelog](https://github.com/cortexproject/cortex/blob/master/CHANGELOG.md)。

## 更多特性和更好的可靠性

在这个版本里，Cortex 支持了 [Prometheus](https://grafana.com/oss/prometheus/?pg=cortex-v1-1-released-with-improved-reliability-and-performance&plcmt=in-text) 的 `/api/v1/metadata` API。[Grafana Agent](https://grafana.com/blog/2020/03/18/introducing-grafana-cloud-agent-a-remote_write-focused-prometheus-agent-that-can-save-40-on-memory-usage/?pg=cortex-v1-1-released-with-improved-reliability-and-performance&plcmt=in-text) 会把 metric metadata 发送给 Cortex，让你可以在 Grafana 的 Explore 视图里访问指标的元数据（`HELP`、`TYPE` 和 `UNIT`）。

在 v1.0 里，我们为尚未提交到 chunk store 的样本加了一个实验性的 Write-Ahead-Log（WAL）。这保证了一旦机器故障，这些样本不会丢失。经过大量测试和生产环境运行 WAL 的经验积累，我们在 1.1 中把这个特性标记为生产可用。

> 💡 **译注**：WAL 在这里解决的是一个时序数据库特有的窄窗口问题：样本先进入 ingester 的内存，攒够一段时间或体量才刷成 chunk 落到后端存储，这中间有几秒到几分钟的「只存在于内存」的暴露期。进程崩溃（而非整机断电）可以用优雅停机加 flush 缓解，但内核 panic、OOM kill、节点掉电就没有机会了。把 WAL 写进本地盘意味着重启后可以从日志重放未刷盘的样本，代价是每个 ingester 都要一块本地盘并承担额外的写放大——所以它对延迟敏感、机器会坏的场景才划算。值得对照的是后来 Cortex 的演化方向：随着块存储成为主流，ingester 的角色被大幅弱化，「本地磁盘 + WAL」这套组合的适用面也随之变化。

## 更快的查询

这个版本针对一类特定查询做了新颖的优化：带**大量**串联 OR 分支的正则选择器，例如 `{foo="bar|baz|blip|..."}`。这类查询通常由使用模板变量的 Grafana dashboard 生成。受 Prometheus TSDB 里类似优化的启发，我们去掉了 ingester 执行索引查找时必须使用正则的需求。在特定情况下，这可以带来[最高 100 倍的查询性能提升](https://github.com/cortexproject/cortex/pull/2475#issuecomment-615133714)：

```
➜  cortex git:(regex-opt-ingester) ✗ benchcmp old.txt new.txt
benchcmp is deprecated in favor of benchstat: https://pkg.go.dev/golang.org/x/perf/cmd/benchstat
benchmark                                             old ns/op     new ns/op     delta
BenchmarkSetRegexLookup/select_all-8                  435911065     882075        -99.80%
BenchmarkSetRegexLookup/select_two-8                  247328056     23848         -99.99%
BenchmarkSetRegexLookup/select_half-8                 327012500     530910        -99.84%
BenchmarkSetRegexLookup/select_none-8                 231561666     24398         -99.99%
BenchmarkSetRegexLookup/equality_matcher-8            2474          2488          +0.57%
BenchmarkSetRegexLookup/regex_(non-set)_matcher-8     274129027     276701117     +0.94%
```

> 💡 **译注**：注意表格最后两行的 `+0.57%` 和 `+0.94%`——它们说明这个优化不是「正则变快了」，而是「当正则的内容等价于一个有限取值集合时，绕开正则」。`bar|baz|blip` 这种形态本质是 `IN` 列表，ingester 的索引本来就是按标签值精确匹配组织的，直接把集合展开成若干次等值查找即可，无需在索引层做逐条正则求值。真正的正则匹配器（最后一行）几乎没变，也证明了这一点。Grafana 模板变量之所以是重灾区，是因为一个带 `$instance` 的下拉框在 20 个实例被全选时会生成 20 个 OR 分支，每个面板刷新都要走一遍这个代价。

我们还对 Cassandra chunk 存储后端做了一系列改进，增加了 TLS 主机校验，并新增了限制读并发数的选项，以避免把数据库压垮。

最后，我们把 query frontend 组件嵌入到 Cortex 的单进程部署模式里，并简化了它的配置方式，避免常见的错配。query frontend 是 Cortex 里负责查询分片、并行化与缓存的那个组件，它能显著提升查询性能。

## 距离生产可用的块存储越来越近

过去约 6 个月里，我们一直在和 Thanos 团队合作，把他们的「块 + 对象存储」方案集成进 Cortex。这个版本里，我们加上了 chunk 数据的缓存、改进了 ingester 的内存占用，并通过一个新的 store-gateway 服务引入了块的索引分片。

store-gateway 服务位于 querier 与长期存储之间，让块存储的读路径可以水平扩展。启用 store-gateway 后，块被分片并复制到所有 store-gateway 实例上；查询时，querier 只向持有所需块的最少一组 store-gateway 实例获取相关 series。在这次变更之前，所有块都被加载到每一个 querier 上，从而形成了垂直扩展的瓶颈；引入 store-gateway 之后，块不再被加载进 querier，我们现在可以水平扩展块索引的查询能力了。

![引入 store-gateway 前后的读路径：块索引从「每个 querier 各加载全量」改为按块分片到 store-gateway，querier 只向持有目标块的最少实例取 series。](/images/posts/grafana/419-cortex-v1-1-released-with-improved-reliability-and-performance/01-store-gateway.svg)

## Cortex v1.1 与未来

自 v1.0 发布以来，我们看到对 Cortex 的关注度上升，社区的开发速度也随之提高。我想鼓励你[试试这个版本](https://github.com/cortexproject/cortex/releases)，并[上手玩一玩 Cortex](https://cortexmetrics.io/docs/getting-started/getting-started-chunks-storage/)——如果这一切对你来说有点吓人，可以[看看 Grafana Cloud](https://grafana.com/products/cloud?pg=cortex-v1-1-released-with-improved-reliability-and-performance&plcmt=in-text)，Cortex 在幕后支撑着我们的 Prometheus 服务。

关于 Cortex 的更多内容，你也可以看我与 [Goutham Veeramachaneni](https://grafana.com/author/goutham/?pg=cortex-v1-1-released-with-improved-reliability-and-performance&plcmt=in-text) 一起做的近期网络研讨会 [Taking Prometheus to Scale with Cortex](https://grafana.com/go/webinar-taking-prometheus-to-scale-with-cortex/?isource=blog&pg=cortex-v1-1-released-with-improved-reliability-and-performance&plcmt=in-text) 的点播录像。

---

## 总结

- **这一版的关键词是「补齐」而非「新功能」**：元数据 API、WAL 转正、正则选择器优化、query frontend 内嵌，都是把已有链路打磨到可用的程度。
- **100 倍提升有条件**：只对「正则可展开为有限取值集合」的选择器生效，等价于把 IN 查询从正则路径改走等值索引；真正的复杂正则没有变化。
- **store-gateway 是架构层面的解绑**：它把「块索引」从 querier 里搬出来单独扩展，解掉的是「所有块加载到每个 querier」的垂直上限，而不是让单次查询更快。
- **块存储此时仍不算生产就绪**：原文只说「越来越近」，chunk 缓存、内存占用、索引分片是这一版补的三块，剩下的差距要看后续版本。
- **WAL 转正的适用边界**：它保护的是「已接收但未落盘」的样本，防止进程崩溃与掉电丢数，代价是每个 ingester 一块本地盘和写放大。

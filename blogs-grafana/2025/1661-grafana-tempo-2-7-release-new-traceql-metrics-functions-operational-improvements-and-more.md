# Grafana Tempo 2.7 发布：新的 TraceQL 指标函数、运维改进等

> 原文标题：Grafana Tempo 2.7 release: new TraceQL metrics functions, operational improvements, and more!
> 原文链接：https://grafana.com/blog/grafana-tempo-2-7-release-new-traceql-metrics-functions-operational-improvements-and-more/
> 发布日期：2025-01-17

---


## 核心要点

- 在做了以下更新之后，我们在多个集群的 ingester 上观察到 Go heap 减少了 20-30%
- 如果你想要更深入的信息，可以直接跳转到 Grafana Tempo 2.7 发布说明或变更日志
- 这里重点说明最可能影响你的三项；更多细节请查阅发布说明与 2.7 升级指南
- 以前 OTel 默认监听 0.0.0.0，但这被视为安全风险
- Grafana Tempo 2.7 来了

## 导读

[Grafana Tempo 2.7](https://github.com/grafana/tempo/releases/tag/v2.7.0) 来了。虽然这个最新版本主要聚焦在性能与运维改进上，但我们还是想办法塞进了几个新的 TraceQL 特性！（全文分 3 个小节展开。）

---

观看下方视频了解 TraceQL 特性的更多内容，或者继续阅读以快速概览 Tempo 的最新变化。如果你想要更深入的信息，可以直接跳转到 [Grafana Tempo 2.7 发布说明](https://grafana.com/docs/tempo/latest/release-notes/v2-7/?pg=blog&plcmt=body-txt)或[变更日志](https://github.com/grafana/tempo/blob/main/CHANGELOG.md#v270)。

## TraceQL 特性

如果没有几个新的 [TraceQL](https://grafana.com/docs/tempo/latest/traceql/?pg=blog&plcmt=body-txt) 特性，那就不算一次 Tempo 发布了。

> 💡 **译注**：TraceQL 是 Tempo 的查询语言，语法风格接近 PromQL，但操作对象是 span。它以 `{ ... }` 选择 span 集合，再用 `|` 串联管道操作（如 `rate()`、`count()`、`select()`），可以像查询指标一样对 trace 做聚合统计。

### Instrumentation scope

OpenTelemetry 在 [instrumentation scope](https://opentelemetry.io/docs/concepts/instrumentation-scope/) 上记录了一些有用的信息，而此前这些信息在 TraceQL 中是查不到的。这个 scope 的主要用途是：按产生数据的各种库与客户端来查询 trace 数据。

```
{ resource.service.name = "foo" } | rate() by (instrumentation:name)
```

例如，这个查询会展示为某个服务产生 instrumented 数据的各个库：

![](https://grafana.com/media/blog/tempo-27/tempo-2-7-instrumentation-scope.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### Metrics

我们还新增了三个你可能会用到的 [TraceQL metrics](https://grafana.com/docs/tempo/latest/operations/traceql-metrics/?pg=blog&plcmt=body-txt) 函数：`avg_over_time`、`min_over_time` 和 `max_over_time`。这些新函数的行为与它们的名字完全一致！

![](https://grafana.com/media/blog/tempo-27/tempo-2-7-metrics.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## 性能改进

在 2.7 版本中，我们花了很多时间改进性能与资源占用。

随着 [Grafana Cloud Traces](https://grafana.com/products/cloud/traces/?pg=blog&plcmt=body-txt)——由 Grafana Tempo 驱动的全托管分布式追踪系统——不断增长，我们在运营超大 Tempo 集群时也感受到了一些内部成长的阵痛，因此正在努力降低资源消耗。如果你对细节感兴趣，可以看本节中链接的各个 PR。否则，希望你能直接享受一个更精简、更高性能的 Tempo。

下图示意一次大型 TraceQL 查询在 Tempo 中的执行路径，以及 2.7 重点优化的几个环节：

```
                       ┌────────────────────────────────────────┐
                       │            query-frontend              │
   TraceQL query       │  拆分 job、合并结果、缓存              │
  ────────────────────▶│  2.7 优化：减少 channel 创建、         │
                       │  减少重复 marshalling 的分配           │
                       └───────────────┬────────────────────────┘
                                       │  jobs
                    ┌──────────────────┼──────────────────┐
                    ▼                  ▼                  ▼
             ┌────────────┐     ┌────────────┐     ┌────────────┐
             │  querier   │     │  querier   │     │  querier   │
             └─────┬──────┘     └─────┬──────┘     └─────┬──────┘
                   │                  │                  │
        ┌──────────┴────────┐  ┌──────┴─────────┐  ┌─────┴──────────┐
        ▼                   ▼  ▼                ▼  ▼                ▼
  ┌───────────┐      ┌────────────┐      ┌───────────────────────────┐
  │ ingester  │      │ ingester   │      │ backend blocks (object    │
  │ 2.7 优化: │      │            │      │ storage) + 磁盘缓存        │
  │ 降低 go   │      └────────────┘      └───────────────────────────┘
  │ heap 占用 │
  └───────────┘
```

查询前端负责把大查询切分成大量 job 分发下去，再汇总结果；2.7 的一多半改动就落在这一层与 ingester 的内存分配上。

### Query frontend 资源占用

较大的查询有时会产生几十个甚至几十万个 job。在某些情况下，创建所有这些 job 的代价是分配了数百万个对象。本次发布认真地尝试通过以下方式减少资源分配，从而提升 frontend 的性能：

- [减少不必要的 channel 创建](https://github.com/grafana/tempo/pull/3996)
- [减少因 dedicated columns 反复 marshalling 造成的分配](https://github.com/grafana/tempo/pull/4007)
- [只向 querier 传递必要的 header](https://github.com/grafana/tempo/pull/4298)

### Ingester 内存

ingester 中包含一段非常古老的代码，其目的是通过在 gRPC 摄入时对反序列化 [proto](https://protobuf.dev/) 所用的字节切片进行池化，来减少内存分配。这段代码大约有四年的历史，实际上因为大量超额分配字节切片而对内存占用产生了负面影响。在做了以下更新之后，我们在多个集群的 ingester 上观察到 Go heap 减少了 20-30%：

- [调整 prealloc 以减少内存占用](https://github.com/grafana/tempo/pull/4344)
- [新增两个用于观测的指标，以及三个用于控制 prealloc 行为的环境变量](https://github.com/grafana/tempo/pull/4369)

![](https://grafana.com/media/blog/tempo-27/tempo-2-7-heap.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### TraceQL 性能

我们一直在设法提升 TraceQL 的性能。Tempo 是一个相对年轻的数据库，我们预计未来数年这个方向都会持续改进。不过，下面是 2.7 中的几项更新：

- [动态重排二元运算符，让更快的操作数优先执行](https://github.com/grafana/tempo/pull/4163)
- [使用 Prometheus 的快速正则表达式引擎](https://github.com/grafana/tempo/pull/4329)
- [提升 `select()` 查询的性能](https://github.com/grafana/tempo/pull/4438)

### Tag value 查找

目前 tag value 查找是穷举式的。大多数情况下返回时间还算合理，但在更大的数据集上、或条件复杂时，就可能耗时较久。本次发布对各类 tag value 查找做了若干改进，包括：

- 针对 value 收集的速度与资源占用做了[两项](https://github.com/grafana/tempo/pull/4109)[改进](https://github.com/grafana/tempo/pull/4100)
- [按 block 对 tag value 查找做磁盘缓存](https://github.com/grafana/tempo/pull/4069)
- [为 tag values 接口新增两个参数，使其可以提前退出](https://github.com/grafana/tempo/pull/4320)

## 破坏性变更

本次发布有几处轻微的破坏性变更。这里重点说明最可能影响你的三项；更多细节请查阅[发布说明](https://grafana.com/docs/tempo/latest/release-notes/v2-7/?pg=blog&plcmt=body-txt)与 [2.7 升级指南](https://grafana.com/docs/tempo/latest/setup/upgrade/?pg=grafana-tempo-2-7-release-new-traceql-metrics-functions-operational-improvements-and-more&plcmt=in-text)。

一次[对 OpenTelemetry 依赖的升级](https://github.com/grafana/tempo/issues/4465)改变了 distributor 的配置方式。以前 OTel 默认监听 `0.0.0.0`，但这被视为安全风险。现在 OTel 默认只监听 localhost。如果你是手动配置 Tempo、并依赖这一行为来摄入 trace，那么很可能需要更新配置。完整细节见上文链接的发布说明。

---

## 总结

**关键结论**

- 在做了以下更新之后，我们在多个集群的 ingester 上观察到 Go heap 减少了 20-30%
- 如果你想要更深入的信息，可以直接跳转到 Grafana Tempo 2.7 发布说明或变更日志
- 这里重点说明最可能影响你的三项；更多细节请查阅发布说明与 2.7 升级指南

**行文脉络**

- TraceQL 特性
- 性能改进
- 破坏性变更

*（本段由正文结构与核心要点自动整理。）*

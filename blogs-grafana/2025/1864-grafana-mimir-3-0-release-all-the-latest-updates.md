# Grafana Mimir 3.0 发布：性能提升、全新查询引擎，以及更多

> 原文标题：Grafana Mimir 3.0 release: performance improvements, a new query engine, and more
> 原文链接：https://grafana.com/blog/grafana-mimir-3-0-release-all-the-latest-updates/
> 发布日期：2025-11-03

---


## 核心要点

- 成本优化： 得益于这些性能优化，我们内部环境中的大型集群资源占用降低了最多 15%，同时还提升了性能、保持了更高的可靠性
- 从一开始我们就明确了目标：把 Mimir 做成世界上最具扩展性、性能最好的开源 TSDB，让用户能扩到 10 亿活跃序列甚至更多
- 多年来，Mimir 已成为开源社区里默认的指标后端之一，拥有 30 位项目 maintainer 和超过 4.7k GitHub stars
- 今天，我们很高兴分享这段旅程中的最新里程碑——Grafana Mimir 3.0 正式发布
- 可靠性： 通过拆分读写操作，Mimir 3.0 消除了跨路径依赖，意味着即便在写入负载很高的情况下，查询也能保持快速与稳定

## 导读

2022 年，我们推出了 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)——这是我们开源的、可水平扩展的多租户时序数据库（TSDB），专为 Prometheus 与 OpenTelemetry 指标的长期存储而设计。多年来，Mimir 已成为开源社区里默认的指标后端之一，拥有 30 位项目 maintainer 和超过 4.7k GitHub stars。（全文分 2 个小节展开。）

---

从一开始我们就明确了目标：把 Mimir 做成世界上最具扩展性、性能最好的开源 TSDB，让用户能扩到 10 亿活跃序列甚至更多。今天，我们很高兴分享这段旅程中的最新里程碑——**[Grafana Mimir 3.0](https://grafana.com/docs/mimir/v3.0.x/release-notes/v3.0/?pg=blog&plcmt=body-txt)** 正式发布。

历时三年打磨，Mimir 3.0 标志着这个指标后端进入新时代，在可靠性、性能和成本效率上都带来了显著改进。

下面我们细看 Mimir 3.0 的最新增强与架构更新——这些能力现在同样已经在 [Grafana Cloud Metrics](https://grafana.com/products/cloud/metrics/?pg=blog&plcmt=in-text) 中可用，那是基于 Mimir 构建的全托管、高可扩展指标服务。

## Mimir 3.0 的改进：更快的性能、更优的资源占用

在 Grafana Labs，我们运营着世界上规模最大的一些 Mimir 集群。我们也与在生产中大规模运行 [Mimir 环境](https://grafana.com/blog/2025/01/02/how-cern-uses-grafana-and-mimir-to-monitor-the-worlds-largest-computer-grid/?pg=grafana-mimir-3-0-release-all-the-latest-updates&plcmt=in-text)的客户紧密合作。在 Mimir 3.0 中，我们把这些经验都用上了，并聚焦于三个主要改进方向：

- **可靠性：** 通过拆分读写操作，Mimir 3.0 消除了跨路径依赖，意味着即便在写入负载很高的情况下，查询也能保持快速与稳定。
- **性能：** [Mimir Query Engine](https://grafana.com/blog/2025/09/17/faster-more-memory-efficient-performance-in-grafana-mimir-a-closer-look-at-mimir-query-engine/?pg=grafana-mimir-3-0-release-all-the-latest-updates&plcmt=in-text) 是传统 Prometheus 查询引擎的新替代方案，它流式返回查询结果，而不是把整个数据集加载进内存，因此在规模化场景下执行更快、效率更高。
- **成本优化：** 得益于这些性能优化，我们内部环境中的大型集群资源占用**降低了最多 15%**，同时还提升了性能、保持了更高的可靠性。

下图示意 Mimir 3.0 中读写路径的解耦：

```
   写入路径                                 读取路径
  ┌──────────┐   ┌────────┐   ┌──────────┐        ┌──────────┐
  │distributor│──▶│ Kafka  │──▶│ ingester │──▶ S3  │ querier  │
  └──────────┘   │(异步   │   └──────────┘   ▲    └──────────┘
                 │ buffer)│                  │         ▲
                 └────────┘                  └─────────┘
                     ▲                                  │
                     │ 读路径不再经过 ingester 的写入侧  │
                     └──────────────────────────────────┘
```

Kafka 作为写入与查询之间的异步缓冲，两条路径可以各自独立扩缩容。

## 全新的解耦架构

在底层，这些性能改进由 Grafana Mimir 3.0 中最重要的变化之一驱动：把读写路径进一步分离的解耦架构。

在 Mimir 以往的版本中，ingester 同时位于读路径和写路径上，这意味着高查询负载会拖累写入性能。通过引入 [Apache Kafka](https://kafka.apache.org/)（由 Apache Software Foundation 开发的开源分布式事件流平台）作为写入与查询之间的异步缓冲，Mimir 现在可以让两条路径独立扩展。

> 💡 **译注**：这里的 "Kafka in the middle" 架构在 Mimir 3.0 之后成为默认路径：distributor 不再直接写 ingester，而是写 Kafka topic，由 ingester 消费并落盘到对象存储。好处是写入与查询彻底解耦，坏处是多了一层需要运维的 Kafka 依赖（Grafana Cloud 用户无需自管）。

---

## 总结

**关键结论**

- 成本优化： 得益于这些性能优化，我们内部环境中的大型集群资源占用降低了最多 15%，同时还提升了性能、保持了更高的可靠性
- 从一开始我们就明确了目标：把 Mimir 做成世界上最具扩展性、性能最好的开源 TSDB，让用户能扩到 10 亿活跃序列甚至更多
- 多年来，Mimir 已成为开源社区里默认的指标后端之一，拥有 30 位项目 maintainer 和超过 4.7k GitHub stars

**行文脉络**

- Mimir 3.0 的改进：更快的性能、更优的资源占用
- 全新的解耦架构

*（本段由正文结构与核心要点自动整理。）*

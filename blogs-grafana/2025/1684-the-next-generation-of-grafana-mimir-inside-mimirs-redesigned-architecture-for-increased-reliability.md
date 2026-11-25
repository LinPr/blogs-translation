# 下一代 Grafana Mimir：深入 Mimir 为提升可靠性而重新设计的架构

> 原文标题：The next generation of Grafana Mimir: Inside Mimir's redesigned architecture for increased reliability
> 原文链接：https://grafana.com/blog/the-next-generation-of-grafana-mimir-inside-mimirs-redesigned-architecture-for-increased-reliability/
> 发布日期：2025-02-21

---


## 核心要点

- GiB/s（压缩后），并以 4 倍扇出消费，聚合压缩吞吐达到 7.5 GiB/s
- 这些年来，Mimir 已成为开源社区中首选的、兼容 Prometheus 的 metrics 后端，拥有 29 位 maintainer 和 4.6k+ GitHub star
- 2. ingester 节点状态很重（因为要保存本地 WAL 卷），必须小心管理
- 1. 由于 ingester 节点同时参与写入与读取，重查询可能干扰实时写入
- 为实现这一点，我们知道必须把更多服务运行在多个可用区（AZ）

## 导读

今年，[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt-btn)——开源、可水平扩展、多租户的时间序列数据库（TSDB）——将迎来它的[三周年](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=the-next-generation-of-grafana-mimir-inside-mimirs-redesigned-architecture-for-increased-reliability&plcmt=in-text)。这些年来，Mimir 已成为开源社区中首选的、兼容 Prometheus 的 metrics 后端，拥有 29 位 maintainer 和 4.6k+ GitHub star。（全文分 3 个小节展开。）

---

![](https://grafana.com/media/blog/2025/02/mimir-architecture/mimir-architecture-hero.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

自推出 Mimir 以来，我们一直努力兑现承诺：把它打造成世界上可扩展性与性能最好的开源 TSDB。我们[把 Mimir 扩展到 10 亿活跃序列（乃至更高）](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/?pg=blog&plcmt=body-txt)，并且这些年来持续改进可用性、确保部署简便，并提供极快的查询性能。

而今年这个周年庆既是停下来肯定我们走了多远的良机，也适合思考 Grafana Mimir 的下一步。本文中，我们会概述我们正在对 Mimir 与 [Grafana Cloud Metrics](https://grafana.com/products/cloud/metrics/?pg=blog&plcmt=body-txt-btn)（由 Mimir 驱动的全托管、高度可扩展的 metrics 服务）做出的一些架构改动，使它们更可靠，从而在更大规模上支撑未来增长与新用例。

## Mimir 的现有架构

在讨论下一步之前，先理解 Mimir 当前设计的几个特点会有帮助。

在现有架构中，ingester 节点是有状态的，它把内存中的 TSDB 与持久化卷上的本地预写日志（WAL）结合在一起。这种设计提供数据持久性：每个数据点都被复制到三个不同的持久化卷上。因此发生崩溃或故障时，ingester 可以通过加载最近快照并重放磁盘上所有 WAL 条目来恢复此前已确认的全部数据。

> 💡 **译注**：ingester 的「有状态」本质来自 WAL：写入必须先落到本地磁盘并刷盘才能向客户端确认，否则进程一崩就会丢掉已确认的数据点，因此每个 ingester 都绑死一块持久卷、扩缩容得搬数据。同样因为 ingester 同时持有内存 TSDB 供查询读取，重查询会和写入抢同一份内存与 CPU——这正是后来要把写路径挪到 Kafka 的根因。

然而每种设计都有取舍，我们在与用户交流以及自己运维 Grafana Cloud Metrics 的过程中遇到了几个问题：

1. 由于 ingester 节点同时参与写入与读取，重查询可能干扰实时写入。
2. ingester 节点状态很重（因为要保存本地 WAL 卷），必须小心管理。

## 为 Mimir 构建新架构

为解决上述两个取舍，我们把重新设计的核心目标定为**解耦读写路径**。我们希望确保读路径的故障不会影响写路径，反之亦然，同时降低管理 ingester 的复杂度。

我们最终选定 [Apache Kafka](https://kafka.apache.org/) 作为 Mimir 重新设计的基础——这是 Apache Software Foundation 开发的开源分布式事件流平台，因为它是一个开放且不断成长的标准，生态繁荣。

就 Grafana Cloud Metrics 而言，我们还有一个额外的设计目标：更好地服务 SLA 要求更严格的客户。为实现这一点，我们知道必须把更多服务运行在多个可用区（AZ）。虽然 Mimir 现有架构已经可以做到，但跨可用区数据传输费用使大规模开展这项工作的成本高得难以承受。

Kafka 让我们解耦了 Mimir 的读写路径，但并未解决跨可用区低成本运行这一挑战。这促使我们为 Grafana Cloud Metrics 寻找不同的方案。

### 引入 WarpStream

[WarpStream](https://www.warpstream.com/) 引起了我们的注意，因为它是一个直接构建在对象存储之上的、兼容 Kafka 的数据流平台。它没有可用区之间的网络费用，也没有磁盘需要管理，这意味着它能帮我们实现 Grafana Cloud Metrics 的全部目标：成本高效的多可用区部署，以及读写路径完全隔离的解耦架构。除成本优势外，WarpStream 是无状态的且可自动扩缩。这些额外特性使它成为比运行开源 Apache Kafka 更有吸引力的替代方案。

虽然看上去 WarpStream 能帮我们达成目标，但在做决定前我们需要确认它是否能支撑我们的扩展性需求。鉴于 Grafana Cloud Metrics 的规模，我们知道它必须能处理每秒数十 GB 的读写速率。

因此，下一步我们与 WarpStream 团队合作进行了一次负载测试。我们通过单个 WarpStream 集群写入 1.5 GiB/s（压缩后），并以 4 倍扇出消费，聚合压缩吞吐达到 7.5 GiB/s。我们没有遇到任何瓶颈，这证明 WarpStream 能满足我们的扩展需求。

![](https://grafana.com/media/blog/2025/02/mimir-architecture/mimir-architecture-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

我们感谢测试期间 WarpStream 团队给予的全部支持，并期待与他们继续合作。

下图对比新旧两条路径：

```
 现有架构（读写耦合）
┌──────────┐   写+读   ┌──────────────────────────┐
│distributor│─────────▶│ ingester（有状态）        │
└──────────┘           │  内存 TSDB + 本地 WAL     │
┌──────────┐   读      │  ×3 副本持久卷            │
│ querier  │─────────▶│                          │
└──────────┘           └────────────┬─────────────┘
                                    ▼ 对象存储

 新架构（读写解耦）
┌──────────┐   写   ┌────────────┐        ┌──────────────────┐
│distributor│──────▶│ Kafka /    │───────▶│ ingester（无 WAL）│
└──────────┘        │ WarpStream │        └────────┬─────────┘
                    │ (对象存储) │                 ▼ 对象存储
┌──────────┐   读   └────────────┘        ┌──────────────────┐
│ querier  │──────────────────────────────▶│ store-gateway    │
└──────────┘                               └──────────────────┘
     ▲ 读路径故障不影响写路径，反之亦然
```

中间那层日志把"写入的确认"与"读取的可见性"拆成两个独立故障域。

## 下一步

我们一直在努力开发与测试这套新架构，目前正逐步在 Grafana Cloud Metrics 上灰度推出。虽然大多数用户不会察觉到明显变化，但在底层，他们的 Cloud Metrics 体验将由新版 Mimir 驱动，对查询流量与摄取量的突发尖峰具备强得多的韧性。

一旦这些灰度完成，并且我们确信新架构在实践中经过了足够长时间的检验，就会在 Mimir OSS 中把它提升为 stable。

我们预计在向 Grafana Cloud Metrics 灰度的过程中会学到很多，敬请期待我们在未来几个月分享更多细节！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces、Dashboard 等能力最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- GiB/s（压缩后），并以 4 倍扇出消费，聚合压缩吞吐达到 7.5 GiB/s
- 这些年来，Mimir 已成为开源社区中首选的、兼容 Prometheus 的 metrics 后端，拥有 29 位 maintainer 和 4.6k+ GitHub star
- 2. ingester 节点状态很重（因为要保存本地 WAL 卷），必须小心管理

**行文脉络**

- Mimir 的现有架构
- 为 Mimir 构建新架构
- 下一步

*（本段由正文结构与核心要点自动整理。）*

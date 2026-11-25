# 推出 Pyroscope 2.0：更快、更具成本效益的规模化持续 profiling

> 原文标题：Introducing Pyroscope 2.0: faster, more cost-effective continuous profiling at scale
> 原文链接：https://grafana.com/blog/pyroscope-2-0-release/
> 发布日期：2026-04-21

---


## 核心要点

- 一条 trace 可能显示你的 auth 服务给请求增加了 200ms，而一份 profile 显示其中 150ms 花在一次本可缓存的 regex 编译上
- 现在，我们也迈出下一步，发布 Pyroscope 2.0——对我们这个开源持续 profiling 数据库的彻底重构
- 在深入 Pyroscope 2.0 的新内容之前，值得先谈谈持续 profiling 为什么重要，尤其是因为它的回报比大多数团队意识到的更大
- 这对尾延迟尤其强大——p99 的尖峰很难复现，更难诊断
- Pyroscope 2.0 应用类似的架构原则，并针对 profiling 数据的独特特征做了适配：大体积载荷、大量符号信息、突发式查询模式

## 导读

持续 profiling 正在成为可观测性栈的标准组成部分，而且理由充分。它是唯一能告诉你代码*为什么*慢、为什么贵的信号，而不只是告诉你它慢或贵。metrics 告诉你 CPU 使用率高；logs 告诉你某个请求很慢；traces 告诉你哪个服务是瓶颈。但只有 profile 告诉你：是哪个函数、在哪一行，在烧掉这些周期。（全文分 2 个小节展开。）

---

随着系统变得更复杂，这种级别的可见性变得必不可少。OpenTelemetry 最近[宣布其 Profiles 信号进入 alpha](https://opentelemetry.io/blog/2026/profiles-alpha/)，这明确标志着 profiling 正朝着成为一等可观测性信号迈进。

现在，我们也迈出下一步，发布 [Pyroscope 2.0](https://github.com/grafana/pyroscope/releases)——对我们这个[开源持续 profiling 数据库](https://grafana.com/docs/pyroscope/latest/?pg=pyroscope-2-0-release&plcmt=in-text)的彻底重构。它旨在让持续 profiling 在规模上更具成本效益，并且通过原生支持 OpenTelemetry Protocol（OTLP）profiling，你今天就可以用这个新兴标准开始摄入 profile。

## 为常开式 profiling 做的论证

在深入 Pyroscope 2.0 的新内容之前，值得先谈谈持续 profiling 为什么重要，尤其是因为它的回报比大多数团队意识到的更大。

### 用数据削减基础设施成本，而不是靠猜

云支出是工程预算中最大的一项，其中很大一部分是 CPU 和内存。团队经常性地过度供给，因为他们对到底是什么在消耗资源缺乏细粒度可见性。

持续 profiling 改变了这个等式。当你能看到究竟是哪些函数在消耗 CPU 与内存——覆盖每个服务、在生产环境、随时间变化——你就可以做有针对性的优化，而不是拿硬件去硬砸问题。

### 更快的根因分析

事故来临时，第一个问题永远是*为什么*。metrics 与 traces 缩小了爆炸半径，你知道是哪个服务、哪个 endpoint，也许还知道是哪个部署引入了回归。但根因分析的最后一公里，才是团队耗费数小时的地方。

有了持续 profiling，这最后一公里可以缩短到几分钟。你可以对比回归前后的 profile，[做 diff](https://grafana.com/docs/pyroscope/latest/view-and-analyze-profile-data/pyroscope-ui/?pg=pyroscope-2-0-release&plcmt=in-text#diff-page-identify-changes-with-differential-analysis)，看清到底是哪些代码路径发生了变化。不必在 staging 复现，不必临时加日志，也不必猜。

### 在代码层面理解延迟

分布式 tracing 告诉你墙钟时间花在哪里，而 profiling 告诉你 CPU 把时间花在哪里。两者结合，补上了可观测性的缺口。一条 trace 可能显示你的 auth 服务给请求增加了 200ms，而一份 profile 显示其中 150ms 花在一次本可缓存的 regex 编译上。

这对尾延迟尤其强大——p99 的尖峰很难复现，更难诊断。持续 profiling 在这些时刻发生时就把它们记录下来，你不必再靠调试器的运气。

## Pyroscope 2.0：细看新变化

最早的 Pyroscope 架构基于 [Cortex](https://cortexmetrics.io/docs/architecture/)，与 [Mimir](https://grafana.com/docs/mimir/latest/?pg=pyroscope-2-0-release&plcmt=in-text) 和 [Loki](https://grafana.com/docs/loki/latest/?pg=pyroscope-2-0-release&plcmt=in-text) 项目起步时是同一个基础。它能工作，但带有额外开销，使得大规模持续 profiling 运行昂贵、运维繁重。

这三个项目如今都已超越了那个基础。[Mimir 最近重新设计了架构](https://grafana.com/blog/the-next-generation-of-grafana-mimir-inside-mimirs-redesigned-architecture-for-increased-reliability/?pg=pyroscope-2-0-release&plcmt=in-text)，消除写路径复制、把读与写解耦、让对象存储成为唯一可信来源。Pyroscope 2.0 应用类似的架构原则，并针对 profiling 数据的独特特征做了适配：大体积载荷、大量符号信息、突发式查询模式。结果是一个便宜得多、快得多、运维也简单得多的系统。

下图对比 Pyroscope 1.x（Cortex 系）与 2.0 的架构取向：

```
  ① Pyroscope 1.x（继承 Cortex 基础）
     ┌─────────────────────────────────────────────────┐
     │  distributor → ingester（写路径复制）           │
     │       │                                         │
     │       └─▶ 多副本 → 存储（block + index）        │
     │  querier 直连 ingester + store-gateway          │
     │  · 大 payload 复制代价高                        │
     │  · 读写耦合，扩缩容互相牵制                     │
     └─────────────────────────────────────────────────┘

  ② Pyroscope 2.0（对齐 Mimir 的新一代原则）
     ┌─────────────────────────────────────────────────┐
     │  写入：单点写 → 对象存储即唯一可信来源          │
     │        （去掉写路径复制）                       │
     │  读取：与写入解耦，独立扩缩容                   │
     │  协议：原生 OTLP profiles 摄入                  │
     │  · 针对 profile 特性优化：大 payload、          │
     │    重符号信息、突发查询                         │
     └─────────────────────────────────────────────────┘
```

> 💡 **译注**：这篇有两层信息值得分开看。第一层是产品叙事：**持续 profiling 是唯一能回答"为什么"的信号**——metrics 说"CPU 高"，traces 说"哪个服务慢"，只有 profile 能指到"哪一行代码在烧周期"。那个 auth 服务的例子（trace 显示 200ms，profile 显示其中 150ms 花在可缓存的 regex 编译上）精准说明了 trace 与 profile 的互补关系：**trace 是墙钟时间，profile 是 CPU 时间，两者不等价**（等待 I/O 的时间在 profile 里根本不存在）。第二层是架构叙事，也是更硬的部分：Pyroscope 1.x 继承了 Cortex 的写路径复制，而 profile 数据的特点是**载荷大、符号信息重**，复制成本比 metrics 高得多。2.0 走的是 Mimir 已经验证过的路——去掉写复制、读写解耦、对象存储做唯一真相。这不只是性能优化，而是把"运维复杂度"这个隐性成本降下来的结构性改动。另外值得注意 OTLP profiles 进入 alpha 这件事：一旦 profiling 纳入 OTel 标准，profile 就能和 trace 用同一套 context 关联，"从 trace 跳到对应时段的 profile" 会成为默认能力，而不是靠时间戳手工对齐。

---

## 总结

**关键结论**

- 一条 trace 可能显示你的 auth 服务给请求增加了 200ms，而一份 profile 显示其中 150ms 花在一次本可缓存的 regex 编译上
- 现在，我们也迈出下一步，发布 Pyroscope 2.0——对我们这个开源持续 profiling 数据库的彻底重构
- 在深入 Pyroscope 2.0 的新内容之前，值得先谈谈持续 profiling 为什么重要，尤其是因为它的回报比大多数团队意识到的更大

**行文脉络**

- 为常开式 profiling 做的论证
- Pyroscope 2.0：细看新变化

*（本段由正文结构与核心要点自动整理。）*

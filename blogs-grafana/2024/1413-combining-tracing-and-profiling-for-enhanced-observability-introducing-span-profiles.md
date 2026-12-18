# 把链路与 profiling 结合起来增强可观测性：Span Profiles 介绍

> 原文标题：Combining tracing and profiling for enhanced observability: Introducing Span Profiles
> 原文链接：https://grafana.com/blog/combining-tracing-and-profiling-for-enhanced-observability-introducing-span-profiles/
> 发布日期：2024-02-07

---


## 核心要点

- 影响立竿见影且显著：compaction 时间缩短 4 倍，我们对对象存储的 API 调用减少 3 倍
- 例如，你不只知道某个 span 花了 400ms，还能知道那 400ms 里具体在跑什么代码
- Grafana Labs 现在通过在 Grafana 10.3 中引入 Span Profiles，进一步推进这一领域
- 例如，我们发现 level 1 compaction 因为 profiling 符号而成为主要瓶颈，并识别出每次运行中过度的 block 同步是另一个问题
- %3Aquality(90)%2F&w=3840&q=75)

## 导读

在当今日益复杂的数据格局中，持续 profiling 已成为深入洞察应用资源使用情况的关键能力。Grafana Labs 现在通过在 [Grafana 10.3](https://grafana.com/blog/2024/01/23/grafana-10.3-release-canvas-panel-updates-multi-stack-data-sources-and-more/?pg=combining-tracing-and-profiling-for-enhanced-observability-introducing-span-profiles&plcmt=in-text) 中引入 Span Profiles，进一步推进这一领域。（全文分 3 个小节展开。）

---

Span Profiles 特性代表了 profiling 方法学上的一次重大转变，让链路与 profiling 两类数据都能得到更深入的分析。传统的持续 profiling 提供的是固定间隔上系统范围的视图；相比之下，Span Profiles 针对应用内特定的执行范围（例如单个请求或某个特定 trace span）提供聚焦的、动态的分析。

这一转变带来了更细粒度的性能视图，通过把 profile 与链路直接关联，增强 profile 的可用性，从而全面理解应用行为。由此，工程团队可以更高效地识别并解决性能瓶颈。

在 Grafana Labs 内部使用这种「从链路到 profile」的集成方式第一个月，我们把 CPU 利用率提升了 4 倍、把对对象存储的 API 调用减少了 3 倍，并降低了成本（详见下文）—— 所以我们非常兴奋地把这个特性介绍给社区！

## 与 Grafana 的链路视图集成：无缝体验

借助 Span Profiles，你可以揭示执行范围*内部*的具体性能细节。例如，你不只知道某个 span 花了 400ms，还能知道那 400ms 里*具体在跑什么代码*。

%3Aquality(90)%2F&w=3840&q=75)

这种有针对性的方式让你能以远高于以往的粒度剖析性能指标。通过聚焦单个请求或 trace span，Span Profiles 提供一个直通应用性能最关键部分的窗口。

Span Profiles 与 Grafana 的[链路视图](https://grafana.com/docs/grafana/latest/explore/trace-integration/?pg=blog&plcmt=body-txt/#trace-view)集成，为用户带来无缝体验。你现在可以从高层的链路概览轻松切换到对某个特定 trace span 的深入分析。这个特性还用可执行的洞察丰富了链路数据，让性能调优更快、更有效。

## Span Profiles 的业务价值：效率与成本节省

引入 Span Profiles 不只是技术上的跃升，这个特性同样有着很好的业务与 ROI 论证。

通过让团队更快识别并解决性能问题，Span Profiles 减少了花在排障上的时间与资源。这种效率带来显著的成本节省，使 Span Profiles 成为既优化应用性能、又降低运营成本的有价值工具。

### Grafana Labs 内部的一个真实案例

为了说明 Span Profiles 的业务价值，这里举一个我们在 Grafana Labs 内部使用该特性的例子。

几个月前，[Grafana Pyroscope](https://grafana.com/oss/pyroscope/?pg=combining-tracing-and-profiling-for-enhanced-observability-introducing-span-profiles&plcmt=in-text) 背后的团队 —— 这个开源持续 profiling 数据库支撑着 [Grafana Cloud Profiles](https://grafana.com/products/cloud/profiles-for-continuous-profiling/?pg=combining-tracing-and-profiling-for-enhanced-observability-introducing-span-profiles&plcmt=in-text) —— 在数据库架构中加入了我们的 [compactor 组件](https://grafana.com/docs/pyroscope/latest/reference-pyroscope-architecture/components/compactor/?pg=blog&plcmt=body-txt)，带来了显著的性能与成本收益。compactor 通过合并 block 提升查询性能并减少长期存储占用。它在为每个 tenant 把多个 block 压成一个优化 block 的过程中扮演关键角色，这不仅降低存储成本，还加快查询速度。

%3Aquality(90)%2F&w=3840&q=75)

然而，compaction 流程的复杂性 —— 包括垂直压缩与水平压缩、以及 split-and-merge 策略等多个阶段 —— 带来了一些挑战。主要挑战围绕性能瓶颈。例如在高强度的 compaction 操作期间，可能出现显著的 CPU 与内存使用尖峰，以及对存储 IO 的需求上升，从而可能影响整体系统稳定性。此外，为大规模 compaction 任务管理和优化资源极为复杂，在拥有大 tenant 的集群中尤其如此。这正是 Span Profiles 展现其独特优势之处。

通过对每次 compaction 运行做细致的 profiling，Span Profiles 直接在链路视图内给出了各函数的 CPU 使用情况。这种由链路视图赋予上下文的细粒度，提供了关键信息，例如瓶颈出现在 compaction 流程的哪些具体阶段，以及每次 compaction 影响了哪些用户。

%3Aquality(90)%2F&w=3840&q=75)

例如，我们发现 level 1 compaction 因为 profiling 符号而成为主要瓶颈，并识别出每次运行中过度的 block 同步是另一个问题。掌握这些数据后，我们对 compaction 算法做了有依据的调整。**影响立竿见影且显著：compaction 时间缩短 4 倍，我们对对象存储的 API 调用减少 3 倍。**

%3Aquality(90)%2F&w=3840&q=75)

如果只看 GET 请求的减少，节省也相当可观。以 Google Cloud Storage Class B/GET 成本计算，这些调整带来了每月约 8,000 美元的节省（计算方式：每次 GET 请求 $0.0004 \* 节省 400 次请求 \* 60 分钟 \* 24 小时 \* 31 天）。

## 用 Span Profiles 提升你的 profiling 能力

Span Profiles 特性标志着应用 profiling 的新篇章。通过对特定执行范围提供细致洞察，它革新了性能问题被识别与解决的方式。

Span Profiles 现已在 [Grafana Cloud](https://grafana.com/docs/grafana-cloud/?pg=blog&plcmt=body-txt) 与 [Grafana 10.3](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-3/?pg=blog&plcmt=body-txt) 中提供。想进一步了解这个特性，可以查阅我们的[技术文档](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/data-sources/tempo/configure-tempo-data-source/?pg=combining-tracing-and-profiling-for-enhanced-observability-introducing-span-profiles&plcmt=in-text#trace-to-profiles)，以及以下上手资源：

- [配置 Pyroscope 以发送 profiling 数据](https://grafana.com/docs/pyroscope/latest/configure-client/?pg=blog&plcmt=body-txt)
- 配置客户端包以关联链路与 profile：[Go](https://github.com/grafana/otel-profiling-go)、[Ruby](https://github.com/grafana/otel-profiling-ruby) 与 [Java](https://github.com/grafana/otel-profiling-java)
- [配置 Tempo 以发现关联的链路与 profile](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/data-sources/tempo/configure-tempo-data-source/?pg=blog&plcmt=body-txt)

下图把 Span Profiles 的数据关联机制画出来：

```
  应用进程（被 Pyroscope SDK + otel-profiling 插桩）
  ┌───────────────────────────────────────────────────────────┐
  │  一次请求的执行                                             │
  │  ├── span A（400ms）  ── span_id = 7f3a…  ← 打上标记        │
  │  │     └── 函数 a() 35%                                    │
  │  │     └── 函数 b() 50%   ← profile 采样按 span_id 分桶     │
  │  │     └── 函数 c() 15%                                    │
  │  └── span B（ 20ms）                                        │
  └───────────────┬────────────────────────────┬──────────────┘
                  │ traces                     │ profiles
                  ▼                            ▼
          ┌───────────────┐            ┌───────────────┐
          │     Tempo     │            │   Pyroscope   │
          └───────┬───────┘            └───────┬───────┘
                  │  Grafana 按 span_id 关联     │
                  └────────────┬───────────────┘
                               ▼
              Grafana 链路视图：点开某个 span
              → 直接看到那 400ms 里的函数级 CPU 火焰图
```

传统 profiling 是按时间窗口切片的，Span Profiles 是按 `span_id` 切片的 —— 这是它能回答「这个 span 里到底在跑什么代码」的根本原因。

> 💡 **译注**：传统持续 profiling 是按固定间隔（如每 10 秒）对全进程采样，得到的火焰图回答的是「这一分钟内进程把 CPU 花在哪」。Span Profiles 的做法是让 SDK 在采样时把当前的 `span_id` 也带上，于是每条样本都能归属到具体请求或 span 上；Grafana 再按 `span_id` 把 Pyroscope 的数据与 Tempo 的链路对应起来。这解释了两点：一是为什么必须同时装 Pyroscope SDK 与 `otel-profiling-*` 这类桥接包，二是为什么它只在有链路上下文的代码路径上有效 —— 后台异步任务如果没有活跃 span，就归属不到任何 span 上。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手持续 profiling、指标、日志、链路与仪表盘最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 影响立竿见影且显著：compaction 时间缩短 4 倍，我们对对象存储的 API 调用减少 3 倍
- 例如，你不只知道某个 span 花了 400ms，还能知道那 400ms 里具体在跑什么代码
- Grafana Labs 现在通过在 Grafana 10.3 中引入 Span Profiles，进一步推进这一领域

**行文脉络**

- 与 Grafana 的链路视图集成：无缝体验
- Span Profiles 的业务价值：效率与成本节省
- 用 Span Profiles 提升你的 profiling 能力

*（本段由正文结构与核心要点自动整理。）*

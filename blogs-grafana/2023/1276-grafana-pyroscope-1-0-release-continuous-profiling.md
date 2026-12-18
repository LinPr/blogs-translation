# Grafana Pyroscope 1.0 发布：面向现代开源可观测性栈的持续性能分析

> 原文标题：Grafana Pyroscope 1.0 release: continuous profiling for a modern open source observability stack
> 原文链接：https://grafana.com/blog/grafana-pyroscope-1-0-release-continuous-profiling/
> 发布日期：2023-08-30

---


## 核心要点

- 看到过 PB 级的摄入速率，对全球超过 50,000 个应用实例做性能分析，每秒超过 6,000 个不同 profile
- Grafana Cloud Profiles 在所有套餐都可加购，包括我们慷慨的永久免费计划（含 50GB profiles）
- 今天我们很自豪地分享合并后项目的首个版本：Grafana Pyroscope 1.0 是最高效、最可扩展的开源性能分析数据库，既提供低开销的客户端插桩，也提供可靠的服务器端能力
- 升级到 Grafana Pyroscope 1.0 只需几步，无论你是从 Phlare 迁移还是从旧版 Pyroscope 升级
- 1. 把配置从旧格式迁移到新格式

## 导读

2021 年推出 Pyroscope 时，我们有一个清晰的目标：给开发者一个强大的开源持续性能分析（continuous profiling）工具，用于采集、存储与分析 profiling 数据。Grafana Labs 也怀着类似的目标发布了 Grafana Phlare——一个水平可扩展、高可用的开源 profiling 方案，灵感来自 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)、[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 与 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 这些数据库。（全文分 4 个小节展开。）

---

我们意识到这两个开源项目的优势正好互补，于是在 3 月，[Pyroscope 加入了 Grafana Labs](https://grafana.com/blog/2023/03/15/pyroscope-grafana-phlare-join-for-oss-continuous-profiling/?pg=blog&plcmt=body-txt)。此后我们一直在努力把这两个持续性能分析项目的精华汇入同一个工具——现在叫 [Grafana Pyroscope](https://grafana.com/oss/pyroscope/?pg=blog&plcmt=body-txt)——让开发者能更深入地看到自己代码的资源使用情况。

今天我们很自豪地分享合并后项目的首个版本：Grafana Pyroscope 1.0 是最高效、最可扩展的[开源性能分析数据库](https://github.com/grafana/pyroscope)，既提供低开销的客户端插桩，也提供可靠的服务器端能力。

## 用 Grafana Pyroscope 1.0 做持续性能分析：低开销下经验证的规模

Grafana Pyroscope 1.0 是为摄入、存储与查询**任何**规模、**任何**项目的工作负载而构建的。我们做过充分测试，看到过 PB 级的摄入速率，对全球超过 50,000 个应用实例做性能分析，每秒超过 6,000 个不同 profile。

我们还做了更多分析，确保客户端工具高效工作，不会在你的应用中造成任何可感知的开销。

> 💡 **译注**：文中「50,000 个应用实例 / 每秒 6,000 个 profile」这两个数字，值得换算一下才能体会它的量级，以及它为什么必须靠「合并项目」才能做到：
>
> ```
>   持续性能分析的采样模型
>
>   每个实例 ── 每 10 秒采一次 ──▶ 一个 profile 快照
>                （默认配置常见值）
>
>   假设：50,000 实例 × 1/10s = 5,000 profiles/s   ← 正好对上文中 6,000/s 的口径
>
>   每个 profile 里是什么？
>
>   ┌─────────────────────────────────────────┐
>   │ 调用栈 + 每帧的样本计数                   │
>   │                                          │
>   │   main                       ████ 40%   │
>   │   └─ handleRequest           ███  30%   │
>   │      ├─ queryDB              ██   20%   │
>   │      └─ render               █     10%  │
>   └─────────────────────────────────────────┘
>                                            ↑
>                        这些「火焰图数据」要按时间存下来，
>                        才能回答「昨天 14:00 那次变慢是哪个函数」
> ```
>
> 这解释了为什么必须是「数据库」而不是「一个能看火焰图的页面」：
>
> | 需求 | 对存储的要求 |
> |------|------------|
> | 看「现在」哪里慢 | 只需最近几分钟，内存里都行 |
> | 看「上周二发布后」哪里变慢 | 需要**长期保留 + 按时间范围查询** |
> | 跨实例比较「只有这一个 pod 慢」 | 需要按标签（service/pod/region）索引 |
> | 存储成本要可控 | 必须压缩、必须能下采样（downsampling） |
>
> Pyroscope 和 Phlare 各自解决了一部分：Pyroscope 强在客户端插桩与易用性、Phlare 强在水平扩展的存储与查询架构（借鉴 Loki/Mimir/Tempo 的对象存储 + 索引思路）。二者合并的意义，是把「低开销采集」和「能撑住 PB 级」这两件本来分别成立的事，放进同一条数据通路里——**否则低开销采集会把数据堆在一个撑不住的存储上，而可扩展的存储会缺一个足够轻的采集端**。
>
> 另一个容易被忽略的数字是「**不造成任何可感知的开销**」。持续性能分析与传统 profiler 的根本区别就在这里：传统 profiler 是「我要排查，所以开 30 秒」；持续性能分析是「一直开着」。一直开着的代价必须足够小，小到可以忽略，否则它本身就成了要被排查的性能问题。常见的控本手段包括：
>
> - **采样而非全量**：每次只看 CPU 几十毫秒的栈，而不是全程跟踪。
> - **降频聚合**：客户端先按秒级聚合成火焰图，再上传，而不是上传原始样本。
> - **按需开启/关闭**（文中 roadmap 里提到的 "ad hoc profiling"）：平时低频，出问题时临时拉高。
>
> 顺带说，这也解释了 roadmap 里「profiling × tracing 集成」为什么是最被期待的特性：**profiling 告诉你「哪个函数在烧 CPU」，tracing 告诉你「哪个请求在烧 CPU」，两者缺一半都定位不到人**。把 span 和 profile 帧关联起来（他们已有 POC），等于让火焰图上的每一块都能点进具体的 trace。

## 如何升级到 Grafana Pyroscope 1.0

升级到 Grafana Pyroscope 1.0 只需几步，无论你是从 Phlare 迁移还是从旧版 Pyroscope 升级。对许多人来说，升级就像这样简单：

1. 把配置从旧格式迁移到新格式。（旧配置通常在 `/etc/pyroscope/server.yml`，新配置在 `/etc/pyroscope/config.yaml`。）所有配置参数的详细说明在[这里](https://grafana.com/docs/pyroscope/next/configure-server/reference-configuration-parameters/?pg=blog&plcmt=body-txt)。
2. 把 Docker 镜像从 `pyroscope/pyroscope` 升级到 `grafana/pyroscope`。新镜像的链接在[这里](https://hub.docker.com/r/grafana/pyroscope)。
3. 删除旧数据（通常在 `/var/lib/pyroscope`）。

话虽如此，由于每个人的配置都有点不同，无论你从 Phlare 还是旧版 Pyroscope 迁移，我们建议查阅我们的[升级指南](https://grafana.com/docs/pyroscope/latest/upgrade-guide/?pg=blog&plcmt=body-txt)。

## Grafana Pyroscope 的路线图

我们把 Grafana Pyroscope 1.0 这个版本视为一个里程碑，因为它为项目建立了坚实的基础——为可扩展性、以及与其他遥测信号的互操作性而构建。过去几年我们学到的是：持续性能分析只有在能轻松与日志、指标、追踪及其他可观测性数据关联时，才提供最大的价值。

为此，对我们 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中全托管可观测性栈的用户，我们还加入了 [Grafana Cloud Profiles](https://grafana.com/products/cloud/profiles-for-continuous-profiling/?pg=blog&plcmt=body-txt)——由 Pyroscope 驱动的托管持续性能分析方案。Grafana Cloud Profiles 在所有套餐都可加购，包括我们慷慨的永久免费计划（含 50GB profiles）。

既然 Pyroscope 1.0 已发布，我们要回头处理一些社区请求——这些请求在合并期间被搁置，以便更好地达成上述目标。（感谢你们的耐心！）以下是一些最常见的请求与即将到来的事项：

### 改进的性能分析工作流

我们的目标是在 Pyroscope 新基础之上，加入把 profiling 原生嵌入你日常工作流的功能。这意味着要加入这类特性：GitHub PR 中的火焰图 diff、金丝雀部署、profile 引导优化（PGO）、把 profiling 与 [Grafana k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 这类负载测试工具集成，以及与 VS Code 这类可视化编辑器集成。

### OpenTelemetry 原生 profiling

并不只有 Pyroscope 意识到对持续性能分析数据的需求在增长。自 [2020 年最初的 profiling 提案 issue](https://github.com/open-telemetry/oteps/issues/139)以来，OpenTelemetry 也一直在推进 OTel 原生的 profiling。我们一直在与 OpenTelemetry profiling SIG 积极协作并贡献，计划确保 profiling 与 OpenTelemetry 在日志、指标、追踪上的模式无缝对齐。我们的目标不只是让 Pyroscope server 能摄入这种新格式，还要把我们在客户端插桩上的进展贡献出去。

### Profiling × tracing 集成

我们已经做了一个有趣的 POC，把 [profiling 与 OTel trace span 关联起来](https://github.com/grafana/otel-profiling-go)，这一直是我们被要求最多的特性之一。我们计划把这做成 Pyroscope 1.0+ 的关键特性。

### 更细粒度的客户端管理

在「如何在应用内加入与管理 profiling」这件事上，我们还有很多可做。我们正在改进客户端 SDK，加入更多实时的 agent 管理能力，比如采样控制、临时性能分析能力（可以随时打开/关闭 profiler）、替代插桩选项（更多 pull 模式支持）等。

### 用 eBPF 实现高效 profiling

我们大幅改进了 [eBPF 集成](https://grafana.com/docs/pyroscope/next/configure-client/grafana-agent/ebpf/?pg=blog&plcmt=body-txt)，经过大量内部测试与社区反馈，我们对 eBPF 可能如何改变 profiling 的方式感到兴奋。我们的 eBPF 集成对某些语言（比如 Golang）已经强得惊人，我们正在努力让它对另一些语言（比如 Python、Java 与 .NET）更稳健。

### 持续性能分析的培训与学习模块

我们理解，对某些用户来说，火焰图与持续性能分析数据上手时可能令人生畏。我们不仅计划提供更多外部指南与案例研究，还会在 UI 中加入更多产品内解释与走查，以提升可用性。

## 为现代可观测性栈加上持续性能分析

Grafana Pyroscope 的设计目标是直接嵌入你现有的工作流，为你的日志、指标、追踪、负载测试等加上关键且**可行动**的上下文。用 Pyroscope，你不只是采集和看到性能数据；你获得的是关于**如何**用它优化基础设施开支、简化调试、提升应用性能的深入理解。

和我们一起继续演进与改进 Grafana Pyroscope 1.0 的持续性能分析！我们很想听听你的想法与反馈。你可以在 [GitHub](https://github.com/grafana/pyroscope) 上联系 Pyroscope 团队，或在 [Grafana Labs 社区 Slack](https://slack.grafana.com/?pg=grafana-pyroscope-1-0-release-continuous-profiling&plcmt=in-text) 的 #pyroscope 频道找我们。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手持续性能分析、指标、日志、追踪与仪表盘最简单的方式。我们有慷慨的永久免费额度，包含 50GB profiles，以及每月 3 个活跃用户可用的 10k 指标、50GB 日志与 50GB 追踪。* *[今天就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 看到过 PB 级的摄入速率，对全球超过 50,000 个应用实例做性能分析，每秒超过 6,000 个不同 profile
- Grafana Cloud Profiles 在所有套餐都可加购，包括我们慷慨的永久免费计划（含 50GB profiles）
- 今天我们很自豪地分享合并后项目的首个版本：Grafana Pyroscope 1.0 是最高效、最可扩展的开源性能分析数据库，既提供低开销的客户端插桩，也提供可靠的服务器端能力

**行文脉络**

- 用 Grafana Pyroscope 1.0 做持续性能分析：低开销下经验证的规模
- 如何升级到 Grafana Pyroscope 1.0
- Grafana Pyroscope 的路线图
- 为现代可观测性栈加上持续性能分析

*（本段由正文结构与核心要点自动整理。）*

# Grafana Beyla：这个开源 eBPF 自动插桩工具的新进展与下一步

> 原文标题：Grafana Beyla: what’s new and what’s next for the open source eBPF auto-instrumentation tool
> 原文链接：https://grafana.com/blog/grafana-beyla-whats-new-and-whats-next-for-the-open-source-ebpf-auto-instrumentation-tool/
> 发布日期：2024-11-15

---


## 核心要点

- 在只跟踪 HTTP 和 gRPC 协议的 1.0 发布之后，我们新增了对 HTTP2、SQL、Redis 和 Kafka 的支持，让 Beyla 成为有用得多的可观测性工具
- 话虽如此，我们在这个方向做了大量创新和研究，预期能在即将到来的 2.0 发布中提供完整、通用的分布式 trace 支持
- 如果只能挑一件，我会说围绕 Beyla 建立一个开源社区是我们自一年前 1.0 发布以来最大的成就
- 这正是我在 KubeCon North America 2024 演讲[「所以你想用 eBPF 写内存？
- 」](https://colocatedeventsna2024.sched.com/event/9558b23bd7be09b47b60ecf8c7defd7c)的主题

## 导读

距 Grafana Labs 宣布 [Grafana Beyla 正式 GA](https://grafana.com/blog/2023/11/14/grafana-beyla-1.0-release-zero-code-instrumentation-for-application-telemetry-using-ebpf/?pg=grafana-beyla-whats-new-and-whats-next-for-the-open-source-ebpf-auto-instrumentation-tool&plcmt=in-text)已经一年了。Beyla 是我们的开源 OpenTelemetry 与 Prometheus eBPF 自动插桩工具，帮助你轻松开启应用可观测性。（全文分 2 个小节展开。）

---

作为 Beyla 的维护者，我想花点时间回顾一下自那以后我们在 [Grafana Beyla](https://grafana.com/oss/beyla-ebpf/?pg=blog&plcmt=body-txt) 上取得的成果、在生产环境支撑一个 eBPF 工具中学到的东西，以及整体而言这段旅程有多令人兴奋。

## 回顾：Beyla 取得的成果

### 我们成长出一个社区

做这个项目的感觉几乎像在 Grafana Labs 内部跑一家创业公司。但经过近两年的工作，我真的不把 Beyla 只看作 Grafana 的项目。我们的外部贡献者比 Grafanista 多十倍，其中很多外部贡献显著塑造了今天的 Beyla。例如，David Ashpole 贡献了[补丁](https://github.com/grafana/beyla/pull/741)，让 Beyla 能以最小权限集运行；Khushi Jain 贡献了 [Beyla Helm chart](https://github.com/grafana/beyla/pull/642)——这是目前人们安装 Beyla 最常见的方式；Darek Barecki 为我们的网络可观测性组件贡献了[方向探测代码](https://github.com/grafana/beyla/pull/883)。

如果只能挑一件，我会说围绕 Beyla 建立一个开源社区是我们自一年前 [1.0 发布](https://grafana.com/blog/2023/11/14/grafana-beyla-1.0-release-zero-code-instrumentation-for-application-telemetry-using-ebpf/?pg=grafana-beyla-whats-new-and-whats-next-for-the-open-source-ebpf-auto-instrumentation-tool&plcmt=in-text)以来最大的成就。我们非常感谢社区成员带来新鲜的想法与视角，以及报告 bug！

### 我们让应用指标与服务图指标变得简单

从第一天起，Beyla 就同时支持指标和 trace，但指标才是 Beyla 真正闪光的地方。凭借多进程支持和语言无关的可观测性方案，Beyla 已成为轻松上手 [OpenTelemetry](https://opentelemetry.io/) 的首选工具。从终端用户的角度看，他们只需把 Beyla 加进集群，就能立刻获得应用运行状况的可见性。

在只跟踪 HTTP 和 gRPC 协议的 1.0 发布之后，我们新增了对 HTTP2、SQL、Redis 和 Kafka 的支持，让 Beyla 成为有用得多的可观测性工具。我们开始跟踪网络与连接指标，这使用户能构建服务图（service graph）方案。我们努力挑选合适的默认值，在易用性与「生成过多指标」之间取得平衡。

经过这些努力后，看到今年早些时候[整个 OpenTelemetry Demo 仅用一个 Beyla daemonset 部署就完成了插桩](https://grafana.com/events/observabilitycon/2024/opentelemetry-grafana-alloy-beyla-demo-of-instrumentation-ingestion/?pg=grafana-beyla-whats-new-and-whats-next-for-the-open-source-ebpf-auto-instrumentation-tool&plcmt=in-text)，感觉非常好。那一个 Beyla 实例为 [OpenTelemetry Demo](https://opentelemetry.io/ecosystem/demo/) 中实现各服务所采用的所有不同技术与协议生成了服务级应用指标。我们测试 OpenTelemetry Demo 的方式是：剥掉所有现有的插桩代码和监控服务，只保留未插桩的裸应用之间互相通信。

下面这张截图展示了 Beyla 直接为 OpenTelemetry Demo 的 Checkout 服务生成的 [RED（rate、error、duration）指标](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/best-practices/?pg=grafana-beyla-whats-new-and-whats-next-for-the-open-source-ebpf-auto-instrumentation-tool&plcmt=in-text#red-method)，以及服务图指标。

这里展示的是 [Asserts RCA（根因分析）Workbench](https://grafana.com/docs/grafana-cloud/monitor-applications/asserts/troubleshoot-infra-apps/workbench/?pg=grafana-beyla-whats-new-and-whats-next-for-the-open-source-ebpf-auto-instrumentation-tool&plcmt=in-text)，它利用由单个 Beyla 插桩实例生成的网络指标与应用指标之间的数据关联。

#### 指标……搞定。那分布式 trace 呢？

我们把指标做简单了，但分布式 trace 支持一直比较有限，这在客户支持上是一段很有意思的经历。用户期望上手分布式 trace 和上手指标一样简单。为什么不呢？

eBPF 有一些怪癖，使得「向用户态内存写入」很难实现，而 trace context propagation 恰恰需要写内存的能力。这正是我在 KubeCon North America 2024 演讲[「所以你想用 eBPF 写内存？」](https://colocatedeventsna2024.sched.com/event/9558b23bd7be09b47b60ecf8c7defd7c)的主题。话虽如此，我们在这个方向做了大量创新和研究，预期能在即将到来的 2.0 发布中提供完整、通用的分布式 trace 支持。通用分布式 trace 所需的大部分补丁已经进入我们的代码库，所以很快它们就会默认开启并得到完整支持。

### 我们学会了如何规模化、如何把 eBPF 部署到生产环境

#### 大集群里资源利用率很要紧

1.0 虽然能跑，但在资源利用率上并没有完全优化。为了能在 Grafana Labs 的生产环境中部署 Beyla，我们做了大量内存与处理优化。为每一个被插桩的应用都部署 eBPF 探针永远不可能扩展，所以我们得学会共享一切——从 eBPF memory map 到实际的探针。

#### eBPF 的限制可能很棘手

有时，某些 eBPF 特性的限制埋在很难找到的文档里，于是我们吃了几次亏才学到——例如[内核 return 探针](https://docs.kernel.org/trace/kprobes.html)是受限的、不能依赖；而在会移动栈的应用上设置[用户态 return 探针](https://docs.kernel.org/trace/uprobetracer.html)会导致应用崩溃。在 eBPF 里实现同一件事有很多种方法，正确的做法会随时间和你不断增长的功能集而变化。

#### 用户在意 eBPF 的权限

eBPF 在某些圈子里名声不好，因为普遍认为它需要超级用户权限、特权容器或等同于系统管理员权限。这早已不是事实，然而成见有时很难改变。

在构建 eBPF 工具时，图省事的做法就是把一切跑在特权容器里或以超级用户权限运行。然而很多用户在生产环境里无法接受特权容器，而且他们是对的——那是安全风险。

我们花了很多功夫，把代码和功能组织成「永远只申请最小权限」的样子，并在某些权限未授予 Beyla 时优雅降级。

## 展望：Beyla 的下一步

我们为过去一年建立的社区感到自豪，未来也有宏大的计划。以下是我们在做的几件事。

### 借助 OpenTelemetry eBPF Profiler

看到 [OpenTelemetry eBPF profiler](https://github.com/open-telemetry/opentelemetry-ebpf-profiler) 取得的惊人进展，我们非常激动。这个新工具是众多贡献者协作的成果，是朝着把 profiling 确立为[核心 OpenTelemetry signal](https://opentelemetry.io/blog/2024/profiling/)迈出的重要一步。它为整合 trace 与 profile 打下坚实基础，使我们无需手动插桩就能提供更深、到代码级的洞察。

我们相信把 trace 与 profile 结合起来是可观测性的未来。Profiling 提供的上下文堆栈跟踪是对 trace 的补充，能给出比手动添加 span 更精确的洞察。毕竟，无论你加了多少 trace 点，在定位慢事务根因时总会缺那么一个。

下图示意 Beyla 1.x 与规划中的 2.0 在信号覆盖上的变化：

```
  Beyla 1.x（当前）
  ┌──────────────────────────────────────────────────────┐
  │  eBPF 探针（共享 map / 共享 probe）                    │
  │   ├─ HTTP / HTTP2 / gRPC  ──▶ RED 指标 ✅             │
  │   ├─ SQL / Redis / Kafka ──▶ 客户端指标 ✅            │
  │   ├─ 网络 / 连接指标      ──▶ service graph ✅        │
  │   └─ 分布式 trace         ──▶ 有限支持 ⚠  （写内存受限）│
  └──────────────────────────────────────────────────────┘

  Beyla 2.0（规划）
  ┌──────────────────────────────────────────────────────┐
  │  eBPF 探针                                            │
  │   ├─ 指标 / service graph        ✅ 保持               │
  │   ├─ 通用分布式 trace（默认开启）✅ 新增               │
  │   ├─ OTel eBPF Profiler ──▶ profile 与 trace 关联 ✅   │
  │   └─ 五大语言增强（Java/.NET/Node/Python/Go）✅        │
  │        └─ 例：JVM runtime 指标，无需 agent            │
  └──────────────────────────────────────────────────────┘
             │
             ▼
        OTLP / Prometheus ──▶ Grafana Cloud / LGTM
```

### 更好地支持排名前五的编程语言

Beyla 的强项一直是能为任何编程语言写的应用插桩。我们不想偏离这个重点。不过我们确实打算为 Web 服务开发者最常用的[排名前五的编程语言](https://www.tiobe.com/tiobe-index/)（Java、.NET、NodeJS、Python 和 Go）增加更好的语言支持。这将让我们能进一步丰富 Beyla 开箱即用的洞察。例如，我们希望能在不启用任何 JVM agent 或日志的前提下，提供基础的 JVM runtime 指标。

总而言之，我们真的为 Grafana Beyla 过去一年的演进感到兴奋。感谢所有为这个开源项目做出贡献的社区成员——我们期待接下来的发展！

> 💡 **译注**：这篇里最值得记住的因果关系是「为什么指标容易、trace 难」。指标是从旁观察：Beyla 在内核侧抓包的收发时间戳，自己算得出计数和耗时，压根不需要碰进程内存。而 trace 要求把上游的 trace ID 注入下游请求头——这需要在被跟踪进程的用户态地址空间里改写数据，而 eBPF 对写用户内存有严格限制（这也是文中提到的 BPF arena 等特性的动机）。所以 Beyla 的 trace 支持不是「功能没做完」，而是受底层机制约束。理解这一点，也就理解了为什么 2.0 的关键词是「写内存」。

---

## 总结

**关键结论**

- 在只跟踪 HTTP 和 gRPC 协议的 1.0 发布之后，我们新增了对 HTTP2、SQL、Redis 和 Kafka 的支持，让 Beyla 成为有用得多的可观测性工具
- 话虽如此，我们在这个方向做了大量创新和研究，预期能在即将到来的 2.0 发布中提供完整、通用的分布式 trace 支持
- 如果只能挑一件，我会说围绕 Beyla 建立一个开源社区是我们自一年前 1.0 发布以来最大的成就

**行文脉络**

- 回顾：Beyla 取得的成果
- 展望：Beyla 的下一步

*（本段由正文结构与核心要点自动整理。）*

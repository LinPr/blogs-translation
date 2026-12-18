# 为什么 OpenTelemetry 插桩既需要 eBPF 也需要 SDK

> 原文标题：Why OpenTelemetry instrumentation needs both eBPF and SDKs
> 原文链接：https://grafana.com/blog/why-opentelemetry-instrumentation-needs-both-ebpf-and-sdks/
> 发布日期：2025-12-18

---


## 核心要点

- 例如，如果你看到一条 HTTP 状态码为 500 的分布式 trace，就可以按 trace ID 过滤日志，查看在该 trace 上下文中记录的所有错误
- 为避免冲突，你必须在 spans 上设置资源属性 span.metrics.skip=true，以跳过 metrics 生成
- SDK 提供"单笔事务的深层细节"，eBPF 提供"全量请求的无偏基线"，两者刻意分工，避免同一指标被算两遍
- 不过，当你采用"eBPF 负责基线 metrics、SDK 负责 tracing"的混合方案时，就不需要再从 span 生成 metrics 了
- 因此，你可以给 SDK 配置一个合理的头部采样率来降低对应用性能的影响

## 导读

所以，虽然 eBPF tracing 对 Go 这类语言很出色，但通用的最佳实践仍然是用 SDK 做 tracing。不过，当你采用"eBPF 负责基线 metrics、SDK 负责 tracing"的混合方案时，就不需要再从 span 生成 metrics 了。因此，你可以给 SDK 配置一个合理的头部采样率来降低对应用性能的影响。（见上面第 3 条理由。）（全文分 4 个小节展开。）

---

### 2. 应用日志中的 trace 上下文

一些 SDK 提供了这样的能力：如果某行日志是在服务器处理网络请求期间打出的，就自动给该行日志补上 trace ID。这对调试非常有用。例如，如果你看到一条 HTTP 状态码为 500 的分布式 trace，就可以按 trace ID 过滤日志，查看在该 trace 上下文中记录的所有错误。

这一特性目前只有 SDK 提供，eBPF 插桩做不到。

### 3. 运行时 metrics

SDK 提供运行时的专有 metrics，比如 JDK 的堆使用量与垃圾回收活动指标。这些 metrics 补齐了 eBPF 插桩提供的进程级 metrics。

## eBPF 与 SDK 结合在实践中如何工作

把 eBPF 与 SDK 结合起来相对简单。OBI 和 Beyla 会自动检测 SDK，并避免信号重复。如果 SDK 向某个 OTLP endpoint 推送 spans，eBPF 工具就会关掉自己的 tracing 功能。如果 SDK 向某个 OTLP endpoint 推送 metrics，eBPF 工具就会关掉 [OpenTelemetry 语义约定](https://opentelemetry.io/docs/concepts/semantic-conventions/)中定义的所有 metrics，因为这些由 SDK 提供。eBPF 插桩仍会提供 span metrics、service graph metrics、network metrics 和 process metrics。

不过有一个注意点：如果 Grafana Tempo 或 OpenTelemetry Collector 从 spans 生成 metrics，而同时又由 eBPF 插桩直接提供这些 metrics，就会产生冲突。为避免冲突，你必须在 spans 上设置资源属性 `span.metrics.skip=true`，以跳过 metrics 生成。

所以，当你用 SDK 为某个服务做 tracing 插桩时，设置以下环境变量：

`OTEL_RESOURCE_ATTRIBUTES="span.metrics.skip=true"`

这是一个标准 OpenTelemetry 环境变量，所有 SDK 都支持。SDK 会把该资源属性加到 trace 数据上，使 metrics 生成器跳过这些 span 的 metrics 生成。

下图示意混合模式下各信号由谁负责：

```
  ┌──────────────────────────────────────────────────────┐
  │                    应用进程                          │
  │  ┌────────────────┐        ┌───────────────────────┐ │
  │  │ SDK（业务/语言层）│      │ 内核 eBPF（网络层）   │ │
  │  │  · traces      │        │  · span metrics       │ │
  │  │  · 日志+traceID │        │  · service graph      │ │
  │  │  · 运行时指标   │        │  · network / process  │ │
  │  └───────┬────────┘        └───────────┬───────────┘ │
  └──────────┼─────────────────────────────┼─────────────┘
             │ span.metrics.skip=true      │ 无采样偏差
             ▼                             ▼
        Tempo（深度 trace）          Mimir（基线 metrics）
```

SDK 提供"单笔事务的深层细节"，eBPF 提供"全量请求的无偏基线"，两者刻意分工，避免同一指标被算两遍。

### 为什么可以跳过 SDK trace 的 span metrics 生成

上面这个配置步骤常常引出一个重要问题：如果我们禁用了基于 SDK trace 的 span metrics，会不会失去可见性？简短的回答是：不会。在混合模式下，禁用 SDK trace 的 span metrics 生成并不会减少可观测性覆盖。

eBPF 插桩直接提供 span metrics 和 service graph metrics，且不依赖 trace 采样。由于它在网络层和内核层工作，它能观察到所有请求，产出无偏的基线 metrics，反映系统中实际发生的事。

SDK 最适合用于深层的事务性洞察。它们提供高保真的 trace，带有丰富的语义与库级上下文，适合调试与根因分析，而不是用来生成基线 metrics。

如果确实需要应用级 metrics，许多 SDK 可以直接发出语义约定 metrics。这些 metrics 是显式的、与采样无关，但并非在所有运行时上都一致可用，也无法提供服务图 metrics——而这正是 eBPF 能稳定提供的覆盖。

## 其他关键考虑

### 用 OpenTelemetry API 为你的业务逻辑插桩

有了 eBPF 插桩提供全面基线 metrics、SDK 提供深层事务洞察，你的插桩策略已经处在一个不错的位置。

然而，在代码中显式调用 OpenTelemetry API 来暴露业务逻辑层面的洞察，会让你的插桩体验更进一步，并能显著简化根因分析。

自动插桩只能捕获技术层面的洞察，比如状态码或耗时；它无法判断被插桩服务的意图。显式给业务逻辑插桩可以提供这种上下文。例如，如果一家网店提供多种支付方式，你可以加一个 counter metric 按支付方式统计支付总数。此外，你还可以加一个 span 属性，给分布式 span 标记所选支付方式。

所以，一旦你把插桩层级中较低的层覆盖好了，我们建议添加自定义 metrics，让业务逻辑变得可观测。

### 与 Grafana Cloud 的集成

我们最近推出了 [Instrumentation Hub](https://grafana.com/blog/instrumentation-hub-a-guided-scalable-way-to-roll-out-your-observability-coverage-without-losing-control/?pg=why-opentelemetry-instrumentation-needs-both-ebpf-and-sdks&plcmt=in-text)，一个用于远程发现与选择性自动插桩的控制面，现已向所有 Grafana Cloud 用户开放公开预览。

第一步，我们自动化了基于 eBPF 的插桩，用于全面的基线服务 metrics 与基础设施监控。下一步是扩展它，纳入库级 SDK 自动插桩。

### 安全

虽然 OBI 是一个相对较新的项目，但它脱胎于 Grafana Beyla，后者是一个成熟、可用于生产的企业级产品。

eBPF 插桩总体风险很低，因为它不修改被监控的应用。如果出了任何问题，你可以终止 eBPF 插桩。Linux 内核会自动移除所有 eBPF 探针，应用照常运行。

eBPF 插桩不需要 root 权限，也不需要特权容器。给插桩工具一组定制的 Linux 内核 capabilities 就足够了。

eBPF 程序运行在沙箱环境中，执行前必须通过严格的验证流程，这最大程度降低了安全或稳定性问题的风险。在 eBPF 程序被加载进内核之前，会有一个 verifier 分析它以确保安全。verifier 会检查程序不会进入死循环、不执行不安全的内存操作，并保持在复杂度与代码大小的既定限制之内。

进一步了解 [Beyla 的安全性、权限与 capabilities](https://grafana.com/docs/beyla/latest/security/?pg=why-opentelemetry-instrumentation-needs-both-ebpf-and-sdks&plcmt=in-text#beyla-security-permissions-and-capabilities)。

## 局限与下一步

目前 eBPF 插桩有一些局限，Grafana Beyla 和 OBI 项目都适用：

- 目前仅支持 Linux。eBPF 插桩尚不支持 Windows，但 [eBPF for Windows 项目](https://github.com/microsoft/ebpf-for-windows)正渐成气候，将为未来的覆盖铺路。
- Service graph metrics 目前只在 Kubernetes 上有效。在其他平台上你可能会看到 IP 地址而不是服务名，这让这些 metrics 的意义大打折扣。

我们正在积极弥补这些差距。我们的目标是让 eBPF 插桩在所有主机和平台上普遍可用。

除此之外，我们正在推进 eBPF 与 SDK 之间更紧密的集成。例如，我们希望 eBPF 插桩支持 Exemplars，以便从 eBPF metrics 跳转到 SDK traces。

此外，我们希望提供一种统一的方式下发 eBPF 插桩和 SDK 插桩。究竟在哪里划分"该由 eBPF 提供的信号"与"该由 SDK 提供的信号"，取决于技术栈、操作系统、运行时版本等多种因素。理想情况下，一个统一的插桩工具会选用正确的技术，使用户始终同时获得两者的长处。

## 开始使用

如果你是 Grafana Cloud 用户，最简单的上手方式是按照 [Grafana Cloud Instrumentation Hub](https://grafana.com/blog/instrumentation-hub-a-guided-scalable-way-to-roll-out-your-observability-coverage-without-losing-control/?pg=why-opentelemetry-instrumentation-needs-both-ebpf-and-sdks&plcmt=in-text) 中的引导步骤操作。按[这些说明](https://grafana.com/docs/grafana-cloud/get-started/inst-hub-setup/?pg=blog&plcmt=body-txt#set-up-with-instrumentation-hub)操作，在 Grafana Cloud 中进入 **Connections → Collector**，安装 Alloy，然后远程管理你的插桩。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、仪表盘等最简便的方式。我们提供慷慨的永久免费额度和适配各种场景的套餐。* *[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

> 💡 **译注**：`span.metrics.skip=true` 的用途是"防止重复计数"。当 eBPF 已经在网络层为每个请求生成 span metrics 时，若 Collector 再从 SDK 送来的 span 生成一遍，同一个请求就会被算两次，导致 QPS/错误率翻倍。它与"是否丢弃 trace"无关，只影响 metrics 生成环节。

---

## 总结

**关键结论**

- 例如，如果你看到一条 HTTP 状态码为 500 的分布式 trace，就可以按 trace ID 过滤日志，查看在该 trace 上下文中记录的所有错误
- 为避免冲突，你必须在 spans 上设置资源属性 span.metrics.skip=true，以跳过 metrics 生成
- SDK 提供"单笔事务的深层细节"，eBPF 提供"全量请求的无偏基线"，两者刻意分工，避免同一指标被算两遍

**行文脉络**

- eBPF 与 SDK 结合在实践中如何工作
- 其他关键考虑
- 局限与下一步
- 开始使用

*（本段由正文结构与核心要点自动整理。）*

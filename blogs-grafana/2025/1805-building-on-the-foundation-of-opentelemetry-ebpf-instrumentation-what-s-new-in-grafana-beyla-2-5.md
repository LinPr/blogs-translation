# 站在 OpenTelemetry eBPF Instrumentation 的基础上：Grafana Beyla 2.5 新特性

> 原文标题：Building on the foundation of OpenTelemetry eBPF Instrumentation: what's new in Grafana Beyla 2.5
> 原文链接：https://grafana.com/blog/building-on-the-foundation-of-opentelemetry-ebpf-instrumentation-what-s-new-in-grafana-beyla-2-5/
> 发布日期：2025-08-04

---


## 核心要点

- 在 Beyla 2.0 中引入的分布式追踪能力基础上，2.5 版对 NodeJS 支持做了显著改进
- 你可以在 Beyla 2.5 发布说明中进一步了解这些 bug 修复与性能改进
- 在 Beyla 2.5 中，使用 JSON-RPC 协议的 Go 应用现在会被自动插桩，从而对这些往往复杂且关键的服务交互提供完整可见性
- Beyla 2.5 引入了向 Go 应用添加手动 span 的能力，让你两全其美：既有全面的自动插桩，又能在最需要的地方灵活添加自定义可观测性点位
- Beyla 2.5 包含大量基于社区反馈与内部测试的 bug 修复与性能改进

## 导读

今年早些时候，Grafana Labs [捐赠了 Grafana Beyla](https://grafana.com/blog/2025/05/07/opentelemetry-ebpf-instrumentation-beyla-donation/?pg=building-on-the-foundation-of-opentelemetry-ebpf-instrumentation-what-s-new-in-grafana-beyla-2-5&plcmt=in-text)——我们基于 eBPF、零代码插桩的开源工具——给 OpenTelemetry，并以新项目名 **OpenTelemetry eBPF Instrumentation** 延续。除了体现我们对 OpenTelemetry 项目深厚而长期的投入，这次捐赠也是零代码 eBPF 插桩在整个开源社区演进中的一个重要里程碑。（全文分 2 个小节展开。）

---

作为捐赠的一部分，我们也宣布 Beyla 将继续作为 Grafana Labs 对上游 OpenTelemetry eBPF Instrumentation（通常简称 OBI）的发行版（distribution）存在。现在，我们正在兑现"站在 OpenTelemetry eBPF Instrumentation 基础之上继续构建"的承诺——[发布 Beyla 2.5](https://github.com/grafana/beyla/releases)，这是第一个让我们直接从 Grafana Labs 慷慨捐赠的上游 [OpenTelemetry eBPF Instrumentation 仓库](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation) vendor 大部分代码的 Beyla 版本。

通过 vendor 上游代码，我们确保：

- **创新双向流动**：在 OpenTelemetry 项目中开发的功能会立即惠及 Beyla 用户，而 Beyla 特有的增强也能回馈给社区。
- **兼容性保持稳固**：Beyla 与 OpenTelemetry 的标准与实践保持一致。
- **社区贡献有意义**：更广泛的 OpenTelemetry 社区可以为驱动 Beyla 的核心插桩引擎做出贡献。

## Beyla 2.5 有哪些新东西？

Beyla 2.5 中的更新体现了我们的承诺：让这个开源项目与更广泛的 OpenTelemetry 生态完全对齐，同时保持用户已经习惯的易用性与强大功能，比如[在 Grafana Cloud 中轻松上手](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，以及与 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt) 的无缝集成。

让我们更仔细看看有哪些新东西。

### MongoDB 协议支持

在新加入上游 OBI 项目的社区贡献者帮助下，数据库可观测性向前迈了一大步：新增对 [MongoDB](https://www.mongodb.com/) 协议的支持。

对于任何通过该协议发起客户端调用的编程语言——比如 Go、Python 与 Java——你现在都能自动捕获 MongoDB 操作，无需任何代码改动，也无需 SDK 集成。这意味着你终于可以在整个应用栈上获得对 MongoDB 查询、连接模式与性能特征的可见性。

无论你运行的是遗留应用、微服务，还是依赖 MongoDB 的复杂分布式系统，Beyla 现在都能提供同样的零努力插桩——也正是这一点让它在此前的 HTTP 与 gRPC 服务场景中大受欢迎。

### Go 应用的 JSON-RPC 支持

区块链与加密货币生态高度依赖 [JSON-RPC](https://www.jsonrpc.org/) 做服务间通信。在 Beyla 2.5 中，使用 JSON-RPC 协议的 Go 应用现在会被自动插桩，从而对这些往往复杂且关键的服务交互提供完整可见性。

这个特性填补了可观测性生态中的一个真实空白。借助 Beyla 的 eBPF 方案，我们能快速交付这项功能，并让它对所有使用 JSON-RPC 的应用普遍适用——无论底层用的是哪个客户端库实现。

### Go 应用的手动 span 支持

Beyla 的优势在于自动插桩，但我们清楚，有时你需要对可观测性数据有更细粒度的控制。Beyla 2.5 引入了向 Go 应用添加手动 span 的能力，让你两全其美：既有全面的自动插桩，又能在最需要的地方灵活添加自定义可观测性点位。

这个特性让你能为业务逻辑插桩、添加自定义属性，或为那些 eBPF 可能无法自动检测到的操作创建 span。手动 span 会与 Beyla 的自动插桩无缝整合，构成你应用行为的完整图景。

### 增强的 NodeJS 分布式追踪

在 Beyla 2.0 中引入的[分布式追踪能力](https://grafana.com/blog/2025/02/10/grafana-beyla-2-0-distributed-traces-scalable-kubernetes-deployments-and-more/?pg=building-on-the-foundation-of-opentelemetry-ebpf-instrumentation-what-s-new-in-grafana-beyla-2-5&plcmt=in-text#distributed-traces)基础上，2.5 版对 NodeJS 支持做了显著改进。增强的上下文传播（context propagation）确保 NodeJS 服务之间更可靠的 trace 关联，为复杂的多语言分布式系统提供更好的可见性。

这些改进对于运行混合技术栈的组织尤其有价值——它们的 NodeJS 服务需要参与跨越多种编程语言与框架的 trace。更强的支持意味着更少的断裂 trace 链，以及对你服务交互更完整的可见性。

### 用于服务发现的 survey 模式

可观测性中最大的挑战之一，是"知道自己不知道什么"。Beyla 2.5 引入了 survey 模式，帮你在没有完整插桩开销的情况下发现环境中正在运行的 service 与协议。

这个轻量级发现模式会扫描你的环境，并报告它检测到的 service、协议与通信模式。它非常适合那些希望在实施全面可观测性之前先了解自己应用版图（landscape）的组织，也适合用来识别哪些 service 可能从 Beyla 的自动插桩中获益。

### Bug 修复与性能改进

Beyla 2.5 包含大量基于社区反馈与内部测试的 bug 修复与性能改进。这些增强确保在所有受支持平台上获得更稳定、更高效的可观测性体验。

你可以在 [Beyla 2.5 发布说明](https://github.com/grafana/beyla/releases/tag/v2.5.2)中进一步了解这些 bug 修复与性能改进。

## 站在 OpenTelemetry 基础上：如何参与

来参加 OpenTelemetry eBPF Instrumentation SIG 会议，讨论最新进展、分享反馈、协作未来增强。会议每周四 13:00 UTC 举行。你可以通过[这个 Zoom 链接](https://zoom.us/j/99889779663?pwd=wCNNS4aFQ77peOIuaCLS8W8BSinYAb)加入，并查看[议程在这](https://docs.google.com/document/d/1ZkmUT2EHKfgtLqrgx3WI8aBy2QNyZeTwSKXxe3DI6Pw/)。

我们期待在 OTel 社区中推动零努力插桩的更多创新！

---

下图示意 Beyla 与上游 OBI 的关系以及 2.5 的新增能力：

```
                    上游 OpenTelemetry 社区
        ┌────────────────────────────────────────────────┐
        │  OpenTelemetry eBPF Instrumentation (OBI)      │
        │  · 核心插桩引擎                                  │
        │  · MongoDB 协议解析（社区贡献）                   │
        │  · SIG 会议：每周四 13:00 UTC                    │
        └───────────────────┬────────────────────────────┘
                            │ vendor 大部分代码（2.5 起）
                            │ ← 特性回流 / 增强回馈 →
        ┌───────────────────▼────────────────────────────┐
        │  Grafana Beyla 2.5（Grafana Labs 发行版）        │
        │  ┌──────────────────────────────────────────┐  │
        │  │ 新增：MongoDB 协议支持（Go/Python/Java）    │  │
        │  │ 新增：Go 应用 JSON-RPC 自动插桩             │  │
        │  │ 新增：Go 应用手动 span（自动+手写混合）      │  │
        │  │ 改进：NodeJS 上下文传播 / 分布式追踪         │  │
        │  │ 新增：survey 模式（轻量服务发现）            │  │
        │  └──────────────────────────────────────────┘  │
        │  保留：Grafana Cloud 上手 / Alloy 集成          │
        └────────────────────────────────────────────────┘
                            │
                            ▼  输出 OTLP
                  Grafana Cloud / 任意 OTLP 后端
```

> 💡 **译注**：**"vendor 上游代码"这个动作是本文最实质的信息**。它听起来像工程细节，实际决定了项目的长期形态：如果 Beyla 只是"另一个独立实现的 eBPF 插桩器"，那 OTel 社区修好的 MongoDB 解析、协议识别、上下文传播都得靠 Grafana Labs 自己再实现一遍，两边会逐渐分叉。改成 vendor 之后，Beyla 变成**上游代码 + 发行版特有增量**的结构——就像一个 Linux 发行版之于内核。判断一个厂商的"开源承诺"是否可信，看的就是这一点：它是把代码**交出去**，还是只是把名字**挂上去**。

> 💡 **译注**：**MongoDB 协议支持这类特性说明了 eBPF 插桩的一个关键优势——协议层插桩与语言无关**。传统 SDK 方案要为每种语言写一个 instrumentor，Go 一个、Python 一个、Java 一个，行为还未必一致。eBPF 在协议层解码，只要客户端说的是同一种 wire protocol（MongoDB 的 OP_MSG 等），不管上层是哪个语言、哪个 driver 库，看到的东西都一样。这也解释了为什么**新增一种协议就能一次覆盖所有语言**——成本曲线完全不同。

> 💡 **译注**：**"手动 span 支持"看似是退让，其实是对纯自动插桩边界的承认**。eBPF 从内核侧观察网络与系统调用，能看到"发生了一次 HTTP 请求"，但看不到"这次请求里在做订单校验还是风控计算"——因为它没有应用层的语义。所以纯 eBPF 方案的典型短板是：**有骨架，缺业务语义**。Beyla 2.5 让你在 Go 里手写 span 并用 OTel 上下文与自动 span 接上，等于承认了这个边界并给出补法。实践中常见做法正是：自动插桩覆盖 90% 的框架与网络层，手写 span 只补那些"出问题时必须一眼看出在哪一步"的关键业务分支。

> 💡 **译注**：**survey 模式解决的是"引入前的评估成本"问题，值得单独关注**。要判断"Beyla 值不值得上"，传统做法是先部署起来、开插桩、观察一段时间——这一步有资源开销，也可能带来风险，所以在大型组织里推动很慢。survey 模式把这一步降级为"只观察不插桩"：先扫一遍，报告"你这里有 12 种协议、37 个 service，其中 8 个是 gRPC、5 个是 MongoDB"，用这份清单去说服相关方。**在落地任何可观测性方案时，"先测量再决策"的工具有时候比方案本身更能推动进度。**

> 💡 **译注**：注意 Beyla 2.5 的**发布说明版本号是 v2.5.2**，而不是 v2.5.0。这在快速迭代的项目里很常见：`2.5` 是"特性代际"的称呼（营销与文档里用），`v2.5.2` 是实际打 tag 的补丁版。看 release notes 时以 tag 为准，因为**同一个大版本号下，不同补丁版的功能与 bug 状态可能不同**——查证某个 bug 是否已修时，不要停在 `2.5`，要看 `2.5.x` 的具体 patch 号。

---

## 总结

**关键结论**

- 在 Beyla 2.0 中引入的分布式追踪能力基础上，2.5 版对 NodeJS 支持做了显著改进
- 你可以在 Beyla 2.5 发布说明中进一步了解这些 bug 修复与性能改进
- 在 Beyla 2.5 中，使用 JSON-RPC 协议的 Go 应用现在会被自动插桩，从而对这些往往复杂且关键的服务交互提供完整可见性

**行文脉络**

- Beyla 2.5 有哪些新东西？
- 站在 OpenTelemetry 基础上：如何参与

*（本段由正文结构与核心要点自动整理。）*

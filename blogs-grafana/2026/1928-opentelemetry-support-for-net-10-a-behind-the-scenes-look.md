# .NET 10 的 OpenTelemetry 支持：幕后视角

> 原文标题：OpenTelemetry support for .NET 10: A behind-the-scenes look
> 原文链接：https://grafana.com/blog/opentelemetry-support-for-net-10-a-behind-the-scenes-look/
> 发布日期：2026-02-17

---


## 核心要点

- 由于在 .NET 10 还处于预览阶段就发现了该问题，我们得以在稳定版发布前的 Release Candidate 2 中及时修复这个回归
- 这意味着 .NET 10 现在是 .NET 的最新版本，取代了作为 LTS 的 .NET 8，以及作为最新版本的 .NET 9（面向运行 .NET 现代跨平台变体的用户）
- 这正是我们早在发布周期早期就开始用 .NET 10 验证 .NET OpenTelemetry 库的动因
- 有一个遥测行为上的破坏性变更需要注意：默认的 trace context propagator 已从旧版 propagator 切换为 W3C propagator
- 在 .NET Framework 应用中使用 .NET 10 assembly 时，还有一点要注意：binding redirects

## 导读

这意味着 **.NET 10** 现在是 .NET 的最新版本，取代了作为 LTS 的 .NET 8，以及作为最新版本的 .NET 9（面向运行 .NET 现代跨平台变体的用户）。（全文分 3 个小节展开。）

---

## .NET 预览版验证的价值

.NET 团队会为下一个大版本提供预览构建（preview builds），在最终稳定版计划发布前数月就可供测试和验证。用这些候选版本测试既有代码库，让更广泛的 .NET 社区能够就新特性向 .NET 工程团队提供有价值的反馈，并报告过程中可能出现的回归。

升级 .NET 往往会给你的应用带来性能提升。例如，仅把 .NET SDK 和 Target Framework Moniker（TFM）升到最新版本，你就能受益于自上个大版本以来运行时和类库中做出的性能改进。你不需要实现新特性或 API 就能拿到性能提升，代码原样不动也可以。

对于想利用这些持续改进的团队来说，最不希望看到的就是升级被某个第三方依赖的不兼容性卡住。这正是我们早在发布周期早期就开始用 .NET 10 验证 .NET OpenTelemetry 库的动因。我们希望确保发现的任何阻碍都能被及时解决。

例如，这次预发布测试带来的一个收益是，[我们在 .NET logging source generator 中发现的一个问题](https://github.com/dotnet/runtime/issues/118686)，它影响了使用 .NET 10 SDK 但目标框架为 [.NET Framework](https://dotnet.microsoft.com/en-us/download/dotnet-framework) 的项目。由于在 .NET 10 还处于预览阶段就发现了该问题，我们得以在稳定版发布前的 Release Candidate 2 中及时修复这个回归。

## .NET 10 的 OpenTelemetry 支持

得益于这段延长的测试期，OpenTelemetry 插桩库得以在 2025 年 11 月 .NET 10 首个稳定版发布的同一周就交付对 .NET 10 的原生支持，并利用其新特性。大部分必要的改动在发布日期之前就已准备并验证完毕。

这让我们随后不久就能稳定 OpenTelemetry 自动插桩（零代码）对 .NET 10 的支持，并发布新版本的 [Grafana OpenTelemetry distribution for .NET](https://github.com/grafana/grafana-opentelemetry-dotnet)，支持 .NET 10。

这个新版本 .NET 带来的收益包括：

- 支持 metrics 与 traces 的 schema URL
- 依赖版本与大版本号对齐
- 新增的 ASP.NET Core metrics，涵盖：

  - 认证/授权
  - Blazor
  - 内存池（memory pool）

这些改动也为未来的改进奠定了基础——为 OpenTelemetry 的 console 与 OTLP exporter、以及 resource attributes 增加 schema URL 支持。

有一个遥测行为上的破坏性变更需要注意：默认的 trace context propagator 已从旧版 propagator 切换为 W3C propagator。

在 .NET Framework 应用中使用 .NET 10 assembly 时，还有一点要注意：binding redirects。特别是当你用了类似 `0.0.0.0-9.9.9.9` 这样的范围来避免频繁修改应用配置文件时——因为 10 大于 9，务必更新它们，使其对 .NET 10 及以后版本有效（也许 99 才算足够有前瞻性……？）。

## 收尾

.NET 10 带来了新的性能与生产力水平，而 .NET 的 OpenTelemetry 库就与它同行，帮助开发者获得监控和调试应用所需的深度洞察。

无论你使用 Grafana LGTM stack（Loki 负责 logs、Grafana 负责可视化、Tempo 负责 traces、Mimir 负责 metrics）还是其它可观测性方案，我们希望最新版 OpenTelemetry .NET SDK 能帮你从 .NET 应用中挖掘更多价值。我们也期待 OpenTelemetry 和下一个 .NET 大版本今年为可观测性带来的改进。

下图示意"预览期验证"如何让发布同周即可支持：

```
  .NET 10 发布周期

  预览版（数月前）      RC1 / RC2        稳定版（2025-11）
  ────┬──────────────────┬──────────────────┬──────────────▶
      │                  │                  │
      ▼                  ▼                  ▼
  用 preview SDK    发现并修复          同周发布原生支持
  跑 OTel 库测试    regression          · schema URL
  （真实代码库）    （如 source          · AspNetCore metrics
                      generator 问题）   · W3C propagator
                                          │
                                      随后：zero-code 稳定
                                      + Grafana distro 新版
```

> 💡 **译注**：这篇文章真正的方法论是"把第三方兼容性测试提前到预览期"。注意文中两处具体收益：一是提前发现 `dotnet/runtime#118686` 这个 source generator 的回归，使修复赶在 RC2 落地；二是把依赖版本与大版本号对齐，让 `OpenTelemetry.*` 包能跟随 .NET 大版本节奏。需要特别留意两个破坏性变更：默认 propagator 换成 W3C（影响跨服务上下文串联，若对端仍假设旧版 propagator 会出现断链），以及 binding redirect 范围若写成 `0.0.0.0-9.9.9.9` 会漏掉 10.x 程序集——这类问题往往在运行时才以诡异方式暴露。

---

## 总结

**关键结论**

- 由于在 .NET 10 还处于预览阶段就发现了该问题，我们得以在稳定版发布前的 Release Candidate 2 中及时修复这个回归
- 这意味着 .NET 10 现在是 .NET 的最新版本，取代了作为 LTS 的 .NET 8，以及作为最新版本的 .NET 9（面向运行 .NET 现代跨平台变体的用户）
- 这正是我们早在发布周期早期就开始用 .NET 10 验证 .NET OpenTelemetry 库的动因

**行文脉络**

- .NET 预览版验证的价值
- .NET 10 的 OpenTelemetry 支持
- 收尾

*（本段由正文结构与核心要点自动整理。）*

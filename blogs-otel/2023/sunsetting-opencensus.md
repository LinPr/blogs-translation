# OpenCensus 退场（Sunsetting OpenCensus）

> 原文标题：Sunsetting OpenCensus
> 原文链接：https://opentelemetry.io/blog/2023/sunsetting-opencensus/
> 发布日期：2023-04-20

---

## 核心要点

- 为帮助用户迁移，OpenTelemetry 提供了兼容性桥接库（shim），允许 OpenCensus 和 OpenTelemetry 埋点共存，用户可以逐步迁移
- 归档后 OpenCensus 将不再维护，不会修复安全漏洞，但代码仍可在 GitHub 下载，现有版本仍在包管理器中可用
- 并且超越了 OpenCensus： - 更丰富的埋点库生态系统 - 更多的 exporter 支持 - 更活跃的开源社区
- 由 Google 发起的开源可观测性框架，提供 metrics 和 traces 的收集、处理和导出能力

## 导读

2019 年，我们宣布 OpenTracing 和 OpenCensus 将合并为 OpenTelemetry 项目。从一开始，我们就[把 OpenTelemetry 视为 OpenTracing 和 OpenCensus 的下一个主版本](https://www.cncf.io/blog/2019/05/21/a-brief-history-of-opentelemetry-so-far/)。（全文分 2 个小节展开。）

---

我们很高兴地宣布，OpenTelemetry 已在 C++、.NET、Go、Java、JavaScript、PHP 和 Python 中达到了与 OpenCensus 的功能对等（feature parity）。其中大多数语言已有 Tracing 和 Metrics SDK 的 [stable 发布](https://opentelemetry.io/docs/languages/#status-and-releases)，Go 和 PHP 也即将跟上。这意味着 OpenTelemetry 可以以与 OpenCensus 同等的功能水平采集和导出遥测数据。除此之外，OpenTelemetry 还提供了[更丰富的插桩库和 exporter 生态](https://opentelemetry.io/ecosystem/)，以及[活跃的开源社区](https://www.cncf.io/blog/2023/01/11/a-look-at-the-2022-velocity-of-cncf-linux-foundation-and-top-30-open-source-projects/)。

因此，我们将于 2023 年 7 月 31 日归档所有 OpenCensus GitHub 仓库（[census-instrumentation/opencensus-python][] 除外[^python-timeline]）。我们很高兴看到 [OpenTelemetry 的长期规划](https://medium.com/opentracing/a-roadmap-to-convergence-b074e5815289)逐步成为现实，并鼓励所有 OpenCensus 用户迁移到 OpenTelemetry。

## 如何迁移到 OpenTelemetry

OpenTelemetry 项目的一个[关键目标](https://medium.com/opentracing/merging-opentracing-and-opencensus-f0fe9c7ca6f0)是与 OpenCensus 提供向后兼容，并为现有用户提供迁移路径。

为简化迁移，我们为以下语言提供了向后兼容桥（bridge）[^shim-next-release]：

- [Go][go shim]
- [Java][java shim]
- [JavaScript][js shim]
- [Python][python shim]

> 💡 **译注**：shim 并不是在协议层做翻译，而是在进程内把 OpenCensus 的 API 调用转接到 OpenTelemetry SDK 上，让两套插桩共用同一个 TracerProvider 和 Exporter。这样迁移才可以一个一个库地做：旧库照旧调 OpenCensus API，数据已经统一从 OTel 流出，不必一次性重写全部埋点——这也是官方把它称为「主版本升级」而不是「换库」的原因。

安装这些桥后，OpenCensus 和 OpenTelemetry 的插桩可以平滑互操作，所有遥测数据都通过 OpenTelemetry exporter 流出。这使 OpenCensus 用户可以逐步把所有插桩从 OpenCensus 过渡到 OpenTelemetry，最终从应用中移除 OpenCensus 库 [^shim-support]。

尽管 OpenTelemetry 从未打算成为 OpenCensus 的严格超集，但大多数 API 和数据模型是兼容的。迁移应被视为一次"主版本升级"，你可能会在遥测数据中注意到一些变化。

关于预期的变化以及建议的迁移工作流，详见 [OpenCensus 兼容性规范](https://opentelemetry.io/docs/specs/otel/compatibility/opencensus#migration-path)。

## 2023 年 7 月 31 日之后会怎样

2023 年 7 月 31 日之后，OpenCensus 项目将不再被维护。这意味着项目不会再添加新功能，发现的安全漏洞也不会被修补。

不过，OpenCensus 仓库仍会在 GitHub 上保持归档状态。这意味着用户仍可下载 OpenCensus 代码并在项目中使用。OpenCensus 的现有版本仍会在公共包仓库（如 NPM 和 PyPI）中可用。**我们鼓励所有 OpenCensus 用户现在就开始规划项目向 OpenTelemetry 的迁移。**

[census-instrumentation/opencensus-python][] 仓库是一个例外 [^python-timeline]。

[go shim]:
  https://github.com/open-telemetry/opentelemetry-go/tree/dbeb92241acd17d8c2a4a70c9b449407558e83de/bridge/opencensus?from_branch=main
[java shim]:
  https://github.com/open-telemetry/opentelemetry-java/tree/4c43b37f780372c2f6f5a8489b606f79ebfef854/opencensus-shim?from_branch=main
[python shim]:
  https://github.com/open-telemetry/opentelemetry-python/tree/89dbe26f93aadcc7f774eb40b0c656b7e0c48f57/shim/opentelemetry-opencensus-shim?from_branch=main
[js shim]:
  https://github.com/open-telemetry/opentelemetry-js/tree/ad92be4c2c1094745a85b0b7eeff1444a11b1b4a/experimental/packages/shim-opencensus?from_branch=main
[census-instrumentation/opencensus-python]:
  https://github.com/census-instrumentation/opencensus-python

[^python-timeline]:
    `opencensus-python` 仓库中有若干项目仍被推荐为生产可用方案。这些项目将继续被维护。关于维护时间表、迁移的后续步骤以及一般支持问题，请联系仓库维护者。

[^shim-next-release]: Python 和 JavaScript 的 shim 包即将发布。

[^shim-support]:
    这些 shim 实现了 stable 的 [OpenCensus 兼容性规范](https://opentelemetry.io/docs/specs/otel/compatibility/opencensus#migration-path)，并将在 [OpenTelemetry 长期支持](https://opentelemetry.io/docs/specs/otel/versioning-and-stability/#long-term-support)指南所规定的时间之后至少再支持一年。

---

## 总结

**关键结论**

- 为帮助用户迁移，OpenTelemetry 提供了兼容性桥接库（shim），允许 OpenCensus 和 OpenTelemetry 埋点共存，用户可以逐步迁移
- 归档后 OpenCensus 将不再维护，不会修复安全漏洞，但代码仍可在 GitHub 下载，现有版本仍在包管理器中可用
- 并且超越了 OpenCensus： - 更丰富的埋点库生态系统 - 更多的 exporter 支持 - 更活跃的开源社区

**行文脉络**

- 如何迁移到 OpenTelemetry
- 2023 年 7 月 31 日之后会怎样

*（本段由正文结构与核心要点自动整理。）*

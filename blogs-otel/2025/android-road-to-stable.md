# OpenTelemetry Android：迈向 Stable 之路

> 原文标题：OpenTelemetry Android: Road to Stable
> 原文链接：https://opentelemetry.io/blog/2025/android-road-to-stable/
> 发布日期：2025

---

## 核心要点

- OpenTelemetry Android SIG 正在积极努力稳定主要初始化和配置 API，为 1.0.0 稳定版发布做准备
- 用户行为：以事件序列呈现用户行为
- 会话管理：用户交互的会话生命周期
- 客户端性能：渲染速度、崩溃、资源消耗
- 用户体验指标：点击、导航、交互延迟

## 导读

**TL;DR – 我们希望在 OpenTelemetry Android agent API 稳定之前，获得你对其的[反馈](https://github.com/open-telemetry/opentelemetry-android/issues/1257)。**（全文分 3 个小节展开。）

---

好消息！OpenTelemetry Android SIG 正在积极推进主要初始化和配置 API 的稳定化，以为 1.0.0 稳定版发布做准备。这对移动 RUM（Real User Monitoring，真实用户监控）开发者意味着什么？你有兴趣帮忙吗？请继续阅读了解更多。

## 我们的起点

两年前，OpenTelemetry Android 还是新生儿——作为来自 Splunk 的[捐赠](https://github.com/open-telemetry/community/issues/1400)被社区热烈欢迎。它由一个 [GitHub 仓库](https://github.com/open-telemetry/opentelemetry-android)构成，单一的单体模块发布单一的单体 artifact。它基于 [opentelemetry-java](https://github.com/open-telemetry/opentelemetry-java) 的 API 和 SDK，主要用 Java 编写。这是项目稳健的起步，迅速获得了早期的关注。即使在那时，它也已用于生产部署。

社区齐心协力，我们组建了一支由维护者和 approver 组成的团队（来自 4 家不同供应商），共同守护代码并指导项目的持续改进。

## 我们取得的进展

我们很快识别了一些改进领域，在过去 1250 多个 pull request、40 多位贡献者的努力下，我们取得了相当大的进展！如果你是这 40 位之一——谢谢——我们真诚感谢你的帮助。❤️

以下是过去两年主要增强功能的总结。

### 模块化

项目最初的单体结构被证明是笨重的。它增加了二进制体积，并试图为所有用户包含所有功能。扁平的包结构让用户难以理解哪些部分是 API 表面、哪些是内部实现。不久后，我们着手进行模块化工作，将项目拆分为一个由协作的、单一职责模块组成的图，每个模块发布自己的独立 artifact。这种更清晰的关注点分离是一大胜利！

除了发布独立模块外，我们还[发布了物料清单（BOM）](https://central.sonatype.com/artifact/io.opentelemetry.android/opentelemetry-android-bom)，开发者可用它保持这些众多模块的版本同步。

### 新的插桩

通过社区贡献，OpenTelemetry Android 项目获得了一些有用的新插桩库，包括：

- [android-log](https://github.com/open-telemetry/opentelemetry-android/tree/4d3290f84d2612286eabfb1072f1885905c2b756/instrumentation/android-log?from_branch=main) -
  从符合习惯的 Android `Log.x(...)` 调用生成 OTel 日志记录的能力。
- [httpurlconnection](https://github.com/open-telemetry/opentelemetry-android/tree/c090b3c2aa34477879e3481a8e1e06b089406c36/instrumentation/httpurlconnection?from_branch=main) -
  为这个历史悠久的运行时提供 HTTP 客户端提供追踪插桩。
- [view-click](https://github.com/open-telemetry/opentelemetry-android/tree/f0cf647e364e290f03ad7d77252fd7209dd2bf41/instrumentation/view-click?from_branch=main)
  – 为用户在 Android View 上的点击生成点击事件。
- [compose-click](https://github.com/open-telemetry/opentelemetry-android/tree/f0cf647e364e290f03ad7d77252fd7209dd2bf41/instrumentation/compose/click?from_branch=main)
  – 为用户在 Jetpack Compose 组件内的点击生成点击事件。
- [sessions](https://github.com/open-telemetry/opentelemetry-android/tree/f0cf647e364e290f03ad7d77252fd7209dd2bf41/instrumentation/sessions?from_branch=main)
  – 在会话生命周期变更时生成事件。

### 自动插桩

与其表亲 [OpenTelemetry Java agent](https://github.com/open-telemetry/opentelemetry-java-instrumentation) 不同，由于平台限制，Android agent 无法在运行时进行字节码织入来插桩类。不过，让代码自动被插桩的能力非常强大，用户通常更喜欢无需修改代码的插桩。

现在，一些插桩可以在构建时通过 gradle 插件应用，无需手动修改代码或显式使用 OpenTelemetry 包装类。在本文撰写时，这包括 Android 日志插桩和 HTTP 客户端插桩，我们预计未来会有更多自动插桩。

### 文档

我们最近完成了一项倡议，为[每个插桩模块创建文档](https://github.com/open-telemetry/opentelemetry-android/issues/742)。这让用户能快速确定每个插桩模块会生成什么遥测。它还包含针对想单独利用该插桩（不使用 agent）的用户的说明。

### 事件 / SemConv

在移动领域，用户生成的事件无处不在。RUM（真实用户监控）通常将用户行为呈现为会话内的一系列事件。OpenTelemetry Android 刚起步时，[OpenTelemetry 事件信号](https://opentelemetry.io/docs/specs/semconv/general/events/)还处于起步阶段，所有事件都笨拙地建模为零持续时间 Span。此外，该领域的语义约定很少，span 名称和属性未遵循 OpenTelemetry 通用约定，如点和命名空间。

一些 OpenTelemetry 贡献者参与了 Android、移动和通用客户端用例的语义约定定义。这些已被 Android 项目采纳，零持续时间 Span 现在被正确建模为事件。

### 迁移到 Kotlin

Kotlin 是当代 Android 开发者使用的主要语言。虽然 Kotlin 与 Java API/库有合理的互操作性，但用户期望 Kotlin 优先。OpenTelemetry Android 起步时，绝大多数代码是 Java，只有少部分是 Kotlin。例如，在 2024 年 4 月（[Wayback Machine](https://web.archive.org/web/20250000000000*/https://github.com/open-telemetry/opentelemetry-android) 采集的第一个样本）：

![kotlin usage before](https://opentelemetry.io/blog/2025/android-road-to-stable/kotlin1.png)

虽然这仍是进行中的工作，我们已取得相当大的进展。快进到今天，2025 年 9 月：

![kotlin usage now](https://opentelemetry.io/blog/2025/android-road-to-stable/kotlin2.png)

### 示例应用

为演示如何将 OpenTelemetry Android 与你的移动应用集成，我们创建了一个新的示例应用。这个示例应用紧密参照 [OpenTelemetry Demo](https://github.com/open-telemetry/opentelemetry-demo) Astronomy Shop 构建，并[包含在 Android GitHub 仓库中](https://github.com/open-telemetry/opentelemetry-android/tree/c090b3c2aa34477879e3481a8e1e06b089406c36/demo-app?from_branch=main)。除了演示如何设置 agent 和安装插桩外，示例应用还有生成现成日志和追踪遥测的功能。

![demo app screen1](https://opentelemetry.io/blog/2025/android-road-to-stable/demo-app1.png) ![demo app screen2](https://opentelemetry.io/blog/2025/android-road-to-stable/demo-app2.png)
![demo app screen3](https://opentelemetry.io/blog/2025/android-road-to-stable/demo-app3.png)

为演示一些更真实的移动关注点，还有一些故意制造问题的功能，如缓慢渲染和应用崩溃。

## 展望

[我们需要你对 agent API 的反馈！](https://github.com/open-telemetry/opentelemetry-android/issues/1257)

我们已达到一个阶段，是时候开始思考 OpenTelemetry Android 的下一阶段：稳定性。经过许多 PR、讨论、重构、深思熟虑和持续打磨，我们相信我们正接近一个我们乐于在 1.x 系列生命周期内作为“stable”维护的初始化 API。

2025 年 10 月版本将是我们的第一个候选发布版本：`1.0.0-rc1`。

从这个版本开始，所有 artifact 将以 `-alpha` 后缀发布，android-agent 除外。这个 `-alpha` 后缀有助于清晰传达哪些模块仍是 alpha 且会变更面向用户的 API。所有插桩模块将保持“alpha”，生成的遥测将保持“development”状态，直到相关 semconv 稳定。

我们相信 `android-agent` 是大多数 Android 开发者与此 OTel 插桩交互的主要方式。因此，我们觉得已达到：

- API 便于使用
- API 覆盖 90% 的常见用例
- 非标准用例和专家定制仍然可能

这就是你发挥作用的地方！我们需要你认真试用 android-agent 并对 `OpenTelemetryRumInitializer` API[提供反馈](https://github.com/open-telemetry/opentelemetry-android/issues/1257)。我们真诚感谢所有反馈，并将根据你的反馈对这一 API 做最后的打磨，以及在做出最终“stable”决定前加以考虑。感谢阅读，期待你的反馈。

> 💡 **译注**：RUM（Real User Monitoring，真实用户监控）关注从终端用户视角监测移动应用和前端性能。OpenTelemetry Android agent 通过自动捕获用户交互、网络请求、应用生命周期等事件，将其转化为 OTel 的 traces、metrics 和 logs 信号，以便在移动场景下实现端到端可观测性。

---

## 总结

**关键结论**

- OpenTelemetry Android SIG 正在积极努力稳定主要初始化和配置 API，为 1.0.0 稳定版发布做准备
- 用户行为：以事件序列呈现用户行为
- 会话管理：用户交互的会话生命周期

**行文脉络**

- 我们的起点
- 我们取得的进展
- 展望

*（本段由正文结构与核心要点自动整理。）*

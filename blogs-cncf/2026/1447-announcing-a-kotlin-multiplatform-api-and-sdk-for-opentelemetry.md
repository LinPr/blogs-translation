# 宣布 OpenTelemetry 的 Kotlin Multiplatform API 与 SDK

> 原文标题：Announcing a Kotlin Multiplatform API and SDK for OpenTelemetry
> 原文链接：https://www.cncf.io/blog/2026/03/24/announcing-a-kotlin-multiplatform-api-and-sdk-for-opentelemetry/
> 发布日期：2026-03-24
> 原文作者：Jamie Lynch（Embrace 高级软件工程师，CNCF 成员公司）

---

## 核心要点

- Embrace 捐给 OpenTelemetry 的 Kotlin API 与 SDK 已被接受，仓库为 open-telemetry/opentelemetry-kotlin，采用 KMP（Kotlin Multiplatform）实现。
- 该 SDK 有两种模式：Compatibility Mode 转发到 opentelemetry-java，Regular Mode 走 Kotlin 原生实现，后者才支持 iOS / JavaScript 等非 JVM 目标。
- 当前支持 Android、JVM、iOS、JavaScript 四类目标；Android 上已有生产环境使用，但核心 API 仍处于 Experimental 状态。
- 目前已实现 Tracing 与 Logging API，正在根据社区反馈迭代；项目参与 OpenTelemetry 的合规性审查（compliance review）。
- 现有 Java SDK 路线的三个硬伤：不支持 KMP 的非 JVM 目标、API 是 Java 风格而非 Kotlin 习惯、执行模型与生命周期假设偏后端。
- 移动端约束与后端不同：连接会中断、进程常被系统杀掉、CPU 与内存预算有限、异步模型强、用户流程可能横跨多个会话。

## 导读

OpenTelemetry 的语言 SDK 一直存在一个结构性偏向：大部分实现都是围绕服务端进程设计的，假设进程长命、网络稳定、内存充裕。手机和客户端恰恰相反——这些假设全部不成立。Embrace 把自己的 Kotlin 实现捐给 OpenTelemetry，补的就是这一块：让 KMP 项目用同一套 API，在 Android、iOS、JavaScript 上都能采遥测，而不必通过 JVM 这个中间层。这篇文章信息量最大的是两种运行模式的划分，它解释了为什么这个 SDK 既要「向后兼容 Java」，又要「另起炉灶做原生实现」。

---

[OpenTelemetry](https://opentelemetry.io/) 已成为跨云原生系统采集与导出遥测数据的事实标准。它的成功来自紧密的社区协作、清晰的规范，以及不断增长的、按语言划分的 SDK 与平台集成生态。

近年来，客户端与移动端可观测性成为 OpenTelemetry 社区日益关注的领域，对于用 Kotlin 与 Kotlin Multiplatform（KMP）构建应用的团队尤其如此。2025 年，Embrace——一个以用户为中心的可观测性平台、也是 OpenTelemetry 的积极贡献者——提交了一份[提案](https://github.com/open-telemetry/community/issues/2975)，希望把 OpenTelemetry 规范的 Kotlin 实现贡献给社区。

我们很高兴宣布，Embrace 把 [Kotlin API 与 SDK 贡献给 OpenTelemetry](https://github.com/open-telemetry/opentelemetry-kotlin) 一事已被接受。这个项目把厂商中立的可观测性支持扩展到用 Kotlin 编写的客户端与服务端应用，为社区共有的 Kotlin SDK 建立了基础，也让 KMP 与 Kotlin 项目可以用同一套 API 在多种平台上采集遥测数据。

本文讨论 Kotlin SDK 在 OpenTelemetry 生态中的位置，并说明它当前与未来的方向。

## 为什么 Kotlin 在 OpenTelemetry 生态中重要

Kotlin 已成为现代 Android 开发的默认语言，并在后端、桌面与 Web 环境中被越来越多地使用。随着 KMP 的发展，团队现在可以用同一套代码库，在 Android、iOS 和其他目标之间共享相当大一部分应用逻辑。

对可观测性来说，这一转变既带来机会，也带来挑战。

历史上，大多数 Kotlin 应用通过语言互操作性依赖 OpenTelemetry Java SDK。这种方式对基于 JVM 的服务运转良好，但有几个限制：

- 它不支持 KMP 中用到的非 JVM 目标
- 它的 API 反映的是 Java 的设计模式，而不是 Kotlin 的惯用写法
- 它针对执行模型与生命周期做了面向后端的假设

随着 Kotlin 的采用持续扩展到 JVM 之外，这些限制变得更加显著。一个原生的 Kotlin 实现让 OpenTelemetry 能够直接支持这个生态，而不是通过 Java 间接支持。

> 💡 **译注**：「通过 Java 间接支持」在 KMP 里不是一个可以忽略的细节。KMP 的编译产物要落到各平台的原生二进制，JVM 库无法参与 iOS/JS 的链接过程——这不是性能问题，而是能不能编出来的问题。所以这里要的是「同一份 API 声明 + 多个平台各自可用的实现」，而不是「把 Java SDK 包一层」。

## 移动端与客户端可观测性的约束与后端系统不同

客户端与移动运行时在性能、生命周期与可靠性上的约束，与传统服务端环境差别很大。

我的同事、Embrace 的 Android 架构师 Hanson Ho 在 CNCF 首届 Open Observability Summit 上谈过这个问题，他的演讲是[《Beyond Good Enough: Why We Want a Kotlin API and SDK》](https://www.youtube.com/watch?v=di5nhYvUh6w)。这场分享讨论了移动环境的约束——电池、网络和存储——以及 OpenTelemetry 可以如何相应调整。

Hanson 说：「……可观测性不只是采集更多数据。它是在性能、连通性和生命周期约束都完全不同的环境里，理解用户的工作流、上下文与结果。」

这些环境中的应用必须考虑：

- 时断时续的网络连接
- 进程经常被操作系统终止
- CPU 与内存预算有限
- 高度异步的执行模型
- 可能横跨多个会话的用户驱动流程

这些现实会影响遥测如何生成、缓冲、关联与导出。只面向后端的 SDK 并不总是为这些条件做过优化。

Kotlin 实现提供了一个机会：既能设计与这些环境更匹配的 API 和运行时行为，又仍然符合 OpenTelemetry 规范。当组织把 OpenTelemetry 用于覆盖前端、移动端与后端的端到端可观测性时，这一点越来越重要。

## Kotlin SDK 这份贡献

这份贡献是一个符合 OpenTelemetry 规范的 KMP 实现，设计上同时支持 JVM 与非 JVM 环境。

项目参与 OpenTelemetry 的[合规性审查流程](https://github.com/open-telemetry/opentelemetry-specification/blob/main/spec-compliance-matrix.md)，目前支持两种主要的工作模式：

下图对比这两种模式的差异：

{{< figure src="/images/posts/cncf/1447-announcing-a-kotlin-multiplatform-api-and-sdk-for-opentelemetry/01-modes.svg"
    caption="Compatibility Mode 复用 opentelemetry-java 的成熟实现，Regular Mode 用 Kotlin 原生实现规范，后者才能覆盖 iOS / JavaScript 等非 JVM 目标。" >}}

- **Compatibility Mode（兼容模式）**：此模式下，Kotlin API 与 OpenTelemetry Java SDK 互操作。这让 Android 与 JVM 用户可以采用符合 Kotlin 习惯的接口，同时继续依赖成熟的 opentelemetry-java SDK。它为已有 OpenTelemetry 埋点的团队提供了一条摩擦很小的迁移路径。
- **Regular Mode（常规模式）**：此模式下，SDK 运行在规范的 Kotlin 原生实现之上。它支持 iOS、JavaScript 等非 JVM 目标，并为面向客户端的优化提供了更大空间。

两种模式在设计上都紧贴 OpenTelemetry 规范，并保持与更广泛生态的互操作性。

目前，项目包含 Tracing 与 Logging API 的实现，正在根据社区反馈持续打磨。

KMP 项目在共享代码里写一次埋点，构建时落到各平台：

{{< figure src="/images/posts/cncf/1447-announcing-a-kotlin-multiplatform-api-and-sdk-for-opentelemetry/02-targets.svg"
    caption="同一套 Kotlin API 面向 Android、iOS、JavaScript：Android 走 Compatibility Mode 复用 Java SDK，非 JVM 目标走 Regular Mode。" >}}

## 项目当前状态

[OpenTelemetry Kotlin Special Interest Group](https://github.com/open-telemetry/community#special-interest-groups)（SIG）定期开会，为设计讨论、路线图规划与[社区协作](https://opentelemetry.io/community)提供场所。除定期会议外，CNCF [Slack](https://slack.cncf.io) 的 #otel-kotlin 频道也有持续的讨论。

项目当前的关键特征包括：

- 支持 Android、JVM、iOS、JavaScript 目标
- 在 Android 上已有生产环境使用
- 核心 API 处于实验（Experimental）状态
- 各个 API 仍在持续开发
- 社区反馈与迭代活跃

与其他 OpenTelemetry 语言 SDK 一样，稳定性与长期支持是核心优先级。项目在 CNCF 的托管下遵循既定的治理、安全与评审流程。

## 这对 OpenTelemetry 与云原生生态意味着什么

Kotlin SDK 把 OpenTelemetry 的覆盖范围扩展到现代客户端与多平台运行时，强化了它作为云原生栈中统一可观测性标准的角色。

更具体地说，它推动了生态中可观测性采用与实现的几个正在发生的转变：

- **扩展端到端可观测性**：组织越来越希望在跨前端、移动端与后端系统之间获得统一可见性。KMP 支持让共享的应用逻辑在各层之间保持一致埋点。
- **支持为特定运行时定制的语言 SDK**：社区正在转向为特定运行时与执行环境设计的 SDK。这与近期在浏览器、移动端和边缘可观测性上的工作是同一条路线。
- **降低采用门槛**：提供符合习惯、支持良好的 Kotlin API，能减少开发者的摩擦，也帮助把新贡献者带进 CNCF 项目。
- **强化厂商中立的基础**：把 Kotlin SDK 放在 OpenTelemetry 治理之下，确保开发保持透明、社区驱动，并与开放标准对齐。这套治理模型是关键一步——它让采用 Kotlin SDK 的组织可以依赖透明的开发过程和不受单一厂商约束的长期路线图。

## 项目将走向哪里

往前看，Kotlin SIG 正在评估若干新增与改进项，包括：

- 稳定 Tracing 与 Logging API
- 改进 exporter 与 processor 支持
- 扩展平台覆盖
- 完善文档与上手材料
- 吸引更多维护者与贡献者
- 打磨移动端与客户端专属的运行时行为

一个长期目标是让 OpenTelemetry 对 Kotlin 开发者来说自然、易用——无论他们的应用跑在哪里。

## 走向跨平台的端到端可观测性

OpenTelemetry 的成长来自对互操作性、开放性以及实际工程需求的坚持。社区反馈与真实使用仍将是塑造这些工作的核心。

Embrace 团队很荣幸 Kotlin SDK 这份贡献被接受，并将继续致力于它在 OpenTelemetry 社区内的长期发展。我们期待与生态中的维护者和贡献者一起继续这项工作。关于 Embrace 开源工作的更多信息见 <https://embrace.io>。

## 如何参与

社区参与是这个项目成功的关键。有兴趣贡献或提供反馈的开发者可以：

- 浏览仓库：<https://github.com/open-telemetry/opentelemetry-kotlin>
- 参加 Kotlin SIG 的会议
- 参与 CNCF Slack 的 #otel-kotlin 频道：[https://slack.cncf.io](https://slack.cncf.io/)
- 在 GitHub 上提 issue 与提案：<https://github.com/open-telemetry/opentelemetry-kotlin>

在项目持续成熟的过程中，早期反馈尤其有价值。

---

## 总结

- **这份贡献解决的是「编译目标」问题，不是「性能优化」问题**：JVM 库无法参与 iOS / JS 的原生链接，所以 KMP 项目需要一份在多个平台上都能用的 API 与实现，这是 Regular Mode 存在的根本原因。
- **两种模式不是二选一，而是分阶段**：Android/JVM 项目用 Compatibility Mode 平滑接入（底层还是成熟的 opentelemetry-java），非 JVM 目标必须走 Regular Mode；同一份共享代码在构建时因为目标不同落到不同实现。
- **成熟度要按平台分开评估**：Android 已有生产使用，但核心 API 仍是 Experimental，Tracing/Logging 之外的信号还没有实现，选型时要按自己实际用的信号和目标平台核对。
- **移动端的难点在「跨会话关联」而不是「采集」**：进程随时被杀、网络时断时续，意味着 exporter 的缓冲策略、session 语义、以及事件在多次启动之间的关联方式，才是需要自己验证的部分。
- **治理归属比功能列表更重要**：SDK 放在 OpenTelemetry 之下、参与 compliance review，意味着路线图不由单一厂商决定；对要长期依赖它的团队，这是比当前功能覆盖更值得关注的点。
- 一句话概括：Kotlin SDK 让 OpenTelemetry 第一次有了「真正为客户端设计」的实现，而不是把服务端 SDK 借给手机用。

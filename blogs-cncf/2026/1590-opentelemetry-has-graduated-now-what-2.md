# OpenTelemetry 毕业了……然后呢？

> 原文标题：OpenTelemetry has graduated… now what?
> 原文链接：https://www.cncf.io/blog/2026/08/31/opentelemetry-has-graduated-now-what-2/
> 发布日期：2026-08-31
> 原文作者：Adriana Villela、Reese Lee（OTel Community Manager / OTel End User SIG Maintainer）

---

## 核心要点

- OpenTelemetry 于 2026 年 5 月正式成为 CNCF 毕业项目，与 Kubernetes、Prometheus 同级；毕业流程从 2025 年启动。
- 它是 CNCF 中贡献速度第二高的项目，仅次于 Kubernetes：累计超过 12,000 次贡献、来自 2,800 多家公司。
- traces、logs、metrics 三种核心信号均已 GA，profiling 已作为第四种信号加入；生态侧补上了 OpAMP、OTel Operator、Weaver、OTel Arrow。
- 毕业意味着 OTel 不再是"新兴标准"：贡献者健康度、安全审计、治理流程与采用广度都按任何规模的企业所要求的水平被评估过。
- 下一阶段的三条主线是新负载（agentic workflow 与 GenAI semantic conventions）、新平台（浏览器与移动端可观测性）、大规模治理（Weaver 管 schema、Packaging 打包、Injector 做零代码注入）。

## 导读

2026 年 5 月，OpenTelemetry 走完了 CNCF 的毕业流程，正式与 Kubernetes、Prometheus 并列。这篇文章由两位 OTel 社区经理执笔，先回顾了它为什么必须存在——厂商私有的 instrumentation 库造成锁定、三种信号彼此割裂、OpenTracing 与 OpenCensus 各自为战——再讲清成为毕业项目要满足的七项硬指标，最后给出社区对下一阶段的判断。对还在犹豫是否采用 OTel 的团队，这篇文章的价值主要在于那段"毕业到底意味着什么"的翻译：它把治理与流程的质量，换算成了企业采购时可以依赖的判断依据。

---

如果你错过了消息：[OpenTelemetry（OTel）已正式获得 CNCF 毕业（graduated）状态](https://www.cncf.io/announcements/2026/05/21/cloud-native-computing-foundation-announces-opentelemetrys-graduation-solidifying-status-as-the-de-facto-observability-standard/)！它现在与 [Kubernetes](https://kubernetes.io/)、[Prometheus](https://prometheus.io/) 等出色的开源项目并肩而立。这是一段漫长的旅程，我们非常兴奋……但是，然后呢？要理解我们要去哪里，先得理解我们从哪里来。

## 历史

在不那么遥远的过去，telemetry 信号并不标准化。这意味着 telemetry 格式因工具而异，每个 telemetry 厂商都在创建并维护自己的 instrumentation 库。厂商锁定是个巨大的问题：如果你想换厂商，就必须把上一家的库从代码里剥出来，替换成新厂商的库。结果就是，换厂商绝非易事。

此外，三种核心 telemetry 信号——traces、logs、metrics——被割裂对待，因此没有简单的方式把它们关联起来。正因如此，可观测性的故事是不完整的。

此前也有人尝试过标准化：[CNCF](https://cncf.io/) 的 [OpenTracing](https://opentracing.io/)，以及 Google 的 [OpenCensus](https://opencensus.io/)，它们构成了后来 OpenTelemetry 的基础。

为了只留一个标准，OpenCensus 与 OpenTracing 于 2019 年 5 月合并，形成 [OpenTelemetry](https://opentelemetry.io/)。OpenTelemetry 取了两者之长并且更进一步：它提供 traces、metrics、logs 的规范，一套标准化的 API，这些 API 的各语言实现，以及 [Collector](https://opentelemetry.io/docs/collector/)。

OpenCensus 与 OpenTracing 现在都已正式归档。OpenTracing 于 2022 年 1 月归档，OpenCensus 于 2023 年 7 月归档。

在各大可观测性厂商的支持下，加上活跃的开发者与最终用户社区，OpenTelemetry 成了 telemetry 事实上的开放标准。

## 增长

[OpenTelemetry 是 CNCF 中贡献速度第二高的项目](https://www.cncf.io/blog/2026/02/09/what-cncf-project-velocity-in-2025-reveals-about-cloud-natives-future/)，仅次于 Kubernetes。[根据 CNCF 的说法](https://www.cncf.io/announcements/2026/05/21/cloud-native-computing-foundation-announces-opentelemetrys-graduation-solidifying-status-as-the-de-facto-observability-standard/)，OpenTelemetry 拥有"超过 12,000 次贡献，来自 2,800 多家公司和各个语言专项 SIG 的数百位 maintainer"。

自项目启动以来，traces、logs 和 metrics 都已达到正式可用（GA）。[Profiling](https://opentelemetry.io/blog/2024/profiling/) 作为新的 OTel 信号被加入。[OpenTelemetry Demo](https://github.com/open-telemetry/opentelemetry-demo) 持续扩展。[OTel Collector](https://github.com/open-telemetry/opentelemetry-collector) 也在扩展，新组件不断被加入。我们还看到 OTel 生态里陆续出现了让使用更顺手的新组件，包括 [OpAMP](https://opentelemetry.io/docs/specs/opamp/)、[OTel Operator](https://opentelemetry.io/docs/platforms/kubernetes/operator/)、[OTel Weaver](https://github.com/open-telemetry/weaver) 和 [OTel Arrow](https://github.com/open-telemetry/otel-arrow)。

考虑到 OpenTelemetry 只有七年历史，这是一个非常了不起的成就。它发出了一个清晰的信号：OpenTelemetry 会长期存在。而毕业有助于把这一点固化下来。

> 💡 **译注**：为什么"毕业"对采用决策是实质性的，而不只是荣誉？CNCF 的毕业门槛里包含独立安全审计、API 稳定性与向后兼容承诺、以及文档化的治理章程。这三件事恰好是企业评估依赖时的三个否决项：审计对应供应链安全评审，API 稳定性对应"升级会不会打断我的埋点"，治理章程对应"项目会不会因为某家公司撤出而停摆"。所以毕业是把"社区热情"换算成了"采购可引用的依据"。

## 毕业！

OpenTelemetry 于 2026 年 5 月获得毕业状态，它的毕业进程从 2025 年启动。

那么，成为 CNCF 毕业项目需要什么？项目必须满足以下标准：

1. **生产采用。** [许多不同组织](https://opentelemetry.io/ecosystem/adopters/)（例如 [GitHub](https://www.youtube.com/live/vB9_SiTV5CI?si=F3jRi2w83Gp1lp_F) 和 [Farfetch](https://youtu.be/9iaGG-YZw5I?si=YDjY8N4Z4zI4uKiV)）在生产环境运行 OpenTelemetry。
2. **健全的治理。** OTel 有文档化的[治理模型](https://github.com/open-telemetry/community/blob/96374af6e5b681664d80402bdc08d9a2d439a966/governance-charter.md)，围绕选举与退出定义了清晰角色，沟通与决策透明。
3. **社区健康。** OpenTelemetry 有成熟的 PR 评审与管理流程。项目拥有[来自多个组织的一批常规贡献者](https://www.cncf.io/projects/opentelemetry)。reviewer 响应及时，确保 issue 与修复能被及时处理。
4. **安全性。** OTel 至少经历过一次独立安全审计，所有被识别出的严重问题均已修复。
5. **API 稳定性。** API 稳定、版本管理规范、按固定节奏发布，并保证向后兼容，以免破坏已有实现。
6. **文档。** OTel 的文档提供架构总览，以及用户、运维者与贡献指南。
7. **TOC 申请与评审。** 一份毕业申请模板已提交给 [CNCF 技术监督委员会（TOC）](https://www.cncf.io/people/technical-oversight-committee/)评审。你可以查看 [OTel 的提交](https://github.com/cncf/toc/issues/1739)。

如你所见，幕后有 *大量* 工作由许多专注的人完成——从 OTel maintainer，到最终用户，再到 CNCF TOC 成员。

我们要向 OpenTelemetry 社区里促成毕业的所有人致以**巨大**的谢意，尤其要感谢 [Austin Parker](https://github.com/austinlparker)——OpenTelemetry 治理委员会成员、前社区经理，他带领了与 CNCF 的毕业推进工作。

## 这对你意味着什么

那么，亲爱的读者，OpenTelemetry 毕业对你意味着什么？

[OTel End User SIG](https://opentelemetry.io/community/end-user/) 的 maintainer 之一 Dan Gomez Blanco 在[最近一篇 LinkedIn 帖子](https://www.linkedin.com/feed/update/urn:li:activity:7459538615640010752/)里说得恰到好处：

对最终用户而言，这次毕业表明 OTel 远不再是一个"新兴标准"。它的贡献者健康度、安全与质量标准、治理流程以及广泛的采用，都已被评估到任何规模企业所要求的水平。所以，如果你属于那 25% 还在观望、没有使用 OTel 的人，现在真的没有借口了。采用它的时机从来没有这么好过！

一言以蔽之：OpenTelemetry 已可用于生产，并且完全开放营业。如果你的组织一直在观望是否要用 OpenTelemetry，你已经没有借口了！

## 下一步是什么？

软件从来不会真正"完成"，OpenTelemetry 也是如此。它会继续成长与演进：从规范到 API 与 SDK，再到 Collector，以及更远的地方。

往前看，我们看到对新类型负载的可观测性有强烈需求，例如 agentic workflow，这属于新兴的[生成式 AI semantic conventions](https://opentelemetry.io/docs/specs/semconv/gen-ai/) 覆盖的领域。我们也开始处理此前关注较少的领域的挑战，例如浏览器与移动端可观测性。

更成熟的团队在寻求大规模使用 OpenTelemetry 的指引。这正是 [Weaver](https://github.com/open-telemetry/weaver) 这类工具登场的场景——它帮助团队定义并治理自己的 telemetry schema。我们也在通过 [OpenTelemetry Packaging](https://github.com/open-telemetry/opentelemetry-packaging) 把组件打包成可安装模块，以及通过 [OpenTelemetry Injector](https://github.com/open-telemetry/opentelemetry-injector) 实现零代码 instrumentation，从而让 OTel 更容易铺开。

OpenTelemetry 面前还有很长的未来，但我们也清楚，这只有依靠 maintainer 与贡献者的持续工作、当然还有最终用户持续的支持与采用，才有可能。

我们迫不及待想看到未来会发生什么，也很高兴你能一路同行。

---

## 总结

- **毕业改变的是风险画像，不是功能清单。** 安全审计、API 稳定承诺、文档化治理这三项，是企业评估依赖时最容易卡住的点；毕业意味着它们已经被外部评审过。
- **三种信号 GA、profiling 加入，等于"多信号关联"从口号变成了可落地能力。** 只采 trace 或用三家厂商各采一种信号的做法，已经不再有成本上的理由。
- **生态补齐的方向是"降低铺开成本"。** Operator 管部署、OpAMP 管远程配置、Injector 做零代码注入、Packaging 做可安装模块——都在解决同一个问题：如何在上百个服务里保持一致。
- **规模化的下一个瓶颈是 schema 治理。** Weaver 之所以重要，是因为当属性名由几十个团队各自决定时，关联与查询都会失效。
- **新领域是 agentic workflow 与端侧（浏览器 / 移动）。** GenAI semantic conventions 目前仍在演进，属于值得跟踪但不宜全部押注的阶段。
- 一句话：毕业是"可以放心押注"的信号，而下一个七年的看点是能否把 OTel 从服务端 SDK 扩展成覆盖端侧与智能体的统一语义层。

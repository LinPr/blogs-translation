# OpenTelemetry 毕业了……然后呢？

> 原文标题：OpenTelemetry Has Graduated… Now what?
> 原文链接：<https://opentelemetry.io/blog/2026/otel-grad-now-what/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry 于 2026 年 5 月正式达成 CNCF 毕业（Graduated）状态，与 Kubernetes、Prometheus 并列成为顶级项目
- 这标志着 OpenTelemetry 在生产采用、治理、社区健康、安全、API 稳定性、文档等方面达到企业级标准
- 毕业传递明确信号：OpenTelemetry 不再是"新兴标准"，而是生产就绪的可观测性事实标准

## 导读

如果你错过了这条消息：[OpenTelemetry（OTel）已正式获得 CNCF 毕业状态](https://www.cncf.io/announcements/2026/05/21/cloud-native-computing-foundation-announces-opentelemetrys-graduation-solidifying-status-as-the-de-facto-observability-standard/)！它现在与 [Kubernetes](https://kubernetes.io)、[Prometheus](https://prometheus.io/) 等优秀的开源项目比肩而立。这是一段漫长的旅程，我们非常激动……可是，然后呢？要理解我们将去往何方，先要理解我们从何而来。（全文分 5 个小节展开。）

---

## 历史

在并不遥远的过去，遥测信号并未标准化。这意味着遥测格式因工具而异，每家遥测厂商各自创建并维护自己的插桩库。厂商锁定是个大麻烦：想换厂商，你得把上一家厂商的库从代码里剥出来，再换成新厂商的库。因此更换厂商从来不是一件小事。

此外，三大核心遥测信号——traces、logs、metrics——当时被当作各自独立的东西，没有简单的方式把它们关联起来。正因如此，可观测性的故事并不完整。

此前也曾有过标准化的尝试：[CNCF](https://cncf.io) 的 [OpenTracing](https://opentracing.io)，以及 Google 的 [OpenCensus](https://opencensus.io)，它们构成了后来 OpenTelemetry 的基础。

![OpenTelemetry 时间线](./otel-timeline.png 'OpenTelemetry 时间线')

为了形成统一标准，OpenCensus 与 OpenTracing 于 2019 年 5 月合并为 [OpenTelemetry](https://opentelemetry.io)。OpenTelemetry 取两者之长并更进一步，提供了 traces、metrics 和 logs 规范，一套标准化 API，以及这些 API 的多语言实现，外加 [Collector](https://opentelemetry.io/docs/collector)。

OpenCensus 与 OpenTracing 现已正式归档。OpenTracing 于 2022 年 1 月归档，OpenCensus 于 2023 年 7 月归档。

在所有主要可观测性厂商的支持，以及活跃的开发者与最终用户社区推动下，OpenTelemetry 成为了事实上的遥测开放标准。

> 💡 **译注**：Traces、metrics、logs 是 OTel 的三大核心 Signal（信号）；后来 Profiling 也作为新信号加入。Collector 是 OTel 提供的遥测数据接收/处理/导出代理组件。

## 增长

[OpenTelemetry 是 CNCF 中活跃度排名第二的项目](https://www.cncf.io/blog/2026/02/09/what-cncf-project-velocity-in-2025-reveals-about-cloud-natives-future/)，仅次于 Kubernetes。[据 CNCF](https://www.cncf.io/announcements/2026/05/21/cloud-native-computing-foundation-announces-opentelemetrys-graduation-solidifying-status-as-the-de-facto-observability-standard/)，OpenTelemetry 有“超过 12,000 次贡献，来自超过 2,800 家公司和数百位遍布各语言 SIG 的维护者”。

自诞生以来，traces、logs、metrics 已达到正式可用（GA）。[Profiling](https://opentelemetry.io/blog/2024/profiling) 作为新的 OTel 信号被加入。[OpenTelemetry Demo](https://github.com/open-telemetry/opentelemetry-demo) 持续扩展。[OTel Collector](https://github.com/open-telemetry/opentelemetry-collector) 不断壮大，新组件定期加入。我们还看到 OTel 生态为了更易用而新增了若干组件，包括 [OpAMP](https://opentelemetry.io/docs/specs/opamp/)、[OTel Operator](https://opentelemetry.io/docs/platforms/kubernetes/operator/)、[OTel Weaver](https://github.com/open-telemetry/weaver) 和 [OTel Arrow](https://github.com/open-telemetry/otel-arrow)。

考虑到 OpenTelemetry 仅有七年历史，这是一项非常了不起的成就。它发出了清晰的信号：OpenTelemetry 会长期存在。而毕业进一步巩固了这一点。

## 毕业！

OpenTelemetry 于 2026 年 5 月取得毕业状态，其毕业之路始于 2025 年。

要成为 CNCF 毕业项目需要满足哪些条件？项目须达成以下标准：

1. **生产级采用。** [许多不同组织](https://opentelemetry.io/ecosystem/adopters/)，如 [GitHub](https://www.youtube.com/live/vB9_SiTV5CI?si=F3jRi2w83Gp1lp_F) 和 [Farfetch](https://youtu.be/9iaGG-YZw5I?si=YDjY8N4Z4zI4uKiV)，在生产环境运行 OpenTelemetry。
2. **健全的治理。** OTel 有成文的[治理模型](https://github.com/open-telemetry/community/blob/96374af6e5b681664d80402bdc08d9a2d439a966/governance-charter.md)，对选举与退出有明确角色定义，并保持透明的沟通与决策。
3. **社区健康。** OpenTelemetry 建立了 PR 评审与管理流程。项目[有来自多个组织的众多常规贡献者](https://www.cncf.io/projects/opentelemetry)。评审者响应及时，确保 issue 和修复及时处理。
4. **安全。** OTel 至少经历过一次独立安全审计，所有被识别出的关键问题均已修复。
5. **API 稳定性。** API 稳定、版本规范、按节奏发布，并保证向后兼容以不破坏既有实现。
6. **文档。** OTel 文档提供了架构概览，以及面向用户、运维者和贡献者的指南。
7. **TOC 申请与评审。** 毕业申请模板已提交给 [CNCF 技术监督委员会（TOC）](https://www.cncf.io/people/technical-oversight-committee/)评审。可查看 [OTel 的提交](https://github.com/cncf/toc/issues/1739)。

如你所见，幕后有大量工作由许多专注的人完成——从 OTel 维护者、最终用户到 CNCF TOC 成员——才让这一切发生。

我们要向所有让毕业成为现实的 OpenTelemetry 社区成员**致以衷心感谢**，尤其是 [Austin Parker](https://github.com/austinlparker)，OpenTelemetry 治理委员会成员、前社区经理，由他牵头与 CNCF 推进了毕业工作。

## 这对你意味着什么

那么，OpenTelemetry 毕业对你，亲爱的读者，意味着什么？

[OTel End User SIG](https://opentelemetry.io/community/end-user/) 的维护者之一 Dan Gomez Blanco 在[最近一篇 LinkedIn 帖子](https://www.linkedin.com/feed/update/urn:li:activity:7459538615640010752/)里说得很到位：

> 对最终用户而言，这次毕业标志着 OTel 远非“新兴标准”。其贡献者健康度、安全与质量标准、治理流程以及广泛采用，都已被评估为达到任何规模企业所需水平。所以，如果你还属于那 25% 没用 OTel 的怀疑者，真的再没有借口了。现在正是采纳它的最好时机！

一句话：OpenTelemetry 已生产就绪，完全开门营业。如果你的组织此前对采用 OpenTelemetry 犹豫不决，你再也没有借口了！

## 接下来呢？

软件从来不真正“完成”，OpenTelemetry 也不例外。它将持续增长与演进：从规范到 API 与 SDK，再到 Collector，乃至更远。

展望未来，我们看到围绕新型工作负载（如 agentic workflow）的强烈可观测性需求，这一领域正由新兴的[生成式 AI 语义约定](https://opentelemetry.io/docs/specs/semconv/gen-ai/)覆盖。我们也正在攻克此前关注较少的领域，例如浏览器与移动端可观测性。

更成熟的团队正在寻找大规模使用 OpenTelemetry 的指引。这正是 [Weaver](https://github.com/open-telemetry/weaver) 这类工具的用武之地，它帮助团队定义并治理自己的遥测 schema。我们也在通过 [OpenTelemetry Packaging](https://github.com/open-telemetry/opentelemetry-packaging) 把组件打包成可安装模块，并通过 [OpenTelemetry Injector](https://github.com/open-telemetry/opentelemetry-injector) 实现零代码插桩，让 OTel 更易推广。

OpenTelemetry 还有很长的未来，但我们也清楚，这一切只能靠维护者与贡献者的持续工作，当然也靠最终用户的持续支持与采用来实现。

我们迫不及待想知道未来会带来什么，也很高兴有你同行。

---

## 总结

**关键结论**

- OpenTelemetry 于 2026 年 5 月正式达成 CNCF 毕业（Graduated）状态，与 Kubernetes、Prometheus 并列成为顶级项目
- 这标志着 OpenTelemetry 在生产采用、治理、社区健康、安全、API 稳定性、文档等方面达到企业级标准
- 毕业传递明确信号：OpenTelemetry 不再是"新兴标准"，而是生产就绪的可观测性事实标准

**行文脉络**

- 历史
- 增长
- 毕业！
- 这对你意味着什么
- 接下来呢？

*（本段由正文结构与核心要点自动整理。）*

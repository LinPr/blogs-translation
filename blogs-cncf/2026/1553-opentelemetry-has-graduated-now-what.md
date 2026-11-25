# OpenTelemetry 毕业了……然后呢？

> 原文标题：OpenTelemetry has graduated… Now what?
> 原文链接：https://www.cncf.io/blog/2026/07/24/opentelemetry-has-graduated-now-what/
> 发布日期：2026-07-24
> 原文作者：Adriana Villela（Dynatrace）、Reese Lee（New Relic）

---

## 核心要点

- OpenTelemetry 于 **2026 年 5 月**正式成为 CNCF 毕业项目（graduated），从 2025 年开始走毕业流程；它是 CNCF 中**速度第二**的项目，仅次于 Kubernetes。
- 规模数据：**超过 12,000 次贡献、来自 2,800 多家公司**、数百名 maintainer；traces / logs / metrics 三大信号均已 GA，Profiling 作为新信号加入。
- 毕业评审的 7 项硬指标：生产采用、健壮治理、社区健康、安全审计、API 稳定性、文档完备、TOC 申请与评审——任何一项不过都毕不了业。
- 毕业的真实含义是「不再是新兴标准」：对任何规模的企业而言，贡献者健康度、安全与质量标准、治理流程、采用广度都已被评估到「够格」的水平。
- 接下来三条主线：**GenAI / agentic 工作流**的语义约定、**浏览器与移动端**可观测性、以及**规模化落地**工具链（Weaver 管 schema、OpenTelemetry Packaging 打包成可安装模块、OpenTelemetry Injector 做零代码插桩）。

## 导读

OpenTelemetry 毕业的新闻稿很多人看过，但「毕业」到底走了哪些关卡、通过之后对使用者意味着什么、下一个七年往哪走，这三件事很少被一次讲清。这篇文章由 End User SIG 的两位成员写成，先回溯 OpenCensus 与 OpenTracing 合并的历史包袱，再逐条拆解 CNCF 毕业标准，最后给出路线图上三个明确的方向。如果你还在用「它是不是还不够成熟」作为暂缓上 OTel 的理由，这篇是一次集中反驳。

---

如果你错过了消息：[OpenTelemetry（OTel）已正式获得 CNCF 毕业项目身份](https://www.cncf.io/announcements/2026/05/21/cloud-native-computing-foundation-announces-opentelemetrys-graduation-solidifying-status-as-the-de-facto-observability-standard/)！它现在骄傲地与其他优秀开源项目并列，比如 [Kubernetes](https://kubernetes.io/) 和 [Prometheus](https://prometheus.io/)，这里只举两个例子。这是一段漫长的旅程，我们非常激动……但是，然后呢？要理解我们要去哪里，先理解我们从哪里来很重要。

## 历史

在不那么遥远的过去，遥测信号并没有标准化。这意味着遥测格式因工具而异，每个遥测厂商都在创建和维护自己的插桩库。厂商锁定是个巨大的问题：如果你想换厂商，就得把上一家厂商的库从代码里剥掉，替换成新厂商的库。结果就是，换厂商是一项相当不轻松的任务。

此外，三大核心遥测信号——traces、logs 和 metrics——被当作彼此独立的东西，因此没有简单的方法把它们关联起来。也正因如此，可观测性的故事是不完整的。

此前已经有过标准化的尝试：[CNCF](https://cncf.io/) 的 [OpenTracing](https://opentracing.io/)，以及 Google 的 [OpenCensus](https://opencensus.io/)，它们构成了后来 OpenTelemetry 的基础。

为了得到一个单一标准，OpenCensus 和 OpenTracing 在 2019 年 5 月合并成为 [OpenTelemetry](https://opentelemetry.io/)。OpenTelemetry 取两家之长，并且不止于此：它提供 traces、metrics 和 logs 的规范，一套标准化的 API，这些 API 在各语言下的具体实现，以及 [Collector](https://opentelemetry.io/docs/collector/)。

OpenCensus 和 OpenTracing 现在都已正式归档。OpenTracing 于 2022 年 1 月归档，OpenCensus 于 2023 年 7 月归档。

在所有主流可观测性厂商的支持下，加上活跃的开发者与最终用户社区，OpenTelemetry 成为了遥测事实上的开放标准。

> 💡 **译注**：为什么三大信号「能关联」这件事比「有标准格式」更关键？因为排障时真正花时间的不是找不到数据，而是找到了却拼不起来——trace 显示某个 span 慢了，但你不知道那台机器当时的 CPU 指标，也不知道同一时刻日志里报了什么。OpenTelemetry 的做法是给所有信号加上同一套 Resource 属性与统一的上下文（trace_id / span_id 写进日志、exemplar 把 trace 挂到指标上），让「按 trace_id 把三类数据拉到一起」变成默认能力。这也是它能取代 OpenTracing（只有 trace）和 OpenCensus（只有 trace + metrics）的根本原因。

## 成长

[OpenTelemetry 是 CNCF 中速度第二高的项目](https://www.cncf.io/blog/2026/02/09/what-cncf-project-velocity-in-2025-reveals-about-cloud-natives-future/)，仅次于 Kubernetes。[根据 CNCF 的数据](https://www.cncf.io/announcements/2026/05/21/cloud-native-computing-foundation-announces-opentelemetrys-graduation-solidifying-status-as-the-de-facto-observability-standard/)，OpenTelemetry 拥有「超过 12,000 次贡献，来自 2,800 多家公司和数百名 maintainer，分布在各语言专属的 Special Interest Group（SIG）中」。

自诞生以来，traces、logs 和 metrics 都已达到正式可用（GA）。[Profiling](https://opentelemetry.io/blog/2024/profiling/) 作为 OTel 的新信号被加入。[OpenTelemetry Demo](https://github.com/open-telemetry/opentelemetry-demo) 不断扩展。[OTel Collector](https://github.com/open-telemetry/opentelemetry-collector) 也在扩展，新组件定期加入。我们还看到 OTel 生态新增了一批让使用更顺手的组件，包括 [OpAMP](https://opentelemetry.io/docs/specs/opamp/)、[OTel Operator](https://opentelemetry.io/docs/platforms/kubernetes/operator/)、[OTel Weaver](https://github.com/open-telemetry/weaver) 和 [OTel Arrow](https://github.com/open-telemetry/otel-arrow)。

考虑到 OpenTelemetry 才七岁，这已经是非常了不起的成就。它传递了一个清晰的信号：OpenTelemetry 会长期存在。而毕业有助于把这一点固定下来。

## 毕业！

OpenTelemetry 在 2026 年 5 月获得毕业身份，而它走向毕业的路径从 2025 年就开始了。

那么，要成为一个 CNCF 毕业项目需要什么？项目必须满足以下标准：

1. **生产采用。** [许多不同的组织](https://opentelemetry.io/ecosystem/adopters/)，例如 [GitHub](https://www.youtube.com/live/vB9_SiTV5CI?si=F3jRi2w83Gp1lp_F) 和 [Farfetch](https://youtu.be/9iaGG-YZw5I?si=YDjY8N4Z4zI4uKiV)，在生产环境运行 OpenTelemetry。
2. **健壮的治理。** OTel 有成文的[治理模型](https://github.com/open-telemetry/community/blob/96374af6e5b681664d80402bdc08d9a2d439a966/governance-charter.md)，围绕选举与退役明确定义了角色，并有透明的沟通与决策机制。
3. **社区健康。** OpenTelemetry 建立了 PR review 与管理的流程。项目拥有[来自多个组织的一批常规贡献者](https://www.cncf.io/projects/opentelemetry)。reviewer 响应及时，确保 issue 与修复能被及时处理。
4. **安全。** OTel 至少经历过一次独立安全审计，所有被识别出的严重问题都已修复。
5. **API 稳定性。** API 稳定、版本管理得当、按固定节奏发布，并保证向后兼容，从而不破坏既有实现。
6. **文档。** OTel 的文档提供架构总览，以及用户指南、运维指南和贡献指南。
7. **TOC 申请与评审。** 毕业申请模板已提交给 [CNCF 技术监督委员会（TOC）](https://www.cncf.io/people/technical-oversight-committee/)评审。你可以查看 [OTel 的提交材料](https://github.com/cncf/toc/issues/1739)。

如你所见，有很多人在幕后做了*大量*工作——从 OTel maintainer 到最终用户，再到 CNCF TOC 成员，才让这件事发生。

我们要向 OpenTelemetry 社区里促成毕业的所有人致以**巨大**的感谢，尤其是 [Austin Parker](https://github.com/austinlparker)——OpenTelemetry 治理委员会成员、前社区经理，他牵头推进了与 CNCF 的毕业工作。

## 这对你意味着什么

那么，亲爱的读者，OpenTelemetry 毕业对你意味着什么？

[OTel End User SIG](https://opentelemetry.io/community/end-user/) 的 maintainer 之一 Dan Gomez Blanco 在[最近一篇 LinkedIn 帖子](https://www.linkedin.com/feed/update/urn:li:activity:7459538615640010752/)里说得非常好：

> 对最终用户来说，这次毕业释放的信号是：OTel 早已不是「新兴标准」。它的贡献者健康度、安全与质量标准、治理流程以及广泛采用，都已经被评估到任何规模的企业所要求的水平。所以，如果你属于那 25% 还没用 OTel 的怀疑者，现在真的没有借口了。采用它的最佳时机从未如此之好！

一句话概括：OpenTelemetry 已经生产可用，也完全准备好被采用。如果你的组织此前一直在观望 OpenTelemetry，那你已经没有借口了！

## 下一步是什么？

软件从来没有真正的「完成」，OpenTelemetry 也一样。它会继续成长和演进：从规范到 API 与 SDK，到 Collector，再到更远的地方。

展望未来，我们看到对新型工作负载的可观测性有强烈需求，比如 agentic 工作流——这一领域正由新兴的[生成式 AI 语义约定](https://opentelemetry.io/docs/specs/semconv/gen-ai/)覆盖。我们也在处理此前关注较少的领域中的挑战，比如浏览器端与移动端可观测性。

更成熟的团队在寻求「如何规模化使用 OpenTelemetry」的指导。这正是 [Weaver](https://github.com/open-telemetry/weaver) 这类工具发挥作用的地方——它帮助团队定义并治理自己的遥测 schema。我们还在通过 [OpenTelemetry Packaging](https://github.com/open-telemetry/opentelemetry-packaging) 把组件打包成可安装模块，以及通过 [OpenTelemetry Injector](https://github.com/open-telemetry/opentelemetry-injector) 支持零代码插桩，从而让 OTel 更容易铺开。

OpenTelemetry 前方还有很长的未来，但我们也清楚，这一切只有依靠 maintainer 与贡献者的持续工作，当然还有最终用户持续的支持与采用，才有可能。

我们迫不及待想知道未来会带来什么，也很高兴你能一路同行。

---

## 总结

- **毕业改变的是采购与决策依据，不是技术能力**：API 早已稳定，真正被评估的是治理、安全、贡献者健康这些「组织级」指标——它们决定了一个企业敢不敢把它放进关键路径。
- **七项标准里最容易被低估的是第 3 和第 4 项**：社区健康（review 是否及时、贡献者是否跨组织）和安全审计（严重问题是否已修复）无法靠堆代码达标，只能靠长期运营。
- **三大信号 GA + Profiling 加入，意味着选型范围已经确定**：不必再等「下一个信号」，现在的重点从「OTel 支持什么」转向「如何把已有信号关联好、治理好」。
- **规模化的瓶颈在 schema 与交付形态**：Weaver 解决「语义约定怎么定义和治理」，Packaging 与 Injector 解决「怎么低成本铺到成千上万个工作负载上」——这两件事才是成熟团队接下来真正卡住的地方。
- **GenAI 与浏览器 / 移动端是下一片空地**：agentic 工作流的语义约定仍在早期，浏览器与移动端此前投入较少，这两处的标准话语权还没定。

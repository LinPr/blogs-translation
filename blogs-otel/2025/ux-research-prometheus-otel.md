# Prometheus 应当如何处理 OpenTelemetry 资源属性？——一份 UX 研究报告

> 原文标题：How Should Prometheus Handle OpenTelemetry Resource Attributes? - A UX Research Report
> 原文链接：<https://opentelemetry.io/blog/2025/ux-research-prometheus-otel/>
> 发布日期：2025-05-29

---

## 核心要点

- 当前主流的三种处理方式（全部映射为标签、选择性提升、target_info 模式）都存在技术或用户体验上的问题
- 研究发现，Prometheus 和 OTel 社区早期沟通不足、设计哲学差异（拉取 vs 推送、监控 vs 探索性遥测）导致了当前的互操作性挑战
- 报告提出了短期和长期解决方案，包括改进文档、利用 OTel 的 telescoping 模式、引入实体框架和元数据存储等

## 导读

2025 年 5 月 29 日，我通过 [Linux Foundation Mentorship Program](https://mentorship.lfx.linuxfoundation.org/project/36e3f336-ce78-4074-b833-012015eb59be) 完成了在 Prometheus 的导师制实习。我的项目旨在了解 Prometheus 如何处理 OpenTelemetry 资源属性，以及如何改善用户在这方面的体验。我的工作是开展用户研究，从用户视角来理解这一挑战。在三个月的时间里，我进行了用户与利益相关者访谈、发起了一份问卷调查，并对结果做了分析。（全文分 9 个小节展开。）

---

2025 年 5 月 29 日，我通过
[Linux Foundation Mentorship Program](https://mentorship.lfx.linuxfoundation.org/project/36e3f336-ce78-4074-b833-012015eb59be)
完成了在 Prometheus 的导师制实习。我的项目旨在了解 Prometheus 如何处理 OpenTelemetry 资源属性，以及如何改善用户在这方面的体验。我的工作是开展用户研究，从用户视角来理解这一挑战。在三个月的时间里，我进行了用户与利益相关者访谈、发起了一份问卷调查，并对结果做了分析。

在这篇文章中，我将分享我是如何开展研究的、发现了什么，以及相关社区今后可以从哪里着手。

## 项目背景

OpenTelemetry（OTel）有一个叫做
[resource](https://opentelemetry.io/docs/concepts/resources/)（资源）属性的概念，它是一些关于指标来源的附加信息，比如生成该指标的服务、主机或环境。Prometheus 是一个时序数据库，使用标签（label）来标识和查询指标。如果把资源属性转换为标签，可能会引发所谓的"基数爆炸"（cardinality explosion），本质上就是产生了过多唯一的标签组合，使系统不堪重负。这种情况通常发生在属性频繁变化或包含大量唯一值时，例如用户 ID 或 pod 名称。

> 💡 **译注**：基数（Cardinality）在这里指某个标签上不同取值的数量。标签的基数越高，时序数据库需要存储和索引的唯一时间序列就越多，会带来内存与查询性能压力。

目前主要有三种应对这一挑战的方式：

- **把所有资源属性都映射为标签**：这会引发基数爆炸问题，尤其是对于属性数量多或属性值频繁变化的应用。
- **选择性提升（Selective promotion）**：由用户手动挑选足够重要的资源属性，将其转换为 Prometheus 标签。
- **target info 模式**：把所有资源属性放入一个名为 `target_info` 的独立指标中。当用户需要查询涉及特定资源属性的指标时，必须在 target_info 与实际指标之间执行一次"join"（连接）。

这些方案在技术上并不差，但用户体验并不理想。因此我开展了这项研究，以了解 Prometheus 维护者们在用户体验上可能遗漏了什么。

研究目标如下：

- 了解工程师当前如何将 OpenTelemetry 资源属性与 Prometheus 配合使用
- 识别当前集成中的痛点
- 发掘用户对资源属性应当如何呈现的期望

## 研究方法

我的研究方法是定性研究与定量研究相结合。我先从利益相关者访谈入手，了解历史背景，并评估他们对由研究引发的变更持何种开放态度。我访谈的利益相关者涵盖了多种角色，从项目创始人和联合创始人，到具备历史背景的资深维护者，以及更直接参与资源属性处理相关挑战的人。

随后，我对用户进行了访谈，直接聆听实际使用这些工具的人的声音。最后，我通过一份问卷覆盖更广泛的受众，并验证访谈中所听到的内容。

## 利益相关者访谈洞察

我与 6 位利益相关者进行了交流——每个项目各 3 位：

**Prometheus 利益相关者：**

- [Julius Volz](https://github.com/juliusv) – Prometheus 联合创始人
- [Beorn Rabestein](https://github.com/beorn7) – Prometheus 资深维护者
- [Richard Hartmann](https://github.com/RichiH) – OpenMetrics 联合创始人、Prometheus 维护者

**OpenTelemetry 利益相关者：**

- [Juraci Paixão Kröhling](https://github.com/jpkrohling) – OpenTelemetry 治理委员会成员
- [Josh Suereth](https://github.com/jsuereth) – OpenTelemetry 技术委员会成员
- [Austin Parker](https://github.com/austinlparker) – OpenTelemetry 联合创始人、治理委员会成员

与利益相关者的交流带来了若干有趣的发现：

- Prometheus 和 OpenTelemetry 社区之间过去的沟通并不顺畅，这阻碍了他们早期的协作。
- 当前存在的许多互操作性问题，根源在于两个项目建立在不同的哲学与技术基础之上。

  > "如果我们思考探索性场景或用例，就能为 OpenTelemetry 背后的很多设计决策正名；而如果我们思考面向海量基础设施的指标、扩展与监控，Prometheus 的设计决策同样站得住脚。两者都有非常充分的理由。" ——
  > _Juraci Paixão Kröhling_

  <!-- markdownlint-disable no-shortcut-ref-link -->

  > "我认为[互操作性问题]中最大的一个是 push 和 pull 之间的差异。" —— _Julius Volz_

  Julius 随后进一步说明，他关注的并非仅仅是投递机制本身。用他的话说：

  > "使用 OTLP 向 Prometheus 推送指标最大的弊端之一，在于你会丢掉 Prometheus 作为监控系统的核心特性之一：它那基于动态服务发现信息的拉取式指标采集模型（因此 Prometheus 总是知道当前应当存在哪些目标），以及由此带来的、通过对每个目标抓取生成的合成 'up' 指标实现的自动目标健康监控。"

- 双方都认同把用户需求放在首位的重要性，即便各自都会坚守一些不可妥协的底线（例如 Prometheus 保留其 pull 模型，且不疏远现有用户）。

访谈给我的一个关键启示是：当前的互操作性问题并非失败，而是不同社区在不同时间解决不同问题的自然结果。看到两个项目如今携手合作、改善用户体验，令人欣慰。

## 用户访谈洞察

用户访谈与利益相关者访谈一样具有启发性。我原本计划访谈约 10 位用户（ admittedly 有雄心），最终访谈了 7 位，他们都分享了极为有用的视角。

用户反映最突出的痛点是当前集成下执行 join 操作的复杂性。另一个被提及的问题是由字符集限制导致的指标名不匹配，但据我所知这一问题已得到解决——近期的 Prometheus 版本已支持 UTF-8 字符（尽管这带来了更繁琐的 PromQL 带引号选择器语法）。

关于心智模型，许多用户（无论是访谈对象还是问卷 respondent）并不区分资源属性与 Prometheus 标签。他们倾向于把两者视为一回事。

> "我会期望资源属性作为一项规则，与附加在 tracer、metric 上的属性被完全同等对待……我不会在它们之间划定边界。" —— _访谈参与者 1_

我还了解到人们为处理各自用例中的资源属性问题而采用的各种变通方法。有人把选定的资源属性提升为标签，有人在 OpenTelemetry Collector 层面处理转换以避免在 Prometheus 中处理，还有人转换全部属性——不过通常只在属性数量较少时才这么做。

## 问卷洞察

问卷帮助我对访谈中所听到的内容进行量化，并触达更广泛的受众。截至撰稿时，我们共收到 134 份回复，其中 61 份来自我们的目标群体——同时使用 OTel 和 Prometheus 的人。

以下是关键发现：

- 用户在概念上并不把资源属性与普通标签区分看待，然而当前实现却把它们当作单独的元数据处理。
- 复杂的 join 语法是采用上的一大障碍，普通开发者无法编写访问资源属性的基本查询。
- 手动属性提升带来运维开销，且随着团队规模和复杂度的增长而扩展性不佳。
- 78% 的 respondent 表示文档缺口是他们在使用资源属性时的一大挑战。

![一张柱状图，展示 OpenTelemetry 资源属性在 Prometheus 中遇到的挑战](<https://opentelemetry.io/blog/2025/ux-research-prometheus-otel/Chart.PNG)

问卷结果的模式与定性研究的发现一致。详细结果见
[匿名问卷回复](https://github.com/prometheus-community/ux-research/blob/acc0194a79aa0f2ee1c6eb93462c9488d236a275/prom-otel-research/survey-results.csv?from_branch=main)。

## 我未曾料到却学到的（确实学到了）

我开展这项研究的初衷是了解用户在资源属性处理上的痛点，但我也发现了一些出乎意料却很重要的结论。

最令人惊讶的发现之一，是意识到
[OpenTelemetry 的资源检测（Resource Detection）特性](https://opentelemetry.io/docs/specs/otel/resource/#telescoping)
允许用户基于相关性选择性地保留或丢弃资源属性，所用到的概念模式有时被称为"telescoping"（望远镜式逐层取舍）。尽管它颇具潜力，许多用户、甚至部分 Prometheus 社区成员似乎对它并不知情。这种认知缺失可能促成了"join"模式的采用，而后者已被证明存在问题。

这突显出一个更广泛的问题：文档与教育缺口是重大障碍。在我们的问卷中，78% 的 respondent 将文档缺口列为挑战。

另一个关键认识是，诸如依赖 join 之类的早期集成决策，是在对彼此工具能力缺乏完整理解的情况下做出的——这是 Prometheus 与 OpenTelemetry 社区之间缺乏早期协作与沟通的必然结果。

## 建议的解决方案

基于与利益相关者和终端用户的交流，以下是提出的一些解决方案，按短期可行与长期愿景分组。

### 短期解决方案

- **改进属性处理文档**：既然用户发现提升属性比在 target info 上做 join 更容易，那么或许应弱化（甚至逐步淘汰）关于 join 的文档，同时让
  [属性提升文档](https://prometheus.io/docs/guides/opentelemetry/#promoting-resource-attributes)
  对尚不知晓此选项的人更显眼。OpenTelemetry 中资源检测的 telescoping 模式也值得更多曝光和妥善文档化。此外，用户建议编制整合性的 Prometheus–OpenTelemetry 文档，清晰说明两个系统如何处理资源属性。

### 长期愿景

- **实体框架（Entity framework）**：OpenTelemetry 正在发展的实体概念可以帮助 Prometheus 区分标识性属性与描述性属性。这将指引哪些属性成为标签，哪些被存储或过滤掉。

- **元数据存储**：利益相关者还讨论了为 Prometheus 本身添加一等公民（first-class）元数据支持的想法。这将允许某些资源属性以元数据（而非标签）形式存储，避免基数成本，同时保持信息可用于查询或 join。

- **扩展以支持探索性遥测**：这可能有点超前，但 Prometheus 可以考虑扩展其范围，以更好地支持探索性遥测用例。利益相关者对变更持开放态度，只要 Prometheus 的核心架构保持不变、现有用户不被疏远。这意味着还有演进空间，尤其是当新能力能补充而非取代现有行为时。

  > 我认为 OTel 和 Prometheus 出发点就截然不同，对遥测应当如何运作有着不同假设。因此，Prometheus 在时序存储上非常强势……而 OTel 则来自 tracing 背景，意味着它比 Prometheus 更具探索性。所以用 Prometheus，我大概事先就知道需要什么。用 OpenTelemetry，我不知道我可能需要什么，于是把所有东西都存下来。 —— _Juraci Paixão Kröhling_

- **跨信号关联（Cross-signal correlation）**：用户提到使用能够摄取所有遥测类型、并在单一系统中关联指标、traces 和 logs 的平台。虽然 Prometheus 可能仍会专注于指标，但它可以启用相关工具，把指标与存储在其他数据库中的遥测数据关联起来。Prometheus 目前支持
  [exemplars](https://prometheus.io/docs/specs/om/open_metrics_spec/#exemplars)，允许把指标链接到 traces，但这基本就是其范围所在。它们依赖 tracing 的存在，这使得在 traces 不可用或未插桩的环境中用处不大。

  > "OpenCensus 中一个关键的创新在于……你可以按请求拆分 CPU 使用，得到一个指标说'这是按请求的 CPU 使用'。在 OpenCensus 中你能做到这件事，因为它全部是基于上下文的指标。" —— _Josh Suereth_

仍有许多工作要做。两个社区需要时间来开发和测试解决方案。但我为这项研究提供了一个以用户为中心的基础而感到自豪。

如果你对这些想法相关的持续讨论、提案和反馈感兴趣，可以查看记录一切的 GitHub 仓库：
[OpenTelemetry Resource Attributes in Prometheus UX Research](https://github.com/prometheus-community/ux-research/tree/a2f8c6684321fd04de7b94cfbd39a48bb1d7beb4/prom-otel-research?from_branch=main)

## 致谢

这篇文章若不感谢我出色的导师们就不算完整：
[Amy Super](https://github.com/amy-super)、
[Andrej Kiripolsky](https://github.com/AndrejKiri) 和
[Arthur Silva Sens](https://github.com/ArthurSens) ——感谢你们信任我承担这项富有挑战的项目，并如此深切地关注我的职业旅程。你们才是真正的明星。

感谢所有投入时间参与的利益相关者和用户：感谢你们参与这项工作并坦诚地反馈。你们的洞察让这项研究有意义。

## 我的下一步

我很乐意继续在 UX 与云原生系统交汇的领域工作。如果你知道与这次导师制类似的机会，我很希望听到你的消息！我是个努力工作的人——问我的导师就知道。

---

## 总结

**关键结论**

- 当前主流的三种处理方式（全部映射为标签、选择性提升、target_info 模式）都存在技术或用户体验上的问题
- 研究发现，Prometheus 和 OTel 社区早期沟通不足、设计哲学差异（拉取 vs 推送、监控 vs 探索性遥测）导致了当前的互操作性挑战
- 报告提出了短期和长期解决方案，包括改进文档、利用 OTel 的 telescoping 模式、引入实体框架和元数据存储等

**行文脉络**

- 项目背景
- 研究方法
- 利益相关者访谈洞察
- 用户访谈洞察
- 问卷洞察
- 我未曾料到却学到的（确实学到了）
- 建议的解决方案
- 致谢

*（本段由正文结构与核心要点自动整理。）*

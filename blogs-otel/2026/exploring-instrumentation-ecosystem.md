# 探索 OpenTelemetry 插桩生态

> 原文标题：Exploring the OpenTelemetry Instrumentation Ecosystem
> 原文链接：<https://opentelemetry.io/blog/2026/exploring-instrumentation-ecosystem/>
> 发布日期：2026-09-25

---

## 核心要点

- OpenTelemetry 的插桩生态已经非常庞大：数百个仓库、多种语言 SDK、几十个 auto-instrumentation
- 但随着规模增长，一个结构性问题浮现出来——「声明的遥测」和「实际发出的遥测」之间存在差距
- 文档说某个 instrument 会发 http.request.method，但真实运行时可能根本没发

## 导读

OpenTelemetry 的组成部分很多：API、SDK、协议、语义约定、插桩，以及 Collector 这类工具。API 和协议定义了遥测如何被创建和交换，而插桩才是真正观察应用内部发生了什么、并把它转成遥测的那个部分。语义约定则为编写插桩的人提供了描述「在观察什么」的共用方式。（全文分 5 个小节展开。）

---

这个设计的美妙之处在于：完全独立的作者可以在不同语言里为不同的库编写插桩，产出的遥测却遵循同一份契约。无论由哪个库、哪种语言产生，一个 HTTP 请求看起来就是一个 HTTP 请求。用户随后就能基于这份共享理解去构建查询、仪表盘和其他工具。既然我们已经就约定达成一致，一切就该对得上。

可实际上并没有，至少目前还没有。

约定会演进，而领域往往要花好几年才能稳定下来。HTTP 在 2019 年 6 月进入规范，其核心约定直到 2023 年 11 月才达到稳定。Database 大约同期起步，直到 2025 年 5 月才走到那一步。

下图对比 HTTP 与 Database 两个语义约定领域的推进节奏：

```
             2019        2020        2021        2022        2023        2024        2025
             │           │           │           │           │           │           │

  HTTP
                  ●────────────────────────────────────────────────────▶

  Database
                 ●───────────────────────────────────────────────────────────●────●──────▶

  ① HTTP      2019-06 进入规范  →  2023-11 核心约定稳定（2023-12 列出 legacy 属性）
  ② Database  2019-05 进入规范  →  2024-05 属性迁移  →  2024-10 RC  →  2025-05 稳定
```

<figure><img src="/blog/2026/exploring-instrumentation-ecosystem/semconv-timeline.png"
			alt="对比两个语义约定领域的时间线。HTTP 于 2019 年 6 月进入规范，其核心约定于 2023 年 11 月达到稳定，legacy 属性于 2023 年 12 月列出。Database 于 2019 年 5 月进入规范，2024 年 5 月经历一次属性迁移，2024 年 10 月达到 release candidate，2025 年 5 月达到稳定。"><figcaption>
			<p>HTTP 与 database 语义约定的时间线：从进入规范到形成一组稳定的核心约定。</p>
		</figcaption>
</figure>


接下来，生态中的各套插桩库必须跟上，这使得「约定稳定」更像起点而非终点。发布约定并不会自动更新实现它的代码，而只读约定也无法告诉你哪些库已经完成了改动。即便是检查插桩本身也可能很棘手：它发出什么，可能取决于配置，也取决于应用实际做了什么。

当一个约定稳定下来之后，实现跟上的速度有多快？我们在哪里还缺某个属性或某个指标？不逐一检查插桩产出什么，这些问题很难回答。而要在系统性层面做到这一点，我们首先需要知道有哪些组件存在，以及每个组件本应做什么。

[OpenTelemetry Ecosystem Explorer][explorer] 是一个网站，它编目 OpenTelemetry 生态中的组件，并说明每个组件做什么。你今天就可以浏览 [Java agent][java] 和 [Collector][collector]，其中有详细的组件信息与发布版本对比。对于 Java 插桩，你可以选择一个版本，查看它声明的遥测及其配置选项。

这是当前的现状。我们正在推进的方向，是把 [semantic-conventions-conformance 项目][conformance] 的测量结果与这些组件信息结合起来，呈现各实现的现状，并让维护者和贡献者清楚看到该把精力集中在何处。

> 💡 **译注**：这里的「声明的遥测（declared telemetry）」指插桩在元数据里**声称**会发出的 span、metric 和属性；「实测的遥测（observed telemetry）」指 conformance 项目**跑测试场景后真正观测到**的东西。两者常有差距——声明里有的属性，可能因为配置或代码路径而不出现。Explorer 统计的就是这两者之间的缺口。

## 这套插桩应该产出什么？

在采用或升级一个插桩之前，你需要知道它会产出什么。它声明了哪些 span 和 metric？它们带哪些属性？哪些信号需要额外配置？与你正在运行的版本相比，又改了什么？

Karimot Isiaka 最近的[用户调研][research]显示出，人们是如何从文档、代码仓库和 release notes 里拼凑出这些答案的。Explorer 把这些信息汇总到一个按版本呈现的视图里。对于 Java 插桩，你可以查看它声明的遥测与配置选项，然后对比不同版本，了解升级会带来什么变化。

## 当我们横向看各实现时会发现什么？

知道单个组件声明了什么只是起点。要理解各实现在哪里落后了，我们还需要把它们真正跑起来，观察实际发出的遥测。

这正是 [semantic-conventions-conformance 项目][conformance] 做的事。它运行小型的测试场景、采集遥测，再用 Weaver 的 live-check 功能，把结果与语义约定及声明的预期做比对。当前结果以 JSON 形式发布，我们可以聚合并分析，从而看出各实现在哪些地方缺少属性、指标或其他预期信号。

如何呈现这些结果需要谨慎。在某个场景里没观测到某个属性，并不等于证明某个插桩永远不会发出它。一个可选属性可以缺席而不代表有任何问题，实验性或自定义的遥测也应当保持可见。

> 💡 **译注**：语义约定里属性有 required / recommended / opt-in 等要求等级。required 属性缺失是明确的缺陷；recommended 属性的缺失只意味着「在能拿到时应尽量上报」；opt-in 则通常需要配置显式开启。因此 conformance 报告必须结合要求等级来解读，不能把「没出现」一律当失败。

下图示意 conformance 数据如何与组件信息汇合到 Explorer：

```
┌──────────────────────────┐              ┌──────────────────────────────┐
│ 声明的元数据             │              │ 实测的遥测                   │
│ metadata.yaml / Weaver   │              │ conformance 测试场景         │
│ 组件文档、配置选项       │              │ Weaver live-check 结果       │
└──────────────────────────┘              └──────────────────────────────┘
                │                                         │
                └────────────────────┬────────────────────┘
                                     ▼
                     ┌──────────────────────────────┐
                     │ Ecosystem Explorer           │
                     │ 组件 × 版本 × 覆盖缺口       │
                     │ 缺口是否跨库反复出现         │
                     └──────────────────────────────┘

  未观测到 ≠ 永远不会发出：可选属性缺失属正常，实验性遥测仍需保留。
```

Java SIG 已经在用这套机制跟踪 Java agent 3.0 版本发布的进展。database 约定已稳定，我们在 RPC 和 messaging 上也有进展。Java agent 在 [2.0][java-instrumentation-v2.0.0] 中采用了稳定的 HTTP 约定，不过审计暴露出了一些缺口，我们已在此过程中修掉。看到这些缺口，有助于 SIG 排定优先级并检查进度。

这个例子只来自一种语言。对 HTTP client，我们已经可以看得更宽，因为已有多种语言在 conformance 项目里提供了测试场景。

<figure><img src="/blog/2026/exploring-instrumentation-ecosystem/across-implementations.png"
			alt="HTTP client 属性与 .NET、Go、Java、JavaScript、PHP、Python、Ruby 各插桩的矩阵。四个 required 属性 http.request.method、server.address、server.port 和 url.full 几乎出现在每个插桩中。两个 recommended 属性 network.peer.address 与 network.protocol.version 出现在少得多的插桩中。"><figcaption>
			<p>七种语言的 conformance 测试运行中观测到的部分 HTTP client 属性，按要求等级分组。</p>
		</figcaption>
</figure>


在这份快照中，所示的四个 required 属性几乎在每个被测插桩中都观测到了；所示的两个 recommended 属性被观测到的一致性就差很多。空单元格表示在这些运行中没有观测到该属性，而不是该插桩永远不会发出它。

随着更多项目贡献结构化元数据和可重复的测量，我们希望看到更多领域呈现出同样的图景：哪些缺口在不同库之间反复出现？我们在哪里还缺少测试、以致无从知晓？

如果测量能与发布版本绑定并重复进行，我们还可以报告这幅图景如何变化。SIG 能看到最近的工作补上了哪些缺口；项目领导层能识别出多个 SIG 面对同一问题的领域；贡献者能找到那些能提升整个插桩领域一致性的工作。

这类数据能让我们把生态视为一个整体：OpenTelemetry 中什么在起作用、进展发生在哪里、在哪里施以援手最有价值。对于正在构建仪表盘或厂商集成的人，它有助于回答：我能否依赖某个属性、是否需要回退方案，或者是否可以贡献一个修复。

[提议的 OTel 毕业后路线图][roadmap] 呼吁更好的插桩工具、更低的维护成本，以及在各种语言中更广泛地使用语义约定工具。我们认为，把这些缺口变得可见，正是 Explorer 能为这些目标做出贡献的一种方式。

目前这些结果还只以「在固定版本上运行所得报告」的形式存在于 conformance 项目中，把它们与 Explorer 的组件和发布版本连起来仍是我们前方的工作。我们希望用户能查看某个组件，看到它的覆盖情况如何演进、与同类组件相比如何。

## 这些信息都来自哪里？

网站只能展示我们知道的东西。而收集这些知识、并在代码变化时保持其最新，占据了大部分工作量。

在 Java 里，从[基础的元数据支持][metadata-start]走到[填满的插桩目录][metadata-completion]，花了一年多。这项工作产出了关于插桩的结构化信息，Java 项目可以用在自己的文档和目录里，Explorer 也会消费并复用。

我们认为这份投入值得，因为这些信息对项目自身也有用。其中一部分可以从代码生成，一部分需要维护者说明意图与配置，还有一部分需要运行时检查才能弄清真实行为。三者合在一起，能比其中任何单独一项都更好地呈现插桩的全貌。

这也是我们希望更多项目采用 [OpenTelemetry Weaver][weaver] 的原因。Weaver 让项目可以在语义约定 registry 中定义自己的遥测 schema，并用这些定义生成文档或代码、校验实际发出的遥测。即便一个项目只从文档起步，它也已经把遥测定义做成了结构化、可复用的形式。一旦项目用得上，代码生成可以基于同一个起点继续构建。

对我们而言，价值在于为这部分信息中的「遥测」部分建立一个共同基础。项目文档背后的定义同样可以驱动校验，并给 Explorer 这样的消费者提供结构化的输入。维护者在自己的工作流中获益，而我们也就有了一个更清晰的起点，去理解他们组件所描述的信号。

这仍留下其他问题要回答。某个组件支持哪些库版本？哪种配置会启用某个信号？某次测试究竟观测到了什么？遥测 registry 是这幅图景的一部分，与组件元数据和运行时证据并列。

其他生态会有不同的起点。我们可以配合它们既有的格式与工具；采用 Weaver 是我们鼓励的方向，但不一定是参与的前提。有益的做法是从一个组件出发，从人们对它的问题出发，也从项目手上已有的、能回答这些问题的信息出发。

## OpenTelemetry 之外的项目怎么办？

同样的问题也适用于 OpenTelemetry 组织之外维护的库和项目。如果一个库自称兼容或原生支持 OpenTelemetry，用户能期待这意味着什么？维护者如何证明这一点，并让这份信息保持最新？

对于考虑最终被收录进 Explorer 的维护者来说，这是有益的准备工作。定义你的项目打算发出的遥测，描述产生它的组件和配置，并让这些描述与你的发布一同提供。Weaver registry 为遥测定义提供一个可复用的家。把它与组件元数据和可重复的检查配对，就能在把一个项目引入 Explorer 时为我们提供更多可依托的东西，同时在此期间也为你的用户提供了有用的信息。

[生态 registry 冻结][registry-freeze] 最近让这个问题变得聚焦。提交数量超出了维护者用于校验的时间与工具所能承受的范围，而仅仅列出某个项目，也远不足以告诉用户它的集成实际上做了什么。

长期来看，我们希望项目能用可重复的检查来证明具体的主张。它们发出哪些信号？遵循哪些约定？它们测试场景产出的遥测是否满足适用的要求？要让别人能复现一次检查，报告需要包含：

- 被测的发布版本
- 生效的配置选项，以及它们的作用
- 运行过的场景
- 用于比对的语义约定版本

项目可以把这作为开发流程的一部分来运行，并随发布一起公布更新的证据。

提议中的 [OpenTelemetry 支持自评估与维护者指南项目][self-assessment] 描述了一个相关目标：让维护者可以自行运行的工具，并针对不同类型的项目提供指南。该提案把结果留在各项目的维护者手中；如果他们选择分享，我们可以探索让这些证据与组件信息一起在 Explorer 中可被找到。

第三方接入与验收标准方面还有更多工作要做、更多问题要想清楚。registry 的讨论把 Explorer 指明为其最终继任者，但我们还没准备好接手。语义约定的检查给了我们一个好的起点，但显然还会有对其他兼容性主张的需求，而这些需要各自的检查。

## 帮我们把这件工作推进下去

我们已经发布了 Java agent 的插桩目录，其他语言和组件的工作流也在进行中。我们仍需要想清楚的是：如何让这些信息在整个生态中被复用。我们想听听其他思考同一问题的 SIG 的意见：什么样的证据才真正对他们的用户有用？

如果你维护插桩，那就从一个组件开始。它的源码、配置、文档和测试已经告诉了你什么？哪些可以生成，哪些需要运行时检查？把这个例子带到 [Explorer 项目][project]，让我们一起理清如何让这些信息可复用。[conformance 项目][conformance] 也是参与测量实际发出遥测的地方。

如果你已经在用 Weaver 定义遥测，你就有了一个有用的起点。在 [Explorer 项目][project] 的 issue 里分享你的 registry 和一个示例组件，并附上你希望 Explorer 帮助回答的问题。来自不同生态的例子将帮助我们弄清集成应当是什么样子。

[explorer]: https://explorer.opentelemetry.io/
[java]: https://explorer.opentelemetry.io/java-agent
[collector]: https://explorer.opentelemetry.io/collector
[java-instrumentation-v2.0.0]:
  https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/tag/v2.0.0
[project]: https://github.com/open-telemetry/opentelemetry-ecosystem-explorer
[research]:
  https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/blob/9893616a9042eaf2670882e5e55fad4ab12584cf/projects/ux-research-and-info-arc/user-interview-synthesis.md
[conformance]:
  https://github.com/open-telemetry/semantic-conventions-conformance
[weaver]: https://github.com/open-telemetry/weaver
[metadata-completion]:
  https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/e661d314d032e30aea0db8b4030a64a20aae17ae/docs/instrumentation-list.yaml?from_branch=main
[metadata-start]:
  https://github.com/open-telemetry/opentelemetry-java-instrumentation/issues/13468
[roadmap]: https://github.com/open-telemetry/community/pull/3452
[registry-freeze]:
  https://github.com/open-telemetry/opentelemetry.io/issues/11377
[self-assessment]: https://github.com/open-telemetry/community/pull/3435

---

## 总结

**关键结论**

- OpenTelemetry 的插桩生态已经非常庞大：数百个仓库、多种语言 SDK、几十个 auto-instrumentation
- 但随着规模增长，一个结构性问题浮现出来——「声明的遥测」和「实际发出的遥测」之间存在差距
- 文档说某个 instrument 会发 http.request.method，但真实运行时可能根本没发

**行文脉络**

- 这套插桩应该产出什么？
- 当我们横向看各实现时会发现什么？
- 这些信息都来自哪里？
- OpenTelemetry 之外的项目怎么办？
- 帮我们把这件工作推进下去

*（本段由正文结构与核心要点自动整理。）*

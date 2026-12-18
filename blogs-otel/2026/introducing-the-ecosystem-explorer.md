# 介绍 Ecosystem Explorer 项目

> 原文标题：Introducing the Ecosystem Explorer Project
> 原文链接：<https://opentelemetry.io/blog/2026/introducing-the-ecosystem-explorer/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry 生态系统庞大复杂，Java agent 拥有超过 240 个自动插桩库，Collector 有数百个组件，各语言生态都有独立的插桩库系统
- 用户在采用 OTel 时面临关键痛点：难以发现可用组件、不清楚组件会产生什么遥测数据（spans/metrics/attributes）、文档分散在官网和 GitHub 之间
- 它解决了"在部署前无法知道组件会产生什么遥测数据"的 catch-22 问题
- 版本管理：跟踪多个版本的遥测数据变化，支持版本对比
- 可发现性：按名称、类型、功能搜索和过滤组件
- 深度信息：展示每个组件产生的 spans、metrics、attributes 详细列表

## 导读

OpenTelemetry 非常庞大。仅 Java agent 就包含 240 多种自动插桩。Collector 有数百个组件。Python、JavaScript、Go 和 .NET 各自都有插桩库生态，各有各的模式与约定。（全文分 4 个小节展开。）

---

在 [2025 开发者体验调查](https://opentelemetry.io/blog/2025/devex-survey/#key-takeaways) 中，用户说"文档难以导航，需要在 OpenTelemetry 网站与 GitHub 仓库之间来回切换"，还常常要"从各种来源拼凑信息"。只有约一半用户把 [opentelemetry.io](https://opentelemetry.io) 作为主要资源；其余转向 GitHub、厂商文档或任何能找到答案的地方。

而即便找到文档，它也未必回答那个基本问题：我实际会收到哪些遥测信号？[OpenTelemetry Getting Started Survey](https://opentelemetry.io/blog/2024/otel-get-started-survey/) 发现有 65% 的受访者想要展示插桩实际产出什么的参考实现。正如 [OpenTelemetry 2025 年度回顾](https://opentelemetry.io/blog/2026/2025-year-in-review/#ecosystem-explorer-unlocking-the-power-of-our-metadata) 所指出，既有的 [OpenTelemetry Registry](https://opentelemetry.io/ecosystem/registry/) 帮助用户发现组件，但"并不总是提供所需的深度信息"来回答：哪些库被插桩了？它们发出哪些 span、metrics 或属性？跨版本如何变化？

OpenTelemetry 采纳的核心有个 catch-22。要理解一个组件产出什么遥测（哪些 span、metrics 或属性），你往往得先部署它。这对一个还在评估 OpenTelemetry 是否合用的人要求过高。

> 💡 **译注**：这个死循环的根源在于，OTel 的元数据一直「藏在代码里」：某个库到底发哪些 span、属性叫什么名字，只体现在插桩实现和语义约定文档中，从来没有一份机器可读的清单。于是评估者必须先搭环境、跑起来、再翻后端里出现的东西，才能判断这套插桩是否覆盖自己的场景，而这一步往往发生在选型已经做完之后。Explorer 的思路是用流水线把元数据预先跑出来并建索引，把「部署后才知道」变成「选型前可查」。

我们正在构建解决这一问题的东西。经过约一年的原型工作，新站点现已在 [explorer.opentelemetry.io](https://explorer.opentelemetry.io/) 上线——但它仍是一项进行中的工作。

## Java agent 生态

Java agent 是我们第一个完整映射的生态。240 多种插桩已被[索引并可搜索](https://explorer.opentelemetry.io/java-agent/instrumentation/latest)。你可按名字浏览、按插桩类型过滤，深入详情页查看每种插桩发出哪些 span、metrics 和属性。配置选项被文档化并映射到它们影响的遥测。

![遥测概览示例](<https://opentelemetry.io/blog/2026/introducing-the-ecosystem-explorer/vertx-telemetry.png)

内置版本支持。Explorer 跟踪多个 Java agent 版本，因此你可查看某个特定版本产出什么遥测，或版本间发生了什么变化。这对规划升级或调试为何发布后遥测看起来不同尤其有用。

![版本比较示例](<https://opentelemetry.io/blog/2026/introducing-the-ecosystem-explorer/vertx-comparison.png)

有每夜运行的自动化。当新的 Java agent 版本发布时，流水线会拾取它、提取元数据并更新 registry，无需人工干预。

我们用 Java 验证了初步方法。现在我们需要帮助扩展到新生态。

## 前沿：需要探索者

Java agent 只是 OpenTelemetry 生态的一角。还有大量其他组件等待映射，每种语言都带来自己有趣的挑战。

### 扩展 Java 覆盖

即便在 Java 内，我们也才刚起步。Java Agent 内置插桩已映射，但还有更多：来自 [opentelemetry-java-contrib](https://github.com/open-telemetry/opentelemetry-java-contrib) 仓库的扩展、社区第三方扩展，以及像 [Apache Camel](https://camel.apache.org/components/4.18.x/others/opentelemetry2.html) 这样直接构建在库里的原生插桩。每一层都增加了开发者需要发现的覆盖。

我们还在做一个"Configuration Builder"功能，让用户可交互式探索并构建 Java agent 声明式配置文件。我想特别感谢社区成员 [Luca Cavenaghi (@lucacavenaghi97)](https://github.com/lucacavenaghi97)，他一直在这个即将到来的新功能上做着出色工作。

这里先睹为快：

![Configuration builder](<https://opentelemetry.io/blog/2026/introducing-the-ecosystem-explorer/configuration-builder.png)

### Collector 组件

OpenTelemetry Collector 有自己丰富的 receiver、processor、exporter 和 connector 生态。我们已构建了大部分用于提取 Collector 组件元数据的自动化流水线。现在需要构建 Web 界面使其可被发现、可搜索。这部分已接近就绪，[需要贡献者](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/issues?q=sort%3Aupdated-desc%20is%3Aissue%20is%3Aopen%20label%3A%22Collector%20Ecosystem%22) 帮忙把它推过终点线。

### Python 插桩

Python 生态运作方式与 Java 不同。OpenTelemetry Python 不是单一统一 agent，而是由数十个独立的插桩包（Flask、Django、FastAPI、requests 等）通过 PyPI 分发组成。这些包独立[版本化与发布](https://github.com/open-telemetry/opentelemetry-js-contrib/releases)，虽然遵循共同的 OpenTelemetry 约定，但实现与发出遥测的文档一致性可能参差。

这里仍有大量要厘清的：如何从这些分布式包提取插桩能力？什么样的元数据 schema 对自动插桩和显式插桩都适用？如何跨数十个独立发布周期跟踪变化？

### JavaScript 插桩

JavaScript 与 Python 模式类似，OpenTelemetry JS 维护一个模块化插桩包生态，覆盖 Express、Fastify 以及更广的 Node.js 领域。但它也提供聚合层（如自动插桩 bundle），使体验比 Python 略具凝聚力。我们为 Python 开发的模式很可能指引我们如何对待 JavaScript，但每个生态都有自己的运行时模型与怪癖要理解。

### GenAI 与 LLM 插桩

这是变化最快、但仍未测绘的领域。OpenTelemetry 正积极制定生成式 AI 语义约定，但生态变化飞快。LangChain、LlamaIndex、OpenAI 客户端、Anthropic 客户端：框架竞相添加可观测性，但每种实际发出什么遥测没有权威地图。

流行 LLM 框架捕获哪些信号？语义约定采纳有多完整？追踪 RAG 管道或 agent 工具调用出现了什么模式？这些都是[贡献者可帮助回答](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/issues/154)的开放问题。

### 定义语言

除映射具体生态外，还有定义我们如何描述组件的基础工作。插桩提供哪些功能类别？如何区分发出遥测的组件、富化来自其他来源遥测的组件，以及处理上下文传播的组件？这种分类工作帮助用户理解他们会得到什么，也帮助我们跨生态构建一致体验。这类思考许多已在 Java 生态中发展，那里更统一的自动插桩模型迫使定义与边界更清晰。现在的挑战是评估这些概念如何迁移到其他生态，识别哪里可干净映射、哪里需要适配、哪里根本不同的运行时模型要求我们彻底重思方法。

## 多种贡献方式

你不必是 OpenTelemetry 专家就能帮忙。项目需要不同技能，各层级都有切入点。

### 产品设计师与 UX 专家

这些组件关联的信息可能很深、很密。我们在寻找设计师与 UX 专家，帮助评估我们的方法并提出向用户（与 agent）呈现这海量信息的方式。

### 研究与文档

在为新生态构建自动化之前，需要有人先理解它。有哪些元数据？如何结构化？存在哪里？这是探索工作：调查仓库、阅读源码、记录模式。无需写代码，是学习 OpenTelemetry 内部并贡献有价值内容的好方式。

### Python 自动化

数据提取流水线用 Python 编写。添加新生态意味着编写一个新的 watcher，知道如何从该生态的仓库拉取元数据。如果你熟悉 Python 并对数据流水线感兴趣，这是构建新生态的起点。

### Web 开发

Explorer 前端是 React + TypeScript + Tailwind CSS。有大量 UI 工作：Collector 组件新页面、改进搜索与过滤、版本比较视图、可访问性改进、移动端响应式。如果你是前端开发者，可快速产生可见影响。

## 加入探险

有些贡献者会深入一个领域，有些可能跨多个领域。我们乐意欢迎新人，也乐意帮大家找到方向。如果某个 issue 看起来有趣但你不确定从何开始，问就是！维护者很活跃，乐于帮你指明方向。

特别致谢在早期阶段就贡献项目的社区成员：

<!-- cspell:disable -->

- [Pratik Jadhav (@pratik50)](https://github.com/pratik50)
- [Luca Cavenaghi (@lucacavenaghi97)](https://github.com/lucacavenaghi97)
- [Adam Silva @adaumsilva](https://github.com/adaumsilva)
- [Manohar Mallipudi (@Vjc5h3nt)](https://github.com/Vjc5h3nt)
- [Erick Ruiz de Chavez (@eruizdechavez)](https://github.com/eruizdechavez)
- [Love Kumar Chauhan (@LoveChauhan-18)](https://github.com/LoveChauhan-18)
- [Pittu Sharma (@Pittu-Sharma)](https://github.com/Pittu-Sharma)

<!-- cspell:enable -->

Ecosystem Explorer 已上线，基础在运作，前方有趣的工作还很多。如果其中任何一项吸引你，可通过以下方式参与：

- **探索（进行中的）站点**：[explorer.opentelemetry.io](https://explorer.opentelemetry.io/)
- **浏览代码**：[github.com/open-telemetry/opentelemetry-ecosystem-explorer](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer)
- **查找（或提交）issue**：寻找 "[good first issue](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/issues?q=sort%3Aupdated-desc%20is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22)" 或 "[help wanted](https://github.com/open-telemetry/opentelemetry-ecosystem-explorer/issues?q=sort%3Aupdated-desc%20is%3Aissue%20is%3Aopen%20label%3A%22help%20wanted%22)" 标签，数量不少！
- **加入对话**：CNCF Slack 的 [`#otel-ecosystem-explorer`](https://cloud-native.slack.com/archives/C09N6DDGSPQ)
- **参加会议**：Communications SIG，周二 9:00 AM PT（双周）

来帮我们测绘生态！

---

## 总结

**关键结论**

- OpenTelemetry 生态系统庞大复杂，Java agent 拥有超过 240 个自动插桩库，Collector 有数百个组件，各语言生态都有独立的插桩库系统
- 用户在采用 OTel 时面临关键痛点：难以发现可用组件、不清楚组件会产生什么遥测数据（spans/metrics/attributes）、文档分散在官网和 GitHub 之间
- 它解决了"在部署前无法知道组件会产生什么遥测数据"的 catch-22 问题

**行文脉络**

- Java agent 生态
- 前沿：需要探索者
- 多种贡献方式
- 加入探险

*（本段由正文结构与核心要点自动整理。）*

# OpenTelemetry 与厂商中立：如何构建灵活度最高的可观测性策略

> 原文标题：OpenTelemetry and vendor neutrality: how to build an observability strategy with maximum flexibility
> 原文链接：https://grafana.com/blog/opentelemetry-and-vendor-neutrality-how-to-build-an-observability-strategy-with-maximum-flexibility/
> 发布日期：2024-09-13

---


## 核心要点

- 1. 应用与基础设施：这是遥测数据的来源——也就是说，是我们真正要观测的东西
- 2. 遥测采集器（telemetry collector）：这是负责采集、过滤、处理并转发遥测信号的软件
- 1. 遥测的采集、存储与分析之间紧密耦合是个坏主意（后文会展开）
- 2. 如果你用一种不符合标准的专有即插即用 agent 来采集遥测，你就会被锁定在那家厂商上
- 1. 开源意味着任何人都可以贡献、修改或 fork；它不能被一家公司拥有

## 导读

[OpenTelemetry](https://grafana.com/opentelemetry-report/?pg=opentelemetry-and-vendor-neutrality-how-to-build-an-observability-strategy-with-maximum-flexibility&plcmt=in-text) 项目最大的优势之一就是它的厂商中立性（vendor neutrality）——很多社区成员都很看重这一点，尤其是那些花了大量时间从一家商业厂商迁移到另一家厂商的人。厂商中立性也恰好是 Grafana Labs「大帐篷」（big tent）理念的核心要素。不过我们也意识到，在真实世界的用例中，这种中立性是存在边界的。（全文分 6 个小节展开。）

---

> 💡 **译注**：厂商中立性（vendor neutrality）在这里有明确的技术含义——遥测数据的采集方式与传输格式由开放标准（Semantic Conventions + OTLP）定义，而非某家厂商的私有协议。它保证的是「数据能自由流动」，并不保证「仪表盘、告警规则、查询语句能零成本迁移」。

本文将在开源 OpenTelemetry 项目的语境下解释厂商中立性，包括它从哪里开始、到哪里结束，以及你可以如何加以利用。

## 遥测数据的三个关键层次

在深入厂商中立性这个概念之前，我们先看看更大的图景——它与遥测数据和 OpenTelemetry 项目的关系。总体而言，遥测方案通常涉及三个层次：

1. **应用与基础设施**：这是遥测数据的来源——也就是说，是我们真正要观测的东西。
2. **遥测采集器（telemetry collector）**：这是负责采集、过滤、处理并转发遥测信号的软件。
3. **遥测后端（telemetry backend）**：它可以进一步拆成两个子层：存储与探索，也就是我们从遥测信号中提取价值的方式。例如在探索层，一名 SRE 看着仪表盘，判断某个服务需要排查。

这三个层次都可以做得相当复杂，[尤其是采集器层](https://opentelemetry.io/blog/2024/otel-collector-anti-patterns/)，但遥测解决方案通常在每个类别里都有对应的东西。这个模型有助于为本文讨论「厂商中立性意味着什么」以及「如何达成」提供一个落脚点。

下图是三层遥测模型，以及厂商中立性主要作用于哪一层：

```
┌───────────────────────────────┐
│ 1. apps & infrastructure      │  ← 被观测对象，遥测数据的源头
│    (services, hosts, k8s)     │
└───────────────┬───────────────┘
                │ SDK / agent 产生数据
                ▼
┌───────────────────────────────┐
│ 2. telemetry collector        │  ← 采集、过滤、处理、转发
│    (OTel Collector / Alloy)   │     vendor neutral 的主战场
└───────────────┬───────────────┘
                │ OTLP
                ▼
┌───────────────────────────────┐
│ 3. telemetry backend          │  ← 中立性到此为止
│    ┌─────────┐ ┌────────────┐ │
│    │ storage │ │ exploration│ │
│    └─────────┘ └────────────┘ │
└───────────────────────────────┘
```

前三层（译注：原文「三个层次」中的第三层）内部还可以再细分，但厂商中立性的承诺主要覆盖前两层。

## OTel 对厂商中立性的愿景

OTel 对来自商业厂商的用户非常有吸引力，因为他们往往已经被「从专有 instrumentation、agent 和/或 collector 迁移出来」的成本烫过一遍。引用 [OpenTelemetry 使命、愿景与价值观](https://opentelemetry.io/community/mission/)页面（加粗部分是我们的强调）：

> *几十年来，***来自监控与可观测性厂商的专有即插即用 agent 一直是整个应用栈中可用遥测数据的主要来源。不幸的是，这些 agent 之间缺乏通用标准或 API，导致客户被厂商锁定***，并且因为***把遥测采集与遥测存储、分析紧密耦合***而抑制了创新。借助 OpenTelemetry，我们致力于为所有可观测性提供商提供公平的竞争环境，避免被任何厂商锁定，并与遥测和可观测性生态中的其他 OSS 项目互操作。*

这段话里有两点值得拎出来：

1. 遥测的采集、存储与分析之间紧密耦合是个坏主意（后文会展开）。
2. 如果你用一种不符合标准的专有即插即用 agent 来采集遥测，你就会被锁定在那家厂商上。原因很简单：没有数据就没有遥测系统，而那家厂商是拿到这些数据的唯一途径。用 OTel 的话说，这就是厂商锁定（vendor lock-in），也就是厂商中立性的反面。

下面我们深入看这两点。

### 松耦合

紧耦合是所有软件架构工作中都要避免的东西，因为当系统组件（例如遥测采集与探索）紧耦合时，你选择不同方案的灵活度就被限制了。换句话说，紧耦合会促成锁定。

相反，OpenTelemetry 促成的是「松耦合」（loose coupling），因为你用于采集的标准和软件独立于你的后端。这显然是件好事。OTel 各组件的构建方式本身也是松耦合的：你可以只用 SDK 而不用 collector，也可以用一个语言特定的 instrumentation API 配合另一种 SDK 实现。你可以把 OpenTelemetry 的各个技术「部件」（[SDK](https://opentelemetry.io/docs/languages/php/sdk/)、[API](https://opentelemetry.io/docs/languages/)、[OTLP](https://opentelemetry.io/docs/specs/otel/protocol/)、[Collector](https://opentelemetry.io/docs/collector/)）与其他实现自由混搭。

下图示意 OTel 各组件的松耦合关系——任意部件都可以被替换：

```
        ┌──────────┐     ┌──────────┐     ┌──────────┐
        │   API    │────▶│   SDK    │────▶│ Exporter │
        │ (规范)   │     │ (实现)   │     │ (OTLP)   │
        └──────────┘     └──────────┘     └────┬─────┘
                                                │
                   ┌────────────────────────────┼────────────────────────┐
                   ▼                            ▼                        ▼
            ┌─────────────┐              ┌─────────────┐          ┌─────────────┐
            │  Collector  │              │  Collector  │          │  直接发后端 │
            │  (OTel)     │              │  (第三方)   │          │             │
            └─────────────┘              └─────────────┘          └─────────────┘
```

API、SDK、OTLP、Collector 四者互不强绑定，这正是「松耦合」在工程上的具体含义。

### 开放标准

第二点更复杂，但同样重要。「专有即插即用 agent」指的是以只有一家厂商能理解的格式表示并传输遥测数据的东西。这正是开放标准大放异彩的地方。社区就[语义约定](https://opentelemetry.io/docs/concepts/semantic-conventions/)（semantic conventions）以及线上表示格式（[OTLP](https://github.com/open-telemetry/opentelemetry-proto/blob/main/docs/design-goals.md)）达成一致。任何支持这些的开源遥测采集器都不再表现出专有锁定。这里有两点需要注意：

1. [开源意味着](https://opensource.org/osd)任何人都可以贡献、修改或 fork；它不能被一家公司拥有。
2. 符合标准意味着该遥测采集器「会说 OpenTelemetry 语义与 OTLP 这门约定好的语言」。

作为参考实现，[OTel Collector](https://opentelemetry.io/docs/collector/) 是第一个、也是最主要的符合这一条件的遥测采集器。

厂商锁定是这两个方面的反面：如果你不能 fork 或修改这个 collector，如果这个 collector 不会说开放标准这门语言，那你就会被锁死在使用该厂商工具的路上。

## 遥测后端

到目前为止，我们讨论的都是遥测数据的来源、采集与处理。那后端呢？

在任何架构里，数据最终都会从一个兼容 OpenTelemetry 的 collector 里出来，进入某个数据库。那个数据库可能是 [Grafana Loki](https://grafana.com/oss/loki/?pg=opentelemetry-and-vendor-neutrality-how-to-build-an-observability-strategy-with-maximum-flexibility&plcmt=in-text) 或 [Mimir](https://grafana.com/oss/mimir/?pg=opentelemetry-and-vendor-neutrality-how-to-build-an-observability-strategy-with-maximum-flexibility&plcmt=in-text)，也可能是 Prometheus、Elasticsearch 或别的什么。到这里，厂商中立性开始变得不一样了。

此时讨论的不再是「遥测数据在线上如何被采集与流动」，而是「遥测数据在数据库里的静态存储」。要利用这些遥测数据，我们必须把它从数据库里取出来，用查询语句切片切块。无论你选哪个数据库，最重要的都是该数据库的 schema 与查询语言。它很可能遵循语义标准，但你不会用 OTLP 来查询数据库。

接下来，你会基于该数据库的查询构建一套仪表盘，还可能会构建告警和其他东西——无论你选哪家厂商。当你这么做的时候，你就已经走出了 OpenTelemetry 的世界，不可避免地在构建产品特定的资源。如果你用的是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，即便你喂给它的是 OTel 信号，这些使用模式要迁移到另一个后端也未必显而易见——对所有其他可观测性厂商同样如此。这是因为仪表盘、遥测数据库这些东西并没有可供遵循的行业标准。而且正如「[什么是 OpenTelemetry？](https://opentelemetry.io/docs/what-is-opentelemetry/)」页面所述，遥测的存储与可视化不在 OTel 项目的范围之内（加粗部分同样是我们的强调）：

> ***OpenTelemetry 不是像 Jaeger、Prometheus 或其他商业厂商那样的可观测性后端***。OpenTelemetry 关注的是遥测数据的生成、采集、管理与导出。OpenTelemetry 的一个主要目标是，无论你的应用或系统用什么语言、什么基础设施、什么运行时环境，都能轻松地对它们进行插桩。***关键在于，遥测的存储与可视化被有意留给其他工具。***

## 从不同角度看厂商中立性

实现上的投入会形成沉没成本，而沉没成本是锁定如何发生的一个因素。从这个意义上说，没有任何技术能保证你完全避开厂商锁定。

OpenTelemetry 关注的是解耦，并在应用/基础设施层与采集器层（遥测的前两个「层」）提供选择；而第三层——遥测后端——才是大多数团队投入精力去定制自己视图的地方。一旦这么做，他们就形成了一笔日后难以迁移的投资。这就像选编程语言：如果你用 Go 写了一个应用，我们不会说你被「锁定」在 Go 上，但选择了它，日后决定用 Rust 重写就变得更难了。

你从遥测后端得到的东西来自你的投入：你构建了满足团队需求的可视化。Grafana 帮助人们避免锁定，因为它让人们可以基于任意数据库构建仪表盘；你不一定非要用 Loki、Mimir 和 Tempo。但根本问题仍然存在：对任何厂商的实现投入都会产生定制化，而定制化日后会限制切换的轻松程度。

这就是为什么 OpenTelemetry 无法在后端层创造厂商中立性——这也是企业在实施它时常见的困惑来源。OpenTelemetry 很棒，但如果你在架构一个方案，理解厂商中立性的这些细微之处很重要。

## 如何最大化你的选择空间

### 从应用与 trace 入手

OpenTelemetry 的根在 tracing 和应用，所以它在「为需要 trace 的应用做插桩」这类场景中最强。

使用 OpenTelemetry SDK 和兼容 OpenTelemetry 的 collector 可以把遥测采集与存储、探索解耦。这有助于让你的架构面向未来，并在后端层保留最大的选择空间。

### 分层采纳

前面提到过，OpenTelemetry 的各个组件（SDK、API、OTLP）都是松耦合的，这意味着你可以边推进边挑选、逐步采纳 OpenTelemetry 的各个「层」。完全没必要一次性全盘跳入；分层采纳能建立熟悉度并降低风险。不过在 OTLP 协议层面做标准化，可能是个不错的第一步——用支持 OTLP 的开源遥测采集器就能做到。

这样你就可以挑选哪些语言特定的 API 与 SDK 最适合你的团队。只要它们能把 OTLP 写到远端目的地，你就没问题。不过现实世界可能很混乱：即使你不能从源头直接写 OTLP，通常也能让你的 collector 输出 OTLP——不管遥测最初是怎么从应用里被采集到的。在应用内部，如果你选择用非 OTel 的 API 做插桩，请优先选择那些遵循语义约定的，这样你就能受益于生态中别处构建的工具，例如 [Grafana Cloud Application Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/?pg=opentelemetry-and-vendor-neutrality-how-to-build-an-observability-strategy-with-maximum-flexibility&plcmt=in-text)。

### 确保 instrumentation 可复用

如果你在评估不同的后端，可以用同一套 instrumentation 配置把遥测信号推送到两个或更多后端。这样你就可以做一次「比稿」（bake-off），评估哪个更合适。

即便你需要投入精力去构建所需的方案，你仍然多获得了一点灵活度：遥测各层的升级、维护与变更依然是解耦的，因此你可以自由地改变采集方式和后端选择，而不必重建整个系统。

下图示意同一套 instrumentation 同时打向两个后端做比稿，切换后端时采集侧几乎不用动：

```
                    ┌──────────────────┐
                    │  app + OTel SDK  │
                    │  (same setup)    │
                    └────────┬─────────┘
                             │ OTLP
                             ▼
                    ┌──────────────────┐
                    │  OTel Collector  │
                    └────┬────────┬────┘
                         │        │
              ┌──────────┘        └──────────┐
              ▼                              ▼
    ┌──────────────────┐          ┌──────────────────┐
    │  backend A       │          │  backend B       │
    │  (bake-off 候选) │          │  (bake-off 候选) │
    └──────────────────┘          └──────────────────┘
```

采集层是共用的，所以换后端只是改 exporter 配置，而不是重写插桩。

## 了解更多

OpenTelemetry 最初的愿景是跳出旧式可观测性架构中的紧耦合，并为那些让切换遥测后端变得困难的专有即插即用 agent 提供替代方案。这个开源项目在这两点上都做到了，而本文的目标就是给出一些常识性的指引，帮你加以利用。

想了解更多，可以看看我们的 [OpenTelemetry 最佳实践](https://grafana.com/blog/2023/12/18/opentelemetry-best-practices-a-users-guide-to-getting-started-with-opentelemetry/?pg=opentelemetry-and-vendor-neutrality-how-to-build-an-observability-strategy-with-maximum-flexibility&plcmt=in-text)文章，以及关于 [OpenTelemetry 项目与社区近期里程碑](https://grafana.com/blog/2024/01/31/opentelemetry-and-grafana-labs-whats-new-and-whats-next/?pg=opentelemetry-and-vendor-neutrality-how-to-build-an-observability-strategy-with-maximum-flexibility&plcmt=in-text)的文章。

---

## 总结

**关键结论**

- 1. 应用与基础设施：这是遥测数据的来源——也就是说，是我们真正要观测的东西
- 2. 遥测采集器（telemetry collector）：这是负责采集、过滤、处理并转发遥测信号的软件
- 1. 遥测的采集、存储与分析之间紧密耦合是个坏主意（后文会展开）

**行文脉络**

- 遥测数据的三个关键层次
- OTel 对厂商中立性的愿景
- 遥测后端
- 从不同角度看厂商中立性
- 如何最大化你的选择空间
- 了解更多

*（本段由正文结构与核心要点自动整理。）*

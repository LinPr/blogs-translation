# 动手插桩才好玩：一场 OpenTelemetry 实操工作坊

> 原文标题：Let's Have Fun Instrumenting: A Hands-On OpenTelemetry Workshop
> 原文链接：https://victoriametrics.com/blog/lets-have-fun-instrumenting-a-hands-on-opentelemetry-workshop
> 发布日期：2026-11-17

---

## 核心要点

- 工作坊覆盖 JavaScript（Node.js/Express）、Python（Flask）、Go 三条语言线，三条线共用同一套应用架构与后端，约 75% 的时间在做练习
- 九个模块从「应用完全没有插桩」一路走到 Collector 配置与生产权衡，材料有英文、西班牙文两个版本
- 自动插桩给出基线（HTTP 请求、数据库操作、外部调用），手动插桩补业务语义；两者互补，不是二选一
- Collector 由 receivers、processors、exporters 组成，按 metrics / logs / traces 分成不同 pipeline 配置，且它不是每个部署的必装件
- 上生产前要回答五件事：插桩与处理开销、metric 基数、采样与过滤、成本与保留期、隐私数据
- 后端按信号拆成三件套：VictoriaMetrics 存 metrics、VictoriaLogs 用 LogsQL 查日志、VictoriaTraces 存 traces，Grafana 负责看板

## 导读

**摘要**：上手 OpenTelemetry 并不轻松——从给应用插桩，到搭起遥测管道，再到在生产环境里排障，每一步都有坑。在 Telemetry Talks 第 9 期里，Jesús Espino 介绍了他的 OpenTelemetry 动手工作坊，材料有英文和西班牙文两版。本文梳理其中的自动插桩与手动插桩、OpenTelemetry Collector，以及 metrics、logs、traces 如何配合起来提升应用可观测性。我们也会谈到生产环境要考虑的事：性能开销、基数、采样与遥测成本，以及如何开始动手实验、参与 OpenTelemetry 社区。读完你至少能判断：自己的服务该从哪里开始插桩，以及一条遥测数据从产生到能用来排障要经过哪几站。

---

OpenTelemetry 已经成为现代可观测性的重要组成部分，它提供了开放标准与工具，用来产生、收集和导出遥测数据。但上手 OpenTelemetry 依然容易让人不知所措：SDK、自动插桩、Collector，再加上好几种遥测信号，很难一眼看清它们之间是怎么拼起来的。

而且就算数据已经流起来了，新的问题又会冒出来：怎么把这些数据变成真正能用来排查应用故障的东西？

为了聊清这些问题，我最近请到了 VictoriaMetrics 首席软件工程师 **[Jesús Espino](https://www.linkedin.com/in/jesus-espino/)** 做客 *[Telemetry Talks](https://youtube.com/playlist?list=PLXT8DSiuv5ymWeL5_hJgPVIyTVoO_98oU&si=gQ_9Z-Xeuv5IgWtZ)* 播客，聊他的动手版 [OpenTelemetry 工作坊](https://github.com/jespino/observability-workshop)。在工作坊里，他带着开发者给一个应用插桩、搭起遥测管道，再用 metrics、logs 和 traces 去调查应用的行为。

## 通过搭一条可观测性管道来学 OpenTelemetry

学可观测性的一个难点在于，各个概念往往是分开教的。开发者分别学了 metrics、traces、日志和遥测收集，却不一定见过这些组件在一个跑起来的应用里是怎么配合的。

Jesús 的工作坊就是冲着这一点去的，办法很实际：参与者从一个完全没有 OpenTelemetry 插桩的应用开始，一步步把观测它行为所需的组件加上去。

工作坊支持三种编程语言：**JavaScript（Node.js/Express）、Python（Flask）和 Go**。每条语言线用的是同一套应用架构和同一个可观测性后端，参与者可以把注意力放在插桩本身，而不是工具差异上。

环境用 Docker Compose 在本地跑起来，里面包含一个多服务的 to-do 应用、PostgreSQL、OpenTelemetry Collector，以及一套由 VictoriaMetrics、VictoriaLogs、VictoriaTraces 和 Grafana 组成的可观测性栈。

我很喜欢这个工作坊同时提供英文和西班牙文版本，这让学习材料能覆盖更广的国际读者。

九个模块下来，参与者会学到怎么：

- 自动插桩和手动插桩一个应用。
- 产生并收集 metrics、logs 和 traces。
- 配置一个 OpenTelemetry Collector。
- 通过查询遥测数据来调查应用行为。
- 理解在生产环境跑 OpenTelemetry 要做的取舍。

工作坊大约 75% 的时间是动手练习，重点在实验而不是理论。你可以用工作坊仓库，或者在线版材料，自己跟着练习走一遍。

## 开发者该从哪儿开始插桩？

应用插桩是 OpenTelemetry 的地基。没有它，遥测管道对应用内部在干什么几乎一无所知。

不过，开发者并不一定非得从改应用代码开始。

OpenTelemetry 支持两种互补的方式：[自动插桩](https://opentelemetry.io/docs/zero-code/)和[手动插桩](https://opentelemetry.io/docs/languages/go/instrumentation/)。

### 自动插桩：先用现成的东西

自动插桩借助已有的插桩库或语言层面的机制，捕获应用里的常见操作，不需要开发者手工为每个 metric 或 span 写代码。

具体能覆盖什么，取决于语言和所支持的框架，通常包括 HTTP 请求、数据库操作，以及对外部服务的调用。

比如给一个 Web 应用做插桩，往往就能自动产生 traces，显示进来的请求以及它们触发的数据库查询。

对理解请求延迟、错误率和服务依赖关系来说，这是一个很好的起点。

在[工作坊的第 4 个模块](https://github.com/jespino/observability-workshop/blob/main/modules/04-auto-instrumentation.md)里，参与者会体验零代码插桩，在加入应用专属插桩之前先让遥测数据产生出来。

当开发者想在不做大范围源码改动的前提下先拿到一点可见性时，自动插桩特别有用。

但它有局限。

一个框架可能知道某个 HTTP 请求花了 500 毫秒，却不一定知道这个请求是创建了一笔新订单、处理了一次支付，还是做了别的有业务含义的操作。

这时候手动插桩就重要了。

### 手动插桩：补上真正重要的上下文

手动插桩让开发者显式定义自己需要的遥测。

对 metrics 来说，这可能意味着统计成功处理的事务数，或者测量某个特定操作的耗时。

对 tracing 来说，这可能意味着围绕重要的业务逻辑创建自定义 span。

对日志来说，这可能意味着加上结构化属性和 trace 上下文，好让日志记录能跟具体的请求关联起来。

工作坊用手动 metrics、logs、traces 的专门练习，循序渐进地引入这些概念。

关键区别在于：自动插桩和手动插桩不是互相竞争的两条路。

**自动插桩提供基线，手动插桩补上回答运维问题所需的、应用专属的信息。**

一个好的起点是：先想清楚你希望遥测回答哪些问题，再看现有插桩是否已经提供了这些信息。

想要更详细的指引，可以看官方的 [OpenTelemetry 插桩文档](https://opentelemetry.io/docs/concepts/instrumentation/)。

## 从应用到后端：理解遥测管道

一旦应用开始产生遥测，下一步就是把数据送进可观测性后端。

OpenTelemetry 把「插桩」和「用来存储、分析遥测的系统」分开了。这样一来，应用可以按开放标准产生遥测，而不依赖某个特定的后端。

一条典型的管道是这样的：

`插桩后的应用 → OpenTelemetry Collector → 可观测性后端`

应用用 OpenTelemetry SDK 或插桩库产生遥测并导出，常用的协议是 OpenTelemetry Protocol（OTLP）。

OTLP 支持传输 metrics、logs 和 traces，为各组件之间提供了统一的通信协议。

[OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 可以坐在应用和目的地之间，提供一个统一的地方来接收、处理和导出遥测。

{{< figure src="/images/posts/victoriametrics/200-lets-have-fun-instrumenting-a-hands-on-opentelemetry-workshop/01-pipeline.svg"
    caption="OpenTelemetry 遥测链路：应用只用 SDK 或 zero-code agent 产生 telemetry，经 OTLP 交给 Collector 收、处理、分发，三种信号最终各落一个后端。" >}}

### OpenTelemetry Collector 到底在做什么？

Collector 围绕几个核心组件组织起来：

**Receivers（接收端）** 接收来自应用或其他来源的遥测。例如一个 OTLP receiver 可以接收 OpenTelemetry SDK 发来的遥测。

**Processors（处理器）** 在遥测流经管道时修改或控制它。它们可以批处理数据、过滤掉不需要的信息、转换属性，或者施加内存管理方面的限制。

**Exporters（导出端）** 把遥测发往下游系统，可以是可观测性后端，也可以是另一个 Collector。

这些组件通过 pipeline 连起来，通常按 metrics、logs 和 traces 分别配置。

Collector 并不是每个 OpenTelemetry 部署都必须有的，但在团队需要集中处理、统一配置，或者希望能灵活更换遥测目的地时，它特别有用。

在[第 5 个模块](https://github.com/jespino/observability-workshop/blob/main/modules/05-the-collector.md)里，Jesús 介绍了 Collector，并解释它如何处理工作坊应用产生的遥测。

{{< figure src="/images/posts/victoriametrics/200-lets-have-fun-instrumenting-a-hands-on-opentelemetry-workshop/02-collector.svg"
    caption="Collector 内部：receivers 进、processors 改、exporters 出；同一组组件按三种信号拆成不同的 pipeline 分别配置。" >}}

### VictoriaMetrics 在管道里的位置

工作坊用 [VictoriaMetrics](/) 可观测性栈来存储和查看产生的遥测。

每个后端负责一种信号：

- **[VictoriaMetrics](https://github.com/VictoriaMetrics/VictoriaMetrics)** 存储和查询 metrics，支持 Prometheus 兼容的监控工作流。
- **[VictoriaLogs](https://github.com/VictoriaMetrics/VictoriaLogs)** 用 LogsQL 存储和查询日志。
- **[VictoriaTraces](https://github.com/VictoriaMetrics/VictoriaTraces)** 存储和查询分布式 traces。

因为应用是按 OpenTelemetry 插桩的，它的插桩并不绑死在这几个具体的存储组件上。

这种分离是 OpenTelemetry 的主要架构优势之一：开发者用通用的 API 和约定做插桩，基础设施团队则决定遥测怎么收集、怎么处理、怎么存。

工作坊是用一个能完整跑起来的环境来演示这种分离的，而不是给你看几段孤立的配置示例。

## 用 metrics、logs、traces 排查应用问题

收集遥测只是第一步。真正的价值在于用它理解应用行为、调查问题。

Metrics、logs 和 traces 提供的是关于同一个系统的三种互补视角。

设想一个场景：用户抱怨请求很慢。

### 从 metrics 开始：发生了什么？

Metrics 能揭示应用行为随时间的变化。

比如看板上可能显示请求延迟涨了，而进来的请求数量并没有变。

这就说明变慢可能不只是流量变大造成的。

Metrics 帮你找出规律、建立基线，并确定问题是从什么时候开始的。

但它们一般说不清某一次请求完整的执行路径。

### 顺着 traces 走：问题在哪？

分布式 traces 展示一次请求如何在应用和它的依赖之间穿行。

一条 trace 由若干 span 组成，每个 span 代表一个具体操作，比如处理一个 HTTP 请求、执行一次数据库查询，或者调用另一个服务。

如果一个请求要两秒才完成，它的 trace 可能显示大部分时间都花在等一次数据库操作上。

开发者于是可以把排查范围收窄到那个相关组件。

在工作坊里，参与者会学到怎么创建自定义 span、记录错误，以及跨服务传递 trace 上下文。

### 看 logs：还有哪些上下文？

Logs 提供应用内部发生的事件细节。

结构化日志把这些细节存成字段，而不是完全依赖非结构化文本，因而更容易查询。

当日志里带有有效的 trace 和 span 标识符时，它们还能跟对应的 trace 关联起来。

只要相关的遥测和查询集成配置到位，你就能从一条慢请求跳到它执行期间记录的应用事件。

比如一条 trace 可能显示某个数据库操作很慢，而关联的日志会进一步给出超时或操作失败的具体信息。

合在一起，这些信号支撑起更有针对性的排查。

{{< figure src="/images/posts/victoriametrics/200-lets-have-fun-instrumenting-a-hands-on-opentelemetry-workshop/03-troubleshooting.svg"
    caption="三种信号的分工：metrics 先缩小范围并指出起点，traces 定位时间花在哪个 span 或依赖上，logs 用 trace ID 关联出具体原因。" >}}

**Metrics 帮助识别症状，traces 显示时间花在哪里，logs 提供关于发生了什么的额外上下文。**

这也正是为什么一致 resource 属性（比如服务名）和正确的上下文传递如此重要。没有它们，跨服务把遥测连起来会难得多。

工作坊的动手练习会演示开发者如何一步步补上这些上下文，并用产出的遥测来理解应用。

## 从工作坊到生产：什么会变？

本地工作坊环境让实验变得很容易。生产环境带来的是另一套约束。

应用可能要每秒处理上千个请求，跨多个集群运行，或者有几百个服务在产生遥测。

到了这个规模，插桩和遥测处理本身就变成了需要运维的事情。

工作坊最后一个模块引入了几个开发者在上生产前应该评估的考量。

### 1. 插桩与处理开销

遥测不是免费的。

产生 span、记录 metric、处理日志、导出数据，全都要消耗资源。

影响大小取决于插桩配置、应用的负载、记录了多少属性，以及导出的遥测体量。

Collector 同样需要 CPU 和内存去接收、处理和导出数据。

生产部署时，团队应该实测这部分开销，而不是假设默认配置就适合所有负载。

### 2. metric 基数

基数（cardinality）是另一个重要考量，对 metrics 尤其如此。

一个 metric 会生成多少条 time series，取决于它各属性的不同取值组合有多少种。

比如一个按请求方法和状态码统计 HTTP 请求的 metric，组合数还算可控。

但要是再加一个装有唯一请求 ID 的属性，几乎每个请求都会产生一条新的 time series。

这会增加监控系统要处理的 time series 数量，可能影响内存占用、存储需求和查询性能。

在给 metric 加属性之前，开发者应该想清楚：这些属性的取值是否有界，以及它们对聚合是否真的有用。

唯一标识符一般更适合放在 traces 或 logs 里，而不是做 metric 的标签。

工作坊在手动 metrics 的练习里引入了基数，帮参与者理解为什么「选哪个指标」和「属性怎么设计」都很重要。

> 💡 **译注**：为什么唯一 ID 做 label 会出事？因为 metrics 后端的每条 time series 都是一组 label 取值的组合，组合数不是线性增长而是相乘——请求 ID 一加，series 数就约等于请求数。VictoriaMetrics 这类后端虽然对高基数更耐打，但索引、内存和查询扫描都要为每个 series 付账。所以「要看单次请求」这件事应该交给 traces：trace 本来就是按请求存的结构，ID 是它的主键，不用额外付基数的钱。

### 3. 采样与过滤

不是每一份遥测都需要永久保留。

采样让团队能控制 trace 数据的收集量或导出量。

head sampling 在 trace 生命周期的早期就做决定，而 tail sampling 可以先评估已经完成的 trace，再决定保留哪些。

这两种思路在资源消耗、trace 完整性和「做决定时能看到多少信息」上，各有各的取舍。

过滤是另一种降低遥测体量的办法，直接去掉不需要的数据。

但过滤得太狠会让排障变难，尤其是关键信息在事故之前就被丢掉了。

目标不是单纯少收数据，而是保留回答有意义的运维问题所需的信息。

[OpenTelemetry 采样文档](https://opentelemetry.io/docs/concepts/sampling/)里有更多细节。

> 💡 **译注**：head 与 tail 的真正分界线是「决定时能看到什么」。head sampling 在请求刚进来时就得下判断，此时还不知道这条请求后面会不会超时、会不会报错，所以只能按比例盲采——便宜，但可能刚好把那次事故采样掉了。tail sampling 要等整条 trace 结束，因此所有 span 必须先缓冲在 Collector 里，它买到的是「异常必留、正常可丢」，代价是内存与延迟。选哪种，取决于你能不能接受「出事之后才发现没采」。

### 4. 遥测成本与数据保留

随着应用规模扩大，遥测体量会变成一件不可忽视的运维和财务问题。

影响成本的因素有好几个，包括产生的数据量、网络传输、处理开销、存储，以及保留期长短。

不同遥测信号的特性也不一样。

Metrics 通常是聚合过的 time series，traces 代表一次次具体操作，而日志的大小和结构可能差异很大。

一个务实的生产策略应该想清楚：哪些信号是必要的、需要多细的粒度，以及这些信息能保持有用多久。

这也是一个回头检查插桩本身的机会。

从源头减少不必要的 span 或高基数属性，往往比先产生过量遥测、事后再丢弃更有效。

### 5. 隐私与敏感信息

生产环境的插桩还必须考虑敏感数据。

遥测属性、日志消息和 span event 都可能无意中带上个人信息、凭据或其他机密值。

团队应该明确规定：哪些数据允许出现在遥测里，敏感信息应该在哪一环被移除。

Collector 的 processor 能帮助执行其中一部分规则，但从一开始就不把敏感信息记录下来，通常更好。

## 上手 OpenTelemetry 时常犯的几个错

学 OpenTelemetry 不只是配一个 SDK、看到数据出现在看板上就完了。

有几个错误会让一条本来能跑的遥测管道变得难运维、难排障。

一个是以为自动插桩就等于完整可见性。它提供了不错的基础，但开发者仍需判断哪些应用专属操作值得额外插桩。

另一个是没有明确目的就到处收遥测。更多的 metrics、span 和日志并不自动等于更好的可观测性。

服务名不一致、resource 属性缺失，也会让人难以判断某份遥测来自哪个应用或哪个部署。

最后，团队有时会把「本地部署成功」当成「这套配置已经可以上生产」的证明。

工作坊的配置是为了让人理解组件，而生产部署还需要在可靠性、性能、安全和资源管理上做额外决策。

一个有用的做法是：先列出一小批运维问题，为回答它们而插桩，然后评估产出的遥测是否够用。

OpenTelemetry 允许你逐步扩展插桩，不必让每个应用一开始就采用同样的细致程度。

## 继续学习，也为 OpenTelemetry 做点贡献

做完一个工作坊是很好的起点，而 OpenTelemetry 同时也是一个开源社区，学习和贡献的机会很多。

[OpenTelemetry 官方文档](https://opentelemetry.io/docs/)提供按语言划分的插桩指南、Collector 配置示例，以及项目核心概念的解释。

如果你想看这个项目是怎么演进的，OpenTelemetry 的开发工作是公开进行的，都在它的 [GitHub 组织](https://github.com/open-telemetry)里。

项目按 Special Interest Group（SIG）组织，每个组聚焦生态里的一个方向。

比如各语言的 SIG 维护插桩库和 SDK，Collector 相关的 SIG 负责遥测收集与处理组件。

Documentation SIG 帮助维护和改进官方学习材料，包括教程和入门指南。

做贡献不一定非要写复杂代码。改进文档、测试示例、报告可复现的问题、review pull request，都是有用的参与方式。

一个很实际的第一步贡献可以是：在做工作坊时发现某处让人困惑，先确认官方文档有没有讲到，然后提一个澄清建议。

当前有哪些小组、会议安排和社区资源，可以在 [OpenTelemetry 社区页面](https://opentelemetry.io/community/)找到。

## 准备动手玩 OpenTelemetry 了吗？

理解 OpenTelemetry 最好的方式就是动手试。把 [Jesús 的工作坊仓库](https://github.com/jespino/observability-workshop) clone 下来，选一门你顺手的语言，开始给应用插桩。

更想看视频版？可以看 **[Telemetry Talks 第 9 期：Let's Have Fun Instrumenting with OpenTelemetry](https://youtu.be/CjlpwcTcD8c)**，Jesús 在那里带我们过了一遍工作坊，也聊了采用 OpenTelemetry 时的常见难题。

如果你喜欢这个工作坊，**不妨也给它做点贡献！** 这个项目是开源的，你可以补上更多 OpenTelemetry SDK 的示例、支持更多编程语言、把材料翻译成英文和西班牙文之外的语言，或者改进现有的练习和文档，来扩大它的影响面。

## 常见问题（FAQ）

### 1. 上手 OpenTelemetry 最好的方式是什么？

学 OpenTelemetry 最好的方式就是动手实验。先给一个简单的应用插桩，产生 metrics、logs 和 traces，再导出到一个可观测性后端。Jesús Espino 的 [OpenTelemetry 工作坊](https://github.com/jespino/observability-workshop)（也就是 Telemetry Talks 第 9 期里介绍的那个）提供了 Go、Python 和 JavaScript 三套动手练习，材料有英文和西班牙文两版。

### 2. OpenTelemetry 里自动插桩和手动插桩有什么区别？

自动插桩捕获常见的应用操作，比如 HTTP 请求和数据库查询，不需要大改代码。手动插桩让开发者补充应用专属的 metrics、span 和上下文信息。两者是互补的：自动插桩提供基线可见性，手动插桩补上有效排障所需的细节。

### 3. OpenTelemetry Collector 是做什么的？

OpenTelemetry Collector 负责接收、处理和导出遥测数据，包括 metrics、logs 和 traces。它用 receivers、processors 和 exporters 搭出可配置的遥测管道。Collector 帮团队集中管理遥测、施加过滤或批处理，并把数据发送到 VictoriaMetrics、VictoriaLogs、VictoriaTraces 这类可观测性后端。

### 4. 在 OpenTelemetry 里，metrics、logs 和 traces 是怎么配合的？

Metrics 帮助识别性能趋势和异常，traces 展示请求如何在分布式应用中穿行，logs 为单个事件提供详细上下文。这三种遥测信号合在一起，帮开发者调查应用问题、找出瓶颈，更有效地理解系统行为。

### 5. 在生产环境使用 OpenTelemetry 的主要挑战是什么？

常见的生产挑战包括插桩开销、metric 高基数、遥测体量过大、存储成本和敏感数据暴露。开发者应该仔细设计遥测属性、评估采样与过滤策略、配置 Collector 的资源限制，并建立合适的数据保留策略。目标是在收集有用遥测的同时，保住应用性能并控制运维成本。

## 总结

- **先拿基线，再补语义。** 自动插桩能立刻给出请求延迟、错误率和依赖关系；手动插桩才回答「这个请求在业务上做了什么」。两者都要，顺序是先自动后手动。
- **管道是解耦点，不是必经件。** 应用只认 OTLP，Collector 负责收、处理、分发，后端可以换。Collector 不是必装，但当你要统一配置、集中过滤或随时换目的地时，它是最省事的那一层。
- **三种信号各管一段。** metrics 看趋势与起点，traces 定位时间花在哪个 span，logs 用 trace ID 补上原因。上下文传递和一致的 service 名是它们能串起来的前提。
- **生产上先算账再上线。** 插桩与处理开销要实测，metric 属性要问「取值是否有界」，唯一 ID 留给 traces；head 采样便宜但可能漏掉事故，tail 采样能只留异常但要在 Collector 里缓存整条 trace。
- **从源头省，比事后删更有效。** 少造无意义的 span、少加高基数 label，比先全收再过滤省钱也省心；敏感字段最好别落进遥测。
- **本地跑通 ≠ 能上生产。** 工作坊配好的是可理解性，生产还要补可靠性、性能、安全和资源管理上的决策。

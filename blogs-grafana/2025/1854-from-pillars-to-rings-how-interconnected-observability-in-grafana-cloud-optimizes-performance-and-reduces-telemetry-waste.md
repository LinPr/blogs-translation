# 从支柱到圆环：Grafana Cloud 中互连的可观测性如何优化性能、减少遥测浪费

> 原文标题：From pillars to rings: How interconnected observability in Grafana Cloud optimizes performance and reduces telemetry waste
> 原文链接：https://grafana.com/blog/from-pillars-to-rings-how-interconnected-observability-in-grafana-cloud-optimizes-performance-and-reduces-telemetry-waste/
> 发布日期：2025-10-16

---


## 核心要点

- 该做什么？ 与建议修复动作绑定的告警与 dashboard
- 可观测性最佳实践：从噪声中浮现信号、只采集需要的（且只在需要时采集）、最小化成本，并尽可能实现自动化
- 在上下文中触发的建议、修复方案与 playbook——不是靠人扫十几个标签页，而是靠方案内置的预接线工作流
- 该做什么？ 实时的直接建议与解释
- 方案提供开箱即用的 dashboard、告警与 ML 建议，并映射到关于集群健康、pod 行为与服务性能的行业最佳实践

## 导读

在可观测性领域，我们传统上被教导用**支柱（pillars）**来思考——也就是 logs、metrics、traces（以及最近的 profiles）。但支柱是僵硬的、互不相连的。它们既不反映现代系统实际如何运作，也不反映我们如何在实时中排障。（全文分 5 个小节展开。）

---

所以让我们改变这种方式。不要再想支柱，而要想**圆环（rings）**——这些圆环是可观测性互相连接的层次，每一层都建立在其他层之上，并围绕着一个核心概念：**有主张的可观测性方案（opinionated observability solutions）**。

本文会讲清我们如何把 metrics、logs 与 traces 在上下文中结合起来，交付更强的可观测性结果。通过连接这些信号，我们能在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中构建有主张的解决方案——这些方案被设计用来优化**性能**、减少浪费，并帮你专注在真正重要的数据上。

![维恩图，三个重叠的圆分别标注 Logs、Metrics、Traces](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1920x1080%2F3d11055c02%2Fthree-rings.jpg&w=3840&q=75)

## 内核：三个遥测圆环

Metrics、logs 与 traces 不是彼此独立的工具；它们是观察同一个系统的不同镜片。但在深入讨论如何把三者配合使用之前，先快速定义每个信号做什么。

**Traces** 揭示一个请求穿越系统的路径。借助 OpenTelemetry 与 [Grafana Cloud Traces](https://grafana.com/products/cloud/traces/?pg=blog&plcmt=body-txt)（由 Grafana Tempo 驱动）这类工具，你可以获得交易级的视图。Traces 能告诉你发生了什么、在哪里变慢，以及它如何跨服务连接。

**Logs** 讲述事件的细粒度故事。当它们被结构化、集中化，并用 [Grafana Cloud Logs](https://grafana.com/products/cloud/logs/?pg=blog&plcmt=body-txt)（由 Grafana Loki 驱动）这类工具赋予上下文后，它们就不再吵闹，而开始解释某件事**为什么**发生。

**Metrics** 汇总系统当前与历史的状态。想想 CPU 使用率、请求延迟、错误率。[Grafana Cloud Metrics](https://grafana.com/products/cloud/metrics/?pg=blog&plcmt=body-txt)（由 Grafana Mimir 驱动）支持 Prometheus、OTel metrics 等等，给你系统的脉搏。

每个圆环都承担独特角色，但它们本就应当一起看，为你的遥测提供上下文，帮你推动行动与结果。

### 你可能会问：那 profiles 呢？

虽然 profiles 传统上不被算作可观测性的三个核心支柱之一，但在 Grafana Labs，我们把 **profiles** 视为正在浮现的**第四个信号**。与 metrics、logs 和 traces 一起使用时，profiles 能增加关键的深度，帮团队从可观测性栈里获得更多价值。

![维恩图，重叠的圆标注 Logs、Metrics、Traces、Profiles](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F685x782%2Fff6c81383e%2Ffour-rings.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

话虽如此，本文会聚焦在我们今天如何使用 metrics、logs 与 traces，因为这是组织最可能起步、同时也最可能把它们各自孤立起来的信号。当你准备好在[成熟度之旅](https://grafana.com/maturity-model/?pg=blog&plcmt=body-txt)上迈出下一步——我们强烈推荐你这么做——请看看[这篇关于 Grafana Cloud Profiles 的博客](https://grafana.com/blog/2023/08/09/grafana-cloud-profiles-for-continuous-profiling/?pg=from-pillars-to-rings-how-interconnected-observability-in-grafana-cloud-optimizes-performance-and-reduces-telemetry-waste&plcmt=in-text)，了解 profiles 如何正在成为我们开箱即用方案的一部分。

> 💡 **译注**：**「pillars（支柱）」这个比喻之所以成了行业标准，其实有历史原因，而它的局限性也正是这篇文章要挑战的**。**这个说法诞生于可观测性的"工具时代"**：**logs 有 ELK，metrics 有 Prometheus，traces 有 Jaeger，三者是由不同厂商、不同团队、在不同年代建起来的**——**"三支柱"这个词准确地描述了当时的**组织现实**（三个部门、三套系统、三份预算），**而不是数据的**技术本质**。**它的副作用是**：**它暗示这三者是可以分开对待、分别优化的**——**于是你会看到"我们先把 metrics 做好，明年再搞 traces"这样的路线图**。**问题是**：**故障从来不会按信号分家发生**。**一次真实的延迟问题，它的证据天然分散在三个地方**：**metrics 告诉你"p99 从 200ms 涨到 800ms"**（**症状**），**traces 告诉你"变慢的是调用支付服务那次 span"**（**位置**），**logs 告诉你"支付服务的连接池耗尽了，因为在等一把锁"**（**原因**）。**少了任何一环，你都只能猜**。**"rings（圆环）"这个新比喻要表达的正是**这三者是**同心套叠**而不是并列**：**它们指向同一个系统的同一个时刻，只是分辨率不同**。**这也解释了为什么文章把"opinionated（有主张）"作为核心词**：**如果信号天然是一体的，那么"把三者拼起来"这件事就不该由客户手工做**——**产品应该预先知道"看 Kubernetes 该把哪些 metrics/logs/traces 放到一起"**。**顺带说，"有主张"在工程文化里有时是贬义（意味着不灵活），但这里恰恰相反**：**它指的是"给出一个经过验证的默认值"，而不是"唯一做法"**。**区别在于：有主张的软件**仍然可配置**，但它替你做了 80% 的决定，让你从"该怎么做"变成"这样做行不行"**。**对于一个新团队，这个差别决定了"三天能出第一个 dashboard"还是"三周还在调研"**。

## 超越信号本身：当圆环被连接起来会发生什么

收集 logs、metrics 与 traces 是不够的。许多团队停在这里，以为自己"做完了可观测性"，因为他们有了 dashboard 和告警。但这只是开始。

是的，你可以自建 dashboard、自行配置告警。但这些工具只是**原材料**——强大但未经提炼。要超越 dashboard，我们需要把下列两者结合：

- **可观测性最佳实践**，比如结构化日志、低基数 metrics、分布式追踪、RED metrics 与黄金信号
- **技术最佳实践**，比如服务发现、容器编排、云架构模式、Kubernetes readiness/liveness 探针等等

当这些被整合起来，当你不只知道**该观测什么**，还知道**它为什么重要**以及**该拿这些洞察做什么**时，你就到达了我们所说的地方：

### 有主张的可观测性，且在上下文中

一个有主张的可观测性方案，通过打包下面三样东西，交付自动化、上下文丰富、成本有效的可见性：

- **被观测的技术**：系统的**上下文**
- **运维最佳实践**：关于如何让系统保持健康与高性能的指导
- **可观测性最佳实践**：从噪声中浮现信号、只采集需要的（且只在需要时采集）、最小化成本，并尽可能实现自动化

![维恩图，重叠的圆标注 Logs、Metrics、Traces、Profiles](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F567x576%2Fb029de4bfe%2Fopinionated-slutions.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

当遥测圆环被连接起来、可观测性以有主张的上下文层次交付时，结果是可衡量的：

- **更快解决（更低的 MTTR）**：根因检测以分钟计，而不是小时计
- **更高的运维效率**：更少的误报，更严格的 SLO 合规
- **更低的云成本**：用准确、带上下文的数据来合理配置资源

这不是未来。这正在今天发生！有主张的可观测性（且在上下文中）不只是回答「正在发生什么」，它回答每个工程团队真正需要知道的三个问题：

1. **该观测什么？** 与已知最佳实践（如 SRE 原则、黄金信号、云原生模式）对齐的精选 dashboard、告警规则、SLO 与遥测配置。
2. **为什么坏了？** 跨信号关联——延迟尖峰、错误率、SLO 劣化——回接到解释根因（而不只是症状）的 trace 路径与日志。
3. **该做什么？** 在上下文中触发的建议、修复方案与 playbook——不是靠人扫十几个标签页，而是靠方案内置的预接线工作流。

![流程图：「Opinionated Solutions」指向三个问题：What to observe、Why it's broken、What to do about it](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F753x628%2F2e0a2f71c5%2Fopinionated-solutions-questions.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

这个模型已经在通过 Grafana Cloud 的各方案提升可观测性的标准体验：Kubernetes Monitoring、Cloud Provider Observability、Application Observability 与 Frontend Observability（由我们的 knowledge graph 驱动）。

## 有主张的可观测性在上下文中的真实例子

### Kubernetes Monitoring

我们的 [Kubernetes Monitoring](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/?pg=blog&plcmt=body-txt) 方案提供开箱即用的 dashboard、告警与 ML 建议，并映射到关于集群健康、pod 行为与服务性能的行业最佳实践。

它不只是摄入数据。它理解 Kubernetes，可视化阈值，并跨集群、pod、节点、工作负载与命名空间把日志和 metrics 缝合起来。这让平台团队无需从零搭建，就能获得完整的上下文视图。

**它如何回答那三个大问题：**

- **该观测什么？** CPU、内存、重启次数、网络与存储使用
- **为什么坏了？** 带上下文的、可下钻到相关日志的视图
- **该做什么？** 与建议修复动作绑定的告警与 dashboard

### Cloud Provider Observability

每一种云监控方案——无论是面向 [AWS](https://grafana.com/solutions/cloud-monitoring-aws/?pg=blog&plcmt=body-txt)、[Microsoft Azure](https://grafana.com/solutions/cloud-monitoring-microsoft-azure/?pg=blog&plcmt=body-txt) 还是 [Google Cloud](https://grafana.com/solutions/cloud-monitoring-google-cloud/?pg=blog&plcmt=body-txt)——都针对该提供商的原生服务做了裁剪。Grafana Cloud 连接到 API 与遥测管道，把托管服务（算力、存储、网络以及更多）的日志与 metrics 呈现出来。

价值在于预先映射好的服务上下文，这样你就不必自建 dashboard 或告警。这些方案预装了就反映你云部署真实架构的视图、阈值与关联关系。

**它如何回答那三个大问题：**

- **该观测什么？** 云原生服务的 metrics 与健康检查
- **为什么坏了？** 预接线的告警与日志，紧挨着 metrics 呈现
- **该做什么？** 基于云特有异常（比如自动扩缩容失败、限流问题）的 runbook 指导

### Grafana Cloud Knowledge Graph

[Knowledge Graph](https://grafana.com/docs/grafana-cloud/knowledge-graph/?pg=blog&plcmt=body-txt)（前身是 Asserts）为可观测性栈增加了一个关键层次：基于 SLO 的分析，对服务健康、性能与可靠性提供自动化洞察。与展示**一切**的 dashboard 不同，Knowledge Graph 只在出问题时浮现相关的上下文，帮你专注在最重要的事情上。

通过分析遥测数据，我们的 knowledge graph 能识别问题、把它们与服务依赖关联起来，并用平实的语言解释。它借助有主张的阈值、服务边界与历史模式，让你拿到的是**答案**，而不是一堆告警。

**它如何回答那三个大问题：**

- **该观测什么？** 每个服务的信号，而不是噪声
- **为什么坏了？** 基于依赖映射的自动根因分析
- **该做什么？** 实时的直接建议与解释

## 最外圈的环：一个理解你系统的 AI assistant

环绕着遥测圆环的，是一个新的、正在形成的 AI 驱动可观测性之环。[Grafana Assistant](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/?pg=blog&plcmt=body-txt) 为 Grafana Cloud 中的可观测性工作流而构建，帮团队用自动化洞察、带上下文的告警与智能的监控建议来管理复杂系统。

它把遥测信号翻译成人能读懂的语言，然后可以建议下一步做什么。这意味着：

- 更少的 war room
- 更少翻 dashboard 的时间
- 对自己看到的东西、以及它为什么重要，有更多信心

![维恩图，标题为「Grafana Assistant」，重叠的圆标注 Logs、Metrics、Traces、Profiles](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F631x812%2F730c7ae266%2Fassistant-ring.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

当然，AI 的水平只取决于我们喂给它的数据和结构——这正是有主张的可观测性方案是完美地基的原因。它们提供干净、精选、且被特意裁剪过的数据，用来在正确的时机浮现正确的信号。

## 为下一步做好准备

可观测性的未来不只是"看见"你的系统。而是**理解**它们，并有信心地行动。

迟早——而且会很快——这将成为默认：遥测在设计上就是相连的，可观测性被最佳实践所丰富，AI 则清晰地解读这一切。

我们一直在扩展和改进 Grafana Cloud。想跟上全部最新更新，请看 [What's New from Grafana Labs](https://grafana.com/whats-new/?pg=blog&plcmt=body-txt) 页面。也请深入我们的[完整方案列表](https://grafana.com/solutions/?pg=blog&plcmt=body-txt)，找到适合你需要的那一个。

圆环已在转动。可观测性的下一个时代，是互连的、有上下文的、AI 驱动的。

---

下图把文章的核心比喻「pillars → rings」画出来：内三环是信号，外面套着方案层与 AI 层。

```
 ┌──────────────────────────────────────────────────────────────────────────┐
 │  最外圈：Grafana Assistant（AI）                                          │
 │  把遥测翻译成人话 → 建议下一步 → 减少 war room / 减少翻 dashboard          │
 │                                                                          │
 │  ┌────────────────────────────────────────────────────────────────────┐  │
 │  │  第三环：有主张的方案层（opinionated solutions in context）          │  │
 │  │  Kubernetes Monitoring · Cloud Provider O11y                       │  │
 │  │  Application O11y · Frontend O11y · Knowledge Graph                │  │
 │  │                                                                    │  │
 │  │  每个方案都回答三个问题：                                            │  │
 │  │    ① 该观测什么？  → 精选 dashboard / 告警规则 / SLO / 采集配置       │  │
 │  │    ② 为什么坏了？  → 跨信号关联 → 回接 trace 路径与日志              │  │
 │  │    ③ 该做什么？    → 建议 / 修复方案 / playbook（预接线工作流）       │  │
 │  │                                                                    │  │
 │  │  ┌──────────────────────────────────────────────────────────────┐  │  │
 │  │  │  内三环：遥测信号（同一系统的不同分辨率）                        │  │  │
 │  │  │                                                              │  │  │
 │  │  │        ┌─────────┐                                          │  │  │
 │  │  │        │ Traces  │ 请求走了哪条路径 · 哪里慢 · 跨服务怎么连     │  │  │
 │  │  │        │  Tempo  │                                          │  │  │
 │  │  │        └────┬────┘                                          │  │  │
 │  │  │   ┌─────────┐│┌─────────┐                                   │  │  │
 │  │  │   │  Logs   │││ Metrics │                                  │  │  │
 │  │  │   │  Loki   │││  Mimir  │                                  │  │  │
 │  │  │   └─────────┘│└─────────┘                                   │  │  │
 │  │  │        ┌─────┴────┐                                         │  │  │
 │  │  │        │ Profiles │ 第四信号（更细的深度）                    │  │  │
 │  │  │        │Pyroscope │                                         │  │  │
 │  │  │        └──────────┘                                         │  │  │
 │  │  └──────────────────────────────────────────────────────────────┘  │  │
 │  └────────────────────────────────────────────────────────────────────┘  │
 └──────────────────────────────────────────────────────────────────────────┘

   ↑ 支撑关系：外圈依赖内圈的"干净、精选、被裁剪过的数据"
```

**读这张图的关键**：**"从支柱到圆环"不是把三个框改成三个圈，而是把**组装责任**从客户手里拿走**。**旧模型里，你拿到三套独立工具，自己决定怎么拼；新模型里，产品已按"看 Kubernetes 该看什么"把信号预先绑定好，你只需确认**。**而最外层 AI 的有效性，完全取决于内层是否已经把数据整理成结构——这也是文章最后那句"AI 只取决于我们喂给它的数据和结构"的真正含义**。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

**Tags**：[Grafana Cloud](https://grafana.com/tags/grafana-cloud?pg=from-pillars-to-rings-how-interconnected-observability-in-grafana-cloud-optimizes-performance-and-reduces-telemetry-waste)

> 💡 **译注**：**"三个大问题"里第三个「该做什么」（what should you do about it）是最容易被忽略、但商业价值最高的一环，值得说清楚它为什么难**。**前两个问题（该看什么、为什么坏）本质上是**信息问题**——**答案已经在数据里，只要有足够的关联能力就能提取出来**。**而第三个问题是**决策问题**——**它的答案不在数据里，而在对系统、组织、风险的判断里**。**举个具体的**：**你看到 p99 延迟从 200ms 涨到 800ms，并且发现原因是数据库连接池耗尽。到这里前两个问题都答完了**。**但"该做什么"有至少四个不同答案**：**（1）临时把连接池调大**（**快、但可能掩盖真实的慢查询问题**）；**（2）回滚最近那次发布**（**可能有效、但也会回滚掉其他改进**）；**（3）对慢查询加索引**（**治本、但要几小时才生效且期间有 DDL 风险**）；**（4）加限流保护数据库**（**牺牲部分用户体验换取系统存活**）。**这四个答案对应完全不同的风险、成本和生效时间，没有"数据能告诉你的正确答案"**。**所以"有主张的方案"在第三个问题上的做法是**给出**带上下文的选项**，而不是**单一指令**：**"检测到连接池耗尽，最近 40 分钟内有部署，建议优先评估回滚；同时提供慢查询清单供加索引参考"**——**它把"决策所需的信息"组织好了，但决定权仍在人手上**。**这也和前面那篇（1849）的"human in the loop"呼应**：**在可靠性场景里，AI 越靠近"执行"，风险越高；越靠近"组织信息"，价值越高**。**一个实用的判断标准**：**如果一个建议的后果是"可以 30 秒内撤回的"，那可以自动化；如果是"需要几小时才能确认好坏的"，必须由人决策**。

> 💡 **译注**：**把 profiles 称为"第四个信号"而不是"第四个支柱"，这个措辞的差别其实很讲究，值得点一下**。**"支柱"暗示**平级的、可替换的**——**三者并列，缺一个房子就塌**。**而"信号"暗示**同一件事的不同观测方式**。**为什么 profiles 不适合作支柱**？**因为它在**数据形态**上和前三者有个根本差异**：**metrics 是数值序列，logs 是事件流，traces 是树结构**——**这三者都可以用"时间 + 标签 + 内容"来描述**。**而 profiles 的核心是**调用栈的聚合统计**（**火焰图**）：**它的组织维度是"代码位置"而不是"时间点"**——**你问的问题不是"什么时候",而是"哪一行代码占了多少 CPU"**。**这个差异带来一个很实际的后果**：**profiles 的体积和基数特征与前三者完全不同**——**一个服务的火焰图可能是几万个栈帧的聚合，压缩后仍然比同样时长的 trace 大得多**。**这也解释了为什么它成熟最晚**（**采集开销、存储成本、可视化方式都和前三者不同**），**以及为什么 Grafana 在 2025 年才把它加进 Adaptive Telemetry**（**见 1848 篇：Adaptive Profiles 到今年才进私有预览**）。**顺带说，这也解释了文章里那句**"本文聚焦 metrics/logs/traces，因为这是组织最可能起步、同时也最可能把它们各自孤立起来的信号"**——**孤立它们的原因是历史（三套系统），而不是技术必要性；而 profiles 因为出现得晚，反而在设计时就默认要和其他信号打通**。**这是个有趣的规律**：**新技术往往比旧技术更容易做对，因为它不必背着历史包袱**。

> 💡 **译注**：**「AI 只取决于我们喂给它的数据和结构」这句话，是这篇文章里最诚实的一句，也是理解为什么厂商要推"有主张的方案"的关键**。**有一个常被忽略的因果关系**：**AI 在可观测性里的效果上限，不由模型能力决定，而由**数据是否有结构**决定**。**举例对比**：**如果 A 团队的数据是"三个独立系统，label 命名各不相同（`service`/`app`/`application`），时间戳精度不一，日志是非结构化文本"**——**那么 AI 拿到这些数据，只能做局部问答（"这条日志什么意思"），做不了跨信号推理，因为它连"这两条数据说的是同一个服务"都判断不出来**。**而 B 团队的数据是"统一的 `service.name`（OTel semconv）、统一的资源属性、日志是 JSON 且带 trace_id"**——**AI 就能做"这个错误日志属于哪条 trace、那条 trace 里哪个 span 最慢、那个 span 对应的服务最近有没有部署"这样的四级推理**。**同样的模型、同样的提问，效果差一个数量级**。**这就是"有主张的方案"的深层动机**：**它不只是让客户少配置，更是**在采集端就把结构统一了**——**因为方案知道"Kubernetes 的监控数据应该长什么样"，它就能强制生成一致的 label 和关联字段**。**从这个角度看**：**"opinionated"表面上是产品设计选择，实质上是**在为 AI 铺路**——**先统一结构，再谈智能**。**这也给自建方案一个明确启示**：**如果你想引入 AI 排障，先别急着接模型，先花两周把 `service.name`、`trace_id`、`deployment` 这几个字段在所有信号里统一起来**——**这一步的收益，比换个更强的模型大得多**。

---

## 总结

**关键结论**

- 该做什么？ 与建议修复动作绑定的告警与 dashboard
- 可观测性最佳实践：从噪声中浮现信号、只采集需要的（且只在需要时采集）、最小化成本，并尽可能实现自动化
- 在上下文中触发的建议、修复方案与 playbook——不是靠人扫十几个标签页，而是靠方案内置的预接线工作流

**行文脉络**

- 内核：三个遥测圆环
- 超越信号本身：当圆环被连接起来会发生什么
- 有主张的可观测性在上下文中的真实例子
- 最外圈的环：一个理解你系统的 AI assistant
- 为下一步做好准备

*（本段由正文结构与核心要点自动整理。）*

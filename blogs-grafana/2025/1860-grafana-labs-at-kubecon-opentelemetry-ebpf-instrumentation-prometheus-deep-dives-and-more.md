# Grafana Labs 在 KubeCon：OpenTelemetry eBPF Instrumentation、Prometheus 深度解析以及更多

> 原文标题：Grafana Labs at KubeCon: OpenTelemetry eBPF Instrumentation, Prometheus deep dives, and more
> 原文链接：https://grafana.com/blog/grafana-labs-at-kubecon-opentelemetry-ebpf-instrumentation-prometheus-deep-dives-and-more/
> 发布日期：2025-10-29

---


## 核心要点

- KubeCon + CloudNativeCon North America 2025 就在眼前——我们迫不及待想在那里见到你！
- 活动将于 11 月 10–13 日在佐治亚州亚特兰大举行，把开源爱好者聚集到 Cloud Native Computing Foundation 的旗舰会议
- Grafana Labs 是 KubeCon North America 2025 的自豪的银牌赞助商，包括 Observability Day 2025
- 如果你打算参加，请到 KubeCon 赞助商解决方案展示区的 444 展位（B3 馆）来见见团队、拿点小礼品（毕竟谁不想要一张抱着佐治亚水蜜桃的 Grot 贴纸呢？
- 演讲会讨论那些可以被克服或避免的挑战与陷阱

## 导读

[KubeCon + CloudNativeCon North America 2025](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/) 就在眼前——我们迫不及待想在那里见到你！（全文分 1 个小节展开。）

---

活动将于 **11 月 10–13 日**在**佐治亚州亚特兰大**举行，把开源爱好者聚集到 Cloud Native Computing Foundation 的旗舰会议。今年这场活动尤其特别，它标志着 [CNCF 的十周年](https://www.cncf.io/announcements/2025/07/31/cncf-unveils-schedule-for-10th-anniversary-edition-of-kubecon-cloudnativecon-north-america/)。

Grafana Labs 是 KubeCon North America 2025 的[自豪的银牌赞助商](https://grafana.com/events/kubecon/?pg=blog&plcmt=body-txt)，包括 [Observability Day 2025](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/observability-day/)。

如果你打算参加，请到 KubeCon 赞助商解决方案展示区的 **#444 展位（B3 馆）**来见见团队、拿点小礼品（毕竟谁不想要一张抱着佐治亚水蜜桃的 Grot 贴纸呢？！）。

![Grafana Labs 吉祥物 Grot 抱着一个水蜜桃的图像……](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F317x351%2F468719cf46%2Fgrot-sticker-kubecon2025_3.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

你也可以[联系我们安排一次会面](https://events.grafana.com/2025-11-kubeconnorthamerica-meetingrequest/?pg=blog&plcmt=body-txt)，与我们的一位专家聊聊，或者参加我们参与的某个 session（下面有更多介绍）。

下图是按天整理的本届 KubeCon 上 Grafana Labs 相关 session 时间表，方便你安排行程：

```
   11 月 10 日（周一）        11 月 11 日（周二）
   ─────────────────        ─────────────────
   10:40–11:05              17:45–18:15
   Telemetry that           Straight into the deep end!
   matches your model,      Learning Kubernetes and cloud
   verified live            native from scratch in late 2024
   （Liudmila Molkova）       （Éamon Ryan / Ayah Elshaikh）

   11 月 12 日（周三）                                11 月 13 日（周四）
   ─────────────────                                ──────────────────
   14:15–14:45  UX Research Report:                  13:45–14:15
                Prometheus and OTel's                 Prometheus intro, deep dive,
                resource attributes                   and open Q+A
                （Victoria Nduka / Amy Super）          （Owen Williams）

   16:00–16:25  Debugging your cluster when it's on fire
                （Nikola Grcevski / Tyler Yahn）

   17:30–18:00  Observing dark matter with OpenTelemetry
                （Mario Macías / Sam Alipio）

   ⌂ 全程：#444 展位（B3 馆）· 银牌赞助商 · 含 Observability Day 2025
```

**一条实用的安排建议**：**如果只能去一场，优先选「Debugging your cluster when it's on fire」**——**它是唯一一场讲**具体可操作的新工具**（OpenTelemetry eBPF Instrumentation）而不是理念或研究报告的 session**，**而且它的前提条件（"集群已经在出问题、但没改代码也不想改配置"）几乎对应所有人的真实处境**。

## Grafana Labs 参与的 KubeCon session

以下 KubeCon North America 的演讲（时间均为当地时间）由 Grafana Labs 团队成员参与或主讲：

### [与你模型相符的遥测，实时验证](https://colocatedeventsna2025.sched.com/event/28D11/telemetry-that-matches-your-model-verified-live-liudmila-molkova-microsoft-jeremy-blythe-evertz)

**11 月 10 日（周一）• 10:40–11:05 EST**

OpenTelemetry 的[语义约定（semantic conventions）](https://opentelemetry.io/docs/concepts/semantic-conventions/)定义了遥测应该长什么样，但插桩在实践里真的遵守它们吗？你的组织可能定义了额外的约定——但当约定演进时，你如何确保插桩仍然是最新的？

如果你能拿到一份关于你应用实际产生的遥测的完整报告，并对照你的约定模型做校验，会怎样？

在这场 session 里，Grafana Labs 的 Staff Developer Advocate Liudmila Molkova 与 Evertz 的 VP Engineering Jeremy Blythe 会分享 **OpenTelemetry Weaver 的 live check**：一个验证工具，它实时监听遥测，并对照形式化定义的约定分析其兼容性。他们会展示如何在 CI/CD 管道里跑 live check，在生产之前就抓住插桩问题——不必再猜你的遥测是否符合你的模型。

除了基本的模型合规性，两位讲者还会演示如何编写 **Rego** 策略来强制执行组织特有的检查与最佳实践。

> 💡 **译注**：**「遥测与你定义的模型是否一致」这个问题，在有几十个服务、七八种语言、多个 SDK 版本的组织里，是一个非常真实且非常难缠的问题，值得说清它为什么值得一场 KubeCon session**。**根源在于**SemConv 是**建议**而不是**强制**：**SDK 提供的是"默认行为 + 可覆盖"，而覆盖是极容易发生的**——**某个团队为了图方便，把 `http.method` 写成 `http_method`；另一个团队打了自定义的 `service` 标签而不是标准的 `service.name`**。**单看每个服务都没错（它们各自能查），但**跨服务查询时就崩了**：**你在 Grafana 里写 `sum by (service_name)`，会发现有一半服务聚合不出来**。**这个问题的可怕之处在于**它的**不可见性**——**你不会收到错误，只会得到一份悄悄少了半截数据的图表**，**而基于错误图表做的容量决策、SLO 计算、计费分摊全都是错的**。**Weaver 的 live check 解决的正是在**部署前**发现偏差**：**它把 SemConv（或者你自己的约定模型）当成 schema，把实际的遥测当成数据，做一次 schema 校验**。**把它放进 CI/CD 这一步很关键**——**因为它把"约定一致性"从一个**周期性审计**变成了**阻止坏代码合并的门禁**。**这和数据库 schema 迁移必须过 CI 是同一个思路**：**不要指望人记得，让机器拦住**。**Rego 那部分也值得注意**：**Weaver 本身只校验通用 SemConv，而每个组织都有自己的额外要求**（**比如"所有面向客户的服务必须打 `customer.tier` 标签，取值只能是 free/pro/enterprise"**）。**用 Rego（Open Policy Agent 的策略语言）来写这些组织规则，意味着校验逻辑本身可以被版本控制、评审、复用**——**而不是散落在某个 wiki 页面上**。

### [直接跳进深水区！2024 年底从零学 Kubernetes 与云原生](https://kccncna2025.sched.com/event/27FXs/straight-into-the-deep-end-learning-kubernetes-and-cloud-native-from-scratch-in-late-2024-eamon-ryan-ayah-elshaikh-grafana-labs)

**11 月 11 日（周二）• 17:45–18:15 EST**

参加 KubeCon 的许多人已经在云原生和 Kubernetes 上投入了多年——他们的技术知识是随着这些概念和技术的发展一起成长的。

但对另一些人来说并非如此。有些人刚刚开始职业生涯。还有些人是从使用更旧方法、工具和技术的行业转过来的。

这场由 Grafana Labs 的 Senior Principal Field Engineer Éamon Ryan 与 Senior Field Engineer Ayah Elshaikh 主讲的演讲，目标是把这些人的经历讲清楚：透过一位最近才这么做的工程师的眼睛，看今天一头扎进 Kubernetes 与云原生是什么感觉——他是以成熟形态学习它，而不是跟着它迭代成长。演讲会讨论那些可以被克服或避免的挑战与陷阱。

此外，这场 session 也会从另一位已用 Kubernetes 多年的工程师的视角，讲这些年来哪些变化让事情变得更容易了。

### [UX 研究报告：Prometheus 与 OTel 的 resource attributes](https://kccncna2025.sched.com/event/27FZr/ux-research-report-prometheus-and-otels-resource-attributes-victoria-nduka-independent-amy-super-grafana-labs)

**11 月 12 日（周三）• 14:15–14:45 EST**

Prometheus 和 OpenTelemetry 是两个专注可观测性的 CNCF 项目，各自在主要用途上都表现出色。但众所周知，它们集成之旅的起步并不顺利。这个故事随着时间在变好，而且是以数据驱动的方式在做！

通过 CNCF 的 [LFX 导师计划](https://mentorship.lfx.linuxfoundation.org/#projects_all)，本场演讲的讲者——独立用户体验设计师 Victoria Nduka 与 Grafana Labs 的 Principal Product Designer Amy Super——开展了 UX 研究，来理解 Prometheus 应该如何处理 OTel 的 [resource attributes](https://opentelemetry.io/docs/languages/js/resources/)。她们用定量与定性的方法，收集了两个项目共同创始人、现任与往任维护者，以及若干终端用户的意见。

参加这场演讲，你会更多了解哪些地方做得好、哪些还可以改进，同时听 Victoria 和 Amy 对项目维护者提出的有依据的建议。

> 💡 **译注**：**「Prometheus 与 OTel 的集成起步不顺」这件事，是过去几年可观测性领域最有意思的一段技术史，值得简要回顾，因为它直接影响你现在该怎么打标签**。**问题的核心在于两个项目对**"标识一条时间序列"**的模型根本不同**。**Prometheus 的模型是**扁平标签集**：**一条序列就是 `metric_name{label1="v1", label2="v2"}`，所有 label 平级，没有层级**。**OTel 的模型是**分层的**：**Resource（描述产生遥测的实体，如主机、Pod、服务）+ InstrumentationScope（描述产生它的库与版本）+ 数据点属性**。**这个差异带来一个具体的后果**：**OTel 把 `service.name`、`host.name` 放在 Resource 上，语义上它们是"这条遥测来自谁"的属性，而不是"这个数据点是什么"的属性**。**但当 OTel 数据要变成 Prometheus 序列时，Resource 属性必须被**摊平**成 label——**于是要么全部塞进去（序列基数爆炸），要么按白名单挑选（信息丢失）**。**更复杂的是**OTel 的 Resource 属性名用点号（`service.name`），而 Prometheus 的 label 名不允许点号**，**必须转换成下划线（`service_name`）**——**这个转换规则在各实现里曾经不一致，导致同一个 Resource 属性在不同 exporter 里变成不同的 label 名**。**这场 UX 研究的价值在于**：**它不是从规范出发讨论"应该怎么设计"，而是去**问真实用户**"你实际怎么用这些属性、你希望 Prometheus 怎么处理它们"**——**这在开源协议设计里是相对少见但极其必要的做法**。**对使用者的实用建议**：**如果你同时用 Prometheus 和 OTel，务必在 Collector 里显式配置 resource 到 label 的映射（**用 `resource_to_telemetry_conversion` 或 Prometheus exporter 的 `resource_to_telemetry_conversion` 选项**），并且**在团队里统一一份映射表**——**不要依赖默认行为**，因为**默认行为在版本之间变过，而变了之后你的 dashboard 会安静地查不到数据**。

### [当你的集群着火时如何调试](https://kccncna2025.sched.com/event/27FbD/debugging-your-cluster-when-its-on-fire-nikola-grcevski-grafana-labs-tyler-yahn-splunk)

**11 月 12 日（周三）• 16:00–16:25 EST**

想象你有一个 Kubernetes 集群，承载着若干服务。也许这些服务用不同的编程语言写成，也许集群里还有一些数据库。现在想象这个集群间歇性地出现错误，而且很难判断到底发生了什么。

在这场演讲里，Grafana Labs 的 Principal Software Engineer Nikola Grcevski 与 Splunk 的 Senior Software Engineer Tyler Yahn 会展示：如何用新的 [OpenTelemetry eBPF Instrumentation](https://opentelemetry.io/docs/zero-code/obi/) 项目，**立即**给一个正在出问题的生产环境集群加上详细的遥测，同时**不改变任何**现有集群配置或应用。他们会演示如何利用按需的分布式追踪与连接图，获得关于集群或服务哪里出问题的洞察——**即使这是你第一次听说 OpenTelemetry 这个词**。

他们还会讨论让这项技术可以安全地部署在一个已经出问题的环境里、而不会进一步损害集群稳定性的设计原则。

### [用 OpenTelemetry 观测暗物质](https://kccncna2025.sched.com/event/27Fc8/observing-dark-matter-with-opentelemetry-sam-alipio-mario-macias-grafana-labs)

**11 月 12 日（周三）• 17:30–18:00 EST**

浪费时间的故事（以及大量情绪）。当我们给应用插桩、试图采集请求耗时的时候，我们到底在测什么时间？当客户端请求报告的耗时与服务器报告的耗时相差甚远时，我们该得出什么结论？当我们的 trace 里出现「暗物质」空缺时，我们该怪网络、反向代理，还是监控工具？

这场由 Grafana Labs 的 Staff Software Engineer Mario Macías 与 Pasteur Labs 的 Staff Product Manager Sam Alipio 主讲的演讲，讨论请求耗时测量中一些微妙的细节——它们常常导致完全误导性的结果。他们会深入几种流行编程语言里的 OpenTelemetry 插桩方式，并把 trace 或日志里的耗时数字对应到它们的真实含义。

他们还会展示：使用新近捐赠的 OpenTelemetry eBPF Instrumentation 做应用插桩，如何让你增强自己的遥测、克服耗时测量中的各种不准确……从而更接近真相。

### [Prometheus 入门、深度解析与开放问答](https://kccncna2025.sched.com/event/27Nm4/prometheus-intro-deep-dive-and-open-q+a-ganesh-vernekar-reddit-owen-williams-grafana-labs)

**11 月 13 日（周四）• 13:45–14:15 EST**

作为 CNCF 里第二老的项目，Prometheus 大概是你听说过的。不过在这场演讲里，Prometheus 项目维护者、Grafana Labs Principal Software Engineer Owen Williams 会从最开始讲起做一个介绍，然后深入解析最近发布或即将推出的令人兴奋的新特性。你会了解到使用 Prometheus 的许多机会，甚至可能被吸引去给项目做贡献。

**Tags**：[KubeCon](https://grafana.com/tags/kubecon?pg=grafana-labs-at-kubecon-opentelemetry-ebpf-instrumentation-prometheus-deep-dives-and-more) · [Events](https://grafana.com/tags/events?pg=grafana-labs-at-kubecon-opentelemetry-ebpf-instrumentation-prometheus-deep-dives-and-more)

> 💡 **译注**：**「OpenTelemetry eBPF Instrumentation（OBI）」这个名字里的"新近捐赠"值得解释，因为它标志着这个领域的一次重要归属变更**。**OBI 的前身是 Grafana 的 **Beyla**（**开源项目，用 eBPF 自动产生 metrics/traces，不需要改代码**）。**2025 年 Grafana 把它捐赠给了 OpenTelemetry 项目**，**于是它从"某家厂商的自动插桩工具"变成了"OTel 生态里的官方零代码方案"**。**这个变化的实际意义有三层**。**第一层是**中立性**：**之前采用 Beyla 的人会担心"这是 Grafana 的东西，会不会绑死"**——**捐赠之后，工具的中立性由 CNCF/OTel 治理保证，采用门槛显著降低**。**第二层是**与 SemConv 的对齐**：**作为 OTel 项目，OBI 产生的数据必须遵循 OTel 的语义约定，这意味着它产生的 span 和手动插桩产生的 span 可以**混在一起**——**你可以部分服务用 OBI、部分用手动 SDK，它们在同一条 trace 里能拼接起来**。**第三层是**eBPF 的独特价值**：**传统的零代码方案（比如 Java agent）依赖语言运行时，每种语言要一套；而 eBPF 在内核层抓 socket 与系统调用，**语言无关**。**这就是为什么这场演讲的前提条件听起来这么理想化——"集群里服务用不同语言写成、有数据库、不想改任何配置"**——**这正是 eBPF 的甜点区**。**但也要知道它的局限**：**eBPF 只能看到"跨进程边界"的东西（HTTP/gRPC 请求、数据库调用、网络连接），它**看不到应用内部的方法调用**。**所以它给你的是"服务间拓扑 + 每个调用的耗时"，但没有"这个耗时里哪一行代码慢"**——**要那个还得靠 profiles 或手动 span**。**这也解释了为什么同一场 KubeCon 里还有「用 OpenTelemetry 观测暗物质」这场**——**eBPF 看到的时间和应用自己 report 的时间对不上，那个 gap 就是"暗物质"**。

> 💡 **译注**：**「观测暗物质」这场演讲提的问题——客户端测到的耗时和服务器测到的耗时差很远——是分布式追踪里最经典、也最容易被误判的现象，值得给出具体的原因清单**。**一次跨服务的请求，从客户端视角看的耗时是**：**`网络去程 + 服务端排队 + 服务端处理 + 网络回程`**。**而服务端的 span 只测 `服务端处理`（**从收到请求头到写完响应**）。**所以两者的差值 = 网络往返 + 排队 + 可能的代理开销**。**这个差值正常应该在毫秒级，但如果它达到几百毫秒甚至秒级，可能的原因有**：**（1）**连接建立开销**——**如果客户端没有连接池，每次请求都要 TCP 握手 + TLS 握手，这在跨地域调用时可能是 100ms+**，**而服务端完全看不到这部分**；**（2）**反向代理/负载均衡的缓冲**——**某些代理会等整个响应收完再转发（buffering），这段等待在服务端 span 结束后才发生**；**（3）**DNS 解析**——**尤其在容器环境里，DNS 查询可能耗时几十毫秒，而且它是同步阻塞的**；**（4）**客户端侧的线程/协程调度延迟**——**请求已经返回了，但处理响应的线程被别的任务占着，这段延迟被算进了客户端测的耗时里**；**（5）**时钟不同步**——**如果客户端和服务端的时钟差了几百毫秒，你在 trace 里看到的 span 位置本身就是错的**（**这也呼应了 1857 篇里 Tempo 新增的 `spans_distance_in_future_seconds`**）。**这就是"暗物质"这个比喻的精妙之处**：**它不是说数据错了，而是说**trace 只覆盖了系统的一部分，剩下的部分虽然存在却没有被观测到**。**实操上的建议**：**遇到客户端/服务端耗时严重不一致时，先别改代码，先做两件事**——**（1）在客户端和服务端都打一次 `time.Now()` 并比较（**能立刻暴露时钟偏移**）；（2）用 eBPF 或 tcpdump 看实际的网络往返时间（**能区分"网络慢"和"服务慢"**）。**这两个检查花不了十分钟，但能省掉几小时的错误假设**。

---

## 总结

**关键结论**

- KubeCon + CloudNativeCon North America 2025 就在眼前——我们迫不及待想在那里见到你！
- 活动将于 11 月 10–13 日在佐治亚州亚特兰大举行，把开源爱好者聚集到 Cloud Native Computing Foundation 的旗舰会议
- Grafana Labs 是 KubeCon North America 2025 的自豪的银牌赞助商，包括 Observability Day 2025

**行文脉络**

- Grafana Labs 参与的 KubeCon session

*（本段由正文结构与核心要点自动整理。）*

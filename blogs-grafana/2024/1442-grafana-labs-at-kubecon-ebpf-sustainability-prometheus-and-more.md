# Grafana Labs 在 KubeCon：eBPF、可持续性、Prometheus 以及更多

> 原文标题：Grafana Labs at KubeCon: eBPF, sustainability, Prometheus, and more
> 原文链接：https://grafana.com/blog/grafana-labs-at-kubecon-ebpf-sustainability-prometheus-and-more/
> 发布日期：2024-03-16

---


## 核心要点

- Grafana Labs 是今年 KubeCon Europe 的自豪的银牌赞助商，包括 3 月 19 日的 Observability Day 2024
- 如果你打算参加，欢迎到 KubeCon 赞助商解决方案展示区的 L6 展位来见见团队、拿点周边
- 分布式追踪针对这个问题提供了两种不同的解决思路：通过父子关系做强关联，以及通过 links 做弱关联
- 资深开发者布道师 Imma Valls 的这场演讲从《星露谷物语》（Stardew Valley）汲取灵感，为你复兴与重振本地云原生社区 meetup 提供可落地的策略
- 像许多开发者一样，Grafana as a Service 团队曾经梦想着更频繁地部署到云端，好让功能和修复更快到达用户手中

## 导读

Grafana Labs 是今年 KubeCon Europe 的自豪的银牌赞助商，包括 3 月 19 日的 Observability Day 2024；如果你打算参加，欢迎到 KubeCon 赞助商解决方案展示区的 L6 展位来见见团队、拿点周边；分布式追踪针对这个问题提供了两种不同的解决思路：通过父子关系做强关联，以及通过 links 做弱关联。全文分 1 个小节展开。

---

Grafana Labs 又要去 KubeCon 了，我们想在那里见到你！

[KubeCon + CloudNativeCon Europe 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 将于 3 月 19 日（周二）到 3 月 22 日（周五）在巴黎凡尔赛门展览中心（Paris Expo Porte De Versailles）举行。这场大会是 CNCF 的旗舰活动，汇聚了来自世界各地的开源爱好者。Grafana Labs 是今年 KubeCon Europe 的[自豪的银牌赞助商](https://grafana.com/about/events/kubecon/2024/?pg=blog&plcmt=body-txt)，包括 3 月 19 日的 [Observability Day 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/observability-day/)。

如果你打算参加，欢迎到 KubeCon 赞助商解决方案展示区的 **L6 展位**来见见团队、拿点周边。你也可以[联系我们预约会议](https://go2.grafana.com/KubeConParisMeetingRequest2024.html?pg=blog&plcmt=body-txt)，与我们的专家交流，并继续往下读，了解我们参与的各个议程。

## Grafanistas 在 KubeCon：值得参加与学习的议程

以下演讲由 Grafana Labs 团队成员主讲或参与：

### [Curveballs：用 eBPF 给受管运行时应用插桩的收获](https://colocatedeventseu2024.sched.com/event/1YFiz/curveballs-learnings-from-instrumenting-managed-runtime-applications-with-ebpf-nikola-grcevski-mario-macias-grafana-labs)

**3 月 19 日（周二），15:50 - 16:15 CET**

现存的大量 eBPF 文档都聚焦于给 Linux 内核插桩，或者给那些拥有标准 ELF 符号表、自己管理内存的原生应用插桩。但是，用 eBPF 给那些「编译成原生代码、但由某种运行时托管」的应用插桩又该怎么做？例如，我们能对用 Go 或 Java 写的应用做 eBPF 插桩吗？

这场演讲由首席软件工程师 Nikola Grcevski 与资深软件工程师 Mario Macías 主讲，讨论给这样一类应用插桩的多种方法：它们的符号表非标准、没有静态符号表、会动态重新编译部分代码、有会移动对象的引用式内存管理器（GC），并且栈在 "uprobe" 与 "uretprobe" 之间可能增长或收缩。Nikola 与 Mario 会分享他们在用 eBPF 做应用插桩时遇到的各种收获与失败 —— 目标是给运行在受管运行时之上的原生编译应用插桩。

### [闪电演讲：破除关于云环境可持续性的迷思，构建更绿色的 CNCF 生态](https://kccnceu2024.sched.com/event/1YeLF/cl-lightning-talk-debunking-myths-about-environmental-sustainability-in-the-cloud-building-a-greener-cncf-landscape-niki-manoledaki-grafana-labs-kristina-devochko-tietoevry)

**3 月 19 日（周二），17:35 - 17:40 CET**

环境可持续性总体上是个日益重要的议题，在云原生与开源领域尤其如此。然而，随着关注度稳步上升，关于那些旨在促进云环境可持续性的举措究竟有多大实际影响，也出现了误解与质疑。

Grafana Labs 软件工程师、CNCF 环境可持续性负责人（Lead）Niki Manoledaki 与 CNCF TAG Environmental Sustainability 技术负责人 Kristina Devochko 将戴上「破除迷思」的帽子，回应并澄清其中一些误解。她们会给出客观、以证据为基础的理解，说明某些举措在云原生语境下对环境的真实影响。

### [解体的遥测：监控异步工作流的痛点](https://kccnceu2024.sched.com/event/1YeNV/disintegrated-telemetry-the-pains-of-monitoring-asynchronous-workflows-johannes-tax-grafana-labs)

**3 月 20 日（周三），16:30 - 17:05 CET**

异步工作流中涉及的不同组件通常通过消息或事件通信。给这类工作流插桩并观测，往往会产生碎裂的遥测碎片（metrics 与 traces），很难从中推断一条消息或事件的存活时间与影响范围。分布式追踪针对这个问题提供了两种不同的解决思路：通过父子关系做**强关联**，以及通过 links 做**弱关联**。

在这场演讲中，首席软件工程师 Johannes Tax 会说明这两种思路各自以何种方式存在缺陷，并给出帮助你为具体场景挑选「最不坏」方案的洞见。最后，为了给大家一点希望，Johannes 会概述这一领域的标准化进展，包括 W3C 针对消息协议传播上下文的草案，以及由他领导的 OpenTelemetry messaging 工作组制定的消息语义约定。

### [重建你的云原生社区：来自《星露谷物语》的经验](https://kccnceu2024.sched.com/event/1YePR/rebuilding-your-cloud-native-community-lessons-learned-from-stardew-valley-imma-valls-grafana-labs?iframe=no)

**3 月 21 日（周四），17:25 - 18:00 CET**

新冠疫情之后，许多云原生社区都在努力重回往日状态。资深开发者布道师 Imma Valls 的这场演讲从《星露谷物语》（Stardew Valley）汲取灵感，为你复兴与重振本地云原生社区 meetup 提供可落地的策略。

就像重建一座农场，重振社区需要细致的规划、投入，以及一点点游戏化。Imma 会讨论巴塞罗那社区成功回归所用的策略，例如如何同时吸引老组织者与新组织者、如何找到吸引人的话题与活动、如何搞定场地与赞助、如何邀请演讲者，以及如何建立固定的 meetup 节奏。

### [来自维护者的 Prometheus 更新](https://kccnceu2024.sched.com/event/1Yhhz/prometheus-update-from-the-maintainers-bryan-boreham-grafana-labs-simon-pasquier-red-hat)

**3 月 21 日（周四），17:25 - 18:00 CET**

杰出工程师（Distinguished Engineer）Bryan Boreham 与 Red Hat 首席软件工程师 Simon Pasquier 将主讲这场关于 [Prometheus](https://grafana.com/oss/prometheus/?pg=grafana-labs-at-kubecon-ebpf-sustainability-prometheus-and-more&plcmt=in-text) 的演讲 —— 它是一个开源系统监控系统，也是 CNCF 毕业（Graduated）项目。Prometheus 受益于丰富的生态，包括 Alertmanager、多语言客户端库、用于在 Kubernetes 上安装的 Prometheus Operator，以及数十个提供原始数据的 Exporter。

### [Contribfest：用 Kubernetes Operator 动手实践 Prometheus 指标采集的扩展](https://kccnceu2024.sched.com/event/1YkTo/contribfest-hands-on-scaling-of-prometheus-metric-collection-with-kubernetes-operators-bartlomiej-plotka-google-arthur-silva-sens-coralogix-mahmoud-amin-google-jesus-vazquez-grafana-labs)

**3 月 22 日（周五），14:00 - 15:30 CET**

如今，许多云厂商已把 PromQL 与 Prometheus 数据模型纳入其 SaaS 集中式监控产品。同时也存在许多成熟的 OSS 项目，让任何人都能搭起一个集中式可观测性平台。正因如此，Prometheus agent 这个用例出现了 —— 它专注于健壮高效的配置、抓取，并把指标从集群内部转发到你选择的远端存储。

这场解决问题的实操环节将由资深软件工程师 Jesus Vazquez，以及来自 Google 的 Bartłomiej Płotka、Mahmoud Amin，和来自 Coralogix 的 Arthur Silva Sens 共同主持。

### [自信地部署：一个百人开发团队部署实践的经验教训](https://kccnceu2024.sched.com/event/1YeSY/deploying-with-confidence-lessons-learned-navigating-deployments-of-a-100-strong-development-team-stephanie-hingtgen-michael-mandrus-grafana-labs)

**3 月 22 日（周五），16:00 - 16:35 CET**

像许多开发者一样，Grafana as a Service 团队曾经梦想着更频繁地部署到云端，好让功能和修复更快到达用户手中。然而，在诸如新功能或重构这类重大代码变更期间保持发布稳定性，被证明是很有挑战性的。

来听资深软件工程师 II Stephanie Hingtgen 与资深软件工程师 Michael Mandrus 讲述他们历时两年的历程：在 100 多位工程师持续向代码库贡献的同时，改造部署流程以提高发布频率而不牺牲稳定性。了解他们如何让发布更安全、如何培育云优先（cloud-first）的心态、如何为无缝且高性价比的功能发布建立健壮的监控，以及他们一路上从错误中学到的东西。

如果你曾在大规模应用开发的战壕里待过，这是一次听取我们如何向庞大的 Grafana Cloud 用户群交付软件的机会，学习安全地向用户推出功能的最佳实践，并让你有信心自行实现稳定的每日部署。

下图是本次 KubeCon 上 Grafana Labs 相关议程的时间分布：

```
 KubeCon + CloudNativeCon Europe 2024（巴黎）｜展位 L6
 ─────────────────────────────────────────────────────────────────
 3/19 周二   Observability Day 2024（同场活动）
             15:50  eBPF 给受管运行时应用插桩            （Nikola + Mario）
             17:35  闪电演讲：破云可持续性迷思            （Niki + Kristina）
 ─────────────────────────────────────────────────────────────────
 3/20 周三   16:30  解体的遥测：异步工作流监控之痛        （Johannes Tax）
 ─────────────────────────────────────────────────────────────────
 3/21 周四   17:25  重建云原生社区：星露谷物语启示        （Imma Valls）
             17:25  Prometheus update from maintainers  （Bryan + Simon）
 ─────────────────────────────────────────────────────────────────
 3/22 周五   14:00  Contribfest：Operator 扩展采集        （Jesus + 3 位外部）
             16:00  自信地部署：百人团队部署经验           （Stephanie + Michael）
 ─────────────────────────────────────────────────────────────────
```

注意周四 17:25 有两个议程同时开始，需要取舍。

> 💡 **译注**：几个术语。**uprobe / uretprobe** 是 eBPF 的用户态探针：uprobe 在函数入口插桩，uretprobe 在函数返回时触发，二者成对使用才能测出「函数执行了多久」—— 但受管运行时的栈在两者之间可能变化，这正是这场演讲要讨论的难点之一。**Prometheus agent** 是 Prometheus 的一种运行模式，只做抓取与 remote write、不做本地查询与告警评估，因此资源开销更小，适合「边缘采集 → 中心存储」的架构。**Contribfest** 是 KubeCon 的协作式动手环节，参与者直接给项目提 PR，而不是单纯听讲。另外，**强弱关联**是分布式追踪里监控异步链路的两种经典做法：父子关系会让一个 trace 无限膨胀且语义失真，links 则保留「相关但非父子」的关系 —— Johannes 的结论不是二选一有多好，而是要在两者之间挑「最不坏」的那个。

*想找更多与 Grafana Labs 互动的方式？看看我们的[活动页面](https://grafana.com/about/events/?pg=blog&plcmt=body-txt)，了解即将到来的线下与线上活动。*

---

## 总结

**关键结论**

- Grafana Labs 是今年 KubeCon Europe 的自豪的银牌赞助商，包括 3 月 19 日的 Observability Day 2024
- 如果你打算参加，欢迎到 KubeCon 赞助商解决方案展示区的 L6 展位来见见团队、拿点周边
- 分布式追踪针对这个问题提供了两种不同的解决思路：通过父子关系做强关联，以及通过 links 做弱关联

**行文脉络**

- Grafanistas 在 KubeCon：值得参加与学习的议程

*（本段由正文结构与核心要点自动整理。）*

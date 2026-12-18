# SIG Instrumentation 聚焦访谈：为 Kubernetes 打造可观测性的横向 SIG

> 原文标题：Spotlight on SIG Instrumentation
> 原文链接：https://kubernetes.io/blog/2023/02/03/sig-instrumentation-spotlight-2023/
> 发布日期：2023-02-03
> 原文作者：Imran Noor Mohamed (Delivery Hero)

---

## 核心要点

- SIG Instrumentation 是典型的**横向 SIG**：metrics、logs、tracing 三套框架各有专属代码目录，但改动几乎要触达每一个 Kubernetes 代码库，因此必须与其他 SIG 协作推进。
- 最重要的 in-tree 项目是 metrics、tracing、structured logging；最重要的 out-of-tree 项目是 kube-state-metrics（KSM）与 metrics-server，两者都急缺 maintainer。
- 1.26 周期交出三件事：为**主代码库中的每一个指标**自动生成文档（靠静态分析流水线）、feature metrics（可从指标反查集群启用了哪些特性）、`component-sli` 端点（便于给控制平面组件建可用性 SLO）。
- API server 与 kubelet 的 tracing KEP 在 1.26 都**没有毕业**；下一步目标是 tracing 贯穿整个 Kubernetes 栈，并用 exemplar 承载指标。
- 历史上的核心痛点是「没有地方放代码 + 没有机制审计随手新增的指标」，如今已有专属目录、审计机制与指标稳定性保证。
- 参与门槛很低：双周 triage 会议不录像，SRE 与不写代码的人也能从使用、测试、提反馈切入。

## 导读

可观测性的本质是「在对的时间，把对的数据交给对的消费者」，而 Kubernetes 有 API server、scheduler、kubelet、kube-controller-manager 一堆组件，谁来保证它们用同一套方式暴露指标、日志与链路？答案就是 SIG Instrumentation。这篇访谈是该 SIG 的一次全景自述：两位主席 Han Kang 与 Elana Hashman 讲了 SIG 如何组织、子项目怎么分工、1.26 交付了什么、还欠什么，以及一个不写代码的人怎样参与进来。读完你会清楚地知道「想给 Kubernetes 加指标 / 加 tracing 该找谁」，以及为什么这个 SIG 的很多项目必须活在 kubernetes/kubernetes 仓库之外。文中还点出了一个正在成形的方向：指标不再只是数字，还要通过 exemplar 直连到具体那一次请求的链路。

---

可观测性的本质是：在对的时间，把对的数据交给对的消费者（人或一段软件），让它做出对的决策。放到 Kubernetes 的语境里，就是必须为所有 Kubernetes 组件建立一套集群可观测性的最佳实践。

SIG Instrumentation 解决的正是这件事：它提供最佳实践与工具，其他所有 SIG 都用这套东西给 Kubernetes 组件（如 *API server*、*scheduler*、*kubelet* 与 *kube-controller-manager*）做埋点。

本次 SIG Instrumentation 聚焦访谈中，SIG ContribEx-Comms 技术负责人 [Imran Noor Mohamed](https://www.linkedin.com/in/imrannoormohamed/) 与 SIG Instrumentation 的两位主席 [Elana Hashman](https://twitter.com/ehashdn) 和 [Han Kang](https://www.linkedin.com/in/hankang) 聊了这个 SIG 如何组织、当前有哪些挑战，以及任何人都可以怎样参与和贡献。

## 关于 SIG Instrumentation

**Imran (INM)**：你好，感谢给我这个机会，让我更深入了解 SIG Instrumentation。能否先介绍一下你自己、你的角色，以及你是怎样参与到 SIG Instrumentation 的？

**Han (HK)**：我在 2018 年进入 SIG Instrumentation，2020 年成为主席。我最初参与进来，是因为上游 metrics 上的一系列 issue 最终以很糟糕的方式影响到了 GKE。于是我们发起了一项计划，把 metrics 稳定下来，并让 metrics 成为一个正式的 API。

**Elana (EH)**：我也是 2018 年加入 SIG Instrumentation，和 Han 同时成为主席。当时我在裸金属 Kubernetes 集群上做站点可靠性工程师（SRE），正在搭建我们的可观测性栈。我遇到了一些 label join 问题：Kubernetes 的指标与 kube-state-metrics（[KSM](https://github.com/kubernetes/kube-state-metrics)）对不上，于是开始参加 SIG 会议来推动改进。我帮忙测试了 kube-state-metrics 的性能优化，最终共同编写了一份 KEP，在 1.14 版本里重构 metrics 以提升易用性。

**Imran (INM)**：有意思！这是否意味着 SIG Instrumentation 涉及大量「管道工作」（plumbing）？

**Han (HK)**：我不会说它涉及大量管道工作，但它确实几乎触及了每一个代码库。我们为自己的 metrics、logs 和 tracing 框架都设了专属目录，主要就在这些目录里工作。为了把改动推出去，我们必须与其他 SIG 交互，这让我们更像是横向（horizontal）SIG。

> 💡 **译注**：为什么这里要强调「横向」？因为 Kubernetes 的 SIG 大多按领域竖直划分（网络、存储、调度），而 metrics / logs / tracing 是横切关注点——API server 的指标、kubelet 的日志、调度器的链路，代码分散在各组件里，框架却必须统一。这意味着 SIG Instrumentation 自己写框架，但要推动别人改代码，交付节奏天然受制于其他 SIG 的版本窗口，这也是后文反复提到「需要在各组件之间协调」的原因。

**Imran (INM)**：说到与其他 SIG 的交互和协调，能否描述一下这个 SIG 是如何组织的？

**Elana (EH)**：SIG Instrumentation 有两位主席，Han 和我，还有两位技术负责人 David Ashpole 和 Damien Grisonnet。我们共同作为 SIG 的 leads 来组织会议、分类处理 issue 与 PR、评审并批准 KEP、为每个版本做规划、在 KubeCon 和社区会议上演讲，以及撰写年度报告。SIG 内部还有许多重要的子项目，每个都由各自的 subproject owner 负责。例如，Marek Siarkowicz 是 [metrics-server](https://github.com/kubernetes-sigs/metrics-server) 的 subproject owner。

因为我们是横向 SIG，有些项目范围很宽，需要一组专门的贡献者来协调。例如，为了引导 Kubernetes 迁移到结构化日志，我们成立了 [Structured Logging](https://github.com/kubernetes/community/blob/master/wg-structured-logging/README.md) 工作组（WG），由 Marek 和 Patrick Ohly 组织。这个 WG 不拥有任何代码，但会帮助 *kubelet*、*scheduler* 等各类组件把代码迁移到结构化日志。

**Imran (INM)**：仅把 [charter](https://github.com/kubernetes/community/blob/master/sig-instrumentation/charter.md) 走一遍就能看出 SIG Instrumentation 有很多子项目。能否挑几个重要的讲讲？

**Han (HK)**：我们有很多不同的子项目，而且非常需要有人来帮忙照看它们。最重要的 in-tree 项目（也就是 kubernetes/kubernetes 仓库内的项目）是 metrics、tracing 和 structured logging。最重要的 out-of-tree 项目是 (a) KSM（kube-state-metrics）和 (b) metrics-server。

**Elana (EH)**：同感，我们非常希望能为 kube-state-metrics 和 metrics-server 引入更多 maintainer。WG Structured Logging 的朋友们也在找贡献者。其他子项目包括 klog、prometheus-adapter，以及我们刚启动的一个新子项目 [usage-metrics-collector](https://github.com/kubernetes-sigs/usage-metrics-collector)，用于采集高保真、可扩展的利用率指标。它们都在招募新贡献者！

> 💡 **译注**：为什么 KSM 和 metrics-server 会同时存在、且都被列为「最重要的 out-of-tree 项目」？因为两者回答的是不同问题。kube-state-metrics 把 API 对象（Deployment、Pod、Node……）的**期望状态**翻译成指标，回答「我声明了多少副本、它们处于什么阶段」；metrics-server 则从 kubelet 拉取 **CPU / 内存实际用量**，回答「它们到底吃了多少资源」，是 `kubectl top` 与 HPA 的数据来源。前者关心「对象对不对」，后者关心「用量是多少」，谁也替代不了谁——这也解释了为什么两者都需要独立维护者。

## 当前状态与持续挑战

**Imran (INM)**：在 1.26 版本中，我们可以看到流水线里有相当数量的 metrics、logs 和 tracing [KEP](https://www.k8s.dev/resources/keps/)。你愿意指出上一个版本（也许还有 alpha 与 stable 的里程碑候选）里重要的事情吗？

**Han (HK)**：我们现在可以为主 Kubernetes 代码库中的**每一个**指标生成[文档](https://kubernetes.io/docs/reference/instrumentation/metrics/)了！我们有一套相当精巧的静态分析流水线来实现这个能力。我们还新增了 feature metrics，这样你可以通过查看指标来判断集群在某个时刻启用了哪些特性。最后，我们新增了一个 `component-sli` 端点，它应该能让人很容易地为 *control-plane* 组件创建可用性 SLO。

**Elana (EH)**：我们还在推进 *API server* 与 *kubelet* 的 tracing KEP，不过两者都没能在 1.26 毕业。我还对 Han 在 WG Reliability 中做的工作感到兴奋：扩展并改进我们的 metrics 稳定性框架。

**Imran (INM)**：你认为 SIG Instrumentation 处理了哪些 Kubernetes 特有的挑战？未来有哪些工作来解决它们？

**Han (HK)**：SIG Instrumentation 过去因为是一个横向 SIG 而吃了点亏。我们没有明显的地方放自己的代码，也没有好的机制去审计人们随手添加的指标。这些年我们把这些修好了，现在有专门的代码位置，以及一套可靠的机制来审计新指标。我们现在还为指标提供稳定性保证。我们希望 tracing 能贯穿整个 Kubernetes 栈的上下游，并通过 exemplar 提供指标支持。

**Elana (EH)**：我觉得 SIG Instrumentation 是个很有意思的 SIG，因为它提供的是与其他 SIG 不同类型的参与机会。你不需要是软件开发者才能为我们做贡献！我们所有组件和子项目都聚焦于更好地理解 Kubernetes 及其在生产环境中的性能表现，这让我这个当时少见的以 SRE 身份担任 SIG 主席的人得以参与进来。我喜欢我们为新人提供了通过使用、测试和反馈来贡献的机会，门槛更低。因为这些项目很多在 out-of-tree，我认为我们的挑战之一是搞清楚哪些属于 core Kubernetes SIG 的 instrumentation 子项目范围、哪些还缺，然后去补齐。

## 社区与贡献

**Imran (INM)**：Kubernetes 看重社区胜过产品。对想参与 SIG Instrumentation 工作的人有什么建议？应该从哪里开始（SIG 内对新人友好的领域）？

**Han (HK) 与 Elana (EH)**：来参加我们每两周一次的 triage [会议](https://github.com/kubernetes/community/tree/master/sig-instrumentation#meetings)！会议不录像，是提问和了解我们正在进行的工作的好地方。我们努力做一个友好的社区，也是最容易上手的 SIG 之一。你可以看看我们最近的 KubeCon NA 2022 [SIG Instrumentation Deep Dive](https://youtu.be/JIzrlWtAA8Y)，进一步了解我们的工作。我们也邀请你加入我们的 Slack 频道 `#sig-instrumentation`，欢迎直接联系我们的任何 SIG lead 或 subproject owner。

非常感谢你们抽时间分享 SIG Instrumentation 的运作方式！

---

## 总结

- **它是横切而非独立的 SIG**：SIG Instrumentation 拥有 metrics / logs / tracing 框架的代码，但效果取决于各组件团队是否采用，所以「协调」本身是它最主要的工作方式。
- **指标正在从「数字」变成「有契约的 API」**：指标稳定性保证、自动生成的全量指标文档、用于审计新指标的静态分析流水线，这三件事合起来把「随手加个指标」变成了有评审、有文档、有兼容性承诺的工程流程。
- **1.26 的可用收益很具体**：`/metrics` 有据可查、`component-sli` 能直接支撑控制平面可用性 SLO、feature metrics 让「这个集群到底开了哪些特性」变成可查询的事实。
- **tracing 是下一阶段的主战场**：API server 与 kubelet 的 KEP 均未在 1.26 毕业，说明这条链路的埋点、采样与开销评估仍在收敛；配合 exemplar，目标是让「某个慢指标」能一跳跳到「具体那一次请求」。
- **参与方式不只有写代码**：读 KEP、测子项目、报告 label join 之类对不上的问题，都是官方明确欢迎的贡献；triage 会议不录像这一点值得注意——想要上下文就必须到场。


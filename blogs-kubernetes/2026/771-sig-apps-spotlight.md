# SIG Apps 聚焦：从 Deployment 到 Agent Sandbox，工作负载 API 如何演进

> 原文标题：Spotlight on SIG Apps
> 原文链接：https://kubernetes.io/blog/2026/09/22/sig-apps-spotlight/
> 发布日期：2026-09-22
> 原文作者：Natalie Fisher (VMware by Broadcom)

---

## 核心要点

- SIG Apps 掌管用户日常真正接触的那一层：Deployment、ReplicaSet、StatefulSet、DaemonSet、Job、CronJob 这些把工作负载声明变成自愈 Pod 的控制器。
- 当前维护者的注意力已从「让批处理跑顺」转回 serving 类工作负载（DaemonSet、StatefulSet），重点是滚动更新与扩缩容的性能和高密度场景。
- 节点生命周期问题在 SIG Apps、SIG Node、SIG Autoscaling 反复出现，因此三方不再各自打补丁，而是成立专门的 [Node Lifecycle Working Group](https://github.com/kubernetes/community/blob/main/wg-node-lifecycle/README.md)。
- AI 场景的容错靠编排层新 API 承接：[JobSet](https://github.com/kubernetes-sigs/jobset/)（分布式训练）与 [LeaderWorkerSet](https://github.com/kubernetes-sigs/lws/)（分片 LLM 推理）引入「全有或全无」的组级重启语义，从最后一个干净 checkpoint 续跑。
- 最难的技术权衡不是做不出「更正确」的改动，而是这种改动会打断依赖旧行为十年的工具链和上层控制器，所以新行为一律 opt-in、新范式优先做成 CRD。
- KEP-4443 目标 Kubernetes 1.38：给每条 `PodFailurePolicyRule` 加一个可选 `Name`，让它被追加进 `JobFailed` 的 condition reason，JobSet 之类的上层工具才能区分是哪条规则触发的失败。

## 导读

这是一篇 SIG Apps 的维护者访谈，受访者是三位联席主席中的两位：Google 的 Janet Kuo 与 Defense Unicorns 的 Maciej Szulik。文章没有罗列 API 细节，而是围绕三个问题展开：工作负载 API 的重心正在往哪里移、节点故障这类跨 SIG 问题该怎么收敛、以及在一个被数百万工作负载依赖的 API 上做改动要付出什么代价。读完之后你会明白 SIG Apps 为什么偏好 opt-in 特性与 CRD，也能看清 Agent Sandbox、JobSet、LWS 这条「新范式先长在核心之外」的路线。

---

随着 Kubernetes 的普及，讨论的重心已经从「怎么把容器跑起来」转向「怎么管理越来越复杂的应用生命周期」。现代平台要同时支撑无状态 Web 服务、有状态数据库、批处理、AI 工作负载和平台自身服务，还要在升级、扩缩容事件和基础设施故障中保持可靠。

每一个 Kubernetes 用户都在依赖 SIG Apps，无论他是否意识到这一点。Deployment、StatefulSet、DaemonSet、Job 和 CronJob 构成了应用在整个 Kubernetes 生态中被部署、更新、扩缩和运维的基础。

SIG Apps 关注的是提升工作负载韧性、改进应用生命周期管理，以及解决应用遇到节点故障、滚动更新中断和日益复杂的基础设施环境时冒出来的运维难题。

在这次聚焦中，我们与 SIG Apps 三位主席中的两位——[**Janet Kuo**](https://github.com/janetkuo) 和 [**Maciej Szulik**](https://github.com/soltysh)——坐下来聊了聊 Kubernetes 工作负载管理的演进、在应用可靠性与运维简洁性之间取舍的难点，以及应用生命周期管理在 Kubernetes 最有影响力的 Special Interest Group 之一里将走向何处。

## 认识 SIG Apps

**Natalie Fisher：能否介绍一下你自己、你的角色，以及你是怎么进入 SIG Apps 的？**

Janet Kuo：我是 Google 的高级主任软件工程师（Senior Staff Software Engineer），从 2015 年起就是 Kubernetes maintainer，加入社区时我们正在冲刺 1.0 发布。早期我的重点是构建核心 Workloads API，具体是开发 Deployment、ReplicaSet、StatefulSet、DaemonSet 这些控制器，定义它们的滚动更新行为，并把它们从最初的设计一路推到 GA。这段亲自动手的工作就是我进入 SIG Apps 的入口。

从那以后，我在 Kubernetes 的技术侧和社区侧都保持深度参与。自 2019 年起，我一直以 Co-Chair 和 Tech Lead 的身份领导 SIG Apps。目前除了维护 workloads API，我还在推动 [Agent Sandbox](https://github.com/kubernetes-sigs/agent-sandbox) 这样的新子项目，确保 Kubernetes 为下一代的 agentic 与 AI 工作负载做好准备。

Maciej Szulik：我从[2014 年](https://github.com/kubernetes/kubernetes/pull/3065)就开始给 Kubernetes 做贡献了。此后我在项目的多个领域工作过：控制器、kubectl、apimachinery，这些经历最终让我成为 SIG Apps 的 Chairs 和 Tech Leads 之一。我目前的重点是 SIG Apps 旗下工作负载控制器的可靠性，以及作为 SIG CLI Tech Lead 负责的 kubectl 稳定性与易用性。作为 Steering Committee 成员，我也关心社区整体的健康与成长。在 Kubernetes 之外，我是 Defense Unicorns 的 Staff Platform Engineer，在那里通过一个叫 [zarf](https://zarf.dev/) 的项目帮助 Kubernetes 变得更「airgap 原生」。

## 问题与解法

SIG Apps 负责的是决定应用如何在 Kubernetes 上运行的核心工作负载 API。从 Deployment、StatefulSet 到 Job、CronJob，这些控制器决定了工作负载如何被创建、更新、扩缩，以及出问题时如何恢复。

随着 Kubernetes 扩展到支撑越来越多样的工作负载——包括 AI、批处理和大规模分布式应用——SIG Apps 在持续演进这些 API，同时权衡可靠性、向后兼容和运维简洁性。

**NF：对可能不太熟悉的读者，SIG Apps 是什么，它在更大的 Kubernetes 生态中扮演什么角色？**

MS：SIG Apps 是负责 workloads API 的 Kubernetes Special Interest Group。CronJob 和 Job 帮助运行批处理工作负载，而 DaemonSet、Deployment、ReplicaSet 和 StatefulSet 服务其余的大多数应用。更宽泛地说，SIG Apps 拥有的是大多数开发者日常真正接触的那一层：把工作负载声明变成正在运行、能自愈的 Pod 的控制器。Deployment 怎么滚动、Job 怎么重试、DaemonSet 怎么在每个节点放一个 Pod，都是这个组在决定。

JK：补充 Maciej 说的，随着行业转向，我们看到了运行复杂、非传统工作负载的巨大需求，比如分布式 AI 训练、批计算和动态 agent 环境。我们的角色在扩张：我们不只是维护经典 workloads API，还在主动演进它，并建立新的模式（比如 [Agent Sandbox](https://github.com/kubernetes-sigs/agent-sandbox)），以确保 Kubernetes 仍是下一代工作负载——例如 AI——的最佳平台。

**NF：看 SIG Apps 拥有的工作负载 API（Deployment、StatefulSet、DaemonSet、Job、CronJob），维护者和贡献者最关注哪些方向？**

MS：在很长一段时间里我们把精力放在让批处理工作负载在 Kubernetes 上跑顺，之后我们把注意力转向确保 serving 类工作负载（DaemonSet、StatefulSet 等）不被落下。这意味着要提升滚动更新和扩缩容行为的性能与高密度表现，同时清理用户报告问题的积压，优先处理用户群里支持度最高的那些。

## 当前重点

随着 Kubernetes 工作负载的规模和复杂度增长，工作负载控制器面临的挑战也在演变。我们问了两位主席：贡献者今天的精力投在哪里，他们认为哪些韧性问题优先级最高。

**NF：在你们看来，SIG Apps 今天试图解决的最重要的工作负载韧性问题是什么？**

MS：节点生命周期相关的难题在 SIG Apps、SIG Node 和 SIG Autoscaling 的讨论里反复出现。DaemonSet 和 Job 只是痛点最显眼的地方，因为它们与节点状态的绑定最直接。与其在单个 SIG 内部零散地解决，我们决定成立专门的 [Node Lifecycle Working Group](https://github.com/kubernetes/community/blob/main/wg-node-lifecycle/README.md) 来认真处理这件事，希望能落出长期方案而不是一次性补丁。

JK：从 AI 的角度看，韧性至关重要。当你运行一个横跨数百张 GPU 的大规模分布式 LLM 训练任务时，单个节点故障就可能让整条流水线停摆。同样，如果负责日志采集或 GPU 监控 agent 的 DaemonSet 卡在一个坏节点上，影响的是整个集群的健康。

除了 Node Lifecycle WG 处理基础设施层面的降级之外，SIG Apps 还在编排层通过子项目来应对：[JobSet](https://github.com/kubernetes-sigs/jobset/)（面向分布式训练）和 [LeaderWorkerSet（LWS）](https://github.com/kubernetes-sigs/lws/)（面向分片 LLM 推理）。这些 API 引入了「全有或全无」式的失败处理：单个 Pod 或 job 失败就触发协同的组级重启，从最后一个干净 checkpoint 继续，而不是让卡住的工作负载停留在不一致的状态里。

> 💡 **译注**：「组级重启」不是把整个训练任务从头再来。分布式训练与分片推理的进度都落在 checkpoint 上，JobSet/LWS 的价值在于把「哪个 Pod 挂了」翻译成「这组需要一起重启」，并保证重启后所有 worker 从同一个 checkpoint 版本恢复。如果各 worker 各自重启、各自读不同版本的 checkpoint，就会出现 rank 之间参数不一致的静默错误——这比直接崩掉更难排查。

## 实际影响

SIG Apps 里发生的事情远不止控制器实现和 API 设计。我们想知道，对生产环境里运行 Kubernetes 集群的平台团队来说，这些改进到底意味着什么。

**NF：对生产环境运行 Kubernetes 的平台团队来说，如果当前讨论中的节点生命周期与工作负载韧性工作成功落地，他们会感受到哪些实际改进？**

MS：我基本是从旁边观察，真正在 [Node Lifecycle Working Group](https://github.com/kubernetes/community/blob/main/wg-node-lifecycle/README.md) 里的人会给你更准确的答案。但在我看来，我希望他们的工作能变成更少的凌晨三点告警——那种查下去发现是「节点 X 不稳定导致某个 DaemonSet 滚动更新卡住，只好手动 cordon/删除/重启把它解开」的告警。

JK：同意 Maciej 说的，除了减少人工干预，平台团队还会看到更好的资源可预测性和成本效率。举例来说，在 GPU 空闲时间极其昂贵的 AI 工作负载里，Kubernetes 自动检测到降级节点、在任务崩溃之前重新调度训练协调者或 agent，意味着更少的算力浪费和更稳定的任务执行。

## 挑战与权衡

演进数百万工作负载所依赖的 API，需要谨慎的工程实现，以及更谨慎的决策。我们问了两位主席：在给 Kubernetes 核心工作负载控制器引入改动时，他们会权衡哪些技术和运维上的取舍。

**NF：在演进核心工作负载控制器时，SIG Apps 遇到的最难的技术或运维权衡有哪些？**

MS：说实话，有几个矛盾反复出现：控制器应该在多激进的程度下放弃卡住的 Pod，以及它究竟需要哪些信号才能做出正确判断。同时我们始终要考虑向后兼容。Deployment、DaemonSet、Job 的行为已经被 Kubernetes 用户、工具链、自动化系统和上层控制器依赖了十年，所以即使是明显「更正确」的改动，也可能无意中破坏别人基于旧行为构建的自动化。

JK：我们最难的权衡之一，是克制住做「优雅」设计改动、破坏向后兼容的冲动。我们得设计 opt-in 特性，让用户能采纳新行为，而不被强加给存量工作负载。当我们需要支撑全新的范式时，宁可先以 CRD 的形式引入，也不把核心 API 撑肿，Agent Sandbox、JobSet 和 LWS 都是这么做的。

## 展望未来

SIG Apps 的大量工作集中在维持现有工作负载 API 的稳定性，但这个组也在通过新的增强提案塑造 Kubernetes 的未来。最后我们问了一个最近重新回到活跃开发的提案，以及它对工作负载管理未来意味着什么。

**NF：SIG 最近讨论重启 KEP-4443，目标版本是 Kubernetes 1.38。这个提案想解决什么机会或挑战，为什么是现在重新捡起来？**

[KEP-4443](https://www.kubernetes.dev/resources/keps/4443/) 处理的是 Job API 里一个虽小但真实的缺口：[PodFailurePolicy](https://kubernetes.io/docs/concepts/workloads/controllers/job/#pod-failure-policy) 可以配置成给 `JobFailed` condition 加一个原因，但针对不同容器退出码的不同 pod 失败策略规则，产生的都是同一个通用原因。提案很简单：给每条 `PodFailurePolicyRule` 加一个可选的 `Name` 字段，它会被追加到 `JobFailed` 的 condition reason 上，这样 JobSet 之类的上层工具终于能根据是哪条规则触发失败而做出不同反应。

至于时机，答案和开源界一贯的答案一样简单：原来推动这件事的贡献者离开了，现在有人有兴趣接手，所以我们把目标定在下一个版本。

## 参与进来

**NF：对于有兴趣给 SIG Apps 做贡献的人，特别是那些还不是 Kubernetes maintainer 的人，你建议从哪里开始？**

MS：最好的起点是 [#sig-apps](https://www.kubernetes.dev/community/community-groups/sigs/apps/) Slack 频道和我们定期的 [SIG Apps 会议](https://github.com/kubernetes/community/blob/main/sig-apps/README.md#meetings)。我们都是从那里开始的；如果觉得有点吓人，或者一时没人回复，那完全正常——大家都很忙，这不是针对你。

JK：除了 Maciej 说的，我建议看看我们较新的子项目和倡议。给 Deployment 或 StatefulSet 这类稳定 API 做贡献可能会让人发怵，因为向后兼容把改动门槛抬得很高，低垂的果子也少得多。

如果你是社区新人，[Agent Sandbox](https://github.com/kubernetes-sigs/agent-sandbox) 这类项目是极好的入口。它们在活跃演进，维护者群体友好，并且有大量绿地开发机会，你能很快做出明显的影响。

## 小结

自项目最早的时期起，SIG Apps 就塑造着 Kubernetes 应用的部署与运维方式。用户经常在不假思索地使用 Deployment、StatefulSet、Job 和 DaemonSet，而 SIG Apps 里的工作持续影响着整个 Kubernetes 生态中工作负载的可靠性与可扩展性。

从改进工作负载韧性和节点生命周期行为，到为 AI 与分布式计算启用新模式，这个 SIG 在演进 Kubernetes 的同时，始终坚守项目的一条核心原则：保住用户所依赖的稳定性与向后兼容。无论你感兴趣的是核心工作负载 API、Agent Sandbox 这类新兴项目，还是想改善各地 Kubernetes 用户的运维体验，SIG Apps 都有很多参与机会。

---

## 总结

- **谁在维护**：SIG Apps 的三位主席中，Janet Kuo（Google）负责 workloads API 并推动 Agent Sandbox，Maciej Szulik（Defense Unicorns）负责控制器可靠性与 kubectl，两人都同时担任 Tech Lead。
- **重心转移**：批处理（Job/CronJob）打磨告一段落后，注意力回到 DaemonSet、StatefulSet 这类 serving 工作负载，重点是滚动更新与扩缩容的性能。
- **节点故障要跨 SIG 解决**：这类问题在三个 SIG 反复出现，最终收敛到 Node Lifecycle Working Group，目标是一次性拿出长期方案而非逐点补丁。
- **新范式先放核心之外**：AI 训练与分片推理分别由 JobSet、LWS 承接，agentic 场景由 Agent Sandbox 承接；核心 API 只收 opt-in 特性，不做破坏性「优雅」重构。
- **一个即将落地的小改动**：KEP-4443 给 `PodFailurePolicyRule` 加 `Name` 字段并写进 `JobFailed` 原因，目标 1.38，动机是上层工具需要区分「哪条规则导致失败」。
- **想参与就从 Slack 和例会开始**：新项目（Agent Sandbox 等）比稳定 API 更容易切入，后者受向后兼容约束，改动门槛高。

# 宣布成立 Workload Conformance 工作组

> 原文标题：Announcing the Workload Conformance Working Group
> 原文链接：https://kubernetes.io/blog/2026/10/27/announcing-workload-conformance-wg/
> 发布日期：2026-10-27
> 原文作者：Nabarun Pal (Broadcom)，代表 WG Workload Conformance

---

## 核心要点

- Kubernetes 社区成立新的 **Workload Conformance Working Group**，为「工作负载在 Kubernetes 上运行时表现如何」编写一份共享标准，让集群运维者与应用程序维护者有同一个起点。
- 现有的一致性体系存在空白：Certified Kubernetes 测的是集群，Kubernetes AI Conformance 测的是集群能否跑 AI/ML 负载，而**工作负载本身没有任何同类标准**，所以每次例行维护或升级前仍需人工逐个应用评估。
- 首批三项交付物写进了 [charter](https://github.com/kubernetes/community/blob/main/wg-workload-conformance/charter.md)：按 Kubernetes 小版本给出的工作负载行为规范、验证每条要求的测试方法、以及实现这些测试的上游一致性工具。
- 范围涵盖安全、中断韧性、资源使用、网络、存储、API 用法与可观测性，但具体条目和测试方式尚未定稿；一条规则已经定了：**每条要求都必须能被测试二进制客观执行**，主观条款不进规范。
- 规范只管工作负载「怎么跑」，不管「做什么」：应用逻辑在范围之外，不重测 Certified Kubernetes 已覆盖的内容，也不要求特定的打包格式或策略引擎、安全扫描器等厂商工具。
- 由 SIG Architecture（通过 subproject 承接规范与工具）和 SIG Apps（提供应用视角）共同赞助，目标是在 **2–3 个 Kubernetes 发布周期**内拿出稳定的第一版规范和可运行的测试。

## 导读

Kubernetes 有集群认证、也有 AI 一致性认证，偏偏缺了「跑在上面的应用是否合格」这一环——结果就是每个运维团队都在重复同一套手工评估，每个应用维护者都在被不同环境问同样的问题。本文宣布成立 Workload Conformance 工作组，说明它要补齐的正是这个缺口：一份按版本演进的规范、一套可重复的测试、以及一个能跑这些测试的上游工具。文章讲清了范围的边界（只管运行时行为、必须可客观测试）、组织方式（SIG Architecture 与 SIG Apps 双赞助、2–3 个发布周期出第一版），以及参与方式。

---

我们很高兴地宣布，Kubernetes 社区现在有了一个 [Workload Conformance 工作组](https://www.kubernetes.dev/community/community-groups/wg/workload-conformance/)。该工作组正在编写一份共享标准，描述[工作负载](https://kubernetes.io/docs/concepts/workloads/)在 Kubernetes 上运行时的行为。要把它做对，我们需要两类人的输入：构建这些工作负载的人，以及运行承载这些工作负载的集群的人。

## 为什么工作负载需要一份共享标准

[Certified Kubernetes](https://www.cncf.io/training/certification/software-conformance/) 测试的是集群，[Kubernetes AI Conformance](https://github.com/cncf/k8s-ai-conformance) 测试的是集群能否运行 AI 与 ML 工作负载。而工作负载本身没有任何同类的东西，于是集群运维者在例行维护或 Kubernetes 升级之前，仍然要逐个应用手工检查。

他们发现的问题都很眼熟。一次例行的[节点 drain](https://kubernetes.io/docs/tasks/administer-cluster/safely-drain-node/) 往往就是发现「某个应用无法容忍中断」的时机。一次升级可能打挂一个仍然依赖[已被移除的 API 版本](https://kubernetes.io/docs/reference/using-api/deprecation-guide/)的应用。还有一些问题出现在日常运行中：工作负载申请了它并不需要的权限，或者预留了它从未使用的资源。

> 💡 **译注**：节点 drain 之所以是这套评估的天然试金石，是因为它是 Kubernetes 里少数会**同时**触发 Pod 驱逐、重调度、优雅终止与 PDB（PodDisruptionBudget）约束的日常操作。一个应用在这条路径上暴露的问题——没有 readiness 探针、terminationGracePeriodSeconds 太短、单副本部署、本地存储依赖——平时都藏着，只有在 drain 时才一次性显形。工作负载一致性标准本质上就是把这些「只在维护窗口暴露」的隐性契约变成可测的显性条款。

Kubernetes 已经记录了其中大部分内容，包括[安全](https://kubernetes.io/docs/concepts/security/)和[处理中断](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/)。即便这样，每个集群运维者最终还是会重复同一套评估，而应用维护者也会从它支持的每一个环境收到同样的问题。一份共享的规范加上可重复的测试，能让这两拨人从同一条基线出发。

## 工作组将交付什么

[charter](https://github.com/kubernetes/community/blob/main/wg-workload-conformance/charter.md) 列出三项交付物：

- 针对每个 Kubernetes 小版本的工作负载行为规范。
- 一种针对运行中的工作负载逐条测试各项要求的方法。
- 实现这些测试的上游一致性工具。

第一步是确定规范覆盖哪些工作负载、哪些行为。范围包括安全、中断期间的韧性、资源使用、网络、存储、API 用法与可观测性，但工作组尚未就具体要求和测试方式达成一致。不过有一条规则已经确定：每条要求都需要一个测试二进制能够运行的客观测试，所以不会有任何主观条款进入规范。

规范覆盖的是工作负载**怎么跑**，重要的是不覆盖它**做什么**。因此应用逻辑不在工作负载一致性的范围之内。测试二进制不会重测 [Certified Kubernetes](https://www.cncf.io/training/certification/software-conformance/) 已经覆盖的内容，也不会要求特定的工作负载打包格式，或策略引擎、安全扫描器之类的厂商工具。

## 工作如何组织

两个 Special Interest Group（SIG）是该工作组的赞助方。

- [SIG Architecture](https://www.kubernetes.dev/community/community-groups/sigs/architecture/) 将通过一个 subproject 承接规范与工具，该 subproject 会在工作组提出第一批产出物之后创建。
- [SIG Apps](https://www.kubernetes.dev/community/community-groups/sigs/apps/) 将带来应用视角。

只要某条要求触及另一个 Kubernetes SIG 的领域，例如节点行为或网络，工作组也会主动与那些 SIG 展开对话。

工作组是一个让各个 SIG 在规范撰写期间参与进来、塑造 Workload Conformance 方向的场所。我们的目标是在两到三个 Kubernetes 发布周期内，拿出稳定的第一版规范和可用的测试。

## 参与进来

规范将会、也必须从真实案例中构建出来，所以我们想听听你的经历。如果你运行集群，请告诉我们你今天如何评估工作负载，以及上一次升级或维护窗口里出了什么问题。如果你维护一个应用，请告诉我们它需要集群提供什么，以及现有的指引在哪里让你只能靠猜。

- 除了案例，这项工作还需要有人 review 提出的要求，以及有人来写测试和工具。
- 当早期版本的测试就绪时，我们还需要早期测试者拿自己的真实工作负载跑这个二进制，并告诉我们哪些结果在不同次运行或不同环境之间出现差异。
- 如果某条要求涉及你的 SIG 的领域，请帮我们核对其范围和背后的测试。
- 另外，由于这个 subproject 的生命周期会长于工作组，我们也在寻找愿意长期维护它的人。

你可以在 Kubernetes Slack 的 [`#wg-workload-conformance`](https://kubernetes.slack.com/messages/wg-workload-conformance)（邀请入口见 [slack.k8s.io](https://slack.k8s.io/)）以及[邮件列表](https://groups.google.com/a/kubernetes.io/g/wg-workload-conformance)上找到我们。工作组每两周的周三 15:00 UTC 开会。Zoom 链接与议程在[会议记录](https://docs.google.com/document/d/16GPnmukPqbTkauWb3CtXzA3aEDUXoVKY34gA41YQmPk/edit)中。如果你想提一个话题，把它加到议程里即可。加入邮件列表通常会把会议邀请加进你的日历。

感谢所有 review 并支持[工作组提案](https://github.com/kubernetes/community/pull/9139)的人。

---

## 总结

- **缺的是最后一环**：集群有 Certified Kubernetes，AI 场景有 AI Conformance，工作负载本身却没有标准，于是「升级前逐个应用人工体检」这件事被每个团队各做一遍。
- **范围边界很清楚**：只覆盖运行时的行为（安全、中断韧性、资源、网络、存储、API 用法、可观测性），不覆盖应用逻辑，不重复集群认证，不绑定打包格式或厂商工具。
- **可测试性是硬门槛**：任何无法被测试二进制客观执行的条款都不会进入规范，这既是质量约束，也是它区别于「最佳实践清单」的关键。
- **组织路径是 WG → subproject**：临时工作组先出第一版，成熟后由 SIG Architecture 以 subproject 形式长期承接，SIG Apps 保证应用侧的声音。
- **时间预期 2–3 个发布周期**：周期以 Kubernetes 版本计，不是以月计，说明这是跟着 API 节奏走的长期工作。
- 一句话：这份标准想把「维护窗口才发现的问题」提前变成可自动验证的契约。

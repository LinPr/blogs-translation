# Cluster API v1.12：引入原地更新与链式升级

> 原文标题：Cluster API v1.12: Introducing In-place Updates and Chained Upgrades
> 原文链接：https://kubernetes.io/blog/2026/01/27/cluster-api-v1-12-release/
> 发布日期：2026-01-27
> 原文作者：Fabrizio Pandini（Broadcom）

---

## 核心要点

- Cluster API v1.12.0 引入**原地更新（in-place updates）**：通过 update extension 修改已有 Machine，不再必须「删旧建新」。
- 引入**链式升级（chained upgrades）**：在 ClusterClass 托管拓扑下，一次操作即可跨多个 Kubernetes minor 版本升级，例如 n-3 → n。
- 两种机制都是「可选项」而非替代：Cluster API 会根据变更内容在不可变 rollout 与原地更新之间自动择一。
- worker 机器会跳过不必要的中间 minor 版本，受 Kubernetes version skew 策略约束，升级步数被自动压缩。
- 用户侧接口不变：仍然只改 Cluster 或 Machine 的 spec，其余由控制器编排。

## 导读

Cluster API 一直坚持不可变基础设施：Machine spec 变了就「删旧建新」。这个模型简单、可预测、与 OS 和 bootstrap 机制解耦，代价是每次变更都要承担节点排空与 Pod 重启的成本。v1.12.0 在不放弃这个模型的前提下，补上了两条「少折腾」的路径——能原地改的就地改，需要跨版本升级的自动串成升级计划。这篇文章解释了这两个特性的动机、边界和扩展点，也明确提醒：链式升级不是拖延打补丁的借口。

---

[Cluster API](https://cluster-api.sigs.k8s.io/) 为 Kubernetes 集群生命周期带来声明式管理：用户和平台团队定义集群的期望状态，由控制器持续调谐到该状态。

就像在 Kubernetes 里可以用 StatefulSet 或 Deployment 管理一组 Pod，在 Cluster API 里可以用 KubeadmControlPlane 管理一组控制平面 Machine，或者用 MachineDeployment 管理一组 worker Node。

[Cluster API v1.12.0](https://github.com/kubernetes-sigs/cluster-api/releases/tag/v1.12.0) 扩展了 Cluster API 的能力边界：通过引入原地更新和链式升级，减少了常见生命周期操作中的摩擦。

## 强调简洁与可用性

在 v1.12.0 中，Cluster API 项目再次证明，这个社区既能在创新上给出大量产出，同时又能把对 Cluster API 用户的影响降到最低。

这在实践中意味着什么？

用户只需要像以往任何一个 Cluster API 版本那样，修改 [Cluster](https://cluster-api.sigs.k8s.io/user/concepts#cluster) 或 [Machine](https://cluster-api.sigs.k8s.io/user/concepts#machine) 的 spec，Cluster API 就会在可行且合适的时候自动触发原地更新或链式升级。

## 原地更新

正如 Kubernetes 对 Deployment 中的 Pod 所做的那样，当 [Machine](https://cluster-api.sigs.k8s.io/user/concepts#machine) 的 spec 变化时，Cluster API 也是通过创建新 Machine、删除旧 Machine 来完成 rollout。

这种受不可变基础设施原则启发的做法有一系列明显优势：

- 容易解释、可预测、一致，便于和用户及工程师讨论推理。
- 实现简单，因为它只依赖两个核心原语：create 和 delete。
- 实现不依赖 Machine 的具体选择，例如 OS、bootstrap 机制等。

因此，Machine rollout 大幅减少了管理「承载 Node 的宿主服务器」生命周期时需要考虑的变量。

然而，尽管不可变性的优势毋庸置疑，Kubernetes 与 Cluster API 都在经历相似的演进：引入各种变更，让用户在可能的情况下尽量减少工作负载中断。

一路走来，Cluster API 也为不可变 rollout 引入了若干改进，包括：

- 支持[仅针对 Kubernetes 资源变化的原地传播](https://github.com/kubernetes-sigs/cluster-api/blob/main/docs/proposals/20221003-In-place-propagation-of-Kubernetes-objects-only-changes.md)，从而避免不必要的 rollout
- 一种[用 PreferNoSchedule 给过期 Node 打污点](https://github.com/kubernetes-sigs/cluster-api/pull/10223)的方式，通过优化 rollout 期间 Pod 的重新调度来减少 Pod 抖动
- 支持 delete first 的 rollout 策略，使在裸金属/资源受限环境里做不可变 rollout 更容易

Cluster API 新的[原地更新](https://github.com/kubernetes-sigs/cluster-api/blob/main/docs/proposals/20240807-in-place-updates.md)特性是这段演进的下一步。

在 v1.12.0 中，Cluster API 引入了对 [update extension](https://cluster-api.sigs.k8s.io/tasks/experimental-features/runtime-sdk/implement-in-place-update-hooks) 的支持，允许用户就地修改已有机器，而不必删除并重建 Machine。

KubeadmControlPlane 与 MachineDeployment 都基于新的 update extension 支持原地更新，这意味着 Cluster API 的能力边界发生了实质性变化。

原地更新是怎么工作的？

最简单的解释是：一旦用户通过修改 Machine 的期望状态触发更新，Cluster API 就会选择达成该期望状态的最佳工具。

新意在于，现在 Cluster API 可以在不可变 rollout 与原地更新扩展之间做选择，以执行所需的变更。

更重要的是，这不是「不可变 rollout vs 原地更新」的二选一；Cluster API 认为两者都是有效选项，并为给定变更挑选最合适的机制。

从 Cluster API 维护者的视角看，原地更新最适合那些本来就不需要节点排空或 Pod 重启的变更，例如：修改 Machine 的用户凭据。反过来说，当工作负载无论如何都会被打断时，直接做 rollout 就好。

不过，Cluster API 仍然忠于其可扩展本性，任何人都可以编写自己的 update extension，并通过牺牲一部分不可变 rollout 的好处，来决定何时以及如何使用原地更新。

{{< figure src="/images/posts/kubernetes/704-cluster-api-v1-12-release/01-rollout-vs-inplace.svg"
    caption="两种变更机制并存：不可变 rollout 依赖 create/delete 且与 OS、bootstrap 解耦；原地更新通过 update extension 修改已有 Machine，代价是需要 infrastructure provider 实现对应能力。" >}}

想深入了解这个特性，请务必参加阿姆斯特丹 KubeCon EU 的演讲 [In-place Updates with Cluster API: The Sweet Spot Between Immutable and Mutable Infrastructure](https://kccnceu2026.sched.com/event/2CW1r/in-place-updates-with-cluster-api-the-sweet-spot-between-immutable-and-mutable-infrastructure-fabrizio-pandini-stefan-buringer-broadcom?iframe=yes&w=100%&sidebar=yes&bg=no)！

> 💡 **译注**：为什么「原地更新」要靠扩展点（update extension）实现，而不是直接写进核心控制器？核心控制器必须对**所有**基础设施提供商都成立，它只能依赖 create/delete 这类普适原语；而「在现有机器上修改什么、怎么改」高度依赖 OS、cloud-init、bootstrap provider 的具体能力，例如改 ssh 凭据、改 kubelet 参数，只有对应的 infrastructure provider 才知道怎么做。把动作下放成 runtime extension，等于把「可变」的能力留在边界上，核心仍然保持不可变的推理模型——这也是官方强调「不是二选一」的原因。

## 链式升级

[ClusterClass](https://cluster-api.sigs.k8s.io/tasks/experimental-features/cluster-class/) 与 Cluster API 的托管拓扑共同提供了一个强大而有效的框架，成为许多 Kubernetes-as-a-Service 平台的构件。

现在，v1.12.0 让这个特性又向前迈出重要一步：允许用户在一次操作中跨多个 Kubernetes minor 版本升级，也就是通常所说的[链式升级](https://github.com/kubernetes-sigs/cluster-api/blob/main/docs/proposals/20250513-chained-and-efficient-upgrades-for-clusters-with-managed-topologies.md)。

用户可以只声明一个目标 Kubernetes 版本，让 Cluster API 安全地编排所需的中间步骤，而不必手动管理每一次 minor 升级。

解释链式升级最简单的方式是：一旦用户通过修改 Cluster 的期望版本触发更新，Cluster API 会计算出一个升级计划，然后开始执行。不必（例如）先把集群升到 v1.33.0、再升到 v1.34.0、再升到 v1.35.0 并在每一步检查进展——链式升级让你直接去 v1.35.0。

执行升级计划意味着以严格受控的顺序升级控制平面和 worker 机器，并重复该过程直到达到期望状态。Cluster API 现在能替你管理这一切。

{{< figure src="/images/posts/kubernetes/704-cluster-api-v1-12-release/02-chained-upgrade.svg"
    caption="链式升级的执行顺序：先算计划，再逐版本推进控制平面，worker 在 version skew 策略允许时跳过中间 minor，最后通过 lifecycle hook 收尾（例如升级 addon）。" >}}

Cluster API 会负责优化并最小化 worker 机器的升级步骤；事实上，只要 Kubernetes version skew 策略允许，worker 机器会跳过对中间 Kubernetes minor 版本的升级。

同样地，可扩展性是这个特性的核心：[upgrade plan runtime extension](https://cluster-api.sigs.k8s.io/tasks/experimental-features/runtime-sdk/implement-upgrade-plan-hooks) 可用于影响升级计划的计算方式；类似地，[lifecycle hook](https://cluster-api.sigs.k8s.io/tasks/experimental-features/runtime-sdk/implement-lifecycle-hooks) 可用于自动化升级期间必须完成的其他任务，例如在控制平面更新完成后升级某个 addon。

在我们看来，链式升级最适合那些难以跟上 Kubernetes minor 版本节奏的用户，例如他们想一年只升一次，然后一次性跨三个版本（n-3 → n）。但请注意：现在能轻松跨多个 minor 版本升级，并不是不频繁给集群打补丁的借口！

## 发布团队

我要感谢所有贡献者、维护者，以及所有自愿加入发布团队的工程师。

Cluster API 发布的可靠性与可预测性是最受用户赞赏的特性之一，而这只有依靠社区的支持、投入与辛勤工作才可能实现。

感谢整个 Cluster API 社区交付了 v1.12.0，也感谢 2025 年所有出色的发布！

如果你有兴趣参与，请阅读
[Cluster API 贡献指南](https://cluster-api.sigs.k8s.io/contributing)。

## 接下来

如果你读过 [Cluster API 宣言](https://cluster-api.sigs.k8s.io/user/manifesto)，会看到 Cluster API 子项目主张自己「有权保持未完成」——承认需要持续演进、改进，并适应 Cluster API 用户以及更广泛云原生生态不断变化的需求。

随着 Kubernetes 本身持续演进，Cluster API 子项目也会与之并行推进，聚焦更安全的升级、更少的中断，以及为大规模管理 Kubernetes 的平台提供更强的构件。

创新始终是 Cluster API 的核心，敬请期待精彩的 2026！

---

有用链接：

- [Cluster API](https://cluster-api.sigs.k8s.io/)
- [Cluster API v1.12.0 发布](https://github.com/kubernetes-sigs/cluster-api/releases/tag/v1.12.0)
- [原地更新提案](https://github.com/kubernetes-sigs/cluster-api/blob/main/docs/proposals/20240807-in-place-updates.md)
- [链式升级提案](https://github.com/kubernetes-sigs/cluster-api/blob/main/docs/proposals/20250513-chained-and-efficient-upgrades-for-clusters-with-managed-topologies.md)

---

## 总结

- **原地更新适合「不需要排空」的变更**：改凭据、改不涉及重启的配置这类操作，删旧建新的成本纯属浪费；判断标准就是「这次变更会不会导致 Pod 重启」。
- **不可变 rollout 仍然是默认安全网**：原地更新需要基础设施 provider 实现 update extension，没实现的能力自动回落到 rollout，因此升级 v1.12 不会破坏现有集群的行为。
- **链式升级解决的是编排负担**：用户只声明目标版本，中间每一次 minor 的「先控制平面、再 worker」顺序、进度检查、失败处理都由 Cluster API 编排。
- **worker 会跳版本**：受 version skew 策略约束，worker 不必逐 minor 跟随，升级步数因此被压缩；控制平面则仍然要逐版本推进。
- **坑在预期管理**：链式升级只解决 minor 版本的跨度问题，不解决补丁版本的安全更新。把「一年升一次」理解成「一年维护一次」是典型误读。
- 一句话：v1.12 把「不可变」从教条变成了默认策略——默认仍走 rollout，但允许在明确划算的地方就地改。

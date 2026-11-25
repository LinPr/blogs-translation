# Cluster API v1.12：引入原地更新与链式升级

> 原文标题：Cluster API v1.12: Introducing in-place updates and chained upgrades
> 原文链接：https://www.cncf.io/blog/2026/02/09/cluster-api-v1-12-introducing-in-place-updates-and-chained-upgrades/
> 发布日期：2026-02-09
> 原文作者：Fabrizio Pandini（Broadcom）

---

## 核心要点

- v1.12.0 引入**原地更新（in-place updates）**：通过 update extension 直接在已有 Machine 上改配置，不再「删旧建新」。
- 同时引入**链式升级（chained upgrades）**：Managed Topology 场景下可以一次声明跨越多个 Kubernetes minor 版本，例如 n-3 → n。
- 原地更新不是要取代不可变滚动更新，Cluster API 会**自己选工具**——需要 drain 或重启 Pod 的改动仍然走 rollout。
- 工作节点在版本偏差（version skew）策略允许时会跳过中间的 minor 版本，只升级必要的几级。
- 控制面与工作节点按严格受控的顺序升级，`upgrade plan runtime extension` 可介入升级计划的算法，`lifecycle hooks` 可在升级过程中自动执行附加任务。

## 导读

Cluster API 过去几年一直在做同一件事：把「不可变基础设施」这条原则做扎实，再逐步在它上面开例外。v1.12.0 的两个特性正是这个思路的延续——原地更新承认有些改动不值得重建一台机器，链式升级承认有些团队确实跟不上 K8s 的发布节奏。两者都不是打破不可变性，而是把「什么时候必须重建」这个判断从用户手里收回到控制器里。本文讲清了这两个特性的边界条件：哪些改动该原地做、哪些必须滚动；以及链式升级如何在不违反版本偏差策略的前提下少升几级。

---

[Cluster API](https://cluster-api.sigs.k8s.io/) 为 Kubernetes 集群生命周期带来声明式管理，让用户和平台团队可以定义集群的期望状态，再由控制器持续向该状态协调（reconcile）。

就像在 Kubernetes 里可以用 StatefulSet 或 Deployment 管理一组 Pod 一样，在 Cluster API 里你可以用 KubeadmControlPlane 管理一组控制面 Machine，或用 MachineDeployment 管理一组工作节点。

[Cluster API v1.12.0](https://github.com/kubernetes-sigs/cluster-api/releases/tag/v1.12.0) 扩展了 Cluster API 的能力边界，通过引入原地更新与链式升级，减少常见生命周期操作中的摩擦。

### 强调简单与易用

在 v1.12.0 中，Cluster API 项目再次证明：这个社区有能力交付大量创新，同时把对 Cluster API 用户的影响降到最低。

#### 这在实践中意味着什么？

用户只需像以往任何一个 Cluster API 版本那样，修改 [Cluster](https://cluster-api.sigs.k8s.io/user/concepts#cluster) 或 [Machine](https://cluster-api.sigs.k8s.io/user/concepts#machine) 的 spec，Cluster API 就会在可能且建议的情况下自动触发原地更新或链式升级。

### 原地更新

正如 Kubernetes 对 Deployment 中的 Pod 所做的那样，当 [Machine](https://cluster-api.sigs.k8s.io/user/concepts#machine) 的 spec 发生变化，Cluster API 也会通过创建新 Machine、删除旧 Machine 来完成滚动更新。

这种方式受不可变基础设施原则启发，有一系列显著优点：

- 容易解释、可预测、一致，便于与用户和工程师沟通推理。
- 实现简单，因为它只依赖两个核心原语：create 和 delete。
- 实现不依赖 Machine 特有的选择，例如操作系统、bootstrap 机制等。

因此，在管理承载 Node 的宿主服务器生命周期时，Machine 滚动更新大幅减少了需要考虑的变量数量。

不过，虽然不可变性的优点毋庸置疑，Kubernetes 和 Cluster API 都在经历相似的演进：引入一些改动，让用户尽可能减少工作负载中断。

一路走来，Cluster API 也为不可变滚动更新引入了若干改进，包括：

- 支持[仅影响 Kubernetes 资源的变更做原地传播](https://github.com/kubernetes-sigs/cluster-api/blob/main/docs/proposals/20221003-In-place-propagation-of-Kubernetes-objects-only-changes.md)，从而避免不必要的滚动更新。
- 一种[用 PreferNoSchedule 给过期节点打污点](https://github.com/kubernetes-sigs/cluster-api/pull/10223)的方法，通过优化滚动更新期间 Pod 的重新调度来减少 Pod 抖动。
- 支持 delete first 滚动更新策略，让裸金属或资源受限环境下的不可变滚动更新更容易实施。

Cluster API 新增的[原地更新](https://github.com/kubernetes-sigs/cluster-api/blob/main/docs/proposals/20240807-in-place-updates.md)特性，是这段演进的下一步。

在 v1.12.0 中，Cluster API 引入了对 [update extension](https://cluster-api.sigs.k8s.io/tasks/experimental-features/runtime-sdk/implement-in-place-update-hooks) 的支持，让用户可以在已有机器上就地做修改，而不必删除并重建 Machine。

KubeadmControlPlane 和 MachineDeployment 都支持基于新 update extension 的原地更新，这意味着 Cluster API 的能力边界发生了显著变化。

原地更新是怎么工作的？

最简单的解释是：一旦用户通过修改 Machine 的期望状态触发更新，Cluster API 就会选择达成该期望状态的最佳工具。

新变化在于：Cluster API 现在可以在不可变滚动更新和原地更新扩展之间做选择，以完成所需的变更。

重要的是，这不是「不可变滚动更新 vs 原地更新」的二选一；Cluster API 认为两者都是有效选项，并会为特定变更挑选最合适的机制。

从 Cluster API 维护者的视角看，原地更新最适合那些本来就不需要节点 drain 或 Pod 重启的变更，例如：修改 Machine 的用户凭据。反过来说，当工作负载无论如何都会被打断时，那就直接做滚动更新。

尽管如此，Cluster API 依然忠于其可扩展本性：任何人都可以编写自己的 update extension，并通过放弃一部分不可变性的好处，来决定何时以及如何使用原地更新。

想深入了解这个特性，请务必参加 KubeCon EU（阿姆斯特丹）的专场 [In-place Updates with Cluster API: The Sweet Spot Between Immutable and Mutable Infrastructure](https://kccnceu2026.sched.com/event/2CW1r/in-place-updates-with-cluster-api-the-sweet-spot-between-immutable-and-mutable-infrastructure-fabrizio-pandini-stefan-buringer-broadcom?iframe=yes&w=100%&sidebar=yes&bg=no)！

{{< figure src="/images/posts/cncf/1403-cluster-api-v1-12-introducing-in-place-updates-and-chained-upgrades/01-rollout-vs-inplace.svg"
    caption="两条路径都被保留：改 spec 之后由 Cluster API 判断该重建机器还是原地打补丁，用户不需要在 YAML 里选边。" >}}

> 💡 **译注**：判断标准其实很朴素——这次变更会不会让节点上的 Pod 必须重启。换 kubelet 参数、打 OS 补丁、改容器运行时版本，这些都要重启 kubelet 或重启节点，那就老老实实 rollout；改的是云厂商账号凭据、机器标签、或者某个不需要重启就生效的 agent 配置，原地改才划算。原文特意强调「不是二选一」，是因为一旦用户能自由选择，就必须自己承担「为省一次重建而放弃不可变性」的代价——这也是为什么它被做成可插拔的 extension 而非默认行为。

### 链式升级

[ClusterClass](https://cluster-api.sigs.k8s.io/tasks/experimental-features/cluster-class/) 与 Cluster API 中的托管拓扑（managed topologies）共同提供了一个强大而有效的框架，成为许多 Kubernetes-as-a-Service 平台的基础构件。

现在，v1.12.0 让这一特性又迈出重要一步：允许用户在单次操作中一次升级超过一个 Kubernetes minor 版本，通常被称为[链式升级](https://github.com/kubernetes-sigs/cluster-api/blob/main/docs/proposals/20250513-chained-and-efficient-upgrades-for-clusters-with-managed-topologies.md)。

这让用户可以只声明一个目标 Kubernetes 版本，由 Cluster API 安全地编排所需的中间步骤，而不必手动管理每一次 minor 升级。

解释链式升级最简单的方式是：一旦用户通过修改 Cluster 的期望版本触发更新，Cluster API 就会计算一份升级计划，然后开始执行。与「先把集群升到 v1.33.0、再升到 v1.34.0、再升到 v1.35.0，并在每一步检查进展」不同，链式升级让你直接到 v1.35.0。

执行升级计划意味着按严格受控的顺序升级控制面与工作节点机器，并重复该过程所需的次数以达成期望状态。Cluster API 现在可以替你管理这些。

Cluster API 会负责优化并减少工作节点的升级步骤；事实上，只要 Kubernetes 版本偏差策略允许，工作节点会跳过对中间 Kubernetes minor 版本的升级。

同样，可扩展性是这个特性的核心：[upgrade plan runtime extension](https://cluster-api.sigs.k8s.io/tasks/experimental-features/runtime-sdk/implement-upgrade-plan-hooks) 可用于影响升级计划的计算方式；类似地，[lifecycle hooks](https://cluster-api.sigs.k8s.io/tasks/experimental-features/runtime-sdk/implement-lifecycle-hooks) 可用于在升级期间自动化其他必须完成的任务，例如在控制面更新完成后升级某个 addon。

{{< figure src="/images/posts/cncf/1403-cluster-api-v1-12-introducing-in-place-updates-and-chained-upgrades/02-chained-upgrade.svg"
    caption="用户只声明目标版本，中间的 minor 升级由控制器编排：控制面逐级走，工作节点在允许时跳过中间版本。" >}}

从我们的视角看，链式升级最适合那些难以跟上 Kubernetes minor 发布节奏的用户——比如他们想一年只升一次，然后一次跨三个版本（n-3 → n）。但请注意：能轻松跨多个 minor 版本升级，并不构成不经常给集群打补丁的借口！

### 发布团队

我想感谢所有贡献者、维护者，以及所有自愿加入发布团队的工程师。

Cluster API 发布的可靠性与可预测性是用户最看重的特性之一，而这只有依靠社区的支持、投入与辛勤工作才能实现。

致敬整个 Cluster API 社区——为 v1.12.0 的发布，也为 2025 年交付的所有优秀版本！如果你有兴趣参与，请了解 [Cluster API 贡献指南](https://cluster-api.sigs.k8s.io/contributing)。

### 下一步

如果你读过 [Cluster API 宣言](https://cluster-api.sigs.k8s.io/user/manifesto)，会看到这个子项目主张自己有权保持「未完成」状态，承认需要持续演进、改进，并适应 Cluster API 用户以及更广泛云原生生态不断变化的需求。

随着 Kubernetes 本身持续演进，Cluster API 子项目也会与之并行推进，聚焦更安全的升级、更少的中断，以及为大规模管理 Kubernetes 的平台提供更强的构建块。

创新始终是 Cluster API 的核心，敬请期待 2026 年的精彩进展！

---

有用链接：

- [Cluster API](https://cluster-api.sigs.k8s.io/)
- [Cluster API v1.12.0 发布](https://github.com/kubernetes-sigs/cluster-api/releases/tag/v1.12.0)
- [原地更新提案](https://github.com/kubernetes-sigs/cluster-api/blob/main/docs/proposals/20240807-in-place-updates.md)
- [链式升级提案](https://github.com/kubernetes-sigs/cluster-api/blob/main/docs/proposals/20250513-chained-and-efficient-upgrades-for-clusters-with-managed-topologies.md)

进一步了解 [VMware Cloud Foundation](https://www.vmware.com/products/cloud-infrastructure/vmware-cloud-foundation)——一个统一的私有云平台，在所有端点上集成计算、存储、网络、安全与管理能力，为任意工作负载提供敏捷、可扩展且安全的基础设施。

*这篇维护者博客最初发布于* *[kubernetes.io](http://kubernetes.io/)* *，经许可在此重新发布。*

## 总结

- **两个特性解决的是两种不同的痛点**：原地更新省掉「为一处配置改动付一次节点重建成本」，链式升级省掉「为跨三个 minor 版本手工编排三条流水线」。
- **默认行为仍然保守**：不改 spec 之外的任何东西，是否走原地更新由控制器判断，用户不需要（也不应该）在每个变更上手动表态。
- **可扩展性是共同底座**：update extension、upgrade plan runtime extension、lifecycle hooks 都挂在 Runtime SDK 上，这意味着平台团队可以用同一套机制注入自己的策略，而不是 fork Cluster API。
- **版本偏差策略是链式升级的天花板**：工作节点能跳级，前提是跳完之后仍落在 kubelet 与 kube-apiserver 允许的偏差范围内；这也是为什么升级计划需要「计算」而不只是「排队」。
- **别误读这条建议**：一次跨三个 minor 版本升完，不等于可以一年只碰一次集群——补丁版本（patch）依旧需要按节奏跟进，链式升级解决的是 minor 编排成本，不是运维惰性。

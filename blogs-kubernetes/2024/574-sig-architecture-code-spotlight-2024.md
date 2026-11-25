# 聚焦 SIG Architecture：代码组织

> 原文标题：Spotlight on SIG Architecture: Code Organization
> 原文链接：https://kubernetes.io/blog/2024/04/11/sig-architecture-code-spotlight-2024/
> 发布日期：2024-04-11
> 原文作者：Frederico Muñoz (SAS Institute)

---

## 核心要点

- Kubernetes 代码库现有约 **220 万行** Go 代码（数字在持续下降），直接或间接依赖 **240 多个**第三方包，所以需要一个专门子项目管依赖。
- staging 目录是理解贡献流程的关键：`staging/src/k8s.io/client-go` 这类子目录是「伪仓库」，向其中提 PR 实际上是在向 `kubernetes/kubernetes` 提 PR。
- 代码合并进主仓库后，由名为 `publishing-bot` 的机器人把提交同步到 `kubernetes/client-go` 等下游仓库，兼顾 monorepo 的原子提交与模块化发版。
- 依赖变更由一个专门的团队审阅，配套工具 `depstat` 用来统计依赖增删，`vendor.md` 记录了相关流程。
- 子项目还负责让 Kubernetes **始终停留在受支持的 Go 版本**上（对应 KEP 3744），与 SIG Release 协作尽早跑 Go 新版本的 CI。
- 当前最值得关注的变化是把 **Go workspaces** 引入 Kubernetes 仓库（Tim Hockin 推动），它有望显著改善依赖管理与代码发布的工具链，以及在大仓库里编辑代码的体验。

## 导读

这是 SIG Architecture Spotlight 系列的第三篇，采访对象是 Code Organization 子项目的成员 Madhav Jivrajani（VMware）。访谈围绕一个很实际的问题展开：一个两百多万行、两百多个依赖、每几个月就要发一次版的项目，代码到底怎么放、依赖到底怎么管、下游模块到底怎么发。文中解释了 staging 目录为什么存在、`publishing-bot` 在做什么、依赖变更为什么需要专人审阅，以及「留在受支持的 Go 版本上」这件事为什么会成为一项持续的工程任务。对想给 Kubernetes 提交代码的人来说，这篇访谈把最容易踩坑的那几个概念讲清楚了。

---

*这是 SIG Architecture Spotlight 系列的第三篇访谈，该系列将覆盖不同的子项目。本篇聚焦 [SIG Architecture: Code Organization](https://github.com/kubernetes/community/blob/e44c2c9d0d3023e7111d8b01ac93d54c8624ee91/sig-architecture/README.md#code-organization)。*

在这次 SIG Architecture 聚焦中，我与 [Madhav Jivrajani](https://github.com/MadhavJivrajani)（VMware）聊了聊，他是 Code Organization 子项目的成员。

## 认识 Code Organization 子项目

**Frederico（FSM）**：Madhav 你好，感谢你接受采访。能不能先介绍一下你自己、你的角色，以及你是怎么参与到 Kubernetes 里的？

**Madhav Jivrajani（MJ）**：你好！我叫 Madhav Jivrajani，是 SIG Contributor Experience 的技术负责人，也是 Kubernetes 项目的 GitHub Admin。除此之外，我也给 SIG API Machinery 和 SIG Etcd 做贡献，但最近我在帮忙推进一件必要的工作：让 Kubernetes [始终停留在受支持的 Go 版本上](https://github.com/kubernetes/enhancements/tree/cf6ee34e37f00d838872d368ec66d7a0b40ee4e6/keps/sig-release/3744-stay-on-supported-go-versions)。也正是通过这件事，我参与到 SIG Architecture 的 Code Organization 子项目里。

**FSM**：像 Kubernetes 这种规模的项目，在代码组织上一定有独特的挑战——这个假设成立吗？如果成立，你觉得哪些是 Kubernetes 特有的主要挑战？

**MJ**：这个假设成立！第一个有意思的挑战来自代码库的庞大规模。我们有约 220 万行 Go 代码（多亏了 [dims](https://github.com/dims) 和这个子项目里的其他人，这个数字在稳步下降），以及 240 多个我们直接或间接依赖的第三方包。这就是为什么需要一个专门子项目来协助依赖管理：我们需要知道引入了哪些依赖、这些依赖处于什么版本，还需要工具来确保我们在代码库的不同部分以一致的方式管理这些依赖。

Kubernetes 另一个有意思的挑战是，我们会在每个发布周期里发布大量 Go module，其中一个例子是 [`client-go`](https://github.com/kubernetes/client-go)。但作为一个项目，我们也想要「把所有东西放在一个仓库里」的好处，比如 monorepo 带来的原子提交……所以，Code Organization 会和其他 SIG（比如 SIG Release）合作，把「从 monorepo 发布代码到下游独立仓库」这件事自动化，下游仓库消费起来容易得多，这样你就不必 import 整个 Kubernetes 代码库了。

## 代码组织与 Kubernetes

**FSM**：对于刚开始从代码层面参与 Kubernetes 的人，在代码组织方面他们最应该注意什么？你会怎么概括关键概念？

**MJ**：我觉得至少在起步阶段，最关键的概念之一是 staging 目录。在 [`kubernetes/kubernetes`](https://github.com/kubernetes/kubernetes) 仓库里，你会看到一个叫 [`staging/`](https://github.com/kubernetes/kubernetes/tree/master/staging) 的目录。这个目录下的子文件夹相当于一堆伪仓库。举例来说，那个为 `client-go` 发布版本的 [`kubernetes/client-go`](https://github.com/kubernetes/client-go) 仓库，实际上是一个 [staging 仓库](https://github.com/kubernetes/kubernetes/tree/master/staging/src/k8s.io/client-go)。

**FSM**：所以 staging 目录这个概念从根本上影响了贡献方式？

**MJ**：正是如此。因为如果你想给任何一个 staging 仓库做贡献，你需要向 `kubernetes/kubernetes` 里对应的 staging 目录提 PR。代码在那里合并之后，我们有一个叫 [`publishing-bot`](https://github.com/kubernetes/publishing-bot) 的机器人，会把合并后的提交同步到对应的 staging 仓库（比如 `kubernetes/client-go`）。这样我们既得到了 monorepo 的好处，也能模块化地发布代码供下游消费。PS：`publishing-bot` 还需要更多人来帮忙！

关于 staging 仓库的更多信息，请看[贡献者文档](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-architecture/staging.md)。

**FSM**：说到贡献，贡献者数量（无论个人还是公司）如此之多，这一定也是挑战：这个子项目如何确保标准被遵守？

**MJ**：在项目的依赖管理方面，有一个[专门的团队](https://github.com/kubernetes/org/blob/a106af09b8c345c301d072bfb7106b309c0ad8e9/config/kubernetes/org.yaml#L1329)帮助审阅和批准依赖变更。这些人帮助奠定了 Kubernetes 今天所用的大部分[工具](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-architecture/vendor.md)的基础。这些工具帮助确保贡献者能以一致的方式修改依赖。项目还做了额外的工具来统计正在增加或移除的依赖：[`depstat`](https://github.com/kubernetes-sigs/depstat)。

除依赖管理之外，项目另一项关键任务是 staging 仓库的管理。实现这件事的工具（`publishing-bot`）对贡献者完全透明，帮助确保 staging 仓库对提交到 `kubernetes/kubernetes` 的贡献拥有一致的视图。

Code Organization 也致力于确保 Kubernetes [始终停留在受支持的 Go 版本上](https://github.com/kubernetes/enhancements/tree/cf6ee34e37f00d838872d368ec66d7a0b40ee4e6/keps/sig-release/3744-stay-on-supported-go-versions)。链接的 KEP 提供了更多关于「为什么需要这样做」的背景。我们与 SIG Release 协作，确保尽可能早、尽可能严格地在 Go 新版本上测试 Kubernetes，并作为这项工作的一部分去修那些会破坏 CI 的改动。我们如何跟踪这个过程的例子可以在[这里](https://github.com/kubernetes/release/issues/3076)找到。

> 💡 **译注**：为什么「留在受支持的 Go 版本上」需要一个 KEP、一个子项目和持续的 CI 投入？因为 Go 每个大版本只维护最近两个 release，一旦 Kubernetes 用的 Go 版本掉出支持窗口，就意味着安全补丁不再覆盖编译工具链本身——这不是「编译不过」的问题，而是「编译出来的产物可能有已披露漏洞」的问题。而升级 Go 版本又会牵动 vendor 目录、CI 镜像、下游模块的构建矩阵，所以它必须是一个跨 SIG 的持续流程，而不是一次性任务。

## 发布周期与当前优先级

**FSM**：发布周期里会有什么变化吗？

**MJ**：在发布周期内，尤其是在 code freeze 之前，经常会有一些改动进来：增加/更新/删除依赖，修复那些作为「留在受支持 Go 版本上」这项工作一部分而需要修的代码。

此外，其中一些改动也是[回移植（backport）](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-release/cherry-picks.md)到我们受支持的发布分支的候选。

**FSM**：这个子项目现在有没有什么重大项目或主题你想特别提一下？

**MJ**：我觉得最近加入的一项非常有意思、也极其有用的改动，是[把 Go workspaces 引入 Kubernetes 仓库](https://www.kubernetes.dev/blog/2024/03/19/go-workspaces-in-kubernetes/)（我要借这个机会特别提一下 [Tim Hockin](https://github.com/thockin) 在这上面的工作）。我们目前许多依赖管理和代码发布的工具，以及在 Kubernetes 仓库里编辑代码的体验，都能被这个改动显著改善。

## 收尾

**FSM**：如果有读者对这个话题感兴趣，该如何开始帮助这个子项目？

**MJ**：第一步和参与 Kubernetes 里任何项目的第一步一样：加入我们的 Slack [slack.k8s.io](https://slack.k8s.io)，然后加入 `#k8s-code-organization` 频道。另外还有一个[代码组织的 office hours](https://github.com/kubernetes/community/tree/master/sig-architecture#meetings)，你可以选择参加。时区这件事很难办，所以也欢迎你去看录像或会议记录，然后在 Slack 上跟进！

**FSM**：太好了，谢谢！最后还有什么想说的吗？

**MJ**：Code Organization 子项目一直需要帮助！尤其是 publishing bot 这样的领域，所以别犹豫，来 `#k8s-code-organization` Slack 频道参与吧。

本文是[原文](https://www.kubernetes.dev/blog/2024/04/11/sig-architecture-code-spotlight-2024)的镜像。

---

## 总结

- **规模本身就是问题**：220 万行 Go 代码、240 多个依赖，靠个人审阅是不可能管住的，所以必须把依赖管理做成一个有团队、有工具、有流程的常设职能。
- **staging 目录是贡献的入口**：想改 `client-go`，就要去 `kubernetes/kubernetes/staging/src/k8s.io/client-go` 提 PR；下游仓库只是发布产物，不是开发场所。
- **`publishing-bot` 是 monorepo 与模块化发版之间的桥**：它把合并后的提交同步到下游仓库，让项目同时拿到原子提交与独立发版两种好处。
- **「Go 版本」是一项持续工程**：哪个 Go 版本受支持、什么时候必须升级、升级会破坏什么，都得提前在 CI 里跑出来，并与 SIG Release 协同回移植。
- **Go workspaces 是当前的重点**：它直接改善依赖管理与代码发布的工具链，也改善在大仓库里编辑代码的体验。
- 参与门槛不高但需要主动：Slack 频道加 office hours 就能开始，`publishing-bot` 明确在缺人。

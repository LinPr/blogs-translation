# 聚焦 SIG Node

> 原文标题：Spotlight on SIG Node
> 原文链接：https://kubernetes.io/blog/2024/06/20/sig-node-spotlight-2024/
> 发布日期：2024-06-20
> 原文作者：Arpit Agrawal

---

## 核心要点

- SIG Node 是 Kubernetes 最早成立的 SIG 之一，负责 Kubernetes 与节点资源之间的全部交互，以及节点自身的维护，拥有代码库中很大一块。
- `kubelet` 必须同时适配从廉价小规格 VM 到 AI/ML 优化的 GPU 节点，以及随时可能被抢占的短命节点；性能在两端都变成了硬指标。
- Sidecar 容器用 init 容器的 `restartPolicy: Always` 实现，不新增 Pod 字段，因此保持向后兼容，也保持与普通 init 容器的启动顺序。
- 原生 sidecar 的生产采用仍处早期：1.29 只在 GKE 自 2024 年 1 月 11 日起可用，Istio 也还缺开启原生 sidecar 的文档。
- SIG Node 正在跟踪两件会直接影响用户的事：**cgroup v1 的废弃与移除**，以及 **containerd 2.0** 移除已废弃特性。
- 新人最容易切入的两个方向是 Sidecar KEP（写内容、给反馈、共享用例、改文档）与测试覆盖、CI 维护。

## 导读

这是一篇 SIG Node 的访谈记录，受访者是 Matthias Bertschy、Gunju Kim 和 Sergey Kanzhelev。文章要回答的是：这个「管节点」的 SIG 到底管什么、为什么它的性能问题在 2024 年突然变得重要、以及 sidecar 容器为什么要用 `restartPolicy` 这种看起来别扭的方式实现。答案围绕两条线展开：一条是节点形态的两极分化（极小规格节点与极贵的 GPU 节点）把 kubelet 的性能推到了前台，另一条是「不新增字段、复用 init 容器」的设计让 sidecar 能在不破坏兼容性的前提下落地。读完你能判断原生 sidecar 现在能不能上生产，以及接下来该为哪些底层变更做准备。

---

在容器编排的世界里，[Kubernetes](/) 居于统治地位，支撑着全球一些最复杂、最动态的应用。在幕后，一张由特别兴趣小组（SIG）构成的网络驱动着 Kubernetes 的创新与稳定。

今天，我有幸与 [Matthias Bertschy](https://www.linkedin.com/in/matthias-bertschy-b427b815/)、[Gunju Kim](https://www.linkedin.com/in/gunju-kim-916b33190/) 和 [Sergey Kanzhelev](https://www.linkedin.com/in/sergeykanzhelev/) 交流，他们都是 [SIG Node](https://github.com/kubernetes/community/blob/master/sig-node/README.md) 的成员，将为我们介绍他们的角色、面临的挑战，以及 SIG Node 内令人兴奋的进展。

*由所有受访者共同给出的回答，用他们名字的首字母标记。*

## 自我介绍

**Arpit：** 感谢你们今天接受访谈。能否请你们先做个自我介绍，并简要概述一下各自在 SIG Node 中的角色？

**Matthias：** 我叫 Matthias Bertschy，法国人，住在日内瓦湖畔、靠近法国阿尔卑斯山的地方。我从 2017 年起就是 Kubernetes 贡献者，是 SIG Node 的 reviewer，也是 [Prow](https://docs.prow.k8s.io/docs/overview/) 的维护者。我在一家名为 [ARMO](https://www.armosec.io/) 的安全创业公司担任高级 Kubernetes 开发者，这家公司把 [Kubescape](https://www.cncf.io/projects/kubescape/) 捐赠给了 CNCF。

**Gunju：** 我叫 Gunju Kim，是 [NAVER](https://www.navercorp.com/naver/naverMain) 的软件工程师，专注于为搜索服务开发云平台。我从 2021 年起在业余时间参与 Kubernetes 项目。

**Sergey：** 我叫 Sergey Kanzhelev。我在 Kubernetes 和 [Google Kubernetes Engine](https://cloud.google.com/kubernetes-engine) 上工作了 3 年，做开源项目已经很多年了。我是 SIG Node 的主席。

## 理解 SIG Node

**Arpit：** 谢谢！能否向读者概述一下 SIG Node 在 Kubernetes 生态中的职责？

**M/G/S：** SIG Node 是 Kubernetes 里最早的 SIG 之一，如果不是最早的那一个的话。这个 SIG 负责 Kubernetes 与节点资源之间的所有交互，以及节点自身的维护。这个范围相当大，SIG 拥有 Kubernetes 代码库的很大一部分。正因为管辖范围这么宽，SIG Node 总是与其他 SIG（例如 SIG Network、SIG Storage 和 SIG Security）保持接触，Kubernetes 里几乎任何新特性和新进展都以某种方式涉及 SIG Node。

**Arpit：** SIG Node 如何为 Kubernetes 的性能和稳定性做贡献？

**M/G/S：** Kubernetes 运行在形状各异、规格不同的节点上，从硬件廉价的物理小 VM，到为 AI/ML 优化的大型 GPU 节点。节点可能连续在线数月，也可能是短命的——因为跑在云厂商的闲置算力上，随时会被抢占。

[`kubelet`](https://kubernetes.io/docs/concepts/architecture/#kubelet)——节点上的 Kubernetes agent——必须在所有这些环境中可靠工作。而 kubelet 操作的性能在今天正变得越来越重要。一方面，随着 Kubernetes 越来越多地被用于电信和零售环境的超小节点，它需要把资源占用压到尽可能小；另一方面，在每台节点都极其昂贵的 AI/ML 场景里，操作晚上一秒钟都可能明显改变计算的成本。

## 挑战与机会

**Arpit：** SIG Node 正在关注哪些即将到来的挑战和机会？

**M/G/S：** 随着 Kubernetes 进入生命的第二个十年，我们看到支持新工作负载类型的巨大需求，SIG Node 将在其中扮演重要角色。我们后面会聊到的 Sidecar KEP，就是更强调支持新工作负载类型的一个例子。

未来几年我们的关键挑战是：如何在保持创新的同时，维护现有场景的高质量和向后兼容性。SIG Node 将继续在 Kubernetes 中扮演核心角色。

**Arpit：** 那么 SIG Node 内部有没有让各位特别兴奋的、正在进行中的研究或开发方向？

**M/G/S：** 支持新的工作负载类型对我们来说是个迷人的领域。我们最近对 sidecar 容器的探索就是明证。Sidecar 提供了一种通用的方案，可以在不修改核心代码库的前提下增强应用功能。

**Arpit：** 在维护 SIG Node 的过程中，你们遇到过哪些挑战，又是如何克服的？

**M/G/S：** SIG Node 最大的挑战在于它的规模和收到的海量特性请求。我们鼓励更多人加入 reviewer 行列，也始终愿意改进流程、处理反馈。每个版本我们都会在 SIG Node 会议上开反馈环节，找出问题区域和待办事项。

**Arpit：** 有没有一些 SIG Node 正在密切关注或正在集成进 Kubernetes 的具体技术或进展？

**M/G/S：** 我们依赖的组件的进展，比如[容器运行时](https://kubernetes.io/docs/setup/production-environment/container-runtimes/)（例如 [containerd](https://containerd.io/) 和 [CRI-O](https://cri-o.io/)）以及操作系统特性，既是我们贡献的地方，也是我们密切留意的地方。举个例子，即将到来的 *cgroup v1* 废弃与移除，需要 Kubernetes 和 SIG Node 引导用户度过；containerd 也在发布 `2.0` 版本，移除了已废弃的特性，这同样会影响到 Kubernetes 用户。

**Arpit：** 能否分享一段你们在担任 SIG Node 维护者期间特别引以为豪的难忘经历或成就？

**Matthias：** 我觉得最好的时刻是我的第一个 KEP（引入 [`startupProbe`](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#container-probes)）终于毕业到 GA。我也很喜欢看到自己的贡献被贡献者每天使用，比如那个包含 GitHub 树哈希的评论——它让 LGTM 能在 squash commit 之后依然保留。

## Sidecar 容器

**Arpit：** 能否多介绍一些 sidecar 容器的概念，以及它在 Kubernetes 语境下的演进？

**M/G/S：** [sidecar 容器](https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/)的概念可以追溯到 2015 年，当时 Kubernetes 引入了组合容器的想法。这些额外的容器与主应用容器运行在同一个 Pod 里，被视为一种在不修改核心代码库的前提下扩展和增强应用功能的方式。sidecar 的早期采用者用自定义脚本和配置来管理它们，但这种做法在一致性和可扩展性上带来了挑战。

**Arpit：** 能否分享一些 sidecar 容器特别有用的具体用例或示例？

**M/G/S：** sidecar 容器是一个通用工具，可以用多种方式增强应用功能：

- **日志与监控：** sidecar 容器可以用于从主应用容器收集日志和指标，并发送到集中式的日志与监控系统。
- **流量过滤与路由：** sidecar 容器可以用于过滤和路由进出主应用容器的流量。
- **加密与解密：** sidecar 容器可以用于在主应用容器与外部服务之间流动的数据做加解密。
- **数据同步：** sidecar 容器可以用于在主应用容器与外部数据库或服务之间同步数据。
- **故障注入：** sidecar 容器可以用于向主应用容器注入故障，以测试其对失败的韧性。

> 💡 **译注**：为什么 sidecar 要「独立于主容器」而不是塞进主容器里？因为它们的生命周期和主容器不同——日志采集、代理这类容器需要在主容器退出之后继续工作，把缓冲区刷完、把连接优雅关闭。这正是后文要用 `restartPolicy: Always` 而不是普通「并排容器」的原因：只有 `Always` 才能让它在主容器结束之后仍然存活，而普通 sidecar 会跟着 Pod 一起被终止。

**Arpit：** 提案提到有些公司在使用打了 sidecar 功能补丁的 Kubernetes 分支。能否谈谈这个特性的采用程度和社区兴趣？

**M/G/S：** 虽然我们缺少衡量采用率的具体指标，但这个 KEP 已经引起了社区的显著兴趣，尤其是在 Istio 这样的服务网格厂商中间——它们积极参与了 alpha 测试阶段。这个 KEP 通过大量博客、访谈、演讲和 workshop 获得的曝光度，进一步说明了它广泛的吸引力。这个 KEP 回应了这样一种增长中的需求：在 Kubernetes Pod 的主容器之外提供额外能力，比如网络代理、日志系统和安全措施。社区也认识到为现有工作负载提供简便迁移路径的重要性，以推动这个特性的广泛采用。

**Arpit：** 有没有一些公司在生产中使用 sidecar 容器的值得注意的案例或成功故事？

**M/G/S：** 现在就期待生产环境的广泛采用还为时过早。1.29 版本自 2024 年 1 月 11 日起才在 Google Kubernetes Engine（GKE）上可用，而且关于如何通过通用注入器启用和有效使用它们，还需要全面的文档。Istio 这个流行的服务网格平台，也缺少开启原生 sidecar 的适当文档，这让开发者很难上手这个新特性。不过，随着原生 sidecar 支持走向成熟、文档逐步完善，我们可以预期这项技术在生产环境中会被更广泛地采用。

**Arpit：** 提案建议为 init 容器引入 `restartPolicy` 字段来表示 sidecar 功能。能否解释这个方案如何解决前面提到的挑战？

**M/G/S：** 为 init 容器引入 `restartPolicy` 字段的提案，通过利用现有基础设施、简化 sidecar 管理来应对上述挑战。这种做法避免给 Pod 规约新增字段，让规约保持可管理、不至于更加臃肿。借助现有的 init 容器机制，sidecar 可以在 Pod 启动期间与普通 init 容器一同运行，从而保证一致的初始化顺序。此外，把 sidecar init 容器的重启策略设为 `Always`，明确表达了即使主应用容器终止它们也会继续运行，使日志、监控这类需要持久化的服务能一直工作到工作负载结束。

**Arpit：** 为 init 容器引入 `restartPolicy` 字段会如何影响与现有 Kubernetes 配置的向后兼容性？

**M/G/S：** 为 init 容器引入 `restartPolicy` 字段将保持与现有 Kubernetes 配置的向后兼容性。现有 init 容器会像以前一样工作，新的 `restartPolicy` 字段只对显式标记为 sidecar 的 init 容器生效。这种做法确保现有应用与部署不会因为这个新特性而受干扰，同时提供了更简洁的方式来定义和管理 sidecar。

## 为 SIG Node 做贡献

**Arpit：** 对新成员、尤其是初学者来说，最好的贡献入口是哪里？

**M/G/S：** 新成员和初学者可以通过以下方式为 Sidecar KEP（Kubernetes Enhancement Proposal）做贡献：

- **提升认知：** 创作内容，突出 sidecar 的好处和用例。这能教育他人了解这个特性，并鼓励他们采用。
- **提供反馈：** 分享你使用 sidecar 的经验，无论是正面的还是负面的。这些反馈可以用来改进特性，让它更广泛可用。
- **分享你的用例：** 如果你在生产中使用 sidecar，把你的经验分享给他人。这有助于展示特性的真实价值，并鼓励他人采用。
- **改进文档：** 帮助澄清和扩充这个特性的文档。这能让其他人更容易理解和使用 sidecar。

除了 Sidecar KEP，SIG Node 还有很多其他地方需要更多贡献者：

- **测试覆盖：** SIG Node 一直在寻找改进 Kubernetes 组件测试覆盖的办法。
- **CI 维护：** SIG Node 维护着一套 e2e 测试，确保 Kubernetes 组件在各种场景下按预期工作。

## 结语

总而言之，SIG Node 是 Kubernetes 旅程中的基石，在云原生计算不断变化的格局中确保其可靠性与适应性。有了像 Matthias、Gunju 和 Sergey 这样专注的成员率先垂范，SIG Node 始终站在创新的前沿，推动 Kubernetes 走向新的天地。

本文是[原文](https://www.kubernetes.dev/blog/2024/06/20/sig-node-spotlight-2024)的镜像。

---

## 总结

- **SIG Node 的范围比名字听起来大得多**：它不只管 kubelet，而是 Kubernetes 与节点资源之间的所有交互，外加节点自身的维护，因此几乎每个新特性都会牵涉到它。
- **节点形态的两极分化才是性能压力的来源**：一端是电信/零售场景的超小节点要压缩资源占用，另一端是 AI/ML 的 GPU 节点上每秒钟都折算成钱，kubelet 的性能因此从「锦上添花」变成硬指标。
- **`restartPolicy: Always` 是一个精巧的复用**：不新增 Pod 字段、复用 init 容器的初始化顺序，同时让 sidecar 在主容器退出后继续运行，兼容性与语义一并拿到。
- **原生 sidecar 现在还不适合盲目上生产**：1.29 的 GKE 支持从 2024-01-11 才开始，Istio 的原生 sidecar 文档也还缺失，迁移前的验证成本不能省。
- **两个底层变更值得提前规划**：cgroup v1 的废弃与移除、containerd 2.0 移除已废弃特性，都会直接影响节点运行时，属于要在升级窗口前排期的项。
- **入门贡献不必从代码开始**：为 Sidecar KEP 写内容、给反馈、共享生产用例、改文档，都是被明确点名的高价值入口。

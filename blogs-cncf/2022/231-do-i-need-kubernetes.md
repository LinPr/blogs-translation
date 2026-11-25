# 我需要 Kubernetes 吗？

> 原文标题：Do I need Kubernetes?
> 原文链接：https://www.cncf.io/blog/2022/07/07/do-i-need-kubernetes/
> 发布日期：2022-07-07
> 原文作者：Dave Blakey

---

## 核心要点

- Kubernetes 的价值不在「跑容器」，而在把日志、冗余、扩缩容、安全这些能力从每个应用里搬到基础设施层，让应用本身变简单。
- Pod 与 Service 是它解决「模块化怎么落地」的两个基本构件：Pod 共享文件系统、内核命名空间与 IP，Service 负责发现、可观测、水平扩缩与负载均衡。
- 四个 Deployment Controller 能力直接省人力：扩缩容、状态可见性、部署暂停/恢复、版本更新与回滚。
- 三个对现代应用最值钱的部署操作：水平自动扩缩、滚动更新（可限制不可用与临时富余的 Pod 数）、金丝雀发布。
- 竞品各有适用面：Docker Swarm 与 Docker 运行时紧耦合、AWS ECS 对 AWS 用户更顺、Mesos + Marathon 不限容器。
- 唯一值得先答的问题：你是不是在构建并大规模运维容器化应用？如果构建的是单体且不打算改，Kubernetes 不会带来收益。

## 导读

这篇文章回答的是一个被过度简化的采购问题：到底该不该上 Kubernetes。作者没有从功能清单出发，而是从「复杂度放在哪里更划算」这个角度切入——Kubernetes 并不是让事情变简单，而是把复杂度从每个应用里搬到基础设施里，一次付清、多次复用。它也把最容易被忽略的边界说清楚了：这套交易只在你确实要以容器方式大规模交付时成立。读完你能拿到判断依据（三条自检）、它相比 Swarm / ECS / Mesos 的差异点，以及一个常被误读的问题的答案——「Kubernetes 很复杂」和「用 Kubernetes 部署很复杂」不是一回事。

---

Kubernetes 是一个流行的容器编排工具。但为什么这么多公司选择使用 Kubernetes，它又能为软件开发和 DevOps 团队带来什么好处？

本文会讲讲为什么这么多团队选择 Kubernetes，以及它为什么可能适合你。

## 为什么用 Kubernetes

### 构建模块化应用，让管理更容易

用容器加一层抽象来构建应用，会促成模块化的做法，让更小的团队也能更快地开发。

当你按容器部署来设计应用时，可以把应用拆成更小的部分：隔离依赖，用为特定功能优化过的小组件组合起来。

不过，单靠容器不足以让你部署和管理一个模块化的容器化应用。你还需要一套系统来集成和编排这些模块化部件。

这就是 Kubernetes 这类容器编排工具的用武之地。Kubernetes 通过 Pod 与 Service 来实现这一点。

#### 什么是 Kubernetes Pod？

Pod 通常是一组被当作单个应用来控制的容器。一个 Pod 内的容器共享文件系统、内核命名空间与一个 IP 地址。通过在一个 Pod 内共享资源，Kubernetes 不需要在每个容器镜像里塞入太多功能，分发更容易，镜像体积也更高效。

#### 什么是 Kubernetes Service？

Service 是一组执行相似功能的 Pod 的集合。Kubernetes 用户可以配置 Service，以获得易于发现、可观测、水平扩缩与负载均衡的能力。

> 💡 **译注**：为什么 Pod 要「共享 IP 与命名空间」而不是每个容器一个 IP？因为一旦同 Pod 内的容器共享网络命名空间，它们之间就可以用 `localhost` 通信，不需要服务发现、不需要跨节点网络策略——这正好是 sidecar 模式（日志采集、代理、mTLS）成立的前提。代价是 Pod 内无法真正按容器做网络隔离，所以不要把互不信任的进程塞进同一个 Pod。

### 大规模部署与更新软件

DevOps 方法加速了软件的构建、测试与发布流程。DevOps 的流行把重心从「管理基础设施」转向「管理软件如何大规模部署与更新」。多数基础设施框架不支持这种模式，但 Kubernetes 支持——部分是通过 Kubernetes Controller 实现的。

Kubernetes 用 Deployment Controller 简化复杂的管理任务，例如：

- **可扩缩性。** 跨 Pod 横向扩展，随时扩容或缩容。[了解如何设计可扩缩应用](https://www.snapt.net/blog/best-practices-for-building-scalable-applications)。
- **可见性。** 通过状态查询能力，识别已完成、进行中与失败的部署。
- **省时。** 随时暂停一个部署，之后再恢复。
- **版本控制。** 用更新的应用镜像版本更新已部署的 Pod；如果当前版本不稳定或不再适用，可回滚到更早的部署。

Kubernetes 简化了几个对现代应用开发者尤其有价值的特定部署操作，例如：

- **水平自动扩缩。** Kubernetes 用 autoscaler 自动设置一个 Deployment 中的 Pod 数量，通过监控指定资源的使用量（在既定上限内）来触发扩缩。
- **滚动更新。** Kubernetes 在一个 Deployment 的各 Pod 之间编排滚动更新。用户可以选择限制滚动更新期间允许不可用的 Pod 数量，以及允许临时存在的富余 Pod 数量。
- **金丝雀发布。** 用户可以用 Kubernetes 中的金丝雀部署模式在生产环境测试新版本。金丝雀部署让新版本与旧版本并行，只面向一小部分用户；如果稳定，新版本扩容、旧版本缩容。[进一步了解金丝雀与蓝绿部署中的负载均衡](https://www.snapt.net/blog/load-balancing-for-blue-green-rolling-and-canary-deployment)。

### 简化多样的基础设施

Kubernetes 帮助开发者应对在多种环境、多种设备类型、操作系统与配置下构建和部署应用的复杂度。

应用依赖每个环境的具体特性：环境越多，开发者要处理的依赖就越多。

- 你的网络架构决定性能。
- 各云厂商的构造决定编排手法。
- 不同的后端存储系统决定安全性与可靠性。

要维护覆盖所有这些组合的完整测试环境，代价高昂。使用 Kubernetes 这样的容器编排工具，你可以为每种场景生成不同的容器类型；你可以针对多个环境自动化并编排容器部署，从而更低成本、更快地满足每个环境的需求。

Kubernetes 让开发者不再那么依赖会显著影响软件开发的特定网络要求。它通过 Pod 与 Service 这类原生特性为容器提供核心能力，移除限制与基础设施锁定。

## Kubernetes 是最好的容器编排吗？

鉴于容器的流行程度，很多平台试图解决 Kubernetes 所解决的同一批问题，这并不令人意外。Kubernetes 在容器编排领域有很多竞争者。

### Kubernetes 的竞争者

每个 Kubernetes 竞争者都有可取之处，如果你需要容器编排，都值得研究一下：

- Docker Swarm
- AWS EC2 Container Service (ECS)
- Apache Mesos with Marathon
- HashiCorp 的 Nomad

### Kubernetes vs Docker Swarm 等

- Docker Swarm 与 Docker 运行时紧密捆绑，用户可以从 Docker 平滑过渡到 Swarm。
- AWS 用户使用 AWS ECS 比用 Kubernetes 更容易。
- Mesos 配合 Marathon 不局限于容器，可以部署任何类型的应用。

### Kubernetes 的不同在哪？

Kubernetes 的不同之处在于，它的集群可以跑在 AWS、Azure 与 Google 的服务上，同时还能跨越内部服务器。

Kubernetes 相比其他容器编排平台的优势在于它支持的应用类型很广。只要一个应用能跑在容器里，它就应该能在 Kubernetes 上跑得很好。

Kubernetes 不规定应用框架、不限制支持的语言运行时、不只服务于 12-factor 应用，也不区分「app」与「service」。它支持多种工作负载，包括无状态、有状态与数据处理类工作负载，这意味着它适用于大型组织可能需要的每一种应用。

这种极大的灵活性让 Kubernetes 用户能跟上现代软件开发的要求。没有 Kubernetes，团队往往被迫自己写脚本实现软件部署、扩缩与更新流程，有些组织甚至雇大团队专门做这些事。Kubernetes 让我们能从容器中得到最大收益，并[构建可在任何地方运行的云原生应用](https://www.snapt.net/blog/8-steps-to-becoming-cloud-native)，不受特定云厂商要求的束缚。平台无关、[云中立](https://www.snapt.net/content-hub/solution-briefs/cloud-neutrality)的部署，是开发者期待已久的。

## 为什么 Kubernetes 这么复杂？

Kubernetes 常被指摘过于复杂。但应用基础设施复杂，并不必然意味着整体部署流程更复杂——而这正是 Kubernetes 试图取得的平衡。

Kubernetes 把复杂度从应用搬进了应用基础设施。它处理日志、冗余、扩缩容与安全这些否则要在每个应用里各实现一遍的功能。当 Kubernetes 在基础设施层承担了大部分复杂度，你的应用就可以更简单，从而开发更快、维护更容易。

Snapt Nova 为公有云中的 Kubernetes ingress 提供按需的动态负载均衡与安全能力，大幅降低管理这一关键接口的复杂度。[阅读我们的数据手册，了解更多关于 Snapt Nova 与 Kubernetes 的信息](https://www.snapt.net/content-hub/snapt-nova-kubernetes-datasheet)。

## 我应该用 Kubernetes 吗？

一如既往，要看情况。如果你构建和部署的是单体应用，并且没有改变它的计划，Kubernetes 不会给你带来任何收益。如果你承担不起采用新架构与新平台的成本，或者承担不起学习新框架及相关技能的成本，Kubernetes 可能不适合你。

但如果你现在就在用容器构建应用，或者计划这么做，并且打算大规模部署和管理这些应用，那你就应该考虑容器编排。

Kubernetes 之所以受欢迎，是因为它的灵活性、[开源](https://www.snapt.net/glossary/what-is-open-source)与广泛的社区支持。

如果你需要一个垂直集成度更高、或有大企业内部支持的平台，你可以考虑替代方案。

下图把这套取舍画成两条对照清单——左侧是 Kubernetes 真正能兑现收益的场景，右侧是它只会增加负担的场景：

{{< figure src="/images/posts/cncf/231-do-i-need-kubernetes/01-adoption-compare.svg" caption="是否采用 Kubernetes 的判据：交易成立的前提是「已容器化 + 要大规模交付」，复杂度被搬进基础设施层才能被反复复用；单体应用且无改造计划时，这笔交易不成立。" >}}

> 💡 **译注**：注意「Kubernetes 很复杂」这个说法偷换了一次主语。复杂的从来不是部署动作本身——`kubectl apply` 一行就能上线；复杂的是**要维护的那套抽象**：网络插件、Ingress 控制器、存储类、RBAC、升级节奏，这些是平台团队一次性建成、全体应用复用的成本。所以真正的判断标准不是「我的应用复杂不复杂」，而是「我有没有足够多的应用来分摊这套固定成本」。应用数量少时，固定成本摊不开，这才是它不划算的数学原因。

## 结论

容器是应用部署的未来，这一点很清楚。选对工具的团队会抓住云原生开发带来的机会。我们并不是说 Kubernetes 是万能的解法——但它之所以在开发与 DevOps 团队中如此受欢迎，是有原因的。

---

## 总结

- **核心交易**：Kubernetes 把日志、冗余、扩缩容、安全从「每个应用各做一遍」变成「基础设施做一次」，换来更简单的应用与更快的迭代。
- **三个判断问题**：是否已在用容器构建应用？是否计划大规模部署与运维？是否承担得起新架构与新技能的学习成本？三者缺一，收益就会被成本吃掉。
- **明确不适用**：单体应用且无改造计划、或者无力支付架构迁移与学习成本的团队，采用后得不到收益。
- **与其他方案的差异点**：Kubernetes 的关键优势是跨云 + 跨内部服务器、且对应用形态（无状态/有状态/数据处理、语言、框架）几乎不设限；Swarm 胜在与 Docker 平滑衔接，ECS 胜在 AWS 内顺手，Mesos + Marathon 胜在不限于容器。
- **容易踩的坑**：把「Kubernetes 复杂」当成拒绝理由，或反过来把「上了 Kubernetes」当成架构改造的终点——真正的分界线是有没有足够多的应用来分摊那套平台固定成本。

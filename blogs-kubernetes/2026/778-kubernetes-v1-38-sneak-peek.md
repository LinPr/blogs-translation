# Kubernetes v1.38 前瞻

> 原文标题：Kubernetes v1.38 Sneak Peek
> 原文链接：https://kubernetes.io/blog/2026/11/23/kubernetes-v1-38-sneak-peek
> 发布日期：2026-11-23
> 原文作者：Aaron Braundmeier、Arsh Sharma、Kirti Goyal、Omar Nasser、Sayan Chowdhury、Urvashi Choubey

---

## 核心要点

- kubectl 在 v1.38 中移除 `KUBECTL_REMOTE_COMMAND_WEBSOCKETS` 与 `KUBECTL_PORT_FORWARD_WEBSOCKETS` 两个环境变量：此后 `exec`、`attach`、`cp`、`port-forward` 一律 WebSocket 优先、必要时回退 SPDY，脚本里设了也无效。
- kuberc 预计在 v1.38 转 GA，新的 `kubectl.config.k8s.io/v1` 不再有 `name` 字段（它自 v1.36 起就已弃用，只是 `command` 的别名），白名单条目必须在升级前改成 `command`。
- 破坏性变更：kubelet 默认不再接受 `cgroupDriver` 配置，改为启动时通过 CRI 的 `RuntimeConfig` RPC 向容器运行时查询；运行时必须**先于** kubelet 启动，否则 kubelet 重试后直接退出，连节点都不会注册。
- Pod 级资源在 v1.38 转 GA，同时改变 `LimitedSwap` 语义：Pod 级 memory request 等于 limit 时，该 Pod 及其所有容器都分不到任何 swap，即使容器级 request 更低。
- `ExcludeAdmissionWebhookVirtualResources` 自 v1.37 起默认开启，准入 webhook 不再收到 TokenReview、SubjectAccessReview 等 6 类虚拟资源的请求；关掉门控只是临时方案，转稳定后会被锁定。
- kuberc、Pod 级资源、DRA 可分区设备三项预计在 v1.38 转 GA；EvictionRequest API 以 alpha 引入，v1.38 计划于 2026 年 12 月 16 日发布。

## 导读

距 Kubernetes v1.38 计划发布日（2026 年 12 月 16 日）还有不到一个月，发布团队照例把会影响现有集群的变更提前摊开。这一版的弃用清单很短——两个 kubectl 环境变量、kuberc 的一个字段，但有一条真正会挡住升级的破坏性变更：kubelet 不再自己决定 cgroup driver，而是必须启动时去问运行时。与此同时，kuberc、Pod 级资源、DRA 可分区设备三项转 GA，而 Pod 级资源转 GA 还顺带改了 `LimitedSwap` 的算法，依赖 swap 的工作负载要重新核对。读完这篇你能判断自己的节点、脚本和 webhook 配置是否会踩线，以及升级前该做哪些动作。

---

随着 Kubernetes v1.38 的发布日临近，项目也在持续演进：为了让项目整体更健康，一些特性可能被弃用、移除，或替换成更好的方案。本文梳理了 v1.38 计划中的部分变更，发布团队认为这些内容值得你关注，以便继续维护好 Kubernetes 环境、跟上最新变化。下文所列信息基于 v1.38 的当前状态，在正式发布前仍可能变化。

## Kubernetes v1.38 的弃用与移除

### kubectl：关闭 WebSocket 的环境变量被移除

`kubectl` 自 v1.30 起对 `kubectl exec`、`attach` 和 `cp` 默认使用 WebSocket 而不是 SPDY，自 v1.31 起 `kubectl port-forward` 也是如此。`KUBECTL_REMOTE_COMMAND_WEBSOCKETS` 和 `KUBECTL_PORT_FORWARD_WEBSOCKETS` 两个环境变量可以让你把这一行为关掉。这两个变量将在 v1.38 中被移除。此后 `kubectl` 会始终优先尝试 WebSocket，需要时回退到 SPDY（与当前的默认行为一致）。如果你的脚本或 CI 环境设置了其中任意一个变量，现在就可以删掉，因为它们不会再有任何效果。

要了解更多，参见 [KEP-4006: Transition from SPDY to WebSockets](https://kubernetes.dev/resources/keps/4006)。

> 💡 **译注**：为什么不干脆把 SPDY 也删掉？因为 `kubectl` 的版本允许比集群高，一个 1.38 的 `kubectl` 完全可能连到 1.36 的 API server，或者穿过只支持 HTTP/1.1 升级、不支持 WebSocket 的中间代理。保留「WebSocket 优先、SPDY 兜底」是为了这条兼容路径，而环境变量是另一回事：它只是把默认顺序倒过来的临时开关，长期留着等于让两套流式传输路径永远都需要测试和维护。所以移除的是开关，不是回退能力。

### kubectl：kuberc 凭据插件白名单条目去掉 `name`

`kuberc` 文件把 kubectl 的用户偏好与 kubeconfig 中的集群凭据分开保存，其中包含一份「`kubectl` 允许运行的凭据插件」白名单。在 Beta 的 `kubectl.config.k8s.io/v1beta1` API 中，白名单条目可以用 `name` 作为 `command` 的别名。`name` 字段（而不是 `command`）自 v1.36 起已弃用。

随着 `kuberc` 预计在 v1.38 转为稳定，新的 `kubectl.config.k8s.io/v1` API 将不再包含 `name`。如果你的白名单条目中用了 `name`，现在就把它改成 `command`。

要了解更多，参见 [KEP-3104: Separate kubectl user preferences from cluster configs](https://kubernetes.dev/resources/keps/3104)。

## 仍在推进的重大变更

### cgroup v1 支持将在未来移除

对 cgroup v1 的支持正在逐步退出。自 v1.35 起，在使用 cgroup v1 的节点上，除非在 kubelet 配置中设置 `failCgroupV1: false`，否则 kubelet 会启动失败。该选项在 v1.38 中仍然可用，但应当作短期补救看待——对 cgroup v1 的支持计划在未来的某个版本中移除。如果你还没开始，请规划向 [cgroup v2](https://kubernetes.io/docs/concepts/architecture/cgroups/) 的迁移。

要了解更多，参见 [KEP-5573: Remove cgroup v1 support](https://kubernetes.dev/resources/keps/5573)。

### 准入 webhook 不再收到认证与授权审查请求

自 v1.37 起，`ExcludeAdmissionWebhookVirtualResources` 特性门控已默认开启。开启后，validating 和 mutating 准入 webhook 不再收到针对 TokenReview、SelfSubjectReview、SubjectAccessReview、SelfSubjectAccessReview、LocalSubjectAccessReview 或 SelfSubjectRulesReview 的（虚拟）写请求。创建或更新 webhook 配置时，如果其规则指定了这些资源之一，会返回一条弃用告警；API server 启动时也会记录所有已存在的受影响配置。

如果你依赖 webhook 看到这些请求，眼下可以关掉该特性门控，但要注意：该特性转稳定时，门控计划被锁定为开启。

要了解更多，参见 [KEP-5793: Manifest Based Admission Control Config](https://kubernetes.dev/resources/keps/5793)。

> 💡 **译注**：这 6 个 Review 资源是「虚拟资源」——它们不落 etcd，只是 API server 提供的认证/授权判定入口，创建一次就等于问一句「这个身份能不能做这件事」。而准入 webhook 本身就位于鉴权之后，一个 webhook 如果为了判断请求而自己去创建 SubjectAccessReview，这个 create 又会走一遍完整的准入链，于是形成「准入触发鉴权、鉴权再触发准入」的递归与放大；同时 webhook 也顺带能看到集群里每一次鉴权判定的细节，既有延迟成本也有权限暴露面。把虚拟资源从准入链里摘出去，是切断这条回路，而不是削弱 webhook 的能力。

## Kubernetes v1.38 的破坏性变更

### 容器运行时必须上报 cgroup driver

在 v1.37 及更早的受支持版本中，kubelet 提供了一套遗留机制来配置 cgroup driver。现代的做法是通过 CRI 的 `RuntimeConfig` RPC，由它上报容器运行时建议使用的 cgroup driver。在 v1.38 中，kubelet 默认不再允许这套遗留配置机制：它既被弃用，也不再可用，除非你显式重新启用。

其结果是，v1.38 的节点实质上要求容器运行时在 kubelet 启动**之前**就已经在运行（这样才能查到期望的 cgroup driver）；如果 kubelet 在重试之后仍无法从运行时取到 cgroup driver，它会在注册节点之前就以错误退出。

作为本次发布的一部分，kubelet 配置文件中的 `cgroupDriver` 字段将被弃用。不只是指定该字段会被弃用——除非你通过启用（临时的）`LegacyCgroupDriverFallback` 特性门控重新激活遗留机制，否则 kubelet 实际上会直接拒绝它。kubeadm 也不再默认把 `cgroupDriver` 设为 `systemd`，如果运行时不支持该 RPC，它的预检会报错。如果你的节点上跑着较旧的、不兼容的容器运行时，应遵循 v1.38 官方发布说明中关于如何升级的指引。

![v1.38 的节点启动顺序变了：kubelet 不再从自己的配置文件里读 cgroup driver，而是在启动时调用 CRI 的 RuntimeConfig RPC 向运行时索取，因此运行时必须先起来；重试仍拿不到就直接退出，不会带着错误的 cgroup driver 注册节点。](/images/posts/kubernetes/778-kubernetes-v1-38-sneak-peek/01-cgroup-driver.svg)

要了解更多，参见 [KEP-4033: Discover cgroup driver from CRI](https://kubernetes.dev/resources/keps/4033) 和 [kubernetes/kubernetes#136731](https://github.com/kubernetes/kubernetes/pull/136731)。

> 💡 **译注**：cgroup driver 不是随便一个偏好项，它决定 kubelet 和容器运行时用哪套方式在 cgroup 树里创建、挂载和记账——`systemd` 由 systemd 管理层级，`cgroupfs` 直接写文件系统。两者不一致时，容器会落在 kubelet 看不见的另一棵子树里，资源限制、QoS 分级和驱逐时的用量统计全部失真，最终表现为节点资源莫名耗尽。于是一个很自然的推论是：谁真正创建 cgroup，就该由谁说了算，所以「运行时上报、kubelet 采用」比「kubelet 配置、运行时配合」更可靠；代价是启动顺序被反过来约束了，而且 kubelet 宁可退出也不愿用猜出来的 driver 上线。

### Pod 级资源：`LimitedSwap` 节点上的 swap 行为变化

如果你在 Linux 节点上使用 Pod 级资源，节点使用 cgroup v2 且配置为 `LimitedSwap`，那么 v1.38 的 kubelet 将开始依据 Pod 的 Pod 级内存设置来施加 swap 限额。这意味着 Pod 级 memory request 等于 memory limit 的 Pod 将完全得不到 swap（Pod 本身及其每个容器都是如此），即使其中某个容器把 memory request 设得比自己的 limit 低。升级前请检查所有依赖 swap 的工作负载，并务必阅读 v1.38 官方发布说明中的详细建议。

要了解更多，参见 [KEP-2837: Pod Level Resource Specifications](https://kubernetes.dev/resources/keps/2837)。

> 💡 **译注**：`LimitedSwap` 的语义是「容器能用的 swap 随 request 与 limit 的差距缩放」，request 越接近 limit，可用的 swap 越少，两者相等就是 0。Pod 级资源把 request/limit 提到了 Pod 这一层，v1.38 起 kubelet 就按 Pod 级的值来算，于是会出现反直觉的结果：只要 Pod 级 request 等于 limit，即使某个容器自己把 request 调低，整棵子树也还是拿不到 swap。对把 swap 当内存超卖缓冲的工作负载（尤其是内存峰值不可预测的 JVM、Node.js 服务），这条要在升级前实测。

## Kubernetes v1.38 的重点增强

下列增强很可能包含在即将发布的 v1.38 中。这不是承诺，发布内容仍可能变化。

### kubectl 用户偏好（kuberc）转稳定

kuberc 是 kubectl 独立的用户偏好配置文件，可用来存放别名、默认选项和凭据插件策略，预计在 v1.38 转为稳定。

要了解更多，请阅读 [Kubectl user preferences (kuberc)](https://kubernetes.io/docs/reference/kubectl/kuberc/)，或参见 [KEP-3104: Separate kubectl user preferences from cluster configs](https://kubernetes.dev/resources/keps/3104)。

### Pod 级资源转稳定

Pod 级资源允许你为整个 Pod 设置 CPU、内存和 hugepages 的 request 与 limit，预计在 v1.38 转为稳定。如果你运行使用 `LimitedSwap` 的 Linux 节点，升级前请先看上文的「Pod 级资源：`LimitedSwap` 节点上的 swap 行为变化」一节。

要了解更多，请阅读 [Assign Pod-level CPU and memory resources](https://kubernetes.io/docs/tasks/configure-pod-container/assign-pod-level-resources/)，或参见 [KEP-2837: Pod Level Resource Specifications](https://kubernetes.dev/resources/keps/2837)。

### DRA 对可分区设备的支持转稳定

可分区设备（Partitionable devices）让 [Dynamic Resource Allocation](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/)（DRA）驱动既能把一块设备（比如 GPU）作为整体对外提供，也能把它拆成更小的分区提供，调度器只会分配能装进同一块物理设备的组合。该特性预计在 v1.38 转为稳定，`DRAPartitionableDevices` 特性门控随后会被锁定为开启。

要了解更多，请阅读 [Partitionable devices](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-features/#partitionable-devices)，或参见 [KEP-4815: DRA: Add support for partitionable devices](https://kubernetes.dev/resources/keps/4815)。

### EvictionRequest API（alpha）

驱逐一个 Pod 并不总是简单地终止它。有些应用可能正处在重要工作的中间，比如数据迁移或清理，不给准备时间就终止会造成中断。

EvictionRequest API 引入了一种更有协调性的 Pod 驱逐方式。它给应用和控制器留出在 Pod 被驱逐之前做准备的时间。例如，当某个节点需要 drain，或某个 Pod 需要迁移到另一个节点时，控制器可以创建一个 EvictionRequest，用来表示这个 Pod 需要被驱逐。

驱逐请求控制器会与为该 Pod 配置的 responder 协调。这些 responder 可以执行应用特定的任务，比如完成正在进行的工作、清理资源，或在 Pod 被终止前迁移数据。

如果没有可用的自定义 responder，或者 responder 没有走完流程，Kubernetes 可以回退到现有的 API 发起的驱逐机制，该机制继续遵守 PodDisruptionBudget（PDB）。EvictionRequest API 并不取代 PDB。它给应用一个参与驱逐过程的机会。

![EvictionRequest 把「驱逐」从一次 SIGTERM 变成一段有协商的过程：控制器为 Pod 创建驱逐请求，eviction controller 依次协调 Pod 上配置的 responder 做收尾，最后才终止 Pod；没有 responder 或协调超时则回退到原本的 API 发起的驱逐，PDB 依然生效。](/images/posts/kubernetes/778-kubernetes-v1-38-sneak-peek/02-evictionrequest.svg)

由于这是 alpha 特性，你需要启用 `EvictionRequestAPI` 特性门控**和**相关的 alpha API group。等 v1.38 的发布说明和文档就绪后，查阅它们以确认具体要求。

要了解更多，参见 [KEP-4563: EvictionRequest API](https://kubernetes.dev/resources/keps/4563)。

> 💡 **译注**：PDB 回答的是「这一刻能不能驱逐」（`disruptionsAllowed` 还剩多少），但它管不到「驱逐会不会让应用来不及收尾」——PDB 一放行，Pod 就收到 SIGTERM，剩下的只有 `terminationGracePeriodSeconds` 这点固定窗口，而且超时就 SIGKILL。EvictionRequest 补的正是这一段：把「应用自己说什么时候可以走」变成 API 里的一等公民。它和 PDB 是正交的，所以原文特意强调不取代 PDB——真正决定「允不允许打断」的仍然是 PDB，EvictionRequest 只决定「怎么把打断做得体面」。

## 想了解更多？

新特性和弃用变更也会在 Kubernetes 发布说明中公布。我们会在 [Kubernetes v1.38](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.38.md) 的 CHANGELOG 中正式公布该版本的新内容。

Kubernetes v1.38 计划于 **2026 年 12 月 16 日（星期三）** 发布。敬请关注后续更新！

你可以在以下版本的发布说明中查看变更公告：

- [Kubernetes v1.37](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.37.md)
- [Kubernetes v1.36](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.36.md)
- [Kubernetes v1.35](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.35.md)

## 参与其中

参与 Kubernetes 最简单的方式，是加入众多[特别兴趣小组](https://kubernetes.dev/community/community-groups/sigs/)（SIG）中与你兴趣相符的那一个。

如果你不知道从哪里开始，可以参加我们每月的[新贡献者导引](https://www.kubernetes.dev/docs/orientation/)活动，我们会向社区讲解项目如何组织，并指导你完成对项目的第一次贡献。

- 阅读更多关于如何成为 [Kubernetes 贡献者](https://www.kubernetes.dev/docs/guide/)的内容
- 在我们的[博客](https://kubernetes.io/blog/)上阅读更多 Kubernetes 的动向
- 加入我们的 [Slack](https://slack.k8s.io/)
- 在 [X](https://x.com/kubernetesio) 上关注我们
- 在 [LinkedIn](https://www.linkedin.com/company/kubernetes/) 上关注我们
- 在 [Bluesky](https://bsky.app/profile/kubernetes.io) 上关注我们，获取最新更新
- 在 [Discuss](https://discuss.kubernetes.io/) 上参与社区讨论
- 在 [Stack Overflow](https://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 分享你的 [Kubernetes 最终用户故事](https://www.cncf.io/case-studies/)
- 了解更多关于 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)的信息

---

## 总结

- **弃用清单很短，但动手成本不为零**：v1.38 移除两个 kubectl WebSocket 开关、去掉 kuberc 白名单条目的 `name` 别名；前者删掉即可，后者必须在升级前把 `name` 改成 `command`，属于会直接报错的配置变更。
- **升级的真正门槛是 cgroup driver**：kubelet 默认拒绝 `cgroupDriver` 字段，改为通过 CRI `RuntimeConfig` 向运行时查询，运行时必须先于 kubelet 启动。老运行时、以及「先起 kubelet 再起容器运行时」的启动顺序（含 kubeadm 生成的旧配置）都要提前处理，临时回退手段是 `LegacyCgroupDriverFallback` 门控。
- **Pod 级资源转 GA 带来语义变化**：`LimitedSwap` 节点上按 Pod 级 request/limit 计算 swap，Pod 级 request 等于 limit 即完全无 swap；依赖 swap 缓冲的工作负载要先在测试集群验证内存峰值。
- **DRA 可分区设备转 GA**：`DRAPartitionableDevices` 将锁定开启，GPU 这类设备可以按分区申请，调度器只接受能装进同一块物理设备的组合。
- **EvictionRequest 是加能力而不是换机制**：它以 alpha（需同时开启 `EvictionRequestAPI` 门控与 alpha API group）引入，为应用争取驱逐前的准备窗口；没有 responder 或协调失败就回退到原有的 API 发起的驱逐，PDB 仍然生效。

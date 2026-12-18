# Kubernetes v1.35：Timbernetes（世界树版本）

> 原文标题：Kubernetes v1.35: Timbernetes (The World Tree Release)
> 原文链接：https://kubernetes.io/blog/2025/12/17/kubernetes-v1-35-release/
> 发布日期：2025-12-17
> 原文作者：Kubernetes v1.35 Release Team

---

## 核心要点

- v1.35 包含 60 项增强，其中 17 项晋级 Stable、19 项进入 Beta、22 项进入 Alpha。
- Pod 资源的**原地更新**（CPU / memory 的 requests 与 limits）正式 GA，垂直扩容不再需要重建 Pod。
- 用于工作负载身份的 **Pod 证书**进入 Beta：`kubelet` 生成密钥、通过 PodCertificateRequest 申请证书，可直接走纯 mTLS。
- 破坏性变更集中在三处：**cgroup v1 支持移除**（老发行版上 `kubelet` 直接起不来）、`kube-proxy` 的 `ipvs` 模式弃用、containerd 1.X 支持到此为止。
- Ingress NGINX 宣布退役，只维护到 **2026 年 3 月**，之后归档，官方推荐迁移到 Gateway API。
- 本周期 14 周，Kubernetes 收到 **85 家公司、419 位个人**的贡献；扩大到整个云原生生态是 281 家公司、1769 位贡献者。

## 导读

这是一份发布公告，也是一份「升级前该知道什么」的清单。它先讲发布主题与三个精选亮点（原地调整 Pod 资源 GA、Pod 证书 Beta、节点声明特性 Alpha），然后按 Stable / Beta / Alpha 三档列出值得关注的变化，最后是弃用与移除、发布团队、项目速度数据。读完之后你应该能判断：升级到 v1.35，哪些默认行为会变、哪些开关要提前打开、哪些节点必须先动。

---

与之前的版本一样，Kubernetes v1.35 的发布带来了新的稳定、Beta 和 Alpha 特性。高质量版本的持续交付，印证了我们开发周期的强度和社区充满活力的支持。

本版本共包含 60 项增强，其中 17 项晋级 Stable、19 项进入 Beta、22 项进入 Alpha。

这个版本里还有一些[弃用与移除](#v135-中的晋级弃用与移除)，请务必读到那一节。

![v1.35 的 60 项增强按成熟度分三档：17 项 Stable 对所有人默认可用，19 项 Beta 默认开启但仍可关闭，22 项 Alpha 需显式开启特性门控。](/images/posts/kubernetes/687-kubernetes-v1-35-release/01-enhancements.svg)

## 发布主题与徽标

2025 年始于 Octarine: The Color of Magic（v1.33）的微光，又乘着 Of Wind & Will（v1.34）的阵风前行。我们在年末把手搭上了世界树——灵感来自 Yggdrasil，那棵把诸多领域系在一起的生之树。像任何一棵大树，Kubernetes 一圈一圈、一个版本一个版本地生长，被全球社区的照料塑造。

树的中心是环绕地球的 Kubernetes 车轮，而支撑它的根基，是那些始终在场的维护者、贡献者和用户。在工作日之外、在生活变迁之间、在稳定的开源治理之中，他们修剪旧 API、嫁接新特性，让世界上最大的开源项目之一保持健康。

三只松鼠守卫着这棵树：一个手持 LGTM 卷轴的法师，属于评审者；一个拿着斧头和 Kubernetes 盾牌的战士，属于切出新枝的发布团队；一个提着灯笼的游荡者，属于那些为黑暗的 issue 队列带来光的 triager。

它们共同代表着一支远为庞大的冒险队伍。Kubernetes v1.35 为世界树添上又一道年轮——一道由许多双手、许多条路径、以及一个枝更高而根更深的社区共同刻下的新痕。

## 重点更新聚焦

Kubernetes v1.35 塞满了新特性和改进。以下是发布团队想重点介绍的一小部分更新。

### Stable：Pod 资源的原地更新

Kubernetes 已把 Pod 资源的原地更新晋级为正式可用（GA）。该特性允许用户在不重启 Pod 或容器的情况下调整 CPU 与内存资源。此前，这类修改必须重建 Pod，可能打断工作负载，对状态型或批处理应用尤其糟糕。更早的 Kubernetes 版本只允许变更既有 Pod 的基础设施资源配置（requests 和 limits）。新的原地能力让垂直扩容更平滑、不中断，提升效率，也能简化开发。

这项工作属于 [KEP #1287](https://kep.k8s.io/1287)，由 SIG Node 主导。

### Beta：用于工作负载身份与安全的 Pod 证书

此前，把证书投递给 Pod 需要外部控制器（cert-manager、SPIFFE/SPIRE）、CRD 编排和 Secret 管理，轮转还得靠 sidecar 或 init container。Kubernetes v1.35 带来原生的工作负载身份，并自动轮转证书，大幅简化服务网格与零信任架构。

现在，`kubelet` 生成密钥、通过 PodCertificateRequest 申请证书，并把凭据包直接写进 Pod 的文件系统。`kube-apiserver` 在准入阶段强制校验节点限制，消除了第三方签名者最常见的坑：不小心越过节点隔离边界。这让签发路径上不再需要 bearer token，可以走纯 mTLS 流程。

这项工作属于 [KEP #4317](https://kep.k8s.io/4317)，由 SIG Auth 主导。

### Alpha：节点在调度前声明自身特性

当控制面已开启新特性、而节点落后于控制面时（Kubernetes 的版本偏差策略允许这种状态），调度器可能把需要这些特性的 Pod 放到不兼容的旧节点上。节点声明特性（node-declaration features）框架允许节点声明自己支持哪些 Kubernetes 特性。开启这个 Alpha 特性后，Node 会上报它支持的特性，并通过新的 `.status.declaredFeatures` 字段把信息发布到控制面。随后，`kube-scheduler`、准入控制器和第三方组件都能使用这些声明。例如，你可以施加调度与 API 校验约束，确保 Pod 只运行在兼容的节点上。

这项工作属于 [KEP #5328](https://kep.k8s.io/5328)，由 SIG Node 主导。

> 💡 **译注**：这条特性解决的是**版本偏差（version skew）**留下的真实空档。Kubernetes 允许 kubelet 比 apiserver 落后若干个小版本，因此「控制面已经知道某个特性」并不等于「每个节点都实现了它」。在 v1.35 之前，这种错配只能在 Pod 跑到节点上失败时才发现（比如 Pod 用了新的字段，kubelet 不认识，Pod 卡住或报错）；声明式特性把判断提前到调度与准入阶段，失败从「运行时的谜题」变成「可预期的拒绝」。

## 晋级 Stable 的特性

*以下是 v1.35 发布后成为 Stable 的一部分改进。*

### PreferSameNode 流量分发

Service 的 `trafficDistribution` 字段已更新，为流量路由提供更明确的控制。新增的 `PreferSameNode` 选项让 Service 在本地节点上有可用 endpoint 时严格优先本地，否则回退到远端 endpoint。

同时，既有的 `PreferClose` 选项被更名为 `PreferSameZone`。这个改动让 API 自解释：它明确表示流量优先落在当前可用区内。`PreferClose` 为向后兼容而保留，但 `PreferSameZone` 现在是区域级路由的标准名，从而把节点级与区域级偏好清晰区分开。

这项工作属于 [KEP #3015](https://kep.k8s.io/3015)，由 SIG Network 主导。

### Job API 的 managed-by 机制

Job API 现在包含 `managedBy` 字段，允许外部控制器接管 Job 的状态同步。该特性在 Kubernetes v1.35 晋级 Stable，主要由 [MultiKueue](https://github.com/kubernetes-sigs/kueue/tree/main/keps/693-multikueue) 驱动——这是一个多集群分发系统，在管理集群创建的 Job 会被镜像到 Worker 集群执行，状态变更再回传。要支持这条路径，内置 Job controller 必须不插手某个特定 Job，好让 Kueue controller 接管状态更新。

目标是让 Job 同步得以干净地委托给另一个控制器。它并不打算向该控制器传递自定义参数，也不打算修改 CronJob 的并发策略。

这项工作属于 [KEP #4368](https://kep.k8s.io/4368)，由 SIG Apps 主导。

### 用 `.metadata.generation` 可靠追踪 Pod 更新

历史上，Pod API 缺少 Deployment 等其他 Kubernetes 对象都有的 `metadata.generation` 字段。因为缺了它，控制器和用户没有办法可靠地验证 `kubelet` 是否真的处理了 Pod spec 的最新变更。这种歧义对[原地垂直扩容](#stablepod-资源的原地更新)这类特性尤其麻烦：你很难知道一次资源调整请求究竟何时生效。

Kubernetes v1.33 以 Alpha 形式为 Pod 增加了 `.metadata.generation` 字段。该字段在 v1.35 的 Pod API 中转为 Stable，这意味着 Pod 的 `spec` 每次更新，`.metadata.generation` 的值就会递增。作为这项改进的一部分，Pod API 还新增了 `.status.observedGeneration` 字段，报告 `kubelet` 已成功看到并处理的 generation。Pod condition 也各自带有独立的 `observedGeneration` 字段，客户端可以上报和/或观察。

由于该特性在 v1.35 晋级 Stable，所有工作负载都能用上。

这项工作属于 [KEP #5067](https://kep.k8s.io/5067)，由 SIG Node 主导。

### 拓扑管理器可配置的 NUMA 节点上限

[拓扑管理器](https://kubernetes.io/docs/concepts/policy/node-resource-managers/)过去硬编码了最多支持 8 个 NUMA 节点，以避免亲和性计算时的状态爆炸。（这里有个重要细节：*NUMA node* 和 Kubernetes API 里的 Node 不是一回事。）这个 NUMA 节点数上限，让 Kubernetes 无法充分利用现代高端服务器——这类服务器的 CPU 架构越来越多地带有超过 8 个 NUMA 节点。

Kubernetes v1.31 为拓扑管理器策略配置引入了新的 **Beta** 选项 `max-allowable-numa-nodes`。在 Kubernetes v1.35 中该选项转为 Stable。开启它的集群管理员可以使用超过 8 个 NUMA 节点的服务器。

配置项虽然稳定了，但 Kubernetes 社区清楚大型 NUMA 主机上的性能表现不佳，并有一个[提案增强](https://kep.k8s.io/5726)（KEP-5726）旨在改进它。想了解更多，请阅读[在节点上控制拓扑管理策略](https://kubernetes.io/docs/tasks/administer-cluster/topology-manager/)。

这项工作属于 [KEP #4622](https://kep.k8s.io/4622)，由 SIG Node 主导。

## 进入 Beta 的新特性

*以下是 v1.35 发布后进入 Beta 的一部分改进。*

### 通过 Downward API 暴露节点拓扑标签

在 Pod 内部访问 region、zone 这类节点拓扑信息，通常需要查询 Kubernetes API server。虽然能用，但这种方法带来复杂性和安全风险：仅仅为了取基础设施元数据，就得给出宽泛的 RBAC 权限，或者塞一个 sidecar 容器。Kubernetes v1.35 把「通过 Downward API 直接暴露节点拓扑标签」的能力推进到 Beta。

`kubelet` 现在可以把标准拓扑标签（例如 `topology.kubernetes.io/zone` 和 `topology.kubernetes.io/region`）以环境变量或 projected volume 文件的形式注入 Pod。主要收益是让工作负载以更安全、更高效的方式感知拓扑。应用可以原生地适配自己的可用区或区域，无需依赖 API server，既通过最小权限原则强化了安全，也简化了集群配置。

**注意：** Kubernetes 现在会向每个 Pod 注入可用的拓扑标签，以便它们作为 [downward API](https://kubernetes.io/docs/concepts/workloads/pods/downward-api/) 的输入。升级到 v1.35 后，大多数集群管理员会看到每个 Pod 上多出若干标签；这是设计的一部分，属于预期行为。

这项工作属于 [KEP #4742](https://kep.k8s.io/4742)，由 SIG Node 主导。

### 原生支持存储版本迁移

在 Kubernetes v1.35 中，存储版本迁移的原生支持晋级 Beta 并默认启用。这步把迁移逻辑直接并入 Kubernetes 控制面核心（「in-tree」），不再依赖外部工具。

历史上，管理员要靠手写的「读写循环」——常常是把 `kubectl get` 的输出灌给 `kubectl replace`——来更新 schema 或重新加密静态数据。这种做法效率低且容易冲突，对 Secret 这类大对象尤其如此。从这个版本起，内置控制器自动处理更新冲突和一致性 token，提供安全、顺畅且可靠的方式让已存储的数据保持最新，运维开销极小。

这项工作属于 [KEP #4192](https://kep.k8s.io/4192)，由 SIG API Machinery 主导。

### 可变的卷挂载上限

CSI（Container Storage Interface）驱动是一种 Kubernetes 插件，为存储系统提供一致的方式暴露给容器化工作负载。`CSINode` 对象记录节点上安装的所有 CSI 驱动的细节。然而，节点上报的挂载容量与实际容量之间可能出现错配。当 CSI 驱动启动后卷槽位被占用，`kube-scheduler` 可能把有状态 Pod 分配到容量不足的节点上，最终卡在 `ContainerCreating` 状态。

Kubernetes v1.35 让 `CSINode.spec.drivers[*].allocatable.count` 变为可变，从而能动态更新节点可用的卷挂载容量。它还允许 CSI 驱动通过 `CSIDriver` 对象定义可配置的刷新间隔，来控制 `allocatable.count` 在所有节点上的更新频率。另外，当检测到因容量不足导致的卷挂载失败时，它会自动更新 `CSINode.spec.drivers[*].allocatable.count`。该特性在 v1.34 以 Beta 引入、特性门控 `MutableCSINodeAllocatableCount` 默认关闭；在 v1.35 它仍保持 Beta 以便收集反馈，但特性门控已默认开启。

这项工作属于 [KEP #4876](https://kep.k8s.io/4876)，由 SIG Storage 主导。

### 机会式批处理（Opportunistic batching）

历史上，Kubernetes 调度器顺序处理 Pod，时间复杂度是 `O(num pods × num nodes)`，对彼此兼容的 Pod 会产生重复计算。这个 KEP 引入机会式批处理机制，通过 `Pod scheduling signature`（Pod 调度签名）识别这类兼容 Pod 并把它们批到一起，让过滤与打分结果在这些 Pod 之间共享，从而提升性能。

Pod 调度签名确保两个签名相同的 Pod 在调度视角下是「同一个」。它不仅考虑 Pod 和节点属性，也考虑系统中其他 Pod 以及关于 Pod 放置的全局数据。这意味着任何具有给定签名的 Pod，在任意一组节点上都会得到相同的分数/可行性结果。

批处理机制由两个可随时调用的操作组成——*create* 与 *nominate*。Create 依据具有有效签名的 Pod 的调度结果生成一组新的批信息。Nominate 则使用 create 产生的批信息，为新 Pod 设置 nominated node name，只要新 Pod 的签名与规范 Pod 的签名一致。

这项工作属于 [KEP #5598](https://kep.k8s.io/5598)，由 SIG Scheduling 主导。

### StatefulSet 的 `maxUnavailable`

StatefulSet 运行一组 Pod，并为其中每个 Pod 维护粘性身份。这对需要有稳定网络标识或持久存储的状态型负载至关重要。当 StatefulSet 的 `.spec.updateStrategy.<type>` 设为 `RollingUpdate` 时，StatefulSet 控制器会删除并重建 StatefulSet 中的每个 Pod。它按与 Pod 终止相同的顺序推进（从最大序号到最小序号），一次更新一个 Pod。

Kubernetes v1.24 为 StatefulSet 的 `rollingUpdate` 配置新增了一个 **Alpha** 字段 `maxUnavailable`。除非集群管理员显式开启，该字段并不在 Kubernetes API 中。在 Kubernetes v1.35 中该字段进入 Beta 并默认可用。你可以用它定义更新期间允许不可用的最大 Pod 数。该设置与 `.spec.podManagementPolicy` 设为 Parallel 组合时最有效。`maxUnavailable` 可以设为正数（例如 `2`）或期望 Pod 数的百分比（例如 `10%`）。若不指定，默认为 1，以维持此前一次只更新一个 Pod 的行为。这项改进让能容忍多个 Pod 同时下线的状态型应用更快完成更新。

这项工作属于 [KEP #961](https://kep.k8s.io/961)，由 SIG Apps 主导。

### `kuberc` 中可配置的凭据插件策略

可选的 [`kuberc` 文件](https://kubernetes.io/docs/reference/kubectl/kuberc/)是一种把服务端配置和集群凭据与用户偏好分离的方式，同时不会用意外输出打断已在运行的 CI 流水线。

作为 v1.35 发布的一部分，`kuberc` 获得了新能力：用户可以配置凭据插件策略。这项改动引入两个字段——`credentialPluginPolicy` 用于允许或拒绝所有插件，`credentialPluginAllowlist` 用于指定允许的插件列表。

这项工作属于 [KEP #3104](https://kep.k8s.io/3104)，由 SIG Auth 与 SIG CLI 合作完成。

### KYAML

YAML 是人类可读的数据序列化格式。在 Kubernetes 中，YAML 文件用来定义和配置 Pod、Service、Deployment 这类资源。然而复杂的 YAML 很难读：YAML 的空格有语义，缩进和嵌套必须小心；可选的字符串引号又可能引发意外的类型转换（参见 The Norway Bug）。JSON 虽然是替代方案，但它不支持注释，并且对尾随逗号和键名加引号有严格要求。

KYAML 是为 Kubernetes 专门设计的更安全、歧义更少的 YAML 子集。它在 v1.34 以可选 Alpha 引入，在 Kubernetes v1.35 晋级 Beta 并默认启用。可以通过设置环境变量 `KUBECTL_KYAML=false` 关闭。

KYAML 同时处理 YAML 与 JSON 的难题。所有 KYAML 文件同时也是合法的 YAML 文件。这意味着你可以用 KYAML 书写，并把它作为输入传给任何版本的 kubectl；这也意味着你不需要严格按 KYAML 书写，解析器也能处理。

这项工作属于 [KEP #5295](https://kep.k8s.io/5295)，由 SIG CLI 主导。

### HorizontalPodAutoscaler 可配置的容忍度

Horizontal Pod Autoscaler（HPA）过去依赖固定且全局的 10% 容忍度来触发扩缩容。这个硬编码值的一个缺点是：需要高灵敏度的工作负载（比如负载涨 5% 就要扩容）常常被挡在扩缩容之外，而另一些则可能不必要地抖动。

在 Kubernetes v1.35 中，可配置容忍度特性晋级 Beta 并默认启用。这项增强允许用户在 HPA 的 `behavior` 字段里按资源维度定义自定义容忍窗口。通过设定具体容忍度（例如降到 `0.05` 即 5%），运维者可以精确控制自动扩缩容的灵敏度，让关键工作负载对小幅指标变化迅速反应，而无需做集群级配置调整。

这项工作属于 [KEP #4951](https://kep.k8s.io/4951)，由 SIG Autoscaling 主导。

### Pod 支持 user namespace

Kubernetes 正在增加对 user namespace 的支持，让 Pod 以隔离的用户和组 ID 映射运行，而不共享宿主 ID。这意味着容器可以在内部以 root 运行，而在宿主上实际映射到无特权用户，从而降低被攻破后提权的风险。该特性提升了 Pod 级安全，让需要在容器内使用 root 的工作负载更安全。随着时间推移，通过 id-mapped mounts，支持范围已扩展到无状态和有状态 Pod。

这项工作属于 [KEP #127](https://kep.k8s.io/127)，由 SIG Node 主导。

### VolumeSource：OCI artifact 和/或镜像

创建 Pod 时，你常常需要为容器提供数据、二进制或配置文件。过去的做法是把内容打进主容器镜像，或者用自定义 init container 下载并解包到 `emptyDir`。这两种方式依然有效。Kubernetes v1.31 增加了对 `image` 卷类型的支持，让 Pod 可以声明式地把 OCI 容器镜像 artifact 拉取并解包到卷里。这让你能用标准的 OCI 仓库工具打包和投递纯数据 artifact，例如配置、二进制或机器学习模型。

有了这个特性，你可以把数据与容器镜像彻底分离，不再需要额外的 init container 或启动脚本。`image` 卷类型自 v1.33 起处于 Beta，在 v1.35 默认启用。请注意，使用该特性需要兼容的容器运行时，例如 containerd v2.1 或更新版本。

这项工作属于 [KEP #4639](https://kep.k8s.io/4639)，由 SIG Node 主导。

### 对缓存镜像强制执行 `kubelet` 凭据校验

`imagePullPolicy: IfNotPresent` 目前允许 Pod 使用节点上已缓存的容器镜像，即便这个 Pod 自己并没有拉取该镜像的凭据。这种行为的缺点是造成多租户集群的安全漏洞：如果某个持有合法凭据的 Pod 把敏感私有镜像拉到节点上，同节点上之后一个未授权的 Pod 只要依赖本地缓存就能访问该镜像。

这个 KEP 引入一套机制，让 `kubelet` 对缓存镜像强制校验凭据。在允许 Pod 使用本地缓存镜像之前，`kubelet` 会检查该 Pod 是否持有拉取它的有效凭据。这确保只有被授权的工作负载才能使用私有镜像，无论镜像是否已存在于节点上，显著加固了共享集群的安全态势。

在 Kubernetes v1.35 中，该特性晋级 Beta 并默认启用。用户仍可通过把特性门控 `KubeletEnsureSecretPulledImages` 设为 false 来关闭。此外，`imagePullCredentialsVerificationPolicy` 开关允许运维者配置期望的安全级别，从优先向后兼容的模式到提供最高安全性的严格强制模式。

这项工作属于 [KEP #2535](https://kep.k8s.io/2535)，由 SIG Node 主导。

### 更细粒度的容器重启规则

历史上，`restartPolicy` 字段严格定义在 Pod 级别，把同一种行为强加给 Pod 内的所有容器。这种全局设置的一个缺点是缺乏粒度，无法服务 AI/ML 训练任务这类复杂工作负载。它们常常需要 `restartPolicy: Never` 让 Pod 层面的 job 完成语义生效，但单个容器又会从针对特定可重试错误（比如网络抖动或 GPU 初始化失败）的原地重启中受益。

Kubernetes v1.35 通过在容器 API 内启用 `restartPolicy` 和 `restartPolicyRules` 解决这个问题。这让用户可以为单个普通容器和 init 容器定义独立于 Pod 整体策略的重启策略。例如，现在可以配置某个容器只在以特定错误码退出时才自动重启，避免为了一次瞬时失败而付出重新调度整个 Pod 的高昂代价。

在本版本中，该特性晋级 Beta 并默认启用。用户可以直接在容器 spec 里使用 `restartPolicyRules`，为长跑工作负载优化恢复时间和资源利用率，而不必改动 Pod 更宏观的生命周期逻辑。

这项工作属于 [KEP #5307](https://kep.k8s.io/5307)，由 SIG Node 主导。

### CSI 驱动可选择通过 secrets 字段接收 ServiceAccount token

向 CSI（Container Storage Interface）驱动提供 ServiceAccount token，传统上依赖把它注入 `volume_context` 字段。这一做法带来显著安全风险，因为 `volume_context` 是给非敏感配置数据用的，而驱动和调试工具经常把它明文记进日志，可能泄露凭据。

Kubernetes v1.35 引入可选机制，让 CSI 驱动通过 NodePublishVolume 请求中专用的 secrets 字段接收 ServiceAccount token。驱动现在可以在自己的 CSIDriver 对象里把 `serviceAccountTokenInSecrets` 设为 true 来开启该行为，指示 `kubelet` 安全地填充 token。

主要收益是防止凭据意外暴露在日志和错误信息中。这项改动确保敏感的工作负载身份通过合适的安全通道处理，符合密钥管理的最佳实践，同时对既有驱动保持向后兼容。

这项工作属于 [KEP #5538](https://kep.k8s.io/5538)，由 SIG Auth 与 SIG Storage 合作完成。

### Deployment 状态：正在终止的副本数

历史上，Deployment 状态提供了可用和已更新副本的细节，但缺少对正在关闭的 Pod 的显式可见性。这个缺失的缺点是：用户和控制器难以区分一个稳定的 Deployment 和一个仍有 Pod 在执行清理或遵守长宽限期的 Deployment。

Kubernetes v1.35 把 Deployment 状态中的 `terminatingReplicas` 字段推进到 Beta。该字段给出已设置 deletion timestamp、但尚未从系统中移除的 Pod 数量。这个特性是一项更大计划的基石——改善 Deployment 处理 Pod 替换的方式，为「滚动发布期间何时创建新 Pod」的未来策略铺路。

主要收益是提升生命周期管理工具与运维者的可观测性。通过暴露正在终止的 Pod 数量，外部系统可以做出更明智的决定，例如等完全关闭后再推进后续任务，而无需手工查询并过滤单个 Pod 列表。

这项工作属于 [KEP #3973](https://kep.k8s.io/3973)，由 SIG Apps 主导。

## 进入 Alpha 的新特性

*以下是 v1.35 发布后进入 Alpha 的一部分改进。*

### Kubernetes 中的 Gang 调度支持

调度相互依赖的工作负载（例如 AI/ML 训练任务或 HPC 仿真）历来困难，因为默认的 Kubernetes 调度器逐个放置 Pod。这常常导致部分调度：一些 Pod 启动了，另一些却无限期等待资源，造成死锁和集群容量浪费。

Kubernetes v1.35 通过新的 Workload API 和 PodGroup 概念，原生支持所谓的「Gang 调度」。该特性实现「全有或全无」的调度策略：只有当集群有足够资源同时容纳整组 Pod 时，这个被定义的 Pod 组才会被调度。

主要收益是提升批处理和并行工作负载的可靠性与效率。通过阻止部分部署，它消除了资源死锁，并确保昂贵的集群容量只在完整作业能跑起来时才被占用，显著优化了大规模数据处理任务的编排。

这项工作属于 [KEP #4671](https://kep.k8s.io/4671)，由 SIG Scheduling 主导。

### 受限的 impersonation

历史上，Kubernetes RBAC 中的 `impersonate` 动词是全有或全无的：一旦用户被授权冒充某个目标身份，就获得了该身份的全部权限。这种宽泛授权的一个缺点是违反最小权限原则，管理员无法把冒充者限制在特定动作或资源上。

Kubernetes v1.35 引入新的 Alpha 特性——受限 impersonation，在 impersonation 流程中增加第二道授权检查。通过特性门控 `ConstrainedImpersonation` 开启后，API server 不仅校验基础的 `impersonate` 权限，还会用新的动词前缀（例如 `impersonate-on:<mode>:<verb>`）检查冒充者是否被授权执行该具体动作。这让管理员能定义细粒度策略——比如允许一位支持工程师冒充分区管理员，但仅用于查看日志，而不授予完整的管理权限。

这项工作属于 [KEP #5284](https://kep.k8s.io/5284)，由 SIG Auth 主导。

### Kubernetes 组件的 Flagz

验证 Kubernetes 组件（例如 API server 或 `kubelet`）的运行时配置，传统上需要对宿主节点或进程参数的特权访问。为解决这个问题，`/flagz` endpoint 被引入，用来通过 HTTP 暴露命令行选项。然而它最初的输出只限纯文本，自动化工具难以可靠解析和校验配置。

在 Kubernetes v1.35 中，`/flagz` endpoint 得到增强，支持结构化、机器可读的 JSON 输出。被授权的用户现在可以通过标准 HTTP content negotiation 请求带版本号的 JSON 响应，同时原有的纯文本格式仍然保留供人工检查。这项更新显著改善了可观测性与合规流程，让外部系统能以编程方式审计组件配置，而不需要脆弱的文本解析或直接访问基础设施。

这项工作属于 [KEP #4828](https://kep.k8s.io/4828)，由 SIG Instrumentation 主导。

### Kubernetes 组件的 Statusz

排查 `kube-apiserver` 或 `kubelet` 这类 Kubernetes 组件的问题，传统上要解析非结构化日志或文本输出，既脆弱又难以自动化。虽然此前已存在基础的 `/statusz` endpoint，但它缺少标准化的、机器可读的格式，限制了它对监控系统的价值。

在 Kubernetes v1.35 中，`/statusz` endpoint 得到增强，支持结构化、机器可读的 JSON 输出。被授权的用户现在可以用标准 HTTP content negotiation 请求该格式，获取精确的状态数据——例如版本信息和健康指示——而无需依赖脆弱的文本解析。这项改进为所有核心组件的自动化排障与可观测性工具提供了可靠、一致的接口。

这项工作属于 [KEP #4827](https://kep.k8s.io/4827)，由 SIG Instrumentation 主导。

### CCM：基于 informer 的 watch 式路由控制器协调

在云环境中管理网络路由，传统上依赖 Cloud Controller Manager（CCM）周期性轮询云厂商 API 来核对并更新路由表。这种固定间隔的协调方式效率不高，常常产生大量不必要的 API 调用，并在节点状态变化与对应路由更新之间引入延迟。

针对 Kubernetes v1.35 发布，cloud-controller-manager 库为路由控制器引入基于 watch 的协调策略。控制器不再依赖定时器，而是用 informer 监听特定的 Node 事件（例如新增、删除或相关字段更新），只在变化真正发生时才触发路由同步。

主要收益是云厂商 API 用量显著下降，降低触碰限流的风险，也减少运维开销。此外，这种事件驱动模型提升了集群网络层的响应性，确保集群拓扑变化后立即更新路由表。

这项工作属于 [KEP #5237](https://kep.k8s.io/5237)，由 SIG Cloud Provider 主导。

### 扩展的 toleration 操作符，用于基于阈值的放置

Kubernetes v1.35 引入 SLA 感知的调度，让工作负载可以表达可靠性要求。该特性为 toleration 增加数值比较操作符，使 Pod 能基于面向 SLA 的污点（例如服务保障等级或故障域质量）匹配或回避节点。

主要收益是让调度器的放置更精确。关键工作负载可以要求更高 SLA 的节点，而低优先级工作负载可以选择加入较低 SLA 的节点。这提升了利用率并降低成本，同时不牺牲可靠性。

这项工作属于 [KEP #5471](https://kep.k8s.io/5471)，由 SIG Scheduling 主导。

### Job 挂起时可修改容器资源

运行批处理工作负载常常要在资源限制上反复试错。目前 Job 的 spec 是不可变的，这意味着如果一个 Job 因 OOM（Out of Memory）或 CPU 不足而失败，用户不能直接调整资源，只能删掉 Job 重新创建，从而丢掉执行历史与状态。

Kubernetes v1.35 引入对处于挂起状态的 Job 更新资源 requests 和 limits 的能力。该增强通过特性门控 `MutablePodResourcesForSuspendedJobs` 开启，允许用户暂停一个失败的 Job、用合适的资源值修改它的 Pod 模板，然后以修正后的配置恢复执行。

主要收益是为配置错误的任务提供更顺畅的恢复流程。通过在挂起期间允许原地修正，用户可以解决资源瓶颈，而不破坏 Job 的生命周期身份，也不丢失完成状态，显著改善了批处理的开发者体验。

这项工作属于 [KEP #5440](https://kep.k8s.io/5440)，由 SIG Apps 主导。

## 其他值得注意的变化

### Dynamic Resource Allocation（DRA）的持续创新

[核心功能](https://kep.k8s.io/4381)已在 v1.34 晋级 Stable，并可以关闭。在 v1.35 中它始终启用。若干 Alpha 特性也得到了大幅改进，已可测试。我们鼓励用户对这些能力提供反馈，帮助它们在后续版本如期晋级 Beta。

#### 通过 DRA 请求扩展资源

相比通过 Device Plugin 的扩展资源请求，此前存在的若干功能缺口已被补齐，例如打分以及 init 容器中设备的复用。

#### 设备污点与容忍

新的「None」effect 可以用来报告问题，而不立即影响调度或正在运行的 Pod。DeviceTaintRule 现在会提供正在进行中的驱逐的状态信息。「None」effect 可用于在真正驱逐 Pod 之前做「dry run」：

- 用 `effect: None` 创建 DeviceTaintRule。
- 查看状态，了解有多少 Pod 会被驱逐。
- 把 `effect: None` 替换为 `effect: NoExecute`。

#### 可分区设备（Partitionable Devices）

属于同一可分区设备的多个设备，现在可以定义在不同的 ResourceSlice 中。更多内容请阅读[官方文档](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-features/#partitionable-devices)。

#### 可消费容量（Consumable Capacity）、设备绑定条件

若干 bug 被修复，并且/或者补充了更多测试。你可以在官方文档中了解[可消费容量](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-features/#consumable-capacity)和[绑定条件](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/how-dra-works/#device-binding-conditions)。

### 可比较的 resourceVersion 语义

Kubernetes v1.35 改变了客户端解释 [resource version](https://kubernetes.io/docs/reference/using-api/api-concepts/#resource-versions) 的方式。

在 v1.35 之前，客户端唯一被支持的比较方式是检查字符串相等：两个 resource version 相等，就说明它们是同一个。客户端也可以把 resource version 提供给 API server，让控制面做内部比较，例如从某个特定 resource version 起流式推送所有事件。

在 v1.35 中，所有 in-tree 的 resource version 都满足一个更严格的新定义：其值是十进制数的一种特殊形式。并且，由于它们可以比较，客户端可以自己做操作来比较两个不同的 resource version。举例来说，这意味着崩溃后重连的客户端能分辨出自己错过了更新，而不是「有过更新但没有丢失变更」。

这种语义变化支撑了其他重要用例，例如[存储版本迁移](https://kubernetes.io/docs/tasks/manage-kubernetes-objects/storage-version-migration/)、*informer*（一种客户端辅助概念）的性能改进，以及控制器可靠性。这些场景都需要知道一个 resource version 是否比另一个更新。

这项工作属于 [KEP #5504](https://kep.k8s.io/5504)，由 SIG API Machinery 主导。

## v1.35 中的晋级、弃用与移除

### 晋级 Stable

下面列出所有晋级 Stable（也就是*正式可用*）的特性。包含新特性与 Alpha 到 Beta 晋级的完整更新列表，请参阅发布说明。

本版本共有 15 项增强晋级 Stable：

- [为 CPUManager 策略选项增加限制，把 reservedSystemCPUs 限定给系统守护进程与中断处理](https://kep.k8s.io/4540)
- [Pod Generation](https://kep.k8s.io/5067)
- [Invariant Testing](https://kep.k8s.io/5468)
- [Pod 资源的原地更新](https://kep.k8s.io/1287)
- [细粒度的 SupplementalGroups 控制](https://kep.k8s.io/3619)
- [支持 kubelet 配置的 drop-in 目录](https://kep.k8s.io/3983)
- [移除 Kubernetes API 类型对 gogo protobuf 的依赖](https://kep.k8s.io/5589)
- [kubelet 按最大存活时间做镜像 GC](https://kep.k8s.io/4210)
- [kubelet 的并行镜像拉取上限](https://kep.k8s.io/3673)
- [为 TopologyManager 增加 MaxAllowableNUMANodes 策略选项](https://kep.k8s.io/4622)
- [在 HTTP 请求头中包含 kubectl 命令元数据](https://kep.k8s.io/859)
- [PreferSameNode 流量分发（原 PreferLocal 流量策略 / 节点级拓扑）](https://kep.k8s.io/3015)
- [Job API 的 managed-by 机制](https://kep.k8s.io/4368)
- [从 SPDY 转向 WebSockets](https://kep.k8s.io/4006)

> 💡 **译注**：原文的数字口径并不自洽，读的时候别把这几处当成同一组数：开头说「60 项增强，其中 17 Stable、19 Beta、22 Alpha」，可 17+19+22 = 58；本节又说「共 15 项晋级 Stable」，而下面实际只列了 14 条 KEP 链接。发布公告里这类差异不算罕见——同一 KEP 可能被拆成多项，也可能在统计截止后又合并，Beta→Stable 与 Alpha→Beta 的口径也不完全一致。译文照录原文；若要用这些数字做升级评估，请以 [CHANGELOG-1.35](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.35.md) 为准。

### 弃用、移除与社区更新

随着 Kubernetes 的发展与成熟，特性可能被弃用、移除，或被更好的方案替代，以改善项目整体健康。关于这一过程的更多细节，请参阅 Kubernetes 的[弃用与移除策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)。Kubernetes v1.35 包含若干弃用。

#### Ingress NGINX 退役

多年来，Ingress NGINX controller 一直是把流量路由进 Kubernetes 集群的热门选择。它灵活、被广泛采用，是无数应用的标准入口。

然而维护这个项目已变得不可持续。维护者严重短缺、技术债不断累积，社区最近做出了艰难的决定：让它退役。这严格来说不属于 v1.35 发布的一部分，但它是如此重要的变化，我们想在这里点出来。

因此，Kubernetes 项目宣布 Ingress NGINX 只获得尽力而为的维护，直到 **2026 年 3 月**。此后它将被归档，不再有更新。推荐的迁移路径是 [Gateway API](https://gateway-api.sigs.k8s.io/)，它为流量管理提供了更现代、更安全、更可扩展的标准。

更多内容见[官方博客文章](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/)。

#### 移除对 cgroup v1 的支持

在管理 Linux 节点资源方面，Kubernetes 历来依赖 cgroups（control groups）。最初的 cgroup v1 虽然能用，但常常不一致、能力有限。这就是为什么 Kubernetes 早在 v1.25 就引入了对 cgroup v2 的支持，它带来更干净、统一的层级与更好的资源隔离。

由于 cgroup v2 现在是现代标准，Kubernetes 准备在 v1.35 移除对遗留 cgroup v1 的支持。这对集群管理员是重要提示：如果你的节点还跑在不支持 cgroup v2 的旧 Linux 发行版上，`kubelet` 将无法启动。为避免宕机，你需要把这些节点迁移到已启用 cgroup v2 的系统。

想了解更多，请阅读 [关于 cgroup v2](https://kubernetes.io/docs/concepts/architecture/cgroups/)；你也可以通过 [KEP-5573：移除 cgroup v1 支持](https://kep.k8s.io/5573)跟踪切换工作。

> 💡 **译注**：这条的严重性在于它是**硬失败**而不是降级——`kubelet` 起不来，节点直接从集群里掉出去。升级前请先确认节点发行版：RHEL/CentOS 8 及更早、Ubuntu 20.04 之前的版本默认只挂 cgroup v1，需要在启动参数里显式开启 `cgroup_no_v1=all` 或升级系统。这类「先升级 OS 再升级 Kubernetes」的顺序，比版本号本身更值得排进变更窗口。

#### kube-proxy 的 ipvs 模式弃用

多年前，Kubernetes 在 `kube-proxy` 中引入了 [`ipvs`](https://kubernetes.io/docs/reference/networking/virtual-ips/#proxy-mode-ipvs) 模式，以提供比标准 [`iptables`](https://kubernetes.io/docs/reference/networking/virtual-ips/#proxy-mode-iptables) 更快的负载均衡。虽然它带来了性能提升，但让它与不断演进的网络需求保持同步，造成了过多的技术债与复杂度。

由于这一维护负担，Kubernetes v1.35 弃用 `ipvs` 模式。该模式在本版本中仍然可用，但 `kube-proxy` 在配置为使用它时会在启动时发出警告。目标是精简代码库并聚焦现代标准。对 Linux 节点，你应开始转向 [`nftables`](https://kubernetes.io/docs/reference/networking/virtual-ips/#proxy-mode-nftables)，它现在是推荐的替代方案。

更多内容见 [KEP-5495：弃用 kube-proxy 的 ipvs 模式](https://kep.k8s.io/5495)。

#### 对 containerd v1.X 的最后一次支持

Kubernetes v1.35 仍然支持 containerd 1.7 及其他 LTS 版本，但这是最后一个提供该支持的版本。SIG Node 社区已确定 v1.35 是支持 containerd v1.X 系列的最后一个版本。

这是一个重要提醒：在升级到下一个 Kubernetes 版本之前，你必须切换到 containerd 2.0 或更新版本。为帮助识别需要处理的节点，你可以监控集群内的 `kubelet_cri_losing_support` 指标。

更多内容见[官方博客文章](https://kubernetes.io/blog/2025/09/12/kubernetes-v1-34-cri-cgroup-driver-lookup-now-ga/#announcement-kubernetes-is-deprecating-containerd-v1-y-support)或 [KEP-4033：从 CRI 发现 cgroup 驱动](https://kep.k8s.io/4033)。

#### `kubelet` 重启期间的 Pod 稳定性改进

此前，重启 `kubelet` 服务常常导致 Pod 状态的临时中断。重启期间，kubelet 会重置容器状态，使健康的 Pod 被标记为 `NotReady` 并从负载均衡器中摘除——即便应用本身仍在正常运行。

为解决这个可靠性问题，该行为已得到修正，以确保节点维护无缝进行。`kubelet` 现在会在启动时从运行时正确恢复既有容器的状态。这确保你的工作负载保持 `Ready`，在 `kubelet` 重启或升级期间流量不中断。

更多内容见 [KEP-4781：修复 kubelet 重启后容器就绪状态不一致](https://kep.k8s.io/4781)。

## 发布说明

查看 Kubernetes v1.35 发布的完整细节，请参阅我们的[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.35.md)。

## 可用性

Kubernetes v1.35 可在 [GitHub](https://github.com/kubernetes/kubernetes/releases/tag/v1.35.0) 或 [Kubernetes 下载页面](https://kubernetes.io/releases/download/)下载。

要开始使用 Kubernetes，请看这些[交互式教程](https://kubernetes.io/docs/tutorials/)，或用 [minikube](https://minikube.sigs.k8s.io/) 在本地跑集群。你也可以用 [kubeadm](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/create-cluster-kubeadm/) 轻松安装 v1.35。

## 发布团队

Kubernetes 之所以可能，全靠社区的支持、承诺与努力。每个发布团队都由专注的社区志愿者组成，他们一起构建你依赖的 Kubernetes 发布所需的众多部件。这需要来自社区各个角落的专业技能，从代码本身到文档与项目管理。

[我们缅怀 Han Kang](https://github.com/cncf/memorials/blob/main/han-kang.md)——一位长期贡献者、受人尊敬的工程师，他的技术卓越与富有感染力的热情在 Kubernetes 社区留下了持久的影响。Han 是 SIG Instrumentation 和 SIG API Machinery 中的重要力量，并因对项目核心稳定性的关键工作与长期投入，获得了 [2021 年 Kubernetes 贡献者奖](https://www.kubernetes.dev/community/awards/2021/)。除技术贡献外，Han 还因作为导师的慷慨、以及促成人与人之间连接的热情而深受敬佩。他以「为他人开门」著称——无论是引导新贡献者走完第一个 PR，还是耐心而友善地支持同事。Han 的遗产通过他激励的工程师、他帮助构建的健壮系统，以及他在云原生生态中培育的温暖协作精神延续下去。

我们要感谢整个[发布团队](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.35/release-team.md)，感谢他们为把 Kubernetes v1.35 交付给社区所付出的时间与努力。发布团队的成员从第一次做 shadow 的新人，到经历过多个发布周期历练的回归 team lead 都有。我们无比感谢发布负责人 [Drew Hagen](https://github.com/drewhagen)，他亲力亲为的指导与充沛的活力，不仅带我们穿过了复杂挑战，也点燃了这次成功发布背后的社区精神。

## 项目速度

CNCF K8s [DevStats](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&var-period=m&var-repogroup_name=All) 项目汇总了许多与 Kubernetes 及各子项目速度相关的有趣数据点，从个人贡献到参与贡献的公司数量都有，展示了演进这个生态所投入努力的深度与广度。

在 v1.35 的发布周期内（共 14 周，从 2025 年 9 月 15 日到 2025 年 12 月 17 日），Kubernetes 收到了多达 85 家不同公司、419 位个人的贡献。放到更广的云原生生态，这个数字上升到 281 家公司，共有 1769 位贡献者。

注意，「贡献」的计数口径是：有人提交 commit、做代码评审、评论、创建 issue 或 PR、评审 PR（包括博客和文档），或者对 issue 与 PR 发表评论。如果你想参与，请访问贡献者网站的 [Getting Started](https://www.kubernetes.dev/docs/guide/#getting-started)。

数据来源：

- [为 Kubernetes 做贡献的公司](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&from=1757890800000&to=1765929599000&var-period=d28&var-repogroup_name=Kubernetes&var-repo_name=kubernetes%2Fkubernetes)
- [整体生态贡献](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&from=1757890800000&to=1765929599000&var-period=d28&var-repogroup_name=All&var-repo_name=kubernetes%2Fkubernetes)

## 活动更新

探索即将到来的 Kubernetes 与云原生活动，包括 KubeCon + CloudNativeCon、KCD 以及全球其他值得关注的会议。保持关注，加入 Kubernetes 社区！

**2026 年 2 月**

- [**KCD - Kubernetes Community Days：新德里**](https://www.kcddelhi.com/)：2026 年 2 月 21 日 | 印度新德里
- [**KCD - Kubernetes Community Days：瓜达拉哈拉**](https://community.cncf.io/events/details/cncf-kcd-guadalajara-presents-kcd-guadalajara-open-source-contributor-summit/cohost-kcd-guadalajara)：2026 年 2 月 23 日 | 墨西哥瓜达拉哈拉

**2026 年 3 月**

- [**KubeCon + CloudNativeCon Europe 2026**](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/)：2026 年 3 月 23–26 日 | 荷兰阿姆斯特丹

**2026 年 5 月**

- [**KCD - Kubernetes Community Days：多伦多**](https://community.cncf.io/events/details/cncf-kcd-toronto-presents-kcd-toronto-canada-2026/)：2026 年 5 月 13 日 | 加拿大多伦多
- [**KCD - Kubernetes Community Days：赫尔辛基**](https://cloudnativefinland.org/kcd-helsinki-2026/)：2026 年 5 月 20 日 | 芬兰赫尔辛基

**2026 年 6 月**

- [**KubeCon + CloudNativeCon India 2026**](https://events.linuxfoundation.org/kubecon-cloudnativecon-india/)：2026 年 6 月 18–19 日 | 印度孟买
- [**KCD - Kubernetes Community Days：吉隆坡**](https://community.cncf.io/kcd-kuala-lumpur-2026/)：2026 年 6 月 27 日 | 马来西亚吉隆坡

**2026 年 7 月**

- [**KubeCon + CloudNativeCon Japan 2026**](https://events.linuxfoundation.org/kubecon-cloudnativecon-japan/)：2026 年 7 月 29–30 日 | 日本横滨

你可以在[这里](https://community.cncf.io/events/#/list)找到最新的活动细节。

## 即将举行的发布网络研讨会

欢迎参加 Kubernetes v1.35 发布团队的成员于 **2026 年 1 月 14 日（周三）17:00（UTC）** 举办的活动，了解本版本的发布亮点。更多信息与报名方式，请访问 CNCF Online Programs 站点上的[活动页面](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cloud-native-live-kubernetes-v135-release/)。

## 参与进来

参与 Kubernetes 最简单的方式，是加入与你的兴趣相符的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）之一。有想向 Kubernetes 社区广播的内容？在每周的[社区会议](https://github.com/kubernetes/community/tree/master/communication)上发出你的声音，也可以通过下面的渠道。感谢你持续的反馈与支持。

- 在 Bluesky 上关注 [@Kubernetesio](https://bsky.app/profile/kubernetes.io) 获取最新更新
- 加入 [Discuss](https://discuss.kubernetes.io/) 上的社区讨论
- 加入 [Slack](http://slack.k8s.io/) 上的社区
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)
- 在[博客](https://kubernetes.io/blog/)上了解更多 Kubernetes 正在发生的事
- 进一步了解 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)

---

## 总结

- **升级前先动系统层**：cgroup v1 移除会让 `kubelet` 直接启动失败，containerd v1.X 支持也到此结束。这两项都不是改配置能绕过的，必须先把节点 OS 与运行时换代，再谈升 K8s。
- **原地调整资源已经是默认能力**：配合 v1.33 起就有的 `.metadata.generation` / `.status.observedGeneration`，VPA 的 `InPlaceOrRecreate` 才有可靠的状态追踪依据，「改完没生效」不再是黑盒。
- **本版本的主线是「身份与声明」**：Pod 证书（Beta）与节点声明特性（Alpha）分别把「Pod 是谁」和「节点能做什么」变成了 API 里的第一类信息，而不是靠外部脚本和约定维持的一致性。
- **调度侧在补批处理与拓扑的短板**：Gang 调度、机会式批处理、按 SLA 的 toleration 都比较原初，Alpha / Beta 阶段不要直接押上生产，但值得在测试集群里跑出反馈。
- **迁移信号已经很明确**：Ingress NGINX 2026 年 3 月归档、`ipvs` 弃用、`nftables` 成为推荐替代。入口与 Service 实现的替换应该排进未来两个季度的计划，而不是等不可用时再动手。
- 一句话：v1.35 的增强数量并不惊人，但它把若干「必须先改基础设施」的破坏性变更同时落地，升级难度主要不在 Kubernetes 本身，而在它下面那层。

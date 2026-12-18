# Kubernetes v1.37：Garhwal

> 原文标题：Kubernetes v1.37: Garhwal
> 原文链接：https://kubernetes.io/blog/2026/08/26/kubernetes-v1-37-release/
> 发布日期：2026-08-26
> 原文作者：Kubernetes v1.37 Release Team

---

## 核心要点

- v1.37 共包含 67 项增强：16 项转为 Stable、23 项进入 Beta、27 项新进 Alpha、1 项为弃用/移除。
- 两大九年老债收尾：`metrics.k8s.io` API 在 Beta 停留近九年后转 GA；KYAML 从 Alpha（1.34）经 Beta（1.35）走到 Stable，`kubectl get -o kyaml` 正式稳定。
- 控制面启动路径被重写了两处：`etcd` 新增服务端流式 `RangeStream` RPC（需 etcd 3.7+，`EtcdRangeStream` 门控默认开），配合默认开启的 `ConcurrentWatchObjectDecode`（10 个 worker），在 15 万 Pod 规模下把 watch cache 初始化时间砍掉约 40%，两者叠加约 55%。
- HPA 的 scale to zero 转 Beta 并默认启用：`spec.minReplicas: 0` 即可让空闲工作负载降到 0 个 Pod，但仅支持 object 与 external 指标，CPU/内存指标不支持。
- Gang scheduling 与 workload-aware preemption 转 Beta，新增 `Workload`/`PodGroup` 语义与 workload-aware 抢占，解决「部分 Pod 调度成功、其余 pending」导致的死锁；Alpha 侧再进一步引入 `CompositePodGroup` 表达层级化负载。
- 三个明确的迁移压力点：`kube-proxy` 的 `ipvs` 模式开始打弃用告警（v1.43 移除）、`kube-dns` 被弃用（v1.40 后不再有新包）、static Pod 不得再引用 Secret/ConfigMap；此外 SELinuxMount 转 GA 且默认启用，同一节点上不同 SELinux 标签共享同一卷的 Pod 可能启动失败（`seLinuxChangePolicy: Recursive` 可退回旧行为）。

## 导读

这份发布公告的组织方式和往届一致：先给主题与数字，再挑四个重点更新，然后按 Stable / Beta / Alpha 三档逐项列出所有增强，最后是弃用、可用性、发布团队、项目数据与社区活动。对运维者而言，真正需要动作的是三块——`ipvs` 与 `kube-dns` 的弃用时间线、SELinuxMount 转 GA 带来的挂载行为变化、以及 cgroup v1 上 `failCgroupV1: true` 的持续施压。对平台开发者而言，值得关注的是控制面启动路径的两项优化（`RangeStream` + 并发解码）、HPA 缩到零、以及 Gang scheduling 从 Alpha 走向 Beta 的这一整套工作负载感知调度语义。

---

和以往版本一样，[Kubernetes v1.37](https://kubernetes.io/releases/1.37/) 的发布引入了新的 Stable、Beta 和 Alpha 特性。持续交付高质量的版本，印证了我们开发周期的强度与社区充满活力的支持。

本次发布包含 67 项增强。其中 16 项已转为 Stable、23 项已转为 Beta、27 项进入 Alpha，另有 1 项为弃用/移除。

## 发布主题与标志

Kubernetes v1.37 的主题是 **Garhwal**（गढ़वाल，读作 *gaṛhvāl*），印度北阿坎德邦的一个喜马拉雅地区。Garhwal 喜马拉雅的雪峰、雪松林、梯田、河流溪涧与山径，共同塑造了这片地区和这个标志。这些元素合在一起，映照出一个每一层、每条路线、每份贡献都彼此相连的社区。

标志被设想为一扇望向 Garhwal 风景的窗。¹ 窗内，梯田逐级攀升至雪峰，每一层都由下一层支撑，正如每一次 Kubernetes 发布都依赖着被传递下来的工作。一条河流蜿蜒穿过山谷、汇聚山间溪流，象征着来自众多 SIG 与社区的贡献汇入同一个项目。

雪松林代表更广阔的 Kubernetes 生态，不同的项目在这里共享同一片土地、并肩生长。石作与木作塑造了小径与山屋，把人置于中心，也唤起了为后来者维护的共同根基。河流上方，彩色的旗帜迎风招展，让整个场景活了起来。

环绕场景的是一圈带纹样的边框，灵感来自用 *ringaal*（一种柔韧的喜马拉雅矮竹）编织的竹器。单独的竹条相互交织才获得强度，正如代码、评审、测试、文档与协调合在一起才成就一次发布。

边框之内是[棕尾虹雉](https://en.wikipedia.org/wiki/Himalayan_monal)，北阿坎德邦的邦鸟，栖息在喜马拉雅的高海拔地区。它虹彩般的羽色同时容纳多种颜色，正如 Kubernetes 社区把众多技能与视角带进同一个项目。红*buransh*（*Rhododendron arboreum*，北阿坎德邦的邦树）的花朵以 Kubernetes 舵轮为花心，把 Garhwal 熟悉的花与社区共享的符号连在一起。山屋上写着 १.३७（天城文数字的 1.37），把这个版本落在真实的风景里。

1. 一直望着这扇窗（也就是标志）看。看河水流动、旗帜迎风，37 秒后，这片风景会显出它的魔力。😉

## 重点更新一览

Kubernetes v1.37 塞满了新特性与改进。以下是[发布团队](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.37/release-team.md)想特别强调的几项更新！

### Stable：更健壮的 watchcache 初始化

Kubernetes v1.37 完成了*更健壮的 watch cache 初始化*这项工作：`ResilientWatchCacheInitialization` 特性门控早在 v1.34 就转 Stable，而在 v1.37 中，剩下的 `WatchCacheInitializationPostStartHook` 门控也转为 Stable 并被锁定开启。它自 v1.36 起就默认启用，加固了 API server 在启动与恢复期间的表现。watchcache 的初始化与重新初始化不再对 `etcd` 造成请求流量尖峰，请求会被优雅地处理，而不是在缓存预热期间堆积。

`kube-apiserver` 不再放任昂贵的 list 与 watch 请求压垮 `etcd` 或耗尽 API Priority and Fairness 的容量，而是安全地转交有上限的请求，并以 HTTP 429 响应拒绝其余请求。这降低了大集群中控制面故障的风险。客户端（包括自定义控制器与 operator）应当设计成能优雅处理 HTTP `429 Too Many Requests`：遵守 `Retry-After` 头，并实现指数退避。

这项工作属于 [KEP #4568](https://www.kubernetes.dev/resources/keps/4568/)，由 [SIG API Machinery](https://www.kubernetes.dev/community/community-groups/sigs/api-machinery/) 主导。

### Beta：HorizontalPodAutoscaler 缩容到零

在 Kubernetes v1.37 中，HorizontalPodAutoscaler 的*缩容到零（scale to zero）*支持转为 Beta。该能力最早在 Kubernetes v1.16 引入，现在**默认启用**。对于使用 object 或 external 指标的工作负载，该特性允许 HorizontalPodAutoscaler 在空闲时把 Pod 缩到零，并在需求回来时恢复。这样可以为队列消费者、批处理作业和 GPU 工作负载降低成本。设置 `spec.minReplicas: 0` 即可为工作负载启用该能力。

基于 CPU 和内存指标缩容到零**不受支持**，因为这类指标依赖活跃的 Pod。相反，该特性适用于这样的场景：把副本数保持在零，直到有排队的工作需要处理。

当 HorizontalPodAutoscaler 把某个工作负载维持在零副本时，它会在 HorizontalPodAutoscaler 的 status 中记录一个值为 `True` 的 `ScaledToZero` 条件。`HorizontalPodAutoscaler` 控制器随后用这个条件来区分「它缩到零的工作负载」（指标回来时它会把副本调回去）与「被人为把副本数设为 0 停用掉的工作负载」。一旦工作负载被重新扩大，该条件会被置为 `False`，原因（reason）为 `NotScaledToZero`。

这项工作属于 [KEP #2021](https://www.kubernetes.dev/resources/keps/2021/)，由 [SIG Autoscaling](https://www.kubernetes.dev/community/community-groups/sigs/autoscaling/) 主导。

### Beta：基于清单的准入控制配置

Kubernetes v1.37 把[基于清单的准入控制](https://kubernetes.io/docs/reference/access-authn-authz/manifest-admission-control/)配置转为 Beta。现在，准入 webhook 与基于 CEL 的策略可以通过 `AdmissionConfiguration` 中的 `staticManifestsDir` 字段从磁盘上的清单文件加载，而不再只存在于 Kubernetes API 中。以这种方式加载的策略从 API server 启动起即生效，在 `etcd` 不可用时仍能工作，并且能保护基于 API 的准入资源本身不被修改。

这项工作属于 [KEP #5793](https://www.kubernetes.dev/resources/keps/5793/)，由 [SIG API Machinery](https://www.kubernetes.dev/community/community-groups/sigs/api-machinery/) 主导。

### Alpha：Pod 级 checkpoint 与 restore

Kubernetes v1.37 引入 **Pod 级** checkpoint 与 restore 的 Alpha 支持，扩展 CRI 增加 `CheckpointPod` 与 `RestorePod` RPC，让 kubelet 与兼容的容器运行时能够创建 Pod checkpoint 并据此恢复 Pod。要使用该特性，你的容器运行时也必须实现这些新的 RPC。

这项工作属于 [KEP #5823](https://www.kubernetes.dev/resources/keps/5823/)，由 [SIG Node](https://www.kubernetes.dev/community/community-groups/sigs/node/) 主导。

## 转为 Stable 的特性

这里列出所有转为 Stable（也称*正式可用*，General Availability）的特性。包含新特性与 Alpha 转 Beta 的完整更新列表，请见 release notes。

本次发布共有 16 项增强被提升为 Stable：

### KYAML

*KYAML* 是为 Kubernetes 专门设计的一种更安全、歧义更少的 YAML 子集，**而不是 YAML 的替代品**。每个 KYAML 文件都是合法的 YAML，因此 KYAML 可作为任意版本 `kubectl` 的合法输入，而 spec 文件也不必用 KYAML 编写才能被解析。你现有的清单、工具链和流水线都不需要改变。KYAML 在 v1.34 作为 Alpha 特性引入、在 v1.35 转为 Beta，在 v1.37 随一致性测试完成转为 Stable，`kubectl get -o kyaml` 现在也是 Stable。

想进一步了解 KYAML，请参阅[《如何把 Kubernetes YAML 格式化成 KYAML，以及为什么要这么做》](https://kubernetes.io/blog/2026/08/11/how-to-pretty-print-kubernetes-yaml-as-kyaml/)。

这项工作属于 [KEP #5295](https://www.kubernetes.dev/resources/keps/5295/)，由 [SIG CLI](https://www.kubernetes.dev/community/community-groups/sigs/cli/) 主导。

### `metrics.k8s.io` API

*metrics.k8s.io* API 在 Beta 待了近九年后，于 Kubernetes v1.37 转为 Stable。该 API 提供了获取 Pod 与节点 CPU、内存用量的标准方式，支撑着 HorizontalPodAutoscaler（HPA）和 `kubectl top` 这类被广泛使用的功能。

这次毕业遵循了 Kubernetes 项目「避免长期停留在 Beta 的 API」这一目标。既然 `v1` 已经存在，未来的 Kubernetes 版本会陆续切换过去；`v1beta1` 在过渡期内按 API 弃用策略保持可用，因此你可以在不破坏现有工作流的前提下采纳稳定版 API。

这项工作属于 [KEP #5207](https://www.kubernetes.dev/resources/keps/5207/)，由 [SIG Instrumentation](https://www.kubernetes.dev/community/community-groups/sigs/instrumentation/) 主导。

### `SELinuxMount` 与 `SELinuxChangePolicy`

在 Kubernetes v1.37 中，`SELinuxMount` 与 `SELinuxChangePolicy` 标志达到 Stable 并默认启用：这意味着卷将以 `-o context=<label>`（MountOption 默认做法）挂载，而不再被递归重打标签，但仅当该卷的 CSI driver 通过 CSIDriver 对象的 `.spec.seLinuxMount: true` 选择加入时才生效。

一次挂载只能携带一个 SELinux 上下文，因此[同一节点上 SELinux 标签不同、共享同一卷的 Pod（过去在递归重打标签下可以共存）现在可能启动失败](https://www.kubernetes.dev/resources/keps/1710/#story-3-cluster-upgrade)。若要为某个工作负载保留旧行为，建议在 Pod 上把 `.spec.seLinuxChangePolicy` 设为 `Recursive`。

该行为本身要到 v1.38 才会锁定，因此在接下来这一个版本里，仍然可以选择在整个集群范围内关闭它。

未启用 SELinux 的集群完全不受影响。想了解更多，请参阅 [SELinux Volume Label Changes goes GA (and likely implications in v1.37)](https://kubernetes.io/blog/2026/04/22/breaking-changes-in-selinux-volume-labeling/)。

这项工作属于 [KEP #1710](https://www.kubernetes.dev/resources/keps/1710/)，由 [SIG Storage](https://www.kubernetes.dev/community/community-groups/sigs/storage/) 主导。

### DRA 转 Stable 的特性

#### DRA：ResourceClaim 状态，可携带标准化网卡数据

ResourceClaim 的 `.status.devices` 在 Kubernetes v1.37 转为 Stable，它允许 driver 为资源声明中每个已分配的 device 上报该 device 专属的状态数据。这让「device 是怎么配置的」更易看清、更易排障，也便于把 device 与其他服务配合使用。

这对网络设备尤其有用：在这个字段出现之前，如果 Pod 通过 DRA 申请了一块网络设备，系统中没有任何其他组件能知道分配给该网络设备的 IP 地址。新的 status 字段为 DRA driver 提供了一个标准化的方式，把这一信息导出给需要它的组件，从而使 DRA 真正可用于为 Pod 挂载第二块网卡。

这项工作属于 [KEP #4817](https://www.kubernetes.dev/resources/keps/4817/)，由 [SIG Node](https://www.kubernetes.dev/community/community-groups/sigs/node/) 与 [SIG Network](https://www.kubernetes.dev/community/community-groups/sigs/network/) 主导。

#### DRA：通过 DRA Driver 处理扩展资源请求

DRA 扩展资源（Extended Resource）支持在 Kubernetes v1.37 转为 Stable。该特性允许 DRA driver 满足通过传统*扩展资源*机制提出的请求，例如 Pod spec 中的 `abc.example/gpu: 3`，而无需另外部署[device plugin](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/device-plugins/)。

借助这一机制，扩展资源名可以直接分配给某个 DeviceClass。请求该资源的 Pod 随后可以通过 DRA 获得 device 分配，而不必在工作负载中定义 ResourceClaim。

这项工作属于 [KEP #5004](https://www.kubernetes.dev/resources/keps/5004/)，由 [SIG Scheduling](https://www.kubernetes.dev/community/community-groups/sigs/scheduling/) 主导。

#### DRA：device 的 taint 与 toleration

针对由 DRA 管理的物理设备的*taint 与 toleration* 支持，现在于 Kubernetes v1.37 转为 Stable。默认情况下，任何可用 device 都可以被纳入调度考虑。这项增强让 device 调度获得更强的控制力：DRA driver 可以把特定 device 标记为 tainted，使其不会被工作负载选中；集群管理员也可以创建 DeviceTaintRule，按特定筛选条件（例如某个 driver 管理的所有 device）给 device 打上 taint。

这项工作属于 [KEP #5055](https://www.kubernetes.dev/resources/keps/5055/)，由 [SIG Scheduling](https://www.kubernetes.dev/community/community-groups/sigs/scheduling/) 主导。

#### DRA：标准的 numaNode device 属性

Kubernetes v1.37 定义了新的标准 *NUMA node device 属性*。它把 `resource.kubernetes.io/numaNode` 标准化为 device NUMA 节点信息的共享属性名，使不同 DRA driver 管理的 device 可以基于同一个 NUMA 节点进行比较。这避免了每个 driver 各定一套属性名，并为跨 device 识别 NUMA 位置提供了一致方式。这项增强直接以 Stable 形态落地，因为它是一个命名与注册类 KEP，没有特性门控，也不改变 in-tree 行为。

这项工作属于 [KEP #6072](https://www.kubernetes.dev/resources/keps/6072/)，由 [SIG Node](https://www.kubernetes.dev/community/community-groups/sigs/node) 主导。

### Node 声明的特性（Node declared features）

*Node 声明的特性*在 Kubernetes v1.37 转为 Stable，它提供了一套框架，用于声明某个 Node 上支持哪些特定的、受特性门控的 Kubernetes 特性。控制面组件（例如 `kube-scheduler`、准入控制器或 API server 本身）随后可以用它来管理版本偏差（version skew）。

该特性为 Node 引入了新的 `.status.declaredFeatures` 字段，用于声明某个正经历 Alpha → Beta → Stable 阶段的特性。控制面可以借此在混合了不同 node 版本的集群中采取正确的行为。

一旦特性转为 Stable，且控制面可以假定在受支持的版本偏差窗口内所有 node 都支持它们，node 就会停止上报这些特性。

`kubelet` 在启动时确定自己声明的特性，判断依据只有特性门控与节点的静态配置（因此任何变更都需要重启 `kubelet`）。

这项工作属于 [KEP #5328](https://www.kubernetes.dev/resources/keps/5328/)，由 [SIG Node](https://www.kubernetes.dev/community/community-groups/sigs/node/) 主导。

### Storage version migrator

Kubernetes v1.37 中，*StorageVersionMigration API*（`storagemigration.k8s.io/v1`）转为 Stable 并默认启用。它帮助在 API 升级后把既有资源（内置的与自定义的都包括）从旧的存储版本迁移到新的存储版本，例如当首选的存储版本从 `v1beta1` 变成 `v1` 时。它也可用于在静态加密（encryption at rest）配置变更后重写既有数据，让陈旧数据以新的加密设置存储。

过去，集群管理员和 CustomResourceDefinition 作者不得不使用手写的 `kubectl get` 或 `kubectl replace` 脚本，或部署树外的 `kube-storage-version-migrator` 组件来重写既有资源。这些做法往往繁琐、易错，而且难以监控。

要启动一次存储版本迁移，用户需要创建一个声明式的 StorageVersionMigration 对象。Kubernetes 控制面内置的 `StorageVersionMigrator` 控制器会 watch 这些对象，并自动把既有资源迁移到该 API 的默认存储版本。由于 StorageVersionMigration 是标准的 Kubernetes API，CRD 作者可以把它作为 CRD 升级的一部分来触发迁移，而不必单独管理迁移过程。

这项工作属于 [KEP #4192](https://www.kubernetes.dev/resources/keps/4192/)，由 [SIG API Machinery](https://www.kubernetes.dev/community/community-groups/sigs/api-machinery/) 主导。

### Stable：Pod 证书与 Cluster Trust Bundle

[Pod 证书](https://kubernetes.io/docs/reference/access-authn-authz/certificate-signing-requests/#pod-certificate-requests) 与密切相关的 [ClusterTrustBundles](https://kubernetes.io/docs/reference/access-authn-authz/certificate-signing-requests/#cluster-trust-bundles) 都在 Kubernetes v1.37 转为 Stable，为向 Pod 分发私钥、X.509 证书与信任包（trust bundle）提供了一等支持。

要使用它，开发者或管理员需要选择一个 signer 名称，并部署一个*signer 控制器*：它 watch `PodCertificateRequest` 对象，为符合条件的 Pod 签发并刷新证书，同时维护相应的 ClusterTrustBundle 对象——后者包含验证这些证书所需的信任锚。工作负载则通过定义一个带有选定 signer 名称的 `podCertificate` projected volume 来选择加入这套身份机制。工作负载还可以挂载 ClusterTrustBundle projected volume 来加载信任锚信息。

这项工作属于两个 KEP——[KEP #4317](https://www.kubernetes.dev/resources/keps/4317/) 与 [KEP #3257](https://www.kubernetes.dev/resources/keps/3257/)，由 [SIG Auth](https://www.kubernetes.dev/community/community-groups/sigs/auth/) 主导。

## 转为 Beta 的特性

### Kubernetes 中的 Gang scheduling 支持

随着 Kubernetes 成为大规模管理 AI/ML 工作负载事实上的标准，调度 AI/ML 训练作业、HPC 模拟这类工作负载变得比以往更重要。然而调度本身变得困难，因为 Kubernetes 默认调度器逐个调度 Pod，这可能导致一部分 Pod 被调度成功，而另一部分因资源不足留在 pending。这种部分调度会引发死锁，并使集群资源利用低效。

*Gang scheduling* 在 Kubernetes v1.37 转为 Beta，通过 Workload API 与 PodGroup 概念改进了对 gang scheduling 的原生支持。该特性实现了*全有或全无（all-or-nothing）*的调度策略，确保一组被定义好的 Pod 只有在集群有足够资源容纳整组时才会被调度。这项增强的 Beta 毕业还引入了 workload-aware preemption，以避免那些对工作负载推进毫无帮助的过早抢占，并引入 PodGroup 排队，更好地协调相互竞争的工作负载。

重要的是，它解决了多个工作负载被 `kube-scheduler` 同时调度时可能出现的活锁（livelock）场景，防止它们反复互相干扰却毫无进展。

这项工作属于 [KEP #4671](https://www.kubernetes.dev/resources/keps/4671/)，由 [SIG Scheduling](https://www.kubernetes.dev/community/community-groups/sigs/scheduling/) 主导。

下图对比逐个 Pod 调度与 gang scheduling 的差别：

![逐个 Pod 调度会留下半个工作负载在 pending（左）；gang scheduling 以 PodGroup 为单位、按 minCount 判断能否整组放下，资源不足时整组等待而不是部分调度（右）。](/images/posts/kubernetes/754-kubernetes-v1-37-release/01-gang-scheduling.svg)

### Kubernetes 指标的原生直方图支持

Kubernetes 在控制面组件中以 [Prometheus 格式](https://prometheus.io/docs/instrumenting/exposition_formats/)暴露了数百个直方图指标，它们对监控集群健康和排查性能问题至关重要。然而传统的 Prometheus 直方图依赖静态、预定义的桶，迫使人们在数据准确度与内存占用之间做妥协。为缓解这一点，Prometheus 引入了*原生直方图（native histograms）*，用动态的指数桶边界取代固定边界，在显著提升存储效率与查询性能的同时，提供对分布更细粒度的可见性，并完全向后兼容现有监控基础设施。

Kubernetes v1.37 把 Kubernetes 指标的原生直方图支持转为 Beta。在引入 `NativeHistograms` 特性门控的 Alpha 实现基础上，Beta 阶段改进了实现与上线体验。启用后，当请求的抓取协议支持原生直方图（具体是 `PrometheusProto`）时，Kubernetes 组件会同时以传统格式与原生格式暴露直方图，让现有仪表盘与告警继续工作，用户可以按自己的节奏迁移。实现还把在 `init()` 函数中创建的直方图重构为惰性初始化，确保在特性门控被解析之后正确应用原生直方图选项。这些改动提供了更可靠的实现，同时通过特性门控或 Prometheus 侧配置为 Prometheus 3.x 用户保留了安全的上线与回滚路径。

这项工作属于 [KEP #5808](https://www.kubernetes.dev/resources/keps/5808/)，由 [SIG Instrumentation](https://www.kubernetes.dev/community/community-groups/sigs/instrumentation/) 主导。

### WAS：转为 Beta 的特性

#### Workload-aware preemption（工作负载感知抢占）

Kubernetes 传统上在 Pod 层面执行抢占，对于由多个紧密耦合的 Pod 组成的工作负载来说可能效率不高。在 Kubernetes v1.37 中，workload-aware preemption 转为 Beta，允许调度器在做抢占决策时考虑 PodGroup。这帮助调度器在抢占低优先级工作负载时把工作负载作为一个整体来考虑，减少「个别 Pod 被打断，却没能给出足够容量让工作负载继续推进」的情况。

这项工作属于 [KEP #5710](https://www.kubernetes.dev/resources/keps/5710/)，由 [SIG Scheduling](https://www.kubernetes.dev/community/community-groups/sigs/scheduling/) 主导。

#### DRA：面向工作负载的 ResourceClaim 支持

Dynamic Resource Allocation（DRA）允许 Pod 通过 ResourceClaim 申请专用资源。在 Kubernetes v1.37 中，面向工作负载的 DRA ResourceClaim 支持转为 Beta，允许 Workload 与 PodGroup API 把 ResourceClaim 与 ResourceClaimTemplate 关联到成组的 Pod。这使得 ResourceClaim 可以在一个工作负载内共享，而不是为每个 Pod 单独预留；而 ResourceClaimTemplate 可以为 PodGroup 自动创建 claim。

这项工作属于 [KEP #5729](https://www.kubernetes.dev/resources/keps/5729/)，由 [SIG Scheduling](https://www.kubernetes.dev/community/community-groups/sigs/scheduling/) 主导。

### 无 cAdvisor、全 CRI 的容器与 Pod 统计

`kubelet` 历来从 `cAdvisor` 获取容器与 Pod 的统计信息，而 Container Runtime Interface（CRI）本身也暴露了自己的统计信息。同一批指标有两个来源，会让人更难判断某个具体数值究竟来自哪里。

在 Kubernetes v1.37 中，无 cAdvisor、全 CRI 的容器与 Pod 统计增强转为 Beta。该增强扩展 CRI，使其提供 Kubernetes 所需的容器与 Pod 统计，让 `kubelet` 直接从容器运行时获取这些指标，而不必依赖 `cAdvisor`。

这使容器与 Pod 指标朝单一可信来源前进，同时减少了重复的指标采集，并简化了 `kubelet` 收集与暴露这些统计的方式。

该特性在 v1.37 是 Beta，但**默认关闭**；启用 `PodAndContainerStatsFromCRI` 特性门控即可试用。

这项工作属于 [KEP #2371](https://www.kubernetes.dev/resources/keps/2371/)，由 [SIG Node](https://www.kubernetes.dev/community/community-groups/sigs/node/) 主导。

### 在 cgroups v2 上支持 memory QoS

Kubernetes 正在改进其服务质量机制，为 Kubernetes 工作负载提供内存保护与隔离。对于运行 Linux 的节点，*memory QoS* 特性利用内存 request 与 limit 来配置 cgroup 控制项，从而保护已申请的（requested）内存不被回收，并在工作负载触及硬限制之前对其内存使用进行限流。这有助于降低内存压力对内存敏感型工作负载的影响，并提升节点稳定性。

在 Kubernetes v1.37 中，memory QoS 支持转为 Beta。该特性使用 cgroups v2 的内存控制项，例如 `memory.min`、`memory.low` 和 `memory.high`，提供不同级别的内存保护与限流。例如，内存 request 可用于保护内存不被回收，而 `memory.high` 可用于对超过配置阈值的工作负载进行限流。

`MemoryQoS` 特性门控在 v1.37 默认启用。集群运维者可以通过 `kubelet` 的 `memoryReservationPolicy` 设置控制内存保护，并通过 `memoryThrottlingFactor` 配置内存限流。这些默认值的设计目标是：升级到 v1.37 时不会给现有工作负载带来意外的内存限流，同时让运维者可以选择启用额外的内存保护能力。

这项工作属于 [KEP #2570](https://www.kubernetes.dev/resources/keps/2570/)，由 [SIG Node](https://www.kubernetes.dev/community/community-groups/sigs/node/) 主导。

### Pod 级资源管理器（Pod-level resource managers）

在 Kubernetes v1.37 中，*Pod 级资源管理器*在 `PodLevelResourceManagers` 特性门控之后转为 Beta，该门控**默认保持关闭**。启用后，topology、CPU 和 memory 资源管理器在做分配与 NUMA 对齐决策时，可以使用为整个 Pod 定义的资源。这使得把 Pod 作为单一资源单元来管理成为可能，同时仍支持 Pod 内各容器之间不同的资源需求。

借助 Pod 级资源管理，一个 Pod 可以基于其总体资源预算预留一块 NUMA 对齐的 CPU 与内存池。需要独占资源的容器可以从这个池中获得专属份额，而其他容器（例如 sidecar 或辅助工作负载）可以共享剩余资源。这对 AI/ML 和高性能计算这类性能敏感型工作负载尤其有用：把资源保持在同一个 NUMA 节点上彼此靠近，可以提升性能，而不需要 Pod 里的每个容器都拥有独占资源。

该特性也支持容器作用域（container scope），此时容器仍可继续获得独立的 NUMA 对齐分配。这为「一个性能敏感容器与其他不同资源需求的容器共存」的工作负载提供了更多灵活性。

这项工作属于 [KEP #5526](https://www.kubernetes.dev/resources/keps/5526/)，由 [SIG Node](https://www.kubernetes.dev/community/community-groups/sigs/node/) 主导。

### 基于 watch 的路由控制器协调

cloud-controller-manager 库中的路由控制器过去按固定间隔协调路由，默认每 10 秒一次。这可能导致对基础设施提供方的无谓请求——即使什么都没变；也可能在新 Node 加入时延迟路由更新。

*基于 watch 的路由控制器协调* 在 Kubernetes v1.37 转为 Beta。本次发布还为这项工作增加了可观测性：路由控制器原本处于 Alpha 的 `route_sync_total` 指标新增两个标签——`trigger`（`periodic` 或 `node_change`）与 `outcome`（`changed`、`noop` 或 `error`），使运维者能看出周期性协调到底是在真的纠正路由漂移，还是只是跑了个空转（no-op），也能追踪失败的协调。

借助基于 watch 的路由控制器协调，路由控制器可以从 watch 事件触发协调，而不必等下一个固定间隔：只要相关的 Node 发生变化（例如 Node 被添加或删除，或其地址、分配的 Pod CIDR 发生变化），协调就可以立刻开始。较低频率的周期性协调仍然保留，用于捕获过期的路由并保持状态一致。该行为位于 `CloudControllerManagerWatchBasedRoutesReconciliation` 特性门控之后，且默认关闭，因此这次过渡没有改变默认行为。

这减少了对基础设施提供方的无谓请求，同时让新加入 Node 的路由能更快被协调。该变更不改变路由协调逻辑本身，改变的是协调被触发的时机。

这项工作属于 [KEP #5237](https://www.kubernetes.dev/resources/keps/5237/)，由 [SIG Cloud Provider](https://www.kubernetes.dev/community/community-groups/sigs/cloud-provider/) 主导。

### Node 的存储容量打分

`VolumeBinding` 调度器插件一直能基于空闲容量为静态绑定的 PV 对节点打分，但这项打分从未延伸到动态制备（dynamic provisioning）。

当 CSI driver 按需制备新卷时，调度器没有办法优先选择空闲空间更多或更少的节点。

这对本地存储是一个缺口：管理员可能希望 Pod 落在空闲容量最大的节点上，以便为后续卷扩容留出空间；或者希望落在空闲容量最小（但仍足够）的节点上，以便把工作负载紧凑装箱、减少云集群需要运行的节点数。

Kubernetes v1.37 把面向动态制备的存储容量打分转为 Beta，位于 `StorageCapacityScoring` 特性门控之后。该特性最初在 v1.33 以 Alpha 引入，本次发布整合（并弃用）了来自 [KEP #1845](https://www.kubernetes.dev/resources/keps/1845/) 的旧门控 `VolumeCapacityPriority`。启用后，VolumeBinding 插件的 `Score` 扩展点会读取由 driver 的 external provisioner sidecar 发布的 `CSIStorageCapacity` 对象，并像处理静态绑定那样为动态制备的节点打分。管理员通过 `VolumeBindingArgs` 中的 `Shape` 设置来选择策略，默认值是「优先选择可分配量最大的节点」，以便日后还有扩容空间。

该特性只依赖 `StorageCapacityScoring` 这一个门控：静态绑定 PV 的打分在门控一启用时就生效，与任何 CSI driver 无关。driver 只需在自己的 `CSIDriver` 对象上设置 `StorageCapacity: true`，其动态制备的卷才能同样获得容量感知打分。该特性完全可逆，关闭门控会停止所有 VolumeBinding 容量打分——静态与动态一并停止——且不影响已调度的 Pod。

这项工作属于 [KEP #4049](https://www.kubernetes.dev/resources/keps/4049/)，由 [SIG Storage](https://www.kubernetes.dev/community/community-groups/sigs/storage/) 主导。

### 把 CSI 卷挂载上限与 Cluster Autoscaler 集成

Kubernetes v1.37 改进了 Cluster Autoscaler 与 CSI 卷挂载上限的集成：当它为 pending 的 Pod 创建新节点时，能更准确地判断需要多少新节点才能挂载所有使用 CSI 卷的 pending Pod。Cluster Autoscaler 此前已能感知既有节点的 CSI 卷挂载上限，但对「它即将创建的节点」一无所知，这意味着它可能低估扩容规模，即使加了容量，使用卷的 Pod 仍然 pending。这个问题在调度侧还会叠加：`NodeVolumeLimits` 插件把「没有发布 CSI driver 信息的节点」视为「完全没有上限」，于是一个刚创建、还没上报 `CSINode` 对象的节点可能被塞进超过它实际能挂载数量的卷型 Pod——这是一个竞态，此前集群管理员无从关闭。

Kubernetes v1.37 把 CSI 感知的自动扩缩容转为 Beta，位于 `VolumeLimitScaling` 特性门控之后，该特性最初在 v1.35 以 Alpha 引入。Cluster Autoscaler 现在针对模板化的 `CSINode` 对象运行扩容模拟，因此无论是扩展现有节点组还是从零扩起，都能正确计入挂载上限。在调度侧，管理员可以按 `CSIDriver` 通过新的 `PreventPodSchedulingIfMissing` 字段选择加入：阻止把 Pod 放置到尚未上报其 driver 的节点上，并配有专门的 `CSIDriverMissingOnNode` 与 `CSINodeMissing` 错误，使这类调度失败更易排查。Beta 阶段为缩容行为与 CSI 选择加入场景补充了 e2e 覆盖，并更新 `failed_scale_ups_total` 与 `scaled_up_nodes_total` 指标以包含 CSI driver 信息。autoscaler 与调度器的改动都严格是选择加入的：关闭该特性门控就恢复到今天的默认行为——在缺少 `CSINode` 数据的节点上不限 Pod 数量，因此那些还在用非 CSI 感知 autoscaler（例如 Karpenter）的发行版与管理员不会被强行带入新行为。

这项工作属于 [KEP #5030](https://www.kubernetes.dev/resources/keps/5030/)，由 [SIG Autoscaling](https://www.kubernetes.dev/community/community-groups/sigs/autoscaling/) 主导。

### 上报 PVC 的最后使用时间

`PersistentVolumeClaim` 往往比创建它的工作负载活得更久。当应用被删除或迁移后，它的 PVC 留了下来，占用存储、增加成本。

Kubernetes v1.37 把 PVC「最后使用」追踪转为 Beta，位于 `PersistentVolumeClaimUnusedSinceTime` 特性门控之后。该特性在 Alpha（v1.36）时默认关闭，现在默认启用。

它给 `PersistentVolumeClaimStatus` 新增了一个 `Unused` 条件，由既有的 PVC 保护控制器维护：当最后一个引用该 PVC 的非终结（non-terminal）Pod 消失后，条件变为 `Status=True (Reason=NoPodsUsingPVC)`；只要又有 Pod 开始引用它，就回到 `Status=False (Reason=PodUsingPVC)`。该条件的 `lastTransitionTime` 同时充当「从何时起未被使用」的时间戳，因此管理员可以查询某个 PVC 到底空闲了多久，而 Kubernetes 既不追踪最后是哪个 Pod 用了它，也不做任何删除决策——那完全留给管理员。

有一点值得注意：这个时间戳反映的是控制器观察到「没有 Pod 使用该 PVC」的时刻，而不是基础设施层真正卸载卷的那一刻，所以上报的空闲时间可能略短于真实值，但绝不会高估。

这项工作属于 [KEP #5541](https://www.kubernetes.dev/resources/keps/5541/)，由 [SIG Storage](https://www.kubernetes.dev/community/community-groups/sigs/storage/) 主导。

### etcd RangeStream 支持

`etcd` 的一元（unary）`Range` RPC 会在内存中构建完整响应之后再发回，这在规模上就成了问题。在一次大的 list 中——比如 kube-apiserver 在大集群上预热 watch cache 时——原始键值切片、它的 protobuf 序列化形式、以及 gRPC 发送缓冲区必须同时在内存中共存，由此产生的尖峰也会波及 kube-apiserver。分页其实并没有真正解决底层开销，因为每一页仍然要遍历整棵 B-tree 索引来重算结果总数，把本应是 `O(limit)` 的操作在每一页都变成 `O(total_keys)`。

Kubernetes v1.37 直接在 Beta 阶段提供 `etcd` 的 `RangeStream` 支持，位于 `EtcdRangeStream` 特性门控之后（仅 `kube-apiserver`，**默认开启**）。本次发布新增了一个服务端流式（server-streaming）的 `RangeStream` RPC，它复用既有的 `RangeRequest`，但返回分块而不是一整块缓冲数据：服务端在内部做分页，并采用自适应块大小（每个块的目标大小根据 `MaxRequestBytes` 和已观察到的值大小调整），钉住（pin）单个 MVCC revision 以保证合并后的流保持快照一致，同时键总数取自流式传输过程中持续累加的计数，而不是另外走一遍索引。

`kube-apiserver` 的 watch cache 初始化是主要消费者，它现在会在每个块到达时内联解码成合成的 *created* 事件，而不是先在内存中组装完整列表；当 `WatchList` 被禁用时，直接调用 `GetList` 也会得到同样处理。

该特性需要 `etcd` 3.7+；面对更旧的 `etcd`，`kube-apiserver` 会检测到 Unimplemented 响应并自动回退到一元 `Range`，行为零变化。如果钉住的 revision 在流式传输中途被压缩（compaction），`kube-apiserver` 会像处理任何其他 watch cache 初始化失败一样重试，这并不比今天分页 List 调用已经可能遇到的压缩竞态更糟。Beta 毕业标准包括一项在 5000 节点集群上测量大 list 延迟的可扩展性测试，同时随附 `etcdctl get --stream`，方便任何想直接把玩这个新 RPC 的人。

这项工作属于 [KEP #5966](https://www.kubernetes.dev/resources/keps/5966/)，由 [SIG etcd](https://www.kubernetes.dev/community/community-groups/sigs/etcd/) 主导。

### 并发 watch 对象解码

`kube-apiserver` 在单个 goroutine 上逐个解码并转换来自 `etcd` 的每一个 watch 事件，因此一次慢的逐事件转换——最典型的是 CRD conversion webhook 调用——就会阻塞排在它后面的所有事件。对内置资源来说这大多只是麻烦，但对一个「served 版本与 stored 版本不同」的 CRD，串行转换一个冷缓存可能要花几分钟。如果这超过了 `etcd` 默认 5 分钟的压缩间隔，缓存开始读取的那个 revision 会在初始化完成之前就被压缩，watch 无法继续，初始化只能重启，而对足够大的资源来说永远不会收敛，其间每个试图 list 或 watch 它的客户端都会收到错误。

`ConcurrentWatchObjectDecode` 门控其实自 v1.31 起就处于 Beta（默认关闭），Kubernetes v1.37 把它默认开启。启用后，解码/转换步骤被移到一个有界的 worker goroutine 池上（默认 10 个，这个值来自一轮扫描，扫描显示收益在 8–12 附近趋于平缓），而不是单个 goroutine；再由一个收集器在投递之前把事件按原始顺序重新装配，因此事件顺序被精确保持。在超过 15 万 Pod 的基准测试中，仅并发解码一项就把缓存初始化时间削减约 40%，若叠加本次同样落地的 `EtcdRangeStream` 特性（见 KEP 5966），则约削减 55%。需要关注的主要取舍是 conversion webhook 的负载：开启该特性后，缓存初始化期间最多可以有 10 个转换并发打到 webhook，而不是一次一个。总调用量不变，变的只是同时并发的数量，所以这主要影响那些把自身并发上限设在 10 以下的 webhook。

这项工作属于 [KEP #6178](https://www.kubernetes.dev/resources/keps/6178/)，由 [SIG API Machinery](https://www.kubernetes.dev/community/community-groups/sigs/api-machinery/) 主导。

下图是这两项优化叠加后的 watch cache 初始化路径：

![watch cache 初始化路径：RangeStream 以自适应大小的块流式返回，kube-apiserver 边到达边解码，并发解码把逐事件转换放到 10 个 worker 上、由收集器重排后投递；超出 APF 容量的请求以 429 拒绝。](/images/posts/kubernetes/754-kubernetes-v1-37-release/02-watch-cache-init.svg)

### 陈旧控制器缓解（Stale controller mitigation）

`kube-controller-manager` 中的每个控制器都基于一份由 watch `kube-apiserver` 构建的本地缓存工作，而这个 watch 流只是最终一致的。一次变更可能在毫秒内出现，也可能在负载下花上数秒甚至数分钟。如今运维者对这种滞后没有任何可见性，也无法区分「正常延迟」与「某个控制器已经严重失步」，于是一个控制器可能持续针对已经过时的世界视图做协调。

陈旧控制器缓解自 v1.36 起就是 Beta，按控制器通过 `StaleControllerConsistency<Controller>` 特性门控默认启用；Kubernetes v1.37 把它扩展到 HorizontalPodAutoscaler 控制器，并新增了下文描述的熔断变体与额外指标。

核心机制是一条*read your writes*（读己所写）保证：client-go 的 `ResourceEventHandlerFuncs` 新增了 `BookmarkFunc` 回调，使控制器能可靠地追踪它所关心对象的 resource version，即使遇到既有 add/update/delete 回调会漏掉的边界情况。控制器记录自己写入的 resource version，并在下一次协调时跳过并重新入队，直到它的 informer 缓存真正追上那次写入。DaemonSet 控制器是个好例子：它追踪 DaemonSet → Pod 的 resource version，从而不会针对自己过时的 Pod 缓存重复协调。

第二个熔断变体针对 node-lifecycle 这类延迟敏感的控制器——它们否则可能从缓存中读到过时的 node lease，错误地判定其已过期；取而代之的是，它会在做出破坏性决策时做一次实时 GET，并把缓存标记为「未就绪」直到追上，而不是基于陈旧读采取行动。

`StaleControllerConsistency` 门控缓解机制本身（最初限定在 KCM 标记为高规模的控制器上），`MonitorInformerStaleness` 是另一个只做观测的门控，每 5 秒直接轮询 apiserver，纯粹用于暴露 informer 缓存实际落后多少；`AtomicFIFO` / `UnlockWhileProcessingFIFO` 则是该缓解机制所依赖的底层 client-go workqueue 管道。这些都不会改变默认的协调器行为；一个被暂停并重新入队的控制器看起来像是卡住了，其实只是在等自己的缓存，而且由于它做的事都不可逆，回滚是干净的。

这项工作属于 [KEP #5647](https://www.kubernetes.dev/resources/keps/5647)，由 [SIG API Machinery](https://www.kubernetes.dev/community/community-groups/sigs/api-machinery/) 主导。

### 基于清单的准入控制配置

在 Kubernetes 中，准入控制负责在资源被 API server 接受之前对其强制实施策略。然而，通过 Kubernetes API 配置的准入 webhook 与策略，在集群启动期间依赖 API server 和 etcd，并且无法保护准入配置资源本身。这在集群引导（bootstrap）期间造成一个缺口，并允许拥有足够特权访问权限的用户修改或移除关键的准入策略。

在 Kubernetes v1.37 中，[基于清单的准入控制](https://kubernetes.io/docs/reference/access-authn-authz/manifest-admission-control/)配置转为 Beta，允许准入 webhook 与基于 CEL 的策略从磁盘上的清单文件加载，并从 API server 启动起即强制执行。由于该配置独立于 Kubernetes API 管理，它也能保护基于 API 的准入资源不被修改。清单文件会被 watch 变更，合法的更新会被自动重新加载，而非法更新会让先前加载的配置保持原样。

这项工作属于 [KEP #5793](https://www.kubernetes.dev/resources/keps/5793/)，由 [SIG API Machinery](https://www.kubernetes.dev/community/community-groups/sigs/api-machinery/) 主导。

### 改进对不可解密资源的处理

Kubernetes 把资源存储在 etcd 中，可以用静态加密来保护敏感数据。然而，当已加密的资源再也无法解密时（例如加密密钥不可用），API server 就无法正常读取或管理这些资源。这会在集群中留下无法通过 Kubernetes API 访问的资源，需要管理员手动修改底层的 etcd 数据才能恢复。

Kubernetes v1.37 包含对集群管理员的 Beta 支持：识别并移除 API server 无法解密的资源。

该支持此前为 Alpha，在 Kubernetes v1.32 引入，它允许通过 Kubernetes API 移除有问题的 API 资源，而不是直接操作 etcd 文件。该特性还为管理员提供了在删除前核验受影响资源的保护措施。

这项工作属于 [KEP #3926](https://www.kubernetes.dev/resources/keps/3926/)，由 [SIG Auth](https://www.kubernetes.dev/community/community-groups/sigs/auth/) 主导。

## Alpha 新特性

### StatefulSet 滚动更新的新 `Recreate` 策略

Kubernetes v1.37 为 StatefulSet 的滚动更新引入了 `Recreate` 策略。StatefulSet API 此前只提供两种更新策略：OnDelete（手动）与 RollingUpdate（自动，默认）。与 Deployment 类似，`Recreate` 更新策略会先删除 StatefulSet 的所有 Pod，再创建反映 `.spec.template` 修改的新 Pod。使用该策略需要启用 `StatefulSetRecreateStrategy` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#StatefulSetRecreateStrategy)。

这项工作属于 [KEP #3541](https://www.kubernetes.dev/resources/keps/3541/)，由 [SIG Apps](https://www.kubernetes.dev/community/community-groups/sigs/apps/) 主导。

### DRA：值得关注的 Alpha 特性

#### DRA：节点可分配资源请求

Kubernetes v1.37 改进了通过 DRA 管理 CPU、内存、大页等节点资源的 Alpha 支持。它统一了标准资源与 DRA 资源的计量方式，帮助避免同一份节点容量被重复计算。

本次更新引入了两个不同的 API 字段：`mapping`（用于直接建模核心资源的 device，例如 CPU/内存 DRA driver）与 `overhead`（例如加速器设备的辅助主机内存）。kubelet 现在会在 Pod 与容器的 cgroup 上强制执行这些分配，并与 Memory QoS、OOM 分数计算以及 in-place Pod resize 集成。

这项工作属于 [KEP #5517](https://www.kubernetes.dev/resources/keps/5517/)，由 [SIG Scheduling](https://www.kubernetes.dev/community/community-groups/sigs/scheduling/) 主导，[SIG Node](https://www.kubernetes.dev/community/community-groups/sigs/node/) 参与。

#### DRA：派生属性（derived attributes）

Kubernetes v1.37 引入 [DRA 中的派生属性](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-api/#derived-attributes) 的 Alpha 支持。工作负载可以用 CEL 表达式从 device 信息创建虚拟属性，并在选择相关联的 device 时使用它们。

这让 GPU 与网卡这类 device 的共置变得更容易，即使它们的 driver 使用不同的属性名或格式。例如，工作负载可以派生出一个共享的 NUMA 标识符，并用它来选择拓扑匹配的 device。

这项工作属于 [KEP #6080](https://www.kubernetes.dev/resources/keps/6080/)，由 [SIG Scheduling](https://www.kubernetes.dev/community/community-groups/sigs/scheduling/) 主导，[SIG Network](https://www.kubernetes.dev/community/community-groups/sigs/network/) 参与。

#### DRA：device 兼容组（compatibility groups）

DRA 可用于管理支持不同分区或虚拟化方案的 device。然而其中某些配置无法在同一块物理设备上共存，例如 GPU 上的 MIG 与 vGPU。此前，这类不兼容只能在设备准备（device preparation）阶段才被发现，而那时调度器已经做出决策。

在 Kubernetes v1.37 中，DRA 增加了 device 兼容组，允许资源 driver 描述哪些 device 可以被一起分配。调度器可以在做分配决策时使用这一信息，防止把不完整的 device 组合分配在一起，避免因 device 配置不完整导致的 Pod 启动失败。

这项工作属于 [KEP #5963](https://www.kubernetes.dev/resources/keps/5963/)，由 [SIG Scheduling](https://www.kubernetes.dev/community/community-groups/sigs/scheduling/) 主导。

### 面向 in-place Pod resize 的调度器抢占

Kubernetes v1.37 引入了*面向 in-place Pod resize 的调度器抢占*，位于（选择加入的 Alpha）`InPlacePodVerticalScalingSchedulerPreemption` 特性门控之后。这一变更填补了核心的 [in-place Pod 垂直扩缩容](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-resize-inplace)特性转为 Stable 之后留下的重要能力缺口：如果一个正在运行的 Pod 申请了超出节点可用容量的额外资源，`kubelet` 会把该请求标记为 `Deferred`，让 Pod 一直等到节点上有足够资源。借助这项增强，Kubernetes 控制面可以主动在已满载的节点上腾出容量、抢占低优先级工作负载，使关键的高优先级应用那些处于 pending 的 in-place resize 得以成功。

这项工作属于 [KEP #5836](https://www.kubernetes.dev/resources/keps/5836/)，由 [SIG Scheduling](https://www.kubernetes.dev/community/community-groups/sigs/scheduling/) 主导。

### 内存后备卷的动态调整

同样建立在 in-place Pod 垂直扩缩容之上的，是 Alpha 的*内存后备卷 in-place 扩缩容*特性。它扩展了 Pod 的 `/resize` 子资源——此前该子资源只支持在不重启容器的前提下动态调整 CPU 与内存——使其支持更新运行中 Pod 上内存后备（`medium: Memory`）的 `emptyDir` 卷的 `sizeLimit`。当通过 `/resize` 子资源显式调整卷的 `sizeLimit` 时，kubelet 会动态更新底层的 tmpfs 挂载，过程中不中断容器，同时安全地避免内存不足（OOM）错误或误报的驱逐触发。这对依赖内存内临时存储的有状态、内存密集型工作负载尤其有用，让它们能随容器内存容量一起动态扩展存储上限，而无需承受 Pod 重启或应用停机。

这是一个选择加入、默认关闭的 Alpha 特性。要试用它，请启用 `InPlacePodVerticalScalingMemoryBackedVolumes` 特性门控。

这项工作属于 [KEP #6030](https://www.kubernetes.dev/resources/keps/6030/)，由 [SIG Node](https://www.kubernetes.dev/community/community-groups/sigs/node/) 与 [SIG Storage](https://www.kubernetes.dev/community/community-groups/sigs/storage/) 主导。

### Node 的专用生命周期管理

有多个 Kubernetes 组件需要了解 Node 的生命周期状态，而今天每个组件都是根据自己的那套组合来推断的：Node 就绪状态、taint、Pod 状态、标签、注解以及云厂商 API。这项增强在 Node 上引入了众所周知的生命周期条件，为管理员提供一个由 Kubernetes 自己拥有的、发布生命周期状态的统一位置，供核心控制器与生态工具消费。这些新的 Node Condition 是：`DrainInProgress`、`Drained`、`MaintenancePlanned`、`MaintenanceInProgress` 与 `GracefulNodeShutdownInProgress`。

这项工作属于 [KEP #5683](https://www.kubernetes.dev/resources/keps/5683/)，由 [SIG Node](https://www.kubernetes.dev/community/community-groups/sigs/node/) 主导。

### WAS：值得关注的 Alpha 特性

#### CompositePodGroup API

此前的版本引入了对扁平结构工作负载的 gang scheduling 支持，而现代 AI/ML 工作负载更复杂、调度需求也更精细。在 Kubernetes v1.37 中，新的 Alpha `CompositePodGroup` API 允许 Kubernetes 把复杂工作负载描述为组的层级结构，而不是一组扁平的 Pod。这使得多级 gang scheduling、workload-aware preemption 与拓扑感知调度成为可能。

这项工作属于 [KEP #6012](https://www.kubernetes.dev/resources/keps/6012/)，由 [SIG Scheduling](https://www.kubernetes.dev/community/community-groups/sigs/scheduling/) 主导。

#### Workload Aware Scheduling 控制器 API

作为 Alpha 特性，Kubernetes v1.37 提供了一个通用框架，用于把工作负载控制器（例如 JobSet、TrainJob、LWS、RayJob，以及 `Job` 这类核心工作负载）与 *Workload-aware Scheduling*（WAS）集成。

该框架提供可复用的 `scheduling.k8s.io` API 原语，例如*拓扑约束*与*中断策略*，以及负责创建调度资源的共享库。这让各控制器可以一致地、原生地在自己的 API 中暴露 WAS 能力，而不必各自重复实现同样的调度逻辑。

这项工作属于 [KEP #6089](https://www.kubernetes.dev/resources/keps/6089/)，由 [SIG Scheduling](https://www.kubernetes.dev/community/community-groups/sigs/scheduling/) 主导。

#### 把工作负载 API 与 Job 控制器集成

该特性最初在 Kubernetes v1.36 引入，功能有限；它建立在 [Workload Aware Scheduling 控制器 API](#workload-aware-scheduling-controller-apis) 之上，在 Kubernetes v1.37 为 `batch/v1` 的 Job 新增了面向用户的 `spec.scheduling` 字段，允许用户显式配置调度策略、拓扑约束、中断模式与资源 claim。如果省略 `spec.scheduling`，Job 默认使用 Basic 调度，保持既有行为，同时仍会创建一个 Basic 的 Workload/PodGroup 供 workload-aware scheduling 使用，但不施加 minCount 门槛。用户可以显式选择加入 Gang 调度，此时 `minCount` 默认为 Job 的 parallelism，控制器会使用共享的 `workloadbuilder` 库把调度配置翻译成相应的 Workload 与 PodGroup 对象，而不是各自实现一套翻译逻辑。

这项工作属于 [KEP #5547](https://www.kubernetes.dev/resources/keps/5547/)，由 [SIG Scheduling](https://www.kubernetes.dev/community/community-groups/sigs/scheduling/) 主导。

### 面向 `nftables` 的 localhost NodePort 用户态代理

Kubernetes v1.37 为 `nftables` 的 `kube-proxy` 后端增加了一个选择加入的用户态代理，使 NodePort Service 可以通过 `localhost` 经 IPv4 与 IPv6 访问。这填补了 `nftables` 与 `iptables` 后端之间的一个缺口，因为 `nftables` 此前无法提供 localhost NodePort。

当 `kube-proxy` 的 `--nodeport-addresses` 配置中包含 `localhost` 或环回地址时，该代理会被启用。这对本地容器镜像仓库这类依赖 `localhost:<NodePort>` 连接的工作负载很有用。`iptables` 与 `ipvs` 后端的既有行为不变。

这项工作属于 [KEP #6032](https://www.kubernetes.dev/resources/keps/6032/)，由 [SIG Network](https://www.kubernetes.dev/community/community-groups/sigs/network/) 主导。

## 其他值得注意的变更

### StatefulSet 的 `maxUnavailable` 恢复默认开启

StatefulSet 的 `maxUnavailable` 字段在 Kubernetes v1.37 中恢复默认启用（此前在 v1.36 观察到一个 bug）。

该 bug 的表现是：一个有缺陷的初始 StatefulSet revision 创建出的 Pod 永远不会就绪，而在启用 `MaxUnavailableStatefulSet` 时，StatefulSet 控制器无法把该 Pod 更新到更新、更正确的 revision。bug 触发时，受影响的 Pod 可能无限期卡在 CrashLoopBackOff 状态（见 [kubernetes#137409](https://github.com/kubernetes/kubernetes/issues/137409)）。

### 改进 `nftables` 性能

kube-proxy 现在使用内核的 netlink 接口执行 nftables 规则操作，绕过了 `nft` 命令行工具。这让 kube-proxy 在查看与管理其 nftables 规则时更高效，提升了规则管理的性能。

### client-go 中的 context 处理与上下文日志

client-go 中对 context 传播与上下文日志（contextual logging）的支持已经完成，只有少数认证插件的日志调用仍依赖全局 klog logger，因为底层 API 不支持传递 context。

> 💡 **译注**：为什么「context 传播」值得单独写进发布说明？因为它的作用是让一个请求的取消与超时能沿调用链一路传递下去——客户端断开时，与之相关的所有重试、队列、等待都能立即放弃，而不是继续空跑直到超时。上下文日志则是它的孪生兄弟：日志行里带上同一个请求的 traceID 与字段，才能把一次 API 调用在各层产生的日志串成一条链路。client-go 完成这项改造，意味着基于它构建的控制器与 operator 只需按统一方式传 context，就能同时拿到取消语义与可关联的日志，而不必各自维护旁路方案。

## v1.37 中的毕业、弃用与移除

### 转为 Stable

这里列出所有转为 Stable（也称正式可用）的特性。包含新特性与 Alpha 转 Beta 的完整更新列表，请见 release notes。

本次发布共有 16 项增强被提升为 Stable：

- [加速递归 SELinux 标签变更](https://www.kubernetes.dev/resources/keps/1710/)
- [ClusterTrustBundles](https://www.kubernetes.dev/resources/keps/3257/)
- [Pod 证书](https://www.kubernetes.dev/resources/keps/4317/)
- [允许把任意 FQDN 设为 Pod 的 hostname](https://www.kubernetes.dev/resources/keps/4762/)
- [DRA：Resource Claim 状态，可携带标准化网卡数据](https://www.kubernetes.dev/resources/keps/4817/)
- [HorizontalPodAutoscaler 的可配置容差](https://www.kubernetes.dev/resources/keps/4951/)
- [放宽 Service 名称的校验](https://www.kubernetes.dev/resources/keps/5311/)
- [为 Device Plugin 与 DRA 在 Pod Status 中增加 Resource Health Status](https://www.kubernetes.dev/resources/keps/4680/)
- [DRA：device 的 taint 与 toleration](https://www.kubernetes.dev/resources/keps/5055/)
- [DRA：通过 DRA Driver 处理扩展资源请求](https://www.kubernetes.dev/resources/keps/5004/)
- [Node 声明的特性](https://www.kubernetes.dev/resources/keps/5328/)
- [为 sandbox 创建增加条件](https://www.kubernetes.dev/resources/keps/3085/)
- [把 Storage Version Migrator 移入树内](https://www.kubernetes.dev/resources/keps/4192/)
- [更健壮的 Watchcache 初始化](https://www.kubernetes.dev/resources/keps/4568/)
- [DRA：标准的 numaNode device 属性](https://www.kubernetes.dev/resources/keps/6072/)
- [metrics.k8s.io API 定义](https://www.kubernetes.dev/resources/keps/5207/)
- [KYAML](https://www.kubernetes.dev/resources/keps/5295/)

## 弃用、移除与社区动态

随着 Kubernetes 的发展与成熟，为了项目整体健康，特性可能被弃用、移除，或替换成更好的方案。关于这一流程的更多细节，请见 Kubernetes 的[弃用与移除策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)。其中许多弃用与移除已在[《弃用与移除》博客](https://kubernetes.io/blog/2026/07/31/kubernetes-v1-37-sneak-peek/)中公布。

### 弃用 `kube-dns`

自 Kubernetes v1.13 起，CoreDNS 一直是默认的集群 DNS add-on，而 `kube-dns` 此后就再没跟上过：EndpointSlices 与双栈 Service 这类特性在它里面都不可用。

Kubernetes 已经退役了 kube-dns 子项目，并把 node-local-dns 拆分到独立的[仓库](https://github.com/kubernetes-sigs/node-local-dns)，在那里它继续得到维护，并能与 CoreDNS 配合工作。预计在 v1.40 之后不会再为 kube-dns 构建新包。

如果你还在运行 `kube-dns`，请[开始规划把集群迁移到 CoreDNS](https://kubernetes.io/docs/tasks/administer-cluster/coredns/)。

### 弃用 `kube-proxy` 对 `ipvs` 模式的支持

`kube-proxy` 对 `ipvs` 模式的支持是在 v1.8 引入的，用来解决 `iptables` 的性能瓶颈。然而，仅靠内核的 `ipvs` API 无法完整实现 Kubernetes Service，因此 `ipvs` 模式底下仍在继续使用 `iptables`（见 [KEP-3866，"The ipvs mode of kube-proxy will not save us"](https://github.com/kubernetes/enhancements/blob/master/keps/sig-network/3866-nftables-proxy/README.md#the-ipvs-mode-of-kube-proxy-will-not-save-us)）。

在 `ipvs` 模式下运行的集群（或在 KubeProxyConfiguration 中写了 `mode: ipvs` 的集群），现在启动时会打印一条弃用告警。弃用时间线如下：

- 到 v1.40，`kube-proxy` 的 `ipvs` 模式预期默认关闭（仍可通过特性门控选回）
- 到 v1.43，`ipvs` 模式的支持将被彻底移除（[KEP #5495, Graduation Criteria](https://github.com/kubernetes/enhancements/blob/master/keps/sig-network/5495-deprecate-ipvs-mode-in-kube-proxy/README.md#graduation-criteria)）

要确认当前跑的是哪种模式，可以用：

```
kubectl -n kube-system get configmap kube-proxy -o jsonpath='{.data.config\.conf}' | grep 'mode:'
```

想了解这次弃用背后的理由，见 [KEP #5495](https://www.kubernetes.dev/resources/keps/5495/)。

### `kubectl`：`kubectl run --filename/-f` 将被弃用

`kubectl run` 的 `--filename`（或 `-f`）标志正在被弃用，因为生成的 Pod 始终是纯粹由 `NAME`、`--image` 这类 CLI 参数构建出来的。

原始 issue 与讨论见 [kubernetes/kubernetes#138671](https://github.com/kubernetes/kubernetes/issues/138671)。

### `kubelet`：static Pod 不能再引用 Secret 或 ConfigMap

Static Pod 从来就不该直接读取 API 资源，因为它们并不是通过 API server 创建的——但一个 bug 让它们可以通过 `configMapRef`、`secretRef` 这类字段引用 Secret 或 ConfigMap。这个 bug 现已修复：从 v1.37 起，这类引用被严格禁止，此前用于绕过该限制的 `PreventStaticPodAPIReferences` 特性门控也已被移除。

原始 issue 与讨论见 [kubernetes/kubernetes#140226](https://github.com/kubernetes/kubernetes/issues/140226)。

### 进行中的重大变更：未来移除对 cgroup v1 的支持

随着现代 Linux 发行版与容器运行时默认使用 [cgroup v2](https://kubernetes.io/docs/concepts/architecture/cgroups/)，对遗留的 cgroup v1 的支持正被正式淘汰。自 v1.35 起，`failCgroupV1` 设置的默认值就是 true。因此，除非显式覆盖配置，`kubelet` 在任何仍依赖 cgroup v1 的节点上都会初始化失败。

```
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
failCgroupV1: false # temporary override
```

这个覆盖只能当作短期补救。像 memory QoS、内存后备卷的 in-place 扩缩容这类高级资源管理能力，只在 cgroups v2 上工作。虽然该覆盖在 Kubernetes v1.37 中仍然可用，但用户应尽快迁移到 cgroups v2，因为对 cgroups v1 的支持计划在未来版本中移除。

想进一步了解这次弃用，请参考 [KEP #5573](https://www.kubernetes.dev/resources/keps/5573/)。

### Release notes

Kubernetes v1.37 发布的完整细节见我们的 [release notes](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.37.md)。

### 可用性

[Kubernetes v1.37](https://kubernetes.io/releases/1.37/) 可从 [Kubernetes 下载页](https://kubernetes.io/releases/download/)下载，或直接在 [GitHub](https://github.com/kubernetes/kubernetes/releases/tag/v1.37.0) 获取。

要开始使用 Kubernetes，请查阅[这些教程](https://kubernetes.io/docs/tutorials/)，或用 [minikube](https://minikube.sigs.k8s.io/) 在本地运行 Kubernetes 集群。你也可以用 [kubeadm](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/) 轻松安装 v1.37。

### 发布团队

Kubernetes 之所以可能，离不开社区的支持、投入与辛勤工作。每个发布团队都由专注的社区志愿者组成，他们共同构建构成你依赖的 Kubernetes 发布的众多部件。

这需要来自社区各个角落的人发挥专业技能，从代码本身到文档与项目管理。

我们要感谢整个[发布团队](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.37/release-team.md)，感谢他们为向社区交付 Kubernetes v1.37 而付出的无数小时。

发布团队的成员既有首次担任 shadow 的新人，也有历经多个发布周期锤炼、再次回归的团队负责人。

特别感谢我们的发布负责人 [Dipesh Rawat](https://github.com/dipesh-rawat)，感谢他支持我们走完一个成功的发布周期，为我们发声，确保我们都能以最好的方式做出贡献，并不断挑战我们去改进发布流程。

### 项目活跃度

CNCF 的 K8s [DevStats](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&var-period=m&var-repogroup_name=All) 项目汇总了许多与 Kubernetes 及各子项目活跃度相关的有趣数据点。

这涵盖从个人贡献到参与贡献的公司数量等各方面，展示了为演进这个生态所投入努力的深度与广度。

在 v1.37 的发布周期中——从 2026 年 5 月 18 日到 8 月 26 日，历时 15 周——对 Kubernetes 的贡献最多来自 212 家不同公司和 1,754 位个人。

数据来源：

- [为 Kubernetes 贡献的公司](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&from=1779058800000&to=1787781600000&var-period=d28&var-repogroup_name=All&var-repo_name=kubernetes%2Fkubernetes)
- [整个生态的贡献](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&from=1779055200000&to=1787781600000%20&var-period=d28&var-repogroup_name=All&var-repo_name=kubernetes%2Fkubernetes)

我们所说的「贡献」是指：有人提交 commit、做代码评审、发表评论、创建 issue 或 PR、评审 PR（包括博客与文档），或对 issue 与 PR 发表评论。

如果你有兴趣贡献，请查看我们的[入门](https://www.kubernetes.dev/docs/guide/#getting-started)页面。

### 活动更新

探索全球即将举行的 KubeCon：

- [KubeCon + CloudNativeCon China](https://www.lfopensource.cn/kubecon-cloudnativecon-openinfra-summit-pytorch-conference-china/)：2026 年 9 月 7–9 日，中国上海
- [KubeCon + CloudNativeCon North America](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)：2026 年 11 月 9–12 日，美国盐湖城

探索 2026 年余下时间即将举行的 Kubernetes Community Days（KCD）：

#### 2026 年 9 月

- [KCD x Ceph x OpenInfra Day Korea](https://community2.cncf.io/events/details/cncf-kcd-south-korea-presents-kcd-x-ceph-x-openinfra-day-korea-2026/)：2026 年 9 月 1 日，韩国首尔
- [KCD San Francisco Bay Area](https://community2.cncf.io/events/details/cncf-kcd-sf-bay-area-presents-kcd-san-francisco-bay-area-2026/)：2026 年 9 月 1 日，美国山景城
- [KCD Washington DC](https://community2.cncf.io/events/details/cncf-kcd-washington-dc-presents-kcd-washington-dc-2026/)：2026 年 9 月 15 日，美国华盛顿特区
- [KCD Gujarat](https://community2.cncf.io/events/details/cncf-kcd-gujarat-presents-kcd-gujarat-2026/)：2026 年 9 月 19 日，印度艾哈迈达巴德
- [KCD São Paulo](https://community2.cncf.io/events/details/cncf-kcd-brasil-presents-kcd-sao-paulo-2026/)：2026 年 9 月 26 日，巴西圣保罗
- [KCD Sofia](https://community2.cncf.io/events/details/cncf-kcd-sofia-presents-kubernetes-community-days-sofia-2026/)：2026 年 9 月 29 日，保加利亚索非亚

#### 2026 年 10 月

- [KCD UK – Edinburgh](https://community2.cncf.io/events/details/cncf-kcd-uk-presents-kubernetes-community-days-uk-edinburgh-2026/)：2026 年 10 月 19–20 日，英国爱丁堡
- [KCD Nigeria](https://community2.cncf.io/events/details/cncf-kcd-nigeria-presents-kcd-nigeria-2026-telling-the-african-cloud-native-story/)：2026 年 10 月 24 日，尼日利亚拉各斯

#### 2026 年 11 月

- [KCD Porto](https://community2.cncf.io/events/details/cncf-kcd-porto-presents-kcd-porto-2026-collab-with-devops-days-portugal/)：2026 年 11 月 19–20 日，葡萄牙波尔图
- [KCD Hangzhou](https://sessionize.com/kcd-hangzhou-2026/)：2026 年 11 月 28 日，中国杭州

#### 2026 年 12 月

- [KCD Suisse Romande](https://community2.cncf.io/events/details/cncf-kcd-suisse-romande-presents-kcd-suisse-romande-2026/)：2026 年 12 月 9–10 日，瑞士梅兰
- [KCD Provence](https://community2.cncf.io/events/details/cncf-kcd-provence-presents-kcd-provence-2026/)：2026 年 12 月 10 日，法国艾克斯普罗旺斯
- [KCD Florida – Miami](https://community2.cncf.io/events/details/cncf-kcd-florida-presents-kcd-florida-2026-miami/)：2026 年 12 月 11 日，美国迈阿密

最新活动详情见 [CNCF 活动页面](https://community2.cncf.io/events/#/list)。

### 即将举行的发布网络研讨会

欢迎在 2026 年 9 月 23 日（周三）16:00（UTC）参加 Kubernetes v1.37 发布团队的分享，了解本次发布的亮点。更多信息与报名方式，见 [CNCF Online Programs 站点上的活动页面](https://community2.cncf.io/events/details/cncf-cncf-online-programs-presents-cloud-native-live-kubernetes-v137-webinar/)。

## 参与进来

参与 Kubernetes 最简单的方式，是加入与你兴趣相符的众多 [Special Interest Groups](https://kubernetes.dev/community/community-groups/sigs/)（SIG）。

如果你不知道从哪开始，可以参加我们每月的 [New Contributor Orientations](https://www.kubernetes.dev/docs/orientation/)，我们会讲解社区如何组织项目，并指导你完成第一次贡献。

- 了解如何成为 [Kubernetes Contributor](https://www.kubernetes.dev/docs/guide/)
- 在我们的 [blog](https://kubernetes.io/blog/) 上了解 Kubernetes 正在发生什么
- 加入我们的 [Slack](http://slack.k8s.io/)
- 在 [Bluesky](https://bsky.app/profile/kubernetes.io) 上获取最新动态
- 在 [LinkedIn](https://www.linkedin.com/company/kubernetes/) 上关注我们
- 在 [X](https://x.com/kubernetesio) 上关注我们
- 在 [Discuss](https://discuss.kubernetes.io/) 上参与社区讨论
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 分享你的 [Kubernetes End User Story](https://www.cncf.io/case-studies/)
- 进一步了解 [Kubernetes Release Team](https://github.com/kubernetes/sig-release/tree/master/release-team)

---

## 总结

- **真正需要动手的三件事**：`kube-proxy` 的 `ipvs` 模式开始告警（v1.40 默认关、v1.43 移除）、`kube-dns` 被弃用（v1.40 后无新包，迁 CoreDNS）、static Pod 引用 Secret/ConfigMap 被彻底禁止；这三条都有明确的截止版本，不是「以后再说」。
- **SELinuxMount 转 GA 是这次唯一会改变现有行为的 Stable**：默认从递归重打标签切到 `-o context=<label>`，只在 CSI driver 声明 `seLinuxMount: true` 时生效；同一节点上不同 SELinux 标签共享同一卷的 Pod 会启动失败，用 `.spec.seLinuxChangePolicy: Recursive` 逐工作负载兜底，整集群关闭的窗口只到 v1.38。
- **控制面启动路径的两项改动是本次最实惠的性能收益**：`EtcdRangeStream`（需 etcd 3.7+，旧版自动回退到一元 Range）与默认开启的 `ConcurrentWatchObjectDecode`（10 个 worker、保序投递）叠加，在 15 万 Pod 规模下把 watch cache 初始化时间削减约 55%；代价是 conversion webhook 在初始化期间可能承受最高 10 路并发。
- **调度语义正在从「Pod」升级到「工作负载」**：Gang scheduling 与 workload-aware preemption 转 Beta，`CompositePodGroup`（Alpha）进一步支持层级结构；如果你在跑 AI/ML 训练或 HPC，这是本届最值得跟的一条线，但要记住 `CompositePodGroup` 仍是 Alpha。
- **注意原文口径**：正文称 16 项增强转为 Stable，而下方清单实际列出 17 个 KEP 链接，引用数字时以 CHANGELOG 为准。
- **默认值变更是隐性的迁移成本**：HPA scale to zero（Beta，默认开）、`maxUnavailable` 恢复默认开、`MemoryQoS` 默认开，这三项都不需要你改配置就会生效——升级前先确认现有工作负载的 `minReplicas`、StatefulSet 滚动参数与内存 limit 不会因此产生意外行为。

# Kubernetes v1.36：ハル（Haru）

> 原文标题：Kubernetes v1.36: ハル (Haru)
> 原文链接：https://kubernetes.io/blog/2026/04/22/kubernetes-v1-36-release/
> 发布日期：2026-04-22
> 原文作者：Kubernetes v1.36 Release Team

---

## 核心要点

- Kubernetes v1.36（发布代号 ハル / *Haru*）共包含 **70 项增强**：18 项晋级 Stable、25 项进入 Beta、25 项晋级 Alpha。
- 细粒度 kubelet API 授权（KEP-2862）GA，特性门控锁定为启用：监控类负载只需 `nodes/metrics`、`nodes/stats`，不再需要等同于节点级 root 的 `nodes/proxy`。
- Pod 的 User Namespaces 支持（KEP-127）GA，仅限 Linux；配合 ID-mapped mounts，容器内 UID 0 映射到宿主机非特权 UID，且挂载是 `O(1)` 操作，不再递归 `chown` 卷。
- MutatingAdmissionPolicies（KEP-3962）与 `validation-gen` 声明式校验（KEP-5073）同时 GA，把变更逻辑与校验规则从 webhook、手写 OpenAPI schema 收进 API server 与 Go struct tag。
- Workload Aware Scheduling 以 Alpha 引入一整套能力（KEP-4671/5547/5832/5732/5710），新增解耦的 PodGroup API，组调度周期要么整组绑定、要么一个都不绑。
- 两处需要提前规划的破坏性变更：Service 的 `spec.externalIPs` 弃用（计划 v1.43 移除），`gitRepo` 卷插件在本版本被**永久禁用**、无法再打开。

## 导读

每季一次的 Kubernetes 大版本发布照例是一份「体检报告」：哪些长期悬而未决的增强终于落地，哪些新模型开始成形。v1.36 的落点是安全边界与调度粒度——User Namespaces 与细粒度 kubelet 授权把「容器里的 root」和「能读节点指标」这两件事从节点级权限里拆了出来，声明式准入则继续把 webhook 的活搬回 API server。同时它也是「工作负载作为一个整体」这条线的起点：PodGroup、Workload API 与原子化的组调度周期都还只是 Alpha，但方向已经写进 API 了。本文是官方发布说明的完整译文，按 Stable / Beta / Alpha / 弃用四档列出每个特性的动机与变更点，末尾附项目速度、活动与贡献数据。

---

与之前的版本一样，Kubernetes v1.36 的发布带来了新的 stable、beta 与 alpha 特性。高质量版本的持续交付，印证了我们开发周期的强度与社区的有力支持。

本次发布共包含 70 项增强。其中 18 项晋级 Stable（正式可用），25 项进入 Beta，25 项晋级 Alpha。

本次发布还有一些弃用与移除（见下文「v1.36 的晋级、弃用与移除」一节）；请务必了解这些内容。

## 发布主题与 Logo

我们以 Kubernetes v1.36 开启 2026 年——这个版本到来时，季节正在转换，山上的光线也在改变。ハル（*Haru*）在日语中是一个承载多重含义的音；其中我们最珍视的是 春（春天）、晴れ（*hare*，晴朗的天空）与 遥か（*haruka*，遥远）。一个季节、一片天空、一条地平线。接下来的内容里，三者你都会看到。

Logo 由 [avocadoneko / Natsuho Ide](https://x.com/avocadoneko) 创作，灵感来自[葛饰北斋](https://en.wikipedia.org/wiki/Hokusai)的[《富岳三十六景》](https://en.wikipedia.org/wiki/Thirty-six_Views_of_Mount_Fuji)（富嶽三十六景，*Fugaku Sanjūrokkei*）——正是同一组作品让《神奈川冲浪里》走向世界。我们的 v1.36 Logo 重新演绎了该系列中最负盛名的一幅：[《凯风快晴》](https://en.wikipedia.org/wiki/Fine_Wind,_Clear_Morning)（凱風快晴，*Gaifū Kaisei*），又称赤富士（赤富士，*Aka Fuji*）：夏日黎明的红光笼罩山体，漫长融雪之后山巅再无积雪。在 v1.36 这个节点上，「三十六景」这个数字很适合与之共处，也提醒我们：即便北斋本人也没有停在那里。¹ 在画面上守护这一幕的，是嵌在天空中、与山并置的 Kubernetes 舵轮。

富士山脚下坐着 Stella（左）与 Nacho（右），两只猫的项圈上都挂着 Kubernetes 舵轮，它们扮演的是[*狛犬*](https://en.wikipedia.org/wiki/Komainu)（komainu）——守护日本神社的一对狮子犬。之所以成对，是因为从来没有什么是被独自守护的。Stella 和 Nacho 代表着一大群多得多的爪子：各个 SIG 与工作组，maintainer 与 reviewer，文档、博客与翻译背后的人，发布团队，迈出第一步的首次贡献者，以及一季又一季回来的长期贡献者。Kubernetes v1.36 和以往一样，由许多双手共同托起。

赤富士之上题写的书法是 晴れに翔け（*hare ni kake*），意为「向晴空翱翔」。这是一副对句的前半句，整句太长，放不下山体：

> **晴れに翔け、未来よ明け**  
> *hare ni kake, asu yo ake*  
> 「向晴空翱翔吧；迎向明日之日出。」²

这是我们为本次发布带上的祝愿：向晴空翱翔——为这次发布本身，为这个项目，也为一起把它交付出去的每一个人。红富士之上的黎明不是终点，而是一道关隘：本次发布把我们带向下一版，下一版再带向再下一版，一路朝向任何单一景致都容纳不下的远方。

1. 这组作品太受欢迎，北斋后来又补了十幅，总数达到四十六幅。  
2. 未来 在日语中最宽泛的意义上表示「将来」，不只是明天，而是尚未到来的一切。通常读作 *mirai*；这里取的是口语读音 *asu*。

## 重点更新一览

Kubernetes v1.36 塞满了新特性与改进。以下是发布团队特别想强调的几项更新。

### Stable：细粒度 API 授权

代表 Kubernetes SIG Auth 与 SIG Node，我们很高兴地宣布：细粒度 `kubelet` API 授权在 Kubernetes v1.36 中晋级为正式可用（GA）。

`KubeletFineGrainedAuthz` 特性门控在 Kubernetes v1.32 中作为需主动开启的 Alpha 特性引入，v1.33 晋级 Beta（默认启用）。现在，该特性正式可用。它让针对 kubelet HTTPS API 的访问控制更精确、更符合最小权限原则，使常见的监控与可观测性场景不再需要授予过宽的 `nodes/proxy` 权限。

这项工作属于 [KEP #2862](https://kep.k8s.io/2862)，由 SIG Auth 与 SIG Node 主导。

### Beta：资源健康状态

在 v1.34 之前，Kubernetes 缺少一种原生方式来上报已分配设备的健康状况，导致由硬件故障引起的 Pod 崩溃难以诊断。该特性在 v1.31 以 Alpha 形式首发时聚焦于 Device Plugins；Kubernetes v1.36 将它扩展，把每个 Pod `.status` 中的 `allocatedResourcesStatus` 字段晋级为 Beta。该字段为所有专用硬件提供统一的健康上报机制。

用户现在可以运行 `kubectl describe pod`，判断某个容器的崩溃循环是否由设备状态为 `Unhealthy` 或 `Unknown` 引起——无论这份硬件是通过传统插件还是较新的 DRA 框架分配的。这种增强的可见性让管理员与自动化控制器能够快速定位故障硬件，简化高性能工作负载的恢复流程。

这项工作属于 [KEP #4680](https://kep.k8s.io/4680)，由 SIG Node 主导。

### Alpha：Workload Aware Scheduling（WAS）系列特性

此前，Kubernetes 调度器与 Job 控制器把 Pod 当作彼此独立的单位来管理，对复杂的分布式工作负载来说，这常常导致调度碎片化或资源浪费。Kubernetes v1.36 以 Alpha 形式引入一整套 Workload Aware Scheduling（WAS）特性，把 Job 控制器与修订后的 [Workload](https://kubernetes.io/docs/concepts/workloads/workload-api/) API 原生集成，并新增解耦的 PodGroup API，从而把相关联的 Pod 当作单一逻辑实体对待。

Kubernetes v1.35 已经通过「必须有一定数量的 Pod 可调度，才会把其中任何一个绑定到节点」的方式支持了 [gang scheduling](https://kubernetes.io/docs/concepts/scheduling-eviction/gang-scheduling/)。v1.36 更进一步，引入新的 PodGroup 调度周期，以原子方式评估整个组：组内所有 Pod 一起绑定，或者一个都不绑。

这项工作横跨多个 KEP（包括 [#4671](https://kep.k8s.io/4671)、[#5547](https://kep.k8s.io/5547)、[#5832](https://kep.k8s.io/5832)、[#5732](https://kep.k8s.io/5732) 与 [#5710](https://kep.k8s.io/5710)），由 SIG Scheduling 与 SIG Apps 主导。

下图对比了两代组调度语义的差别：

![v1.35 的 gang scheduling 用 minMember 门槛近似「整组可跑」，v1.36 的 PodGroup 调度周期改为原子评估：全组一起绑定或一个都不绑。](/images/posts/kubernetes/719-kubernetes-v1-36-release/01-was-podgroup.svg)

## 晋级 Stable 的特性

*以下是从 v1.36 起正式稳定的一部分改进。*

### 卷组快照

在若干轮 Beta 之后，VolumeGroupSnapshot 支持在 Kubernetes v1.36 中达到正式可用（GA）。该特性允许你同时跨多个 PersistentVolumeClaim 制作崩溃一致性快照。卷组快照的支持依赖于一组[面向组快照的扩展 API](https://kubernetes-csi.github.io/docs/group-snapshot-restore-feature.html#volume-group-snapshot-apis)。这些 API 让用户可以为一组卷制作崩溃一致性快照。其关键目标之一是：允许你把这组快照恢复到新的卷上，并基于一个崩溃一致性恢复点恢复工作负载。

这项工作属于 [KEP #3476](https://kep.k8s.io/3476)，由 SIG Storage 主导。

### 可变的卷挂载上限

在 Kubernetes v1.36 中，*mutable `CSINode` allocatable* 特性晋级 stable。该增强允许 [Container Storage Interface（CSI）](https://kubernetes-csi.github.io/docs/introduction.html)驱动动态更新所上报的、节点能够承载的最大卷数量。

有了这项更新，`kubelet` 可以动态更新节点的卷上限与容量信息。`kubelet` 依据周期性检查、或响应 CSI 驱动返回的资源耗尽错误来调整这些上限，无需重启组件。这确保 Kubernetes 调度器始终持有准确的存储可用性视图，避免因卷上限信息过期导致的 Pod 调度失败。

这项工作属于 [KEP #4876](https://kep.k8s.io/4876)，由 SIG Storage 主导。

### ServiceAccount token 外部签名 API

在 Kubernetes v1.36 中，面向 service account 的 *external ServiceAccount token signer* 特性晋级 stable，使得把 token 签名外包给外部系统、同时仍与 Kubernetes API 干净集成成为可能。集群现在可以依赖外部 JWT signer 来签发符合标准 service account token 格式的 projected token，并在需要时支持更长的有效期。这对已经依赖外部身份或密钥管理系统的集群尤其有用，让 Kubernetes 得以在不于控制面内重复密钥管理的前提下完成集成。

`kube-apiserver` 已接好相关逻辑：从外部 signer 发现公钥、缓存公钥，并校验并非由自己签发的 token，因此既有的认证与授权流程仍按预期工作。在 Alpha 与 Beta 阶段，外部 signer 插件的 API 与配置、路径校验以及 OIDC 发现机制都经过了加固，以安全应对真实世界的部署与密钥轮换模式。

随着 v1.36 中的 GA，外部 ServiceAccount token 签名如今是集中管理身份与签名的平台可以完整支持的选项，简化了与外部 IAM 系统的集成，也减少了直接在控制面内管理签名密钥的需求。

这项工作属于 [KEP #740](https://kep.k8s.io/740)，由 SIG Auth 主导。

### DRA 中晋级 Stable 的特性

随着关键的治理与选择类特性晋级 Stable，Dynamic Resource Allocation（DRA）生态的一部分在 Kubernetes v1.36 中达到全面生产成熟。*DRA admin access* 转入 GA，为集群管理员全局访问与管理硬件资源提供了永久、安全的框架；*prioritized lists* 的稳定则确保资源选择逻辑在所有集群环境中保持一致与可预测。

现在，组织可以放心地部署关键任务的硬件自动化，并获得长期 API 稳定性与向后兼容性保证。这些特性让用户能够实现复杂的资源共享策略与管理性覆盖，而这对大规模 GPU 集群与多租户 AI 平台而言是必需的；这也标志着下一代资源管理核心架构基础的完成。

这项工作属于 KEP [#5018](https://kep.k8s.io/5018) 与 [#4816](https://kep.k8s.io/4816)，由 SIG Auth 与 SIG Scheduling 主导。

### Mutating admission policies

随着 [MutatingAdmissionPolicies](https://kubernetes.io/docs/reference/access-authn-authz/mutating-admission-policy/) 晋级 Stable，声明式集群管理在 Kubernetes v1.36 中达到了新的精巧程度。这一里程碑提供了传统 webhook 的原生、高性能替代方案：允许管理员使用 Common Expression Language（CEL）在 API server 内直接定义资源变更，对许多常见用例而言彻底不再需要外部基础设施。

现在，集群运维者可以修改进入的请求，而无需承担第三方准入 webhook 带来的延迟与运维复杂度。通过把变更逻辑移入声明式、带版本号的策略，组织可以获得更可预测的集群行为、更低的网络开销，以及长期 API 稳定性保证下的更坚固安全模型。

这项工作属于 [KEP #3962](https://kep.k8s.io/3962)，由 SIG API Machinery 主导。

### 用 `validation-gen` 对 Kubernetes 原生类型做声明式校验

随着 *declarative validation*（配合 `validation-gen`）晋级 Stable，自定义资源的开发在 Kubernetes v1.36 中达到了新的效率水平。这一里程碑取代了编写复杂 OpenAPI schema 这项手工且易错的工作：开发者可以用 Common Expression Language（CEL）直接在 Go struct tag 内定义精细的校验逻辑。

Kubernetes 贡献者现在不必编写自定义校验函数，而是可以在 API 类型定义（`types.go`）中，用 IDL 标记注释（例如 `+k8s:minimum` 或 `+k8s:enum`）直接定义校验规则。`validation-gen` 工具解析这些注释，在编译期自动生成健壮的 API 校验代码。这降低了维护开销，并确保 API 校验与源代码保持一致、始终同步。

这项工作属于 [KEP #5073](https://kep.k8s.io/5073)，由 SIG API Machinery 主导。

### 移除 Kubernetes API 类型对 gogo protobuf 的依赖

随着 `gogoprotobuf` 移除工作的完成，Kubernetes 代码库的安全性与长期可维护性在 v1.36 中向前迈出了一大步。这项举措消除了对已无人维护的 `gogoprotobuf` 库的一项重要依赖——该库已成为潜在安全漏洞的来源，也是采用现代 Go 语言特性的阻碍。

项目没有迁移到标准 Protobuf 生成方式（那会给 Kubernetes API 类型带来兼容性风险），而是选择 fork 并把所需的生成逻辑内化到 `k8s.io/code-generator` 中。这一做法成功地把无人维护的运行时依赖从 Kubernetes 依赖图中剔除，同时保持了既有 API 行为与序列化兼容性。对 Kubernetes API Go 类型的使用者而言，这一变更减少了技术债，也避免了误用标准 protobuf 库的可能。

这项工作属于 [KEP #5589](https://kep.k8s.io/5589)，由 SIG API Machinery 主导。

### 节点日志查询

此前，Kubernetes 要求集群管理员通过 SSH 登录节点，或实现一个客户端侧的读取器，才能调试控制面或工作节点相关的问题。虽然某些问题仍需要直接访问节点，但 kube-proxy 或 kubelet 的问题可以通过查看它们自身的日志来诊断。节点日志为集群管理员提供了用 kubelet API 与 kubectl 插件查看这些日志的方法，让排障不必登录节点——就像调试与 Pod 或容器相关的问题那样。该方法与操作系统无关，要求服务或节点把日志写到 `/var/log`。

该特性在生产工作负载上经过充分性能验证后，于 Kubernetes 1.36 中达到 GA；它通过 kubelet 上的 `NodeLogQuery` 特性门控默认启用。此外，还必须启用 `enableSystemLogQuery` 这一 kubelet 配置项。

这项工作属于 [KEP #2258](https://kep.k8s.io/2258)，由 SIG Windows 主导。

### 在 Pod 中支持 User Namespaces

随着 User Namespaces 支持晋级 Stable，容器隔离与节点安全在 Kubernetes v1.36 中达到一个重要的成熟里程碑。这个等待已久的特性提供了关键的纵深防御层：允许把容器的 root 用户映射为宿主机上的非特权用户，从而确保即便进程逃逸出容器，它对底层节点也不具备任何管理权限。

现在，集群运维者可以放心地为生产工作负载启用这种加固隔离，以缓解容器逃逸漏洞的影响。通过把容器内部身份与宿主机身份解耦，Kubernetes 提供了一套健壮、标准化的机制，保护多租户环境与敏感基础设施免受未授权访问——同时获得长期 API 稳定性的完整保证。

这项工作属于 [KEP #127](https://kep.k8s.io/127)，由 SIG Node 主导。

### 基于 cgroupv2 的 PSI 支持

随着 Pressure Stall Information（PSI）指标导出晋级 Stable，节点资源管理与可观测性在 Kubernetes v1.36 中变得更精确。该特性让 kubelet 能够上报 CPU、内存与 I/O 的「压力」指标，相比传统的利用率指标，能更细粒度地反映资源争用情况。

集群运维者与 autoscaler 可以用这些指标来区分「只是忙」与「因资源耗尽而在真正卡顿」的系统。借助这些信号，用户可以更准确地调整 Pod 的资源配置，提升垂直扩缩容的可靠性，并在吵闹邻居效应导致应用性能下降或节点不稳定之前发现它。

这项工作属于 [KEP #4205](https://kep.k8s.io/4205)，由 SIG Node 主导。

### Volume source：OCI artifact 和/或 image

随着 *OCI volume source* 支持晋级 Stable，容器数据的分发在 Kubernetes v1.36 中变得更灵活。该特性不再要求必须从外部存储提供方或 ConfigMap 挂载卷，而是允许 kubelet 直接从任何兼容 OCI 的 registry（例如容器镜像仓库或 artifact 仓库）拉取并挂载内容。

现在，开发者与平台工程师可以把应用数据、模型或静态资源打包成 OCI artifact，用他们已经为容器镜像使用的同一套 registry 与版本化工作流交付给 Pod。镜像管理与卷管理的这种趋同简化了 CI/CD 流水线，减少了对只读内容专用存储后端的依赖，并确保数据在任何环境中都保持可移植、可安全访问。

这项工作属于 [KEP #4639](https://kep.k8s.io/4639)，由 SIG Node 主导。

## Beta 新特性

*以下是从 v1.36 起进入 Beta 的一部分改进。*

### 控制器 staleness 缓解

Kubernetes 控制器中的 staleness 是一个影响众多控制器、会隐性扭曲控制器行为的问题。通常要等到生产环境中的控制器已经基于某个假设采取了错误动作之后，人们才发现 staleness 是个问题——那往往是因为控制器作者做了某个底层假设。在缓存 stale 期间，这可能导致控制器 reconcile 时产生冲突更新或数据损坏。

我们很高兴地宣布，Kubernetes v1.36 包含了有助于缓解控制器 staleness、并提供更好控制器行为可观测性的新特性。这避免了基于过时的集群状态视图进行 reconcile——那常常造成有害行为。

这项工作属于 [KEP #5647](https://kep.k8s.io/5647)，由 SIG API Machinery 主导。

> 💡 **译注**：为什么「缓存旧了一点」会被当成一个需要专门立项的问题？因为 Kubernetes 的控制器模式本质上是「读缓存 → 算差量 → 写 apiserver」，而 informer 缓存与 apiserver 之间天然存在时间差。对幂等操作，旧读无所谓；但对「比较后决定是否改写」的逻辑，旧读会做出**基于过期前提**的写入——典型如两个控制器互相覆盖同一个字段、或多个副本各自以旧状态为依据推进。v1.35 已经改变了 resourceVersion 的比较语义，v1.36 这组缓解措施则给了控制器一种判断「我看到的是不是已经过时」的手段，以及能观测到「我这一轮 reconcile 用的视图有多旧」的指标。它的价值不在修 bug，而在于让这类问题从「偶发、无法复现」变成「可度量、可告警」。

### IP/CIDR 校验改进

在 Kubernetes v1.36 中，用于 API 的 IP 与 CIDR 字段的 `StrictIPCIDRValidation` 特性晋级 Beta，收紧了校验，从而能抓住此前漏过的畸形地址与前缀。这有助于避免微妙的配置 bug——例如 Service、Pod、NetworkPolicy 或其他资源引用了非法 IP，否则可能导致令人费解的运行时行为或安全意外。

控制器也做了更新：写回对象时会把 IP 规范化，并在遇到已经存进对象的坏值时给出告警，从而让集群逐步收敛到干净、一致的数据。进入 Beta 后，`StrictIPCIDRValidation` 已可用于更广泛的场景，使运维者在长期演进网络与策略时，能在 IP 相关配置上获得更可靠的护栏。

这项工作属于 [KEP #4858](https://kep.k8s.io/4858)，由 SIG Network 主导。

### 把 kubectl 用户偏好与集群配置分离

用于定制 `kubectl` 用户偏好的 `.kuberc` 特性继续保持 Beta，并默认启用。`~/.kube/kuberc` 文件让用户可以把别名、默认参数与其他个人设置，同存放集群端点与凭据的 `kubeconfig` 文件分开保存。这种分离避免个人偏好干扰 CI 流水线或共享的 `kubeconfig`，同时在不同集群与 context 之间保持一致的 `kubectl` 体验。

在 Kubernetes v1.36 中，`.kuberc` 进一步扩展，可以定义凭据插件的策略（允许列表或拒绝列表），以推行更安全的认证实践。如有需要，用户可以设置 `KUBECTL_KUBERC=false` 或 `KUBERC=off` 环境变量来关闭该功能。

这项工作属于 [KEP #3104](https://kep.k8s.io/3104)，由 SIG CLI 主导，SIG Auth 提供协助。

### Job 挂起时可变的容器资源

在 Kubernetes v1.36 中，`MutablePodResourcesForSuspendedJobs` 特性晋级 Beta 并默认启用。这项更新放宽了 Job 校验，允许在 Job 处于挂起状态时更新容器对 CPU、内存、GPU 以及扩展资源的 requests 与 limits。

该能力让队列控制器与运维者可以根据集群的实时状况调整批处理工作负载的需求。例如，队列系统可以挂起进入队列的 Job，把它们的资源需求调整到与可用容量或配额相匹配，然后再取消挂起。该特性严格把可变性限制在挂起状态的 Job 上（或那些因挂起而 Pod 已终止的 Job），以避免对正在运行的 Pod 造成破坏性改动。

这项工作属于 [KEP #5440](https://kep.k8s.io/5440)，由 SIG Apps 主导。

### 受约束的 impersonation

在 Kubernetes v1.36 中，用于用户 impersonation 的 `ConstrainedImpersonation` 特性晋级 Beta，把历史上「非全即无」的机制收紧为真正能遵循最小权限原则的机制。启用该特性后，impersonator 必须拥有两组不同的权限：一组用于 impersonate 某个身份，另一组用于代表该身份执行特定动作。这防止支持工具、控制器或节点代理滥用 impersonation 获取超出自身权限的访问能力——即便它们的 impersonation RBAC 配错了。

既有的 impersonate 规则继续有效，但 API server 会优先尝试新的受约束检查，使过渡是渐进的而无需一刀切。随着 v1.36 进入 Beta，`ConstrainedImpersonation` 已经过测试与文档化，可供依赖 impersonation 做调试、代理或节点级控制器的平台团队更广泛地采用。

这项工作属于 [KEP #5284](https://kep.k8s.io/5284)，由 SIG Auth 主导。

### DRA 中的 Beta 特性

随着若干核心特性晋级 Beta 并默认启用，[Dynamic Resource Allocation（DRA）](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/)框架在 Kubernetes v1.36 中到达又一个成熟里程碑。这一转变让 DRA 超越基础分配：[分区设备](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-features/#partitionable-devices)与[可消费容量](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-features/#consumable-capacity)晋级，允许对 GPU 之类的硬件做更细粒度的共享；而[设备污点与容忍](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/device-taints/#device-taints-and-tolerations)确保专用资源只被合适的工作负载使用。

现在，用户通过 [ResourceClaim 设备状态](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-observability/#resourceclaim-device-status)以及在 Pod 调度前确保设备挂载的能力，获得更可靠、更可观测的资源生命周期。把这些特性与[扩展资源](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-features/#extended-resource)支持集成后，Kubernetes 为遗留的 device plugin 体系提供了健壮的生产可用替代方案，使复杂的 AI 与 HPC 工作负载能够以前所未有的精度与操作安全性管理硬件。

这项工作横跨多个 KEP（包括 [#5004](https://kep.k8s.io/5004)、[#4817](https://kep.k8s.io/4817)、[#5055](https://kep.k8s.io/5055)、[#5075](https://kep.k8s.io/5075)、[#4815](https://kep.k8s.io/4815) 与 [#5007](https://kep.k8s.io/issues/5007)），由 SIG Scheduling 与 SIG Node 主导。

### Kubernetes 组件的 Statusz

在 Kubernetes v1.36 中，核心 Kubernetes 组件的 `ComponentStatusz` 特性门控晋级 Beta，提供（默认启用的）`/statusz` 端点，暴露每个组件实时的构建与版本细节。这个低开销的 [z-page](https://kubernetes.io/docs/reference/instrumentation/zpages/) 暴露启动时间、uptime、Go 版本、二进制版本、仿真版本与最小兼容版本等信息，使运维者与开发者能快速看清到底跑着什么，而不必翻日志或配置。

该端点默认提供人类可读的文本视图，另有一个带版本号的结构化 API（`config.k8s.io/v1beta1`），可经显式内容协商以 JSON、YAML 或 CBOR 做程序化访问。访问权限授予 `system:monitoring` 组，与既有的健康与指标端点保护方式保持一致，避免暴露敏感数据。

进入 Beta 后，`ComponentStatusz` 在所有核心控制面组件与节点代理上默认启用，并有单元、集成与端到端测试支撑，因此可以安全地用于生产环境的可观测性与调试工作流。

这项工作属于 [KEP #4827](https://kep.k8s.io/4827)，由 SIG Instrumentation 主导。

### Kubernetes 组件的 Flagz

在 Kubernetes v1.36 中，核心 Kubernetes 组件的 `ComponentFlagz` 特性门控晋级 Beta，标准化了 `/flagz` 端点，暴露每个组件启动时生效的命令行参数。这为集群运维者与开发者提供了对组件配置的实时、集群内可见性，让调试异常行为、或确认某次参数变更在重启后是否真的生效都容易得多。

该端点同时支持人类可读的文本视图与带版本号的结构化 API（初始为 `config.k8s.io/v1beta1`），因此你既可以在事故排查时用 `curl` 直接访问，也可以在准备好后接入自动化工具。访问权限授予 `system:monitoring` 组，敏感值可以被脱敏，使配置洞察与围绕健康、状态端点的既有安全实践保持一致。

进入 Beta 后，`ComponentFlagz` 现在默认启用，并在所有核心控制面组件与节点代理上实现，配有单元、集成与端到端测试，以确保该端点在生成集群中可靠。

这项工作属于 [KEP #4828](https://kep.k8s.io/4828)，由 SIG Instrumentation 主导。

### 混合版本代理（又称 *unknown version interoperability proxy*）

在 Kubernetes v1.36 中，*mixed version proxy* 特性晋级 Beta，它建立在 v1.28 的 Alpha 引入之上，为混合版本集群提供更安全的控制面升级。现在每个 API 请求都可以被路由到真正提供所请求 group、version 与 resource 的那个 apiserver 实例，减少因版本偏差导致的 404 与失败。

该特性依赖对等聚合的发现机制：apiserver 之间共享各自暴露了哪些资源与版本的信息，然后据此在需要时透明地重路由请求。关于重路由流量与代理行为的新指标，帮助运维者了解请求被转发的频率与目标对端。这些改动合在一起，使得在生产环境中运行高可用、混合版本的 API 控制面，以及执行多步或部分控制面升级都更容易了。

这项工作属于 [KEP #4020](https://kep.k8s.io/4020)，由 SIG API Machinery 主导。

### 基于 cgroups v2 的 Memory QoS

Kubernetes 现在在 Linux cgroup v2 节点上增强了内存 QoS，提供了更智能的分层内存保护，让内核控制更好地与 Pod 的 requests 和 limits 对齐，从而减少同节点上工作负载之间的干扰与抖动。这一轮迭代还改进了 kubelet 设置 `memory.high` 与 `memory.min` 的方式，增加了指标与防活锁的护栏，并引入配置项，让集群运维者可以针对自身环境调整内存保护行为。

这项工作属于 [KEP #2570](https://kep.k8s.io/2570)，由 SIG Node 主导。

## Alpha 新特性

以下是从 v1.36 起进入 Alpha 的一部分改进。

### 自定义指标的 HPA scale to zero

到目前为止，HorizontalPodAutoscaler（HPA）要求至少保留一个副本以保持活跃，因为它只能基于运行中 Pod 的指标（如 CPU 或内存）计算扩缩容需求。Kubernetes v1.36 继续以 Alpha 形式推进 *HPA scale to zero* 特性（默认关闭），允许工作负载专门在使用 Object 或 External 指标时缩容到零副本。

现在，用户可以通过在无待处理工作时让重型工作负载完全闲置，实验性地大幅降低基础设施成本。该特性仍由 `HPAScaleToZero` 特性门控保护，它让 HPA 在零个运行中 Pod 的情况下依然保持活跃，一旦外部指标（例如队列长度）表明有新任务到达，就自动把 Deployment 扩容回来。

这项工作属于 [KEP #2021](https://kep.k8s.io/2021)，由 SIG Autoscaling 主导。

### DRA 中的 Alpha 特性

从历史上看，Dynamic Resource Allocation（DRA）框架缺乏与高层控制器的无缝集成，对设备特定的元数据或可用性的可见性也有限。Kubernetes v1.36 以 Alpha 形式引入一波 DRA 增强，包括为工作负载提供原生 ResourceClaim 支持，以及 DRA native resources，把 DRA 的灵活性带给 CPU 管理。

现在，用户可以利用 [downward API](https://kubernetes.io/docs/concepts/workloads/pods/downward-api/) 把复杂的资源属性直接暴露给容器，并从改进的资源可用性可见性中受益，获得更可预测的调度。这些更新，加上对设备属性中 list 类型的支持，把 DRA 从一个底层原语转变为能够应对现代 AI 与高性能计算（HPC）栈复杂网络与算力需求的健壮系统。

这项工作横跨多个 KEP（包括 [#5729](https://kep.k8s.io/5729)、[#5304](https://kep.k8s.io/5304)、[#5517](https://kep.k8s.io/5517)、[#5677](https://kep.k8s.io/5677) 与 [#5491](https://kep.k8s.io/5491)），由 SIG Scheduling 与 SIG Node 主导。

### Kubernetes 指标的 native histogram 支持

随着 native histogram 支持以 Alpha 形式引入，高分辨率监控在 Kubernetes v1.36 中达到新的里程碑。经典 Prometheus histogram 依赖静态、预定义的桶，往往被迫在数据精度与内存占用之间折衷；而这次更新让控制面可以导出稀疏直方图，根据实时数据动态调整分辨率。

现在，集群运维者可以为 kube-apiserver 及其他核心组件捕获精确的延迟分布，而无需承担手工管理桶的开销。这一架构转变确保更可靠的 SLI 与 SLO，提供即便在最不可预测的负载尖峰期间也依然准确的高保真热图。

这项工作属于 [KEP #5808](https://kep.k8s.io/5808)，由 SIG Instrumentation 主导。

### 基于 manifest 的准入控制配置

随着 Alpha 阶段引入 *manifest-based admission control* 配置，准入控制器的管理在 Kubernetes v1.36 中走向更声明式、更一致的模型。这一变更解决了长期存在的难题——此前配置准入插件要通过零散的命令行参数、或另一些复杂的配置文件；现在管理员可以直接通过结构化 manifest 定义准入控制的期望状态。

现在，集群运维者可以用管理其他 Kubernetes 对象时所用的、带版本号的声明式工作流来管理准入插件设置，显著降低集群升级期间配置漂移与人为错误的风险。通过把这些配置集中到统一 manifest 中，kube-apiserver 变得更易于审计与自动化，为更安全、更可重现的集群部署铺平道路。

这项工作属于 [KEP #5793](https://kep.k8s.io/5793)，由 SIG API Machinery 主导。

### CRI list streaming

随着 *CRI list streaming* 以 Alpha 形式引入，Kubernetes v1.36 采用了新的内部流式操作。该增强通过把 kubelet 与容器运行时之间传统的单体式 `List` 请求，替换为更高效的服务端流式 RPC，解决了大规模节点上常见的内存压力与延迟尖峰问题。

现在，kubelet 不必等待一个包含全部容器或镜像数据的巨大响应，而是可以随着结果被流式送出而增量处理。这一转变显著降低了 kubelet 的峰值内存占用，并提升了高密度节点上的响应性，确保即便每节点容器数量持续增长，集群管理依然流畅。

这项工作属于 [KEP #5825](https://kep.k8s.io/5825)，由 SIG Node 主导。

## 其他值得注意的变更

### Ingress NGINX 退役

为优先保障生态的安全与可靠，Kubernetes SIG Network 与 Security Response Committee 已于 2026 年 3 月 24 日让 Ingress NGINX 退役。自该日起，不再有新版本、不再有 bug 修复，也不再有针对新发现安全漏洞的更新。既有的 Ingress NGINX 部署将继续工作，Helm chart 与容器镜像等安装制品也仍然可用。

完整细节请参阅[官方退役公告](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/)。

### 更快的卷 SELinux 标签（GA）

Kubernetes v1.36 让 SELinux 卷挂载改进正式可用。该变更用 `mount -o context=XYZ` 选项取代了递归的文件重新打标签，在挂载时就把正确的 SELinux 标签应用到整个卷上。它带来更一致的性能，并减少 SELinux 强制模式系统上的 Pod 启动延迟。

该特性在 v1.28 以 Beta 形式为 `ReadWriteOncePod` 卷引入。在 v1.32 中，它获得了指标与一个退出机制（`securityContext.seLinuxChangePolicy: Recursive`），以帮助发现冲突。现在在 v1.36 中，它达到 Stable 并默认应用于所有卷，Pod 或 CSIDriver 通过 `spec.seLinuxMount` 选择启用。

不过，我们预计该特性会在未来的 Kubernetes 版本中带来破坏性变更的风险，可能是由于在同一节点上让特权与非特权 Pod 共享同一个卷。开发者有责任为 Pod 设置 `seLinuxChangePolicy` 字段与 SELinux 卷标签。无论你是在写 Deployment、StatefulSet、DaemonSet，还是包含 Pod 模板的自定义资源，对这些设置掉以轻心都可能导致一系列问题，例如 Pod 共享卷时无法正确启动。

Kubernetes v1.36 是审计集群的理想版本。了解更多请参阅博客 [SELinux 卷标签变更进入 GA（以及可能在 v1.37 带来的影响）](https://kubernetes.io/blog/2026/04/22/breaking-changes-in-selinux-volume-labeling/)。

关于该增强的更多细节，请参阅 [KEP-1710：加速递归 SELinux 标签变更](https://kep.k8s.io/1710)。

## v1.36 的晋级、弃用与移除

### 晋级 stable

这里列出所有晋级为 stable（又称正式可用）的特性。包含新特性与 Alpha 到 Beta 晋级的完整变更列表，请参阅发布说明。

本次发布共有 18 项增强晋级 stable：

- [在 Pod 中支持 User Namespaces](https://kep.k8s.io/127)
- [Service Account token 外部签名 API](https://kep.k8s.io/740)
- [加速递归 SELinux 标签变更](https://kep.k8s.io/1710)
- [Portworx in-tree 文件驱动迁移到 CSI 驱动](https://kep.k8s.io/2589)
- [细粒度 Kubelet API 授权](https://kep.k8s.io/2862)
- [Mutating Admission Policies](https://kep.k8s.io/3962)
- [节点日志查询](https://kep.k8s.io/2258)
- [VolumeGroupSnapshot](https://kep.k8s.io/3476)
- [可变的 CSINode Allocatable 属性](https://kep.k8s.io/4876)
- [DRA：设备请求中的优先候选项](https://kep.k8s.io/4816)
- [基于 cgroupv2 的 PSI 支持](https://kep.k8s.io/4205)
- [新增 ProcMount 选项](https://kep.k8s.io/4265)
- [DRA：扩展 PodResources 以包含 Dynamic Resource Allocation 的资源](https://kep.k8s.io/3695)
- [VolumeSource：OCI Artifact 和/或 Image](https://kep.k8s.io/4639)
- [CPU Manager 中 L3 缓存拓扑感知的拆分](https://kep.k8s.io/5109)
- [DRA：ResourceClaim 与 ResourceClaimTemplate 的 AdminAccess](https://kep.k8s.io/5018)
- [移除 Kubernetes API 类型的 gogo protobuf 依赖](https://kep.k8s.io/5589)
- [CSI 驱动通过 secrets 字段选用 service account token](https://kep.k8s.io/5538)

## 弃用、移除与社区更新

随着 Kubernetes 的发展与成熟，特性可能被弃用、移除，或被更好的方案替代，以改善项目整体健康。关于这一过程的更多细节，请参阅 Kubernetes 的弃用与移除策略。Kubernetes v1.36 包含若干弃用。

### 弃用 Service 的 `.spec.externalIPs`

本次发布中，Service `spec` 里的 `externalIPs` 字段被弃用。这意味着功能仍然存在，但将不再在**未来**的 Kubernetes 版本中生效。如果你当前依赖该字段，应计划迁移。多年来这一直是已知的安全隐患，如 [CVE-2020-8554](https://github.com/kubernetes/kubernetes/issues/97076) 所述，它会让集群流量面临中间人攻击。从 Kubernetes v1.36 起，你使用该字段时会看到弃用警告，完整移除计划在 v1.43。

如果你的 Service 仍依赖 `externalIPs`，可以考虑改用 LoadBalancer service 做云上托管入口、用 NodePort 做简单端口暴露，或使用 [Gateway API](https://gateway-api.sigs.k8s.io/) 以更灵活、更安全地处理外部流量。

关于该字段及其弃用的更多细节，请参阅 [External IPs](https://kubernetes.io/docs/concepts/services-networking/service/#external-ips)，或阅读 [KEP-5707：弃用 service.spec.externalIPs](https://kep.k8s.io/5707)。

### 移除 `gitRepo` 卷驱动

`gitRepo` 卷类型自 v1.11 起就被弃用。在 Kubernetes v1.36 中，`gitRepo` 卷插件被永久禁用，无法再重新打开。该变更保护集群免受一个严重安全问题的影响：使用 `gitRepo` 可能让攻击者以 root 身份在节点上执行代码。

尽管 `gitRepo` 已弃用多年、也一直被推荐改用更好的替代方案，在之前的版本中它在技术上仍可用。从 v1.36 起，这条路被永久关闭，因此任何仍依赖 `gitRepo` 的既有工作负载都需要迁移到受支持的做法，例如 init 容器或外部 `git-sync` 风格的工具。

关于该移除的更多细节，请参阅 [KEP-5040：移除 gitRepo 卷驱动](https://kep.k8s.io/5040)

## 发布说明

Kubernetes v1.36 发布的完整细节请查看[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.36.md)。

## 可用性

Kubernetes v1.36 可在 [GitHub](https://github.com/kubernetes/kubernetes/releases/tag/v1.36.0) 或 [Kubernetes 下载页面](https://kubernetes.io/releases/download/)下载。

要开始使用 Kubernetes，请查看[这些教程](https://kubernetes.io/docs/tutorials/)，或使用 [minikube](https://minikube.sigs.k8s.io/) 运行本地 Kubernetes 集群。你也可以很方便地[用 kubeadm 安装 v1.36](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/install-kubeadm/)。

## 发布团队

Kubernetes 的可能性只来自社区的支持、投入与辛勤工作。每个发布团队都由专注的社区志愿者组成，他们协作构建你依赖的 Kubernetes 版本中众多部件。这需要来自社区各个角落的专业技能，从代码本身到文档与项目管理。

我们要感谢整个[发布团队](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.36/release-team.md)，感谢他们为向社区交付 Kubernetes v1.36 所花费的日日夜夜。发布团队的成员从首次担任 shadow 的人，到经过多个发布周期历练、再次回归的团队负责人都有。特别感谢我们的发布负责人 Ryota Sawada，感谢他引导我们走过一个成功的发布周期，感谢他亲手解决问题的作风，也感谢他带来推动社区前行的能量与关怀。

## 项目速度

CNCF K8s 的 [DevStats](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&var-period=m&var-repogroup_name=All) 项目汇总了与 Kubernetes 及各子项目速度相关的许多有趣数据点。它涵盖从个人贡献到参与贡献的公司数量等各方面，展示了推动这一生态演进所需的努力的深度与广度。

在 v1.36 发布周期内（自 2026 年 1 月 12 日至 2026 年 4 月 22 日，历时 15 周），Kubernetes 收到了来自多达 106 家公司与 491 位个人的贡献。在更广的云原生生态中，这一数字上升到 370 家公司，共计 2235 位贡献者。

注意，「贡献」的计入口径包括：提交 commit、代码评审、评论、创建议题或 PR、评审 PR（含博客与文档），或对议题与 PR 发表评论。如果你有兴趣参与贡献，请访问贡献者网站上的[入门指南](https://www.kubernetes.dev/docs/guide/#getting-started)。

本数据的来源：

- [为 Kubernetes 贡献的公司](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&from=1747609200000&to=1756335599000&var-period=d28&var-repogroup_name=Kubernetes&var-repo_name=kubernetes%2Fkubernetes)
- [整体生态贡献](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&from=1747609200000&to=1756335599000&var-period=d28&var-repogroup_name=All&var-repo_name=kubernetes%2Fkubernetes)

## 活动更新

探索即将举行的 Kubernetes 与云原生活动，包括 KubeCon + CloudNativeCon、KCD 以及全球其他值得关注的会议。保持关注，参与 Kubernetes 社区！

**2026 年 4 月**

- KCD - [Kubernetes Community Days: Guadalajara](https://community.cncf.io/events/details/cncf-kcd-guadalajara-presents-kcd-guadalajara-2026/cohost-kcd-guadalajara/)：2026 年 4 月 18 日 | 墨西哥瓜达拉哈拉

**2026 年 5 月**

- KCD - [Kubernetes Community Days: Toronto](https://community.cncf.io/events/details/cncf-kcd-toronto-presents-kcd-toronto-2026/)：2026 年 5 月 13 日 | 加拿大多伦多
- KCD - [Kubernetes Community Days: Texas](https://community.cncf.io/events/details/cncf-kcd-texas-presents-kcd-texas-2026/cohost-kcd-texas/)：2026 年 5 月 15 日 | 美国奥斯汀
- KCD - [Kubernetes Community Days: Istanbul](https://community.cncf.io/events/details/cncf-kcd-istanbul-presents-kcd-istanbul-2026/)：2026 年 5 月 15 日 | 土耳其伊斯坦布尔
- KCD - [Kubernetes Community Days: Helsinki](https://community.cncf.io/events/details/cncf-kcd-helsinki-presents-kubernetes-community-days-helsinki-2026/)：2026 年 5 月 20 日 | 芬兰赫尔辛基
- KCD - [Kubernetes Community Days: Czech & Slovak](https://community.cncf.io/events/details/cncf-kcd-czech-slovak-presents-kcd-czech-amp-slovak-prague-2026/)：2026 年 5 月 21 日 | 捷克布拉格

**2026 年 6 月**

- KCD - [Kubernetes Community Days: New York](https://community.cncf.io/events/details/cncf-kcd-new-york-presents-kcd-new-york-2026/)：2026 年 6 月 10 日 | 美国纽约
- KCD - [Kubernetes Community Days: Kuala Lumpur](https://community2.cncf.io/events/details/cncf-kcd-kuala-lumpur-2026-presents-kcd-kuala-lumpur-2026/)：2026 年 6 月 27 日 | 马来西亚吉隆坡
- [KubeCon + CloudNativeCon India 2026：2026 年 6 月 18-19 日](https://events.linuxfoundation.org/kubecon-cloudnativecon-india/) | 印度孟买

**2026 年 7 月**

- [KubeCon + CloudNativeCon Japan 2026：2026 年 7 月 29-30 日](https://events.linuxfoundation.org/kubecon-cloudnativecon-japan/) | 日本横滨

**2026 年 9 月**

- KCD - [Kubernetes Community Days: San Francisco Bay Area](https://community2.cncf.io/events/details/cncf-kcd-sf-bay-area-presents-kcd-san-francisco-bay-area-2026/)：2026 年 9 月 1 日 | 美国山景城
- [KubeCon + CloudNativeCon China 2026：2026 年 9 月 8-9 日](https://www.lfopensource.cn/kubecon-cloudnativecon-openinfra-summit-pytorch-conference-china/) | 中国上海

**2026 年 10 月**

- KCD - [Kubernetes Community Days: UK：2026 年 10 月 19 日](https://community.cncf.io/events/details/cncf-kcd-uk-presents-kubernetes-community-days-uk-edinburgh-2026/) | 英国爱丁堡

**2026 年 11 月**

- KCD - [Kubernetes Community Days: Porto](https://community.cncf.io/events/details/cncf-kcd-porto-presents-kcd-porto-2026-collab-with-devops-days-portugal/)：2026 年 11 月 19 日 | 葡萄牙波尔图
- [KubeCon + CloudNativeCon North America 2026](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)：2026 年 11 月 9-12 日 | 美国盐湖城

你可以在[这里](https://community.cncf.io/events/#/list)找到最新的活动详情。

## 即将举行的发布网络研讨会

欢迎参加 Kubernetes v1.36 发布团队的成员于 **2026 年 5 月 20 日（星期三）16:00（UTC）** 举行的分享，了解本次发布的亮点。更多信息与报名方式，请访问 CNCF Online Programs 站点上的[活动页面](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cloud-native-live-kubernetes-v136-release/)。

## 参与进来

参与 Kubernetes 最简单的方式，是加入众多与你兴趣相符的[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）。有想在 Kubernetes 社区播报的内容？在我们的每周[社区会议](https://github.com/kubernetes/community/tree/master/communication)上发声，或通过下面的渠道。感谢你持续的反馈与支持。

- 在 Bluesky 上关注 [@kubernetes.io](https://bsky.app/profile/kubernetes.io) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 上参与社区讨论
- 在 [Slack](https://slack.k8s.io/) 上加入社区
- 在 [Stack Overflow](https://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)
- 在[博客](https://kubernetes.io/blog/)上了解更多 Kubernetes 动态
- 进一步了解 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)

---

## 总结

- **这版的主线是把「宽权限」拆细**：细粒度 kubelet 授权让监控只需 `nodes/metrics`/`nodes/stats`，User Namespaces 让容器内 root 不再等于节点 root，约束式 impersonation 让代操作不再等于全权代理。三者解决的是同一类问题——降低单点被攻破后的爆炸半径。
- **声明式收纳 webhook**：MutatingAdmissionPolicies 与 `validation-gen` 同时 GA，意味着变更逻辑可以写进 CEL 策略、校验规则可以写进 Go struct tag，最终产物是 API server 内的代码，而不是一个需要高可用与证书轮换的外部服务。
- **调度粒度从 Pod 上升到「工作负载」**：WAS 套件以 Alpha 引入 PodGroup 与原子化组调度周期，取代了仅靠 `minMember` 的 gang scheduling 近似。它是 Alpha，API 还会变，但「一眼评估整组」已经写进调度器的主循环。
- **硬件管理走 DRA 路线**：DRA 的 beta/alpha 特性（分区、可消费容量、设备污点、downward API 暴露属性）在持续补齐，官方明确把 DRA 定位为遗留 device plugin 的生产级替代；同时 `allocatedResourcesStatus` 进入 Beta，让硬件故障第一次能在 Pod 状态里被看到。
- **升级前要做的功课**：`gitRepo` 卷在此版本彻底不可用（必须迁到 init 容器或 `git-sync`）；`externalIPs` 开始告警、v1.43 移除；SELinux 卷标签默认改用 mount 时打标签，跨特权/非特权 Pod 共享卷的写法需要逐个审计。
- 一句话概括：v1.36 是一次「收口」——把过去只能授出的节点级大权限，逐个换成可审计的小权限。

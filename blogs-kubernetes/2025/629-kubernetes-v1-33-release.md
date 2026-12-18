# Kubernetes v1.33：Octarine

> 原文标题：Kubernetes v1.33: Octarine
> 原文链接：https://kubernetes.io/blog/2025/04/23/kubernetes-v1-33-release/
> 发布日期：2025-04-23
> 原文作者：Kubernetes v1.33 Release Team

---

## 核心要点

- v1.33 共包含 **64 项增强**：18 项晋级 Stable、20 项进入 Beta、24 项进入 Alpha、2 项被弃用或撤回。
- **Sidecar 容器正式 GA**（KEP-753）：以 `restartPolicy: Always` 的 init container 形式实现，支持启动/就绪/存活探针，OOM 分值调整与主容器对齐。
- **Pod 资源原地调整进入 Beta**（KEP-1287）：不再重启 Pod 即可改 CPU/内存，纵向扩缩容可以做到零停机。
- **Endpoints API 正式弃用**（KEP-4974）：v1.33 起读写 Endpoints 会收到 API Server 警告，应迁移到 EndpointSlices。
- 三项移除：`status.nodeInfo.kubeProxyVersion` 字段（KEP-4004）、in-tree gitRepo 卷驱动（KEP-5040）、Windows Pod 的 host network 支持（KEP-3503）。
- 网络侧两项 GA：kube-proxy 的 `nftables` 后端（KEP-3866，但 Linux 上 `iptables` 仍是默认）与 `trafficDistribution: PreferClose`（KEP-4444）。

## 导读

每个大版本发布，发布团队都会写一篇这样的总览：把散落在几十个 KEP 里的变化收进一篇文章，按 Stable / Beta / Alpha / 移除分层交代。v1.33 的主题叫 Octarine，取自《碟形世界》里只有巫师和猫能看见的第八种颜色，64 项增强正好对应 logo 上的 64 颗星。对你来说，这一版真正需要动作的是三件事：Endpoints 开始告警、gitRepo 卷驱动被移除、以及 sidecar 与原地资源调整这两个直接影响工作负载写法的特性分别 GA 和 Beta。读完你能列出一份升级前的核对清单。

---

与之前的版本一样，Kubernetes v1.33 的发布带来了新的 Stable、Beta 与 Alpha 特性。持续交付高质量的版本，彰显了我们开发周期的强健，以及社区给予的蓬勃支持。

本次发布包含 64 项增强。其中 18 项已晋级至 Stable，20 项进入 Beta，24 项进入 Alpha，另有 2 项被弃用或撤回。

![64 项增强按成熟度分流：18 项晋级 Stable、20 项进入 Beta、24 项进入 Alpha、2 项被弃用或撤回。](/images/posts/kubernetes/629-kubernetes-v1-33-release/01-enhancement-split.svg)

本次发布还有一些值得注意的[弃用与移除](#弃用与移除)；如果你已经在运行旧版本的 Kubernetes，请务必阅读这部分。

## 发布主题与 Logo

Kubernetes v1.33 的主题是 **Octarine：魔法之色**¹，灵感来自 Terry Pratchett 的《碟形世界》（*Discworld*）系列。这个版本想表达的是 Kubernetes 在整个生态中所释放的开源魔法²。

如果你熟悉碟形世界，或许能认出：看不见的大学（Unseen University）塔尖上蹲着一只小小的沼泽龙，正仰望着安科-莫波克城（Ankh-Morpork）上空那轮 Kubernetes 之月，背景里是 64 颗星³。

随着 Kubernetes 迈入第二个十年，我们既致敬维护者的巫术，也致敬新贡献者的好奇心，以及驱动这个项目前行的协作精神。v1.33 的发布提醒我们：正如 Pratchett 所写，「即使你知道它是怎么变的，它依然是魔法。」即便你熟悉 Kubernetes 代码库的每一个角落，在发布周期结束时回头看，你仍会发现 Kubernetes 依旧充满魔力。

Kubernetes v1.33 见证了开源创新持久的力量——来自世界各地的数百位贡献者⁴共同创造出真正非凡的东西。每一个新特性背后，Kubernetes 社区都在维护和改进这个项目，确保它安全、可靠、按时发布。每次发布都建立在上一次之上，创造出单靠我们自己无法达成的成果。

1. Octarine 是神话中的第八种颜色，只有通晓奥术者——巫师、女巫，当然还有猫——才能看见。偶尔也包括某个盯着 IPtable 规则看太久的人。
2. 任何足够先进的技术都与魔法无异……？
3. 并非巧合的是，v1.33 也恰好包含 64 个 KEP（Kubernetes Enhancement Proposal）。
4. 参见 v1.33 的「项目速度」一节 🚀

## 重点更新一览

Kubernetes v1.33 充满新特性与改进。以下是发布团队希望重点介绍的几项更新！

### Stable：sidecar 容器

sidecar 模式指的是部署独立的辅助容器，来处理网络、日志、指标采集等领域的额外能力。sidecar 容器在 v1.33 中晋级 Stable。

Kubernetes 把 sidecar 实现为一类特殊的 init container，其 `restartPolicy: Always`，从而确保 sidecar 在应用容器之前启动、在整个 Pod 生命周期内保持运行、并在主容器退出后自动终止。

此外，sidecar 可以使用探针（startup、readiness、liveness）来表明自身的运行状态；它们的内存不足（OOM）分值调整也与主容器对齐，避免在内存压力下被提前杀掉。

想了解更多，请阅读 [Sidecar 容器](https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/)。

这项工作属于 [KEP-753: Sidecar Containers](https://kep.k8s.io/753)，由 SIG Node 主导。

> 💡 **译注**：为什么 sidecar 一定要「在主容器之前启动」？因为它的职责通常是**承接主容器的输出**——日志收集器、流量代理、指标抓取都是如此。如果它启动得比应用晚，应用启动初期写出的日志和建立连接就可能被漏掉；而在退出时反过来，sidecar 要比主容器活得久一点，才能把最后一批日志刷出去。用 init container 的语义来实现，恰好天然满足了「先起后停」这个顺序保证，这也是 Kubernetes 没有另开字段的原因。

### Beta：Pod 的原地资源调整，实现纵向伸缩

工作负载可以用 Deployment、StatefulSet 等 API 来定义。它们描述的是应当运行的 Pod 模板，包括内存与 CPU 资源，以及应当运行的 Pod 副本数。工作负载可以横向伸缩——修改 Pod 副本数；也可以纵向伸缩——修改 Pod 容器所需的资源。在这项增强之前，Pod `spec` 中定义的容器资源是不可变的，修改 Pod 模板里的任何这类细节都会触发 Pod 重建。

但如果你能动态更新现有 Pod 的资源配比，而不用重启它们呢？

[KEP-1287](https://kep.k8s.io/1287) 正是为了实现这种 Pod 原地更新。它在 v1.27 以 Alpha 发布，在 v1.33 晋级 Beta。这开启了许多可能性：有状态进程的纵向扩容可以零停机，流量低谷时无缝缩容，甚至可以在启动阶段分配更多资源、待初始化完成后再调低。

这项工作属于 [KEP-1287: In-Place Update of Pod Resources](https://kep.k8s.io/1287)，由 SIG Node 与 SIG Autoscaling 主导。

### Alpha：kubectl 新增 `.kuberc` 用户偏好配置

在 v1.33 中，`kubectl` 引入了一个新的 Alpha 特性：用可选启用的配置文件 `.kuberc` 存放用户偏好。这个文件可以包含 `kubectl` 别名与覆盖项（例如默认使用[服务端应用](https://kubernetes.io/docs/reference/using-api/server-side-apply/)），而集群凭据与主机信息仍留在 kubeconfig 中。这种分离让你可以跨不同目标集群、不同 kubeconfig 共用同一套 `kubectl` 使用偏好。

要启用这个 Alpha 特性，用户可以设置环境变量 `KUBECTL_KUBERC=true` 并创建 `.kuberc` 配置文件。默认情况下，`kubectl` 会在 `~/.kube/kuberc` 查找该文件。你也可以用 `--kuberc` 参数指定其他位置，例如：`kubectl --kuberc /var/kube/rc`。

这项工作属于 [KEP-3104: Separate kubectl user preferences from cluster configs](https://kep.k8s.io/3104)，由 SIG CLI 主导。

## 晋级 Stable 的特性

*以下是 v1.33 发布后已稳定的一部分改进。*

### Indexed Job 按索引设置重试上限

本次发布让一项特性晋级 Stable：允许为 Indexed Job 按索引分别设置重试上限。传统上，Kubernetes Job 中的 `backoffLimit` 参数指定的是「整个 Job 被视为失败之前允许的重试次数」。这项增强让 Indexed Job 中的每个索引都能拥有自己的重试上限，从而对单个任务的重试行为提供更细粒度的控制。这确保某些索引的失败不会让整个 Job 提前终止，其他索引可以继续独立处理。

这项工作属于 [KEP-3850: Backoff Limit Per Index For Indexed Jobs](https://kep.k8s.io/3850)，由 SIG Apps 主导。

### Job success policy

借助 `.spec.successPolicy`，用户可以指定哪些 Pod 索引必须成功（`succeededIndexes`）、必须有多少个 Pod 成功（`succeededCount`），或两者的组合。这项特性对多种工作负载都有好处，包括「部分完成即可」的仿真任务，以及只有 leader 的成功决定 Job 整体结果的 leader-worker 模式。

这项工作属于 [KEP-3998: Job success/completion policy](https://kep.k8s.io/3998)，由 SIG Apps 主导。

### Bound ServiceAccount token 的安全性改进

这项增强引入了若干特性，例如在 token 中纳入唯一的 token 标识符（即 [JWT ID Claim，也称 JTI](https://datatracker.ietf.org/doc/html/rfc7519#section-4.1.7)）以及节点信息，从而实现更精确的校验与审计。此外，它支持节点级别的限制，确保 token 只能在指定节点上使用，从而降低 token 被滥用和潜在安全泄露的风险。这些改进现已正式可用，目标是提升 Kubernetes 集群中 ServiceAccount token 的整体安全水平。

这项工作属于 [KEP-4193: Bound service account token improvements](https://kep.k8s.io/4193)，由 SIG Auth 主导。

### kubectl 支持 subresource

`--subresource` 参数现已对 `get`、`patch`、`edit`、`apply`、`replace` 等 kubectl 子命令正式可用，让用户可以读取和更新所有支持子资源的资源的子资源。想了解支持哪些子资源，请参阅 [kubectl 参考文档](https://kubernetes.io/docs/reference/kubectl/conventions/#subresources)。

这项工作属于 [KEP-2590: Add subresource support to kubectl](https://kep.k8s.io/2590)，由 SIG CLI 主导。

### 多 Service CIDR

这项增强为 Service IP 引入了新的分配逻辑实现。在整个集群范围内，每个 `type: ClusterIP` 的 Service 都必须分配到一个唯一的 IP 地址。如果尝试创建一个指定了已被分配的 cluster IP 的 Service，就会返回错误。更新后的 IP 地址分配逻辑使用了两个新的稳定 API 对象：`ServiceCIDR` 与 `IPAddress`。这些 API 现已正式可用，让集群管理员可以动态扩充可用于 `type: ClusterIP` Service 的 IP 地址数量（通过创建新的 ServiceCIDR 对象）。

这项工作属于 [KEP-1880: Multiple Service CIDRs](https://kep.k8s.io/1880)，由 SIG Network 主导。

### kube-proxy 的 `nftables` 后端

kube-proxy 的 `nftables` 后端现已稳定，它带来了一套新实现，显著提升了 Kubernetes 集群中 Service 实现的性能与可伸缩性。出于兼容性考虑，Linux 节点上 `iptables` 仍是默认后端。如果你想试试，请查看[迁移指南](https://kubernetes.io/docs/reference/networking/virtual-ips/#migrating-from-iptables-mode-to-nftables)。

这项工作属于 [KEP-3866: nftables kube-proxy backend](https://kep.k8s.io/3866)，由 SIG Network 主导。

### 使用 `trafficDistribution: PreferClose` 的拓扑感知路由

本次发布把拓扑感知路由与流量分布晋级至 GA，这让我们可以在多可用区集群中优化 Service 流量。EndpointSlice 中的拓扑感知提示让 kube-proxy 这类组件可以优先把流量路由到同可用区的 endpoint，从而降低延迟与跨区数据传输成本。在此基础上，Service 的 spec 新增了 `trafficDistribution` 字段，`PreferClose` 选项会依据网络拓扑把流量导向最近的可用 endpoint。这种配置通过最小化跨区通信，提升了性能与成本效率。

这项工作属于 [KEP-4444: Traffic Distribution for Services](https://kep.k8s.io/4444) 与 [KEP-2433: Topology Aware Routing](https://kep.k8s.io/2433)，由 SIG Network 主导。

### 拒绝非 SMT 对齐工作负载的选项

这项特性为 CPU Manager 增加了策略选项，使其能够拒绝与同时多线程（Simultaneous Multithreading，SMT）配置不对齐的工作负载。这项增强现已正式可用：当 Pod 请求独占 CPU 核时，CPU Manager 可以在启用 SMT 的系统上强制分配成对的完整核心（包含主线程与兄弟线程），从而避免工作负载以非预期的方式共享 CPU 资源。

这项工作属于 [KEP-2625: node: cpumanager: add options to reject non SMT-aligned workload](https://kep.k8s.io/2625)，由 SIG Node 主导。

### 用 `matchLabelKeys` 与 `mismatchLabelKeys` 定义 Pod 亲和或反亲和

`matchLabelKeys` 与 `mismatchLabelKeys` 字段现在可用于 Pod 亲和性条目，让用户可以精细控制 Pod 期望共处（Affinity）或不共处（AntiAffinity）的范围。这些新晋稳定的选项补充了现有的 `labelSelector` 机制。亲和性字段有助于为灵活多样的滚动更新提供更好的调度，也能基于全局配置把某些工具或控制器管理的服务隔离开。

这项工作属于 [KEP-3633: Introduce MatchLabelKeys to Pod Affinity and Pod Anti Affinity](https://kep.k8s.io/3633)，由 SIG Scheduling 主导。

### 计算 Pod 拓扑分布偏斜时考虑污点与容忍

这项增强为 `PodTopologySpread` 引入了两个字段：`nodeAffinityPolicy` 与 `nodeTaintsPolicy`。这些字段让用户可以指定在计算 Pod 跨节点分布时是否应考虑节点亲和性规则与节点污点。默认情况下，`nodeAffinityPolicy` 设为 `Honor`，意味着只有满足 Pod 节点亲和性或选择器的节点才被纳入分布计算。`nodeTaintsPolicy` 默认为 `Ignore`，表示除非显式指定，否则不考虑节点污点。这项增强对 Pod 放置提供了更细的控制，确保 Pod 被调度到同时满足亲和性与污点容忍要求的节点上，从而避免因约束不满足而长期处于 Pending 状态。

这项工作属于 [KEP-3094: Take taints/tolerations into consideration when calculating PodTopologySpread skew](https://kep.k8s.io/3094)，由 SIG Scheduling 主导。

### Volume populators

在 v1.24 以 Beta 发布之后，*volume populators* 在 v1.33 晋级 GA。这项新晋稳定的特性提供了一种方式，让用户可以从多种数据源预填充卷，而不只是从 PersistentVolumeClaim（PVC）克隆或卷快照填充。该机制依赖 PersistentVolumeClaim 中的 `dataSourceRef` 字段。与既有的 `dataSource` 字段相比，这个字段提供了更大的灵活性，允许用自定义资源作为数据源。

一个特殊控制器 `volume-data-source-validator` 负责校验这些数据源引用；同时还有一个新晋稳定的 CustomResourceDefinition（CRD），对应名为 VolumePopulator 的 API kind。VolumePopulator API 让卷填充控制器可以注册它们支持的数据源类型。要使用 volume populators，你需要在集群中部署好相应的 CRD。

这项工作属于 [KEP-1495: Generic data populators](https://kep.k8s.io/1495)，由 SIG Storage 主导。

### 始终遵守 PersistentVolume 回收策略

这项增强解决了一个问题：PersistentVolume（PV）的回收策略未能被一致地遵守，导致潜在的存储资源泄漏。具体来说，如果 PV 在其关联的 PersistentVolumeClaim（PVC）之前被删除，「Delete」回收策略可能不会被执行，底层存储资产就被保留下来。为缓解这一点，Kubernetes 现在会在相关的 PV 上设置 finalizer，确保无论删除顺序如何，回收策略都会被强制执行。这项增强避免了存储资源被意外保留，并保持 PV 生命周期管理的一致性。

这项工作属于 [KEP-2644: Always Honor PersistentVolume Reclaim Policy](https://kep.k8s.io/2644)，由 SIG Storage 主导。

## Beta 新特性

*以下是 v1.33 发布后进入 Beta 的一部分改进。*

### Windows kube-proxy 支持 Direct Service Return（DSR）

DSR 通过允许经负载均衡器转发的返回流量绕过负载均衡器、直接响应客户端来提供性能优化：既减轻了负载均衡器的压力，也降低了整体延迟。关于 Windows 上的 DSR，请阅读 [Direct Server Return (DSR) in a nutshell](https://techcommunity.microsoft.com/blog/networkingblog/direct-server-return-dsr-in-a-nutshell/693710)。

DSR 支持最初在 v1.14 引入，现由 SIG Windows 作为 [KEP-5100: Support for Direct Service Return (DSR) and overlay networking in Windows kube-proxy](https://kep.k8s.io/5100) 的一部分晋级 Beta。

### 结构化参数支持

结构化参数支持在 Kubernetes v1.33 中继续作为 Beta 特性，但这个 Dynamic Resource Allocation（DRA）的核心部分已取得显著改进。新增的 v1beta2 版本简化了 `resource.k8s.io` API，拥有命名空间级 `edit` 角色的普通用户现在也可以使用 DRA。

`kubelet` 现在包含无缝升级支持，让以 DaemonSet 部署的驱动可以使用滚动更新机制。对 DRA 实现而言，这避免了 ResourceSlice 被删除再重建，使其在升级期间保持不变。此外，在注销驱动之后、`kubelet` 开始清理之前引入了 30 秒的宽限期，为那些不使用滚动更新的驱动提供更好的支持。

这项工作属于 [KEP-4381: DRA: structured parameters](https://kep.k8s.io/4381)，由 WG Device Management（一个包含 SIG Node、SIG Scheduling 与 SIG Autoscaling 的跨职能团队）主导。

### 网络接口的 Dynamic Resource Allocation（DRA）

通过 DRA 标准化上报网络接口数据的能力在 v1.32 引入，并在 v1.33 晋级 Beta。这让更原生的 Kubernetes 网络集成成为可能，简化了网络设备的管理与开发。此前的 [v1.32 发布公告](https://kubernetes.io/blog/2024/12/11/kubernetes-v1-32-release/#dra-standardized-network-interface-data-for-resource-claim-status)已介绍过这一内容。

这项工作属于 [KEP-4817: DRA: Resource Claim Status with possible standardized network interface data](https://kep.k8s.io/4817)，由 SIG Network、SIG Node 与 WG Device Management 主导。

### 调度器 activeQ 为空时提前处理未调度的 Pod

这项特性改进了队列的调度行为。在内部，调度器的做法是：当 *activeQ* 为空时，从 *backoffQ* 中弹出那些并非因错误而退避的 Pod。此前，即便 *activeQ* 为空，调度器也会进入空闲状态；这项增强通过避免这种情况提升了调度效率。

这项工作属于 [KEP-5142: Pop pod from backoffQ when activeQ is empty](https://kep.k8s.io/5142)，由 SIG Scheduling 主导。

### Kubernetes 调度器中的异步抢占

抢占通过驱逐低优先级的 Pod，确保高优先级 Pod 获得所需资源。异步抢占在 v1.32 以 Alpha 引入，在 v1.33 晋级 Beta。通过这项增强，删除 Pod 的 API 调用这类重操作会并行处理，让调度器可以继续调度其他 Pod 而不被拖慢。这项改进在 Pod 频繁创建销毁或调度失败频发的集群中尤其有用，能带来更高效、更有韧性的调度过程。

这项工作属于 [KEP-4832: Asynchronous preemption in the scheduler](https://kep.k8s.io/4832)，由 SIG Scheduling 主导。

### ClusterTrustBundles

ClusterTrustBundle 是一种集群级的资源，用于存放 X.509 信任锚（根证书），它在 v1.33 晋级 Beta。这个 API 让集群内的证书签发者可以更方便地向集群工作负载发布、传递 X.509 信任锚。

这项工作属于 [KEP-3257: ClusterTrustBundles（此前称 Trust Anchor Sets）](https://kep.k8s.io/3257)，由 SIG Auth 主导。

### 更细粒度的 SupplementalGroups 控制

这项特性在 v1.31 引入，在 v1.33 晋级 Beta 并默认启用。只要你的集群启用了 `SupplementalGroupsPolicy` 特性门控，Pod `securityContext` 中的 `supplementalGroupsPolicy` 字段就支持两种策略：默认的 Merge 策略保持向后兼容，把显式指定的组与容器镜像 `/etc/group` 文件中的组合并；而新的 Strict 策略只应用显式定义的组。

这项增强有助于解决一类安全问题：来自容器镜像的隐式组成员身份可能导致非预期的文件访问权限，并绕过策略控制。

这项工作属于 [KEP-3619: Fine-grained SupplementalGroups control](https://kep.k8s.io/3619)，由 SIG Node 主导。

### 支持把镜像挂载为卷

把 Open Container Initiative（OCI）镜像作为卷在 Pod 中使用的支持在 v1.31 引入，现已晋级 Beta。这项特性允许用户在 Pod 中把一个镜像引用指定为卷，并在容器中把它作为卷挂载复用。这为「把卷数据单独打包、在 Pod 内的容器之间共享、而不必塞进主镜像」提供了可能，从而减少漏洞面并简化镜像构建。

这项工作属于 [KEP-4639: VolumeSource: OCI Artifact and/or Image](https://kep.k8s.io/4639)，由 SIG Node 与 SIG Storage 主导。

### Linux Pod 内支持 user namespace

截至撰写时，最古老的未关闭 KEP 之一是 [KEP-127](https://kep.k8s.io/127)：通过为 Pod 使用 Linux [user namespace](https://kubernetes.io/docs/concepts/workloads/pods/user-namespaces/)来改善 Pod 安全性。这个 KEP 最早在 2016 年末提出，经过多次迭代，在 v1.25 发布 Alpha，在 v1.30 首次 Beta（默认关闭），并在 v1.33 转为默认开启的 Beta。

除非你手动指定 `pod.spec.hostUsers` 显式选择启用，否则这项支持不会影响既有的 Pod。正如 [v1.30 前瞻文章](https://kubernetes.io/blog/2024/03/12/kubernetes-1-30-upcoming-changes/)所强调的，这是缓解漏洞的一个重要里程碑。

这项工作属于 [KEP-127: Support User Namespaces in pods](https://kep.k8s.io/127)，由 SIG Node 主导。

### Pod 的 `procMount` 选项

`procMount` 选项在 v1.12 作为 Alpha 引入，在 v1.31 作为默认关闭的 Beta，在 v1.33 转为默认开启的 Beta。这项增强通过允许用户微调对 `/proc` 文件系统的访问来改善 Pod 隔离。具体来说，它在 Pod `securityContext` 中增加了一个字段，让你可以覆盖「遮罩并将某些 `/proc` 路径标记为只读」的默认行为。这在用户想借助 user namespace 在 Kubernetes Pod 内运行非特权容器的场景中尤其有用。通常情况下，容器运行时（通过 CRI 实现）会以严格的 `/proc` 挂载设置启动外层容器。然而，要在非特权 Pod 中成功运行嵌套容器，用户需要一种放松这些默认值的机制，这项特性正好提供了它。

这项工作属于 [KEP-4265: add ProcMount option](https://kep.k8s.io/4265)，由 SIG Node 主导。

### CPUManager 策略：把 CPU 分散到多个 NUMA 节点

这项特性为 CPU Manager 增加了一个新的策略选项，把 CPU 分散到多个非统一内存访问（Non-Uniform Memory Access，NUMA）节点上，而不是集中在单个节点。它通过把工作负载均衡到多个 NUMA 节点来优化 CPU 资源分配，从而在多 NUMA 系统中提升性能与资源利用率。

这项工作属于 [KEP-2902: Add CPUManager policy option to distribute CPUs across NUMA nodes instead of packing them](https://kep.k8s.io/2902)，由 SIG Node 主导。

### PreStop hook 支持零秒休眠

Kubernetes 1.29 为 Pod 中的 `preStop` 生命周期钩子引入了 Sleep 动作，允许容器在终止前暂停一段指定时间。这提供了一种直接延迟容器关闭的方式，便于完成连接排空或清理等操作。

现在，`preStop` 钩子中的 Sleep 动作可以作为 Beta 特性接受零秒时长。这允许定义一个空操作的 `preStop` 钩子，在需要 `preStop` 钩子但不希望延迟时很有用。

这项工作属于 [KEP-3960: Introducing Sleep Action for PreStop Hook](https://kep.k8s.io/3960) 与 [KEP-4818: Allow zero value for Sleep Action of PreStop Hook](https://kep.k8s.io/4818)，由 SIG Node 主导。

### Kubernetes 原生类型声明式校验的内部工具

在内部，Kubernetes 已经开始使用一种新的机制来校验对象以及对对象的变更。Kubernetes v1.33 引入了 `validation-gen`，这是 Kubernetes 贡献者用来生成声明式校验规则的内部工具。总体目标是提升 API 校验的健壮性与可维护性：让开发者以声明式方式指定校验约束，减少手写代码的错误，并确保整个代码库中的一致性。

这项工作属于 [KEP-5073: Declarative Validation Of Kubernetes Native Types With validation-gen](https://kep.k8s.io/5073)，由 SIG API Machinery 主导。

## Alpha 新特性

*以下是 v1.33 发布后进入 Alpha 的一部分改进。*

### HorizontalPodAutoscaler 可配置容忍度

这项特性为 HorizontalPodAutoscaler 引入了可配置的容忍度，用以抑制指标小幅波动引发的伸缩反应。

这项工作属于 [KEP-4951: Configurable tolerance for Horizontal Pod Autoscalers](https://kep.k8s.io/4951)，由 SIG Autoscaling 主导。

### 可配置的容器重启延迟

这项特性在 v1.32 作为 alpha1 引入，提供了一组 kubelet 级别的配置，用于微调 CrashLoopBackOff 的处理方式。

这项工作属于 [KEP-4603: Tune CrashLoopBackOff](https://kep.k8s.io/4603)，由 SIG Node 主导。

### 自定义容器停止信号

在 Kubernetes v1.33 之前，停止信号只能定义在容器镜像中（例如通过镜像元数据里的 `StopSignal` 配置字段）。如果你想修改终止行为，就必须构建一个自定义镜像。在 Kubernetes v1.33 中启用（Alpha 阶段的）`ContainerStopSignals` 特性门控后，你可以直接在 Pod spec 中定义自定义停止信号。它定义在容器的 `lifecycle.stopSignal` 字段中，并且要求 Pod 的 `spec.os.name` 字段存在。如果未指定，容器会回落到镜像定义的停止信号（如果存在），或容器运行时的默认值（Linux 上通常是 SIGTERM）。

这项工作属于 [KEP-4960: Container Stop Signals](https://kep.k8s.io/4960)，由 SIG Node 主导。

### 一大批 DRA 增强！

Kubernetes v1.33 继续发展 Dynamic Resource Allocation（DRA），带来面向当今复杂基础设施的特性。DRA 是一套用于在 Pod 内部、Pod 与容器之间请求与共享资源的 API。这些资源通常是 GPU、FPGA 和网络适配器之类的设备。

以下是 v1.33 引入的全部 Alpha 阶段 DRA 特性门控：

- 与节点污点类似，启用 `DRADeviceTaints` 特性门控后，设备支持污点与容忍。管理员或控制面组件可以给设备打污点来限制其使用。依赖这些设备的 Pod 在污点存在期间可以被暂停调度，和/或使用被污染设备的 Pod 可以被驱逐。
- 启用 `DRAPrioritizedList` 特性门控后，DeviceRequest 获得一个名为 `firstAvailable` 的新字段。这个字段是一个有序列表，允许用户声明一个请求可以按不同方式被满足，包括在某些特定硬件不可用时干脆不分配任何设备。
- 启用 `DRAAdminAccess` 特性门控后，只有在带有 `resource.k8s.io/admin-access: "true"` 标签的命名空间中、被授权创建 ResourceClaim 或 ResourceClaimTemplate 对象的用户，才能使用 `adminAccess` 字段。这确保非管理员用户无法滥用 `adminAccess` 功能。
- 从 v1.31 起就已经可以消费设备分区，但厂商必须预先切分设备并据此上报。在 v1.33 中启用 `DRAPartitionableDevices` 特性门控后，设备厂商可以上报多个分区，包括相互重叠的分区。Kubernetes 调度器会根据工作负载的请求选择分区，并防止同时分配相互冲突的分区。这项特性让厂商能够在分配时动态创建分区。分配与动态切分都是自动的，对用户透明，从而提升资源利用率。

除非你同时启用 `DynamicResourceAllocation` 特性门控，否则这些特性门控不会生效。

这项工作属于 [KEP-5055: DRA: device taints and tolerations](https://kep.k8s.io/5055)、[KEP-4816: DRA: Prioritized Alternatives in Device Requests](https://kep.k8s.io/4816)、[KEP-5018: DRA: AdminAccess for ResourceClaims and ResourceClaimTemplates](https://kep.k8s.io/5018) 与 [KEP-4815: DRA: Add support for partitionable devices](https://kep.k8s.io/4815)，由 SIG Node、SIG Scheduling 与 SIG Auth 主导。

### 针对 `IfNotPresent` 与 `Never` 的镜像拉取认证加固

这项特性让用户可以确保：无论镜像是否已经存在于节点上，kubelet 都会在每一组新凭据出现时执行一次镜像拉取认证检查。

这项工作属于 [KEP-2535: Ensure secret pulled images](https://kep.k8s.io/2535)，由 SIG Auth 主导。

### 通过 downward API 获取节点拓扑标签

这项特性让节点拓扑标签可以通过 downward API 暴露。在 Kubernetes v1.33 之前，一种变通做法是用 init container 去查询 Kubernetes API 获取所在节点信息；这个 Alpha 特性简化了工作负载访问节点拓扑信息的方式。

这项工作属于 [KEP-4742: Expose Node labels via downward API](https://kep.k8s.io/4742)，由 SIG Node 主导。

### 用 generation 与 observed generation 改善 Pod 状态

在这次变更之前，`metadata.generation` 字段在 Pod 上并未被使用。这项特性除扩展支持 `metadata.generation` 之外，还引入 `status.observedGeneration`，以提供更清晰的 Pod 状态。

这项工作属于 [KEP-5067: Pod Generation](https://kep.k8s.io/5067)，由 SIG Node 主导。

### kubelet CPU Manager 支持分离式三级缓存架构

此前 kubelet 的 CPU Manager 不了解分离式 L3 缓存架构（也称 Last Level Cache，LLC），可能在分配 CPU 时没有考虑 L3 缓存被切分的事实，从而引发邻居干扰（noisy neighbor）问题。这个 Alpha 特性改进了 CPU Manager，使其能更好地分配 CPU 核以获得更好的性能。

这项工作属于 [KEP-5109: Split L3 Cache Topology Awareness in CPU Manager](https://kep.k8s.io/5109)，由 SIG Node 主导。

### PSI（Pressure Stall Information）指标助力调度改进

这项特性在 Linux 节点上支持基于 cgroupv2 提供 PSI 统计与指标。它可以检测资源短缺，并为节点在 Pod 调度上提供更细粒度的控制。

这项工作属于 [KEP-4205: Support PSI based on cgroupv2](https://kep.k8s.io/4205)，由 SIG Node 主导。

### kubelet 无 secret 拉取镜像

kubelet 的磁盘凭据提供者现在支持可选的 Kubernetes ServiceAccount（SA）token 获取。它通过让云厂商更好地对接兼容 OIDC 的身份方案，简化了镜像仓库的认证。

这项工作属于 [KEP-4412: Projected service account tokens for Kubelet image credential providers](https://kep.k8s.io/4412)，由 SIG Auth 主导。

## v1.33 的晋级、弃用与移除

### 晋级 Stable

这里列出所有已晋级 Stable（也称*正式可用*）的特性。包括新特性与 Alpha 到 Beta 晋级在内的完整更新列表，请参见发布说明。

本次发布共有 18 项增强晋级 Stable：

- [Take taints/tolerations into consideration when calculating PodTopologySpread skew](https://github.com/kubernetes/enhancements/issues/3094)
- [Introduce `MatchLabelKeys` to Pod Affinity and Pod Anti Affinity](https://github.com/kubernetes/enhancements/issues/3633)
- [Bound service account token improvements](https://github.com/kubernetes/enhancements/issues/4193)
- [Generic data populators](https://github.com/kubernetes/enhancements/issues/1495)
- [Multiple Service CIDRs](https://github.com/kubernetes/enhancements/issues/1880)
- [Topology Aware Routing](https://github.com/kubernetes/enhancements/issues/2433)
- [Portworx file in-tree to CSI driver migration](https://github.com/kubernetes/enhancements/issues/2589)
- [Always Honor PersistentVolume Reclaim Policy](https://github.com/kubernetes/enhancements/issues/2644)
- [nftables kube-proxy backend](https://github.com/kubernetes/enhancements/issues/3866)
- [Deprecate status.nodeInfo.kubeProxyVersion field](https://github.com/kubernetes/enhancements/issues/4004)
- [Add subresource support to kubectl](https://github.com/kubernetes/enhancements/issues/2590)
- [Backoff Limit Per Index For Indexed Jobs](https://github.com/kubernetes/enhancements/issues/3850)
- [Job success/completion policy](https://github.com/kubernetes/enhancements/issues/3998)
- [Sidecar Containers](https://github.com/kubernetes/enhancements/issues/753)
- [CRD Validation Ratcheting](https://github.com/kubernetes/enhancements/issues/4008)
- [node: cpumanager: add options to reject non SMT-aligned workload](https://github.com/kubernetes/enhancements/issues/2625)
- [Traffic Distribution for Services](https://github.com/kubernetes/enhancements/issues/4444)
- [Recursive Read-only (RRO) mounts](https://github.com/kubernetes/enhancements/issues/3857)

### 弃用与移除

随着 Kubernetes 的发展与成熟，特性可能被弃用、移除，或被更好的方案取代，以改善项目的整体健康度。关于这一流程的更多细节，请参见 Kubernetes 的[弃用与移除策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)。其中许多弃用与移除已在[弃用与移除博文](https://kubernetes.io/blog/2025/03/26/kubernetes-v1-33-upcoming-changes/)中预告。

#### 稳定 API Endpoints 的弃用

[EndpointSlices](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/) API 自 v1.21 起就是稳定的，它实际上取代了最初的 Endpoints API。虽然最初的 Endpoints API 简单直接，但当网络 endpoint 数量很大时，它在伸缩上存在一些问题。EndpointSlice API 引入了双栈网络等新特性，使得最初的 Endpoints API 已具备被弃用的条件。

这次弃用只影响那些直接从工作负载或脚本中使用 Endpoints API 的用户；这些用户应改用 EndpointSlices。之后会有一篇专门的博文，详细说明这次弃用的影响与迁移方案。

更多内容参见 [KEP-4974: Deprecate v1.Endpoints](https://kep.k8s.io/4974)。

#### 移除节点状态中的 kube-proxy 版本信息

继 v1.31 中弃用之后（详见 v1.31 [发布公告](https://kubernetes.io/blog/2024/07/19/kubernetes-1-31-upcoming-changes/#deprecation-of-status-nodeinfo-kubeproxyversion-field-for-nodes-kep-4004-https-github-com-kubernetes-enhancements-issues-4004)），Node 的 `.status.nodeInfo.kubeProxyVersion` 字段在 v1.33 中被移除。

这个字段由 kubelet 设置，但其值并不总是准确。由于它自 v1.31 起就已默认禁用，在 v1.33 中被彻底移除。

更多内容参见 [KEP-4004: Deprecate status.nodeInfo.kubeProxyVersion field](https://kep.k8s.io/4004)。

#### 移除 in-tree gitRepo 卷驱动

gitRepo 卷类型自 v1.11 起就被弃用，距今已近 7 年。自弃用以来，一直存在安全顾虑，包括 gitRepo 卷类型可以被利用来在节点上以 root 身份执行远程代码。在 v1.33 中，in-tree 驱动代码被移除。

存在 git-sync 与 initContainers 等替代方案。Kubernetes API 中的 `gitVolumes` 并未被移除，因此带 `gitRepo` 卷的 Pod 仍会被 kube-apiserver 接纳；但把特性门控 `GitRepoVolumeDriver` 设为 false 的 kubelet 不会运行它们，并会向用户返回相应错误。这允许用户选择在 3 个版本内重新启用该驱动，以便有足够时间修复工作负载。

kubelet 中的特性门控与 in-tree 插件代码计划在 v1.39 发布中移除。

更多内容参见 [KEP-5040: Remove gitRepo volume driver](https://kep.k8s.io/5040)。

![gitRepo 从 v1.11 弃用到 v1.33 移除 in-tree 代码，中间留了 22 个版本；特性门控本身要等到 v1.39 才删。](/images/posts/kubernetes/629-kubernetes-v1-33-release/02-gitrepo-timeline.svg)

#### 移除 Windows Pod 的 host network 支持

Windows Pod 网络曾致力于与 Linux 达成特性对等，并通过允许容器使用节点的网络命名空间来提升集群密度。最初的实现在 v1.26 作为 Alpha 落地，但由于遇到了意外的 containerd 行为、且已有替代方案可用，Kubernetes 项目决定撤回相关的 KEP。相关支持在 v1.33 中被完全移除。

请注意，这不影响 [HostProcess 容器](https://kubernetes.io/docs/tasks/configure-pod-container/create-hostprocess-pod/)，后者同时提供 host network 与主机级访问能力。v1.33 撤回的这个 KEP 只涉及提供 host network，由于 Windows 网络逻辑上的技术限制，它从未稳定过。

更多内容参见 [KEP-3503: Host network support for Windows pods](https://kep.k8s.io/3503)。

## 发布说明

完整的 Kubernetes v1.33 发布细节，请查看我们的[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.33.md)。

## 可用性

Kubernetes v1.33 可以从 [GitHub](https://github.com/kubernetes/kubernetes/releases/tag/v1.33.0) 或 [Kubernetes 下载页面](https://kubernetes.io/releases/download/)获取。

要开始使用 Kubernetes，请查看这些[交互式教程](https://kubernetes.io/docs/tutorials/)，或用 [minikube](https://minikube.sigs.k8s.io/)运行本地 Kubernetes 集群。你也可以用 [kubeadm](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/create-cluster-kubeadm/)轻松安装 v1.33。

## 发布团队

Kubernetes 的成就离不开社区的支持、投入与辛勤工作。发布团队由专注的社区志愿者组成，他们协力构建了构成你所依赖的 Kubernetes 发布的众多组件。这需要来自社区各个角落的人贡献专业技能，从代码本身到文档与项目管理。

我们要感谢整个[发布团队](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.33/release-team.md)为向社区交付 Kubernetes v1.33 所付出的时间与努力。发布团队的成员既有首次担任 shadow 的新人，也有历经数个发布周期锤炼、再度回归的团队负责人。本次发布周期采用了新的团队结构，把 Release Notes 与 Docs 两个子团队合并为统一的 Docs 子团队。感谢新 Docs 团队在整理相关信息与资源上的细致工作，Release Notes 与 Docs 的跟踪都实现了平稳而成功的过渡。最后，特别感谢我们的发布负责人 Nina Polshakova，感谢她在这个成功的发布周期中给予的支持、她的倡导、她为确保每个人都能有效贡献所做的努力，以及她为改进发布流程所提出的挑战。

## 项目速度

CNCF 的 K8s [DevStats](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&var-period=m&var-repogroup_name=All) 项目汇总了若干关于 Kubernetes 及各子项目活跃度的有趣数据点。它涵盖从个人贡献到参与公司数量的方方面面，展示了投入这个生态演进的努力的深度与广度。

在 v1.33 发布周期内（从 2025 年 1 月 13 日到 4 月 23 日，共 15 周），Kubernetes 收到了来自多达 121 家公司和 570 位个人的贡献（截至撰写时，距发布日期还有几周）。在更广的云原生生态中，这个数字上升到 435 家公司、共 2400 位贡献者。你可以在[这个仪表盘](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&var-period=d28&var-repogroup_name=All&var-repo_name=kubernetes%2Fkubernetes&from=1736755200000&to=1745477999000)找到数据来源。与[上一个版本 v1.32 的活跃度数据](https://kubernetes.io/blog/2024/12/11/kubernetes-v1-32-release/#project-velocity)相比，我们看到的公司与个人贡献水平相近，说明社区兴趣与参与度依然强劲。

注意，「贡献」的计数口径包括：提交 commit、代码评审、评论、创建 issue 或 PR、评审 PR（含博客与文档），以及对 issue 和 PR 的评论。如果你有兴趣贡献，请访问贡献者网站的[入门指南](https://www.kubernetes.dev/docs/guide/#getting-started)。

查看 [DevStats](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&var-period=m&var-repogroup_name=All)，了解更多关于 Kubernetes 项目与社区整体活跃度的信息。

## 活动更新

探索即将到来的 Kubernetes 与云原生活动，包括 KubeCon + CloudNativeCon、KCD 以及其他全球知名会议。保持关注，加入 Kubernetes 社区！

**2025 年 5 月**

- [**KCD - Kubernetes Community Days: Costa Rica**](https://community.cncf.io/events/details/cncf-kcd-costa-rica-presents-kcd-costa-rica-2025/)：2025 年 5 月 3 日 | 哥斯达黎加，埃雷迪亚
- [**KCD - Kubernetes Community Days: Helsinki**](https://community.cncf.io/events/details/cncf-kcd-helsinki-presents-kcd-helsinki-2025/)：2025 年 5 月 6 日 | 芬兰，赫尔辛基
- [**KCD - Kubernetes Community Days: Texas Austin**](https://community.cncf.io/events/details/cncf-kcd-texas-presents-kcd-texas-austin-2025/)：2025 年 5 月 15 日 | 美国，奥斯汀
- [**KCD - Kubernetes Community Days: Seoul**](https://community.cncf.io/events/details/cncf-kcd-south-korea-presents-kcd-seoul-2025/)：2025 年 5 月 22 日 | 韩国，首尔
- [**KCD - Kubernetes Community Days: Istanbul, Turkey**](https://community.cncf.io/events/details/cncf-kcd-istanbul-presents-kcd-istanbul-2025/)：2025 年 5 月 23 日 | 土耳其，伊斯坦布尔
- [**KCD - Kubernetes Community Days: San Francisco Bay Area**](https://community.cncf.io/events/details/cncf-kcd-sf-bay-area-presents-kcd-san-francisco-bay-area/)：2025 年 5 月 28 日 | 美国，旧金山

**2025 年 6 月**

- [**KCD - Kubernetes Community Days: New York**](https://community.cncf.io/events/details/cncf-kcd-new-york-presents-kcd-new-york-2025/)：2025 年 6 月 4 日 | 美国，纽约
- [**KCD - Kubernetes Community Days: Czech & Slovak**](https://community.cncf.io/events/details/cncf-kcd-czech-slovak-presents-kcd-czech-amp-slovak-bratislava-2025/)：2025 年 6 月 5 日 | 斯洛伐克，布拉迪斯拉发
- [**KCD - Kubernetes Community Days: Bengaluru**](https://community.cncf.io/events/details/cncf-kcd-bengaluru-presents-kubernetes-community-days-bengaluru-2025-in-person/)：2025 年 6 月 6 日 | 印度，班加罗尔
- [**KubeCon + CloudNativeCon China 2025**](https://events.linuxfoundation.org/kubecon-cloudnativecon-china/)：2025 年 6 月 10-11 日 | 香港
- [**KCD - Kubernetes Community Days: Antigua Guatemala**](https://community.cncf.io/events/details/cncf-kcd-guatemala-presents-kcd-antigua-guatemala-2025/)：2025 年 6 月 14 日 | 危地马拉，安提瓜
- [**KubeCon + CloudNativeCon Japan 2025**](https://events.linuxfoundation.org/kubecon-cloudnativecon-japan)：2025 年 6 月 16-17 日 | 日本，东京
- [**KCD - Kubernetes Community Days: Nigeria, Africa**](https://www.cncf.io/kcds/)：2025 年 6 月 19 日 | 非洲，尼日利亚

**2025 年 7 月**

- [**KCD - Kubernetes Community Days: Utrecht**](https://community.cncf.io/events/details/cncf-kcd-netherlands-presents-kcd-utrecht-2025/)：2025 年 7 月 4 日 | 荷兰，乌得勒支
- [**KCD - Kubernetes Community Days: Taipei**](https://community.cncf.io/events/details/cncf-kcd-taiwan-presents-kcd-taipei-2025/)：2025 年 7 月 5 日 | 中国台湾，台北
- [**KCD - Kubernetes Community Days: Lima, Peru**](https://community.cncf.io/events/details/cncf-kcd-lima-peru-presents-kcd-lima-peru-2025/)：2025 年 7 月 19 日 | 秘鲁，利马

**2025 年 8 月**

- [**KubeCon + CloudNativeCon India 2025**](https://events.linuxfoundation.org/kubecon-cloudnativecon-india-2025/)：2025 年 8 月 6-7 日 | 印度，海得拉巴
- [**KCD - Kubernetes Community Days: Colombia**](https://community.cncf.io/events/details/cncf-kcd-colombia-presents-kcd-colombia-2025/)：2025 年 8 月 29 日 | 哥伦比亚，波哥大

最新的 KCD 详情请见[这里](https://www.cncf.io/kcds/)。

## 即将举行的发布网络研讨会

欢迎参加 Kubernetes v1.33 发布团队的线上研讨会，时间是 **2025 年 5 月 16 日（周五）16:00（UTC）**，了解本次发布的亮点，以及为升级做规划所需的弃用与移除信息。更多信息与报名，请访问 CNCF Online Programs 网站上的[活动页面](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cncf-live-webinar-kubernetes-133-release/)。

## 参与进来

参与 Kubernetes 最简单的方式，是加入与你兴趣相符的[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）。有什么想向 Kubernetes 社区广播的？可以在每周的[社区会议](https://github.com/kubernetes/community/tree/master/communication)以及下面的渠道发出你的声音。感谢你持续不断的反馈与支持。

- 在 Bluesky 关注 [@kubernetes.io](https://bsky.app/profile/kubernetes.io) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 参与社区讨论
- 在 [Slack](http://slack.k8s.io/) 加入社区
- 在 [Server Fault](https://serverfault.com/questions/tagged/kubernetes) 或 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 提问（或回答问题）
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)
- 在[博客](https://kubernetes.io/blog/)上了解更多 Kubernetes 动态
- 进一步了解 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)

---

## 总结

- **本次真正需要动手的只有三件事**：把直接读写 Endpoints 的脚本迁到 EndpointSlices（v1.33 起会收到警告）；检查是否有工作负载在用 `gitRepo` 卷（in-tree 驱动已移除，可用 git-sync 或 initContainer 替代）；检查是否有依赖 `.status.nodeInfo.kubeProxyVersion` 的监控或报表（字段已删除）。
- **sidecar 从「约定」变成「契约」**：v1.29 引入、v1.33 GA 之后，`restartPolicy: Always` 的 init container 有了明确的启动、探针、OOM 与退出语义，第三方工具可以据此做正确假设。
- **原地资源调整是纵向伸缩的分水岭**：`spec` 里的资源从不可变变为可更新，StatefulSet 类工作负载的扩容可以不再触发重启，但要留意 Beta 阶段仍受特性门控控制。
- **网络侧的默认值没有变**：`nftables` 后端 GA 了，但 Linux 节点上 `iptables` 仍是默认；想切换需要主动遵循迁移指南，别以为升级即生效。
- **Alpha 特性不要用于生产**：DRA 的一批新门控（设备污点、可分区设备、`firstAvailable`）都必须先启用 `DynamicResourceAllocation` 才有效，且随时可能变更。
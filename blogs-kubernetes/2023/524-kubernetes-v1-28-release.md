# Kubernetes v1.28：Planternetes

> 原文标题：Kubernetes v1.28: Planternetes
> 原文链接：https://kubernetes.io/blog/2023/08/15/kubernetes-v1-28-release/
> 发布日期：2023-08-15
> 原文作者：Kubernetes v1.28 Release Team

---

## 核心要点

- v1.28 是 2023 年第二个版本，共含 **45 项增强**：**19 项**进入 Alpha、**14 项**晋级 Beta、**12 项**晋级 Stable。
- 最具长期影响的变化是**版本偏差（skew）从 n-2 放宽到 n-3**：最旧受支持 minor 版本的 kubelet / kube-proxy 可与最新受支持版本的 control plane 组件共存，节点一年只需升一次。
- **非优雅节点关机恢复（Non-Graceful Node Shutdown）晋级 GA**，`NodeOutOfServiceVolumeDetach` 在 `kube-controller-manager` 上锁定为 true，无法关闭。
- CRD 校验规则（CEL）与 ValidatingAdmissionPolicy 双双进入 **Beta**，admission webhook 的 `matchConditions` 转为默认启用——「不用写 webhook 就能做校验」这条路线基本成型。
- Linux **swap 支持进入 Beta**（默认仍关闭），sidecar 容器（init container 的 `restartPolicy: Always`）与混版本代理（mixed version proxy）都是 **Alpha**。
- 发布周期跑满 **14 周**（5 月 15 日 – 8 月 15 日），收到 **911 家公司、1440 位个人**的贡献；移除项只有 CSI Migration for GCE PD 一项。

## 导读

版本发布公告的读法有两种：一种是当 changelog 的摘要，另一种是当「这一版把哪条路线定型了」的信号。v1.28 属于后者。它的 45 项增强里没有惊心动魄的新范式，但有两个方向被明确推进：一是**运维负担**——节点版本偏差放宽到 n-3、非优雅关机恢复 GA、Job 的 Pod 替换策略与按 index 的重试退避，都是为了让「节点宕了、负载要活下来」这件事更省心；二是**不写 webhook 的准入校验**——CEL 校验规则、ValidatingAdmissionPolicy、webhook matchConditions 三者合起来，把大量原本需要运行外部服务的场景搬回了 apiserver 进程内。此外还有两件值得提前关注的事：swap 进入 Beta，以及 sidecar 容器拿到了明确的 API 语义。

---

宣布 Kubernetes v1.28 Planternetes 发布，这是 2023 年的第二个版本！

本次发布包含 45 项增强。其中 19 项进入 Alpha，14 项晋级 Beta，12 项晋级 Stable。

## 发布主题与 Logo

**Kubernetes v1.28：*Planternetes***

Kubernetes v1.28 的主题是 *Planternetes*（Planet + Plant，行星与植物）。

每一次 Kubernetes 发布，都是社区里数千人努力工作的结晶。这次发布背后的人来自各种各样的背景：有行业老兵、有为人父母者，也有学生和刚进入开源的新人。我们把各自独特的经验合在一起，做出了一件具有全球影响力的集体作品。

就像一座花园，我们的发布有着不断变化的成长、挑战与机会。这个主题致敬那份细致的照料、用心与付出——正是它们把发布带到了今天的位置。和谐共生，我们才能一起长得更好。

# 新特性（主要主题）

## control plane 与 node 版本间受支持偏差的变化

Kubernetes v1.28 把核心 node 组件与 control plane 组件之间受支持的偏差扩大了一个 minor 版本，从 *n-2* 变为 *n-3*，使得最旧受支持 minor 版本的 node 组件（kubelet 与 kube-proxy）可以与最新受支持 minor 版本的 control plane 组件（kube-apiserver、kube-scheduler、kube-controller-manager、cloud-controller-manager）配合工作。

一些集群运维者会避免节点维护，特别是避免改变节点行为，因为节点是工作负载实际运行的地方。对 kubelet 来说，minor 版本升级的受支持流程包含 drain 该节点，因而会中断此前在该节点上运行的任何 Pod。对于工作负载运行时间极长、且希望 Pod 尽可能不中断的 Kubernetes 最终用户来说，减少节点维护带来的时间损失是一种收益。

下图对比放宽前后能配对的版本组合：

![偏差从 n-2 放宽到 n-3 后，控制面可以比最旧的 kubelet 领先三个 minor 版本，年度升级路径从「节点升两次」变成「节点升一次」。](/images/posts/kubernetes/524-kubernetes-v1-28-release/01-version-skew.svg)

Kubernetes 每年一次的受支持周期已经让年度升级成为可能。用户可以升级到最新的补丁版本以获取安全修复，并且一年做 3 次连续的 minor 版本升级，从而「追上」最新的受支持 minor 版本。

以前，为了保持在受支持的偏差范围内，计划做年度升级的集群运维者需要把节点升级两次（可能只相隔几个小时）。现在，有了 Kubernetes v1.28，你可以选择在每个自然年里只对节点做一次 minor 版本升级，同时仍然处在上游支持范围内。

如果你希望紧跟最新版本、更频繁地升级集群，那也完全没问题，依然被完全支持。

> 💡 **译注**：为什么要把 skew 从 n-2 放宽到 n-3？因为升级的**代价不对称**：control plane 升级通常只是滚动重启几个组件，而 node 升级意味着 drain、驱逐 Pod、等待 stateful 负载重新挂卷。放宽一个 minor 版本后，「每年升一次节点」就够用了——这直接降低了长期运行负载的维护窗口次数，而不是让升级变快。注意这只是**上游支持矩阵**的变化，你的 CNI / CSI / 设备插件是否也支持 n-3，得自己核对。

## 正式可用：非优雅节点关机的恢复

如果节点意外关机，或陷入不可恢复状态（可能是硬件故障或操作系统无响应），Kubernetes 允许你事后做清理，并让有状态工作负载在另一个节点上重启。在 Kubernetes v1.28 中，这已经是一个稳定特性。

它让有状态工作负载在原节点关机、或处于不可恢复状态（例如硬件故障、系统损坏）之后，能成功故障转移到另一个节点。

早于 v1.20 的 Kubernetes 版本在 Linux 上缺少对节点关机的处理，kubelet 随后集成了 systemd 并实现了优雅节点关机（Beta，默认启用）。然而，即便是**有意**的关机也可能处理不好，原因可能是：

- 节点运行 Windows
- 节点运行 Linux，但用了不同的 `init`（不是 `systemd`）
- 关机没有触发 system inhibitor locks 机制
- 因为节点级配置错误（例如没有给 `shutdownGracePeriod` 与 `shutdownGracePeriodCriticalPods` 设置合适的值）

当节点关机或故障，且该关机没有被 kubelet 检测到时，属于某个 StatefulSet 的 Pod 会一直卡在关机节点上的 terminating 状态。如果停掉的节点重启了，该节点上的 kubelet 可以清理（`DELETE`）那些 API 仍认为绑定到该节点的 Pod。但如果节点一直停着——或者重启后 kubelet 起不来——Kubernetes 可能就无法创建替代的 Pod。当关机节点上的 kubelet 不可用来删除旧 Pod 时，关联的 StatefulSet 也无法创建新 Pod（新 Pod 会有相同的名字）。

存储上也有问题。如果 Pod 使用了卷，现有的 VolumeAttachment 不会从原节点（此时已关机）解绑，于是这些 Pod 使用的 PersistentVolume 无法挂到另一台健康的节点上。结果是，运行在受影响 StatefulSet 上的应用可能无法正常工作。如果原来那台关机的节点确实起来了，它的 kubelet 会删掉那些 Pod，新 Pod 也就能在另一台运行中的节点上创建。如果原节点起不来（在[不可变基础设施](https://glossary.cncf.io/immutable-infrastructure/)设计里很常见），那些 Pod 就会永远卡在关机节点上的 `Terminating` 状态。

关于非优雅节点关机后如何触发清理，详见[非优雅节点关机](https://kubernetes.io/docs/concepts/cluster-administration/node-shutdown/#non-graceful-node-shutdown)。

## CustomResourceDefinition 校验规则的改进

[Common Expression Language (CEL)](https://github.com/google/cel-go) 可用于校验[自定义资源](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/)。其主要目标是让过去可能需要你——作为 CustomResourceDefinition (CRD) 作者——设计和实现 webhook 的绝大多数校验场景，不再需要 webhook。取而代之的是，作为一个 Beta 特性，你可以把*校验表达式*直接加到 CRD 的 schema 里。

CRD 需要直接支持非平凡的校验。虽然 admission webhook 确实支持 CRD 校验，但它们会显著增加 CRD 的开发与运维复杂度。

在 1.28 中，新增了两个可选字段 `reason` 与 `fieldPath`，让用户在校验失败时可以指定失败原因与字段路径。

更多信息请阅读 CRD 文档中的[校验规则](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/#validation-rules)。

## ValidatingAdmissionPolicies 晋级 Beta

用于准入控制的 Common Expression Language 提供了对发往 Kubernetes API server 的请求做**可定制、进程内**校验的能力，可作为 validating admission webhook 的替代方案。

它建立在 1.25 中晋级 Beta 的 CRD Validation Rules 特性的能力之上，但重心放在 validating admission control 的**策略执行**能力上。

这会降低执行可定制策略的基础设施门槛，同时提供一些原语，帮助社区建立并遵循 K8s 及其扩展的最佳实践。

要使用 [ValidatingAdmissionPolicies](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/)，你需要在集群的 control plane 中同时启用 `admissionregistration.k8s.io/v1beta1` API 组和 `ValidatingAdmissionPolicy` 特性门控。

> 💡 **译注**：为什么「进程内校验」值得单独一节？validating webhook 是一次**远程 HTTP 调用**：apiserver 要为每次请求（包括每次 Pod 创建）连你的服务，你的服务必须高可用、低延迟，出了故障还得靠 `failurePolicy` 决定是放行还是拒绝。CEL 校验规则跑在 apiserver 进程里、无网络跳转、失败即拒绝，运维面小得多。代价是表达能力受限：CEL 只能看请求对象本身，做不了外部查询——需要查数据库的校验仍然只能靠 webhook。

## admission webhook 的匹配条件

Kubernetes v1.27 允许你为 admission webhook 指定*匹配条件*（match conditions），从而收窄 Kubernetes 在准入时发起远程 HTTP 调用的范围。ValidatingWebhookConfiguration 与 MutatingWebhookConfiguration 的 `matchCondition` 字段是一个 CEL 表达式，必须求值为 true，准入请求才会被发送给该 webhook。

在 Kubernetes v1.28 中，该字段转入 Beta，并且默认启用。

了解更多，请参阅 Kubernetes 文档中的 [`matchConditions`](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/#matching-requests-matchconditions)。

## Linux 上启用 swap 的 Beta 支持

这为节点以受控、可预测的方式增加了 swap 支持，使 Kubernetes 用户可以做测试、提供数据，从而继续在 swap 之上构建集群能力。

swap 有两类不同的使用者（可能有重叠）：

- 节点管理员：他们可能希望有 swap 来做节点级性能调优、提升稳定性、减少 noisy neighbor 问题。
- 应用开发者：他们写的应用使用 swap 内存会获益。

## 混版本代理（Alpha）

当一个集群里有多个不同版本的 API server 时（例如升级/降级期间，或 runtime-config 变更触发滚动时），并不是每个 apiserver 都能在任意版本上提供任意资源。

对 Kubernetes v1.28，你可以在 API server 的聚合层中启用*混版本代理*（mixed version proxy）。混版本代理会找出那些本地 API server 不认识、但 control plane 内另一个 API server 能支持的请求。找到合适的对端之后，聚合层就把请求代理到兼容的 API server——从客户端角度看是完全透明的。

当集群执行升级或降级时，control plane 内的 API server 会在一段时间内处于不同版本；此时不同的 API server 子集能提供不同的内建资源（不同的 group、version、resource 都有可能）。这个新的 Alpha 机制让你能把这种偏差对客户端隐藏起来。

## control plane 组件的源码重组

Kubernetes 贡献者已开始重组 kube-apiserver 的代码，基于一个新的 staging 仓库来构建，该仓库使用 [k/apiserver](https://github.com/kubernetes/apiserver)，但包含一个更大、经过精心挑选的 kube-apiserver 功能子集，使其可复用。

这是一次渐进式的重组；最终会有一个新的 git 仓库，承载从 Kubernetes API server 中抽象出来的通用功能。

## 支持向容器注入 CDI 设备（Alpha）

CDI 提供了一种标准化方式，把复杂设备注入容器（即那些逻辑上需要注入不止一个 `/dev` 节点才能工作的设备）。这个新特性让插件开发者可以利用 1.27 中加到 CRI 里的 `CDIDevices` 字段，把 CDI 设备直接传给启用了 CDI 的运行时（近期的 containerd 和 crio-o 都属于此类）。

> 💡 **译注**：什么叫「一个 `/dev` 节点不够」？GPU 是典型例子：除了 `/dev/nvidia0`，容器还需要 `/dev/nvidiactl`、`/dev/nvidia-uvm` 以及驱动库。CDI 用一份 JSON 规格（vendor/class/device）把这组依赖描述出来，运行时按规格一次性注入，避免每个编排层各自硬编码设备列表。

## API 层感知 sidecar 容器（Alpha）

Kubernetes 1.28 为 [init 容器](https://github.com/kubernetes/website/blob/main/content/en/docs/concepts/workloads/pods/init-containers.md)引入了 Alpha 的 `restartPolicy` 字段，并用它来标明某个 init 容器同时也是一个 *sidecar 容器*。

kubelet 会按定义顺序启动 `restartPolicy: Always` 的 init 容器，与其他 init 容器一起。kubelet 不会等这个 sidecar 容器结束再启动 Pod 的主容器，而只等该 sidecar init 容器**已启动**。

如果 startup probe 成功且 postStart 处理器已完成，kubelet 就认为该 sidecar 容器启动完成。这个状态由 `ContainerStatus` 类型的 `Started` 字段表示。如果你没有定义 startup probe，kubelet 会在 postStart 处理器完成后立即认为该容器启动完成。

对 init 容器而言，你可以省略 `restartPolicy` 字段，或把它设为 `Always`。省略该字段意味着你要的是一个真正的 init 容器：在应用启动前运行到结束。

sidecar 容器不会阻塞 Pod 完成：如果所有常规容器都已完成，该 Pod 中的 sidecar 容器会被终止。

一旦 sidecar 容器已启动（进程在跑、`postStart` 成功、任何已配置的 startup probe 通过），之后如果发生失败，即使 Pod 整体 `restartPolicy` 是 `Never` 或 `OnFailure`，该 sidecar 容器也会被重启。此外，sidecar 容器会在失败或正常退出时重启，*甚至在 Pod 终止过程中也会重启*。

了解更多，请阅读 [sidecar 容器的 API](https://kubernetes.io/docs/concepts/workloads/pods/init-containers/#api-for-sidecar-containers)。

## 自动、追溯式分配默认 StorageClass 晋级 Stable

如果你没有提供值，Kubernetes 会为 PersistentVolumeClaim (PVC) 自动设置 `storageClassName`。control plane 也会为任何没有定义 `storageClassName` 的既有 PVC 设置 StorageClass。Kubernetes 的早期版本也有这个行为；对 Kubernetes v1.28 来说，它是自动且始终生效的，该特性已晋级 Stable（正式可用）。

了解更多，请阅读 Kubernetes 文档中关于 [StorageClass](https://kubernetes.io/docs/concepts/storage/storage-classes/) 的内容。

## Job 的 Pod 替换策略（Alpha）

Kubernetes 1.28 为 Job API 增加了一个新字段，让你可以指定：是让 control plane 在旧 Pod 开始终止时立刻创建新 Pod（既有行为），还是等既有 Pod 完全终止后再创建（新的、可选行为）。

许多常见的机器学习框架，例如 Tensorflow 和 JAX，要求每个 index 有唯一的 Pod。在旧行为下，如果属于某个 `Indexed` Job 的 Pod 进入 terminating 状态（因为抢占、驱逐或其他外部因素），会创建一个替代 Pod，但它紧接着就会因为与尚未退出的旧 Pod 冲突而启动失败。

在资源紧张或预算紧张的集群里，替代 Pod 在旧 Pod 完全终止前就出现也会带来问题。这些资源可能很难获得，Pod 也许只有在既有 Pod 终止之后才找得到节点。如果启用了 cluster autoscaler，过早创建替代 Pod 还可能触发不必要的扩容。

了解更多，请阅读 Job 文档中的[延迟创建替代 Pod](https://kubernetes.io/docs/concepts/workloads/controllers/job/#delayed-creation-of-replacement-pods)。

## Job 重试退避上限，按 index 计（Alpha）

这扩展了 Job API，使其支持按 index 设置退避上限的 Indexed Job，并且即使其中一些 index 失败，Job 也能继续执行。

目前，Indexed Job 的所有 index 共享同一个退避上限。当 Job 达到这个共享上限时，Job 控制器会把整个 Job 标记为失败，并清理资源，包括那些尚未运行完成的 index。

结果是，既有实现没有覆盖真正[易并行](https://en.wikipedia.org/wiki/Embarrassingly_parallel)的工作负载场景：每个 index 与其他 index 完全独立。

例如，如果 Indexed Job 被用作一组长时集成测试的基础，那么每次测试运行只能发现一个测试失败。

更多信息请阅读 Kubernetes 文档中的[处理 Pod 与容器失败](https://kubernetes.io/docs/concepts/workloads/controllers/job/#handling-pod-and-container-failures)。

---

**更正**：特性「不依赖 cAdvisor 的 CRI 容器与 Pod 统计」已被移除，因为它没能赶上本次发布。原始的发布公告曾声称 Kubernetes 1.28 包含该新特性。

## Kubernetes v1.28 中的特性晋级与废弃

### 晋级 Stable

本次发布共有 12 项增强晋级 Stable：

- [`kubectl events`](https://github.com/kubernetes/enhancements/issues/1440)
- [追溯式默认 StorageClass 分配](https://github.com/kubernetes/enhancements/issues/3333)
- [非优雅节点关机](https://github.com/kubernetes/enhancements/issues/2268)
- [支持第三方设备监控插件](https://github.com/kubernetes/enhancements/issues/606)
- [用于获取自身用户属性的 Auth API](https://github.com/kubernetes/enhancements/issues/3325)
- [代理 Terminating Endpoints](https://github.com/kubernetes/enhancements/issues/1669)
- [扩展的 DNS 配置](https://github.com/kubernetes/enhancements/issues/2595)
- [清理 iptables 链归属](https://github.com/kubernetes/enhancements/issues/3178)
- [最小化 iptables-restore 输入体积](https://github.com/kubernetes/enhancements/issues/3453)
- [kubelet pod resources 端点晋级 GA](https://github.com/kubernetes/enhancements/issues/3743)
- [扩展 podresources API 以报告可分配资源](https://github.com/kubernetes/enhancements/issues/2403)
- [把 EndpointSlice Reconciler 移入 Staging](https://github.com/kubernetes/enhancements/issues/3685)

### 废弃与移除

移除：

- [移除针对 GCE PD 的 CSI Migration](https://github.com/kubernetes/enhancements/issues/1488)

废弃：

- [Ceph RBD in-tree 插件](https://github.com/kubernetes/kubernetes/pull/118303)
- [Ceph FS in-tree 插件](https://github.com/kubernetes/kubernetes/pull/118143)

## 发布说明

Kubernetes v1.28 发布的完整细节可在[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.28.md)中查阅。

## 可用性

Kubernetes v1.28 可在 [GitHub](https://github.com/kubernetes/kubernetes/releases/tag/v1.28.0) 下载。要开始使用 Kubernetes，你可以用 [minikube](https://minikube.sigs.k8s.io/docs/)、[kind](https://kind.sigs.k8s.io/) 等在本地运行 Kubernetes 集群。你也可以用 [kubeadm](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/create-cluster-kubeadm/) 轻松安装 v1.28。

## 发布团队

Kubernetes 的诞生离不开社区的支持、承诺与辛勤工作。每个发布团队都由乐于奉献的社区志愿者组成，他们一起构建了构成 Kubernetes 发布版的众多部件。这需要来自社区各个角落的人的专业技能——从代码本身到文档与项目管理。

我们想感谢整个发布团队，感谢他们为确保向社区交付一个扎实的 Kubernetes v1.28 发布而付出的时间与努力。

特别感谢我们的发布负责人 Grace Nguyen，她引导我们走过了一个顺利、成功的发布周期。

## 生态动态

- KubeCon + CloudNativeCon China 2023 将于 2023 年 9 月 26 – 28 日在中国上海举行！会议与注册的更多信息见[活动页面](https://www.lfasiallc.com/kubecon-cloudnativecon-open-source-summit-china/)。
- KubeCon + CloudNativeCon North America 2023 将于 2023 年 11 月 6 – 9 日在美国伊利诺伊州芝加哥举行！会议与注册的更多信息见[活动页面](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)。

## 项目速度

[CNCF K8s DevStats](https://k8s.devstats.cncf.io/d/12/dashboards?orgId=1&refresh=15m) 项目汇总了许多与 Kubernetes 及各子项目速度相关的有趣数据点。它涵盖从个人贡献到参与公司数量的各种信息，展示了为演进这个生态所投入努力的深度与广度。

在 v1.28 发布周期中（[历时 14 周](https://github.com/kubernetes/sig-release/tree/master/releases/release-1.28)，5 月 15 日至 8 月 15 日），我们收到了来自 [911 家公司](https://k8s.devstats.cncf.io/d/9/companies-table?orgId=1&var-period_name=v1.27.0%20-%20now&var-metric=contributions)和 [1440 位个人](https://k8s.devstats.cncf.io/d/66/developer-activity-counts-by-companies?orgId=1&var-period_name=v1.27.0%20-%20now&var-metric=contributions&var-repogroup_name=Kubernetes&var-repo_name=kubernetes%2Fkubernetes&var-country_name=All&var-companies=All)的贡献。

## 即将举行的发布网络研讨会

欢迎在 2023 年 9 月 6 日（星期三）太平洋夏令时上午 9 点，与 Kubernetes v1.28 发布团队成员一起了解本次发布的主要特性，以及废弃与移除项，帮助规划升级。更多信息与注册请访问 CNCF Online Programs 站点上的[活动页面](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cncf-live-webinar-kubernetes-128-release/)。

## 参与进来

参与 Kubernetes 最简单的方式，是加入与你兴趣相符的众多[特殊兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）之一。

有想向 Kubernetes 社区广播的内容？在每周的[社区会议](https://github.com/kubernetes/community/tree/master/communication)上，以及通过下面的渠道分享你的声音：

- 在 [Kubernetes Contributors 网站](https://www.kubernetes.dev/)了解更多关于为 Kubernetes 做贡献的信息。
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态。
- 在 [Discuss](https://discuss.kubernetes.io/) 上加入社区讨论。
- 在 [Slack](https://communityinviter.com/apps/kubernetes/community) 上加入社区。
- 在 [Server Fault](https://serverfault.com/questions/tagged/kubernetes) 上提问（或回答问题）。
- [分享](https://docs.google.com/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)你的 Kubernetes 故事。
- 在[博客](https://kubernetes.io/blog/)上阅读更多 Kubernetes 相关动态。
- 了解 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)的更多信息。

---

## 总结

- **先看 12 项 Stable**：`kubectl events`、追溯式默认 StorageClass、非优雅节点关机、Proxy Terminating Endpoints、扩展 DNS 配置、iptables 链归属与 `iptables-restore` 输入瘦身、podresources 端点与可分配资源上报、EndpointSlice Reconciler 移入 Staging。其中 iptables 相关的两项直接影响大规模集群的服务端点同步开销。
- **skew 放宽到 n-3 是本版最省事的改变**：年度升级路径从「节点升两次」变成「节点升一次」，但前提是你的 CNI / CSI / 设备插件也支持这个跨度——先查插件矩阵再订升级计划。
- **非优雅关机恢复的用法是一条 taint**：`node.kubernetes.io/out-of-service=nodeshutdown:NoExecute`。关键是**加之前必须确认节点确实已关机或断电**（不在重启过程中），恢复后要记得移除。
- **准入校验正在从「外部服务」迁回「apiserver 进程内」**：CRD 校验规则 + ValidatingAdmissionPolicy（Beta）+ webhook `matchConditions`（默认启用），三者组合可以消掉大量只为做字段校验而存在的 webhook 部署。
- **Alpha 里值得关注的三个方向**：sidecar 容器拿到 API 语义（影响 service mesh 与日志采集的启动顺序假设）、mixed version proxy（升级期间隐藏版本偏差）、Job 的按 index 退避上限（让易并行任务能暴露多个失败）。
- 一句话：v1.28 不是范式革命，而是把「节点会坏、升级很贵、webhook 运维很重」这三件日常麻烦各削掉一层。

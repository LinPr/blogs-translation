# KubeVirt v1.0 正式发布

> 原文标题：KubeVirt v1.0 has landed!
> 原文链接：https://www.cncf.io/blog/2023/07/11/kubevirt-v1-0-has-landed/
> 发布日期：2023-07-11
> 原文作者：KubeVirt Maintainers

---

## 核心要点

- KubeVirt 社区于 2023 年 7 月宣布 v1.0.0 发布：项目 2016 年底在 Red Hat 起步，2019-09 进入 CNCF Sandbox、2022-04 晋升 Incubating，如今已有 45 个活跃仓库，主仓库 `kubevirt/kubevirt` 累计 17k commits、1k forks。
- 发布节奏从每月一次改为每年 3 次，对齐 Kubernetes 发布模型，让每个版本的稳定性与兼容性有更长的验证窗口。
- SIG-scale 公开了覆盖 v0.59（2023-03）与 v1.0（2023-07）两个版本的性能与可扩展性基准，社区与用户可用同一套工具在自己的部署上复现。
- SIG-compute 交付内存超售的初步支持（KSM、FreePageReporting）、持久化 vTPM，以及藏在 feature gate 之后的 CPU 热插拔实现。
- SIG-network 的网卡 HotPlug / HotUnplug 以 Alpha 形式进入 v1.0；SIG-infra 推出 `instancetype.kubevirt.io` v1beta1，目标在 v1.1.0 升到 v1。
- 下一阶段重心是维持 API 稳定、改善新贡献者体验，并把目标对准 CNCF Graduated。

## 导读

Kubernetes 管容器，那虚拟机怎么办？KubeVirt 的答案是：把 VM 也变成一个 Pod。这个项目从 2016 年底 Red Hat 内部的一个问句起步，用六年时间走到 v1.0——一个承诺 API 稳定、按 Kubernetes 节奏发版的生产级 hypervisor。这篇文章由 maintainer 团队撰写，逐个 SIG 复盘了 v1.0 交付了什么，也交代了版本号里那个「1」对社区真正的约束：从今往后不能随意改 API 了。读完你能看清 KubeVirt 的定位、v1.0 的能力边界，以及它下一步要补的短板。

---

KubeVirt 社区自豪地宣布 [KubeVirt v1.0](https://github.com/kubevirt/kubevirt/releases/tag/v1.0.0) 正式发布！这个版本体现了社区多年来的成果与用户的采用程度，对所有参与其中的人都是一个重要的里程碑。

## 一段简史

KubeVirt 项目于 2016 年底在 Red Hat 内部启动，起点是一个问题：虚拟机（VM）能不能跑在容器里，并由 Kubernetes 来部署？

事实证明这不仅可行，而且很快就成为容器时代虚拟机未来方向上一个有前景的方案。

KubeVirt 于 2019 年 9 月以 Sandbox 项目身份加入 [CNCF](https://www.cncf.io/)，2022 年 4 月成为 Incubating 项目。从最初几个人鼓捣一个概念验证，KubeVirt 已经成长为 45 个活跃仓库，其中主仓库 [kubevirt/kubevirt](https://github.com/kubevirt/kubevirt) 有 17k 次提交和 1k 个 fork。

## 背景：KubeVirt 是什么？

对还不熟悉这个项目的人来说：KubeVirt 扩展了 Kubernetes API，新增 CRD，让 VM 能够以原生方式跑在 Kubernetes 里面。通过把 QEMU 与 libvirt 这一层受信任的虚拟化层容器化，KubeVirt 得以把 VM 当作 Kubernetes 里的任意一种资源来对待。这样一来，用户可以让虚拟化工作负载与容器工作负载并存，不仅用同样的方式管理它们，还能复用云原生用户已经熟悉的那些工具，比如 Tekton、Istio、ArgoCD 等等。随着项目演进，KubeVirt 已经成为一个以原生 Kubernetes API 形式运行、可用于生产的 hypervisor。

> 💡 **译注**：把 QEMU 与 libvirt「容器化」为什么能成立？因为 VMI（VirtualMachineInstance）最终会被 virt-controller 翻译成一个普通的 Pod，libvirtd 与 QEMU 进程就跑在这个 Pod 的容器里，通过挂载的 `/dev/kvm` 使用节点上的硬件虚拟化能力。于是调度、网络、存储、RBAC、可观测性全部沿用 Kubernetes 那一套，虚拟机不需要另建一套控制面——这才是「VM 与容器并存」的真正含义。

下图是这条链路的分层结构：控制面只做翻译，真正的虚拟化进程落在 Pod 里。

```
    Kubernetes API（新增 CRD）
    VirtualMachine / VirtualMachineInstance
    VirtualMachineInstanceMigration 等
    ──────────────────────────────────────────────────────
                               │  watch
                               ▼
    virt-controller（集群控制面）
      把 VMI 期望状态翻译成 virt-launcher Pod
    ──────────────────────────────────────────────────────
                               │  调度到节点
                               ▼
    virt-handler（每节点一个，DaemonSet）
      在节点上把 VMI 状态下发给 libvirt
    ──────────────────────────────────────────────────────
                               │
                               ▼
    virt-launcher Pod
    ┌────────────────────────────────────────────────────┐
    │ libvirtd       QEMU       /dev/kvm                 │
    │  └── 客户机 OS（Windows / Linux）                  │
    └────────────────────────────────────────────────────┘
```

## v1.0 对社区意味着什么？

v1.0 这个版本标志着社区在过去六年里从一个想法成长为生产可用的虚拟机管理方案所经历的巨大发展。v1.0 之后的下一阶段，是在继续发展项目的同时，把额外重心放在 API 维护上。这促使 KubeVirt 在项目的关键部分采纳 Kubernetes 的社区实践。

在发布这个版本之前，我们调整了发布节奏：从每月一次改为每年三次，遵循 Kubernetes 的发布模型。这让我们的开发者社区有更多时间确保稳定性与兼容性，让用户有更多时间从容规划升级，同时也让我们的版本与 Kubernetes 对齐，简化维护与支持。

「与 Kubernetes 对齐」这个主题在社区的其他部分同样能感受到：遵循它们的治理流程；引入 SIG 来拆分测试与评审职责，并设立 SIG release 仓库来处理与发布相关的一切；定期召开 [SIG 会议](https://calendar.google.com/calendar/u/0/embed?src=kubevirt@cncf.io)，如今除每周社区会议之外，还包括 SIG scale and performance 与 SIG storage。

> 💡 **译注**：从每月发版改成每年 3 次，看起来是「变慢了」，实质是把兼容性承诺做实。发布窗口从 1 个月拉长到 4 个月，每个版本承载的变更更集中，弃用与移除才有时间走完「标记弃用 → 观察 → 移除」的流程。v1.0 这个号码本身也是承诺：API 从此进入维护模式，用户升级时不用再担心 CRD 字段被改名。

## 这个版本包含什么？

这个版本体现了社区在过去许多个月里的成果与用户采用程度。完整的特性与缺陷修复清单见我们的[发布说明](https://github.com/kubevirt/kubevirt/releases/tag/v1.0.0)，此外我们也请了几个 SIG 的代表做总结。

### SIG-scale

KubeVirt 的 SIG-scale 推动社区的性能与可扩展性工作。v1.0 我们聚焦于分享过去 6 个月的性能结果。自 2022 年 12 月以来、覆盖最近两个版本——v0.59（2023 年 3 月）与 v1.0（2023 年 7 月）——的基准如下：

[v1.0 版本性能基准](https://github.com/kubevirt/kubevirt/blob/release-1.0/docs/release-v1-perf-scale-benchmarks.md#performance-benchmarks-for-v1-release)

[v1.0 版本可扩展性基准](https://github.com/kubevirt/kubevirt/blob/release-1.0/docs/release-v1-perf-scale-benchmarks.md#scalability-benchmarks-for-v1-release)

公布这些测量结果，让社区与最终用户能看到跨多个版本的性能与可扩展性变化。此外，这些结果有助于识别代码改动带来的影响，让社区成员可以诊断性能问题与回归。

最终用户可以使用与 SIG-scale 相同的工具与方法，来分析自己部署中的性能与可扩展性。由于性能与可扩展性很大程度上取决于部署栈本身，也应当用同样的策略为社区的测量结果进一步补充参照语境。

### SIG-storage

SIG-storage 专注于为 KubeVirt 的 VM 提供持久化存储，并在 VM 的整个生命周期中管理这些存储。这从制备并向 PVC 填充可引导镜像开始，还包含磁盘热插拔、快照、备份与恢复、灾难恢复，以及虚拟机导出等特性。

在 v1.0 中，SIG-storage 交付了以下特性：提供灵活的 VM 导出 API，支持持久化 SCSI reservation，支持从保留的快照制备 VM，并为额外的存储 provisioner 设定开箱即用的默认值。另一项重要工作是为 KubeVirt 的 DataVolume API 实现 Volume Populator 替代方案，以更好地利用平台能力。该 SIG 每两周开会一次，欢迎任何人加入我们讨论有趣的存储话题。

### SIG-compute

SIG-compute 聚焦 KubeVirt 的核心虚拟化功能，同时也涵盖那些不太适合归入其他 SIG 的特性。SIG-compute 的职责范围包括 VM 的生命周期、迁移，以及核心 API 的维护。

在 v1.0 中，SIG-compute 开发了内存超售（memory over-commit）相关特性，包括对 KSM 与 FreePageReporting 的初步支持。我们新增了对持久化 vTPM 的支持，这让在 Windows 安装里使用 BitLocker 容易得多。此外，现在有了 CPU 热插拔的初步实现（目前隐藏在一个 feature gate 之后）。

### SIG-network

SIG-network 致力于增强与维护 KubeVirt 中虚拟机网络连接与管理的各个方面。

在 v1.0 中，我们引入了 HotPlug 与 HotUnplug（Alpha），让用户可以在运行中的 VM 上增删使用 bridge binding 的次级网络接口。HotPlug API 的稳定化与对 SR-IOV 接口的支持，正在为下一个小版本开发中。

### SIG-infra

简化 VirtualMachine 使用体验的工作仍在进行，在 v1.0 中我们推出了 `instancetype.kubevirt.io` API 的 v1beta1 版本。在接下来的 KubeVirt v1.1.0 版本中，我们的目标是把 `instancetype.kubevirt.io` API 正式升级到 v1。

在新版本中，已经可以在 instance type 里以百分比的形式控制虚拟机的内存超售。preferences 中新增了资源需求（resource requirements），让用户可以确保工作负载的需求得到满足。此外还新增了几个 preference 属性以覆盖更多用例。

另外，`virtctl` 也被扩展，以使用新的 instance type 与 preference 特性。

## KubeVirt 下一步？

从开发角度看，我们会继续引入并改进那些让虚拟化用户更省心的特性，方式上尽可能贴近 Kubernetes 原生。从社区角度看，我们正在改善新贡献者的体验，以便持续成长、帮助新成员学习并成为云原生生态的一部分。此外，有了这个里程碑，我们现在可以把注意力转向成为 CNCF Graduated 项目。

---

## 总结

- v1.0 的实质不是堆功能，而是承诺：发布节奏、SIG 治理、独立的 release 仓库都在向 Kubernetes 看齐，API 从此进入维护模式。
- 能力补齐集中在「让 VM 和容器工作负载同等对待」这条主线上：内存超售、持久化 vTPM、CPU 与网卡热插拔、instance type，都是让 VM 更像一个可编排的工作负载。
- 成熟度要逐项核对：网卡热插拔还是 Alpha，CPU 热插拔在 feature gate 后面，SR-IOV 支持排在下一个小版本，上生产前别把「已发布」当成「已稳定」。
- `instancetype.kubevirt.io` 走的是「VM flavor」路线，v1beta1 到 v1 的跨度说明这套抽象还在收敛，把内部模板绑死在 beta API 上要留迁移余量。
- 对仍在做容器化改造、但有一批搬不动的虚拟化负载（例如依赖 BitLocker 的 Windows 镜像）的团队，KubeVirt 现在是可以纳入既有 GitOps 与可观测性体系的选项。

一句话：v1.0 把 KubeVirt 从一个「能跑 VM 的 Kubernetes 扩展」变成了「承诺长期兼容的 Kubernetes 原生 hypervisor」。

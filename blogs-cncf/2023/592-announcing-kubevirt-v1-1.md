# KubeVirt v1.1 发布：内存热插拔、USB 透传与 Arm64 一等支持

> 原文标题：Announcing KubeVirt v1.1
> 原文链接：https://www.cncf.io/blog/2023/11/07/announcing-kubevirt-v1-1/
> 发布日期：2023-11-07
> 原文作者：KubeVirt Community

---

## 核心要点

- v1.1 距 v1.0 发布 17 周，沿用三个版本前确立的固定排期，与 Kubernetes 的发布节奏对齐。
- SIG-compute 补上内存热插拔（CPU 热插拔已在 1.0 提供），并带来 KSM 调优参数与按系统压力动态配置、持久化 NVRAM（需 UEFI）、宿主机 USB 透传、配额 namespace 下自动套用 limits、`virtctl` 克隆与 guest console 日志流。
- SIG-infra 让 virt-operator 部署 Common InstanceTypes（仍在 feature gate 后），`virtctl` 创建 VM 时默认推断 InstanceType/Preference，推断失败也不会阻断创建。
- SIG-network 重设计网卡热插拔 API 并支持 SR-IOV 接口热插拔，新增 network binding 扩展点（自定义 CNI 插件 + sidecar 配置 libvirt domain），原有 `slirp` binding 被抽出代码库作为扩展示例。
- SIG-storage 引入 CDI volume populators，用 `dataSourceRef` 直接填充 PVC 而不必依赖 DataVolume；DataVolume 默认不再被垃圾回收；快照可用来存操作系统「黄金镜像」作为克隆基线。
- Arm64 达到 tier-one：多架构镜像与二进制、PR 预提交阶段跑 Arm64 单测与 e2e、x86_64 与 Arm64 混合集群进入预览。v1.1 的测试通道跑在 Kubernetes 1.27 上，观测到来自 Kubernetes 的轻微性能改善，KubeVirt 侧无其他显著规模变化。

## 导读

这是一篇按 SIG 拆分的发行说明：KubeVirt v1.1 每个子系统各自交代本轮交付了什么、哪些还在 feature gate 后面、哪些是弃用或行为变更。对运维者最重要的两条是 SIG-storage 的 `dataSourceRef` 填充路径和 DataVolume 不再默认回收——前者让存储准备回归 Kubernetes 原生做法，后者会改变清理行为。对平台选型者最重要的是 Arm64 的 tier-one 支持与混合集群预览。全文没有大改架构，重点在把虚拟化能力补齐到「日常可运维」的水位。

---

KubeVirt 社区非常高兴地宣布 KubeVirt v1.1 正式发布。本次发布距我们备受关注的 v1.0 版本 17 周，遵循我们三个版本前改为的、与 Kubernetes 发布节奏对齐的固定排期。

你可以在这里读到完整的 [v1.1 release notes](https://github.com/kubevirt/kubevirt/releases/tag/v1.1.0)，不过我们也请各个 KubeVirt SIG 总结了他们最大的成果，另外还邀请了社区中来自 Arm 的成员列出本次发布中的集成工作。

## SIG-compute

SIG-compute 覆盖 KubeVirt 的核心功能，包括 VM 的调度、API 以及所有 KubeVirt operator。

在 v1.1 中我们新增了相当多的特性。其中包括内存热插拔——它是 1.0 版本里 CPU 热插拔的延续。基础的 KSM 支持此前已在 KubeVirt 中存在，现在我们为它增加了更多调优参数，并且 KubeVirt 可以根据系统压力动态配置 KSM。我们新增了持久化 NVRAM 支持（要求 VM 使用 UEFI），使设置可以在重启之间保留。

> 💡 **译注**：为什么 CPU 热插拔先落地、内存热插拔晚一个版本？CPU 热插拔在 guest 看来就是「多了一个 vCPU」，内核按 ACPI 通知上线即可；内存热插拔则需要 guest 内核开启 memory hotplug 支持（把内存按 memory block 暴露、由 udev 规则在线处理新增块），而且「加内存」容易、「缩内存」很难——guest 内核可能早已把这些页用于不可迁移的内核数据结构。KubeVirt 用持久化 NVRAM 解决的是另一类状态保存问题：UEFI 变量在重启后仍要在，否则每次重开机都等于换了一台固件配置不同的机器。

我们还新增了宿主机侧的 USB 透传支持，这样集群节点上的 USB 设备可以被工作负载使用。当 VM 运行在带配额（quota）的 namespace 中时，KubeVirt 现在能够自动为其套用 limits。我们还完善了 VM 克隆，并支持用 `virtctl` CLI 工具发起克隆。此外，你现在可以流式读取 guest 的 console 日志。

最后，在机密计算方向上，我们现在提供了用于 SEV 证明（attestation）的 API。

> 💡 **译注**：SEV 这类内存加密方案的信任链断点在于「谁来证明」。加密本身只保证 hypervisor 读不懂 guest 内存，但如果不能证明「跑起来的确实是我签名过的那份镜像、且加密确实已启用」，加密就只是个黑盒。提供 attestation API，才能让上层在放行敏感工作负载之前先验一次报告——这也是机密计算从「特性」走向「可被编排」的必要一步。

## SIG-infra

SIG-infra 负责 KubeVirt 自身的基础设施、用户工作负载以及其他面向用户的集成，通过自动化与尽可能降低复杂度来改善 KubeVirt 的整体终端用户体验，为用户提供有质量保证的体验。

本次发布中，KubeVirt 增加了两个与 instance type 相关的重大特性。第一个是 virt-operator 部署 Common InstanceTypes。这为用户开箱即用地提供了一组有用的 InstanceType 与 Preference，让他们能轻松创建贴合自己工作负载需求的虚拟机。目前这个特性仍位于 feature gate 之后，但在后续版本中我们计划默认启用部署。

第二个是：用 `virtctl` 创建虚拟机时，InstanceType 与 Preference 的推断已默认开启。这个特性在上一个版本中已经存在，但用户仍需显式启用。现在它默认开启，并尽可能做到透明，从而在无法推断时不至于让虚拟机创建失败。这显著改善了易用性，因为创建虚拟机的命令行现在更加简单。

## SIG-network

SIG-network 致力于增强与维护 KubeVirt 中虚拟机网络连接与管理的各个方面。

在 v1.1 中，我们重新设计了网卡热插拔/热拔除的 API，同时为 SR-IOV 接口增加了热插拔支持。除此之外，我们还新增了一个 network binding 选项，让社区可以通过注入自定义 CNI 插件来扩展 Pod 内 KubeVirt 的网络配置，从而配置网络栈，并用一个 sidecar 来配置 libvirt domain。此前已有的 `slirp` binding 被从代码中抽离出来，社区可以把它当作扩展 KubeVirt binding 的示例。

{{< figure src="/images/posts/cncf/592-announcing-kubevirt-v1-1/01-network-binding.svg"
    caption="network binding 扩展点：VMI 指定的 binding 在 launcher Pod 内被拆成两路动作——自定义 CNI 插件配置 Pod 网络栈，sidecar 配置 libvirt domain，两者最终共同决定 VM 网卡看到的样子。" >}}

## SIG-scale

SIG-scale 持续跟踪跨版本的规模与性能。v1.1 的测试通道运行在 Kubernetes 1.27 上，我们观察到来自 Kubernetes 的轻微性能改善。KubeVirt v1.1 中没有其他显著的性能或规模变化，因为我们的重心放在改进跟踪手段上。

#### vmiCreationToRunningSecondsP95

- 图中灰色点线为 2023 年 2 月 1 日，标记 v0.59 发布
- 图中蓝色点线为 2023 年 3 月 1 日，标记 v0.60 发布
- 图中绿色点线为 2023 年 7 月 6 日，标记 v1.0.0 发布
- 图中红色点线为 2023 年 9 月 6 日，标记 k8s provider 从 v1.25 变更到 v1.27

完整 v1.1 数据源：https://github.com/kubevirt/kubevirt/blob/main/docs/perf-scale-benchmarks.md

## SIG-storage

SIG-storage 专注于为 KubeVirt 的 VM 提供持久化存储，并在 VM 的整个生命周期中管理这些存储。这始于为 PVC 准备并填充可引导镜像，也包括磁盘热插拔、快照、备份与恢复、灾难恢复以及虚拟机导出等特性。

本次发布中，我们的目标是在管理存储工件时更贴近 Kubernetes 的原则。我们引入了 CDI volume populators，即 CDI 通过 `dataSourceRef` 字段实现向 PVC 导入/上传/克隆数据的方案。这遵循了 Kubernetes 填充 PVC 的方式，使我们能够直接填充 PVC，而不再需要 DataVolume——一个重要但专属于 KubeVirt 的对象，多年来服务于 KubeVirt 的使用场景。

说到 DataVolume，它们将不再默认被垃圾回收，这一行为曾违背 Kubernetes 的一条基本原则（尽管对我们的使用场景来说非常方便）。

最后，我们现在可以用快照来保存操作系统的「黄金镜像」，作为克隆的基础镜像。

> 💡 **译注**：`dataSourceRef` 与 DataVolume 的取舍，本质是「谁来理解这块存储准备好了没有」。DataVolume 是 KubeVirt 自造的中间对象，它让 GitOps 清单里多出一层非 Kubernetes 原生语义，其他工具（备份、策略、UI）都得单独适配；改为 `dataSourceRef` 后，填充过程对集群里的其他控制器来说就是一个普通 PVC 的绑定过程。代价是部分依赖 DataVolume 注解与状态机的既有流水线需要改写。

## KubeVirt 与 Arm

我们很高兴地宣布 KubeVirt 在 Arm64 平台上的集成已经成功。以下是一些关键成果：

1. **构建与编译**：我们发布了多架构的 KubeVirt 组件镜像与二进制，同时也支持在 x86_64 平台上交叉编译 Arm64 架构的镜像与二进制。

2. **核心功能**：我们的专项投入聚焦于在 Arm64 平台上启用 KubeVirt 的核心功能。

3. **测试集成**：质量保证至关重要。我们已将 Arm64 服务器上的单元测试与端到端测试集成进 pull request（PR）的预提交流程。这保证了 KubeVirt 在 Arm64 上的可靠性与功能完整性。

4. **完善文档**：为了让外界清楚了解 KubeVirt 在 Arm64 平台上的能力，我们编写了大量文档。可以查看 [feature gate 状态](https://kubevirt.io/user-guide/operations/feature_gate_status_on_Arm64/)，并深入了解 [设备状态文档](https://kubevirt.io/user-guide/virtual_machines/device_status_on_Arm64/)。

5. **混合集群兼容性预览**：x86_64 与 Arm64 的混合集群现在可以作为预览特性一起工作。欢迎试用并反馈。

我们非常激动地宣布，KubeVirt 现在在 Arm64 平台上提供 tier-one 支持。这一里程碑是 KubeVirt 社区协作努力、持续投入与创新承诺的成果。KubeVirt 不再只是一个选项；它已经成长为 Arm64 平台上的第一等公民。

## 结语

感谢 KubeVirt 社区中每一位为本次发布做出贡献的人——无论你是参与实现了上面列出的某个特性，还是帮忙完成了 release notes 里其他特性或维护性改进，抑或是在网站、用户指南或会议上做出了各种非代码贡献。

如果你想进一步了解 KubeVirt、有兴趣以任何方式参与项目贡献，或者有反馈想分享，可以在以下位置找到更多信息：

– [我们的网站](https://kubevirt.io)

– [我们的贡献指南](https://kubevirt.io/user-guide/contributing/)

– [以及社区页面上的所有社交渠道](https://github.com/kubevirt/community#socializing)

---

## 总结

- **版本节奏已经工程化**：v1.0 之后按 17 周、对齐 Kubernetes 节奏发版，这意味着升级窗口可以纳入 K8s 的年度规划，而不是等一个不确定的大版本。
- **虚拟化的「日常可用性」短板在被逐个补齐**：内存热插拔、USB 透传、console 日志流、配额下自动 limits、`virtctl` 克隆，这些都不是 headline 功能，却是把 VM 从「能跑」变成「能运维」的必要条件。
- **存储侧的变化最需要留意**：DataVolume 不再默认垃圾回收是一处行为变更，`dataSourceRef` 填充路径则要求既有流水线逐步脱离对 DataVolume 的依赖。
- **网络扩展点被显式开放**：把 `slirp` 抽出代码库作为示例，说明 network binding 从「内置几种」转向「社区可自带 CNI 插件 + sidecar」。
- **Arm64 从「可跑」升级为一等平台**：多架构镜像、PR 阶段的 Arm64 单测与 e2e 是 tier-one 的实际含义；混合集群仍只是预览，生产采用需自行验证。

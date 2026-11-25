# KubeVirt v1.8 发布公告

> 原文标题：Announcing the release of KubeVirt v1.8
> 原文链接：https://www.cncf.io/blog/2026/03/25/announcing-the-release-of-kubevirt-v1-8/
> 发布日期：2026-03-25
> 原文作者：The KubeVirt Community

---

## 核心要点

- KubeVirt **v1.8** 发布，对齐 **Kubernetes v1.35**；这是 VEP（Virt Enhancement Proposal）流程启用以来的第三个版本。
- SIG Compute 三项进展：支持 Intel TDX 远程证明，机密虚拟机可自证运行在机密硬件上；引入 Hypervisor Abstraction Layer，默认仍保持 KVM 优先，但可接入 KVM 之外的多种 hypervisor 后端；引入 PCIe NUMA 拓扑感知，让 VM 内的 AI 与 HPC 负载接近原生性能。
- SIG Networking：`passt` 绑定从插件升级为**核心绑定**；NAD 引用可**热更新**，无需重启 VM 即可更换底层网络；KubeVirt 与 NAD 定义解耦，减少 virt-controller 的 API 调用，消除大规模 VM 激活的性能瓶颈并收缩权限——但这是一个**弃用过程**，用户需提前准备。
- SIG Storage 两个新特性：ContainerPath 卷（把容器路径映射为 VM 存储，为云厂商凭证注入这类模式提供逃生通道）与基于 Changed Block Tracking（CBT）的**增量备份**，不依赖特定 CSI 驱动，备份窗口更短、存储占用显著下降。
- SIG Scale 把 KWOK 性能测试拉到 **8000 个 VMI**：virt-api 平均内存从 140MB 增至 170MB（+30MB），virt-controller 从 65MB 增至 1400MB（+1335MB）；折算到每个 VMI 分别是约 3.89KB 与 173.04KB。
- 首个线下活动 KubeVirt Summit Live 于 3 月 26 日在 Cloud Native Theatre 举办。

## 导读

v1.8 是一个「基础设施层面松动」的版本：Hypervisor Abstraction Layer 让 KubeVirt 第一次不必把 KVM 当作唯一后端，`passt` 转正和 NAD 解耦则在网络路径上同时解决了性能与安全两个问题，CBT 增量备份把备份从「全盘搬运」变成「只搬变化块」。本文按 SIG 分组说明这些变更，并首次给出了控制面内存随 VMI 数量增长的实测折算值。想在生产里跑大规模 VM 的团队，重点看 SIG Scale 那张表和 SIG Networking 的弃用提醒。

---

[KubeVirt](https://kubevirt.io) 社区很高兴地宣布 [v1.8](https://github.com/kubevirt/kubevirt/releases/tag/v1.8.0) 发布，本版本对齐 [Kubernetes v1.35](https://kubernetes.io/blog/2025/12/17/kubernetes-v1-35-release/)。

这是我们启动 VEP（[Virt Enhancement Proposal](https://github.com/kubevirt/enhancements?tab=readme-ov-file#kubevirt-enhancements-tracking-and-backlog)）流程以来的第三个版本。在经历了一些不太顺利的开局与反复打磨之后，我们确实看到它逐渐稳定下来，社区也找到了节奏。这个版本的提案数量出现了真正的爆发，而且这一趋势很可能会持续。看到新的贡献者带着令人兴奋的想法出现、并持续参与项目把想法做完，感觉非常好。

你可以在我们的 user-guide 中阅读完整的 [release notes](https://kubevirt.io/user-guide/release_notes/#v180)，本文只摘取部分亮点。

如果你本周在 KubeCon 现场，我们准备了一大批演讲以及一个项目展台，都列在[活动 wiki](https://github.com/kubevirt/community/wiki/Events#upcoming-conferences-with-one-or-more-kubevirt-sessions) 上。

我们还在举办第一场线下活动：[KubeVirt Summit Live at the Cloud Native Theatre](https://kccnceu2026.sched.com/?searchstring=KubeVirt+Summit&iframe=no)，时间是 3 月 26 日星期四。

### SIG Compute

机密计算工作组为 KubeVirt 支持 Intel TDX 远程证明（Attestation）带来了改进；机密虚拟机现在可以证明自己运行在机密硬件上（目前是 Intel TDX）。

另一个重要里程碑是引入了 Hypervisor Abstraction Layer（hypervisor 抽象层），它让 KubeVirt 能够接入 KVM 之外的多种 hypervisor 后端，同时仍默认保持当前「KVM 优先」的行为。

好事成三，我们还通过引入 PCIe NUMA 拓扑感知以及其他资源方面的改进，让 VM 内的 AI 与 HPC 工作负载达到了接近原生的性能。

> 💡 **译注**：Hypervisor Abstraction Layer 的意义不在于「支持更多 hypervisor」，而在于把 KVM 从隐含假设变成可替换实现。此前 KubeVirt 里有大量逻辑直接依赖 libvirt/KVM 的语义，一旦这些调用被收敛到抽象层之后，同一套 VirtualMachine API 才有机会落到别的后端上——这也是 KubeVirt 想覆盖更多硬件与合规场景的前提。默认行为不变，说明这是一次内部重构而非能力替换。

### SIG Networking

`passt` 绑定已从插件（plugin）晋升为核心绑定（core binding）。这个绑定相比早先的实现是一次显著改进。

另外，你现在可以热更新 NAD 引用而无需重启 VM，从而在不中断 guest 的情况下更换 VM 的底层网络。

我们还把 KubeVirt 与 NAD 定义解耦，以减少 virt-controller 发出的 API 调用，消除大规模场景下 VM 激活的性能瓶颈，并通过移除相关权限提升了安全性。用户应当注意这是一个**弃用过程**，请提前做好准备。

### SIG Storage

存储方面的大新闻是两个新特性：ContainerPath 卷与基于 CBT 的增量备份。

ContainerPath 卷允许你把容器路径映射为 VM 存储，提升了可移植性与配置选项。它为云厂商凭证注入这类模式提供了一个逃生通道（escape hatch）。

基于 Changed Block Tracking（CBT）的增量备份利用 QEMU 与 libvirt 的备份能力，提供**存储无关**（storage agnostic）的 VM 增量备份。由于只捕获被修改的数据，该方案摆脱了对特定 CSI 驱动的依赖，从而实现更短的备份窗口与大幅降低的存储占用。这不仅保障了存储选择的自由度，也把集群网络流量降到最低以获得峰值效率。

> 💡 **译注**：传统 VM 备份之所以依赖特定 CSI 驱动，是因为只有驱动自己知道「哪些块变了」。CBT 把变更追踪下沉到 QEMU/libvirt 层，于是「哪些块变了」这件事与后端存储解耦——这对混合使用多套存储的集群尤其关键，因为不必为每套存储各配一个支持快照/备份的 CSI。代价是变更位图由 QEMU 维护，需要在 VM 生命周期里正确启停。

### SIG Scale and Performance

SIG Scale and Performance 推出了一些测试方面的改进。首先，我们把 KWOK 性能测试提升到 8000 个 VMI。结果显示，即使 VMI 数量增长，KubeVirt 控制面表现依然良好。在规模一侧，把 100 VMI 的作业与 8000 VMI 的作业相比，我们看到了符合预期的内存增长：virt-api 平均内存从 140MB 增至 170MB（+30MB），virt-controller 平均内存从 65MB 增至 1400MB（+1335MB）。

为确定每个虚拟机实例（VMI）的内存伸缩量，我们计算了 100 个真实 VMI 与 8000 个 KWOK VMI 场景下控制面的变化速率。这估算的是系统每增加一个 VMI 所带来的增量内存成本。

|  |  |  |  |
| --- | --- | --- | --- |
| **组件** | **100 → 8000 的总内存增量（Δ）** | **每 VMI 内存伸缩量（MB）** | **每 VMI 内存伸缩量（KB）** |
| virt-api | 30 MB | 0.0038 MB | 3.89 KB |
| virt-controller | 1335 MB | 0.1690 MB | 173.04 KB |

我们会继续完善这些测量，它们目前仍是估算值，可能存在一些不准确的测量。我们的目标是最终把这些数据与每个版本的完整性能与规模基准一起发布，列表在[这里](https://github.com/kubevirt/kubevirt/blob/main/docs/perf-scale-benchmarks.md)。

### 致谢

每个版本背后都有大量人员的大量工作。有些贡献很小，比如提一个 bug 或参加社区会议；有些则非常庞大，比如实现一个特性或评审 PR。无论你做了哪一部分：我们谢谢你。

这个版本包含了大量特性，下一个版本看起来还会更大。如果你有兴趣贡献并成为这个优秀项目的一部分，请查看我们的[贡献指南](https://kubevirt.io/user-guide/contributing/)与[社区成员准则](https://github.com/kubevirt/community/blob/main/membership_policy.md)。评审 PR 是学习和积累经验的好方式，但有时也会让人望而生畏。如果你想参与但不确定怎么做，请在我们的 Slack 或邮件列表上联系我们；社区里有很多很棒的人能帮你站稳脚跟。

## 总结

- **v1.8 的三条主线**：抽象层（Hypervisor Abstraction Layer 把 KVM 变成可替换实现）、性能（`passt` 核心绑定、PCIe NUMA 感知、NAD 解耦）、以及数据保护（CBT 增量备份）。
- **`passt` 转正是网络路径上最值得关注的变化**：从插件升级为核心绑定，意味着它不再是可选附属物，而是与 bridge、masquerade 同级的默认能力。
- **SIG Networking 有一个明确的迁移动作**：与 NAD 定义解耦是弃用过程，依赖旧行为的用户需要提前准备，不要等到升级才处理。
- **规模数据要按组件分开看**：virt-controller 每 VMI 约 173KB 的内存增长，是 8000 VMI 级别的主要成本项；virt-api 的 3.89KB 几乎可以忽略。规划大集群容量时应盯住 virt-controller。
- **这些数字仍是估算**：原文明确说明了测量可能不准，且目标是随每个版本发布完整基准。做容量规划时保留余量，不要把这些折算值当成硬上限。

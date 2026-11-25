# KubeVirt v1.4 发布：Kubernetes v1.31 对齐，网络热插拔等四项特性转 GA

> 原文标题：Announcing the release of KubeVirt v1.4
> 原文链接：https://www.cncf.io/blog/2024/11/13/announcing-the-release-of-kubevirt-v1-4/
> 发布日期：2024-11-13

---

## 核心要点

- KubeVirt **v1.4** 与 **Kubernetes v1.31** 对齐，是该项目跟随 Kubernetes 发布节奏的**第六个**版本。
- 共有 **333** 人以某种方式为本版本做出贡献，其中 **90** 人向代码仓库提交了 commit。
- 四项特性正式 GA 并默认开启：**网络热插拔**、**通用实例类型（Common Instance types）**、**NUMA** 拓扑映射、**GPU 与 vGPU 分配**。
- 底层虚拟化栈升级到 **libvirt 10.5.0** 与 **QEMU 9.0.0**。
- 安全侧收紧：限制 `virt-handler` 修改节点的权限并移除集群级特权；存储侧新增**卷迁移**，可把 VM 卷从一种存储类型迁到另一种。

## 导读

KubeVirt 让虚拟机成为 Kubernetes 里的一等公民，而 v1.4 的看点不在「又加了几个功能」，而在「哪些功能终于不用再开特性门控」——网络热插拔、通用实例类型、NUMA、GPU 分配这四项从实验性变成默认开启，意味着它们经过了足够多的生产验证。本文按 GA、虚拟化、网络、存储、规模与性能五块盘点了这个版本，可以当成一份升级前的变更清单来读。需要注意的是几处权限收紧：`virt-handler` 不再能随意 patch 节点，如果你的集群里有依赖这一行为的自定义控制器，升级前要先检查。

---

[KubeVirt](https://kubevirt.io) 社区很高兴地宣布 [v1.4](https://github.com/kubevirt/kubevirt/releases/tag/v1.4.0) 发布。该版本与 [Kubernetes v1.31](https://kubernetes.io/blog/2024/08/13/kubernetes-v1-31-release/) 对齐，是 KubeVirt 跟随 Kubernetes 发布节奏的第六个版本。

一千的三分之一是多少？这就是为本版本[以某种方式做出贡献](https://kubevirt.devstats.cncf.io/d/66/developer-activity-counts-by-companies?orgId=1&var-period_name=v1.3.0%20-%20now&var-metric=contributions&var-repogroup_name=All&var-country_name=All&var-companies=All)的人数——333 人，其中 90 人[向我们的仓库提交了 commit](https://kubevirt.devstats.cncf.io/d/66/developer-activity-counts-by-companies?orgId=1&var-period_name=v1.3.0%20-%20now&var-metric=commits&var-repogroup_name=All&var-country_name=All&var-companies=All)。

你可以在 user-guide 中阅读完整的 [release notes](https://kubevirt.io/user-guide/release_notes/#v140)，这里我们挑出一些亮点。

如果你本周正在 KubeCon 现场，别错过我们的 [maintainer talk](https://sched.co/1hoy6)，项目 maintainer 会深入讲解这些以及其他近期增强。

### 特性 GA

本版本标志着若干特性晋升为 GA：对应特性门控被弃用，功能现在默认开启：

- [网络热插拔](https://kubevirt.io/user-guide/network/hotplug_interfaces/#hotplug-network-interfaces)：为运行中的虚拟机添加、移除网络接口。
- [通用实例类型](https://kubevirt.io/user-guide/user_workloads/instancetypes/)：通过一组预定义的资源、性能与运行时配置简化虚拟机创建。我们还为集群管理员提供了一个可配置项，在确有需要时显式关闭该特性。
- [NUMA](https://deploy-preview-840--kubevirt-user-guide.netlify.app/compute/numa/)：把宿主机 NUMA 拓扑映射到虚拟机拓扑，从而提升性能。
- [GPU 分配](https://deploy-preview-840--kubevirt-user-guide.netlify.app/compute/host-devices/#host-devices-assignment)：老牌好功能——为虚拟机分配 GPU 与 vGPU。

该版本的 KubeVirt 包含基于 [libvirt 10.5.0](https://www.libvirt.org/news.html#v10-5-0-2024-07-01) 与 [QEMU 9.0.0](https://www.qemu.org/2024/04/23/qemu-9-0-0/) 的升级版虚拟化技术。本版本其他 KubeVirt 专有特性如下。

> 💡 **译注**：KubeVirt 的「特性门控」（feature gate）机制和 Kubernetes 一样：新功能先以门控形式默认关闭交付，等接口稳定、测试覆盖足够后再默认开启并弃用门控。所以「GA」在这里的含义不是「代码写完」，而是「默认开启后不会因为 API 变动让你某次升级把 VM 全挂掉」——这也是判断一个特性能不能上生产的最直接信号。

### 虚拟化

出于安全考虑，我们限制了 [virt-handler 修改节点](https://github.com/kubevirt/kubevirt/pull/11982)的能力，并移除了集群级特权。你现在还可以对运行中的 VM [在线更新 tolerations](https://github.com/kubevirt/kubevirt/pull/13090)。

我们的 KubeVirt 命令行工具 virtctl 也有所改进，在 VM 创建、镜像上传与来源推断（source inference）方面[增强了功能](https://kubevirt.io/user-guide/release_notes/ba#sig-compute)。

### 网络

网络绑定插件（networking binding plugins）已成熟到 Beta 阶段；我们新增了一种域挂接类型 [`managedTap`](https://github.com/kubevirt/kubevirt/pull/13024)，并支持为绑定插件[预留内存开销](https://github.com/kubevirt/kubevirt/pull/12235)。[网络绑定插件](https://kubevirt.io/user-guide/network/network_binding_plugins/)让厂商可以在 KubeVirt 之外提供自己的 VM 到网络的接驳方式。

我们还新增了对 `igb` 网络接口模型的支持。

### 存储

如果你曾想过把虚拟机卷从一种存储类型迁移到另一种，那么你会对[卷迁移](https://kubevirt.io/user-guide/storage/volume_migration/)特性感兴趣。

### 规模与性能

我们的 SIG scale and performance 团队为 virt-controller 与 virt-api 组件的资源占用新增了性能基准测试。此外，测试套件通过[把 KWOK 集成进 SIG-scale 测试](https://github.com/kubevirt/kubevirt/pull/12117)得到增强，从而能在测试基础设施资源占用极低的情况下模拟节点与 VMI，测试 KubeVirt 的性能。本版本完整的性能与规模基准列表见[此处](https://github.com/kubevirt/kubevirt/blob/main/docs/perf-scale-benchmarks.md)。

> 💡 **译注**：KWOK（Kubernetes WithOut Kubelet）用假节点模拟 kubelet，让节点在几秒内进入 Ready 状态而不真正跑容器。把它接进 SIG-scale 测试的价值在于：验证 KubeVirt 控制器在几百上千个节点/VMI 规模下的行为时，不必真的开几百台机器，测试基础设施成本因此大幅下降——但代价是它测不出真实 kubelet 与 QEMU 的运行时问题，只能验证控制面逻辑。

### 致谢

这些版本背后是大量人员的大量工作。有些贡献很小，比如提一个 bug 或参加我们的社区会议；有些则很大，比如实现一个特性或评审 PR。无论你参与的是哪一部分：我们感谢你。

如果你有兴趣为项目做贡献并参与下一个版本，请查看我们的[贡献指南](https://kubevirt.io/user-guide/contributing/)与[社区成员准则](https://github.com/kubevirt/community/blob/main/membership_policy.md)。

---

## 总结

- **升级前先看权限变更**：`virt-handler` 不再拥有 patch 节点的权限，集群级特权被移除；依赖该能力的自定义控制器或运维脚本必须改造，否则升级后会静默失败。
- **四项 GA 的实际含义是「默认开启」**：网络热插拔、通用实例类型、NUMA、GPU 分配不再需要门控，新集群开箱即用，同时也意味着这些路径上的 bug 会直接影响所有用户。
- **底层栈的升级同样重要**：libvirt 10.5.0 与 QEMU 9.0.0 带来上游的 bug 修复与设备支持，`igb` 接口模型就是这类升级的直接收益。
- **网络扩展性交给厂商**：绑定插件进入 Beta、新增 `managedTap` 域挂接类型，说明 KubeVirt 选择不在核心树里塞满各种 CNI 适配，而是提供插件点。
- **卷迁移解决的是真实运维痛点**：把 VM 卷在存储类型之间搬动，过去往往意味着停机重建，现在可以在线迁移。
- 一句话概括：v1.4 是一个「清账」版本——把攒了几年的实验性特性正式转正，同时补上安全收紧与性能基线。

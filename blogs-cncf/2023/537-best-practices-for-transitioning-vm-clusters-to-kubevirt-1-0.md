# 把虚拟机集群迁移到 KubeVirt 1.0 的实践经验

> 原文标题：Best practices for transitioning VM clusters to KubeVirt 1.0
> 原文链接：https://www.cncf.io/blog/2023/09/22/best-practices-for-transitioning-vm-clusters-to-kubevirt-1-0/
> 发布日期：2023-09-22

---

## 核心要点

- KubeVirt v1.0 于 2023 年发布，项目 2019 年 9 月进入 CNCF sandbox、2022 年 4 月晋级 incubation，如今已可作为生产级虚拟机管理方案，把 VM 当作原生 Kubernetes API 来跑。
- 选 KubeVirt 而非 OpenStack 的核心理由是架构简化：复用 Kubernetes 的声明式生命周期、CRD 与生态工具（Tekton、Istio、ArgoCD），省掉一套独立虚拟化管理栈的运维成本。
- 1.0 的新增能力包括内存 over-commit、持久化 vTPM（便于 Windows 上使用 BitLocker）、CPU 热插拔的初始支持、设备热插拔（alpha），以及 SR-IOV 接口支持的推进。
- 作者在生产中撞到三个具体问题：cgroup v2 下设备规则用全局 map 保存导致丢失与内存泄漏（issue #7710）；Cilium 1.14 + multus 下第二块网卡不出现，需设 `cni.exclusive: false`；Harbor v2.1.2 用 S3 后端时，单层超过 10 GB 的镜像层推送失败。
- 实践结论：KubeVirt 让 VM 用起来像容器，但真正把 VM 与容器统一编排还有很长的路，cgroup v2 的完整支持是当前最明确的短板。

## 导读

这不是一篇发布通稿，而是一份踩坑记录：作者团队在真实环境里用 KubeVirt 1.0 承载虚拟机（底座 AlmaLinux、隔离机制 cgroup v2），把过程中撞上的问题连同堆栈、配置和 GitHub issue 一并写了出来。文章先回答「为什么放弃 OpenStack」，再列出 1.0 的组件构成与新增特性，最后用三个具体故障说明「能用」和「好用」之间的差距。想评估 KubeVirt 能否接替现有虚拟化平台的读者，可以直接跳到三个问题的部分——它们比特性列表更能说明成熟度。

---

*本文是 Zou Nengren 撰写的 Ambassador 客座文章。*

KubeVirt 社区非常高兴地宣布众人期待已久的 KubeVirt v1.0 正式发布！这一版本标志着社区取得的成果与广泛采用，对所有参与者来说都是一个重要里程碑。该项目于 2019 年 9 月作为 sandbox 项目加入 CNCF，2022 年 4 月晋级为 incubation 项目。KubeVirt 已经演化为一个生产就绪的虚拟机管理项目，以 Kubernetes 原生 API 的方式无缝运行。我们也选择 KubeVirt 作为虚拟机编排的最终方案：目前以 AlmaLinux 作为虚拟化底座，使用 cgroup v2 作为资源隔离机制。在落地 KubeVirt 的过程中，我们遇到了一些挑战，因此希望借本文分享实践中获得的经验与理解。

## 为什么选 KubeVirt？

OpenStack 虽然被广泛采用，但其架构相对复杂。使用 KubeVirt 之后，虚拟机管理被简化，集成体验也更好。随着 KubeVirt 进入 CNCF sandbox 并与 CNCF 生态融合，Kubernetes API 通过自定义资源定义（CRD）得到扩展，从而能在 Kubernetes 内以原生方式操作 VM。

KubeVirt 把 QEMU 与 libvirt 这层可信虚拟化层容器化，让 VM 能像其他任何 Kubernetes 资源一样被处理。这一方式为用户提供了更灵活、更具弹性、更现代的虚拟机管理方案，主要优势如下：

1. **架构与管理简化**：相比 OpenStack，KubeVirt 的架构与管理要求都更简单。OpenStack 可能笨重且维护成本高，而 KubeVirt 借助 Kubernetes 实现 VM 的自动化生命周期管理。它消除了 VM 与容器各自独立的一套流程，使虚拟化与容器化的工作流得以整合，从而简化底层基础设施栈、降低管理成本。
2. **现代、可扩展、基于 Kubernetes 的方案**：KubeVirt 是基于 Kubernetes 的现代化可扩展虚拟机管理方案。用 Kubernetes 统一所有应用的自动化测试与部署、统一 Kubernetes 内的元数据，可以降低部署出错的风险、加快迭代速度，从而减少 DevOps 团队的运维负担、加速日常操作。
3. **与 Kubernetes 生态紧密集成**：KubeVirt 与 Kubernetes 生态无缝集成，可扩展性与性能更好。当 VM 迁移到 Kubernetes 上时，软件与应用使用成本可以下降，虚拟化层的性能开销也被压到最小。
4. **适合轻量、灵活、现代的 VM 管理**：KubeVirt 非常适合需要轻量、灵活、现代虚拟机管理的场景。用户可以让虚拟工作负载与容器工作负载并行运行，并以相同方式管理二者；还可以复用 Tekton、Istio、ArgoCD 等云原生用户已经熟悉的工具。

### KubeVirt 1.0 有什么新东西？

在 POC 阶段，方案使用两个基于 RPM 的软件包和六个容器镜像，为 Kubernetes 内的虚拟机管理提供扩展能力：

1. **kubevirt-virtctl**：这个包可以安装在任意能对集群做管理访问的机器上，包含 `virtctl` 工具，用它在 `kubectl` 之上简化 VM 管理。虽然 `kubectl` 也能做这件事，但由于 VM 是有状态的，管理起来会相当复杂。`virtctl` 把这种复杂度抽象掉，支持启动、停止、暂停、恢复和迁移 VM，还能访问虚拟机的串口控制台与图形服务端。
2. **kubevirt-manifests**：这个包包含安装 KubeVirt 所需的 manifest。关键文件包括 `kubevirt-cr.yaml`（定义 KubeVirt 自定义资源）与 `kubevirt-operator.yaml`（部署负责在集群中管理 KubeVirt 服务的 operator）。

容器镜像如下：

- **virt-api**：为虚拟机资源提供 Kubernetes API 扩展。
- **virt-controller**：监听通过 virt-api 创建或更新的对象，确保对象状态与期望状态一致。
- **virt-handler**：以 DaemonSet 形式运行的节点组件，负责让集群级的虚拟机对象与 virt-launcher 中运行的 libvirtd domain 保持同步，也能执行配置网络、存储等以节点为中心的操作。
- **virt-launcher**：节点组件，运行 libvirt 与 QEMU，为虚拟机提供运行环境。
- **virt-operator**：以 Kubernetes operator 模式管理 KubeVirt 应用。
- **libguestfs-tools**：提供访问与修改 VM 磁盘镜像的工具。

下图是这条控制链路：`virt-api` 只负责把 VM 对象写进 API，`virt-controller` 负责对齐期望与实际状态，真正落到节点的是 DaemonSet 形式的 `virt-handler`，最终由 `virt-launcher` 拉起 QEMU 进程。

{{< figure src="/images/posts/cncf/537-best-practices-for-transitioning-vm-clusters-to-kubevirt-1-0/01-control-path.svg"
    caption="KubeVirt 1.0 控制链路：virt-api 扩展 API 后由 virt-controller 收敛状态，virt-handler 作为节点 DaemonSet 调用 virt-launcher 中的 libvirt 启停 QEMU。" >}}

v1.0 的发布意味着 KubeVirt 社区在过去六年里从想法走到了生产就绪的虚拟机管理方案，其重要特征是在扩展项目的同时保持 API 稳定。发布节奏也调整为与 Kubernetes 对齐，从而带来更好的稳定性、兼容性与支持。

项目采纳了 Kubernetes 社区的实践，包括由 SIG 承担测试与评审职责、用单独的 SIG release 仓库处理发布相关任务，以及围绕规模、性能、存储等领域定期召开 SIG 会议。

v1.0 中值得关注的能力包括：内存 over-commit 支持、持久化 vTPM（便于在 Windows 上使用 BitLocker）、CPU 热插拔的初始支持、设备热插拔（alpha 阶段），以及 API 稳定化与 SR-IOV 接口支持的进一步推进。

当前的重点是让 KubeVirt 与 Kubernetes 对齐，并推动社区协作，在 Kubernetes 生态内把虚拟机管理做得更好。

### KubeVirt 1.0 还有什么问题？

#### cgroup v2 支持

在使用 cgroup v2 时，用不可热插拔的卷启动 VM 会有问题，因为 cgroup v2 不再提供容器当前允许使用哪些设备的信息。KubeVirt 的做法是通过一个全局变量在内部追踪设备规则：

```
/kubevirt/7/pkg/virt-handler/cgroup/cgroup_v2_manager.go#L10

var rulesPerPid = make(map[string][]*devices.Rule)
```

但这种做法有几个缺陷：

1. 该变量无法在 virt-handler pod 崩溃或重启后存活，会导致数据丢失。
2. 状态存储在动态结构（map）中，且陈旧数据不会被删除，导致内存占用持续增长。

一个可能的解法是把状态写进文件，例如 `/var/run/kubevirt-private/devices.list`。每次添加或移除设备时更新该文件；对应 VM 被销毁时删除它，或定期清理。文件可以沿用 cgroup v1 主机上 `devices.list` 的数据格式，这样同一份解析代码就能同时读取 v1 与 v2 的当前状态。

不过，管理文件又会带来事务性问题：如何把「应用实际设备规则」与「把状态写入文件」这两步做成原子的。

更多细节与讨论见 [GitHub issue #7710](https://github.com/kubevirt/kubevirt/issues/7710)。

#### Cilium 支持

- cilium multi-homing

在 Kubernetes 中，每个 pod 通常只有一个网络接口（回环接口之外）。Cilium 原生的 multi-homing 目标是给 pod 挂上额外的网络接口。这个功能与 [Multus CNI](https://github.com/k8snetworkplumbingwg/multus-cni) 提供的多网卡挂载能力类似，但 Cilium 原生方案的区别在于它只依赖 Cilium CNI 作为唯一安装的 CNI。

该特性应当为现有全部 Cilium 数据面能力提供支持，包括网络策略、可观测性、数据面加速与服务发现；同时还要提供直白的开发者体验，与 Cilium 当下的简洁易用保持一致。

- multus

在 Cilium 1.14.0 配合 multus-cni 使用时，似乎会出现第二块网卡不可见的问题。下面是在 Cilium 1.14 环境中安装 multus 后 `/etc/cni` 目录下的文件列表：

```
$ ls -l
/etc/cni/net.d/05-cilium.conflist
/etc/cni/net.d/00-multus.conf.cilium_bak
/etc/cni/net.d/100-crio-bridge.conflist.cilium_bak
/etc/cni/net.d/200-loopback.conflist.cilium_bak
/etc/cni/net.d/multus.d/multus.kubeconfig
```

Cilium 1.14 中 multus 安装的这个问题，可以通过把 `cni.exclusive` 设为 `false` 来解决。

```
# Make Cilium take ownership over the `/etc/cni/net.d` directory on the
  # node, renaming all non-Cilium CNI configurations to `*.cilium_bak`.
  # This ensures no Pods can be scheduled using other CNI plugins during Cilium
  # agent downtime.
  exclusive: false
```

#### Harbor 限制

当我们试图把一个单层大小超过 10.25 GB、内含 `win.qcow2` 镜像的容器推送到部署在 EC2 实例上的 Harbor 时，遇到了问题。我们的 Harbor 版本是 v2.1.2，存储后端使用 S3。

我们的系统过去成功处理过总大小超过 15 GB 的容器。但这个单层大小 13.5 GB 的容器反复推送失败。客户端能拿到的反馈很有限：

```
Sep 10 22:29:19 backend-ci dockerd[934]:
time="2023-09-10T22:29:19.628869277+02:00" level=error msg="Upload failed, retrying: blob upload unknown"
```

尽管推送操作在最后一度显示完成，客户端的错误却在此之后才出现。在 registry.log 中我们看到了如下错误：

```
registry[885]: time="2023-09-10T08:47:25.330317861Z" level=error msg="upload resumed at wrong offest: 10485760000 != 12341008872"
```

非常希望得到相关见解或建议。也许其他人也遇到过超大镜像层的问题，尤其在使用 S3 作为存储后端、推送超过 10 GB 的层不受支持的情况下。我们也注意到了这个 GitHub PR 中提出的潜在修复：

[https://github.com/goharbor/harbor/pull/16322](https://github.com/goharbor/harbor/pull/16322)

> 💡 **译注**：`cni.exclusive` 这个开关值得多说一句——它控制的是 Cilium 是否独占 `/etc/cni/net.d` 目录、把所有非 Cilium 的 CNI 配置重命名为 `*.cilium_bak`。默认值为 `true`，目的是防止 Cilium agent 停机期间有 pod 被其他 CNI 插件调度走；但一旦你要用 multus 挂第二块网卡，multus 自己的配置就会被改名备份掉，于是第二块网卡「消失」。把它设为 `false` 就意味着放弃这层保护、允许 Cilium 与其他 CNI 共存。这是个典型的「默认值保护了大多数场景，却挡住了少数场景」的取舍，不是 bug 修复而是策略切换，所以生产环境改之前要清楚自己失去了什么。

## 结论

KubeVirt 简化了在 Kubernetes 上运行虚拟机这件事，让它像管理容器一样容易，为虚拟机管理提供了云原生路径。KubeVirt 解决了 VM 与容器统一管理的难题，有效发挥了二者的优势。但在实践中还有很长的路要走。无论如何，1.0 版本的发布对社区与用户都意义重大。我们期待 KubeVirt 被更广泛地采用，也期待它对 cgroup v2 的完整支持。

<https://documentation.suse.com/container/kubevirt/html/SLE-kubevirt/index.html>

<https://kubevirt.io/2023/KubeVirt-v1-has-landed.html>

[CFP: Cilium-native multi-homing · Issue #20129](https://github.com/cilium/cilium/issues/20129)

<https://github.com/goharbor/harbor/issues/15719>

<https://github.com/kubevirt/kubevirt/issues/398>

<https://github.com/k8snetworkplumbingwg/multus-cni/issues/1132>

## 总结

- **迁移的动机是「减法」而不是「加法」**：放弃 OpenStack 不是因为 KubeVirt 功能更多，而是因为它复用 Kubernetes 已有的声明式 API、控制器模式与生态工具，把一套独立的虚拟化栈连同它的运维成本一起删掉了。
- **1.0 的含义是 API 稳定，不是功能完备**：内存 over-commit、持久化 vTPM 这类能力已经可用，但 CPU 热插拔与设备热插拔还分别处在初始与 alpha 阶段，选型时要按功能逐个确认，别看版本号。
- **cgroup v2 是当前最实在的短板**：`rulesPerPid` 这个全局 map 既不耐进程重启也不做清理，node 上跑的 VM 越多、生命周期越频繁，内存泄漏越明显；容器化 runtime 默认已经切到 v2，所以这个问题不是边缘场景。
- **网络与镜像仓库是两个易踩的坑**：Cilium 1.14 + multus 需要主动关掉 `cni.exclusive`；Harbor 用 S3 后端时单层超过 10 GB 的推送会失败，大 qcow2 镜像要提前拆层或换存储后端。
- **适合谁用**：已经重度使用 Kubernetes、希望 VM 与容器走同一套 CI/CD 与可观测体系的团队收益最大；如果只是需要一个成熟的 VM 编排平台、且没有容器化诉求，OpenStack 仍然更省事。

一句话概括：KubeVirt 1.0 证明「VM 即 Kubernetes 资源」这条路走得通，但作者列出的三个问题恰好说明，走到「生产无痛」还需要跨过 cgroup v2、CNI 共存与大镜像分发这几道坎。

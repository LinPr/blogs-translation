# Kubernetes 1.25：cgroup v2 正式 GA

> 原文标题：Kubernetes 1.25: cgroup v2 graduates to GA
> 原文链接：https://kubernetes.io/blog/2022/08/31/cgroupv2-ga-1-25/
> 发布日期：2022-08-31
> 原文作者：David Porter (Google), Mrunal Patel (Red Hat)

---

## 核心要点

- Kubernetes 1.25 中 cgroup v2 支持正式 GA，kubelet 得以使用 Linux 最新的容器资源管理能力。
- 主流发行版已经默认启用 cgroup v2：Container-Optimized OS（M97 起）、Ubuntu（21.10 起）、Debian 11 Bullseye、Fedora（31 起）、Arch Linux（2021 年 4 月起）、RHEL 9 及兼容发行版。
- 使用前提共三条：内核 5.8 或更高版本且发行版启用 cgroup v2；容器运行时支持 cgroup v2（containerd v1.4+、CRI-O v1.20+）；kubelet 与容器运行时统一使用 systemd cgroup driver。
- 迁移时只有直接读写 cgroup 文件系统的程序需要改代码；第三方的监控/安全 agent、独立部署的 cAdvisor（需 v0.43.0+）和 Java 运行时需要升级到支持 cgroup v2 的版本。
- cgroup v2 用单一层级取代 v1 的多套层级，支持更安全的子树委托给容器，并统一了网络内存、内核内存等各类内存的记账。
- MemoryQoS 等特性只能运行在 cgroup v2 上，kubelet 后续新增的资源管理能力也会基于 cgroup v2 实现。

## 导读

cgroup 是 Kubernetes 实现 requests/limits 的底层机制，而 Linux 同时存在 v1 和 v2 两套 API。随着主流发行版陆续把默认值切到 cgroup v2，Kubernetes 必须保证在新系统上同样工作——这就是 1.25 把它推到 GA 的原因。对多数用户来说，升级后几乎感觉不到差异；真正需要动手的，是那些直接读写 cgroupfs 的监控 agent、cAdvisor 和 Java 运行时，以及忘了把 kubelet 与运行时统一到 systemd cgroup driver 的集群。读完你会清楚三项前置条件、需要升级的组件清单，以及为什么「一个系统只能有一个 cgroup manager」。

---

Kubernetes 1.25 让 cgroup v2 正式 GA（general availability），[kubelet](https://kubernetes.io/docs/concepts/overview/components/#kubelet) 因此可以使用最新的容器资源管理能力。

## 什么是 cgroup

有效的[资源管理](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)是 Kubernetes 的关键一环，它涉及管理节点上有限的计算资源，例如 CPU、内存和存储。

*cgroup* 是 Linux 内核提供的一种能力，用来建立资源管理功能，比如限制 CPU 使用量、为运行中的进程设置内存上限。

当你使用 Kubernetes 的资源管理能力——例如为 Pod 和容器配置 [requests 与 limits](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/#requests-and-limits)——Kubernetes 正是靠 cgroup 来落实这些 requests 与 limits。

Linux 内核提供两代 cgroup：cgroup v1 和 cgroup v2。

## 什么是 cgroup v2

cgroup v2 是 Linux cgroup API 的最新版本。它提供了一套统一的控制系统，资源管理能力更强。

cgroup v2 自 2016 年起就在 Linux 内核中开发，近几年在整个容器生态里逐渐成熟。随着 Kubernetes 1.25 发布，cgroup v2 支持正式 GA。

许多近期发布的 Linux 发行版已经默认切换到 cgroup v2，因此 Kubernetes 必须继续在这些更新后的发行版上良好工作，这一点很重要。

相比 cgroup v1，cgroup v2 有以下几项改进：

- API 采用单一统一层级的设计
- 向容器委托子树（sub-tree delegation）更加安全
- 带来更新的一些特性，例如 [Pressure Stall Information](https://www.kernel.org/doc/html/latest/accounting/psi.html)
- 增强了多种资源之间的分配管理与隔离
  - 统一记账不同类型的分配内存（网络内存、内核内存等）
  - 对非即时发生的资源变化也能记账，例如 page cache 的回写

两代 cgroup 的结构差异如下：

![cgroup v1 按控制器分裂成多棵层级树，同一进程要在多处登记；cgroup v2 收敛为单棵树，控制器在同一层级上按需启用，子树可以安全地整体委托给容器。](/images/posts/kubernetes/451-cgroupv2-ga-1-25/02-v1-vs-v2.svg)

部分 Kubernetes 特性只能依赖 cgroup v2 来实现更强的资源管理与隔离。例如 [MemoryQoS 特性](https://kubernetes.io/blog/2021/11/26/qos-memory-resources/)用于提升内存利用率，它就依赖 cgroup v2 的功能才能启用。kubelet 后续新增的资源管理特性，也会继续利用 cgroup v2 的新能力。

## 如何使用 cgroup v2

许多 Linux 发行版正在默认切换到 cgroup v2；你下次更新控制平面和节点的 Linux 版本时，可能就已经开始使用它了。

推荐的做法是使用一个默认启用 cgroup v2 的 Linux 发行版。下面是一些已经使用 cgroup v2 的常见发行版：

- Container Optimized OS（自 M97 起）
- Ubuntu（自 21.10 起）
- Debian GNU/Linux（自 Debian 11 Bullseye 起）
- Fedora（自 31 起）
- Arch Linux（自 2021 年 4 月起）
- RHEL 及兼容 RHEL 的发行版（自 9 起）

要确认你的发行版是否默认使用 cgroup v2，可以参考[检查 cgroup 版本](https://kubernetes.io/docs/concepts/architecture/cgroups/#check-cgroup-version)，或查阅发行版自身的文档。

如果你使用的是托管 Kubernetes 服务，请向服务商确认他们如何采纳 cgroup v2，以及你是否需要采取任何动作。

要在 Kubernetes 中使用 cgroup v2，必须满足以下条件：

- Linux 发行版在 5.8 或更高版本的内核上启用了 cgroup v2
- 容器运行时支持 cgroup v2，例如：
  - [containerd](https://containerd.io/) v1.4 或更高版本
  - [cri-o](https://cri-o.io/) v1.20 或更高版本
- kubelet 与容器运行时都配置为使用 [systemd cgroup driver](https://kubernetes.io/docs/setup/production-environment/container-runtimes/#systemd-cgroup-driver)

kubelet 和容器运行时通过 [cgroup driver](https://kubernetes.io/docs/setup/production-environment/container-runtimes/#cgroup-drivers) 来设置 cgroup 参数。在使用 cgroup v2 时，强烈建议 kubelet 和容器运行时都使用 [systemd cgroup driver](https://kubernetes.io/docs/setup/production-environment/container-runtimes/#systemd-cgroup-driver)，从而让系统上只有一个 cgroup manager。具体如何为 kubelet 和容器运行时配置该 driver，请参阅 [systemd cgroup driver 文档](https://kubernetes.io/docs/setup/production-environment/container-runtimes/#systemd-cgroup-driver)。

下图示意 cgroup v2 下 kubelet、cgroup driver 与内核 cgroup 树之间的关系：

![Pod 的 requests/limits 由 kubelet 交给 CRI 运行时，二者通过同一个 systemd cgroup driver 写入 cgroup v2 的单一层级；若 kubelet 与运行时各用一套 driver，就会有两个 manager 争抢同一棵树的控制权。](/images/posts/kubernetes/451-cgroupv2-ga-1-25/01-limit-path.svg)

> 💡 **译注**：为什么一定要「系统上只有一个 cgroup manager」？每个 manager 都会维护一整套自己认为正确的 cgroup 子树（包括目录结构、`cgroup.subtree_control` 状态和各类控制器开关），并在自己的视角下做增删。当两个 manager 同时管理同一棵树时，后写的一方会覆盖前者的配置，导致限额悄悄失效，或者整个子树被清空。systemd 本身就是宿主上那套 cgroup 的所有者，所以让 kubelet 和容器运行时都走它，才能保证只有一个人在动这棵树。

## 迁移到 cgroup v2

当你在一个启用 cgroup v2 的 Linux 发行版上运行 Kubernetes 时，只要满足前述前提，kubelet 应该会自动适配，无需额外配置。

多数情况下，切换到 cgroup v2 后用户体验没有差别，除非你的用户会直接访问 cgroup 文件系统。

如果你的应用在节点上或容器内直接访问 cgroup 文件系统，就必须把这些应用从 cgroup v1 API 改为使用 cgroup v2 API。

可能需要升级到 cgroup v2 的场景包括：

- 如果你运行依赖 cgroup 文件系统的第三方监控或安全 agent，请把这些 agent 升级到支持 cgroup v2 的版本。
- 如果你把 [cAdvisor](https://github.com/google/cadvisor) 以独立 DaemonSet 的形式部署，用来监控 Pod 和容器，请升级到 v0.43.0 或更高版本。
- 如果你部署 Java 应用，建议使用完全支持 cgroup v2 的版本：
  - [OpenJDK / HotSpot](https://bugs.openjdk.org/browse/JDK-8230305)：jdk8u372、11.0.16、15 及更高版本
  - [IBM Semeru Runtimes](https://www.ibm.com/support/pages/apar/IJ46681)：8.0.382.0、11.0.20.0、17.0.8.0 及更高版本
  - [IBM Java](https://www.ibm.com/support/pages/apar/IJ46681)：8.0.8.6 及更高版本

## 了解更多

- 阅读 [Kubernetes cgroup v2 文档](https://kubernetes.io/docs/concepts/architecture/cgroups/)
- 阅读增强提案 [KEP 2254](https://github.com/kubernetes/enhancements/blob/master/keps/sig-node/2254-cgroup-v2/README.md)
- 在 Linux man 手册中了解 [cgroups](https://man7.org/linux/man-pages/man7/cgroups.7.html)，在 Linux 内核文档中了解 [cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)

## 参与进来

我们始终欢迎你的反馈！SIG Node 定期开会，可以在 Kubernetes [Slack](https://slack.k8s.io/) 的 `#sig-node` 频道找到我们，也可以通过 SIG 的[邮件列表](https://github.com/kubernetes/community/tree/master/sig-node#contact)联系我们。

cgroup v2 走过了漫长的历程，它是开源社区跨行业协作的一个很好的例子：从 Linux 内核到 systemd，再到各种容器运行时，当然还有 Kubernetes，每一层都需要配合改动。

## 致谢

我们想感谢 [Giuseppe Scrivano](https://github.com/giuseppe)，他在 Kubernetes 中发起了对 cgroup v2 的支持；也感谢 SIG Node 社区主席 [Dawn Chen](https://github.com/dchen1107) 与 [Derek Carr](https://github.com/derekwaynecarr)，以及整个社区在评审与推进上的领导。

同样感谢 Docker、containerd、CRI-O 等容器运行时的维护者，以及 [cAdvisor](https://github.com/google/cadvisor)、[runc 与 libcontainer](https://github.com/opencontainers/runc) 等组件的维护者——它们支撑着众多容器运行时。最后，没有 systemd 与上游 Linux 内核维护者的支持，这一切也无法实现。

这是团队协作的成果！

---

## 总结

- **GA 的含义是「新系统上也能放心跑」**：cgroup v2 支持不再处于 beta，主流发行版默认切换到 v2 后，kubelet 会自己识别宿主的 cgroup 版本并适配。
- **前提是三个而非一个**：内核 5.8+ 且发行版启用了 cgroup v2、容器运行时版本达标（containerd v1.4+ / CRI-O v1.20+）、kubelet 与运行时统一走 systemd cgroup driver。
- **真正要改代码的是直接读 cgroupfs 的程序**：监控/安全 agent、独立部署的 cAdvisor（v0.43.0+）、Java 运行时是三类典型对象，普通业务工作负载无需改动。
- **v2 的价值在统一与可委托**：单一层级让资源记账口径一致，子树委托让容器可以安全拿到自己的 cgroup 子树，PSI 则提供了「资源被谁拖慢」这类压力信号。
- **它还是新特性的前置条件**：MemoryQoS 以及后续的 kubelet 资源管理能力都以 cgroup v2 为前提，停留在 v1 上就享受不到这些改进。

一句话概括：cgroup v2 GA 是一次「底层换轨」——上层 API 不变，但宿主、运行时、直接访问 cgroupfs 的工具三者要对齐到同一套语义。

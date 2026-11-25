# 拥抱 Cgroup V2：把 Kubernetes 集群迁移到 AlmaLinux 的最佳实践

> 原文标题：Embracing Cgroup V2: Best Practices for Migrating Kubernetes Clusters to AlmaLinux
> 原文链接：https://www.cncf.io/blog/2023/06/30/embracing-cgroup-v2-best-practices-for-migrating-kubernetes-clusters-to-almalinux/
> 发布日期：2023-06-30

---

## 核心要点

- CentOS 停止维护后，作者所在团队按迁移成本、过渡平滑度、维护难度三项指标选择了 RHEL 系的 **AlmaLinux**，而 AlmaLinux 9 默认启用 **cgroup v2**，底层组件必须跟着适配。
- cgroup v2 支持在 **Kubernetes 1.25** 正式 GA；项目当时生产环境仍是 **Kubernetes 1.19**，因此选择「先让 kubelet 单点支持 cgroup v2」而不是整体升级。
- Java 应用需要 **jdk8u372 / 11.0.16 / 15 及以上**，因为 `JDK-8230305` 才让 HotSpot 能识别 cgroup v2 统一层级。
- 内核要求最低 **4.14**，但因老版本缺少 freezer 支持，实际建议 **5.2+**；systemd 要求 **244+**（老版本不支持 `cpuset` 控制器委托）；containerd 从 **1.4** 起支持 cgroup v2。
- 两个真实的坑：systemd **> 245** 会把所有网卡的 `rp_filter` 设为 1，与 Cilium 冲突；cgroup v2 下容器运行时默认使用私有 cgroup namespace，会让 Cilium 的 socket 负载均衡失效。两者均已由社区修复。
- 结论是收益远大于一次性投入：先在日志、大数据等离线应用上灰度，再逐步推广到生产。

## 导读

这篇文章回答的是一个很具体的问题：操作系统换代（CentOS → AlmaLinux）为什么会连带逼着你去处理 cgroup 版本切换，以及过程中哪些组件必须改、按什么顺序改。作者来自真实的生产迁移项目，把内核、systemd、runc、kubelet、containerd、Cilium 逐个拆开讲了版本门槛和配置项，还记录了两次由社区 issue 暴露出来的故障。读完能拿到的是一份可对照执行的检查清单，以及一条重要提醒：这类迁移的难点不在 Kubernetes，而在它下面那层。

---

随着 CentOS 社区宣布 CentOS 停止维护，并给出服务终止的具体日期，我们把切换到新的容器操作系统提上了日程。基于迁移成本、过渡平滑度和维护难度等因素，我们选择了 RHEL 系列中的 AlmaLinux 作为替代方案。

*注意：AlmaLinux 只是 RHEL 生态中可选的替代方案之一。我们的选择基于自身的生产需求，未必适用于所有人。*

AlmaLinux 9 默认使用 cgroup v2，这一配置会影响部分底层组件，因此需要做一些适配与兼容工作。本文介绍把 Kubernetes 集群节点从 CentOS 迁移到 AlmaLinux 的最佳实践，其中涉及移除 dockershim 以及使用 cgroup v2 做节点资源管理。

## 为什么需要 Cgroup v2？

有效的资源管理是 Kubernetes 的关键能力，这涉及管理节点上有限的资源，例如 CPU、内存和存储。

`cgroups` 是 Linux 内核提供的一项能力，用于实现资源管理功能，例如限制 CPU 使用量或为运行中的进程设置内存上限。

当你使用 Kubernetes 的资源管理能力（例如为 Pod 和容器配置 requests 与 limits）时，Kubernetes 正是借助 cgroups 来落实你的资源请求与限制。

Linux 内核提供两个版本的 cgroups：cgroup v1 和 v2。

以下是我们根据调研对两个版本做的对比：

| 维度 | cgroup v1 | cgroup v2 |
|------|-----------|-----------|
| 可维护性 | systemd 社区计划在 2023 年底之后从 systemd 中移除对 cgroup v1 的支持 | 许多新发布的 Linux 发行版已默认切换到 cgroup v2 |
| 兼容性 | 支持 | 1. kubelet 等组件需要针对 cgroup v2 做适配；<br>2. 业务应用需要升级 JDK 版本，可通过替换基础镜像实现 |
| 层级结构 | 多套层级，实践中并不好用且复杂 | 单一统一层级（single unified hierarchy） |
| 资源分配管理 | 基础 | 资源分配管理更强、更动态：<br>· 不同类型内存分配（网络内存、内核内存等）统一记账<br>· 对 page cache 回写等非即时资源变更也记账<br>· 更安全地向容器委托子树 |
| 性能 | 支持多套层级带来了陡峭的代价 | 更好 |
| 可扩展性 | 看似提供了很高的灵活性，但实践中并不好用 | 提供很高的灵活性，并支持 PSI 等新特性 |
| 安全性 | 存在已知 CVE，例如 CVE-2022-0492、CVE-2021-4154 | 支持 rootless container |

cgroup v2 自 2016 年起就在 Linux 内核中开发，近几年在整个容器生态中已经成熟。随着 Kubernetes 1.25 发布，cgroup v2 支持已正式 GA（general availability）。

### 遇到了哪些问题？

#### Java 应用

[JDK-8146115](https://bugs.openjdk.org/browse/JDK-8146115) 为运行在 Docker 容器中的 JVM 增加了 HotSpot 运行时支持。当时 Docker 使用的是 cgroups v1，因此该运行时支持只包含 cgroup v1 控制器。

JDK-8230305 扩展了 [JDK-8146115](https://bugs.openjdk.org/browse/JDK-8146115) 的功能，使其也能检测 cgroups v2。也就是说，当且仅当 cgroups v2 统一层级可用时，才使用 cgroups v2 后端；否则回退到已有的 cgroups v1 容器支持。

需要的版本：jdk8u372、11.0.16、15 及更高版本。

#### Kubernetes

当时生产环境中的 Kubernetes 版本是 1.19，要让 kubelet 支持 cgroup v2 颇有挑战。在调研和筹备 Kubernetes 全面升级的同时，我们当前的重点是先让 kubelet 单独支持 cgroup v2。这条路径实现周期更短，同时为后续的全面升级打下基础。

要启用 cgroup v2 支持，需要对多个组件做调整：

1. **内核版本**：我们当时使用 5.15 内核，满足 cgroup v2 的最低要求（4.14）。但由于较早版本缺少 freezer 支持，建议使用 5.2 或更新版本。

2. **Systemd 与 Runc**：非常建议让 runc 使用 systemd cgroup driver（`runc –systemd-cgroup`），尽管这并非强制要求。为确保兼容性，建议使用 systemd 244 或更新版本，因为更老的版本不支持 `cpuset` 控制器的委托（delegation）。

3. **Kubelet**：kubelet 的厂商需要升级 runc 版本。当时对 cgroup v2 支持最完整的最新 runc 版本是 rc93。为尽量减少改动，我们选择 rc94，并修改 kubelet 代码在内部维护 runc rc94，这样可以合入必要的 cgroup v2 相关 PR。但 rc95 对 `cgroup.Manager` 接口做了较大改动，不符合最小改动原则。

metrics-server 通过 kubelet summary 等接口获取节点与 Pod 的资源使用信息，这些数据对基于资源伸缩的 Horizontal Pod Autoscaling（HPA）至关重要。为移除 dockershim，kubelet 应使用 systemd cgroup driver，并按此配置容器运行时。

```
--container-runtime=remote --container-runtime endpoint=unix:///run/containerd/containerd.sock
```

> 💡 **译注**：上面这条命令里的 `--container-runtime endpoint` 在原文中就是这么写的，实际 kubelet 参数应为 `--container-runtime-endpoint=unix:///run/containerd/containerd.sock`（带连字符），照抄会启动失败。另外 `--container-runtime=remote` 是移除 dockershim 后的固定取值——它告诉 kubelet「不要再走内置的 Docker 集成，去通过 CRI 调外部运行时」。

4. **Containerd**：从 1.4 版本起，containerd 支持 cgroup v2。我们已成功验证移除 dockershim，并在测试环境对业务做了充分测试。测试通过后，我们推进了生产环境的上线。与 kubelet 类似，containerd 同样需要 systemd cgroup driver。systemd cgroup driver 的配置如下：

```
[plugins."io.containerd.grpc.v1.cri".containerd.runtimes.runc]
  ...
  [plugins."io.containerd.grpc.v1.cri".containerd.runtimes.runc.options]
    SystemdCgroup = true
```

沙箱镜像（sandbox image）与 registry 的配置可按具体需求定制。

下图是把 requests / limits 一路落到 cgroup 的调用链，理解它有助于判断每个组件各自需要改什么：

{{< figure src="/images/posts/cncf/443-embracing-cgroup-v2-best-practices-for-migrating-kubernetes-clusters-to-almalinux/01-runtime-chain.svg" caption="kubelet 通过 CRI 调 containerd，containerd 经 OCI 调 runc，runc 以 systemd cgroup driver 请求 systemd 创建并委托 cgroup 子树，最终由内核执行限额。" >}}

#### Systemd 与 Cilium 的配合

高于 245 的 SystemD 版本会自动把所有网络接口的 `rp_filter` 值设为 1。这与 Cilium 冲突——Cilium 要求其接口上的 `rp_filter` 为 0，否则会导致节点外的 IPv4 流量中断。

因此，升级 SystemD 之前务必谨慎，Datadog 遭遇的故障就是一个重要警示。

2023 年 3 月 8 日 06:00 UTC，一次 systemd 安全更新被自动应用到若干虚拟机上，导致网络栈中一处潜在的不良交互（在 Ubuntu 22.04 上经由 systemd v249）在 `systemd-networkd` 重启时显现出来。具体来说，`systemd-networkd` 强行删除了由我们用于容器间通信的 Container Network Interface（CNI）插件（Cilium）所管理的路由，使受影响的节点离线。

此外，当容器运行时配置为 cgroup v2 时，Cilium agent Pod 会被部署在独立的 cgroup namespace 中。例如，支持 cgroup v2 的 Docker 容器运行时默认使用私有 cgroup namespace 模式。由于 cgroup namespace 的存在，Cilium Pod 看到的 cgroup 文件系统指向一个虚拟化的层级，而不是宿主机的 cgroup 根。结果就是 BPF 程序被挂载到了嵌套的 cgroup 根上，对其他 Pod 的 socket 负载均衡因此失效。为解决这一限制，Cilium 项目正在重新审视围绕 cgroup 层级所做的假设，以便在不同环境中启用 socket 负载均衡。

不用担心，这些问题已经被社区修复。

> 💡 **译注**：为什么一个 `rp_filter` 的默认值能搞挂整个节点？`rp_filter`（reverse path filter）是内核的源地址校验：包从某张网卡进来时，内核会反查「回这个源地址应该走哪张网卡」，如果不一致就丢包。Cilium 大量使用策略路由与 BPF 改写转发路径，回程路由往往与入向接口不匹配，所以它明确要求 `rp_filter=0`。systemd 245+ 出于安全加固把它默认改成 1，于是升级 systemd 就等于悄悄改了一条网络语义——这类「默认值变更」是操作系统迁移中最难预判的风险，也是建议先在离线业务上灰度的原因。

### 结论

在测试环境验证 cgroup V2 与移除 dockershim 的过程中，我们做了大量的适配与稳定性测试。长期分析显示，采用这条技术路线的收益远大于前期投入。按照计划，我们打算在生产环境中推广基于 Cgroup V2 的机器：先经过细致的测试与验证，再在生产环境逐步放量，从日志、大数据这类离线应用开始。

Cloud Native Computing Foundation 的旗舰大会将于 2023 年 9 月 26–28 日在中国上海举办，汇聚来自领先开源与云原生社区的采用者与技术专家。我们正在考虑向 KubeCon 2023 提交演讲提案，届时将有机会与参会者分享最新进展与洞察。

参考资料：

- <https://bugs.openjdk.org/browse/JDK-8230305>
- <https://kubernetes.io/blog/2022/08/31/cgroupv2-ga-1-25/>
- <https://www.kernel.org/doc/html/latest/admin-guide/cgroup-v2.html>
- <https://github.com/cilium/cilium/issues/10645>

---

## 总结

- **迁移的真正难点在 Kubernetes 之下**：内核、systemd、runc、containerd 四层各有版本门槛（4.14/5.2+、244+、rc93+、1.4+），漏掉任何一个都会在节点上线后才暴露。
- **不必一次升到最新**：Cilium 那两次事故说明「最小改动」是有价值的策略——作者刻意停留在 runc rc94 而不跟到 rc95，就是为了避开 `cgroup.Manager` 接口的大改。
- **默认值变更比新特性更危险**：systemd 245+ 把 `rp_filter` 改成 1、cgroup v2 下运行时默认私有 cgroup namespace，都是「你没改配置但行为变了」，升级前应逐项核对这类默认值。
- **Java 应用要单独排期**：JDK 版本不够时，cgroup v2 下 JVM 读不到正确的内存上限，容器里会出现「limit 设了但 JVM 看到的是宿主机内存」的老问题，替换基础镜像通常是最快的修法。
- **灰度顺序建议**：先离线（日志、大数据）再在线，先单节点再整批；cgroup v2 与 overlayfs、HPA 指标采集的交互建议在灰度阶段专门验证。

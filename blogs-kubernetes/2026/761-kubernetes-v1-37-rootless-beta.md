# Kubernetes v1.37：KubeletInUserNamespace（又称 Rootless 模式）晋升 Beta

> 原文标题：Kubernetes v1.37: KubeletInUserNamespace (aka Rootless mode) Graduates to Beta
> 原文链接：https://kubernetes.io/blog/2026/09/04/kubernetes-v1-37-rootless-beta/
> 发布日期：2026-09-04
> 原文作者：Akihiro Suda（NTT）

---

## 核心要点

- Kubernetes v1.37 把 `KubeletInUserNamespace` 特性门控晋升 Beta，并为所有节点组件（kubelet、CRI/OCI runtime、CNI 插件、kube-proxy）提供**以非 root 用户运行**的能力，靠的是 Linux user namespace。
- 该门控**默认开启**，但开启门控本身不会把 kubelet 塞进 user namespace，因此现有「rootful」集群行为不变。
- 它不是 `UserNamespacesSupport`（`hostUsers: false`，v1.36 GA）：后者把 **Pod** 放进 user namespace，前者把**节点组件**放进 user namespace。两者不冲突，可叠加实现 Kubernetes-in-Kubernetes，无需 `privileged: true`。
- `kubectl get nodes -o yaml` 新增 `runningInUserNamespace` 字段，管理员可据此打标签或污点，避免把需要真 root 的工作负载（如某些 CNI 安装器）调度到 rootless 节点。
- user namespace 必须在 Kubernetes 之外创建——例如用 rootless Docker 准备好命名空间，再在里面跑 kind / minikube / Usernetes / k3s。
- user namespace **不能**缓解内核本身的漏洞，仍需配合 seccomp 等传统加固手段。

## 导读

节点组件（kubelet、CRI-O、runc、CNI、kube-proxy）历史上出过多次容器逃逸漏洞，一旦被利用就是宿主机上的完整 root——从 2018 年的 `gitRepo` 到 2025 年的 runc 提权，这条链子一直没断。Rootless 模式的思路很直接：让这些组件整体跑进一个 user namespace，把逃逸的后果限制在一个普通非 root 账号内。这个过程从 2018 年的实验开始，2021 年作为 Alpha 进入 v1.22，到 v1.37 默认开启。文章解释了为什么这层隔离值得上生产、它和 Pod 级 user namespace 的区别、怎么用 kind / minikube / Usernetes / k3s 实际跑起来，以及它不能解决什么。

---

Kubernetes v1.37 把 `KubeletInUserNamespace` 特性门控晋升到 beta。启用该特性后，所有节点组件（kubelet、CRI 与 OCI runtime、CNI 插件、kube-proxy）都可以借助 [Linux user namespace](https://man7.org/linux/man-pages/man7/user_namespaces.7.html) 以宿主机上的非 root 用户运行。这项技术也被称为 *rootless 模式*。相关工作始于 2018 年的一次实验，并在 Kubernetes v1.22（2021）作为 alpha 特性合入（Kubernetes 增强提案 [KEP-2033](https://www.kubernetes.dev/resources/keps/2033/)）。

这项特性不应与[面向 Pod 的 user namespace](https://kubernetes.io/docs/concepts/workloads/pods/user-namespaces/) 混淆（即 `hostUsers: false` 配合 `UserNamespacesSupport` 特性门控，自 v1.36 起 GA）：后者把 **Pod** 放进 user namespace，但节点组件仍以 root 运行。这两项特性并不冲突。更进一步，它们可以组合起来，在不依赖完整 `privileged: true` 的情况下实现 Kubernetes 套 Kubernetes。

## 为什么要把节点组件跑在 user namespace 里？

因为节点组件历史上存在容器逃逸漏洞，被利用后可能拿到宿主机上的完整 root 权限。

此类漏洞的例子包括：

- [CVE-2022-0811](https://nvd.nist.gov/vuln/detail/CVE-2022-0811)（"cr8escape"）：CRI-O 可被诱导设置任意的 sysctl，例如 `kernel.core_pattern`，从而在宿主机上以 root 执行任意代码
- [CVE-2023-27561](https://nvd.nist.gov/vuln/detail/CVE-2023-27561)：runc 可被诱导通过卷挂载竞态绕过容器的 masked paths，暴露宿主机的 procfs 文件（这是 CVE-2019-19921 的回归）
- [CVE-2024-10220](https://nvd.nist.gov/vuln/detail/CVE-2024-10220)：kubelet 可被诱导通过 `gitRepo` 卷以 root 执行任意命令（`gitRepo` 卷在 2018 年也有过类似的漏洞，[CVE-2018-11235](https://nvd.nist.gov/vuln/detail/CVE-2018-11235)）
- [CVE-2025-31133](https://nvd.nist.gov/vuln/detail/CVE-2025-31133)：runc 可被诱导 bind-mount 攻击者控制的路径，并写入宿主机的 procfs 文件，例如 `/proc/sysrq-trigger` 与 `/proc/sys/kernel/core_pattern`
- [CVE-2026-53488](https://nvd.nist.gov/vuln/detail/CVE-2026-53488)：containerd 可被诱导在宿主机上执行任意命令，途径是容器镜像里精心构造的 label

把节点组件跑在 user namespace 里之后，潜在的破坏范围就被限制在非 root 用户的账号之内。尤其值得注意的是，攻击者无法再通过修改内核、boot loader 或固件来隐藏自己的入侵痕迹。

但仍需指出：user namespace 对缓解**内核自身**的漏洞并不有效。user namespace 应当与 [seccomp](https://kubernetes.io/docs/tutorials/security/seccomp/) 这类传统加固措施配合使用，以阻止容器发起不必要的系统调用。

> 💡 **译注**：这是 rootless 模式最容易被误解的一点。user namespace 只改变「谁能做什么」的身份映射，它不改变内核代码；一个能打穿内核的漏洞，在 namespace 内同样能打穿。它真正消除的是「一次小失误直接等于宿主机 root」这层放大效应——攻击者即使拿到 namespace 内的 fake root，也改不了内核、boot loader 和固件，痕迹藏不住。这也解释了为什么文章反复强调要叠加 seccomp：隔离的是身份，不是内核攻击面。

### 使用场景

- **生产集群**：缓解潜在的容器逃逸漏洞。
- **共享机器（例如 HPC）**：用户无需向机器管理员索要 root 权限就能部署 Kubernetes，也不会因误操作破坏其他用户的环境。
- **笔记本电脑**：防止本地集群误改宿主机的系统配置，例如用于 VPN 的宿主机 iptables 规则。
- **AI sandbox**：Kubernetes 应用开发者可以创建一个专用本地账号，用来运行 AI coding agent 和一个测试 Kubernetes 集群。当 agent 被互联网上的恶意信息欺骗时，这套配置能防止它破坏宿主机。
- **Kubernetes-in-Kubernetes**：嵌套集群可以作为 user namespace pod（`hostUsers: false`）运行在父集群里，从而比 Kubernetes API 的 namespace 更严格地隔离工作负载。
- **引导（Bootstrapping）**：可以用一个临时的无特权集群来引导真正的集群，例如配合 Cluster API。

## 它是怎么工作的？

Linux 内核的 *user namespace* 把宿主机上的一个非 root 用户（例如 UID 1000）映射成 namespace 内部的 *fake root* 用户。UID 0 的权限被限制在 namespace 内部。对节点组件的大多数任务来说，fake root 已经够用：挂载卷、创建 cgroup、配置 Pod 的网络 namespace。不过它仍然带有一些[注意事项](https://www.kubernetes.dev/resources/keps/2033/#notesconstraintscaveats-optional)，可能破坏与特定 CNI、CSI 驱动的兼容性。

下图是这层身份映射的结构：

![宿主机上真实的 UID 1000 在 user namespace 内被映射成 UID 0，节点组件看到的「root」只是这份映射的产物；一旦发生逃逸，攻击者落回的是宿主机的普通账号，而不是宿主机的 root。](/images/posts/kubernetes/761-kubernetes-v1-37-rootless-beta/01-userns-layers.svg)

user namespace 必须在 Kubernetes 之外创建。例如可以用 [Rootless](https://docs.docker.com/engine/security/rootless/) Docker 准备好 Kubernetes 运行于其中的 user namespace。

`KubeletInUserNamespace` 特性门控本身相当「无聊」：它基本上只是让 kubelet 忽略两类权限错误——[设置某些 sysctl 值](https://github.com/kubernetes/kubernetes/blob/v1.37.0-beta.0/pkg/kubelet/cm/container_manager_linux.go#L499-L517)时（例如 `vm.overcommit_memory` 与 `kernel.panic`），以及[通过 `/dev/kmsg` 监听内核消息](https://github.com/kubernetes/kubernetes/blob/v1.37.0-beta.0/pkg/kubelet/kubelet.go#L586-L601)时。

更多信息见[以非 root 用户运行 Kubernetes 节点组件](https://kubernetes.io/docs/tasks/administer-cluster/kubelet-in-userns/)。

## 从 Alpha 到 Beta 改了什么？

- `KubeletInUserNamespace` 特性门控现在默认开启。开启门控并不会自动把 kubelet 放进 user namespace，所以现有的「rootful」集群没有任何变化。
- `kubectl get nodes -o yaml` 现在会通过 [`runningInUserNamespace`](https://pkg.go.dev/k8s.io/api/core/v1#NodeSystemInfo) 属性报告节点是否运行在 user namespace 中。集群管理员可以用这个属性设置节点标签或污点，避免把需要真 root 权限的工作负载（例如某些 CNI 插件安装器）调度到 rootless 节点上。
- 在 Kubernetes 自身的 CI/CD 测试中，节点一致性端到端测试现在会跑在 rootless 集群上（[ci-kubernetes-e2e-kind-rootless](https://prow.k8s.io/job-history/gs/kubernetes-ci-logs/logs/ci-kubernetes-e2e-kind-rootless)）。

除特性门控本身的晋升之外，还有若干相关改进：

- **Linux 内核 v6.3（2023）**：新增 [idmapped tmpfs](https://kernelnewbies.org/Linux_6.3) 支持。
- **Kubernetes v1.33（2025）**：默认开启 [`UserNamespacesSupport`](https://kubernetes.io/docs/concepts/workloads/pods/user-namespaces/) 特性门控，使得无需额外配置就能创建 user namespace pod（`hostUsers: false`）。
- **containerd v2.1（2025）**：新增[可写 cgroup](https://github.com/containerd/containerd/releases/tag/v2.1.0) 支持。

有了这些改进，启用了 `KubeletInUserNamespace` 的 Kubernetes 集群现在可以嵌套在 `hostUsers: false`（`UserNamespacesSupport`）的 Kubernetes Pod 里。

下图对比了两项特性各自把谁放进 namespace：

![左侧只用 UserNamespacesSupport：Pod 在 user namespace 里，节点组件仍是宿主机 root。右侧叠加 KubeletInUserNamespace：kubelet、runtime、CNI、kube-proxy 也进了 namespace，于是整个嵌套集群都不再需要 privileged: true。](/images/posts/kubernetes/761-kubernetes-v1-37-rootless-beta/02-two-features.svg)

## 怎么用

### kind

最省事的方式是用 [kind](https://kind.sigs.k8s.io/)（Kubernetes SIG Testing 的项目）在 rootless Docker、rootless nerdctl 或 rootless Podman 里跑一个 Kubernetes 集群：

```
# Example using Docker
dockerd-rootless-setuptool.sh install
kind create cluster
```

视宿主机配置而定，你可能还需要为 systemd、内核模块、sysctl 等做额外配置。

更多信息见 [Docker 文档](https://docs.docker.com/engine/security/rootless/)与 [kind 文档](https://kind.sigs.k8s.io/docs/user/rootless/)。

### minikube

[minikube](https://minikube.sigs.k8s.io/docs/)（Kubernetes SIG Cluster Lifecycle 的项目）同样支持在 rootless Docker 或 rootless Podman 里运行 Kubernetes 集群：

```
dockerd-rootless-setuptool.sh install
minikube start --driver=docker
```

更多信息见 [minikube 文档](https://minikube.sigs.k8s.io/docs/drivers/docker/)。

### Usernetes

[Usernetes](https://github.com/rootless-containers/usernetes)（第三方项目）是一个 rootless Kubernetes 发行版，由本文作者维护。该项目始于 2018 年，`KubeletInUserNamespace` 特性门控最早就来自这里。

与 kind、minikube 不同，Usernetes 支持创建由多个 rootless Docker / Podman / nerdctl 节点组成的集群，节点之间通过 VXLAN 互联（借助 Flannel CNI 插件）。

Usernetes 还以实验形式支持 [Kubernetes-in-Kubernetes](https://github.com/rootless-containers/usernetes/tree/master/kubernetes) 模式。

### k3s

[k3s](https://k3s.io)（CNCF Sandbox 项目）也支持 [rootless 模式](https://docs.k3s.io/advanced#running-rootless-servers-experimental)。与 kind、minikube 以及当前一代 Usernetes 不同的是，rootless k3s 并不依赖 rootless Docker 这样的外部 runtime。

## 接下来

取决于反馈与采纳情况，Kubernetes 项目计划在未来版本把该特性晋升到 General Availability（GA）。如果你对这项特性有反馈，请在 [kubernetes/kubernetes](https://github.com/kubernetes/kubernetes) 仓库开一个 issue。

项目还在讨论若干可能有助于借助该特性简化 Kubernetes-in-Kubernetes 的 Kubernetes 增强提案：

- [KEP-5474：为非特权容器启用可写 cgroup](https://www.kubernetes.dev/resources/keps/5474/)
- [KEP-5714：允许指定是否 unshare cgroup namespace](https://www.kubernetes.dev/resources/keps/5714)

## 参与进来

我们始终欢迎新的贡献者。如果你想参与，可以加入[节点特别兴趣小组](https://www.kubernetes.dev/community/community-groups/sigs/node/)（SIG Node）。

如果你想分享反馈，可以在我们的[公开 Slack 频道](https://kubernetes.slack.com/messages/sig-node)留言（需要邀请的话访问 <https://slack.k8s.io/>）。

特别感谢所有参与设计并实现该特性的人，包括但不限于（按字母序）：

- Bing Hongtao（[HirazawaUi](https://github.com/HirazawaUi)）
- Jordan Liggitt（[liggitt](https://github.com/liggitt)）
- Sergey Kanzhelev（[SergeyKanzhelev](https://github.com/SergeyKanzhelev)）
- Tim Hockin（[thockin](https://github.com/thockin)）

---

## 总结

- **保护的是节点组件而不是 Pod**：rootless 模式的收益在于「kubelet / runtime / CNI 被攻破之后拿不到宿主机 root」。如果你的威胁模型是「不受信任的租户容器」，该看的是 Pod 级 user namespace、seccomp 与 Pod Security，而不是这个门控。
- **默认开启但默认不生效**：门控只让 kubelet 忽略两类权限错误，进入 namespace 的动作得你自己做（rootless Docker / Podman / nerdctl）。所以升级到 1.37 不会改变任何现有集群行为。
- **`runningInUserNamespace` 是运维落点**：混部 rootless 与 rootful 节点时，用它打标签或污点，把需要真 root 的 DaemonSet（某些 CNI、CSI 安装器）钉在 rootful 节点上，是最省心的做法。
- **兼容性看 CNI / CSI**：KEP 里明确列了注意事项，特定驱动可能在 fake root 下不工作。上生产前先在目标节点上跑一遍你的 CNI 与 CSI 插件，别假设 conformance 过了就万事大吉。
- **它不防内核漏洞**：user namespace 限制的是身份与影响半径，不是内核攻击面。把它当作「纵深防御的一层」，与 seccomp、只读根文件系统、最小能力集一起用。
- **与 Pod 级 user namespace 叠加才有嵌套集群**：`KubeletInUserNamespace` + `hostUsers: false` 才能做到 Kubernetes-in-Kubernetes 且不需要 `privileged: true`；这也正是内核对 idmapped tmpfs、containerd 对可写 cgroup 的支持为何重要。

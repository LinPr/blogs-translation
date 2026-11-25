# Containerd 为 Kubernetes 带来更多容器运行时选择

> 原文标题：Containerd Brings More Container Runtime Options for Kubernetes
> 原文链接：https://kubernetes.io/blog/2017/11/containerd-container-runtime-options-kubernetes/
> 发布日期：2017-11-02
> 原文作者：Lantao Liu (Google), Mike Brown (IBM)

---

## 核心要点

- `cri-containerd` v1.0.0-alpha.0 于 2017 年 9 月 25 日发布，功能完整、支持全部 Kubernetes 特性，CRI validation 测试与常规 node e2e 测试全部通过。
- 装上 cri-containerd 后，节点上可以不装 Docker，直接用 containerd 作为底层运行时跑 Kubernetes 集群。
- containerd 是 OCI 兼容的核心容器运行时，2017 年 3 月捐赠给 CNCF，当时最新版本为 1.0.0-beta.1；相比 Docker 它刻意缩小范围，只做容器生命周期与镜像管理。
- 职责边界很明确：网络交给 CNI、卷交给 Kubernetes、持久化日志交给 Kubernetes，containerd 把这三项都标为 Out。
- 对比 dockershim，cri-containerd 去掉了 dockerd 这一跳，链路更短，因此更稳定、更高效。

## 导读

这是一篇典型的「新运行时接入」公告，但它的价值不在版本号，而在那张职责划分表：containerd 明确列出哪些能力它**不做**，以及为什么不做。理解这一点，才能明白为什么 CRI 要把「运行时」和「镜像」拆成两个服务、为什么 Pod 需要 pause 容器、为什么网络和卷必须由 Kubernetes 自己管。文中的单容器 Pod 创建流程是全篇最实用的部分，七步走完，你就知道一次 `kubectl run` 在节点上到底发生了什么。

---

*更新：Kubernetes 通过 `dockershim` 对 Docker 的支持现已废弃。更多信息请阅读[废弃公告](/blog/2020/12/08/kubernetes-1-20-release-announcement/#dockershim-deprecation)。你也可以通过专门的 [GitHub issue](https://github.com/kubernetes/kubernetes/issues/106917) 参与讨论。*

**容器运行时**（container runtime）是在节点上执行容器、管理容器镜像的软件。今天最广为人知的容器运行时是 [Docker](https://www.docker.com/)，但生态里还有别的选择，例如 [rkt](https://coreos.com/rkt/)、[containerd](https://containerd.io/) 和 [lxd](https://linuxcontainers.org/lxd/)。在生产环境的 Kubernetes 里，Docker 是迄今为止最常见的容器运行时，但 Docker 那个更小的「后代」——containerd——可能是个更好的选择。这篇文章讲的就是如何把 containerd 用在 Kubernetes 上。

Kubernetes 1.5 引入了一个名为 [Container Runtime Interface (CRI)](https://kubernetes.io/blog/2016/12/container-runtime-interface-cri-in-kubernetes) 的内部插件 API，用来方便地接入不同的容器运行时。CRI 让 Kubernetes 无需重新编译就能使用多种容器运行时。理论上，只要某个容器运行时实现了 CRI，Kubernetes 就能用它来管理 Pod、容器和容器镜像。

过去 6 个月里，来自 Google、Docker、IBM、中兴和浙江大学的工程师一直在为 containerd 实现 CRI。这个项目叫 [cri-containerd](https://github.com/kubernetes-incubator/cri-containerd)，其[功能完整的 v1.0.0-alpha.0 版本](https://github.com/kubernetes-incubator/cri-containerd/releases/tag/v1.0.0-alpha.0)已于 2017 年 9 月 25 日发布。借助 cri-containerd，用户可以在不安装 Docker 的情况下，用 containerd 作为底层运行时来运行 Kubernetes 集群。

## containerd

[Containerd](https://containerd.io/) 是一个 [OCI](https://www.opencontainers.org/) 兼容的核心容器运行时，设计目标是嵌入到更大的系统中。它只提供执行容器、管理节点上镜像所需的最小功能集。它由 Docker Inc. 发起，并于 2017 年 3 月[捐赠给 CNCF](https://www.cncf.io/announcement/2017/03/29/containerd-joins-cloud-native-computing-foundation/)。Docker engine 本身就构建在早期版本的 containerd 之上，并且很快就会更新到最新版本。Containerd 已接近功能完整的稳定版，目前可以拿到 [1.0.0-beta.1](https://github.com/containerd/containerd/releases/tag/v1.0.0-beta.1)。

Containerd 的范围比 Docker 小得多，它提供 golang 客户端 API，更专注于「可被嵌入」这件事。范围更小意味着代码库更小，长期维护和支持起来更容易，这恰好匹配 Kubernetes 的需求，如下表所示：

|  | Containerd 范围（纳入/排除） | Kubernetes 的要求 |
| --- | --- | --- |
| 容器生命周期管理 | 纳入 | 容器的创建/启动/停止/删除/列举/检查（✔️） |
| 镜像管理 | 纳入 | 拉取/列举/检查（✔️） |
| 网络 | 排除。不提供具体的网络方案。用户可以自行创建 network namespace，把容器放进去。 | Kubernetes 的网络处理对象是 Pod 而不是容器，所以容器运行时不应该提供那些不满足需求的复杂网络方案。（✔️） |
| 卷 | 排除。不做卷管理。用户可以自行设置 host path 并挂载进容器。 | 卷由 Kubernetes 管理。容器运行时不应该提供可能与 Kubernetes 冲突的内部卷管理。（✔️） |
| 持久化容器日志 | 排除。不持久化容器日志。容器的 STDIO 以 FIFO 形式提供，可按需重定向或加工。 | Kubernetes 对持久化容器日志有具体要求，例如格式和路径等。容器运行时不应该持久化一份 Kubernetes 无法管理的容器日志。（✔️） |
| 指标 | 纳入。Containerd 作为 API 的一部分提供容器与快照指标。 | Kubernetes 期望容器运行时提供容器指标（CPU、内存、可写层大小等）以及镜像文件系统占用（磁盘、inode 使用量等）。（✔️） |
| 总体而言，从技术角度看，containerd 是 Kubernetes 一个非常好的备选容器运行时。 |  |  |

## cri-containerd

[Cri-containerd](https://github.com/kubernetes-incubator/cri-containerd) 就是干这个的：containerd 的 CRI 实现。它和 Kubelet、containerd 运行在同一个节点上。cri-containerd 夹在 Kubernetes 与 containerd 之间，处理来自 Kubelet 的所有 CRI 服务请求，并借助 containerd 管理容器和容器镜像。cri-containerd 处理这些服务请求的方式，一部分是组装出 containerd 的服务请求，同时补充足够多的额外功能来满足 CRI 的要求。

与当前的 Docker CRI 实现（[dockershim](https://github.com/kubernetes/kubernetes/tree/master/pkg/kubelet/dockershim)）相比，cri-containerd 消除了栈中多余的一跳，让整个栈更稳定、更高效。

{{< figure src="/images/posts/kubernetes/180-containerd-container-runtime-options-kubernetes/01-cri-stack-compare.svg"
    caption="两条 CRI 实现路径：dockershim 要经过 dockerd 再落到 containerd，cri-containerd 直接对接 containerd，少一层转发。" >}}

## 架构

Cri-containerd 用 containerd 管理完整的容器生命周期与所有容器镜像。此外，cri-containerd 还通过 [CNI](https://github.com/containernetworking/cni)（另一个 CNCF 项目）管理 Pod 网络。

下面用一个例子演示在 Kubelet 创建单容器 Pod 时，cri-containerd 是如何工作的：

1. Kubelet 通过 CRI runtime service API 调用 cri-containerd 来创建 Pod；
2. cri-containerd 使用 containerd 创建并启动一个特殊的 [pause 容器](https://www.ianlewis.org/en/almighty-pause-container)（即 *sandbox 容器*），并把这个容器放进 Pod 的 cgroups 和 namespace（为简洁起见，步骤有省略）；
3. cri-containerd 通过 CNI 配置 Pod 的网络命名空间；
4. 随后 Kubelet 通过 CRI image service API 调用 cri-containerd，拉取应用容器镜像；
5. 如果节点上不存在该镜像，cri-containerd 进一步用 containerd 拉取镜像；
6. 接着 Kubelet 通过 CRI runtime service API 调用 cri-containerd，用拉取到的镜像在 Pod 内创建并启动应用容器；
7. 最后 cri-containerd 调用 containerd 创建应用容器，把它放进 Pod 的 cgroups 和 namespace，然后启动这个新的应用容器。

走完这些步骤，一个 Pod 及其对应的应用容器就创建并运行起来了。

{{< figure src="/images/posts/kubernetes/180-containerd-container-runtime-options-kubernetes/02-pod-create-path.svg"
    caption="Pod 创建时的调用链：Kubelet 只认 CRI，cri-containerd 负责翻译成 containerd 请求，最后由 runc 真正拉起进程。" >}}

> 💡 **译注**：这里值得讲清「为什么是 CRI，而不是直接调 Docker API」。Docker 的 API 语义单位是 **container**，而 Kubernetes 的调度、网络、存储单位是 **Pod**——一个 Pod 里的多个容器要共享 network namespace 和 cgroups。为了让这层语义对得上，CRI 特意把 Pod 抽象成 `PodSandbox`：先创建一个 pause 容器占住 namespace，再把业务容器「塞」进去。同时 CRI 把 image service 和 runtime service 拆成两个独立接口，这样镜像拉取可以独立限流、独立重试，也允许不同运行时复用同一套镜像服务。正因为有这层抽象，dockershim 才能被整体替换掉，而 Kubelet 侧一行代码都不用改。

## 状态

Cri-containerd v1.0.0-alpha.0 于 2017 年 9 月 25 日发布。

它功能完整，支持所有 Kubernetes 特性。

所有 [CRI validation 测试](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-node/cri-validation.md)都已通过。（CRI validation 是一个测试框架，用于验证某个 CRI 实现是否满足 Kubernetes 期望的全部要求。）

所有常规 [node e2e 测试](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-testing/e2e-tests.md)都已通过。（这是 Kubernetes 用于测试节点级功能的测试框架，例如管理 Pod、挂载卷等。）

想了解更多关于 v1.0.0-alpha.0 版本的信息，见[项目仓库](https://github.com/kubernetes-incubator/cri-containerd/releases/tag/v1.0.0-alpha.0)。

## 上手试用

多节点集群的安装器，以及使用 ansible 和 kubeadm 的启动步骤，见[这个仓库链接](https://github.com/kubernetes-incubator/cri-containerd/blob/master/contrib/ansible/README.md)。

在 Google Cloud 上从零创建集群，见 [Kubernetes the Hard Way](https://github.com/kelseyhightower/kubernetes-the-hard-way)。

从发布 tarball 自定义安装，见[这个仓库链接](https://github.com/kubernetes-incubator/cri-containerd/blob/master/docs/installation.md)。

在本地 VM 上用 LinuxKit 安装，见[这个仓库链接](https://github.com/linuxkit/linuxkit/tree/master/projects/kubernetes)。

## 下一步

接下来的重点是把稳定性和易用性做好。

- 稳定性：

  - 在 Ubuntu、COS（[Container-Optimized OS](https://cloud.google.com/container-optimized-os/docs/)）等各种操作系统发行版上，于 Kubernetes 测试基础设施中建立一整套 Kubernetes 集成测试。
  - 积极修复任何测试失败以及用户报告的其它问题。
- 易用性：

  - 改进 [*crictl*](https://github.com/kubernetes-incubator/cri-tools/blob/master/docs/crictl.md) 的用户体验。Crictl 是一个适用于所有 CRI 容器运行时的便携命令行工具，目标是让调试和开发场景用起来更顺手。
  - 把 cri-containerd 集成进 [*kube-up.sh*](/docs/getting-started-guides/gce/)，帮助用户用 cri-containerd 加 containerd 拉起生产级的 Kubernetes 集群。
  - 改进面向用户和管理员的文档。

计划在 2017 年底发布 v1.0.0-beta.0。

## 参与贡献

Cri-containerd 是一个 Kubernetes incubator 项目，仓库位于 <https://github.com/kubernetes-incubator/cri-containerd>。欢迎任何形式的贡献：想法、issue 和/或修复。贡献者可以从[开发者上手指南](https://github.com/kubernetes-incubator/cri-containerd#getting-started-for-developers)开始。

## 社区

Cri-containerd 由 Kubernetes SIG-Node 社区开发和维护。我们很希望听到你的反馈。加入社区的方式：

- [sig-node 社区站点](https://github.com/kubernetes/community/tree/master/sig-node)
- Slack：Kubernetes 的 #sig-node 频道（[kubernetes.slack.com](http://kubernetes.slack.com/)）
- 邮件列表：<https://groups.google.com/forum/#!forum/kubernetes-sig-node>

---

## 总结

1. **cri-containerd 的意义不是「又一个运行时」，而是证明了 CRI 这层抽象真的可替换**。同一套 kubelet 代码，换掉下面一层实现即可，节点上不再需要 Docker。
2. **containerd 刻意做小是设计选择，不是能力缺失**。网络、卷、日志三项主动标为 Out，原因是 Pod 层面的语义由 Kubernetes 定义；运行时如果自己实现一套，就会和 kubelet 抢控制权。
3. **「少一跳」在稳定性上是实打实的收益**。dockershim 路径要经过 dockerd，多一个 daemon 就多一处故障域与状态同步点；cri-containerd 直接走 containerd，问题定位链条更短。
4. **pause 容器是理解 Pod 的钥匙**。Pod 之所以能让多个容器共享网络，是因为先有一个不干活的沙箱容器占住了 namespace，业务容器再加入——这也是 CRI 里 `PodSandbox` 这个命名的由来。
5. **2017 年的版本号要按当时看**。当时 cri-containerd 还是 alpha，containerd 还在 beta；后来 dockershim 在 Kubernetes 1.20 被标记废弃并最终移除，本文开头那段更新说明正是这段历史的注脚。

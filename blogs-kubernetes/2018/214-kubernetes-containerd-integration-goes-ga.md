# Kubernetes 的 containerd 集成正式 GA

> 原文标题：Kubernetes Containerd Integration Goes GA
> 原文链接：https://kubernetes.io/blog/2018/05/24/kubernetes-containerd-integration-goes-ga/
> 发布日期：2018-05-24

---

## 核心要点

- Kubernetes 与 containerd 的集成从 alpha 走到 **GA**：containerd 1.1 可直接作为生产集群的容器运行时，配合 Kubernetes 1.10 及以上版本，支持全部 Kubernetes 特性。
- 架构演进的核心是「减少一跳」：containerd 1.0 时代的独立守护进程 `cri-containerd` 通过 gRPC 与 containerd 通信；1.1 把它重构成内置的 **CRI plugin**，改为直接函数调用，又消掉一次 gRPC 往返。
- 性能上对比 Docker 18.03 CE（走 dockershim），containerd 1.1 集成的 kubelet CPU 占用低 **30.89%**、容器运行时 CPU 低 **68.13%**、kubelet RSS 低 **11.30%**、运行时 RSS 低 **12.78%**。
- 排障 CLI 从 `docker` 换成 **`crictl`**：它面向 Kubernetes 概念（`crictl pods` / `crictl ps` 分开列 Pod 与业务容器），能跨所有 CRI 兼容运行时一致工作，但不提供 `docker build`、`docker network` 这类与节点排障无关或可能破坏系统的命令。
- 换用 containerd **不等于弃用 Docker Engine**：Docker CE 下一版本本身就用 containerd 1.1，同一节点上 kubelet 与 Docker Engine 可共享同一个 containerd，靠 containerd 的 namespace 机制彼此隔离。

## 导读

2017 年 11 月 containerd 集成还是 alpha，半年后它 GA 了。这篇文章的价值不在「宣布可用」，而在把两次架构演进讲清楚：为什么 1.0 要单独跑一个 `cri-containerd` 守护进程、为什么 1.1 宁可把它塞回 containerd 里做成 CRI plugin——答案都是「栈上每多一跳，稳定性和可部署性就少一分」。文章还给了 105 Pod 稳态下的 CPU/内存对比数据，并解释了为什么运维应该改用 `crictl` 而不是 `docker`。最后一节专门回答那个高频误解：用 containerd 之后还要不要 Docker。

---

在之前的一篇博客 [Containerd Brings More Container Runtime Options for Kubernetes](https://kubernetes.io/blog/2017/11/containerd-container-runtime-options-kubernetes) 中，我们介绍了 Kubernetes containerd 集成的 alpha 版本。又经过 6 个月的开发，与 containerd 的集成现在正式 GA 了！你现在就可以把 [containerd 1.1](https://github.com/containerd/containerd/releases/tag/v1.1.0) 用作生产 Kubernetes 集群的容器运行时。

containerd 1.1 可与 Kubernetes 1.10 及以上版本配合工作，并支持所有 Kubernetes 特性。在 Kubernetes 测试基础设施中，containerd 集成在 [Google Cloud Platform](https://cloud.google.com/) 上的测试覆盖率现在已与 Docker 集成相当（参见：[测试看板](https://k8s-testgrid.appspot.com/sig-node-containerd)）。

*我们非常高兴看到 containerd 迅速成长到这个重要里程碑。阿里云从第一天起就在积极使用 containerd，它对简洁性与健壮性的强调，使它成为我们 Serverless Kubernetes 产品中完美的容器引擎，而该产品对性能和稳定性要求极高。毫无疑问，containerd 将成为容器时代的核心引擎，并持续推动创新向前。*

*—— 阿里云资深工程师 Xinwei*

## 架构改进

Kubernetes 的 containerd 集成架构演进过两次。每一次演进都让这套栈更稳定、更高效。

### containerd 1.0 —— CRI-Containerd（已停止维护）

在 containerd 1.0 中，需要在 kubelet 与 containerd 之间运行一个名为 `cri-containerd` 的守护进程。`cri-containerd` 处理来自 kubelet 的 [Container Runtime Interface（CRI）](https://kubernetes.io/blog/2016/12/container-runtime-interface-cri-in-kubernetes/) 服务请求，并使用 containerd 相应地管理容器与容器镜像。与 Docker 的 CRI 实现（[dockershim](https://github.com/kubernetes/kubernetes/tree/v1.10.2/pkg/kubelet/dockershim)）相比，这已经消掉了栈上额外的一跳。

然而，`cri-containerd` 与 containerd 1.0 仍然是两个不同的守护进程，通过 gRPC 交互。链路里多出来的这个守护进程，让用户更难理解和部署，也引入了不必要的通信开销。

### containerd 1.1 —— CRI Plugin（当前方案）

在 containerd 1.1 中，`cri-containerd` 守护进程被重构为 containerd 的一个 CRI plugin。该 CRI plugin 内置在 containerd 1.1 中，并默认启用。与 `cri-containerd` 不同，CRI plugin 通过直接函数调用与 containerd 交互。新架构让集成更稳定、更高效，并消掉了栈上的又一次 gRPC 跳转。用户现在可以直接用 containerd 1.1 配合 Kubernetes，不再需要 `cri-containerd` 守护进程。

> 💡 **译注**：为什么「少一跳 gRPC」值得单独开一节讲？因为在容器运行时这条链路上，每一跳都同时意味着三件事：一次 protobuf 序列化/反序列化、一个需要独立部署与升级的进程、以及一个额外的故障域。以 `cri-containerd` 为例，它作为独立 daemon 意味着节点上多一个 systemd unit 要保活，多一个 socket 要连，kubelet 的请求要多走一次「Cri-containerd → containerd」的反序列化。改成进程内直接函数调用后，这三项成本同时消失，而且插件版本跟随 containerd 版本走，不再出现「运行时升了但中间件没升」的错配。

下图对比两代集成的调用链：

{{< figure src="/images/posts/kubernetes/214-kubernetes-containerd-integration-goes-ga/01-architecture.svg"
    caption="containerd 1.0 需要额外的 cri-containerd 守护进程并经 gRPC 通信；1.1 把它变成内置 CRI plugin，改为直接函数调用，链路少一个进程与一次 gRPC 往返。" >}}

## 性能

提升性能是 containerd 1.1 发布的重点之一。性能优化覆盖 Pod 启动延迟与守护进程资源占用两个方面。

以下结果是 containerd 1.1 与 Docker 18.03 CE 的对比。containerd 1.1 集成使用 containerd 内置的 CRI plugin；Docker 18.03 CE 集成则使用 dockershim。

这些结果由 Kubernetes 节点性能基准测试生成，该基准是 [Kubernetes node e2e test](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-testing/e2e-tests.md) 的一部分。大部分 containerd 的基准数据可在[节点性能看板](http://node-perf-dash.k8s.io/)上公开获取。

### Pod 启动延迟

「105 个 Pod 批量启动基准」的结果显示，containerd 1.1 集成比走 dockershim 的 Docker 18.03 CE 集成有更低的 Pod 启动延迟（越低越好）。

### CPU 与内存

在 105 个 Pod 的稳态下，containerd 1.1 集成整体消耗的 CPU 与内存都低于走 dockershim 的 Docker 18.03 CE 集成。这些结果会随节点上运行的 Pod 数量变化，之所以选 105，是因为它是当前每节点用户 Pod 最大数量的默认值。

如下图所示，与走 dockershim 的 Docker 18.03 CE 集成相比，containerd 1.1 集成的 kubelet CPU 占用低 30.89%，容器运行时 CPU 占用低 68.13%，kubelet 常驻内存（RSS）占用低 11.30%，容器运行时 RSS 内存占用低 12.78%。

## crictl

容器运行时命令行界面（CLI）是系统与应用排障的有用工具。当使用 Docker 作为 Kubernetes 的容器运行时，系统管理员有时会登录到 Kubernetes 节点上运行 Docker 命令，以收集系统或应用的信息。例如，有人会用 *docker ps* 和 *docker inspect* 查看应用进程状态，用 *docker images* 列出节点上的镜像，用 *docker info* 查看容器运行时配置，等等。

对于 containerd 以及其他所有兼容 CRI 的容器运行时（例如 dockershim），我们建议在排查 Kubernetes 节点上的 Pod、容器与容器镜像问题时，用 *crictl* 替代 Docker CLI。

*crictl* 是一个提供类似 Docker CLI 体验的工具，用于 Kubernetes 节点排障，且 *crictl* 在所有兼容 CRI 的容器运行时上表现一致。它托管在 [kubernetes-incubator/cri-tools](https://github.com/kubernetes-incubator/cri-tools) 仓库中，当前版本是 [v1.0.0-beta.1](https://github.com/kubernetes-incubator/cri-tools/releases/tag/v1.0.0-beta.1)。*crictl* 在设计上模仿 Docker CLI，以便为用户提供更好的过渡体验，但它并不完全相同。下面说明几个重要差异。

### 范围有限 —— crictl 是排障工具

*crictl* 的范围限于排障，它不是 docker 或 kubectl 的替代品。Docker 的 CLI 提供了丰富的命令集，是很好用的开发工具；但它并不最适合在 Kubernetes 节点上排障。有些 Docker 命令对 Kubernetes 没用，例如 *docker network* 和 *docker build*；还有些甚至可能破坏系统，例如 *docker rename*。*crictl* 只提供节点排障够用的命令，可以说在生产节点上使用更安全。

### 面向 Kubernetes

*crictl* 提供更符合 Kubernetes 视角的容器视图。Docker CLI 缺少核心的 Kubernetes 概念，例如 *pod* 和 [*namespace*](/docs/concepts/overview/working-with-objects/namespaces/)，因此它无法清晰地呈现容器与 Pod 的关系。一个例子是，*docker ps* 会显示有些晦涩的冗长 Docker 容器名，并把 pause 容器与应用容器混在一起显示：

然而，[pause 容器](https://www.ianlewis.org/en/almighty-pause-container)是 Pod 的实现细节——每个 Pod 用一个 pause 容器——因此在列出属于 Pod 的容器时不应该显示它。

相比之下，*crictl* 是为 Kubernetes 设计的。它为 Pod 和容器提供了不同的命令集。例如，*crictl pods* 列出 Pod 信息，而 *crictl ps* 只列出应用容器信息。所有信息都被良好地格式化成表格列。

再举一个例子，*crictl pods* 包含 *--namespace* 选项，可按 Kubernetes 中指定的 namespace 过滤 Pod。

关于如何配合 containerd 使用 *crictl* 的更多细节：

- [文档](https://github.com/containerd/cri/blob/master/docs/crictl.md)
- [演示视频](https://asciinema.org/a/179047)

## 那 Docker Engine 呢？

「切换到 containerd 是否意味着我不能再使用 Docker Engine 了？」我们经常听到这个问题，简短的回答是：不。

Docker Engine 构建在 containerd 之上。[Docker 社区版（Docker CE）](https://www.docker.com/community-edition)的下一个版本将使用 containerd 1.1。当然，它会内置并默认启用 CRI plugin。这意味着用户可以选择继续把 Docker Engine 用于 Docker 用户的典型用途，同时还能配置 Kubernetes 去使用同一节点上随 Docker Engine 一起提供、且正被 Docker Engine 同时使用的那个底层 containerd。下图展示了 Docker Engine 与 Kubelet 共用同一个 containerd 的架构：

{{< figure src="/images/posts/kubernetes/214-kubernetes-containerd-integration-goes-ga/02-shared-containerd.svg"
    caption="同一节点上的 Kubelet 与 Docker Engine 各自通过 CRI 与 Docker API 访问同一个 containerd 1.1，containerd 再交给 runc 起容器；两侧靠 containerd namespace 相互隔离。" >}}

由于 Kubelet 与 Docker Engine 都在使用 containerd，这意味着选择 containerd 集成的用户不仅能获得新的 Kubernetes 特性、性能与稳定性改进，还可以选择保留 Docker Engine 用于其他场景。

containerd 的 [namespace](https://github.com/containerd/containerd/blob/master/docs/namespaces.md) 机制被用来保证 Kubelet 与 Docker Engine 彼此看不到、也无法访问对方创建的容器与镜像。这确保它们不会互相干扰。这也意味着：

- 用户不会用 *docker ps* 命令看到 Kubernetes 创建的容器。请改用 *crictl ps*。反过来，用户也不会在 Kubernetes 里或通过 *crictl ps* 看到 Docker CLI 创建的容器。*crictl create* 与 *crictl runp* 命令仅用于排障，不建议在生产节点上用 *crictl* 手动启动 Pod 或容器。
- 用户不会用 *docker images* 命令看到 Kubernetes 拉取的镜像，请改用 *crictl images* 命令。反过来，Kubernetes 也看不到由 *docker pull*、*docker load* 或 *docker build* 命令创建的镜像。请改用 *crictl pull* 命令；如果必须加载镜像，用 *[ctr](https://github.com/containerd/containerd/blob/release/1.2/docs/man/ctr.1.md) cri load*。

## 官方小结

- containerd 1.1 原生支持 CRI，可以被 Kubernetes 直接使用。
- containerd 1.1 已可用于生产。
- containerd 1.1 在 Pod 启动延迟和系统资源利用率方面表现良好。
- *crictl* 是与 containerd 1.1 以及其他符合 CRI 的容器运行时通信、用于节点排障的 CLI 工具。
- Docker CE 的下一个稳定版本将包含 containerd 1.1。用户可以选择继续在非 Kubernetes 特有的场景中使用 Docker，并配置 Kubernetes 使用与 Docker 随附的同一个底层 containerd。

我们要感谢来自 Google、IBM、Docker、ZTE、ZJU 以及许多其他个人贡献者，是他们让这件事成为现实！

关于 containerd 1.1 发布中变更的详细列表，请参见此处的 release notes：<https://github.com/containerd/containerd/releases/tag/v1.1.0>

## 试一试

要搭建一个使用 containerd 作为容器运行时的 Kubernetes 集群：

- 对于用 kube-up.sh 在 GCE 上拉起生产级集群的场景，参见[这里](https://github.com/containerd/cri/blob/v1.0.0/docs/kube-up.md)。
- 对于使用 Ansible 与 kubeadm 的多节点集群安装与拉起步骤，参见[这里](https://github.com/containerd/cri/blob/v1.0.0/contrib/ansible/README.md)。
- 对于在 Google Cloud 上从零创建集群，参见 [Kubernetes the Hard Way](https://github.com/kelseyhightower/kubernetes-the-hard-way)。
- 对于从发布 tarball 自定义安装，参见[这里](https://github.com/containerd/cri/blob/v1.0.0/docs/installation.md)。
- 对于在本地 VM 上用 LinuxKit 安装，参见[这里](https://github.com/linuxkit/linuxkit/tree/master/projects/kubernetes)。

## 贡献

containerd CRI plugin 是 containerd 内的一个开源 GitHub 项目 <https://github.com/containerd/cri>。欢迎以想法、issue 或修复的形式做出任何贡献。[开发者入门指南](https://github.com/containerd/cri#getting-started-for-developers)是贡献者不错的起点。

## 社区

该项目由 Kubernetes SIG-Node 社区与 containerd 社区的成员共同开发和维护。我们很希望听到你的反馈。要加入社区：

- [sig-node 社区站点](https://github.com/kubernetes/community/tree/master/sig-node)
- Slack：
  - [kubernetes.slack.com](http://kubernetes.slack.com) 的 #sig-node 频道
  - <https://dockr.ly/community> 的 #containerd 频道
- 邮件列表：<https://groups.google.com/forum/#!forum/kubernetes-sig-node>

---

## 总结

- 这次 GA 的关键不是「多了一个运行时选项」，而是 **CRI 从外部适配层变成了运行时内部的一等公民**：plugin 化之后少一个守护进程、少一次 gRPC，部署面与故障面同时收窄。
- 性能数字要连同前提一起读：105 Pod 稳态、对比对象是 Docker 18.03 CE + dockershim、数据来自 node e2e 基准。脱离这些条件引用 30.89% / 68.13% 会失真。
- `crictl` 的定位值得记住：它是**排障**工具，不是 `docker` 的等价替代。`crictl create` / `crictl runp` 在生产节点上手动建 Pod 是明确不推荐的。
- 混部场景依赖 containerd 的 namespace：kubelet 与 Docker Engine 各占一个 namespace，`docker ps` 看不到 Kubernetes 的容器，`crictl ps` 也看不到 Docker 的容器。镜像同理，所以「镜像明明拉过却找不到」多半是查错了工具。
- 对运维的直接建议只有一条：升级到 containerd 1.1 之后，把节点排障的肌肉记忆从 `docker ...` 迁到 `crictl ...`，并留意 `--namespace` 过滤是按 Kubernetes namespace 而非 containerd namespace。

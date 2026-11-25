# rktnetes：把 rkt 容器引擎带进 Kubernetes

> 原文标题：rktnetes brings rkt container engine to Kubernetes
> 原文链接：https://kubernetes.io/blog/2016/07/rktnetes-brings-rkt-container-engine-to-kubernetes/
> 发布日期：2016-07-11
> 原文作者：Yifan Gu（CoreOS）、Josh Wood（CoreOS）

---

## 核心要点

- Kubernetes 1.3 把 rkt 作为节点容器的运行时集成进来，代号 rktnetes，代码进入主线，状态是「可用于开发」而非生产就绪。
- 核心动机不是「再支持一个引擎」，而是用 rkt 来倒逼 Kubernetes 的运行时接口解耦——为后续可插拔运行时铺路。
- rkt 把单体容器守护进程拆成三块：rkt 二进制负责 prepare 与启动、systemd 负责 Pod 生命周期、独立的 api-service 负责只读的状态查询。
- rkt 的 stage1 让同一份镜像可以在不同隔离等级下运行：默认的 namespace/cgroup 隔离，或 KVM stage1 的「一容器一内核」。
- 已通过的验证包括全部适用的 e2e 测试、cAdvisor 指标、CNI 网络、按 Pod 日志与自动 GC。

## 导读

这篇是 Kubernetes 1.3 五天系列里偏底层的一篇，回答的是「为什么要在 Docker 之外再支持一个容器引擎，以及接进来要改哪些地方」。作者没有停在功能清单上，而是把 rktnetes 当成一次对 Kubernetes 运行时接口的压力测试：为了让 rkt 能接进来，kubelet 与控制面之间那些隐含的假设被迫显式化。文中对 rkt 三段式架构（rkt 二进制 + systemd + api-service）的描述，是理解「CRI 之前的世界长什么样」的好材料。读完你能看懂可插拔容器运行时的设计动机，以及为什么 Docker 后来要拆出 containerd 与 runc。

---

作为 [Kubernetes 1.3](https://kubernetes.io/blog/2016/07/kubernetes-1-3-bridging-cloud-native-and-enterprise-workloads/) 的一部分，我们很高兴地报告：让 Kubernetes 支持可互换容器引擎的工作已经结出早期果实。我们私下称作「rktnetes」的东西已包含在 Kubernetes 1.3 版本中，可用于开发用途。rktnetes 把对 [CoreOS rkt](https://coreos.com/rkt/) 的支持集成进 Kubernetes，作为集群节点上的容器运行时，如今它已经是 Kubernetes 主干源码的一部分。今天，对容器可移植性有要求的开发者和运维人员，想用另一个容器引擎跑 Kubernetes，比以往任何时候都更容易。

「我们认为 CoreOS 的 rkt 是 Kubernetes 里一个有吸引力的容器引擎，原因在于 rkt 与底层 systemd 的组合方式，」PayPal 旗下服务 Xoom 的资深 MTS 与架构师 Mark Petrovic 说。「rkt 运行时只承担它必须承担的责任，然后把它该委派的部分交给其他系统服务。这种关注点分离对我们很重要。」

### rktnetes 是什么？

rktnetes 是一个代码的绰号，这段代码让 Kubernetes 节点用 rkt 容器引擎而不是 Docker 来运行应用容器。这个改动给 Kubernetes 带来了新能力，比如在灵活的隔离等级下运行容器。rkt 在容器运行时架构上探索了另一条路，目标是体现 Unix 哲学：工具职责清晰分离、模块化。为支持 rktnetes 所做的工作，也为 Kubernetes 打开了未来的可能性，例如支持多种容器镜像格式，以及集成针对特定用例或平台定制的其他容器运行时。

### Kubernetes 为什么需要 rktnetes？

rktnetes 的意义不止于 rkt。它还关乎打磨并检验 Kubernetes 的接口，为未来其他模块化运行时铺路。Docker 容器引擎广为人知，目前也是 Kubernetes 的默认容器运行时，但可插拔的容器环境会带来一系列好处。例如某些集群可能需要非常特定的容器引擎实现；而确保 Kubernetes 的设计足够灵活、能支持从 rkt 开始的替代运行时，有助于让组件之间的接口保持干净简单。

#### 关注点分离：拆解单体的容器守护进程

Kubernetes 当前使用的容器运行时会带来若干设计上的约束。在这个快速演进的领域里，试验其他容器执行架构是值得的。今天，当 Kubernetes 向某个节点发出「开始运行一个 Pod」的请求时，它通过每个节点上的 kubelet，与默认容器运行时的中心守护进程通信——这个守护进程负责管理节点上的所有容器。

rkt 并不实现一个单体的容器管理守护进程。（值得注意的是，[默认容器运行时也正在重构它最初的单体架构](https://blog.docker.com/2016/04/docker-engine-1-11-runc/)。）rkt 的设计从第一天起就试图把模块化原则贯彻到底，包括复用经过充分测试的系统组件，而不是重新实现它们。

在 rkt 中，构建容器镜像这件事从容器运行时核心中被抽象出去，由一个独立工具实现。对容器生命周期的持续管理也采用同样的方式。单个二进制文件 rkt 负责配置环境、准备镜像以供执行，然后让容器应用及其隔离环境跑起来。到这一步，rkt 程序已经完成了它的「一件工作」，接下来由容器隔离器接手。

用于查询容器引擎和 Pod 状态的 API——Kubernetes 用它跟踪每个节点上的集群工作——被实现在一个独立的服务里，从而把协调与编排特性从容器运行时核心中隔离出来。虽然这个 API 服务尚未完整实现当前默认容器引擎的全部 API 特性，但它已经能帮助把容器与核心运行时的故障和升级隔离开，并提供了预期 API 中只读的部分，用于查询容器元数据。

#### 模块化的容器隔离等级

由 rkt 管理容器执行后，Kubernetes 就能利用 CoreOS 容器引擎模块化的 *stage1* 隔离机制。典型的容器在 rkt 下运行于一个由 Linux 内核 namespace、cgroups 及其他设施构造出的软件隔离环境。以这种常见方式隔离的容器，仍然与系统上所有其他容器共享同一个内核，从而为运行中的应用提供轻量级隔离。

不过，rkt 提供可插拔的隔离环境，称为 stage1，用来改变容器的执行与隔离方式。例如 [rkt fly stage1](https://coreos.com/rkt/docs/latest/running-fly-stage1.html) 让容器跑在宿主的 namespace（PID、mount、network 等）里，赋予容器在宿主系统上更大的权限。fly 用于把较底层的系统与网络软件容器化，比如 kubelet 自己。在隔离光谱的另一端，[KVM stage1](https://coreos.com/rkt/docs/latest/running-lkvm-stage1.html) 把标准应用容器当作独立的虚拟机运行，每个容器位于自己的 Linux 内核之上，由 KVM hypervisor 管理。这种隔离等级对高安全性和多租户的集群负载很有用。

下图对比两种 stage1 的边界差异：

{{< figure src="/images/posts/kubernetes/096-rktnetes-brings-rkt-container-engine-to-kubernetes/02-compare.svg" caption="同一个 rkt，同一份镜像：默认 stage1 让容器与同机其他容器共享内核，隔离靠 namespace/cgroup；KVM stage1 则把每个容器放进自己的虚拟机，各自拥有独立内核。" >}}

目前，rktnetes 可以通过设置 kubelet 的 --rkt-stage1-image 选项，用 KVM stage1 让节点上所有容器都以 VM 隔离运行。也有实验性工作尝试按 Pod 选择 stage1 隔离方案——通过一个 Kubernetes annotation 声明该 Pod 适用的 stage1。KVM 容器与标准 Linux 容器可以混跑在同一个集群中。

### rkt 如何与 Kubernetes 协作

今天 Kubernetes 通过 Docker 守护进程提供的 API 与默认容器引擎通信。rktnetes 与 rkt 的通信方式略有不同。首先，要区分两类操作：一类是 Kubernetes 改变节点容器状态——启动、停止 Pod，或因故障转移、扩缩容而重新调度它们；另一类是编排器为了常规的只读簿记而查询 Pod 元数据。这两种不同的情况由两套不同的设施实现。

下图是删除 docker 角色后的控制路径与只读路径：

{{< figure src="/images/posts/kubernetes/096-rktnetes-brings-rkt-container-engine-to-kubernetes/01-flow.svg" caption="rktnetes 把「写」与「读」拆开：kubelet 通过 systemd 启停 Pod 进程，通过独立的 api-service 读取容器元数据与日志。" >}}

#### 管理微服务生命周期

每个集群节点上的 kubelet 与 rkt 通信，把容器及其环境[准备](https://coreos.com/rkt/docs/latest/subcommands/prepare.html)成 Pod；同时与 Linux 服务管理框架 systemd 通信，来调用和管理 Pod 进程。于是 Pod 作为 systemd service 被管理，kubelet 通过 dbus 发送 systemd 命令来操作它们。生命周期管理——例如重启失败的 Pod、杀掉已完成的进程——由 systemd 在 kubelet 的要求下处理。

#### 用于读取 Pod 数据的 API 服务

一个独立的 [rkt api-service](https://coreos.com/rkt/docs/latest/subcommands/api-service.html) 实现了 Kubernetes 所期望的 Pod 内省机制。每个节点的 kubelet 用 systemd 把 Pod 当作 service 来启动、停止、重启，但它通过 api-service 来读取容器运行时元数据。这些元数据包括基本的编排信息，例如节点上运行着多少个 Pod、这些 Pod 的名字与网络，以及 Pod 配置、资源限制和存储卷的细节（可以理解为 `kubectl describe` 子命令展示的那些信息）。

Pod 日志被写入 journal 文件后，同样由 api-service 提供给 `kubectl logs` 及其他排查类子命令使用——它读取日志文件，把 Pod 日志数据交给 kubelet，以应答控制面的请求。

这个面向容器环境的双接口是一个开发非常活跃的领域，计划是让 api-service 扩展出 Pod 操作命令所需的方法。底层机制会继续把关注点分离放在心上，但会对 kubelet 隐藏其中更多细节。随着时间推移，kubelet 用来控制 rktnetes 容器引擎的那些方法，会越来越不像默认容器运行时接口。

### 试用 rktnetes

那么今天你能用 rktnetes 做什么？目前 rktnetes 通过了[全部适用的 Kubernetes「端到端」（即「e2e」）测试](http://storage.googleapis.com/kubernetes-test-history/static/suite-rktnetes:kubernetes-e2e-gce.html)，向 cAdvisor 提供标准指标，用 [CNI](https://github.com/containernetworking/cni) 管理网络，处理按容器/按 Pod 的日志，并自动垃圾回收旧容器和镜像。跑在 rkt 上的 Kubernetes 已经为集群提供了超出一个模块化、灵活容器运行时「基本盘」的能力，而且它已经是 CoreOS 开发环境中的功能组成部分。

开发者与早期采用者可以按 [rktnetes 说明](/docs/getting-started-guides/rkt/notes/)里列出的已知问题，了解试用时会遇到哪些褶皱和颠簸。这份清单按高层模块归组了让 rktnetes 达到与现有容器运行时和 API 同等功能所需的各项工作。我们也希望你在自己的 Kubernetes 集群里试试 rktnetes。

#### 今天就用 rkt 跑 Kubernetes

入门指南[*Running Kubernetes on rkt*](/docs/getting-started-guides/rkt/)一步步走完了拉起一个 rktnetes 集群的过程，从 kubelet --container-runtime=rkt 到网络配置再到启动 Pod。这篇入门文档还概述了用 Kubernetes 的 kube-up.sh 脚本在 GCE 上启动集群所需的配置。

最近的工作还旨在让 rktnetes 集群的创建容易得多。虽然尚未合并，但有一个[进行中的 pull request 引入了单一的 rktnetes 配置开关](https://github.com/coreos/coreos-kubernetes/pull/551)，在用 [coreos-kubernetes](https://github.com/coreos/coreos-kubernetes#kubernetes-on-coreos) 配置工具部署 Kubernetes 集群时，可用它选择 rkt 作为容器引擎。你也可以看看 [rktnetes workshop 项目](https://github.com/coreos/rkt8s-workshop)，它只要一条 `vagrant up` 命令，就能在几乎任何开发者工作站上拉起一个单节点的 rktnetes 集群。

我们很期待看到更广泛的 Kubernetes 与 CoreOS 社区想出什么实验来检验 rktnetes，也欢迎你的意见——以及 pull request！

> 💡 **译注**：这篇文章读起来像「给 rkt 做宣传」，实际价值在于它记录了一个关键转折：Kubernetes 第一次被迫把「容器运行时」当成一个可替换的接口来设计。在此之前，kubelet 里到处是对 Docker daemon API 的直接假设——容器怎么起、状态怎么查、日志从哪读，全都和 Docker 的行为绑死。rkt 的架构（rkt 二进制只负责 prepare + 启动、systemd 管生命周期、独立 api-service 管查询）恰好把这些假设一一顶了出来，于是「写路径」与「读路径」被显式拆成两套设施。这套拆分后来演化成了 CRI（Container Runtime Interface），再往后 Docker 自己也被拆成 containerd + runc，dockershim 最终在 1.24 被移除。换句话说，rktnetes 并没有让 rkt 成为主流，但它证明了「运行时可以被换掉」——这条路走通之后，Kubernetes 才敢在 1.5 引入 CRI。文中「rktnetes 与默认运行时的方法会越来越不像」这句话，正是 CRI 的预告。

## 总结

- rktnetes 的目标是「验证接口可插拔」而非「推广 rkt」；它的产出是让 Kubernetes 的运行时边界变清晰，这条线后来长成了 CRI。
- rkt 的三段式拆分（rkt 做 prepare 与启动、systemd 管生命周期、api-service 管只读查询）是理解「写路径与读路径分离」的最好例子。
- stage1 是 rkt 相对 Docker 的差异化能力：同一镜像可在 namespace 级隔离与 KVM 级隔离之间切换，甚至按 Pod 选择。
- 当时的成熟度是「通过全部适用 e2e、可用于开发」，不是生产就绪——把 1.3 的 rktnetes 当成可试用的实验特性来读才准确。
- 一个容易踩的坑：文中多处链接（coreos.com 文档、rktnetes notes、`/docs/user-guide/...` 这类旧路径）如今大多已失效，读的时候把它们当历史坐标而非可用指引。

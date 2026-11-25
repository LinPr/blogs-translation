# Hypernetes：为 Kubernetes 带来安全与多租户能力

> 原文标题：Hypernetes: Bringing Security and Multi-tenancy to Kubernetes
> 原文链接：https://kubernetes.io/blog/2016/05/hypernetes-security-and-multi-tenancy-in-kubernetes/
> 发布日期：2016-05-24
> 原文作者：Harry Zhang（HyperHQ）、Pengfei Ni（HyperHQ）

---

## 核心要点

- Linux 容器的 namespace/cgroups 边界对不少多租户用户来说不够强，现实中只能退化成「一个容器塞进一台 VM」，于是丢掉了云原生部署的启动速度、内存密度和利用率。
- HyperContainer 用 hypervisor（KVM、Xen）承载 Docker 镜像：隔离与资源限制交给虚拟机做，应用数据仍然用 Docker 镜像，开发者看到的还是标准容器。
- 它把 Pod 提升为一等对象：一个 Pod 就是一个轻量 VM，里面跑只负责 PID 1 的 HyperStart 与极简内核 HyperKernel。
- Hypernetes 在 Kubernetes 的 runtime 接口、CNI 网络和 volume plugin 模型上接入 HyperContainer，并用 OpenStack 的 Keystone / Neutron / Cinder 补齐多租户身份、网络与持久卷。
- 多租户网络用 `Network` 对象抽象 Neutron 网络，每个 HyperContainer 内嵌 HAproxy 承担 Service 代理，绕开 iptables 版 kube-proxy 跨网络不可达的问题。
- 持久卷直接把 Cinder 卷当块设备挂进 Pod，省掉「先查 Pod 在哪台 VM、再在宿主机上 bind mount」的额外路径。

## 导读

这篇文章回答的问题是：当你既要 Kubernetes 的编排模型、又要公有云级别的租户隔离时，除了「把容器套进完整 VM」还有没有别的路。HyperHQ 给出的答案是 HyperContainer —— 用 hypervisor 做边界，但对外仍然表现为标准容器和标准 Pod。文章依次说明它如何嵌进 kubelet 的多 runtime 架构、如何用 Keystone 做租户身份、如何用自定义 `Network` 对象和 kubestack 把 Pod 网络翻译成 Neutron API，以及如何让 Cinder 卷绕过宿主机直接进 Pod。读完你能理解「Pod 即 VM」这个设计取舍换来了什么、又付出了什么代价。

---

许多开发者和安全从业者对「Linux 容器就是一条有效边界」是满意的，但仍有大量用户需要更强的隔离，尤其是在多租户环境中运行负载的用户。遗憾的是，今天这些用户被迫把容器跑在虚拟机里，甚至一个容器一台 VM。

这样一来，云原生部署的许多好处就丢了：VM 启动慢；每个容器都要付一份内存税；利用率低，最终浪费资源。

本文介绍 HyperContainer —— 一种基于 hypervisor 的容器，看看它如何自然地嵌进 Kubernetes 的设计，让用户可以直接用虚拟化容器服务客户，而不必再把它包进一台完整的 VM。

**HyperContainer**

[HyperContainer](http://hypercontainer.io/) 是基于 hypervisor 的容器，允许你用标准 hypervisor（KVM、Xen 等）启动 Docker 镜像。作为一个开源项目，HyperContainer 由一个兼容 [OCI](https://github.com/opencontainers/runtime-spec) 的 runtime 实现 [runV](https://github.com/hyperhq/runv/)，和一个管理守护进程 [hyperd](https://github.com/hyperhq/hyperd) 组成。它背后的想法很直白：把虚拟化与容器两者最好的部分合到一起。

我们可以像 Kubernetes 那样，把容器看成两部分。第一部分是容器 runtime：HyperContainer 用虚拟化而不是 namespace 和 cgroups 来实现执行隔离与资源限制。第二部分是应用数据：HyperContainer 复用 Docker 镜像。所以在 HyperContainer 里，虚拟化技术使得「构建一个带独立 guest 内核的完全隔离沙箱」成为可能（因此 `top` 和 `/proc` 这类东西都能正常工作），而在开发者视角，它仍然是可移植的、行为像标准容器。

**以 Pod 形态存在的 HyperContainer**

HyperContainer 有意思的地方不只是它对多租户环境（比如公有云）足够安全，还在于它和 Kubernetes 的哲学契合得有多好。

Kubernetes 最重要的概念之一是 Pod。Pod 的设计是从真实负载里学来的一课（[Borg 论文 8.1 节](http://static.googleusercontent.com/media/research.google.com/zh-CN//pubs/archive/43438.pdf)）：在很多场景下，人们想要一个由多个容器组成的原子调度单元（更多信息可看这个[例子](https://github.com/kubernetes/examples/tree/master/staging/javaweb-tomcat-sidecar)）。在 Linux 容器的语境里，Pod 是把若干容器包起来、封装成一个逻辑分组。但在 HyperContainer 里，hypervisor 本身就是天然边界，于是 Pod 被作为一等对象引入：

HyperContainer 把一个由轻量应用容器组成的 Pod 包起来，并在 Pod 这一层暴露容器接口。Pod 内部会启动一个名为 HyperKernel 的极简 Linux 内核。这个 HyperKernel 内置一个叫 HyperStart 的微型 init 服务，它充当 PID 1 进程，创建 Pod、建立 mount namespace，并从已加载的镜像启动应用。

下图对比两种 Pod 的隔离边界：

{{< figure src="/images/posts/kubernetes/079-hypernetes-security-and-multi-tenancy-in-kubernetes/01-compare.svg" caption="同一个 Pod 抽象，边界实现不同：左侧靠内核特性共享宿主内核，右侧靠 hypervisor 拿到独立 guest 内核。" >}}

这个模型与 Kubernetes 配合得很好。HyperContainer 与 Kubernetes 的集成——正如标题所示——就构成了 [Hypernetes](https://github.com/hyperhq/hypernetes) 项目。

**Hypernetes**

Kubernetes 最好的地方之一是它被设计成支持多种容器 runtime，用户不会被单一厂商锁死。我们很高兴地宣布，我们已经开始与 Kubernetes 团队合作，把 HyperContainer 集成进 Kubernetes 上游。这次集成包含：

1. 容器 runtime 的优化与重构
2. 新的 client-server 模式 runtime 接口
3. 通过 containerd 集成来支持 runV

尽管 HyperContainer 并不基于 Linux 容器技术栈，OCI 标准与 kubelet 的多 runtime 架构让这次集成容易了很多。

另一方面，为了在多租户环境里运行 HyperContainer，我们还写了一个新的网络插件，并修改了一个已有的 volume 插件。由于 Hypernetes 把 Pod 当作独立的 VM 来跑，它可以利用你已有的 IaaS 层技术来做多租户网络和持久卷。当前 Hypernetes 的实现使用标准 OpenStack 组件。

下面我们进一步展开上面这些内容的实现细节。

**身份与认证**

在 Hypernetes 里，我们选择 [Keystone](http://docs.openstack.org/developer/keystone/) 来管理不同的租户，并在任何管理操作中对租户做身份识别与认证。由于 Keystone 来自 OpenStack 生态，它与我们在 Hypernetes 中使用的网络、存储插件配合得毫无缝隙。

**多租户网络模型**

对一个多租户容器集群来说，每个租户都需要与其他租户有强网络隔离。在 Hypernetes 中，每个租户拥有自己的 Network。用 OpenStack 配置一个新网络很复杂，而在 Hypernetes 里你只需像下面这样创建一个 Network 对象。

```yaml
apiVersion: v1
kind: Network
metadata:
  name: net1
spec:
  tenantID: 065f210a2ca9442aad898ab129426350
  subnets:
    subnet1:
      cidr: 192.168.0.0/24
      gateway: 192.168.0.1
```

注意 `tenantID` 由 Keystone 提供。这份 YAML 会自动创建一个带默认路由器和 `192.168.0.0/24` 子网的 Neutron 网络。

一个 Network controller 负责用户创建的每个 Network 实例的生命周期管理。这个 Network 可以分配给一个或多个 Namespace，属于同一 Network 的 Pod 之间可以直接通过 IP 地址互访。

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: ns1
spec:
  network: net1
```

如果一个 Namespace 没有 `network` spec，它就会改用 Kubernetes 默认的网络模型，包括默认的 kube-proxy。所以如果用户在关联了 Network 的 Namespace 里创建 Pod，Hypernetes 会遵循 [Kubernetes Network Plugin Model](/docs/admin/network-plugins/) 为该 Pod 配置 Neutron 网络。下面是一个高层示意：

Hypernetes 使用一个独立的 gRPC handler，名为 kubestack，把 Kubernetes 的 Pod 请求翻译成 Neutron 网络 API 调用。此外，kubestack 还负责另一个重要的网络特性：多租户 Service 代理。

在多租户环境里，默认基于 iptables 的 kube-proxy 无法访问到各个 Pod，因为这些 Pod 被隔离在不同的网络中。于是 Hypernetes 在每个 HyperContainer 里[内置一个 HAproxy](https://github.com/hyperhq/hyperd/blob/2072dd8e28a02a25ae6a819f81029b47a579e683/servicediscovery/servicediscovery.go) 作为入口。这个 HAproxy 会代理该 Pod 所在 namespace 内的所有 Service 实例。kube-proxy 依然按标准的 `OnServiceUpdate` 和 `OnEndpointsUpdate` 流程负责更新这些后端服务器，因此用户不会察觉到任何差别。这个做法的一个缺点是 HAproxy 必须监听某些特定端口，可能与用户的容器冲突。这也是我们计划在下一个版本里改用 LVS 替换该代理的原因。

> 💡 **译注**：这里的差异来自网络平面：iptables 版 kube-proxy 依赖 DNAT 让 Service 的 ClusterIP 在同一个网络里可达，而 Hypernetes 的每个租户 Pod 在独立 Neutron 网络、有独立 guest 内核，宿主上的 iptables 规则管不到它内部的连通性。于是把「Service 后端列表」这个信息推给 Pod 内部的自建代理（HAproxy），再由代理在 Pod 网络内部完成转发，就绕开了跨网络不可达的问题。代价是这个代理占用了 Pod 的网络命名空间和端口。

借助基于 Neutron 的网络插件，Hypernetes 的 Service 还能提供一个 OpenStack 负载均衡器，就像 GCE 上「external」负载均衡器那样。当用户创建带 external IP 的 Service 时，系统会创建一个 OpenStack 负载均衡器，并通过上面提到的 kubestack 流程自动更新 endpoints。

**持久存储**

在存储方面，我们实际上是在 Kubernetes 里构建一种能感知租户的持久卷。之所以决定不使用 Kubernetes 已有的 Cinder volume 插件，是因为它的模型在虚拟化场景下不成立。具体来说：

Cinder volume 插件要求以 OpenStack 作为 Kubernetes 的 provider。

OpenStack provider 会找出目标 Pod 运行在哪台 VM 上。

Cinder volume 插件会把 Cinder 卷挂载到 Kubernetes 宿主 VM 内的某个路径。

kubelet 再把该路径 bind mount 进目标 Pod 的容器里。

但在 Hypernetes 里，事情简单得多。得益于 Pod 的物理边界，HyperContainer 可以直接把 Cinder 卷作为块设备挂进 Pod，就像一台普通 VM 那样。这个机制省掉了上面那套现有 Cinder 工作流中「查 Nova 才能知道目标 Pod 在哪台 VM」的额外时间。

当前 Hypernetes 中 Cinder 插件的实现基于 Ceph RBD 后端，它的工作方式与其他所有 Kubernetes volume 插件一致，只是要记得事先创建好 Cinder 卷（即下面 `volumeID` 引用的那个）。

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: nginx
  labels:
    app: nginx
spec:
  containers:
  - name: nginx
    image: nginx
    ports:
    - containerPort: 80
    volumeMounts:
    - name: nginx-persistent-storage
      mountPath: /var/lib/nginx
  volumes:
  - name: nginx-persistent-storage
    cinder:
      volumeID: 651b2a7b-683e-47e1-bdd6-e3c62e8f91c0
      fsType: ext4
```

所以当用户提交带 Cinder 卷的 Pod YAML 时，Hypernetes 会检查 kubelet 是否使用 Hyper 容器 runtime。如果是，Cinder 卷就可以直接挂进 Pod，无需任何额外的路径映射。随后卷的元数据会作为 HyperContainer spec 的一部分传给 kubelet 的 `RunPod` 流程。就这样。

多亏了 Kubernetes 的网络与卷插件模型，尽管 HyperContainer 与传统 Linux 容器有本质区别，我们仍然可以轻松地为它构建上面这些方案。我们还计划在 runtime 集成完成后，遵循 CNI 模型和 volume plugin 标准，把这些方案提交给 Kubernetes 上游。

我们相信所有这些[开源项目](https://github.com/hyperhq/)都是容器生态的重要组成部分，它们的成长很大程度上依赖于 Kubernetes 团队的开源精神与技术视野。

**结论**

本文介绍了 HyperContainer 与 Hypernetes 项目的一些技术细节。我们希望人们会对这一类新的安全容器以及它与 Kubernetes 的集成感兴趣。如果你想试用 Hypernetes 和 HyperContainer，我们刚刚宣布了基于这些技术构建的新安全容器云服务（[Hyper\_](https://hyper.sh/)）公测。即便你是在本地自建环境里运行，我们也相信 Hypernetes 和 HyperContainer 能让你以更安全的方式运行 Kubernetes。

## 总结

- 核心取舍是「用 hypervisor 换取多租户边界」，而不是「用 VM 换取多租户边界」：镜像仍然是 Docker 镜像，容器接口仍然在 Pod 层暴露，所以既拿到了强隔离，又没有回到「一容器一 VM」的运维模式。
- Pod 即 VM 是整篇文章的枢纽：正因为 Pod 有自己的 guest 内核与独立网络，Cinder 卷可以直接当块设备挂进去，Neutron 网络也可以按租户隔离。
- 强边界不是零成本：每个 Pod 一份 guest 内核的内存开销、HAproxy 占用固定端口、以及需要额外维护 runV/hyperd 这条非 Linux 容器栈的 runtime 路径，都是要付的账。
- 这套能力高度依赖 OpenStack（Keystone、Neutron、Cinder）作为 IaaS 底座；没有对应 IaaS 能力的私有环境，`Network` 与 Cinder 插件那部分并不直接可用。
- 网络部分容易踩的坑是 Service 代理：一旦 Pod 落在自定义 Network 里，默认 kube-proxy 就失效，必须依赖 kubestack + Pod 内代理这条替代链路。

# Kubernetes：核心概念

> 原文标题：Kubernetes: Core Concepts
> 原文链接：https://www.cncf.io/blog/2019/05/10/kubernetes-core-concepts/
> 发布日期：2019-05-10
> 原文作者：Tom Gallacher（YLD 资深工程师）

---

## 核心要点

- Pod 是 Kubernetes 里最小的可调度对象，每个 Pod 有独立 IP，Pod 内多个容器共享网络与存储、可通过 localhost 互访，因此 Pod 本身就是「一次性的」（ephemeral）。
- 因为 Pod 会不断被创建和销毁，直接用 Pod 地址通信不可行，Service 提供了一层 L4（IP 上的 TCP/UDP）抽象，给一组 Pod 一个可寻址的稳定入口。
- ReplicaSet 按模板维持 `n` 个 Pod 副本，但日常不该直接用它；Deployment 才是常用入口，它管理 ReplicaSet 并负责版本间的滚动升级，截至 Kubernetes 1.11 仍不自动处理回滚。
- ConfigMap 与 Secret 解决「配置随环境变化」的问题，可以把配置以环境变量或文件挂载方式注入 Pod，从而让镜像保持与环境无关。
- DaemonSet 保证每个 Node 上都跑一个特定 Pod（如日志采集 agent），Ingress 则是把集群外部流量引入 Service 的一系列规则，需要额外部署 Ingress Controller 才能生效。
- 标准发行版并不内置网络组件，也不规定 Service 之间怎么通信——这是理解「Kubernetes 不是开箱即用的成品」的关键前提。

## 导读

这篇是「Kubernetes」系列的第一部分，目的是在庞杂的官方文档之外，用尽量少的概念把 Kubernetes 讲通。它从容器本身讲起，再依次介绍 Pod、ReplicaSet、Service、Deployment、ConfigMap、Secret、DaemonSet、Ingress 八个核心对象，并说明它们各自解决前一层留下的什么问题。读完你能得到一张「对象之间谁管谁」的骨架图，也能理解为什么脚本里几乎不会出现裸 Pod 和裸 ReplicaSet，而总是 Deployment + Service 的组合。文中对 Deployment 回滚能力、标准发行版缺失网络组件这两点的说明，属于容易过度期待的地方，值得留意。

---

### 它本不必这么难

上手 [Kubernetes](https://www.yld.io/engineering/kubernetes/) 可能极其困难。互联网上漂浮着太多信息，有时很难找到那些「核心」信息来理解 Kubernetes，尤其是当你看到 [kubernetes.io](https://kubernetes.io/docs/concepts/) 概念页与文档的信息密度时。在这个「Kubernetes」博客系列的第一部分，我们会探索 Kubernetes 的核心概念，建立一个基础认知，从而一起把 Kubernetes 的神秘感去掉。

#### Kubernetes 是什么？

Kubernetes 提供了基础件与积木，让你能为自己的团队搭建一个可用的平台，用来开发和发布。用户可以通过图形界面管理 Kubernetes 集群，也可以用命令式（imperative）和声明式（declarative）的命令行界面，它们被设计用来管理容器化应用与服务的整个生命周期。

你可以把应用扩缩容、执行滚动部署、管理哪些服务应该响应特定请求。它还提供了可扩展的框架，让你的团队可以尽情扩展 Kubernetes 的核心原语，也可以创建自己的概念。

和大多数框架一样，它的一个缺点是：要被称为「开箱即用」的方案，它缺了太多具体功能。标准发行版里不包含「服务之间如何通信」的方案（它甚至不包含网络组件！），不过还存在其他发行版，你也可以自己构建。

#### 容器

容器是一段独立的、可执行的软件，包含运行它所需的一切，例如代码、库和任何外部依赖。它确保运行的东西是完全一致的，即使跑在不同的环境里。这是通过把运行中的代码与它的执行上下文隔离开来实现的。

在 Linux 上，这是通过一个叫 [cgroups](https://www.kernel.org/doc/Documentation/cgroup-v2.txt) 的 API 从 Linux 内核中划出一部分来实现的。它提供了与操作系统之间的高度隔离，但没有 VMware、KVM 这类虚拟化环境带来的运行时性能损耗。

#### Pod

Pod 是 Kubernetes 里能见到的最基础的对象。

[Pod](https://kubernetes.io/docs/concepts/workloads/pods/pod/) 是一组容器的集合，它们共享存储与网络，并附带一份如何运行它们的规格说明。每个 Pod 会被分配自己的 IP 地址，Pod 内的容器共享这个 IP 和端口空间，并可以通过 localhost 互相发现。

Pod 应该被看作一种一次性的（ephemeral）原语。

#### ReplicaSet

[ReplicaSet](https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/) 按照给定的模板运行 `n` 个 Pod。

ReplicaSet 不会被直接使用，但这个资源需要被理解，因为它是你在 Kubernetes 上构建应用的基础积木。

在收到指令时，ReplicaSet 可以扩容或缩容 Pod 的数量到期望值。

#### Service

由于 Pod 是一次性的（ReplicaSet 通过扩缩 Pod 数量进一步强化了这一点），一个问题就出现了：现在几乎不可能引用某个具体的 Pod，除非写一套复杂的逻辑去跟踪拓扑变化。

[Service](https://kubernetes.io/docs/concepts/services-networking/service/) 通过为 Pod 提供一层抽象解决了这个问题，给出了一种可寻址的方式与 Pod 通信。

Service 工作在 OSI 模型的「第四层」（IP 上的 TCP/UDP）。

#### Deployment

[Deployment](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) 管理 ReplicaSet，可用于在应用的不同版本之间执行滚动升级。

这是最常用的资源类型，它通过单一接口为 ReplicaSet 和 Pod 提供了抽象。

在需要更新这个 Deployment 时——比如发布应用的新版本——Deployment 控制器会创建一个新的 ReplicaSet，并管理从旧到新的滚动升级。

截至 Kubernetes 1.11 版本，Deployment 目前不会自动处理回滚。

#### ConfigMap

设计良好的应用应尽量遵循 [12-factor app](https://12factor.net/) 宣言：应用的配置应当保存在「环境」中。不过，常见的安全实践现在指出，把配置存在环境里可能导致 secret 意外泄漏，因为有些应用在失败时会把整个环境打印出来；尽管如此，配置仍应与构建好的应用分离存放，因为配置会随环境（开发、预发、生产）而变。

ConfigMap 解决这个问题的方式是：允许把配置文件以环境变量或文件系统挂载的形式注入 Pod。

#### Secret

Secret 与 ConfigMap 非常相似，顾名思义，它们是「秘密」的 [3][4]。

#### DaemonSet

[DaemonSet](https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/) 确保所有 Node 都运行某个特定的 Pod。这对于在所有 Node 上运行诸如 `fluentd` 这类日志采集 agent 很有用。

也可以通过 [Taint](https://kubernetes.io/docs/concepts/configuration/taint-and-toleration/) 忽略某些 Node。

#### Ingress

大多数情况下，Service 和 Pod 的 IP 地址只能从 Kubernetes 集群内部访问，Service 与互联网流量是隔离的。

「Ingress 是一组规则，允许入站连接到达集群内的 Service。」

它可以用于负载均衡、终止 TLS、提供外部可路由的 URL 等等。Ingress 本身只是另一个 Kubernetes 资源，但在多数情况下，你需要有一个[**Ingress Controller**](https://kubernetes.io/docs/concepts/services-networking/ingress/#ingress-controller)，例如 [Nginx](https://kubernetes.github.io/ingress-nginx/) 或 [Træfik](https://docs.traefik.io/user-guides/crd-acme/)。

> 💡 **译注**：这里的分工常被搞混。Ingress 资源只是一份声明（「host `/api` 转发到 service `api` 的 80 端口」），它自己不会监听任何端口；真正干活的是一组以 Pod 形式运行的 Ingress Controller，它 watch Ingress 资源并据此配置自己的反向代理。所以「Ingress 不生效」通常不是 Ingress YAML 写错，而是集群里根本没有 Controller，或者 Controller 没被 Service 暴露出去。

下图是这些对象在一次外部请求中的典型串接关系：

{{< figure src="/images/posts/cncf/041-kubernetes-core-concepts/01-flow.svg" caption="外部请求依次穿过 Ingress 规则、Service、Pod 与容器：Service 只做 L4 转发，L7 路由与 TLS 终止由 Ingress Controller 完成。" >}}

这些对象并不是平级的，而是层层包裹：Service 靠 selector 选中 Pod，Pod 内的容器共享同一个 network namespace，所以「给 Service 一个稳定地址」实质上是在给一组会漂移的 Pod IP 做代理。Kubernetes 是一个自动化容器编排的平台，让应用能在各式各样的平台上规模化运行，这些平台可以按实现者的意愿混合不同的处理器架构和操作系统。

使用这些核心概念，Kubernetes 能把 Pod 调度到合适的 Node 上，以保证尽可能高的 Pod 密度；具体由 Kubernetes 实现多种算法（例如[装箱问题 Bin Packing](https://en.wikipedia.org/wiki/Bin_packing_problem)）来控制，从而让你获得更高的硬件容量利用率。

原注引用：\[1\] [Kubernetes ConfigMaps and Secrets](https://medium.com/google-cloud/kubernetes-configmaps-and-secrets-68d061f7ab5b)、\[2\] [Kubernetes ConfigMaps and Secrets, part 2](https://medium.com/google-cloud/kubernetes-configmaps-and-secrets-part-2-3dc37111f0dc)、\[3\] [Secret](https://kubernetes.io/docs/concepts/configuration/secret/)、\[4\] [Encrypting data at rest](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/)。

## 总结

- 八个对象其实是一条依赖链：容器 → Pod（共享网络/存储、有独立 IP）→ ReplicaSet（维持副本数）→ Deployment（管理 ReplicaSet 做滚动升级）→ Service（为这堆会漂移的 Pod 提供 L4 稳定入口）→ Ingress（把外部流量接进来）；ConfigMap/Secret 与 DaemonSet 是横向补充。
- 选型上，裸 Pod 只用于调试；裸 ReplicaSet 只在你需要非滚动语义时出现；生产入口基本固定为 Deployment + Service（+ Ingress）。
- 边界要清楚：Service 只做到 L4，L7 的路由、TLS 终止、灰度分流都归 Ingress Controller 或服务网格，别指望 Service 做。
- Kubernetes 1.11 时 Deployment 不自动回滚，升级出问题需要手动 `rollout undo`；这类版本相关的能力边界要对着自己集群的版本核实。
- 标准发行版不含网络组件，Service 之间能不能通取决于你装的 CNI 与发行版选择——这是新手最常见的「文档说可以，我这里不行」的来源。

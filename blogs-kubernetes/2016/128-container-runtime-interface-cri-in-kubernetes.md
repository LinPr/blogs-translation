# 在 Kubernetes 中引入容器运行时接口（CRI）

> 原文标题：Introducing Container Runtime Interface (CRI) in Kubernetes
> 原文链接：https://kubernetes.io/blog/2016/12/container-runtime-interface-cri-in-kubernetes/
> 发布日期：2016-12-19
> 原文作者：Yu-Ju Hong（Google）

---

## 核心要点

- Kubernetes 1.5 以 **Alpha** 形式引入 CRI（Container Runtime Interface），它由 protocol buffers 定义、走 gRPC，让 kubelet 无需重新编译就能接入不同的容器运行时。
- CRI 只有两个 gRPC 服务：`ImageService` 负责拉取/查询/删除镜像，`RuntimeService` 负责 Pod 与容器生命周期以及 exec/attach/port-forward。
- CRI 用 `PodSandbox` 抽象「Pod 的隔离环境」：对 Docker 它是 Linux namespace，对 hypervisor 类运行时它可能是一台虚拟机。
- CRI 选择**命令式的容器级接口**，而不是复用声明式的 Pod 对象：crash-loop backoff、init container 等 Pod 级逻辑继续由 kubelet 实现，避免每个运行时重写一遍。
- 流式请求（exec/attach/port-forward）被改为运行时自己启动 streaming server 并返回地址，kubelet 不再是节点上所有流量的中转瓶颈。
- 1.5 同时内置了 Docker 的 CRI shim，可用 `--feature-gates=StreamingProxyRedirects=true` 加 kubelet 的 `--experimental-cri=true` 试用；当时 cri-o、rktlet、frakti 等实现已在开发中。

## 导读

这篇文章回答的是：为什么 Kubernetes 要把「怎么启动容器」这件事抽成一个接口。在 1.5 之前，Docker 和 rkt 都被直接编进了 kubelet 源码，用的是内部且易变的接口——想支持一个新运行时，既要读懂 kubelet 内部实现，又要长期承担维护成本，这几乎挡住了所有新兴运行时。CRI 用 gRPC 加 protobuf 把这条边界画清楚，kubelet 只当 client，运行时的 shim 当 server。文章交代了接口的两个服务、PodSandbox 的含义、为什么选命令式而非声明式、流式请求如何绕开 kubelet，最后给出用 minikube 尝鲜的完整命令。读完你能理解 CRI 的设计取舍，而不只是记住一个缩写。

---

在 Kubernetes 节点的最底层，是负责启动和停止容器等工作的软件。我们称之为「容器运行时（Container Runtime）」。最广为人知的容器运行时是 Docker，但它并不孤单——事实上，容器运行时这个领域一直在快速演进。作为让 Kubernetes 更具可扩展性的一部分工作，我们一直在为 Kubernetes 中的容器运行时设计一套新的插件 API，名为「CRI」。

**什么是 CRI，Kubernetes 为什么需要它？**

每种容器运行时都有自己的长处，许多用户也希望 Kubernetes 支持更多运行时。在 Kubernetes 1.5 版本中，我们很自豪地引入[容器运行时接口](https://github.com/kubernetes/kubernetes/blob/242a97307b34076d5d8f5bbeb154fa4d97c9ef1d/docs/devel/container-runtime-interface.md)（CRI）——一个插件接口，使 kubelet 能够使用各种各样的容器运行时，而无需重新编译。CRI 由 [protocol buffers](https://developers.google.com/protocol-buffers/) 与 [gRPC API](http://www.grpc.io/)，以及[若干库](https://github.com/kubernetes/kubernetes/tree/release-1.5/pkg/kubelet/server/streaming)组成，更多规范与工具仍在积极开发中。CRI 在 [Kubernetes 1.5](https://kubernetes.io/blog/2016/12/kubernetes-1-5-supporting-production-workloads) 中以 Alpha 形式发布。

支持可互换的容器运行时在 Kubernetes 里并不是新概念。在 1.3 版本中，我们公布了 [rktnetes](https://kubernetes.io/blog/2016/07/rktnetes-brings-rkt-container-engine-to-Kubernetes) 项目，让 [rkt 容器引擎](https://github.com/coreos/rkt)可以作为 Docker 容器运行时之外的另一种选择。然而，Docker 和 rkt 都是通过一套内部且易变的接口，被直接而深度地集成进 kubelet 源码的。这样的集成过程要求对 kubelet 内部有深入理解，并给 Kubernetes 社区带来可观的维护开销。这些因素构成了新兴容器运行时的高入门门槛。通过提供一个定义清晰的抽象层，我们消除了这些门槛，让开发者可以专注于构建自己的容器运行时。这是迈向真正可插拔容器运行时、构建更健康生态的一小步，也是重要的一步。

**CRI 概览**

kubelet 通过 gRPC 框架、经 Unix socket 与容器运行时（或该运行时的 CRI shim）通信，其中 kubelet 充当 client，CRI shim 充当 server。

下图是这层关系——kubelet 不再感知具体运行时，只认两个 gRPC 服务：

{{< figure src="/images/posts/kubernetes/128-container-runtime-interface-cri-in-kubernetes/01-fanout.svg" caption="CRI 把「kubelet 与运行时之间怎么说话」固定成 gRPC 协议：同一份 kubelet 二进制可以对接 Docker、cri-o、rktlet 或 frakti，差别只在于各 shim 对 PodSandbox 的解释。" >}}

protocol buffers [API](https://github.com/kubernetes/kubernetes/blob/release-1.5/pkg/kubelet/api/v1alpha1/runtime/api.proto) 包含两个 gRPC 服务：`ImageService` 和 `RuntimeService`。`ImageService` 提供从仓库拉取镜像、检查镜像、删除镜像的 RPC。`RuntimeService` 包含管理 Pod 与容器生命周期的 RPC，以及与容器交互的调用（exec/attach/port-forward）。一个同时管理镜像与容器的单体容器运行时（例如 Docker 和 rkt）可以通过单个 socket 同时提供这两个服务。socket 可以在 kubelet 中通过 `--container-runtime-endpoint` 和 `--image-service-endpoint` 两个 flag 设置。

**Pod 与容器的生命周期管理**

```
service RuntimeService {

    // Sandbox operations.

    rpc RunPodSandbox(RunPodSandboxRequest) returns (RunPodSandboxResponse) {}  
    rpc StopPodSandbox(StopPodSandboxRequest) returns (StopPodSandboxResponse) {}  
    rpc RemovePodSandbox(RemovePodSandboxRequest) returns (RemovePodSandboxResponse) {}  
    rpc PodSandboxStatus(PodSandboxStatusRequest) returns (PodSandboxStatusResponse) {}  
    rpc ListPodSandbox(ListPodSandboxRequest) returns (ListPodSandboxResponse) {}  

    // Container operations.  
    rpc CreateContainer(CreateContainerRequest) returns (CreateContainerResponse) {}  
    rpc StartContainer(StartContainerRequest) returns (StartContainerResponse) {}  
    rpc StopContainer(StopContainerRequest) returns (StopContainerResponse) {}  
    rpc RemoveContainer(RemoveContainerRequest) returns (RemoveContainerResponse) {}  
    rpc ListContainers(ListContainersRequest) returns (ListContainersResponse) {}  
    rpc ContainerStatus(ContainerStatusRequest) returns (ContainerStatusResponse) {}

    ...  
}
```

一个 Pod 由一组处在隔离环境中、受资源约束的应用容器组成。在 CRI 中，这个环境被称为 PodSandbox。我们有意留出一些空间，让容器运行时根据自身内部运作方式对 PodSandbox 作出不同解释。对基于 hypervisor 的运行时，PodSandbox 可能代表一台虚拟机；对其他运行时（例如 Docker），它可能是 Linux namespace。PodSandbox 必须遵守 Pod 的资源规格。在 v1alpha1 API 中，这一点是通过把 Pod 内所有进程都放进 kubelet 创建并传给运行时的 Pod 级 cgroup 来实现的。

在启动 Pod 之前，kubelet 调用 `RuntimeService.RunPodSandbox` 来创建环境，其中包括为 Pod 配置网络（例如分配 IP）。PodSandbox 一旦激活，各个容器就可以被独立地创建/启动/停止/删除。要删除 Pod，kubelet 会先停止并删除容器，再停止并删除 PodSandbox。

kubelet 负责通过上述 RPC 管理容器的生命周期，触发容器生命周期钩子以及 liveness/readiness 检查，同时遵守 Pod 的重启策略。

> 💡 **译注**：PodSandbox 是 CRI 里最容易被忽略却最关键的抽象。在没有它的设计里，kubelet 必须自己知道「这个运行时的隔离边界是什么」；而有了 Sandbox，kubelet 只需说「给我一个能装容器的环境」，至于这个环境是几个 namespace 还是一台 VM，由运行时决定。这也是后来 Kata Containers 这类安全容器能在不改 kubelet 的前提下接入的原因。

**为什么是命令式的、以容器为中心的接口？**

Kubernetes 有一个声明式 API，其中包含 *Pod* 资源。我们考虑过的一种设计是让 CRI 在其抽象中复用声明式的 *Pod* 对象，把实现与执行自身控制逻辑以达到期望状态的自由交给容器运行时。那会大幅简化 API，并让 CRI 适用于更广泛谱系的运行时。我们在设计阶段早期讨论过这种做法，最终因几个原因决定不采用。首先，kubelet 中有许多 Pod 级特性和特定机制（例如 crash-loop backoff 逻辑），要所有运行时重新实现它们是沉重的负担。其次，更重要的是，Pod 规范当时（现在也是）仍在快速演进。许多新特性（例如 init container）只要 kubelet 直接管理容器，就不需要对底层容器运行时作任何改动。CRI 采用命令式的容器级接口，使运行时可以共享这些通用特性，从而获得更好的开发迭代速度。这并不意味着我们偏离了「电平触发（level triggered）」哲学——kubelet 仍然负责确保实际状态被驱动向声明状态。

**Exec/attach/port-forward 请求**

```
service RuntimeService {

    ...

    // ExecSync runs a command in a container synchronously.  
    rpc ExecSync(ExecSyncRequest) returns (ExecSyncResponse) {}  
    // Exec prepares a streaming endpoint to execute a command in the container.  
    rpc Exec(ExecRequest) returns (ExecResponse) {}  
    // Attach prepares a streaming endpoint to attach to a running container.  
    rpc Attach(AttachRequest) returns (AttachResponse) {}  
    // PortForward prepares a streaming endpoint to forward ports from a PodSandbox.  
    rpc PortForward(PortForwardRequest) returns (PortForwardResponse) {}

    ...  
}
```

Kubernetes 提供了一些让用户与 Pod 及其容器交互的特性（例如 `kubectl exec/attach/port-forward`）。今天的 kubelet 要么调用容器运行时的原生方法，要么使用节点上可用的工具（例如 `nsenter` 和 `socat`）来支持这些特性。使用节点上的工具不是可移植的方案，因为大多数工具都假定 Pod 是用 Linux namespace 隔离的。在 CRI 中，我们在 API 里显式定义了这些调用，以允许运行时相关（runtime-specific）的实现。

今天 kubelet 实现中的另一个潜在问题是：kubelet 处理所有流式请求的连接，因此它可能成为节点网络流量的瓶颈。在设计 CRI 时，我们吸收了这条反馈，允许运行时消除这个中间人。容器运行时可以在收到请求时启动一个独立的 streaming server（并且潜在地把这部分资源用量记到 Pod 头上！），然后把该 server 的位置返回给 kubelet。kubelet 再把这个信息返回给 Kubernetes API server，后者直接向运行时提供的 server 打开一条流式连接，并将其与客户端对接。

CRI 还有许多其他方面没有在这篇博文中涉及。全部细节请参阅[设计文档与提案列表](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-node/container-runtime-interface.md#design-docs-and-proposals)。

**当前状态**

尽管 CRI 仍处于早期阶段，已经有若干项目在开发通过 CRI 集成容器运行时的实现。下面举几个例子：

- [cri-o](https://cri-o.io/)：符合 OCI 规范的运行时。
- [rktlet](https://github.com/kubernetes-incubator/rktlet)：rkt 容器运行时。
- [frakti](https://github.com/kubernetes/frakti)：基于 hypervisor 的容器运行时。
- [docker CRI shim](https://github.com/kubernetes/kubernetes/tree/release-1.5/pkg/kubelet/dockershim)。

如果你有兴趣尝试这些替代运行时，可以关注各个仓库获取最新进展与说明。

对有兴趣集成新容器运行时的开发者，请参阅[开发者指南](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-node/container-runtime-interface.md)了解该 API 的已知限制与问题。我们正在积极吸收早期开发者的反馈来改进 API。开发者应当预期偶发的 API 破坏性变更（毕竟它还是 Alpha）。

**试用新的 CRI-Docker 集成**

kubelet 目前还没有默认使用 CRI，但我们正在积极推动这件事。第一步是用 CRI 重新集成 Docker 与 kubelet。在 1.5 版本中，我们扩展了 kubelet 以支持 CRI，并为 Docker 增加了一个内置的 CRI shim。这让 kubelet 可以代表 Docker 启动 gRPC server。要试用新的 kubelet-CRI-Docker 集成，你只需用 `--feature-gates=StreamingProxyRedirects=true` 启动 Kubernetes API server 以启用新的流式重定向特性，然后用 `--experimental-cri=true` 启动 kubelet。

除少数[缺失特性](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-node/container-runtime-interface.md#docker-cri-integration-known-issues)外，新的集成已持续通过主要的端到端测试。我们计划很快扩大测试覆盖范围，并希望社区积极报告问题，以帮助完成这次过渡。

**在 Minikube 中使用 CRI**

如果你想试用新的集成，但还没时间在云端起一个新测试集群，[minikube](https://github.com/kubernetes/minikube) 是一个能快速拉起本地集群的好工具。开始之前，请按[说明](https://github.com/kubernetes/minikube)下载并安装 minikube。

1. 查看可用的 Kubernetes 版本，挑一个最新的 1.5.x 版本。我们以 v1.5.0-beta.1 为例。

```
$ minikube get-k8s-versions
```

2. 启动一个带内置 docker CRI 集成的 minikube 集群。

```
$ minikube start --kubernetes-version=v1.5.0-beta.1 --extra-config=kubelet.EnableCRI=true --network-plugin=kubenet --extra-config=kubelet.PodCIDR=10.180.1.0/24 --iso-url=http://storage.googleapis.com/minikube/iso/buildroot/minikube-v0.0.6.iso
```

`--extra-config=kubelet.EnableCRI=true` 打开 kubelet 中的 CRI 实现。`--network-plugin=kubenet` 和 `--extra-config=kubelet.PodCIDR=10.180.1.0/24` 把网络插件设为 kubenet，并确保给节点分配一个 PodCIDR。你也可以改用不依赖 PodCIDR 的 cni 插件。`--iso-url` 设置 minikube 启动节点所使用的 iso 镜像。示例中使用的镜像……（原文本句即在此中断。）

3. 查看 minikube 日志，确认 CRI 已启用。

```
$ minikube logs | grep EnableCRI

I1209 01:48:51.150789    3226 localkube.go:116] Setting EnableCRI to true on kubelet.
```

4. 创建一个 Pod 并检查它的状态。你应该会看到 `SandboxReceived` 事件，这就是 kubelet 正在使用 CRI 的证据！

```
$ kubectl run foo --image=gcr.io/google\_containers/pause-amd64:3.0

deployment "foo" created

$ kubectl describe pod foo

...

... From                Type   Reason          Message  
... -----------------   -----  --------------- -----------------------------

...{default-scheduler } Normal Scheduled       Successfully assigned foo-141968229-v1op9 to minikube  
...{kubelet minikube}   Normal SandboxReceived Pod sandbox received, it will be created.

...
```

*注意：在启用了 CRI 的 minikube 中，`kubectl attach/exec/port-forward` 尚不可用，但这[会在更新版本的 minikube 中解决](https://github.com/kubernetes/minikube/issues/896)。*

**社区**

CRI 由 Kubernetes [SIG-Node](https://github.com/kubernetes/community/blob/master/README.md#special-interest-groups-sig) 社区积极开发与维护。我们很希望听到你的反馈。要加入社区：

- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上提交 issue 或特性请求
- 加入 [Slack](https://kubernetes.slack.com/) 上的 #sig-node 频道
- 订阅 [SIG-Node 邮件列表](mailto:kubernetes-sig-node@googlegroups.com)
- 关注 Twitter [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

---

## 总结

- CRI 解决的是「边界」问题而不是「功能」问题：它没有给 Kubernetes 增加新能力，只是把 kubelet 与运行时之间的契约固定成 protobuf + gRPC，从而让运行时可以独立演进。
- 两个服务的划分对应两类关注点：`ImageService` 管镜像生命周期，`RuntimeService` 管 PodSandbox 与容器生命周期，单体运行时可以用一个 socket 同时提供二者。
- 选命令式接口是刻意的取舍：把 Pod 级语义（backoff、init container、lifecycle hook）留在 kubelet，才能让所有运行时免费获得这些行为，也才能跟上 Pod 规范的快速演进。
- 流式请求的「运行时自建 server + 返回地址」是为扩展性做的重构：kubelet 从数据面退回控制面，代价是多了一次重定向（因此需要 `StreamingProxyRedirects` 这个 feature gate）。
- 最实际的坑是版本预期：1.5 的 CRI 是 Alpha，kubelet 默认不走 CRI，且 minikube 里 attach/exec/port-forward 尚不可用，试用时要按文中命令显式打开开关。

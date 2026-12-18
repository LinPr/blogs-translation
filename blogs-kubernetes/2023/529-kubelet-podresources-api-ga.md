# Kubernetes 1.28：节点 podresources API 晋级 GA

> 原文标题：Kubernetes 1.28: Node podresources API Graduates to GA
> 原文链接：https://kubernetes.io/blog/2023/08/23/kubelet-podresources-api-ga/
> 发布日期：2023-08-23
> 原文作者：Francesco Romani (Red Hat)

---

## 核心要点

- podresources API 是 kubelet 在**节点本地**提供的 gRPC 接口，暴露被独占分配给容器的计算资源；随 Kubernetes 1.28 正式 GA。
- 它替代的是「直接读 resource managers 的 state 文件」这种脆弱做法——那些文件的路径和格式属于内部实现细节，项目保留随时更改的权利。
- 接口能力逐年扩展：v1.20 起 `List` 除设备外还报告 CPU 核、内存区域（含 hugepages）与 NUMA 局部性；v1.21 增加 `GetAllocatableResources`；v1.27 增加 `Get`（目前仍是 Alpha）。
- 端点位于节点本地：Linux 上走 unix socket `/var/lib/kubelet/pod-resources/kubelet.sock`，Windows 上走命名管道。
- 使用时有两个容易踩的坑：即使只读数据，gRPC 请求/响应模型也要求对该 socket **读写**挂载；kubelet 有硬编码的全局限流，行为异常的客户端会把配额吃光。
- 项目尚未提供可直接使用的客户端包，官方建议的做法是在自己项目里重新实现客户端。

## 导读

独占 CPU 核、独占内存区域、把 GPU 这类设备直接分给容器——这些能力让高吞吐或低延迟负载跑得更稳，但随之出现一个问题：监控代理怎么知道「哪个 Pod 拿到了哪几颗核、哪几块卡」？在 podresources API 之前，唯一办法是去读 kubelet 内部的状态文件，而那是随时可能变的实现细节。这篇文章说清了这个 API 的定位、能力演进和消费方式，也把几个容易让人踩坑的细节摊开了讲：socket 必须读写挂载、限流是全局硬编码的、没有官方客户端包。对要写设备监控或 NUMA 感知调度的人来说，这是一份很实在的接入说明。

---

podresources API 是由 kubelet 在节点本地提供的一个 API，用于暴露被独占分配给容器的计算资源。随着 Kubernetes 1.28 的发布，该 API 现已正式可用（Generally Available）。

## 它解决了什么问题？

kubelet 可以为容器分配独占资源，比如 [CPU——授予对完整核心的独占访问](https://kubernetes.io/docs/tasks/administer-cluster/cpu-management-policies/)，或者[内存——内存区域或 hugepages](https://kubernetes.io/docs/tasks/administer-cluster/memory-manager/)。需要高性能、低延迟（或两者兼有）的工作负载会利用这些特性。kubelet 还可以[把设备分配给容器](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/device-plugins/)。这些实现独占分配的特性统一被称为「资源管理器」（resource managers）。

如果没有 podresources 这样的 API，了解资源分配情况的唯一办法就是读取资源管理器使用的状态文件。这虽然出于无奈，但问题在于这些文件的路径和格式都属于内部实现细节。尽管它们非常稳定，项目仍保留随意更改的权利。因此，消费状态文件的内容既脆弱也不受支持，正在这样做的项目被建议考虑迁移到 podresources API 或其他受支持的 API。

> 💡 **译注**：这里的「脆弱」不是指文件明天就会变，而是指它不在任何兼容性承诺的保护范围内。监控代理直接读内部状态文件，本质上是把 kubelet 的实现细节固化成了外部契约：升级 kubelet 就可能静默拿到错的（甚至空的）数据，而且不会有人替你检查。提供一个正式 API 的意义，就是把这份隐式依赖变成受版本约束的显式契约。

## API 概览

podresources API [最初是为了支持设备监控而提出的](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/device-plugins/#monitoring-device-plugin-resources)。要让监控代理工作，一个关键前提是能内省由 kubelet 执行的设备分配情况。服务于这一目的正是该 API 的初衷。API 的第一个迭代只实现了一个函数 `List`，用于返回设备与容器之间分配关系的信息。该 API 目前被 [multus CNI](https://github.com/k8snetworkplumbingwg/multus-cni) 和 [GPU 监控工具](https://github.com/NVIDIA/dcgm-exporter) 使用。

自诞生以来，podresources API 的覆盖范围从设备管理器扩展到其他资源管理器。从 Kubernetes 1.20 开始，`List` API 还会报告 CPU 核与内存区域（包括 hugepages）；该 API 也会报告设备的 NUMA 局部性，而 CPU 和内存的局部性可以从系统中推断出来。

在 Kubernetes 1.21 中，该 API [新增了](https://github.com/kubernetes/enhancements/blob/master/keps/sig-node/2403-pod-resources-allocatable-resources/README.md) `GetAllocatableResources` 函数。这个更新的 API 与既有的 `List` API 互补，使监控代理能够确定尚未被分配的资源，从而支撑起构建在 podresources API 之上的新功能，例如 [NUMA 感知的调度器插件](https://github.com/kubernetes-sigs/scheduler-plugins/blob/master/pkg/noderesourcetopology/README.md)。

最后，在 Kubernetes 1.27 中又引入了另一个函数 `Get`，以便更友好地支持 CNI meta 插件——它让访问某个特定 Pod 被分配的资源变得更简单，而不必先把节点上所有 Pod 的资源过滤一遍。`Get` 函数目前处于 Alpha 级别。

## 消费该 API

podresources API 由 kubelet 在它自己运行的那个节点上本地提供服务。在类 unix 系统上，端点通过 unix 域套接字提供，默认路径是 `/var/lib/kubelet/pod-resources/kubelet.sock`。在 Windows 上，端点通过命名管道提供，默认路径是 `npipe://\\.\pipe\kubelet-pod-resources`。

为了让容器化的监控应用能够消费该 API，需要把这个 socket 挂载进容器。一个好做法是挂载 podresources socket 端点所在的**目录**，而不是直接挂载 socket 文件本身。这样可以确保在 kubelet 重启之后，容器化的监控应用能够重新连接到 socket。

下面是一个假想的、消费 podresources API 并以 DaemonSet 方式部署的监控代理的清单示例：

```
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: podresources-monitoring-app
  namespace: monitoring
spec:
  selector:
    matchLabels:
      name: podresources-monitoring
  template:
    metadata:
      labels:
        name: podresources-monitoring
    spec:
      containers:
      - args:
        - --podresources-socket=unix:///host-podresources/kubelet.sock
        command:
        - /bin/podresources-monitor
        image: podresources-monitor:latest  # just for an example
        volumeMounts:
        - mountPath: /host-podresources
          name: host-podresources
      serviceAccountName: podresources-monitor
      volumes:
      - hostPath:
          path: /var/lib/kubelet/pod-resources
          type: Directory
        name: host-podresources
```

![podresources API 只活在节点本地：kubelet 通过 socket 把独占分配结果暴露给同节点的监控代理与 NUMA 感知调度插件，不存在跨节点的中心端点。](/images/posts/kubernetes/529-kubelet-podresources-api-ga/01-api-topology.svg)

希望你能觉得以编程方式消费 podresources API 是一件直截了当的事。kubelet API 包提供了协议文件和 Go 类型定义；不过项目目前还未提供客户端包，现有代码不应被直接使用。[推荐](https://github.com/kubernetes/kubernetes/blob/v1.28.0-rc.0/pkg/kubelet/apis/podresources/client.go#L32)的做法是在你自己的项目中重新实现客户端，把相关函数复制粘贴过去——例如 multus 项目就是[这么做的](https://github.com/k8snetworkplumbingwg/multus-cni/blob/v4.0.2/pkg/kubeletclient/kubeletclient.go)。

在运维这个消费 podresources API 的容器化监控应用时，有几点值得强调，以避免「踩坑」时刻：

- 尽管该 API 只暴露数据，并且按设计不允许客户端修改 kubelet 状态，但 gRPC 的请求/响应模型要求对 podresources API 的 socket 具备读写访问权限。换句话说，无法把容器的挂载限制为 `ReadOnly`。
- 允许多个客户端连接到 podresources socket 并消费该 API，因为它是无状态的。
- kubelet 具备[内置限流](https://github.com/kubernetes/kubernetes/pull/116459)，用于缓解来自行为异常或恶意消费者的本地拒绝服务攻击。API 的消费者必须能容忍服务端返回的限流错误。该限流目前是硬编码且全局的，因此行为异常的客户端可以吃光所有配额，进而可能让行为正常的客户端饿死。

## 未来的增强

出于历史原因，podresources API 的规范不如典型的 Kubernetes API（例如 Kubernetes HTTP API 或容器运行时接口）那么精确。这导致在边界情况下存在未定义行为。一项[工作](https://issues.k8s.io/119423)正在进行，以纠正这一状况并获得更精确的规范。

[动态资源分配（Dynamic Resource Allocation，DRA）](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/3063-dynamic-resource-allocation)基础设施是对资源管理的一次重大改造。它与 podresources API 的[集成](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/3695-pod-resources-for-dra)已经在进行中。

另一项[工作](https://issues.k8s.io/119817)也在进行，目标是推荐或创建一个可直接使用的参考客户端包。

## 参与其中

该特性由 [SIG Node](https://github.com/Kubernetes/community/blob/master/sig-node/README.md) 推动。欢迎加入我们，与社区建立联系，并分享你围绕上述特性以及其他方面的想法和反馈。期待听到你的声音！

---

## 总结

- **定位**：podresources API 是节点本地 API，不是集群级 API；它的作用是把 kubelet 内部「谁独占了哪颗核、哪块内存、哪张卡」这一事实，以受支持的契约形式对外暴露。
- **演进路径**：`List`（设备，后扩展到 CPU/内存/NUMA）→ `GetAllocatableResources`（v1.21，剩余可分配）→ `Get`（v1.27，单 Pod 查询，仍 Alpha）。GA 覆盖的是 `List` 与 `GetAllocatableResources`。
- **接入要点**：挂载目录而非单个 socket 文件，以便 kubelet 重启后自动重连；socket 必须读写挂载，`ReadOnly` 会失败。
- **容易忽略的风险**：限流是全局硬编码的，一个异常客户端能让所有监控同时失效，客户端必须实现退避并容忍限流错误。
- **客户端状态**：没有官方客户端包，官方建议在项目内自行实现，参考 multus 的做法。
- **向前看**：DRA 集成与更精确的 API 规范都在推进中，接口形态后续仍会变化。

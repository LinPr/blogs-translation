# Kubernetes 1.26：Device Manager 正式 GA

> 原文标题：Kubernetes 1.26: Device Manager graduates to GA
> 原文链接：https://kubernetes.io/blog/2022/12/19/devicemanager-ga/
> 发布日期：2022-12-19
> 原文作者：Swati Sehgal (Red Hat)

---

## 核心要点

- 设备插件框架自 v1.8 引入、v1.10 转为 Beta，随 Kubernetes **v1.26** 发布，kubelet 内的 **Device Manager 转为 GA**。
- 通信方式是 Unix socket 上的 gRPC：设备插件作为 server 提供设备发现、上报（作为 extended resource）与分配；Device Manager 连接 kubelet 提供的 `Registration` 服务完成注册。
- 之后补齐了三个可选 gRPC 端点：`GetDevicePluginOptions`（声明支持哪些可选能力）、`GetPreferredAllocation`（准入时给出更优的分配偏好）、`PreStartContainer`（每次启动容器前执行设备级重配，如重刷 FPGA）。
- 注册语义收紧：设备插件**必须**先启动自己的 gRPC 服务再向 kubelet 注册，这两步不再是异步的。
- **Device Plugin API 本身仍未 stable**，最新版本是 `v1beta1`；社区计划引入 `v1beta2` 以同时服务多个插件 API 版本，另有 KEP-3162 提案增加 `Deallocate` 与 `PostStopContainer`。
- 1.26 同期引入的 Dynamic Resource Allocation 正是为设备插件难以表达的复杂需求（解耦 Pod 生命周期、设备共享、自定义参数、网络附接资源）准备的。

## 导读

GA 的是 kubelet 里的那个「中间人」，不是 API——这是本文最容易被误读的一点。Device Manager 负责把厂商插件上报的设备变成调度器看得懂的 extended resource，并在容器准入时把设备真的分配出去。1.26 之所以把它标为 Stable，是因为它在过去十几个版本里补齐了发现、分配、注册时序这些关键路径。读完你会清楚 kubelet 与插件之间谁调用谁、那几个可选端点各解决什么问题，以及为什么 DRA 出现之后设备插件并不会消失。

---

设备插件框架在 Kubernetes v1.8 版本中引入，它是一个与厂商无关的框架，用于在不修改 Kubernetes 核心的前提下实现外部设备的发现、上报与分配。该特性在 v1.10 转为 Beta。随着 Kubernetes v1.26 的发布，Device Manager 现已正式可用（GA）。

在 kubelet 内部，Device Manager 通过 Unix socket 上的 gRPC 与设备插件通信。Device Manager 与设备插件都同时扮演 gRPC server 与 client 的角色，分别提供与连接各自暴露的 gRPC 服务。设备插件提供的 gRPC 服务由 kubelet 连接，用于设备发现、上报（作为 extended resource）与分配。而 Device Manager 连接的则是 kubelet 提供的 `Registration` gRPC 服务，以此向 kubelet 注册自己。

一个 Pod 如何申请由设备插件暴露给集群的设备，请参阅文档中的[示例](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/device-plugins/#example-pod)。

以下是一些设备插件的示例实现：

- [AMD GPU device plugin](https://github.com/ROCm/k8s-device-plugin)
- [Collection of Intel device plugins for Kubernetes](https://github.com/intel/intel-device-plugins-for-kubernetes)
- [NVIDIA device plugin for Kubernetes](https://github.com/NVIDIA/k8s-device-plugin)
- [SRIOV network device plugin for Kubernetes](https://github.com/k8snetworkplumbingwg/sriov-network-device-plugin)

## 设备插件框架引入以来的重要进展

### kubelet API 迁移到 kubelet staging 仓库

面向外部的 `deviceplugin` API 包在 v1.17 从 `k8s.io/kubernetes/pkg/kubelet/apis/` 迁移到了 `k8s.io/kubelet/pkg/apis/`。这次变更背后的理由详见 [Move external facing kubelet apis to staging](https://github.com/kubernetes/kubernetes/pull/83551)。

### 设备插件 API 的更新

新增的 gRPC 端点：

1. `GetDevicePluginOptions` 由设备插件用来把选项告知 `DeviceManager`，以表明是否支持 `PreStartContainer`、`GetPreferredAllocation` 或其他未来可能出现的可选调用，以及这些调用是否可以在此设备被提供给容器之前调用。
2. `GetPreferredAllocation` 让设备插件把分配偏好回传给 `DeviceManager`，以便后者把这一信息纳入分配决策。`DeviceManager` 会在 Pod 准入时调用插件，要求它从可用设备列表中给出指定数量的一组优先设备，从而做出更有依据的决定。例如，在给容器分配设备时指定设备间约束，以表达「优先选择互联最好的一组设备」。
3. `PreStartContainer` 在每次容器启动之前调用（前提是设备插件在注册阶段声明了支持）。它让设备插件对已申请的设备执行特定操作，例如在容器开始运行前重新配置或重编程 FPGA。

引入这些变更的 Pull Request 如下：

1. [Invoke preStart RPC call before container start, if desired by plugin](https://github.com/kubernetes/kubernetes/pull/58282)
2. [Add GetPreferredAllocation() call to the v1beta1 device plugin API](https://github.com/kubernetes/kubernetes/pull/92665)

引入上述端点之后，kubelet 内的 Device Manager 与设备插件的交互如下图所示：

下图展示 kubelet 内 Device Manager 与设备插件之间的交互：

![Device Manager 与设备插件的 gRPC 交互：插件作为 server 提供 ListAndWatch 与 Allocate，kubelet 作为 client 调用；而注册方向相反，由插件连接 kubelet 暴露的 Registration 服务。图中下方是注册阶段声明的三个可选端点。](/images/posts/kubernetes/478-devicemanager-ga/01-device-plugin-arch.svg)

### 设备插件注册流程语义的变化

设备插件代码经过重构，把 `plugin` 包从 `devicemanager` 包中拆出来，为引入 `v1beta2` 设备插件 API 做铺垫。这将允许在 `devicemanager` 中支持同时服务多个设备插件 API。

伴随这次重构，设备插件现在**必须**先开始提供自己的 gRPC 服务，然后再向 kubelet 注册。此前这两个操作是异步的，插件可以先注册再启动 gRPC server，而现在不行了。更多细节见 [PR #109016](https://github.com/kubernetes/kubernetes/pull/109016) 与 [Issue #112395](https://github.com/kubernetes/kubernetes/issues/112395)。

### 动态资源分配

在 Kubernetes 1.26 中，受 Kubernetes 处理[持久卷](https://kubernetes.io/docs/concepts/storage/persistent-volumes/)方式的启发，引入了[动态资源分配](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/)，以满足那些资源需求更复杂的设备，例如：

1. 把设备初始化与分配从 Pod 生命周期中解耦。
2. 支持在容器与 Pod 之间动态共享设备。
3. 支持资源特有的自定义参数。
4. 支持与资源相关的 setup 与 cleanup 动作。
5. 支持网络附接资源，而不仅仅是节点本地资源。

> 💡 **译注**：为什么设备插件框架走了这么多年还需要 DRA？因为设备插件模型有三个硬约束：设备必须在容器创建前就分配好（无法先准备再分配）、设备绑定在单个节点上、分配逻辑只能靠插件自己的 gRPC 语义表达。DRA 把这些约束换成了「声明 + 延迟分配」：先用 `ResourceClaim` 说清要什么，等 Pod 真要调度了再由驱动决定怎么给。因此 DRA 不是替代设备插件，而是覆盖「单节点、单整数、立即分配」之外的那一类需求。

## 设备插件 API 现在 stable 了吗？

没有，设备插件 API 仍然不是 stable 的；目前可用的最新设备插件 API 版本是 `v1beta1`。社区有计划引入 `v1beta2` API，以同时服务多个插件 API。按 API 拆分调用、各自带请求/响应类型，将允许在不显式提升 API 版本的前提下支持更新的 API 版本。

除此之外，社区中还有引入额外端点的既有提案：[KEP-3162: Add Deallocate and PostStopContainer to Device Manager API](https://github.com/kubernetes/enhancements/issues/3162)。

---

## 总结

- **GA 的边界要说清**：Stable 的是 kubelet 侧的 Device Manager 实现；Device Plugin API 仍是 `v1beta1`，插件作者不需要也不应该改协议。
- **调用关系容易搞反**：插件是 server，kubelet 是 client（`ListAndWatch`、`Allocate`）；但注册是反过来的——插件连 kubelet 的 `Registration` 服务。
- **三个可选端点各有明确用途**：`GetDevicePluginOptions` 声明能力、`GetPreferredAllocation` 优化分配决策、`PreStartContainer` 做设备级预配置。
- **注册时序是硬要求**：必须先起 gRPC 服务再注册。老插件若还保持「先注册后起服务」的顺序，会在 kubelet 侧表现为注册失败或调用超时。
- **长期方向**：`v1beta2` 解决多版本并存，KEP-3162 补上 `Deallocate`/`PostStopContainer` 让设备释放与清理也有明确钩子；复杂设备需求则交给 DRA。

一句话概括：Device Manager 转 GA 意味着「设备能被稳定地发现、上报和分配」这件事终于被认定为成熟能力，但设备插件协议本身仍在演进，写插件时别把 beta 当成 stable。

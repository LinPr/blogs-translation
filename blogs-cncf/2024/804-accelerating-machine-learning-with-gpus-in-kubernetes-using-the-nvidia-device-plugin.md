# 在 Kubernetes 中用 NVIDIA Device Plugin 加速机器学习

> 原文标题：Accelerating Machine Learning with GPUs in Kubernetes using the NVIDIA Device Plugin
> 原文链接：https://www.cncf.io/blog/2024/04/30/accelerating-machine-learning-with-gpus-in-kubernetes-using-the-nvidia-device-plugin/
> 发布日期：2024-04-30
> 原文作者：Keegan McCallum

---

## 核心要点

- NVIDIA Device Plugin 是一个 DaemonSet，把每个节点上的 GPU 数量注册成 `nvidia.com/gpu` 扩展资源，让 Pod 像申请 cpu / memory 一样申请 GPU。
- 它只负责「发现 + 上报 + 健康检查」，真正把 GPU 设备注入容器的是 NVIDIA 驱动（版本 ~= 384.81）加 nvidia-container-toolkit（>= 1.7.0），Kubernetes 需 >= 1.10。
- 三种共享方式的取舍很明确：time-slicing 无任何隔离（一个 Pod 崩了同卡上的都崩）、MIG 是当前最完整的隔离方案但仅 Ampere 及更新架构支持、MPS 支持面最广且细粒度但要严格隔离就不能选它。
- 不给容器设 `nvidia.com/gpu` 的 limit，节点上所有 GPU 都会暴露进容器——这是最容易踩的一个坑。
- 用 Helm 一条 `helm upgrade -i` 就能装好，写入时 chart 版本为 v0.14.5；生产环境还需要配合节点 taint 与 Pod toleration，否则 device plugin 会跑到没有 GPU 的节点上。

## 导读

生成式 AI 把 GPU 从「专用加速卡」变成了集群里的稀缺资源，而 Kubernetes 本身并不认识 GPU——它只认识 CPU、内存这类内置资源。这篇来自 SuperOrbital 的文章讲的就是中间那层黏合剂：NVIDIA Device Plugin 如何把物理 GPU 变成可调度、可限额、可监控的 Kubernetes 资源。文章覆盖了从安装前提、Helm 部署，到 time-slicing / MIG / MPS 三种 GPU 共享策略的取舍，最后给出一个最小可用的 GPU Pod 清单。读完之后你应该能回答两个问题：我的场景该选哪种共享方式，以及为什么很多 GPU 集群的利用率低得离谱。

---

## 引言

生成式 AI 眼下正处在高光时刻，其中一个很重要的原因是训练和推理这些模型所消耗的算力规模实在惊人。Kubernetes [彻底改变了我们大规模部署和管理应用的方式](https://superorbital.io/blog/the-cf-vs-k8s-vision-of-devops/)，因此自然成为构建大规模计算平台的首选。

GPU 凭借并行处理能力和高内存带宽，已经成为加速机器学习任务的事实标准硬件。NVIDIA 的 CUDA 平台则成长为 GPU 计算领域的主导框架，让开发者能把 GPU 算力用于各类应用。把 Kubernetes 的能力与现代 GPU（比如 NVIDIA H100）的极端并行算力结合起来，组织正在把计算机能做到的事情往前推：从生成逼真的视频，到分析整本小说规模的文本并准确回答关于内容的问题。

不过，在 Kubernetes 环境里编排 GPU 加速负载有它自己的一套难题。NVIDIA Device Plugin 就是为解决这些难题而生的：它与 Kubernetes 无缝集成，把每个节点上的 GPU 暴露出来、监控它们的健康状态、并让容器能够使用这些加速器。把这两个各自领域里最优秀的方案组合起来，组织就能搭建健壮、高性能的计算平台，去支撑下一代的智能软件。

## 认识 Kubernetes 上的 NVIDIA Device Plugin

NVIDIA Device Plugin 是一个 Kubernetes DaemonSet，用来简化整个集群范围内 GPU 资源的管理。它的核心职能是自动暴露每个节点上的 GPU 数量，使这些 GPU 可被发现、并可被 Kubernetes 调度器分配。这样一来，Pod 就能以类似申请 cpu 和 memory 的方式申请和消耗 GPU 资源。

在底层，device plugin 与每个节点上的 kubelet 通信，向它提供可用 GPU 及其容量的信息。它同时监控 GPU 的健康状态，确保它们工作在正常状态，并把任何问题上报给 Kubernetes。

NVIDIA Device Plugin 带来的好处包括：

1. 自动的 GPU 发现与分配，免去在每个节点上手工配置 GPU 资源的必要。
2. 与 Kubernetes 无缝集成，可以用熟悉的工具和工作流来管理 GPU。
3. GPU 健康监控，让 Kubernetes 能为 GPU 加速负载维持稳定性与可靠性。
4. 资源分享，允许多个 Pod 共用同一块 GPU——在 GPU 既稀缺又昂贵的今天，这一点至关重要。

{{< figure src="/images/posts/cncf/804-accelerating-machine-learning-with-gpus-in-kubernetes-using-the-nvidia-device-plugin/01-device-plugin-arch.svg"
    caption="device plugin 位于 kubelet 与物理 GPU 之间：向下枚举设备并上报健康，向上把 GPU 暴露成 nvidia.com/gpu 扩展资源供调度器分配。" >}}

## 安装与配置 NVIDIA Device Plugin

### 前提条件

- 确保 GPU 节点上已安装必要的 NVIDIA 驱动（版本 ~= 384.81）。
- 在每个 GPU 节点上[安装 nvidia-container-toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)（版本 >= 1.7.0）。
- 把 [nvidia-container-runtime 配置](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html#configuring-containerd-for-kubernetes)为 Docker 或 containerd 的默认 runtime。
- Kubernetes 版本 >= 1.10。
- 如果用的是 AWS EKS 这类托管服务，那么在使用 GPU 节点时这些前提默认已经被处理好。

### 部署 Device Plugin

首先用 `helm` 安装这个 daemonset。要把最新版本（写作本文时为 v0.14.5）以默认设置装进集群，最基础的命令是：

```
helm upgrade -i nvdp nvidia-device-plugin \
  --repo https://nvidia.github.io/k8s-device-plugin \
  --namespace nvidia-device-plugin \
  --create-namespace \
  --version v0.14.5
```

这会把一个名为 `nvdp` 的 Helm release 以默认设置安装（或升级）到 `nvidia-device-plugin` 命名空间里。

这样得到的是一套基础配置，但有很多理由促使你通过 `values.yaml` 定制这个 chart。下面会深入讲几个最常用的选项以及一些最佳实践，完整的 values 列表可以在[这里](https://github.com/NVIDIA/k8s-device-plugin/blob/v0.14.5/deployments/helm/nvidia-device-plugin/values.yaml)看到。你很可能需要给 GPU 节点打上 taint（具体方法取决于你的 Kubernetes 环境以及节点是如何供应的），然后配置 toleration，确保 device plugin 只会被调度到带 GPU 的节点上。这类配置会在[本系列第 2 篇](https://superorbital.io/blog/gpu-kubernetes-nvidia-advanced-troubleshooting/)里更深入地展开。

> 💡 **译注**：为什么 GPU 不能像 CPU 那样「有多少核就报多少核」？因为 CPU、内存是 kubelet 内置资源，数量由操作系统直接给出；而 GPU 种类多、驱动版本各异、还要区分健康与不健康、要不要按 MIG 切片暴露，这些信息只有厂商自己知道。Kubernetes 的解法是留一个扩展点（device plugin 的 gRPC 接口），让厂商实现 `ListAndWatch` / `Allocate` 两个方法，用 `nvidia.com/gpu` 这种带域名的自定义资源名把设备报上来。这也解释了一个常见困惑：**扩展资源必须 requests == limits**，不能像 CPU 那样只写 request 靠调度器「尽力满足」，因为 GPU 是不可压缩资源，不允许超额分配。

### 配置 GPU 共享与超卖

`nvidia-device-plugin` 支持 3 种 GPU 共享与超卖策略，可以按负载的具体需求来优化 GPU 利用率。下面是三种策略的速览，以及通过 `values.yaml` 配置的示例：

- **Time-slicing（时间分片）：** 这种策略让多个工作负载通过交错执行来共用一块 GPU。每个工作负载被分配一个特定的时间片，在该时间片内独占 GPU。当你有许多小工作负载、不需要同时占满整块 GPU 时，time-slicing 是有用的。需要特别注意的一点是：**对于被授予同一块底层 GPU 的多个副本，系统没有做任何隔离**，每个工作负载都能访问整块 GPU 显存，并且与其它所有工作负载运行在同一个故障域里（**也就是说，某一个 Pod 的工作负载崩了，它们全都会崩**）。以我的经验，**在 GPU 资源共享这件事上，time-slicing 通常不是你真正想要的东西**——它基本上就是让所有 Pod 以「先到先得、各凭本事」的方式访问同一块 GPU、并发执行而互不理会。如果你的工作负载不介意这一点，比如研究人员用的 Jupyter Notebook 且不会同时占用 GPU，这个设置**或许**有用；但除非你清楚自己在做什么，否则我建议先看其它选项。下面是 time-slicing 的 `values.yaml` 示例：

```
config:
  map:
    default: |-
      version: v1
      sharing:
        timeSlicing:
          resources:
          - name: nvidia.com/gpu
            replicas: 10
```

- **多实例 GPU（MIG）：** 为了缓解 time-slicing 的潜在缺点，NVIDIA 提供了 MIG。MIG 是部分 NVIDIA GPU（比如 A100）支持的特性，能把一块 GPU 切成多个更小的、相互隔离的实例。每个实例的表现就像一块独立的 GPU，拥有自己的显存与算力资源。当你的工作负载资源需求各不相同、并且需要在它们之间保证严格隔离时，MIG 是合适的选择。这一点与 MPS 相反：MPS 对显存与算力的分配控制更细，但并不提供完整的内存保护和错误隔离。MIG 支持 **mixed** 与 **single** 两种向 Kubernetes 暴露 GPU 的策略，若感兴趣可以[在这里](https://docs.google.com/document/d/1mdgMQ8g7WmaI_XVVRrCvHPFPOMCm5LQD5JefgAh6N8g/edit#bookmark=id.vj44q8ogvavv)进一步了解它们的工作方式。mixed 更灵活，除非你的集群大到「每个节点只暴露一种 MIG 类型」也可行，否则我推荐用 mixed。MIG [仅在 NVIDIA Ampere 及更新架构的 GPU 上受支持](https://docs.nvidia.com/datacenter/tesla/mig-user-guide/index.html#supported-gpus)，虽然比 MPS 灵活度差，但***如果你的工作负载需要严格隔离，MIG 是目前最完整的方案。*** 下面是 MIG 的 `values.yaml` 示例：

```
config:
  map:
    default: |
      version: v1
      flags:
        migStrategy: "mixed"
```

- **CUDA 多进程服务（MPS）：** MPS 是一项 runtime 服务，让多个 CUDA 进程共用一个 GPU context。它通过并发运行 CUDA kernel，在多个 Pod 之间实现 GPU 资源的细粒度共享。这个模式在体感上最接近 Kubernetes 分配 cpu 与 memory 那种细粒度方式，并且几乎在所有兼容 CUDA 的 GPU 上都受支持。MPS 会把一块 GPU 切成算力与显存均等的若干片，由 MPS 控制守护进程来强制执行这些限额。目前在启用了 MIG 的设备上不支持 MPS 共享。当你有一批能高效共享 GPU 资源、且没有严格隔离要求的工作负载时，MPS 是合适的。***如果你没有严格隔离的要求，MPS 很可能就是你的正确选择。*** 下面是 MPS 的 `values.yaml` 示例：

```
config:
  map:
    default: |-
      version: v1
      sharing:
        mps:
          resources:
          - name: nvidia.com/gpu
            replicas: 10
```

作为 GPU 共享的入门介绍，这些内容应该够你起步了。本系列第 2 篇会更详细地讨论高级配置与最佳实践。

{{< figure src="/images/posts/cncf/804-accelerating-machine-learning-with-gpus-in-kubernetes-using-the-nvidia-device-plugin/02-sharing-mig-vs-mps.svg"
    caption="隔离要求决定选型：需要硬隔离且硬件是 Ampere 或更新架构就上 MIG；只是想把闲置算力分给多个 Pod、且能容忍互相影响就用 MPS。" >}}

## 用 NVIDIA Device Plugin 为 Pod 分配 GPU

在使用 `nvidia-device-plugin` 的前提下，为 Pod 分配 GPU 很直接，任何熟悉 Kubernetes 的人都会觉得眼熟。强烈建议容器使用 NVIDIA 的基础镜像，这样你所需要的依赖都已安装、并已针对底层工作负载正确配置。为 `nvidia.com/gpu` 设置 limit 是关键，否则所有 GPU 都会被暴露进容器里。最后，别忘了为节点上设置的 taint 补上对应的 [toleration](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/)，这样 Pod 才能被正确调度。下面是一个最小化的 GPU Pod 示例：

```
apiVersion: v1
kind: Pod
metadata:
  name: gpu-pod
spec:
  containers:
    - name: cuda-container
      image: nvcr.io/nvidia/k8s/cuda-sample:vectoradd-cuda10.2
      resources:
        limits:
          nvidia.com/gpu: 1 # requesting 1 GPU
  tolerations:
  - key: nvidia.com/gpu
    operator: Exists
    effect: NoSchedule
```

## 结论

NVIDIA Device Plugin for Kubernetes 在帮助组织利用 GPU 算力加速机器学习负载这件事上扮演着关键角色。通过把 GPU 管理的复杂性抽象掉、并与 Kubernetes 无缝集成，它让开发者和数据科学家可以专注于构建与部署模型，而不必操心底层基础设施。

这篇文章只是浅尝辄止。如果你有兴趣了解更多，欢迎阅读本系列第 2 篇，我们会详细讨论高级配置、常见问题的排查，以及仅靠 `nvidia-device-plugin` 管理 GPU 时的一些局限。另外，也别忘了看文末的延伸资源。

## 延伸阅读与资源

- [NVIDIA Device Plugin 官方文档](https://github.com/NVIDIA/k8s-device-plugin)
- [NVIDIA Device Plugin Helm Chart Values](https://github.com/NVIDIA/k8s-device-plugin/blob/v0.14.5/deployments/helm/nvidia-device-plugin/values.yaml)
- [Kubernetes GPU 调度文档](https://kubernetes.io/docs/tasks/manage-gpus/scheduling-gpus/)
- [NVIDIA MIG 文档](https://docs.google.com/document/d/1mdgMQ8g7WmaI_XVVRrCvHPFPOMCm5LQD5JefgAh6N8g/edit)

## 总结

- **device plugin 是发现层，不是隔离层。** 它把 GPU 报成 `nvidia.com/gpu` 扩展资源，Pod 靠 limits 申请；真正的设备注入靠 NVIDIA 驱动与 nvidia-container-toolkit，少装一个环节就会表现为「Pod 起来了但 `nvidia-smi` 报错」。
- **共享方式先看隔离要求，再看硬件代际。** 需要严格隔离 → MIG（且必须是 Ampere 及更新架构）；只要提高利用率、能容忍互相影响 → MPS；time-slicing 是三者里最弱的一档，作者本人明确不推荐把它当作资源共享方案。
- **不要漏掉 limit。** 不写 `nvidia.com/gpu: 1` 时容器会看到节点上全部 GPU，多租户场景下这等于把邻居的卡也交了出去；而扩展资源本身也不允许 requests 与 limits 不一致。
- **调度侧还得配套 taint / toleration。** device plugin 本身也是 Pod，不打 taint 就会出现「device plugin 被调度到无 GPU 节点、空转占资源」的经典问题。
- **这篇只讲到了基础。** 作者自己也强调，仅靠 device plugin 管理 GPU 有局限——高级配置、故障排查与边界在系列第 2 篇。

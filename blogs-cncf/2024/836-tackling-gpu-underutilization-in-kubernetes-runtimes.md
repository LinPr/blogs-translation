# 解决 Kubernetes 运行时中的 GPU 利用率不足问题

> 原文标题：Tackling GPU underutilization in Kubernetes runtimes
> 原文链接：https://www.cncf.io/blog/2024/06/03/tackling-gpu-underutilization-in-kubernetes-runtimes/
> 发布日期：2024-06-03
> 原文作者：Keegan McCallum

---

## 核心要点

- OpenAI 估算其 GPU 实际使用率只有约 33%；GPU 单价极高，不关注利用率就等于把一大笔预算留在桌上。
- 利用率上不去的三个成因：GPU 只能按固定档位静态切分、负载需求随时间波动、默认调度器不做 bin-packing（10 节点 × 8 卡共 80 卡，仍可能凑不出一台 8 卡整机）。
- Kubernetes 1.24 起可把 `NodeResourcesFit` 的评分策略设为 `MostAllocated`，按已分配比例给节点打分，优先填满已有节点以缓解碎片。
- 监控别用 `DCGM_FI_DEV_GPU_UTIL`：它已过时且不支持 MIG；应改用 `DCGM_FI_PROF_GR_ENGINE_ACTIVE`，需要更深可下钻到 `PROF_SM_ACTIVE` 与 `PROF_SM_OCCUPANCY`。
- NVIDIA DRA（`k8s-dra-driver`）用 ResourceClaim 按 MIG/MPS 动态切分 GPU、模型对齐 PVC，是未来方向但当时尚不可用于生产；Nebuly OS（nos）已可用于生产，但项目已进入维护模式。

## 导读

「GPU 装上了、CUDA 也认到了」并不等于「GPU 用满了」。这篇文章是这个三篇系列的最后一篇，专门处理利用率这个花钱最多、却最少被量化的问题：先拆解利用率低下的三类技术原因，再给出从监控指标选择到调度器配置的具体抓手，最后盘点了当时仅有的两个动态切分方案——尚未生产可用的 NVIDIA DRA 与已进入维护模式的 Nebuly OS。读完你能拿到一条从「看得见」到「切得动」的完整路径，也能判断当下该选哪个方案、以及为什么监控指标一开始就选错了。

---

## 引言

在本系列博客的前几篇中，我们探讨了使用 NVIDIA Device Plugin 管理 Kubernetes 集群 GPU 资源的基础知识（[第 1 部分](https://superorbital.io/blog/gpu-kubernetes-nvidia-device-plugin/)），并深入研究了高级配置与故障排查技巧（[第 2 部分](https://superorbital.io/blog/gpu-kubernetes-nvidia-advanced-troubleshooting/)）。我们强调了在 Kubernetes 环境中高效管理 GPU 对于支撑大规模机器学习工作负载的重要意义。

在这最后一篇里，我们将讨论 Kubernetes 中 GPU 利用率不足的问题，并介绍几个旨在优化资源使用与成本效益的创新项目与方案。通过最大化 GPU 利用率，组织可以让每块 GPU 都发挥出最大价值，从而释放 GPU 投资的全部潜力。

## Kubernetes 中 GPU 利用率不足的问题

读完本系列后，你的集群上已经跑起了 [`nvidia-device-plugin`](https://superorbital.io/blog/gpu-kubernetes-nvidia-device-plugin/)，也起好了 GPU 节点。代码能识别 [CUDA 设备](https://developer.nvidia.com/cuda-gpus)并正常工作，那一切就都很美好了吧？并不尽然。实际上，要让 GPU 利用率接近 100%，尤其是在面对多样化的异构负载时，绝非易事（[OpenAI 估算实际使用率只有约 33%](https://openai.com/research/ai-and-compute)）。考虑到 GPU 极其高昂的成本，这也是一个必须解决的问题——如果不关注利用率，你就等于把一笔不小的钱留在了桌上。

那么，为什么把 GPU 用满就这么难？有几个因素：

1. **静态切分**：GPU 被静态划分为固定大小的块，而这些块未必能匹配不同工作负载各异的资源需求。
2. **负载波动**：工作负载是动态的，资源需求会起伏，于是就会出现 GPU 未被充分利用的空窗期。基本上，即便每个负载都完美匹配某个静态分区，也很可能会有一块 GPU 只被部分使用，而在真实负载中这种浪费还会层层叠加。
3. **朴素调度**：如果你天真地依赖 Kubernetes 默认的调度器配置，很可能会撞上 [bin-packing](https://kubernetes.io/docs/concepts/scheduling-eviction/resource-bin-packing/) 问题。设想这样一个场景：有 10 个节点、每个节点 8 块 GPU，共 80 块。如果没有指定亲和性或污点，调度器会随机分配 GPU，结果每个节点上都可能剩下零星几块没人用的 GPU。这时如果你要调度一个需要 8 块 GPU 的 Pod，即便还有 10 块以上 GPU 空闲，也可能调度不上去。从 Kubernetes 1.24 起，你可以用 `MostAllocated` 策略解决这个问题。把策略设为 `MostAllocated` 会按资源利用率给节点打分，优先选择已分配比例更高的节点。你可以为每种资源类型设置权重，控制它对最终得分的影响。一个只考虑 GPU 的配置示例如下：

```yaml
apiVersion: kubescheduler.config.k8s.io/v1beta3
kind: KubeSchedulerConfiguration
profiles:
- pluginConfig:
  - name: NodeResourcesFit
    args:
     scoringStrategy:
        type: MostAllocated
        resources:
          - name: nvidia.com/gpu
            weight: 1
```

现在我们已经定位了问题、也弄清了它为什么会出现，第一步是搭好监控，在问题发生时能够看见它。

## 用 `dcgm-exporter` 与 `prometheus` 监控 GPU 利用率

我们在（[第 2 部分](https://superorbital.io/blog/gpu-kubernetes-nvidia-advanced-troubleshooting/)）中已经提过用 `dcgm-exporter` 和 `prometheus` 监控 GPU 健康状态，如果你还没读过，值得一看。现在我们专门谈谈如何监控 GPU 利用率——这方面的文档其实相当欠缺。`dcgm-exporter` 导出的指标[**非常多**](https://docs.nvidia.com/datacenter/dcgm/1.7/dcgm-api/group__dcgmFieldIdentifiers.html)，很难搞清楚自己到底要找哪一个。乍看之下，把 [DCGM_FI_DEV_GPU_UTIL](https://docs.nvidia.com/datacenter/dcgm/1.7/dcgm-api/group__dcgmFieldIdentifiers.html#group__dcgmFieldIdentifiers_1gfbfcf61a6530f90fe230f2084c4b1641) 当作监控 GPU 利用率的直白选择是可以理解的，毕竟它的文档描述就是「gpu utilization」。但是，[你错了](https://github.com/NVIDIA/DCGM/issues/64#issuecomment-1400811885)。`DCGM_FI_DEV_GPU_UTIL` [已经过时，存在若干限制，并且与 MIG 不兼容](https://github.com/NVIDIA/DCGM/issues/80#issuecomment-1537603016)。`DCGM_FI_PROF_GR_ENGINE_ACTIVE` 大致等价，[支持 MIG](https://docs.nvidia.com/datacenter/cloud-native/gpu-telemetry/latest/dcgm-exporter.html#multi-instance-gpu-mig-support)，而且精度更高。

`DCGM_FI_PROF_GR_ENGINE_ACTIVE` 能让你在较高层面了解 GPU 上任意流式多处理器（streaming multiprocessor，SM）是否有 kernel 在运行，这是判断整块 GPU 到底有没有被使用的好起点。你可能还想看得更深，尤其是在部署自己的 CUDA 代码、想把 GPU 性能榨到极限的时候（[这篇文章](https://developer.nvidia.com/blog/cuda-refresher-cuda-programming-model/)是 CUDA 编程模型的绝佳入门）。`PROF_SM_ACTIVE` 会告诉你 GPU 上有多少比例的 SM 处于活跃状态，让你从更底层观察某块 GPU 上真实 SM 的利用率。如果够胆，你还可以再进一步，用 `PROF_SM_OCCUPANCY` 拿到某个 SM 上实际运行的 [warp](https://en.wikipedia.org/wiki/Thread_block_(CUDA_programming)#Warps) 数量相对于理论上限（每 SM 2048 个）的比例。如果这些内容已经让你眼花，那就先从 `DCGM_FI_PROF_GR_ENGINE_ACTIVE` 开始，等有需要时再往下钻。

这四个指标其实是同一块 GPU 上由粗到细的四个观测层次，选错层次就会看到「很忙」却找不到瓶颈：

{{< figure src="/images/posts/cncf/836-tackling-gpu-underutilization-in-kubernetes-runtimes/01-util-metrics.svg"
    caption="GPU 利用率指标的四个层次：从整卡是否有 kernel 在跑，逐级下钻到 SM 活跃比例与 warp 占用率；最上层的 `DCGM_FI_DEV_GPU_UTIL` 名字最直白，却已过时且不兼容 MIG。" >}}

## 提升 GPU 利用率的项目与方案

现在我们已经知道 GPU 利用率不足这回事，也对自己集群里的问题有了可见性。接下来就快速巡览一些能帮我们把 GPU 利用率最大化的项目。我要说明的是，这份清单相当稀疏，但下面这些方案正在逐步成型，用来对付这个代价高昂的问题。

### [Nvidia Dynamic Resource Allocation (DRA)](https://github.com/NVIDIA/k8s-dra-driver)

首先是来自 NVIDIA 的 DRA。它当时正在积极开发中，还不适合生产使用。我相信一旦它成熟，就会是**那个**该用的项目——只是现在还不到时候。顾名思义，DRA 要解决的是静态切分问题：它根据所启动的工作负载，用 MIG 和/或 MPS 动态切分 GPU。与以往的做法略有不同，它的配置是参照 Persistent Volume Claim（PVC）建模的，而不是 Pod 的 resource requests/limits。你先为资源创建 claim，然后在工作负载中引用这些 claim，从而在某个 Pod 里使用它们。基于 MPS 的切分配置如下：

```yaml
---
apiVersion: resource.k8s.io/v1alpha2
kind: ResourceClaim
metadata:
  namespace: sharing-demo
  name: gpu-mps-sharing
spec:
  resourceClassName: gpu.nvidia.com
  parametersRef:
    apiGroup: gpu.resource.nvidia.com
    kind: GpuClaimParameters
    name: gpu-mps-sharing
---
apiVersion: gpu.resource.nvidia.com/v1alpha1
kind: GpuClaimParameters
metadata:
  namespace: sharing-demo
  name: gpu-mps-sharing
spec:
  sharing:
    strategy: MPS
    mpsConfig:
      defaultActiveThreadPercentage: 50
      defaultPinnedDeviceMemoryLimit: 10Gi
      # defaultPerDevicePinnedMemoryLimit:
      #   0: 5Gi
---
apiVersion: v1
kind: Pod
metadata:
  namespace: sharing-demo
  name: pod1
  labels:
    app: pod
spec:
  containers:
  - name: ctr
    image: nvcr.io/nvidia/k8s/cuda-sample:nbody-cuda11.7.1-ubuntu18.04
    args: ["--benchmark", "--numbodies=4226000"]
    resources:
      claims:
      - name: gpu
  resourceClaims:
  - name: gpu
    source:
      resourceClaimName: gpu-mps-sharing
```

你也可以看[这个示例](https://github.com/NVIDIA/k8s-dra-driver/tree/main/demo/specs/mig%2Bmps)，了解同时使用 MIG 和 MPS 时是什么样子。请持续关注这个项目，因为不久之后的某一天，它就会成为你那些利用率烦恼的答案。

一条 Pod 从声明到真正拿到切片，要经过 claim、参数对象与 DRA driver 三段接力：

{{< figure src="/images/posts/cncf/836-tackling-gpu-underutilization-in-kubernetes-runtimes/02-dra-claim-flow.svg"
    caption="DRA 的分配链路：工作负载引用 ResourceClaim，claim 通过 parametersRef 指向 GpuClaimParameters（MIG 或 MPS 策略），最终由 DRA driver 落成具体的 GPU 切片。" >}}

> 💡 **译注**：MIG 与 MPS 是两条互补的切分路径，这也是 DRA 同时支持两者的原因。MIG 在硬件层面把 GPU 切成固定的实例档位（如 `1g.10gb`），隔离性强、故障域清晰，但档位不可任意组合；MPS 在软件层面让多个进程共享同一块 GPU 的 SM 与显存，粒度自由（可按显存、按线程百分比），代价是隔离弱、一个进程崩了可能影响同卡其他进程。也正因为 MIG 档位固定，只靠 device plugin 报「整卡」或「固定切片」永远无法贴合波动负载，动态切分才成为必需。

### [Nebuly OS (nos)](https://github.com/nebuly-ai/nos)

……在那之前，还有 Nebuly OS 来救场！它面对的是相反的问题：已经可用于生产、并且正在被实际使用，但从仓库和[文档](https://docs.nebuly.com/welcome/overview)（现在已指向一个完全不同的项目）来看，随着背后公司转型，它正被置于维护模式。幸运的是，文档[仍可通过 GitHub 访问](https://github.com/nebuly-ai/nos/blob/main/docs/en/docs/overview.md)，在我们耐心等待 DRA 具备上生产条件的这段时间里，这个项目可以填补空白。

Nebuly OS 在[动态 GPU 切分](https://github.com/nebuly-ai/nos/blob/main/docs/en/docs/dynamic-gpu-partitioning/overview.md)上采取了更直观的方式：按资源来切分 GPU。用于 requests/limits 的 YAML 键直接包含所需显存大小，而不是像典型的 requests/limits 那样再引入第二个键。搭配 MPS 使用时还有几项要求。MPS 的配置如下：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: mps-partitioning-example
spec:
  hostIPC: true # NOTE: for MPS hostIPC must be set to true
  securityContext:
    runAsUser: 1000 # NOTE: for MPS containers must run as the same user as the MPS Server
  containers:
    - name: sleepy
      image: "busybox:latest"
      command: ["sleep", "120"]
      resources:
        limits:
          nvidia.com/gpu-10gb: 1 # this is specifying the part of the GPU with 10 GB of memory
```

MIG 则要简单一些：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: mig-partitioning-example
spec:
  containers:
    - name: sleepy
      image: "busybox:latest"
      command: ["sleep", "120"]
      resources:
        limits:
          nvidia.com/mig-1g.10gb: 1
```

再说一次，这个项目处于维护模式，但已生产可用。所以如果你**现在**就需要动态 GPU 切分方案，这就是你的工具。只是要准备好，等 DRA 具备上生产条件后迁移过去。

## 结论

在这组博客中，我们探讨了在 Kubernetes 环境中高效管理 GPU 的重要性。从使用 NVIDIA Device Plugin 的基础知识，到高级配置与故障排查技巧，我们覆盖了 GPU 资源管理的关键方面。

在这最后一部分里，我们聚焦于 GPU 利用率不足这个关键问题，讨论了应对这一挑战的技术与方案。借助 `dcgm-exporter` 和 `prometheus` 这类工具监控 GPU 利用率，并探索 DRA 与 Nebuly OS 这类方案，组织可以优化其 GPU 资源，获得更好的性能与成本效益。

随着 GPU 加速工作负载的采用持续增长，组织必须持续了解 GPU 管理技术的最新进展。通过拥抱创新方案与最佳实践，组织可以释放 GPU 投资的全部潜力，推动其 AI 计划取得成功。

### 延伸阅读与资源

- [Nvidia：Improving GPU Utilization in Kubernetes](https://developer.nvidia.com/blog/improving-gpu-utilization-in-kubernetes)
- [Nvidia：DCGM](https://developer.nvidia.com/dcgm)

---

## 总结

- **利用率是可以被工程化的指标**，不是「装好驱动就完事」的结果。先量化（`DCGM_FI_PROF_GR_ENGINE_ACTIVE`），再优化，顺序不能颠倒。
- **监控指标本身就有一个坑**：名字听起来最对口的 `DCGM_FI_DEV_GPU_UTIL` 恰恰是过时且不支持 MIG 的那一个，生产环境应当直接跳过它。
- **调度器只能治碎片，治不了切分**。`MostAllocated` 解决的是「80 块卡里凑不出一台 8 卡机」这类装箱问题，无法让一块 80GB 的卡同时服务三个小模型——后者要靠 MIG/MPS 动态切分。
- **两个方案各有各的时间窗口**：DRA 方向正确但当时不可生产，Nebuly OS 可生产但已进入维护模式；文章给出的实用建议是「现在用 nos，准备好迁到 DRA」。
- **Nebuly OS 的接口设计值得留意**：它把显存大小直接编进资源键（`nvidia.com/gpu-10gb`、`nvidia.com/mig-1g.10gb`），无需第二个字段，比「整卡 + 额外声明」的方式更贴近用户直觉，代价是把档位固化进了键名。

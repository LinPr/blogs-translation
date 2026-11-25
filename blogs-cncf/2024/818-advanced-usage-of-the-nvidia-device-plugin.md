# NVIDIA Device Plugin 进阶用法

> 原文标题：Advanced usage of the NVIDIA Device Plugin
> 原文链接：https://www.cncf.io/blog/2024/05/15/advanced-usage-of-the-nvidia-device-plugin/
> 发布日期：2024-05-15
> 原文作者：Keegan McCallum（SuperOrbital 工程师）

---

## 核心要点

- 代码认不出 GPU，八成不是插件问题：先换 NVIDIA 官方基础镜像（或框架自带的 cuda tag），再查容器内的 `NVIDIA_VISIBLE_DEVICES` 与 `NVIDIA_DRIVER_CAPABILITIES`，最后才怀疑代码。
- XID 错误码要按码分诊：**XID 13** 可能是硬件问题（先跑 field diagnostics）、**XID 31** 多是应用代码越界、**XID 48** 若紧跟 XID 63/64 则应 drain 节点并重启 VM 复位 GPU。
- 同一块 GPU 上跑多个 Pod 出现 CUDA OOM，根因通常是用 time-slicing 共享——它**完全不提供显存隔离**，要隔离只能用 MIG 或 MPS。
- `renameByDefault` 让共享 GPU 以 `<resource-name>.shared` 上报，`failRequestsGreaterThanOne` 阻止「申请 2 张卡并不会得到双倍算力」的误解；MPS 下后者**恒为 true**。
- 多机型集群用 `config.map` 配多套策略，再用节点 label `nvidia.com/device-plugin.config` 选择（标签非法则保持上一份可用配置，删除则回落 `default`）；自 `v0.12.0` 起还可把 `gpu-feature-discovery`（GFD）作为子 chart 部署，自动生成 GPU 型号标签，time-slicing 下产品名带 `-SHARED` 后缀。
- 三个硬限制：健康检查能力有限且不支持 `node-problem-detector`、GPU 分区只能预先划分、MPS 只能等分。Nebuly 的 `nos` 已进入维护模式，不要用于新生产部署。

## 导读

这是 SuperOrbital GPU 系列的第二篇，第一篇讲「怎么装上」，这一篇讲「装上之后为什么还是不工作」。文章按运维中真实遇到的顺序组织：先排障（认不到 GPU、XID 报错、多 Pod 抢显存导致 OOM），再进配置（三种共享模式的进阶开关、按节点下发不同配置、用 GFD 自动打标签），最后泼冷水（这个插件的健康监控基本是空的，GPU 分区无法动态调整）。如果你正在生产环境跑 GPU 集群，最有价值的是最后一节——它明确告诉你哪些坑不要指望靠这个插件填上，哪些方案看起来很美但已经没人维护。

---

## 引言

在上一篇文章里，我们探讨了使用 NVIDIA Device Plugin 管理 Kubernetes 集群中 GPU 资源的基本方法。如果你还没读过，我们强烈建议从[第 1 篇：在 Kubernetes 中用 NVIDIA Device Plugin 加速机器学习](https://superorbital.io/blog/gpu-kubernetes-nvidia-device-plugin/)开始，先对 device plugin 的基本概念和安装流程建立扎实的理解。

NVIDIA Device Plugin 简化了 Kubernetes 中的 GPU 管理，但在实际落地过程中你可能会遇到一些常见问题。为了支撑多样化的工作负载、最大化 GPU 利用率，并在不同环境中使用这个插件，定制 `values.yaml` 是一个重要步骤。

最后，我们会讨论 `nvidia-device-plugin` 的一些局限，以及把它用于生产工作负载时需要注意的事项。

## 排查常见问题

### 容器里的代码认不到 GPU 资源

首先，如果条件允许，请务必使用某个 [NVIDIA 官方 docker 镜像](https://hub.docker.com/r/nvidia/cuda)作为基础镜像。这些镜像已经把在代码里真正用上 CUDA 所需的一切都接好了。如果用的是 pytorch 这类框架，它们通常会有[对应的 cuda 镜像 tag](https://hub.docker.com/r/pytorch/pytorch/tags)，你应该用这些 tag 来与底层 GPU 干净地集成。

如果你用不了官方 docker 镜像，那就需要熟悉 [nvidia-container-toolkit](https://github.com/NVIDIA/nvidia-container-toolkit)，并确认配置正确。从容器内部检查 `NVIDIA_VISIBLE_DEVICES` 与 `NVIDIA_DRIVER_CAPABILITIES` 这两个环境变量的值，有助于定位问题，这两个环境变量的完整文档在[这里](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/1.14.5/docker-specialized.html#environment-variables-oci-spec)。

最后，如果其它方面看起来都没问题、用的也是官方基础镜像，那问题可能出在代码本身。试着跑一下[第 1 篇](https://superorbital.io/blog/gpu-kubernetes-nvidia-device-plugin/)里的最小示例，看这个最小工作负载在你的集群上能否获得 CUDA 加速。如果能，而且你用的也是官方基础镜像，那就再核对一遍所使用框架的文档，确认你的应用已正确配置以利用 CUDA 加速。

### 调试常见的 XID 错误

XID 错误由 NVIDIA 驱动产生，会打印到操作系统的内核日志或事件日志里。XID 错误码表示发生了某种通用 GPU 错误，多数情况下是因为驱动错误地编程了 GPU，或者发给 GPU 的命令被破坏。这类错误可能指向硬件问题、NVIDIA 软件问题，也可能是应用问题。可以用 [dcgm-exporter](https://github.com/NVIDIA/dcgm-exporter) 监控，指标名为 `DCGM_FI_DEV_XID_ERRORS`。下面列出三个你可能会遇到的常见错误码以及排查方式：

1. **XID 13：图形引擎异常（Graphics Engine Exception）。** 这可能是硬件问题。[运行 field diagnostics](https://docs.nvidia.com/deploy/gpu-debug-guidelines/index.html#running-field-diag) 来确认，如果不是硬件问题，那可能是你的应用代码有问题。NVIDIA 在[这里](https://docs.nvidia.com/deploy/xid-errors/index.html)提供了一些排查指引。
2. **XID 31：GPU 显存页错误（GPU memory page fault）。** 这最可能是应用代码的问题。如果它出现在升级 `nvidia-device-plugin` 或节点上其它驱动之后（而应用本身没有改动），请回滚并[提交 issue](https://docs.nvidia.com/deploy/gpu-debug-guidelines/index.html#reporting-gpu-issue)，因为问题在 NVIDIA 那边。
3. **XID 48：双比特 ECC 错误（Double Bit ECC Error）。** 如果这个错误码后面跟着 XID 63（A100 上的行重映射记录事件）或 XID 64（A100 上的行重映射失败），那么请 drain / cordon 该节点，等所有工作完成后，通过重启 VM 来复位上报该 XID 的 GPU。否则请[运行 field diagnostics](https://docs.nvidia.com/deploy/gpu-debug-guidelines/index.html#running-field-diag) 收集更多信息。

### 单块 GPU 上跑多个工作负载时的 OOM 问题

当多个 Pod 共享同一块 GPU 的访问权时，你可能会遇到 GPU 显存耗尽（Out of Memory）的问题。以 pytorch 为例，报错大致长这样：

```
RuntimeError: CUDA out of memory. Tried to allocate X MiB (GPU X; X GiB total capacity; X GiB already allocated; X MiB free; X cached)
```

这几乎总是因为用 time-slicing 共享 GPU 访问权，而不是我们在下一节要讨论的其它 GPU 共享方案。time-slicing 完全不提供任何显存隔离，所以如果你的工作负载显存需求较高，或者会尽可能用满可用显存，那 time-slicing 对你来说基本不是选项。time-slicing 的适用场景是同时运行许多小工作负载、它们都不需要 GPU 的全部算力，但前提是所有这些工作负载的总量能塞进显存，并且在应用侧配置成只使用固定数量的显存。如果用 dcgm-exporter 把 GPU 指标导出到 prometheus，可以用 `DCGM_FI_DEV_MEM_COPY_UTIL` 指标监控某块 GPU 的显存使用情况。使用 MIG 或 MPS 则能有效地为工作负载提供显存隔离，方式和熟悉 Kubernetes 内存隔离的人所习惯的一致。

## 进阶配置

### 共享 GPU 访问权

我们在[第 1 篇](https://superorbital.io/blog/gpu-kubernetes-nvidia-device-plugin/)里讲过 GPU 共享的基础，如果还没读，值得一看，以便对可用的不同选项有一个高层次的理解。本文会深入讲每种模式可用的更进阶的配置项，以及你为什么可能想用它们。

先看 MIG：它的配置相当简单，真正要紧的只有共享策略。只需注意，time-slicing 与 MIG 可以一起用，而 MPS 与 MIG 同时启用则不被支持。

对 MPS 和 time-slicing，有几个配置项可能你会感兴趣：

- `renameByDefault`：默认关闭。它的用途是让你集群的最终用户能区分「共享 GPU」与「完整 GPU」。开启后，每份资源会以 `<resource-name>.shared` 的名字上报，而不是只用 `<resource-name>`。
- `failRequestsGreaterThanOne`：这个字段的用途是让人意识到「申请超过一份 GPU 副本并不会带来更多 GPU 访问权」。举例来说，一个在 time-slicing 下申请 2 张 GPU 的 Pod，并不会得到一个申请 1 张 GPU 的 Pod 的两倍算力。对 MPS 来说，要注意这个字段**永远是 true**，可以在[这个 commit](https://github.com/NVIDIA/k8s-device-plugin/commit/95be08329d6ea5aca582748080deaa2dad964c19)中看到。其逻辑是：在 MPS 下把多份 GPU 分区真正分配给单个工作负载的语义是模糊的，尤其是在节点上有多个 GPU 的时候。未来或许会支持，但目前我建议在任何情况下都把这个字段设为 true——因为对 MPS 你没得选，而对 time-slicing 来说这样会让集群最终用户申请 GPU 时的行为更符合直觉。
- `resources`：虽然我们已经讲过使用 resources 的基础示例，但要特别注意这个选项接收的是一个列表，允许你为多份资源指定配置。就 MPS 而言，目前唯一支持的资源是 `nvidia.com/gpu`，并且只支持完整 GPU（不支持 MIG）。对 time-slicing，你可以引用用 `mixed` MIG 策略配置节点后产生的任意资源类型。举例来说，可以指定 `nvidia.com/mig-1g.5gb`，为该 GPU 的这个特定 MIG 分区配置 time-slicing。

{{< figure src="/images/posts/cncf/818-advanced-usage-of-the-nvidia-device-plugin/03-sharing-switches.svg"
    caption="time-slicing 与 MPS 在同一个 values.yaml 结构下暴露的开关并不对称：MPS 强制 failRequestsGreaterThanOne，且 resources 只能指向完整 GPU。" >}}

### 按节点配置

对只有一种 GPU 节点类型的简单集群来说，这些配置项已经够用很久了。但随着规模扩大，你可能会遇到需要为不同类型节点配置不同选项的情况。这可以通过 `values.yaml` 里的 `map` 选项，配合在各个节点上设置 `nvidia.com/device-plugin.config` 标签来选择配置来实现。默认情况下，`values.yaml` 里的 `config.map.default` 会用于所有节点，但你也可以像下面这样设置其它配置：

```
config:
  map:
    default: |-
      version: v1
      flags:
        migStrategy: none
    mig-single: |-
      version: v1
      flags:
        migStrategy: single
    mig-mixed: |-
      version: v1
      flags:
        migStrategy: mixed
```

然后，举例来说，用下面的命令给某个节点设置 `mig-mixed` 策略（在生产环境中，节点组 / 自动扩缩组可以通过 terraform module 设置这个标签）：

```
kubectl label nodes <node-name> --overwrite nvidia.com/device-plugin.config=mig-mixed
```

这个标签可以在插件启动之前或之后施加，都能让节点应用上期望的配置，它不需要在启动时就存在。标签每次变化，插件都会更新，以开始提供对应的配置。如果标签被设成非法值，插件会跳过重新配置，沿用最近一份能工作的配置。如果标签被删除，则会回落到默认配置值。

{{< figure src="/images/posts/cncf/818-advanced-usage-of-the-nvidia-device-plugin/01-per-node-config.svg"
    caption="一份 values.yaml 里并列存放多套 flags，节点靠 nvidia.com/device-plugin.config 标签选中其中一套；未打标签或标签被删除的节点回落到 default。" >}}

### 启用 `gpu-feature-discovery` 自动生成节点标签

`nvidia-device-plugin` 的 helm chart 自 `v0.12.0` 起支持把 NVIDIA 的 [`gpu-feature-discovery`（GFD）](https://github.com/NVIDIA/gpu-feature-discovery) helm chart 作为子 chart 部署。GFD 能自动生成标签，让你识别某个节点上可用的 GPU 集合。要启用它，在 `values.yaml` 里把 `gfd.enabled` 设为 `true`。这同时还会部署 [node-feature-discovery（NFD）](https://github.com/kubernetes-sigs/node-feature-discovery)，因为它是 GFD 的前置依赖。如果你的集群上已经部署了 NFD（通常是以 DaemonSet 形式跑在 node-feature-discovery 命名空间里），可以在 helm values 里把 `nfd.enabled` 设为 `false` 来避免重复部署。使用 time-slicing 时，会额外设置一个标签以标识副本数量，产品名也会加上 `-SHARED` 后缀，让工作负载能区分共享与未共享；完整细节在[这里](https://github.com/NVIDIA/k8s-device-plugin?tab=readme-ov-file#deploying-with-gpu-feature-discovery-for-automatic-node-labels)。

## 使用 NVIDIA Device Plugin 的局限与注意事项

### 健康监控能力有限

NVIDIA device plugin 对健康检查的支持很有限，而在 [`node-problem-detector`](https://github.com/kubernetes/node-problem-detector/issues/833) 中完全没有支持。这意味着错误可能悄无声息地发生，且难以诊断。NVIDIA 在 README 里点明了这一点，但这是个相当大的缺口，很容易让人沮丧。使用 NVIDIA 的 [dcgm-exporter](https://github.com/NVIDIA/dcgm-exporter) 配合 [prometheus](https://prometheus.io/) 是掌握 GPU 监控与处置的最佳方式。举例来说，要监控 [XID 错误](https://docs.nvidia.com/deploy/xid-errors/index.html#:~:text=Xid%20messages%20indicate%20that%20a,or%20a%20user%20application%20problem.)，可以用这条 promql 查询：

```
DCGM_FI_DEV_XID_ERRORS > 0
```

`DCGM_FI_DEV_XID_ERRORS` 这个 gauge 指标的值表示给定 GPU 设备上最近一次的错误码，发生错误时该值非零。可用指标的完整列表可以参阅 [DCGM 文档的这一页](https://docs.nvidia.com/datacenter/dcgm/1.7/dcgm-api/group__dcgmFieldIdentifiers.html#group__dcgmFieldIdentifiers_1g225b100287df82d88405b7dc5a8af0d9)。

{{< figure src="/images/posts/cncf/818-advanced-usage-of-the-nvidia-device-plugin/02-monitoring-chain.svg"
    caption="device plugin 与 kubelet 的通道只表达「这块卡能不能分配」，运行期故障必须靠 dcgm-exporter 抓指标、由 Prometheus 规则触发处置动作。" >}}

### GPU 的静态分区

GPU 只能预先分区，而且在 MPS 的情况下只能均分成相同份额。这使得想充分利用 GPU 变得困难，因为工作负载的资源需求变化很大。借助 [Nebuly 的 nvidia-device-plugin 分支](https://github.com/nebuly-ai/k8s-device-plugin)，你可以真正更细粒度地切分 GPU：定义可用显存大小、对外暴露多少份副本、以及资源用什么名字（通常会引用切片中的显存大小）。[nos](https://github.com/nebuly-ai/nos)（Nebuly OS）的[动态 GPU 分区](https://github.com/nebuly-ai/nos/blob/main/docs/en/docs/dynamic-gpu-partitioning/overview.md)功能在此基础上又推进一步，让你不必预先配置分区，而是根据集群上处于 pending 与 running 状态的 Pod，实时动态切分 GPU。这让 Pod 只需申请严格必要的那部分资源，而不必从预定义分区里挑一个，从而提高 GPU 的整体利用率。遗憾的是，[nos](https://github.com/nebuly-ai/nos) 看起来已经进入维护模式，而且在笔者看来，由于该公司近期的转型，它并不在维护者的优先级上，所以不应该为新的生产部署做评估。

NVIDIA 也在推进一个[动态资源分配（DRA, Dynamic Resource Allocation）](https://github.com/NVIDIA/k8s-dra-driver)项目，目前处于活跃开发中，还不适合用于生产，但值得关注它何时能进入生产就绪阶段。[nvshare](https://github.com/grgalex/nvshare) 看起来也是个有意思的项目，它本质上让 time-slicing 成为可能，同时让每个进程都能以高效的方式使用 GPU 的全部显存。这是一个新兴的开发领域，目前还没有真正可用的最佳实践，我会在第 3 篇里更详细地讨论 GPU 利用率的挑战，以及尝试解决它们的部分前沿项目！

> 💡 **译注**：为什么 time-slicing 会导致 OOM，而 MIG / MPS 不会？因为三者在「显存」这件事上的实现层次完全不同：time-slicing 是 CUDA 层面的上下文切换，所有进程共用同一块物理显存，谁用多少只能靠应用自觉，一旦某个进程涨上去，先崩的是同一个故障域里的所有人；MPS 有控制守护进程强制限额，但所有进程仍在同一个 GPU context 里，一个进程触发 XID 错误会波及同卡；MIG 是硬件层面的切分，每份实例有独立的显存地址空间和错误域，这才是 Kubernetes 里「resource limit」的语义真正被兑现的地方。所以选型问题不是「哪个性能好」，而是「你能接受多大的故障域」。

## 结论

高效的 GPU 管理对在 Kubernetes 上运行机器学习与高性能计算工作负载的组织至关重要。NVIDIA Device Plugin 为把 GPU 资源暴露并分配给容器提供了扎实的基础。通过理解常见的排查手法、探索 GPU 共享策略、并考虑本文讨论的局限与注意事项，你可以针对自己的具体用例有效地配置 NVIDIA Device Plugin。

随着对 GPU 加速的需求持续增长，一些创新的项目正在涌现，去解决 GPU 利用率方面的挑战，提供更动态、更灵活的资源管理能力。我们会在第 3 篇里探讨其中一些挑战以及尝试应对它们的项目，敬请关注！

### 延伸阅读与资源

- [动态资源分配（DRA）文档](https://docs.google.com/document/d/1BNWqgx_SmZDi-va_V31v3DnuVwYnF2EmN7D-O_fB6Oo/edit#heading=h.bxuci8gx6hna)
- [nvshare 演示（PDF）](https://github.com/grgalex/nvshare/blob/main/grgalex-nvshare-presentation.pdf)
- [dcgm-exporter 文档](https://docs.nvidia.com/datacenter/cloud-native/gpu-telemetry/latest/dcgm-exporter.html)
- [GPU 调试指南](https://docs.nvidia.com/deploy/gpu-debug-guidelines/index.html)

## 总结

- **排障顺序要反过来**：先怀疑镜像与运行时（官方 CUDA 镜像 → nvidia-container-toolkit → 两个 `NVIDIA_*` 环境变量），再怀疑代码；顺序颠倒会在无关的地方浪费大量时间。
- **XID 要按码分流**：13 先跑 field diagnostics 判断硬件、31 优先看应用代码与近期驱动变更、48 配上 63/64 就必须 drain 并重启 VM——错误码本身就是处置手册。
- **共享模式的选择本质是选故障域**：看一眼 OOM 报错基本就能反推用了 time-slicing；需要显存隔离就上 MIG，退一步用 MPS，但要接受 XID 会波及同卡。
- **多机型集群用 `config.map` + 节点标签**，不要为不同节点类型维护多套 release；标签的容错设计（非法值保持上一份配置、删除则回落 default）足够安全，可以放心让 terraform 批量打标签。
- **GFD 解决「节点上有什么卡」的可发现性**，`-SHARED` 后缀和副本数标签让调度侧能区分共享与独占，配合 NFD 已有的集群记得关掉 `nfd.enabled` 以免重复部署。
- **不要把 device plugin 当监控用，也别指望动态分区**：它对 `node-problem-detector` 零支持，健康信息基本只有「能不能分配」，生产环境必须另配 dcgm-exporter + Prometheus；而 Nebuly 的细粒度方案已进维护模式、NVIDIA DRA 尚在开发，新集群只能按静态分区做容量规划。

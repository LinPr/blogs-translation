# 在 Kubernetes 上用 KEDA 做 GPU 自动扩缩：写一个 external scaler

> 原文标题：GPU autoscaling on Kubernetes with KEDA: Building an external scaler
> 原文链接：https://www.cncf.io/blog/2026/05/27/gpu-autoscaling-on-kubernetes-with-keda-building-an-external-scaler/
> 发布日期：2026-05-27
> 原文作者：Pavan Madduri（Grainger 高级云平台工程师，CNCF Golden Kubestronaut）

---

## 核心要点

- 默认的 HPA 扩缩路径只看 CPU / memory，真正干活的 GPU 对调度器是隐形的；结果就是昂贵的加速卡被浪费，推理延迟上升，能耗也随之增加。
- 做不成原生 KEDA scaler 有两个硬约束：KEDA 以 `CGO_ENABLED=0` 构建，而读取 GPU 指标的标准库 NVML 需要 CGO；且 KEDA operator 是单 Deployment，NVML 调用只能读本机 GPU。
- 解法是每个 GPU 节点跑一个 DaemonSet：通过 [go-nvml](https://github.com/NVIDIA/go-nvml) 读本地指标，用 gRPC 暴露 KEDA 的 `ExternalScaler` 接口，operator 连上来驱动 HPA——和 device plugin、metrics server 是同一套模式。
- 暴露五个指标（utilization、memory utilization、VRAM 百分比、温度、功耗），支持 `max` / `min` / `avg` / `sum` 聚合或指定 GPU index，并内置四个 profile：vllm-inference、triton-inference、training、batch。
- 没有 GPU 也能测：mock collector 模式配上 11 个 e2e 用例，在 CI 里跑完 `IsActive → GetMetricSpec → GetMetrics` 全链路。

## 导读

如果你的集群里跑着 vLLM、Triton 或训练任务，你大概遇到过这个矛盾：HPA 说副本数健康，但 GPU 已经在打满或者根本闲着。原因是扩缩决策的信号源里没有 GPU。这篇文章讲的是一个绕开 KEDA 构建约束的实现路径：既然不能把 GPU 逻辑塞进 KEDA 核心，就在每个 GPU 节点上放一个 agent 把指标通过网络暴露出来，让 KEDA 以外部 scaler 的方式消费。读完你能理解为什么必须用 DaemonSet、`ExternalScaler` 接口长什么样、以及怎么用一个 YAML 就换来按显存扩缩并支持缩到零的能力。

---

如果你在 Kubernetes 上跑 GPU 工作负载——vLLM、Triton、训练任务，或者更新一些的 agentic 推理栈——你大概撞上过一个熟悉的问题：默认的自动扩缩路径仍然只根据 CPU 和内存来判断，而真正在干活的 GPU 是隐形的。这种错配浪费了昂贵的加速器容量，推高了推理延迟，并且恰好在企业试图负责任地扩展 LLM 与 Agentic Ops 的地方制造了不必要的电力消耗。

我希望 KEDA 能按对 GPU 工作负载真正重要的信号来扩缩：利用率、内存、温度和功耗。实践中这不仅是成本问题，也是 GreenOps 问题，因为被浪费的 GPU 周期会直接转化为浪费的能源和更高的 Scope 3 排放。

事实证明，这比听起来要难。

## 问题所在

KEDA 是以 `CGO_ENABLED=0` 构建的。NVIDIA Management Library（NVML）——读取 GPU 指标的标准方式——需要 CGO。所以你不能像加一个 Prometheus 或 Kafka scaler 那样，直接往 KEDA 核心里加一个 GPU scaler。

还有第二个问题。KEDA 的 operator 以单个 Deployment 运行。而 NVML 调用是本地调用——它读取同一节点上 GPU 的指标。你没法从 node-B 上的 pod 去查询 node-A 上的 GPU 0。

所以原生 KEDA scaler 这条路被排除了。我需要一个在每个 GPU 节点上运行、并通过网络暴露指标的东西。

## 架构

为解决这个问题，我们可以构建一个跑在 GPU 节点上的自定义 DaemonSet（参考实现见 [keda-gpu-scaler](https://github.com/pmady/keda-gpu-scaler)）。在这个架构里，每个 pod：

1. 通过 [go-nvml](https://github.com/NVIDIA/go-nvml) 调用 NVML 读取本地 GPU 指标。
2. 用 KEDA 的 `ExternalScaler` 接口通过 gRPC 暴露这些指标。
3. KEDA operator 连接到这个 scaler，并驱动 HPA 做决策。

下图是完整的调用链：

{{< figure src="/images/posts/cncf/1495-gpu-autoscaling-on-kubernetes-with-keda-building-an-external-scaler/01-external-scaler-arch.svg"
    caption="每个 GPU 节点一个 DaemonSet pod 负责本地 NVML 读取，KEDA operator 通过 gRPC 的 ExternalScaler 接口取指标并驱动 HPA。指标读取留在节点本地，跨节点的那一段走网络——这正是本地调用无法跨越单 Deployment operator 的解法。" >}}

> 💡 **译注**：为什么一定要 DaemonSet，而不是一个中心化的 exporter？因为 NVML 是**节点本地**的库调用（本质是读 `/dev/nvidia*` 与驱动），没有远程查询接口。任何想知道某块 GPU 状态的东西，都必须在该 GPU 所在的节点上运行。这和 device plugin、node-exporter、metrics-server 的形态是同一个原因：硬件事实只能由本机代理上报。KEDA 的 `ExternalScaler` 接口恰好把「谁去读」和「谁来决策」解耦了，于是可以在节点上读、在控制面决策。

这套模式与 Kubernetes 在 device plugin 和 metrics server 上使用的是同一种——一个每节点运行的 agent，负责采集本地硬件数据。

## 可以按什么扩缩

这个 scaler 按每块 GPU 暴露以下指标：

- `gpu_utilization` —— SM（计算）利用率百分比
- `memory_utilization` —— 内存控制器利用率
- `memory_used_percent` —— VRAM 使用量百分比
- `temperature` —— GPU 核心温度（摄氏度）
- `power_draw` —— 当前功耗（瓦）

多 GPU 节点上，你可以选择一种聚合方式：`max`、`min`、`avg` 或 `sum`，也可以直接指定某个 GPU index。

## 预置 profile

多数人跑的都是少数几种 GPU 工作负载类型，所以我加了会设置合理默认值的 profile：

```yaml
triggers:
  - type: external
    metadata:
      scalerAddress: "keda-gpu-scaler.gpu-scaler.svc.cluster.local:6000"
      profile: "vllm-inference"
```

| **Profile** | **指标** | **目标值** | **激活阈值** | **适用场景** |
| --- | --- | --- | --- | --- |
| **vllm-inference** | `memory_used_percent` | 80% | 5% | LLM 服务，可缩到零 |
| **triton-inference** | `gpu_utilization` | 75% | 10% | Triton 模型服务 |
| **training** | `gpu_utilization` | 90% | 0% | 训练任务，不缩到零 |
| **batch** | `memory_used_percent` | 70% | 1% | 批推理，激进缩容 |

任何值都可以覆盖。也可以完全跳过 profile，直接设置 `metricType`、`targetValue`、`activationThreshold`。

## 快速开始

### 用 Helm 安装

```
helm install gpu-scaler deploy/helm/keda-gpu-scaler \
  --namespace gpu-scaler --create-namespace
```

chart 会部署一个 DaemonSet，调度到带 `nvidia.com/gpu.present=true` 的节点，并容忍 `nvidia.com/gpu` 污点。它默认使用 NVIDIA container runtime——如果你的集群没有，设置 `nvmlHostMounts.enabled=true` 直接挂载设备文件。

### 创建一个 ScaledObject

```yaml
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name: vllm-gpu-scaler
spec:
  scaleTargetRef:
    name: vllm-deployment
  minReplicaCount: 0
  maxReplicaCount: 8
  triggers:
    - type: external
      metadata:
        scalerAddress: "keda-gpu-scaler.gpu-scaler.svc.cluster.local:6000"
        profile: "vllm-inference"
```

就这样。KEDA 现在会按 GPU 显存使用情况来扩缩你的 vLLM Deployment，包括空闲时缩到零。

## 没有 GPU 也能测

这个 scaler 有一个 mock collector 模式用于测试。e2e 测试套件会起一个真实的 gRPC server，喂假 GPU 数据，跑完整的 `IsActive → GetMetricSpec → GetMetrics` 流程。11 个测试覆盖 profile、错误路径、流式传输、各种聚合模式。全部在 CI 里跑，不需要任何 GPU 硬件。

```
go test -v -tags=e2e -race ./tests/e2e/
```

## 下一步

构建自定义 external scaler 是扩展 CNCF 生态的有力方式。它展示了像 KEDA 这样的毕业项目如何保持灵活：允许工程师构建符合更新 AI 基础设施模式的自定义 DaemonSet，而不必把每一种工作负载都硬塞进同一个抽象里。

上面分享的代码片段和仓库，就是这套架构的一个开源参考实现。如果你在 Kubernetes 上跑 GPU 工作负载，并且想要原生理解 GPU 指标的自动扩缩，从 KEDA 的 `ExternalScaler` 接口入手是个非常好的起点。

GitHub：[keda-gpu-scaler](https://github.com/pmady/keda-gpu-scaler)

---

## 总结

1. **信号源错了，再准的 HPA 也没用。** 扩缩决策的输入如果只有 CPU / memory，GPU 打满或空转都不会反映到副本数上，成本与延迟同时受损。
2. **两个约束决定了实现形态。** `CGO_ENABLED=0` 排除了在 KEDA 核心里直接调 NVML；operator 单 Deployment 排除了跨节点读 GPU。DaemonSet + gRPC 是同时绕开这两条的唯一自然解。
3. **`ExternalScaler` 是被低估的扩展点。** 它把「读指标」与「做决策」解耦，任何只能在本机采集的硬件事实都能通过它接入 KEDA，不必改 KEDA 本体。
4. **profile 是降低使用门槛的关键设计。** vllm-inference / triton-inference / training / batch 覆盖了绝大多数场景，用户只需要三行 YAML；需要精细控制时再退回 `metricType` + `targetValue`。
5. **可测试性是这类组件能否被信任的前提。** mock collector + 11 个 e2e 用例让 CI 在没有 GPU 的机器上也能验证全链路，这对控制器类项目尤其重要。

一句话概括：GPU 指标只能在节点上读，所以扩缩逻辑必须下沉为一个每节点的 agent，再让 KEDA 通过网络来问它。

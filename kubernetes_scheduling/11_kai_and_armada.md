# 第 11 讲 · 两个专项调度器：GPU 共享与大规模短批

> 源码依据：
> - `kai-scheduler/KAI-Scheduler`（2026-12-21）
>   - `pkg/scheduler/actions/`（allocate / preempt / reclaim / consolidation / **stalegangeviction**）
>   - `pkg/scheduler/gpu_sharing/gpuSharing.go`（`FractionalGpuGroups`、`AllocateFractionalGPUTaskToNode`）
>   - `docs/plugins/`（gpupack / gpuspread / minruntime / taskorder …）
> - `armadaproject/armada`（2026-12-21）
>   - `internal/`（scheduler / scheduler-ingester / executor / eventingester / lookout）
>
> 本讲目标：理解**通用调度器的抽象在什么情况下会成为瓶颈**，
> 以及两个专项方案各自怎么破。

---

## 为什么还要两个调度器

前面讲的 Kueue、YuniKorn、Volcano、Koordinator，都算「通用」方案——
它们假设负载是「CPU + 内存为主的 Pod」。

但有两类负载打破了这个假设：

| 负载 | 打破的假设 |
|---|---|
| **GPU 训练** | GPU 不可分割、有拓扑、有显存独占性 |
| **百万级短批** | K8s API 的 QPS 扛不住，Pod 生命周期太短 |

两者都需要**重新考虑调度模型**，而不是加个插件就行。

---

## 一、KAI Scheduler：GPU 为什么不能像 CPU 那样切

![GPU 不可切片的三个原因](/images/posts/k8s-sched/ch11/01-why-gpu-special.svg)

### 原因一：显存是独占的

CPU 是「可被抢占的时间」——一个核可以分时给多个进程。
**GPU 的显存不是**：一个进程加载 CUDA context 后，显存由它的运行时管理，
别的进程无法「分时」使用同一块显存。

所以「两个人各用一半显存」在传统 CUDA 里做不到，
除非用 MIG（Multi-Instance GPU，把物理卡切成独立实例）或软件层的显存配额。

### 原因二：算力可以时间片，但延迟不可预测

NVIDIA 提供两种共享机制：

| 机制 | 原理 | 延迟特性 |
|---|---|---|
| **MPS**（Multi-Process Service） | 多个进程共享一个 context，并发执行 | 争用时互相拖慢 |
| **时间片** | 轮流占用 GPU | 切换开销，延迟波动大 |

两者都会让「我的训练 step 时间」变得不可预测——
所以对延迟敏感的任务（如在线推理）**不适合共享**。

### 原因三：拓扑与 NVLink 影响带宽

这是最容易被忽略、但对训练影响最大的一点。

一台 8 卡机器上，卡的连接方式可能是：

- 全部通过 NVSwitch 互连（最快）
- 分成两组，组内 NVLink、组间 PCIe（慢数倍）
- 全是 PCIe（更慢）

一个需要 8 卡做 all-reduce 的训练任务，如果被分到「跨组」的 8 张卡上，
**通信时间会翻几倍**，训练速度可能只有一半。

所以 GPU 调度必须同时解决**切分**和**拓扑**两个问题。

---

### KAI 怎么做的

**`FractionalGpu`**：把一张 GPU 按「份额」拆给多个 Pod。

看 `gpu_sharing/gpuSharing.go` 的关键结构：

```go
FractionalGpuGroups []schedulingv1alpha2.FractionalGpuGroup
```

```go
func AllocateFractionalGPUTaskToNode(ssn *framework.Session, stmt *framework.Statement,
    pod *pod_info.PodInfo, ...) {
    ...
    pod.SetFractionalGpuGroups(gpuForSharing.FractionalGpuGroups)
}
```

**这解决的是「一张卡给多个小任务用」**：
比如推理服务只需要 1/4 张卡的算力和显存，硬占一整张太浪费。

但注意：**它依赖底层的 GPU 共享能力**（NVIDIA 的 MPS 或 MIG，或厂商的虚拟化）。
KAI 只是**调度层**——它决定「谁分到多少份」，实际隔离靠运行时。

**拓扑感知**：`docs/plugins/` 里的两个插件是成对的：

| 插件 | 作用 | 什么时候用 |
|---|---|---|
| `gpupack` | 尽量把多个 Pod 塞到同一张卡/同一组 | 提高利用率（小任务） |
| `gpuspread` | 尽量把 Pod 分散到不同卡/不同组 | 隔离（避免互相干扰） |

> 💡 **补充**：这两个插件是互斥的，选哪个取决于你对**干扰**的容忍度。
> `gpupack` 利用率高但会互相影响延迟；`gpuspread` 延迟稳定但碎片多。
>
> 实践中常见做法是**按 QoS 分流**：在线推理用 `gpuspread`（保延迟），
> 离线训练用 `gpupack`（保吞吐）。

**弹性 gang**（elastic gang）：

这是 KAI 相对 Volcano 的一个差异点。Volcano 的 gang 是**刚性**的：
`minMember: 8` 就是 8，少一个都不行。

KAI 支持「弹性」：`minMember` 可以是一个范围。
比如「至少 4 个、最好 8 个」，调度器按当前资源情况决定给多少。

**为什么这个有用**：数据并行训练里，用的是「全或无」会浪费——
4 卡也能训（batch size 调小），只是慢一点。
弹性 gang 允许「资源紧张时降级运行」，而不是干等。

> 💡 **补充**：弹性 gang 的代价是**代码复杂度**。你的训练脚本必须能处理
> 「这次跑 4 卡、下次跑 8 卡」——这意味着要支持动态调整 world size、
> 重新分片数据。这在 PyTorch 里不是自动的（需要 torchrun 的弹性支持）。
>
> 所以「调度器支持弹性」不等于「你的作业能用弹性」。
> 这是个常见的落差。

---

## 二、Armada：为什么它要绕开 K8s 调度器

![Armada 的架构](/images/posts/k8s-sched/ch11/02-armada-arch.svg)

Armada 来自 Grafana Labs，管的是**百万级短批任务**（主要是 CI/测试/数据管道）。

### 问题：K8s API 扛不住

假设你要跑 100 万个短任务，每个跑 10 秒。用 K8s 原生方式：

- 创建 100 万个 Pod → API Server 要处理 100 万次写
- 每个 Pod 都要调度 → 调度器要处理 100 万次调度
- 每个 Pod 都要被 kubelet watch 到 → watch 压力巨大

K8s 的 API 设计是「状态最终一致」，适合**长期存在的对象**（Deployment、Service）。
它不适合「每天创建销毁上百万个对象」——etcd 会被写满，watch 会积压。

### Armada 的解法：把「调度」和「执行」拆到两个平面

看 `internal/` 的组成：

| 组件 | 职责 |
|---|---|
| **queue** | 接收入队（HTTP/gRPC），写入队列存储 |
| **scheduler** | 批量匹配：从队列取出作业，算出「放到哪些集群」 |
| **scheduler-ingester** | 把调度结果写入事件流 |
| **executor** | 在目标 K8s 集群上**批量创建** Pod |
| **eventingester** | 收集 Pod 状态变化 |
| **lookout** | 查询与 UI 后端 |

**关键设计**：调度器**不直接创建 Pod**。它只生成「指令」（在哪个集群跑什么），
写到 Redis/Pulsar 里，executor 去落地。

这样做的收益：

1. **调度吞吐不再受 K8s API 限制**——调度器只写 Redis
2. **executor 可以批量创建**——比如一次 create 100 个 Pod，而不是 100 次 API 调用
3. **调度器无状态**——可以水平扩展多个实例

### 队列与配额

Armada 的队列是**扁平 + 公平分享**：

```yaml
queue: ci
  priorityFactor: 1.0     # 数值越小优先级越高
  resourceLimits:
    cpu: 1000
    memory: 2000Gi
```

调度时按 `priorityFactor` 做加权公平（和 YuniKorn 的公平份额类似）。

> 💡 **补充**：Armada 的「队列」和 Kueue 的「ClusterQueue」最大差别是
> **它管理的是「作业」而不是「Pod」**。
>
> 一个 Armada Job 可以指定「跑 100 个副本，每个 1 核」，调度器把它当**一个单位**处理。
> 这和 Volcano 的 `PodGroup` 思路一致，但 Armada 走得更远——
> 它的 Job 定义里没有 K8s 的 PodSpec，而是自己的一套（可指定容器、环境、重试策略）。

### gang 的处理

Armada 也有 gang（`internal/scheduler/gang_validator.go`），但语义不同：

- Volcano 的 gang 是「要么全起，要么不起」
- Armada 的 gang validator 主要检查「一个 Job 的所有副本能不能同时满足」

因为 Armada 的作业大多是**独立副本**（100 个测试用例各跑各的），
而不是「必须协同」的分布式训练。所以它的 gang 更轻。

---

## 三、两个专项调度器的共同启示

把 KAI 和 Armada 放在一起看，能得出一个通用判断：

> **当负载的「单位」与 K8s 的假设不符时，通用调度器会成为瓶颈。**

| | K8s 假设 | KAI 的现实 | Armada 的现实 |
|---|---|---|---|
| 调度单位 | Pod | GPU 份额 | 百万级 Job |
| 资源 | CPU/内存可切分 | GPU 不可切 | 资源不是瓶颈，**API 是** |
| 生命周期 | 长期存在 | 训练几小时 | 10 秒级 |

两者都选择了**自己实现调度逻辑**，而不是在 K8s 上打补丁。
这印证了第 03 讲的结论：**有些缺口不是「功能缺失」，而是「模型不匹配」。**

> 💡 **补充**：这也解释了为什么社区里调度器这么多、且难以统一。
> 它们不是「重复造轮子」，而是**服务于不同的资源模型**。
> 试图用一个调度器覆盖所有场景，结果通常是每个场景都不好用。

---

## 四、小结

1. **GPU 不可切片**的三个原因：显存独占、算力共享有延迟代价、拓扑影响带宽
2. **KAI 的 `FractionalGpu`** 是调度层的份额分配，隔离靠底层（MPS/MIG）
3. **`gpupack` vs `gpuspread`** 是利用率与隔离的取舍
4. **Armada 绕开 K8s API**，因为百万级短任务的瓶颈在 API 而不在调度算法
5. **专项调度器的存在本身说明**：通用抽象有边界

---

## 下一讲

12 讲把整套东西收束成**一张决策树**，回答最初那个问题：

> 「我手上这个场景，到底该选哪个？」

同时会给几条**源码阅读建议**——因为这套讲义只能带你入门，
真正要改调度器时，你需要自己读代码。

会包含：

- 一张按「目标 → 负载形态 → 约束」三层展开的决策树
- 各项目的「最小可用配置」（从零搭起来的步骤）
- 读源码的顺序建议（先读哪个文件、跳过哪些）
- 一个「常见故障对照表」：现象 → 最可能的原因 → 该查哪个组件

这一讲是整套讲义的收尾，也是最实用的一讲。

# 认识 JobSet：面向分布式训练与 HPC 的统一作业 API

> 原文标题：Introducing JobSet
> 原文链接：https://kubernetes.io/blog/2025/03/23/introducing-jobset/
> 发布日期：2025-03-23
> 原文作者：Daniel Vega-Myhre（Google）、Abdullah Gharaibeh（Google）、Kevin Hannon（Red Hat）

---

## 核心要点

- JobSet 是 SIG 项目（`jobset.x-k8s.io`），把分布式批处理作业建模成「一组 Kubernetes Job」，为分布式 ML 训练与 HPC 提供统一 API，而不是给每个框架各造一套 CRD。
- 它补上了上游 Job API 的五个缺口：多种 Pod 模板、Job 分组、Pod 间通信、启动顺序、按拓扑域独占放置。
- 核心抽象是 ReplicatedJob——「一份 Job 模板 + 副本数」，声明式生成 N 个同构子 Job，不用靠脚本或 Helm 渲染出 N 份改过名字的 YAML。
- `failurePolicy.maxRestarts` 允许整个 JobSet 在子 Job 失败后被整体重建，从而从 checkpoint 续跑；不配置则任一子 Job 失败即整体失败。
- 自动创建并管理 headless Service，Pod 之间可用主机名互访；配合 Kueue 还能做队列、超额订阅与多租户。
- 官方示例是 4 个 TPU v5e slice、每 slice 2 个 VM、每个容器申请 4 颗 TPU 的 Jax 训练作业，全部靠一份 JobSet spec 描述。

## 导读

Kubernetes 已经是跑分布式训练最自然的地方，但单个 Job 对象描述不了「driver 一组、worker 四组、彼此要能按主机名互访、还得一个 slice 一个 Job」这类现实需求。这篇文章由 Google 与 Red Hat 的三位作者写就，解释 JobSet 为什么存在、它如何以 Job 为积木搭出更高层的 API，以及它具体怎么解决多模板、分组、通信、启动顺序和拓扑独占这五个问题。读完你会知道什么时候该用 JobSet 而不是裸 Job，也能看懂文末那份 TPU 多 slice 的示例配置里每个字段在做什么。

---

本文介绍 [JobSet](https://jobset.sigs.k8s.io/)：一个用于表达分布式作业的开源 API。JobSet 的目标是为 Kubernetes 上的分布式 ML 训练与 HPC 负载提供统一的 API。

## 为什么需要 JobSet？

Kubernetes 社区近期对批处理生态的增强，吸引了那些认为 Kubernetes 天然适合运行分布式训练负载的 ML 工程师。

大型 ML 模型（尤其是 LLM）无法塞进单台主机上 GPU 或 TPU 芯片的内存，通常要分散到数万颗加速芯片上，而这些芯片又可能跨越数千台主机。

因此，模型训练代码往往被打包成容器，并在所有这些主机上同时执行，进行分布式计算——它们通常用 all-gather、all-reduce 这类集合通信原语，把模型参数和/或训练数据集分片到目标加速芯片上，并在主机之间同步梯度。

这些负载特征恰好落在 Kubernetes 的强项上：在由计算资源组成的集群中高效调度容器化应用，并管理它们的生命周期。

Kubernetes 也非常可扩展：开发者可以定义自己的 Kubernetes API、对象，以及管理这些对象行为和生命周期的控制器，从而按需打造定制的分布式训练编排方案。

然而，随着分布式 ML 训练技术不断演进，仅靠现有的 Kubernetes 原语已经不足以描述它们了。

更进一步，Kubernetes 上分布式训练编排 API 的格局已经碎片化，而这片碎片化格局中的每一个既有方案都有各自的局限，使它们对分布式 ML 训练而言并非最优。

举例来说，KubeFlow training operator 为不同框架定义了各自的定制 API（例如 PyTorchJob、TFJob、MPIJob 等）；但每一种作业类型实际上都是针对目标框架定制的方案，语义与行为各不相同。

另一方面，Job API 填补了运行批处理负载的许多空白，包括 Indexed 完成模式、更高的可扩展性、Pod 失败策略与 Pod 退避策略——这里只列举了最近几项增强。但用上游 Job API 运行 ML 训练与 HPC 负载，仍需要额外的编排来填补以下缺口：

- **多模板 Pod**：大多数 HPC 或 ML 训练作业都包含不止一种 Pod。这些不同的 Pod 属于同一个负载，但需要运行不同的容器、申请不同的资源，或者拥有不同的失败策略。常见例子是 driver-worker 模式。
- **Job 分组**：大规模训练负载会横跨多种网络拓扑，例如跨多个机架运行。这类负载对网络延迟敏感，目标是让通信本地化、尽量减少跨越高延迟网络链路的流量。为此，负载需要被拆分成若干组 Pod，每组分配到一个网络拓扑。
- **Pod 间通信**：创建并管理在作业的各 Pod 之间建立通信所需的资源（例如 [headless Service](/docs/concepts/services-networking/service/#headless-services)）。
- **启动顺序**：有些作业要求 Pod 按特定顺序启动；有时 driver 应当先启动（如 Ray 或 Spark），另一些情况下则要求 worker 先就绪、再启动 driver（如 MPI）。

JobSet 以 Job API 为积木，为大规模分布式 HPC 与 ML 场景构建更丰富的 API，从而弥补这些缺口。

## JobSet 如何工作

JobSet 把分布式批处理负载建模为一组 Kubernetes Job。这样用户可以轻松地为不同的 Pod 组（例如 leader、workers、parameter servers 等）指定不同的 Pod 模板。

它用 ReplicatedJob 这个抽象来管理子 Job：ReplicatedJob 本质上是一份 Job 模板，加上期望的 Job 副本数。这提供了一种声明式的方式，可以轻松创建相同的子 Job，让它们跑在不同的加速器孤岛上，而不必借助脚本或 Helm chart 去生成许多份名字不同、内容相同的 Job。

针对上文描述的问题，JobSet 还有一些其他关键特性：

- **Replicated Job**：在现代数据中心里，GPU、TPU 这类硬件加速器被分配到由同构加速器组成的「孤岛」（island）中，岛内通过专用高带宽链路互联。例如，用户可能申请一组位于同一机架的主机，每台配备 H100 GPU，主机内的 GPU 芯片通过 NVLink 连接，而多条 NVLink 又通过 NVLink Switch 互连。TPU Pod 是另一个例子：TPU ViperLitePod 由 64 台主机组成，每台挂载 4 颗 TPU v5e 芯片，全部通过 ICI mesh 连接。当分布式训练作业跨多个这样的孤岛运行时，我们通常希望把负载切分成一组更小的同构作业，每个孤岛一个，让每个 Pod 主要与同一孤岛内的 Pod 通信来完成分段计算，而把梯度同步压在 DCN（data center network，带宽低于 ICI）上的量降到最低。
- **自动创建、配置并管理 headless Service 的生命周期**：默认启用基于 Pod 主机名的 Pod 间通信，配套的 headless Service 由系统自动配置并管理生命周期。
- **可配置的成功策略**：JobSet 支持针对特定 ReplicatedJob 配置成功策略，用 operator 指定其子 Job 是「任意一个」（Any）还是「全部」（All）完成。例如，你可以配置成：当且仅当属于 `workers` 这个 ReplicatedJob 的所有 Pod 都完成时，JobSet 才被标记为完成。
- **可配置的失败策略**：JobSet 支持配置失败策略，让用户指定 JobSet 在失败时最多重启多少次。只要有任意 Job 被标记为失败，整个 JobSet 就会被重建，从而让负载从最近的 checkpoint 恢复。未指定失败策略时，任何一个 Job 失败，JobSet 就直接失败。
- **按拓扑域独占放置**：JobSet 允许用户声明子 Job 与拓扑域之间是 1:1 独占关系，拓扑域通常是机架这样的加速器孤岛。例如，若 JobSet 创建了两个子 Job，该特性会强制每个子 Job 的 Pod 落在同一个孤岛上，并且每个孤岛只允许调度一个子 Job。这适用于这样的场景：用分布式数据并行（DDP）策略、跨多个计算孤岛（GPU 机架或 TPU slice）训练一个模型，每个加速器孤岛跑一份模型副本，确保前向与反向传播本身都发生在单个模型副本内部、走孤岛内连接加速芯片的高带宽互联，而只有模型副本之间的梯度同步才跨越孤岛、走带宽较低的数据中心网络。
- **与 Kueue 集成**：用户可以通过 [Kueue](https://kueue.sigs.k8s.io/) 提交 JobSet，从而实现集群超额订阅、在容量可用时排队运行、避免部分调度与死锁、启用多租户等能力。

下图是 JobSet 的对象层级——注意 ReplicatedJob 不直接产生 Pod，它产生的是 Job：

{{< figure src="/images/posts/kubernetes/623-introducing-jobset/01-object-hierarchy.svg" caption="JobSet 的对象层级：JobSet 管理若干 ReplicatedJob，ReplicatedJob 按副本数生成同构子 Job，子 Job 再按 Job API 的语义拉起 Pod。" >}}

## 示例用例

### 用 Jax 在多个 TPU slice 上做分布式 ML 训练

下面这个例子是一份 JobSet spec，用于在 4 个 TPU v5e [slice](https://cloud.google.com/tpu/docs/system-architecture-tpu-vm#slices) 上运行 TPU Multislice 负载。想进一步了解 TPU 的概念与术语，请参阅这份[文档](https://cloud.google.com/tpu/docs/system-architecture-tpu-vm)。

例子使用 [Jax](https://jax.readthedocs.io/en/latest/quickstart.html)——一个原生支持 JIT 编译、并通过 [OpenXLA](https://github.com/openxla) 面向 TPU 芯片的 ML 框架。当然，你也可以用 [PyTorch/XLA](https://pytorch.org/xla/release/2.3/index.html) 在 TPU 上做 ML 训练。

这个例子显式和隐式地使用了若干 JobSet 特性，开箱即用地满足了 TPU multislice 训练独特的调度需求，而用户需要做的配置极少。

```
# Run a simple Jax workload on 
apiVersion: jobset.x-k8s.io/v1alpha2
kind: JobSet
metadata:
  name: multislice
  annotations:
    # Give each child Job exclusive usage of a TPU slice 
    alpha.jobset.sigs.k8s.io/exclusive-topology: cloud.google.com/gke-nodepool
spec:
  failurePolicy:
    maxRestarts: 3
  replicatedJobs:
  - name: workers
    replicas: 4 # Set to number of TPU slices
    template:
      spec:
        parallelism: 2 # Set to number of VMs per TPU slice
        completions: 2 # Set to number of VMs per TPU slice
        backoffLimit: 0
        template:
          spec:
            hostNetwork: true
            dnsPolicy: ClusterFirstWithHostNet
            nodeSelector:
              cloud.google.com/gke-tpu-accelerator: tpu-v5-lite-podslice
              cloud.google.com/gke-tpu-topology: 2x4
            containers:
            - name: jax-tpu
              image: python:3.8
              ports:
              - containerPort: 8471
              - containerPort: 8080
              securityContext:
                privileged: true
              command:
              - bash
              - -c
              - |
                pip install "jax[tpu]" -f https://storage.googleapis.com/jax-releases/libtpu_releases.html
                python -c 'import jax; print("Global device count:", jax.device_count())'
                sleep 60
              resources:
                limits:
                  google.com/tpu: 4
```

> 💡 **译注**：为什么 `failurePolicy` 值得单独存在，而不是复用 Job 自己的 `backoffLimit`？因为两者的作用范围不同。`backoffLimit` 只管单个 Job 内部 Pod 的重试次数，而分布式训练的一致性单元是**整个作业**：只要有一组 worker 挂了，其余组持有的梯度或通信组（process group）就已经失效，继续跑下去只会得到错误的梯度。所以 JobSet 选择把「重启」的粒度提到作业级别——任一子 Job 失败就整体重建，让训练代码从 checkpoint 重新建立通信组；代价是重建期间所有 Pod 都要重新调度，这也是 `maxRestarts` 必须有上限的原因。

{{< figure src="/images/posts/kubernetes/623-introducing-jobset/02-failure-policy.svg" caption="failurePolicy 的重建循环：子 Job 失败触发判定，maxRestarts 未耗尽则整个 JobSet 被重建，训练代码从最近一次 checkpoint 续跑。" >}}

## 后续工作与参与方式

JobSet 路线图上还有若干计划今年开发的功能，可以在 [JobSet roadmap](https://github.com/kubernetes-sigs/jobset?tab=readme-ov-file#roadmap) 中查看。

欢迎任何形式的反馈。我们也欢迎更多贡献者，无论是修 bug、报 bug，还是帮忙加新功能、写文档。

可以通过[仓库](http://sigs.k8s.io/jobset)、[邮件列表](https://groups.google.com/a/kubernetes.io/g/wg-batch)或 [Slack](https://kubernetes.slack.com/messages/wg-batch) 联系我们。

最后，感谢[所有贡献者](https://github.com/kubernetes-sigs/jobset/graphs/contributors)，是你们让这个项目成为可能！

## 总结

- **定位**：JobSet 不替代 Job，而是在 Job 之上加一层「作业」语义。判断标准很简单：如果一份工作只需要一种 Pod 模板、不需要 Pod 间按主机名互访、也不关心跨拓扑的分组，那就直接用 Job，别加这一层。
- **ReplicatedJob 是关键抽象**：它把「同一份 Job 模板要几份」变成声明式字段。相比用 Helm 渲染 N 份改过名字的 YAML，好处不只是省事，而是副本数成为可被控制器观测和调谐的状态。
- **成功 / 失败策略的粒度是按 ReplicatedJob 算**：成功策略可以指定「Any」或「All」，失败策略则作用于整个 JobSet。这意味着重启的代价是全局的，`maxRestarts` 必须配合训练代码的 checkpoint 能力才有意义。
- **拓扑独占是给 DDP 用的**：`exclusive-topology` 把子 Job 钉在同一个加速器孤岛上，让高带宽互联只承载前向/反向传播，跨孤岛只走梯度同步。这是 JobSet 在性能层面最有价值的一个能力。
- **容易踩的坑**：默认行为是「任一子 Job 失败则整个 JobSet 失败」，而不是重试。生产上跑长时间训练务必显式配置 `failurePolicy.maxRestarts`，并确认训练代码真的实现了从 checkpoint 恢复——否则重建出来的只是「重新开始」，不是「续跑」。
- 一句话：JobSet 把「分布式训练作业」从一组需要脚本拼装的 Job，变成一个可声明、可调谐、可交给 Kueue 排队的单一对象。

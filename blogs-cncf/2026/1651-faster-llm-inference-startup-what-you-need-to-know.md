# 更快的 LLM 推理启动：你需要知道的那些事

> 原文标题：Faster LLM inference startup: What you need to know
> 原文链接：https://www.cncf.io/blog/2026/11/06/faster-llm-inference-startup-what-you-need-to-know/
> 发布日期：2026-11-06

---

## 核心要点

- 新增一个推理副本**只有在新实例能服务请求之后**才真正增加了容量；中间的加载权重、初始化 GPU、编译 kernel、捕获 CUDA Graph、warmup 都会计入启动时间。
- 启动优化可以按"复用什么"分成五层：模型文件、编译与调优产物、处理后的权重、活着的引擎、已初始化的执行状态——越往下复用越彻底，约束也越硬。
- vLLM 已合并常驻权重 daemon 与 `vllm preload`，通过 CUDA IPC 让新引擎直接映射已有分配；零拷贝模式与 sleep 模式下的权重 offload 存在互斥限制。
- vLLM 与 SGLang 的初始化引擎快照目前都只支持**单机、单卡、张量并行度为 1、相同软件环境**；恢复时仍需重新加载模型文件。
- Kubernetes 侧：KEP-2008（容器 checkpoint）已在 v1.30 进入 beta；KEP-5823（Pod 级 checkpoint/restore）标记为可实现、目标 v1.38 alpha，初期**不覆盖设备状态与跨节点恢复**，GPU 支持另有 KEP-6274。
- CRI 的 `CheckpointPod` / `RestorePod` API PR 已于 2026 年 7 月 22 日合并，但 Kubernetes 编排、containerd 与 CRI-O 的实现 PR 仍未合并；OCI 的 checkpoint 镜像定义（issue #962）也仍未决。

## 导读

弹性伸缩对无状态服务是个简单命题，对 LLM 推理不是：从进程启动到能吐出第一个 token，中间要做的工作量决定了扩容决策的真实延迟。这篇文章不做性能评测，而是做一件更基础的事——把散落在 vLLM、SGLang、Dynamo、llm-d 与 Kubernetes 各层的启动优化按"它到底保住了什么状态"分类，然后逐层说明各方进展与硬性边界。读完之后你能判断：某个方案宣称的"秒级冷启动"在你自己的硬件、驱动、并行配置下是否成立。

---

添加一个推理副本，只有在新实例能够服务请求之后才创造了容量。从启动进程到生成响应之间，LLM 服务器可能需要加载权重、初始化 GPU 资源、编译 kernel、捕获执行图（execution graph），以及预热引擎。重启、切换模型和扩容都会重复这些工作。

社区正在多个层面应对这些成本。vLLM 和 SGLang 正在开发复用权重与已初始化状态的方法。服务平台围绕热实例和快照构建工作流。Kubernetes、容器运行时和开放容器倡议（OCI）则在推进相关接口与制品（artifact）问题。

这些努力有着不同的边界，并各自独立推进。理解每种方法保留了哪些状态，有助于解释它的收益和当前的适用范围。

## 为什么启动一个推理服务器需要时间

一次典型的启动包含若干类工作。服务器启动进程、导入库。它读取模型文件、构造 tensor，并执行所需的权重变换。它初始化执行运行时与 worker 间通信、分配内存，并让引擎准备好提供服务。

有些工作是为了提升后续推理性能而专门做的。编译产出可执行的 kernel；autotuning 为某个配置挑选实现；CUDA Graph 捕获记录 GPU 操作，以便后续以更低的启动开销重放。[vLLM 优化文档](https://github.com/vllm-project/vllm/blob/main/docs/configuration/optimization.md)描述了启动期工作与稳态执行性能之间的权衡。

这个平衡取决于模型、软件、硬件和存储。一旦模型文件在本地有了缓存，引擎初始化可能变得更加显眼。一旦权重可以在 GPU 内存中被复用，导入、调优和 graph 捕获可能占据剩余延迟中更大的部分。

> 💡 **译注**：这解释了为什么"把模型放进本地盘"这类优化的收益会随时间递减。启动耗时由若干段串行工作组成，你消掉的总是最前面一段（读盘），剩下的段（初始化、编译、捕获）相对占比就上升了。所以性能优化必须看**当前瓶颈在哪一段**，而不是把所有"加速手段"叠加在一起——很多团队在权重已缓存的情况下继续加 IO 带宽，收益接近于零。

## 哪些可以复用而不必重建

启动优化可以按它们保留的工作来分组：

|  |  |  |  |
| --- | --- | --- | --- |
| **复用什么** | **方法** | **代表性项目或特性** | **仍然无法省去的工作** |
| 模型文件 | 预置与高效 loader | llm-d model cache、fastsafetensors | 权重处理与初始化 |
| 编译产物与调优结果 | 持久化 cache | vLLM 编译与 autotune cache | 运行时装配与 graph 捕获 |
| 处理后的权重 | 常驻 daemon 与权重传输 | vLLM preload、SGLang weight cache、ModelExpress | 引擎其余部分的构建 |
| 一个活着的引擎 | sleep/wake 与热实例 | vLLM sleep、SGLang memory saver、llm-d FMA | 恢复已释放的资源 |
| 已初始化的执行状态 | 引擎或容器快照 | vLLM snapshots、SGLang snapshot 提案、Snapshot、llm-d/GKE | 校验、恢复与善后工作 |

{{< figure src="/images/posts/cncf/1651-faster-llm-inference-startup-what-you-need-to-know/01-reuse-layers.svg"
    caption="五层复用模型：往下每走一层，被省掉的启动工作更多、恢复后更接近可用，但对硬件、驱动、并行配置和软件版本的约束也越严格。" >}}

这些方法可以在一个系统中同时出现，集成条件则因具体实现而异。例如，一个引擎可能在复用编译产物的同时，通过专用 loader 加载权重。快照工作流可能在捕获前丢弃一个空的 key/value（KV）cache，并在恢复后重建它。这个 cache 保存的是处理 token 时计算出的 attention 状态。

高效加载仍然是一个独立的工作领域。SGLang 文档中记录了几种 loader，如 pre-sharded state、fastsafetensors 和 streaming loader。llm-d 则记录了模型文件缓存以及其他启动路径。这些机制影响的是权重如何抵达引擎；它们保留的状态与"对一个已初始化进程做快照"并不相同。参见 [SGLang 模型加载](https://docs.sglang.io/docs/advanced_features/model_loading)、[llm-d 启动概览](https://github.com/llm-d/llm-d/blob/main/docs/operations/startup/model-loading-and-startup.md)。

## vLLM 和 SGLang 在做什么

### **vLLM**

vLLM 的 Fast Start 工作围绕一个常驻权重 daemon 展开。它加载并处理权重，把得到的 tensor 保留在 GPU 内存中，并通过 CUDA 进程间通信把它们暴露给兼容的引擎。权重 daemon 的实现和 `vllm preload` 命令已经合并。当前的 preload 文档还描述了在引擎启动前准备 FlashInfer autotune 结果的做法。参见 [Fast Start 实现](https://github.com/vllm-project/vllm/pull/54921)、[preload 文档](https://github.com/vllm-project/vllm/blob/main/docs/features/preload.md)。

这把缓存权重的生命周期与引擎重启解耦了。在零拷贝模式下，引擎映射 daemon 已有的分配。配置检查会决定复用是否合适，文档记录的路径也可以回退到常规加载。在引擎使用其内存期间，daemon 必须保持存活。CUDA IPC 句柄是节点本地的；文档中的多节点部署会在每个节点上本地提供相应的分片。

vLLM 也支持 sleep/wake，它保留一个活着的服务器，同时释放其大部分 GPU 内存。这提供了与"针对缓存权重启动一个新引擎"不同的生命周期。preload 文档指出了其零拷贝模式与通过 sleep 模式做权重 offload 组合使用时的限制。参见 [Sleep 模式](https://github.com/vllm-project/vllm/blob/main/docs/features/sleep_mode.md)。

另一个已合并的实现加入了实验性的已初始化引擎快照。vLLM 的 snapshot 工作流使用 CRIU 捕获和恢复 Linux 进程状态，并由 CUDA checkpoint 支持处理 GPU 状态。其文档所述范围要求同一台机器、兼容的环境，单张 NVIDIA GPU 且张量并行度为 1。它在捕获前释放权重和 KV 状态，并在恢复时重新加载，因此仍然依赖模型文件。恢复过程还会校验一个已记录的生成结果。参见 [已初始化引擎快照](https://github.com/vllm-project/vllm/blob/main/docs/features/initialized_snapshots.md)。

### **SGLang**

SGLang 已合并一个权重缓存 daemon，它持有处理后的权重，并通过 CUDA IPC 与新引擎实例共享。其 Fast Engine Recovery 路线图讨论了在这个基础上扩展，包括更广的模型与量化覆盖、内存传输、daemon 生命周期，以及剩余的初始化成本。该路线图描述的是超出已合并初始实现的方向。参见 [权重缓存实现](https://github.com/sgl-project/sglang/pull/27139)、[Fast Engine Recovery 路线图](https://github.com/sgl-project/sglang/issues/33522)。

SGLang 还暴露了内存释放/恢复与生成暂停/继续的操作，供外部快照集成使用。释放后权重是否仍然可用，取决于配置的内存策略，包括 CPU 备份。这些操作让集成方能够为捕获做准备、并在之后恢复引擎；但周边的工作流仍需自行协调它们。

已初始化引擎快照是另一个方向。开放 RFC 与实现 PR 提议在 SGLang 完成初始化之后、其 HTTP 服务绑定之前进行捕获。其初始范围为单张 NVIDIA GPU、张量并行度为 1，且宿主与软件环境相同。模型权重仍保留在外部，并在恢复后重新加载。参见 [初始化快照 RFC](https://github.com/sgl-project/sglang/issues/43965)、[实现 PR](https://github.com/sgl-project/sglang/pull/40736)。

两个框架也都提出了与外部 checkpoint 编排器协作的开放提案。引擎负责准备自身状态并恢复服务；外部系统负责捕获、存储与恢复进程。这些提案针对一个实际边界：节点 agent 可以操作 checkpoint 工具，而推理引擎知道它的请求、缓存和通信资源何时适合被安全捕获。参见 [vLLM 提案](https://github.com/vllm-project/vllm/issues/60422)、[SGLang 提案](https://github.com/sgl-project/sglang/issues/44523)。

## 平台如何把机制变成启动工作流

### **Snapshot 与 Dynamo**

ai-dynamo 组织中独立的 Snapshot 项目为 Kubernetes 上的 GPU 工作负载提供 checkpoint 与 restore 原语。它的 operator 与节点 agent 协调 CRIU 和 CUDA checkpoint 操作，提供 `PodSnapshot`、`SnapshotJob` 等资源。Dynamo 把这些原语集成进它的服务工作流。参见 [Snapshot 项目](https://github.com/ai-dynamo/snapshot)。

Snapshot 文档中的存储路径使用节点 agent 可访问的共享持久卷。agent 侧组件管理制品搬运与恢复时的访问。当前存储文档支持通过 Kubernetes PersistentVolumeClaim（PVC）提供存储；对象存储后端保留给未来使用。硬件、驱动、运行时与工作负载兼容性仍然约束恢复。参见 [存储模型](https://github.com/ai-dynamo/snapshot/blob/main/docs/operations/storage.md)。

框架示例还展示了其中涉及的应用侧工作。SGLang 示例挂载了一个 entrypoint，由它预热引擎、暂停生成、释放内存，并发出"可以安全捕获"的信号。恢复之后，它恢复内存与生成、校验一次生成结果，然后启动 API。vLLM 指南在 v0.27.1 上验证了它自己的 entrypoint，并明确说明该示例在 v0.28 上不工作。这说明该集成存在兼容性边界。参见 [SGLang 指南](https://github.com/ai-dynamo/snapshot/blob/main/docs/guides/sglang.md)、[vLLM 指南](https://github.com/ai-dynamo/snapshot/blob/main/docs/guides/vllm.md)。

Dynamo 另外开发了 GPU Memory Service，它把 GPU 内存的所有权移出引擎进程。其集成与快照支持需要**按版本**阅读：Dynamo v1.4.0 的 Snapshot 文档明确指出，GMS 加 Snapshot 处于禁用状态，不支持用于生产。参见 [GPU Memory Service](https://github.com/ai-dynamo/dynamo/tree/main/lib/gpu_memory_service)、[带版本的 Snapshot 文档](https://docs.dynamo.nvidia.com/dynamo/v1.4.0/kubernetes/operations/cold-start-optimizations/dynamo-snapshot)。

> 💡 **译注**：这里强调"按版本读"，是因为 GPU 快照的兼容性由驱动、CUDA 版本、框架版本三者共同决定，而这三者又常常在同一个平台里版本交错。一句"支持 GMS + Snapshot"如果离开版本号就几乎没有信息量——同一个文档在 v1.4.0 说禁用，在更早或更晚的版本里可能完全是另一种表述。评估这类特性时，把版本号写进结论是必需的。

### **llm-d**

llm-d 记录了几种启动方式。其 Pod Snapshots 指南当前覆盖使用 GKE Pod Snapshots 的单 GPU vLLM 与 SGLang 部署，基于 gVisor 的 GKE Sandbox，以及 Google Cloud Storage。首个实例加载并预热模型、准备其内存，然后触发快照。后续兼容的 Pod 恢复该状态并继续运行框架。指南指出，平台无关的 CRIU 后端仍在开发中。参见 [Pod Snapshots 指南](https://github.com/llm-d/llm-d/blob/main/guides/pod-snapshot/README.md)。

这个后端与 Snapshot 的 CRIU 路径不同。gVisor 通过自己的 checkpoint 机制保存 sandbox 状态；GKE 则记录了通过 NVIDIA checkpoint 支持捕获 GPU 状态。因此，类似的高层工作流并不意味着相同的 checkpoint 格式或 API。参见 [GKE Pod snapshots](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/pod-snapshots?hl=en)。

Fast Model Actuation 采用另一种思路。它使用控制器和 requester/launcher 的 Pod 编排来管理 vLLM 实例。根据可用状态与放置情况，它可以唤醒一个休眠实例，或通过一个已加载 Python 模块的 launcher 启动新实例。它的热路径依赖于把保留的实例与分配到的 GPU 匹配起来。参见 [FMA 指南](https://github.com/llm-d/llm-d/blob/main/guides/fast-model-actuation/README.md)。

llm-d 还记录了 ModelExpress，它使用 NIXL 和基于兼容网络的远程直接内存访问（RDMA）把权重从种子副本传输到其他副本。这改变的是权重分发方式，而引擎启动的其他工作仍留给接收方实例。这三条路径说明了为什么一个平台的启动工作无法用单一 checkpoint 特性来概括。参见 [ModelExpress 集成](https://github.com/llm-d/llm-d/blob/main/guides/modelexpress-p2p/README.md)。

## Kubernetes 的 checkpoint 与 restore 现状

Kubernetes Checkpoint Restore Working Group 提供了一个协调用例、API 提案以及与各 SIG 和运行时集成的场所。其章程还把 checkpoint 归档效率列为需要重新审视的领域。该小组的范围涉及平台编排；推理框架则继续独立开发其内部的启动机制。参见 [工作组章程](https://github.com/kubernetes/community/blob/main/wg-checkpoint-restore/charter.md)。

Kubernetes 已经通过与 Kubernetes Enhancement Proposal（KEP）2008 相关的工作具备了容器 checkpointing 能力，该能力在 v1.30 达到 beta。KEP-5823 处理 Pod 级的 checkpoint 与 restore。它被标记为可实现，目标是 v1.38 alpha；该里程碑是交付目标。其初始边界不包含设备状态与跨节点恢复。GPU 支持另有一个暂定提案 KEP-6274，其 enhancement PR 仍处于开放状态，讨论设备分配与兼容性。参见 [容器 checkpoint API](https://kubernetes.io/docs/reference/node/kubelet-checkpoint-api/)、[Pod 级提案](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/5823-pod-level-checkpoint-restore)、[GPU 提案](https://github.com/kubernetes/enhancements/pull/6275)。

在容器运行时接口（CRI）这一边界上已有具体进展。新增 `CheckpointPod` 与 `RestorePod` 的 PR 于 2026 年 7 月 22 日合并。当前接口描述了保持一致的捕获、checkpoint 之后的恢复，以及恢复失败时的清理。Restore 会在容器开始执行之前准备好它们。Kubernetes 编排层与 containerd 的实现 PR 仍未合并；CRI-O 的实现 PR 是草稿状态。参见 [CRI API 变更](https://github.com/kubernetes/kubernetes/pull/140366)、[Kubernetes 实现](https://github.com/kubernetes/kubernetes/pull/140186)、[containerd 实现](https://github.com/containerd/containerd/pull/13822)、[CRI-O 实现](https://github.com/cri-o/cri-o/pull/10313)。

CRI 把 checkpoint 文件及其布局留给运行时决定。OCI 处理的是另一个关注点：打包与分发。其镜像规范支持通用制品（artifact），其分发规范提供仓库传输与 referrers 机制。这些设施可以承载 checkpoint 载荷，但并不定义其执行状态的语义。参见 [OCI 制品指引](https://github.com/opencontainers/image-spec/blob/v1.1.1/manifest.md#guidelines-for-artifact-usage)、[OCI 分发规范](https://github.com/opencontainers/distribution-spec/blob/v1.1.1/spec.md)。

针对 checkpoint 的 OCI 镜像提案 issue #962 仍处于开放状态。Podman 可以创建 checkpoint 镜像，checkpointctl 可以从 checkpoint 归档构建兼容 OCI 的镜像，containerd 也有自己的 checkpoint media type。这些是已经存在的打包实践，与一个尚未解决的统一定义提案并存。仅有仓库存储并不能建立跨运行时或跨 GPU 环境的恢复兼容性。参见 [checkpoint 镜像提案](https://github.com/opencontainers/image-spec/issues/962)、[checkpointctl](https://github.com/checkpoint-restore/checkpointctl)、[containerd media type](https://github.com/containerd/containerd/blob/main/core/images/mediatypes.go)。

{{< figure src="/images/posts/cncf/1651-faster-llm-inference-startup-what-you-need-to-know/02-snapshot-flow.svg"
    caption="一次捕获、多次恢复的典型链路：首实例预热并准备可捕获状态，节点 agent 执行 CRIU/CUDA checkpoint 并归档，后续实例在相同的机器、驱动与环境约束下恢复并校验。" >}}

## 正在探索的方向

路线图覆盖了若干剩余成本。vLLM 的 Fast Start 工作包括权重缓存校验、调优、进程启动、profiling 和 graph 捕获等问题。SGLang 的 Fast Engine Recovery 路线图包括更广的模型覆盖、内存传输、daemon 生命周期，以及权重加载之外的初始化。它们的任务列表描述的是方向；具体实现各自带有自己的状态与支持配置。

Snapshot 生命周期提案也在探索应用如何上报"可以安全捕获"，以及如何得知恢复已经完成。Snapshot 项目的 application hook 设计讨论了用文件、HTTP 和 Unix 信号来完成这些状态转换。框架提案则从引擎侧切入同一边界。它们的存在并不证明已经存在一个被各项目普遍采用的共享协议。参见 [应用生命周期 hook 提案](https://github.com/ai-dynamo/snapshot/issues/411)。

在平台层与运行时层，正在进行的工作涉及 Pod 与 GPU 契约、checkpoint 制品以及兼容性。对关注这一领域的读者来说，有用的问题仍然很具体：哪些工作被保留了、它由哪个组件拥有、恢复还需要什么、以及该实现支持哪些环境。

## 延伸阅读

- [vLLM Fast Start 路线图](https://github.com/vllm-project/vllm/issues/56049)：权重加载之外的方向，包括调优、初始化与校验。
- [SGLang Fast Engine Recovery 路线图](https://github.com/sgl-project/sglang/issues/33522)：权重缓存的演进，以及正在讨论的其他启动成本。
- [vLLM 已初始化引擎快照设计](https://github.com/vllm-project/vllm/pull/51360)：捕获边界、兼容性检查与恢复校验。
- [外部 checkpoint 编排 RFC](https://github.com/vllm-project/vllm/issues/60422)：推理引擎与外部编排器各自职责的建议。
- [OCI checkpoint 镜像定义提案](https://github.com/opencontainers/image-spec/issues/962)：制品布局、元数据与互操作性问题。
- [Kubernetes Checkpoint Restore Working Group](https://github.com/kubernetes/community/tree/main/wg-checkpoint-restore)：社区范围、会议记录，以及跟进平台工作的入口。

---

## 总结

- **先问"瓶颈在哪一段"。** 权重已本地缓存后，剩下的延迟主要在引擎初始化、编译/autotune 与 graph 捕获；此时继续优化存储几乎无效。用分层模型定位瓶颈，比堆叠加速手段更有效。
- **五类复用各有代价。** 模型文件缓存最安全但收益最小；快照收益最大，但要求同机、同驱动、同软件环境，而且多数实现仍要重新加载权重。
- **框架层的现状是"基础设施已合并、覆盖面仍窄"。** vLLM 与 SGLang 的权重 daemon/CUDA IPC 已经落地，但已初始化引擎快照普遍限定单卡、TP=1；SGLang 的快照仍在 RFC + PR 阶段。
- **平台层不要混淆"相似工作流"与"相同格式"。** Snapshot 走 CRIU，GKE 走 gVisor 自有 checkpoint 机制加 NVIDIA GPU checkpoint 支持；上层流程相似，底层制品与 API 不通用。
- **Kubernetes 侧要盯三个层次：** KEP-2008（容器级，v1.30 beta）、KEP-5823（Pod 级，目标 v1.38 alpha，不含设备状态与跨节点恢复）、CRI 的 `CheckpointPod`/`RestorePod`（API 已合并，运行时实现未合并）。API 合并不等于可用。
- **一句话：** LLM 冷启动优化没有银弹，只有"在哪个约束下复用哪段状态"的清晰取舍——把这个取舍讲清楚，比宣称秒级启动更有价值。

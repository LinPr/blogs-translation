# Kelemetry：Kubernetes 控制面的全局追踪

> 原文标题：Kelemetry: global tracing for Kubernetes control plane
> 原文链接：https://www.cncf.io/blog/2023/07/27/kelemetry-global-tracing-for-kubernetes-control-plane/
> 发布日期：2023-07-27

---

## 核心要点

- Kelemetry 是字节跳动开发的 Kubernetes 控制面追踪系统，把跨组件的「声明式协调」串成一条可读的 trace。
- 核心建模创新是**「对象即 span，事件即子 span」**：不再给单次请求设根 span，而是给对象本身设 span，用所有权关系拼出父子层级。
- 每条 trace 的时长被**硬性限制在 30 分钟**，事件按所属半小时分桶，以规避存储后端对超长/超大 trace 的性能问题。
- 审计日志与对象状态的关联靠 `resourceVersion`：对象更新会得到新的唯一值，据此可反查是哪条审计日志造成的改动。
- 在 Jaeger 查询前端与存储后端之间插入一层转换插件，提供 Tree / Timeline / Tracing / Grouped 四种视图，靠设置 Service name 选择。
- 字节内部规模：每天产生 **80 亿** span（不含对象 span），用 multi-raft 缓存后端替代 etcd。

## 导读

传统分布式追踪假设「一次用户请求 = 一棵 span 树」，但 Kubernetes 的 API 是异步且声明式的：没有人直接调用 ReplicaSet 控制器，ReplicaSet 控制器也不直接调用 kubelet，因果链是间接的。这导致「trace 该怎么定义」在 K8s 里变得模糊，各组件只能各自实现内部追踪，形成一座座可观测性孤岛。Kelemetry 的思路是把追踪对象从「操作」换成「对象」：给每个 K8s 对象一个 span，把它上面发生的每个事件作为子 span，再用对象之间的 owner 关系把这些 span 连起来。这篇文章完整记录了这个模型、审计日志与事件的采集细节、四种前端视图的实现，以及两个真实排障案例。

---

Kelemetry 是字节跳动开发的、面向 Kubernetes 控制面的追踪系统。它把各个 Kubernetes 组件的行为连接起来，追踪单个 Kubernetes 对象的完整生命周期，以及不同对象之间、不同集群之间的交互，从而让 Kubernetes 系统更可观测、更易理解、更易调试。

## 背景

在传统分布式追踪里，一条「trace」通常对应用户请求期间的内部调用。具体来说，trace 在用户请求到达时创建根 span，随后每次内部 RPC 调用都开启一个新的嵌套 span。由于父 span 的时长通常覆盖其子 span，这条 trace 可以直观地用树或火焰图来观察，层级即表示组件之间的依赖关系。

与传统 RPC 系统相反，Kubernetes API 是异步且声明式的。要执行某个动作，一个组件会在 apiserver 上更新对象的 `spec`（期望状态），然后其他组件不断尝试自我修正以达成该期望状态。例如，当我们把一个 ReplicaSet 从 3 个副本扩容到 5 个副本时，我们更新 `spec.replicas` 字段为 5。原生的 replica set 控制器观察到这个变化，就会不断创建新的 pod 对象，直到 pod 总数为 5。当某个 kubelet 观察到有一个 pod 是给它所管理的节点的，它就会在该节点上启动容器，以匹配 pod 中的 spec。

在这个过程中，我们从未直接调用 replica set 控制器，replica set 控制器也从未直接调用 kubelet。这意味着我们无法观察到组件之间直接的因果关系。如果在这个过程中的某个时刻删掉原来 3 个 pod 中的一个，replica set 控制器会额外创建一个 pod，与另外两个新 pod 一起凑齐数量，而我们无法把这个创建行为归因于 ReplicaSet 的扩容，还是归因于那次 pod 删除。因此，由于「trace」或「span」的定义是模糊的，传统的基于 span 的分布式追踪模型几乎无法直接套用到 Kubernetes 上。

过去，各个组件实现过自己的内部追踪，通常是每个「协调循环」（reconcile loop）一条 trace（例如 [kubelet tracing](https://github.com/kubernetes/enhancements/pull/2832) 只追踪处理单次 pod 创建/更新时的同步操作）。然而，大量面向用户的行为只有通过观察多个协调循环才能理解；比如 ReplicaSet 扩容的过程，只能从 replica set 控制器处理 ReplicaSet 更新或 pod 就绪更新的多个协调循环中推断出来。

Kelemetry 的目标就是解决可观测性数据孤岛的问题：它提供一个基本与组件无关、非侵入式的服务，收集并连接来自不同组件的信号，以 trace 的形式展示相关数据。

下图概括了 Kelemetry 的信号汇聚路径：

{{< figure src="/images/posts/cncf/469-kelemetry-global-tracing-for-kubernetes-control-plane/01-dataflow.svg"
    caption="Kelemetry 把 apiserver 审计日志与对象事件两路信号按对象归并，用分布式 KV 保存「对象 → trace/span ID」映射，最终拼成一条 trace。" >}}

## 设计

### 对象即 span

Kelemetry 采用了另一种思路，灵感来自 [kspan](https://github.com/weaveworks-experiments/kspan) 等早期项目——不是试图把某一次操作指定为根 span，而是**为对象本身创建一个 span**，对象上发生的每个事件都是它的子 span。进一步地，不同对象通过它们的属主（ownership）关系连接在一起，使得子对象的 span 成为其父对象 span 的子 span。这样我们就有了两个维度：树形层级表达对象层级与事件作用域，时间轴表达事件顺序，而事件顺序通常与因果关系一致。

例如，当我们创建一个单 pod 的 deployment 时，deployment 控制器、replica set 控制器与 kubelet 之间的交互，可以借助审计日志和事件的数据在一条 trace 中展示出来：

（原文此处配有一张 trace 截图。）

由于追踪通常用于跟踪持续数秒的短生命周期请求，trace 存储实现可能并不支持生命周期很长、或 span 数量过多的 trace；span 太多的 trace 在某些存储后端上还会引发性能问题。因此，我们把每条 trace 的时长限制在 **30 分钟**内，做法是把每个事件归入它所属的那个半小时。例如，12:56 发生的事件会被归入 12:30–13:00 这个对象 span。

我们使用分布式 KV 存储保存一份映射，键为 (cluster, group, resource, namespace, name, field, 半小时时间戳)，值为为该对象创建的 trace/span ID，以保证每个对象只创建一条 trace。

> 💡 **译注**：为什么必须把「对象 → span ID」做持久化映射，而不是让消费者自己算？因为审计日志和事件是两条完全独立的流，到达 Kelemetry 的顺序、批次、甚至来源集群都不同；要在两条流里认出「这是同一个对象的同一个半小时」，就必须有一个共享的、可并发读写的外部状态。分布式 KV 在这里承担的是「去重 + 关联」两个职责，这也是为什么后面提到字节内部要换成 multi-raft 缓存后端——etcd 在这个写入模式下会成为瓶颈。

### 审计日志采集

Kelemetry 的主要数据源之一是 apiserver 审计日志。审计日志提供了关于每次控制器操作的丰富信息，包括发起请求的客户端、涉及的对象、从接收请求到完成的精确耗时等。在 Kubernetes 架构中，每次对象变更都会触发正在 watch 它的控制器去协调，进而引发后续的对象变更，因此观察对象变更相关的审计日志，有助于理解一系列事件中控制器之间的交互。

Kubernetes apiserver 审计日志有两种暴露方式：日志文件与 webhook。一些云厂商实现了自己的审计日志采集方式（例如 [Amazon EKS](https://docs.aws.amazon.com/eks/latest/userguide/control-plane-logs.html)、[GKE](https://cloud.google.com/kubernetes-engine/docs/how-to/audit-logging#enabling_audit_logging)），而厂商无关的审计日志采集配置方案[在社区里进展甚微](https://github.com/kubernetes/kubernetes/pull/71230)。为了简化自建集群的部署流程，Kelemetry 提供了一个审计 webhook server 来接收原生审计 webhook 请求，同时也暴露了一套插件 API，用于实现从厂商特定消息队列中消费审计日志。

### 事件采集

Kubernetes 控制器在处理对象的过程中会发出与该对象关联的「事件」（event）。用户执行 `kubectl describe` 时看到的就是这些事件；它们通常提供对控制器处理过程的更友好描述。例如，当调度器无法调度某个 pod 时，它会发出一个 `FailToSchedulePod` 事件，并带上详细消息：

> 0/4022 nodes are available to run pod xxxxx: 1072 Insufficient memory, 1819 Insufficient cpu, 1930 node(s) didn't match node selector, 71 node(s) had taint {xxxxx}, that the pod didn't tolerate.

由于事件是针对 `kubectl describe` 命令优化的，它们并不保留每一个原始事件。它们只存储最后一次的时间戳以及事件被记录的次数。另一方面，Kelemetry 通过 Kubernetes 的对象 list-watch API 获取事件，而这只会暴露事件对象的最新版本。为了避免事件重复，Kelemetry 使用若干启发式规则来「猜测」某个事件是否应被上报为一个 span：

- 持久化最后处理的事件时间戳，重启后忽略该时间戳之前的事件。虽然事件并不保证按序到达（原因包括客户端时钟偏移、控制器-apiserver-etcd 往返延迟不一致等），但这个延迟相对较小，足以消除大部分因控制器重启而重复的事件。
- 校验事件的 resource version 确实发生了变化，避免因 relist 造成的重复。

### 把对象状态关联到审计日志

在研读审计日志排查问题时，我们最想知道的是「这个请求改了什么」，而不是「谁发了这个请求」，尤其是在每个组件的语义并不清晰的时候。Kelemetry 运行一个控制器来 watch 对象的创建、更新与删除事件，并在收到审计事件时把它们与审计 span 关联起来。当一个 Kubernetes 对象被更新时，它的 `resourceVersion` 字段会被更新为一个新的唯一值。这个值可用于关联这次更新对应哪条审计日志。对象 diff 与快照缓存在分布式 KV 存储中，之后再被审计消费者关联上去，使每条审计日志 span 都包含该控制器所变更的字段。

跟踪 resource version 还有助于识别控制器之间的 409 冲突。冲突请求发生在客户端传入的 resource version 太旧时，而与它冲突的那个请求，正是把 resource version 从这个旧值改成另一个值的请求。Kelemetry 能够把具有相同旧 resource version 的多条审计日志聚合在一起，把审计请求及其后续冲突作为相关的子 span 展示出来。

为了确保可用性无缝，该控制器采用了多 leader 选举机制，允许控制器的多个副本同时 watch 同一个集群，从而在控制器重启时不丢事件。

### 前端 trace 转换

在传统追踪中，一个 span 总是在同一个进程内开始并结束（通常还是同一个函数）。因此，OTLP 这类追踪协议并不支持在一个 span 完成后修改它。遗憾的是，Kelemetry 面对的情况并非如此，因为对象不是一个正在运行的函数，也没有一个专门为启动或停止它的 span 而存在的进程。于是，Kelemetry 在创建之后立即对对象 span 做终结（finalize），并把额外数据作为子 span 写入。这就是为什么每条审计日志和每个事件都是一个子 span，而不是对象 span 上的一条日志。

然而，由于审计日志的结束时间/时长通常没什么价值，trace 视图会非常难看且浪费空间：

（原文此处配有一张转换前的 trace 视图截图。）

为了改善用户体验，Kelemetry 在 Jaeger 查询前端与存储后端之间插入一层，在把存储后端结果返回给查询前端之前，对它执行自定义的转换流水线。

Kelemetry 目前支持 4 种转换流水线：

- **Tree**：简化字段名（如 service name / operation name）之后的原始 trace 树
- **Timeline**：剪除所有嵌套的伪 span，把所有事件 span 直接放到根 span 之下，效果上相当于提供了一份审计日志
- **Tracing**：把非对象 span 扁平化为相关对象 span 的日志
- **Grouped**：在 Tracing 流水线输出之上，为每个数据源（`audit` / `event`）创建新的伪 span。当多个组件把各自的 span 发送给 Kelemetry 时，某个组件的负责人可以专注看自己组件的日志，并方便地与其他组件的日志交叉核对

{{< figure src="/images/posts/cncf/469-kelemetry-global-tracing-for-kubernetes-control-plane/02-transform.svg"
    caption="四种视图共用同一份存储结果，只是渲染语义不同；用户在 trace 搜索时设置「Service name」即可选择流水线。" >}}

用户可以在 trace 搜索时设置「Service name」来选择转换流水线。中间存储插件会为每个 trace 搜索结果生成一个新的「cache ID」，并把 cache ID 与实际 trace ID 及所用转换流水线一起存入缓存 KV。当用户查看某条 trace 时，传入的是 cache ID，中间存储插件把它转换成实际 trace ID，并执行与该 cache ID 关联的转换流水线。

### 突破时长限制

如上所述，trace 不能无限增长，因为那可能给某些存储后端带来问题。作为替代，我们每 30 分钟开启一条新 trace。这会造成令人困惑的体验：一个从 12:28 开始滚动的 deployment，它的 trace 会在 12:30 突然终止，用户必须手动跳到 12:30 的下一条 trace 才能继续看下去。为了避免这种认知负担，Kelemetry 存储插件在搜索 trace 时会识别带有相同对象标签的 span，把它们连同用户指定的搜索时间范围一起，用同一个 cache ID 存储。渲染 span 时，所有相关 trace 会被合并，具有相同对象标签的对象 span 会被去重，其子 span 会被合并。trace 搜索的时间范围就成了这些 trace 的裁剪范围，从而把一组对象的完整故事作为单条 trace 展示出来。

> 💡 **译注**：这里其实是用「写时切分、读时合并」替代了「写入时就维护一条长 trace」。好处是存储端每次只处理 30 分钟的定长时间窗，索引与 compaction 都是可预测的；代价是把拼接成本推到了查询侧，并且依赖对象标签（cluster/group/resource/namespace/name）作为跨时间窗的稳定主键。这也解释了为什么这条链路必须有一个缓存 KV：cache ID 本身就是「一组 trace + 一个时间范围 + 一条流水线」的引用。

### 多集群支持

Kelemetry 可以部署为监控来自多个集群的事件。在字节跳动，Kelemetry 每天创建 **80 亿** span（不含对象 span），使用的是 multi-raft 缓存后端而非 etcd。对象可以链接到来自另一个集群的父对象，从而为 federation 等跨集群组件提供追踪能力。

## 未来改进

### 采纳自定义追踪源

要真正把 K8S 生态里所有孤岛之间的可观测性连接起来，仅有审计日志和事件是不够的。Kelemetry 将收集来自现有组件的 trace，并把它们整合进 Kelemetry 的 trace 体系，以提供整个系统的统一且专门化的视图。

### 批量分析

有了 Kelemetry 聚合出的 trace，回答「这个 deployment 从升级开始到第一次拉取镜像花了多久」这类问题要容易得多，但我们仍然缺少在大规模上聚合这些指标、从而给出整体性能洞察的能力。通过每半小时分析一次 Kelemetry 的 trace 输出，我们可以识别一系列 span 中的模式，并把它们归类为不同的场景。

## 使用案例

### 1. 发现异常的 replicaset 控制器

有用户报告说，一个单副本的 deployment 在不断创建新 pod。我们可以直接用 deployment 名去查 Kelemetry trace，分析 replicaset 与它创建的 pod 之间的关系：

（原文此处配有 trace 截图。）

借助这条 trace，我们可以观察到几个关键点：

- replicaset 控制器发出了 `SuccessfulCreate` 事件，说明 pod 创建请求成功返回，并已被 replicaset-controller 在其 replicaset 协调循环中 ACK。
- 没有任何 replicaset status 更新事件，说明 replicaset-controller 里的 pod 协调循环没能更新 replicaset 状态，或者根本没有观察到这些 pod。

进一步看其中一个 pod 的 trace：

- 自创建之后，replicaset-controller 再没有与该 pod 交互，连失败的更新请求都没有。

因此我们可以得出结论：replicaset-controller 里的 pod 缓存极有可能与 apiserver 上真实的 pod 存储不一致，应当去排查 informer 是否存在性能或一致性问题。如果没有 Kelemetry，调试这个问题就需要去查看来自多个 apiserver 实例的、属于各个 pod 的审计日志。

### 2. 调试不一致的 minReadySeconds

有用户抱怨 deployment 滚动非常慢，从 14:00 到 18:00 花了几个小时。不用 Kelemetry 的话，我们可以用 kubectl 查这个对象，`minReadySeconds` 字段是 `10`，所以这么长的滚动时间是不符合预期的。kube-controller-manager 的日志显示 pod 要过一个小时才变为就绪：

（原文此处配有日志截图。）

进一步查 kube-controller-manager 的日志，会发现 `minReadySeconds` 在某个时刻是 3600。

改用 Kelemetry 调试，我们可以直接用 deployment 名查 trace，发现是 `federation` 组件把 `minReadySeconds` 调大了。

这个值后续又被 deployment 控制器恢复成了 10：

（原文此处配有 trace 截图。）

因此我们可以得出结论：问题是由用户在滚动期间临时注入的一个很大的 minReadySeconds 引起的。对象 diff 能帮助我们轻松定位这类由意外的中间状态引发的问题。

## 试用 Kelemetry

Kelemetry 已在 [GitHub](https://github.com/kubewharf/kelemetry) 上开源。按照[快速开始指南](https://github.com/kubewharf/kelemetry/blob/main/docs/QUICK_START.md)看看 Kelemetry 如何与你的组件交互；如果你不想搭建集群，也可以查看由 GitHub CI 流水线渲染出的[在线预览](https://kubewharf.io/kelemetry/)。

Github：[github.com/kubewharf/kelemetry](http://github.com/kubewharf/kelemetry)

快速开始：<https://github.com/kubewharf/kelemetry/blob/main/docs/QUICK_START.md>

---

## 总结

- **建模是全部难点**：把「trace = 一次请求」改成「trace = 一个对象在半小时内的经历」，才让异步声明式的 K8s 有了可追踪的因果链；span 树表达对象层级，时间轴表达事件顺序。
- **两路信号 + 一个映射**：审计日志给出「谁在什么时候改了什么」，事件给出「控制器说了什么好话」，`resourceVersion` 是把两者对齐的钥匙，分布式 KV 则保证同一对象只对应一条 trace。
- **工程上的三次妥协**：30 分钟切片规避存储限制、读时合并消除认知负担、查询前插入转换层解决「span 完成后不能改」的协议约束。三者互相依赖，缺一不可。
- **适用边界**：Kelemetry 依赖 apiserver 审计日志，所以审计策略与保留策略必须先配好；纯事件流的信息量不足以还原完整故事。
- **排障价值**：两个案例都指向同一件事——Kelemetry 能把「跨 apiserver 实例、跨控制器、跨小时窗口」的碎片拼成一次因果推断，这是日志与指标做不到的。

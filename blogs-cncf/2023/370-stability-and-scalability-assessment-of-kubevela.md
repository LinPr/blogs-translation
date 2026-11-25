# KubeVela 的稳定性与可扩展性评估

> 原文标题：Stability and scalability assessment of KubeVela
> 原文链接：https://www.cncf.io/blog/2023/04/12/stability-and-scalability-assessment-of-kubevela/
> 发布日期：2023-04-12
> 原文作者：Da Yin（阿里云基础设施工程师、KubeVela maintainer）

---

## 核心要点

- v1.8 的压测基准：3,000 个应用约需 0.5 核 / 1 GiB，6,000 个需 1 核 / 2 GiB，12,000 个需 2 核 / 4 GiB，40 万个需 5 个 (8 核 / 32 GiB) 的 shard。
- v1.8 相对 v1.7.5 的单 shard 表现：发布完成后平均调和耗时 55 ms → 16 ms，CPU 0.13 → 0.08 核，内存 676 MiB → 320 MiB。
- 六项优化分别贡献：StateKeep 并行化 +30%、AppKey 索引把单次 List 从 40 ms 降到 25 μs、过滤空更新省 20%、去掉多余 revision 更新省 27%、GC 去重省 23%、直连 cluster-gateway 降 40% 延迟。
- informer 缓存改造后，3k 应用 / 9k revision 的**在用内存降约 50%**，RSS 总量降约 25%（1.02 GiB → 739 MiB）。
- 3 个 shard 各 3k 应用时每 shard 约 412 MiB / 0.1 核，与单 shard 处理 3k 应用的 320 MiB / 0.08 核处于同一量级——水平扩容基本不带来额外开销。
- 40 万应用的极限实验中瓶颈已从 KubeVela 转移到 Kubernetes 自身（hub 的 etcd 与 kube-apiserver 占用超过 90 GiB）。

## 导读

这篇文章回答生产用户问得最多的一个问题：KubeVela 到底能扛多少应用？作者是 KubeVela maintainer，他没有停在「能扛」这个结论上，而是把 2021 年以来四轮压测的方法、每一版的具体优化、以及优化前后的对照数据全部摊开。文中真正有价值的部分是**瓶颈的迁移路径**：先卡在 apiserver 限流，再卡在 List 操作的标签匹配，再卡在 cluster-gateway 的负载不均，最后卡在 Kubernetes 自身。如果你要把一个应用交付控制面推到上千应用，文中的基准表和「哪些配置项可以关掉」比结论更有用。

---

## 背景

随着 v1.8 发布，基于 OAM 的应用交付项目 KubeVela 已经持续演进三年多。它现在被各类组织采纳，并在银行、制造、电商、游戏等多个领域的生产环境中部署。在单个 KubeVela 控制面上跑着数千个应用并不罕见，无论使用的是自定义 definition 还是纳管多集群。

**生产用户经常问的一个关键问题是：KubeVela 能承载多少个应用？** 为了回答这个问题，KubeVela 做了一系列压测实验、制定了性能调优策略，并把这份指南总结给关心 KubeVela 稳定性与可扩展性的人。

## TL'DR

如果你只想要一个基准，可以直接参考下面这张表。

| 应用数量 | CPU / 内存 |
| --- | --- |
| 3,000 | 0.5 核 / 1 GiB |
| 6,000 | 1 核 / 2 GiB |
| 12,000 | 2 核 / 4 GiB |
| 400,000 | (8 核 / 32 GiB) × 5 |

尽管上述数据会因应用规模、组件类型、集群部署方式等因素而不同，这个基准适用于大多数常见场景。

如果你想知道 KubeVela 是如何做到这一点的、我们又是如何针对大规模应用交付与管理做测试的，请继续往下读。

## KubeVela 压测的历史

*KubeVela 历次压测的时间线。*

KubeVela 历史上做过多次压测，如上图所示：

1. **2021 年 8 月，针对 v1.0 的简单应用压测。** 这次压测验证了节点数量不影响 KubeVela 的性能。测试在单集群、上千个空心节点（hollow node）、12k 个应用上进行。结果表明 Kubernetes apiserver 的限流是 KubeVela 核心控制器的主要瓶颈之一。这次[压测数据](https://kubevela.io/blog/2021/08/30/kubevela-performance-test)至今仍被当作标准基准。它没有覆盖 v1.1 才发布的多集群与 workflow 场景。
2. **2022 年 2 月，针对 v1.2 的 workflow 型应用压测。** 这次压测主要关注在特定场景下如何精细调优 application controller 的性能，比如不需要 ApplicationRevision 的场景。我们开发了几个可选的优化开关，并证明裁剪部分特性可以把性能提升 250% 以上。
3. **2022 年 8 月，针对 v1.6 的 workflow 引擎压测。** 这次压测发生在 KubeVela 把 CUE 引擎从 v0.2 升级到 v0.4 的时候。主要发现是对 CUE value 的一些不必要的初始化会带来额外的 CPU 开销。修复之后 CPU 用量下降了 75%。
4. **2023 年 2 月，针对 KubeVela v1.8 的压测，也就是下面要详细介绍的这次。** 这次压测覆盖**多种场景**，包括简单应用、大型应用、多 shard、多集群、持续更新等，并应用了若干针对通用场景的优化方法。

## 前期工作

### KubeVela Application 的基本流程

*KubeVela Application 的基本流程。*

KubeVela Application 通常是 KubeVela 生态中使用频率最高的对象。它由 **vela-core** 中的 application controller 处理，在多集群交付时还会用到 **cluster-gateway**。

上图展示了 KubeVela Application 的主要处理过程，正常流程是：

1. 用户通过 VelaCLI、kubectl、REST API、VelaUX 等方式，向控制面上的 Kubernetes apiserver 发送创建/更新/删除应用的请求。
2. 请求被送到 mutating webhook 与 validating webhook，做校验和字段自动填充。
3. Application 对象存入 etcd。**vela-core** 的 informer 收到该应用的 create/update/delete 事件，把它推入队列。
4. **vela-core** 的 application controller 观察到事件，开始 reconcile（调和）。
5. 对于新应用，application controller 为它 patch finalizer。
6. 控制器计算应用的当前 revision，并在集群中创建/更新它。
7. 控制器执行 workflow、运行状态保持（state-keep）与垃圾回收（GC），这些都以 workflow 状态为条件。最后更新应用状态。

{{< figure src="/images/posts/cncf/370-stability-and-scalability-assessment-of-kubevela/01-app-flow.svg"
    caption="Application 请求的处理路径：webhook 校验与填充之后落盘 etcd，再由 vela-core 的 informer 入队、controller 开始 reconcile。这四段中任何一段变慢，都会被应用侧观察为「创建/更新慢」。" >}}

应用 workflow 执行的主体通常就是派发资源。要分析性能瓶颈并找出应对办法，有必要对整条处理链路有一个整体认识。

### 搭建高性能、健壮的 KubeVela 并配套可观测性

除了安装 KubeVela 之外，还有一些步骤建议用于搭建高性能、健壮的 KubeVela 控制面。注意这些步骤对正常使用 KubeVela 并非必需，它们主要面向大规模场景，比如承载 2k+ 应用。

1. **启用可观测性 addon**。为了对 KubeVela 控制面获得全面的可见性，强烈建议安装可观测性 addon，包括 kube-state-metrics、prometheus-server 和 grafana。
2. 如果你已经有这些基础设施（不是由 KubeVela addon 构建的），可以把 [Grafana Dashboard](https://grafana.com/grafana/dashboards/18200) 导入你的 Grafana，就能得到 KubeVela 系统大盘。
3. 启用这些 addon 需要额外的一部分计算资源，比如 CPU 和内存。
4. **移除 webhook**。KubeVela 的 webhook 目前会显著增加应用变更请求的延迟。运行 `kubectl delete mutatingwebhookconfiguration kubevela-vela-core-admission` 和 `kubectl delete validatingwebhookconfiguration kubevela-vela-core-admission`（如果你已经安装了 KubeVela）；否则，在安装参数里加上 `–set admissionWebhooks.enabled=false`。这一步的副作用包括：
   1. 非法的应用在创建或更新时不再被拒绝，而是会在应用状态里报错。
   2. 自动鉴权会失效。替代方案是在 apply 应用时手动为它设置 identity annotation。
   3. 自动分片调度会失效。替代方案是在 apply 应用时手动指定 shard ID。
5. **[可选] 启用 KubeVela 的多 shard**。以 `–set sharding.enabled=true` 安装并启用 vela-core-shard-manager addon，即可运行多个 shard（v1.8.0 引入）。有了 sharding，你就能对控制面做水平扩容，而不会影响任何已有应用。
   1. 如果你在第 2 步移除了 webhook，需要手动把应用的标签 `controller.core.oam.dev/shard-id` 设为对应的 shard id（默认可以设为 `master` 或 `shard-0`）。如果没有移除 webhook，应用会被均匀调度。
   2. vela-core-shard-manager 会从 master shard 复制配置，使用相同的镜像、args 等。如果你想用不同的，可以手动修改 args。
   3. 如果你没有海量应用（10k+），也不需要把不同应用隔离开（比如按租户分组），那你不一定需要这一步就能获得高性能。
6. **[推荐] 尽可能让控制面与纳管集群之间走内网连接**。这条是推荐但并非总能做到。如果你的纳管集群与 KubeVela 控制面处在不同网络区域（比如不同地域、不同云厂商），就无法做到。内网带宽通常远高于公网带宽，延迟也低得多。因此使用内网连接能帮你获得更高的跨集群请求吞吐和更快的响应。

*KubeVela 控制器 sharding 的架构。*

{{< figure src="/images/posts/cncf/370-stability-and-scalability-assessment-of-kubevela/03-sharding.svg"
    caption="controller sharding：对象在 hub apiserver 里只有一份，但每个 shard 只 ListWatch 带自己 shard-id 标签的 Application，因此缓存和队列被一起切分；shard-manager 负责复制 master 配置并把新应用摊到各 shard。" >}}

### 如何做压测

*用 KubeVela 做压测所需的工具。*

在你的 Kubernetes 集群上搭好 KubeVela 控制面之后，就可以试着压测，看当前配置是否满足业务需要。视使用场景不同，可以从下面几步开始。

1. **[可选] 用 kubemark 模拟 Kubernetes 节点**。KubeVela 对 Kubernetes 集群的节点数量不敏感，但如果你想亲自验证这一点，可以用 [kubemark](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-scalability/kubemark-guide.md) 模拟 Kubernetes 节点——它允许你在不真正运行 Pod 的前提下「持有」大量 Pod。KubeVela 在单集群 1k 个*空心节点*上做过压测，验证了这个数量不影响 KubeVela 的运行。更多实验细节见[报告](https://kubevela.net/blog/2021/08/30/kubevela-performance-test)。
2. **[可选] 用 k3d/KinD 模拟纳管集群**。除非你要接入上千个 Kubernetes 集群，否则 KubeVela 对加入控制面的集群数量同样不敏感。用 k3d 或 KinD 搭出模拟的纳管集群并接入 KubeVela 控制面，就可以测试集群选择（cluster selection）的性能。但网络带宽与延迟必须足够，否则会触发限流。在配置得当的情况下，KubeVela 已在 200 个集群、分属 40 个地域的规模上成功做过压测。
3. **用脚本交付大量应用**。这里有一份使用官方脚本部署压测应用的简单[指南](https://github.com/kubevela/kubevela/tree/master/hack/load-test#use-of-application-bulk-deploy-scripts)。这些脚本会在多个并行线程中自动部署一批应用，包含若干需要设置的环境变量，包括要读取的应用模板、应用版本、应用的 shard id 与 cluster id 等。你可以为压测创建自己的应用模板，再用脚本做实验。KubeVela 正是用这个脚本测试各种示例应用并统计压测数据的。

## v1.8 中的性能优化

在 KubeVela v1.8 中，我们加入了几项提升 application controller 性能的优化方法。它们是与这轮评估一起完成的。

### StateKeep 并行化

在 KubeVela v1.8 之前，应用调和过程中的 state-keep 阶段是逐个对应用背后的资源做状态保持的。我们给这个过程加了并行化，最大并发为 5。这让 state-keep 的性能提升约 30% 以上，具体取决于每个应用需要保持的资源数量。

*优化前后 state-keep 的耗时。*

参考：<https://github.com/kubevela/kubevela/pull/5504>

### 为 List 操作建立 AppKey 索引

在 50k+ 应用下对 application controller 做 pprof 监控时，我们发现很大一部分 CPU 时间花在列举 ApplicationRevision 和 ResourceTracker 上。

*KubeVela 核心控制器的 CPU 火焰图。*

原因在于，当我们要为某个应用查找这些资源时，用的是 label selector 来挑出匹配对象。但在 controller-runtime 的 informer 之下，这是通过逐个对象匹配标签完成的。我们给缓存加了一个额外索引来做优化，大幅降低了列举 ApplicationRevision 和 ResourceTracker 的耗时。单次 list 操作从 40 ms 降到 25 μs，而这正是优化前 state-keep 的瓶颈之一。

*优化前后的调和指标。*

参考：<https://github.com/kubevela/kubevela/pull/5572>

> 💡 **译注**：为什么加一个索引能有 1600 倍的差距？label selector 在 apiserver 之外没有索引可用，controller-runtime 的 cache 只能退化成「遍历缓存里所有对象、逐个比对 labels」——复杂度是 O(全部对象数)。而 `List` 在 state-keep 的每次调和里都要调用，应用越多、revision 越多，单次调和就越慢，于是形成「应用数 × revision 数」的二次放大。加索引相当于把全表扫描换成哈希查找，所以收益不是线性的，而是把整条调和服务从「随规模恶化」变成「与规模基本无关」。

### 过滤不必要的更新

当一个应用进入稳定状态（发布完成，没有正在进行的更新或删除）后，每次调和做的主要工作是探测底层资源、发现非预期的漂移。通常配置漂移不会一直发生，所以我们不需要对底层资源发空的 patch 请求。我们观察到这能把调和时间减少 20%。

*application controller 及其各阶段的调和耗时。*

除此之外，我们发现 application controller 每次调和都会发 ApplicationRevision 的更新请求。但 workflow 一旦成功执行完，ApplicationRevision 就不会再变化了。所以这些更新请求是不必要的，去掉它在压测中带来了 27% 的性能提升。

*优化前（19:50 之前）与优化后 application controller 的调和耗时。*

还有一个类似的问题：自 v1.6 起 workflow 升级之后，状态被压缩了，但垃圾回收的执行没有去重。于是通过去掉重复的 GC 过程，我们对应用进入稳定状态后 application controller 的运行又做了 23% 的性能优化。

参考：

1. <https://github.com/kubevela/kubevela/pull/5598/files>
2. <https://github.com/kubevela/kubevela/pull/5600>

### 直连 Cluster Gateway

在考察那些把资源交付到纳管集群的应用时，我们会发现 cluster gateway 成了另一个潜在瓶颈。

默认情况下，多集群请求沿着 vela-core -> kubernetes apiserver（hub）-> cluster-gateway -> kubernetes apiserver（managed）这条链路走。这是借助 Kubernetes 的聚合 API（aggregated API）机制实现的，而我们可以通过让 application controller 直接与 cluster-gateway 通信来做优化。

*KubeVela 多集群连接的架构。*

{{< figure src="/images/posts/cncf/370-stability-and-scalability-assessment-of-kubevela/02-multicluster-path.svg"
    caption="多集群请求路径的前后对比：默认要经 hub apiserver 的聚合 API 中转四跳，v1.8 让 controller 直连 cluster-gateway，既少一跳也把 hub apiserver 从关键路径上摘掉。" >}}

这不仅减轻了 Kubernetes apiserver 的负担，也减少了多集群请求的网络跳数。用这个方法我们获得了 40% 的延迟下降。

*application controller 单次多集群请求的延迟从 11 ms 降到 6 ms。*

参考：<https://github.com/kubevela/kubevela/pull/5595>

### 收缩 Informer 缓存

默认的 controller-runtime informer 会缓存控制器用到的所有结构化对象。对 KubeVela 来说，这些是 Application、ApplicationRevision、ResourceTracker 和 ConfigMap。

借助 controller sharding，KubeVela 能把 Application、ApplicationRevision、ResourceTracker 的缓存切分到不同 shard。但即便如此，随着应用不断更新，累积的 ApplicationRevision 仍会通过 informer 缓存吃掉大量内存——尽管它们并不常被使用，内部还有大量重复数据。

因此，为了优化 informer 缓存的大小，我们采取了几种做法。

1. 在 informer 中存储 Application、ApplicationRevision、ResourceTracker 时，丢弃 `managedFields` 和 `kubectl.kubernetes.io/last-applied-configuration`。这些字段可能非常大，尤其是复杂应用。它们对 Kubernetes apiserver 和 CLI 工具有用，但在控制器里用不上。所以在控制器中，我们在存入缓存之前就把它们丢掉。
2. 通过共享 ComponentDefinition、TraitDefinition、WorkflowStepDefinition 的存储来降低 ApplicationRevision 的内存占用。大多数应用只用到系统里少数几个常见 definition，比如 webservice 或 scaler。这些 definition 被分别存放在大量 ApplicationRevision 里，占了很大空间。于是在 application controller 中，我们建立了一个旁路的公共缓存，让这些 ApplicationRevision 指向公共缓存中存放的 definition，从而降低内存占用。
3. 关闭 ConfigMap 的 informer 缓存。ConfigMap 的缓存来源于 Workflow Context。应用 workflow 把运行上下文存在 ConfigMap 里，但 ConfigMap 的缓存不仅包含 workflow 用到的 ConfigMap，还会带上其他没被用到的 ConfigMap，这可能占用很大空间。

*优化前后的内存占用。*

*KubeVela 的 informer 缓存架构。*

在压测中我们发现，这些方法合起来对内存占用带来了关键改善，尤其是对持续更新的场景。此前的压测没有关注持续更新，但那样就会忽略真实使用中 application controller 缓存内存的增长。

Go 程序的内存并不是一个简单数字。上面的内存统计是操作系统报告的 RSS 大小，Go 程序的真实内存使用比它更小。Go 不再使用的内存并不总是立刻归还给操作系统，而且内存碎片也会阻止它把所有空闲内存都还回去。所以这里我们也对比了 Go 报告的 ALLOC 内存和 SYS 内存。ALLOC 内存可以看作真正在用（in use）的内存大小，SYS 内存表示 Go 从操作系统那里获得了多少内存。

在 3k 应用、9k ApplicationRevision 的情况下，优化前我们得到 1.02G RSS、897M SYS 和 401M ALLOC。优化后是 739M RSS、707M SYS 和 203M ALLOC。可以看到在用内存大幅下降了约 50%。**总内存占用也下降了约 25%。**

> 💡 **译注**：为什么优化团队要同时盯 RSS / SYS / ALLOC 三个数？因为 Go 的 GC 是「惰性归还」——对象释放后内存仍留在 heap 里，只有后台 scavenger 才慢慢还给 OS，所以 RSS 长期高于真实需求，看 RSS 容易误判「内存没降」。ALLOC 反映活对象大小，是优化是否真正生效的证据；SYS 反映 Go 向 OS 申请过多少，决定会不会触发 OOM。压测里优化后 ALLOC 减半而 RSS 只降四分之一，正是这个时滞造成的，也提醒调低 memory limit 要留出这段缓冲。

参考：<https://github.com/kubevela/kubevela/pull/5683>

## 不同场景下的性能结果

### 多 Shard

#### 环境

KubeVela v1.8.0 支持 [controller sharding](https://kubevela.net/docs/platform-engineers/system-operation/controller-sharding)，可对 KubeVela 控制面做水平扩容。它是借助 ListWatch 请求上的 label selector 实现的——controller-runtime 正是把它用作 KubeVela application controller 的后端。这不仅限制了每个 shard 需要处理的应用数量，也通过切分减小了内存缓存的大小。

**为了验证 KubeVela 控制器的多 shard 确实能按预期工作**，我们对比了三种情况下的性能：

1. 单 shard，0.5 核 1 GiB 内存。
2. 三个 shard，每个 0.5 核 1 GiB 内存。
3. 使用 KubeVela v1.7.5 的单 shard，0.5 核 1 GiB 内存。

单 shard 情况我们测了 3,000 个小应用（KubeVela 核心控制器的默认配置），三个 shard 的情况测了 9,000 个小应用（每个 shard 与单 shard 情况一样承载 3,000 个）。

#### 分析

实验表明 controller sharding 可以水平扩展应用容量。

三个 shard 中每个 shard 使用的资源与单 shard 情况相当接近。

可以看到，使用三个 shard 时，每个 shard 都能处理 3k 应用且互不干扰。所有应用发布完成后，每个 shard 的 RSS 内存升到 412 MiB，CPU 使用 0.1 核（平均调和延迟 15 ms）。此时系统共有 9k 个应用。

与单 shard 相比，sharding 模式下的内存与 CPU 使用基本处于同一水平。单 shard 跑 3k 应用在全部发布后约用 0.08 核，内存 320 MiB。sharding 与不 sharding 之间的调和耗时也没有明显差异（发布期间约 40~50 ms，发布后 10~15 ms）。

v1.8.0 的性能显著优于 v1.7.5。

把优化后的单 shard 与未优化的单 shard（v1.7.5）相比，可以看到平均调和耗时明显下降，尤其是发布之后的耗时（从 55 ms 到 16 ms）。发布后的 CPU 使用从 0.13 核降到 0.08 核，内存从 676 MiB 降到 320 MiB。

#### 结论

总的来说，通过这个实验我们得到以下结论：

1. **相比 v1.7.5，v1.8.0 的性能有大幅优化。**
2. **部署多个 shard 能水平提升系统的应用容量，且不会引入太多额外开销。**

### 持续更新的大型应用

#### 环境

此前的压测主要关注应用的交付，而在生产环境中，我们看到用户会不断升级应用，累积出几十个 revision。持续更新是否会影响控制面的稳定性是存疑的，所以我们设计了这个实验：部署应用，然后做一些更新。

我们发现，对 v1.7.5 而言，优化之前对应用的持续更新会导致 KubeVela 控制器内存增长。这会让控制器更快到达内存上限。比如部署 3k 应用只用了约 700 MiB，但对所有应用做一次更新就会升到 900 MiB；对所有应用做第二次更新就会让控制器 OOM 崩溃。v1.6 之前的版本更糟——那时默认的 application revision 上限很高，系统里默认会保留大量 revision。

有多种方式可以解决。一种是把 revision 上限设得更低。自 v1.7.0 起，这个数字被设为 2，意味着每个应用最多保留 2 个历史 revision。KubeVela 在 v1.8.0 中实现的另一种方式是降低内存消耗，尤其是持续更新期间的内存增长。如上面几章所述，部署 3k 轻量应用的内存占用已被大幅降低。

我们测试了优化后控制器的性能，以证明 0.5 核 1 GiB 的 KubeVela 控制器能够承载 3k 个大型应用（每个带 3 个 deployment、3 个 secret 和 4 个 configmap）并做持续更新。

在这个实验中，我们在 17:11 部署了 3k 应用，约一小时后完成全部发布（如果提高压测客户端的部署速率还可以更快）。然后在 19:05、20:05、20:55、22:00、23:27 对所有应用做了更新。注意每个应用的默认历史 revision 数量是 2，**所以前两次更新会生成新的 application revision，而后面三次更新会创建新 revision 并回收过期的 revision。**

#### 分析

应用的更新比创建更慢。

应用的更新比部署花了更多时间，因为应用还要处理过期资源的垃圾回收。因此我们观察到控制器队列有所增长，但不会持续太久。应用的平均 workflow 完成时间仍保持在 1 分钟以内。

更新时 CPU 使用很高并成为瓶颈；内存只在最初两次更新时增长（受 ApplicationRevision 上限约束）。

当我们观察 KubeVela 控制器的资源使用时，注意到在更新期间 CPU 使用达到了 0.5 核，这成了控制器变慢的主要原因之一。记住我们只对资源的部署和 state-keep 有并行执行，目前还不支持并行垃圾回收（这是我们希望在未来加上的）。控制器的内存使用在首次发布后到 470 MiB，前两次更新后升到 580 MiB 和 654 MiB。**之后的内存使用维持在 690 MiB 左右（在内存上限的 70% 以下），没有再持续增长**。

Go 的内存分配机制不会立刻把未使用的内存还给操作系统，也不是所有未使用内存总能归还。所以真实使用的内存（已分配内存）往往远低于常驻集大小。当 KubeVela 控制器工作负载高、队列有积压时，内存使用可能一度冲高，但不会持续。

有人可能会问，这种应用的模板真的足够大吗？确实，我们见过用户在一个应用里派发 50+ 个 Kubernetes 资源，那至少是这里测试的应用的 5 倍大。但平均而言，巨型应用只占整个系统的一小部分，而且这里的测试把所有应用都设成同样大小。另外，如果把本实验与上一节（多 shard 一节中的单 shard 情况）相比——那里我们对 3k 个小应用（3 个资源）使用了相同的控制器配置——**可以发现本实验的应用大了 3 倍以上，而控制器的性能只是略慢一点。**

#### 结论

总之，从这个实验中我们知道以下几点：

1. 在标准控制器配置下，KubeVela 控制器能够承载 3k 个大型应用并对它们做持续更新。
2. 应用的更新比创建更慢，消耗更多计算资源。
3. 与小应用相比，大型应用并不会显著影响 KubeVela 控制器的性能。

### 多集群

#### 环境

上述压测以及 KubeVela 历史上做过的压测，都用单集群架构来部署和管理应用。随着越来越多用户开始跨集群管理应用，我们想知道 KubeVela 在多集群场景下表现如何，于是设计了这个实验。

在这个实验里我们同样使用 KubeVela 控制器的默认配置，0.5 核 1 GiB，并使用 v1.8.0 中 cluster-gateway 的默认配置（0.5 核 200 MiB）。我们还使用了小应用模板（1 个 deployment、1 个 configmap 和 1 个 secret），只是这些资源被部署到远端集群。我们做这个实验是为了测试跨地域的性能：KubeVela 控制面部署在日本东京，而纳管集群部署在中国杭州。

我们也对比了 v1.8.0 与 v1.7.5 的性能。v1.7.5 中 cluster-gateway 的默认配置是 0.1 核 200 MiB，为了公平比较，我们把它提升到 v1.8.0 给出的资源。

#### 分析

v1.7.5 和 v1.8.0 都能承载 3k 多集群应用，但 v1.8.0 表现更好。

v1.8.0 的控制器发出的请求更少、速度更快。

我们看到两个版本都能处理 3k 应用并管理远端集群中的资源，**但 KubeVela v1.8.0 的性能优于 v1.7.5，这归功于上文提到的优化**。我们看到 v1.7.5 的控制器队列一直处于高位，这是由过长的调和耗时造成的，可能会让控制器对应用变更的响应变慢。除了针对 cluster-gateway 的优化之外，其他所有对单集群场景有效的优化技巧同样适用于多集群场景。

多集群请求比单集群请求慢得多，主要原因是控制面与纳管集群之间的延迟。

与单集群场景的 3k 小应用相比，在远端集群部署资源会大幅增加 KubeVela 控制器的耗时。从大盘可以看到，控制器内的请求延迟平均约 77 ms（单集群场景为 20 ms），而 cluster-gateway 的平均延迟是 72 ms，相对于跨集群延迟来说只是很小的额外开销。

CPU 与内存使用没有发现差异。

尽管延迟大于单集群场景，但看 KubeVela 控制器的计算资源使用，会发现 CPU 与内存并没有太大差别。

#### 结论

总体上，从这个实验中我们知道以下几点：

1. 在多集群场景下，v1.8.0 的 KubeVela 性能同样优于 v1.7.5。
2. 多集群场景下 KubeVela 控制器的内存消耗接近单集群场景。
3. KubeVela v1.8.0 在默认配置下能承载 3k 应用，且适用于各种情况，包括单集群、大型应用、多集群部署、持续更新。
4. 如果纳管集群到控制面的延迟很高，KubeVela 控制器的性能会更差。优化方式：
   1. 通过增加 CPU、concurrent-reconciles、QPS/Burst 来提升 KubeVela 控制器的并行度。
   2. 降低跨集群延迟（检查网络带宽，确认没有限流）。

### 大规模

#### 环境

在测过多集群与多 shard 之后，我们现在知道 KubeVela 有能力跨集群处理大量应用。我们设计了一个大规模压测，来验证在配置得当的情况下，单个 KubeVela 控制面能满足管理超大规模集群舰队（fleet）的需要。

我们在 64 核 256 GiB 的虚拟机（阿里云 ECS）上通过 k3d 模拟了 **200 个纳管集群**。控制面使用一个大型 ACK 集群（阿里云上的 Kubernetes），共 8 个节点（3 个 master、5 个 worker），每个 32 核 128 GiB。我们运行了 **5 个 shard 控制器，每个 8 核 32 GiB、32 concurrent-reconciles、4000 QPS 6000 Burst**。另外运行了 **5 个 cluster-gateway，每个 2 核 1 GiB**。

注意**我们让纳管集群与控制面处在同一个 VPC 内、使用内网连接**。这会降低控制面与纳管集群之间的延迟，并提高网络吞吐的上限。

我们向系统部署了 40 万个小应用，它们的资源被均匀分布到 200 个集群上。

*控制面上运行的应用与控制器数量。*

#### 分析

40 万应用的交付分几个阶段进行。首先部署 20k 应用，看一切是否正常、有没有潜在瓶颈。其次再部署 180k 应用，看系统能否承载 200k 应用。最后把数量提到 400k。

多集群请求延迟上升后控制器表现变差，通过给 cluster-gateway 增加 CPU 并消除 Pod 间负载不均得到解决。

当我们部署到 200k 应用时，控制器的性能开始下降，可以看到大约在 2:00 控制器队列开始上升、平均调和耗时大幅增加。这是由 KubeVela 控制器某个 shard 重启引起的，需要进一步调查。控制器自身的重启并没有影响应用的运行，但之后我们发现 cluster-gateway 各 Pod 的负载分布不均：大量负载集中在两个 cluster-gateway Pod 上，导致它们的 CPU 使用超过 90%。这大幅降低了多集群请求的吞吐，进而导致应用调和变慢。

大约在 10:00，我们注意到了这个异常，重启 cluster-gateway Pod 并给它们更高的 CPU（4 核 1 GiB × 5），解决了暴露出的瓶颈。之后我们又加了 200k 应用，响应延迟一直很低。

发布 40 万应用后，平均调和时间升到 70 ms，但不同 shard 之间有差异。有些 shard 的多集群请求延迟很低，每请求 15 ms，另一些则高到 30 ms。原因同样是 cluster-gateway 多副本之间的负载不均。但总体而言，如果你只有一个大型 cluster-gateway，就不会遇到这个问题。

多集群请求的延迟与控制面内部的请求相近，这归功于 cluster-gateway 直连以及 hub 控制面与纳管集群之间的内网连接。

同样值得注意的是，在这个大规模实验中，纳管集群与控制面距离很近、之间流量很快。所以与上面的多集群实验不同，这里我们也能把调和时间保持在接近单集群场景的低水平。

内存与 CPU 使用的增长速度远慢于应用数量的增长。

结果 40 万应用并不是 KubeVela 控制面能承载的应用数量上限。每个控制器 shard 只用了 32 GiB 内存中不到 20% 的部分，CPU 也远未吃满。但由于 hub Kubernetes 的 etcd 里存着大量对象（Application、ResourceTracker、ApplicationRevision），hub 的 kube-apiserver 以及其他原生组件（比如 kube-controller-manager）开始消耗大量计算资源，内存超过 90 GiB。**系统的瓶颈逐渐转移到了 Kubernetes 自身。**

为了进一步验证上述假设，我们把 KubeVela 控制器的内存从每 shard 8 核 32 GiB 缩减到每 shard 8 核 16 GiB（共 5 个 shard），并使用单个 16 核 4 GiB 的 cluster-gateway 副本来消除工作负载不均。我们把应用数量增到 50 万，看到所有 shard 表现相近。所有控制器 shard 的 CPU 与内存使用都很健康，控制器 shard 的工作队列为空，state-keep 的平均调和时间约为 60 ms。cluster gateway Pod 负载很高，但能把多集群请求的平均延迟保持在低位（23 ms）。

*调整之后所有 shard 的资源使用相近。*

当应用数量从 40 万增到 50 万时，没有发现调和时间显著增加。

我们认为 40 万/50 万应用这个量级对目前几乎所有 KubeVela 用户来说都足够大了，所以在此停止实验。

#### 结论

总之，大规模实验证明 KubeVela 控制面具备在特定条件下扩容并承载极大量应用的能力。

## 结语

通过在不同场景下进行的一系列实验，KubeVela v1.8.0 展示了它的稳定性与可扩展性。相比 v1.7.5 有可观的性能提升，这给系统运维者带来了让 KubeVela 管理大规模应用平台的信心。

KubeVela 如今已经成长为一个构建应用平台的综合性方案。虽然所做压测覆盖了 KubeVela 应用中一些最常见的用例，我们也看到 KubeVela 有大量更高级的用法，比如带输入输出的复杂 workflow、金丝雀发布、GitOps 等。**取决于用户使用 KubeVela 的方式，KubeVela 系统的性能可能暴露出不同的瓶颈。** 我们把一些零散的解决方案总结如下。

*诊断系统性能瓶颈及应对方法。*

有时整个应用系统的瓶颈并不在 KubeVela 本身。比如，如果纳管集群响应慢或吞吐有限，我们可以提升 KubeVela 控制器的吞吐，但控制器本身无法降低那份延迟。**得益于 addon 带来的系统可观测性，大多数时候你都能在大盘上找到系统表现不佳的线索，并采取合适的策略做优化。**

未来，KubeVela 会持续关注整个 KubeVela 系统的底层性能，确保它始终能为应用交付提供稳定、快速的功能。

---

## 总结

- **容量是可以按应用数线性估算的。** 3k → 0.5 核/1 GiB、12k → 2 核/4 GiB、40 万 → 5×8 核/32 GiB，控制面资源几乎随应用数线性增长，而 sharding 是唯一能把这条直线摊平的手段。
- **优化带来的不是「更快」，而是「不再随规模恶化」。** AppKey 索引把 List 从 40 ms 降到 25 μs、过滤空更新与 GC 去重各贡献 20%~27%，这些改动的共同点是消除每次调和里与规模相关的固定开销。
- **内存要按 ALLOC 看，不要按 RSS 看。** Go 的惰性归还让 RSS 长期高于真实需求；informer 缓存改造让在用内存降 50%、RSS 只降 25%，这正是调低 memory limit 时必须留出的缓冲。
- **持续更新比首次部署更值得压测。** v1.7.5 上 3k 应用两次全量更新就会 OOM，而 v1.8 把 revision 上限收到 2、共享 definition 存储后能稳定在 690 MiB；生产里真正的故障往往发生在「第 N 次发布」而不是第一天。
- **瓶颈会迁移，压测要跟着迁移。** 依次卡在 apiserver 限流、label 匹配、cluster-gateway 负载不均，最后是 etcd 与 kube-apiserver 自身——到 40 万应用时，KubeVela 已经不再是短板。
- **默认配置下先关 webhook、开可观测性。** 这两步一个直接削掉变更请求的延迟，一个让你在出问题时能在 Grafana 大盘上看到原因，成本远低于事后调参。

一句话概括：KubeVela v1.8 的容量结论不是一个数字，而是一条「先调控制器、再调 gateway、最后调 Kubernetes」的瓶颈迁移路径。

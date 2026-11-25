# 一个多出来的 Kubernetes label selector 如何让 Grafana Cloud Logs 挂了 25 分钟，以及我们怎么修好的

> 原文标题：How adding Kubernetes label selectors caused an outage in Grafana Cloud Logs — and how we resolved it
> 原文链接：https://grafana.com/blog/how-adding-kubernetes-label-selectors-caused-an-outage-in-grafana-cloud-logs-and-how-we-resolved-it/
> 发布日期：2022-09-01

---

## 核心要点

- 一次把 ring 从独立 KV 存储迁到内置 memberlist 的迁移，在配置代码里**多加了一个 Kubernetes label selector**，导致 distributor 的 Service 只解析得到带新 label 的 pod。
- 后果是 **100% 的写流量被压到 140 个 distributor 中的 16 个（约 10%）**，新 pod 因 CPU/内存限制被 OOM kill、readiness 通不过，rollout 卡死，写入路径中断约 **25 分钟**。
- 止血手段不是定位问题后才有的：**先横向扩容** distributor，让新 label 的 pod 变多、负载摊开，rollout 才能继续，随后回滚该迁移步骤。
- 定位靠的是可观测性本身：`kube_deployment_status_replicas_updated` 显示 16/140，`loki_request_duration_seconds_count` 显示只有 16 个副本在收写请求，而请求速率与活跃 stream 数在故障前都没变——问题在**路由**而不是流量。
- 根因是 jsonnet 里 `serviceFor()` 这个「无脑把 deployment 的所有 label 复制成 service selector」的工具函数；修复方式是传入 `service_ignored_labels` 忽略 `gossip_member_label`（Loki PR #6626）。
- 其他环境没炸纯属运气：它们对 distributor 额外做了内存上限的纵向扩容，给新 pod 留出了「撑到 serve 起来」的时间窗。

## 导读

这是 Grafana 工程师写的一篇事故复盘：一次看起来只是配置迁移的改动，如何通过 Kubernetes Service 的 selector 语义，把负载均衡悄悄变成了单点压测。文章把三件事讲得很清楚——selector 生效的机制（Service 只把 label 匹配的 pod 放进 Endpoints）、为什么 rollout 会因此自我锁死（新 pod 一 OOM 就过不了 readiness，Kubernetes 就不敢继续滚动）、以及为什么 dev/staging 环境没复现（不是没异常，而是异常被当成噪声，且扩容策略给了缓冲）。读完你能拿走的除了一个 PR 号，还有一套「先看流量分配、再看流量大小」的排障顺序。

---

你好，我是 Callum，在 Grafana Loki 团队工作，也包括托管的 Grafana Cloud Logs。[Grafana Loki](https://grafana.com/oss/loki/) 是一个分布式多租户的日志存储系统——采集、查询，以及所有这类有趣的事情。Grafana Cloud Logs 也由它驱动。

这篇博客要讲的事故，发生在我们迁移某个 Grafana Cloud Logs 集群的某一步中：我们正把这个集群从「单独部署的 key-value 存储来存放 ring」迁到使用内置的 memberlist，目标就是干掉这个 KV 存储形态的单点故障。

在编写与迁移相关的配置代码时，我们不小心多加了一个 Kubernetes label selector，导致那些没有这个 label 的 pod 在服务发现时被解析错了。结果就是巨量负载被导向了少数几个带该 label 的 pod，把我们在某个 Grafana Loki 环境里的写入路径打挂了大约 25 分钟。

这篇文章说明发生了什么、我们如何响应，以及我们正在做什么来确保它不再发生。

## 背景

要理解这次故障是怎么来的，你需要一点背景知识。

我们部署的 Grafana Loki 采用微服务架构，这样可以针对客户用量与可用资源，对各个组件做细粒度调优。

关于 [Loki 的微服务架构](https://grafana.com/docs/loki/next/fundamentals/architecture/components/)你可以读到更多，这里相关的组件如下：

- **Distributor：** 用于校验限流、labels 数据的正确性等，并为复制目的把收到的写数据复制多份。
- **Ingester：** 这是 distributor 写入的目标组件。distributor 会根据配置的复制因子，以及传入日志流 labels 的哈希值，挑选若干个 ingester 并把数据写进去。ingester 会先把数据在内存中保留一段时间以便更快查询，最终再以文件形式写入 blob 存储。
- **Ring：** [ring](https://grafana.com/docs/loki/next/fundamentals/architecture/rings/) 是一个分布式哈希表，Grafana Loki 内部多个组件用它来了解某个组件有哪些副本存在、以及该把请求发给谁——比如 distributor 决定把数据写到哪些 ingester。
- **Gateway：** 一个类似 API 网关的组件，同时负责鉴权，并与 Kubernetes API 通信来发现 distributor。

### 关于 Kubernetes label selector

简短版解释：Kubernetes 允许给各类对象（pod、service 等）附加元数据，以便通过它的 API 组织和识别这些对象。

对 Kubernetes service 而言，你可以让 Kubernetes 只选择带有某个特定 label 的 pod，这就叫**selector（选择器）**。你可以创建一个“applicationX”的 deployment 并给它加上 label，然后让一个 service 去检查这个 label，从而确认它只找到了该 deployment 中带正确 label 的 pod。你也可以把 selector 和 `kubectl` 命令结合使用，对特定 pod 执行临时命令。

在我们的场景里，我们用 label 和 selector 来定位所有运行 memberlist 的 pod（label 为 `gossip_ring_member: 'true'`），并创建一个 Kubernetes service `gossip_ring`，所有 pod 都通过 `join_members` 借助它加入 memberlist 集群，见[这里](https://github.com/grafana/loki/blob/release-2.6.x/production/ksonnet/loki/memberlist.libsonnet#L98-L100)。

关于 Kubernetes label selector 的更多细节，见 Kubernetes [文档](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/)。

### 我们的 Kubernetes 配置管理

在 Grafana Labs，我们用 [jsonnet](https://jsonnet.org/) 和 [Grafana Tanka](https://grafana.com/oss/tanka/) 来做配置并把服务部署到 Kubernetes。公司历史上不同时期产生了一批[库](https://github.com/grafana/jsonnet-libs)，你可以想象，要保证这些库的用法一致、功能齐备是很难的，尤其是跨团队的时候。

我们有一个[函数](https://github.com/grafana/jsonnet-libs/blob/c805327ecfd7cd9709c0dc338ef6b34696021d42/ksonnet-util/util.libsonnet#L20-L41)，它直接读取用于配置 deployment 或 statefulset 的代码，把挂在 deployment/statefulset 上的所有 label 复制下来，为这些 label 生成 service 上的 selector，从而生成 service 定义。这个函数后来做了更新以适配边界情况，包括本文讨论的这一种。

> 💡 **译注**：这里的关键在于「复制全部 label」这个默认行为。deployment 上的 label 通常是给运维用的（版本、团队、迁移阶段标记），而 service 的 selector 决定的是 **traffic 走哪里**——两者语义完全不同。把前者整体复制成后者，等于让一次无害的 label 变更顺手改掉了路由规则。所以正确的抽象不是「复制所有 label」，而是「显式声明哪些 label 参与选择」，这也是修复时加上 `service_ignored_labels` 参数的原因。

## 事故

这次事故由几件事叠加造成。第一，为一个 deployment 创建 Kubernetes service 时，selector 把全部 label 都加了进去。当时我没注意到另一个团队[已经标记过这个问题](https://github.com/grafana/mimir/pull/1008)，也没有给构造函数传入新的可选参数（[已在此修复](https://github.com/grafana/loki/pull/6626)）来过滤掉一部分 label selector。第二，这个新建/更新的 Kubernetes service 导致 distributor 组件的 deployment 与 service 上被加了一个新 label。最后，这一切意味着 distributor 的 Kubernetes service 只会解析到带这个新 label 的 pod。

迁移的第一步——从既有 KV 存储切到 memberlist——给 distributor 的 pod 和 service 加上了这个新 label，同时还有一处小的配置变更。这意味着需要一次 rollout，Kubernetes 开始按我们的滚动策略替换 pod。此时，我们的 gateway service（校验鉴权后把写数据转发给 distributor）**只**能看到新 pod，因为只有它们带新 label，而 distributor service 的 selector 正是按 pod 过滤的。

最终的结果是：我们把 100% 的写流量发给了 10% 的 distributor。于是形成了一个循环——这些新 distributor 起来，接着按它们的 CPU 与内存限制收到过量负载，被 Out of Memory（OOM）杀掉，因此无法完成健康检查与就绪检查。而这些检查正是 Kubernetes 用来判断「上一批滚动出来的 pod 是否健康、可以继续重启下一批旧 pod」的依据。所以 rollout 无法继续、无法启动更多带新 label 的 pod，同样的 10% distributor 就持续挨打。

{{< figure src="/images/posts/grafana/1001-how-adding-kubernetes-label-selectors-caused-an-outage-in-grafana-cloud-logs-and-how-we-resolved-it/01-outage-chain.svg"
    caption="故障链路：Service 的 selector 把 Endpoints 收窄到带新 label 的 16 个 pod，写流量全部压过去；这些 pod 一 OOM 就过不了 readiness，滚动卡住，负载再回到同一批 pod 上。" >}}

幸运的是，我们在还没定位到问题之前就开始恢复了。相比长时间的服务中断，算力成本更便宜；而在一次看起来像是 OOM 崩溃导致的中断里，我们的第一反应是把 distributor 的 deployment 横向扩容，增加副本。这些新副本全都带上了新 label，因此进入了 service 可以解析到的 pod IP 列表，负载于是摊到了更多 distributor 上。OOM 崩溃的 distributor 变少之后，Kubernetes 认为有更多 distributor 是健康的，于是继续滚动旧 pod。最后，我们回滚了这次迁移的这一步，彻底解决中断，并腾出时间去查根因。

## 排查

幸运的是，我们从所有服务以及 Kubernetes 上采集了海量 metrics 与 logs。第一个不对劲的信号是：`kubectl get pods` 以及「自上次配置变更以来已更新的 pod 副本数」这个 Kubernetes metric 显示，只有 10% 的 distributor pod 被重启过。一开始我们以为，考虑到日志流是如何分片、如何复制到特定 pod 子集的，可能是某个特别大的 stream 吞吐上涨了，或者新增了很多 stream，而我们只是碰巧在不巧的时间点发布了。

在这次故障期间，Kubernetes metric `kube_deployment_status_replicas_updated` 显示 140 个 distributor 里有 16 个处于“已更新”状态。

然而，我们同样有写请求到达速率以及活跃 stream 数量的 metrics，而这两个指标在故障发生前都没有变化。于是我们开始怀疑是请求到 distributor 的路由出了问题，并去找证据。用每个 distributor pod 上报的 `loki_request_duration_seconds_count`，我们可以查看写路由上进入请求的速率（只看故障期间速率 > 0 的），并数一数时间序列的条数——结果显示，140 个 distributor 副本里只有 16 个在接收写请求。

上面这条 `loki_request_duration_seconds_count` 查询还揭示了另一件事：成功处理请求的 distributor 数量基本没有下降，因为它们都能很快正常启动起来。图表 Y 轴底部附近那条基线是 140 这个量。曲线之所以会超过 140，是因为 Prometheus 的 rate 查询会按时间范围回看。

接下来只要找到原因。幸运的是，我们有自动化流程，会为所有会导致任何环境变更的 pull request 生成 Kubernetes manifest 之间的 diff。这些 diff 会贴到 PR 上，甚至存放在另一个仓库里。看这些 diff，我们确定 selector 被加到了 distributor 的 service 上，并导致该 Kubernetes 集群/命名空间内的 distributor service 被重建。这通常不属于任何一次部署的一部分。读完 Kubernetes labels 与 selectors 的文档后，我们确认这就是原因。

现在你可能会问：为什么我们没在 dev 或 staging 环境里发现？这同样是我的疏忽。在一个环境里做 rollout 时看到极少量（微乎其微的）错误并不罕见——有太多需要互相通信的部件，而它们的启动时间各不相同。ring 带来的额外复杂度也是一个因素。正因如此，我们在其他环境里滚动这次迁移时也看到了一些小错误，但没觉得有什么异常。

但值得一提的还有：为什么同一步迁移在另一个环境没有造成中断。这取决于该环境的 distributor 横向扩展程度远高于其他环境。而在其他环境、尤其是规模相近的环境里，我们对 distributor 的内存上限资源做了一定程度的纵向扩容。在其他环境中，这意味着 distributor 有稍多一点时间完全启动起来、去服务比平时更高比例的写负载，而不至于撞上内存上限。简而言之，Kubernetes 实际上能够继续把旧 distributor 滚成新的，负载也持续被摊开。

## 修复

修复很直接：回到我们的配置，注意到另一个团队已经在那个「朴素的」service 生成函数里加入了配置项，用来在创建 service 时忽略 deployment/statefulset 上的某些 label，而不是盲目地把它们全盘复制成 service 上的 selector。

TL;DR 修复内容是设置 `service_ignored_labels:: [$._config.gossip_member_label],`，并把它传给 service 构造函数 `k.util.serviceFor($.overrides_exporter_deployment, $._config.service_ignored_labels)`。

## 结论

在 memberlist 上线过程中不小心给 pod 加了 Kubernetes label selector，使得一个依赖 Kubernetes service 来发现 distributor pod 的服务，在 rollout 期间对新/已更新的 pod 发起了 DDOS。由于 distributor 基本上就是数据与查询进入整个 Grafana Loki 架构的入口，这导致了这个 cell 的中断。

因为 Grafana Loki 本身就带大量 logging、metrics 甚至 traces 的埋点，我们得以把它们与来自 Kubernetes 的 metrics 结合使用，判断出 memberlist 上线期间到底哪里不一样，并定位到根因。

总的来说，通过发布这篇博客，我们希望其他考虑用 Kubernetes label selector 做部署的人能从我们的错误里学到东西。

---

## 总结

- **selector 是路由，不是元数据**：给 Service 的 selector 增加一个 label 条件，等价于把 Endpoints 缩小到子集；一次迁移中顺手加上的 label 就足以改变整条写入路径的流量分布。
- **故障的形状是「负载集中 + 自我锁死」**：16 个 pod 吃满全部写流量 → OOM → readiness 失败 → rollout 停住 → 新 pod 起不来 → 同一批 pod 继续挨打。只要 rollout 机制还在等 readiness，这个环就会一直转。
- **止血可以先于诊断**：横向扩容之所以有效，是因为它让「带新 label 的 pod」变多，把负载摊开、打破闭环；代价是算力，而算力比 25 分钟以上的中断便宜。
- **排障顺序应该反过来**：先看流量怎么分配（哪些副本在收请求、`replicas_updated` 比例），再看流量有多大（请求速率、活跃 stream 数）。本例中总量指标全程平稳，正是「路由变了」的决定性证据。
- **环境差异会掩盖问题**：staging 没炸不是因为没问题，而是因为小规模环境里 distributor 做了纵向内存扩容，给了新 pod 撑过启动期的时间余量；横向扩展程度高的环境反而更容易暴露。
- **工具函数的默认值就是组织的默认风险**：`serviceFor()` 复制全部 label 的行为被多个团队多个仓库复用，问题早在 mimir#1008 就被标记过。修复最终落在给函数加 `service_ignored_labels` 参数，而不是逐个仓库打补丁。

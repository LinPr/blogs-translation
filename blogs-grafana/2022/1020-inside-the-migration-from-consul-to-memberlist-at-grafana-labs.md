# Grafana Labs 从 Consul 迁移到 memberlist 的内幕

> 原文标题：Inside the migration from Consul to memberlist at Grafana Labs
> 原文链接：https://grafana.com/blog/inside-the-migration-from-consul-to-memberlist-at-grafana-labs/
> 发布日期：2022-09-29

---

## 核心要点

- Grafana Labs 的 Mimir / Loki / Tempo 都靠**哈希环（hash ring）**在工作副本间分摊负载，环本身不是进程，服务通过「加入环」拿到一组 token。
- 环的后端从 Consul（更早是 etcd）换成库内嵌的 memberlist 之后，**去掉了独立的 KV 存储这一单点故障**，也省掉了每次环更新都要发起网络调用带来的读放大。
- 迁移分 4 步：先开多 KV 客户端并起 memberlist → 开启环写流量镜像 → 交换主/备存储 → 拆除迁移配置并逐个滚动重启。
- 只靠同一个 Kubernetes Service 名和端口做 join 会出事：Pod IP 在不同 namespace 间被复用时，Loki 的 Pod 可能悄悄加入 Mimir 的环，最终演变成一次**生产事故**。
- 修复手段是给 memberlist 加 label（取值为 `k8s cluster.k8s namespace`），收到的 gossip 消息 label 不匹配就丢弃——但这需要每个集群、每个 namespace 逐个迁移。
- 先说结论：换掉专用 KV 之后环信息随 gossip 一起走，单条消息更小、网络流量更少，也让「卖力调优 Consul」这件事成为历史。

## 导读

哈希环是 Grafana 系数据库的分片地基：Mimir、Loki、Tempo 都靠它决定「哪个副本负责哪段数据」。而环的状态必须存在某个地方——过去是 Consul。问题在于，一旦环的每次更新都要打一次 KV 的 CAS，Consul 就从「配置中心」变成了「写入热点」，再怎么调参也只是把天花板抬高一点。这篇讲的是怎么把这个后端换成库内嵌的 memberlist gossip，以及一个更值得警惕的故事：换了之后，因为 Pod IP 复用，两个不同数据库的环竟然连通了。读完你能拿到一套可复用的在线迁移顺序，也能看清「服务发现用同一套配置省事」这件事的隐藏代价。

## 什么是哈希环？

这篇文章要讨论的相关组件是**哈希环**。先要理解一点：环本身不是一个部署的进程，而是 Mimir/Loki 的各项服务「加入」环，从而获得该环负载的一个子集（我们把这部分环上的份额称为一组 **token**）。对某个组件的副本做扩容或缩容，会导致 token 大小重新计算，并在新的副本数量之间重新洗牌负载。

这些环由[键值](https://github.com/grafana/dskit/blob/402124111943363491ece898d93f26fc06d49aef/ring/ring.go#L125)存储支撑。在我们的场景里用的是 Consul，更早的时候用过 etcd。不过我们当时只跑了一个 Consul 实例，原因写在[我们如何在 Grafana Labs（滥用）使用 Hashicorp 的 Consul](https://grafana.com/blog/2020/02/11/how-were-abusing-hashicorps-consul-at-grafana-labs/?pg=inside-the-migration-from-consul-to-memberlist-at-grafana-labs&plcmt=in-text) 这篇文章里。

我们服务的各个副本会周期性地发送心跳消息，以维持在环中的健康状态。环条目——它包含某个副本所知的、关于环上所有成员的全部信息——也会定期通过 gossip 发送出去。在把一个副本在环中的条目标记为不健康之前，允许连续错过多次心跳。举例来说，后端 KV 存储可以在一段时间内不可用，而 Mimir/Loki 集群的存活状态还不受影响。

即便我们做了各种配置微调来减少对 Consul 的「滥用」，仍然撞上了它在我们所需负载下的性能上限。部分原因是我们使用了[比较并交换（CAS）](https://en.wikipedia.org/wiki/Compare-and-swap)，以及由此产生的大量额外读请求。（[我们如何用 gossip 提升 Cortex 与 Loki 的可用性](https://grafana.com/blog/2020/03/25/how-were-using-gossip-to-improve-cortex-and-loki-availability/?pg=inside-the-migration-from-consul-to-memberlist-at-grafana-labs&plcmt=in-text) 这篇文章有更详细的说明。）

于是就有了 memberlist——Consul 底层使用的、实现 [gossip 协议](https://en.wikipedia.org/wiki/Gossip_protocol) 的后端库。为了消除 Consul 这个单点，我们扩展了自己的 ring 库，让它用 memberlist 的 gossip 作为支撑的键值存储。我们通过把配置默认值调到比较贴合自身用例的状态、并使用较短的 gossip 间隔，来缓解 gossip 协议天生的「最终一致性」。此外，我们很少对关键组件的副本做频繁或大幅度的扩缩容，因此不会在集群内造成明显的环一致性滞后。

![两种环后端的差别：左边每个副本都要对独立部署的 Consul 做 CAS 读写，环更新等于一次网络往返；右边环状态随 gossip 在成员之间直接传播，不再有中心化的写入热点。](/images/posts/grafana/1020-inside-the-migration-from-consul-to-memberlist-at-grafana-labs/01-kv-backends.svg)

## memberlist 迁移内幕

下面我们梳理如何从 Consul（或其他单独部署的 KV 存储）迁移到 memberlist。首先给出迁移期间 [Grafana Mimir](https://github.com/grafana/mimir/blob/main/operations/mimir/memberlist.libsonnet) 和 [Grafana Loki](https://github.com/grafana/loki/blob/main/production/ksonnet/loki/memberlist.libsonnet) 使用的配置。

步骤如下：（jsonnet 相关的配置，参见我们的 [Grafana Mimir 迁移文档](https://grafana.com/docs/mimir/next/operators-guide/deploy-grafana-mimir/jsonnet/migrating-from-consul-to-memberlist/?pg=inside-the-migration-from-consul-to-memberlist-at-grafana-labs&plcmt=in-text)。

1. **为所有使用环的组件启用 multi-KV store 客户端。** 把你现有的 KV 存储设为主存储，memberlist 设为次存储，同时启用 memberlist。我们给所有使用环的 Deployment/StatefulSet 打上一个 Kubernetes label，再用这个 label 创建一个 Kubernetes Service，用于 memberlist 配置里的 [join members](https://github.com/grafana/dskit/blob/26c1b619d0599b44104131d1f3a61ddbec63e188/kv/memberlist/memberlist_client.go#L183)。这一步会导致所有使用环的组件滚动发布。
2. **接着[开启环写流量镜像](https://github.com/grafana/dskit/blob/main/kv/multi.go#L22)到次存储。** 这确保当我们切换成只用 memberlist 时，memberlist 的 KV 存储里已经包含当前全部环信息。这一步改的是运行时热加载配置，因此不需要滚动发布。
3. **现在可以交换 multi-KV 客户端的主、次存储**，因为 memberlist 已经包含了所有必要的环信息。multi-KV 客户端的[实现](https://github.com/grafana/dskit/blob/main/kv/multi.go#L153-L184)知道：如果你配置了主存储和次存储，之后又改了主存储的配置，它就应该[交换](https://github.com/grafana/mimir/blob/main/operations/mimir/memberlist.libsonnet#L25)主、次存储。同样，这一步改的是运行时热加载配置，不需要滚动发布。
4. **到这一步可以开始拆除迁移配置了。** 我们关掉 migration 配置开关和 mirror writes 配置开关，并把新开关 [migration teardown](https://github.com/grafana/mimir/blob/main/operations/mimir/memberlist.libsonnet#L23) 设为 true。最后这个开关让正在运行的进程保留原配置，不去重载那份「现在只跑 memberlist」的新配置。当进程在这一阶段滚动更新时，它们会读到新配置，只使用 memberlist 而不再使用 multi-KV 客户端。
5. **最后一步就是清理。** 我们可以把之前那些运行时配置开关从 runtime reloadable config 段落里全部删掉。

![迁移的四个有效阶段：双写前先把 memberlist 挂成次存储并完成一次滚动发布，镜像追平后再交换主次，最后拆开关让滚动发布自然收尾。](/images/posts/grafana/1020-inside-the-migration-from-consul-to-memberlist-at-grafana-labs/02-migration-steps.svg)

> 💡 **译注**：这套顺序的精髓在于「**哪一步需要滚动发布，哪一步只需要热加载**」。第 1 步和第 4 步涉及进程启动时的配置（要连哪些 KV、要不要 join），只能靠重启生效；第 2、3 步只改运行时可重载的字段，所以能在不中断的情况下完成数据追平与主备交换。把「必须重启」的动作压到最少，是在线迁移能安全落地的关键——否则中间态窗口会被拉长到难以验证。

## 为什么 memberlist 的 label 很重要

如果在使用内嵌 memberlist 时不提 **label** 的重要性，我们就太对不起社区了。

在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中，为了简单（也为了尽量少开端口），Mimir/Tempo/Loki 都用同一个服务名、同一个 Kubernetes label 和同一个端口来跑 memberlist。*基本上是*。

由于 [Kubernetes](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 的工作方式，当 Pod 停止/启动时，它有可能把同一个 IP 地址重新分配给不同 namespace 中的 Pod。在使用相同 Kubernetes Service 名和端口的情况下，这可能导致 Loki namespace 里的一个 Pod，去和 Mimir namespace 里的一个 Pod 通信——而后者这个 IP 之前属于 Loki 环里的某个 Loki Pod。这个问题可以通过在 memberlist 中使用 label 来缓解，确保跨 namespace 的 memberlist 通信会被运行 memberlist 的进程自身拒绝。

一旦你给 memberlist 的 gossip 消息加上 label，某个 namespace 环里的每个组件就*不会*接受缺少所需 label 的消息。我们把这个 label 的配置值设为 `k8s cluster.k8s namespace`，以确保它在不同集群和 namespace 之间唯一。

如果你是从现有 KV 存储迁移到 memberlist，只需在前面迁移步骤的第 1 步里加上设置 memberlist label 的配置即可。但如果你已经在跑 memberlist，并打算在同一 IP 地址空间里再部署一个 Loki 实例（或任何其他数据库），你就应该把现有部署迁移到使用 label 的方式。

### 使用 label 的迁移步骤：

*注意：每一步都需要对正在运行、且使用 memberlist 的所有副本做一次滚动发布。你应当等每一次滚动发布完成后再继续下一步。*

1. 加上 cluster label 配置项，但值留空为 `""`，并把 cluster label 校验的禁用开关设为 true。
2. 把 memberlist 的 cluster label 设为该环境独有的值。
3. 把 cluster label 校验的禁用开关设为 false。

### 用 memberlist label 解决一次事故

在 Grafana Labs，我们在很多地方复用同一份配置代码，尤其是在三个数据库团队（Mimir、Loki 和 Tempo）之间。在团队从 Consul 迁移到 memberlist 的过程中也是如此。同时，我们恰好在同一个 Kubernetes 集群里运行着同一个数据库、或每个数据库的多个部署（用 namespace 隔开）。那份公共配置代码里包含一个用于 memberlist 通信的默认端口，而我们当时没有预见到需要为每个 namespace 或每个数据库使用不同端口。不幸的是，这导致了一次生产事故。

在托管的 Kubernetes 集群中，快速启停的 Pod 有可能跨 namespace 复用 IP 地址。在我们内部的运维环境以及一个生产 Kubernetes 集群里，这种 IP 地址复用导致 namespace A 的 Pod 加入了 namespace B 的环，因为 namespace B 环里的 Pod 仍在把环内容 gossip 到那个被复用的 IP 地址上。

幸运的是，在 Grafana Cloud 的 Metrics、Logs 和 Traces 中，我们不会在不同产品间复用内部租户 ID。事故期间成功写入的数据都被保存了下来，之后可以迁移到正确的 blob 存储桶。不幸的是，由于我们对内部租户 ID 施加了限流，事故期间有一些数据因为高吞吐用户触发了限流而丢失。

这个问题的长期解法更复杂。理论上，任何生产部署、新增 Pod、Pod 因 OOM 崩溃等等，都可能造成 IP 复用，进而有再次出现「连体环」的风险。为了修复问题，我们暂停了生产发布几天，研究可能的方案。一个想法是在每个 namespace 使用不同端口。问题在于，当时底层的 memberlist 库和客户端不支持在同一进程内用多个端口运行 memberlist。另一个想法是，我们需要在配置仓库的 CI 里加入额外检查，强制每个集群/namespace 组合配置不同端口。

我们最终选择推进的修复方案，是把每一个 memberlist 集群都迁移到使用前面一节描述的 memberlist label。这意味着，虽然由于 IP 复用仍然存在 namespace 之间发生 memberlist 通信的极小概率，但不同 namespace 的 Pod 会拒绝来自彼此的一切 memberlist 通信。

## 结论

正如[我们如何用 gossip 提升 Cortex 与 Loki 的可用性](https://grafana.com/blog/2020/03/25/how-were-using-gossip-to-improve-cortex-and-loki-availability/?pg=inside-the-migration-from-consul-to-memberlist-at-grafana-labs&plcmt=in-text) 这篇文章提到的，从专用 KV 存储迁移到内嵌 memberlist 有几项好处。

第一，我们把环的更新与传递环状态的网络消息解耦了。这意味着每次更新不再需要一次网络调用，从而减少了网络流量。每条消息本身也比以前更小。

第二，我们得以把 KV 存储部署从部署模型中作为单点故障移除。在多个生产环境中，即便我们实现了各种变通手段，也已经达到了 KV 存储部署能承受的极限。（这一点在[我们如何在 Grafana Labs（滥用）使用 Hashicorp 的 Consul](https://grafana.com/blog/2020/02/11/how-were-abusing-hashicorps-consul-at-grafana-labs?pg=inside-the-migration-from-consul-to-memberlist-at-grafana-labs&plcmt=in-text) 一文中提到过。）

迁移到 memberlist 将让我们能够进一步扩展生产环境，并引入更多部署模型上的改进，以更高效、更安全地扩展使用环的组件。

我要特别感谢 Grafana Mimir 团队：他们实现了我们内部的 memberlist 库，整理出最初的迁移步骤（Loki 团队的迁移正是基于此），还审阅了这篇文章。

---

## 总结

- **环不是进程，是分布式的账本**：理解这一点才能明白为什么「环的后端」是一个可以独立替换的组件——服务只关心 token 分配结果，不关心结果存在哪。
- **专用 KV 的瓶颈来自 CAS 读放大**：环的每次变更都对应一次 CAS 往返和若干读请求，调参只能抬天花板；改成 gossip 之后，更新与传播解耦，消息也更小。
- **在线迁移靠「热加载能做的绝不用重启做」**：镜像、交换主备都是运行时配置；只有引入 memberlist 和最终拆除需要滚动发布，窗口因此被压到最短。
- **多租共享一套服务名是省事也是风险**：Pod IP 跨 namespace 复用会让两个完全独立的环悄悄连通，而 label 校验是唯一在进程内部生效的兜底。
- **加 label 必须分三步走**：先留空并关闭校验 → 写入唯一值 → 打开校验。每步都要等滚动发布完成，否则滚动期间的混合状态会让校验把正常成员拒掉。
- **数据安全网的设计救了这次事故**：不同产品不复用租户 ID 让误写入的数据可以事后归位，但限流仍导致部分数据丢失——「环隔离」失效的代价最终落在数据上，而不是告警上。

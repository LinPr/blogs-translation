# 用 EndpointSlice 扩展 Kubernetes 网络

> 原文标题：Scaling Kubernetes Networking With EndpointSlices
> 原文链接：https://kubernetes.io/blog/2020/09/02/scaling-kubernetes-networking-with-endpointslices/
> 发布日期：2020-09-02
> 原文作者：Rob Scott（Google）

---

## 核心要点

- Kubernetes 1.19 起 EndpointSlice 默认启用，kube-proxy 改为从 EndpointSlice 而非 Endpoints 读取数据，大集群的可扩展性因此明显改善。
- Endpoints API 的根本问题是一对一：一个 Service 只有一份对象，5000 个 Pod IP 可能撑到 1.5MB（etcd 单对象上限），任一 IP 变化都要把整份对象推给每个节点。
- 量化一下：3000 节点 × 1.5MB = 每次端点变更 4.5GB 流量；一次滚动更新替换 5000 个 Pod，累计超过 22TB。
- EndpointSlice 用分片解决：默认每片最多 100 个端点，可用 kube-controller-manager 的 `--max-endpoints-per-slice` 调整，变更只影响一个分片。
- 已用 EndpointSlice 把 Service 扩展到 10 万个以上网络端点，官方说法是可扩展性提升至少 10 倍。
- Endpoints API 不会消失，仍保持 GA；但双栈、拓扑感知路由、端点子集化等新能力都长在 EndpointSlice 上。

## 导读

Service 能不能撑住几千个 Pod，长期受制于 Endpoints 这个 API 对象——它是「一个 Service 一份」，于是对象体积随后端数量线性膨胀，而每次微小变更都要全量广播给每个节点的 kube-proxy。这篇文章把这条链路的成本算得很清楚：1.5MB × 3000 节点 × 5000 次变更。EndpointSlice 的解法是分片，把「一次变更的数据量」从 O(全部端点) 降到 O(一个分片)。文章还交代了它在 1.16 作为 alpha 引入、1.19 默认启用的时间线，以及双栈、拓扑感知路由这些后续能力为什么必须依赖它。

---

EndpointSlice 是一个令人兴奋的新 API，它为 Endpoints API 提供了一个可扩展、可扩展功能（extensible）的替代方案。EndpointSlice 记录支撑某个 Service 的 Pod 的 IP 地址、端口、就绪状态与拓扑信息。

在 Kubernetes 1.19 中，该特性默认启用，kube-proxy 会从 [EndpointSlice](/docs/concepts/services-networking/endpoint-slices/) 而不是 Endpoints 读取数据。虽然这基本上是一次看不见的改动，但它应当会在大型集群中带来明显的可扩展性提升。它也为未来 Kubernetes 版本中的一些重要新特性（例如拓扑感知路由）打下了基础。

## Endpoints API 的可扩展性局限

使用 Endpoints API 时，一个 Service 只有一份 Endpoints 资源。这意味着它必须能够为支撑该 Service 的每一个 Pod 保存 IP 地址和端口（即网络端点）。这导致 API 资源变得非常庞大。更麻烦的是，kube-proxy 运行在每个节点上，并且会 watch Endpoints 资源的任何更新。只要 Endpoints 资源里有一个网络端点发生变化，整个对象都必须发送给每一个 kube-proxy 实例。

Endpoints API 的另一个局限是它限制了一个 Service 能跟踪的网络端点数量。etcd 中存储的对象默认大小上限是 1.5MB。在某些情况下，这会把一份 Endpoints 资源限制在 5000 个 Pod IP。对大多数用户来说这不是问题，但对 Service 规模接近这个量级的用户来说就是个大问题。

要说明这些问题在规模化之后到底有多严重，一个简单的例子会有帮助。设想一个拥有 5000 个 Pod 的 Service，它最终可能会有一份 1.5MB 的 Endpoints 资源。如果这份列表里哪怕只有一个网络端点发生变化，整份 Endpoints 资源都需要分发到集群里的每个节点。在一个有 3000 个节点的大集群里，这就成了大问题：每次更新都意味着在集群内传输 4.5GB 数据（1.5MB Endpoints × 3000 节点）。这几乎够装满一张 DVD，而且每一次 Endpoints 变更都会如此。想象一次滚动更新导致全部 5000 个 Pod 都被替换——那就是超过 22TB（或者说 5000 张 DVD）的数据传输量。

## 用 EndpointSlice API 拆分端点

EndpointSlice API 的设计初衷就是用一个类似分片（sharding）的思路来解决这个问题。我们不再用单份 Endpoints 资源跟踪某个 Service 的所有 Pod IP，而是把它们拆成多个更小的 EndpointSlice。

设想一个 Service 背后有 15 个 Pod 的例子。用旧方式我们会得到一份跟踪全部 Pod 的 Endpoints 资源。如果把 EndpointSlice 配置成每个存 5 个端点，我们就会得到 3 个不同的 EndpointSlice：

{{< figure src="/images/posts/kubernetes/349-scaling-kubernetes-networking-with-endpointslices/01-endpoints-vs-slices.svg"
    caption="两种 API 的结构差异：分片把「一次端点变更需要传播的数据量」从整份端点列表降到一个分片，这也是 EndpointSlice 能突破 etcd 单对象上限的原因。" >}}

默认情况下，每个 EndpointSlice 最多存 100 个端点，不过这可以通过 kube-controller-manager 上的 `--max-endpoints-per-slice` 参数配置。

## EndpointSlice 带来 10 倍的可扩展性提升

这个 API 大幅提升了网络的可扩展性。现在当有 Pod 增加或删除时，只需要更新 1 个很小的 EndpointSlice。当几百上千个 Pod 支撑同一个 Service 时，这个差别会非常明显。

可能更重要的是：既然某个 Service 的全部 Pod IP 不再需要存在同一个资源里，我们就不必再担心 etcd 中对象的大小上限。EndpointSlice 已经被用来把 Service 扩展到 10 万个以上的网络端点。

{{< figure src="/images/posts/kubernetes/349-scaling-kubernetes-networking-with-endpointslices/02-update-propagation.svg"
    caption="一次端点变化后的传播路径：改动只落在对应的那一个分片上，各节点的 kube-proxy 接收的是小对象，iptables 或 ipvs 规则随之做增量更新。" >}}

这一切还得益于 kube-proxy 中一些重要的性能改进。在大规模场景下使用 EndpointSlice 时，端点更新需要传输的数据会显著减少，kube-proxy 更新 iptables 或 ipvs 规则也应该更快。除此之外，Service 现在可以扩展到至少超出以往任何限制 10 倍的规模。

## EndpointSlice 打开了新功能的空间

EndpointSlice 在 Kubernetes v1.16 中作为 alpha 特性引入，它的设计目标是为未来 Kubernetes 版本中的一些令人兴奋的新功能提供基础。这可能包括双栈 Service、拓扑感知路由以及端点子集化（endpoint subsetting）。

双栈 Service 是一个令人兴奋的新特性，它与 EndpointSlice 同步开发。它将为 Service 同时使用 IPv4 和 IPv6 地址，并依赖 EndpointSlice 上的 `addressType` 字段按 IP 族跟踪这些地址。

拓扑感知路由会让 kube-proxy 优先在与请求相同的 zone 或 region 内路由请求。这利用了 EndpointSlice 中为每个端点存储的拓扑字段。作为进一步细化，我们正在探索端点子集化的潜力。这将允许 kube-proxy 只 watch 一部分 EndpointSlice。例如，它可以与拓扑感知路由结合，让 kube-proxy 只需 watch 包含同一 zone 内端点的 EndpointSlice。这会带来又一次非常显著的可扩展性提升。

> 💡 **译注**：为什么这些新能力必须长在 EndpointSlice 上？因为它们都需要「按端点附加元数据」——双栈要把地址按 IP 族分组，拓扑感知路由要知道每个端点属于哪个 zone/region，子集化要能按 zone 筛选要 watch 的对象。旧的 Endpoints 结构是 `subsets` 里一坨扁平的地址列表，加字段就等于给所有消费者（包括第三方控制器）制造不兼容；分片后的对象则可以自然地承载这些字段，还能按需只读一部分。

## 这对 Endpoints API 意味着什么？

尽管 EndpointSlice API 提供了比 Endpoints API 更新、更具可扩展性的替代方案，Endpoints API 仍将继续被视为正式可用（GA）且稳定的。Endpoints API 计划中最重要的改动，是开始对那些原本会撞上可扩展性问题的 Endpoints 做截断。

Endpoints API 不会消失，但许多新特性将依赖 EndpointSlice API。要利用 EndpointSlice 带来的新可扩展性与新功能，目前消费 Endpoints 的应用大概会希望在未来考虑支持 EndpointSlice。

---

## 总结

- **问题出在「一对一」而非代码质量**：Endpoints 与 Service 一对一，对象体积随后端数线性增长，而 watch 的消费者是每个节点的 kube-proxy，于是放大系数等于节点数。
- **分片改变的是传播的数据量**：端点变更只触发一片的更新，3000 节点 × 1.5MB 的 4.5GB 广播变成小对象广播，这才是「10 倍」的来源。
- **默认值值得记住**：每片 100 个端点、`--max-endpoints-per-slice` 可调；分片过小会增加对象数量与 watch 压力，过大则回到「一次变更推很多数据」的老问题。
- **Endpoints 仍可用但会「截断」**：API 保持 GA、不会移除，代价是超大的 Endpoints 会被截断，依赖完整列表的旧消费方需要迁移到 EndpointSlice。
- **真正的长期价值是承载元数据**：双栈、拓扑感知路由、端点子集化都要求按端点附加信息，分片对象天然具备这个位置，而扁平列表没有。
- 一句话：1.19 默认启用之后，大集群的 Service 扩展上限从「etcd 单对象 1.5MB」变成了「分片数量」，量级完全不同。

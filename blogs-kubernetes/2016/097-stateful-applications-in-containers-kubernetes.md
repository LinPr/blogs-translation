# 容器里跑有状态应用！？Kubernetes 1.3 说「可以！」

> 原文标题：Stateful Applications in Containers!? Kubernetes 1.3 Says “Yes!”
> 原文链接：https://kubernetes.io/blog/2016/07/stateful-applications-in-containers-kubernetes/
> 发布日期：2016-07-13
> 原文作者：Mark Balch（Diamanti）

---

## 核心要点

- Kubernetes 1.3 引入 Pet Set 对象，第一次在编排层正面回答「有状态应用怎么部署」：按序启动副本、保证主从顺序、用 DNS SRV 做服务发现。
- 有状态负载的要求与无状态负载本质不同：更长的生命周期、配置依赖、有状态故障转移、性能敏感。
- 跨集群联邦服务（federated services）让应用可以同时部署到多个集群和多个数据中心，同时每个集群保留自治，网络中断时仍能本地管理。
- Diamanti 贡献的 FlexVolume 让有状态负载获得低延迟、有 QoS 保证的持久卷。
- 这条演进线的下一步是本地存储资源、更丰富的卷 API（数据保护、复制、精简），以及跨集群的调度与迁移控制。

## 导读

这是 Kubernetes 1.3 五天系列里 Diamanti 的伙伴文章，回答的是「容器能不能跑数据库」这个在 2016 年仍被普遍怀疑的问题。作者的论证路径很清晰：先区分「cattle」与「pets」两类负载，指出 pets 的四项新要求，再说明 1.3 的两个新能力（Pet Set 与联邦服务）如何分别接住「单集群内的有状态编排」和「跨集群的可用性」这两件事。它不深，但把问题边界划得很干净。读完你能理解 Pet Set 后来改名 StatefulSet 时保留下来的那套设计约束从哪来——固定身份、有序启动、稳定网络标识，这三点至今没变。

---

祝贺 Kubernetes 社区又发布了一个[内容满满的版本](https://kubernetes.io/blog/2016/07/kubernetes-1-3-bridging-cloud-native-and-enterprise-workloads/)。对 1.3 我最兴奋的两点，是对有状态应用的关注和联邦集群。Kubernetes 对 Cassandra、Kafka、MongoDB 这类有状态应用的支持至关重要。重要的服务依赖数据库、键值存储、消息队列等等。此外，随着应用增长到服务全球数百万用户，只依赖一个数据中心或一个容器集群根本行不通。集群联邦让用户能把应用部署到多个集群、多个数据中心，以获得规模与弹性。

你可能[听我说过](https://www.diamanti.com/blog/the-next-great-application-platform/)，容器是下一代伟大的应用平台。Diamanti 正在加速有状态应用在生产环境中的容器化——在那里的确性能和部署便利性都很重要。

**应用需要的不只是「牲口」**

除 Web 服务器这类无状态容器之外（它们被称为「cattle／牲口」，因为彼此可互换），用户越来越多地用容器部署有状态负载，以享受「一次构建、随处运行」的好处，并提升裸金属的效率与利用率。这些「pets／宠物」（之所以这么叫，是因为每一个都需要特殊照料）带来了新要求：更长的生命周期、配置依赖、有状态故障转移，以及对性能敏感。容器编排必须解决这些需求，才能成功部署和扩展应用。

于是 [Pet Set](https://kubernetes.io/docs/user-guide/petset/) 登场了——这是 Kubernetes 1.3 中为更好地支持有状态应用而新增的对象。Pet Set 会按顺序走完每个数据库副本（举例而言）的启动阶段，确保主从配置有序。Pet Set 还通过利用无处不在的 DNS SRV 记录简化了服务发现，这是一种被广泛认可、也长期被理解的机制。

Diamanti 对 Kubernetes 的 [FlexVolume 贡献](https://github.com/kubernetes/kubernetes/pull/13840)让有状态负载成为可能：它提供低延迟存储且性能有保证的持久卷，包括从容器到物理介质全程强制的服务质量。

**一个联邦主义者**

为应用可用性做规划的用户，必须应对跨地域的故障转移与扩展问题。跨集群的联邦服务让容器化应用可以轻松部署到多个集群。联邦服务处理的是这类挑战：管理多个容器集群，以及在联邦集群之间协调服务部署与服务发现。

与严格集中式的模型一样，联邦提供了统一的应用部署接口。但由于每个集群保留自治，联邦又增加了灵活性——在网络中断等事件期间仍可在本地管理集群。跨集群联邦服务还在各容器集群之间应用一致的服务命名与采纳方式，从而简化 DNS 解析。

很容易想象未来版本中跨集群联邦服务会带来强大的多集群用例。一个例子是根据治理、安全和性能要求来调度容器。Diamanti 的调度器扩展正是带着这个想法开发的。我们的[第一个实现](https://github.com/kubernetes/kubernetes/pull/13580)让 Kubernetes 调度器能够感知每个集群节点本地的网络与存储资源。未来可以把类似的概念应用到更广泛的放置控制上，配合跨集群联邦服务。

**参与进来**

随着对有状态应用的兴趣增长，进一步加强 Kubernetes 存储的工作已经开始。Storage Special Interest Group 正在讨论支持本地存储资源的提案。Diamanti 期待扩展 FlexVolume，加入更丰富的 API，以支持本地存储以及数据保护、复制、精简等存储服务。我们还在制定提案，希望通过 Kubernetes 跨集群联邦服务改善应用在容器集群之间的放置、迁移与故障转移。

来加入讨论、做出贡献！下面是一些入手的地方：

- 产品管理 [group](https://groups.google.com/forum/#!forum/kubernetes-sig-pm)
- Kubernetes [Storage SIG](https://groups.google.com/forum/#!forum/kubernetes-sig-storage)
- Kubernetes [Cluster Federation SIG](https://groups.google.com/forum/#!forum/kubernetes-sig-federation)

> 💡 **译注**：Pet Set 是 StatefulSet 的前身，1.5 改名，1.9 转为 GA。它解决的问题很具体：无状态负载的副本彼此可互换，所以调度器可以随便挑一个杀掉重建；有状态负载不行——Cassandra 的第 3 号节点必须还是第 3 号节点，必须挂回自己的数据卷，必须等 1 号和 2 号起来之后再起来。这三条约束在 1.3 里分别对应：稳定的网络标识（`<pod>-<ordinal>.<svc>` 形式的 DNS 名）、稳定的存储（每个 ordinal 绑定自己的 PVC）、有序的启动与终止（`podManagementPolicy: OrderedReady`）。所以文中那句「用 DNS SRV 记录做服务发现」并不是顺手一提——有序启动的前提就是每个副本有一个可预测、可解析的名字，而 DNS SRV 恰好提供了这种「名字 → 地址」的稳定映射。理解了这一点，就能明白为什么今天写 StatefulSet 时 headless Service 是必需的，而不是可选的优化。

## 总结

- 有状态负载的判据不是「有没有磁盘」，而是「副本能否互换」：不能互换就要固定身份、固定存储、固定顺序。
- Pet Set 在 1.3 提供的是这三件事的最小集合，代价是放弃了一部分调度自由度（比如不能随意并行扩容）。
- 联邦服务与 Pet Set 是两个正交的维度：一个解决「跨集群」，一个解决「集群内的有序性」，别把它们当成同一层能力。
- FlexVolume 那一段是厂商自述，说明的是「存储插件层已经能提供 QoS」，而非 Kubernetes 自身提供了存储保证——评估时要看具体 CSI/FlexVolume 驱动的实现。
- 文中不少链接（`/docs/user-guide/petset/` 等）指向已被移除的旧路径，如今这些内容的位置是 `/docs/concepts/workloads/controllers/statefulset/`。

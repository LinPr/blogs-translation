# Kubernetes 上的多集群数据库：架构与部署

> 原文标题：Multi-Cluster databases on Kubernetes: Architecture and deployment
> 原文链接：https://www.cncf.io/blog/2026/07/22/multi-cluster-databases-on-kubernetes-architecture-and-deployment/
> 发布日期：2026-07-22

---

## 核心要点

- 单集群 Kubernetes 的自愈能力止步于集群边界：区域级故障、控制面损坏或网络分区会让整个数据库下线，且没有自动恢复路径。
- 解法是把 MongoDB 节点分散到多个 Kubernetes 集群，但**全部节点必须属于同一个 replica set**，跨集群投票与选主才能成立。
- 两个集群分饰 Main Site（Operator 全托管，持有 Primary）与 Replica Site（`unmanaged: true`，不生成证书与凭据，只加入既有副本集），避免两个 Operator 同时控制一个数据库。
- 跨集群发现靠 MCS API：`multiCluster.enabled: true` 后 Operator 创建 `ServiceExport` / `ServiceImport`，共享 DNS 域为 `svc.clusterset.local`；MCS 不在标准 Kubernetes 内，需 Submariner、Cilium ClusterMesh 或 GKE 原生方案。
- 高可用按 **2+2+1** 布局：4 个节点均分两地时网络一断双方都凑不出多数，必须把第 5 个投票成员放到第三地；5 票中 3 票即可选主，默认选举耗时中位数通常不超过 12 秒。
- 故障切换后系统进入 "degraded" 状态：仍可写，但安全余量为零——再丢一个节点就失去多数，进入只读。

## 导读

这篇文章回答的是一个具体工程问题：数据库跑在 Kubernetes 上已经不稀奇，但要扛住一次完整的区域故障，架构该怎么搭？作者用 Percona Operator for MongoDB 做示例，从"为什么单集群必然有单点"讲起，给出 Main/Replica 双站点角色划分、MCS API 的跨集群发现机制，以及 2+2+1 这个投票布局的算术依据。中间有可直接抄的 `cr.yaml` 片段和五步部署流程，结尾分析了故障切换后的降级状态与那段"没有 Primary"的时间窗。读完你能判断自己的数据库是否已经到了必须跨集群的规模，以及跨集群之后哪个数字最危险。

---

## 引言

在 Kubernetes 上跑数据库已经是成熟话题。但要跑一个能扛住完整区域故障、控制面损坏或网络被切断的数据库，需要的是抗故障架构。本文讲解如何构建一个能承受这些故障的**Kubernetes 多集群 MongoDB 部署**。我们以 Percona Operator for MongoDB——一个采用 Apache 2.0 许可的开源 Kubernetes Operator——作为示例。对于关系型负载，[Vitess](https://vitess.io/) 与 [CloudNativePG](https://cloudnativepg.io/) 等项目提供了类似的模式。

如果你刚接触 Kubernetes 上的多集群 MongoDB，[Ivan Groenewold 的这篇文章](https://www.percona.com/blog/deploying-percona-operator-for-mongodb-across-gke-clusters-with-mcs/)是很好的起点，它带你走完一套可以动手照做的多集群配置。

## 单点故障：单集群部署的风险

标准 Kubernetes 在单个集群内非常擅长自愈，能自动从崩溃的 Pod 或失效的 Node 中恢复。但它没有内建机制来处理集群本身这一层的故障：*一次区域级宕机、一个损坏的控制面，或者一次网络分区，都可能让整个数据库下线，而没有任何自动恢复路径。*

把 MongoDB 节点分散到相互独立的 Kubernetes 集群可以补上这个缺口，并支撑三类核心场景：

- **灾难恢复（DR）**：如果整个区域宕机，次要集群中的节点已经持有完整的数据副本和足够的票数，可以选出新的 Primary 并自动恢复写入。
- **在线迁移**：跨两个集群运行节点，让你可以在环境之间逐步迁移应用流量，例如在云厂商迁移期间，而无需让数据库下线。*注意：要完成一次干净的切换，仍需在应用层围绕连接串与写一致性做仔细规划。*
- **不停机维护**：你可以整体排空并升级一个集群，而数据库继续通过剩余集群中的节点接受写入，无需计划内停机。

## 架构概览

为了管理多集群部署的复杂度，这套架构把集群划分为两种角色，确保 Kubernetes 层的操作（由 Operator 处理）与数据库层的操作（由 MongoDB 处理）不会互相干扰。所有节点，无论运行在哪个集群，**都属于同一个 MongoDB replica set**——这正是跨集群投票与选主得以成立的前提。

### 1. 定义站点角色

每个集群被赋予一种角色，以避免相互独立的 Kubernetes 控制面之间产生冲突：

- **Main Site：** 主集群，由 Operator 完全托管。它持有 Primary 节点并处理应用写入。该集群上的 Operator 负责签发 TLS 证书、用户凭据以及副本集配置。
- **Replica Site：** 该集群上的 Operator 以 `unmanaged: true` 模式运行，意味着它不生成证书或用户凭据，也不尝试初始化新的副本集。用户需要做的，是把 **TLS secret 与凭据从 Main Site 复制过来**，让 Replica Site 的节点能够通过认证并加入既有副本集。这样可以避免两个独立 Operator 同时试图控制同一个数据库的问题。

> 💡 **译注**：`unmanaged: true` 的本质是把"声明式编排"降级为"被动加入"。Operator 的核心职责是根据 CR 里的期望状态去创建副本集、初始化 keyfile、签发证书；在跨集群场景下，如果两边都执行这套逻辑，第二个 Operator 会试图用自己的一套凭据重建副本集，结果就是两个互不信任的 MongoDB 拓扑——也就是脑裂的软件版本。所以必须有一个明确的"谁是权威"的划分。

### 2. 用 MCS API 连接集群

尽管每个 Kubernetes 集群都运行着独立的控制面，MongoDB 副本集却横跨所有集群。Kubernetes Multi-Cluster Services API（MCS API）让这成为可能。当设置 `multiCluster.enabled: true` 时，Operator 会创建 `ServiceExport` 与 `ServiceImport` 资源，使不同集群中的节点可以通过共享 DNS 域（`svc.clusterset.local`）相互发现并通信。

**注意**，MCS API 并不包含在标准 Kubernetes 安装中，需要单独的实现，例如 Submariner、Cilium ClusterMesh，或者像 GKE 原生 MCS 这样的托管方案。

要为 Percona Operator for MongoDB 启用多集群服务发现，在 `cr.yaml` 中设置 `multiCluster.enabled: true`：

```yaml
apiVersion: psmdb.percona.com/v1
kind: PerconaServerMongoDB
metadata:
  name: main-cluster
spec:
  crVersion: 1.23.0
  image: perconalab/percona-server-mongodb-operator:main-mongod8.0
  imagePullPolicy: Always
  updateStrategy: SmartUpdate
  multiCluster:
    enabled: true  # <--- Enable multi-cluster service discovery
    DNSSuffix: svc.clusterset.local  # <--- The Global DNS standard
```

应用配置之后，确认 Operator 已创建 `ServiceExport` 资源。注意资源在整个集群组之间同步大约需要五分钟。它看起来是这样的：

```console
kubectl get serviceexport

NAME                     AGE
main-cluster-rs0     6m
main-cluster-rs0-0   6m
main-cluster-rs0-1   5m
```

**Main Site**（Cluster A）运行 Primary 节点，并由 Operator 完全托管。**Replica Site**（Cluster B）以 `unmanaged` 模式持有 Secondary 节点。`ServiceExport` 与 `ServiceImport` 资源通过共享的 `svc.clusterset.local` DNS 域把两个集群桥接起来，使跨集群的副本集成员关系成为可能。

{{< figure src="/images/posts/cncf/1547-multi-cluster-databases-on-kubernetes-architecture-and-deployment/01-topology.svg"
    caption="Main / Replica 双站点拓扑：两端各跑一个 Operator，但只有 Main Site 托管副本集；ServiceExport 与 ServiceImport 经 MCS 实现把节点名发布到共享 DNS 域 svc.clusterset.local，第五个投票成员位于第三地。" >}}

## 如何为高可用设计

在选择集群如何分布之前，先理解 MongoDB 自己是如何决定"谁说了算"的，会很有帮助。

一个 MongoDB 副本集需要其投票成员的严格多数才能选出 Primary 并接受写入。如果四个投票成员平均分布在两个位置，那么当两者之间的网络被切断时，任何一边都无法达到多数，于是**两边都停止接受写入**——即使所有服务器都健康。

解决办法是第五个成员，放在第三个位置。总票数为 5 时，一侧可以拿到 3 票，即多数，从而选出新的 Primary。这就是 **2+2+1** 模式。

正常状态下，Cluster A 的 Primary 接受写入，其余成员作为副本同步；一旦发生网络分区，Cluster A 与 Cluster B/C 之间的链路断开，B 的两个节点加上 C 的一个节点合计 3 票，选出新的 Primary 继续服务。

在 Percona Operator for MongoDB 中，2+2+1 模式直接在 `cr.yaml` 里配置。先定义两个站点上承载数据的副本集成员总数：

```yaml
replsets:
- name: rs0
  size: 2        # 2 nodes in Main Site + 2 nodes in Replica Site
  expose:
    enabled: true
    type: ClusterIP
```

…

然后把额外的成员作为同一 `externalNodes` 段下的独立条目加入：

```yaml
externalNodes:
  - host: third-site-rs0-4.psmdb.svc.clusterset.local
    votes: 1
    priority: 1
```

{{< figure src="/images/posts/cncf/1547-multi-cluster-databases-on-kubernetes-architecture-and-deployment/02-quorum.svg"
    caption="2+2+1 的算术：四个成员均分两地时，网络一断双方都只有 2 票，谁都到不了 3 票多数，于是双双停止写入；把第 5 个投票成员放到第三地，断连后仍有一侧能凑够 3 票选出新 Primary。" >}}

## 部署流程

以下步骤使用前文描述的 Main 与 Replica 站点角色，在两个 Kubernetes 集群上部署 2+2+1 模式。

1. **连通网络：** 使用 Cilium ClusterMesh、Submariner，或云厂商的原生方案（如 GKE Fleet）建立跨集群网络连通性。这是前置条件：MCS API 需要一个具体实现被安装，Operator 才能创建出真正可用的 `ServiceExport` 与 `ServiceImport` 资源。
2. **部署 Main Site：** 在主集群上部署 Operator 并应用你的 `cr.yaml`。确保副本集 Pod 以 `type: ClusterIP` 暴露——这是 **MCS API** 的要求，因为节点需要跨集群内部通信。参见 [Main Site 配置指南](https://docs.percona.com/percona-operator-for-mongodb/replication-main.html)。
3. **复制 Secret：** Main 与 Replica 站点必须共享同一套 TLS 证书与用户凭据才能通信。在 Main Site 上运行 `kubectl get secrets` 确认你部署中的确切名称。
4. **部署 Replica Site：** 启动远端集群，但记得把它们的 Operator 设为 **"unmanaged" 模式**。这告诉节点去加入既有数据库，而不是试图创建一个新的。

```yaml
apiVersion: psmdb.percona.com/v1
kind: PerconaServerMongoDB
metadata:
  name: replica-cluster
spec:
  # ----------------------------------------------------
  # This tells the Operator NOT to start a new database,
  # but to join the existing one to prevent split-brain.
  # ----------------------------------------------------
  unmanaged: true
  multiCluster:
    enabled: true
    DNSSuffix: svc.clusterset.local
```

5. **完成副本集配置：** 更新 Main Site 上的 `cr-main.yaml`，把 Replica Site 的节点加为 `externalNodes`。其中两个节点作为投票成员加入，优先级较低；第三个作为非投票成员——这样可以在 Replica Site 失去连通性时防止脑裂。

```yaml
replsets:
- name: rs0
  size: 2
  externalNodes:
  - host: replica-cluster-rs0-0.psmdb.svc.clusterset.local
    votes: 1
    priority: 1
  - host: replica-cluster-rs0-1.psmdb.svc.clusterset.local
    votes: 0
    priority: 0
```

然后应用：`kubectl apply -f deploy/cr-main.yaml`。

在 Replica Site 上重复这一步，把 Main Site 的节点作为 `externalNodes` 加到 `cr-replica.yaml` 中。如果你想看完整配置，请查阅 [interconnect 指南](https://docs.percona.com/percona-operator-for-mongodb/replication-interconnect.html#add-the-replica-site-nodes-to-the-main-site)。

```yaml
replsets:
- name: rs0
  size: 2
  externalNodes:
  - host: main-cluster-rs0-0.psmdb.svc.clusterset.local
    votes: 1
    priority: 1
  - host: main-cluster-rs0-1.psmdb.svc.clusterset.local
    votes: 0
    priority: 0
```

这些步骤完成后，副本集就横跨两个集群，并准备好呈现下一节描述的故障切换行为。

> 💡 **译注**：注意第 5 步里两侧的 `votes` 加起来是 1+0+1+0 加上各自的 2 个本地成员，实际投票成员为 4 个——原文在此处的具体票数分配与 2+2+1 的 5 票模型并不完全对齐（第三个站点成员的 `externalNodes` 条目出现在前一段的示例里）。实践中最稳的做法是：以 `rs.status()` 输出的 `members` 与 `votes` 为准，逐个核对总票数是否为奇数、且没有任何两个站点能合起来独占多数，不要只依赖清单文件的直觉。

### 故障切换行为：选举过程

MongoDB 的副本集协议内建了故障检测与自动选主。如果 Primary 节点下线——无论是一个 Pod 崩溃还是一整个区域宕机——剩余节点会自动选出新的 Primary，无需任何 Operator 或人工介入。

回到我们的 2+2+1 配置。要保持在线，数据库需要严格多数（5 票中的 3 票）。如果 Cluster A 完全失效，Cluster B 的两个节点加上 Cluster C 的那个节点，正好给我们选出新 Primary 所需的 3 票。

在默认配置下，集群选出新 Primary 的耗时中位数通常不超过 12 秒；这包含了故障检测与完成选举的时间。在多区域部署中，跨集群网络延迟可能拉长这个窗口，因此你的应用连接逻辑应当包含**可重试写入**（retryable writes），以应对没有 Primary 的那一小段时间。如果你的延迟要求需要更快的检测，可以调整 `electionTimeoutMillis`。

{{< figure src="/images/posts/cncf/1547-multi-cluster-databases-on-kubernetes-architecture-and-deployment/03-failover.svg"
    caption="区域故障后的降级状态：Cluster B 的两个节点加第三地节点共 3 票，选出新 Primary 继续接受写入；但多数席位刚好用完，安全余量为零。" >}}

### 故障切换后的架构

区域故障之后，你的数据库仍然在工作，但它进入了一个"降级"（degraded）状态。这意味着它在运转，但资源比正常时更少。

- **新的 Primary：** Cluster B 中的一个节点被提升为新的领导者，并开始接受新数据。
- **冗余减少：** 你的数据库此刻运行在刚好满足多数所需的最少节点数上。在我们的 2+2+1 配置中，你正靠剩下的那 3 个成员维持生存。
- **容错能力下降：** 尽管你的应用挺过了 Cluster A 的崩溃，但你的安全缓冲已经彻底消失。***如果再丢失 Cluster B 中的一个节点，或者 Cluster C 的那个节点，数据库就会失去多数，并锁定在"只读"模式。***

副本集检测到了故障，举行了一次选举，并提升了一个新的 Primary——自动完成，无需人工介入。这就是 2+2+1 模式按其设计运行的样子。在后续文章中，我们会用混沌工程实验刻意给这套架构施加压力，以测量它在真实故障条件下的具体表现。

本文由 Percona Kubernetes 技术负责人 **Chetan Shivashankar** 审阅。

以下资源可以帮助你进一步了解这个主题。

- [Deploying Percona Operator for MongoDB Across GKE Clusters with MCS](https://www.percona.com/blog/deploying-percona-operator-for-mongodb-across-gke-clusters-with-mcs/)，作者 Ivan Groenewold
- [SIG Multicluster](https://multicluster.sigs.k8s.io/)
- [KEP-1645: Multi-Cluster Services API](https://github.com/kubernetes/enhancements/blob/master/keps/sig-multicluster/1645-multi-cluster-services-api/README.md)
- [Configuring multi-cluster Services](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/multi-cluster-services)

---

## 总结

- **单集群的风险不是"节点会挂"，而是"整个集群会挂"**：Kubernetes 的自愈全部发生在集群内部，区域故障与网络分区对它是超出设计边界的故障模式。跨集群不是性能优化，而是补齐这一层。
- **一个副本集，多个集群，一个权威**：跨集群投票要求所有节点同属一个 replica set，而这又要求只有一个 Operator 负责初始化。`unmanaged: true` 就是这条约束在配置层的体现——它把"谁有权创建数据库"这件事显式化了。
- **2+2+1 的算术必须自己算一遍**：任何偶数票数的布局，在网络分区时都会导致双方都无法达到多数，代价是"所有服务器都健康，但数据库停写"。把第 5 票放到第三地是唯一能兼顾两地对称与单边可用的方案。
- **真正危险的是故障切换之后那一刻**：新 Primary 选出、写入恢复，看起来已经恢复，但多数席位刚好用完。此时任何一个节点再失效就进入只读——这正是需要告警与容量预案的地方，而不是恢复日志里"已恢复"三个字。
- **应用侧必须配合**：12 秒的选举中位数意味着必须启用 retryable writes，否则写请求会在这段时间里直接失败。数据库的高可用设计不包括应用的容错，这两件事要分开做。
- **下一步是验证而非假设**：作者预告用混沌工程刻意制造故障。对多数团队来说这也是最省力的路径——先在测试集群里真断一次网，再决定生产要不要上这套架构。

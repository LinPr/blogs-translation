# 在 Kubernetes 上运行生产级 MongoDB

> 原文标题：Production deployment of MongoDB on Kubernetes
> 原文链接：https://www.cncf.io/blog/2024/03/14/production-deployment-of-mongodb-on-kubernetes/
> 发布日期：2024-03-14
> 原文作者：Sergey Pronin（Percona）

---

## 核心要点

- Percona 的结论：在 Kubernetes 上跑 MongoDB 不存在固有的性能损失——前提是 k8s 配置正确、硬件与虚拟机方案一致。
- 可用性三件套：用**副本集**做高可用、用 affinity/anti-affinity 把成员打散到不同节点甚至不同 AZ、必要时把节点扩到集群外做容灾。
- 生产库应使用**独立节点**；若必须与业务共享节点，则把 `requests` 与 `limits` 设为相等，拿到 Guaranteed QoS。
- 存储是数据库性能的关键：建议 SSD 高 IOPS，文件系统选 **XFS**（MongoDB 官方对 WiredTiger 明确推荐），StorageClass 需提前创建。
- 扩容分为纵向（加资源）与横向（加副本集节点，最多约 50 个，但只扩读）；要扩写就必须分片，每个 shard 本身是一个 StatefulSet 副本集。
- 备份策略要同时回答 RPO、RTO 与「备份放哪」：持续上传 oplog 换取 PITR，物理备份恢复约比逻辑备份快 5 倍，且必须跨 AZ/跨区域存放。

## 导读

这是一篇来自 Percona 的实践总结，回答的是那个被反复争论的问题：**有状态数据库到底能不能、该不该跑在 Kubernetes 上**。作者不是从理念出发，而是按「可用性 / 性能 / 安全」三个维度把生产环境的决策点逐条摊开：副本集与亲和性怎么摆、requests/limits 怎么设、StorageClass 与文件系统怎么选、什么时候必须上分片、备份的 RPO 与 RTO 各自由什么决定。读完你能拿到一份可以直接对照检查的清单，也能理解为什么「Kubernetes 上数据库慢」这个说法多半是配置问题而非平台问题。

---

*来自 Sergey Pronin（Percona）的成员投稿*

在加入 Percona 之前（差不多 4 年前），我是「Kubernetes 只适合无状态应用」以及 [12-factor 应用](https://12factor.net/)这套说法的坚定信徒。但有两颗北极星指引着 Percona 的领导层去证明事实并非如此：

1. Kubernetes 采用率的增长——这预示着它将成为平台构建者的默认选择，包括有状态应用。
2. 开源与无厂商锁定（no-vendor lock-in）的叙事——Percona 强力捍卫它，而 Kubernetes 天生提供它。你可以在任何云和本地运行你喜欢的编排器，拥有完全相同的 API。你拥有从一个云迁移到另一个云的完全自由。

这就是我开始做[面向数据库的 Kubernetes Operator](https://www.percona.com/software/percona-operators) 的由来。过去几年里，我们看到了数据库上 Kubernetes 的曲棍球杆式增长，不仅发生在 Percona，也发生在社区。DoKC——[Data on Kubernetes Community](https://dok.community/)——我们加入时参与者不到 100 人，而今天已经接近 5000 人。

MongoDB 是[目前最流行的](https://db-engines.com/en/ranking/document+store)文档数据库，而 Percona 恰好提供了源码可用的 Percona Server for MongoDB 以及配套的 Operator。Percona Operator for MongoDB 是 100% 开源的，自带各种生产级特性，对所有人免费。我们积累了关于用户和客户如何在 Kubernetes 上部署与管理 MongoDB 的大量知识。本文会分享在 Kubernetes 上运行生产级 MongoDB 的最佳实践与架构建议。我们会从三个维度来审视：**可用性、性能、安全**。

> 💡 **译注**：为什么这里反复强调「Operator」而不是「Helm Chart」？因为 Helm 只负责把资源对象渲染出来，声明式地「一次性创建」；而数据库的日常需求是持续调谐——主节点挂了要重新选主、成员数变了要增删 Pod、PVC 要按序绑定、升级要按副本集顺序滚动。这些「知道 MongoDB 语义」的动作只有 Operator 能做，它本质上是把 DBA 的 runbook 编码进了一个控制循环里。

## **Kubernetes 上的 MongoDB——入门**

尽管 MongoDB 是世界上最流行的数据库之一，但能在 Kubernetes 里运行它的方案并不多。我在[这篇博文](https://www.percona.com/blog/run-mongodb-in-kubernetes-solutions-pros-and-cons/)里考察了现有的各种选项。

MongoDB 是一个相当复杂的数据库，尤其是在涉及分片（sharding）、仲裁者（arbiter）和非投票成员（non-voting member）的时候。更别说多 Kubernetes 集群了。考虑到这种复杂性，显然需要好的工具来把部署和管理自动化。Operator 擅长消除重复劳动，把复杂应用在 Kubernetes 上的部署和管理完全自动化。用户在 Custom Resource 清单里声明期望状态，Operator 就把剩下的事自动做完：

{{< figure src="/images/posts/cncf/758-production-deployment-of-mongodb-on-kubernetes/01-operator-flow.svg"
    caption="Operator 的工作方式：用户只写 Custom Resource 里的期望状态，Operator 持续对比实际状态并收敛到 StatefulSet，最终由 StatefulSet 保证每个 mongod 一个 Pod 与一份 PVC。" >}}

## **可用性**

### **副本集**

首先，我们希望 MongoDB 是高可用的。这可以通过[*副本集*](https://www.mongodb.com/docs/manual/replication/)来实现——一组维护相同数据集的 mongod 进程。在 Kubernetes 里，单个 mongod 节点由一个容器（以及一个 Pod）表示，而副本集通常对应一个 [StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) 资源。

### **亲和性**

我们不希望副本集的各个节点落在同一个 Kubernetes Worker 节点上，因为那会变成单点故障。借助[亲和性与反亲和性（affinity and anti-affinity）](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/#affinity-and-anti-affinity)，可以定义各种约束，强制把它们调度到不同的 worker 节点甚至不同的可用区（AZ）。

把应用和数据库跑在各自独立的节点上可能也是明智的。我们经常看到的情况是：为数据库专门指定节点，尤其在产线环境。这种隔离对可用性和性能都有帮助，因为应用的流量尖峰不会干扰数据库的资源需求。

### **超越单个 Kubernetes 集群**

有时需要超出单个 Kubernetes 集群的范围。可能有多种原因：

1. 容灾（Disaster Recovery）要求
2. 数据的地理分布
3. 迁移

在 MongoDB 里，这可以通过向副本集加入更多节点来实现。这些节点完全可以位于 Kubernetes 之外，运行在虚拟机上或裸金属上。如果你想跨 2 个或更多 Kubernetes 集群运行并利用 Operator 的能力，那么使用 Percona Operator 时，你需要为每个集群各部署一个 operator。

## **性能**

需要理解的重要一点是：只要 k8s 配置正确且使用相同的硬件，相比虚拟机或普通服务器，在 Kubernetes 上并**不存在**性能退化。

### **计算资源**

Kubernetes 中的计算资源——CPU 和内存——通过 requests 与 limits 控制。Requests 是你认为应用需要多少资源，Kubernetes 用 requests 做调度决策——把 Pod 放到具备所需资源量的节点上。Limits 是硬性上限，对应 Linux 中的 cgroup 限制。

正如上面所建议的，我们推荐把生产数据库节点隔离在独立机器上。这样你的 limit 就等于整机的容量。

如果你决定让一个 worker 节点的资源与其他应用共享，那么强烈建议把 requests 设为与 limits 相等。这样你的 Pod 会获得[Guaranteed 服务质量等级](https://kubernetes.io/docs/tasks/configure-pod-container/quality-service-pod/#create-a-pod-that-gets-assigned-a-qos-class-of-guaranteed)（QoS class），性能也得到保证：

```
resources:
        requests:
          cpu: 2
          memory: 4G
        limits:
          cpu: 2
          memory: 4G
```

> 💡 **译注**：为什么 requests == limits 能「保证性能」？从调度器角度看，requests 决定 Pod 被放到哪台机器，limits 决定运行时 cgroup 的上限。若两者不等（比如 request 1 核、limit 4 核），节点会按 1 核去超卖，多个这样的 Pod 挤在同一台机器上时，一旦都冲到 4 核，CPU 节流（throttling）就会发生——数据库表现为延迟毛刺甚至选主抖动。设成相等，等于用「不可超卖」换取「延迟确定」，这在有状态负载上是笔划算的交易。

## **存储**

数据库性能严重依赖存储。Kubernetes 中的存储由 Container Storage Interface（CSI）管理，它为用户提供管理卷的各种资源与 API。主要资源是 [StorageClass](https://kubernetes.io/docs/concepts/storage/storage-classes/)——它提供了一种描述应用最终使用的所需存储的方式。Kubernetes 集群管理员可以在其中指定存储类型（io3、gp3 等）、IOPS、文件系统以及各种其他参数。[Persistent Volume](https://kubernetes.io/docs/concepts/storage/persistent-volumes/) 基于 Storage Class 中设置的参数创建。K8S Operator 会为 MongoDB 自动创建卷，但 StorageClass 是需要你提前创建好的。

存储参数的选择严重依赖你的 MongoDB 工作负载，但通常建议使用高 IOPS 的 SSD 支撑的存储。

#### **XFS**

[XFS](https://en.wikipedia.org/wiki/XFS) 是一种高性能的日志文件系统。按 MongoDB [文档](https://www.mongodb.com/docs/manual/administration/production-notes/#mongodb-on-linux)的说法：*"使用 WiredTiger 存储引擎时，强烈建议在数据承载节点上使用 XFS，以避免在 WiredTiger 下使用 EXT4 时可能出现的性能问题。"*

大多数 Container Storage Interface 允许用户在 StorageClass 资源中指定文件系统。指定之后，你就可以在 StatefulSet 或 Operator 的 Custom Resource 中引用它。下面的例子在由 AWS EBS CSI 管理、用于 EKS 的 storage class 中设置了 XFS 文件系统。

```
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: ebs-sc
provisioner: ebs.csi.aws.com
volumeBindingMode: WaitForFirstConsumer
parameters:
 csi.storage.k8s.io/fstype: xfs
...
```

#### **本地存储**

我们看到最常见的情况是：在 Kubernetes 里为有状态工作负载使用网络附加存储，例如 AWS EBS、Ceph 等方案。但 k8s 允许你使用 worker 节点自带的本地存储，比如 SSD NVMe。使用这些存储会给你的性能带来额外提升，同时还能降低云账单。

是否使用本地存储取决于你的成本策略与性能需求。本地存储也带来一些运维上的缺点，我在[这篇博文](https://www.percona.com/blog/percona-distribution-for-mongodb-operator-with-local-storage-and-openebs/)里写过。

### **扩缩容**

Kubernetes 中的扩缩容很直接，且被大多数 Operator 自动化：

- 纵向扩容——给容器和 worker 节点增加更多资源（requests 与 limits）
- 横向扩容——增加更多容器

纵向扩容可以一直做到机架里最大服务器的上限。横向扩容可以把副本集扩展到最多 50 个节点，但它只扩展读——所有写入仍然落在主节点上。这就引出了[分片](https://www.mongodb.com/docs/manual/sharding/)。

#### **分片**

简单来说，分片就是把你的数据集切分到多个副本集里。这让你可以近乎无限地横向扩展读和写。

从 Kubernetes 的视角看，每个 shard 都是一个由 StatefulSet 资源表示的副本集。Mongos 既可以是 Deployment 也可以是 StatefulSet——它充当查询路由器，通常完全无状态。Config Server 保存关于数据位置和集群配置的元数据，它是一个特殊的副本集，通常也是 StatefulSet。

借助 Operator（比如 Percona Operator for MongoDB），shard 会被自动创建与配置。

{{< figure src="/images/posts/cncf/758-production-deployment-of-mongodb-on-kubernetes/02-sharding-topology.svg"
    caption="分片集群拓扑：mongos 无状态地承接查询并按 shard key 路由，每个 shard 自身是一个 StatefulSet 副本集（写入落在其主节点），Config Servers 另存元数据。" >}}

## **安全**

### **加密**

数据是企业最有价值的资产之一。不惜一切代价保护它是巨大的责任。Percona Server for MongoDB 同时提供静态数据加密（data-at-rest）与传输加密（transport encryption）能力。对 Kubernetes 而言，Operator [暴露了](https://docs.percona.com/percona-operator-for-mongodb/TLS.html)各种参数让你控制这些行为。静态数据加密意味着你的数据是加密存储的，而传输加密关注的是用户（或应用）与 MongoDB 节点之间的流量。

关键要素是 Secret 资源。它包含证书颁发机构（CA）、证书本身以及用于加密数据的私钥。Operator 会自动生成自签证书，从而默认开启加密，但强烈建议使用由你自己的 CA 签署的证书，尤其是在涉及自定义域名时。

### **备份**

保护数据安全的另一个好方法是拥有强有力的备份策略。备份应当定期执行，恢复流程应当经过充分测试。在云原生世界里，把备份存到对象存储（S3、Azure Blob、GCS 等）是事实标准。制定备份策略时需要考虑多个因素：

#### **恢复点目标（RPO）**

备份中的数据应该有多新？要显著降低 RPO，请确保把 [oplog](https://www.mongodb.com/docs/manual/core/replica-set-oplog/) 持续上传到对象存储。这让你可以使用时间点恢复（Point-in-Time recovery），恢复到最近的某个时间点。Percona Operator 的备份由 Percona Backup for MongoDB 驱动，它允许你精细调整 oplog 的上传。

#### **恢复时间目标（RTO）**

你能多快从备份恢复？恢复一个 TB 级数据集可能需要时间。选项之一是利用物理备份能力。相比逻辑备份，物理备份的恢复[耗时少 5 倍](https://www.percona.com/blog/physical-backup-support-in-percona-backup-for-mongodb/)。Operator 已经把这些都自动化并处理好了。

#### **备份安全性**

强烈建议把备份存放在不同的可用区、不同的数据中心或不同的区域。公有云的区域级故障发生频率比我们想象的更高。这可能因为网络出口费用而更贵，但保证数据安全更重要。

{{< figure src="/images/posts/cncf/758-production-deployment-of-mongodb-on-kubernetes/03-backup-restore.svg"
    caption="备份与恢复链路：RPO 由 oplog 上传频率决定，RTO 由逻辑还是物理备份决定，而备份放在哪个区域决定了能否扛住区域性故障。" >}}

## **结论**

数据库管理的版图正在演进，而 Kubernetes 处在这场变革的最前沿，为像 MongoDB 这样的有状态应用提供了动态且可扩展的环境。Percona 对开源与无厂商锁定的坚持，恰好补足了 Kubernetes 的灵活性，使 Percona Operator for MongoDB 成为在 Kubernetes 上部署生产级 MongoDB 的理想方案。采纳上文所列的最佳实践——聚焦可用性、性能与安全——你就能在 Kubernetes 生态里释放 MongoDB 的全部潜力。Percona Operator 简化了复杂操作、自动化了部署，并确保你的 MongoDB 集群高可用、高性能且安全。无论你是在扩展业务规模、管理跨集群部署，还是通过加密与备份保证数据完整性，Percona Operator for MongoDB 都是为正面迎接这些挑战而设计的。

我从「怀疑有状态应用能否跑在 Kubernetes 上」到目睹 MongoDB 这类数据库在该平台上的曲棍球杆式增长，这段经历恰好说明了这种做法的可行性与战略优势。

我们鼓励你迈出 Kubernetes 之旅的下一步，试用这个 100% 开源的 [Percona Operator for MongoDB](https://www.percona.com/mongodb/software/percona-operator-for-mongodb)，探索它如何把你的 MongoDB 部署变成更易管理、更可扩展、更安全的运营。

---

## 总结

- **「Kubernetes 上数据库慢」通常是配置问题**：作者明确否认存在平台层面的性能损失，真正影响性能的是 requests/limits 设置、存储类型与文件系统选择。
- **可用性靠三件事叠加**：副本集解决进程级故障、反亲和性解决节点级故障、跨集群/跨 AZ 的额外节点解决区域级故障——每一层解决的是不同量级的失效。
- **`requests == limits` 是有状态负载的关键权衡**：牺牲一部分装箱率，换取 Guaranteed QoS 和确定的 CPU 调度，避免因超卖导致的节流毛刺。
- **扩容有明确的天花板**：副本集横向最多约 50 个节点且只扩读，写入永远落在主节点；要扩写只有分片一条路，而分片的代价是多出一层 mongos 与 Config Server 的运维面。
- **备份要回答三个问题**：能恢复到多近（RPO，靠 oplog 持续上传）、恢复要多久（RTO，物理备份约快 5 倍）、备份放在哪（跨 AZ/跨区域才能扛住区域性故障）。
- **易踩的坑**：StorageClass 必须先于 Operator 创建；自签证书默认开启但生产应换成自有 CA 签发，尤其是自定义域名场景。

一句话总结：把 Kubernetes 当成一台配置正确的机器来对待，MongoDB 的生产化问题就退化为「副本集摆放、QoS、存储、分片、备份」这五个可以逐项检查的工程决策。

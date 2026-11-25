# 如何在 Kubernetes 中为 TPR 集成 RollingUpdate 策略

> 原文标题：How to Integrate RollingUpdate Strategy for TPR in Kubernetes
> 原文链接：https://kubernetes.io/blog/2018/03/how-to-integrate-rollingupdate-strategy/
> 发布日期：2018-03-13

---

## 核心要点

- TPR（Third Party Resource，即后来的 CRD）本身**不支持滚动升级策略**，所以 WQ-RDS 只能把 StatefulSet 的 RollingUpdate 机制搬进自己的控制器。
- 关键手法是复用 **ControllerRevision**：像 git 一样记录每次 spec 变更的版本与顺序，比对后决定是否推进升级。
- 初始化阶段用 `Parallel` Pod 管理策略加速建集群（MySQL 分片不要求有序创建），升级阶段则用严格递减顺序。
- 与 StatefulSet 的差别在于：StatefulSet 是**重建** pod，WQ-RDS 是**原地更新**分片。
- 单分片故障时平均约 **35 秒**完成替换，且不丢数据；一次 8 分片的配置变更（`innodb_buffer_pool_size` 6GB → 7GB 并重启）耗时 **480 秒**。
- 滚动升级会遇到的真实风险：节点重启、MySQL 实例自行重启、人为误操作——自动化正是为了把这些变量关进笼子。

## 导读

无状态应用在 Kubernetes 上开箱即用，有状态的关系型数据库却要困难得多：每个实例的数据必须持久且独占，主从与分片角色必须区分，换节点时还不能丢数据。WQ-RDS 的做法是把 DBA 的领域知识编码进自定义资源与控制器，让 MySQL 分片集群像内置资源一样被管理。这篇 2018 年 3 月的文章以 MySQL sharding cluster 为例，重点讲了一件事：当 TPR 没有滚动升级能力时，怎么借 StatefulSet 的 ControllerRevision 机制把它补上。读完你能理解 revision 模型的运作方式、Parallel 与 OrderedReady 两种策略的取舍，以及为什么「原地更新」比「重建」更适合数据库。

---

用 Kubernetes 管理无状态应用（比如 web 应用和 API 服务）开箱即用，扩容也很容易。到目前为止，几乎所有关于 Kubernetes 的讨论都围绕微服务和无状态应用。

随着基于容器的微服务架构流行起来，部署和管理 RDBMS（关系型数据库管理系统）出现了强烈需求。RDBMS 需要经验丰富的数据库专业知识，才能在正确扩容、升级和重新配置的同时，避免数据丢失或不可用。

例如，MySQL（最流行的开源 RDBMS）需要把数据存进持久且为每个 MySQL 数据库独占的文件里。每个 MySQL 数据库需要彼此独立、互不相同；更复杂的是集群场景，需要把一个 MySQL 数据库与集群中的其他实例区分成不同角色，比如 master、slave 或 shard。在故障机器上替换数据库节点时，高可用与零数据丢失也很难做到。

借助强大的 Kubernetes API 扩展机制，我们可以把 RDBMS 领域知识编码成软件——命名为 WQ-RDS——让它像内置资源一样运行在 Kubernetes 之上。

WQ-RDS 利用 Kubernetes 的原生资源与控制器，交付了一系列企业级特性，并以显著更可靠的方式把建库、打补丁备份、搭建高可用集群等耗时的运维任务自动化。WQ-RDS 支持 Oracle 与 MySQL 的主流版本（后者兼容 MariaDB）。

下面演示如何管理一个 MySQL 分片集群。

### MySQL 分片集群

MySQL 分片集群是一种横向扩展的数据库架构。它基于哈希算法把数据分布到集群的所有分片上。分片对客户端完全透明：Proxy 可以连接集群里的任意分片，并直接把查询发到正确的分片。

每个分片对应一个 MySQL 实例。目前 WQ-RDS 最多支持 64 个分片。

下图示意 Proxy 与各分片的关系：

{{< figure src="/images/posts/kubernetes/198-how-to-integrate-rollingupdate-strategy/01-sharding-arch.svg"
    caption="分片集群组成：客户端只面对 Proxy，由它按 hash 把请求路由到 8 个分片；每个分片背后是一个 StatefulSet 加一个独立的 MySQL 实例。" >}}

所有分片都由 Kubernetes StatefulSet、Service、StorageClass、ConfigMap、Secret 和 MySQL 构成。WQ-RDS 管理整个分片集群的生命周期。分片集群的优势很明显：

- 横向扩展每秒查询数（QPS）与每秒事务数（TPS）
- 横向扩展存储容量：把数据分布到多个节点就能获得更多存储

### 创建一个 MySQL 分片集群

我们来创建一个包含 8 个分片的集群。

```
 kubectl create -f mysqlshardingcluster.yaml
```

接下来会创建一个包含 8 个分片的 MySQL 分片集群。

- TPR：MysqlCluster 与 MysqlDatabase

```
[root@k8s-master ~]# kubectl get mysqlcluster  

NAME             KIND

clustershard-c   MysqlCluster.v1.mysql.orain.com
```

从 clustershard-c0 到 clustershard-c7 的 MysqlDatabase 都属于 MysqlCluster clustershard-c。

```
[root@k8s-master ~]# kubectl get mysqldatabase  

NAME KIND  

clustershard-c0 MysqlDatabase.v1.mysql.orain.com  

clustershard-c1 MysqlDatabase.v1.mysql.orain.com  

clustershard-c2 MysqlDatabase.v1.mysql.orain.com  

clustershard-c3 MysqlDatabase.v1.mysql.orain.com  

clustershard-c4 MysqlDatabase.v1.mysql.orain.com  

clustershard-c5 MysqlDatabase.v1.mysql.orain.com  

clustershard-c6 MysqlDatabase.v1.mysql.orain.com  

clustershard-c7 MysqlDatabase.v1.mysql.orain.com
```

接下来看两个主要特性：高可用与 RollingUpdate 策略。

为了演示，我们先跑 sysbench 给集群制造一些负载。在这个例子里，QPS 指标由 MySQL exporter 产生，由 Prometheus 采集，并在 Grafana 中可视化。

### 特性：高可用

WQ-RDS 能处理 MySQL 实例崩溃，同时保护数据不丢失。

杀掉 clustershard-c0 之后，WQ-RDS 会检测到 clustershard-c0 不可用，并在可用机器上替换 clustershard-c0，平均耗时约 35 秒，同时保证零数据丢失。

### 特性：RollingUpdate 策略

MySQL 分片集群不仅带来强大的扩展性，也带来一定程度的维护复杂度。举例来说，当要更新 `innodb_buffer_pool_size` 这样的 MySQL 配置时，DBA 必须执行一串步骤：

1. 安排变更窗口。
2. 禁止客户端访问数据库 proxy。
3. 启动滚动升级。

滚动升级必须按顺序推进，是整个流程中要求最高的一步。除非前一个 MySQL 实例的更新已经运行并就绪，否则不能继续下一个。

4. 校验集群。
5. 允许客户端访问数据库 proxy。

滚动升级可能遇到的问题包括：

- 节点重启
- MySQL 实例重启
- 人为失误

而 WQ-RDS 让 DBA 可以自动完成滚动升级。

### Kubernetes 中的 StatefulSet RollingUpdate

Kubernetes 1.7 引入了一个重要特性：为 StatefulSet 增加自动更新能力，并支持包括滚动更新在内的一系列更新策略。

**注意：** 关于 [StatefulSet RollingUpdate](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/#rolling-updates) 的更多信息，请参阅 Kubernetes 文档。

因为 TPR（现在的 CRD）不支持滚动升级策略，我们需要把 RollingUpdate 策略集成进 WQ-RDS。幸运的是，[Kubernetes 仓库](https://github.com/kubernetes/kubernetes)是一座学习的宝库。在实现过程中，有几点值得分享：

- **MySQL 分片集群有变更时**：每个 StatefulSet 都有对应的 ControllerRevision，它记录所有 revision 数据与顺序（类似 git）。每当 StatefulSet 同步时，StatefulSet Controller 会先把自身 spec 与最新的对应 ControllerRevision 数据比对（类似 `git diff`）。若有变化，就生成一个新的 ControllerRevision，revision 号加 1。WQ-RDS 借用了这个流程：MySQL 分片集群对象也会在 ControllerRevision 中记录全部 revision 及顺序。
- **如何让 MySQL 分片集群达到请求的 replicas**：StatefulSet 支持两种 [Pod 管理策略](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/#rolling-updates)：`Parallel` 与 `OrderedReady`。因为 MySQL 分片集群的初始创建不要求有序，我们使用 `Parallel` 策略来加速集群初始化。
- **如何执行滚动升级**：StatefulSet 会按严格递减的顺序重建 pod。区别在于，WQ-RDS 是就地更新分片而不是重建它们。
- **RollingUpdate 结束时**：Kubernetes 会给出明确的终止信号。当集合中所有 Pod 都更新到 `updateRevision` 时，滚动更新完成：`status.currentRevision` 被设为 `updateRevision`，`updateRevision` 被置为空字符串；`status.currentReplicas` 被设为 `updateReplicas`，`updateReplicas` 被置为 0。

下图示意「严格递减」的具体顺序：

{{< figure src="/images/posts/kubernetes/198-how-to-integrate-rollingupdate-strategy/02-rolling-order.svg"
    caption="滚动顺序：从序号最大的分片开始，逐个递减、等待前一个就绪后才推进；区别在于 WQ-RDS 是就地更新分片，而不是重建 pod。" >}}

### WQ-RDS 中的 Controller revision

revision 信息存放在 `MysqlCluster.Status` 中，与 `Statefulset.Status` 没有区别。

```
[root@k8s-master ~]# kubectl get mysqlcluster -o yaml clustershard-c
apiVersion: v1
items:
- apiVersion: mysql.orain.com/v1
  kind: MysqlCluster
  metadata:
    creationTimestamp: 2017-10-20T08:19:41Z
    labels:
      AppName: clustershard-crm
      Createdby: orain.com
      DBType: MySQL
    name: clustershard-c
    namespace: default
    resourceVersion: "415852"
    uid: 6bb089bb-b56f-11e7-ae02-525400e717a6
  spec:
    dbresourcespec:
      limitedcpu: 1200m
      limitedmemory: 400Mi
      requestcpu: 1000m
      requestmemory: 400Mi
  status:
    currentReplicas: 8
    currentRevision: clustershard-c-648d878965
    replicas: 8
    updateRevision: clustershard-c-648d878965
kind: List
```

> 💡 **译注**：为什么非要复用 ControllerRevision，而不是自己在 TPR 里记一个 `version` 字段？因为这套机制解决的正是「多副本如何知道彼此是否已经更新完」的问题：`currentRevision` 是当前多数副本所在的版本，`updateRevision` 是目标版本，控制器只要看这两个值是否相等，就知道升级有没有收敛。这也解释了为什么结束时 `updateRevision` 要被置空——它不能继续留在状态里，否则下一轮比较会误判。自己造一套等价状态机并不难，难的是让它和 Kubernetes 的并发模型（多 controller 同时 watch、事件可能乱序）对齐。

### 示例：执行一次滚动升级

最后，我们把 `clustershard-c` 的配置 `innodb_buffer_pool_size` 从 6GB 改成 7GB 并重启。

整个过程耗时 480 秒。

升级以单调递减的方式进行。

### 结论

RollingUpgrade 对数据库管理员很有意义，它提供了更高效的数据库运维方式。

---

## 总结

1. **TPR 时代扩展能力有限，得靠「借」**。TPR 只提供存储与 API 扩展，没有内置的控制器语义，所以滚动升级这类状态机只能由自定义控制器自己实现；WQ-RDS 选择抄 StatefulSet 的实现，是最省力也最不容易出错的做法。
2. **ControllerRevision 的本质是「带顺序的 spec 快照」**。它记录数据和顺序，让控制器能做 diff 并判断收敛，这与 git 的提交历史是同一类思路——只不过比对对象是声明式 spec。
3. **同一套更新机制，初始化和升级用不同策略**。初次建集群用 `Parallel` 换速度，升级必须按序以保证数据安全。把两件事分开配置，是这类有状态控制器的常见设计。
4. **原地更新是数据库场景的关键差异**。重建 pod 意味着重新走一遍卷挂载与实例启动，风险窗口更大；WQ-RDS 只更新分片，把中断面缩到最小。
5. **35 秒与 480 秒这两个数字值得记住**，它们分别是「单实例故障替换」和「8 分片配置变更」的量级，可以用来判断自动化是否真的值得做——手工执行同样的步骤只会更慢，且更容易出错。

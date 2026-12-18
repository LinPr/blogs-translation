# StatefulSet：在 Kubernetes 中轻松运行与伸缩有状态应用

> 原文标题：StatefulSet: Run and Scale Stateful Applications Easily in Kubernetes
> 原文链接：https://kubernetes.io/blog/2016/12/statefulset-run-scale-stateful-applications-in-kubernetes/
> 发布日期：2016-12-20
> 原文作者：Kenneth Owens（Google）、Eric Tune（Google）

---

## 核心要点

- StatefulSet 在 1.5 从 PetSet 更名为 StatefulSet 并进入 beta，API 对象没有大改，只新增了「每个序号最多一个 Pod」的语义。
- 它提供的原语是四项：有序部署、有序终止、唯一网络名、持久稳定存储——够支撑多数容器化有状态工作负载，但官方不宣称 100% 完成。
- 官方建议现阶段只配**远程存储**使用：节点故障后 Pod 可以被重新调度，数据仍在；代价是要接受网络存储的性能损失。
- 不是所有存储应用都该搬上 Kubernetes：先问四个问题——能否用远程存储、是否真的需要伸缩、可预测性能有多重要、是否需要专用硬件。
- ZooKeeper 完整示例展示了身份如何贯穿始终：Pod 序号 → hostname → `myid`（序号 + 1）→ `server.N=zk-N.zk-headless...` 配置，从而构成一致的 ensemble。
- 免疫单节点故障要用 `PodAntiAffinity`，免疫计划内维护要用 `PodDisruptionBudget`（示例里 `zk-budget` 为 `MIN-AVAILABLE=2`、`ALLOWED-DISRUPTIONS=1`）。

## 导读

这篇文章是 StatefulSet 进入 beta 时的设计说明，重点不在 API 长什么样，而在「什么情况下不该用它」。作者先坦白 StatefulSet 的边界：远程存储的性能代价、还不支持网络与存储 I/O 隔离、没有滚动更新。然后用 ZooKeeper 走了一遍完整流程——有序创建、身份与 hostname/`myid` 的对应关系、有序销毁、重建后数据仍在、用反亲和性与 disruption budget 免疫节点故障与计划维护。最后交代路线图与「forkable」的设计哲学，以及 operator 与通用控制器之间的取舍。读完你应当能回答：我的存储应用到底该不该放进 StatefulSet。

---

***编者按：**本文是关于 Kubernetes 1.5 新特性的[系列深度文章](https://kubernetes.io/blog/2016/12/five-days-of-kubernetes-1-5/)之一。*

在最新版本 [Kubernetes 1.5](https://kubernetes.io/blog/2016/12/kubernetes-1-5-supporting-production-workloads/) 中，我们把原名为 PetSet 的特性以 [StatefulSet](https://kubernetes.io/docs/concepts/abstractions/controllers/statefulsets/) 的名字推进到 beta。API 对象除了社区选定的名字之外没有大的改动，但我们为集合中 Pod 的部署增加了「每个序号最多一个 Pod」的语义。加上有序部署、有序终止、唯一的网络名和持久稳定的存储，我们认为这已经是一套足以支撑许多容器化有状态工作负载的正确原语。我们并不宣称这个特性 100% 完成（毕竟它是软件），但我们相信它在当前形态下是有用的，并且可以在走向最终 GA 的过程中以向后兼容的方式扩展 API。

**什么时候 StatefulSet 是我的存储应用的正确选择？**

[Deployments](https://kubernetes.io/docs/user-guide/deployments/) 和 [ReplicaSets](https://kubernetes.io/docs/user-guide/replicasets/) 是在 Kubernetes 上运行应用无状态副本的好办法，但它们的语义并不真正适合部署有状态应用。StatefulSet 的目的是提供一个语义正确的控制器，用来部署范围广泛的有状态工作负载。然而，把你的存储应用搬到 Kubernetes 上并不总是正确的选择。在你全力投入「存储层与编排框架收敛」之前，应该先问自己几个问题。

**你的应用能使用远程存储运行，还是必须依赖本地存储介质？**

目前我们建议 StatefulSet 配合远程存储使用。因此，你必须准备好容忍网络附加存储带来的性能影响。即便使用存储优化型实例，你也不太可能获得与本地直连固态存储介质相同的性能。在你的云上，网络附加存储的性能能否让你的存储应用满足其 SLA？如果可以，那么在 StatefulSet 中运行你的应用会从自动化角度带来很有吸引力的收益：如果运行存储应用的节点故障，承载该应用的 Pod 可以被重新调度到另一个节点，而由于它使用的是网络附加存储，重新调度后数据依然可用。

**你需要伸缩你的存储应用吗？**

你希望通过在 StatefulSet 中运行应用获得什么收益？你的存储应用是整个组织独一份的单实例吗？伸缩存储应用真的是你面临的问题吗？如果你只有少量存储应用实例，它们已经成功满足了组织的需求，而且这些需求没有快速增长，那你已经处在局部最优了。

但如果你有一个微服务生态，或者你经常要批量开出包含存储应用的新服务「脚印」（footprint），那么你可能会从自动化与整合中受益。如果你已经在用 Kubernetes 管理生态中的无状态层，就应该考虑用同一套基础设施来管理存储应用。

**可预测的性能有多重要？**

Kubernetes 目前还不支持跨容器的网络或存储 I/O 隔离。把存储应用与吵闹的邻居放在一起，会降低应用能处理的 QPS。你可以通过把承载存储应用的 Pod 调度为节点上唯一的租户（从而给它一台专用机器）来缓解，或者用 Pod 反亲和性规则隔离会争抢网络或磁盘的 Pod，但这意味着你必须主动识别并缓解热点。

如果从存储应用中榨出绝对最大 QPS 不是你的首要关切，如果你愿意且有能力缓解热点以确保存储应用满足其 SLA，并且你的首要关切是能轻松开出新的「脚印」（服务或服务的集合）、伸缩它们、灵活地重新分配资源，那么 Kubernetes 与 StatefulSet 可能就是解决这些问题的正确方案。

**你的应用需要专用硬件或特定实例类型吗？**

如果你把存储应用跑在高端硬件或超大规格实例上，而其他工作负载跑在通用硬件或更小、更便宜的镜像上，你可能并不想要一个异构集群。如果你能为所有类型的应用统一到单一实例规格，那么你可能会从 Kubernetes 带来的灵活资源再分配与整合中受益。

**一个实际例子 —— ZooKeeper**

[ZooKeeper](https://zookeeper.apache.org/doc/current/) 是 StatefulSet 的一个有意思的用例，原因有两个。第一，它证明了 StatefulSet 可以用来在 Kubernetes 上运行一个分布式的、强一致的存储应用。第二，它是在 Kubernetes 上运行 [Apache Hadoop](http://hadoop.apache.org/) 和 [Apache Kafka](https://kafka.apache.org/) 这类工作负载的前置条件。Kubernetes 文档里有一份在 Kubernetes 上部署 ZooKeeper ensemble 的[深度教程](https://kubernetes.io/docs/tutorials/stateful-application/zookeeper/)，下面我们概述其中几个关键特性。

**创建一个 ZooKeeper ensemble**
创建 ensemble 就像用 [kubectl create](https://kubernetes.io/docs/reference/generated/kubectl/kubectl-commands#create) 生成 manifest 中定义的对象一样简单。

```
$ kubectl create -f http://k8s.io/docs/tutorials/stateful-application/zookeeper.yaml

service "zk-headless" created

configmap "zk-config" created

poddisruptionbudget "zk-budget" created

statefulset "zk" created
```

当你创建 manifest 后，StatefulSet 控制器会按序号逐个创建 Pod，并等待每一个进入 Running 且 Ready 之后才创建它的后继。

```
$ kubectl get -w -l app=zk

NAME      READY     STATUS    RESTARTS   AGE

zk-0      0/1       Pending   0          0s

zk-0      0/1       Pending   0         0s

zk-0      0/1       Pending   0         7s

zk-0      0/1       ContainerCreating   0         7s

zk-0      0/1       Running   0         38s

zk-0      1/1       Running   0         58s

zk-1      0/1       Pending   0         1s

zk-1      0/1       Pending   0         1s

zk-1      0/1       ContainerCreating   0         1s

zk-1      0/1       Running   0         33s

zk-1      1/1       Running   0         51s

zk-2      0/1       Pending   0         0s

zk-2      0/1       Pending   0         0s

zk-2      0/1       ContainerCreating   0         0s

zk-2      0/1       Running   0         25s

zk-2      1/1       Running   0         40s
```

这个先后顺序是理解 StatefulSet 的关键，下图把它画出来：

![有序创建：zk-0 进入 Running 且 Ready 后才创建 zk-1，依此类推；Pod 的序号同时决定了 myid 与 DNS 名，这正是「稳定身份」的含义。](/images/posts/kubernetes/133-statefulset-run-scale-stateful-applications-in-kubernetes/01-ordered-create.svg)

查看 StatefulSet 中每个 Pod 的 hostname，可以看到 Pod 的 hostname 里也包含它的序号。

```
$ for i in 0 1 2; do kubectl exec zk-$i -- hostname; done

zk-0

zk-1

zk-2
```

ZooKeeper 把一个服务器的唯一标识保存在一个名为 `myid` 的文件里。用于 ZooKeeper 服务器的标识就是自然数。对 ensemble 中的服务器来说，`myid` 文件的内容由「从 Pod hostname 中提取的序号加一」填充得到。

```
$ for i in 0 1 2; do echo "myid zk-$i";kubectl exec zk-$i -- cat /var/lib/zookeeper/data/myid; done

myid zk-0

1

myid zk-1

2

myid zk-2

3
```

每个 Pod 都有一个基于其 hostname 和由 `zk-headless` Headless Service 所管辖网络域的唯一网络地址。

```
$  for i in 0 1 2; do kubectl exec zk-$i -- hostname -f; done

zk-0.zk-headless.default.svc.cluster.local

zk-1.zk-headless.default.svc.cluster.local

zk-2.zk-headless.default.svc.cluster.local
```

唯一的 Pod 序号加上唯一的网络地址，使你可以在 ZooKeeper 服务器的配置文件里写入一致的 ensemble 成员列表。

```
$  kubectl exec zk-0 -- cat /opt/zookeeper/conf/zoo.cfg

clientPort=2181

dataDir=/var/lib/zookeeper/data

dataLogDir=/var/lib/zookeeper/log

tickTime=2000

initLimit=10

syncLimit=2000

maxClientCnxns=60

minSessionTimeout= 4000

maxSessionTimeout= 40000

autopurge.snapRetainCount=3

autopurge.purgeInteval=1

server.1=zk-0.zk-headless.default.svc.cluster.local:2888:3888

server.2=zk-1.zk-headless.default.svc.cluster.local:2888:3888

server.3=zk-2.zk-headless.default.svc.cluster.local:2888:3888
```

StatefulSet 让你以一致且可复现的方式部署 ZooKeeper。你不会创建出两个 id 相同的服务器，服务器之间可以经由稳定的网络地址互相发现，而且因为 ensemble 的成员列表一致，它们可以完成 leader 选举并复制写入。

验证 ensemble 是否工作的最简单方式，是往一个服务器写入值，再从另一个服务器读出来。你可以用 ZooKeeper 发行版自带的 `zkCli.sh` 脚本创建一个包含数据的 ZNode。

```
$  kubectl exec zk-0 zkCli.sh create /hello world

...

WATCHER::

WatchedEvent state:SyncConnected type:None path:null

Created /hello
```

你可以用同一个脚本从 ensemble 中的另一个服务器读取这些数据。

```
$  kubectl exec zk-1 zkCli.sh get /hello

...

WATCHER::

WatchedEvent state:SyncConnected type:None path:null

world

...
```

你可以通过删除 zk 这个 StatefulSet 把 ensemble 拆掉。

```
$  kubectl delete statefulset zk

statefulset "zk" deleted
```

级联删除会按 Pod 序号的逆序销毁 StatefulSet 中的每个 Pod，并等待每一个完全终止后才终止它的前一个。

```
$  kubectl get pods -w -l app=zk

NAME      READY     STATUS    RESTARTS   AGE

zk-0      1/1       Running   0          14m

zk-1      1/1       Running   0          13m

zk-2      1/1       Running   0          12m

NAME      READY     STATUS        RESTARTS   AGE

zk-2      1/1       Terminating   0          12m

zk-1      1/1       Terminating   0         13m

zk-0      1/1       Terminating   0         14m

zk-2      0/1       Terminating   0         13m

zk-2      0/1       Terminating   0         13m

zk-2      0/1       Terminating   0         13m

zk-1      0/1       Terminating   0         14m

zk-1      0/1       Terminating   0         14m

zk-1      0/1       Terminating   0         14m

zk-0      0/1       Terminating   0         15m

zk-0      0/1       Terminating   0         15m

zk-0      0/1       Terminating   0         15m
```

你可以用 [kubectl apply](https://kubernetes.io/docs/reference/generated/kubectl/kubectl-commands#apply) 重新创建 zk 这个 StatefulSet，重新部署 ensemble。

```
$  kubectl apply -f http://k8s.io/docs/tutorials/stateful-application/zookeeper.yaml

service "zk-headless" configured

configmap "zk-config" configured

statefulset "zk" created
```

如果你用 `zkCli.sh` 脚本去取删除 StatefulSet 之前写入的值，你会发现 ensemble 依然在提供这份数据。

```
$  kubectl exec zk-2 zkCli.sh get /hello

...

WATCHER::

WatchedEvent state:SyncConnected type:None path:null

world

...
```

StatefulSet 保证了：即便 StatefulSet 中的所有 Pod 都被销毁，当它们被重新调度后，ZooKeeper ensemble 仍能选出新的 leader 并继续处理请求。

**容忍节点故障**

ZooKeeper 把它的状态机复制到 ensemble 中不同的服务器上，目的正是为了容忍节点故障。默认情况下，Kubernetes Scheduler 可能把 zk 这个 StatefulSet 中的多个 Pod 部署到同一个节点上。如果 zk-0 和 zk-1 被部署在同一个节点，而该节点故障，ZooKeeper ensemble 就无法形成 quorum 来提交写入，ZooKeeper 服务会中断，直到其中一个 Pod 能被重新调度。

你应该始终为集群中的关键进程预留余量容量；如果你这么做了，在这个例子里 Kubernetes Scheduler 会把 Pod 重新调度到另一个节点，中断会很短暂。

如果你的服务 SLA 不允许因单个节点故障而产生哪怕短暂的中断，你就应该使用 [PodAntiAffinity](https://kubernetes.io/docs/user-guide/node-selection/) 注解。用于创建这个 ensemble 的 manifest 里就包含这样的注解，它告诉 Kubernetes Scheduler 不要把 zk 这个 StatefulSet 中多于一个 Pod 放在同一节点上。

**容忍计划内维护**

用于创建 ZooKeeper ensemble 的 manifest 还会创建一个 [PodDisruptionBudget](https://kubernetes.io/docs/admin/disruptions/)，名为 `zk-budget`。`zk-budget` 告诉 Kubernetes 该服务能容忍的 disruption（不健康 Pod）上限。

```
 {

              "podAntiAffinity": {

                "requiredDuringSchedulingRequiredDuringExecution": [{

                  "labelSelector": {

                    "matchExpressions": [{

                      "key": "app",

                      "operator": "In",

                      "values": ["zk-headless"]

                    }]

                  },

                  "topologyKey": "kubernetes.io/hostname"

                }]

              }

            }

}
```

```
$ kubectl get poddisruptionbudget zk-budget

NAME        MIN-AVAILABLE   ALLOWED-DISRUPTIONS   AGE

zk-budget   2               1                     2h
```

`zk-budget` 表明 ensemble 至少要有两个成员可用，ensemble 才算健康。如果你在把节点下线之前尝试 drain 它，而 drain 会终止某个违反该 budget 的 Pod，那么 drain 操作会失败。如果你用 [kubectl drain](https://kubernetes.io/docs/reference/generated/kubectl/kubectl-commands#drain) 配合 PodDisruptionBudget，在维护或退役之前 cordon 节点并驱逐所有 Pod，就能确保这个过程对有状态应用不具有破坏性。

> 💡 **译注**：为什么这两件事必须分开做？反亲和性解决的是「意外」——节点猝死的瞬间，两个成员不会一起消失；disruption budget 解决的是「故意」——维护时你明确要驱逐 Pod，Kubernetes 需要一个数字来阻止你一次驱逐太多。前者是调度约束，只在 Pod 首次放置时生效；后者是 API 对象，在驱逐请求发生时被 `kubectl drain` 检查。ZooKeeper 这类 quorum 系统两者都需要：只有反亲和性，节点还能一个一个被维护掉；只有 budget，一次硬件故障仍可能同时带走两个成员。

**展望未来**

随着 Kubernetes 开发走向 GA，我们在看用户提出的一长串建议。如果你想深入了解我们的待办列表，可以看[带 stateful 标签的 GitHub issue](https://github.com/kubernetes/kubernetes/labels/area%2Fstateful-apps)。不过，由于最终形成的 API 会难以理解，我们并不期望实现所有这些特性请求。有些请求——比如支持滚动更新、与节点升级更好地集成、以及使用快速的本地存储——会让大多数类型的有状态应用受益，我们预计会优先处理它们。StatefulSet 的意图是能「良好地运行大量应用」，而不是「完美地运行所有应用」。基于这一考虑，我们避免用隐藏机制或不可访问的特性来实现 StatefulSet。任何人都可以写一个行为与 StatefulSet 类似的控制器。我们把这称为「让它可 fork（making it forkable）」。

接下来一年，我们预计许多流行的存储应用都会各自拥有社区支持的专用控制器或 [operator](https://coreos.com/blog/introducing-operators.html)。我们已经听说有人在为 etcd、Redis 和 ZooKeeper 写自定义控制器。我们预计自己也会再写一些，并支持社区开发其他的。

来自 CoreOS 的 [etcd](https://coreos.com/blog/introducing-the-etcd-operator.html) 和 [Prometheus](https://coreos.com/blog/the-prometheus-operator.html) 的 Operator，展示了一种在 Kubernetes 上运行有状态应用的方法，它提供的自动化与集成程度超出了仅靠 StatefulSet 所能达到的水平。另一方面，使用 StatefulSet 或 Deployment 这样的通用控制器，意味着只需理解一个配置对象就能管理范围广泛的应用。我们认为 Kubernetes 用户会乐于拥有这两种方案之间的选择。

**开始使用**

- [下载](http://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 Twitter 关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

---

## 总结

- StatefulSet 的价值在于把「身份」变成可依赖的契约：序号、hostname、DNS 名、存储卷一一对应，应用因此可以像在静态机器上一样配置自己。
- 它刻意不做的事情同样重要：不支持滚动更新、不做网络与存储 I/O 隔离、不假设本地盘——这些边界决定了它适合什么场景。
- 有序是有代价的：创建和删除都是串行的，一次扩缩容的耗时随副本数线性增长，大规模 ensemble 的启动时间要按分钟量级预估。
- 反亲和性与 PodDisruptionBudget 解决的是两类不同故障（意外 vs. 故意），quorum 类应用两者都必须配。
- 「forkable」是这套设计的取舍：宁可 API 简单可复制，也不通过隐藏机制追求对所有应用都完美；需要更强自动化时应转向 operator。
- 一句话：StatefulSet 提供的是正确性的地基，而不是运维自动化的全部。

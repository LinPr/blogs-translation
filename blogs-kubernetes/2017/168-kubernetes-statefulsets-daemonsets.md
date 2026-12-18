# Kubernetes StatefulSet 与 DaemonSet 更新详解

> 原文标题：Kubernetes StatefulSets & DaemonSets Updates
> 原文链接：https://kubernetes.io/blog/2017/09/kubernetes-statefulsets-daemonsets/
> 发布日期：2017-09-27
> 原文作者：Janet Kuo（Google）、Kenneth Owens

---

## 核心要点

- DaemonSet 在 1.6 获得 RollingUpdate，1.7 补齐修订历史与回滚能力；StatefulSet 的 RollingUpdate 与历史记录则在 1.7 落地。
- StatefulSet 的滚动更新按序号**从大到小**逐个进行，前一个 Pod 进入 Running 且 Ready 之后才开始动下一个。
- `podManagementPolicy: Parallel` 让 Pod 并行创建与终止，适合 ZooKeeper、Kafka 这类不要求有序启动的有状态系统。
- RollingUpdate 的 `partition` 字段是分阶段发布的核心开关：只有序号 ≥ partition 的 Pod 会被更新，可用于金丝雀与线性 / 指数式放量。
- 更新失败时滚动会停住（例如镜像拉不下来），坏配置最多只影响一个节点，不会继续扩散。
- DaemonSet 的回滚本质是「向前滚」：回滚后新版本成为新修订号（如 revision 2 → revision 4），历史中旧的修订号被移除。

## 导读

这篇文章是 Kubernetes 1.7 时期对 DaemonSet 与 StatefulSet 两个 API 对象更新能力的系统性说明，作者用一套 ZooKeeper + Kafka 的 StatefulSet 和一个 Prometheus node exporter 的 DaemonSet 把概念逐个跑通。它真正要回答的是「有状态应用怎么做发布」：为什么滚动更新必须有顺序、`partition` 怎样把一次全量更新切成可控的批次、更新卡住时会发生什么、以及为什么 DaemonSet 的回滚不是撤销而是再滚一次。读完你应当能独立写出带金丝雀与分阶段放量的 StatefulSet 发布流程，并知道 `kubectl rollout history` / `undo` 在两个控制器上的差异。

---

本文讨论 Kubernetes 中 [DaemonSet](https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/) 与 [StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) 这两个 API 对象近期的更新。我们会用 Apache ZooKeeper 与 Apache Kafka 的 StatefulSet、以及一个 Prometheus node exporter 的 DaemonSet 来逐一探索这些特性。

在 Kubernetes 1.6 中，我们为 DaemonSet API 对象新增了 [RollingUpdate](https://kubernetes.io/docs/tasks/manage-daemon/update-daemon-set/) 更新策略。用 RollingUpdate 策略配置 DaemonSet 后，当 DaemonSet 的 `spec.template` 被更新时，DaemonSet 控制器会对 DaemonSet 中的 Pod 执行自动化的滚动更新。

在 Kubernetes 1.7 中，我们增强了 DaemonSet 控制器，让它能够追踪 DaemonSet 的 PodTemplateSpec 修订历史。这使得 DaemonSet 控制器可以回滚一次更新。我们还为 [StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) API 对象新增了 [RollingUpdate](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/#update-strategies) 策略，并为 StatefulSet 控制器实现了修订历史追踪。此外，我们新增了 [Parallel](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/#parallel-pod-management) Pod 管理策略，以支持那些要求 Pod 具有唯一身份、但不要求 Pod 有序创建与终止的有状态应用。

## StatefulSet 滚动更新与 Pod 管理策略

首先，我们通过部署一个 ZooKeeper 集群和一个 Kafka 集群，来演示如何使用 StatefulSet 的滚动更新与 Pod 管理策略。

### 前置条件

要跟着操作，你需要一个 Kubernetes 1.7 集群，且至少有 3 个可调度节点。每个节点需要 1 CPU 与 2 GiB 可用内存。你还需要一个动态 provisioner，让 StatefulSet 控制器能够供给 6 个各 10 GiB 的持久卷（PV）；或者在部署 ZooKeeper 集群与 Kafka 集群之前手动创建这些 PV。

### 部署 ZooKeeper 集群

Apache ZooKeeper 是一个强一致的分布式系统，被其他分布式系统用于集群协调与配置管理。

注意：你可以用这份 [zookeeper_mini.yaml](https://kow3ns.github.io/kubernetes-zookeeper/manifests/zookeeper_mini.yaml) manifest 创建一个 ZooKeeper 集群。关于在 Kubernetes 上运行 ZooKeeper 集群的更多内容请看[这里](https://kow3ns.github.io/kubernetes-zookeeper/)，关于该 manifest 及其内容的更深入说明见[此处](https://kow3ns.github.io/kubernetes-zookeeper/manifests/)。

应用这份 manifest 后，你会看到类似下面的输出。

```
$ kubectl apply -f zookeeper_mini.yaml
service "zk-hs" created
service "zk-cs" created
poddisruptionbudget "zk-pdb" created
statefulset "zk" created
```

这份 manifest 用 StatefulSet `zk` 创建了一个包含三台 ZooKeeper 服务器的集群；用无头 Service `zk-hs` 控制集群的域名；用 Service `zk-cs` 让客户端连接到已就绪的 ZooKeeper 实例；并用 PodDisruptionBudget `zk-pdb` 允许一次计划内中断。（注意这个集群适合演示用途，其规格并不适合生产环境。）

如果你在另一个终端里用 `kubectl get` 观察 Pod 的创建过程，会看到与 [OrderedReady](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/#orderedready-pod-management) 策略（实现 StatefulSet 完整保证的默认策略）不同：`zk` StatefulSet 中的所有 Pod 是并行创建的。

```
$ kubectl get po -lapp=zk -w
NAME      READY     STATUS              RESTARTS   AGE
zk-0      0/1       Pending             0          0s
zk-0      0/1       Pending             0          0s
zk-1      0/1       Pending             0          0s
zk-1      0/1       Pending             0          0s
zk-0      0/1       ContainerCreating   0          0s
zk-2      0/1       Pending             0          0s
zk-1      0/1       ContainerCreating   0          0s
zk-2      0/1       Pending             0          0s
zk-2      0/1       ContainerCreating   0          0s
zk-0      0/1       Running             0          10s
zk-2      0/1       Running             0          11s
zk-1      0/1       Running             0          19s
zk-0      1/1       Running             0          20s
zk-1      1/1       Running             0          30s
zk-2      1/1       Running             0          30s
```

这是因为 `zookeeper_mini.yaml` 把 StatefulSet 的 `podManagementPolicy` 设成了 `Parallel`。

```
apiVersion: apps/v1beta1
kind: StatefulSet
metadata:
   name: zk
spec:
   serviceName: zk-hs
   replicas: 3
   updateStrategy:
       type: RollingUpdate
   podManagementPolicy: Parallel
 ...
```

许多分布式系统（例如 ZooKeeper）并不要求其进程有序创建与终止。你可以用 Parallel Pod 管理策略来加速管理这类系统的 StatefulSet 的创建与删除。注意，使用 Parallel Pod 管理时，StatefulSet 控制器在创建某个 Pod 失败时不会阻塞。而当 StatefulSet 的 `podManagementPolicy` 设为 `OrderedReady` 时，才会执行有序、串行的 Pod 创建与终止。

### 部署 Kafka 集群

Apache Kafka 是一个流行的分布式流式平台。Kafka producer 把数据写入分区主题（partitioned topic），这些数据按可配置的副本因子存储在 broker 集群上。consumer 则从 broker 上存储的分区中消费已生产的数据。

注意：manifest 内容的细节见[此处](https://kow3ns.github.io/kubernetes-kafka/manifests/)。关于在 Kubernetes 上运行 Kafka 集群的更多内容见[这里](https://kow3ns.github.io/kubernetes-kafka/)。

要创建一个集群，你只需下载并应用 [kafka_mini.yaml](https://kow3ns.github.io/kubernetes-kafka/manifests/kafka_mini.yaml) manifest。应用之后，你会看到类似下面的输出：

```
$ kubectl apply -f kafka_mini.yaml
service "kafka-hs" created
poddisruptionbudget "kafka-pdb" created
statefulset "kafka" created
```

这份 manifest 用 StatefulSet `kafka` 创建了一个三 broker 的集群；用无头 Service `kafka-hs` 控制 broker 的域名；并用 PodDisruptionBudget `kafka-pdb` 允许一次计划内中断。这些 broker 被配置为通过 `zk-cs` Service 连接我们前面创建的 ZooKeeper 集群。和上面部署的 ZooKeeper 集群一样，这个 Kafka 集群适合演示用途，但规格大概不适合生产环境。

如果你观察 Pod 的创建过程，会注意到与前面创建的 ZooKeeper 集群相似，这个 Kafka 集群同样使用 Parallel `podManagementPolicy`。

```
$ kubectl get po -lapp=kafka -w
NAME      READY     STATUS              RESTARTS   AGE
kafka-0   0/1       Pending             0          0s
kafka-0   0/1       Pending             0          0s
kafka-1   0/1       Pending             0          0s
kafka-1   0/1       Pending             0          0s
kafka-2   0/1       Pending             0          0s
kafka-0   0/1       ContainerCreating   0          0s
kafka-2   0/1       Pending             0          0s
kafka-1   0/1       ContainerCreating   0          0s
kafka-1   0/1       Running             0          11s
kafka-0   0/1       Running             0          19s
kafka-1   1/1       Running             0          23s
kafka-0   1/1       Running             0          32s
```

### 生产与消费数据

你可以用 `kubectl run` 执行 `kafka-topics.sh` 脚本来创建一个名为 `test` 的主题。

```
$ kubectl run -ti --image=gcr.io/google_containers/kubernetes-kafka:1.0-10.2.1 createtopic --restart=Never --rm -- kafka-topics.sh --create \
> --topic test \
> --zookeeper zk-cs.default.svc.cluster.local:2181 \
> --partitions 1 \
> --replication-factor 3
```

现在你可以用 `kubectl run` 执行 `kafka-console-consumer.sh` 命令来监听消息。

```
$ kubectl run -ti --image=gcr.io/google_containers/kubnetes-kafka:1.0-10.2.1 consume --restart=Never --rm -- kafka-console-consumer.sh --topic test --bootstrap-server kafka-0.kafka-hs.default.svc.cluster.local:9093
```

在另一个终端里，你可以运行 `kafka-console-producer.sh` 命令。

```
$ kubectl run -ti --image=gcr.io/google_containers/kubernetes-kafka:1.0-10.2.1 produce --restart=Never --rm \
>   -- kafka-console-producer.sh --topic test --broker-list kafka-0.kafka-hs.default.svc.cluster.local:9093,kafka-1.kafka-hs.default.svc.cluster.local:9093,kafka-2.kafka-hs.default.svc.cluster.local:9093
```

第二个终端的输出会出现在第一个终端里。如果你在更新集群的同时持续生产与消费消息，会发现没有消息丢失。当单个 broker 被更新、分区的 leader 发生切换时，你可能会看到错误信息，但客户端会重试直到消息被提交。这归功于 StatefulSet 滚动更新有序、串行的特性，我们会在下一节进一步探讨。

### 更新 Kafka 集群

StatefulSet 更新与 DaemonSet 更新类似：两者都通过设置对应 API 对象的 `spec.updateStrategy` 来配置。当更新策略设为 `OnDelete` 时，相应的控制器只在 StatefulSet 或 DaemonSet 中的某个 Pod 被删除时才创建新 Pod。当更新策略设为 `RollingUpdate` 时，只要 DaemonSet 或 StatefulSet 的 `spec.template` 字段被修改，控制器就会删除并重建 Pod。你可以用滚动更新来改变 StatefulSet 或 DaemonSet 中 Pod 的配置（通过环境变量或命令行参数）、资源请求、资源限制、容器镜像、标签和 / 或注解。注意所有更新都是破坏性的，总是要求 DaemonSet 或 StatefulSet 中的每个 Pod 被销毁并重建。StatefulSet 滚动更新与 DaemonSet 滚动更新的区别在于：Pod 的终止与创建是有序、串行的。

你可以通过 patch 把 `kafka` StatefulSet 的 CPU 资源请求降到 250m。

```
$ kubectl patch sts kafka --type='json' -p='[{"op": "replace", "path": "/spec/template/spec/containers/0/resources/requests/cpu", "value":"250m"}]'
statefulset "kafka" patched
```

如果观察 StatefulSet 中 Pod 的状态，你会看到每个 Pod 按序号**逆序**被删除并重建（从序号最大的 Pod 开始，逐步推进到序号最小的）。控制器会等待每个已更新的 Pod 进入 Running 且 Ready 之后，才更新下一个 Pod。

```
$ kubectl get po -lapp=kafka -w
NAME      READY     STATUS              RESTARTS   AGE
kafka-0   1/1       Running             0          13m
kafka-1   1/1       Running             0          13m
kafka-2   1/1       Running             0          13m
kafka-2   1/1       Terminating         0          14m
kafka-2   0/1       Terminating         0          14m
kafka-2   0/1       Terminating         0          14m
kafka-2   0/1       Terminating         0          14m
kafka-2   0/1       Pending             0          0s
kafka-2   0/1       Pending             0          0s
kafka-2   0/1       ContainerCreating   0          0s
kafka-2   0/1       Running             0          10s
kafka-2   1/1       Running             0          21s
kafka-1   1/1       Terminating         0          14m
kafka-1   0/1       Terminating         0          14m
kafka-1   0/1       Terminating         0          14m
kafka-1   0/1       Terminating         0          14m
kafka-1   0/1       Pending             0          0s
kafka-1   0/1       Pending             0          0s
kafka-1   0/1       ContainerCreating   0          0s
kafka-1   0/1       Running             0          11s
kafka-1   1/1       Running             0          21s
kafka-0   1/1       Terminating         0          14m
kafka-0   0/1       Terminating         0          14m
kafka-0   0/1       Terminating         0          14m
kafka-0   0/1       Terminating         0          14m
kafka-0   0/1       Pending             0          0s
kafka-0   0/1       Pending             0          0s
kafka-0   0/1       ContainerCreating   0          0s
kafka-0   0/1       Running             0          10s
kafka-0   1/1       Running             0          22s
```

下图示意这个逆序推进的过程：

![StatefulSet 滚动更新的顺序：从序号最大的 kafka-2 开始，每个 Pod 进入 Running 且 Ready 之后控制器才处理下一个，因此同一时刻最多只有一个 Pod 处于不可用状态。](/images/posts/kubernetes/168-kubernetes-statefulsets-daemonsets/01-rolling-order.svg)

注意，更新过程中的非计划中断不会导致非预期的版本更新。也就是说，StatefulSet 控制器总是以正确的版本重建 Pod，以确保更新的顺序不被破坏。如果一个 Pod 被删除，若它此前已经被更新过，就会用更新后的 `spec.template` 创建；若它此前尚未被更新，则用上一版本的 `spec.template` 创建。我们会在后面的小节进一步探讨这一点。

### 暂存一次更新

取决于你的组织如何管理部署与配置变更，你可能希望或需要在允许更新真正推进之前，先把更新暂存起来。你可以通过为 RollingUpdate 设置 `partition` 来实现。当 StatefulSet 控制器检测到 StatefulSet 的 `updateStrategy` 中存在 partition 时，它只会把更新后的 `spec.template` 应用到序号大于或等于该 partition 值的 Pod 上。

你可以 patch `kafka` StatefulSet，为 RollingUpdate 更新策略加上 partition。如果你把 partition 设为大于或等于 StatefulSet `spec.replicas` 的数值（如下所示），那么此后你对 `spec.template` 做的任何更新都会被暂存待发，但 StatefulSet 控制器不会启动滚动更新。

```
$ kubectl patch sts kafka -p '{"spec":{"updateStrategy":{"type":"RollingUpdate","rollingUpdate":{"partition":3}}}}'
statefulset "kafka" patched
```

如果你 patch StatefulSet 把请求的 CPU 设为 0.3，会看到没有任何 Pod 被更新。

```
$ kubectl patch sts kafka --type='json' -p='[{"op": "replace", "path": "/spec/template/spec/containers/0/resources/requests/cpu", "value":"0.3"}]'
statefulset "kafka" patched
```

即使你删掉一个 Pod 并等 StatefulSet 控制器重建它，也会发现这个 Pod 是用当前的 CPU 请求值重建的。

```
$ kubectl delete po kafka-1
pod "kafka-1" deleted

$ kubectl get po kafka-1 -w
NAME      READY     STATUS              RESTARTS   AGE
kafka-1   0/1       ContainerCreating   0          10s
kafka-1   0/1       Running             0          19s
kafka-1   1/1       Running             0          21s

$ kubectl get po kafka-1 -o yaml
apiVersion: v1
kind: Pod
metadata:
   ...
       resources:
           requests:
               cpu: 250m
               memory: 1Gi
```

> 💡 **译注**：这里有个容易迷惑的点——分区值是 3，而副本数也是 3，所以序号 0/1/2 全都小于 3，一个都不该被更新。上面删掉 `kafka-1` 后重建出来的 Pod 仍然用旧的 `250m`，正说明「重建」并不等于「更新」：控制器按该 Pod 所属的修订版本重建它，而这个修订版本仍是旧的。这也解释了为什么 `partition` 能当作「预发布闸门」——新模板已经存进控制器，但不越过闸门就不会落地。

### 滚动发布金丝雀

我们常常希望在全局放出之前，先在应用的单个实例上验证镜像更新或配置变更。如果你把上面创建的 partition 改为 2，StatefulSet 控制器就会滚动发布一个[金丝雀](http://whatis.techtarget.com/definition/canary-canary-testing)，用来验证更新是否按预期工作。

```
$ kubectl patch sts kafka -p '{"spec":{"updateStrategy":{"type":"RollingUpdate","rollingUpdate":{"partition":2}}}}'
statefulset "kafka" patched
```

你可以观察 StatefulSet 控制器更新 `kafka-2` 这个 Pod，并在更新完成后暂停。

```
$ kubectl get po -lapp=kafka -w
NAME      READY     STATUS              RESTARTS   AGE
kafka-0   1/1       Running             0          50m
kafka-1   1/1       Running             0          10m
kafka-2   1/1       Running             0          29s
kafka-2   1/1       Terminating         0          34s
kafka-2   0/1       Terminating         0          38s
kafka-2   0/1       Terminating         0          39s
kafka-2   0/1       Terminating         0          39s
kafka-2   0/1       Pending             0          0s
kafka-2   0/1       Pending             0          0s
kafka-2   0/1       Terminating         0          20s
kafka-2   0/1       Terminating         0          20s
kafka-2   0/1       Pending             0          0s
kafka-2   0/1       Pending             0          0s
kafka-2   0/1       ContainerCreating   0          0s
kafka-2   0/1       Running             0          19s
kafka-2   1/1       Running             0          22s
```

### 分阶段放量

与发布金丝雀类似，你也可以按阶段推进更新（例如线性、等比或指数式放量）。

如果你 patch `kafka` StatefulSet 把 partition 设为 1，StatefulSet 控制器会再更新一个 broker。

```
$ kubectl patch sts kafka -p '{"spec":{"updateStrategy":{"type":"RollingUpdate","rollingUpdate":{"partition":1}}}}'
statefulset "kafka" patched
```

如果你把它设为 0，StatefulSet 控制器会更新最后一个 broker 并完成这次更新。

```
$ kubectl patch sts kafka -p '{"spec":{"updateStrategy":{"type":"RollingUpdate","rollingUpdate":{"partition":0}}}}'
statefulset "kafka" patched
```

注意你并不需要把 partition 每次只减一。对于一个更大的 StatefulSet——例如有 100 个副本——你可能会采用类似 100、99、90、50、0 的推进序列。在这种情况下，你相当于先暂存更新、发布金丝雀、放量到 10 个实例、更新 50% 的 Pod，然后完成更新。

下图示意 partition 与批次的对应关系：

![partition 就是「序号 ≥ 该值才更新」的闸门：设为副本数时只暂存不落地，逐级下调即可实现金丝雀（2）、小批放量（1）与全量收尾（0）。](/images/posts/kubernetes/168-kubernetes-statefulsets-daemonsets/02-partition.svg)

### 清理

要删除上面创建的 API 对象，你可以对创建 ZooKeeper 集群与 Kafka 集群所用的两份 manifest 执行 `kubectl delete`。

```
$ kubectl delete -f kafka_mini.yaml
service "kafka-hs" deleted
poddisruptionbudget "kafka-pdb" deleted
Statefulset "kafka" deleted

$ kubectl delete -f zookeeper_mini.yaml
service "zk-hs" deleted
service "zk-cs" deleted
poddisruptionbudget "zk-pdb" deleted
statefulset "zk" deleted
```

按照设计，StatefulSet 控制器不会删除任何持久卷声明（PVC）：为 ZooKeeper 集群与 Kafka 集群创建的 PVC 必须手动删除。取决于集群的存储回收策略，你可能还需要手动删除底层 PV。

## DaemonSet 滚动更新、历史与回滚

本节我们演示如何对一个 DaemonSet 执行滚动更新、查看它的历史，并在一次失败的发布之后执行回滚。我们会用一个 DaemonSet 在集群的每个 Kubernetes 节点上部署 [Prometheus node exporter](https://github.com/prometheus/node_exporter)。这些 node exporter 把节点指标导出到 Prometheus 监控系统。为简单起见，本文省略了 [Prometheus server](https://github.com/prometheus/prometheus) 的安装，以及与 [DaemonSet Pod 通信的 Service](https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/#communicating-with-daemon-pods)。

### 前置条件

要跟着本节的操作，你需要一个可用的 Kubernetes 1.7 集群，以及 1.7 或更高版本的 `kubectl`。如果你已经跟着第一节做过，可以复用同一个集群。

### DaemonSet 滚动更新

首先，准备 node exporter 的 DaemonSet manifest，在集群的每个节点上运行 v0.13 版本的 Prometheus node exporter：

```
$ cat >> node-exporter-v0.13.yaml <<EOF
apiVersion: extensions/v1beta1
kind: DaemonSet
metadata:
   name: node-exporter
spec:
   updateStrategy:
       type: RollingUpdate
   template:
       metadata:
           labels:
               app: node-exporter
           name: node-exporter
       spec:
           containers:
           - image: prom/node-exporter:v0.13.0
               name: node-exporter
               ports:
               - containerPort: 9100
                   hostPort: 9100
                   name: scrape
           hostNetwork: true
           hostPID: true
EOF
```

注意你需要显式把 DaemonSet 的 `.spec.updateStrategy.type` 设为 `RollingUpdate` 来启用 DaemonSet 滚动更新特性。

应用这份 manifest 创建 node exporter DaemonSet：

```
$ kubectl apply -f node-exporter-v0.13.yaml --record
daemonset "node-exporter" created
```

等待第一次 DaemonSet 发布完成：

```
$ kubectl rollout status ds node-exporter
daemon set "node-exporter" successfully rolled out
```

你应该会看到每个节点上都运行着一个 node exporter Pod：

```
$ kubectl get pods -l app=node-exporter -o wide
```

要对 node exporter DaemonSet 执行滚动更新，准备一份包含 v0.14 版本 Prometheus node exporter 的 manifest：

```
$ cat node-exporter-v0.13.yaml | sed "s/v0.13.0/v0.14.0/g" > node-exporter-v0.14.yaml
```

然后应用 v0.14 版本的 node exporter DaemonSet：

```
$ kubectl apply -f node-exporter-v0.14.yaml --record
daemonset "node-exporter" configured
```

等待 DaemonSet 滚动更新完成：

```
$ kubectl rollout status ds node-exporter
...
Waiting for rollout to finish: 3 out of 4 new pods have been updated...
Waiting for rollout to finish: 3 of 4 updated pods are available...
daemon set "node-exporter" successfully rolled out
```

我们刚刚通过更新 DaemonSet 模板触发了一次 DaemonSet 滚动更新。默认情况下，一次只会杀掉一个旧的 DaemonSet Pod，并创建一个新的 DaemonSet Pod。

现在我们把镜像改成一个无效值，让这次发布失败：

```
$ cat node-exporter-v0.13.yaml | sed "s/v0.13.0/bad/g" > node-exporter-bad.yaml

$ kubectl apply -f node-exporter-bad.yaml --record
daemonset "node-exporter" configured
```

注意这次发布永远不会完成：

```
$ kubectl rollout status ds node-exporter
Waiting for rollout to finish: 0 out of 4 new pods have been updated...
Waiting for rollout to finish: 1 out of 4 new pods have been updated...

# Use ^C to exit
```

这个行为是符合预期的。前面提到过，DaemonSet 滚动更新一次只杀掉并创建一个 Pod。由于新 Pod 永远不会变成可用，发布就被停住了，从而阻止这份无效的 spec 扩散到不止一个节点。StatefulSet 滚动更新对失败的部署也实现了同样的行为。不成功的更新会被阻塞，直到通过回滚、或用一份新的 spec 向前滚动把它修正。

```
$ kubectl get pods -l app=node-exporter
NAME                    READY     STATUS         RESTARTS   AGE
node-exporter-f2n14     0/1       ErrImagePull   0          3m
...

# N = number of nodes
$ kubectl get ds node-exporter
NAME            DESIRED   CURRENT   READY   UP-TO-DATE   AVAILABLE   NODE SELECTOR   AGE
node-exporter   N         N         N-1     1            N           <none>          46m
```

### DaemonSet 历史、回滚与向前滚动

接下来执行一次回滚。先看一下 node exporter DaemonSet 的发布历史：

```
$ kubectl rollout history ds node-exporter
daemonsets "node-exporter"
REVISION   CHANGE-CAUSE
1          kubectl apply --filename=node-exporter-v0.13.yaml --record=true
2          kubectl apply --filename=node-exporter-v0.14.yaml --record=true
3          kubectl apply --filename=node-exporter-bad.yaml --record=true
```

查看你想回滚到的那个修订版本的详情：

```
$ kubectl rollout history ds node-exporter --revision=2
daemonsets "node-exporter" with revision #2
Pod Template:
   Labels:      app=node-exporter
   Containers:
     node-exporter:
       Image:      prom/node-exporter:v0.14.0
       Port:       9100/TCP
       Environment:  <none>
       Mounts:       <none>
   Volumes:      <none>
```

你可以通过 `kubectl rollout history` 找到的任意 DaemonSet 修订版本快速回滚：

```
# Roll back to the last revision
$ kubectl rollout undo ds node-exporter
daemonset "node-exporter" rolled back

# Or use --to-revision to roll back to a specific revision
$ kubectl rollout undo ds node-exporter --to-revision=2
daemonset "node-exporter" rolled back
```

DaemonSet 的回滚是通过向前滚动完成的。因此回滚之后，DaemonSet 的修订版本 2 会变成修订版本 4（当前修订版本）：

```
$ kubectl rollout history ds node-exporter
daemonsets "node-exporter"
REVISION   CHANGE-CAUSE
1          kubectl apply --filename=node-exporter-v0.13.yaml --record=true
3          kubectl apply --filename=node-exporter-bad.yaml --record=true
4          kubectl apply --filename=node-exporter-v0.14.yaml --record=true
```

node exporter DaemonSet 现在恢复健康了：

```
$ kubectl rollout status ds node-exporter
daemon set "node-exporter" successfully rolled out

# N = number of nodes
$ kubectl get ds node-exporter
NAME            DESIRED   CURRENT   READY   UP-TO-DATE   AVAILABLE   NODE SELECTOR   AGE
node-exporter   N         N         N       N            N           <none>          46m
```

如果在执行回滚时指定的是当前修订版本，回滚会被跳过：

```
$ kubectl rollout undo ds node-exporter --to-revision=4
daemonset "node-exporter" skipped rollback (current template already matches revision 4)
```

如果所指定的 DaemonSet 修订版本不存在，你会看到 `kubectl` 报这样的错：

```
$ kubectl rollout undo ds node-exporter --to-revision=10
error: unable to find specified revision 10 in history
```

注意 `kubectl rollout history` 与 `kubectl rollout status` 同样支持 StatefulSet！

> 💡 **译注**：为什么回滚不是「撤销到 revision 2」而是「前滚成 revision 4」？因为 DaemonSet 控制器的实现模型是「只有一个期望状态的模板」，它不像 Deployment 那样保留旧 ReplicaSet 供切换，历史只是一个带快照的模板栈。所谓回滚，是把旧模板取出来当作**新模板**再滚一遍，于是产生新修订号、旧的 2 号从历史里消失。理解这一点很关键：回滚同样会杀掉并重建全部 Pod，是一次真实的发布，不是时间倒流。

### 清理

```
$ kubectl delete ds node-exporter
```

## DaemonSet 与 StatefulSet 的下一步

滚动更新与回滚补齐了 DaemonSet 与 StatefulSet 的一个重要功能缺口。在规划 Kubernetes 1.8 时，我们希望继续把核心控制器推进到 GA。这很可能意味着一些高级特性请求（例如自动回滚、婴儿死亡率检测）会被推迟，以优先保证核心控制器的一致性、可用性与稳定性。我们欢迎反馈与贡献，请随时在 [Slack](http://slack.k8s.io/) 上联系我们，在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问，或在 [GitHub](https://github.com/kubernetes/kubernetes) 上提交 issue 或 pull request。

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 加入面向布道者的社区门户 [K8sPort](http://k8sport.org/)
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目

## 总结

- **有序性是 StatefulSet 的核心承诺**：滚动更新逆序逐一替换 Pod，前一个 Ready 才动下一个，所以 ZooKeeper / Kafka 这类需要保持法定人数的系统在发布期间不会同时丢失多个成员。
- **`podManagementPolicy` 决定启动与终止模型**：`OrderedReady` 提供完整的顺序保证（默认），`Parallel` 放弃顺序换取速度，适用于进程间不要求有序就绪的系统；选错会让某些依赖序号启动的集群起不来。
- **`partition` 是发布节奏控制器**：它把「更新到哪个序号」变成显式参数，从而实现暂存、金丝雀、线性或指数式放量，而且不需要额外的发布工具。
- **失败即熔断**：无论 DaemonSet 还是 StatefulSet，滚动更新在一处失败后会停住，坏版本最多影响一个 Pod / 节点，这是最后一道保护网。
- **两处坑要留意**：一是失败后必须回滚或用新 spec 向前滚动，控制器不会自动恢复；二是回滚 DaemonSet 等价于一次新的向前发布，会再滚一遍全部 Pod。
- **PVC 不会被自动回收**：删除 StatefulSet 只删控制器与 Pod，PVC（可能还有 PV）需要手动清理，否则存储成本会悄悄累积。

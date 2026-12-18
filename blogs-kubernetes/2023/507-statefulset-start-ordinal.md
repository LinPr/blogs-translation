# Kubernetes 1.27：StatefulSet 起始序号让迁移更简单

> 原文标题：Kubernetes 1.27: StatefulSet Start Ordinal Simplifies Migration
> 原文链接：https://kubernetes.io/blog/2023/04/28/statefulset-start-ordinal/
> 发布日期：2023-04-28
> 原文作者：Peter Schuurman (Google)

---

## 核心要点

- StatefulSet 的序号不再必须从 0 开始：v1.26 引入的 Alpha 特性在 v1.27 进入 Beta，`.spec.ordinals.start` 可以让副本序号从任意非负整数起算。
- 跨集群迁移因此可以滚动进行——源集群保留 `{0..k-1}`、目标集群接管 `{k..N-1}`，任一时刻同一序号至多有一个 Pod 在跑，同时保留 Rolling Update 语义。
- 使用门槛只有两步：开启 `StatefulSetStartOrdinal` 特性门控，然后设置 `.spec.ordinals.start`。
- 实战路径是「每次搬一个序号」：源集群 `replicas` 减 1，把该序号的 PVC、PV、Secret 复制到目标集群，再在目标集群以 `ordinals.start=k` 起 1 个副本。
- 前提是网络与存储打通：两个集群共享同一个默认 `StorageClass`，且 Pod 网络扁平互通；若 `StorageClass` 的 `reclaimPolicy` 是 `Delete`，必须先把 PV 改成 `Retain`，否则数据卷会随源端删除一起消失。
- 该特性只提供「可切分」这一块积木，并不规定迁移机制；存储与网络层的编排仍需自己完成，由 operator 管理的 StatefulSet 会更复杂。

## 导读

把一个有状态应用从一个集群搬到另一个集群，难点从来不是启动新 Pod，而是「不能让同一个身份同时活在两个地方」：Redis、Elasticsearch、Kafka 这类应用的节点身份绑定在序号和持久卷上，重复身份会直接撕裂集群。过去只能选择停机——缩到 0 副本、备份、恢复；或者手工逐个 Pod 迁移，失去控制器的自愈能力。Kubernetes 1.27 把「StatefulSet 只负责一段序号区间」这件事变成 Beta 能力，于是迁移可以拆成一次次「搬一个序号」的小动作，期间应用始终在线。下面这篇是特性作者用 Redis Cluster 走了一遍完整流程，命令可直接照抄。

---

## 背景

StatefulSet 的序号为 Pod 副本提供顺序化的身份。使用 [`OrderedReady` Pod 管理方式](https://kubernetes.io/docs/tutorials/stateful-application/basic-stateful-set/#orderedready-pod-management)时，Pod 从序号 `0` 依次创建到 `N-1`。

以目前的 Kubernetes，跨集群编排一次 StatefulSet 迁移颇具挑战。备份与恢复方案是存在的，但这类方案要求应用在迁移前先缩到 0 副本。在如今这个全连接的世界里，即便是计划内的停机，也可能让你达不成业务目标。你当然可以用 [Cascading Delete](https://kubernetes.io/docs/tutorials/stateful-application/basic-stateful-set/#cascading-delete) 或 [On Delete](https://kubernetes.io/docs/tutorials/stateful-application/basic-stateful-set/#on-delete) 逐个迁移 Pod，但这种方式容易出错、管理起来也很繁琐；而且当 Pod 失败或被驱逐时，你就失去了 StatefulSet 控制器的自愈能力。

Kubernetes v1.26 让一个 StatefulSet 可以负责 `{0..N-1}` 这个序号范围（即 0、1、…… 一直到 N-1）。有了它，你就可以把源集群的 `{0..k-1}` 这一段缩掉，把互补的 `{k..N-1}` 这一段在目标集群扩起来，同时保持应用可用。这样一来，在跨集群编排迁移时，你依然能享有 *至多一个*（at most one）语义——即某个 StatefulSet 中给定身份至多只有一个 Pod 在运行——以及 [Rolling Update](https://kubernetes.io/docs/tutorials/stateful-application/basic-stateful-set/#rolling-update) 行为。

下图是序号空间在两集群之间被切开的示意：

![迁移的实质是把序号区间「交接」出去：源集群缩掉 k..N-1，目标集群用 ordinals.start=k 从同一个序号接手，两边的并集始终覆盖完整区间。](/images/posts/kubernetes/507-statefulset-start-ordinal/01-ordinal-split.svg)

> 💡 **译注**：为什么「起始序号」这件事值得单独做一个特性？因为 StatefulSet 的序号不只是命名，它是**身份的载体**——`redis-cluster-5` 的 PVC 名、DNS 记录、集群成员表里的节点名全都由它派生。如果目标集群只能从 0 开始编号，那你搬到新集群的第一个 Pod 就会变成 `-0`、`-1`……与源集群尚未迁移的副本撞上同一个身份；Kubernetes 无法判断这是「新副本」还是「同一副本」，于是唯一安全的做法就是把源端缩到 0。允许序号从 k 开始，等于允许两个集群「分片保管」同一套身份空间，迁移才能切成可回滚的小步。

## 什么场景会想用这个特性

假设你的 StatefulSet 跑在某个集群里，现在需要把它迁到另一个集群。触发这件事的原因有很多：

- **可扩展性**：StatefulSet 已经大到超出本集群的承载能力，开始影响集群中其他工作负载的服务质量。
- **隔离性**：StatefulSet 所在集群被多个用户共用，而 namespace 级别的隔离已经不够。
- **集群配置**：你想把 StatefulSet 挪到另一个集群，以使用当前集群不具备的某些环境能力。
- **控制面升级**：你想把 StatefulSet 迁到控制面已升级的集群，而无法承担原地升级控制面的风险或停机时间。

## 怎么用

在集群上启用 `StatefulSetStartOrdinal` 特性门控，然后创建带自定义 `.spec.ordinals.start` 的 StatefulSet。

## 动手试一次

在这个演示里，我会用这套新机制把一个 StatefulSet 从一个 Kubernetes 集群迁到另一个集群。Redis 用 Bitnami 的 [redis-cluster](https://github.com/bitnami/charts/tree/main/bitnami/redis-cluster) Helm chart 安装。

需要的工具：

- [yq](https://github.com/mikefarah/yq)
- [helm](https://helm.sh/docs/helm/helm_install/)

### 前置条件

为此，我需要两个既能访问同一套网络、又能访问同一套存储的 Kubernetes 集群；我把它们分别命名为 `source` 和 `destination`。具体来说，需要：

- 两个集群都启用 `StatefulSetStartOrdinal` 特性门控。
- 具备能以管理员身份访问两个集群的 `kubectl` 客户端配置。
- 两个集群都安装同一个 `StorageClass`，并且都把它设为默认 `StorageClass`。这个 `StorageClass` 所供给的底层存储应能从任一集群（或两个集群）访问。
- 扁平的网络拓扑，使 Pod 能向任一集群中的 Pod 收发数据包。如果你在云厂商上创建集群，这种配置可能被称为私有云或私有网络。

1. 在两个集群上都创建演示用的 namespace：

   ```
   kubectl create ns kep-3335
   ```
2. 在源集群部署一个 6 副本的 Redis 集群：

   ```
   helm repo add bitnami https://charts.bitnami.com/bitnami
   helm install redis --namespace kep-3335 \
     bitnami/redis-cluster \
     --set persistence.size=1Gi \
     --set cluster.nodes=6
   ```
3. 检查源集群中的复制状态：

   ```
   kubectl exec -it redis-redis-cluster-0 -- /bin/bash -c \
     "redis-cli -c -h redis-redis-cluster -a $(kubectl get secret redis-redis-cluster -o jsonpath="{.data.redis-password}" | base64 -d) CLUSTER NODES;"
   ```

   ```
   2ce30362c188aabc06f3eee5d92892d95b1da5c3 10.104.0.14:6379@16379 myself,master - 0 1669764411000 3 connected 10923-16383
   7743661f60b6b17b5c71d083260419588b4f2451 10.104.0.16:6379@16379 slave 2ce30362c188aabc06f3eee5d92892d95b1da5c3 0 1669764410000 3 connected
   961f35e37c4eea507cfe12f96e3bfd694b9c21d4 10.104.0.18:6379@16379 slave a8765caed08f3e185cef22bd09edf409dc2bcc61 0 1669764411000 1 connected
   7136e37d8864db983f334b85d2b094be47c830e5 10.104.0.15:6379@16379 slave 2cff613d763b22c180cd40668da8e452edef3fc8 0 1669764412595 2 connected
   a8765caed08f3e185cef22bd09edf409dc2bcc61 10.104.0.19:6379@16379 master - 0 1669764411592 1 connected 0-5460
   2cff613d763b22c180cd40668da8e452edef3fc8 10.104.0.17:6379@16379 master - 0 1669764410000 2 connected 5461-10922
   ```
4. 在目标集群部署一个 0 副本的 Redis 集群：

   ```
   helm install redis --namespace kep-3335 \
     bitnami/redis-cluster \
     --set persistence.size=1Gi \
     --set cluster.nodes=0 \
     --set redis.extraEnvVars\[0\].name=REDIS_NODES,redis.extraEnvVars\[0\].value="redis-redis-cluster-headless.kep-3335.svc.cluster.local" \
     --set existingSecret=redis-redis-cluster
   ```
5. 把源集群的 `redis-redis-cluster` StatefulSet 缩容 1 个副本，从而移除副本 `redis-redis-cluster-5`：

   ```
   kubectl patch sts redis-redis-cluster -p '{"spec": {"replicas": 5}}'
   ```
6. 把依赖对象从源集群迁到目标集群：

   下面这些命令把资源从 `source` 复制到 `destination`。与目标集群无关的细节会被删掉（例如 `uid`、`resourceVersion`、`status`）。

   **源集群上的步骤**

   注意：如果所用 `StorageClass` 配置了 `reclaimPolicy: Delete`，你应当在删除前先把 `source` 中的 PV patch 成 `reclaimPolicy: Retain`，以便在 `destination` 中继续使用这份底层存储。详见 [更改 PersistentVolume 的回收策略](https://kubernetes.io/docs/tasks/administer-cluster/change-pv-reclaim-policy/)。

   ```
   kubectl get pvc redis-data-redis-redis-cluster-5 -o yaml | yq 'del(.metadata.uid, .metadata.resourceVersion, .metadata.annotations, .metadata.finalizers, .status)' > /tmp/pvc-redis-data-redis-redis-cluster-5.yaml
   kubectl get pv $(yq '.spec.volumeName' /tmp/pvc-redis-data-redis-redis-cluster-5.yaml) -o yaml | yq 'del(.metadata.uid, .metadata.resourceVersion, .metadata.annotations, .metadata.finalizers, .spec.claimRef, .status)' > /tmp/pv-redis-data-redis-redis-cluster-5.yaml
   kubectl get secret redis-redis-cluster -o yaml | yq 'del(.metadata.uid, .metadata.resourceVersion)' > /tmp/secret-redis-redis-cluster.yaml
   ```

   **目标集群上的步骤**

   注意：对 PV/PVC 而言，这套流程只有在 PV 所用的底层存储系统支持被复制进 `destination` 时才成立。与特定节点或拓扑绑定的存储可能不被支持。此外，某些存储系统会在 PV 对象之外保存额外的卷元数据，可能需要一套更专门的导入步骤。

   ```
   kubectl create -f /tmp/pv-redis-data-redis-redis-cluster-5.yaml
   kubectl create -f /tmp/pvc-redis-data-redis-redis-cluster-5.yaml
   kubectl create -f /tmp/secret-redis-redis-cluster.yaml
   ```
7. 把目标集群的 `redis-redis-cluster` StatefulSet 扩容 1 个副本，起始序号为 5：

   ```
   kubectl patch sts redis-redis-cluster -p '{"spec": {"ordinals": {"start": 5}, "replicas": 1}}'
   ```
8. 检查目标集群中的复制状态：

   ```
   kubectl exec -it redis-redis-cluster-5 -- /bin/bash -c \
     "redis-cli -c -h redis-redis-cluster -a $(kubectl get secret redis-redis-cluster -o jsonpath="{.data.redis-password}" | base64 -d) CLUSTER NODES;"
   ```

   应当能看到新副本（标记为 `myself` 的那一行）已经加入 Redis 集群（它的 IP 属于与源集群副本不同的 CIDR 段）。

   ```
   2cff613d763b22c180cd40668da8e452edef3fc8 10.104.0.17:6379@16379 master - 0 1669766684000 2 connected 5461-10922
   7136e37d8864db983f334b85d2b094be47c830e5 10.108.0.22:6379@16379 myself,slave 2cff613d763b22c180cd40668da8e452edef3fc8 0 1669766685609 2 connected
   2ce30362c188aabc06f3eee5d92892d95b1da5c3 10.104.0.14:6379@16379 master - 0 1669766684000 3 connected 10923-16383
   961f35e37c4eea507cfe12f96e3bfd694b9c21d4 10.104.0.18:6379@16379 slave a8765caed08f3e185cef22bd09edf409dc2bcc61 0 1669766683600 1 connected
   a8765caed08f3e185cef22bd09edf409dc2bcc61 10.104.0.19:6379@16379 master - 0 1669766685000 1 connected 0-5460
   7743661f60b6b17b5c71d083260419588b4f2451 10.104.0.16:6379@16379 slave 2ce30362c188aabc06f3eee5d92892d95b1da5c3 0 1669766686613 3 connected
   ```
9. 对剩余的副本重复步骤 #5 到 #7，直到源集群中的 Redis StatefulSet 缩到 0，而目标集群中的 Redis StatefulSet 健康运行、共有 6 个副本。

> 💡 **译注**：注意第 6 步里真正难的部分不是 `kubectl` 命令，而是**存储**。这套流程假定 PV 的底层卷能被两个集群同时看到，或者能被安全地重新挂载——所以前置条件里强调「同一个可访问的存储」。如果 PV 绑定了具体节点或者拓扑（例如本地盘、某可用区的 EBS），把 PV 对象复制过去只是复制了一份「说明书」，卷本身并不会跟过来。另外 `del(.spec.claimRef)` 也不能省：新集群里不存在旧集群的 PVC UID，留着 claimRef 会让 PV 一直处于 `Released` 状态而无法绑定。

## 下一步

这个特性为「把 StatefulSet 拆到多个集群」提供了一块积木，但并不规定 StatefulSet 应该怎么迁移。迁移需要协调 StatefulSet 的副本，同时编排存储层与网络层，具体做法取决于该 StatefulSet 所安装应用在存储与连通性上的要求。此外，许多 StatefulSet 是由 [operator](https://kubernetes.io/docs/concepts/extend-kubernetes/operator/) 管理的，这又给迁移增加了一层复杂度。

如果你有兴趣做出改进、让这些流程更简单，欢迎加入 [SIG Multicluster](https://github.com/kubernetes/community/blob/master/sig-multicluster) 一起贡献！

---

## 总结

- **序号即身份**：这个特性的价值不在于「编号能跳着来」，而在于允许两个集群分片保管同一套身份空间，从而把停机迁移变成滚动迁移。
- **两条命令就能用**：开启 `StatefulSetStartOrdinal` 门控 + 设置 `.spec.ordinals.start`；真正的工程量在存储和网络，不在 API 调用。
- **迁移的最小单元是一个序号**：缩源端、搬 PVC/PV/Secret、目标端以同一序号扩容，重复 N 次即完成，中途每一步都可回滚。
- **存储是隐性前提**：PV 必须真正可被目标集群访问；本地盘、绑定节点或可用区的卷不能靠复制 YAML 迁走。
- **`reclaimPolicy` 要先改**：`Delete` 策略下删掉源端 PVC 会连带删除底层卷，动手前先 patch 成 `Retain`。
- **别指望它替你编排**：特性只切分序号区间，副本协调、数据搬迁、operator 状态同步都还得自己做。

# 用 StatefulSet 在 Kubernetes 上运行 MongoDB

> 原文标题：Running MongoDB on Kubernetes with StatefulSets
> 原文链接：https://kubernetes.io/blog/2017/01/running-mongodb-on-kubernetes-with-statefulsets/
> 发布日期：2017-01-30
> 原文作者：Sandeep Dinesh（Google Cloud Platform）

---

## 核心要点

- Kubernetes 1.5 引入 StatefulSet（此前叫 PetSet），让数据库这类有状态负载可以原生声明式管理，不再需要脚本或 Makefile 去逐个创建磁盘、ReplicationController 和 Service。
- 一个 MongoDB 副本集只需要三样东西：StorageClass（动态供盘）、Headless Service（`clusterIP: None`，提供稳定 DNS）、StatefulSet（有顺序的 Pod 与 `volumeClaimTemplates`）。
- StatefulSet 创建出的 Pod 名字带序号（`mongo-0`、`mongo-1`、`mongo-2`），且是逐个创建而非一次性创建，这对引导有状态系统很关键。
- 稳定 DNS 形如 `<pod-name>.<service-name>`，可以直接写进 MongoDB 连接串 `mongodb://mongo-0.mongo,mongo-1.mongo,mongo-2.mongo:27017/dbname_?`。
- 扩缩容只需 `kubectl scale --replicas=5 statefulset mongo`，sidecar 容器会自动把新节点加入副本集。
- 当时 StatefulSet 与所用的 `mongo-k8s-sidecar` 都还是 beta / 非官方支持状态。

## 导读

这篇文章回答的是一个当时被反复争论的问题：容器里到底能不能跑数据库？作者的答案是能，但前提是编排系统得理解「有状态」——稳定的名字、稳定的盘、有顺序的启动。文章用一套最小可跑的例子把 StatefulSet 的三个配套件（StorageClass、Headless Service、StatefulSet）掰开讲，并说明每一块解决什么问题。读完你能自己写出一个可用的有状态服务清单，也能看清 StatefulSet 与 ReplicaSet 在语义上的根本差别。

---

**警告**：这篇文章已有数年历史，代码示例需要修改才能在当前的 Kubernetes 集群上运行。

> 💡 **译注**：这条警告是原文页面后来加的，之所以值得保留，是因为文中用到的 `apps/v1beta1`、`storage.k8s.io/v1beta1` 都已从当前 API 中移除。思路（StorageClass + Headless Service + StatefulSet 三件套）至今没变，但清单必须改 `apiVersion` 才能 apply。

传统观念认为数据库不能跑在容器里。「容器是无状态的！」他们说，而「数据库没有状态就毫无意义！」

当然，这完全不对。在 Google，一切都在容器里跑，包括数据库。你需要的只是合适的工具。[Kubernetes 1.5](https://kubernetes.io/blog/2016/12/kubernetes-1-5-supporting-production-workloads/) 引入了新的 [StatefulSet](https://kubernetes.io/docs/concepts/abstractions/controllers/statefulsets/) API 对象（在更早的版本中，StatefulSet 被称为 PetSet）。有了 StatefulSet，Kubernetes 让运行数据库这类有状态负载变得容易得多。

如果你读过我之前的文章，你会知道如何[用 Docker 创建一个 MEAN Stack 应用](http://blog.sandeepdinesh.com/2015/07/running-mean-web-application-in-docker.html)、然后[把它迁到 Kubernetes](https://medium.com/google-cloud/running-a-mean-stack-on-google-cloud-platform-with-kubernetes-149ca81c2b5d) 以获得更简单的管理与更高的可靠性，以及[创建一个 MongoDB replica set](https://medium.com/google-cloud/mongodb-replica-sets-with-kubernetes-d96606bd9474) 来提供冗余与高可用。

虽然我上一篇博客里的 replica set 能工作，但你必须遵循一些烦人的步骤。你得为每个副本手动创建磁盘、一个 ReplicationController 和一个 Service。对集合做扩缩容意味着手动管理所有这些资源，这容易出错，也会让你的有状态应用处在风险之中。在之前的例子里，我们写了一个 Makefile 来简化这些资源的管理，但如果 Kubernetes 能直接替我们处理这一切，那就太好了。

有了 StatefulSet，这些头疼事终于消失了。你可以原生于 Kubernetes 地创建和管理 MongoDB replica set，不需要脚本和 Makefile。我们来看看怎么做。

*注意：StatefulSet 目前还是 beta 资源。用于自动配置的 [sidecar 容器](https://github.com/cvallance/mongo-k8s-sidecar)同样不受官方支持。*

**前置条件与初始设置**

在开始之前，你需要一个 Kubernetes 1.5+ 以及 [Kubernetes 命令行工具](https://kubernetes.io/docs/user-guide/prereqs/)。如果你想跟着这个教程并在 Google Cloud Platform 上操作，你还需要 [Google Cloud SDK](http://cloud.google.com/sdk)。

一旦你[创建好 Google Cloud 项目](https://console.cloud.google.com/projectcreate)并配置好 Google Cloud SDK（提示：`gcloud init`），我们就可以创建集群了。

要创建一个 Kubernetes 1.5 集群，执行以下命令：

```
gcloud container clusters create "test-cluster"
```

这会创建一个三节点的 Kubernetes 集群。你可以随意[定制这条命令](https://cloud.google.com/sdk/gcloud/reference/container/clusters/create)。

然后，认证进入集群：

```
gcloud container clusters get-credentials test-cluster
```

**搭建 MongoDB replica set**

要搭建 MongoDB replica set，你需要三样东西：一个 [StorageClass](https://kubernetes.io/docs/user-guide/persistent-volumes/#storageclasses)、一个 [Headless Service](https://kubernetes.io/docs/user-guide/services/#headless-services)，以及一个 [StatefulSet](https://kubernetes.io/docs/concepts/abstractions/controllers/statefulsets/)。

我已经写好了这些配置文件，你可以从 GitHub 克隆这个示例：

```
git clone https://github.com/thesandlord/mongo-k8s-sidecar.git

cd /mongo-k8s-sidecar/example/StatefulSet/
```

要创建 MongoDB replica set，执行这两条命令：

```
kubectl apply -f googlecloud_ssd.yaml

kubectl apply -f mongo-statefulset.yaml
```

就是这样！用这两条命令，你就启动了运行一个高可用、有冗余的 MongoDB replica set 所需的全部组件。

从高层看，它大致长这样：

![StatefulSet 按序号逐个创建 Pod，每个 Pod 经 volumeClaimTemplates 从 StorageClass 拿到自己的 100Gi 盘，Headless Service 再为它们提供 mongo-N.mongo 这样的稳定 DNS。](/images/posts/kubernetes/138-running-mongodb-on-kubernetes-with-statefulsets/01-replicaset.svg)

我们来逐块细看。

**StorageClass**

StorageClass 告诉 Kubernetes 为数据库节点使用哪种存储。你可以在大量不同环境中配置许多不同类型的 StorageClass。举例来说，如果你在自己的机房运行 Kubernetes，可以用 [GlusterFS](https://www.gluster.org/)。在 GCP 上，你的[存储选择](https://cloud.google.com/compute/docs/disks/)是 SSD 和硬盘。目前已有面向 [AWS](https://kubernetes.io/docs/user-guide/persistent-volumes/#aws)、[Azure](https://kubernetes.io/docs/user-guide/persistent-volumes/#azure-disk)、[Google Cloud](https://kubernetes.io/docs/user-guide/persistent-volumes/#gce)、[GlusterFS](https://kubernetes.io/docs/user-guide/persistent-volumes/#glusterfs)、[OpenStack Cinder](https://kubernetes.io/docs/user-guide/persistent-volumes/#openstack-cinder)、[vSphere](https://kubernetes.io/docs/user-guide/persistent-volumes/#vsphere)、[Ceph RBD](https://kubernetes.io/docs/user-guide/persistent-volumes/#ceph-rbd) 和 [Quobyte](https://kubernetes.io/docs/user-guide/persistent-volumes/#quobyte) 的驱动。

StorageClass 的配置如下：

```
kind: StorageClass
apiVersion: storage.k8s.io/v1beta1
metadata:
 name: fast
provisioner: kubernetes.io/gce-pd
parameters:
 type: pd-ssd
```

这份配置创建了一个名为 "fast"、由 SSD 卷支撑的新 StorageClass。现在 StatefulSet 就可以申请卷，而 StorageClass 会自动把它创建出来！

部署这个 StorageClass：

```
kubectl apply -f googlecloud_ssd.yaml
```

**Headless Service**

现在你已经创建好 StorageClass，接下来需要做一个 Headless Service。它们和普通的 Kubernetes Service 一样，只是不会替你做什么负载均衡。当它们与 StatefulSet 结合时，可以为你提供唯一的 DNS 地址，让你直接访问各个 Pod！这对创建 MongoDB replica set 来说再合适不过，因为我们的应用需要单独连接到每一个 MongoDB 节点。

Headless Service 的配置如下：

```
apiVersion: v1
kind: Service
metadata:
  name: mongo
  labels:
    name: mongo
spec:
  ports:
    - port: 27017
      targetPort: 27017
  clusterIP: None
  selector:
    role: mongo
```

你可以看出这是一个 Headless Service，因为 `clusterIP` 被设成了 "None"。除此之外，它看起来和任何普通 Kubernetes Service 完全一样。

**StatefulSet**

压轴的部分。StatefulSet 真正运行 MongoDB，并把一切编排在一起。StatefulSet 与 Kubernetes [ReplicaSet](https://kubernetes.io/docs/user-guide/replicasets/)（别和 MongoDB 的 replica set 搞混了！）在某些方面不同，这让它更适合有状态应用。与 Kubernetes ReplicaSet 不同，StatefulSet 下创建的 Pod 有几个独特属性。Pod 的名字不是随机的，每个 Pod 会得到一个带序号的名称。与 Headless Service 结合，这让 Pod 拥有稳定的身份标识。此外，Pod 是一个一个创建而非一次性全部创建，这在引导一个有状态的系统时很有帮助。你可以在[文档](https://kubernetes.io/docs/concepts/abstractions/controllers/statefulsets/)中读到更多关于 StatefulSet 的内容。

和之前一样，[这个「sidecar」容器](https://github.com/cvallance/mongo-k8s-sidecar)会自动配置 MongoDB replica set。"sidecar" 是一个辅助容器，帮助主容器完成它的工作。

StatefulSet 的配置如下：

```
apiVersion: apps/v1beta1
kind: StatefulSet
metadata:
  name: mongo
spec:
  selector:
    matchLabels:
      role: mongo
      environment: test
  serviceName: "mongo"
  replicas: 3
  template:
    metadata:
      labels:
        role: mongo
        environment: test
    spec:
      terminationGracePeriodSeconds: 10
      containers:
      - name: mongo
        image: mongo
        command:
          - mongod
          - "--replSet"
          - rs0
          - "--smallfiles"
          - "--noprealloc"
        ports:
          - containerPort: 27017
        volumeMounts:
          - name: mongo-persistent-storage
            mountPath: /data/db
      - name: mongo-sidecar
        image: cvallance/mongo-k8s-sidecar
        env:
          - name: MONGO_SIDECAR_POD_LABELS
            value: "role=mongo,environment=test"
  volumeClaimTemplates:
    - metadata:
        name: mongo-persistent-storage
      spec:
        storageClassName: "fast"
        accessModes: ["ReadWriteOnce"]
        resources:
          requests:
            storage: 100Gi
```

它有点长，但相当直白。

第一部分描述 StatefulSet 对象。接着我们进入 Metadata 部分，在这里你可以指定 label 和副本数。

接下来是 Pod spec。`terminationGracePeriodSeconds` 用于在你缩减副本数时优雅地关闭 Pod，这对数据库很重要！然后展示了两个容器的配置。第一个运行 MongoDB，命令行参数配置了 replica set 的名称。它还把持久存储卷挂载到 `/data/db`，也就是 MongoDB 保存数据的位置。第二个容器运行 sidecar。

最后是 `volumeClaimTemplates`。正是它与我们之前创建的 StorageClass 通信来供给卷。它会为每个 MongoDB 副本供给一块 100 GB 的磁盘。

**使用 MongoDB replica set**

此时，你的集群里应该已经创建了三个 Pod。它们对应 MongoDB replica set 中的三个节点。你可以用这条命令看到它们：

```
kubectl get pods

NAME   READY STATUS RESTARTS AGE
mongo-0 2/2  Running 0     3m
mongo-1 2/2  Running 0     3m
mongo-2 2/2  Running 0     3m
```

在由 Headless Service 支撑的 StatefulSet 中，每个 Pod 都会有一个稳定的 DNS 名称。模板遵循这个格式：`<pod-name>.<service-name>`。

这意味着 MongoDB replica set 的 DNS 名称是：

```
mongo-0.mongo
mongo-1.mongo
mongo-2.mongo
```

你可以在应用的[连接串 URI](http://docs.mongodb.com/manual/reference/connection-string)中直接使用这些名称。

在这个例子里，连接串 URI 会是：

```
mongodb://mongo-0.mongo,mongo-1.mongo,mongo-2.mongo:27017/dbname_?
```

就是这样！

**扩缩 MongoDB replica set**

StatefulSet 的一大优势是，你可以像扩缩 Kubernetes ReplicaSet 一样扩缩它们。如果你想要 5 个 MongoDB 节点而不是 3 个，只需执行 scale 命令：

```
kubectl scale --replicas=5 statefulset mongo
```

sidecar 容器会自动配置新的 MongoDB 节点加入 replica set。

把两个新节点（`mongo-3.mongo` 与 `mongo-4.mongo`）加进你的连接串 URI，就完事了。太简单了！

> 💡 **译注**：为什么 StatefulSet 的扩缩容能这么「无脑」？关键在于身份是被「算」出来的，不是被「分配」出来的：Pod 名 = 序号、DNS = 名字 + Service、盘 = volumeClaimTemplate 按 Pod 名绑定。正因为这三者都是确定性的，扩容时新节点的身份在创建之前就已知，sidecar 才能自动把它加进副本集，缩容时也不会出现「重新调度后不知道自己是谁」的问题。这也解释了为什么删 StatefulSet 时 PVC 不会自动删——那块盘和身份是绑定的，Kubernetes 不敢替你做主。

**清理**

要清理已部署的资源，删除 StatefulSet、Headless Service 以及已供给的卷。

删除 StatefulSet：

```
kubectl delete statefulset mongo
```

删除 Service：

```
kubectl delete svc mongo
```

删除卷：

```
kubectl delete pvc -l role=mongo
```

最后，你可以删除测试集群：

```
gcloud container clusters delete "test-cluster"
```

Happy Hacking!

想看更多关于 Kubernetes 与容器的精彩博客，请在 [Twitter](https://twitter.com/sandeepdinesh) 和 [Medium](https://medium.com/@SandeepDinesh) 上关注我。

## 总结

- 有状态负载能不能上 Kubernetes，取决于编排系统是否提供三件事：稳定身份、稳定存储、有顺序的创建与终止；StatefulSet 就是这三件事的打包。
- StorageClass 把「供盘」从手工操作变成声明式请求，这是整个方案能收敛到两条 `kubectl apply` 的前提。
- Headless Service 不是「没有 Service」，而是把负载均衡让给客户端：副本集需要的是能单独寻址的每个节点，而不是一个 VIP。
- 扩缩容之所以简单，是因为身份是确定性推导出来的（序号 → 名字 → DNS → 盘），新节点在创建前就已可被寻址。
- 这篇的代码只能在 Kubernetes 1.5 时代照抄：`apps/v1beta1`、`storage.k8s.io/v1beta1` 均已移除，改用 `apps/v1` 与 `storage.k8s.io/v1`，并注意 `selector` 变为必填。
- 记得手工清 PVC：删除 StatefulSet 不会连带删除持久卷，这是设计上的保守，也最容易留下云上账单。

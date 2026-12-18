# 用 Kubernetes PetSet 与 FlexVolume 配合 Datera Elastic Data Fabric 扩缩有状态应用

> 原文标题：Scaling Stateful Applications using Kubernetes Pet Sets and FlexVolumes with Datera Elastic Data Fabric
> 原文链接：https://kubernetes.io/blog/2016/08/stateful-applications-using-kubernetes-datera/
> 发布日期：2016-08-29
> 原文作者：Shailesh Mittal（Datera Inc）、Ashok Rajagopala（Datera Inc）

---

## 核心要点

- 有状态应用的关键不在「能不能跑」，而在**有序供给**与**持久绑定**；PetSet 提供的正是把供给、启动排序与稳定身份绑在一起的能力。
- Datera 通过 FlexVolume 框架接入 Kubernetes，`PersistentVolume` 里的 `flexVolume.driver: "datera/iscsi"` 由 kubelet 调用，再经 REST API 转发到 Datera Data Fabric。
- 一块 PV 的生命周期与 Pod 解耦：PV 由 `persistentVolumeReclaimPolicy: Retain` 保护，Pod 重建后仍能挂回同一块数据。
- PetSet 中每个成员的身份由三部分构成：DNS 中可见的稳定主机名、序号（ordinal）、以及与该序号/主机名绑定的稳定存储。
- 扩缩容是「打补丁」式的：`kubectl patch petset` 把 `replicas` 从 2 改到 3，新 Pod 起来的同时 Datera 侧动态供给一块新卷并绑定。
- 当 Pod 从一台 minion 漂移到另一台时，卷会从旧节点卸载、在新节点挂载，以此维持对数据的持久访问。

## 导读

这篇文章是 Datera 与 Kubernetes 合作的落地记录，主题是「怎么让有状态应用在容器里真正可扩缩」。它先用 PV/PVC 的机制说明存储如何与 Pod 生命周期解耦，再介绍 PetSet 如何给每个副本一个可预测的身份与存储，最后用一个 nginx + iSCSI 的完整例子把链路走通：从 YAML 到 `kubectl get pv`，从 `lsscsi` 到容器里的 `/data`。读完之后你能理解 FlexVolume 这类「out-of-tree」存储插件在 2016 年是如何工作的，以及 PetSet（后来的 StatefulSet）为什么必须有 headless Service 才算完整。

**引言**

随着客户从无状态工作负载走向运行有状态应用，Kubernetes 中的持久卷成为基础设施。Kubernetes 支持 MySQL、Kafka、Cassandra 和 Couchbase 这类有状态应用已有一段时间，而 PetSet 的引入显著改善了这种支持。具体来说，[Pet Set](https://kubernetes.io/docs/user-guide/petset/) 带来的供给与启动排序流程、扩缩与持久关联能力，使得对「宠物」（需要一致处理与持久放置的应用）的自动扩缩成为可能。

Datera 是面向云部署的弹性块存储，它通过 [FlexVolume](https://kubernetes.io/docs/user-guide/volumes/#flexvolume) 框架[无缝集成到了 Kubernetes](http://datera.io/blog-library/8/19/datera-simplifies-stateful-containers-on-kubernetes-13)。基于容器的第一性原理，Datera 让应用资源的供给与底层物理基础设施解耦。这为有状态应用带来了清晰的契约（也就是说，不依赖、也不需要直接了解底层物理基础设施）、声明式格式，以及最终的可移植性。

Kubernetes 通过 yaml 配置为定义底层应用基础设施提供了极大的灵活性，而 Datera 让这份配置可以被传递给存储基础设施以实现持久化。借助 Datera AppTemplates 这一概念，在 Kubernetes 环境中，有状态应用可以被自动化地扩缩。

**部署持久存储**

持久存储使用 Kubernetes 的 [PersistentVolume](https://kubernetes.io/docs/user-guide/persistent-volumes/#persistent-volumes) 子系统来定义。PersistentVolume 是卷插件，定义的是独立于使用它的 Pod 生命周期而存活的卷。它们可以由 NFS、iSCSI 或云厂商特定的存储系统实现。Datera 为 PersistentVolume 开发了一个卷插件，可以为 Kubernetes 的 Pod 在 Datera Data Fabric 上供给 iSCSI 块存储。

Datera 卷插件由 minion 节点上的 kubelet 调用，并通过 REST API 把调用转发给 Datera Data Fabric。下面是一个使用 Datera 插件的 PersistentVolume 部署示例：

```yaml
apiVersion: v1
kind: PersistentVolume
metadata:
  name: pv-datera-0
spec:
  capacity:
    storage: 100Gi
  accessModes:
    - ReadWriteOnce
  persistentVolumeReclaimPolicy: Retain
  flexVolume:
    driver: "datera/iscsi"
    fsType: "xfs"
    options:
      volumeID: "kube-pv-datera-0"
      size: "100"
      replica: "3"
      backstoreServer: "tlx170.tlx.daterainc.com:7717"
```

这份 manifest 定义了一块 100 GB 的 PersistentVolume，在 Pod 请求持久存储时由 Datera Data Fabric 供给。

```bash
[root@tlx241 /]# kubectl get pv
NAME          CAPACITY   ACCESSMODES   STATUS      CLAIM     REASON    AGE
pv-datera-0   100Gi        RWO         Available                       8s
pv-datera-1   100Gi        RWO         Available                       2s
pv-datera-2   100Gi        RWO         Available                       7s
pv-datera-3   100Gi        RWO         Available                       4s
```

**配置**

Datera PersistenceVolume 插件安装在所有 minion 节点上。当一个 Pod 落到某个 minion 节点上，并且带有一个有效、绑定了先前供给的持久存储的 claim 时，Datera 插件会把创建卷的请求转发给 Datera Data Fabric。PersistentVolume manifest 中指定的所有选项都会随供给请求一起发送给插件。

一旦卷在 Datera Data Fabric 中被供给，卷就会以 iSCSI 块设备的形式呈现给 minion 节点，kubelet 再把这个设备挂载给（Pod 中的）容器使用。

**使用持久存储**

Kubernetes 的 PersistentVolume 是与使用 PersistentVolumeClaim 的 Pod 配合使用的。claim 定义之后，会与一个符合该 claim 规格的 PersistentVolume 绑定。针对上面定义的 PersistentVolume，一个典型的 claim 如下：

```yaml
kind: PersistentVolumeClaim
apiVersion: v1
metadata:
  name: pv-claim-test-petset-0
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 100Gi
```

当这个 claim 被定义并绑定到一个 PersistentVolume 后，资源就可以在 Pod 规格中使用：

```bash
[root@tlx241 /]# kubectl get pv
NAME          CAPACITY   ACCESSMODES   STATUS      CLAIM                            REASON    AGE
pv-datera-0   100Gi      RWO           Bound       default/pv-claim-test-petset-0             6m
pv-datera-1   100Gi      RWO           Bound       default/pv-claim-test-petset-1             6m
pv-datera-2   100Gi      RWO           Available                                              7s
pv-datera-3   100Gi      RWO           Available                                              4s

[root@tlx241 /]# kubectl get pvc
NAME                     STATUS    VOLUME        CAPACITY   ACCESSMODES   AGE
pv-claim-test-petset-0   Bound     pv-datera-0   0                        3m
pv-claim-test-petset-1   Bound     pv-datera-1   0                        3m
```

Pod 可以像下面这样使用 PersistentVolumeClaim：

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: kube-pv-demo
spec:
  containers:
  - name: data-pv-demo
    image: nginx
    volumeMounts:
    - name: test-kube-pv1
      mountPath: /data
    ports:
    - containerPort: 80
  volumes:
  - name: test-kube-pv1
    persistentVolumeClaim:
      claimName: pv-claim-test-petset-0
```

结果就是一个以 PersistentVolumeClaim 作为卷的 Pod。它进而把请求发给 Datera 卷插件，在 Datera Data Fabric 中供给存储。

```bash
[root@tlx241 /]# kubectl describe pods kube-pv-demo
Name:       kube-pv-demo
Namespace:  default
Node:       tlx243/172.19.1.243
Start Time: Sun, 14 Aug 2016 19:17:31 -0700
Labels:     <none>
Status:     Running
IP:         10.40.0.3
Controllers: <none>
Containers:
 data-pv-demo:
   Container ID: docker://ae2a50c25e03143d0dd721cafdcc6543fac85a301531110e938a8e0433f74447
   Image:   nginx
   Image ID: docker://sha256:0d409d33b27e47423b049f7f863faa08655a8c901749c2b25b93ca67d01a470d
   Port:    80/TCP
   State:   Running
     Started:  Sun, 14 Aug 2016 19:17:34 -0700
   Ready:   True
   Restart Count:  0
   Environment Variables:  <none>
Conditions:
 Type           Status
 Initialized    True
 Ready          True
 PodScheduled   True
Volumes:
 test-kube-pv1:
   Type:  PersistentVolumeClaim (a reference to a PersistentVolumeClaim in the same namespace)
   ClaimName:   pv-claim-test-petset-0
   ReadOnly:    false
 default-token-q3eva:
   Type:        Secret (a volume populated by a Secret)
   SecretName:  default-token-q3eva
   QoS Tier:  BestEffort
Events:
 FirstSeen LastSeen Count From SubobjectPath Type Reason Message
 --------- -------- ----- ---- ------------- -------- ------ -------
 43s 43s 1 {default-scheduler } Normal Scheduled Successfully assigned kube-pv-demo to tlx243
 42s 42s 1 {kubelet tlx243} spec.containers{data-pv-demo} Normal Pulling pulling image "nginx"
 40s 40s 1 {kubelet tlx243} spec.containers{data-pv-demo} Normal Pulled Successfully pulled image "nginx"
 40s 40s 1 {kubelet tlx243} spec.containers{data-pv-demo} Normal Created Created container with docker id ae2a50c25e03
 40s 40s 1 {kubelet tlx243} spec.containers{data-pv-demo} Normal Started Started container with docker id ae2a50c25e03
```

持久卷以 iSCSI 设备的形式呈现在 minion 节点（本例中是 tlx243）上：

```bash
[root@tlx243 ~]# lsscsi
[0:2:0:0]    disk    SMC      SMC2208          3.24  /dev/sda
[11:0:0:0]   disk    DATERA   IBLOCK           4.0   /dev/sdb
[root@tlx243 datera~iscsi]# mount | grep sdb
/dev/sdb on /var/lib/kubelet/pods/6b99bd2a-628e-11e6-8463-0cc47ab41442/volumes/datera~iscsi/pv-datera-0 type xfs (rw,relatime,attr2,inode64,noquota)
```

Pod 中运行的容器会看到这个设备按 manifest 的指定挂载在 `/data`：

```bash
[root@tlx241 /]# kubectl exec kube-pv-demo -c data-pv-demo -it bash
root@kube-pv-demo:/# mount | grep data
/dev/sdb on /data type xfs (rw,relatime,attr2,inode64,noquota)
```

**使用 Pet Set**

通常 Pod 被当无状态单元处理，所以其中某个不健康或被取代时，Kubernetes 直接把它丢弃。而有状态的做法正好相反：PetSet 是一组有状态 Pod，它们对「身份」有更强的概念。PetSet 的目标就是通过给应用的各个实例指派不锚定在底层物理基础设施上的身份，来解耦这种依赖关系。

一个 PetSet 需要 {0..n-1} 个 Pet。每个 Pet 有一个确定性的名字 PetSetName-Ordinal 和一个唯一身份。每个 Pet 至多有一个 Pod，每个 PetSet 中给定身份至多有一个 Pet。PetSet 保证在任意时刻都有指定数量的、带唯一身份的「宠物」在运行。一个 Pet 的身份由以下部分构成：

- 稳定的主机名，在 DNS 中可用
- 一个序号（ordinal index）
- 稳定存储：与序号和主机名绑定

一个使用 PersistentVolumeClaim 的典型 PetSet 定义如下：

```yaml
# A headless service to create DNS records
apiVersion: v1
kind: Service
metadata:
  name: test-service
  labels:
    app: nginx
spec:
  ports:
  - port: 80
    name: web
  clusterIP: None
  selector:
    app: nginx
---
apiVersion: apps/v1alpha1
kind: PetSet
metadata:
  name: test-petset
spec:
  serviceName: "test-service"
  replicas: 2
  template:
    metadata:
      labels:
        app: nginx
      annotations:
        pod.alpha.kubernetes.io/initialized: "true"
    spec:
      terminationGracePeriodSeconds: 0
      containers:
      - name: nginx
        image: gcr.io/google_containers/nginx-slim:0.8
        ports:
        - containerPort: 80
          name: web
        volumeMounts:
        - name: pv-claim
          mountPath: /data
  volumeClaimTemplates:
  - metadata:
      name: pv-claim
      annotations:
        volume.alpha.kubernetes.io/storage-class: anything
    spec:
      accessModes: ["ReadWriteOnce"]
      resources:
        requests:
          storage: 100Gi
```

我们有下列可用的 PersistentVolumeClaim：

```bash
[root@tlx241 /]# kubectl get pvc
NAME                     STATUS    VOLUME        CAPACITY   ACCESSMODES   AGE
pv-claim-test-petset-0   Bound     pv-datera-0   0                        41m
pv-claim-test-petset-1   Bound     pv-datera-1   0                        41m
pv-claim-test-petset-2   Bound     pv-datera-2   0                        5s
pv-claim-test-petset-3   Bound     pv-datera-3   0                        2s
```

这个 PetSet 被供给时，会实例化两个 Pod：

```bash
[root@tlx241 /]# kubectl get pods
NAMESPACE     NAME                        READY     STATUS    RESTARTS   AGE
default       test-petset-0               1/1       Running   0          7s
default       test-petset-1               1/1       Running   0          3s
```

下面是先前实例化的 PetSet test-petset 的样子：

```bash
[root@tlx241 /]# kubectl describe petset test-petset
Name: test-petset
Namespace: default
Image(s): gcr.io/google_containers/nginx-slim:0.8
Selector: app=nginx
Labels: app=nginx
Replicas: 2 current / 2 desired
Annotations: <none>
CreationTimestamp: Sun, 14 Aug 2016 19:46:30 -0700
Pods Status: 2 Running / 0 Waiting / 0 Succeeded / 0 Failed
No volumes.
No events.
```

PetSet 一旦实例化（如下面的 test-petset），增加副本数（即用该 PetSet 启动的 Pod 数量）时，会有更多 Pod 被实例化、更多 PersistentVolumeClaim 绑定到新 Pod 上：

```bash
[root@tlx241 /]# kubectl patch petset test-petset -p'{"spec":{"replicas":"3"}}'
"test-petset" patched

[root@tlx241 /]# kubectl describe petset test-petset
Name: test-petset
Namespace: default
Image(s): gcr.io/google_containers/nginx-slim:0.8
Selector: app=nginx
Labels: app=nginx
Replicas: 3 current / 3 desired
Annotations: <none>
CreationTimestamp: Sun, 14 Aug 2016 19:46:30 -0700
Pods Status: 3 Running / 0 Waiting / 0 Succeeded / 0 Failed
No volumes.
No events.

[root@tlx241 /]# kubectl get pods
NAME                        READY     STATUS    RESTARTS   AGE
test-petset-0               1/1       Running   0          29m
test-petset-1               1/1       Running   0          28m
test-petset-2               1/1       Running   0          9s
```

现在打完补丁的 PetSet 正在运行 3 个 Pod。

当上面的 PetSet 定义被打补丁增加到 3 个副本时，系统中会多出一个 Pod，这又导致 Datera Data Fabric 上多供给一块卷。所以卷会在 PetSet 扩容时被动态供给并挂载到 Pod 上。

为了支持持久性与一致性，如果 Pod 从一台 minion 迁移到另一台，卷会挂载到新的 minion 节点上、并从旧 minion 上卸载，以此维持对数据的持久访问。

下图把这条链路串起来——从 Pod 里的 `volumeMounts` 到节点上的一块 iSCSI 设备：

![声明式对象逐级解析：Pod 只写 claimName，PVC 负责匹配规格，kubelet 在节点上调用 FlexVolume 驱动 datera/iscsi，真正的供给发生在 Datera Data Fabric 一侧，最终以 iSCSI 块设备的形式挂到节点并被容器看到。](/images/posts/kubernetes/106-stateful-applications-using-kubernetes-datera/01-pv-provisioning.svg)

> 💡 **译注**：为什么 PetSet 必须配一个 `clusterIP: None` 的 headless Service？PetSet 要给每个副本一个**可预测且稳定**的 DNS 名（`test-petset-0.test-service`），而普通 Service 只会给出一个负载均衡后的 ClusterIP，解析结果是一个虚拟 IP、无法指名到某个副本。headless Service 不做反向代理，DNS 直接返回 Pod IP，这才让「按序号互相发现」成为可能——Cassandra、ZooKeeper 这类需要成员互相寻址的集群正是靠这个机制启动的。

**结论**

这里演示了 Kubernetes 结合 Pet Set 对无状态与有状态工作负载的编排。虽然 Kubernetes 社区正在努力扩展 FlexVolume 框架的能力，但我们很高兴这套方案让 Kubernetes 能够在数据中心里被更广泛地运行。

加入并贡献：Kubernetes [Storage SIG](https://groups.google.com/forum/#!forum/kubernetes-sig-storage)。

- [下载 Kubernetes](http://get.k8s.io/)
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [k8s Slack](http://slack.k8s.io/) 上与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- 三样东西构成了有状态应用的最小闭环：稳定身份（序号 + 主机名）、稳定存储（与序号绑定）、有序启动；PetSet 把这三者打包在一起，缺任何一样都会退化成「靠脚本自己排序」。
- `volumeClaimTemplates` 是扩缩容的关键机制：副本数从 2 到 3 时，PetSet 自动为新成员生成一份 PVC，Datera 侧随之供给一块新卷。也就是说，扩容的语义在存储层被显式表达，而不是事后手工挂盘。
- `persistentVolumeReclaimPolicy: Retain` 必须留意：它保证 PV 在 PVC 释放后不被删除，是「Pod 重建后数据还在」的前提；改成 Delete 就会在缩容时直接销毁数据。
- FlexVolume 是 2016 年的 out-of-tree 插件形态——驱动以可执行文件形式放在节点上，由 kubelet 调用。它后来被 CSI 取代，理解它的调用路径有助于看懂今天 CSI 各组件（node plugin、controller）为何这样划分。
- PetSet 是 StatefulSet 的前身，`apps/v1alpha1`、`pod.alpha.kubernetes.io/initialized`、`volume.alpha.kubernetes.io/storage-class` 这些字段在正式版里都已改名或移除，照抄本文 YAML 到现代集群上无法生效。
- 扩容是「加」，缩容要小心：文章只演示了 scale up，而 scale down 时哪个序号先被摘除、数据是否保留，取决于回收策略与控制器的删除顺序，这块在设计有状态服务时需要单独验证。

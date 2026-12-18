# 带存储容量跟踪的临时卷：强化版 EmptyDir

> 原文标题：Ephemeral volumes with storage capacity tracking: EmptyDir on steroids
> 原文链接：https://kubernetes.io/blog/2020/09/01/ephemeral-volumes-with-storage-capacity-tracking/
> 发布日期：2020-09-01
> 原文作者：Patrick Ohly（Intel）

---

## 核心要点

- Kubernetes 1.19 引入两个 alpha 特性：**generic ephemeral volume** 与 **CSI storage capacity tracking**，让「用完即弃」的卷也能由 CSI 驱动提供真实存储。
- `EphemeralVolumeSource` 里的 `volumeClaimTemplate` 让 Pod 直接声明卷需求，`kube-controller-manager` 中的新控制器代建 PVC，PVC 名固定为「Pod 名-卷名」。
- 卷随 Pod 生命周期回收：控制器把 Pod 设为 PVC 的 owner，Pod 删除后由垃圾回收机制连带清掉 PVC 与卷。
- `CSIStorageCapacity` 对象把 `GetCapacity` 的结果写进 etcd，调度器据此过滤「容量不够」的节点，避免反复试错绑定。
- 容量信息可能过期，因此只降低「选错节点导致重试」的概率，并不能保证创建时容量一定还在。
- 安全边界发生了变化：能建 Pod 的用户即使没有建 PVC 的权限，也能间接创建卷，因为 RBAC 检查发生在控制器而不是原始用户身上。

## 导读

`EmptyDir` 够用但受限：它只能落在节点本地磁盘上，没法加大小上限、没法用网络存储、更没法用上 CSI 驱动的能力。这篇文章介绍 1.19 的两个 alpha 特性如何补齐这些短板——generic ephemeral volume 把「临时卷」表达成一个完整的 PVC 模板，交给控制器和 CSI 驱动去实现；storage capacity tracking 则解决调度器「不知道哪个节点还有空间」的盲区，把 CSI 的容量信息提前搬进 etcd。文章给了三个真实场景（PMEM 跑 memcached、本地 LVM 做暂存盘、只读快照卷）、完整的 YAML 与 `kubectl` 输出，以及两个必须留意的安全问题。

---

有些应用需要额外的存储，但并不在乎数据能否在重启后保留。例如缓存服务通常受内存大小限制，可以把不常访问的数据挪到比内存慢的存储上，对整体性能影响很小。另一些应用则期望某些只读的输入数据以文件形式存在，比如配置数据或密钥。

Kubernetes 已经支持好几种这样的[临时卷](https://kubernetes.io/docs/concepts/storage/ephemeral-volumes/)，但这些卷的功能仅限于 Kubernetes 内部实现的那部分能力。

[CSI 临时卷](https://kubernetes.io/blog/2020/01/21/csi-ephemeral-inline-volumes/)让「用 CSI 驱动来扩展 Kubernetes、提供轻量本地卷」成为可能。这类卷[*可以注入任意状态，例如配置、密钥、身份、变量或类似信息*](https://github.com/kubernetes/enhancements/blob/master/keps/sig-storage/20190122-csi-inline-volumes.md#motivation)。但 CSI 驱动必须经过修改才能支持这个 Kubernetes 特性，也就是说，普通的、符合标准的 CSI 驱动不会生效；而且按设计，这类卷应当能在为 Pod 选中的任意节点上使用。

对那些会消耗节点大量资源的卷，或者只在部分节点上可用的特殊存储来说，这就是个问题。因此，Kubernetes 1.19 为更接近 `EmptyDir` 概念的卷引入了两个新的 alpha 特性：

- [*generic* 临时卷](https://kubernetes.io/docs/concepts/storage/ephemeral-volumes/#generic-ephemeral-volumes)
- [CSI 存储容量跟踪](https://kubernetes.io/docs/concepts/storage/storage-capacity/)

新方案的优势是：

- 存储可以是本地盘，也可以是网络挂载的存储。
- 卷可以有一个固定大小，应用永远无法超出这个上限。
- 适用于任何支持持久卷供应的 CSI 驱动，并且（对容量跟踪而言）实现 CSI 的 `GetCapacity` 调用。
- 卷可以带有一些初始数据，取决于驱动和参数。
- 所有典型的卷操作（快照、扩容、未来的存储容量跟踪等）都支持。
- 这些卷可用于任何接受 Pod 或卷规格的应用控制器。
- 由 Kubernetes 调度器自己挑选合适节点，也就是说不再需要实现和配置 scheduler extender 与 mutating webhook。

这让 generic 临时卷成为多个使用场景的合适方案：

## 使用场景

### 用持久内存替代 DRAM 跑 memcached

近几个版本的 memcached 增加了[对使用持久内存](https://memcached.org/blog/persistent-memory/)（Persistent Memory，PMEM）替代标准 DRAM 的支持。当通过某个应用控制器部署 memcached 时，generic 临时卷使得从 [PMEM-CSI](https://intel.github.io/pmem-csi/) 这类 CSI 驱动申请指定大小的 PMEM 卷成为可能。

### 把本地 LVM 存储当作暂存空间

处理超出内存大小的数据集的应用，可以申请本地存储，其性能特征或容量是 Kubernetes 常规的 `EmptyDir` 卷无法满足的。例如 [TopoLVM](https://github.com/cybozu-go/topolvm) 就是为此而写的。

### 只读访问带数据的卷

供应卷的过程可能产出一个非空的卷：

- [从快照恢复](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#volume-snapshot-and-restore-volume-from-snapshot-support)
- [克隆卷](https://kubernetes.io/docs/concepts/storage/volume-pvc-datasource/)
- [generic data populator](https://github.com/kubernetes/enhancements/blob/master/keps/sig-storage/20200120-generic-data-populators.md)

这样的卷可以以只读方式挂载。

## 工作原理

### generic 临时卷

generic 临时卷背后的关键想法是：引入一个新的卷源，也就是
[`EphemeralVolumeSource`](https://kubernetes.io/docs/reference/generated/kubernetes-api/#ephemeralvolumesource-v1alpha1-core)，它包含了创建卷声明（历史上称为 persistent volume claim，即 PVC）所需的全部字段。`kube-controller-manager` 里的一个新控制器会等待嵌入了这种卷源的 Pod 出现，然后为该 Pod 创建 PVC。对 CSI 驱动的部署来说，这个 PVC 看起来和任何其他 PVC 一样，因此不需要特殊支持。

只要这些 PVC 存在，它们就可以像任何其他卷声明一样被使用。特别是，它们可以作为数据源被卷克隆或快照引用。PVC 对象同时保存着卷的当前状态。

自动创建的 PVC 的命名是确定性的：名字由 Pod 名和卷名拼接而成，中间用一个连字符（`-`）分隔。这种确定性命名让操作 PVC 更方便，因为知道了 Pod 名和卷名之后就不必再去搜索它。缺点是这个名字可能已经被占用。Kubernetes 会检测到这种情况，然后阻止 Pod 启动。

下图示意这条创建链路：

![generic 临时卷的创建链路：Pod 只声明 volumeClaimTemplate，控制器代建 PVC 并设 ownerRef，CSI 驱动把它当普通 PVC 供应，Pod 删除时由 GC 连带回收。](/images/posts/kubernetes/348-ephemeral-volumes-with-storage-capacity-tracking/01-ephemeral-volume-flow.svg)

控制器把 Pod 设为卷声明的 owner，从而确保卷随 Pod 一起被删除。当 Pod 被删除时，常规的垃圾回收机制也会移除该声明，进而移除卷。

卷声明通过常规的 storage class 机制选择存储驱动。虽然 immediate 与 late binding（也叫 `WaitForFirstConsumer`）两种 storage class 都支持，但对临时卷来说用 `WaitForFirstConsumer` 更有意义：这样 Pod 调度时可以同时考虑节点利用率和存储可用性来选择节点。这正是另一个新特性发挥作用的地方。

### 存储容量跟踪

通常，Kubernetes 调度器并不清楚某个 CSI 驱动能在哪里创建卷，它也没有办法直接和 CSI 驱动对话来获取这类信息。因此它会逐个尝试不同的节点，直到找到一个能让所有卷都可用的节点（late binding），或者干脆把选位置的事完全交给驱动（immediate binding）。

新的 [`CSIStorageCapacity` alpha API](https://kubernetes.io/docs/reference/generated/kubernetes-api/v1.19/#csistoragecapacity-v1alpha1-storage-k8s-io)允许把这些必要信息存进 etcd，从而对调度器可见。与 generic 临时卷的支持不同，存储容量跟踪必须在[部署 CSI 驱动时显式启用](https://github.com/kubernetes-csi/external-provisioner/blob/master/README.md#capacity-support)：需要告诉 `external-provisioner` 去发布容量信息，而它通过常规的 `GetCapacity` 调用从 CSI 驱动取到这些信息。

当 Kubernetes 调度器需要为一个使用 late binding 且卷尚未绑定的 Pod 选择节点，并且该 CSI 驱动的部署已经通过设置 [`CSIDriver.storageCapacity` 标志](https://kubernetes.io/docs/reference/generated/kubernetes-api/v1.19/#csidriver-v1beta1-storage-k8s-io)加入了该特性时，调度器会自动过滤掉那些无法访问到足够存储容量的节点。这对 generic 临时卷和持久卷都有效，但对 *CSI 临时卷无效*，因为后者的参数对 Kubernetes 来说是不透明的。

一如往常，采用 immediate binding 的卷会在调度 Pod 之前就创建好，位置由存储驱动选择。因此 external-provisioner 的默认配置会跳过 immediate binding 的 storage class，因为那些信息反正也用不上。

由于 Kubernetes 调度器只能基于可能已经过期的信息行动，所以无法保证真正创建卷时容量仍然可用。但「无需重试就能创建成功」的概率应当会更高。

下面的分层图说明容量信息如何从驱动一路传到调度决策：

![容量信息从 CSI driver 的 GetCapacity 出发，经 external-provisioner 写入 etcd 中的 CSIStorageCapacity 对象，最终成为 kube-scheduler 的节点过滤依据。](/images/posts/kubernetes/348-ephemeral-volumes-with-storage-capacity-tracking/02-capacity-tracking.svg)

## 安全

### CSIStorageCapacity

`CSIStorageCapacity` 对象是按命名空间划分的。把每个 CSI 驱动部署在各自独立的命名空间，并按推荐做法把 `CSIStorageCapacity` 的 RBAC 权限限制在该命名空间内时，数据的来源始终是清楚的。不过，Kubernetes 并不会检查这一点，而且驱动通常是装在同一个命名空间里的，所以最终还是要*指望驱动守规矩*，不要发布错误的数据。

### generic 临时卷

如果用户有权创建 Pod（直接或间接），那么即使他们没有创建卷声明的权限，也能创建 generic 临时卷。这是因为 RBAC 权限检查是针对实际创建 PVC 的控制器执行的，而不是针对原始用户。这是一个根本性的变化，在那些「不信任的用户本不该有创建卷权限」的集群里启用该特性之前，必须[把它考虑进去](https://kubernetes.io/docs/concepts/storage/ephemeral-volumes/#security)。

> 💡 **译注**：这里的「根本性变化」指的是权限检查的主体从「发起请求的用户」变成了「代办的控制器」。`kube-controller-manager` 用的是自己的 ServiceAccount，天然有建 PVC 的权限，所以用户只要写一个 `ephemeral.volumeClaimTemplate` 就绕过了「不能建 PVC」这条限制。审计「谁能创建存储」时必须把这条隐式路径算进去，这也是该特性只在 alpha 阶段就把安全说明写进文档的原因。

## 示例

PMEM-CSI 里有一个[专门分支](https://github.com/intel/pmem-csi/commits/kubernetes-1-19-blog-post)，包含了在 QEMU 虚机中拉起启用这两个 alpha 特性的 Kubernetes 1.19 集群所需的全部改动。PMEM-CSI 驱动代码未做修改，只是更新了部署清单。

在一台合适的机器上（Linux，非 root 用户可以使用 Docker —— 参见 PMEM-CSI 文档里的 [QEMU 与 Kubernetes](https://intel.github.io/pmem-csi/0.7/docs/autotest.html#qemu-and-kubernetes) 一节），以下命令会拉起一个集群并安装 PMEM-CSI 驱动：

```
git clone --branch=kubernetes-1-19-blog-post https://github.com/intel/pmem-csi.git
cd pmem-csi
export TEST_KUBERNETES_VERSION=1.19 TEST_FEATURE_GATES=CSIStorageCapacity=true,GenericEphemeralVolume=true TEST_PMEM_REGISTRY=intel
make start && echo && test/setup-deployment.sh
```

如果一切顺利，输出中会包含以下使用说明：

```
The test cluster is ready. Log in with [...]/pmem-csi/_work/pmem-govm/ssh.0, run
kubectl once logged in.  Alternatively, use kubectl directly with the
following env variable:
   KUBECONFIG=[...]/pmem-csi/_work/pmem-govm/kube.config

secret/pmem-csi-registry-secrets created
secret/pmem-csi-node-secrets created
serviceaccount/pmem-csi-controller created
...
To try out the pmem-csi driver ephemeral volumes:
   cat deploy/kubernetes-1.19/pmem-app-ephemeral.yaml |
   [...]/pmem-csi/_work/pmem-govm/ssh.0 kubectl create -f -
```

`CSIStorageCapacity` 对象本来就不是给人读的，所以需要做一些后处理。下面的 Golang 模板会按示例所用的 storage class 过滤出所有对象，并打印名字、拓扑和容量：

```
kubectl get \
        -o go-template='{{range .items}}{{if eq .storageClassName "pmem-csi-sc-late-binding"}}{{.metadata.name}} {{.nodeTopology.matchLabels}} {{.capacity}}
{{end}}{{end}}' \
        csistoragecapacities
```

```
csisc-2js6n map[pmem-csi.intel.com/node:pmem-csi-pmem-govm-worker2] 30716Mi
csisc-sqdnt map[pmem-csi.intel.com/node:pmem-csi-pmem-govm-worker1] 30716Mi
csisc-ws4bv map[pmem-csi.intel.com/node:pmem-csi-pmem-govm-worker3] 30716Mi
```

一个具体对象的内容如下：

```
kubectl describe csistoragecapacities/csisc-6cw8j
```

```
Name:         csisc-sqdnt
Namespace:    default
Labels:       <none>
Annotations:  <none>
API Version:  storage.k8s.io/v1alpha1
Capacity:     30716Mi
Kind:         CSIStorageCapacity
Metadata:
  Creation Timestamp:  2020-08-11T15:41:03Z
  Generate Name:       csisc-
  Managed Fields:
    ...
  Owner References:
    API Version:     apps/v1
    Controller:      true
    Kind:            StatefulSet
    Name:            pmem-csi-controller
    UID:             590237f9-1eb4-4208-b37b-5f7eab4597d1
  Resource Version:  2994
  Self Link:         /apis/storage.k8s.io/v1alpha1/namespaces/default/csistoragecapacities/csisc-sqdnt
  UID:               da36215b-3b9d-404a-a4c7-3f1c3502ab13
Node Topology:
  Match Labels:
    pmem-csi.intel.com/node:  pmem-csi-pmem-govm-worker1
Storage Class Name:           pmem-csi-sc-late-binding
Events:                       <none>
```

现在我们用一个 generic 临时卷来创建示例应用。`pmem-app-ephemeral.yaml` 文件的内容是：

```
# This example Pod definition demonstrates
# how to use generic ephemeral inline volumes
# with a PMEM-CSI storage class.
kind: Pod
apiVersion: v1
metadata:
  name: my-csi-app-inline-volume
spec:
  containers:
    - name: my-frontend
      image: intel/pmem-csi-driver-test:v0.7.14
      command: [ "sleep", "100000" ]
      volumeMounts:
      - mountPath: "/data"
        name: my-csi-volume
  volumes:
  - name: my-csi-volume
    ephemeral:
      volumeClaimTemplate:
        spec:
          accessModes:
          - ReadWriteOnce
          resources:
            requests:
              storage: 4Gi
          storageClassName: pmem-csi-sc-late-binding
```

按上面使用说明创建之后，我们会多出一个 Pod 和一个 PVC：

```
kubectl get pods/my-csi-app-inline-volume -o wide
```

```
NAME                       READY   STATUS    RESTARTS   AGE     IP          NODE                         NOMINATED NODE   READINESS GATES
my-csi-app-inline-volume   1/1     Running   0          6m58s   10.36.0.2   pmem-csi-pmem-govm-worker1   <none>           <none>
```

```
kubectl get pvc/my-csi-app-inline-volume-my-csi-volume
```

```
NAME                                     STATUS   VOLUME                                     CAPACITY   ACCESS MODES   STORAGECLASS               AGE
my-csi-app-inline-volume-my-csi-volume   Bound    pvc-c11eb7ab-a4fa-46fe-b515-b366be908823   4Gi        RWO            pmem-csi-sc-late-binding   9m21s
```

这个 PVC 的 owner 是这个 Pod：

```
kubectl get -o yaml pvc/my-csi-app-inline-volume-my-csi-volume
```

```
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  annotations:
    pv.kubernetes.io/bind-completed: "yes"
    pv.kubernetes.io/bound-by-controller: "yes"
    volume.beta.kubernetes.io/storage-provisioner: pmem-csi.intel.com
    volume.kubernetes.io/selected-node: pmem-csi-pmem-govm-worker1
  creationTimestamp: "2020-08-11T15:44:57Z"
  finalizers:
  - kubernetes.io/pvc-protection
  managedFields:
    ...
  name: my-csi-app-inline-volume-my-csi-volume
  namespace: default
  ownerReferences:
  - apiVersion: v1
    blockOwnerDeletion: true
    controller: true
    kind: Pod
    name: my-csi-app-inline-volume
    uid: 75c925bf-ca8e-441a-ac67-f190b7a2265f
...
```

最终，`pmem-csi-pmem-govm-worker1` 的存储容量信息也会被更新：

```
csisc-2js6n map[pmem-csi.intel.com/node:pmem-csi-pmem-govm-worker2] 30716Mi
csisc-sqdnt map[pmem-csi.intel.com/node:pmem-csi-pmem-govm-worker1] 26620Mi
csisc-ws4bv map[pmem-csi.intel.com/node:pmem-csi-pmem-govm-worker3] 30716Mi
```

如果另一个应用需要超过 26620Mi，Kubernetes 调度器就不会再挑 `pmem-csi-pmem-govm-worker1` 了。

## 下一步

两个特性都还在开发中。alpha 评审过程中已经提出了若干待解问题。两份增强提案记录了迁移到 beta 所需做的工作，以及已经考虑过并被否决的替代方案：

- [KEP-1698：generic ephemeral inline volume](https://github.com/kubernetes/enhancements/blob/9d7a75d/keps/sig-storage/1698-generic-ephemeral-volumes/README.md)
- [KEP-1472：Storage Capacity Tracking](https://github.com/kubernetes/enhancements/tree/9d7a75d/keps/sig-storage/1472-storage-capacity-tracking)

你的反馈对推动这项开发至关重要。SIG-Storage [定期开会](https://github.com/kubernetes/community/tree/master/sig-storage#meetings)，也可以通过 [Slack 和邮件列表](https://github.com/kubernetes/community/tree/master/sig-storage#contact)联系。

---

## 总结

- **它替代的是「受限的 EmptyDir」而不是 PVC**：卷依旧是临时生命周期，但供应交给 CSI 驱动，于是有了大小上限、网络存储、快照与克隆能力。
- **`volumeClaimTemplate` 是全部设计的支点**：Pod 只描述需求，建 PVC、设 owner、随 Pod 回收都由控制器完成，CSI 驱动完全不必知道「临时」这件事。
- **确定性命名的代价是冲突**：PVC 名固定为「Pod 名-卷名」，可预期、好排查，但也可能与既有对象撞名，Kubernetes 的应对方式是直接阻止 Pod 启动。
- **容量跟踪只降低概率，不做保证**：调度器读的是可能过期的 etcd 快照，它能减少「绑定失败 + 重试」，但创建卷那一刻容量是否还在，只有驱动知道。
- **必须用 `WaitForFirstConsumer`**：只有 late binding 才让调度器有机会同时权衡节点资源和存储可用性；immediate binding 的 storage class 会被 provisioner 直接跳过。
- 一句话：这套组合把「临时卷」从节点本地的一小块磁盘，升级成了由 CSI 生态供应的、调度器能感知容量的正规存储。

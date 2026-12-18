# PersistentVolume 的单 Pod 访问模式 ReadWriteOncePod 进入 Alpha

> 原文标题：Introducing Single Pod Access Mode for PersistentVolumes
> 原文链接：https://kubernetes.io/blog/2021/09/13/read-write-once-pod-access-mode-alpha/
> 发布日期：2021-09-13
> 原文作者：Chris Henzie (Google)

---

## 核心要点

- Kubernetes v1.22 为 PV/PVC 引入第四种访问模式 **ReadWriteOncePod**，它把读写权限收窄到**整个集群内的单个 Pod**，而不是单个节点，当前处于 Alpha。
- 与 ReadWriteOnce 的关键差异在粒度：RWO 只保证「一个节点」挂载，同节点上多个 Pod 仍可能同时写同一卷；ReadWriteOncePod 由 PVC 命名占用，第二个 Pod 会调度失败。
- 该模式只支持 **CSI 卷**，需在 `kube-apiserver`、`kube-scheduler`、`kubelet` 三处开启特性门控 `ReadWriteOncePod=true`。
- CSI sidecar 有最低版本要求：csi-provisioner **v3.0.0+**、csi-attacher **v3.3.0+**、csi-resizer **v1.3.0+**。
- ReadWriteOncePod 不能与其他访问模式并存，也不能直接把已有卷「原地切换」，必须 `Retain` → 清空 `claimRef.uid` → 改 `accessModes` → 重建 PVC 这一套迁移动作。
- 晋级 Beta 的计划是让调度器支持与 ReadWriteOncePod 相关的抢占：高优先级 Pod 抢占后，低优先级 Pod 会失去对 PVC 的访问。

## 导读

ReadWriteOnce 这个名字容易让人误以为「只能有一个 Pod 写」，但它实际约束的是节点。这篇文章把 Kubernetes 的四种访问模式重新梳理了一遍，解释为什么在单节点上跑多个副本时 RWO 并不安全，以及 v1.22 新增的 ReadWriteOncePod 如何用 PVC 级别的占用把保证收紧到「至多一个写入者」。文中给出了开启特性门控、升级 CSI sidecar、迁移存量 PV 的完整操作序列，也说明了存储厂商需要怎样按 CSI spec v1.5.0 暴露新的单节点多写入者能力。如果你正在跑需要 at-most-one-writer 保证的数据库或有状态应用，读完可以判断这条路是否已经够用。

---

上个月发布的 Kubernetes v1.22 为 [PersistentVolume](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#persistent-volumes) 和 [PersistentVolumeClaim](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#persistentvolumeclaims) 引入了一种新的访问模式 ReadWriteOncePod。借助这个 Alpha 特性，Kubernetes 允许你把卷的访问权限制到集群内的单个 Pod 上。

## 什么是访问模式，为什么重要？

使用存储时，描述「这份存储如何被消费」有几种不同的建模方式。

例如，像网络文件共享这样的存储系统，可以让许多用户同时读写数据。在另一些场景里，可能允许所有人读、但不允许写。对于高度敏感的数据，可能只允许一个用户读写，其他任何人都不行。

在 Kubernetes 的世界里，[访问模式](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#access-modes)就是定义持久存储如何被消费的方式。这些访问模式是 PersistentVolume（PV）与 PersistentVolumeClaim（PVC）spec 的一部分。

```
kind: PersistentVolumeClaim
apiVersion: v1
metadata:
  name: shared-cache
spec:
  accessModes:
  - ReadWriteMany # Allow many nodes to access shared-cache simultaneously.
  resources:
    requests:
      storage: 1Gi
```

在 v1.22 之前，Kubernetes 为 PV 和 PVC 提供三种访问模式：

- ReadWriteOnce——卷可以被单个节点以读写方式挂载
- ReadOnlyMany——卷可以被多个节点以只读方式挂载
- ReadWriteMany——卷可以被多个节点以读写方式挂载

这些访问模式由 `kube-controller-manager` 和 `kubelet` 等 Kubernetes 组件强制执行，以确保只有特定的 Pod 能访问某个 PersistentVolume。

## 这个新的访问模式是什么，它如何工作？

Kubernetes v1.22 为 PV 和 PVC 引入了第四种访问模式，可用于 CSI 卷：

- ReadWriteOncePod——卷可以被单个 Pod 以读写方式挂载

如果你创建的 Pod 使用了一个声明 ReadWriteOncePod 访问模式的 PVC，Kubernetes 会保证这个 Pod 是整个集群里唯一能读写该 PVC 的 Pod。

如果你再创建一个引用同一个 PVC（带该访问模式）的 Pod，这个 Pod 会启动失败，因为 PVC 已被另一个 Pod 占用。例如：

```
Events:
  Type     Reason            Age   From               Message
  ----     ------            ----  ----               -------
  Warning  FailedScheduling  1s    default-scheduler  0/1 nodes are available: 1 node has pod using PersistentVolumeClaim with the same name and ReadWriteOncePod access mode.
```

### 它与 ReadWriteOnce 访问模式有何不同？

ReadWriteOnce 访问模式把卷访问限制在单个*节点*上，这意味着同一个节点上的多个 Pod 可以读写同一个卷。对某些应用来说这可能会造成严重问题，尤其是那些要求「至多一个写入者」才能保证数据安全的场景。

有了 ReadWriteOncePod，这些问题就消失了。在 PVC 上设置该访问模式，Kubernetes 就保证只有一个 Pod 拥有访问权。

![两种「一次写入」模式的约束粒度：ReadWriteOnce 只锁节点，同节点上的 Pod A 与 Pod B 仍能同时写；ReadWriteOncePod 锁到 Pod，PVC 一旦被占用，第二个 Pod 在调度阶段就失败。](/images/posts/kubernetes/399-read-write-once-pod-access-mode-alpha/01-rwo-vs-rwop.svg)

> 💡 **译注**：为什么 RWO 只能做到节点级？因为挂载本身是节点级动作——CSI 的 `ControllerPublishVolume`（attach）和 kubelet 的挂载都是按节点、按卷进行的，同一节点上多个 Pod 直接共享同一个挂载点，内核层面无法区分是哪个 Pod 在写。ReadWriteOncePod 因此不靠文件系统强制，而是在调度与挂载链路上做互斥：PVC 一旦被某个 Pod 占用，调度器就不再允许其他 Pod 绑定它。

## 我如何使用它？

ReadWriteOncePod 访问模式在 Kubernetes v1.22 中是 Alpha，且仅支持 CSI 卷。第一步，你需要为 `kube-apiserver`、`kube-scheduler` 和 `kubelet` 开启 ReadWriteOncePod 这个[特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)。可以通过设置命令行参数来开启：

```
--feature-gates="...,ReadWriteOncePod=true"
```

你还需要把以下 CSI sidecar 升级到这些版本或更高：

- [csi-provisioner:v3.0.0+](https://github.com/kubernetes-csi/external-provisioner/releases/tag/v3.0.0)
- [csi-attacher:v3.3.0+](https://github.com/kubernetes-csi/external-attacher/releases/tag/v3.3.0)
- [csi-resizer:v1.3.0+](https://github.com/kubernetes-csi/external-resizer/releases/tag/v1.3.0)

### 创建 PersistentVolumeClaim

为了对 PV 和 PVC 使用 ReadWriteOncePod 访问模式，你需要创建一个带该访问模式的新 PVC：

```
kind: PersistentVolumeClaim
apiVersion: v1
metadata:
  name: single-writer-only
spec:
  accessModes:
  - ReadWriteOncePod # Allow only a single pod to access single-writer-only.
  resources:
    requests:
      storage: 1Gi
```

如果你的存储插件支持[动态供给](https://kubernetes.io/docs/concepts/storage/dynamic-provisioning/)，新建的 PersistentVolume 会自动带上 ReadWriteOncePod 访问模式。

#### 迁移已有的 PersistentVolume

如果你已有 PersistentVolume，可以把它迁移到 ReadWriteOncePod。

在这个例子里，我们已经有一个绑定到 PersistentVolume "cat-pictures-pv" 的 PersistentVolumeClaim "cat-pictures-pvc"，以及一个使用该 PersistentVolumeClaim 的 Deployment "cat-pictures-writer"。

第一步，你需要编辑 PersistentVolume 的 `spec.persistentVolumeReclaimPolicy`，把它设为 `Retain`。这样可以确保当我们删除对应的 PersistentVolumeClaim 时，PersistentVolume 不会被一起删除：

```
kubectl patch pv cat-pictures-pv -p '{"spec":{"persistentVolumeReclaimPolicy":"Retain"}}'
```

接下来，你需要停掉所有正在使用「绑定到待迁移 PersistentVolume 的那个 PersistentVolumeClaim」的工作负载，然后删除该 PersistentVolumeClaim。

完成之后，你需要清空 PersistentVolume 的 `spec.claimRef.uid`，以确保 PersistentVolumeClaim 重建后还能绑定到它：

```
kubectl scale --replicas=0 deployment cat-pictures-writer
kubectl delete pvc cat-pictures-pvc
kubectl patch pv cat-pictures-pv -p '{"spec":{"claimRef":{"uid":""}}}'
```

之后，你需要把 PersistentVolume 的访问模式替换为 ReadWriteOncePod：

```
kubectl patch pv cat-pictures-pv -p '{"spec":{"accessModes":["ReadWriteOncePod"]}}'
```

#### 注意：

ReadWriteOncePod 访问模式不能与其他访问模式组合使用。更新时请确保 ReadWriteOncePod 是 PersistentVolume 上唯一的访问模式，否则请求会失败。

接着你需要修改 PersistentVolumeClaim，把 ReadWriteOncePod 设为唯一的访问模式。你还应该把 PersistentVolumeClaim 的 `spec.volumeName` 设置为你的 PersistentVolume 名称。

完成这些之后，就可以重建 PersistentVolumeClaim 并启动工作负载了：

```
# IMPORTANT: Make sure to edit your PVC in cat-pictures-pvc.yaml before applying. You need to:
# - Set ReadWriteOncePod as the only access mode
# - Set spec.volumeName to "cat-pictures-pv"

kubectl apply -f cat-pictures-pvc.yaml
kubectl apply -f cat-pictures-writer-deployment.yaml
```

最后，如果你之前改动过 PersistentVolume 的 `spec.persistentVolumeReclaimPolicy`，可以把它改回 `Delete`。

```
kubectl patch pv cat-pictures-pv -p '{"spec":{"persistentVolumeReclaimPolicy":"Delete"}}'
```

关于使用 PersistentVolume 与 PersistentVolumeClaim 的更多细节，可以阅读[配置 Pod 使用 PersistentVolume 存储](https://kubernetes.io/docs/tutorials/configuration/configure-persistent-volume-storage/)。

## 哪些卷插件支持它？

唯一支持该特性的卷插件是 CSI driver。SIG Storage 不打算为 in-tree 插件支持它，因为作为 [CSI 迁移](https://kubernetes.io/blog/2019/12/09/kubernetes-1-17-feature-csi-migration-beta/#what-is-the-timeline-status)的一部分，in-tree 插件正在被废弃。对于那些偏好使用传统 in-tree 卷 API 并开启了 CSI 迁移的用户，Beta 阶段可能会考虑提供支持。

## 作为存储厂商，我如何为我的 CSI driver 增加对该访问模式的支持？

ReadWriteOncePod 访问模式开箱即用，不需要对 CSI driver 做任何更新，但[确实需要更新 CSI sidecar](#update-your-csi-sidecars)。话虽如此，如果你想跟上 CSI 规范（v1.5.0+）的最新变化，请继续往下读。

CSI 规范中引入了两个新的访问模式，用来消除遗留的 [`SINGLE_NODE_WRITER`](https://github.com/container-storage-interface/spec/blob/v1.5.0/csi.proto#L418-L420) 访问模式的歧义。它们是 [`SINGLE_NODE_SINGLE_WRITER` 和 `SINGLE_NODE_MULTI_WRITER`](https://github.com/container-storage-interface/spec/blob/v1.5.0/csi.proto#L437-L447)。为了向 sidecar（比如 [external-provisioner](https://github.com/kubernetes-csi/external-provisioner)）表明你的 driver 理解并接受这两个新的 CSI 访问模式，你的 driver 还需要为 [controller service](https://github.com/container-storage-interface/spec/blob/v1.5.0/csi.proto#L1073-L1081) 和 [node service](https://github.com/container-storage-interface/spec/blob/v1.5.0/csi.proto#L1515-L1524) 声明 `SINGLE_NODE_MULTI_WRITER` 能力。

如果你想了解这些访问模式与能力位的动机，可以阅读 KEP-2485（ReadWriteOncePod PersistentVolume Access Mode）中的 [CSI Specification Changes, Volume Capabilities](https://github.com/kubernetes/enhancements/blob/master/keps/sig-storage/2485-read-write-once-pod-pv-access-mode/README.md#csi-specification-changes-volume-capabilities) 一节。

> 💡 **译注**：旧有的 `SINGLE_NODE_WRITER` 只说了「单节点可写」，没说明这个节点上允不允许挂给多个 Pod，语义模糊。`SINGLE_NODE_SINGLE_WRITER` 和 `SINGLE_NODE_MULTI_WRITER` 把这两件事拆开：前者声明驱动能保证单节点单写入者（ReadWriteOncePod 靠的就是它），后者表示驱动能接受单节点多写入者。driver 只要声明支持 `SINGLE_NODE_MULTI_WRITER`，sidecar 就知道它能理解这套新语义，从而可以安全地按 ReadWriteOncePod 请求下发。

### 更新你的 CSI driver 以使用新接口

第一步，你需要把 driver 的 `container-storage-interface` 依赖更新到 v1.5.0+，其中包含对这些新访问模式与能力的支持。

### 接受新的 CSI 访问模式

如果你的 CSI driver 里包含对请求的 CSI 访问模式做校验的逻辑，可能需要更新它。如果它当前接受 `SINGLE_NODE_WRITER`，就应该改成同时也接受 `SINGLE_NODE_SINGLE_WRITER` 和 `SINGLE_NODE_MULTI_WRITER`。

以 [GCP PD CSI driver 的校验逻辑](https://github.com/kubernetes-sigs/gcp-compute-persistent-disk-csi-driver/blob/v1.2.2/pkg/gce-pd-csi-driver/utils.go#L116-L130)为例，可以这样扩展：

```
diff --git a/pkg/gce-pd-csi-driver/utils.go b/pkg/gce-pd-csi-driver/utils.go
index 281242c..b6c5229 100644
--- a/pkg/gce-pd-csi-driver/utils.go
+++ b/pkg/gce-pd-csi-driver/utils.go
@@ -123,6 +123,8 @@ func validateAccessMode(am *csi.VolumeCapability_AccessMode) error {
         case csi.VolumeCapability_AccessMode_SINGLE_NODE_READER_ONLY:
         case csi.VolumeCapability_AccessMode_MULTI_NODE_READER_ONLY:
         case csi.VolumeCapability_AccessMode_MULTI_NODE_MULTI_WRITER:
+       case csi.VolumeCapability_AccessMode_SINGLE_NODE_SINGLE_WRITER:
+       case csi.VolumeCapability_AccessMode_SINGLE_NODE_MULTI_WRITER:
         default:
                 return fmt.Errorf("%v access mode is not supported for for PD", am.GetMode())
         }
```

### 声明新的 CSI controller 与 node service 能力

你的 CSI driver 还需要在 `ControllerGetCapabilities` 和 `NodeGetCapabilities` 两个 RPC 的返回值中带上新的 `SINGLE_NODE_MULTI_WRITER` 能力。

以 [GCP PD CSI driver 的能力声明逻辑](https://github.com/kubernetes-sigs/gcp-compute-persistent-disk-csi-driver/blob/v1.2.2/pkg/gce-pd-csi-driver/gce-pd-driver.go#L54-L77)为例，可以这样扩展：

```
diff --git a/pkg/gce-pd-csi-driver/gce-pd-driver.go b/pkg/gce-pd-csi-driver/gce-pd-driver.go
index 45903f3..0d7ea26 100644
--- a/pkg/gce-pd-csi-driver/gce-pd-driver.go
+++ b/pkg/gce-pd-csi-driver/gce-pd-driver.go
@@ -56,6 +56,8 @@ func (gceDriver *GCEDriver) SetupGCEDriver(name, vendorVersion string, extraVolu
                 csi.VolumeCapability_AccessMode_SINGLE_NODE_WRITER,
                 csi.VolumeCapability_AccessMode_MULTI_NODE_READER_ONLY,
                 csi.VolumeCapability_AccessMode_MULTI_NODE_MULTI_WRITER,
+               csi.VolumeCapability_AccessMode_SINGLE_NODE_SINGLE_WRITER,
+               csi.VolumeCapability_AccessMode_SINGLE_NODE_MULTI_WRITER,
         }
         gceDriver.AddVolumeCapabilityAccessModes(vcam)
         csc := []csi.ControllerServiceCapability_RPC_Type{
@@ -67,12 +69,14 @@ func (gceDriver *GCEDriver) SetupGCEDriver(name, vendorVersion string, extraVolu
                 csi.ControllerServiceCapability_RPC_EXPAND_VOLUME,
                 csi.ControllerServiceCapability_RPC_LIST_VOLUMES,
                 csi.ControllerServiceCapability_RPC_LIST_VOLUMES_PUBLISHED_NODES,
+               csi.ControllerServiceCapability_RPC_SINGLE_NODE_MULTI_WRITER,
         }
         gceDriver.AddControllerServiceCapabilities(csc)
         ns := []csi.NodeServiceCapability_RPC_Type{
                 csi.NodeServiceCapability_RPC_STAGE_UNSTAGE_VOLUME,
                 csi.NodeServiceCapability_RPC_EXPAND_VOLUME,
                 csi.NodeServiceCapability_RPC_GET_VOLUME_STATS,
+               csi.NodeServiceCapability_RPC_SINGLE_NODE_MULTI_WRITER,
         }
         gceDriver.AddNodeServiceCapabilities(ns)
```

### 实现 `NodePublishVolume` 行为

CSI 规范描述了同一个卷以不同参数（比如不同的 target path）多次调用 `NodePublishVolume` RPC 时的预期行为。在 driver 里实现时，请参考 [CSI 规范 NodePublishVolume 一节中的第二张表](https://github.com/container-storage-interface/spec/blob/v1.5.0/spec.md#nodepublishvolume)以了解更详细的预期行为。

### 更新 CSI sidecar

部署 CSI driver 时，你必须把以下 CSI sidecar 更新到依赖 CSI spec v1.5.0+ 与 Kubernetes v1.22 API 的版本。最低要求版本是：

- [csi-provisioner:v3.0.0+](https://github.com/kubernetes-csi/external-provisioner/releases/tag/v3.0.0)
- [csi-attacher:v3.3.0+](https://github.com/kubernetes-csi/external-attacher/releases/tag/v3.3.0)
- [csi-resizer:v1.3.0+](https://github.com/kubernetes-csi/external-resizer/releases/tag/v1.3.0)

## 下一步是什么？

作为该特性晋级 Beta 的一部分，SIG Storage 计划更新 Kubernetes 调度器，使其支持与 ReadWriteOncePod 存储相关的 Pod 抢占。这意味着如果两个 Pod 请求同一个带 ReadWriteOncePod 的 PersistentVolumeClaim，优先级最高的 Pod 会获得对该 PersistentVolumeClaim 的访问权，而优先级更低的 Pod 会被从节点上抢占出去、无法访问该 PersistentVolumeClaim。

## 我如何了解更多？

请参阅 [KEP-2485](https://github.com/kubernetes/enhancements/blob/master/keps/sig-storage/2485-read-write-once-pod-pv-access-mode/README.md)，了解 ReadWriteOncePod 访问模式的更多细节以及 CSI 规范变更的动机。

## 我如何参与？

[Kubernetes #csi Slack 频道](https://kubernetes.slack.com/messages/csi)以及任意[标准的 SIG Storage 沟通渠道](https://github.com/kubernetes/community/blob/master/sig-storage/README.md#contact)都是联系 SIG Storage 与 CSI 团队的好地方。

特别感谢以下人员在评审与设计考量上的洞见：

- Abdullah Gharaibeh (ahg-g)
- Aldo Culquicondor (alculquicondor)
- Ben Swartzlander (bswartz)
- Deep Debroy (ddebroy)
- Hemant Kumar (gnufied)
- Humble Devassy Chirammal (humblec)
- James DeFelice (jdef)
- Jan Šafránek (jsafrane)
- Jing Xu (jingxu97)
- Jordan Liggitt (liggitt)
- Michelle Au (msau42)
- Saad Ali (saad-ali)
- Tim Hockin (thockin)
- Xing Yang (xing-yang)

如果你有兴趣参与 CSI 或 Kubernetes 存储系统任意部分的设计与开发，欢迎加入 [Kubernetes Storage Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们正在快速成长，始终欢迎新的贡献者。

---

## 总结

- **粒度是核心差异**：ReadWriteOnce 锁的是节点，ReadWriteOncePod 锁的是 Pod。同节点多副本的场景下只有后者能给出「至多一个写入者」的保证，这对数据库、单写者日志这类应用是硬需求。
- **代价是可用性**：PVC 被占用时第二个 Pod 直接调度失败，没有「等待后重试成功」的语义（Beta 才会引入优先级抢占）。滚动更新、副本重建时必须先确认旧 Pod 已真正释放 PVC。
- **落地门槛在集群侧**：三处特性门控 `ReadWriteOncePod=true` 加三个 CSI sidecar 的最低版本（v3.0.0 / v3.3.0 / v1.3.0），缺一处就会出现 PVC 无法供给或挂载的诡异失败。
- **迁移是破坏性操作**：必须先把回收策略改成 `Retain`，再删除 PVC、清空 `claimRef.uid`、改 `accessModes`，最后按 `volumeName` 重建 PVC。顺序错了 PV 会被回收策略删掉，数据就没了。
- **只对 CSI 生效**：in-tree 插件不在支持范围内，原因是 CSI 迁移正在推进；存量集群要先确认存储类走的是 CSI driver。

一句话：ReadWriteOncePod 把「谁能写」的保证从节点收敛到 Pod，用调度期的互斥换来了应用层的数据安全，但要求你在升级路径上一步不差。

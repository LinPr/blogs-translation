# 用 CSI 与 Kubernetes 动态扩容卷

> 原文标题：Dynamically Expand Volume with CSI and Kubernetes
> 原文链接：https://kubernetes.io/blog/2018/08/02/dynamically-expand-volume-with-csi-and-kubernetes/
> 发布日期：2018-08-02

---

## 核心要点

- 当时 Kubernetes 的卷扩容只覆盖 5 个 in-tree provisioner（gcePersistentDisk、awsElasticBlockStore、OpenStack Cinder、glusterfs、rbd），用 CSI 的存储驱动哪怕底层支持扩容也用不上。
- 开启扩容要三件事同时满足：特性门控 `ExpandPersistentVolumes=true`、准入插件 `PersistentVolumeClaimResize` 已启用、StorageClass 的 `allowVolumeExpansion` 为 `true`，缺一不可。
- 作者给 CSI 规范加了 3 个 RPC：`RequiresFSResize`（要不要扩文件系统）、`ControllerResizeVolume`（扩后端块设备）、`NodeResizeVolume`（在节点上扩文件系统）。
- Kubernetes 侧要动的只有三处：in-tree 的 `csiPlugin` 实现 `expandablePlugin` 接口、`external-provisioner` 增加扩容调用、`external-attacher` 在扩容后重新 attach。
- 实测在 MySQL 5.7 上批量写入把 300Gi 的卷在约 20 分钟内连续扩到 400Gi 与 500Gi，扩容瞬间完成且几乎不影响 QPS。
- 存储是「Kubernetes 上跑生产级关系型数据库」最后一个没补齐的基础能力，扩容比创建/删除/挂载/卸载更常被需要，却长期缺席。

## 导读

在有状态应用里，「容量规划做小了」不是一句道歉就能过去的事：卷创建之后不能变大，唯一的出路是停机、复制数据、重建 PVC。Kubernetes 自带的存储子系统其实早就支持扩容，但只支持写在核心仓库里的那几个 in-tree 驱动；而用户真正在用的存储厂商，走的是 CSI 这条 out-of-tree 的路。这篇文章记录了一次「把扩容能力补到 CSI 上」的完整改造：规范要加哪三个 RPC、Kubernetes 里哪个接口要加方法、两个 external 组件各改什么，最后给出一份 MySQL 批量写入场景下的扩容实测。读完你会明白扩容为什么不是一次原子操作，以及在这条链路上哪一环最容易卡住。

---

*Kubernetes 本身内置了一个相当强大的存储子系统，覆盖面也足够广。但当计划用 Kubernetes 构建产品级的关系型数据库平台时，我们会撞上一个很大的挑战：存储怎么来。本文讲如何扩展当时最新的 Container Storage Interface 0.2.0 并与 Kubernetes 集成，并演示动态扩容卷容量这一关键能力。*

## 引言

我们的客户——尤其是金融行业的客户——对容器编排技术的采用正在快速增长。

他们期待用开源方案重新设计那些已经在虚拟化基础设施或裸金属上跑了好几年的单体应用。

综合可扩展性与技术成熟度来看，Kubernetes 和 Docker 排在清单最前面。但把单体应用迁移到 Kubernetes 这样的分布式编排系统并不轻松，关系型数据库是这次迁移的关键。

就关系型数据库而言，我们必须关注存储。Kubernetes 内部有一个非常强大的存储子系统，它很有用，覆盖的用例也相当广。但当计划在生产环境用 Kubernetes 跑关系型数据库时，我们会面临一个大挑战：存储从哪来。还有一些基础功能尚未实现，具体来说就是动态扩容卷。听起来很无聊，但除了创建、删除、挂载、卸载之外，它是被强烈需要的。

当时只有以下这些存储 provisioner 支持扩容卷：

- gcePersistentDisk
- awsElasticBlockStore
- OpenStack Cinder
- glusterfs
- rbd

要启用这个特性，我们需要把特性门控 `ExpandPersistentVolumes` 设为 true，并打开 `PersistentVolumeClaimResize` 准入插件。一旦 `PersistentVolumeClaimResize` 被启用，只有 `allowVolumeExpansion` 字段被设为 true 的 StorageClass 才允许扩容。

遗憾的是，即便底层存储提供商支持扩容，通过 Container Storage Interface（CSI）与 Kubernetes 动态扩容卷也是不可用的。

本文先给出 CSI 的一个简化视图，然后走一遍如何在既有 CSI 与 Kubernetes 上引入新的扩容卷能力，最后演示如何动态扩容卷容量。

## Container Storage Interface（CSI）

为了更好地理解我们要做的事，首先需要知道 Container Storage Interface 是什么。当时 Kubernetes 内已有的存储子系统仍然存在一些问题：存储驱动代码维护在 Kubernetes 核心仓库里，很难测试。但除此之外，Kubernetes 还得给存储厂商开权限，让他们把代码提交进 Kubernetes 核心仓库。理想情况下，这应该放在外部实现。

CSI 的目标是定义一个行业标准，让支持 CSI 的存储提供商能够被所有支持 CSI 的容器编排系统使用。

下图给出了与 CSI 集成的 Kubernetes 高层结构：

- 引入了三个新的外部组件，把 Kubernetes 与存储提供商的逻辑解耦
- 蓝色箭头表示针对 API Server 的常规调用方式
- 红色箭头表示通过 gRPC 调用 Volume Driver

{{< figure src="/images/posts/kubernetes/232-dynamically-expand-volume-with-csi-and-kubernetes/01-csi-arch.svg"
    caption="CSI 的三方结构：Kubernetes 只认 PV/PVC 与 StorageClass，external-provisioner 与 external-attacher 这两个 sidecar 替它通过 gRPC 调驱动的 Controller 服务，kubelet 直连 Node 服务完成节点侧的 stage/mount。" >}}

更多细节请访问：<https://github.com/container-storage-interface/spec/blob/master/spec.md>

> 💡 **译注**：CSI 把接口切成 Controller 与 Node 两个服务，是因为这两类操作天然处在不同的故障域：`CreateVolume`、`ControllerPublishVolume` 这类操作需要对存储后端有全局视角，一个集群调一次就够；而 `NodeStageVolume` 必须在卷所挂载的那台机器上执行，且必须由 kubelet 发起。把两者分开，才可能出现「外部组件跑在控制面、Node 服务跑在每个节点」这种部署形态——扩容之所以能加得进来，也是因为「扩后端设备」和「扩节点文件系统」本来就落在两个不同的服务里。

## 扩展 CSI 与 Kubernetes

要在 Kubernetes 之上启用扩容卷的特性，我们需要扩展好几个组件，包括 CSI 规范、「in-tree」卷插件、external-provisioner 和 external-attacher。

## 扩展 CSI 规范

在当时最新的 CSI 0.2.0 里，扩容卷的特性还没有定义。需要引入 3 个新的 RPC：`RequiresFSResize`、`ControllerResizeVolume` 与 `NodeResizeVolume`。

```
service Controller {
 rpc CreateVolume (CreateVolumeRequest)
   returns (CreateVolumeResponse) {}
……
 rpc RequiresFSResize (RequiresFSResizeRequest)
   returns (RequiresFSResizeResponse) {}
 rpc ControllerResizeVolume (ControllerResizeVolumeRequest)
   returns (ControllerResizeVolumeResponse) {}
}

service Node {
 rpc NodeStageVolume (NodeStageVolumeRequest)
   returns (NodeStageVolumeResponse) {}
……
 rpc NodeResizeVolume (NodeResizeVolumeRequest)
   returns (NodeResizeVolumeResponse) {}
}
```

## 扩展「In-Tree」卷插件

除了扩展 CSI 规范，Kubernetes 里的 `csiPlugin` 接口还应实现 `expandablePlugin`。`csiPlugin` 接口将扩展代表 `ExpanderController` 的 `PersistentVolumeClaim`。

```
type ExpandableVolumePlugin interface {
VolumePlugin
ExpandVolumeDevice(spec Spec, newSize resource.Quantity, oldSize resource.Quantity) (resource.Quantity, error)
RequiresFSResize() bool
}
```

### 实现 Volume Driver

最后，为了抽象掉实现的复杂度，我们应该把各家存储提供商各自的管理逻辑硬编码进下面这些 CSI 规范里已明确定义的函数：

- CreateVolume
- DeleteVolume
- ControllerPublishVolume
- ControllerUnpublishVolume
- ValidateVolumeCapabilities
- ListVolumes
- GetCapacity
- ControllerGetCapabilities
- RequiresFSResize
- ControllerResizeVolume

下面这张图把这几个改动串成一条链路，注意它跨了 Controller 与 Node 两个服务：

{{< figure src="/images/posts/kubernetes/232-dynamically-expand-volume-with-csi-and-kubernetes/02-expand-stages.svg"
    caption="一次扩容要穿过三层：改 PVC 并过两道闸 → ExpanderController 调 ControllerResizeVolume 扩后端设备 → kubelet 调 NodeResizeVolume 扩节点文件系统；右侧是这 3 个新 RPC 与 Kubernetes 侧需要改动的接口。" >}}

## 演示

我们用一个具体的用户场景来演示这个特性。

- 为 CSI 存储 provisioner 创建 StorageClass

```
allowVolumeExpansion: true
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: csi-qcfs
parameters:
  csiProvisionerSecretName: orain-test
  csiProvisionerSecretNamespace: default
provisioner: csi-qcfsplugin
reclaimPolicy: Delete
volumeBindingMode: Immediate
```

- 在整个 Kubernetes 集群上部署 CSI Volume Driver，其中包含存储 provisioner `csi-qcfsplugin`
- 创建 PVC `qcfs-pvc`，它将被 StorageClass `csi-qcfs` 动态供给

```
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: qcfs-pvc
  namespace: default
....
spec:
  accessModes:
  - ReadWriteOnce
  resources:
    requests:
      storage: 300Gi
  storageClassName: csi-qcfs
```

- 创建一个 MySQL 5.7 实例来使用 PVC `qcfs-pvc`
- 为了贴近真实的生产级场景，实际有两类不同的工作负载：
  - 批量插入，让 MySQL 消耗更多文件系统容量
  - 突增的查询请求
- 通过编辑 PVC `qcfs-pvc` 的配置来动态扩容卷容量

Prometheus 与 Grafana 的集成让我们可以把对应的关键指标可视化。

我们注意到，中间那条读数显示：批量插入期间 MySQL 数据文件的大小在缓慢增长。同时，底部那条读数显示文件系统在大约 20 分钟内扩了两次，从 300 GiB 到 400 GiB，再到 500 GiB。而顶部那条读数显示，整个扩容过程瞬间完成，几乎没有影响 MySQL 的 QPS。

## 结论

无论应用跑在什么样的基础设施上，数据库始终是关键资源。需要一个更先进的存储子系统来完整支撑数据库的需求。这会有助于推动云原生技术被更广泛地采用。

---

## 总结

- **扩容能力当时卡在 in-tree 与 out-of-tree 的分界线上**：同一个存储后端，写成 in-tree 驱动就能扩容，走 CSI 就不行。根因是 CSI 0.2.0 规范里根本没有扩容 RPC，而不是驱动做不到。
- **三个 RPC 各管一段**：`RequiresFSResize` 只是问询（块设备型卷才需要额外扩文件系统），`ControllerResizeVolume` 改后端设备，`NodeResizeVolume` 在节点上扩文件系统。前两个可以远程做，最后一个必须在卷挂载的那台机器上做。
- **Kubernetes 侧的改动比想象中小**：surface 只有 `csiPlugin` 实现 `expandablePlugin`（`ExpandVolumeDevice` + `RequiresFSResize`），再加上两个 external 组件各补一条调用路径——这正是 out-of-tree 设计的收益。
- **实测数据要连起来看**：数据文件从 300Gi 缓慢涨到 500Gi、文件系统在约 20 分钟内扩了两次、QPS 曲线几乎无扰动。三者对照，才能说明扩容「快且不打扰业务」。
- **生产上的注意点**：`allowVolumeExpansion` 是管理员开关，默认关闭；两类记录（PVC 里的请求值与节点上真实的文件系统大小）需要分别验证，只看 PVC 显示的新容量会误判。
- 一句话：动态扩容不是一次 API 调用，而是「控制面改声明 → 后端改设备 → 节点改文件系统」三段接力，缺一段容器里就看不到新空间。

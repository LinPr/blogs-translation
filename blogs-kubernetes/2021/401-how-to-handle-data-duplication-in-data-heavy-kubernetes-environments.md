# 在数据密集型 Kubernetes 环境中处理数据重复问题

> 原文标题：How to Handle Data Duplication in Data-Heavy Kubernetes Environments
> 原文链接：https://kubernetes.io/blog/2021/09/29/how-to-handle-data-duplication-in-data-heavy-kubernetes-environments/
> 发布日期：2021-09-29
> 原文作者：Augustinas Stirbis (CAST AI)

---

## 核心要点

- VolumeSnapshot 自 Kubernetes **1.12 Alpha、1.17 Beta、1.20 GA**；对本地存储，复制卷基本是一次元数据操作，不需要走网络搬运数据。
- 但 VolumeSnapshot **是命名空间级的**，Kubernetes 有意禁止跨 Namespace 共享 PVC，所以一份快照无法直接给多个团队用。
- 绕开限制的办法是**在集群外预先创建快照**（云控制台或 CLI），再通过 `VolumeSnapshotContent` 的 `snapshotHandle` 导入为「黄金快照」。
- 导入链路是 `VolumeSnapshotContent` ↔ `VolumeSnapshot` ↔ `PersistentVolumeClaim`，其中 VSC 是集群级对象，必须给每个 Namespace 各建一份、名字各不相同。
- VSC 必须使用 `deletionPolicy: Retain`，否则 CSI driver 可能去删除你手工创建的云快照。
- AWS 与 GCP 的 `snapshotHandle` 格式不同：AWS 是纯快照 ID（`snap-...`），GCP 要手工拼出包含 project ID 的完整路径。

## 导读

给每个团队一份生产数据的副本，是数据密集型场景里很常见的需求——用来试 schema 变更、跑批量导入删除、做破坏性实验。麻烦在于「复制数据」这件事本身很贵：传统方式要把数据下载下来再写回去。这篇文章给出的方案是绕开复制，改用 VolumeSnapshot 做写时复制式的派生，并且解决了一个具体的工程障碍：VolumeSnapshot 是命名空间级的，怎么让它变成跨团队共享的「黄金快照」。文中给出了从 AWS EBS 与 GCE PD 取快照 ID、导入 VSC、创建 PVC 直到拉起 StatefulSet 的完整命令序列。

---

## 为什么要复制数据？

为每个团队创建一份应用副本外加它的一份状态副本，是很方便的做法。例如，你可能想要一份独立的数据库副本来测试重大的 schema 变更，或者开发其他破坏性操作，比如批量 insert/delete/update……

**复制数据非常耗时。** 因为你需要先把所有数据从源块存储提供方下载下来做计算，然后再发送回存储提供方。这个过程会产生大量网络流量，消耗大量 CPU 与内存。

通过把某些昂贵操作卸载到专用硬件上做硬件加速，**总是能带来巨大的性能提升**。它能把完成一次操作所需的时间缩短几个数量级。

## VolumeSnapshot 来救场

Kubernetes 在 1.12 把 [VolumeSnapshot](https://kubernetes.io/docs/concepts/storage/volume-snapshots/) 作为 Alpha 引入，1.17 进入 Beta，1.20 达到 GA。VolumeSnapshot 使用存储提供方的专用 API 来复制数据卷。

由于数据本来就在同一个存储设备（设备阵列）上，对于支持本地快照的存储提供方（大多数本地部署存储提供方）而言，复制数据通常是一次元数据操作。你要做的只是让一块新磁盘指向一个不可变快照，然后只保存增量（或者让它做整盘复制）。作为发生在存储后端内部的操作，它要快得多，而且通常不涉及网络传输。公有云的存储提供方底层工作方式略有不同：它们把快照保存到对象存储，在「复制」磁盘时再从对象存储拷回块存储。技术上，云厂商侧确实消耗了大量计算与网络资源，但从 Kubernetes 用户的视角看，无论快照存储在本地还是远端，VolumeSnapshot 的表现是一样的，这个操作不涉及任何计算与网络资源开销。

## 听起来我们已经有了解决方案，对吧？

实际上，VolumeSnapshot **是命名空间级的**，Kubernetes 保护命名空间级数据不被租户（Namespace）之间共享。这个 Kubernetes 限制是有意的设计决策，目的是让运行在不同 Namespace 中的 Pod 无法挂载另一个应用的 [PersistentVolumeClaim](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#persistentvolumeclaims)（PVC）。

绕开它的一种做法是在一个 Namespace 里创建多个内容重复的卷。但这很容易引用到错误的那份副本。

所以思路是用 Namespace 把团队/项目隔离开来以避免这个问题，并且总体上限制对生产 Namespace 的访问。

> 💡 **译注**：为什么 Kubernetes 要这样限制？因为 Namespace 是权限与配额的边界：RBAC、ResourceQuota、NetworkPolicy 都以它为单位生效。如果允许跨 Namespace 绑定同一个 PVC，等于开了一个绕过 RBAC 的后门——只要能在自己的 Namespace 建一个 PVC，就能读写别人的数据。所以这里不能「放宽限制」，只能像下文那样把快照「从外部搬进来」：VSC 是集群级对象，由管理员创建，天然是一次特权操作。

## 解决方案？在外部创建黄金快照

绕开这个设计限制的另一种做法是在外部（不通过 Kubernetes）创建快照。这也叫手工预供给（pre-provisioning）快照。接下来，我会把它导入为可被多个 Namespace 使用的多租户黄金快照。下面的示例针对 AWS EBS（Elastic Block Storage）与 GCE PD（Persistent Disk）服务。

### 准备黄金快照的高层计划

1. 在云厂商侧找到你想克隆数据的磁盘（EBS/Persistent Disk）
2. 创建磁盘快照（在云厂商控制台里）
3. 取得磁盘快照 ID

### 为每个团队克隆数据的高层计划

1. 创建 Namespace「sandbox01」
2. 把磁盘快照（ID）导入为 Kubernetes 的 VolumeSnapshotContent
3. 在 Namespace「sandbox01」里创建映射到该 VolumeSnapshotContent 的 VolumeSnapshot
4. 从 VolumeSnapshot 创建 PersistentVolumeClaim
5. 用该 PVC 安装 Deployment 或 StatefulSet

下图示意这条链路上各对象的引用关系：

![黄金快照的导入链路：云上快照经 snapshotHandle 导入为集群级的 VolumeSnapshotContent，再由各 Namespace 内的 VolumeSnapshot 引用，最终供给该 Namespace 的 PVC 和 Pod。](/images/posts/kubernetes/401-how-to-handle-data-duplication-in-data-heavy-kubernetes-environments/01-golden-snapshot-flow.svg)

## 步骤 1：确定磁盘

首先，你需要确定黄金源。在我的场景里，它是 `production` Namespace 中 PersistentVolumeClaim「postgres-pv-claim」上的一个 PostgreSQL 数据库。

```
kubectl -n <namespace> get pvc <pvc-name> -o jsonpath='{.spec.volumeName}'
```

输出大致如下：

```
pvc-3096b3ba-38b6-4fd1-a42f-ec99176ed0d90
```

## 步骤 2：准备黄金源

这一步你只需要做一次，或者每次想刷新黄金数据时做一次。

### 创建磁盘快照

到 AWS EC2 或 GCP Compute Engine 控制台，搜索带上述输出标签的 EBS 卷（AWS）或 Persistent Disk（GCP）。在我的例子里我看到的是 `pvc-3096b3ba-38b6-4fd1-a42f-ec99176ed0d9`。

点击 Create snapshot 并给它一个名字。你可以在控制台手工做，也可以在 AWS CloudShell / Google Cloud Shell 或终端里做。要在终端创建快照，你必须安装并配置 AWS CLI 工具（`aws`）或 Google 的 CLI（`gcloud`）。

以下是在 GCP 上创建快照的命令：

```
gcloud compute disks snapshot <cloud-disk-id> --project=<gcp-project-id> --snapshot-names=<set-new-snapshot-name> --zone=<availability-zone> --storage-location=<region>
```

#### GCP 快照创建

GCP 通过 PVC 名称来标识磁盘，所以是直接映射。在 AWS，你需要先用值为 PVC 名称的 `CSIVolumeName` AWS 标签找到卷，再用它创建快照。

#### 在 AWS 上确定磁盘 ID

记下已完成的卷（volume-id）`vol-00c7ecd873c6fb3ec`，然后在 AWS 控制台创建 EBS 快照，或者使用 `aws cli`。

```
aws ec2 create-snapshot --volume-id '<volume-id>' --description '<set-new-snapshot-name>' --tag-specifications 'ResourceType=snapshot'
```

## 步骤 3：取得磁盘快照 ID

在 AWS，上面的命令会输出类似：

```
"SnapshotId": "snap-09ed24a70bc19bbe4"
```

如果你用的是 GCP，可以通过 gcloud 命令按快照名查询获取快照 ID：

```
gcloud compute snapshots --project=<gcp-project-id> describe <new-snapshot-name> | grep id:
```

你应该会得到类似输出：

```
id: 6645363163809389170
```

## 步骤 4：为每个团队创建开发环境

现在我已经有了黄金快照，它是不可变数据。每个团队都会拿到这份数据的一份副本，团队成员可以随意修改它——前提是为每个团队新建 EBS/持久磁盘。

下面我为每个 Namespace 定义一个 manifest。为了省时间，你可以用 `sed` 或 `yq`、[Kustomize](https://kubernetes.io/docs/tasks/manage-kubernetes-objects/kustomization/) 这类 Kubernetes 感知的模板工具，或者在 CI/CD 流水线里做变量替换，来替换 Namespace 名称（比如把「sandbox01」改成「sandbox42」）。

这是一个示例 manifest：

```
---
apiVersion: snapshot.storage.k8s.io/v1
kind: VolumeSnapshotContent
metadata:
 name: postgresql-orders-db-sandbox01
 namespace: sandbox01
spec:
 deletionPolicy: Retain
 driver: pd.csi.storage.gke.io
 source:
   snapshotHandle: 'gcp/projects/staging-eu-castai-vt5hy2/global/snapshots/6645363163809389170'
 volumeSnapshotRef:
   kind: VolumeSnapshot
   name: postgresql-orders-db-snap
   namespace: sandbox01
---
apiVersion: snapshot.storage.k8s.io/v1
kind: VolumeSnapshot
metadata:
 name: postgresql-orders-db-snap
 namespace: sandbox01
spec:
 source:
   volumeSnapshotContentName: postgresql-orders-db-sandbox01
```

在 Kubernetes 里，VolumeSnapshotContent（VSC）对象不是命名空间级的。但我需要为每个要使用的不同 Namespace 准备一份独立的 VSC，所以每个 VSC 的 `metadata.name` 也必须不同。为了简单直接，我把目标 Namespace 作为名字的一部分。

现在是时候把 `driver` 字段换成你 K8s 集群里安装的 CSI（Container Storage Interface）driver 了。主流云厂商都有支持 VolumeSnapshot 的块存储 CSI driver，但 CSI driver 经常不是默认安装的，请咨询你的 Kubernetes 提供方。

上面那个 manifest 定义了一个在 GCP 上工作的 VSC。在 AWS 上，driver 与 snapshotHandle 的值可能长这样：

```
  driver: ebs.csi.aws.com
  source:
    snapshotHandle: "snap-07ff83d328c981c98"
```

此时我需要使用 *Retain* 策略，这样 CSI driver 就不会尝试删除我手工创建的 EBS 磁盘快照。

对 GCP，你必须手工拼这个字符串——加上完整 project ID 和 snapshot ID。对 AWS，它就是纯快照 ID。

VSC 还需要指定哪个 VolumeSnapshot（VS）会使用它，所以 VSC 与 VS 是互相引用的。

现在我可以从上面的 VS 创建 PersistentVolumeClaim 了。先设置好这一点很重要：

```
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
 name: postgres-pv-claim
 namespace: sandbox01
spec:
 dataSource:
   kind: VolumeSnapshot
   name: postgresql-orders-db-snap
   apiGroup: snapshot.storage.k8s.io
 accessModes:
   - ReadWriteOnce
 resources:
   requests:
     storage: 21Gi
```

如果默认 StorageClass 使用 [WaitForFirstConsumer](https://kubernetes.io/docs/concepts/storage/storage-classes/#volume-binding-mode) 策略，那么实际的云磁盘只会在某个 Pod 绑定该 PVC 时才从黄金快照创建出来。

现在我把这个 PVC 分配给我的 Pod（在我的例子里是 PostgreSQL），就像对待其他任何 PVC 一样。

```
kubectl -n <namespace> get volumesnapshotContent,volumesnapshot,pvc,pod
```

VS 与 VSC 都应该是 *READYTOUSE* true，PVC 已绑定，Pod（来自 Deployment 或 StatefulSet）已运行。

**要继续使用我黄金快照里的数据，我只需要对下一个 Namespace 重复这套动作，就完成了！不必在数据复制过程上浪费时间和计算资源。**

---

## 总结

- **快照不等于复制**：本地存储的快照是元数据操作，云上虽然底层要经对象存储搬一次，但对 Kubernetes 用户来说同样是不占集群资源的原子操作。
- **障碍是租户边界，不是技术能力**：VolumeSnapshot 的命名空间级约束是 RBAC 与配额模型的必然结果，所以解法只能是「管理员从外部导入」，不能靠放宽权限。
- **对象关系必须先理清**：VSC（集群级，一份）↔ VS（命名空间级，每团队一份）↔ PVC（命名空间级），三者的名字与引用必须一一对应，缺一环 PVC 就永远 Pending。
- **`deletionPolicy: Retain` 是安全阀**：黄金快照是集群外手工创建的资产，误设为 `Delete` 会让 CSI driver 在清理时把云上快照一起删掉，这属于不可恢复的误操作。
- **两个云的字符串格式不同**：AWS 给纯 `snap-...` ID，GCP 需要手工拼 `gcp/projects/<project>/global/snapshots/<id>`，这是最容易照着文档抄错的地方。
- **`WaitForFirstConsumer` 会改变时序**：磁盘在 Pod 绑定 PVC 时才真正创建，因此「PVC 创建成功」不代表快照已克隆完成，排查时要看 Pod 是否已经调度。

一句话：不要复制数据，复制快照——把「一份数据变成多份」的工作交给存储后端的写时复制，Kubernetes 侧只负责把引用关系搭对。

# Kubernetes 中的动态供给与 StorageClass

> 原文标题：Dynamic Provisioning and Storage Classes in Kubernetes
> 原文链接：https://kubernetes.io/blog/2017/03/dynamic-provisioning-and-storage-classes-kubernetes/
> 发布日期：2017-03-29
> 原文作者：Saad Ali（Google）、Michelle Au（Google）、Matthew De Lio（Google）

---

## 核心要点

- 动态供给（dynamic provisioning）在 Kubernetes 1.6 从 beta 转为 **stable**，存储卷可以在 PVC 提交时按需创建，管理员不必再预先向云或存储厂商申请卷、再手工建 PV 对象。
- StorageClass 是动态供给的基石：它只是一份「蓝图」，指定 provisioner 和平台参数（如 `type: pd-ssd`），把底层存储实现从用户视角里抽象掉。
- 语义分三种，差别只在 `storageClassName` 写什么：**不写** → 用默认 StorageClass；**写成空字符串 `''`** → 关闭动态供给，退回旧式「绑定已有 PV」；**写成具体名字** → 用匹配的类，类不存在则 PVC 失败。
- 1.6 起 Kubernetes 通过 add-on manager 为 AWS（`gp2`/`aws-ebs`）、Azure（`standard`/`azure-disk`）、GCP（`standard`/`gce-pd`）、OpenStack（`standard`/`cinder`）、vSphere（`thin`/`vsphere-volume`）预装默认 StorageClass，用户无需填 `storageClassName`。
- 动态供给的 PV 默认回收策略是 **`delete`**：删掉 PVC 就删掉后端卷，数据大概率不可恢复；要留数据必须在 PV 建好后手动改成 `retain`。
- 默认 StorageClass 的开关是注解 `storageclass.beta.kubernetes.io/is-default-class`；把它移除或置为 false 即可关掉 defaulting，PVC 随即退回绑定已有 PV 的老行为。

## 导读

存储是有状态容器能不能落地的前提。这篇文章讲的是一次「责任转移」：在 1.6 之前，管理员得先去云平台申请卷、再回 Kubernetes 建一个 PV 对象去表示它；1.6 之后，这两步被 StorageClass 加 provisioner 自动完成，用户提一个 PVC 就够了。文章先用一个 `storageClassName: gold` 的例子说明用法，然后把最容易踩坑的地方讲透——`storageClassName` 不写、写空串、写具体名字这三种情况，Kubernetes 的绑定行为完全不同，尤其是在集群里已经有历史 PV 的时候。接着是默认 StorageClass 的预装表、`delete` 回收策略的风险，以及五组 FAQ（用默认类、自建类、检查默认类、禁用默认类、给老 PV 补类）。读完你能判断升级到 1.6 时哪些 PVC 的行为会静默变化。

---

*编者按：本文是探讨 Kubernetes 1.6 新特性的[深度文章系列](https://kubernetes.io/blog/2017/03/five-days-of-kubernetes-1-6)中的一篇。*

**存储是运行有状态容器的关键一环**，Kubernetes 为此提供了强大的原语。动态卷供给（dynamic volume provisioning）是 Kubernetes 独有的能力，它让存储卷可以按需创建。在动态供给出现之前，集群管理员必须手工调用云厂商或存储厂商的接口去申请新卷，然后创建 PersistentVolume 对象在 Kubernetes 里表示它。有了动态供给，这两步被自动化，管理员不再需要预先供给存储。取而代之的是，存储资源可以按 StorageClass 对象指定的 provisioner 动态供给（参见[用户指南](https://kubernetes.io/docs/user-guide/persistent-volumes/index#storageclasses)）。StorageClass 本质上是一份蓝图，它把底层存储厂商、以及磁盘类型（例如 SSD 与标准盘）之类的其他参数一并抽象掉。

StorageClass 使用与存储平台或云厂商绑定的 provisioner，让 Kubernetes 能访问实际使用的物理介质。Kubernetes 已经内置了几个 in-tree 的存储 provisioner（参见[用户指南](https://kubernetes.io/docs/user-guide/persistent-volumes/index#provisioner)），此外现在还支持 out-of-tree 的 provisioner（参见 [kubernetes-incubator](https://github.com/kubernetes-incubator/external-storage)）。

在 [Kubernetes 1.6 版本](https://kubernetes.io/blog/2017/03/kubernetes-1-6-multi-user-multi-workloads-at-scale)中，**动态供给被提升为 stable**（它在 1.4 进入 beta）。这是补完 Kubernetes 存储自动化愿景的一大步：管理员可以控制资源如何被供给，用户则能把注意力更多放在应用本身。伴随这些好处而来的，是**几处面向用户的重要变化（下文详述），在用 Kubernetes 1.6 之前必须理解**。

> 💡 **译注**：这里的「stable」是一个 API 生命周期承诺，不是「功能可用」的意思。进入 stable 意味着对象从 `storage.k8s.io/v1beta1` 升到 `storage.k8s.io/v1`、字段不再随意改动、升级时要考虑已有对象的兼容性。文章反复强调「升级前必须理解」，原因正是 beta 到 stable 之间可能发生了默认值变化，而 PVC 的默认行为一旦变了，用户不做任何操作也会受影响。

**StorageClass 及其用法**

StorageClass 是动态供给的基础，它让集群管理员可以为底层存储平台定义抽象。用户只需在 PersistentVolumeClaim（PVC）里通过 `storageClassName` 参数按名字引用 StorageClass。

下面的例子中，一个 PVC 引用了名为 `gold` 的 StorageClass。

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: mypvc
  namespace: testns
spec:
  accessModes:
  - ReadWriteOnce
  resources:
    requests:
      storage: 100Gi
  storageClassName: gold
```

为了推广动态供给的使用，这个特性允许集群管理员指定一个**默认** StorageClass。存在默认类时，用户创建 PVC 可以不写 `storageClassName`，从而进一步减少用户需要了解底层存储厂商的负担。使用默认 StorageClass 时，创建 PersistentVolumeClaim（PVC）有几个运维上的微妙之处需要留意，如果你已经有想复用的现存 PersistentVolume（PV），这一点尤其重要：

- 已经「Bound」到某个 PVC 的 PV，在升级到 1.6 后保持绑定

  - 除非用户手动添加，否则这些 PV 不会关联任何 StorageClass
  - 如果 PV 变为「Available」（即你删除了 PVC、对应的 PV 被回收），那么它受下述规则约束
- 如果 PVC 里**没有指定** `storageClassName`，供给时**将使用默认 StorageClass**

  - 现存且「Available」但没有默认 StorageClass 标签的 PV，**不会被考虑**绑定给该 PVC
- 如果 PVC 里 `storageClassName` **被设为空字符串（`''`）**，则不使用任何 StorageClass（即该 PVC 的动态供给被禁用）

  - 现存且「Available」的 PV（没有指定 `storageClassName` 的那些）**会被考虑**绑定给该 PVC
- 如果 `storageClassName` 被设为某个具体值，则使用与之匹配的 StorageClass

  - 现存且「Available」、`storageClassName` 与之匹配的 PV **会被考虑**绑定给该 PVC
  - 如果对应的 StorageClass 不存在，PVC 会失败

为了减轻集群里设置默认 StorageClass 的负担，从 1.6 开始，Kubernetes 安装时（通过 add-on manager）会为若干云厂商安装默认 StorageClass。要使用这些默认 StorageClass，用户**不需要**按名字引用它们——也就是 PVC 里不必写 `storageClassName`。

下面的表格给出各云厂商预装的默认 StorageClass，以及这些默认值使用的具体参数。

| 云厂商 | 默认 StorageClass 名 | 默认 Provisioner |
| --- | --- | --- |
| Amazon Web Services | gp2 | aws-ebs |
| Microsoft Azure | standard | azure-disk |
| Google Cloud Platform | standard | gce-pd |
| OpenStack | standard | cinder |
| VMware vSphere | thin | vsphere-volume |

虽然这些预装默认 StorageClass 的选取对多数存储用户而言算「合理」，[这份指南](https://kubernetes.io/docs/tasks/administer-cluster/change-default-storage-class/)说明了如何指定你自己的默认类。

下图是这四层之间的分工关系——注意契约只在两个地方：PVC 只认 StorageClass 的名字，StorageClass 只认 provisioner 的名字。

![四层解耦：PVC 表达需求，StorageClass 是不含具体卷的蓝图，provisioner 吸收各平台的差异，最终落到一个带回收策略的 PV。换云厂商只需要换 provisioner，用户的 PVC 不用动。](/images/posts/kubernetes/147-dynamic-provisioning-and-storage-classes-kubernetes/01-layer-decoupling.svg)

**动态供给的卷与回收策略**

所有 PV 都带一个回收策略，它决定 PV 从某个 claim 释放之后会怎样（参见[用户指南](https://kubernetes.io/docs/user-guide/persistent-volumes/#reclaiming)）。由于动态供给的目标是彻底自动化存储资源的生命周期，动态供给卷的默认回收策略是「delete」。这意味着当 PersistentVolumeClaim（PVC）被释放后，动态供给的卷会在存储厂商那边被取消供给（删除），数据很可能无法找回。如果这不是你想要的行为，用户必须在卷供给完成之后，修改对应 PersistentVolume（PV）对象上的回收策略。

**如何修改动态供给卷的回收策略？**

你可以编辑 PV 对象，把 `persistentVolumeReclaimPolicy` 字段改成想要的值来修改回收策略。关于各种回收策略的更多信息见[用户指南](https://kubernetes.io/docs/user-guide/persistent-volumes/#reclaim-policy)。

下图是提交 PVC 之后，控制器在中间完成的那两步：

![动态供给链路：PVC 只写 storageClassName，StorageClass 提供 provisioner 与参数，控制器据此在后端建卷、登记 PV，并让 PVC 直接进入 Bound——不再经过 Pending 等待人工匹配。](/images/posts/kubernetes/147-dynamic-provisioning-and-storage-classes-kubernetes/02-provisioning-flow.svg)

**常见问题**

**如何使用默认 StorageClass？**

如果你的集群里有一个满足需求的默认 StorageClass，那么你只需要创建 PersistentVolumeClaim（PVC），剩下的由默认 provisioner 负责——不必指定 `storageClassName`：

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: mypvc
  namespace: testns
spec:
  accessModes:
  - ReadWriteOnce
  resources:
    requests:
      storage: 100Gi
```

**我可以添加自己的 StorageClass 吗？**

可以。要添加自己的 StorageClass，先确认哪些 provisioner 能在你的集群里工作。然后创建一个按需定制参数的 StorageClass 对象（详见用户指南）。对多数用户来说，最简单的做法是写一个 yaml 文件，再用 `kubectl create -f` 应用它。下面是为 Google Cloud Platform 创建名为 `gold`、产出 `pd-ssd` 的 StorageClass 示例。由于集群里可以存在多个类，管理员可以让默认类继续服务大多数负载（它用的是 `pd-standard`），而把 `gold` 类留给需要额外性能的负载。

```yaml
kind: StorageClass
apiVersion: storage.k8s.io/v1
metadata:
  name: gold
provisioner: kubernetes.io/gce-pd
parameters:
  type: pd-ssd
```

**如何检查是否已安装默认 StorageClass？**

你可以用 kubectl 检查 StorageClass 对象。下面的例子里有两个 StorageClass：`gold` 和 `standard`。`gold` 是用户定义的，`standard` 由 Kubernetes 安装且是默认类。

```
$ kubectl get sc
NAME                 TYPE
gold                 kubernetes.io/gce-pd
standard (default)   kubernetes.io/gce-pd
```

```
$ kubectl describe storageclass standard
Name:     standard
IsDefaultClass: Yes
Annotations: storageclass.beta.kubernetes.io/is-default-class=true
Provisioner: kubernetes.io/gce-pd
Parameters: type=pd-standard
Events:         <none>
```

**我可以删除或关掉默认 StorageClass 吗？**

你无法删除所提供的默认 StorageClass 对象。它们作为集群 addon 安装，删除后会被重新创建。

不过，你可以通过移除（或置为 false）下面这个注解来关闭 defaulting 行为：`storageclass.beta.kubernetes.io/is-default-class`。

如果没有任何 StorageClass 对象带这个默认注解，那么（未指定 StorageClass 的）PersistentVolumeClaim 对象不会触发动态供给。它们会退回到旧式行为，绑定到一个可用的 PersistentVolume 对象上。

> 💡 **译注**：这里藏着一个容易被忽略的不对称：默认类是「删不掉、只能关」，而用户自建的类是普通对象、能随便删。所以集群里那份 `standard` 会一直存在，你想改用自定义默认类时，正确做法是先把 `standard` 的 `is-default-class` 注解关掉、再给自己的类加上该注解——两个默认类同时存在时行为未定义，不要留这种状态。

**我可以把已有的 PV 指派到某个 StorageClass 吗？**

可以，编辑相应的 PV 对象，把 `storageClassName` 字段设置为想要的值，就能给已有 PV 指派 StorageClass。

**如果我删除一个 PersistentVolumeClaim（PVC）会发生什么？**

如果卷是动态供给的，默认回收策略是「delete」。这意味着默认情况下，PVC 被删除时，底层的 PV 和存储资产也会被删除。如果你想保留卷上存的数据，必须在 PV 供给完成之后把回收策略从「delete」改为「retain」。

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 加入面向布道者的社区门户 [K8sPort](http://k8sport.org/)
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 关注 Twitter [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- [下载](http://get.k8s.io/) Kubernetes

---

## 总结

1. **动态供给解决的是「预供给」这一步**。以前是「先找厂商要卷、再手工建 PV」，现在是「提 PVC、控制器按 StorageClass 建卷建 PV」。省掉的不只是人工，还有为每个新命名空间提前规划存储的前置成本。
2. **`storageClassName` 的三种写法必须分清**。留空 = 走默认类；写 `''` = 关掉动态供给、退回绑定已有 PV；写具体名字 = 用该类，类不存在则 PVC 永久 Pending 并报错。升级到 1.6 时行为变化最可能来自第一种，因为默认类被预装后，原本「找不到 PV 就 Pending」的 PVC 会突然自动建卷。
3. **默认类让 PVC 变成「隐式请求」**。PVC 不写类名也会触发供给，对用户更友好，但对管理员意味着账单会在无人显式申请存储的情况下增长。要控住成本，就把默认类指向便宜的盘型（如 `standard`/`pd-standard`），把高性能盘留成显式类。
4. **`delete` 默认回收策略是最危险的一处默认值**。删 PVC 顺带删后端卷，且数据大概率不可恢复。凡是有数据需要留存的工作负载，必须在 PV 建好后把 `persistentVolumeReclaimPolicy` 改成 `retain`——注意是建好之后改 PV，PVC 上没有这个开关。
5. **默认类不可删、只可关**。想换默认类，用 `storageclass.beta.kubernetes.io/is-default-class` 注解做切换，并确保同一时刻只有一个类带这个注解。
6. **历史 PV 不会自动获得 StorageClass**。已 Bound 的 PV 升级后依然没有类，可用但不再参与新 PVC 的匹配；需要纳管就手动补 `storageClassName` 字段。

一句话概括：动态供给把存储从「管理员预先采购的资产」变成了「用户声明即得的资源」，代价是几处默认值（默认类、`delete` 回收策略）会在你没注意的时候生效，升级前务必逐个对照。

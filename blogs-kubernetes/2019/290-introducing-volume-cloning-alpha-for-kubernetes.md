# Kubernetes 卷克隆 Alpha 版介绍

> 原文标题：Introducing Volume Cloning Alpha for Kubernetes
> 原文链接：https://kubernetes.io/blog/2019/06/21/introducing-volume-cloning-alpha-for-kubernetes/
> 发布日期：2019-06-21
> 原文作者：John Griffith (Red Hat)

---

## 核心要点

- Kubernetes v1.15 引入 **volume cloning 的 alpha 支持**：可以用同名空间内已有卷的内容创建一个新卷，全程通过 Kubernetes API 完成。
- 克隆没有引入任何新对象，而是把 `PersistentVolumeClaim.DataSource` 的 `kind` 从只允许 `VolumeSnapshot` 扩展到也允许 `PersistentVolumeClaim`。
- 克隆**只支持 CSI driver**，in-tree 与 Flex 插件都不支持；CSI driver 必须实现 `CLONE_VOLUME` 能力。
- 使用前需在 API server 上开启 `--feature-gates=VolumePVCDataSource=true`（alpha 阶段默认关闭），且源与目标 PVC 必须在**同一 namespace**。
- 目标 PVC 的 `storage` 容量必须显式指定且 **≥ 源卷容量**。
- alpha 阶段有两个限制：**不支持跨 namespace 克隆，也不支持跨 storage class（后端）克隆**；计划在 1.16 推进到 beta。

## 导读

这篇文章回答的是「在 Kubernetes 里复制一个已有卷，最规范的做法是什么」。答案是：不要在存储系统里手工操作，而是用一个指向源 PVC 的 `dataSource` 声明，让 CSI driver 在供应新卷时把数据复制过去。文章说清了克隆与快照的差别、为什么这件事必须由 API 层统一表达，以及启用它需要的三个前置条件。读完你能写出一个可用的克隆 PVC，并知道自己手上的存储后端是否根本不可能支持。

---

Kubernetes v1.15 引入了 volume cloning 的 alpha 支持。该特性允许你使用用户 namespace 中已有卷的内容，通过 Kubernetes API 创建新卷。

## 什么是克隆？

许多存储系统都提供创建卷「克隆」的能力。克隆是已有卷的副本，它在系统上是一个独立的唯一卷，但源卷上的数据被复制到了目标（克隆）。克隆与快照相似，都是卷在某个时间点的副本，但克隆不是从卷创建一个新的快照对象，而是创建一个新的独立卷——有时这被理解为「预先填充新建的卷」。

{{< figure src="/images/posts/kubernetes/290-introducing-volume-cloning-alpha-for-kubernetes/01-clone-flow.svg"
    caption="克隆的调用链：用户在 PVC 的 dataSource 中引用同 namespace 的源 PVC，kube-apiserver 触发供应，由实现了 CLONE_VOLUME 的 CSI driver 把源卷数据复制进新卷。" >}}

## 为什么要给 Kubernetes 加上克隆

Kubernetes 的卷插件系统已经提供了一个强大的抽象，把块存储与文件存储的供应、挂载、挂接自动化了。

支撑这一切的是 Kubernetes 的工作负载可移植性目标：Kubernetes 旨在在分布式系统应用与底层集群之间建立抽象层，让应用不必关心自己所运行集群的具体细节，应用部署也不需要任何特定的存储设备知识。

[Kubernetes Storage SIG](https://github.com/kubernetes/community/tree/master/sig-storage) 把克隆操作认定为许多有状态工作负载的关键能力。例如，数据库管理员可能希望复制一个数据库卷，并基于已有数据库再创建一个实例。

通过在 Kubernetes API 中提供触发克隆操作的标准方式，Kubernetes 用户现在可以处理这类场景，而不必绕过 Kubernetes API（也就是不必手工执行存储系统特有的操作）。虽然克隆在行为上类似于「先给卷创建快照、再用快照创建卷」，但克隆操作更简洁，对许多后端设备来说也更高效。

Kubernetes 用户现在可以把克隆操作以集群无关的方式纳入自己的工具与策略，并且放心地知道：无论底层存储是什么，它在任意 Kubernetes 集群上都能工作。

## Kubernetes API 与克隆

Kubernetes 中的克隆特性通过 `PersistentVolumeClaim.DataSource` 字段启用。在 v1.15 之前，唯一允许用作 dataSource 的对象类型是 `VolumeSnapshot`。克隆特性扩展了允许的 `PersistentVolumeclaim.DataSource.Kind` 字段，使其不仅允许 `VolumeSnapshot`，也允许 `PersistentVolumeClaim`。既有行为没有改变。

启用克隆没有引入任何新对象。相反，是 PersistentVolumeClaim 对象中已有的 dataSource 字段被扩展，能够接受同一 namespace 中已有 PersistentVolumeClaim 的名字。需要强调的是，从用户视角看，克隆就是另一个 PersistentVolume 和 PersistentVolumeClaim，唯一的区别在于这个 PersistentVolume 在创建时会被另一个 PersistentVolume 的内容填充。创建完成后，它的行为与任何其他 Kubernetes PersistentVolume 完全一样，遵循同样的规则。

## 哪些卷插件支持 Kubernetes 克隆？

Kubernetes 支持三种类型的卷插件：in-tree、Flex 和 [Container Storage Interface](https://github.com/container-storage-interface/spec/blob/master/spec.md)（CSI）。详情见 [Kubernetes Volume Plugin FAQ](https://github.com/kubernetes/community/blob/master/sig-storage/volume-plugin-faq.md)。

克隆仅支持 CSI driver（不支持 in-tree 或 Flex）。要使用 Kubernetes 克隆特性，请确保集群中已部署实现了克隆的 CSI Driver。
当前支持克隆的 CSI driver 列表见 [CSI Drivers 文档](https://kubernetes-csi.github.io/docs/drivers.html)。

## Kubernetes 克隆的前置要求

在使用 Kubernetes Volume Cloning 之前，你必须：

- 确保实现了克隆的 CSI driver 已部署并在 Kubernetes 集群中运行。
- 通过新的 Kubernetes feature gate 启用 Kubernetes Volume Cloning（alpha 阶段默认关闭）：
  - 在 API server 二进制上设置以下参数：`--feature-gates=VolumePVCDataSource=true`
- 源与目标 claim 必须在同一 namespace。

## 用 Kubernetes 创建克隆

要供应一个预先填充了已有 Kubernetes Volume 数据的新卷，请使用 `PersistentVolumeClaim` 中的 dataSource 字段。这里有三个参数：

- name —— 作为源的 `PersistentVolumeClaim` 对象名
- kind —— 必须是 `PersistentVolumeClaim`
- apiGroup —— 必须是 `""`

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: pvc-clone
  Namespace: demo-namespace
spec:
  storageClassName: csi-storageclass
  dataSource:
    name: src-pvc
    kind: PersistentVolumeClaim 
    apiGroup: ""
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 1Gi # NOTE this capacity must be specified and must be >= the capacity of the source volume
```

当 `PersistentVolumeClaim` 对象被创建后，它将触发供应一个新卷，该卷预先填充了指定 `dataSource` 卷的数据。实现卷的克隆是 CSI 插件的唯一责任。

## 作为存储厂商，如何为我的 CSI driver 增加克隆支持？

关于如何在自己的 CSI 插件中实现克隆的更多信息，请参考 CSI 文档中的 [developing a CSI driver for Kubernetes](https://kubernetes-csi.github.io/docs/developing.html) 一节。

## alpha 阶段有哪些限制？

Kubernetes 克隆的 alpha 实现有以下限制：

- 不支持跨不同 namespace 克隆卷
- 不支持跨不同 storage class（后端）克隆卷

## 未来

视反馈与采用情况，Kubernetes 团队计划在 1.16 中把 CSI 克隆实现推进到 beta。

用户关于克隆的一个常见问题是「跨 namespace 克隆怎么办」。如前所述，当前版本要求源与目标在同一 namespace。不过已经在推进提出一个 namespace 转移 API，未来版本的 Kubernetes 可能提供把卷资源从一个 namespace 转移到另一个 namespace 的能力。该特性仍在讨论与设计当中，未来版本是否提供尚不确定。

## 如何了解更多？

关于克隆特性的更多文档，可以在[存储概念文档](https://k8s.io/docs/concepts/storage/volume-pvc-datasource.md)以及 [CSI 文档](https://kubernetes-csi.github.io/docs/volume-cloning.html)中找到。

## 如何参与？

这个项目与所有 Kubernetes 项目一样，是来自不同背景的众多贡献者共同努力的成果。

我们向 Kubernetes Storage SIG 与 CSI 社区中帮助评审该项目设计与实现的所有贡献者致以诚挚感谢，包括但不限于：

- Saad Ali ([saadali](https://github.com/saadali))
- Tim Hockin ([thockin](https://github.com/thockin))
- Jan Šafránek ([jsafrane](https://github.com/jsafrane))
- Michelle Au ([msau42](https://github.com/msau42))
- Xing Yang ([xing-yang](https://github.com/xing-yang))

如果你有兴趣参与 CSI 或 Kubernetes 存储系统中任何部分的设计与开发，欢迎加入 [Kubernetes Storage Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们正在快速成长，始终欢迎新贡献者。

> 💡 **译注**：为什么克隆一定要通过 `dataSource` 声明、而不是让用户自己 `cp`？关键在于「复制」这件事只有存储后端能做得好。CSI 的 `CLONE_VOLUME` 走的是后端原生的快照/克隆路径（例如块存储的 CoW），数据不经过节点、不占网络带宽；而在 Pod 里手工复制要先把源卷挂载到节点，再全量读一遍写一遍，卷越大越慢。把克隆声明成 PVC 字段还带来一个额外收益：它天然幂等、可纳入 GitOps 与准入策略，而手工复制无法被 API 审计。至于 `storage` 必须 ≥ 源卷容量，是因为 Kubernetes 在创建 PVC 时就要确定申请大小，它不会替你去后端查询源卷实际尺寸。

## 总结

- **克隆是 PVC 的字段扩展，不是新资源**：`dataSource.kind` 从只认 `VolumeSnapshot` 扩展到也认 `PersistentVolumeClaim`，其余行为完全不变，创建出来的 PV/PVC 与普通卷无差别。
- **适用边界**：只有实现了 `CLONE_VOLUME` 的 CSI driver 才能用；in-tree 与 Flex 插件一律不支持，跨 namespace 与跨 storage class 也不支持。
- **三个前置条件缺一不可**：CSI driver 就绪、API server 开启 `VolumePVCDataSource` feature gate、源与目标同 namespace。
- **容易踩的坑**：忘记写 `resources.requests.storage` 或写得比源卷小，会直接导致供应失败；`apiGroup` 必须是空字符串 `""`，写成别的值不生效。
- **跨 namespace 要等 API**：社区在讨论 namespace 转移 API，但文章明确说「可能提供也可能不提供」，不要把它当成已有能力来设计。
- **一句话**：克隆把「复制卷」从一次运维手工操作，变成一个可以写进 YAML 的声明。

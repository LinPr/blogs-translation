# Kubernetes v1.34：VolumeAttributesClass 让卷修改正式 GA

> 原文标题：Kubernetes v1.34: VolumeAttributesClass for Volume Modification GA
> 原文链接：https://kubernetes.io/blog/2025/09/08/kubernetes-v1-34-volume-attributes-class/
> 发布日期：2025-09-08

---

## 核心要点

- `VolumeAttributesClass` API 在 Kubernetes v1.34 正式晋级 General Availability（GA），成为稳定、可直接用于生产的卷属性修改接口。
- 它是一个集群级资源，由管理员预置"存储性能档位"，用户在 PVC 里用 `volumeAttributesClassName` 引用；改引用即可触发修改，不必重建卷。
- GA 相比 Beta 补了两块：一是修改失败时可以显式 cancel，把卷回退到上一个稳定配置；二是 ResourceQuota 可用 `scopeSelector` 定向引用特定 VolumeAttributesClass 的 PVC。
- 修改动作由 CSI driver 完成，因此"能不能改、能改哪些字段"取决于驱动与存储产品：文章明确列出 Amazon EBS CSI Driver 与 GCE Persistent Disk CSI Driver（`pd.csi.storage.gke.io`）。
- VolumeAttributesClass 本身不新增配额类型，配额治理仍走 ResourceQuota，只是多了"按类名"这个作用域维度。

## 导读

持久卷的容量可以扩，性能档位过去却只能靠重建 PVC、迁数据来换——VolumeAttributesClass 想解决的就是这件事：把"卷的属性"做成一个可引用的对象，改引用就等于改属性。v1.34 里它走完了 GA，意味着接口稳定、语义收敛。文章除了交代 GA 这件事，重点讲了从 Beta 到 GA 补上的两条失败路径能力：取消修改与按类限定配额，并给出目前明确支持的 CSI 驱动清单。读完你应该清楚：这个能力不是 Kubernetes 单方面给的，它是一条"Kubernetes 声明意图、驱动负责落地"的链路。

---

让用户可以动态修改卷属性的 `VolumeAttributesClass` API，已在 Kubernetes v1.34 中正式晋级 General Availability（GA）。这是一个重要的里程碑：从此你可以在 Kubernetes 内部、以稳健且稳定的方式调优持久存储。

## 什么是 VolumeAttributesClass？

它的本质是一个集群级（cluster-scoped）资源，定义了一组可变的卷参数。可以把它理解成存储的"profile"：集群管理员借此把不同的服务质量（QoS）等级或性能档位暴露给用户。

用户随后在 PersistentVolumeClaim（PVC）中指定 `volumeAttributesClassName`，声明自己想要哪一类属性。真正的动作通过 Container Storage Interface（CSI）完成：当引用某个 VolumeAttributesClass 的 PVC 被更新时，关联的 CSI driver 会与底层存储系统交互，把指定的变更应用到卷上。

{{< figure src="/images/posts/kubernetes/667-kubernetes-v1-34-volume-attributes-class/01-modify-flow.svg"
    caption="修改链路：PVC 只换一个类名引用，属性变更由 CSI driver 调用存储后端完成，不需要重建卷。" >}}

> 💡 **译注**：关键在于「谁真正执行修改」。VolumeAttributesClass 只是一组参数，Kubernetes 自己并不认识 IOPS、吞吐这些概念，把新参数下发到阵列的是各家的 CSI driver（对应 CSI 规范里的 `ControllerModifyVolume`）。所以「支持 VAC」不是一个二元开关，而是驱动与存储产品逐字段实现的结果——文章末尾专门列出驱动清单，原因就在这里。升级集群或换驱动之前，先确认你依赖的字段仍然支持。

这意味着你现在可以：

- **动态伸缩性能**：为繁忙的数据库提高 IOPS 或吞吐，为不那么关键的应用调低。
- **优化成本**：按当前需求随时调整属性，避免过度配置。
- **简化运维**：直接在 Kubernetes API 内管理卷修改，不再依赖外部工具或人工流程。

## 从 Beta 到 GA 有什么新变化

从 Beta 到 GA 有两项主要增强。

### 出错时支持取消

为了提升韧性与用户体验，GA 版本在请求的卷修改遇到错误时引入了显式的 cancel 支持。如果底层存储系统或 CSI driver 表明请求的变更无法应用（例如参数非法），用户可以取消该操作，把卷回退到之前稳定的配置，避免卷被留在不一致状态。

### 基于作用域的配额支持

VolumeAttributesClass 本身并没有新增配额类型，但可以配置 Kubernetes 控制面，对引用了特定 VolumeAttributesClass 的 PersistentVolumeClaim 强制配额。

实现方式是在 ResourceQuota 中使用 `scopeSelector` 字段，匹配 `.spec.volumeAttributesClassName` 被设为某个 VolumeAttributesClass 名称的 PVC。更多细节见[这里](https://kubernetes.io/docs/concepts/policy/resource-quotas/#resource-quota-per-volumeattributesclass)。

{{< figure src="/images/posts/kubernetes/667-kubernetes-v1-34-volume-attributes-class/02-beta-vs-ga.svg"
    caption="GA 相对 Beta 增加的两块能力：失败可取消（补齐失败路径），以及按 VolumeAttributesClass 限定配额（把类引用纳入治理）。" >}}

## 驱动支持 VolumeAttributesClass

- **Amazon EBS CSI Driver**：AWS EBS CSI driver 对 VolumeAttributesClass 有完整支持，可以动态修改 EBS 卷的类型（例如 gp2 改 gp3、io1 改 io2）、IOPS 与吞吐等参数。
- **Google Compute Engine (GCE) Persistent Disk CSI Driver（`pd.csi.storage.gke.io`）**：该驱动同样支持通过 VolumeAttributesClass 动态修改持久磁盘的属性，包括 IOPS 与吞吐。

## 联系我们

关于 VolumeAttributesClass 的任何咨询或具体问题，欢迎联系 [SIG Storage 社区](https://github.com/kubernetes/community/tree/master/sig-storage)。

## 总结

- **一句话结论**：v1.34 之后，"卷的性能档位"变成了一个可以随 PVC 改的引用，不必再为换 IOPS 重建卷。
- **边界在驱动侧**：Kubernetes 提供 API 与协调逻辑，能否修改、能改哪些字段由 CSI driver 和存储产品决定，落地前先核对驱动能力与版本。
- **失败路径是 GA 的重点**：`cancel` 让修改失败可回滚，卷不会被留在中间态；这比"成功路径能跑通"更影响生产可用性。
- **治理方式**：想按性能档位控制用量，用 ResourceQuota 的 `scopeSelector` 匹配 `.spec.volumeAttributesClassName`，而不是指望 VAC 自带配额。
- **与扩容的区别**：VAC 管的是卷的属性（卷类型、IOPS、吞吐），容量仍然是 PVC 的 `resources.requests.storage` 那条老路径，两者不要混为一谈。

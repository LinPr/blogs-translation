# Kubernetes 1.29：用 VolumeAttributesClass 修改卷属性

> 原文标题：Kubernetes 1.29: VolumeAttributesClass for Volume Modification
> 原文链接：https://kubernetes.io/blog/2023/12/15/kubernetes-1-29-volume-attributes-class/
> 发布日期：2023-12-15
> 原文作者：Sunny Song (Google)

---

## 核心要点

- v1.29 引入 alpha 特性：通过修改 PVC 上的 `volumeAttributesClassName` 来变更卷属性，第一次让 Kubernetes 原生支持「容量之外」的卷参数调整。
- 新增 `storage.k8s.io/v1alpha1` API 组，包含两个类型：`VolumeAttributesClass`（CSI 驱动定义的可变属性规范）与 `ModifyVolumeStatus`（`ControllerModifyVolume` 操作的状态对象）。
- 生效链条是：PVC spec 变化 → external-resizer 收到 informer 事件 → 触发 CSI `ControllerModifyVolume`；创建时 `CreateVolume` 会把 VolumeAttributesClass 的参数和 StorageClass 的参数合并应用。
- 启用条件是 `VolumeAttributesClass` feature gate 在 **kube-controller-manager 与 kube-apiserver** 上都打开，并且 CSI 驱动实现了 `ModifyVolume` API，两者缺一不可。
- 典型用法是给同一块盘在 `silver`（3000 IOPS / 50 吞吐）与 `gold`（4000 IOPS / 60 吞吐）之间切换，不必再直接调云厂商 API。

## 导读

Kubernetes 早就支持在线扩容卷的容量，但「IOPS 从 3000 调到 4000」这种属性变更一直没有原生入口——过去只能绕到云厂商控制台或 API 上改，改完还得自己保证 PV/PVC 的状态和真实设备一致。VolumeAttributesClass 就是为了补上这个缺口：它把 CSI 驱动的一组可变参数抽成一个集群级对象，让 PVC 通过切换类名来声明「我要什么性能档」。本文讲清它包含哪两个 API 类型、变更如何被 external-resizer 感知并转成 CSI 调用，以及这个 alpha 特性在三处要注意的开启前提。

---

Kubernetes v1.29 引入了一个 alpha 特性，支持通过修改 PersistentVolumeClaim（PVC）上指定的 `volumeAttributesClassName` 来变更卷。启用该特性后，Kubernetes 可以处理容量之外的卷属性更新。允许变更卷属性、而不必直接通过各 provider 的 API 去管理它，简化了当前的流程。

你可以在 Kubernetes 文档中读到 VolumeAttributesClass 的使用细节，也可以继续往下读，了解 Kubernetes 项目为什么要支持这个特性。

## VolumeAttributesClass

新的 `storage.k8s.io/v1alpha1` API 组提供两个新类型：

**VolumeAttributesClass**

表示由 CSI 驱动定义的可变卷属性的规范。该类可以在 PersistentVolumeClaim 的动态供给过程中指定，也可以在供给之后在 PersistentVolumeClaim 的 spec 中变更。

**ModifyVolumeStatus**

表示 `ControllerModifyVolume` 操作的状态对象。

启用这个 alpha 特性后，PersistentVolumeClaim 的 spec 会定义该 PVC 所使用的 VolumeAttributesClassName。在卷供给时，`CreateVolume` 操作会应用 VolumeAttributesClass 中的参数，连同 StorageClass 中的参数一起。

当 PVC spec 中的 volumeAttributesClassName 发生变化时，external-resizer sidecar 会收到 informer 事件。根据配置的当前状态，resizer 会触发一次 CSI ControllerModifyVolume。更多细节见 [KEP-3751](https://github.com/kubernetes/enhancements/blob/master/keps/sig-storage/3751-volume-attributes-class/README.md)。

下图是这个改动从 API 对象传播到 CSI 调用的完整链路：

{{< figure src="/images/posts/kubernetes/558-kubernetes-1-29-volume-attributes-class/01-modify-flow.svg"
    caption="VolumeAttributesClass 的生效链路：PVC spec 里换一个类名，external-resizer 通过 informer 感知后调用 CSI 的 ControllerModifyVolume，状态写回 ModifyVolumeStatus。" >}}

> 💡 **译注**：为什么要把卷属性抽成「类」而不是直接在 PVC 上写键值对？因为卷属性是驱动专属的、且需要被复用和版本化：IOPS/吞吐这种参数在 GCE PD、EBS、Ceph 上名字和取值完全不同，写成 PVC 上的散字段既没法校验也无法迁移。抽成 `VolumeAttributesClass` 之后，它就成了和 StorageClass 同构的集群级对象——运维定义档位，用户只写档位名，驱动负责翻译成真实参数。这也解释了为什么这个特性必须依赖 external-resizer：只有在 sidecar 里做，才能在不改 kubelet 和 CSI 规范的前提下完成「原地改属性」。

## 如何使用

如果你想在 alpha 阶段测试这个特性，需要在 `kube-controller-manager` 和 `kube-apiserver` 中启用相关 feature gate，使用 `--feature-gates` 命令行参数：

```
--feature-gates="...,VolumeAttributesClass=true"
```

它还要求 CSI 驱动实现了 ModifyVolume API。

### 用户流程

如果你想看到特性实际运行、并验证它在集群中工作正常，可以按下面的步骤尝试：

1. 定义一个 StorageClass 和 VolumeAttributesClass

   ```
   apiVersion: storage.k8s.io/v1
   kind: StorageClass
   metadata:
     name: csi-sc-example
   provisioner: pd.csi.storage.gke.io
   parameters:
     type: "hyperdisk-balanced"
   volumeBindingMode: WaitForFirstConsumer
   ```

   ```
   apiVersion: storage.k8s.io/v1alpha1
   kind: VolumeAttributesClass
   metadata:
     name: silver
   driverName: pd.csi.storage.gke.io
   parameters:
     provisioned-iops: "3000"
     provisioned-throughput: "50"
   ```
2. 定义并创建 PersistentVolumeClaim

   ```
   apiVersion: v1
   kind: PersistentVolumeClaim
   metadata:
     name: test-pv-claim
   spec:
     storageClassName: csi-sc-example
     volumeAttributesClassName: silver
     accessModes:
       - ReadWriteOnce
     resources:
       requests:
         storage: 64Gi
   ```
3. 用下面的命令确认 PersistentVolumeClaim 已被正确供给：

   ```
   kubectl get pvc
   ```
4. 创建一个新的 VolumeAttributesClass：gold

   ```
   apiVersion: storage.k8s.io/v1alpha1
   kind: VolumeAttributesClass
   metadata:
     name: gold
   driverName: pd.csi.storage.gke.io
   parameters:
     iops: "4000"
     throughput: "60"
   ```
5. 用新的 VolumeAttributesClass 更新 PVC 并 apply：

   ```
   apiVersion: v1
   kind: PersistentVolumeClaim
   metadata:
     name: test-pv-claim
   spec:
     storageClassName: csi-sc-example
     volumeAttributesClassName: gold
     accessModes:
       - ReadWriteOnce
     resources:
       requests:
         storage: 64Gi
   ```
6. 用下面的命令确认 PersistentVolumeClaims 已带上更新后的 VolumeAttributesClass 参数：

   ```
   kubectl describe pvc <PVC_NAME>
   ```

## 下一步

- 关于设计的更多信息，见 [VolumeAttributesClass KEP](https://kep.k8s.io/3751)
- 你可以在 [项目看板](https://github.com/orgs/kubernetes-csi/projects/72)上查看或评论 VolumeAttributesClass 的进展
- 为了把这个特性推进到 beta，我们需要社区反馈，所以这里发出行动号召：为 CSI 驱动添加支持、试用这个特性、思考它能如何帮助你的用户解决他们遇到的问题……

## 参与其中

我们一直欢迎新的贡献者。如果你想参与，可以加入我们的 [Kubernetes 存储特别兴趣小组](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。

如果你想分享反馈，可以在我们的[公开 Slack 频道](https://app.slack.com/client/T09NY5SBT/C09QZFCE5)上提出。

特别感谢所有提供了出色评审、分享了宝贵见解并帮助实现该特性的贡献者（按字母顺序）：

- Baofa Fan (calory)
- Ben Swartzlander (bswartz)
- Connor Catlett (ConnorJC3)
- Hemant Kumar (gnufied)
- Jan Šafránek (jsafrane)
- Joe Betz (jpbetz)
- Jordan Liggitt (liggitt)
- Matthew Cary (mattcary)
- Michelle Au (msau42)
- Xing Yang (xing-yang)

## 总结

- **补的是「容量之外」的空白**：以前的在线扩缩只覆盖 `requests.storage`，IOPS、吞吐这类属性只能去云厂商侧改；VolumeAttributesClass 让它们也变成 Kubernetes 里的声明式对象。
- **三个前提缺一不可**：`VolumeAttributesClass` gate 必须在 kube-apiserver 与 kube-controller-manager 上同时开启、CSI 驱动实现 `ModifyVolume`、external-resizer 版本要跟得上。
- **创建与变更走两条不同的路径**：创建时属性由 `CreateVolume` 与 StorageClass 参数合并应用；变更时由 external-resizer 捕获 informer 事件后调用 `ControllerModifyVolume`。
- **alpha 阶段不要用在生产**：API 组是 `storage.k8s.io/v1alpha1`，字段和语义都可能在 beta 前调整，且失败状态如何暴露仍在通过 `ModifyVolumeStatus` 打磨。
- **它把「性能档位」变成了可运维的抽象**：运维定义 silver/gold 这类档位，用户只写类名，驱动负责翻译成真实参数——这也是它值得进入 beta 的关键理由。

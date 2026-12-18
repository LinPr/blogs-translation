# Kubernetes 1.29：PersistentVolume 的单 Pod 访问模式晋升为稳定版

> 原文标题：Kubernetes 1.29: Single Pod Access Mode for PersistentVolumes Graduates to Stable
> 原文链接：https://kubernetes.io/blog/2023/12/18/read-write-once-pod-access-mode-ga/
> 发布日期：2023-12-18
> 原文作者：Chris Henzie (Google)

---

## 核心要点

- `ReadWriteOncePod` 在 v1.22 引入（alpha）、v1.27 默认可用（beta），v1.29 正式 GA，API 始终识别该访问模式。
- 它把卷的读者从「一个节点上的多个 Pod」收紧到「整个集群里唯一一个 Pod」，正好覆盖单写者存储的语义。
- 只支持 CSI 卷，且对三个 sidecar 有最低版本要求：csi-provisioner v3.0.0+、csi-attacher v3.3.0+、csi-resizer v1.3.0+。
- 用法只是在 PVC 的 `accessModes` 里写 `ReadWriteOncePod`，配合支持动态供应的插件即可自动创建同模式的 PV。
- 关键区别在约束粒度：`ReadWriteOnce` 约束的是节点，`ReadWriteOncePod` 约束的是 Pod；第二个 Pod 会在挂载阶段被拒绝，而不是先跑起来再报 I/O 错误。

## 导读

有状态负载最怕的事故之一是「两个 Pod 同时写同一个卷」——文件系统不保证并发写的正确性，最后坏的是数据而不是进程。Kubernetes 早先的 `ReadWriteOnce` 听起来像「一个 Pod 写」，实际约束的粒度是**节点**：同一节点上的两个 Pod 可以同时挂同一个卷。`ReadWriteOncePod` 补的正是这个缺口，用集群级而非节点级的独占，把「单写者」这件事交给 API 保证。本文说明这个访问模式到底约束什么、在 v1.29 里处于什么状态、使用前必须把哪些 CSI sidecar 升到哪个版本，以及怎么写出最小的 PVC。读完你能判断自己的有状态服务是否该换用它，以及升级路径上第一个要检查的组件是什么。

---

随着 Kubernetes v1.29 发布，`ReadWriteOncePod` 卷访问模式晋升为正式可用（general availability）：它已成为 Kubernetes 稳定 API 的一部分。本文会细看这个访问模式以及它做了什么。

## 什么是 `ReadWriteOncePod`？

`ReadWriteOncePod` 是 [PersistentVolume](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#persistent-volumes)（PV）与 [PersistentVolumeClaim](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#persistentvolumeclaims)（PVC）的一种访问模式，在 Kubernetes v1.22 中引入。该访问模式让你能够把卷的访问限制在集群中的单个 Pod 上，从而确保同一时刻只有一个 Pod 能写入该卷。这对需要单写者访问存储的有状态负载尤其有用。

关于访问模式的更多背景，以及 `ReadWriteOncePod` 的工作方式，请阅读 2021 年那篇 *Introducing Single Pod Access Mode for PersistentVolumes* 中的[什么是访问模式，它们为什么重要？](https://kubernetes.io/blog/2021/09/13/read-write-once-pod-access-mode-alpha/#what-are-access-modes-and-why-are-they-important)。

![约束范围的区别：ReadWriteOnce 只禁止跨节点挂载，同节点上的多个 Pod 仍可共享同一个卷；ReadWriteOncePod 把读者锁定为集群内唯一的 Pod，第二个 Pod 无论调度到哪里，都会在挂载阶段被拒绝。](/images/posts/kubernetes/560-read-write-once-pod-access-mode-ga/01-rwo-vs-rwop.svg)

## 如何开始使用 `ReadWriteOncePod`？

`ReadWriteOncePod` 卷访问模式在 Kubernetes v1.27 及之后的版本中默认可用。在 Kubernetes v1.29 及更高版本中，Kubernetes API 始终识别该访问模式。

注意 `ReadWriteOncePod` [仅支持 CSI 卷](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#access-modes)，在使用该特性之前，你需要把下列 [CSI sidecar](https://kubernetes-csi.github.io/docs/sidecar-containers.html) 升级到这些版本或更高：

- [csi-provisioner:v3.0.0+](https://github.com/kubernetes-csi/external-provisioner/releases/tag/v3.0.0)
- [csi-attacher:v3.3.0+](https://github.com/kubernetes-csi/external-attacher/releases/tag/v3.3.0)
- [csi-resizer:v1.3.0+](https://github.com/kubernetes-csi/external-resizer/releases/tag/v1.3.0)

要开始使用 `ReadWriteOncePod`，你需要创建一个带 `ReadWriteOncePod` 访问模式的 PVC：

```
kind: PersistentVolumeClaim
apiVersion: v1
metadata:
  name: single-writer-only
spec:
  accessModes:
  - ReadWriteOncePod # Allows only a single pod to access single-writer-only.
  resources:
    requests:
      storage: 1Gi
```

如果你的存储插件支持[动态供应（Dynamic provisioning）](https://kubernetes.io/docs/concepts/storage/dynamic-provisioning/)，那么新建的 PersistentVolume 会自动带上 `ReadWriteOncePod` 访问模式。

关于把已有卷迁移到 `ReadWriteOncePod` 的细节，请阅读[迁移已有的 PersistentVolume](https://kubernetes.io/blog/2021/09/13/read-write-once-pod-access-mode-alpha/#migrating-existing-persistentvolumes)。

> 💡 **译注**：为什么这个模式必须依赖 CSI sidecar 的版本？访问模式的裁决发生在「挂载」这一步，而挂载是由 external-attacher 调 `ControllerPublishVolume` 完成的。老版本 attacher 只懂把「同一节点」作为独占条件，根本没有把 Pod 维度传下去，于是 PVC 上写了 `ReadWriteOncePod` 也只会退化成 `ReadWriteOnce`——看起来生效了，实际仍是同一节点多 Pod 共享。这也是为什么升级顺序必须是先 sidecar 后 PVC，反过来会得到静默的弱保证。

## 如何了解更多？

关于 `ReadWriteOncePod` 访问模式以及 CSI 规范变更的动机，请参阅这几篇博客：[alpha](https://kubernetes.io/blog/2021/09/13/read-write-once-pod-access-mode-alpha)、[beta](https://kubernetes.io/blog/2023/04/20/read-write-once-pod-access-mode-beta)，以及 [KEP-2485](https://github.com/kubernetes/enhancements/blob/master/keps/sig-storage/2485-read-write-once-pod-pv-access-mode/README.md)。

## 如何参与？

[Kubernetes #csi Slack 频道](https://kubernetes.slack.com/messages/csi)以及 [SIG Storage 的各类沟通渠道](https://github.com/kubernetes/community/blob/master/sig-storage/README.md#contact)都是联系 SIG Storage 与 CSI 团队的好方式。

特别感谢以下各位，他们细致的评审与反馈帮助塑造了这个特性：

- Abdullah Gharaibeh (ahg-g)
- Aldo Culquicondor (alculquicondor)
- Antonio Ojea (aojea)
- David Eads (deads2k)
- Jan Šafránek (jsafrane)
- Joe Betz (jpbetz)
- Kante Yin (kerthcet)
- Michelle Au (msau42)
- Tim Bannister (sftim)
- Xing Yang (xing-yang)

如果你有兴趣参与 CSI 或 Kubernetes 存储系统任一环节的设计与开发，欢迎加入 [Kubernetes Storage Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们正在快速成长，始终欢迎新的贡献者。

---

## 总结

- `ReadWriteOnce` 约束节点、`ReadWriteOncePod` 约束 Pod，这是两者唯一但决定性的差别；选错不会报错，只会在并发写时坏数据。
- GA 的含义是「API 层面永远识别」，但不代表你的存储已经支持：CSI 驱动必须实现相应的能力，否则 PVC 会停在 Pending。
- 三个 sidecar 的最低版本（v3.0.0 / v3.3.0 / v1.3.0）不是建议而是前提，尤其是 attacher，它负责在挂载时执行单 Pod 独占判定。
- 适合的场景是明确只允许一个写者的有状态服务；多副本共享读仍应使用 `ReadOnlyMany`，不要用 `ReadWriteOncePod` 去凑。
- 迁移已有卷需要重建 PVC/PV 关系，不能原地改 `accessModes`，这一点在正式切换前要排进变更窗口。

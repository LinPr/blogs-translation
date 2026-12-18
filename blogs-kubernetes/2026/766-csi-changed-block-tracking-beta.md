# Kubernetes Changed Block Tracking API：Beta 阶段有哪些不同

> 原文标题：Kubernetes Changed Block Tracking API - Beta Differences
> 原文链接：https://kubernetes.io/blog/2026/09/14/csi-changed-block-tracking-beta/
> 发布日期：2026-09-14
> 原文作者：Prasad Ghangal (Veeam Kasten)

---

## 核心要点

- CSI 驱动的 Changed Block Tracking（CBT）在 2025 年 9 月以 Alpha 发布，随 2026 年 3 月 `external-snapshot-metadata` 项目的 `v1.0.0` 版本进入 **Beta**。
- Beta 的核心变更只有一处：`SnapshotMetadataService` CRD 从 `v1alpha1` 升为 `v1beta1`，schema 本身没变，但 **`v1alpha1` 被彻底移除**，不提供双版本共存。
- 没有自动版本转换：从 Alpha 升级必须重新 apply `v1.0.0` 的 CRD 定义、把 manifest 的 `apiVersion` 改成 `cbt.storage.k8s.io/v1beta1`，并更新所有访问该 CRD 的客户端或控制器代码。
- 兼容基线：Kubernetes **1.33** 起、CSI spec **1.10** 及以上，镜像为 `registry.k8s.io/sig-storage/csi-snapshot-metadata:v1.0.0`。
- CBT 目前只覆盖块设备卷，文件卷和网络文件共享的变更列表追踪不在该特性范围内。
- Beta 周期的主要工作是推动更多 CSI 驱动接入、收集运维反馈，为 GA 做准备。

## 导读

备份软件一直有个朴素的诉求：这次备份只需要传「上次备份之后变化的那些块」，而不是整块磁盘。CBT 就是把这件事标准化成 Kubernetes API 的尝试，它让 CSI 驱动通过 `GetMetadataAllocated` 和 `GetMetadataDelta` 两个 gRPC 方法，把变更块的范围流式告诉备份客户端。这篇文章不讲动机——那部分在 Alpha 公告里——只讲 Beta 到底改了什么：一个 CRD 版本的提升、一次不提供向后兼容的移除，以及升级时你必须动手改的三处地方。

---

CSI 驱动的 Changed Block Tracking（CBT）支持在 2025 年 9 月[以 Alpha 发布](https://kubernetes.io/blog/2025/09/25/csi-changed-block-tracking/)。随着 [external-snapshot-metadata](https://github.com/kubernetes-csi/external-snapshot-metadata) 项目在 2026 年 3 月发布 `v1.0.0`，该特性进入 **Beta**。

如果你还不熟悉 Kubernetes 存储中的*变更块追踪*（changed block tracking），[Alpha 公告](https://kubernetes.io/blog/2025/09/25/csi-changed-block-tracking/)里讲了动机、三个主要组件（CSI `SnapshotMetadata` gRPC 服务、`SnapshotMetadataService` CRD，以及 `external-snapshot-metadata` sidecar），以及如何使用该 API 的完整演练。CBT 目前只适用于块设备卷；文件卷和网络文件共享的变更列表追踪不在该特性覆盖范围内。本文聚焦 Beta 阶段有哪些不同。

## Beta 新增了什么

该版本的主要变化是 `SnapshotMetadataService` CRD 从 `v1alpha1` 晋升到 `v1beta1`。这个用于对外声明驱动元数据服务的 CRD，现在提供 `cbt.storage.k8s.io/v1beta1`。schema 本身没有变化，但这次发布**移除**了 `v1alpha1`（而不是让它与新版本并存）。如果你正从 Alpha 升级，需要：

- 重新 apply `v1.0.0` 随附的 CRD 定义。
- 把 `SnapshotMetadataService` manifest 更新为 `apiVersion: cbt.storage.k8s.io/v1beta1`。
- 更新所有与该 CRD 打交道的客户端或控制器代码。

这是一次性变更，两个版本之间没有自动转换。

下图展示了 Beta 阶段各组件的调用关系——CRD 负责服务发现，真正的块差异由 gRPC 流返回：

![备份应用先读 SnapshotMetadataService CRD 找到驱动的元数据服务地址，再通过 gRPC 调用 GetMetadataAllocated / GetMetadataDelta，由 external-snapshot-metadata sidecar 转给 CSI 驱动，最终以流的形式返回变更块区间。](/images/posts/kubernetes/766-csi-changed-block-tracking-beta/01-cbt-call-path.svg)

## 兼容性

- 最低 Kubernetes 版本：**1.33**
- CSI spec：**1.10 或更新**
- 容器镜像：`registry.k8s.io/sig-storage/csi-snapshot-metadata:v1.0.0`

## 试用

[Alpha 博客中的入门章节](https://kubernetes.io/blog/2025/09/25/csi-changed-block-tracking/#getting-started)依然适用。简要来说：

1. 确认你的 CSI 驱动支持卷快照，并能部署 `external-snapshot-metadata` sidecar。
2. 安装 `SnapshotMetadataService` CRD（来自 `v1.0.0` 发布版的 `v1beta1` 定义）。
3. 为你的驱动创建 `SnapshotMetadataService` 资源。
4. 使用客户端——`snapshot-metadata-lister`，或你自己的实现——调用 `GetMetadataAllocated` 与 `GetMetadataDelta`。

如果想看完整的端到端流程，[hostpath 驱动示例](https://github.com/kubernetes-csi/csi-driver-host-path/blob/master/docs/example-ephemeral.md)是一个不错的起点。

> 💡 **译注**：这里为什么不保留 `v1alpha1` 做双版本共存，值得多想一层。CRD 的版本转换需要 webhook 或转换函数，而 `SnapshotMetadataService` 是个很小的服务发现对象——为它维护一条转换路径的成本，远高于让 Alpha 用户在升级时改三行 manifest。这也解释了「无自动转换」这个看起来激进的决定：Alpha 的用户基数本来就小，与其长期背着一个转换负担，不如在进入 Beta 这个相对稳定的节点上做一次性切割。

## 下一步是什么？

Beta 周期剩余时间的重点是扩大 CSI 驱动的采用范围，并在特性走向 GA 之前收集运维反馈。如果你在维护某个 CSI 驱动，现在正是评估接入支持的好时机。如果你在基于该 API 构建备份应用，我们也非常欢迎针对流式客户端和 iterator 包的反馈。

## 在哪里可以了解更多？

- CSI 开发者文档中关于[快照元数据](https://kubernetes-csi.github.io/docs/external-snapshot-metadata.html)的部分。
- [KEP-3314](https://www.kubernetes.dev/resources/keps/3314/)。
- [external-snapshot-metadata](https://github.com/kubernetes-csi/external-snapshot-metadata) 仓库。
- gRPC [schema](https://github.com/kubernetes-csi/external-snapshot-metadata/blob/main/proto/schema.proto)。
- [snapshot-metadata-lister](https://github.com/kubernetes-csi/external-snapshot-metadata/tree/main/examples/snapshot-metadata-lister) 示例客户端。

## 如何参与？

这项工作源于 SIG Storage 中许多人的贡献。感谢所有在 Alpha 到 Beta 的过程中帮助评审、编写代码和测试该特性的人：

- Ben Swartzlander ([bswartz](https://github.com/bswartz))
- Carl Braganza ([carlbraganza](https://github.com/carlbraganza))
- Daniil Fedotov ([hairyhum](https://github.com/hairyhum))
- Ivan Sim ([ihcsim](https://github.com/ihcsim))
- Nikhil Ladha ([Nikhil-Ladha](https://github.com/Nikhil-Ladha))
- Praveen M ([iPraveenParihar](https://github.com/iPraveenParihar))
- Rakshith R ([Rakshith-R](https://github.com/Rakshith-R))
- Xing Yang ([xing-yang](https://github.com/xing-yang))

如果你想参与 Kubernetes 中 CSI 或存储相关的工作，[SIG Storage](https://github.com/kubernetes/community/tree/master/sig-storage) 是起点。[Data Protection Working Group](https://docs.google.com/document/d/15tLCV3csvjHbKb16DVk-mfUmFry_Rlwo-2uG6KNGsfw/edit) 也会定期开会，随时欢迎新成员参加。

---

## 总结

- **Beta 的全部改动就是一个 CRD 版本**：`cbt.storage.k8s.io/v1alpha1` → `v1beta1`，schema 未变。不要期待有新字段或新语义。
- **升级是破坏性的，但只发生一次**：`v1alpha1` 已被移除，没有 conversion webhook。旧 manifest 在升级后会直接被 API server 拒绝，先改 `apiVersion` 再谈其他。
- **三处要改齐**：CRD 定义、`SnapshotMetadataService` 资源、以及任何直连该 CRD 的客户端 / 控制器代码。漏掉第三处通常表现为 controller 静默不工作，而不是报错。
- **基线门槛**：Kubernetes 1.33+、CSI spec 1.10+、镜像 `v1.0.0`。三者不匹配时，先查版本，再查 sidecar 是否真的注入到了驱动 Pod 里。
- **范围仍然只有块设备**：文件卷与网络文件共享不在覆盖范围内，做备份方案设计时不能假设 CBT 对所有 PV 都可用。

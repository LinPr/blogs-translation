# Changed Block Tracking API 支持正式公布（alpha）

> 原文标题：Announcing Changed Block Tracking API support (alpha)
> 原文链接：https://kubernetes.io/blog/2025/09/25/csi-changed-block-tracking/
> 发布日期：2025-09-25
> 原文作者：Prasad Ghangal (Veeam Kasten), Carl Braganza (Veeam Kasten)

---

## 核心要点

- Kubernetes 公布 *changed block tracking*（变更块追踪）的 **alpha** 支持：CSI 存储驱动可以在快照之间按块粒度指出哪些块发生了变化，备份不必再扫描整个卷。
- 目前只支持**块卷**，文件卷不支持——管理文件型存储的 CSI 驱动无法实现该能力。
- 实现由三部分组成：gRPC 的 *CSI SnapshotMetadata Service API*、用于向集群公布服务可用性与连接信息的 `SnapshotMetadataService` CRD、以及连接驱动与备份应用的 *external snapshot metadata sidecar*。
- 驱动侧需实现两个服务端流式 RPC：`GetMetadataAllocated`（列出单个快照中已分配的块）与 `GetMetadataDelta`（列出两个快照之间发生变化的块）。
- 备份应用侧要用 ServiceAccount token 完成认证并具备相应 RBAC，客户端需实现流式 gRPC 调用，`external-snapshot-metadata` 仓库提供了 iterator 支持包简化实现。
- 直接收益是缩短备份窗口、降低网络与 I/O 消耗、避免重复存储未变化的数据，从而抑制存储成本随备份次数线性增长。

## 导读

全量备份的老问题是：数据只变了 2%，却要传 100%。changed block tracking 把「哪部分变了」这个问题下推到存储层回答，备份端只搬变化的块。这篇文章说明它为什么必须改 CSI 规范、为什么文件卷暂时做不到，以及驱动作者和备份厂商各自要补齐哪些工作。对正在为大规模有状态负载设计备份方案的人，这是一份清晰的接口分工说明。

---

我们很高兴地宣布 *changed block tracking*（变更块追踪）机制进入 alpha 支持。它通过为 [CSI](https://kubernetes.io/docs/concepts/storage/volumes/#csi) 存储驱动提供一种高效方式来识别 PersistentVolume 快照中发生变化的块，增强了 Kubernetes 存储生态。配合能够使用该特性的驱动，你可以获得更快、资源占用更低的备份操作。

如果你已经迫不及待想试，可以[直接跳到「快速上手」一节](#快速上手)。

## 什么是 changed block tracking？

Changed block tracking 让存储系统能够在块级别识别并追踪两次快照之间的修改，从而消除备份操作期间扫描整个卷的必要。这项改进既是对 Container Storage Interface（CSI）的变更，也是对 Kubernetes 自身存储支持的变更。启用该 alpha 特性后，你的集群可以：

- 识别 CSI 卷快照中已分配的块
- 确定同一卷的两个快照之间发生变化的块
- 只关注变化的数据块，从而简化备份操作

对于管理大规模数据集的 Kubernetes 用户，这个 API 带来了显著更高效的备份流程。备份应用现在只需要处理发生变化的块，而不用处理整个卷。

#### 注意：

截至目前，Changed Block Tracking API 仅支持块卷，不支持文件卷。管理基于文件的存储系统的 CSI 驱动将无法实现该能力。

## Kubernetes 支持 changed block tracking 的好处

随着 Kubernetes 在有状态工作负载、承载关键数据方面的采用不断扩大，对高效备份方案的需求也日益重要。传统的全量备份方式面临以下挑战：

- *备份窗口过长*：对大规模数据集做全卷备份可能耗时数小时，很难在维护窗口内完成。
- *资源占用高*：备份操作会消耗大量网络带宽与 I/O 资源，对大数据量和数据密集型应用尤其如此。
- *存储成本上升*：反复的全量备份会存储冗余数据，即使两次备份之间只有很小比例的数据真正发生变化，存储需求也会线性增长。

Changed Block Tracking API 通过 CSI 接口为增量备份能力提供 Kubernetes 原生支持，从而应对这些挑战。

## 关键组件

该实现由三个主要组件构成：

1. *CSI SnapshotMetadata Service API*：由 gRPC 提供的 API，用于提供卷快照与变更块数据。
2. *SnapshotMetadataService API*：一个 Kubernetes 自定义资源定义（CRD），用于向集群客户端公布 CSI 驱动元数据服务的可用性与连接信息。
3. *External Snapshot Metadata Sidecar*：中间组件，通过标准化的 gRPC 接口把 CSI 驱动与备份应用连接起来。

下图是这三者在一次增量备份中的调用关系：

{{< figure src="/images/posts/kubernetes/678-csi-changed-block-tracking/01-cbt-architecture.svg" caption="备份应用持 ServiceAccount token 连到 external-snapshot-metadata sidecar，sidecar 再以 gRPC 调用 CSI 驱动的 GetMetadataAllocated / GetMetadataDelta，由存储后端返回块级元数据。" >}}

## 实现要求

### 存储提供方的职责

如果你是 Kubernetes 存储集成的作者，并希望支持 changed block tracking 特性，就必须实现以下具体要求：

1. *实现 CSI RPC*：存储提供方需要实现 [CSI 规范 protobuf](https://github.com/container-storage-interface/spec/blob/master/csi.proto) 中定义的 `SnapshotMetadata` 服务。该服务要求对以下 RPC 提供服务器端流式（server-side streaming）实现：

   - `GetMetadataAllocated`：用于识别快照中已分配的块
   - `GetMetadataDelta`：用于确定两个快照之间发生变化的块
2. *存储后端能力*：确保存储后端具备追踪并上报块级变更的能力。
3. *部署外部组件*：与 `external-snapshot-metadata` sidecar 集成，以暴露快照元数据服务。
4. *注册自定义资源*：通过 CustomResourceDefinition 注册 `SnapshotMetadataService` 资源，并创建一个 `SnapshotMetadataService` 自定义资源，用于公布元数据服务的可用性并提供连接信息。
5. *支持错误处理*：按照 CSI 规范的要求，为这些 RPC 实现正确的错误处理。

### 备份解决方案的职责

希望利用该特性的备份解决方案必须：

1. *配置认证*：备份应用在使用 [Kubernetes SnapshotMetadataService API](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/3314-csi-changed-block-tracking#the-kubernetes-snapshotmetadata-service-api) 时必须提供 Kubernetes ServiceAccount token。必须建立适当的访问授权（例如 RBAC RoleBinding），以授权备份应用的 ServiceAccount 获取此类 token。
2. *实现流式客户端代码*：开发实现了 [schema.proto](https://github.com/kubernetes-csi/external-snapshot-metadata/blob/main/proto/schema.proto) 文件中定义的流式 gRPC API 的客户端。具体包括：

   - 为 `GetMetadataAllocated` 与 `GetMetadataDelta` 方法实现流式客户端代码
   - 高效处理服务器端流式响应，因为元数据是分块到达的
   - 处理 `SnapshotMetadataResponse` 消息格式并做好错误处理

   `external-snapshot-metadata` 的 GitHub 仓库提供了一个便利的 [iterator](https://github.com/kubernetes-csi/external-snapshot-metadata/tree/master/pkg/iterator) 支持包，可以简化客户端实现。
3. *处理大数据集流式传输*：设计客户端以高效处理可能返回的大量块元数据流——对于变化显著的卷，返回的数据量可能很大。
4. *优化备份流程*：改造备份工作流，利用变更块元数据识别并只传输发生变化的块，使备份更高效，同时减少备份时长与资源消耗。

> 💡 **译注**：为什么这件事非要在 CSI 规范里做，而不能让备份软件自己扫？因为「哪些块属于这个卷、哪些已经分配」这类信息只有存储后端知道。备份软件在块设备上看到的是一串逻辑地址，没有文件系统元数据可读；要算出增量，它只能把两个快照全读一遍做逐块比对——这正是变更块追踪想避免的开销。把接口标准化到 CSI 的意义在于：备份厂商写一次客户端，所有实现了该 RPC 的存储后端都能用，不必为每家阵列各写一套。

## 快速上手

要在集群中使用 changed block tracking：

1. 确认你的 CSI 驱动支持卷快照，并通过所需的 `external-snapshot-metadata` sidecar 实现了快照元数据能力
2. 确认 SnapshotMetadataService 自定义资源已通过 CRD 注册
3. 确认你的 CSI 驱动对应的 SnapshotMetadataService 自定义资源存在
4. 创建能够使用适当认证（通过 Kubernetes ServiceAccount token）访问该 API 的客户端

该 API 提供两个主要功能：

- `GetMetadataAllocated`：列出单个快照中已分配的块
- `GetMetadataDelta`：列出两个快照之间发生变化的块

## 下一步是什么？

视反馈与采用情况，Kubernetes 开发者希望在未来的版本中把 CSI Snapshot Metadata 实现推进到 Beta。

## 在哪里可以了解更多？

对尝试这个新特性感兴趣的人，可以看：

- Kubernetes CSI 开发者[官方文档](https://kubernetes-csi.github.io/docs/external-snapshot-metadata.html)
- 快照元数据特性的[增强提案](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/3314-csi-changed-block-tracking)
- `external-snapshot-metadata` 的实现与发布状态：[GitHub 仓库](https://github.com/kubernetes-csi/external-snapshot-metadata)
- 快照元数据 API 的完整 gRPC 协议定义：[schema.proto](https://github.com/kubernetes-csi/external-snapshot-metadata/blob/main/proto/schema.proto)
- 快照元数据客户端示例实现：[snapshot-metadata-lister](https://github.com/kubernetes-csi/external-snapshot-metadata/tree/main/examples/snapshot-metadata-lister)
- 配合 csi-hostpath-driver 的端到端示例：[示例文档](https://github.com/kubernetes-csi/csi-driver-host-path/blob/master/docs/example-ephemeral.md)

## 我该如何参与？

这个项目与所有 Kubernetes 项目一样，是来自不同背景的众多贡献者共同努力的成果。代表 SIG Storage，我要向帮助评审该项目设计与实现的贡献者致以诚挚谢意，包括但不限于：

- Ben Swartzlander ([bswartz](https://github.com/bswartz))
- Carl Braganza ([carlbraganza](https://github.com/carlbraganza))
- Daniil Fedotov ([hairyhum](https://github.com/hairyhum))
- Ivan Sim ([ihcsim](https://github.com/ihcsim))
- Nikhil Ladha ([Nikhil-Ladha](https://github.com/Nikhil-Ladha))
- Prasad Ghangal ([PrasadG193](https://github.com/PrasadG193))
- Praveen M ([iPraveenParihar](https://github.com/iPraveenParihar))
- Rakshith R ([Rakshith-R](https://github.com/Rakshith-R))
- Xing Yang ([xing-yang](https://github.com/xing-yang))

同样感谢所有为该项目做出贡献的人，包括帮助评审 [KEP](https://github.com/kubernetes/enhancements/pull/4082) 与 [CSI 规范 PR](https://github.com/container-storage-interface/spec/pull/551) 的其他人。

对那些有兴趣参与 CSI 乃至 Kubernetes 存储系统任何部分的设计与开发的人，欢迎加入 [Kubernetes Storage Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们始终欢迎新的贡献者。

该 SIG 还定期举行 [Data Protection Working Group 会议](https://docs.google.com/document/d/15tLCV3csvjHbKb16DVk-mfUmFry_Rlwo-2uG6KNGsfw/edit)。欢迎新参会者加入我们的讨论。

---

## 总结

- **它把增量计算的成本从备份端挪回存储端**：只有存储后端知道块的分配状态，因此增量必须在 CSI 层回答，而不是靠备份软件扫盘比对。
- **接口分三层，缺一不可**：gRPC 服务提供数据，CRD 负责让客户端发现「这个驱动支持、地址在哪」，sidecar 负责协议转换与鉴权边界。
- **alpha 的边界先记清**：只支持块卷；文件卷（NFS 之类）的驱动即使想做也做不了，选型时要先确认存储类型。
- **驱动侧的关键是实现流式 RPC**：元数据可能非常大，`GetMetadataAllocated` 与 `GetMetadataDelta` 都是 server-side streaming，客户端必须按流处理而不是攒完再解析。
- **认证走 ServiceAccount token**：备份应用不是「拿到存储凭据」就能用，而是需要 RBAC 授权其 ServiceAccount 获取 token，再由 sidecar 校验，权限模型与传统备份软件不同。

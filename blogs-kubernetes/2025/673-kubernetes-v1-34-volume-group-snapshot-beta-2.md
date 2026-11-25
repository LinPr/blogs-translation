# Kubernetes v1.34：卷组快照迁移到 v1beta2

> 原文标题：Kubernetes v1.34: Moving Volume Group Snapshots to v1beta2
> 原文链接：https://kubernetes.io/blog/2025/09/16/kubernetes-v1-34-volume-group-snapshot-beta-2/
> 发布日期：2025-09-16

---

## 核心要点

- 卷组快照（volume group snapshot）在 1.27 作为 Alpha 引入、1.32 进入 Beta，Kubernetes v1.34 把它推进到第二个 beta：`v1beta2`。
- 变更动因是一处实测到的问题：CSI 驱动没有实现 `ListSnapshots` RPC 时，单个 VolumeSnapshotContent 与 VolumeSnapshot 的 `restoreSize` 字段不会被设置。
- v1beta2 新增 `VolumeSnapshotInfo` 结构体，并用 `VolumeSnapshotInfoList` 取代 `VolumeGroupSnapshotContentStatus` 中的 `VolumeSnapshotHandlePairList`。
- `VolumeSnapshotInfoList` 由 csi-snapshotter sidecar 依据 CSI 驱动 `CreateVolumeGroupSnapshot` 调用返回的 `CreateVolumeGroupSnapshotResponse` 填充。
- 已有的 `v1beta1` 对象会由 conversion webhook 自动转换为 `v1beta2` 对象；该特性依旧只支持 CSI 卷驱动。

## 导读

卷组快照解决的是「一组 PVC 要在同一个崩溃一致点上被打包快照」的问题，1.27 起步、1.32 进 beta。v1.34 的这次改动不是为了加新功能，而是修一个 beta 期间暴露出来的 API 结构缺陷：单个快照的恢复大小信息在旧字段里根本放不下，于是社区选择在新 beta 里换掉状态字段。文章交代了改动内容、研究对象与后续 GA 计划，如果你在用 `external-snapshotter` 或要适配组快照，`v1beta2` 的字段替换是必读的。

---

卷组快照随着 Kubernetes 1.27 版本作为 Alpha 特性[引入](/blog/2023/05/08/kubernetes-1-27-volume-group-snapshot-alpha/)，并在 Kubernetes 1.32 版本[进入 Beta](/blog/2024/12/18/kubernetes-1-32-volume-group-snapshot-beta/)。最近发布的 Kubernetes v1.34 把这份支持推进到了第二个 beta。卷组快照的支持依赖一套[面向组快照的扩展 API](https://kubernetes-csi.github.io/docs/group-snapshot-restore-feature.html#volume-group-snapshot-apis)。这些 API 让用户可以对一组卷拍摄崩溃一致性（crash consistent）快照。在底层，Kubernetes 使用标签选择器（label selector）把多个 PersistentVolumeClaim 归为一组再执行快照。一个关键目标是：让你把这组快照恢复到新的卷上，并基于这个崩溃一致的恢复点把工作负载找回来。

这项新特性只支持 [CSI](https://kubernetes-csi.github.io/docs/) 卷驱动。

## Beta 2 里有什么新内容？

在测试 beta 版本的过程中，我们遇到了一个[问题](https://github.com/kubernetes-csi/external-snapshotter/issues/1271)：如果 CSI 驱动没有实现 `ListSnapshots` RPC 调用，那么单个 VolumeSnapshotContent 与 VolumeSnapshot 的 `restoreSize` 字段就不会被设置。我们在[这里](https://docs.google.com/document/d/1LLBSHcnlLTaP6ZKjugtSGQHH2LGZPndyfnNqR1YvzS4/edit?tab=t.0)评估了多种方案，最终决定通过发布该 API 的一个新 beta 来做这项变更。

具体来说，v1beta2 中新增了一个 `VolumeSnapshotInfo` 结构体，它包含卷组快照中某个成员卷快照的信息。`VolumeSnapshotInfoList`（即一组 `VolumeSnapshotInfo`）被加入 `VolumeGroupSnapshotContentStatus`，取代原来的 `VolumeSnapshotHandlePairList`。`VolumeSnapshotInfoList` 是 CSI 驱动返回的快照信息列表，用于在存储系统上标识各个快照。`VolumeSnapshotInfoList` 由 csi-snapshotter sidecar 填充，数据来源是 CSI 驱动的 `CreateVolumeGroupSnapshot` 调用所返回的 CSI `CreateVolumeGroupSnapshotResponse`。

下图是卷组快照从 API 对象到存储系统的创建链路：

{{< figure src="/images/posts/kubernetes/673-kubernetes-v1-34-volume-group-snapshot-beta-2/01-create-flow.svg" caption="用户先按 label selector 定义 VolumeGroupSnapshot，csi-snapshotter 汇总组内 PVC 后调用 CSI 的 CreateVolumeGroupSnapshot，由存储系统一次性打出一组崩溃一致快照。" >}}

下图对比了这次状态字段的替换：

{{< figure src="/images/posts/kubernetes/673-kubernetes-v1-34-volume-group-snapshot-beta-2/02-status-fields.svg" caption="v1beta1 的 VolumeSnapshotHandlePairList 无法承载单个成员快照的恢复大小，v1beta2 换成 VolumeSnapshotInfoList 后信息才放得下。" >}}

已有的 `v1beta1` API 对象会由 conversion webhook 转换为新的 `v1beta2` API 对象。

> 💡 **译注**：为什么修一个「字段没被设置」的问题要发新 beta，而不是在 v1beta1 里直接补字段？因为 `VolumeSnapshotHandlePairList` 的元素只有 handle 对（卷 handle 与快照 handle），结构上根本没有地方放 `restoreSize` 这类每个成员快照各自的属性。要在旧结构里硬塞，等价于做一次不兼容的结构变更，而 beta 阶段的 API 承诺正是「结构可以变，但要换版本号」。换到 `v1beta2` 并配 conversion webhook，老对象的兼容性由 webhook 承担，用户侧不需要改 YAML。

## 下一步是什么？

视反馈与采用情况，Kubernetes 项目计划在未来的版本中把卷组快照的实现推进到正式可用（GA）。

## 我该如何进一步了解？

- 卷组快照特性的[设计文档](https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/3476-volume-group-snapshot)。
- 卷组快照 API 与控制器的[代码仓库](https://github.com/kubernetes-csi/external-snapshotter)。
- CSI 关于组快照特性的[文档](https://kubernetes-csi.github.io/docs/)。

## 我该如何参与？

这个项目与所有 Kubernetes 项目一样，是来自不同背景的众多贡献者共同努力的结果。我谨代表 SIG Storage，向过去几个季度里挺身而出、帮助项目达成 beta 的贡献者致以诚挚的感谢：

- Ben Swartzlander ([bswartz](https://github.com/bswartz))
- Hemant Kumar ([gnufied](https://github.com/gnufied))
- Jan Šafránek ([jsafrane](https://github.com/jsafrane))
- Madhu Rajanna ([Madhu-1](https://github.com/Madhu-1))
- Michelle Au ([msau42](https://github.com/msau42))
- Niels de Vos ([nixpanic](https://github.com/nixpanic))
- Leonardo Cecchi ([leonardoce](https://github.com/leonardoce))
- Saad Ali ([saad-ali](https://github.com/saad-ali))
- Xing Yang ([xing-yang](https://github.com/xing-yang))
- Yati Padia ([yati1998](https://github.com/yati1998))

如果你有兴趣参与 CSI 或 Kubernetes 存储系统中任何部分的设计与开发，欢迎加入 [Kubernetes Storage Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-storage)（SIG）。我们始终欢迎新的贡献者。

我们还定期举行 [Data Protection Working Group 会议](https://github.com/kubernetes/community/tree/master/wg-data-protection)，欢迎新面孔加入讨论。

## 总结

- **v1beta2 是一次修 API 结构而非加功能的升级**：新增 `VolumeSnapshotInfo` 与 `VolumeSnapshotInfoList`，本质是把「每个成员快照的元信息」从无处安放变成有结构可放。
- **触发点是 `restoreSize` 缺失**：当 CSI 驱动不实现 `ListSnapshots` 时，旧结构无法带出恢复大小，直接影响「恢复到新卷」这条主路径。
- **兼容由 conversion webhook 兜底**：`v1beta1` 对象会被自动转换为 `v1beta2`，已有清单不必手改，但驱动与 `external-snapshotter` 的版本需要跟上。
- **写入方是 sidecar，不是用户**：`VolumeSnapshotInfoList` 由 csi-snapshotter 依据 CSI 响应填充，排查字段为空时应先确认驱动是否真的返回了对应信息。
- **仍然只支持 CSI**：in-tree 卷插件不在这项能力的覆盖范围内，选型时要把这一点算进去；GA 时间表取决于后续反馈与采用情况。

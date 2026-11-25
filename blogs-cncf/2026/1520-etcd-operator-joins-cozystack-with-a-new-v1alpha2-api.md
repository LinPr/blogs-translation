# etcd-operator 加入 Cozystack，并带来全新的 v1alpha2 API

> 原文标题：etcd-operator joins Cozystack with a new v1alpha2 API
> 原文链接：https://www.cncf.io/blog/2026/06/29/etcd-operator-joins-cozystack-with-a-new-v1alpha2-api/
> 发布日期：2026-06-29
> 原文作者：Andrey Kolkov、Andrei Kvapil（Ænix）

---

## 核心要点

- [etcd-operator](https://github.com/cozystack/etcd-operator) 已捐献给 [Cozystack](https://cozystack.io/) 项目，同时发布了从零重写的 v1alpha2 版本，API 组由 `etcd.aenix.io` 变为 `etcd-operator.cozystack.io`。
- 新实现不再用 StatefulSet 管理成员，而是直接调用 etcd 原生的 Membership API（`MemberAdd`、`MemberPromote`、`MemberRemove`），operator 因此完全掌控集群成员关系。
- 新增 `spec.replicas: 0` 的暂停/恢复能力，且保留 cluster 与 member 标识；同时支持 tmpfs 内存存储，Pod 丢失时成员会被自动重建。
- 校验从 admission webhook 迁移到 CRD 内置的 CEL 表达式，不再依赖 cert-manager；集群 Service 改为 headless，以提供稳定的按成员 DNS 名。
- 借助 `etcd-migrate` 工具可就地迁移：不搬数据、不重启 Pod、不丢 quorum，只改对象所有权、label 与 annotation。
- 对照官方 [etcd-io/etcd-operator](https://github.com/etcd-io/etcd-operator) 的 10 项 roadmap，已实现 6 项、部分实现 2 项、未实现 1 项、明确不做 1 项。

## 导读

这是一则项目归属变更公告，但内容远不止「换了个家」：etcd-operator 从 Ænix 捐给 Cozystack 的同时，完成了一次彻底的架构重写——用 `EtcdMember` 自定义资源 + etcd 原生 Membership API 取代 StatefulSet + 成员脚本。文章逐项列出新 API 的能力、与 v1alpha1 的差异、迁移路径，以及一个大伙最关心的问题：它和 etcd 官方工作组正在做的 operator 相比处在什么位置。如果你在 Kubernetes 上跑 etcd，或者正在评估该选哪个 operator，这篇给出了相当具体的判断依据。

---

[etcd-operator](https://github.com/cozystack/etcd-operator) 项目用于在 Kubernetes 上部署并维护 [etcd](https://etcd.io/) 集群。该项目已被捐献给 [Cozystack](https://cozystack.io/) 项目。伴随这次捐献，operator 的一份从零实现以新的 API 版本发布——`etcd-operator.cozystack.io/v1alpha2`，取代了原先的 `etcd.aenix.io/v1alpha1`。新实现不再通过 StatefulSet 管理成员，而是直接驱动 etcd 原生的 Membership API（`MemberAdd`、`MemberPromote`、`MemberRemove` 三类操作），从而让 operator 完全掌控集群成员关系。新实现由原代码库的维护者之一 [Timofei Larkin](https://github.com/lllamnyp) 编写，旧代码保留在 [v1alpha1](https://github.com/cozystack/etcd-operator/tree/v1alpha1) 分支上。项目用 Go 编写，以 Apache 2.0 许可分发。

该项目最初由 Ænix 发起，并从 Kubernetes 社区召集了一个倡议小组来共同建设。基础实现完成后，团队曾尝试把项目捐给 CNCF。正是这一举动促使 etcd 项目得出结论：官方需要一个 operator，于是 etcd 成立了专门的工作组；工作组在评估过现有实现之后，选择从零写一套代码库——这就是 [etcd-io/etcd-operator](https://github.com/etcd-io/etcd-operator) 的由来。在功能上，官方 operator 尚未追上 aenix 版 etcd-operator，而后者已经在社区以及 Cozystack、[Kamaji](https://github.com/clastix/kamaji) 等项目的生产环境中使用，因此该项目继续走自己独立的开发路线（与官方 operator 的对比见文末）。

operator 通过两个资源管理 etcd 集群：`EtcdCluster` 描述集群的期望状态（副本数、etcd 版本、存储参数、TLS、认证、etcd 调优参数），`EtcdMember` 则由 operator 为每个集群成员自行创建，并拥有该成员的 Pod 与 PVC。与常见方案不同，operator 不使用 StatefulSet——每个成员的 Pod 与 PVC 都是独立调谐的，集群成员关系的变更走 etcd 的 Membership API：新成员以 learner 身份加入（`MemberAdd`），随后被提升为投票成员（`MemberPromote`）；移除成员时执行一次优雅的 quorum 退出（`MemberRemove`）；暂停集群则会保留成员身份。这套架构的来由在 [concepts.md](https://github.com/cozystack/etcd-operator/blob/main/docs/concepts.md) 中有详细说明。

{{< figure src="/images/posts/cncf/1520-etcd-operator-joins-cozystack-with-a-new-v1alpha2-api/01-resources.svg"
    caption="资源关系：EtcdCluster 只描述期望状态，controller 为每个成员生成一份 EtcdMember，由后者拥有 Pod 与 PVC；成员进出通过 etcd 原生 Membership API 完成，而不是靠 StatefulSet 的序号约定。" >}}

> 💡 **译注**：为什么不直接用 StatefulSet？StatefulSet 给的是「序号 + 稳定网络标识」，它并不理解 etcd 的 quorum 语义——扩容时新 Pod 会在没有任何成员关系协商的情况下先跑起来，缩容时也是先删 Pod 再谈成员移除，中间窗口里 quorum 可能已经不安全。直接驱动 Membership API 的好处是把「加入 / 提升 / 移除」变成 operator 可以排序、可以等待、可以重试的显式步骤：learner 先把日志追平再提升，移除前先确认剩余成员仍构成多数派。代价是 operator 要自己维护 Pod、PVC 和 PDB，这也是它用 `EtcdMember` 承担 owner 角色的原因。

## 核心特性

- 集群引导与双向扩缩容，每次只加/减一个成员：以 learner 模式加入，移除时优雅退出 quorum；
- 暂停集群而不丢数据（`spec.replicas: 0`），恢复时沿用同一套 cluster 与 member 标识；
- 数据默认存放在 PVC，也可放在 tmpfs 中——适用于可重建的数据；内存存储的成员在 Pod 丢失后会被自动重建；
- 客户端连接与 peer 连接可独立配置 TLS：自带 Secret，或让 operator 通过 cert-manager 签发并自动续期证书；
- 认证只支持单个 root 用户，凭据通过 Secret 提供；
- 通过 `EtcdSnapshot` 资源把快照备份到 S3 或 PVC，并支持在首次引导时从快照恢复集群；
- 自动创建 PodDisruptionBudget，避免 drain 操作破坏 quorum；
- 由 apiserver 完成 spec 校验（CRD 中的 CEL 表达式），无需 webhook，也不依赖 cert-manager；
- 提供 `/scale` 子资源，使 `kubectl scale` 与 VerticalPodAutoscaler 可直接工作；暴露 2381 端口的 metrics；透传 affinity 与 topologySpreadConstraints；
- 提供 `kubectl-etcd` 插件，用于集群部署之后的 day-2 运维操作。

## 相比 v1alpha1 有哪些变化

与旧的 `etcd.aenix.io/v1alpha1` 实现相比，做了以下改动：

- API group 从 `etcd.aenix.io` 改为 `etcd-operator.cozystack.io`；
- 使用每成员独立的 `EtcdMember` 资源取代 StatefulSet；
- 原先自由形式的 `spec.options` map 被替换为带类型的参数集合（`quota-backend-bytes`、自动压缩模式与保留策略、`snapshot-count`）——自由形式的 map 允许传入与 operator 自身逻辑相冲突的 flag；
- `EtcdBackup` 资源改名为 `EtcdSnapshot`，语义保持不变；
- 校验从 webhook 移到 CRD 中的 CEL 规则；
- 集群 Service 改为 headless 模式，这是提供稳定的按成员 DNS 名所必需的。

迁移通过 `etcd-migrate` 工具就地完成：正在运行的旧 operator 集群会被接管，不需要迁移数据、不需要重启 Pod、也不会丢失 quorum——只改动对象所有权、label 与 annotation，随后由新 operator 接手。通过 DNS 名访问集群的客户端不受影响。具体步骤见 [migration.md](https://github.com/cozystack/etcd-operator/blob/main/docs/migration.md)。

## 与官方 operator 的对比

本实现覆盖了 etcd 项目官方 [etcd-operator](https://github.com/etcd-io/etcd-operator) [roadmap](https://github.com/etcd-io/etcd-operator/blob/main/docs/roadmap.md) 中的大部分条目。逐项状态如下：

1. 创建新的 etcd 集群，例如指定 etcd 版本的 3 成员或 5 成员集群——已实现。
2. 感知集群健康状况——已实现。
3. 启用 TLS 通信，包括证书续期——已实现。
4. 跨补丁版本或跨一个 minor 版本升级——部分实现：`spec.version` 只对新创建的成员生效。
5. 扩缩容，例如 1 -> 3 -> 5 成员及反向操作——已实现。
6. 支持自定义 etcd 选项（通过 flag 或环境变量）——已实现，形式是一组带类型的封闭参数集。
7. 恢复单个故障集群成员（quorum 仍在）——部分实现：PVC 损坏的成员目前还不会自动替换。
8. 从多个成员故障（quorum 丢失）中恢复——未实现，已列入计划。
9. 按需创建集群备份——已实现。
10. 创建周期性集群备份——有意排除在范围之外：周期性快照交由标准 CronJob 驱动。

在这份 roadmap 之外，v1alpha2 还提供了官方计划中未列举的能力，这些能力来自 Cozystack 与 Kamaji 的多租户使用场景：

- 缩容到零（暂停/恢复），同时保留 cluster 与 member 标识；
- 内存（tmpfs）存储，并由 operator 驱动成员替换；
- apiserver 侧的 CEL 校验——无 webhook、无证书依赖；
- 自动生成的、只作用于投票成员的 PodDisruptionBudget；
- 带完整 `status.selector` 的 `/scale` 子资源，使 `kubectl scale` 与 `VerticalPodAutoscaler.targetRef` 可直接使用；
- 透传调度配置（affinity、topologySpreadConstraints），并在所有被拥有的对象上合并 `additionalMetadata`；
- 从旧 operator 就地迁移的工具；
- 用于 day-2 运维的 `kubectl-etcd` 插件。

---

## 总结

- **归属变了，但路线没被吞并**：etcd-operator 捐给 Cozystack，同时继续独立演进，服务 Cozystack、Kamaji 等已在生产使用它的项目。
- **架构核心是抛弃 StatefulSet**：`EtcdCluster` + 每成员一份 `EtcdMember` + etcd 原生 Membership API，让加入、提升、移除都成为 operator 可排序、可等待的显式步骤。
- **新增能力集中在多租户场景**：缩容到零、tmpfs 存储、自动 PDB、`/scale` 子资源与 CEL 校验，都是为了让上层平台（而非人工）安全地管理 etcd。
- **迁移风险很低**：`etcd-migrate` 只改对象所有权与元数据，不搬数据、不重启 Pod、不丢 quorum，DNS 访问方式保持不变。
- **与官方 operator 是两条并行线**：功能覆盖上 aenix 版领先，但升级到跨 minor 版本、单成员故障替换、quorum 丢失恢复这三项还没做完，选型时应按这几条逐项核对。
- 一句话：如果你的场景需要「按成员精细控制 + 平台化托管」，v1alpha2 已经可用；如果需要官方路线背书与 quorum 丢失自动恢复，还要再等。

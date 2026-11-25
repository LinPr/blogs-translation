# Kubernetes 灾难恢复：来自三个可复现故障场景的实践指引

> 原文标题：Kubernetes disaster recovery: Guidance from three reproducible failure scenarios
> 原文链接：https://www.cncf.io/blog/2026/09/10/kubernetes-disaster-recovery-guidance-from-three-reproducible-failure-scenarios/
> 发布日期：2026-09-10
> 原文作者：Saiyam Pathak、Saloni Narang（CNCF Ambassadors）

---

## 核心要点

- 备份成功不等于能恢复：Velero 报告 `Completed` 只证明备份操作完成了，要再往下看 data mover 报出的字节数（示例为 47,989,888 字节）才能确认卷数据真的离开了集群。
- GitOps 只能重建声明状态，重建不了存储状态：sync 显示 `Synced`、Pod 显示 `Running`、仪表盘全绿，然后查询数据库得到 `ERROR: relation "attendees" does not exist`——库在跑，但是空的。
- 两个卷相隔 5 秒各自快照，两个快照都 `ReadyToUse`、单看都完美，合并恢复后却有 25 笔 payment 找不到对应 order；每个操作都成功，恢复点却描述了一个从未存在过的时刻。
- Kubernetes 1.36 中 GA 的 `VolumeGroupSnapshot` 用一个对象按 label 选中全部 PVC，让 CSI 驱动收到一次协调请求，拿到跨卷同一时刻的 crash consistent 恢复点。
- 实验室里从断电生产到数据校验完成，实跑 4 分钟、排练重跑不到 2 分钟，但这两个数字只覆盖脚本化的那一段；真实 RTO 还要把检测、决策、流量切换、回切都包进来。
- 生态仍有三个缺口：没有跨集群故障切换的通用契约、没有标准的「应用恢复单元」、备份完成率被广泛监控而恢复演练结果几乎没人监控。

## 导读

这篇文章要回答的是一个很容易被仪表盘掩盖的问题：你有备份，但你真的能恢复吗？作者搭了一个完全跑在笔记本上的实验室——两个集群、两套服务、一个集群外的 S3 兼容存储、一个 Git 服务——用三个可复现的场景逐个拆开「备份」与「恢复」之间的裂缝：卷数据有没有真的搬走、Git 重建出的空库为什么不算恢复、以及多卷应用为什么会被两个各自成功的快照撕成不一致。每个场景都配有真实的终端输出，包括那条刺眼的 `[FAIL] 25 payments have NO matching order`。读完你会知道该把恢复测试写成什么样——以及为什么「删个 Pod 看它回来」根本不算。

---

## 范围

本文描述三个故障场景，它们把「有备份」和「能恢复」区分开来，以及每个场景引出的指引。每个场景都能在上面的实验室仓库里于一台笔记本上复现，文中展示的每一段终端输出都是从该实验室真实抓取的。

本文覆盖运行在 Kubernetes 上的有状态应用的恢复：验证备份里确实有数据、声明状态与存储状态的分离、以及多卷应用的一致性。它不覆盖合规框架、产品对比、或底层云与数据中心基础设施的恢复，但会指出这些责任从哪里开始。

特定工具只在某个场景需要它的时候出现（Velero、CSI 快照 API）。它们是用来把场景具体化的参考实现。故障模式与指引适用于任何占据同一角色的工具。

## 术语：RPO 与 RTO

> 💡 **译注**：RPO（Recovery Point Objective）是「最多能丢多少时间的数据」，决定备份频率；RTO（Recovery Time Objective）是「多久之内必须恢复服务」，决定演练与自动化的强度。原文把两者画在同一条时间轴上，是为了说明它们是两个方向相反的指标——RPO 往前看（数据落在哪一刻），RTO 往后看（多久能把业务接回来）。混淆二者的典型后果是：备份做得非常勤（RPO 很好），却从没练过恢复（RTO 无从保证）。

## 四个恢复层

一次恢复要真正算数，下面这四层都必须回来：

每一层都有成熟的工具，每一层单独恢复通常都没问题。恢复失败发生在层与层之间的接缝上：恢复好的集群没有数据、恢复好的数据没有流量路径、一个会自动创建空卷的应用定义。下面三个场景各自打断了一个接缝。

{{< figure src="/images/posts/cncf/1602-kubernetes-disaster-recovery-guidance-from-three-reproducible-failure-scenarios/01-recovery-layers.svg"
    caption="必须同时回来的四层：集群/基础设施、工作负载、数据、入口与身份。每层单独恢复都不难，真正的失败发生在层与层的接缝处。" >}}

## 实验室

两个集群、两个服务，全部本地：

- **生产（Production）**：一个 Kubernetes 集群，每个节点都是带自己内核的轻量虚拟机，所以「失去生产」意味着关掉一台机器。
- **恢复（Recovery）**：第二个集群，在出事之前就存在。
- **备份存储（Backup store）**：一个位于两个集群之外的 S3 兼容对象存储，所以失去任何一个集群都不会带走恢复点。两个集群的备份工具都指向同一个 bucket。
- **Git**：一个本地 Git 服务，存放应用 manifest，被恢复集群里的一个 GitOps 控制器监听。

工作负载是一个内容已知的 PostgreSQL 应用（四行数据），所以每次恢复都可以对着预期结果校验，而不是对着一个绿色的仪表盘。

## 场景一：验证备份里确实有数据

一次 Kubernetes 备份有两个截然不同的部分：资源定义（YAML）和持久卷数据。备份工具通过厂商快照、CSI 快照、文件系统备份、或把快照数据搬运到外部存储来保护卷数据。实验室用的是最后一种，工具是 Velero 及其 data mover。

大多数验证停在备份的 `Completed` 状态上。再多走一步，确认卷字节真的搬走了：

```
$ kubectl -n velero get datauploads -l velero.io/backup-name=$BACKUP \
    -o custom-columns='NAME:.metadata.name,PHASE:.status.phase,BYTES:.status.progress.bytesDone'
NAME                                       PHASE       BYTES
guestbook-rehearsal-20260727001126-q2j9m   Completed   47989888
```

这是 data mover 在确认：47,989,888 字节的卷数据离开了集群，落进了外部存储。一个无法为某次备份报出这个数字的备份工具，值得被质疑。

删掉 namespace（连同 PVC），再从这次备份恢复，大约两分钟拿回了同样的四行数据。那是顺利路径，而它掩盖了三件没有任何备份工具会自动替你做好的事：

1. 保护卷数据并不会让数据库备份变成应用一致的。应用需要时，flush 或 quiesce 钩子必须被配置。
2. 恢复到不同的基础设施上可能需要 storage class 映射和其他转换。工具提供机制；每个团队必须自己设计并测试。
3. 备份阶段为 `Completed` 意味着备份操作完成了。它不能证明应用会启动、会含有预期数据、会对外提供流量。只有端到端的恢复测试才能提供这个证据。

**边界。** 备份工具把资源恢复到已经存在的集群里。它们不创建集群、节点、网络、负载均衡器或 DNS。必须有别的东西来恢复 Kubernetes 本身，那个「别的东西」是 infrastructure as code 或 Cluster API。一份以「恢复备份」开头的 DR 计划，必须说明备份被恢复到什么里面。

## 场景二：声明状态不是存储状态

生产集群已断电。恢复集群在灾难之前就存在，它有一个指向 Git 的 GitOps 控制器和一个指向共享存储的备份工具。它从未运行过这个应用。

从 Git 同步应用成功了：sync 报 `Synced`，StatefulSet 滚动部署完成，数据库 Pod 是 `Running` 且 `Ready`，所有仪表盘全绿。然后查询数据库返回：

`ERROR:  relation "attendees" does not exist`

数据库在跑，而它是空的。没有任何东西发生故障。Git 里从来只有声明，所以 Kubernetes 完全按 YAML 说的做了：创建 StatefulSet、创建 Service、为 PVC 提供一个全新的空卷。GitOps 完美重建了声明状态，而没有恢复任何存储状态。

两个工具都是必需的，因为有两样不同的东西要被找回，而每个工具恰好只携带其中一样：Git 存意图，备份存状态。在实验室里，产出可校验数据的那次恢复是：

1. 移除同步创建出来的那个空应用。
2. 从备份存储恢复该应用，包括卷。
3. 对着预期内容校验数据。

这次恢复还跨越了基础设施：备份是在一种节点运行时上取的，恢复到了另一种之上。灾难可能迫使你恢复到不同的基础设施上，所以恢复的可移植性是需要测试的东西，而不是假设的东西。

{{< figure src="/images/posts/cncf/1602-kubernetes-disaster-recovery-guidance-from-three-reproducible-failure-scenarios/02-declared-vs-stored.svg"
    caption="Git 只携带声明状态（intent），备份只携带存储状态（state）：只有 Git 时会得到一个能连上但空无一物的数据库，两个都得有才算恢复。" >}}

**度量。** 在实验室里，从关掉生产到恢复集群里拿到可校验数据，实跑用了四分钟，排练过的重跑不到两分钟。这两个数字都只度量脚本化的那一段；一个生产 RTO 要在这外面再包上检测、决策、流量切换和回切。通用教训是：仪表盘变绿的那一刻不是恢复，数据回来并被校验的那一刻才是。

## 场景三：多卷一致性

真实的有状态应用横跨多个卷：数据库数据加上 WAL、消息中间件的分区、副本集。实验室的替身以每秒五次的速度写入成对数据——把 order *n* 写进一个 PVC，把 payment *n* 写进另一个——并维持一条不变量：每一笔 payment 都必须有对应的 order。

对两个卷分别快照，相隔五秒，得到两个各自 `ReadyToUse`、单独看都完美的快照。把两者都恢复，然后比较最后提交的序列号：

```
last order committed   : 108352
last payment committed : 108377
[FAIL] 25 payments have NO matching order.
[FAIL] Each snapshot succeeded. The restore is still wrong.
```

二十五笔 payment 引用了不存在的 order。没有任何组件失败，每个操作都报告成功，而合并后的恢复点描述了一个从未存在过的时刻。在生产环境里，那五秒的间隙就是一个备份工具在逐个遍历上百个 PVC 的列表。

**API 给出的答案。** [VolumeGroupSnapshot](https://kubernetes.io/blog/2026/05/08/kubernetes-v1-36-volume-group-snapshot-ga/) 在 Kubernetes 1.36 达到 GA。一个对象按 label 选中 PVC，CSI 驱动收到一次针对所有这些卷的、协调一致的 crash consistent 恢复点请求：

```yaml
apiVersion: groupsnapshot.storage.k8s.io/v1
kind: VolumeGroupSnapshot
metadata:
  name: ledger-group-snap
spec:
  volumeGroupSnapshotClassName: csi-hostpath-groupsnapclass
  source:
    selector:
      matchLabels:
        group: ledger
```

恢复该组的成员快照，再跑同一个校验器：

```
last order committed   : 109169
last payment committed : 109169
[OK] Every payment has a matching order. Restore is consistent.
```

适用于实验室之外的注意事项：

- 支持是驱动相关的。一个支持普通 VolumeSnapshot 的驱动，不能证明它也支持组快照；CSI 的组 RPC 是另一套实现。截至 2026 年中，为这个实验室检查过的主要云厂商驱动大多没有实现它们。
- 配置是显式的：snapshot 控制器和 CSI sidecar 上的 CRD 与 feature gate 必须由操作者启用。
- crash consistent 不等于 application consistent。这个 API 消除的是跨卷的时间偏差；它不会 flush 或 quiesce 数据库。
- 实验室用的是 CSI hostpath 测试驱动，它实现了组 RPC，但会顺序归档成员卷，所以在组快照期间写入方被暂停，以保证演示的确定性。时间点保证本身属于生产驱动的存储后端。

{{< figure src="/images/posts/cncf/1602-kubernetes-disaster-recovery-guidance-from-three-reproducible-failure-scenarios/03-snapshot-scope.svg"
    caption="逐卷快照与 VolumeGroupSnapshot 的区别：前者两次快照各自成功却相差数秒，后者由 CSI 驱动一次性协调全部卷，恢复点落在同一时刻。" >}}

## 恢复测试指引

恢复测试不是删掉一个 Pod 然后看它回来；那测的是工作负载的 reconcile。一个恢复测试要：

1. 把一个完整的有状态应用恢复进一个从未运行过它的干净目标中。
2. 对着预期内容校验数据和用户路径，而不是对着资源状态。
3. 用一只秒表把整个过程量下来。

可以从实验室原样迁移到生产的原则：

## 生态中仍然敞着的缺口

这些场景暴露了今天没有任何单一工具能补上的缺口：

1. **没有通用的跨集群故障切换契约。** 数据、工作负载、集群、流量、身份各自都有工具，而每一行都缺同样的东西：与下一行之间的共享契约。产品在各自的 API 里回答了这个问题；核心 Kubernetes 没有定义这个顺序。
2. **没有标准的应用恢复单元。** 核心 Kubernetes 没有一个被维护的 Application 资源，用来声明哪些对象、operator、数据服务和外部依赖必须一起恢复。备份工具用 namespace 和 label，GitOps 控制器有自己的 application 对象，包管理器有 release，每一种划出的边界都不一样。
3. **备份成功被当成恢复的证据。** 备份完成率被广泛监控；恢复演练的结果很少被监控。

## 如何参与

CNCF TAG Operational Resilience 下的 Cloud Native Business Continuity 计划是一个开放提案，正在征集贡献者，目标是做生态缺口分析、更新备份与 DR 指引、以及参考架构：https://github.com/cncf/toc/issues/1779

## 参考资料

- 可复现实验室：https://github.com/saiyam1814/kubecon-japan-dr-demo
- Velero，CNCF Sandbox：https://www.cncf.io/projects/velero/
- Velero 备份钩子：https://velero.io/docs/v1.18/backup-hooks/
- VolumeGroupSnapshot GA 公告：https://kubernetes.io/blog/2026/05/08/kubernetes-v1-36-volume-group-snapshot-ga/
- 本文的博客版本：https://blog.kubesimplify.com/a-backup-is-not-disaster-recovery

---

## 总结

- **「备份成功」是操作状态，不是数据状态。** 看 `datauploads` 的 `bytesDone` 而不是 `Completed`，是成本最低、最容易落地的一条验证；报不出字节数的备份工具本身就值得怀疑。
- **恢复至少需要两个独立的载体。** Git 存意图、备份存状态，两者缺一不可；而 Kubernetes 的默认行为（PVC 自动创建空卷）恰好会让「少了一半」的表现看起来一切正常。
- **多卷应用的一致性必须整体切。** 逐卷快照即使每个都 `ReadyToUse`，也可能产出物理上不可能存在的恢复点；`VolumeGroupSnapshot`（1.36 GA）是标准答案，但要先确认 CSI 驱动真的实现了组 RPC。
- **RTO 是端到端的，实验室数字只是其中一段。** 检测、决策、流量切换、回切都不在那个四分钟里；把实验室数字当成生产 RTO 是最容易犯的错。
- **恢复测试要满足三个条件。** 干净的目标环境、按预期内容校验数据与用户路径、以及秒表；删 Pod 看它回来只验证了 reconcile。
- 一句话：备份是你买的东西，恢复是你练出来的能力——而练的方式是在一个别人还没出事的周二，把它完整跑一遍并计时。

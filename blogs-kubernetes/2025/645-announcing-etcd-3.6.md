# 宣布 etcd v3.6.0 发布

> 原文标题：Announcing etcd v3.6.0
> 原文链接：https://kubernetes.io/blog/2025/05/15/announcing-etcd-3.6/
> 发布日期：2025-05-15
> 原文作者：Benjamin Wang（VMware by Broadcom）

---

## 核心要点

- etcd v3.6.0 是自 2021 年 6 月 15 日 v3.5.0 之后的首个小版本发布，间隔近四年。
- 平均内存占用至少降低 50%，主因是 `--snapshot-count` 默认值从 100,000 下调到 10,000，v3.6 保留的历史记录约为 v3.5 的 10%。
- 读写吞吐平均提升约 10%，来自多项小改动累积，例如 [PR/419](https://github.com/etcd-io/bbolt/pull/419) 对空闲页查询的优化。
- v3.6 是首个完整支持降级的版本，流程为 `etcdctl downgrade validate` → `downgrade enable` → 后台迁移 schema → 滚动降级。
- 破坏性变更：`--enable-v2` 被彻底移除、v3store 成为成员数据的唯一真相源、peer 端点不再服务客户端请求、`etcdctl` 与 `etcdutl` 职责彻底分家。
- 升级硬性前提：必须先升到 v3.5.20（或更高补丁版本）才能继续升到 v3.6.0，否则升级可能失败（对应 issues/19557）；治理上 etcd 正式成为 Kubernetes 的 SIG（sig-etcd）。

## 导读

etcd 的版本节奏一向以「保守」著称，所以 v3.6.0 这种跨了四年的小版本发布本身就是一个信号：它同时收拢了四年的技术债与新能力。这一次的重点不是某个闪亮的新特性，而是三件事的交汇——内存占用砍半、首次支持降级、以及把 Kubernetes 那套 feature gate 与 livez/readyz 语义搬过来。文章还罕见地专门用一节讲「我们找到并修掉的三个可能导致数据不一致的 bug」，以及一条会直接卡住升级的迁移问题。对任何维护 etcd 集群的人，这篇是必读的升级前置材料。

---

今天，我们发布 [etcd v3.6.0](https://github.com/etcd-io/etcd/releases/tag/v3.6.0)，这是自 2021 年 6 月 15 日 etcd v3.5.0 以来的首个次版本发布。本次发布引入了若干新特性，在降级支持、迁移到 v3store 等长期推进的工作上取得了实质进展，并修复了大量严重与重要问题。它还包含内存占用方面的重大优化，提升了效率与性能。

除了 v3.6.0 的特性之外，etcd 已作为 SIG（sig-etcd）加入 Kubernetes，这让我们得以改善项目的可持续性。我们引入了系统化的健壮性测试，以保证正确性与可靠性。通过 etcd-operator 工作组，我们还计划改善易用性。

下面介绍 etcd v3.6.0 中最重要的变更，并讨论未来的发展路线。详细的变更清单请参考 [CHANGELOG-3.6](https://github.com/etcd-io/etcd/blob/main/CHANGELOG/CHANGELOG-3.6.md)。

衷心感谢所有让这次发布成为可能的贡献者！

## 安全性

etcd 认真对待安全。为了增强 v3.6.0 的软件安全性，我们通过集成 `govulncheck` 扫描源码、集成 `trivy` 扫描容器镜像，改进了工作流检查。这些改进也已回合（backport）到受支持的稳定版本中。

etcd 继续遵循[安全发布流程（Security Release Process）](https://github.com/etcd-io/etcd/blob/main/security/security-release-process.md)，确保漏洞得到妥善管理与处置。

## 特性

### 迁移到 v3store

v2store 自 etcd v3.4 起已被弃用，但仍可通过 `--enable-v2` 启用。它一直是成员（membership）数据的真相源。在 etcd v3.6.0 中，由于 `--enable-v2` 标志被移除，v2store 不再能够启用，v3store 成为成员数据的唯一真相源。

虽然 v2store 在 v3.6.0 中依然存在，但如果它包含除成员信息之外的任何数据，etcd 将启动失败。为协助迁移，etcd v3.5.18+ 提供了 `etcdutl check v2store` 命令，用于校验 v2store 是否只包含成员数据（见 [PR 19113](https://github.com/etcd-io/etcd/pull/19113)）。

与 v2store 相比，v3store 提供更好的性能与事务支持。它也是今后持续维护的存储引擎。

v2store 的移除工作仍在进行中，跟踪于 [issues/12913](https://github.com/etcd-io/etcd/issues/12913)。

> 💡 **译注**：为什么要盯着「v2store 里有没有别的数据」？因为 etcd 早期把 v2 与 v3 两套 API 的存储放在同一个数据目录里。v3.6 关掉 v2 API 之后，如果目录里还残留业务 key，etcd 既不能读也不能安全丢弃——静默忽略会掩盖数据，直接启动又可能破坏文件布局，所以它选择「启动失败」这种最保守的策略。`etcdutl check v2store` 就是让你在升级前先确认「残留是空的」，而不是升级后才撞上。

### 降级

etcd v3.6.0 是第一个完整支持降级的版本。这项降级任务的工作横跨 3.5 与 3.6 两个版本，相关工作全部跟踪于 [issues/11716](https://github.com/etcd-io/etcd/issues/11716)。

从高层看，流程是先把数据 schema 迁移到目标版本（例如 v3.5），然后进行滚动降级。

先确保集群健康，并做一次快照备份。然后校验降级是否可行：

```
$ etcdctl downgrade validate 3.5
Downgrade validate success, cluster version 3.6
```

如果降级可行，则启用降级模式：

```
$ etcdctl downgrade enable 3.5
Downgrade enable success, cluster version 3.6
```

接下来 etcd 会在后台迁移数据 schema。迁移完成后，再执行滚动降级。

细节请参考 [Downgrade-3.6](https://etcd.io/docs/v3.6/downgrades/downgrade_3_6/) 指南。

{{< figure src="/images/posts/kubernetes/645-announcing-etcd-3.6/01-downgrade-flow.svg" caption="降级的三段式顺序：validate 只做可行性校验、不改状态；enable 打开降级门控，集群版本仍报 3.6；schema 后台迁移完成后才可以真正把二进制换成 3.5。" >}}

### Feature gate

在 etcd v3.6.0 中，我们引入了 Kubernetes 风格的 feature gate 来管理新特性。此前，我们通过在特性标志名上加 `--experimental` 前缀来表示特性不稳定；一旦特性稳定就移除该前缀，从而造成破坏性变更。现在，特性会从 Alpha 起步，进入 Beta，再到 GA，或被弃用。这为用户带来了平滑得多的升级与降级体验。

详见 [feature-gates](https://etcd.io/docs/v3.6/feature-gates/)。

### livez / readyz 检查

etcd 现在支持 `/livez` 与 `/readyz` 端点，与 Kubernetes 的 Liveness 和 Readiness 探针保持一致。`/livez` 表示 etcd 实例是否存活，`/readyz` 表示它何时可以开始处理请求。该特性也已回合到 release-3.5（自 v3.5.11 起）与 release-3.4（自 v3.4.29 起）。详见 [livez/readyz](https://etcd.io/docs/v3.6/op-guide/monitoring/)。

已有的 `/health` 端点仍然可用。`/livez` 类似于 `/health?serializable=true`，而 `/readyz` 类似于 `/health` 或 `/health?serializable=false`。显然，`/livez` 与 `/readyz` 端点语义更清晰、更易理解。

### v3discovery

在 etcd v3.6.0 中引入了新的发现协议 [v3discovery](https://etcd.io/docs/v3.6/dev-internal/discovery_protocol/)，它基于 clientv3 实现。该协议便于在引导（bootstrap）阶段发现所有集群成员。

此前基于 clientv2 的 [v2discovery](https://etcd.io/docs/v3.5/dev-internal/discovery_protocol/) 协议已被弃用。此外，依赖 v2discovery 的公共发现服务 <https://discovery.etcd.io/> 不再维护。

## 性能

### 内存

在本次发布中，我们把平均内存消耗降低了至少 50%（见图 1）。这一改进主要归因于两项改动：

- `--snapshot-count` 的默认值从 v3.5 的 100,000 下调到 v3.6 的 10,000。因此 etcd v3.6 现在保留的历史记录只有 v3.5 的约 10%。
- Raft history 的压缩更频繁，见 [PR/18825](https://github.com/etcd-io/etcd/pull/18825)。

***图 1：** etcd v3.5.20 与 v3.6.0-rc.2 在不同读写比下的内存占用对比。每个子图展示某一特定读写比下内存占用随时间的变化。红线代表 etcd v3.5.20，青绿线代表 v3.6.0-rc.2。在所有测试过的比例下，v3.6.0-rc.2 的内存占用都更低、更稳定。*

{{< figure src="/images/posts/kubernetes/645-announcing-etcd-3.6/02-memory-reduction.svg" caption="内存下降的两个来源殊途同归：snapshot-count 决定一次快照之间累积多少条记录，history 压缩决定已应用的条目多久被回收，两者都在减少「常驻内存里的历史」。代价是快照更频繁、磁盘 I/O 略增。" >}}

### 吞吐

与 v3.5 相比，etcd v3.6 在读写吞吐上均带来约 10% 的平均性能提升（见图 2、3、4、5）。这一提升并不归功于任何单一的重大改动，而是多项小幅增强累积的结果。其中一个例子是 [PR/419](https://github.com/etcd-io/bbolt/pull/419) 引入的空闲页查询优化。

***图 2：** 高写入比下 etcd v3.5.20 与 v3.6.0-rc.2 的读吞吐对比。读写比为 0.0078，即每 128 次写对应 1 次读。右侧柱状图展示 v3.6.0-rc.2 相对 v3.5.20 的读吞吐提升百分比，范围从 3.21% 到 25.59%。*

***图 3：** 高读取比下 etcd v3.5.20 与 v3.6.0-rc.2 的读吞吐对比。读写比为 8，即每次写对应 8 次读。右侧柱状图展示 v3.6.0-rc.2 相对 v3.5.20 的读吞吐提升百分比，范围从 4.38% 到 27.20%。*

***图 4：** 高写入比下 etcd v3.5.20 与 v3.6.0-rc.2 的写吞吐对比。读写比为 0.0078，即每 128 次写对应 1 次读。右侧柱状图展示 v3.6.0-rc.2 相对 v3.5.20 的写吞吐提升百分比，范围从 2.95% 到 24.24%。*

***图 5：** 高读取比下 etcd v3.5.20 与 v3.6.0-rc.2 的写吞吐对比。读写比为 8，即每次写对应 8 次读。右侧柱状图展示 v3.6.0-rc.2 相对 v3.5.20 的写吞吐提升百分比，范围从 3.86% 到 28.37%。*

## 破坏性变更

本节强调几项值得注意的破坏性变更。完整清单请参考[从 v3.5 升级到 v3.6](https://etcd.io/docs/v3.6/upgrades/upgrade_3_6/) 与 [CHANGELOG-3.6](https://github.com/etcd-io/etcd/blob/main/CHANGELOG/CHANGELOG-3.6.md)。

**旧二进制与新 schema 版本不兼容**

旧的 etcd 二进制与更新的数据 schema 版本不兼容。例如 etcd 3.5 无法用 etcd 3.6 创建的数据启动，etcd 3.4 也无法用 3.5 或 3.6 创建的数据启动。

降级 etcd 时，务必遵循文档中的降级流程。仅替换二进制或镜像会导致不兼容问题。

### Peer 端点不再服务客户端请求

客户端端点（`--advertise-client-urls`）只用于服务客户端请求，而 peer 端点（`--initial-advertise-peer-urls`）只用于节点间通信。然而由于实现上的疏忽，在 etcd 3.4 与 3.5 中 peer 端点也能处理客户端请求。这种行为具有误导性，并鼓励了错误的使用方式。在 etcd 3.6 中，这一误导性行为通过 [PR/13565](https://github.com/etcd-io/etcd/pull/13565) 得到修正：peer 端点不再服务客户端请求。

### etcdctl 与 etcdutl 的边界更清晰

`etcdctl` 与 `etcdutl` 都是命令行工具。`etcdutl` 是离线工具，设计为直接操作 etcd 数据文件；而 `etcdctl` 是在线工具，通过网络与 etcd 交互。此前两者存在一些功能重叠，这些重叠在 3.6.0 中被移除。

- 移除 `etcdctl defrag --data-dir`

  `etcdctl defrag` 命令只支持在线碎片整理，不再支持离线碎片整理。要执行离线碎片整理，请改用 `etcdutl defrag --data-dir` 命令。
- 移除 `etcdctl snapshot status`

  `etcdctl` 不再支持获取快照状态。请改用 `etcdutl snapshot status` 命令。
- 移除 `etcdctl snapshot restore`

  `etcdctl` 不再支持从快照恢复。请改用 `etcdutl snapshot restore` 命令。

> 💡 **译注**：为什么要把 `etcdctl` 与 `etcdutl` 拆干净？因为两者的危险等级不同：`etcdutl` 直接改磁盘上的数据文件，必须要求 etcd 进程已停止；`etcdctl` 走网络，动的是活着的集群。把 `defrag`、`snapshot restore` 这类「离线才安全」的操作留在在线工具里，容易出现「对运行中的节点做 restore」这种事故。拆开之后，出现「必须先停进程」这类错误只能在 `etcdutl` 一侧发生，用户被迫意识到风险。

## 关键 bug 修复

正确性始终是 etcd 项目的最高优先级。在开发 3.6.0 的过程中，我们发现并修复了几个值得注意的 bug，它们在特定情况下可能导致数据不一致。这些修复已回合到先前的版本，但我们认为值得在此特别提及。

- **高负载下崩溃时的数据不一致**

  此前，etcd 在应用数据时会先更新 consistent-index，然后提交数据。但这些操作不是原子的。如果 etcd 在这中间崩溃，就可能导致数据不一致（见 [issue/13766](https://github.com/etcd-io/etcd/issues/13766)）。该问题在 v3.5.0 中引入，并在 v3.5.3 中通过 [PR/13854](https://github.com/etcd-io/etcd/pull/13854) 修复。

- **单节点集群中的持久性 API 保证被破坏**

  当客户端写入数据并收到成功响应时，数据理应已持久化。然而如果 etcd 在向客户端发出成功响应后立即崩溃，数据可能会丢失。这是一个遗留问题（见 [issue/14370](https://github.com/etcd-io/etcd/issues/14370)），影响所有先前的发布版本。它在 v3.4.21 与 v3.5.5 中通过 [PR/14400](https://github.com/etcd-io/etcd/pull/14400) 得到处理，并在 main 分支（现为 release-3.6）的 raft 侧通过 [PR/14413](https://github.com/etcd-io/etcd/pull/14413) 修复。

- **碎片整理期间崩溃导致的 Revision 不一致**

  如果 etcd 在碎片整理操作期间崩溃，重启后它可能重新应用一些已经应用过的条目，从而导致 revision 不一致问题（见 [PR/14685](https://github.com/etcd-io/etcd/pull/14685) 中的讨论）。该问题在 v3.5.0 中引入，并在 v3.5.6 中通过 [PR/14730](https://github.com/etcd-io/etcd/pull/14730) 修复。

## 升级问题

本节强调从 etcd v3.5 升级到 v3.6 时一个常见问题 [issues/19557](https://github.com/etcd-io/etcd/issues/19557)，它可能导致升级过程失败。完整的升级指南请参考[从 v3.5 升级到 v3.6](https://etcd.io/docs/v3.6/upgrades/upgrade_3_6/)。

该问题在 etcd v3.5.1 中引入，并在 v3.5.20 中解决。

**关键结论**：用户必须先升级到 etcd v3.5.20（或更高的补丁版本），然后才能升级到 etcd v3.6.0；否则升级可能失败。

更多背景与技术细节见 [upgrade_from_3.5_to_3.6_issue](https://etcd.io/blog/2025/upgrade_from_3.5_to_3.6_issue/)。

## 测试

我们引入了[健壮性测试（Robustness testing）](https://github.com/etcd-io/etcd/tree/main/tests/robustness)来验证正确性，这一直是我们的最高优先级。它会向 etcd 集群施加各种类型与规模的流量，同时并发注入随机 failpoint，记录所有操作（包括请求与响应），最后执行线性一致性（linearizability）检查。它还会验证 [Watch API](https://etcd.io/docs/v3.5/learning/api_guarantees/#watch-apis) 的各项保证未被违反。健壮性测试提升了我们对每个 etcd 发布版本质量的信心。

我们已把大部分 etcd 工作流测试迁移到 Kubernetes 的 Prow 测试基础设施，以利用其优势，例如用于查看测试结果的漂亮仪表盘，以及让贡献者自行重跑失败测试的能力。

## 平台

在保留所有现有受支持平台的同时，我们把 Linux/ARM64 提升为 Tier 1 支持。更多细节请参考 [issues/15951](https://github.com/etcd-io/etcd/issues/15951)。受支持平台的完整列表见 [supported-platform](https://etcd.io/docs/v3.6/op-guide/supported-platform/)。

## 依赖

### 依赖升级指南

我们发布了一份官方指南，说明如何为 etcd 的 main 分支与稳定版本升级依赖。它也涵盖如何更新 Go 版本。更多细节请参考 [dependency_management](https://github.com/etcd-io/etcd/blob/main/Documentation/contributor-guide/dependency_management.md)。有了这份指南，现在任何贡献者都能协助依赖升级。

### 核心依赖更新

[bbolt](https://github.com/etcd-io/bbolt) 与 [raft](https://github.com/etcd-io/raft) 是 etcd 的两个核心依赖。

etcd v3.4 与 v3.5 都依赖 bbolt v1.3，而 etcd v3.6 依赖 bbolt v1.4。

对于 release-3.4 与 release-3.5 分支，raft 包含在 etcd 仓库本身之中，因此 etcd v3.4 与 v3.5 不依赖外部 raft 模块。从 etcd v3.6 开始，raft 被移到了独立仓库（[raft](https://github.com/etcd-io/raft)），首个独立的 raft 发布版本是 v3.6.0。因此 etcd v3.6.0 依赖 raft v3.6.0。

汇总见下表：

| etcd 版本 | bbolt 版本 | raft 版本 |
| --- | --- | --- |
| 3.4.x | v1.3.x | N/A |
| 3.5.x | v1.3.x | N/A |
| 3.6.x | v1.4.x | v3.6.x |

### grpc-gateway@v2

我们在 etcd v3.6.0 中通过 [PR/16595](https://github.com/etcd-io/etcd/pull/16595) 把 [grpc-gateway](https://github.com/grpc-ecosystem/grpc-gateway) 从 v1 升级到 v2。这是迈向 [protobuf-go](https://github.com/protocolbuffers/protobuf-go)（Go 语言 protocol buffer API 实现的第二个大版本）的重要一步。

grpc-gateway@v2 被设计为与 [protobuf-go](https://github.com/protocolbuffers/protobuf-go) 配合工作。然而 etcd v3.6 仍然依赖已弃用的 [gogo/protobuf](https://github.com/gogo/protobuf)，后者实际上是 protocol buffer v1 的实现。为解决这一不兼容，我们对生成的 \*.pb.gw.go 文件应用了一个[补丁](https://github.com/etcd-io/etcd/blob/158b9e0d468d310c3edf4cf13f2458c51b0406fa/scripts/genproto.sh#L151-L184)，把 v1 消息转换为 v2 消息。

### grpc-ecosystem/go-grpc-middleware/providers/prometheus

我们通过 [PR/19195](https://github.com/etcd-io/etcd/pull/19195) 从已弃用（且已归档）的 [grpc-ecosystem/go-grpc-prometheus](https://github.com/grpc-ecosystem/go-grpc-prometheus) 切换到 [grpc-ecosystem/go-grpc-middleware/providers/prometheus](https://github.com/grpc-ecosystem/go-grpc-middleware/tree/main/providers/prometheus)。这一改动确保了对 gRPC Prometheus 集成的最新特性与改进的持续支持与获取。

## 社区

etcd 社区出现了令人兴奋的发展，反映出我们持续加强协作、改善可维护性、演进项目治理的承诺。

### etcd 成为 Kubernetes SIG

etcd 已正式成为 Kubernetes 的特别兴趣小组：SIG-etcd。这一变化反映了 etcd 作为 Kubernetes 主要数据存储的关键角色，并为长期治理与跨项目协作建立了一个更有结构、更透明的家。新的 SIG 定位将有助于理顺决策流程、让路线图与 Kubernetes 的需求对齐，并吸引更广泛的社区参与。

### 新的贡献者、maintainer 与 reviewer

我们看到了来自贡献者日益增长的参与度，由此新增了三位 maintainer：

- [fuweid](https://github.com/fuweid)
- [jmhbnz](https://github.com/jmhbnz)
- [wenjiaswe](https://github.com/wenjiaswe)

他们持续的贡献对推动项目前进至关重要。

我们还欢迎两位新的 reviewer 加入项目：

- [ivanvc](https://github.com/ivanvc)
- [siyuanfoundation](https://github.com/siyuanfoundation)

我们感谢他们对代码质量的投入，以及愿意在社区中承担更广泛审查职责的意愿。

**新的发布团队**

我们组建了一个由 [ivanvc](https://github.com/ivanvc) 与 [jmhbnz](https://github.com/jmhbnz) 领导的新发布团队，通过自动化许多此前手工的步骤来理顺发布流程。受 Kubernetes SIG Release 启发，我们采纳了若干最佳实践，包括明确定义发布团队角色，以及引入 release shadow 以支持知识共享与团队可持续性。这些改动让我们的发布更顺畅、更可靠，使我们能以更大的信心与一致性面对每一次发布。

### 介绍 etcd Operator 工作组

为进一步推进 etcd 的运维卓越性，我们成立了一个新的工作组：[WG-etcd-operator](https://github.com/kubernetes/community/tree/master/wg-etcd-operator)。该工作组致力于通过 etcd-operator，让运行在 Kubernetes 环境中的 etcd 集群实现自动、高效的运维。

## 未来发展

遗留的 v2store 自 etcd v3.4 起已被弃用，而 `--enable-v2` 标志在 v3.6 中被彻底移除。这意味着从 v3.6 起，不再有办法启用或使用 v2store。然而 etcd 内部仍从遗留的 v2 快照进行引导。为解决这一不一致，我们计划改为让 etcd 从 v3store 引导，并根据 `consistent-index` 重放 WAL 条目。该工作跟踪于 [issues/12913](https://github.com/etcd-io/etcd/issues/12913)。

最持久的挑战之一仍来自 kube-apiserver 发出的大范围（large range）查询，其不可预测的特性可能导致进程崩溃。范围流（range stream）特性最初在 [v3.5 发布博客的「未来路线图」](https://etcd.io/blog/2021/announcing-etcd-3.5/#future-roadmaps)中提出，仍然是一个值得重新审视的想法，用以应对大范围查询带来的挑战。

更多细节与后续计划请参考 [etcd 路线图](https://github.com/etcd-io/etcd/blob/main/Documentation/contributor-guide/roadmap.md)。

本文是[原文](https://etcd.io/blog/2025/announcing-etcd-3.6/)的镜像。

---

## 总结

- **升级有两道前置关卡**：必须先到 v3.5.20+（否则会撞上 issues/19557），且升级前用 `etcdutl check v2store` 确认没有非成员数据残留。
- **降级不是「换回二进制」**：必须走 validate → enable → 等 schema 迁移完成 → 滚动替换的完整流程；直接换二进制属于明确写在文档里的错误做法。
- **内存收益伴随取舍**：`--snapshot-count` 从 100,000 降到 10,000 换来约 50% 的内存下降，代价是快照更频繁、写放大略微增加。如果你对快照开销敏感，需要重新评估这个默认值。
- **两处最容易踩的兼容坑**：peer 端点不再接受客户端请求（历史上有人把它配进客户端列表），以及 `etcdctl defrag/snapshot` 的离线子命令被移除（脚本里出现 `etcdctl defrag --data-dir` 会直接失败）。
- **治理变化比特性更长期**：成为 sig-etcd 意味着路线图将与 Kubernetes 的需求更紧密对齐，这一点对使用 etcd 的集群运维者比任何单个特性都重要。

一句话概括：v3.6.0 是一次「攒了四年」的发布——省内存、能降级、语义对齐 Kubernetes，但升级路径上有两道必须先过的手续。

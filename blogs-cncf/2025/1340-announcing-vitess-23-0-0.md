# Vitess 23.0.0 发布

> 原文标题：Announcing Vitess 23.0.0
> 原文链接：https://www.cncf.io/blog/2025/11/04/announcing-vitess-23-0-0/
> 发布日期：2025-11-04

---

## 核心要点

- `vitess/lite:latest` 的默认 MySQL 版本从 **8.0.40** 跳到 **8.4.6**，VTGate 对外通告的版本号同步改为 8.4.6。
- Operator 用户从 MySQL 8.0 升 8.4 必须走四步：加 `innodb_fast_shutdown=0` → 等 Pod 健康 → 换镜像 → 撤参数，只在跨大版本时做一次。
- VTGate 新增 `TransactionsProcessed`（维度 Shard、Type），VTOrc 新增 `SkippedRecoveries`（维度 RecoveryName、Keyspace、Shard、Reason），把「为什么不恢复」变成了可查的指标。
- 清理动作明确：删除 `QueriesProcessed`、`QueriesRouted`、`QueriesProcessedByTable`、`QueriesRoutedByTable` 四个 VTGate 指标，删除 VTOrc 的 `/api/aggregated-discovery-metrics` 端点，`DiscoverInstanceTimings` 更名为 `DiscoveryInstanceTimings`。
- 运维侧收紧：`--consul_auth_static_file` 现在要求 JSON 里至少有一条凭据，VTOrc 支持动态开关基于 EmergencyReparentShard 的恢复。
- 托管 MySQL 配置默认改用 `caching-sha2-password`，与 8.4 的默认认证插件对齐。

## 导读

Vitess 23 不是一次架构级改动，而是把默认值与历史技术债一起推进一格的版本：MySQL 8.4.6 成为默认后端，Operator 用户必须按固定四步完成一次性升级；可观测性面同时做了加减法，新增事务处理与「被跳过的恢复」两类指标，删掉四个旧 VTGate 指标和一个 VTOrc 端点。对生产用户来说，需要立刻行动的是三件事——扫一遍看板与告警里对被删指标的引用、按四步走完 8.0 → 8.4 的升级、确认 VTGate 的 `mysql_server_version` 与实际后端一致。读完你能判断这次升级属于「顺手跟一下」还是「必须先排期」，以及最可能在哪一步踩坑。

---

Vitess 团队很高兴发布 Vitess 23.0.0 —— Vitess 的最新大版本。这个版本带来了新的默认值、更好的运维工具，以及更精细的指标。

本次发布建立在 22 版本的坚实基础上，目标是让部署和可观测性更顺畅，同时继续放心地横向扩展 MySQL 工作负载。

## 为什么这个版本重要

对在生产环境使用 Vitess 的用户来说，这个版本的意义体现在几个方面：

- **升级默认值：** 把 MySQL 8.4 变成默认，能让部署更具前瞻性，也释放出向前兼容的信号。
- **更好的指标：** 新增的可观测性让事务路由、分片行为和恢复动作都能看得更深 —— 调试和告警因此更精准。
- **清理与废弃：** 移除遗留指标和 API，简化监控并避免混淆。
- **运维强度：** 增强的 VTOrc 与拓扑控制降低了大规模集群的风险，也收紧了安全边界。

## Vitess 23 有什么新东西

以下是一些你应该了解的重点变更：

### 新的默认版本

- `vitess/lite:latest` 镜像的默认 MySQL 版本已从 **8.0.40** 提升到 **8.4.6**。
  → [PR #18569](https://github.com/vitessio/vitess/pull/18569)
- VTGate 现在默认对外通告 MySQL 8.4.6（而不是 8.0.40）。如果你的后端用的是别的版本，相应设置 `mysql_server_version` 标志。
  → [PR #18568](https://github.com/vitessio/vitess/pull/18568)
- **Operator 用户的重要升级细节：**
  用 Vitess Operator 从 MySQL 8.0 → 8.4 升级时，必须：
  1. 在 YAML 的额外 .cnf 中加入 `innodb_fast_shutdown=0`。
  2. 应用该文件，并等到所有 Pod 健康。
  3. 把镜像切换到 `vitess/lite:v23.0.0`。
  4. 移除 `innodb_fast_shutdown=0` 并重新应用。

  这一步只在跨 8.0 → 8.4 时需要做一次。详见[官方发布说明](https://github.com/planetscale/vitess/blob/5164fafb70b43192f4965842ae0a8679f8b2dd83/changelog/23.0/23.0.0/release_notes.md#upgrade-instructions-for-operator-users)。

下图是这个四步序列的时序，顺序不能调换：

{{< figure src="/images/posts/cncf/1340-announcing-vitess-23-0-0/02-operator-upgrade.svg"
    caption="Operator 升级路径：先用 innodb_fast_shutdown=0 让 8.0 实例干净停库，再换镜像跨到 8.4，最后撤回参数。" >}}

> 💡 **译注**：`innodb_fast_shutdown` 决定 InnoDB 关闭时做多少收尾工作。取值 `0` 表示关闭时完成 full purge 与 change buffer 合并、把脏页刷干净；`1`（默认）会跳过部分步骤，`2` 连刷盘都跳过、直接把日志留着下次启动做崩溃恢复。跨大版本升级之所以必须先设成 `0`，是因为 8.4 启动时要做数据字典相关的迁移，如果进来的是一个「看起来像崩溃后」的实例，恢复过程会和升级动作叠在一起，出问题很难界定责任方。因此这四步的本质是：先把「关库」这件事做干净，再让新版本接手。

> 💡 **译注**：`mysql_server_version` 是 VTGate 对外「自称」的版本号，客户端驱动靠它决定启用哪些语法和协议特性。它不会真的改变后端 MySQL 的版本，所以升级后如果不同步修改，会出现「驱动以为连的是 8.0」或「驱动以为 8.4 支持某特性、实际后端给不出」这类静默错配。

### 新增与改进的指标

- **VTGate：** 新指标 `TransactionsProcessed`（维度：Shard、Type），按分片与事务类型统计 VTGate 处理的事务数。
  → [PR #18408](https://github.com/vitessio/vitess/pull/18408)
- **VTOrc：** 新指标 `SkippedRecoveries`（维度：RecoveryName、Keyspace、Shard、Reason），跟踪有多少次恢复被跳过、原因是什么。
  → [PR #18405](https://github.com/vitessio/vitess/pull/18405)

这些改进增强了可观测性，帮助运维人员以更细的粒度跟踪系统行为。

下图示意这两个新指标各自落在哪个组件、能下钻到什么维度：

{{< figure src="/images/posts/cncf/1340-announcing-vitess-23-0-0/01-metrics.svg"
    caption="Vitess 23 的三个观测/默认值改动点：VTGate 的事务计数、VTOrc 的跳过恢复计数，以及 VTTablet 的认证插件默认值。" >}}

> 💡 **译注**：`SkippedRecoveries` 带 `Reason` 维度，是这次最实用的一个变化。过去「VTOrc 没有去恢复这个分片」只能靠在日志里翻，运维无法区分「恢复失败」和「压根没触发/被主动放弃」——前者要立刻处理，后者往往是因为刚刚有人工操作或正在做计划内切换，属于正常行为。把跳过原因变成指标标签之后，告警就能只对真正需要介入的那类原因触发，避免恢复告警长期被噪声淹没。

### 废弃与移除

- **VTOrc 指标改名：** `DiscoverInstanceTimings` → `DiscoveryInstanceTimings`。
  → [PR #18406](https://github.com/vitessio/vitess/pull/18406)
- **移除已废弃的 VTGate 指标：** `QueriesProcessed`、`QueriesRouted`、`QueriesProcessedByTable`、`QueriesRoutedByTable`。
  → [PR #17727](https://github.com/vitessio/vitess/pull/17727)
- **移除 VTOrc API 端点：** `/api/aggregated-discovery-metrics`。
  → [PR #18407](https://github.com/vitessio/vitess/pull/18407)

### 拓扑与 VTOrc 增强

- `--consul_auth_static_file` 标志现在**要求提供的 JSON 中至少包含一条凭据**。
  → [PR #18409](https://github.com/vitessio/vitess/pull/18409)
- VTOrc 现在支持**动态控制基于 EmergencyReparentShard 的恢复**。
  → [PR #18410](https://github.com/vitessio/vitess/pull/18410)

这些改动提升了集群管理的操作安全性与韧性。

### VTTablet 与 CLI / Docker 更新

- 托管 MySQL 配置现在默认使用 `caching-sha2-password`。
  → [PR #18403](https://github.com/vitessio/vitess/pull/18403)
- MySQL 时区环境变量的传递得到改进。
  → [PR #18404](https://github.com/vitessio/vitess/pull/18404)
- 澄清了 gRPC tabletmanager 客户端的错误行为。
  → [PR #18402](https://github.com/vitessio/vitess/pull/18402)
- Docker 镜像工作流与标志更新，以保持一致。
  → [PR #18411](https://github.com/vitessio/vitess/pull/18411)

## 升级说明

- 检查自定义看板：如果依赖了被移除的指标，请改用新指标（`TransactionsProcessed` 等）。
- 从 8.0 → 8.4 升级的 Operator 用户：按[四步序列](https://github.com/planetscale/vitess/blob/5164fafb70b43192f4965842ae0a8679f8b2dd83/changelog/23.0/23.0.0/release_notes.md#upgrade-instructions-for-operator-users)执行。
- 如果你在 VTGate 中覆盖了 `mysql_server_version`，确保它与后端 MySQL 版本一致。
- 涉及 reparent、恢复或 Consul 集成的改动，先在 staging 环境验证。

## 下一步

我们正推动 Vitess 继续演进：

- 更深入的 MySQL 8.4 兼容性。
- 在 VReplication、MoveTables 和 Resharding 上扩展可观测性。
- 持续改进 Operator 的可靠性与清晰度。

## 致谢

本次发布得益于 Vitess 社区和 PlanetScale 团队数十位贡献者的工作。
感谢你们提交 bug、测试 RC，帮助 Vitess 保持健壮与可扩展。

继续扩展。

---

想了解每个细节，请看
👉 [Vitess 23.0.0 完整发布说明](https://github.com/planetscale/vitess/blob/5164fafb70b43192f4965842ae0a8679f8b2dd83/changelog/23.0/23.0.0/release_notes.md)

---

## 总结

1. **这次升级的主要成本在 Operator 用户身上。** 普通用户换镜像即可，Operator 用户必须按「加参数 → 等健康 → 换镜像 → 撤参数」的顺序走完，跨大版本只做一次。
2. **默认值一次性推进到 MySQL 8.4.6 与 `caching-sha2-password`。** 两者是配套的：8.4 的默认认证插件就是 caching_sha2，保持一致能避免运维在插件上做额外适配。
3. **监控面是「一进一出」。** 新增 `TransactionsProcessed` 与 `SkippedRecoveries`，同时删掉四个历史 VTGate 指标和一个 VTOrc 端点；升级前先扫一遍告警规则和看板里的引用，否则会静默变成空白面板。
4. **`SkippedRecoveries` 的价值在 `Reason` 标签。** 它把「恢复失败」和「主动不恢复」拆开，是降低恢复类告警噪声的关键。
5. **安全边界在收紧。** `--consul_auth_static_file` 要求至少一条凭据，意味着原本「文件存在即可」的配置会在启动阶段直接报错，属于升级时会立刻暴露、但不难修的一类问题。

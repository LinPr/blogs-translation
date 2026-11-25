# Vitess 14 发布

> 原文标题：Announcing Vitess 14
> 原文链接：https://www.cncf.io/blog/2022/06/28/announcing-vitess-14/
> 发布日期：2022-06-28
> 原文作者：Vitess 工程团队

---

## 核心要点

- Vitess 14 正式 GA，三大关键变化：**Online DDL 转 GA**、**Gen4 planner 成为默认规划器**、**VTAdmin 与 VTOrc 进入 beta**。
- Online DDL 里 Vitess 原生方式与 `gh-ost` 方式已生产可用；`pt-osc` 仍为实验特性，原因是社区采用与反馈不足。
- Gen4 取代 V3 成为默认 planner，带来 UPDATE/INSERT 来自 SELECT、跨分片聚合等此前不支持的查询能力，仍可切回 V3。
- 命令行语法开始标准化，部分旧写法已弃用并将在**下一个版本**中被移除；`vtctld` 的新 gRPC 接口 `VtctldServer` 可用，计划在 **Vitess 15** 开始弃用旧接口与 `vtctlclient`。
- VTOrc 仍是实验特性，但本版解决了多实例联邦互相干扰的问题，并把 durability policy 从命令行配置迁移到 topology server 中存储。
- 基准测试显示 v14.0.0 相对 v13.0.0 性能提升约 **10%**，主要来自移除了内部的 SAVEPOINT 查询执行。

## 导读

这是 Vitess 14 的发布公告，作者是 Vitess 工程团队。文章不炫新特性，而是按「易用性、GA、可靠性、性能」四条线列出这一版真正动了什么。对运维者最关键的是两件事：命令行与 `vtctlclient` 的弃用时间表已经开始计时（Vitess 15 就动手），以及 VTAdmin 需要先打开 `grpc-vtctld` 才能工作。读完你能判断这次升级是否需要改运维脚本，以及 Online DDL 和 Gen4 现在能不能放心依赖。

---

我们很高兴宣布 [Vitess 14](https://github.com/vitessio/vitess/releases/tag/v14.0.0) 正式可用（general availability）。

## 主要主题

在这个新版本中，Vitess 的多个方面都有重大改进，包括易用性与可靠性：

- Online DDL 现在已 GA。
- Gen4 planner 成为新的默认规划器。
- VTAdmin 与 VTOrc 在 Vitess 14 中正式进入 beta。

## 易用性

### 命令行语法弃用

本次发布标志着 Vitess 开始标准化其命令行与 flag 语法。部分旧语法已被弃用，并将在下一个版本中失效。详情与迁移说明请参考发布说明。

### VtctldServer 与客户端

用于 `vtctld` 集群管理的新 gRPC API [`VtctldServer`](https://github.com/vitessio/vitess/issues/7058) 已可使用。我们的目标是在 Vitess 15 开始弃用旧接口，因此用户现在就该着手迁移。如何启用新服务请参考 `grpc-vtctld` 文档。

Vitess 14 还提供了与新的 gRPC 服务接口对应的新 vtctld 客户端（`vtctldclient`）。启用新服务之后，用户就可以开始用这个新客户端执行集群管理命令。可用命令及其选项列表请参考客户端文档。`vtctldclient` 与旧版 `vtctlclient` 都提供了 shim 机制，可以互相使用对方的 CLI 语法以减轻迁移负担，具体见迁移文档。与旧版服务一样，我们的目标是在 Vitess 15 开始弃用 `vtctlclient`，因此用户现在就该着手迁移。

> 💡 **译注**：为什么这种「先给 shim 再弃用」的节奏值得留意？Vitess 的运维命令大量出现在脚本、Ansible playbook、CI 流水线里，直接改名会让升级当天所有自动化一起挂掉。双向 shim 的作用是让新旧两种写法在过渡期都能跑，于是你可以先把二进制升级、脚本原封不动；等确认无问题，再逐个把脚本里的 `vtctlclient` 换成 `vtctldclient`。也就是说「弃用公告」这一版其实是**留给你改脚本的窗口期**，窗口在 Vitess 15 关闭。

### VTAdmin

Vitess 14 包含 VTAdmin 的 beta 版本——这是 Vitess 下一代集群管理 API 与 UI。VTAdmin 提供单一控制面来管理多个 Vitess 集群，并将取代旧的 VTCtld Web UI。我们的目标是在 Vitess 15 正式 GA，因此鼓励用户在本发布周期内试用 VTAdmin 并[提供反馈](https://github.com/vitessio/vitess/issues/new/choose)。如何配置与运行 VTAdmin 的指南已发布在官网上。

请注意，VTAdmin 需要新的 `grpc-vtctld` 服务才能向你希望它管理的集群发起 RPC，因此你的 `vtctld` 组件必须启用该服务。

想了解细节的人可以读原始[架构 RFC](https://github.com/vitessio/vitess/issues/7117)，并加入 [Vitess Slack](https://vitess.io/slack) 的 #feat-vtadmin 频道。

## GA 公告

### Online DDL

Vitess 原生与基于 `gh-ost` 的 Online DDL 功能现已 GA。`pt-osc` 仍被视为实验特性，主要原因是尚未获得足够的社区采用与反馈。

本次发布中 Online DDL 还有许多其他改进，详情请参考发布说明。

### 查询规划器

Vitess 团队两年前开始开发新的查询规划器，原因是[多方面的](https://vitess.io/blog/2021-11-02-why-write-new-planner/)。这个规划器叫 Gen4，在 Vitess 14 中成为默认。它取代了更早的查询规划器 V3。如果你想了解更多，或者想切回 V3，请务必阅读[发布说明中的相关章节](https://github.com/vitessio/vitess/blob/main/doc/releasenotes/14_0_0_summary.md#gen4-is-now-the-default-planner)。新规划器让我们得以支持更多查询。新增查询支持的例子包括从 SELECT 出发的 UPDATE/INSERT，以及跨分片聚合查询。

## 可靠性

### VTOrc

VTOrc 在 Vitess 14 中仍属实验特性。在这个版本里，把 VTOrc 做成 Vitess 一等组件的工作又向前推进一步。

- VTOrc 现在与 VTCtld 干净集成，从 VTCtld 执行集群操作不会导致 VTOrc 采取多余动作。
- 本版解决了联邦（federation）问题。现在可以运行多个 VTOrc 实例监视同一组 keyspace，而不会互相踩脚。

durability policy 的配置方式已重构：它不再通过命令行配置提供，而是存储在 topology server 中。VTOrc 与 VTCtld 都会从那里读取并遵循所配置的 durability policy。

Emergency Reparent Shard（紧急重父化分片）的能力得到增强：现在可以依据为该 keyspace 设置的 durability policy，容忍不止一次故障。

你可以通过关注原始 [RFC](https://github.com/vitessio/vitess/issues/6612) 与 [durability RFC](https://github.com/vitessio/vitess/issues/8975) 来跟进 VTOrc 的进展。

> 💡 **译注**：为什么把 durability policy 从命令行搬进 topology server 是个实质改进？命令行配置是**每个进程各一份**的：`vtctld` 和多个 `VTOrc` 实例各自启动时读自己那份，只要有一份写错或者启动顺序不同，两个组件对「这个 keyspace 能容忍几次故障」的理解就不一致——而 Emergency Reparent 正是在故障现场做决策，理解不一致的直接后果是选错新主库或者反复切换。放进 topology server 后，配置变成全局唯一事实来源，读写都走同一份数据，这跟把副本数、分片信息放进拓扑是同一种一致性思路。

## 性能

我们的基准测试系统 [arewefastyet](https://github.com/vitessio/arewefastyet) 对新版本的 Vitess 做了基准测试。v14.0.0 与 v13.0.0 的对比可在 [Vitess Benchmark 页面](https://benchmark.vitess.io/macrobench?ltag=13.0.0&rtag=14.0.0)查看。可以看到约 10% 的性能提升。这一提升主要来自移除了内部的 SAVEPOINT 查询执行。

请下载 [Vitess 14](https://github.com/vitessio/vitess/releases/tag/v14.0.0) 试用！问题可以通过 [GitHub](https://github.com/vitessio/vitess/issues) 反馈。

---

## 总结

- **这次升级最需要注意的不是新特性，而是弃用时间表。** 旧命令行语法会在下一个版本（15）失效，`vtctlclient` 与旧 `vtctld` 接口也是 15 开始弃用。如果你的运维脚本大量调用这些命令，14 就是唯一的迁移窗口。
- **VTAdmin 有硬依赖。** 它不是独立进程，需要 `vtctld` 启用 `grpc-vtctld` 才能向集群发 RPC；只装 VTAdmin 不打开该服务，界面上什么集群都连不上。
- **Online DDL 的 GA 范围要读清。** 转 GA 的是 Vitess 原生与 `gh-ost` 两种方式，`pt-osc` 依然实验性——如果你现有流程依赖 `pt-osc`，升级后不要假设它的行为得到了同等保障。
- **Gen4 可以回退，但别拖。** 官方明确给出了切回 V3 的说明，这说明默认切换是有风险的；建议升级后先用真实业务查询做一轮回归，尤其是跨分片聚合和带子查询的语句，再决定是否长期停留在 V3。
- **VTOrc 的联邦与 durability 改进降低了运维门槛，但它仍是实验特性。** 多实例可共存、配置移到 topology server 都是稳定性改善，但实验状态的组件不建议在关键切换路径上无人值守。
- 一句话：Vitess 14 是一个「迁移版本」——功能上 Gen4 与 Online DDL 转正让能力更强，但真正会咬人的是那些已经进入倒计时的接口。

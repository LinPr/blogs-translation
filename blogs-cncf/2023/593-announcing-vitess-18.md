# Vitess 18 发布：同分片外键、查询规划器重写与不再依赖 binlog server 的 PITR

> 原文标题：Announcing Vitess 18
> 原文链接：https://www.cncf.io/blog/2023/11/07/announcing-vitess-18/
> 发布日期：2023-11-07
> 原文作者：Vitess maintainer team

---

## 核心要点

- Vitess 18 正式 GA，主线是三件事：可用性、性能、MySQL 兼容性。
- 外键第一次由 Vitess 自己管理——支持**同一分片内**的外键，也支持从已有 MySQL 库带外键导入数据；跨分片外键留到后续版本。
- 查询规划器被大幅重写，对复杂聚合、嵌套子查询和派生表（derived table）的支持明显变好，分片库上的复杂查询因此更快。
- CLI 迁移到 [cobra](https://github.com/spf13/cobra)：自动生成已发布版本与开发版本的参考文档，并支持 shell 补全；所有客户端命令完成到 `vtctldclient` 的迁移，`vtctl`/`vtctlclient` 已完全废弃并计划在 Vitess 19 移除。
- PITR 新增「不依赖外部 binlog server、直接恢复到指定时间戳」的能力（恢复到已知 GTID 位置从 Vitess 17 起就已支持），旧的 binlog server 方案被弃用。
- Tablet throttler 与其他 tablet 之间改用 gRPC 通信，http 仅作为版本升级期间的兜底，并将在下一版本移除；基准测试站 [Arewefastyet](https://benchmark.vitess.io) 也换了新界面。

## 导读

这是一份 Vitess 18 的发布说明，按「MySQL 兼容性 → 易用性 → 复制与 DDL → 恢复 → 限流」的顺序交代了本轮改动。最值得关注的是外键的支持边界：同分片可以，跨分片还不行——这个边界直接决定了哪些遗留 schema 能迁移、哪些必须改造。其次是 PITR 去掉了 binlog server 这个外部依赖，把恢复收敛成一次「恢复到时间戳」的调用。要判断能否升级，重点看 `vtctl` 是否还在你的自动化脚本里。

---

[Vitess 18](https://vitess.io/docs/18.0/) 现已正式 GA，带来了若干旨在改善易用性、性能与 MySQL 兼容性的新增强。

## MySQL 兼容性改进

### 外键

过去，外键必须在 Vitess 之外管理。这是采用 Vitess 的一大阻碍。现在我们可以支持 Vitess 管理的、位于**同一分片内**的外键，其中也包括从已有带外键的 MySQL 数据库向 Vitess 导入数据的能力。我们计划在后续版本中把外键支持扩展到跨分片关系。

> 💡 **译注**：为什么跨分片外键这么难？外键约束要求「父行存在」这件事在写入子行的瞬间就被校验，而且在父行被删除/更新时要能级联。单分片内这只是一个 MySQL 内部的约束，Vitess 只要不拆散父子表就免费得到；跨分片时，校验变成一次跨网络、跨事务的检查，而父行的删除可能发生在另一台 MySQL 上、另一个事务里——分布式外键要么退化成两阶段提交，要么牺牲并发。这就是 Vitess 先做同分片、把跨分片留给后续版本的原因。

### 通用兼容性

Vitess 查询规划器得到了显著增强，为更高级的查询能力铺平了道路。重写后的版本更健壮、更灵活，使 Vitess 能够更好地支持复杂聚合、精巧的子查询和派生表。分片数据库上的复杂查询会因为这些改动而表现更好。

## 易用性增强

### Cobra

Vitess CLI 已迁移到 [cobra](https://github.com/spf13/cobra)。

除了统一并现代化 CLI 基础设施之外，这一改动还带来两个主要好处。

我们现在会为 Vitess 的已发布版本和开发版本自动生成参考文档。

这意味着开发者花在机械性文档改动上的时间更少，可以把更多时间投入到特性、缺陷修复以及更有深度的文档上；而终端用户拿到的参考文档则更可靠地保持最新。

此外，Vitess 命令现在支持 shell 补全：

[](https://www.cncf.io/wp-content/uploads/2023/11/Vitess-18.mp4)

### Vtctldclient

我们已把所有客户端命令迁移到 `vtctldclient`。旧的 `vtctl`/`vtctlclient` 二进制现已完全废弃，我们计划在 Vitess 19 中移除它们。

这次迁移带来几点好处：

- 命令被清晰拆分，开发新特性时更容易做到不影响其他命令。
- 它提供了一个其他客户端（无论是 Vitess 的第三方客户端还是自研客户端）都能用来对接 Vitess 的 API。
- 它为将来的特性铺路。例如我们现在可以使用配置文件，并开始构建对动态配置的支持。

## VReplication 与 Online DDL

我们现在有能力导入带外键关系的数据，并以正确维护这些关系的方式完成导入。

此外，我们现在支持从外部数据库做近零停机（near-zero downtime）的数据迁移。此前存在一段可感知的切换时长，在此期间查询会报错。

Online DDL 现在能给出更准确的进度估计。

## 时间点恢复（PITR）

Vitess 支持时间点恢复已有多年，但该功能依赖运行一个 binlog server，因而没有被广泛使用。本次发布中，我们新增了不依赖外部 binlog server、直接恢复到指定时间戳的能力。不带 binlog server 恢复到已知 GTID 位置的能力从 Vitess 17 起就已支持。

依赖 binlog server 的旧功能现已弃用，并将在后续版本中移除。

{{< figure src="/images/posts/cncf/593-announcing-vitess-18/01-pitr-compare.svg"
    caption="PITR 的两条路径：旧方案需要额外维护一个持续拉取 binlog 的 server 作为恢复时的日志源，新方案让恢复操作直接从 Vitess 侧按时间戳或已知 GTID 推进，少了一个必须独立部署、独立监控的组件。" >}}

## Tablet Throttler

throttler 现在改用 gRPC 与其他 tablet 通信，而不再使用 http，仅在版本升级期间以 http 作为兜底。使用 http 曾是一处安全隐患，它将在下一个版本中被移除。

## Arewefastyet

[**Arewefastyet**](https://benchmark.vitess.io)——我们的基准测试系统——现在有了新外观，目标是提升网站的可靠性与易用性。我们还对基准测试系统做了若干缺陷修复与增强。

## 试用

我们对 v18 取得的巨大进展非常满意，也希望你会同样满意。我们鼓励所有现有 Vitess 用户以及所有考虑采用它的人都试用这个新[版本](https://github.com/vitessio/vitess/releases/tag/v15.0.0)（原文此处链接指向 v15.0.0 的 release 页面）。我们也期待你的反馈，可以通过 [Vitess GitHub issues](https://github.com/vitessio/vitess/issues/new/choose) 或 [Vitess Slack](https://vitess.slack.com/) 提供。

---

## 总结

- **外键支持有明确边界**：同分片可用、可从 MySQL 导入，跨分片要等后续版本。迁移带外键的遗留 schema 时，先确认父子表能否落在同一分片。
- **`vtctl`/`vtctlclient` 已进入倒计时**：Vitess 19 会移除，任何仍调用这两个二进制的自动化脚本都应在这次升级里改到 `vtctldclient`。
- **PITR 少了一个外部组件**：不再必须部署 binlog server 才能恢复到时间戳，运维面收窄；旧的 binlog server 方案已弃用，需规划退场。
- **查询规划器重写是性能红利也是行为变更源**：复杂聚合、子查询、派生表会变快，但执行计划变化可能暴露出依赖旧计划的查询，升级前建议跑一遍典型负载。
- **安全面的一处收紧**：throttler 改 gRPC、http 仅作升级兜底，下一个版本彻底移除——混合版本滚动升级期间要留意这段兼容窗口。

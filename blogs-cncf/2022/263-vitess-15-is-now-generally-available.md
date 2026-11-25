# Vitess 15 正式发布

> 原文标题：Vitess 15 is now generally available
> 原文链接：https://www.cncf.io/blog/2022/10/26/vitess-15-is-now-generally-available/
> 发布日期：2022-10-26

---

## 核心要点

- VTOrc 正式 GA：这个 Vitess 原生的集群监控与恢复组件会自动修复故障，使 Vitess 对 MySQL 服务器故障具备完全自愈能力，并取代了此前依赖的第三方 Orchestrator 集成。
- VTAdmin 正式 GA：从「每集群一个 UI」升级为单一控制面管理多个 Vitess 集群（例如开发与生产），UI 技术栈也一并现代化。
- VEP-4（The Flag Situation）推进完成代码重组，让 Vitess 各二进制与其 flag 在 help 文本中清晰对应，为后续接入 viper、统一 flag 语法与运行时配置重载打基础。
- VDiff v2 功能完备：通过分发工作负载基本消除内存问题，并支持断点续跑，失败后无需从头再来，预计下个版本 GA。
- MySQL 兼容性与性能继续改进，为子查询和派生表生成更高效的查询计划，benchmark 基础设施 arewefastyet 也做了易用性改造。

## 导读

Vitess 15 是一次以「可运维性」为主题的版本更新：两个 GA 组件 VTOrc 与 VTAdmin 分别解决自愈和统一管理，VDiff v2 解决数据迁移校验的成本问题，VEP-4 则在清理历史包袱。对已经在跑 Vitess 的团队，最直接的动作是把 Orchestrator 替换为 VTOrc，并开始用 VTAdmin 收敛多集群视图。文章本身比较短，是一份清晰的版本变更说明。

---

Vitess 15 现已正式发布（Generally Available），带来了多项新增强，目标是让 Vitess 更易用、更有韧性、更易扩展！

VTOrc 是一个 Vitess 原生的集群监控与恢复组件，现已 GA。VTOrc 会监控并修复 Vitess 集群，从而消除寻呼（paging）与人工介入，实现恢复自动化。这让 Vitess 对 MySQL 服务器故障具备了完全的自愈能力与韧性。它也使得用户过去长期依赖的、与 [Orchestrator](https://github.com/openark/orchestrator) 的第三方集成成为过时方案。部署 VTOrc 的用户可以同时降低运行 Vitess 的运维负担和遭遇的停机时长。

VTAdmin 是 Vitess 下一代集群管理 API 与 UI，同样现已 GA。与此前只能按单集群使用的 UI 不同，VTAdmin 提供单一控制面来管理多个 Vitess 集群（例如开发环境与生产环境）。这让用户监控和管理 Vitess 部署变得容易得多，也显著减少了他们在这上面花的时间。VTAdmin 构建在现代 UI 技术栈之上，这让我们在添加新特性与功能时能够维护一个内容丰富得多的 Web UI。

**旧 UI：**

**新 UI：**

除了这几条主要工作线，我们在 [VEP-4，也就是 The Flag Situation](https://github.com/vitessio/enhancements/blob/main/veps/vep-4.md) 上也取得了巨大进展：重组代码，使 Vitess 各二进制及其 flag 在 help 文本中清晰对齐。这是可用性上的直接收益，也让我们处于有利位置，可以继续推进 [viper](https://github.com/spf13/viper) 的实现，从而支撑更多改进，包括 flag 语法的标准化与运行时配置重载。我们同时也在 flag 使用方式上与业界标准对齐，确保从其他平台迁移过来或与之集成的用户获得一致的体验。

下图示意 VTOrc 与 VTAdmin 在 Vitess 部署中的位置与职责边界：

```
                    ┌───────────────────────────────┐
                    │  VTAdmin（单一控制面）         │
                    │  管理 dev / prod 多个集群      │
                    └───────────┬───────────────────┘
                                │ 读取拓扑与状态
        ┌───────────────────────┼───────────────────────┐
        ▼                       ▼                       ▼
  ┌───────────┐          ┌───────────┐          ┌───────────┐
  │ 集群 dev  │          │ 集群 prod │          │ 集群 ...  │
  └─────┬─────┘          └─────┬─────┘          └─────┬─────┘
        │                      │                      │
        ▼                      ▼                      ▼
  ┌─────────────────────────────────────────────────────────┐
  │  VTOrc：监控 vtctld / tablet / MySQL，自动修复故障      │
  │  → 取代此前的 Orchestrator 第三方集成                   │
  └─────────────────────────────────────────────────────────┘
```

我们也很高兴地宣布，用于校验数据迁移是否成功执行的 VDiff v2 现已功能完备。此前版本对时间和内存的消耗都很大，而且一旦失败就要求用户从头开始；VDiff v2 将工作分发出去，从而基本消除了内存问题，并且支持断点续跑，因此中断后用户可以从上次停止的地方继续。错误报告的改进也有助于确保用户清楚在恢复之前需要修复什么。VDiff v2 大幅提升了可用性，我们预计它会在下个版本 GA。

> 💡 **译注**：为什么 VDiff 这类「校验工具」的内存问题如此关键？因为 Vitess 的分片迁移（resharding）往往发生在生产库上，校验过程要和线上流量抢资源。旧版 VDiff 需要在内存里维护全量比对状态，库一大就 OOM，一旦中断还得推倒重来——这意味着窗口期不可控。改成可分发 + 可续跑之后，校验才能被安排进有限的维护窗口。

我们继续在 MySQL 兼容性与性能方面做改进。例如，我们现在能为子查询和派生表生成更高效的查询计划。我们还改进了 benchmark 基础设施，也就是 [arewefastyet](https://benchmark.vitess.io)，让添加新 benchmark 更容易。

我们对 v15 取得的巨大进展非常满意，也希望你同样满意。我们鼓励所有 Vitess 现有用户以及一直在考虑它的所有人试用这个新[版本](https://github.com/vitessio/vitess/releases/tag/v15.0.0)！我们也期待你的反馈，可以通过 [GitHub](https://github.com/vitessio/vitess/issues/new/choose) 或 [Slack](https://vitess.slack.com/) 提供。

---

## 总结

- **自愈能力内建化**：VTOrc GA 的意义不只是「多了一个组件」，而是 Vitess 不再需要外挂 Orchestrator 就能处理 MySQL 故障——少一个第三方依赖，就少一处版本兼容与运维边界。
- **管理面从单集群走向多集群**：VTAdmin 把 dev/prod 收敛到同一控制面，这是 Vitess 从「能用」走向「好管」的关键一步，也是大规模部署的实际需求。
- **迁移校验变得可安排**：VDiff v2 的内存友好与可续跑，让 resharding 的校验步骤可以放进有限的维护窗口，而不是赌它一次跑完。
- **技术债清理**：VEP-4 的代码重组本身不产生新功能，但它为 viper、flag 语法统一、运行时配置重载铺路，属于典型的「先还债再加功能」。
- **升级前确认**：如果当前依赖 Orchestrator 做故障恢复，升级到 15 时应评估切换到 VTOrc；VDiff v2 虽已功能完备，但要等下一个版本才 GA。
- 一句话：Vitess 15 把前几个版本分散的能力收敛成了「自愈 + 统一管理 + 可验证迁移」这套可运维底座。

# Grafana Cloud Synthetic Monitoring 中的自定义标签：为一致性与易用性带来的新更新

> 原文标题：Custom labels in Grafana Cloud Synthetic Monitoring: New updates for consistency and ease-of-use
> 原文链接：https://grafana.com/blog/synthetic-monitoring-labels-update/
> 发布日期：2026-09-10

---


## 核心要点

- 虽然每个阶段的节奏由你掌控，但我们强烈建议你在 2027 年 3 月 1 日之前完成迁移
- 任何未在 2027 年 3 月 1 日前迁移的栈将由 Grafana Labs 自动迁移
- 1. Prefixed（带前缀）：你的 Synthetic Monitoring 标签只存在于 sm_check_info 上，并带 label_ 前缀
- 2. Dual-write（双写）：带前缀与不带前缀的、按指标附着的标签同时被写入
- 3. Un-prefixed（无前缀）：你退役带前缀的标签；只剩直接的、无前缀的标签

## 导读

标签是一种强大的方式，用来组织遥测并在整个 Grafana Cloud 中定义策略，有助于简化告警、归因、访问控制等等。但传统上，[Synthetic Monitoring](https://grafana.com/docs/grafana-cloud/observe-and-act/testing/synthetic-monitoring/?pg=synthetic-monitoring-labels-update&plcmt=in-text) 中的自定义标签行为略有不同：它们只存在于单个 `sm_check_info` metric 上，而且 Grafana Cloud 会给每个标签加上 `label_` 前缀。（全文分 3 个小节展开。）

---

为了让 Synthetic Monitoring 中的自定义标签与 Grafana Cloud 其余部分一致工作——无需额外 join、命名约定或变通方案——我们正在推出一项更新：让你的自定义标签直接附着到每个 check metric（而不只是 `sm_check_info`），并移除 `label_` 前缀。从今天起，标签会完全按你书写的形式出现，使 Synthetic Monitoring 数据更易浏览，也更容易与 Grafana Cloud 中基于标签的策略配合使用。

如果你目前在 Synthetic Monitoring 中使用自定义标签，请继续阅读，了解如何迁移到新标签。我们请用户在 **2027 年 3 月 1 日** 之前完成迁移，以确保你引用了 Synthetic Monitoring 指标的自定义 dashboard、SLO、告警与查询不会失效，并能继续按预期工作。

如果你不在 Synthetic Monitoring 中使用自定义标签，则无需为这次更新做任何准备。

## Synthetic Monitoring 中自定义标签的工作方式

直到现在，如果你想在 Synthetic Monitoring 内过滤 dashboard、限定告警范围，或按团队/服务做成本归因，你必须把 `sm_check_info` 和你真正想查询的 check metric 做 join。你还得记住，在这个语境里 `team` 实际上是 `label_team`。

这种方式确实确保了你的自定义标签永远不会与系统定义的标签冲突。但随着使用规模扩大——几十个团队在服务、环境与区域上运行数百个 check——它开始撑不住了。

团队依赖一致的 schema 来驱动基于标签的工作流，而这次更新让 Synthetic Monitoring 进一步融入你已有的策略体系。

有了这次更新，Synthetic Monitoring 中的标签现在与 Grafana Cloud 其余部分的标签一致工作。你的自定义标签现在会直接附着到每个 check metric 与日志上，而不只是 `sm_check_info`，并且 `label_` 前缀正在被移除。标签会完全按你定义的样子出现，消除了过去为了过滤 dashboard 或限定告警范围而必须把元数据 join 到指标上的"join 税"。

例如，这消除了专门为 Synthetic Monitoring 维护额外 PromQL 表达式或独立通知树（notification tree）的摩擦。现在，一条告警规则就能根据指标自身的标签把通知路由到正确的团队，而 [Cost Management and Billing 应用](https://grafana.com/docs/grafana-cloud/platform/cost-management-and-billing/?pg=synthetic-monitoring-labels-update&plcmt=in-text)可以[按你自己的维度归因使用量](https://grafana.com/blog/cost-attribution-in-grafana-cloud-manage-spend-across-observability-and-testing-workflows/?pg=synthetic-monitoring-labels-update&plcmt=in-text)，比如 `team`、`environment` 或 `service`，无需任何额外步骤。

对于首次采用 Synthetic Monitoring 的团队，这也意味着没有另一套标签约定需要学习或绕开；自定义标签在 Synthetic Monitoring 中的行为与 Grafana Cloud 其它方案中完全相同。这让从第一天起就能用单一、一致的标签 schema 跨越所有信号类型来构建全栈可观测性工作流，而不必为 synthetics 数据管理例外。

## 迁移流程：你需要做什么

用户从带前缀的标签状态迁移到"自定义标签直接出现在 check metric 上"的终态，有一个三阶段流程。虽然每个阶段的节奏由你掌控，但**我们强烈建议你在 2027 年 3 月 1 日之前完成迁移**。此后对旧前缀行为的支持将被下线。

任何未在 2027 年 3 月 1 日前迁移的栈将由 Grafana Labs 自动迁移。但我们强烈建议你按自己的时间线在完全掌控流程的情况下迁移，以确保引用了 Synthetic Monitoring 指标的自定义 dashboard、SLO、告警与查询不会失效，并继续按预期工作。

下面细看迁移的每个阶段：

1. **Prefixed（带前缀）**：你的 Synthetic Monitoring 标签只存在于 `sm_check_info` 上，并带 `label_` 前缀。
2. **Dual-write（双写）**：带前缀与不带前缀的、按指标附着的标签同时被写入。你现有的 dashboard、告警与成本报告继续在旧名称上工作，同时你把引用迁移到新名称。
3. **Un-prefixed（无前缀）**：你退役带前缀的标签；只剩直接的、无前缀的标签。

迁移窗口现在开放。要开始迁移，请对照 Synthetic Monitoring 的[保留标签清单](https://grafana.com/docs/grafana-cloud/observe-and-act/testing/synthetic-monitoring/system-labels/?pg=synthetic-monitoring-labels-update&plcmt=in-text#reserved-system-labels)检查你所有的自定义标签——若有任何标签与保留值冲突，系统会拒绝你的迁移。然后遵循我们[迁移指南](https://grafana.com/docs/grafana-cloud/observe-and-act/testing/synthetic-monitoring/migrate-labels?pg=synthetic-monitoring-labels-update&plcmt=in-text)中的步骤。**注意**：执行迁移步骤需要 admin 权限。

这次迁移不会增加基数或成本。在双写期间带前缀与不带前缀的 series 并存的那段时间，会被第 95 百分位计费吸收，不会作为额外活跃 series 计费。也不会丢失历史数据——你已经采集的一切在迁移过程中与之后，都会按原标签名在你的保留窗口内保持可查询。

## 如何进一步了解

请阅读 [Synthetic Monitoring 标签迁移指南](https://grafana.com/docs/grafana-cloud/observe-and-act/testing/synthetic-monitoring/migrate-labels?pg=synthetic-monitoring-labels-update&plcmt=in-text)以获取完整保留标签清单与双写检查清单，然后尽快开始双写。如需进一步指导，请联系 Grafana Labs 支持团队。

关于标签在 Synthetic Monitoring 中如何工作的通用背景，请看我们的 [Synthetic Monitoring 文档](https://grafana.com/docs/grafana-cloud/observe-and-act/testing/synthetic-monitoring/analyze-results/custom-labels/?pg=synthetic-monitoring-labels-update&plcmt=in-text)。

下图示意三阶段迁移中标签的实际存在形态变化：

```
   阶段 1：Prefixed（现状）
   ┌──────────────────────────────────────────────────────────────┐
   │ sm_check_info{label_team="payments", label_env="prod"}       │
   │ probe_success{...}          ← 无自定义标签                   │
   │ probe_duration_seconds{...} ← 无自定义标签                   │
   │                                                              │
   │ 查询须 join：                                                │
   │   probe_success * on(instance, job) group_left(label_team)   │
   │     sm_check_info                                            │
   └──────────────────────────────────────────────────────────────┘
                              │ 迁移开始
                              ▼
   阶段 2：Dual-write（并存，旧新同时写）
   ┌──────────────────────────────────────────────────────────────┐
   │ sm_check_info{label_team="payments", team="payments"}        │
   │ probe_success{team="payments", env="prod"}    ← 新：直接附着 │
   │ probe_duration_seconds{team="payments", env="prod"}          │
   │                                                              │
   │ 旧 dashboard/告警仍读 label_team → 不中断                    │
   │ 新引用改用 team → 逐步切换                                   │
   └──────────────────────────────────────────────────────────────┘
                              │ 引用全部切换完成
                              ▼
   阶段 3：Un-prefixed（终态）
   ┌──────────────────────────────────────────────────────────────┐
   │ probe_success{team="payments", env="prod"}                   │
   │ probe_duration_seconds{team="payments", env="prod"}          │
   │                                                              │
   │ 无 join、无前缀改写；统一告警路由 / 成本归因 / 访问控制      │
   └──────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这是一篇典型的"破坏性变更 + 迁移指南"，技术点不多但踩坑点很多，值得逐条记下。① **要理解为什么原来要加 `label_` 前缀**：Prometheus 的 label 命名空间是平的，用户自定义的 `team` 很可能与系统内置的 `job`、`instance` 或未来新增的系统标签冲突。加前缀是最省事的隔离手段，但代价是"用户在 UI 里写 `team`、在 PromQL 里必须写 `label_team`"这种认知分裂。这次更新的实质是：**用保留标签清单 + 冲突拒绝机制**替代前缀隔离，把隔离从"命名约定"变成"注册校验"。所以文中特别强调"迁移会因与保留值冲突而被拒绝"——这正是新机制的守门人。② **`sm_check_info` 这个设计本身是 Prometheus 生态里的经典模式**（info metric / metadata join），用于避免把静态元数据复制到每个指标上（那会造成基数爆炸）。这次的改动等于把一部分静态元数据下沉到了每个 check metric——这在基数上通常是可接受的，因为 check 数量有限（数百到数千），而不是按请求增长。③ **双写阶段的计费说明很关键**：文中说"95th-percentile billing 会吸收双写期间多出的 series，不额外计费"。这解决了迁移最大的心理障碍——用户最怕"迁移过程本身让账单翻倍"。但要注意"95 百分位"这个措辞意味着它是统计意义上的吸收，而不是绝对承诺。④ **时间线**：2027 年 3 月 1 日是硬截止，之后未迁移的栈会被**自动迁移**。自动迁移的风险在于你无法控制时机，而引用旧 `label_team` 的 dashboard 会在那一刻静默失效。所以文中反复强调"自主迁移优于被动迁移"，这不是客套话，而是实质建议。⑤ 操作上最容易漏的一点：**迁移需要 admin 权限**。很多团队在开始迁移时才发现自己没有 stack admin，白白浪费窗口期。

---

## 总结

**关键结论**

- 虽然每个阶段的节奏由你掌控，但我们强烈建议你在 2027 年 3 月 1 日之前完成迁移
- 任何未在 2027 年 3 月 1 日前迁移的栈将由 Grafana Labs 自动迁移
- 1. Prefixed（带前缀）：你的 Synthetic Monitoring 标签只存在于 sm_check_info 上，并带 label_ 前缀

**行文脉络**

- Synthetic Monitoring 中自定义标签的工作方式
- 迁移流程：你需要做什么
- 如何进一步了解

*（本段由正文结构与核心要点自动整理。）*

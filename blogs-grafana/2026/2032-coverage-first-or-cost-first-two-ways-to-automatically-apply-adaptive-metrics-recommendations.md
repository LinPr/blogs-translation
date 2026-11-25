# 覆盖优先还是成本优先：自动应用 Adaptive Metrics 建议的两种方式

> 原文标题：Coverage-first or cost-first: two ways to automatically apply Adaptive Metrics' recommendations
> 原文链接：https://grafana.com/blog/coverage-first-or-cost-first-two-ways-to-automatically-apply-adaptive-metrics-recommendations/
> 发布日期：2026-10-15

---


## 核心要点

- 前往你的 Adaptive Metrics 配置、选一个 segment、打开它，就能在你下一个建议周期看到所选模式被应用
- 最终效果是你的 series 数量保持平稳或下降
- 它永远不会升到高于你开始这一轮时的位置，这正是成本优先模式所围绕构建的保证
- Adaptive Metrics 最初的自动应用行为——覆盖优先——最大化你实际查询内容的覆盖率
- 它仍然存在，而且对你的一部分数据仍然是更好的选择

## 导读

最终效果是你的 series 数量保持平稳或下降。它永远不会升到高于你开始这一轮时的位置，这正是成本优先模式所围绕构建的保证。（全文分 2 个小节展开。）

---

## 成本优先 vs. 覆盖优先：何时用哪一种

Adaptive Metrics 最初的自动应用行为——覆盖优先——最大化你实际查询内容的覆盖率。它仍然存在，而且对你的一部分数据仍然是更好的选择。如果一个数据集是业务关键的，并且你的团队确切知道自己查询什么、为什么查，那么你希望真实查询与它背后的原始数据之间什么都没有。这也是我们 Grafana Labs 内部对自己关键遥测使用的模式。

成本优先模式则更适合成本比"保证完整覆盖"更重要的地方。例如，它很适合一个 PromptQL 查询，它问的内容超出了写它的人所意识到的范围；或者一个 agent 代表你发出查询，而对下游的成本影响完全没有可见性。随着经验较少的用户获得对更大数据集的访问权、却并不了解自己查询的潜在影响，这种情况越来越常见。在这些情况下，你宁愿让 Adaptive Metrics 守住成本底线、之后再审查并恢复特定数据，也不愿每次有东西被无意查询时就自动反聚合。

你也不必为所有数据只选一种模式。Adaptive Metrics 的 [segment](https://grafana.com/docs/grafana-cloud/observe-and-act/adaptive-telemetry/adaptive-metrics/additional-configuration/adaptive-metrics-rule-segmentation/?pg=coverage-first-or-cost-first-two-ways-to-automatically-apply-adaptive-metrics-recommendations&plcmt=in-text) 功能让你按自己选定的维度（例如按团队、环境或集群）切分遥测，并在每个 segment 上独立设置不同的模式。在专家拥有的 segment 上保留覆盖优先，在成本可预测性更重要的 segment 上开启成本优先模式。这是同一套底层系统；你只是在告诉它你想要哪种保证、以及在哪里要。

## 在 Adaptive Metrics 中试用自动应用

如果你已经在 Grafana Cloud 中使用 Adaptive Metrics，两种版本的自动应用今天都可用，无需额外设置。前往你的 Adaptive Metrics 配置、选一个 segment、打开它，就能在你下一个建议周期看到所选模式被应用。

关于完整机制与配置选项，请看自动应用的[文档](https://grafana.com/docs/grafana-cloud/observe-and-act/adaptive-telemetry/adaptive-metrics/additional-configuration/auto-apply/?pg=coverage-first-or-cost-first-two-ways-to-automatically-apply-adaptive-metrics-recommendations&plcmt=in-text)。值得先为任何你承受不起丢失的东西创建 [exemption](https://grafana.com/docs/grafana-cloud/observe-and-act/adaptive-telemetry/adaptive-metrics/create-exemptions/?pg=coverage-first-or-cost-first-two-ways-to-automatically-apply-adaptive-metrics-recommendations&plcmt=in-text)，而你需要 Admin [角色](https://grafana.com/docs/grafana-cloud/observe-and-act/adaptive-telemetry/adaptive-metrics/additional-configuration/adaptive-metrics-rbac/?pg=coverage-first-or-cost-first-two-ways-to-automatically-apply-adaptive-metrics-recommendations&plcmt=in-text)才能做这项变更。

你也可以查看 Adaptive Telemetry 的[节省额](https://grafana.com/whats-new/2026-08-13-see-your-adaptive-telemetry-cost-savings/?pg=coverage-first-or-cost-first-two-ways-to-automatically-apply-adaptive-metrics-recommendations&plcmt=in-text)，看它对 Grafana Cloud 账单的影响。

刚接触自动应用？在我们的文档里走一遍完整的学习旅程：[在 Grafana Adaptive Metrics 中启用自动应用](https://grafana.com/docs/learning-hub/adaptive-metrics-auto-apply/?pg=coverage-first-or-cost-first-two-ways-to-automatically-apply-adaptive-metrics-recommendations&plcmt=in-text)。

下图对比两种模式在"有新查询出现"时的不同反应：

```
   ┌──────────────────────────────────────────────────────────────┐
   │ 某一轮建议周期：系统发现某条 series 目前没人查询             │
   └───────────────────────────┬──────────────────────────────────┘
                               │
        ┌──────────────────────┴───────────────────────┐
        ▼                                              ▼
  ┌────────────────────────────┐            ┌────────────────────────────┐
  │ 覆盖优先（coverage-first） │            │ 成本优先（cost-first）     │
  │ ——Adaptive Metrics 原行为 │            │ ——保证 series 数不上升     │
  ├────────────────────────────┤            ├────────────────────────────┤
  │ 目标：最大化"实际被查询   │            │ 目标：成本可预测           │
  │ 内容"的覆盖率              │            │                            │
  │                            │            │ 未被查询的 series 保持     │
  │ 有人查询 → 立即反聚合，    │            │ 聚合状态，不自动还原       │
  │ 真实查询直达原始数据       │            │                            │
  │                            │            │ 需要时再"审查并恢复"       │
  │ 适用：业务关键、团队清楚   │            │ 适用：PromptQL 查询范围    │
  │ 自己查什么、为何查         │            │ 超预期、agent 代发查询、   │
  │ （Grafana Labs 内部用于    │            │ 经验较少用户访问大数据集   │
  │  自家关键遥测）            │            │                            │
  │                            │            │ 净效果：series 数持平或    │
  │                            │            │ 下降，永不高于周期起点     │
  └────────────────────────────┘            └────────────────────────────┘
                               │
                               ▼
   ┌──────────────────────────────────────────────────────────────┐
   │ segments：按团队 / 环境 / 集群切分，每段独立设置模式         │
   │   专家拥有的段 → 覆盖优先                                    │
   │   成本可预测更重要的段 → 成本优先                            │
   │   （同一套底层系统，只是告诉它"要哪种保证、在哪里要"）       │
   └──────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这篇的核心是一个**产品设计上的取舍问题**，而它的解法值得细看。背景知识：Adaptive Metrics 会把不活跃的 high-cardinality label 聚合掉以节省 series 数量（进而降低 Grafana Cloud 的 metrics 计费）。但这里有个长期存在的矛盾——**一旦某条被聚合掉的 series 突然被查询，数据就不是原始粒度了**。原来自动应用（覆盖优先）的策略是：检测到查询就自动反聚合，保证查询总能拿到原始数据。这个策略听起来完美，但它有一个隐性的坏处：**如果有人（或某个 agent）发出一个范围极广的查询，就会触发大规模反聚合，成本瞬间飙升，而且用户往往根本没意识到自己干了什么**。① 所以**成本优先模式**的核心价值就是那句"**It never rises above where you started the cycle**"——这是一个**单调不增的硬保证**。注意这个保证的措辞很精准：它承诺的不是"省钱"，而是"不会因为自动化而变贵"，这是一个可验证、可预期的边界，对成本敏感的团队来说，这种确定性比"平均省了多少"有用得多。② 文中提到的两个触发场景很真实：**PromptQL 查询写超了范围**、**agent 代你发查询但看不到下游成本**。这两者反映了同一个趋势——当查询的发起者不再是"清楚知道自己要什么的专家"时，覆盖优先的假设就崩了。这也是 AI 时代可观测性平台面临的普遍问题：**调用方与成本承担方分离了**。注意文中用词："the person writing it realized"、"with no visibility into the cost impact downstream"——都是"认知与影响脱节"的不同表现。③ **segments 是这个设计的点睛之笔**。它承认了"没有一种模式对所有数据都对"，但没有强迫你二选一，而是把决策下沉到数据分区层面。这实际上是**让组织结构和模式选择对齐**：专家团队的数据用专家模式（覆盖优先），自动化/探索性场景的数据用护栏模式（成本优先）。这个思路和前面 2027 篇（文件夹承载权限边界）、2024 篇（策略承载权限边界）一脉相承。④ 实操提醒里有两个坑：一是**先建 exemption**——这是"你承受不起丢失"的数据的保险丝，否则自动应用可能会把你最需要的数据聚合掉；二是**需要 Admin 角色**，不是普通编辑权限就能改。⑤ 值得注意的一点氛围：文章明确说 Grafana Labs 内部对自己关键遥测用的是**覆盖优先**，这个坦诚的细节说明覆盖优先并没有被"新功能淘汰"，只是适用面被澄清了。

---

## 总结

**关键结论**

- 前往你的 Adaptive Metrics 配置、选一个 segment、打开它，就能在你下一个建议周期看到所选模式被应用
- 最终效果是你的 series 数量保持平稳或下降
- 它永远不会升到高于你开始这一轮时的位置，这正是成本优先模式所围绕构建的保证

**行文脉络**

- 成本优先 vs. 覆盖优先：何时用哪一种
- 在 Adaptive Metrics 中试用自动应用

*（本段由正文结构与核心要点自动整理。）*

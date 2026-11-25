# Operator 现已提供长期支持（LTS）版本

> 原文标题：Operator now has Long-Term Support (LTS) version
> 原文链接：https://victoriametrics.com/blog/operator-lts/
> 发布日期：2026-05-26

---


## 核心要点

- 并每 6 个月把其中一个版本标记为 LTS
- 相邻 LTS 版本之间有 6 个月重叠期，为升级到下一个 LTS 版本留出充足时间
- 最新 v0.68.x 发布说明见此处，LTS 专属 changelog 见此处
- v0.68 是当前的 LTS 版本，带来了许多稳定性改进与新特性，包括
- 标准发布通常提供最新特性与改进，但支持窗口可能较短

## 导读

**摘要**：本文介绍 VictoriaMetrics Kubernetes operator 的长期支持发布模型，为生产团队提供更可预测、更稳定的升级路径。文章解释新的 LTS 发布周期如何运作，包括每条 LTS 线提供一年支持、每六个月推出一个新的 LTS 版本，以及设置重叠期让团队有时间安全测试与迁移。我们还讨论了这对生产环境的 Kubernetes 监控为何重要、它如何降低 operator 升级带来的中断风险，以及 dry-run 模式如何帮助团队在应用到线上环境之前预览变更。（全文分 4 个小节展开。）

---

VictoriaMetrics Operator 一直以飞快的速度演进，为社区带来了大量改进、特性与修复。我们通常至少每两周发布一个版本。这种快速迭代对快速交付修复与改进是好事，但对管理关键生产环境的管理员来说可能颇具挑战。

频繁更新意味着 operator 中的变更有时会引起意料之外的 pod rollout、重启或配置修改。对大规模部署而言，管理这些频繁更新需要投入大量时间去测试。为解决这些顾虑，并为我们的企业与生产用户提供更可预测、更稳定的路径，我们希望为 VictoriaMetrics Operator 引入长期支持（Long-Term Support，LTS）版本。

## **当前 LTS 版本：v0.68.x**

v0.68 是当前的 LTS 版本，带来了许多稳定性改进与新特性，包括：

- 引入 `VMDistributed` 自定义资源（Custom Resource，CR），用于方便地部署与管理 VictoriaMetrics 分布式集群组件。
- 为 `vmcluster`、`vtcluster`、`vlcluster` 与 `vmauth` 提供 Vertical Pod Autoscaler（VPA）支持。
- 新增 `statefulRollingUpdateStrategyBehavior` 属性，用于以 stateful 模式管理 `VMAgent` 的更新策略。
- 改进日志：美化的 reconcile diff，只展示发生变化的 JSON 字段。

最新 v0.68.x 发布说明见[此处](https://github.com/VictoriaMetrics/operator/releases/tag/v0.68.4)，LTS 专属 changelog 见[此处](https://github.com/VictoriaMetrics/operator/blob/release-0.68/docs/CHANGELOG.md)。

LTS 发布不仅包含 bug 修复与安全补丁，也包含被认为稳定、适合生产使用的新特性与改进。dry-run 模式就是其中一例。

> 💡 **译注**：Kubernetes Operator 的本质是「把 CRD 里声明的期望状态，持续 reconcile 成集群里的实际状态」。这种自动收敛带来一个副作用：升级 operator 本身就可能改变它认为「期望状态」应该长什么样，从而在你不改任何 YAML 的情况下触发滚动重启或配置变更。LTS + dry-run 正是针对这一风险的组合——前者降低变更频率，后者让你先看到变更。

## **Dry run 模式**

有助于 operator 维护的特性之一，是能在不实际执行的情况下看到将要应用哪些变更。operator 中的变更有时可能是破坏性的或意料之外的，因此有一个「只打印 diff、不应用」的模式很重要。

有了新的 dry-run 模式，你可以通过 `--dry-run` 参数或 `DRY_RUN` 环境变量来运行 operator。在该模式下，operator 使用一个 fake client，只记录 API 调用而不真正对 Kubernetes API server 执行。这些调用还会先打印将要应用的 diff。这在 operator 升级期间尤其有用，可以确保升级不会带来任何意料之外的变更性操作。

下图示意 dry-run 模式与正常模式在 reconcile 路径上的差异：

```
                      正常模式                      dry-run 模式
                  ┌──────────────┐              ┌──────────────┐
  Custom Resource │   reconcile  │              │   reconcile  │
  ───────────────▶│     loop     │              │     loop     │
                  └──────┬───────┘              └──────┬───────┘
                         │                             │
                         ▼                             ▼
                  ┌──────────────┐              ┌──────────────┐
                  │ 计算目标对象 │              │ 计算目标对象 │
                  └──────┬───────┘              └──────┬───────┘
                         │                             │
                         ▼                             ▼
                  ┌──────────────┐              ┌──────────────┐
                  │ 真实 client  │              │ fake client  │
                  │ PATCH / APPLY│              │ 仅记录调用   │
                  └──────┬───────┘              └──────┬───────┘
                         │                             │
                         ▼                             ▼
                  ┌──────────────┐              ┌──────────────┐
                  │ 集群实际变更 │              │ 输出将要应用 │
                  │（可能重启）  │              │ 的 diff      │
                  └──────────────┘              └──────────────┘
                        ▲                             ▲
                        └────── 升级前先跑一次 ───────┘
                              确认无意外变更
```

## **我们的承诺**

我们承诺为每个 LTS 版本提供一年支持，并每 6 个月把其中一个版本标记为 LTS。

这让偏好稳定而非新特性的用户能长期停留在 LTS 版本上。相邻 LTS 版本之间有 6 个月重叠期，为升级到下一个 LTS 版本留出充足时间。

下图示意 LTS 发布节奏与重叠窗口：

```
  月份  0    6    12   18   24   30   36
        │    │    │    │    │    │    │
 LTS-A  ├────────────── 支持 1 年 ──────────────┤
        │         │
        │     ┌───┴── 重叠 6 个月（可从容测试/迁移）
 LTS-B  │     ├────────────── 支持 1 年 ──────────────┤
        │     │         │
        │     │     ┌───┴── 重叠 6 个月
 LTS-C  │     │     ├────────────── 支持 1 年 ──────────▶
        │     │     │
        ▼     ▼     ▼
     发版  发版  发版     ← 每 6 个月一个新 LTS
```

## 常见问题

### Kubernetes 中的 dry run 是什么？

Kubernetes 中的 dry run 让用户预览资源被创建、更新或更改时会发生什么，而不真正把该变更应用到集群。它很有用，因为团队可以校验 manifest、查看生成的变更、检查潜在问题，并降低破坏生产工作负载的风险。对于 operator 升级，dry-run 模式帮助团队在变更影响线上 Kubernetes 资源之前，先看清 operator 打算修改什么。

### 为什么 dry-run 模式对 Kubernetes Operator 升级很有用？

dry-run 模式对 Kubernetes Operator 升级很有用，因为 operator 会自动修改它管理的资源。如果没有预览，团队在应用升级之前可能并不知道哪些对象会变化。dry-run 模式通过先展示预期变更让这一过程更安全，帮助团队在变更到达生产之前发现高风险更新、意外变更或配置问题。

### 标准发布与 LTS 发布有什么区别？

标准发布通常提供最新特性与改进，但支持窗口可能较短。LTS 发布侧重稳定性与更长期的维护。对 Kubernetes 监控而言，这一区别很重要，因为生产团队往往更看重可预测的行为、兼容性与更安全的升级规划，而不是立刻采用每一个新特性。

### 团队应如何安全升级 Kubernetes Operator？

团队应通过以下方式安全升级 Kubernetes Operator：阅读发布说明、在非生产环境测试、在可用时使用 dry-run 模式、检查 operator 将要修改哪些资源，并把升级安排在受控的维护窗口内。对生产监控系统而言，使用 LTS 版本还能减少频繁升级的需要。

### VictoriaMetrics Kubernetes operator 的 LTS 周期如何运作？

VictoriaMetrics Kubernetes operator 的 LTS 模式为每条 LTS 发布线提供一年支持，并计划每六个月推出新的 LTS 版本。这在相邻 LTS 发布之间形成重叠期，让团队有时间测试、规划与迁移，而不必被迫立即升级。

---

## 总结

**关键结论**

- 并每 6 个月把其中一个版本标记为 LTS
- 相邻 LTS 版本之间有 6 个月重叠期，为升级到下一个 LTS 版本留出充足时间
- 最新 v0.68.x 发布说明见此处，LTS 专属 changelog 见此处

**行文脉络**

- **当前 LTS 版本：v0.68.x**
- **Dry run 模式**
- **我们的承诺**
- 常见问题

*（本段由正文结构与核心要点自动整理。）*

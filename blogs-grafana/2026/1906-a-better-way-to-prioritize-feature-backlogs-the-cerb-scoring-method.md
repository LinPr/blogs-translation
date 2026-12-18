# 更好的功能待办排序方式：CERB 评分法

> 原文标题：A better way to prioritize feature backlogs: the CERB scoring method
> 原文链接：https://grafana.com/blog/a-better-way-to-prioritize-feature-backlogs-the-cerb-scoring-method/
> 发布日期：2026-01-09

---


## 核心要点

- 2 = 不是我的菜，但如果是团队优先事项我会做
- 这里描述的标度是我们团队使用的"T 恤"尺码，但你可以用任何 1–5 的标度
- 缺少这个功能会导致我们丢单吗？
- 你必须在深厚的功能待办、业务与领导层需求、客户请求和运营中断之间取得平衡
- 有效的规划需要一种方法：既能为待办排优先级，又能设定现实的路线图目标，还能为决策提供依据

## 导读

在软件团队里，规划未来几周和几个月始终是个挑战。你必须在深厚的功能待办、业务与领导层需求、客户请求和运营中断之间取得平衡。有效的规划需要一种方法：既能为待办排优先级，又能设定现实的路线图目标，还能为决策提供依据。（全文分 2 个小节展开。）

---

有几种半客观地处理这个问题的方式，包括 [RICE](https://www.intercom.com/blog/rice-simple-prioritization-for-product-managers/)——我们团队以前用的就是它。RICE 方法用四个指标量化功能优先级：reach（触达）、impact（影响）、confidence（信心）和 effort（投入）。这些指标被代入下面的公式生成 RICE 分：`(reach * impact * confidence) / effort`。RICE 分更高的项目在团队待办中应当享有更高优先级。

我的团队构建 Grafana Cloud 的 [SLO](https://grafana.com/blog/slos-a-guide-to-setting-and-benefiting-from-service-level-objectives/?pg=a-better-way-to-prioritize-feature-backlogs-the-cerb-scoring-method&plcmt=in-text) 和 [Service Center](https://grafana.com/blog/improve-service-reliability-and-ops-culture-with-grafana-cloud-service-center/?pg=a-better-way-to-prioritize-feature-backlogs-the-cerb-scoring-method&plcmt=in-text) 产品。虽然 RICE 方法把排序过程量化了，但我们在使用中遇到了一些希望改进的问题。

这就是为什么我们创建了一个修订并简化过的评分方法，称为 CERB（customer impact、excitement、relative size、business impact）。CERB 帮助团队识别最有价值的工作，并用可量化的指标为排序决策提供依据。本文详述我们希望通过排序解决的问题，并说明 CERB 评分模型如何运作。

## 排序中的挑战

我们在 RICE 评分中发现的最明显问题，是它对我们团队不准确。在评估了几个季度的历史规划评分和路线图之后，很明显：RICE 分最高的项目在路线图上反而一直被降级。这说明 RICE 所代表的指标与我们真正看重的属性并不一致。

我怀疑 RICE 评分与实际优先级错位的原因之一，是它每个分量的估算难度：

- **reach** 指标对成熟的产品和功能也许有客观测量方式，但对全新项目（greenfield）就很难定义。
- **impact** 大概是这些指标里最直白的一个，我们把它沿用到自己的评分方法中。
- **confidence** 众所周知难以估算，尤其是产品市场契合度仍在探索中的新功能。
- **effort** 在敏捷环境里常用"T 恤尺码"来衡量，但 RICE 要求用人月，这明显更难估算。

第二个问题是如何直觉地理解 RICE 各指标对最终分的影响。虽然 `(reach * impact * confidence) / effort` 是个简单方程，但每个指标如何影响最终分并不一目了然。由于各指标单位或量纲不同，很难理解它们的权重。我们想要一个更简单、等权重的指标来给项目打分。

## 引入 CERB

我们开发 CERB 评分模型，是为了更好地强调团队看重的价值，并让评分过程更简单、更直观。每个指标按 1–5 打分，且权重相等。

### 客户影响（Customer impact）

客户影响表示这个项目与客户的相关程度。

- 有多少客户在要求这个功能？
- 它为客户端带来多少价值？
- 竞争对手有这个功能吗？
- 有这个功能会帮我们赢下单子吗？
- 缺少这个功能会导致我们丢单吗？

### 兴奋度（Excitement）

Grafana Labs 是一家工程驱动的公司，我们希望构建团队为之兴奋的功能。我们最成功的功能往往[始于 hackathon 点子](https://grafana.com/blog/grafana-labs-hackathon-projects-where-are-they-now/?pg=a-better-way-to-prioritize-feature-backlogs-the-cerb-scoring-method&plcmt=in-text)或开源贡献。这一项代表团队对做这个功能的热情程度。

- 1 = 我不想做这个
- 2 = 不是我的菜，但如果是团队优先事项我会做
- 3 = 我愿意做这个
- 4 = 我很想做这个
- 5 = 这是我最想做的项目

### 相对规模（Relative size）

所需工作的相对规模。这里描述的标度是我们团队使用的"T 恤"尺码，但你可以用任何 1–5 的标度。Grafana Labs 强调增量交付，所以这一项数字越小越好。

- 1 < 1 个月
- 2 = 1 个月
- 3 = 2 个月
- 4 = 3 个月（一个季度）
- 5 = 超过 3 个月（一个季度）

### 业务影响（Business impact）

业务影响表示这个项目与 Grafana Labs 的相关程度。

- 这个项目与组织或公司的举措一致吗？
- 这个项目是领导层/高管的请求吗？
- 这个项目支持某个跨团队举措吗？
- 这个项目对支出或成本有可量化的影响吗？
- 这个项目对收入有可量化的影响吗？

### 评分

下图对比 RICE 与 CERB 两种模型的结构差异：

```
  RICE                              CERB
  ┌──────────────────────┐          ┌──────────────────────┐
  │ reach      （不确定）│          │ customer impact  1–5 │
  │ impact     （直白）  │          │ excitement       1–5 │
  │ confidence （难估）  │          │ relative size    1–5 │
  │ effort     （人月）  │          │ business impact  1–5 │
  └──────────┬───────────┘          └──────────┬───────────┘
             │ 相乘后相除                       │ 等权求和/平均
             ▼                                  ▼
    量纲混杂，难解释               每个维度同尺度，易解释
```

> 💡 **译注**：CERB 相对 RICE 的核心改动不在"指标更科学"，而在"可解释性"。RICE 是乘法模型，一个极端值会主导结果且难以向他人解释；CERB 是等权加和，每个维度都用同一把 1–5 的尺子，评审时讨论的是"我们给客户影响打 4 分还是 3 分"，而不是"reach 的绝对值该怎么估"。把争论从算术转移到判断上，正是它的价值所在。

---

## 总结

**关键结论**

- 2 = 不是我的菜，但如果是团队优先事项我会做
- 这里描述的标度是我们团队使用的"T 恤"尺码，但你可以用任何 1–5 的标度
- 缺少这个功能会导致我们丢单吗？

**行文脉络**

- 排序中的挑战
- 引入 CERB

*（本段由正文结构与核心要点自动整理。）*

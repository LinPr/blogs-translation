# VictoriaMetrics 机器学习把监控提升到新高度

> 原文标题：VictoriaMetrics Machine Learning takes monitoring to the next level
> 原文链接：https://victoriametrics.com/blog/victoriametrics-machine-learning-takes-monitoring-to-the-next-level/
> 发布日期：2024-03-19

---


## 核心要点

- 对工程师来说再简单不过：只要异常值超过 1，就可以生成告警，从而卸下工程师的认知负担，让他们专注于真正重要的事
- 通过把异常统一到一个简单的评分体系之下，VictoriaMetrics 继续践行其使命：让即便最复杂的数据集的监控也变得更简单、更可靠、更高效
- 作为对效率承诺的一部分，VictoriaMetrics 团队设计所有新技术时都以减少数据库工作量为目标
- 访问 Docker Hub 仓库
- anomaly detection

## 导读

对工程师来说再简单不过：只要异常值超过 1，就可以生成告警，从而卸下工程师的认知负担，让他们专注于真正重要的事；通过把异常统一到一个简单的评分体系之下，VictoriaMetrics 继续践行其使命：让即便最复杂的数据集的监控也变得更简单、更可靠、更高效；作为对效率承诺的一部分，VictoriaMetrics 团队设计所有新技术时都以减少数据库工作量为目标。全文分 2 个小节展开。

---

## 异常检测为被「一片红」告警淹没的企业 IT 团队减负

今天我们很高兴宣布全新的 [VictoriaMetrics Anomaly Detection](https://victoriametrics.com/products/enterprise/anomaly-detection/) 解决方案，它借助机器学习，让数据库告警对企业客户而言更相关、更准确、更可行动。

VictoriaMetrics Anomaly Detection 减轻了超负荷数据工程师的压力，让他们能把有限的精力集中在组织最关键的那些告警上。

通过把异常统一到一个简单的评分体系之下，VictoriaMetrics 继续践行其使命：让即便最复杂的数据集的监控也变得更简单、更可靠、更高效。

### 战胜告警疲劳

随着监控复杂度螺旋式上升、数据库之间愈发互联互依，工程团队很快就会淹没在告警之中。过于简单的告警无法区分「轻微的性能隐患」与「可能致命的故障」。

为了简化企业如今依赖的超大数据集的监控，我们从零开发了 [VictoriaMetrics Anomaly Detection](https://victoriametrics.com/products/enterprise/anomaly-detection/)，用于识别数据趋势，只为真正重要的信号告警。如今，首次借助神经网络，可以设置「理解」数据的告警，从而能结合数据的上下文得出结论。这把时间序列数据的挑战变成了优势。

*「机器学习以能耗高著称，作为一家以效率为傲的公司，我们必须在使用能耗与它为业务创造的价值之间取得平衡。VictoriaMetrics Anomaly Detection 在设计上与我们的其他产品一样高效，并且在校准之后能确保企业获得清晰的投资回报。」*

*- Roman Khavronenko，VictoriaMetrics 联合创始人*

### 运用智能分析

大多数告警系统使用阈值告警，只有当某个值超出或低于预设范围（表示系统运行超出正常容差）时才发出告警。面对现代实时与分布式系统的可扩展性与季节性，若想对一个不断演进和扩容的数据库保持掌控，告警阈值就不得不变得更为复杂。

而 VictoriaMetrics Anomaly Detection 会分析历史数据，并为每个数据点附加一个异常分数，表示该信号偏离期望值或期望模式的程度。对工程师来说再简单不过：只要异常值超过 1，就可以生成告警，从而卸下工程师的认知负担，让他们专注于真正重要的事。

### 几分钟内完成训练

VictoriaMetrics 监控工具已被全球一些最大的数据库使用，用户包括 [Grammarly](https://victoriametrics.com/case-studies/grammarly/)、[Wix](https://docs.victoriametrics.com/casestudies/#wixcom) 和 [CERN](https://docs.victoriametrics.com/casestudies/#cern)。异常检测可以摄取企业已经产生的历史数据来自我校准，几乎无需人工干预。

作为对效率承诺的一部分，VictoriaMetrics 团队设计所有新技术时都以减少数据库工作量为目标。以前，这种级别的数据库监控需要工程团队持续 on-call；现在，监控团队有了一个类似 AI 的工具持续观测系统。

VictoriaMetrics Anomaly Detection 可以处理以下情况：

#### 季节性（Seasonality）

机器学习理解上下文，并智能地适应变化中的数据动态。

#### 上下文异常（Contextual anomalies）

用历史数据训练的异常检测，能够识别出原本需要熟悉该数据集的工程师才能发现的异常。

#### 集体异常（Collective anomalies）

孤立的可疑信号可能被忽略，而持续分析整个数据集则能发现连资深工程师都可能遗漏的模式。

#### 新常态（Novelties）

异常检测可以检测「新颖性事件」，即底层系统的重大变化，并智能地调整到「新常态」。

下图示意传统阈值告警与异常评分告警的判定路径差异：

```
   传统阈值告警                          异常检测（vmanomaly）
   ┌──────────────────────┐              ┌──────────────────────────────┐
   │ 固定阈值: value > X  │              │ 历史数据 → 训练模型 → 预测    │
   │ 不区分白天/夜间       │              │ 预测值 ± 置信带              │
   │ 不区分工作日/周末     │              │                              │
   └──────────┬───────────┘              └──────────────┬───────────────┘
              │                                         │
              ▼                                         ▼
      ┌───────────────┐                      ┌────────────────────────┐
      │ 大量误报       │                      │ 异常分数 = 偏离程度     │
      │ 「一片红」     │                      │ score > 1 → 告警        │
      └───────────────┘                      └────────────────────────┘
```

> 💡 **译注**：**异常分数（anomaly score）** 在这里被设计成「可解释的偏离倍数」：分数 1 通常对应模型认为的正常波动上界，超过 1 即超出预期。这样做的好处是把各种模型（Prophet、Z-score、Isolation Forest 等）的输出统一到同一量纲，运维不必为每个模型单独调阈值。vmanomaly 是这套能力的独立组件名。

## 开始使用 VictoriaMetrics Anomaly Detection

上手很简单：按照[快速开始指南](https://docs.victoriametrics.com/anomaly-detection/quickstart/)操作，其中有如何在 Docker 或 Kubernetes 中运行 VictoriaMetrics Anomaly Detection 的说明。

- [申请试用许可](https://victoriametrics.com/products/enterprise/trial/)
- [访问 Docker Hub 仓库](https://hub.docker.com/r/victoriametrics/vmanomaly)

- [anomaly detection](https://victoriametrics.com/blog/tags/anomaly-detection/)
- [root cause analysis](https://victoriametrics.com/blog/tags/root-cause-analysis/)
- [machine learning](https://victoriametrics.com/blog/tags/machine-learning/)
- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [timeseries](https://victoriametrics.com/blog/tags/timeseries/)
- [alerting](https://victoriametrics.com/blog/tags/alerting/)
- [alerts](https://victoriametrics.com/blog/tags/alerts/)

---

## 总结

**关键结论**

- 对工程师来说再简单不过：只要异常值超过 1，就可以生成告警，从而卸下工程师的认知负担，让他们专注于真正重要的事
- 通过把异常统一到一个简单的评分体系之下，VictoriaMetrics 继续践行其使命：让即便最复杂的数据集的监控也变得更简单、更可靠、更高效
- 作为对效率承诺的一部分，VictoriaMetrics 团队设计所有新技术时都以减少数据库工作量为目标

**行文脉络**

- 异常检测为被「一片红」告警淹没的企业 IT 团队减负
- 开始使用 VictoriaMetrics Anomaly Detection

*（本段由正文结构与核心要点自动整理。）*

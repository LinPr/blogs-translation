# vmanomaly 深入解析：用 AI 让告警更聪明（Tech Talk 配套文章）

> 原文标题：vmanomaly Deep Dive: Smarter Alerting with AI (Tech Talk Companion)
> 原文链接：https://victoriametrics.com/blog/victoriametrics-tech-talk-stream-vm-anomaly-deep-dive/
> 发布日期：2025-08-20

---


## 核心要点

- clip_predictions：你可以告诉模型某个 metric 有已知的有效范围（比如 CPU 使用率是 0–100%），让它的预测不至于脱离现实
- 这意味着你那些复杂、难以维护的告警规则，可以被 vmalert 中一个漂亮简单的表达式替代：anomaly_score 1
- 1. vmanomaly 从 VictoriaMetrics 读取你的 time series 数据
- 2. 它对该数据应用机器学习模型
- 3. 然后它把一个全新的、简单的 metric 写回 VictoriaMetrics：anomaly_score

## 导读

clip_predictions：你可以告诉模型某个 metric 有已知的有效范围（比如 CPU 使用率是 0–100%），让它的预测不至于脱离现实；这意味着你那些复杂、难以维护的告警规则，可以被 vmalert 中一个漂亮简单的表达式替代：anomaly_score 1；1. vmanomaly 从 VictoriaMetrics 读取你的 time series 数据。全文分 1 个小节展开。

---

## vmanomaly 深入解析：我在技术分享中最喜欢的要点

我非常高兴主持了[最近一期技术分享](https://www.youtube.com/watch?v=Uuix_glPfjM)，我们与最合适的嘉宾一起深入探讨了 vmanomaly：产品负责人 Fred Navruzov，以及联合主持人 Matthias Palmersheim。

我们覆盖了大量内容，从高层概念到配置细节。为了没能参加的各位，我想分享个人对这次对话中最重要的技术要点的回顾。

### 「为什么」：超越脆弱、静态的告警

一个总会被提起的话题是告警疲劳。我们都见过那种变成纯粹「意大利面代码」的告警规则集——复杂且相互纠缠，没人愿意去碰。问题的核心在于，传统静态阈值根本没有足够的上下文。

正如 Fred 所解释的，这些规则在面对以下情况时会失效：

- **上下文异常（Contextual Anomalies）**：想象服务器负载出现尖峰。这是问题吗？要看情况。如果是周二下午 2 点，大概不是。如果是周日凌晨 3 点，那就是另一回事了。静态规则分辨不出来。
- **集体异常（Collective Anomalies）**：这一点微妙但关键。有时一连串事件单独看都没问题——没有任何单个数据点越过阈值——但合在一起就构成了有问题的模式。
- **规模问题**：例如你的查询返回了一组量级完全不同的 time series，你无法预先构造阈值（你甚至不知道量级），除非改变原始 scale 并牺牲可解释性（加一些 offset、把查询和计算搞复杂，等等）。

这就是 vmanomaly 被创造出来要解决的问题。它用 ML 学习对你的系统来说「正常」是什么样子，包括所有季节性特征。

> 💡 **译注**：vmanomaly 的核心思路是「把异常检测降维成一个普通 metric」。它从 VictoriaMetrics 读取原始 time series，用模型算出预测值，再把 `anomaly_score`（以及 `yhat`、`yhat_lower`、`yhat_upper` 等）写回 VictoriaMetrics。于是告警侧不再需要复杂表达式，只要 `anomaly_score > 1` 即可——这也是标题所说「ML 驱动的 recording rule」的含义：**它不是告警引擎，而是告警引擎的数据生产者**。

### 核心机制：它是一个「ML 驱动的 Recording Rule」

我很喜欢这个区分。vmanomaly 并不替代你的告警引擎；它让告警引擎变得更强。

可以这样理解：

1. vmanomaly 从 VictoriaMetrics 读取你的 time series 数据。
2. 它对该数据应用机器学习模型。
3. 然后它把一个全新的、简单的 metric 写回 VictoriaMetrics：`anomaly_score`。

这意味着你那些复杂、难以维护的告警规则，可以被 [vmalert](https://docs.victoriametrics.com/victoriametrics/vmalert/) 中一个漂亮简单的表达式替代：`anomaly_score > 1`。就这样。现在你告警的依据是相对常态的真实偏离，而不是一个任意数字。

下图示意数据流：

```
   ┌──────────────────┐   读取原始 series   ┌─────────────────────┐
   │ VictoriaMetrics  │◀────────────────────│  vmanomaly          │
   │                  │                     │                     │
   │  原始 metrics    │───────▶ 模型推理 ───▶│ ① fit/predict       │
   │                  │                     │ ② 计算分数          │
   │                  │◀───写入派生 metric──│                     │
   │ anomaly_score    │                     └─────────────────────┘
   │ yhat             │
   │ yhat_lower/upper │
   └───────┬──────────┘
           │ 查询 anomaly_score > 1
           ▼
   ┌────────────────┐   通知   ┌──────────────────┐
   │    vmalert     │─────────▶│ Alertmanager     │
   │ （规则极简）   │          │ Slack / 邮件 / PD│
   └────────────────┘          └──────────────────┘
```

### 来点技术细节：架构更新

Fred 带我们看了一些近期的架构增强，它们让 vmanomaly 能胜任严肃的生产负载。

- **Stateful 模式与[热重载](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1250)**：这是个大改动。以前你必须重启服务才能应用配置变更，而这会强制完整重训模型。如果你曾为此等待过，你会喜欢这个。现在 vmanomaly 可以配置为 stateful，模型能跨重启保留。而且有了热重载，你可以在运行中调整 YAML 配置，变更会自动生效。这让回测和调优变得无比顺畅。
- [**可扩展性与高可用**](https://docs.victoriametrics.com/anomaly-detection/scaling-vmanomaly/)：对于大型环境，你现在可以用分片（sharded）配置运行 vmanomaly。这让你能跨多个实例水平扩展，每个实例处理一部分工作负载，从而获得性能与冗余，而且不需要复杂的 leader election 流程。

下图示意分片部署：

```
                  ┌───────────────────────────┐
                  │        配置 / 分片规则    │
                  └─────────────┬─────────────┘
             ┌──────────────────┼──────────────────┐
             ▼                  ▼                  ▼
    ┌─────────────────┐┌─────────────────┐┌─────────────────┐
    │ vmanomaly #1    ││ vmanomaly #2    ││ vmanomaly #3    │
    │ 负责 tenant/    ││ 负责 tenant/    ││ 负责 tenant/    │
    │ 分片 A          ││ 分片 B          ││ 分片 C          │
    └────────┬────────┘└────────┬────────┘└────────┬────────┘
             │                  │                  │
             └──────────────────┼──────────────────┘
                                ▼
                    ┌─────────────────────────────┐
                    │ VictoriaMetrics             │
                    │ （anomaly_score 写回）      │
                    └─────────────────────────────┘
        无需 leader election：各实例只负责自己的分片
```

### 调优才是魔法发生的地方

模型虽然聪明，但真正的威力在于你应用自己的业务逻辑。我们有一场很棒的讨论，关于作为工程师的你能如何微调输出。

你的主要工具箱包括这些参数：

- [**detection_direction**](https://docs.victoriametrics.com/anomaly-detection/components/models/#detection-direction)：只关心延迟*升高*？把方向设为 above。仅这一项就能砍掉大量噪声。
- [**min_deviation_from_expected**](https://docs.victoriametrics.com/anomaly-detection/components/models/#minimal-deviation-from-expected)：这是你的噪声过滤器。它告诉模型忽略微小的、无意义的偏离，只在某件事*确实*偏离得有意义时才生成分数。
- [**clip_predictions**](https://docs.victoriametrics.com/anomaly-detection/components/models/#clip-predictions)：你可以告诉模型某个 metric 有已知的有效范围（比如 CPU 使用率是 0–100%），让它的预测不至于脱离现实。

### 处理缺失数据（观众提的一个好问题！）

我们收到一个很棒的问题：如何处理数据缺口——例如某台设备离线。大家的共识是一个两部分策略：

1. **用 vmalert 拿到确定答案**：要判断数据是否缺失，最好的方式是用 MetricsQL 中的 `lag()` 函数。对它配一条简单告警，就能给你明确的「端点已宕机」信号。
2. **监控 vmanomaly 自身**：vmanomaly 是[有自我感知的](https://docs.victoriametrics.com/anomaly-detection/self-monitoring/)！如果它尝试做预测却发现没有数据，就会递增 `missing_infer` 计数器。你可以据此设置一个 warning，知道你的异常检测存在盲区。我们也提供了[现成的告警规则](https://docs.victoriametrics.com/anomaly-detection/self-monitoring/#alerting-rules)。

这是到目前为止我最喜欢主持的分享之一。很明显，vmanomaly 是一个极其强大的工具，能为你的监控策略添加一层智能。

要开始使用，我强烈建议查阅官方文档，尤其是[**self-monitoring dashboard**](https://docs.victoriametrics.com/anomaly-detection/self-monitoring/) 和 [**Grafana dashboard 预设**](https://docs.victoriametrics.com/anomaly-detection/presets/#grafana-dashboard)这两页。

非常感谢 Fred、Matthias 以及所有在线参加的朋友。我们八月底下一期再见！

---

## 总结

**关键结论**

- clip_predictions：你可以告诉模型某个 metric 有已知的有效范围（比如 CPU 使用率是 0–100%），让它的预测不至于脱离现实
- 这意味着你那些复杂、难以维护的告警规则，可以被 vmalert 中一个漂亮简单的表达式替代：anomaly_score 1
- 1. vmanomaly 从 VictoriaMetrics 读取你的 time series 数据

**行文脉络**

- vmanomaly 深入解析：我在技术分享中最喜欢的要点

*（本段由正文结构与核心要点自动整理。）*

# 一家美国软件公司如何用 VictoriaMetrics 异常检测改进流量告警

> 原文标题：How a US Software Provider Improved Traffic Alerting with VictoriaMetrics Anomaly Detection
> 原文链接：https://victoriametrics.com/blog/anomaly-detection-for-reliable-traffic-alerting-a-case-study/
> 发布日期：2025-12-24

---


## 核心要点

- 检出的异常以红色标记显示，问题需要持续表现为「drop」至少 30 分钟，才会被判定为异常（即所谓的 “streak”）
- 配置与维护异常检测及告警的工程投入降低，这得益于所产出的 anomaly score 指标格式统一
- 这份反馈展示了精细调优的异常检测如何帮助减少告警疲劳，同时提升对事件发现的信心
- 对于管理跨多个域名、自然且多变流量的团队，VictoriaMetrics 异常检测提供了一条务实且可扩展的路径，在无需持续人工盯盘的情况下实现可靠告警
- 需要调查的误报减少，减少了浪费的工程时间

## 导读

现代基础设施团队面临一个共同挑战：流量模式高度多变、具有季节性、难以预测——尤其是在维护那些已经不再积极开发的成熟产品时。传统基于阈值的告警在这类环境中往往失效，要么产生盲区，要么制造过量噪音。（全文分 7 个小节展开。）

---

这里分享来自我们一家企业客户的匿名化反馈。该客户使用 [VictoriaMetrics 异常检测](https://victoriametrics.com/products/enterprise/anomaly-detection/)（vmanomaly）监控多个域名上的流量。应客户要求，我们隐去了可识别的细节。这份反馈展示了精细调优的异常检测如何帮助减少告警疲劳，同时提升对事件发现的信心。

## 客户背景

*「我是一家美国公司的 IT 总监，公司为个人电脑原始设备制造商（PC OEM）提供软件与服务。我们运营着若干个域名，为一个成熟产品承接流量，而该产品已不再进行积极开发。」*

该客户运营多个域名，其自然流量模式在量与形态上都差异很大。

## 挑战：多变的流量与告警疲劳

流量在各域名之间量与模式各不相同，这让工作更复杂。

*「我们不想花钱雇人整天盯着图表，而由于流量的自然特性——日与周的季节性以及跨域名的差异——设置静态阈值根本不可行。」*

此前的系统频繁产生误报。随着时间推移，这形成了运维噪音，也让人对监控信号逐渐失去信任。

*「过去其他厂商的自动化机器学习方案对我们来说只是制造噪音。这一切的结果就是告警疲劳，以及对任何告警的信心下降。」*

## 为什么选择 VictoriaMetrics 异常检测

该客户采用了 **VictoriaMetrics 异常检测**，把它作为一个专门用来发现有意义偏差的系统，而不是强制执行僵硬阈值。

*「能有一个系统可靠地告警告诉我们确实出现了流量尖峰或骤降这类真实异常，这非常宝贵，因为它解放了我的团队去做其他工作。」*

一个关键差异点，是可以用领域知识精细调优模型，以准确反映不同域名上的流量行为，包括配置检测方向（尖峰还是骤降），以及预览告警规则的执行效果，从而确保异常必须持续存在才触发告警，而不是对单点瞬态偏差做出反应。

*「借助 VictoriaMetrics 异常检测，我们正在考虑用不同的模型去匹配不同的模式。」*

## 模型调优、回测与可视化

初始配置就位后，团队开始拿已知的历史异常作为 ground truth 来评估模型。

*「一旦模型到了不错的状态，用[回测](https://en.wikipedia.org/wiki/Backtesting)模式运行它，并把检出的异常与已知的历史异常对比，来评估整体质量，这相当简单。另外，随着最近对 [vmanomaly UI](https://docs.victoriametrics.com/anomaly-detection/ui/)的更新，可视化模型在哪里过紧或过松、并据此调整，变得更容易了。」*

在接入过程中，我们共同细化已有的模型配置，让它更贴近客户对异常画像与流量模式的预期。

*「和 VictoriaMetrics 异常检测团队开了一次会，我们就大幅改进了现有模型，随后又新增了一个全新的模型来监控一种不那么极端的模式。」*

下图示意 vmanomaly 的工作回路，从训练、推理到告警：

```
  ┌──────────────────────────────────────────────────────────────┐
  │  1. 模型配置（每域名不同模型、检测方向、streak 时长）        │
  └───────────────────────────┬──────────────────────────────────┘
                              ▼
  ┌──────────────────────────────────────────────────────────────┐
  │  2. 训练（基于历史数据拟合季节性 / 趋势）                    │
  └───────────────────────────┬──────────────────────────────────┘
                              ▼
  ┌──────────────────────────────────────────────────────────────┐
  │  3. 推理：写入 anomaly_score 指标（统一格式）                │
  └───────────────────────────┬──────────────────────────────────┘
                              ▼
  ┌──────────────────────────────────────────────────────────────┐
  │  4. 告警规则：anomaly_score > 阈值 且持续 >= streak 时长     │
  │       ├─ 持续 30 min 的 drop → 判为异常                      │
  │       └─ 持续 60 min 的 spike → 判为异常                     │
  └───────────────────────────┬──────────────────────────────────┘
                              ▼
  ┌──────────────────────────────────────────────────────────────┐
  │  5. 回测 / vmanomaly UI：对比已知历史异常，调紧或调松模型    │
  └──────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：vmanomaly 并不直接产生「告警」，它的产出是一条名为 `anomaly_score` 的普通指标（通常还带 `model`、`for` 等 label），由 vmalert 用普通 PromQL/MetricsQL 规则去判断阈值与持续时间（即文中的 “streak”）。这种设计的好处是：告警逻辑与模型解耦，不同模型的分数格式统一，运维侧只需维护一套规则。

## 真实事件检出

### Cloudflare 事件 —— 请求量骤降

Cloudflare [发生故障](https://blog.cloudflare.com/5-december-2025-outage/)，直接影响了依赖它的服务，导致受影响客户的请求量出现明显的非季节性下降。

[](https://victoriametrics.com/blog/anomaly-detection-for-reliable-traffic-alerting-a-case-study/cloudflare-outage-data-profile.webp)Cloudflare 故障导致请求量下降

[](https://victoriametrics.com/blog/anomaly-detection-for-reliable-traffic-alerting-a-case-study/cloudflare-outage-detections.webp)Cloudflare 故障期间检出的异常示例

检出的异常以红色标记显示，问题需要持续表现为「drop」至少 30 分钟，才会被判定为异常（即所谓的 “streak”）

### 新版本发布 —— 流量尖峰

新产品发布后请求量上升，影响了相关联的应用，被识别为一次受控异常。

[](https://victoriametrics.com/blog/anomaly-detection-for-reliable-traffic-alerting-a-case-study/app-new-release-traffic-spike.webp)新产品发布后的流量尖峰

[](https://victoriametrics.com/blog/anomaly-detection-for-reliable-traffic-alerting-a-case-study/app-new-release-detections.webp)新产品发布期间检出的异常示例

检出的异常以红色标记显示，问题需要持续表现为「spike」至少 60 分钟，才会被判定为异常（即所谓的 “streak”）

## 影响

部署 VictoriaMetrics 异常检测之后，客户报告了多项关键绩效指标（KPI）的改善：

- **需要调查的误报减少**，减少了浪费的工程时间。
- **对真实异常不会被遗漏的信心更高**，即使在多样的流量模式下也是如此。
- **配置与维护异常检测及告警的工程投入降低**，这得益于所产出的 [anomaly score 指标格式统一](https://docs.victoriametrics.com/anomaly-detection/faq/#what-is-anomaly-score)。

## 结论

这个用例展示了：为特定目的构建的异常检测——结合灵活的建模、回测与可视化——如何取代脆弱的、手工设置阈值的做法。对于管理跨多个域名、自然且多变流量的团队，[VictoriaMetrics 异常检测](https://victoriametrics.com/products/enterprise/anomaly-detection/)提供了一条务实且可扩展的路径，在无需持续人工盯盘的情况下实现可靠告警。

*我是 Fred Navruzov，此前曾在 Competera、Rozetka 与 TiltingPoint 等乌克兰及国际公司担任数据科学负责人。自 2023 年起，我在 VictoriaMetrics 领导异常检测团队。*

---

## 总结

**关键结论**

- 检出的异常以红色标记显示，问题需要持续表现为「drop」至少 30 分钟，才会被判定为异常（即所谓的 “streak”）
- 配置与维护异常检测及告警的工程投入降低，这得益于所产出的 anomaly score 指标格式统一
- 这份反馈展示了精细调优的异常检测如何帮助减少告警疲劳，同时提升对事件发现的信心

**行文脉络**

- 客户背景
- 挑战：多变的流量与告警疲劳
- 为什么选择 VictoriaMetrics 异常检测
- 模型调优、回测与可视化
- 真实事件检出
- 影响
- 结论

*（本段由正文结构与核心要点自动整理。）*

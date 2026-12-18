# 五周年庆典

> 原文标题：5 Year Anniversary Celebrations
> 原文链接：https://victoriametrics.com/blog/5-year-anniversary-celebrations/
> 发布日期：2023-12-21

---


## 核心要点

- 能够实现更高效率的供应商将胜过那些因堆砌功能与冗余而变得臃肿的服务——尤其是在立法开始针对数据中心能耗之际（目前数据中心能耗占全球排放量的 1.5% 之多）
- 相同负载下 VictoriaMetrics 使用的 CPU 少 1.7 倍
- 相同活跃 series 数量下 VictoriaMetrics 使用的 RAM 少 5 倍
- 对基准测试期间采集的 24 小时数据，VictoriaMetrics 使用的存储空间少 3 倍
- 据我们观察，超过 50% 的已存储指标从未被使用

## 导读

能够实现更高效率的供应商将胜过那些因堆砌功能与冗余而变得臃肿的服务——尤其是在立法开始针对数据中心能耗之际（目前数据中心能耗占全球排放量的 1.5% 之多）；相同负载下 VictoriaMetrics 使用的 CPU 少 1.7 倍；相同活跃 series 数量下 VictoriaMetrics 使用的 RAM 少 5 倍。全文分 6 个小节展开。

---

VictoriaMetrics 五周年快乐！

还有什么比一场庆典更适合为这一年收尾呢！

VictoriaMetrics 的五年，对我们的团队而言是个小小的里程碑——推而广之，对我们所有用户而言也是如此，正是你们塑造了今天的公司与软件。衷心感谢每一位。

我们在[上周的线上 meetup](https://www.youtube.com/watch?v=8qdvynaWDgQ&t=4985s) 中以十足的风格庆祝了一番，那次我们第一次有幸请到嘉宾演讲者，让这个场合格外特别。

数字 5（毫不意外地）是这篇周年博文的主线，你将看到：

- 关于我们[五周年 meetup](https://www.youtube.com/watch?v=8qdvynaWDgQ&t=4985s) 的详情（含录像链接）
- 过去 5 年取得的一些关键数据
- 我们的 Top 5
  - 贡献者
  - 评论者
  - 博文
  - 2024 年预测

感谢所有曾为 VictoriaMetrics 的故事做出贡献、以及仍在贡献的人——为更多美好的年头干杯！

## 五周年 Meetup

VictoriaMetrics 有哪些新东西 —— Roman Khavronenko

- VictoriaMetrics Cloud —— Ivan Yatskevich
- Anomaly Detection —— Daria Karavaieva / Fred Navruzov

社区更新：我们的 Vicky 故事

- Egor Pronin（WEDOS）
- Andrey Tyulenev（Deutsche Bank）
- Carsten Aulbert（马克斯·普朗克引力物理研究所，阿尔伯特·爱因斯坦研究所）
- Haley Wang：从 Vicky 贡献者到 Vicky 团队成员

社区新闻 —— Denys Holius

- VictoriaMetrics 最新动态 —— Jean-Jérôme Schmidt-Soisson

派对时间：庆祝 VictoriaMetrics 五周年，BYOD（Bring Your Own Drink，自带饮品）举杯

[](https://victoriametrics.com/blog/5-year-anniversary-celebrations/celebrating.webp)派对时间：庆祝 VictoriaMetrics 五周年，BYOD（Bring Your Own Drink，自带饮品）举杯

观看 meetup：<https://www.youtube.com/watch?v=8qdvynaWDgQ&t=4985s>

## 用数据看 VictoriaMetrics 的五年

- 下载量：3.38 亿
- Slack 用户数：2,841
- 贡献者数：219
- issue 数 876 + PR 772
- 版本数，从 1.86 到 1.95：
  - 262 项新功能
  - 334 个缺陷修复

VictoriaMetrics 五年来的受欢迎程度

[](https://victoriametrics.com/blog/5-year-anniversary-celebrations/ranking.webp)VictoriaMetrics 在 DB Engines 的排名

来源与更多洞察：<https://db-engines.com/en/ranking_trend/system/VictoriaMetrics>

## GitHub 上的 VictoriaMetrics 五年

[](https://victoriametrics.com/blog/5-year-anniversary-celebrations/stars-history.webp)VictoriaMetrics 的 GitHub star 历史

来源与更多洞察：<https://ossinsight.io/collections/time-series-database/>

## 谁在 VictoriaMetrics 星系中

[](https://victoriametrics.com/blog/5-year-anniversary-celebrations/stargazers.webp)给 VictoriaMetrics 点 star 的公司

来源与更多洞察：<https://ossinsight.io/collections/time-series-database/>

## VictoriaMetrics 的 Top 5

### 评论者 Top 5

- belm0 - 127
- n4mine - 67
- faceair - 65
- dxtrzhang - 55
- jiangxinlingdu - 53

### 贡献者 Top 5

- faceair - 16
- belm0 - 12
- jiangxinlingdu - 8
- rodrigc - 6
- michal-kralik - 6

### 阅读量最高的 5 篇博文

**[Grafana Mimir 与 VictoriaMetrics：性能测试](https://victoriametrics.com/blog/mimir-benchmark/)**

在这篇博文中，我们比较了在相同硬件上、中等负载下运行的 VictoriaMetrics 与 Grafana Mimir 集群的性能与资源占用。第一轮中 Mimir 与 VictoriaMetrics 在相同负载、相同硬件下运行，基准测试结果如下：

- 相同负载下 VictoriaMetrics 使用的 CPU 少 1.7 倍；
- 相同活跃 series 数量下 VictoriaMetrics 使用的 RAM 少 5 倍；
- 对基准测试期间采集的 24 小时数据，VictoriaMetrics 使用的存储空间少 3 倍。

[阅读全文！](https://victoriametrics.com/blog/mimir-benchmark/)

**[VictoriaMetrics 监控](https://victoriametrics.com/blog/victoriametrics-monitoring/)**

文中的建议提供了维护健康、高性能 VictoriaMetrics 安装所需的信息与工具。对企业用户，我们提供 [Monitoring of Monitoring](https://victoriametrics.com/products/mom/) 服务——由 VictoriaMetrics 团队照看你的安装、对潜在问题发出通知，并帮助构建高性能、可靠的部署。

**[托管 Prometheus 的价格对比](https://victoriametrics.com/blog/managed-prometheus-pricing/)**

在这篇文章中，我们比较了使用 Prometheus 托管服务的成本——Prometheus 事实上已成为现代监控的标准。我们考察了在 Amazon Managed Service for Prometheus、Google Cloud Managed Service for Prometheus 以及 [VictoriaMetrics Cloud](https://victoriametrics.com/blog/managed-victoriametrics-announcement/) 上承载相同负载的成本。

**[Cardinality Explorer](https://victoriametrics.com/blog/cardinality-explorer/)**

在监控中，[cardinality](https://victoriametrics.com/blog/tags/cardinality/)（基数）指的是时间序列数据库（TSDB）中存储的唯一 time series 数量。基数越高，指标处理与查询通常需要的资源就越多。据我们观察，超过 50% 的已存储指标从未被使用。因此，洞察已存储的数据及其结构，可以显著提升监控方案的可靠性与资源使用效率。

**[用 VictoriaMetrics Remote Write 协议节省网络成本](https://victoriametrics.com/blog/victoriametrics-remote-write/)**

Prometheus remote write 协议被 Prometheus 用于向 VictoriaMetrics 等远程存储系统发送数据。它在大多数场景下表现良好，但并未针对低网络带宽占用做优化。本文介绍 VictoriaMetrics remote write 协议如何在 CPU 使用仅略微增加的前提下（根据我们的生产统计约 +10%），把网络流量成本相比 Prometheus remote write 协议降低 2 到 4 倍。

## 我们对 2024 年的 Top 5 预测

**预测 1：AI 掩盖的问题将多于它解决的问题**

AI 驱动的低代码界面，明年将成为多数 data ops 平台的常见附加功能。目标是通过让 GPT 编写查询或控制基础设施，来降低日益增长的操作复杂度。然而，对大多数 GPT 输出，用户是有能力评估生成文本质量的。如果由 AI 在用户与数据库之间做翻译和解释，那么双方都无法确定答案是否正确。

如果业界真想简化什么，AI 就不应只做输入接口，还要做输出接口。它应该能判断查询结果是否符合意图。预计 2024 年会有企业遭遇 AI 系统误解关键任务的麻烦。

**预测 2：数据工程师将教 AI 做他们的工作**

AI 开发者会加入快速微调自定义模型的工具，模型维护者也需要一个便于重新训练/纠正模型的界面。打算使用这些工具的公司需要更快的反馈闭环，让模型适应新工作。
不必依赖大批量纠正，模型可以逐条输出进行校准：

1. 用户提问
2. 模型回答
3. 用户将其标记为错误
4. 模型所有者收到报告并生成正确回答
5. 模型所有者把该回答作为纠正步骤回灌给模型
6. 模型改进

这是微调模型、让它们接管部分 data ops 管理职责的一条路径。

**预测 3：可观测性将变得更清晰**

「可观测性」这个词正变得过于宽泛：要么这一品类会拆分为若干新定义的细分角色，要么会整合以更好地反映所覆盖的服务。复杂度不可能一直增长，因为到某个点就不可持续了。因此，更简单的方案自然会出现并降低复杂度。

可能是 AI，为什么不行呢？或者是一个用通用遥测信号来降低多变性与复杂度的新标准。

**预测 4：可持续的 SaaS 将带来可持续的销售**

优先考虑可持续性的 data ops 方案将以更高的性价比胜过竞争对手。可持续性包括优先追求效率，从而控制成本。能够实现更高效率的供应商将胜过那些因堆砌功能与冗余而变得臃肿的服务——尤其是在立法开始针对数据中心能耗之际（目前数据中心能耗占全球排放量的 1.5% 之多）。

**预测 5：我们将继续打造简单、可靠、高性价比的开源监控软件；并帮助用户与组织搭建监控与可观测性体系，无论规模大小。**

祝我们所有人在 2024 年都取得成功！

下图示意五年间社区规模的增长结构：

```
        ┌──────────────────── VictoriaMetrics 社区五年 ────────────────────┐
        │                                                                  │
        │   3.38 亿次下载 ──▶ 2,841 名 Slack 用户 ──▶ 219 名贡献者         │
        │                                              │                   │
        │                                              ▼                   │
        │                          876 issues + 772 PR（一年内）           │
        │                                              │                   │
        │                                              ▼                   │
        │                   版本 1.86 → 1.95：262 项功能 / 334 个修复       │
        └──────────────────────────────────────────────────────────────────┘
                                     │
                                     ▼
                        用户故事（WEDOS / Deutsche Bank /
                     Max Planck / 贡献者转为团队成员）
```

> 💡 **译注**：文中「cardinality 越高，指标处理与查询所需资源越多」是 TSDB 的核心成本规律：每个唯一的 label 组合都会生成独立 series，series 越多，倒排索引、内存中的活跃 series 表与查询时扫描的块数都线性上升。所以「超过 50% 已存储指标从未被使用」意味着大量资源被白白消耗，这也是 VictoriaMetrics 提供 Cardinality Explorer 的动机。

- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [anniversary](https://victoriametrics.com/blog/tags/anniversary/)

---

## 总结

**关键结论**

- 能够实现更高效率的供应商将胜过那些因堆砌功能与冗余而变得臃肿的服务——尤其是在立法开始针对数据中心能耗之际（目前数据中心能耗占全球排放量的 1.5% 之多）
- 相同负载下 VictoriaMetrics 使用的 CPU 少 1.7 倍
- 相同活跃 series 数量下 VictoriaMetrics 使用的 RAM 少 5 倍

**行文脉络**

- 五周年 Meetup
- 用数据看 VictoriaMetrics 的五年
- GitHub 上的 VictoriaMetrics 五年
- 谁在 VictoriaMetrics 星系中
- VictoriaMetrics 的 Top 5
- 我们对 2024 年的 Top 5 预测

*（本段由正文结构与核心要点自动整理。）*

# 监控宇宙与更远处：我们的 2022 年度回顾

> 原文标题：Monitoring the Universe & Beyond: Our 2022 in Review
> 原文链接：https://victoriametrics.com/blog/momentum-2022/
> 发布日期：2023-01-25

---


## 核心要点

- 215 个 bug 修复
- VictoriaMetrics 整体获得超过 1 万 GitHub Stars
- 31 个版本，从 1.72 到 1.85
- 总的来说，过去一年教会我们坚持下去，也教会我们一切皆有可能：甚至包括监控宇宙——以及我们的软件达到 1 亿次下载！
- 650+ 个 issue

## 导读

大约一年前，当我们发布第一篇 Momentum 博客、细数 2021 年的成就时，距离俄罗斯再次进攻乌克兰只剩几周。战争尚未结束，我们正接近那次进攻的一周年；看到世界发生了这么多变化、几乎所有人都知道这句话——Slava Ukraini!——令人欣慰。（全文分 2 个小节展开。）

---

所以如果要用一个词来形容 2022，那可能是：韧性（Resilience）。

你的 2022 关键词是什么？欢迎在下方评论中分享！

## **我们的 2022：1 亿次下载！**

总的来说，过去一年教会我们坚持下去，也教会我们一切皆有可能：甚至包括监控宇宙——以及我们的软件达到 1 亿次下载！

正如我们的联合创始人 Roman 最近在推文中说的：「这是艰难的一年。但我很高兴 VictoriaMetrics 仍在加速前进！」

[](https://victoriametrics.com/blog/momentum-2022/tweet.webp)

我们很高兴能够分享 [Open Cosmos](https://www.siliconrepublic.com/start-ups/victoriametrics-data-monitoring-satellites) 与 [CERN 的 CMS 团队](https://dcnnmagazine.com/data/victoriametrics-monitoring-cern/)等组织如何使用 VictoriaMetrics 的故事——在这些场景里，我们的技术真的被用来监控宇宙——以及许多其他类似故事。

感谢每一位在 2022 年使用过和/或为 VictoriaMetrics 做过贡献的人——我们期待今年有更多这样的互动。

无论你是 VictoriaMetrics 社区的长期成员还是新成员，都请与我们一起分享去年的成功，看看我们的主要亮点与数据。

## **2022 年的 Momentum 里程碑**

- 超过 1 亿次下载
- [VictoriaMetrics 整体](https://coderstats.net/github/#victoriametrics)获得超过 1 万 GitHub Stars
- 企业版实现三位数增长
- 与 Ably、Semrush、CERN、Open Cosmos 等客户和用户的新故事
- [推出 Managed VictoriaMetrics](https://www.theee.ai/2022/10/28/21495-monitoring-with-fully-managed-service-on-aws-is-simplified-says-victoriametrics/)
- 被 Forbes、The Times、Silicon Republic、Diginomica、TechTarget 等媒体报道

### **VictoriaMetrics 亮点**

- 650+ 个 issue
- 600+ 个 PR
- 189 位贡献者
- 31 个版本，从 1.72 到 1.85：
  - 315 个新特性
  - 215 个 bug 修复

我们的发布周期非常短且高产，可以在 GitHub 页面上跟进：<https://github.com/VictoriaMetrics>

再次感谢过去一年里每一位为 VictoriaMetrics 做出贡献的人！

我们很自豪是一家自筹资金的创业公司，通过为 VictoriaMetrics 及其[企业版](https://victoriametrics.com/products/enterprise/)提供[各类服务](https://victoriametrics.com/support/)实现盈利。我们的团队专注于解决客户与社区用户的需求，同时不断打磨与增强我们的软件。

本文总结我们在 2022 年的主要成就，包括最重要的特性、博客与演讲。

### **VictoriaMetrics 最重要的新特性**

#### MetricsQL 特性

- 支持 @ modifier
- keep\_metric\_names modifier
- 高级 label filter 传播
- 自动 label filter 传播
- 支持短数字常量
- 分布式查询 tracing！
- 新函数

所有 MetricsQL 特性的细节见这里：<https://docs.victoriametrics.com/metricsql/>

#### vmui 特性

- Cardinality explorer！
- Top queries
- 可用性与稳定性显著提升！

细节请访问我们的 vmui 演练场：[vmui playground](https://play.victoriametrics.com/select/accounting/1/6a716b0f-38bc-4856-90ce-448fd713e3fe/prometheus/graph/?g0.expr=100%20*%20sum(rate(process_cpu_seconds_total))%20by%20(job)&g0.range_input=1d&_gl=1*1wt77yi*_ga*MjA3MDAxOTQwMy4xNjYxNDMyMTYy*_ga_N9SVT8S3HK*MTY3NDY0NDQ5NC4zNzYuMC4xNjc0NjQ0NDk0LjAuMC4w)

#### vmagent 特性

- 代表 vmagent 拉取目标响应
- 按 url 与 label 过滤目标
- /service-discovery 页面
- Relabel 调试！
- 支持绝对 `__address__`
- 新的服务发现机制
- 多租户支持
- 性能改进

所有 vmagent 特性的细节见这里：<https://docs.victoriametrics.com/victoriametrics/vmagent/>

#### Relabeling 特性

- 条件式 relabeling
- 具名 label 占位符
- Graphite 风格的 relabeling

所有 relabeling 特性的细节见这里：[https://docs.victoriametrics.com/victoriametrics/relabeling/](https://docs.victoriametrics.com/victoriametrics/relabeling/)

#### vmalert 特性

- 与 Grafana 告警更好的集成
- 可复用的 annotation 模板
- 告警规则调试
- 与 Prometheus 的兼容性改进

所有 vmalert 特性的细节见这里：<https://docs.victoriametrics.com/victoriametrics/vmalert/>

#### vmctl 特性

- 在集群之间迁移全部数据
- 通过 Prometheus remote\_read 协议迁移数据

所有 vmctl 特性的细节见这里：<https://docs.victoriametrics.com/victoriametrics/vmctl/>

关于 2022 年所有新特性的完整回顾，请[观看 Aliaksandr Valialkin 的演讲](https://www.youtube.com/watch?v=Mesc6JBFNhQ&t=660s)，录制于我们 2022 年 12 月的 Meet Up。

> 💡 **译注**：MetricsQL 是 VictoriaMetrics 对 PromQL 的向后兼容扩展——PromQL 查询原样可用，同时补齐了 PromQL 里缺失的能力。上面列出的 `@ modifier`（把查询固定在某个时间戳上求值）、`keep_metric_names`（聚合后保留原 metric 名）、label filter 自动传播（如 `foo > 10` 中的 label filter 会自动下推到各 series），以及分布式查询 tracing，都是典型例子。这也解释了为什么上文说「TSBS 的读查询与生产常用的 PromQL/MetricsQL 相差很远」——真实查询大量依赖这些扩展语法。

### **VictoriaMetrics 企业版最重要的新特性**

- mTLS 支持
- vmgateway JWT token 增强
- 自动从备份恢复
- 自动发现 vmstorage
- 多级 retention

所有 VictoriaMetrics 企业版特性的细节见这里：[https://docs.victoriametrics.com/enterprise.html](https://docs.victoriametrics.com/enterprise/)

### **Top 3 博客**

- [Grafana Mimir and VictoriaMetrics: Performance Tests](https://victoriametrics.com/blog/mimir-benchmark/)
- [How to Choose a Scalable Open Source Time Series Database: The Cost of Scale](https://victoriametrics.com/blog/the-cost-of-scale/)
- [Pricing comparison for Managed Prometheus](https://victoriametrics.com/blog/managed-prometheus-pricing/)

### **Top 3 演讲**

- [OSMC 2022 | VictoriaMetrics: scaling to 100 million metrics per second](https://www.youtube.com/watch?v=xfed9_Q0_qU&list=LLZikvGfLwcOoapkibw5AcOw)
  - 演讲者：Aliaksandr Valialkin
- [OSA Con 2022: Specifics of Data Analysis in Time Series Databases](https://www.youtube.com/watch?v=_zORxrgLtec&list=PLXT8DSiuv5ylmEbeWptT-512GpOF8_Ppj)
  - 演讲者：Roman Khavronenko
- [CNCF Paris Meetup 2022-09-15 - VictoriaMetrics - The cost of scale in Prometheus ecosystem](https://www.youtube.com/watch?v=gcZYHpri2Hw&list=PLXT8DSiuv5ylmEbeWptT-512GpOF8_Ppj&index=7)
  - 演讲者：Aliaksandr Valialkin

### **2023 路线图亮点**

- [Grafana datasource plugin](https://github.com/VictoriaMetrics/grafana-datasource)
  - 已于 2023 年 1 月完成
- [Streaming aggregation](https://docs.victoriametrics.com/victoriametrics/stream-aggregation/)
  - 已于 2023 年 1 月完成
- vmalert：规则管理 UI
- vmalert hysteresis 支持
- [vmui explore tab](https://play.victoriametrics.com/select/accounting/1/6a716b0f-38bc-4856-90ce-448fd713e3fe/prometheus/graph/?g0.range_input=1d&g0.end_input=2023-01-25T11%3A09%3A10&g0.step_input=6m40s&g0.relative_time=none&size=medium#/metrics)
  - 已于 2023 年 1 月完成
- VictoriaLogs

查看 Roman Khavronenko 的 [2023 路线图演讲](https://www.youtube.com/watch?v=Mesc6JBFNhQ&t=3300s)了解全部细节！

再次感谢过去一年里你的支持，祝你 2023 年顺利！

PS：如果你想进一步了解我们的企业版特性，或获得更个性化的支持，[请点这里](https://victoriametrics.com/products/)。

下图示意 2022 年的增长主线与 2023 年路线图的承接关系：

```
   ┌──────────────────────── 2022 ─────────────────────────┐
   │                                                        │
   │  下载量 ───────────────▶ 1 亿+                          │
   │  GitHub Stars ─────────▶ 1 万+                          │
   │  版本 ─────────────────▶ 31 个（1.72 → 1.85）           │
   │                          315 特性 / 215 修复             │
   │  贡献者 ───────────────▶ 189 人                         │
   │  企业版 ───────────────▶ 三位数增长                     │
   │  商业化 ───────────────▶ Managed VictoriaMetrics 上线   │
   └───────────────────────────┬────────────────────────────┘
                               │
                               ▼
   ┌──────────────────────── 2023 路线图 ──────────────────┐
   │  Grafana datasource plugin      ✅ 1 月完成            │
   │  Streaming aggregation          ✅ 1 月完成            │
   │  vmui explore tab               ✅ 1 月完成            │
   │  vmalert 规则管理 UI / hysteresis   ◻ 计划中           │
   │  VictoriaLogs                       ◻ 计划中           │
   └────────────────────────────────────────────────────────┘
```

---

## 总结

**关键结论**

- 215 个 bug 修复
- VictoriaMetrics 整体获得超过 1 万 GitHub Stars
- 31 个版本，从 1.72 到 1.85

**行文脉络**

- **我们的 2022：1 亿次下载！**
- **2022 年的 Momentum 里程碑**

*（本段由正文结构与核心要点自动整理。）*

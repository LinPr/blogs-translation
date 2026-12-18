# 势头：2023 年 2.68 亿次下载与 320% 增长

> 原文标题：Momentum: Announcing 268 Million Downloads & 320% Growth in 2023
> 原文链接：https://victoriametrics.com/blog/momentum-2023/
> 发布日期：2023-11-03

---


## 核心要点

- 因此，我们的企业版产品实现了指数级增长，在过去 12 个月内增长了 320%
- 相比同类技术，这种设计把数据处理与存储所需的能源最多降低了 90%
- VictoriaMetrics 下载量 2.68 亿次（仍在增长）
- 同比（YoY）增长超过 1 亿次
- 获得 12,902 个 GitHub star

## 导读

因此，我们的企业版产品实现了指数级增长，在过去 12 个月内增长了 320%；相比同类技术，这种设计把数据处理与存储所需的能源最多降低了 90%；VictoriaMetrics 下载量 2.68 亿次（仍在增长）。全文分 5 个小节展开。

---

我们很高兴地宣布 2023 年实现了里程碑式的 **320% 增长**！

VictoriaMetrics 是我们的开源 time series 数据库与监控方案，今年下载量已达 **2.68 亿次**（仍在增长），并在 GitHub 上获得了接近 **13,000** 个 star。

## 2023 年势头：数字一览

- 我们的[企业版产品](https://victoriametrics.com/products/enterprise/)增长 **320%**
- VictoriaMetrics 下载量 **2.68 亿次**（仍在增长）
- 同比（YoY）增长超过 **1 亿次**
- **23** 个公开仓库
- **3,057** 位参与者
- 获得 **12,902** 个 GitHub star

一些全球最大的公司现在已是我们这个简单、可靠且成本高效的监控方案的客户与用户，包括 [Grammarly](https://www.grammarly.com/blog/engineering/monitoring-with-victoriametrics/)、[Criteo](https://medium.com/criteo-engineering/victoriametrics-a-prometheus-remote-storage-solution-57081a3d8e61)、Adidas、[CERN](https://www.theregister.com/2023/09/18/lhc_infrastructure_monitoring/)、[Roblox](https://www.datanami.com/2023/05/30/why-roblox-picked-victoriametrics-for-observability-data-overhaul/) 与 Wix。因此，我们的[企业版产品](https://victoriametrics.com/products/enterprise/)实现了指数级增长，在过去 12 个月内增长了 **320%**。

我们将在 12 月 14 日今年的最后一场 meetup 上谈论本年度的成就，并[庆祝我们的五周年](https://www.youtube.com/@victoriametrics/streams)——[欢迎加入](https://www.youtube.com/@victoriametrics/streams)与我们一同庆祝！

## 市场上成本最高效的产品

企业之所以涌向 VictoriaMetrics，是因为它运维简单且数据存储能力出众，使其远比竞品更具成本效益。相比同类技术，这种设计把数据处理与存储所需的能源最多降低了 **90%**。相比同时代方案，它使用的 CPU、RAM 与存储空间显著更少，从而为 [Grammarly 这样的客户带来最高 10 倍的成本节省](https://www.grammarly.com/blog/engineering/monitoring-with-victoriametrics/)。

## 为 VictoriaLogs 让路

今年团队的一个里程碑是推出了 [VictoriaLogs](https://victoriametrics.com/products/victorialogs/)，它建立在自 VictoriaMetrics 创立以来一直驱动我们的同一套原则之上：简单、可靠、成本高效。早期反馈显示，**VictoriaLogs 比其他开源日志方案便宜最多 30 倍**，相比同类生产负载**所需 RAM 少最多 30 倍、磁盘空间少最多 15 倍**。

预计 VictoriaLogs 在发布六个月后、即今年年底前下载量将突破 **10,000 次**。

我们的联合创始人兼工程师 Roman Khavronenko 表示：「团队对今年的进展和收到的反馈感到非常兴奋，但这不会止步。我们很期待看到我们的创新与产品开发在 2024 年会把我们带向何方。」

> 💡 **译注**：这篇是典型的「年度势头」公关稿，读的时候要区分两类数字：**累计量**（2.68 亿次下载、12,902 star）与**同比增速**（YoY 增长超过 1 亿次、企业版增长 320%）。累计量只说明装机基数大，增速才说明当年势头。另外注意「下载量」在这个生态里是个很宽松的口径——包含容器镜像拉取、二进制下载、Go module 拉取等，不等于活跃部署数，所以 VictoriaMetrics 同时会给出「参与人数 3,057」这类更接近真实活跃用户的口径。原文末尾的 About 段落仍写着「100+ million downloads」，是模板文案未同步更新导致的数字不一致，译文按原文保留。

下图示意 2023 年几个核心指标的口径关系：

```
   ① 累计量（存量口径）
   ┌──────────────────────────────────────────────────────────────┐
   │  下载量 2.68 亿次 ═══════════════════════════════════════▶    │
   │  GitHub star 12,902 · 公开仓库 23 个 · 参与者 3,057          │
   │  ※ 累计量说明「装机基数大」，不说明当年势头                  │
   └──────────────────────────────────────────────────────────────┘
                              │
                              │ 只有同比才有意义
                              ▼
   ② 增速（流量口径）
   ┌──────────────────────────────────────────────────────────────┐
   │  下载量 YoY +1 亿次以上                                      │
   │  企业版收入/客户数 YoY +320%                                 │
   │  ※ 增速说明「势头」，是这篇公告真正想传达的指标              │
   └──────────────────────────────────────────────────────────────┘
                              │
                              ▼
   ③ 成本效率（差异化口径）
   ┌──────────────────────────────────────────────────────────────┐
   │  vs 同类方案：CPU/RAM/磁盘 显著更少 → 能耗最多 -90%          │
   │  客户实证：Grammarly 最高 10x 成本节省                       │
   │  VictoriaLogs：便宜最多 30x，RAM -30x，磁盘 -15x             │
   └──────────────────────────────────────────────────────────────┘
```

## 扩充团队以应对需求

为满足用户与客户快速增长的需求，我们正在扩充产品团队。

VictoriaMetrics 欢迎 [Ivan Yatskevich](https://www.linkedin.com/in/yatskevich/) 加入，他在工程领域有超过 16 年经验，将领导其最畅销的托管监控方案 Managed VictoriaMetrics 的开发。

[Fedir Navruzov](https://www.linkedin.com/in/frednavruzov/) 拥有 12 年分析经验，其中包括近期担任 Data Science Lead 的职位，他加入 VictoriaMetrics 开发新的、即将推出的 VictoriaMetrics Anomaly Detection。它将与其他 VictoriaMetrics 组件无缝集成，为监控与可观测性需求提供完整的端到端方案。

感谢阅读，如有任何问题或反馈，请在下方留言！

## 关于 VictoriaMetrics

[VictoriaMetrics](/) 创立于乌克兰基辅，现在由美国团队全球领导并将总部设在美国，是开源 time series 数据库监控这一类别中的 scaleup 领导者。VictoriaMetrics 管理团队此前在 Google、Lyft 与 Cloudflare 有成功职业经历，聚在一起为了解决他们自己遇到的、围绕超大规模且持续变化的数据类型的难题。VictoriaMetrics 现在拥有超过 1 亿次下载，客户包括 Adidas、Grammarly 与 Wix。

更多信息，请访问 [https://victoriametrics.com](/)。

下图示意今年产品线与团队的变化：

```
   ┌──────────────────────────────────────────────────────────────────┐
   │  VictoriaMetrics 产品线（2023 →）                                │
   ├──────────────────────────────────────────────────────────────────┤
   │                                                                  │
   │  VictoriaMetrics (TSDB)          ← 核心，已成熟                  │
   │       │                                                          │
   │       ├── VictoriaLogs           ← 2023 新推出，年底预计 1 万下载│
   │       │                                                          │
   │       ├── Managed VictoriaMetrics ← Ivan Yatskevich 领导开发     │
   │       │                                                          │
   │       └── Anomaly Detection      ← Fedir Navruzov 领导开发       │
   │              （2023-10 发布手册第 1、2 章，产品即将推出）        │
   │                                                                  │
   └──────────────────────────────────────────────────────────────────┘
       原则不变：简单（simplicity）· 可靠（reliability）· 成本高效
```

---

感谢阅读，如有任何问题或反馈，请在下方留言！

---

## 总结

**关键结论**

- 因此，我们的企业版产品实现了指数级增长，在过去 12 个月内增长了 320%
- 相比同类技术，这种设计把数据处理与存储所需的能源最多降低了 90%
- VictoriaMetrics 下载量 2.68 亿次（仍在增长）

**行文脉络**

- 2023 年势头：数字一览
- 市场上成本最高效的产品
- 为 VictoriaLogs 让路
- 扩充团队以应对需求
- 关于 VictoriaMetrics

*（本段由正文结构与核心要点自动整理。）*

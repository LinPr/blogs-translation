# VictoriaMetrics 助力 IHI Terrasun 在拉斯维加斯 12 亿美元清洁能源项目中大获成功

> 原文标题：VictoriaMetrics helps IHI Terrasun Win Big in Vegas on $1.2B Clean Energy Project
> 原文链接：https://victoriametrics.com/blog/victoriametrics-helps-ihi-terrasun-win-big-in-vegas-on-1.2b-clean-energy-project/
> 发布日期：2024-12-18

---


## 核心要点

- Gemini Solar + Storage 项目占地不到 5,000 英亩，旨在用电高峰时段为内华达州最多 10% 的电力需求提供清洁能源
- IHI Corporation 成立于 1853 年，在能源管理与电力服务方面拥有数十年经验
- 经过仔细评估与市场调研，选择 VictoriaMetrics 企业版 成为显而易见的选择
- VictoriaMetrics 企业版 先进的架构与强大的特性，使其成为 Gemini 这类大型项目的理想方案，原因有四
- 凭借对创新与客户满意度的承诺，VictoriaMetrics 已做好充分准备，支持 IHI Terrasun 的储能项目，并为更可持续的未来贡献力量

## 导读

我们很高兴地宣布，开源 time-series 数据库与监控解决方案 VictoriaMetrics 与领先的储能系统集成商 [IHI Terrasun Solutions](https://www.ihiterrasun.com/) 已在北美最大的清洁能源项目之一上展开合作！（全文分 4 个小节展开。）

---

[Gemini Solar + Storage](https://www.primergygemini.com/) 项目占地不到 5,000 英亩，旨在用电高峰时段为内华达州最多 10% 的电力需求提供清洁能源。

VictoriaMetrics 先进的开源数据库与监控解决方案在优化超过 180 万个太阳能组件的发电输出、以及维护[其 1.4 GWh 储能系统（全球最大储能系统之一）](https://www.energy-storage.news/contractors-1416mwh-bess-colocated-gemini-project-in-nevada/)的电池健康方面，发挥着关键作用。

![](https://victoriametrics.com/blog/victoriametrics-helps-ihi-terrasun-win-big-in-vegas-on-clean-energy-project/Gemini.webp)

> 💡 **译注**：储能 + 光伏这类工业场景产生的监控数据属于典型的 high cardinality 遥测：每块组件、每组电池簇、每个逆变器都带有一整套 label，产生的 time series 数量可达每秒数百万条。传统 TSDB 在这种写入压力下容易膨胀甚至崩溃，而这正是 VictoriaMetrics 强调「高基数、高写入吞吐、低成本长期存储」的用武之地。

## 企业版成为首选的数据管理方案

为了有效管理 Gemini 的太阳能板与电池储能系统所产生的海量数据，IHI Terrasun 需要一套能以极高准确度和效率处理每秒数百万条指标（metric）的方案。传统的数据处理系统无法随数据需求增长而扩展，因此 IHI Terrasun 的数据科学与数据管理团队转而寻求更先进的方案。经过仔细评估与市场调研，选择 [VictoriaMetrics 企业版](https://victoriametrics.com/products/enterprise/) 成为显而易见的选择。

*「VictoriaMetrics 是 Gemini 项目数据管理不可或缺的一部分，也是 IHI Terrasun 数据采集与管理系统的骨干。该平台轻松处理超大规模数据集的能力非常宝贵。」*——**IHI Terrasun 项目与产品工程高级副总裁 Larry Kane** 解释道。*「我们用这些数据生成运维洞察，用于维护与优化，这对项目的健康至关重要。VictoriaMetrics 团队的机智与快速响应，使他们成为这项技术挑战性事业中的优秀伙伴。」*

下图示意该项目的数据链路：

```
   ┌──────────────┐   ┌──────────────┐
   │ 180 万+ 光伏  │   │ 1.4 GWh 电池  │
   │   组件       │   │   储能系统    │
   └──────┬───────┘   └──────┬───────┘
          │                  │
          └────────┬─────────┘
                   ▼
        ┌──────────────────────┐
        │ IHI Terrasun 数据采集 │
        │ 与管理平台            │
        └──────────┬───────────┘
                   │  每秒数百万条 metric
                   ▼
        ┌──────────────────────┐        ┌─────────────────────┐
        │ VictoriaMetrics      │───────▶│ Assured Insights™   │
        │ Enterprise           │        │ 实时仪表盘 / 监控     │
        │ (长期存储 + 查询)      │        └──────────┬──────────┘
        └──────────────────────┘                   │
                                                   ▼
                                        ┌─────────────────────┐
                                        │ Field Services 团队  │
                                        │ 维护与优化决策        │
                                        └─────────────────────┘
```

## 稳定可靠、高性价比的实时可扩展性

[VictoriaMetrics 企业版](https://victoriametrics.com/products/enterprise/) 先进的架构与强大的特性，使其成为 Gemini 这类大型项目的理想方案，原因有四：

- **可扩展性（Scalability）**：VictoriaMetrics 能在不牺牲性能的前提下处理数百万个数据点，确保 Gemini 的运营保持高效可靠。
- **实时洞察（Real-time Insights）**：该平台为 IHI Terrasun 的实时 Assured Insights™ 仪表盘与电池健康、电网稳定性监控提供数据，让 IHI Terrasun 专职的 Field Services 团队能够做出明智决策并优化现场运维。
- **可靠性（Reliability）**：该方案的高可靠性确保来自关键系统的数据完整性，即使在最苛刻的条件下也是如此。
- **成本效益（Cost-Effectiveness）**：VictoriaMetrics 为大规模数据流提供了可扩展且高性价比的方案，成为 IHI Terrasun Assured Insights™ 平台的宝贵资产。

*「很高兴看到 VictoriaMetrics 在过去六年里帮助 IHI Terrasun 的储能业务不断成长。我们致力于打造高效、可扩展的解决方案，这一直是 VictoriaMetrics 使命的核心，而如果没有 IHI Terrasun 对我们企业版产品的宝贵反馈，我们也无法取得这样的成功。」*——**VictoriaMetrics 联合创始人 Artem Navoiev** 表示。*「在打破高温纪录已成新常态的当下，我很高兴有 Gemini 这样的项目存在，而 VictoriaMetrics 能为其提供支持。如果我能帮助减少 CO2 排放，那就是在带来改变。这对 IHI Terrasun、VictoriaMetrics、Gemini 项目，乃至最终对地球而言，是三赢。」*

## 清洁能源的光明未来

随着 Gemini 项目在 IHI Terrasun 的管理下持续发电，VictoriaMetrics 将继续是其成功的关键组成部分。凭借对创新与客户满意度的承诺，VictoriaMetrics 已做好充分准备，支持 IHI Terrasun 的储能项目，并为更可持续的未来贡献力量。

## VictoriaMetrics 企业版

想开始使用 VictoriaMetrics 企业版，可在此申请免费试用：
[https://victoriametrics.com/products/enterprise/trial/](https://victoriametrics.com/products/enterprise/trial/)

**关于 VictoriaMetrics**

VictoriaMetrics 创立于乌克兰基辅，现由美国团队全球领导并将总部设于美国，是开源 time-series 数据库监控领域的规模化领军者。[VictoriaMetrics](/) 管理团队曾在 Google、Lyft 和 Cloudflare 拥有成功的职业经历，随后聚在一起，解决他们自己曾遇到的、围绕超大规模且不断变化的数据类型的难题。

VictoriaMetrics 还拥有 VictoriaLogs，为承压中的团队提供对复杂系统及其交互的增强可观测性，下载量超过 6.5 亿次，客户包括 Adidas、Grammarly 和 Wix。

欲了解更多信息，请访问 [https://victoriametrics.com](/)

**关于 IHI Terrasun Solutions**

[IHI Terrasun Solutions](https://www.ihiterrasun.com/) 为储能项目提供硬件集成、软件与服务。公司自研的设计软件与控制平台可优化项目容量规划、控制与监控功能以及预测性服务，以确保高可靠性、高性能与高效率。

IHI Terrasun Solutions 是 IHI Corporation 的子公司，后者是一家总部位于日本的跨国公司。IHI Corporation 成立于 1853 年，在能源管理与电力服务方面拥有数十年经验。

欲了解更多信息，请访问 [www.ihiterrasun.com](http://www.ihiterrasun.com/) 或在 [LinkedIn](https://linkedin.com/company/ihiterrasun) 上找到我们。

- [clean energy](https://victoriametrics.com/blog/tags/clean-energy/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [timeseries](https://victoriametrics.com/blog/tags/timeseries/)
- [database](https://victoriametrics.com/blog/tags/database/)
- [data management](https://victoriametrics.com/blog/tags/data-management/)
- [energy storage](https://victoriametrics.com/blog/tags/energy-storage/)
- [ihi terrasun](https://victoriametrics.com/blog/tags/ihi-terrasun/)
- [gemini solar](https://victoriametrics.com/blog/tags/gemini-solar/)

---

## 总结

**关键结论**

- Gemini Solar + Storage 项目占地不到 5,000 英亩，旨在用电高峰时段为内华达州最多 10% 的电力需求提供清洁能源
- IHI Corporation 成立于 1853 年，在能源管理与电力服务方面拥有数十年经验
- 经过仔细评估与市场调研，选择 VictoriaMetrics 企业版 成为显而易见的选择

**行文脉络**

- 企业版成为首选的数据管理方案
- 稳定可靠、高性价比的实时可扩展性
- 清洁能源的光明未来
- VictoriaMetrics 企业版

*（本段由正文结构与核心要点自动整理。）*

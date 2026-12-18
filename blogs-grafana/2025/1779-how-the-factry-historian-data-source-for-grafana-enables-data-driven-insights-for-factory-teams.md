# Grafana 的 Factry Historian 数据源如何为工厂团队带来数据驱动的洞察

> 原文标题：How the Factry Historian data source for Grafana enables data-driven insights for factory teams
> 原文链接：https://grafana.com/blog/how-the-factry-historian-data-source-for-grafana-enables-data-driven-insights-for-factory-teams/
> 发布日期：2025-06-21

---


## 核心要点

- 该公司有强大的全球布局，服务 145 个国家的 680 个客户，并在全球设有 12 个销售办事处
- "早期数据显示有一台烤箱的消耗比预期多 40%
- 层级浏览。类似 ISA88/95 的设备模型，用结构化树形结构浏览数据，而不是背 tag 名
- 例如，如果你的传感器以 °C 测量温度，系统还能提供关联的最小/最大值（如 0 °C – 250 °C）和 HI/LO 边界
- 下图示意 ISA88/95 资产层级如何映射到 Grafana 的浏览与变量

## 导读

*Frederik Van Leeckwyck 是 Factry 的联合创始人兼 CRO。他负责 go-to-market 活动，并确保其软件方案贴合真实的工厂需求。他热爱开放技术，相信应当让工厂里的每个人都能获得数据驱动的洞察。*（全文分 5 个小节展开。）

---

今天的工厂往往**过程数据丰富，但洞察贫乏**。尽管成千上万台机器持续产生海量时间序列数据，其中大部分仍被锁住，只有技术专家能访问。操作员、工程师和决策者在需要时都难以取出想要的信息。

本文会探讨 [Grafana 的 Factry Historian 数据源插件](https://grafana.com/grafana/plugins/factry-historian-datasource/?pg=blog&plcmt=body-txt)如何应对这一挑战。通过为 Grafana 扩展工业数据能力，工厂可以把原始传感器数据变成清晰的可视化洞察。

"由 Factry Historian 的 Grafana 数据源插件驱动的模板化 dashboard，让我们能精简运营，"Agristo 的数据工程师 Baptist Berlamont 说。Agristo 是一家专营冷冻马铃薯产品生产与分销的公司。"我们现在能即时追踪各设备上的批次表现，节省时间并推动更聪明的数据驱动决策。"

继续阅读，了解 Grafana 与 Factry Historian 如何实现从车间到董事会的无缝数据访问与分析，以及你今天就能如何开始使用这个数据源。

## Factry Historian + Grafana：打开数据驱动的洞察

工业企业，尤其是流程工业，依赖由 [PLC](https://en.wikipedia.org/wiki/Programmable_logic_controller) 与 [SCADA](https://en.wikipedia.org/wiki/SCADA) 系统控制、带仪表的生产过程。这些系统从数万个传感器产生海量时间序列数据，持续监控工艺状态。然而，把这些数据变成可行动的洞察仍是一大障碍。

传统上，访问与分析生产数据仅限于少数工程师，使用被厂商锁定的 historian 软件。Historian 是一类专用数据库，用来采集、存储和检索工业过程的时间序列数据。它们针对高速数据记录做了优化，常用于追踪随时间变化的传感器值、机器状态及其它关键指标。

由于这些系统的复杂性与许可限制，非技术用户（如工艺工程师、操作员、质量团队）往往无法直接访问数据，限制了他们的决策能力。

在 [Factry](https://www.factry.io/)，我们构建以易用性为核心的现代 historian 软件。通过使用开源组件，我们创造灵活、厂商中立的方案，直观到任何人都能用，无需深厚技术技能。我们的目标是让工厂里的每个角色——从操作员到董事会——都能获得可视化的过程洞察。要让更多人参与推动工艺改进、解决运营挑战，就必须让更多人（包括没有技术专长的人）拿到访问权。

多年来，Factry [一直坚定倡导](https://coussej.github.io/2016/04/18/Building-An-Open-Source-Process-Historian/)在工业环境中使用 Grafana。由于 Grafana 对时间序列可视化支持出色，它是分析海量运营数据的自然选择。

## 挑战：简化时间序列数据的探索

解锁过程数据是一件事，理解它是另一件事。由于许多 historian 系统和数据库中数据的组织方式，工业团队在高效检索时间序列数据并赋予其语境方面常常遇到困难。

工厂中处理时间序列数据的常见挑战包括：

- **扁平的数据结构**让人难以在成千上万个采集值中定位相关指标。
- **时序数据库中基于 tag 的组织方式**可能引入连续性问题，例如资产结构变化时时间序列断裂。
- **默认查询行为**可能带来误导结果，例如把多个传感器的数据一起做平均而不是只取一个。
- **复杂的查询语言**（如 Flux 或 SQL）对缺乏编程技能的工厂用户来说过于沉重。

此外，对工业重度用户而言，仅仅存储与可视化时间序列数据还不够。他们还需要：

- **层级浏览**。类似 [ISA88/95](https://www.isa.org/standards-and-publications/isa-standards/isa-88-standards) 的设备模型，用结构化树形结构浏览数据，而不是背 tag 名。
- **自动化元数据处理**。自动加载计量单位、缩放比例和 HI/LO 边界，让数据的展示有意义。
- **高级事件叠加**。能把生产事件叠加在时间序列数据之上，从而做更深入的工艺分析。

## 方案：Grafana 的 Factry Historian 数据源

为应对这些挑战，Factry 构建了 Grafana 的 Factry Historian 数据源插件。

通过在工业环境中把 [Factry Historian](https://www.factry.io/historian/) 与 Grafana 的功能结合起来，该数据源为技术与非技术用户都提供了直观的方式来探索和分析数据。

用户既能享受 Grafana 强大的可视化能力，又**叠加了行业特定需求**以反映真实的工厂运营。

该数据源提供以下特性，简化团队与过程数据的交互、降低复杂度，并让更多用户获得洞察。

### 1. 按资产结构浏览测量项

由于 Factry Historian 中的数据按资产层级组织，Grafana 用户可以快速浏览该结构找到相关数据，而不必记住复杂的 tag 名。例如在下面的截图中，我们按 **Enterprise** > **Site** > **Area** > **Equipment** > **Tag** 浏览资产层级。

由于**计量单位（Units of Measurement）**在 Factry Historian 中已配置好，它们会自动加载进 Grafana。例如，如果你的传感器以 °C 测量温度，系统还能提供关联的**最小/最大值**（如 0 °C – 250 °C）和 **HI/LO 边界**。这样你就能轻松在 Grafana 中配置对你的工艺有意义的阈值。

### 2. 用 Grafana 变量让 dashboard 可复用

[Dashboard 变量](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=how-the-factry-historian-data-source-for-grafana-enables-data-driven-insights-for-factory-teams&plcmt=in-text)是 Grafana 一个强大的特性，在工业场景中尤其如此。生产公司常有多个相似的生产线或反应釜，希望以一致方式跟进它们。借助 Grafana 变量，你可以只建一次 dashboard，然后复用于不同设备。

Grafana 的 Factry Historian 数据源支持对应不同 Factry Historian 元素的变量：

- **Asset**：从已配置的资产结构中选择父资产。
- **Asset Property**：假设每个反应釜有"Temperature"、"Pressure"、"Energy use"等属性，这些会出现在下拉框中。
- **Event Type**：如果 Factry Historian 配置了检测批次与停机事件，这些事件类型会出现在下拉框中。
- **Event Type Property**：对每个批次，你可能存了 batchID、recipe、yeast strain——这些属性会加载进下拉框。
- **Measurement**：从 Factry Historian 生成可过滤的测量项列表。
- **Database**：如果有多个时序数据库在使用（例如跨不同站点），你可以过滤或选择要查询哪个数据库。

### 3. 添加 annotation 获得快速视觉总览

Annotation 让你以线或区域的形式把语境信息放到 Grafana 图表上。这使你能快速把生产事件与工艺趋势关联起来，加速根因分析。

在工业应用中，你可能会有：

- 一个想用故障原因高亮出来的**停机事件**，或
- 一个用 batchID 或 recipe 标注的**批次生产周期**。

使用 Factry Historian 数据源插件，用户可以快速选择一个事件（例如停机事件）并取出它的 batchID 或 recipe 字段。随后这些会直接作为 annotation 显示在 Grafana 的时间序列趋势图上。

## 成功案例：Agristo 的自助式分析

[Agristo](https://agristo.com/) 成立于比利时，专营冷冻马铃薯产品的生产与分销。该公司有强大的全球布局，服务 145 个国家的 680 个客户，并在全球设有 12 个销售办事处。

在使用 Factry Historian 和 Grafana 之前，工程师及其它相关人员若没有 OT 与 IT 支持，很难访问过程数据。现在，Agristo 使用 Grafana 的 Factry Historian 数据源，轻松构建、维护和部署标准化的临时 dashboard。

"为了调查一次漏油，我很快建了一个监控罐体和烤箱油位的 dashboard，"Agristo 的工艺工程师 Nathan Van der Eecken 说。"早期数据显示有一台烤箱的消耗比预期多 40%。持续追踪这将有助于定位问题根源。"

用户现在可以独立访问数据，让关键生产数据到达每个需要它的人手里，无需查询构建器或编辑器。

"有了 Factry Historian 和 Grafana，人们能接触数据、理解它的含义，并采取行动改进运营，"Van der Eecken 说。"这不仅是监控工艺，而是建立一种学习与改进的文化。"

Agristo 高度重视可持续性、创新与运营卓越，其对 Factry Historian 和 Grafana 的运用帮助他们优化了生产工艺、提升了效率并简化了故障排查。

"通过在 Grafana 中把批次叠加变得简单直接，该插件让我们能把质量数据与时间序列数据关联起来，"Agristo 的数据工程师 Baptist Berlamont 说。"它已成为我们排查故障和改进运营不可或缺的工具。"

## 收尾与下一步

通过把 Grafana 强大的可视化平台与 Factry Historian 的工业数据能力结合起来，制造商获得了一个易于上手、灵活且可扩展的过程数据分析方案。

使用 Factry 的 Grafana 数据源插件，你可以获得以下特性，把原始数据变成有意义的洞察：

- 结构化的资产浏览，免除背 tag 名的负担。
- 可复用的 dashboard，减少搭建时间并统一性能监控。
- 事件叠加，为更好的决策提供实时语境。

想进一步了解 Grafana 的 Factry Historian 数据源插件，请查看这个[概览页面](https://grafana.com/grafana/plugins/factry-historian-datasource/?pg=how-the-factry-historian-data-source-for-grafana-enables-data-driven-insights-for-factory-teams&plcmt=in-text)。你也可以查看这个 [GitHub 仓库](https://github.com/factrylabs/historian)来了解并上手 Factry Historian——其中包含可直接使用的 Docker Compose 配置和有用的上手文档。

---

下图示意 ISA88/95 资产层级如何映射到 Grafana 的浏览与变量：

```
 Factry Historian（资产层级）              Grafana（浏览与变量）
 ┌──────────────────────────────┐          ┌──────────────────────────┐
 │ Enterprise（企业）            │          │ 变量：Asset              │
 │  └─ Site（站点）              │  ──────▶ │   └─ 选父资产            │
 │      └─ Area（区域）          │          └──────────────────────────┘
 │          └─ Equipment（设备） │          ┌──────────────────────────┐
 │              └─ Tag（测点）   │  ──────▶ │ 变量：Asset Property     │
 └──────────────────────────────┘          │   Temperature/Pressure   │
                                           │   Energy use             │
 每个 Tag 自带元数据：                      └──────────────────────────┘
 · Unit of Measurement（°C）               ┌──────────────────────────┐
 · Min / Max（0–250）             ──────▶ │ 自动加载为阈值 / 单位     │
 · HI / LO 边界                            └──────────────────────────┘

 事件（Event）                            ┌──────────────────────────┐
 · 停机事件（含 failure reason）  ──────▶ │ Annotation（线 / 区域）   │
 · 批次周期（含 batchID、recipe）          │ 叠加在时间序列趋势上      │
 └──────────────────────────┘
```

> 💡 **译注**：**Historian** 是工业领域特有的概念，普通可观测性读者容易误解。它不是通用时序数据库，而是专为工业过程设计的"过程历史库"：除了数值，还要存质量码（good/bad/uncertain）、采集时间与设备时间的差异、以及设备层级关系。所以它和 Prometheus 那类以 label 为核心的时序库在数据模型上并不相同——本文讲的"基于 tag 组织导致时序断裂"正是这个差异带来的后果。

> 💡 **译注**："资产结构变化时时间序列断裂"是个很具体的问题：假设你把 `Reactor-01.Temperature` 这个 tag 重命名成 `R01.Temp`，那么历史数据仍挂在旧 tag 名下，新数据挂在新 tag 名下——从 Grafana 看就是一条曲线突然断成两段。ISA88/95 的层级模型通过**稳定的资产 ID + 可变的名字**来避免这个问题，查询按 ID 走，显示按名字走。

> 💡 **译注**："默认查询行为可能误导"这一条直击要害：在多传感器场景下，如果不指定具体测点而直接查询某个聚合，后端可能返回所有传感器的平均值——一条看起来正常、实际毫无物理意义的曲线。这是工业数据分析中最常见的静默错误之一。

> 💡 **译注**：变量里的 **Measurement** 与 **Asset Property** 是两个层次：前者回答"我要看哪条时间序列"（具体的测点），后者回答"这个设备的哪个属性"（抽象的字段）。分两层的好处是 dashboard 模板可以先按设备属性设计版式，再让用户运行时选择具体测点——这样同一个 dashboard 能给多个反应釜复用。

---

## 总结

**关键结论**

- 该公司有强大的全球布局，服务 145 个国家的 680 个客户，并在全球设有 12 个销售办事处
- "早期数据显示有一台烤箱的消耗比预期多 40%
- 层级浏览。类似 ISA88/95 的设备模型，用结构化树形结构浏览数据，而不是背 tag 名

**行文脉络**

- Factry Historian + Grafana：打开数据驱动的洞察
- 挑战：简化时间序列数据的探索
- 方案：Grafana 的 Factry Historian 数据源
- 成功案例：Agristo 的自助式分析
- 收尾与下一步

*（本段由正文结构与核心要点自动整理。）*

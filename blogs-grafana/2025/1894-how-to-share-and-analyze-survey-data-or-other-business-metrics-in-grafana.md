# 如何在 Grafana 中共享并分析调研数据（或其他业务指标）

> 原文标题：How to share and analyze survey data (or other business metrics) in Grafana
> 原文链接：https://grafana.com/blog/how-to-share-and-analyze-survey-data-or-other-business-metrics-in-grafana/
> 发布日期：2025-12-19

---


## 核心要点

- 就在我们完成这个项目时，Grafana 12 引入了 SQL expressions
- GroupToMatrix 0 special value： 需要它在某种组合为空时仍能创建透视表
- 250 多份回复，表单直接嵌在我们的网站上
- 由于 Google Forms 输出的数据格式允许同一行同一列出现多个值，所以需要一些处理
- 不过别担心，我们从中学到了东西，并在开源代码里做了一些修复

## 导读

就在我们完成这个项目时，Grafana 12 引入了 SQL expressions；GroupToMatrix 0 special value： 需要它在某种组合为空时仍能创建透视表；250 多份回复，表单直接嵌在我们的网站上。全文分 1 个小节展开。

---

## 我们是如何采集数据的

我们用 Google Forms 收集了 1,250 多份回复，表单直接嵌在我们的网站上。它简单却有效，而且把所有数据都放在一个 Google Sheet 里给你。

> **注：** Google Forms 适合简单调研，但有局限。例如，你无法添加多语言、无法对答案做堆叠排序、也无法添加多部分的条件问题。我们最新一次调研换了更强大的工具，它同样以表格形式呈现数据。

为了处理这些数据，我们需要把它带进 Grafana。为此我们试了几种方案：

- 使用 [Google Sheets 数据源](https://grafana.com/grafana/plugins/grafana-googlesheets-datasource/?pg=blog&plcmt=body-txt)
- 以 CSV 形式直接导入仪表盘
- 使用 BigQuery

最初的探索是用 Google Sheets 数据源加 transformations 完成的。由于 Google Forms 输出的数据格式允许同一行同一列出现多个值，所以需要一些处理。不同的可视化还需要数据的细微变体才能正确显示。在尝试过程中，我们遇到了一些 transformations 的短板。不过别担心，我们从中学到了东西，并在开源代码里做了一些修复：

- **[Extract fields comma delimiter](https://github.com/grafana/grafana/pull/97340)：** 需要它把多选题答案提取到各自字段。
- **[GroupToMatrix 0 special value](https://github.com/grafana/grafana/pull/97642)：** 需要它在某种组合为空时仍能创建透视表。

在这个探索阶段，我们意识到如果只用 transformations，自由文本答案会带来问题。所以我们决定对数据做一些预处理，把所有答案抽取到各自列中，并手工处理"其他"类答案。

这虽然消除了我们对一部分初始 transformations 的需求，但我们仍然需要转换数据。然而，做多层级的数据转换很笨重。

为了简化这个做法，我们把 Google Sheet 导入 BigQuery，这样就能用 SQL 做转换。事实证明 LLM 对 SQL 有很好的知识，即便你没多少经验也能轻松写出来。此外，由于数据是静态的，我们可以利用 [BigQuery 数据源的重度缓存](https://grafana.com/docs/grafana/latest/administration/data-source-management/?pg=blog&plcmt=body-txt#query-and-resource-caching)。

- **经验教训：** Transformations 作为最后一步很棒，但不适合承担多组转换

下图示意这条数据处理链路的演进：

```
  方案 A（初期）：Google Sheets ──▶ Transformations ──▶ Panel
                   问题：多层级转换笨重、自由文本难处理

  方案 B（最终）：Google Sheets ──▶ BigQuery ──▶ SQL 转换 ──▶ Panel
                   好处：SQL 表达力强、静态数据可重度缓存
```

把"转换逻辑"从面板层的 transformations 移到数据层的 SQL，是让复杂度可控的关键一步。

### SQL expressions

就在我们完成这个项目时，Grafana 12 引入了 SQL expressions。虽然当时这个功能对我们不可用，但它可能是你数据可视化项目的一个选项。[SQL expressions](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/sql-expressions/?pg=blog&plcmt=body-txt) 让你能操作并组合来自不同数据源的数据——Prometheus、MySQL、BigQuery、Grafana Loki、Google Sheets 等等——就像它们是同一个 MySQL 数据库中的表。

正如[最近一篇介绍这个新功能的博客](https://grafana.com/blog/2025/10/30/sql-expressions-in-grafana-combine-and-manipulate-data-from-multiple-sources/?pg=how-to-share-and-analyze-survey-data-or-other-business-metrics-in-grafana&plcmt=in-text)所说，SQL expressions 最简单的用法是从单一数据源取数据——在这里是表格数据——并把它当作一张表来对待。你可以用这个功能做各种有趣的事，但就本用例而言，它主要能帮助你对数据做聚合与过滤。你可以在[我们的文档](https://grafana.com/docs/grafana/latest/visualizations/panels-visualizations/query-transform-data/sql-expressions/?pg=blog&plcmt=body-txt#create-sql-expressions)中进一步了解如何创建 SQL expressions。

> 💡 **译注**：Grafana 的 transformations 是面板层的前端数据加工，链路是"查询结果 → 逐级变换 → 可视化"，适合少量、单步清洗；一旦步骤堆叠到多级（尤其涉及展开多值单元格、分组透视），维护成本会快速上升。把这类逻辑下沉到 SQL（在 BigQuery 里做）或使用 SQL expressions（在 Grafana 里用 go-mysql-server 做），能把复杂变换从"面板配置"转成"可读、可测试的查询语句"。

---

## 总结

**关键结论**

- 就在我们完成这个项目时，Grafana 12 引入了 SQL expressions
- GroupToMatrix 0 special value： 需要它在某种组合为空时仍能创建透视表
- 250 多份回复，表单直接嵌在我们的网站上

**行文脉络**

- 我们是如何采集数据的

*（本段由正文结构与核心要点自动整理。）*

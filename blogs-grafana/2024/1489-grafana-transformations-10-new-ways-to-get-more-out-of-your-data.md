# Grafana transformations：更充分利用数据的 10 种新方式

> 原文标题：Grafana transformations: 10 new ways to get more out of your data
> 原文链接：https://grafana.com/blog/grafana-transformations-10-new-ways-to-get-more-out-of-your-data/
> 发布日期：2024-05-15

---


## 核心要点

- 今天下载 Grafana 11，或注册 Grafana Cloud 体验所有新特性——它提供真正有用的 Cloud Free 套餐，以及适配各种用例的方案
- Grafana 11 已正式可用，包含大量新特性，让 Grafana 更易使用、运维与扩展
- 想看所有最新特性的实际效果，请观看我们在 GrafanaCON 2024 的「Grafana 11 Deep Dive」场次，现已可按需观看
- Grafana 11 全部新特性的详尽清单，请查阅我们的 Grafana 文档、Grafana changelog，或我们的新特性文档
- 提升性能。 使用 transformations 可以减少为不同可视化重复获取或计算数据的需求，从而带来性能收益

## 导读

Grafana 的超能力之一，是得益于我们丰富的数据源目录，能把你的所有数据汇聚到同一个平台。（全文分 5 个小节展开。）

---

你常常会希望在一个仪表盘或面板里一起可视化来自不同数据源的信息；或者希望在不改动原始数据源的前提下，对查询返回的数据做进一步加工；又或者因为查询语言的限制拿不到所需格式，需要修改数据。

上述所有场景正是 Grafana transformations 发挥作用的地方——它帮你在可视化之前处理数据，从仪表盘中获得更多洞察。这项能力在从同一个数据源创建并管理多个 Grafana 仪表盘时尤其有用，能提升数据可视化的效率与灵活性。

transformations 的常见用例包括：

- 为清晰起见、或为让各可视化保持一致而修改字段名。
- 基于时间或其他共享字段执行 join，合并来自不同数据源的数据。
- 数学运算，实现跨查询的计算，例如求和、平均、计数。

Grafana transformations 能做的还不止这些：

- **复杂工作流。** transformations 按顺序依次应用，每一步作用于前一步的结果，从而支持复杂的数据处理工作流。
- **调试。** Grafana 提供了工具（以表格查看），用于可视化转换过程中的中间数据状态，帮助识别并修正转换逻辑的问题。
- **提升性能。** 使用 transformations 可以减少为不同可视化重复获取或计算数据的需求，从而带来性能收益。

## Grafana transformations：10 项新改进

在走向 Grafana 11 的过程中，我们做了数十项改动与更新，不仅新增了 transformations，也让你更容易浏览、筛选并挑选出对你期望的结果、你拥有的数据源最有帮助的那些。

### 1. 全新 UI，改善开发者体验

Grafana 支持多种类型的 transformations，让你能过滤、合并、重排格式、重排序与重命名、计算新字段、执行空间操作，甚至创建新的可视化。所有这些可能性一开始会让人有点望而生畏。

这正是 transformation 抽屉（drawer）的用武之地。有了新 UI，你可以：

- 一次看到更多 transformations，帮助你理解各种可能性。你也可以调整抽屉的宽度。
- 根据你需要的动作或结果搜索、筛选 transformations。
- 借助改进过的描述与说明转换性质的图片，理解某个 transformation 具体做什么。
- 清楚识别处于 alpha 或 beta 成熟阶段的 transformations。

此外，Grafana 会检测查询当前返回的数据，并把可能不适合该特定数据的 transformation 条目变灰（静音）。

我们还将[transformation 文档](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt)引入到 Grafana UI 中，方便你随时查阅充分发挥某个 transformation 所需的一切，并在过程中排查问题。

下图示意 transformations 的「链式」处理模型：

```
   查询结果          转换 1          转换 2          转换 3
  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐
  │ 原始数据 │──▶│ 过滤/改名│──▶│ 计算/join│──▶│ 格式化   │
  └──────────┘   └──────────┘   └──────────┘   └────┬─────┘
                                                     ▼
                                            ┌──────────────────┐
                                            │ 可视化 / 告警    │
                                            └──────────────────┘

  每一步都作用于上一步的输出；"View in table" 可查看任一中间状态
```

### 2. 日期与时间格式化

处理日期与时间数据时，不同的时间格式各有其用。借助新的 **Format time** transformation，你可以把任意时间格式转换成 Moment.js 支持的任何其他格式。与 **Group by** transformation 配合使用时，它还可以用来把天、周及其他时间窗口归入同一桶（bucket）。

我们还新增了在使用 **Format time** 与 **Convert field type** transformations 把时间格式化为字符串时手动设置时区的支持。这让你可以相对全球任意时区来格式化时间。

更多内容见 [Format time 文档](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt#format-time)。

### 3. 为表格可视化增加数据层级

**Nested table** transformation 在处理具有层级或分组的数据时特别有用。它让用户能可视化数据内部的关系与层级，也帮助把复杂数据组织成更易消化、更有层次的格式，从而更易分析与解读。

设想你有来自某监控系统的数据，包含 `region`、`server_type` 与 `error_count` 字段。使用 `groupToNestedTable`，你可以按 `region` 与 `server_type` 分组，快速看出错误计数在各 region 的不同服务器上如何分布。

新的 `groupToNestedTable` 功能位于特性开关（feature flag）之后。

### 4. 设置阈值颜色

在使用 **Config from query results** transformation 时，为各个阈值自定义特定颜色的能力，让你对可视化有更强掌控，也能更清晰地理解数据。

想了解更多，请阅读我们的 [Config from query results 文档](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt#config-from-query-results)。

### 5. 为 Filter data by values 加入子串匹配

**Filter data by values** transformation 通过两个新的匹配方式——`Contains substring` 与 `Does not contain substring`——支持对字段值做部分字符串匹配，从而简化数据过滤。

把子串匹配内建到 Filter data by values transformation 后，你可以高效地在大数据集中筛选关键词、产品名或用户 ID，快速而精确地展示相关信息。

### 6. 在 time series 与 state timeline 可视化中绘制枚举值

现在你可以在 time series 与 state timeline 可视化中绘制枚举值（enum value）。当你想可视化某个系统的状态时——例如某个服务的状态或某台设备的健康度——这个特性很有用。例如，你可以用它把服务状态可视化为 ON、STANDBY 或 OFF。要显示枚举值，你可以使用 **Convert field type** transformation。

### 7. transformations 中的仪表盘变量

我们把对仪表盘变量的支持从 **Add field from calculation** transformation 扩展到了以下 transformations：

- Filter by value
- Create heatmap
- Histogram
- Sort by, Limit
- Filter by name
- Join by field

### 8. Add field from calculation transformation 的一元运算

一元运算（unary operation）是 **Add field from calculation** transformation 的一个新模式，让你能对字段应用数学运算，支持以下操作：

- 绝对值（`abs`）——返回给定表达式的绝对值，以正数表示其与零的距离。
- 自然指数（`exp`）——返回 e 的给定表达式次幂。
- 自然对数（`ln`）——返回给定表达式的自然对数。
- 向下取整（`floor`）——返回小于或等于给定表达式的最大整数。
- 向上取整（`ceil`）——返回大于或等于给定表达式的最小整数。

进一步了解 [Add field from calculation transformation](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt#add-field-from-calculation)。

### 9. 格式化字符串字段

借助新的 **Format string** transformation，你可以处理字符串字段以改善其显示方式：

- `Change case` 支持把字符串转换为大写、小写、句子、标题、pascal、camel 或 snake 风格。
- `Trim` 移除字符串首尾的空白字符。
- `Substring` 选取字符串字段的一部分。

`formatStringTransformer` 位于特性开关之后。想了解更多，请阅读 [Format string 文档](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=grafana-transformations-10-new-ways-to-get-more-out-of-your-data&plcmt=in-text#format-string)。

### 10. 对标注（annotation）应用数据转换

数据转换现在也可用于标注数据，因此可以配置诸如 exemplar 在 tooltip 中如何展示之类的事情。

下图示意标注数据进入转换链后影响 tooltip 呈现的路径：

```
  数据源查询 ──▶ 结果集 ──▶ transformations ──▶ 面板渲染
                   │
                   └──▶ annotation 数据 ──▶ transformations ──▶ tooltip 展示
                                                              （如 exemplar 格式）
```

## 进一步了解 Grafana 11

Grafana 11 已正式可用，包含大量新特性，让 Grafana 更易使用、运维与扩展。进一步了解有哪些新东西，包括：

- [如何不写任何 PromQL 也能探索指标](https://grafana.com/blog/2024/05/14/how-to-explore-metrics-without-promql-queries-in-grafana/?pg=grafana-transformations-10-new-ways-to-get-more-out-of-your-data&plcmt=in-text)
- [Grafana Alerting 中用于更快事故响应的最新工具](https://grafana.com/blog/2024/05/14/grafana-alerting-new-tools-to-resolve-incidents-faster-and-avoid-alert-fatigue/?pg=grafana-transformations-10-new-ways-to-get-more-out-of-your-data&plcmt=in-text)
- [Canvas 面板中帮助构建自定义可视化的新特性](https://grafana.com/blog/2024/05/14/canvas-panel-in-grafana-create-custom-visualizations-with-all-the-latest-features/?pg=grafana-transformations-10-new-ways-to-get-more-out-of-your-data&plcmt=in-text)

想看所有最新特性的实际效果，请观看我们在 GrafanaCON 2024 的[「Grafana 11 Deep Dive」](https://grafana.com/about/events/grafanacon/2024/grafana-11-deep-dive/?pg=grafana-transformations-10-new-ways-to-get-more-out-of-your-data&plcmt=in-text)场次，现已可按需观看。

Grafana 11 全部新特性的详尽清单，请查阅我们的 [Grafana 文档](https://grafana.com/docs/grafana/v11.0/?pg=grafana-transformations-10-new-ways-to-get-more-out-of-your-data&plcmt=in-text)、Grafana [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的[新特性文档](https://grafana.com/docs/grafana/v11.0/whatsnew/whats-new-in-v11-0/?pg=blog&plcmt=body-txt)。

## 升级到 Grafana 11

[今天下载 Grafana 11](https://grafana.com/grafana/download/11.0.0?pg=blog&plcmt=body-txt)，或注册 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 体验所有新特性——它提供真正有用的 Cloud Free 套餐，以及适配各种用例的方案。今天就注册一个[免费的 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt) 账号吧。

我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt)也为希望从更早版本升级的用户提供了分步说明，以确保平滑过渡。

## 加入 Grafana Labs 社区

我们[欢迎你对 Canvas 的任何反馈](https://github.com/grafana/grafana/issues/new?assignees=&labels=&projects=&template=1-feature_requests.md&labels=area/panel/canvas)，也期待与社区在未来开发中合作。想了解 Canvas 的起源？看看[我们最初那篇 Canvas 面板博客](https://grafana.com/blog/2023/05/11/use-canvas-panels-to-customize-visualizations-in-grafana/?pg=grafana-transformations-10-new-ways-to-get-more-out-of-your-data&plcmt=in-text)。

我们也邀请你参与 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)。分享你对新特性的体验、讨论最佳实践，并探索把这些更新整合进你工作流的创意方式。

## 特别感谢我们的社区

我们向 [Grafana 社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=grafana-transformations-10-new-ways-to-get-more-out-of-your-data&plcmt=in-text)致以衷心感谢！

从 pull request 到宝贵反馈，你们的贡献对持续改进 Grafana 至关重要。你们的热情与投入，激励着 Grafana Labs 不断创新、持续提升 Grafana 平台。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：transformations 与查询的本质区别在于「算在哪」。查询把计算下推到数据源执行，会改变返回的原始数据；transformations 在 Grafana 前端对查询结果做后处理，不动数据源，因此同一个数据源可以被多个仪表盘以不同方式加工（这正是它能提升复用性的原因）。代价是转换在浏览器里执行，超大数据集上要注意性能。

---

## 总结

**关键结论**

- 今天下载 Grafana 11，或注册 Grafana Cloud 体验所有新特性——它提供真正有用的 Cloud Free 套餐，以及适配各种用例的方案
- Grafana 11 已正式可用，包含大量新特性，让 Grafana 更易使用、运维与扩展
- 想看所有最新特性的实际效果，请观看我们在 GrafanaCON 2024 的「Grafana 11 Deep Dive」场次，现已可按需观看

**行文脉络**

- Grafana transformations：10 项新改进
- 进一步了解 Grafana 11
- 升级到 Grafana 11
- 加入 Grafana Labs 社区
- 特别感谢我们的社区

*（本段由正文结构与核心要点自动整理。）*

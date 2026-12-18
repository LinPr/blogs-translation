# 用 Grafana 的 metrics explorer 构建更好的 PromQL 查询

> 原文标题：Build better PromQL queries with Grafana’s metrics explorer
> 原文链接：https://grafana.com/blog/build-better-promql-queries-with-grafanas-metrics-explorer/
> 发布日期：2023-06-30

---


## 核心要点

- 以前你必须输入指标名或子串的精确匹配，而有些指标名长达 50 个字符
- 从 Grafana 10.1 开始，该特性将正式可用
- 在 v9.5.0 及以上版本中，可以通过打开 feature flag prometheusMetricEncyclopedia 使用实验版本
- metric select 最多返回 1,000 条结果
- （Grafana 的后端其实可以呈现比这更多的结果，尽管视图仍然上限 1,000

## 导读

随着越来越多的人与组织采用 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 与 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 做可观测性，我们 Grafana Labs 希望让这批不断扩大的用户更容易回答关于他们系统的问题，无论他们是专家还是新手。（全文分 3 个小节展开。）

---

正因如此，我们在 Prometheus 查询构建器中除了原有的 metric select 之外，新增了一个增强指标浏览的功能。这个分页、可搜索的 **metrics explorer** 将帮助工程师更自如地使用 [PromQL](https://grafana.com/blog/2020/02/04/introduction-to-promql-the-prometheus-query-language/?pg=blog&plcmt=body-txt)，从而帮他们构建更好、更有洞察的查询。（高级用户也别觉得被冷落，其中有些特性同样能帮到你。）

从 Grafana 10.1 开始，该特性将正式可用。在 v9.5.0 及以上版本中，可以通过打开 feature flag `prometheusMetricEncyclopedia` 使用实验版本。在这篇博客中，我们会分享为什么加入这个组件，然后讨论你今天就能如何用这些新能力改善查询：

- 按名称或「名称 + 描述」做模糊搜索
- 按 Prometheus 类型过滤指标
- 指标以分页列表展示，每页结果数可配置
- 展示指标的名称、类型与描述
- 额外的正则搜索设置

## 为什么要加 metrics explorer

Prometheus 已成为监控应用与服务的行业标准，但对新手来说它可能有点吓人。例如，当你在自己的环境中部署 Prometheus 时，开箱就有几百个指标。Prometheus 的好处在于你可以不断往上叠加，对各种更新做插桩，采集海量自定义指标——但如果你不熟悉用 PromQL（Prometheus 的查询语言）构建查询，这也会带来问题。

如果你是超级用户，你大概一直很习惯用 Grafana 之前的 [Prometheus 查询构建器](https://grafana.com/blog/2022/07/18/new-in-grafana-9-the-prometheus-query-builder-makes-writing-promql-queries-easier/?pg=blog&plcmt=body-txt)或代码编辑器，因为 Prometheus 的插桩就是你自己做的。你熟悉这些指标，而且大概已经把同样几个查询了成百上千次。但不是每个人都这样。

如果你是新手，你大概不熟悉自己在采集的指标——不知道它们的名字，也不知道它们实际在度量什么——而且你可能不确定[如何构建正确的查询](https://grafana.com/blog/2022/01/27/video-how-to-build-a-prometheus-query-in-grafana/?pg=blog&plcmt=body-txt)。又或者你是个 SRE，正处在一次问题升级处理中，你不太信任之前看过的仪表盘，所以想亲自试一试、探索一些新指标。

无论你是查询构建的新手，还是只是对眼前这批指标不熟，你面对的都是「一堆你不知道自己不知道的东西」（unknown unknowns）。你想要更多关于指标的信息，想要更轻松地浏览这些信息，于是你需要一定程度上的灵活性，而旧的指标选择下拉框提供不了。

例如，有位用户告诉我们，他想了解所有与 error 相关的指标。在当时的指标选择下拉框中，他必须知道并输入精确的名称或子串，否则完整结果就浮不出来。metric select 最多返回 1,000 条结果。

但有了 metrics explorer，你不仅能搜名称，还能搜类型与 metadata 描述——如果你的指标名里不包含你搜的关键词，这很有用。metrics explorer 还包含模糊搜索，所以如果你像我一样在打 “Prometheus” 时把 E 和 U 敲反了，你仍然能拿到想找的结果。而这只是这个新特性带来的一部分有用改进。

> 💡 **译注**：Prometheus 的指标有**四种类型**，它们的语义差异直接决定你能用什么函数：
>
> | 类型 | 语义 | 能增长/下降？ | 典型函数 |
> |------|------|--------------|---------|
> | **counter** | 单调递增的累计计数 | 只增（重启归零） | `rate()`、`increase()`、`irate()` |
> | **gauge** | 可任意上下的瞬时值 | 双向 | `avg_over_time()`、`max_over_time()`、`delta()` |
> | **histogram** | 分桶累计计数 + `_sum` + `_count` | 各桶只增 | `histogram_quantile()` + `rate()` |
> | **summary** | 客户端已算好的分位数 + `_sum` + `_count` | 各分位只增 | 直接读分位数（**不可跨实例聚合**） |
>
> 文中所说的「绝不对 gauge 用 `rate`」，原因在于 `rate()` 的算法假设「值只增、归零即重启」，把 gauge 塞进去会得到毫无意义的数字（甚至负数）。而 summary 的分位数之所以不可聚合，是因为 P99 的 P99 在数学上没有意义——这也是 histogram 更受推荐的根本原因。
>
> 顺带一个实操点：counter 重启归零是 `rate()` 会**自动处理**的（它会识别下降沿），所以偶尔重启不会让曲线出现尖刺；但如果你用 `delta()` 或自己手算差值，就必须自己处理重置。

## 如何从 metrics explorer 受益

既然讲了为什么要做这个改动，下面快速看看这些能力如何工作，以及它们怎样改善你在 Grafana 中的查询体验。

### 模糊搜索

用模糊搜索可以按名称、或按「名称 + 描述」搜索。以前你必须输入指标名或子串的精确匹配，而有些指标名长达 50 个字符。这提高了出错概率，进而意味着找指标要花更长时间。

而且即使你输入全对，有时团队的命名规范也没定得很完美，这意味着你想要的某些结果可能在搜索结果里缺席。有了模糊搜索，一个笔误不会挡住你找到答案。

### 按 Prometheus 类型过滤指标

Prometheus 有四类指标：gauge、counter、histogram 与 summary。这里的过滤能力相当直白，但有意思的是它如何帮新用户更好地理解该怎么构建查询。

拿一个告警相关的指标举例。你知道这个告警与某个数字有关，也就是说该指标总是某种你可以对其进行运算的数字。但你可能不知道这个数字是怎么算出来的——它可能是一个简单的、可上可下的 counter，也可能是复杂 histogram 的一部分。当你先想清楚自己在找哪一类指标时，你就对 Prometheus 有了更基础的理解，也知道了哪些函数用在它上面是合理的。例如，你会对 counter 用 `rate` 函数，但绝不会对 gauge 用。

### 以分页列表展示指标

一个 Prometheus 实例可能包含数万个指标名，逐行滚动浏览那个列表体验很差。（Grafana 的后端其实可以呈现比这更多的结果，尽管视图仍然上限 1,000。）但如果你有数万个指标要查询，你会给 Prometheus API 施加巨大压力，可能导致超时。

有了分页列表，所有这些结果仍然存在、仍可在前端搜索。模糊搜索可以轻松应对搜索数万个名称。分页列表借助「每页结果数」选项，可以显示用户想显示的数量。

### 所有指标都展示名称、类型与描述

以前你不总能知道某个指标是否有描述。有时有，但另一些时候你得逐个悬停到指标上才能拿到它的名称、类型与描述，这带来了大量的「碰运气与猜测」。

但现在，所有这些信息都自动包含在内，检查它是否存在、是否更新过都容易得多——不需要悬停。

### 专家级特性：仅借助后端用正则搜索指标

这个优化特性是给想用正则搜索指标的 Grafana 用户准备的。metrics explorer 提供了一个额外设置，用正则搜索去查询 Prometheus API。由于这个设置需要额外调用后端，打开它时可能比前端模糊搜索慢。不过我们仍认为把这个特性提供出来是值得的，尤其因为用户可以随意开关它。

## 自信地把你的查询提升到下一个层次

metrics explorer 让你更深入地理解 Prometheus 查询的基础，也就是指标。而这种更深的理解能帮你写出更复杂的查询，也让你作为 PromQL 用户更有信心。通过用户测试与指标专家访谈，我们发现这是引导新用户上手的好工具，也是浏览大量指标名时视觉上更舒适的方式。metrics explorer 让用户能够探索、[获取知识](https://grafana.com/blog/2021/01/29/basics-and-best-practices-for-getting-started-with-promql/?pg=blog&plcmt=body-txt)，并在写查询时更有信心。

metrics explorer 接下来的计划包括增加标签过滤器、打磨额外设置项，以及探索模糊搜索的更多能力。我们也很想听听你对这个新特性的反馈。欢迎在 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 或 [GitHub](https://github.com/grafana/grafana/discussions/64574) 上找我们。你也可以在这份[简短问卷](https://docs.google.com/forms/d/e/1FAIpQLSeMsdPrHfKOyynT-zlbFF22gtCfU_Fw5V7UU3ufZ34ZtZlbzg/viewform?usp=sf_link)里分享你的看法。

Grafana Cloud 是上手指标、日志、trace 与仪表盘的最简单方式。我们有慷慨的永久免费额度，以及适合各种使用场景的方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！

---

## 总结

**关键结论**

- 以前你必须输入指标名或子串的精确匹配，而有些指标名长达 50 个字符
- 从 Grafana 10.1 开始，该特性将正式可用
- 在 v9.5.0 及以上版本中，可以通过打开 feature flag prometheusMetricEncyclopedia 使用实验版本

**行文脉络**

- 为什么要加 metrics explorer
- 如何从 metrics explorer 受益
- 自信地把你的查询提升到下一个层次

*（本段由正文结构与核心要点自动整理。）*

# PromQL 入门：基础与最佳实践

> 原文标题：Basics and best practices for getting started with PromQL
> 原文链接：https://grafana.com/blog/basics-and-best-practices-for-getting-started-with-promql/
> 发布日期：2021-01-30

---

## 核心要点

- PromQL 是函数式查询语言，用于实时选择和聚合时间序列，服务于 ad-hoc 查询、dashboard 和告警三类场景。
- 与 SQL 不同，PromQL 是嵌套函数式语言：查询由一组各自求值出中间结果的嵌套表达式组成，表达式的任意子部分也是一个表达式。
- Prometheus 里有两种「类型」要区分：metric 类型（counter/gauge/histogram/summary）和 PromQL 表达式类型（instant vector/range vector/scalar/string）。
- 查询分为 instant query 与 range query：前者在单个时间点求值，后者在一段时间区间上求值。
- 指标选型有两条成熟方法论：面向资源的 USE（Utilization / Saturation / Errors）和面向请求处理服务的 RED（Rate / Error Rate / Durations）。
- PromQL 的另一个重要用途是写告警；作者建议配合 Alertmanager 的告警最佳实践一起看。

## 导读

这篇是作者参加 Julius Volz（Prometheus 联合创始人）的 PromQL 培训后的笔记，回答的是「一个刚上手 Prometheus 的人，应该按什么顺序建立 PromQL 的心智模型」。结论是：先把时间序列数据模型和 metric 类型吃透，再理解 PromQL 是「嵌套表达式逐层求值」而不是 SQL 那种平铺的 SELECT；最后才是直方图、按样本值过滤和集合运算这些进阶玩法。读完你会知道该读哪几份文档、该练哪些查询，以及如何用 USE/RED 两套方法论决定「到底该埋哪些指标」。

---

最近我有机会参加了一场 [PromQL 培训](https://promlabs.com/promql-training/)，讲师是 [Prometheus](https://grafana.com/oss/prometheus/?pg=basics-and-best-practices-for-getting-started-with-promql&plcmt=in-text) 的联合创始人 [Julius Volz](https://twitter.com/juliusvolz)。这篇文章里，我想分享这次经历中一些关键的收获。

## 一些背景

[PromQL](https://prometheus.io/docs/prometheus/latest/querying/basics/) 是一种函数式查询语言，让用户可以实时地选择和聚合时间序列数据。查询语言是一种用于在数据库和信息系统中做查询的计算机语言。PromQL 被用来做 ad-hoc 查询、创建 dashboard、配置告警等等。想入门 PromQL，我推荐[这篇博客](https://grafana.com/blog/2020/02/04/introduction-to-promql-the-prometheus-query-language/?pg=basics-and-best-practices-for-getting-started-with-promql&plcmt=in-text)。[Life of a PromQL query](https://www.youtube.com/watch?v=evPYwNzoltU) 这个演讲对理解 PromQL 很有帮助。[Anatomy of a PromQL query](https://promlabs.com/blog/2020/06/18/the-anatomy-of-a-promql-query) 也是一篇很好的文章，讲的是 PromQL 查询的结构以及它如何随时间求值。

## 基础

这次培训从[时间序列数据模型](https://promlabs.com/blog/2020/07/02/selecting-data-in-promql)、[metric 类型](https://promlabs.com/blog/2020/09/25/metric-types-in-prometheus-and-promql)和查询的基础讲起，再过渡到进阶查询。**在往下走之前，务必先弄懂时间序列数据模型**。Prometheus 从根本上把一切数据都存成时间序列，也就是一串带时间戳的值。想了解更多，读一读 [Prometheus 数据模型的文档](https://prometheus.io/docs/concepts/data_model/)。

接下来，我们过了一些基础 PromQL 查询。

例如，一个 PromQL 查询可以只选择那些 metric 名为 `http_requests_total`、且 `job` 标签为 `prometheus`、`group` 标签为 `canary` 的时间序列。

我建议你过一遍 [Prometheus 文档里的例子](https://prometheus.io/docs/prometheus/latest/querying/examples/)，并且在一个活的 Prometheus server 上、或者用 [PromLens 演示服务器](https://demo.promlens.com/?l=bwRmNMzyJKe)亲手试一遍，这样理解更深。之后我们看了 PromQL 查询的解剖结构。不同于 SQL，PromQL 是嵌套的函数式语言——也就是说，我们把要找的数据描述成一组嵌套的表达式，每个表达式都求值出一个中间结果。一个 PromQL 表达式不只是整条查询，查询里任何一个嵌套的部分也是一个表达式。

![PromQL 的嵌套求值：内层的 selector 先选出原始序列，rate() 把它压成区间速率，sum by (le) 按直方图桶聚合，最后由 histogram_quantile() 算出分位数——每一层都把上一层的结果当作输入。](/images/posts/grafana/586-basics-and-best-practices-for-getting-started-with-promql/01-promql-anatomy.svg)

在 Prometheus 里，人们会谈到好几种「类型」。第一种是 [metric 的类型](https://prometheus.io/docs/concepts/metric_types/)，第二种是 [PromQL 表达式的类型](https://prometheus.io/docs/prometheus/latest/querying/basics/#expression-language-data-types)。Prometheus 还有两种 PromQL 查询：instant query 和 range query。instant query 用于在单个时间点上对查询求值，range query 用于在一段时间区间上对表达式查询求值。你可以[在这里](https://prometheus.io/docs/prometheus/latest/querying/api/#expression-queries)了解更多。

然后我们进入进阶查询，学习了如何操作直方图、如何按样本值过滤一组序列，以及集合运算符如何把多组时间序列相互关联起来。你可以在 [Prometheus 文档](https://prometheus.io/docs/introduction/overview/)里了解更多。[这些幻灯片](https://www2.slideshare.net/weaveworks/promql-deep-dive-the-prometheus-query-language)也是同一主题的好资料。

## 最佳实践

这次培训还包含两个附加章节，分别讲[埋点的最佳实践与陷阱](https://prometheus.io/docs/practices/naming/)和基于 PromQL 的告警。

关于「该给一个系统加哪些指标」，有两条广为人知的准则。

面向资源（队列、CPU、内存、磁盘等）的 [USE 方法](http://www.brendangregg.com/usemethod.html)：

- Utilization（利用率）：资源处于忙碌状态的平均时间（例如磁盘 I/O 利用率为 90%）
- Saturation（饱和度）：额外的工作被排队（或被拒绝）、无法被服务的程度（例如调度器运行队列长度）
- Errors（错误）：发生了多少（以及什么）错误

面向请求处理服务的 [RED 方法](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/?pg=basics-and-best-practices-for-getting-started-with-promql&plcmt=in-text)：

- Rate（速率）
- Error Rate（错误率）
- Durations（耗时分布）

此外还有一系列 Prometheus 特有的埋点最佳实践，记录在[这里](https://prometheus.io/docs/practices/instrumentation/)。

PromQL 另一个非常重要的用途是基于它写告警。Prometheus 提供了[告警最佳实践](https://prometheus.io/docs/practices/alerting/)，值得一读。想更深入理解 Alertmanager 与告警，[Life of an Alert](https://www.youtube.com/watch?v=PUdjca23Qa4) 是个很值得看的演讲。

这次培训非常系统，帮我更熟悉了 Prometheus 和 PromQL 生态。如果你想深入学习 PromQL 和 Prometheus，我强烈推荐你去参加。

> 💡 **译注**：为什么强调「先懂数据模型再看查询语法」？因为 PromQL 的每个函数都对输入的类型有硬约束——`rate()` 只吃 range vector，`sum()` 只吃 instant vector，标签匹配、聚合、子查询全部建立在对「这条序列由 metric name 加一组标签唯一确定」的理解上。跳过数据模型直接背函数，最常见的后果就是把 `rate(http_requests_total[5m])` 写成 `rate(http_requests_total)` 然后对着报错发愣。

**有用的链接：**

- [PromQL 官方文档](https://prometheus.io/docs/prometheus/latest/querying/basics/)
- [PromQL Cheat Sheet](https://promlabs.com/promql-cheat-sheet/)
- [PromLens](https://promlens.com/)
- [Introduction to Prometheus, PromQL, & PromLens](https://www.youtube.com/watch?v=GDWZisTxnQ8&t=1233s)

*用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=basics-and-best-practices-for-getting-started-with-promql&plcmt=in-text) 几分钟就能把 Prometheus 跑起来。我们有全新的免费与付费 Grafana Cloud 方案，覆盖各种使用场景——[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。*

---

## 总结

- **顺序比技巧重要**：数据模型 → metric 类型 → 基础查询 → 嵌套表达式 → 直方图与集合运算，这个顺序跳步的代价会在后面每一次写查询时复现。
- **PromQL 是嵌套的，SQL 是平铺的**：想清楚「每一层求值出什么类型的中间结果」，比记住函数名更能解决实际问题。
- **两种类型别混**：metric 类型（counter / gauge / histogram / summary）决定这个指标该怎么算，表达式类型（instant vector / range vector / scalar / string）决定它能喂给哪个函数。
- **指标选型先定方法论**：资源类用 USE、请求类用 RED，先有清单再谈埋点，比事后从 dashboard 倒推要省事得多。
- **告警是 PromQL 的主战场之一**：查询写得对但阈值和路由设计得差，告警一样会失效，Alertmanager 那一侧值得单独投入时间。

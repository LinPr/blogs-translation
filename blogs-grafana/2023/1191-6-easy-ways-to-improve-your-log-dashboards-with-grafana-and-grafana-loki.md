# 用 Grafana 与 Grafana Loki 改进日志仪表盘的 6 个简单方法

> 原文标题：6 easy ways to improve your log dashboards with Grafana and Grafana Loki
> 原文链接：https://grafana.com/blog/6-easy-ways-to-improve-your-log-dashboards-with-grafana-and-grafana-loki/
> 发布日期：2023-05-19

---


## 核心要点

- 自从 2022 年推出 Grafana Loki 的 LogQL 查询构建器以来，展示并可视化日志也变得容易了
- 与此同时，$__range 选择器会在 Grafana 右上角所选的整个时间窗口（上面截图中是 “Last 6 hours”）上做聚合
- /d/WvZrypYVk/log-dashboard?orgId=1&var-cluster=microbs&var-filter=${__data.fields.path}
- 你可以从当前浏览器窗口复制粘贴第一部分（/d/WvZrypYVk/log-dashboard?orgId=1），因为你要链接到同一个仪表盘
- 你不用只把日志当普通日志行看，而可以把它们以表格、饼图或时序等形式可视化，让你更容易理解信息、更快得出结论。此外，额外的日志聚合面板还提供了更多上下文，帮助你更快理解日志

## 导读

既然你会点开这篇文章，我就假设你已经知道 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 是一个很棒的工具，能把指标可视化并呈现到仪表盘上。自从 2022 年推出 [Grafana Loki 的 LogQL 查询构建器](https://grafana.com/blog/2022/07/05/new-in-grafana-9-the-grafana-loki-query-builder-makes-writing-logql-queries-easier/?pg=blog&plcmt=body-txt)以来，展示并可视化日志也变得容易了。（全文分 11 个小节展开。）

---

然而，即便有查询构建器的帮助，为每种情况调整 LogQL 查询、或快速增删多个过滤器与字段，仍然是很手工的工作。对于你已经明确知道自己要找什么的固定场景，构建交互式日志仪表盘往往更合理。

本文中，我将展示几种做法：用特殊过滤器、饼图与 data link 来构建贴合具体场景的日志仪表盘。它们能让你的排障流程更高效，把仪表盘提升到新的层次。

> 💡 **译注**：LogQL 是 Loki 的查询语言，语法与 PromQL 高度相似，但分两类查询：**log query**（返回日志行，如 `{app="x"} |= "error"`）用于查看原始日志；**metric query**（对日志聚合出数值，如 `sum by(method) (count_over_time(...[$__range]))`）用于画图与告警。理解这个二分法是读懂本文示例的前提。

## 背景基础

[Grafana Loki](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=body-txt) 你可能已经听说过，是一个可水平扩展的日志聚合系统，设计目标是在与格式无关的前提下，让你轻松把日志与指标、trace 关联起来，并从日志中提取指标。Loki 有一套强大的查询语言 [LogQL](https://grafana.com/docs/loki/latest/logql/?pg=blog&plcmt=body-txt)，让搜索与分析日志变得容易。（如果你熟悉 [PromQL](https://grafana.com/blog/2020/02/04/introduction-to-promql-the-prometheus-query-language/?pg=blog&plcmt=body-txt)——可观测性社区常用的一种 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 查询语言——用起来会尤其简单。）

说到用 Grafana 理解数据，大多数人会先用 [Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 试几条查询，然后用一个 ✨ 漂亮 ✨ 的可视化把查询作为 panel 加到新建或已有的仪表盘上。将来要查指标时，就跳过再进 Explore 这一步，直接到仪表盘上用过滤器与变量看指标。显然，这种访问模式比总是临时查询一切高效得多——而当你要用 Grafana 仪表盘尽快定位生产问题时，这一点很重要。

我在现实中见过很多刚接触 Grafana 与 Loki 相对不久的用户，一开始都从 Explore 视图临时查询一切。我没有足够数据解释为什么会这样，但我会尽量展示如何跨过这个阶段，成为更高效的 Grafana Loki 与 Grafana 用户。

## 仪表盘化的好处

Grafana 有多种方式查询 Loki 中的日志，但最重要的两种模式是 [Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 与仪表盘。

Explore 是探索日志的最佳方式。它让你快速搜索日志、查看日志指标，并了解标签名及其取值。你甚至可以实时观察日志流。

LogQL 非常强大，只要查询得当，你常常会惊讶于仅凭几行日志就能得到的信息。但正如前面提到的，如果不断回去调整 LogQL 查询、修改过滤器或字段，你会浪费大量时间。

另一方面，为具体场景构建专用仪表盘有几个好处。例如：

- 预填查询的专用日志仪表盘**能加快你获取所需信息的速度**。理想情况下，你只需要选择几个参数，例如数据源、ad hoc filter 或文本框过滤器。
- 它让**不熟悉 LogQL 的人**也能轻松找到并聚合他们要找的日志。
- 你不用只把日志当普通日志行看，而可以把它们以表格、饼图或时序等形式可视化，**让你更容易理解信息、更快得出结论**。此外，额外的日志聚合面板还提供了更多上下文，帮助你更快理解日志。
- **无需记住复杂查询**，也不用把它们保存到 Grafana 之外，因为它们会存在仪表盘里。你随时可以查看它们，或复制到另一个仪表盘用于别的场景。
- **它帮助 Loki 与 LogQL 的新用户提升技能。** 他们可以看有经验的用户构建的仪表盘里的查询，复用、修改，并开始为自己的场景构建仪表盘。

#### 快速免责声明

在继续之前请注意，这不是一份逐步操作的 Grafana 教程。就本文而言，我假设你知道如何创建仪表盘、添加 panel、给仪表盘添加变量。如果你不会，建议先阅读 [Grafana 仪表盘文档](https://grafana.com/docs/grafana/latest/dashboards/?pg=blog&plcmt=body-txt)再往下看。我只会描述高层配置，并展示查询示例与结果截图。

本节所有 panel 的数据源类型——你可能已经猜到了——是 Loki。我还录制了[这个视频](https://www.youtube.com/watch?v=EPLvB1eVJJk&ab_channel=StefanDunkler)配套本文，其中我按下面的步骤创建了一个简单示例仪表盘。

日志查询针对的是类似下面这样的日志行：

```
2023-04-05T20:55:38.075144958Z stdout F ts=2023-04-05T20:55:38.074Z level=info msg="POST /api/v1/payment/process" ip=10.116.0.4 method=POST path=/api/v1/payment/process status=200 endpoint=/api/v1//<path:path> traceID=8fadee638e45112149d2654e55c30ff7 spanID=74ae7ec5177996ad

2023-04-05T20:55:38.032690203Z stdout F ts=2023-04-05T20:55:38.031Z level=info msg="POST /api/v1/cart" ip=10.116.0.10 method=POST path=/api/v1/cart status=200 endpoint=/api/v1/ traceID=a50d9b1bc7c36a8e0929c644eceed6be spanID=1c49f522e229f9b4

2023-04-05T20:55:38.000342846Z stdout F ts=2023-04-05T20:55:37.999Z level=info msg="POST /api/v1/product/search" ip=10.116.0.10 method=POST path=/api/v1/product/search status=200 endpoint=/api/v1//<path:path> traceID=36cf3dc097f22c404073aa0128a0c49d spanID=db20c22bf42e5155
```

## 场景：为服务器请求构建日志仪表盘

在这个仪表盘改造示例中，我使用服务器日志，因为它们非常常见且易于理解。目标是根据日志更快地洞察应用里发生了什么，而不必阅读并搜索大量不同的日志行。当然，这六项能力可以用于各种日志、提升使用效率，但有个实际例子总是好的。

## 从你的第一个日志 panel 开始

在这个例子里，你会从单一日志流开始，也许就是那个曾帮你成功解决过问题的日志流。先不要担心参数化——从硬编码标签开始、之后再考虑加变量完全没问题。现在，我们就用一个超级简单的 logs panel，它除了选中 “cloud” 集群里 “ecommerce” 应用的日志流之外，几乎什么都不做。

- Panel Name: Raw Logs
- Query: {app="ecommerce", cluster="cloud"}
- Visualization Type: Logs

你看到的会类似这样。

这挺酷，但如果你想找特定的日志行，它走不了太远。你希望能够过滤。

所以，我们进入改进日志仪表盘的六个方法。

## 1. 添加一个文本框变量来应用行过滤器

Loki 中的行过滤器（line filter）改动很小但很强大。它让你能在所有日志中搜索任意字符串。

给文本框变量起个通用名字，比如“filter”，并把它加到仪表盘中（下图中上方的红圈）。修改现有 panel 以适配这个新的 filter 变量（下方红圈）。

- Panel Name: Raw Logs
- Query: {app="ecommerce", cluster="cloud"}  |= `$filter`
- Visualization Type: Logs

## 2. 添加标签过滤器与对应的下拉菜单

如果你不确定要搜哪些字符串或字段值，你需要先知道有哪些现有值可供过滤。一个简单做法是在仪表盘里加一个标签过滤器。

这需要两处改动：

- 你需要用 Loki 数据源添加一个类型为 “query” 的模板变量，并选择 “cluster” 作为要找的标签。这种情况下，你可以也应该允许多选（“multiple”）与“All”，以便一次搜索全部或任意多个集群，而不是只能一次选一个。我们把这个变量称为 “cluster”。
- 你还需要在所有 panel 的查询里加上这个变量名。核心部分（花括号里的那部分）应如下所示：
- Query: {app="ecommerce", cluster=~"$cluster"}

其余过滤器与聚合保持不变，只增加 “cluster” 部分。注意标签过滤器用的是正则表达式匹配 “=~”，这是下拉菜单中允许选择「All」或「多个」集群所必需的。

## 3. 添加一个 ad hoc filter 表格

标签过滤器容易实现，但它们只对标签生效，对日志消息的实际内容不生效。而且，把日志消息的某些部分转成标签也不是好主意，因为那会严重损害 Loki 的性能。如果你想要一种快速简便的方式来过滤日志消息中出现的键值对，可以使用所谓的 ad hoc filter。

做法是复制 **Raw Logs** panel。这样会保留数据源与查询。

如果你想按特定的请求方法过滤，照这个例子做：

- Panel Name: Ad Hoc Filter Table
- Query: sum by(method) (count_over_time({app="ecommerce"} |= `$filter` | logfmt | __error__= `` [$__range]))
- Query Type: Instant
- Visualization Type: Table

注意这里的 `logfmt` 语句，用于按“日志格式”解析日志行。（Loki 的 LogQL 还支持其他流行格式，其中之一是 json。）

`__error__=~""` 语句会过滤掉所有无法被 logfmt 解析器解析的日志行。这一步把日志消息解析成键值对，于是你就可以用 “method” 字段来分组聚合（`sum by`）。结果是：你只要点击想过滤的 method 旁的放大镜（上图中右侧圈出的位置），就能按 “method” 过滤日志。你可以在 Grafana 左上变量区（上图中左侧圈出的位置）看到所有当前生效的 ad hoc filter，也能在那里撤销它们。

与此同时，`$__range` 选择器会在 Grafana 右上角所选的整个时间窗口（上面截图中是 “Last 6 hours”）上做聚合。因此，使用 Instant 查询类型是必要的，因为你只想对当前时点做一次这种聚合，而不是在所选时间范围内按每个区间分别聚合。对此类 panel 误用 Range 查询类型会性能不佳，并让查询变得不必要地慢。作为最佳实践，为了更好的性能，甚至可以为这个场景创建记录规则，把该信息存成指标，然后在这个 panel 里对你的 Prometheus 数据源做指标查询。

要让这个 ad hoc filter 生效，你需要确保同时解析原始日志，所以修改你的第一个 panel：

- Panel Name: Raw Logs
- Query: {app="ecommerce", cluster="cloud"} |= `$filter` | logfmt | __error__``
- Visualization Type: Logs

下一步，如果你能看到某段时间内 “POST”、“GET” 等请求总量的分布，是不是很好？我们来加一个饼图！

## 4. 添加饼图

饼图能很好地可视化所选时间范围内日志某些特征的总体分布。

首先复制 **Ad Hoc Filter Table**。这会保留你已完成的全部配置与查询，只需要做极少的改动：

- Panel Name: Method Distribution
- Query: sum by(method) (count_over_time({app="ecommerce"} |= `$filter` | logfmt | __error__= `` [$__range]))
- Visualization Type → Visualization Suggestion: Pie Chart

这个漂亮且信息丰富的饼图让你轻松理解所有日志行中 HTTP 方法的相对分布。

你希望这个饼图成为可交互组件——点击饼图某一部分就能据此过滤或跳转到其他仪表盘吗？那就该上 [data link](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-data-links/?pg=blog&plcmt=body-txt) 了！

## 5. 用 data link 实现动态过滤或下钻

到这里，你的日志仪表盘应该大致是这样。

Data link 是把现有 panel 查询结果用于超链接的好办法，也是 Grafana 关联各种指标、日志与 trace 能力的强大补充。

Data link 让你能用查询结果的（元）数据来丰富任意 URL。这可以用于在当前仪表盘中触发交互式变更，也可以下钻到相同或外部 Grafana / 非 Grafana 实例中其他仪表盘的特定组件。

一个非常简单的用例是：根据你点击的那块数据设置仪表盘中的某个模板变量。要做到这一点，你可以编辑 panel，进入 **Data Links**，点击 **Add Data Link**，然后添加类似这样的字符串：

`/d/WvZrypYVk/log-dashboard?orgId=1&var-cluster=microbs&var-filter=${__data.fields.path}`

你可以从当前浏览器窗口复制粘贴第一部分（`/d/WvZrypYVk/log-dashboard?orgId=1`），因为你要链接到同一个仪表盘。它包含唯一的仪表盘 ID 以及仪表盘名称。

下一部分为我们先前添加的 “cluster” 变量设置取值：`&var-cluster=microbs`

最后一部分才是有意思的地方。我们用一个变量来引用实际点击到的数据：`&var-filter=${__data.fields.path}`。你不需要专门去学怎么构造这个变量——只要在 data link 输入框里输入 “$”，就会看到该查询结果可用的变量列表。

另一个有趣的用例是让 data link 指向带预配置查询的 Explore 视图。这意味着你可以用仪表盘中某块（或多块）数据，把它注入到 Explore 模式下相同或不同数据源的查询中。它让你能轻松地把日志数据与 trace 数据或业务数据关联起来；同时也为你从 Explore 模式做更灵活的临时查询开了个好头，从而把两者的优势结合起来：仪表盘与 Explore UI。只需相应修改链接，或者从你已经执行过的 Explore 查询 URL 复制粘贴一个示例即可。

## 6. 添加使用说明以加速推广

总有办法让仪表盘更漂亮、更好用。选一个统一的配色主题，[遵循仪表盘通用最佳实践](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/best-practices/?pg=blog&plcmt=body-txt)，或者如果你真想提供远超外观层面的价值，就加一个或多个 text panel 写下如何使用该仪表盘。可以包含这些细节：需要哪些输入？怎么过滤？应该先过滤什么才能更快得到结果？如果你直接把构建该仪表盘的场景定义写在仪表盘上，就不必每次有新用户上手时都亲自解释一遍。

下图示意这六项改进在交互链路上的位置：

```
   数据源层                查询层                     visualization 层
   ┌──────────┐   ┌───────────────────────┐   ┌─────────────────────────┐
   │ Loki     │──▶│ {app, cluster} 选择器 │──▶│ ① 文本框变量 $filter    │
   │ 日志流   │   │ ② label filter        │   │    |= `$filter`         │
   └──────────┘   │    cluster=~"$cluster"│   └─────────────────────────┘
                  └───────────┬───────────┘
                              ▼
                  ┌───────────────────────┐   ┌─────────────────────────┐
                  │ ③ ad hoc filter       │──▶│ ④ 饼图 Method Distribution│
                  │    logfmt 解析键值对  │   │    sum by(method)       │
                  └───────────────────────┘   └───────────┬─────────────┘
                                                          ▼
                                              ┌─────────────────────────┐
                                              │ ⑤ data link             │
                                              │   → 同仪表盘变量         │
                                              │   → Explore 预置查询     │
                                              └───────────┬─────────────┘
                                                          ▼
                                              ┌─────────────────────────┐
                                              │ ⑥ text panel 使用说明   │
                                              └─────────────────────────┘
```

①②③ 负责「缩小范围」，④⑤ 负责「看懂并跳转」，⑥ 负责「让其他人也能用起来」。

## 享受你的新日志仪表盘

Grafana 是把 Loki 日志可视化的出色工具，LogQL 查询语言则让搜索与分析日志变得简单。希望你现在能看出，Grafana 与 Loki 组合起来，在用日志监控与排查基础设施与应用问题方面有多强大。

花时间为日志创建专门的仪表盘，你能为自己和他人节省时间、让仪表盘更有趣，并打造出你愿意天天使用的东西。

关于如何最大化利用日志仪表盘，我还有更多想法，敬请期待后续文章！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces 与仪表盘最便捷的方式。我们提供慷慨的永久免费额度，并为各种使用场景准备了方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 自从 2022 年推出 Grafana Loki 的 LogQL 查询构建器以来，展示并可视化日志也变得容易了
- 与此同时，$__range 选择器会在 Grafana 右上角所选的整个时间窗口（上面截图中是 “Last 6 hours”）上做聚合
- /d/WvZrypYVk/log-dashboard?orgId=1&var-cluster=microbs&var-filter=${__data.fields.path}

**行文脉络**

- 背景基础
- 仪表盘化的好处
- 场景：为服务器请求构建日志仪表盘
- 从你的第一个日志 panel 开始
- 1. 添加一个文本框变量来应用行过滤器
- 2. 添加标签过滤器与对应的下拉菜单
- 3. 添加一个 ad hoc filter 表格
- 4. 添加饼图

*（本段由正文结构与核心要点自动整理。）*

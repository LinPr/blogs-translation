# 无需编写查询即可从日志中获得洞察：Explore Logs 进入公开预览

> 原文标题：Get insights from logs without writing a query: Explore Logs is in Public Preview
> 原文链接：https://grafana.com/blog/get-insights-from-logs-without-writing-a-query-explore-logs-is-in-public-preview/
> 发布日期：2024-07-18

---


## 核心要点

- 这正是我们在今年 4 月的 GrafanaCon 上推出 Explore Logs 的原因——一个无需运行查询就能快速从日志中提取洞察的界面
- 自首次发布以来，我们收到了大量反馈，也自己大量试用（dogfooding）
- 这不仅仅是发布新特性——更意味着自己先用起来、倾听用户反馈，并确保 Explore Logs 做的是你真正需要它做的事
- 为此我们在日志面板里加了几个小而好用的特性来提升你的工作体验——颜色指示器，以及一个弹出菜单，让你更容易从日志行本身提取信息
- 点击应用内的「Give Feedback」按钮留下反馈

## 导读

这正是我们在今年 4 月的 GrafanaCon 上推出 Explore Logs 的原因——一个无需运行查询就能快速从日志中提取洞察的界面；自首次发布以来，我们收到了大量反馈，也自己大量试用（dogfooding）；这不仅仅是发布新特性——更意味着自己先用起来、倾听用户反馈，并确保 Explore Logs 做的是你真正需要它做的事。全文分 2 个小节展开。

---

> 说明：自 2025 年 2 月 20 日起，*Explore apps*（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）现更名为 *Drilldown apps*（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。

无论是凌晨三点你在努力定位一次故障，还是在测试新功能时遇到一个反复出现的问题、需要先解决它才能继续下一项任务：时间都是关键。

如果你的可观测工具能直接把你引向那个「啊哈」时刻，而不用你笨拙地编写查询，那该多好？

这正是我们在今年 4 月的 [GrafanaCon](https://grafana.com/blog/2024/04/09/find-your-logs-data-with-explore-logs-no-logql-required/?pg=blog&plcmt=body-txt) 上推出 Explore Logs 的原因——一个无需运行查询就能快速从日志中提取洞察的界面。现在，我们很高兴地宣布 Explore Logs 已在公开预览（Public Preview）中广泛可用！

自首次发布以来，我们收到了大量反馈，也自己大量试用（dogfooding）。下面我们重点介绍一些关键特性和改进，并展示如何用 Explore Logs 更快地识别问题！

## 关键特性，以及 Explore Logs 如何让排障变得轻松

读这篇文章时，你会注意到一个主题：我们在努力*改进*已有的东西！目前 Explore Logs 团队全神贯注于把洞察呈现给 SRE 与开发者，帮助他们更快排障。这不仅仅是发布新特性——更意味着自己先用起来、倾听用户反馈，并确保 Explore Logs 做的是你真正需要它做的事。

以下是自我们在 GrafanaCon 登台以来对 Explore Logs 做出的一些显著改进，以及它们如何帮到你。

### Patterns：UX 改进与新能力

排障时，你很可能心里已经有一个具体的错误或短语，正是问题的根源。换个角度看：重复出现的错误或短语，可能提示你一个值得查看的地方——或者一个该避开的噪声源。

这正是我们对 Patterns 的设想。这个特性把日志分组成各种 pattern，然后把你最感兴趣的、能指示「值得深入的方向」或「该屏蔽的噪声」的那些呈现出来。

自最初的开源版本以来，我们还精简了 UI，现在你可以使用多个 **include** 或 **exclude** 过滤器来剔掉噪声，或对某个 pattern 进一步下钻。此外，你还可以对已呈现的 pattern 做纯文本搜索，方便查找特定错误、异常之类！

我们会继续在幕后打磨，确保日志持续进来的同时，pattern 能被准确而快速地挖掘出来。

### 服务选择的增强

你想尽快找到问题根源，因此我们持续调整服务直方图的呈现与排序方式，目标是把你在意的服务放到「首屏」（above the fold）。我们知道无法预测每一种用例，也知道你有时需要搜索一个并非我们所呈现的服务，因此我们改进了服务搜索体验，在服务名搜索中加入了自动补全，帮你更快找到相关服务。

### label 与字段的大改

现在你可以渲染直方图并基于[结构化元数据（structured metadata）](https://grafana.com/docs/loki/latest/get-started/labels/structured-metadata/?pg=blog&plcmt=body-txt)——Loki 的一种数据类型，用于存储 OpenTelemetry resource attribute——做过滤。由于我们的最终用户大多并不清楚某个键值对究竟属于结构化元数据，还是我们从日志行里解析出来的东西，我们干脆把它们都放到一个「Fields」标签页里。这样更干净。

我们还引入了按多个不同条件更好排序这些字段的能力，让你更容易筛掉噪声、找到最值得下钻的值。如下面的截图所示，你可以按相关度（relevance）、最后值（last value）与离散度（dispersion）排序。

### 日志面板打磨与表格视图

到目前为止介绍的特性可以解决你会遇到的很多用例。但我们知道，在很多场景下，你就是需要直接看到、并与日志行本身交互，才能得到问题的答案。为此我们在日志面板里加了几个小而好用的特性来提升你的工作体验——颜色指示器，以及一个弹出菜单，让你更容易从日志行本身提取信息。

我们还引入了表格视图，这样读写长日志行就更轻松了。你可以非常容易地把看到的内容收窄到只与本次排查相关的字段，从而在没有查询语言专业能力的情况下得到一份精心整理过的视图。

### 公开文档 👏

我们知道，如果你确实有疑问，好的文档非常有帮助。多亏了我们的文档与工程团队，公开文档现已可用：<https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/logs/>。

以上只是部分亮点！我们发布得早、发得勤、发得快，关注这里即可跟上所有最新进展：<https://github.com/grafana/explore-logs/releases>

## 今天就试试 Explore Logs！

如果你希望为 SRE 提供洞察，让开发者能轻松用日志排查问题，那 Explore Logs 就是你一直在等的那个东西。

Explore Logs 今天已对大多数 Grafana Cloud 客户可用。它也适用于 Grafana Enterprise 与开源版 Grafana；可以通过 Grafana 插件目录安装。

要使用 Explore Logs，请从汉堡菜单进入「Explore」下拉，然后选择「Explore Logs」。

下图示意 Explore Logs 与传统「写查询再读日志」两条排障路径的差别：

```
   传统路径：需要 LogQL 能力
   ┌──────────┐   ┌───────────────┐   ┌──────────────┐
   │ 猜查询   │──▶│ 写 LogQL      │──▶│ 读原始日志行 │
   │ 语法     │   │ {} |= "..."   │   │ 靠眼睛筛     │
   └──────────┘   └───────────────┘   └──────────────┘
        ▲ 门槛高、反复试错、时间全花在语法上

   Explore Logs 路径：点击式下钻
   ┌──────────────────────────────────────────────────────┐
   │ ① 选服务（直方图 + 自动补全）                        │
   │        ▼                                             │
   │ ② Patterns（把日志聚成 pattern，标出异常/噪声）      │
   │        ▼                                             │
   │ ③ Fields（label / 结构化元数据统一呈现，可排序过滤） │
   │        ▼                                             │
   │ ④ 日志面板（颜色指示、弹出菜单、表格视图）           │
   │        ▼                                             │
   │ ⑤ 根因                                               │
   └──────────────────────────────────────────────────────┘
            全程无需手写 LogQL，但仍可复制细节再回到 Explore
```

所以去试试吧，过程中也把反馈告诉我们！我们保证会认真听，可以通过以下三种方式之一联系我们：

- 点击应用内的「Give Feedback」按钮留下反馈。
- 在 GitHub 上[创建 feature request 或 issue](https://github.com/grafana/explore-logs)。
- 告知你的客户经理，我们还能做些什么让 Explore Logs 体验更好。

*想更深入？报名参加 ObservabilityCON 2024 上的*[Loki 与 Grafana Cloud Logs 入门](https://grafana.com/events/observabilitycon/2024/workshops/intro-to-grafana-cloud-logs-powered-by-loki/?pg=blog&plcmt=body-txt)*工作坊，了解更多关于 Explore Logs 的内容！*

> 💡 **译注**：文中提到的 **structured metadata** 是 Loki 3.0 引入的第三种数据形态（另两种是 label 与日志行本身）：它随日志行一起存储、可按需过滤，但**不进入索引**，因此不像 label 那样带来索引膨胀，特别适合存放 OpenTelemetry 的 resource attribute 这类高基数键值。把 label 和结构化元数据在 UI 上合并为统一的「Fields」标签页，本质上是把「技术上怎么存」与「用户怎么找」解耦——用户只需知道有哪些字段可用，不必关心它在 Loki 内部是索引还是元数据。

---

## 总结

**关键结论**

- 这正是我们在今年 4 月的 GrafanaCon 上推出 Explore Logs 的原因——一个无需运行查询就能快速从日志中提取洞察的界面
- 自首次发布以来，我们收到了大量反馈，也自己大量试用（dogfooding）
- 这不仅仅是发布新特性——更意味着自己先用起来、倾听用户反馈，并确保 Explore Logs 做的是你真正需要它做的事

**行文脉络**

- 关键特性，以及 Explore Logs 如何让排障变得轻松
- 今天就试试 Explore Logs！

*（本段由正文结构与核心要点自动整理。）*

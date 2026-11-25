# Grafana 入门：添加数据源、选择可视化类型等快速提示

> 原文标题：Grafana for beginners: Quick tips to add a data source, choose a visualization type, and more
> 原文链接：https://grafana.com/blog/grafana-for-beginners-quick-tips-to-add-a-data-source-choose-a-visualization-type-and-more/
> 发布日期：2024-10-08

---


## 核心要点

- 假设你有一个电商应用，想为应用中观察到的高服务延迟创建告警：如果服务延迟大于 2 秒，你希望收到邮件告警
- 例如，如果你在部署 2 分钟后观察到服务延迟大幅飙升，可以标注部署期间出了问题，并要求回滚
- 1. 定义一个必须满足才会触发告警的条件
- 你的仪表盘再漂亮，你大概也没时间 24/7 盯着它们
- 2. 通过建立联系点（contact points）来配置告警应投递到哪里

## 导读

在可观测性领域，易用性一直是 Grafana 的关键差异化优势。我们既想为用户提供强大的可观测性平台，也想确保他们能尽快上手。（全文分 5 个小节展开。）

---

不过，对于坐下来构建第一个仪表盘的你，我们完全理解——一点引导能带来很大帮助。

本文[灵感来自我们的「Grafana for Beginners」YouTube 系列](https://www.youtube.com/playlist?list=PLDGkOdUX1Ujo27m6qiTPPCpFHVfyKq9jT)，提供快速提示与分步建议，帮助你和团队快速上手 Grafana。

## 如何添加数据源

Grafana 最强大的特性之一，是能够从如此多样的来源查询并可视化数据。所以在开始构建第一个仪表盘之前，你需要先添加一个包含你想可视化数据的数据源。

### 添加数据源

Grafana 内置支持许多数据源。

在 Grafana 中添加数据源的步骤如下：

- 在左侧菜单中点击 **Connections**。
- 在搜索框中输入具体数据源的名称。你可以按 **Data source** 过滤，只显示数据源。
- 点击你想添加的数据源。
- 按照该数据源专属的说明进行配置。

*说明：如果你需要 Grafana 尚未内置的其他数据源，可以安装我们众多[数据源插件](https://grafana.com/grafana/plugins/data-source-plugins/?pg=blog&plcmt=body-txt)之一。如果你需要的插件还不存在，[开发自定义插件](https://grafana.com/developers/plugin-tools/tutorials/build-a-data-source-plugin?pg=grafana-for-beginners-quick-tips-to-add-a-data-source-choose-a-visualization-type-and-more&plcmt=in-text)也是一个选择。*

### 把 Grafana Loki 添加为数据源

为进一步说明如何在 Grafana 中添加数据源，我们以 Grafana Loki——我们开源、可水平扩展的日志聚合系统——作为内置数据源走一遍示例。（顺便说，这里列出的步骤同样可用于把 Grafana Tempo 与 Grafana Mimir 添加为数据源，流程几乎一样。）

首先，在搜索栏中搜索 **Loki**，你会看到结果填充出来。然后进入 **Data source** 分区，点击 **Loki data source** 选项。

接着，点击 **Add new data source**。

为这个数据源提供一个名称，并确保它具备描述性，这样你能一眼看出它包含什么类型的数据。然后输入数据源的 URL，告诉 Grafana 如何找到它。

如果你的 Loki 数据源需要认证，你还需要填写相应信息。向下滚动到 **Authentication** 分区，展开下拉菜单并选择 **Basic authentication** 选项。

输入用户名与密码。然后滚动到页面底部，点击 **Save and test**。数据源成功连接后，它会给你一个可视化或查询数据的选项——你就可以开跑了！

想进一步了解如何向 Grafana 添加数据源，可以看下面的视频，以及我们的[技术文档](https://grafana.com/docs/grafana/latest/datasources/?pg=blog&plcmt=body-txt)。

## 如何选择可视化类型

谈到数据可视化，没有放之四海而皆准的方式。归根结底，最好的可视化方式取决于你的具体用例，以及你希望通过数据讲述的故事。幸运的是，Grafana 在创建仪表盘时提供了丰富的可视化类型可选。

为帮你选对类型，先了解全景会有帮助。下面快速看几种 Grafana 中最流行的数据可视化选项，以及它们支撑的典型用例。

### Time series

时序图是把数据点按时间区间可视化的默认方式。举例来说，如果你看过一张展示一天中气温涨落的图，或是作为 YouTuber 追踪订阅者数量随时间的变化，那你看到的就是时序可视化。这类可视化可以把序列渲染成折线、点或柱状，足够通用，几乎能展示任何类型的时序数据。

### Stat panel

stat 面板用你关心的单一数值来展示数据——例如一条序列的最新值或当前值——并可附带可选的图形 sparkline。图形 sparkline 只在 stat 可视化中可用，它是画在每个数值背景上的小时序图。如果你想实时看到某个关心数值的统计，就可以用它。例如，如果你在监控各项服务的利用率，可以用 stat 可视化展示它们的最新使用情况。

stat 面板是快速一瞥关键指标（例如应用中的高优先级缺陷数、总销售额）的好方式。

### Bar charts

柱状图让你能对分类数据作图。当你想按类别比较数据时很有用。例如，看一张浏览器市场份额的柱状图：y 轴显示 Chrome、Firefox、Safari 等不同浏览器类别，x 轴显示市场份额的数值。通过观察柱子的长短，你可以清楚地比较各浏览器的市场份额。

这只是 Grafana 众多可视化选项中的三种。想了解更多，请查看我们的[文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/?pg=grafana-for-beginners-quick-tips-to-add-a-data-source-choose-a-visualization-type-and-more&plcmt=in-text)，点击每种可视化类型可看到分步说明。你也可以看下面的视频。

## 如何创建告警

你的仪表盘再漂亮，你大概也没时间 24/7 盯着它们。相反，你可以用 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/fundamentals/?pg=blog&plcmt=body-txt) 在有东西需要你关注时收到告警。

假设你有一个电商应用，想为应用中观察到的高服务延迟创建告警：如果服务延迟大于 2 秒，你希望收到邮件告警。告警会展示上下文信息，并提供查看与该事件相关仪表盘的入口。

开始之前，进入你的 Grafana 实例并展开菜单。在菜单中找到 **Alert and IRM** 选项，点击箭头展开子菜单，然后点击 **Alerting** 选项进入告警页面。

接着，创建告警有三个基本步骤：

1. 定义一个必须满足才会触发告警的条件。为此你要创建一条[告警规则](https://grafana.com/docs/grafana/latest/alerting/fundamentals/alert-rules/?pg=blog&plcmt=body-txt)。
2. 通过建立[联系点（contact points）](https://grafana.com/docs/grafana/latest/alerting/fundamentals/notifications/contact-points/?pg=grafana-for-beginners-quick-tips-to-add-a-data-source-choose-a-visualization-type-and-more&plcmt=in-text)来配置告警应投递到哪里。
3. 配置哪些告警发往哪些联系点。这称为定义[通知策略](https://grafana.com/docs/grafana/latest/alerting/fundamentals/notifications/notification-policies/?pg=grafana-for-beginners-quick-tips-to-add-a-data-source-choose-a-visualization-type-and-more&plcmt=in-text)。

我们逐一细看。

### 定义告警规则

点击 **Manage alert rules** 选项，然后点击 **New alert rule** 按钮。

告警规则是一组用于判定何时应触发告警的评估标准。一条告警规则由以下组成：

- 选择要评估的数据集的查询与表达式。
- 查询必须达到或超过才会触发告警实例的条件（阈值）——例如观察到一定的服务延迟。
- 一个间隔，指定[告警规则评估](https://grafana.com/docs/grafana/latest/alerting/fundamentals/alert-rules/rule-evaluation/?pg=blog&plcmt=body-txt)的频率；以及一个持续时间，表示条件必须满足多久才触发告警实例。
- 其他可自定义的选项，例如设置无数据时应如何处理、通知消息等。

### 建立联系点

现在配置告警应投递到哪里。在菜单中点击 **Contact points** 选项，然后点击 **Add contact point**。

接着点击 **Create contact point** 并给联系点命名。例如，如果你想让告警发给值班 SRE，可以把联系点命名成能反映这一点的名字。然后选择你希望用来发送告警的渠道，例如邮件、webhook，或 Grafana OnCall、Slack 之类的服务。保存之前你可以测试联系点是否正常工作。

### 配置通知策略

通知策略为你提供一种灵活的方式来设计通知的处理方式，并帮助把告警噪声降到最低。借助 label matcher，告警实例会被[路由到通知策略](https://grafana.com/docs/grafana/latest/alerting/fundamentals/notifications/notification-policies/?pg=grafana-for-beginners-quick-tips-to-add-a-data-source-choose-a-visualization-type-and-more&plcmt=in-text#routing)。通知策略随后可以把[多个告警实例归组为单条通知](https://grafana.com/docs/grafana/latest/alerting/fundamentals/notifications/group-alert-notifications/?pg=grafana-for-beginners-quick-tips-to-add-a-data-source-choose-a-visualization-type-and-more&plcmt=in-text)并投递到联系点。

你可以点击 **Notification policies** 来配置通知策略。

想深入告警流程，请查看我们的 [Grafana Alerting 文档](https://grafana.com/docs/grafana/latest/alerting/set-up/?pg=grafana-for-beginners-quick-tips-to-add-a-data-source-choose-a-visualization-type-and-more&plcmt=in-text)以及下面的视频。

下图把「数据源 → 面板 → 告警」这条最小链路串起来：

```
  ┌──────────────┐   ┌────────────────┐   ┌──────────────────┐
  │ Data source  │──▶│ Panel /        │──▶│ Alert rule       │
  │ (Loki/Mimir/ │   │ Dashboard      │   │ query + condition│
  │  Prometheus) │   │ (可视化类型选择)│   │ + for duration   │
  └──────────────┘   └────────────────┘   └────────┬─────────┘
                                                   │ 触发 alert instance
                                                   ▼
                                          ┌──────────────────┐
                                          │ Notification     │
                                          │ policy（label 路由│
                                          │ + 分组）          │
                                          └────────┬─────────┘
                                                   ▼
                                          ┌──────────────────┐
                                          │ Contact point    │
                                          │ email / Slack /  │
                                          │ webhook / OnCall │
                                          └──────────────────┘
                                                           │
  仪表盘上的 Annotation（垂直虚线）◀───────────────────────┘
  记录「此时发生了什么」，供事后复盘
```

## 如何为事件加注解

Grafana 中的 *annotation*（注解）是一种在数据可视化中标注某些事件发生过的机制。可以把它想成贴在可视化上的便利贴，用来提供更多上下文、帮助团队确定下一步。

annotation 会以垂直线与图标的形式显示在所有 graph 面板上。悬停到 annotation 上时，你可以看到事件描述与事件标签，如下图所示。文本字段可以包含指向其他系统的链接，以提供更多细节。

要手动添加 annotation，在面板中你希望添加的位置点击。弹出菜单出现后，点击 **Add annotation** 选项。

在 **Description** 字段中，你可以补充关于该事件的更多细节或上下文，也可以给团队成员写明要采取的行动。例如，如果你在部署 2 分钟后观察到服务延迟大幅飙升，可以标注部署期间出了问题，并要求回滚。

填好描述后点击 **Save**。你会在可视化上看到一条垂直线和一个小箭头图标，表示 annotation 已添加。

想进一步了解在 Grafana 中使用 annotation，请查看我们的[技术文档](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/annotate-visualizations/?pg=grafana-for-beginners-quick-tips-to-add-a-data-source-choose-a-visualization-type-and-more&plcmt=in-text)以及下面的视频。

> 💡 **译注**：annotation 与 alert 常被混为一谈，但职责不同：alert 是「满足条件时主动通知你」，annotation 是「事后把事件写进时间轴」。真正好用的做法是把两者连起来——在部署流水线里通过 API 自动写入一条 annotation，这样告警飙升时你一眼就能看出是不是刚发过版。

## 到哪里继续学习

想了解更多上手 Grafana 的最佳实践？我们都准备好了。请查看完整的 [Grafana for Beginners 视频系列（YouTube）](https://www.youtube.com/watch?v=TQur9GJHIIQ&list=PLDGkOdUX1Ujo27m6qiTPPCpFHVfyKq9jT)，我们对上面的话题有更详细的讲解，以及在我们[社区页面](https://grafana.com/community/?pg=grafana-for-beginners-quick-tips-to-add-a-data-source-choose-a-visualization-type-and-more&plcmt=in-text)上分享的其他资源。

---

## 总结

**关键结论**

- 假设你有一个电商应用，想为应用中观察到的高服务延迟创建告警：如果服务延迟大于 2 秒，你希望收到邮件告警
- 例如，如果你在部署 2 分钟后观察到服务延迟大幅飙升，可以标注部署期间出了问题，并要求回滚
- 1. 定义一个必须满足才会触发告警的条件

**行文脉络**

- 如何添加数据源
- 如何选择可视化类型
- 如何创建告警
- 如何为事件加注解
- 到哪里继续学习

*（本段由正文结构与核心要点自动整理。）*

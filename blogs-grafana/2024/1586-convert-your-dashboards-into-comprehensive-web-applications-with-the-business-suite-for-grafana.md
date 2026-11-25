# 用 Business Suite for Grafana 把仪表盘变成完整的 Web 应用

> 原文标题：Convert your dashboards into comprehensive web applications with the Business Suite for Grafana
> 原文链接：https://grafana.com/blog/convert-your-dashboards-into-comprehensive-web-applications-with-the-business-suite-for-grafana/
> 发布日期：2024-09-28

---


## 核心要点

- 这可能是它成为我们最受欢迎插件之一的重要原因，下载量已超过 700 万次
- 支持的格式包括：PNG、JPG、GIF、MP4、WEBM、MP3、OGG 与 PDF
- 2. 新增一个数据源，并将其配置为 "Local" request mode
- 5. 回到你的 Grafana 仪表盘，新增一个可视化面板 —— Business Charts
- 在 GrafanaCon 2024 上我们得知，这个插件被日本宇宙航空研究开发机构（JAXA）用在他们令人屏息的登月项目中

## 导读

*Daria Volkova 是 [Grafana Champion](https://grafana.com/community/champions/?pg=blog&plcmt=body-txt)，也是 [Volkov Labs](https://volkovlabs.io/) 的联合创始人。*（全文分 11 个小节展开。）

---

[Business Suite for Grafana](https://volkovlabs.io/plugins/) 是 Volkov Labs 开发的一组定位独特的插件集合。每个插件都为广泛的业务需求提供了灵活可适配的解决方案，其范围超越可观测性，包括文件上传、构建任意类型与配置的图表、发挥 Web 设计的各个方面、视频流播放等等。

本文提供细节、示例与简短教程。你会了解每个插件做什么、别人怎么用，以及最佳的上手方式。

目前 Business Suite 由 10 个插件组成，每个都针对一项细分任务：

- Business Input 数据源
- Business Media 面板
- Business Variable 面板
- Business Text 面板
- Business News 数据源
- Business Satellite 数据源
- Business Forms 面板
- Business Charts 面板
- Business Calendar 面板
- Business Table 面板

这些插件由 Volkov Labs 支持与维护，下面我们就展示如何把它们用起来。

## Business Input 数据源

Business Suite 包含六个可视化面板。你可以用 Business Input 数据源来开始试用其中任何一个。

进入 Grafana 插件目录，一键安装即可。也可以使用[这个链接](https://grafana.com/grafana/plugins/marcusolsson-static-datasource/?pg=blog&plcmt=body-txt)。然后在你的可视化面板上选中它，为你的实验创建任意 data frame。

上面这个 data frame 示例大概是最常用的功能。但 Business Input 数据源能提供的远不止于此。它内置了 JavaScript 模块来简化数据模拟。

简而言之，该插件最新版本允许你：

- 创建不依赖特定数据源的静态可视化。
- [手动指定值，或使用 JavaScript Values Editor](https://volkovlabs.io/plugins/volkovlabs-static-datasource/panels/business-charts/) 编写代码。
- 把数据与图片直接存储在仪表盘里。
- 使用仪表盘变量与全局变量。

此外，Business Input 数据源还通过 [Grafana LLM App](https://grafana.com/grafana/plugins/grafana-llm-app/?pg=blog&plcmt=body-txt) 支持 LLM 模型（OpenAI、自定义）。配置好 LLM app 后，代码编辑器模式下会出现一个文本区域。

这个文本区域让你可以把从 LLM app（配合 OpenAI）得到的响应拿来使用，结果存放在 `context.llmResult` 中。

## Business Media 面板

[Business Media 面板](https://grafana.com/grafana/plugins/volkovlabs-image-panel/?pg=blog&plcmt=body-txt) 是一个用于渲染图片、PDF、音频与视频文件的 Grafana 插件。支持的格式包括：PNG、JPG、GIF、MP4、WEBM、MP3、OGG 与 PDF。

在 [GrafanaCon 2024](https://grafana.com/events/grafanacon/2024/grafana-used-to-monitor-japan-slim-moon-lander/?pg=blog&plcmt=body-txt) 上我们得知，这个插件被日本宇宙航空研究开发机构（JAXA）用在他们令人屏息的[登月项目](https://global.jaxa.jp/press/2024/01/20240125-1_e.html)中。

想到 Business Media 面板被选中来实时监控探测器运动，实在令人震惊。

要开始试用 Business Media 插件：

1. 安装 [Business Input 数据源](https://grafana.com/grafana/plugins/marcusolsson-static-datasource/?pg=blog&plcmt=body-txt)，并在你的可视化面板中选择它。
2. 添加一个以 "String" 格式存储图片的字段。
3. 把任意图片转换成 base64。（网上有大量免费服务可以做这件事。）把该值粘贴到 Business Input 数据源相应的字段里。
4. 选择 Business Media 可视化面板。
5. 指定 Media **type** 为 "Image"。
6. 指定包含 base64 图片的字段。
7. 在 Grafana 仪表盘上欣赏你的图片。

## Business Variable 面板

[Business Variable 面板](https://grafana.com/grafana/plugins/volkovlabs-variable-panel/?pg=blog&plcmt=body-txt) 构建在原生仪表盘变量之上。它让你把仪表盘过滤器放在一个独立面板中，并可以放在仪表盘的任意位置。

此外，Business Variable 面板提供多种布局与丰富的选项，包括最小化、slider、按钮以及高级树形视图布局。在树形视图布局中，你可以添加多个标签页、搜索与过滤。Grafana 的 thresholds 特性也受支持。

仪表盘重定向是该面板轻松解决的、最受欢迎的用例之一。

这个能力让对应的仪表盘能按变量值打开。例如，当 Business Variable 面板显示一组设备列表、而每台设备都需要一个专门的仪表盘时，这就很有用。

当用户在 Business Variable 面板中选择某台设备时，对应的仪表盘就会打开。

你可以找到[分步教程](https://volkovlabs.io/plugins/volkovlabs-variable-panel/redirect/?pg=blog&plcmt=body-txt)，不过上手这个面板最好的方式是阅读插件文档中的 [Display Mode 一节](https://volkovlabs.io/plugins/volkovlabs-variable-panel/layout/)。

## Business Text 面板

[Business Text 面板](https://grafana.com/grafana/plugins/marcusolsson-dynamictext-panel/?pg=blog&plcmt=body-txt) 让你把 Web 设计带进 Grafana 仪表盘。你可以使用 handlebars、Markdown、HTML 与 CSS 创建任意复杂度的样式。

但这只是冰山一角。在我们为插件加入使用自定义 JavaScript 代码的能力之后，它就变成了 Grafana 仪表盘内的一个迷你开发框架。

这可能是它成为我们最受欢迎插件之一的重要原因，下载量已超过 700 万次。（不必只听我们说。一位社区成员最近形容这个插件「[有用得离谱](https://community.grafana.com/t/recommendation-business-text-panel-for-javascript-shenanigans/125839/?pg=blog&plcmt=body-txt)」。）

借助外部库能力，像 Flowchart 这样备受喜爱的面板可以重获新生。只要导入相应的外部库，然后编写直接调用该 Flowchart 库的代码即可。

我们的文档详细描述了这一用例，请[在这里查看](https://volkovlabs.io/plugins/volkovlabs-dynamictext-panel/external/#flowchart)。

想开始使用这些强大的工具，可以看看[我们的演示服务器](https://echarts.volkovlabs.io/d/ddtpy13k0obggc/business-news?orgId=1)。该服务器上有一个仪表盘，用于展示来自 Business News 数据源的新闻，并用 Business Text 面板把它们呈现在 Grafana 仪表盘上。你可以随意以编辑模式打开任何面板，看看自己能做到什么程度。

## Business News 数据源

[Business News 数据源](https://grafana.com/grafana/plugins/volkovlabs-rss-datasource/?pg=blog&plcmt=body-txt) 是一个 Grafana 插件，用于获取 RSS/Atom feed，并允许你用 Business Text 及其他可视化面板来呈现它们。

使用 Business News 数据源，你的 Grafana 仪表盘可以展示来自各种网络资源的最新新闻与更新。例如，下图中的仪表盘接入了五个在线项目，让你随时了解任何新动态。

Business News 面板支持仪表盘变量与全局变量。下图中编号 1 的 Business Variable 面板就演示了这一点，它可以在 Volkov Labs、Grafana 与 News 频道之间切换。

配置 Business News 数据源时，需要指定 Name 与 Feed URL，如下图所示。

## Business Satellite 数据源

[Business Satellite 数据源](https://grafana.com/grafana/plugins/volkovlabs-grapi-datasource/?pg=blog&plcmt=body-txt) 便于访问 Grafana 配置数据库——存放所有 Grafana 设置、元数据、告警与 annotation 的中心仓库。

默认情况下，Grafana 提供 widget，即通过一个不可见的数据源工作的预定义可视化面板。widget 不可自定义。而用 Business Satellite 数据源，你可以访问 Grafana API 并在任意可视化面板上展示结果，这意味着你可以按自己的用例想怎么玩就怎么玩。

目前 Business Satellite 数据源支持以下 API 调用：

- Annotations
- Dashboards metadata
- Data sources
- Alerts
- Health information
- Organization users

我们用这个插件在 table 可视化中展示告警与 annotation 历史，并可以按设备名、位置或用户等多种条件过滤。

该插件还允许你创建一种特定设置，从一个 Grafana 仪表盘操作多个 Grafana 实例。在这种设置下，你可以建一个 Grafana 仪表盘来集中分析所有其他 Grafana 实例。例如，你可以确认各实例使用的是正确的 Grafana 版本、查看最近的改动（谁改的、改了什么、什么时候改的）等等。

上手 Business Satellite 数据源最好的方式是：

1. 从 Grafana 插件目录安装 [Business Satellite 数据源](https://grafana.com/grafana/plugins/volkovlabs-grapi-datasource/?pg=blog&plcmt=body-txt)。
2. 新增一个数据源，并将其配置为 "Local" **request mode**。

*用 Local 模式快速上手 Business Satellite 数据源。*

1. 添加一个可视化面板，并连接到刚创建的 Business 数据源。
2. 逐一查看所有可用的 request type 及其获取的数据。

## Business Charts 面板

借助由 [Apache ECharts 库](https://echarts.apache.org)驱动的 [Business Charts 面板](https://grafana.com/grafana/plugins/volkovlabs-echarts-panel/?pg=blog&plcmt=body-txt)，你可以构建任意类型的高度可定制图表，从简单的折线、柱状、雷达图与 theme river，到地图与 3D 仿真。

每个元素都可配置。例如，你可以设置字体样式、颜色、间距、位置、动画，以及任何你想得到的属性。我们至今还没找到这个面板里**不能**定制的东西。图表可以是动态的，也可以从一种形态变换为另一种。

上手 Business Charts 最好的方式是：

1. 访问[我们的演示项目](https://echarts.volkovlabs.io/)。
2. 选择任意图表类别，点 "click for more" 链接。
3. 向下滚动查看所选类别中可用的示例，并以 'Edit' 模式打开你喜欢的任意图表。
4. 打开 **Code** 一节，复制 **Function** 内容（Ctrl+A、Ctrl+C）。
5. 回到你的 Grafana 仪表盘，新增一个可视化面板 —— Business Charts。
6. 用刚复制的内容替换 **Function** 选项（Ctrl+A、Ctrl+V）。
7. **Save**、**Apply**，你就会在 Grafana 仪表盘上看到同样的图！
8. 开始试验代码，达到你需要的样式与功能。我们的[文档](https://volkovlabs.io/plugins/volkovlabs-echarts-panel/)可以帮你继续深入。

## Business Forms 面板

[Business Forms 面板](https://grafana.com/grafana/plugins/volkovlabs-form-panel/?pg=blog&plcmt=body-txt) 是一个概念上全新的 Grafana 插件。它是第一个允许你直接在自己的 Grafana 仪表盘中插入与更新应用数据、以及修改配置的插件。

有了这个插件，你可以把任意 Grafana 仪表盘转成功能完整的 Web 应用。例如，如果你的仪表盘在监控设备性能，并且能在某项指标超出范围时报警（比如温度过高），那么仪表盘用户就可以留在 Grafana 里发送信号、打开风扇（以降低温度）。

另一个例子是用仪表盘收集数据点，比如用户对最新改动的反馈，或数据库中的任何变化（新增/更新的指标值）。

这个插件面向已经有明确需求的高级用户。而「有需求」正是上手这个插件的好起点。过去两年里，我们仔细聆听社区需求，最终形成了一套能解决我们所知用例的数据流。

另外要特别提到：在[插件文档](https://volkovlabs.io/plugins/business-forms/servers/)中，我们分享了五个基础 API server 的开箱即用代码，你可以复制粘贴到自己的项目里：

- InfluxDB API
- JSON
- MySQL
- Node-RED
- PostgreSQL

这应该能为你的编程之路提供一个好的起点。

## Business Calendar 面板

想象一下，把你每天分析的所有信息碎片整齐地组织在一个地方。为什么不把日程、重要事件与发布时间也加进来呢——用 Business Calendar 面板，并把它与过滤器等其他 Grafana 特性无缝集成。

[Business Calendar 面板](https://grafana.com/grafana/plugins/marcusolsson-calendar-panel/?pg=blog&plcmt=body-txt) 把 [Big Calendar](https://github.com/jquense/react-big-calendar) 库带进 Grafana，兼具现代设计与出色性能。除许多其他特性外，你可以享受：

- 直观的多语言工具栏
- 合并来自任意数据源的数据的能力
- 基于 Grafana thresholds 的事件着色
- 跨所有仪表盘显示指定时间段的 annotation

你可以在我们的演示服务器上通过[这个链接](https://echarts.volkovlabs.io/d/cdtmkqipv7mdcc/business-calendar?orgId=1)开始试用 Business Calendar 面板。

## Business Table 面板

我们创建 [Business Table 面板](https://grafana.com/grafana/plugins/volkovlabs-table-panel/?pg=blog&plcmt=body-txt)，是为了简化用户与表格化数据的交互。目前的主要特性包括：

- 汇总大量数据
- 带可展开/折叠元素的树形视图
- 支持多个 data frame 视图的标签页
- 集成了 Grafana 的 thresholds

上手一个插件最好的方式，是阅读[我们博客文章](https://volkovlabs.io/blog/business-table-1.2.0/)里关于其首个版本的详细说明。

下图示意 Business Suite 各插件在数据流中的角色分工：

```
  ┌──────────────────── 数据来源 ────────────────────┐
  │ Business Input   静态 data frame / JS / LLM 结果  │
  │ Business News    RSS / Atom feed                  │
  │ Business Satellite  Grafana 自身 API（告警/注解）  │
  │ 以及任意 Grafana 数据源                            │
  └────────────────────────┬─────────────────────────┘
                           ▼
  ┌──────────────────── 呈现与交互 ──────────────────┐
  │ Business Charts / Media / Text / Table / Calendar │
  │ Business Variable（过滤器、重定向）                │
  └────────────────────────┬─────────────────────────┘
                           ▼
  ┌──────────────────── 写回 ────────────────────────┐
  │ Business Forms → 通过 API server 写入外部系统      │
  │ (JSON / MySQL / PostgreSQL / InfluxDB / Node-RED) │
  └──────────────────────────────────────────────────┘
```

> 💡 **译注**：Business Suite 的关键价值在于把 Grafana 从「只读的看板」推向「可交互的应用外壳」：Business Input / News / Satellite 解决「数据从哪来」，Charts / Text / Media / Table / Calendar 解决「怎么展示」，Forms 解决「怎么把操作写回去」。需要注意这些插件都是社区插件（由 Volkov Labs 维护，而非 Grafana Labs 官方出品），升级 Grafana 大版本前建议先在测试环境验证兼容性。

## **未来会怎样？**

我们始终关注最新的 Grafana 新闻与即将推出的特性，以确保我们的插件与最新的 Grafana 更新兼容。我们的[公司博客](https://volkovlabs.io/blog/)是跟进插件新版本、新特性与演示的最佳渠道。

我们计划继续扩展和改进现有插件，而 Grafana 社区是帮助我们判断每个插件下一步该做什么的绝佳资源。

我们会仔细研究在 YouTube 频道与 GitHub 仓库收到的所有问题，并把其中许多作为灵感来源。基于三年来与社区的积极互动，我们可以断言，这些点子永远不会枯竭。

Grafana 是一款独一无二的、了不起的工具，可以成为你 Web 应用开发的中心。我们与它有富有成效的合作经验，并将继续一起探索、一起创造！Bravo Grafana！

*想和社区分享你的 Grafana 故事与仪表盘吗？请写信到* *[stories@grafana.com](mailto:stories@grafana.com)**。*

---

## 总结

**关键结论**

- 这可能是它成为我们最受欢迎插件之一的重要原因，下载量已超过 700 万次
- 支持的格式包括：PNG、JPG、GIF、MP4、WEBM、MP3、OGG 与 PDF
- 2. 新增一个数据源，并将其配置为 "Local" request mode

**行文脉络**

- Business Input 数据源
- Business Media 面板
- Business Variable 面板
- Business Text 面板
- Business News 数据源
- Business Satellite 数据源
- Business Charts 面板
- Business Forms 面板

*（本段由正文结构与核心要点自动整理。）*

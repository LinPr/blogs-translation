# Grafana v7.0 发布：全新插件架构、可视化、Transformations、原生 Trace 支持等

> 原文标题：Grafana v7.0 released: New plugin architecture, visualizations, transformations, native trace support, and more
> 原文链接：https://grafana.com/blog/grafana-v7-0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/
> 发布日期：2020-05-19

---

## 核心要点

- Grafana 7.0 已正式 GA，三条主线是统一数据模型（unified data model）、新插件平台（Plugins Platform）和原生 Trace 支持。
- 统一数据模型把 unit、min、max、thresholds、data links、decimals、value mappings 收敛成一套字段配置，取代此前每个可视化各自一套 override 规则的碎片状态。
- 插件平台交付三件东西：`@grafana/ui` React 组件库（Storybook 文档 + NPM 发布）、`@grafana/toolkit` CLI（脚手架/开发/测试）、以及可选的后端插件能力（把查询逻辑放到后端，从而自动获得告警支持）。
- Tracing 提供 Jaeger 数据源支持，并允许 Loki 从日志行里识别 traceID 后直接跳到 Jaeger 或 Zipkin 的 trace 时间线。
- Transformations 是「史上最受期待的功能之一」：用一串 point-and-click 操作对非时序数据做 join、pivot、filter、重命名和计算，可跨多个 query 合并到同一个 panel。
- 新 Panel Inspector 让所有 panel（含社区插件）都能看原始数据、查询统计，并「Download as CSV」——此前该能力只存在于 Graph 与 Table panel。

## 导读

这篇是 Grafana 7.0 的 GA 公告，回答的是「7.0 到底变了什么、为什么这么改」。三条主线各有各的痛点：统一数据模型解决的是一堆可视化各自定义 override 规则的混乱，插件平台解决的是「写插件需要懂 webpack」的门槛，Trace 支持解决的是分布式系统里 metrics、logs、traces 三张皮的问题。读完你会知道 7.0 之后面板配置的心智模型该怎么调整、插件作者的工作流变了什么，以及为什么 Transformations 和 Panel Inspector 会被放在同一版里发布。

---

我们非常高兴地宣布 Grafana 7.0 正式发布（general availability）。Grafana 的创造者 Torkel Ödegaard 在 GrafanaCONline 期间主持了 [7.0 的完整演示](https://grafana.com/go/grafanaconline/grafana-7.0-release/?pg=blog&plcmt=body-txt)，你可以点播观看。

Grafana v7.0 的目标是扩展 Grafana 平台：让老用户用起来更简单、更一致，让不熟悉 Grafana 的人觉得直观、易上手。这个版本包含了大量增强，用来简化自定义插件的开发，并大幅提升可视化的能力、速度和灵活性。

[获取 7.0](https://grafana.com/get/?utm_source=blog&utm_campaign=v70)

想开始用 Grafana 7.0？[观看这场 webinar](https://grafana.com/go/getting-started-with-grafana/?pg=blog&plcmt=body-txt) 了解界面与配置的演示。你也可以用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=grafana-v7-0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more&plcmt=in-text) 在几分钟内上手。我们推出了新的免费与付费 Grafana Cloud 方案，覆盖各种使用场景——[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

## 主要亮点

以下是 7.0 中我们比较兴奋的几个特性：

- [**UX 增强与统一数据模型：**](#ux-enhancements-and-unified-data-model) 增强的 UX 与可视化选项，带来更好的一致性与可用性，包括新的 table panel、新的网格布局引擎，以及改进的面板编辑体验。数据可视化现在基于特定的数据配置（min/max/mean 图等），在整个 Grafana 内提供更好的一致性。
- [**插件平台：**](#plugins-platform) 进阶的平台让用户能更快、更高效地创建新插件。
- [**Tracing：**](#tracing) 支持 Jaeger 数据源；在 Loki 内关联 traceID，缩短平均修复时间（mean time to resolution）。
- [**Transformations：**](#transformations) 新的 Transformations 能力让用户超越数据可视化本身，对各类数据进行变换。
- [**Inspect 与导出：**](#inspect-and-export) 新的数据检查功能让用户查看、导出（CSV）panel 背后的原始数据，并对其进行简单变换（如 pivot 和 join）。
- [**AWS CloudWatch Logs：**](#aws-cloudwatch-logs) 新增对 AWS CloudWatch Logs 的支持。
- [**Usage Analytics 与 Presence：**](#usage-analytics-and-presence) 这项 Enterprise 功能帮助大公司更好地了解其用户、dashboard 和数据源的行为与使用情况。你现在可以快速弄清还有谁正在查看同一个 Grafana dashboard。

### UX 增强与统一数据模型

#### UX 增强

7.0 发布后，用户可能会注意到 dashboard 和 panel 看起来有点不一样——更直观、更简单，我们也认为更好看一些。

我们重新设计了 Panel Editor，让整个 Grafana 的体验保持一致。这些更新也通过以下方式让自定义 panel 与 dashboard 更容易：

- **新的 table panel**，支持水平滚动与列宽调整。用户可以在编辑器里折叠/展开、重排、隐藏、重命名列，从而只看到自己需要关注的内容。这个新 panel 还支持新的单元格显示模式，比如在单元格里显示 bar gauge。

- 新的**自动布局模式（auto layout mode）**，让为各种格式（表格、非时序数据、图表）调整 panel 尺寸变得更容易。

- 可以**覆盖时区（override the time zone）**，用于控制 dashboard 中日期与时间值的显示。一个好处是你可以指定被监控服务或系统所在的本地时区，这在监控跨多个时区运行的系统时很有帮助。
- 全新的图标

#### 统一数据模型

Grafana 7.0 引入了新的统一数据模型，可以用 unit、min、max、thresholds、data links、decimals、units 或 value mappings 这类属性来定义特定的数据配置。这是一个令人兴奋的改进，因为在旧版本 Grafana 中，每个可视化都有略微不同的方式来实现「让所有数据显示设置都由数据驱动」以及 override 规则。现在用户有了一致的方式来定义数据源、约定、用户默认值和 override 规则。

### Tracing

随着组织不断拆解单体架构、转向更具扩展性和敏捷性的微服务环境，它们也面临分布式架构带来的新挑战。具体来说，复杂架构中海量的数据让「下游服务如何引发系统级问题」变得难以理解。而且由于产生的数据量大了太多，在故障期间只依赖日志实在太费时间。为此，你需要对整套系统的完整视图。

7.0 中的 **Tracing** 功能正是为解决这个问题而生：它提供对 trace 数据的完整原生支持，让你获得连接并可视化 metrics、logs 和 traces 的无缝统一体验。Tracing 让工程师能详细看到单条 trace 如何穿过你的分布式系统。

你可以直接在 Explore 中使用新的 trace 视图搜索特定 trace，也可以配置 Loki 从日志行中识别 trace ID，并直接链接到从 Jaeger 或 Zipkin 数据源拉取的 trace 时间线。

下图是这条关联链路：

![7.0 的 Trace 关联路径：日志行里出现 traceID，Loki 识别后由 Grafana 直接向 Jaeger/Zipkin 数据源拉取该 trace 的时间线，在 Explore 里与日志上下文并排呈现。](/images/posts/grafana/415-grafana-v7-0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/01-trace-correlation.svg)

### 插件平台

新的 Plugins Platform 让所有 Grafana 用户都能指数级更快地构建高质量插件。在新的 Plugins Platform 中你会看到：

- [**新的 React 组件库**](https://developers.grafana.com/ui?pg=grafana-v7-0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more&plcmt=in-text)提供一致的框架，让用户更简单、更快速地创建插件。这也带来更好的一致性，使 Grafana 团队能轻松支持和改进社区构建的插件。新的 [@grafana/ui 组件库](https://developers.grafana.com/ui?pg=grafana-v7-0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more&plcmt=in-text)用 Storybook（可视化文档）编写文档，并已在 NPM 上发布。
- **新的插件构建工具** [@grafana/toolkit](https://www.npmjs.com/package/@grafana/toolkit) 提供一个简单的 CLI，帮助插件作者快速搭建脚手架、开发和测试插件，而无需操心配置细节。我们做这个是因为：现在创建插件不再是「苦力活」，也不再依赖 webpack 专家。任何人都能轻松创建插件。
- **新的数据格式**基于更通用的结构，因而可以返回不同类型的数据，例如 JSON 或静态资源这类非时序数据（也就是说，用户可以用非时序数据创建 panel 和 dashboard）。这些新数据格式有更通用的结构，可以容纳不同形态的时序、表格以及其他类型。
- **支持后端插件**：用户可以选择为自己的数据源插件增加后端组件，并在其中实现查询逻辑，从而自动为插件启用 Grafana 的告警能力。

这个 Plugin Platform 的设计面向所有人——从用了多年 Grafana 的资深用户，到刚刚上手 Grafana 的新人。为了帮助大家入门，我们上线了全新的教程平台。我们会持续往里补充更多教程，现在可以先试试这几篇：

- [构建 panel 插件](https://grafana.com/tutorials/build-a-panel-plugin/?pg=grafana-v7-0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more&plcmt=in-text)
- [构建数据源插件](https://grafana.com/tutorials/build-a-data-source-plugin/?pg=grafana-v7-0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more&plcmt=in-text)

### Transformations

这是我们历史上被要求最多的功能之一。现在你可以在几秒内把非时序数据（例如 JSON 文件，甚至简单的查找表）转换成表格，无需任何定制或额外开销。更进一步，你还可以把非时序数据与 Grafana 中的任何其他数据组合起来——无论是来自外部数据库的数据，还是你现有某个 dashboard 里已经存在的 panel 数据。

通过串联一组简单的 point-and-click 变换，你就能对各类数据做 join、pivot、filter、重命名和计算，从而快速定制 panel。

Transformations 对有大型 dashboard 的现有用户，或需要对非时序数据跑复杂查询的团队特别有用，因为它允许跨多个 query 做操作，并能把此前缺失的数据源补充进同一个 panel。

下图是数据从多个 query 汇入一个 panel 的路径：

![Transformations 的位置：多个 query（时序、JSON/查找表）先各自返回数据，再经过一串变换（join / pivot / filter / rename / calculate）合并成统一结构，最后才交给 panel 与统一数据模型渲染。](/images/posts/grafana/415-grafana-v7-0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/02-transformations.svg)

### Inspect 与导出

用新的 **Panel Inspector**，你可以做简单的原始数据变换，比如 join、查看、查询统计或详细执行数据。Panel Inspector 也内置于所有内部与外部社区插件中。

此前，「Download as CSV」只作为 Graph 与 Table panel 的定制功能存在。现在借助 7.0 的统一数据模型与处理能力，你可以把所有 panel 下载为 CSV。

### AWS CloudWatch Logs

我们为最受欢迎的云厂商数据源之一 AWS CloudWatch Logs 增加了日志支持。有了这项补充，Grafana 能为所有在 AWS 上运行的用户改善可观测性，因为现在在 Grafana 里并排排查 CloudWatch 的指标与日志变得更容易了。

### Usage Analytics 与 Presence

这项「用 Grafana 看 Grafana」的 Enterprise 功能，帮助我们的企业客户更好地了解其用户、dashboard 与数据源的行为和使用情况。

这些洞察帮你回答这类问题：

- dashboard 太多了，怎么找到对的那个？
- 怎么找到热门的 dashboard？
- 怎么找到出错的 dashboard？
- 怎么识别没人在用的 dashboard？
- 这个 dashboard 是谁创建的、谁最后查看过？

用户可以点击顶栏的 Dashboard Insights 按钮查看 dashboard 使用情况。

该 dashboard 包含两个重要部分：

- **Stats：** 显示最近 30 天的每日查询数与错误数。
- **Users & activity：** 显示最近 30 天的每日查看数、dashboard 上的最近活动，以及近期用户（上限 20 人）。

用户打开 dashboard 时，会看到一个 presence 指示器，显示还有谁在查看同一个 dashboard。他们可以打开 dashboard 使用统计抽屉查看最近的 dashboard 使用情况。类似 Google Docs，这会显示当前正在查看同一 dashboard 的用户，对大型组织在排障/故障期间很有用。

> 💡 **译注**：这三件事（统一数据模型、Transformations、Panel Inspector）之所以在同一版发布，是因为它们共享同一个前提：Grafana 内部的数据表示从「每个可视化自己解析查询结果」变成了「统一的 DataFrame 结构」。旧版里 Graph panel 拿到的是时序点阵、Table panel 拿到的是表格、Singlestat 拿到的是单个值，各自写一套 override 逻辑，所以「统一 CSV 导出」这类跨面板能力根本无从实现——没有共同的中间格式可以导出。有了统一结构之后，Transformations 才能写成「对 DataFrame 做变换」的通用算子而不是绑死在某个 panel 上，Panel Inspector 也才能对所有 panel 一视同仁。代价是一次破坏性重构：7.0 升级时大量第三方 panel 插件需要适配新接口，这也是升级文档里反复强调要先检查插件兼容性的原因。

## Changelog

新特性、变更与 bug 修复的完整列表见 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

## 升级 Grafana

[今天就在云端下载或试用 Grafana 7.0](https://grafana.com/get/?utm_source=blog&utm_campaign=v70&pg=grafana-v7-0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more&plcmt=in-text)。

升级 Grafana 安装的更多信息请参考 [Upgrading](https://grafana.com/docs/grafana/latest/installation/upgrading/?pg=grafana-v7-0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more&plcmt=in-text)。

想开始用 Grafana 7.0？[观看这场 webinar](https://grafana.com/go/getting-started-with-grafana/?pg=blog&plcmt=body-txt) 了解界面与配置的演示。

## 感谢社区

衷心感谢所有通过提交 PR、bug 报告和反馈做出贡献的 Grafana 用户！

---

## 总结

- **7.0 的实质是一次数据层重构**：统一数据模型不只是「配置项统一了」，而是把 panel 的输入固化成统一结构，后续的 Transformations、全 panel CSV 导出、Panel Inspector 都建立在这个前提上。
- **插件平台改变的是准入门槛**：`@grafana/ui` + `@grafana/toolkit` 把「写插件要自己配 webpack」变成 `npx` 一条命令，后端插件则让数据源插件不必再自己实现告警。
- **Trace 支持的关键是「串起来」而不是「能看 trace」**：7.0 的价值在于 Loki 日志行里的 traceID 能一键跳到 Jaeger/Zipkin 的时间线，把日志上下文与调用链放在同一个视图里。
- **升级前必须检查插件兼容性**：数据模型重构让部分第三方 panel 插件需要适配，这是 7.0 升级中最容易踩的坑。
- **Transformations 解决的是「一个 panel 只能有一个 query 形状」**：它把 join/pivot/filter 从「去后端写 SQL」搬到前端，适合快速组合，但不适合代替后端的重度聚合。
- 一句话：7.0 把 Grafana 从「能画很多图的 dashboard 工具」推向了「有统一数据模型的观测前端」。

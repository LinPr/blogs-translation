# 用 Embrace 数据源插件在 Grafana 中实时可视化移动 App 数据

> 原文标题：Visualize real-time mobile app data with the Embrace data source plugin for Grafana
> 原文链接：https://grafana.com/blog/visualize-real-time-mobile-app-data-with-the-embrace-data-source-plugin-for-grafana/
> 发布日期：2023-02-14

---

## 核心要点

- Embrace 发布面向 Grafana 的数据源插件，移动端的 golden signals（崩溃率、崩溃次数、受影响用户占比、App 版本升级率）可以直接在 Grafana 里查询与可视化。
- 插件内部配置的是一个「Embrace Metrics API」数据源，用 PromQL 查询，可与其他 300+ Grafana 插件的数据在同一块 dashboard 上混排。
- 插件自带一套开箱即用的 dashboard，覆盖崩溃相关指标与 KPI，其他团队不必再单独登录 Embrace。
- 支持把多个 Embrace AppID（多框架、多平台）的信号放在一起做趋势对比，也能与业务分析数据拼接。
- 安装只需从 Grafana 插件目录下载插件并填入 Embrace API key，无需额外部署组件。

## 导读

移动团队的数据往往自成孤岛：崩溃率、版本采用率这些指标停留在移动侧的平台上，而 SRE 与平台团队看的是基础设施指标，两边对不上，故障发生时没人能立刻回答「用户到底受了多大影响」。这篇公告介绍了 Embrace 为 Grafana 提供的数据源插件，它把移动端的 golden signals 通过 PromQL 暴露给 Grafana，让移动数据与后端指标出现在同一块面板上。读完你会知道这个插件补的是哪块盲区、它自带什么、以及几分钟内怎么装起来。

---

*Chakshu Mehta 是 Embrace 的首席产品营销，负责为其面向移动端的体验工程解决方案制定并执行市场策略。她有十年为各类 B2B 初创公司与企业级方案制定发布与信息传达策略的经验，覆盖销售科技、应用安全与 DevOps 等领域。*

客户选择 Embrace，是为了帮助移动开发团队打造出色的移动 App 体验。Embrace 提供一流的移动洞察，帮用户对问题排优先级、理解问题并解决问题，这一切最终都指向更好的开发决策。

但在现代软件工程里，没有哪个团队活在真空里。要构建出色的用户体验，通常需要与专业化团队（比如服务端应用团队、商业智能、数据科学、产品分析）协作分析更广的数据集，而这些团队往往各有各的数据源和平台。[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 在大多数交付优秀开源软件的公司里几乎无处不在，全球数以百万计的工程师用它做可观测性、可靠地运行自己的应用、服务和基础设施。所以当我们思考如何为客户构建一个开箱即用、能合并多源数据的体验时，Grafana 是自然而然的选择。

今天，我们很高兴推出全新的 Embrace data source plugin for Grafana。现在移动团队有了一条简单的路径，可以直接在 Grafana 里可视化与分析 Embrace 的移动 golden signals，把移动 App 的健康与性能实时、端到端地与 [Grafana 300+ 插件](https://grafana.com/grafana/plugins/?pg=visualize-real-time-mobile-app-data-with-the-embrace-data-source-plugin-for-grafana&plcmt=in-text)中的任意数据放在一起看。

## 为什么是 Embrace + Grafana？

把 [Embrace](https://embrace.io/) 与 Grafana 一起使用，移动工程师现在可以实时把关键 golden signals 共享给 SRE、DevOps 和平台工程师，消除移动数据缺失造成的盲点，真正获得横跨前端、后端及其间一切的最终用户体验的全栈可见性。

团队可以在 Grafana 中把 Embrace 移动指标与既有数据无缝关联，例如相关日志、基础设施健康指标，以及来自 App 依赖的其他遥测。有了端到端可见性，团队能改善跨团队协作、更快定位问题并找到根因，最终改善终端用户体验。

通过集成 Embrace 插件，构建出色移动体验的公司可以利用 Grafana 丰富的查询、dashboard 与可视化工具生态，解决这些常见问题：

#### 1. 把移动 golden signals 加进现有运维 dashboard，获得关键服务与面向客户行为的端到端视图

装上 Embrace 插件后，它会配置一个 Embrace API 数据源，你可以在其他 dashboard 的 panel 中把它与混合数据源一起使用。这意味着你可以在同一块 dashboard 上，把崩溃率等 golden signals（后续还会增加更多）的即时影响，与后端服务或基础设施健康指标放在一起理解。

假设你的 auth 服务开始失败。运维团队和值班工程师现在能立刻理解这对崩溃率、错误率或其他关键指标的影响（更多数据即将到来）。这不仅意味着更准确的影响分析，也意味着问题修复后，你能在 App 上确认恢复情况。

新增一个指标 panel 的方式是：添加新 panel，把数据源选为 Embrace Metrics API。Embrace Metrics API 使用 PromQL 查询，因此你可以用这门查询语言写查询或做运算。

#### 2. 开箱即用的移动 golden signals dashboard——不必把其他团队赶去 Embrace

Embrace 插件自带一套 App 健康与性能 widget，放在一个开箱即用的 Embrace Metrics API dashboard 里，用于在指定时间范围内可视化关键崩溃指标与 KPI。随插件打包、带预置 dashboard 的指标包括：

- 无崩溃会话占比
- 崩溃总次数
- 用户影响指标与占比
- App 版本采用率

我们每天都在往 API 里加新指标，所以更细的粒度和更多指标即将到来！

#### 3. 把多个框架、多个 App 平台与业务分析数据合到一处

借助 Grafana 强大的可视化与查询能力，移动开发团队可以灵活地拿多个 Embrace AppID 的信号放在一起对比。想在这些 App 之间做趋势分析？Grafana dashboard 就能给你。或者，把这些数据与来自任意 Grafana 插件的数据合并，为从移动团队到高管团队的每个人构建跨 App、由分析驱动的 dashboard。

> 💡 **译注**：这里的关键设计是「插件即数据源」而不是「插件即导出」。如果 Embrace 只是把指标定期推给 Prometheus，数据结构就被提前固化；做成数据源插件后，Grafana 在每次渲染面板时才发 PromQL 过去查，移动团队新增的指标不需要重新配置采集链路就能被看到，也能和基础设施指标共用同一套 dashboard 变量与时间选择器。

## 如何安装 Embrace data source plugin for Grafana

Embrace data source plugin for Grafana 安装简单，能让你以最小配置查询 Embrace Metrics API。要开始，只需从 [Grafana 官网](https://grafana.com/grafana/plugins/embraceio-metric-app/?pg=visualize-real-time-mobile-app-data-with-the-embrace-data-source-plugin-for-grafana&plcmt=in-text)下载 Embrace 插件，用你的 Embrace API key 完成安装，就能立即访问实时流入的 Embrace 指标。具体上手可以参考 [Embrace 的 Grafana 文档](https://embrace.io/docs/embrace-api/grafana_integrations/)。

## 进一步了解 Embrace 插件

Embrace plugin for Grafana [现已可用](https://grafana.com/grafana/plugins/embraceio-metric-app/?pg=visualize-real-time-mobile-app-data-with-the-embrace-data-source-plugin-for-grafana&plcmt=in-text)，面向所有 Grafana 与 Embrace 客户。更多信息可以[向 Embrace 申请演示](https://go.embrace.io/PART-Grafana-RAD_1GO.html)，或访问 [embrace.io](http://embrace.io) 了解。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路与 dashboard 最省事的方式。你可以* *[注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)* *免费永久额度，并了解我们面向各种场景的方案。*

---

## 总结

- **补的是数据孤岛，不是采集能力**：移动端的崩溃与版本数据本来就有，缺的是把它拉进团队已经在用的 Grafana 里，与后端指标同屏比较。
- **PromQL 是这层集成的通用语**：Embrace Metrics API 走 PromQL，意味着你既可以直接手写查询，也能复用团队已有的 PromQL 习惯与面板模板。
- **开箱 dashboard 降低的是「第一屏」成本**：崩溃率、崩溃次数、受影响用户占比、版本采用率这四类是移动团队最先要看的东西，装完就有，不必先从零搭面板。
- **混合数据源是主要价值点**：当 auth 服务开始失败时，能在同一张图上看到后端错误率与移动端崩溃率同步抬头，才是「端到端影响分析」的实质。
- **一句话**：这类插件的意义不在于多一个数据源，而在于让移动团队与 SRE 看同一块屏幕。

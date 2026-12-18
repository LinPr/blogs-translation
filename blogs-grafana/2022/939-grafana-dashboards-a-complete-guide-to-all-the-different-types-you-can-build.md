# Grafana 仪表盘：可构建的各类仪表盘完全指南

> 原文标题：Grafana dashboards: A complete guide to all the different types you can build
> 原文链接：https://grafana.com/blog/grafana-dashboards-a-complete-guide-to-all-the-different-types-you-can-build/
> 发布日期：2022-06-07

---

## 核心要点

- 仪表盘「建起来容易、管起来难」：Grafana 当前的文件夹结构只支持一级目录，不能建子文件夹，这是整理仪表盘时最硬的约束。
- 监控类仪表盘可以收敛到 USE（利用率 / 饱和度 / 错误）与 REDS（请求 / 错误 / 耗时 / 饱和度，即 Four Golden Signals）两套方法上：前者面向硬件资源，后者面向服务与用户体验，且 REDS 才是告警的主要来源。
- 「仪表盘即代码」（dashboards as code）在 2022 年仍只覆盖部分面板与可视化选项，落地的两条路径是 HTTP API 与 provisioning——后者需要访问服务器文件系统，因此在 Grafana Cloud 上不可用。
- 指标探索仪表盘用 4 条聚合查询（avg、sum、rate 均值、rate 合计）重复渲染每个指标，是熟悉一个新数据源最快的手段。
- 大屏仪表盘追求「一眼的情绪读数」而非细节；报告仪表盘（Reporting）是 Grafana Enterprise 专属功能，输出物是邮件里的 PDF。
- 旧式告警面板在 Grafana 9 仍可回退使用，Grafana 10 会正式移除；替代方案是 Grafana 8 引入的统一告警与 state timeline 面板。

## 导读

这篇长文回答一个具体问题：Grafana 仪表盘到底能分成哪几类，以及分好类之后该往文件夹里怎么放。作者先按用途把仪表盘拆成十几种——从 USE/REDS 监控面板、概览与下钻、业务旅程、研发草稿、指标探索，一直到大屏、报告、告警分析与元监控——再给出自己的 homelab 目录结构作为示例。读完之后，你手上应该有一份覆盖自家业务场景的清单，以及一套能落到「文件夹 + 命名约定 + 标签」上的分类依据。

---

> *编者注：本文于 2023 年 1 月 9 日更新，以反映最新的版本。*

关于使用 Grafana，有一个放之四海而皆准的事实：仪表盘创建起来很容易，组织起来却不那么容易。

随着组织规模扩大，仪表盘无序膨胀（dashboard sprawl）的风险很高——它们会变成一团无法管理的乱麻。用户数量增长时，仪表盘产出也随之增长。

我们的[仪表盘管理指南](https://grafana.com/docs/grafana/latest/best-practices/best-practices-for-managing-dashboards/?pg=blog&plcmt=body-txt)概述了有助于整理仪表盘的功能，但仍然存在两个痛点：

1. 关于用户如何对 Grafana 仪表盘进行分类和归组，缺少细节、示例和观点。
2. Grafana 目前的仪表盘文件夹结构是有限的：你不能创建子文件夹，只能有一级文件夹。如何高效地使用它们并不直观。

在本文中，我会列出并描述目前存在的所有不同类型的 Grafana 仪表盘（依据我自己的调研，以及过去五年使用和支持 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 的经验）。我不会给出一个确定性的组织结构建议（这始终取决于你的业务、团队的工作流和公司文化），但我希望这份 Grafana 仪表盘清单能帮你想到：你的分类方案应该覆盖哪些用例。看完所有不同类型的 Grafana 仪表盘之后，你可以挑选那些与你的业务流程、人员和团队相关的故事。

我也希望这份详尽的清单能帮你想到更多可以用 Grafana 做的新事情！

## USE/REDS 仪表盘

这类 Grafana 仪表盘建立在 USE 和 REDS 两种方法之上。

USE 指标（utilization 使用率、saturation 饱和度、errors 错误数）面向基础设施的硬件资源。它们帮你了解机器当前的状态，以及问题的可能起因。

REDS 指标（requests 请求量、errors 错误数、duration 耗时、saturation 饱和度，也被称为 [Four Golden Signals](https://sre.google/sre-book/monitoring-distributed-systems/)）面向服务，而且很可能正是你想要配置告警的那些指标。REDS 仪表盘告诉你服务的表现如何，是用户体验的一个良好代理指标。

USE 和 REDS 仪表盘对站点可靠性工程师（SRE）尤其有用。它们在视觉上非常简单、统一，主要由 [time series 面板](https://grafana.com/docs/grafana/latest/visualizations/time-series/?pg=blog&plcmt=body-txt)构成。通过在全组织推行这两套方法论来标准化仪表盘，运维人员可以高效地读懂其他团队的看板；把仪表盘标题标上「USE」「REDS」，也有助于在特定场景下快速找到正确的那一个。

![USE 与 REDS 的分工：USE 看机器（使用率、饱和度、错误），REDS 看服务（请求、错误、耗时、饱和度），后者即 Four Golden Signals，也是告警的主要来源。](/images/posts/grafana/939-grafana-dashboards-a-complete-guide-to-all-the-different-types-you-can-build/01-use-vs-reds.svg)

Grafana Labs 技术副总裁、[「Grafana's Big Tent」播客](https://grafana.com/blog/2022/04/04/welcome-to-grafanas-big-tent-a-podcast-about-people-community-tech-and-tools-around-observability/?pg=blog&plcmt=body-txt)主持人 Tom Wilkie 在这篇 [GrafanaCon EU 2018](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/?pg=blog&plcmt=body-txt) 的博客以及文中链接的视频里，更深入地讲解了 USE 和 REDS 方法。

## 概览仪表盘与下钻仪表盘

在 Grafana 中，从聚合视图下钻到明细视图，是靠不同 Grafana 仪表盘之间的链接实现的。概览仪表盘展示整个基础设施或整个服务的聚合指标；接着你会有一个二级仪表盘，展示某个基础设施子集、或单个组件实例的更详细指标。

这通常用[仪表盘链接](https://grafana.com/docs/grafana/latest/linking/dashboard-links/?pg=blog&plcmt=body-txt)、[数据链接](https://grafana.com/docs/grafana/latest/linking/data-links/?pg=blog&plcmt=body-txt)和 [URL 变量](https://grafana.com/docs/grafana/latest/linking/data-link-variables/?pg=blog&plcmt=body-txt)来实现。在 [play.grafana.org](https://play.grafana.org/) 上的[这个 Grafana 仪表盘](https://play.grafana.org/d/ZvPm55mWk/6-new-features-in-v6-3?orgId=1)底部，也有下钻链接的示例。

![下钻的两级结构：概览仪表盘用 dashboard link 指向按服务或集群切片的二级仪表盘，再用 data link 与 URL 变量带到单实例明细，而不是把所有面板塞进一个巨型仪表盘。](/images/posts/grafana/939-grafana-dashboards-a-complete-guide-to-all-the-different-types-you-can-build/02-drilldown.svg)

## 业务旅程 / 流程仪表盘

成千上万的企业用 Grafana 仪表盘来可视化他们的客户获取流程、供应链和运营。你可以在我们的[成功案例与研究](https://grafana.com/success/?pg=blog&plcmt=body-txt)页面找到来自各个行业的许多例子。下面是几个精选案例：

- [Grafana Cloud 如何提升 American Metal Processing 制造工厂的效率](https://grafana.com/blog/2021/06/29/how-grafana-cloud-drives-manufacturing-plant-efficiency-at-american-metal-processing/?pg=blog&plcmt=body-txt)
- [CSS Electronics 用 Grafana 和 InfluxDB 可视化 CAN IoT 数据，监控车辆与机械](https://grafana.com/blog/2021/09/21/with-grafana-and-influxdb-css-electronics-visualizes-can-iot-data-to-monitor-vehicles-and-machinery/?pg=blog&plcmt=body-txt)
- [Grafana Enterprise 如何点亮 Utilita 的销售业绩](https://grafana.com/success/utilita/?pg=blog&plcmt=body-txt)
- [用 Grafana 运营一座发电厂](https://grafana.com/blog/2018/06/20/running-a-power-plant-with-grafana/?pg=blog&plcmt=body-txt)
- [New City Energy 如何借助 Grafana 支撑可持续发展](https://grafana.com/blog/2019/03/14/how-new-city-energy-is-supporting-sustainability-with-grafana/?pg=blog&plcmt=body-txt)
- [Grafana 及其插件如何给 Smart State Technology 带来一次跃升](https://grafana.com/blog/2021/01/06/how-using-grafana-and-plugins-gave-a-jolt-to-smart-state-technology-a-company-advancing-technology-for-energy-infrastructures/?pg=blog&plcmt=body-txt)

## 研发类仪表盘

仪表盘的开发是迭代过程。用户应该有一个地方来存放他们测试中和开发中的仪表盘。你甚至可以制定一条策略：未完成的仪表盘只允许存在于 staging 环境，而不允许进入生产环境。

以用户或团队命名的文件夹有助于组织这些未完成的 Grafana 仪表盘，例如「AIOps drafts」「SRE R&D」或「Cloud Platform WIP」。另外要注意，研发类仪表盘不应该与生产仪表盘共用标签，以免它们出现在仪表盘列表和链接中。

## 指标探索仪表盘

当我对某个系统可用的指标不熟悉时，有时会搭一个指标探索仪表盘。它由模板化的通用查询和[重复面板](https://grafana.com/blog/2020/06/09/learn-grafana-how-to-automatically-repeat-rows-and-panels-in-dynamic-dashboards/?pg=grafana-dashboards-a-complete-guide-to-all-the-different-types-you-can-build&plcmt=in-text)构成，让我能在给定数据源中浏览并发现有用的指标。

指标探索仪表盘回答的是这类问题：

- 我已经连上数据源了。然后呢？
- 我为某个系统加了一个指标抓取任务，有哪些指标可用？
- 我能从这个数据源里得到什么？

按照设计，这个仪表盘尽可能地抽象和通用。它是针对某一种数据源类型而做的，不可能通用到对任何数据库都适用。

[变量（Variables）](https://grafana.com/docs/grafana/latest/variables/?pg=blog&plcmt=body-txt)提供了一种按前缀归类和列出指标的方式。

四个面板会对每个指标重复渲染，用四种不同的方式聚合取值：

- **Average：**`avg without (instance) ($metric)`
- **Sum：**`sum without (instance) ($metric)`
- **Average rates：**`avg without (instance) (rate($metric[$__rate_interval]))`
- **Rate totals：**`sum without (instance) (rate($metric[$__rate_interval]))`

无论该指标是 counter 还是 gauge，在这个指标探索仪表盘里总会有一两列以合适的格式把它显示出来。每一行代表一个指标配上四种不同的聚合运算。你可以滚动浏览整个仪表盘，发现那些想拿到另一个仪表盘上做成面板、或者做成告警的指标。

## 预构建仪表盘

还有一些 Grafana 仪表盘是别人做好、并通过各种方式共享给社区的。

一部分 Grafana 数据源插件和 [Grafana Cloud 集成](https://grafana.com/docs/grafana-cloud/integrations/integrations/?pg=blog&plcmt=body-txt)自带预构建仪表盘。例如安装 [Grafana Enterprise Metrics 插件](https://grafana.com/grafana/plugins/grafana-metrics-enterprise-app/?pg=blog&plcmt=body-txt)时，会附带若干 GEM 监控仪表盘，帮你监控 GEM 集群的性能。

[Mixins](https://grafana.com/blog/2018/09/13/everything-you-need-to-know-about-monitoring-mixins/?pg=blog&plcmt=body-txt)是 Grafana 仪表盘、Prometheus 告警和 recording rules 的集合，凝聚了某个系统社区的集体经验。它可以是静态的仪表盘与规则文件，但更常见的是 [Jsonnet](https://jsonnet.org/) 程序，你可以把它纳入自己的可观测性部署流水线。一个流行的 mixin 例子是 [Kubernetes mixin](https://github.com/kubernetes-monitoring/kubernetes-mixin)。

Grafana Labs 维护着[一个公开的仪表盘仓库](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=body-txt)。任何人可以向其中发布 Grafana 仪表盘，它对许多具体用例和数据源来说都是很好的示例与灵感来源。实际上，共享仪表盘大概能帮你走完通往目标可视化效果的 50% 到 90%（如果你能找到匹配自己数据源和应用的那一个）。但共享仪表盘很少能开箱即用地 100% 适配你的场景，人们通常也不会拿来直接用。我一般更愿意从零开始构建自己的仪表盘，但会把仪表盘仓库当作灵感、示例和想法的来源。

## 仪表盘即代码（Dashboards as code）

仪表盘可以由代码生成并自动发布到 Grafana。这个概念也叫[仪表盘即代码](https://grafana.com/blog/2020/02/26/how-to-configure-grafana-as-code/?pg=blog&plcmt=body-txt)，并在最近的一次 [GrafanaCONline 分享](https://grafana.com/go/grafanaconline/2021/dashboards-as-code/?pg=blog&plcmt=body-txt)中讲过，你可以免费点播观看。仪表盘即代码仍是一个发展中的领域：相关 API 与工具链并不完全稳定，也没有覆盖所有面板和可视化选项。不过它已经相当可用了；我们有一场关于[用 HashiCorp Terraform 开始以代码方式管理 Grafana](https://grafana.com/go/webinar/managing-grafana-as-code-using-hashicorp-terraform/?pg=grafana-dashboards-a-complete-guide-to-all-the-different-types-you-can-build&plcmt=in-text) 的网络研讨会，里面演示了今天一条生产流水线大概长什么样。

下面是一些过去和现在的尝试。请谨慎使用，不要指望长期依赖这些技术——它们可能发生变化甚至最终被放弃，但其中某些项目也许会成为未来「仪表盘即代码」的黄金标准。

- <https://github.com/grafana/grafonnet-lib>
- <https://grafana.com/go/grafanaconline/2021/dashboards-as-code/>
- <https://github.com/grafana/grizzly>
- <https://github.com/grafana/grafana/discussions/39593>
- <https://github.com/grafana/terraform-provider-grafana>

Grafana 有两个主要的自动化设施：

- [HTTP API](https://grafana.com/docs/grafana/latest/http_api/?pg=grafana-dashboards-a-complete-guide-to-all-the-different-types-you-can-build&plcmt=in-text)

  - 这套 API 最初是为服务前端而设计的，并不是为了给人当一个干净规整的 REST API 用，但现实就是如此。你会发现它有点令人困惑、也有点乱，但至少文档还算齐全、接口还算稳定。你可以用 curl 和 jq 写脚本来调用，也可以用任何带 HTTP 客户端库的编程语言。
  - 你最可能需要的端点：

    - <https://grafana.com/docs/grafana/latest/http_api/auth/>
    - <https://grafana.com/docs/grafana/latest/http_api/folder_dashboard_search/>
    - <https://grafana.com/docs/grafana/latest/http_api/dashboard/>
    - <https://grafana.com/docs/grafana/latest/http_api/folder/>
- [Provisioning](https://grafana.com/docs/grafana/latest/administration/provisioning/?pg=grafana-dashboards-a-complete-guide-to-all-the-different-types-you-can-build&plcmt=in-text)

  - 该功能在 Grafana Cloud 上不可用，因为它意味着要访问服务器的文件系统。
  - 这是一个与工具链无关的机制：把仪表盘的事实来源（source of truth）留在 Grafana 之外，通过往服务器文件系统里放文件来更新仪表盘。它本来的用途就是配合你的 DevOps CI/CD 流水线和 provisioning 工具。

## 大屏仪表盘

这类仪表盘是为在开放式办公区的大屏上展示而设计的。它们在疫情前很流行，估计很快还会回归。

它们通常由 [stat](https://grafana.com/docs/grafana/latest/visualizations/stat-panel/?pg=blog&plcmt=body-txt)、[gauge](https://grafana.com/docs/grafana/latest/visualizations/gauge-panel/?pg=blog&plcmt=body-txt) 和 [bar gauge](https://grafana.com/docs/grafana/latest/visualizations/bar-gauge-panel/?pg=blog&plcmt=body-txt) 面板组成，也可能包含带颜色编码和 gauge 字段的表格，并且通常会使用带颜色编码的阈值。

这类仪表盘的设计意图之一是提供一种即时的「情绪读数」，而不是细节深度。如果它展示状态或告警信息，往往只说明「什么坏了」，而不说「为什么坏」——运维人员会打开更详细的 REDS/USE 仪表盘去查那个「为什么」。

## 报告类仪表盘

[Reporting](https://grafana.com/docs/grafana/latest/enterprise/reporting/?pg=blog&plcmt=body-txt) 是 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 独有的功能。

与大屏仪表盘类似，报告仪表盘也提供快速概览，只不过输出介质是附在邮件里的 PDF。一个典型用例是：向那些日常工作并不登录 Grafana 的高层管理者提供分析与概览。

用于监控的仪表盘通常不能自然地转换成 PDF，所以用户往往会专门为报告另建仪表盘，并反复微调布局，直到它在 PDF 里看起来足够好。可以看看我们最近如何在 Grafana Enterprise（以及 Grafana Pro 与 Advanced 用户）中[改进 Reporting 的 UX](https://grafana.com/blog/2022/06/29/grafana-reporting-how-we-improved-the-ux-in-grafana/?pg=grafana-dashboards-a-complete-guide-to-all-the-different-types-you-can-build&plcmt=in-text)。

## 告警分析仪表盘

这是 [Grafana 8](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v8-0/?pg=blog&plcmt=body-txt) 引入的新 [state timeline 面板](https://grafana.com/docs/grafana/latest/visualizations/state-timeline/?pg=blog&plcmt=body-txt)的完美用例。

Prometheus 会生成一个合成的 `ALERTS` 指标，使告警的历史变得可查询。

这块仪表盘的上方面板，我用的是带 value mappings 的 [state timeline](https://grafana.com/docs/grafana/latest/visualizations/state-timeline/?pg=blog&plcmt=body-txt)。我构造了下面这个 PromQL 表达式，让我的 AlwaysFiring 元告警返回 3、正在触发的告警返回 2、pending 状态的告警返回 1：

```
max by (alertname,alertstate) (
  3 * max_over_time(ALERTS{alertname="AlwaysFiring"}[$__interval])
  or
  2 * max_over_time(ALERTS{alertstate="firing"}[$__interval])
  or
  max_over_time(ALERTS{alertstate="pending"}[$__interval])
)
```

接着在面板的 value mappings 里把 3、2、1 分别映射到 AlwaysFiring、firing、pending 三种状态对应的颜色。

下方面板是个 [status history](https://grafana.com/docs/grafana/latest/visualizations/status-history/?pg=blog&plcmt=body-txt) 面板，查询如下：

```
count by (alertname) (max_over_time(ALERTS{alertstate="firing"}[$__interval]))
```

我在[查询选项](https://grafana.com/docs/grafana/latest/panels/queries/?pg=grafana-dashboards-a-complete-guide-to-all-the-different-types-you-can-build&plcmt=in-text#query-options)里把 max data points 设为 100，并使用「Yellow-Red (by value)」配色方案。另外还有一个 color scheme override，把 AlwaysFiring 这条时间序列调成绿色。

> 💡 **译注**：这里的关键技巧是「把状态编码成数值」再交给 state timeline 展示。state timeline 本身只能渲染离散的状态色块，无法直接表达 `ALERTS` 指标里 firing / pending 两种状态再加一条常驻基线；作者用 `3 * ... or 2 * ... or ...` 把三种情形映射到 3/2/1，颜色和阈值就都能交给 Grafana 的 value mappings 与阈值机制处理，而不是写死在面板里。

## Grafana 旧版告警仪表盘

在 [Grafana 8 引入统一告警](https://grafana.com/blog/2021/06/14/the-new-unified-alerting-system-for-grafana-everything-you-need-to-know/?pg=grafana-dashboards-a-complete-guide-to-all-the-different-types-you-can-build&plcmt=in-text)之前，告警与 graph 面板（v7.4 起被 [time series 可视化](https://grafana.com/docs/grafana/latest/visualizations/time-series/?pg=blog&plcmt=body-txt)取代）是紧耦合的。因此，创建告警就相当于给用户强加了一种仪表盘布局：常见做法是专门建一个仪表盘，只用来「停放」告警用的 graph 面板。这种创建告警的方式被视为较旧或「遗留」的功能；虽然用户在 Grafana 9 中仍可以回退到使用这些仪表盘面板，但我们会在 Grafana 10 中正式移除该选项。

作为替代，你可以使用 Grafana Alerting 里的增强功能，它们在 Grafana 9 中默认启用。想了解更多，可以看我们最近的 GrafanaCONline 2022 分享[「Grafana 9 中的告警：有哪些新东西和改进」](https://grafana.com/go/grafanaconline/2022/grafana-cloud-creating-prometheus-style-alerts/?pg=blog&plcmt=body-txt)，目前可点播观看。

## 元监控仪表盘

元监控仪表盘展示的是关于你组织自身监控与可观测性栈的指标。它们被保存在单独的文件夹里，因为受众仅限于可观测性平台的管理员。

用户借助元监控 Grafana 仪表盘来可视化从可观测性组件采集的内部指标：[Grafana](https://grafana.com/docs/grafana/latest/administration/view-server/internal-metrics/?pg=blog&plcmt=body-txt)、[Prometheus](https://prometheus.io/docs/prometheus/latest/getting_started/#configuring-prometheus-to-monitor-itself)、[Grafana Agent](https://grafana.com/docs/agent/latest/configuration/integrations/?pg=grafana-dashboards-a-complete-guide-to-all-the-different-types-you-can-build&plcmt=in-text#integrations_config)、[Pushgateway](https://github.com/prometheus/pushgateway#exposed-metrics)、[Alertmanager](https://prometheus.io/docs/alerting/latest/alertmanager)、[Grafana Loki](https://grafana.com/docs/loki/latest/operations/observability/?pg=blog&plcmt=body-txt) 等等。Grafana/Prometheus 生态里几乎每个组件都在 HTTP 端口的 `/metrics` 路径上暴露指标（默认端口号因服务而异）。

参见：

- [在 Grafana Labs，我们如何用元监控 Prometheus 服务器去监控所有其他 Prometheus 服务器](https://grafana.com/blog/2021/04/08/how-we-use-metamonitoring-prometheus-servers-to-monitor-all-other-prometheus-servers-at-grafana-labs/?pg=blog&plcmt=body-txt)
- [元监控 Grafana Agent 的最佳实践](https://grafana.com/blog/2020/11/18/best-practices-for-meta-monitoring-the-grafana-agent/?pg=grafana-dashboards-a-complete-guide-to-all-the-different-types-you-can-build&plcmt=in-text)

## 事件（Issue）仪表盘

这是为调查某个具体问题而创建的一类 Grafana 仪表盘。它们的使用期限有限，过了那段时间就变得过时或无用了。

你可能会说，Grafana Explore 才是这个用例的正确工具，因为它允许你跑临时的、用完即弃的查询。但如果这是一个你追了几周甚至几个月、仍难以诊断的问题呢？

我认为有必要为这类仪表盘单独建一个文件夹，你还可以在仪表盘标题里加上时间戳或 issue 编号。

参见：

- [进阶技巧：如何在 Grafana 中使用半相对时间范围](https://grafana.com/blog/2022/02/03/pro-tip-how-to-use-semi-relative-time-ranges-in-grafana/?pg=blog&plcmt=body-txt)
- [Grafana Incident 发布：为你的团队带来智能事故管理](https://grafana.com/blog/2022/02/02/announcing-grafana-incident-smart-incident-management-for-your-teams/?pg=blog&plcmt=body-txt)，所有 Grafana Cloud 用户均可用。

## 首页仪表盘

你可以很方便地在 Grafana 中[自定义首页仪表盘](https://grafana.com/docs/grafana/latest/administration/preferences/change-home-dashboard/?pg=blog&plcmt=body-txt)，为用户提供方向感。

首页仪表盘可以在 Grafana 的组织（Organization）、团队（Team）或用户（User）级别设置。

虽然大多数 Grafana 用户并不这么做，但小团队可能会觉得有用。对于大型团队和企业，我一向建议自定义首页仪表盘。

首页仪表盘有三种做法：

1. **轻量做法。** 保留原有内容，只在顶部加一行放置你自己的仪表盘列表。
2. **重量做法。** 构建一个完全自定义的首页仪表盘。
3. **企业做法。** 为每个团队各构建一个自定义首页仪表盘。

首页仪表盘上该放什么：

- 用[文本面板](https://grafana.com/docs/grafana/latest/visualizations/text-panel/?pg=blog&plcmt=body-txt)说明这个 Grafana 实例由谁管理、这里监控了什么、遇到问题该找谁。
- 用标签动态管理的仪表盘列表面板。

## 演示与培训仪表盘

这些 Grafana 仪表盘在 Grafana Labs 里到处都是。它们帮我们展示 Grafana 的价值，也是灵感、示例和最佳实践的来源。

我们有 <https://play.grafana.org>，那是我们公开的 Grafana 演示实例。此外还有一些不对外公开的仪表盘，用于各种销售与培训场景。它们有时连接 [TestData 数据源插件](https://grafana.com/docs/grafana/latest/datasources/testdata/?pg=blog&plcmt=body-txt)，或者连接带数据生成器、能产生可预测指标的数据源。

[The New Stack（TNS）](https://github.com/grafana/tns)是「一个简单的三层演示应用，用可观测性的三大支柱——指标、日志、链路——做了完整插桩」。我们的解决方案工程师用其中自带的 Grafana 仪表盘来演示现代可观测性栈长什么样，以及在多种可观测性数据之间切换是什么体验。

## 如何组织 Grafana 仪表盘

那么，无论你决定构建哪些类型的 Grafana 仪表盘，你打算怎么把它们组织起来？

- 你会为每个团队建一个文件夹吗？还是每个团队建多个文件夹，以便他们组织若干种不同类型的仪表盘？
- 你会给用户在你的 staging Grafana 实例上分配一个个人沙箱文件夹吗？
- 是否会有一些仪表盘在 Grafana 之外、用版本控制系统（VCS）管理，并通过 DevOps 工具链做 provisioning？

下面是一些如何组织你日益增长的仪表盘集合的示例。

### Salesforce

我推荐点播观看 Salesforce 团队在 GrafanaCONLine 2021 上的分享[「用 Grafana Stack 可视化并管理整体服务健康与告警」](https://grafana.com/go/grafanaconline/2021/salesforce-grafana-stack/?pg=grafana-dashboards-a-complete-guide-to-all-the-different-types-you-can-build&plcmt=in-text)。在演讲的 23:47 处，John O'Brien 谈到了「能干活儿的仪表盘（Dashboards that work）」，并分享了面向广泛受众创建和组织仪表盘的准则与技巧。

他把仪表盘分为三大类：趋势（trends）、健康检查（health checks）和性能监控（performance monitoring）。在演讲的 30:00 处，John 分享了他们给仪表盘作者的一些质量规范，这帮助他们在灵活性与秩序之间取得平衡。

### Kubernetes 监控

这里有一场 David Kaltschmidt 的精彩 KubeCon 演讲，总结了 Kubernetes 监控仪表盘的演进过程：[Grafana Labs 在 KubeCon：为睡眠不足的 on-call 工程师打造的万无一失的 Kubernetes 仪表盘](https://grafana.com/blog/2019/05/29/grafana-labs-at-kubecon-foolproof-kubernetes-dashboards-for-sleep-deprived-on-calls/?pg=blog&plcmt=body-txt)。[仪表盘成熟度模型](https://grafana.com/docs/grafana/latest/best-practices/dashboard-management-maturity-levels/?pg=blog&plcmt=body-txt)正是出自这里。

### 我自托管的「Watchtower」

我和我兄弟运行着一些自托管服务，我负责用 Prometheus 和 Grafana 维护我们的监控与可观测性方案。

我的做法是在原有 Grafana 内容之上加了一行，放一个文本面板和几个仪表盘列表面板——这就是下面文件夹结构的入口。

下面是我在自己的 Grafana 实例里组织仪表盘文件夹的方式：

- Alexandre archive

  - 不再使用、但想留存下来以便复用某些查询或可视化的仪表盘墓地。
- Alexandre issues

  - 为调查具体问题而创建的仪表盘。
  - 标题带 `yyyy-mm-dd` 格式的日期前缀。
- Alexandre prod

  - 我经常使用、但对我兄弟没用的仪表盘。
- Alexandre R&D

  - 仪表盘草稿、进行中的工作、测试。
- Meta-monitoring

  - Grafana、Grafana Loki、Prometheus、Prometheus targets 状态。
  - Prometheus 指标探索。
- General

  - 对我兄弟和我都有用的生产仪表盘。
  - 用标签在首页仪表盘的仪表盘列表面板中组织仪表盘，并把相关仪表盘链接在一起。

## 进一步了解如何管理 Grafana 仪表盘

作为一个通用目的的可视化平台，Grafana 并不强制、也不建议某种让仪表盘保持整洁的组织方法。相反，Grafana 提供了文件夹（Folders）、标签（Tags）、团队（Teams）和权限（Permissions）这些设施，让用户自行定制并搭建适合自己的仪表盘体系。

我希望通过在一篇文章里尽量多地把仪表盘类型铺开，能帮你建立一个好的分类体系的基础，然后你可以把它转写成文件夹与仪表盘命名约定。

想进一步了解如何组织仪表盘，可以读我们的文档：

- [管理仪表盘的最佳实践](https://grafana.com/docs/grafana/latest/best-practices/best-practices-for-managing-dashboards/?pg=blog&plcmt=body-txt)
- [仪表盘文件夹](https://grafana.com/docs/grafana/latest/dashboards/dashboard_folders/?pg=blog&plcmt=body-txt)
- [仪表盘与文件夹权限](https://grafana.com/docs/grafana/latest/administration/manage-users-and-permissions/manage-dashboard-permissions/?pg=blog&plcmt=body-txt)
- [链接概览](https://grafana.com/docs/grafana/latest/linking/?pg=blog&plcmt=body-txt)

在结束之前，我推荐点播观看[「Grafana 仪表盘设计入门」](https://grafana.com/go/webinar/guide-to-dashboard-design/?pg=grafana-dashboards-a-complete-guide-to-all-the-different-types-you-can-build&plcmt=in-text)网络研讨会，因为它很好地概述了仪表盘设计原则，并给出了最常见仪表盘类型与用例的示例。无论你是刚开始使用 Grafana 仪表盘，还是已经构建了几年，这都是一场很值得看的演讲。

你还有本文没有描述到的仪表盘类型吗？欢迎告诉我！可以在我们的 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=blog&plcmt=body-txt) 找到我。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、链路和仪表盘最简便的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)！*

## 总结

- **先定分类维度，再建文件夹。** Grafana 的文件夹只有一级，所以「按用途分类」必须发生在命名和标签层面；作者给的清单（USE/REDS、概览下钻、业务旅程、研发、探索、预构建、代码化、大屏、报告、告警分析、元监控、事件、首页、演示）就是一张检查表，用来覆盖你漏掉的场景。
- **USE 与 REDS 要成对出现。** USE 定位「机器哪里不对」，REDS 定位「用户感受如何」，前者是诊断的起点，后者才是告警的落点；两者都标准化之后，跨团队读图才不需要翻译。
- **未完成的仪表盘要有隔离区。** 研发类仪表盘放在单独的文件夹（甚至只在 staging），并且不与生产仪表盘共用标签，否则它们会污染列表和链接。
- **元监控、事件、报告都有专属受众。** 元监控只给平台管理员看，事件仪表盘有保质期（标题带日期），报告类要为 PDF 重新调布局——三者都不适合混在通用目录里。
- **仪表盘即代码适合作为长期方向，但别急着依赖。** HTTP API 与 provisioning 已经可用，API 覆盖不全、工具链不稳定，且 provisioning 在 Grafana Cloud 上不可用；短期内「手工建 + 仓库找灵感」仍是主流。
- 一句话：Grafana 不强制你采用某种组织方式，它只提供文件夹、标签、团队、权限四种原语——分类体系得你自己设计。

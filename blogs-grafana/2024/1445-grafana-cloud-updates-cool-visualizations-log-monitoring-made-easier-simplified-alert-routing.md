# Grafana Cloud 更新：酷炫的可视化、更简单的日志监控、简化的告警路由

> 原文标题：Grafana Cloud updates: cool visualizations, log monitoring made easier, simplified alert routing
> 原文链接：https://grafana.com/blog/grafana-cloud-updates-cool-visualizations-log-monitoring-made-easier-simplified-alert-routing/
> 发布日期：2024-03-21

---


## 核心要点

- Canvas panel在 Grafana 10 中正式可用（GA），它是一种可扩展的、用表单构建的可视化，允许你在静态与动态布局中显式放置元素
- Grafana Cloud Logs 默认保留 30 天，也可以付费获得更长保留期
- %3Aquality(90)%2F&w=3840&q=75)
- Log Volume Explorer 最初在 ObservabilityCON 2023 上公布，现在已在 Grafana Cloud 中正式可用
- Flame graph AI 通过使用大语言模型（LLM）来帮你理解 profiling 数据，识别瓶颈、根因并给出修复建议

## 导读

我们在 Grafana Cloud 里持续发布实用的更新与有趣的功能 —— Grafana Cloud 是由开源 Grafana LGTM 技术栈驱动的全托管可观测性平台（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责链路、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责指标）。（全文分 6 个小节展开。）

---

以防你错过了，这里是本月 Grafana Cloud 最新、最棒的一批升级汇总。

如果你还不是 Grafana Cloud 用户 —— 还在等什么？你可以用我们慷慨的永久免费套餐*免费*试用这里的任何功能。[现在就注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个账号！

## Grafana 可视化更新

### Canvas panel：新能力

[Canvas panel](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/canvas/?pg=blog&plcmt=body-txt)在 Grafana 10 中正式可用（GA），它是一种可扩展的、用表单构建的可视化，允许你在静态与动态布局中显式放置元素。这让你能在 Grafana 的 UI 里设计自定义可视化并叠加数据。

本月用户会注意到，元素现在会吸附到位（snap into place）并自动与 canvas 内的其他元素对齐，让你能更精确地把自定义组件加到 Canvas panel 里。这建立在最近对 Canvas panel [平移与缩放](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-3/?pg=blog&plcmt=body-txt#canvas-visualization-supports-pan-and-zoom)的改进，以及[添加交互式按钮](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-2/?pg=blog&plcmt=body-txt#create-interactive-buttons-in-canvas-visualizations)的能力之上。想了解更多，请看我们的 [Canvas panel 文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/canvas/?pg=blog&plcmt=body-txt)。

### Geomap 更新

geomap 的 geojson 图层现在支持样式设置，例如多边形、点的颜色/大小，以及线字符串（line strings）。想了解更多，[参考我们的 geomap 文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/geomap/?pg=blog&plcmt=body-txt#geojson-layer)。

%3Aquality(90)%2F&w=3840&q=75)

### Table panel 改进

你现在可以就地（inline）查看数据链接（data links），让表格在视觉上更清爽。

你还可以用新的「group to nested table」转换从数据里创建子表。想试用子表功能，请联系 Grafana Labs 支持团队。

## Grafana Cloud Logs 最新进展

### 用 Log Volume Explorer 更好地管理成本

Log Volume Explorer 帮你找出摄入 Grafana Cloud 的高日志量来源，并回答诸如「哪些团队、环境、Kubernetes 集群和/或应用产生的日志最多？」这类问题。

Log Volume Explorer 最初在 ObservabilityCON 2023 上公布，现在已在 Grafana Cloud 中正式可用。它是一套[全新且经过改进的成本管理工具](https://grafana.com/blog/2023/11/14/grafana-cloud-cost-management-tools-for-metrics-logs-and-more/?pg=grafana-cloud-updates-cool-visualizations-log-monitoring-made-easier-simplified-alert-routing&plcmt=in-text)的一部分，这套工具用于帮助你管理、控制并优化可观测性账单。你可以在 **Administration** > **Cost Management** > **Logs** 下找到 Log Volume Explorer。

想了解更多，请看我们的 [Log Volume Explorer 文档](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/analyze-costs/logs-costs/analyze-log-ingestion-log-volume-explorer/?pg=blog&plcmt=body-txt#analyze-log-ingestion-volume-with-log-volume-explorer)。

### 用 Cloud Logs Export 获得更长的日志保留期

Grafana Cloud Logs 默认保留 30 天，也可以付费获得更长保留期。不过，你还可以用 Cloud Logs Export 免费把日志从 Grafana Cloud 导出。

Cloud Logs Export 现已在 Grafana Cloud 中正式可用，让你以低成本把日志归档到你选择的对象存储 —— Amazon S3、Google Cloud Storage（GCS）或 Microsoft Azure Blob。之后你可以用 [LogCLI](https://grafana.com/docs/loki/latest/query/logcli/?pg=grafana-cloud-updates-cool-visualizations-log-monitoring-made-easier-simplified-alert-routing&plcmt=in-text)，或通过自建版 [Grafana Loki](https://grafana.com/oss/loki/?pg=grafana-cloud-updates-cool-visualizations-log-monitoring-made-easier-simplified-alert-routing&plcmt=in-text) 访问导出的数据。

想了解更多，请读我们的[博客文章](https://grafana.com/blog/2023/06/08/retain-logs-longer-without-breaking-the-bank-introducing-grafana-cloud-logs-export/?pg=grafana-cloud-updates-cool-visualizations-log-monitoring-made-easier-simplified-alert-routing&plcmt=in-text)或[相关文档](https://grafana.com/docs/grafana-cloud/send-data/logs/export/?pg=blog&plcmt=body-txt)，也可以自己动手试试！从 Grafana 菜单进入 **Plugins** > **Cloud Logs Exporter** 即可开始。

%3Aquality(90)%2F&w=3840&q=75)

## 新的 AI/ML 功能

### Flame graph AI：从 profiling 数据更快获得洞见

AI 与 flame graph 在 Grafana Cloud 中走到了一起，让理解 profiling 数据更容易。Flame graph AI 通过使用大语言模型（LLM）来帮你理解 profiling 数据，识别瓶颈、根因并给出修复建议。想了解更多，请看我们的 [Flame graph AI 文档](https://grafana.com/docs/grafana-cloud/monitor-applications/profiles/flamegraph-ai/?pg=grafana-cloud-updates-cool-visualizations-log-monitoring-made-easier-simplified-alert-routing&plcmt=in-text)。

*注意：Flame graph AI 使用 [LLM app plugin for Grafana](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/configure/llm-plugin/?pg=blog&plcmt=body-txt)，通过 OpenAI API 提供大语言模型。*

### 为 Grafana 仪表盘自动生成标题与描述

你现在可以在 Grafana 里用生成式 AI 自动总结 panel 与仪表盘中的信息，并为仪表盘创建标题与描述。想试用这个在 Grafana Cloud 中已正式可用的功能，你需要启用并配置 Grafana 的 LLM app plugin。

启用后，在 panel 与仪表盘的 **Title** 与 **Description** 字段旁，或在你按下 **Save** 按钮时，会看到 **✨Auto generate** 选项。

有了 LLM app plugin，你还能在 Grafana Cloud 中用到更多 AI 驱动功能，比如上面提到的 Flame graph AI，以及：

- [Incident auto-summary](https://grafana.com/docs/grafana-cloud/alerting-and-irm/incident/configure/integrations/configure-open-ai?pg=grafana-cloud-updates-cool-visualizations-log-monitoring-made-easier-simplified-alert-routing&plcmt=in-text)
- [Sift](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/manage/sift/?pg=grafana-cloud-updates-cool-visualizations-log-monitoring-made-easier-simplified-alert-routing&plcmt=in-text) 调查，用于识别日志中的错误模式、Kube 崩溃等

想了解更多，请参考 [Grafana LLM app plugin 文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/llm-plugin/?pg=blog&plcmt=body-txt)。

## Grafana Alerting 中的简化路由

这个功能简化了「告警规则触发时通知发往哪里」的配置选项。你可以在告警规则创建表单里直接选择一个已有的 contact point。（也就是说：通知策略再也不用做 label 匹配了！）你还可以在告警规则里设置可选的静默、分组与时间（timing）配置。

简化路由还继承了告警规则的 RBAC，从而加强对通知路由的控制，防止误改通知策略，并确保关键通知不会被漏掉。

想试用简化的告警通知路由，请联系 Grafana Labs 支持团队。

## 用 TraceQL metrics 从 trace 生成指标

[TraceQL metrics](https://grafana.com/docs/tempo/latest/operations/traceql-metrics/?pg=grafana-cloud-updates-cool-visualizations-log-monitoring-made-easier-simplified-alert-routing&plcmt=in-text) 是一项实验性功能，可以从 trace 中生成指标。指标查询通过对 trace 查询结果套用函数来扩展 trace 查询。这项强大的能力让你能对任何已有的 TraceQL 查询，按 trace 中可用的任意维度做即席聚合 —— 这和 [LogQL](https://grafana.com/docs/loki/latest/query/?pg=blog&plcmt=body-txt) 指标查询从日志生成指标的思路基本一致。

想了解更多，请读我们的 [TraceQL metrics 文档](https://grafana.com/docs/tempo/latest/operations/traceql-metrics/?pg=blog&plcmt=body-txt)，或联系支持团队在 Grafana Cloud 中启用该功能。

## 新增与改进的 Grafana Cloud 方案

- [AWS Observability](https://grafana.com/solutions/cloud-monitoring-aws/?pg=blog&plcmt=body-txt)：我们构建了一个新的、以用户为中心的应用来监控你的 AWS 环境。在一个地方访问你所有的 Amazon CloudWatch 指标，用 tag 与过滤器更好地组织数据，用专门的 EC2 视图更快更容易地对实例做决策，以及更多。
- [Apache Solr](https://grafana.com/solutions/apache-solr/monitor/?pg=blog&plcmt=body-txt)：监控并可视化这个基于 Apache Lucene 的开源搜索平台的日志与指标。该 Grafana Cloud 集成包含 8 条告警与 4 个预建仪表盘，用于追踪 Solr 集群、日志、查询性能、资源监控与日志。
- [Windows Active Directory](https://grafana.com/solutions/windows-active-directory/monitor/?pg=blog&plcmt=body-txt)：用 Grafana Cloud 监控 Microsoft 这个广受欢迎的、面向 Windows 域网络的目录服务。该集成包含 4 条告警与 2 个预建仪表盘，帮助监控与可视化 Active Directory 的指标与日志。

看看 [Grafana Cloud 方案的完整列表](https://grafana.com/solutions/?pg=blog&plcmt=body-txt)，其中包括 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)、[Linux](https://grafana.com/solutions/linux-node/monitor/?pg=blog&plcmt=body-txt)、[MongoDB](https://grafana.com/solutions/mongodb/monitor/?pg=blog&plcmt=body-txt) 等。

> ## Grafana 中的 AngularJS 弃用：如何准备
>
> Grafana 中对 AngularJS 的支持在 Grafana 9 中已被弃用，并将在 5 月发布的 Grafana 11 中默认关闭。届时，任何依赖 AngularJS 的插件都不会加载，基于 Angular 的仪表盘 panel 也不会显示数据。
>
> 为帮助这次过渡，Grafana 现在会在任何依赖 AngularJS 插件的仪表盘里显示警告横幅。在 panel 插件或底层数据源插件存在 AngularJS 依赖的 panel 里，也会显示警告图标。
>
> 这补充了管理菜单下 Plugins 页面已有的警告。
>
> 我们还开发了一个开源工具来[检测 Angular 仪表盘](https://github.com/grafana/detect-angular-dashboards)（detect-angular-dashboards）。它可以针对任何 Grafana 实例运行，生成一份报告，列出所有存在 AngularJS 插件依赖的仪表盘以及正在使用的插件。该工具还能检测带 AngularJS 依赖的[私有插件](https://grafana.com/legal/plugins/?pg=blog&plcmt=body-txt)；不过这项特定能力只在 Grafana 10.1 或更高版本上有效。
>
> 为避免 Grafana 仪表盘出现任何中断，我们建议你迁移到 Grafana 内置的或来自 [Grafana 插件目录](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)的、基于 React 的[可视化](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/?pg=blog&plcmt=body-txt)与[数据源](https://grafana.com/docs/grafana/latest/datasources/?pg=blog&plcmt=body-txt)。
>
> 想了解更多，请参考 [Angular 支持弃用](https://grafana.com/docs/grafana/latest/developers/angular_deprecation/?pg=blog&plcmt=body-txt)文档 —— 其中包括[推荐的替代插件](https://grafana.com/docs/grafana/latest/developers/angular_deprecation/angular-plugins/?pg=blog&plcmt=body-txt)；也可以读[我们博客上的迁移指南](https://grafana.com/blog/2024/03/11/removal-of-angularjs-support-in-grafana-what-you-need-to-know/?pg=grafana-cloud-updates-cool-visualizations-log-monitoring-made-easier-simplified-alert-routing&plcmt=in-text)，并看看我们关于[弃用警告如何工作的视频演示](https://www.youtube.com/watch?v=XlEVs6g8dC8)。

下图把这个月几项更新的「使用位置 / 前置条件」串起来：

```
 ┌────────────────────────┬──────────────────────────────┬───────────────┐
 │ 功能                    │ 入口 / 前置条件                │ 状态           │
 ├────────────────────────┼──────────────────────────────┼───────────────┤
 │ Canvas 元素吸附对齐      │ 直接可用，无需配置             │ 已上线         │
 │ Geomap geojson 样式     │ 直接可用                      │ 已上线         │
 │ Table 内联数据链接       │ 直接可用                      │ 已上线         │
 │ Table 子表              │ 需联系 Grafana Labs 支持       │ 需开通         │
 │ Log Volume Explorer    │ Administration > Cost Mgmt   │ GA            │
 │ Cloud Logs Export      │ Plugins > Cloud Logs Exporter│ GA            │
 │ Flame graph AI         │ 需启用 LLM app plugin        │ GA（Cloud）    │
 │ AI 生成标题/描述         │ 需启用 LLM app plugin        │ GA（Cloud）    │
 │ 简化告警路由             │ 需联系 Grafana Labs 支持       │ 需开通         │
 │ TraceQL metrics        │ 需联系支持启用                 │ 实验性         │
 └────────────────────────┴──────────────────────────────┴───────────────┘
```

注意「GA」与「需联系支持」是两件事：前者是产品成熟度，后者是你账号上的开关状态。

> 💡 **译注**：几个要点。第一，**LGTM** 是这个技术栈的首字母缩写：Loki（logs）、Grafana（可视化）、Tempo（traces）、Mimir（metrics）—— 注意它和 `grafana/otel-lgtm` 那个入门镜像不是同一个东西，镜像只是把同类组件打包成单容器。第二，**contact point** 是 Grafana Alerting 里「通知发到哪儿」的实体（邮件、Slack、webhook 等），传统做法要靠 notification policy 的 label 匹配把告警路由到 contact point；简化路由把这个映射搬进了告警规则本身，因此信号更直接、也天然继承了规则的 RBAC。第三，**TraceQL metrics** 的定位要看清：它不是「先存指标再查」，而是在查询时对 trace 结果做聚合，所以适合即席分析，不适合替代长期指标存储（成本与延迟都不同）。第四，Canvas 的「吸附对齐」是 Grafana 10.4 引入的（那篇发布说明里也提到过），这里是作为 Cloud 月度更新再提一次。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- Canvas panel在 Grafana 10 中正式可用（GA），它是一种可扩展的、用表单构建的可视化，允许你在静态与动态布局中显式放置元素
- Grafana Cloud Logs 默认保留 30 天，也可以付费获得更长保留期
- %3Aquality(90)%2F&w=3840&q=75)

**行文脉络**

- Grafana 可视化更新
- Grafana Cloud Logs 最新进展
- 新的 AI/ML 功能
- Grafana Alerting 中的简化路由
- 用 TraceQL metrics 从 trace 生成指标
- 新增与改进的 Grafana Cloud 方案

*（本段由正文结构与核心要点自动整理。）*

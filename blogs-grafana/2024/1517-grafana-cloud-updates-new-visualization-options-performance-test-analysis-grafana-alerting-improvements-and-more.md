# Grafana Cloud 更新：新的可视化选项、性能测试分析、Grafana Alerting 改进等

> 原文标题：Grafana Cloud updates: new visualization options, performance test analysis, Grafana Alerting improvements, and more
> 原文链接：https://grafana.com/blog/grafana-cloud-updates-new-visualization-options-performance-test-analysis-grafana-alerting-improvements-and-more/
> 发布日期：2024-06-25

---


## 核心要点

- 随着 Grafana 11.1 的发布，我们带来了这个期待已久的能力！
- 在 stat 可视化中，百分比变化的默认行为是把正向变化显示为绿色、负向变化显示为红色
- 默认情况下，文本最长的列会被选为换行目标
- XY chart——我们正式把它从 public preview 提升为正式可用（GA）——帮助你在一张图中可视化任意的 x 与 y 取值，从而轻松展示两个变量之间的关系
- XY chart 通常用于创建散点图，但你也可以用它创建气泡图，此时字段取值决定每个气泡的大小

## 导读

我们会在 Grafana Cloud——这个由开源 Grafana LGTM Stack（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 用于日志、[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 用于可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 用于 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 用于指标）驱动的全托管可观测性平台——持续推出有用的更新与有趣的功能。（全文分 7 个小节展开。）

---

以防你错过，这里是本月 Grafana Cloud 最重磅的更新汇总。你也可以在我们的 [Grafana Cloud 新特性文档](https://grafana.com/docs/grafana-cloud/whats-new/?pg=blog&plcmt=body-txt)中了解我们为 Grafana Cloud 添加的所有功能。

如果你还不是 Grafana Cloud 用户，[今天就注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个账号！借助我们慷慨的 Cloud Free 方案，你可以免费试用这些特性（以及更多）。

## 数据可视化增强

我们一直在探索新颖、有创意的方式，帮助你可视化数据并从中得出有意义的洞察。本月，我们很高兴分享几项对 Grafana Cloud 数据可视化体验的小幅（但有用）更新。

### 自定义百分比变化的颜色

在 [stat 可视化](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/stat/?pg=grafana-cloud-updates-new-visualization-options-performance-test-analysis-grafana-alerting-improvements-and-more&plcmt=in-text)中，百分比变化的默认行为是把正向变化显示为绿色、负向变化显示为红色。不过，取决于你的用例，我们意识到你可能想自定义这些百分比变化的颜色。现在，你可以选择反转百分比变化的颜色，让正向变化显示为红色、负向变化显示为绿色。你也可以让百分比变化的颜色与其关联值的颜色一致。

### 在单元格内换行文本

我们从用户那里听到的最频繁的请求之一，是为[表格面板](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/table/?pg=grafana-cloud-updates-new-visualization-options-performance-test-analysis-grafana-alerting-improvements-and-more&plcmt=in-text)启用单元格内文本换行。随着 Grafana 11.1 的发布，我们带来了这个期待已久的能力！

默认情况下，文本最长的列会被选为换行目标。另外，你也可以通过 field override 手动配置换行。

### 在 XY chart 中可视化 x 与 y 取值

XY chart——我们正式把它从 public preview 提升为正式可用（GA）——帮助你在一张图中可视化任意的 x 与 y 取值，从而轻松展示两个变量之间的关系。XY chart 通常用于创建散点图，但你也可以用它创建气泡图，此时字段取值决定每个气泡的大小。

更多关于 [Grafana Cloud 可视化](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/?pg=blog&plcmt=body-txt)的内容，请参阅技术文档。

## Grafana Cloud Traces 的流式查询结果

[Grafana Cloud Traces](https://grafana.com/products/cloud/traces/?pg=blog&plcmt=body-txt) 用户现在可以在 TraceQL 查询结果陆续返回时就看到部分结果，而不必等所有结果一次性返回。这让你能立刻开始查看查询匹配到的 trace，从而加快根因分析。

要了解更多关于 Grafana Cloud Traces 的内容，请查看我们的[技术文档](https://grafana.com/docs/grafana-cloud/send-data/traces/traces-query-editor/traceql-search/?pg=blog&plcmt=body-txt/#streaming-results)。

## Grafana Cloud k6 中用 Cloud Insights 做性能测试分析

性能测试的真正价值不在测试本身，而在于能对结果进行分析并得出结论。然而，面对当今日益复杂的系统，这并不总是容易。当测试中出错时，找到根因可能既困难又耗时。

我们希望通过 [Grafana Cloud k6](https://grafana.com/products/cloud/k6//?pg=blog&plcmt=body-txt) 中的 Cloud Insights 来应对这些挑战。Cloud Insights 分析测试运行期间产生的遥测数据（例如指标、日志与 trace），自动识别你所测系统中的问题，并给出修复建议。这帮助你与团队节省时间，更快定位根因。

要使用 Cloud Insights，请在 **Testing & synthetics > Performance** 的 Beta Features 弹窗中启用它。更多信息请参阅 [Cloud Insights 文档](https://grafana.com/docs/grafana-cloud/testing/k6/analyze-results/get-cloud-insights/?pg=blog&plcmt=body-txt)。

## Grafana Explore 中的日志过滤与固定

[Grafana Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 现在支持在[内容大纲（content outline）](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt/#content-outline)中过滤与固定日志。内容大纲是一个侧边导航栏，跟踪你创建的查询与可视化面板。现在所有日志级别都会自动出现在内容大纲中。

下图示意 Explore 中日志过滤与固定的交互流程：

```
  ┌───────────────────────────┬──────────────────────────────┐
  │ 日志面板                  │ 内容大纲（Content outline）  │
  │                           │                              │
  │ 12:01:03 ERROR db timeout │  ▸ 查询 / 面板列表           │
  │ 12:01:07 INFO  retry      │  ▸ 日志级别                  │
  │ 12:01:12 WARN  slow query │     ERROR / WARN / INFO / …  │
  │   鼠标悬停 ▸ ··· 菜单     │                              │
  │        │                  │  ▸ 已固定日志（Pin）         │
  │        ├─ Pin to content ─┼──▶ 12:01:03 db timeout       │
  │        │  outline         │                              │
  │        └─ 点击日志 ⇒ 上下文弹窗 / 分屏时间范围对照        │
  └───────────────────────────┴──────────────────────────────┘
```

**过滤日志**：你现在可以按日志级别过滤，目前支持 Elasticsearch 与 Loki 数据源。要选择多个过滤器，在 Mac 上按住 command 键、在 Windows 上按住 control 键点击即可。

**固定日志**：你也可以把日志固定到内容大纲，方便在排查过程中随时参考。要固定一条日志，把鼠标悬停在日志面板中的该条日志上，点击日志行菜单中的 **Pin to content outline** 图标。点击已固定的日志会打开日志上下文弹窗，显示该日志与其他日志的上下文以及高亮位置。在这里你还可以在分屏模式下打开日志，左窗格保留原时间范围，右窗格使用该日志特有的时间范围。

关于 Grafana Explore 的更多内容，可以阅读我们的[技术文档](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt)。

## Grafana Cloud Frontend Observability 中的私有 source map 上传

本月，我们在 [Grafana Cloud Frontend Observability](https://grafana.com/products/cloud/frontend-observability-for-real-user-monitoring/?pg=blog&plcmt=body-txt) 中引入了私有 source map 上传。这是我们托管的真实用户监控（RUM）服务，提供对最终用户体验的可操作洞察。有了这项新能力，Frontend Observability 现在可以使用 source map 把 JavaScript 浏览器错误的堆栈追踪还原为原始表示，这样你就能看到导致问题的确切代码行。

在推出该特性之前，source map 必须公开可访问，Grafana Cloud 才能抓取它们。对许多用户来说这并不理想，因为这意味着需要暴露部分 IP。现在，Frontend Observability 为用户提供了一个选项：既能让错误堆栈去混淆，又能保持 source map 私有。

只需把[新发布的 JavaScript bundler 插件](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/sourcemap-upload-plugins/?pg=blog&plcmt=body-txt)加入你的构建流水线，填入 Frontend Observability 插件应用提供的配置上下文，你就能看到完整的错误堆栈追踪，而无需把 source map 与应用 bundle 一起公开托管。

要了解更多，请参阅我们的 [Frontend Observability 文档](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/sourcemap-upload-plugins/?pg=blog&plcmt=body-txt)。

## Grafana Alerting 改进

我们对 Grafana Alerting 做了若干更新，包括管理 silence 的新选项，以及为告警通知消息选择模板的更简便方式。

### 带 RBAC 的规则级 silence

你现在可以通过以下权限决定谁能创建、编辑与读取 silence：

- 拥有 `alert.silences:create` 权限（限定在某个文件夹内）的用户，可以为该文件夹及其子文件夹内包含的规则创建 silence。
- 拥有 `alert.silences:read` 权限（限定在某个文件夹内）的用户，可以读取该文件夹及其子文件夹内包含的规则的 silence，以及通用 silence。
- 拥有 `alert.silences:write` 权限（限定在某个文件夹内）的用户，可以使该文件夹及其子文件夹内包含的规则的 silence 过期并重新创建。

### 带权限的规则级 silence

你可以更便捷地直接从**告警规则列表**视图或**详情**页面创建 silence。这些规则级 silence 保证只作用于单条规则，而读取、创建、更新或删除的权限与该用户对该规则的权限绑定。

### 告警模板选择器

现在你可以在 **Contact Points** 表单中添加模板选择器，轻松选择要在告警通知消息中使用哪些模板。你可以从现有模板中选择，也可以按需定制一个。你可以在这两个标签页之间切换，浏览可用模板列表并复制到自定义版本中。

关于在 Grafana Cloud 中设置告警的更多内容，请参阅我们的[技术文档](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)。

## 新集成：Catchpoint

你现在可以在 Grafana Cloud 中[轻松监控 Catchpoint](https://grafana.com/solutions/catchpoint/monitor/?pg=blog&plcmt=body-txt)——这是一个数字体验平台，提供对网站、应用与基础设施性能及可用性的实时洞察。该集成包含[五个有用的告警](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-catchpoint/?pg=blog&plcmt=body-txt/#alerts)与[三个预构建仪表盘](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-catchpoint/?pg=grafana-cloud-updates-new-visualization-options-performance-test-analysis-grafana-alerting-improvements-and-more&plcmt=in-text#dashboards)，帮助你监控并可视化 Catchpoint 指标。

此外，我们还推出了 [Catchpoint Enterprise 数据源插件](https://grafana.com/docs/plugins/grafana-catchpoint-datasource/latest/?pg=blog&plcmt=body-txt)，让你可以在 Grafana 内查询并可视化 `Tests`、`RUM` 与 `SLO` 数据。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

> 💡 **译注**：本期几项更新其实指向同一个方向——**把「被动查看」变成「主动定位」**：TraceQL 流式返回让你不必等全量结果、Explore 的 pin log 让你在排查中随时回看关键日志、Cloud Insights 直接对测试结果做自动归因。另注意 silencing 权限的三个粒度：`create` / `read` / `write` 是**分开**的，也就是说可以做到「能让别人创建 silence，但不能读取别人创建的 silence」这类组合，这在多团队共享 Grafana 时很实用。

---

## 总结

**关键结论**

- 随着 Grafana 11.1 的发布，我们带来了这个期待已久的能力！
- 在 stat 可视化中，百分比变化的默认行为是把正向变化显示为绿色、负向变化显示为红色
- 默认情况下，文本最长的列会被选为换行目标

**行文脉络**

- 数据可视化增强
- Grafana Cloud Traces 的流式查询结果
- Grafana Cloud k6 中用 Cloud Insights 做性能测试分析
- Grafana Explore 中的日志过滤与固定
- Grafana Cloud Frontend Observability 中的私有 source map 上传
- Grafana Alerting 改进
- 新集成：Catchpoint

*（本段由正文结构与核心要点自动整理。）*

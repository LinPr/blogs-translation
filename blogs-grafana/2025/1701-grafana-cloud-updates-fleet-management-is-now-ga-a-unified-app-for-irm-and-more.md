# Grafana Cloud 更新：Fleet Management 正式 GA、统一的 IRM 应用等

> 原文标题：Grafana Cloud updates: Fleet Management is now GA, a unified app for IRM, and more
> 原文链接：https://grafana.com/blog/grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more/
> 发布日期：2025-03-19

---


## 核心要点

- 000 个 marker 图层在切换到 WebGL 之前与之后的样子
- 图层切换到 Web Graphics Library（WebGL）——一种用于渲染高性能交互式 3D 与 2D 图形的 JavaScript API
- 只为会有 LBAC 规则的团队添加查询权限，并移除默认的 Viewer 与 Editor 查询权限
- 此前，Grafana 目录中的插件详情页依赖开发者提供的自定义链接，导致可得信息不一致
- 借助新的 Grafana Cloud IRM 应用，你现在可以在一个统一的首页上看到所有告警组与事故

## 导读

我们持续在 Grafana Cloud——由开源 Grafana LGTM Stack（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 Trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责指标）驱动的全托管可观测性平台——中发布有用的更新和有趣的功能。（全文分 6 个小节展开。）

---

万一你错过了，这里是本月 Grafana Cloud 最新最亮更新的月度汇总。你也可以在[《Grafana Cloud 新特性》文档](https://grafana.com/docs/grafana-cloud/whats-new/?pg=blog&plcmt=body-txt)中读到我们为 Grafana Cloud 添加的全部特性。

如果你还不是 Grafana Cloud 用户，[今天就注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个账号！你可以通过我们慷慨的 Cloud Free 套餐免费试用其中任何特性（以及更多）。

## Fleet Management 现已 GA

去年十一月，我们宣布 [Grafana Fleet Management 公开预览](https://grafana.com/blog/2024/11/20/easily-control-observability-collectors-at-scale-with-fleet-management-in-grafana-cloud/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)，这项功能让你大规模管理多个遥测 collector 部署。你可以用 Fleet Management 远程配置 collector、监控 collector 健康，并基于属性把配置分派给 collector。

本月，我们很高兴地宣布 [Fleet Management 已正式可用](https://grafana.com/blog/2025/03/12/telemetry-pipeline-management-at-any-scale-fleet-management-in-grafana-cloud-is-generally-available/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)，并且包含一系列帮助你监控与管理 collector fleet 的新特性。

GA 版的亮点包括：

- 用 [Terraform](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/set-up/infrastructure-as-code/terraform/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text) 配置 collector 与配置流水线。
- 把 collector 作为原生 [Kubernetes](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/set-up/onboard-collectors/kubernetes/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text) 资源来部署与配置。
- 从[集成目录](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/set-up/configuration-pipelines/integrations/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)添加预构建的配置流水线。

想了解更多，请查看我们的 [Fleet Management 文档](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)。你也可以看下面的视频演示。

## 新的统一 Grafana Cloud IRM 应用

本月，我们[推出了 Grafana Cloud IRM](https://grafana.com/blog/2025/03/11/oncall-management-incident-response-grafana-cloud-irm/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)——这是一个把 OnCall 与 Incident 应用合并的新方案，在 Grafana Cloud 内提供更统一、更快速的事故响应与管理体验。

借助新的 Grafana Cloud IRM 应用，你现在可以在一个统一的首页上看到所有告警组与事故。这为更一致的用户体验打下基础，例如统一的 webhook 系统。

![](https://grafana.com/media/blog/2025/03/grafana-cloud-updates/grafana-cloud-updates-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

Grafana Cloud IRM 应用将在本月内铺开到所有 Grafana Cloud 环境，并会出现在左侧面板中，与其它 Grafana Cloud 方案并列。接下来一个月里，我们仍会在面板中显示旧版 OnCall 与 Incident 应用，同时给出通知引导用户前往新的统一 IRM 应用。现有链接也会继续可用，会把用户重定向到 IRM 应用中的同一页面。

你可以在我们的[文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/?pg=blog&plcmt=body-txt)中，以及通过下面的视频进一步了解 Grafana Cloud IRM。

## 数据可视化与 Dashboard 增强

我们一直在探索新方式，帮你快速可视化数据并从中获得洞察。本月我们有以下相关更新：[geomap](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/geomap/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)、[actions](https://grafana.com/docs/grafana-cloud/visualizations/panels-visualizations/configure-data-links/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text#actions) 与 [Dashboard transformation](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)。

### geomap 可视化的性能改进

我们已正式为 geomap 可视化中的 marker 图层切换到 [Web Graphics Library（WebGL）](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API)——一种用于渲染高性能交互式 3D 与 2D 图形的 JavaScript API。[marker 图层](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/geomap/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text#markers-layer)让你可以把数据点显示为不同形状的 marker，例如圆形、方形、三角形或星形。

该特性现已正式可用，在性能与稳定性上都有显著提升，数据集越大效果越明显。下面的 GIF 展示了 1,000 个 marker 图层在切换到 WebGL 之前与之后的样子。

**WebGL 之前：**

**WebGL 之后**：

你可以在我们的[技术文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/geomap/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)中进一步了解 geomap。

### 可视化 actions 现已 GA

在 Grafana Cloud 中，[actions](https://grafana.com/docs/grafana-cloud/visualizations/panels-visualizations/configure-data-links/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text#actions) 让你直接从一个 Dashboard panel 触发基础的、未认证的 API 调用，以启动某些流程，例如关停一台服务器。现在，这些 actions 已对以下可视化正式可用：

- Time series
- Bar chart
- Candlestick
- State timeline
- Status history
- Table
- Trend
- XY chart

你可以在 panel 编辑面板的 Data links and actions 区域找到 actions（该区域此前叫 Data links）。

### table 可视化新增 Actions 单元格类型

说到 actions，table 可视化现在新增了 Actions 单元格类型，让你直接从表格单元格触发 actions。这一增强也同样已正式可用，允许你在某一表格列内定义自定义 action，例如触发外部工作流。

你可以在我们的[文档](https://grafana.com/docs/grafana-cloud/visualizations/panels-visualizations/visualizations/table/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text#actions)中进一步了解如何使用 actions。

### Dashboard 变量现已支持所有 transformation

[变量（Variables）](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=blog&plcmt=body-txt)是一项强大的功能，能让你的 Dashboard 更具动态性。它让你无需修改查询或重建 Dashboard，就能过滤与搜索你最关心的数据。而 [transformation](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)是另一项有用功能，让你在应用可视化之前对查询返回的数据做加工。

在之前的版本中，我们只为一小部分 transformation 增加了对 Dashboard 变量的支持。现在，这一能力已扩展到**所有**适用的 transformation。

transformation 中的所有文本输入字段都接受[变量语法](https://grafana.com/docs/grafana-cloud/visualizations/dashboards/variables/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)：

![](https://grafana.com/media/blog/2025/03/grafana-cloud-updates/grafana-cloud-updates-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## Grafana Cloud Metrics 中的 OTel resource attribute 标签

OpenTelemetry 指标使用 resource attribute 来描述产生遥测数据的某个[资源（resource）](https://opentelemetry.io/docs/languages/js/resources/)——即实体——所具有的一组特征。例如，一个 host 资源可能有多个属性，包括 ID、镜像与类型。

本月，我们开始把[一份默认的 resource attribute 列表](https://grafana.com/docs/mimir/next/configure/configure-otel-collector/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text#work-with-default-opentelemetry-labels)作为标签，滚动发布到 [Grafana Cloud Metrics](https://grafana.com/products/cloud/metrics/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)——Grafana Cloud 中全托管、高可扩展的指标服务——以简化发送 OTel 指标用户的数据探索与关联。预计整体铺开需要数周时间。

你可以在我们的 [Grafana Cloud Metrics 文档](https://grafana.com/docs/mimir/next/configure/configure-otel-collector/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)中了解更多。

## 数据源插件更新

### 插件详情页的标准化链接

我们很高兴分享 [Grafana 插件目录](https://grafana.com/grafana/plugins/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)的一项重大改进，它同时惠及 Grafana 用户与插件开发者：在插件详情页引入标准化链接。

这一改动让用户更容易与开发者互动，并找到充分发挥插件价值所需的关键信息。反过来，开发者也能从社区获得更有价值的反馈与支持。

此前，Grafana 目录中的插件详情页依赖开发者提供的自定义链接，导致可得信息不一致。这些自定义链接仍可配置，但现在会为关键要素补充标准链接，例如提交 issue，或在插件开源时跳转到源码仓库。

![](https://grafana.com/media/blog/2025/03/grafana-cloud-updates/grafana-cloud-updates-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

该特性处于公开预览阶段。建议插件开发者在目录中打开自己的插件，检查推断出的链接。想了解更多，请参考我们的[文档](https://grafana.com/docs/grafana-cloud/whats-new/2025-03-12-plugin-details-links-improvements/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)。

### 指标数据源的 LBAC

我们知道，当团队使用大量不同数据源时，在 Dashboard 上协作可能很困难。为解决这一问题，我们正为指标数据源——即由 Grafana Mimir 创建的数据源——推出基于标签的访问控制（Label Based Access Control，LBAC）。

该特性目前处于实验阶段，通过基于标签过滤指标，实现对数据源的细粒度访问控制。它让管理员为团队配置访问规则，确保用户只能查询与其标签权限相关的数据。

特性亮点包括：

- 团队可以查看同一数据源在应用不同 LBAC 规则后的查询结果
- 可通过 API 与 UI 配置
- 简化的 LBAC 记法会自动转换为正确的自定义 header

![](https://grafana.com/media/blog/2025/03/grafana-cloud-updates/grafana-cloud-updates-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

使用该特性时，我们还建议遵循以下最佳实践：

- 只为会有 LBAC 规则的团队添加查询权限，并移除默认的 `Viewer` 与 `Editor` 查询权限。
- 作为初始配置，为每个团队定义尽量少的规则，并确保它们之间是叠加关系，而不是互相否定的关系。
- 验证规则时，在 [Explore 视图](https://grafana.com/docs/grafana/latest/explore/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)中逐条测试。这样你能看到特定规则实际会返回哪些指标。

想进一步了解该特性，请查看我们的[技术文档](https://grafana.com/docs/grafana/latest/administration/data-source-management/teamlbac/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)。

### Grafana SLO 支持 Graphite、Splunk 与 AppDynamics 数据源

Grafana SLO——一个让你在 Grafana Cloud 中轻松创建、管理与扩展服务等级目标（SLO）、SLO Dashboard 与错误预算告警的应用——现在支持 [Graphite](https://grafana.com/docs/grafana/latest/datasources/graphite/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)、[Splunk](https://grafana.com/docs/plugins/grafana-splunk-datasource/latest/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text) 与 [AppDynamics](https://grafana.com/docs/plugins/dlopes7-appdynamics-datasource/latest/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text) 数据源。

这一更新让团队能监控并改进更多服务的可靠性，也能在更广泛的可观测性数据范围内跟踪 SLO。

请查看我们的[文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/slo/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)以进一步了解 Grafana SLO。

## 新的告警特性

最后，本月面向 Grafana Cloud 用户的告警更新包括：

- **[支持 Jira Service Management 联系点](https://grafana.com/docs/grafana-cloud/whats-new/2025-03-05-alerting-support-for-jira-service-management-contact-point/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)**：为回应最近 [OpsGenie 的弃用](https://community.atlassian.com/forums/Opsgenie-articles/Opsgenie-Login-Deprecation-Announcement/ba-p/2698526)，Grafana Alerting 现在支持把 Jira Service Management 作为 Grafana 托管的[联系点](https://grafana.com/docs/grafana/latest/alerting/configure-notifications/manage-contact-points/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)。
- **[告警规则版本历史](https://grafana.com/docs/grafana-cloud/whats-new/2025-03-05-alert-rule-version-history/?pg=grafana-cloud-updates-fleet-management-is-now-ga-a-unified-app-for-irm-and-more&plcmt=in-text)**：Grafana 托管的告警现在支持版本历史。只需进入任一 Grafana 托管告警规则的 Alert details 视图，点击 **Version** 标签页，即可查看、对比与恢复告警的历史版本。

下图示意 IRM 应用合并前后的结构变化：

```
      合并前                                    合并后
 ┌──────────────┐  ┌──────────────┐      ┌──────────────────────────┐
 │  OnCall 应用 │  │ Incident 应用│      │  Grafana Cloud IRM 应用  │
 │  ├ on-call   │  │  ├ incidents │      │  ├ on-call               │
 │  └ schedules │  │  └ postmortem│      │  ├ incidents             │
 └──────────────┘  └──────────────┘      │  └ 统一首页 / 统一 webhook│
                                          └──────────────────────────┘
   旧链接 ──────────────────────────────────▶ 自动重定向到 IRM 内同页
```

对用户来说，这是一次"入口收敛"：导航从两个应用变成一个，但旧 URL 保留重定向，避免书签与外部集成失效。

> 💡 **译注**：LBAC（Label Based Access Control）与 Grafana 的 RBAC 不同：RBAC 管的是"你能对哪个资源做什么操作"，LBAC 管的是"你能看到同一个数据源里的哪部分时间序列"。它通过在查询上追加标签匹配来实现，所以规则设计要特别小心——规则之间是叠加（AND）还是覆盖，写错就会导致团队成员看到不该看的数据，或看不到本该看的数据。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手事故响应与管理最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&redirectPath=irm&plcmt=in-text)**！***

---

## 总结

**关键结论**

- 000 个 marker 图层在切换到 WebGL 之前与之后的样子
- 图层切换到 Web Graphics Library（WebGL）——一种用于渲染高性能交互式 3D 与 2D 图形的 JavaScript API
- 只为会有 LBAC 规则的团队添加查询权限，并移除默认的 Viewer 与 Editor 查询权限

**行文脉络**

- Fleet Management 现已 GA
- 新的统一 Grafana Cloud IRM 应用
- 数据可视化与 Dashboard 增强
- Grafana Cloud Metrics 中的 OTel resource attribute 标签
- 数据源插件更新
- 新的告警特性

*（本段由正文结构与核心要点自动整理。）*

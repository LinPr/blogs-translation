# Grafana Cloud 更新：Kubernetes Monitoring 增强、Grafana Cloud k6 中的浏览器测试，以及更多

> 原文标题：Grafana Cloud updates: Kubernetes Monitoring enhancements, browser tests in Grafana Cloud k6, and more
> 原文链接：https://grafana.com/blog/grafana-cloud-updates-kubernetes-monitoring-enhancements-browser-tests-in-grafana-cloud-k6-and-more/
> 发布日期：2024-07-17

---


## 核心要点

- 在 Grafana 10 发布时，我们宣布了 Scenes——我们用于 Grafana 仪表盘的新前端框架
- 最近我们推出了 Cost Overview 标签页，其中的面板展示 90 天视角的总计算成本、每 Pod 平均成本与平均 Pod 数量
- 这个 90 天周期包含过去 30 天，以及该窗口之前 30 天与之后 30 天
- 过去几个月里，我们一直在稳定 k6-browser 模块及其 API，它帮助你模拟用户如何与浏览器页面交互，并收集该交互的性能指标
- 6 在处理大量虚拟用户（VU）的浏览器测试时的性能

## 导读

我们持续在 Grafana Cloud——由开源 Grafana LGTM Stack（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责指标）驱动的全托管可观测平台——上推出实用更新与有趣特性。（全文分 6 个小节展开。）

---

万一你错过了，这里是本月 Grafana Cloud 最值得关注的更新汇总。你也可以在我们的 [Grafana Cloud 新特性文档](https://grafana.com/docs/grafana-cloud/whats-new/?pg=blog&plcmt=body-txt)中读到我们为 Grafana Cloud 添加的全部特性。

如果你还不是 Grafana Cloud 用户，[今天就来注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个账号吧！借助我们慷慨的 Cloud Free 方案，你可以免费试用这些特性（以及更多）。

## Kubernetes Monitoring 的改进

这个月，我们很高兴分享 [Grafana Cloud 中的 Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)的多项改进，包括帮助监控成本与网络带宽的新可视化，以及简化排障的新工具。

### 成本与资源管理的新可视化

随着 Kubernetes 集群规模扩大，相关的云成本也会迅速上升。为帮助你应对这一点，并对支出提供全面洞察，我们已把成本管理做成 Kubernetes Monitoring 方案的重要组成部分。

最近我们推出了 **[Cost Overview](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/manage-costs/?pg=grafana-cloud-updates-kubernetes-monitoring-enhancements-browser-tests-in-grafana-cloud-k6-and-more&plcmt=in-text#cost-overview)** 标签页，其中的面板展示 90 天视角的总计算成本、每 Pod 平均成本与平均 Pod 数量。这个 90 天周期包含过去 30 天，以及该窗口之前 30 天与之后 30 天。

你还可以看到所用各家云服务商各自的成本（在所选时间范围内计算）、所有服务商的总成本、空闲 CPU 核心的 30 天预测成本，以及未认领 Persistent Volume 的百分比。

我们也知道，密切关注 Kubernetes 部署中的资源使用很重要。因此，在集群、namespace、workload、节点或 Pod 的每个[详情页](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=grafana-cloud-updates-kubernetes-monitoring-enhancements-browser-tests-in-grafana-cloud-k6-and-more&plcmt=in-text#drill-into-data)上，你现在可以看到以下数据：

- **Network bandwidth**：接收与发送字节的速率。
- **Network saturation**：接收与发送丢包的速率。

### 更快更简单的排障

我们在 Kubernetes Monitoring 中引入了若干新的排障手段，包括：

- 查找已删除的对象，例如集群、节点、Pod、容器、workload 与 namespace。
- 在图上缩放某个特定区域以缩小时间范围。
- 从首页直接跳转到集群、节点、workload 与告警列表。

下面逐一细看。

#### 查找已删除的对象

你现在可以[查找已删除的对象](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=grafana-cloud-updates-kubernetes-monitoring-enhancements-browser-tests-in-grafana-cloud-k6-and-more&plcmt=in-text#find-deleted-kubernetes-objects)，从而更好地理解过去发生的事件。做法是把时间范围选择器设到过去的某个时间段。

下面的示例展示了过去 30 天的时间范围，并筛选出状态为「No data」的节点。随后 Node 详情页会显示一张图，描绘该节点何时过期。

#### 放大以细化时间范围

现在可以在图上缩放来[缩小时间范围](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=grafana-cloud-updates-kubernetes-monitoring-enhancements-browser-tests-in-grafana-cloud-k6-and-more&plcmt=in-text#analyze-historical-data)，做更有针对性的历史分析。例如，你可以用这个特性了解特定时间段内 CPU 使用与内存使用的历史模式。该时间范围会一直保持选中，直到你点击 **Back to default**。

#### 直接跳转到集群、节点、workload 与告警

现在你可以从首页直接跳转到集群、节点与 workload 列表。

想进一步了解 Grafana Cloud 中的 Kubernetes Monitoring，请查看我们的[技术文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/?pg=grafana-cloud-updates-kubernetes-monitoring-enhancements-browser-tests-in-grafana-cloud-k6-and-more&plcmt=in-text)。

## Grafana Cloud k6 中的浏览器测试

过去几个月里，我们一直在[稳定 k6-browser 模块及其 API](https://github.com/grafana/k6/blob/master/release%20notes/v0.52.0.md#k6browser-has-graduated-from-an-experimental-module-3793)，它帮助你模拟用户如何与浏览器页面交互，并收集该交互的性能指标。我们还一直在努力提升 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=grafana-cloud-updates-kubernetes-monitoring-enhancements-browser-tests-in-grafana-cloud-k6-and-more&plcmt=in-text) 在处理大量虚拟用户（VU）的浏览器测试时的性能。

这个月，我们很高兴地宣布 Grafana Cloud k6 中的浏览器测试正式可用！你现在可以用多个 VU 运行浏览器测试，从而更好地理解用户体验，并识别与修复前端性能问题。

作为本次发布的一部分，我们还引入了浏览器时间线与浏览器截图特性：

- **Browser timeline**：Grafana k6 浏览器模块现在使用 OpenTelemetry 生成 span 与 trace，以匹配虚拟用户在测试脚本中执行代码时的行为与浏览器交互。结果被流式传输到 Grafana Cloud k6，并显示在测试结果页面的 Browser Timeline 区域，提供浏览器测试的详细时间线。你可以可视化脚本中每个页面的加载时间、Web Vital 指标与已执行方法等细节，从而更好地理解应用性能。

- **Browser screenshots**：该特性让你查看浏览器测试期间用 `page.screenshot` 方法拍摄的截图。你可以点击每个截图缩略图，打开一个对话框显示放大的图像，也可以下载图像文件。

关于 Grafana Cloud k6 中浏览器测试的更多细节，请参考我们的[技术文档](https://grafana.com/docs/grafana-cloud/testing/k6/get-started/run-your-first-browser-tests/?pg=grafana-cloud-updates-kubernetes-monitoring-enhancements-browser-tests-in-grafana-cloud-k6-and-more&plcmt=in-text)。

## Explore Logs 进入公开预览

Explore Logs 现在以公开预览的形式向大多数 Grafana Cloud 用户开放！Explore Logs 在 GrafanaCON 2024 上首次亮相，帮助开发者快速排障并从日志中获得洞察——无需编写 LogQL 查询。

Explore Logs 还让开发团队能够：

- 通过直方图中的服务，快速识别行为变化
- 使用 patterns 特性识别重复的日志行
- 轻松记住并与队友分享状态
- 借助视觉提示与点击式体验，逐步下钻到根因

想了解更多，请看我们的[技术文档](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/logs/?pg=grafana-cloud-updates-kubernetes-monitoring-enhancements-browser-tests-in-grafana-cloud-k6-and-more&plcmt=in-text)。

## 数据可视化更新

### Scenes 驱动的仪表盘新特性

在 Grafana 10 发布时，我们[宣布了 Scenes](https://grafana.com/blog/2023/08/03/new-in-grafana-10-grafana-scenes-for-building-dynamic-dashboarding-experiences/?pg=grafana-cloud-updates-kubernetes-monitoring-enhancements-browser-tests-in-grafana-cloud-k6-and-more&plcmt=in-text)——我们用于 Grafana 仪表盘的新前端框架。如今，构成仪表盘的一切——面板、变量、行、时间范围、转换与 section——都是开发者可以纳入应用的组件。

过去几个月里，我们一直在做仪表盘架构的大版本更新，把它迁移到 Scenes 库，从而获得更稳定、更动态、更灵活的仪表盘。作为这次更新的一部分，我们引入：

- **编辑模式（Edit mode）**：在仪表盘编辑过程中，浏览所有可视化选项有时很困难。通过引入 Edit mode，我们提供了一种更易发现、更易交互的仪表盘编辑体验。
- **模板变量与时间选择器固定定位**：我们把时间选择器移入仪表盘画布，现在它与模板变量一起，在你滚动仪表盘时会固定在顶部。这是一个[呼声很高的特性](https://github.com/grafana/grafana/issues/11166)，我们很高兴把它交付给社区。

关于新的 Scenes 驱动仪表盘，详见我们的[技术文档](https://grafana.com/docs/grafana-cloud/whats-new/scenes-powered-dashboards-is-generally-available/?pg=grafana-cloud-updates-kubernetes-monitoring-enhancements-browser-tests-in-grafana-cloud-k6-and-more&plcmt=in-text)。

### canvas 可视化中的数据链接改进

我们更新了 canvas 可视化，让你无需使用 override 就能把[数据链接](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-data-links/?pg=grafana-cloud-updates-kubernetes-monitoring-enhancements-browser-tests-in-grafana-cloud-k6-and-more&plcmt=in-text)——它允许你在保持源面板上下文的前提下链接到其他面板、仪表盘与外部资源——添加到 canvas 元素上。**Selected element** 配置现在包含 **Data links** 区域，你可以用与其他可视化相同的步骤为元素添加数据链接。

你可以把 canvas 元素中的数据链接配置为单击即打开。要启用该功能，在 **Selected element** 的数据链接选项中打开 **One-click** 开关。如果某个元素有多个数据链接，列表中第一个链接具备单击打开能力。

作为这项改进的一部分，我们还增加了通过拖拽控制数据链接显示顺序的能力。该改进已应用于所有可视化。

## Grafana Cloud Traces 与 RetryInfo

[Grafana Cloud Traces](https://grafana.com/products/cloud/traces/?pg=blog&plcmt=body-txt) 现在会返回 `RetryInfo`，以正确指示可重试错误。这一改动符合 [OpenTelemetry 规范](https://opentelemetry.io/docs/specs/otlp/#failures)，该规范指出当可重试错误表明遥测数据处理失败时，客户端应记录该错误，并可以重试导出同一份数据。例如，服务器临时无法处理数据时就可能发生这种情况。

如果错误可重试，collector 会保留数据，并在服务器返回的时间间隔之后再次尝试发送。

更多信息见我们的[重试 `RESOURCE_EXHAUSTED` 失败](https://grafana.com/docs/grafana-cloud/send-data/traces/set-up/troubleshoot/?pg=grafana-cloud-updates-kubernetes-monitoring-enhancements-browser-tests-in-grafana-cloud-k6-and-more&plcmt=in-text)页面。

## 集成与数据源插件

- **Supabase**：你现在可以在 Grafana Cloud 中[轻松监控 Supabase](https://grafana.com/solutions/supabase/monitor/?pg=grafana-cloud-updates-kubernetes-monitoring-enhancements-browser-tests-in-grafana-cloud-k6-and-more&plcmt=in-text)——一个开源的、兼容 Firebase 的方案。该集成还包含一个[预置仪表盘](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-supabase/?pg=grafana-cloud-updates-kubernetes-monitoring-enhancements-browser-tests-in-grafana-cloud-k6-and-more&plcmt=in-text#dashboards)，为你提供 Supabase 性能指标的全面概览。
- **GitLab**：我们近期发布了 [GitLab Enterprise 数据源插件](https://grafana.com/docs/plugins/grafana-gitlab-datasource/latest/?pg=grafana-cloud-updates-kubernetes-monitoring-enhancements-browser-tests-in-grafana-cloud-k6-and-more&plcmt=in-text) v2.0。该插件已更新到最新的 GitLab API 版本，这对 **[Projects](https://docs.gitlab.com/ee/api/projects.html)** 查询带来了一些潜在的破坏性变更：

  - *public* 字段已被移除，应改用已有的 *visibility* 字段。
  - *public\_builds* 现在称为 *public\_jobs*。
- **Adobe Analytics**：新的 [Adobe Analytics Enterprise 数据源插件](https://grafana.com/grafana/plugins/grafana-adobeanalytics-datasource/?pg=grafana-cloud-updates-kubernetes-monitoring-enhancements-browser-tests-in-grafana-cloud-k6-and-more&plcmt=in-text)让你可以检索并可视化来自 Adobe Analytics 的报表数据。

下图示意本月几项更新的位置关系：

```
  ┌────────────────────────── Grafana Cloud ──────────────────────────┐
  │                                                                   │
  │  ┌────────────────┐   ┌────────────────┐   ┌──────────────────┐  │
  │  │ Kubernetes     │   │ Grafana Cloud  │   │ Explore Logs     │  │
  │  │ Monitoring     │   │ k6             │   │ （公开预览）     │  │
  │  ├────────────────┤   ├────────────────┤   ├──────────────────┤  │
  │  │ Cost Overview  │   │ browser tests  │   │ 直方图 / patterns│  │
  │  │ 90 天成本视图  │   │  GA、多 VU     │   │ 点击式下钻       │  │
  │  │ 网络带宽/饱和  │   │ Browser        │   │ 无需写 LogQL     │  │
  │  │ 查已删对象     │   │ Timeline       │   └──────────────────┘  │
  │  │ 图上缩放       │   │ Screenshots    │                         │
  │  └────────────────┘   └────────────────┘                         │
  │                                                                   │
  │  ┌────────────────┐   ┌────────────────┐   ┌──────────────────┐  │
  │  │ Scenes 仪表盘  │   │ Canvas 数据链接│   │ Traces           │  │
  │  │ Edit mode      │   │ 无需 override  │   │ RetryInfo        │  │
  │  │ 变量/时间固定  │   │ 一键打开/排序  │   │ 对齐 OTLP 规范   │  │
  │  └────────────────┘   └────────────────┘   └──────────────────┘  │
  └───────────────────────────────────────────────────────────────────┘
```

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

> 💡 **译注**：文中的 `RetryInfo` 是 OTLP 规范里的一个细节：当服务端返回 `RESOURCE_EXHAUSTED` 这类**可重试**错误时会附带 `RetryInfo`，告诉客户端「过多久再来」。收到之后，collector 不会丢弃手上的数据，而是保留批次、等服务器给的时间间隔过去再重试同样的数据；反之若错误不可重试（例如数据格式非法），重试就是浪费，应该直接丢弃并记日志。这条链路是 OTel exporter 队列与重试策略的基础。

---

## 总结

**关键结论**

- 在 Grafana 10 发布时，我们宣布了 Scenes——我们用于 Grafana 仪表盘的新前端框架
- 最近我们推出了 Cost Overview 标签页，其中的面板展示 90 天视角的总计算成本、每 Pod 平均成本与平均 Pod 数量
- 这个 90 天周期包含过去 30 天，以及该窗口之前 30 天与之后 30 天

**行文脉络**

- Kubernetes Monitoring 的改进
- Grafana Cloud k6 中的浏览器测试
- Explore Logs 进入公开预览
- 数据可视化更新
- Grafana Cloud Traces 与 RetryInfo
- 集成与数据源插件

*（本段由正文结构与核心要点自动整理。）*

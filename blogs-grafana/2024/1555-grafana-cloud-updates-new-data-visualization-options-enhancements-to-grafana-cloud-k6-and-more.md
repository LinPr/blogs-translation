# Grafana Cloud 更新：新的数据可视化选项、Grafana Cloud k6 增强等

> 原文标题：Grafana Cloud updates: new data visualization options, enhancements to Grafana Cloud k6, and more
> 原文链接：https://grafana.com/blog/grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more/
> 发布日期：2024-08-22

---


## 核心要点

- setup-k6-action：用这个 action 在你的 CI/CD 工作流中安装特定版本的 k6。它在运行多个测试项目时提供灵活性，并有助于加速测试任务的执行
- 默认情况下，你的 stack 角色（Admin、Editor 或 Viewer）会被用作 Grafana Cloud k6 的 RBAC 角色
- 本月，我们分享几项 Grafana Cloud k6 的更新——这是由 Grafana k6 驱动的全托管性能测试平台——涉及测试结果可视化、自动化与安全
- s，让你更容易自动化 Grafana Cloud k6 的性能测试套件与项目
- 你可以在我们的技术文档与这篇博文中进一步了解这些 k6 GitHub actions

## 导读

我们持续在 Grafana Cloud 中推出有用的更新与有趣的特性——它是由开源 Grafana LGTM Stack（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 用于日志、[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 用于可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 用于追踪、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 用于指标）驱动的全托管可观测性平台。（全文分 7 个小节展开。）

---

以防你错过，下面是本月 Grafana Cloud 最新最棒的更新汇总。你也可以在我们的 [Grafana Cloud 新特性文档](https://grafana.com/docs/grafana-cloud/whats-new/?pg=blog&plcmt=body-txt)中了解我们为 Grafana Cloud 添加的全部特性。

如果你还不是 Grafana Cloud 用户，[今天就注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个账号！你可以用我们慷慨的 Cloud Free 套餐免费试用这些特性（以及更多）。

## 数据可视化的新选项

我们一直在探索新颖、有创意的方式，帮你从数据中获得可视化洞察。本月，我们很高兴分享以下 Grafana Cloud 数据可视化体验的更新。

### 状态时间线（state timeline）支持分页

状态时间线可视化[现在支持分页](https://grafana.com/docs/grafana-cloud/whats-new/2024-08-09-state-timeline-supports-pagination/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)，这个特性在针对动态数据源运行查询时尤其有用。

通过 **Page size** 选项，你可以对状态时间线可视化分页，限制一次显示多少条序列。此前，状态时间线中的所有序列都被迫塞进面板的单一窗口，可能很难看清。分页后，可视化会在每页显示全部序列的一个子集。更酷的是，这个新特性基于[社区的贡献](https://github.com/grafana/grafana/pull/89586)。

### 转换（transformations）更新

在 Grafana 中，*[转换](https://grafana.com/docs/grafana-cloud/visualizations/panels-visualizations/query-transform-data/transform-data/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)*是在应用可视化之前对查询返回数据进行处理的强大方式。我们最近推出了转换的新能力，包括：

- **部分转换中可使用变量**：[模板变量](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)现在可用于 **Limit**、**Sort by**、**Filter data by values**、**Grouping to matrix**（[又一个社区贡献](https://github.com/grafana/grafana/pull/88551) ⭐️）、**Heatmap** 与 **Histogram** 转换。这让转换配置可以基于面板数据与仪表盘变量动态变化。
- **能够透视数据帧（pivot data frames）**：通过新的 **transpose** 转换，你可以透视数据帧，把行转换为列，反之亦然。该特性对不支持 pivot 查询的数据源尤其有用，能实现更灵活、更有洞察力的数据可视化。

更多信息请参阅我们的[文档](https://grafana.com/docs/grafana-cloud/visualizations/panels-visualizations/query-transform-data/transform-data/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text#transpose)。

## Grafana Cloud k6 的增强

本月，我们分享几项 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 的更新——这是由 [Grafana k6](https://grafana.com/docs/k6/latest/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text) 驱动的全托管性能测试平台——涉及测试结果可视化、自动化与安全。以下是亮点。

### 把浏览器测试导出为仪表盘摘要

我们最近宣布 [Grafana Cloud k6 浏览器测试正式可用（GA）](https://grafana.com/blog/2024/07/16/grafana-cloud-updates-kubernetes-monitoring-enhancements-browser-tests-in-grafana-cloud-k6-and-more/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text#browser-tests-in-grafana-cloud-k6)。借助浏览器测试，你可以度量 Web 应用的性能与用户体验，包括 Core Web Vitals 之类的重要指标。

现在，你可以把浏览器测试结果导出为 Grafana 仪表盘，以便轻松查看与分析这些重要指标。导出的摘要会逐项拆解每个指标，并解释应用性能可能对用户造成的影响。你可以把这份摘要分享给团队与其他相关方，用来识别优化机会并改善用户体验。

一张浏览器测试结果仪表盘的截图。

想了解更多，请查看我们的[技术文档](https://grafana.com/docs/grafana-cloud/whats-new/2024-07-30-export-grafana-cloud-k6-browser-tests-to-a-dashboard-summary/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)。

### 把 Grafana Cloud k6 集成进 CI/CD 流水线

我们发布了两个新的 k6 GitHub actions，让你更容易自动化 Grafana Cloud k6 的性能测试套件与项目：

- **setup-k6-action**：用这个 action 在你的 CI/CD 工作流中安装特定版本的 k6。它在运行多个测试项目时提供灵活性，并有助于加速测试任务的执行。
- **run-k6-action**：通过这个 action，你可以运行本地与云端测试，并把测试结果上传到 Grafana Cloud k6。它还可用于执行浏览器测试、混合性能测试以及传入 CLI 参数等能力。

你可以在[我们的技术文档](https://grafana.com/docs/grafana-cloud/whats-new/integrate-grafana-cloud-k6-into-your-cicd-pipeline-with-new-k6-github-actions/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)与[这篇博文](https://grafana.com/blog/2024/07/15/performance-testing-with-grafana-k6-and-github-actions/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)中进一步了解这些 k6 GitHub actions。

### 基于角色的访问控制（RBAC）

基于角色的访问控制（Role-based access control，RBAC）现在已在 Grafana Cloud k6 中可用！

你 Grafana Cloud stack 中新的 *Performance Testing* 角色，让你可以细粒度地控制某个用户或团队在 k6 性能测试应用中能做什么——与他们的 Grafana Stack 角色无关。默认情况下，你的 stack 角色（Admin、Editor 或 Viewer）会被用作 Grafana Cloud k6 的 RBAC 角色。你也可以深入定制 RBAC 配置以契合精确需求。

一些新的 RBAC 能力包括：

- **性能测试应用级控制**：定义谁可以操作测试环境变量、创建新的测试项目、设置测试计划。
- **项目级控制**：限制谁可以启动性能测试、查看测试结果、设置项目使用配额。

进一步了解如何在 Grafana Cloud 中配置 RBAC，请参阅[我们的文档](https://grafana.com/docs/grafana-cloud/testing/k6/projects-and-users/configure-rbac/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)。

## 告警历史的集中视图

说到统一监控，现在还可以从[一个集中的页面](https://grafana.com/docs/grafana-cloud/whats-new/centralized-alert-history-page/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)查看由你 Grafana 托管告警规则产生的*所有*告警事件历史。

有了这个新的统一视图，你可以快速发现告警随时间变化的模式、观察趋势、做出预测，甚至调试那些可能触发过于频繁的告警。每当某个告警实例在一段时间内改变状态，就会显示一条告警事件。无论是否设置了静默（silence）或静音时段（mute timing），所有告警事件都会显示，因此你能看到完整的数据历史——即使你未必收到通知。

集中的告警历史视图。

## Kubernetes Monitoring 中的能耗数据

有兴趣查看你 Kubernetes 基础设施组件的能耗指标吗？现在你可以在 Grafana Cloud Kubernetes Monitoring 中做到。

在任意详情页上，只需点击 **Energy** 标签页，即可查看 Kubernetes 工作负载与命名空间、集群、节点、Pod 与容器的能耗使用情况。

想了解更多，请查看我们的 [Kubernetes Monitoring 技术文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text#discover-energy-usage)。

## 支持原生直方图（native histograms）

原生直方图是 Prometheus 中的一种数据类型，可以对观测值生成、存储与查询高分辨率直方图。相比经典直方图，它们通常提供更高分辨率与更直接的插桩方式。

相比经典 Prometheus 直方图，使用原生直方图有以下优势：

- **插桩更简单**：你无需考虑 bucket 边界，因为它们是自动创建的。
- **实践中分辨率更好**：自定义的 bucket 布局通常分辨率不高。
- **原生直方图之间相互兼容**：它们有自动布局，因此很容易合并。

想了解更多并获取该特性私有预览（private preview）的信息，请查看我们的[技术文档](https://grafana.com/docs/grafana-cloud/whats-new/native-histograms/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)。

## Grafana Cloud 集成更新

我们一直在扩充与更新 Grafana Cloud 的集成阵容。最新的部分更新包括：

- **[VMware vSphere](https://grafana.com/solutions/vmware-vsphere/monitor/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)**：现在你可以用 Grafana Cloud 轻松监控你的 vSphere 虚拟化平台部署。
- **[Alloy Health](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-alloy-health/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)**：你可以用这个集成监控 Grafana Alloy 实例的指标与日志。
- [**Apache HTTP Server**](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-apache-http/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text) 集成新增了 HTTP 状态码直方图。
- [**Apache Hadoop**](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-apache-hadoop/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)、[**Apache Mesos**](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-apache-mesos/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text) 与 [**Squid**](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-squid/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text) 集成新增了对 Kubernetes 的支持。
- **[Docker](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-docker/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)**、[**MongoDB**](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-mongodb/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)、[**MySQL**](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-mysql/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text) 与 **[Windows](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-windows-exporter/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)** 集成新增了对 **[Asserts](https://grafana.com/docs/grafana-cloud/monitor-applications/asserts/introduction/about-asserts/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)** 的支持。

## 新的 Enterprise 数据源插件

我们也在稳步扩充 Enterprise 数据源插件目录。所有 Enterprise 插件都由 Grafana Labs 全面支持，并在 Grafana Cloud 所有层级中可用，包括我们慷慨的永久免费套餐。以下是一些可用于查询与可视化数据的新数据源：

- **[Atlassian Statuspage](https://grafana.com/docs/plugins/grafana-atlassianstatuspage-datasource/latest/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)**
- **[Catchpoint](https://grafana.com/grafana/plugins/grafana-catchpoint-datasource/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)**
- **[Drone](https://grafana.com/docs/plugins/grafana-drone-datasource/latest/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)**
- **[Netlify](https://grafana.com/docs/plugins/grafana-netlify-datasource/latest/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)**
- **[Zendesk](https://grafana.com/docs/plugins/grafana-zendesk-datasource/latest/?pg=grafana-cloud-updates-new-data-visualization-options-enhancements-to-grafana-cloud-k6-and-more&plcmt=in-text)**

### 我们的数据源路线图

我们也很高兴分享一份[新的公开路线图](https://github.com/orgs/grafana/projects/619/views/1?pane=info)，涵盖由 Grafana、我们的合作伙伴与社区正在构建的数据源插件。所有 Grafana 现有与潜在用户现在都能看到我们当前的计划、[请求新插件](https://github.com/grafana/grafana/issues/new?assignees=&labels=area%2Fdatasource%2Ctype%2Fnew-plugin-request&projects=&template=3-data_source_request.yaml&title=%5BNew+Data+Source%5D%3A+%3Cname-of-service%3E)、为已有请求投票，或评论提出想法与需求。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、追踪、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

下图汇总本月 Grafana Cloud 更新的三个功能方向：

```
  ┌─────────────────────────────────────────────────────────────────┐
  │              Grafana Cloud（托管于 LGTM Stack 之上）            │
  └───────┬──────────────────┬──────────────────┬───────────────────┘
          │                  │                  │
  ┌───────▼────────┐ ┌───────▼─────────┐ ┌──────▼──────────────┐
  │ 数据可视化     │ │ Cloud k6        │ │ 基础设施与集成      │
  ├────────────────┤ ├─────────────────┤ ├─────────────────────┤
  │ state timeline │ │ 浏览器测试结果  │ │ K8s Energy 标签页   │
  │   分页         │ │   导出为仪表盘  │ │ 原生直方图支持      │
  │ 转换中可用变量 │ │ setup-k6-action │ │ vSphere 集成        │
  │ transpose 转换 │ │ run-k6-action   │ │ Alloy Health        │
  │ （2 项社区贡献）│ │ RBAC 细粒度权限 │ │ Apache/Mongo/MySQL  │
  └────────────────┘ └─────────────────┘ │ 5 个 Enterprise 插件│
                                          └─────────────────────┘

  告警历史集中视图（跨全部 Grafana 托管告警规则）
  ┌──────────────────────────────────────────────────────────────┐
  │  告警实例状态变化 → 生成 alert event                         │
  │      ↓                                                       │
  │  无论是否设了 silence / mute timing，事件都入库              │
  │      ↓                                                       │
  │  集中页面可看：模式 / 趋势 / 预测 / 过度触发调试             │
  └──────────────────────────────────────────────────────────────┘

  原生直方图 vs 经典直方图
  ┌──────────────────────────┬───────────────────────────────┐
  │ 经典 Histogram           │ Native Histogram              │
  ├──────────────────────────┼───────────────────────────────┤
  │ 需预先定义 bucket 边界   │ bucket 布局自动生成           │
  │ le 标签 × 每桶一条序列   │ 单条序列内含桶结构            │
  │ 自定义布局分辨率常不足   │ 高分辨率                      │
  │ 不同布局难合并           │ 自动布局 → 易合并             │
  └──────────────────────────┴───────────────────────────────┘
```

> 💡 **译注**：原生直方图对比表里那行「不同布局难合并」值得展开——经典直方图每条指标带一整套 `le` bucket 序列，两个 bucket 边界不同的实例聚合时只能丢掉精度取交集，而 native histogram 的桶布局是算法自动生成的（指数分桶），只要缩放因子对齐就能无损合并，这正是它在大规模聚合场景下省的真正成本：不只是序列数少，更是聚合时不再损失分辨率。另外文中说 Native Histograms 目前在 Grafana Cloud 是「私有预览（private preview）」，这属于介绍阶段而非 GA 状态，生产依赖前要确认可用性。

---

## 总结

**关键结论**

- setup-k6-action：用这个 action 在你的 CI/CD 工作流中安装特定版本的 k6。它在运行多个测试项目时提供灵活性，并有助于加速测试任务的执行
- 默认情况下，你的 stack 角色（Admin、Editor 或 Viewer）会被用作 Grafana Cloud k6 的 RBAC 角色
- 本月，我们分享几项 Grafana Cloud k6 的更新——这是由 Grafana k6 驱动的全托管性能测试平台——涉及测试结果可视化、自动化与安全

**行文脉络**

- 数据可视化的新选项
- Grafana Cloud k6 的增强
- 告警历史的集中视图
- Kubernetes Monitoring 中的能耗数据
- 支持原生直方图（native histograms）
- Grafana Cloud 集成更新
- 新的 Enterprise 数据源插件

*（本段由正文结构与核心要点自动整理。）*

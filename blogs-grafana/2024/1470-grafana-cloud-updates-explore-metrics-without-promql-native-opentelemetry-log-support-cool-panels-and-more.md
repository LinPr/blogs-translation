# Grafana Cloud 更新：不写 PromQL 探索指标、原生 OpenTelemetry 日志支持、更酷的面板等

> 原文标题：Grafana Cloud updates: explore metrics without PromQL, native OpenTelemetry log support, cool panels, and more
> 原文链接：https://grafana.com/blog/grafana-cloud-updates-explore-metrics-without-promql-native-opentelemetry-log-support-cool-panels-and-more/
> 发布日期：2024-04-17

---


## 核心要点

- PgBouncer。获得 4 个告警与 3 个预置仪表盘，用于监控这个 PostgreSQL 数据库的轻量级连接池的指标与日志
- 举例来说，一个包含大约 200 个面板的复杂 SLO 仪表盘，从耗时超过 7 分钟缩短到了仅 11 秒
- 自从我们在 Grafana 9.x 里引入 Canvas panel 以来，它的人气与功能都在增长
- %3Aquality(90)%2F&w=3840&q=75)
- 想了解更多，请参考 Grafana Cloud k6 文档里的导出测试结果

## 导读

我们持续在 Grafana Cloud 里发布有用的更新与有趣的特性 —— 这是我们完全托管的可观测性平台，由开源 Grafana LGTM Stack 驱动（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 存日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 做可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 存链路、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 存指标）。（全文分 6 个小节展开。）

---

这个月也不例外。在我们的年度社区大会 GrafanaCON（今年在阿姆斯特丹线下举办）上，[我们发布了一系列新功能](https://grafana.com/blog/2024/04/09/grafanacon-2024-a-guide-to-all-the-announcements-from-grafana-labs/?pg=grafana-cloud-updates-explore-metrics-without-promql-native-opentelemetry-log-support-cool-panels-and-more&plcmt=in-text)：不写一条查询就能深入指标（你没看错）、给广受欢迎的 Canvas 面板加了有趣的扩展、原生支持 OpenTelemetry 日志，以及更多。

如果你错过了，这里汇总了本月 Grafana Cloud 最新最强的升级。你也可以在我们的 [What's New in Grafana Cloud 文档](https://grafana.com/docs/grafana-cloud/whats-new/?pg=blog&plcmt=body-txt)里读到我们为 Grafana Cloud 添加的所有功能。

而如果你还不是 Grafana Cloud 用户……那还在等什么呢？你可以用我们慷慨的 Cloud Free 套餐免费试用这里任何一项功能。[今天就注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个账号吧！

## Grafana 仪表盘与可视化新功能

### 不写查询也能探索 Prometheus 指标

如果能在 Prometheus 里查询与排查问题，而*不用*写 PromQL，会怎样？来认识 Explore Metrics —— 一个全新的无查询体验，让你在 Grafana 内探索并钻取 Prometheus 指标。

有了 Explore Metrics，你可以找到或选择一个指标名，然后立刻看到合适的可视化 —— 无论你的指标是 gauge、counter 还是 histogram。你可以按指标的每个 label 拆解查看，从而轻松发现按 namespace、cluster 或任何其他属性维度的异常。这是缩小延迟、错误或其他问题来源的高效方式 —— 而且全程都是点点鼠标。

想了解更多，请阅读我们的 [Explore Metrics 文档](https://grafana.com/docs/grafana/latest/explore/explore-metrics/?pg=blog&plcmt=body-txt)。

### 给表格行上色

在 Grafana 里，你现在可以用表格可视化里的 **Colored background** 单元类型，为整行表格添加颜色。当你把表格里的字段配置为使用这个单元类型时，就会出现一个把单元格颜色应用到整行的选项。

这个功能适用于很多场景，包括把状态字段映射成颜色（例如 `info`、`debug`、`warning`），以及让行按阈值自动上色。这是我们让表格格式设置更顺畅的方式之一，让你能用表格可视化快速扫读数据。

想了解更多，请参考[表格可视化文档](https://grafana.com/docs/grafana/v11.0/panels-visualizations/visualizations/table/?pg=blog&plcmt=body-txt#color-background-gradient-or-solid)。

### Canvas 可视化的改进

自从我们在 Grafana 9.x 里引入 Canvas panel 以来，它的人气与功能都在增长。除了引入[平移与缩放](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-3/?pg=grafana-cloud-updates-explore-metrics-without-promql-native-opentelemetry-log-support-cool-panels-and-more&plcmt=in-text#canvas-visualization-supports-pan-and-zoom)与[添加交互式按钮](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-2/?pg=blog&plcmt=body-txt#create-interactive-buttons-in-canvas-visualizations)的能力之外，我们很高兴为 Canvas panel 引入以下增强。

**流程图能力：** 这些改进在社区里呼声很高，包括新增：

- 常用元素：cloud、parallelogram（平行四边形）与 triangle（三角形）
- 中点控制，让连接线不必再是直线
- 更多连接线样式，包括虚线，以及圆角半径与方向控制
- 连接线的水平与垂直吸附
- 元素的圆角样式
- 在 canvas 内旋转元素的能力

**通用数据链接支持：** 我们更新了数据链接，现在你可以把它们加到 Canvas panel 里几乎所有与数据绑定的元素或元素属性上。以前，你只能给文本元素或使用 `TextConfig` 对象的元素添加数据链接。这次更新移除了这个限制。

**无限平移：** 有了这个新的编辑器选项，你现在可以查看并浏览非常大的 canvas。这个选项在 **Pan and zoom** 开关打开时显示。想试用的话，请联系 Grafana Support 在 Grafana Cloud 里启用平移与缩放功能。

想了解这些功能的更多内容，请查看我们的 [Canvas panel 文档](https://grafana.com/docs/grafana-cloud/visualizations/panels-visualizations/visualizations/canvas/?pg=blog&plcmt=body-txt)。

### 由 Scenes 驱动的仪表盘

去年，Grafana 创始人 Torkel Ödegaard [宣布了 Scenes](https://grafana.com/blog/2023/08/03/new-in-grafana-10-grafana-scenes-for-building-dynamic-dashboarding-experiences/?pg=grafana-cloud-updates-explore-metrics-without-promql-native-opentelemetry-log-support-cool-panels-and-more&plcmt=in-text) —— 我们用于 Grafana 仪表盘的新前端框架。现在，构成一个仪表盘的一切 —— 面板、变量、行、时间范围、转换（transformation）与区块（section）—— 都是开发者可以纳入自己应用的组件。

自那以后，我们一直在做仪表盘架构的大幅更新。我们很自豪地宣布它已迁移到 Scenes 库。这次迁移给我们带来了更稳定、更动态、更灵活的 Scenes 驱动仪表盘。

想要证据？以下是我们在 Grafana 中引入的两项改进：

- **编辑模式（Edit mode）：** 在仪表盘编辑过程中，有时很难高效地在所有视觉选项间穿梭。通过引入 Edit mode，我们希望提供一种更轻松的方式去发现仪表盘编辑体验并与之交互。
- **模板变量与时间选择器的固定定位：** 我们把时间选择器移进了仪表盘画布，现在它和模板变量一起，会在你滚动仪表盘时固定在顶部。这在历史上是一个[呼声极高](https://github.com/grafana/grafana/issues/11166)的功能，我们很高兴终于为社区推出了。

## 大规模管理 Grafana 的改进

### 用子文件夹整理 Grafana 仪表盘

仪表盘放在文件夹里，现在……文件夹也可以放在文件夹里了！听起来改动不大，但子文件夹（subfolders）功能影响很大。

有些人想要子文件夹来防止仪表盘无序蔓延，建立嵌套的文件夹层级有助于做到这点。

另一些人会用子文件夹来构建嵌套的权限层级，让不同团队在自己组织层级对应的层次上拥有访问权。

所有人都会从子文件夹为 Grafana 带来的组织性与秩序中受益，尤其是在组织扩大其仪表盘使用规模时。

### Azure Monitor 数据源中基于用户的认证

有了这个新的实验性功能，现在可以限制用户访问 [Azure Monitor 数据源](https://grafana.com/docs/grafana/latest/datasources/azure-monitor/?pg=blog&plcmt=body-txt)中的特定数据。

如果你使用 Azure Monitor，你可以把用户的凭证随查询一起转发，这样每个使用 Grafana 的人只能访问他们在 Azure 控制台里能看到的那部分 Azure Monitor 遥测数据。

想了解更多，请阅读我们的 [Azure Monitor 文档](https://grafana.com/docs/grafana/next/datasources/azure-monitor/?pg=blog&plcmt=body-txt#configure-current-user-authentication)。

Azure Monitor 数据源 UI 截图

### PDF 导出改进

等待结束了 —— 至少对你的 PDF 报告而言。我们一直在对 Grafana 仪表盘转 PDF 的功能做大版本更新，让它对更大、更复杂的仪表盘也能更快工作。

结果是：PDF 生成时间不再与仪表盘里的面板数量成正比。举例来说，一个包含大约 200 个面板的复杂 SLO 仪表盘，从耗时超过 7 分钟缩短到了仅 11 秒。

这次更新还修复了所有与「面板或行按变量重复」相关的报告渲染问题，例如渲染折叠行（collapsed row）里的重复面板。

想试用这次更新，请联系 Grafana Support 在 Grafana Cloud 里启用该功能。

## Cloud Logs 最新进展

### 基于团队标签的访问控制（Team LBAC）

Team LBAC（基于标签的访问控制）是我们朝着改进并简化 Grafana 中基于团队成员关系的数据源访问管理迈出的第一步。

%3Aquality(90)%2F&w=3840&q=75)

Team LBAC 在 Cloud Logs 中可用，它根据 Grafana 里为每个团队设置的规则控制日志访问。于是现在，多个团队可以看同一个数据源，但各自透过本团队 label 权限的过滤器来看。

这个强大的功能让 Grafana 管理员可以把每个实例的日志数据源总数从数百个减少到仅一个。Team LBAC 还让多个团队能共用同一个仪表盘，因为每个团队都会被应用适配其用例的访问控制规则。

想了解这些功能与最佳实践，请前往我们的 [Team LBAC 文档](https://grafana.com/docs/grafana/latest/administration/data-source-management/teamlbac/?pg=blog&plcmt=body-txt)。

### 原生 OpenTelemetry 日志支持

虽然此前已经可以把 OTel 日志摄入 Cloud Logs，但查询体验并不理想。为了给选择 OpenTelemetry 的用户提供原生的 OTel 日志体验，我们为 Grafana Cloud Logs 添加了原生 OpenTelemetry 摄取支持。

通过底层利用[结构化元数据（structured metadata）](https://grafana.com/docs/grafana-cloud/whats-new/?pg=blog&plcmt=body-txt#structured-metadata-for-cloud-logs)，Cloud Logs 现在为通过我们的 Cloud OTLP 端点发送的日志提供了更简洁的语法与更好的查询性能。

## 内置生成式 AI 支持

在 Grafana Cloud 里上手生成式 AI 功能变得更容易了。

你不必再配置自己的 API key —— 现在你会在 Grafana Cloud 控制台里看到已经就绪的 LLM plugin。要为你的实例开启生成式 AI 功能，只需选择 **Use OpenAI provided by Grafana**，接受条款，然后点击 **Save & test**。

然后试试我们的某项 AI 驱动功能：

- [解释火焰图](https://grafana.com/docs/grafana-cloud/monitor-applications/profiles/flamegraphs/?pg=blog&plcmt=body-txt)并就如何解决问题给出建议
- 为仪表盘与仪表盘面板[建议标题与描述](https://grafana.com/blog/2024/04/09/grafana-11-release-all-the-new-features/?pg=grafana-cloud-updates-explore-metrics-without-promql-native-opentelemetry-log-support-cool-panels-and-more&plcmt=in-text#faster-ai-powered-titles-and-descriptions)
- 在 [Sift](https://grafana.com/blog/2024/02/21/ai-powered-diagnostics-for-incident-response-new-sift-features-in-grafana-irm/?pg=grafana-cloud-updates-explore-metrics-without-promql-native-opentelemetry-log-support-cool-panels-and-more&plcmt=in-text)（我们用于事件响应的 AI 驱动诊断功能）里解释错误日志行
- 在处理事件时[自动总结事件](https://grafana.com/blog/2023/08/28/generative-ai-at-grafana-labs-whats-new-whats-next-and-our-vision-for-the-open-source-community/?pg=grafana-cloud-updates-explore-metrics-without-promql-native-opentelemetry-log-support-cool-panels-and-more&plcmt=in-text#streamline-incident-response-with-grafana-incident-auto-summary)

想了解更多，[查看我们的 LLM plugin 文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/configure/llm-plugin/?pg=blog&plcmt=body-txt)。

## 把性能测试结果作为 Grafana 仪表盘分享

在 Grafana Cloud k6 里跑完一次性能测试后，下一步往往是把发现分享给团队。有时你想过滤掉一些信息、只聚焦特定的指标分享给团队成员；另一些时候，你想生成一份易读的 PDF，分享给外部利益相关方。

%3Aquality(90)%2F&w=3840&q=75)

Grafana Cloud k6 新增的 export summary 功能，让你能把测试结果导出成一个清晰、全面的 Grafana 仪表盘，其中包含带关键指标的面板与图表，例如最大吞吐量、HTTP 失败数、平均响应时间等。然后你可以轻松地把仪表盘分享给其他团队成员、编辑它，或把它导出为 PDF。

想了解更多，请参考 Grafana Cloud k6 文档里的[导出测试结果](https://grafana.com/docs/grafana-cloud/k6/analyze-results/export-results/?pg=blog&plcmt=body-txt#export-as-summary)。

## 新增与改进的 Grafana Cloud 方案

- [PgBouncer](https://grafana.com/solutions/pgbouncer/monitor/?pg=blog&plcmt=body-txt)。获得 4 个告警与 3 个预置仪表盘，用于监控这个 PostgreSQL 数据库的轻量级连接池的指标与日志。
- [OpenStack](https://grafana.com/solutions/openstack/monitor/?pg=blog&plcmt=body-txt)。用 Grafana Cloud 监控你的开源云基础设施。这个集成包含 9 个告警与 5 个预置仪表盘，用于监控并可视化 OpenStack 的指标与日志，其中包含专为计算、网络与存储设计的仪表盘。
- [InfluxDB](https://grafana.com/solutions/influxdb/monitor/?pg=blog&plcmt=body-txt)。监控并可视化这个开源时序数据库系统的指标与日志 —— 它常用于 DevOps 与基础设施监控、IoT 应用、实时分析等场景。这个集成包含 6 个告警与 3 个预置仪表盘，用于监控你的集群。
- [SQL Server。](https://grafana.com/solutions/microsoft-sql-server/monitor/?pg=blog&plcmt=body-txt)我们扩展了 Microsoft SQL Server 集成的凭证认证方式。除了既有的 SQL server 凭证支持之外，我们现在也支持 [Windows 凭证认证](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-mssql/?pg=blog&plcmt=body-txt#post-install-configuration-for-the-microsoft-sql-server-integration)。

查看 [Grafana Cloud 方案的完整列表](https://grafana.com/solutions/?pg=blog&plcmt=body-txt)，其中包含 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)、[Linux](https://grafana.com/solutions/linux-node/monitor/?pg=blog&plcmt=body-txt)、[MongoDB](https://grafana.com/solutions/mongodb/monitor/?pg=blog&plcmt=body-txt) 等等。

> ## Grafana 中 AngularJS 的弃用：如何做好准备
>
> Grafana 对 AngularJS 的支持在 Grafana 9 里被弃用，并将在 5 月发布的 Grafana 11 里默认关闭。这件事发生时，任何依赖 AngularJS 的插件都不会加载，基于 Angular 的仪表盘面板也不会显示数据。
>
> 为了帮助完成这次过渡，Grafana 现在会在任何依赖 AngularJS 插件的仪表盘里显示警告横幅。面板插件或其底层数据源插件存在 AngularJS 依赖的面板里，也会出现警告图标。
>
> 这补全了管理菜单下 Plugins 页面上已有的警告。
>
> 我们还开发了一个开源工具 [detect-angular-dashboards](https://github.com/grafana/detect-angular-dashboards)。它可以针对任何 Grafana 实例运行，生成一份报告，列出所有存在 AngularJS 插件依赖的仪表盘，以及正在使用哪些插件。该工具还能检测带 AngularJS 依赖的[私有插件](https://grafana.com/legal/plugins/?pg=blog&plcmt=body-txt)；不过这个特定功能只在 Grafana 10.1 或更高版本上有效。
>
> 为避免 Grafana 仪表盘出现任何中断，我们建议你迁移到基于 React 的[可视化](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/?pg=blog&plcmt=body-txt)与[数据源](https://grafana.com/docs/grafana/latest/datasources/?pg=blog&plcmt=body-txt) —— 即 Grafana 自带的或来自 [Grafana 插件目录](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)的那些。
>
> 想了解更多，请参考 [Angular 支持弃用](https://grafana.com/docs/grafana/latest/developers/angular_deprecation/?pg=blog&plcmt=body-txt)文档（其中包含[推荐的替代插件](https://grafana.com/docs/grafana/latest/developers/angular_deprecation/angular-plugins/?pg=blog&plcmt=body-txt)）、阅读[我们博客上的迁移指南](https://grafana.com/blog/2024/03/11/removal-of-angularjs-support-in-grafana-what-you-need-to-know/?pg=grafana-cloud-updates-explore-metrics-without-promql-native-opentelemetry-log-support-cool-panels-and-more&plcmt=in-text)，并看看我们[关于弃用警告如何工作的视频演示](https://www.youtube.com/watch?v=XlEVs6g8dC8)。

下图把本月更新的几块内容按「能做什么」归到一起：

```
  ┌──────────────────── Grafana Cloud 2024-04 更新 ────────────────────┐
  │                                                                   │
  │  【看数据更省力】                                                   │
  │    Explore Metrics   选指标 → 自动出合适图形 → 按 label 拆解         │
  │                      （gauge / counter / histogram 自动适配）        │
  │    表格行上色        Colored background 单元类型 → 整行着色          │
  │    Canvas 扩展       流程图元素 / 中点控制 / 连线样式 / 无限平移       │
  │    Scenes 仪表盘     Edit mode + 变量与时间选择器固定顶部             │
  │                                                                   │
  │  【管得更开】                                                       │
  │    子文件夹          文件夹嵌套 → 嵌套权限层                          │
  │    Azure Monitor     转发用户凭证（实验性）                          │
  │    PDF 导出          耗时不再随面板数增长 7min → 11s（约 200 面板）    │
  │    Team LBAC         按团队 label 规则控制日志 → 数据源数百个变一个    │
  │                                                                   │
  │  【以 OTel 为一等公民】                                              │
  │    原生 OTel 日志     底层走 structured metadata                     │
  │                      → 语法更简洁、查询更快（Cloud OTLP 端点）        │
  │                                                                   │
  │  【AI 与 k6】                                                       │
  │    内置 LLM plugin    选 "Use OpenAI provided by Grafana" 即可        │
  │    k6 export summary  测试结果 → 可直接分享的 Grafana 仪表盘/PDF      │
  │                                                                   │
  │  【必须注意】                                                       │
  │    AngularJS           Grafana 11（5 月）默认关闭                    │
  │                        → 依赖它的插件与面板将不再工作                 │
  └───────────────────────────────────────────────────────────────────┘
```

两块最需要注意的信号是：**日志侧的 OTel 原生化**（摄取路径变了）和 **AngularJS 的最后期限**（插件会直接不加载）。

> 💡 **译注**：几个要点。第一，**Explore Metrics 与 Explore Logs 是一家人**：两者都是「无查询探索」体验，一个面向 Prometheus 指标、一个面向 Loki 日志，后来在 Grafana 里被统一归到 Drilldown 系列应用下（相关应用在 2025 年 2 月由 Explore apps 更名为 Drilldown apps）。第二，**Team LBAC 为什么能「把数百个数据源减成一个」**：传统做法是每个团队一个数据源、各自配 label 过滤，维护成本随团队数线性增长；LBAC 把「谁能看哪些 label」变成 Grafana 侧的规则，数据源只剩一个逻辑入口，权限收敛到团队配置上。第三，**Team LBAC 与 Loki 多租户不是一回事**：LBAC 是 Grafana 层面在**查询时**注入 label selector 做过滤，租户（`X-Scope-OrgID`）是存储层面在**写入与读取路径**上的硬隔离 —— 前者灵活但依赖 Grafana 侧配置正确，后者是更硬的边界。第四，**原生 OTel 日志的性能从哪来**：以前走 Loki Exporter 是把 OTel 日志序列化成 JSON 塞进日志行，查询时再反序列化；现在把属性放进 structured metadata（存储在块索引之外的独立列），查询时不必解 JSON，所以「语法更简洁 + 性能更好」是同一次架构调整的两面。第五，**PDF 那个 7 分钟 → 11 秒不是纯优化**：旧实现是按面板数量串行渲染，新实现把渲染与面板编排解耦并并行化，所以复杂度不再与面板数成正比 —— 这也是它顺带修好「按变量重复的面板」渲染问题的原因。第六，**Azure Monitor 的基于用户认证还是实验性功能**，且需要转发用户凭证，安全评审时要一并考虑凭证在 Grafana 侧的传递路径。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- PgBouncer。获得 4 个告警与 3 个预置仪表盘，用于监控这个 PostgreSQL 数据库的轻量级连接池的指标与日志
- 举例来说，一个包含大约 200 个面板的复杂 SLO 仪表盘，从耗时超过 7 分钟缩短到了仅 11 秒
- 自从我们在 Grafana 9.x 里引入 Canvas panel 以来，它的人气与功能都在增长

**行文脉络**

- Grafana 仪表盘与可视化新功能
- 大规模管理 Grafana 的改进
- Cloud Logs 最新进展
- 内置生成式 AI 支持
- 把性能测试结果作为 Grafana 仪表盘分享
- 新增与改进的 Grafana Cloud 方案

*（本段由正文结构与核心要点自动整理。）*

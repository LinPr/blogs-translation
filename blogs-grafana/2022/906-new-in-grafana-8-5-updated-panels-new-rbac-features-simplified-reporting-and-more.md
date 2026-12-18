# Grafana 8.5 新特性：面板更新、新的 RBAC 能力、简化的报表配置等

> 原文标题：New in Grafana 8.5: updated panels, new RBAC features, simplified reporting, and more!
> 原文链接：https://grafana.com/blog/new-in-grafana-8-5-updated-panels-new-rbac-features-simplified-reporting-and-more/
> 发布日期：2022-04-22

---

## 核心要点

- Grafana 8.5 已正式发布，重点是可用性、数据可视化和安全三个方向。
- News 面板新增 Atom feed 支持；Bar gauge 面板支持滚动，可以显示大数据集同时保住标签可读性。
- 新增两项转换：转换步骤里可以替换模板变量（含 `$_interval`、`$_interval_ms`），以及把数据按矩阵格式排布的 Grouping to matrix。
- Explore 页面新增 **Add to Dashboard** 按钮，一次点击就能把查询变成新看板里的 panel（beta）。
- 告警侧引入分组：Grafana 托管的告警规则可以按 group 组织、整组共用一个求值间隔，行为向 Prometheus Alert Generator 规范靠拢。
- Grafana Enterprise 的 RBAC 扩展到告警规则/通知策略/联系点，以及看板、文件夹和注释（均为 beta），细粒度权限计划在 9.0 正式 GA。

## 导读

这是 Grafana 8.5 的发布说明。它没有讲架构，而是把这一版的改动按"看板、导航、追踪、告警、分析"五块摊开，每一项都对应一个具体的日常操作痛点：从 Explore 里反复复制查询、告警规则没有分组、provisioning 出来的告警被人在 UI 里误改、报表表单太长。如果你是 Grafana 管理员，最值得关注的是 RBAC 的扩张范围与 beta 状态；如果你是日常用户，Add to Dashboard 和 bar gauge 滚动是最快能感受到的两个改进。

---

Grafana 8.5 来了！

[下载 Grafana 8.5](https://grafana.com/grafana/download?pg=blog&plcmt=body-txt)

我们做了一批改进，集中在 Grafana 的易用性、数据可视化和安全性上。完整的新功能与特性列表，请查阅[Grafana 8.5 新特性](https://grafana.com/docs/grafana/next/whatsnew/whats-new-in-v8-5/?pg=blog&plcmt=body-txt)文档。

用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 你几分钟就能上手 Grafana。我们提供免费与付费的 Grafana Cloud 套餐，适配各种使用场景——[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。

下面快速过一遍 Grafana 8.5 里最值得看的几项。

## 看板方面的新功能

### 面板更新

**News 面板支持 Atom feed**

除了 RSS feed，News 面板现在还支持 Atom feed，让你能在 Grafana 里展示更广范围的数据与信息。

**Bar gauge 面板支持滚动**

[Grafana 的 bar gauge 面板](https://grafana.com/docs/grafana/latest/visualizations/bar-gauge-panel/?pg=blog&plcmt=body-txt)现在支持滚动，从而能在显示大数据集的同时保持标签可读。你可以为条形设置最小宽度或高度（取决于图表方向），让内容在容器内溢出并变为可滚动。

### 新增转换

**模板变量替换**

我们让转换（transformation）支持了模板变量替换。这样当用户在转换里做计算并使用 `$_interval` 与 `$_interval_ms` 时，看板会更具交互性。

**Grouping to matrix**

新增了一项转换，借助 Grafana 的 table 插件帮你把数据整理成矩阵格式。

### 从 Explore 到看板的便捷查询工作流（beta）

过去，你先在 Explore 里写好查询，再挑出需要的加到看板里，把查询搬进看板的过程相当痛苦。Grafana 8.5 里，这件事只需点一下按钮。

Explore 页面新增了 **Add to Dashboard** 按钮。现在你可以选择新建或已有的看板，查询会自动作为新 panel 加进去。

## 导航方面的新功能

### 扩展导航菜单（beta）

过去几年我们为 Grafana 加了很多功能，导航菜单也在演进以适应它们。新的扩展导航菜单让你更容易找到特定页面，从而更好地利用 Grafana 提供的一切。打开 **newNavigation** 功能开关即可试用。

*我们很希望听到你的反馈！你可以报名和 Grafana 团队通话：如果你在美国、英国、加拿大、澳大利亚、法国、德国或南非，请[在此报名](https://www.userinterviews.com/projects/Hz3DyNNwWA/apply)。世界其他地区请[在此报名](https://www.userinterviews.com/projects/XG4E8W5dQg/apply)。*

## 新的追踪功能

### 面向 Splunk 的 Trace to Logs

借助 Trace to Logs，你可以从追踪数据源一键链接到 Splunk 日志，查看某个 trace 或 span 的相关日志。在你的追踪数据源里，通过选择 Splunk 数据源以及相关查询选项（例如要包含在查询中的标签）来配置 Trace to Logs。

关于 Splunk 插件（Grafana Cloud 账户客户或持有 Grafana Enterprise 许可证的客户可用）的更多信息，请看 [Splunk 插件页面](https://grafana.com/grafana/plugins/grafana-splunk-datasource?pg=blog&plcmt=body-txt)或[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=Splunk&pg=blog&plcmt=body-txt)。

## 告警方面的新功能

### Grafana 托管告警规则的分组名

在没有命名空间内分组的情况下，一旦 Grafana 托管的告警规则超过少量，用起来就很棘手。它们也一直与 [Prometheus Alert Generator 合规规范](https://github.com/prometheus/compliance/blob/main/alert_generator/specification.md)不一致，这让同时管理 Grafana 托管告警和 Prometheus 托管告警的体验很混乱。在 Grafana 8.5 里，你仍然可以在 List 标签页看到扁平化的 Grafana 托管告警，也可以使用新的 **Grouped** 标签页按分组来操作：

选择有用的分组名，并在分组之间移动告警规则。

同一分组内的规则会一起求值，因此你也可以为整个分组设置间隔。

> 💡 **译注**：为什么"分组"值得单独做一版？因为 Prometheus 的告警天生以 `rule group` 为单位求值——同组共享一个 `evaluation_interval`，这也是 `ALERTS` 指标之外还能用 `ALERTS_FOR_STATE` 推断持续时长的前提。Grafana 托管的告警早期是"一条规则一个求值任务"，既无法表达"这一批规则必须在同一个时钟上判定"，也让跨平台的告警在迁移时语义对不上。补上 group 之后，Grafana 侧的求值模型才和 Prometheus 对齐，这也解释了为什么这一版要顺手引用 Alert Generator 合规规范。

### 告警的 RBAC（beta）

我们很多用户用 as-code 流水线来配置告警。Grafana 是查看告警、响应告警的便利场所，但如果用户误在 UI 里修改了由 provisioning 生成的告警，就可能导致不一致，甚至让重要告警不再触发。

在 Grafana 8.5 里，我们在 [Grafana Enterprise](https://grafana.com/docs/grafana/latest/enterprise/?pg=blog&plcmt=body-txt) 中为告警规则、通知策略和联系点实现了[细粒度访问控制](https://grafana.com/docs/grafana/latest/enterprise/access-control/?pg=blog&plcmt=body-txt)。现在 Grafana Enterprise 管理员可以按用户、团队或角色，精细设定对告警规则、静默（silence）和通知的读写权限。

### 看板、文件夹与注释的 RBAC（beta）

每个管理员对于"哪些用户能在 Grafana 里做什么"都有不同想法。为了帮用户针对自己的团队或组织定制 Grafana，基于角色的访问控制（RBAC）正在推广到每一项服务，让你能把权限调到恰好合适。

在 Grafana 8.5 里，Grafana Enterprise 管理员可以决定哪些用户和/或团队能创建、读取、更新、删除和分享看板、文件夹和注释。细粒度访问控制目前处于 beta，但正式可用（GA）已经近在眼前——计划在 [Grafana 9.0 发布](https://grafana.com/go/grafanaconline/2022/keynote-whats-new-in-grafana-9/?pg=blog&plcmt=body-txt)时落地，我们会在 [GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt)上发布该版本。

## 分析方面的新功能

### 更好的软件更新通知

现在你可以通过一个新的配置项，分别检查 Grafana 版本更新和 Grafana 插件版本更新，该选项可以[单独启用插件版本更新检查](https://grafana.com/docs/grafana/latest/administration/configuration/?pg=new-in-grafana-8-5-updated-panels-new-rbac-features-simplified-reporting-and-more&plcmt=in-text#check_for_plugin_updates)。[原先的更新检查配置](https://grafana.com/docs/grafana/latest/administration/configuration/?pg=new-in-grafana-8-5-updated-panels-new-rbac-features-simplified-reporting-and-more&plcmt=in-text#check_for_updates)现在只控制 Grafana 版本更新检查。

启用后，更新配置会每 10 分钟执行一次检查，并在有新版本时通过 UI 通知。这些检查不会触发任何 Grafana 软件的自动更新，也不会发送任何敏感信息。

### 简化的报表 UI

报表（report）是把 Grafana 看板通过邮件分享给不常登录 Grafana 的用户的好办法。但随着选择模板变量、附加 CSV、格式化邮件等选项的加入，报表功能变强了，配置也变复杂了。在 Grafana 8.5 里，我们重做了 Grafana Enterprise 的报表创建 UI，让你更快、更容易地创建报表。现在你可以按分步流程来配置报表，而不是面对一张又大又笨重的表单。

此外，Grafana 现在每次发送报表都会输出一条日志，方便你确认状态或了解发送错误。更多信息见 [Grafana Enterprise 报表文档](https://grafana.com/docs/grafana/latest/enterprise/reporting/?pg=blog&plcmt=body-txt)。

## 进一步了解 Grafana 8.5

更多新功能的快速概览，请看 [Grafana 8.5 新特性页面](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v8-5/?pg=blog&plcmt=body-txt)。完整的新功能、变更与缺陷修复列表，请查阅 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)与 [Grafana 8.5 发布说明](https://grafana.com/docs/grafana/latest/release-notes/release-notes-8-5-0/?pg=blog&plcmt=body-txt)。

欢迎到我们的[社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)讨论任何新特性、新工作流，或者如何把这些改动融入你的看板、查询与可视化。

## 升级到 Grafana 8.5

[下载](https://grafana.com/grafana/download?pg=blog&plcmt=body-txt)或在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 上试用 Grafana 8.5。

关于升级 Grafana 安装的更多信息，请参阅我们的[升级文档](https://grafana.com/docs/grafana/latest/installation/upgrading/?pg=blog&plcmt=body-txt)。

## 感谢 Grafana 社区！

一如既往，感谢所有通过提交 PR、缺陷报告和反馈做出贡献的 Grafana 用户！

我们也希望在 GrafanaCONline 2022 见到大家，这是我们年度最大的 Grafana 社区活动。6 月 13 日到 17 日，来自世界各地 40 多位演讲者将带来他们如何使用 Grafana 的分享，以及他们的洞察、最佳实践，当然还有看板。查看完整的 [GrafanaCONline 2022 议程](https://grafana.com/blog/2022/04/20/grafanaconline-2022-first-look-at-this-years-lineup/?pg=blog&plcmt=body-txt)并[今天就免费注册](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt)！

---

## 总结

- **8.5 是一条"补细节"的版本线。** 没有新的大模块，改的都是每天要点几十次的地方：Explore 到看板的搬运、bar gauge 的标签可读性、报表表单的分步化。
- **告警分组的价值在语义对齐。** 同组共用一个求值间隔，才谈得上"整批规则在同一时钟上判定"，也才对得上 Prometheus 的 rule group 模型。
- **RBAC 是 Enterprise 功能，且仍是 beta。** 覆盖告警规则、通知策略、联系点、看板、文件夹与注释；计划在 Grafana 9.0 转 GA，别在 8.5 上按 GA 语义做权限设计。
- **更新检查只做通知，不做自动升级。** 每 10 分钟检查一次版本与插件更新，通过 UI 提示，不发送敏感信息，也不会自动升级——可以放心打开。
- **报表可观测性也被补上了。** 每次发送报表都会写日志，发送失败不再只能靠人反馈。

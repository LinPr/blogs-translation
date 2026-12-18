# Grafana Alerting：我们如何让告警的创建与管理变得前所未有的简单（12 项改进）

> 原文标题：Grafana Alerting: 12 ways we made creating and managing alerts easier than ever
> 原文链接：https://grafana.com/blog/grafana-alerting-12-ways-we-made-creating-and-managing-alerts-easier-than-ever/
> 发布日期：2023-03-07

---

## 核心要点

- 从 Grafana 9.0 发布至今 12 个月，Grafana Alerting 依据客户与社区论坛反馈做了 12 项易用性改造，多数集中在 9.4。
- 表达式（expressions）流水线被重做：与 **QueryEditor** 解耦，**Preview** 并入流水线并对 Grafana-managed 规则移除，同时引入默认输入参数，免去反复改 reference ID。
- 告警规则支持**复制**、支持导出为 YAML 用于 file provisioning（9.4 新增 **Export** 按钮），补上了「先在 UI 里调、再落成 Terraform」这条路径。
- 规则搜索升级为层级结构：可按 folder / evaluation group / rule 逐层筛选，也能按 labels、state、type、health 等属性过滤。
- 9.3 新增 `/api/alertmanager/grafana/config/api/v1/receivers` 端点，用 **Health** 列直接看到 contact point 的通知失败状态与原因。
- Grafana Cloud 支持从 firing 状态的告警直接声明 incident，把 alert 到 incident 的流程压成一步。

## 导读

告警系统最烦人的地方通常不在「能不能告」，而在「改一条规则要点几次、找一条规则要翻几屏、通知发不出去时怎么查」。这篇是 Grafana Labs 对 Grafana Alerting 过去一年易用性工作的盘点，12 项改进几乎全部围绕这三个摩擦点展开。读完后你能判断升级到 9.4 后哪些操作步骤真的变短了，以及 evaluation interval 为什么挂在 group 上而不是规则上——这是理解整套 alert rule 结构的关键。

---

自 [Grafana 9.0 发布](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=grafana-alerting-12-ways-we-made-creating-and-managing-alerts-easier-than-ever&plcmt=in-text)以来，我们一直在倾听来自[客户](https://grafana.com/blog/2023/02/16/why-clearco-switched-to-grafana-alerting-grafana-oncall-and-grafana-incident/?pg=grafana-alerting-12-ways-we-made-creating-and-managing-alerts-easier-than-ever&plcmt=in-text)和 Grafana 社区论坛关于 [Grafana Alerting](https://grafana.com/products/alerting/?pg=blog&plcmt=body-txt) 的反馈。我们听到了许多建议、意见和抱怨，并在 Grafana Alerting [去年正式 GA](https://grafana.com/blog/2022/06/14/grafana-alerting-explore-our-latest-updates-in-grafana-9/?pg=grafana-alerting-12-ways-we-made-creating-and-managing-alerts-easier-than-ever&plcmt=in-text) 之后做了大量改进。

在 Grafana Labs，我们始终致力于改进产品、为用户提供尽可能好的体验。过去 12 个月里，我们做了大量工作让在 Grafana 中创建和管理告警变得更容易——从增强既有功能到引入新功能，努力让告警产品比以往更易用、更高效、更有效。

在这篇博客里，我们想花点时间回顾已取得的进展，并分享一些已实现的有趣更新和新功能。那么闲话少说，来看看我们过去一年做成了什么。

## 1. 全新的 Grafana Alerting 落地页

随着 [Grafana 9.4 发布](https://grafana.com/blog/2023/02/28/grafana-9.4-release/?pg=grafana-alerting-12-ways-we-made-creating-and-managing-alerts-easier-than-ever&plcmt=in-text)，我们做了一个全新的落地页。在这里你可以看到 Grafana Alerting 的介绍，包括工作原理概述、文档链接，以及一段演示如何上手 Grafana Alerting 的短视频。

## 2. 重新设计的表达式流水线

表达式的设计被彻底改造，变得更紧凑、占用更少屏幕空间，体验也更友好。

我们调整了数据流，现在表达式与 **QueryEditor** 分离，**QueryEditor** 只负责管理数据查询。作为其中一部分，**Preview** 被并入表达式流水线，并在 Grafana-managed 规则中被移除。

我们还着力改进了表达式之间的连接方式，包括引入默认输入参数，这样就不再需要反复更新 reference ID。

![一条 Grafana-managed 告警规则的内部分段：QueryEditor 只管取数，表达式层做 reduce/math/threshold，三者共处一个 evaluation group；evaluation interval 属于 group，contact point 负责投递。](/images/posts/grafana/1132-grafana-alerting-12-ways-we-made-creating-and-managing-alerts-easier-than-ever/01-alert-rule-pipeline.svg)

> 💡 **译注**：把查询和表达式拆开，是为了让两者能被独立替换与复用。queries 是「取什么数据」，expressions 是「怎么算、算到什么程度算异常」——同一套查询可以被多条表达式复用，而 reference ID 只是它们之间的连接线。正因为这条流水线是按 group 统一调度的，evaluation interval 才只能挂在 group 上：一个 group 里的所有规则必须一起被评估，否则同一个时间窗口内的数据就对不齐。

## 3. 告警规则搜索改进

找到告警规则变得更容易了。以前搜索只能按规则名称和标签过滤；在最新更新中，搜索语法支持层级结构，可以按 folder、evaluation group、rule 等不同层级施加过滤。此外，还能按属性过滤规则，例如 labels、state、type 和 health。

## 4. 复制已有告警规则

社区论坛和 GitHub 上有很多反馈希望支持复制[已有告警规则](https://grafana.com/blog/2022/08/01/grafana-alerting-video-how-to-create-alerts-in-grafana-9/?pg=grafana-alerting-12-ways-we-made-creating-and-managing-alerts-easier-than-ever&plcmt=in-text)。现在在 Grafana 9.4 中可以了。

要复制一条告警规则，只需点击 **Actions** 下的 **Copy** 按钮。随后你会被带到 Add rule 页面，所有字段都已按刚复制的那条规则填好。要保存副本，点击页面右上角的 **Save** 或 **Save and Exit** 即可。

## 5. 导出告警规则用于 provisioning

许多 Grafana 用户喜欢先在 UI 里创建和测试告警规则，[再把它们加进 Terraform](https://grafana.com/blog/2022/09/20/grafana-alerts-as-code-get-started-with-terraform-and-grafana-alerting/?pg=grafana-alerting-12-ways-we-made-creating-and-managing-alerts-easier-than-ever&plcmt=in-text)。但在 Grafana 9.4 之前，没有简便办法把告警规则导出成与 Alert Provisioning API 兼容的格式。Grafana 9.4 的发布和新的 **Export** 按钮改变了这一点。现在你可以用 Export 功能把所有告警规则下载为 yaml。只需把文件放进 alerting provisioning 目录，就可以开始 provisioning 了。关于 file provisioning 的更多信息见[这里](https://grafana.com/docs/grafana/latest/alerting/set-up/provision-alerting-resources/file-provisioning/?pg=blog&plcmt=body-txt)。

## 6. 更好地解释评估间隔

我们知道很多用户对 evaluation interval 感到困惑，这会导致误解和问题。为解决这一点，我们改进了 UI，明确表达 evaluation interval 关联的是 group 而不是告警规则本身。这应当能帮你更好地理解和管理告警的评估间隔。

我们还改进了 group 弹窗，现在会列出一个 group 内的告警及其各自的 **For** 值，让你在修改评估间隔时获得更多信息。

表格中还提示了告警触发前所需的评估次数。**For** 列对任何取值不合法的告警会显示错误标记。此外还增加了表单校验，防止你用不合法的评估间隔去更新。

## 7. 改进的操作按钮

我们致力于改善用户体验、减少不必要的点击。作为其中的一部分，我们简化了访问告警规则 **View**、**Edit**、**Delete** 按钮的流程。这些按钮现在直接出现在折叠列表中，无需先展开规则。

## 8. 规则表单新增 dashboard 与 panel 选择器

你不再需要记住 dashboard 和 panel 的 ID 才能把它们挂到规则上。现在可以从可视化选择器里直接选取，节省时间、精简流程。

## 9. 在 Grafana Cloud 中从 firing 告警创建 incident

现在你可以直接在 Grafana Cloud 里从一个 firing 状态的告警声明 incident。这个新功能理顺了从告警到 incident 的流程，让你管理告警更容易、更高效。

借助这个功能，你可以立即采取行动、更高效地调查告警，从而缩短响应时间、降低严重事故的影响。我们相信这个新功能会显著提升用户的告警体验，并改善他们[事故响应与管理（IRM）工作流](https://grafana.com/irm/?pg=blog&plcmt=body-txt)的整体效率。

## 10. contact point 的通知错误反馈

我们知道，排查发往 contact point 的通知投递问题可能相当棘手。

为让用户更容易识别和解决问题，我们在 Grafana 9.3 中引入了一个新的 API 端点 `/api/alertmanager/grafana/config/api/v1/receivers`。通过它你可以快速检查哪些 contact point 正在失败，UI 右上角的消息也会提示错误数量。

此外，新的 **Health** 列显示每个 contact point 的状态，把鼠标悬停在错误上会给出失败原因。这些增强简化了排查流程，让你更容易解决与 contact point 相关的问题。

## 11. 复制已有的通知模板

在 Grafana 9.4 中，通知模板也可以复制了。要复制模板，只需点击 Copy 按钮，随后你会被带到所复制模板的编辑页面。

## 12. 改进通知模板化文档

随着 Grafana 9.4 发布，我们依据 GitHub 和 Grafana 社区论坛的反馈，完全重写了[通知模板化文档](https://grafana.com/docs/grafana/latest/alerting/manage-notifications/template-notifications/?pg=blog&plcmt=body-txt)。改进后的文档包含用 Go 模板语言编写模板的教程、如何创建和使用通知模板的多个可运行示例，以及编写模板时可用全部数据的参考。

## Grafana Alerting 在 Grafana 9.5 及之后的计划

希望你喜欢自 Grafana 9.0 以来我们在 Grafana Alerting 易用性上做的诸多改进。但我们不会止步于此，9.5 还规划了更多改进。后续计划可以看我们的 [GitHub 上的易用性 issue](https://github.com/grafana/grafana/issues/63177)。

想了解更多，请访问 [Grafana Alerting 文档](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)或 [Grafana Incident & Response Management 页面](https://grafana.com/irm/?pg=blog&plcmt=body-txt)。

## 总结

- **12 项改进指向三个摩擦点**：改一条规则太慢（复制、导出）、找一条规则太难（层级搜索）、通知发不出去查不动（Health 列 + receivers 端点）。
- **表达式流水线解耦是结构性的变化**，不只是视觉重排：QueryEditor 只取数、表达式只计算、Preview 并入流水线，默认输入参数消除了手工维护 reference ID 的负担。
- **evaluation interval 属于 group**，这一点在 9.4 的 UI 和 group 弹窗里被反复强调；理解它，才能解释「为什么改了间隔，同组其他规则也变了」。
- **file provisioning 的闭环补齐了**：UI 里调试 → Export 成 YAML → 进 Git/Terraform，不用再手写与 Provisioning API 兼容的格式。
- 适用边界：第 9 项只在 Grafana Cloud 提供，第 1、2、4、5、11、12 项主要落在 9.4，第 10 项的端点是 9.3 引入的。

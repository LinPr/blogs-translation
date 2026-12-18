# Grafana 全新的 ServiceNow 插件来了

> 原文标题：Introducing the new ServiceNow plugin for Grafana
> 原文链接：https://grafana.com/blog/introducing-the-new-servicenow-plugin-for-grafana/
> 发布日期：2020-02-04

---

## 核心要点

- 新的 ServiceNow 数据源插件让 Grafana 能把 ServiceNow 里已有的工单数据，与任意其他指标数据源画在同一块面板上。
- 插件当前支持 ServiceNow 的 **Incident Management** 与 **Change Management** 两个模块。
- 目标是替代「面对无穷无尽的 incident 列表」的现状，改成看聚合的、顶层的 IT 服务管理健康度 dashboard。
- 使用前提是有 **Grafana Cloud** 账号或 **Grafana Enterprise** 许可——它不是开源版 Grafana 可直接安装的插件。
- 官方给了三个实践建议：用 data links 串联排障路径、配 alerts 防止 SLA 违约、用每日 PDF report 把结果直接发到老板邮箱。

## 导读

这篇是 ServiceNow 数据源插件的发布公告，回答的是「ServiceNow 的工单数据能不能和监控指标放一起看」。两位作者都来自 Solutions Engineering，而且都做过一线支持或客户体验管理，所以文中的痛点描述很具体：每天手工跑报表才能看清工单队列。结论是把 ServiceNow 当作一个数据源接进 Grafana，让 incident 数据与基础设施指标在同一个 dashboard 上对齐，从而在故障发生时直接关联到 IT 基础设施里的具体问题。读完你能知道它支持哪两个模块、在哪个版本形态下可用，以及三条让排障闭环的配置建议。

---

你们好！我们是 Christine Wang 和 Eldin Nicocevic，来自 Solutions Engineering——Grafana Labs 里专门帮助用户把 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=blog&plcmt=body-txt) 和 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 用到极致的团队。

在上一段职业生涯里，Eldin 为好几家公司管理过客户体验部门，至今还记得为了让团队看清工单队列而每天跑报表的痛苦。Christine 则如她所说，「在 frontline 技术支持岗位上熬过了该熬的」——在工单、SLA 和逐渐消磨的客户耐心之间穿行。

所以今天，我们想聊一个显然非常贴近我们内心的东西：全新的 [ServiceNow 数据源插件](https://grafana.com/grafana/plugins/grafana-servicenow-datasource/?pg=blog&plcmt=body-txt)。

> *本文已更新，以反映 ServiceNow 数据源插件对 Grafana Cloud 用户可用性的变化。*

## 我们 ❤️ ServiceNow + Grafana

作为我们不断壮大的插件集合中的最新成员，ServiceNow 插件让 Grafana 用户可以把他们已经在用的这个流行工作流自动化平台中采集的数据，与任意其他指标数据源一起可视化。

想象一下：不再面对无穷无尽的 incident 列表，而是在需要了解 IT 服务管理整体健康度的聚合、顶层摘要时，看到有意义、可行动的 dashboard。

最终目标是把这个：

变成这个：

插件目前支持 ServiceNow 的 [Incident Management](https://www.servicenow.com/products/incident-management.html) 和 [Change Management](https://www.servicenow.com/products/change-management.html) 解决方案。当你能把 incident 数据与其他指标结合起来、对所有系统获得更深入的洞察时，你的团队就能少花时间处理 incident、缩短响应时间。假设你突然收到多条关于同一个故障的报告，现在有了使用完整技术栈*以及*业务流程栈数据源的 dashboard，你就能实时把该 incident 关联到 IT 基础设施中的具体问题。

> 💡 **译注**：这个插件的价值不在「多了一个数据源」，而在于把两个本来属于不同语义世界的数据放到同一条时间轴上：ServiceNow 侧是工单状态机（创建、分派、解决、SLA 倒计时），监控侧是 CPU、错误率、延迟这类连续数值。事故复盘时最耗时的动作往往是对时间——「这个 P1 工单是几点创建的？当时指标有没有异常？」——把两者画在同一张图上，等于把这个对齐动作从人工查表变成肉眼比对。也正因如此，它属于企业插件而非社区插件：ServiceNow 的认证与 API 访问模型需要商业协议兜底。

下图示意数据从 ServiceNow 到最终输出的路径：

![ServiceNow 插件路径：Grafana 通过 REST 从 ServiceNow 拉取 Incident / Change 数据，与其他指标数据源在面板上按时间对齐，再由 alert 与 PDF report 输出。](/images/posts/grafana/340-introducing-the-new-servicenow-plugin-for-grafana/01-incident-correlation.svg)

## 几个小贴士

- 记得用上 [data links](https://grafana.com/docs/grafana/latest/linking/data-links/?pg=blog&plcmt=body-txt)，这样你点着 dashboard 一路下钻、在 ServiceNow 采集的数据之外找到支撑数据时，排障流程是连贯的。
- 借助添加和配置 [alerts](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt) 的能力，你可以通知任意渠道，避免 SLA 违约。
- 我们说到底是在做「让你在公司里显得靠谱」这门生意，所以别忘了配一份每日 [PDF report](https://grafana.com/docs/grafana/latest/enterprise/reporting/?pg=blog&plcmt=body-txt)，让老板每天下班时直接在收件箱里收到统计结果。

在我们收工之前再送一个好东西：如果你已经装了 [Grafana 6.6](https://grafana.com/docs/grafana/latest/guides/whats-new-in-v6-6/?pg=introducing-the-new-servicenow-plugin-for-grafana&plcmt=in-text)，一定要试试 News Panel，这样就能把内部状态页嵌进 dashboard：

## 了解更多

ServiceNow 数据源插件对拥有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 许可的用户可用。想了解更多或开始使用，请前往 [ServiceNow 解决方案页面](https://grafana.com/solutions/servicenow/visualize/?pg=blog&plcmt=body-txt)或[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=ServiceNow&pg=blog&plcmt=body-txt)。

搭好你的 ServiceNow dashboard 之后，请[来跟我们说一声](https://twitter.com/grafana)——我们很喜欢看社区做出来的东西。和往常一样，happy dashboarding！

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——**[现在注册，免费试用 Grafana Cloud Pro 14 天](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=ServiceNow)**，享无限 metrics、logs、traces 和用户数，长期保留，并可访问一个 Enterprise 插件。*

---

## 总结

- **插件本身很薄，价值在「并置」**：它做的是把 ServiceNow 的工单数据变成 Grafana 能查的数据源，真正的能力来自与其他指标数据源画在同一块面板上做时间对齐。
- **可用性边界要记清**：仅限 Grafana Cloud 账号或 Grafana Enterprise 许可，开源版 Grafana 装不了；文中还特意更新过一次关于 Cloud 可用范围的说明。
- **只覆盖两个模块**：Incident Management 与 Change Management，其他 ServiceNow 模块不在支持范围内，别按「全平台接入」预期规划。
- **落地靠三件配套配置**：data links 把下钻路径打通、alerts 卡住 SLA、PDF report 做例行汇报——缺了这三样，插件只是一个多出来的数据源。
- **时效性提示**：这是 2020 年初的能力描述，后续 Grafana 版本迭代（尤其是 8.0 之后的 alerting 重构）会让文中部分文档链接指向的路径发生变化。
- 一句话：把工单系统和监控指标放进同一个视图，是把「救火」变成「复盘」的前提。

# 想用 Grafana 可视化软件开发数据？新的 Jira Enterprise 插件可以做到

> 原文标题：Want to visualize software development insights with Grafana? With our new Jira Enterprise plugin, you can!
> 原文链接：https://grafana.com/blog/want-to-visualize-software-development-insights-with-grafana-with-our-new-jira-enterprise-plugin-you-can/
> 发布日期：2021-03-31

---

## 核心要点

- Grafana 推出 Jira Enterprise 数据源插件（`grafana-jira-datasource`），把 Jira 的 issue、sprint 数据直接查进 dashboard，与任意其他数据源的指标同框。
- 接入只需要三样东西：Atlassian 实例 URL、一个用户账号的邮箱、该账号的 API token；存好数据源就能在 panel 里写 JQL。
- 插件本身只做「取数」，真正的分析力来自 Grafana transformations：`Group by` 出 velocity 和 story points 对比，`Outer join` 合并多次查询，`Add field from calculation` 算出新字段。
- 模板变量可以直接嵌进 JQL 表达式做动态过滤（比如在 sprint 名之间切换对比历史与当前 velocity），annotations 能把 Jira 事件叠到其他数据源的时间序列上。
- 插件同时支持 Grafana Cloud 账号与 Grafana Enterprise 许可证；官方把它们定位成「用开发过程数据解释交付速度」而不是又一套工时报表。

## 导读

这篇是 Grafana Labs 解决方案工程师写的插件上手记：当一个团队的项目管理数据还锁在 Jira 里，怎么把它变成和 CPU、延迟、错误率并排的可视化面板。文章给出的路径很短——装上插件、填 URL 和 API token、写一句 JQL，然后用 `Group by` / `Outer join` / `Add field from calculation` 这三个 transformation 把 issue 列表算成 velocity、story points 完成度、epic 进度。读完之后你会知道 Jira 数据在 Grafana 里能回答哪几类问题，也会明白这类「软件开发数据」面板的边界在哪里：它给你的是过程指标，不是自动的项目管理。

---

*本文已更新，以反映 Jira 数据源插件对 Grafana Cloud 用户可用性方面的变化。*

作为 Grafana Labs 的解决方案工程师，我工作中很好玩的一部分，是去摸清新功能的各种细节，或者在插件还在开发阶段就拿它玩。所以当我听到风声说我们最新的 [Enterprise 插件](https://grafana.com/grafana/plugins?enterprise=1&pg=want-to-visualize-software-development-insights-with-grafana-with-our-new-jira-enterprise-plugin-you-can&plcmt=in-text)会是与 [Jira](https://www.atlassian.com/software/jira) 的集成时，我立刻听见了敏捷塞壬那熟悉的、被我遗忘已久的召唤，把我拉回当年在某个产品团队做技术文档的日子。

那份工作最初只是把「所有东西」写进 Atlassian 的 wiki 产品 Confluence，后来很快就演变成还得兼任 Jira 管理员。我一头扎进敏捷软件开发那套一丝不苟的世界——魔法、计划和生活，全都发生在一次 sprint 的两个书挡之间。

Jira 是一个几乎等同于团队协作与计划的软件开发工具，它看起来并不像那些通常会被拿来和 Grafana 搭配可视化的[数据源](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)阵容。但这恰恰是 Grafana 之所以好的地方：你可以用任何一种数据讲出一个有意义的可视化故事。真的。在一个晚上和我们的 Jira 插件厮混、重新熟悉了 issue type、workflow 和 Kanban board 之后，我得出一个斩钉截铁的结论：如果你还没用 Grafana 可视化你的 Jira issue，那你到底在拿你的人生做什么？

抛开这些戏剧性，我们非常兴奋（看得出来吗？）地介绍新的 [Jira 数据源插件](https://grafana.com/grafana/plugins/grafana-jira-datasource?pg=blog&plcmt=body-txt)！它让组织里的各类用户——比如产品经理和开发者——对自己的开发过程获得完整洞察，更好地理解平均解决时长（mean time to resolution）、issue 吞吐量和 sprint velocity。用 Jira 数据配合 [Grafana transformations](https://grafana.com/docs/grafana/latest/panels/transformations/?pg=blog&plcmt=body-txt) 做强大的分析，再把它和任何其他数据源的指标画在一起，软件团队就有能力持续微调自己的计划流程，交付得更快、更可靠。

*这个示例 sprint 状态 dashboard 把来自 Jira 的 story points、未关闭 ticket 等指标，和来自我们的 [GitHub 插件](https://grafana.com/grafana/plugins/grafana-github-datasource?pg=blog&plcmt=body-txt)的 pull request 等代码仓库数据并排放在一起。*

下图是这个查询链路的结构：Jira 插件只负责按 JQL 把 issue 取回来，聚合与派生字段全部交给 Grafana 侧的 transformations。

![Jira 数据进入 Grafana 的链路：插件用实例 URL 与 API token 走 REST API 取回 issue 字段，transformations 再做分组、连接与计算，最后落到 panel。](/images/posts/grafana/628-want-to-visualize-software-development-insights-with-grafana-with-our-new-jira-enterprise-plugin-you-can/01-query-pipeline.svg)

## 配置 Jira 插件

要在 Grafana 里开始可视化 Jira issue，你只需要装上插件，然后提供 Atlassian 实例 URL、一个用户账号的邮箱，以及该账号的 API token。

数据源测试并保存之后，在 dashboard 里新建一个 panel，把 Jira 选为数据源。现在就可以开始查询 Jira issue 了。

## 搜索 issue

Jira Query Editor 会去 Jira 查询 issue，范围从 bug 到 user story 都可以。最低限度，你需要在 `Select Fields` 下拉框里选择想展示的 issue 字段（比如 `Sprint Name` 或 `Created Date/Time`）。切到表格视图，就能看到这些 issue 上被选中的字段。

在 `Filter (JQL)` 输入框里，你可以填一个 [JQL 过滤器](https://www.atlassian.com/software/jira/guides/expand-jira/jql)进一步收窄搜索范围，比如指定项目名和 issue 类型。点过滤框右侧的播放图标来应用这个过滤器。

> 💡 **译注**：为什么这里要分「选字段」和「写 JQL」两步？因为 Jira 的 REST API 本质上是「按 JQL 找 issue，再按 fields 参数裁剪返回字段」，Grafana 的查询编辑器就是把这两件事拆成两个输入框。理解这一点很关键：插件不做聚合、不缓存全量 issue，每次刷新 panel 就是按你写的 JQL 打一次接口。所以 JQL 写得越松、panel 刷新越频繁，对 Jira 实例的压力越大——这也是为什么后面要靠 `Group by` 之类的 transformation 在 Grafana 侧算指标，而不是每次都把几千条 issue 拉回来。

## Jira 查询的 transformations

表格视图是开始在 Grafana 里可视化 Jira issue 的好起点，但你还可以用 [transformations](https://grafana.com/docs/grafana/latest/panels/transformations/?pg=blog&plcmt=body-txt) 进一步扩展和增强 JQL 查询，对 issue 数据做复杂计算，从而理解诸如「完成的 story points 与预估的对比」这类问题。

在查询 Jira 数据源的同时，用 transformations 揉捏你的 issue 数据，挖出更深的洞察，并扩展可视化选项。在我们不断增长的 transformation 列表里，下面这三个最适合配合 JQL 使用，让你用上类似 SQL 的能力。

**Group by（分组）：** 你可以按 `Sprint Name` 或其他字段给 issue 分组，从而得到 velocity、story point 预估与一个 sprint 内实际完成量这类聚合指标。

**Outer join（外连接）：** 按公共字段把两个或多个查询连接起来，从而合并来自多次查询的数据集，再用其他 transformation 计算新值。

**Add field from calculation（按计算添加字段）：** 这个 transformation 基于其他字段的计算结果，为数据集创建新字段。你可以基于单个查询添加字段，也可以基于已经连接起来的多个查询添加。

有了 transformations，你就能拿 Jira 数据展示这些内容：

- Velocity，即团队在一个 sprint 里能承担的工作量（使用 Group by）

- 完成的 story points 与预估的对比（使用 Group by）

- 针对 epic 的进度（使用 Group by、Outer join、Add field from calculation 和 Organize fields）

这个视图用了一个模板变量来取 epic。记得把它设成 **multi-value**，这样视图里才能把全部 epic 都选上。

## 模板变量、annotations 及其他

通过在 JQL 表达式里定义并引用[变量](https://grafana.com/docs/grafana/latest/variables/?pg=blog&plcmt=body-txt)，就能给 dashboard 开启动态过滤。比如建一个 sprint 状态 dashboard，在 sprint 名之间切换来对比过去和现在的 velocity；或者建一个任务状态 dashboard，按 assignee 过滤。

把 [annotations](https://grafana.com/docs/grafana/latest/dashboards/annotations/?pg=blog&plcmt=body-txt) 叠到任意 graph 上，就能把 Jira 里的事件（比如发布日期或 issue 创建时间）与其他数据源的时间序列（比如应用性能指标）关联起来。

还有别忘了 [alerts](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)！你完全可以给 Jira 的图表设置告警，比如当 sprint 预估偏离平均 velocity 时收到通知。有了 transformations、模板变量、annotations 和 alerts 这些 Grafana 能力，你能用 Jira 数据实现的东西真的没有边界——我们很期待听到你的用例。

## 了解更多

想进一步了解 Jira 插件（拥有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 许可证的用户可用），可以看 [Jira 解决方案页](https://grafana.com/solutions/jira/visualize/?pg=blog&plcmt=body-txt)，或者[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=Jira&pg=blog&plcmt=body-txt)。

如果你已经在用 Jira，[来跟我们说一声](https://grafana.com/contact?pg=blog&plcmt=body-txt)。我们非常看重你对如何改进这个插件的反馈和想法。

最后但同样重要的，感谢 [Scott Lepper](https://grafana.com/author/scott_lepper/?pg=want-to-visualize-software-development-insights-with-grafana-with-our-new-jira-enterprise-plugin-you-can&plcmt=in-text) 和 Andrew Hackmann 对这篇博客的协作。

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——**[现在注册即可获得 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=Jira)**，包含无限 metrics、logs、traces 和用户数，长期保留，并可访问一个 Enterprise 插件。*

## 总结

- **这个插件解决的是「数据孤岛」而不是「缺报表」**：Jira 早就会给你 velocity 和 burn-down，Grafana 的价值在于把交付过程指标和系统运行指标放进同一张图，让「发布变慢」和「延迟升高」这类相关性一眼可见。
- **能力边界取决于 JQL 和 transformations，而不是插件本身**：插件只是把 issue 按字段搬过来，能不能算出有意义的东西，取决于你会不会用 `Group by` / `Outer join` / `Add field from calculation` 这三件套。
- **注意对 Jira 实例的压力**：每次 panel 刷新都是一次 REST 调用，JQL 写得太宽、dashboard 自动刷新太频繁，会直接把负载压到 Jira 上；能聚合的尽量下推到查询里。
- **多值模板变量是 epic 类视图的前提**：忘了选 multi-value，epic 进度视图只会显示一个 epic，这个坑在原文里被专门点名。
- 一句话：Jira 插件把「研发过程」变成了 Grafana 里可被关联的另一条时间序列。

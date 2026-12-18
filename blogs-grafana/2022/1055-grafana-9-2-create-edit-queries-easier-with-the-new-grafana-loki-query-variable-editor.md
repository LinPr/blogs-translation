# Grafana 9.2：用全新的 Grafana Loki 查询变量编辑器更轻松地创建和编辑查询

> 原文标题：Grafana 9.2: Create, edit queries easier with the new Grafana Loki query variable editor
> 原文链接：https://grafana.com/blog/grafana-9-2-create-edit-queries-easier-with-the-new-grafana-loki-query-variable-editor/
> 发布日期：2022-11-16

---

## 核心要点

- Grafana 9.2 重做了 Grafana Loki 的查询变量编辑器：选择 label name / label value 从「背语法」变成下拉菜单里点选。
- 新编辑器向后兼容，旧变量定义在新界面里照常工作，不需要迁移。
- 用法只有三步：Query type 选 **Label names** → 选或输入一个 label → 完成。
- 变量在 dashboard 顶部以选择器形式呈现，切换即可改变正在展示的数据源，无需改动查询本身。
- 这是 Grafana 9.2 整体改进的一部分，同版本还包括 Google Analytics 4 属性支持、panel 支持（support）包、访问控制改进与安全修复。

## 导读

模板变量（templating）是让 dashboard 不必硬编码的有效手段，但在 Grafana 9.2 之前，想从 Loki 里取 label 名字或 label 值，得记住一套特定语法。这篇短文介绍 9.2 引入的新查询变量编辑器：把语法输入换成下拉选择，并且完全兼容旧变量。读完后你会知道它在 UI 上的操作路径，以及它和 9.2 其他改进的关系。

---

作为 [Grafana 9.2 发布](https://grafana.com/blog/2022/10/11/grafana-9.2-release-new-grafana-panel-help-options-grafana-oauth-updates-simplified-variable-editor-for-grafana-loki-and-more/?pg=blog&plcmt=body-txt)的一部分，我们通过一个全新、改进过的 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 查询变量编辑器，让创建动态、可交互的 dashboard 变得更容易。

如果你不想在查询里硬编码某些元素——比如特定服务器或应用的名称——[模板变量](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=blog&plcmt=body-txt)是个很好的选择。以前，你必须记住并输入特定语法，才能针对 label 名字或 label 值执行查询。而现在，你可以直接从 Grafana dashboard 顶部的下拉菜单里选择变量，轻松切换正在展示的数据源。

这篇博客会演示如何使用新的查询变量编辑器，让你的 dashboard 更快跑起来。

## 关于 Grafana Loki 查询变量编辑器，你需要知道什么

在讲 UI 改进之前，先回顾一下 Loki 查询编辑器的基本要素。Loki 是 Grafana Labs 的[开源日志聚合系统](https://github.com/grafana/loki)。在 Loki 里，你可以用查询编辑器编写、编辑并运行针对日志或指标的查询。

借助查询变量，你可以查询任意 Loki 数据源，拿回一组 label 或 label 值。返回的可能是 label 名字列表、某个特定 label 的 label 值列表，或者某个特定日志流里某个 label 的 label 值列表。

> 💡 **译注**：为什么这三个返回值层级要区分开？因为 Loki 的 label 集合并不是全局统一的——每个日志流（stream）只带自己那组 label，不同服务的 label 维度可能完全不同。如果变量一次性把所有 label 值拉平，就会在 dashboard 里产生大量「这个值在那个流里根本不存在」的空选项，甚至让查询返回空结果而看不出原因。所以按「label 名 → label 值 → 指定流内的 label 值」分层求值，本质是让变量选项与真实数据结构对齐。

## 如何在 Grafana 中使用 Loki 查询变量编辑器

在下面的短视频演示里，你能看到我们如何让查询变量的操作更简单。要选择 label 名字，先在 **Query type** 里从下拉菜单选择 **Label names**，然后选一个或输入一个 label，就完成了。就这么简单。

在旧版的变量编辑器里，如果想把 label 名字或 label 值加到查询里，你必须知道确切的语法。而在 Grafana 9.2 的新 Loki 查询变量编辑器里，你不必再操心了。更棒的是，你依然可以在新编辑器里使用旧变量——这个特性是向后兼容的。

## 进一步了解 Grafana 9.2 发布

Grafana 9.2 带来了[大量改进](https://grafana.com/blog/2022/10/11/grafana-9.2-release-new-grafana-panel-help-options-grafana-oauth-updates-simplified-variable-editor-for-grafana-loki-and-more/?pg=blog&plcmt=body-txt)，帮助你创建和分享 Grafana dashboard 与告警。除了新的 Loki 查询变量编辑器，这一版还支持 Google Analytics 4 属性、提供了[获取 panel 支持的新方式](https://grafana.com/blog/2022/10/17/grafana-9.2-release-troubleshooting-grafana-panels-with-a-new-support-feature/?pg=blog&plcmt=body-txt)、改进了访问控制、修复了安全问题，还有很多其他内容。

想看全部细节，请查看完整的 [changelog](https://github.com/grafana/grafana/blob/master/CHANGELOG.md?pg=blog&plcmt=body-txt) 或 [Grafana 9.2 新特性文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v9-2/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、追踪和 dashboard 最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！你还可以看看我们的免费网络研讨会「**[Getting started with Grafana](https://grafana.com/go/webinar/getting-started-with-grafana/?pg=blog&plcmt=body-txt)**」，现已提供点播。*

---

## 总结

- **9.2 把「语法」换成了「选择」**：Loki 变量不再需要记住 label 查询语法，Query type 选 Label names、再选 label 即可。
- **向后兼容是这次改动的关键前提**：已有 dashboard 里的旧变量定义不用改，降低了升级阻力。
- **变量的价值在于隔离查询与取值**：dashboard 顶部换变量，查询文本不变，这对多团队共享同一块面板尤其重要。
- 它属于 9.2 的一揽子体验改进，与 GA4 支持、panel support 包、访问控制改动同批交付。
- 一句话：这是一次小而实用的 UI 演进——把「知道语法」的门槛，换成了「知道语义」的门槛。

# Grafana Cloud 新变化：命令面板与导航体验的关键改进

> 原文标题：New in Grafana Cloud: Key improvements to the command palette and navigation experience
> 原文链接：https://grafana.com/blog/new-in-grafana-cloud-key-improvements-to-the-command-palette-and-navigation-experience/
> 发布日期：2023-03-10

---

## 核心要点

- Grafana Cloud 于 2023 年 3 月上线新版导航，命令面板被整合进页面顶栏，任何页面都能直接从 header 打开。
- 命令面板的快捷键是 macOS 上的 `cmd + k` 与 Windows/Linux 上的 `ctrl + k`，输入即搜索，`enter` 执行。
- 新能力包括直接在面板里搜索、打开、新建 dashboard，并展示最近查看的 5 个 dashboard。
- 该能力在 Grafana OSS 与 Grafana Enterprise 中的默认生效版本是 Grafana 9.5；在此之前需要用 `topnav` 和 `topNavCommandPalette` 两个 feature toggles 手动开启。
- 命令面板最早随 Grafana 9（2022 年）引入，本次改动把「跳转页面」和「执行任务」合并到同一个入口。

## 导读

Grafana 9 引入的命令面板一开始只是一个「快速跳转」入口，这次随导航改版一起升级成了覆盖整个平台的操作中枢：既能跳页，也能建 dashboard。文章不长，重点讲清三件事——面板被放到了顶栏、新增了哪些动作、以及 OSS / Enterprise 用户什么时候能默认用上。如果你每天要在 Grafana 里来回切页面，这篇的价值在于帮你判断值不值得提前打开 feature toggle。

---

Grafana Cloud 本月将上线新的导航体验，这些改进的目标是让 Grafana 用起来更顺手。

除了搜索与导航的更新，还有一个增强版命令面板（command palette），它能简化工作流，让你在平台上移动时双手不必离开键盘。用好命令面板和其他新增的导航能力，可以在 Grafana Cloud 里省下时间、更高效地工作。

下面仔细看看这个增强版命令面板——Grafana Cloud 用户可以在任意页面的顶栏直接打开它。

> *说明：新版命令面板与导航体验将在即将发布的 Grafana 9.5 中成为 Grafana OSS 和 Grafana Enterprise 的默认行为。在那之前，你可以在 Grafana OSS 和 Grafana Enterprise 中通过 `topnav` 和 `topNavCommandPalette` 两个 [feature toggle](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/?pg=new-in-grafana-cloud-key-improvements-to-the-command-palette-and-navigation-experience&plcmt=in-text#feature_toggles) 启用这个功能。*

## 什么是命令面板？

命令面板让你只用几次按键就能完成各种操作。借助它，你可以快速跳到不同页面、在 Grafana 里执行任务，全程用键盘驱动。这个功能对希望更高效工作的 Grafana 重度用户尤其有用。

命令面板最早于去年在 [Grafana 9](https://grafana.com/blog/2022/06/22/new-in-grafana-9-introducing-the-command-palette/?pg=new-in-grafana-cloud-key-improvements-to-the-command-palette-and-navigation-experience&plcmt=in-text) 中引入，按 macOS 上的 `cmd + k` 或 Windows/Linux 上的 `ctrl + k` 即可激活。随后开始输入你想找的页面或想执行的任务，面板会自动列出最相关的结果，按 `enter` 选中即可。

> 💡 **译注**：命令面板之所以值得单独做，是因为 Grafana 的功能入口随版本增长得很快——alerting、service accounts、explore、dashboards 分散在不同的菜单层级里。键盘驱动的「模糊搜索 + 执行」把「找到入口」这一步从导航树的深度里解耦出来，本质上是在给一个越来越庞大的配置界面加一层命令层（类似编辑器里的 command palette）。

## 命令面板的关键改进

作为 Grafana 导航更新的一部分，我们给命令面板加入了新特性与新功能。现在你可以直接在命令面板里搜索、打开和新建 dashboard。此外，命令面板已被整合进顶栏，访问更方便，用起来也更高效。

命令面板的另一个新特性是显示你最近查看的 5 个 dashboard，这样回到最常用的页面会更快。

总的来说，用命令面板在 Grafana 里导航是件省时的事。按 `cmd + k`、输入页面名称、按 `enter`，你就能快速跳到 [service accounts](https://grafana.com/blog/2022/08/24/new-in-grafana-9.1-service-accounts-are-now-ga/?pg=new-in-grafana-cloud-key-improvements-to-the-command-palette-and-navigation-experience&plcmt=in-text)、告警以及其他高频页面。

## 进一步了解 Grafana 的最新特性

准备好用 Grafana 把数据的价值榨干了！想了解[最新版本 Grafana](https://grafana.com/blog/2023/02/28/grafana-9.4-release/?pg=new-in-grafana-cloud-key-improvements-to-the-command-palette-and-navigation-experience&plcmt=in-text) 的更多新特性，可以看这些内容：改进后的 [Grafana Loki 查询](https://grafana.com/blog/2023/03/07/write-loki-queries-easier-with-grafana-9.4-query-validation-improved-autocomplete-and-more/?pg=new-in-grafana-cloud-key-improvements-to-the-command-palette-and-navigation-experience&plcmt=in-text) 体验，以及 [Grafana Alerting](https://grafana.com/blog/2023/03/06/grafana-alerting-12-ways-we-made-creating-and-managing-alerts-easier-than-ever/?pg=new-in-grafana-cloud-key-improvements-to-the-command-palette-and-navigation-experience&plcmt=in-text) 的一系列更新——让创建和管理告警比以往更简单。

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——[现在注册即可获得 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)，包含不限量的 metrics、logs、traces 和用户数、长期保留，以及一个 Enterprise 插件。*

---

## 总结

- 这次改动的核心不是「多了一个快捷键」，而是把命令面板从辅助功能提升为顶栏一级入口，覆盖全站任意页面。
- 动作范围扩大了：除了跳转，还能直接搜索、打开、新建 dashboard，并记住最近查看的 5 个。
- 版本节奏要记清：Grafana Cloud 本月生效，Grafana OSS / Grafana Enterprise 在 9.5 才默认开启。
- 想提前体验的 OSS / Enterprise 用户，打开 `topnav` 与 `topNavCommandPalette` 两个 feature toggle 即可，但要注意 feature toggle 在正式默认前仍可能调整。
- 一句话：Grafana 在给自己的庞大菜单加一层命令行，键盘流用户的路径会明显变短。

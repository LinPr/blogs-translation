# Grafana 9 新功能：命令面板（command palette）

> 原文标题：New in Grafana 9: Introducing the command palette
> 原文链接：https://grafana.com/blog/new-in-grafana-9-introducing-the-command-palette/
> 发布日期：2022-06-23

---

## 核心要点

- 命令面板随 Grafana 9 发布，入口是 `cmd+k`（macOS）或 `ctrl+k`（Linux/Windows）。
- 首版能力刻意保持基础：跳转到各个区域，以及搜索、打开、新建 dashboard 和 folder。
- 在 Explore 里，可以用键盘开关 split view（分屏对比）、执行查询，全程不碰鼠标。
- 这个功能来自 2021 年底一次 Grafana Labs 黑客松，目标人群不是新手，而是「重度用户」（power users）。
- Grafana Labs 明确表示这是「先发出来给团队用上」的半成品，后续还有大量区域和功能要补。

## 导读

Grafana 的 UX 改进通常从「刚踏上可观测性之旅的新人」出发，这次反过来了：一次黑客松把目标定成了每天泡在 Grafana 里的重度用户。结果就是 Grafana 9 里那个用 `cmd+k` 唤起、可以跳转、搜索、建 dashboard、在 Explore 里跑查询的命令面板。文章很短，但它给出了一个有用的产品判断：为什么这种「键盘优先」的功能要先以粗糙形态发出来。

---

Grafana 是一款[开源工具](https://github.com/grafana/grafana)，面向背景各异、技能水平不同的各类用户。很多改进 Grafana 用户体验的项目，出发点都是先想一个刚刚踏上可观测性之旅的人。然而在去年年底，一支 [Grafana Labs 黑客松](https://grafana.com/blog/2022/01/14/all-about-the-grafana-labs-hackathon-2.0/?pg=new-in-grafana-9-introducing-the-command-palette&plcmt=in-text)团队换了个方向：通过给 Grafana 引入命令面板，来改进我们重度用户的使用体验。

## 什么是命令面板？

如果你不熟悉命令面板，它是很多应用里都有的一项功能，让用户用几下按键就能执行各种操作。在代码编辑器里，程序员可以用它跳到不同文件，或者在不把手从键盘上移开的情况下完成简单任务。在一些网站上，命令面板可以用来导航到不同区域，或者做那些通常需要点菜单、点按钮才能完成的事。对于需要或偏好把手放在键盘上的人来说，命令面板让工作更高效。

## Grafana 9 里的命令面板

随着 Grafana 9 发布，我们引入了一个[命令面板](https://github.com/grafana/grafana/tree/main/public/app/features/commandPalette)，功能还相当基础——在 macOS 上按 `cmd+k`、在 Linux/Windows 上按 `ctrl+k`，你自己试试就知道了。

在弹出的菜单里，你可以导航到各个区域，也可以搜索、打开和新建 dashboard 与 folder。

在 Explore 区域，你可以打开和关闭 split view，也可以执行查询——全都只用几下按键。

> 💡 **译注**：命令面板看起来只是省了几次点击，但它对 Grafana 这类工具的意义更大：Grafana 的功能是**按「区域」（Explore、Alerting、Configuration……）横向切分**的，用户为了完成一条链路，往往要在四五个页面之间往返，每次都要重新定位菜单位置。命令面板把「去哪」从空间记忆改成了名称检索——代价是你得知道功能叫什么，这也是为什么它天然服务于重度用户而非新手，也正是「先发基础版」这个决定成立的原因：重度用户能容忍功能稀疏，但受不了没有入口。

目前还有大量区域可以补，也有大量功能可以加，但我们希望尽快把命令面板放出来，让团队能上手（也让手回到键盘上）。能以一种全新的方式帮用户把 Grafana 用到位，我们非常兴奋！

## 进一步了解 Grafana 9

Grafana 9 这次发布带来了一系列[新功能与新特性](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=new-in-grafana-9-introducing-the-command-palette&plcmt=in-text)，比如导航与搜索的改进、新的 Prometheus 和 Grafana Loki 查询构建器，以及安全更新。想进一步了解这个最新稳定版，可以看最新的 [Grafana 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v9-0/?pg=blog&plcmt=body-txt)，或者观看我们在 [GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt) 上的「[Deep dive into Grafana 9](https://grafana.com/go/grafanaconline/2022/grafana-9-deep-dive/?pg=blog&plcmt=body-txt)」，现已可点播。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 和 dashboard 最省事的方式。我们有慷慨的永久免费套餐，也有适配各种场景的方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **入口是 `cmd+k` / `ctrl+k`**，首版覆盖三类动作：区域跳转、dashboard/folder 的搜索与增建、Explore 里的分屏开关与查询执行。
- **目标人群被重新定义了**。以往 Grafana 的 UX 改进从新手出发，这次从重度用户出发——这是一个容易被忽略的产品决策，因为两类人的需求经常冲突（新手要可发现性，重度用户要路径最短）。
- **「先粗糙地发出来」在这里是合理的**。基础版已经能覆盖高频动作，而重度用户会主动反馈缺什么；如果等到功能齐备再发，反而不知道该补哪些。
- **它不是 Grafana 9 的全部**。同一版本还带导航与搜索改进、新的 Prometheus/Loki 查询构建器和安全更新，命令面板只是其中一项。
- **代码在 `public/app/features/commandPalette`**，对想照着做一个类似功能的人来说，这是个可以直接读的参考实现。

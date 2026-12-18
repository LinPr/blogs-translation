# 本周 webinar：手把手教你写出第一个 Grafana panel 插件

> 原文标题：Learn how to build your first Grafana panel plugin during this week’s webinar
> 原文链接：https://grafana.com/blog/learn-how-to-build-your-first-grafana-panel-plugin-during-this-weeks-webinar/
> 发布日期：2020-09-01

---

## 核心要点

- Grafana v7.0 引入的新插件平台让自定义 panel 插件和数据源集成的开发速度大幅提升。
- 直播时间是美国时间 9 月 2 日（周三），主题「All about plugins: Building your first panel plugin」。
- 讲者是 Developer Advocate Marcus Olsson 和 Solutions Engineer Christine Wang。
- 五个议题覆盖：搭开发环境、Grafana Toolkit 加速开发、插件类型、panel 插件解剖、创建自定义可视化。
- 唯一的门槛是「基础的 Web 开发经验」，不要求事先会写 Grafana 插件。

## 导读

这篇是直播预告，回答的是「想给 Grafana 写一个自己的可视化，该从哪儿入门」。答案是等 9 月 2 日这场 webinar：两位讲者会把从环境搭建到产出第一个 panel 插件的路径一次讲完，前提只是你有一点 Web 开发基础。读完你能知道这场直播覆盖哪五块内容、适合谁听，以及为什么 2020 年之后写 Grafana 插件的门槛比过去低了一个量级。

---

Grafana v7.0 引入的[新插件平台](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/?pg=learn-how-to-build-your-first-grafana-panel-plugin-during-this-weeks-webinar&plcmt=in-text#plugins-platform)让你能比以往更快地构建高质量的自定义插件，从而做出自己的可视化与数据源集成，把 Grafana 的体验再提升一个档次。

想知道怎么开始？9 月 2 日来参加 Developer Advocate Marcus Olsson 和 Solutions Engineer Christine Wang 的直播 webinar：「[All about plugins: Building your first panel plugin](https://grafana.com/go/webinar/building-your-first-panel-plugin/?pg=blog&plcmt=body-txt)」。

直播中 Christine 和 Marcus 会讲：

- 如何为插件开发搭好 Grafana 环境
- Grafana Toolkit 如何加速插件开发
- 插件的不同类型
- 一个 panel 插件的结构
- 如何为 Grafana 创建自定义可视化

如果你有基础的 Web 开发经验，并且想用自定义可视化扩展自己的监控体验，这场 webinar 就是为你准备的。

这场 webinar 在本周三举行，[现在就去报名](https://grafana.com/go/webinar/building-your-first-panel-plugin/?pg=blog&plcmt=body-txt)；在那之前，可以先翻翻这些[热门社区插件](https://grafana.com/blog/2020/08/26/popular-community-plugins-that-can-improve-your-grafana-dashboards/?pg=learn-how-to-build-your-first-grafana-panel-plugin-during-this-weeks-webinar&plcmt=in-text)找找灵感。

> 💡 **译注**：v7.0 之前，panel 插件基本是写在 Grafana 主仓里的 AngularJS 指令，构建链和 Grafana 自身耦合，升级一次框架就可能让社区插件集体失效。v7.0 把插件改成独立的 npm 包、用 React 组件实现，再用 `@grafana/toolkit` 统一脚手架与打包，插件作者面对的边界一下清楚了，这也是为什么一场 webinar 就敢承诺带你从零写出第一个 panel——真正被省略掉的是过去那套「先学会 Grafana 内部约定」的前置成本。

---

## 总结

- **先有 v7.0，才有这样一个入门级议题**：新插件平台把「写插件」从读源码级任务降成了正常的 Web 前端任务。
- **五个议题是一条完整路径**：环境 → 工具链 → 插件分类 → panel 插件结构 → 产出可视化，顺序本身就是学习路线。
- **它的适用边界是「基础 Web 开发经验」**：没有前端经验的人听这场会跟不上；已经写过多个插件的人则基本用不上。
- **等直播的时间可以做的事**：翻 8 月 26 日那篇社区插件盘点，先确定自己要做的可视化长什么样。
- 一句话：这是 Grafana 把插件生态门槛砸下来之后，配套做的第一次系统性「带人入门」。

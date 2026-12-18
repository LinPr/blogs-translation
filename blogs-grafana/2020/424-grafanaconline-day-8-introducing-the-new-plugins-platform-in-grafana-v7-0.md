# GrafanaCONline 第八天：Grafana v7.0 的新插件平台

> 原文标题：GrafanaCONline Day 8: Introducing the new plugins platform in Grafana v7.0
> 原文链接：https://grafana.com/blog/grafanaconline-day-8-introducing-the-new-plugins-platform-in-grafana-v7-0/
> 发布日期：2020-05-28

---

## 核心要点

- Grafana 7.0 的插件平台把插件开发依赖的公共能力拆成四个 npm 包：`@grafana/ui`、`@grafana/data`、`@grafana/runtime`、`@grafana/toolkit`。
- 新增的声明式 options API 让插件用配置描述面板选项，由 Grafana 统一渲染编辑界面，不必再手写整套 editor 组件。
- Grafana Labs 工程师 Dominik Prokop 给出的定位是「以指数级更快的速度构建高质量自定义插件」，现场演示了这套 API。
- supervisor.com 的 CTO Matti Paksula 展示了把成千上万个浏览器的点击行为直接送进 Grafana 的玩法，端到端延迟约 1 秒。
- 次日两场：Björn "Beorn" Rabenstein 讲 `rate` 查询，Bloomberg 的 Stig Sorensen 讲如何让一个组织接受统一遥测方案。

## 导读

这篇是 GrafanaCONline 第八天的日程回顾，回答的是「v7.0 发布之后，插件开发者该按什么姿势写插件」。真正的技术信息只有一段：官方把插件 API 收敛成四个包加一套声明式选项模型，其余篇幅都在预告当天的两场演讲。读完你会知道这四个包各自负责什么、为什么声明式 options API 值得单独拿出来讲，以及这场大会在 2020 年 5 月底还剩哪些技术场次值得蹲。

---

欢迎来到 GrafanaCONline 的第三周，也是最后一周！希望你没有错过我们安排的精彩[线上场次](https://grafana.com/about/events/grafanacon/2020/?isource=blog&pg=grafanaconline-day-8-introducing-the-new-plugins-platform-in-grafana-v7-0&plcmt=in-text#schedule)。

如果你没来得及看昨天的场次（或者想再看一遍），这里是大会第八天的回顾：

## Grafana 插件

随着 [Grafana v7.0](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/?pg=grafanaconline-day-8-introducing-the-new-plugins-platform-in-grafana-v7-0&plcmt=in-text) 的发布，团队为开发者引入了一套新的[插件平台](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/?pg=grafanaconline-day-8-introducing-the-new-plugins-platform-in-grafana-v7-0&plcmt=in-text#plugins-platform)，让他们能以指数级更快的速度构建高质量的自定义插件。Grafana Labs 软件工程师 [Dominik Prokop](https://grafana.com/blog/2019/06/07/meet-the-grafana-labs-team-dominik-prokop/?pg=grafanaconline-day-8-introducing-the-new-plugins-platform-in-grafana-v7-0&plcmt=in-text) 逐一讲解了这些新包（`@grafana/ui`、`@grafana/data`、`@grafana/runtime` 和 `@grafana/toolkit`），并演示了新的声明式 options API。

> 💡 **译注**：这四个包的分法不是随意的目录整理，而是把「插件能依赖什么」变成一份显式契约。在 7.0 之前，插件通过 `app/plugins/sdk` 直接摸 Grafana 内部实现，于是 Grafana 一改内部代码，插件就在运行时炸掉——版本升级和第三方插件生态互相绑架。拆包之后，`@grafana/ui` 只出组件、`@grafana/data` 只出数据模型与处理函数、`@grafana/runtime` 只出运行时服务（后端代理、模板变量等）、`@grafana/toolkit` 只出构建与签名工具，四者构成稳定边界，包外的东西属于内部实现，可以随便改。
>
> 声明式 options API 解决的是另一个老问题：旧插件的面板编辑界面得自己写 React 组件，于是每个插件的选项面板长得都不一样，改一次 Grafana 的主题就有一批插件排版错乱。改成用 schema 描述选项之后，编辑面板由 Grafana 统一生成，插件作者只声明「有哪些选项、什么类型、默认值是什么」，一致性由宿主负责——顺便也把「选项面板长什么样」从每个插件的维护负担里摘了出去。

观看完整网络研讨会[点这里](https://grafana.com/go/grafanaconline/grafana-plugins/?isource=blog&pg=grafanaconline-day-8-introducing-the-new-plugins-platform-in-grafana-v7-0&plcmt=in-text)

## 浏览器数据实时进 Grafana——边浏览边看

Matti Paksula 过去五年一直在用 Grafana 可视化成千上万个浏览器在网站上点击时产生的数据。Paksula 是 [supervisor.com](http://supervisor.com) 的 CTO，他没有拿 Chrome Devtools 去给网站做负载测试，而是展示了如何用时间序列数据和 Grafana 近实时地跟踪站点性能指标。（延迟只有 1 秒！）

查看他的完整演讲[点这里](https://grafana.com/go/grafanaconline/chrome-browsing-data-to-grafana-as-you-browse/?isource=blog&pg=grafanaconline-day-8-introducing-the-new-plugins-platform-in-grafana-v7-0&plcmt=in-text)

## 今天的场次

- [Grafana 中的 Prometheus rate 查询](https://grafana.com/go/grafanaconline/prometheus-rate-queries-in-grafana/?isource=blog&pg=grafanaconline-day-8-introducing-the-new-plugins-platform-in-grafana-v7-0&plcmt=in-text)，主讲人是 Grafana Labs 首席软件工程师 **Björn "Beorn" Rabenstein**，太平洋时间 9:30 / 东部时间 12:30 / UTC 16:30
- [如何让一个组织采纳遥测方案](https://grafana.com/go/grafanaconline/how-to-get-an-organization-to-adopt-a-central-telemetry-solution/?isource=blog&pg=grafanaconline-day-8-introducing-the-new-plugins-platform-in-grafana-v7-0&plcmt=in-text)，主讲人是 Bloomberg LP 生产可视化经理 **Stig Sorensen**，太平洋时间 10:30 / 东部时间 13:30 / UTC 17:30

别忘了，活动期间你可以在 Slack 上和 Grafana 社区交流、获取 Grafana Labs 团队的最新消息。在[这里](https://slack.grafana.com/?pg=grafanaconline-day-8-introducing-the-new-plugins-platform-in-grafana-v7-0&plcmt=in-text)注册并加入 `#grafanaconline` 频道。

## 总结

- **这四个包是给插件作者的依赖白名单**：判断一个插件写得对不对，先看它 import 的东西是否落在这四个包之内；斜杠后面那些内部路径随时会变。
- **声明式 options API 换的是维护成本**：把编辑界面交给宿主渲染，代价是选项的呈现形式受限于 schema 的表达能力，超出 schema 的花样就做不出来。
- **「1 秒延迟」这个数字比演示本身更值得记**：它说明浏览器侧数据不是先落盘再查，而是走一条近似流式的链路，这类链路的瓶颈通常在采集与传输，而不在 Grafana 的渲染。
- **这是一篇会议日程贴，不是技术文档**：要拿到细节得去看演讲录像，本文只提供骨架和入口。

# timeShift（GrafanaBuzz，周报）第 80 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 80
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-80/
> 发布日期：2019-02-16

---

## 核心要点

- **Grafana v6.0 Beta2** 发布，定位是「稳定化」而非加功能——官方措辞是「大量小的修复与增强」，并鼓励读者去读 release notes 拿完整清单。
- Zabbix App 发布新版：Problems panel（原 Triggers）**整体重做设计**，并支持把 InfluxDB 作为 Direct DB Connection 数据源。
- Plotly Panel 更新并针对 Grafana v6 做了兼容性测试，新增基础 annotation 支持 #57、修复坐标轴范围配置 bug #49，并支持从 CDN 加载 plotly.js 以缩短加载时间。
- GrafanaCon LA 的普通票（GA）只剩少量，卖完才开 angel tickets，Day 2 track 与 workshop 名单与上一期一致。
- 社区侧四篇：上期刚讲过的 Energy Weather 预报演讲正式成文、CERN 的 Apache Spark 性能 dashboard、Kubernetes + Prometheus + Grafana 入门、以及树莓派上的 Node-RED + InfluxDB + Grafana 气象站。

## 导读

这是 timeShift 周报第 80 期，正好处在 v6.0 从 Beta1 走向正式版的中间。它回答的问题是：Beta1 之后的那一周，项目在做什么、插件生态在补什么。结论很清楚——主线是「收敛」：Beta2 没有新特性，只有稳定性修复；插件侧则在为 v6 的兼容性做适配（Plotly Panel 明确写了「tested for compatibility with Grafana v6」）。这个阶段的信号对运维读者尤其有用：Beta 之间只修不增，通常意味着 API 与行为已经基本冻结。读完你能知道 Beta2 该不该试、两个插件更新各解决什么问题，以及那一周社区在 Grafana 上折腾的四类场景。

---

### 欢迎回到 TimeShift

GrafanaCon LA 的普通票（GA）只剩最后几张，卖完之后才会开卖 angel tickets，但你现在仍来得及[抢到最后几张 GA 票](https://grafanacon.org)。

Day 2 上午的 track 会排满这些主题：

- IoT 中的实时分析
- Cloud Native observability
- SQL 与业务分析

此外还有动手 workshop 与演讲：

- 成为贡献者——从零开始开发 Grafana
- 编写 React 插件
- Grafana 功能深潜
- Grafana 插件演示与展示

日程成型的样子让我们非常兴奋，希望你能来参加！

#### 最新 Beta 版本：Grafana v6.0 Beta2

Beta2 进展顺利，正在稳定下来。这个 beta 版本加入了大量小的修复与增强。完整变更列表请阅读 release notes，功能细节请看文档。

**立即下载 Grafana v6.0 Beta2**

> 💡 **译注**：为什么 Beta 之间「只修不增」是个值得留意的信号？Grafana 的版本节奏里，Beta1 到 Beta2 通常是最密集的 bugfix 窗口——新特性在 Beta1 就已经齐了，Beta2 之后改动会主要集中在回归修复与文档。对使用方来说，这决定了升级策略：如果你在 Beta1 上遇到过具体 bug，Beta2 值得立刻试；但如果你打算把 v6 放进生产，真正该等的还是正式版，因为 Beta 期间 Explore 的 URL 参数、日志数据源的字段映射这类「对外契约」仍可能调整，而这些恰恰是硬编码脚本和插件依赖的地方。

#### 博客圈精选

[**用 Grafana 可视化未来**](https://grafana.com/blog/2019/02/14/visualizing-the-future-with-grafana/?utm_source=blog&utm_campaign=timeshift_80&pg=timeshiftgrafanabuzz-1w-issue-80&plcmt=in-text)：来自 [Energy Weather](https://www.energyweather.com/en/) 的 Steffen Knott 和 Max von Roden 在 GrafanaCon AMS 2018 上做了一场很有意思的演讲，讲他们如何用 Grafana 做预报、风险量化，以及天气如何影响能源市场。

[**Apache Spark 的性能 dashboard**](http://db-blog.web.cern.ch/blog/luca-canali/2019-02-performance-dashboard-apache-spark)：这篇来自 [CERN](https://home.cern/) 的文章详细讲了部署与使用一块性能 dashboard 的步骤，用它来获得排障与监控 Apache Spark 工作负载所需的洞察。

[**如何用 Prometheus 和 Grafana 监控你的 Kubernetes 集群（短篇）**](https://medium.com/@chrism.vermeulen/how-to-monitor-your-kubernetes-cluster-with-prometheus-and-grafana-2d5704187fc8)：看看用 Prometheus 和 Grafana 监控 Kubernetes 集群里几乎任何指标有多容易。如果你想要更多细节，可以去看同一主题的[完整长篇版](https://medium.com/@chrism.vermeulen/how-to-monitor-your-kubernetes-cluster-with-prometheus-and-grafana-fe2fccaedb90)。

[**[视频] 在树莓派上玩 Node-RED、InfluxDB 和 Grafana**](https://www.youtube.com/watch?v=JdV4x925au0)：看看搭建你自己的气象追踪站需要哪些组件、要走哪些步骤。

> 只剩最后几张 GA 票！
>
> 2019 年 2 月 25–26 日，来加州洛杉矶参加为期两天的演讲与深度 workshop，主题覆盖 Grafana 与开源监控生态。了解 Grafana 以及新的/即将推出的功能与项目，比如 Grafana Loki、Prometheus、Graphite、InfluxDB、Kubernetes 等等。
>
> 立即注册！
>
> 感谢我们的赞助商，让 GrafanaCon 得以举办！

#### Grafana 插件更新

本期有 Plotly panel 插件的一次更新，以及新版本的 Zabbix App。自建 Grafana 用 `grafana-cli` 工具更新插件，Grafana Cloud 上则一键更新。

**插件已更新**

**Zabbix App** —— 本次发布包含大量改进与 bug 修复。最值得注意的是完全重做了 Problems panel（原 Triggers）的设计，以及支持把 InfluxDB 作为 Direct DB Connection 数据源。

**插件已更新**

**Plotly Panel** —— Plotly panel 更新了一些小的增强与修复，并做了与 Grafana v6 的兼容性测试。更新包括：

- 修复坐标轴范围配置的 bug #49
- 新增基础 annotations 支持 #57（tchernobog）
- 改进 plotly.js 的加载时间，并支持从 CDN 加载
- 当 x 轴为 `auto` 且映射中含 `time` 时，按日期轴处理
- 支持 Fixed-Ratio Axes（固定比例坐标轴）

#### Grafana Labs 正在招人

我们在寻找来自世界各个角落、有热情的人，在有趣且互相支持的环境里解决有意思的难题。加入我们！看看我们所有的开放职位。

**查看全部开放职位**

#### 我们做得怎么样？

我们一直想让 TimeShift 更好。如果你有反馈，请告诉我们！发邮件、发推，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_80&pg=timeshiftgrafanabuzz-1w-issue-80&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_80&pg=timeshiftgrafanabuzz-1w-issue-80&plcmt=in-text)。

## 总结

- Beta2 的信息量在「没有新特性」这件事本身：说明 v6 的功能面已经冻结，剩下的是回归与稳定性。要做升级决策，这个节点比 Beta1 更值得关注。
- Zabbix App 把 InfluxDB 接入为 Direct DB Connection，是个有价值的小变化——它绕开了 Zabbix 自身的 API 查询路径，对高基数、高频查询场景的延迟改善明显，但也意味着权限与数据一致性由你自理。
- Plotly Panel「支持从 CDN 加载 plotly.js」的双面性要记住：加载更快，但内网/离线部署会因为拿不到 CDN 而白屏，这类环境需要把静态资源内置。
- 社区四篇正好覆盖 Grafana 的四个典型入口：业务侧（能源预报）、大数据侧（Spark 性能）、基础设施侧（Kubernetes）、以及个人/DIY 侧（树莓派气象站）。选型时先认清自己属于哪一类，比对比功能参数更有用。
- 门票信息这类内容时效性极强，隔周即失效；把它当「2019 年 2 月 Grafana 社区活跃度」的证据看，比当通知看更合适。
